# Changelog

## 5.1.0-beta.38 — quem pode te ajudar

- **Quem pode te ajudar**, na aba Evolução: indica médico, fisioterapeuta, nutricionista ou profissional de educação física e diz o motivo, tirado dos registros da pessoa. Avisa sobre dor que volta, peso caindo rápido, cansaço ou sono ruim por semanas, cintura subindo e exercícios parados.
- Gráfico de **dias com dor** e **resumo para levar na consulta**.
- **Quando parar e quem procurar**, antes de cada treino e em Como usar.
- **Treino pausado depois de um sinal grave.** Antes, a dor no peito marcada em um dia não impedia o treino do dia seguinte. Agora o treino volta quando a pessoa diz que um médico a avaliou, ou que marcou sem querer.
- **Aceite mais claro:** os avisos de saúde aparecem abertos, antes da confirmação. Termos e política na versão 3; todos aceitam de novo, inclusive a autorização da IA.
- Os limites dos avisos são gerais e ainda precisam da revisão de um profissional de saúde.
- Não muda o banco.

## 5.1.0-beta.37 — como se faz: desenho, postura e vídeo

- **Você sabe fazer este exercício?** Na primeira vez, o desenho do começo e do fim do movimento já aparece. **Me ensina** mostra como ficar, o movimento, o que evitar e o vídeo. Quem já fez o exercício vê só o botão **Como se faz?**.
- **Que exercício é esse?**, na aba **Exercícios** (antes, Vídeos): acha o exercício pelo desenho, por parte do corpo, para quem não sabe o nome.
- Antes de começar, **Ver os exercícios de hoje em desenho**.
- Postura escrita para os 48 exercícios; 45 têm desenho. Os textos ainda precisam da revisão de um profissional de educação física.
- Desenhos do RepDB, com crédito na tela. A licença está em `streamlit_nuvem/static/exercicios/LEIA.txt`.
- Não muda o banco.

## 5.1.0-beta.36 — prioridade e treino só do que você quer

- **Prioridade:** ao receber a ficha, a pessoa escolhe até 3 partes para caprichar: peito, costas, ombros, braços, pernas e glúteos ou abdômen. O corpo todo continua na ficha.
- **Só quero…**, em Trocar treino: monta na hora um treino só com as partes escolhidas. Não altera a ficha nem a ordem dos dias e, se a pessoa fechar o app, volta de onde parou.
- Regiões com dor e a volta gradual continuam valendo nos dois casos.
- Não muda o banco.

## 5.1.0-beta.35 — Anilha: nome novo, entrevista curta e foco em pernas e glúteos

- O aplicativo passa a se chamar **Anilha**. Endereços, repositório, login lembrado e cópias antigas continuam funcionando.
- A entrevista tem quatro perguntas: objetivo, momento do treino, dias por semana e saúde. Medidas, alimentação e o resto ficaram opcionais.
- Nenhum objetivo vem marcado.
- **Pernas e glúteos:** foco que a pessoa escolhe ao receber a ficha, com as mesmas regras de dor e de volta gradual. Entraram cadeira abdutora e abdução na polia.
- Não muda o banco.

## 5.1.0-beta.34 — mais rápido

- Salvar uma série fazia 10 idas ao banco, uma por vez; agora faz 3. Só o que mudou é lido de novo.
- Ao entrar, as leituras acontecem ao mesmo tempo, e a conexão com o banco é reaproveitada.
- Em medição com um banco simulado, salvar caiu de 1,8 s para 0,3 s, e entrar, de 2,3 s para 0,8 s.
- Mudanças feitas em outro aparelho aparecem ao tocar em **Menu → Atualizar** ou no primeiro registro depois de 10 minutos.

## 5.1.0-beta.33 — visual novo para celular

