"""Read-only speech plans. Only the shared recordings are cached, never a player's state."""

import json
from functools import cache
from pathlib import Path


@cache
def broadcast_data():
    return json.loads((Path(__file__).parents[2] / "assets/vods.json").read_text())


@cache
def recordings():
    data = broadcast_data()
    # Day zero has a per-run duration. Its public evidence comes from the script,
    # never from the static placeholder or the duration (which encodes a door).
    return {str(v["day"]): v for v in data["vods"] if v["day"] in (412, 655, 868)}


def earlier_broadcasts(session):
    """只读本局已经公开的原片。提问里说的天数有时是出处，并非要找的场次。"""
    from .rules import replay_access

    mentions = {"868": "阿柚离开的那一天", "655": "橘子汽水离开的那一天", "412": "正式开播以前那次试播"}
    return {
        day: {"弹幕": line["text"], "提到的另一场": mentions[day]}
        for day, access in replay_access(session, "提问箱").items()
        if access == "公开"
        for moment in recordings()[day]["moments"]
        for line in moment["lines"]
        if line.get("earlier")
    }


def seconds(clock):
    value = 0
    for part in clock.split(":"):
        value = value * 60 + int(part)
    return value


def excerpt(day, at):
    """Comments are annotations on the recording, not chat sent during the stream."""
    vod = recordings()[day]
    rows = [(x["t"], "弹幕", x) for x in (*vod["replay"], *vod.get("later", []))]
    for moment in vod["moments"]:
        rows.extend((moment["at"] + x["dt"], "弹幕", x) for x in moment["lines"])
    rows.extend((seconds(x["at"]), "评论", x) for x in vod["comments"])
    lines = []
    for t, source, row in sorted(rows, key=lambda r: abs(r[0] - at)):
        if abs(t - at) > 15 or row.get("deleted") or not row.get("user"):
            continue
        lines.append(
            [
                f"{t // 3600}:{t // 60 % 60:02}:{t % 60:02}",
                source,
                row["user"],
                row["text"],
            ]
        )
    return sorted(lines[:10])


def clip_matches(key, at):
    """Match the 35-second farewell scene, not the separate scare at the end of the replay."""
    if at is None or key not in ("868:end", "868:chat"):
        return True
    vod = recordings()["868"]
    scene = next(m for m in vod["moments"] if m["id"] == "xiaolin")
    return scene["at"] - 14 <= at < scene["at"] + 21


def own_line(actor, lines, text, kind):
    # Only quote an identifiable utterance. Never guess between several messages.
    own = [x for x in lines if x[2] == actor and x[3] != "。"]
    exact = [x for x in own if x[3] in text]
    candidates = exact or [x for x in own if x[1] == kind]
    if len(candidates) == 1:
        return candidates[0]


def checked(session, channel):
    """Rebuild this recipient's evidence from accepted events on the active branch."""
    facts = {}
    # 公屏上亲口承认和提问箱的回答都算证据。按核实当时的原件署名，
    # 不能拿后来改过的说法，或示例台词的字面，倒推这句话是在哪儿说的。
    originals = {}
    entries = {row["at"]: row["line"] for row in session.dialogue}
    for at, row in enumerate(session.records, 1):
        cmd = row["command"]
        if cmd["op"] == "display" and at in entries:
            line = entries[at]
            if line.get("actor") in ("寞寞", "提问箱"):
                originals[line["text"]] = "提问箱" if line["channel"] == "qbox" else "公屏"
        event = cmd.get("event")
        if event and event["source"] == channel and event.get("key"):
            key, text = event["key"], event["content"]
            if session.script.events[event["type"]].verify == "qa":
                facts[key] = dict(发言人="寞寞", 出处=originals[text], 原话=text)
            else:
                facts[key] = text
    return facts


def recollections(session, actor, channel, text):
    """Offer only the speaker’s own memories in ordinary conversation."""
    if session.state.away or session.state.active or not text.strip():
        return {}
    stage = session.stage()
    if stage["act"] not in ("I", "II") and stage["node"] != "negotiate":
        return {}
    if (actor, channel) in (("寞寞", "public"), ("提问箱", "qbox")):
        tables = session.script.tables
        notes = tables["往事_寞寞"]
        if stage["act"] == "I":
            return notes
        if stage["act"] == "II":
            return notes | tables["往事_放学后"]
        return notes | tables["往事_笔仙_" + channel]
    if channel != "dm:" + actor:
        return {}
    notes = session.script.tables.get("往事_" + actor, {})
    # Only name past companions if the player has brought them up.
    names = {"小满": ("橘子汽水", "阿柚"), "27": ("小林",)}
    if "familiar" in notes and not (
        stage["node"] == "negotiate" and any(n in text for n in names[actor])
    ):
        return {k: v for k, v in notes.items() if k != "familiar"}
    return notes


def replay_reply(session, actor, day):
    """回放这条线索的答复只取当下列表，不能把找不到说成永远看不了。"""
    from .rules import replay_access

    visible = day in replay_access(session, actor)
    if actor == "提问箱" and day == "0" and day in replay_access(session, "player"):
        return "还有一场试播，给你一个人看。"
    if actor == "27" and day == "868":
        if visible:
            return "我这边也有了，刚才还缺那天"
        return "我这边也没有。提问箱里有人问过，她说是藏了"
    return ""


