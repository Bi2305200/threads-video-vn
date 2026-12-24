"""Private stdio worker for the bundled desktop window. No inbound network listener."""

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess as sp
import sys
import threading
import traceback
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
WORK = Path(os.environ["TVV_WORK"]).resolve()
LIB = WORK / "media"
OUT = Path(os.environ["TVV_OUTPUT"]).resolve()
WORK.mkdir(exist_ok=True, parents=True)
LOCK = threading.Lock()
CACHE_LOCK = threading.Lock()
PROGRESS = {
    "cards": (13, "Dàn thẻ Threads"),
    "voice": (22, "Tạo giọng tiếng Việt"),
    "scene": (38, "Ghép nền và phối nhạc"),
    "cover": (48, "Làm ảnh bìa"),
    "verify": (98, "Kiểm tra hình, tiếng và nguồn"),
}
DEFAULT = [
    "đặt tên",
    "tò mò",
    "đi học",
    "công sở",
    "phim",
    "chia tay",
    "vợ chồng",
    "mèo",
    "du lịch",
    "tình yêu",
    "ăn gì",
    "showbiz",
]


def send(action, **values):
    with LOCK:
        print(
            "TVV" + json.dumps(dict(type=action, **values), ensure_ascii=True),
            flush=True,
        )


def run(args):
    r = sp.run(args, cwd=BASE, stdout=sys.stderr, stderr=sys.stderr, stdin=sp.DEVNULL)
    if r.returncode:
        raise RuntimeError(
            "Chưa cài được thư viện. Kiểm tra mạng và dung lượng đĩa rồi mở lại."
        )


def setup():
    if os.environ.get("TVV_FRESH") == "1":
        marker = WORK / "installed-v2.txt"
        spec = BASE / "requirements.txt"
        key = hashlib.sha256(spec.read_bytes()).hexdigest()
        if not marker.exists() or marker.read_text() != key:
            send(
                "setup",
                message="Cài thư viện dựng phim lần đầu. Quá trình này cần mạng và có thể mất vài phút.",
            )
            run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "install",
                    "--disable-pip-version-check",
                    "--no-input",
                    "--prefer-binary",
                    "-r",
                    str(spec),
                ]
            )
            marker.write_text(key)
    tools = WORK / "ffmpeg"
    os.environ["PATH"] = str(tools) + os.pathsep + os.environ.get("PATH", "")
    if not all(shutil.which(name) for name in ["ffmpeg", "ffprobe"]):
        send("setup", message="Đang tải FFmpeg 9.1 cho Windows…")
        tools.mkdir(exist_ok=True)
        bundle = tools / "ffmpeg.zip"
        with (
            urllib.request.urlopen(
                "https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-9.1-essentials_build.zip",
                timeout=100,
            ) as resp,
            bundle.open("wb") as dst,
        ):
            shutil.copyfileobj(resp, dst)
        with bundle.open("rb") as f:
            if (
                hashlib.file_digest(f, "sha256").hexdigest()
                != "b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd"
            ):
                raise RuntimeError(
                    "Không xác minh được gói FFmpeg. Hãy cài FFmpeg và ffprobe vào PATH."
                )
        with zipfile.ZipFile(bundle) as z:
            for name in ["ffmpeg.exe", "ffprobe.exe"]:
                with (
                    z.open("ffmpeg-9.1-essentials_build/bin/" + name) as source,
                    (tools / name).open("wb") as f,
                ):
                    shutil.copyfileobj(source, f)
        bundle.unlink()
    sys.path.insert(0, str(BASE / "scripts"))


def read_json(f, default=None):
    try:
        return json.loads(f.read_text(encoding="utf-8-sig"))
    except (ValueError, OSError):
        return default


def image64(f):
    if not f.exists():
        return ""
    from io import BytesIO

    from PIL import Image

    with Image.open(f) as im:
        im.thumbnail((320, 570))
        buf = BytesIO()
        im.convert("RGB").save(buf, "JPEG", quality=87)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


