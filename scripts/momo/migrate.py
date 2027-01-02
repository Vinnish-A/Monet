"""按剧本版本迁移剧情记录与回放证据。转换以后仍须逐条重放校验。"""

from pathlib import Path

from monet import Session, load, replay
from monet.schema import Edge, Example, digest


IMAGE_CHAT = "f5273a08d96f3d7df6de7672e193e0e68c50ea963523c65bcb6c36ebcca88f72"
TEXT_CHAT = "6558920c7395174d65b066b8d62cc2e9677a722378046c0adcba7f67b488e614"
CONTROLS = "9592f997605a77e14bed5f9dda6a5db6611cee958369eb6d536c8646d0997cdd"
DESK_SLAM = "d2de3cfd579fd14a6d488501139841d279a647bcf89f19fcdce2c46811c48a6e"
XIAOMAN = "75a524f3b6d22ecfd7108598eb5fcf8cf38eca591f45afff15ce125674872261"
NIGHT = "4c467fa6af72df2742236da47317a8eda73bd7889af91af01912a590e37575da"
MIDPOINT = "4e6c50976e2d27138ee0a862243ceb2984b645d1a2f91a89ec598c7f04afe2b9"
PRE_WAND = "7b807b637d418559c62a00b17211d967189354cd6f654a4db20f8752230259b0"


PRE_DEPARTURE = "841fd1810804ca967d2ddfa3f1839d6c46f809290714b7c8728ea04fa5484170"
PRE_DIALOGUE = "820a61cd18a611e906cf23eb0032d0fe8d03d0bc654aa25931d14de5bca8e882"
MAINLINE = "a2c5f0f0746aec65b392d6d119e3525e1089421a180437edd91154d714f9ef09"
_WAND_COMMANDS = [
    {"op": "timeout", "elapsed": 10},
    {"op": "choice", "name": "use_wand"},
    {"op": "choice", "name": "track_wand"},
]


def _pre_dialogue(script):
    """关窗与五幕台词修订前的剧本。旧私聊按当时的正文验证，不替玩家改聊天记录。"""
    old = script.model_copy(deep=True)
    for node in ("arrival", "poke", "nudge", "flood", "tips", "stare", "welcome"):
        lines = old.beats[node].examples
        lines[0].text = "对方问起开麦时解释平时用打字交流。"
        lines[1].text = "被问到怎么提问时介绍提问箱。"
        lines[-2].text = "跟玩家道别。如果他提到原因，只顺着他的原因接一句。你只看得见公屏消息，不知道他在哪儿、做了什么。"
    old.beats["screenshot"].examples[0].text = "她还端着呢。你那边呢？"
    old.beats["screenshot"].examples[1].text = "你说的是你那边吗？"
    for node in ("returned", "knock"):
        lines = old.beats[node].examples
        lines[-3].text = "...先救我，别说了"
        lines[-2].text = "主播不是坐着呢吗"
    lines = old.beats["negotiate"].examples
    lines[8].text = "我不敢退...她要是找上我家怎么办?"
    lines[10].text = "不行，小林那晚的事我放不下"
    lines[14].text = "看到救我就断"
    old.beats["kick"].examples[0].text = "听清他的拒绝，结合他说的具体内容作出冷淡的回应。"
    old.tables["stung"].update({
        "plan:27": "你疯了\n这种话来这儿说",
        "asked_27": "要问我的事 来问我",
        "name_夜航": "你把我叫出来了\n她刚才念我名字了\n三年 头一回",
    })
    old.tables["offer"] = {
        "27": "待会你在公屏发救我，我第一个断网",
        "小满": "好，看到你在公屏发救我我就立刻关网页",
        "芝士焗饭": "千万别在公屏提我名，你发救我我就退",
        "夜航": "行，待会在公屏看到你发救我，我直接拔网线",
    }
    old.tables["void"]["小满"] = "刚才说好的 我不敢了\n你别等我关"
    if digest(old.model_dump()) != PRE_DIALOGUE:
        raise ValueError("pre-dialogue script mismatch")
    return old


