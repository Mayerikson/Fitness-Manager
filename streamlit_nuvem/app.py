"""Anilha (projeto Fitness Manager), online: registrar o treino, o dia e a ficha, e ver a evolução em um lugar só."""

import hashlib
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote_plus
from uuid import uuid4
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))


def drop_stale_modules():
    """Depois de uma atualização, o Streamlit Cloud troca os arquivos sem reiniciar o Python.

    Sem isto, a tela nova importaria módulos antigos que ficaram na memória e quebraria.
    """
    root = Path(__file__).resolve().parents[1]
    files = [*Path(__file__).parent.glob("*.py"), *(root / "fitness_manager").glob("*.py")]
    version = tuple(sorted((str(file), file.stat().st_mtime_ns) for file in files))
    known = getattr(sys, "_fitness_manager_version", None)
    sys._fitness_manager_version = version
    if known is None:  # primeira vez: só há módulo antigo se um arquivo mudou depois que o processo começou
        process = Path("/proc/self")
        stale = process.exists() and max(mtime for _, mtime in version) > process.stat().st_ctime_ns
    else:
        stale = known != version
    if stale:
        for name in [name for name in sys.modules if name in {file.stem for file in files if file.name != "app.py"} or name.split(".")[0] == "fitness_manager"]:
            del sys.modules[name]


drop_stale_modules()

import altair as alt
import ajuda
import cloud
import conta
import especialistas
import execucao
import ia
import streamlit as st
import visual
from cloud import Cloud, CloudError, Demo, SignedOut, describe, exercises, export_document, load_history, weekly_counts
from coach import (
    ADVANCED,
    ALL_TEMPLATES,
    AREAS,
    CARDIO,
    CATALOG,
    CHANNEL,
    CHANNEL_URL,
    DIET,
    EFFORT,
    EXPERIENCE,
    FEELINGS,
    GOALS,
    GROUPS,
    MAX_AREAS,
    PAIN_AREAS,
    METHODS,
    REST,
    RESTS,
    TECHNIQUES,
    VIDEOS,
    adapt_day,
    advise,
    ai_summary,
    all_videos,
    alternatives,
    best_day,
    body_fat,
    cardio_week,
    clean_plan,
    clean_video,
    days,
    focus,
    food_guide,
    group_of,
    grow_plan,
    health_alerts,
    how_to_train,
    hurts,
    latest,
    measures_reading,
    method_warning,
    next_day,
    only,
    personalize,
    review,
    should_change,
    split_areas,
    video,
    week_summary,
    workout_summary,
)

OFFLINE_APP = "https://mayerikson.github.io/Fitness-Manager/"
COLOR = "#168a5a"
ICON = Path(__file__).resolve().parents[1] / "academia_offline" / "icon-192.png"
COOKIE = "fitness_manager_sessao"
AI_COOKIE = "fitness_manager_ia"
QUICK = {"Estou bem": 4, "Normal": 3, "Dormi mal": 2, "Cansado": 2, "Exausto": 1, "Com dor": None}
EMPTY_DAY = {"sleep_hours": None, "weight_kg": None, "pain": False, "pain_areas": [], "alert": False, "note": None,
             "waist_cm": None, "neck_cm": None, "hip_cm": None}
NOT_EXERCISES = ("Técnicas avançadas", "Alongamentos")


# ---------- login lembrado ----------

def settings():
    try:
        section = st.secrets["supabase"]
        return section["url"].strip(), section["key"].strip()
    except (KeyError, FileNotFoundError):
        return None


def reset_address():
    """Página onde a senha nova é criada. Sem ela nos Secrets, "Esqueci minha senha" não aparece."""
    try:
        address = st.secrets["supabase"].get("reset_url", "").strip()
    except (KeyError, FileNotFoundError):
        return None
    return address if address.startswith("https://") else None


def forgot_password(config):
    address = reset_address()
    if not address:
        return
    with st.expander("Esqueci minha senha"), st.form("forgot"):
        email = st.text_input("E-mail da conta", autocomplete="username")
        if st.form_submit_button("Enviar link", width="stretch") and email.strip():
            try:
                with st.spinner("Pedindo o link…"):
                    cloud.ask_password_link(*config, email, address)
            except CloudError as exc:
                st.error(str(exc))
            else:  # a mesma resposta, exista ou não a conta
                st.success("Se houver uma conta com este e-mail, o link chega em alguns minutos. Não chegou? Veja o spam e "
                           "espere uma hora antes de pedir outro.")


def write_cookie(token, name=COOKIE, days=30):
    """Guarda a sessão (nunca a senha) ou a chave da IA da pessoa neste navegador. Vazio apaga."""
    if token and not re.fullmatch(r"[A-Za-z0-9._-]{1,400}", token):
        return
    age = 60 * 60 * 24 * days if token else 0
    st.html("<script>document.cookie = " + json.dumps(f"{name}={token}; path=/; max-age={age}; SameSite=Strict")
            + " + (location.protocol === 'https:' ? '; Secure' : '');</script>", unsafe_allow_javascript=True)


def _owner():
    """Marca de quem é a chave: outra conta no mesmo navegador não a usa."""
    return hashlib.sha256(st.session_state.store.email.casefold().encode()).hexdigest()[:12]


def own_key():
    """Chave do Gemini da própria pessoa. Fica no navegador dela, nunca no banco."""
    if "ai_key" not in st.session_state:
        saved = st.context.cookies.get(AI_COOKIE)
        mark, _, key = saved.partition(".") if isinstance(saved, str) else ("", "", "")
        st.session_state.ai_key = key if mark == _owner() and ia.KEY.fullmatch(key) else ""
    return st.session_state.ai_key


def forget(message=None):
    for name in list(st.session_state):
        del st.session_state[name]
    st.session_state.signed_out = True
    st.session_state.message = message


def enter(store, remember):
    """Abre o app, ou pede o código quando a conta tem a segunda etapa."""
    st.session_state.clear()
    st.session_state["waiting_code" if store.needs_code else "store"] = store
    st.session_state.remember = remember
    st.rerun()


def leave(message=None):
    for name in ("store", "waiting_code"):
        if name in st.session_state:
            st.session_state[name].sign_out()
    forget(message)
    st.session_state.forget_key = True  # quem toca em Sair pode estar no aparelho de outra pessoa
    st.rerun()


def login():
    st.title(ajuda.APP)
    st.write("O treino pronto para quem está voltando ou começando.")
    if "waiting_code" in st.session_state:
        conta.code_screen(st.session_state.waiting_code, lambda: enter(st.session_state.waiting_code, st.session_state.remember), leave)
        return
    config = settings()
    if config and not st.session_state.get("signed_out"):
        token = st.context.cookies.get(COOKIE)
        if token:
            try:
                enter(Cloud(*config, refresh=token), True)
            except SignedOut:
                st.session_state.signed_out = True
            except CloudError as exc:
                st.error(str(exc))
                if st.button("Tentar de novo"):
                    st.rerun()
                st.stop()
    if st.session_state.get("signed_out"):
        write_cookie("")
        if st.session_state.get("forget_key"):
            write_cookie("", AI_COOKIE)
    if st.session_state.get("message"):
        st.warning(st.session_state.message)
    if config:
        with st.form("login"):
            email = st.text_input("E-mail", autocomplete="username")
            password = st.text_input("Senha", type="password", autocomplete="current-password")
            remember = st.checkbox("Continuar conectado neste aparelho", value=True,
                                   help="Guarda a sua sessão, não a senha. Desmarque em aparelho de outra pessoa.")
            submitted = st.form_submit_button("Entrar", type="primary", width="stretch")
        if submitted:
            try:
                store = Cloud(*config, email.strip(), password)
            except CloudError as exc:
                st.error(str(exc))
            else:
                enter(store, remember)
        forgot_password(config)
    else:
        st.info("O banco online ainda não foi configurado.")
    if st.button("Ver demonstração com dados fictícios"):
        st.session_state.clear()
        st.session_state.store = Demo(today())
        st.rerun()


# ---------- dados ----------

def today():
    return datetime.now(ZoneInfo("America/Sao_Paulo")).date()


TABLES = ("workouts", "checkins", "plans", "profile", "cardio", "videos", "privacy", "catalog")


def load():
    """Lê do banco, ao mesmo tempo, só o que ainda não está na memória desta sessão."""
    data = st.session_state.setdefault("data", {})
    missing = [name for name in TABLES if name not in data]
    if missing:
        store = st.session_state.store
        with ThreadPoolExecutor(len(missing)) as pool:
            data.update(zip(missing, pool.map(lambda name: getattr(store, name)(), missing), strict=True))
        if len(missing) == len(TABLES):
            st.session_state.loaded = time.monotonic()
        data["library"] = all_videos(data["videos"], data["catalog"], data["profile"])
    return data


def ai_on():
    """A IA só funciona com chave configurada e autorização da pessoa."""
    if isinstance(st.session_state.store, Demo) or not conta.ai_allowed(load()["privacy"]):
        return None
    return ia_settings()


def done(message, *changed):
    """Avisa que salvou e relê o que mudou. Sem dizer o quê, ou depois de 10 minutos, relê tudo."""
    if changed and time.monotonic() - st.session_state.get("loaded", 0) < 600:
        for name in changed:
            st.session_state.data.pop(name, None)
    else:
        st.session_state.pop("data", None)
    st.session_state.toast = message
    st.rerun()


# ---------- primeiro acesso ----------

def ia_settings():
    """A chave da própria pessoa vale primeiro. A do dono do app serve a todos, ou só aos e-mails listados em [gemini]."""
    try:
        section = st.secrets["gemini"]
        shared, model = section["key"].strip(), section.get("model", ia.MODEL).strip()
        allowed = section.get("emails")
    except (KeyError, FileNotFoundError):
        shared, model, allowed = None, ia.MODEL, None
    if own_key():
        return own_key(), model
    if allowed is not None and st.session_state.store.email.casefold() not in {email.strip().casefold() for email in allowed}:
        return None
    return (shared, model) if shared else None


