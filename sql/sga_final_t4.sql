--clear table firstly, and also reset auto increment counter
truncate company_abc restart identity;
delete from company_abc;

WITH company_sales AS (
    SELECT 
        cmp.id AS cid,
        SUM(soh.subtotal) AS salestotal,
        DATE_PART('y', soh.orderdate) AS year
    FROM salesorderheader soh
    JOIN customer ctr ON soh.customerid = ctr.customerid 
    JOIN company cmp ON cmp.cname = ctr.companyname
    WHERE DATE_PART('y', soh.orderdate) IN (2012, 2013)
    GROUP BY cid, year
),
yearly_sales AS (
    SELECT
        SUM(soh.subtotal) AS yeartotal, 
        DATE_PART('y', soh.orderdate) AS year 
    FROM customer cmr
    INNER JOIN company cmp ON cmr.companyname = cmp.cname
    JOIN salesorderheader soh ON cmr.customerid = soh.customerid
    WHERE DATE_PART('y', soh.orderdate) IN (2012, 2013)
    GROUP BY year
),
combined_sales AS (
    SELECT
        cs.cid, 
        cs.salestotal,
        ys.yeartotal,
        cs.year,
        SUM(cs.salestotal) OVER (PARTITION BY cs.year ORDER BY cs.salestotal DESC) AS srt
    FROM company_sales cs
    JOIN yearly_sales ys ON cs.year = ys.year
)

INSERT INTO company_abc (cid, salestotal, cls, year)
SELECT 
    cid, 
    salestotal,
    CASE 
        WHEN srt <= (yeartotal * 0.80) THEN 'A'
        WHEN srt <= (yeartotal * 0.95) THEN 'B'
        ELSE 'C' 
    END AS cls,
    year
FROM combined_sales
ORDER BY cid;
