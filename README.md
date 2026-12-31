# Fitness Manager

### Seu treinamento, sua alimentação e sua evolução — organizados por dados.

**Versão:** `5.1.0-beta.38`  
**Idioma principal:** português brasileiro  
**Arquitetura:** local-first, model-portable  
**Estágio:** beta pessoal, com CLI, app de treino offline, tela no PC e Telegram opcional

O aplicativo para o público se chama **Anilha**; Fitness Manager continua sendo o nome do projeto e do repositório.

O Fitness Manager é um sistema pessoal para registrar e acompanhar musculação, alimentação, medidas corporais, recuperação e corrida de rua. Os registros e cálculos básicos funcionam localmente, sem exigir conexão com uma LLM ou API paga.

> **Registrar. Confirmar. Acompanhar. Evoluir.**

<img src="docs/images/modo-academia.png" alt="Modo Academia no celular, com último treino, cronômetro de descanso e registro de série" width="280">

## Estado real do projeto

### Implementado

- Banco SQLite local e CLI em Python.
- Registro e consulta de perfil, peso, medidas, alimentação, treinos, corridas e decisões de planejamento.
- Histórico de eventos, auditoria e prevenção de duplicidade na ingestão.
- Backup local, verificação de integridade e restauração com cópia de segurança prévia.
- Cópia criptografada AES-256-GCM para pasta sincronizada do Google Drive, quando configurada com a dependência e senha necessárias.
- Gateway Telegram opcional, com lista de remetentes autorizados, parser determinístico, confirmação antes de gravar e isolamento de falhas por mensagem.
- Recebimento de áudio no Telegram e transcrição local opcional com faster-whisper; o áudio é temporário e a transcrição exige confirmação.
- Modo Academia Offline: app instalável no celular, com registro e correção de séries, RIR, cronômetro e exportação.
- Sincronização opcional dos treinos com um banco privado e painel online com login.
- Modo Academia no PC em Streamlit, no mesmo banco da CLI e do Telegram.
- Sugestões de treino revisáveis, baseadas no histórico.
- Workflows e instruções portáteis para hosts compatíveis com Agent Skills.
- Testes automatizados e workflow de CI no GitHub Actions.

### Ainda não implementado

- Gravação automática no SQLite do PC; a transferência para ele é por arquivo.
- Aplicativos nativos Android e iOS.
- Captura de áudio pelo navegador ou aplicativo próprio.
- Integração WhatsApp/WAHA.
- Motor automático de equivalência biomecânica para substituição de exercícios.
- Agentes autônomos em execução contínua: os arquivos em `agents/` são instruções especializadas, não processos independentes.
- Produto multiusuário.

Consulte `docs/HANDOFF.md` e `docs/ROADMAP.md` para o estado detalhado.

## Princípios

- **Local-first:** os dados pessoais ficam no dispositivo do usuário, em SQLite.
- **Sem LLM para registros comuns:** parser, validação, cálculos, CLI e persistência são determinísticos.
- **LLM opcional:** perguntas analíticas podem usar um endpoint local compatível, quando configurado.
- **Confirmação humana:** mensagens interpretadas são apresentadas para revisão antes de criar registros de saúde.
- **Portabilidade:** instruções em Markdown são separadas do motor Python e do banco.
- **Rastreabilidade:** dados medidos, informados, calculados, estimados e desconhecidos devem ser distinguidos.
- **Segurança proporcional:** alterações em dados, backup, criptografia, autenticação e sincronização exigem testes e revisão.

## Requisitos

- Python 3.10 ou superior.
- Windows, macOS ou Linux.
- Para usar Telegram: conexão com a internet e um bot criado no BotFather.
- Para transcrição local de voz: dependências opcionais de `requirements-audio.txt`; o modelo é baixado na primeira utilização e executado localmente.

As operações locais básicas não exigem Node.js, banco externo, chave de API ou assinatura de IA.

## Instalação rápida

Na raiz do repositório:

```bash
python scripts/fitness_manager.py init
python scripts/fitness_manager.py report
```

Consultar o histórico:

```bash
python scripts/fitness_manager.py history --limit 50
```

Ver todos os comandos disponíveis:

