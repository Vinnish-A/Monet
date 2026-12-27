"""第 868 天的片段从末尾移到中段，只改证据核验原文。"""

from copy import deepcopy
from pathlib import Path

import pytest

from monet import Session, load, replay
from scripts.momo import migrate


PREVIOUS = "小林告别后最后约三十五秒，暂停时椅后人影还在靠近。"
CURRENT = "回放中段小林告别的约三十五秒，暂停时椅后人影还在靠近。"


@pytest.fixture(scope="module")
def versions():
    script = load(Path(__file__).parents[1] / "scripts/momo")
    old = script.model_copy(deep=True)
    old.tables["vod"]["868:end"] = PREVIOUS
    for cmd in old.summaries["IV"].proofs["all_firm"].commands:
        if cmd.get("event", {}).get("key") == "868:end":
            cmd["event"]["content"] = PREVIOUS
    sessions = []
    for version in (old, script):
        session = Session(version, seed=868)
        for cmd in version.summaries["IV"].proofs["all_firm"].commands:
            assert session.apply(cmd)
        session.apply(None, dict(channel="dm:27", text=PREVIOUS))
        sessions.append(session)
    before, after = sessions
    assert before.version == migrate.NIGHT and after.version == migrate.MIDPOINT
    assert after.script.tables["vod"]["868:end"] == CURRENT
    assert before.state == after.state
    return before, after


def test_only_replay_evidence_changes(versions):
    before, after = versions
    upgraded = migrate.upgrade(before.export())
    assert replay(after.script, upgraded).export() == after.export()
    assert migrate.upgrade(deepcopy(upgraded)) == upgraded


@pytest.mark.parametrize("content", ["编造的证据", CURRENT])
def test_old_save_must_have_the_old_evidence(versions, content):
    before, _ = versions
    save = before.export()
    event = next(row["command"]["event"] for row in save["decisions"]["records"]
                 if row["command"].get("event", {}).get("key") == "868:end")
    event["content"] = content
    with pytest.raises(ValueError, match="unverified evidence"):
        migrate.upgrade(save)


def test_migration_never_resigns_state_or_dialogue(versions):
    before, after = versions
    for field in ("after", "line"):
        save = before.export()
        save["decisions"]["records"][-1][field] = "invalid"
        with pytest.raises(ValueError, match="diverged"):
            replay(after.script, migrate.upgrade(save))
