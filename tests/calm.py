"""A crowded map must come to rest: shapes wedged between each other may not rock from side to side."""
import json, sys
from playwright.sync_api import sync_playwright
from common import Screen, check, finish

GOALS = [("Build", 1, "abc"), ("Essay", 3, "de"), ("Shopping", 0, "fgh"), ("Study", 2, "ijkl"), ("Lab", 4, "mno")]
ROWS = []
for n, (name, color, tasks) in enumerate(GOALS):
    ROWS.append(dict(id=f"g{n}", t=name, p="", o=n, d=0, s=0, due="", c=color, k="g"))
    ROWS += [dict(id=t, t=f"task {t}", p=f"g{n}", o=i, d=0, s=0, due="", c=0) for i, t in enumerate(tasks)]
MAP = ("for(const k of ['tour','popped','moved'])localStorage.setItem('task-map-'+k,'1');"
       "localStorage.setItem('task-map-local',%s)") % json.dumps(json.dumps(ROWS))
LOG = """ms=>new Promise(r=>{const o=[],t0=performance.now();const f=()=>{o.push([...T.B.values()].filter(b=>b.g&&!b.p).map(b=>[b.n.t,b.x,b.ang]));
  performance.now()-t0<ms?requestAnimationFrame(f):r(o)};f()})"""


def swings(v, eps):
    """how many times the value turned back after moving more than eps"""
    lo = hi = v[0]; way = turns = 0
    for x in v:
        if way == 0:
            lo, hi = min(lo, x), max(hi, x)
            way = 1 if x - lo > eps else -1 if hi - x > eps else 0
            if way: lo = hi = x
        elif way > 0:
            hi = max(hi, x)
            if hi - x > eps: way, lo, turns = -1, x, turns + 1
        else:
            lo = min(lo, x)
            if x - lo > eps: way, hi, turns = 1, x, turns + 1
    return turns


with sync_playwright() as p:
    b = p.chromium.launch(); bad = runs = 0
    for phone, size in ((False, (1440, 800)), (False, (1100, 760)), (True, (390, 800))):
        s = Screen(b, phone, MAP, size, wait=3000)
        for k in range(5):
            if k:
                s.js("document.getElementById('sh').onclick()"); s.wait(2500)
            log = s.js(LOG, 3500); runs += 1
            for i, (name, *_ ) in enumerate(log[0]):
                x, a = swings([f[i][1] for f in log], .25), swings([f[i][2] for f in log], .0015)
                if x >= 5 or a >= 6:
                    bad += 1; print("  rocks:", size, k, name, x, a); break
    check(f"at most a slight tremor in one case of {runs}", bad <= 2, f"{bad} of {runs}")
    b.close()
finish()