def _pre_departure(script):
    """只供核对旧档。新剧本里 early_bell 没有公屏台词。"""
    old = _pre_dialogue(script)
    bell = old.beats["early_bell"]
    bell.examples = [Example(actor="寞寞", channel="public", mode="literal", text="休息一下吧")]
    bell.required = {"寞寞": ["public"]}
    before = "现在是休息。直播里的你放下了笔，坐在椅子上歇着。新人点你做动作，你不做，也不说为什么；问起来就当没看见，或者只说在休息。"
    moments = old.tables["moments"]
    moments["early_bell"] = before
    for node in ("borrowed", "returned", "knock", "woken", "hiding", "taken", "gone"):
        moments[node] = before + "芝士的账号在公屏报过平安。有人问芝士怎么样、问敲门声，你都不接，不说知道什么。"
    if digest(old.model_dump()) != PRE_DEPARTURE:
        raise ValueError("pre-departure script mismatch")
    return old


def _pre_wand(script):
    """还原旧剧情的校验模型。全量状态摘要含剧本变量，不能直接换版本号。"""
    old = _pre_departure(script)
    for key in ("refunded", "penRescue", "penTease", "penTable"):
        del old.variables[key]
    nodes = {"refund_wait", "wand_check", "pen_stop"}
    for key in nodes:
        del old.beats[key]
    old.beats["cheese_order"].title = "芝士付费点播，她勉强比心"
    knock = old.beats["knock"].choices
    knock["paid_action"] = Edge(to="woken", set={"saved": 1})
    del knock["use_wand"], knock["take_pen"], old.beats["hiding"].choices["take_pen"]
    del old.beats["round"].examples[0].when["penRescue"]
    del old.beats["empty"].choices["intercept_pen"], old.beats["empty"].choices["pull_pen"]
    cards = [c for actor in old.actors.values() for c in actor.cards]
    for rule in [*old.events.values(), *cards]:
        if "node" in rule.when:
            rule.when["node"] = [n for n in rule.when["node"] if n not in nodes]
    for card in old.actors["芝士焗饭"].cards:
        card.text = card.text.replace("喜欢用逗猫棒逗寞寞", "喜欢看寞寞比心")
    del old.tables["visitor_whisper"], old.tables["pen_taunt"], old.tables["speech_facts"]["penRescue"]
    old.tables["tonight"]["saved"] = "芝士说要下楼拿外卖。新人当众点了寞寞一个动作，屏幕上的她没做。"
    old.tables["speech_facts"]["saved"] = "门外敲了好几分钟，休息铃一响，她拿起笔接着写，敲门声就停了。你差点去开门，是因为看见正跟你私聊的这个人当着全屋点了她一个动作，她没动，你才没开。你记他这个情。"
    old.tables["moments"]["cheese_order"] = "芝士求了两遍，花了自己的200积分点播“那个”。你这才勉强比个心。"
    old.tables["moments"]["request"] = "芝士刚花自己的200积分点播了“那个”，你才不情愿地比了个心。他正喊新人点动作，你在等新人挑。"
    for proof in old.summaries["IV"].proofs.values():
        commands = proof.commands
        for i in range(len(commands)):
            if commands[i:i+3] == _WAND_COMMANDS:
                del commands[i:i+3]
                break
    if digest(old.model_dump()) != PRE_WAND:
        raise ValueError("pre-wand script mismatch")
    return old


def _upgrade_records(current, old, data):
    verified = replay(old, data)
    fresh = Session(current, verified.seed)
    lines = {row["at"]: row["line"] for row in verified.dialogue}
    for at, record in enumerate(verified.records, 1):
        cmd = record["command"]
        # 旧版 paid_action 也用于第一幕。仅第三幕门外已经救人时补齐新路径。
        rescued = verified.version == PRE_WAND and fresh.state.node == "knock" and cmd == {"op":"choice", "name":"paid_action"}
        line = lines.get(at)
        if fresh.state.node == "early_bell" and line and line.get("actor") == "寞寞" and line["channel"] == "public" and line["text"] == old.beats["early_bell"].examples[0].text:
            if cmd == {"op":"chat"}:
                continue
            line = None
        if not fresh.apply(cmd, line):
            raise ValueError(f"cannot migrate record {at}")
        if rescued:
            for ack in _WAND_COMMANDS:
                if not fresh.apply(ack):
                    raise ValueError(f"cannot restore rescue at {at}")
    return fresh.export()


