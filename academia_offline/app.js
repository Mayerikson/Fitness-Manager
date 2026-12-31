/* global evolution, VIDEOS, suggestTraining, DEFAULT_EXERCISES, GymError, LIMITS, addExercise, exportDocument, exportable, formatClock,
   cloud, needsSync, parseSet, pendingExport, previousSets, repeatLast */

const field = (id) => document.getElementById(id);
const historySelect = field("history");
const formatNumber = new Intl.NumberFormat("pt-BR", {maximumFractionDigits: 2});
let activeId;
let editing;
let shown = [];
let refillForm = true;

// Preferências pequenas. Se o navegador bloquear o armazenamento, valem só nesta abertura.
const preferences = {catalog: DEFAULT_EXERCISES, rest: "90", status: "new", goal: "general"};
const preferencesKey = `fitness-manager-academia:${location.pathname.replace(/index\.html$/, "")}:preferencias`;
try {
    const saved = JSON.parse(localStorage.getItem(preferencesKey)) || {};
    if (Array.isArray(saved.catalog)) preferences.catalog = saved.catalog.filter((item) => typeof item === "string");
    for (const name of ["rest", "status", "goal"]) {
        if (typeof saved[name] === "string") preferences[name] = saved[name];
    }
} catch { /* usa os valores padrão */ }

function savePreferences() {
    try {
        localStorage.setItem(preferencesKey, JSON.stringify(preferences));
    } catch { /* os treinos ficam no IndexedDB e não dependem disto */ }
}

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
    field("repeat").disabled = Boolean(target);
    field("rir").value = "";
    if (!target) refillForm = true;
}

const describe = (entry) => `${entry.reps} × ${formatNumber.format(entry.loadKg)} kg` +
    (entry.rir === undefined ? "" : ` · RIR ${formatNumber.format(entry.rir)}`);

function showCatalog(selected) {
    // Ao editar, o exercício da série pode já ter saído da lista.
    const names = !selected || preferences.catalog.includes(selected) ?
        preferences.catalog : [...preferences.catalog, selected];
    const current = selected || field("exercise").value;
    field("exercise").replaceChildren(...names.map((name) => new Option(name, name)));
    if (names.includes(current)) field("exercise").value = current;
    field("remove-exercise").disabled = !names.length;
}

function showTip() {
    const exercise = field("exercise").value;
    const tip = suggestTraining(shown.filter((item) => item.id !== activeId), {exercise,
        status: field("training-status").value, goal: field("goal").value, pain: field("pain").checked,
        today: localDate(new Date())});
    field("tip").hidden = !exercise;
    field("tip-title").textContent = tip.title;
    field("tip-text").textContent = tip.text;
}

function showPrevious() {
    const video = VIDEOS[field("exercise").value];
    field("video").hidden = !video;
    if (video) field("video").href = video;
    showTip();
    const previous = previousSets(shown, field("exercise").value, activeId);
    field("previous").hidden = !previous;
    if (!previous) return;
    const day = previous.date.split("-").reverse().slice(0, 2).join("/");
    field("previous").textContent = `Último treino (${day}): ${previous.entries.map(describe).join(", ")}`;
}

// Preenche com a última série deste exercício: a do treino atual ou a do treino anterior.
function suggestValues() {
    const exercise = field("exercise").value;
    const current = shown.find((item) => item.id === activeId);
    const last = current?.entries.findLast((entry) => entry.exercise === exercise) ||
        previousSets(shown, exercise, activeId)?.entries.at(-1);
    field("reps").value = last ? last.reps : 10;
    field("load").value = last ? String(last.loadKg).replace(".", ",") : "0";
    refillForm = false;
    showPrevious();
}

function entryLine(workout, entry, index) {
    const line = document.createElement("li");
    const details = document.createElement("span");
    details.textContent = `${entry.exercise} · ${describe(entry)}`;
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
        showCatalog(entry.exercise);
        showPrevious();
        field("rir").value = entry.rir === undefined ? "" : String(entry.rir);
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
    shown = workouts;
    evolution.render(workouts, localDate(new Date()), describe);
    const workout = workouts.find((item) => item.id === activeId) || workouts[0];
    const pending = pendingExport(workouts);
    field("backup").hidden = !pending;
    field("backup").textContent = `${pending} treino(s) concluído(s) ainda sem cópia. Exporte para não perder ` +
        "os registros se os dados do navegador forem apagados.";
    field("export").disabled = !workouts.some((item) => item.completedAt);
    field("workout").hidden = !workout;
    field("welcome").hidden = Boolean(workout);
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
    field("catalog").hidden = Boolean(workout.completedAt);
    field("finish").hidden = Boolean(workout.completedAt);
    field("export-one").hidden = !workout.completedAt;
    field("reopen").hidden = !workout.completedAt;
    field("repeat").hidden = Boolean(workout.completedAt) || !workout.entries.length;
    field("finish").disabled = !workout.entries.length;
    field("empty").hidden = Boolean(workout.entries.length);
    const lines = workout.entries.map((entry, index) => entryLine(workout, entry, index));
    field("entries").replaceChildren(...lines.reverse());
    if (refillForm) {
        showCatalog();
        suggestValues();
    } else showPrevious();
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
    autoSync();
}

