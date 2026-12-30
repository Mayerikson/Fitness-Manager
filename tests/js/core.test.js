const test = require("node:test");
const assert = require("node:assert/strict");
const core = require("../../academia_offline/core.js");

const set = (values) => core.parseSet({exercise: "Supino", reps: 10, load: "20", rir: "", ...values});
const workout = (id, day, entries, completed = true) => ({id, date: day, createdAt: `${day}T10:00:00.000Z`,
    completedAt: completed ? `${day}T11:00:00.000Z` : null, entries});

test("parseSet aceita vírgula e só grava RIR informado", () => {
    assert.deepEqual(set({load: " 12,5 "}), {exercise: "Supino", reps: 10, loadKg: 12.5});
    assert.equal(set({rir: "0"}).rir, 0);
});

test("parseSet recusa valores que o PC também recusa", () => {
    for (const bad of [{reps: 0}, {reps: 301}, {reps: NaN}, {reps: 1.5}, {load: "1001"}, {load: "-1"},
        {load: ""}, {load: "1,234"}, {exercise: ""}]) {
        assert.throws(() => set(bad), core.GymError, JSON.stringify(bad));
    }
    assert.equal(set({reps: 300, load: "1000"}).loadKg, 1000);
});

test("addExercise não duplica nomes com maiúsculas diferentes", () => {
    const added = core.addExercise(["Supino"], "  Leg   press ");
    assert.deepEqual(added, {name: "Leg press", catalog: ["Supino", "Leg press"]});
    assert.equal(core.addExercise(added.catalog, "leg PRESS").catalog.length, 2);
    assert.throws(() => core.addExercise([], "  "), core.GymError);
});

test("previousSets usa o treino concluído mais recente com o exercício", () => {
    const entry = (reps) => ({exercise: "Supino", reps, loadKg: 20});
    const workouts = [workout("a", "2026-12-01", [entry(8)]), workout("b", "2026-12-05", [entry(10)]),
        workout("c", "2026-12-07", [entry(12)], false),
        workout("d", "2026-12-08", [{exercise: "Remada", reps: 9, loadKg: 1}])];
    assert.deepEqual(core.previousSets(workouts, "Supino", "d"), {date: "2026-12-05", entries: [entry(10)]});
    assert.equal(core.previousSets(workouts, "Agachamento", "d"), undefined);
});

test("repeatLast não inventa o RIR da nova série", () => {
    assert.deepEqual(core.repeatLast([set({rir: "2"})]), set({}));
    assert.throws(() => core.repeatLast([]), core.GymError);
});

test("exportação leva só treinos concluídos e campos do contrato", () => {
    const all = [{...workout("a", "2026-12-01", [set({})]), exportedAt: "x"}, workout("b", "2026-12-02", [], false),
        workout("c", "2026-12-03", [set({})])];
    assert.equal(core.pendingExport(all), 1);
    const file = core.exportDocument(core.exportable(all));
    assert.equal(file.version, 2);
    assert.deepEqual(Object.keys(file.workouts[0]), ["id", "date", "completedAt", "entries"]);
    assert.deepEqual(core.exportable(all, "c").map((item) => item.id), ["c"]);
});

test("formatClock nunca fica negativo", () => {
    assert.equal(core.formatClock(90000), "1:30");
    assert.equal(core.formatClock(-5), "0:00");
});

test("nuvem: ida e volta preservam o treino e o formato da data", () => {
    const local = workout("a", "2026-12-01", [set({rir: "2"})]);
    const row = {...core.toCloud(local), started_at: "2026-12-01T10:00:00+00:00", completed_at: "2026-12-01T11:00:00+00:00"};
    const back = core.fromCloud(row);
    assert.deepEqual([back.createdAt, back.completedAt, back.entries], [local.createdAt, local.completedAt, local.entries]);
    assert.deepEqual([local, back, workout("b", "2026-12-01", [], false)].map(core.needsSync), [true, false, false]);
});

test("isPublicKey recusa chaves secretas", () => {
    const jwt = (role) => `x.${Buffer.from(JSON.stringify({role})).toString("base64url")}.y`;
    assert.equal(core.isPublicKey("sb_publishable_abc"), true);
    assert.equal(core.isPublicKey(jwt("anon")), true);
    assert.equal(core.isPublicKey("sb_secret_abc"), false);
    assert.equal(core.isPublicKey(jwt("service_role")), false);
});

test("suggestTraining segue as mesmas regras do PC", () => {
    const day = (id, date, entry, count = 2) => workout(id, date, Array(count).fill(set({reps: 12, rir: "3", ...entry})));
    const tip = (workouts, options) => core.suggestTraining(workouts,
        {exercise: "Supino", status: "regular", goal: "general", today: "2026-12-30", ...options}).status;
    const two = [day("a", "2026-12-20", {}), day("b", "2026-12-27", {})];
    assert.equal(tip(two), "PROGRESSION_CANDIDATE");
    assert.equal(tip(two, {pain: true}), "BLOCKED");
    assert.equal(tip(two, {status: "returning"}), "CONSERVATIVE_RETURN");
    assert.equal(tip(two, {today: "2027-01-24"}), "CONSERVATIVE_RETURN");
    assert.equal(tip(two, {status: "new"}), "NEEDS_BASELINE");
    assert.equal(tip(two, {goal: "endurance"}), "MAINTAIN_AND_OBSERVE");
    assert.equal(tip([]), "NEEDS_BASELINE");
    assert.equal(tip(two.slice(1)), "MAINTAIN_AND_OBSERVE");
    assert.equal(tip([day("a", "2026-12-20", {rir: ""}), two[1]]), "MAINTAIN_AND_OBSERVE");
    assert.equal(tip([day("a", "2026-12-20", {load: "25"}), two[1]]), "MAINTAIN_AND_OBSERVE");
});

test("evolução: maior carga por dia e semanas sem treino", () => {
    const done = [workout("a", "2026-12-21", [set({load: "20"}), set({load: "22,5"})]), workout("b", "2026-12-27", [set({load: "25"})]),
        workout("c", "2026-12-28", [{exercise: "Remada", reps: 8, loadKg: 10}, set({})])];
    assert.deepEqual(core.loadHistory(done, "Supino", (entry) => String(entry.loadKg)),
        [{date: "2026-12-21", load: 22.5, sets: "20, 22.5"}, {date: "2026-12-27", load: 25, sets: "25"},
            {date: "2026-12-28", load: 20, sets: "20"}]);
    assert.deepEqual(core.weeklyCounts(done, "2026-12-30", 3).map((row) => [row.week, row.count]),
        [["2026-12-14", 0], ["2026-12-21", 2], ["2026-12-28", 1]]);
    assert.deepEqual(core.exercisesByUse(done), ["Supino", "Remada"]);
});
