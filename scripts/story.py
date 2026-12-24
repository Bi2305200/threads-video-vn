"""Selection and timing are derived from the live Reader result. No story or mock input mode."""

import hashlib
import json
import re
import subprocess as sp
from pathlib import Path

import numpy as np
import soundfile as sf
from common import R, ff, save
from public_threads import SourceError, permalink

import score

STYLES = {
    "fun": ["Trúc Ly", "Adam bựa", "Ngọc Linh", "Thái Sơn", "Mỹ Duyên", "Thiện Minh"],
    "warm": [
        "Thục Đoan",
        "Thiện Minh",
        "Kim Thanh",
        "Ngọc Huyền",
        "Hải Đăng",
        "Thùy Dung",
    ],
}


def readable(r):
    return (
        not r["attached"]
        and bool(re.search(r"[^\W_]", r["text"]))
        and not re.search(r"https?://|www\.", r["text"], re.I)
    )


def select(data, links, limit=None, discussion=False):
    root = data["post"]
    if not readable(root) and not (
        discussion
        and root.get("video")
        and len(root["text"]) >= 42
        and readable(dict(root, attached=False))
    ):
        raise SourceError(
            "Cần một bài bằng chữ đủ ngữ cảnh, không phụ thuộc ảnh hoặc video."
        )
    count = limit if limit is not None else len(links) or 3
    if links and len(links) != count:
        raise SourceError("Số liên kết không khớp với --count.")
    selected = []
    seen = {root["id"]}
    byurl = {r["url"]: r for r in data["replies"]}
    # Keep only contiguous prefixes of visible branches. Never reorder a conversation.
    previous = {}
    last = {}
    for row in data["replies"]:
        group = row["group"]
        previous[row["id"]] = last.get(
            group, group if group not in (root["id"], row["id"]) else None
        )
        last[group] = row["id"]
    for link in links or byurl:
        r = byurl.get(permalink(link))
        if not r or not readable(r):
            if links:
                raise SourceError(
                    "Phản hồi không có trong luồng công khai hoặc không đọc được: "
                    + link
                )
            continue
        if r["id"] in seen:
            if links:
                raise SourceError("Trùng bình luận.")
            continue
        parent = previous[r["id"]]
        if parent and (not selected or selected[-1]["id"] != parent):
            if links:
                raise SourceError(
                    "Hãy giữ các phản hồi trong nhánh liền nhau, theo thứ tự từ đầu nhánh."
                )
            continue
        if not links and not 4 <= len(r["text"]) <= 240:
            continue
        selected.append(r)
        seen.add(r["id"])
        if len(selected) == count:
            break
    if len(selected) != count:
        raise SourceError(
            f"Chỉ xác minh được {len(selected)}/{count} bình luận phù hợp. Dừng trước khi dựng."
        )
    return [root] + selected


def check_review(path, rows):
    if not path.is_file():
        return
    snapshot = json.loads(path.read_text(encoding="utf-8-sig"))
    old = {r["url"]: r for r in [snapshot["post"], *snapshot["replies"]]}
    for r in rows:
        item = old.get(r["url"])
        if not item or any(
            item.get(k) != r[k] for k in ("text", "author", "kind", "group")
        ):
            raise SourceError(
                "Nội dung hoặc nhánh đã thay đổi. Chạy lại read để kiểm tra trước khi dựng."
            )


def chunks(text, max_length=175):
    # No edits to the source. Split only at word boundaries and keep an audit of all slices.
    spans = []
    start = 0
    while start < len(text):
        rem = text[start:]
        if len(rem) <= max_length:
            spans.append(rem)
            break
        choices = [m.end() for m in re.finditer(r"\s+", rem[:max_length])]
        if not choices:
            raise SourceError("Đoạn không thể chia an toàn. Chọn bài khác.")
        end = next(
            (
                i
                for i in choices[::-1]
                if i > max_length * 0.47 and re.search(r"[.!?…]\s*$", rem[:i])
            ),
            choices[-1],
        )
        spans.append(rem[:end])
        start += end
    if "".join(spans) != text:
        raise ValueError("Sai nội dung nguồn")
    return spans


