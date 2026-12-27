"""3D figure trial. Serves the app over http with the security headers from netlify.toml, then checks the five moves draw in
3D, mirror for each side, keep time with the voice calls, stop when paused, and fall back to the stick figure."""
import os, re, sys, threading, http.server, functools, base64
from _common import sync_playwright, ROOT, OUT
import shutil
HDR=re.search(r'Content-Security-Policy = "([^"]+)"',open(os.path.join(ROOT,'netlify.toml')).read()).group(1)
BLOCK=set()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
    def end_headers(s): s.send_header('Content-Security-Policy',HDR); s.send_header('X-Content-Type-Options','nosniff'); super().end_headers()
    def do_GET(s): return s.send_error(404) if any(b in s.path for b in BLOCK) else super().do_GET()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=ROOT)); threading.Thread(target=srv.serve_forever,daemon=True).start()
URL='http://127.0.0.1:%d/index.html'%srv.server_port; IDS=['swing2','gobsquat','pushup','tgu','x_csp']; fails=[]
def ok(name,cond,info=''):
    print(('ok   ' if cond else 'FAIL ')+name,info); fails.extend([] if cond else [name])
with sync_playwright() as p:
    chrome=shutil.which('google-chrome') or shutil.which('chromium')
    kw=dict(executable_path=chrome) if os.environ.get('USE_SYSTEM_CHROME') and chrome else {}
    b=p.chromium.launch(args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'],**kw); errs=[]
    def fresh():
        pg=b.new_page(viewport={'width':390,'height':844}); pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'favicon' not in m.text and '404' not in m.text else None)
        pg.goto(URL); pg.evaluate('KB.load3d()'); return pg
    pg=fresh()
    ok('figure loads under the live security headers',pg.evaluate('!!KB.fig3d'))
    ok('it holds exactly the five trial moves',sorted(pg.evaluate('KB.fig3d?KB.fig3d.ids:[]'))==sorted(IDS))
    d=pg.evaluate('ids=>ids.map(i=>[KB.fig3d.durOf(i),KB.ALL[i].kf.reduce((a,f)=>a+f[1],0)])',IDS)
    ok('each move lasts as long as its stick figure',all(abs(x-y)<1e-3 for x,y in d),d)
    # smoothness: hardest jolt (m/s2) on any joint or the bell, at 60 drawings a second and across the loop's join
    j=pg.evaluate('''ids=>ids.map(id=>{const F=KB.fig3d,N=['bell','wrist.L','wrist.R','head','root','lowerleg01.L','lowerleg01.R','foot.L','foot.R'];F.show(id,false);const D=F.durOf(id),n=Math.round(D*60),P=[];for(let i=0;i<n;i++)P.push(F.points(i/n*D,N));
      let m=0;for(let i=0;i<n;i++)for(let k=0;k<N.length;k++)m=Math.max(m,3600*Math.hypot(...[0,1,2].map(c=>P[(i+1)%n][k][c]-2*P[i][k][c]+P[(i+n-1)%n][k][c])));return Math.round(m)})''',IDS)
    ok('no move jolts',all(v<=lim for v,lim in zip(j,[60,15,15,60,200])),dict(zip(IDS,j)))
    pg.click('nav >> text=Moves'); pg.click('#m-filter >> text=3D trial')
    ok('the 3D filter lists five moves',pg.locator('#m-list .mrow').count()==5); pg.screenshot(path=os.path.join(OUT,'3d_moves.png'))
    for i,id_ in enumerate(IDS):
        name=pg.evaluate('i=>KB.ALL[i].name',id_); pg.click('#m-list .mrow b >> text=/^'+re.escape(name)+'/'); pg.wait_for_timeout(500)
        c=pg.locator('#sheet canvas'); a_=c.screenshot(); pg.wait_for_timeout(420); b_=c.screenshot(path=os.path.join(OUT,'3d_%s.png'%id_))
        n=pg.evaluate('''async s=>{const i=new Image();i.src='data:image/png;base64,'+s;await i.decode();const c=document.createElement('canvas');c.width=i.width;c.height=i.height;const x=c.getContext('2d');x.drawImage(i,0,0);const d=x.getImageData(0,0,c.width,c.height).data;let n=0;for(let k=0;k<d.length;k+=4)if(d[k]+d[k+1]+d[k+2]>300)n++;return n/(d.length/4)}''',base64.b64encode(b_).decode())
        ok('draws and moves: '+id_,n>.02 and a_!=b_,'%.1f%% of the picture'%(100*n)); pg.click('#sheet-close')
    ok('closing the sheet removes the canvas',pg.locator('canvas').count()==0)
    ok('trial workout is exactly 20 minutes',pg.evaluate('KB.sequence(KB.trialWorkout()).reduce((a,s)=>a+s.dur,0)')==1200)
    pg.click('#b-trial'); go=lambda id_,side='':pg.evaluate('''([id,s])=>{const i=KB.PL.seq.findIndex(x=>x.k==='work'&&x.id===id&&(!s||x.side===s));while(KB.PL.i<i)document.getElementById('b-next').click();}''',[id_,side])
    ok('warm-up keeps the stick figure',pg.locator('#player canvas').count()==0 and pg.locator('#p-fig').is_visible())
    go('swing2'); pg.wait_for_timeout(500); ok('player shows 3D in place of the stick figure',pg.locator('#player canvas').count()==1 and not pg.locator('#p-fig').is_visible()); pg.screenshot(path=os.path.join(OUT,'3d_player.png'))
    go('tgu','L'); pg.wait_for_timeout(300); L=pg.evaluate('KB.fig3d.canvas.style.transform'); pg.screenshot(path=os.path.join(OUT,'3d_left.png'))
    go('tgu','R'); pg.wait_for_timeout(300); R=pg.evaluate('KB.fig3d.canvas.style.transform'); pg.screenshot(path=os.path.join(OUT,'3d_right.png')); ok('left and right mirror each other',L=='' and R=='scaleX(-1)')
    go('x_csp','L'); pg.wait_for_timeout(1300); pg.click('#b-pause'); pg.wait_for_timeout(150); c=pg.locator('#player canvas'); a_=c.screenshot(); f0=pg.evaluate('KB.fig3d.stats.frames'); pg.wait_for_timeout(500)
    ok('pausing freezes the figure and stops drawing',a_==c.screenshot() and f0==pg.evaluate('KB.fig3d.stats.frames')); ok('the current step is highlighted',pg.locator('#p-cues .steps span.on').count()==1); pg.click('#b-pause')
    pg.evaluate("KB.fig3d.canvas.dispatchEvent(new Event('webglcontextlost',{cancelable:true}))"); pg.wait_for_timeout(200)
    ok('losing the graphics brings the stick figure back',pg.locator('#player canvas').count()==0 and pg.locator('#p-fig').is_visible())
    pg.close(); pg=fresh(); pg.evaluate("document.querySelector('#c-3d').lastChild.click()"); pg.click('nav >> text=Moves')
    ok('the Off setting hides the trial',pg.locator('#m-filter >> text=3D trial').count()==0); pg.click('#m-list .mrow b >> nth=0'); pg.wait_for_timeout(200); ok('and shows the stick figure',pg.locator('#sheet canvas').count()==0 and pg.locator('#sheet svg.bigfig').is_visible()); pg.close()
    for f in('figure.kb3','three.min.js'):
        BLOCK.add(f); pg=fresh(); pg.click('nav >> text=Moves'); pg.click('#m-list .mrow b >> nth=0'); pg.wait_for_timeout(200)
        ok('missing '+f+': stick figure, no crash',pg.locator('#sheet svg.bigfig').is_visible() and pg.locator('canvas').count()==0); BLOCK.clear(); pg.close()
    ok('no page or security-policy errors',not errs,errs[:3]); b.close()
sys.exit(1 if fails else 0)
