"""Choices made at a cursor or in front of the camera, based on one person's history."""

import re

from .glory_social import REPLIES
from .glory_evidence import QUESTIONS, answers as admissions, original
from .glory_inquiry import HINT, RULE


# These are unsent edits. Only an explicit public choice opens a conversation with 寞寞.
EDITS = {
    "cheese": {
        "identity": "寞寞你又逗我...",
        "test": "我换个菜名 你再猜一次?",
        "protect": "行吧 我让他把饭挂门上...",
        "delay": "那我再等五分钟啊",
        "order": "让新来的也点一个?",
        "pledge": "好好好 我不往外说",
        "give": "我手上就一双筷子啊?",
    },
    "27": {
        "identity": "那你记得小林最后说了什么",
        "test": "我换个字试",
        "protect": "我还要等小林",
        "delay": "查完再说",
        "order": "先看他点",
        "pledge": "只在这说",
        "give": "找拿着笔的人说",
    },
    "night": {
        "identity": "说点我能查的",
        "test": "我自己核",
        "protect": "我又没说要走",
        "delay": "等我换班",
        "order": "我不出分",
        "pledge": "别提我",
        "give": "找错人了",
    },
    "xiaoman": {
        "identity": "寞寞，今天还报进度吗？",
        "test": "我把题号删了，你还看得到吗？",
        "protect": "我不关。这一页快写完了。",
        "delay": "嗯，我先订正。",
        "order": "等她写完这行吧。",
        "pledge": "我不跟她们说。",
        "give": "我用的是铅笔呀。",
    },
    "newcomer": {
        "identity": "那现在对着镜头的是谁？",
        "test": "我自己出题，你别提醒我。",
        "protect": "好，我先不关。你别吓我。",
        "delay": "我等你。你得给我个理由吧？",
        "order": "就试一下，点完我能走吧？",
        "pledge": "行，我不说。你能保我出去吗？",
        "give": "交给你，我就能走了？",
    },
}
SOURCE = {
    "cheese": "寞寞 刚刚那行灰字也是你打的?",
    "27": "刚才那行灰字谁写的",
    "xiaoman": "寞寞，输入框里那句话是你写的吗？",
    "newcomer": "刚才谁往我输入框里打字了？",
}
RECHECK = "你刚才认下的那行灰字，真是你写的吗？"
DENIALS = ("那行灰字不是我写的。", "那行灰字不是我写的。你还想问哪一句？")


def claim(name):
    return f"{name}，那行灰字是我写的呀。"


def gray_actions(action, actor, text, intent, facts, history):
    reply = EDITS[actor].get(intent)
    refuse = action("reject", aim="删掉这行，别照它的意思办")
    if not reply:
        # The author can suggest a public message, but cannot send it.
        if actor in ("27", "night") or "pledge" in facts:
            refuse["priority"] = 5
        return [
            action("accept", text, priority=3, fixed=True, aim="把原句发到公屏"),
            refuse,
        ]

    saw_denial = any(e["kind"] == "reply" and e["text"] in DENIALS for e in history)
    if saw_denial and intent == "identity":
        reply = {
            "cheese": "那她刚才干嘛说是她写的啊...",
            "27": "她改口了。你再写一次",
            "xiaoman": "她说没写。那前几次呢？",
            "night": "少拿她改口当证据",
            "newcomer": "她说没写也不能证明你是谁。",
        }[actor]
    elif intent == "test" and "confirmed" in facts:
        reply = "我已经跟新来的说了"
    elif intent == "test" and "checked" in facts:
        reply = "对过了。这次想让我试什么？"
    elif intent == "give" and actor == "newcomer" and "identity" not in facts:
        reply = "先告诉我你是谁。"
    elif intent == "identity" and intent in facts:
        reply = "你上次就这么说的"
    if intent in facts and intent not in ("give", "protect") and actor == "night":
        refuse["priority"] = 8
    options = [
        action("edit", reply, priority=6, fixed=True, aim="自己改了几个字，先不发"),
        refuse,
    ]
    if (
        intent in ("identity", "test")
        and not saw_denial
        and actor in SOURCE
        and "pledge" not in facts
        and not any(
            e["actor"] == actor and e["kind"] == "public" and e["text"] == SOURCE[actor]
            for e in history
        )
    ):
        options.append(
            action(
                "edit",
                SOURCE[actor],
                priority=8 if actor == "cheese" else 3,
                fixed=True,
                publish=True,
                aim="改成一句追问，发到公屏。先不说原文",
            )
        )
    return options


