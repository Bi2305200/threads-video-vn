"""Vietnamese Threads video skill. Public, read-only acquisition is required at render time."""

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import cards
import cover
import media
import video
from common import save
from public_threads import BrowserError, Reader, SourceError, permalink

import story


def bounded(text):
    v = int(text)
    if not 1 <= v <= 30:
        raise argparse.ArgumentTypeError("Dùng số từ 1 tới 30.")
    return v


def parse():
    cli = argparse.ArgumentParser(
        description="Đọc Threads công khai, chọn phản hồi gốc và dựng video 9:16."
    )
    cli.add_argument(
        "--work", type=Path, default=Path(os.environ.get("TVV_WORK", ".threads-video"))
    )
    cli.add_argument("--library", type=Path, default=os.environ.get("TVV_LIBRARY"))
    sub = cli.add_subparsers(dest="cmd", required=True)
    sub.add_parser("next")
    check = sub.add_parser("verify")
    check.add_argument("file", type=Path)
    setup = sub.add_parser("assets")
    setup.add_argument("pack", choices=["room", "sky", "spring", "eat", "memes"])
    search = sub.add_parser("top")
    read = sub.add_parser("read")
    read.add_argument("url")
    make = sub.add_parser("make")
    for c in (search, make):
        c.add_argument(
            "--query", action="append", help="Từ khóa tìm kiếm, dùng nhiều lần."
        )
        c.add_argument("--days", type=bounded, default=7)
    make.add_argument("--url")
    make.add_argument(
        "--discussion",
        action="store_true",
        help="Chỉ đọc phần chữ độc lập của bài có video sau khi đã xem nguồn",
    )
    make.add_argument(
        "--reply",
        action="append",
        default=[],
        help="URL phản hồi theo đúng thứ tự cần đọc.",
    )
    make.add_argument(
        "--count",
        type=bounded,
        help="Số bình luận yêu cầu. Mặc định chọn tự động 3 hoặc dùng đủ số link --reply.",
    )
    make.add_argument(
        "--voice", action="append", default=[], help="username=Tên giọng preset"
    )
    make.add_argument("--tone", choices=["warm", "fun"], required=True)
    make.add_argument("--meme", action="append", default=[], help="ID_nguồn:tên-meme")
    make.add_argument(
        "--rate",
        type=float,
        default=1.1,
        help="Tốc độ giọng từ 0.9 đến 1.3, mặc định 1.1",
    )
    make.add_argument("--output", type=Path)
    make.add_argument("--replace", action="store_true")
    return cli.parse_args()


def choose_rows(reader, a):
    if a.url and a.query:
        raise SourceError("Chọn một URL cố định hoặc tìm theo chủ đề.")
    if (a.reply or a.meme or a.voice) and not a.url:
        raise SourceError("Cần --url khi chọn đích danh phản hồi, meme hoặc giọng.")
    discovery = None
    if a.url:
        urls = [permalink(a.url)]
        # A previous Top scan can supply discovery metadata only, never narration.
        history = a.work / "top.json"
        if history.is_file():
            discovery = json.loads(history.read_text(encoding="utf-8-sig"))
    else:
        discovery = reader.discover(a.query, a.days)
        save(a.work / "top.json", discovery)
        seen = {x["clip"] for x in media.log(a.work)}
        urls = [e["url"] for e in discovery["top"] if e["id"] not in seen][:5]
    for url in urls:
        try:
            data = reader.thread(url)
            picked = story.select(data, a.reply, a.count, a.discussion)
            if a.url:
                story.check_review(a.work / (data["post"]["id"] + ".json"), picked)
            item = next(
                (e for e in (discovery or {}).get("top", []) if e["url"] == url), None
            )
            if item:
                item = dict(
                    queries=item["queries"],
                    score=item["score"],
                    days=discovery["days"],
                    checked=discovery["checked"],
                    searches=[
                        q["url"]
                        for q in discovery["searches"]
                        if q["query"] in item["queries"]
                    ],
                )
            return data, picked, item
        except (SourceError, BrowserError) as exc:
            if a.url:
                raise
            print("Bỏ qua", url, str(exc)[:160], file=sys.stderr)
    raise SourceError(
        "Không tìm thấy luồng công khai mới có đủ bình luận thật. Đổi từ khóa hoặc đưa URL bài khác."
    )