- Abas com ícone, em cinco partes iguais, sempre à vista ao rolar. Menos espaço perdido no alto da tela.
- Painel do treino do dia com o botão **Vamos treinar** logo abaixo.
- Durante o treino: nome do exercício grande, série atual, repetições e peso lado a lado, "Quantas ainda dava para fazer?" em um toque e botão de salvar maior.
- A barra de progresso virou uma barra de musculação, que ganha uma anilha a cada exercício concluído.
- Letras Barlow e Barlow Condensed (licença OFL), servidas pelo próprio app.
- **Música para treinar:** abre a busca por ritmo no Spotify ou no YouTube Music. Não se conecta à conta da pessoa.
- Não muda o banco.

## 5.1.0-beta.32 — modo normal e modo inteligente, ajuda e incentivo

- **Modo inteligente** no Menu: compara os dois modos e ensina, passo a passo, a pegar uma chave do Gemini, com teste antes de ligar. O modo normal continua completo e sem configuração.
- A chave da pessoa fica só no navegador dela, some ao tocar em Sair e não usa o limite diário do app.
- O dono pode reservar a chave dele com `emails` em `[gemini]`, nos Secrets.
- **Perguntas e respostas** em Como usar.
- **Incentivo:** uma mensagem por dia antes do treino, com link para o estudo quando há número. Quem ficou 10 dias ou mais sem treinar recebe um recado de boas-vindas, sem cobrança.
- Não muda o banco.

## 5.1.0-beta.31 — treino guiado: vídeo oferecido, fichas explicadas e alarme

- **Vamos treinar:** antes de começar, a tela mostra o que o treino trabalha e os exercícios do dia.
- **Vídeo já oferecido em cada exercício**, do Leandro Twin. Se a pessoa não quiser, pesquisa no YouTube ou escolhe outro da lista ali mesmo; o link fica salvo para aquele exercício.
- **Fichas explicadas:** o que é, para quem serve e o que cada dia trabalha. Três fichas novas para quem já tem base: treino alemão de volume (GVT), Força 5×5 e ABCDE. O app avisa quem está começando ou voltando e não libera com dor recente.
- **Técnicas avançadas explicadas:** drop-set, rest-pause, bi-set e FST-7.
- **Cronômetro com alarme:** 1, 1,5, 2 ou 3 minutos, com iniciar, parar, continuar, reiniciar e +30 s. O padrão passou de 90 segundos para 2 minutos (3 para força).
- Não muda o banco.

## 5.1.0-beta.30 — mais explicado, vídeos prontos e avisos de saúde

**Execute o SQL desta versão antes de atualizar.**

- **Voz:** passo a passo antes de gravar (aperte o microfone, pare no quadrado, envie) e aviso claro quando a gravação fica pronta. **Como usar** aparece no começo e fica no Menu.
- **Entrevista:** pede idade, peso, altura, cintura e pescoço, e pergunta da alimentação. Objetivos com nome conhecido: bulking, cutting e perder gordura ganhando músculo.
- **Alimentação:** orientação geral pelo objetivo e explicação da taxa metabólica basal, com estimativa. Não é meta nem dieta e recomenda nutricionista. Com peso abaixo do esperado, não mostra calorias.
- **Avisos de saúde:** quem informa doença, lesão ou gravidez vê o alerta para procurar um médico e só começa uma ficha nova depois de declarar que foi liberado. Termos novos no primeiro acesso; todos aceitam de novo, inclusive a autorização da IA.
- **Vídeos automáticos** do Leandro Twin para todas as contas, com opção de desligar. A lista fica só no banco. Sem vídeo na lista, o botão abre a busca no canal dele.

## 5.1.0-beta.29 — documentos da LGPD

- `docs/LGPD.md`: inventário dos dados, plano de resposta a vazamento e lista do que um advogado precisa revisar. Não muda o app.

## 5.1.0-beta.28 — "Esqueci minha senha"

- Link na tela de login que envia um e-mail para criar outra senha. Fica **desligado** até existir `reset_url` em `[supabase]`, nos Secrets. Passo a passo em `docs/NUVEM.md`.
- A resposta é a mesma, exista ou não a conta.
- Página nova `nova-senha.html` no app reserva. Com a segunda etapa ligada, pede o código do autenticador. Ao terminar, desconecta todos os aparelhos.

