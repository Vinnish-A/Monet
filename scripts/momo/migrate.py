"""把 12 月 26 日的对画面记录转成文字。转换以后仍须逐条重放校验。"""

from monet.schema import digest


IMAGE_CHAT = "f5273a08d96f3d7df6de7672e193e0e68c50ea963523c65bcb6c36ebcca88f72"
TEXT_CHAT = "6558920c7395174d65b066b8d62cc2e9677a722378046c0adcba7f67b488e614"


def text_chat(data):
    try:
        return _convert(data)
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError("invalid save") from exc


def _convert(data):
    decisions = data["decisions"]
    if decisions.get("script") != IMAGE_CHAT:
        return data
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
    return data
