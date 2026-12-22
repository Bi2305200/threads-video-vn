"""Bake one continuous 3D scene into the user's cache with a local WebGL renderer."""

import os
import subprocess as sp
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from common import encode, ff, probe, save
from public_threads import launch, sync_playwright

ASSETS = Path(__file__).resolve().parents[1] / "assets"
LENGTHS = {"sky": 32.27, "spring": 23.5, "room": 39.8}


def bake(scene, library, three=None, frames=None):
    if scene not in LENGTHS:
        raise ValueError(scene)
    library.mkdir(parents=True, exist_ok=True)
    runtime = Path(
        three or os.environ.get("TVV_THREE_DIR") or library / "node_modules/three"
    )
    if not (runtime / "build/three.module.js").is_file():
        raise RuntimeError(
            'Thiếu Three.js. Cài bằng npm install --ignore-scripts --prefix "'
            + str(library)
            + '" three@0.180.0'
        )
    files = [
        ASSETS / (scene + ".js"),
        runtime / "build/three.module.js",
        runtime / "build/three.core.js",
        runtime / "examples/jsm/geometries/RoundedBoxGeometry.js",
    ]
    js = {f.name: f.read_bytes() for f in files}
    total = frames or round(60 * LENGTHS[scene])
    html = (
        """<!doctype html><meta charset="utf-8"><link rel="icon" href="data:,">
    <script type="importmap">{"imports":{"three":"./three.module.js"}}</script><script type="module">
    import * as T from 'three';import {build} from './SCENE.js';
    const canvas=document.createElement('canvas'); document.body.appendChild(canvas);
    canvas.width=1080;canvas.height=1920;
    const draw=await build(T,canvas,1080,1920);
    window.render=async(a,b)=>{for(let i=a;i<b;i++){
      draw(i/60);
      const frame=await new Promise(done=>canvas.toBlob(done,'image/jpeg',.967));
      const res=await fetch('/frame',{method:'POST',body:await frame.arrayBuffer()});
      if(!res.ok) throw Error('Frame write failed');
    }};
    </script>""".replace("SCENE", scene)
    ).encode()

    class Server(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path == "/":
                data = html
                kind = "text/html"
            elif self.path[1:] in js:
                data = js[self.path[1:]]
                kind = "application/javascript"
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            sz = int(self.headers.get("Content-Length", 0))
            if (
                self.path != "/frame"
                or self.headers.get("Origin") != url
                or not 0 < sz < 16000000
            ):
                return self.send_error(403)
            proc.stdin.write(self.rfile.read(sz))
            self.send_response(204)
            self.end_headers()

    codec = encode()
    with (
        ThreadingHTTPServer(("127.0.0.1", 0), Server) as server,
        tempfile.TemporaryDirectory(dir=library) as tmp,
    ):
        url = f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        directory = Path(tmp)
        parts = []
        try:
            with sync_playwright() as pw:
                for first in range(0, total, 600):
                    end = min(total, first + 600)
                    b = launch(pw)
                    pg = b.new_page(viewport={"width": 1080, "height": 1920})
                    pg.on("pageerror", lambda err: print(str(err)[:200]))
                    pg.goto(url)
                    pg.wait_for_function("!!window.render", timeout=30000)
                    if scene == "room":
                        save(library / "landings.json", pg.evaluate("window.landing"))
                    part = directory / f"{first}.mp4"
                    cmd = [
                        "ffmpeg",
                        "-y",
                        "-v",
                        "error",
                        "-f",
                        "image2pipe",
                        "-framerate",
                        "60",
                        "-c:v",
                        "mjpeg",
                        "-i",
                        "-",
                        "-an",
                        "-vf",
                        "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1",
                        *codec,
                        "-colorspace",
                        "bt709",
                        str(part),
                    ]
                    proc = sp.Popen(cmd, stdin=sp.PIPE)
                    try:
                        for i in range(first, end, 120):
                            pg.evaluate("([i,j])=>render(i,j)", [i, min(end, i + 120)])
                            print(scene, min(end, i + 120), total, flush=True)
                    finally:
                        proc.stdin.close()
                        code = proc.wait()
                        b.close()
                    if code or int(probe(part)[0]["nb_frames"]) != end - first:
                        raise RuntimeError("Thiếu khung hình")
                    parts.append(part)
        finally:
            server.shutdown()
        (directory / "list.txt").write_text(
            "\n".join(f"file '{p.name}'" for p in parts)
        )
        ff(
            "-f",
            "concat",
            "-i",
            directory / "list.txt",
            "-c",
            "copy",
            directory / "full.mp4",
        )
        if int(probe(directory / "full.mp4")[0]["nb_frames"]) != total:
            raise ValueError("Không đủ khung hình")
        (directory / "full.mp4").replace(library / (scene + ".mp4"))