def ask_ai(read, source, config):
    """Conta o uso no banco antes de falar com a IA. Sem contagem, nada é enviado."""
    if source.strip() and not own_key():  # com a chave da pessoa, o limite é o dela no Google
        try:
            left = st.session_state.store.use_ai()
        except SignedOut:
            raise
        except CloudError as exc:
            raise ia.IAError("Não consegui conferir o limite da IA, então nada foi enviado. Os botões continuam funcionando.") from exc
        if left < 0:
            raise ia.IAError("Você já usou a IA 20 vezes hoje. Ela volta amanhã. Os botões continuam funcionando.")
        if left <= 3:
            st.session_state.toast = f"Usos da IA que restam hoje: {left}. Os botões não têm limite."
    return read(source, *config)


def spoken(label, name):
    """Gravar, ouvir e só então enviar. Devolve o áudio quando a pessoa toca em Enviar."""
    st.markdown(f"**{label}**  \n1. Aperte o **microfone** abaixo e fale.  \n2. Quando terminar, aperte o **quadrado** para parar.  \n"
                "3. Vai aparecer o botão **Enviar gravação**. Antes de enviar, você pode ouvir.")
    audio = st.audio_input("Aperte o microfone para falar", sample_rate=16000, key=f"voice-{name}-{st.session_state.get('voice', 0)}")
    if audio is None:
        return None
    st.success("Gravação pronta. Para ouvir, toque em ▶. Se estiver boa, aperte **Enviar gravação**. Nada foi enviado ainda.")
    with st.container(horizontal=True):
        send = st.button("Enviar gravação", type="primary", key=f"send-{name}")
        again = st.button("Gravar de novo", key=f"again-{name}")
    if again:
        new_recording()
    return audio.getvalue() if send else None


def recorded(name):
    return st.session_state.get(f"voice-{name}-{st.session_state.get('voice', 0)}") is not None


def new_recording():
    st.session_state.voice = st.session_state.get("voice", 0) + 1
    st.rerun()


MEASURES = ("weight_kg", "waist_cm", "neck_cm", "hip_cm")


def profile_form(saved, label, open_more=False):
    """Quatro perguntas bastam para montar a ficha; o resto é opcional. Devolve o perfil, com as medidas, quando a pessoa envia."""
    year = today().year
    age = saved.get("age") or (year - saved["birth_year"] if saved.get("birth_year") else None)
    with st.form("profile"):
        goal = st.selectbox("O que você quer primeiro?", list(GOALS), format_func=GOALS.get, placeholder="Escolha um objetivo",
                            index=list(GOALS).index(saved["goal"]) if saved.get("goal") in GOALS else None)
        experience = st.radio("Como está seu treino hoje?", list(EXPERIENCE), format_func=EXPERIENCE.get,
                              index=list(EXPERIENCE).index(saved["experience"]) if saved.get("experience") in EXPERIENCE else None)
        week = st.segmented_control("Quantos dias por semana você consegue ir?", [2, 3, 4, 5, 6], default=saved.get("days_per_week", 3),
                                    required=True, width="stretch")
        st.markdown("**Sua saúde**")
        limitation = st.checkbox("Tenho problema no coração, pressão alta, lesão, outra doença ou restrição médica, ou estou grávida",
                                 value=bool(saved.get("limitation")))
        areas = st.pills("Alguma parte dói ou já foi machucada?", list(PAIN_AREAS), selection_mode="multi",
                         default=[a for a in saved.get("pain_areas") or [] if a in PAIN_AREAS])

        with st.expander("Quer contar mais? Opcional, dá para fazer depois", expanded=open_more):
            minutes = st.number_input("Minutos por treino", 20, 180, saved.get("minutes", 60), 5)
            months = st.number_input("Se parou, há quantos meses?", 0, 600, saved.get("months_off") or 0)
            diet = st.radio("Como está sua alimentação?", list(DIET), format_func=DIET.get, horizontal=True,
                            index=list(DIET).index(saved["diet"]) if saved.get("diet") in DIET else None)
            cardio = st.pills("Gosta de alguma destas?", CARDIO, selection_mode="multi",
                              default=[c for c in saved.get("cardio") or [] if c in CARDIO])
            st.caption("Com as medidas, eu mostro sua evolução e explico quanta energia seu corpo gasta.")
            age = st.number_input("Idade", 18, 100, age, placeholder="Opcional")
            sex = st.selectbox("Sexo", [None, "female", "male"], index=[None, "female", "male"].index(saved.get("sex")),
                               format_func={None: "Prefiro não informar", "male": "Masculino", "female": "Feminino"}.get)
            weight = st.number_input("Peso (kg)", 20.0, 400.0, _number(saved, "weight_kg"), 0.1, placeholder="Opcional")
            height = st.number_input("Altura (cm)", 100.0, 250.0, _number(saved, "height_cm"), 1.0, placeholder="Exemplo: 175")
            waist = st.number_input("Cintura (cm)", 40.0, 250.0, _number(saved, "waist_cm"), 0.5, placeholder="Opcional",
                                    help="Na altura do umbigo, sem apertar a fita nem prender a barriga.")
            neck = st.number_input("Pescoço (cm)", 20.0, 80.0, _number(saved, "neck_cm"), 0.5, placeholder="Opcional",
                                   help="Na parte mais fina, com a fita reta.")
            hip = st.number_input("Quadril (cm), para mulheres", 50.0, 250.0, _number(saved, "hip_cm"), 0.5, placeholder="Opcional",
                                  help="Na parte mais larga. Usado só na estimativa de gordura.")
        if st.form_submit_button(label, type="primary", width="stretch"):
            if not goal or not experience:
                st.error("Falta escolher o objetivo e como está seu treino hoje.")
                return None
            return {"experience": experience, "goal": goal, "days_per_week": int(week), "minutes": int(minutes),
                    "height_cm": height, "sex": sex, "limitation": limitation, "pain_areas": list(areas), "cardio": list(cardio),
                    "months_off": 0 if experience == "regular" else int(months), "birth_year": year - int(age) if age else None, "diet": diet,
                    "weight_kg": weight, "waist_cm": waist, "neck_cm": neck, "hip_cm": hip}
    return None


def save_answers(answers, data, day):
    """Guarda o perfil e, no dia de hoje, só as medidas que mudaram."""
    measures = {name: answers.pop(name) for name in MEASURES}
    changed = {name: value for name, value in measures.items() if value is not None and value != latest(data["checkins"], name)}
    st.session_state.store.save_profile(answers)
    if changed:
        saved = next((c for c in data["checkins"] if c["date"] == day.isoformat()), {})
        kept = {key: value for key, value in saved.items() if key in EMPTY_DAY}
        st.session_state.store.save_checkin(EMPTY_DAY | kept | changed | {"date": day.isoformat(), "feeling": saved.get("feeling", 3)})

ASKED = {"experience": "se está começando, voltando ou treinando", "goal": "o que você quer", "days_per_week": "quantos dias por semana",
         "minutes": "quanto tempo por treino", "age": "sua idade", "height_cm": "sua altura", "weight_kg": "seu peso", "diet": "como está sua alimentação"}


def interview(profile, label, checkins=()):
    """Entrevista: a pessoa conta, a IA preenche, e as perguntas mostram só o que falta conferir."""
    config = ai_on()
    heard = st.session_state.get("interview")
    if not config and not isinstance(st.session_state.store, Demo):
        st.button("Prefere falar? Ligue o modo inteligente", icon=":material/bolt:", key="to-smart-interview", type="tertiary",
                  on_click=open_page, args=("inteligente",))
    if config and heard is None:
        voice = spoken("Conte sobre você, falando", "story")
        with st.expander("O que eu falo?"):
            st.markdown("- Há quanto tempo parou, ou se está começando\n- O que você quer: emagrecer, ganhar massa, ganhar força\n"
                        "- Quantos dias por semana e quanto tempo por dia\n- Idade, altura e peso; cintura e pescoço, se souber\n"
                        "- Onde dói e se tem alguma doença\n- Como está sua alimentação\n- Se gosta de bicicleta, esteira ou caminhada\n\n"
                        "Se esquecer algo, eu pergunto depois.")
        with st.form("story"):
            text = st.text_area("Ou escreva", st.session_state.get("draft_story", ""), max_chars=ia.MAX_STORY, height=110,
                                placeholder="Exemplo: fiquei 3 meses parado e quero perder peso. Posso ir 4 vezes por semana, "
                                            "1 hora por dia. Meu joelho incomoda às vezes. Gosto de bicicleta.")
            send = st.form_submit_button("Continuar", type="secondary" if recorded("story") else "primary", width="stretch")
            skip = st.form_submit_button("Prefiro responder às perguntas", width="stretch")
        st.caption("A gravação ou o texto vai para o Google Gemini, para ser entendido. O app não guarda o áudio. Evite nome e dados pessoais.")
        if skip:
            st.session_state.interview = {}
            st.rerun()
        if send or voice:
            try:
                with st.spinner("Ouvindo…" if voice else "Lendo…"):
                    st.session_state.interview = ask_ai(ia.interview, voice or text, config)
            except ia.IAError as exc:
                st.error(str(exc))
            else:
                # Se a pessoa voltar, o que ela disse está escrito para corrigir.
                st.session_state.draft_story = st.session_state.interview.get("transcript") or text.strip()
                new_recording()
        return None
    heard = heard or {}
    if config and st.button("← Voltar e contar de novo"):
        st.session_state.pop("interview", None)
        st.rerun()
    if heard:
        if heard["alert"]:
            st.error("**Antes de treinar, procure um médico.** Você citou dor no peito, falta de ar, desmaio ou tontura forte. "
                     "Se estiver acontecendo agora, ligue 192 (SAMU).")
        if heard.get("transcript"):
            st.caption(f"Ouvi: “{heard['transcript']}”")
        missing = [question for key, question in ASKED.items() if heard[key] is None]
        st.success("Entendi e já preenchi. Confira e corrija o que estiver errado."
                   + (f" **Você não me disse:** {'; '.join(missing)}." if missing else ""))
    known = {name: latest(checkins, name) for name in MEASURES}
    result = profile_form((profile or {}) | known | {key: value for key, value in heard.items() if value not in (None, [], False)}, label,
                          open_more=bool(heard))  # o que a IA preencheu precisa estar à vista para conferir
    if result:
        st.session_state.pop("interview", None)
        st.session_state.pop("draft_story", None)
    return result


