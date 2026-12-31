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
TRIAL_EVENTS = ("ask_hidden", "ask_hidden_late")


def box_replays(session):
    """提问箱能认领的回放请求。问漏了哪场、找试播都指向本幕的试播事件，第一幕只记普通场次。"""
    stage = session.stage()
    if stage["away"] or session.state.values["box"] == "locked":
        return {}
    if stage["act"] == "I":
        return {key: key for key in REPLAYS}
    available = {event["type"] for event in stage["events"] if event["source"] == "qbox"}
    requests = {key: key for key in REPLAYS if key in available}
    for key in TRIAL_EVENTS:
        if key in available:
            requests["ask_hidden"] = requests["trial"] = key
    return requests


RECEIVED = {
    "honest": "他说的是他屏幕上的情形。你还没有和自己看到的画面对过。",
    "report_shadow": "他刚说了看到人影的位置。你自己还没看见。",
    "pact": "他想让你到时候断网。你有自己的顾虑，没有答应，也没跟他约好暗号。",
    "vod": "他说到回放中的一段，你还没有看过他指出的地方。",
    "appeal": "他把自己的理由告诉了你。你听进去了多少，取决于你见过什么、相信什么。你们并没有因此约好退网。",
    "question": "他问的这件事，你眼下还答不上来。",
    "forward": "这条匿名提问还没有回复，你和他都没看到寞寞的答案。",
    "cancel": "他收回了刚才的提议。",
}
# 他肯了以后，玩家安静多久，他就自己把暗号说定。
OFFER = 25
# 暗号喊早了，灭掉的号过这么久又亮起来，看见的人才来找玩家。
LAMP_BACK = 65
FOLLOWUP = {
    "honest": "你刚拿自己的画面跟他早先的描述对过，两边确实不一样。",
    "report_shadow": "你记得他说过那个人影。这是他的亲眼所见，你自己没看见。",
    "pact": "你刚答应了他。等他在公屏发出约好的暗号，你就断网。他得听得出你答应的是什么。",
    "vod": "他之前提的那段回放，你刚看过。你能确认的是画面和原话。",
    "forward": "他先前转来的那条问答，你已经读到了。转来的回答是寞寞说的话。",
    "appeal": "他先前那番话让你有点动摇。你可以相信其中一件事，仍旧对别的事有疑虑。",
    "question": "先前他问过的事现在有了着落。他还在等你的回答。",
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


# 番茄钟：从「在吗」起，这一轮专注还剩 5 分钟；之后休息 5 分钟、专注 25 分钟，一直轮下去。
# 剧情会提前敲铃（芝士灭灯、她说不想学了、第四幕落幕），那一刻起从休息 5:00 重新走。
FIRST_FOCUS = 300
BREAK = 300
ROUND = 1800
BELLS = ("early_bell", "lazy", "clear")
# 她在门外，桌前的身体不会回应点播
ABSENT = ("early_bell", "borrowed", "returned", "knock", "refund_wait", "wand_check", "woken", "hiding", "taken", "gone")
# 他的绿点灭着，私聊发不出去
OFFLINE = ("early_bell", "borrowed", "taken", "gone")
NOT_BEFORE = {"heart_plea": FIRST_FOCUS, "rooster": FIRST_FOCUS, "visitor": FIRST_FOCUS + BREAK}


def idling(node, elapsed):
    """她只是在写题、歇着等铃、做他点的动作，别人在闲聊。来了要紧的事，手上这个当场放下，回头再接着。"""
    return node in ("delivery", "paid_action", "downstairs") or elapsed < NOT_BEFORE.get(node, 0)


# 芝士问要不要开门以后：没人理他多久会把「主播坐着呢」说出来，多久会自己去开门，最晚拖到休息剩多少
EXCUSE = 20
SILENT = 45
LAST_MINUTE = 60
STILL = 75


def pomodoro(elapsed, bell=None):
    if bell is None:
        if elapsed < FIRST_FOCUS:
            return dict(mode="focus", left=FIRST_FOCUS - elapsed)
        bell = FIRST_FOCUS
    at = max(0, elapsed - bell) % ROUND
    if at < BREAK:
        return dict(mode="break", left=BREAK - at)
    return dict(mode="focus", left=ROUND - at)


def deadline(session, stall_at=None, *, bell=0, quiet=0):
    """Absolute seconds since room entry, independent of score and performance receipts."""
    w = session.state
    if w.node in ("rest", "hiding", "gone"):
        return bell + BREAK
    if w.node == "knock":
        return min(quiet + SILENT, bell + BREAK - LAST_MINUTE)
    if w.node in ("archive", "shadow_reply"):
        return session.script.beats["archive"].timeout.seconds
    if w.node != "negotiate":
        return None
    end = bell + ROUND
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


def tick(session, elapsed, stall_at=None, *, bell=0, quiet=0):
    w = session.state
    if w.away or w.active == ("insert", "kick"):
        return
    if w.node in ("rest", "knock", "hiding", "gone"):
        if elapsed >= deadline(session, bell=bell, quiet=quiet):
            session.apply(dict(op="timeout", elapsed=session.script.beats[w.node].timeout.seconds))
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
    end = bell + ROUND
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
