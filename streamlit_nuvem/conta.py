"""Conta e privacidade: autorizações, cópia dos dados, segurança do login e exclusão."""
from __future__ import annotations

import base64
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import streamlit as st
from ajuda import APP
from cloud import CloudError, WrongCode, backup, read_backup
from especialistas import ROLE

POLICY = "3"  # aumente quando a política mudar; o app pede a autorização de novo


def policy_text() -> str:
    try:
        contact = f"Contato: {st.secrets['privacidade']['contato'].strip()}"
    except (KeyError, FileNotFoundError):
        contact = "Contato: pela página do projeto no GitHub, sem publicar dados pessoais."
    return (Path(__file__).parent / "privacidade.md").read_text(encoding="utf-8").replace("{contact}", contact)


def terms_text() -> str:
    return (Path(__file__).parent / "termos.md").read_text(encoding="utf-8")


def cleared(events: list[dict]) -> bool:
    """A pessoa declarou que um médico a liberou para treinar."""
    return any(e["kind"] == "medical_ok" for e in events)


def accepted(events: list[dict]) -> bool:
    return any(e["kind"] == "data_consent" and e["version"] == POLICY for e in events)


def ai_allowed(events: list[dict]) -> bool:
    """Vale a decisão mais recente, dentro da versão atual da política."""
    last = next((e for e in events if e["kind"] in ("ai_consent", "ai_revoked")), None)
    return bool(last) and last["kind"] == "ai_consent" and last["version"] == POLICY


def last_copy(events: list[dict]) -> str | None:
    return next((e["created_at"][:10] for e in events if e["kind"] == "export"), None)


def needs_copy(workouts: list[dict], events: list[dict], day: date) -> bool:
    """Já há treinos que valem a pena guardar e a última cópia tem mais de 30 dias, ou não existe."""
    last = last_copy(events)
    return len(workouts) >= 5 and (last is None or last < (day - timedelta(days=30)).isoformat())


def consent(store, reload, leave) -> None:
    """Autorização destacada, antes de qualquer registro."""
    st.subheader("Antes de começar, seus dados")
    st.write("Para montar seu treino, o app guarda informações de saúde, como dor, sono, peso e medidas. Você decide.")
    with st.expander("Ler a política de privacidade"):
        st.markdown(policy_text())
    with st.expander("Ler os termos e avisos de saúde"):
        st.markdown(terms_text())
    st.markdown("#### Avisos de saúde, leia antes de aceitar")
    st.warning(ROLE)
    st.markdown("- **Tem doença, lesão, está grávida ou fez cirurgia?** Fale com um médico antes de treinar.\n"
                "- **Dor no peito, falta de ar, tontura forte ou desmaio?** Pare e ligue 192 (SAMU).\n"
                "- **As sugestões podem não servir para você.** Elas usam regras gerais e só o que você informa.\n"
                "- **Todo exercício tem risco de lesão.** Comece leve e peça para um profissional olhar sua postura.")
    with st.form("consent"):
        adult = st.checkbox("Tenho 18 anos ou mais e li a política de privacidade.")
        health = st.checkbox("Autorizo guardar meus dados de treino e de **saúde** para montar e ajustar meu treino, em servidores fora do Brasil.")
        terms = st.checkbox("Li os **avisos de saúde** e entendi que o app dá sugestões gerais e **não substitui** médico, nutricionista "
                            "nem profissional de educação física.")
        ai = st.checkbox("Opcional: autorizo enviar ao **Google Gemini** o que eu falar ou escrever para a IA, inclusive sobre saúde.")
        st.caption("Sem a IA, tudo funciona pelos botões. Você pode mudar isso ou apagar tudo quando quiser, em Menu → Conta e privacidade.")
        send = st.form_submit_button("Autorizar e continuar", type="primary", width="stretch")
    if send:
        if not (adult and health and terms):
            st.error("Marque as três primeiras opções para continuar. Sem elas, o app não pode guardar seus treinos.")
        else:
            store.record("terms", POLICY)
            store.record("data_consent", POLICY)
            store.record("ai_consent" if ai else "ai_revoked", POLICY)
            reload("Autorização registrada.")
    if st.button("Não autorizo, quero sair"):
        leave()


