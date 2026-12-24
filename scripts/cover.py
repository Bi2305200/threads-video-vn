"""A cover frame and caption built from the selected public post."""

import os
import re
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def excerpt(text):
    raw = " ".join(text.split())
    clean = re.sub(r"^(?:topic|chủ đề)\s*:\s*", "", raw, flags=re.I)
    candidates = re.split(r"(?<=[.!?…])\s+|[,;:]\s+", clean)
    questions = [s for s in candidates if s.endswith("?") and 15 <= len(s) <= 63]
    if questions:
        return questions[0]
    for part in candidates:
        if 22 <= len(part) <= 54:
            return part
    if len(clean) <= 54:
        return clean or raw[:50]
    part = clean[:51].rsplit(" ", 1)[0]
    return part.rstrip(",.!?…;:") + "…"


def font(size, bold=True):
    for name in (
        ("seguibl.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf")
        if bold
        else ("seguisb.ttf", "arial.ttf", "DejaVuSans.ttf")
    ):
        for path in (
            Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / name,
            name,
        ):
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                pass
    raise ValueError("Cần phông chữ hỗ trợ tiếng Việt.")


def layout(text):
    words = text.upper().split()
    for size in range(144, 40, -3):
        f = font(size)
        rows = []
        for w in words:
            if rows and f.getlength(rows[-1] + " " + w) <= 866:
                rows[-1] += " " + w
            else:
                rows.append(w)
        if len(rows) > 1 and len(rows[-1]) < 5 and len(rows[-2].split()) > 1:
            pre, last = rows[-2].rsplit(" ", 1)
            if f.getlength(last + " " + rows[-1]) <= 866:
                rows[-2], rows[-1] = pre, last + " " + rows[-1]
        if (
            len(rows) <= 4
            and size * len(rows) <= 490
            and max(f.getlength(x) for x in rows) <= 866
        ):
            return f, rows
    raise ValueError("Cụm chữ bìa quá dài.")


def still(path, scene):
    mv = cv.VideoCapture(str(path))
    if not mv.isOpened():
        raise ValueError("Không mở được nền cho ảnh bìa.")
    try:
        count = int(mv.get(cv.CAP_PROP_FRAME_COUNT))
        mv.set(
            cv.CAP_PROP_POS_FRAMES,
            max(0, int(count * {"room": 0.82, "sky": 0.44, "eat": 0.35}[scene])),
        )
        ok, p = mv.read()
        if not ok:
            raise ValueError("Thiếu hình nền.")
        return cv.resize(p, (1080, 1920), interpolation=cv.INTER_AREA)
    finally:
        mv.release()


def create(job, bg, row, scene):
    quote = excerpt(row["text"])
    f, lines = layout(quote)
    p = still(bg, scene)
    y = np.linspace(-1, 1, 1920)[:, None, None]
    x = np.linspace(-1, 1, 1080)[None, :, None]
    alpha = np.clip(0.13 + 0.48 * np.exp(-y * y * 6) + 0.09 * x * x, 0, 0.88)
    image = Image.fromarray(
        cv.cvtColor(
            (p * (1 - alpha) + np.array([22, 17, 11]) * alpha).astype("uint8"),
            cv.COLOR_BGR2RGB,
        )
    )
    ink = (21, 18, 16)
    layer = Image.new("RGBA", image.size)
    d = ImageDraw.Draw(layer)
    line_height = round(f.size * 1.18)
    start = 965 - (len(lines) - 1) * line_height // 2

    def centered(draw, center, txt, ft, fill, stroke=0):
        left, top, right, bottom = draw.textbbox((0, 0), txt, font=ft)
        draw.text(
            (center[0] - (left + right) / 2, center[1] - (top + bottom) / 2),
            txt,
            font=ft,
            fill=fill,
            stroke_width=stroke,
            stroke_fill=ink,
        )

    for i, line in enumerate(lines):
        cy = start + i * line_height
        if i != len(lines) - 1:
            centered(d, (540, cy + 7), line, f, ink, 10)
            centered(d, (540, cy), line, f, "white", 7)
        else:
            w = int(f.getlength(line)) + 78
            h = round(f.size * 1.29)
            strip = Image.new("RGBA", (w + 48, h + 48))
            s = ImageDraw.Draw(strip)
            s.rounded_rectangle((20, 29, w + 22, h + 29), 24, fill=ink)
            s.rounded_rectangle(
                (18, 19, w + 20, h + 19), 24, fill="#FFD44D", outline=ink, width=6
            )
            centered(s, (19 + w // 2, 19 + h // 2), line, f, ink)
            strip = strip.rotate(3, expand=True, resample=Image.Resampling.BICUBIC)
            layer.alpha_composite(
                strip, (540 - strip.width // 2, cy - strip.height // 2 + 20)
            )
    user = "@" + row["author"]
    uf = font(35, False)
    w = round(uf.getlength(user)) + 68
    y = start - line_height // 2 - 66
    d.rounded_rectangle(
        (540 - w // 2, y - 36, 540 + w // 2, y + 36), 36, fill=(10, 10, 15, 204)
    )
    centered(d, (540, y), user, uf, "#ffffff")
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    shadow.putalpha(
        layer.getchannel("A")
        .filter(ImageFilter.GaussianBlur(17))
        .point(lambda a: int(a * 0.65))
    )
    image.paste(shadow, (0, 9), shadow)
    image.paste(layer, (0, 0), layer)
    image.save(job / "cover.jpg", quality=96, subsampling=0)
    (job / "caption.txt").write_text(
        f"{quote}\n\nThreads {user}\n{row['url']}\n\n#Threads #ThreadsVietNam",
        encoding="utf-8",
    )
    return quote