```bash
python scripts/fitness_manager.py --help
```

### Instalar a Agent Skill

O ponto de entrada portátil é o `SKILL.md` da raiz. Use as instruções específicas em `adapters/` para Claude Code, Codex, Qwen Code e outros hosts compatíveis.

- `SKILL.md`: entrada reconhecida pelos hosts compatíveis.
- `MODULE.md`: convenção intencional para módulos internos de governança; esses arquivos são carregados explicitamente e não são Skills auto-descobertas.

Um modelo de IA isolado não é, por si só, um host de Skills. É necessário um ambiente com acesso aos arquivos e, para executar o motor local, capacidade de rodar Python.

## Registros sem IA

Os exemplos abaixo usam dados fictícios:

```bash
python scripts/fitness_manager.py weigh-in --weight 73.4
python scripts/fitness_manager.py measure --kind waist --value 84 --unit cm --method "horizontal at navel"
python scripts/fitness_manager.py food --meal lunch --food rice --quantity-g 150
python scripts/fitness_manager.py workout --session A --exercise "Supino reto" --sets 3 --reps 12 --load-kg 20
python scripts/fitness_manager.py run --distance-km 4 --duration-min 30
```

Os valores nutricionais não são inventados: calorias e macronutrientes permanecem desconhecidos se não forem fornecidos ou consultados em uma fonte de composição confiável.

## Integração nutricional por imagem (opcional)

A arquitetura de referência e o template n8n sanitizado estão em `workflows/nutrition-image-intake.md` e `workflows/n8n/nutrition-image-agent.template.json`. O fluxo está inativo e exige confirmação humana antes de gravar estimativas.

## Telegram: registro por mensagem

O gateway aceita comandos estruturados e algumas frases comuns em português. Exemplos fictícios:

```text
peso 72 quilos.
minha cintura é 84 centímetros
corri 4 quilômetros em 30 minutos
fiz uma corrida de quatro quilômetros em trinta minutos
fiz supino reto, três séries de doze repetições com vinte quilos.
supino reto 3x12 20kg
corrida 5 km em 30:15
peso 72,4 kg ontem
```

O parser normaliza acentos e pontuação periférica, reconhece números por extenso em campos numéricos e preserva o nome original do exercício. Mensagens não reconhecidas ou ambíguas não são gravadas como dados de saúde.

Configure localmente `FITNESS_MANAGER_TELEGRAM_BOT_TOKEN` e `FITNESS_MANAGER_TELEGRAM_ALLOWED_USER_ID`. Nunca publique esses valores.

Inicie o gateway:

```bash
python scripts/telegram_gateway.py
```

O bot apresenta uma prévia, com data, e só grava depois que você toca em **Confirmar** ou envia `/confirmar ID`. Telegram precisa de internet para transportar mensagens, mas o parsing e a gravação são locais e não consomem tokens de LLM.

### Transcrição local de áudio

Instale as dependências opcionais:

```bash
pip install -r requirements-audio.txt
```

O primeiro uso baixa os pesos do modelo selecionado. Depois da instalação/cache, a transcrição ocorre localmente. O áudio temporário é removido após o processamento. A transcrição e a interpretação precisam ser confirmadas antes de salvar.

## Backup e restauração

Criar backup local:

```bash
python scripts/fitness_manager.py backup
```

Restaurar um backup:

```bash
python scripts/fitness_manager.py restore --from "CAMINHO_DO_BACKUP.sqlite"
```

O banco pessoal fica em `~/.fitness-manager/` (ou no caminho definido por `FITNESS_MANAGER_HOME` / `FITNESS_MANAGER_DB`). Não coloque banco, perfil, backups, tokens ou arquivos privados no Git.

Para sincronizar cópias com uma pasta do Google Drive, use a criptografia AES-256-GCM e configure `FITNESS_MANAGER_BACKUP_PASSPHRASE` no ambiente local. O sistema bloqueia cópia em nuvem sem criptografia configurada. SHA-256 detecta corrupção acidental; não é assinatura digital nem proteção contra administrador local malicioso.

## Estrutura do repositório

