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
        for key, value in e.set.items():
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
        require(
            a.channels and len(set(a.channels)) == len(a.channels), "invalid channels"
        )
        require(a.private is None or a.private in a.channels, "hidden private channel")
        tiers = d["tier:" + key]
        require(len(set(tiers)) == len(tiers), "duplicate tier")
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
            require(len(set(names)) == len(names) and c.tier in tiers, "bad card")
        for x, y in combinations(a.cards, 2):
            require(x.tier != y.tier or disjoint(x.when, y.when), "overlapping cards")
    for group in s.affected.values():
        refs(group, s.actors)
        require(all(s.actors[a].score for a in group), "unscored actor")
    for name, e in s.events.items():
        effects(e)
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
        refs(e.reactions, {n.act for n in s.beats.values()})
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
        require(not n.critical or n.wait == "action_settled", "critical needs action")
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
            require(bool(edge.requires) == bool(edge.failure), "shortcut needs failure")
            if edge.bind:
                require(
                    edge.bind in s.actors and s.actors[edge.bind].pact is not None,
                    "invalid pact",
                )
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
    return s
