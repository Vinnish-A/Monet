"""Layer 2: Registered character personas, epistemic boundaries, voice fingerprints, and secret dispositions."""
from __future__ import annotations

from dataclasses import dataclass

DispositionStance = str
# Canonical disposition stances include:
# - "EVADE_CASUAL"          : 顺着日常宅女/自习语境打太极绕开，不暴露敌意
# - "GUARDED_COUNTER"       : 触碰逆鳞后停笔审视、反问动机或提前上锁
# - "DEFLECT_SENSORY"       : 契约限制不能撒谎，隐去核心数字但漏出周边感官细节
# - "FORCED_TRUTH_LETHAL"   : 既成事实封死借口，直吐硬真相并伴随追杀高代价
# - "OUT_OF_PAPER_BOUNCE"   : 画外现实问题按结界感弹回，零客服腔
# - "RIDE_MALICE"           : 听懂玩家的借刀/甩锅恶意，温柔点名顺水推舟放大恐惧
# - "SELF_POLICE_SUPPRESS"  : 老观众本能装瞎、打圆场或按压公屏对账
# - "PRIVATE_WARN_OR_SEVER" : 私聊极短警告，玩家若公屏泄密则当场断联
# - "IMMUNE_MORAL_PLEA"     : 务实装死，对道德说教或无筹码劝说 100% 免疫
# - "YIELD_ON_LEVERAGE"     : 退路被实证或把柄焊死时止损妥协


@dataclass(frozen=True)
class VoiceContract:
    """Deterministic spoken-Chinese fingerprint compiled directly into Mogents ChineseSurfaceLinter."""

    max_chars: int
    forbidden_chars: tuple[str, ...]
    signature_tokens: tuple[str, ...]
    stress_shift_rule: str
    taboo_words: tuple[str, ...] = ("拜拜", "再见", "886", "先下了")


@dataclass(frozen=True)
class TopicDispositionRule:
    """How a specific character is predisposed to react when a player probes a registered SecretTopic."""

    secret_id: str
    knows_truth: bool
    stance: DispositionStance
    rationale: str
    response_pattern: str
    default_visage_id: str | None = None
    default_motion_code: str | None = None


@dataclass(frozen=True)
class PersonaSpec:
    """First-class registered character persona bound directly into the Monet orchestration graph."""

    actor_id: str
    display_name: str
    role_kind: Literal_RoleKind
    public_identity: str
    core_drive: str
    hidden_truth: str
    leverage_point: str
    epistemic_channels: tuple[str, ...]
    blindspots: tuple[str, ...]
    voice: VoiceContract
    dispositions: tuple[TopicDispositionRule, ...] = ()


from typing import Literal
Literal_RoleKind = Literal["entity_host", "living_regular", "dead_remnant"]
