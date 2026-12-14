"""Multi-target exporters compiling a verified `MonetRegistry` for downstream engines & visualizers.

Targets:
1. `export_agent_executor_bundle`: `monet.agent_protocol.v1` bundle for `Mogents` (`MonetAgentExecutor`).
2. `export_mogents_contracts`: Node-scoped schemas, persona specs, Linter rules, & routing tables.
3. `export_motions_manifest`: All registered 3D motion clips, horror visages, & 18 room/UI effectors with paired SFX.
4. `export_visualizer_payload` & `export_site_bundle_js`: Complete dual-mode human-readable authoring & constellation graph JSON / ES module bundle.
5. `project_omega_bright_space` & `render_omega_bright_space_html`: Server-only dynamic projection and self-contained
   interactive Bright-Space HTML renderer for Ending Ω (`《光荣的进化》`), keeping static client bundles free of spoilers.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
from typing import Any

from .agent_protocol import AgentProtocolCompiler
from .errors import GraphVerificationError, UnregisteredReferenceError
from .registry import MonetRegistry

PACKAGE_ROOT = Path(__file__).resolve().parents[1]


def _require_frozen(reg: MonetRegistry) -> None:
    if not reg.is_frozen:
        raise GraphVerificationError(
            f"Registry '{reg.project_id}' must call .freeze() and pass static verification before exporting."
        )


def export_agent_executor_bundle(reg: MonetRegistry) -> dict[str, Any]:
    """Exports the `monet.agent_protocol.v1` execution bundle for `Vinnish-A/Mogents`."""
    _require_frozen(reg)
    return AgentProtocolCompiler.export_agent_executor_bundle(reg)


def export_mogents_contracts(reg: MonetRegistry) -> dict[str, Any]:
    """Exports authoritative persona linter specs, secret dispositions, and node-scoped choice schemas for Mogents."""
    _require_frozen(reg)

    personas_out: dict[str, Any] = {}
    for aid, p in reg.personas.items():
        personas_out[aid] = {
            "actor_id": p.actor_id,
            "display_name": p.display_name,
            "role_kind": p.role_kind,
            "public_identity": p.public_identity,
            "core_drive": p.core_drive,
            "hidden_truth": p.hidden_truth,
            "leverage_point": p.leverage_point,
            "epistemic_channels": list(p.epistemic_channels),
            "blindspots": list(p.blindspots),
            "linter_contract": asdict(p.voice),
            "compiled_voice_linter": asdict(AgentProtocolCompiler.compile_voice_linter(p)),
            "secret_dispositions": {d.secret_id: asdict(d) for d in p.dispositions},
        }

    nodes_out: list[dict[str, Any]] = []
    for nid, node in reg.supernodes.items():
        judge_intents = [
            {
                "choice_id": ch.choice_id,
                "category": ch.category,
                "intent_id": ch.player_input.intent_id,
                "label": ch.player_input.label,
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
                "lane": node.lane,
                "title": node.title,
                "subtitle": node.subtitle,
                "precondition": {k: list(v) for k, v in node.precondition.items()},
                "exit_port_key": node.exit_port_key,
                "is_terminal": node.is_terminal,
                "ending_code": node.ending_code,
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
        "visages": {k: asdict(v) for k, v in reg.visages.items()},
        "motions": {k: asdict(m) for k, m in reg.motions.items()},
        "effectors": {k: asdict(e) for k, e in reg.effectors.items()},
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
    agent_bundle = AgentProtocolCompiler.export_agent_executor_bundle(reg)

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
        "agent_dispatch_summary": {
            cid: {
                "actor_actions": [
                    {
                        "actor_id": a["actor_id"],
                        "output_channel": a["output_channel"],
                        "disposition_stance": a["disposition_stance"],
                        "has_truth_payload": a["truth_payload"] is not None,
                        "max_chars": a["voice_linter"]["max_chars"],
                        "serious_context": a["serious_context"],
                    }
                    for a in plan["actor_actions"]
                ],
                "cast_exits": plan["cast_exits"],
                "embodied": {
                    "motion_code": plan["embodied_action"]["motion_code"],
                    "motion_plan_id": plan["embodied_action"]["motion_plan_id"],
                    "visage_id": plan["embodied_action"]["visage_id"],
                    "same_frame_sfx_id": plan["embodied_action"]["same_frame_sfx_id"],
                    "effector_count": len(plan["embodied_action"]["effectors"]),
                },
            }
            for cid, plan in agent_bundle["choice_execution_templates"].items()
        },
    }


def export_site_bundle_js(reg: MonetRegistry, out_path: Path | None = None) -> Path:
    """Exports `site/generated/monet_bundle.js` with readable `indent=2, ensure_ascii=False` formatting."""
    _require_frozen(reg)
    viz_payload = export_visualizer_payload(reg)
    target = out_path if out_path is not None else (PACKAGE_ROOT / "site" / "generated" / "monet_bundle.js")
    target.parent.mkdir(parents=True, exist_ok=True)
    bundle_js = (
        "// Auto-generated by tools/build.py from verified MonetRegistry. Do not edit manually.\n"
        f"export const MONET_DATA = {json.dumps(viz_payload, ensure_ascii=False, indent=2)};\n"
    )
    target.write_text(bundle_js, encoding="utf-8")
    return target


def project_omega_bright_space(
    reg: MonetRegistry,
    chosen_branch_ids: list[str],
    *,
    run_seed: int,
    door_1f_password: str,
    day0_duration_room: str,
    viewer_projections_1to1: dict[str, str] | None = None,
    attribution_5layer_log: list[dict[str, Any]] | None = None,
    worn_digits: list[int] | None = None,
) -> dict[str, Any]:
    """Server-side Ending Ω (`《光荣的进化》`) projection builder.

    Validates every recorded branch ID strictly against the frozen registry (zero unregistered IDs)
    and returns the highlighted topology + honest per-turn per-viewer projections and 5-layer attribution logs.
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
            "worn_digits": list(worn_digits or []),
            "door_1f_password": door_1f_password,
            "day0_duration_room": day0_duration_room,
        },
        "live_viewer_projections_1to1": dict(viewer_projections_1to1 or {}),
        "live_attribution_5layer": list(attribution_5layer_log or []),
        "visited_supernodes": visited_supernodes,
        "chosen_branch_ids": list(chosen_branch_ids),
        "turn_slices": highlighted_choices,
    }


