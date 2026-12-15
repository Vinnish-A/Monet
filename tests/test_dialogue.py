"""The live server contract uses Monet source cards and fails on incomplete content."""
from dataclasses import replace
from pathlib import Path
import shutil

import pytest

from monet import GraphVerificationError, export_agent_executor_bundle
from monet.catalog.momo import build_momo_registry
from monet import dialogue


def test_missing_persona_field_fails_at_freeze():
    reg = build_momo_registry()
    reg.personas["27"] = replace(reg.personas["27"], core_drive="")
    with pytest.raises(GraphVerificationError, match="27.core_drive"):
        reg.freeze()


def test_live_source_cards_and_empty_card_validation(tmp_path, monkeypatch):
    cards = Path(__file__).resolve().parents[1] / "monet/catalog/momo/cards"
    shutil.copytree(cards, tmp_path / "cards")
    monkeypatch.setattr(dialogue, "files", lambda _: tmp_path)
    persona = tmp_path / "cards/cast/persona.md"
    persona.write_text("测试人物卡", encoding="utf-8")
    bundle = export_agent_executor_bundle(build_momo_registry(freeze=True))
    assert bundle["prompts"]["persona"] == "测试人物卡"
    assert set(bundle["surface_examples"]) == set(bundle["personas"])
    assert bundle["human_rules"] and bundle["scene_keys"]["npc"]
    assert not set(bundle["prompts"]) & {"vet", "vet_crowd", "name", "memecheck"}
    persona.write_text("  ", encoding="utf-8")
    with pytest.raises(GraphVerificationError, match="cast/persona"):
        build_momo_registry(freeze=True)


def test_missing_window_card_fails_at_freeze(monkeypatch):
    monkeypatch.delitem(dialogue.MONET_STAGE_CARDS, "act1_cheese_egg_window")
    with pytest.raises(GraphVerificationError, match="act1_cheese_egg_window"):
        build_momo_registry(freeze=True)


def test_actor_cards_are_act_specific_and_question_box_is_text():
    bundle = export_agent_executor_bundle(build_momo_registry(freeze=True))
    cards = bundle["actor_cards"]
    assert set(cards) == set(bundle["personas"])
    for actor, stages in cards.items():
        assert set(stages) == set("012345")
        assert stages["0"] == stages["1"] != stages["5"]
    assert "考上研" in cards["寞寞"]["2"]
    assert "还在列表里" in cards["寞寞"]["3"]
    assert "普通句号保留" in cards["27"]["1"]
    assert "少在公屏问这些" in cards["夜航"]["2"]
    stages = bundle["stage_cards"]["qbox_stage_cards"]
    assert all("qbox_reply" in card["card_body"] for card in stages.values())
    plans = bundle["choice_execution_templates"]
    assert not plans["act2.secret.second_digit_close"]["actor_actions"]
    assert plans["act3.tap.unpaid_meme_ignored"]["applied_mutations"]["cheese_arc"] == "DEAD_OR_TAKEN"


def test_shared_text_does_not_override_stage_specific_information():
    bundle = export_agent_executor_bundle(build_momo_registry(freeze=True))
    for name in ("her", "setting", "world"):
        assert "小林" not in bundle["prompts"][name]
    for act, card in bundle["actor_cards"]["寞寞"].items():
        assert ("考上研" in card) == (int(act) <= 2)
        assert ("还在列表里" in card) == (int(act) >= 3)
    lines = bundle["room_text"]["BOUNDARY_LINES"]
    assert set(lines) == {"regular", "takeout", "early", "late", "mockery"}
    assert all(lines.values())
    for plan in bundle["choice_execution_templates"].values():
        if plan["input_channel"] == "qbox":
            assert "pencil_inscribe" not in [fx["effector_id"] for fx in plan["embodied_action"]["effectors"]]


def test_cheese_scene_separates_departure_from_private_request():
    scene = dialogue.compile_dialogue()["room_text"]["SCENE"]
    departure = scene["芝士焗饭:leave"]
    assert "拿个外卖" in departure
    assert "拿到了" not in departure and "求助" not in departure
    after = scene["芝士焗饭:last"]
    assert "他的账号在公屏发了「拿到了，没事了」" in after
    assert "本人只在私聊" in after and "不知道私聊内容" in after
