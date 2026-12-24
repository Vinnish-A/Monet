from itertools import combinations
from math import prod


def require(ok, message):
    if not ok:
        raise ValueError(message)


def targets(beat):
    for choice in beat.choices.values():
        yield choice.to
        if choice.failure:
            yield choice.failure
    for route in beat.routes:
        yield route.to
    for deadline in (beat.timeout, beat.leave):
        if deadline:
            yield deadline.to


def domains(s):
    result = {k: v.domain for k, v in s.variables.items()}
    result["node"] = list(s.beats)
    result["returned"] = [0, 1]
    for key in s.facts:
        result["known:" + key] = [0, 1]
    for key, actor in s.actors.items():
        result["tier:" + key] = ["base", "broken"] + [b.tier for b in actor.bands]
        result["pact:" + key] = [0, 1]
    for key, event in s.events.items():
        result["count:" + key] = range(cap(event) + 1)
    if s.kick:
        for cause in {*s.kick.causes.values(), *s.kick.beats.values()}:
            result["kicked:" + cause] = range(len(s.kick.grace) + 1)
    for act, spec in s.summaries.items():
        require(":" not in act, "invalid summary act")
        for field, source in spec.fields.items():
            require(
                source in result
                and source != "node"
                and not source.startswith(("summary:", "rank:")),
                f"bad summary source {source}",
            )
            result[f"summary:{act}:{field}"] = result[source]
        for a in spec.departed:
            result[f"rank:{act}:{a}"] = range(len(spec.departed) + 1)
    return result


def cap(event):
    return max([event.count_limit] + [len(row) for row in event.reactions.values()])


def disjoint(a, b):
    return any(set(a[k]).isdisjoint(b[k]) for k in a.keys() & b.keys())


def in_scope(n, key, event):
    if event.crisis:
        return True
    if n.ending:
        return False
    if event.scope == "local":
        return key in n.events
    return event.scope == "global" or n.act in event.scope


