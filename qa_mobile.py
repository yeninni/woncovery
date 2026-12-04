import threading, http.server, os, json
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), http.server.SimpleHTTPRequestHandler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % httpd.server_address[1]
out = os.path.join(ROOT, "qa")
errors = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 393, "height": 852}, device_scale_factor=1)
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    for name in ["index", "goods", "pickup"]:
        page.goto(base + name + ".html", wait_until="networkidle")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(out, "m2-%s.png" % name), full_page=True)
    page.goto(base + "goods.html", wait_until="networkidle")
    for pid in ["p-auth-home", "p-emblem-towel", "p-varsity", "p-cheer-stick"]:
        page.locator("#" + pid).screenshot(path=os.path.join(out, "card-%s.png" % pid))
    b.close()
httpd.shutdown()
print(json.dumps({"errors": errors}, ensure_ascii=False))
