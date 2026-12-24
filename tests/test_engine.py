from pathlib import Path
from copy import deepcopy
import json
import pytest
from monet import (
    Session,
    Store,
    check,
    context,
    design,
    jump,
    load,
    replay,
    ring,
    settlement,
    validate_line,
)
from monet.schema import Script

FIXTURE = Path(__file__).parent / "fixture"
bad = pytest.raises


@pytest.fixture
def s():
    return load(FIXTURE)


@pytest.fixture
def game(s):
    return Session(s, 42)


def choose(g, name):
    return g.apply(dict(op="choice", name=name))


def report(g, kind, mid=None, **kw):
    event = dict(
        type=kind,
        message_id=mid or str(len(g.records)),
        origin="ref",
        source=g.script.events[kind].source,
        confidence=0.8,
    )
    event.update(kw)
    return g.apply(dict(op="report", event=event))


def hub(g):
    report(g, "answer")
    choose(g, "fast")


def work(g):
    choose(g, "next")
    report(g, "answer")


def clip(g, mid=None):
    return report(g, "clip", mid, key="10", content="X")


def settle(g):
    g.apply(dict(op="action_settled", name="A"))


def test_skip_and_action(game):
    choose(game, "next")
    assert game.state.node == "ask" and not game.state.active
    with bad(ValueError):
        settle(game)
    report(game, "answer")
    assert game.state.active == ("action", "A")
    with bad(ValueError):
        game.apply(dict(op="timeout", elapsed=99))
    with bad(ValueError):
        game.apply(dict(op="action_settled", name="B"))
    settle(game)
    assert game.state.node == "hub" and game.state.values["local"] == 0
    assert game.checkpoints[-1]["op"] == "action_settled"
    g = Session(game.script)
    report(g, "answer")
    choose(g, "next")
    assert g.path == ["start", "ask", "work"] and "ready" in g.state.known


def test_cursor_timeout(game):
    for key in ["bind", "never", "bad"]:
        with bad(ValueError):
            choose(game, key)
    choose(game, "next")
    with bad(ValueError):
        game.apply(dict(op="timeout", elapsed=7))
    game.apply(dict(op="timeout", elapsed=8))
    assert game.state.node == "fail" and game.checkpoints[-1]["op"] == "timeout"
    with bad(ValueError):
        choose(game, "next")


def test_shortcut_and_else(game):
    choose(game, "fast")
    assert game.state.node == "fail"
    g = Session(game.script)
    hub(g)
    assert g.state.node == "hub"
    choose(g, "go")
    with bad(ValueError):
        report(g, "answer")
    report(g, "accept")
    assert g.state.node == "fail"


@pytest.mark.parametrize(
    "edit,reason",
    [
        (lambda d: d.update(entry="X"), "entry"),
        (lambda d: d["beats"]["ask"]["routes"].pop(), "else"),
        (
            lambda d: d["beats"]["ask"]["routes"].insert(
                0, dict(when={"flag": [1]}, to="ok")
            ),
            "overlap",
        ),
        (
            lambda d: d["beats"]["ask"]["routes"][0].update(when={"flag": [0, 1]}),
            "unreachable else",
        ),
        (lambda d: d["beats"]["ask"]["routes"][0].update(when={"flag": [9]}), "guard"),
        (lambda d: d["beats"]["start"].update(choices={}, leave=None), "no exit"),
        (lambda d: d["beats"]["start"]["choices"]["fast"].pop("failure"), "shortcut"),
        (
            lambda d: d["beats"]["start"]["choices"]["next"].update(set={"points": 2}),
            "write",
        ),
        (
            lambda d: d["beats"]["hub"]["examples"].__delitem__(slice(1, None)),
            "missing example",
        ),
        (
            lambda d: d["actors"]["a"]["cards"][0].update(knows=["public", "extra"]),
            "card leak",
        ),
        (
            lambda d: d["beats"]["hub"]["examples"][1].update(facts=["locked"]),
            "example leak",
        ),
        (
            lambda d: d["beats"]["hub"]["examples"][0].update(when={"points": [2]}),
            "missing example",
        ),
        (lambda d: d["beats"]["hub"].update(extra=True), "Extra inputs"),
    ],
)
def test_invalid(s, edit, reason):
    data = s.model_dump()
    edit(data)
    with bad(ValueError, match=reason):
        check(Script(**data))


