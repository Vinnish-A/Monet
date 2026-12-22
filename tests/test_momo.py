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
    assert not context(s, "寞寞", "public")["examples"]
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
    assert s.state.values["quota"] == 3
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
    assert "throw_pen" in s.stage()["choices"]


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
    assert s.state.active == ("insert", "panic_exit")
    assert s.state.node == "negotiate"
    s.apply(dict(op="finish", name="panic_exit"))
    assert "bind_小满" not in s.stage()["choices"]


def test_awaken_or_lose(script):
    lost = play_proof(script, "another_light")
    assert lost.state.counts["walkout"] == 1 and "clear" in lost.path
    s = play_proof(script, "another_light", lambda s: s.state.node == "negotiate")
    report(s, "dark_done")
    report(s, "ask_868")
    report(s, "wake_clip", key="868:end", content=script.tables["vod"]["868:end"])
    assert s.state.node == "negotiate"
    assert s.state.active == ("insert", "realize")
    s.apply(dict(op="finish", name="realize"))
    assert "done" not in s.stage()["choices"]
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


def test_ring_names_every_node_for_the_player(script):
    from monet import ring

    nodes = ring(Session(script))["nodes"]
    assert len(nodes) == len(script.beats)
    for node in nodes:
        assert node["title"] and node["title"] != node["id"]
        assert not any(word in node["title"] for word in ("Agent", "状态机", "节点"))
    assert {n["id"] for n in nodes if n["ending"]} == {"dead", "A", "B", "C", "Ω"}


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


def test_slot_time_and_shortcut(script, tmp_path):
    from monet import Store
    from scripts.momo.rules import push_door, world, replay_message

    store = Store(tmp_path, "test")
    s = second_act(script)
    for k in ("ask_412", "ask_868", "ask_655", "ask_hidden", "dm_655"):
        report(s, k)
    assert world(s.seed)[0][:2] in replay_message(s, 655)
    settle(s)
    s.apply(dict(op="finish", name="reply_655"))
    for _ in range(3):
        settle(s)
    choose(s, "honest")
    settle(s)
    choose(s, "continue")
    for _ in range(4):
        settle(s)
    choose(s, "throw_pen")
    settle(s)
    choose(s, "drag")
    settle(s)
    settle(s)
    choose(s, "code")
    settle(s)
    assert s.state.node == "mislead"
    settle(s)
    store.save(1, s)
    room = int(world(s.seed)[1])
    push_door(s, store, room, now_ns=store.started + 1799 * 10**9)
    settle(s)
    assert s.state.node == "Ω" and "empty" not in s.path
    restored = store.load(1, script)
    push_door(restored, store, room, now_ns=store.started + 1801 * 10**9)
    assert restored.state.node == "ritual"


def test_seed_and_survivors(script):
    from scripts.momo.rules import (
        world,
        departures,
        outcome,
        advance_visits,
        visits,
        wait_seconds,
    )

    for i in range(1024):
        password, room = world(i)
        assert len(set(password)) == 4 and "0" not in password
        assert 3 <= int(room[1]) <= 6 and 3 <= int(room[2:]) <= 14 and room != "0314"
    s = to_pen(script)
    choose(s, "signal")
    batch = departures(s, ["小满", "夜航", "芝士焗饭", "27"])
    assert batch[0] == "27"
    assert wait_seconds(s, "27", True) == 1
    assert 11 <= wait_seconds(s, "夜航", True) <= 21
    for a in batch:
        report(s, "exit_" + a)
    choose(s, "drag")
    choose(s, "enter")
    settle(s)
    first, who = next(visits(s))
    assert 60 <= first <= 110
    assert advance_visits(s, first - 1) == []
    assert advance_visits(s, first) == [who]
    assert advance_visits(s, first) == []
    choose(s, "code")
    settle(s)
    choose(s, "true_door")
    choose(s, "cross")
    assert not advance_visits(s, 999)
    settle(s)
    assert outcome(s)["dead"] == [who]
    assert outcome(s)["titles"] == ["葫芦娃"]
    assert outcome(replay(script, s.export())) == outcome(s)


