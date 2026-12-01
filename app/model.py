"""Cash Flow Intelligence: exact EUR daily closing balances; synthetic by default."""
from decimal import Decimal, InvalidOperation
from pathlib import Path
from io import BytesIO, StringIO
import pandas as pd
from pydantic import BaseModel, Field, ConfigDict, field_validator

DATA = Path(__file__).resolve().parents[1] / 'data' / 'transactions.csv'
OPENING = Decimal('85000.00')
HORIZON = 30
CENT = Decimal('0.01')
FIELDS = ['id','day','description','type','amount','delayable']

class Transaction(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(min_length=1,max_length=40,pattern=r'^[A-Za-z0-9][A-Za-z0-9_-]*$')
    day: int = Field(ge=1,le=HORIZON,strict=True)
    description: str = Field(min_length=1,max_length=100)
    type: str
    amount: Decimal = Field(gt=0,le=10_000_000,decimal_places=2)
    delayable: bool = Field(strict=True)
    @field_validator('type')
    @classmethod
    def valid_type(cls,v):
        if v not in ('receipt','commitment'): raise ValueError('Use receipt or commitment')
        return v
    @field_validator('description')
    @classmethod
    def safe_text(cls,v):
        v=v.strip()
        if not v or v[0] in '=+-@' or any(ord(c)<32 for c in v): raise ValueError('Unsafe or empty description')
        return v

class Scenario(BaseModel):
    model_config = ConfigDict(extra='forbid')
    delay: int = Field(default=0,ge=0,le=21,strict=True)
    expense: Decimal = Field(default=Decimal('0'),ge=0,le=200000,decimal_places=2)
    expense_day: int = Field(default=12,ge=1,le=HORIZON,strict=True)
    opening: Decimal = Field(default=OPENING,ge=0,le=100_000_000,decimal_places=2)
    transactions: list[Transaction] | None = Field(default=None,min_length=1,max_length=500)


def validate_transactions(rows):
    if not 1 <= len(rows) <= 500: raise ValueError('Provide 1–500 transactions')
    if len({r.id for r in rows}) != len(rows): raise ValueError('Duplicate transaction ID')
    targets = [r for r in rows if r.delayable]
    if len(targets)!=1 or targets[0].type!='receipt': raise ValueError('Exactly one receipt must be delayable')
    if any(r.id=='EXTRA' for r in rows): raise ValueError('EXTRA is a reserved transaction ID')
    return rows


def parse_frame(frame):
    if list(frame.columns)!=FIELDS: raise ValueError('Required columns in order: '+', '.join(FIELDS))
    rows=[]
    for x in frame.to_dict('records'):
        d=str(x['day']).strip(); b=str(x['delayable']).strip().lower()
        if not d.isdigit() or b not in ('true','false'): raise ValueError('Day must be an integer; delayable must be true or false')
        rows.append(Transaction(**{**{k:str(x[k]) for k in ('id','description','type','amount')},'day':int(d),'delayable':b=='true'}))
    return validate_transactions(rows)


def read_dataset(content, suffix):
    if suffix=='.csv': frame=pd.read_csv(StringIO(content.decode('utf-8-sig')),dtype=str,keep_default_na=False)
    elif suffix=='.xlsx':
        # Formula cells are not accepted: do not silently use cached formula values.
        from openpyxl import load_workbook
        book=load_workbook(BytesIO(content),read_only=True,data_only=False)
        try:
            sheet=book['Transactions'] if 'Transactions' in book.sheetnames else book.active
            if sheet.max_row and sheet.max_row>501 or sheet.max_column and sheet.max_column>6: raise ValueError('Workbook exceeds dataset limits')
            values=list(sheet.values)
            if not values or any(isinstance(v,str) and v.startswith('=') for row in values for v in row): raise ValueError('Empty workbook or formula cell')
            frame=pd.DataFrame(values[1:],columns=values[0]).fillna('')
        finally: book.close()
    else: raise ValueError('Only CSV and XLSX are supported')
    return parse_frame(frame)


def default_rows(): return read_dataset(DATA.read_bytes(),'.csv')


def forecast(rows, opening, delay=0, expense=Decimal('0'), expense_day=12):
    """Move only the designated receipt; aggregate net daily movements before measuring liquidity."""
    ledger=[]
    for row in rows:
        scheduled = row.day + (delay if row.delayable else 0)
        signed = row.amount if row.type=='receipt' else -row.amount
        ledger.append(dict(id=row.id,description=row.description,original_day=row.day,day=scheduled,amount=signed,delayable=row.delayable))
    if expense: ledger.append(dict(id='EXTRA',description='Unexpected expense',original_day=expense_day,day=expense_day,amount=-expense,delayable=False))
    daily={d:Decimal('0') for d in range(1,HORIZON+1)}
    for entry in ledger:
        if entry['day']<=HORIZON: daily[entry['day']]+=entry['amount']
    balance=opening
    points=[dict(day=0,balance=balance,net=Decimal('0'))]
    for day, net in daily.items():
        balance += net
        points.append(dict(day=day,balance=balance,net=net))
    low=min(points,key=lambda p:p['balance'])
    negative=[p['day'] for p in points if p['balance']<0]
    return dict(points=points,minimum=low['balance'],minimum_day=low['day'],funding_gap=max(Decimal('0'),-low['balance']),closing=balance,negative_days=len(negative),first_negative=negative[0] if negative else None,ledger=sorted(ledger,key=lambda e:(e['day'],e['id'])),receipts=sum((e['amount'] for e in ledger if e['amount']>0 and e['day']<=HORIZON),Decimal('0')),commitments=-sum((e['amount'] for e in ledger if e['amount']<0 and e['day']<=HORIZON),Decimal('0')),deferred_receipts=sum((e['amount'] for e in ledger if e['amount']>0 and e['day']>HORIZON),Decimal('0')))


def calculate(scenario):
    rows=validate_transactions(scenario.transactions if scenario.transactions is not None else default_rows())
    base=forecast(rows,scenario.opening)
    active=forecast(rows,scenario.opening,scenario.delay,scenario.expense,scenario.expense_day)
    target=next(r for r in rows if r.delayable)
    return dict(baseline=base,active=active,opening=scenario.opening,target=target.model_dump(),horizon=HORIZON,delay=scenario.delay,expense=scenario.expense,expense_day=scenario.expense_day)
