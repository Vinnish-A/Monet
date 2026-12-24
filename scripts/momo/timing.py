"""When earlier observations and requests may take effect in this story."""

from .rules import replay_catalog


# These are statements, never requests to spend points, sign, leave or open a door.
APPEALS = {
    "27": ("appeal_27", "warm_27", "cold_27"),
    "小满": ("together_小满",),
    "芝士焗饭": ("remember_芝士焗饭", "lie_芝士焗饭"),
    "夜航": ("next_夜航", "thousand_夜航"),
}
QUESTIONS = ("old_pen", "inside", "alone", "xiaolin", "calendar", "missing")
REPLAYS = ("ask_412", "ask_655", "ask_868")
RECEIVED = {
    "honest": "记下他描述的画面，稍后核对。",
    "report_shadow": "记下他指出的位置，准备去看。",
    "pact": "已记下提议，尚未同意。明确告诉他现在还不能答应，不承诺退网，不复述暗号，不重问他答过的。",
    "vod": "准备去看他指出的回放。",
    "appeal": "还在考虑他的理由。",
    "question": "已收到问题，稍后回答。",
    "forward": "等提问箱的回答出来再看。",
    "cancel": "确认撤回提议。",
}
FOLLOWUP = {
    "honest": "承认刚对过画面，确实与他早先说的不一样。",
    "report_shadow": "记下他看到的人影。那是他那边的画面，不说自己也看到了。",
    "pact": "明确接受他早先提出的约定，收到约定信号后退网。",
    "vod": "承认看过他早先指出的回放。",
    "forward": "已读他先前转来的回答，结合内容说感受。",
    "appeal": "承认他先前的理由让你有些相信了。",
    "question": "明确回答他先前的问题。",
}


def closed(session, actor):
    w = session.state
    return (
        session.script.beats[w.node].act == "V"
        or w.node.startswith("lock")
        or w.values.get("state" + actor) in ("dead", "closed")
        or (actor == "27" and w.values["split"])
        or actor in w.broken
    )


def observation(session, kind):
    """Use the actual comparison if it is still ahead. Never replay a scene."""
    w = session.state
    if closed(session, "27"):
        return None
    if kind == "honest":
        if w.values["truth"]:
            return None
        if "screenshot" not in w.visited:
            return "wait"
        if w.node == "screenshot":
            return "choice"
        return "late_honest_credit" if session.stage()["act"] == "IV" else "late_honest"
    if not w.values["v868"] or w.values["saw_shadow"]:
        return None
    if w.node == "shadow_reply":
        return "choice"
    if "shadow_reply" in w.visited:
        return "late_shadow"
    if w.node in (
        "shadow",
        "archive",
        "visitor",
        "visitor_return",
        "desync",
        "compare",
        "screenshot",
        "believed",
        "doubt",
    ):
        return "wait"
    return None


def available_clips(session, actor):
    days = replay_catalog(session)
    return [
        k
        for k, e in session.script.events.items()
        if e.source == "dm:" + actor
        and e.verify == "vod"
        and e.record
        and e.record.split(":")[0] in days
        and k != "wake_clip"
    ]


def verified(session, actor, table, key):
    """Check the original recipient and current guards, including incomplete proofs."""
    for item in session.stage()["events"]:
        name = item["type"]
        e = session.script.events[name]
        if e.source == "dm:" + actor and e.verify == table and e.record == key:
            return name
    return None


# 起好名字以后、发出「在吗」之前。进房时钟还没走；停表由页面管，它数够了才报超时
GREETING = ("arrival", "poke", "nudge", "flood", "tips", "stare")
GRACE = 120
STALL = 180


def stall_deadline(previous, now, *, grace, progressed, playing):
    """Only inactivity stops counting during a game. Story deadlines still run."""
    if playing:
        return None
    if previous is None:
        return now + (GRACE if grace else 0) + STALL
    return max(previous, now + STALL) if progressed else previous


def advanced(command):
    """One step the player took toward the plot: a question, a game, a replay, private
    evidence or persuasion, public probing, a pact. Clocks, reconnects, exits and the
    player's own outbursts are not steps."""
    if command["op"] == "choice":
        return command["name"].startswith("bind_")
    if command["op"] != "report":
        return False
    source, kind = command["event"]["source"], command["event"]["type"]
    if source == "session":
        return kind in ("replay_open", "replay_control", "game_start", "game_end")
    if source == "game":
        return kind != "box_cooldown"
    return source in ("qbox", "replay", "public") or source.startswith("dm:")


# Writing to a resident, the question box or an old account counts even when nobody answers.
PURSUIT = ("dm:", "qbox", "replay:")


def progress(session):
    """Only what the player did or uncovered, never her performance or idle public chatter."""
    w = session.state
    scores = tuple(w.values[a.score] for a in session.script.actors.values() if a.score)
    receipts = tuple(w.counts.get(k, 0) for k in (
        "replay_open", "replay_control", "game_start", "game_end", "dark_done", "dark_lost", "box_spent", "box_cooldown"
    ))
    evidence = frozenset(k for k in w.counts if session.script.events[k].verify)
    clips = tuple(w.values[k] for k in ("v868", "v655", "v412", "day0"))
    steps = sum(advanced(r["command"]) for r in session.records)
    pursuit = sum(
        1
        for d in session.dialogue
        if "actor" not in d["line"] and d["line"]["channel"].startswith(PURSUIT)
    )
    return (scores, receipts, evidence, clips, frozenset(w.qa), frozenset(w.known),
            frozenset(w.bound), steps, pursuit)


def deadline(session, stall_at=None):
    """Absolute seconds since room entry, independent of score and performance receipts."""
    w = session.state
    if w.node in ("archive", "shadow_reply"):
        return session.script.beats["archive"].timeout.seconds
    if w.node != "negotiate":
        return None
    end = session.script.beats[w.node].timeout.seconds
    if stall_at is not None:
        end = min(end, stall_at)
    if (
        not w.values["saved"]
        and not w.values["awake"]
        and w.values["state27"] == "open"
    ):
        walkout = int(session.script.tables["temporary"]["walkout_at"])
        return min(walkout, end)
    return end


def tick(session, elapsed, stall_at=None):
    w = session.state
    if w.away:
        return
    if w.node in ("archive", "shadow_reply"):
        if elapsed >= deadline(session):
            if w.node == "shadow_reply":
                session.apply(
                    dict(
                        op="timeout",
                        elapsed=session.script.beats["shadow_reply"].timeout.seconds,
                    )
                )
            session.apply(dict(op="timeout", elapsed=int(elapsed)))
        return
    if w.node != "negotiate":
        return
    if elapsed >= int(session.script.tables["temporary"]["walkout_at"]) and any(
        e["type"] == "walkout" for e in session.stage()["events"]
    ):
        session.report(
            dict(
                type="walkout",
                source="clock",
                message_id="walkout",
                origin="clock",
                confidence=1,
            )
        )
    end = session.script.beats["negotiate"].timeout.seconds
    stalled = stall_at is not None and elapsed >= stall_at
    if stalled or elapsed >= end:
        # Do not carry a late insertion into the tablemate performance.
        while session.state.active and session.state.active[0] == "insert":
            session.apply(dict(op="finish", name=session.state.active[1]))
        if stalled and stall_at < end:
            session.apply(dict(op="choice", name="stall"))
        else:
            session.apply(dict(op="timeout", elapsed=int(elapsed)))


def private_open(session, actor):
    w = session.state
    return not closed(session, actor) and not (
        actor == "27"
        and not w.values["saved"]
        and not w.values["awake"]
        and session.script.beats[w.node].act == "IV"
    )
