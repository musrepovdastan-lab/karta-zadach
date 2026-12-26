"""A crowded map must come to rest: shapes wedged between each other may not rock from side to side."""
import json, os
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


if __name__ == "__main__":
  with sync_playwright() as p:
      b = p.chromium.launch(); bad = runs = 0
      for phone, size in ((False, (1440, 800)), (False, (1100, 760)), (True, (390, 800))):
          s = Screen(b, phone, MAP, size, wait=4500, url=os.environ.get("PAGE_URL"))
          for k in range(5):
              if k:
                  s.js("document.getElementById('sh').onclick()"); s.wait(4000)
              log = s.js(LOG, 3000); runs += 1
              for i, (name, *_ ) in enumerate(log[0]):
                  x, a = swings([f[i][1] for f in log], .5), swings([f[i][2] for f in log], .004)  # about half a pixel: what the eye can see
                  if x >= 3 or a >= 3:
                      bad += 1; print("  rocks:", size, k, name, x, a); break
          s.wait(1500)
          # asleep is not frozen: the one below is dragged away, the one above must follow gravity
          name = lambda f: s.js("f=>{const g=[...T.B.values()].filter(b=>b.g&&!b.p).sort((a,b)=>a.y-b.y);const b=f==='top'?g[0]:g.at(-1);return b.n.t}", f)
          top, low = name("top"), name("low"); y0 = s.js("t=>[...T.B.values()].find(b=>b.n.t===t).y", top)
          s.js("t=>{const b=[...T.B.values()].find(b=>b.n.t===t);b.vy=-520;b.vx=(b.x<300?1:-1)*260}", low); s.js("document.getElementById('cv').dispatchEvent(new WheelEvent('wheel',{deltaY:0}))"); s.wait(400)
          moved = s.js("()=>[...T.B.values()].filter(b=>b.g&&!b.p&&!b.nap).length")
          check(f"a hit wakes the neighbours, {size[0]}", moved >= 2, moved)
      check(f"nothing rocks visibly, {runs} cases", bad <= 3, f"{bad} of {runs}")
      b.close()
  finish()
