import threading, http.server, socketserver, os, json
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
PORT = 0
http.server.HTTPServer.allow_reuse_address = True
httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), http.server.SimpleHTTPRequestHandler)
PORT = httpd.server_address[1]
threading.Thread(target=httpd.serve_forever, daemon=True).start()
out = os.path.join(ROOT, "qa")
os.makedirs(out, exist_ok=True)
base = "http://127.0.0.1:%d/" % PORT
errors = []
report = {}

def watch(page, tag):
    page.on("console", lambda m: errors.append((tag, m.type, m.text)) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append((tag, "pageerror", str(e))))

with sync_playwright() as p:
    browser = p.chromium.launch()

    # ---------- desktop flows ----------
    ctx = browser.new_context(viewport={"width": 1440, "height": 1000})
    page = ctx.new_page()
    watch(page, "desktop")

    page.goto(base + "index.html", wait_until="networkidle")
    page.click('.zone-tab[data-zone="cheer"]')
    page.wait_for_timeout(1800)
    page.locator(".zone-layout").screenshot(path=os.path.join(out, "flow-zone-cheer.png"))
    page.click('[data-scenario="rush"]')
    page.wait_for_timeout(500)
    page.locator(".map-card").screenshot(path=os.path.join(out, "flow-map-rush.png"))
    page.click('.zone-tab[data-zone="uniform"]')
    page.wait_for_timeout(1500)
    page.locator(".zone-panel").screenshot(path=os.path.join(out, "flow-panel-rush.png"))
    page.click(".zone-panel [data-add]")
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(out, "flow-dialog.png"))
    page.keyboard.press("Escape")

    page.goto(base + "goods.html", wait_until="networkidle")
    report["goods_layout"] = page.evaluate("""() => {
      const q = s => { const el = document.querySelector(s); if (!el) return null; const r = el.getBoundingClientRect(); return {x: Math.round(r.x), w: Math.round(r.width)}; };
      return {layout: q('.goods-layout'), main: q('.goods-main'), grid: q('.goods-grid'), card: q('.goods-card'), cart: q('.cart-panel'), wrap: q('.header-inner')};
    }""")
    page.click('[data-scenario="calm"]')
    page.wait_for_timeout(300)
    page.locator(".goods-card").first.locator("[data-open]").click()
    page.wait_for_timeout(400)
    page.click('.opt-dialog .size-chip:not(.is-out)')
    page.click("#opt-add")
    page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(out, "flow-goods-cart.png"), full_page=False)
    report["cart_count"] = page.locator("[data-cart-count]").first.inner_text()

    page.goto(base + "pickup.html", wait_until="networkidle")
    page.locator(".slot:not([disabled])").first.click()
    page.check("#agree")
    page.wait_for_timeout(200)
    report["confirm_enabled"] = page.is_enabled("#confirm")
    page.click("#confirm")
    page.wait_for_timeout(900)
    report["qr_svg"] = page.locator("#qrBox svg").count()
    report["ticket_code"] = page.locator("#ticketCode").inner_text()
    page.screenshot(path=os.path.join(out, "flow-ticket.png"), full_page=True)
    ctx.close()

    # ---------- mobile ----------
    ctx = browser.new_context(viewport={"width": 393, "height": 852}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    watch(page, "mobile")
    page.goto(base + "index.html", wait_until="networkidle")
    page.wait_for_timeout(600)
    page.screenshot(path=os.path.join(out, "m-index-full.png"), full_page=True)
    page.locator(".zone-layout").screenshot(path=os.path.join(out, "m-zone.png"))
    page.goto(base + "goods.html", wait_until="networkidle")
    page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(out, "m-goods-full.png"), full_page=True)
    page.locator(".goods-card").first.locator("[data-open]").click()
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(out, "m-dialog.png"))
    page.keyboard.press("Escape")
    page.goto(base + "pickup.html", wait_until="networkidle")
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(out, "m-pickup-full.png"), full_page=True)
    ctx.close()
    browser.close()

httpd.shutdown()
print(json.dumps({"errors": errors, "report": report}, ensure_ascii=False, indent=1))
