const exercises = [
    "Supino reto com barra",
    "Remada curvada com barra, pegada pronada",
    "Agachamento livre",
];

const field = (id) => document.getElementById(id);
const historySelect = field("history");
const formatNumber = new Intl.NumberFormat("pt-BR", {maximumFractionDigits: 2});
let activeId;
let busy = false;

const database = new Promise((resolve, reject) => {
    const request = indexedDB.open(`fitness-manager-academia:${location.pathname.replace(/index\.html$/, "")}`, 1);
    request.onupgradeneeded = () => request.result.createObjectStore("workouts", {keyPath: "id"});
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
});

function requestResult(request) {
    return new Promise((resolve, reject) => {
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
    });
}

async function readWorkouts() {
    const db = await database;
    const store = db.transaction("workouts").objectStore("workouts");
    return requestResult(store.getAll());
}

async function updateWorkout(id, change) {
    const db = await database;
    return new Promise((resolve, reject) => {
        const transaction = db.transaction("workouts", "readwrite");
        const store = transaction.objectStore("workouts");
        let failure;
        transaction.oncomplete = resolve;
        transaction.onabort = () => reject(failure || transaction.error);
        const request = store.get(id);
        request.onsuccess = () => {
            try {
                store.put(change(request.result));
            } catch (error) {
                failure = error;
                transaction.abort();
            }
        };
    });
}

function notice(message) {
    field("notice").hidden = false;
    field("notice").textContent = message;
}

function render(workouts) {
    workouts.sort((first, second) => second.createdAt.localeCompare(first.createdAt));
    const workout = workouts.find((item) => item.id === activeId) || workouts[0];
    field("export").disabled = !workouts.some((item) => item.completedAt);
    field("workout").hidden = !workout;
    if (!workout) return;

    activeId = workout.id;
    historySelect.replaceChildren(...workouts.map((item) => {
        const time = new Date(item.createdAt).toLocaleString("pt-BR", {dateStyle: "short", timeStyle: "short"});
        return new Option(`${time} · ${item.completedAt ? "Concluído" : "Em aberto"}`, item.id);
    }));
    historySelect.value = activeId;
    field("title").textContent = workout.completedAt ? "Treino concluído" : "Treino em aberto";
    field("set-form").hidden = Boolean(workout.completedAt);
    field("finish").hidden = Boolean(workout.completedAt);
    field("export-one").hidden = !workout.completedAt;
    field("finish").disabled = !workout.entries.length;
    field("empty").hidden = Boolean(workout.entries.length);
    field("entries").replaceChildren(...workout.entries.slice().reverse().map((entry) => {
        const line = document.createElement("li");
        line.textContent = `${entry.exercise} · ${entry.reps} rep. · ${formatNumber.format(entry.loadKg)} kg`;
        return line;
    }));
}

async function run(action) {
    if (busy) return;
    busy = true;
    try {
        await action();
        render(await readWorkouts());
    } catch (error) {
        notice(error instanceof GymError ? error.message :
            "Não foi possível acessar ou salvar os treinos neste navegador. Verifique o armazenamento do aparelho.");
    } finally {
        busy = false;
    }
}

class GymError extends Error {}

function localDate(now) {
    return [now.getFullYear(), now.getMonth() + 1, now.getDate()]
        .map((value) => String(value).padStart(2, "0")).join("-");
}

field("exercise").replaceChildren(...exercises.map((name) => new Option(name, name)));
field("new").onclick = () => run(async () => {
    const now = new Date();
    const id = crypto.randomUUID();
    await updateWorkout(id, () => ({id, date: localDate(now), createdAt: now.toISOString(),
        completedAt: null, entries: []}));
    activeId = id;
    notice("Novo treino aberto.");
});

historySelect.onchange = () => {
    activeId = historySelect.value;
    run(async () => { field("notice").hidden = true; });
};

function editOpenWorkout(workout) {
    if (!workout || workout.completedAt) throw new GymError("Este treino já foi concluído.");
    return workout;
}

field("set-form").onsubmit = (event) => {
    event.preventDefault();
    run(async () => {
        const reps = field("reps").valueAsNumber;
        const load = field("load").value.trim();
        if (!Number.isInteger(reps) || reps < 1 || reps > 999 ||
            !/^\d{1,4}(?:[.,]\d{1,2})?$/.test(load)) {
            throw new GymError("Informe de 1 a 999 repetições e uma carga entre 0 e 9999 kg.");
        }
        const loadKg = Number(load.replace(",", "."));
        if (loadKg > 9999) throw new GymError("A carga máxima é 9999 kg.");
        const exercise = field("exercise").value;
        await updateWorkout(activeId, (record) => {
            const workout = editOpenWorkout(record);
            if (workout.entries.length >= 500) throw new GymError("Este treino atingiu 500 séries.");
            workout.entries.push({exercise, reps, loadKg});
            return workout;
        });
        notice("Série salva neste aparelho.");
    });
};

field("finish").onclick = () => run(async () => {
    await updateWorkout(activeId, (record) => {
        const workout = editOpenWorkout(record);
        if (!workout.entries.length) throw new GymError("Registre pelo menos uma série.");
        workout.completedAt = new Date().toISOString();
        return workout;
    });
    notice("Treino concluído neste aparelho.");
});

async function exportWorkouts(id) {
    const workouts = (await readWorkouts()).filter((item) => item.completedAt && (!id || item.id === id))
        .map(({id, date, completedAt, entries}) => ({id, date, completedAt, entries}));
    if (!workouts.length) throw new GymError("Conclua um treino antes de exportar.");
    const data = new Blob([JSON.stringify({format: "fitness-manager-academia", version: 1, workouts})],
        {type: "application/json"});
    if (workouts.length > 500 || data.size > 2 * 1024 * 1024) {
        throw new GymError("O histórico excede o limite do arquivo. Use Exportar este treino.");
    }
    const link = document.createElement("a");
    link.href = URL.createObjectURL(data);
    link.download = id ? `treino-${id}.json` : `treinos-academia-${localDate(new Date())}.json`;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
    notice("Arquivo gerado. Use Importar treinos do celular no PC.");
}

field("export").onclick = () => run(() => exportWorkouts());
field("export-one").onclick = () => run(() => exportWorkouts(activeId));
window.addEventListener("focus", () => run(async () => {}));
run(async () => {});

async function enableOffline() {
    const status = field("offline");
    try {
        if (!("serviceWorker" in navigator)) throw new Error("Service worker indisponível");
        const registration = await navigator.serviceWorker.register("./sw.js");
        const showStatus = () => {
            if (navigator.serviceWorker.controller) status.textContent = "Disponível offline";
        };
        navigator.serviceWorker.addEventListener("controllerchange", showStatus);
        showStatus();
        const worker = registration.installing;
        worker?.addEventListener("statechange", () => {
            if (worker.state === "redundant" && !navigator.serviceWorker.controller) {
                status.textContent = "O offline não foi preparado. Reabra esta página com internet.";
            }
        });
    } catch {
        status.textContent = "Para preparar o modo offline, abra o endereço HTTPS do app.";
    }
}

enableOffline();
