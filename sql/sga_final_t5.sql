--clear table firstly, and also reset auto increment counter
truncate company_sales restart identity;
delete from company_sales ;

WITH sales_data AS (
    SELECT
        cmp.id AS cid,
        SUM(sod.linetotal) AS salesamt,
        EXTRACT(YEAR FROM soh.orderdate) AS year,
        EXTRACT(QUARTER FROM soh.orderdate) AS quarter_yr,
        p2.pcid AS categoryid
    FROM salesorderdetail sod
    JOIN salesorderheader soh ON sod.salesorderid = soh.salesorderid
    JOIN customer cmr ON soh.customerid = cmr.customerid
    JOIN company cmp ON cmr.companyname = cmp.cname
    JOIN product2 p2 ON sod.productid = p2.productid
    WHERE EXTRACT(YEAR FROM soh.orderdate) IN (2012, 2013)
    GROUP BY cmp.id, year, quarter_yr, p2.pcid
),
classified_sales AS (
    SELECT 
        sd.cid,
        sd.salesamt,
        sd.year,
        sd.quarter_yr,
        sd.categoryid,
        cabs.cls AS ccls,
        sd.year || '.' || sd.quarter_yr AS qr
    FROM sales_data sd
    JOIN company_abc cabs ON cabs.cid = sd.cid AND cabs.year = sd.year
)

INSERT INTO company_sales (cid, salesamt, year, quarter_yr, categoryid, ccls, qr)
SELECT 
    cid, 
    salesamt, 
    year, 
    quarter_yr, 
    categoryid, 
    ccls, 
    qr
FROM classified_sales
ORDER BY cid, year, quarter_yr, categoryid;
