"""Tests enforcing Monet's zero-defensive-programming fail-fast registration invariants."""
from __future__ import annotations

import pytest

from monet import (
    ActorReaction,
    DuplicateRegistrationError,
    GraphVerificationError,
    MacroEdgeSpec,
    MomoTrack,
    MonetRegistry,
    MotionPrimitive,
    PersonaSpec,
    PlayerChoiceBranch,
    PlayerInputSpec,
    RegistryFrozenError,
    SecretTopicSpec,
    StateDomainError,
    StateVarSpec,
    SupernodeSpec,
    TopicDispositionRule,
    UnregisteredReferenceError,
    VisagePrimitive,
    VoiceContract,
)


def _minimal_base_registry() -> MonetRegistry:
    reg = MonetRegistry("unit_test", "Unit Test Registry")
    reg.register_motion(MotionPrimitive("B01", "b01_wave", "play_clip", "挥手", "daily", False))
    reg.register_visage(VisagePrimitive("daily_focus", "日常眼神", "vrm_3d", "daily", "none", "neutral_focus"))
    reg.register_state_var(StateVarSpec("gate", "测试门", ("INIT", "OPEN"), "INIT"))
    reg.register_secret(SecretTopicSpec("sec_pin", "一楼密码", "escape_puzzle", "seed"))
    reg.register_persona(
        PersonaSpec(
            actor_id="寞寞",
            display_name="寞寞",
            role_kind="entity_host",
            public_identity="自习主播",
            core_drive="留住凝视",
            hidden_truth="笔仙",
            leverage_point="有问必答",
            epistemic_channels=("public", "qbox"),
            blindspots=(),
            voice=VoiceContract(26, ("，",), ("呀",), "无标点"),
            dispositions=(
                TopicDispositionRule("sec_pin", True, "EVADE_CASUAL", "不自报门禁", "我不出门", "daily_focus", "B01"),
            ),
        )
    )
    return reg


def test_unregistered_motion_or_visage_fails_immediately() -> None:
    reg = _minimal_base_registry()

    with pytest.raises(UnregisteredReferenceError, match="unregistered motion_code 'M999'"):
        reg.register_supernode(
            SupernodeSpec(
                node_id="n1",
                act=0,
                lane=0,
                title="节点1",
                subtitle="测试",
                precondition={},
                exit_port_key="gate",
                is_terminal=True,
                choices=(
                    PlayerChoiceBranch(
                        choice_id="c1",
                        category="omega_pure",
                        guard={},
                        player_input=PlayerInputSpec("public", "hi", "打招呼", ("你好",)),
                        momo=MomoTrack("warm", "点头", "你好", "daily_focus", "M999"),
                        cast_reactions=(),
                        mutations={"gate": "OPEN"},
                        exit_port_value="OPEN",
                    ),
                ),
            )
        )


def test_unregistered_secret_or_cast_member_fails_immediately() -> None:
    reg = _minimal_base_registry()

    with pytest.raises(UnregisteredReferenceError, match="unregistered secret_id"):
        reg.register_persona(
            PersonaSpec(
                actor_id="芝士焗饭",
                display_name="芝士",
                role_kind="living_regular",
                public_identity="学生",
                core_drive="怕死",
                hidden_truth="逃跑",
                leverage_point="40秒",
                epistemic_channels=("public",),
                blindspots=(),
                voice=VoiceContract(20, ("，",), ("w",), "高压失w"),
                dispositions=(TopicDispositionRule("nonexistent_secret", False, "EVADE", "x", "y"),),
            )
        )

    with pytest.raises(UnregisteredReferenceError, match="unregistered actor_id '未注册路人'"):
        reg.register_supernode(
            SupernodeSpec(
                node_id="n1",
                act=0,
                lane=0,
                title="节点1",
                subtitle="测试",
                precondition={},
                exit_port_key="gate",
                is_terminal=True,
                choices=(
                    PlayerChoiceBranch(
                        choice_id="c1",
                        category="omega_pure",
                        guard={},
                        player_input=PlayerInputSpec("public", "hi", "打招呼", ("你好",)),
                        momo=MomoTrack("warm", "点头", "你好", "daily_focus", "B01"),
                        cast_reactions=(ActorReaction("未注册路人", "public", "greet", "你好"),),
                        mutations={"gate": "OPEN"},
                        exit_port_value="OPEN",
                    ),
                ),
            )
        )


