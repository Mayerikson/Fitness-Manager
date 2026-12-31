"""Aparência do app: estilo para celular e os desenhos feitos em HTML. Todo texto é escapado antes de entrar na página."""
from __future__ import annotations

from html import escape

CSS = """<style>
:root{--ink:#12231e;--leaf:#17694a;--mint:#c5ebaa;--iron:#93a59b;--paper:#fbfcf9;--rule:#d5dfd3}
@media(prefers-color-scheme:dark){:root{--leaf:#2fa574;--paper:#101a17;--rule:#2c3d36;--panel:#1a2b25}}
[data-testid="stHeader"]{background:transparent;pointer-events:none}
[data-testid="stHeader"] :is(button,a){pointer-events:auto}
[data-testid="stMainBlockContainer"]{padding-top:.75rem;padding-bottom:5rem}
[data-testid="InputInstructions"]{display:none}
:is([data-testid^="stBaseButton-primary"],[data-testid^="stBaseButton-secondary"],[data-testid="stPopoverButton"]){min-height:3rem}
h1,h2,h3{letter-spacing:0;line-height:1.05}
.st-key-topbar{min-height:2.75rem}
.st-key-topbar [data-testid="stPopoverButton"]{min-height:2.75rem}
.st-key-topbar>[data-testid="stElementContainer"] [data-testid="stMarkdown"] p{font:700 1.35rem/1 "Barlow Condensed",sans-serif}
/* abas: cinco alvos iguais, ícone em cima do nome */
[data-testid="stTabs"] [role="tablist"]{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:0;position:sticky;top:0;z-index:20;
background:var(--paper)}
[data-testid="stTabs"] [role="tab"]{height:auto;min-height:3.75rem;padding:.35rem 0;margin:0;justify-content:center}
[data-testid="stTabs"] [role="tab"] p{display:flex;flex-direction:column;align-items:center;gap:.15rem;font-size:.82rem;line-height:1.1}
[data-testid="stTabs"] [role="tab"] [data-testid="stIconMaterial"]{font-size:1.55rem}
/* painel do treino */
.day{background:var(--panel,var(--ink));color:#f4faee;border-radius:1.1rem;padding:1.15rem 1.15rem .5rem;font-family:"Barlow",sans-serif}
.day h2{font:700 2.7rem/1 "Barlow Condensed",sans-serif;margin:0;padding:0;color:inherit}
.day .works{margin:.35rem 0 .9rem;font-size:1.05rem;color:var(--mint)}
.moves{list-style:none!important;margin:0!important;padding:0!important}
.moves li{display:flex;justify-content:space-between;align-items:baseline;gap:1rem;padding:.65rem 0!important;margin:0!important;border-top:1px solid #ffffff24;font-size:1.02rem}
.moves b{font:600 1.3rem/1 "Barlow Condensed",sans-serif;white-space:nowrap;font-variant-numeric:tabular-nums}
.plan li{border-color:var(--rule)}
/* a barra ganha uma anilha por exercício concluído */
.bar{display:flex;align-items:center;gap:.75rem;font-family:"Barlow",sans-serif}
.bar .count{font:600 1.15rem/1 "Barlow Condensed",sans-serif;white-space:nowrap}
.bar .rod{flex:1;display:flex;align-items:center;height:3rem;position:relative}
.bar .rod::before{content:"";position:absolute;inset:50% 0 auto 0;height:.42rem;transform:translateY(-50%);border-radius:.2rem;background:var(--iron)}
.bar i{position:relative;flex:1;max-width:1.35rem;height:2.7rem;margin-right:.28rem;border-radius:.28rem;border:2px dashed var(--iron);
background:var(--paper);opacity:.75;overflow:hidden}
.bar i.on{border:0;background:var(--leaf);opacity:1}
.bar i.now{border:2px solid var(--leaf);opacity:1}
.bar i.now::after{content:"";position:absolute;inset:auto 0 0 0;height:var(--part);background:var(--leaf)}
/* exercício em andamento */
.move h3{font:700 2rem/1.05 "Barlow Condensed",sans-serif;margin:0;padding:0}
.move p{margin:.3rem 0 0;font-size:1.05rem}
/* desenhos: duas colunas iguais no celular */
.st-key-gallery>div,.st-key-gallery-today>div{flex:1 1 8rem!important;width:auto!important;max-width:13rem}
.st-key-gallery button p{font-size:.95rem;line-height:1.15}
[data-testid="stImage"] img{border-radius:.7rem}
.st-key-load{flex-wrap:nowrap!important}
.st-key-load>div{flex:1 1 0;min-width:0;width:auto!important}
.st-key-load>div:last-child{flex-grow:1.3}
.st-key-load input{font:700 1.75rem/1 "Barlow Condensed",sans-serif;height:3.4rem;padding:0 0 0 .6rem;font-variant-numeric:tabular-nums}
.st-key-load [data-testid="stNumberInputContainer"]{height:3.5rem}
.st-key-load [data-testid="stNumberInputContainer"] button{width:2.35rem;height:3.4rem}
[class*="st-key-set-"] [data-testid^="stBaseButton-primary"] p{font-size:1.15rem;font-weight:600}
[class*="st-key-set-"] [data-testid="stFormSubmitButton"] button{min-height:3.6rem}
:focus-visible{outline:3px solid #287daa!important;outline-offset:2px}
</style>"""


def moves(items: list[dict], css: str = "moves plan") -> str:
    rows = "".join(f"<li><span>{escape(str(i['exercise']))}</span><b>{int(i['sets'])} × {escape(str(i['reps']))}</b></li>" for i in items)
    return f'<ul class="{css}">{rows}</ul>'


def day_panel(title: str, works: str, items: list[dict]) -> str:
    focus = f'<p class="works">{escape(works[0].upper() + works[1:])}</p>' if works else ""
    return f'<section class="day"><h2>{escape(title)}</h2>{focus}{moves(items, "moves")}</section>'


def loaded_bar(done: list[int], targets: list[int], current: int) -> str:
    """Uma anilha por exercício: cheia quando termina, enchendo no exercício de agora."""
    ready = sum(count >= target for count, target in zip(done, targets, strict=True))
    plates = []
    for index, (count, target) in enumerate(zip(done, targets, strict=True)):
        if count >= target:
            plates.append('<i class="on"></i>')
        elif index == current or count:
            plates.append(f'<i class="now" style="--part:{round(100 * count / target)}%"></i>')
        else:
            plates.append("<i></i>")
    label = f"{ready} de {len(targets)} exercícios"
    return f'<div class="bar" role="img" aria-label="{label} concluídos"><span class="count">{label}</span><div class="rod">{"".join(plates)}</div></div>'


def current_move(name: str, number: int, sets: int, reps: str) -> str:
    turn = f"Série {number} de {sets}" if number <= sets else "Série extra"
    return f'<div class="move"><h3>{escape(name)}</h3><p>{turn}, {escape(reps.replace("-", " a "))} repetições</p></div>'