def plan(rows, tone, actors):
    pages = []
    cast = {}
    voices = STYLES[tone]
    if set(actors) - {r["author"] for r in rows}:
        raise ValueError("Tên gán giọng không thuộc các tài khoản đã chọn")
    for r in rows:
        user = r["author"]
        if user not in cast:
            cast[user] = actors.get(user, voices[len(cast) % len(voices)])
        for n, part in enumerate(chunks(r["text"])):
            if not re.search(r"[^\W_]", part):
                raise SourceError("Đoạn không có lời đọc rõ ràng.")
            key = hashlib.sha256((part + "\0" + cast[user]).encode()).hexdigest()[:18]
            pages.append(
                dict(
                    source=r["id"],
                    voice=cast[user],
                    text=part,
                    part=n,
                    file=key + ".wav",
                )
            )
    return pages


def words(text, start, stop):
    tokens = text.split()
    weights = [
        max(1, len(re.sub(r"\W", "", w)) * 0.14 + 0.55)
        + (0.93 if re.search(r"[.!?:,…]$", w) else 0)
        for w in tokens
    ]
    unit = (stop - start) / sum(weights)
    i = 0
    out = []
    while i < len(tokens):
        j = i
        while (
            j + 1 < len(tokens) and j - i < 3 and not re.search(r"[.?!:,…]$", tokens[j])
        ):
            j += 1
        end = start + sum(weights[i : j + 1]) * unit
        out.append([i, j, start, end])
        i = j + 1
        start = end
    return out


def audio(job, pages, tone, python, memes, rate=1.10):
    save(job / "speech.json", pages)
    sp.run(
        [
            python,
            "-X",
            "utf8",
            "-u",
            str(Path(__file__).with_name("speak.py")),
            str(job / "speech.json"),
        ],
        check=True,
    )
    frames = []
    tc = 0
    beg = []
    events = []

    def add(a):
        nonlocal tc
        if isinstance(a, float):
            a = np.zeros(round(a * R))
        frames.append(a)
        tc += len(a) / R

    for i, page in enumerate(pages):
        add(
            (0.46 if i == 0 else 0.424 / rate)
            if tone == "warm"
            else (0.42 if i == 0 else 0.297 / rate)
        )
        beg.append(0 if not i else tc - 0.16)
        dst = job / f"voice-{i}.wav"
        ff(
            "-i",
            job / page["file"],
            "-af",
            f"highpass=f=74,lowpass=f=14000,atempo={rate:.4f},loudnorm=I=-17:TP=-2.5:LRA=8,aresample=44100",
            "-ac",
            1,
            dst,
        )
        a, sr = sf.read(dst)
        if sr != R or len(a) < 1000 or np.max(abs(a)) < 0.02:
            raise ValueError("Lời đọc trống")
        b = tc
        add(a)
        ticks = np.flatnonzero(abs(a) > 0.018)
        ph = words(
            page["text"],
            b + max(0, ticks[0] / R - 0.035),
            min(tc, b + ticks[-1] / R + 0.035),
        )
        page.update(start=b, end=tc)
        events.append(dict(i=i, k="line", start=b, end=tc, phrases=ph))
        if i in memes:
            name, offset, dur, path = memes[i]
            dst = job / f"meme-{i}.wav"
            ff(
                "-ss",
                offset,
                "-i",
                path,
                "-vn",
                "-t",
                dur,
                "-af",
                f"atrim=duration={dur},afade=t=in:d=0.028,afade=t=out:st={dur - 0.16}:d=0.16,loudnorm=I=-18:TP=-2.6:LRA=7,aresample=44100",
                "-ac",
                1,
                dst,
            )
            a, r = sf.read(dst)
            if not len(a):
                raise ValueError("Meme thiếu âm thanh")
            add(0.053)
            b = tc
            add(a)
            events.append(
                dict(i=i, k="meme", start=b, end=tc, name=name, offset=offset)
            )
    add(0.93 if tone == "warm" else 0.26 if memes else 0.58)
    tl = dict(total=tc, events=events, beg=beg)
    save(job / "clip.json", tl)
    sf.write(job / "clip_dialogue.wav", np.concatenate(frames), R)
    score.mix(job, tone)
    return tl
