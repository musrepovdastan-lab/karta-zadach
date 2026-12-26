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
            t = max(("Buy tickets", "Pack a bag"), key=lambda t: s.spot(t)[0] * math.cos(a))  # the one on that side, or it meets the other on the way and they combine
            to = (max(6, min(s.size[0] - 6, X + math.cos(a) * R * 1.2)), Y + math.sin(a) * R * 1.2)
            check(f"ball leaves at angle {a}, phone={phone}", s.drag(t, lambda: to, lambda: not s.tasks()[t][0]), s.tasks())
            s.g.context.close()

    s = Screen(b, setup=FLAT)
    x, y, _ = s.spot("Beta")
    s.tap(x, y); s.wait(300); s.press("#card [data-a=split]"); s.wait(1200)
    check("task becomes a group", s.tasks()["Beta"] == ("", "g"))
    s.press("#gb [data-a=leaf]"); s.wait(800)
    check("empty group becomes a task again", s.tasks()["Beta"] == ("", "") and not s.js("T.cur"))

    # a shape falls over until it stands on two corners, with its centre between them
    CORNERS = '''()=>{const b=[...T.B.values()].find(b=>b.g),c=Math.cos(b.ang),s=Math.sin(b.ang),P=[...b.sh].map((v,i)=>{const t=i/96*Math.PI*2,q=v*b.r;return [(Math.cos(t)*c-Math.sin(t)*s)*q/b.r,(Math.cos(t)*s+Math.sin(t)*c)*q]}),
      m=Math.max(...P.map(p=>p[1])),l=P.filter(p=>p[1]>m-b.r*.02).map(p=>p[0]);return [Math.min(...l),Math.max(...l)]}'''
    s = Screen(b, setup=NEST)
    for a in (.09, .27, .45, .63, .8, .99):
        s.js("a=>{const b=[...T.B.values()].find(b=>b.g);b.ang=a;b.va=b.vx=0;b.x=440;b.y-=120}", a)
        s.js("document.getElementById('cv').dispatchEvent(new WheelEvent('wheel',{deltaY:0}))")
        s.wait(4500)
        lo, hi = s.js(CORNERS)
        check(f"dropped at {a}, stands firmly", lo < -.03 and hi > .03, (lo, hi))

    # balls feel each other: a light push does not let one into another
    s = Screen(b, setup=FLAT, wait=4500)
    x, y, r = s.spot("Alpha"); X, Y, R = s.spot("Gamma")
    d = math.hypot(X - x, Y - y); go = d - r - R + 14
    s.down(x, y)
    for i in range(1, 41):
        s.move(x + (X - x) / d * go * i / 40, y + (Y - y) / d * go * i / 40); s.wait(15)
    s.wait(400)
    x, y, r = s.spot("Alpha"); X2, Y2, R = s.spot("Gamma")
    check("a light push meets resistance", math.hypot(X2 - x, Y2 - y) > (r + R) * .85 and len(s.tasks()) == 4)
    check("and moves the other ball a little", 0 < abs(X2 - X) < 60, X2 - X)
    s.up()

    # a shape asleep on top of another falls when the support is taken away
    s = Screen(b, setup=seed(("g", "Low", "", 1), ("a", "One", "g", 0), ("h", "Top", "", 1), ("c", "Two", "h", 0)))
    s.js("()=>{const f=t=>[...T.B.values()].find(b=>b.n.t===t),l=f('Low'),t=f('Top');l.x=460;t.x=l.x+4;t.y=l.y-l.r-t.r+8;t.vx=t.vy=0}"); s.js("document.getElementById('cv').dispatchEvent(new WheelEvent('wheel',{deltaY:0}))"); s.wait(5000)
    s.js("()=>{const f=t=>[...T.B.values()].find(b=>b.n.t===t);const l=f('Low'),t=f('Top');t.x=l.x;t.y=l.y-l.r-t.r+6;t.vx=t.vy=.1}"); s.wait(150)
    s.js("()=>{const f=t=>[...T.B.values()].find(b=>b.n.t===t);window.Y=f('Top').y;f('Low').x+=420}"); s.js("document.getElementById('cv').dispatchEvent(new WheelEvent('wheel',{deltaY:0}))"); s.wait(1500)
    check("without support it falls", s.js("()=>[...T.B.values()].find(b=>b.n.t==='Top').y-Y") > 60)

    # the soft bounce: a shape dropped on another one hops up
    s = Screen(b, setup=seed(("g", "Low", "", 1), ("a", "One", "g", 0), ("h", "Top", "", 1), ("c", "Two", "h", 0)), wait=3500); hops = []
    for a in (0, .3, .6, .9):
        s.js('''a=>{const f=t=>[...T.B.values()].find(b=>b.n.t===t),l=f('Low'),t=f('Top');l.x=460;l.vx=l.va=0;t.x=462;t.ang=a;t.va=t.vx=t.vy=0;t.y=l.y-l.r-t.r-170;window.V=[];window.STOP=0;
          const q=()=>{V.push([t.y,t.vy]);if(!STOP)requestAnimationFrame(q)};q();document.getElementById('cv').dispatchEvent(new WheelEvent('wheel',{deltaY:0}))}''', a)
        s.wait(1800); s.js("STOP=1"); v = s.js("V"); k = next((i for i in range(2, len(v)) if v[i][1] < v[i - 1][1] - 150), None)
        if k: hops.append(v[k][0] - min(y for y, _ in v[k:k + 40]))
        s.wait(400)
    check("landing on a shape is soft, it hops up", hops and sum(hops) / len(hops) > 6.5, hops)
    # a ball that is held grows for real: neighbours make room, and they come back if it is released early
    from size import DEEP
    GAP = """([t,k])=>{const L=[...T.B.values()],m=L.find(b=>b.n.t===t);let q=-1e9;for(const o of L)if(o!==m&&o.p===m.p&&!o.g)q=Math.max(q,(m.r+o.r-Math.hypot(m.x-o.x,m.y-o.y))/o.r);return [m.r,m.hold||0,q,L.filter(o=>o!==m).map(o=>[o.x,o.y])]}"""
    s = Screen(b, True, seed(("g", "Essay", "", 1), ("a", "Books", "g", 0), ("b", "Extra", "g", 0), ("c", "Draft", "g", 0)), size=(390, 800), wait=4500)
    x, y, r = s.spot("Essay"); s.tap(x, y - r * .62); s.wait(2500)
    x, y, r = s.spot("Books"); r0 = s.js(GAP, ["Books", 0]); s.down(x, y); s.wait(950); q = s.js(GAP, ["Books", 0]); s.up()
    check("a held ball grows", q[1] > .4 and q[0] > r0[0] * 1.12, (r0[0], q[:2]))
    check("neighbours make room", q[2] < .12 and max(math.dist(u, v) for u, v in zip(r0[3], q[3])) > 1.5, q)
    s.wait(1200); q = s.js(GAP, ["Books", 0]); check("released early, it shrinks back", abs(q[0] - r0[0]) < 1 and not s.js("[...T.N.values()].some(n=>n.d)"), q[:2])
    s = Screen(b, False, seed(("g", "Left", "", 1), ("a", "a", "g", 0), ("h", "Right", "", 1), ("c", "c", "h", 0), ("e", "Ball", "", 0)), size=(560, 800), wait=5000)
    s.js("""()=>{const f=t=>[...T.B.values()].find(b=>b.n.t===t),l=f('Left'),r=f('Right'),e=f('Ball');e.x=(l.x+r.x)/2;e.y=Math.min(l.y-l.r,r.y-r.r)-60;e.vx=e.vy=0}"""); s.wait(4500)
    x, y, r = s.spot("Ball"); s.down(x, y); worst = 0
    for _ in range(11): s.wait(80); worst = max(worst, s.js(DEEP)[0])
    s.up(); check("a ball growing beside shapes does not sink into them", worst < .25, worst)
    b.close()
finish()
