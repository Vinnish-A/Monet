"""按剧本版本迁移对画面记录和踢出原因。转换以后仍须逐条重放校验。"""

from monet.schema import digest


IMAGE_CHAT = "f5273a08d96f3d7df6de7672e193e0e68c50ea963523c65bcb6c36ebcca88f72"
TEXT_CHAT = "6558920c7395174d65b066b8d62cc2e9677a722378046c0adcba7f67b488e614"
CONTROLS = "9592f997605a77e14bed5f9dda6a5db6611cee958369eb6d536c8646d0997cdd"
DESK_SLAM = "d2de3cfd579fd14a6d488501139841d279a647bcf89f19fcdce2c46811c48a6e"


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
        return data
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError("invalid save") from exc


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