def validate(s):
    require(s.entry in s.beats, "missing entry")
    require("action_settled" not in s.events, "reserved event")
    d = domains(s)
    scores = {a.score for a in s.actors.values() if a.score}
    scores.update(e.score for e in s.events.values() if e.score)

    def refs(names, table):
        missing = set(names) - set(table)
        require(not missing, f"unknown references {missing}")

    def guard(g):
        for key, values in g.items():
            require(
                key in d
                and set(values) <= set(d[key])
                and len(values) == len(set(values)),
                f"bad guard {key}",
            )

    def effects(e):
        guard(e.when)
        refs(e.known, s.facts)
        writes(e.set)

    def writes(values):
        for key, value in values.items():
            require(
                key in s.variables and key not in scores and value in d[key],
                f"bad write {key}",
            )

    for key, v in s.variables.items():
        require(
            key not in ("node", "returned")
            and ":" not in key
            and len(set(v.domain)) == len(v.domain)
            and v.initial in v.domain,
            f"bad domain {key}",
        )
    if s.disconnect:
        require(
            s.disconnect.to in s.beats and s.beats[s.disconnect.to].ending,
            "disconnect must end",
        )
        refs([s.disconnect.counter], s.events)
    if s.kick:
        refs([s.kick.to, *s.kick.beats], s.beats)
        refs([*s.kick.causes, *s.kick.resume], s.events)
        require(s.beats[s.kick.to].ending, "a kick must end")
        require(
            all(s.beats[k].wait == "action_settled" for k in s.kick.beats),
            "a kick needs its performance",
        )
        require(
            {k for k, e in s.events.items() for row in e.reactions.values() if s.kick.insert in row}
            == set(s.kick.causes),
            "a kick needs a cause",
        )
    refs(scores, s.variables)
    for key in scores:
        values = d[key]
        require(
            all(type(x) is int for x in values)
            and values == sorted(values)
            and values[-1] - values[0] + 1 == len(values)
            and not s.variables[key].reset,
            f"bad score {key}",
        )
    for f in s.facts.values():
        require(f.at is None or f.at in s.beats, "unknown unlock")
        guard(f.when)
    private = [a.private for a in s.actors.values() if a.private]
    require(len(private) == len(set(private)), "duplicate private channel")
    for key, a in s.actors.items():
        require(
            not (set(a.channels + a.observe) & (set(private) - {a.private})),
            "foreign private channel",
        )
        guard(a.online)
        guard(a.score_when)
        require(
            a.channels and len(set(a.channels)) == len(a.channels), "invalid channels"
        )
        require(a.private is None or a.private in a.channels, "hidden private channel")
        tiers = d["tier:" + key]
        require("*" not in tiers and len(set(tiers)) == len(tiers), "duplicate tier")
        levels = [b.minimum for b in a.bands]
        require(levels == sorted(set(levels)) and (not levels or a.score), "bad bands")
        if a.pact is not None:
            require(a.pact in levels, "bad pact threshold")
        for b in a.bands:
            refs(b.unlock, s.facts)
        for c in a.cards:
            guard(c.when)
            names = c.knows + c.may_hint + c.must_not
            refs(names, s.facts)
            require(
                len(set(names)) == len(names) and c.tier in [*tiers, "*"], "bad card"
            )
        for x, y in combinations(a.cards, 2):
            require(
                (x.tier != y.tier and "*" not in (x.tier, y.tier))
                or disjoint(x.when, y.when),
                "overlapping cards",
            )
    for group in s.affected.values():
        refs(group, s.actors)
        require(all(s.actors[a].score for a in group), "unscored actor")
    for name, e in s.events.items():
        effects(e)
        if e.meter:
            key = e.meter.key
            refs([key], s.variables)
            require(
                key not in scores
                and d[key] == list(range(len(d[key])))
                and not e.crisis,
                "bad meter",
            )
            writes(e.meter.empty)
        if isinstance(e.scope, list):
            refs(e.scope, {n.act for n in s.beats.values()})
        require(not e.record or e.verify, "record needs verification")
        require(
            (bool(e.score) + bool(e.affected)) == int(bool(e.points)),
            f"bad evidence {name}",
        )
        require(not e.affected or e.affected in s.affected, "unknown mapping")
        require(
            not e.verify or e.verify == "qa" or s.tables.get(e.verify), "unknown table"
        )
        if e.record:
            records = (
                {x.qa for n in s.beats.values() for x in n.examples}
                if e.verify == "qa"
                else s.tables[e.verify]
            )
            require(e.record in records, "unknown record")
        refs([*e.reactions, *e.spare], {n.act for n in s.beats.values()})
        if e.climbs:
            refs([e.climbs], s.events)
            require(not e.reactions and not s.events[e.climbs].climbs, f"bad ladder {name}")
        require(
            not e.crisis
            or not (e.reactions or e.points or e.known or e.set or e.verify or e.when),
            "crisis must be independent",
        )
    for key, n in s.beats.items():
        refs(targets(n), s.beats)
        refs(n.events, s.events)
        refs(n.goals, s.facts)
        if n.ending:
            require(
                not (
                    n.choices
                    or n.routes
                    or n.events
                    or n.wait
                    or n.goals
                    or n.timeout
                    or n.leave
                ),
                f"outgoing ending {key}",
            )
        else:
            require(n.choices or n.routes or n.timeout, f"no exit {key}")
        require(not n.goals or n.routes, "goals need continuation")
        require(not n.wait or n.routes, "wait needs continuation")
        require(
            not n.critical or n.wait == "action_settled" or n.timeout,
            "critical needs action or timed wait",
        )
        if n.wait == "action_settled":
            require(
                n.method and not n.choices and not n.timeout,
                "action needs exclusive completion",
            )
        elif n.wait:
            require(
                n.wait in s.events
                and in_scope(n, n.wait, s.events[n.wait])
                and not s.events[n.wait].crisis,
                "unknown wait",
            )
        for edge in n.choices.values():
            effects(edge)
            guard(edge.requires)
            for group in edge.each:
                for option in group:
                    guard(option)
            require(bool(edge.requires) == bool(edge.failure), "shortcut needs failure")
            if edge.bind:
                require(
                    edge.bind in s.actors and s.actors[edge.bind].pact is not None,
                    "invalid pact",
                )
        for r in n.routes:
            writes(r.set)
            refs(r.award, scores)
        if n.routes:
            require(
                n.wait
                or n.goals
                or not (n.choices or n.timeout or n.events or n.leave),
                "automatic node cannot accept inputs",
            )
            require(
                n.routes[-1].when is None and all(r.when for r in n.routes[:-1]),
                f"missing final else {key}",
            )
            guards = [r.when for r in n.routes[:-1]]
            for g in guards:
                guard(g)
            # Each conjunction is a rectangle in the finite product domain.
            for x, y in combinations(guards, 2):
                require(disjoint(x, y), f"overlap {key}")
            axes = set().union(*guards)
            covered = sum(prod(len(g.get(k, d[k])) for k in axes) for g in guards)
            require(covered < prod(len(d[k]) for k in axes), f"unreachable else {key}")
        for x in n.examples:
            guard(x.when)
            refs(x.facts, s.facts)
            require(
                x.actor in s.actors and x.channel in s.actors[x.actor].channels,
                "invisible example",
            )
            require(not x.qa or x.mode != "reference", "qa needs checked facts")
        for actor, channels in n.required.items():
            for ch in channels:
                require(
                    any(x.actor == actor and x.channel == ch for x in n.examples),
                    f"missing example {key}/{actor}/{ch}",
                )
    validate_summaries(s, d, scores)
    return s


