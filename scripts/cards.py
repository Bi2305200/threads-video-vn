import base64
import html
from datetime import datetime, timedelta, timezone
from pathlib import Path

from public_threads import launch, sync_playwright

ASSETS = Path(__file__).resolve().parents[1] / "assets"
ico = [
    "M12 21C8 18.2 2 14.1 2 8.2C2 2.6 8 1 12 6C16 1 22 2.6 22 8.2C22 14.1 16 18.2 12 21Z",
    "M20.65 16.1 22 22l-5.93-1.62A9.5 9.5 0 1 1 20.65 16.1Z",
    "M3 11V9c0-2.6 1.6-4 4.5-4H19l-3.7-3.3M19 5l-3.7 3.7 M21 13v2c0 2.6-1.6 4-4.5 4H5l3.7 3.3M5 19l3.7-3.7",
    "M3.2 3.4 22 11.25Q23.5 12 22 12.75L3.2 20.6Q1.4 21.4 2.2 19.3L5.1 12 2.2 4.7Q1.4 2.6 3.2 3.4ZM5.1 12H15",
]


def sym(i, fill=False):
    return f'<svg width="20" height="20" viewBox="0 0 24 24" fill="{"#fff" if fill else "none"}" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="{ico[i]}"/></svg>'


def paint(job, pages, rows):
    logo = (ASSETS / "threads.svg").read_text(encoding="utf-8-sig")
    style = """
    *{box-sizing:border-box}
    body{margin:0;background:transparent;color:#101010;font:400 19.5px/1.255 "Roboto","Segoe UI",Arial,sans-serif}
    article{position:relative;margin-top:24px;width:414px;border-radius:15px;background:#fff;padding:13px 14px 14px 66px}
    .ava{position:absolute;top:13px;left:14px;width:39px;height:39px;border-radius:100%;background:#eceff4;display:grid;place-items:center;font-weight:650}
    .ava img{width:100%;height:100%;object-fit:cover;border-radius:50%}
    .ava b{position:absolute;right:-2px;bottom:-1px;background:#111;color:white;border-radius:50%;border:1.5px solid white;display:grid;place-items:center;width:16px;height:16px;font:700 12px/12px Arial}
    header{display:flex;align-items:center;gap:6px;line-height:22px;margin-bottom:6px;font-size:16.8px;font-weight:700;letter-spacing:-.22px}
    header span{color:#747474;white-space:nowrap;font-weight:400;font-size:14px}
    header strong{overflow-wrap:anywhere}
    header svg{flex-shrink:0;width:19px;height:19px;margin-left:auto}
    p{white-space:pre-wrap;overflow-wrap:anywhere;margin:0;letter-spacing:-.1px}
    footer{display:flex;align-items:center;justify-content:flex-start;gap:18px;margin-top:14px}
    footer div{display:flex;align-items:center;gap:4px;font-size:14px;white-space:nowrap;letter-spacing:-.2px}
    footer svg{width:20px;height:20px}
    """
    byid = {r["id"]: r for r in rows}
    measures = []
    with sync_playwright() as pw:
        b = launch(pw)
        pg = b.new_page(viewport={"width": 540, "height": 1200}, device_scale_factor=2)
        for i, item in enumerate(pages):
            row = byid[item["source"]]
            name = html.escape(row["author"])
            y, m, d = (
                datetime.fromisoformat(row["time"].replace("Z", "+00:00"))
                .astimezone(timezone(timedelta(hours=7)))
                .date()
                .isoformat()
                .split("-")
            )
            avatar = job / "avatars" / (row["id"] + ".png")
            av = name.lstrip("_.")[:1].upper() or "@"
            if avatar.is_file():
                av = (
                    '<img src="data:image/png;base64,'
                    + base64.b64encode(avatar.read_bytes()).decode()
                    + '">'
                )
            metrics = "".join(
                f"<div>{sym(j)}{html.escape(a or '')}</div>"
                for j, a in enumerate(row["counts"])
            )
            pg.set_content(f"""<!doctype html><meta charset="utf-8"><style>{style}</style>
            <article><div class="ava">{av}<b>+</b></div>
            <header><strong>{name}</strong><span>{d}/{m}/{y[2:]}</span>{logo}</header>
            <p>{html.escape(item["text"].strip())}</p><footer>{metrics}</footer></article>""")
            info = pg.evaluate(r"""()=>{
                let res=[],node=document.querySelector("p").firstChild;
                for(const m of node.data.matchAll(/\S+/gu)){
                  let r=new Range();r.setStart(node,m.index);r.setEnd(node,m.index+m[0].length);
                  const b=r.getBoundingClientRect();res.push([m[0],...[b.left,b.top,b.right,b.bottom].map(v=>Math.round(v*2))])
                }
                let a=document.querySelector("article");
                return [res,Math.ceil(a.getBoundingClientRect().bottom+1),a.scrollWidth]
            }""")
            if (
                info[2] > 415
                or info[1] > 515
                or len(info[0]) != len(item["text"].split())
            ):
                raise ValueError("Cần chia thẻ nhỏ hơn để tránh cắt mất chữ.")
            measures.append(info[0])
            pg.screenshot(
                path=str(job / f"post{i}.png"),
                clip=dict(x=0, y=0, width=414, height=info[1]),
                omit_background=True,
            )
        b.close()
    return measures
