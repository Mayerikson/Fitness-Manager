-- Treinos sincronizados pelo celular. Cole no SQL Editor do Supabase e execute. Pode repetir.
-- Só treinos vêm para a nuvem: peso, medidas e alimentação ficam no SQLite do PC.
create table if not exists public.workouts (
    user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
    id uuid not null,
    date date not null,
    started_at timestamptz not null,
    completed_at timestamptz not null,
    entries jsonb not null check (
        case when jsonb_typeof(entries) = 'array' then jsonb_array_length(entries) between 1 and 500 else false end
        and pg_column_size(entries) < 200000
    ),
    primary key (user_id, id)
);

-- Sem login não há acesso à tabela. Com login, cada pessoa só alcança as próprias linhas.
alter table public.workouts enable row level security;
revoke all on public.workouts from anon, authenticated;
grant select, insert, update, delete on public.workouts to authenticated;

drop policy if exists "dono acessa os proprios treinos" on public.workouts;
create policy "dono acessa os proprios treinos" on public.workouts
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

-- Ficha, registro do dia e ligação do treino com o dia da ficha.
alter table public.workouts add column if not exists plan_day text check (length(plan_day) between 1 and 40);

create table if not exists public.checkins (
    user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
    date date not null,
    feeling smallint not null check (feeling between 1 and 5),
    sleep_hours numeric(3,1) check (sleep_hours between 0 and 24),
    weight_kg numeric(4,1) check (weight_kg between 20 and 400),
    pain boolean not null default false,
    note text check (length(note) <= 500),
    primary key (user_id, date)
);

create table if not exists public.plans (
    user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
    id uuid not null,
    name text not null check (length(name) between 1 and 80),
    items jsonb not null check (
        case when jsonb_typeof(items) = 'array' then jsonb_array_length(items) between 1 and 100 else false end
        and pg_column_size(items) < 50000
    ),
    used_at timestamptz not null,
    primary key (user_id, id)
);

alter table public.checkins enable row level security;
alter table public.plans enable row level security;
revoke all on public.checkins, public.plans from anon, authenticated;
grant select, insert, update, delete on public.checkins, public.plans to authenticated;

drop policy if exists "dono acessa os proprios registros" on public.checkins;
create policy "dono acessa os proprios registros" on public.checkins
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists "dono acessa as proprias fichas" on public.plans;
create policy "dono acessa as proprias fichas" on public.plans
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

-- Perfil do primeiro acesso, medidas e início de cada ficha.
create table if not exists public.profiles (
    user_id uuid primary key default auth.uid() references auth.users(id) on delete cascade,
    sex text check (sex in ('male','female')),
    height_cm numeric(4,1) check (height_cm between 100 and 250),
    goal text not null check (goal in ('general','hypertrophy','strength','endurance')),
    experience text not null check (experience in ('new','returning','regular')),
    days_per_week smallint not null check (days_per_week between 2 and 6),
    minutes smallint not null check (minutes between 20 and 180),
    limitation boolean not null default false
);
alter table public.profiles enable row level security;
revoke all on public.profiles from anon, authenticated;
grant select, insert, update, delete on public.profiles to authenticated;
drop policy if exists "dono acessa o proprio perfil" on public.profiles;
create policy "dono acessa o proprio perfil" on public.profiles
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

alter table public.checkins add column if not exists waist_cm numeric(4,1) check (waist_cm between 40 and 250);
alter table public.checkins add column if not exists neck_cm numeric(4,1) check (neck_cm between 20 and 80);
alter table public.checkins add column if not exists hip_cm numeric(4,1) check (hip_cm between 50 and 250);
alter table public.plans add column if not exists started_at timestamptz;

-- Onde dói hoje e a biblioteca pessoal de vídeos (cada conta guarda a sua).
alter table public.checkins add column if not exists pain_areas text[] check (cardinality(pain_areas) <= 10);
alter table public.checkins add column if not exists alert boolean not null default false;

create table if not exists public.videos (
    user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
    name text not null check (length(name) between 1 and 100),
    muscle text not null check (length(muscle) between 1 and 40),
    url text not null check (url ~ '^https://youtu\.be/[A-Za-z0-9_-]{11}$'),
    primary key (user_id, name)
);
alter table public.videos enable row level security;
revoke all on public.videos from anon, authenticated;
grant select, insert, update, delete on public.videos to authenticated;
drop policy if exists "dono acessa os proprios videos" on public.videos;
create policy "dono acessa os proprios videos" on public.videos
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

-- Entrevista do primeiro acesso e atividades além da musculação (bicicleta, esteira...).
alter table public.profiles drop constraint if exists profiles_goal_check;
alter table public.profiles add constraint profiles_goal_check
    check (goal in ('general','hypertrophy','strength','endurance','fat_loss','recomp'));
alter table public.profiles add column if not exists months_off smallint not null default 0 check (months_off between 0 and 600);
alter table public.profiles add column if not exists pain_areas text[] check (cardinality(pain_areas) <= 10);
alter table public.profiles add column if not exists cardio text[] check (cardinality(cardio) <= 10);

create table if not exists public.cardio (
    user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
    id uuid not null,
    date date not null,
    kind text not null check (length(kind) between 1 and 40),
    minutes smallint not null check (minutes between 1 and 600),
    effort text not null default 'moderate' check (effort in ('light','moderate','hard')),
    primary key (user_id, id)
);
alter table public.cardio enable row level security;
revoke all on public.cardio from anon, authenticated;
grant select, insert, update, delete on public.cardio to authenticated;
drop policy if exists "dono acessa as proprias atividades" on public.cardio;
create policy "dono acessa as proprias atividades" on public.cardio
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

