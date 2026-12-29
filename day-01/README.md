# Day 01 — E-commerce Sales & Customer Intelligence

## Problem

Turn the raw UCI Online Retail transaction-line data into a decision-ready dashboard. Answer revenue, order, product, country and repeat-purchase questions, and reconcile results independently.

## Reproduce the project

1. Download the original data from [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail). Extract `Online Retail.xlsx` to `day-01/data/`.
2. Open a terminal in this folder. Create a Python environment and install `requirements.txt`.
3. Run the cleaning and SQLite preparation:
   ```bash
   python -m src.analytics "data/Online Retail.xlsx"
   ```
4. Run the SQL business queries and inspect the results:
   ```bash
   python -m src.report
   ```
5. Start the interactive dashboard:
   ```bash
   streamlit run app.py
   ```
6. Run the unit tests:
   ```bash
   python -m pytest -q
   ```

## How the project works

- Raw workbook is retained untouched. The cleaning function reports nulls, duplicates and each sequential exclusion.
- Retain merchandise-like stock codes (five digits plus optional letters); exclude non-product charges/manual codes such as POST, DOT, M and AMAZONFEE. This convention may omit atypical legitimate codes.
- Remove exact duplicate rows as an explicit analytical assumption. Some could represent repeated legitimate identical lines, so do not treat this as an accounting ledger.
- Exclude invalid timestamps, non-positive prices and zero quantities; exclude anomalous cancellation invoices with positive quantities.
- Purchase invoices have positive merchandise quantities and no C prefix. The term means observed purchase invoices, not proof of fulfillment.
- Signed negative merchandise lines are adjustments; they reduce net sales on their posting dates. We do not match every return to an original sale.
- Gross AOV = gross purchase value / distinct purchase invoices. Net revenue is a different metric.
- Missing customer IDs stay in revenue and invoice analysis but are excluded from customer-level metrics.
- Dates and geography filters apply before aggregation; repeat customers are identified customers with multiple distinct purchase invoices inside the selected range.
- Product names use the most frequent recorded description for each product code.
- SQLite is the local SQL backend; the prepared database and reusable metric functions are ready for Day 2/3.

## Validation

The preparation step independently compares Pandas and SQLite totals for net sales, gross sales, adjustments, invoice count, AOV, identified customer count and repeat customer count. The small unit fixture also checks expected values by hand, cancellation handling, non-product lines, duplicate removal and missing IDs. See `results/quality_and_validation.json` for the actual-data audit.

## Dataset attribution

Chen, D. (2015). Online Retail [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33. Licensed CC BY 4.0. The source dataset is downloaded separately, not redistributed here.

## AI assistance

AI helped draft the pipeline, UI and SQL. The suggested approach was corrected to retain negative adjustments with consistent net-sales labeling, rather than simply dropping all cancellation rows. See independent SQL comparisons and tests; do not rely on guessed numeric results.

## Limitations

Cost, profit, product categories and fulfillment status are not available. Report period boundary months may be incomplete. This is a historical analytics demonstration, not a retailer's audited financial statement.

## Verified local run

- Real workbook: 541,909 lines; 531,172 qualifying merchandise records.
- Pandas/SQLite cross-check: all 7 metrics passed.
- Streamlit application: loaded successfully, 4 charts displayed, UK country filtering and empty-result handling tested.
- See [business insights](results/business_insights.md) and the query-specific CSVs in `results/`.