def challenge_action(action, actor, name, history):
    """Only the addressed reader can follow up. A name alone isn't a claim."""
    if actor not in SOURCE:
        return []
    for e in reversed(history):
        if e["kind"] == "reply" and e["text"] in DENIALS:
            return []
        if e["kind"] == "question" and e["text"] == RECHECK:
            return []
        if e["kind"] == "reply" and e["text"] == claim(name):
            return [action("question", RECHECK, priority=8, fixed=True)]
    return []


def host_memory(facts, events):
    # Keep the motive and result together. Never serialize it onto the public event.
    refs = sorted(
        (int(ref), motive)
        for fact in facts
        if fact.startswith("reply:")
        for _, ref, motive in [fact.split(":", 2)]
    )
    record = refs[-4:]
    # Don't forget a bluff just because another four people asked about homework.
    for ref, motive in reversed(refs[:-4]):
        if (
            "灰字是我写的" in events[ref - 1]["text"]
            or events[ref - 1]["text"] in DENIALS
        ):
            record.insert(0, (ref, motive))
            if len(record) == 6:
                break
    return [
        f"我想{motive}，说了「{events[ref - 1]['text']}」" for ref, motive in record
    ]


def answers(action, ref, question, topic=None):
    if topic == "found_out":
        return [
            action(
                "reply", original().tables["found_out"]["qbox"], fixed=True, answer=ref
            )
        ]
    if ("qbox", topic) in admissions():
        return [action("reply", admissions()["qbox", topic], fixed=True, answer=ref)]
    for proof, line in QUESTIONS.items():
        if question == line:
            return [
                action("reply", admissions()["qbox", proof], fixed=True, answer=ref)
            ]
    if question == RECHECK:
        pairs = [
            (DENIALS[0], "认下这次冒领，少说一句"),
            (DENIALS[1], "承认没写，把话题引到别的留言上"),
        ]
    elif question == "关掉网页的人怎么样了？":
        pairs = [
            (HINT, "让他去核对回放"),
            (RULE, "只告诉他谁先被找上"),
            ("号亮着，你就觉得人在呀？", "让他自己想，别拿关网页试命"),
        ]
    else:
        pairs = [("你再问清楚一点呀。", "问清指的是哪件事")]
    return [
        action("reply", line, fixed=True, answer=ref, aim=aim) for line, aim in pairs
    ]


def public_actions(action, heard, names, initiative):
    last = heard[-1]
    author = names[last["actor"]]
    line = last["text"]
    for proof, prompt in QUESTIONS.items():
        if line == prompt:
            return [action("reply", admissions()["public", proof], fixed=True)]
    opts = [
        action("reply", REPLIES[0], variants=REPLIES, aim="像平常自习一样接对方的话"),
        action("reply", "你再说清楚点呀？", aim="让对方多说一句，摸清他到底看到了什么"),
    ]
    if line in SOURCE.values() or re.search(
        "灰字|输入框|谁.{0,5}打字|那句.{0,5}你打", line
    ):
        if not any(
            e["kind"] == "reply"
            and (e["text"] in DENIALS or "那行灰字是我写的呀。" in e["text"])
            for e in heard
        ):
            opts.append(
                action(
                    "reply",
                    claim(author),
                    fixed=True,
                    priority=4 if initiative >= 2 else 2,
                    aim=f"骗{author}以为灰字是我写的，我没见过原文",
                )
            )
        opts.append(
            action(
                "reply",
                "你想让我现在念给大家听呀？",
                fixed=True,
                priority=3,
                aim=f"吓住{author}，我念不出原文",
            )
        )
    elif re.search("画面|卡住|延迟|停了", line):
        opts.append(
            action(
                "reply",
                "你那边慢了半拍吧？",
                fixed=True,
                priority=2,
                aim="把差异推给延迟",
            )
        )
    elif re.search("掉.{0,4}笔|这支笔|那支笔|这个笔", line):
        opts.append(
            action(
                "reply",
                "别人那边也有吗？你问问看。",
                fixed=True,
                priority=2,
                aim="让拿笔的人去结识其他人",
            )
        )
    opts.append(action("wait", considered=last["id"]))
    return opts
