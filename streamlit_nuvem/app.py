"""Painel online: mostra os treinos enviados pelo celular, depois do login."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import altair as alt
import streamlit as st
from cloud import (
    Cloud,
    CloudError,
    SignedOut,
    demo_workouts,
    describe,
    exercises,
    export_document,
    load_history,
    weekly_counts,
)

PHONE_APP = "https://mayerikson.github.io/Fitness-Manager/"
COLOR = "#168a5a"  # uma série por gráfico, legível nos temas claro e escuro


def settings():
    try:
        section = st.secrets["supabase"]
        return section["url"].strip(), section["key"].strip()
    except (KeyError, FileNotFoundError):
        return None


def forget():
    for name in ("cloud", "workouts", "demo"):
        st.session_state.pop(name, None)


def login():
    config = settings()
    if config:
        with st.form("login"):
            email = st.text_input("E-mail", autocomplete="username")
            password = st.text_input("Senha", type="password", autocomplete="current-password")
            submitted = st.form_submit_button("Entrar", type="primary")
        if submitted:
            try:
                st.session_state.cloud = Cloud(*config, email.strip(), password)
            except CloudError as exc:
                st.error(str(exc))
            else:
                st.rerun()
    else:
        st.info("O banco online ainda não foi configurado neste painel.")
    if st.button("Ver demonstração com dados fictícios"):
        st.session_state.demo = True
        st.rerun()


def dashboard(workouts, today, demo):
    if not demo:
        st.link_button("Abrir o app de treino", PHONE_APP, type="primary", width="stretch")
        st.caption("No celular, use só o app: ele registra o treino e já tem a aba Evolução.")
    if not workouts:
        st.info("Nenhum treino sincronizado ainda. Este painel só mostra a evolução. Registre e conclua um "
                "treino no app, com a mesma conta.")
        return
    recent = [w for w in workouts if w["date"] > (today - timedelta(days=28)).isoformat()]
    last = datetime.fromisoformat(max(w["date"] for w in workouts))
    first, second, third = st.columns(3)
    first.metric("Treinos em 28 dias", len(recent))
    second.metric("Séries em 28 dias", sum(len(w["entries"]) for w in recent))
    third.metric("Último treino", f"{last:%d/%m/%Y}")

    st.subheader("Evolução de carga")
    exercise = st.selectbox("Exercício", exercises(workouts))
    history = load_history(workouts, exercise)
    st.altair_chart(
        alt.Chart(alt.Data(values=history)).mark_line(color=COLOR, strokeWidth=2, point={"size": 70, "color": COLOR})
        .encode(x=alt.X("Data:T", title=None, axis=alt.Axis(format="%d/%m", grid=False, labelOverlap=True)),
                y=alt.Y("Maior carga \\(kg\\):Q", title="Maior carga do dia (kg)", scale=alt.Scale(zero=False, nice=True)),
                tooltip=[alt.Tooltip("Data:T", format="%d/%m/%Y"), alt.Tooltip("Maior carga \\(kg\\):Q", title="Maior carga (kg)"),
                         "Séries:N"]),
        width="stretch")

    st.subheader("Treinos por semana")
    st.altair_chart(
        alt.Chart(alt.Data(values=weekly_counts(workouts, today)))
        .mark_bar(color=COLOR, size=16, cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(x=alt.X("Semana:N", title="Semana iniciada em", sort=None, axis=alt.Axis(labelAngle=0, labelOverlap=True)),
                y=alt.Y("Treinos:Q", title=None, axis=alt.Axis(tickMinStep=1, format="d")),
                tooltip=[alt.Tooltip("Semana:N", title="Semana de"), "Treinos:Q"]),
        width="stretch")

    st.subheader("Histórico")
    rows = [{"Data": datetime.fromisoformat(w["date"]).date(), "Exercício": name,
             "Séries": ", ".join(describe(e) for e in w["entries"] if e["exercise"] == name)}
            for w in workouts for name in dict.fromkeys(e["exercise"] for e in w["entries"])]
    st.dataframe(rows, hide_index=True, width="stretch",
                 column_config={"Data": st.column_config.DateColumn(format="DD/MM/YYYY")})
    if not demo:
        st.download_button("Baixar treinos para o PC", export_document(workouts[:500]),
                           f"treinos-academia-{today}.json", "application/json")
        if len(workouts) > 500:
            st.caption("O arquivo leva os 500 treinos mais recentes.")


st.set_page_config(page_title="Evolução · Fitness Manager", layout="centered")
st.title("Minha evolução")
demo = bool(st.session_state.get("demo"))
if not demo and "cloud" not in st.session_state:
    login()
    st.stop()

today = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
left, right = st.columns([3, 1])
if demo:
    left.warning("Demonstração: todos os dados são fictícios.")
    loaded = demo_workouts(today)
else:
    left.caption(f"Conectado como {st.session_state.cloud.email}")
    if left.button("Atualizar"):
        st.session_state.pop("workouts", None)
if right.button("Sair", width="stretch"):
    if not demo:
        st.session_state.cloud.sign_out()
    forget()
    st.rerun()
if not demo:
    try:
        if "workouts" not in st.session_state:
            st.session_state.workouts = st.session_state.cloud.workouts()
        loaded = st.session_state.workouts
    except SignedOut as exc:
        forget()
        st.warning(str(exc))
        login()
        st.stop()
    except CloudError as exc:
        st.error(str(exc))
        st.stop()
dashboard(loaded, today, demo)