```text
Fitness-Manager/
├── .github/workflows/       # testes e publicação do app
├── academia_offline/        # app de treino do celular
├── agents/                  # instruções especializadas
├── adapters/                # instalação por host
├── docs/                    # PRD, arquitetura, segurança e handoff
├── fitness_manager/         # motor Python e SQLite
├── governance/              # módulos internos MODULE.md
├── references/              # proveniência e referências
├── scripts/                 # CLI, gateway e auditoria
├── streamlit_nuvem/         # painel online com login
├── supabase/                # tabela e regras de acesso
├── tests/                   # testes em Python e JavaScript
├── ui_streamlit/            # Modo Academia no PC
├── workflows/               # procedimentos delimitados
├── SKILL.md                 # entrada portátil
└── VERSION
```

## Testes e auditoria

```bash
python -m unittest discover -s tests -v
python scripts/audit_release.py .
ruff check .
node --test tests/js/*.test.js
```

O CI está configurado para Python 3.10–3.13 e Node 22. Na `main`, o site só é publicado se os testes passarem. A aprovação local não substitui a execução do workflow remoto após o push.

## UX: três telas principais, não dezenas

A direção de experiência do usuário é responder a três perguntas:

1. **O que faço hoje?** — tela Hoje, com treino planejado, refeições, follow-ups e ações rápidas.
2. **Como executo e registro?** — modo Academia, com exercício atual, vídeo verificado, séries, cargas, substituições e entrada por texto/voz com confirmação.
3. **Estou evoluindo?** — dashboard com peso, cintura, adesão, força, corridas e tendências.

O Modo Academia já existe, em versão inicial. As telas Hoje e Evolução ainda são proposta. Consulte `docs/UX-MVP.md`.

## Privacidade e segurança

- O repositório público não deve conter dados pessoais, SQLite, backups, tokens, `.env`, arquivos de áudio ou materiais proprietários de cursos.
- Mensagens do Telegram passam pela infraestrutura do Telegram; o processamento local não torna o transporte privado de ponta a ponta.
- O sistema não é dispositivo médico e não substitui profissionais de saúde.
- No app online, a política de privacidade está em `streamlit_nuvem/privacidade.md`, e cada pessoa pode baixar ou apagar os próprios dados.
- Consulte `SECURITY.md` e `docs/SECURITY-MODEL.md`.

## Materiais de terceiros e licença

Materiais privados do curso Leandro Twin não são distribuídos neste repositório. O catálogo privado de exercícios e os mapeamentos de vídeos devem permanecer fora do repositório público, salvo autorização expressa dos titulares.

