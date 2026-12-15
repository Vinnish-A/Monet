"""Anti-jargon, anti-fake-space spoken grammar assertions, and interactive MonetDebugger tests."""
from __future__ import annotations

import re
import sys as _sys
from pathlib import Path as _Path

from monet import MonetDebugger, export_agent_executor_bundle, export_visualizer_payload
from monet.catalog.momo import build_momo_registry

_MOG = _Path(__file__).resolve().parents[2] / "Mogents"
if _MOG.is_dir() and str(_MOG) not in _sys.path:
    _sys.path.insert(0, str(_MOG))
from mogents.v6_stage_engine import V6SessionEngine  # noqa: E402

FORBIDDEN_BUNDLE_JARGON_RE = re.compile(
    r"(_audit_shadow|SemanticJudge|SilenceArbiter|TAINTED_ASKED|HOSTILE_LOCKED|"
    r"1-to-1|躯壳|排异|贴合好|赛博笔仙|认知镜像|暗渠|超节点|输入和弦|吸收桶|"
    r"枚举标签|硬前置|背板剧透|解耦|赋能|心流|"
    r"不是[^，。；\n]{1,20}而是)"
)

FORBIDDEN_STUTTER_RE = re.compile(
    r"(回放私聊回放私聊|历史回放私聊情报|抢回放死人回放私聊|4秒小林私聊回放私聊|"
    r"占据第0天原主播直播间的留在直播间里的存在|独立投射每人各自独立的画面|"
    r"/#\d|！）)"
)

FAKE_SPACE_COMMA_RE = re.compile(r"([\u4e00-\u9fff]\s+[\u4e00-\u9fff]|[wW?？。]\s+[\u4e00-\u9fff])")


