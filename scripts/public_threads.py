"""Read rendered public Threads pages. No account data, saved browser state or hidden API."""

import math
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlsplit

from playwright.sync_api import Error as BrowserError
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
JS = (ROOT / "read.js").read_text(encoding="utf-8-sig")
HOST = "https://www.threads.com"
DEFAULT = ["đi làm", "tò mò", "đặt tên", "chuyện cười", "gia đình"]


class SourceError(ValueError):
    pass


def permalink(url):
    u = urlsplit(url.strip())
    if u.scheme != "https" or u.netloc.lower() not in (
        "threads.com",
        "www.threads.com",
        "threads.net",
        "www.threads.net",
    ):
        raise SourceError("Chỉ nhận liên kết https trực tiếp đến bài Threads.")
    m = re.fullmatch(r"/@([a-zA-Z0-9_.]{1,40})/post/([a-zA-Z0-9_-]{5,64})/?", u.path)
    if not m:
        raise SourceError("Cần URL dạng https://www.threads.com/@tacgia/post/MA_BAI")
    return f"{HOST}/@{m[1]}/post/{m[2]}"


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def number(v):
    if not v:
        return 0
    m = re.fullmatch(r"([\d.,]+)(K|M|B|N|Tr)?", v, re.I)
    if not m:
        return 0
    n, unit = m.groups()
    if unit and not re.fullmatch(r"\d+(?:[.,]\d+)?", n):
        return 0
    if not unit:
        return int(re.sub(r"\D", "", n) or "0")
    return int(
        float(n.replace(",", "."))
        * {"k": 1000, "m": 1e6, "b": 1e9, "n": 1000, "tr": 1e6}[unit.lower()]
    )


def potential(row, days, now, include_video=False):
    age = (
        now - datetime.fromisoformat(row["time"].replace("Z", "+00:00"))
    ).total_seconds() / 86400
    if age < -0.05 or age > days:
        return 0
    likes, replies, reposts, shares = map(number, row["counts"])
    if (
        not replies
        or re.match(r"^(Đang trả lời|Replying to)\s+@", row["text"], re.I)
        or (row["attached"] and not (include_video and row.get("video")))
        or not 42 <= len(row["text"]) <= 1700
    ):
        return 0
    if not re.search("[ăâêôơưđàáảãạèéẻẽẹìíỉĩịòóỏõọùúủũụỳýỷỹạ-ỹ]", row["text"], re.I):
        return 0
    return round(
        (math.log1p(likes + 4 * replies + 2 * reposts + shares) + math.log1p(replies))
        / (1 + max(age, 0) / 3) ** 0.65,
        3,
    )


def launch(pw):
    try:
        return pw.chromium.launch(
            channel="chrome", headless=True, chromium_sandbox=True
        )
    except BrowserError:
        try:
            return pw.chromium.launch(
                channel="msedge", headless=True, chromium_sandbox=True
            )
        except BrowserError:
            return pw.chromium.launch(headless=True, chromium_sandbox=True)


