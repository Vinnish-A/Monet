"""Trusted service decisions for the study room. No player records or model calls."""

from random import Random
from time import time_ns

from monet import settlement

RESIDENTS = ("27", "小满", "芝士焗饭", "夜航")


def world(seed):
    """Draw the replay duration then shuffle ranks, in the same order as vod.js."""
    t = seed & 0xFFFFFFFF or 20261213

    def draw(size):
        nonlocal t
        t = (t + 0x6D2B79F5) & 0xFFFFFFFF
        r = ((t ^ (t >> 15)) * (1 | t)) & 0xFFFFFFFF
        r ^= (r + (r ^ (r >> 7)) * (61 | r)) & 0xFFFFFFFF
        return ((r ^ (r >> 14)) * size) >> 32

    door = (3 + draw(4)) * 100 + 3 + draw(12)
    ranks = list(range(1, 10))
    for i in range(8, 0, -1):
        j = draw(i + 1)
        ranks[i], ranks[j] = ranks[j], ranks[i]
    return "".join(map(str, ranks[:4])), f"{311 if door == 314 else door:04}"


def push_door(session, store, room, *, now_ns=None):
    """Called after the physical push. Store.started is shared across all slots."""
    now = time_ns() if now_ns is None else now_ns
    if room == 314:
        name = "safe"
    elif room != int(world(session.seed)[1]):
        name = "trap"
    elif (
        now - store.started
        < int(session.script.tables["temporary"]["omega_seconds"]) * 10**9
    ):
        name = "under_30"
    else:
        name = "true_door"
    session.apply(dict(op="choice", name=name))


def departures(session, addressed):
    """Order by descending score, then arrival batch and the nickname in pinyin."""
    allowed = {e["type"] for e in session.stage()["events"]}
    actors = [a for a in dict.fromkeys(addressed) if "exit_" + a in allowed]
    scores = session.state.values
    arrivals = session.script.tables["arrival"]
    pinyin = session.script.tables["pinyin"]
    return sorted(
        actors,
        key=lambda a: (
            -scores[session.script.actors[a].score],
            int(arrivals[a]),
            pinyin[a],
        ),
    )


def wait_seconds(session, actor, sees_dark):
    if not sees_dark:
        return 0
    delay = int(session.script.tables["temporary"]["visible_delay"])
    if actor in ("夜航", "芝士焗饭"):
        # Same score and arrival group must retain the nickname tie-break.
        batch = session.script.tables["arrival"][actor]
        score = session.state.values[session.script.actors[actor].score]
        delay += Random(f"{session.seed}/observe/{batch}/{score}").randint(10, 20)
    return delay


def exited(session):
    return [
        c["event"]["type"][5:]
        for row in session.records
        if (c := row["command"])["op"] == "report"
        and c["event"]["type"].startswith("exit_")
    ]


def visits(session):
    """Seconds since landing. A scream at each deadline, a shriek after the last."""
    deadline = 0
    for actor in exited(session):
        deadline += Random(f"{session.seed}/visit/{actor}").randint(60, 110)
        yield deadline, actor


def outcome(session):
    """Read from the replayable event log. Freeze visits when the pen crosses the edge."""
    w = session.state
    left = exited(session)
    result = settlement(session)
    for actor, reason in result["broken"].items():
        reason["message"] = session.script.tables["broken_messages"][actor]
    statuses = w.summaries.get("IV", {}).get("fields", {})
    dead = {
        a for a in RESIDENTS if statuses.get(a) == "dead" or w.counts.get("found_" + a)
    }
    if ("diary" in w.visited or w.node == "dead") and "landing" not in w.visited:
        dead.update(left)
    titles = []
    if len(left) == 4:
        titles.append("葫芦娃")
    if w.node == "C" and not dead:
        titles.append("仁者暗帝")
    return dict(**result, departed=left, dead=sorted(dead), titles=titles)


def advance_visits(session, elapsed):
    """Called by the apartment clock before a player command at the same instant."""
    found = []
    for at, actor in visits(session):
        if elapsed < at:
            break
        key = "found_" + actor
        if session.state.counts.get(key):
            continue
        if key not in {x["type"] for x in session.stage()["events"]}:
            break
        session.report(
            dict(
                type=key,
                message_id=key,
                origin=f"hall/{at}",
                source="session",
                confidence=1,
            )
        )
        found.append(actor)
    return found


def replay_message(session, day):
    """Only the trusted replay renderer receives this reply, never a character card."""
    code = str(day)
    if not session.state.counts.get("dm_" + code):
        raise ValueError("replay message not requested")
    return session.script.tables["reply"][code].format(
        prefix=world(session.seed)[0][:2]
    )


def language(session, channel):
    """Project only relevant intent categories, without IDs for scoring or UI events."""
    stage = session.stage()
    types = {e["type"] for e in stage["events"] if e["source"] in (channel, "player")}
    cases = {
        "现实危机": {"crisis"},
        "冒犯": {"offence", "taunt", "block_夜航"},
        "玩梗": {"meme"},
        "嘲弄失踪者": {k for k in types if k.startswith("mock_")},
        "阴阳怪气": {k for k in types if k.startswith("sarcasm_")},
        "提前说破": {"spoiler"},
        "逐位试探": {"probe_digit", "probe_again"},
        "追查缺页": {k for k in types if k.startswith("ask_")},
        "劝人离场": {"urge_leave", "open_door"},
        "公开揭短": {"leak27", "plan"} | {"name_" + a for a in RESIDENTS},
        "核对证据": {"expose40", "lie_芝士焗饭"}
        | {
            k
            for k in types
            if session.script.events[k].verify or k.startswith("false_")
        },
        "私聊施压或说服": {
            "appeal_27",
            "warm_27",
            "cold_27",
            "thousand_夜航",
            "callout_夜航",
            "threat_芝士焗饭",
            "remember_芝士焗饭",
            "panic",
            "together_小满",
            "next_小满",
            "next_夜航",
        },
        "逼问她": {"probe", "anger"},
    }
    keep = {k for k, tags in cases.items() if tags & types}
    if channel.startswith("dm:") and "bind_" + channel[3:] in stage["choices"]:
        keep.add("立约与暗号")
    if channel == "public" and any(
        c == "signal" or c.startswith("early_") for c in stage["choices"]
    ):
        keep.add("立约与暗号")
    return {k: v for k, v in session.script.tables["intent"].items() if k in keep}
