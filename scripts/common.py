"""Small FFmpeg helpers shared by the compositor and the procedural music layer."""

import json
import os
import subprocess as sp

R = 44100


def ff(*args):
    sp.run(["ffmpeg", "-v", "error", "-nostdin", "-y", *map(str, args)], check=True)


def encode():
    # Probe the device, not just ffmpeg's list of compiled encoders.
    if os.environ.get("TVV_CPU") != "1":
        p = sp.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=s=320x240:d=0.05",
                "-c:v",
                "h264_nvenc",
                "-f",
                "null",
                "-",
            ],
            stderr=sp.DEVNULL,
        )
        if not p.returncode:
            return [
                "-c:v",
                "h264_nvenc",
                "-preset",
                "p5",
                "-cq",
                "19",
                "-b:v",
                "0",
                "-maxrate",
                "22M",
                "-bufsize",
                "40M",
            ]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"]


def save(path, source):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(source, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def probe(path):
    return json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
        )
    )["streams"]


def verify(path, fps, n):
    v, a = probe(path)
    if (
        v["width"],
        v["height"],
        v["display_aspect_ratio"],
        v["codec_name"],
        a["codec_name"],
    ) != (1080, 1920, "9:16", "h264", "aac"):
        raise ValueError("Sai định dạng video")
    if (
        int(v["nb_frames"]) != n
        or abs(float(a["duration"]) - n / fps) > 0.035
        or abs(float(v["duration"]) - n / fps) > 0.035
    ):
        raise ValueError("Sai số khung hình hoặc thời lượng âm thanh")
    sp.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(path),
            "-f",
            "null",
            "-",
        ],
        check=True,
    )