class Reader:
    def __enter__(self):
        self.pw = sync_playwright().start()
        self.b = launch(self.pw)
        self.p = self.b.new_page(
            locale="vi-VN", viewport={"width": 1280, "height": 940}
        )
        return self

    def __exit__(self, *_):
        self.b.close()
        self.pw.stop()

    def load(self, url, kind):
        p = self.p
        res = p.goto(url, wait_until="domcontentloaded", timeout=35000)
        if not res or res.status != 200:
            raise SourceError("Threads trả lỗi HTTP " + str(res.status if res else ""))
        if urlsplit(p.url).netloc not in ("www.threads.com", "threads.com"):
            raise SourceError("Trang chuyển hướng khỏi Threads.")
        try:
            p.wait_for_selector('a[href*="/post/"] time[datetime]', timeout=8500)
        except BrowserError:
            raise SourceError(
                "Không thấy bài công khai. Threads có thể yêu cầu đăng nhập hoặc từ khóa không có kết quả."
            )
        p.wait_for_timeout(900)
        data = p.evaluate(JS, kind)
        # The timestamp can be visible several seconds before the action buttons hydrate.
        for _ in range(7):
            if data and len(data) >= (4 if kind == "search" else 2):
                break
            p.wait_for_timeout(650)
            data = p.evaluate(JS, kind)
        if not data:
            raise SourceError(
                "Chưa xác định được thẻ văn bản công khai, không suy đoán nội dung."
            )
        return data

    def discover(self, queries, days=7, include_video=False):
        now = datetime.now(timezone.utc)
        ranked = {}
        log = []
        for q in dict.fromkeys(queries or DEFAULT):
            url = HOST + "/search?q=" + quote(q.strip()) + "&serp_type=top"
            try:
                rows = self.load(url, "search")
            except (SourceError, BrowserError) as e:
                log.append(dict(query=q, url=url, reason=str(e)[:160]))
                continue
            found = 0
            for row in rows:
                score = potential(row, days, now, include_video)
                if score <= 0:
                    continue
                found += 1
                ranked.setdefault(row["id"], dict(**row, score=score, queries=[]))[
                    "queries"
                ].append(q)
            log.append(dict(query=q, url=url, seen=len(rows), eligible=found))
        return dict(
            checked=stamp(),
            days=days,
            searches=log,
            top=sorted(ranked.values(), key=lambda r: -r["score"]),
        )

    def thread(self, url, portraits=None):
        canonical = permalink(url)
        rows = self.load(canonical, "post")
        if permalink(self.p.url) != canonical:
            raise SourceError("Trang đích không đúng liên kết đã chọn.")
        # Wait briefly for the public reply panel, without going through a login prompt.
        for _ in range(3):
            if len(rows) > 1:
                break
            self.p.wait_for_timeout(900)
            rows = self.p.evaluate(JS, "post")
        result = verified(canonical, rows)
        if portraits:
            self.portraits(portraits, [result["post"], *result["replies"]])
        return result

    def portraits(self, portraits, rows):
        portraits.mkdir(parents=True, exist_ok=True)
        for r in rows:
            try:
                portrait = self.p.locator('[data-tvv-avatar="' + r["id"] + '"]').first
                dest = portraits / (r["id"] + ".png")
                if dest.exists():
                    dest.unlink()
                if portrait.count() and portrait.evaluate(
                    "(im)=>im.complete && im.naturalWidth>0"
                ):
                    # Copy the displayed avatar pixels alone. Sticky headers and page text
                    # can cover the original bounding box when taking a scrolling screenshot.
                    thumb = portrait.evaluate_handle("""im=>{
                      const c=document.createElement('canvas');
                      c.width=c.height=96;
                      c.style.cssText='position:fixed;left:40px;top:40px;z-index:2147483647;width:96px;height:96px;background:white';
                      const w=im.naturalWidth,h=im.naturalHeight,s=Math.min(w,h);
                      c.getContext('2d').drawImage(im,(w-s)/2,(h-s)/2,s,s,0,0,96,96);
                      document.body.appendChild(c);
                      return c;
                    }""")
                    try:
                        if thumb.evaluate("c=>document.elementFromPoint(88,88)===c"):
                            thumb.screenshot(path=str(dest), timeout=1800)
                    finally:
                        thumb.evaluate("c=>c.remove()")
                        thumb.dispose()
            except BrowserError:
                pass


def verified(url, rows):
    roots = [r for r in rows if r["kind"] == "post"]
    if len(roots) != 1 or roots[0]["url"] != url:
        raise SourceError("Không xác minh được bài chính.")
    root = roots[0]
    valid = []
    ids = set()
    for row in rows:
        if row["kind"] not in ("post", "reply"):
            continue
        link = permalink(row["url"])
        if (
            link != HOST + "/@" + row["author"] + "/post/" + row["id"]
            or not row["text"].strip()
        ):
            raise SourceError("Nội dung và đường dẫn tác giả không khớp.")
        if row["id"] in ids:
            continue
        ids.add(row["id"])
        if row["kind"] == "reply":
            valid.append(row)
    if not valid:
        raise SourceError("Không có phản hồi chữ công khai xác minh được dưới bài này.")
    return dict(checked=stamp(), post=root, replies=valid)
