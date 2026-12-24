;(kind) => {
  const out = [],
    seen = new Set()
  const container = '[data-pressable-container="true"]'
  const visible = (e) =>
    !!(e && e.getClientRects().length && getComputedStyle(e).visibility !== "hidden")
  const entry =
    kind === "post" ? '[data-pagelet^="threads_post_"]' : '[data-pagelet^="threads_search_results"]'
  const base = document.querySelector('[data-pagelet^="threads_post_target_"]')
  const headings = [...document.querySelectorAll('h2,h3,[role="heading"],span[dir]')].filter(
    (e) =>
      !e.closest(container) &&
      /^(More threads|Discover more|Related threads|Suggested for you|Có thể bạn thích|Khám phá thêm|Các bài viết liên quan|Bài viết được đề xuất|Xem thêm trên Threads)$/i.test(
        e.innerText?.trim(),
      ),
  )
  const prefix = "https://www.threads.com"
  for (const tm of document.querySelectorAll('a[href*="/post/"] time[datetime]')) {
    const link = tm.closest("a"),
      path = link.pathname.replace(/\/$/, "")
    const match = path.match(/^\/@([\w.]+)\/post\/([\w-]+)$/)
    const box = tm.closest(container),
      page = tm.closest("[data-pagelet]")
    if (
      !["https://www.threads.com", "https://threads.com"].includes(link.origin) ||
      !match ||
      !visible(tm) ||
      !box ||
      !page?.matches(entry) ||
      box.parentElement.closest(container)
    )
      continue
    if (
      kind === "post" &&
      (!base ||
        (!base.contains(tm) &&
          (!(base.compareDocumentPosition(box) & 4) ||
            !page.matches('[data-pagelet^="threads_post_page_"]') ||
            !box.closest("[data-virtualized]") ||
            headings.some((n) => n.compareDocumentPosition(box) & 4))))
    )
      continue
    if (seen.has(match[2]) || box.querySelectorAll("time").length !== 1) continue
    if (
      ![...box.querySelectorAll("a[href]")].some(
        (e) => e.pathname === "/@" + match[1] && e.innerText.trim() === match[1],
      )
    )
      continue
    const actions = [...box.querySelectorAll('[role="button"]')].filter(
      (e) => e.closest(container) === box,
    )
    const labels = [
      ["Thích", "Like", "Bỏ thích", "Unlike"],
      ["Bình luận", "Reply", "Comment"],
      ["Đăng lại", "Repost"],
      ["Chia sẻ", "Share"],
    ]
    const buttons = labels.map((names) =>
      actions.find((b) =>
        [...b.querySelectorAll("svg")].some((s) =>
          names.includes(
            s.getAttribute("title") ||
              s.getAttribute("aria-label") ||
              s.querySelector("title")?.textContent,
          ),
        ),
      ),
    )
    if (!buttons[0] || !buttons[1]) continue
    const counts = buttons.map((b) => {
      if (!b) return null
      const v = b.innerText.trim().replace(/\s+/g, "")
      return /^[0-9.,]+(?:[KMB]|Tr|N)?$/i.test(v) ? v : null
    })
    const parts = [...box.querySelectorAll('span[dir="auto"]')].filter(
      (e) =>
        visible(e) &&
        e.closest(container) === box &&
        !e.parentElement.closest('span[dir="auto"]') &&
        !e.closest('button,a,[role="button"],[role="link"]') &&
        !e.querySelector("time") &&
        tm.compareDocumentPosition(e) & 4 &&
        e.compareDocumentPosition(buttons[0]) & 4,
    )
    // Only the body; a status badge can appear between time and body on author replies.
    const bodies = parts.filter((e) => {
      let p = e
      while (p && p !== box && !p.contains(tm)) p = p.parentElement
      return p === box || (p && p.contains(buttons[0]))
    })
    if (!bodies.length) continue
    const content = bodies
      .map((e) => e.innerText.trim())
      .filter(Boolean)
      .join("\n")
      .trim()
    if (
      !content ||
      bodies.some(
        (e) =>
          e.querySelector("[role=button]") ||
          (e.scrollHeight > e.clientHeight + 3 &&
            e.clientHeight > 0 &&
            getComputedStyle(e).overflow === "hidden"),
      ) ||
      box.querySelector('[data-pressable-container="true"]') ||
      /(?:…\s*(?:xem thêm|more)|\s\d+\/\d+)\s*$/i.test(content)
    )
      continue
    const topic = [...box.querySelectorAll('a[href*="/search"]')]
      .filter((e) => e.compareDocumentPosition(tm) & 4)
      .map((e) => e.innerText.trim())
      .filter(Boolean)[0]
    const avatar = [...box.querySelectorAll("a img")].find(
      (im) => im.closest("a").pathname === "/@" + match[1],
    )
    if (avatar) avatar.setAttribute("data-tvv-avatar", match[2])
    const video = !!box.querySelector("video")
    const attached = video || [...box.querySelectorAll("img")].some(
      (im) => im.getBoundingClientRect().width > 100,
    )
    const wrapper = box.closest("[data-virtualized]")
    const first = wrapper
      ?.querySelector('a[href*="/post/"] time')
      ?.closest("a")
      ?.pathname.split("/")
      .pop()
    out.push({
      id: match[2],
      url: prefix + path,
      author: match[1],
      time: tm.dateTime,
      text: content,
      counts,
      attached,
      video,
      topic: topic || null,
      kind: kind === "search" ? "result" : base.contains(tm) ? "post" : "reply",
      group: first || match[2],
    })
    seen.add(match[2])
  }
  return out
}
