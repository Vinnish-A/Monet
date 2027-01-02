import json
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


def seated(script, seed=42):
    """He sent 在吗 and she answered: the welcome beat."""
    s = Session(script, seed)
    choose(s, "zaima")
    settle(s)
    return s


def test_moli_tracks_act_without_adding_a_kick_or_changing_records(script):
    from scripts.momo.rules import moli

    s = Session(script, 42)
    assert moli(s) is None
    seen = {}
    for cmd in script.summaries["IV"].proofs["alone"].commands:
        s.apply(cmd)
        act = s.stage()["act"]
        if act in seen:
            continue
        before = s.export()
        badge = moli(s)
        assert s.export() == before
        assert moli(replay(script, before)) == badge
        if act == "V":
            assert badge is None
            break
        if act == "IV":
            trigger = {"empty": "stare", "back": "restore", "negotiate": "normal"}[s.state.node]
            assert badge == dict(level=1, trigger=trigger, rooms={})
            seen[s.state.node] = trigger
            continue
        seen[act] = badge["trigger"]
        assert badge["level"] == 1
        assert badge["return_line"] == "我就知道他们不会留你的。"
        rooms = badge["rooms"]
        hosts = dict(asmr="绒耳", kitchen="游动小厨", game="弯道超车", sing="月眠", study="青禾")
        assert rooms.keys() == hosts.keys()
        for key, host in hosts.items():
            room = rooms[key]
            assert 3 <= len(room["lines"]) <= 4
            assert any(line["by"] == host for line in room["lines"])
            assert any(line["by"] != host for line in room["lines"])
            offline = key == "study"
            assert room["offline"] is offline
            assert room["removed"] == ("主播已下播" if offline else "你已被主播移出直播间")
        assert rooms["study"]["retry"] == dict(by="青禾", text="还在。")
    assert s.stage()["act"] == "V"
    assert seen == {"I": "speak", "II": "linger", "III": "enter",
                    "empty": "stare", "back": "restore", "negotiate": "normal"}


def test_empty_chair_gaze_follows_room_and_releases_on_exit(script):
    from scripts.momo.rules import moli

    s = Session(script, 42)
    for cmd in script.summaries["IV"].proofs["alone"].commands:
        s.apply(cmd)
        if s.state.node == "empty":
            break
    assert s.stage()["timeout"] == 180
    assert not s.stage()["critical"]
    s.apply(dict(op="leave"))
    assert s.stage()["grace"] == 60 and s.state.away
    assert moli(s) == dict(level=1, trigger="stare", rooms={})
    expired = replay(script, s.export())
    assert moli(expired) == moli(s)
    expired.apply(dict(op="return", elapsed=61))
    assert expired.state.node == "dead" and moli(expired) is None
    s.apply(dict(op="return", elapsed=12))
    assert s.stage()["grace"] == 30 and moli(s)["trigger"] == "stare"
    choose(s, "intercept_pen")
    table = replay(script, s.export())
    choose(table, "pull_pen")
    assert table.stage()["act"] == "V" and moli(table) is None
    timeout(s)
    assert s.state.active == ("action", "back") and moli(s)["trigger"] == "restore"
    settle(s)
    assert moli(s) == dict(level=1, trigger="normal", rooms={})
    assert not s.state.away and not s.state.out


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
    s = seated(script)
    assert "pen" not in context(s, "27", "dm:27")["facts"]
    assert s.report(None, dict(channel="public", text="我看看外面的雨"))
    assert s.state.node == "welcome"
    choose(s, intro)
    assert not context(s, "寞寞", "public")["examples"]
    for node in (intro, "delivery", "heart_plea"):
        assert s.state.node == node
        assert "paid_action" not in s.stage()["choices"]
        settle(s)
    assert s.state.node == "cheese_order" and s.state.values["cheese_spent"] == 200
    assert not s.state.values["spent"] and "paid_action" not in s.stage()["choices"]
    settle(s)
    assert s.state.node == "request" and "rooster" not in s.state.visited
    choose(s, order) if order else timeout(s)
    with pytest.raises(ValueError):
        s.apply(dict(op="timeout", elapsed=999))
    settle(s)
    settle(s)
    choose(s, "return_pen" if returned else "withhold")
    settle(s)
    assert s.state.node == "rooster"
    settle(s)
    assert s.state.node == "visitor"
    assert s.state.values["quota"] == 3
    assert s.state.values["spent"] == bool(order)
    assert s.state.values["unreturned"] == (not returned)
    assert replay(script, s.export()).state == s.state


