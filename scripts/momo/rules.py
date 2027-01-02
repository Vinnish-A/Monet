"""Trusted service decisions for the study room. No player records or model calls."""

from random import Random

from monet import settlement
from . import knowledge

RESIDENTS = ("27", "小满", "芝士焗饭", "夜航")
# What shakes each one's first reason for staying online, see knot().
STAY = {
    "27": ("xiaolin_27", "last_27", "last_vague_27", "habit_27", "habit_vague_27", "warm_27", "reason_27", "wake_reason", "wake_clip", "wake_reply"),
    "小满": ("exam412_小满", "exam412_vague_小满", "calendar_小满", "missing_小满", "gone_小满", "gone_vague_小满", "reason_小满"),
    "芝士焗饭": ("last_芝士焗饭", "last_vague_芝士焗饭", "lie_芝士焗饭", "remember_芝士焗饭", "reason_芝士焗饭"),
    "夜航": ("alone_夜航", "orange_夜航", "orange_vague_夜航", "name_夜航", "callout_夜航", "another_夜航", "reason_夜航"),
}


# 公屏上不拿这里当回事的话，各算什么事件；升到第几级由事件自己定
JESTS = dict(起哄="tease", 壮胆="brace", 拆台="debunk", 损她="sneer", 攻击="offence")
# 看笑话：笑的是谁，扣的是谁的分。原主播没有人替他难过
LAUGHED_AT = dict(小林="mock_小林", 橘子汽水="mock_橘子汽水", 阿柚="mock_阿柚",
                  游客="mock_visitor", 芝士焗饭="mock_cheese")


def rung(session):
    return session.state.counts.get("offence", 0)


def _draws(t):

    def draw(size):
        nonlocal t
        t = (t + 0x6D2B79F5) & 0xFFFFFFFF
        r = ((t ^ (t >> 15)) * (1 | t)) & 0xFFFFFFFF
        r ^= (r + (r ^ (r >> 7)) * (61 | r)) & 0xFFFFFFFF
        return ((r ^ (r >> 14)) * size) >> 32

    return draw


def world(seed):
    """Draw the replay duration then shuffle ranks, in the same order as vod.js."""
    draw = _draws(seed & 0xFFFFFFFF or 20261213)
    door = (4 + draw(3)) * 100 + 3 + draw(12)
    ranks = list(range(1, 9))
    for i in range(7, 0, -1):
        j = draw(i + 1)
        ranks[i], ranks[j] = ranks[j], ranks[i]
    return "".join(map(str, ranks[:4])), f"{door:04}"


def intimacy_board(seed):
    pin, _ = world(seed)
    fixed = dict(zip(map(int, pin), ("在吗", "橘子汽水", "阿柚", "小林")))
    draw = _draws((seed & 0xFFFFFFFF or 20261213) ^ 0x51F2A9)
    live = ["27", "夜航", "芝士焗饭", "小满"]
    for i in range(len(live) - 1, 0, -1):
        j = draw(i + 1)
        live[i], live[j] = live[j], live[i]
    others = iter(live)
    return [fixed.get(i) or next(others) for i in range(1, 9)]


REPLAY_DAYS = {"412": "v412", "655": "v655", "868": "v868", "0": "day0"}
REPLAY_IDS = {day: f"d{int(day) or 1:04d}" for day in REPLAY_DAYS}


def replay_access(session, viewer):
    """同一场回放，主播能管理、观众能检索、玩家能打开是三件事。"""
    values = session.state.values
    result = {}
    for day, key in REPLAY_DAYS.items():
        public = day != "0" and bool(values[key])
        if viewer in ("寞寞", "提问箱"):
            result[day] = "公开" if public else "隐藏"
        elif public:
            result[day] = "公开"
        elif viewer == "player" and values[key]:
            result[day] = "仅自己可见"
    return result


def replay_catalog(session):
    """玩家本人可以播放的场次和时长。不能用它推断其他人的权限。"""
    clips = {}
    for day in replay_access(session, "player"):
        if day == "0":
            code = world(session.seed)[1]
            clips[day] = code[:2] + ":" + code[2:]
        else:
            minutes, seconds = divmod(
                knowledge.recordings()[day]["durSec"], 60
            )
            clips[day] = f"{minutes // 60}:{minutes % 60:02}:{seconds:02}"
    return clips


