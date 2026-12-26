"""The size slider changes the shapes, not the camera: the floor and the walls stay the edges of the screen."""
from playwright.sync_api import sync_playwright
from calm import MAP
from common import Screen, check, finish, seed

# three groups and seven loose balls: the case where things used to get stuck in each other
LOOSE = seed(("g", "Build", "", 1), ("a", "a", "g", 0), ("b", "b", "g", 0), ("c", "c", "g", 0), ("h", "Essay", "", 1), ("d", "d", "h", 0), ("e", "e", "h", 0),
             ("i", "Study", "", 1), ("j", "j", "i", 0), ("k", "k", "i", 0), ("l", "l", "i", 0), ("m", "m", "i", 0),
             *((f"z{i}", t, "", 0) for i, t in enumerate(("Milk", "Call grandma", "Parcel", "Dentist", "Pay phone", "Bulb", "Passport"))))
# deepest overlap of two outer bodies as a share of the smaller radius, and how many are swallowed (centre inside another one)
DEEP = """()=>{const L=[...T.B.values()].filter(b=>!b.p),R=(b,a)=>{if(!b.g)return b.r;const f=((a-b.ang)/(Math.PI*2)*96%96+96)%96;return b.sh[Math.floor(f)%96]*b.r};let m=0,n=0;for(let i=0;i<L.length;i++)for(let j=i+1;j<L.length;j++){const a=L[i],b=L[j],dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy);if(d>a.r+b.r)continue;let D=-1e9;
  if(!a.g&&!b.g)D=a.r+b.r-d;else for(const [q,o] of [[a,b],[b,a]])for(let k=0;k<96;k++){const t=k/96*Math.PI*2,r=R(q,t),x=q.x+Math.cos(t)*r-o.x,y=q.y+Math.sin(t)*r-o.y,e=R(o,Math.atan2(y,x))-Math.hypot(x,y);if(e>D)D=e}
  m=Math.max(m,D/Math.min(a.r,b.r));if(d<Math.max(a.g?R(a,Math.atan2(dy,dx)):a.r,b.g?R(b,Math.atan2(-dy,-dx)):b.r))n++}return [m,n]}"""
KNOB = "()=>+document.getElementById('zr').value"

BOX = """()=>{const r=document.getElementById('cv').getBoundingClientRect(),W=r.width,S=T.scr('');let o=[1e9,-1e9,-1e9,1e9],m=0;for(const b of T.B.values())if(!b.p){
  for(let i=0;i<96;i+=2){const t=i/96*Math.PI*2+(b.g?b.ang:0),q=b.r*(b.g?b.sh[i]:1),x=S.x+(b.x+Math.cos(t)*q)*S.s,y=S.y+(b.y+Math.sin(t)*q)*S.s;o=[Math.min(o[0],x),Math.max(o[1],x-W),Math.max(o[2],y-(document.getElementById('qf').getBoundingClientRect().top-r.top)),Math.min(o[3],y)]}
  m=Math.max(m,b.r*S.s)}return {fit:T.fit,left:o[0],right:o[1],floor:o[2],top:o[3],big:m}}"""
SET = "v=>{const z=document.getElementById('zr');z.value=v;z.dispatchEvent(new Event('input'))}"

if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch()
        for phone, size in ((False, (1440, 800)), (False, (1100, 760)), (True, (390, 800))):
            s = Screen(b, phone, MAP, size, wait=4500); was = {}
            for v in (50, 100, 60, -40, -100, 50):
                s.js(SET, v); s.wait(4500); q = s.js(BOX); was[v] = q["big"]
                check(f"{size[0]}, slider {v}: everything inside the walls", q["left"] > -4 and q["right"] < 4 and q["floor"] < 4 and q["top"] > 0, q)
            check(f"{size[0]}: size really changes", was[100] >= was[50] * .85 > was[-40] > was[-100], was)
            s.g.screenshot(path=f"/tmp/size{size[0]}.png")
        # few shapes leave room to grow
        s = Screen(b, setup=seed(("g", "Shopping", "", 1), ("a", "Glue", "g", 0), ("b", "Clothes", "g", 0), ("h", "Essay", "", 1), ("c", "Books", "h", 0), ("d", "Draft", "h", 0)), size=(1440, 800), wait=4500)
        s.js(SET, -20); s.wait(3000); a = s.js(BOX)["big"]
        s.js(SET, 100); s.wait(4500); q = s.js(BOX); s.g.screenshot(path="/tmp/sizefew.png")
        check("with free room shapes grow and stay inside", q["big"] > a * 1.15 and q["left"] > -4 and q["right"] < 4 and q["top"] > 0, (a, q))
        check("the knob stands at the very end at the largest size", s.js(KNOB) == 100 and abs(q["fit"][0] - q["fit"][1]) < .01, (s.js(KNOB), q["fit"]))
        for phone, size in ((False, (1440, 800)), (True, (390, 800))):
            s = Screen(b, phone, LOOSE, size, wait=4500)
            s.js(SET, -100); s.wait(2500)
            for i in range(1, 13): s.js(SET, -100 + 200 * i / 12); s.wait(30)
            worst = [0, 0]
            for _ in range(50):
                worst = [max(x, y) for x, y in zip(worst, s.js(DEEP))]; s.wait(120)
            s.wait(4000); end = s.js(DEEP); q = s.js(BOX)
            check(f"{size[0]}, a quick slide to the largest: nobody is swallowed", worst[1] == 0 and worst[0] < .75, worst)
            check(f"{size[0]}, and nothing stays stuck", end[1] == 0 and end[0] < .35, end)
            check(f"{size[0]}, the knob stands at the end", s.js(KNOB) == 100, (s.js(KNOB), q["fit"]))
        b.close()
    finish()