SETTINGS = WORK / "window.json"


def output_folder():
    cfg = read_json(SETTINGS, {})
    if cfg.get("folder") and Path(cfg["folder"]).is_dir():
        return Path(cfg["folder"]).resolve()
    return OUT


OUT = output_folder()


def preview():
    from PIL import Image

    frames = {}
    for name in media.FAMILIES:
        src = LIB / (name + ".mp4")
        if not src.is_file():
            continue
        try:
            f = WORK / (name + "-preview.jpg")
            if not f.exists() or f.stat().st_mtime < src.stat().st_mtime:
                Image.fromarray(cover.still(src, name)[:, :, ::-1]).resize(
                    (288, 512)
                ).save(f, quality=92)
            frames[name] = image64(f)
        except (OSError, ValueError):
            continue
    return frames


def defaults():
    return dict(
        next=media.choose(media.log(WORK), ""),
        output=str(OUT),
        past=[i["clip"] for i in media.log(WORK)],
        topics=DEFAULT,
    )


def merges(batch, days, cut=True):
    ranked = {}
    for scan in batch:
        for row in scan["top"]:
            if cut and not potential(row, days, datetime.now(timezone.utc), True):
                continue
            if not story.readable(dict(row, attached=False)) or re.match(
                r"^(Đang trả lời|Replying to)\s+@", row["text"], re.I
            ):
                continue
            if row["id"] in ranked:
                row = dict(
                    row,
                    queries=list(
                        dict.fromkeys(ranked[row["id"]]["queries"] + row["queries"])
                    ),
                )
            ranked[row["id"]] = row
    return dict(
        checked=batch[-1]["checked"],
        days=days,
        searches=sum([b["searches"] for b in batch], []),
        top=sorted(ranked.values(), key=lambda r: -r["score"]),
    )


def search(msg):
    query = msg.get("query", "").strip()
    keys = (
        list(dict.fromkeys([q.strip()[:64] for q in query.split(",") if q.strip()]))[
            :10
        ]
        or DEFAULT
    )
    days = int(msg.get("days", 7))
    if days not in [1, 3, 7, 14, 30]:
        raise ValueError("Khoảng ngày không hợp lệ.")
    scans = []
    with Reader() as reader:
        for n, k in enumerate(keys):
            if CANCEL.is_set():
                break
            scans.append(reader.discover([k], days, include_video=True))
            batch = merges(scans, days)
            send("partial", batch=batch, step=n + 1, total=len(keys), query=k)
    if scans and batch["top"]:
        with CACHE_LOCK:
            save(WORK / "top.json", batch)
        if not query and not CANCEL.is_set():
            save(WORK / "explore.json", batch)
        send("found", batch=batch)
    else:
        send("noresults", stopped=CANCEL.is_set())


def suggestions(data):
    root = data["post"]
    video = root.get("video", False)
    groups = {}
    blocked = set()
    for row in data["replies"]:
        branch = row["group"]
        if branch in blocked:
            continue
        if not story.readable(row) or len(row["text"]) > 330:
            blocked.add(branch)
            continue
        if branch != row["id"] and branch not in groups and branch != root["id"]:
            continue
        groups.setdefault(branch, []).append(row)

    def weight(item):
        r = item[0]
        return (
            min(50, number(r["counts"][0]))
            + min(4, len(item)) * 2
            + int(15 <= len(r["text"]) <= 140) * 7
            - 9 * int(len(r["text"]) > 190)
        )

    eligible = [r for group in groups.values() for r in group]
    groups = sorted(groups.values(), key=weight, reverse=True)
    picks = []
    for group in groups:
        for r in group[:2]:
            if len(picks) < 3 and len(r["text"]) >= 4:
                picks.append(r["url"])
            else:
                break
    if not picks and eligible:
        picks = [eligible[0]["url"]]
    if not picks:
        raise ValueError("Chưa có phản hồi chữ đủ ngữ cảnh. Hãy chọn một bài khác.")
    picks = [r["url"] for r in eligible if r["url"] in picks]
    story.select(data, picks, discussion=video)
    tone = (
        "fun"
        if re.search(r"🤣|😂|=+\)\)|haha|cười xỉu|hài hước|:v\b", root["text"], re.I)
        and not re.search(
            "tâm sự|qua đời|tang lễ|trầm cảm|bạo lực|tai nạn|mất người",
            root["text"],
            re.I,
        )
        else "warm"
    )
    return dict(
        post=root,
        replies=eligible,
        picks=picks,
        tone=tone,
        scene=media.choose(media.log(WORK), root["id"]),
        quote=cover.excerpt(root["text"]),
    )


