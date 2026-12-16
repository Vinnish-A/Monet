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
    "honest": "你那边的画面我知道了。我再看看我这边。",
    "report_shadow": "你说的那个位置，我也去看看。",
    "pact": "你说的那句话我记得。等我弄清楚了再答复你。",
    "vod": "你说的那段我先去看看。",
    "appeal": "你刚才说的我得想想。",
    "question": "这条我看到了，等会儿再回你。",
    "forward": "我去看看她怎么回你。",
    "cancel": "好，那先不约了。",
}
FOLLOWUP = {
    "honest": "我刚才又对了一遍，跟你之前说的确实对不上。",
    "report_shadow": "你刚才说椅子后面那个人影，我也看见了。",
    "pact": "就按你之前说的办。等你在公屏发那句话，我就退。",
    "vod": "你之前让我看的那段回放，我看过了。",
    "forward": "你之前转来的那条，她回了。我刚看完。",
    "appeal": "你之前说的那件事，我现在有点信了。",
    "question": "你之前问的那条，我翻出来了。",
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


def deadline(session):
    """Absolute seconds since room entry, independent of score and performance receipts."""
    w = session.state
    if w.node in ("archive", "shadow_reply"):
        return session.script.beats["archive"].timeout.seconds
    if w.node != "negotiate":
        return None
    t = session.script.beats[w.node].timeout.seconds
    if (
        not w.values["saved"]
        and not w.values["awake"]
        and w.values["state27"] == "open"
    ):
        return int(session.script.tables["temporary"]["walkout_at"])
    return t


def tick(session, elapsed):
    w = session.state
    if w.away or (w.active and w.active[0] == "crisis"):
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
    if elapsed >= session.script.beats["negotiate"].timeout.seconds:
        # Do not carry a late insertion into the tablemate performance.
        while session.state.active and session.state.active[0] == "insert":
            session.apply(dict(op="finish", name=session.state.active[1]))
        session.apply(dict(op="timeout", elapsed=int(elapsed)))


def private_open(session, actor):
    w = session.state
    return not closed(session, actor) and not (
        actor == "27"
        and not w.values["saved"]
        and not w.values["awake"]
        and session.script.beats[w.node].act == "IV"
    )