def second_act(script, spent=False):
    s = seated(script)
    choose(s, "exam")
    for _ in range(4):
        settle(s)
    if spent:
        choose(s, "paid_action")
    else:
        timeout(s)
    settle(s)
    settle(s)
    choose(s, "return_pen")
    settle(s)
    settle(s)
    return s


def pardon(s):
    for _ in range(4):
        settle(s)
    choose(s, "honest")
    settle(s)
    s.apply(dict(op="timeout", elapsed=1020))
    settle(s)
    assert s.state.node == "pardon"


def knock(s):
    pardon(s)
    for _ in range(5):
        settle(s)
    assert s.state.node == "knock"


def test_vod_and_double(script):
    s = second_act(script)
    report(s, "ask_412")
    report(s, "ask_655")
    with pytest.raises(ValueError):
        report(s, "ask_hidden")
    report(s, "ask_868")
    report(s, "ask_hidden")
    assert s.state.values["day0"]


@pytest.mark.parametrize("response", ["paid_action", "recall", "timeout", "open_door"])
def test_rescue(script, response):
    s = second_act(script)
    knock(s)
    report(s, "expose40")
    report(s, "excuse")
    s.apply(dict(op="finish", name="excuse"))
    s.report(None, {"channel": "public", "text": "别开门"})
    assert s.state.node == "knock"
    if response == "timeout":
        timeout(s)
    elif response == "open_door":
        report(s, response)
    else:
        choose(s, response)
    if response == "paid_action":
        assert s.state.node == "refund_wait" and not s.state.values["saved"]
        timeout(s)
        choose(s, "use_wand")
        assert not s.state.values["saved"]
        choose(s, "track_wand")
    settle(s)
    assert s.state.node == {"paid_action": "hiding", "recall": "rest"}.get(response, "gone")
    timeout(s)
    assert s.state.node == "round"
    alive = response in ("paid_action", "recall")
    if alive:
        said = [x["text"] for x in context(s, "芝士焗饭", "dm:芝士焗饭")["examples"]]
        assert said == (["停了"] if response == "paid_action" else [])
    settle(s)
    assert s.state.node == "focus"
    assert s.state.values["saved"] == alive
    settle(s)
    assert s.state.values["trust芝士焗饭"] == {"paid_action": 20, "recall": -20}.get(response, 0)
    assert s.state.values["trust夜航"] == (-20 if response == "recall" else 0)
    assert s.state.values["state芝士焗饭"] == ("open" if alive else "dead")


@pytest.mark.parametrize("node", ["pardon", "downstairs"])
def test_convinced_cheese_never_leaves(script, node):
    s = second_act(script)
    pardon(s)
    if node == "downstairs":
        settle(s)
    report(s, "convince_芝士焗饭")
    settle(s)
    assert s.state.node == "lazy"
    settle(s)
    assert s.state.node == "rest"
    timeout(s)
    settle(s)
    settle(s)
    assert "borrowed" not in s.path and s.state.values["trust芝士焗饭"] == 30
    assert not {"lie_芝士焗饭", "remember_芝士焗饭"} & {e["type"] for e in s.stage()["events"]}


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
    choose(s, "stall")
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
    assert s.state.values["trust小满"] == 20
    report(s, "exam412_vague_小满")
    report(
        s, "exam412_rest_小满", key="412:exam", content=script.tables["vod"]["412:exam"]
    )
    assert s.state.values["trust小满"] == 50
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
    s.apply(dict(op="return", elapsed=0))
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
    assert {n["id"] for n in nodes if n["ending"]} == {"dead", "A", "B", "C"}


