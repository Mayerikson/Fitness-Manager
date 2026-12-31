/* global SYNC_CONFIG */
// Página aberta pelo link de "Esqueci minha senha". A sessão do link fica só na memória desta página.

const OLD_LINK = "Este link venceu ou já foi usado. Peça outro em “Esqueci minha senha”, na tela de login.";

function readLink(hash) {
    const values = new URLSearchParams(hash.replace(/^#/, ""));
    const token = values.get("access_token");
    return token && values.get("type") === "recovery" ? {token} : {problem: OLD_LINK};
}

function passwordProblem(password, again) {
    if (password.length < 12) return "Use pelo menos 12 caracteres. Uma frase é fácil de lembrar.";
    return password === again ? "" : "As duas senhas estão diferentes.";
}

async function start() {
    const show = (id) => document.getElementById(id);
    const say = (text) => { show("notice").textContent = text; };
    let {token, problem} = readLink(location.hash);
    history.replaceState(null, "", location.pathname); // o link dá acesso à conta: não deixa no endereço nem no histórico
    if (problem) return say(problem);

    async function call(method, path, body) {
        try {
            const response = await fetch(`${SYNC_CONFIG.url.replace(/\/+$/, "")}/auth/v1/${path}`, {method,
                signal: AbortSignal.timeout(15000), body: body && JSON.stringify(body),
                headers: {apikey: SYNC_CONFIG.key, Authorization: `Bearer ${token}`, "Content-Type": "application/json"}});
            return {ok: response.ok, status: response.status, data: await response.json().catch(() => ({}))};
        } catch {
            return {ok: false, status: 0, data: {}};
        }
    }

    const failure = ({status}) => status === 401 || status === 403 ? OLD_LINK
        : status === 429 ? "Muitas tentativas. Espere alguns minutos e tente de novo."
            : "Não foi possível falar com o serviço de login. Confira a internet e tente de novo.";

    const user = await call("GET", "user");
    if (!user.ok) return say(user.status ? failure(user) : `${failure(user)} Se não abrir, toque de novo no link do e-mail.`);
    let factor = (user.data.factors || []).find((item) => item.status === "verified")?.id;
    show("email").value = user.data.email;
    show("account").textContent = `Conta: ${user.data.email}`;
    show("code-box").hidden = !factor;
    show("code").required = Boolean(factor);
    show("change").hidden = false;
    say("Escolha uma senha que você não usa em outro lugar.");

    async function change() {
        const problem = passwordProblem(show("password").value, show("again").value);
        if (problem) return problem;
        if (factor) { // sem o código, o serviço de login recusa a troca
            const code = show("code").value.replace(/\D/g, "");
            if (code.length !== 6) return "Digite os 6 números do aplicativo autenticador.";
            const challenge = await call("POST", `factors/${factor}/challenge`, {});
            if (!challenge.ok) return failure(challenge);
            const verified = await call("POST", `factors/${factor}/verify`, {challenge_id: challenge.data.id, code});
            if (!verified.ok) {
                return verified.status === 0 || verified.status === 429 ? failure(verified)
                    : "Código incorreto ou vencido. Confira o relógio do celular e tente o próximo código.";
            }
            token = verified.data.access_token;
            factor = null; // código aceito: não pede de novo se a senha for recusada
            show("code-box").hidden = true;
            show("code").required = false;
        }
        const changed = await call("PUT", "user", {password: show("password").value});
        if (changed.status === 422 || changed.status === 400) return "A senha foi recusada. Use uma mais longa e diferente da antiga.";
        if (!changed.ok) return failure(changed);
        const closed = await call("POST", "logout?scope=global");
        show("form").reset();
        show("change").hidden = true;
        show("open").hidden = false;
        return closed.ok ? "Senha trocada. Todos os aparelhos foram desconectados. Entre com a senha nova."
            : "Senha trocada. Entre com a senha nova e, em Conta e privacidade, toque em Sair de todos os outros aparelhos.";
    }

    show("form").addEventListener("submit", async (event) => {
        event.preventDefault();
        show("save").disabled = true;
        say("Aguarde…");
        say(await change());
        show("save").disabled = false;
    });
}

if (typeof module !== "undefined") {
    module.exports = {passwordProblem, readLink};
} else {
    start();
}
