-- Q1: net merchandise revenue, gross sales, signed adjustments, orders and gross AOV.
SELECT ROUND(SUM(line_value),2) AS net_sales_gbp,
       ROUND(SUM(purchase_value),2) AS gross_sales_gbp,
       ROUND(SUM(adjustment_value),2) AS adjustments_gbp,
       COUNT(DISTINCT CASE WHEN is_purchase=1 THEN InvoiceNo END) AS purchase_invoices,
       ROUND(SUM(purchase_value)/NULLIF(COUNT(DISTINCT CASE WHEN is_purchase=1 THEN InvoiceNo END),0),2) AS gross_aov_gbp
FROM retail;

-- Q2: monthly revenue; check first/last month completeness before ranking.
SELECT month, ROUND(SUM(line_value),2) AS net_sales_gbp,
       MIN(DATE(InvoiceDate)) AS first_record, MAX(DATE(InvoiceDate)) AS last_record
FROM retail GROUP BY month ORDER BY month;

-- Q3a: top 10 merchandise codes by NET revenue.
SELECT StockCode, product_name, ROUND(SUM(line_value),2) AS net_sales_gbp
FROM retail GROUP BY StockCode, product_name ORDER BY net_sales_gbp DESC, StockCode LIMIT 10;

-- Q3b: top 10 products by gross units purchased (before negative adjustments).
SELECT StockCode, product_name, SUM(Quantity) AS units_purchased
FROM retail WHERE is_purchase=1 GROUP BY StockCode, product_name
ORDER BY units_purchased DESC, StockCode LIMIT 10;

-- Q4: country contributions.
SELECT Country, ROUND(SUM(line_value),2) AS net_sales_gbp
FROM retail GROUP BY Country ORDER BY net_sales_gbp DESC, Country;

-- Q5: repeat purchasing customers, identified IDs only.
WITH customer_invoices AS (
 SELECT CustomerID, COUNT(DISTINCT InvoiceNo) AS purchase_invoices
 FROM retail WHERE is_purchase=1 AND CustomerID IS NOT NULL GROUP BY CustomerID
)
SELECT COUNT(*) AS identified_customers,
       SUM(CASE WHEN purchase_invoices>=2 THEN 1 ELSE 0 END) AS repeat_customers
FROM customer_invoices;