def pen_named(session):
    """玩家用的是灰字替他起的名字，同桌翻旧账时她要提一句。"""
    if session.state.counts.get("pen_named"):
        return session.script.tables["named"]["pen"]


def memory(session):
    w = session.state
    lines = [
        "第一次见面，你就没把笔还我呢"
        if w.values["unreturned"]
        else "第一次见面，笔掉了，是你帮我捡回来的。"
    ]
    if named := pen_named(session):
        lines.append(named)
    return lines


def push_door(session, room):
    if room == 314:
        name = "safe"
    elif room != int(world(session.seed)[1]):
        name = "trap"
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
        # Same score waits equally long, so whoever arrived first still leaves first.
        score = session.state.values[session.script.actors[actor].score]
        delay += Random(f"{session.seed}/observe/{score}").randint(10, 20)
    return delay


def exited(session):
    return [
        c["event"]["type"][5:]
        for row in session.records
        if (c := row["command"])["op"] == "report"
        and c["event"]["type"].startswith("exit_")
    ]


def wavering(session):
    """Who is about to give in: 20 short of a pact or already past it (one proof can jump the line)."""
    w = session.state
    return [
        name
        for name, a in session.script.actors.items()
        if a.pact is not None
        and w.values[a.score] >= a.pact - 20
        and w.values["state" + name] == "open"
        and not w.counts.get("exit_" + name)
    ]


def visits(session):
    """Seconds since landing. A scream at each deadline, a shriek after the last."""
    deadline = 0
    for actor in exited(session):
        deadline += Random(f"{session.seed}/visit/{actor}").randint(60, 110)
        yield deadline, actor


def hesitation(session, addressed):
    status = session.state.summaries.get("IV", {}).get("fields", {})
    return "芝士焗饭" in addressed and status.get("芝士焗饭") == "shaky"


def outcome(session, addressed=()):
    """Monet determines the result. The speaker supplies any last words."""
    w = session.state
    left = exited(session)
    result = settlement(session)
    if hesitation(session, addressed):
        result["broken"]["芝士焗饭"] = dict(reason="hesitate")
    statuses = w.summaries.get("IV", {}).get("fields", {})
    dead = {
        a for a in RESIDENTS if statuses.get(a) == "dead" or w.counts.get("found_" + a)
    }
    if ("diary" in w.visited or w.node == "dead") and "landing" not in w.visited:
        dead.update(left)
    if w.node in ("dead", "C"):
        # A promise can still be open when the night ends before the last light goes out.
        for actor in RESIDENTS:
            if actor in w.bound and actor not in left and actor not in dead:
                result["broken"].setdefault(actor, dict(
                    reason="still_online" if actor in addressed else "not_called"
                ))
    titles = []
    if len(left) == 4:
        titles.append("葫芦娃")
    if w.node == "C" and not dead:
        titles.append("仁者暗帝")
    timeline = []
    if left and "landing" in w.visited:
        timeline.append("灭灯的人把她引出了楼。她按灭灯的先后去找他们，给你争取时间。")
        for at, actor in visits(session):
            if w.counts.get("found_" + actor):
                timeline.append(
                    f"进楼后 {at // 60} 分 {at % 60} 秒，她找到了{actor}。楼外那声惨叫是他发出的。"
                    if actor != "小满"
                    else f"进楼后 {at // 60} 分 {at % 60} 秒，她找到了小满。楼外那声惨叫是她发出的。"
                )
            elif w.node == "C":
                timeline.append(f"她还没找到{actor}，你就结束了这场直播。")
            else:
                timeline.append(f"你在楼里出事时，她还没找到{actor}。")
        if all(w.counts.get("found_" + a) for a in left):
            timeline.append("最后一声惨叫过后，她回楼里追你了。")
    elif left and dead.intersection(left):
        timeline.append("你没有进楼把她送走。替你退网的人也没能回来。")
    return dict(
        **result, departed=left, dead=sorted(dead), titles=titles, pursuit=timeline
    )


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


def qbox_reveal(session):
    """提问箱小游戏开场按玩家揭开了多少定级（1–4）；第 5 级和「同一级不重复」由网页按已用过的级数往上推。"""
    w = session.state
    v, c = w.values, w.counts
    if v.get("day0") or c.get("probe") or c.get("anger"):
        return 4  # 问过第 0 天，或者逼问过她的来历
    seen = sum(1 for k in ("v412", "v655", "v868") if v.get(k))
    # 小林的事：868 回放里椅后的人影、私聊过小林的号、拿提问箱的话跟 27 对过小林
    xiaolin = v.get("saw_shadow") or c.get("dm_868") or c.get("xiaolin_27")
    if seen >= 2 or xiaolin:
        return 3  # 两场以上隐藏回放，或者知道了小林的事
    return 2 if seen else 1


