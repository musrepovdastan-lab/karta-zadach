"""Tapping, combining balls and pulling them out, on a laptop and on a phone."""
import math
from playwright.sync_api import sync_playwright
from common import Screen, check, finish, seed

FLAT = seed(("a", "Alpha", "", 0), ("b", "Beta", "", 0), ("c", "Gamma", "", 0), ("d", "Delta", "", 0))
NEST = seed(("g", "Trip", "", 1), ("a", "Buy tickets", "g", 0), ("b", "Pack a bag", "g", 0))

with sync_playwright() as p:
    b = p.chromium.launch()

    s = Screen(b, phone=True, setup=FLAT, size=(390, 800), wait=4500)
    for t in ("Alpha", "Beta", "Gamma", "Delta"):
        for part in (0, .5, -.5):  # the card must not catch the same tap that opened it
            x, y, r = s.spot(t)
            s.tap(x, y + r * part)
            s.wait(450)
            check(f"tap at {part} selects {t}", s.js("T.sel") and not s.js("T.cur") and s.tasks()[t] == ("", ""), s.tasks())
            s.js("document.querySelector('[data-a=close]')?.click()")
            s.wait(300)

    for phone in (False, True):
        s = Screen(b, phone, FLAT, wait=4500)
        ok = s.drag("Alpha", lambda: s.spot("Gamma")[:2], lambda: len(s.tasks()) > 4)
        check(f"ball on ball makes a group, phone={phone}", ok and s.tasks()["Alpha"][0] == s.tasks()["Gamma"][0] != "", s.tasks())
        s.wait(400)
        check("and asks for its name", s.js("document.activeElement.id") == "nm")

    for phone in (False, True):
        for a in (-2.2, -1.57, -.9, 3.1):
            s = Screen(b, phone, NEST)
            X, Y, R = s.spot("Trip")
            to = (max(6, min(s.size[0] - 6, X + math.cos(a) * R * 1.2)), Y + math.sin(a) * R * 1.2)
            check(f"ball leaves at angle {a}, phone={phone}", s.drag("Buy tickets", lambda: to, lambda: not s.tasks()["Buy tickets"][0]), s.tasks())
            s.g.context.close()

    s = Screen(b, setup=FLAT)
    x, y, _ = s.spot("Beta")
    s.tap(x, y); s.wait(300); s.press("#card [data-a=split]"); s.wait(1200)
    check("task becomes a group", s.tasks()["Beta"] == ("", "g"))
    s.press("#gb [data-a=leaf]"); s.wait(800)
    check("empty group becomes a task again", s.tasks()["Beta"] == ("", "") and not s.js("T.cur"))
    b.close()
finish()
