import pandas as pd
from src.analytics import clean,pandas_kpis

def test_policy_and_kpis():
    rows=[
        ['100001','12345','Product',2,'2011-01-01',10,1,'UK'],
        ['100002','12345','Product',1,'2011-01-02',10,1,'UK'],
        ['C10003','12345','Product',-1,'2011-01-03',10,1,'UK'],
        ['100004','POST','Delivery',1,'2011-01-04',5,1,'UK'],
        ['100005','12345','Product',1,'2011-01-04',10,None,'UK'],
    ]
    df=pd.DataFrame(rows,columns=['InvoiceNo','StockCode','Description','Quantity','InvoiceDate','UnitPrice','CustomerID','Country'])
    df=pd.concat([df,df.iloc[[0]]],ignore_index=True)
    result,audit=clean(df)
    k=pandas_kpis(result)
    assert audit['raw_rows']==6 and audit['clean_rows']==4
    assert k['net_sales']==30 and k['gross_sales']==40 and k['adjustments']==-10
    assert k['orders']==3 and k['repeat_customers']==1 and k['identified_customers']==1
    assert pandas_kpis(result.iloc[:0])['orders']==0
