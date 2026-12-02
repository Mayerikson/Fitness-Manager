# Sugestões de treino individualizadas

O Fitness Manager gera uma **proposta revisável**, não uma prescrição médica nem
um plano automático. A sugestão considera exercício, objetivo, estado de treino,
intervalo desde a última sessão e histórico registrado do próprio exercício.

## Regras atuais

- Iniciante ou sem histórico: volume inicial baixo, RIR 4–5 e carga escolhida por
  aquecimento/técnica; o sistema não inventa kg.
- Retorno após pausa ou 28+ dias: 1–2 séries, esforço leve/moderado, sem reutilizar
  automaticamente a carga antiga.
- Treino regular: considera registros recentes. Progressão só é sugerida quando
  duas sessões distintas registram RIR >= 3, pelo menos 8 repetições e a mesma
  carga; mesmo assim, recomenda apenas o menor incremento disponível.
- RIR ausente, histórico insuficiente ou registro divergente não autoriza progressão.
- Dor/sintomas bloqueiam a sugestão de carga/progressão.
- Reavaliar em aproximadamente 28 dias; não progredir apenas porque o calendário passou.

Altura, sexo e peso corporal não são usados para inventar a carga de um exercício.
A carga depende de técnica, experiência específica, equipamento, esforço percebido,
recuperação e avaliação profissional quando necessária.

## CLI

```cmd
python scripts/fitness_manager.py training-plan --exercise "Supino reto com barra" --training-status new --goal hypertrophy
python scripts/fitness_manager.py training-plan --exercise "Supino reto com barra" --training-status returning --days-off 45
python scripts/fitness_manager.py training-plan --exercise "Supino reto com barra" --training-status regular --goal strength
python scripts/fitness_manager.py training-plan --exercise "Supino reto com barra" --training-status regular --pain-or-symptoms
```

Propostas válidas são gravadas em `plan_decisions` com estado `proposed`; precisam
de revisão humana antes de serem adotadas. A UI Streamlit também permite calcular
e salvar a proposta. O piloto mantém seu banco isolado.

## Privacidade

O histórico e as propostas permanecem no SQLite local. Não enviar observações,
sintomas ou transcrições para logs operacionais. Não inferir diagnóstico ou
contraindicação a partir de texto livre.