def activate(name, items, plan_id=None):
    """Começa a usar uma ficha a partir de agora."""
    now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    st.session_state.store.save_plan({"id": plan_id or str(uuid4()), "name": name, "items": items, "used_at": now, "started_at": now})


def update_plan(plan, items, name=None):
    """Muda a ficha em uso sem reiniciar a contagem de semanas."""
    st.session_state.store.save_plan({
        "id": plan["id"], "name": name or plan["name"], "items": items,
        "used_at": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "started_at": plan.get("started_at") or plan["used_at"]})


def show_items(items):
    for name in days(items):
        with st.container(border=True):
            st.subheader(f"Treino {name}" if len(name) <= 2 else name, anchor=False)
            works = focus(items, name)
            if works:
                st.caption(works[0].upper() + works[1:])
            st.html(visual.moves([item for item in items if item["day"] == name]))


def show_tips(profile):
    for title, text in how_to_train(profile):
        st.markdown(f"- **{title}:** {text}")


def show_food(data, day):
    for title, text in food_guide(data["profile"], data["checkins"], day):
        st.markdown(f"- **{title}:** {text}")


def medical_gate(data):
    """Quem informou doença só começa uma ficha nova depois de dizer que um médico liberou."""
    for text in health_alerts(data["profile"] or {}, data["checkins"]):
        st.error(text)
    if not (data["profile"] or {}).get("limitation") or conta.cleared(data["privacy"]):
        return True
    return st.checkbox("Um médico me avaliou e me liberou para treinar", key="medical-ok")


def begin(data, name, items, plan_id=None):
    if (data["profile"] or {}).get("limitation") and not conta.cleared(data["privacy"]):
        st.session_state.store.record("medical_ok", conta.POLICY)
    activate(name, items, plan_id)


def proposal(data, button, day):
    profile = data["profile"]
    areas = st.pills("Quer dar prioridade a alguma parte?", list(AREAS), selection_mode="multi", key="focus",
                     help="Todas as partes continuam na ficha. A escolhida ganha mais exercícios.")
    st.caption(f"A ficha trabalha o corpo todo. Escolha até {MAX_AREAS} partes para caprichar mais, ou deixe sem marcar.")
    name, items, reasons = personalize(profile, areas)
    st.markdown(f"**Ficha sugerida para você: {name}**")
    for reason in reasons:
        st.markdown(f"- {reason}")
    allowed = medical_gate(data)
    if st.button(button, type="primary", width="stretch", disabled=not allowed):
        begin(data, name, items)
        done("Ficha pronta. Bom treino!")
    st.caption("É uma sugestão por regras gerais, não uma prescrição. Mostre a um profissional de educação física e ajuste com ele.")
    st.markdown("**Como treinar melhor**")
    show_tips(profile)
    st.markdown("**Alimentação**")
    show_food(data, day)
    st.markdown("**Os treinos**")
    show_items(items)


def smart_page(data):
    """Os dois modos e o passo a passo da chave."""
    st.subheader("Modo normal ou modo inteligente?")
    st.write("O app funciona inteiro no modo normal. O inteligente é um extra para quem prefere falar.")
    st.markdown(ajuda.MODES)
    if isinstance(st.session_state.store, Demo):
        st.info("Na demonstração, o modo inteligente fica desligado.")
        return
    allowed, settings = conta.ai_allowed(data["privacy"]), ia_settings()
    if allowed and settings:
        st.success("**Modo inteligente ligado.** O microfone está em **Treino → Como estou hoje?** e na entrevista.")
    else:
        st.info("**Você está no modo normal.** Para ligar o inteligente, faça o que falta abaixo.")
    st.markdown(f"#### 1. Autorizar {'✅' if allowed else ''}")
    if allowed:
        st.write("Você autorizou enviar ao Google Gemini o que falar ou escrever para a IA. Para retirar, use Conta e privacidade.")
    else:
        st.write("O que você falar ou escrever para a IA vai para o Google Gemini, inclusive sobre saúde. Só com a sua autorização.")
        if st.button("Autorizo", type="primary"):
            st.session_state.store.record("ai_consent", conta.POLICY)
            done("Autorizado.")
    st.markdown(f"#### 2. Ter uma chave {'✅' if settings else ''}")
    if own_key():
        st.write("Usando a **sua chave**, guardada só neste navegador.")
        if st.button("Remover minha chave"):
            st.session_state.ai_key = ""
            done("Chave removida deste navegador.")
        return
    if settings:
        st.write("Você já pode usar a chave do app, com até 20 usos por dia. Se preferir, use a sua.")
    with st.expander("Como pegar a minha chave, passo a passo", expanded=not settings):
        st.markdown(ajuda.STEPS)
        st.warning(ajuda.FREE)
        st.link_button("Abrir a página do Google", ajuda.KEY_PAGE, width="stretch")
        with st.form("ai-key", clear_on_submit=True):
            key = st.text_input("Cole a sua chave aqui", type="password", autocomplete="off")
            if st.form_submit_button("Testar e ligar", type="primary", width="stretch"):
                try:
                    with st.spinner("Testando…"):
                        ia.check_key(key.strip())
                except ia.IAError as exc:
                    st.error(str(exc))
                else:
                    st.session_state.ai_key = key.strip()
                    done("Funcionou! Sua chave está ligada." if allowed else "Chave certa. Agora falta só autorizar, no passo 1.")


def questions():
    st.markdown("#### Perguntas e respostas")
    for question, answer in ajuda.FAQ:
        with st.expander(question):
            st.write(answer)


def encourage(day):
    text, source, link = ajuda.message(day)
    st.markdown(f"💪 {text}" + (f" [{source}]({link})" if source else ""))


def how_to_use():
    st.markdown("1. **Antes de treinar**, na aba Treino, toque em **Como estou hoje?** e conte se dormiu bem ou se algo dói. O treino se ajusta.\n"
                "2. Toque em **Vamos treinar**. Não sabe fazer o exercício? Toque em **Me ensina**: tem desenho, postura e vídeo.\n"
                "3. Informe repetições e peso e toque em **Salvar série**. O descanso começa sozinho e o alarme avisa quando acabar.\n"
                "4. **Aparelho ocupado?** Toque em **Trocar** e escolha um parecido.\n"
                "5. **Meu dia:** peso, sono, dor e medidas. **Evolução:** seus gráficos. **Ficha:** seus treinos e a alimentação. **Exercícios:** "
                "ache pelo desenho quando não souber o nome.\n\n"
                "Dor no peito, falta de ar, tontura forte ou desmaio: pare e ligue 192 (SAMU).")


def welcome(data, day):
    st.subheader("Vamos montar seu treino")
    if not data["profile"]:
        st.write("São quatro perguntas. Com elas eu monto sua ficha e digo como treinar melhor.")
        answers = interview(None, "Montar meu treino")
        if answers:
            save_answers(answers, data, day)
            done("Perfil salvo.")
        return
    proposal(data, "Começar com esta ficha", day)
    with st.expander("Corrigir minhas respostas"):
        changed = interview(data["profile"], "Refazer minha ficha", data["checkins"])
        if changed:
            save_answers(changed, data, day)
            done("Ficha refeita.")
    st.caption("Já tem sua própria série? Comece com esta e edite na aba Ficha, ou use um modelo e troque os exercícios.")


# ---------- conte como você está ----------

def confirm_tell(checkin, day):
    """O que a IA entendeu. Só salva depois que a pessoa confirma."""
    understood = st.session_state.get("understood")
    if not understood:
        return False
    with st.container(border=True):
        st.markdown("**Foi isso que entendi?**")
        if understood.get("spoken"):
            st.caption(f"Ouvi: “{understood['note']}”")
        if understood["feeling"] is not None:
            st.markdown(f"- Como está: {FEELINGS[understood['feeling']]}")
        if understood["sleep_hours"] is not None:
            st.markdown(f"- Sono: {understood['sleep_hours']:g} h".replace(".", ","))
        if understood["pain_areas"]:
            st.markdown(f"- Dor: {', '.join(understood['pain_areas'])}")
        elif understood["pain"] and not understood["alert"]:
            st.markdown("- Dor ou sintoma em outro lugar")
        if understood["alert"]:
            st.markdown("- **Sinal de alerta**: dor no peito, falta de ar, desmaio ou tontura forte")
        for activity in understood["activities"]:
            st.markdown(f"- Atividade feita: {activity['kind']}, {activity['minutes']} min")
        nothing = (understood["feeling"] is None and understood["sleep_hours"] is None and not understood["pain"])
        if nothing and not understood["activities"]:
            st.markdown("- Nada sobre cansaço, sono, dor ou atividade")
        with st.container(horizontal=True):
            yes, no = st.button("Sim, salvar", type="primary", disabled=nothing and not understood["activities"]), st.button("← Voltar e contar de novo")
    if yes:
        st.session_state.pop("understood")
        understood.pop("spoken", None)
        st.session_state.pop("draft_day", None)
        saved = {key: value for key, value in (checkin or {}).items() if key in EMPTY_DAY}
        sleep = understood["sleep_hours"] if understood["sleep_hours"] is not None else saved.get("sleep_hours")
        for activity in understood.pop("activities"):
            save_activity(day, activity["kind"], activity["minutes"], "moderate")
        if not nothing:  # só contar uma atividade não muda o que já foi marcado sobre o dia
            feeling = understood["feeling"] or (checkin or {}).get("feeling") or 3
            st.session_state.store.save_checkin(
                EMPTY_DAY | saved | understood | {"feeling": feeling, "sleep_hours": sleep, "date": day.isoformat()})
        done("Anotado.", "checkins", "cardio")
    if no:
        st.session_state.pop("understood")
        st.rerun()
    return True


