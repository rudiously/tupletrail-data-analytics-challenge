from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from src.analytics import DB, db_connect, pandas_kpis

st.set_page_config(page_title='TupleTrail | Retail Intelligence',page_icon='📊',layout='wide')
st.markdown('''<style>
.block-container{padding-top:4rem;padding-bottom:2rem;max-width:1450px}
[data-testid="stMetric"]{background:#162131;border:1px solid #29384B;border-radius:14px;padding:16px}
[data-testid="stMetricValue"]{font-size:1.8rem}
h1,h2,h3{letter-spacing:-.035em}
</style>''',unsafe_allow_html=True)
st.caption('TUPLETRAIL / DATA ANALYTICS CHALLENGE / DAY 01')
st.title('Retail intelligence')
st.caption('UK online retailer · historical transactions · GBP · merchandise sales only')
if not DB.exists():
    st.error('Prepare the dataset first using the README instructions.')
    st.stop()

@st.cache_data
def data(version):
    with db_connect() as c:
        df=pd.read_sql_query('SELECT * FROM retail',c,parse_dates=['InvoiceDate'])
    return df

df=data(DB.stat().st_mtime_ns)
min_d,max_d=df.InvoiceDate.min().date(),df.InvoiceDate.max().date()
a,b=st.columns([2,2])
date_range=a.date_input('Transaction date',[min_d,max_d],min_value=min_d,max_value=max_d)
countries=b.multiselect('Country (empty = all)',sorted(df.Country.unique()))
if len(date_range)!=2:
    st.info('Select both start and end dates.');st.stop()
start,end=map(pd.Timestamp,date_range)
f=df[(df.InvoiceDate>=start)&(df.InvoiceDate<end+pd.Timedelta(days=1))]
if countries: f=f[f.Country.isin(countries)]
if f.empty: st.info('No qualifying transactions for the selected filters.');st.stop()
k=pandas_kpis(f)
purchase=f[f.is_purchase.eq(1)]
st.caption(f'{start.date()} to {end.date()} · {len(f):,} qualifying lines')
def pounds(v): return f'£{v:,.2f}'
for col,label,v in zip(st.columns(4),['Net merchandise sales','Purchase invoices','Gross average order value','Repeat customers'],[f"£{k['net_sales']/1_000_000:,.2f}M" if abs(k['net_sales'])>=1_000_000 else pounds(k['net_sales']),f"{k['orders']:,}",pounds(k['aov']),f"{k['repeat_customers']:,}"]):
    col.metric(label,v)
st.caption(f"Exact net sales {pounds(k['net_sales'])} · Gross sales {pounds(k['gross_sales'])} · Signed adjustments {pounds(k['adjustments'])} · {k['identified_customers']:,} identified purchasing customers. Purchase invoices are not confirmed fulfilled orders.")
def style(fig):
    fig.update_yaxes(automargin=True)
    fig.update_layout(template='plotly_dark',paper_bgcolor='#0B111B',plot_bgcolor='#0B111B',font_color='#EAF2F8',margin=dict(l=10,r=12,t=16,b=10),height=320,autosize=True)
    return fig
st.subheader('Sales performance')
monthly=f.groupby('month',as_index=False).line_value.sum().rename(columns={'line_value':'net_gbp'})
fig=px.line(monthly,x='month',y='net_gbp',markers=True,color_discrete_sequence=['#7DE6C6'],labels={'month':'Month','net_gbp':'Net GBP'})
st.plotly_chart(style(fig),width='stretch')
st.caption('Boundary months may be partial; compare only complete equivalent periods.')
c1,c2=st.columns(2)
with c1:
    st.subheader('Top merchandise')
    rank=st.radio('Rank by',['Net revenue','Units purchased'],horizontal=True)
    if rank=='Net revenue':
        p=f.groupby(['StockCode','product_name'],as_index=False).line_value.sum().rename(columns={'line_value':'value'})
    else:
        p=purchase.groupby(['StockCode','product_name'],as_index=False).Quantity.sum().rename(columns={'Quantity':'value'})
    p=p.nlargest(10,'value').sort_values('value')
    p['product']=p.StockCode+' · '+p.product_name.str.slice(0,29)
    st.plotly_chart(style(px.bar(p,x='value',y='product',orientation='h',color_discrete_sequence=['#7DE6C6'],labels={'value':'Net GBP' if rank=='Net revenue' else 'Units','product':''})),width='stretch')
with c2:
    st.subheader('Revenue by country')
    geo=f.groupby('Country',as_index=False).line_value.sum().nlargest(10,'line_value').sort_values('line_value')
    st.plotly_chart(style(px.bar(geo,x='line_value',y='Country',orientation='h',color_discrete_sequence=['#76A8F5'],labels={'line_value':'Net GBP','Country':''})),width='stretch')
st.subheader('Customer purchasing behaviour')
orders=purchase.dropna(subset=['CustomerID']).groupby('CustomerID').InvoiceNo.nunique()
counts=pd.DataFrame({'segment':['One purchase invoice','Two or more purchase invoices'],'customers':[(orders==1).sum(),(orders>1).sum()]})
st.plotly_chart(style(px.bar(counts,x='segment',y='customers',color='segment',color_discrete_sequence=['#76A8F5','#7DE6C6'],labels={'segment':'','customers':'Identified customers'}).update_layout(showlegend=False)),width='stretch')
with st.expander('Definitions, limitations and source'):
    st.markdown('''- Net sales = positive purchase lines + signed negative merchandise adjustments, posted on their original dates.
- Average order value = gross purchase revenue / distinct purchase invoices. Returns are not matched to individual orders.
- Repeat customers have at least two distinct purchase invoices in the selected range; unknown customer IDs are excluded from this metric.
- Special non-merchandise codes and non-positive prices are excluded. Exact duplicates are removed as an analytical assumption.
- Source: Chen, D. (2015), Online Retail, UCI ML Repository, [DOI](https://doi.org/10.24432/C5BW33), CC BY 4.0. No costs or profit fields.''')
