-- PitchIQ: one saved pitcher profile per user.
--
-- Run this once in your Supabase project:
--   Dashboard -> SQL Editor -> New query -> paste -> Run
-- It is safe to re-run.

create table if not exists public.pitcher_profiles (
  user_id       uuid primary key references auth.users (id) on delete cascade,
  pitcher_name  text  not null default '',
  throwing_hand text,
  arsenal       jsonb not null default '[]'::jsonb,
  strengths     text  not null default '',
  weaknesses    text  not null default '',
  preferences   text  not null default '',
  updated_at    timestamptz not null default now(),
  constraint arsenal_is_small_array check (
    jsonb_typeof(arsenal) = 'array' and pg_column_size(arsenal) < 100000
  )
);

-- Row-level security: a signed-in user can only touch their own row.
-- (The anon key ships with the app, so RLS is what actually protects data.)
alter table public.pitcher_profiles enable row level security;

drop policy if exists "Read own profile"   on public.pitcher_profiles;
drop policy if exists "Insert own profile" on public.pitcher_profiles;
drop policy if exists "Update own profile" on public.pitcher_profiles;
drop policy if exists "Delete own profile" on public.pitcher_profiles;

create policy "Read own profile" on public.pitcher_profiles
  for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "Insert own profile" on public.pitcher_profiles
  for insert to authenticated
  with check ((select auth.uid()) = user_id);

create policy "Update own profile" on public.pitcher_profiles
  for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

create policy "Delete own profile" on public.pitcher_profiles
  for delete to authenticated
  using ((select auth.uid()) = user_id);

-- Signed-in users only; the anonymous role gets no access at all.
revoke all on public.pitcher_profiles from anon;
grant select, insert, update, delete on public.pitcher_profiles to authenticated;
