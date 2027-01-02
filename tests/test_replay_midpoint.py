"""第 868 天的片段从末尾移到中段，只改证据核验原文。"""

from copy import deepcopy
from pathlib import Path

import pytest

from monet import Session, load, replay
from monet.schema import Beat, Edge, Route
from scripts.momo import migrate


PREVIOUS = "小林告别后最后约三十五秒，暂停时椅后人影还在靠近。"
CURRENT = "回放中段小林告别的约三十五秒，暂停时椅后人影还在靠近。"


@pytest.fixture(scope="module")
def versions():
    script = load(Path(__file__).parents[1] / "scripts/momo")
    # 还原拆分前两份历史剧本的指纹，仅用于旧档测试。
    midpoint = migrate._pre_wand(script)
    midpoint.tables["temporary"]["omega_seconds"] = "1800"
    midpoint.beats["stairs"].choices["under_30"] = Edge(to="light")
    midpoint.beats["light"] = Beat(
        act="V", title="推开真门", method="light", wait="action_settled", routes=[Route(to="Ω")]
    )
    midpoint.beats["Ω"] = Beat(act="V", title="光荣的进化", ending=True)
    old = midpoint.model_copy(deep=True)
    old.tables["vod"]["868:end"] = PREVIOUS
    for cmd in old.summaries["IV"].proofs["all_firm"].commands:
        if cmd.get("event", {}).get("key") == "868:end":
            cmd["event"]["content"] = PREVIOUS
    sessions = []
    for version in (old, midpoint, script):
        session = Session(version, seed=868)
        for cmd in version.summaries["IV"].proofs["all_firm"].commands:
            assert session.apply(cmd)
        session.apply(None, dict(channel="dm:27", text=PREVIOUS))
        sessions.append(session)
    before, prior, after = sessions
    assert before.version == migrate.NIGHT
    assert prior.version == migrate.MIDPOINT
    assert after.version == migrate.MAINLINE
    assert after.script.tables["vod"]["868:end"] == CURRENT
    assert before.state.values['saved'] == after.state.values['saved'] == 1
    assert before.state.summaries == after.state.summaries
    return before, prior, after


def test_only_replay_evidence_changes(versions):
    before, _, after = versions
    upgraded = migrate.upgrade(before.export())
    assert replay(after.script, upgraded).export() == after.export()
    assert migrate.upgrade(deepcopy(upgraded)) == upgraded


def test_dialogue_revision_keeps_old_dm_and_rejects_tampering(versions):
    current = versions[2].script
    old = Session(migrate._pre_dialogue(current), seed=201)
    for cmd in old.script.summaries["IV"].proofs["alone"].commands:
        old.apply(cmd)
        if old.state.node == "screenshot":
            break
    assert old.state.node == "screenshot"
    original = old.script.beats["screenshot"].examples[0].text
    assert original != current.beats["screenshot"].examples[0].text
    old.apply(None, dict(channel="dm:27", actor="27", example=0, text=original))
    restored = replay(current, migrate.upgrade(old.export()))
    assert restored.dialogue == old.dialogue
    assert restored.records == old.records
    assert restored.stage() == old.stage()
    damaged = old.export()
    damaged["dialogue"][-1]["line"]["text"] = "后来补的一句话"
    with pytest.raises(ValueError, match="diverged"):
        migrate.upgrade(damaged)


@pytest.mark.parametrize("content", ["编造的证据", CURRENT])
def test_old_save_must_have_the_old_evidence(versions, content):
    before, _, _ = versions
    save = before.export()
    event = next(row["command"]["event"] for row in save["decisions"]["records"]
                 if row["command"].get("event", {}).get("key") == "868:end")
    event["content"] = content
    with pytest.raises(ValueError, match="unverified evidence"):
        migrate.upgrade(save)


def test_migration_never_resigns_state_or_dialogue(versions):
    before, _, after = versions
    for field in ("after", "line"):
        save = before.export()
        save["decisions"]["records"][-1][field] = "invalid"
        with pytest.raises(ValueError, match="diverged"):
            replay(after.script, migrate.upgrade(save))


def test_pre_split_save_replays_without_changing_decisions(versions):
    _, prior, current = versions
    save = prior.export()
    assert replay(current.script, migrate.upgrade(save)).export() == current.export()


def test_wand_migration_keeps_first_paid_action_and_only_translates_rescue(versions):
    from test_momo import second_act, knock, choose, settle

    current = versions[-1]
    old = second_act(migrate._pre_wand(current.script), spent=True)
    knock(old)
    old.apply(None, {"channel": "dm:芝士焗饭", "text": "在吗？"})
    before = replay(current.script, migrate.upgrade(old.export()))
    assert before.state.node == "knock"
    assert before.state.values["spent"] and not before.state.values["saved"]
    assert not before.state.values["refunded"]
    assert before.dialogue == old.dialogue
    choose(old, "paid_action")
    old.apply(None, {"channel": "dm:芝士焗饭", "text": "别动"})
    for expected in ("woken", "hiding"):
        restored = replay(current.script, migrate.upgrade(old.export()))
        assert restored.state.node == expected
        assert restored.state.values["saved"] and not restored.state.values["penRescue"]
        assert restored.dialogue[-1]["line"] == old.dialogue[-1]["line"]
        assert restored.dialogue[-1]["at"] == old.dialogue[-1]["at"] + 3
        assert old.version == migrate.PRE_WAND
        if expected == "woken":
            settle(old)


def test_pre_wand_rejects_broken_and_unknown(versions):
    current = versions[-1]
    old = Session(migrate._pre_wand(current.script))
    old.apply(dict(op="choice", name="zaima"))
    broken = old.export()
    broken["decisions"]["records"][0]["after"] = "broken"
    with pytest.raises(ValueError, match="diverged"):
        migrate.upgrade(broken)
    unknown = old.export()
    unknown["decisions"]["script"] = "unknown"
    assert migrate.upgrade(deepcopy(unknown)) == unknown
    with pytest.raises(ValueError, match="script mismatch"):
        replay(current.script, migrate.upgrade(unknown))


def test_sudden_departure_preserves_the_player_and_the_first_refund(versions):
    from test_momo import second_act, pardon, settle, choose

    current = versions[-1].script
    assert not current.beats["early_bell"].examples
    old = second_act(migrate._pre_departure(current))
    pardon(old)
    settle(old)
    settle(old)
    assert old.state.node == "early_bell"
    line = old.script.beats["early_bell"].examples[0].text
    old.apply(None, dict(actor="寞寞", channel="public", example=0, text=line))
    old.apply(None, dict(channel="public", text=line))
    for _ in range(3):
        settle(old)
    choose(old, "paid_action")
    save = old.export()
    restored = replay(current, migrate.upgrade(deepcopy(save)))
    assert restored.state.node == "refund_wait" and not restored.state.values["saved"]
    assert restored.dialogue[-1]["line"] == old.dialogue[-1]["line"]
    assert len(restored.dialogue) == len(old.dialogue) - 1
    save["decisions"]["records"][-1]["after"] = "broken"
    with pytest.raises(ValueError, match="diverged"):
        migrate.upgrade(save)