def upgrade(data):
    try:
        decisions = data["decisions"]
        version = decisions.get("script")
        if version not in (IMAGE_CHAT, TEXT_CHAT, CONTROLS, DESK_SLAM, XIAOMAN, NIGHT, MIDPOINT, PRE_WAND, PRE_DEPARTURE, PRE_DIALOGUE):
            return data
        current = load(Path(__file__).parent)
        if version == PRE_DIALOGUE:
            return _upgrade_records(current, _pre_dialogue(current), data)
        if version == PRE_DEPARTURE:
            return _upgrade_records(current, _pre_departure(current), data)
        # 对话、切屏等早期迁移的重放必须使用当时的变量集合。
        script = _pre_wand(current)
        if version == IMAGE_CHAT:
            _text_chat(data)
        if decisions["script"] in (TEXT_CHAT, CONTROLS):
            decisions["script"] = DESK_SLAM
        if decisions["script"] in (DESK_SLAM, XIAOMAN, NIGHT):
            _move_868(decisions)
        if decisions["script"] == DESK_SLAM and any(_tab(row["command"]) for row in decisions["records"]):
            data = _remove_first_act_switches(data, script)
        else:
            decisions["script"] = PRE_WAND
        if version in (IMAGE_CHAT, TEXT_CHAT, CONTROLS, DESK_SLAM, XIAOMAN):
            data = _drop_unsolicited(data, script)
        return _upgrade_records(current, script, data)
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError("invalid save") from exc


def _move_868(decisions):
    # 只替换核验用的原文。玩家的转述、已发的台词和每一步的状态摘要一律保留。
    for record in decisions["records"]:
        cmd = record["command"]
        if cmd["op"] != "report" or cmd["event"].get("key") != "868:end":
            continue
        event = cmd["event"]
        if event["content"] != "小林告别后最后约三十五秒，暂停时椅后人影还在靠近。":
            raise ValueError("unverified evidence")
        event["content"] = "回放中段小林告别的约三十五秒，暂停时椅后人影还在靠近。"


def _text_chat(data):
    decisions = data["decisions"]
    for row in data["dialogue"]:
        line = row["line"]
        if (line.get("actor"), line["channel"], line.get("example"), line["text"]) != (
            "27", "dm:27", 2, "我这边是这样的"
        ):
            continue
        record = decisions["records"][row["at"] - 1]
        if record["line"] != digest(line):
            raise ValueError("invalid dialogue record")
        line["text"] = "我这边她端着杯子，半天没放下"
        record["line"] = digest(line)
    decisions["script"] = TEXT_CHAT

def _tab(command):
    return command["op"] == "report" and command["event"]["type"] == "away_screen"


def _old_screen_script(script):
    # 只供旧档校验。存档里每一步的摘要都含当时的切屏次数、插演和排队记录。
    previous = script.model_copy(deep=True)
    event = previous.events["away_screen"]
    event.scope.insert(0, "I")
    event.reactions["I"] = ["look"]
    event.when["node"][:0] = [k for k, b in previous.beats.items() if b.act == "I" and k != "removed"]
    return previous


def _remove_first_act_switches(data, script):
    old = _old_screen_script(script)
    # 先按原规则逐条校验，不能把损坏的记录当成新档重签。
    data["decisions"]["script"] = digest(old.model_dump())
    checked = replay(old, data)
    fresh = Session(script, checked.seed)
    lines = {row["at"]: row["line"] for row in checked.dialogue}
    reactions = {name for names in old.events["away_screen"].reactions.values() for name in names}
    for at, row in enumerate(checked.records, 1):
        cmd = row["command"]
        if _tab(cmd) and script.beats[fresh.state.node].act == "I":
            continue
        if cmd["op"] == "finish" and cmd["name"] in reactions:
            # 第一幕不再有凝视。第二幕从第一次开始，完成回执也要跟着改级数。
            active = fresh.state.active
            if not active or active[0] != "insert" or active[1] not in reactions:
                continue
            cmd = dict(cmd, name=active[1])
        if not fresh.apply(cmd, lines.get(at)):
            raise ValueError(f"cannot migrate screen record {at}")
    return fresh.export()


def _drop_unsolicited(data, script):
    # 旧版在游客重连时自动记了一条夜航私聊。只去掉那条剧本原文，保留真实对话。
    records = data["decisions"]["records"]
    for row in data["dialogue"]:
        if row["line"] != dict(actor="夜航", channel="dm:夜航", example=0, facts=[], text="少在公屏问这些"):
            continue
        at = row["at"]
        if records[at - 1]["command"] != {"op": "chat"}:
            continue
        replay(script, data)
        records.pop(at - 1)
        data["dialogue"].remove(row)
        for item in data["dialogue"]:
            if item["at"] > at:
                item["at"] -= 1
        break
    return data