def test_every_ending_replays(script):
    from monet import check, jump

    r = check(script)
    assert not (r["unreachable"] or r["unreachable_choices"] or r["unproven_nodes"])
    assert set(r["endings"]) == set(r["proven_endings"]) == {"dead", "A", "B", "C"}
    for name in r["proven_endings"]:
        s = jump(script, r, name)
        assert replay(script, s.export()).state.node == name
    assert {x.mode for b in script.beats.values() for x in b.examples} == {
        "literal",
        "meaning",
    }


def test_true_door_and_restored_slot_enter_ritual(script, tmp_path):
    from monet import Store
    from scripts.momo.rules import push_door, world, replay_message

    s = second_act(script)
    for k in ("ask_412", "ask_868", "ask_655", "ask_hidden", "dm_655"):
        report(s, k)
    assert world(s.seed)[0][:2] in replay_message(s, 655)
    store = Store(tmp_path, "test")
    s = to_pen(script)
    choose(s, "drag")
    choose(s, "enter")
    settle(s)
    choose(s, "code")
    settle(s)
    assert s.state.node == "stairs"
    store.save(1, s)
    room = int(world(s.seed)[1])
    push_door(s, room)
    assert s.state.node == "ritual"
    restored = store.load(1, script)
    push_door(restored, room)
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

    rooms = set()
    for i in range(1024):
        password, room = world(i)
        assert len(set(password)) == 4 and "0" not in password
        rooms.add(room)
    assert rooms == {f"0{floor}{n:02}" for floor in range(4, 7) for n in range(3, 15)}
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


def test_knocking_defers_a_kick_until_he_is_back(script):
    s = second_act(script)
    pardon(s)
    settle(s)
    settle(s)
    for _ in range(4):
        report(s, "offence")
    assert s.state.active == ("action", "early_bell")
    for _ in range(3):
        settle(s)
    assert s.state.node == "knock" and s.state.active == ("insert", "kick")
    choose(s, "paid_action")
    s.apply(dict(op="finish", name="kick"))
    assert s.stage()["grace"] == 30 and not s.state.active
    s.apply(dict(op="return", elapsed=3))
    assert s.state.node == "refund_wait" and not s.state.values["saved"]


def test_early_signal_and_signal_timeout(script):
    s = play_proof(script, "all_firm", lambda s: len(s.state.bound) == 4)
    choose(s, "early_27")
    report(s, "also_小满")
    report(s, "premature")
    assert s.state.active == ("insert", "premature")
    s.apply(dict(op="finish", name="premature"))
    choose(s, "stall")
    fields = s.state.summaries["IV"]["fields"]
    assert fields["27"] == fields["小满"] == "dead"
    assert fields["夜航"] == "idle"
    s = to_pen(script)
    choose(s, "signal")
    report(s, "exit_27")
    s.apply(dict(op="leave"))
    s.apply(dict(op="return", elapsed=31))
    assert s.state.node == "dead"


URGING = ("arrival", "poke", "nudge", "flood", "tips", "stare")


def test_silent_newcomer_is_urged_then_removed(script):
    s = Session(script)
    spent = []
    for node in URGING:
        assert s.state.node == node and s.stage()["choices"] == ["zaima"]
        spent.append(s.stage()["timeout"])
        timeout(s)
    assert spent == [60, 40, 50, 30, 25, 25]
    assert s.state.node == "removed" and not s.stage()["ending"]
    for node in ("flood", "stare", "stare"):
        settle(s)
        assert s.state.away
        s.apply(dict(op="return", elapsed=8))
        assert s.state.node == node
        while s.state.node != "removed":
            timeout(s)
    settle(s)
    assert s.state.node == "dead" and s.state.kicks == {"zaima": 4}


@pytest.mark.parametrize("node", URGING)
def test_greeting_works_at_every_rung(script, node):
    s = Session(script)
    while s.state.node != node:
        timeout(s)
    choose(s, "zaima")
    assert s.stage()["active"] == ("action", "hello")
    settle(s)
    assert s.state.node == "welcome" and s.stage()["timeout"] == 45


