const test = require("node:test");
const assert = require("node:assert");
const {passwordProblem, readLink} = require("../../academia_offline/nova-senha.js");

test("lê a sessão que vem no link do e-mail", () => {
    assert.deepEqual(readLink("#access_token=abc&refresh_token=r&expires_in=3600&type=recovery"), {token: "abc"});
});

test("recusa link vencido, vazio ou de outro tipo", () => {
    for (const hash of ["", "#", "#access_token=abc&type=signup", "#type=recovery",
        "#error=access_denied&error_code=otp_expired&error_description=Email+link+is+invalid"]) {
        assert.equal(readLink(hash).token, undefined, hash);
        assert.match(readLink(hash).problem, /Peça outro/);
    }
});

test("confere a senha nova antes de enviar", () => {
    assert.match(passwordProblem("curta", "curta"), /12/);
    assert.match(passwordProblem("uma frase bem longa", "outra frase bem longa"), /diferentes/);
    assert.equal(passwordProblem("uma frase bem longa", "uma frase bem longa"), "");
});
