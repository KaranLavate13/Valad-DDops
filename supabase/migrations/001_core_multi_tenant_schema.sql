-- Valad-DDops | Step 3A: Core Multi-Tenant Schema & Row Level Security
-- Covers FR01, FR31, FR32, FR33, FR35, Section 2 (Roles), and Section 8 (Audit)

create extension if not exists pgcrypto;

-- ---------------------------------------------------------------------------
-- 1. Core Tables
-- ---------------------------------------------------------------------------

create table if not exists public.organizations (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  slug text not null unique,
  org_type text not null default 'ship_manager'
    check (org_type in ('shipowner', 'ship_manager', 'shipyard', 'valad_platform')),
  base_currency text not null default 'USD',
  default_timezone text not null default 'UTC',
  job_number_prefix text not null default 'J-',
  report_header_title text,
  is_demo boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null,
  full_name text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.vessel_owners (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  name text not null,
  owner_code text not null,
  default_currency text not null default 'USD',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, owner_code)
);

create table if not exists public.organization_memberships (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  role text not null check (
    role in (
      'administrator',
      'superintendent',
      'project_engineer',
      'master_ship_staff',
      'procurement',
      'finance',
      'budget_holder',
      'shipyard_contractor',
      'surveyor_witness',
      'auditor',
      'valad_support'
    )
  ),
  scoped_owner_id uuid references public.vessel_owners(id) on delete set null,
  approval_limit_base numeric(14, 2) not null default 0,
  effective_from timestamptz not null default now(),
  expires_at timestamptz,
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, user_id, role)
);

create table if not exists public.vessels (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  owner_id uuid not null references public.vessel_owners(id) on delete restrict,
  name text not null,
  imo_number text,
  vessel_type text not null default 'oil_tanker' check (
    vessel_type in (
      'oil_tanker',
      'product_tanker',
      'chemical_tanker',
      'gas_carrier',
      'bulk_carrier',
      'container',
      'general_cargo',
      'offshore',
      'other'
    )
  ),
  flag_state text,
  class_society text,
  dwt numeric(12, 2),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, imo_number)
);

