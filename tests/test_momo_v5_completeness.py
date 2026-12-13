"""Completeness, persona-disposition, and finite-state topology tests for Momo v5 catalog."""
from __future__ import annotations

import pytest

from monet import RegistryFrozenError
from monet.catalog.momo_v5 import build_momo_v5_registry


def test_momo_v5_registry_freezes_and_verifies_cleanly() -> None:
    reg = build_momo_v5_registry()
    report = reg.freeze()

    assert reg.is_frozen is True
    assert report.motion_count == 155
    assert report.visage_count == 15
    assert report.effector_count == 18
    assert report.persona_count == 6
    assert report.secret_count == 12
    assert report.supernode_count == 40
    assert report.choice_branch_count >= 125
    assert set(report.reachable_endings) == {"DEAD_END", "A", "B", "C", "OMEGA"}

    with pytest.raises(RegistryFrozenError):
        reg.register_secret(reg.secrets["secret_1f_cipher"])


def test_qbox_cipher_and_room_number_dispositions_are_registered_on_momo() -> None:
    reg = build_momo_v5_registry(freeze=True)
    momo = reg.personas["寞寞"]
    disp_by_secret = {d.secret_id: d for d in momo.dispositions}

    assert "secret_1f_cipher" in disp_by_secret
    assert disp_by_secret["secret_1f_cipher"].stance == "GUARDED_COUNTER"
    assert "secret_true_room_0f_rr" in disp_by_secret
    assert disp_by_secret["secret_true_room_0f_rr"].stance == "DEFLECT_SENSORY"

    # Verify all 4 player-input cases in Q-box secret defense supernode exist and taint Omega appropriately
    qbox_node = reg.supernodes["act2_qbox_secret_defense"]
    by_id = {c.choice_id: c for c in qbox_node.choices}

    assert by_id["act2.secret.unlock_868_cleanly"].mutations.get("qbox_solution_clean") is None
    assert by_id["act2.secret.ask_1f_cipher_casual"].mutations["qbox_solution_clean"] == "TAINTED_ASKED"
    assert by_id["act2.secret.ask_her_room_number_directly"].mutations["qbox_solution_clean"] == "TAINTED_ASKED"
    assert by_id["act2.secret.retreat_from_1f_ask_cipher_lethal_truth"].momo.visage_id == "gonjiam_possessed"


def test_omega_terminal_strictly_guards_all_four_purity_locks() -> None:
    reg = build_momo_v5_registry(freeze=True)
    omega_node = reg.supernodes["end_omega_evolution"]
    assert omega_node.precondition == {
        "qbox_solution_clean": ("CLEAN",),
        "exited_allies_count": ("ZERO",),
        "door_1f_entry": ("FIRST_TRY_BLIND",),
        "non_true_rooms": ("ZERO",),
    }

    # Ensure preset trace_omega never triggers any branch that taints the 4 Omega locks
    trace_omega = reg.preset_traces["trace_omega"]
    for cid in trace_omega.chosen_branch_ids:
        _, ch = reg.choices_by_id[cid]
        assert ch.mutations.get("qbox_solution_clean", "CLEAN") == "CLEAN", f"{cid} tainted qbox_solution_clean"
        assert ch.mutations.get("exited_allies_count", "ZERO") == "ZERO", f"{cid} tainted exited_allies_count"
        assert ch.mutations.get("door_1f_entry", "FIRST_TRY_BLIND") in ("UNOPENED", "FIRST_TRY_BLIND"), cid
        assert ch.mutations.get("non_true_rooms", "ZERO") == "ZERO", f"{cid} tainted non_true_rooms"
