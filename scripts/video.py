import subprocess as sp
from functools import lru_cache

import cv2 as cv
import numpy as np
import soundfile as sf
from common import encode, verify
from PIL import Image, ImageDraw, ImageFilter

cv.setNumThreads(3)


def clip(a):
    return min(1.0, max(0.0, a))


def ease(a):
    a = clip(a)
    return a * a * (3 - 2 * a)


def load_rgba(f):
    return cv.imread(str(f), cv.IMREAD_UNCHANGED)


def layer(src):
    rgb = cv.cvtColor(src, cv.COLOR_BGRA2BGR)
    alpha = cv.cvtColor(255 - src[:, :, 3], cv.COLOR_GRAY2BGR)
    return cv.multiply(rgb, 255 - alpha, scale=1 / 255), alpha


def paste(frame, obj, x, y, fade=1.0):
    rgb, neg = obj
    h, w = rgb.shape[:2]
    x, y = round(x), round(y)
    f = frame[y : y + h, x : x + w]
    old = f.copy() if fade < 1 else None
    cv.multiply(f, neg, f, scale=1 / 255)
    cv.add(f, rgb, f)
    if fade < 1:
        cv.addWeighted(f, fade, old, 1 - fade, 0, f)


@lru_cache(None)
def shade(w, h):
    pad = 60
    im = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(im).rounded_rectangle(
        (pad + 3, pad + 10, pad + w - 3, pad + h + 10), 31, fill=154
    )
    im = im.filter(ImageFilter.GaussianBlur(21))
    return cv.cvtColor(255 - np.asarray(im), cv.COLOR_GRAY2BGR)


def shadow(f, w, h, x, y, a=1.0):
    sh = shade(w, h)
    area = f[y - 60 : y + 60 + h, x - 60 : x + 60 + w]
    if a < 0.997:
        sh = cv.convertScaleAbs(sh, alpha=a, beta=255 * (1 - a))
    cv.multiply(area, sh, area, scale=1 / 255)


def rounded(w, h, r):
    im = Image.new("L", (2 * w, 2 * h), 0)
    ImageDraw.Draw(im).rounded_rectangle((0, 0, 2 * w - 1, 2 * h - 1), r * 2, fill=255)
    return np.asarray(im.resize((w, h), Image.Resampling.LANCZOS))


