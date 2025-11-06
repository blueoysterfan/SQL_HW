grant select on all tables in schema public to planadmin;
grant select, insert, update, delete on plan_data to planadmin;
grant select, insert, update, delete on plan_status to planadmin;
grant select, insert, update, delete on country_managers to planadmin;

grant select on all tables in schema public to planmanager;
grant select, insert, update, delete on plan_data to planmanager;
grant select, update on plan_status to planmanager;
grant select on country_managers to planmanager;
grant select, update on v_plan_edit to planmanager;
grant select on v_plan to planmanager;

--drop users if they exist ???;
create user ivan with password 'pass';
create user sophie with password 'pass';
create user kirill with password 'pass';

grant planadmin to ivan;
grant planmanager to sophie;
grant planmanager to kirill;

insert into country_managers (username, country)
	values 
		('sophie', 'US'),
		('sophie', 'CA'),
		('kirill', 'FR'),
		('kirill', 'GB'),
		('kirill', 'DE'),
		('kirill', 'AU');