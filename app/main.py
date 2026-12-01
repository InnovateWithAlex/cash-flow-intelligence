from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from .model import Scenario, calculate, read_dataset, DATA
from zipfile import ZipFile
from io import BytesIO

ROOT=Path(__file__).resolve().parent
app=FastAPI(title='Socials App Engine | Cash Flow Intelligence',version='1.0.0')
@app.post('/api/forecast')
def api_forecast(s:Scenario):
    try: return calculate(s)
    except ValueError as e: raise HTTPException(422,str(e)) from e
@app.post('/api/import')
async def import_data(file:UploadFile=File(...)):
    content=await file.read(2_000_001)
    if len(content)>2_000_000: raise HTTPException(413,'Maximum file size is 2 MB')
    suffix=Path(file.filename or '').suffix.lower()
    try:
        if suffix=='.xlsx':
            with ZipFile(BytesIO(content)) as z:
                if sum(i.file_size for i in z.infolist())>15_000_000: raise ValueError('Workbook expands beyond size limit')
        return {'transactions':[r.model_dump(mode='json') for r in read_dataset(content,suffix)]}
    except Exception as e:
        raise HTTPException(422,f'Import rejected: {str(e)[:180]}') from e
@app.get('/api/sample/{kind}')
def sample(kind:str):
    if kind not in ('csv','xlsx'): raise HTTPException(404)
    p=DATA.with_suffix('.'+kind)
    return FileResponse(p,filename=p.name)
app.mount('/',StaticFiles(directory=ROOT/'static',html=True),name='ui')
