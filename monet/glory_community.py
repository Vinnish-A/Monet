"""Per-person correspondence, grouped without exposing global event IDs."""

from collections import Counter
from math import ceil
import unicodedata

# One logical second per tick. Rates are in committed Chinese characters per
# minute, independent of inference latency. Keep faster keys separate from Han.
# TypeBoard (UIST 2021), physical-keyboard comparison: 65.01 ± 9.26 CPM.
# Individual rates and pauses are rehearsal parameters, not measured biographies.
CPM = {
    "newcomer": 65,
    "cheese": 75,
    "27": 71,
    "night": 55,
    "xiaoman": 62,
    "momo": 80,
}
TYPED = {"dm", "promise", "question", "public", "reply", "draft", "edit"}


def typing_seconds(actor, option, text):
    kind = option["kind"]
    if kind not in TYPED:
        return 0
    units = 0
    pauses = 0
    for char in text:
        if unicodedata.combining(char):
            continue
        if unicodedata.category(char).startswith("P"):
            pauses += 0.25
        elif char.isspace() or char.isascii():
            units += 0.45
        else:
            units += 1
    # Act 1: read the anonymous question and think before typing the answer.
    start = 1.8 if option.get("answer") else 0.8
    return ceil(start + 60 * units / CPM[actor] + pauses)


def in_box(event):
    return event["kind"] == "question" or "answer" in event


def correspondence(actor, visible, unread, public_kinds):
    box, conversations, public, notebook = [], {}, [], []
    questions = {}
    for original, event in visible:
        kind = event["kind"]
        if kind == "question":
            row = dict(id=event["id"], question=event["text"], answer=None)
            questions[original["id"]] = row
            box.append(row)
        elif "answer" in original:
            row = questions.get(original["answer"])
            if row is not None:
                row["answer"] = event["text"]
        elif kind in ("dm", "promise"):
            other = event["target"] if event["actor"] == actor else event["actor"]
            conversations.setdefault(other, []).append(event)
        elif kind in public_kinds:
            public.append(event)
        else:
            notebook.append(event)
    counts = Counter()
    for event in unread:
        window = (
            "box"
            if in_box(event)
            else "public"
            if event["kind"] in public_kinds
            else event["actor"]
        )
        counts[window] += 1
    return dict(
        box=box,
        conversations=conversations,
        public=public,
        notebook=notebook,
        unread=dict(counts),
    )
