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


def report(s, key, **kw):
    return s.report(
        dict(
            type=key,
            source=s.script.events[key].source,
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