Desenhos dos exercícios: [Exercise data by RepDB (repdb.co)](https://repdb.co). Eles têm licença própria, descrita em `streamlit_nuvem/static/exercicios/LEIA.txt`; não os copie deste repositório.

O projeto ainda não selecionou uma licença open source. Consulte `LICENSE-STATUS.md`. A visibilidade pública do GitHub não concede automaticamente direitos de reutilização.

## Roadmap

O plano atual está em [docs/ROADMAP.md](docs/ROADMAP.md).

**Fitness Manager — sua evolução, documentada e orientada por dados.**

## Continuidade do projeto

Novo agente ou desenvolvedor? Leia primeiro o [handoff](docs/HANDOFF.md).

## Modo Academia no PC

```cmd
python -m pip install -r requirements-streamlit.txt
python -m streamlit run ui_streamlit/app.py --server.address=127.0.0.1 --server.port=8501 --browser.gatherUsageStats=false
```

A tela registra séries, mostra o resumo do treino, calcula sugestões e importa os treinos do celular. Ela usa o banco principal, o mesmo da CLI e do Telegram, e não tem login: mantenha o endereço `127.0.0.1`. Para treinar com o celular, use o app offline abaixo.

### Se você usou o piloto antigo

O piloto gravava em um banco separado, com dados de teste. Nada é copiado automaticamente. Para listar e escolher os treinos reais:

```bash
python scripts/fitness_manager.py import-pilot
python scripts/fitness_manager.py import-pilot --workout-id 14
```

## Modo Academia Offline no celular

O app instalável em `academia_offline/` guarda treinos no armazenamento do aparelho (IndexedDB). Depois da primeira abertura com internet, você pode iniciar e concluir um treino em modo avião, mesmo com o PC desligado. A lista de exercícios é editável, o RIR é opcional e o cronômetro de descanso começa ao salvar uma série. Ele vibra no fim apenas com o app aberto e em aparelhos que permitem vibração.

### Publicar o app de treino

1. Adicione os arquivos desta entrega ao repositório, preservando a pasta oculta `.github`. Envie o código para a branch padrão. Deixe os arquivos JSON exportados e o banco SQLite fora do Git.
2. No GitHub, abra **Settings → Pages** e selecione **GitHub Actions** em **Source**.
3. Abra **Actions → Publicar Modo Academia Offline → Run workflow** e escolha a branch padrão. Confira a URL HTTPS exibida pelo deploy. O fluxo publica somente a pasta `academia_offline/`. Se o repositório já publica um site pelo Pages, use outro repositório para essa publicação para preservar o site existente.

### Atualizar o app

Depois da publicação, abra o app com internet, espere alguns segundos, feche e abra de novo. Se a tela antiga continuar, repita uma vez. Os treinos salvos são mantidos.

### Testar sem internet

1. Abra a URL HTTPS no celular com internet. Aguarde **Disponível offline**. Se quiser instalar, use **Instalar app** no Chrome ou **Compartilhar → Adicionar à Tela de Início** no Safari. Abra pelo ícone uma vez com internet e espere a mesma mensagem antes de gravar os treinos.
2. Ative o modo avião. Abra o app, inicie um treino fictício, salve uma série e feche o app. Reabra e confira se o treino continua lá. Use **Editar** e **Excluir** para corrigir séries. Conclua o treino e toque em **Exportar este treino**. Para exportar o histórico concluído inteiro, use **Exportar concluídos**.
3. Transfira o arquivo JSON para o PC por um meio privado. No Streamlit desta versão, abra **Importar treinos do celular**, selecione o arquivo e clique em **Importar**. Confira o número de treino que apareceu e abra seu resumo. Para o teste de duplicata, importe novamente o mesmo arquivo. O app deve contar aquele treino como já importado sem criar outra sessão. Se algum treino for recusado, a tela diz qual e por quê; no celular, use **Corrigir treino** e exporte de novo. Um treino já importado não é substituído no PC.
4. Guarde a exportação como cópia dos treinos. Limpar os dados do navegador ou do app pode apagar os registros locais. A transferência do JSON e a importação são manuais.

Para testar a tela offline no PC antes de publicar, abra o CMD na raiz do projeto e execute `python -m http.server 8080 --bind 127.0.0.1 --directory academia_offline`. Abra `http://localhost:8080/` no navegador. O endereço HTTP de rede usado pelo Streamlit não prepara o cache offline no celular. Use a URL HTTPS do app para esse teste.

## App principal no Streamlit

Registra o treino, a ficha e como você está, mostra a evolução e sugere ajustes, com um login só. Os dados ficam em um banco privado. Para publicar o seu, siga [docs/NUVEM.md](docs/NUVEM.md).

## Registro operacional

`python scripts/fitness_manager.py trace --limit 50` mostra os eventos recentes sem mensagens, transcrições nem dados de saúde. Consulte [docs/OBSERVABILITY.md](docs/OBSERVABILITY.md).

## Personalização de treino

A UI Streamlit do Modo Academia inclui sugestões individualizadas com base no
estado de treino, pausa, objetivo e histórico do exercício. As sugestões são
propostas revisáveis, não prescrições automáticas. Consulte
[docs/TRAINING-PERSONALIZATION.md](docs/TRAINING-PERSONALIZATION.md).

## Contratos de dados

Os contratos versionados de séries e eventos estão em
[docs/DATA-CONTRACTS.md](docs/DATA-CONTRACTS.md). A camada de domínio valida
séries antes de gravar e o SQLite mantém as constraints.

## Engenharia e execução limitada

Consulte [docs/KIT-EXECUTION-POLICY.md](docs/KIT-EXECUTION-POLICY.md) para o mapeamento dos limites operacionais e da observabilidade local.