## 5.1.0-beta.27 — limite diário da IA por pessoa

**Execute `supabase/schema.sql` antes de atualizar.**

- Cada pessoa pode usar a IA 20 vezes por dia. O app avisa quando faltam poucos usos e quando acabam; os botões continuam funcionando.
- A contagem fica no banco (`ai_usage`), e só a função `use_ai()` escreve nela. A pessoa não consegue zerar nem alterar o próprio contador, que também não entra na cópia nem na restauração.
- Se o banco não confirmar a contagem, nada é enviado ao Google.
- Testes novos executam `supabase/schema.sql` em um PostgreSQL temporário e tentam burlar as regras com duas contas.

## 5.1.0-beta.26 — seus próprios vídeos

- Aba Vídeos: adicionar, corrigir e apagar um vídeo por nome, grupo e link do YouTube. Aceita os links comuns (navegador, celular, Shorts e compartilhar) e recusa o resto com explicação.
- Com o mesmo nome do exercício da ficha, o vídeo também aparece na aba Treino.
- Nenhum vídeo carrega antes de a pessoa pedir, e a tela avisa que os vídeos pertencem aos autores.

## 5.1.0-beta.25 — a semana em uma frase

- A aba Evolução começa com o resumo da semana: treinos feitos contra os dias da ficha, minutos de cardio e recordes de carga. Logo abaixo, a semana anterior para comparar.
- A semana vai de segunda a domingo. Não há sequência de dias nem cobrança.

## 5.1.0-beta.24 — lembrete de cópia dos dados

- Aviso discreto na aba Treino quando há 5 ou mais treinos e a última cópia não existe ou tem mais de 30 dias. O botão abre Conta e privacidade, e o aviso some depois de baixar.
- Durante o treino, o aviso vai para o fim da tela.

## 5.1.0-beta.23 — a ficha cresce com quem está voltando

- Quem começou ou voltou recebe, na aba Ficha, a sugestão de subir os exercícios principais de 2 para 3 séries. Aparece depois de 3 semanas e 6 treinos na ficha.
- Com dor nos últimos 7 dias, cansaço em 3 ou mais deles, ou mais de 2 semanas sem treinar, o app explica por que ainda não é hora.
- Nada muda sozinho: só o botão **Aplicar** altera a ficha, sem reiniciar a contagem de semanas.

## 5.1.0-beta.22 — privacidade, segurança e tela de treino nova

**Execute `supabase/schema.sql` antes de atualizar.**

- **Autorização:** antes do primeiro registro, a pessoa autoriza guardar dados de saúde. A IA tem autorização separada e opcional, que pode ser retirada. O banco guarda a prova com a data.
- **Conta e privacidade:** política de privacidade, baixar e restaurar todos os dados, trocar a senha, sair dos outros aparelhos, apagar os registros ou a conta.
- **Segunda etapa no login** com aplicativo autenticador, também no app offline. A regra vale no banco: só com a senha, os dados não abrem.
- **Treino:** registro da série no alto da tela, barra de progresso, cronômetro de descanso que começa sozinho, resumo com volume e recordes. "Como estou hoje?" e "Trocar treino" viraram botões.
- **Visual:** cores próprias, ícone e modo escuro automático.
- O login lembrado passou de 60 para 30 dias.
- Dependabot mensal para as dependências.

## 5.1.0-beta.21 — você decide quando enviar a gravação

- Depois de gravar, dá para ouvir e escolher **Enviar gravação** ou **Gravar de novo**. Nada é enviado antes disso.
- **Voltar e contar de novo** no topo da tela de conferência; o que foi dito volta escrito, para corrigir só o que faltou.

## 5.1.0-beta.20 — fale com o app

- Botão de microfone na entrevista e em **Conte como você está**. Ao parar de gravar, o Gemini transcreve e preenche; a tela mostra o que ouviu para a pessoa conferir.
- O áudio vai para o Google Gemini e não é guardado pelo app. Escrever continua possível.

