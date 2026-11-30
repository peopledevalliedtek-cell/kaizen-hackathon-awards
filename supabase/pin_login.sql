-- =====================================================================
-- PIN LOGIN สำหรับกรรมการ — รันทั้งไฟล์ใน Supabase > SQL Editor หนึ่งครั้ง
-- ไม่แก้ตาราง/ข้อมูลเดิม แค่เพิ่ม 2 ตาราง + ฟังก์ชัน
-- PIN เก็บเป็น bcrypt hash (ดู PIN เดิมย้อนหลังไม่ได้) ผู้ดูแลเท่านั้นที่ตั้ง/ลบได้
-- =====================================================================
create extension if not exists pgcrypto with schema extensions;

create table if not exists public.member_pins (
  email      text primary key references public.members(email) on delete cascade on update cascade,
  pin_hash   text not null,
  updated_at timestamptz not null default now()
);
create table if not exists public.pin_attempts (
  id bigserial primary key,
  ip text not null,
  at timestamptz not null default now()
);
create index if not exists pin_attempts_ip_at on public.pin_attempts (ip, at);

-- เปิด RLS และไม่มี policy = เข้าตรงจากเบราว์เซอร์ไม่ได้ (ผ่านฟังก์ชันด้านล่างเท่านั้น)
alter table public.member_pins  enable row level security;
alter table public.pin_attempts enable row level security;
revoke all on public.member_pins, public.pin_attempts from anon, authenticated;
revoke all on sequence public.pin_attempts_id_seq from anon, authenticated;

-- ผู้ดูแลตั้ง/เปลี่ยน PIN (6 หลัก, ห้ามซ้ำกับคนอื่น, เฉพาะบทบาทกรรมการ)
create or replace function public.set_member_pin(p_email text, p_pin text) returns void
language plpgsql security definer set search_path = public, extensions as $$
declare e text := lower(trim(p_email));
begin
  if not public.is_admin() then raise exception 'forbidden'; end if;
  if p_pin !~ '^[0-9]{6}$' then raise exception 'PIN ต้องเป็นตัวเลข 6 หลัก'; end if;
  if not exists (select 1 from public.members where email = e and role = 'judge') then
    raise exception 'ตั้ง PIN ได้เฉพาะผู้ใช้บทบาทกรรมการ';
  end if;
  if exists (select 1 from public.member_pins where email <> e and pin_hash = crypt(p_pin, pin_hash)) then
    raise exception 'PIN นี้ถูกใช้แล้ว';
  end if;
  insert into public.member_pins (email, pin_hash) values (e, crypt(p_pin, gen_salt('bf', 8)))
  on conflict (email) do update set pin_hash = excluded.pin_hash, updated_at = now();
end $$;

create or replace function public.clear_member_pin(p_email text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'forbidden'; end if;
  delete from public.member_pins where email = lower(trim(p_email));
end $$;

-- รายชื่ออีเมลที่ตั้ง PIN แล้ว (ไม่คืนตัว PIN)
create or replace function public.pin_status() returns setof text
language plpgsql stable security definer set search_path = public as $$
begin
  if not public.is_admin() then raise exception 'forbidden'; end if;
  return query select email from public.member_pins;
end $$;

-- ใช้โดย Edge Function เท่านั้น (service_role): หาอีเมลกรรมการจาก PIN
create or replace function public.pin_lookup(p_pin text) returns text
language sql stable security definer set search_path = public, extensions as $$
  select m.email from public.member_pins p join public.members m on m.email = p.email
  where m.role = 'judge' and p.pin_hash = crypt(p_pin, p.pin_hash) limit 1
$$;

revoke execute on function public.set_member_pin(text,text), public.clear_member_pin(text), public.pin_status(), public.pin_lookup(text) from public, anon, authenticated;
grant  execute on function public.set_member_pin(text,text), public.clear_member_pin(text), public.pin_status() to authenticated;
grant  execute on function public.pin_lookup(text) to service_role;