def read(msg):
    url = permalink(msg["url"])
    with Reader() as reader:
        data = reader.thread(url)
    info = suggestions(data)
    save(WORK / (data["post"]["id"] + ".json"), data)
    for path in ["top.json", "explore.json"]:
        batch = read_json(WORK / path)
        if batch and any(r["url"] == url for r in batch["top"]):
            with CACHE_LOCK:
                save(WORK / "top.json", batch)
            break
    return info


def results(path):
    report = read_json(path.with_suffix(".sources.json"))
    return dict(
        name=path.stem,
        quote=report["cover_excerpt"],
        image=image64(path.with_suffix(".cover.jpg")),
        caption=path.with_suffix(".txt").read_text(encoding="utf-8"),
        url=report["source"],
        scene=report["family"],
        duration=round(report["cues"][-1]["end"]),
        n=len(report["rows"]) - 1,
    )


def render(msg):
    url = permalink(msg["url"])
    clip = url.rsplit("/", 1)[1]
    saved = read_json(WORK / (clip + ".json"))
    if not saved or saved["post"]["url"] != url:
        raise ValueError("Mở lại bài để kiểm tra nguồn trước khi dựng.")
    links = [permalink(link) for link in msg["links"]]
    if not 1 <= len(links) <= 15:
        raise ValueError("Chọn từ 1 đến 15 bình luận.")
    video = bool(saved["post"].get("video"))
    if video and not msg.get("confirmed"):
        raise ValueError("Hãy kiểm tra phần chữ của video trước khi dựng.")
    story.select(saved, links, discussion=video)
    tone = msg["tone"]
    if tone not in ["warm", "fun"]:
        raise ValueError("Chọn giọng đọc.")
    OUT.mkdir(exist_ok=True, parents=True)
    dest = OUT / (
        "Luot-" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + clip + ".mp4"
    )
    cmd = [
        sys.executable,
        "-X",
        "utf8",
        "-u",
        str(BASE / "scripts/threads.py"),
        "--work",
        str(WORK),
        "make",
        "--url",
        url,
        "--output",
        str(dest),
        "--tone",
        tone,
        "--rate",
        str(float(msg["rate"])),
    ]
    if video:
        cmd.append("--discussion")
    for link in links:
        cmd.extend(["--reply", link])
    scene = media.choose(media.log(WORK), clip)
    if scene == "eat" and not (LIB / "eat.mp4").exists():
        send("progress", percent=3, message="Chuẩn bị nền ăn uống lần đầu")
        media.assets(LIB, "eat")
    if tone == "fun" and msg.get("meme"):
        tag = msg["meme"]
        if tag not in media.MEMES:
            raise ValueError("Meme không hợp lệ.")
        if not (LIB / (tag + ".mp4")).exists():
            send("progress", percent=4, message="Tải đoạn phản ứng có tiếng gốc")
            LIB.mkdir(exist_ok=True)
            media.get(media.UPSTREAM + tag + ".mp4", LIB / (tag + ".mp4"))
        cmd.extend(["--meme", links[-1].rsplit("/", 1)[-1] + ":" + tag])
    send("progress", percent=7, message="Đối chiếu lại bài và từng phản hồi")
    lines = []
    with sp.Popen(
        cmd,
        stdout=sp.PIPE,
        stderr=sp.STDOUT,
        stdin=sp.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
    ) as p:
        for line in p.stdout:
            line = line.strip()
            if not line:
                continue
            lines.append(line)
            if line.startswith("TVV:"):
                n, t = PROGRESS[line[4:]]
                send("progress", percent=n, message=t)
            elif re.fullmatch(r"(sky|eat|room) \d+ \d+", line):
                _, count, total = line.split()
                ratio = int(count) / max(1, int(total))
                if "TVV:cover" in lines:
                    send(
                        "progress",
                        percent=50 + int(ratio * 45),
                        message="Đang xuất MP4 dọc",
                    )
                else:
                    send(
                        "progress",
                        percent=38 + int(ratio * 8),
                        message="Tạo cảnh 3D lần đầu",
                    )
        if p.wait():
            print("\n".join(lines[-24:]), file=sys.stderr, flush=True)
            raise ValueError("\n".join(lines[-2:])[-380:] or "Không xuất được clip.")
    send("done", result=results(dest), **defaults())