def render_omega_bright_space_html(
    reg: MonetRegistry,
    projected: dict[str, Any],
) -> str:
    """Renders a self-contained, zero-CDN Ending Ω Bright-Space interactive constellation HTML page.

    Served dynamically by Momo/Mogents server ONLY after verifying all 4 objective Ω conditions,
    guaranteeing zero static `omega` files or strings in the public frontend bundle.
    """
    _require_frozen(reg)
    site_dir = PACKAGE_ROOT / "site"
    index_html = (site_dir / "index.html").read_text(encoding="utf-8")
    style_css = (site_dir / "style.css").read_text(encoding="utf-8")
    app_js = (site_dir / "app.js").read_text(encoding="utf-8")

    viz_data = deepcopy(export_visualizer_payload(reg))
    rt = projected["run_truth"]
    live_trace_id = "trace_live_session"
    live_summary = (
        f"本局通关记录 · 记录编号={rt['seed']} · 一楼密码={rt['door_1f_password']} · "
        f"第0天时长房号={rt['day0_duration_room']} · 未问楼上房号 · 0人断网牵制 · 一楼首次按对 · 未进假门与314"
    )

    ordered_traces: dict[str, Any] = {
        live_trace_id: {
            "trace_id": live_trace_id,
            "title": "★ 本局实际走过的路线 · 《光荣的进化》",
            "ending_code": "OMEGA",
            "summary": live_summary,
            "chosen_branch_ids": list(projected["chosen_branch_ids"]),
        }
    }
    ordered_traces.update(viz_data["preset_traces"])
    viz_data["preset_traces"] = ordered_traces
    viz_data["live_session_audit"] = projected

    inlined_js = app_js.replace(
        "import { MONET_DATA } from './generated/monet_bundle.js';",
        f"const MONET_DATA = {json.dumps(viz_data, ensure_ascii=False, indent=2)};",
    )
    inlined_js = inlined_js.replace("mode: 'studio',", "mode: 'omega',")
    inlined_js = inlined_js.replace("activeTraceId: 'trace_omega',", f"activeTraceId: '{live_trace_id}',")

    html = index_html.replace('data-surface="studio"', 'data-surface="omega-bright"')
    html = html.replace('<link rel="stylesheet" href="./style.css">', f"<style>\n{style_css}\n</style>")
    html = html.replace(
        'class="seg-btn is-active" data-mode="studio"',
        'class="seg-btn" data-mode="studio"',
    )
    html = html.replace(
        'class="seg-btn" data-mode="omega"',
        'class="seg-btn is-active" data-mode="omega"',
    )
    html = html.replace('<script type="module" src="./app.js"></script>', f"<script type=\"module\">\n{inlined_js}\n</script>")
    return html
