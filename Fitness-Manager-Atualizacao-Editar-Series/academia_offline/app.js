const exercises = [
    "Supino reto com barra",
    "Remada curvada com barra, pegada pronada",
    "Agachamento livre",
];

const field = (id) => document.getElementById(id);
const historySelect = field("history");
const formatNumber = new Intl.NumberFormat("pt-BR", {maximumFractionDigits: 2});
let activeId;
let editing;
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

function setEditing(target) {
    editing = target;
    field("edit-title").hidden = !target;
    field("cancel-edit").hidden = !target;
    field("save-set").textContent = target ? "Salvar alterações" : "Salvar série";
    if (!target) field("set-form").reset();
}

function entryLine(workout, entry, index) {
    const line = document.createElement("li");
    const details = document.createElement("span");
    details.textContent = `${entry.exercise} · ${entry.reps} rep. · ${formatNumber.format(entry.loadKg)} kg`;
    line.append(details);
    if (workout.completedAt) return line;

    const target = {workoutId: workout.id, index, entries: workout.entries};
    const actions = document.createElement("div");
    actions.className = "entry-actions";
    const edit = document.createElement("button");
    edit.type = "button";
    edit.className = "secondary";
    edit.textContent = "Editar";
    edit.setAttribute("aria-label", `Editar série ${index + 1} de ${entry.exercise}`);
    edit.onclick = () => {
        if (busy) return;
        setEditing(target);
        field("exercise").value = entry.exercise;
        field("reps").value = entry.reps;
        field("load").value = String(entry.loadKg).replace(".", ",");
        field("exercise").focus();
    };

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "danger";
    remove.textContent = "Excluir";
    remove.setAttribute("aria-label", `Excluir série ${index + 1} de ${entry.exercise}`);
    remove.onclick = () => run(async () => {
        if (!window.confirm(`Excluir esta série? ${details.textContent}`)) return;
        await changeSeries(target, (entries) => entries.splice(index, 1));
        if (editing) setEditing(null);
        notice("Série excluída.");
        historySelect.focus();
    });
    actions.append(edit, remove);
    line.append(actions);
    return line;
}

function render(workouts) {
    workouts.sort((first, second) => second.createdAt.localeCompare(first.createdAt));
    const workout = workouts.find((item) => item.id === activeId) || workouts[0];
    field("export").disabled = !workouts.some((item) => item.completedAt);
    field("workout").hidden = !workout;
    if (!workout) return;

    if (editing && (editing.workoutId !== workout.id || workout.completedAt)) setEditing(null);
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
    const lines = workout.entries.map((entry, index) => entryLine(workout, entry, index));
    field("entries").replaceChildren(...lines.reverse());
}

async function run(action) {
    if (busy) return;
    busy = true;
    try {
        await action();
        render(await readWorkouts());
    } catch (error) {
        if (error instanceof StaleSeriesError) {
            setEditing(null);
            render(await readWorkouts());
        }
        notice(error instanceof GymError ? error.message :
            "Não foi possível acessar ou salvar os treinos neste navegador. Verifique o armazenamento do aparelho.");
    } finally {
        busy = false;
    }
}

class GymError extends Error {}
class StaleSeriesError extends GymError {}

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

function changeSeries(target, change) {
    return updateWorkout(target.workoutId, (record) => {
        const workout = editOpenWorkout(record);
        if (JSON.stringify(workout.entries) !== JSON.stringify(target.entries)) {
            throw new StaleSeriesError("As séries mudaram em outra aba. Selecione a série novamente.");
        }
        change(workout.entries);
        return workout;
    });
}

field("cancel-edit").onclick = () => {
    if (busy) return;
    setEditing(null);
    field("exercise").focus();
};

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
        const entry = {exercise, reps, loadKg};
        if (editing) {
            const target = editing;
            await changeSeries(target, (entries) => { entries[target.index] = entry; });
            setEditing(null);
            notice("Série atualizada.");
            return;
        }
        await updateWorkout(activeId, (record) => {
            const workout = editOpenWorkout(record);
            if (workout.entries.length >= 500) throw new GymError("Este treino atingiu 500 séries.");
            workout.entries.push(entry);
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
