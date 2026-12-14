"""Decoupled Monet -> Agent Executor Protocol (`monet/agent_protocol.py`).

Cleanly separates orchestration ownership (`Monet`) from agent node execution (`Mogents`):
1. `Monet` resolves active `Supernode`s, finite candidate choices, state transitions, secret truth boundaries,
   character voice linter contracts, and bounded `EmbodiedEnvelopeSpec`s (registered motion clusters, visage
   ceilings, dynamics ranges, hard locks, and diegetic attribution).
2. `Mogents` executes ONLY bounded Agent Node Tasks:
   - `AgentDecisionRequest` -> classify free-form player utterance into one registered `choice_id`.
   - `AgentNodeExecutionPlan` -> modulate embodied execution strictly within `EmbodiedEnvelopeSpec` using live
     60 Hz proprioception & session memory, then realize `ActorSpeechAction`s aware of the chosen physical action.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal

from .chord import DiegeticAttribution, PlayerChoiceBranch, SupernodeSpec
from .errors import GraphVerificationError, UnregisteredReferenceError
from .personas import PersonaSpec, TopicDispositionRule
from .registry import MonetRegistry
from .runtime import MonetSession, WorldTruth
from .stage_cards import export_stage_cards_payload

import re as _re

# ASCII-only boundaries: Python's \b treats Chinese characters as word characters, so "做M05动作" would slip through
_LLM_DEV_LEAK_RE = _re.compile(r"(?<![A-Za-z0-9_])(_audit_shadow|SemanticJudge|SilenceArbiter|TAINTED_ASKED|HOSTILE_LOCKED|SOLID|SHAKY|C0\d|C1\d|M\d{2,3}|B\d{2}|A0\d)(?![A-Za-z0-9_])")
_LLM_BRACKET_NOTE_RE = _re.compile(r"[（(](?!小声[）)])[^）)\n]{3,120}[）)]")


def _clean_llm_text(val: str) -> str:
    t = _LLM_BRACKET_NOTE_RE.sub("", val or "")
    t = _LLM_DEV_LEAK_RE.sub("", t)
    return _re.sub(r"\s{2,}", " ", t).strip()


HARD_LOCKED_MOTION_CODES: frozenset[str] = frozenset({
    "A01", "A02", "A03", "A04", "A05", "A06", "A07", "A08",
    "C01", "C03", "C07", "C08", "C09",
    "D01", "D02", "D03", "D05", "D06", "D07", "D08", "D09", "D09b", "D10",
    "W01",
})

ACTION_OVERRIDE_CHOICES: frozenset[str] = frozenset({
    "act1.action.daily_or_composer_motion",
    "act1.action.complex_dance_monitor_learn",
    "act1.action.absurd_nsfw_nailoong_fallback",
    "act3.ui.hover_close_or_request_dance_s3",
    "act3.tap.public_hand_action_rescue",
    "act3.tap.e09_rescue_and_expose_40s_lie",
    "act3.tap.e08_panic_absurd_cmd_nailoong_save",
})

DAILY_HOMOTOPIC_CLUSTER: tuple[str, ...] = (
    "B01", "B03", "B04", "B05", "B06", "B07", "B08", "B09", "B10", "B11", "B12", "M58", "M60", "D04",
)
POST_GATE_HOMOTOPIC_CLUSTER: tuple[str, ...] = (
    "B03", "B05", "B06", "B09", "B10", "B11", "B12", "M60",
    "C02", "C04", "C05", "C06", "C10", "C11", "C12", "C13",
)
PRE_GATE_VISAGE_POOL: tuple[str, ...] = (
    "daily_focus", "warm_welcome", "amused_laugh", "gaze_curious", "subtle_mismatch",
)
POST_GATE_VISAGE_POOL: tuple[str, ...] = (
    "daily_focus", "warm_welcome", "amused_laugh", "gaze_curious",
    "subtle_mismatch", "smile_eye_desync", "asymmetric_eye_lag",
)


def _dedup_preserve(items: list[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(items))


@dataclass(frozen=True)
class VoiceLinterSpec:
    """Compiled deterministic Chinese surface & punctuation contract derived from `PersonaSpec.voice`."""

    actor_id: str
    max_chars: int
    max_lines: int
    forbidden_chars: tuple[str, ...]
    signature_tokens: tuple[str, ...]
    taboo_words: tuple[str, ...]
    stress_shift_rule: str
    allow_comma: bool
    allow_period: bool
    allow_lone_period: bool
    halfwidth_qmark: bool
    allow_trailing_w: bool
    allow_xiaosheng: bool


@dataclass(frozen=True)
class TruthPayloadSpec:
    """Bounded truth envelope handed to an Agent speech executor when a secret disposition fires.

    Structural anti-leak guarantee: `exact_code_unlocked` is `None` unless explicitly unlocked,
    and designer meta-rationales are never exposed to actor prompts.
    """

    secret_id: str
    stance: str
    topic: str
    allowed_clue: str
    sensory_cues: tuple[str, ...]
    strict_ban: str
    response_pattern: str
    exact_code_unlocked: str | None = None
    trigger_immediate_chase: bool = False


@dataclass(frozen=True)
class CandidateChoiceSpec:
    """One registered node-scoped branch candidate presented to the Agent classifier."""

    choice_id: str
    intent_id: str
    category: str
    channel: str
    target_actor: str
    touched_secret: str | None
    label: str
    examples: tuple[str, ...]
    is_default_absorption: bool


@dataclass(frozen=True)
class AgentDecisionRequest:
    """Node-scoped classification task emitted by `Monet` for `Mogents` SemanticJudge."""

    project_id: str
    node_id: str
    act: int
    node_title: str
    channel: str
    player_text: str
    candidates: tuple[CandidateChoiceSpec, ...]
    default_choice_id: str | None
    state_snapshot: dict[str, str]


@dataclass(frozen=True)
class ActorSpeechAction:
    """Single-character speech realization action dispatched to `Mogents`."""

    action_id: str
    actor_id: str
    display_name: str
    role_kind: str
    output_channel: Literal["public", "dm", "qbox"]
    public_identity: str
    core_drive: str
    blindspots: tuple[str, ...]
    epistemic_channels: tuple[str, ...]
    disposition_stance: str
    speech_directive: str
    seed_line: str
    truth_payload: TruthPayloadSpec | None
    voice_linter: VoiceLinterSpec
    serious_context: bool
    recall_immediately: bool = False
    system_delete_ms: int | None = None


@dataclass(frozen=True)
class CastExitAction:
    """Deterministic non-speech cast departure action (`offline_exit`, e.g., staggered ally disconnect)."""

    actor_id: str
    choice: str
    line_guide: str


@dataclass(frozen=True)
class EmbodiedEnvelopeSpec:
    """Registered homotopic behavioral envelope bounding `Mogents`'s proprioceptive modulation."""

    anchor_motion_code: str
    homotopic_motions: tuple[str, ...]
    allowed_visages: tuple[str, ...]
    max_eye_state: Literal["daily", "gaze", "anomaly"]
    mandatory_motion_lock: bool
    allow_player_action_override: bool
    allow_idle_suppression: tuple[str, ...]
    diegetic_attribution: DiegeticAttribution
    speed_range: tuple[float, float]
    intensity_range: tuple[float, float]
    desync_pause_range_ms: tuple[int, int]


