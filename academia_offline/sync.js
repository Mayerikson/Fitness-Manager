/* global GymError, SYNC_CONFIG, fromCloud, isPublicKey, needsSync, toCloud */
// Conversa com o Supabase por HTTP, sem biblioteca externa, para o app abrir offline.

const cloud = (() => {
    const url = SYNC_CONFIG.url.trim().replace(/\/+$/, "");
    const key = SYNC_CONFIG.key.trim();
    const configured = Boolean(url && key);
    const sessionKey = `fitness-manager-academia:${location.pathname.replace(/index\.html$/, "")}:sessao`;

    let waiting = null;

    class SignedOutError extends GymError {}

    function session() {
        try {
            return JSON.parse(localStorage.getItem(sessionKey));
        } catch {
            return null;
        }
    }

    function store(data, email) {
        localStorage.setItem(sessionKey, JSON.stringify({email, access: data.access_token,
            refresh: data.refresh_token, expiresAt: Date.now() + data.expires_in * 1000}));
    }

    async function request(path, {token, headers, ...options} = {}) {
        if (!isPublicKey(key)) throw new GymError("A chave em config.js é secreta. Troque pela chave publicável.");
        try {
            return await fetch(url + path, {...options, signal: AbortSignal.timeout(15000), headers: {
                apikey: key, "Content-Type": "application/json",
                ...(token && {Authorization: `Bearer ${token}`}), ...headers}});
        } catch {
            throw new GymError("Sem conexão com o banco online. Os treinos continuam salvos no aparelho.");
        }
    }

    const authenticate = (grant, body) => request(`/auth/v1/token?grant_type=${grant}`,
        {method: "POST", body: JSON.stringify(body)});

    async function signIn(email, password) {
        const response = await authenticate("password", {email, password});
        if (response.status === 429) throw new GymError("Muitas tentativas. Espere alguns minutos.");
        if (response.status >= 500) throw new GymError("O banco online não respondeu. Ele pode estar pausado.");
        if (!response.ok) throw new GymError("E-mail ou senha incorretos.");
        const data = await response.json();
        const factor = data.user?.factors?.find((item) => item.status === "verified");
        waiting = factor ? {data, email, factor: factor.id} : null;
        if (!factor) store(data, email);
        return !factor;
    }

    // Segunda etapa: sem ela, o banco não entrega os dados desta conta.
    async function verifyCode(code) {
        if (!/^\d{6}$/.test(code)) throw new GymError("Digite os 6 números do aplicativo autenticador.");
        const send = (action, body) => request(`/auth/v1/factors/${waiting.factor}/${action}`,
            {method: "POST", token: waiting.data.access_token, body: JSON.stringify(body)});
        const challenge = await send("challenge", {});
        const response = challenge.ok ? await send("verify", {challenge_id: (await challenge.json()).id, code}) : challenge;
        if (!response.ok) throw new GymError("Código incorreto ou vencido. Tente o próximo código.");
        store(await response.json(), waiting.email);
        waiting = null;
    }

    async function refresh(rejected) {
        const current = session();
        if (!current) throw new SignedOutError("Entre para sincronizar.");
        // Outra aba pode ter renovado enquanto esta esperava.
        if (current.access !== rejected && current.expiresAt > Date.now() + 60000) return current.access;
        const response = await authenticate("refresh_token", {refresh_token: current.refresh});
        if (response.status >= 400 && response.status < 500 && response.status !== 429) {
            localStorage.removeItem(sessionKey);
            throw new SignedOutError("Sua sessão expirou. Entre de novo para sincronizar.");
        }
        if (!response.ok) throw new GymError("O banco online não respondeu. Tente mais tarde.");
        const data = await response.json();
        store(data, current.email);
        return data.access_token;
    }

    const accessToken = (rejected) => navigator.locks ?
        navigator.locks.request(sessionKey, () => refresh(rejected)) : refresh(rejected);

    async function api(path, options) {
        const token = await accessToken();
        let response = await request(path, {...options, token});
        if (response.status === 401) response = await request(path, {...options, token: await accessToken(token)});
        if (!response.ok) throw new GymError(`O banco online recusou a sincronização (código ${response.status}).`);
        return response;
    }

    async function push(workouts, onSent) {
        const pending = workouts.filter(needsSync);
        for (let start = 0; start < pending.length; start += 50) {
            const batch = pending.slice(start, start + 50);
            await api("/rest/v1/workouts?on_conflict=user_id,id", {method: "POST",
                headers: {Prefer: "resolution=merge-duplicates,return=minimal"},
                body: JSON.stringify(batch.map(toCloud))});
            for (const workout of batch) await onSent(workout);
        }
        return pending.length;
    }

    async function pull() {
        const rows = [];
        for (;;) {
            const response = await api("/rest/v1/workouts?select=id,date,started_at,completed_at,entries" +
                `&order=id&limit=500&offset=${rows.length}`);
            const page = await response.json();
            rows.push(...page);
            if (page.length < 500) return rows.map(fromCloud);
        }
    }

    async function signOut() {
        const current = session();
        localStorage.removeItem(sessionKey);
        if (current) await request("/auth/v1/logout?scope=local", {method: "POST", token: current.access}).catch(() => {});
    }

    return {configured, session, signIn, verifyCode, signOut, push, pull};
})();