def plan(
    session,
    actor,
    channel,
    *,
    day="",
    at=None,
    key="",
    public=False,
    access=False,
    attendance=False,
    pen=False,
    pact=False,
    deleted=False,
    text="",
    kind="",
):
    """Return only facts this speaker can use now. A lookup never awards evidence."""
    from .rules import replay_access

    w = session.state
    result = {}
    if (actor, channel) in (("提问箱", "qbox"), ("寞寞", "public")) and session.stage()["act"] in ("II", "III", "IV"):
        if channel == "qbox" and (access or "回放" in text or "录像" in text):
            result["公开录像"] = (
                "只藏过会露馅的录像，很多人最后说话的那场还在。"
                "若被问为什么只缺几天，可以说自己那天趴着歇了一会儿。"
                "别点破去了哪里，也别说每次休息都有人出事。"
            )
        for name, history in broadcast_data()["archive"]["viewers"].items():
            if name in text:
                last_day, line = history["visits"][-1]
                result[name] = (
                    f"第{last_day}天的公开回放里，{name}最后说的是「{line}」。"
                    "此后号还亮着。问哪天、说了什么就照实答，别替人说出下落。"
                )
    if pen and actor in ("提问箱", "寞寞") and "empty" in w.visited:
        result["旧笔"] = (
            "只可承认笔不是自己的。隐去原主身份，不可确认或排除玩家猜的人选。"
        )
    if channel == "tablemate":
        result["还笔"] = (
            "掉笔那会儿玩家没还笔。" if w.values["unreturned"] else "掉笔那会儿玩家已经还过笔，是还到你手里。他要是说把笔还给原来的主人，那是另一回事，不能说早就还过了。"
        )
    if channel != "dm:" + actor:
        return result
    if pact or actor in w.bound:
        result["分工"] = (
            "玩家留在直播间发信号。你是收到信号后考虑退网的人，担心的是你自己退网的后果。"
        )
    if pact or key or actor in w.bound:
        result["约定"] = (
            "已经约好见信号退网" if actor in w.bound else "尚未约好退网，不得承诺"
        )
    known = checked(session, channel)
    if known:
        result["你已核实"] = known
    if public:
        # The browser's rolling feed is not authoritative. Use the server's own lines.
        said = []
        for row in reversed(session.dialogue):
            line = row["line"]
            if line["channel"] == "public" and line.get("actor") == "寞寞":
                said.append(line["text"])
                if len(said) == 6:
                    break
        result["主播公屏原话"] = said[::-1]
    if deleted:
        result["私信"] = (
            "别人已消失的私信你无法核实。不能用它作证，也不能确认里面提到的地点。"
        )
    if not day or session.stage()["act"] not in ("II", "III", "IV"):
        return result
    if actor == "小满" and day != "0":
        result["经历"] = (
            f"第{day}天你早就在这里了。橘子汽水和阿柚先后失联，此后你没再和她们一起自习。"
        )
    available = day in replay_access(session, actor)
    if access:
        result["场次"] = day
        if available:
            result["已经公开"] = f"第{day}天的回放现在谁都能看。"
        result["找回放"] = (
            "这场已经回到列表里，你自己也看得见。"
            if available else
            "你这边也翻不到。你不知道怎样才能重新看到，不敢断定永远找不回来。"
            + ("你记得提问箱里有人问过藏起来的回放，她回过有。你自己一直没敢问。"
               if actor == "27" and day == "868" and "anonymous" not in w.visited else "")
        ) + "说你自己看到的，不指挥他去做什么。"
    if attendance and "经历" in result and not pact and not key:
        # Membership and access to the recording are separate questions.
        answer = "那时候我早就在这儿自习了。"
        if available:
            answer += "这场回放我现在也能看。"
        else:
            answer += "可我这边还没这场回放。"
        result["确定答复"] = answer
    if day == "0" and key in ("0:pen", "0:ritual") and day in replay_access(session, "player"):
        result["试播"] = session.script.tables["vod"][key]
        result["回放"] = "对方拿来的是试播片段。你能看他拿来的这一段，自己翻列表找不到这场。"
        return result
    if not available:
        result["回放"] = "这场回放你在列表里翻不到，不能说自己查过。"
        return result
    result["回放"] = (
        ("第868天那场回放在列表里没了五个多月，今晚又翻得到了。" if day == "868" else f"第{day}天那场回放在列表里翻得到。")
        + "当时不在场也能去看。只按给出的记录说话，分清当时的弹幕和后来的评论。"
    )
    if day == "868" and w.values["v868"]:
        result["回放"] += "小林告别那段在回放中间，不能把那时的闪光和留言说成片尾的。别主动报时间或提示暂停。"
        if not clip_matches("868:end", at):
            result["回放"] += "对方给出的时刻不在小林告别那段。"
        if at is None and key == "868:end":
            at = next(m["at"] for m in recordings()[day]["moments"] if m["id"] == "xiaolin")
    if day != "0" and at is not None:
        lines = excerpt(day, at)
        result["回放原文"] = lines
        if row := own_line(actor, lines, text, kind):
            clock, source, _, words = row
            result["本人原话"] = row
            if not pact:
                answer = f"{clock} 那句“{words}”是我发的。"
                if source == "评论":
                    answer = f"那条评论是我留的。我写的是“{words}”。"
                if deleted:
                    answer += "\n他私下回你的话，我这边看不到。"
                result["确定答复"] = answer
    return result
