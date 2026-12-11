-- Run AFTER schema.sql. Adds the extra modules, audit trail and fund sync.
alter table profiles drop constraint profiles_role_check;
alter table profiles add check(role in('admin','officer','dept_officer','citizen'));
alter table profiles add column active boolean not null default true;

create table contractors(id bigint generated always as identity primary key, name text not null,
 agency text, contact text, rating int check(rating between 1 and 5), created_at timestamptz default now());
alter table projects add column latitude numeric check(latitude between 11 and 19),
 add column longitude numeric check(longitude between 74 and 79),
 add column contractor_id bigint references contractors, add column delay_reason text,
 add column financial_year text;

create table project_updates(id bigint generated always as identity primary key,
 project_id bigint not null references projects, progress int check(progress between 0 and 100),
 stage text, note text not null, created_by uuid default auth.uid() references profiles,
 created_at timestamptz default now());
create table fund_transactions(id bigint generated always as identity primary key,
 project_id bigint not null references projects, kind text not null check(kind in('released','utilised')),
 amount numeric not null check(amount>0), financial_year text, note text,
 created_by uuid default auth.uid() references profiles, created_at timestamptz default now());
create table notifications(id bigint generated always as identity primary key, title text not null,
 body text, level text not null default 'info' check(level in('info','alert')),
 created_by uuid default auth.uid() references profiles, created_at timestamptz default now());
create table documents(id bigint generated always as identity primary key,
 project_id bigint not null references projects,
 kind text not null check(kind in('Approval','Work order','Completion certificate','Photo before','Photo during','Photo after','Other')),
 title text not null, file_path text not null, created_by uuid default auth.uid() references profiles,
 created_at timestamptz default now());
create table audit_logs(id bigint generated always as identity primary key, user_id uuid, action text,
 table_name text, row_id text, detail jsonb, created_at timestamptz default now());

-- Officers may now also change coordinates and the delay reason.
create or replace function guard_officer() returns trigger language plpgsql as $$ begin
 if my_role() in('officer','dept_officer') and (to_jsonb(new)-'{status,progress,updated_at,latitude,longitude,delay_reason}'::text[])
   <> (to_jsonb(old)-'{status,progress,updated_at,latitude,longitude,delay_reason}'::text[])
 then raise exception 'Officers may change only status, progress, coordinates and delay reason'; end if;
 new.updated_at=now(); return new; end $$;
drop policy r3 on projects;
create policy r3 on projects for update using(my_role()='admin' or (my_role() in('officer','dept_officer') and officer_id=auth.uid()));

-- Audit trail: who changed what, and when (written by the database, not the app).
create function audit() returns trigger language plpgsql security definer set search_path=public as $$ begin
 insert into audit_logs(user_id,action,table_name,row_id,detail)
 values(auth.uid(),tg_op,tg_table_name,coalesce(new.id,old.id)::text,to_jsonb(coalesce(new,old))); return null; end $$;
create trigger a1 after insert or update or delete on projects for each row execute function audit();
create trigger a2 after insert or update or delete on fund_transactions for each row execute function audit();
create trigger a3 after insert or update or delete on contractors for each row execute function audit();
create trigger a4 after insert or update or delete on notifications for each row execute function audit();
create trigger a5 after insert or update or delete on documents for each row execute function audit();
create trigger a6 after update on citizen_feedback for each row execute function audit();
create trigger a7 after update on profiles for each row execute function audit();

-- Fund transactions keep projects.released_amount / utilised_amount in sync.
-- The existing check (utilised <= released) rejects over-spending.
create function sync_funds() returns trigger language plpgsql as $$ begin
 update projects set
  released_amount=(select sum(amount) from fund_transactions where project_id=new.project_id and kind='released'),
  utilised_amount=(select sum(amount) from fund_transactions where project_id=new.project_id and kind='utilised')
 where id=new.project_id; return new; end $$;
create trigger s1 after insert on fund_transactions for each row execute function sync_funds();

alter table contractors enable row level security;
alter table project_updates enable row level security;
alter table fund_transactions enable row level security;
alter table notifications enable row level security;
alter table documents enable row level security;
alter table audit_logs enable row level security;
create policy c1 on contractors for select using(true);
create policy c2 on contractors for all using(my_role()='admin') with check(my_role()='admin');
create policy u1 on project_updates for select using(true);
create policy u2 on project_updates for insert with check(created_by=auth.uid() and (my_role()='admin' or
 exists(select 1 from projects p where p.id=project_id and p.officer_id=auth.uid() and my_role() in('officer','dept_officer'))));
create policy t1 on fund_transactions for select using(true);
create policy t2 on fund_transactions for insert with check(my_role()='admin');
create policy n1 on notifications for select using(true);
create policy n2 on notifications for insert with check(my_role()='admin');
create policy d1 on documents for select using(my_role() in('admin','officer','dept_officer'));
create policy d2 on documents for insert with check(my_role() in('admin','officer','dept_officer'));
create policy l1 on audit_logs for select using(my_role()='admin');

-- Documents/photos: in Supabase > Storage create a PRIVATE bucket named project-files,
-- then add a policy allowing authenticated users to insert and select objects in it.
