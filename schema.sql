create table profiles(id uuid primary key references auth.users on delete cascade, email text,
 role text not null default 'citizen' check(role in('admin','officer','citizen')));
create table projects(id bigint primary key, name text not null, district text, category text,
 mp_name text, constituency text, recommended_amount numeric check(recommended_amount>=0),
 sanctioned_amount numeric check(sanctioned_amount>=0), released_amount numeric check(released_amount>=0),
 utilised_amount numeric check(utilised_amount>=0), actual_cost numeric check(actual_cost>=0),
 recommendation_date date, sanction_date date, expected_date date, completion_date date,
 stage text, status text, progress int check(progress between 0 and 100),
 officer_id uuid references profiles, updated_at timestamptz default now(),
 check(utilised_amount is null or (released_amount is not null and utilised_amount<=released_amount)));
create table citizen_feedback(id bigint generated always as identity primary key,
 user_id uuid not null default auth.uid() references profiles, project_id bigint references projects,
 district text, description text not null, status text not null default 'Submitted'
 check(status in('Submitted','Under Review','In Progress','Resolved','Rejected')),
 response text, created_at timestamptz default now());
create table inspections(id bigint generated always as identity primary key,
 project_id bigint not null references projects, officer_id uuid default auth.uid() references profiles,
 inspected_on date not null, observations text not null, action text, created_at timestamptz default now());

create function my_role() returns text language sql stable security definer set search_path=public
as $$ select role from profiles where id=auth.uid() $$;
create function new_user() returns trigger language plpgsql security definer set search_path=public
as $$ begin insert into profiles(id,email) values(new.id,new.email); return new; end $$;
create trigger on_signup after insert on auth.users for each row execute function new_user();
create function guard_officer() returns trigger language plpgsql as $$ begin
 if my_role()='officer' and (to_jsonb(new)-'{status,progress,updated_at}'::text[])
   <> (to_jsonb(old)-'{status,progress,updated_at}'::text[])
 then raise exception 'Officers may change only status and progress'; end if;
 new.updated_at=now(); return new; end $$;
create trigger guard before update on projects for each row execute function guard_officer();

alter table profiles enable row level security;
alter table projects enable row level security;
alter table citizen_feedback enable row level security;
alter table inspections enable row level security;
create policy p1 on profiles for select using(id=auth.uid() or my_role()='admin');
create policy p2 on profiles for update using(my_role()='admin');
create policy r1 on projects for select using(true);
create policy r2 on projects for insert with check(my_role()='admin');
create policy r3 on projects for update using(my_role()='admin' or (my_role()='officer' and officer_id=auth.uid()));
create policy f1 on citizen_feedback for select using(user_id=auth.uid() or my_role()='admin');
create policy f2 on citizen_feedback for insert with check(user_id=auth.uid() and status='Submitted' and response is null);
create policy f3 on citizen_feedback for update using(my_role()='admin');
create policy i1 on inspections for select using(my_role() in('admin','officer'));
create policy i2 on inspections for insert with check(officer_id=auth.uid() and (my_role()='admin' or
 exists(select 1 from projects p where p.id=project_id and p.officer_id=auth.uid() and my_role()='officer')));