def downstream_reads(s, key):
    """All guards usable at this node, including indirect fact/card reads."""
    n = s.beats[key]
    facts = set(n.goals)
    for edge in n.choices.values():
        yield from edge.when
        yield from edge.requires
        for group in edge.each:
            for option in group:
                yield from option
        if edge.bind:
            yield s.actors[edge.bind].score
    for r in n.routes:
        yield from r.when or {}
    for name, event in s.events.items():
        if in_scope(n, name, event):
            yield from event.when
            if event.affected:
                for a in s.affected[event.affected]:
                    yield from s.actors[a].score_when
    for x in n.examples:
        yield from x.when
        facts.update(x.facts)
    for a in s.actors.values():
        if n.snapshot:
            yield from a.online
        for c in a.cards:
            if key in c.when.get("node", [key]):
                yield from c.when
                facts.update(c.knows + c.may_hint)
    for f in facts:
        yield from s.facts[f].when
        if s.facts[f].at:
            yield "visited:" + s.facts[f].at


def reachable(s, start, stop=()):
    seen = set()
    todo = [start]
    while todo:
        key = todo.pop()
        if key not in seen and key not in stop:
            seen.add(key)
            todo.extend(targets(s.beats[key]))
    return seen


def validate_summaries(s, d, scores):
    for act, spec in s.summaries.items():
        nodes = {k for k, n in s.beats.items() if n.act == act}
        exits = {
            dest for k in nodes for dest in targets(s.beats[k]) if dest not in nodes
        }
        require(
            exits == {spec.to} and not any(s.beats[k].ending for k in nodes),
            f"summary {act} needs one exit",
        )
        after = reachable(s, spec.to)
        require(not nodes & after, f"summary re-entry {act}")
        require(not (set(spec.fields.values()) & scores), f"raw score in summary {act}")
        require(set(spec.departed) <= s.actors.keys(), "unknown departing actor")
        require(
            len(set(spec.fields.values())) == len(spec.fields),
            "duplicate summary source",
        )
        for g in [*spec.departed.values(), *spec.exclude]:
            require(g, "empty summary guard")
            for field, values in g.items():
                require(
                    field in spec.fields and set(values) <= set(d[spec.fields[field]]),
                    f"bad summary guard {field}",
                )
        changed = set()
        for k in nodes:
            n = s.beats[k]
            for edge in n.choices.values():
                changed.update(edge.set)
                changed.update("known:" + f for f in edge.known)
                if edge.bind:
                    changed.add("pact:" + edge.bind)
            for r in n.routes:
                changed.update(r.set)
                changed.update(r.award)
            changed.update("known:" + f for f in n.goals)
            if n.leave:
                changed.add("returned")
            for name, e in s.events.items():
                if in_scope(n, name, e):
                    changed.update(e.set)
                    if e.meter:
                        changed.add(e.meter.key)
                        changed.update(e.meter.empty)
                    changed.update("known:" + f for f in e.known)
                    changed.add("count:" + name)
                    if e.points:
                        changed.update(
                            [e.score]
                            if e.score
                            else [s.actors[a].score for a in s.affected[e.affected]]
                        )
        for a, actor in s.actors.items():
            if actor.score in changed:
                changed.update(["pact:" + a, "tier:" + a])
                for band in actor.bands:
                    changed.update("known:" + f for f in band.unlock)
        for name in spec.carry:
            require(
                name in d and not (name in s.variables and s.variables[name].reset),
                f"bad carry {name}",
            )
            if name in changed:
                require(
                    name not in scores and not name.startswith("tier:"),
                    f"internal score {name}",
                )
                if name.startswith("count:"):
                    event = s.events[name[6:]]
                    require(
                        any(in_scope(s.beats[k], name[6:], event) for k in after),
                        f"internal counter {name}",
                    )
                require(
                    name in spec.fields.values(),
                    f"changed carry needs summary field {name}",
                )
        allowed = {"node", *spec.carry}
        for k in after:
            later = s.summaries.get(s.beats[k].act)
            if later:
                for field in later.fields.values():
                    if field in changed:
                        require(
                            field in allowed, f"internal read after {act}: {k}/{field}"
                        )
            for name in downstream_reads(s, k):
                if name.startswith(("summary:", "rank:")):
                    continue
                if name.startswith("visited:") and name[8:] not in nodes:
                    continue
                require(name in allowed, f"internal read after {act}: {k}/{name}")
            for actor, a in s.actors.items():
                if a.score in changed and any(
                    c.tier != "*" and k in c.when.get("node", [k]) for c in a.cards
                ):
                    require(
                        "tier:" + actor in spec.fields.values(),
                        f"missing summary tier for card {actor} after {act}",
                    )
        # A shortcut bypassing the boundary must not read a missing result.
        for k in reachable(s, s.entry, nodes) | nodes:
            for name in downstream_reads(s, k):
                require(
                    not name.startswith((f"summary:{act}:", f"rank:{act}:")),
                    f"missing summary {act} at {k}",
                )