def replay_message(session, day):
    """Only the trusted replay renderer receives this reply, never a character card."""
    code = str(day)
    if not session.state.counts.get("dm_" + code):
        raise ValueError("replay message not requested")
    return session.script.tables["reply"][code].format(
        prefix=world(session.seed)[0][:2]
    )


def tonight(session):
    """What every viewer saw on the feed and the online list, whatever his own picture showed."""
    w, t = session.state, session.script.tables["tonight"]
    seen = [t["online"], t["xiaolin"], t["visitor"]]
    if "borrowed" in w.visited:
        seen.append(t["borrowed"])
    # A later death after an early signal does not change what happened in Act III.
    if not w.values["saved"]:
        seen.append(t["dead"])
    elif w.values["recalled"]:
        seen.append(t["recalled"])
    elif "woken" in w.visited:
        seen.append(t["saved"])
    return seen + [t["early"].format("、".join(lost))] if (lost := called_too_soon(session)) else seen


def called_too_soon(session):
    """Whoever left on a signal given before the player had gone in. The lamp came back on, he did not."""
    w = session.state
    return [a for a in RESIDENTS if w.counts.get("premature") and a in w.bound and w.values["state" + a] == "dead"]


def knot(session, actor):
    """A private concern, based only on what reached this person."""
    w, t = session.state, session.script.tables["knot_" + actor]
    c, a = w.counts, session.script.actors[actor]
    if (
        actor in w.bound
        or actor in w.broken
        or w.values["state" + actor] != "open"
        or c.get("false_" + actor, 0) >= 2
        or actor == "27" and (w.values["split"] or not (w.values["saved"] or w.values["awake"]))
    ):
        return ""
    if not c.get("old_pen_" + actor):
        if c.get("told_pen_" + actor):
            return t["told"]
        if c.get("inside_" + actor) or any(c.get(e) for e in STAY[actor]):
            return t["pen"]
        return t["stay"]
    if not c.get("inside_" + actor):
        return t["door"]
    return t["ready" if w.values[a.score] >= a.pact else "still"]


SHOT_WARNINGS = (("夜航", "谁在截屏，不要再截了"), ("27", "快删掉"))


# 其他主播只认得粉丝牌。台词供各房公屏演出，不能混进寞寞房间的聊天、证据或模型上下文。
MOLI_TRIGGERS = {"I": "speak", "II": "linger", "III": "enter"}
MOLI_LINES = {
    "asmr": (
        ("迟灯", "等等，那个寞莉"),
        ("棉线", "绒耳，先把麦关了"),
        ("绒耳", "两边都关了"),
        ("迟灯", "房管，快请出去"),
    ),
    "kitchen": (
        ("阿夏", "等等，那人戴的是寞莉"),
        ("半勺盐", "别念名字"),
        ("游动小厨", "不好意思啊，能先出去一下吗？"),
        ("阿夏", "房管，快点！"),
    ),
    "game": (
        ("阿北", "靠，寞莉！"),
        ("弯道超车", "房管！把戴寞莉的踢了！"),
        ("三档起步", "你看路啊"),
        ("弯道超车", "踢了没？"),
    ),
    "sing": (
        ("果仁", "那个牌子我见过"),
        ("西河", "月眠，先别唱了"),
        ("月眠", "我关麦了"),
        ("西河", "上回戴这牌子的人，我昨天还看见他那号亮着"),
    ),
    "study": (
        ("薄荷", "青禾，别理他"),
        ("青禾", "你那个牌子能摘吗？"),
        ("青禾", "摘了再发个句号试试"),
        ("星河", "青禾？你那边怎么黑了？"),
    ),
}


