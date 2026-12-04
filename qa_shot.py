import threading, http.server, socketserver, os, sys, json
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
PORT = 8899
Handler = http.server.SimpleHTTPRequestHandler
httpd = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
httpd.allow_reuse_address = True
threading.Thread(target=httpd.serve_forever, daemon=True).start()

out = os.path.join(ROOT, "qa")
os.makedirs(out, exist_ok=True)
errors = []

pages = [
    ("index", "http://127.0.0.1:%d/index.html" % PORT),
    ("goods", "http://127.0.0.1:%d/goods.html" % PORT),
    ("pickup", "http://127.0.0.1:%d/pickup.html" % PORT),
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    for name, url in pages:
        for label, vw, vh in [("desktop", 1440, 1000), ("mobile", 393, 852)]:
            ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1)
            page = ctx.new_page()
            page.on("console", lambda m, n=name, l=label: errors.append((n, l, "console", m.type, m.text)) if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e, n=name, l=label: errors.append((n, l, "pageerror", str(e))))
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(900)
            page.screenshot(path=os.path.join(out, "%s-%s.png" % (name, label)), full_page=(label == "desktop"))
            if name == "index":
                page.locator(".zone-layout").screenshot(path=os.path.join(out, "index-map-%s.png" % label))
            ctx.close()
    browser.close()

httpd.shutdown()
print(json.dumps(errors, ensure_ascii=False, indent=1))
