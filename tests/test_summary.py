from itertools import permutations
from pathlib import Path

import pytest

from monet import Session, check, load, jump, replay
from monet.schema import Beat, Card, Event, Edge, Route
from monet.summary import combinations


@pytest.fixture
def s():
    return load(Path(__file__).parent / "summary")


def test_order_only_departed(s):
    rows = list(combinations(s, "IV"))
    assert len(rows) == 336
    for row in rows:
        expected = {a for a in s.actors if row["fields"][a] == "out"}
        assert set(row["order"]) == expected and len(row["order"]) == len(expected)
    orders = [
        tuple(r["order"])
        for r in rows
        if r["fields"]["swap"] == 0 and len(r["order"]) == 4
    ]
    assert set(orders) == set(permutations("ABCD"))
    s.summaries["IV"].exclude = [{"A": ["out"], "B": ["idle"]}]
    assert not any(
        r["fields"]["A"] == "out" and r["fields"]["B"] == "idle"
        for r in combinations(s, "IV")
    )


def test_actual_exit_checkpoint(s):
    g = Session(s)
    p = s.summaries["IV"].proofs["all_out"]
    for cmd in p.commands[:-1]:
        g.apply(cmd)
    assert not g.state.summaries and not g.checkpoints[-1]["summaries"]
    assert g.state.order == list("CADB")
    g.apply(p.commands[-1])
    expected = {"IV": p.expect.model_dump()}
    assert (
        g.state.summaries
        == g.records[-1]["summaries"]
        == g.checkpoints[-1]["summaries"]
        == expected
    )
    assert g.state.values["stateA"] == "idle"  # reset only after capture
    assert g.restore_checkpoint(len(g.records)).state == g.state
    assert not g.restore_checkpoint(len(g.records) - 1).state.summaries
    saved = g.export()
    saved["decisions"]["records"][-1]["summaries"]["IV"]["order"].reverse()
    with pytest.raises(ValueError, match="diverged"):
        replay(s, saved)


def test_score_and_cross_act_breach(s):
    s.beats["good"] = Beat(act="V", choices={"finish": Edge(to="bad")})
    s.events["deduct"] = Event(source="open", scope="global", score="sA", points=-5)
    g = Session(s)
    p = s.summaries["IV"].proofs["all_out"]
    for cmd in p.commands[:2]:
        g.apply(cmd)
    assert g.state.values["sA"] == 30
    g.report({**p.commands[1]["event"], "message_id": "repeat"})
    assert g.state.values["sA"] == 30
    with pytest.raises(ValueError):
        g.apply(dict(op="choice", name="pactA"))
    for cmd in p.commands[2:]:
        g.apply(cmd)
    assert g.state.values["sA"] == 60 and g.state.bound == set("ABCD")
    for i in range(2):
        g.report(
            dict(
                type="deduct",
                source="open",
                message_id=str(i),
                origin="m",
                confidence=1,
            )
        )
    assert g.state.values["sA"] == 50 and g.state.broken["A"]["reason"] == "deduct"
    assert g.state.summaries["IV"] == p.expect.model_dump()
    assert replay(s, g.export()).state == g.state


def test_cross_counter(s):
    s.events["mark"] = Event(source="open", scope="global", count_limit=3)
    s.beats["good"] = Beat(act="V", choices={"finish": Edge(to="bad")})
    spec = s.summaries["IV"]
    spec.fields["marks"] = "count:mark"
    spec.carry.append("count:mark")
    for p in spec.proofs.values():
        p.expect.fields["marks"] = 0
    s.beats["good"].choices["more"] = Edge(to="bad", when={"count:mark": [2]})
    assert not check(s)["unreachable_choices"]
    g = Session(s)
    event = dict(type="mark", source="open", message_id="m", origin="m", confidence=1)
    g.report(event)
    for cmd in spec.proofs["all_out"].commands:
        g.apply(cmd)
    assert g.state.summaries["IV"]["fields"]["marks"] == 1
    g.report({**event, "message_id": "n"})
    assert g.state.counts["mark"] == 2 and "more" in g.stage()["choices"]


@pytest.mark.parametrize(
    "key,value",
    [("sA", 60), ("count:A0", 1), ("tier:A", "firm"), ("stateA", "out"), ("pact:A", 1)],
)
def test_private_reads_rejected(s, key, value):
    s.beats["r"].routes[0].when = {key: [value]}
    with pytest.raises(ValueError, match="internal read"):
        check(s)


def test_indirect_reads(s):
    s.actors["A"].cards = [
        Card(tier="base", text="test", when={"node": ["bad"], "sA": [10]})
    ]
    with pytest.raises(ValueError, match="internal read"):
        check(s)
    s.actors["A"].cards = []
    s.events["late"] = Event(source="ui", scope=["V"], when={"count:A2": [1]})
    with pytest.raises(ValueError, match="internal read"):
        check(s)


def test_no_proof_is_not_a_witness(s):
    s.summaries["IV"].proofs.clear()
    r = check(s)
    assert len(r["summaries"]["IV"]["unproven"]) == 336
    assert "good" in r["unproven_nodes"] and "good" not in r["witnesses"]
    with pytest.raises(ValueError, match="no proven witness"):
        jump(s, r, "good")


def test_wrong_proof(s):
    s.summaries["IV"].proofs["all_out"].expect.order.reverse()
    with pytest.raises(ValueError, match="proof mismatch"):
        check(s)


def test_entry_product_and_unproven_dead_end(s):
    # Only reachable from alternate entry paired with an unproven result.
    s.beats["r"].routes.insert(
        0, Route(when={"entry_flag": [1], "rank:IV:C": [4]}, to="trap")
    )
    s.beats["trap"] = Beat(act="V", choices={"loop": Edge(to="trap")})
    with pytest.raises(ValueError, match="no path to ending.*trap"):
        check(s)


def test_hypothetical_cards_require_exported_tier(s):
    from monet.schema import Fact

    s.summaries["IV"].proofs.clear()
    s.facts["late"] = Fact(text="secret", at="good")
    s.actors["A"].cards = [
        Card(tier="firm", text="C", when={"node": ["bad"]}, knows=["late"])
    ]
    with pytest.raises(ValueError, match="missing summary tier"):
        check(s)
    s.summaries["IV"].fields["card"] = "tier:A"
    with pytest.raises(ValueError, match="card leak bad"):
        check(s)