def moli(session):
    """普通房赶人只改变玩家正在看的直播，不触发主线踢出，也不重算认门宽限。"""
    w = session.state
    beat = session.script.beats[w.node]
    if "hello" not in w.visited or w.out or beat.ending or beat.act == "V":
        return None
    if beat.act == "IV":
        # 第四幕只有玩家看见她。原房的空椅、拍屏分别决定其他房间的接管、退场。
        # 切房、读档或抢笔跳进第五幕都不另记一条计时，也不让其他房间触发逐客。
        trigger = {"empty": "stare", "back": "restore"}.get(w.node, "normal")
        return dict(level=1, trigger=trigger, rooms={})
    trigger = MOLI_TRIGGERS[beat.act]
    rooms = {}
    for name, lines in MOLI_LINES.items():
        offline = name == "study"
        rooms[name] = dict(
            lines=[dict(by=by, text=text) for by, text in lines],
            offline=offline,
            removed="主播已下播" if offline else "你已被主播移出直播间",
        )
    rooms["study"]["retry"] = dict(by="青禾", text="还在。")
    return dict(level=1, trigger=trigger, rooms=rooms, return_line="我就知道他们不会留你的。")


NIGHT_WARNINGS = {
    "urge_leave": "你看见他在公屏催那个游客关网页，怕他再催，才私下找他。挑你担心的那件事说一句。",
    "visitor_alarm": "你看见他在公屏追问刚才那个游客的事，怕他再当众问下去，想私下拦他一句。你也不知道门外是谁。",
}


def chat_context(session, actor, channel):
    """公屏玩笑谁都看得到，图留在小满自己手里。只有寞寞知道自己为什么纵着她。"""
    w, tables = session.state, session.script.tables
    facts = tables["speech_facts"]
    data = {}
    if channel == "public" or channel.startswith("dm:"):
        data["聊天方式"] = "公屏和私聊都发不了截图。要对画面就用自己的话说，别让人发图，也别说收到了图。"
    if channel.startswith("dm:"):
        data["聊天方式"] += "私聊只有文字，彼此听不到对方房间的声音。自己的动静只能打字告诉对方，不能让对方帮忙听。"
    if actor == "夜航" and channel == "dm:夜航":
        for row in session.dialogue:
            cmd = session.records[row["at"]-1]["command"]
            line = row["line"]
            if (cmd.get("event", {}).get("type") in NIGHT_WARNINGS
                    and line["channel"] == "public" and not line.get("actor")):
                data["你来提醒他的缘由"] = line["text"]
                break
    if actor in ("寞寞", "提问箱"):
        data["你和小满"] = facts["momo_xiaoman"]
        if session.script.beats[w.node].act in session.script.events["shots"].scope:
            data["谁能截图"] = (
                "别人来问能不能拍你，你不肯，说是替小满拍也不行。"
                "你就当没看见小满的小动作，谁问你偏不偏心你都不认。光是问一声，别当人家已经拍了。"
            )
    elif actor == "小满":
        data["你存的图"] = facts["xiaoman_pictures"]
    elif actor not in RESIDENTS:
        return data
    # 结算完才进记忆。没点动作而伸懒腰的那条路上只有第一句。
    moments = tables["famous_moments"]
    done = [node for node in moments if node in w.visited and node != w.node]
    if done:
        data["小满在公屏打过的字"] = [moments[node] for node in done]
        if actor in ("小满", "寞寞", "提问箱"):
            pictures = {"cheese_order": "芝士玩的逗猫棒", "paid_action": "新人点的动作", "laugh": "寞寞笑着解围"}
            data["小满自己留着的截图"] = [pictures[node] for node in done]
    return data