def page(store, data: dict, day: date, *, demo: bool, reload, leave) -> None:
    st.subheader("Conta e privacidade")
    if demo:
        st.info("Na demonstração, estas opções não aparecem porque nada é guardado.")
        with st.expander("Política de privacidade"):
            st.markdown(policy_text())
        return
    st.caption(f"Conectado como {store.email}")
    events = data["privacy"]

    st.markdown("#### Inteligência artificial")
    allowed = ai_allowed(events)
    st.write("Ligada: o que você falar ou escrever para a IA vai para o Google Gemini." if allowed else
             "Desligada: nada do que você fala ou escreve vai para o Google.")
    if st.button("Desligar a IA" if allowed else "Autorizar a IA"):
        store.record("ai_revoked" if allowed else "ai_consent", POLICY)
        reload("IA desligada." if allowed else "IA ligada.")

    st.markdown("#### Cópia dos seus dados")
    last = last_copy(events)
    st.write(f"Última cópia: {last[8:10]}/{last[5:7]}/{last[:4]}." if last else "Você ainda não baixou nenhuma cópia.")
    st.caption("O plano gratuito do banco não faz cópia automática. Baixe uma por mês e guarde em lugar seguro: ela tem dados de saúde.")

    def exported():
        try:
            store.record("export", POLICY)
        except CloudError:
            pass  # a cópia já foi baixada; só a data não ficou registrada
        st.session_state.pop("data", None)

    st.download_button("Baixar todos os meus dados", backup(data, datetime.now(timezone.utc)), f"{APP.lower()}-{day}.json",
                       "application/json", on_click=exported)
    with st.expander("Restaurar de uma cópia"):
        st.write("Traz de volta o que está no arquivo. O que tiver a mesma data ou o mesmo treino é substituído; o resto continua.")
        file = st.file_uploader("Arquivo da cópia", type="json")
        if file and st.button("Restaurar", type="primary"):
            try:
                store.restore(read_backup(file.getvalue()))
            except CloudError as exc:
                st.error(str(exc))
            else:
                reload("Dados restaurados.")

    st.markdown("#### Segurança do login")
    _second_step(store, reload)
    with st.expander("Trocar a senha"), st.form("password", clear_on_submit=True):
        old = st.text_input("Senha atual", type="password", autocomplete="current-password")
        new = st.text_input("Senha nova, com 12 letras ou mais", type="password", autocomplete="new-password")
        again = st.text_input("Repita a senha nova", type="password", autocomplete="new-password")
        if st.form_submit_button("Trocar senha", type="primary"):
            if len(new) < 12:
                st.error("Use pelo menos 12 caracteres. Uma frase é fácil de lembrar.")
            elif new != again:
                st.error("As duas senhas novas estão diferentes.")
            elif not store.check_password(old):
                st.error("A senha atual está incorreta.")
            else:
                store.change_password(new)
                store.sign_out_others()
                reload("Senha trocada. Os outros aparelhos foram desconectados.")
    if st.button("Sair de todos os outros aparelhos"):
        store.sign_out_others()
        st.success("Pronto. Os outros aparelhos vão pedir login de novo em até 1 hora.")

    st.markdown("#### Política e termos")
    with st.expander("Política de privacidade"):
        st.markdown(policy_text())
    with st.expander("Termos e avisos de saúde"):
        st.markdown(terms_text())

    st.markdown("#### Apagar")
    with st.expander("Apagar meus dados ou minha conta"), st.form("erase"):
        st.warning("Não dá para desfazer. Baixe uma cópia antes.")
        what = st.radio("O que apagar?", ["Só os meus registros", "A conta e todos os registros"])
        password = st.text_input("Sua senha, para confirmar", type="password", autocomplete="current-password")
        word = st.text_input("Escreva APAGAR")
        if st.form_submit_button("Apagar para sempre"):
            if word.strip().upper() != "APAGAR":
                st.error("Escreva APAGAR para confirmar.")
            elif not store.check_password(password):
                st.error("Senha incorreta. Nada foi apagado.")
            elif what.startswith("Só"):
                store.erase()
                reload("Seus registros foram apagados.")
            else:
                store.delete_account()
                leave("Sua conta e seus registros foram apagados.")


def _second_step(store, reload) -> None:
    if store.factor:
        st.write("Segunda etapa **ligada**: além da senha, o app pede um código do seu celular.")
        if st.button("Desligar a segunda etapa"):
            store.remove_factor()
            reload("Segunda etapa desligada.")
        return
    st.write("Segunda etapa **desligada**. Com ela, quem descobrir sua senha ainda não consegue entrar.")
    pending = st.session_state.get("factor")
    if not pending:
        if st.button("Ligar a segunda etapa"):
            st.session_state.factor = store.start_factor()
            st.rerun()
        return
    st.markdown("1. Instale um autenticador, como o Google Authenticator.\n2. Leia o código abaixo com ele.\n3. Digite os 6 números que aparecerem.")
    svg = pending["qr"][pending["qr"].index("<svg"):] if "<svg" in pending["qr"] else ""
    if svg:  # fundo branco: no modo escuro o leitor não reconheceria o código
        image = base64.b64encode(svg.encode()).decode()
        st.html(f'<img alt="Código QR" width="200" style="background:#fff;padding:12px;border-radius:8px" src="data:image/svg+xml;base64,{image}">')
    st.caption("Está no mesmo celular? Copie esta chave para o autenticador. Não mostre a ninguém.")
    st.code(pending["secret"], language=None)
    with st.form("factor-code"):
        code = st.text_input("Código de 6 números", max_chars=7, autocomplete="one-time-code")
        if st.form_submit_button("Confirmar e ligar", type="primary"):
            try:
                store.verify_code(code, pending["id"])
            except WrongCode as exc:
                st.error(str(exc))
            else:
                store.sign_out_others()
                st.session_state.pop("factor")
                reload("Segunda etapa ligada. Os outros aparelhos foram desconectados.")
    if st.button("Cancelar"):
        st.session_state.pop("factor")
        st.rerun()


def code_screen(store, enter, leave) -> None:
    """Depois da senha, quando a segunda etapa está ligada."""
    st.write(f"Abra o autenticador no celular e digite o código do {APP}. Se você ligou antes da troca de nome, ele aparece como Fitness Manager.")
    with st.form("login-code"):
        code = st.text_input("Código de 6 números", max_chars=7, autocomplete="one-time-code")
        send = st.form_submit_button("Entrar", type="primary", width="stretch")
    if send:
        try:
            store.verify_code(code)
        except WrongCode as exc:
            st.error(str(exc))
        else:
            enter()
    if st.button("Voltar"):
        leave()
