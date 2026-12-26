"""Wall-clock independent community tests. One advance equals one story second."""

import json
import pytest
from monet.glory import Game, CAST
from monet.glory_community import CPM, typing_seconds


def room():
    game = Game(9)
    game.player("awaken")
    return game


def pick(game, actor, kind, text="", **where):
    options = game.view(actor)["actions"]
    index = next(
        i
        for i, a in enumerate(options)
        if a["kind"] == kind and all(a.get(k) == v for k, v in where.items())
    )
    return dict(index=index, text=text)


def note(game, actor, to, text):
    return pick(game, actor, "dm", text, target=to, fixed=None)


def restored(game):
    return Game.restore(json.loads(json.dumps(game.save())))


def test_every_speaker_has_a_clock():
    assert set(CAST) == set(CPM)
    for who in CAST:
        assert typing_seconds(who, {"kind": "dm"}, "字" * CPM[who]) >= 60
        assert typing_seconds(
            who, {"kind": "draft"}, "这句话还没打完呢"
        ) > typing_seconds(who, {"kind": "draft"}, "嗯")
    assert typing_seconds("momo", {"kind": "reply", "answer": 1}, "不是我的") == 5


def test_fast_and_slow_can_overlap_and_restore_without_exposing_drafts():
    game = room()
    game.read("newcomer", "cheese")
    line = "我还在看你刚才说的那件事"
    slow = note(game, "night", "newcomer", line)
    game.schedule("night", slow)
    game.schedule("cheese", note(game, "cheese", "newcomer", "在吗"))
    with pytest.raises(ValueError, match="composing"):
        game.schedule("night", slow)
    due = game.writing["night"]["until"]
    for _ in range(due - 1):
        game.advance()
        assert line not in str(game.screen())
    assert game.perceived("newcomer")[0]["text"] == "在吗"
    game = restored(game)
    game.advance()
    assert not game.writing
    assert line not in str(game.records("newcomer"))
    game.read("newcomer", "night")
    for _ in range(4):
        game.advance()
    assert [e["text"] for e in game.records("newcomer")["conversations"]["night"]] == [
        line
    ]


def test_typing_can_resume_after_gray_but_not_after_departure():
    game = room()
    line = "我晚点再跟你对一遍"
    game.schedule("27", note(game, "27", "cheese", line))
    due = game.writing["27"]["until"]
    game.advance()
    game.player("offset", "27")
    game.player("gray", "27", "在吗", "other")
    game = restored(game)
    for _ in range(3):
        game.advance()
    game.schedule("27", pick(game, "27", "reject"))
    assert game.writing["27"]["until"] == due + 3
    gone = restored(game)
    gone.depart("cheese")
    for _ in range(due):
        game.advance()
        gone.advance()
    assert sum(e["text"] == line for e in game.events) == 1
    assert not any(e["text"] == line for e in gone.events)


def test_box_answers_are_bound_to_original_questions_during_typing():
    game = room()
    game.read("27", "night")
    game.emit("cheese", "question", "第一条")
    game.schedule("momo", pick(game, "momo", "reply"))
    game.emit("night", "question", "第二条")
    game.emit("xiaoman", "public", "公屏消息")
    game.emit("night", "dm", "单独写给新人的", "newcomer")
    while game.writing:
        game.advance()
    assert game.box_unread("27")
    assert not game.records("27")["box"]
    game.schedule("27", pick(game, "27", "inspect", window="box"))
    rows = game.records("27")["box"]
    assert [row["question"] for row in rows] == ["第一条", "第二条"]
    assert rows[0]["answer"] and rows[1]["answer"] is None
    assert game.lookup("27", "box", [2, 1]) == rows[::-1]
    assert not game.records("27")["public"]
    with pytest.raises(ValueError, match="not visible"):
        game.lookup("27", "newcomer", [1])
    assert all(
        e["actor"] == "" for e in game.perceived("27") if e["kind"] == "question"
    )
    assert not game.box_unread("27")


def test_notes_stay_personal_and_rebind_after_old_mail_is_read():
    g = room()
    g.emit("cheese", "dm", "这条还没读", "27")
    g.emit("newcomer", "public", "你那边也有吗")
    g.emit("newcomer", "public", "刚才还在")
    pick1 = pick(g, "27", "wait")
    pick1["notes"] = {
        "目标": "Z_查清个人问题",
        "判断": {"新人": {"猜测": "Z_没看清", "依据": [1, 2]}},
        "拟稿": "Z_先别发",
    }
    g.schedule("27", pick1)
    g = restored(g)
    g.read("27", "cheese")
    view = g.view("27")
    assert view["notes"]["判断"]["新人"]["依据"] == [2, 3]
    assert "Z_" not in str(g.screen())
    for actor in CAST:
        if actor != "27":
            assert "Z_" not in str(g.view(actor))
    assert not g.drafts and not g.writing and not g.facts["27"]
    view["notes"]["判断"].clear()
    assert g.view("27")["notes"]["判断"]
    g.schedule(
        "27", dict(pick(g, "27", "wait"), notes={"拟稿": None, "判断": {"新人": None}})
    )
    assert g.view("27")["notes"] == {"目标": "Z_查清个人问题"}
    assert not room().view("27")["notes"]


def test_notes_survive_interrupted_message_without_sending_it():
    g = room()
    proposal = note(g, "night", "cheese", "这条发不出去")
    proposal["notes"] = {"待核": "Z_等对方解释", "下一步": "Z_有消息再回"}
    g.schedule("night", proposal)
    g.depart("cheese")
    g = restored(g)
    while g.writing:
        g.advance()
    assert g.view("night")["notes"] == proposal["notes"]
    assert "Z_" not in str(g.screen())
    assert not any(e["text"] == proposal["text"] for e in g.events)
