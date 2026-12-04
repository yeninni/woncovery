import threading, http.server, os, json
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), http.server.SimpleHTTPRequestHandler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % httpd.server_address[1]
out = os.path.join(ROOT, "qa")
errors = []
rep = {}

def watch(page, tag):
    page.on("console", lambda m: errors.append((tag, m.text)) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append((tag, str(e))))

with sync_playwright() as p:
    b = p.chromium.launch()

    # Desktop final views
    ctx = b.new_context(viewport={"width": 1440, "height": 1000})
    page = ctx.new_page(); watch(page, "desktop")
    page.goto(base + "index.html", wait_until="networkidle")
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(out, "final-index.png"), full_page=True)
    page.locator(".zone-layout").screenshot(path=os.path.join(out, "final-map.png"))
    page.click('.zone-tab[data-zone="uniform"]')
    page.wait_for_timeout(3300)
    page.locator(".zone-layout").screenshot(path=os.path.join(out, "final-map-uniform.png"))
    page.click('[data-scenario="rush"]')
    page.wait_for_timeout(500)
    page.locator(".zone-layout").screenshot(path=os.path.join(out, "final-map-rush.png"))

    # pickup in rush
    page.goto(base + "goods.html", wait_until="networkidle")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(out, "final-goods.png"), full_page=True)
    page.locator(".goods-card").first.locator("[data-open]").click()
    page.wait_for_timeout(300)
    page.click(".opt-dialog .size-chip:not(.is-out)")
    page.click("#opt-add")
    page.wait_for_timeout(300)
    page.goto(base + "pickup.html", wait_until="networkidle")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(out, "final-pickup-rush.png"), full_page=True)
    page.locator(".slot:not([disabled])").first.click()
    page.check("#agree")
    page.click("#confirm")
    page.wait_for_timeout(800)
    page.screenshot(path=os.path.join(out, "final-ticket.png"), full_page=True)
    rep["qr"] = page.locator("#qrBox svg").count()
    rep["ticketCode"] = page.locator("#ticketCode").inner_text()
    ctx.close()

    # Mobile pickup flow
    ctx = b.new_context(viewport={"width": 393, "height": 852}, device_scale_factor=1)
    page = ctx.new_page(); watch(page, "mobile")
    page.goto(base + "goods.html", wait_until="networkidle")
    page.locator(".goods-card").nth(1).locator("[data-open]").click()
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(out, "m3-dialog.png"))
    page.click(".opt-dialog .size-chip:not(.is-out)")
    page.click("#opt-add")
    page.wait_for_timeout(300)
    page.goto(base + "pickup.html", wait_until="networkidle")
    page.wait_for_timeout(300)
    page.locator(".slot:not([disabled])").first.click()
    page.check("#agree")
    page.click("#confirm")
    page.wait_for_timeout(800)
    page.screenshot(path=os.path.join(out, "m3-ticket.png"), full_page=True)
    rep["m_qr"] = page.locator("#qrBox svg").count()
    ctx.close()
    b.close()

httpd.shutdown()
print(json.dumps({"errors": errors, "report": rep}, ensure_ascii=False))