def test_tapping_defers_interruptions(script):
    s = second_act(script)
    tap(s)
    for _ in range(4):
        report(s, "offence")
    assert s.state.active is None and s.stage()["timeout"] == 45
    report(s, "crisis")
    assert s.state.active == ("crisis", "safety_pause")
    s.apply(dict(op="finish", name="safety_pause"))
    choose(s, "drink")
    assert s.state.active == ("action", "drink")
    settle(s)
    assert s.state.active == ("insert", "kick")
    s.apply(dict(op="finish", name="kick"))
    assert s.state.active == ("action", "focus")


def test_recognition_is_scoped(script):
    from scripts.momo.rules import language

    s = Session(script)
    assert "逐位试探" in language(s, "qbox")
    assert "逐位试探" not in language(s, "public")
    assert "核对证据" not in language(s, "dm:27")
    report(s, "probe_digit")
    report(s, "probe_again")
    assert s.state.values["box"] == "locked"
    assert "逐位试探" not in language(s, "qbox")
    report(s, "dark_done")
    assert "逐位试探" in language(s, "qbox")
    assert all(v.count("“") >= 2 for v in script.tables["intent"].values())


def test_early_signal_and_signal_timeout(script):
    s = play_proof(script, "all_firm", lambda s: len(s.state.bound) == 4)
    choose(s, "early_27")
    report(s, "also_小满")
    report(s, "premature")
    assert s.state.active == ("insert", "premature")
    s.apply(dict(op="finish", name="premature"))
    choose(s, "done")
    fields = s.state.summaries["IV"]["fields"]
    assert fields["27"] == fields["小满"] == "dead"
    assert fields["夜航"] == "idle"
    s = to_pen(script)
    choose(s, "signal")
    report(s, "exit_27")
    s.apply(dict(op="leave"))
    s.apply(dict(op="return", elapsed=31))
    assert s.state.node == "dead"


def test_stall_and_done_settle_the_same_pacts(script):
    def finish(exit_name):
        s = play_proof(script, "all_firm", lambda s: len(s.state.bound) == 4)
        choose(s, exit_name)
        assert s.state.node == "clear"
        return s.state.summaries["IV"]

    assert finish("stall") == finish("done")


def test_interim_deadlines(script):
    s = Session(script)
    assert s.stage()["timeout"] == 45
    timeout(s)
    assert s.state.node == "visiting"
    for _ in range(3):
        settle(s)
    timeout(s)
    settle(s)
    settle(s)
    assert s.stage()["timeout"] == 20
    timeout(s)
    settle(s)
    assert s.state.values["unreturned"]
    for _ in range(4):
        settle(s)
    assert s.stage()["timeout"] == 60
    timeout(s)
    assert s.state.node == "archive"
    s = to_pen(script)
    choose(s, "return_pen")
    for _ in range(3):
        settle(s)
    for i in range(1, 12):
        assert s.stage()["timeout"] == 12
        assert s.state.node == f"erase{i}"
        choose(s, "cleared" if i < 11 else "last_clear")
    settle(s)
    assert s.state.node == "B"


def test_disconnect_and_grace(script):
    s = Session(script)
    for elapsed in (60, 31):
        s.apply(dict(op="leave"))
        s.apply(dict(op="return", elapsed=elapsed))
        if elapsed == 60:
            assert s.stage()["grace"] == 30 and s.state.node == "welcome"
    assert s.state.node == "dead"
    for name, t in [("alone", 60), ("doors1", 30)]:
        s = play_proof(script, name)
        settle(s)
        choose(s, "deny")
        settle(s)
        settle(s)
        choose(s, "refuse")
        settle(s)
        assert s.stage()["timeout"] == t
        timeout(s)
        assert s.state.node == "dead"


def test_early_box_lock_and_retry(script):
    s = second_act(script)
    for remaining in (2, 1, 0):
        report(s, "box_spent")
        assert s.state.values["quota"] == remaining
        assert s.state.values["box"] == ("open" if remaining else "locked")
    report(s, "dark_lost")
    assert s.state.values["box"] == "locked" and s.state.values["quota"] == 0
    report(s, "dark_done")
    assert s.state.values["box"] == "open" and s.state.values["quota"] == 3
    assert replay(script, s.export()).state == s.state


