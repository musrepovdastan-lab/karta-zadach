"""The whole tour with real gestures, then the first own tasks; replaying it must not touch an existing map."""
from playwright.sync_api import sync_playwright
from common import Screen, check, finish, seed


def tour(b, phone, lang, size=None):
    tag = f"{lang} {'phone' if phone else 'laptop'}"
    s = Screen(b, phone, f"localStorage.setItem('task-map-lang','\"{lang}\"')", size, wait=2000)
    name = lambda i: s.js("i=>T.N.get(i).t", i)
    def step(i):
        try:
            s.g.wait_for_function(f"T.tour&&T.tour.i==={i}&&!T.tour.wait", timeout=6000)
        except Exception:
            check(f"{tag}: step {i}", False, s.tasks()); finish()
        s.wait(900)
    x, y, r = s.spot(name("t1"))
    s.tap(x, y); s.wait(200)
    check(f"{tag}: only the taught action works", not s.js("T.sel"))
    s.down(x, y); s.wait(1500); s.up(); step(1); s.wait(1200)
    a, c = name("t2"), name("t3")
    s.drag(a, lambda: s.spot(c)[:2], lambda: len(s.tasks()) > 3); step(2)
    s.g.keyboard.type("Trip"); s.g.keyboard.press("Enter"); step(3); s.wait(1200)
    x, y, r = s.spot("Trip"); s.tap(x, y); step(4)
    s.tap(s.size[0] - 14, s.size[1] - 14); step(5); s.wait(1500)
    X, Y, R = s.spot("Trip"); side = -.3 if s.spot(a)[0] < X else .3
    s.drag(a, lambda: (X + R * side, Y - R * 1.15), lambda: not s.tasks()[a][0]); step(6); s.wait(900)
    x, y, r = s.spot(a); s.tap(x, y); s.wait(500); s.press("[data-a=day]")
    s.g.wait_for_function("T.tour&&!T.tour.sand", timeout=6000); s.wait(900)
    check(f"{tag}: practice is not saved", s.saved() == 0)
    s.write("Goal"); s.wait(900); s.write("One", "Two"); s.press("#tn"); s.wait(700); s.write("Milk"); s.press("#tn"); s.wait(1200)
    check(f"{tag}: own map", s.tasks() == {"Goal": ("", "g"), "One": ("Goal", ""), "Two": ("Goal", ""), "Milk": ("", "")} and s.saved() == 4, s.tasks())
    s.g.reload(); s.wait(1200)
    check(f"{tag}: still there after reload, no tour", s.saved() == 4 and not s.js("T.tour") and len(s.tasks()) == 4)


with sync_playwright() as p:
    b = p.chromium.launch()
    tour(b, False, "en"); tour(b, True, "ru"); tour(b, True, "kk", (360, 600))

    s = Screen(b, setup=seed(("g", "Goal", "", 1), ("a", "Alpha", "g", 0)))
    was = s.js("localStorage.getItem('task-map-local')")
    s.press("#se"); s.press("#sh2"); s.wait(1500)
    check("replay starts", s.js("T.tour&&T.tour.sand"))
    x, y, _ = s.spot("Drink water"); s.down(x, y); s.wait(1500); s.up(); s.wait(1200)
    check("replay does not touch the saved map", s.js("localStorage.getItem('task-map-local')") == was)
    s.js("""()=>{const l=JSON.parse(localStorage.getItem('task-map-local'));l.push({id:'z',t:'From afar',p:'',o:9,d:0,s:0,due:'',c:0,u:Date.now()});
      dispatchEvent(new StorageEvent('storage',{key:'task-map-local',newValue:JSON.stringify(l)}))}""")
    s.press("#tx"); s.wait(1200)
    check("the map is back, with what came meanwhile", set(s.tasks()) == {"Goal", "Alpha", "From afar"}, s.tasks())

    # the browser may hand a page an empty or an old localStorage: the second copy brings the map back
    s = Screen(b, wait=1500)
    s.press("#tx"); s.write("Goal"); s.write("One"); s.press("#tn"); s.press("#tn"); s.wait(900)
    old = s.js("JSON.stringify(localStorage)")
    s.write("Later"); s.wait(900)
    s.js("localStorage.clear()"); s.g.reload(); s.wait(1200)
    check("map survives an empty localStorage", set(s.tasks()) == {"Goal", "One", "Later"} and not s.js("T.tour"), s.tasks())
    s.js("o=>{localStorage.clear();for(const [k,v] of Object.entries(JSON.parse(o)))localStorage.setItem(k,v)}", old); s.g.reload(); s.wait(1200)
    check("map survives an old localStorage", set(s.tasks()) == {"Goal", "One", "Later"}, s.tasks())
    s.js("[...document.querySelectorAll('.row')].at(-1).querySelector('textarea').focus()"); s.wait(200); s.press(".row.sel [data-a=del]"); s.wait(900)
    left = set(s.tasks()); s.js("localStorage.clear()"); s.g.reload(); s.wait(1200)
    check("a deleted task does not come back", len(left) == 2 and set(s.tasks()) == left, s.tasks())
    b.close()
finish()
