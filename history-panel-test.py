"""Offline WebView-shaped tests for the local notification history page."""
from pathlib import Path
import time
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent
HTML = ROOT / "notification-history.html"
NOW = int(time.time() * 1000)
ENTRIES = [
    {"id": "system-new", "at": NOW, "kind": "system", "title": "Connection restored", "body": "Zeph Companion is connected again.", "fresh": True},
    {"id": "file-old", "at": NOW - 3_600_000, "kind": "files", "title": "Transfer complete", "body": "science-notes.txt was sent to School PC.", "fresh": True},
    {"id": "phone-yesterday", "at": NOW - 86_400_000, "kind": "phone", "title": "Message received", "body": "A private preview stays as plain text <img src=x onerror=alert(1)>.", "fresh": False},
]

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, executable_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    context = browser.new_context(viewport={"width": 720, "height": 720}, color_scheme="light")
    page = context.new_page()
    page.set_default_timeout(5000)
    errors, external, messages = [], [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: external.append(request.url) if not request.url.startswith("file://") else None)
    page.add_init_script("""
      window.__messages=[];
      window.chrome={webview:{postMessage(value){window.__messages.push(value)},
        addEventListener(name,callback){if(name==='message')window.__historyHandler=callback}}};
      window.__sendHistory=data=>window.__historyHandler({data});
    """)
    page.goto(HTML.as_uri())
    page.get_by_text("History is unavailable.").wait_for()
    assert page.evaluate("window.__messages") == ["ready"]
    def send(entries=ENTRIES, **changes):
        state = {"history": True, "enabled": True, "dark": False, "status": "Saved on this PC for this account.", "attention": False, "entries": entries}
        state.update(changes)
        page.evaluate("data=>window.__sendHistory(data)", state)

    send()
    cards = page.locator("article.entry")
    assert cards.count() == 3
    assert [cards.nth(i).get_attribute("data-id") for i in range(3)] == ["system-new", "file-old", "phone-yesterday"]
    assert page.get_by_text("Today", exact=True).count() == 1
    assert page.get_by_text("Yesterday", exact=True).count() == 1
    assert page.get_by_text("New", exact=True).count() == 2
    assert page.locator("article.entry").last.locator("img").count() == 0
    assert page.locator("article.entry").last.locator(".entry-body").inner_text().startswith("A private preview")
    page.screenshot(path=str(ROOT / "notification-history-light.png"), full_page=True)

    page.get_by_role("button", name="Phone", exact=True).click()
    assert cards.count() == 1 and cards.first.get_attribute("data-id") == "phone-yesterday"
    page.get_by_role("button", name="Files & transfers").click()
    assert cards.count() == 1 and cards.first.get_attribute("data-id") == "file-old"
    page.get_by_role("button", name="System", exact=True).click()
    assert cards.count() == 1 and cards.first.get_attribute("data-id") == "system-new"
    page.get_by_role("button", name="All", exact=True).click()

    page.get_by_role("button", name="Delete Connection restored").focus()
    send()
    assert page.evaluate("document.activeElement.getAttribute('aria-label')") == "Delete Connection restored"

    search = page.get_by_role("searchbox", name="Search notifications")
    search.fill("school pc")
    assert cards.count() == 1 and cards.first.get_attribute("data-id") == "file-old"
    search.fill("not here")
    assert page.get_by_text("No matching notifications").count() == 1
    page.get_by_role("button", name="Clear search").click()
    assert cards.count() == 3 and page.evaluate("document.activeElement.id") == "search"
    search.fill("science")
    send()
    assert page.evaluate("document.activeElement.id") == "search" and search.input_value() == "science"
    page.get_by_role("button", name="Clear search").click()

    page.get_by_role("button", name="Mark reviewed").click()
    assert page.evaluate("window.__messages.at(-1)") == "review:system-new"
    page.get_by_role("button", name="Delete Transfer complete").click()
    assert page.evaluate("window.__messages.at(-1)") == "delete:file-old"
    page.get_by_role("button", name="Clear all").click()
    assert page.get_by_role("alertdialog").is_visible()
    assert page.evaluate("document.activeElement.id") == "cancelClear"
    # New data does not change the newest ID captured when confirmation opened.
    send([{**ENTRIES[0], "id": "later-arrival", "at": NOW + 1000}, *ENTRIES])
    assert cards.first.get_attribute("data-id") == "later-arrival"
    page.get_by_role("button", name="Delete all", exact=True).click()
    assert page.evaluate("window.__messages.at(-1)") == "clear:system-new"
    page.get_by_role("button", name="Clear all", exact=True).click()
    page.keyboard.press("Escape")
    assert not page.get_by_role("alertdialog").is_visible()
    assert page.evaluate("document.activeElement.id") == "clear"

    page.get_by_role("button", name="Settings").click()
    page.get_by_role("button", name="Close notification history").click()
    assert page.evaluate("window.__messages.slice(-2)") == ["settings", "close"]

    send([], enabled=False, status="")
    assert page.get_by_text("No notifications yet").is_visible()
    assert page.locator("#state").inner_text() == "History is off. Turn it on in Settings to save new alerts."
    assert page.get_by_text("History is off.", exact=False).count() == 1
    assert page.get_by_role("button", name="Clear all", exact=True).is_disabled()
    assert page.get_by_role("button", name="Mark reviewed").is_disabled()
    send(ENTRIES, dark=True)
    assert page.locator("html").evaluate("el=>el.classList.contains('dark')")
    page.screenshot(path=str(ROOT / "notification-history-dark.png"), full_page=True)
    page.set_viewport_size({"width": 704, "height": 675})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert page.get_by_role("button", name="Mark reviewed").is_visible()
    page.set_viewport_size({"width": 385, "height": 340})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert page.get_by_role("button", name="Mark reviewed").is_visible()
    def in_view(selector):
        return page.locator(selector).first.evaluate("""el=>{
          const r=el.getBoundingClientRect();
          const clip=el.closest('#listWrap')?.getBoundingClientRect();
          return r.width>0 && r.height>0 && r.left>=0 && r.right<=innerWidth &&
            r.top>=Math.max(0,clip?.top || 0) && r.bottom<=Math.min(innerHeight,clip?.bottom || innerHeight);
        }""")

    assert in_view(".entry-title") and in_view(".entry-body")
    assert in_view("#state") and in_view("#count") and page.locator("#scope").is_hidden()
    expect(page.locator("#clear")).to_have_accessible_description("", timeout=500)
    expect(page.locator("#review")).to_have_accessible_description("Reviewing alerts leaves your file count unchanged.")
    new_only = page.get_by_role("checkbox", name="New only")
    new_only.focus()
    page.keyboard.press("Space")
    assert cards.count() == 2 and in_view("#scope")
    expect(page.locator("#clear")).to_have_accessible_description("Mark reviewed and Clear all include hidden alerts.")
    page.get_by_role("button", name="Files & transfers").click()
    search.fill("science")
    assert cards.count() == 1 and in_view(".entry-title")
    assert page.locator("#count").inner_text() == "1 of 3 notifications"
    page.locator("#review").click()
    assert page.evaluate("window.__messages.at(-1)") == "review:system-new"
    page.locator("#clear").click()
    assert page.locator(".shell").evaluate("el=>el.inert")
    page.keyboard.press("Shift+Tab")
    assert page.evaluate("document.activeElement.id") == "confirmClear"
    page.keyboard.press("Escape")
    search.fill("missing")
    assert in_view("#resetFilters")
    send(attention=True, status="Session only. Zeph could not confirm the account. Temporary entries clear when the account is confirmed.")
    assert in_view("#state") and in_view("#resetFilters")
    page.locator("#resetFilters").focus()
    send(dark=True)
    assert page.evaluate("document.activeElement.id") == "resetFilters"
    page.keyboard.press("Enter")
    assert cards.count() == 3 and not new_only.is_checked() and not search.input_value()
    assert page.evaluate("document.activeElement.id") == "search" and page.locator("#scope").is_hidden()
    warning = "History storage is unavailable. Recent changes may only last this session."
    send(status=warning, attention=True)
    assert in_view("#state") and page.locator("#state").inner_text() == warning
    send(ENTRIES, enabled=False, status="Notification history is off.")
    assert not cards.count() and page.locator("#review").is_disabled()
    many = [dict(ENTRIES[0], id=str(i)) for i in range(30)]
    send(many)
    page.set_viewport_size({"width": 704, "height": 675})
    assert page.locator(".toolbar").bounding_box()["height"] < 70
    assert in_view("article:nth-of-type(4)")
    # Incoming notifications must not push the focused delete button off screen.
    cards.nth(3).locator("button").focus()
    send([*ENTRIES, *many])
    assert page.evaluate("document.activeElement.closest('article').dataset.id") == "3"
    assert in_view("article[data-id='3'] button")
    search.focus()
    send(many)
    anchor = cards.nth(12)
    anchor.evaluate("el=>el.scrollIntoView({block:'start'})")
    page.locator("#listWrap").evaluate("el=>el.scrollTop+=25")
    y = anchor.bounding_box()["y"]
    send([ENTRIES[1], *many])
    assert abs(cards.nth(13).bounding_box()["y"] - y) < 1
    send(dark=True)
    page.set_viewport_size({"width": 390, "height": 800})
    page.screenshot(path=str(ROOT / "notification-history-narrow.png"), full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.emulate_media(forced_colors="active", reduced_motion="reduce")
    assert page.locator("#review").evaluate("el=>getComputedStyle(el).transitionDuration") == "0s"
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    source = HTML.read_text(encoding="utf-8")
    assert "localStorage" not in source and "fetch(" not in source and "XMLHttpRequest" not in source
    assert not external, external
    assert not errors, errors
    print("PASS offline bridge, ordering, date groups, text safety, filters, search, review, delete, captured clear, focus, states, themes, narrow layout, forced colors")
    browser.close()
