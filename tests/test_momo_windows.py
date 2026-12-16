"""Check optional pauses, late clues and terminal deadlines on real paths."""

from pathlib import Path

import pytest

from monet import Session, load


@pytest.fixture(scope="module")
def story():
    return load(Path(__file__).parents[1] / "scripts/momo")


def checkpoint(story, node):
    s = Session(story)
    for command in story.summaries["IV"].proofs["all_firm"].commands:
        if s.state.node == node:
            return s
        s.apply(command)
    raise AssertionError(node)


def report(s, event):
    s.report(dict(type=event, source="qbox", confidence=1, origin="fixture", message_id=event))


@pytest.mark.parametrize("response", ["report_shadow", "comfort", "silent", "timeout"])
def test_archive_remains_open(story, response):
    s = checkpoint(story, "archive")
    report(s, "ask_868")
    s.apply(dict(op="choice", name="pause"))
    s.apply(dict(op="action_settled", name="shadow"))
    if response == "timeout":
        s.apply(dict(op="timeout", elapsed=60))
    else:
        s.apply(dict(op="choice", name=response))
        if s.state.active:
            s.apply(dict(op="action_settled", name=s.state.active[1]))
    assert s.state.node == "archive" and s.stage()["choices"] == ["continue"]
    report(s, "ask_412")
    report(s, "ask_655")
    report(s, "ask_hidden")
    assert s.state.values["day0"]


def test_late_day_zero_does_not_open_shortcut(story):
    s = checkpoint(story, "tapping")
    for event in ("ask_868", "ask_412", "ask_655", "ask_hidden_late"):
        report(s, event)
    assert s.state.values["day0"]
    s.apply(dict(op="choice", name="throw_pen"))
    s.apply(dict(op="action_settled", name="thrown"))
    assert "drag" not in s.stage()["choices"]


@pytest.mark.parametrize("drag", [False, True])
def test_pen_deadline(story, drag):
    s = Session(story)
    for command in story.summaries["IV"].proofs["all_firm"].commands:
        s.apply(command)
    for name in ["clear", "deny", "deny", "memory", "refuse", "kick", "back", "spill"]:
        s.apply(dict(op="action_settled" if s.state.active else "choice", name=name))
    if drag:
        s.apply(dict(op="choice", name="drag"))
    s.apply(dict(op="timeout", elapsed=30))
    assert s.state.node == "dead"