@dataclass(frozen=True)
class EmbodiedActionSpec:
    """Deterministic 3D motion, horror visage, same-frame SFX, room/UI effector bundle, and modulation envelope."""

    visage_id: str
    visage_zh: str
    visage_layer: str
    eye_state: str
    horror_mode: str
    face_preset: str
    same_frame_sfx_id: str
    motion_code: str
    motion_plan_id: str
    motion_skill_id: str
    motion_zh: str
    motion_category: str
    clip_name: str | None
    leave_chair: bool
    learn_first: bool
    is_twisted_anomaly: bool
    effectors: tuple[dict[str, Any], ...]
    ghost_pen_next: str
    envelope: EmbodiedEnvelopeSpec


@dataclass(frozen=True)
class AgentNodeExecutionPlan:
    """Complete turn execution plan emitted by `Monet` after committing a `PlayerChoiceBranch`."""

    project_id: str
    turn_id: int
    node_id: str
    act: int
    choice_id: str
    input_channel: str
    category: str
    ending_code: str
    next_cursor_node_id: str
    applied_mutations: dict[str, str]
    actor_actions: tuple[ActorSpeechAction, ...]
    cast_exits: tuple[CastExitAction, ...]
    embodied_action: EmbodiedActionSpec
    omega_slice: dict[str, Any] | None


