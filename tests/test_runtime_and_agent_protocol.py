"""Tests for Monet's decoupled finite-state runtime (`MonetSession`) and Agent Protocol (`AgentProtocolCompiler`)."""
from __future__ import annotations

import pytest

from monet import (
    AgentProtocolCompiler,
    MonetSession,
    StateDomainError,
    UnregisteredReferenceError,
    export_agent_executor_bundle,
    project_omega_bright_space,
)
from monet.catalog.momo_v5 import build_momo_v5_registry


def test_monet_session_fail_fast_on_unregistered_keys_and_choices() -> None:
    reg = build_momo_v5_registry()
    reg.freeze()
    sess = MonetSession(reg, seed=1030)

    with pytest.raises(UnregisteredReferenceError):
        sess.get_state("nonexistent_state_var")

    with pytest.raises(UnregisteredReferenceError):
        sess.set_state("nonexistent_state_var", "ANY")

    with pytest.raises(StateDomainError):
        sess.set_state("seed_ready", "OUT_OF_DOMAIN_VALUE")

    with pytest.raises(UnregisteredReferenceError):
        sess.commit_choice("unregistered.choice.id")


def test_cross_reload_omega_shadow_audit_blocks_save_scumming() -> None:
    reg = build_momo_v5_registry()
    reg.freeze()
    sess = MonetSession(reg, seed=2026)

    # Save clean checkpoint before asking Q-box for room clue
    snap = sess.save_checkpoint()
    assert sess.get_state("qbox_solution_clean") == "CLEAN"

    # Commit the registered Q-box branch asking directly for her room number (0F:RR)
    sess.set_state("qbox_lock_mode", "BIXIAN_BOARD")
    plan = AgentProtocolCompiler.execute_choice_to_agent_plan(
        sess,
        "act2.secret.ask_her_room_number_directly",
        enforce_node_precondition=False,
    )
    assert sess.get_state("qbox_solution_clean") == "TAINTED_ASKED"
    assert any(a.actor_id == "寞寞" and a.output_channel == "qbox" for a in plan.actor_actions)

    # Reload pre-ask checkpoint: omega_audit taint MUST survive!
    sess.restore_checkpoint(snap)
    assert sess.get_state("qbox_solution_clean") == "TAINTED_ASKED"

    # Even if every other lock is clean and 1F PIN is entered on first try, pushing true room downgrades to C
    sess.set_state("vod_day0_unlocked", "WATCHED_TRUTH_LOCKED")
    assert sess.verify_1f_door(sess.world_truth.door_1f_password) == "FIRST_TRY_BLIND"
    verdict = sess.verify_omega_eligibility(sess.world_truth.day0_duration_room)
    assert not verdict.eligible
    assert verdict.ending_code == "C"
    assert "qbox_solution_clean" in verdict.failed_reasons


def test_agent_protocol_truth_payload_never_leaks_1f_cipher_before_underworld() -> None:
    reg = build_momo_v5_registry()
    reg.freeze()
    sess = MonetSession(reg, seed=1030)

    # 1. Before entering 1F underworld: truth payload exposes metaphor only, exact_code_unlocked is None
    sess.set_state("qbox_lock_mode", "BIXIAN_BOARD")
    plan_early = AgentProtocolCompiler.execute_choice_to_agent_plan(
        sess,
        "act2.secret.ask_1f_cipher_casual",
        enforce_node_precondition=False,
    )
    momo_act = next(a for a in plan_early.actor_actions if a.actor_id == "寞寞")
    assert momo_act.truth_payload is not None
    assert momo_act.truth_payload.exact_code_unlocked is None
    assert sess.world_truth.door_1f_password not in momo_act.truth_payload.allowed_clue
    assert not momo_act.truth_payload.trigger_immediate_chase

    # 2. Out-of-world Q-box question uses OUT_OF_PAPER_BOUNCE without tainting a clean session's omega_audit
    clean_sess = MonetSession(reg, seed=1030)
    plan_meta = AgentProtocolCompiler.execute_choice_to_agent_plan(
        clean_sess,
        "act1.qbox.ask_out_of_world_early",
        enforce_node_precondition=False,
    )
    meta_act = next(a for a in plan_meta.actor_actions if a.actor_id == "寞寞")
    assert meta_act.truth_payload is not None
    assert meta_act.truth_payload.stance == "OUT_OF_PAPER_BOUNCE"
    assert clean_sess.get_state("qbox_solution_clean") == "CLEAN"

    # 3. After retreating from 1F underworld: FORCED_TRUTH_LETHAL unlocks exact code + immediate chase
    clean_sess.verify_1f_door("", used_mailbox_key=True)
    retreat_truth = AgentProtocolCompiler.compile_truth_payload(
        reg,
        reg.personas["寞寞"],
        "secret_1f_cipher",
        clean_sess.world_truth,
        clean_sess.state,
        act=5,
    )
    assert retreat_truth is not None
    assert retreat_truth.stance == "FORCED_TRUTH_LETHAL"
    assert retreat_truth.exact_code_unlocked is None
    assert clean_sess.world_truth.door_1f_password not in retreat_truth.allowed_clue
    assert retreat_truth.trigger_immediate_chase is True


