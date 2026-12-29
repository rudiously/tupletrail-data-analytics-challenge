SELECT COUNT(*) AS total_records
FROM `carboncreditplatform-87599913.tupletrail_analytics.retail_transactions`;


SELECT
    ROUND(SUM(Revenue), 2) AS net_revenue,

    ROUND(
        SUM(IF(IsPurchase, Revenue, 0)), 2
    ) AS gross_revenue,

    COUNT(DISTINCT IF(
        IsPurchase, InvoiceNo, NULL
    )) AS total_orders,

    COUNT(DISTINCT IF(
        IsPurchase, CustomerID, NULL
    )) AS total_customers

FROM `carboncreditplatform-87599913.tupletrail_analytics.retail_transactions`;



SELECT
    Month,
    ROUND(SUM(Revenue), 2) AS net_revenue
FROM `carboncreditplatform-87599913.tupletrail_analytics.retail_transactions`
GROUP BY Month
ORDER BY Month;



WITH monthly_sales AS (
    SELECT
        Month,
        SUM(Revenue) AS revenue
    FROM `carboncreditplatform-87599913.tupletrail_analytics.retail_transactions`
    WHERE Month < '2011-12'
    GROUP BY Month
),
growth AS (
    SELECT
        *,
        LAG(revenue) OVER (ORDER BY Month) AS previous_revenue
    FROM monthly_sales
)
SELECT
    Month,
    ROUND(revenue, 2) AS revenue,
    ROUND(previous_revenue, 2) AS previous_revenue,
    ROUND(
        SAFE_DIVIDE(
            revenue - previous_revenue,
            previous_revenue
        ) * 100, 2
    ) AS growth_percent
FROM growth
ORDER BY Month;


WITH product_sales AS (
    SELECT
        StockCode,
        MIN(Description) AS product,
        SUM(Revenue) AS revenue
    FROM `carboncreditplatform-87599913.tupletrail_analytics.retail_transactions`
    GROUP BY StockCode
)
SELECT
    DENSE_RANK() OVER (
        ORDER BY revenue DESC
    ) AS product_rank,
    StockCode,
    product,
    ROUND(revenue, 2) AS net_revenue
FROM product_sales
ORDER BY product_rank
LIMIT 10;



SELECT
    Country,
    ROUND(SUM(Revenue), 2) AS net_revenue,
    ROUND(
        SAFE_DIVIDE(
            SUM(Revenue),
            SUM(SUM(Revenue)) OVER ()
        ) * 100, 2
    ) AS revenue_share_percent
FROM `carboncreditplatform-87599913.tupletrail_analytics.retail_transactions`
GROUP BY Country
ORDER BY net_revenue DESC;



WITH customer_orders AS (
    SELECT
        CustomerID,
        COUNT(DISTINCT InvoiceNo) AS orders
    FROM `carboncreditplatform-87599913.tupletrail_analytics.retail_transactions`
    WHERE IsPurchase = TRUE
      AND CustomerID IS NOT NULL
    GROUP BY CustomerID
)
SELECT
    COUNT(*) AS total_customers,
    COUNTIF(orders = 1) AS one_time_customers,
    COUNTIF(orders > 1) AS repeat_customers,
    ROUND(
        COUNTIF(orders > 1) * 100.0 / COUNT(*),
        2
    ) AS repeat_rate
FROM customer_orders;


SELECT
    CustomerID,
    COUNT(DISTINCT IF(
        IsPurchase, InvoiceNo, NULL
    )) AS total_orders,
    ROUND(SUM(Revenue), 2) AS net_spending
FROM `carboncreditplatform-87599913.tupletrail_analytics.retail_transactions`
WHERE CustomerID IS NOT NULL
GROUP BY CustomerID
ORDER BY net_spending DESC
LIMIT 10;




SELECT
    CustomerID,

    DATE_DIFF(
        DATE '2011-12-10',
        MAX(DATE(InvoiceDate)),
        DAY
    ) AS recency,

    COUNT(DISTINCT InvoiceNo) AS frequency,

    ROUND(SUM(Revenue), 2) AS monetary

FROM `carboncreditplatform-87599913.tupletrail_analytics.retail_transactions`
WHERE IsPurchase = TRUE
  AND CustomerID IS NOT NULL
GROUP BY CustomerID
ORDER BY monetary DESC;


