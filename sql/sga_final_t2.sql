drop materialized view if exists product2;
drop materialized view if exists country2;

create materialized view product2 as
select 
    p.productid				AS productid,
    p.name					AS pname, 
    pc.productcategoryid	AS pcid, 
    pc.name					AS pcname
from
    product p
join
	productsubcategory psc on p.productsubcategoryid = psc.productsubcategoryid
join 
    productcategory pc on psc.productcategoryid = pc.productcategoryid
with no data;


create materialized view country2 as
	select distinct address.countryregioncode
		from customer
		join customeraddress
			on customer.customerid = customeraddress.customerid 
		join address
			on customeraddress.addressid = address.addressid 
	WHERE 
    	customeraddress.addresstype = 'Main Office'
with no data;

refresh materialized view product2;
refresh materialized view country2;

grant select on product2 to planadmin;
grant select on country2 to planadmin;

grant select on product2 to planmanager;
grant select on country2 to planmanager;