def test_interim_deadlines(script):
    s = seated(script)
    assert s.stage()["timeout"] == 45
    timeout(s)
    assert s.state.node == "visiting"
    for _ in range(4):
        settle(s)
    timeout(s)
    settle(s)
    settle(s)
    assert s.stage()["timeout"] == 20
    timeout(s)
    settle(s)
    assert s.state.values["unreturned"]
    assert s.state.node == "rooster"
    settle(s)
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
    s = seated(script)
    for elapsed in (60, 31):
        s.apply(dict(op="leave"))
        s.apply(dict(op="return", elapsed=elapsed))
        if elapsed == 60:
            assert s.stage()["grace"] == 30 and s.state.node == "welcome"
    assert s.state.node == "dead" and not s.state.kicks


def outside(s, seconds=None):
    """The kick has been played out. Come back in time, or stay out for good."""
    assert s.state.away
    s.apply(dict(op="return", elapsed=s.stage()["grace"] + 1 if seconds is None else seconds))


def offend(s):
    """How many more outbursts it takes to be thrown out."""
    for n in range(1, 9):
        report(s, "offence")
        name = s.state.active[1]
        s.apply(dict(op="finish", name=name))
        if name == "kick":
            return n


@pytest.mark.parametrize("cause", ["shots", "controls", "away_screen"])
def test_act_one_ignores_viewer_controls_and_screenshots(script, cause):
    s = seated(script)
    with pytest.raises(ValueError, match="event unavailable"):
        report(s, cause)
    choose(s, "exam")
    with pytest.raises(ValueError, match="event unavailable"):
        report(s, cause)
    assert not s.state.kicks and s.state.active == ("action", "exam")


def test_every_kick_shares_one_count(script):
    s = second_act(script)
    for _ in range(4):
        settle(s)
    node = s.state.node
    assert offend(s) == 3 and s.stage()["grace"] == 30
    outside(s, 30)
    assert s.state.node == node and "reconnected" not in s.state.counts
    report(s, "shots")
    s.apply(dict(op="finish", name="kick"))
    assert s.stage()["grace"] == 15
    outside(s, 15)
    assert offend(s) == 2 and s.stage()["grace"] == 8
    outside(s, 8)
    assert offend(s) == 1
    assert s.state.node == "dead" and not s.state.away
    assert s.state.kicks == {"offence": 3, "shots": 1} and s.state.out == "offence"
    assert replay(script, s.export()).state == s.state


def test_jokes_and_insults_climb_one_ladder(script):
    s = seated(script)

    def rung(kind):
        report(s, kind)
        while s.state.active and s.state.active[0] == "insert" and s.state.active[1] != "kick":
            s.apply(dict(op="finish", name=s.state.active[1]))
        return s.state.counts.get("offence", 0)

    assert s.stage()["act"] == "I"
    assert [rung("tease"), rung("mock_小林"), rung("tease"), rung("offence"), rung("brace")] == [0, 0, 1, 2, 3]
    assert rung("sneer") == 4 and s.state.active == ("insert", "kick")
    s.apply(dict(op="finish", name="kick"))
    outside(s, 5)
    assert s.state.counts["offence"] == 2 and rung("debunk") == 3

    # 骂人直接从第二级起；第三幕起哄不再有头一次
    assert (s := seated(script)) and rung("offence") == 2
    s = second_act(script)
    pardon(s)
    settle(s)
    assert s.stage()["act"] == "III"
    report(s, "tease")
    assert s.state.counts["offence"] == 1

    # 因为玩笑被踢过，换一种玩笑也没有头一次的好脸色
    s = seated(script)
    for _ in range(4):
        rung("debunk")
    s.apply(dict(op="finish", name="kick"))
    outside(s, 5)
    assert rung("tease") == 3


