"""Collisions sound, softly and not all at once; with the sound off nothing is played."""
import base64, struct, sys, wave
from playwright.sync_api import sync_playwright
from calm import MAP
from common import Screen, check, finish

OFF = "localStorage.setItem('task-map-sound','false');" + MAP  # it is on from the start
SPY = "()=>{window.HIT=[];const k=AudioContext.prototype.createDynamicsCompressor;const o=OscillatorNode.prototype.start;OscillatorNode.prototype.start=function(t){HIT.push([performance.now(),this.frequency.value]);return o.call(this,t)}}"
RENDER = """async L=>{const x=new OfflineAudioContext(2,44100*3,44100),c=x.createDynamicsCompressor();c.threshold.value=-14;c.ratio.value=5;c.attack.value=.003;c.release.value=.16;const g=x.createGain();g.gain.value=.9;g.connect(c).connect(x.destination);
  for(const [t,k,f,v,p] of L)k==='done'?T.cheer(x,g,t,v,p||0):T.strike(x,g,t,k,f,v,p||0);const b=await x.startRendering(),d=b.getChannelData(0),e=b.getChannelData(1),o=new Int16Array(d.length*2);let m=0;for(let i=0;i<d.length;i++){m=Math.max(m,Math.abs(d[i]),Math.abs(e[i]));o[i*2]=d[i]*32767;o[i*2+1]=e[i]*32767}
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
        for name, L in (("one by one", one), ("a crowd", many), ("done", [[.1, "done", 523, 45], [1.6, "done", 784, 28]])):
            m, w = s.js(RENDER, L)
            check(f"{name}: loud enough and never clipped", .1 < m < .98, m)
            if len(sys.argv) > 1:
                with wave.open(f"{sys.argv[1]}/{name.replace(' ', '_')}.wav", "wb") as f: f.setparams((2, 2, 44100, 0, "NONE", "not compressed")); f.writeframes(base64.b64decode(w))
        b.close()
    finish()