CANCEL = threading.Event()


def execute(msg):
    global OUT
    cmd = msg.get("cmd")
    try:
        if cmd == "init":
            recent = read_json(WORK / "explore.json") or read_json(WORK / "top.json")
            send(
                "initialized",
                frames=preview(),
                batch=merges([recent], recent["days"]) if recent else None,
                **defaults(),
            )
        elif cmd == "folder":
            folder = Path(base64.b64decode(msg["value"]).decode("utf8")).resolve()
            if not folder.is_dir():
                raise ValueError("Chưa mở được thư mục.")
            save(SETTINGS, dict(folder=str(folder)))
            OUT = folder
            send("folder", output=str(OUT))
        elif cmd == "search":
            search(msg)
        elif cmd == "read":
            send("detail", info=read(msg))
        elif cmd == "make":
            render(msg)
        elif cmd == "history":
            items = []
            for f in sorted(OUT.glob("Luot-*.mp4"), reverse=True)[:32]:
                try:
                    items.append(results(f))
                except (KeyError, ValueError, OSError, TypeError):
                    pass
            send("library", items=items)
        elif cmd == "source":
            os.startfile(permalink(msg["url"]))
        elif cmd == "open":
            OUT.mkdir(exist_ok=True, parents=True)
            name = msg.get("name", "")
            if not name:
                os.startfile(OUT)
            else:
                if not re.fullmatch(r"Luot-\d{8}-\d{6}-[a-zA-Z0-9_-]{5,64}", name):
                    raise ValueError("Tên clip không hợp lệ.")
                f = (
                    OUT
                    / (
                        name
                        + {
                            "mp4": ".mp4",
                            "cover": ".cover.jpg",
                            "txt": ".txt",
                            "sources": ".sources.json",
                        }[msg["kind"]]
                    )
                ).resolve()
                if f.parent != OUT or not f.is_file():
                    raise ValueError("Không có tệp trong thư mục xuất.")
                os.startfile(f)
    except Exception as err:
        traceback.print_exc(file=sys.stderr)
        send("error", cmd=cmd, message=str(err)[:410] or type(err).__name__)


if __name__ == "__main__":
    try:
        setup()
        import cover
        import media
        from common import save
        from public_threads import Reader, number, permalink, potential

        import story

        send("ready")
        with ThreadPoolExecutor(1) as query, ThreadPoolExecutor(1) as worker:
            for line in sys.stdin.buffer:
                msg = json.loads(base64.b64decode(line))
                cmd = msg.get("cmd")
                if cmd == "stop":
                    CANCEL.set()
                elif cmd == "search":
                    CANCEL.clear()
                    query.submit(execute, msg)
                elif cmd in ("source", "open"):
                    execute(msg)
                else:
                    worker.submit(execute, msg)
    except Exception as err:
        traceback.print_exc(file=sys.stderr)
        send("fatal", message=str(err)[:400])
