#!/usr/bin/env python3
"""
JMT_CONTENT_GENERATOR — Zero-Dependency Local Web Studio Server (MIT, localhost only).
Run: python3 studio/server.py (or npm run studio) -> http://127.0.0.1:8765
"""

from __future__ import annotations

import json
import mimetypes
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from engine.config import OUTPUT_DIR, build_subprocess_env, list_series_ids, load_series
from engine.export_bundle import export_study_pack_zip
from engine.social_calendar import export_social_calendar_csv

STUDIO_DIR = Path(__file__).resolve().parent
JOBS: dict[str, dict[str, Any]] = {}


def _scan_series_catalog() -> list[dict[str, Any]]:
    catalog = []
    for sid in list_series_ids():
        cfg = load_series(sid)
        out_dir = OUTPUT_DIR / sid
        mp4s = len(list(out_dir.glob("*.mp4"))) if out_dir.exists() else 0
        guides = len(list(out_dir.glob("*_study_guide.html"))) if out_dir.exists() else 0
        socials = len(list(out_dir.glob("social/*/social_manifest.json"))) if out_dir.exists() else 0
        shorts = len(list(out_dir.glob("shorts/*_short_9x16.mp4"))) if out_dir.exists() else 0
        catalog.append({
            "seriesId": sid,
            "title": cfg["title"],
            "template": cfg["template"],
            "sourceLang": cfg.get("sourceLang", "en"),
            "episodeCount": len(cfg.get("episodes", [])),
            "rendered": {"mp4": mp4s, "html": guides, "social": socials, "shorts": shorts},
        })
    return catalog


def _run_background_job(job_id: str, cmd: list[str]) -> None:
    JOBS[job_id]["status"] = "running"
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(ROOT_DIR),
            env=build_subprocess_env(),
            capture_output=True,
            text=True,
        )
        JOBS[job_id]["exitCode"] = proc.returncode
        JOBS[job_id]["output"] = (proc.stdout + "\n" + proc.stderr)[-4000:]
        JOBS[job_id]["status"] = "done" if proc.returncode == 0 else "failed"
    except Exception as exc:
        JOBS[job_id]["status"] = "failed"
        JOBS[job_id]["output"] = str(exc)


class StudioHandler(BaseHTTPRequestHandler):
    def _send_json(self, data: Any, status: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            html_bytes = (STUDIO_DIR / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)
            return

        if path == "/api/catalog":
            self._send_json({"series": _scan_series_catalog(), "jobs": list(JOBS.values())[-15:]})
            return

        if path.startswith("/api/series/"):
            sid = path.split("/api/series/", 1)[1].strip("/")
            try:
                cfg = load_series(sid)
                self._send_json(cfg)
            except FileNotFoundError as exc:
                self._send_json({"error": str(exc)}, status=404)
            return

        if path.startswith("/output/"):
            rel = urllib.parse.unquote(path[len("/output/") :])
            target = (OUTPUT_DIR / rel).resolve()
            if OUTPUT_DIR.resolve() in target.parents and target.exists() and target.is_file():
                mime, _ = mimetypes.guess_type(str(target))
                data = target.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mime or "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self._send_json({"error": "File not found"}, status=404)
            return

        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}") if length else {}

        if self.path == "/api/export-calendar":
            out_path, count = export_social_calendar_csv(OUTPUT_DIR / "social_calendar_30d.csv")
            self._send_json({"ok": True, "count": count, "path": str(out_path)})
            return

        if self.path == "/api/export-bundle":
            sid = body.get("seriesId", "")
            try:
                zp, count = export_study_pack_zip(sid)
                self._send_json({"ok": True, "count": count, "path": str(zp)})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return

        if self.path == "/api/run":
            action = body.get("action", "social")
            sid = body.get("seriesId", "")
            ep = int(body.get("episode", 1))
            cmd = [sys.executable, "engine/generate.py", "--series", sid, "--episode", str(ep), "--bundle", ".cache/bundle"]
            if action == "social":
                cmd.extend(["--patch-section", "social", "--social-formats", "ig_4x5"])
            elif action == "short":
                cmd.extend(["--patch-section", "short"])
            elif action == "prep":
                cmd.append("--prep-only")
            job_id = f"job_{int(time.time() * 1000)}"
            JOBS[job_id] = {"id": job_id, "seriesId": sid, "episode": ep, "action": action, "status": "queued", "output": ""}
            threading.Thread(target=_run_background_job, args=(job_id, cmd), daemon=True).start()
            self._send_json({"ok": True, "job": JOBS[job_id]})
            return

        self._send_json({"error": "Not found"}, status=404)

    def log_message(self, format: str, *args: Any) -> None:
        return  # Keep console clean


def main() -> None:
    port = 8765
    server = ThreadingHTTPServer(("127.0.0.1", port), StudioHandler)
    print(f"🎬 JMT Content Studio running at http://127.0.0.1:{port} (Press Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped JMT Content Studio.")


if __name__ == "__main__":
    main()