def tell_form():
    """Voz ou texto livre, só com a IA ligada e autorizada."""
    config = ai_on()
    if not config:
        if not isinstance(st.session_state.store, Demo):
            st.caption("Quer contar falando, em vez de tocar nos botões?")
            st.button("Conhecer o modo inteligente", icon=":material/bolt:", key="to-smart", on_click=open_page, args=("inteligente",))
        return
    voice = spoken("Conte como você está, falando", "tell")
    with st.form("tell", border=False):
        text = st.text_area("Ou escreva", st.session_state.get("draft_day", ""), max_chars=ia.MAX_TEXT, height=80,
                            placeholder="Exemplo: dormi 4 horas, meu ombro incomoda e já fiz 30 minutos de bicicleta")
        send = st.form_submit_button("Entender", width="stretch")
    st.caption("A gravação ou o texto vai para o Google Gemini. O app não guarda o áudio.")
    if send or voice:
        try:
            with st.spinner("Ouvindo…" if voice else "Lendo…"):
                result = ask_ai(ia.understand, voice or text, config)
        except ia.IAError as exc:
            st.error(str(exc))
        else:
            note = result.pop("transcript", None) or text.strip()[:ia.MAX_TEXT]
            st.session_state.draft_day = note
            st.session_state.understood = result | {"note": note, "spoken": bool(voice)}
            new_recording()


# ---------- treino ----------

def paused(data):
    """Depois de um sinal grave, o treino só volta quando a pessoa diz que foi avaliada."""
    alert = especialistas.open_alert(data["checkins"], data["privacy"])
    if not alert:
        return False
    st.error(f"**Treino pausado. Procure um médico antes de voltar.** Em {alert['date'][8:10]}/{alert['date'][5:7]} você marcou dor no peito, "
             "falta de ar, desmaio ou tontura forte. Se estiver acontecendo agora, ligue **192** (SAMU).")
    if st.button("Já fui avaliado por um médico e liberado", key="alert-cleared"):
        st.session_state.store.record("medical_ok", conta.POLICY)
        done("Anotado. Volte com calma e siga o que o médico orientou.", "privacy")
    if st.button("Marquei sem querer", key="alert-mistake"):
        row = {key: value for key, value in alert.items() if key in EMPTY_DAY or key in ("date", "feeling")}
        st.session_state.store.save_checkin(EMPTY_DAY | row | {"alert": False, "pain": bool(alert.get("pain_areas"))})
        done("Corrigido.", "checkins")
    return True


def safety(expanded=False):
    with st.expander("🛟 Quando parar e quem procurar", expanded=expanded):
        st.markdown(especialistas.SAFETY)
        st.markdown("**Quem procurar**")
        st.markdown(especialistas.WHO)


def specialists(data, day):
    """Quem pode ajudar, com o motivo tirado dos registros da própria pessoa."""
    st.subheader("Quem pode te ajudar", anchor=False)
    st.markdown(especialistas.ROLE)
    boxes = {"now": st.error, "soon": st.warning, "good": st.info}
    rows = especialistas.referrals(data["profile"], data["checkins"], data["workouts"], data["privacy"], day)
    for row in rows:
        boxes[row["level"]](f"**{row['who']}** · {row['title']}  \n{row['why']}")
    if not rows:
        st.caption("Nada nos seus registros pede um especialista agora. Se algo parecer estranho, procure mesmo assim.")
    pains = especialistas.pain_days(data["checkins"], day)
    if pains:
        st.markdown("**Dias com dor nas últimas 4 semanas**")
        st.altair_chart(alt.Chart(alt.Data(values=pains)).mark_bar(color="#c2571a", size=18, cornerRadiusEnd=4).encode(
            y=alt.Y("Região:N", title=None, sort=None, axis=alt.Axis(labelLimit=160)),
            x=alt.X("Dias:Q", title="Dias", axis=alt.Axis(tickMinStep=1, format="d"), scale=alt.Scale(domainMin=0)),
            tooltip=["Região:N", "Dias:Q"]).properties(height=46 * len(pains) + 40), width="stretch")
    if data["checkins"] or data["workouts"]:
        with st.expander("Resumo para levar na consulta"):
            text = especialistas.visit_summary(data["profile"], data["checkins"], data["workouts"], day)
            st.write("São os seus registros das últimas 4 semanas. Mostre ao profissional ou copie. Tem dado de saúde: cuidado com quem você compartilha.")
            st.code(text, language=None, wrap_lines=True)
            st.download_button("Baixar o resumo", text, f"resumo-consulta-{day}.txt", "text/plain")
    safety()


def medical_reminder(data):
    st.error(health_alerts(data["profile"], data["checkins"])[0])
    if st.button("Um médico já me avaliou e me liberou"):
        st.session_state.store.record("medical_ok", conta.POLICY)
        done("Anotado. Siga as orientações do seu médico.", "privacy")


def copy_reminder(data):
    why = "Sua cópia dos dados tem mais de 30 dias" if conta.last_copy(data["privacy"]) else "Seus dados ainda não têm cópia"
    st.button(f"{why}. **Fazer uma cópia**", key="copy-reminder", icon=":material/save:", type="tertiary", on_click=open_page, args=("conta",))


def how_i_am(checkin, day):
    quick = st.pills("Como você está hoje?", list(QUICK), key=f"quick-{day}-{(checkin or {}).get('feeling')}")
    if quick == "Com dor":
        st.info("Marque onde dói na aba **Meu dia**. Eu tiro do treino o que costuma exigir essa região.")
    elif quick:
        saved = {key: value for key, value in (checkin or {}).items() if key in EMPTY_DAY}
        st.session_state.store.save_checkin(EMPTY_DAY | saved | {"date": day.isoformat(), "feeling": QUICK[quick]})
        done("Anotado. O treino de hoje já foi ajustado.", "checkins")
    tell_form()


def rest_timer(started, seconds):
    """Cronômetro com alarme. Começa sozinho quando uma série é salva, ou pelo botão. Roda no aparelho, sem falar com o servidor."""
    start = str(int(started.timestamp() * 1000)) if started else "0"
    st.iframe(TIMER.replace("START", start).replace("SECONDS", str(int(seconds))), height=112)


TIMER = """<style>
:root{color-scheme:light dark}body{margin:0;background:#fbfcf9;font:600 16px system-ui,sans-serif;color:#12231e}
#top{display:flex;align-items:center;gap:12px;height:56px}#time{font-size:40px;font-variant-numeric:tabular-nums}
#label{flex:1;font-weight:400;font-size:15px}#row{display:flex;gap:8px}button{flex:1;font:inherit;font-size:15px;min-height:48px;padding:0 8px;
border-radius:12px;border:1px solid #9bb0a5;background:transparent;color:inherit}#main{background:#17694a;border-color:#17694a;color:#fff}
.end #time{color:#17694a}.end #main{background:#b3261e;border-color:#b3261e}#sound{flex:none}
@media(prefers-color-scheme:dark){body{color:#eef5ec;background:#101a17}.end #time{color:#7fd6ab}}[hidden]{display:none!important}</style>
<div id="box"><div id="top"><span id="time" role="timer"></span><span id="label" role="status"></span><button id="sound" hidden>Ligar som</button></div>
<div id="row"><button id="main"></button><button id="again">Reiniciar</button><button id="more">+30 s</button></div></div>
<script>
const $=(id)=>document.getElementById(id),total=SECONDS*1000,start=START;
let end=start+total,left=total,mode=start&&Date.now()<end?"run":"idle",bell=null;
let audio=null;try{if(navigator.audioSession)navigator.audioSession.type='transient'}catch{}try{audio=new AudioContext()}catch{}
const quiet=()=>!audio||audio.state!=="running";
function unlock(){if(audio&&quiet())audio.resume().then(draw).catch(()=>{})}
function beep(){try{navigator.vibrate&&navigator.vibrate([300,150,300])}catch{}
if(quiet())return;for(const at of [0,.25,.5]){const o=audio.createOscillator(),g=audio.createGain(),t=audio.currentTime+at;
o.type="square";o.frequency.value=880;g.gain.setValueAtTime(.25,t);g.gain.exponentialRampToValueAtTime(.001,t+.2);
o.connect(g).connect(audio.destination);o.start(t);o.stop(t+.2)}}
function ring(){let times=0;hush();const go=()=>{beep();if(++times>=8)hush()};bell=setInterval(go,1200);go()}
function hush(){clearInterval(bell);bell=null}
function draw(){if(mode==="run"){left=Math.max(0,end-Date.now());if(!left){mode="end";ring()}}
const s=Math.ceil(left/1000);$("time").textContent=Math.floor(s/60)+":"+String(s%60).padStart(2,"0");
$("box").className=mode==="end"?"end":"";
$("label").textContent={idle:"Descanso",run:"Descansando…",pause:"Parado",end:"Pode ir para a próxima"}[mode];
$("main").textContent={idle:"Iniciar",run:"Parar",pause:"Continuar",end:bell?"Desligar alarme":"Iniciar"}[mode];
$("sound").hidden=!audio||!quiet()}
function play(ms){hush();left=ms;end=Date.now()+ms;mode="run"}
$("main").onclick=()=>{if(mode==="run"){left=Math.max(0,end-Date.now());mode="pause"}else if(mode==="pause")play(left);
else if(mode==="end"&&bell){hush();mode="idle";left=total}else play(total);draw()};
$("again").onclick=()=>{play(total);draw()};
$("more").onclick=()=>{if(mode==="run"||mode==="pause"){left=(mode==="run"?Math.max(0,end-Date.now()):left)+30000;end=Date.now()+left}else play(30000);draw()};
$("sound").onclick=()=>{unlock();beep()};document.addEventListener("pointerdown",unlock);
if(audio)audio.onstatechange=draw;draw();setInterval(draw,250);
</script>"""


def rest(data, current):
    """Quanto descansar e o cronômetro. Antes da primeira série, ele espera o toque em Iniciar."""
    usual = REST.get((data["profile"] or {}).get("goal"), 120)
    seconds = st.segmented_control("Descanso entre as séries", list(RESTS), default=usual, format_func=RESTS.get, required=True, key="rest-seconds")
    started = datetime.fromisoformat(re.sub(r"\.\d+", "", current["completed_at"].replace("Z", "+00:00"))) if current else None
    rest_timer(started, seconds)
    st.caption("O alarme toca com a tela ligada e o app aberto. Se aparecer **Ligar som**, toque uma vez.")


