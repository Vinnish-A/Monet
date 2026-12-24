"""One deterministic reducer for play, replay and exploration."""

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Literal

from pydantic import Field

from .summary import capture
from .schema import ID, Model, Text
from .validate import cap, require, in_scope


class Report(Model):
    type: ID
    message_id: ID
    source: ID
    origin: ID
    confidence: float = Field(gt=0, le=1)
    key: ID | None = None
    content: Text | None = None
    cut: bool = False  # the action on is only idling: its reaction need not wait for it


class Command(Model):
    op: Literal[
        "choice",
        "report",
        "timeout",
        "action_settled",
        "finish",
        "leave",
        "return",
        "fault",
        "display",
    ]
    name: ID | None = None
    elapsed: int | None = Field(default=None, ge=0)
    event: Report | None = None
    index: int | None = Field(default=None, ge=0)

    def check(self):
        fields = {
            "choice": {"name"},
            "report": {"event"},
            "timeout": {"elapsed"},
            "action_settled": {"name"},
            "finish": {"name"},
            "leave": set(),
            "return": {"elapsed"},
            "fault": {"name"},
            "display": {"index"},
        }
        require(
            {k for k, v in self if v is not None} == fields[self.op] | {"op"},
            "bad command",
        )
        return self


@dataclass
class State:
    node: str
    values: dict
    visited: set = field(default_factory=set)
    known: set = field(default_factory=set)
    counts: dict = field(default_factory=dict)
    bound: set = field(default_factory=set)
    broken: dict = field(default_factory=dict)
    seen: set = field(default_factory=set)
    qa: dict = field(default_factory=dict)
    active: tuple | None = None
    suspended: tuple | None = None
    pending: list = field(default_factory=list)
    away: bool = False
    out: str | None = None  # why she is throwing, or has thrown, the player out
    kicks: dict = field(default_factory=dict)
    returned: bool = False
    snapshot: dict | None = None
    faults: list = field(default_factory=list)
    summaries: dict = field(default_factory=dict)
    order: list = field(default_factory=list)


def tier(s, w, key):
    if key in w.broken:
        return "broken"
    a = s.actors[key]
    return next(
        (b.tier for b in reversed(a.bands) if w.values[a.score] >= b.minimum), "base"
    )


def read(s, w, key):
    if key == "node":
        return w.node
    if key == "returned":
        return int(w.returned)
    kind, _, name = key.partition(":")
    if not _:
        return w.values[key]
    if kind in ("summary", "rank"):
        act, field_name = name.split(":", 1)
        result = w.summaries.get(act)
        if result is None:
            return None
        if kind == "summary":
            return result["fields"][field_name]
        order = result["order"]
        return order.index(field_name) + 1 if field_name in order else 0
    if kind == "known":
        return int(name in w.known)
    if kind == "tier":
        return tier(s, w, name)
    if kind == "pact":
        return int(name in w.bound)
    if kind == "count":
        return min(cap(s.events[name]), w.counts.get(name, 0))
    if kind == "kicked":
        return min(len(s.kick.grace), w.kicks.get(name, 0))
    raise ValueError(key)


def matches(s, w, guard):
    return all(read(s, w, k) in values for k, values in guard.items())


def unlocked(s, w, key):
    f = s.facts[key]
    return (not f.at or f.at in w.visited) and matches(s, w, f.when)


def route(s, w, crossings):
    for r in s.beats[w.node].routes:
        if r.when is None or matches(s, w, r.when):
            w.values.update(r.set)
            for key, points in r.award.items():
                adjust(s, w, key, points, w.node, crossings)
            return r.to
    raise ValueError(f"no route at {w.node}")


def available(s, w, edge):
    if not matches(s, w, edge.when) or not all(
        any(matches(s, w, g) for g in group) for group in edge.each
    ):
        return False
    if not edge.bind:
        return True
    a = s.actors[edge.bind]
    return edge.bind not in w.bound | w.broken.keys() and w.values[a.score] >= a.pact


def score(s, w, key, e, crossings):
    if not e.points or (e.once and w.counts[key] > 1):
        return
    scores = (
        {e.score}
        if e.score
        else {
            s.actors[a].score
            for a in s.affected[e.affected]
            if matches(s, w, s.actors[a].score_when)
        }
    )
    for score_id in sorted(scores):
        adjust(s, w, score_id, e.points, key, crossings)


def adjust(s, w, score_id, points, key, crossings):
    domain = s.variables[score_id].domain
    old = w.values[score_id]
    new = max(domain[0], min(domain[-1], old + points))
    w.values[score_id] = new
    for name, a in sorted(s.actors.items()):
        if a.score != score_id:
            continue
        for b in a.bands:
            if min(old, new) < b.minimum <= max(old, new):
                crossings.append([name, b.tier, "up" if new > old else "down"])
                if new > old:
                    w.known.update(b.unlock)
        if name in w.bound and new < a.pact:
            w.bound.remove(name)
            w.broken[name] = {"reason": key, "from": old, "to": new}