def test_schema_duplicate(tmp_path):
    (tmp_path / "script.json").write_text('{"entry":"a","entry":"b"}')
    with bad(ValueError, match="duplicate"):
        load(tmp_path)


def test_context(game):
    with bad(ValueError):
        context(game, "a", "other")
    ctx = context(game, "a", "open")
    assert (
        ctx["must_not"] == ["locked"]
        and "locked" not in ctx["facts"]
        and '"L"' not in json.dumps(ctx)
    )
    hub(game)
    public = context(game, "a", "open")
    dm = context(game, "a", "dm")
    assert public["intents"] == ["ask"] and len(dm["examples"]) == 2
    validate_line(public, 0, "P", ["public"])
    validate_line(dm, 0, "any", ["public"])
    validate_line(dm, 1, "free", [])
    for ctx, i, text, f in [
        (public, 0, "wrong", ["public"]),
        (dm, 0, "P", []),
        (dm, 0, "P", ["public", "locked"]),
        (dm, 1, "P", ["locked"]),
    ]:
        with bad(ValueError):
            validate_line(ctx, i, text, f)
    clip(game)
    ctx = context(game, "a", "dm")
    assert (
        ctx["tier"] == "high"
        and ctx["may_hint"] == ["extra"]
        and len(ctx["examples"]) == 3
    )
    ctx["facts"].clear()
    assert context(game, "a", "dm")["facts"]


def test_event_authority(game):
    assert not game.apply(None)
    with bad(ValueError):
        clip(game)
    hub(game)
    before = game.export()
    for patch in [
        dict(source="bad"),
        dict(confidence=2),
        dict(confidence=0),
        dict(points=100),
        dict(type="other"),
        dict(message_id=""),
    ]:
        with bad(ValueError):
            report(game, "minus", **patch)
    for key, val in [("10", "Y"), ("20", "Y"), ("30", "X")]:
        with bad(ValueError):
            report(game, "clip", key=key, content=val)
    assert before == game.export()
    assert clip(game, "m") and not clip(game, "m")
    assert report(game, "minus", "m")
    assert not report(game, "minus", "m")
    restored = replay(game.script, game.export())
    assert not clip(restored, "m") and not report(restored, "minus", "m")
    assert clip(game, "m2") and game.state.values["points"] == 1
    assert game.state.counts["clip"] == 2


def test_qa(game):
    hub(game)
    at = game.checkpoints[-1]["at"]

    def quote(g, text="P"):
        report(g, "quote", key="q1", content=text)

    with bad(ValueError):
        quote(game)
    with bad(ValueError):
        game.apply(dict(op="display", index=1))
    game.apply(dict(op="display", index=0))
    with bad(ValueError):
        quote(game, "wrong")
    restored = replay(game.script, game.export())
    quote(restored)
    assert restored.state.values["points"] == 1
    with bad(ValueError):
        quote(restored.restore_checkpoint(at))


def test_pact(game):
    hub(game)
    with bad(ValueError):
        choose(game, "bind")
    clip(game)
    assert "extra" in game.state.known and game.checkpoints[-1]["crossings"] == [
        ["a", "high", "up"]
    ]
    choose(game, "bind")
    assert game.state.bound == {"a"} and not settlement(game)["broken"]
    report(game, "minus")
    assert not game.state.bound and context(game, "a", "dm")["tier"] == "broken"
    game.apply(None, dict(channel="dm", actor="a", text="last"))
    game.apply(None, dict(channel="open", actor="a", text="other"))
    assert settlement(game) == dict(
        online={"a": True},
        broken={"a": dict(reason="minus", last="last", to=1, **{"from": 2})},
    )
    choose(game, "go")
    report(game, "accept")
    assert game.state.node == "fail"


def test_queue(game):
    work(game)
    for k in ["joke", "switch", "switch", "switch", "switch"] + ["offense"] * 4:
        report(game, k)
    assert game.state.pending == [
        "joke",
        "switch",
        "offense",
    ] and game.state.active == ("action", "A")
    with bad(ValueError):
        game.apply(dict(op="finish", name="A"))
    settle(game)
    assert game.state.active == ("insert", "t3") and game.state.counts["switch"] == 4
    with bad(ValueError):
        game.apply(dict(op="finish", name="s2"))
    game.apply(dict(op="finish", name="t3"))
    assert game.state.active == ("insert", "kick")
    game.apply(dict(op="finish", name="kick"))
    assert not game.state.active and game.state.counts["offense"] == 4
    assert replay(game.script, game.export()).state == game.state


