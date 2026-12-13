#!/usr/bin/env python3
"""
Commercial-Safe ($0, MIT / Apache-2.0) 3D Die-Cut Sticker Pack Generator.

Combines 3 commercial-safe backends into one unified transparent vinyl die-cut pipeline:
  1. fluent3d   : Microsoft Fluent Emoji 3D PNGs (MIT License, 1,500+ studio-lit 3D assets)
  2. mflux      : Local Apple Silicon FLUX.1-schnell (Apache-2.0, $0 offline AI diffusion)
  3. procedural : 100% offline pure-Python Pillow 3D-shaded vector emblem renderer (MIT)
  + from-image  : Converts any local CC0/personal PNG/JPG into a matching die-cut vinyl sticker

All outputs are saved to public/stickers/<name>.png as 512x512 transparent RGBA PNGs
with a crisp white vinyl die-cut border and soft studio drop shadow.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
from collections import deque
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter

try:
    from .config import CACHE_DIR, PUBLIC_DIR
except ImportError:
    ROOT = Path(__file__).resolve().parent.parent
    PUBLIC_DIR = ROOT / "public"
    CACHE_DIR = ROOT / ".cache"

STICKERS_DIR = PUBLIC_DIR / "stickers"
RAW_CACHE_DIR = CACHE_DIR / "stickers_raw"

# Official Microsoft Fluent UI Emoji 3D repo (MIT License)
FLUENT_3D_BASE = (
    "https://raw.githubusercontent.com/microsoft/fluentui-emoji/main/assets"
)

# Curated MIT Fluent 3D assets mapped to Dutch Inburgering A2 & KNM curriculum topics:
# slug -> (Fluent folder name, file stem, curriculum keywords, procedural shape)
FLUENT_3D_CATALOG: dict[str, tuple[str, str, list[str], str]] = {
    "healthcare": ("Stethoscope", "stethoscope_3d.png", ["health", "huisarts", "doctor", "medical"], "cross"),
    "housing": ("House", "house_3d.png", ["house", "housing", "rent", "huur", "gemeente", "bsn"], "house"),
    "transport": ("Bicycle", "bicycle_3d.png", ["bike", "fiets", "cycle", "transport"], "arrow"),
    "time_clock": ("Alarm clock", "alarm_clock_3d.png", ["time", "clock", "half drie", "uur", "laat"], "clock"),
    "work_ona": ("Briefcase", "briefcase_3d.png", ["work", "ona", "job", "cv", "office", "contract"], "check"),
    "grammar_chat": ("Speech balloon", "speech_balloon_3d.png", ["grammar", "want", "omdat", "spreken", "phrase"], "chat"),
    "exam_pass": ("Graduation cap", "graduation_cap_3d.png", ["exam", "duo", "inburgering", "pass", "cta"], "star"),
    "culture_nl": ("Tulip", "tulip_3d.png", ["culture", "history", "holiday", "koningsdag", "netherlands"], "star"),
    "recycling": ("Recycling symbol", "recycling_symbol_3d.png", ["waste", "bin", "afval", "gft", "pmd", "recycle"], "check"),
    "train_ns": ("High-speed train", "high-speed_train_3d.png", ["train", "ns", "ov-chipkaart", "station", "uitchecken"], "arrow"),
    "money_tax": ("Money bag", "money_bag_3d.png", ["tax", "belasting", "salary", "eigen risico", "toeslag", "euro"], "star"),
    "books_study": ("Books", "books_3d.png", ["lezen", "reading", "study", "vocabulary", "book", "course"], "chat"),
    "calendar_deadline": ("Calendar", "calendar_3d.png", ["deadline", "30 days", "4 months", "appointment", "afspraak"], "clock"),
    "hospital_112": ("Ambulance", "ambulance_3d.png", ["112", "emergency", "huisartsenpost", "hospital", "spoed"], "cross"),
    "mail_duo": ("Envelope", "envelope_3d.png", ["schrijven", "email", "letter", "brief", "duo", "digid"], "chat"),
    "headphones_listen": ("Headphone", "headphone_3d.png", ["luisteren", "listening", "audio", "podcast", "dialogue"], "star"),
}

PROCEDURAL_PALETTES: dict[str, tuple[tuple[int, int, int], tuple[int, int, int]]] = {
    "cross": ((234, 88, 12), (194, 65, 12)),
    "house": ((11, 46, 120), (30, 64, 175)),
    "clock": ((234, 88, 12), (154, 52, 18)),
    "check": ((16, 185, 129), (5, 150, 105)),
    "star": ((245, 158, 11), (217, 119, 6)),
    "chat": ((37, 99, 235), (29, 78, 216)),
    "arrow": ((234, 179, 8), (202, 138, 4)),
}


def make_diecut_sticker(
    src_path: str | Path,
    dst_path: str | Path,
    *,
    size: int = 512,
    border_px: int = 19,
    remove_white_bg: bool = True,
) -> Path:
    """
    Convert any PNG/JPG into a crisp transparent 512x512 die-cut vinyl sticker PNG
    with a thick white sticker backing and soft studio drop shadow.
    Uses edge flood-fill when removing solid white backgrounds so interior white highlights stay intact.
    """
    dst = Path(dst_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src_path).convert("RGBA")
    w, h = im.size

    # Check if image already has meaningful transparency
    alpha_band = im.getchannel("A")
    min_a, _ = alpha_band.getextrema()
    has_alpha = min_a < 200

    if remove_white_bg and not has_alpha:
        pix = im.load()
        visited = bytearray(w * h)
        q: deque[tuple[int, int]] = deque()

        def is_bg(r: int, g: int, b: int) -> bool:
            return r >= 235 and g >= 235 and b >= 235 and (max(r, g, b) - min(r, g, b)) <= 18

        for x in range(w):
            for y in (0, h - 1):
                r, g, b, _ = pix[x, y]
                if is_bg(r, g, b):
                    idx = y * w + x
                    if not visited[idx]:
                        visited[idx] = 1
                        q.append((x, y))
        for y in range(h):
            for x in (0, w - 1):
                r, g, b, _ = pix[x, y]
                if is_bg(r, g, b):
                    idx = y * w + x
                    if not visited[idx]:
                        visited[idx] = 1
                        q.append((x, y))

        while q:
            cx, cy = q.popleft()
            for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if 0 <= nx < w and 0 <= ny < h:
                    idx = ny * w + nx
                    if not visited[idx]:
                        r, g, b, _ = pix[nx, ny]
                        if is_bg(r, g, b):
                            visited[idx] = 1
                            q.append((nx, ny))

        new_alpha = Image.new("L", (w, h), 255)
        apix = new_alpha.load()
        for y in range(h):
            row = y * w
            for x in range(w):
                if visited[row + x]:
                    apix[x, y] = 0
        new_alpha = new_alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.0))
        im.putalpha(new_alpha)

    # Trim to foreground bounding box
    bbox = im.getchannel("A").getbbox()
    if bbox:
        im = im.crop(bbox)

    inner = size - 72
    im.thumbnail((inner, inner), Image.Resampling.LANCZOS)
    fw, fh = im.size

    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ox = (size - fw) // 2
    oy = (size - fh) // 2

    # White vinyl die-cut backing
    fg_alpha = Image.new("L", (size, size), 0)
    fg_alpha.paste(im.getchannel("A"), (ox, oy))
    # MaxFilter requires odd kernel size >= 3
    k = max(3, border_px | 1)
    border_mask = fg_alpha.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(1.5))
    border_mask = border_mask.point(lambda p: 255 if p > 80 else int(p * 3.1))

    # Soft studio drop shadow
    shadow_mask = border_mask.filter(ImageFilter.GaussianBlur(10))
    shadow = Image.new("RGBA", (size, size), (15, 23, 42, 0))
    shadow.putalpha(shadow_mask.point(lambda p: int(p * 0.28)))
    canvas.alpha_composite(shadow, (0, 8))

    white_backing = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    white_backing.putalpha(border_mask)
    canvas.alpha_composite(white_backing)

    canvas.alpha_composite(im, (ox, oy))
    canvas.save(dst, "PNG", optimize=True)
    return dst


def generate_procedural_raw(shape: str, raw_out: Path, size: int = 512) -> Path:
    """
    100% offline, MIT-clean procedural 3D-shaded vinyl badge generator using Pillow.
    Zero network, zero GPU, guaranteed fallback.
    """
    raw_out.parent.mkdir(parents=True, exist_ok=True)
    c_top, c_bot = PROCEDURAL_PALETTES.get(shape, PROCEDURAL_PALETTES["star"])
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Rounded 3D squircle base with vertical gradient
    pad = 56
    grad = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gpix = grad.load()
    for y in range(pad, size - pad):
        t = (y - pad) / max(1, (size - 2 * pad))
        r = int(c_top[0] * (1 - t) + c_bot[0] * t)
        g = int(c_top[1] * (1 - t) + c_bot[1] * t)
        b = int(c_top[2] * (1 - t) + c_bot[2] * t)
        for x in range(pad, size - pad):
            gpix[x, y] = (r, g, b, 255)

    mask = Image.new("L", (size, size), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle([pad, pad, size - pad, size - pad], radius=96, fill=255)
    img.paste(grad, (0, 0), mask)

    # Glossy top rim highlight
    gloss = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(gloss)
    gdraw.ellipse([pad + 26, pad + 18, size - pad - 26, size // 2 + 10], fill=(255, 255, 255, 48))
    gloss = gloss.filter(ImageFilter.GaussianBlur(12))
    img.alpha_composite(gloss)

    # Crisp centered white geometric icon
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2
    white = (255, 255, 255, 255)

    if shape == "cross":
        draw.rounded_rectangle([cx - 34, cy - 105, cx + 34, cy + 105], radius=18, fill=white)
        draw.rounded_rectangle([cx - 105, cy - 34, cx + 105, cy + 34], radius=18, fill=white)
    elif shape == "house":
        draw.polygon([(cx, cy - 108), (cx - 110, cy - 12), (cx + 110, cy - 12)], fill=white)
        draw.rounded_rectangle([cx - 82, cy - 18, cx + 82, cy + 102], radius=14, fill=white)
        draw.rounded_rectangle([cx - 24, cy + 28, cx + 24, cy + 102], radius=8, fill=c_bot + (255,))
    elif shape == "clock":
        draw.ellipse([cx - 98, cy - 98, cx + 98, cy + 98], outline=white, width=22)
        draw.line([(cx, cy), (cx, cy + 56)], fill=white, width=20)
        draw.line([(cx, cy), (cx + 46, cy - 26)], fill=white, width=20)
        draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=white)
    elif shape == "check":
        draw.line([(cx - 82, cy + 8), (cx - 22, cy + 68), (cx + 90, cy - 58)], fill=white, width=32, joint="curve")
    elif shape == "chat":
        draw.rounded_rectangle([cx - 104, cy - 74, cx + 104, cy + 58], radius=34, fill=white)
        draw.polygon([(cx - 48, cy + 54), (cx - 76, cy + 106), (cx + 2, cy + 54)], fill=white)
    elif shape == "arrow":
        draw.line([(cx - 88, cy), (cx + 76, cy)], fill=white, width=30)
        draw.line([(cx + 16, cy - 64), (cx + 82, cy), (cx + 16, cy + 64)], fill=white, width=30, joint="curve")
    else:  # star
        pts: list[tuple[float, float]] = []
        for i in range(10):
            ang = math.radians(i * 36 - 90)
            rad = 108 if i % 2 == 0 else 48
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        draw.polygon(pts, fill=white)

    img.save(raw_out, "PNG")
    return raw_out


def fetch_fluent_3d(folder_name: str, filename: str, raw_out: Path) -> Path:
    """Download an official MIT-licensed Microsoft Fluent 3D PNG asset."""
    raw_out.parent.mkdir(parents=True, exist_ok=True)
    if raw_out.exists() and raw_out.stat().st_size > 1000:
        return raw_out
    enc_folder = urllib.parse.quote(folder_name)
    url = f"{FLUENT_3D_BASE}/{enc_folder}/3D/{filename}"
    req = urllib.request.Request(url, headers={"User-Agent": "JMT-Sticker-Generator/1.0 (MIT)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read()
    raw_out.write_bytes(data)
    return raw_out


def generate_mflux_raw(prompt: str, raw_out: Path) -> Path:
    """
    Generate a custom 3D vinyl sticker locally on Apple Silicon using mflux (MIT) + FLUX.1-schnell (Apache-2.0).
    """
    mflux_bin = shutil.which("mflux-generate")
    if not mflux_bin:
        raise RuntimeError(
            "mflux-generate not installed. Install with: pip install mflux (MIT, uses Apache-2.0 FLUX.1-schnell)."
        )
    raw_out.parent.mkdir(parents=True, exist_ok=True)
    full_prompt = (
        f"Single centered 3D matte-glossy vinyl sticker icon of {prompt}, "
        "bold Dutch orange and deep navy palette, studio rim lighting, generous white margin on pure solid #FFFFFF white background, "
        "no text, no letters, no numbers, no watermark"
    )
    subprocess.run(
        [
            mflux_bin,
            "--model", "schnell",
            "--prompt", full_prompt,
            "--steps", "4",
            "--width", "512",
            "--height", "512",
            "--output", str(raw_out),
        ],
        check=True,
    )
    return raw_out


def build_sticker(
    slug: str,
    *,
    backend: str = "auto",
    prompt: str = "",
    from_image: str | Path | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Build one transparent 512x512 die-cut sticker in public/stickers/<slug>.png."""
    STICKERS_DIR.mkdir(parents=True, exist_ok=True)
    RAW_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    dst = STICKERS_DIR / f"{slug}.png"

    if dst.exists() and not overwrite:
        return {
            "slug": slug,
            "file": f"stickers/{dst.name}",
            "backend": "existing",
            "license": "Commercial-Safe (MIT / CC0 / Session Asset)",
            "bytes": dst.stat().st_size,
        }

    used_backend = backend
    license_label = "MIT"

    if from_image:
        make_diecut_sticker(from_image, dst)
        used_backend = "from_image"
        license_label = "User/CC0-Provided"
    elif backend == "mflux":
        raw = generate_mflux_raw(prompt or slug.replace("_", " "), RAW_CACHE_DIR / f"{slug}_mflux.png")
        make_diecut_sticker(raw, dst)
        used_backend = "mflux_flux_schnell"
        license_label = "Apache-2.0 (FLUX.1-schnell)"
    elif backend == "procedural":
        shape = FLUENT_3D_CATALOG.get(slug, ("", "", [], "star"))[3]
        raw = generate_procedural_raw(shape, RAW_CACHE_DIR / f"{slug}_proc.png")
        make_diecut_sticker(raw, dst, remove_white_bg=False)
        used_backend = "procedural_pillow"
        license_label = "MIT (Procedural)"
    else:
        # Auto waterfall: fluent3d (MIT) -> procedural (MIT offline fallback)
        meta = FLUENT_3D_CATALOG.get(slug)
        if meta:
            folder, fname, _, shape = meta
            try:
                raw = fetch_fluent_3d(folder, fname, RAW_CACHE_DIR / f"{slug}_fluent.png")
                make_diecut_sticker(raw, dst, remove_white_bg=False)
                used_backend = "fluent3d"
                license_label = "MIT (Microsoft Fluent UI Emoji 3D)"
            except Exception as exc:
                print(f"  ⚠ fluent3d fetch failed for {slug} ({exc}); falling back to offline procedural...")
                raw = generate_procedural_raw(shape, RAW_CACHE_DIR / f"{slug}_proc.png")
                make_diecut_sticker(raw, dst, remove_white_bg=False)
                used_backend = "procedural_pillow"
                license_label = "MIT (Procedural Fallback)"
        else:
            raw = generate_procedural_raw("star", RAW_CACHE_DIR / f"{slug}_proc.png")
            make_diecut_sticker(raw, dst, remove_white_bg=False)
            used_backend = "procedural_pillow"
            license_label = "MIT (Procedural)"

    return {
        "slug": slug,
        "file": f"stickers/{dst.name}",
        "backend": used_backend,
        "license": license_label,
        "bytes": dst.stat().st_size,
    }


