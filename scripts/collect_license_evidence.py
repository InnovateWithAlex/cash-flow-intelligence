"""Read-only installed dependency notice evidence; writes a new ZIP, not packages."""
import argparse, hashlib, json, re, zipfile, platform
from pathlib import Path
from importlib.metadata import distributions
p=argparse.ArgumentParser();p.add_argument('--output',required=True); args=p.parse_args()
rows=[]; seen=set()
with zipfile.ZipFile(args.output,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for d in sorted(distributions(),key=lambda d:(d.metadata.get('Name') or '').lower()):
        m=d.metadata; name=m.get('Name') or 'unknown'; safe=re.sub(r'[^A-Za-z0-9_.-]','_',name); notices=[]
        for f in d.files or []:
            rel=str(f).replace('\\','/'); parts=rel.split('/')
            if '..' in parts or not any(x.endswith('.dist-info') for x in parts): continue
            if not re.search(r'(licen[cs]e|notice|copying|copyright|authors)',parts[-1],re.I): continue
            path=Path(d.locate_file(f))
            if not path.is_file() or path.stat().st_size>10_000_000: continue
            b=path.read_bytes(); arc='notices/'+safe+'/'+parts[-1]
            if arc in seen: arc='notices/'+safe+'/'+hashlib.sha256(rel.encode()).hexdigest()[:12]+'-'+parts[-1]
            seen.add(arc); z.writestr(arc,b); notices.append({'file':arc,'sha256':hashlib.sha256(b).hexdigest()})
        rows.append({'name':name,'version':d.version,'license_expression':m.get('License-Expression'),'license_metadata':(m.get('License') or '').split('\n',1)[0], 'classifiers':[c for c in m.get_all('Classifier',[]) if c.startswith('License ::')], 'notices':notices})
    z.writestr('inventory.json',json.dumps({'python':platform.python_version(),'os':platform.system(),'distributions':rows},indent=2))
print('Wrote dependency evidence ZIP. No packages installed or changed.')
