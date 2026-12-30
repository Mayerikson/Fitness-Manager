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