def finished(entries, data, day):
    result = workout_summary(entries, data["workouts"], day)
    volume = f"{result['volume']:,}".replace(",", ".")
    st.success(f"**Treino concluído!** {result['exercises']} exercícios, {result['sets']} séries e {volume} kg no total.")
    if result["records"]:
        st.markdown(f"**Recorde de carga:** {', '.join(result['records'])}.")


def teach(guide, exercise):
    """Desenho, postura, movimento e o que evitar."""
    if guide["image"]:
        st.image(guide["image"], width="stretch")
        st.caption(f"Vá da primeira posição para a segunda e volte. {execucao.CREDIT}")
    else:
        st.caption("Este ainda não tem desenho. Leia a postura e veja o vídeo.")
    st.markdown(f"**Como ficar:** {guide['posture']}\n\n**O movimento:** {guide['movement']}\n\n**Evite:** {guide['avoid']}")
    with st.expander("Postura que vale para todos"):
        st.markdown(execucao.POSTURE)
    st.caption("Orientação geral. Se tiver dúvida, peça para alguém da academia olhar sua postura. Se doer, pare.")


def how_to(data, exercise, day):
    """Você sabe fazer? Na primeira vez, o desenho já aparece. Quem já fez vê só o botão."""
    guide, key = execucao.guide(exercise), f"learn-{exercise}"
    if not guide:  # exercício criado pela pessoa: só há o vídeo
        video_card(data, exercise)
        return
    done_before = any(e["exercise"] == exercise for w in data["workouts"] if w["date"] < day.isoformat() for e in w["entries"])
    choice = st.session_state.get(key, "no" if done_before else "ask")
    with st.container(border=choice != "no", key=f"how-{choice}"):
        if choice == "no":
            if st.button("Como se faz?", icon=":material/help:", key=f"open-{exercise}"):
                st.session_state[key] = "yes"
                st.rerun()
            return
        st.markdown("**Você sabe fazer este exercício?**" if choice == "ask" else "**Como se faz**")
        if choice == "ask":
            if guide["tile"]:
                st.image(guide["image"], width="stretch")
                st.caption(execucao.CREDIT)
            with st.container(horizontal=True):
                if st.button("Me ensina", type="primary", icon=":material/school:", key=f"teach-{exercise}"):
                    st.session_state[key] = "yes"
                    st.rerun()
                if st.button("Já sei fazer", key=f"know-{exercise}"):
                    st.session_state[key] = "no"
                    st.rerun()
            return
        teach(guide, exercise)
        video_card(data, exercise)
        if st.button("Entendi, vamos lá", key=f"close-{exercise}", width="stretch"):
            st.session_state[key] = "no"
            st.rerun()


def lesson(data, name):
    """A explicação abre por cima da tela, para a pessoa não se perder na lista."""
    @st.dialog(name)
    def window():
        teach(execucao.guide(name), name)
        link, found = video(name, data["library"])
        if found:
            if st.toggle("Ver o vídeo", key=f"gallery-video-{name}"):
                st.video(link)
        else:
            st.link_button("Pesquisar no YouTube", link)
    window()


def gallery(data):
    """Achar o exercício pelo desenho, para quem não sabe o nome."""
    st.subheader("Que exercício é esse?", anchor=False)
    st.write("Não sabe o nome? Escolha a parte do corpo, ache o desenho e toque no nome.")
    area = st.pills("Parte do corpo", list(AREAS), default=next(iter(AREAS)), required=True, key="gallery-area")
    with st.container(horizontal=True, key="gallery"):
        for name in execucao.by_area(AREAS)[area]:
            tile = execucao.guide(name)["tile"]
            with st.container(border=True, width=160):
                if tile:
                    st.image(tile, width="stretch")
                if st.button(name, key=f"tile-{name}", width="stretch"):
                    lesson(data, name)
    st.caption(execucao.CREDIT)


def video_card(data, exercise):
    """O vídeo já vem oferecido. Se a pessoa não quiser, troca aqui mesmo e a escolha fica salva para o exercício."""
    other, watching = f"other-{exercise}", f"watch-{exercise}"
    automatic = (data["profile"] or {}).get("auto_videos") is not False
    link, found = video(exercise, data["library"])
    ready, has_ready = video(exercise, data["catalog"] if automatic else [])
    mine = found and link not in {row["url"] for row in data["catalog"]} | set(VIDEOS.values())
    saved = next((row for row in data["videos"] if row["name"].casefold() == exercise.casefold()), None)
    with st.container(border=True):
        if found and not st.session_state.get(other):
            st.markdown(f"🎬 Este é o **vídeo que você salvou** para {exercise}." if mine else
                        f"🎬 **Recomendamos o vídeo do {CHANNEL}** para {exercise}. Quer ver?")
            if st.session_state.get(watching):
                st.video(link)
            with st.container(horizontal=True):
                if st.button("Fechar vídeo" if st.session_state.get(watching) else "Ver agora", key=f"see-{exercise}", icon=":material/play_circle:"):
                    st.session_state[watching] = not st.session_state.get(watching)
                    st.rerun()
                if st.button("Não, quero outro", key=f"no-{exercise}"):
                    st.session_state[other] = True
                    st.rerun()
                if mine and saved and has_ready and st.button(f"Voltar ao do {CHANNEL}", key=f"back-{exercise}"):
                    st.session_state.store.delete_video(saved["name"])
                    done("Pronto. Voltei para o vídeo recomendado.", "videos")
            return
        st.markdown(f"🎬 **Escolha outro vídeo para {exercise}.** Ele fica salvo e já aparece na próxima vez." if found else
                    f"🎬 **Ainda não há vídeo para {exercise}.** Escolha um; ele fica salvo para a próxima vez.")
        with st.container(horizontal=True):
            st.link_button("Pesquisar no YouTube", f"https://www.youtube.com/results?search_query={quote_plus('como fazer ' + exercise)}")
            if automatic:
                st.link_button(f"Pesquisar no canal do {CHANNEL}", f"{CHANNEL_URL}/search?query={quote_plus(exercise)}")
        with st.form(f"replace-{exercise}"):
            address = st.text_input("Cole o link do vídeo que você gostou", max_chars=300, placeholder="https://youtu.be/...")
            listed = st.selectbox("Ou escolha um da lista pronta", data["library"], index=None, placeholder="Digite para procurar",
                                  format_func=lambda v: v["name"])
            if st.form_submit_button("Salvar para este exercício", type="primary", width="stretch"):
                old = saved["name"] if saved else None
                try:
                    row = clean_video(exercise, group_of(exercise) or "Meus vídeos", address or (listed or {}).get("url", ""), data["videos"], old)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.session_state.store.save_video(row, old)
                    st.session_state.pop(other, None)
                    done("Vídeo salvo para este exercício.", "videos")
        if found and st.button("← Voltar ao vídeo de antes", key=f"keep-{exercise}"):
            st.session_state.pop(other, None)
            st.rerun()


ONLY = "Só quero…"


def ready_to_start(items, chosen, day):
    """Antes de começar: o que o treino trabalha e o que tem nele."""
    st.html(visual.day_panel(day_title(chosen), focus(items, chosen), items))
    guides = [(item["exercise"], execucao.guide(item["exercise"])) for item in items]
    if any(guide and guide["tile"] for _, guide in guides):
        with st.expander("Ver os exercícios de hoje em desenho"):
            with st.container(horizontal=True, key="gallery-today"):
                for name, guide in guides:
                    if guide and guide["tile"]:
                        with st.container(width=150):
                            st.image(guide["tile"], caption=name, width="stretch")
            st.caption(execucao.CREDIT)
    if st.button("Vamos treinar", type="primary", icon=":material/fitness_center:", width="stretch"):
        st.session_state[f"started-{day}"] = True
        st.rerun()
    st.caption("Dor no peito, falta de ar ou tontura forte? Pare e ligue 192.")
    safety()
    encourage(day)
    music()


STYLES = {"Eletrônica": "treino eletronica", "Rock": "rock treino", "Funk": "funk treino", "Sertanejo": "sertanejo academia",
          "Hip-hop": "hip hop workout", "Gospel": "gospel treino"}


def music():
    """Abre a busca no aplicativo de música da pessoa. O app não se conecta à conta dela."""
    with st.expander("Música para treinar", icon=":material/headphones:"):
        style = st.pills("Que ritmo hoje?", list(STYLES), default="Eletrônica", required=True, key="music-style")
        search = quote_plus(STYLES[style])
        with st.container(horizontal=True):
            st.link_button("Abrir no Spotify", f"https://open.spotify.com/search/{search.replace('+', '%20')}/playlists")
            st.link_button("Abrir no YouTube Music", f"https://music.youtube.com/search?q={search}")
        st.caption("Escolha a lista, dê play e volte para cá. A música continua no outro aplicativo.")


def day_title(name):
    return name if len(name) > 2 else f"Treino {name}"


