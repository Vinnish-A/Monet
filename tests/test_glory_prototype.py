"""Check the playable JSON at the same boundaries as a browser clock."""

import json
from pathlib import Path
import re

import pytest

from monet import Session, check, load

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "glory-prototype"
WEB = json.loads((PATH / "web.json").read_text(encoding="utf-8"))
ACTORS = set(WEB["names"])
WINDOWS = ACTORS - {"momo"}


def timeline():
    return WEB["initial"] + WEB["intro"] + WEB["afterGray"]


def classify(line):
    return next(i["id"] for i in WEB["intents"] if re.search(i["pattern"], line, re.I))


def test_browser_gate_and_monet_graph_agree():
    script = load(PATH)
    report = check(script)
    assert not report["unreachable"] and not report["unreachable_choices"]
    assert report["proven_endings"] == ["loops"]
    assert WEB["version"] == 1
    gates = [e for e in timeline() if e["kind"] == "gate"]
    assert gates == [WEB["intro"][-1]]
    assert gates[0]["actor"] == "cheese" and gates[0]["target"] == "gray"
    assert {e["kind"] for e in WEB["waiting"]["events"]} == {"cursor"}
    assert all(e["actor"] == "cheese" for e in WEB["waiting"]["events"])
    assert WEB["waiting"]["period"] > 0
    ids = {i["id"] for i in WEB["intents"]}
    assert WEB["intents"][-1]["id"] == "other"
    for tag in ids:
        session = Session(script)
        assert not session.stage()["timeout"]
        assert set(session.stage()["choices"]) == ids
        with pytest.raises(ValueError, match="unavailable choice"):
            session.apply({"op": "choice", "name": "watch"})
        session.apply({"op": "choice", "name": tag})
        assert session.state.node == "afterGray"
        session.apply({"op": "choice", "name": "watch"})
        assert session.state.node == "loops"


@pytest.mark.parametrize(
    ("text", "tag"),
    [
        ("别关网页", "protect"),
        ("先别下楼了", "protect"),
        ("试着删一句看看", "test"),
        ("你那边也听见了？", "test"),
        ("我才是寞寞", "identity"),
        ("让她比个心", "order"),
        ("也试一下?", "order"),
        ("不要点播", "other"),
        ("芝士你在吗", "other"),
    ],
)
def test_first_match(text, tag):
    assert classify(text) == tag


def test_private_reactions_do_not_write_to_the_outbox():
    assert set(WEB["reactions"]) == WINDOWS
    for actor, branches in WEB["reactions"].items():
        assert set(branches) == {i["id"] for i in WEB["intents"]}
        for events in branches.values():
            assert [e["kind"] for e in events] == ["cursor", "draft", "erase"]
            assert all(e["actor"] == actor and e["seen"] == [actor] for e in events)
            assert events[1]["text"]
            assert all(
                e["at"] + e["duration"] <= n["at"] for e, n in zip(events, events[1:])
            )
        assert len({v[1]["text"] for v in branches.values()}) == len(branches)


def test_disturbance_is_private_and_leaves_the_cursor_available_for_gray():
    from monet.glory import Game

    assert set(WEB["disturbance"]) == WINDOWS
    assert len({seq[1]["text"] for seq in WEB["disturbance"].values()}) == len(WINDOWS)
    for actor, seq in WEB["disturbance"].items():
        assert [e["kind"] for e in seq] == ["cursor", "draft", "erase"]
        assert seq[0]["target"] == "input"
        assert all(e["actor"] == actor and e["seen"] == [actor] for e in seq)
        assert all(e["duration"] > 0 for e in seq)
        assert all(e["at"] + e["duration"] <= n["at"] for e, n in zip(seq, seq[1:]))
        game = Game(0)
        game.player("awaken")
        game.player("offset", "cheese")
        game.player("gray", "cheese", "别关网页", "protect")
        choices = game.view("cheese")["actions"]
        index = next(i for i, action in enumerate(choices) if action["kind"] == "edit")
        game.commit("cheese", {"index": index, "text": choices[index]["text"]})
        for _ in range(5):
            game.advance()
        observers = {a: game.perceived(a) for a in ACTORS - {actor}}
        game.player("offset", actor)
        assert seq[1]["text"] == game.drafts[actor]["text"]
        assert all(game.perceived(a) == before for a, before in observers.items())
        game.player("gray", actor, "你听见了吗", "test")
        assert game.perceived(actor)[-1]["kind"] == "gray"
        assert sum(e["kind"] == "gray" for e in game.events) == 2
        assert all(game.perceived(a) == before for a, before in observers.items())


def test_opening_and_claim_are_caused_by_the_right_utterances():
    first = [e for e in WEB["intro"] if e["kind"] == "public"]
    assert [e["text"] for e in first] == ["你刚才干嘛去了?", "吓我一跳"]
    assert WEB["intro"][-4]["text"] == "你能不能再跟她说两句"
    assert [e["kind"] for e in WEB["intro"][-3:]] == ["erase", "cursor", "gate"]
    reveal = [e["actor"] for e in timeline() if e["kind"] in ("unlock", "join")]
    assert reveal == ["cheese", "27", "xiaoman", "night", "newcomer"]
    events = WEB["afterGray"]
    claim = next(e for e in events if e.get("id") == "claim")
    source = next(e for e in events if e.get("id") == claim["replyTo"])
    assert source["actor"] == "cheese" and source["kind"] == "public"
    assert source["at"] < claim["at"] and "27" in claim["seen"]
    assert any(
        e["kind"] == "dm"
        and e["actor"] == "27"
        and e["target"] == "cheese"
        and e["at"] > claim["at"]
        for e in events
    )
    assert "你能不能再跟她说两句" not in str(
        [e for e in timeline() if "momo" in e["seen"]]
    )


