"""Piloto local de registro de séries com dados de teste."""

from pathlib import Path
import sqlite3
import sys

# O Streamlit executa este arquivo no diretório da interface.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from fitness_manager.db import APP_DIR, session
from fitness_manager.gym_import import MAX_FILE_BYTES, import_workouts
from fitness_manager.gym_pilot import (
    complete_workout, initialize_pilot, list_entries, list_workouts, save_set, summarize,
)
from fitness_manager.workouts import create_workout

EXERCISES = {
    "Supino reto com barra": "https://youtu.be/EZMYCLKuGow",
    "Remada curvada com barra, pegada pronada": "https://youtu.be/TfxJMertfsw",
    "Agachamento livre": "https://youtu.be/zgk71dUUt0Y",
}


def format_load(value):
    return "carga não informada" if value is None else f"{value:g}".replace(".", ",") + " kg"


def render_import(db_path):
    with st.expander("Importar treinos do celular"):
        with st.form("import_offline"):
            uploaded = st.file_uploader("Arquivo JSON exportado pelo Modo Academia Offline", type="json")
            submit = st.form_submit_button("Importar")
        if not submit:
            return
        if uploaded is None:
            st.warning("Selecione o arquivo JSON.")
            return
        if uploaded.size > MAX_FILE_BYTES:
            st.warning("O arquivo deve ter até 2 MB.")
            return
        try:
            ids, duplicates = import_workouts(db_path, uploaded.getvalue())
        except ValueError as exc:
            st.warning(str(exc))
        except sqlite3.Error:
            st.error("Não foi possível salvar a importação no SQLite.")
        else:
            if ids:
                st.session_state.active_workout = ids[-1]
                labels = ", ".join(f"#{workout_id}" for workout_id in ids)
                st.success(f"Treinos importados ({len(ids)}): {labels}. Já importados: {duplicates}.")
            else:
                st.info(f"Treinos já importados: {duplicates}.")


def render(db_path):
    st.set_page_config(page_title="Modo Academia · Fitness Manager", layout="centered")
    st.title("Modo Academia")
    st.caption("Piloto local. Use dados fictícios. Os vídeos abrem no YouTube.")
    render_import(db_path)
    with session(db_path) as conn:
        workouts = {row["id"]: row for row in list_workouts(conn)}
    if st.session_state.get("active_workout") not in workouts:
        st.session_state.active_workout = next(iter(workouts), None)
    if st.button("Iniciar novo treino"):
        try:
            with session(db_path) as conn:
                workout_id = create_workout(conn, "Treino piloto")
            st.session_state.active_workout = workout_id
            st.rerun()
        except sqlite3.Error:
            st.error("O treino não foi iniciado. Verifique o banco do piloto e tente de novo.")

    labels = {
        row["id"]: f"Treino #{row['id']} · {row['performed_at']}"
        + (" · Concluído" if row["completed_at"] else "")
        for row in workouts.values()
    }
    workout_id = st.selectbox("Treino", list(labels), format_func=labels.__getitem__, key="active_workout")
    if workout_id is None:
        st.info("Inicie um treino para registrar sua primeira série.")
        return

    completed = workouts[workout_id]["completed_at"] is not None
    if completed:
        st.success("Treino concluído.")
    else:
        exercise = st.selectbox("Exercício", list(EXERCISES))
        st.link_button("Ver execução no YouTube", EXERCISES[exercise])
        with st.form("register_set"):
            reps = st.number_input("Repetições", min_value=1, value=10, step=1)
            load = st.number_input("Carga total (kg)", min_value=0.0, value=0.0, step=0.5)
            save = st.form_submit_button("Salvar série", type="primary")
        if save:
            try:
                save_set(db_path, workout_id, exercise, reps, load)
            except ValueError as exc:
                st.warning(str(exc))
            except sqlite3.Error:
                st.error("A série não foi salva. Verifique o banco do piloto e tente de novo.")
            else:
                st.success("Série salva.")

    with session(db_path) as conn:
        entries = list_entries(conn, workout_id)
    if not completed and st.button("Concluir treino", disabled=not entries):
        try:
            complete_workout(db_path, workout_id)
        except ValueError as exc:
            st.warning(str(exc))
        except sqlite3.Error:
            st.error("O treino não foi concluído. Tente de novo.")
        else:
            st.rerun()

    if completed:
        st.subheader("Resumo por exercício")
        for name, item in summarize(entries).items():
            loads = ", ".join(format_load(value) for value in item["cargas"])
            st.text(f"{name} · {item['series']} série(s) · {item['repetições']} rep. · {loads}")

    st.subheader("Séries registradas")
    if not entries:
        st.info("Nenhuma série registrada neste treino.")
    for entry in reversed(entries):
        st.text(f"{entry['exercise']} · {entry['sets']} série(s) × {entry['reps']} rep. · {format_load(entry['load_kg'])}")


if __name__ == "__main__":
    try:
        pilot_db = initialize_pilot(APP_DIR / "academia-piloto" / "treinos.sqlite")
    except (OSError, RuntimeError, sqlite3.Error):
        st.error("Não foi possível abrir o banco do piloto. Verifique as permissões da pasta local.")
        st.stop()
    render(pilot_db)
