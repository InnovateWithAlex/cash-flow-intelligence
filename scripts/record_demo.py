"""22-second silent demo from actual browser interactions; requires FFmpeg on PATH."""
from pathlib import Path
import os, subprocess, tempfile, html
from playwright.sync_api import sync_playwright, expect
from browser_support import open_app, ROOT
OUT=ROOT/'assets'; OUT.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
    tmp=Path(temp); browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,args=['--no-sandbox'] if os.environ.get('CHROMIUM_PATH') else [])
    page=browser.new_page(viewport={'width':1080,'height':1350},device_scale_factor=1)
    open_app(page);expect(page.locator('body')).to_have_attribute('data-ready','true');page.wait_for_timeout(450)
    page.evaluate("document.body.classList.add('capture')")
    page.add_style_tag(content='''#film-overlay{position:fixed;inset:0;background:radial-gradient(ellipse at 85% 14%,#1b3d42,transparent 56%),#0b121e;z-index:9999;display:flex;flex-direction:column;justify-content:center;padding:80px;color:#eaf1f4;font-family:Inter,Arial,sans-serif}#film-overlay .f-label{font-size:23px;color:#65e6c8;font-weight:700;letter-spacing:4px;margin-bottom:32px}#film-overlay h1{font-size:83px;line-height:1.06;letter-spacing:-3px;margin:0 0 40px}#film-overlay p{font-size:33px;color:#b4c7d3;line-height:1.4;margin:0}#film-overlay .f-footer{position:absolute;bottom:70px;left:80px;right:80px;border-top:1px solid #334657;padding-top:25px;font-size:21px;letter-spacing:2px;color:#99adbc}#film-overlay pre{font:24px/1.65 monospace;white-space:pre-wrap;overflow-wrap:anywhere;background:#101f2d;padding:36px;border:1px solid #334657;border-radius:16px;color:#65e6c8;margin:20px 0 30px}#film-overlay em{color:#65e6c8;font-style:normal}''')
    def overlay(content):
        page.evaluate('''content=>{let e=document.querySelector('#film-overlay');if(!e){e=document.createElement('div');e.id='film-overlay';document.body.append(e);}e.innerHTML=content;}''',content)
    def clear(): page.evaluate("document.querySelector('#film-overlay')?.remove()")
    clips=[]
    def snap(seconds):
        name=f'{len(clips):03d}.png';page.screenshot(path=tmp/name,animations='allow');clips.append((name,seconds))
    footer='<div class="f-footer">APP STUDIO / BUILD. SHOW. SHARE. · SYNTHETIC DATA</div>'
    overlay('<div class="f-label">01 / CASH FLOW INTELLIGENCE</div><h1>What if your biggest customer pays <em>12 days late?</em></h1><p>€85,000 opening cash. €130,000 in commitments. One receipt changes everything.</p>'+footer);snap(3)
    clear();snap(3.5)
    page.locator('#delay').focus()
    for delay in [3,6,9,12]:
        page.locator('#delay').evaluate('(e,v)=>{e.value=String(v);e.dispatchEvent(new Event("input",{bubbles:true}));}',delay)
        expect(page.locator('#delay-out')).to_have_text(f'{delay} days');page.wait_for_timeout(160);snap(.20);page.wait_for_timeout(260);snap(.20)
    expect(page.locator('#gap')).to_have_text('€45,000');page.locator('#delay').blur();snap(4.9)
    page.locator('#extra').click();page.wait_for_timeout(160);snap(.25);expect(page.locator('#gap')).to_have_text('€55,000');snap(2.75)
    model=(ROOT/'app/model.py').read_text().splitlines();start=next(i for i,l in enumerate(model) if 'balance=opening' in l);code='\n'.join(model[start:start+7]);overlay('<div class="f-label">02 / THE LOGIC BEHIND THE MODEL</div><h1>Real code.<br><em>Real calculations.</em></h1><pre>'+html.escape(code)+'</pre><p>Python · Decimal · FastAPI<br>Daily cash movements, not hard-coded outputs.</p>'+footer);snap(3)
    overlay('<div class="f-label">03 / BUILD. SHOW. SHARE.</div><h1>Build something<br><em>useful.</em></h1><p>Cash Flow Intelligence V01<br>Explore the source code when released.</p>'+footer);snap(3)
    browser.close()
    concat=tmp/'frames.txt';concat.write_text(''.join(f"file '{name}'\nduration {secs}\n" for name,secs in clips)+f"file '{clips[-1][0]}'\n")
    base=OUT/'Cash_Flow_Intelligence_V01_LinkedIn_Silent.mp4'
    subprocess.run(['ffmpeg','-y','-v','error','-threads','2','-f','concat','-safe','0','-i',str(concat),'-t','22','-vf','fps=30,format=yuv420p','-c:v','libx264','-threads','2','-crf','21','-preset','ultrafast','-movflags','+faststart','-an',str(base)],check=True)
    subprocess.run(['ffmpeg','-y','-v','error','-threads','2','-i',str(base),'-vf','pad=1080:1920:0:285:color=0x0b121e','-c:v','libx264','-threads','2','-crf','21','-preset','ultrafast','-movflags','+faststart','-an',str(OUT/'Cash_Flow_Intelligence_V01_Vertical_Silent.mp4')],check=True)
print('Recorded 22-second silent 4:5 and 9:16 masters from actual application interactions.')