class StaleSeriesError extends GymError {}

function localDate(now) {
    return [now.getFullYear(), now.getMonth() + 1, now.getDate()]
        .map((value) => String(value).padStart(2, "0")).join("-");
}

showCatalog();
field("reps").max = LIMITS.maxReps;
field("new-exercise").maxLength = LIMITS.maxExerciseChars;
field("exercise").onchange = () => { if (!editing) suggestValues(); else showPrevious(); };

field("exercise-form").onsubmit = (event) => {
    event.preventDefault();
    run(async () => {
        const added = addExercise(preferences.catalog, field("new-exercise").value);
        preferences.catalog = added.catalog;
        savePreferences();
        showCatalog(added.name);
        if (!editing) suggestValues();
        field("new-exercise").value = "";
        notice(`${added.name} está na sua lista.`);
    });
};

field("remove-exercise").onclick = () => run(async () => {
    const name = field("exercise").value;
    if (!name || !window.confirm(`Tirar "${name}" da lista? Os treinos já registrados não mudam.`)) return;
    preferences.catalog = preferences.catalog.filter((item) => item !== name);
    savePreferences();
    showCatalog();
    if (!editing) suggestValues();
    notice(`${name} saiu da lista.`);
});

for (const [id, name] of [["training-status", "status"], ["goal", "goal"]]) {
    const initial = field(id).value;
    field(id).value = preferences[name];
    if (!field(id).value) field(id).value = initial;
    field(id).onchange = () => {
        preferences[name] = field(id).value;
        savePreferences();
        showTip();
    };
}
field("pain").onchange = showTip;

let restEnd = 0;
let restTimer;
field("rest").value = preferences.rest;
if (!field("rest").value) field("rest").value = "90";
field("rest").onchange = () => {
    preferences.rest = field("rest").value;
    savePreferences();
};

function stopRest() {
    clearInterval(restTimer);
    field("rest-bar").hidden = true;
}

// Usa a hora de término, então a contagem continua certa depois de bloquear a tela.
function tickRest() {
    const left = restEnd - Date.now();
    field("rest-left").textContent = left > 0 ? `Descanso: ${formatClock(left)}` : "Descanso concluído";
    if (left > 0) return;
    clearInterval(restTimer);
    navigator.vibrate?.([200, 100, 200]);
}

function startRest() {
    stopRest();
    const seconds = Number(field("rest").value);
    if (!seconds) return;
    restEnd = Date.now() + seconds * 1000;
    field("rest-bar").hidden = false;
    restTimer = setInterval(tickRest, 500);
    tickRest();
}
field("rest-stop").onclick = stopRest;

field("new").onclick = () => run(async () => {
    const now = new Date();
    const id = crypto.randomUUID();
    await updateWorkout(id, () => ({id, date: localDate(now), createdAt: now.toISOString(),
        completedAt: null, entries: []}));
    activeId = id;
    // Pede ao navegador para não apagar os treinos quando faltar espaço.
    navigator.storage?.persist?.().catch(() => {});
    notice("Novo treino aberto.");
});

historySelect.onchange = () => {
    activeId = historySelect.value;
    setEditing(null);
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
    render(shown);
    field("exercise").focus();
};

field("set-form").onsubmit = (event) => {
    event.preventDefault();
    run(async () => {
        const entry = parseSet({exercise: field("exercise").value, reps: field("reps").valueAsNumber,
            load: field("load").value, rir: field("rir").value});
        if (editing) {
            const target = editing;
            await changeSeries(target, (entries) => { entries[target.index] = entry; });
            setEditing(null);
            notice("Série atualizada.");
            return;
        }
        await addSet(() => entry);
    });
};

async function addSet(build) {
    await updateWorkout(activeId, (record) => {
        const workout = editOpenWorkout(record);
        if (workout.entries.length >= LIMITS.maxEntries) {
            throw new GymError(`Este treino atingiu ${LIMITS.maxEntries} séries.`);
        }
        workout.entries.push(build(workout.entries));
        return workout;
    });
    field("rir").value = "";
    startRest();
    notice("Série salva neste aparelho.");
}

field("repeat").onclick = () => run(() => addSet(repeatLast));

field("finish").onclick = () => run(async () => {
    await updateWorkout(activeId, (record) => {
        const workout = editOpenWorkout(record);
        if (!workout.entries.length) throw new GymError("Registre pelo menos uma série.");
        // Um treino reaberto para correção mantém o horário original de conclusão.
        workout.completedAt = workout.firstCompletedAt || new Date().toISOString();
        workout.firstCompletedAt = workout.completedAt;
        return workout;
    });
    stopRest();
    notice("Treino concluído neste aparelho.");
});

