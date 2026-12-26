"""Personal investigations in Glory. Only read messages can start an errand."""

from .glory_social import GOALS, invitation
from .glory_evidence import inquiry_actions

INDEX = (
    "回放列表　411、413…654、656…867、869。提问箱旧帖「有没有被藏起来的回放」「有的哦」"
)
HINT = "第868天那个人，号不是还亮着吗？"
RULE = "先松手的，她先去找。"
REPLAYS = {
    868: "第 868 天 · 小林　跟阿柚那天一样",
    655: "第 655 天 · 阿柚　橘子汽水走那天",
    412: "第 412 天 · 橘子汽水　从试播那天就这样了　" + RULE,
}
ASK = {
    "27": "你也看见那支笔了？",
    "cheese": "你那边也掉了一支笔吗",
    "xiaoman": "你那边有笔吗？",
    "night": "刚才你那边也掉东西了吗？",
}
REPORT = {
    "27": "我只看见她手边那几支笔",
    "cheese": "我没动她那支笔啊...",
    "xiaoman": "我没捡到什么笔呀。",
    "night": "那支笔别碰",
}


def investigation(action, history, facts, targets, renewed):
    """Asking about a gap adds a listing. Only opening it gives the contents."""
    opts = []
    if "investigated" not in facts:
        opts.append(action("inspect", "翻看回放列表", archive=True, fixed=True))
    if "ranked" not in facts:
        opts.append(action("inspect", "翻看亲密度榜", ranking=True, fixed=True))
    heard = {e["text"] for e in history if e["kind"] == "reply"}
    for day in REPLAYS:
        if f"listed:{day}" in facts:
            if f"watched:{day}" not in facts:
                opts.append(
                    action("inspect", f"打开了第 {day} 天", replay=day, fixed=True)
                )
        elif "investigated" in facts or day == 868 and HINT in heard:
            opts.append(
                action("question", f"第 {day} 天的回放呢？", unlock=day, fixed=True)
            )
    if "listed:0" in facts:
        if "day0" not in facts:
            opts.append(action("inspect", "打开了第 0 天", day=True, fixed=True))
        else:
            opts.append(action("enter", "把笔拖入了第 0 天", fixed=True))
    elif all(f"listed:{day}" in facts for day in REPLAYS):
        opts.append(
            action("question", "还有没有被藏起来的回放？", unlock=0, fixed=True)
        )
    if not any(
        e["actor"] == "newcomer"
        and e["kind"] == "question"
        and e["text"] == "关掉网页的人怎么样了？"
        for e in history
    ):
        opts.append(action("question", "关掉网页的人怎么样了？", fixed=True))
    opts.extend(inquiry_actions(action, history, facts, targets))
    if "willing" in facts:
        return opts
    for person in targets:
        if "contact:" + person not in facts:
            opts.append(action("dm", ASK[person], person, contact=True, fixed=True))
    if "called" in facts or ("watched:412" not in facts and RULE not in heard):
        return opts
    for person in targets:
        if (
            "asked:" + person not in facts
            or person in renewed
            and "retried:" + person not in facts
        ):
            opts.append(
                action("dm", invitation(person, history), person, pact=True, fixed=True)
            )
    return opts


def resident_plan(action, actor, history, facts, targets):
    """Return a private description and at most one next, reversible action."""

    def plan(progress, todo, candidate=None, topic=GOALS[actor]):
        return dict(topic=topic, progress=progress, next=todo), candidate

    if "promise" in facts:
        return plan("我答应了新人。", "留意公屏上的约定。")
    if (
        "newcomer" in targets
        and "reported" not in facts
        and any(
            e["actor"] == "newcomer" and e["kind"] == "dm" and e["text"] == ASK[actor]
            for e in history
        )
    ):
        topic = "新人问「" + ASK[actor] + "」"
        if "compared" not in facts:
            return plan(
                "还没核对。",
                "自己看一眼桌沿。",
                action(
                    "inspect", "核对自己的画面", priority=5, compare=True, fixed=True
                ),
                topic,
            )
        return plan(
            "我这边没有笔掉下来。",
            "私下回新人。",
            action("dm", REPORT[actor], "newcomer", 5, report=True, fixed=True),
            topic,
        )
    if actor == "27":
        if "crosschecked" in facts:
            if "watched:868" in facts:
                return plan(
                    "看过小林那晚的回放，公屏提到了阿柚。", "再找人核对小林的话。"
                )
            if "listed:868" in facts:
                return plan(
                    "第 868 天回到列表上了。",
                    "自己看看小林那晚的画面。",
                    action(
                        "inspect", "打开了第 868 天", priority=4, replay=868, fixed=True
                    ),
                )
            if "refreshed" not in facts and any(
                e["kind"] == "question" and "868" in e["text"] for e in history
            ):
                return plan(
                    "有人问起了第 868 天。",
                    "再翻一次回放列表。",
                    action(
                        "inspect",
                        "再翻一次回放列表",
                        priority=4,
                        refresh=True,
                        fixed=True,
                    ),
                )
            return plan("小林的号还亮着，列表里缺第 868 天。", "留意这场回放的消息。")
        question = next(
            (
                e["id"]
                for e in history
                if e["actor"] == "27"
                and e["target"] == "cheese"
                and e["text"] == "小林在你那儿亮着吗"
            ),
            None,
        )
        answered = question and any(
            e["id"] > question and e["actor"] == "cheese" and e["kind"] == "dm"
            for e in history
        )
        if "cheese" not in targets or answered:
            progress = (
                "芝士不在。" if "cheese" not in targets else "芝士回过话，得自己对照。"
            )
            return plan(
                progress,
                "查小林最后的记录。",
                action(
                    "inspect",
                    "核对小林的账号和回放记录",
                    priority=4,
                    crosscheck=True,
                    fixed=True,
                ),
            )
    if "errand" in facts:
        done = {
            "27": ("问过芝士关于小林的事。", "等他回话，再核对记录。"),
            "cheese": ("托新人替我引开她。", "看看她愿不愿意接话。"),
            "night": ("提醒过新人。", "留意他有没有在公屏上提我。"),
            "xiaoman": ("订正了这页错题。", "等她歇笔，再跟她说进度。"),
        }
        progress, todo = done[actor]
        return plan(progress, todo)
    if actor == "27" and "cheese" in targets:
        return plan(
            "小林的号还亮着。",
            "先问问芝士。",
            action("dm", "小林在你那儿亮着吗", "cheese", 3, errand=True, fixed=True),
        )
    if actor == "cheese" and "newcomer" in targets:
        return plan(
            "外卖还在楼下。",
            "问问新人能不能引开她。",
            action("dm", "你能再跟她说两句吗?", "newcomer", 3, errand=True, fixed=True),
        )
    if (
        actor == "night"
        and "newcomer" in targets
        and any(
            e["actor"] == "newcomer" and e["kind"] == "public" and "笔" in e["text"]
            for e in history
        )
    ):
        return plan(
            "新人在公屏说起了笔。",
            "私下提醒他。",
            action("dm", "那支笔别碰", "newcomer", 3, errand=True, fixed=True),
        )
    if actor == "xiaoman":
        return plan(
            "错题还没订正。",
            "先把这页做完。",
            action("inspect", "订正这页错题", priority=3, errand=True, fixed=True),
        )
    return plan("", "等有必要时再开口。")
