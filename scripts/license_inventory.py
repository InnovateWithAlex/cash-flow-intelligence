"""Read-only inventory of installed distribution metadata; no absolute paths emitted."""
from importlib.metadata import distributions
import json
rows=[]
for d in distributions():
    m=d.metadata
    notices=[str(p).split('.dist-info/',1)[-1] for p in d.files or [] if '.dist-info/' in str(p) and any(x in str(p).lower() for x in ('license','licence','notice'))]
    rows.append({'package':m.get('Name'),'version':d.version,'license':m.get('License-Expression') or (m.get('License') or '').split('\n',1)[0] or '; '.join(c for c in m.get_all('Classifier',[]) if c.startswith('License ::')),'notice_names':notices})
print(json.dumps(sorted(rows,key=lambda r:(r['package'] or '').lower()),indent=2))