def test_crisis_fault_chat(game):
    work(game)
    game.apply(None, dict(channel="open", text="hi", facts=["ready"]))
    assert not game.state.pending
    game.apply(dict(op="fault", name="renderer"))
    assert game.state.faults[-1]["fallback"] == "F" and game.state.node == "work"
    report(game, "help")
    assert game.state.active == ("crisis", "safe")
    with bad(ValueError):
        settle(game)
    with bad(ValueError):
        report(game, "switch")
    game.apply(dict(op="finish", name="safe"))
    assert game.state.active == ("action", "A")
    settle(game)


@pytest.mark.parametrize("elapsed,end", [(5, "start"), (6, "fail")])
def test_leave(game, elapsed, end):
    with bad(ValueError):
        game.apply(dict(op="return", elapsed=0))
    game.apply(dict(op="leave"))
    with bad(ValueError):
        choose(game, "next")
    game.apply(dict(op="return", elapsed=elapsed))
    assert game.state.node == end and game.state.returned == (elapsed <= 5)


def test_store(tmp_path, game):
    with bad(ValueError):
        Store(tmp_path, "../x")
    store = Store(tmp_path, "x")
    assert store.enter()
    t = store.started
    hub(game)
    for i in range(1, 7):
        store.save(i, game)
    for i in [0, 7, True]:
        with bad(ValueError):
            store.save(i, game)
    game.apply(None, dict(channel="open", text="raw"))
    clip(game)
    store.save(6, game)
    again = Store(tmp_path, "x")
    assert not again.enter()
    assert again.started == t
    assert not store.load(1, game.script).dialogue
    assert store.load(6, game.script).export() == game.export()
    assert "raw" not in json.dumps(game.export()["decisions"])
    with bad(FileNotFoundError):
        Store(tmp_path, "y").load(1, game.script)
    store.delete(1)
    with bad(FileNotFoundError):
        store.load(1, game.script)
    with bad(ValueError):
        game.restore_checkpoint(3)


def test_replay_tamper(game):
    hub(game)
    clip(game)
    s = deepcopy(game.script)
    s.events["clip"].points = 1
    with bad(ValueError, match="script mismatch"):
        replay(s, game.export())
    partial = replay(s, game.export(), debug=True)
    assert (
        partial.stopped == 3
        and len(partial.records) == 2
        and partial.state.values["points"] == 0
    )
    data = game.export()
    data["decisions"]["records"][1]["command"]["name"] = "bad"
    with bad(ValueError):
        replay(game.script, data)
    assert replay(game.script, data, True).stopped == 2


def test_graph(s):
    r = check(s)
    assert r["unreachable"] == ["unused"] and r["unreachable_choices"] == [
        ["start", "never"]
    ]
    assert r["endings"] == ["fail", "ok"]
    for key in r["witnesses"]:
        assert jump(s, r, key).state.node == key
    with bad(ValueError):
        jump(s, r, "unused")
    g = jump(s, r, "ok")
    assert g.state.bound == {"a"}
    full = design(s, r)
    assert full["nodes"] == len(s.beats) and "requires" in json.dumps(full)
    player = ring(g)
    assert player["path"] == g.path and player["checkpoints"][-1]["node"] == "ok"
    assert not any(
        json.dumps(k) in json.dumps(player)
        for k in ["requires", "points", "when", "facts"]
    )
    for c in player["checkpoints"]:
        assert g.restore_checkpoint(c["at"]).state.node == c["node"]


def test_checks_reachable_states_not_just_edges(s):
    s.beats["start"].choices["next"].to = "start"
    s.beats["start"].choices["fast"].to = "start"
    s.beats["start"].choices["fast"].failure = "start"
    s.beats["start"].leave = None
    with bad(ValueError, match="no path to ending"):
        check(s)
    s.beats["start"].choices = {"never": s.beats["start"].choices["never"]}
    s.beats["start"].events = []
    with bad(ValueError, match="dead end"):
        Session(s)


def test_early_example(s):
    beat = s.beats["start"]
    x = deepcopy(s.beats["hub"].examples[1])
    x.facts = ["extra"]
    beat.examples.append(x)
    with bad(ValueError, match="example leak"):
        check(s)


