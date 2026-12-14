"""Interactive Breakpoint, Per-Stage (Act 0-5), and Per-Scene (40 Nodes) White-Box Debugger.

Connects `MonetSession` directly to `Mogents`'s live `V6SessionEngine` so designers and engineers can:
1. Jump directly to any Act (0..5) or any of the 40 registered scenes (`jump_to_stage`, `jump_to_scene`)
   with automatic precondition synthesis and manual state overrides.
2. Attach breakpoints (`node`, `choice`, `state_lock` pre-commit interception, `primitive` motion/visage/effector).
3. Step live player inputs across any channel (`public`, `qbox`, `dm:*`, `perk`, `nickname_gate`), inspect
   all 4 white-box phases (routing & stage card -> state diff & breakpoints -> 3D motion/QC/effectors ->
   exact clean LLM prompts, raw JSON, Linter audit, KV cache hit, latency), and `resume`, `abort`, or `step_back`.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from .errors import StateDomainError, UnregisteredReferenceError
from .registry import MonetRegistry
from .runtime import MonetSession
from .stage_cards import MONET_STAGE_CARDS, resolve_stage_card_key

BreakpointKind = Literal["node", "choice", "state_lock", "primitive"]


@dataclass(frozen=True)
class BreakpointSpec:
    bp_id: str
    kind: BreakpointKind
    target: str  # node_id | decision/choice_id | state_key | motion_code/visage_id/effector_id
    enabled: bool = True
    note: str = ""


@dataclass
class PendingTurnCommit:
    pre_monet_state: dict[str, str]
    pre_omega_shadow_audit: dict[str, str]
    pre_cursor: str
    pre_v6_snap: dict[str, Any]
    proposed_mutations: dict[str, str]
    trace: dict[str, Any]
    hit_breakpoints: list[dict[str, str]]


class MonetDebugger:
    """Zero-defensive-programming interactive white-box debugger for Monet + Mogents V6."""

    STAGE_ENTRY_NODES: dict[int, str] = {
        0: "act0_nickname_gate",
        1: "act1_zaima_ladder",
        2: "act2_qbox_secret_defense",
        3: "act3_tapping_rescue",
        4: "act4_gambit_cz_yh",
        5: "act5_tablemate_ritual",
    }

    NODE_DEFAULT_WINDOWS: dict[str, str] = {
        "act1_action_tutorial": "egg_window",
        "act1_action_catalog": "egg_window",
        "act3_tapping_rescue": "tapping_crisis",
        "act5_tablemate_ritual": "tablemate_climax",
        "act5_reconnect_pen_signal": "reconnect_pen_window",
    }

    def __init__(
        self,
        reg: MonetRegistry,
        *,
        seed: int = 20261213,
        v6_engine: Any | None = None,
    ) -> None:
        if not reg.is_frozen:
            reg.freeze()
        self.registry = reg
        self.session = MonetSession(reg, seed=seed)
        self.v6 = v6_engine if v6_engine is not None else self._build_default_v6_engine()
        self.breakpoints: dict[str, BreakpointSpec] = {}
        self._bp_seq: int = 0
        self.history_stack: list[dict[str, Any]] = []
        self.pending: PendingTurnCommit | None = None
        self.trace_log: list[dict[str, Any]] = []
        self._sync_v6_from_monet()

    @staticmethod
    def _build_default_v6_engine() -> Any:
        import sys
        from pathlib import Path

        mogents_root = Path(__file__).resolve().parents[2] / "Mogents"
        if mogents_root.is_dir() and str(mogents_root) not in sys.path:
            sys.path.insert(0, str(mogents_root))
        from mogents import MinimalLLMClient, load_llm_config  # type: ignore[import-not-found]
        from mogents.v6_stage_engine import V6SessionEngine  # type: ignore[import-not-found]

        try:
            cfg = load_llm_config()
            client: MinimalLLMClient | None = MinimalLLMClient(cfg, pool_size=2)
            client.warm(connections=1)
        except FileNotFoundError:
            client = None
        return V6SessionEngine(llm_client=client)

    def _sync_v6_from_monet(self) -> None:
        st = self.session.state
        self.v6.mem.qbox_solution_clean = st.get("qbox_solution_clean", "CLEAN")
        self.v6.mem.day0_seen = st.get("vod_day0_unlocked") == "WATCHED_TRUTH_LOCKED"
        self.v6.mem.pen_dropped = st.get("pen_first_catch", "NOT_DROPPED") != "NOT_DROPPED"
        self.v6.mem.cheese_saved = st.get("cheese_arc") in ("ALIVE_HIDING_LIE", "ALIVE_LIE_EXPOSED", "AGREED_SHAKY", "AGREED_SOLID")
        bound: list[str] = []
        for k, name in (
            ("n27_arc", "27"),
            ("xiaoman_arc", "小满"),
            ("cheese_arc", "芝士焗饭"),
            ("yehang_arc", "夜航"),
        ):
            if st.get(k) in ("WILLING_SACRIFICE_SOLID", "WILLING_SACRIFICE", "AGREED_SOLID", "COERCED_SOLID"):
                bound.append(name)
        if bound:
            self.v6.mem.pact_bound_actors = bound

    def _apply_monet_mutation_safe(self, key: str, val: str) -> None:
        if key in self.registry.state_vars:
            sv = self.registry.state_vars[key]
            if val in sv.domain:
                self.session.state[key] = val
                if sv.scope == "omega_audit" and val != sv.initial:
                    self.session._omega_shadow_audit[key] = val

    def _capture_snapshot(self) -> dict[str, Any]:
        return {
            "cursor_node_id": self.session.cursor_node_id,
            "turn_id": self.session.turn_id,
            "monet_state": dict(self.session.state),
            "audit_shadow": dict(self.session._omega_shadow_audit),
            "v6_snap": self.v6.snapshot(),
        }

    def _restore_snapshot(self, snap: dict[str, Any]) -> None:
        self.session.cursor_node_id = snap["cursor_node_id"]
        self.session.turn_id = snap["turn_id"]
        self.session.state = dict(snap["monet_state"])
        self.session._omega_shadow_audit = dict(snap["audit_shadow"])
        self.v6.restore(snap["v6_snap"], preserve_audit_taints=False)
        self.pending = None

    def jump_to_stage(self, act: int, overrides: dict[str, str] | None = None) -> dict[str, Any]:
        if act not in self.STAGE_ENTRY_NODES:
            raise StateDomainError(f"Act must be in 0..5, got {act!r}")
        return self.jump_to_scene(self.STAGE_ENTRY_NODES[act], overrides=overrides)

    def jump_to_scene(self, node_id: str, overrides: dict[str, str] | None = None) -> dict[str, Any]:
        if node_id not in self.registry.supernodes:
            raise UnregisteredReferenceError(f"Unregistered scene node_id '{node_id}'")
        self.history_stack.append(self._capture_snapshot())
        self.pending = None

        node = self.registry.supernodes[node_id]
        # Reset non-overridden vars to clean initial values, then synthesize node preconditions
        self.session.state = {k: sv.initial for k, sv in self.registry.state_vars.items()}
        self.session._omega_shadow_audit = {
            k: sv.initial for k, sv in self.registry.state_vars.items() if sv.scope == "omega_audit"
        }
        for pk, allowed_vals in node.precondition.items():
            self.session.set_state(pk, allowed_vals[0])

        if overrides:
            for ok, ov in overrides.items():
                self.session.set_state(ok, ov)

        self.session.cursor_node_id = node_id
        self.v6.mem.last_act_seen = node.act
        if node.act >= 3:
            self.v6.mem.channel_windows["public"] = []
        self._sync_v6_from_monet()
        return self.status()

    def set_state_var(self, key: str, value: str) -> dict[str, Any]:
        self.history_stack.append(self._capture_snapshot())
        self.session.set_state(key, value)
        if key == "qbox_solution_clean" and value == "CLEAN":
            self.session._omega_shadow_audit[key] = "CLEAN"
        self._sync_v6_from_monet()
        return self.status()

    def add_breakpoint(self, kind: BreakpointKind, target: str, note: str = "") -> BreakpointSpec:
        if kind == "node" and target not in self.registry.supernodes:
            raise UnregisteredReferenceError(f"Cannot set node breakpoint on unknown node '{target}'")
        if kind == "state_lock" and target not in self.registry.state_vars and target not in (
            "cheese_arc",
            "n27_arc",
            "yehang_arc",
            "xiaoman_arc",
        ):
            raise UnregisteredReferenceError(f"Cannot set state_lock breakpoint on unknown state '{target}'")
        self._bp_seq += 1
        bp = BreakpointSpec(bp_id=f"BP-{self._bp_seq:02d}", kind=kind, target=target, enabled=True, note=note)
        self.breakpoints[bp.bp_id] = bp
        return bp

    def remove_breakpoint(self, bp_id: str) -> bool:
        return self.breakpoints.pop(bp_id, None) is not None

    def clear_breakpoints(self) -> None:
        self.breakpoints.clear()

    def step_input(
        self,
        *,
        channel: str,
        text: str,
        window_tag: str | None = None,
        player_name: str | None = None,
        day0_seen: bool | None = None,
    ) -> dict[str, Any]:
        if self.pending is not None:
            raise StateDomainError("Debugger is currently PAUSED_BEFORE_COMMIT; call resume_pending() or abort_pending() first.")

        node_id = self.session.cursor_node_id
        node = self.registry.supernodes[node_id]
        eff_window = window_tag if window_tag is not None else self.NODE_DEFAULT_WINDOWS.get(node_id, "")
        pre_snap = self._capture_snapshot()

        wb = self.v6.step(
            act=node.act,
            channel=channel,
            player_text=text,
            node_id=node_id,
            window_tag=eff_window,
            player_name=player_name,
            day0_seen=day0_seen,
            commit=False,
        )

        # Evaluate breakpoints across all 4 white-box phases
        hits: list[dict[str, str]] = []
        for bp in self.breakpoints.values():
            if not bp.enabled:
                continue
            if bp.kind == "node" and bp.target == node_id:
                hits.append({"bp_id": bp.bp_id, "kind": bp.kind, "target": bp.target, "reason": f"hit scene {node_id}"})
            elif bp.kind == "choice" and (bp.target in wb.decision or bp.target == wb.route_tier):
                hits.append({"bp_id": bp.bp_id, "kind": bp.kind, "target": bp.target, "reason": f"decision={wb.decision}"})
            elif bp.kind == "state_lock" and bp.target in wb.state_mutations:
                old_v = self.session.state.get(bp.target, "")
                new_v = wb.state_mutations[bp.target]
                hits.append(
                    {
                        "bp_id": bp.bp_id,
                        "kind": bp.kind,
                        "target": bp.target,
                        "reason": f"pre-commit state lock mutation {bp.target}: {old_v} -> {new_v}",
                    }
                )
            elif bp.kind == "primitive":
                if (
                    bp.target == wb.motion_code
                    or wb.motion_code.startswith(bp.target)
                    or bp.target == wb.visage_id
                    or bp.target in wb.effectors
                ):
                    hits.append(
                        {
                            "bp_id": bp.bp_id,
                            "kind": bp.kind,
                            "target": bp.target,
                            "reason": f"primitive triggered (motion={wb.motion_code}, visage={wb.visage_id}, eff={wb.effectors})",
                        }
                    )

        phases_view = {
            "phase1_routing_and_card": {
                "node_id": node_id,
                "act": node.act,
                "window_tag": eff_window,
                "route_tier": wb.route_tier,
                "stage_card_key": wb.stage_card_key,
                "action_compliance": wb.action_compliance,
            },
            "phase2_state_and_breakpoints": {
                "proposed_mutations": dict(wb.state_mutations),
                "hit_breakpoints": hits,
            },
            "phase3_embodied_and_effectors": {
                "motion_code": wb.motion_code,
                "visage_id": wb.visage_id,
                "effectors": list(wb.effectors),
                "composer_gray": wb.composer_gray,
            },
            "phase4_llm_whitebox": {
                "speaker": wb.speaker,
                "output_channel": wb.output_channel,
                "decision": wb.decision,
                "bubbles": list(wb.bubbles),
                "extra_lines": list(wb.extra_lines),
                "linter_fixes": list(wb.linter_fixes),
                "llm_calls": wb.llm_calls,
                "latency_ms": wb.latency_ms,
                "prompt_tokens": wb.prompt_tokens,
                "cached_tokens": wb.cached_tokens,
                "system_prompt": wb.system_prompt,
                "user_prompt": wb.user_prompt,
                "raw_llm_output": wb.raw_llm_output,
            },
        }

        if hits:
            # PAUSE BEFORE COMMITTING STATE!
            self.pending = PendingTurnCommit(
                pre_monet_state=dict(self.session.state),
                pre_omega_shadow_audit=dict(self.session._omega_shadow_audit),
                pre_cursor=self.session.cursor_node_id,
                pre_v6_snap=pre_snap["v6_snap"],
                proposed_mutations=dict(wb.state_mutations),
                trace=phases_view,
                hit_breakpoints=hits,
            )
            return {
                "status": "PAUSED_BEFORE_COMMIT",
                "hit_breakpoints": hits,
                "phases": phases_view,
                "debugger": self.status(),
            }

        # Commit immediately without double LLM call
        self.history_stack.append(pre_snap)
        self._commit_whitebox_result(wb, input_text=text, channel=channel, act=node.act)
        self.trace_log.append(phases_view)
        return {
            "status": "COMMITTED",
            "hit_breakpoints": [],
            "phases": phases_view,
            "debugger": self.status(),
        }

    def _commit_whitebox_result(self, wb: Any, *, input_text: str, channel: str, act: int) -> None:
        self.session.turn_id += 1
        for mk, mv in wb.state_mutations.items():
            self._apply_monet_mutation_safe(mk, mv)
        if wb.bubbles:
            joined = " / ".join(wb.bubbles)
            self.v6.mem.own_recent_lines.setdefault(wb.speaker, []).append(joined)
            if wb.output_channel == "qbox" and act >= 2:
                self.v6.mem.qbox_history.append({"q": input_text, "a": wb.bubbles[0]})
                self.v6.mem.qbox_history = self.v6.mem.qbox_history[-16:]
            elif wb.output_channel != "qbox":
                self.v6.mem.channel_windows.setdefault(wb.output_channel, []).append(f"{input_text}->{joined}")
        if act <= 2 and channel == "public" and wb.stage_card_key == "act1_daily_study":
            import re

            if re.search(r"(高数要挂|数一|头秃|补考|考不上)", input_text):
                self.v6.mem.tier1_player_facts.append({"text": input_text, "used": False, "act": act})
        if wb.route_tier == "tier2_memory_recall:late_qbox_personal_fact_callback":
            unused = next((f for f in self.v6.mem.tier1_player_facts if not f["used"]), None)
            if unused:
                unused["used"] = True
        self._sync_v6_from_monet()

    def resume_pending(self) -> dict[str, Any]:
        if self.pending is None:
            raise StateDomainError("No pending breakpoint pause to resume.")
        p = self.pending
        self.history_stack.append(
            {
                "cursor_node_id": p.pre_cursor,
                "turn_id": self.session.turn_id,
                "monet_state": dict(p.pre_monet_state),
                "audit_shadow": dict(p.pre_omega_shadow_audit),
                "v6_snap": deepcopy(p.pre_v6_snap),
            }
        )
        self.session.turn_id += 1
        for mk, mv in p.proposed_mutations.items():
            self._apply_monet_mutation_safe(mk, mv)
        self._sync_v6_from_monet()
        self.trace_log.append(p.trace)
        self.pending = None
        return {"status": "RESUMED_AND_COMMITTED", "trace": p.trace, "debugger": self.status()}

    def abort_pending(self) -> dict[str, Any]:
        if self.pending is None:
            raise StateDomainError("No pending breakpoint pause to abort.")
        self.pending = None
        return {"status": "ABORTED_UNCOMMITTED", "debugger": self.status()}

    def step_back(self) -> dict[str, Any]:
        if self.pending is not None:
            self.pending = None
            return {"status": "CLEARED_PENDING", "debugger": self.status()}
        if not self.history_stack:
            raise StateDomainError("History stack is empty; nothing to step back.")
        snap = self.history_stack.pop()
        self._restore_snapshot(snap)
        return {"status": "STEPPED_BACK", "debugger": self.status()}

    def status(self) -> dict[str, Any]:
        node_id = self.session.cursor_node_id
        node = self.registry.supernodes[node_id]
        win = self.NODE_DEFAULT_WINDOWS.get(node_id, "")
        ck = resolve_stage_card_key(act=node.act, node_id=node_id, window_tag=win)
        card = MONET_STAGE_CARDS[ck]
        return {
            "paused": self.pending is not None,
            "turn_id": self.session.turn_id,
            "cursor_node_id": node_id,
            "node_title": node.title,
            "act": node.act,
            "default_window_tag": win,
            "active_stage_card": {
                "card_key": card.card_key,
                "title": card.title,
                "action_compliance": card.action_compliance,
            },
            "world_truth": asdict(self.session.world_truth),
            "state_vars": dict(self.session.state),
            "omega_locks": {
                "qbox_solution_clean": self.session.get_state("qbox_solution_clean"),
                "exited_allies_count": self.session.get_state("exited_allies_count"),
                "door_1f_entry": self.session.get_state("door_1f_entry"),
                "non_true_rooms": self.session.get_state("non_true_rooms"),
            },
            "v6_memory": {
                "player_name": self.v6.mem.player_name,
                "pact_bound_actors": list(self.v6.mem.pact_bound_actors),
                "tier1_player_facts": deepcopy(self.v6.mem.tier1_player_facts),
                "tier2_causal_anchors": list(self.v6.mem.tier2_causal_anchors),
            },
            "breakpoints": [asdict(b) for b in self.breakpoints.values()],
            "history_depth": len(self.history_stack),
        }
