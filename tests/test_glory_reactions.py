import json

from monet.glory import Game, VIEWERS
from monet.glory_reactions import RECHECK


def awake():
    g = Game(0)
    g.player("awaken")
    return g


def act(g, actor, kind, **attrs):
    opts = g.view(actor)["actions"]
    index = next(
        i
        for i, a in enumerate(opts)
        if a["kind"] == kind and all(a.get(k) == v for k, v in attrs.items())
    )
    g.commit(actor, {"index": index, "text": opts[index]["text"]})


def suggest(g, actor, intent="identity", line="Z_收件人独有"):
    g.player("offset", actor)
    g.player("gray", actor, line, intent)


def test_first_private_reaction_is_individual_and_has_no_public_side_effect():
    game = awake()
    for actor in VIEWERS:
        suggest(game, actor)
        act(game, actor, "edit")
    edits = [e for e in game.events if e["kind"] == "edit"]
    assert len({e["text"] for e in edits}) == len(VIEWERS)
    assert all(e["seen"] == [e["actor"]] for e in edits)
    assert not game.perceived("momo")


def test_asking_publicly_does_not_accept_the_claim_or_leak_its_text():
    g = awake()
    suggest(g, "cheese")
    act(g, "cheese", "edit", publish=True)
    assert "identity" not in g.facts["cheese"]
    assert not g.pending
    assert "Z_" not in str(g.view("momo"))
    assert "Z_" not in str(g.view("27"))
    assert "灰字" in g.perceived("momo")[-1]["text"]


def test_bluff_can_only_be_challenged_by_reader_then_answered_truthfully():
    g = awake()
    suggest(g, "cheese")
    act(g, "cheese", "edit", publish=True)
    g.read("cheese", "27")
    bluff = next(
        a for a in g.view("momo")["actions"] if "我没见过原文" in a.get("aim", "")
    )
    act(g, "momo", "reply", aim=bluff["aim"])
    g = Game.restore(json.loads(json.dumps(g.save())))
    assert "我没见过原文" in str(g.view("momo")["memory"])
    assert "我没见过原文" not in str(g.screen())
    assert all("我没见过原文" not in str(g.view(a)) for a in VIEWERS)
    assert all(
        not any(o["text"] == RECHECK for o in g.view(a)["actions"]) for a in VIEWERS
    )
    g.read("cheese", "public")
    act(g, "cheese", "question", text=RECHECK)
    assert g.perceived("momo")[-1]["actor"] == ""
    assert g.screen()["events"][-1]["actor"] == ""
    assert len(g.view("momo")["actions"]) == 2
    assert all(
        o["fixed"] and "不是我写的" in o["text"] for o in g.view("momo")["actions"]
    )
    ref = g.questions[0]
    g.read("night", "27")
    act(g, "momo", "reply")
    assert g.events[-1]["answer"] == ref
    assert not g.questions
    assert not any(o["text"] == RECHECK for o in g.view("cheese")["actions"])
    suggest(g, "night")
    assert "改口" not in str(g.view("night")["actions"])
    g.read("night", "public")
    assert "改口" in str(g.view("night")["actions"])
    g.emit("xiaoman", "public", "谁在我输入框里打字？")
    assert not any(
        "我没见过原文" in o.get("aim", "") for o in g.view("momo")["actions"]
    )


def test_rejection_or_private_promise_changes_next_response():
    g = awake()
    suggest(g, "cheese", "pledge", "替我保密")
    act(g, "cheese", "edit")
    suggest(g, "cheese")
    assert all(not o.get("publish") for o in g.view("cheese")["actions"])
    act(g, "cheese", "reject")
    assert g.facts["cheese"] == {"pledge"}
    assert not g.perceived("momo")