def test_horror_visage_without_same_frame_sfx_is_rejected() -> None:
    reg = _minimal_base_registry()
    with pytest.raises(GraphVerificationError, match="requires_same_frame_sfx=True"):
        reg.register_visage(
            VisagePrimitive(
                visage_id="silent_scare_bug",
                zh="漏配音效的吓人鬼脸",
                layer="vrm_3d",
                eye_state="anomaly",
                horror_mode="gonjiam_possessed",
                face_preset="neutral_focus",
                requires_same_frame_sfx=True,
                sfx_id="none",
            )
        )


def test_out_of_domain_state_mutation_and_duplicate_id_fail_fast() -> None:
    reg = _minimal_base_registry()

    with pytest.raises(DuplicateRegistrationError):
        reg.register_motion(MotionPrimitive("B01", "dup", "play_clip", "重复", "daily", False))

    with pytest.raises(StateDomainError, match="outside finite domain"):
        reg.register_supernode(
            SupernodeSpec(
                node_id="n1",
                act=0,
                lane=0,
                title="节点1",
                subtitle="测试",
                precondition={},
                exit_port_key="gate",
                is_terminal=True,
                choices=(
                    PlayerChoiceBranch(
                        choice_id="c1",
                        category="omega_pure",
                        guard={},
                        player_input=PlayerInputSpec("public", "hi", "打招呼", ("你好",)),
                        momo=MomoTrack("warm", "点头", "你好", "daily_focus", "B01"),
                        cast_reactions=(),
                        mutations={"gate": "INVALID_ENUM_VALUE"},
                        exit_port_value="OPEN",
                    ),
                ),
            )
        )


def test_non_terminal_without_default_absorption_fails() -> None:
    reg = _minimal_base_registry()
    with pytest.raises(GraphVerificationError, match="is_default_absorption=True"):
        reg.register_supernode(
            SupernodeSpec(
                node_id="n_non_term",
                act=0,
                lane=0,
                title="非终局节点",
                subtitle="缺默认吸收桶",
                precondition={},
                exit_port_key="gate",
                is_terminal=False,
                choices=(
                    PlayerChoiceBranch(
                        choice_id="c_only_specific",
                        category="omega_pure",
                        guard={},
                        player_input=PlayerInputSpec("public", "hi", "打招呼", ("你好",)),
                        momo=MomoTrack("warm", "点头", "你好", "daily_focus", "B01"),
                        cast_reactions=(),
                        mutations={"gate": "OPEN"},
                        exit_port_value="OPEN",
                        is_default_absorption=False,
                    ),
                ),
            )
        )


def test_unregistered_or_pregate_anomaly_envelope_fails_fast() -> None:
    reg = _minimal_base_registry()
    reg.register_motion(
        MotionPrimitive("C99", "c99_anom", "play_clip", "异变动作", "horror", False, is_twisted_anomaly=True)
    )

    with pytest.raises(UnregisteredReferenceError, match="homotopic_motions references unregistered"):
        reg.register_supernode(
            SupernodeSpec(
                node_id="n_bad_hm",
                act=0,
                lane=0,
                title="错误同伦包络",
                subtitle="未注册动作",
                precondition={},
                exit_port_key="gate",
                is_terminal=True,
                choices=(
                    PlayerChoiceBranch(
                        choice_id="c_bad_hm",
                        category="omega_pure",
                        guard={},
                        player_input=PlayerInputSpec("public", "hi", "打招呼", ("你好",)),
                        momo=MomoTrack("warm", "点头", "你好", "daily_focus", "B01", homotopic_motions=("NO_SUCH_MOTION",)),
                        cast_reactions=(),
                        mutations={"gate": "OPEN"},
                        exit_port_value="OPEN",
                    ),
                ),
            )
        )

    # Pre-gate Act 0 daily branch illegally allowing a twisted anomaly motion in its envelope must fail at freeze()
    reg.register_supernode(
        SupernodeSpec(
            node_id="n_pregate_leak",
            act=0,
            lane=0,
            title="早幕越界包络",
            subtitle="门控前混入异变动作",
            precondition={},
            exit_port_key="gate",
            is_terminal=True,
            ending_code="OMEGA",
            choices=(
                PlayerChoiceBranch(
                    choice_id="c_pregate_leak",
                    category="omega_pure",
                    guard={},
                    player_input=PlayerInputSpec("public", "hi", "打招呼", ("你好",)),
                    momo=MomoTrack("warm", "点头", "你好", "daily_focus", "B01", homotopic_motions=("C99",), mandatory_motion_lock=False),
                    cast_reactions=(),
                    mutations={"gate": "OPEN"},
                    exit_port_value="OPEN",
                ),
            ),
        )
    )
    with pytest.raises(GraphVerificationError, match="Pre-gate choice 'c_pregate_leak'"):
        reg.freeze()
