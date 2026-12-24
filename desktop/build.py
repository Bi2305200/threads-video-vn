"""Build a single Windows x64 executable using .NET Framework and WebView2."""

import argparse
import hashlib
import os
import shutil
import subprocess as sp
import urllib.request
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
a = argparse.ArgumentParser()
a.add_argument("--build", type=Path, default=ROOT / ".build")
a.add_argument("--output", type=Path, default=ROOT / "LuotStudio.exe")
a.add_argument("--three", type=Path)
args = a.parse_args()
build = args.build.resolve()
build.mkdir(parents=True, exist_ok=True)


def obtain(pkg, ver, file, digest):
    path = build / file
    if not path.exists():
        with (
            urllib.request.urlopen(
                f"https://api.nuget.org/v3-flatcontainer/{pkg}/{ver}/{pkg}.{ver}.nupkg",
                timeout=90,
            ) as r,
            path.open("wb") as f,
        ):
            shutil.copyfileobj(r, f)
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError("Mã gói không khớp " + pkg)
    return path


web = obtain(
    "microsoft.web.webview2",
    "1.0.2903.40",
    "webview2.zip",
    "ef128016dd1e51c59178c827ed5b8aa3322c57afa8675d930f8109505542ad74",
)
py = obtain(
    "python",
    "3.12.10",
    "python.zip",
    "0eb85c2dfccccf1b17352de4c397f69194035b7d37149eacc16f1147d93de3b8",
)
sdk = build / "sdk"
with zipfile.ZipFile(web) as z:
    for p in [
        "lib/net462/Microsoft.Web.WebView2.Core.dll",
        "lib/net462/Microsoft.Web.WebView2.WinForms.dll",
        "build/native/x64/WebView2Loader.dll",
        "LICENSE.txt",
        "NOTICE.txt",
    ]:
        z.extract(p, sdk)
three = args.three
if not three:
    sp.run(
        [
            shutil.which("npm.cmd"),
            "install",
            "--ignore-scripts",
            "--no-fund",
            "--no-audit",
            "--prefix",
            str(build),
            "three@0.180.0",
        ],
        check=True,
    )
    three = build / "node_modules/three"
dlls = sdk / "lib/net462"
payload = build / "application.zip"
with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for pattern in [
        "assets/*.js",
        "assets/*.ogg",
        "assets/*.svg",
        "scripts/*.py",
        "scripts/read.js",
        "desktop/worker.py",
        "desktop/studio.html",
        "requirements.txt",
    ]:
        for f in ROOT.glob(pattern):
            z.write(f, str(f.relative_to(ROOT)))
    for f in [
        "build/three.module.js",
        "build/three.core.js",
        "examples/jsm/geometries/RoundedBoxGeometry.js",
        "LICENSE",
    ]:
        z.write(three / f, "three/" + f)
    for name in ["Core", "WinForms"]:
        n = "Microsoft.Web.WebView2." + name + ".dll"
        z.write(dlls / n, n)
    z.write(sdk / "build/native/x64/WebView2Loader.dll", "WebView2Loader.dll")
    for n in ["NOTICE.txt", "LICENSE.txt"]:
        z.write(sdk / n, "WebView2-" + n)
    with zipfile.ZipFile(py) as p:
        z.writestr("Python-LICENSE.txt", p.read("tools/LICENSE.txt"))
im = Image.new("RGBA", (256, 256))
draw = ImageDraw.Draw(im)
draw.rounded_rectangle((5, 5, 251, 251), 62, fill="#1B1D20")
draw.rounded_rectangle((44, 55, 212, 185), 40, fill="#ffb942")
draw.polygon([(72, 170), (72, 214), (126, 173)], fill="#ffb942")
draw.polygon([(108, 86), (108, 153), (163, 119)], fill="#17181a")
im.save(build / "studio.ico", sizes=[(i, i) for i in (16, 24, 32, 48, 64, 128, 256)])
csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
args.output.parent.mkdir(parents=True, exist_ok=True)
sp.run(
    [
        csc,
        "/nologo",
        "/target:winexe",
        "/platform:x64",
        "/codepage:65001",
        "/optimize+",
        "/win32icon:" + str(build / "studio.ico"),
        "/out:" + str(args.output.resolve()),
        "/resource:" + str(py) + ",python.zip",
        "/resource:" + str(payload) + ",application.zip",
        "/r:System.IO.Compression.dll",
        "/r:System.Windows.Forms.dll",
        "/r:System.Drawing.dll",
        "/r:" + str(dlls / "Microsoft.Web.WebView2.Core.dll"),
        "/r:" + str(dlls / "Microsoft.Web.WebView2.WinForms.dll"),
        ROOT / "desktop/Studio.cs",
    ],
    check=True,
)
print(args.output, args.output.stat().st_size)
