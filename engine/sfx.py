#!/usr/bin/env python3
"""
Multi-Profile Procedural SFX Generator ($0, 100% local ffmpeg).
Supports:
  - 'marimba'   : Warm acoustic pentatonic marimba arpeggios & wooden clave countdown
  - 'editorial' : Clean crisp studio chimes, subtle page whoosh, soft room tone
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from .config import FFMPEG_BIN, PUBLIC_DIR

WARM_ROOTS = [220.00, 246.94, 261.63, 293.66, 329.63]  # A3, B3, C4, D4, E4
STUDIO_ROOTS = [261.63, 293.66, 329.63, 392.00, 440.00]  # C4, D4, E4, G4, A4


def _ffmpeg(args: list[str]) -> None:
    subprocess.run([FFMPEG_BIN, "-y", *args, "-loglevel", "error"], check=True)


def generate_sfx_bundle(
    series_id: str,
    ep_num: int,
    profile: str = "marimba",
) -> dict[str, str]:
    """Generate 5 episode-keyed SFX clips under public/<series_id>/sfx/epNNN/."""
    target = PUBLIC_DIR / series_id / "sfx" / f"ep{ep_num:03d}"
    target.mkdir(parents=True, exist_ok=True)

    roots = WARM_ROOTS if profile == "marimba" else STUDIO_ROOTS
    f1 = roots[(ep_num - 1) % len(roots)]
    f2 = f1 * 1.25
    f3 = f1 * 1.50
    f4 = f1 * 2.00

    intro_mp3 = target / "intro_sting.mp3"
    whoosh_mp3 = target / "whoosh.mp3"
    chime_mp3 = target / "chime.mp3"
    tick_mp3 = target / "tick.mp3"
    ambient_mp3 = target / "ambient.mp3"

    # 1. Intro sting (3-note arpeggio)
    lowpass_freq = "2400" if profile == "marimba" else "3600"
    _ffmpeg([
        "-f", "lavfi", "-i", f"sine=frequency={f1:.2f}:duration=0.45",
        "-f", "lavfi", "-i", f"sine=frequency={f2:.2f}:duration=0.45",
        "-f", "lavfi", "-i", f"sine=frequency={f3:.2f}:duration=0.75",
        "-filter_complex",
        "[0:a]afade=t=in:st=0:d=0.008,afade=t=out:st=0.04:d=0.40,adelay=0|0[n1];"
        "[1:a]afade=t=in:st=0:d=0.008,afade=t=out:st=0.04:d=0.40,adelay=140|140[n2];"
        "[2:a]afade=t=in:st=0:d=0.008,afade=t=out:st=0.08:d=0.65,adelay=280|280[n3];"
        f"[n1][n2][n3]amix=inputs=3:duration=longest,lowpass=f={lowpass_freq},volume=0.34",
        "-ar", "48000", "-ac", "1", "-b:a", "128k", str(intro_mp3),
    ])

    # 2. Card transition whoosh
    bp_freq = "520" if profile == "marimba" else "780"
    _ffmpeg([
        "-f", "lavfi", "-i", "anoisesrc=d=0.26:c=brown:a=0.22",
        "-af", f"bandpass=f={bp_freq}:w=360,afade=t=in:st=0:d=0.07,afade=t=out:st=0.11:d=0.15",
        "-ar", "48000", "-ac", "1", "-b:a", "128k", str(whoosh_mp3),
    ])

    # 3. Reveal chime
    _ffmpeg([
        "-f", "lavfi", "-i", f"sine=frequency={f3:.2f}:duration=0.18",
        "-f", "lavfi", "-i", f"sine=frequency={f4:.2f}:duration=0.38",
        "-filter_complex",
        "[0:a]afade=t=in:st=0:d=0.008,afade=t=out:st=0.04:d=0.14[c0];"
        "[1:a]afade=t=in:st=0:d=0.008,afade=t=out:st=0.06:d=0.32[c1];"
        "[c0][c1]concat=n=2:v=0:a=1,volume=0.28",
        "-ar", "48000", "-ac", "1", "-b:a", "128k", str(chime_mp3),
    ])

    # 4. 5-second countdown tick
    _ffmpeg([
        "-f", "lavfi", "-i", f"sine=frequency={f3 * 1.5:.2f}:duration=0.035",
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=0.965",
        "-filter_complex",
        "[0:a]afade=t=out:st=0.005:d=0.03,volume=0.20[p];"
        "[p][1:a]concat=n=2:v=0:a=1[sec];"
        "[sec]aloop=loop=4:size=48000",
        "-t", "5.0", "-ar", "48000", "-ac", "1", "-b:a", "128k", str(tick_mp3),
    ])

    # 5. Subtle ambient room tone
    _ffmpeg([
        "-f", "lavfi", "-i", "anoisesrc=d=6.0:c=brown:a=0.022",
        "-af", "lowpass=f=440,afade=t=in:st=0:d=0.8,afade=t=out:st=4.8:d=1.2",
        "-ar", "48000", "-ac", "1", "-b:a", "128k", str(ambient_mp3),
    ])

    base = f"{series_id}/sfx/ep{ep_num:03d}"
    return {
        "introSting": f"{base}/intro_sting.mp3",
        "whoosh": f"{base}/whoosh.mp3",
        "chime": f"{base}/chime.mp3",
        "tick": f"{base}/tick.mp3",
        "ambient": f"{base}/ambient.mp3",
    }
