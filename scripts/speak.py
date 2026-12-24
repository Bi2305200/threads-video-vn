"""Isolated VieNeu environment. Each spoken segment comes from a source text slice."""

import json
import re
import sys
from pathlib import Path


def run(path):
    import soundfile as sf

    model = None
    tasks = json.loads(path.read_text(encoding="utf8"))
    for t in tasks:
        dst = path.parent / t["file"]
        if dst.exists() and sf.info(str(dst)).duration > 0.1:
            continue
        if model is None:
            from vieneu import Vieneu

            model = Vieneu(mode="v3turbo", backend="onnx")
            voices = dict((v, label) for label, v in model.list_preset_voices())
        if t["voice"] not in voices:
            raise ValueError("Không có giọng " + t["voice"])
        phrase = re.sub(r"(?:=+\)+|:+\)+|\s+[😂🤣🥹]+)\s*$", "", t["text"].strip())
        phrase = phrase.replace(" + ", " cộng ")
        out = model.infer(phrase, voice=t["voice"])
        tmp = dst.with_suffix(".tmp.wav")
        model.save(out, str(tmp))
        if sf.info(str(tmp)).duration < 0.12:
            raise ValueError("Không tạo được lời đọc")
        tmp.replace(dst)
        print(dst.name, t["voice"], round(sf.info(str(dst)).duration, 2), flush=True)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    run(Path(sys.argv[1]))
