"""Public graph projection, guarded input routing and per-player checkpoint semantics."""

from concurrent.futures import ThreadPoolExecutor
import json

import pytest

from monet import StateDomainError
from monet.story import StorySessions


def test_graph_and_current_only_expose_playable_inputs():
    stories = StorySessions()
    graph = stories.graph()
    assert json.loads(json.dumps(graph)) == graph
    ids = {node["node_id"] for node in graph["nodes"]}
    assert ids == set(stories.registry.supernodes)
    assert all(edge["from_node"] in ids and edge["to_node"] in ids for edge in graph["edges"])
    assert "secret" not in graph and "personas" not in graph
    a = stories.current("a")
    assert graph["entry_node_id"] == a["node_id"] == "act0_seed_slot"
    with pytest.raises(StateDomainError):
        stories.choose("a", "act1.zaima.ask_promptly")
    assert stories.current("a") == a
    choices = []
    for turn in range(25):
        assert a["turn_id"] == turn
        if a["ending_code"]:
            break
        choices.append(a["choices"][0]["choice_id"])
        a = stories.choose("a", choices[-1])
    assert a["node_id"] == "end_c_wasteland"
    assert a["ending_code"] == "C" and a["choices"] == []
    with pytest.raises(StateDomainError):
        stories.choose("a", choices[-1])


def test_story_slots_are_independent_per_session_and_forget_clears_them():
    stories = StorySessions()
    for slot in (0, 7):
        with pytest.raises(StateDomainError):
            stories.save("a", slot)
    stories.save("a", 1)
    stories.choose("a", "act0.seed.fresh_slot")
    stories.save("a", 6)
    assert stories.current("b")["turn_id"] == 0
    with pytest.raises(StateDomainError):
        stories.restore("b", 6)
    assert stories.restore("a", 1)["turn_id"] == 0
    assert stories.restore("a", 6)["turn_id"] == 1
    assert stories.forget("a")
    assert stories.current("a")["turn_id"] == 0
    with pytest.raises(StateDomainError):
        stories.restore("a", 6)


def test_duplicated_choice_commits_once():
    stories = StorySessions()

    def choose(_):
        try:
            return stories.choose("a", "act0.seed.fresh_slot")["turn_id"]
        except StateDomainError:
            return 0

    with ThreadPoolExecutor(max_workers=4) as executor:
        assert sum(executor.map(choose, range(8))) == 1
    assert stories.current("a")["turn_id"] == 1


@pytest.mark.parametrize("topic,taint", [("first_digit_probe", "CLEAN"), ("first_room_digit_probe", "TAINTED_ASKED")])
def test_second_digit_closes_box_and_game_restores_it(topic, taint):
    stories = StorySessions()
    sid = "a"
    current = stories.current(sid)
    for _ in range(9):
        current = stories.choose(sid, current["choices"][0]["choice_id"])
    assert current["node_id"] == "act2_qbox_secret_defense"
    stories.save(sid, 1)
    with pytest.raises(StateDomainError):
        stories.choose(sid, "act2.secret.second_digit_close")
    stories.choose(sid, "act2.secret." + topic)
    closed = stories.choose(sid, "act2.secret.second_digit_close")
    assert [ch["choice_id"] for ch in closed["choices"]] == ["act2.secret.finish_darkroom"]
    session = stories._runs[sid].session
    assert session.get_state("qbox_lock_mode") == "MINIGAME_GATED"
    assert session.get_state("qbox_solution_clean") == taint
    resumed = stories.choose(sid, "act2.secret.finish_darkroom")
    assert resumed["node_id"] == "act2_vod868_trace"
    assert session.get_state("qbox_lock_mode") == "SHORT_ANSWER"
    stories.restore(sid, 1)
    assert session.get_state("qbox_solution_clean") == taint
