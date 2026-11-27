-- =====================================================================
-- KAIZEN & HACKATHON AWARDS  --  schema.sql
-- PostgreSQL (Supabase หรือ Postgres ขององค์กรก็ใช้ไฟล์นี้ได้)
-- รันทั้งไฟล์ใน Supabase > SQL Editor หนึ่งครั้ง
-- ก่อนรัน: แก้อีเมลแอดมินคนแรกในหัวข้อ "7) ผู้ดูแลระบบคนแรก" ด้านล่าง
-- =====================================================================


-- 1) ตาราง ------------------------------------------------------------

-- รายชื่อผู้มีสิทธิ์เข้าระบบ (admin = ผู้ดูแลระบบ, judge = ผู้ให้คะแนน)
create table public.members (
  email        text primary key check (email = lower(email)),
  role         text not null check (role in ('admin','judge')),
  display_name text,
  created_at   timestamptz not null default now()
);

-- หมวดการแข่งขัน + เกณฑ์ (criteria = [{id,name,desc,max}])
create table public.categories (
  code       text primary key,
  label      text not null,
  return_max numeric(6,2),           -- เกณฑ์ส่งกลับ: คะแนนเฉลี่ย <= ค่านี้ (NULL = ไม่ใช้)
  criteria   jsonb not null check (jsonb_typeof(criteria) = 'array'),
  updated_at timestamptz not null default now()
);

-- รอบการแข่งขันรายปี/หมวด (ไม่มีแถว = เปิดรับคะแนน)
create table public.cycles (
  year            int  not null,
  category        text not null references public.categories(code),
  locked          boolean not null default false,
  expected_judges int  not null default 0,
  primary key (year, category)
);

create table public.projects (
  id          uuid primary key default gen_random_uuid(),
  year        int  not null,
  category    text not null references public.categories(code),
  title       text not null,
  team        text,
  dept        text,
  month       text,
  description text,
  created_at  timestamptz not null default now()
);
create index projects_cycle_idx on public.projects (year, category);

-- ใบคะแนน: 1 กรรมการ ต่อ 1 ผลงาน (แก้ไขได้จนกว่าจะล็อกรอบ)
create table public.scores (
  project_id  uuid not null references public.projects(id) on delete cascade,
  judge_email text not null check (judge_email = lower(judge_email)),
  scores      jsonb not null,        -- {"k1":4,"k2":3,...}
  note        text,
  updated_at  timestamptz not null default now(),
  primary key (project_id, judge_email)
);

-- ผลสรุปที่เก็บถาวรเมื่อปิดรอบ (snapshot: ปรับเกณฑ์ภายหลังก็ไม่กระทบผลเก่า)
create table public.results (
  year       int  not null,
  category   text not null references public.categories(code),
  closed_at  timestamptz not null default now(),
  max_total  int  not null,
  return_max numeric(6,2),
  criteria   jsonb not null,
  rows       jsonb not null,
  primary key (year, category)
);

-- 2) ฟังก์ชันช่วยตรวจสิทธิ์ -----------------------------------------------
-- ใช้ auth.jwt() ของ Supabase (ถ้าย้ายไปที่อื่น ให้ทำฟังก์ชัน auth.jwt() ที่คืนค่า claims ของผู้ใช้)

create function public.jwt_email() returns text
language sql stable as $$ select lower(coalesce(auth.jwt() ->> 'email', '')) $$;

create function public.is_member() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.members where email = public.jwt_email())
$$;

create function public.is_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.members where email = public.jwt_email() and role = 'admin')
$$;

-- รอบของผลงานนี้ยังเปิดรับคะแนนอยู่หรือไม่
create function public.cycle_open(p uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.projects where id = p)
     and not coalesce((select c.locked from public.projects pr
                       join public.cycles c on c.year = pr.year and c.category = pr.category
                       where pr.id = p), false)
$$;

-- 3) ตรวจคะแนนฝั่งฐานข้อมูล (กันข้อมูลผิดแม้ใครยิง API ตรง) -------------------
-- ต้องครบทุกเกณฑ์ เป็นจำนวนเต็ม 1..max ; ตัดคีย์ที่ไม่อยู่ในเกณฑ์ทิ้ง

