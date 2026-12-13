"""Multi-target exporters compiling a verified `MonetRegistry` for downstream engines & visualizers.

Targets:
1. `export_mogents_contracts`: Node-scoped SemanticJudge schemas, persona prompts, Linter rules, & routing tables.
2. `export_motions_manifest`: All registered 3D motion clips, horror visages, & 16 room/UI effectors with paired SFX.
3. `export_visualizer_payload`: Complete dual-mode human-readable authoring & constellation graph JSON.
4. `project_omega_bright_space`: Server-only dynamic projection combining a player's verified run trace with the
   registered network for Ending Ω (`《光荣的进化》`), keeping static client bundles free of `omega` spoilers.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .errors import GraphVerificationError, UnregisteredReferenceError
from .registry import MonetRegistry


def _require_frozen(reg: MonetRegistry) -> None:
    if not reg.is_frozen:
        raise GraphVerificationError(
            f"Registry '{reg.project_id}' must call .freeze() and pass static verification before exporting."
        )


def export_mogents_contracts(reg: MonetRegistry) -> dict[str, Any]:
    """Exports authoritative persona linter specs, secret dispositions, and node-scoped choice schemas for Mogents."""
    _require_frozen(reg)

    personas_out: dict[str, Any] = {}
    for aid, p in reg.personas.items():
        personas_out[aid] = {
            "actor_id": p.actor_id,
            "display_name": p.display_name,
            "role_kind": p.role_kind,
            "core_drive": p.core_drive,
            "hidden_truth": p.hidden_truth,
            "leverage_point": p.leverage_point,
            "epistemic_channels": list(p.epistemic_channels),
            "blindspots": list(p.blindspots),
            "linter_contract": asdict(p.voice),
            "secret_dispositions": {d.secret_id: asdict(d) for d in p.dispositions},
        }

    nodes_out: list[dict[str, Any]] = []
    for nid, node in reg.supernodes.items():
        judge_intents = [
            {
                "choice_id": ch.choice_id,
                "intent_id": ch.player_input.intent_id,
                "channel": ch.player_input.channel,
                "target_actor": ch.player_input.target_actor,
                "touched_secret": ch.player_input.touched_secret,
                "examples": list(ch.player_input.examples),
                "is_default_absorption": ch.is_default_absorption,
                "guard": {k: list(v) for k, v in ch.guard.items()},
                "mutations": dict(ch.mutations),
                "exit_port_value": ch.exit_port_value,
                "momo_reaction": asdict(ch.momo),
                "cast_reactions": [asdict(ar) for ar in ch.cast_reactions],
            }
            for ch in node.choices
        ]
        nodes_out.append(
            {
                "node_id": nid,
                "act": node.act,
                "title": node.title,
                "precondition": {k: list(v) for k, v in node.precondition.items()},
                "exit_port_key": node.exit_port_key,
                "judge_enum_intents": [c.player_input.intent_id for c in node.choices],
                "branches": judge_intents,
            }
        )

    return {
        "engine_target": "Vinnish-A/Mogents",
        "project_id": reg.project_id,
        "version": reg.version,
        "state_domains": {k: asdict(sv) for k, sv in reg.state_vars.items()},
        "secrets": {k: asdict(sec) for k, sec in reg.secrets.items()},
        "personas": personas_out,
        "routing_nodes": nodes_out,
    }


def export_motions_manifest(reg: MonetRegistry) -> dict[str, Any]:
    """Exports verified 3D motion, horror visage, and room/UI effector bindings for `Vinnish-A/Motions`."""
    _require_frozen(reg)
    return {
        "engine_target": "Vinnish-A/Motions",
        "project_id": reg.project_id,
        "version": reg.version,
        "motions": {k: asdict(m) for k, m in reg.motions.items()},
        "visages": {k: asdict(v) for k, v in reg.visages.items()},
        "effectors": {k: asdict(e) for k, e in reg.effectors.items()},
    }


def export_visualizer_payload(reg: MonetRegistry) -> dict[str, Any]:
    """Exports the complete human-readable authoring & constellation graph payload for the web workbench."""
    _require_frozen(reg)
    report = reg.freeze()

    return {
        "project_id": reg.project_id,
        "title": reg.title,
        "version": reg.version,
        "stats": asdict(report),
        "state_vars": {k: asdict(sv) for k, sv in reg.state_vars.items()},
        "secrets": {k: asdict(sec) for k, sec in reg.secrets.items()},
        "personas": {k: asdict(p) for k, p in reg.personas.items()},
        "visages": {k: asdict(v) for k, v in reg.visages.items()},
        "motions": {k: asdict(m) for k, m in reg.motions.items()},
        "effectors": {k: asdict(e) for k, e in reg.effectors.items()},
        "supernodes": [asdict(reg.supernodes[nid]) for nid in report.topological_order],
        "edges": [asdict(e) for e in reg.edges.values()],
        "preset_traces": {k: asdict(t) for k, t in reg.preset_traces.items()},
    }


def project_omega_bright_space(
    reg: MonetRegistry,
    chosen_branch_ids: list[str],
    *,
    run_seed: int,
    door_1f_password: str,
    day0_duration_room: str,
) -> dict[str, Any]:
    """Server-side Ending Ω (`《光荣的进化》`) projection builder.

    Validates every recorded branch ID strictly against the frozen registry (zero unregistered IDs)
    and returns the highlighted topology + honest per-turn 1-to-1 projections and 5-layer attribution logs.
    """
    _require_frozen(reg)

    visited_supernodes: list[str] = []
    highlighted_choices: list[dict[str, Any]] = []

    for cid in chosen_branch_ids:
        if cid not in reg.choices_by_id:
            raise UnregisteredReferenceError(
                f"Cannot project unregistered choice_id '{cid}' into Ending Ω bright space."
            )
        nid, ch = reg.choices_by_id[cid]
        if nid not in visited_supernodes:
            visited_supernodes.append(nid)
        highlighted_choices.append(
            {
                "node_id": nid,
                "choice_id": cid,
                "player_input": asdict(ch.player_input),
                "momo_visage": ch.momo.visage_id,
                "momo_motion": ch.momo.motion_code,
                "mutations": dict(ch.mutations),
                "omega_slice": asdict(ch.omega_slice) if ch.omega_slice else None,
            }
        )

    return {
        "mode": "OMEGA_BRIGHT_SPACE",
        "run_truth": {
            "seed": run_seed,
            "door_1f_password": door_1f_password,
            "day0_duration_room": day0_duration_room,
        },
        "visited_supernodes": visited_supernodes,
        "chosen_branch_ids": list(chosen_branch_ids),
        "turn_slices": highlighted_choices,
    }