def training(data, day):
    plan = data["plans"][0] if data["plans"] else None
    current = next((w for w in data["workouts"] if w["date"] == day.isoformat()), None)
    checkin = next((c for c in data["checkins"] if c["date"] == day.isoformat()), None)
    entries = current["entries"] if current else []
    waiting = confirm_tell(checkin, day)

    options = [*days(plan["items"]), ONLY, "Avulso"] if plan else [ONLY, "Avulso"]
    resumed = split_areas((current or {}).get("plan_day"))  # já começou hoje um treino só de algumas partes
    suggested = original = next_day(plan["items"], data["workouts"], day) if plan else "Avulso"
    if plan and not entries:
        suggested = best_day(plan["items"], original, checkin, data["library"])
    if resumed:
        suggested = original = ONLY
    header = st.container()
    with st.container(horizontal=True):
        if not waiting:
            with st.popover(f"Hoje: {FEELINGS[checkin['feeling']].lower()}" if checkin else "Como estou hoje?",
                            icon=":material/mood:"):
                how_i_am(checkin, day)
        with st.popover("Trocar treino", icon=":material/swap_horiz:"):
            chosen = st.segmented_control("Qual treino fazer?", options, default=suggested, required=True,
                                          key=f"day-{day}-{plan['used_at'] if plan else ''}-{suggested}")
            areas = st.pills(f"O que você quer treinar hoje? Até {MAX_AREAS}", list(AREAS), selection_mode="multi", default=resumed,
                             key=f"only-{day}") if chosen == ONLY else []
    if suggested != original:
        st.info(f"Hoje sugiro o treino **{suggested}** em vez do **{original}**, por causa da dor que você marcou.")
    source = plan["items"] if plan else []
    if chosen == ONLY:
        if not areas:
            header.subheader("Só quero…", anchor=False)
            st.info("Toque em **Trocar treino** e escolha o que quer treinar: peito, costas, ombros, braços, pernas ou abdômen.")
            show_entries(current, entries)
            return
        source = only(areas, data["profile"])
        if not source:
            st.warning("Estas partes costumam exigir uma região com dor que você informou. Escolha outra.")
            return
        chosen = source[0]["day"]
    today_plan = adapt_day(source, chosen, checkin, data["library"])
    items = today_plan["items"]
    starting = items and not entries and not st.session_state.get(f"started-{day}")
    if not starting:  # antes de começar, o painel já traz o nome do treino
        header.subheader(day_title(chosen), anchor=False)
    if today_plan["title"] and today_plan["title"] != "Treino completo" and (chosen != "Avulso" or checkin.get("alert")):
        box = st.error if checkin.get("alert") else st.warning
        box(f"**{today_plan['title']}.** {today_plan['text']}")
        if not items:
            show_entries(current, entries)
            return

    if starting:
        soon = next((r for r in especialistas.referrals(data["profile"], data["checkins"], data["workouts"], data["privacy"], day)
                     if r["level"] == "soon"), None)
        if soon:
            st.warning(f"**{soon['title']}.** {soon['why']} **Procure: {soon['who'].lower()}.**")
        ready_to_start(items, chosen, day)
        return

    register, extras = st.container(), st.container()  # registrar vem antes; troca e vídeo ficam logo abaixo
    counts = {}
    for entry in entries:
        counts[entry["exercise"]] = counts.get(entry["exercise"], 0) + 1
    if items:
        planned = {item["exercise"] for item in items}
        for item in items:  # uma troca feita hoje conta para o exercício da ficha
            swapped = sum(counts.get(name, 0) for name in alternatives(item["exercise"]) if name not in planned)
            counts[item["exercise"]] = counts.get(item["exercise"], 0) + swapped
        targets = {item["exercise"]: advise(data["workouts"], item, checkin, day)["sets"] for item in items}
        pending = next((name for name, sets in targets.items() if counts.get(name, 0) < sets), None)
        progress_bar = header.empty()
        if not pending:
            finished(entries, data, day)
            pending = items[-1]["exercise"]
        names = [item["exercise"] for item in items]
        latest = entries[-1]["exercise"] if entries else None  # continua no exercício em andamento, mesmo fora da ordem
        doing = latest if latest in names else next((name for name in names if latest in alternatives(name)), None)
        if doing and counts.get(doing, 0) < targets[doing]:
            pending = doing
        exercise = register.selectbox(
            "Exercício", names, index=names.index(pending), key=f"exercise-{chosen}-{pending}-{len(entries)}",
            format_func=lambda name: f"{name} ({counts.get(name, 0)}/{targets[name]})")
        progress_bar.html(visual.loaded_bar([counts.get(name, 0) for name in names], [targets[name] for name in names], names.index(exercise)))
        item = next(i for i in items if i["exercise"] == exercise)
        others = [name for name in alternatives(exercise) if not hurts(name, checkin, data["library"])]
        if others:
            with extras, st.popover("Aparelho ocupado? Trocar"):
                swap = st.selectbox("Trocar só por hoje", [exercise, *others], key=f"swap-{exercise}",
                                    format_func=lambda name: "Não trocar" if name == exercise else name)
            if swap != exercise:
                st.caption("É parecido, não igual. Comece leve e ajuste a carga.")
                item = item | {"exercise": swap}
    else:
        used = exercises(data["workouts"])
        exercise = register.selectbox("Exercício", list(dict.fromkeys([*used, *CATALOG, *(v["name"] for v in data["library"] if v["muscle"] not in NOT_EXERCISES)])), index=None,
                                placeholder="Escolha ou digite um novo", accept_new_options=True)
        if not exercise or not exercise.strip():
            show_entries(current, entries)
            return
        item = {"exercise": exercise.strip()[:100], "sets": 3, "reps": "8-12"}

    exercise = item["exercise"]
    tip = advise(data["workouts"], item, checkin, day)
    made = sum(entry["exercise"] == exercise for entry in entries)
    register.html(visual.current_move(exercise, made + 1, tip["sets"], tip["reps"]))
    register.markdown(f"**{tip['title']}.** {tip['text']}")
    with register:
        how_to(data, exercise, day)
    with extras:
        music()
        st.caption("Sugestão geral baseada nos seus registros. Não substitui um profissional.")

    last = next((e for e in reversed(entries) if e["exercise"] == exercise), None)
    with register, st.container(key="set-form"), st.form(f"set-{exercise}-{len(entries)}"):
        with st.container(horizontal=True, key="load"):
            reps = st.number_input("Repetições", 1, 300, last["reps"] if last else int(item["reps"].split("-")[-1]))
            kilos = st.number_input("Carga (kg)", 0.0, 1000.0, float(last["loadKg"] if last else tip["load"] or 0), 0.5, format="%0.1f")
        rir = st.segmented_control("Quantas ainda dava para fazer?", [0, 1, 2, 3, 4, 5], format_func=lambda value: "5+" if value == 5 else str(value),
                                   width="stretch", help="Repetições que sobraram. Zero é quando não dava mais nenhuma. Ajuda a decidir quando "
                                                         "subir a carga. Não sabe? Deixe sem marcar.")
        if st.form_submit_button("Salvar série", type="primary", width="stretch"):
            entry = {"exercise": exercise, "reps": int(reps), "loadKg": round(float(kilos), 2)}
            if rir is not None:
                entry["rir"] = rir
            now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
            # Relê o treino de hoje: outra aba ou o celular pode ter salvado séries.
            current = next((w for w in st.session_state.store.workouts() if w["date"] == day.isoformat()), None)
            entries = current["entries"] if current else []
            row = {"id": current["id"], "started_at": current["started_at"]} if current else {"id": str(uuid4()), "started_at": now}
            plan_day = chosen if chosen != "Avulso" else (current or {}).get("plan_day")
            st.session_state.store.save_workout(
                row | {"date": day.isoformat(), "completed_at": now, "entries": [*entries, entry], "plan_day": plan_day})
            done("Série salva.", "workouts")
    with register:
        rest(data, current)
    show_entries(current, entries)


def show_entries(current, entries):
    if not entries:
        st.caption("Cada série é salva na hora; não precisa concluir o treino.")
        return
    st.subheader("Séries de hoje", anchor=False)
    for number, entry in enumerate(entries, 1):
        st.text(f"{number}. {entry['exercise']} · {describe(entry)}")
    if st.button("Apagar a última série"):
        store = st.session_state.store
        if len(entries) == 1:
            store.delete_workout(current["id"])
        else:
            keys = ("id", "date", "started_at", "completed_at", "plan_day")
            store.save_workout({key: current.get(key) for key in keys} | {"entries": entries[:-1]})
        done("Última série apagada.", "workouts")


# ---------- bicicleta, esteira e outras ----------

def save_activity(day, kind, minutes, effort):
    st.session_state.store.save_cardio({"id": str(uuid4()), "date": day.isoformat(), "kind": kind, "minutes": minutes, "effort": effort})


def activities(data, day):
    st.subheader("Fez mais alguma coisa?", anchor=False)
    rows = [c for c in data["cardio"] if c["date"] == day.isoformat()]
    for row in rows:
        with st.container(horizontal=True, vertical_alignment="center"):
            st.text(f"{row['kind']} · {row['minutes']} min · {EFFORT[row['effort']].lower()}")
            if st.button("Apagar", key=f"cardio-{row['id']}"):
                st.session_state.store.delete_cardio(row["id"])
                done("Atividade apagada.", "cardio")
    liked = (data["profile"] or {}).get("cardio") or []
    with (st.expander("➕ Adicionar bicicleta, esteira ou outra atividade" if not rows else "➕ Adicionar outra atividade"),
          st.form(f"cardio-{len(rows)}")):
        kind = st.selectbox("O que você fez?", list(dict.fromkeys([*liked, *CARDIO])), accept_new_options=True,
                            help="Não está na lista? Digite o nome.")
        minutes = st.number_input("Quantos minutos?", 1, 600, 30, 5)
        effort = st.radio("Esforço", list(EFFORT), index=1, format_func=EFFORT.get, horizontal=True)
        if st.form_submit_button("Salvar atividade", type="primary", width="stretch"):
            save_activity(day, (kind or "").strip()[:40] or "Outra", int(minutes), effort)
            done("Atividade salva.", "cardio")
    if data["cardio"]:
        st.caption(cardio_week(data["cardio"], day))


# ---------- meu dia ----------

