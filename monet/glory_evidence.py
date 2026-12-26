"""Act IV evidence. The community uses the main story's awards and exact replies."""

from dataclasses import dataclass
from functools import cache, lru_cache
from pathlib import Path

from . import load, runtime

QUESTIONS = {"old_pen": "那支旧笔是你的吗？", "inside": "我能过去找你吗？"}
# These are the three replay days currently available in the community.
# All scoring, eligibility, tier and exit decisions come from the main script.
CLIPS = (868, 655, 412)


def clip_text(record):
    day, part = record.split(":")
    section = "片尾" if part == "end" else "公屏"
    return f"第 {day} 天{section}　" + original().tables["vod"][record]


@cache
def original():
    return load(Path(__file__).resolve().parents[1] / "scripts/momo")


@cache
def answers():
    return {
        (e.channel, e.qa): e.text
        for e in original().beats["negotiate"].examples
        if e.qa and e.channel in ("qbox", "public")
    }


def admissions(history):
    """Only an original read reply counts, never a viewer's quotation or an edit."""
    heard = {
        e["text"] for e in history if e["actor"] == "momo" and e["kind"] == "reply"
    }
    return {key: line for (_, key), line in answers().items() if line in heard}


def questions(action, history):
    heard = admissions(history)
    asked = {e["text"] for e in history if e["kind"] == "question"}
    for proof, line in QUESTIONS.items():
        if proof not in heard and line not in asked:
            yield action("question", line, proof=proof, fixed=True)


def inquiry_actions(action, history, facts, targets):
    yield from questions(action, history)
    # Who would find a clip persuasive is private. Offer the same recipients
    # for every clip; the sender cannot query the recipient's private concern.
    for day in CLIPS:
        if f"watched:{day}" in facts:
            for person in targets:
                if f"shared:{day}:{person}" not in facts:
                    yield action(
                        "dm",
                        f"你看第 {day} 天最后那一段。",
                        person,
                        clip=day,
                        fixed=True,
                    )


def watched(history, actor):
    seen = {
        e["text"] for e in history if e["actor"] == actor and e["kind"] == "inspect"
    }
    return {
        key: clip_text(key)
        for key in original().tables["vod"]
        if clip_text(key) in seen
    }


def clip_actions(action, received, history, actor):
    checked = watched(history, actor)
    for day in sorted(received):
        if f"{day}:end" not in checked:
            yield action(
                "inspect", f"核对第 {day} 天片尾", priority=7, verify=day, fixed=True
            )
        for key in original().tables["vod"]:
            if key in checked or key not in (f"{day}:chat", f"{day}:exam"):
                continue
            yield action("inspect", f"核对第 {day} 天公屏", segment=key, fixed=True)


def evidence(history, actor):
    return [*admissions(history).values(), *watched(history, actor).values()]


@dataclass(frozen=True)
class Cooperation:
    points: int
    tier: str
    bind: bool
    exit: bool
    credits: tuple[str, ...]


def cooperation(actor, name, history, reports=()):
    """Project only personal receipts. Never load a player save or a witness run."""
    return _evaluate(
        name,
        tuple(sorted(admissions(history).items())),
        tuple(sorted(watched(history, actor))),
        tuple(tuple(row) for row in reports),
    )


@lru_cache(maxsize=512)
def _evaluate(name, responses, clips, reports):
    s = original()
    w = runtime.State("negotiate", {k: v.initial for k, v in s.variables.items()})
    # No Act III loss in this independent room. Otherwise 27 gets the
    # death-only wake_clip bonus as well as the ordinary 868 credit.
    w.values["saved"] = 1
    w.qa.update(responses)
    for record in clips:
        day = record.split(":")[0]
        w.values["day0" if day == "0" else "v" + day] = 1
    actor = s.actors[name]
    # A later receipt may enable an earlier one. Only registered reports whose
    # original source was opened may fire. The script owns once-only guards.
    pending = {
        key: event
        for key, event in s.events.items()
        if event.score == actor.score
        and event.source == "dm:" + name
        and (
            (event.verify == "qa" and event.record in w.qa)
            or (event.verify == "vod" and event.record in clips)
        )
    }
    while pending:
        ready = next((key for key in pending if runtime.allowed(s, w, key)), None)
        if ready is None:
            break
        event = pending.pop(ready)
        table = w.qa if event.verify == "qa" else s.tables["vod"]
        report = dict(
            type=ready,
            source=event.source,
            message_id=ready,
            origin="community",
            confidence=1,
            key=event.record,
            content=table[event.record],
        )
        w, _, _ = runtime.step(s, w, dict(op="report", event=report))
    for message, key in reports:
        event = s.events[key]
        if runtime.allowed(s, w, key):
            report = dict(
                type=key,
                source=event.source,
                message_id=str(message),
                origin="community",
                confidence=1,
            )
            w, _, _ = runtime.step(s, w, dict(op="report", event=report))
    choice = "bind_" + name
    bind = runtime.available(s, w, s.beats[w.node].choices[choice])
    points = w.values[actor.score]
    tier = runtime.tier(s, w, name)
    credits = tuple(w.counts)
    if not bind:
        return Cooperation(points, tier, False, False, credits)
    # Run the original pact and act transition on this temporary projection.
    # The resulting exit flag is only consumed after a real pledge and signal.
    w, _, _ = runtime.step(s, w, dict(op="choice", name=choice))
    runtime.enter(s, w, "lock0")
    w.node = "called"
    return Cooperation(
        points, tier, name in w.bound, runtime.allowed(s, w, "exit_" + name), credits
    )


def renewed_offers(events):
    """One new approach after a read refusal and a newly available source."""
    refused, renewed = set(), set()
    known = set()
    for event in events:
        if "newcomer" not in event["seen"]:
            continue
        who, target = event["actor"], event["target"]
        if event.get("decline") and target == "newcomer":
            refused.add(who)
        elif who == "newcomer" and event.get("pact"):
            refused.discard(target)
            renewed.discard(target)
        elif who == "newcomer" and event.get("clip") and target in refused:
            renewed.add(target)
        elif who == "momo" and event["kind"] == "reply":
            proof = admissions([event]).keys() - known
            if proof:
                known.update(proof)
                renewed.update(refused)
    return renewed
