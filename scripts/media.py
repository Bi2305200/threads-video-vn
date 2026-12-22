import json
import math

import requests
from common import encode, ff, probe, save
from scenery import bake

FAMILIES = ("sky", "room", "eat")
MEMES = {
    "what-the-hell": (0.315, 1.58),
    "jjj-laughing": (0.608, 2.59),
    "what-meme": (0.16, 1.16),
    "vn-a-du-duoc-day": (0, 3.03),
    "laugh-cuoi": (0.2, 2.02),
}
UPSTREAM = "https://raw.githubusercontent.com/Gressi-177/thread-to-video/15480f007fa37aa112a4573fb1a4c4c948b65fe6/assets/memes/"
MEALS = [
    "https://mixkit.co/free-stock-video/young-woman-enjoying-noodles-on-her-lunch-break-48898/",
    "https://mixkit.co/free-stock-video/japanese-sushi-rolls-with-chopsticks-48658/",
]


def log(work):
    path = work / "background_history.json"
    return (
        json.loads(path.read_text(encoding="utf-8-sig"))["clips"]
        if path.is_file()
        else []
    )


def choose(history, clip):
    for row in history:
        if row["clip"] == clip:
            return row["family"]
    return (
        FAMILIES[(FAMILIES.index(history[-1]["family"]) + 1) % 3]
        if history
        else FAMILIES[0]
    )


def done(work, clip, family):
    past = log(work)
    if any(x["clip"] == clip for x in past):
        return
    if choose(past, clip) != family:
        raise ValueError("Hàng đợi vừa thay đổi, hãy chạy tuần tự.")
    past.append(dict(clip=clip, family=family))
    save(
        work / "background_history.json",
        dict(order=FAMILIES, clips=past, next=choose(past, "")),
    )


def get(url, path):
    if path.is_file():
        return
    tmp = path.with_suffix(".partial.mp4")
    with requests.get(url, timeout=60, stream=True) as r:
        r.raise_for_status()
        with tmp.open("wb") as f:
            for block in r.iter_content(1024 * 128):
                f.write(block)
    if probe(tmp)[0]["codec_type"] != "video":
        raise ValueError("Nội dung không phải clip")
    tmp.replace(path)


def assets(library, pack):
    library.mkdir(parents=True, exist_ok=True)
    if pack in ("room", "sky", "spring"):
        return bake(pack, library)
    if pack == "memes":
        for key in MEMES:
            get(UPSTREAM + key + ".mp4", library / (key + ".mp4"))
        return
    if pack != "eat":
        raise ValueError(pack)
    for n in [48898, 48658]:
        get(f"https://assets.mixkit.co/videos/{n}/{n}-720.mp4", library / f"{n}.mp4")
    args = []
    filters = []
    scenes = [
        (48658, 1.9, 1.1),
        (48898, 0, 4.18),
        (48658, 3.5, 1.921),
        (48898, 4.21, 7.42),
        (48658, 5.45, 3.31),
        (48898, 11.69, 5.61),
        (48658, 8.88, 3.18),
    ]
    for j, (n, a, d) in enumerate(scenes):
        args += ["-ss", a, "-t", d, "-i", library / f"{n}.mp4"]
        x = 0.455 if n == 48898 else 0.52
        filters.append(
            f"[{j}:v]fps=30,scale=-2:1920:flags=lanczos,crop=1080:1920:(iw-ow)*{x}:0,setsar=1,eq=contrast=1.04:brightness=0.035:saturation=1.19,format=yuv420p,setpts=PTS-STARTPTS[s{j}]"
        )
    filters.append(
        "".join(f"[s{i}]" for i in range(len(scenes)))
        + f"concat=n={len(scenes)}:v=1:a=0[out]"
    )
    ff(
        *args,
        "-filter_complex_threads",
        4,
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[out]",
        "-an",
        *encode(),
        library / "eat.mp4",
    )


def reactions(specs, tone, pages, library):
    if specs and tone != "fun":
        raise ValueError("Chỉ dùng meme cho bài hài.")
    selected = {}
    for spec in specs:
        idx, tag = spec.split(":", 1)
        if tag not in MEMES:
            raise ValueError("Meme chưa có trong danh sách.")
        stops = [j for j, p in enumerate(pages) if p["source"] == idx]
        if not stops:
            raise ValueError("Meme phải đặt sau một bài hoặc bình luận đã chọn.")
        path = library / (tag + ".mp4")
        if not path.exists():
            raise FileNotFoundError(
                "Hãy chạy assets memes hoặc đặt tệp tại " + str(path)
            )
        if stops[-1] in selected:
            raise ValueError("Chỉ một meme sau mỗi đoạn.")
        selected[stops[-1]] = (tag, *MEMES[tag], path)
    return selected


def background(library, scene, job, duration):
    path = library / (scene + ".mp4")
    if not path.exists():
        if scene == "eat":
            raise FileNotFoundError(
                "Cần nền ăn uống tại " + str(path) + " hoặc chạy assets eat."
            )
        bake(scene, library)
    v = probe(path)[0]
    fps = 30 if scene == "eat" else 60
    length = float(v["duration"])
    speed = min(1.5, max(0.84, length / duration)) if scene == "room" else 1.0
    if length / duration < 0.84 and length / duration >= 0.67:
        speed = length / duration
    # Loop only the current family for longer conversations. Set a fixed, square-pixel output.
    loops = max(0, math.ceil((duration + 0.32) * speed / length) - 1)
    out = job / "bg.mp4"
    vf = f"setpts=(PTS-STARTPTS)/{speed},fps={fps},scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,format=yuv420p"
    ff(
        "-stream_loop",
        loops,
        "-i",
        path,
        "-vf",
        vf,
        "-an",
        "-frames:v",
        round(duration * fps) + 2,
        *encode(),
        out,
    )
    if int(probe(out)[0]["nb_frames"]) < round(duration * fps):
        raise ValueError("Video nền thiếu khung hình")
    hits = library / "landings.json"
    return (
        out,
        fps,
        speed,
        json.loads(hits.read_text(encoding="utf-8-sig"))
        if scene == "room" and hits.is_file()
        else [],
    )