def my_day(data, day):
    saved = next((c for c in data["checkins"] if c["date"] == day.isoformat()), None)
    if saved:
        st.success(f"Hoje você marcou: {FEELINGS[saved['feeling']]}. Pode corrigir abaixo.")
    with st.form("checkin"):
        feeling = st.radio("Como você está hoje?", list(FEELINGS), format_func=FEELINGS.get, horizontal=True,
                           index=list(FEELINGS).index(saved["feeling"]) if saved else 2)
        left, right = st.columns(2)
        weight = left.number_input("Peso (kg), se pesou", 20.0, 400.0, _number(saved, "weight_kg"), 0.1, placeholder="Opcional")
        sleep = right.number_input("Horas de sono", 0.0, 24.0, _number(saved, "sleep_hours"), 0.5, placeholder="Opcional")
        with st.expander("Medidas, a cada 2 semanas"):
            st.caption("Meça sempre do mesmo jeito: cintura na altura do umbigo, sem apertar; pescoço logo abaixo do pomo de adão.")
            waist = st.number_input("Cintura (cm)", 40.0, 250.0, _number(saved, "waist_cm"), 0.5, placeholder="Opcional")
            neck = st.number_input("Pescoço (cm)", 20.0, 80.0, _number(saved, "neck_cm"), 0.5, placeholder="Opcional")
            hip = _number(saved, "hip_cm")
            if (data["profile"] or {}).get("sex") == "female":
                hip = st.number_input("Quadril (cm)", 50.0, 250.0, hip, 0.5, placeholder="Opcional")
        areas = st.pills("Onde dói hoje? Deixe vazio se nada dói", list(PAIN_AREAS), selection_mode="multi",
                         default=[a for a in (saved or {}).get("pain_areas") or [] if a in PAIN_AREAS])
        other = st.checkbox("Dor em outro lugar ou outro sintoma",
                            value=bool(saved and saved["pain"] and not saved.get("pain_areas")))
        alert = st.checkbox("Dor no peito, falta de ar, desmaio ou tontura forte", value=bool(saved and saved.get("alert")))
        note = st.text_input("Quer contar mais alguma coisa?", value=(saved or {}).get("note") or "", max_chars=500, placeholder="Opcional")
        if st.form_submit_button("Salvar meu dia", type="primary", width="stretch"):
            st.session_state.store.save_checkin({
                "date": day.isoformat(), "feeling": feeling, "weight_kg": weight, "sleep_hours": sleep,
                "pain": bool(areas or other or alert), "pain_areas": list(areas), "alert": alert,
                "waist_cm": waist, "neck_cm": neck, "hip_cm": hip, "note": note.strip() or None})
            done("Seu dia foi salvo.", "checkins")


def _number(row, key):
    return float(row[key]) if row and row.get(key) is not None else None


# ---------- evolução ----------

def line(rows, field, title):
    name = re.sub(r"([().\[\]])", r"\\\1", field)
    tips = [alt.Tooltip("Data:T", format="%d/%m/%Y"), alt.Tooltip(f"{name}:Q", title=field)]
    if "Séries" in rows[0]:
        tips.append("Séries:N")
    st.altair_chart(
        alt.Chart(alt.Data(values=rows)).mark_line(color=COLOR, strokeWidth=2, point={"size": 70, "color": COLOR})
        .encode(x=alt.X("Data:T", title=None, axis=alt.Axis(format="%d/%m", grid=False, labelOverlap=True)),
                y=alt.Y(f"{name}:Q", title=title, scale=alt.Scale(zero=False, nice=True)), tooltip=tips), width="stretch")


