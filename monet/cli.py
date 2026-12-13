"""Command-line interface for Monet (`python3 -m monet check | export`)."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from .catalog.momo_v5 import build_momo_v5_registry
from .exporters import (
    export_agent_executor_bundle,
    export_mogents_contracts,
    export_motions_manifest,
    export_visualizer_payload,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="monet",
        description="Monet authoritative narrative & persona orchestration registry compiler",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check", help="Freeze and run exhaustive finite-state verification on Momo v5 registry")

    exp_p = sub.add_parser("export", help="Compile and write Mogents, Motions, and Visualizer JSON bundles")
    exp_p.add_argument("--out-dir", type=Path, default=Path("dist/contracts"), help="Target output directory")

    args = parser.parse_args(argv)
    reg = build_momo_v5_registry()
    report = reg.freeze()

    if args.cmd == "check":
        print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "export":
        out_dir: Path = args.out_dir
        out_dir.mkdir(parents=True, exist_ok=True)

        (out_dir / "mogents_agent_bundle.json").write_text(
            json.dumps(export_agent_executor_bundle(reg), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (out_dir / "mogents_contracts.json").write_text(
            json.dumps(export_mogents_contracts(reg), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (out_dir / "motions_manifest.json").write_text(
            json.dumps(export_motions_manifest(reg), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (out_dir / "monet_visualizer.json").write_text(
            json.dumps(export_visualizer_payload(reg), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Exported verified bundles to {out_dir.resolve()}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
