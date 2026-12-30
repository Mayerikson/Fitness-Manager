"""Modo Academia no PC: usa o mesmo SQLite da CLI e do Telegram."""

from pathlib import Path
import sqlite3
import sys

# O Streamlit executa este arquivo no diretório da interface.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from fitness_manager.contracts import MAX_LOAD_KG, MAX_REPS
from fitness_manager.db import initialize, session
from fitness_manager.gym_import import MAX_FILE_BYTES, import_workouts
from fitness_manager.gym_pilot import (
    complete_workout, known_exercises, list_entries, list_workouts, save_set, summarize,
)
from fitness_manager.workouts import create_workout
from fitness_manager.training_recommendations import save_suggestion, suggest_training

EXERCISES = {
    "Supino reto com barra": "https://youtu.be/EZMYCLKuGow",
    "Remada curvada com barra, pegada pronada": "https://youtu.be/TfxJMertfsw",
    "Agachamento livre": "https://youtu.be/zgk71dUUt0Y",
}


OTHER = "Outro exercício…"
STATUS_LABELS = {
    "CONSERVATIVE_RETURN": "Retorno conservador",
    "NEEDS_BASELINE": "Estabelecer referência",
    "PROGRESSION_CANDIDATE": "Pode testar uma progressão",
    "MAINTAIN_AND_OBSERVE": "Manter e observar",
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
            ids, duplicates, rejected = import_workouts(db_path, uploaded.getvalue())
        except ValueError as exc:
            st.warning(str(exc))
        except sqlite3.Error:
            st.error("Não foi possível salvar a importação no SQLite.")
        else:
            if ids:
                st.session_state.active_workout = ids[-1]
                labels = ", ".join(f"#{workout_id}" for workout_id in ids)
                st.success(f"Treinos importados ({len(ids)}): {labels}. Já importados: {duplicates}.")
            elif duplicates:
                st.info(f"Treinos já importados: {duplicates}.")
            if rejected:
                st.warning("Estes treinos não foram importados:\n\n" + "\n".join(f"- {item}" for item in rejected))


def render(db_path):
    st.set_page_config(page_title="Modo Academia · Fitness Manager", layout="centered")
    st.title("Modo Academia")
    st.caption("Os treinos ficam no banco local do Fitness Manager, junto com os da CLI e do Telegram. Os vídeos abrem no YouTube.")
    render_import(db_path)
    with session(db_path) as conn:
        workouts = {row["id"]: row for row in list_workouts(conn)}
        logged = known_exercises(conn)
    if st.session_state.get("active_workout") not in workouts:
        st.session_state.active_workout = next(iter(workouts), None)
    if st.button("Iniciar novo treino"):
        try:
            with session(db_path) as conn:
                workout_id = create_workout(conn, "Academia")
            st.session_state.active_workout = workout_id
            st.rerun()
        except sqlite3.Error:
            st.error("O treino não foi iniciado. Verifique o banco local e tente de novo.")

    labels = {
        row["id"]: f"Treino #{row['id']} · {row['performed_at']} · {row['session_name']}"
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
        known = {name.casefold() for name in EXERCISES}
        options = [*EXERCISES, *(name for name in logged if name.casefold() not in known), OTHER]
        exercise = st.selectbox("Exercício", options)
        if exercise == OTHER:
            exercise = st.text_input("Nome do exercício", max_chars=100).strip()
            if not exercise:
                st.info("Digite o nome do exercício para registrar séries.")
        if exercise in EXERCISES:
            st.link_button("Ver execução no YouTube", EXERCISES[exercise])

        with st.expander("Recomendação personalizada", expanded=True):
            training_status = st.selectbox(
                "Seu momento de treino",
                ["new", "returning", "regular"],
                format_func={"new": "Começando agora", "returning": "Voltando após uma pausa",
                             "regular": "Treinando regularmente"}.__getitem__,
            )
            days_off = None
            if training_status == "returning":
                days_off = st.number_input("Dias sem treinar", min_value=1, max_value=3650, value=30, step=1)
            goal = st.selectbox("Objetivo principal", ["general", "hypertrophy", "strength", "endurance"],
                                format_func={"general": "Condicionamento geral", "hypertrophy": "Hipertrofia",
                                             "strength": "Força", "endurance": "Resistência"}.__getitem__)
            pain_or_symptoms = st.checkbox("Estou com dor ou algum sintoma que afeta o treino")
            suggestion_context = (exercise, training_status, goal, int(days_off) if days_off is not None else None,
                                  pain_or_symptoms)
            if st.button("Calcular sugestão", key="suggest_training", disabled=not exercise):
                with session(db_path) as conn:
                    suggestion = suggest_training(
                        conn, exercise=exercise, training_status=training_status, goal=goal,
                        days_off=int(days_off) if days_off is not None else None,
                        pain_or_symptoms=pain_or_symptoms,
                    )
                st.session_state.training_suggestion = suggestion
                st.session_state.training_suggestion_context = suggestion_context
            suggestion = st.session_state.get("training_suggestion")
            if suggestion and st.session_state.get("training_suggestion_context") == suggestion_context:
                if suggestion["status"] == "BLOCKED":
                    st.warning(suggestion["reason"])
                else:
                    st.write(f"**{STATUS_LABELS[suggestion['status']]}**")
                    st.write(f"Séries: {suggestion['plan']['sets']} · Repetições: {suggestion['plan']['reps']}")
                    st.write(f"Esforço: {suggestion['plan']['intensity']}")
                    st.write(suggestion["plan"]["load_selection"])
                    st.caption(suggestion["plan"]["progression"])
                    st.caption(suggestion["disclaimer"])
                    if st.button("Salvar como proposta para revisão", key="save_training_suggestion"):
                        with session(db_path) as conn:
                            decision_id = save_suggestion(conn, suggestion)
                        st.success(f"Proposta registrada para revisão (decisão #{decision_id}).")

        with st.form("register_set"):
            reps = st.number_input("Repetições", min_value=1, max_value=MAX_REPS, value=10, step=1)
            load = st.number_input("Carga total (kg)", min_value=0.0, max_value=float(MAX_LOAD_KG), value=0.0, step=0.5)
            rir = st.number_input("Repetições em reserva (RIR)", min_value=0.0, max_value=10.0, value=None, step=0.5,
                                  placeholder="Deixe vazio se não souber",
                                  help="Quantas repetições você ainda conseguiria fazer.")
            save = st.form_submit_button("Salvar série", type="primary", disabled=not exercise)
        if save:
            try:
                save_set(db_path, workout_id, exercise, reps, load, rir=rir)
            except ValueError as exc:
                st.warning(str(exc))
            except sqlite3.Error:
                st.error("A série não foi salva. Verifique o banco local e tente de novo.")
            else:
                st.success("Série salva.")

    with session(db_path) as conn:
        entries = list_entries(conn, workout_id, include_rir=True)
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
        st.text(f"{entry['exercise']} · {entry['sets']} série(s) × {entry['reps']} rep. · {format_load(entry['load_kg'])} · RIR {entry['rir'] if entry['rir'] is not None else 'n/d'}")


if __name__ == "__main__":
    try:
        database = initialize()
    except (OSError, RuntimeError, sqlite3.Error):
        st.error("Não foi possível abrir o banco local. Verifique as permissões da pasta local.")
        st.stop()
    render(database)
