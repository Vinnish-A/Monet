"""Deterministic Finite-State Runtime, Seed Truth Generator & Cross-Reload Omega Audit Engine (`monet/runtime.py`).

Decouples narrative state & branching orchestration from downstream LLM agent executors (`Vinnish-A/Mogents`):
- `Monet` owns 100% of finite world state transitions, guard evaluation, seed puzzle truths, checkpoint shadow-auditing,
  and Ending Ω (`《光荣的进化》`) 4-lock verification.
- Zero LLM calls, zero defensive fallbacks: any unregistered `state_key`, out-of-domain state value, or unregistered
  `choice_id` fails immediately with `UnregisteredReferenceError` or `StateDomainError`.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import random
from typing import Any, Literal

from .chord import PlayerChoiceBranch, SupernodeSpec
from .errors import GraphVerificationError, StateDomainError, UnregisteredReferenceError
from .registry import MonetRegistry


@dataclass(frozen=True)
class WorldTruth:
    """Deterministic per-seed puzzle truths generated and owned by Monet (never invented by LLM agents)."""

    seed: int
    worn_digits: tuple[int, int, int, int]
    door_1f_password: str
    cipher_rule_metaphor: str
    target_floor: int
    target_room: str
    day0_duration_room: str
    target_room_cues: tuple[str, str, str]


def generate_world_truth(seed: int) -> WorldTruth:
    """Deterministically derives 1F worn digits, ordering cipher, and Day-0 `0F:RR` true room from `seed`."""
    rng = random.Random(seed)
    digits = tuple(sorted(rng.sample(range(0, 10), 4)))
    rule_kind = seed % 3
    if rule_kind == 0:
        ordered = sorted(digits, reverse=True)
        metaphor = "磨损最狠的四个键里 从最大的数一路退到最小的数 就像下楼梯一样"
    elif rule_kind == 1:
        evens = [d for d in digits if d % 2 == 0]
        odds = [d for d in digits if d % 2 == 1]
        ordered = evens + odds
        metaphor = "那四个掉漆的键 先按成双的 再按落单的 各自从小往大走"
    else:
        ordered = [digits[0], digits[3], digits[1], digits[2]]
        metaphor = "掉漆的四个数 先掐一头一尾 再按中间剩下的一小一大"

    password = "".join(str(d) for d in ordered)
    floor = rng.choice([3, 4, 5, 6])
    room_idx = rng.randint(5, 12)
    room_code = f"{floor}{room_idx:02d}"
    duration_str = f"0{floor}:{room_idx:02d}"

    cue_pool = (
        ("水房斜对面第三扇门 门口水表箱一直在往外渗水", "声控灯坏了 一走近就一明一暗地闪", "门框右上角贴着半张褪色的宽带催缴单"),
        ("靠近东侧楼梯口往里数第五间 门把手缠着旧胶布", "头顶灯泡钨丝发红 走廊踢脚线积着黑霉印", "门底缝里塞着没拆封的去年物业停水通知"),
        ("中段水房右手边第二户 铁纱门下半截锈穿了", "门口墙皮鼓起一大块 电表转盘停在零上", "猫眼被从里面拿深色纸糊死了"),
    )
    cues = cue_pool[rng.randrange(len(cue_pool))]
    return WorldTruth(
        seed=seed,
        worn_digits=(digits[0], digits[1], digits[2], digits[3]),
        door_1f_password=password,
        cipher_rule_metaphor=metaphor,
        target_floor=floor,
        target_room=room_code,
        day0_duration_room=duration_str,
        target_room_cues=cues,
    )


def normalize_room_code(raw_room: str) -> str:
    """Normalizes `'511'` or `'05:11'` into canonical 3-digit room code `'511'`."""
    s = raw_room.strip()
    if ":" in s:
        parts = s.split(":", 1)
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            return f"{int(parts[0])}{int(parts[1]):02d}"
    return s


@dataclass(frozen=True)
class CommittedChord:
    """Result of deterministically committing a registered `PlayerChoiceBranch` on `MonetSession`."""

    turn_id: int
    node_id: str
    choice_id: str
    category: str
    applied_mutations: dict[str, str]
    next_cursor_node_id: str
    ending_code: str


@dataclass(frozen=True)
class OmegaGateVerdict:
    """Authoritative server-side Ending Ω (`《光荣的进化》`) 4-lock verification verdict."""

    eligible: bool
    ending_code: Literal["OMEGA", "C", "LOCKED"]
    pushed_room: str
    true_room: str
    day0_duration_room: str
    checks: dict[str, bool]
    failed_reasons: tuple[str, ...]


class MonetSession:
    """Strict finite-state session machine executing a frozen `MonetRegistry`."""

    def __init__(
        self,
        reg: MonetRegistry,
        *,
        seed: int = 1030,
        initial_cursor: str | None = None,
    ) -> None:
        if not reg.is_frozen:
            raise GraphVerificationError(
                f"MonetSession requires a frozen MonetRegistry ('{reg.project_id}'); call reg.freeze() first."
            )
        self.registry = reg
        self.report = reg.freeze()
        self.world_truth = generate_world_truth(seed)
        self.turn_id: int = 0
        self.state: dict[str, str] = {k: sv.initial for k, sv in reg.state_vars.items()}
        self.choice_trace: list[str] = []
        self.branch_loop_counts: dict[str, int] = {}

        if initial_cursor is not None:
            if initial_cursor not in reg.supernodes:
                raise UnregisteredReferenceError(f"Unregistered initial_cursor Supernode '{initial_cursor}'.")
            self.cursor_node_id = initial_cursor
        else:
            self.cursor_node_id = self.report.topological_order[0]

        # Shadow audit vault: once any `omega_audit` variable leaves its clean initial value (or 1F PIN fails once),
        # checkpoint reloads CANNOT erase the taint.
        self._omega_shadow_audit: dict[str, str] = {}
        self._failed_1f_pin_ever: bool = False

    def get_state(self, key: str) -> str:
        if key not in self.registry.state_vars:
            raise UnregisteredReferenceError(f"Attempted to read unregistered state_key '{key}'.")
        return self.state[key]

    def set_state(self, key: str, value: str) -> None:
        if key not in self.registry.state_vars:
            raise UnregisteredReferenceError(f"Attempted to mutate unregistered state_key '{key}'.")
        sv = self.registry.state_vars[key]
        if value not in sv.domain:
            raise StateDomainError(
                f"Invalid state assignment {key}='{value}'; allowed finite domain is {sv.domain}."
            )
        self.state[key] = value
        if sv.scope == "omega_audit" and value != sv.initial:
            self._omega_shadow_audit[key] = value

    def matches_guard(self, guard: dict[str, tuple[str, ...]]) -> bool:
        for state_key, allowed_vals in guard.items():
            if self.get_state(state_key) not in allowed_vals:
                return False
        return True

    def eligible_supernodes(self, *, act: int | None = None) -> list[SupernodeSpec]:
        out: list[SupernodeSpec] = []
        for nid in self.report.topological_order:
            node = self.registry.supernodes[nid]
            if act is not None and node.act != act:
                continue
            if self.matches_guard(node.precondition):
                out.append(node)
        return out

    def eligible_choices(self, node_id: str | None = None) -> list[PlayerChoiceBranch]:
        nid = node_id or self.cursor_node_id
        if nid not in self.registry.supernodes:
            raise UnregisteredReferenceError(f"Unregistered Supernode '{nid}'.")
        node = self.registry.supernodes[nid]
        out: list[PlayerChoiceBranch] = []
        for ch in node.choices:
            if not self.matches_guard(ch.guard):
                continue
            if ch.max_self_loops is not None and self.branch_loop_counts.get(ch.choice_id, 0) >= ch.max_self_loops:
                continue
            out.append(ch)
        return out

    def commit_choice(
        self,
        choice_id: str,
        *,
        enforce_node_precondition: bool = True,
    ) -> CommittedChord:
        if choice_id not in self.registry.choices_by_id:
            raise UnregisteredReferenceError(f"Cannot commit unregistered choice_id '{choice_id}'.")
        node_id, ch = self.registry.choices_by_id[choice_id]
        node = self.registry.supernodes[node_id]

        if enforce_node_precondition and not self.matches_guard(node.precondition):
            raise StateDomainError(
                f"Supernode '{node_id}' precondition {node.precondition} failed under current state."
            )
        if not self.matches_guard(ch.guard):
            raise StateDomainError(
                f"Choice '{choice_id}' guard {ch.guard} failed under current state."
            )
        if ch.max_self_loops is not None:
            used = self.branch_loop_counts.get(choice_id, 0)
            if used >= ch.max_self_loops:
                raise StateDomainError(
                    f"Choice '{choice_id}' exceeded finite max_self_loops={ch.max_self_loops}."
                )
            self.branch_loop_counts[choice_id] = used + 1

        self.turn_id += 1
        applied: dict[str, str] = {}
        for k, v in ch.mutations.items():
            self.set_state(k, v)
            applied[k] = v

        self.set_state(node.exit_port_key, ch.exit_port_value)
        applied[node.exit_port_key] = ch.exit_port_value

        # Enforce SecretTopicSpec `taints_omega_on_direct_solution_ask` automatically on Q-box asks
        if ch.player_input.channel == "qbox" and ch.player_input.touched_secret:
            sec = self.registry.secrets[ch.player_input.touched_secret]
            if sec.taints_omega_on_direct_solution_ask and "qbox_solution_clean" in self.registry.state_vars:
                self.set_state("qbox_solution_clean", "TAINTED_ASKED")
                applied["qbox_solution_clean"] = "TAINTED_ASKED"

        self.choice_trace.append(choice_id)

        next_node = node_id
        for edge in self.registry.edges.values():
            if edge.from_node == node_id and edge.kind == "advance" and self.matches_guard(edge.guard):
                dest = self.registry.supernodes[edge.to_node]
                if self.matches_guard(dest.precondition):
                    next_node = dest.node_id
                    break
        self.cursor_node_id = next_node

        return CommittedChord(
            turn_id=self.turn_id,
            node_id=node_id,
            choice_id=choice_id,
            category=ch.category,
            applied_mutations=applied,
            next_cursor_node_id=next_node,
            ending_code=self.registry.supernodes[next_node].ending_code if next_node != node_id else node.ending_code,
        )

    def save_checkpoint(self) -> dict[str, Any]:
        return {
            "turn_id": self.turn_id,
            "cursor_node_id": self.cursor_node_id,
            "state": deepcopy(self.state),
            "choice_trace": list(self.choice_trace),
            "branch_loop_counts": dict(self.branch_loop_counts),
        }

    def restore_checkpoint(self, snapshot: dict[str, Any]) -> None:
        restored_state = snapshot["state"]
        for k, v in restored_state.items():
            if k not in self.registry.state_vars:
                raise UnregisteredReferenceError(f"Snapshot contains unregistered state_key '{k}'.")
            if v not in self.registry.state_vars[k].domain:
                raise StateDomainError(f"Snapshot value {k}='{v}' outside registered domain.")

        self.turn_id = int(snapshot["turn_id"])
        self.cursor_node_id = str(snapshot["cursor_node_id"])
        self.state = dict(restored_state)
        self.choice_trace = list(snapshot["choice_trace"])
        self.branch_loop_counts = dict(snapshot["branch_loop_counts"])

        # Re-apply irreversible omega_audit taints across save/reload
        for audit_key, tainted_val in self._omega_shadow_audit.items():
            self.state[audit_key] = tainted_val

    def verify_1f_door(
        self,
        entered_code: str,
        *,
        used_mailbox_key: bool = False,
    ) -> Literal["FIRST_TRY_BLIND", "KEY_OR_RETRY_TAINTED", "LOCKED"]:
        """Authoritative 1F iron door verification updating `door_1f_entry` and anti-reload shadow audit."""
        if used_mailbox_key:
            self._failed_1f_pin_ever = True
            self.set_state("door_1f_entry", "KEY_OR_RETRY_TAINTED")
            return "KEY_OR_RETRY_TAINTED"

        if entered_code.strip() != self.world_truth.door_1f_password:
            self._failed_1f_pin_ever = True
            self._omega_shadow_audit["door_1f_entry"] = "KEY_OR_RETRY_TAINTED"
            return "LOCKED"

        if self._failed_1f_pin_ever or self._omega_shadow_audit.get("door_1f_entry") == "KEY_OR_RETRY_TAINTED":
            self.set_state("door_1f_entry", "KEY_OR_RETRY_TAINTED")
            return "KEY_OR_RETRY_TAINTED"

        self.set_state("door_1f_entry", "FIRST_TRY_BLIND")
        return "FIRST_TRY_BLIND"

    def verify_omega_eligibility(self, pushed_room: str) -> OmegaGateVerdict:
        """Evaluates all 4 objective Ending Ω hard locks when pushing open an underworld corridor door."""
        norm_room = normalize_room_code(pushed_room)
        true_room = self.world_truth.target_room

        if self.get_state("door_1f_entry") == "UNOPENED":
            return OmegaGateVerdict(
                eligible=False,
                ending_code="LOCKED",
                pushed_room=norm_room,
                true_room=true_room,
                day0_duration_room=self.world_truth.day0_duration_room,
                checks={"door_1f_opened": False},
                failed_reasons=("door_1f_not_opened",),
            )

        if norm_room != true_room:
            self.set_state("non_true_rooms", "ENTERED_TRAP_OR_314")
            return OmegaGateVerdict(
                eligible=False,
                ending_code="LOCKED",
                pushed_room=norm_room,
                true_room=true_room,
                day0_duration_room=self.world_truth.day0_duration_room,
                checks={"pushed_true_room_0f_rr": False},
                failed_reasons=("entered_non_true_or_314_room",),
            )

        checks = {
            "qbox_solution_clean": self.get_state("qbox_solution_clean") == "CLEAN",
            "exited_allies_zero": self.get_state("exited_allies_count") == "ZERO",
            "door_1f_first_try_blind": self.get_state("door_1f_entry") == "FIRST_TRY_BLIND",
            "non_true_rooms_zero": self.get_state("non_true_rooms") == "ZERO",
            "vod_day0_truth_locked": self.get_state("vod_day0_unlocked") == "WATCHED_TRUTH_LOCKED",
            "pushed_true_room_0f_rr": True,
        }
        failed = tuple(k for k, ok in checks.items() if not ok)
        if not failed:
            self.set_state("ending_reached", "ENDING_OMEGA")
            return OmegaGateVerdict(
                eligible=True,
                ending_code="OMEGA",
                pushed_room=norm_room,
                true_room=true_room,
                day0_duration_room=self.world_truth.day0_duration_room,
                checks=checks,
                failed_reasons=(),
            )

        self.set_state("ending_reached", "ENDING_C")
        return OmegaGateVerdict(
            eligible=False,
            ending_code="C",
            pushed_room=norm_room,
            true_room=true_room,
            day0_duration_room=self.world_truth.day0_duration_room,
            checks=checks,
            failed_reasons=failed,
        )
