import psycopg2
import datetime

database_name = '2024_plans_danil_oparin'
sql_query1 = 'delete from plan_data where quarterid = %(quarterid)s;'
sql_query2 = 'delete from plan_status where quarterid = %(quarterid)s;'
sql_query3 = '''
        insert into plan_status (quarterid, status, modifieddatetime, author, country)
            select
                %(quarterid)s::text 		as quarterid, 
                'R'::text 			as status,
                now()				as modifieddatetime,
                user 				as author,
                countryregioncode 	as country
            from country2;'''
sql_query4 = '''
   with plan_data_temp as (
    select 
        country_product.country,
        %(quarterid)s::text as quarterid,
        country_product.pcid,
        coalesce(avg(s.salesamt), 0) as salesamt
    from (
        select 
            c2.countryregioncode as country,
            p.pcid
        from 
            country2 as c2
        cross join 
            product2 as p
        where 
            p.pcid is not null
    ) as country_product
    left join (
        select 
            c.countrycode as country,
            cs.qr as quarterid,
            cs.categoryid as pcid,
            sum(cs.salesamt) as salesamt
        from 
            company as c
        join 
            company_sales as cs on cs.cid = c.id
        where 
            cs.ccls in ('A', 'B')
            and cs."year" in (%(year)s - 2, %(year)s - 1)
            and cs.quarter_yr = %(quarter)s
        group by 
            c.countrycode, cs.qr, cs.categoryid
    ) as s on s.country = country_product.country 
           and s.pcid = country_product.pcid
    group by 
        country_product.country, 
        country_product.pcid
    )
    insert into plan_data(versionid, country, quarterid, pcid, salesamt)
    select 
        'N' as versionid, 
        country, 
        quarterid, 
        pcid, 
        salesamt 
    from 
     plan_data_temp
    union all
    select 
        'P' as versionid, 
        country, 
        quarterid, 
        pcid, 
        salesamt 
    from 
        plan_data_temp
    where 
        quarterid = %(quarterid)s::text;
'''


def start_planning(year: int, quarter: int, user, password):
    try:
        conn = psycopg2.connect(
            database=database_name,
            user=user,
            password=password,
            host='127.0.0.1',
            port='5432',
            options="-c client_encoding=UTF8"
        )
    except Exception as err:
        print(f'Error: {err}')
        return False

    quarterid = str(year) + '.' + str(quarter)

    try:
        with conn.cursor() as cursor:
            try:
                #Deleting old data:
                cursor.execute(sql_query1, {'quarterid': quarterid})
                cursor.execute(sql_query2, {'quarterid': quarterid})

                #Fill plan_status
                cursor.execute(sql_query3, {'quarterid': quarterid})

                #Fill plan_data
                cursor.execute(sql_query4, {'quarter': quarter, 'year': year, 'quarterid': quarterid})
            except Exception as err:
                print(f'Error: {err}')
                conn.rollback()
                return False
            else:
                conn.commit()
                conn.close()

    except Exception as err:
        print(f'Error: {err}')
        conn.rollback()
        return False

    print("start_planning success")
    return True


sql_query_lock = '''
    update plan_status
        set status = %(lock_key)s::text,
            modifieddatetime = current_timestamp,
            author = current_user
            where quarterid = %(quarterid)s and status = %(lock_key2)s::text and
                country in (select country_managers.country from country_managers where country_managers.username = current_user)
'''


def set_lock(year: int, quarter: int, user, password):
    try:
        conn = psycopg2.connect(
            database=database_name,
            user=user,
            password=password,
            host='127.0.0.1',
            port='5432',
            options="-c client_encoding=UTF8"
        )
    except Exception as err:
        print(f'Error: {err}')
        return False

    quarterid = str(year) + '.' + str(quarter)

    try:
        with conn.cursor() as cursor:
            try:
                cursor.execute(sql_query_lock, {'quarterid': quarterid, 'lock_key': 'L', 'lock_key2': 'R'})
            except Exception as err:
                print(f'Error: {err}')
                conn.rollback()
                return False
            else:
                conn.commit()
                conn.close()

    except Exception as err:
        print(f'Error: {err}')
        conn.rollback()
        return False

    print("set_lock success")
    return True


def remove_lock(year: int, quarter: int, user, password):
    try:
        conn = psycopg2.connect(
            database=database_name,
            user=user,
            password=password,
            host='127.0.0.1',
            port='5432',
            options="-c client_encoding=UTF8"
        )
    except Exception as err:
        print(f'Error: {err}')
        return False

    quarterid = str(year) + '.' + str(quarter)

    try:
        with conn.cursor() as cursor:
            try:
                cursor.execute(sql_query_lock, {'quarterid': quarterid, 'lock_key': 'R', 'lock_key2': 'L'})
            except Exception as err:
                print(f'Error: {err}')
                conn.rollback()
                return False
            else:
                conn.commit()
                conn.close()

    except Exception as err:
        print(f'Error: {err}')
        conn.rollback()
        return False

    print("remove_lock success")
    return True


