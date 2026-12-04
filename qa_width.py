import threading, http.server, json
from playwright.sync_api import sync_playwright

PORT = 0
httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), http.server.SimpleHTTPRequestHandler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
PORT = httpd.server_address[1]
base = "http://127.0.0.1:%d/" % PORT

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 393, "height": 852}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    out = {}
    for name in ["index", "goods", "pickup"]:
        page.goto(base + name + ".html", wait_until="networkidle")
        page.wait_for_timeout(400)
        out[name] = page.evaluate("""() => {
          const vw = document.documentElement.clientWidth;
          const bad = [];
          document.querySelectorAll('body *').forEach(el => {
            const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > vw + 0.5 || r.left < -0.5)) {
              bad.push({tag: el.tagName, cls: (el.className && el.className.toString().slice(0,40)), left: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width)});
            }
          });
          return {vw, scrollWidth: document.documentElement.scrollWidth, bad: bad.slice(0, 12)};
        }""")
    b.close()
httpd.shutdown()
print(json.dumps(out, ensure_ascii=False, indent=1))
