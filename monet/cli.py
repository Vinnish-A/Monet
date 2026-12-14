"""Command-line interface for Monet (`python3 -m monet check | export | debug-server`)."""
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
        description="Monet 剧情状态图、阶段角色卡编译与断点调试工具",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check", help="冻结并校验 Momo v5 全部 40 个剧情节点与状态域")

    exp_p = sub.add_parser("export", help="导出 Mogents、Motions 与可视化工作台 JSON 数据包")
    exp_p.add_argument("--out-dir", type=Path, default=Path("dist/contracts"), help="输出目录")

    dbg_p = sub.add_parser("debug-server", help="启动 Monet 交互式分阶段/逐场景断点调试工作台")
    dbg_p.add_argument("--host", type=str, default="127.0.0.1", help="监听地址")
    dbg_p.add_argument("--port", type=int, default=19121, help="监听端口")
    dbg_p.add_argument("--seed", type=int, default=20261213, help="初始随机种子")

    args = parser.parse_args(argv)

    if args.cmd == "debug-server":
        from .debug_server import MonetDebugHTTPServer

        srv = MonetDebugHTTPServer(host=args.host, port=args.port, seed=args.seed)
        srv.serve_forever()
        return 0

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
        viz_payload = export_visualizer_payload(reg)
        (out_dir / "monet_visualizer.json").write_text(
            json.dumps(viz_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        site_gen = Path(__file__).resolve().parent.parent / "site" / "generated"
        if site_gen.is_dir():
            (site_gen / "monet_bundle.js").write_text(
                f"export const MONET_DATA = {json.dumps(viz_payload, ensure_ascii=False)};\n",
                encoding="utf-8",
            )
        print(f"Exported verified bundles to {out_dir.resolve()}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
