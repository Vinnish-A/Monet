"""Tests for Mogents/Motions contract compilation and server-only Ending Ω bright-space projection."""
from __future__ import annotations

import pytest

from monet import (
    GraphVerificationError,
    UnregisteredReferenceError,
    export_mogents_contracts,
    export_motions_manifest,
    export_visualizer_payload,
    project_omega_bright_space,
)
from monet.catalog.momo_v5 import build_momo_v5_registry


def test_export_requires_frozen_verified_registry() -> None:
    unfrozen = build_momo_v5_registry(freeze=False)
    with pytest.raises(GraphVerificationError, match="must call .freeze"):
        export_mogents_contracts(unfrozen)


def test_mogents_and_motions_exports_contain_full_contracts() -> None:
    reg = build_momo_v5_registry(freeze=True)
    mogents_bundle = export_mogents_contracts(reg)
    motions_bundle = export_motions_manifest(reg)
    viz_bundle = export_visualizer_payload(reg)

    assert mogents_bundle["engine_target"] == "Vinnish-A/Mogents"
    assert set(mogents_bundle["personas"].keys()) == {"寞寞", "芝士焗饭", "27", "小满", "夜航", "死号残响"}
    assert len(mogents_bundle["routing_nodes"]) == 40

    assert motions_bundle["engine_target"] == "Vinnish-A/Motions"
    assert len(motions_bundle["motions"]) == 143
    assert "M65" in motions_bundle["motions"]
    assert "A08" in motions_bundle["motions"]
    assert "C06" in motions_bundle["motions"]
    assert len(motions_bundle["effectors"]) == 18

    assert len(viz_bundle["supernodes"]) == 40
    assert len(viz_bundle["edges"]) == 55


def test_omega_bright_space_projection_and_strict_branch_validation() -> None:
    reg = build_momo_v5_registry(freeze=True)
    omega_trace = list(reg.preset_traces["trace_omega"].chosen_branch_ids)

    projected = project_omega_bright_space(
        reg,
        omega_trace,
        run_seed=1030,
        door_1f_password="7294",
        day0_duration_room="511",
    )
    assert projected["mode"] == "OMEGA_BRIGHT_SPACE"
    assert projected["run_truth"]["door_1f_password"] == "7294"
    assert projected["run_truth"]["day0_duration_room"] == "511"
    assert "end_omega_evolution" in projected["visited_supernodes"]
    assert any(s["omega_slice"] is not None for s in projected["turn_slices"])

    with pytest.raises(UnregisteredReferenceError):
        project_omega_bright_space(
            reg,
            ["unregistered.fake.branch"],
            run_seed=1030,
            door_1f_password="7294",
            day0_duration_room="511",
        )