def test_every_observable_event_has_a_valid_audience_and_source():
    refs = {}
    active = ACTORS - {"newcomer"}
    for e in timeline():
        who, k, seen = e["actor"], e["kind"], set(e["seen"])
        if k == "join":
            assert who == "newcomer" and who not in active
            active.add(who)
        assert seen <= active
        assert who in active or (not who and k == "question" and e["at"] < 0)
        if who:
            assert who in seen
        if k == "dm":
            assert {who, e["target"]} == seen and len(seen) == 2
            assert "momo" not in seen
        elif k in {"reply", "answer"}:
            prev = refs[e["replyTo"]]
            assert who == "momo" and "momo" in prev["seen"]
            assert prev["kind"] == ("public" if k == "reply" else "question")
        elif k in {"question", "public"}:
            assert "momo" in seen and who != "momo"
        elif k != "join":
            assert seen == {who}
        if "id" in e:
            assert e["id"] not in refs
            refs[e["id"]] = e
        assert not any(
            t in e.get("text", "")
            for t in ("鬼壳", "原主播", "真门", "门禁密码", "救我", "另一个寞寞")
        )


def test_initial_scroll_and_role_specific_cycles():
    assert all(e["at"] < 0 for e in WEB["initial"])
    assert sum(e["kind"] == "public" for e in WEB["initial"]) >= 12
    assert sum(e["kind"] == "dm" for e in WEB["initial"]) >= 4
    assert set(WEB["loops"]) == WINDOWS
    assert len({c["period"] for c in WEB["loops"].values()}) == 5
    for actor, cycle in WEB["loops"].items():
        events = cycle["events"]
        assert events and events[0]["at"] == 0
        assert all(e["actor"] == actor and e["seen"] == [actor] for e in events)
        kinds = {e["kind"] for e in events}
        assert {"focus", "draft", "erase", "scroll"} <= kinds
        assert kinds <= {"focus", "draft", "erase", "cursor", "scroll", "seek", "study"}
        assert events[-1]["at"] + events[-1].get("duration", 0) < cycle["period"]
        assert sum(e["kind"] == "draft" for e in events) == sum(
            e["kind"] == "erase" for e in events
        )
    for events in [
        WEB["initial"],
        WEB["intro"],
        WEB["afterGray"],
        WEB["waiting"]["events"],
        *(v["events"] for v in WEB["loops"].values()),
    ]:
        assert all(e["at"] < n["at"] for e, n in zip(events, events[1:]))
        tabs = {}
        for e in events:
            a = e["actor"]
            if e["kind"] == "focus":
                tabs[a] = e["target"]
            if e["kind"] == "seek":
                assert (
                    tabs[a] == "archive"
                    and 0 <= e["value"] <= WEB["replay"]["duration"]
                )
            if e["kind"] == "scroll":
                assert 0 <= e["value"] <= 1
            if e["kind"] == "study":
                assert a == "xiaoman" and tabs[a] == "study"
            if e["kind"] == "draft":
                assert e["duration"] > 0 and tabs[a] in WINDOWS | {"public"}


def test_replay_requires_the_newcomers_real_question():
    events = WEB["afterGray"]
    request = next(e for e in events if e["kind"] == "dm" and "868" in e["text"])
    box = next(e for e in events if e["kind"] == "question" and "868" in e["text"])
    (answer,) = [e for e in events if e.get("unlockDay") == 868]
    assert request["actor"] == "27" and request["target"] == "newcomer"
    assert request["at"] < box["at"] < answer["at"]
    assert box["actor"] == "newcomer" and answer["replyTo"] == box["id"]
    assert "27" in answer["seen"]
    assert all(
        e["at"] > answer["at"]
        for e in events
        if e["kind"] == "seek" or e["kind"] == "focus" and e["target"] == "archive"
    )
    assert not any(e["kind"] == "seek" for e in WEB["intro"])
    for actor in ("27", "newcomer"):
        assert any(e["kind"] == "seek" for e in WEB["loops"][actor]["events"])


def test_replay_uses_recorded_times_and_keeps_later_comments_separate():
    assets = json.loads((ROOT / "assets/vods.json").read_text(encoding="utf-8"))
    source = next(v for v in assets["vods"] if v["id"] == "d0868")
    replay = WEB["replay"]
    assert replay["duration"] == source["durSec"] and replay["day"] == source["day"]

    def keyed(rows):
        return [(line["at"], line["user"], line["text"]) for line in rows]

    expected = [(e["t"], e["user"], e["text"]) for e in source["replay"]]
    expected.extend(
        (m["at"] + e["dt"], e["user"], e["text"])
        for m in source["moments"]
        for e in m["lines"]
    )
    assert keyed(replay["cues"]) == sorted(expected)
    assert keyed(replay["comments"]) == sorted(
        (
            sum(int(n) * scale for n, scale in zip(e["at"].split(":"), (3600, 60, 1))),
            e["user"],
            e["text"],
        )
        for e in source["comments"]
    )
