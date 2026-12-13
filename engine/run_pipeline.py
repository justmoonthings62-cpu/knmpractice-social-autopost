#!/usr/bin/env python3
"""
Fault-Tolerant, Hardware-Auto-Tuned, Pre-Bundled Parallel Batch Runner for ANY Series.
1. Benchmarks CPU cores & system RAM at startup to auto-select safe, fast worker counts.
2. Bundles Remotion once into .cache/bundle with a live symlink to public/.
3. Runs prep (Research + LLM + Quality Gate + SVG QA + SFX + TTS + SRT + HTML + SEO) across --prep-workers.
4. Overlaps rendering across --render-workers while continuing if any single episode fails.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from engine.config import CACHE_DIR, PUBLIC_DIR, REMOTION_BIN, build_subprocess_env

BUNDLE_DIR = CACHE_DIR / "bundle"


def detect_hardware_profile() -> tuple[int, float, int, int, int]:
    """Return (cpu_cores, ram_gb, rec_prep_workers, rec_render_workers, rec_render_concurrency)."""
    ncpu = os.cpu_count() or 8
    ram_gb = 16.0
    try:
        if sys.platform == "darwin":
            raw = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip()
            ram_gb = int(raw) / (1024 ** 3)
        elif hasattr(os, "sysconf"):
            ram_gb = (os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")) / (1024 ** 3)
    except Exception:
        pass

    rec_prep = 3 if (ncpu >= 10 and ram_gb >= 24) else 2
    rec_render = 2 if (ncpu >= 12 and ram_gb >= 32) else 1
    rec_conc = max(2, min(6, ncpu // rec_render))
    return ncpu, round(ram_gb, 1), rec_prep, rec_render, rec_conc


def _run(cmd: list[str], env: dict[str, str]) -> None:
    subprocess.run(cmd, check=True, env=env, cwd=str(ROOT_DIR), stdin=subprocess.DEVNULL)


def ensure_bundle(env: dict[str, str], rebuild: bool = False) -> Path:
    if rebuild or not (BUNDLE_DIR / "index.html").exists():
        print(f"📦 Bundling Remotion once -> {BUNDLE_DIR}...")
        BUNDLE_DIR.parent.mkdir(parents=True, exist_ok=True)
        _run([REMOTION_BIN, "bundle", "src/index.ts", "--out-dir", str(BUNDLE_DIR)], env)
    bundle_public = BUNDLE_DIR / "public"
    if bundle_public.is_symlink():
        bundle_public.unlink()
    elif bundle_public.exists():
        shutil.rmtree(bundle_public)
    bundle_public.symlink_to(PUBLIC_DIR.resolve())
    return BUNDLE_DIR


def main() -> None:
    ncpu, ram_gb, rec_prep, rec_render, rec_conc = detect_hardware_profile()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--series", type=str, required=True, help="Series ID or JSON path")
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--skip-existing", action="store_true")
    parser.add_argument("--rebuild-bundle", action="store_true")
    parser.add_argument("--research-30d", action="store_true", help="Ground each episode with live 30-day community signals")
    parser.add_argument("--style-profile", type=str, default="", help="Override script quality style profile")
    parser.add_argument("--prep-workers", type=int, default=0, help=f"0 = auto-tuned ({rec_prep})")
    parser.add_argument("--render-workers", type=int, default=0, help=f"0 = auto-tuned ({rec_render})")
    parser.add_argument("--render-concurrency", type=int, default=0, help=f"0 = auto-tuned ({rec_conc})")
    parser.add_argument("--tts-mode", type=str, default="auto", choices=["auto", "azure", "edge", "offline"])
    parser.add_argument("--llm-mode", type=str, default="auto", choices=["auto", "gemini", "local"])
    args = parser.parse_args()

    if args.start > args.end:
        raise ValueError("--start must be <= --end")

    env = build_subprocess_env()
    t0 = time.monotonic()
    bundle_dir = ensure_bundle(env, rebuild=args.rebuild_bundle)

    prep_workers = args.prep_workers if args.prep_workers > 0 else rec_prep
    render_workers = args.render_workers if args.render_workers > 0 else rec_render
    per_render_conc = (
        args.render_concurrency if args.render_concurrency > 0 else max(2, min(6, ncpu // render_workers))
    )

    episodes = list(range(args.start, args.end + 1))
    print(
        f"🖥️  Hardware Auto-Tune: {ncpu} cores, {ram_gb} GB RAM -> "
        f"prep_workers={prep_workers}, render_workers={render_workers}, concurrency={per_render_conc}"
    )
    print(f"⚡ Batch [{args.series}] EP{args.start:03d}..EP{args.end:03d}")

    def _prep(ep: int) -> None:
        cmd = [
            sys.executable, "engine/generate.py",
            "--series", args.series, "--episode", str(ep),
            "--prep-only", "--tts-mode", args.tts_mode, "--llm-mode", args.llm_mode,
        ]
        if args.skip_existing:
            cmd.append("--skip-existing")
        if args.research_30d:
            cmd.append("--research-30d")
        if args.style_profile:
            cmd.extend(["--style-profile", args.style_profile])
        _run(cmd, env)

    def _render(ep: int) -> None:
        cmd = [
            sys.executable, "engine/generate.py",
            "--series", args.series, "--episode", str(ep),
            "--render-only", "--bundle", str(bundle_dir),
            "--concurrency", str(per_render_conc),
        ]
        if args.skip_existing:
            cmd.append("--skip-existing")
        _run(cmd, env)

    failed: list[tuple[int, str, str]] = []
    with ThreadPoolExecutor(max_workers=prep_workers) as prep_pool, ThreadPoolExecutor(
        max_workers=render_workers
    ) as render_pool:
        prep_futs = {prep_pool.submit(_prep, ep): ep for ep in episodes}
        render_futs = {}
        for fut in as_completed(prep_futs):
            ep = prep_futs[fut]
            try:
                fut.result()
            except Exception as exc:
                print(f"❌ EP{ep:03d} prep failed ({exc}); continuing batch...")
                failed.append((ep, "prep", str(exc)))
                continue
            print(f"🎬 EP{ep:03d} prep ready -> queued for render")
            render_futs[render_pool.submit(_render, ep)] = ep

        for rfut in as_completed(render_futs):
            ep = render_futs[rfut]
            try:
                rfut.result()
                print(f"✅ EP{ep:03d} rendered.")
            except Exception as exc:
                print(f"❌ EP{ep:03d} render failed ({exc}); continuing batch...")
                failed.append((ep, "render", str(exc)))

    elapsed_min = (time.monotonic() - t0) / 60
    print(f"\n🏁 Batch finished in {elapsed_min:.1f} min | succeeded={len(episodes) - len(failed)}/{len(episodes)}")
    if failed:
        print("Failed episodes:")
        for ep, stage, err in failed:
            print(f"  - EP{ep:03d} ({stage}): {err}")
        sys.exit(1)


if __name__ == "__main__":
    main()
