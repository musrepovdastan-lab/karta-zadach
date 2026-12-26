"""Hostile text stays text, only our own scripts run, and the page has everything it needs under its content policy."""
import json
from playwright.sync_api import sync_playwright
from common import ROOT, TMP, check, finish
import functools, http.server, shutil, threading

shutil.copytree(ROOT / "dist", TMP / "site")


class Site(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


server = http.server.ThreadingHTTPServer(("localhost", 0), functools.partial(Site, directory=str(TMP / "site")))
threading.Thread(target=server.serve_forever, daemon=True).start()
BAD = """"><img src=x onerror="window.HACK=1"><svg onload="window.HACK=1"></textarea></script><script>window.HACK=1</script>"""
WATCH = "window.TaskMapRelays=[];window.CSP=[];addEventListener('securitypolicyviolation',e=>CSP.push(e.effectiveDirective+' '+e.blockedURI));localStorage.setItem('task-map-tour','1');"
rows = [dict(id="g", t=BAD, p="", o=0, k="g", c=BAD, due=BAD, d=BAD), dict(id="a", t=BAD, p="g", o=1, s=BAD, f=BAD), dict(id="h", t=BAD, p="", o=2, k="g"), dict(id="b", t="ok", p="h", o=3),
        dict(id='x" onclick="window.HACK=1', t="bad id", p="", o=4), dict(id="__proto__", t="proto", p="", o=5)]

if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name in ("index.html", "task-map.html"):
            c = b.new_context(viewport={"width": 1280, "height": 800}); c.add_init_script(WATCH); g = c.new_page(); errors = []
            g.on("pageerror", lambda e: errors.append(str(e)))
            g.goto(f"http://localhost:{server.server_port}/{name}"); g.wait_for_timeout(1500)
            g.click("#se"); g.fill("#im", json.dumps({"app": "task-map", "tasks": rows})); g.click("#ld"); g.wait_for_timeout(2500)
            ids = g.evaluate("JSON.parse(localStorage.getItem('task-map-local')).map(n=>n.id)")
            check(f"{name}: strange ids are refused", 'x" onclick="window.HACK=1' not in ids and "a" in ids, ids)
            for row in g.query_selector_all("textarea"):  # open every row, and the card with the list of places
                if row.is_visible(): row.click(); g.wait_for_timeout(120)
            for x, y in ((700, 600), (900, 600), (1100, 600), (800, 500)):
                g.mouse.click(x, y); g.wait_for_timeout(500)
                for act in ("pick", "rename"):
                    q = g.query_selector(f"[data-a={act}]")
                    if q and q.is_visible(): q.click(); g.wait_for_timeout(200)
                g.keyboard.press("Escape")
            check(f"{name}: hostile text did not run", g.evaluate("window.HACK===undefined&&!document.querySelector('img,[onload],[onerror]')"))
            check(f"{name}: nothing of ours is blocked", g.evaluate("CSP") == [] and not errors, (g.evaluate("CSP"), errors))
            check(f"{name}: a font is there", g.evaluate("document.fonts.check('16px Unbounded')&&[...document.fonts].some(f=>f.status==='loaded')"))
            g.evaluate("()=>{const d=document.createElement('div');d.innerHTML='<img src=x onerror=\"window.HACK=1\">';document.body.append(d);const s=document.createElement('script');s.textContent='window.HACK=1';document.body.append(s);fetch('https://example.com/').catch(()=>{})}")
            g.wait_for_timeout(600); csp = g.evaluate("CSP")
            check(f"{name}: a foreign script and a foreign address are blocked", g.evaluate("window.HACK===undefined") and any("script" in v for v in csp) and any("example.com" in v for v in csp), csp)
            check(f"{name}: license texts are inside", all(t in g.evaluate("document.getElementById('licenses').textContent") for t in ("Paul Miller", "Kazuhiko Arase", "SIL OPEN FONT LICENSE", "Apache License")))
            c.close()
        b.close()
    finish()