## 5.1.0-beta.19 — entrevista no primeiro acesso, técnicas e cardio

- Primeiro acesso começa por uma conversa: a pessoa conta sua história, a IA preenche as respostas e a tela mostra o que faltou dizer. Sem IA, as mesmas perguntas aparecem direto.
- Novo objetivo **Perder peso**, tempo parado, regiões com dor e atividades de que gosta. A ficha evita exercícios que costumam exigir a região informada.
- **Como treinar melhor:** aquecimento, execução, descanso, progressão e volta depois de uma pausa, conforme a entrevista.
- **Adicionar bicicleta, esteira ou outra atividade**, com minutos e esforço, gráfico semanal e registro também pelo texto livre ("já fiz 30 minutos de bicicleta").
- Contar só uma atividade não altera mais o que já foi marcado sobre o dia.
- Banco: tabela `cardio` e novas colunas em `profiles`. Execute `supabase/schema.sql` de novo antes de atualizar.

## 5.1.0-beta.18 — atualização sem quebrar o app online

- Depois de um merge, o Streamlit Cloud misturava a tela nova com módulos antigos da memória e mostrava `ImportError`. O app agora descarta os módulos antigos e mantém a sessão aberta.

## 5.1.0-beta.17 — conte como você está, com IA opcional

- Campo de texto livre na tela de treino. O Gemini transforma o relato em cansaço, sono e regiões com dor; a pessoa confere antes de salvar.
- A IA não decide o treino: as regras de `coach.py` continuam decidindo. Sinais de alerta são reconhecidos mesmo que a IA falhe.
- Desligado por padrão. Liga com a seção `[gemini]` nos Secrets do Streamlit.

## 5.1.0-beta.16 — o treino do dia ouve você

- "Como você está hoje?" na tela de treino. A resposta muda o treino: completo, mais leve, curto ou descanso.
- Dor por região: tira os exercícios que costumam exigir aquela parte e sugere outro dia da ficha quando metade ou mais do treino é afetada.
- Sintomas de alerta, como dor no peito, interrompem o treino e orientam a procurar atendimento.
- Biblioteca pessoal de vídeos, guardada só na conta da pessoa, com busca e vídeo dentro do app.

## 5.1.0-beta.15 — perfil no primeiro acesso e resposta para "é hora de mudar?"

- Primeiro acesso: perguntas sobre experiência, objetivo, dias e tempo, e uma ficha sugerida com o motivo de cada escolha.
- **Quero mudar de treino:** responde sim, ajuste ou ainda não, com base em semanas de uso, treinos feitos, cargas, frequência, dor e medidas. A pessoa pode trocar mesmo assim.
- Medidas de cintura, pescoço e quadril, com gráfico e estimativa de gordura por fita métrica, tratada como tendência.
- Quando a cintura sobe, o app explica que isso costuma depender mais da alimentação do que da ficha. Não há módulo de dieta.
- Tabela `profiles` e novas colunas em `checkins` e `plans`.

## 5.1.0-beta.14 — tudo no Streamlit

- O app do Streamlit registra o treino, sem segundo login. Cada série é salva na hora.
- **Continuar conectado:** a sessão, nunca a senha, fica em um cookie do navegador até a pessoa sair.
- **Ficha:** três modelos para começar, edição livre, troca de treino e volta para fichas anteriores. O app sugere o dia seguinte e alternativas quando o aparelho está ocupado.
- **Meu dia:** como a pessoa está, peso, sono, dor e observação.
- **Ajustes:** a dica do dia considera histórico, cansaço, sono e dor. A evolução aponta cansaço acumulado, poucos treinos e exercícios parados.
- **Análise por IA:** texto pronto com as últimas 4 semanas para colar no Claude. Nada é enviado sozinho.
- Tabelas `checkins` e `plans`, com acesso só do dono. Peso e sono passam a ir para a nuvem quando registrados nesta tela.
- O app offline vira reserva e passa a receber correções feitas no Streamlit.

