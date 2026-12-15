"""Finite quotient of the runtime. Presentation-only insertions can always drain."""

from collections import deque, defaultdict
from .context import build
from . import summary
from .schema import canonical
from .runtime import allowed, available, initial, matches, read, step
from .validate import require, targets, validate, in_scope


def live_keys(s):
    shared = set()
    for name, actor in s.actors.items():
        shared.add("tier:" + name)

    for act, spec in s.summaries.items():
        for field, src in spec.fields.items():
            if src.startswith("tier:"):
                shared.add(f"summary:{act}:{field}")
    for f in s.facts.values():
        shared.update(f.when)
    live = {}
    for key, n in s.beats.items():
        if n.act in s.summaries:
            # Internal choices are exercised by proofs, not enumerated from this boundary.
            live[key] = set(s.summaries[n.act].carry)
            continue
        keys = shared.copy()
        for a in s.actors.values():
            for card in a.cards:
                if key in card.when.get("node", [key]):
                    keys.update(card.when)
        for edge in n.choices.values():
            keys.update(edge.when)
            keys.update(edge.requires)
        for r in n.routes:
            keys.update(r.when or {})
            keys.update(r.award)
        for x in n.examples:
            keys.update(x.when)
        if not n.routes or n.goals or n.wait:
            for k, e in s.events.items():
                if not in_scope(n, k, e):
                    continue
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
            if n.act in s.summaries:
                continue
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
    return {k: sorted(v) for k, v in live.items()}


def event_input(s, key, serial):
    return dict(
        type=key,
        source=s.events[key].source,
        origin=str(serial),
        message_id=str(serial),
        confidence=1,
    )


def inputs(s, w, serial):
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


def check(s):
    validate(s)
    live = live_keys(s)
    unlocks = {f.at for f in s.facts.values() if f.at}
    skipped = {k for k, n in s.beats.items() if n.act in s.summaries}
    witnesses = {}
    coverage = {}
    results = {}
    todo = deque()
    seen = set()
    reached = set()
    stable = set()
    choices = set()
    endings = set()
    parents = defaultdict(set)
    viable = set()

    def signature(w, real):
        return (
            w.node,
            real and w.node not in skipped,
            w.away,
            tuple(read(s, w, k) for k in live[w.node]),
            frozenset(w.visited & unlocks),
            frozenset(w.bound),
            frozenset(w.broken),
            tuple(sorted(w.qa.items())),
        )

    def enqueue(w, path, history, parent=None):
        reached.update(path)
        if history is not None:
            for k in path:
                witnesses.setdefault(k, history)
        key = signature(w, history is not None)
        if parent is not None:
            parents[key].add(parent)
        if key not in seen:
            require(
                len(seen) < 50000,
                "超出抽象能力：图状态超过 50000，请考虑登记幕间结果单",
            )
            seen.add(key)
            todo.append((key, w, history))

    start, path = initial(s, checking=True)
    enqueue(start, path, [])
    for act in s.summaries:
        proofs, sessions = summary.verify_proofs(s, act, witnesses)
        rows = []
        info = dict(proven=[], unproven=[], entries=0, starts=0)
        for result in summary.combinations(s, act):
            rows.append(result)
            names = proofs.get(canonical(result))
            if names:
                info["proven"].append(dict(result=result, routes=names))
            else:
                info["unproven"].append(result)
        require(rows, f"empty summary {act}")
        coverage[act] = info
        results[act] = rows
        for w, history in sessions:
            enqueue(w, [w.node], history)

    while todo:
        source, w, history = todo.popleft()
        n = s.beats[w.node]
        if history is not None and w.node not in stable:
            witnesses[w.node] = history
            stable.add(w.node)
        if n.act in results:
            coverage[n.act]["entries"] += 1
            coverage[n.act]["starts"] += len(results[n.act])
            for result in results[n.act]:
                dest, passed = summary.seed(s, w, n.act, result)
                enqueue(dest, passed, None, source)
            continue
        tiers = {}
        if history is None:
            # A hypothetical crossing has no private scores to select cards with.
            for act, result in w.summaries.items():
                for field, src in s.summaries[act].fields.items():
                    if src.startswith("tier:"):
                        tiers[src[5:]] = result["fields"][field]
        for a, actor in s.actors.items():
            for ch in actor.channels:
                build(s, w, a, ch, summary_tier=tiers.get(a))
        if n.ending:
            endings.add(w.node)
            viable.add(source)
            continue
        serial = len(history or [])
        while any(mid == str(serial) for mid, _ in w.seen):
            serial += 1
        moves = list(inputs(s, w, serial))
        require(moves, f"dead end {w.node}")
        for cmd in moves:
            if cmd["op"] == "choice":
                choices.add((w.node, cmd["name"]))
            dest, passed, _ = step(s, w, cmd, checking=True)
            trail = None if history is None else history + [cmd]
            while dest.active and dest.active[0] in ("insert", "draining"):
                finish = dict(op="finish", name=dest.active[1])
                dest, _, _ = step(s, dest, finish, checking=True)
                if trail is not None:
                    trail.append(finish)
            enqueue(dest, passed, trail, source)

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
        states=len(seen),
        summaries=coverage,
        skipped=sorted(skipped),
        unreachable=sorted(s.beats.keys() - reached - skipped - witnesses.keys()),
        unreachable_choices=sorted(
            [k, c]
            for k, n in s.beats.items()
            if k not in skipped
            for c in n.choices
            if (k, c) not in choices
        ),
        endings=sorted(endings),
        proven_endings=sorted(endings & witnesses.keys()),
        witnesses=witnesses,
        unproven_nodes=sorted(reached - witnesses.keys() - skipped),
        transient=sorted(witnesses.keys() - stable - skipped),
    )
