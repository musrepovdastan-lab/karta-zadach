"""Collisions sound, softly and not all at once; with the sound off nothing is played."""
import base64, struct, sys, wave
from playwright.sync_api import sync_playwright
from calm import MAP
from common import Screen, check, finish

OFF = "localStorage.setItem('task-map-sound','false');" + MAP  # it is on from the start
SPY = "()=>{window.HIT=[];const k=AudioContext.prototype.createDynamicsCompressor;const o=OscillatorNode.prototype.start;OscillatorNode.prototype.start=function(t){HIT.push([performance.now(),this.frequency.value]);return o.call(this,t)}}"
RENDER = """async ([L,V])=>{const x=new OfflineAudioContext(2,44100*3,44100),was={...T.vol};Object.assign(T.vol,V);const g=T.mixer(x);Object.assign(T.vol,was);
  for(const [t,k,f,v,p] of L)k==='done'?T.cheer(x,g.pop,t,v,p||0):T.strike(x,g[k==='thump'?'shape':'ball'],t,k,f,v,p||0);const b=await x.startRendering(),d=b.getChannelData(0),e=b.getChannelData(1),o=new Int16Array(d.length*2);let m=0;for(let i=0;i<d.length;i++){m=Math.max(m,Math.abs(d[i]),Math.abs(e[i]));o[i*2]=d[i]*32767;o[i*2+1]=e[i]*32767}
  let s='';const u=new Uint8Array(o.buffer);for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode(...u.subarray(i,i+8192));return [m,btoa(s)]}"""

if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--autoplay-policy=user-gesture-required"])
        s = Screen(b, setup=MAP, wait=3500); s.js(SPY)
        s.tap(700, 90); s.wait(600); s.js("()=>{HIT.length=0}")
        s.press("#sh"); s.wait(5000); hits = s.js("HIT.map(h=>h[0])")
        busy = max((sum(1 for q in hits if t <= q < t + 120) for t in hits), default=0)
        check("a shake sounds", len(hits) > 10, len(hits)); check("but not everything at once", busy <= 24, busy)
        s.js("()=>{HIT.length=0}"); s.wait(4000); check("silence at rest", len(s.js("HIT")) == 0, len(s.js("HIT")))
        s = Screen(b, setup=OFF, wait=3500); s.js(SPY); s.tap(700, 90); s.press("#sh"); s.wait(2000)
        check("sound off: nothing is played", len(s.js("HIT")) == 0)
        one = [[.1, "tap", 523, 1], [.6, "drop", 262, 1], [1.1, "thump", 110, 1], [1.6, "tap", 880, .2], [2.1, "thump", 200, .2]]
        many = [[i * .025, k, f, 1] for i, (k, f) in enumerate([("tap", 523), ("tap", 659), ("drop", 262), ("thump", 110), ("tap", 784), ("thump", 150)] * 6)]
        done = [[.1, "done", 523, 45], [1.6, "done", 784, 28]]; full = dict(pop=200, ball=200, shape=200, rest=200)
        for name, L, V in (("one by one", one, {}), ("a crowd", many, {}), ("done", done, {}), ("everything at 200", many + done, full), ("done at 100", done, dict(pop=100)), ("done at 200", done, dict(pop=200))):
            m, w = s.js(RENDER, [L, V])
            check(f"{name}: loud enough and never clipped", (.04 if name == "done" else .1) < m < (.2 if name == "done" else .98), m)
            if len(sys.argv) > 1:
                with wave.open(f"{sys.argv[1]}/{name.replace(' ', '_')}.wav", "wb") as f: f.setparams((2, 2, 44100, 0, "NONE", "not compressed")); f.writeframes(base64.b64decode(w))
        check("at 0 there is silence", s.js(RENDER, [many + done, dict(pop=0, ball=0, shape=0)])[0] == 0)
        for phone, size in ((False, (1440, 800)), (True, (390, 760))):
            s = Screen(b, phone, OFF, size, wait=3000); s.press("#se"); s.wait(400)
            shown = "()=>{const v=document.getElementById('vol'),r=v.getBoundingClientRect();return getComputedStyle(v).visibility==='visible'?r.height:0}"
            check(f"{size[0]}: sound off, no sliders", s.js(shown) == 0)
            s.js("document.getElementById('snd').scrollIntoView({block:'center'})"); s.press("#snd"); s.wait(500)
            check(f"{size[0]}: the switch opens four sliders at their defaults", s.js(shown) > 180 and s.js("[...document.querySelectorAll('#vol input')].map(q=>[+q.value,q.min,q.max])") == [[50, "0", "200"]] + [[100, "0", "200"]] * 3 and not s.g.is_visible("#vr"))
            q = s.g.query_selector("[data-v=ball]"); q.scroll_into_view_if_needed(); r = q.bounding_box()
            s.g.mouse.click(r["x"] + r["width"] - 3, r["y"] + r["height"] / 2); s.wait(300)
            check(f"{size[0]}: a slider goes to 200 and is heard and kept", s.js("[T.vol.ball,T.gains.ball.gain.value,JSON.parse(localStorage.getItem('task-map-vol')).ball,document.querySelector('[data-v=ball]').previousElementSibling.textContent]") == [200, 4, 200, "200"], s.js("T.vol"))
            check(f"{size[0]}: the others did not move", s.js("[T.vol.pop,T.vol.shape,T.vol.rest]") == [50, 100, 100]); s.g.screenshot(path=f"/tmp/vol_{size[0]}.png")
            s.press("#vr"); s.wait(200); check(f"{size[0]}: reset", s.js("[T.vol.pop,T.vol.ball]") == [50, 100] and not s.g.is_visible("#vr"))
            s.js("()=>localStorage.setItem('task-map-vol','{\"pop\":20,\"ball\":\"x\",\"shape\":900}')"); s.g.reload(); s.wait(2500)
            check(f"{size[0]}: kept after a reload, nonsense ignored", s.js("[T.vol.pop,T.vol.ball,T.vol.shape]") == [20, 100, 100], s.js("T.vol"))
        b.close()
    finish()
