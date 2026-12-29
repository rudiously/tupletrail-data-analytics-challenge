
import io
import zipfile
import urllib.request

import pandas as pd
import plotly.express as px
import streamlit as st

from src.analytics import clean, load_raw, pandas_kpis


# PAGE CONFIGURATION
st.set_page_config(
    page_title="TupleTrail | Retail Intelligence",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
<style>
.block-container {
    padding-top: 4rem;
    padding-bottom: 2rem;
    max-width: 1450px;
}
[data-testid="stMetric"] {
    background: #162131;
    border: 1px solid #29384B;
    border-radius: 14px;
    padding: 16px;
    color: #EAF2F8;
}
[data-testid="stMetricValue"] {
    font-size: 1.8rem;
}
h1, h2, h3 {
    letter-spacing: -.035em;
}
</style>
""", unsafe_allow_html=True)

st.caption("TUPLETRAIL / DATA ANALYTICS CHALLENGE / DAY 01")
st.title("Retail Intelligence")
st.caption(
    "UK online retailer · Historical transactions · "
    "GBP · Merchandise sales only"
)


# DATA LOADING
@st.cache_data(show_spinner="Downloading and preparing retail dataset...")
def load_cloud_data():

    url = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"

    with urllib.request.urlopen(url, timeout=120) as response:
        zip_data = response.read()

    with zipfile.ZipFile(io.BytesIO(zip_data)) as archive:
        with archive.open("Online Retail.xlsx") as workbook:
            raw = load_raw(io.BytesIO(workbook.read()))

    data, audit = clean(raw)

    return data


@st.cache_data(show_spinner="Preparing uploaded dataset...")
def load_uploaded_data(file_bytes):

    raw = load_raw(io.BytesIO(file_bytes))

    data, audit = clean(raw)

    return data


try:

    df = load_cloud_data()

except Exception as error:

    st.warning(
        "Automatic dataset download failed. "
        "Upload the original Online Retail.xlsx file."
    )

    uploaded_file = st.file_uploader(
        "Upload Online Retail dataset",
        type=["xlsx"]
    )

    if uploaded_file is None:
        st.stop()

    try:
        df = load_uploaded_data(uploaded_file.getvalue())
    except Exception as upload_error:
        st.error(f"Unable to load dataset: {upload_error}")
        st.stop()


# FILTERS
min_d = df["InvoiceDate"].min().date()
max_d = df["InvoiceDate"].max().date()

a, b = st.columns([2, 2])

date_range = a.date_input(
    "Transaction date",
    [min_d, max_d],
    min_value=min_d,
    max_value=max_d
)

countries = b.multiselect(
    "Country (empty = all)",
    sorted(df["Country"].unique())
)

if len(date_range) != 2:
    st.info("Select both start and end dates.")
    st.stop()

start, end = map(pd.Timestamp, date_range)

f = df[
    (df["InvoiceDate"] >= start) &
    (df["InvoiceDate"] < end + pd.Timedelta(days=1))
].copy()

if countries:
    f = f[f["Country"].isin(countries)]

if f.empty:
    st.info("No qualifying transactions for selected filters.")
    st.stop()


# BUSINESS KPIs
k = pandas_kpis(f)

purchase = f[f["is_purchase"].eq(1)]

st.caption(
    f"{start.date()} to {end.date()} · "
    f"{len(f):,} qualifying transaction lines"
)


def pounds(value):
    return f"£{value:,.2f}"


net_sales = (
    f"£{k['net_sales'] / 1_000_000:,.2f}M"
    if abs(k["net_sales"]) >= 1_000_000
    else pounds(k["net_sales"])
)

labels = [
    "Net Merchandise Sales",
    "Purchase Invoices",
    "Gross Average Order Value",
    "Repeat Customers"
]

values = [
    net_sales,
    f"{k['orders']:,}",
    pounds(k["aov"]),
    f"{k['repeat_customers']:,}"
]

for col, label, value in zip(st.columns(4), labels, values):
    col.metric(label, value)

st.caption(
    f"Exact net sales: {pounds(k['net_sales'])} · "
    f"Gross sales: {pounds(k['gross_sales'])} · "
    f"Signed adjustments: {pounds(k['adjustments'])} · "
    f"Identified purchasing customers: "
    f"{k['identified_customers']:,}. "
    "Purchase invoices are not confirmed fulfilled orders."
)


# CHART STYLING
def style(fig):

    fig.update_yaxes(automargin=True)

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0B111B",
        plot_bgcolor="#0B111B",
        font_color="#EAF2F8",
        margin=dict(l=10, r=12, t=16, b=10),
        height=320,
        autosize=True
    )

    return fig


# SALES PERFORMANCE
st.subheader("Sales Performance")

monthly = (
    f.groupby("month", as_index=False)["line_value"]
    .sum()
    .rename(columns={"line_value": "net_gbp"})
    .sort_values("month")
)

fig = px.line(
    monthly,
    x="month",
    y="net_gbp",
    markers=True,
    color_discrete_sequence=["#7DE6C6"],
    labels={
        "month": "Month",
        "net_gbp": "Net Revenue (£)"
    }
)

st.plotly_chart(style(fig), use_container_width=True)

st.caption(
    "Boundary months may be incomplete. "
    "Compare only complete equivalent periods."
)


# PRODUCT AND GEOGRAPHICAL ANALYSIS
c1, c2 = st.columns(2)

with c1:

    st.subheader("Top Merchandise")

    rank = st.radio(
        "Rank by",
        ["Net revenue", "Units purchased"],
        horizontal=True
    )

    if rank == "Net revenue":

        p = (
            f.groupby(
                ["StockCode", "product_name"],
                as_index=False
            )["line_value"]
            .sum()
            .rename(columns={"line_value": "value"})
        )

    else:

        p = (
            purchase.groupby(
                ["StockCode", "product_name"],
                as_index=False
            )["Quantity"]
            .sum()
            .rename(columns={"Quantity": "value"})
        )

    p = p.nlargest(10, "value").sort_values("value")

    p["product"] = (
        p["StockCode"] + " · " +
        p["product_name"].str.slice(0, 29)
    )

    fig = px.bar(
        p,
        x="value",
        y="product",
        orientation="h",
        color_discrete_sequence=["#7DE6C6"],
        labels={
            "value": (
                "Net Revenue (£)"
                if rank == "Net revenue"
                else "Units Purchased"
            ),
            "product": ""
        }
    )

    st.plotly_chart(style(fig), use_container_width=True)


with c2:

    st.subheader("Revenue by Country")

    geo = (
        f.groupby("Country", as_index=False)["line_value"]
        .sum()
        .nlargest(10, "line_value")
        .sort_values("line_value")
    )

    fig = px.bar(
        geo,
        x="line_value",
        y="Country",
        orientation="h",
        color_discrete_sequence=["#76A8F5"],
        labels={
            "line_value": "Net Revenue (£)",
            "Country": ""
        }
    )

    st.plotly_chart(style(fig), use_container_width=True)


# CUSTOMER INTELLIGENCE
st.subheader("Customer Purchasing Behaviour")

orders = (
    purchase.dropna(subset=["CustomerID"])
    .groupby("CustomerID")["InvoiceNo"]
    .nunique()
)

one_time = int((orders == 1).sum())
repeat = int((orders > 1).sum())

repeat_rate = (
    repeat / len(orders) * 100
    if len(orders) else 0
)

m1, m2, m3 = st.columns(3)

m1.metric("One-time Customers", f"{one_time:,}")
m2.metric("Repeat Customers", f"{repeat:,}")
m3.metric("Repeat Purchase Rate", f"{repeat_rate:.2f}%")

counts = pd.DataFrame({
    "segment": [
        "One purchase invoice",
        "Two or more purchase invoices"
    ],
    "customers": [one_time, repeat]
})

fig = px.bar(
    counts,
    x="segment",
    y="customers",
    color="segment",
    color_discrete_sequence=["#76A8F5", "#7DE6C6"],
    labels={
        "segment": "",
        "customers": "Identified Customers"
    }
)

fig.update_layout(showlegend=False)

st.plotly_chart(style(fig), use_container_width=True)


# TRANSACTION EXPLORER
with st.expander("Explore Transaction Data"):

    st.dataframe(
        f.head(1000),
        use_container_width=True
    )

    st.download_button(
        label="Download Filtered Transactions",
        data=f.to_csv(index=False).encode("utf-8"),
        file_name="tupletrail_filtered_transactions.csv",
        mime="text/csv"
    )


# DEFINITIONS AND DATA ATTRIBUTION
with st.expander("Definitions, Limitations and Source"):

    st.markdown("""
- Net sales include positive purchase lines and signed adjustments.
- Average order value uses gross purchase revenue.
- Repeat customers have at least two distinct purchase invoices
  within the selected date range.
- Unknown customer IDs are excluded from customer metrics.
- Non-merchandise codes and non-positive prices are excluded.
- Exact duplicates are removed as an analytical assumption.
- Profit cannot be calculated because cost information is unavailable.
- Dataset: Chen, D. (2015), Online Retail,
  UCI Machine Learning Repository, CC BY 4.0.
- [Dataset source](https://doi.org/10.24432/C5BW33)
""")


st.divider()

st.caption(
    "Built by TupleTrail | Day 01 — "
    "Data Analytics with AI Challenge 2026"
)
