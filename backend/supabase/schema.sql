-- Swim Meet Program Reader — Supabase schema
--
-- Run this in the Supabase SQL Editor *once* on a fresh project. The
-- backend Python service authenticates with the SUPABASE_SERVICE_ROLE_KEY
-- and bypasses RLS; the Lovable frontend authenticates per-user via the
-- anon key and is constrained by RLS.
--
-- Storage buckets to create separately (via Supabase Dashboard → Storage):
--   - originals     (private)
--   - highlighted   (private)

-- =============================================================
-- profiles: one row per authenticated user, mirroring Stripe state
-- =============================================================
create table if not exists public.profiles (
    user_id uuid primary key references auth.users(id) on delete cascade,
    email text not null,
    stripe_customer_id text unique,
    plan text not null default 'free' check (plan in ('free', 'monthly', 'annual')),
    plan_cap int not null default 1,
    period_start timestamptz not null default date_trunc('month', now()),
    period_end timestamptz not null default (date_trunc('month', now()) + interval '1 month'),
    created_at timestamptz not null default now()
);

-- Auto-create a profile row when a new auth user signs up.
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = public
as $$
begin
    insert into public.profiles (user_id, email)
    values (new.id, coalesce(new.email, ''));
    return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
    after insert on auth.users
    for each row execute function public.handle_new_user();

-- =============================================================
-- programs: one row per uploaded meet program PDF
-- =============================================================
create table if not exists public.programs (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    original_pdf_path text not null,
    highlighted_pdf_path text,
    extraction_json jsonb,
    status text not null default 'extracting'
        check (status in ('extracting', 'ready', 'highlighted', 'failed')),
    created_at timestamptz not null default now()
);
create index if not exists programs_user_id_idx on public.programs(user_id, created_at desc);

-- =============================================================
-- selections: persisted user picks so they can re-highlight without
-- re-extracting (e.g. tweak colors and regenerate)
-- =============================================================
create table if not exists public.selections (
    id uuid primary key default gen_random_uuid(),
    program_id uuid not null references public.programs(id) on delete cascade,
    payload jsonb not null,
    created_at timestamptz not null default now()
);
create index if not exists selections_program_id_idx on public.selections(program_id, created_at desc);

-- =============================================================
-- usage_events: source of truth for "programs used this period"
-- =============================================================
create table if not exists public.usage_events (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    program_id uuid not null references public.programs(id) on delete cascade,
    kind text not null default 'highlight' check (kind in ('highlight')),
    created_at timestamptz not null default now()
);
create index if not exists usage_events_user_period_idx on public.usage_events(user_id, created_at desc);

-- =============================================================
-- subscription_events: idempotency log for Stripe webhooks
-- =============================================================
create table if not exists public.subscription_events (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references auth.users(id) on delete cascade,
    stripe_event_id text not null unique,
    stripe_event_type text not null,
    payload jsonb not null,
    created_at timestamptz not null default now()
);

-- =============================================================
-- record_highlight_usage: atomic cap check + insert
--
-- Returns 'ok' if the row was inserted, 'cap_exceeded' if the user
-- has already hit their plan cap for the current period.
-- =============================================================
create or replace function public.record_highlight_usage(
    p_user_id uuid,
    p_program_id uuid
)
returns text
language plpgsql
security definer set search_path = public
as $$
declare
    v_cap int;
    v_period_start timestamptz;
    v_period_end timestamptz;
    v_used int;
begin
    select plan_cap, period_start, period_end
        into v_cap, v_period_start, v_period_end
        from public.profiles
        where user_id = p_user_id;

    if v_cap is null then
        v_cap := 1;
        v_period_start := date_trunc('month', now());
        v_period_end := v_period_start + interval '1 month';
    end if;

    select count(*) into v_used
        from public.usage_events
        where user_id = p_user_id
          and kind = 'highlight'
          and created_at >= v_period_start
          and created_at < v_period_end;

    if v_used >= v_cap then
        return 'cap_exceeded';
    end if;

    insert into public.usage_events (user_id, program_id, kind)
        values (p_user_id, p_program_id, 'highlight');
    return 'ok';
end;
$$;

-- =============================================================
-- RLS — users only see their own rows; service-role bypasses RLS.
-- =============================================================
alter table public.profiles            enable row level security;
alter table public.programs            enable row level security;
alter table public.selections          enable row level security;
alter table public.usage_events        enable row level security;
alter table public.subscription_events enable row level security;

drop policy if exists "self_profile_select" on public.profiles;
create policy "self_profile_select" on public.profiles
    for select using (auth.uid() = user_id);

drop policy if exists "self_profile_update" on public.profiles;
create policy "self_profile_update" on public.profiles
    for update using (auth.uid() = user_id);

drop policy if exists "own_programs_select" on public.programs;
create policy "own_programs_select" on public.programs
    for select using (auth.uid() = user_id);

drop policy if exists "own_programs_insert" on public.programs;
create policy "own_programs_insert" on public.programs
    for insert with check (auth.uid() = user_id);

drop policy if exists "own_selections_all" on public.selections;
create policy "own_selections_all" on public.selections
    for all using (
        exists (
            select 1 from public.programs p
            where p.id = selections.program_id and p.user_id = auth.uid()
        )
    );

drop policy if exists "own_usage_select" on public.usage_events;
create policy "own_usage_select" on public.usage_events
    for select using (auth.uid() = user_id);

-- subscription_events: no user-facing policies; service role only.