def test_reports_keep_original(game):
    raw = "  hi\n "
    event = dict(
        type="answer", source="open", origin="open/7", message_id="7", confidence=0.9
    )
    with bad(ValueError):
        game.report({**event, "origin": ""})
    assert game.report(event, dict(text=raw, channel="open", facts=["ready"]))
    assert not game.report(event)
    g = replay(game.script, game.export())
    assert g.dialogue[0]["line"]["text"] == raw
    assert len(g.dialogue) == 1 and not g.report(None)
    assert g.report(None, dict(text="?", channel="open"))
    data = g.export()
    data["dialogue"][0]["line"]["text"] = "modified"
    with bad(ValueError):
        replay(game.script, data)
    assert replay(game.script, data, True).stopped == 1


def test_dynamic_qa(s):
    s.beats["hub"].examples[0].mode = "meaning"
    g = Session(s)
    hub(g)
    cmd = dict(op="display", index=0)
    line = dict(actor="a", text=" P! ", channel="open", facts=["public"])
    with bad(ValueError):
        g.apply(cmd, {**line, "facts": []})
    g.apply(cmd, line)
    restored = replay(s, g.export())
    with bad(ValueError):
        report(restored, "quote", key="q1", content="P")
    report(restored, "quote", key="q1", content=" P! ")
    assert restored.state.values["points"] == 1


def test_leave_with_safety(game):
    game.apply(dict(op="leave"))
    report(game, "help")
    game.apply(dict(op="finish", name="safe"))
    game.apply(dict(op="return", elapsed=1))
    assert game.state.returned and not game.state.away


def test_count_branch_and_auto_check(s):
    s.events["answer"].count_limit = 3
    edge = s.beats["start"].choices["never"]
    edge.when = {"count:answer": [3]}
    r = check(s)
    assert jump(s, r, "unused").state.counts["answer"] == 3
    edge.when = {"count:answer": [4]}
    with bad(ValueError, match="guard"):
        check(s)


def test_unlock_branch(s):
    from monet.schema import Fact, Route

    s.facts["threshold"] = Fact(text="T", when={"tier:a": ["high"]})
    n = s.beats["hub"]
    n.goals = ["threshold"]
    n.routes = [Route(to="ok")]
    g = Session(s)
    hub(g)
    report(g, "minus")
    clip(g)
    assert g.state.node == "hub"
    g.apply(dict(op="display", index=0))
    report(g, "quote", key="q1", content="P")
    assert g.state.node == "ok" and g.checkpoints[-1]["crossings"]
    assert jump(s, check(s), "ok").state.node == "ok"


def test_presets(s):
    routes = json.loads((FIXTURE / "routes.json").read_text())
    for target, cmds in routes.items():
        g = Session(s)
        for c in cmds:
            g.apply(c)
        restored = replay(s, g.export())
        assert restored.stage()["ending"] and restored.state.node == target
        assert restored.export() == g.export()
    with bad(ValueError):
        Session(s).apply(routes["ok"][-1])


def test_stage(game):
    work(game)
    assert game.stage()["critical"] and game.stage()["active"] == ("action", "A")
    game.apply(dict(op="fault", name="filtered"))
    assert game.stage()["fallback"] == "F"
    settle(game)
    assert game.stage()["choices"] == ["go"] and not game.stage()["fallback"]
    clip(game)
    assert "bind" in game.stage()["choices"]
    with bad(ValueError):
        game.report(None, dict(actor="a", text="x", channel="open"))


def test_auto_nodes(s):
    from monet.schema import Beat, Route

    s.beats["auto"] = Beat(act="I", routes=[Route(to="start")])
    s.entry = "auto"
    r = check(s)
    assert r["transient"] == ["auto"]
    assert jump(s, r, "auto").path == ["auto", "start"]
    s.beats["auto"].routes[0].to = "auto"
    with bad(ValueError, match="automatic cycle"):
        check(s)