## 5.1.0-beta.13 — um app e um login no celular

- Aba Evolução dentro do app: carga por exercício, treinos por semana e histórico. Funciona sem internet.
- Um login só: a sessão fica salva no aparelho, e o app envia e recebe treinos sozinho ao abrir. A senha não é guardada.
- O painel do Streamlit passa a ser opcional, para ver em tela grande.

## 5.1.0-beta.12 — vídeos e dicas no celular

- O app offline mostra o vídeo de execução e a dica de treino, que antes só existiam na tela do PC. A dica usa os treinos salvos no aparelho e funciona sem internet; o vídeo precisa de internet.
- Instruções de uso na primeira abertura.
- O painel online explica onde registrar os treinos.

## 5.1.0-beta.11 — sincronização privada e painel online

- App offline: login opcional e envio dos treinos concluídos ao Supabase quando há internet. Treino corrigido é reenviado; um celular novo recupera o histórico.
- `supabase/schema.sql`: tabela com regras que limitam cada conta às próprias linhas.
- `streamlit_nuvem/`: painel com login, evolução de carga, treinos por semana, histórico, arquivo para o PC e demonstração com dados fictícios.
- Só treinos vão para a nuvem. Sem preencher `academia_offline/config.js`, nada é enviado.
- A auditoria de publicação bloqueia chaves secretas do Supabase.

## 5.1.0-beta.10 — partes ligadas e correções

**Corrigido**
- Dois testes falhavam desde 25/12/2026 por usar datas fixas; `suggest_training` aceita `today`.
- Uma série acima do limite impedia importar o histórico inteiro do celular. Agora cada treino é validado separadamente e o app mostra quais ficaram de fora e por quê.
- Limites de séries, repetições e carga unificados em `contracts.py` (30, 300 e 1000 kg) e conferidos por teste contra o app offline.
- A edição e a exclusão de séries saíram da pasta duplicada e entraram no app publicado.
- O histórico da sugestão considera as últimas 6 sessões, não as últimas 12 séries.
- O Streamlit não preenche mais RIR 3 quando o usuário não informa.
- O site só é publicado depois que os testes passam.

**Adicionado**
- App offline: lista editável de exercícios, RIR opcional, último treino, repetir série, cronômetro de descanso, correção de treino concluído, aviso de treinos sem cópia e pedido de armazenamento persistente.
- Parser: `supino reto 3x12 20kg`, `5 km em 30:15`, `2 horas`, `1h30`, `ontem` e `anteontem`.
- Telegram: botões Confirmar e Descartar; os comandos digitados continuam valendo. A prévia mostra a data.
- Comando `import-pilot` para copiar treinos escolhidos do banco antigo do piloto.
- `pyproject.toml`, `ruff` e testes de JavaScript.

**Alterado**
- O Streamlit usa o banco principal, junto com a CLI e o Telegram.
- Exercícios enviados no mesmo dia pelo Telegram, com a mesma ficha, formam um único treino.
- Corridas de até 200 km podem ser registradas. Os 15 km continuam sendo a meta de planejamento.
- Schema SQLite v4. A migração é automática e cria antes um backup em `backups/`. Versões anteriores do programa não abrem o banco migrado; para voltar, restaure esse backup.
- Exportação do celular na versão 2, com RIR. O PC continua aceitando a versão 1.
- Documentação reduzida: um único handoff, em `docs/HANDOFF.md`.

## 5.1.0-beta.9 — alinhamento com a política de execução do Kit

- Documentado o mapeamento dos limites existentes para o contrato reutilizável do Kit.
- Reforçada a decisão de manter SQLite/local-first, allowlist de traces e ausência de fallback remoto automático.
- Nenhuma integração externa ou nova dependência foi ativada.
- Verificação: `python -m pytest -q -ra` — 80 passed, 21 subtests passed.

