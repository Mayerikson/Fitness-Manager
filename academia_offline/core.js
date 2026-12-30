// Regras puras do Modo Academia Offline: sem DOM nem armazenamento, testáveis no Node.
// Os limites repetem fitness_manager/contracts.py; tests/test_offline_app.py compara os dois.
const LIMITS = {maxReps: 300, maxLoadKg: 1000, maxRir: 10, maxEntries: 500, maxExerciseChars: 100};

// Vídeos já usados em ui_streamlit/app.py; tests/test_offline_app.py compara as duas listas.
const VIDEOS = {
    "Supino reto com barra": "https://youtu.be/EZMYCLKuGow",
    "Remada curvada com barra, pegada pronada": "https://youtu.be/TfxJMertfsw",
    "Agachamento livre": "https://youtu.be/zgk71dUUt0Y",
};
const DEFAULT_EXERCISES = Object.keys(VIDEOS);

class GymError extends Error {}

function parseSet({exercise, reps, load, rir}) {
    if (!exercise) throw new GymError("Escolha ou adicione um exercício.");
    if (!Number.isInteger(reps) || reps < 1 || reps > LIMITS.maxReps) {
        throw new GymError(`Informe de 1 a ${LIMITS.maxReps} repetições.`);
    }
    const text = String(load).trim();
    const loadKg = Number(text.replace(",", "."));
    if (!/^\d{1,4}(?:[.,]\d{1,2})?$/.test(text) || loadKg > LIMITS.maxLoadKg) {
        throw new GymError(`Informe uma carga entre 0 e ${LIMITS.maxLoadKg} kg, com até duas casas decimais.`);
    }
    const entry = {exercise, reps, loadKg};
    if (rir !== "" && rir !== undefined && rir !== null) entry.rir = Number(rir);
    return entry;
}

function addExercise(catalog, rawName) {
    const name = rawName.trim().replace(/\s+/g, " ");
    if (!name) throw new GymError("Digite o nome do exercício.");
    if (name.length > LIMITS.maxExerciseChars) {
        throw new GymError(`Use até ${LIMITS.maxExerciseChars} caracteres no nome.`);
    }
    const existing = catalog.find((item) => item.toLocaleLowerCase("pt-BR") === name.toLocaleLowerCase("pt-BR"));
    return existing ? {name: existing, catalog} : {name, catalog: [...catalog, name]};
}

// Séries do exercício no treino concluído mais recente, fora o treino atual.
function previousSets(workouts, exercise, currentId) {
    const previous = workouts
        .filter((item) => item.id !== currentId && item.completedAt &&
            item.entries.some((entry) => entry.exercise === exercise))
        .sort((first, second) => second.createdAt.localeCompare(first.createdAt))[0];
    return previous && {date: previous.date,
        entries: previous.entries.filter((entry) => entry.exercise === exercise)};
}

// Repete exercício, repetições e carga. O RIR muda a cada série, então não é copiado.
function repeatLast(entries) {
    const last = entries.at(-1);
    if (!last) throw new GymError("Registre uma série antes de repetir.");
    return {exercise: last.exercise, reps: last.reps, loadKg: last.loadKg};
}

const exportable = (workouts, id) => workouts.filter((item) => item.completedAt && (!id || item.id === id));
const pendingExport = (workouts) => workouts.filter((item) => item.completedAt && !item.exportedAt && !item.syncedAt).length;

function exportDocument(workouts) {
    return {format: "fitness-manager-academia", version: 2,
        workouts: workouts.map(({id, date, completedAt, entries}) => ({id, date, completedAt, entries}))};
}

const GOALS = {
    general: {sets: "2", reps: "8-12"},
    hypertrophy: {sets: "2-3", reps: "8-12"},
    strength: {sets: "2-3", reps: "5-8"},
    endurance: {sets: "2", reps: "12-15"},
};