create table if not exists public.shipyards (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  name text not null,
  country text,
  location text,
  timezone text not null default 'UTC',
  contact_email text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.docking_events (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  owner_id uuid not null references public.vessel_owners(id) on delete restrict,
  vessel_id uuid not null references public.vessels(id) on delete restrict,
  docking_code text not null,
  title text not null,
  survey_scope text not null default 'Special Survey',
  appointed_yard_id uuid references public.shipyards(id) on delete set null,
  location text,
  currency text not null default 'USD',
  yard_timezone text not null default 'UTC',
  phase text not null default 'scope_spec' check (
    phase in (
      'scope_spec',
      'yard_contracting',
      'pre_dock_spares',
      'repair_sprint',
      'undocking_closeout'
    )
  ),
  status text not null default 'draft' check (
    status in (
      'draft',
      'active',
      'undocked',
      'redelivered',
      'financially_closed',
      'archived'
    )
  ),
  day_zero_date date,
  target_undocking_date date,
  target_redelivery_date date,
  expected_off_hire_days numeric(6, 2),
  actual_arrival_at timestamptz,
  actual_dock_entry_at timestamptz,
  actual_undocking_at timestamptz,
  actual_trials_at timestamptz,
  actual_redelivery_at timestamptz,
  financial_closed_at timestamptz,
  owner_authorised_budget numeric(14, 2),
  created_by uuid references auth.users(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (owner_id, docking_code)
);

create table if not exists public.audit_logs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  event_id uuid references public.docking_events(id) on delete set null,
  actor_id uuid references auth.users(id),
  actor_role text,
  entity_type text not null,
  entity_id uuid not null,
  action text not null,
  record_version integer not null default 1,
  changes jsonb not null default '{}'::jsonb,
  display_timezone text not null default 'UTC',
  created_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- 2. Performance Indexes (Multi-Tenant Scope & Lookups)
-- ---------------------------------------------------------------------------

create index if not exists idx_memberships_user_org
  on public.organization_memberships (user_id, organization_id);
create index if not exists idx_vessel_owners_org
  on public.vessel_owners (organization_id);
create index if not exists idx_vessels_org_owner
  on public.vessels (organization_id, owner_id);
create index if not exists idx_shipyards_org
  on public.shipyards (organization_id);
create index if not exists idx_docking_events_org_owner_vessel
  on public.docking_events (organization_id, owner_id, vessel_id);
create index if not exists idx_audit_logs_org_created
  on public.audit_logs (organization_id, created_at desc);

-- ---------------------------------------------------------------------------
-- 3. Automatic Timestamps & New-User Profile Sync
-- ---------------------------------------------------------------------------

create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists trg_organizations_updated_at on public.organizations;
create trigger trg_organizations_updated_at
  before update on public.organizations
  for each row execute function public.set_updated_at();

drop trigger if exists trg_profiles_updated_at on public.profiles;
create trigger trg_profiles_updated_at
  before update on public.profiles
  for each row execute function public.set_updated_at();

drop trigger if exists trg_vessel_owners_updated_at on public.vessel_owners;
create trigger trg_vessel_owners_updated_at
  before update on public.vessel_owners
  for each row execute function public.set_updated_at();

drop trigger if exists trg_memberships_updated_at on public.organization_memberships;
create trigger trg_memberships_updated_at
  before update on public.organization_memberships
  for each row execute function public.set_updated_at();

drop trigger if exists trg_vessels_updated_at on public.vessels;
create trigger trg_vessels_updated_at
  before update on public.vessels
  for each row execute function public.set_updated_at();

drop trigger if exists trg_shipyards_updated_at on public.shipyards;
create trigger trg_shipyards_updated_at
  before update on public.shipyards
  for each row execute function public.set_updated_at();

drop trigger if exists trg_docking_events_updated_at on public.docking_events;
create trigger trg_docking_events_updated_at
  before update on public.docking_events
  for each row execute function public.set_updated_at();

create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles (id, email, full_name)
  values (
    new.id,
    coalesce(new.email, ''),
    coalesce(
      new.raw_user_meta_data ->> 'full_name',
      split_part(coalesce(new.email, 'User'), '@', 1)
    )
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ---------------------------------------------------------------------------
-- 4. Multi-Tenant RLS Authorization Helper Functions (FR32)
-- ---------------------------------------------------------------------------

create or replace function public.is_org_member(target_org_id uuid)
returns boolean
language sql
security definer
stable
set search_path = public
as $$
  select exists (
    select 1
    from public.organization_memberships m
    where m.organization_id = target_org_id
      and m.user_id = auth.uid()
      and m.is_active = true
      and m.effective_from <= now()
      and (m.expires_at is null or m.expires_at > now())
  );
$$;

create or replace function public.is_org_admin(target_org_id uuid)
returns boolean
language sql
security definer
stable
set search_path = public
as $$
  select exists (
    select 1
    from public.organization_memberships m
    where m.organization_id = target_org_id
      and m.user_id = auth.uid()
      and m.role = 'administrator'
      and m.is_active = true
      and m.effective_from <= now()
      and (m.expires_at is null or m.expires_at > now())
  );
$$;

create or replace function public.is_internal_org_member(target_org_id uuid)
returns boolean
language sql
security definer
stable
set search_path = public
as $$
  select exists (
    select 1
    from public.organization_memberships m
    where m.organization_id = target_org_id
      and m.user_id = auth.uid()
      and m.role <> 'shipyard_contractor'
      and m.is_active = true
      and m.effective_from <= now()
      and (m.expires_at is null or m.expires_at > now())
  );
$$;

create or replace function public.can_access_owner(
  target_org_id uuid,
  target_owner_id uuid
)
returns boolean
language sql
security definer
stable
set search_path = public
as $$
  select exists (
    select 1
    from public.organization_memberships m
    where m.organization_id = target_org_id
      and m.user_id = auth.uid()
      and m.role <> 'shipyard_contractor'
      and m.is_active = true
      and m.effective_from <= now()
      and (m.expires_at is null or m.expires_at > now())
      and (m.scoped_owner_id is null or m.scoped_owner_id = target_owner_id)
  );
$$;

create or replace function public.can_manage_org_ops(
  target_org_id uuid,
  target_owner_id uuid
)
returns boolean
language sql
security definer
stable
set search_path = public
as $$
  select exists (
    select 1
    from public.organization_memberships m
    where m.organization_id = target_org_id
      and m.user_id = auth.uid()
      and m.role in (
        'administrator',
        'superintendent',
        'project_engineer',
        'procurement',
        'finance',
        'budget_holder'
      )
      and m.is_active = true
      and m.effective_from <= now()
      and (m.expires_at is null or m.expires_at > now())
      and (m.scoped_owner_id is null or m.scoped_owner_id = target_owner_id)
  );
$$;

-- ---------------------------------------------------------------------------
-- 5. Enable Row Level Security & Policies on Every Table
-- ---------------------------------------------------------------------------

alter table public.organizations enable row level security;
alter table public.profiles enable row level security;
alter table public.vessel_owners enable row level security;
alter table public.organization_memberships enable row level security;
alter table public.vessels enable row level security;
alter table public.shipyards enable row level security;
alter table public.docking_events enable row level security;
alter table public.audit_logs enable row level security;

-- organizations
drop policy if exists "orgs_select_members" on public.organizations;
create policy "orgs_select_members" on public.organizations
  for select using (public.is_org_member(id));

drop policy if exists "orgs_update_admins" on public.organizations;
create policy "orgs_update_admins" on public.organizations
  for update using (public.is_org_admin(id))
  with check (public.is_org_admin(id));

-- profiles
drop policy if exists "profiles_select_self_or_coworker" on public.profiles;
create policy "profiles_select_self_or_coworker" on public.profiles
  for select using (
    id = auth.uid()
    or exists (
      select 1
      from public.organization_memberships m_self
      join public.organization_memberships m_other
        on m_self.organization_id = m_other.organization_id
      where m_self.user_id = auth.uid()
        and m_other.user_id = public.profiles.id
        and m_self.is_active = true
        and m_self.role <> 'shipyard_contractor'
    )
  );

drop policy if exists "profiles_update_self" on public.profiles;
create policy "profiles_update_self" on public.profiles
  for update using (id = auth.uid())
  with check (id = auth.uid());

-- organization_memberships
drop policy if exists "memberships_select_self_or_admin" on public.organization_memberships;
create policy "memberships_select_self_or_admin" on public.organization_memberships
  for select using (
    user_id = auth.uid()
    or public.is_org_admin(organization_id)
  );

drop policy if exists "memberships_manage_admins" on public.organization_memberships;
create policy "memberships_manage_admins" on public.organization_memberships
  for all using (public.is_org_admin(organization_id))
  with check (public.is_org_admin(organization_id));

-- vessel_owners
drop policy if exists "owners_select_scoped" on public.vessel_owners;
create policy "owners_select_scoped" on public.vessel_owners
  for select using (public.can_access_owner(organization_id, id));

drop policy if exists "owners_manage_admins" on public.vessel_owners;
create policy "owners_manage_admins" on public.vessel_owners
  for all using (public.is_org_admin(organization_id))
  with check (public.is_org_admin(organization_id));

-- vessels
drop policy if exists "vessels_select_scoped" on public.vessels;
create policy "vessels_select_scoped" on public.vessels
  for select using (public.can_access_owner(organization_id, owner_id));

drop policy if exists "vessels_insert_ops" on public.vessels;
create policy "vessels_insert_ops" on public.vessels
  for insert with check (public.can_manage_org_ops(organization_id, owner_id));

drop policy if exists "vessels_update_ops" on public.vessels;
create policy "vessels_update_ops" on public.vessels
  for update using (public.can_manage_org_ops(organization_id, owner_id))
  with check (public.can_manage_org_ops(organization_id, owner_id));

drop policy if exists "vessels_delete_admins" on public.vessels;
create policy "vessels_delete_admins" on public.vessels
  for delete using (public.is_org_admin(organization_id));

-- shipyards (internal org roles only; competing yards never see each other)
drop policy if exists "shipyards_select_internal" on public.shipyards;
create policy "shipyards_select_internal" on public.shipyards
  for select using (public.is_internal_org_member(organization_id));

drop policy if exists "shipyards_manage_internal" on public.shipyards;
create policy "shipyards_manage_internal" on public.shipyards
  for all using (public.is_internal_org_member(organization_id))
  with check (public.is_internal_org_member(organization_id));

-- docking_events
drop policy if exists "events_select_scoped" on public.docking_events;
create policy "events_select_scoped" on public.docking_events
  for select using (public.can_access_owner(organization_id, owner_id));

drop policy if exists "events_insert_ops" on public.docking_events;
create policy "events_insert_ops" on public.docking_events
  for insert with check (public.can_manage_org_ops(organization_id, owner_id));

drop policy if exists "events_update_ops" on public.docking_events;
create policy "events_update_ops" on public.docking_events
  for update using (public.can_manage_org_ops(organization_id, owner_id))
  with check (public.can_manage_org_ops(organization_id, owner_id));

drop policy if exists "events_delete_admins" on public.docking_events;
create policy "events_delete_admins" on public.docking_events
  for delete using (public.is_org_admin(organization_id));

-- audit_logs (append-only: no UPDATE or DELETE policies permitted)
drop policy if exists "audit_select_internal" on public.audit_logs;
create policy "audit_select_internal" on public.audit_logs
  for select using (public.is_internal_org_member(organization_id));

drop policy if exists "audit_insert_members" on public.audit_logs;
create policy "audit_insert_members" on public.audit_logs
  for insert with check (public.is_org_member(organization_id));