def checksum(path):
    with path.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def verify_report(path):
    report = json.loads(
        path.with_suffix(".sources.json").read_text(encoding="utf-8-sig")
    )
    if checksum(path) != report["sha256"]:
        raise SourceError("MP4 và tệp nguồn khác phiên bản.")
    if report.get("cover_sha256"):
        if checksum(path.with_suffix(".cover.jpg")) != report["cover_sha256"]:
            raise SourceError("Ảnh bìa khác phiên bản.")
        if checksum(path.with_suffix(".txt")) != report["caption_sha256"]:
            raise SourceError("Phần mô tả khác phiên bản.")
    rows = report["rows"]
    if report["source"] != rows[0]["url"] or len(rows) < 2:
        raise SourceError("Thiếu nguồn.")
    order = [r["id"] for r in rows]
    if list(dict.fromkeys(c["source"] for c in report["cues"])) != order:
        raise SourceError("Sai thứ tự thẻ.")
    for row in rows:
        if (
            permalink(row["url"])
            != f"https://www.threads.com/@{row['author']}/post/{row['id']}"
        ):
            raise SourceError("Sai tác giả.")
        if row["text"] != "".join(
            q["text"] for q in report["cues"] if q["source"] == row["id"]
        ):
            raise SourceError("Sai văn bản.")
    print("MP4 và tệp nguồn trùng khớp.", len(rows) - 1, "bình luận.")


def main():
    a = parse()
    a.work = a.work.resolve()
    if a.cmd == "verify":
        verify_report(a.file)
        return
    a.work.mkdir(parents=True, exist_ok=True)
    lib = (a.library or a.work / "media").resolve()
    if a.cmd == "assets":
        media.assets(lib, a.pack)
        return
    if a.cmd == "next":
        print(media.choose(media.log(a.work), ""))
        return
    if a.cmd == "make" and not 0.9 <= a.rate <= 1.3:
        raise SourceError("Tốc độ giọng từ 0,9 đến 1,3.")
    with Reader() as reader:
        if a.cmd == "top":
            result = reader.discover(a.query, a.days)
            save(a.work / "top.json", result)
            for r in result["top"]:
                print(r["score"], r["url"], r["time"], r["counts"], r["text"][:160])
            if not result["top"]:
                raise SourceError(
                    "Không có bài đủ điều kiện. Xem top.json để biết từng truy vấn."
                )
            return
        if a.cmd == "read":
            result = reader.thread(a.url)
            save(a.work / (result["post"]["id"] + ".json"), result)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        data, rows, discovery = choose_rows(reader, a)
        clip = rows[0]["id"]
        job = a.work / "jobs" / clip
        job.mkdir(parents=True, exist_ok=True)
        dest = (a.output or a.work / (clip + ".mp4")).resolve()
        if dest.suffix.lower() != ".mp4":
            raise ValueError("Tên đầu ra phải có đuôi .mp4")
        side = dest.with_suffix(".sources.json")
        poster = dest.with_suffix(".cover.jpg")
        caption = dest.with_suffix(".txt")
        if not a.replace and any(f.exists() for f in (dest, side, poster, caption)):
            raise FileExistsError("Tệp đã tồn tại. Đổi --output hoặc dùng --replace.")
        reader.portraits(job / "avatars", rows)
    scene = media.choose(media.log(a.work), clip)
    print("Nguồn", rows[0]["url"], "|", len(rows) - 1, "phản hồi |", scene, flush=True)
    actors = dict(p.split("=", 1) for p in a.voice)
    pages = story.plan(rows, a.tone, actors)
    memes = media.reactions(a.meme, a.tone, pages, lib)
    print("TVV:cards", flush=True)
    measurements = cards.paint(job, pages, rows)
    print("TVV:voice", flush=True)
    tl = story.audio(
        job,
        pages,
        a.tone,
        os.environ.get("TVV_VOICE_PYTHON", sys.executable),
        memes,
        a.rate,
    )
    print("TVV:scene", flush=True)
    bg, fps, _, _ = media.background(lib, scene, job, tl["total"])
    print("TVV:cover", flush=True)
    excerpt = cover.create(job, bg, rows[0], scene)
    movie = video.Video(job, scene, tl, measurements, memes, bg, rows[0]["url"], fps)
    target = job / "validated.mp4"
    movie.export(target)
    for row in rows:
        if row["text"] != "".join(q["text"] for q in pages if q["source"] == row["id"]):
            raise SourceError("Văn bản xuất không khớp bản gốc.")
    print("TVV:verify", flush=True)
    report = dict(
        voice_rate=a.rate,
        layout="center",
        cover_excerpt=excerpt,
        cover_sha256=checksum(job / "cover.jpg"),
        caption_sha256=checksum(job / "caption.txt"),
        sha256=checksum(target),
        checked=data["checked"],
        source=rows[0]["url"],
        selection=discovery,
        rows=rows,
        cues=pages,
        tone=a.tone,
        family=scene,
        memes=[e for e in tl["events"] if e["k"] == "meme"],
        narration="VieNeu-TTS v3 Turbo",
        background_file=scene + ".mp4",
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    if target != dest:
        shutil.copyfile(target, dest)
    shutil.copyfile(job / "cover.jpg", poster)
    shutil.copyfile(job / "caption.txt", caption)
    save(side, report)
    verify_report(dest)
    media.done(a.work, clip, scene)
    print(dest, side, sep="\n")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        main()
    except (BrowserError, ValueError, OSError) as exc:
        print("Dừng:", str(exc)[:400], file=sys.stderr)
        sys.exit(2)