## 5.1.0-beta.8 — integração de referências anexadas
- Adicionado contrato para estimativas nutricionais por imagem com confirmação humana.
- Adicionado template n8n sanitizado e inativo, sem credenciais ou IDs privados.
- Documentada a integração opcional Evolution API/Vision/Structured Output.

## 5.1.0-beta.7 — Contratos e recomendações individualizadas

- Contratos versionados para séries e eventos operacionais.
- Validação determinística de séries antes da gravação.
- Sugestões de treino baseadas no estado de treino, intervalo e histórico do exercício.
- Progressão condicionada a duas sessões com RIR registrado; sem inventar cargas.
- UI do Modo Academia permite calcular e salvar proposta revisável.
- Dor/sintomas bloqueiam recomendações de carga; propostas exigem revisão humana.

## 5.1.0-beta.6 — 2026-12-02

- Added append-only, metadata-only execution traces with correlation IDs and canonical statuses.
- Added `fitness_manager trace` to inspect recent execution events or filter by run ID.
- Instrumented Telegram text, voice, confirmation, deduplication, and local-model paths without logging message content or health payloads.
- Added configurable, bounded local-LLM timeout and output-token limits; overlong questions are rejected rather than silently truncated.
- Capped local-model HTTP response bodies at 64 KB.
- Limited Telegram polling batches to 50 updates and added bounded exponential retry backoff.
- Added SQLite schema v3 and migration coverage for existing v2 databases.

## 5.1.0-beta.5 — correções
- Reconhece decimais falados ("setenta e dois vírgula quatro").
- Comandos de treino e alimento preservam acentos e maiúsculas no texto salvo.
- Alinha os marcadores de versão e adiciona `.gitignore` e CI.

## 5.1.0-beta.4 — UX MVP: resumo de treino concluído
- Adicionada especificação da tela contextual de conclusão do treino.
- Definidos critérios para duração, conclusão parcial, substituições e comparações com sessões anteriores.
- Incluídas regras para compartilhamento sem exposição de dados sensíveis por padrão.
- Mantida a navegação principal com três áreas: Hoje, Academia e Evolução.
- Esta versão atualiza especificações de UX; não representa a implementação do PWA.

## 5.1.0-beta.3 — parser de linguagem natural e UX MVP
- Adicionada regressão para as sete frases comuns relatadas pelo usuário.
- Normalização de acentos e pontuação periférica antes da interpretação.
- Conversão de números por extenso entre 101 e 199 sem alterar nomes de exercícios.
- Preservação de acentos e grafia original dos nomes de exercícios por mapeamento de offsets.
- Adicionada especificação UX de três telas: Hoje, Modo Academia e Dashboard.
- README principal em português brasileiro e README.en.md como documentação complementar.
- Pacote de publicação com estrutura plana, sem diretório duplicado nem caches Python.

## 5.1.0-beta.2 — confiabilidade da ingestão
- Rejeição de medidas, séries, repetições e quantidades alimentares inválidas.
- Tratamento de falhas SQLite durante confirmação no Telegram.
- Isolamento de falhas por atualização e avanço do offset de polling.
- Data atual como padrão para medidas sem data explícita.
- Auditoria de distribuição passa a sinalizar `__pycache__`.

## 5.1.0-beta.1 — entrada multimodal
- Requisitos de entrada por texto e áudio.
- Transcrição local opcional com faster-whisper.
- Recebimento de áudio no Telegram com prévia e confirmação.
- Parser determinístico para registros comuns em português.

## 5.0.0-beta.1 — estabilização e base do produto
- Pacote Python modular e CLI.
- Banco SQLite, histórico e auditoria.
- Backup, integridade e restauração.
- Cópias criptografadas opcionais para sincronização com Google Drive.
- Testes automatizados e CI inicial.

## 4.3.0 — preparação do handoff público
- Separação de dados pessoais e materiais privados.
- Documentação de produto, arquitetura e segurança.
- Entrada portátil `SKILL.md` e módulos internos `MODULE.md`.