def test_scope_stage_and_check(s):
    from monet.schema import Event

    s.events["answer"].scope = "global"
    s.beats["start"].events = []
    s.beats["ask"].events = []
    s.events["accept"].scope = ["II"]
    s.beats["gate"].events = []
    s.events["unlock"] = Event(
        scope="global", source="ui", when={"flag": [1]}, set={"local": 1}
    )
    s.beats["start"].choices["never"].when = {"local": [1]}
    g = Session(s)

    def types():
        return {e["type"]: e for e in g.stage()["events"]}

    assert set(types()) == {"answer", "help"}
    with bad(ValueError):
        report(g, "unlock")
    with bad(ValueError):
        report(g, "accept")
    report(g, "answer")
    assert types()["unlock"] == dict(type="unlock", source="ui", verify=False)
    choose(g, "fast")
    assert "accept" in types() and "answer" in types()
    assert types()["clip"] == dict(type="clip", source="dm", verify=True)
    assert "quote" not in types()
    g.apply(dict(op="display", index=0))
    assert types()["quote"]["verify"]
    report(g, "help")
    assert set(types()) == {"help"}
    with bad(ValueError):
        report(g, "unlock")
    r = check(s)
    assert not r["unreachable_choices"]
    assert jump(s, r, "unused").state.node == "unused"
    assert jump(s, r, "ok").state.node == "ok"


@pytest.mark.parametrize("scope", ["global", ["I"]])
def test_scope_leak(s, scope):
    from monet.schema import Event

    s.events["early"] = Event(source="open", scope=scope, set={"local": 1})
    c = deepcopy(s.actors["a"].cards[0])
    c.when = {"node": ["start"], "local": [1]}
    c.knows = ["extra"]
    s.actors["a"].cards[0].when = {"local": [0]}
    s.actors["a"].cards.append(c)
    with bad(ValueError, match="card leak start"):
        check(s)


def test_scope_validation(s):
    from monet.schema import Event

    s.events["bad"] = Event(source="open", scope=["III"])
    with bad(ValueError, match="unknown references"):
        check(s)
    with bad(ValueError):
        Event(source="open", scope="wrong")
    with bad(ValueError):
        Event(source="open", scope=[])


def test_history_visibility_restore_and_card_change(s, tmp_path):
    from monet.schema import Actor

    s.actors["a"].observe = ["box"]
    s.actors["b"] = Actor(channels=["open", "box", "dm-b"], private="dm-b", cards=[])
    g = Session(s)
    hub(g)
    g.apply(None, dict(channel="open", text="p", facts=["locked"]))
    g.apply(None, dict(channel="dm", text="only a"))
    g.apply(None, dict(channel="dm-b", actor="b", text="only b"))
    g.apply(None, dict(channel="box", actor="b", text="reply"))
    g.apply(None, dict(channel="dm", actor="a", text="own"))
    a = context(g, "a", "open")
    assert [x["text"] for x in a["history"]] == ["p", "only a", "reply", "own"]
    assert "facts" not in a["history"][0]
    assert [x["text"] for x in context(g, "b", "open")["history"]] == [
        "p",
        "only b",
        "reply",
    ]
    assert context(g, "a", "dm", 2)["history"] == a["history"][-2:]
    assert context(g, "a", "open", 0)["history"] == []
    with bad(ValueError):
        context(g, "a", "open", -1)
    with bad(ValueError):
        context(g, "a", "box")
    with bad(ValueError):
        g.apply(None, dict(channel="box", actor="a", text="forbidden"))
    clip(g)
    high = context(g, "a", "dm")
    assert high["history"] == a["history"] and high["tier"] == "high"
    store = Store(tmp_path, "h")
    store.save(1, g)
    at = g.checkpoints[-1]["at"]
    g.apply(None, dict(channel="open", text="later"))
    assert context(store.load(1, s), "a", "dm") == high
    assert context(g.restore_checkpoint(at), "a", "dm") == high
    s.actors["a"].observe.append("dm-b")
    with bad(ValueError, match="foreign private"):
        Session(s)


def test_route_effects_and_shared_card(s):
    from monet.schema import Card

    rule = s.beats["work"].routes[0]
    rule.set = {"local": 0}
    rule.award = {"points": 2}
    s.actors["a"].cards = [
        Card(tier="*", text="all", knows=["public", "locked"], when={"node": ["hub"]})
    ]
    g = Session(s)
    choose(g, "next")
    report(g, "answer")
    g.apply(dict(op="action_settled", name="A"))
    assert g.state.values == dict(flag=1, local=0, points=2)
    assert context(g, "a", "open")["card"] == "all"
    assert g.records[-1]["crossings"] == [["a", "high", "up"]]
    assert replay(s, g.export()).state == g.state
    s.actors["a"].cards.append(Card(tier="high", text="conflict"))
    with bad(ValueError, match="overlapping cards"):
        check(s)
    s.actors["a"].cards.pop()
    rule.set = {"points": 0}
    with bad(ValueError, match="bad write"):
        check(s)