def test_dark_room(script):
    s = play_proof(script, "alone", lambda s: s.state.node == "empty")
    for key, expected in [
        ("dark_lost", 0),
        ("dark_done", 3),
        ("dark_done", 5),
        ("box_spent", 4),
        ("probe_digit", 3),
        ("probe_again", 2),
    ]:
        report(s, key)
        assert s.state.values["quota"] == expected
    assert s.state.values["box"] == "locked"
    assert s.stage()["active"] is None or s.stage()["active"][0] != "insert"
    report(s, "dark_done")
    report(s, "box_cooldown")
    assert s.state.values["quota"] == 0 and s.state.values["box"] == "locked"
    report(s, "dark_lost")  # 输了不给额度，箱子还锁着，要再玩一局
    assert s.state.values["quota"] == 0 and s.state.values["box"] == "locked"
    report(s, "dark_done")
    report(s, "probe_digit")
    report(s, "probe_again")
    assert s.state.values["quota"] == 1 and s.state.values["box"] == "locked"
    assert replay(script, s.export()).state == s.state


def test_penalties_and_order(script):
    from scripts.momo.rules import departures

    s = second_act(script)
    report(s, "urge_leave")
    assert all(
        s.state.values["trust" + a] == -15 for a in ("夜航", "27", "小满", "芝士焗饭")
    )
    report(s, "mock_小林")
    report(s, "mock_阿柚")
    report(s, "sarcasm_小满")
    assert s.state.values["trust27"] == -30
    assert s.state.values["trust小满"] == -45
    s = play_proof(script, "all_firm", lambda s: len(s.state.bound) == 4)
    before = s.state.values.copy()
    choose(s, "early_27")
    report(s, "also_小满")
    report(s, "premature")
    assert s.state.active == ("insert", "premature")
    s.apply(dict(op="finish", name="premature"))
    for name in ("夜航", "27", "小满", "芝士焗饭"):
        k = "trust" + name
        assert s.state.values[k] == before[k] - (
            20 if name in ("夜航", "芝士焗饭") else 0
        )
    s = to_pen(script)
    choose(s, "signal")
    assert departures(s, ["小满", "芝士焗饭", "夜航", "27"]) == [
        "27",
        "夜航",
        "芝士焗饭",
        "小满",
    ]
    from scripts.momo.rules import wait_seconds

    assert wait_seconds(s, "夜航", True) == wait_seconds(s, "芝士焗饭", True)


def test_unavailable_people_are_not_penalized(script):
    s = play_proof(script, "another_light", lambda s: s.state.counts.get("walkout"))
    before = s.state.values.copy()
    report(s, "mock_cheese")
    assert s.state.values["trust27"] == before["trust27"]
    assert s.state.values["trust芝士焗饭"] == before["trust芝士焗饭"]
    assert s.state.values["trust夜航"] == before["trust夜航"] - 15
    assert s.state.values["trust小满"] == before["trust小满"] - 15


def test_forwarded_subjects_cover_all_sources(script):
    questions = {
        example.qa
        for beat in script.beats.values()
        for example in beat.examples
        if example.qa
    }
    assert set(script.tables["subjects"]) == questions | set(script.tables["vod"])


def test_rank_and_durations_share_the_room_seed(script):
    from scripts.momo.rules import world, intimacy_board, replay_catalog

    for seed in (1, 21, 7821, 987654321):
        s = Session(script, seed)
        assert replay_catalog(s) == {}
        pin, room = world(seed)
        board = intimacy_board(seed)
        assert len(set(board)) == 9
        assert (
            "".join(
                str(board.index(x) + 1) for x in ("原主播", "橘子汽水", "阿柚", "小林")
            )
            == pin
        )
    s = second_act(script)
    for key in ("ask_868", "ask_412", "ask_655", "ask_hidden"):
        report(s, key)
    assert replay_catalog(s) == {
        "0": world(s.seed)[1][:2] + ":" + world(s.seed)[1][2:],
        "412": "3:39:12",
        "655": "3:44:51",
        "868": "3:47:40",
    }