field("reopen").onclick = () => run(async () => {
    if (!window.confirm("Reabrir para corrigir? Se este treino já foi importado no PC, " +
        "a versão gravada lá não será alterada.")) return;
    await updateWorkout(activeId, (workout) => ({...workout, completedAt: null, exportedAt: null, syncedAt: null,
        firstCompletedAt: workout.firstCompletedAt || workout.completedAt}));
    notice("Treino reaberto. Corrija as séries e conclua de novo.");
});

async function exportWorkouts(id) {
    const workouts = exportable(await readWorkouts(), id);
    if (!workouts.length) throw new GymError("Conclua um treino antes de exportar.");
    const data = new Blob([JSON.stringify(exportDocument(workouts))],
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
    const exportedAt = new Date().toISOString();
    for (const workout of workouts) {
        await updateWorkout(workout.id, (record) =>
            record.completedAt === workout.completedAt ? {...record, exportedAt} : record);
    }
    notice("Arquivo gerado. Use Importar treinos do celular no PC.");
}

field("export").onclick = () => run(() => exportWorkouts());
field("export-one").onclick = () => run(() => exportWorkouts(activeId));
let syncing = false;
let downloaded = false;

function showSync(message) {
    const session = cloud.session();
    const pending = shown.filter(needsSync).length;
    field("sync-form").hidden = Boolean(session);
    field("sync").classList.toggle("first", !session);
    field("sync-title").textContent = session ? "Sincronização" : "Entrar";
    field("sync-signed").hidden = !session;
    field("sync-status").textContent = message || (!session ? "Entre uma vez só. Você continua conectado neste aparelho, e seus treinos são sincronizados sozinhos." :
        pending ? `${pending} treino(s) aguardando envio.` : `Tudo sincronizado com a conta ${session.email}.`);
}

async function sync({download = false} = {}) {
    if (!cloud.configured || syncing || !cloud.session()) return;
    syncing = true;
    let message;
    try {
        showSync("Sincronizando…");
        await cloud.push(await readWorkouts(), (sent) => updateWorkout(sent.id, (record) =>
            // Se o treino mudou durante o envio, continua pendente.
            record.completedAt === sent.completedAt && JSON.stringify(record.entries) === JSON.stringify(sent.entries) ?
                {...record, syncedAt: new Date().toISOString()} : record));
        if (download || !downloaded) {
            for (const workout of await cloud.pull()) {
                    // Só o que ainda não foi enviado daqui vale mais que a nuvem.
                await updateWorkout(workout.id, (record) =>
                    record && !(record.completedAt && record.syncedAt) ? record : workout);
            }
            downloaded = true;
        }
        render(await readWorkouts());
    } catch (error) {
        message = error instanceof GymError ? error.message : "Não foi possível sincronizar agora.";
    } finally {
        syncing = false;
        showSync(message);
    }
}

function autoSync() {
    if (!cloud.configured || syncing) return;
    if (navigator.onLine && (!downloaded || shown.some(needsSync)) && cloud.session()) sync();
    else showSync();
}

function openTab(name) {
    for (const tab of ["training", "evolution"]) {
        field(`${tab}-tab`).setAttribute("aria-pressed", String(tab === name));
        field(tab).hidden = tab !== name;
    }
    window.scrollTo(0, 0);
}
field("training-tab").onclick = () => openTab("training");
field("evolution-tab").onclick = () => openTab("evolution");

field("sync").hidden = !cloud.configured;
field("sync-form").onsubmit = async (event) => {
    event.preventDefault();
    const button = field("sync-in");
    button.disabled = true;
    try {
        const row = field("sync-code-row");
        if (row.hidden) {
            if (!await cloud.signIn(field("sync-email").value.trim(), field("sync-password").value)) {
                row.hidden = false;
                field("sync-code").focus();
                showSync("Digite o código do autenticador para terminar de entrar.");
                return;
            }
        } else {
            await cloud.verifyCode(field("sync-code").value.trim());
            row.hidden = true;
        }
        field("sync-code").value = field("sync-password").value = "";
        await sync({download: true});
    } catch (error) {
        showSync(error instanceof GymError ? error.message : "Não foi possível entrar neste navegador.");
    } finally {
        button.disabled = false;
    }
};
field("sync-now").onclick = () => sync({download: true});
field("sync-out").onclick = async () => {
    if (!window.confirm("Sair da conta? Os treinos continuam neste aparelho.")) return;
    await cloud.signOut();
    downloaded = false;
    showSync();
};
window.addEventListener("online", autoSync);
window.addEventListener("focus", () => run(async () => {}));
run(async () => {});

async function enableOffline() {
    const status = field("offline");
    try {
        if (!("serviceWorker" in navigator)) throw new Error("Service worker indisponível");
        const updating = Boolean(navigator.serviceWorker.controller);
        const registration = await navigator.serviceWorker.register("./sw.js");
        const showStatus = () => {
            if (navigator.serviceWorker.controller) status.textContent = "Disponível offline";
        };
        navigator.serviceWorker.addEventListener("controllerchange", () => {
            showStatus();
            if (updating) status.textContent = "Nova versão pronta. Feche e abra o app para usar.";
        });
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
