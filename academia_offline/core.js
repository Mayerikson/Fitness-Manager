// Regras puras do Modo Academia Offline: sem DOM nem armazenamento, testáveis no Node.
// Os limites repetem fitness_manager/contracts.py; tests/test_offline_app.py compara os dois.
const LIMITS = {maxReps: 300, maxLoadKg: 1000, maxRir: 10, maxEntries: 500, maxExerciseChars: 100};

const DEFAULT_EXERCISES = [
    "Supino reto com barra",
    "Remada curvada com barra, pegada pronada",
    "Agachamento livre",
];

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
    module.exports = {LIMITS, DEFAULT_EXERCISES, GymError, parseSet, addExercise, previousSets,
        repeatLast, exportable, pendingExport, exportDocument, formatClock,
        needsSync, toCloud, fromCloud, isPublicKey};
}
