"""Layer 1: Embodied primitives, horror visages, room/UI effectors, finite state domains, and secrets."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

EyeState = Literal["daily", "gaze", "anomaly"]
VisageLayer = Literal["vrm_3d", "overlay_2d", "wraith_3d"]
EffectorLayer = Literal["room_3d", "momo_body", "browser_ui"]


@dataclass(frozen=True)
class MotionPrimitive:
    """Registered 3D character motion from `Vinnish-A/Motions` (M01-M108, A01-A08, B01-B12, C01-C14)."""

    code: str
    plan_id: str
    skill_id: str
    zh: str
    category: str
    leave_chair: bool
    learn_first: bool = False
    clip_name: str | None = None
    is_twisted_anomaly: bool = False


@dataclass(frozen=True)
class VisagePrimitive:
    """Registered eye/facial horror expression channel.

    In Momo's audio-visual design bar, every high-dread horror visage (`requires_same_frame_sfx=True`)
    must explicitly bind a non-empty `sfx_id` so visuals never fire without a same-frame audio cue.
    """

    visage_id: str
    zh: str
    layer: VisageLayer
    eye_state: EyeState
    horror_mode: str  # Maps to Motions HORROR_MODES or 2D overlay key
    face_preset: str
    requires_same_frame_sfx: bool = False
    sfx_id: str = "none"
    description: str = ""


@dataclass(frozen=True)
class EffectorPrimitive:
    """Registered 3D room prop or browser-shell effector grounded in Motions & Momo UI."""

    effector_id: str
    zh: str
    layer: EffectorLayer
    sfx_id: str
    requires_opening_gate: bool
    cooldown_sec: int
    description: str


@dataclass(frozen=True)
class StateVarSpec:
    """Finite-domain world or epistemic latch variable.

    Continuous accumulators stay inside Mogents' InferredLedger; Monet graph guards and mutations
    operate strictly over finite discrete domains (`domain` tuple of strings) so the entire plot
    network remains finite and exhaustively verifiable.
    """

    key: str
    zh: str
    domain: tuple[str, ...]
    initial: str
    scope: Literal["run_persistent", "act_scoped", "omega_audit"] = "run_persistent"
    description: str = ""


@dataclass(frozen=True)
class SecretTopicSpec:
    """A registered narrative secret, taboo, or hidden rule that players may probe."""

    secret_id: str
    zh: str
    category: Literal["escape_puzzle", "victim_history", "entity_nature", "cast_hidden_motive", "out_of_world"]
    ground_truth_source: str
    taints_omega_on_direct_solution_ask: bool = False
    description: str = ""
