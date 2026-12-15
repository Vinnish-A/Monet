"""Exercise the CLI including interpreter startup, validation and witness output."""

import json
import subprocess
import sys
from time import perf_counter


def test_scale(tmp_path):
    variables = {f"v{i}": dict(domain=[0, 1], initial=0, reset=True) for i in range(50)}
    (tmp_path / "script.json").write_text(
        json.dumps(dict(entry="n0", variables=variables))
    )
    for act in range(6):
        beats = {}
        for i in range(50):
            k = act * 50 + i
            var = f"v{i // 2 + 25 * (act % 2)}"
            nxt = f"n{k + 1}"
            if k == 299:
                beat = dict(ending=True)
            elif i % 2:
                beat = dict(
                    choices={str(v): dict(to=nxt, when={var: [v]}) for v in (0, 1)}
                )
            else:
                beat = dict(
                    choices={str(v): dict(to=nxt, set={var: v}) for v in (0, 1)}
                )
            beats[f"n{k}"] = dict(act=str(act), **beat)
        (tmp_path / f"act-{act}.json").write_text(json.dumps(beats))
    start = perf_counter()
    data = subprocess.check_output(
        [sys.executable, "-m", "monet", "check", str(tmp_path)]
    )
    elapsed = perf_counter() - start
    r = json.loads(data)
    print(f"300 beats, 50 variables, {r['states']} states, {elapsed:.3f}s")
    assert r["states"] == 449 and len(r["witnesses"]) == 300
    assert not r["unreachable_choices"] and r["endings"] == ["n299"]
    assert elapsed < 10


def evidence_script(n=8, people="ABCD"):
    from monet.schema import Script

    variables = {}
    actors = {}
    events = {}
    choices = {"go": {"to": "r"}}
    for a in people:
        key = f"s{a}"
        variables[key] = dict(domain=list(range(101)), initial=10)
        actors[a] = dict(
            channels=["dm"],
            score=key,
            pact=60,
            bands=[dict(minimum=30, tier="shaky"), dict(minimum=60, tier="firm")],
            cards=[],
        )
        for i, points in enumerate([5, 10, 20, 30, -10, -20, 15, 25][:n]):
            events[f"{a}{i}"] = dict(source="dm", points=points, score=key, once=True)
        for points in (-5, -10):
            events[f"{a}{points}"] = dict(
                source="open", points=points, score=key, scope=["IV"]
            )
        choices[f"pact{a}"] = dict(to="hub", bind=a)
    return Script(
        entry="hub",
        actors=actors,
        variables=variables,
        events=events,
        beats={
            "hub": dict(
                act="IV",
                events=[k for k, e in events.items() if e.get("once")],
                choices=choices,
                timeout=dict(seconds=600, to="r"),
            ),
            "r": dict(
                act="V",
                routes=[
                    dict(when={"tier:A": ["firm"], "tier:B": ["firm"]}, to="good"),
                    dict(to="bad"),
                ],
            ),
            "good": dict(act="V", ending=True),
            "bad": dict(act="V", ending=True),
        },
    )


def test_evidence_scale():
    from monet import check, jump

    script = evidence_script()
    start = perf_counter()
    r = check(script)
    elapsed = perf_counter() - start
    print(
        f"4 actors x (8 once + 2 repeat penalties), {r['local_states']} local states, "
        f"{r['products']} products, {r['graph_states']} graph states, {elapsed:.3f}s"
    )
    assert elapsed < 30
    assert r["endings"] == ["bad", "good"]
    assert not r["unreachable_choices"] and not r["unreachable"]
    assert r["local_states"] and r["products"]
    for ending in r["endings"]:
        assert jump(script, r, ending).state.node == ending


def test_factored_matches_full_search(monkeypatch):
    from monet import check, factors, jump
    from monet.schema import Edge, Route

    s = evidence_script(2, "AB")
    for key, e in s.events.items():
        if e.once and key.endswith("0"):
            e.points = 70
        elif key.endswith("1") and "-" not in key:
            e.points = -45
        else:
            e.points = -80
    s.beats["hub"].choices["impossible"] = Edge(to="good", when={"sA": [99]})
    s.beats["r"].routes[0] = Route(
        when={"tier:A": ["broken"], "pact:B": [1]}, to="good"
    )
    fast = check(s)
    assert fast["local_states"] > 0
    assert fast["unreachable_choices"] == [["hub", "impossible"]]
    g = jump(s, fast, "good")
    assert "A" in g.state.broken and "B" in g.state.bound
    monkeypatch.setattr(factors, "plan", lambda *args: None)
    full = check(s)
    assert full["local_states"] == 0
    for k in ("endings", "unreachable", "unreachable_choices", "transient"):
        assert fast[k] == full[k]


def test_factored_leak_and_dead_end():
    import pytest
    from monet import check
    from monet.schema import Card, Fact, Beat, Edge, Route

    s = evidence_script(4, "AB")
    s.facts["late"] = Fact(text="secret", at="bad")
    s.actors["A"].cards = [
        Card(tier="broken", text="card", when={"pact:B": [1]}, knows=["late"])
    ]
    with pytest.raises(ValueError, match="card leak hub"):
        check(s)
    s.actors["A"].cards.clear()
    s.beats["trap"] = Beat(act="V", choices={"stay": Edge(to="trap")})
    s.beats["r"].routes[0] = Route(
        when={"tier:A": ["broken"], "pact:B": [1]}, to="trap"
    )
    with pytest.raises(ValueError, match="no path to ending.*trap"):
        check(s)


def test_observed_once_counters_use_full_search():
    from monet import check, jump
    from monet.schema import Route

    s = evidence_script(1, "AB")
    s.beats["r"].routes[0] = Route(when={"count:A0": [1], "count:B0": [1]}, to="good")
    r = check(s)
    assert r["local_states"] == 0
    assert jump(s, r, "good").state.counts == {"A0": 1, "B0": 1}


def test_refuse_excess_product():
    import pytest
    from monet import check
    from monet.schema import Edge

    s = evidence_script()
    s.beats["hub"].choices["exact"] = Edge(
        to="good", when={"s" + a: [91] for a in "ABCD"}
    )
    with pytest.raises(ValueError, match="超出抽象能力"):
        check(s)
