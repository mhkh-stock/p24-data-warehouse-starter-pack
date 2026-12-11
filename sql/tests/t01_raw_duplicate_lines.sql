-- t01: raw sales must contain exactly 2 duplicate lines (planted).
-- Duplicate lines = extra copies beyond the first occurrence, so a line
-- entered three times counts as 2 duplicate lines, not 1 duplicate group.
-- Returns 1 row if the count differs.
WITH dup AS (
    SELECT COUNT(*) AS n
    FROM raw_sales
    GROUP BY order_id, sale_date, customer_id, product_code, qty,
             unit_price_pkr, line_total_pkr
    HAVING COUNT(*) > 1
)
SELECT 'duplicate raw sale lines: expected 2, found '
       || COALESCE((SELECT SUM(n - 1) FROM dup), 0) AS violation
WHERE COALESCE((SELECT SUM(n - 1) FROM dup), 0) <> 2;
