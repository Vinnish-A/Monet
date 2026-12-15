"""Local HTTP server for Monet's interactive Visualizer + Live Breakpoint Debugger (`monet debug-server`)."""
from __future__ import annotations

from dataclasses import asdict
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
from typing import Any
from urllib.parse import urlparse

from .catalog.momo import build_momo_registry
from .debugger import MonetDebugger
from .errors import MonetError
from .exporters import export_visualizer_payload


class MonetDebugHTTPServer:
    """Thread-safe local workbench serving `Monet/site/` and `/api/debug/*` endpoints."""

    def __init__(self, host: str = "127.0.0.1", port: int = 19121, seed: int = 20261213) -> None:
        self.host = host
        self.port = port
        self.reg = build_momo_registry(freeze=True)
        self.debugger = MonetDebugger(self.reg, seed=seed)
        self.lock = threading.Lock()
        self.site_dir = Path(__file__).resolve().parent.parent / "site"
        data = json.dumps(export_visualizer_payload(self.reg), ensure_ascii=False)
        self.bundle = f"export const MONET_DATA = {data};\n".encode("utf-8")

    def make_handler(self) -> type[SimpleHTTPRequestHandler]:
        bundle = self.bundle
        dbg = self.debugger
        lock = self.lock
        site_dir = str(self.site_dir)

        class Handler(SimpleHTTPRequestHandler):
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                super().__init__(*args, directory=site_dir, **kwargs)

            def log_message(self, fmt: str, *args: Any) -> None:
                return  # Zero player text logging

            def _send_json(self, status_code: int, data: dict[str, Any]) -> None:
                raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self.send_response(status_code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def _read_json(self) -> dict[str, Any]:
                length = int(self.headers.get("Content-Length", "0") or "0")
                if length <= 0:
                    return {}
                return json.loads(self.rfile.read(length).decode("utf-8"))

            def do_GET(self) -> None:
                parsed = urlparse(self.path)
                if parsed.path == "/generated/story.js":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/javascript; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", str(len(bundle)))
                    self.end_headers()
                    self.wfile.write(bundle)
                    return
                if parsed.path == "/api/debug/status":
                    with lock:
                        self._send_json(200, {"ok": True, **dbg.status()})
                    return
                super().do_GET()

            def do_POST(self) -> None:
                parsed = urlparse(self.path)
                try:
                    body = self._read_json()
                    with lock:
                        if parsed.path == "/api/debug/jump-stage":
                            st = dbg.jump_to_stage(int(body["act"]), overrides=body.get("overrides"))
                            self._send_json(200, {"ok": True, "debugger": st})
                        elif parsed.path == "/api/debug/jump-scene":
                            st = dbg.jump_to_scene(str(body["node_id"]), overrides=body.get("overrides"))
                            self._send_json(200, {"ok": True, "debugger": st})
                        elif parsed.path == "/api/debug/set-state":
                            st = dbg.set_state_var(str(body["key"]), str(body["value"]))
                            self._send_json(200, {"ok": True, "debugger": st})
                        elif parsed.path == "/api/debug/breakpoints/add":
                            bp = dbg.add_breakpoint(
                                body["kind"],
                                str(body["target"]),
                                note=str(body.get("note", "")),
                            )
                            self._send_json(200, {"ok": True, "breakpoint": asdict(bp), "debugger": dbg.status()})
                        elif parsed.path == "/api/debug/breakpoints/remove":
                            removed = dbg.remove_breakpoint(str(body["bp_id"]))
                            self._send_json(200, {"ok": True, "removed": removed, "debugger": dbg.status()})
                        elif parsed.path == "/api/debug/breakpoints/clear":
                            dbg.clear_breakpoints()
                            self._send_json(200, {"ok": True, "debugger": dbg.status()})
                        elif parsed.path == "/api/debug/step":
                            res = dbg.step_input(
                                channel=str(body.get("channel", "public")),
                                text=str(body.get("text", "")),
                                window_tag=body.get("window_tag"),
                                player_name=body.get("player_name"),
                                day0_seen=body.get("day0_seen"),
                                paid=body.get("paid", False),
                            )
                            self._send_json(200, {"ok": True, **res})
                        elif parsed.path == "/api/debug/resume":
                            self._send_json(200, {"ok": True, **dbg.resume_pending()})
                        elif parsed.path == "/api/debug/abort":
                            self._send_json(200, {"ok": True, **dbg.abort_pending()})
                        elif parsed.path == "/api/debug/step-back":
                            self._send_json(200, {"ok": True, **dbg.step_back()})
                        else:
                            self._send_json(404, {"ok": False, "error": f"Unknown route {parsed.path}"})
                except MonetError as exc:
                    self._send_json(400, {"ok": False, "error": type(exc).__name__, "detail": str(exc)})
                except Exception as exc:
                    self._send_json(500, {"ok": False, "error": type(exc).__name__, "detail": str(exc)})

        return Handler

    def serve_forever(self) -> None:
        httpd = ThreadingHTTPServer((self.host, self.port), self.make_handler())
        print(f"Monet Breakpoint Debug Workbench listening on http://{self.host}:{self.port}", flush=True)
        httpd.serve_forever()
