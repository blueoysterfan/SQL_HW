--clear table firstly, and also reset auto increment counter
truncate company restart identity;
delete from company;


insert into company (cname, countrycode, city)
select distinct
    c.companyname as cname, 
    a.countryregioncode as countrycode, 
    a.city as city
from 
    customer c
join 
    customeraddress ca on c.customerid = ca.customerid
join 
    address a on ca.addressid = a.addressid
where 
    ca.addresstype = 'Main Office';
