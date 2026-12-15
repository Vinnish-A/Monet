#!/usr/bin/env python3
"""Deterministic static verification & offline bundle builder for Monet (`tools/build.py`).

1. Instantiates and freezes `build_momo_registry()` (running full static finite-state verification).
2. Builds the current registry into dist/generated/story.js.
3. Builds `dist/` containing the standalone dual-mode visualizer workbench and compiled JSON contracts
   (`dist/contracts/mogents_agent_bundle.json`, `mogents_contracts.json`, `motions_manifest.json`, `monet_visualizer.json`).
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from monet.catalog.momo import build_momo_registry  # noqa: E402
from monet.exporters import (  # noqa: E402
    export_agent_executor_bundle,
    export_mogents_contracts,
    export_motions_manifest,
    export_visualizer_payload,
)


def build() -> None:
    reg = build_momo_registry()
    report = reg.freeze()

    viz_payload = export_visualizer_payload(reg)
    agent_bundle_payload = export_agent_executor_bundle(reg)
    mogents_payload = export_mogents_contracts(reg)
    motions_payload = export_motions_manifest(reg)

    dist_dir = ROOT / "dist"
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    shutil.copytree(ROOT / "site", dist_dir, ignore=shutil.ignore_patterns("generated"))
    gen_dir = dist_dir / "generated"
    gen_dir.mkdir()
    (gen_dir / "story.js").write_text(
        f"export const MONET_DATA = {json.dumps(viz_payload, ensure_ascii=False)};\n",
        encoding="utf-8",
    )

    contracts_dir = dist_dir / "contracts"
    contracts_dir.mkdir(parents=True, exist_ok=True)
    (contracts_dir / "monet_visualizer.json").write_text(
        json.dumps(viz_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (contracts_dir / "mogents_agent_bundle.json").write_text(
        json.dumps(agent_bundle_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (contracts_dir / "mogents_contracts.json").write_text(
        json.dumps(mogents_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (contracts_dir / "motions_manifest.json").write_text(
        json.dumps(motions_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(
        f"[Monet] Verified & built successfully: "
        f"{report.supernode_count} supernodes, "
        f"{report.choice_branch_count} player-input chords, "
        f"{len(agent_bundle_payload['choice_execution_templates'])} agent execution plans, "
        f"{report.motion_count} motions, "
        f"{report.visage_count} visages, "
        f"{report.effector_count} effectors, "
        f"endings={list(report.reachable_endings)} -> {dist_dir}"
    )


if __name__ == "__main__":
    build()
