"""按剧本版本迁移剧情记录与回放证据。转换以后仍须逐条重放校验。"""

from pathlib import Path

from monet import Session, load, replay
from monet.schema import digest


IMAGE_CHAT = "f5273a08d96f3d7df6de7672e193e0e68c50ea963523c65bcb6c36ebcca88f72"
TEXT_CHAT = "6558920c7395174d65b066b8d62cc2e9677a722378046c0adcba7f67b488e614"
CONTROLS = "9592f997605a77e14bed5f9dda6a5db6611cee958369eb6d536c8646d0997cdd"
DESK_SLAM = "d2de3cfd579fd14a6d488501139841d279a647bcf89f19fcdce2c46811c48a6e"
XIAOMAN = "75a524f3b6d22ecfd7108598eb5fcf8cf38eca591f45afff15ce125674872261"
NIGHT = "4c467fa6af72df2742236da47317a8eda73bd7889af91af01912a590e37575da"
MIDPOINT = "4e6c50976e2d27138ee0a862243ceb2984b645d1a2f91a89ec598c7f04afe2b9"
MAINLINE = "7b807b637d418559c62a00b17211d967189354cd6f654a4db20f8752230259b0"


def upgrade(data):
    try:
        decisions = data["decisions"]
        if decisions.get("script") == IMAGE_CHAT:
            _text_chat(data)
        if decisions.get("script") == TEXT_CHAT:
            # 新增事件，旧记录的命令和状态不变。
            decisions["script"] = CONTROLS
        if decisions.get("script") == CONTROLS:
            # 只删去按停网页后的第二句，事件和已记录的后果不变。
            decisions["script"] = DESK_SLAM
        # 两项更早的迁移会在中途重放存档，先将它们要核验的回放原文换到新版。
        if decisions.get("script") in (DESK_SLAM, XIAOMAN, NIGHT):
            _move_868(decisions)
        if decisions.get("script") == DESK_SLAM:
            if any(_tab(row["command"]) for row in decisions["records"]):
                return _drop_unsolicited(_remove_first_act_switches(data))
            # 小满的名场面沿用原来的动作回执，不新增玩家截图。
            decisions["script"] = XIAOMAN
        if decisions.get("script") == XIAOMAN:
            decisions["script"] = MAINLINE
            return _drop_unsolicited(data)
        # 旧版正常路线的每步回执保持原样，由 replay 按新剧本逐条验证。
        if decisions.get("script") in (NIGHT, MIDPOINT):
            decisions["script"] = MAINLINE
        return data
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


def _remove_first_act_switches(data):
    script = load(Path(__file__).parent)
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


def _drop_unsolicited(data):
    # 旧版在游客重连时自动记了一条夜航私聊。只去掉那条剧本原文，保留真实对话。
    records = data["decisions"]["records"]
    for row in data["dialogue"]:
        if row["line"] != dict(actor="夜航", channel="dm:夜航", example=0, facts=[], text="少在公屏问这些"):
            continue
        at = row["at"]
        if records[at - 1]["command"] != {"op": "chat"}:
            continue
        replay(load(Path(__file__).parent), data)
        records.pop(at - 1)
        data["dialogue"].remove(row)
        for item in data["dialogue"]:
            if item["at"] > at:
                item["at"] -= 1
        break
    return data