def test_an_idle_action_gives_way(script):
    """上报时带 cut：手上的动作当场放下，排着的先演完，回来接着那个动作。"""
    s = seated(script)
    choose(s, "exam")
    settle(s)
    here = s.state.active
    assert here[0] == "action"
    report(s, "offence", cut=True)
    assert s.state.active[0] == "insert"
    report(s, "offence", cut=True)
    report(s, "offence", cut=True)
    while s.state.active[1] != "kick":
        assert s.state.active[0] == "insert"
        s.apply(dict(op="finish", name=s.state.active[1]))
    s.apply(dict(op="finish", name="kick"))
    assert s.state.away and s.stage()["grace"] == 30
    outside(s, 5)
    assert s.state.active == here and s.state.counts["offence"] == 2


def test_kicked_out_too_long(script):
    for before in range(3):
        s = second_act(script)
        while True:
            report(s, "shots")
            s.apply(dict(op="finish", name="kick"))
            if sum(s.state.kicks.values()) > before:
                break
            outside(s, 0)
        outside(s)
        assert s.state.node == "dead" and s.state.out == "shots"


@pytest.mark.parametrize("cause", ["shots", "controls"])
def test_viewer_kick_breaks_into_the_performance(script, cause):
    s = second_act(script)
    active = s.state.active
    assert active[0] == "action"
    report(s, cause)
    assert s.state.active == ("insert", "kick") and s.state.out == cause
    assert not s.state.away and not s.state.kicks
    s.apply(dict(op="finish", name="kick"))
    assert s.state.kicks == {cause: 1}
    outside(s, 3)
    assert s.state.active == active
    report(s, cause)
    s.apply(dict(op="finish", name="kick"))
    outside(s)
    assert s.state.node == "dead" and not s.state.active


def test_controls_and_shots_keep_separate_causes(script):
    from scripts.momo.rules import speech_context

    s = second_act(script)
    for cause, seconds in (("controls", 30), ("shots", 15)):
        report(s, cause)
        s.apply(dict(op="finish", name="kick"))
        assert s.stage()["grace"] == seconds
        outside(s, 0)
        s = replay(script, s.export())
        memory = speech_context(s, "寞寞", "public")["这个新人"]
        assert "暂停直播" in memory
        assert ("截你的图" in memory) == (cause == "shots")
    assert s.state.kicks == {"controls": 1, "shots": 1}


def test_closing_the_page_does_not_dodge_a_kick(script):
    s = second_act(script)
    report(s, "shots")
    s.apply(dict(op="leave"))
    assert s.state.kicks == {"shots": 1} and s.stage()["grace"] == 30


