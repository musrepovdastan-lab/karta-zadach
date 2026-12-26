"""Sync between devices through two local relays, one of the three addresses being dead on purpose."""
import json, shutil, subprocess, time
from PIL import Image
from common import ROOT, TMP, check as ok, finish
from playwright.sync_api import sync_playwright
WEB=TMP/'web';shutil.copytree(ROOT/'dist',WEB);_f=WEB/'index.html';_t=_f.read_text('utf-8');assert ' wss:;' in _t
_f.write_text(_t.replace(' wss:;',' wss: ws:;',1),'utf-8')  # the relays of this test are local and have no certificate
srv=subprocess.Popen(['python3','-m','http.server','8124'],cwd=WEB,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
rl=lambda p:subprocess.Popen(['node',str(ROOT/'tests/relay.cjs'),str(p)])
R=[rl(7001),rl(7002)];time.sleep(1)
U='http://localhost:8124/';INIT="window.TaskMapRelays=['ws://localhost:7001','ws://localhost:7002','ws://localhost:7999']"
LS="JSON.parse(localStorage.getItem('task-map-local')||'[]').map(n=>[n.t,(JSON.parse(localStorage.getItem('task-map-local')).find(m=>m.id===n.p)||{}).t||'',n.d?1:0]).sort((a,b)=>a[0]<b[0]?-1:1)"
RAW="JSON.stringify(JSON.parse(localStorage.getItem('task-map-local')||'[]').sort((a,b)=>a.id<b.id?-1:1))"
def pg(b,w,h,url=U,ctx=None):
    c=ctx or b.new_context(viewport={'width':w,'height':h});c.add_init_script(INIT);g=c.new_page();g.on('pageerror',lambda e:print('ERR',e.stack[:500]));g.on('console',lambda m:print('C',m.text[:150]) if m.type=='error' and '7999' not in m.text and 'ERR_' not in m.text else 0);g.goto(url);g.wait_for_timeout(1800);return g
def add(g,*t):
    for x in t:g.fill('#q',x);g.press('#q','Enter')
def skip(g):g.click('#tx');g.click('#tx')
with sync_playwright() as p:
    b=p.chromium.launch();A=pg(b,1100,800);ok('lang en',A.inner_text('h1')=='Task map')
    skip(A);A.click('#nl');A.keyboard.type('University');A.keyboard.press('Enter');A.keyboard.press('Tab');A.keyboard.type('Essay');A.wait_for_timeout(300);add(A,'Buy milk')
    A.click('#se');A.click('#s-on');A.wait_for_timeout(2500);ok('A synced',A.inner_text('#st')=='Synced',A.inner_text('#st'))
    link=A.evaluate("(document.querySelector('#s-cp').click(),new Promise(r=>setTimeout(()=>r(1),200)))")
    # read the QR off the screenshot, as a camera would
    A.locator('#qr').screenshot(path=TMP/'qr.png');im=Image.open(TMP/'qr.png').convert('RGBA');(TMP/'qr.raw').write_bytes(im.tobytes())
    code=subprocess.run(['node','-e',"const j=require('jsqr'),[f,w,h]=process.argv.slice(1),r=(j.default||j)(new Uint8ClampedArray(require('fs').readFileSync(f)),+w,+h);console.log(r&&r.data)",str(TMP/'qr.raw'),str(im.width),str(im.height)],cwd=ROOT/'tests',capture_output=True,text=True).stdout.strip();ok('QR readable',code.startswith(U+'#sync='),code)
    P=pg(b,390,800,code);ok('hash hidden','sync' not in P.url);P.click('#lk-y');P.wait_for_timeout(2500);ok('phone got tasks',P.evaluate(LS)==A.evaluate(LS),P.evaluate(LS));ok('P synced',P.inner_text('#st')=='Synced',P.inner_text('#st'))
    add(P,'From phone');P.wait_for_timeout(2500);ok('live to laptop',A.evaluate(RAW)==P.evaluate(RAW),A.evaluate(LS))
    A.click('#sx');add(A,'From laptop');A.wait_for_timeout(2500);ok('live to phone','From laptop' in P.evaluate(RAW))
    # delete + concurrent offline edits
    P.context.set_offline(True);[r.kill() for r in R];time.sleep(.5);A.wait_for_timeout(500);print('offline status',A.inner_text('#st'))
    add(P,'Offline phone');add(A,'Offline laptop')
    A.locator('.row textarea').first.click();A.wait_for_timeout(200);A.click('.row.sel [data-a=del]') if A.locator('.row.sel [data-a=del]').count() else print('ops',A.locator('.row.sel .ops').inner_html()[:600])
    A.wait_for_timeout(900);print('A after delete',A.evaluate(LS))
    R=[rl(7001),rl(7002)];time.sleep(.5);P.context.set_offline(False);[g.evaluate("dispatchEvent(new Event('online'))") for g in(A,P)];A.wait_for_timeout(6000)
    ok('converged',A.evaluate(RAW)==P.evaluate(RAW),(A.evaluate(LS),P.evaluate(LS)));print(A.evaluate(LS))
    # phone reload keeps, laptop closed; third device sees everything when nobody is online
    want=A.evaluate(LS);A.close();P.close();T=pg(b,390,800,code);T.click('#lk-y');T.wait_for_timeout(2500);ok('third device, others closed',T.evaluate(LS)==want,T.evaluate(LS))
    n,e=json.load(open('/tmp/relay7001.json'));s=json.dumps(e);ok('relay sees no text',not any(t[0] in s for t in want));print('events published',n,'stored',len(e),'bytes',len(s))
    # link into a device that has its own tasks
    D=pg(b,900,700);skip(D);add(D,'Own task');D.wait_for_timeout(700);D.click('#se');D.fill('#s-im','garbage');D.click('#s-ld');print('garbage:',D.inner_text('#hint'));D.click('#se') if not D.is_visible('#sp') else 0;D.fill('#s-im',code);D.click('#s-ld');D.click('#lk-y');D.wait_for_timeout(3500);ok('merged both ways',D.evaluate(RAW)==T.evaluate(RAW) and 'Own task' in T.evaluate(RAW),D.evaluate(LS))
    D.click('#se');D.click('#s-mo');D.click('#s-of');add(D,'Private');T.wait_for_timeout(2500);ok('off stops','Private' not in T.evaluate(RAW));ok('off keeps tasks','Own task' in D.evaluate(RAW))
    # two tabs of one browser
    T2=pg(b,390,800,U,T.context);add(T2,'Tab two');T.wait_for_timeout(1500);ok('tabs','Tab two' in T.evaluate(RAW));add(T,'Tab one');T.wait_for_timeout(2500);ok('tabs 2',T.evaluate(RAW)==T2.evaluate(RAW));T2.close()
    # big map: several parts
    T.click('#se');big=json.dumps({'app':'task-map','tasks':[{'id':'z%d'%i,'t':__import__('secrets').token_hex(100),'o':i} for i in range(900)]});T.fill('#im',big);t0=time.time();T.click('#ld');T.wait_for_timeout(8000);print('status',T.inner_text('#st'));n,e=json.load(open('/tmp/relay7001.json'));print('parts',[len(x['content']) for x in e])
    V=pg(b,900,700,code);V.click('#lk-y');V.wait_for_timeout(6000);ok('big',V.evaluate(RAW)==T.evaluate(RAW),len(V.evaluate(LS)))
    b.close()
srv.kill();[r.kill() for r in R]
finish()
