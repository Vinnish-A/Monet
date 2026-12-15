"""Session-scoped story graph access for Momo. The client submits choice IDs only."""
from __future__ import annotations

from dataclasses import dataclass, field
from threading import Lock
from typing import Any, Protocol

from .catalog.momo import build_momo_registry
from .chord import PlayerChoiceBranch
from .errors import StateDomainError
from .runtime import MonetSession

ENTRY_NODE = "act0_seed_slot"


class SlotStore(Protocol):
    """Storage is supplied by the host. A dict works for offline tests."""

    def __contains__(self, sid: str) -> bool: ...
    def __getitem__(self, sid: str) -> dict[str, Any]: ...
    def __setitem__(self, sid: str, data: dict[str, Any]) -> None: ...
    def __delitem__(self, sid: str) -> None: ...


def _choice(branch: PlayerChoiceBranch) -> dict[str, str]:
    return {
        "choice_id": branch.choice_id,
        "channel": branch.player_input.channel,
        "label": branch.player_input.label,
    }


@dataclass
class _Run:
    session: MonetSession
    saves: dict[str, dict[str, Any]] = field(default_factory=dict)

    def audit(self) -> dict[str, Any]:
        # These facts outlive any individual checkpoint, including a clean older one.
        return {
            "omega": dict(self.session._omega_shadow_audit),
            "failed_pin": self.session._failed_1f_pin_ever,
        }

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

    def __init__(self, store: SlotStore) -> None:
        self.store = store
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
            run = _Run(MonetSession(self.registry, initial_cursor=ENTRY_NODE))
            if sid in self.store:
                data = self.store[sid]
                run.saves = data["slots"]
                run.session._omega_shadow_audit = dict(data["audit"]["omega"])
                run.session._failed_1f_pin_ever = data["audit"]["failed_pin"]
            self._runs[sid] = run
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
            before = run.audit()
            s.commit_choice(choice_id)
            if run.saves and run.audit() != before:
                self.store[sid] = {"slots": run.saves, "audit": run.audit()}
            return {"choice_id": choice_id, **run.current()}

    def save(self, sid: str, slot: int) -> dict[str, Any]:
        if not 1 <= slot <= 6:
            raise StateDomainError(f"Invalid save slot {slot}")
        with self._lock:
            run = self._run(sid)
            slots = {**run.saves, str(slot): run.session.save_checkpoint()}
            self.store[sid] = {"slots": slots, "audit": run.audit()}
            run.saves = slots
            return {"slot": slot, **run.current()}

    def restore(self, sid: str, slot: int) -> dict[str, Any]:
        with self._lock:
            run = self._run(sid)
            if str(slot) not in run.saves:
                raise StateDomainError(f"No checkpoint in slot {slot}")
            run.session.restore_checkpoint(run.saves[str(slot)])
            return {"slot": slot, **run.current()}

    def evict(self, sid: str) -> bool:
        """Expire unsaved runtime progress without deleting save slots."""
        with self._lock:
            return self._runs.pop(sid, None) is not None

    def forget(self, sid: str) -> bool:
        with self._lock:
            saved = sid in self.store
            if saved:
                del self.store[sid]
            active = self._runs.pop(sid, None) is not None
            return saved or active