sql_query_accept_plan = '''
    DO $$
    DECLARE
        _country TEXT := %(country)s::text;
        _quarterid TEXT := %(quarterid)s::text;
    BEGIN
        -- Update plan_status to 'R'
        UPDATE plan_status 
        SET status = 'R', modifieddatetime = now(), author = current_user
        WHERE quarterid = _quarterid AND country = _country;

        -- Delete from plan_data
        DELETE FROM plan_data 
        WHERE versionid = 'A' AND quarterid = _quarterid
        AND (SELECT status FROM plan_status 
             WHERE country = _country  AND quarterid = _quarterid) = 'R'
        AND country = _country;

        -- Insert into plan_data
        INSERT INTO plan_data (versionid, country, quarterid, pcid, salesamt)
        SELECT 'A', country, quarterid, pcid, salesamt 
        FROM plan_data  WHERE versionid = 'P' 
        AND country = _country  AND quarterid = _quarterid
        AND (SELECT status 
             FROM plan_status  WHERE country = _country 
             AND quarterid = _quarterid) = 'R';
             
        -- Update plan_status to 'A'
        UPDATE plan_status 
        SET status = 'A', modifieddatetime = now(), author = current_user
        WHERE quarterid = _quarterid AND country = _country;
    END $$;
'''


def accept_plan(year: int, quarter: int, user, password):
    try:
        conn = psycopg2.connect(
            database=database_name,
            user=user,
            password=password,
            host='127.0.0.1',
            port='5432',
            options="-c client_encoding=UTF8"
        )
    except Exception as err:
        print(f'Error: {err}')
        return False

    quarterid = str(year) + '.' + str(quarter)

    try:
        with conn.cursor() as cursor:
            try:
                fetch_countries_query = '''
                    SELECT country 
                    FROM country_managers 
                    WHERE username = current_user;
                '''
                cursor.execute(fetch_countries_query)
                countries = cursor.fetchall()

                for country_tuple in countries:
                    country = country_tuple[0]
                    cursor.execute(sql_query_accept_plan, {'quarterid': quarterid, 'country': country})

            except Exception as err:
                print(f'Error: {err}')
                conn.rollback()
                return False
            else:
                conn.commit()
                conn.close()

    except Exception as err:
        print(f'Error: {err}')
        conn.rollback()
        return False

    print("accept_plan success")
    return True


sql_materialized_view = '''
DROP MATERIALIZED VIEW IF EXISTS mv_plan_fact_2014_q1;
CREATE MATERIALIZED VIEW mv_plan_fact_2014_q1 AS
WITH company_abc_filtered AS (
    SELECT cid
    FROM company_abc
    WHERE cls IN ('A', 'B')
      AND year = 2013
),
sales_data AS (
    SELECT
        cm.countrycode AS country,
        p2.pcid,
        p2.pcname,
        SUM(sd.linetotal) AS salesamt
    FROM salesorderheader sh
    JOIN salesorderdetail sd ON sd.salesorderid = sh.salesorderid
    JOIN customer c ON c.customerid = sh.customerid
    JOIN company cm ON cm.cname = c.companyname
    JOIN product2 p2 ON p2.productid = sd.productid
    WHERE EXTRACT(YEAR FROM sh.orderdate) = 2014
      AND EXTRACT(QUARTER FROM sh.orderdate) = 1
      AND cm.id IN (SELECT cid FROM company_abc_filtered)
    GROUP BY cm.countrycode, p2.pcid, p2.pcname
)
SELECT
    'Q1' AS quarter,
    sd.country,
    sd.pcname AS category_name,
    ROUND(pd.salesamt - sd.salesamt, 0) AS dev,
    CASE
        WHEN pd.salesamt = 0 THEN NULL
        ELSE CONCAT(ROUND((pd.salesamt - sd.salesamt) / pd.salesamt * 100, 0), '%')
    END AS dev_perc
FROM sales_data sd
JOIN plan_data pd ON pd.country = sd.country 
                  AND pd.pcid = sd.pcid 
                  AND pd.versionid = 'A'
ORDER BY sd.country, sd.pcname;

REFRESH MATERIALIZED VIEW mv_plan_fact_2014_q1;
'''

def create_materialized_view():
    try:
        conn = psycopg2.connect(
            database=database_name,
            user="postgres",
            password="1234",
            host='127.0.0.1',
            port='5432',
            options="-c client_encoding=UTF8"
        )
    except Exception as err:
        print(f'Error: {err}')
        return False

    try:
        with conn.cursor() as cursor:
            try:

                cursor.execute(sql_materialized_view)
            except Exception as err:
                print(f'Error: {err}')
                conn.rollback()
                return False
            else:
                conn.commit()
                conn.close()

    except Exception as err:
        print(f'Error: {err}')
        conn.rollback()
        return False

    print("create_materialized_view success")
    return True


if __name__ == '__main__':
    # Comment to disable

    # Step 1
    # Start planning as planadmin 'ivan', this fills plan_status and plan_data rows;
    start_planning(2014, 1, 'ivan', 'pass')

    # Step 2
    # Lock data for 'kirill'
    set_lock(2014, 1, 'kirill', 'pass')
    set_lock(2014, 1, 'sophie', 'pass')

    # Step 3
    # Now can edit v_plan_edit as 'kirill' or 'sophie';

    # Step 4
    # Unlock data (after this cant edit v_plan_edit)
    remove_lock(2014, 1, 'kirill', 'pass')
    remove_lock(2014, 1, 'sophie', 'pass')
    #
    # Step 5
    # Now can accept plan
    accept_plan(2014, 1, 'kirill', 'pass')
    accept_plan(2014, 1, 'sophie', 'pass')

    # Step 6
    # Materialized view
    create_materialized_view()
