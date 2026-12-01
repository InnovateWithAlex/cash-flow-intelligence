import csv
from decimal import Decimal as D
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.model import Scenario, calculate, default_rows, read_dataset, DATA
from app.main import app
client=TestClient(app)

@pytest.mark.parametrize('delay,expense,minimum,gap,closing,days',[(0,0,15000,0,60000,0),(12,0,-45000,45000,60000,10),(12,10000,-55000,55000,50000,10),(0,20000,-5000,5000,40000,5)])
def test_reference(delay,expense,minimum,gap,closing,days):
    r=calculate(Scenario(delay=delay,expense=expense))['active']
    assert (r['minimum'],r['funding_gap'],r['closing'])==(minimum,gap,closing)
    assert r['negative_days']==days

# Independent integer-cent oracle using raw CSV, cumulative sum and direct date filter.
@pytest.mark.parametrize('delay',range(22))
@pytest.mark.parametrize('expense_cents',[0,1,1000000,20000000])
def test_independent_oracle(delay,expense_cents):
    with DATA.open() as f: raw=list(csv.DictReader(f))
    expected=[8500000+sum((1 if t['type']=='receipt' else -1)*int(D(t['amount'])*100) for t in raw if int(t['day'])+(delay if t['delayable']=='true' else 0)<=d)-(expense_cents if d>=12 else 0) for d in range(31)]
    actual=calculate(Scenario(delay=delay,expense=D(expense_cents)/100))['active']
    assert [int(p['balance']*100) for p in actual['points']]==expected
    assert actual['funding_gap']==D(max(0,-min(expected)))/100
    assert actual['negative_days']==sum(v<0 for v in expected)

@pytest.mark.parametrize('payload',[{'delay':-1},{'delay':22},{'delay':1.5},{'delay':True},{'expense':-1},{'expense':'0.001'},{'expense':'NaN'},{'expense_day':0},{'opening':-1},{'transactions':[]},{'unknown':0}])
def test_invalid(payload): assert client.post('/api/forecast',json=payload).status_code==422

def test_import_equivalence():
    for ext in ['csv','xlsx']:
        p=DATA.with_suffix('.'+ext)
        assert read_dataset(p.read_bytes(),'.'+ext)==default_rows()
        response=client.post('/api/import',files={'file':(p.name,p.read_bytes())})
        assert response.status_code==200
        assert client.post('/api/forecast',json={'transactions':response.json()['transactions'],'delay':12}).json()['active']['funding_gap']==45000.0

@pytest.mark.parametrize('change',[lambda s:s.replace('P02,','P01,'),lambda s:s.replace('60000.00,true','60000.00,false'),lambda s:s.replace('Supplier settlement','=1+1'),lambda s:s.replace('25000.00,false','-25000.00,false',1),lambda s:s.replace('P01,2,','P01,31,')])
def test_bad_import(change):
    assert client.post('/api/import',files={'file':('bad.csv',change(DATA.read_text()).encode())}).status_code==422

def test_deferred_and_same_day():
    rows=default_rows();rows[3]=rows[3].model_copy(update={'day':30});r=calculate(Scenario(transactions=rows,delay=1))['active'];assert r['deferred_receipts']==60000 and r['closing']==0
    rows=default_rows();rows[3]=rows[3].model_copy(update={'day':6});r=calculate(Scenario(transactions=rows))['active'];assert r['points'][6]['net']==35000

def test_totals():
    r=calculate(Scenario());assert r['active']['receipts']==105000 and r['active']['commitments']==130000
    assert r['opening']+r['active']['receipts']-r['active']['commitments']==r['active']['closing']

@pytest.mark.parametrize('ext',['csv','xlsx'])
def test_changed_dataset_recalculates(ext):
    from io import BytesIO
    import pandas as pd
    df=pd.read_csv(DATA)
    df.loc[df.id=='P01','amount']=30000
    if ext=='csv': content=df.to_csv(index=False).encode()
    else:
        b=BytesIO();df.to_excel(b,index=False,sheet_name='Transactions');content=b.getvalue()
    response=client.post('/api/import',files={'file':('changed.'+ext,content)})
    assert response.status_code==200,response.text
    result=client.post('/api/forecast',json={'transactions':response.json()['transactions'],'delay':12,'expense':10000}).json()
    assert result['baseline']['minimum']==10000
    assert result['active']['funding_gap']==60000
    assert result['active']['closing']==45000
