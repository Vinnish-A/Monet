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
    midpoint = script.model_copy(deep=True)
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
    assert before.state == after.state
    return before, prior, after


def test_only_replay_evidence_changes(versions):
    before, _, after = versions
    upgraded = migrate.upgrade(before.export())
    assert replay(after.script, upgraded).export() == after.export()
    assert migrate.upgrade(deepcopy(upgraded)) == upgraded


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
