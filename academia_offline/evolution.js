/* global exercisesByUse, loadHistory, weeklyCounts */
// Aba Evolução: gráficos em SVG com os treinos salvos no aparelho. Funciona sem internet.

const evolution = (() => {
    const element = (id) => document.getElementById(id);
    const number = new Intl.NumberFormat("pt-BR", {maximumFractionDigits: 2});
    const shortDay = (date) => date.split("-").reverse().slice(0, 2).join("/");
    const WIDTH = 340;
    const HEIGHT = 190;
    const BOX = {left: 40, right: 328, top: 14, bottom: 160};

    function svg(name, attributes, text) {
        const node = document.createElementNS("http://www.w3.org/2000/svg", name);
        for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
        if (text !== undefined) node.textContent = text;
        return node;
    }

    function frame(label, ticks, y) {
        const root = svg("svg", {viewBox: `0 0 ${WIDTH} ${HEIGHT}`, role: "group", "aria-label": label});
        for (const tick of ticks) {
            root.append(svg("line", {x1: BOX.left, x2: BOX.right, y1: y(tick), y2: y(tick), class: "grid"}),
                svg("text", {x: BOX.left - 6, y: y(tick) + 4, "text-anchor": "end"}, number.format(tick)));
        }
        return root;
    }

    // Área de toque maior que a marca; o detalhe aparece em texto abaixo do gráfico.
    function target(shape, label, output) {
        shape.setAttribute("tabindex", "0");
        shape.setAttribute("role", "img");
        shape.setAttribute("aria-label", label);
        shape.setAttribute("class", "target");
        const show = () => { output.textContent = label; };
        shape.addEventListener("pointerenter", show);
        shape.addEventListener("click", show);
        shape.addEventListener("focus", show);
        return shape;
    }

    function drawLoad(rows, exercise) {
        const loads = rows.map((row) => row.load);
        let low = Math.min(...loads);
        let high = Math.max(...loads);
        const margin = Math.max((high - low) * 0.15, 2.5);
        low = Math.max(0, Math.floor((low - margin) / 2.5) * 2.5);
        high = Math.ceil((high + margin) / 2.5) * 2.5;
        const y = (value) => BOX.bottom - (value - low) / (high - low) * (BOX.bottom - BOX.top);
        const first = Date.parse(rows[0].date);
        const span = Date.parse(rows.at(-1).date) - first;
        const x = (row) => span ? BOX.left + 8 + (Date.parse(row.date) - first) / span * (BOX.right - BOX.left - 16) :
            (BOX.left + BOX.right) / 2;
        const root = frame(`Maior carga por dia, ${exercise}`, [low, (low + high) / 2, high], y);
        if (rows.length > 1) {
            root.append(svg("polyline", {points: rows.map((row) => `${x(row)},${y(row.load)}`).join(" "), class: "line"}));
        }
        const output = element("load-detail");
        for (const row of rows) {
            root.append(svg("circle", {cx: x(row), cy: y(row.load), r: 4, class: "dot"}),
                target(svg("circle", {cx: x(row), cy: y(row.load), r: 14}), `${shortDay(row.date)}: ${row.sets}`, output));
        }
        root.append(svg("text", {x: x(rows[0]), y: HEIGHT - 8, "text-anchor": span ? "start" : "middle"}, shortDay(rows[0].date)));
        if (span) root.append(svg("text", {x: x(rows.at(-1)), y: HEIGHT - 8, "text-anchor": "end"}, shortDay(rows.at(-1).date)));
        element("load-chart").replaceChildren(root);
        output.textContent = `${shortDay(rows.at(-1).date)}: ${rows.at(-1).sets}`;
    }

    function drawWeeks(rows) {
        const high = Math.max(...rows.map((row) => row.count), 2);
        const y = (value) => BOX.bottom - value / high * (BOX.bottom - BOX.top);
        const root = frame("Treinos por semana", [...new Set([0, Math.round(high / 2), high])], y);
        const step = (BOX.right - BOX.left) / rows.length;
        const output = element("weeks-detail");
        rows.forEach((row, index) => {
            const left = BOX.left + index * step;
            if (row.count) {
                root.append(svg("path", {class: "bar", d: `M${left + 5},${BOX.bottom}V${y(row.count) + 4}q0,-4 4,-4` +
                    `h${step - 18}q4,0 4,4V${BOX.bottom}z`}));
            }
            root.append(target(svg("rect", {x: left, y: BOX.top, width: step, height: BOX.bottom - BOX.top}),
                `Semana de ${shortDay(row.week)}: ${row.count} treino(s)`, output));
            if (index % 2 === rows.length % 2) {
                root.append(svg("text", {x: left + step / 2, y: HEIGHT - 8, "text-anchor": "middle"}, shortDay(row.week)));
            }
        });
        element("weeks-chart").replaceChildren(root);
        output.textContent = `Esta semana: ${rows.at(-1).count} treino(s)`;
    }

    function render(workouts, today, describe) {
        const done = workouts.filter((item) => item.completedAt);
        element("evolution-empty").hidden = Boolean(done.length);
        element("evolution-content").hidden = !done.length;
        if (!done.length) return;

        const since = new Date(Date.parse(today) - 27 * 86400000).toISOString().slice(0, 10);
        const recent = done.filter((item) => item.date >= since);
        element("total-workouts").textContent = recent.length;
        element("total-sets").textContent = recent.reduce((sum, item) => sum + item.entries.length, 0);

        const select = element("evolution-exercise");
        const names = exercisesByUse(done);
        const chosen = names.includes(select.value) ? select.value : names[0];
        select.replaceChildren(...names.map((name) => new Option(name, name)));
        select.value = chosen;
        drawLoad(loadHistory(done, chosen, describe), chosen);
        select.onchange = () => drawLoad(loadHistory(done, select.value, describe), select.value);
        drawWeeks(weeklyCounts(done, today));

        const newest = done.slice().sort((a, b) => b.date.localeCompare(a.date) || b.createdAt.localeCompare(a.createdAt));
        element("evolution-history").replaceChildren(...newest.slice(0, 30).map((item) => {
            const line = document.createElement("li");
            const title = document.createElement("strong");
            title.textContent = item.date.split("-").reverse().join("/");
            line.append(title);
            for (const name of new Set(item.entries.map((entry) => entry.exercise))) {
                const detail = document.createElement("div");
                detail.textContent = `${name}: ` +
                    item.entries.filter((entry) => entry.exercise === name).map(describe).join(", ");
                line.append(detail);
            }
            return line;
        }));
    }

    return {render};
})();