def build_curriculum_pack(*, backend: str = "auto", overwrite: bool = False) -> dict[str, Any]:
    """Ensure all 16 Dutch Inburgering A2 & KNM curriculum stickers exist and write pack_manifest.json."""
    entries: list[dict[str, Any]] = []
    for slug in FLUENT_3D_CATALOG:
        info = build_sticker(slug, backend=backend, overwrite=overwrite)
        info["keywords"] = FLUENT_3D_CATALOG[slug][2]
        entries.append(info)
        print(f"  ✓ {info['file']} [{info['backend']} · {info['bytes'] // 1024} KB]")

    manifest = {
        "packName": "knmpractice.nl Dutch Inburgering A2 & KNM 3D Sticker Pack",
        "commercialSafePolicy": "100% Commercial-Safe ($0, MIT / Apache-2.0 / CC0)",
        "stickerCount": len(entries),
        "stickers": entries,
    }
    manifest_path = STICKERS_DIR / "pack_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def _slugify(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return s or "sticker"


def build_bulk_fluent_pack(target_count: int = 250, *, workers: int = 10) -> dict[str, Any]:
    """
    Build a commercial-safe (MIT) 3D die-cut sticker pack of `target_count` PNGs in public/stickers/.
    Keeps all existing stickers in public/stickers/ and fills remaining slots from Microsoft's official
    MIT-licensed `fluentui-emoji` 3D catalog, converting every asset into a uniform 512x512 die-cut PNG.
    """
    STICKERS_DIR.mkdir(parents=True, exist_ok=True)
    RAW_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # Start with any already-present stickers (e.g., the 16 curriculum hero stickers)
    existing_pngs = sorted(p for p in STICKERS_DIR.glob("*.png"))
    entries_by_slug: dict[str, dict[str, Any]] = {}
    for p in existing_pngs:
        slug = p.stem
        kws = FLUENT_3D_CATALOG.get(slug, ("", "", slug.split("_"), "star"))[2]
        entries_by_slug[slug] = {
            "slug": slug,
            "file": f"stickers/{p.name}",
            "backend": "existing",
            "license": "Commercial-Safe (MIT / CC0 / Session Asset)",
            "keywords": kws,
            "bytes": p.stat().st_size,
        }

    needed = max(0, target_count - len(entries_by_slug))
    if needed > 0:
        # Fetch full asset directory listing from Microsoft Fluent UI Emoji (MIT License)
        api_url = "https://api.github.com/repos/microsoft/fluentui-emoji/git/trees/main?recursive=1"
        req = urllib.request.Request(api_url, headers={"User-Agent": "JMT-Sticker-Generator/1.0 (MIT)"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            tree_data = json.loads(resp.read().decode("utf-8"))

        # Collect direct `assets/<Folder>/3D/<file>_3d.png` paths (skips skin-tone subfolders cleanly)
        candidates: list[tuple[str, str, str]] = []
        skip_words = ("flag", "blood", "cigarette", "coffin", "funeral", "skull", "syringe", "pill", "dagger", "gun", "bomb", "knife", "middle_finger", "bikini", "underwear", "pregnant", "kiss")
        for node in tree_data.get("tree", []):
            path = node.get("path", "")
            if not path.startswith("assets/") or not path.endswith("_3d.png"):
                continue
            parts = path.split("/")
            # Exact structure: assets/<Folder>/3D/<file>_3d.png (4 parts = default non-skin-tone asset)
            if len(parts) != 4 or parts[2] != "3D":
                continue
            folder, fname = parts[1], parts[3]
            slug = _slugify(folder)
            if slug in entries_by_slug or any(sw in slug for sw in skip_words):
                continue
            candidates.append((slug, folder, fname))

        selected = candidates[:needed]
        print(f"🎨 Building {len(selected)} new MIT Fluent 3D die-cut stickers (workers={workers})...")

        def _build_one(item: tuple[str, str, str]) -> dict[str, Any] | None:
            slug, folder, fname = item
            dst = STICKERS_DIR / f"{slug}.png"
            try:
                raw = fetch_fluent_3d(folder, fname, RAW_CACHE_DIR / f"{slug}_fluent.png")
                make_diecut_sticker(raw, dst, remove_white_bg=False)
                return {
                    "slug": slug,
                    "file": f"stickers/{dst.name}",
                    "backend": "fluent3d",
                    "license": "MIT (Microsoft Fluent UI Emoji 3D)",
                    "keywords": [w for w in slug.split("_") if len(w) > 1],
                    "bytes": dst.stat().st_size,
                }
            except Exception as exc:
                print(f"  ⚠ Skipped {slug}: {exc}")
                return None

        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            for res in pool.map(_build_one, selected):
                if res:
                    entries_by_slug[res["slug"]] = res

        # If any downloads failed, top up with remaining candidates
        rem_idx = needed
        while len(entries_by_slug) < target_count and rem_idx < len(candidates):
            res = _build_one(candidates[rem_idx])
            rem_idx += 1
            if res:
                entries_by_slug[res["slug"]] = res

    ordered = sorted(entries_by_slug.values(), key=lambda x: x["slug"])
    manifest = {
        "packName": f"knmpractice.nl Commercial-Safe 3D Sticker Pack ({len(ordered)} Stickers)",
        "commercialSafePolicy": "100% Commercial-Safe ($0, MIT / Apache-2.0 / CC0)",
        "stickerCount": len(ordered),
        "stickers": ordered,
    }
    manifest_path = STICKERS_DIR / "pack_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Commercial-Safe ($0) 3D Die-Cut Sticker Pack Generator")
    parser.add_argument("--list", action="store_true", help="List available curriculum sticker presets and local PNGs")
    parser.add_argument("--build-curriculum", action="store_true", help="Build full 16-sticker Dutch Inburgering & KNM pack")
    parser.add_argument("--build-pack", type=int, default=0, help="Build N commercial-safe 3D die-cut stickers (e.g., 250)")
    parser.add_argument("--workers", type=int, default=10, help="Parallel workers for --build-pack")
    parser.add_argument("--name", type=str, help="Slug name for a single sticker to generate")
    parser.add_argument("--prompt", type=str, default="", help="Prompt for mflux local AI backend")
    parser.add_argument("--from-image", type=str, default="", help="Convert a local CC0/personal image into a die-cut sticker")
    parser.add_argument("--backend", choices=["auto", "fluent3d", "mflux", "procedural"], default="auto")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing PNG stickers")
    args = parser.parse_args()

    if args.list:
        print(f"Stickers directory: {STICKERS_DIR}")
        for slug, (folder, _, kws, _) in FLUENT_3D_CATALOG.items():
            exists = "✓" if (STICKERS_DIR / f"{slug}.png").exists() else "·"
            print(f"  {exists} {slug:18s} | Fluent3D: {folder:18s} | {', '.join(kws[:4])}")
        return

    if args.build_pack > 0:
        m = build_bulk_fluent_pack(target_count=args.build_pack, workers=args.workers)
        print(f"✅ Bulk pack ready: {m['stickerCount']} stickers -> {STICKERS_DIR / 'pack_manifest.json'}")
        return

    if args.build_curriculum:
        print("🎨 Building 16-sticker commercial-safe Dutch Inburgering & KNM pack...")
        m = build_curriculum_pack(backend=args.backend, overwrite=args.overwrite)
        print(f"✅ Pack ready: {m['stickerCount']} stickers -> {STICKERS_DIR / 'pack_manifest.json'}")
        return

    if args.name:
        info = build_sticker(
            args.name,
            backend=args.backend,
            prompt=args.prompt,
            from_image=args.from_image or None,
            overwrite=True if args.from_image else args.overwrite,
        )
        print(f"✅ Built {info['file']} ({info['backend']}, {info['license']}, {info['bytes'] // 1024} KB)")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
