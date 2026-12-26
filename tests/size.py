"""The size slider changes the shapes, not the camera: the floor and the walls stay the edges of the screen."""
from playwright.sync_api import sync_playwright
from calm import MAP
from common import Screen, check, finish, seed

BOX = """()=>{const r=document.getElementById('cv').getBoundingClientRect(),W=r.width,S=T.scr('');let o=[1e9,-1e9,-1e9,1e9],m=0;for(const b of T.B.values())if(!b.p){
  for(let i=0;i<96;i+=2){const t=i/96*Math.PI*2+(b.g?b.ang:0),q=b.r*(b.g?b.sh[i]:1),x=S.x+(b.x+Math.cos(t)*q)*S.s,y=S.y+(b.y+Math.sin(t)*q)*S.s;o=[Math.min(o[0],x),Math.max(o[1],x-W),Math.max(o[2],y-(document.getElementById('qf').getBoundingClientRect().top-r.top)),Math.min(o[3],y)]}
  m=Math.max(m,b.r*S.s)}return {fit:T.fit,left:o[0],right:o[1],floor:o[2],top:o[3],big:m}}"""
SET = "v=>{const z=document.getElementById('zr');z.value=v;z.dispatchEvent(new Event('input'))}"

if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch()
        for phone, size in ((False, (1440, 800)), (False, (1100, 760)), (True, (390, 800))):
            s = Screen(b, phone, MAP, size, wait=4500); was = {}
            for v in (0, 100, 40, -60, -100, 0):
                s.js(SET, v); s.wait(4500); q = s.js(BOX); was[v] = q["big"]
                check(f"{size[0]}, slider {v}: everything inside the walls", q["left"] > -4 and q["right"] < 4 and q["floor"] < 4 and q["top"] > 0, q)
            check(f"{size[0]}: size really changes", was[100] >= was[0] * .85 > was[-60] > was[-100], was)
            s.g.screenshot(path=f"/tmp/size{size[0]}.png")
        # few shapes leave room to grow
        s = Screen(b, setup=seed(("g", "Shopping", "", 1), ("a", "Glue", "g", 0), ("b", "Clothes", "g", 0), ("h", "Essay", "", 1), ("c", "Books", "h", 0), ("d", "Draft", "h", 0)), size=(1440, 800), wait=4500)
        s.js(SET, 0); s.wait(3000); a = s.js(BOX)["big"]
        s.js(SET, 100); s.wait(4500); q = s.js(BOX); s.g.screenshot(path="/tmp/sizefew.png")
        check("with free room shapes grow and stay inside", q["big"] > a * 1.15 and q["left"] > -4 and q["right"] < 4 and q["top"] > 0, (a, q))
        b.close()
    finish()