// Mesmas regras de fitness_manager/training_recommendations.py, com o histórico do celular.
function suggestTraining(workouts, {exercise, status, goal, pain, today}) {
    if (pain) {
        return {status: "BLOCKED", title: "Sem sugestão hoje",
            text: "Você informou dor ou sintoma. Não aumente a carga e procure avaliação profissional."};
    }
    const sessions = workouts
        .filter((item) => item.completedAt && item.entries.some((entry) => entry.exercise === exercise))
        .sort((a, b) => b.date.localeCompare(a.date) || b.createdAt.localeCompare(a.createdAt))
        .map((item) => ({date: item.date, entries: item.entries.filter((entry) => entry.exercise === exercise)}));
    const gap = sessions.length ? (Date.parse(today) - Date.parse(sessions[0].date)) / 86400000 : null;
    if (status === "returning" || (status === "regular" && gap !== null && gap >= 28)) {
        return {status: "CONSERVATIVE_RETURN", title: "Volte com calma",
            text: "Faça 1-2 séries de 8-12 repetições, deixando 4 ou mais em reserva. " +
                "Não use a carga antiga direto: aqueça aos poucos e escolha um peso confortável."};
    }
    if (status === "new" || !sessions.length) {
        return {status: "NEEDS_BASELINE", title: "Descubra sua carga inicial",
            text: "Faça 1-2 séries de 8-12 repetições, deixando 4-5 em reserva. " +
                "Aqueça e escolha um peso leve, que permita boa técnica do início ao fim."};
    }
    const range = GOALS[goal];
    const top = Number(range.reps.split("-")[1]);
    const recent = sessions.slice(0, 2).flatMap((item) => item.entries);
    const ready = sessions.length >= 2 && new Set(recent.map((entry) => entry.loadKg)).size === 1 &&
        recent.every((entry) => entry.rir !== undefined && entry.rir >= 3 && entry.reps >= top);
    const plan = `Faça ${range.sets} séries de ${range.reps} repetições, deixando 2-4 em reserva. `;
    const load = `${String(sessions[0].entries.at(-1).loadKg).replace(".", ",")} kg`;
    return ready ? {status: "PROGRESSION_CANDIDATE", title: "Pode testar um pouco mais de carga",
        text: `${plan}Sua última carga foi ${load}: teste o menor aumento disponível. Se a técnica piorar, volte.`} :
        {status: "MAINTAIN_AND_OBSERVE", title: "Mantenha a carga",
            text: `${plan}Continue com ${load}. Para sugerir aumento, preciso de dois treinos com a mesma carga, ` +
                `${top} repetições e 3 ou mais em reserva (RIR) em todas as séries.`};
}

function exercisesByUse(workouts) {
    const counts = new Map();
    for (const workout of workouts) {
        for (const name of new Set(workout.entries.map((entry) => entry.exercise))) counts.set(name, (counts.get(name) || 0) + 1);
    }
    return [...counts.keys()].sort((a, b) => counts.get(b) - counts.get(a) || a.localeCompare(b, "pt-BR"));
}

// Maior carga do exercício em cada dia, com as séries que a explicam.
function loadHistory(workouts, exercise, describe) {
    const days = new Map();
    for (const {date, entries} of workouts) {
        const matching = entries.filter((entry) => entry.exercise === exercise);
        if (matching.length) days.set(date, [...(days.get(date) || []), ...matching]);
    }
    return [...days].sort(([a], [b]) => a.localeCompare(b)).map(([date, entries]) =>
        ({date, load: Math.max(...entries.map((entry) => entry.loadKg)), sets: entries.map(describe).join(", ")}));
}

// Treinos por semana, de segunda a domingo, incluindo semanas sem treino.
function weeklyCounts(workouts, today, weeks = 8) {
    const monday = (date) => {
        const day = new Date(`${date}T00:00:00Z`);
        return day.getTime() - (day.getUTCDay() + 6) % 7 * 86400000;
    };
    const starts = Array.from({length: weeks}, (_, index) => monday(today) - (weeks - 1 - index) * 7 * 86400000);
    return starts.map((start) => ({week: new Date(start).toISOString().slice(0, 10),
        count: workouts.filter((item) => monday(item.date) === start).length}));
}

const needsSync = (workout) => Boolean(workout.completedAt && !workout.syncedAt);

const toCloud = ({id, date, createdAt, completedAt, entries}) =>
    ({id, date, started_at: createdAt, completed_at: completedAt, entries});

function fromCloud(row) {
    const completedAt = new Date(row.completed_at).toISOString();
    return {id: row.id, date: row.date, createdAt: new Date(row.started_at).toISOString(), completedAt,
        firstCompletedAt: completedAt, syncedAt: new Date().toISOString(), entries: row.entries};
}

// Recusa a chave secreta nova (sb_secret_) e a antiga (JWT com papel service_role).
function isPublicKey(key) {
    if (key.startsWith("sb_secret_")) return false;
    try {
        return JSON.parse(atob(key.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))).role !== "service_role";
    } catch {
        return true;
    }
}

function formatClock(milliseconds) {
    const seconds = Math.max(0, Math.ceil(milliseconds / 1000));
    return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

if (typeof module !== "undefined") {
    module.exports = {LIMITS, VIDEOS, DEFAULT_EXERCISES, suggestTraining, GymError, parseSet, addExercise, previousSets,
        repeatLast, exportable, pendingExport, exportDocument, formatClock,
        needsSync, exercisesByUse, loadHistory, weeklyCounts, toCloud, fromCloud, isPublicKey};
}
