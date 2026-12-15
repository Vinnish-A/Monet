"""Act boundary data. Only the checker constructs hypothetical results."""

from collections import defaultdict
from copy import deepcopy
from itertools import permutations, product

from .schema import canonical
from .validate import domains, require


def matches_fields(fields, guard):
    return all(fields[k] in values for k, values in guard.items())


def departed(spec, fields):
    return sorted(a for a, g in spec.departed.items() if matches_fields(fields, g))


def legal(spec, fields):
    return not any(matches_fields(fields, g) for g in spec.exclude)


def capture(s, w, act, final=False):
    from .runtime import read

    spec = s.summaries[act]
    fields = {k: read(s, w, src) for k, src in spec.fields.items()}
    out = departed(spec, fields)
    w.order = [a for a in w.order if a in out]
    w.order.extend(a for a in out if a not in w.order)
    if final:
        require(legal(spec, fields), f"invalid summary {act}: {fields}")
        w.summaries[act] = dict(fields=fields, order=w.order)
        w.order = []


def combinations(s, act):
    spec = s.summaries[act]
    d = domains(s)
    for values in product(*(d[src] for src in spec.fields.values())):
        fields = dict(zip(spec.fields, values))
        if legal(spec, fields):
            for order in permutations(departed(spec, fields)):
                yield dict(fields=fields, order=list(order))


def seed(s, w, act, result):
    """Install a hypothetical boundary only on the checker's private state."""
    from .runtime import enter

    dest = deepcopy(w)
    dest.summaries[act] = result
    spec = s.summaries[act]
    for field, source in spec.fields.items():
        if source not in spec.carry:
            continue
        value = result["fields"][field]
        if source in dest.values:
            dest.values[source] = value
        elif source.startswith("count:"):
            dest.counts[source[6:]] = value
        elif source == "returned":
            dest.returned = bool(value)
        elif source.startswith(("known:", "pact:")):
            collection = dest.known if source.startswith("known:") else dest.bound
            (collection.add if value else collection.discard)(source.split(":", 1)[1])
    return dest, enter(s, dest, spec.to, checking=True)


def verify_proofs(s, act, witnesses):
    from .session import Session
    from .context import build

    spec = s.summaries[act]
    proven = defaultdict(list)
    sessions = []
    for name, proof in spec.proofs.items():
        session = Session(s)
        for k in session.path:
            witnesses.setdefault(k, [])
        boundary = (session.state, []) if act in session.state.summaries else None
        for i, cmd in enumerate(proof.commands):
            for a, actor in s.actors.items():
                for ch in actor.channels:
                    build(s, session.state, a, ch)
            require(session.apply(cmd), f"ignored proof command {name}/{i}")
            if act in session.records[-1]["summaries"]:
                boundary = (session.state, proof.commands[: i + 1])
            for k in session.records[-1]["path"]:
                witnesses.setdefault(k, proof.commands[: i + 1])
        actual = session.state.summaries.get(act)
        require(
            actual == proof.expect.model_dump(),
            f"summary proof mismatch {act}/{name}: {actual}",
        )
        proven[canonical(actual)].append(name)
        sessions.append(boundary)
    return proven, sessions
