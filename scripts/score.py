"""Mix recorded dialogue with the two supplied Sound beds and a short transition."""

import json
from pathlib import Path

import numpy as np
import soundfile as sf
from common import R

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def track(name):
    x, rate = sf.read(ASSETS / f"{name}.ogg", always_2d=True, dtype="float32")
    if rate != R or x.size == 0:
        raise ValueError("Thiếu âm thanh nền")
    return x[:, :2]


def mix(folder, tone):
    voice, rate = sf.read(folder / "clip_dialogue.wav", dtype="float32")
    timeline = json.loads((folder / "clip.json").read_text(encoding="utf-8"))
    if rate != R or voice.ndim != 1 or not len(voice):
        raise ValueError("Định dạng giọng không đúng")
    n = len(voice)
    music = track(tone)
    music *= (0.019 if tone == "warm" else 0.022) / max(
        0.0001, np.sqrt(np.mean(music**2))
    )
    bed = np.zeros((n, 2), dtype="float32")
    cross = round(R * 0.38)
    step = len(music) - cross
    for pos in range(0, n, step):
        size = min(len(music), n - pos)
        block = music[:size].copy()
        fade = min(size, cross)
        if pos:
            gain = np.linspace(0, 1, cross, dtype="float32")[:fade, None]
            block[:fade] = block[:fade] * gain + bed[pos : pos + fade] * (1 - gain)
        bed[pos : pos + size] = block
    pop = track("pop")
    pop *= 0.074 / max(0.0001, np.max(np.abs(pop)))
    for e in timeline["events"]:
        if e["k"] == "meme":
            a = max(0, int((e["start"] - 0.08) * R))
            b = min(n, int((e["end"] + 0.12) * R))
            length = min(int(0.08 * R), (b - a) // 2)
            bed[a : a + length] *= np.linspace(1, 0.15, length)[:, None]
            bed[a + length : b - length] *= 0.15
            bed[b - length : b] *= np.linspace(0.15, 1, length)[:, None]
        elif e["i"] > 0:
            a = max(0, int((e["start"] - 0.14) * R))
            size = min(n - a, len(pop))
            bed[a : a + size] += pop[:size]
    intro = min(n, int(0.16 * R))
    outro = min(n, int(0.76 * R))
    bed[:intro] *= np.linspace(0, 1, intro)[:, None]
    bed[n - outro :] *= np.linspace(1, 0, outro)[:, None]
    sf.write(
        folder / "sound.wav",
        np.clip(voice[:, None] + bed, -0.999, 0.999),
        R,
        subtype="PCM_24",
    )