def test_shaky_cheese_does_not_join_the_queue(script):
    from scripts.momo.rules import (
        outcome,
        visits,
        advance_visits,
        departures,
        hesitation,
    )

    s = Session(script)
    for cmd in script.summaries["IV"].proofs["all_firm"].commands:
        if cmd.get("event", {}).get("type") in (
            "old_pen_confirm_芝士焗饭",
            "inside_confirm_芝士焗饭",
        ):
            continue
        s.apply(cmd)
    assert s.state.values["trust芝士焗饭"] == 80
    assert s.state.summaries["IV"]["fields"]["芝士焗饭"] == "shaky"
    for name in (
        "clear",
        "deny",
        "deny",
        "memory",
        "refuse",
        "kick",
        "back",
        "spill",
        "drag",
        "signal",
    ):
        if s.state.active:
            settle(s)
        else:
            choose(s, name)
    assert not hesitation(s, ["27"])
    assert hesitation(s, ["芝士焗饭"])
    assert "芝士焗饭" not in departures(s, ["芝士焗饭", "27"])
    order = ["27", "小满", "夜航"]
    for actor in order:
        report(s, "exit_" + actor)
    choose(s, "enter")
    settle(s)
    assert advance_visits(s, 360) == order
    assert advance_visits(s, 361) == []
    result = outcome(s, order + ["芝士焗饭"])
    assert result["broken"]["芝士焗饭"]["reason"] == "hesitate"
    assert result["online"]["芝士焗饭"]
    assert [a for _, a in visits(s)] == order
    assert all(a in line for a, line in zip(order, result["pursuit"][1:4], strict=True))
    assert set(result["dead"]) == set(order)


@pytest.mark.parametrize("spent", [False, True])
def test_every_paid_tap_choice_rescues_before_settlement(script, spent):
    initial = second_act(script, spent)
    tap(initial)
    choices = initial.stage()["choices"]
    assert {"paid_action", "drink"} <= set(choices)
    if not spent:
        assert "throw_pen" in choices
    for choice in choices:
        s = replay(script, initial.export())
        choose(s, choice)
        assert s.state.values["saved"] == 1
        assert bool(s.state.values["throw"]) == (choice == "throw_pen")
        assert s.state.active == ("action", s.state.node)
        assert s.state.node == {"drink": "drink", "throw_pen": "thrown"}.get(choice, "interrupt")
        restored = replay(script, s.export())
        settle(restored)
        assert restored.state.node == ("window" if choice == "throw_pen" else "focus")
        assert restored.state.values["saved"] == 1


def test_look_merges_in_flight_but_next_tier_still_plays(script):
    s = Session(script)
    report(s, "away_screen")
    report(s, "away_screen")
    assert s.state.counts["away_screen"] == 2
    timeout(s)
    assert s.state.node == "visiting" and s.state.active == ("insert", "look")
    s.apply(dict(op="finish", name="look"))
    assert s.state.active == ("action", "visiting")
    assert replay(script, s.export()).state == s.state

    s = second_act(script)
    while s.state.active:
        settle(s)
    report(s, "away_screen")
    report(s, "away_screen")
    assert s.state.active == ("insert", "closer")
    s.apply(dict(op="finish", name="closer"))
    assert s.state.active == ("insert", "shadow")


def test_recording_quotes_are_timed_and_attributed():
    from scripts.momo import knowledge

    rows = knowledge.excerpt("868", knowledge.seconds("3:47:25"))
    assert knowledge.own_line("27", rows, "小林别关页面", "") == [
        "3:47:21", "弹幕", "27", "小林别关页面"
    ]
    assert knowledge.own_line("小满", rows, "", "评论") == [
        "3:47:25", "评论", "小满", "小林后来真没来过"
    ]
    assert not knowledge.own_line("27", rows, "", "评论")
    assert knowledge.clip_matches("868:end", knowledge.seconds("3:47:25"))
    assert not knowledge.clip_matches("868:end", knowledge.seconds("0:00:25"))
    assert not knowledge.clip_matches("868:end", knowledge.seconds("3:47:41"))
    assert "0" not in knowledge.recordings()
