"""Textos que explicam o app: os dois modos, perguntas e respostas e mensagens de incentivo."""
from __future__ import annotations

from datetime import date

APP = "Anilha"  # nome mostrado às pessoas; os endereços e os nomes internos continuam os antigos

KEY_PAGE = "https://aistudio.google.com/apikey"

# Só entra número conferido na fonte. São associações: ajudam a motivar, não prometem resultado.
MESSAGES = [
    ("De 30 a 60 minutos de musculação por semana já estão ligados a um risco de morte 10% a 20% menor.",
     "Momma e colegas, 2022", "https://pubmed.ncbi.nlm.nih.gov/35228201/"),
    ("Pernas fortes valem ouro: em estudos com quase 2 milhões de pessoas, quem tinha mais força nas pernas teve risco de morte 14% menor.",
     "García-Hermoso e colegas, 2018", "https://pubmed.ncbi.nlm.nih.gov/29425700/"),
    ("Levantadores de peso de 85 anos tinham a mesma potência nas pernas de pessoas de 65 que não treinavam. Vinte anos de vantagem.",
     "Pearson e colegas, 2002", "https://read.qxmd.com/read/12131263/muscle-function-in-elite-master-weightlifters"),
    ("Em pessoas com risco alto de diabetes, mudar a alimentação e se exercitar reduziu os casos em 58%. O remédio testado, em 31%. "
     "Não pare nenhum remédio sem falar com o médico.",
     "Diabetes Prevention Program, 2002", "https://pubmed.ncbi.nlm.nih.gov/11832527/"),
    ("Sem vontade hoje? Faça só o primeiro exercício. Depois você decide se continua.", None, None),
    ("Treino curto também conta. Feito é melhor que perfeito.", None, None),
    ("Você não treina só para hoje. Treina para subir escada, carregar as compras e brincar com os netos.", None, None),
]


def message(day: date) -> tuple[str, str | None, str | None]:
    """Uma mensagem por dia, na ordem."""
    return MESSAGES[day.toordinal() % len(MESSAGES)]


def welcome_back(workouts: list[dict], today: date) -> str | None:
    """Recado de amigo para quem sumiu. Acolhe e orienta a voltar com calma; não cobra."""
    if not workouts:
        return None
    gone = (today - date.fromisoformat(max(w["date"] for w in workouts))).days
    if gone < 10:
        return None
    text = f"**Que bom ver você de novo!** Faz {gone} dias desde o último treino. Acontece, e o que importa é que você voltou. "
    if gone >= 30:
        return text + "Recomece leve, com menos peso e menos séries. O corpo lembra, e a força volta mais rápido do que da primeira vez."
    return text + "Hoje pegue mais leve. Se aconteceu alguma coisa, conte em **Como estou hoje?** e eu ajusto o treino."


MODES = """
| | Modo normal | Modo inteligente |
|---|---|---|
| **Como funciona** | Você toca nos botões | Você fala ou escreve, e ele preenche |
| **Precisa configurar?** | Não | Sim, uma vez, uns 3 minutos |
| **O treino muda?** | Não: as regras são as mesmas | Não: as regras são as mesmas |
"""

STEPS = """
1. Toque no botão abaixo. Ele abre a página do Google. Entre com o seu Gmail.
2. Se aparecerem os termos do Google, leia e aceite.
3. Toque em **Create API key** (Criar chave de API).
4. Toque em copiar. A chave é um código comprido de letras e números. **Não mostre a ninguém**: ela é como uma senha.
5. Volte aqui, cole no campo abaixo e toque em **Testar e ligar**.
"""

FREE = ("O Google tem um plano **gratuito**, com limite de uso. Nesse plano, ele pode usar o que você enviar para melhorar os produtos dele, e "
        "pessoas da equipe podem ler. Por isso, **não conte doença nem dados pessoais por voz**: para isso, use os botões. "
        "Se não quiser pagar nada, não cadastre cobrança na página do Google.")

FAQ = [
    ("Preciso de internet?", "Sim, para este app. Se a academia não tem sinal, use o **app reserva**: ele registra o treino sem internet e envia depois. "
                             "O link fica no fim da tela. Abra uma vez em casa, com internet, antes de precisar."),
    ("É só falar e ele faz tudo, como a Alexa?", "Quase. No modo inteligente você aperta o microfone, fala e envia. Ele preenche e **você confere** antes de "
                                                "salvar. Ele não fica escutando sozinho e não responde por voz."),
    ("Por que não vejo o microfone?", "Porque o modo inteligente está desligado. Abra **Menu → Modo inteligente** e siga os passos."),
    ("O que é essa tal chave?", "É um código que o Google dá para você usar a inteligência artificial dele. Cada pessoa usa a sua, com o limite dela."),
    ("O modo inteligente é pago?", "O Google tem um plano gratuito com limite de uso. O app não cobra nada por isso."),
    ("Onde minha chave fica guardada?", "Só neste navegador. Ela passa pelo app para falar com o Google, mas não vai para o banco de dados. "
                                        "Em outro aparelho, ou depois de tocar em Sair, é preciso colar de novo."),
    ("Sem a chave, perco alguma coisa do treino?", "Não. Ficha, vídeos, cronômetro, ajustes e gráficos funcionam iguais. Você só usa botões em vez da voz."),
    ("A inteligência artificial monta meu treino?", "Não. Ela só entende o que você disse. Quem decide o treino são regras fixas, e o app mostra o motivo."),
    ("O alarme não tocou.", "Ele toca com a tela ligada e o app aberto. Toque em **Ligar som** se aparecer, aumente o volume e desligue o modo silencioso."),
    ("Senti dor. E agora?", "Pare o exercício e marque em **Meu dia** onde dói. Dor no peito, falta de ar, tontura forte ou desmaio: ligue 192 (SAMU)."),
]
