"""Ataca as regras de supabase/schema.sql em um PostgreSQL temporário, como quem fala direto com o banco."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = sorted(Path("/usr/lib/postgresql").glob("*/bin"), key=lambda path: int(path.parent.name) if path.parent.name.isdigit() else 0)
BIN = FOLDERS[-1] if FOLDERS else Path(shutil.which("initdb") or "/nada/initdb").parent
AS_USER = ["runuser", "-u", "postgres", "--"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []
ANA, BIA = "11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"

# O mínimo do Supabase de que o schema depende, inclusive as permissões abertas que ele dá a tabelas e funções novas.
SUPABASE = f"""
create role anon; create role authenticated;
create schema auth;
grant usage on schema auth, public to anon, authenticated;
create table auth.users (id uuid primary key);
create table auth.mfa_factors (user_id uuid references auth.users(id) on delete cascade, status text);
create function auth.jwt() returns jsonb language sql stable as
    $$ select nullif(current_setting('request.jwt.claims', true), '')::jsonb $$;
create function auth.uid() returns uuid language sql stable as $$ select (auth.jwt() ->> 'sub')::uuid $$;
alter default privileges in schema public grant all on tables to anon, authenticated;
alter default privileges in schema public grant all on functions to anon, authenticated;
insert into auth.users values ('{ANA}'), ('{BIA}');
"""


@unittest.skipUnless((BIN / "initdb").exists() and (BIN / "psql").exists(), "PostgreSQL não instalado")
class SchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.mkdtemp(prefix="fm-pg-", dir="/tmp")
        cls.addClassCleanup(shutil.rmtree, cls.folder, ignore_errors=True)
        if AS_USER:
            shutil.chown(cls.folder, "postgres")
        cls.server("initdb", "-D", f"{cls.folder}/db", "-U", "dono", "-A", "trust", "-E", "UTF8", "--locale=C")
        cls.server("pg_ctl", "-D", f"{cls.folder}/db", "-w", "-l", f"{cls.folder}/log", "-o", f"-c listen_addresses='' -k {cls.folder}", "start")
        cls.addClassCleanup(cls.server, "pg_ctl", "-D", f"{cls.folder}/db", "-m", "immediate", "stop")
        cls.admin(SUPABASE)
        schema = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8")
        cls.admin(schema)
        cls.admin(schema)  # pode ser executado duas vezes

    @classmethod
    def server(cls, name, *options):
        subprocess.run([*AS_USER, str(BIN / name), *options], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd="/")

    @classmethod
    def psql(cls, sql):
        return subprocess.run([str(BIN / "psql"), "-h", cls.folder, "-U", "dono", "-d", "postgres", "-qAt", "-v", "ON_ERROR_STOP=1"],
                              input=sql, capture_output=True, text=True, encoding="utf-8")

    @classmethod
    def admin(cls, sql):
        result = cls.psql(sql)
        if result.returncode:
            raise AssertionError(result.stderr)
        return result.stdout.strip()

    def request(self, person, sql, *, aal="aal1"):
        """Uma chamada como a da API: papel authenticated e o token da pessoa. Sem pessoa, é quem não fez login."""
        claims = json.dumps({"sub": person, "aal": aal}) if person else ""
        role = "authenticated" if person else "anon"
        return self.psql(f"select set_config('request.jwt.claims', '{claims}', false) \\g /dev/null\nset role {role};\n{sql}")

    def ask(self, person, sql, **options):
        result = self.request(person, sql, **options)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def refused(self, person, sql, **options):
        result = self.request(person, sql, **options)
        self.assertNotEqual(result.returncode, 0, f"deveria ser recusado: {sql}")
        self.assertRegex(result.stderr, "permission denied|row-level security|login completo")

    def setUp(self):
        self.admin("truncate public.ai_usage, public.videos; truncate auth.mfa_factors;")

    def test_ai_stops_after_twenty_uses_and_each_person_has_their_own(self):
        self.assertEqual(self.ask(ANA, "select public.use_ai() from generate_series(1, 22);").split(),
                         [str(n) for n in range(19, -1, -1)] + ["-1", "-1"])
        self.assertEqual(self.ask(BIA, "select public.use_ai();"), "19")

    def test_person_cannot_reset_or_change_the_counter(self):
        self.ask(ANA, "select public.use_ai() from generate_series(1, 20);")
        for attack in ("delete from public.ai_usage;", "update public.ai_usage set uses = 1;", "truncate public.ai_usage;",
                       "update public.ai_usage set day = day - 1;",
                       f"insert into public.ai_usage values ('{ANA}', current_date + 1, 1);",
                       "insert into public.ai_usage (day, uses) values (current_date, 1) on conflict (user_id, day) do update set uses = 1;"):
            self.refused(ANA, attack)
        # Mudar o fuso da conexão não faz o dia virar.
        self.assertEqual(self.ask(ANA, "set timezone = 'Pacific/Kiritimati'; select public.use_ai();"), "-1")
        self.assertEqual(self.ask(ANA, "select uses from public.ai_usage;"), "20")

    def test_counter_is_private_and_needs_a_complete_login(self):
        self.ask(ANA, "select public.use_ai();")
        self.assertEqual(self.ask(BIA, "select count(*) from public.ai_usage;"), "0")
        self.refused(None, "select * from public.ai_usage;")
        self.refused(None, "select public.use_ai();")
        self.admin(f"insert into auth.mfa_factors values ('{ANA}', 'verified');")
        self.refused(ANA, "select public.use_ai();")
        self.assertEqual(self.ask(ANA, "select count(*) from public.ai_usage;"), "0")
        self.assertEqual(self.ask(ANA, "select public.use_ai();", aal="aal2"), "18")

    def test_counter_returns_the_next_day_and_forgets_old_days(self):
        today = "(now() at time zone 'America/Sao_Paulo')::date"
        self.admin(f"insert into public.ai_usage values ('{ANA}', {today} - 1, 20), ('{ANA}', {today} - 40, 20), ('{BIA}', {today} - 40, 3);")
        self.assertEqual(self.ask(ANA, "select public.use_ai();"), "19")
        self.assertEqual(self.admin("select user_id = '" + ANA + "', count(*) from public.ai_usage group by 1 order by 1;").split(), ["f|1", "t|2"])

    def test_every_table_is_closed_without_login_and_asks_for_the_second_step(self):
        tables = self.admin("select tablename from pg_tables where schemaname = 'public';").split()
        self.assertIn("ai_usage", tables)
        for table in tables:
            self.refused(None, f"select * from public.{table};")
            self.assertEqual(self.admin(f"select count(*) from pg_policies where tablename = '{table}' and permissive = 'RESTRICTIVE';"), "1", table)
            self.assertEqual(self.admin(f"select relrowsecurity from pg_class where oid = 'public.{table}'::regclass;"), "t", table)

    def test_ready_videos_are_read_only_for_people(self):
        self.admin("insert into public.video_catalog values ('Leandro Twin', 'Rosca', 'Bíceps', 'https://youtu.be/abc_DEF-123') on conflict do nothing;")
        self.assertEqual(self.ask(ANA, "select count(*) from public.video_catalog;"), "1")
        for attack in ("delete from public.video_catalog;", "update public.video_catalog set name = 'x';",
                       "insert into public.video_catalog values ('x', 'x', 'x', 'https://youtu.be/abc_DEF-123');"):
            self.refused(ANA, attack)
        self.refused(None, "select * from public.video_catalog;")

    def test_new_answers_are_accepted_and_checked(self):
        base = "insert into public.profiles (goal, experience, days_per_week, minutes, birth_year, diet) values "
        self.ask(ANA, base + "('recomp', 'new', 3, 60, 1986, 'improve') on conflict (user_id) do nothing;")
        self.assertIn("profiles_diet_check", self.request(BIA, base + "('general', 'new', 3, 60, 1986, 'x');").stderr)
        self.ask(ANA, "insert into public.privacy_events (kind, version) values ('terms', '2'), ('medical_ok', '2');")

    def test_videos_belong_to_one_person_and_only_accept_the_short_link(self):
        self.ask(ANA, "insert into public.videos (name, muscle, url) values ('Rosca', 'Bíceps', 'https://youtu.be/abc_DEF-123');")
        self.assertEqual(self.ask(BIA, "delete from public.videos; select count(*) from public.videos;"), "0")
        self.assertEqual(self.ask(ANA, "select count(*) from public.videos;"), "1")
        self.refused(BIA, f"insert into public.videos values ('{ANA}', 'x', 'x', 'https://youtu.be/abc_DEF-123');")
        self.assertIn("videos_url_check", self.request(ANA, "update public.videos set url = 'https://golpe.net';").stderr)


if __name__ == "__main__":
    unittest.main()