-- Privacidade e segurança: registro de autorizações, segunda etapa no login e exclusão da conta.
create table if not exists public.privacy_events (
    user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
    id uuid not null default gen_random_uuid(),
    kind text not null check (kind in ('data_consent','ai_consent','ai_revoked','export')),
    version text not null check (length(version) between 1 and 20),
    created_at timestamptz not null default now(),
    primary key (user_id, id)
);
alter table public.privacy_events enable row level security;
revoke all on public.privacy_events from anon, authenticated;
-- Só leitura e inclusão: a autorização é uma prova e não pode ser reescrita. A data vem do banco.
grant select on public.privacy_events to authenticated;
grant insert (id, kind, version) on public.privacy_events to authenticated;
drop policy if exists "dono le as proprias autorizacoes" on public.privacy_events;
create policy "dono le as proprias autorizacoes" on public.privacy_events
    for select to authenticated using ((select auth.uid()) = user_id);
drop policy if exists "dono registra as proprias autorizacoes" on public.privacy_events;
create policy "dono registra as proprias autorizacoes" on public.privacy_events
    for insert to authenticated with check ((select auth.uid()) = user_id);

-- Quem ligou a segunda etapa só acessa os dados depois de digitar o código, mesmo falando direto com o banco.
create schema if not exists private;
revoke all on schema private from public;
grant usage on schema private to authenticated;
create or replace function private.session_ok() returns boolean
    language sql stable security definer set search_path = ''
    as $$
        select coalesce(auth.jwt() ->> 'aal', 'aal1') = 'aal2' or not exists (
            select 1 from auth.mfa_factors where user_id = auth.uid() and status = 'verified')
    $$;
revoke all on function private.session_ok() from public;
grant execute on function private.session_ok() to authenticated;

-- Usos da IA por dia. A pessoa só lê: quem conta é a função use_ai(), abaixo.
create table if not exists public.ai_usage (
    user_id uuid not null references auth.users(id) on delete cascade,
    day date not null,
    uses smallint not null check (uses between 1 and 20),
    primary key (user_id, day)
);
alter table public.ai_usage enable row level security;
revoke all on public.ai_usage from anon, authenticated;
grant select on public.ai_usage to authenticated;
drop policy if exists "dono le o proprio uso da ia" on public.ai_usage;
create policy "dono le o proprio uso da ia" on public.ai_usage
    for select to authenticated using ((select auth.uid()) = user_id);

-- Idade, alimentação, vídeos automáticos e aceite dos avisos de saúde.
alter table public.profiles drop constraint if exists profiles_goal_check;
alter table public.profiles add constraint profiles_goal_check
    check (goal in ('general','hypertrophy','strength','endurance','fat_loss','recomp'));
alter table public.profiles add column if not exists birth_year smallint check (birth_year between 1900 and 2100);
alter table public.profiles add column if not exists diet text check (diet in ('good','improve','bad','pro'));
alter table public.profiles add column if not exists auto_videos boolean;
alter table public.privacy_events drop constraint if exists privacy_events_kind_check;
alter table public.privacy_events add constraint privacy_events_kind_check
    check (kind in ('data_consent','ai_consent','ai_revoked','export','terms','medical_ok'));

-- Vídeos prontos, iguais para todas as contas. Ninguém altera pelo app; a lista entra só pelo SQL Editor.
create table if not exists public.video_catalog (
    channel text not null check (length(channel) between 1 and 60),
    name text not null check (length(name) between 1 and 100),
    muscle text not null check (length(muscle) between 1 and 40),
    url text not null check (url ~ '^https://youtu\.be/[A-Za-z0-9_-]{11}$'),
    primary key (channel, name)
);
alter table public.video_catalog enable row level security;
revoke all on public.video_catalog from anon, authenticated;
grant select on public.video_catalog to authenticated;
drop policy if exists "quem entrou ve os videos prontos" on public.video_catalog;
create policy "quem entrou ve os videos prontos" on public.video_catalog for select to authenticated using (true);

do $$
declare name text;
begin
    foreach name in array array['workouts','checkins','plans','profiles','videos','cardio','privacy_events','ai_usage','video_catalog'] loop
        execute format('drop policy if exists "exige a segunda etapa quando ligada" on public.%I', name);
        execute format('create policy "exige a segunda etapa quando ligada" on public.%I as restrictive for all to authenticated '
                       'using ((select private.session_ok())) with check ((select private.session_ok()))', name);
    end loop;
end $$;

-- A própria pessoa exclui a conta; todas as tabelas acima são apagadas junto.
create or replace function public.delete_my_account() returns void
    language plpgsql security definer set search_path = ''
    as $$
    begin
        if auth.uid() is null or not private.session_ok() then
            raise exception 'login completo necessario' using errcode = '42501';
        end if;
        delete from auth.users where id = auth.uid();
    end $$;
revoke all on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;

-- Conta um uso da IA e devolve quantos restam hoje, ou -1 quando o limite de 20 acabou. O dia é o de São Paulo.
create or replace function public.use_ai() returns integer
    language plpgsql security definer set search_path = ''
    as $$
    declare
        today date := (now() at time zone 'America/Sao_Paulo')::date;
        total integer;
    begin
        if auth.uid() is null or not private.session_ok() then
            raise exception 'login completo necessario' using errcode = '42501';
        end if;
        delete from public.ai_usage where user_id = auth.uid() and day < today - 30;
        insert into public.ai_usage as used (user_id, day, uses) values (auth.uid(), today, 1)
            on conflict (user_id, day) do update set uses = used.uses + 1 where used.uses < 20
            returning used.uses into total;
        return coalesce(20 - total, -1);
    end $$;
revoke all on function public.use_ai() from public, anon;
grant execute on function public.use_ai() to authenticated;
