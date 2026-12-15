"""Finite quotient of the runtime. Presentation-only insertions can always drain."""

from collections import deque, defaultdict
from .context import build
from . import factors
from .runtime import allowed, available, initial, matches, read, step
from .validate import require, targets, validate, in_scope


def live_keys(s):
    shared = set()
    for name, actor in s.actors.items():
        shared.add("tier:" + name)
        for card in actor.cards:
            shared.update(card.when)
    for f in s.facts.values():
        shared.update(f.when)
    direct = {}
    live = {}
    for key, n in s.beats.items():
        keys = shared.copy()
        for edge in n.choices.values():
            keys.update(edge.when)
            keys.update(edge.requires)
        for r in n.routes:
            keys.update(r.when or {})
        for x in n.examples:
            keys.update(x.when)
        direct[key] = keys.copy()
        if not n.routes or n.goals or n.wait:
            for k, e in s.events.items():
                if not in_scope(n, k, e):
                    continue
                direct[key].update(e.when)
                keys.update(e.when)
                if e.points:
                    if e.once:
                        keys.add("count:" + k)
                    if e.score:
                        keys.add(e.score)
                    else:
                        keys.update(s.actors[a].score for a in s.affected[e.affected])
        live[key] = keys
    # Backward fixed point also handles cycles and shortcuts across acts.
    changed = True
    while changed:
        changed = False
        for key, n in reversed(list(s.beats.items())):
            before = len(live[key])
            for dest in targets(n):
                live[key].update(
                    k
                    for k in live[dest]
                    if n.act == s.beats[dest].act
                    or k not in s.variables
                    or not s.variables[k].reset
                )
            changed |= len(live[key]) != before
    plans = {}
    for key, n in s.beats.items():
        reads = direct[key]
        for dest in targets(n):
            if dest != key:
                reads.update(live[dest])
        plans[key] = factors.plan(s, key, reads)
    return {k: sorted(v) for k, v in live.items()}, plans


def event_input(s, key, serial):
    return dict(
        type=key,
        source=s.events[key].source,
        origin=str(serial),
        message_id=str(serial),
        confidence=1,
    )


def inputs(s, w, serial, exits_only=False):
    n = s.beats[w.node]
    if w.away:
        for t in (0, n.leave.seconds + 1):
            yield dict(op="return", elapsed=t)
        return
    for key, edge in n.choices.items():
        if available(s, w, edge):
            yield dict(op="choice", name=key)
    if n.timeout:
        yield dict(op="timeout", elapsed=n.timeout.seconds)
    if exits_only:
        return
    if n.leave:
        yield dict(op="leave")
    if n.wait == "action_settled":
        yield dict(op="action_settled", name=n.method)
    for i, x in enumerate(n.examples):
        if x.qa and matches(s, w, x.when):
            yield dict(op="display", index=i)
    for key, e in s.events.items():
        if e.crisis or not allowed(s, w, key):
            continue
        event = event_input(s, key, serial)
        if e.verify:
            table = w.qa if e.verify == "qa" else s.tables[e.verify]
            record = e.record or next(iter(table), None)
            if record not in table:
                continue
            event.update(key=record, content=table[record])
        yield dict(op="report", event=event)


def representatives(s, w, history, groups, stats):
    if not groups:
        yield w, history
        return
    for actions in factors.combinations(s, w, groups, stats):
        dest = w
        trail = history.copy()
        for op, key in actions:
            cmd = (
                dict(op=op, name=key)
                if op == "choice"
                else dict(op=op, event=event_input(s, key, len(trail)))
            )
            dest, _, _ = step(s, dest, cmd)
            trail.append(cmd)
        yield dest, trail


def check(s):
    validate(s)
    live, plans = live_keys(s)
    stats = dict(local_states=0, products=0)
    transitions = 0
    unlocks = {f.at for f in s.facts.values() if f.at}

    def signature(w):
        return (
            w.node,
            w.away,
            tuple(read(s, w, k) for k in live[w.node]),
            frozenset(w.visited & unlocks),
            frozenset(w.bound),
            frozenset(w.broken),
            tuple(sorted(w.qa.items())),
        )

    start, path = initial(s)
    todo = deque([(start, [])])
    seen = {signature(start)}
    witnesses = {k: [] for k in path}
    stable = set()
    choices = set()
    endings = set()
    parents = defaultdict(set)
    viable = set()
    while todo:
        w, history = todo.popleft()
        source = signature(w)
        n = s.beats[w.node]
        if w.node not in stable:
            witnesses[w.node] = history
            stable.add(w.node)
        groups = plans[w.node]
        for w, history in representatives(s, w, history, groups, stats):
            for a, actor in s.actors.items():
                for ch in actor.channels:
                    build(s, w, a, ch)
            if n.ending:
                endings.add(w.node)
                viable.add(source)
                continue
            moves = list(inputs(s, w, len(history), bool(groups)))
            require(moves, f"dead end {w.node}")
            for cmd in moves:
                if cmd["op"] == "choice":
                    choices.add((w.node, cmd["name"]))
                    if groups and n.choices[cmd["name"]].to == w.node:
                        continue  # included in the local closure
                transitions += 1
                require(
                    transitions <= 200000 and len(seen) <= 50000,
                    "超出抽象能力：联合穷举预算耗尽",
                )
                dest, passed, _ = step(s, w, cmd)
                trail = history + [cmd]
                for k in passed:
                    witnesses.setdefault(k, trail)
                while dest.active and dest.active[0] in ("insert", "draining"):
                    finish = dict(op="finish", name=dest.active[1])
                    dest, _, _ = step(s, dest, finish)
                    trail = trail + [finish]
                key = signature(dest)
                parents[key].add(source)
                if key not in seen:
                    seen.add(key)
                    todo.append((dest, trail))
    # A self-loop, a repeatable display or a report alone is not a way out.
    frontier = list(viable)
    while frontier:
        for parent in parents[frontier.pop()] - viable:
            viable.add(parent)
            frontier.append(parent)
    if seen - viable:
        raise ValueError(
            f"no path to ending from {sorted({k[0] for k in seen - viable})}"
        )
    return dict(
        states=len(seen) + sum(stats.values()),
        graph_states=len(seen),
        **stats,
        unreachable=sorted(s.beats.keys() - witnesses.keys()),
        unreachable_choices=sorted(
            [k, c]
            for k, n in s.beats.items()
            for c in n.choices
            if (k, c) not in choices
        ),
        endings=sorted(endings),
        witnesses=witnesses,
        transient=sorted(witnesses.keys() - stable),
    )