create function public.validate_score() returns trigger
language plpgsql security definer set search_path = public as $$
declare cat text; crit jsonb; c jsonb; v numeric; mx int;
begin
  select pr.category into cat from projects pr where pr.id = new.project_id;
  select criteria into crit from categories where code = cat;
  if crit is null then raise exception 'unknown category'; end if;
  if jsonb_typeof(new.scores) <> 'object' then raise exception 'scores must be a JSON object'; end if;
  for c in select * from jsonb_array_elements(crit) loop
    if jsonb_typeof(new.scores -> (c ->> 'id')) is distinct from 'number' then
      raise exception 'missing score for criterion %', c ->> 'id';
    end if;
    v  := (new.scores ->> (c ->> 'id'))::numeric;
    mx := coalesce((c ->> 'max')::int, 5);
    if v <> trunc(v) or v < 1 or v > mx then
      raise exception 'score out of range for criterion % (1..%)', c ->> 'id', mx;
    end if;
  end loop;
  new.scores := (select jsonb_object_agg(k, new.scores -> k)
                 from (select e ->> 'id' as k from jsonb_array_elements(crit) e) t);
  new.judge_email := lower(new.judge_email);
  new.updated_at  := now();
  return new;
end $$;

create trigger scores_validate before insert or update on public.scores
for each row execute function public.validate_score();

-- 4) มุมมองสรุปผล (ใช้ตรวจสอบ/ต่อ BI ; admin เท่านั้นที่เห็นครบ เพราะ RLS ของ scores) -----

create view public.v_project_results with (security_invoker = true) as
with tot as (
  select s.project_id, s.judge_email,
         (select sum(value::numeric) from jsonb_each_text(s.scores)) as total
  from public.scores s
)
select p.id as project_id, p.year, p.category, p.title, p.team, p.dept,
       count(t.judge_email)        as n_judges,
       round(avg(t.total), 2)      as avg_total,        -- ปัดครึ่งขึ้น เหมือนฝั่งเว็บ
       case when count(t.judge_email) > 0 then
         rank() over (partition by p.year, p.category order by round(avg(t.total), 2) desc nulls last)
       end                         as rank
from public.projects p
left join tot t on t.project_id = p.id
group by p.id;

-- 5) Row Level Security -------------------------------------------------------

alter table public.members    enable row level security;
alter table public.categories enable row level security;
alter table public.cycles     enable row level security;
alter table public.projects   enable row level security;
alter table public.scores     enable row level security;
alter table public.results    enable row level security;

create policy members_read  on public.members for select using (email = public.jwt_email() or public.is_admin());
create policy members_admin on public.members for all    using (public.is_admin()) with check (public.is_admin());

create policy categories_read  on public.categories for select using (public.is_member());
create policy categories_admin on public.categories for all    using (public.is_admin()) with check (public.is_admin());
create policy cycles_read      on public.cycles     for select using (public.is_member());
create policy cycles_admin     on public.cycles     for all    using (public.is_admin()) with check (public.is_admin());
create policy projects_read    on public.projects   for select using (public.is_member());
create policy projects_admin   on public.projects   for all    using (public.is_admin()) with check (public.is_admin());
create policy results_read     on public.results    for select using (public.is_member());
create policy results_admin    on public.results    for all    using (public.is_admin()) with check (public.is_admin());

-- ใบคะแนน: กรรมการเห็น/เขียนเฉพาะของตัวเอง และเขียนได้เมื่อรอบยังเปิด ; admin เห็นทั้งหมด
create policy scores_read on public.scores for select
  using (judge_email = public.jwt_email() or public.is_admin());
create policy scores_insert on public.scores for insert
  with check (public.is_member() and judge_email = public.jwt_email() and public.cycle_open(project_id));
create policy scores_update on public.scores for update
  using (judge_email = public.jwt_email() and public.is_member() and public.cycle_open(project_id))
  with check (judge_email = public.jwt_email() and public.cycle_open(project_id));
create policy scores_delete on public.scores for delete using (public.is_admin());