def weekly_bars(rows, field, axis):
    st.altair_chart(
        alt.Chart(alt.Data(values=rows)).mark_bar(color=COLOR, size=16, cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(x=alt.X("Semana:N", title="Semana iniciada em", sort=None, axis=alt.Axis(labelAngle=0, labelOverlap=True)),
                y=alt.Y(f"{field}:Q", title=None, axis=axis),
                tooltip=[alt.Tooltip("Semana:N", title="Semana de"), f"{field}:Q"]), width="stretch")


def progress(data, day, demo):
    workouts, checkins = data["workouts"], data["checkins"]
    plan = data["plans"][0] if data["plans"] else None
    now, before = week_summary(workouts, data["cardio"], plan["items"] if plan else [], day)
    st.markdown(f"**{now}**")
    if before:
        st.caption(before)
    if not workouts and not checkins and not data["cardio"]:
        st.info("Registre um treino ou o seu dia para ver a evolução aqui.")
        safety()
        return
    recent = [w for w in workouts if w["date"] > (day - timedelta(days=28)).isoformat()]
    weights = [c for c in checkins if c.get("weight_kg") is not None]
    totals = st.container(horizontal=True, gap="large")
    totals.metric("Treinos em 28 dias", len(recent), width="content")
    totals.metric("Séries em 28 dias", sum(len(w["entries"]) for w in recent), width="content")
    totals.metric("Último peso", f"{float(weights[0]['weight_kg']):.1f} kg".replace(".", ",") if weights else "—", width="content")

    week = (day - timedelta(days=6)).isoformat()
    totals.metric("Cardio em 7 dias", f"{sum(c['minutes'] for c in data['cardio'] if c['date'] >= week)} min", width="content")

    specialists(data, day)
    st.subheader("O que ajustar")
    notes = review(workouts, checkins, plan["items"] if plan else [], day)
    for title, text in notes:
        st.warning(f"**{title}.** {text}")
    if not notes:
        st.caption("Nada pede ajuste agora. Siga a ficha e registre RIR para receber sugestões de carga.")
    with st.expander("Pedir uma análise para a IA"):
        st.write("Copie o texto e cole no Claude. Ele leva sua ficha, treinos, sono, peso e observações das últimas 4 semanas.")
        st.code(ai_summary(workouts, checkins, plan, day, data["profile"], data["cardio"]), language=None, wrap_lines=True, height=160)

    if workouts:
        st.subheader("Carga por exercício")
        exercise = st.selectbox("Exercício", exercises(workouts), key="progress-exercise")
        line(load_history(workouts, exercise), "Maior carga (kg)", "Maior carga do dia (kg)")
    if weights:
        st.subheader("Peso")
        line([{"Data": c["date"], "Peso (kg)": float(c["weight_kg"])} for c in reversed(weights)], "Peso (kg)", "Peso (kg)")
    waists = [c for c in reversed(checkins) if c.get("waist_cm") is not None]
    if waists:
        st.subheader("Cintura")
        line([{"Data": c["date"], "Cintura (cm)": float(c["waist_cm"])} for c in waists], "Cintura (cm)", "Cintura (cm)")
        reading = measures_reading(checkins, day)
        if reading:
            st.write(reading)
        estimates = [value for c in waists if (value := body_fat(data["profile"], c)) is not None]
        if estimates:
            trend = f", antes {estimates[0]:.0f}%" if len(estimates) > 1 else ""
            st.caption(f"Gordura corporal estimada pela fita: cerca de {estimates[-1]:.0f}%{trend}. A conta pode errar alguns pontos; "
                       "olhe a tendência, não o número.")
    if workouts:
        st.subheader("Treinos por semana")
        weekly_bars(weekly_counts(workouts, day), "Treinos", alt.Axis(tickMinStep=1, format="d"))
    if data["cardio"]:
        st.subheader("Bicicleta, esteira e outras")
        weekly_bars(weekly_counts(data["cardio"], day, field="minutes", title="Minutos"), "Minutos", alt.Axis(format="d"))
        st.caption(f"Minutos por semana. {cardio_week(data['cardio'], day)}")

    st.subheader("Histórico")
    felt = {c["date"]: FEELINGS[c["feeling"]] for c in checkins}
    rows = [{"Data": datetime.fromisoformat(w["date"]).date(), "Exercício": name,
             "Feito": ", ".join(describe(e) for e in w["entries"] if e["exercise"] == name), "Como estava": felt.get(w["date"], "")}
            for w in workouts for name in dict.fromkeys(e["exercise"] for e in w["entries"])]
    rows += [{"Data": datetime.fromisoformat(c["date"]).date(), "Exercício": c["kind"],
              "Feito": f"{c['minutes']} min, {EFFORT[c['effort']].lower()}", "Como estava": felt.get(c["date"], "")} for c in data["cardio"]]
    rows.sort(key=lambda row: row["Data"], reverse=True)
    st.dataframe(rows, hide_index=True, width="stretch",
                 column_config={"Data": st.column_config.DateColumn(format="DD/MM/YYYY")})
    if workouts and not demo:
        st.download_button("Baixar treinos para o PC", export_document(workouts[:500]),
                           f"treinos-academia-{day}.json", "application/json")


# ---------- vídeos ----------

def video_page(data):
    gallery(data)
    st.subheader("Vídeos", anchor=False)
    profile = data["profile"]
    if profile:
        automatic = profile.get("auto_videos") is not False
        wanted = st.toggle(f"Vídeos automáticos do {CHANNEL} (recomendado)", automatic, key="auto-videos",
                           help="Cada exercício já vem com o vídeo pronto. Desligue para usar só os seus.")
        if wanted != automatic:
            st.session_state.store.save_profile(profile | {"auto_videos": wanted})
            done("Vídeos automáticos ligados." if wanted else "Agora aparecem só os seus vídeos.")
    if data["library"]:
        watch(data)
    else:
        st.info("Sua biblioteca de vídeos está vazia. Adicione o primeiro abaixo.")
    muscles = list(dict.fromkeys([*GROUPS, *(v["muscle"] for v in data["videos"])]))
    with st.expander("➕ Adicionar um vídeo", expanded=not data["videos"]), st.form(f"video-new-{len(data['videos'])}"):
        name = st.text_input("Nome do vídeo", max_chars=100, help="Com o mesmo nome do exercício da ficha, ele também aparece na aba Treino.")
        muscle = st.selectbox("Grupo do vídeo", muscles, index=None, placeholder="Escolha ou digite", accept_new_options=True)
        link = st.text_input("Link do YouTube", max_chars=300, placeholder="https://youtu.be/...")
        if st.form_submit_button("Adicionar vídeo", type="primary", width="stretch"):
            keep_video(data, name, muscle, link)
    if data["videos"]:
        with st.expander("Corrigir ou apagar um vídeo"):
            row = st.selectbox("Qual vídeo?", data["videos"], index=None, placeholder="Escolha", format_func=lambda v: v["name"],
                               key=f"video-edit-{len(data['videos'])}-{hash(json.dumps(data['videos']))}")
            if row:
                with st.form(f"video-{row['name']}"):
                    name = st.text_input("Nome", row["name"], max_chars=100)
                    muscle = st.selectbox("Grupo muscular", muscles, index=muscles.index(row["muscle"]), accept_new_options=True)
                    link = st.text_input("Link", row["url"], max_chars=300)
                    if st.form_submit_button("Salvar correção", type="primary", width="stretch"):
                        keep_video(data, name, muscle, link, row["name"])
                if st.button("Apagar vídeo", width="stretch"):
                    st.session_state.store.delete_video(row["name"])
                    done("Vídeo apagado da sua lista.", "videos")
    st.caption("Vídeos do YouTube pertencem aos seus autores. O app não tem parceria com eles nem ganha com as visualizações.")


def keep_video(data, name, muscle, link, old=None):
    try:
        row = clean_video(name, muscle, link, data["videos"], old)
    except ValueError as exc:
        st.error(str(exc))
    else:
        st.session_state.store.save_video(row, old)
        done("Vídeo salvo.", "videos")


def watch(data):
    term = st.text_input("Procurar", placeholder="Exemplo: rosca, agachamento, alongamento").strip().casefold()
    muscles = list(dict.fromkeys(v["muscle"] for v in data["library"]))
    if term:
        rows = [v for v in data["library"] if term in v["name"].casefold() or term in v["muscle"].casefold()]
    else:
        muscle = st.selectbox("Grupo", muscles)
        rows = [v for v in data["library"] if v["muscle"] == muscle]
    if not rows:
        st.caption("Nenhum vídeo com esse nome.")
        return
    chosen = st.selectbox(f"Vídeo ({len(rows)})", rows, index=None, placeholder="Escolha para assistir",
                          format_func=lambda v: v["name"])
    if chosen:  # só carrega o YouTube quando a pessoa pede
        st.video(chosen["url"])


# ---------- ficha ----------

def plan_page(data, day):
    plan, profile = data["plans"][0], data["profile"]
    if not profile:
        st.info("Para uma ficha feita para você, abra as opções de treino no fim desta aba e faça a entrevista.")
    st.subheader(plan["name"])
    growth = grow_plan(plan, data["workouts"], data["checkins"], profile, day)
    if growth and growth["answer"] == "yes":
        with st.container(border=True):
            st.markdown(f"**{growth['title']}**")
            st.write(growth["reason"])
            st.write(f"Muda só: {', '.join(growth['exercises'])}.")
            if st.button("Aplicar", type="primary", width="stretch"):
                update_plan(plan, growth["items"])
                done("Ficha atualizada. Os exercícios principais agora têm 3 séries.", "plans")
    elif growth:
        st.caption(f"**{growth['title']}.** {growth['reason']}")
    with st.expander("Editar esta ficha"):
        st.caption("Mude séries, troque exercícios, apague ou acrescente linhas. Depois, salve.")
        rows = [{"Dia": i["day"], "Exercício": i["exercise"], "Séries": i["sets"], "Repetições": i["reps"]} for i in plan["items"]]
        edited = st.data_editor(rows, num_rows="dynamic", hide_index=True, width="stretch", key=f"plan-{plan['id']}-{plan['used_at']}",
                                column_config={"Séries": st.column_config.NumberColumn(min_value=1, max_value=20, step=1)})
        name = st.text_input("Nome da ficha", plan["name"], max_chars=80)
        if st.button("Salvar ficha", type="primary"):
            try:
                items = clean_plan(edited)
            except ValueError as exc:
                st.error(str(exc))
            else:
                update_plan(plan, items, name.strip())
                done("Ficha salva.", "plans")
    show_items(plan["items"])

    if profile:
        with st.expander("Como treinar melhor"):
            show_tips(profile)
    with st.expander("O que é e para que serve esta ficha"):
        if plan["name"] in METHODS:
            show_method(plan["name"])
        else:
            st.write("Esta ficha foi feita ou renomeada por você. Veja o que cada dia trabalha:")
        for name in days(plan["items"]):
            st.markdown(f"- **{name}:** {focus(plan['items'], name) or 'exercícios escolhidos por você'}")
    with st.expander("Técnicas avançadas, explicadas"):
        st.caption("Opcionais. Use só se já treina com regularidade, uma por treino e nunca com dor.")
        for name, info in TECHNIQUES.items():
            st.markdown(f"**{name}**")
            explain(info)
    if profile:
        with st.expander("Alimentação"):
            show_food(data, day)

    st.subheader("Quero mudar de treino")
    verdict = should_change(plan, data["workouts"], data["checkins"], profile, day)
    box = {"yes": st.success, "adjust": st.warning, "no": st.info}[verdict["answer"]]
    box(f"**{verdict['title']}.** {verdict['action']}")
    for reason in verdict["reasons"]:
        st.markdown(f"- {reason}")
    if measures_reading(data["checkins"], day) is None:
        st.caption("Para eu considerar suas medidas, registre a cintura em Meu dia pelo menos duas vezes, com 2 semanas de intervalo.")
    st.caption("São regras gerais, não uma avaliação profissional. A decisão é sua.")

    with st.expander("Mudar mesmo assim" if verdict["answer"] == "no" else "Ver opções de treino"):
        choices = {"Sugestão pelo meu perfil": None} | {name: name for name in ALL_TEMPLATES}
        if data["plans"][1:]:
            choices["Uma ficha que já usei"] = "old"
        choice = st.radio("O que você quer usar?", list(choices),
                          format_func=lambda name: f"{name} · avançado" if name in ADVANCED else name)
        if choices[choice] is None:
            changed = interview(profile, "Atualizar perfil", data["checkins"])
            if changed:
                save_answers(changed, data, day)
                done("Perfil atualizado.")
            if profile:
                proposal(data, "Usar a ficha sugerida", day)
        elif choices[choice] == "old":
            old = st.selectbox("Ficha", data["plans"][1:],
                               format_func=lambda p: f"{p['name']} (usada em {p['used_at'][8:10]}/{p['used_at'][5:7]})")
            show_items(old["items"])
            if st.button("Usar esta ficha", disabled=not medical_gate(data)):
                begin(data, old["name"], old["items"], old["id"])
                done("Ficha trocada.")
        else:
            show_method(choice)
            allowed = medical_gate(data)
            warning = method_warning(choice, profile, data["checkins"], day)
            if warning:
                (st.error if warning[0] == "stop" else st.warning)(warning[1])
                allowed = allowed and warning[0] == "warn" and st.checkbox("Entendi o risco e quero usar mesmo assim", key=f"risk-{choice}")
            if st.button("Usar este modelo", disabled=not allowed):
                begin(data, choice, ALL_TEMPLATES[choice])
                done("Ficha trocada. O treino de hoje já mudou.")
            show_items(ALL_TEMPLATES[choice])


def explain(info):
    st.markdown(f"**O que é:** {info['what']}  \n**Para quem:** {info['who']}")
    st.link_button(f"Ver {CHANNEL} explicando", f"{CHANNEL_URL}/search?query={quote_plus(info['search'])}")


def show_method(name):
    if name in METHODS:
        explain(METHODS[name])


# ---------- página ----------

st.set_page_config(page_title=ajuda.APP, page_icon=str(ICON) if ICON.exists() else None, layout="centered")
st.html(visual.CSS)
if "store" not in st.session_state:
    login()
    st.stop()

store = st.session_state.store
if type(store) not in (Cloud, Demo):  # sessão aberta antes de uma atualização
    st.session_state.pop("data", None)
    try:
        store = Cloud(*settings(), refresh=store.refresh_token) if store.refresh_token else Demo(today())
    except CloudError as exc:
        forget(str(exc))
        st.rerun()
    if isinstance(store, Cloud) and store.needs_code:
        enter(store, st.session_state.get("remember", False))
    st.session_state.store = store
demo = isinstance(store, Demo)


def open_page(name):
    st.session_state.page = name


with st.container(horizontal=True, vertical_alignment="center", key="topbar"):
    with st.popover("Menu", icon=":material/menu:", key=f"menu-{st.session_state.get('page')}"):
        update = st.button("Atualizar", width="stretch")
        st.button("Como usar", width="stretch", on_click=open_page, args=("ajuda",))
        st.button("Modo inteligente", width="stretch", on_click=open_page, args=("inteligente",))
        st.button("Conta e privacidade", width="stretch", on_click=open_page, args=("conta",))
        exit_app = st.button("Sair", width="stretch")
    st.markdown(ajuda.APP)
if update:
    st.session_state.pop("data", None)
if exit_app:
    leave()
if demo:
    st.warning("Demonstração: os dados são fictícios e nada é salvo.")
if st.session_state.get("toast"):
    st.toast(st.session_state.pop("toast"))
try:
    data, day = load(), today()
    if not demo:
        write_cookie(store.refresh_token if st.session_state.get("remember") else "")
        key = own_key()
        write_cookie(f"{_owner()}.{key}" if key and st.session_state.get("remember") else "", AI_COOKIE, 180)
    if st.session_state.get("page") == "ajuda":
        st.button("← Voltar ao treino", on_click=open_page, args=(None,))
        st.subheader("Como usar")
        how_to_use()
        safety(expanded=True)
        questions()
        st.stop()
    if st.session_state.get("page") == "inteligente":
        st.button("← Voltar ao treino", on_click=open_page, args=(None,))
        smart_page(data)
        st.stop()
    if st.session_state.get("page") == "conta":
        st.button("← Voltar ao treino", on_click=open_page, args=(None,))
        conta.page(store, data, day, demo=demo, reload=done, leave=leave)
        st.stop()
    if not demo and not conta.accepted(data["privacy"]):
        conta.consent(store, done, leave)
        st.stop()
    if not data["plans"]:
        welcome(data, day)
        st.stop()
    tabs = st.tabs([":material/fitness_center: Treino", ":material/favorite: Meu dia", ":material/trending_up: Evolução",
                    ":material/assignment: Ficha", ":material/menu_book: Exercícios"])
    with tabs[0]:
        if data["profile"] and data["profile"].get("limitation") and not conta.cleared(data["privacy"]):
            medical_reminder(data)
        back = ajuda.welcome_back(data["workouts"], day)
        if back:
            st.info(back, icon="👋")
        remind = not demo and conta.needs_copy(data["workouts"], data["privacy"], day)
        started = any(w["date"] == day.isoformat() for w in data["workouts"])
        if remind and not started:
            copy_reminder(data)
        if not paused(data):
            training(data, day)
            activities(data, day)
        if not data["workouts"]:
            with st.expander("Como usar o app", expanded=True):
                how_to_use()
        if remind and started:  # no meio do treino, o aviso não disputa espaço com as séries
            copy_reminder(data)
    with tabs[1]:
        my_day(data, day)
    with tabs[2]:
        progress(data, day, demo)
    with tabs[3]:
        plan_page(data, day)
    with tabs[4]:
        video_page(data)
except SignedOut as exc:
    forget(str(exc))
    st.rerun()
except CloudError as exc:
    st.error(str(exc))
if not demo:
    st.caption(f"Academia sem internet? Use o [app reserva]({OFFLINE_APP}): ele envia depois.")