def reaction(s, w, kind):
    row = s.events[kind].reactions.get(s.beats[w.node].act)
    if row:
        return ("insert", row[min(w.counts[kind], len(row)) - 1])


def climb(s, w, key):
    """Kinds of one offence share a ladder. Returns the event whose reaction is due, if any."""
    e = s.events[key]
    top = e.climbs or key
    kicked = s.kick and w.kicks.get(s.kick.causes.get(top))
    if w.counts[key] == 1 and s.beats[w.node].act in e.spare and not kicked:
        return None
    if e.climbs:
        w.counts[top] = w.counts.get(top, 0) + 1
    w.counts[top] = max(e.floor, w.counts[top])
    return top


def perform(s, w, kind):
    w.active = reaction(s, w, kind)
    if s.kick and w.active == ("insert", s.kick.insert):
        w.out = s.kick.causes[kind]
    return w.active


def queued(s, w):
    while w.pending:
        if perform(s, w, w.pending.pop(0)):
            return True


def pump(s, w):
    n = s.beats[w.node]
    if w.active or (w.away and w.out):
        return
    if n.critical:
        if n.wait == "action_settled":
            w.active = ("action", n.method)
        return
    if queued(s, w):
        return
    if n.wait == "action_settled":
        w.active = ("action", n.method)


def enter(s, w, target, *, checking=False, crossings=None):
    if crossings is None:
        crossings = []
    path = []
    while True:
        require(target not in path, f"automatic cycle {target}")
        previous = s.beats[w.node].act
        if previous != s.beats[target].act:
            if previous in s.summaries and not checking:
                capture(s, w, previous, final=True)
            w.values.update({k: v.initial for k, v in s.variables.items() if v.reset})
        w.node = target
        w.visited.add(target)
        path.append(target)
        n = s.beats[target]
        if n.act in s.summaries:
            if checking:
                return path
            capture(s, w, n.act)
        if n.snapshot:
            w.snapshot = {
                a: matches(s, w, actor.online) for a, actor in s.actors.items()
            }
        if n.goals and all(unlocked(s, w, f) for f in n.goals):
            w.known.update(n.goals)
        elif n.wait or n.goals or not n.routes:
            break
        target = route(s, w, crossings)
    pump(s, w)
    ensure_exit(s, w)
    return path


def ensure_exit(s, w):
    n = s.beats[w.node]
    require(
        n.ending
        or w.away
        or any(x.qa and matches(s, w, x.when) for x in n.examples)
        or n.timeout
        or n.leave
        or n.wait == "action_settled"
        or any(available(s, w, e) for e in n.choices.values())
        or any(not s.events[k].crisis and allowed(s, w, k) for k in s.events),
        f"dead end {w.node}",
    )


def initial(s, *, checking=False):
    w = State(s.entry, {k: v.initial for k, v in s.variables.items()})
    return w, enter(s, w, s.entry, checking=checking)


def allowed(s, w, key):
    e = s.events[key]
    if e.crisis:
        return True
    if w.away or (w.active and w.active[0] == "crisis"):
        return False
    if e.verify == "qa" and (not w.qa or (e.record and e.record not in w.qa)):
        return False
    return in_scope(s.beats[w.node], key, e) and matches(s, w, e.when)


def vocabulary(s, w):
    return [
        dict(type=k, source=e.source, verify=bool(e.verify))
        for k, e in s.events.items()
        if allowed(s, w, k)
    ]


def verify(s, w, r, e):
    if not e.verify:
        require(r.key is None and r.content is None, "unexpected evidence")
        return
    table = w.qa if e.verify == "qa" else s.tables[e.verify]
    require(
        r.key in table
        and table[r.key] == r.content
        and (not e.record or e.record == r.key),
        "unverified evidence",
    )


def grace(s, w):
    n = s.beats[w.node]
    if n.ending:
        return None
    if w.away and w.out:
        return s.kick.grace[sum(w.kicks.values()) - 1]
    if n.leave:
        return n.leave.seconds
    if s.disconnect:
        policy = s.disconnect
        return policy.reduced if w.counts.get(policy.counter) else policy.seconds


def kicking(s, w):
    """The cause, while the performance that throws the player out is on."""
    if s.kick and w.active:
        if w.active[0] == "action":
            return s.kick.beats.get(w.node)
        if w.active[1] == s.kick.insert:
            return w.out


def throw(s, w, cause):
    """The door shuts behind the player. Past the last grace she is already there."""
    w.active, w.suspended, w.out = w.suspended, None, cause
    w.pending = [k for k in w.pending if k not in s.kick.causes]
    w.kicks[cause] = w.kicks.get(cause, 0) + 1
    if sum(w.kicks.values()) > len(s.kick.grace):
        w.active = None
        return s.kick.to
    w.away = True


