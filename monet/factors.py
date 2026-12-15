"""Exact closure of a waiting beat with independent score and pact actions."""

from collections import defaultdict, deque
from itertools import product, chain
from math import prod

from .runtime import State, available, score, tier
from .validate import in_scope, require


def plan(s, node, reads):
    """Prove independence before replacing interleavings by a product.

    reads contains all direct observations here and all live keys at exits.
    This includes exact scores needed for later writes and once counters
    needed in any later beat (including a path back to this beat).
    """
    n = s.beats[node]
    if n.wait or n.routes or n.leave or any(x.qa for x in n.examples):
        return None
    binds = defaultdict(list)
    unconditional = bool(n.timeout and n.timeout.to != node)
    for key, edge in n.choices.items():
        if edge.to == node:
            if not edge.bind or edge.when or edge.requires or edge.set or edge.known:
                return None
            binds[edge.bind].append(key)
        elif not edge.when and not edge.bind and not edge.requires:
            unconditional = True
    if not unconditional:
        return None
    owners = defaultdict(list)
    for a, actor in s.actors.items():
        if actor.score:
            owners[actor.score].append(a)
    groups = defaultdict(list)
    for key, e in s.events.items():
        if e.crisis or not in_scope(n, key, e):
            continue
        if e.set or e.known or "count:" + key in reads:
            return None
        if not e.points:  # Presentation only. No wait, goal or count reader.
            continue
        if e.when or e.verify or e.reactions:
            return None
        targets = owners[e.score] if e.score else s.affected[e.affected]
        if len(targets) != 1:
            return None
        a = targets[0]
        if len(owners[s.actors[a].score]) != 1:
            return None
        groups[a].append(key)
    if len(groups) < 2 or not binds.keys() <= groups.keys():
        return None
    return [
        (a, keys, binds[a], s.actors[a].score in reads) for a, keys in groups.items()
    ]


def closure(s, w, actor, keys, binds, exact):
    """Explore every ordering within one actor, including clamping and breach.

    A transition's score effect depends only on value, contract and event.
    Compute that small table lazily through the runtime's scoring function.
    """
    var = s.actors[actor].score
    once = {k: 1 << i for i, k in enumerate(keys) if s.events[k].once}
    used = sum(bit for k, bit in once.items() if w.counts.get(k))
    start = (w.values[var], actor in w.bound, actor in w.broken, used, frozenset())
    queue = deque([start])
    trails = {start: ()}
    results = {}
    effects = {}
    while queue:
        state = queue.popleft()
        value, bound, broken, mask, known = state
        path = trails[state]
        view = State(
            w.node,
            {var: value},
            bound={actor} if bound else set(),
            broken={actor: None} if broken else {},
        )
        level = value if exact else tier(s, view, actor)
        results.setdefault((level, bound, broken, known), path)
        if binds and available(s, view, s.beats[w.node].choices[binds[0]]):
            dest = (value, True, False, mask, known)
            if dest not in trails:
                trails[dest] = path + (("choice", binds[0]),)
                queue.append(dest)
        for key in keys:
            bit = once.get(key, 0)
            if mask & bit:
                continue
            index = (value, bound, broken, key)
            if index not in effects:
                scratch = State(
                    w.node,
                    {var: value},
                    counts={key: 1},
                    bound=view.bound.copy(),
                    broken=view.broken.copy(),
                )
                score(s, scratch, key, s.events[key], [])
                effects[index] = (
                    scratch.values[var],
                    actor in scratch.bound,
                    actor in scratch.broken,
                    frozenset(scratch.known),
                )
            new, b, d, unlock = effects[index]
            dest = (new, b, d, mask | bit, known | unlock)
            if dest not in trails:
                trails[dest] = path + (("report", key),)
                queue.append(dest)
        require(len(trails) <= 250000, "超出抽象能力：单人物状态过多")
    return list(results.values()), len(trails)


def combinations(s, w, groups, stats):
    parts = []
    for group in groups:
        paths, count = closure(s, w, *group)
        stats["local_states"] += count
        parts.append(paths)
    stats["products"] += prod(map(len, parts))
    require(stats["products"] <= 20000, "超出抽象能力：联合观测状态过多")
    for paths in product(*parts):
        yield chain.from_iterable(paths)
