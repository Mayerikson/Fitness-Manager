"""Como se faz cada exercício: desenho, postura, movimento e o que evitar.

Os textos são orientação geral, escritos para este app; um profissional de educação física ainda precisa revisar.
Os desenhos são do RepDB (https://repdb.co), com crédito obrigatório na tela. Veja static/exercicios/LEIA.txt.
"""
from __future__ import annotations

from pathlib import Path

from coach import GROUPS, VIDEO_NAMES

FOLDER = Path(__file__).parent / "static" / "exercicios"
CREDIT = "Desenhos: [Exercise data by RepDB (repdb.co)](https://repdb.co)"

POSTURE = """
1. **Pés firmes** no chão ou no apoio, sem levantar os calcanhares.
2. **Barriga firme**, como se fosse levar um empurrão de leve.
3. **Coluna no formato natural**: nem curvada como um gancho, nem empinada demais.
4. **Ombros longe das orelhas** e pescoço relaxado, olhando para a frente.
5. **Desça devagar**, em 2 a 3 segundos, sem usar impulso.
6. **Respire**: solte o ar na hora da força e puxe o ar na volta.

Se a postura se perde, o peso está alto. Diminua.
"""

# nome: (desenho ou None, como ficar, o movimento, o que evitar)
GUIDE = {
    "Supino reto com barra": (
        "bench-press",
        "Deite com os olhos embaixo da barra e os pés firmes no chão. Junte as escápulas, como quem segura um lápis entre elas. "
        "Mãos um pouco mais abertas que os ombros.",
        "Desça a barra até perto do meio do peito e empurre até esticar os braços.",
        "Abrir os cotovelos em linha reta com os ombros, tirar o quadril do banco e treinar pesado sem alguém por perto."),
    "Supino reto com halteres": (
        "db-bench-press",
        "Deite com os pés firmes no chão e as escápulas juntas. Halteres ao lado do peito, punhos retos.",
        "Empurre os halteres para cima até quase encostar um no outro e desça devagar.",
        "Dobrar os punhos para trás e descer além do que o ombro aceita sem incômodo."),
    "Supino máquina": (
        "chest-press-machine",
        "Ajuste o banco para as pegadas ficarem na altura do meio do peito. Costas e cabeça encostadas, pés no chão.",
        "Empurre até quase esticar os braços e volte devagar, sem deixar as placas baterem.",
        "Desencostar as costas para ganhar força e subir os ombros em direção às orelhas."),
    "Flexão de braço": (
        "push-up",
        "Mãos no chão um pouco mais abertas que os ombros. Corpo em linha reta da cabeça aos calcanhares.",
        "Desça o peito até perto do chão e empurre para subir. Está difícil? Apoie os joelhos ou use um banco.",
        "Deixar o quadril cair ou empinar e olhar para a frente forçando o pescoço."),
    "Supino inclinado com halteres": (
        "incline-db-press",
        "Banco inclinado em cerca de 30 graus. Costas encostadas, escápulas juntas e pés firmes no chão.",
        "Desça os halteres até a lateral do peito e empurre para cima.",
        "Inclinar demais o banco, porque vira exercício de ombro, e arquear muito as costas."),
    "Supino inclinado com barra": (
        "incline-bench-press",
        "Banco inclinado em cerca de 30 graus. Escápulas juntas, pés firmes e mãos um pouco mais abertas que os ombros.",
        "Desça a barra até a parte de cima do peito e empurre até esticar os braços.",
        "Quicar a barra no peito e tirar o quadril do banco."),
    "Supino inclinado máquina": (
        None,
        "Ajuste o banco para as pegadas ficarem na altura da parte de cima do peito. Costas encostadas e pés no chão.",
        "Empurre para cima e para a frente até quase esticar os braços. Volte devagar.",
        "Subir os ombros e desencostar as costas."),
    "Crucifixo máquina": (
        "pec-deck",
        "Ajuste o banco para as mãos ficarem na altura do peito. Costas encostadas e cotovelos um pouco dobrados.",
        "Junte os braços na frente do peito, como em um abraço, e volte devagar.",
        "Abrir demais na volta, a ponto de puxar o ombro, e bater uma pegada na outra."),
    "Crossover": (
        "cable-fly",
        "De pé entre as polias, um pé um pouco à frente. Tronco levemente inclinado e cotovelos um pouco dobrados.",
        "Junte as mãos na frente do corpo e volte devagar até sentir o peito alongar.",
        "Dobrar e esticar os cotovelos, porque vira um empurrão, e balançar o corpo."),
    "Crucifixo com halteres": (
        "db-fly",
        "Deite com os braços para cima, as palmas viradas uma para a outra e os cotovelos um pouco dobrados.",
        "Abra os braços até a altura do peito e feche no mesmo caminho, como em um abraço.",
        "Usar peso alto e descer os braços abaixo da linha do banco."),
    "Remada curvada com barra, pegada pronada": (
        "barbell-row",
        "Pés na largura do quadril, joelhos um pouco dobrados. Leve o quadril para trás e incline o tronco com a coluna reta. "
        "Palmas viradas para você.",
        "Puxe a barra em direção à barriga, levando os cotovelos para trás, e desça devagar.",
        "Curvar as costas e levantar o tronco para dar impulso."),
    "Remada baixa": (
        "seated-cable-row",
        "Sentado, pés no apoio e joelhos um pouco dobrados. Tronco reto e peito aberto.",
        "Puxe até perto do umbigo, juntando as escápulas, e volte devagar até esticar os braços.",
        "Balançar o tronco para a frente e para trás e subir os ombros."),
    "Remada máquina": (
        "chest-supported-machine-row",
        "Ajuste o banco para as pegadas ficarem na altura do peito. Peito no apoio e pés firmes.",
        "Puxe levando os cotovelos para trás, junte as escápulas e volte devagar.",
        "Desencostar o peito do apoio e puxar só com as mãos."),
    "Remada unilateral com halter": (
        "single-arm-db-row",
        "Um joelho e a mão do mesmo lado no banco. Coluna reta, quase paralela ao chão.",
        "Puxe o halter em direção ao quadril e desça devagar. Depois troque de lado.",
        "Girar o tronco para subir o peso e curvar as costas."),
    "Puxada na frente": (
        "lat-pulldown",
        "Sentado, com as coxas presas embaixo do apoio. Mãos mais abertas que os ombros, peito aberto.",
        "Puxe a barra até a parte de cima do peito, levando os cotovelos para baixo. Suba devagar.",
        "Puxar atrás da nuca e jogar o tronco para trás."),
    "Puxada com triângulo": (
        "v-bar-lat-pulldown",
        "Sentado, com as coxas presas embaixo do apoio. Palmas viradas uma para a outra e tronco só um pouco inclinado.",
        "Puxe até a parte de cima do peito, com os cotovelos perto do corpo. Suba devagar até esticar os braços.",
        "Balançar o corpo e encolher os ombros."),
    "Barra fixa assistida": (
        "assisted-pull-ups",
        "Apoie os joelhos ou os pés na plataforma. Mãos um pouco mais abertas que os ombros. Nesta máquina, mais peso ajuda mais.",
        "Suba até o queixo passar das mãos e desça devagar até quase esticar os braços.",
        "Descer solto e dar impulso com as pernas."),
    "Desenvolvimento com halteres": (
        "dumbbell-shoulder-press",
        "Em pé ou sentado, halteres na altura das orelhas. Barriga firme e punhos retos.",
        "Empurre para cima até quase esticar os braços e desça até a altura das orelhas.",
        "Arquear as costas para trás e bater um halter no outro."),
    "Desenvolvimento máquina": (
        "machine-shoulder-press",
        "Ajuste o banco para as pegadas ficarem na altura dos ombros. Costas encostadas e pés no chão.",
        "Empurre para cima até quase esticar os braços e desça devagar.",
        "Desencostar as costas do banco e encolher o pescoço."),
    "Desenvolvimento com barra": (
        "ohp",
        "Em pé, barra na altura da parte de cima do peito, mãos logo fora dos ombros. Barriga e glúteos firmes.",
        "Empurre a barra para cima, tirando a cabeça do caminho, até esticar os braços. Desça devagar.",
        "Dobrar as costas para trás e usar as pernas para dar impulso."),
    "Elevação lateral com halteres": (
        "lateral-raise",
        "Em pé, braços ao lado do corpo e cotovelos um pouco dobrados. Barriga firme.",
        "Levante os braços para os lados até a altura dos ombros e desça devagar.",
        "Balançar o corpo, encolher os ombros e subir acima da linha dos ombros."),
    "Elevação lateral na polia": (
        "cable-lateral-raise",
        "Em pé, de lado para a polia baixa. Segure com a mão mais longe dela e deixe o cotovelo um pouco dobrado.",
        "Levante o braço para o lado até a altura do ombro e desça devagar. Depois troque de lado.",
        "Inclinar o corpo para puxar e deixar o cabo voltar solto."),
    "Rosca direta": (
        "barbell-curl",
        "Em pé, palmas viradas para a frente e cotovelos colados ao corpo. Joelhos soltos.",
        "Dobre os braços e suba a barra até perto do peito. Desça devagar até quase esticar.",
        "Balançar o tronco e levar os cotovelos para a frente."),
    "Rosca alternada": (
        "bicep-curl",
        "Em pé, um halter em cada mão e cotovelos colados ao corpo.",
        "Suba um braço de cada vez até perto do ombro, com a palma virada para cima. O desenho mostra os dois juntos.",
        "Jogar o corpo para o lado e subir com pressa."),
    "Rosca martelo": (
        "hammer-curl",
        "Em pé, palmas viradas uma para a outra, como quem segura um martelo. Cotovelos colados ao corpo.",
        "Suba os halteres sem girar as mãos e desça devagar.",
        "Balançar o corpo e abrir os cotovelos."),
    "Rosca na polia": (
        "cable-curl",
        "Em pé, de frente para a polia baixa. Palmas viradas para cima e cotovelos colados ao corpo.",
        "Puxe a barra até perto do peito e volte devagar, sem deixar o peso descansar.",
        "Inclinar para trás e mexer os cotovelos."),
    "Tríceps na polia": (
        "tricep-pushdown",
        "Em pé, de frente para a polia alta. Cotovelos colados ao corpo e tronco só um pouco inclinado.",
        "Empurre a barra para baixo até esticar os braços e volte até a altura do peito.",
        "Abrir os cotovelos e jogar o peso do corpo sobre a barra."),
    "Tríceps francês": (
        "dumbbell-tricep-extension",
        "Segure um halter com as duas mãos acima da cabeça. Barriga firme e cotovelos apontados para cima.",
        "Dobre os braços e desça o halter atrás da cabeça. Suba até esticar.",
        "Abrir muito os cotovelos e arquear as costas. Segure firme o halter."),
    "Tríceps máquina": (
        "machine-triceps-extension",
        "Costas encostadas e braços apoiados. Alinhe os cotovelos com o eixo da máquina.",
        "Empurre até esticar os braços e volte devagar.",
        "Tirar os braços do apoio e soltar o peso na volta."),
    "Agachamento livre": (
        "squat",
        "Barra apoiada na parte de cima das costas, nunca no pescoço. Pés na largura dos ombros, pontas um pouco para fora. Barriga firme.",
        "Desça como quem vai sentar em uma cadeira, com os joelhos na direção dos pés, e suba empurrando o chão.",
        "Deixar os joelhos caírem para dentro, levantar os calcanhares e curvar as costas. Use as travas de segurança."),
    "Leg press": (
        "leg-press",
        "Costas e quadril colados no encosto. Pés na largura dos ombros, no meio da plataforma.",
        "Solte a trava, desça até onde o quadril não sai do encosto e empurre com o pé inteiro.",
        "Travar os joelhos no fim, tirar o quadril do banco e empurrar os joelhos com as mãos."),
    "Agachamento no hack": (
        "hack-squat",
        "Costas e ombros encostados no apoio. Pés na largura dos ombros, um pouco à frente do corpo.",
        "Solte a trava, desça devagar e suba empurrando com o pé inteiro.",
        "Levantar os calcanhares, juntar os joelhos e travar as pernas no alto."),
    "Agachamento com halter": (
        "db-goblet-squat",
        "Segure um halter com as duas mãos junto ao peito. Pés na largura dos ombros, pontas um pouco para fora.",
        "Desça como quem senta, com o peito aberto, e suba empurrando o chão.",
        "Afastar o halter do corpo, curvar as costas e levantar os calcanhares."),
    "Cadeira extensora": (
        "leg-extension",
        "Costas encostadas. Alinhe os joelhos com o eixo da máquina e deixe o rolo logo acima dos pés.",
        "Estique as pernas, segure 1 segundo e desça devagar.",
        "Chutar com impulso, tirar o quadril do banco e soltar o peso na descida."),
    "Avanço com halteres": (
        "db-lunge",
        "Em pé, halteres ao lado do corpo. Dê um passo longo e mantenha o tronco reto.",
        "Desça até o joelho de trás chegar perto do chão e volte empurrando com o pé da frente. Troque de perna.",
        "Passo curto demais, joelho caindo para dentro e tronco tombando para a frente."),
    "Levantamento terra romeno": (
        "romanian-deadlift",
        "Em pé, barra junto às coxas, pés na largura do quadril. Joelhos só um pouco dobrados e coluna reta.",
        "Leve o quadril para trás e desça a barra rente às pernas até sentir a parte de trás da coxa. Suba levando o quadril para a frente.",
        "Curvar as costas, afastar a barra do corpo e transformar em agachamento."),
    "Elevação pélvica": (
        "hip-thrust",
        "Parte de cima das costas apoiada no banco e barra sobre o quadril, com proteção. Pés firmes no chão.",
        "Suba o quadril até alinhar com o tronco, aperte os glúteos por 1 segundo e desça devagar.",
        "Arquear as costas no alto e empurrar com a ponta dos pés."),
    "Stiff com halteres": (
        "dumbbell-romanian-deadlift",
        "Em pé, halteres na frente das coxas. Joelhos só um pouco dobrados e coluna reta.",
        "Leve o quadril para trás e desça os halteres rente às pernas. Suba levando o quadril para a frente.",
        "Curvar as costas para chegar mais baixo. Pare onde a coluna ainda fica reta."),
    "Cadeira abdutora": (
        "hip-abduction",
        "Sentado, costas encostadas e pernas encostadas nos apoios. Segure nas alças.",
        "Abra as pernas o quanto conseguir sem impulso e feche devagar.",
        "Balançar o tronco e deixar as placas baterem na volta."),
    "Abdução na polia": (
        None,
        "Em pé, de lado para a polia baixa, com a tornozeleira na perna mais longe dela. Segure na máquina para se equilibrar.",
        "Leve a perna para o lado, sem girar o pé, e volte devagar. Depois troque de lado.",
        "Inclinar o corpo para o outro lado para subir mais a perna."),
    "Cadeira flexora": (
        "seated-leg-curl",
        "Costas encostadas e coxas presas pelo apoio. Alinhe os joelhos com o eixo da máquina.",
        "Dobre as pernas, levando os calcanhares para baixo do banco, e volte devagar.",
        "Tirar o quadril do banco e soltar o peso na volta."),
    "Mesa flexora": (
        "leg-curl",
        "Deite de barriga para baixo, com os joelhos logo fora do banco e o rolo perto dos calcanhares.",
        "Dobre as pernas em direção aos glúteos e desça devagar.",
        "Levantar o quadril do banco e puxar com impulso."),
    "Panturrilha em pé": (
        "standing-calf-raise",
        "Ombros embaixo dos apoios e a parte da frente dos pés no degrau. Joelhos quase esticados.",
        "Suba na ponta dos pés, segure 1 segundo e desça até sentir a panturrilha alongar.",
        "Movimento curto e rápido e pés virando para fora."),
    "Panturrilha no leg press": (
        None,
        "Costas no encosto e só a parte da frente dos pés na base da plataforma. Joelhos quase esticados. Mantenha a trava de segurança por perto.",
        "Empurre com a ponta dos pés, segure 1 segundo e volte devagar.",
        "Deixar os pés escorregarem e dobrar os joelhos para ajudar."),
    "Panturrilha sentado": (
        "seated-calf-raise",
        "Sentado, apoio sobre as coxas, perto dos joelhos, e a parte da frente dos pés no degrau.",
        "Suba os calcanhares, segure 1 segundo e desça até alongar.",
        "Puxar com as mãos e fazer com pressa."),
    "Abdominal na polia": (
        "cable-crunch",
        "De joelhos, de frente para a polia alta, com a corda ao lado da cabeça. Quadril parado.",
        "Enrole o tronco, levando os cotovelos em direção às coxas, e volte devagar.",
        "Puxar com os braços e sentar sobre os calcanhares."),
    "Abdominal no solo": (
        "crunches",
        "Deite com os joelhos dobrados e os pés no chão. Mãos leves ao lado da cabeça.",
        "Tire só os ombros do chão, contraindo a barriga, e desça devagar.",
        "Puxar o pescoço com as mãos e subir com impulso."),
    "Abdominal máquina": (
        "machine-seated-crunch",
        "Sentado, costas encostadas, pés firmes e mãos nas pegadas.",
        "Enrole o tronco para a frente usando a barriga e volte devagar.",
        "Puxar com os braços e descer além do confortável."),
}

_NAMES = {name.casefold(): name for name in GUIDE} | {known.casefold(): name for name, known in VIDEO_NAMES.items()}


def guide(exercise: str) -> dict | None:
    """Orientação do exercício, também pelo nome da biblioteca de vídeos. Nada para nomes criados pela pessoa."""
    name = _NAMES.get(exercise.strip().casefold())
    if not name:
        return None
    image, posture, movement, avoid = GUIDE[name]
    return {"name": name, "posture": posture, "movement": movement, "avoid": avoid,
            "image": str(FOLDER / f"{image}.webp") if image else None, "tile": str(FOLDER / f"{image}-p.webp") if image else None}


def by_area(areas: dict) -> dict[str, list[str]]:
    """Exercícios de cada parte do corpo, para achar pelo desenho."""
    return {area: [name for group in groups for name in GROUPS.get(group, [])] for area, groups in areas.items()}