class Post:
    def __init__(self, im, words, phrases):
        self.orig, self.neg = layer(im)
        self.h, self.w = im.shape[:2]
        self.marks = []
        for first, last, start, stop in phrases:
            spans = []
            for s, x, y, x1, y1 in words[first : last + 1]:
                if spans and abs(y - spans[-1][1]) < 4:
                    spans[-1][2] = x1
                else:
                    spans.append([x, y, x1, y1])
            length = sum(x1 - x for x, y, x1, y1 in spans)
            for x, y, x1, y1 in spans:
                begin = start
                start += (
                    (stop - (start if len(spans) == 1 else begin)) * (x1 - x) / length
                )
                length -= x1 - x
                self.marks.append(
                    (x - 3, y + 1, x1 + 3, y1 - 1, begin - 0.045, start - 0.025)
                )

    def paint(self, t):
        im = self.orig.copy()
        for x, y, x1, y1, begin, end in self.marks:
            if t <= begin or t >= end + 0.22:
                continue
            fraction = clip((t - begin) / (end - begin))
            w = round((x1 - x) * fraction)
            if w < 2:
                continue
            col = 255 - np.array([173, 39, 0]) * (1 - ease((t - end - 0.06) / 0.16))
            mask = rounded(w, y1 - y, min(w // 2, 7))[:, :, None]
            tint = 255 - ((255 - col) * mask / 255).astype("uint8")
            roi = im[y:y1, x : x + w]
            cv.multiply(roi, tint, roi, scale=1 / 255.0)
        return im, self.neg


rounded = lru_cache(300)(rounded)


def sound(job, timeline, scene, speed, landings):
    t = timeline
    a, r = sf.read(job / "clip_mix.wav")

    def fx(t0, f, g, dur=0.23, typ="bell"):
        nonlocal a
        ix = round(r * t0)
        n = min(round(r * dur), len(a) - ix)
        if n <= 0:
            return
        x = np.arange(n) / r
        ph = 2 * np.pi * f * x
        if typ == "bell":
            s = np.sin(ph) + 0.275 * np.sin(ph * 2.001) + 0.153 * np.sin(ph * 3.005)
            s *= np.exp(-5 * x / dur)
        else:
            s = np.sin(ph + 3.0 * (1 - np.exp(-x * 44))) + 0.27 * np.sin(ph * 0.45)
            s *= np.exp(-7.5 * x / dur)
        s *= np.minimum(1, x / 0.005) * np.minimum(1, (n / r - x) / 0.012)
        a[ix : ix + n] += s[:, None] * g

    if scene == "sky":
        for i in range(1, 1 + round(t["total"] * speed / 0.795)):
            at = (i - 0.25 - 0.302) * 0.795 / speed
            if any(
                e["k"] == "meme" and e["start"] - 0.18 < at < e["end"] + 0.15
                for e in t["events"]
            ):
                continue
            fx(
                at,
                [659.255, 880, 987.77, 1318.5, 1108.73, 987.77, 880, 740][(i - 1) % 8],
                0.012 if i % 3 else 0.02,
            )
            fx(at + 0.19, 94, 0.016, 0.14, "wood")
    if scene == "room":
        for i, at in enumerate(landings):
            at /= speed
            if at < 0.01:
                continue
            fx(at, 193 + i % 3 * 52, 0.031, 0.23, "wood")
            if i % 3 == 0:
                fx(at + 0.036, [523.25, 659.26, 783.99, 880][i % 4], 0.013, 0.32)
    sf.write(job / "sound.wav", a, r)


class Video:
    def __init__(self, job, scene, tl, measurements, memes, bg, source, rate):
        self.job, self.name, self.fps, self.src = job, scene, rate, source
        self.mv = cv.VideoCapture(str(bg))
        if not self.mv.isOpened():
            raise ValueError("Không mở được nền")
        self.duration = tl["total"]
        self.D = round(self.duration * self.fps)
        self.beg = tl["beg"]
        self.memes = [e for e in tl["events"] if e["k"] == "meme"]
        self.pages = [
            Post(
                load_rgba(job / f"post{e['i']}.png"), measurements[e["i"]], e["phrases"]
            )
            for e in tl["events"]
            if e["k"] == "line"
        ]
        self.imgs = {}
        self.reactions = {}
        self.prev = None
        for e in self.memes:
            i = e["i"]
            o = e["offset"]
            c = cv.VideoCapture(str(memes[i][3]))
            if not c.isOpened():
                raise ValueError("Không mở được meme")
            c.set(cv.CAP_PROP_POS_MSEC, 1000 * o)
            self.reactions[i] = (c, c.get(cv.CAP_PROP_FPS), o)

    def getmem(self, i, dt):
        c, f, o = self.reactions[i]
        num = round((dt + o) * f)
        if (
            num < round(c.get(cv.CAP_PROP_POS_FRAMES)) - 1
            or num > round(c.get(cv.CAP_PROP_POS_FRAMES)) + 3
        ):
            c.set(cv.CAP_PROP_POS_FRAMES, num)
        while round(c.get(cv.CAP_PROP_POS_FRAMES)) <= num or i not in self.imgs:
            ok, p = c.read()
            if not ok:
                break
            self.imgs[i] = p
        return self.imgs[i]

    def draw(self, idx):
        t = idx / self.fps
        ok, frame = self.mv.read()
        if not ok:
            raise RuntimeError(f"Nền thiếu hình tại {idx}")
        j = sum(a <= t for a in self.beg) - 1
        page = self.pages[j]
        s = self.beg[j]
        stop = self.beg[j + 1] if j + 1 < len(self.beg) else self.duration + 1
        enter = ease((t - s) / 0.18) if j else 1
        leave = ease((stop - t) / 0.096)
        alpha = enter * leave
        w = 904 if self.name == "room" else 914
        h = round(page.h * w / 828)
        x = (1080 - w) // 2
        y = round(
            (195 if self.name == "room" else 182) + 23 * (1 - enter) - 15 * (1 - leave)
        )
        if self.name == "eat":
            y -= 25
        shadow(frame, w, h - 55, x, y + 51, alpha)
        key = (
            j,
            t
            if any(a <= t <= b + 0.23 for *_, a, b in page.marks)
            else sum(t > b + 0.23 for *_, a, b in page.marks),
        )
        if key != self.prev:
            rgb, neg = page.paint(t)
            self.card = (
                cv.resize(rgb, (w, h), interpolation=cv.INTER_CUBIC),
                cv.resize(neg, (w, h), interpolation=cv.INTER_CUBIC),
            )
            self.prev = key
        paste(frame, self.card, x, y, alpha)
        for e in self.memes:
            if t < e["start"] or e["i"] != j:
                continue
            dt = t - e["start"]
            i = e["i"]
            a = ease(dt / 0.104)
            p = self.getmem(i, min(dt, e["end"] - e["start"] - 0.021))
            ww = round(
                (784 if self.name == "sky" else 740)
                * (0.938 + 0.062 * a + 0.018 * np.exp(-dt * 6) * np.sin(dt * 24))
            )
            hh = round(ww * 9 / 16)
            factor = 1 + 0.066 * np.exp(-8 * dt)
            u = cv.resize(
                p, (int(ww * factor), int(hh * factor)), interpolation=cv.INTER_LINEAR
            )
            top = (u.shape[0] - hh) // 2
            left = (u.shape[1] - ww) // 2
            sub = u[top : top + hh, left : left + ww]
            mask = rounded(ww, hh, 27)
            y2 = min(1848 - hh, y + h + 25 + round(18 * (1 - a)))
            x2 = (1080 - ww) // 2
            shadow(frame, ww, hh, x2, y2, alpha)
            paste(frame, layer(np.dstack((sub, mask))), x2, y2, alpha)
        return frame

    def export(self, path):
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            "1080x1920",
            "-r",
            str(self.fps),
            "-i",
            "-",
            "-i",
            str(self.job / "sound.wav"),
            "-map",
            "0:v",
            "-map",
            "1:a",
            *encode(),
            "-pix_fmt",
            "yuv420p",
            "-vf",
            "scale=out_color_matrix=bt709,setsar=1,setdar=9/16",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
        ]
        samples = round(48000 * self.D / self.fps)
        cmd += [
            "-af",
            f"loudnorm=I=-15.5:TP=-1.7:LRA=10,aresample=48000,apad=whole_len={samples},atrim=end_sample={samples},asetpts=N/SR/TB",
            "-movflags",
            "+faststart",
            "-metadata",
            "comment=" + self.src + " | Giọng tổng hợp bằng VieNeu-TTS",
            str(path),
        ]
        p = sp.Popen(cmd, stdin=sp.PIPE)
        try:
            for i in range(self.D):
                p.stdin.write(self.draw(i).data)
                if i % 300 == 0:
                    print(self.name, i, self.D, flush=True)
        finally:
            p.stdin.close()
            code = p.wait()
            self.mv.release()
            for c, _, _ in self.reactions.values():
                c.release()
            if code:
                raise RuntimeError("Lỗi mã hóa")
        verify(path, self.fps, self.D)