def speech_context(session, actor, channel):
    w, tables = session.state, session.script.tables
    node = w.node
    facts = tables["speech_facts"]
    data = chat_context(session, actor, channel)
    if actor in ("寞寞", "提问箱"):
        data["你管理的回放"] = replay_access(session, actor)
        data["回放列表"] = "这些是你亲手收过的回放。只谈对方问的那场，别把藏着的几天报给他。"
    elif actor in RESIDENTS and (days := replay_access(session, actor)):
        data["回放列表"] = "、".join(f"第{day}天" for day in days) + "又能看了，所有人都看得见。说到哪场才谈哪场。"
    if role := tables["speech_roles"].get(actor):
        data["身份"] = role
    if node != "visitor_return" and "visitor_return" in w.visited and (actor == "寞寞" or actor in RESIDENTS):
        data["那个游客"] = facts["visitor"]
        if actor in RESIDENTS:
            data["那个游客"] += "你不知道他现在是死是活。寞寞在箱里说的话只能转述，不能凭她的话断定他平安或出事。"
    if actor == "提问箱" and node in ("back", "negotiate"):
        data["今晚人人看见的"] = tonight(session)
        data["今晚的实话"] = tables["tonight"]["box"]
        if "borrowed" in w.visited:
            data["今晚的实话"] += tables["tonight"]["box_borrowed"]
        if not w.values["saved"]:
            data["今晚的实话"] += tables["tonight"]["box_dead"]
    if session.script.beats[node].act == "III" and node != "pardon" and "pardon" in w.visited:
        data["今晚人人看见的"] = tables["tonight"]["xiaolin"]
    if actor == "寞寞" and channel == "public" and node in ("back", "negotiate"):
        data["旧笔的事"] = tables["tonight"]["feed"]
    if actor == "寞寞" and session.script.beats[node].act == "V":
        data["旧笔的事"] = tables["tonight"]["alone"]
    if actor == "寞寞":
        if scene := tables["speech_scene"].get(node) or tables["moments"].get(node):
            data["眼前"] = scene
        if channel == "tablemate":
            data["掉笔那会儿"] = facts["unreturned" if w.values["unreturned"] else "returned"]
            data["桌上"] = facts["cups"]
        if node in ("drop_pen", "pen_wait") and "laugh" in w.visited:
            data["刚才"] = facts["laugh"]
        if w.kicks and not w.out:
            data["这个新人"] = facts["kicked_by_you"] + "".join(facts["kicked_" + why] for why in w.kicks)
    elif actor in RESIDENTS:
        data["视角"] = facts["viewer"]
        if node != "visitor_return" and "visitor_return" in w.visited and (actor != "芝士焗饭" or session.script.beats[node].act == "II"):
            data["本人见闻"] = "今晚没人敲过你家的门。游客说起敲门声，你也只看见了他发的字。"
        if w.kicks and not w.out:
            data["新人"] = facts["kicked"]
        if actor == "夜航":
            data["本人见闻"] = data.get("本人见闻", "") + "你上了二十多年夜班，在这里挂了快三年。橘子汽水、阿柚、小林不再说话的那几天，你都在场，没敢细看。你不知道她会去找谁。"
        if channel == "dm:" + actor and actor not in w.bound:
            data["约束"] = facts["unbound"]
        if node in ("empty", "back", "negotiate") and actor in tables["views"]:
            data["椅子空着那几分钟你的画面"] = tables["views"][actor]
            data["掉笔那会儿"] = facts["no_pen"]
        if node in ("back", "negotiate"):
            data["今晚人人看见的"] = tonight(session)
            if said := [
                f"第{day}天：{tables['own_comments'][key]}"
                for day, flag in (("412", "v412"), ("655", "v655"), ("868", "v868"))
                if w.values[flag] and (key := f"{actor}:{day}") in tables["own_comments"]
            ]:
                data["你在回放底下留过的评论"] = said
        if node == "negotiate" and channel == "dm:" + actor:
            if concern := knot(session, actor):
                data["你心里过不去的"] = concern
        if actor == "27" and channel == "dm:27" and session.script.beats[node].act in ("II", "III", "IV"):
            data["小林走的那晚"] = facts["night27"]
        if actor == "27" and channel == "dm:27" and "screenshot" in w.visited:
            data["你跟他对过的画面"] = facts["cup"] + (
                "你们对过了，那一刻画面对不上。你看见的是她端着杯子。玩家那边的细节按他的原话记。"
                if w.values["truth"] else "玩家那边是什么样，只听他自己说。"
            )
        if actor == "芝士焗饭" and channel == "dm:芝士焗饭" and "borrowed" in w.visited:
            data["你号上那句话"] = facts["borrowed"]
        if actor == "27" and node == "compare" and channel == "dm:27" and not any(
            row["line"]["channel"] == channel and not row["line"].get("actor")
            for row in session.dialogue
        ):
            data["眼前"] = tables["moments"]["screenshot"]
        if actor == "芝士焗饭" and node in ("delivery", "downstairs"):
            data["眼前"] = tables["moments"][node]
        if actor == "芝士焗饭" and channel == "dm:芝士焗饭":
            told = ("knock" if node in ("returned", "knock", "refund_wait", "wand_check", "taken") else
                    "woken" if node in ("woken", "hiding") else
                    next((k for k in ("kept", "recalled", "penRescue", "saved") if w.values[k]), ""))
            if told:
                data["今晚的事"] = facts[told]
    return data
