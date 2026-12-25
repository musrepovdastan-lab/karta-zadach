"""Updating from one version to the next: the notice, the switch, and the tasks staying in place."""
import functools, http.server, json, os, shutil, subprocess, sys, threading
from playwright.sync_api import sync_playwright
from common import ROOT, TMP, check, finish

LIVE = TMP / "live"  # what the "site" serves right now


def deploy(build):
    subprocess.run([sys.executable, str(ROOT / "build.py")], check=True, stdout=subprocess.DEVNULL, env={**os.environ, "BUILD_NUMBER": str(build)})
    shutil.rmtree(LIVE, ignore_errors=True)
    shutil.copytree(ROOT / "dist", LIVE)


class Site(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a): super().__init__(*a, directory=str(LIVE))
    def log_message(self, *a): pass


server = http.server.ThreadingHTTPServer(("localhost", 0), Site)
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://localhost:{server.server_port}/"
DATA = "JSON.stringify(JSON.parse(localStorage.getItem('task-map-local')).map(n=>[n.id,n.t,n.p,n.o,n.k,n.u]))"
BUILD = "document.querySelector('meta[name=task-map-build]')?.content"
RETURN = """min=>{const real=Date.now;Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));
  Date.now=()=>real()+min*6e4;Object.defineProperty(document,'hidden',{value:false,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}"""


def opened(ctx, url=URL):
    ctx.add_init_script("window.TaskMapRelays=[]")
    g = ctx.new_page()
    g.on("pageerror", lambda e: check("no page errors", False, e.stack[:400]))
    g.goto(url); g.wait_for_timeout(1500)
    return g


def fill(g):
    g.click("#tx"); g.wait_for_timeout(300)
    for t in ("Goal", "One", "Two"):
        g.fill("#q", t); g.press("#q", "Enter"); g.wait_for_timeout(100)
    g.click("#tn"); g.click("#tn"); g.wait_for_timeout(900)


with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={"width": 1100, "height": 760}); g = None
    old = os.environ.get("OLD_PAGE")  # an index.html from an earlier release, to check a jump from it
    deploy(10)
    if old:
        shutil.copy(old, LIVE / "index.html")
    g = opened(c); fill(g)
    g.click("#se"); g.click("#s-on"); g.wait_for_timeout(400); code = g.evaluate("localStorage.getItem('task-map-sync')"); g.click("#sx")
    before = g.evaluate(DATA)
    deploy(11)
    if old:
        g.reload(); g.wait_for_timeout(1500)
    else:
        check("no notice while up to date", not g.is_visible("#nu"))
        g.fill("#q", "typing"); g.evaluate(RETURN, 5); g.wait_for_timeout(1200)
        check("never interrupts typing", g.is_visible("#nu") and g.input_value("#q") == "typing" and g.evaluate(BUILD) == "10")
        g.fill("#q", ""); g.screenshot(path=str(TMP / "notice.png")); g.click("#nu"); g.wait_for_timeout(1800)
        check("says that it was updated", "Updated" in g.inner_text("#hint"), g.inner_text("#hint"))
    check("button: new version, same tasks, same sync", g.evaluate(BUILD) == "11" and g.evaluate(DATA) == before
          and g.evaluate("localStorage.getItem('task-map-sync')") == code and not g.is_visible("#tr") and g.locator(".row").count() == 3)
    deploy(12)
    g.click("#se"); g.click("#vc"); g.wait_for_timeout(700); check("check by hand finds it", g.is_visible("#nu"))
    g.evaluate("document.activeElement.blur()"); g.evaluate(RETURN, 5); g.wait_for_timeout(2000)
    check("coming back after a break updates by itself", g.evaluate(BUILD) == "12" and g.evaluate(DATA) == before, g.evaluate(BUILD))
    g.click("#se"); g.click("#vc"); g.wait_for_timeout(600); check("then it is the latest", "latest" in g.inner_text("#hint"), g.inner_text("#hint"))
    c.set_offline(True); g.reload(); g.wait_for_timeout(1500); check("works offline after the update", g.locator(".row").count() == 3 and g.evaluate(BUILD) == "12")
    c.set_offline(False)

    # the Android shell: it downloads the page itself and tells when it is ready
    c = b.new_context(viewport={"width": 390, "height": 760})
    c.add_init_script("window.calls=[];window.TaskMapApp={ready(){calls.push('ready')},check(){calls.push('check');setTimeout(()=>taskMapFound(window.HAVE||12),50)},download(){calls.push('download')},save(){}}")
    g = opened(c); fill(g); before = g.evaluate(DATA)
    check("the shell knows that the page has started", "ready" in g.evaluate("calls"))
    g.wait_for_timeout(1500); check("no notice without a new page", not g.is_visible("#nu") and "check" in g.evaluate("calls"))
    deploy(13); g.evaluate("HAVE=13;taskMapFound(13)"); check("notice in the app", g.is_visible("#nu")); g.click("#nu"); g.wait_for_timeout(1500)
    check("app: new page, same tasks", g.evaluate(BUILD) == "13" and g.evaluate(DATA) == before)
    g.evaluate("taskMapUpdate(14,true)"); g.click("#nu"); check("asks for a new APK only when it is needed", "download" in g.evaluate("calls"))
    b.close()
finish()