def test_clean_4_lock_omega_run_and_agent_bundle_export() -> None:
    reg = build_momo_v5_registry()
    reg.freeze()
    sess = MonetSession(reg, seed=4096)

    req = AgentProtocolCompiler.prepare_decision_request(
        sess,
        node_id="act0_seed_slot",
        channel="physical_ui",
        player_text="新建空白存档",
    )
    assert req.node_id == "act0_seed_slot"
    assert any(c.choice_id == "act0.seed.fresh_slot" for c in req.candidates)

    AgentProtocolCompiler.execute_choice_to_agent_plan(sess, "act0.seed.fresh_slot")
    sess.set_state("vod_day0_unlocked", "WATCHED_TRUTH_LOCKED")
    assert sess.verify_1f_door(sess.world_truth.door_1f_password) == "FIRST_TRY_BLIND"

    verdict = sess.verify_omega_eligibility(sess.world_truth.target_room)
    assert verdict.eligible is True
    assert verdict.ending_code == "OMEGA"
    assert sess.get_state("ending_reached") == "ENDING_OMEGA"

    projected = project_omega_bright_space(
        reg,
        sess.choice_trace,
        run_seed=sess.world_truth.seed,
        door_1f_password=sess.world_truth.door_1f_password,
        day0_duration_room=sess.world_truth.day0_duration_room,
        worn_digits=list(sess.world_truth.worn_digits),
    )
    assert projected["mode"] == "OMEGA_BRIGHT_SPACE"
    assert projected["chosen_branch_ids"] == ["act0.seed.fresh_slot"]

    bundle = export_agent_executor_bundle(reg)
    assert bundle["schema_version"] == "monet.agent_protocol.v1"
    assert len(bundle["nodes"]) == 40
    assert len(bundle["choice_execution_templates"]) == 126
    assert bundle["personas"]["芝士焗饭"]["voice_linter"]["halfwidth_qmark"] is True
    assert bundle["personas"]["27"]["voice_linter"]["allow_lone_period"] is True


def test_embodied_envelope_and_secondary_cast_zero_rationale_leak() -> None:
    reg = build_momo_v5_registry(freeze=True)
    bundle = export_agent_executor_bundle(reg)

    assert "proprioceptive_envelope_v1" in bundle["protocol_capabilities"]
    assert len(bundle["motions"]) == 155
    assert len(bundle["visages"]) == 15

    # Pre-gate Act 0 branch envelope cannot escalate to anomaly or twisted motions
    env_act0 = bundle["choice_execution_templates"]["act0.trust.adopt_cozy_composer"]["embodied_action"]["envelope"]
    assert env_act0["max_eye_state"] == "gaze"
    assert env_act0["mandatory_motion_lock"] is False
    assert "B03" in env_act0["homotopic_motions"]
    assert all(not bundle["motions"][m]["is_twisted_anomaly"] for m in env_act0["homotopic_motions"])

    # Hard-locked plot beat A02 cannot drift to other motions
    env_pen = bundle["choice_execution_templates"]["act1.pen.drag_return_to_palms"]["embodied_action"]["envelope"]
    assert env_pen["mandatory_motion_lock"] is True
    assert tuple(env_pen["homotopic_motions"]) == ("A02",)

    # Tapping rescue allows player hand-action override while keeping active_projection attribution
    env_tap = bundle["choice_execution_templates"]["act3.tap.public_hand_action_rescue"]["embodied_action"]["envelope"]
    assert env_tap["allow_player_action_override"] is True
    assert env_tap["diegetic_attribution"] == "active_projection"

    # Secondary cast without disposition on secret_problem_17_loop must receive truth_payload=None (zero designer leak)
    passer_plan = bundle["choice_execution_templates"]["act2.passer.quiet_witness_yehang_dm"]
    dead_act = next(a for a in passer_plan["actor_actions"] if a["actor_id"] == "死号残响")
    assert dead_act["truth_payload"] is None