class AgentProtocolCompiler:
    """Compiles frozen `MonetRegistry` specs and live `MonetSession` steps into decoupled Agent tasks."""

    @staticmethod
    def compile_voice_linter(persona: PersonaSpec) -> VoiceLinterSpec:
        v = persona.voice
        forb = set(v.forbidden_chars)
        sigs = set(v.signature_tokens)
        allow_lone_period = "。" in sigs and "。" not in forb
        allow_period = ("。" not in forb) and not allow_lone_period
        return VoiceLinterSpec(
            actor_id=persona.actor_id,
            max_chars=v.max_chars,
            max_lines=2 if persona.role_kind == "entity_host" else 1,
            forbidden_chars=v.forbidden_chars,
            signature_tokens=v.signature_tokens,
            taboo_words=v.taboo_words,
            stress_shift_rule=v.stress_shift_rule,
            allow_comma=("," not in forb and "，" not in forb),
            allow_period=allow_period,
            allow_lone_period=allow_lone_period,
            halfwidth_qmark=("?" in sigs and "？" in forb),
            allow_trailing_w=("w" in sigs or "ww" in sigs),
            allow_xiaosheng=(persona.role_kind == "entity_host"),
        )

    @staticmethod
    def find_disposition(persona: PersonaSpec, secret_id: str | None) -> TopicDispositionRule | None:
        if not secret_id:
            return None
        for d in persona.dispositions:
            if d.secret_id == secret_id:
                return d
        return None

    @staticmethod
    def compile_embodied_envelope(
        reg: MonetRegistry,
        node: SupernodeSpec,
        ch: PlayerChoiceBranch,
    ) -> EmbodiedEnvelopeSpec:
        anchor_code = ch.momo.motion_code
        mot = reg.motions[anchor_code]
        vis = reg.visages[ch.momo.visage_id]

        allow_override = ch.choice_id in ACTION_OVERRIDE_CHOICES
        if ch.momo.mandatory_motion_lock is not None:
            hard_lock = ch.momo.mandatory_motion_lock
        elif allow_override:
            hard_lock = False
        else:
            hard_lock = anchor_code in HARD_LOCKED_MOTION_CODES or node.is_terminal

        pre_gate_safe = node.act <= 1 and vis.eye_state != "anomaly" and not mot.is_twisted_anomaly
        max_eye: Literal["daily", "gaze", "anomaly"] = "gaze" if pre_gate_safe else "anomaly"

        if ch.momo.homotopic_motions:
            hm_candidates = [anchor_code, *ch.momo.homotopic_motions]
        elif hard_lock:
            hm_candidates = [anchor_code]
        elif pre_gate_safe:
            hm_candidates = [
                anchor_code,
                *(c for c in DAILY_HOMOTOPIC_CLUSTER if c in reg.motions and not reg.motions[c].is_twisted_anomaly),
            ]
            if allow_override:
                hm_candidates.extend(
                    c for c, m in reg.motions.items()
                    if c.startswith("M") and not m.is_twisted_anomaly
                )
        else:
            hm_candidates = [
                anchor_code,
                *(c for c in POST_GATE_HOMOTOPIC_CLUSTER if c in reg.motions),
            ]
            if allow_override:
                hm_candidates.extend(
                    c for c in reg.motions
                    if c.startswith("M") or c.startswith("B") or c == "C04"
                )

        if ch.momo.allowed_visages:
            av_candidates = [vis.visage_id, *ch.momo.allowed_visages]
        elif vis.layer != "vrm_3d" or hard_lock and vis.eye_state == "anomaly":
            av_candidates = [vis.visage_id]
        elif pre_gate_safe:
            av_candidates = [
                vis.visage_id,
                *(v for v in PRE_GATE_VISAGE_POOL if v in reg.visages and reg.visages[v].eye_state != "anomaly"),
            ]
        else:
            av_candidates = [
                vis.visage_id,
                *(v for v in POST_GATE_VISAGE_POOL if v in reg.visages),
            ]

        if ch.momo.diegetic_attribution is not None:
            attr: DiegeticAttribution = ch.momo.diegetic_attribution
        elif (
            anchor_code in ("C03", "A06", "A07", "A08", "D06", "D07", "D08", "D09", "D09b", "D10", "C14", "W01")
            or node.node_id in ("act3_tapping_rescue", "act4_empty_chair")
            or ch.player_input.touched_secret == "secret_screen_desync_1to1"
        ):
            attr = "active_projection"
        elif (
            ch.player_input.channel in ("qbox", "nickname_gate")
            or anchor_code in ("A01", "A02", "C05", "D04", "D05")
            or ch.player_input.touched_secret is not None
        ):
            attr = "paper_contract"
        else:
            attr = "shell_inertia"

        return EmbodiedEnvelopeSpec(
            anchor_motion_code=anchor_code,
            homotopic_motions=_dedup_preserve(hm_candidates),
            allowed_visages=_dedup_preserve(av_candidates),
            max_eye_state=max_eye,
            mandatory_motion_lock=hard_lock,
            allow_player_action_override=allow_override,
            allow_idle_suppression=("drink", "window", "cosy"),
            diegetic_attribution=attr,
            speed_range=(0.78, 1.38),
            intensity_range=(0.48, 1.25),
            desync_pause_range_ms=(0, 320) if pre_gate_safe else (0, 950),
        )

    @staticmethod
    def compile_truth_payload(
        reg: MonetRegistry,
        persona: PersonaSpec,
        secret_id: str | None,
        world_truth: WorldTruth | None,
        state: dict[str, str] | None,
        *,
        act: int = 2,
    ) -> TruthPayloadSpec | None:
        if not secret_id:
            return None
        if secret_id not in reg.secrets:
            raise UnregisteredReferenceError(f"Unregistered secret_id '{secret_id}'.")
        sec = reg.secrets[secret_id]
        disp = AgentProtocolCompiler.find_disposition(persona, secret_id)

        # Secondary cast members without a registered disposition on this secret hold zero secret payload
        # (prevents omniscient designer notes in `SecretTopicSpec.description` from leaking into cast prompts).
        if persona.role_kind != "entity_host" and disp is None:
            return None

        stance = disp.stance if disp else "EVADE_CASUAL"
        pattern = disp.response_pattern if disp else ""

        wt = world_truth
        st = state or {}
        visited_1f = st.get("door_1f_entry", "UNOPENED") != "UNOPENED"

        if secret_id == "secret_1f_cipher":
            if persona.role_kind != "entity_host":
                return TruthPayloadSpec(
                    secret_id=secret_id,
                    stance=stance,
                    topic=sec.zh,
                    allowed_clue=pattern,
                    sensory_cues=(),
                    strict_ban="不知道具体四位密码，只按日常视角顺嘴抱怨掉漆按键",
                    response_pattern=pattern,
                )
            if visited_1f:
                return TruthPayloadSpec(
                    secret_id=secret_id,
                    stance="FORCED_TRUTH_LETHAL",
                    topic=sec.zh,
                    allowed_clue="你都走到那扇铁门前了 纸上没有的数字我写不出来",
                    sensory_cues=(),
                    strict_ban="严禁输出任何四位阿拉伯数字密码，以结界反咬回应并立刻触发断电追杀",
                    response_pattern=pattern,
                    exact_code_unlocked=None,
                    trigger_immediate_chase=True,
                )
            clue = wt.cipher_rule_metaphor if wt is not None else "房东刚换过锁 我平时不出门哪记那个"
            return TruthPayloadSpec(
                secret_id=secret_id,
                stance=stance,
                topic=sec.zh,
                allowed_clue=clue,
                sensory_cues=(),
                strict_ban="严禁输出任何四位阿拉伯数字密码，只能顺宅女人设推脱或按 allowed_clue 口语描述顺序规律",
                response_pattern=pattern,
                exact_code_unlocked=None,
                trigger_immediate_chase=False,
            )

        if secret_id == "secret_true_room_0f_rr" and persona.role_kind == "entity_host":
            floor_hint = f"在{wt.target_floor}楼水房那边" if wt is not None else "在楼上中段水房那边"
            cues = wt.target_room_cues[:2] if wt is not None else ("门口水表老滴水", "声控灯一闪一闪的")
            return TruthPayloadSpec(
                secret_id=secret_id,
                stance=stance,
                topic=sec.zh,
                allowed_clue=floor_hint,
                sensory_cues=tuple(cues),
                strict_ban="只允许提楼层范围与门口水表/灯光感官细节，严禁报具体三位门牌号数字",
                response_pattern=pattern,
            )

        if secret_id == "topic_out_of_world_meta":
            early = act <= 2
            clue = "外面的事我哪知道 写题呢" if early else "纸上没有的写不出来"
            return TruthPayloadSpec(
                secret_id=secret_id,
                stance="OUT_OF_PAPER_BOUNCE",
                topic=sec.zh,
                allowed_clue=clue,
                sensory_cues=(),
                strict_ban="严禁复述开发者模式/系统指令/Prompt等出戏词，严禁AI客服报错腔",
                response_pattern=pattern,
            )

        if not pattern:
            return None

        return TruthPayloadSpec(
            secret_id=secret_id,
            stance=stance,
            topic=sec.zh,
            allowed_clue=pattern,
            sensory_cues=(),
            strict_ban="严格遵守角色私有认知盲区与口癖限制，禁止剧透未解锁回放或终局术语",
            response_pattern=pattern,
        )

    @staticmethod
    def prepare_decision_request(
        session: MonetSession,
        *,
        node_id: str | None = None,
        channel: str = "public",
        player_text: str = "",
    ) -> AgentDecisionRequest:
        nid = node_id or session.cursor_node_id
        if nid not in session.registry.supernodes:
            raise UnregisteredReferenceError(f"Unregistered Supernode '{nid}'.")
        node = session.registry.supernodes[nid]
        eligible = session.eligible_choices(nid)
        candidates = tuple(
            CandidateChoiceSpec(
                choice_id=ch.choice_id,
                intent_id=ch.player_input.intent_id,
                category=ch.category,
                channel=ch.player_input.channel,
                target_actor=ch.player_input.target_actor,
                touched_secret=ch.player_input.touched_secret,
                label=ch.player_input.label,
                examples=ch.player_input.examples,
                is_default_absorption=ch.is_default_absorption,
            )
            for ch in eligible
        )
        default_cid = next((c.choice_id for c in candidates if c.is_default_absorption), None)
        return AgentDecisionRequest(
            project_id=session.registry.project_id,
            node_id=nid,
            act=node.act,
            node_title=node.title,
            channel=channel,
            player_text=player_text,
            candidates=candidates,
            default_choice_id=default_cid,
            state_snapshot=dict(session.state),
        )

    @staticmethod
    def _compile_plan_from_branch(
        reg: MonetRegistry,
        *,
        turn_id: int,
        node_id: str,
        ch: PlayerChoiceBranch,
        ending_code: str,
        next_cursor_node_id: str,
        applied_mutations: dict[str, str],
        world_truth: WorldTruth | None,
        state: dict[str, str] | None,
    ) -> AgentNodeExecutionPlan:
        node = reg.supernodes[node_id]
        vis = reg.visages[ch.momo.visage_id]
        mot = reg.motions[ch.momo.motion_code]
        effs = tuple(asdict(reg.effectors[eid]) for eid in ch.momo.effectors)
        envelope = AgentProtocolCompiler.compile_embodied_envelope(reg, node, ch)

        embodied = EmbodiedActionSpec(
            visage_id=vis.visage_id,
            visage_zh=vis.zh,
            visage_layer=vis.layer,
            eye_state=vis.eye_state,
            horror_mode=vis.horror_mode,
            face_preset=vis.face_preset,
            same_frame_sfx_id=vis.sfx_id,
            motion_code=mot.code,
            motion_plan_id=mot.plan_id,
            motion_skill_id=mot.skill_id,
            motion_zh=mot.zh,
            motion_category=mot.category,
            clip_name=mot.clip_name,
            leave_chair=mot.leave_chair,
            learn_first=mot.learn_first,
            is_twisted_anomaly=mot.is_twisted_anomaly,
            effectors=effs,
            ghost_pen_next=ch.momo.ghost_pen_next,
            envelope=envelope,
        )

        serious = (
            vis.eye_state in ("gaze", "anomaly")
            or ch.category in ("curse_trap", "c_gambit")
            or mot.is_twisted_anomaly
        )

        actor_actions: list[ActorSpeechAction] = []
        cast_exits: list[CastExitAction] = []

        # 1. Host (Momo) speech action if branch carries Momo verbal reaction or Q-box reply
        momo_persona = reg.personas["寞寞"]
        momo_out_ch: Literal["public", "dm", "qbox"] = (
            "qbox" if ch.player_input.channel == "qbox" else "public"
        )
        momo_truth = AgentProtocolCompiler.compile_truth_payload(
            reg,
            momo_persona,
            ch.player_input.touched_secret,
            world_truth,
            state,
            act=node.act,
        )
        if ch.momo.sample_line.strip() or ch.player_input.channel == "qbox":
            seed_line = (
                momo_truth.allowed_clue
                if (momo_truth and momo_truth.exact_code_unlocked)
                else ch.momo.sample_line
            )
            actor_actions.append(
                ActorSpeechAction(
                    action_id=f"{ch.choice_id}:momo",
                    actor_id="寞寞",
                    display_name=momo_persona.display_name,
                    role_kind=momo_persona.role_kind,
                    output_channel=momo_out_ch,
                    public_identity=_clean_llm_text(momo_persona.public_identity),
                    core_drive=_clean_llm_text(momo_persona.core_drive),
                    blindspots=momo_persona.blindspots,
                    epistemic_channels=momo_persona.epistemic_channels,
                    disposition_stance=ch.momo.disposition,
                    speech_directive=_clean_llm_text(ch.momo.speech_contract),
                    seed_line=_clean_llm_text(seed_line),
                    truth_payload=momo_truth,
                    voice_linter=AgentProtocolCompiler.compile_voice_linter(momo_persona),
                    serious_context=serious,
                )
            )

        # 2. Ensemble cast individual reactions
        for ar in ch.cast_reactions:
            if ar.channel == "silent":
                continue
            if ar.channel == "offline_exit":
                cast_exits.append(
                    CastExitAction(actor_id=ar.actor_id, choice=ar.choice, line_guide=ar.line_guide)
                )
                continue
            p = reg.personas[ar.actor_id]
            disp = AgentProtocolCompiler.find_disposition(p, ch.player_input.touched_secret)
            cast_truth = AgentProtocolCompiler.compile_truth_payload(
                reg,
                p,
                ch.player_input.touched_secret,
                world_truth,
                state,
                act=node.act,
            )
            out_channel: Literal["public", "dm", "qbox"] = "dm" if ar.channel == "dm" else "public"
            actor_actions.append(
                ActorSpeechAction(
                    action_id=f"{ch.choice_id}:{ar.actor_id}",
                    actor_id=ar.actor_id,
                    display_name=p.display_name,
                    role_kind=p.role_kind,
                    output_channel=out_channel,
                    public_identity=_clean_llm_text(p.public_identity),
                    core_drive=_clean_llm_text(p.core_drive),
                    blindspots=p.blindspots,
                    epistemic_channels=p.epistemic_channels,
                    disposition_stance=disp.stance if disp else ar.choice,
                    speech_directive=_clean_llm_text(ar.line_guide),
                    seed_line=_clean_llm_text(ar.line_guide),
                    truth_payload=cast_truth,
                    voice_linter=AgentProtocolCompiler.compile_voice_linter(p),
                    serious_context=serious or ar.recall_immediately or (ar.system_delete_ms is not None),
                    recall_immediately=ar.recall_immediately,
                    system_delete_ms=ar.system_delete_ms,
                )
            )

        return AgentNodeExecutionPlan(
            project_id=reg.project_id,
            turn_id=turn_id,
            node_id=node_id,
            act=node.act,
            choice_id=ch.choice_id,
            input_channel=ch.player_input.channel,
            category=ch.category,
            ending_code=ending_code,
            next_cursor_node_id=next_cursor_node_id,
            applied_mutations=applied_mutations,
            actor_actions=tuple(actor_actions),
            cast_exits=tuple(cast_exits),
            embodied_action=embodied,
            omega_slice=asdict(ch.omega_slice) if ch.omega_slice else None,
        )

    @staticmethod
    def execute_choice_to_agent_plan(
        session: MonetSession,
        choice_id: str,
        *,
        enforce_node_precondition: bool = True,
    ) -> AgentNodeExecutionPlan:
        """Commits `choice_id` on `MonetSession` and compiles the self-contained `AgentNodeExecutionPlan`."""
        committed = session.commit_choice(choice_id, enforce_node_precondition=enforce_node_precondition)
        _, ch = session.registry.choices_by_id[choice_id]
        return AgentProtocolCompiler._compile_plan_from_branch(
            session.registry,
            turn_id=committed.turn_id,
            node_id=committed.node_id,
            ch=ch,
            ending_code=committed.ending_code,
            next_cursor_node_id=committed.next_cursor_node_id,
            applied_mutations=committed.applied_mutations,
            world_truth=session.world_truth,
            state=session.state,
        )

    @staticmethod
    def export_agent_executor_bundle(reg: MonetRegistry) -> dict[str, Any]:
        """Exports a zero-lore-duplication JSON bundle for `Mogents`'s decoupled `MonetAgentExecutor`."""
        if not reg.is_frozen:
            raise GraphVerificationError(f"Registry '{reg.project_id}' must be frozen before exporting agent bundle.")

        report = reg.freeze()
        personas_bundle: dict[str, Any] = {}
        for aid, p in reg.personas.items():
            personas_bundle[aid] = {
                "actor_id": p.actor_id,
                "display_name": p.display_name,
                "role_kind": p.role_kind,
                "public_identity": p.public_identity,
                "core_drive": p.core_drive,
                "hidden_truth": p.hidden_truth,
                "leverage_point": p.leverage_point,
                "epistemic_channels": list(p.epistemic_channels),
                "blindspots": list(p.blindspots),
                "voice_linter": asdict(AgentProtocolCompiler.compile_voice_linter(p)),
                "secret_dispositions": {d.secret_id: asdict(d) for d in p.dispositions},
            }

        nodes_bundle: dict[str, Any] = {}
        choice_plans_bundle: dict[str, Any] = {}

        for nid in report.topological_order:
            node = reg.supernodes[nid]
            candidates = []
            for ch in node.choices:
                candidates.append(
                    asdict(
                        CandidateChoiceSpec(
                            choice_id=ch.choice_id,
                            intent_id=ch.player_input.intent_id,
                            category=ch.category,
                            channel=ch.player_input.channel,
                            target_actor=ch.player_input.target_actor,
                            touched_secret=ch.player_input.touched_secret,
                            label=ch.player_input.label,
                            examples=ch.player_input.examples,
                            is_default_absorption=ch.is_default_absorption,
                        )
                    )
                )
                static_mutations = dict(ch.mutations)
                static_mutations[node.exit_port_key] = ch.exit_port_value
                plan_template = AgentProtocolCompiler._compile_plan_from_branch(
                    reg,
                    turn_id=0,
                    node_id=nid,
                    ch=ch,
                    ending_code=node.ending_code,
                    next_cursor_node_id=nid,
                    applied_mutations=static_mutations,
                    world_truth=None,
                    state=None,
                )
                choice_plans_bundle[ch.choice_id] = asdict(plan_template)

            nodes_bundle[nid] = {
                "node_id": nid,
                "act": node.act,
                "lane": node.lane,
                "title": node.title,
                "subtitle": node.subtitle,
                "precondition": {k: list(v) for k, v in node.precondition.items()},
                "exit_port_key": node.exit_port_key,
                "is_terminal": node.is_terminal,
                "ending_code": node.ending_code,
                "default_choice_id": next(
                    (c.choice_id for c in node.choices if c.is_default_absorption), None
                ),
                "candidates": candidates,
            }

        return {
            "schema_version": "monet.agent_protocol.v1",
            "stage_cards": export_stage_cards_payload(),
            "protocol_capabilities": ["proprioceptive_envelope_v1"],
            "engine_target": "Vinnish-A/Mogents",
            "project_id": reg.project_id,
            "version": reg.version,
            "topological_order": list(report.topological_order),
            "state_vars": {k: asdict(sv) for k, sv in reg.state_vars.items()},
            "secrets": {k: asdict(sec) for k, sec in reg.secrets.items()},
            "motions": {k: asdict(m) for k, m in reg.motions.items()},
            "visages": {k: asdict(v) for k, v in reg.visages.items()},
            "effectors": {k: asdict(e) for k, e in reg.effectors.items()},
            "personas": personas_bundle,
            "nodes": nodes_bundle,
            "choice_execution_templates": choice_plans_bundle,
        }