-- สิทธิ์ระดับตาราง (RLS คุมระดับแถวอีกชั้น)
revoke all on all tables in schema public from anon;
grant usage on schema public to authenticated;
grant select, insert, update, delete on all tables in schema public to authenticated;
grant execute on all functions in schema public to authenticated;

-- 6) Realtime (เฉพาะ Supabase) -------------------------------------------------
do $$ begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime') then
    alter publication supabase_realtime add table
      public.scores, public.projects, public.categories, public.cycles, public.results, public.members;
  end if;
end $$;

-- 7) ข้อมูลตั้งต้น -------------------------------------------------------------

-- เกณฑ์ไคเซน ตาม Google Form (5 ข้อ x 1-5 = 25 ; เฉลี่ย <= 12.60 ส่งกลับ, >= 12.61 ส่งฝ่ายบริหาร)
insert into public.categories (code, label, return_max, criteria) values
('KAIZEN', 'กิจกรรมไคเซน', 12.60, '[
  {"id":"k1","name":"ผลลัพธ์ที่เกิดขึ้น","max":5,"desc":"1.1 ผลที่วัดได้ (รายได้ ผลผลิต เวลา วัสดุ) และ 1.2 ผลที่วัดไม่ได้ (คุณภาพ ความปลอดภัย ขวัญกำลังใจ ความพึงพอใจลูกค้า)"},
  {"id":"k2","name":"การประยุกต์ใช้","max":5,"desc":"นำไปใช้ด้านอื่นได้อย่างกว้างขวาง และดัดแปลงใช้กับหน่วยงานอื่นได้"},
  {"id":"k3","name":"ความสมบูรณ์","max":5,"desc":"ถูกนำไปใช้จริง มีการติดตามผล ต้องการปรับปรุงเล็กน้อย"},
  {"id":"k4","name":"ความคิดริเริ่ม","max":5,"desc":"มีความคิดสร้างสรรค์ นำเสนอแนวคิดที่แตกต่างจากที่เคยมี"},
  {"id":"k5","name":"ความพยายาม","max":5,"desc":"ความมุ่งมั่น กระตือรือร้นในการค้นหา ทดลอง ปรับปรุงงานเล็กๆ ทุกวันให้เกิดผลยั่งยืน"}
]'::jsonb),
-- เกณฑ์ Hackathon: ใช้เกณฑ์เดียวกับไคเซน (5 ข้อ x 1-5 = 25) ; ไม่ใช้เกณฑ์ส่งกลับ 12.60 (return_max = null)
('HACKATHON', 'แฮกกาธอน', null, '[
  {"id":"h1","name":"ผลลัพธ์ที่เกิดขึ้น","max":5,"desc":"1.1 ผลที่วัดได้ (รายได้ ผลผลิต เวลา วัสดุ) และ 1.2 ผลที่วัดไม่ได้ (คุณภาพ ความปลอดภัย ขวัญกำลังใจ ความพึงพอใจลูกค้า)"},
  {"id":"h2","name":"การประยุกต์ใช้","max":5,"desc":"นำไปใช้ด้านอื่นได้อย่างกว้างขวาง และดัดแปลงใช้กับหน่วยงานอื่นได้"},
  {"id":"h3","name":"ความสมบูรณ์","max":5,"desc":"ถูกนำไปใช้จริง มีการติดตามผล ต้องการปรับปรุงเล็กน้อย"},
  {"id":"h4","name":"ความคิดริเริ่ม","max":5,"desc":"มีความคิดสร้างสรรค์ นำเสนอแนวคิดที่แตกต่างจากที่เคยมี"},
  {"id":"h5","name":"ความพยายาม","max":5,"desc":"ความมุ่งมั่น กระตือรือร้นในการค้นหา ทดลอง ปรับปรุงงานเล็กๆ ทุกวันให้เกิดผลยั่งยืน"}
]'::jsonb);

-- ผู้ดูแลระบบคนแรก  *** แก้อีเมลนี้ก่อนรัน (ตัวพิมพ์เล็กทั้งหมด) ***
insert into public.members (email, role, display_name)
values ('CHANGE_ME@your-company.com', 'admin', 'ผู้ดูแลระบบ');