@pytest.mark.parametrize("before", [0, 1, 2, 3])
def test_refusing_her_is_one_more_kick(script, before):
    s = play_proof(script, "alone", lambda s: s.state.node == "negotiate")
    while s.state.active:
        s.apply(dict(op="finish", name=s.state.active[1]))
    for _ in range(before):
        report(s, "shots")
        s.apply(dict(op="finish", name="kick"))
        outside(s, 0)
    choose(s, "stall")
    settle(s)
    choose(s, "deny")
    settle(s)
    settle(s)
    choose(s, "refuse")
    settle(s)
    if before == 3:
        assert s.state.node == "dead" and s.state.out == "refuse"
        return
    assert s.stage()["grace"] == [30, 15, 8][before]
    outside(s, 5)
    assert s.state.node == "spill"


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
        "小满",
        "芝士焗饭",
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

    roster = Path(__file__).parents[1] / "scripts/momo/quiet_viewers.json"
    quiet = json.loads(roster.read_text(encoding="utf8"))["names"]
    assert len(quiet) == len(set(quiet)) == 128
    assert set(quiet).isdisjoint(script.actors)
    for seed in (1, 21, 7821, 987654321):
        s = Session(script, seed)
        assert replay_catalog(s) == {}
        pin, room = world(seed)
        board = intimacy_board(seed)
        assert len(set(board)) == 8
        assert set(quiet).isdisjoint(board)
        assert (
            "".join(
                str(board.index(x) + 1) for x in ("在吗", "橘子汽水", "阿柚", "小林")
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
        if cmd.get("event", {}).get("type") == "remember_芝士焗饭":
            continue
        s.apply(cmd)
    assert s.state.values["trust芝士焗饭"] == 90
    assert s.state.summaries["IV"]["fields"]["芝士焗饭"] == "shaky"
    for name in (
        "clear",
        "deny",
        "deny",
        "memory",
        "refuse",
        "kick",
        "return",
        "spill",
        "drag",
        "signal",
    ):
        if name == "return":
            s.apply(dict(op="return", elapsed=0))
        elif s.state.active:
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


def test_away_screen_starts_in_second_act_and_next_tier_still_plays(script):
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

    rows = knowledge.excerpt("868", knowledge.seconds("1:53:44"))
    assert knowledge.own_line("27", rows, "小林别关页面", "") == [
        "1:53:40", "弹幕", "27", "小林别关页面"
    ]
    assert knowledge.own_line("小满", rows, "", "评论") == [
        "1:53:44", "评论", "小满", "小林后来真的没再来过"
    ]
    assert not knowledge.own_line("27", rows, "", "评论")
    for key in ("868:end", "868:chat"):
        for clock in ("1:53:24", "1:53:44", "1:53:50", "1:53:58"):
            assert knowledge.clip_matches(key, knowledge.seconds(clock)), (key, clock)
        for clock in ("0:00:25", "1:53:23", "1:53:59", "3:47:25", "3:47:40", "3:47:41"):
            assert not knowledge.clip_matches(key, knowledge.seconds(clock)), (key, clock)
    assert "0" not in knowledge.recordings()


def test_each_resident_has_their_own_reasons(script):
    from scripts.momo import rules

    s = play_proof(script, "all_firm", lambda s: len(s.state.qa) == 5)
    t = script.tables
    assert "moves" not in t
    night = rules.speech_context(s, "夜航", "dm:夜航")
    assert night["你心里过不去的"] == t["knot_夜航"]["stay"]
    report(s, "reason_27")
    assert rules.knot(s, "27") == t["knot_27"]["pen"]
    assert rules.speech_context(s, "夜航", "dm:夜航") == night
    report(s, "told_pen_夜航")
    assert rules.knot(s, "夜航") == t["knot_夜航"]["told"]
    assert not s.state.counts.get("old_pen_夜航")
    assert "你心里过不去的" not in rules.speech_context(s, "夜航", "public")
    for actor in rules.RESIDENTS:
        assert "你先说清楚" not in str(context(s, actor, "dm:" + actor)["examples"])
    assert len({t["knot_" + a]["door"] for a in rules.RESIDENTS}) == 4


@pytest.mark.parametrize("actor", ["夜航", "小满", "27", "芝士焗饭"])
@pytest.mark.parametrize("first", ["inside", "old_pen"])
def test_either_piece_of_evidence_can_come_first(script, actor, first):
    from scripts.momo import rules

    s = play_proof(script, "all_firm", lambda s: len(s.state.qa) == 5)
    t = script.tables["knot_" + actor]
    for key in (first, "old_pen" if first == "inside" else "inside"):
        report(s, key + "_" + actor, key=key, content=s.state.qa[key])
        if first == key:
            assert rules.knot(s, actor) == t["door" if key == "old_pen" else "pen"]
            assert "bind_" + actor not in s.stage()["choices"]
    can_bind = "bind_" + actor in s.stage()["choices"]
    assert rules.knot(s, actor) == t["ready" if can_bind else "still"]
    if can_bind:
        choose(s, "bind_" + actor)
        assert not rules.knot(s, actor)


def test_no_knocking_when_he_was_persuaded_to_stay(script):
    from scripts.momo import rules

    s = second_act(script)
    pardon(s)
    report(s, "convince_芝士焗饭")
    settle(s)
    settle(s)
    timeout(s)
    settle(s)
    settle(s)
    choose(s, "close_popup")
    settle(s)
    assert "拿到了，没事了" not in str(rules.tonight(s))
    assert "敲门" not in rules.speech_context(s, "提问箱", "qbox")["今晚的实话"]
    assert "没有人敲过" in rules.speech_context(s, "芝士焗饭", "dm:芝士焗饭")["今晚的事"]

    s = play_proof(script, "alone", lambda s: s.state.node == "negotiate")
    assert "拿到了，没事了" in str(rules.tonight(s))
    assert "敲门" in rules.speech_context(s, "提问箱", "qbox")["今晚的实话"]
    assert "你号上那句话" not in rules.speech_context(s, "芝士焗饭", "public")

    s = play_proof(script, "another_light", lambda s: s.state.node == "negotiate")
    assert not rules.knot(s, "27")
    assert not rules.knot(s, "芝士焗饭")
    assert "没事了，吃两口" in str(rules.tonight(s))


def test_replay_access_is_per_viewer(script):
    from scripts.momo.rules import replay_access

    s = Session(script, 1)
    for actor in ("寞寞","提问箱"):
        assert replay_access(s, actor) == dict.fromkeys(("412","655","868","0"),"隐藏")
    assert replay_access(s, "player") == replay_access(s, "27") == {}
    s = second_act(script)
    for key in ("ask_868", "ask_412", "ask_655", "ask_hidden"):
        report(s, key)
    public = {"412":"公开", "655":"公开", "868":"公开"}
    assert replay_access(s, "27") == public
    assert replay_access(s, "player") == {**public, "0":"仅自己可见"}
    assert replay_access(s, "寞寞") == {**public, "0":"隐藏"}


def test_box_registers_replay_requests_only_while_eligible(script):
    from scripts.momo.timing import box_replays
    from scripts.momo.knowledge import earlier_broadcasts
    from scripts.momo.rules import replay_access
    early = Session(script, 41)
    assert earlier_broadcasts(early) == {}
    assert set(box_replays(early)) == {"ask_412", "ask_655", "ask_868"}
    s = second_act(script)
    for key in ("ask_655", "ask_412", "ask_868"):
        assert "ask_hidden" not in box_replays(s)
        report(s, key)
        assert key not in box_replays(s)
        assert set(earlier_broadcasts(s)) == set(replay_access(s, "27"))
    assert {day: row["提到的另一场"] for day, row in earlier_broadcasts(s).items()} == {
        "868": "阿柚离开的那一天", "655": "橘子汽水离开的那一天", "412": "正式开播以前那次试播"
    }
    assert box_replays(s) == {"ask_hidden": "ask_hidden", "trial": "ask_hidden"}
    report(s, "ask_hidden")
    assert not box_replays(s)


@pytest.mark.parametrize("order", [None, "paid_action", "laugh"])
def test_xiaoman_keeps_her_own_pictures(script, order):
    from scripts.momo.rules import speech_context

    s = seated(script)
    choose(s, "exam")
    for _ in range(3):
        settle(s)
    assert s.state.node == "cheese_order"
    assert "小满在公屏打过的字" not in speech_context(s, "寞寞", "public")
    settle(s)
    first = ["主播名场面+1"]
    assert speech_context(s, "小满", "public")["小满在公屏打过的字"] == first
    if order:
        choose(s, order)
    else:
        timeout(s)
    assert speech_context(s, "寞寞", "public")["小满在公屏打过的字"] == first
    settle(s)
    expected = first + (["主播名场面+2"] if order else [])
    assert not s.state.kicks and not s.state.out
    assert not {"controls", "shots"}.intersection(e["type"] for e in s.stage()["events"])
    s = replay(script, s.export())
    for actor, channel in (("寞寞", "public"), ("提问箱", "qbox"), ("小满", "dm:小满"), ("27", "dm:27")):
        data = speech_context(s, actor, channel)
        assert "谁能截图" not in data
        assert data["小满在公屏打过的字"] == expected
        assert ("你和小满" in data) == (actor in ("寞寞", "提问箱"))
        assert ("你存的图" in data) == (actor == "小满")
        if actor == "27":
            assert "小满自己留着的截图" not in data
        else:
            pictures = data["小满自己留着的截图"]
            assert len(pictures) == len(expected) and pictures[0] == "芝士玩的逗猫棒"
            if order == "laugh":
                assert pictures[1] == "寞寞笑着解围"


def test_saved_first_act_switch_does_not_skip_the_first_second_act_reaction(script):
    from scripts.momo import migrate

    old = migrate._old_screen_script(migrate._pre_wand(script))
    s = seated(old)
    report(s, "away_screen")
    report(s, "away_screen")
    timeout(s)

    def saved():
        data = s.export()
        data["decisions"]["script"] = migrate.DESK_SLAM
        return data

    waiting = replay(script, migrate.upgrade(saved()))
    assert waiting.state.active == ("action", "visiting")
    assert not waiting.state.counts.get("away_screen")
    s.apply(dict(op="finish", name="look"))
    s.apply(None, dict(channel="public", text="我回来了"))
    for _ in range(4):
        settle(s)
    timeout(s)
    settle(s)
    settle(s)
    choose(s, "return_pen")
    settle(s)
    settle(s)
    while s.state.active:
        settle(s)
    report(s, "away_screen")
    assert s.state.active == ("insert", "empty_eye")
    active = replay(script, migrate.upgrade(saved()))
    assert active.state.active == ("insert", "closer")
    s.apply(dict(op="finish", name="empty_eye"))
    restored = replay(script, migrate.upgrade(saved()))
    assert restored.state.counts["away_screen"] == 1
    assert restored.state.node == s.state.node
    assert not restored.state.active
    assert restored.dialogue[-1]["line"]["text"] == "我回来了"
    damaged = saved()
    damaged["decisions"]["records"][2]["after"] = "invalid"
    with pytest.raises(ValueError):
        migrate.upgrade(damaged)


@pytest.mark.parametrize("at", ["knock", "refund_wait", "wand_check", "hiding", "tease", "ignore"])
@pytest.mark.parametrize("day0", [False, True])
def test_old_pen_at_the_frame(script, at, day0):
    s = second_act(script)
    if day0:
        for room in ("412", "655", "868", "hidden"):
            report(s, "ask_" + room)
    knock(s)
    if at != "knock":
        choose(s, "paid_action")
        assert s.stage()["timeout"] == 10
        if at != "refund_wait":
            timeout(s)
            assert "paid_action" not in s.stage()["choices"]
            choose(s, "use_wand")
            assert not s.state.values["saved"]
            if at != "wand_check":
                choose(s, "track_wand")
                settle(s)
    stole = at not in ("tease", "ignore")
    if stole:
        choose(s, "take_pen")
        assert s.state.node == "pen_stop"
        settle(s)
    assert s.state.values["saved"] and bool(s.state.values["penRescue"]) == stole
    timeout(s)
    settle(s)
    settle(s)
    assert s.state.node == "empty"
    assert ("pull_pen" in s.stage()["choices"]) == stole
    if not stole:
        choose(s, "intercept_pen")
        assert s.state.node == "empty" and "intercept_pen" not in s.stage()["choices"]
    if at == "ignore":
        timeout(s)
        assert s.state.node == "back" and not s.state.values["penTable"]
    else:
        choose(s, "pull_pen")
        assert s.state.node == "clear" and s.state.values["penTable"]
    assert bool(s.state.values["day0"]) == day0
    assert replay(script, s.export()).state == s.state


def test_old_viewer_question_is_limited_to_the_named_viewer(script):
    from scripts.momo.knowledge import plan
    s = second_act(script)
    who = '今天也要早睡'
    question = who + '最后说了什么'
    facts = plan(s, '提问箱', 'qbox', text=question)
    assert list(facts) == [who]
    assert '758' in facts[who] and '大理那张票买到了' in facts[who]
    assert '公开录像' in plan(s, '提问箱', 'qbox', text='为什么只少了几天回放')
    assert not plan(s, '提问箱', 'qbox', text='还有其他人吗')
    assert not plan(Session(script, 1), '寞寞', 'public', text=question)
