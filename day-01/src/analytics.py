"""Shared, auditable retail metrics for Days 1–3."""
from pathlib import Path
import pandas as pd
import sqlite3
import json

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / 'data' / 'retail.sqlite'
FIELDS = ['InvoiceNo','StockCode','Description','Quantity','InvoiceDate','UnitPrice','CustomerID','Country']

def load_raw(path):
    return pd.read_excel(path, dtype={'InvoiceNo':'string','StockCode':'string','Description':'string','Country':'string'})

def clean(raw):
    missing_cols = set(FIELDS) - set(raw.columns)
    if missing_cols:
        raise ValueError(f'Missing fields: {sorted(missing_cols)}')
    raw = raw[FIELDS].copy()
    audit = {'raw_rows':len(raw),'nulls':{k:int(v) for k,v in raw.isna().sum().items()},'exact_duplicates':int(raw.duplicated().sum())}
    df = raw.drop_duplicates().copy()
    for col in ['InvoiceNo','StockCode','Description','Country']:
        df[col] = df[col].astype('string').str.strip()
    df['StockCode'] = df['StockCode'].str.upper()
    df['InvoiceNo'] = df['InvoiceNo'].str.upper()
    df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'], errors='coerce')
    df['Quantity'] = pd.to_numeric(df['Quantity'], errors='coerce')
    df['UnitPrice'] = pd.to_numeric(df['UnitPrice'], errors='coerce')
    df['CustomerID'] = pd.to_numeric(df['CustomerID'], errors='coerce').astype('Int64')
    df['Description'] = df['Description'].fillna('(description unavailable)')
    df['Country'] = df['Country'].fillna('Unknown')
    # Apply sequential rules so audit counts cannot overlap.
    def keep(mask, key):
        nonlocal df
        mask = mask.fillna(False)
        audit[key] = int((~mask).sum())
        df = df.loc[mask].copy()
    keep(df['InvoiceNo'].notna() & df['InvoiceDate'].notna() & df['Quantity'].notna() & df['UnitPrice'].notna(), 'invalid_required')
    # Merchandise identifier convention; special fees and manual adjustments stay outside scope.
    keep(df['StockCode'].str.fullmatch(r'[0-9]{5}[A-Z]*'), 'non_merchandise_code')
    keep((df['UnitPrice'] > 0) & (df['Quantity'] != 0), 'nonpositive_price_or_zero_qty')
    cancel = df['InvoiceNo'].str.startswith('C')
    keep(~(cancel & (df['Quantity'] > 0)), 'positive_cancel_anomaly')
    df['is_purchase'] = ((~df['InvoiceNo'].str.startswith('C')) & (df['Quantity'] > 0)).astype(int)
    df['line_value'] = (df['Quantity'] * df['UnitPrice']).round(4)
    df['purchase_value'] = df['line_value'].where(df['is_purchase'].eq(1), 0)
    df['adjustment_value'] = df['line_value'].where(df['is_purchase'].eq(0), 0)
    df['month'] = df['InvoiceDate'].dt.strftime('%Y-%m')
    # Canonical product label: most frequent observed nonmissing description in full clean data, with deterministic tie break.
    names = (df.loc[df['Description'].ne('(description unavailable)')]
               .groupby(['StockCode','Description'],dropna=False).size().rename('n').reset_index()
               .sort_values(['StockCode','n','Description'],ascending=[True,False,True])
               .drop_duplicates('StockCode').set_index('StockCode')['Description'])
    df['product_name'] = df['StockCode'].map(names).fillna('(description unavailable)')
    audit.update(clean_rows=len(df),purchase_rows=int(df['is_purchase'].sum()),adjustment_rows=int((df['is_purchase']==0).sum()),
                 unknown_customer_rows=int(df['CustomerID'].isna().sum()),min_date=str(df['InvoiceDate'].min()),max_date=str(df['InvoiceDate'].max()))
    assert audit['raw_rows']-audit['exact_duplicates']-sum(audit[k] for k in ['invalid_required','non_merchandise_code','nonpositive_price_or_zero_qty','positive_cancel_anomaly'])==len(df)
    return df,audit

def pandas_kpis(df):
    purchase = df[df.is_purchase.eq(1)]
    orders = purchase.InvoiceNo.nunique()
    customer_orders = purchase.dropna(subset=['CustomerID']).groupby('CustomerID').InvoiceNo.nunique()
    gross = float(df.purchase_value.sum())
    return dict(net_sales=float(df.line_value.sum()),gross_sales=gross,adjustments=float(df.adjustment_value.sum()),
                orders=int(orders),aov=gross/orders if orders else 0,
                identified_customers=int(len(customer_orders)),repeat_customers=int((customer_orders>1).sum()))

def db_connect():
    return sqlite3.connect(f'file:{DB}?mode=ro',uri=True)

SQL_KPIS = """WITH totals AS (
 SELECT COALESCE(SUM(line_value),0) net_sales, COALESCE(SUM(purchase_value),0) gross_sales,
 COALESCE(SUM(adjustment_value),0) adjustments, COUNT(DISTINCT CASE WHEN is_purchase=1 THEN InvoiceNo END) orders
 FROM retail), customers AS (
 SELECT CustomerID, COUNT(DISTINCT InvoiceNo) n FROM retail WHERE is_purchase=1 AND CustomerID IS NOT NULL GROUP BY CustomerID)
 SELECT totals.*, CASE WHEN orders>0 THEN gross_sales/orders ELSE 0 END aov,
 (SELECT COUNT(*) FROM customers) identified_customers,
 (SELECT COUNT(*) FROM customers WHERE n>1) repeat_customers FROM totals"""

def prepare(path):
    df,audit=clean(load_raw(path))
    DB.parent.mkdir(exist_ok=True)
    with sqlite3.connect(DB) as c:
        df.to_sql('retail',c,if_exists='replace',index=False,chunksize=10000)
        c.execute('CREATE INDEX IF NOT EXISTS retail_date ON retail(InvoiceDate)')
        c.execute('CREATE INDEX IF NOT EXISTS retail_country ON retail(Country)')
        sql=pd.read_sql_query(SQL_KPIS,c).iloc[0].to_dict()
    kpi=pandas_kpis(df)
    for k,v in kpi.items():
        assert abs(v-sql[k])<0.001, (k,v,sql[k])
    (ROOT/'results').mkdir(exist_ok=True)
    (ROOT/'results'/'quality_and_validation.json').write_text(json.dumps({'audit':audit,'pandas':kpi,'sqlite':sql,'validation':'PASS'},indent=2))
    print(json.dumps({'audit':audit,'kpis':kpi,'validation':'PASS'},indent=2))
    return df

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('xlsx',type=Path)
    prepare(p.parse_args().xlsx)