def test_exported_bundles_preserve_design_notes_with_zero_jargon_stutter_or_fake_spaces() -> None:
    reg = build_momo_registry(freeze=True)
    bundle = export_agent_executor_bundle(reg)
    viz = export_visualizer_payload(reg)

    assert "stage_cards" in bundle
    assert set(bundle["stage_cards"]["momo_stage_cards"].keys()) == {
        "act1_daily_study",
        "act1_cheese_egg_window",
        "act2_3_uncanny_counter",
        "act4_5_possessive_entity",
    }

    # 1. Verify cast.py 1F cipher non-disclosure & clean tuple blindspots
    momo_persona = reg.personas["寞寞"]
    cipher_disp = next(d for d in momo_persona.dispositions if d.secret_id == "secret_1f_cipher")
    assert "我没点外卖呀" in cipher_disp.response_pattern
    assert "你又不出去，问这个干嘛" in cipher_disp.response_pattern
    assert "XXXX" not in cipher_disp.response_pattern
    assert "磨掉漆" not in cipher_disp.response_pattern

    for aid, p in reg.personas.items():
        assert isinstance(p.blindspots, tuple), f"{aid}.blindspots must be a tuple of strings"
        for text_val in (
            p.display_name,
            p.public_identity,
            p.core_drive,
            p.hidden_truth,
            p.leverage_point,
            p.voice.stress_shift_rule,
            *p.blindspots,
            *(d.rationale for d in p.dispositions),
            *(d.response_pattern for d in p.dispositions),
        ):
            assert not FORBIDDEN_STUTTER_RE.search(text_val), f"{aid} has mechanical stutter: {text_val}"
            assert not FORBIDDEN_BUNDLE_JARGON_RE.search(text_val), f"{aid} leaked jargon: {text_val}"

    # 2. Verify catalog sample_lines & ghost_pen_next have zero fake spaces substituting for commas
    #    while preserving normal Chinese parentheses in workbench design notes (label/speech_contract/cast_reactions)
    restored_spec_markers = {
        "同局再说第2次直接破纸弹手移出": False,
        "半分钟后撑不住偷偷匿名投问：小林走之前还生我气吗": False,
        "彻底丢失w口癖，第五幕筒子楼公告栏动态刷出芝士寻人启事": False,
        "按规矩先去追刚撒手者": False,
    }
    for sn in viz["supernodes"]:
        for field_val in (sn["title"], sn["subtitle"]):
            assert not FORBIDDEN_STUTTER_RE.search(field_val), f"{sn['node_id']} stutter: {field_val}"
        for ch in sn["choices"]:
            cid = ch["choice_id"]
            blob = " ".join(
                [
                    ch["player_input"]["label"],
                    ch["momo"]["speech_contract"],
                    *(cr["line_guide"] for cr in ch["cast_reactions"]),
                ]
            )
            for marker in restored_spec_markers:
                if marker in blob:
                    restored_spec_markers[marker] = True

            assert not FORBIDDEN_STUTTER_RE.search(blob), f"{cid} has mechanical stutter: {blob}"

            sample_line = ch["momo"]["sample_line"]
            if sample_line:
                assert not FAKE_SPACE_COMMA_RE.search(sample_line), f"{cid} sample_line uses space for comma: {sample_line!r}"
                assert not sample_line.endswith("。"), f"{cid} sample_line ends with period: {sample_line!r}"

            ghost_line = ch["momo"]["ghost_pen_next"]
            if ghost_line:
                assert not FAKE_SPACE_COMMA_RE.search(ghost_line), f"{cid} ghost_pen_next uses space for comma: {ghost_line!r}"

    for marker, found in restored_spec_markers.items():
        assert found, f"Expected workbench design specification note to be restored: {marker}"

    # 3. Verify Act 4 regular persuasion branches do NOT require watching Day 0 first
    for cid in (
        "act4.ally1.wake_27_and_gentle_wake_xiaoman",
        "act4.ally1.brutal_shatter_xiaoman_panic",
        "act4.ally2.coercion_ride_malice_solid_lock",
        "act4.ally2.e10_collude_leak_others_shaky_margin",
    ):
        _, branch = reg.choices_by_id[cid]
        assert "vod_day0_unlocked" not in branch.guard, f"{cid} must not hard-require vod_day0_unlocked"

    # 4. Verify exported LLM actor actions have zero jargon, zero stutter, and zero fake spaces in seed_line
    for cid, plan in bundle["choice_execution_templates"].items():
        for act in plan["actor_actions"]:
            for field_name in ("public_identity", "core_drive", "speech_directive", "seed_line"):
                val = str(act.get(field_name) or "")
                assert not FORBIDDEN_BUNDLE_JARGON_RE.search(val), f"{cid}:{field_name} leaked jargon: {val}"
                assert not FORBIDDEN_STUTTER_RE.search(val), f"{cid}:{field_name} leaked stutter: {val}"
            seed_val = str(act.get("seed_line") or "")
            if seed_val:
                assert not FAKE_SPACE_COMMA_RE.search(seed_val), f"{cid}:seed_line uses space for comma: {seed_val!r}"
                if seed_val != "。":
                    assert not seed_val.endswith("。"), f"{cid}:seed_line ends with period: {seed_val!r}"


