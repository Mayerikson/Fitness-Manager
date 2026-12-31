# Handoff

Contexto para quem assumir o projeto. Este é o único handoff; a versão atual está em `VERSION` e o histórico em `CHANGELOG.md`.

## O que é

Registro pessoal de musculação, alimentação, medidas e corrida, em português, com dados locais e sincronização opcional dos treinos. Estágio: beta de um único usuário. O README lista o que está e o que não está implementado.

## Decisões que valem

- **Local primeiro.** SQLite no PC e IndexedDB no celular. Nenhuma API paga é necessária.
- **Sem LLM para registrar.** Parser, validação e cálculos são determinísticos. Um modelo local opcional só responde a `/perguntar`.
- **Confirmação antes de gravar** qualquer texto ou áudio interpretado. Mensagem ambígua não vira registro.
- **Histórico append-only** no SQLite. Correções são novos registros. No celular, o treino pode ser corrigido antes da importação.
- **Um único lugar para limites:** `fitness_manager/contracts.py`.
- **15 km é meta de planejamento de corrida**, não limite de registro.
- **Regras fora da interface.** Streamlit e app offline chamam funções testáveis.
- `SKILL.md` é a entrada portátil; `MODULE.md` é convenção interna de governança.
- **Streamlit é a tela principal.** `streamlit_nuvem/` registra treino, dia e ficha no Supabase, com login e regras por linha. O app offline é a reserva sem internet. Medidas e alimentação ficam no PC.
- **Ajustes por regras explicáveis** em `streamlit_nuvem/coach.py`. IA opcional (Gemini) só interpreta a entrevista inicial e o relato do dia, e a pessoa confirma; ela não decide treino.
- LangChain, LangGraph, banco vetorial e multiusuário ficam adiados até haver necessidade comprovada.

## Nunca publicar

Bancos SQLite, perfil, medidas, JSON exportado, backups, tokens, `.env`, áudios e materiais do curso privado. Exemplos e testes usam só dados fictícios.

## Verificação da 5.1.0-beta.38 (31/12/2026)

| Status | Item | Evidência |
| --- | --- | --- |
| PASS | Testes Python e JavaScript, lint e auditoria | comandos em `CONTRIBUTING.md`, Linux com Python 3.13 e Node 22 |
| PASS | "Como se faz?" e busca pelo desenho | Chromium em tela de celular, claro e escuro, na demonstração |
| NOT_RUN | Revisão dos textos de postura e dos desenhos | falta um profissional de educação física |
| PASS | Avisos de especialista e pausa depois de sinal grave | testes das regras; Chromium em tela de celular com servidor local |
| NOT_RUN | Revisão dos limites dos avisos de saúde | falta um profissional de saúde |
| PASS | App offline no Chromium em tela de celular | atualização a partir da versão publicada manteve o treino antigo; correção, série repetida, cronômetro e exportação funcionaram sem rede |
| PASS | Regras de `supabase/schema.sql` | PostgreSQL 16 local com duas contas: a segunda não lê, não grava e não apaga dados da primeira; sem login, acesso negado |
| PASS | Sincronização e painel | Chromium contra um servidor local que imita a API do Supabase: login, envio ao voltar a internet, correção, renovação de sessão, celular novo e painel |
| PASS | Importação do JSON exportado pelo app | 3 treinos gravados; repetir o arquivo contou 3 duplicatas |
| PASS | Migração de banco criado pela beta.9 | dados mantidos, backup criado e restaurado |
| PASS | Streamlit com `AppTest` | iniciar treino, exercício novo, salvar série e calcular sugestão |
| PASS | Projeto real no Supabase | tabela e regras aplicadas, acesso sem login negado, novos cadastros desligados |
| NOT_RUN | Primeiro treino real do celular até o painel | aguarda o dono
| PASS | Chamada real ao Gemini, por voz | o dono gravou no app publicado e confirmou o que foi entendido |
| PASS | Autorização, cópia, restauração, exclusão e segunda etapa | Chromium em tela de celular contra servidor local; ataques diretos às regras no PostgreSQL 16 |
| PASS | Sugestão de mais séries, com **Aplicar** | testes de regra e de tela; Chromium 390 x 844, claro e escuro, com dados fictícios |
| PASS | Lembrete de cópia | testes de regra e de tela com conta simulada; Chromium 390 x 844, claro e escuro |
| PASS | Resumo da semana | zero dados, uma semana e várias: testes e Chromium 390 x 844, claro e escuro |
| PASS | Vídeos da própria pessoa | links aceitos e recusados, tela com dados fictícios, Chromium 390 x 844, claro e escuro |
| PASS | Limite da IA | `tests/test_schema_sql.py` em PostgreSQL 16: a pessoa não zera, não altera e não vê o contador de outra; tela com conta e IA simuladas |
| PASS | Esqueci minha senha | Chromium contra servidor local que imita o login: link vencido, senha recusada, código errado e troca com e sem segunda etapa |
| PASS | Entrevista nova, avisos médicos, alimentação e vídeos automáticos | testes de regra, tela e PostgreSQL 16; Chromium em 390 px, com dados fictícios |
| PASS | Treino guiado, troca de vídeo e cronômetro com alarme | testes de tela; Chromium em 390 px: iniciar, parar, continuar, reiniciar, +30 s, tocar e desligar |
| PASS | Chave própria do Gemini, guardada no navegador | Chromium com teste de chave simulado: grava, volta ao recarregar, some ao sair |
| PASS | Visual novo | Chromium 390 x 844, claro e escuro, com dados fictícios |
| PASS | Velocidade | banco simulado com 40 ms por ida: salvar série de 1,8 s para 0,3 s. Não medido no projeto real |
| PASS | Nome Anilha, entrevista curta e foco em pernas e glúteos | testes de regra e de tela; Chromium em 390 px |
| PASS | Prioridade e Só quero… | todas as partes, com 3, 4 e 6 dias, iniciante e experiente; tela em 390 px |
| NOT_RUN | Alarme tocando junto com a música do celular | aguarda o dono |
| NOT_RUN | Criar e usar uma chave gratuita real pelo passo a passo | aguarda o dono |
| NOT_RUN | Alarme em iPhone e Android físicos | aguarda o dono |
| NOT_RUN | E-mail real de "Esqueci minha senha" | aguarda o dono configurar o Supabase e o `reset_url` |
| PASS | SQL da beta.36 no projeto real | o dono executou e o Supabase respondeu com sucesso |
| NOT_RUN | Segunda etapa no projeto real | aguarda o dono ligar com o próprio autenticador |
| NOT_RUN | Celular físico, Safari, Windows, bot real do Telegram, transcrição real e GitHub Actions | fora do ambiente desta verificação |

## Próxima ação

Fase 1 de `docs/ROADMAP.md`: usar o app em treinos reais por 3 a 4 semanas antes de criar funcionalidades. Vídeos entram pela aba Vídeos; uma lista grande ainda pode ser importada direto na tabela `videos`. A lista de terceiros não vai para o Git. Escolher a licença (`LICENSE-STATUS.md`).

## Ao concluir uma mudança

Atualize `CHANGELOG.md` e a tabela de verificação acima no mesmo commit. Registre o que mudou, o que foi executado, o que ficou sem testar e a próxima ação.
