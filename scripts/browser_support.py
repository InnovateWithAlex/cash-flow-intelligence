"""Local URL for normal operation; in-process bridge for restricted renderers.
The bridge never accesses external URLs and calls the real FastAPI ASGI app.
"""
from pathlib import Path
import os, re, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def open_app(page):
    if not os.environ.get('APP_IN_PROCESS'):
        page.goto(os.environ.get('APP_URL','http://127.0.0.1:8765'));return
    from fastapi.testclient import TestClient
    from app.main import app
    import base64
    client=TestClient(app)
    def request(source,url,method,body,file):
        if not url.startswith('/api/'): raise ValueError('Only app API paths allowed')
        if file: r=client.post(url,files={'file':(file['name'],base64.b64decode(file['bytes']))})
        else: r=client.request(method,url,content=body,headers={'Content-Type':'application/json'})
        return {'status':r.status_code,'body':r.text}
    page.expose_binding('localApi',request)
    css=(ROOT/'app/static/engine/theme.css').read_text()
    ui=(ROOT/'app/static/engine/ui.js').read_text().replace('export ','')
    main=(ROOT/'app/static/cashflow/main.js').read_text();main=re.sub(r'^import .*?;\s*','',main,count=1)
    page.set_content('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>'+css+'</style></head><body><main id="app"></main></body></html>')
    page.evaluate('''() => {window.fetch=async (url,options={})=>{let file=null,body=options.body||null;if(body instanceof FormData){const f=body.get('file');let bytes=new Uint8Array(await f.arrayBuffer());file={name:f.name,bytes:btoa(Array.from(bytes,x=>String.fromCharCode(x)).join(''))};body=null;}const r=await window.localApi(url,options.method||'GET',body,file);return new Response(r.body,{status:r.status,headers:{'Content-Type':'application/json'}});};}''')
    page.add_script_tag(content=ui+'\n'+main)
