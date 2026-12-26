"""Shared helpers. Every test drives the built page (dist/) with real mouse and touch input."""
import functools, http.server, json, pathlib, re, subprocess, sys, tempfile, threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
TMP = pathlib.Path(tempfile.mkdtemp())
subprocess.run([sys.executable, str(ROOT / "build.py")], check=True, stdout=subprocess.DEVNULL)

# The page keeps its state private, so tests load a copy with a peephole
_page = (ROOT / "dist/task-map.html").read_text("utf-8")
_page, _n = re.subn(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n', "", _page)  # the peephole changes the script, so its hash no longer fits
assert _n == 1
_hook = "window.T={B,scr,strike,cheer,mixer,get vol(){return vol},get gains(){return gains},get cur(){return cur},get N(){return N},get sel(){return sel},get hand(){return hand},get tour(){return tour},get idle(){return idle},get fit(){return [cams.r.z,zMax,FK]}};let GRAV"
assert _page.count("let GRAV") == 1
(TMP / "page.html").write_text(_page.replace("let GRAV", _hook), "utf-8")

# Served over http, as the site and the app are: Chromium sometimes gives a reloaded file:// page a different localStorage
class _Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
_server = http.server.ThreadingHTTPServer(("localhost", 0), functools.partial(_Handler, directory=str(TMP)))
threading.Thread(target=_server.serve_forever, daemon=True).start()
PAGE = f"http://localhost:{_server.server_port}/page.html"

SPOT = """t=>{const b=[...T.B.values()].find(b=>b.n.t===t),S=T.scr(b.p),r=document.getElementById('cv').getBoundingClientRect();
return [r.x+S.x+b.x*S.s,r.y+S.y+b.y*S.s,b.r*S.s]}"""
failed = []


def check(name, good, info=""):
    print("PASS" if good else "FAIL", name, "" if good else info)
    if not good:
        failed.append(name)


def finish():
    sys.exit(f"{len(failed)} failed" if failed else 0)


def seed(*tasks):
    """tasks: (id, text, parent id, is a group)"""
    rows = [dict(id=i, t=t, p=p, o=k, d=0, s=0, due="", c=0, **({"k": "g"} if g else {})) for k, (i, t, p, g) in enumerate(tasks)]
    return ("if(!localStorage.getItem('task-map-local'))localStorage.setItem('task-map-local',%s);"
            "localStorage.setItem('task-map-tour','1');") % json.dumps(json.dumps(rows))


class Screen:
    """One open page with the same gestures for a laptop (mouse) and a phone (touch)."""

    def __init__(self, browser, phone=False, setup="", size=None, wait=2500, url=None):
        w, h = self.size = size or ((390, 760) if phone else (1280, 800))
        ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=phone, is_mobile=phone)
        if setup:
            ctx.add_init_script(setup)
        self.phone, self.g = phone, ctx.new_page()
        self.g.on("pageerror", lambda e: check("no page errors", False, e.stack[:400]))
        self.g.goto(url or PAGE)
        self.cdp = ctx.new_cdp_session(self.g) if phone else None
        self.wait(wait)

    def wait(self, ms): self.g.wait_for_timeout(ms)
    def js(self, code, arg=None): return self.g.evaluate(code, arg)
    def spot(self, text): return self.js(SPOT, text)
    def tasks(self): return {t: (p, k) for t, p, k in self.js("[...T.N.values()].map(n=>[n.t,n.p&&T.N.get(n.p).t,n.k||''])")}
    def saved(self): return self.js("(JSON.parse(localStorage.getItem('task-map-local'))||[]).length")

    def _touch(self, kind, *p): self.cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y} for x, y in p]})
    def down(self, x, y): self._touch("touchStart", (x, y)) if self.phone else (self.g.mouse.move(x, y), self.g.mouse.down())
    def move(self, x, y): self._touch("touchMove", (x, y)) if self.phone else self.g.mouse.move(x, y)
    def up(self): self._touch("touchEnd") if self.phone else self.g.mouse.up()
    def tap(self, x, y): self.g.touchscreen.tap(x, y) if self.phone else self.g.mouse.click(x, y)
    def press(self, css): self.g.tap(css) if self.phone else self.g.click(css)

    def write(self, *texts):
        for t in texts:
            self.g.fill("#q", t)
            self.g.press("#q", "Enter")

    def drag(self, text, target, done, steps=30, hold=5):
        """Drag a ball to target() and hold there until done() or the time is up."""
        x, y, _ = self.spot(text)
        self.down(x, y)
        for i in range(1, steps + 1):
            X, Y = target()
            self.move(x + (X - x) * i / steps, y + (Y - y) * i / steps)
            self.wait(15)
        t = 0
        while t < hold and not done():
            self.wait(100)
            t += .1
        self.up()
        return t < hold