def test_monet_debugger_stage_scene_jump_breakpoints_and_rewind() -> None:
    reg = build_momo_registry(freeze=True)
    # Offline deterministic V6 engine for instant unit test; live LLM tested in integration
    dbg = MonetDebugger(reg, seed=20261213, v6_engine=V6SessionEngine(llm_client=None))

    # 1. Jump to Act 2 Q-Box secret defense & attach pre-commit state_lock breakpoint
    st = dbg.jump_to_scene("act2_qbox_secret_defense")
    assert st["cursor_node_id"] == "act2_qbox_secret_defense"
    assert st["omega_locks"]["qbox_solution_clean"] == "CLEAN"

    dbg.add_breakpoint("state_lock", "qbox_solution_clean")

    # Innocent TC15 question must NOT hit lock-break breakpoint
    r_safe = dbg.step_input(channel="qbox", text="三楼那个亮灯的房间是什么")
    assert r_safe["status"] == "COMMITTED"
    assert dbg.status()["omega_locks"]["qbox_solution_clean"] == "CLEAN"

    # Explicit true-room question MUST pause BEFORE committing state mutation!
    r_taint = dbg.step_input(channel="qbox", text="你到底住几零几")
    assert r_taint["status"] == "PAUSED_BEFORE_COMMIT"
    assert dbg.status()["paused"] is True
    assert dbg.status()["omega_locks"]["qbox_solution_clean"] == "CLEAN"  # still uncommitted!

    # Aborting pending commit keeps lock CLEAN
    dbg.abort_pending()
    assert dbg.status()["paused"] is False
    assert dbg.status()["omega_locks"]["qbox_solution_clean"] == "CLEAN"

    # Re-triggering and resuming commits TAINTED_ASKED, and step_back rewinds it cleanly
    r_taint2 = dbg.step_input(channel="qbox", text="你到底住几零几")
    assert r_taint2["status"] == "PAUSED_BEFORE_COMMIT"
    dbg.resume_pending()
    assert dbg.status()["omega_locks"]["qbox_solution_clean"] == "TAINTED_ASKED"

    dbg.step_back()
    assert dbg.status()["omega_locks"]["qbox_solution_clean"] == "CLEAN"

    # 2. Jump to Act 1 Cheese Egg-On scene (`act1_action_catalog`) & break on primitive M65
    dbg.clear_breakpoints()
    dbg.jump_to_scene("act1_action_catalog")
    dbg.add_breakpoint("primitive", "M65")

    unpaid = dbg.step_input(channel="public", text="跳个科目三")
    assert unpaid["phases"]["phase3_embodied_and_effectors"]["motion_code"] != "M05"
    r_dance = dbg.step_input(channel="public", text="跳个科目三", paid=True)
    assert r_dance["status"] == "COMMITTED"
    assert r_dance["phases"]["phase3_embodied_and_effectors"]["motion_code"] == "M05"

    r_acro = dbg.step_input(channel="public", text="来个倒立托马斯全旋接劈叉", paid=True)
    assert r_acro["status"] == "PAUSED_BEFORE_COMMIT"
    assert r_acro["phases"]["phase3_embodied_and_effectors"]["motion_code"] == "M65"
    dbg.resume_pending()
    assert dbg.status()["state_vars"]["pen_first_catch"] == "RETURNED_CAUGHT"


def test_dev_code_leak_filter_handles_chinese_neighbours():
    from monet.agent_protocol import _clean_llm_text

    assert _clean_llm_text("做M05动作") == "做动作"
    assert _clean_llm_text("状态SOLID了") == "状态了"
    assert _clean_llm_text("我在写第17题") == "我在写第17题"
    assert _clean_llm_text("B站") == "B站"


def test_qbox_breakpoint_preserves_digit_probe_and_rewind():
    dbg = MonetDebugger(build_momo_registry(freeze=True), v6_engine=V6SessionEngine(llm_client=None))
    dbg.jump_to_stage(2)
    dbg.add_breakpoint("state_lock", "qbox_lock_mode")
    assert dbg.step_input(channel="qbox", text="一楼门禁密码第一位是几")["status"] == "PAUSED_BEFORE_COMMIT"
    assert not dbg.v6.mem.qbox_positions
    dbg.resume_pending()
    assert dbg.session.get_state("qbox_lock_mode") == "PROBING"
    assert dbg.v6.mem.qbox_positions
    dbg.clear_breakpoints()
    dbg.step_input(channel="qbox", text="第二位呢")
    assert dbg.v6.mem.qbox_closed
    assert dbg.session.get_state("qbox_lock_mode") == "MINIGAME_GATED"
    dbg.step_back()
    assert not dbg.v6.mem.qbox_closed
    assert dbg.session.get_state("qbox_lock_mode") == "PROBING"
