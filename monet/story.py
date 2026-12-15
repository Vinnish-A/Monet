"""Session-scoped story graph access for Momo. The client submits choice IDs only."""
from __future__ import annotations

from dataclasses import dataclass, field
from threading import Lock
from typing import Any

from .catalog.momo import build_momo_registry
from .chord import PlayerChoiceBranch
from .errors import StateDomainError
from .runtime import MonetSession

ENTRY_NODE = "act0_seed_slot"


def _choice(branch: PlayerChoiceBranch) -> dict[str, str]:
    return {
        "choice_id": branch.choice_id,
        "channel": branch.player_input.channel,
        "label": branch.player_input.label,
    }


@dataclass
class _Run:
    session: MonetSession
    saves: dict[int, dict[str, Any]] = field(default_factory=dict)

    def current(self) -> dict[str, Any]:
        s = self.session
        node = s.registry.supernodes[s.cursor_node_id]
        return {
            "node_id": node.node_id,
            "act": node.act,
            "turn_id": s.turn_id,
            "ending_code": node.ending_code if node.is_terminal else None,
            "choices": [] if node.is_terminal else [_choice(ch) for ch in s.eligible_choices()],
        }


class StorySessions:
    """One frozen registry, one in-memory session and six save slots per player."""

    def __init__(self) -> None:
        self.registry = build_momo_registry(freeze=True)
        self._runs: dict[str, _Run] = {}
        self._lock = Lock()

    def graph(self) -> dict[str, Any]:
        """Export topology and inputs without persona prompts or secret payloads."""
        return {
            "entry_node_id": ENTRY_NODE,
            "nodes": [
                {
                    "node_id": node.node_id,
                    "act": node.act,
                    "title": node.title,
                    "is_terminal": node.is_terminal,
                    "choices": [] if node.is_terminal else [_choice(ch) for ch in node.choices],
                }
                for node in self.registry.supernodes.values()
            ],
            "edges": [
                {"from_node": edge.from_node, "to_node": edge.to_node, "kind": edge.kind}
                for edge in self.registry.edges.values()
            ],
        }

    def _run(self, sid: str) -> _Run:
        if sid not in self._runs:
            self._runs[sid] = _Run(MonetSession(self.registry, initial_cursor=ENTRY_NODE))
        return self._runs[sid]

    def current(self, sid: str) -> dict[str, Any]:
        with self._lock:
            return self._run(sid).current()

    def choose(self, sid: str, choice_id: str) -> dict[str, Any]:
        with self._lock:
            run = self._run(sid)
            s = run.session
            node = s.registry.supernodes[s.cursor_node_id]
            if node.is_terminal or not any(ch.choice_id == choice_id for ch in node.choices):
                raise StateDomainError(f"Choice {choice_id} does not belong to active node {node.node_id}")
            s.commit_choice(choice_id)
            return {"choice_id": choice_id, **run.current()}

    def save(self, sid: str, slot: int) -> dict[str, Any]:
        if not 1 <= slot <= 6:
            raise StateDomainError(f"Invalid save slot {slot}")
        with self._lock:
            run = self._run(sid)
            run.saves[slot] = run.session.save_checkpoint()
            return {"slot": slot, **run.current()}

    def restore(self, sid: str, slot: int) -> dict[str, Any]:
        with self._lock:
            run = self._run(sid)
            if slot not in run.saves:
                raise StateDomainError(f"No checkpoint in slot {slot}")
            run.session.restore_checkpoint(run.saves[slot])
            return {"slot": slot, **run.current()}

    def forget(self, sid: str) -> bool:
        with self._lock:
            return self._runs.pop(sid, None) is not None