def step(s, state, command, *, checking=False):
    c = Command.model_validate(command).check()
    w = deepcopy(state)
    n = s.beats[w.node]
    op = c.op
    target = None
    crossings = []
    path = []
    crisis = w.active and w.active[0] == "crisis"
    if op == "report":
        r = c.event
        require(r.type in s.events, "unknown event")
        e = s.events[r.type]
        require(e.source == r.source, "source mismatch")
        identity = (r.message_id, r.type)
        if identity in w.seen:
            return state, [], []
        require(allowed(s, w, r.type), "event unavailable")
        verify(s, w, r, e)
        if e.crisis:
            if not crisis:
                w.suspended = w.active
                w.active = ("crisis", e.crisis)
            w.seen.add(identity)
            return w, [], []
    require(not crisis or op in ("finish", "fault"), "safety pause")
    require(
        not w.away or op in ("return", "fault") or (crisis and op == "finish"), "away"
    )
    if op == "choice":
        edge = n.choices.get(c.name)
        require(edge and available(s, w, edge), "unavailable choice")
        if matches(s, w, edge.requires):
            w.values.update(edge.set)
            w.known.update(edge.known)
            if edge.bind:
                w.bound.add(edge.bind)
            target = edge.to
        else:
            target = edge.failure
    elif op == "timeout":
        require(n.timeout and c.elapsed >= n.timeout.seconds, "premature timeout")
        target = n.timeout.to
    elif op == "report":
        key = r.type
        w.seen.add(identity)
        w.counts[key] = w.counts.get(key, 0) + 1
        top = climb(s, w, key)
        w.values.update(e.set)
        if e.meter:
            m = e.meter
            previous = w.values[m.key]
            w.values[m.key] = max(
                0, min(s.variables[m.key].domain[-1], previous + m.delta)
            )
            if previous and not w.values[m.key]:
                w.values.update(m.empty)
        w.known.update(e.known)
        score(s, w, key, e, crossings)
        # Keep counting while an insert plays. Only a different reaction needs a slot.
        if top and top not in w.pending and (next_insert := reaction(s, w, top)):
            if (e.urgent or r.cut) and not n.critical and (not w.active or w.active[0] == "action"):
                w.suspended = w.active
                perform(s, w, top)
            elif next_insert != w.active:
                w.pending.append(top)
        if n.wait == key or (
            n.goals
            and n.wait != "action_settled"
            and all(unlocked(s, w, f) for f in n.goals)
        ):
            if all(unlocked(s, w, f) for f in n.goals):
                w.known.update(n.goals)
            target = route(s, w, crossings)
    elif op == "action_settled":
        require(w.active == ("action", c.name), "wrong action")
        if cause := kicking(s, w):
            target = throw(s, w, cause)
        else:
            w.active = None
            target = route(s, w, crossings)
    elif op == "finish":
        require(
            w.active and w.active[0] != "action" and w.active[1] == c.name,
            "wrong performance",
        )
        if cause := kicking(s, w):
            target = throw(s, w, cause)
        elif crisis or not w.suspended or not queued(s, w):  # an action picks up after what is queued
            w.active, w.suspended = w.suspended, None
    elif op == "leave":
        if cause := kicking(s, w):  # closing the page does not get around it
            target = throw(s, w, cause)
        else:
            require(grace(s, w), "no grace policy")
            w.away = True
    elif op == "return":
        require(w.away, "not away")
        limit = grace(s, w)
        w.away = False
        if w.out:
            if c.elapsed > limit:
                w.active, target = None, s.kick.to
            else:
                times = w.kicks[w.out]
                if counts := s.kick.resume.get(w.out):
                    w.counts[w.out] = counts[min(times, len(counts)) - 1]
                w.out = None
                if w.node in s.kick.beats:
                    target = route(s, w, crossings)
        elif c.elapsed <= limit:
            w.returned = True
            if not n.leave:
                k = s.disconnect.counter
                w.counts[k] = w.counts.get(k, 0) + 1
        else:
            target = (n.leave or s.disconnect).to
            if w.active and w.active[0] == "action":
                w.active = ("draining", w.active[1])
    elif op == "fault":
        w.faults.append({"node": w.node, "error": c.name, "fallback": n.fallback})
    elif op == "display":
        require(c.index < len(n.examples), "bad example")
        x = n.examples[c.index]
        require(x.qa and matches(s, w, x.when), "invalid QA")
        w.qa[x.qa] = x.text
    if (
        op == "return"
        and not target
        and n.goals
        and n.wait != "action_settled"
        and all(unlocked(s, w, f) for f in n.goals)
    ):
        w.known.update(n.goals)
        target = route(s, w, crossings)
    if target is not None:
        path = enter(s, w, target, checking=checking, crossings=crossings)
    else:
        if n.act in s.summaries:
            capture(s, w, n.act)
        pump(s, w)
        ensure_exit(s, w)
    return w, path, crossings
