from pathlib import Path

import pytest

from monet import Session, context, load, replay


@pytest.fixture(scope="module")
def script():
    return load(Path(__file__).parents[1] / "scripts/momo")


def choose(s, name):
    s.apply(dict(op="choice", name=name))


def settle(s):
    kind, name = s.stage()["active"]
    assert kind == "action"
    s.apply(dict(op="action_settled", name=name))


def timeout(s):
    s.apply(dict(op="timeout", elapsed=s.stage()["timeout"]))


def report(s, kind, **kw):
    return s.report(
        dict(
            type=kind,
            source=s.script.events[kind].source,
            origin="synthetic",
            confidence=1,
            message_id=str(len(s.records)),
            **kw,
        )
    )


@pytest.mark.parametrize("intro", ["exam", "finals", "visiting"])
@pytest.mark.parametrize("order", ["paid_action", "laugh", None])
@pytest.mark.parametrize("returned", [False, True])
def test_first_drop(script, intro, order, returned):
    s = Session(script)
    assert "pen" not in context(s, "27", "dm:27")["facts"]
    assert s.report(None, dict(channel="public", text="我看看外面的雨"))
    assert s.state.node == "welcome"
    choose(s, intro)
    assert "准考证" in context(s, "寞寞", "public")["examples"][-2]["text"]
    for _ in range(3):
        settle(s)
    choose(s, order) if order else timeout(s)
    with pytest.raises(ValueError):
        s.apply(dict(op="timeout", elapsed=999))
    settle(s)
    settle(s)
    choose(s, "return_pen" if returned else "withhold")
    settle(s)
    assert s.state.node == "visitor"
    assert s.state.values["spent"] == bool(order)
    assert s.state.values["unreturned"] == (not returned)
    assert replay(script, s.export()).state == s.state


def second_act(script, spent=False):
    s = Session(script)
    choose(s, "exam")
    for _ in range(3):
        settle(s)
    if spent:
        choose(s, "paid_action")
    else:
        timeout(s)
    settle(s)
    settle(s)
    choose(s, "return_pen")
    settle(s)
    return s


def tap(s):
    for _ in range(4):
        settle(s)
    choose(s, "honest")
    settle(s)
    choose(s, "continue")
    for _ in range(4):
        settle(s)
    assert s.state.node == "tapping"


def test_vod_and_double(script):
    s = second_act(script)
    report(s, "ask_412")
    report(s, "ask_655")
    with pytest.raises(ValueError):
        report(s, "ask_hidden")
    report(s, "ask_868")
    report(s, "ask_hidden")
    tap(s)
    choose(s, "throw_pen")
    settle(s)
    choose(s, "drag")
    assert "shortcut" in s.path and s.state.values["saved"]
    s = second_act(script, True)
    tap(s)
    assert "throw_pen" not in s.stage()["choices"]


@pytest.mark.parametrize("response", ["drink", "paid_action", "timeout", "open_door"])
def test_rescue(script, response):
    s = second_act(script)
    tap(s)
    report(s, "expose40")
    s.report(None, {"channel": "public", "text": "别敲了"})
    assert s.state.node == "tapping"
    if response == "timeout":
        timeout(s)
    elif response == "open_door":
        report(s, response)
    else:
        choose(s, response)
    assert s.stage()["critical"]
    settle(s)
    assert s.state.node == "focus"
    assert s.state.values["saved"] == (response in ("drink", "paid_action"))


def play_proof(script, name, stop=None):
    s = Session(script)
    for cmd in script.summaries["IV"].proofs[name].commands:
        if stop and stop(s):
            break
        s.apply(cmd)
    return s


def test_real_pacts_and_breach(script):
    s = play_proof(script, "all_firm", lambda s: len(s.state.bound) == 4)
    assert s.state.values["trust芝士焗饭"] == 100
    assert len(s.state.bound) == 4
    report(s, "false_芝士焗饭")
    report(s, "false_芝士焗饭")
    assert "bind_芝士焗饭" not in s.stage()["choices"]
    report(s, "plan")
    assert s.state.broken["芝士焗饭"]["reason"] == "plan"
    choose(s, "done")
    assert s.state.summaries["IV"]["fields"]["芝士焗饭"] == "idle"


def test_evidence_is_verified_and_once(script):
    s = play_proof(
        script,
        "all_firm",
        lambda s: s.state.node == "negotiate" and len(s.state.qa) == 5,
    )
    with pytest.raises(ValueError):
        report(s, "old_pen_小满", key="old_pen", content="伪造")
    origin = dict(key="old_pen", content=s.state.qa["old_pen"])
    report(s, "old_pen_小满", **origin)
    with pytest.raises(ValueError):
        report(s, "old_pen_小满", **origin)
    assert s.state.values["trust小满"] == 10
    report(s, "exam412_vague_小满")
    report(
        s, "exam412_rest_小满", key="412:exam", content=script.tables["vod"]["412:exam"]
    )
    assert s.state.values["trust小满"] == 40
    assert "bind_小满" not in s.stage()["choices"]
    report(s, "panic")
    assert s.state.node == "panic_exit"
    settle(s)
    assert "bind_小满" not in s.stage()["choices"]


def test_awaken_or_lose(script):
    lost = play_proof(script, "another_light")
    assert {"walkout", "clear"} <= set(lost.path)
    s = play_proof(script, "another_light", lambda s: s.state.node == "replays")
    report(s, "dark_done")
    report(s, "ask_868")
    report(s, "wake_clip", key="868:end", content=script.tables["vod"]["868:end"])
    choose(s, "done")
    assert s.state.node == "realize"
    settle(s)
    choose(s, "done")
    assert s.state.values["trust27"] == 40
    report(s, "warm_27")
    assert s.state.values["trust27"] == 60
    assert "bind_27" not in s.stage()["choices"]
    assert "cold_27" not in {x["type"] for x in s.stage()["events"]}


def to_pen(script):
    s = play_proof(script, "all_firm")
    settle(s)
    choose(s, "deny")
    settle(s)
    settle(s)
    choose(s, "refuse")
    settle(s)
    choose(s, "back")
    settle(s)
    return s


def test_no_evasion_escape(script):
    s = play_proof(script, "alone")
    settle(s)
    choose(s, "allow")
    settle(s)
    settle(s)
    for _ in range(3):
        choose(s, "evade")
    for _ in range(4):
        settle(s)
    assert s.state.node == "A"


def test_crossing_order_and_death(script):
    s = to_pen(script)
    choose(s, "drag")
    choose(s, "signal")
    report(s, "exit_27")
    with pytest.raises(ValueError):
        report(s, "exit_27")
    choose(s, "enter")
    assert not s.state.snapshot["27"]
    settle(s)
    choose(s, "key")
    settle(s)
    choose(s, "safe")
    settle(s)
    choose(s, "true_door")
    for _ in range(3):
        choose(s, "release")
    assert s.state.node == "dead"
    assert replay(script, s.export()).state == s.state


def test_every_ending_replays(script):
    from monet import check, jump

    r = check(script)
    assert not (r["unreachable"] or r["unreachable_choices"] or r["unproven_nodes"])
    assert set(r["endings"]) == set(r["proven_endings"]) == {"dead", "A", "B", "C", "Ω"}
    for name in r["proven_endings"]:
        s = jump(script, r, name)
        assert replay(script, s.export()).state.node == name
    assert {x.mode for b in script.beats.values() for x in b.examples} == {
        "literal",
        "meaning",
    }
