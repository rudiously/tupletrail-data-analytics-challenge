"""Run the business SQL and write independent query outputs for the tutorial."""
import pandas as pd
from .analytics import ROOT,db_connect
def run():
    text='\n'.join(line for line in (ROOT/'business_questions.sql').read_text().splitlines() if not line.lstrip().startswith('--'))
    names=['01_kpis','02_monthly','03_top_revenue','04_top_units','05_country','06_customers']
    with db_connect() as c:
        for name,sql in zip(names,text.split(';')):
            table=pd.read_sql_query(sql,c)
            table.to_csv(ROOT/'results'/f'{name}.csv',index=False)
            print('\n'+name+'\n'+table.head(15).to_string(index=False))
if __name__=='__main__': run()
