import json
import math

import numpy as np
import soundfile as sf
from common import R


def compose(v, tone):
    mode = "clip"
    warm = tone == "warm"
    raw, sr = sf.read(v / f"{mode}_dialogue.wav")
    lg = len(raw)
    dur = lg / R
    n = lg + 7 * R
    log = json.loads((v / f"{mode}.json").read_text(encoding="utf-8"))["events"]
    beat = dur / 48 if warm else dur / (4 * max(4, round(dur / 2.15)))
    rng = np.random.default_rng(212)
    bed = np.zeros((n, 2))
    cues = np.zeros((n, 2))

    def put(vec, at, gain, pan=0, cue=False):
        a = int(R * at)
        b = min(n, a + len(vec))
        if b <= a:
            return
        dest = cues if cue else bed
        dest[a:b] += vec[: b - a, None] * np.array([1 - pan, 1 + pan]) * gain

    def note(at, m, gain, typ="keys", pan=0):
        f = 440 * 2 ** ((m - 69) / 12)
        time = {
            "keys": 3.72,
            "b": 1.05,
            "bell": 1.6,
            "wood": 0.46,
            "pad": 5.2,
            "snap": 0.2,
        }[typ]
        x = np.arange(round(time * R)) / R
        w = x * math.tau * f
        if typ == "keys":
            y = sum(
                amp * np.exp(-x * speed) * np.sin(w * ratio + 0.01)
                for amp, ratio, speed in [
                    (0.59, 1, 0.98),
                    (0.29, 1.00125, 1.18),
                    (0.24, 2.001, 1.64),
                    (0.115, 3.005, 2.9),
                    (0.044, 4.009, 4.1),
                    (0.025, 6.02, 8),
                ]
            )
            y *= 1 - np.exp(-x * 133)
        elif typ == "pad":
            y = (
                (np.sin(w) + 0.44 * np.sin(w * 0.997) + 0.24 * np.sin(w * 2.001))
                * (1 - np.exp(-x * 2.1))
                * np.exp(-x * 0.53)
            )
        elif typ == "b":
            y = (
                np.sin(w + 0.33 * np.sin(w * 2) * np.exp(-x * 8))
                * np.exp(-x * 4)
                * (1 - np.exp(-x * 225))
            )
        elif typ == "wood":
            y = (
                (np.sin(w) * 0.83 + np.sin(2.006 * w) * 0.26 + np.sin(3.72 * w) * 0.08)
                * np.exp(-x * 11.5)
                * (1 - np.exp(-x * 525))
            )
        elif typ == "bell":
            y = (
                (np.sin(w) + 0.14 * np.sin(2.016 * w) + 0.075 * np.sin(3.97 * w))
                * np.exp(-x * 4.2)
                * (1 - np.exp(-x * 155))
            )
        else:
            y = (
                np.sin(w + 2.3 * (1 - np.exp(-x * 53)))
                * np.exp(-x * 31)
                * (1 - np.exp(-x * 550))
            )
        y *= np.minimum(1, (time - x) / 0.075)
        put(y, at, gain, pan)

    if warm:
        chords = [
            [41, 48, 57, 60, 64],
            [40, 48, 55, 60, 64],
            [38, 45, 53, 57, 60],
            [43, 50, 55, 59, 62],
            [36, 43, 52, 55, 59],
            [35, 43, 50, 55, 59],
            [33, 40, 48, 55, 60],
            [40, 47, 55, 59, 62],
            [41, 48, 57, 60, 64],
            [38, 45, 53, 57, 60],
            [43, 50, 53, 57, 60],
            [36, 43, 52, 55, 60],
        ]
        melody = [
            [(0, 69), (1.5, 67), (2.5, 64)],
            [(0.5, 62), (2, 60)],
            [(0, 65), (2, 64), (3, 62)],
            [(1, 59), (2, 62)],
            [(0, 67), (1.5, 64), (3, 62)],
            [(0, 59), (2, 55)],
            [(0, 60), (2, 64), (3, 67)],
            [(0.5, 62), (2.5, 59)],
            [(0, 69), (1, 67), (2.5, 64)],
            [(0, 65), (2.5, 62)],
            [(0, 60), (1.5, 59), (2.5, 62)],
            [(0, 60), (1.55, 67), (2, 72)],
        ]
        for j, ch in enumerate(chords):
            start = 0.03 + 4 * j * beat
            for a, m in enumerate(ch):
                note(
                    start + 0.019 * a,
                    m,
                    0.048 if a == 0 else 0.021,
                    "pad",
                    -0.29 + 0.13 * a,
                )
            for pos, k in [
                (0, 0),
                (0.72, 1),
                (1.5, 2),
                (2.02, 3),
                (2.77, 1),
                (3.43, 2),
            ]:
                if j == 11 and pos > 2:
                    continue
                note(
                    start + beat * pos + rng.random() * 0.031,
                    ch[k],
                    0.14 if k == 0 else 0.078,
                    "keys",
                    -0.27 + k * 0.125,
                )
            for t, m in melody[j]:
                note(start + t * beat + 0.048, m, 0.112, "keys", 0.2)
    else:
        for j in range(math.ceil(dur / (4 * beat))):
            s = j * 4 * beat + 0.018
            if s > dur:
                break
            root, ch = [
                (42, [57, 61, 64]),
                (47, [57, 62, 66]),
                (40, [56, 59, 62]),
                (45, [55, 61, 64]),
            ][j % 4]
            for k in [0, 2.0, 3.5]:
                note(s + k * beat, root + (7 if k == 2 else 0), 0.2, "b")
            for k in [0.5, 2.5]:
                for a, p in enumerate(ch):
                    note(s + beat * k + 0.014 * a, p, 0.084, "wood", 0.15 * (a - 1))
            for k in [1, 3]:
                note(s + k * beat, 65, 0.061, "snap")
            for k, a in [(0, 2), (1.52, 1), (2, 0), (3.52, 1)]:
                if (j + k) % 4 > 2.55:
                    continue
                note(
                    s + k * beat, ch[a] + (12 if j % 2 == 0 else 0), 0.048, "bell", 0.12
                )
            for k in range(8):
                x = np.arange(round(R * 0.08)) / R
                hiss = np.diff(rng.normal(size=len(x) + 1)) * np.exp(-x * 65)
                put(hiss, s + k * 0.5 * beat, 0.009, (-1) ** k * 0.3)
    # stereo early reflections
    for d, g in [
        (0.052, 0.155),
        (0.094, 0.114),
        (0.178, 0.082),
        (0.283, 0.055),
        (0.411, 0.04),
    ]:
        ix = int(d * R)
        bed[ix:] += bed[:-ix, ::-1] * g
    sec = np.arange(lg) / R
    bed = bed[:lg]
    cues = cues[:lg]
    bed *= (np.minimum(1, (dur - sec) / 1.02) * np.minimum(1, sec / 0.14))[:, None]
    bed *= (0.0215 if warm else 0.027) / np.sqrt(np.mean(bed**2))
    for e in log:
        st = e["start"]
        k = e["i"]
        if e["k"] == "meme":
            bed *= (
                1
                - 0.83
                * np.clip(
                    np.minimum(
                        (sec - st + 0.14) / 0.14, (e["end"] + 0.16 - sec) / 0.16
                    ),
                    0,
                    1,
                )
            )[:, None]
        elif k in [0, 2, 4, 7, 10] if warm else True:
            x = np.arange(int(0.4 * R)) / R
            y = (
                np.sin(math.tau * (470 * x - 180 * x * np.exp(-20 * x)))
                * np.exp(-x * 26)
                * (1 - np.exp(-x * 280))
            )
            if warm:
                y += (
                    0.37
                    * np.sin(math.tau * 940 * x)
                    * np.exp(-x * 10)
                    * (1 - np.exp(-x * 210))
                )
            put(y, max(0.018, st - 0.18), 0.061 if warm else 0.10, 0, True)
    mixed = raw[:, None] + bed + cues
    sf.write(v / (mode + "_score.wav"), bed, R)
    sf.write(v / (mode + "_mix.wav"), np.tanh(mixed * 1.1), R)
