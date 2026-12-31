# Roadmap do Anilha

Atualizado em 31/12/2026, na versão 5.1.0-beta.38. Anilha é o nome do aplicativo; Fitness Manager é o nome do projeto.

**Onde estamos:** o aplicativo está pronto para uso pessoal. Estamos na **fase 1**, a de usar de verdade.

**Aonde queremos chegar:** o treino pronto para quem está voltando ou começando. A pessoa chega à academia, abre o celular e já sabe o que fazer, como fazer e quando descansar.

| Fase | O que é | Passa para a próxima quando |
| --- | --- | --- |
| 0. Construir | Fazer o aplicativo | ✅ Concluída |
| **1. Paciente zero** | O dono treina com ele por 4 semanas | 10 treinos feitos e nenhum problema que atrapalhe o treino |
| 2. Preparar | Deixar seguro para outras pessoas | Todos os itens obrigatórios da fase 2 prontos |
| 3. Testar | 10 pessoas usam por 30 dias | 5 ou mais ainda usam no fim |
| 4. Crescer | Lojas, integrações e receita | A definir com o resultado do teste |

**Regra:** não pular fase. Ideia nova entra em "Ideias guardadas" e só é feita se resolver um problema visto no uso real.

## Fase 0: o que já fizemos ✅

**Treino**
- Entrevista curta, com botões, por texto ou por voz. Regras fixas montam a ficha e explicam o motivo.
- Prioridade por parte do corpo e "Só quero…", para treinar só algumas partes no dia.
- Fichas e técnicas explicadas: corpo inteiro, ABC, superior e inferior, pernas e glúteos, GVT, 5×5, ABCDE, drop-set e outras.
- "Como se faz?" em cada exercício: desenho, postura, o que evitar e vídeo. Busca do exercício pelo desenho.
- Vídeo com troca fácil. Cronômetro de descanso com alarme.
- Ajuste por sono, cansaço e dor. Sugestão de mais carga e mais séries, sempre com o motivo.

**Acompanhamento**
- Resumo da semana, gráficos, recordes, medidas, bicicleta e esteira.
- Mensagens de incentivo com fonte e recado para quem ficou um tempo sem treinar.

**Saúde e segurança**
- Indicação de especialista com o motivo, gráfico de dor, resumo para a consulta e pausa depois de sinal grave.
- Termos, autorizações separadas e orientação geral de alimentação, sem dieta.
- Dados separados por conta, segunda etapa no login, cópia, restauração e exclusão.
- Limite diário da IA e modo inteligente com chave própria.

**Experiência**
- Visual para celular, modo escuro, perguntas e respostas e atalho para música.
- Aplicativo reserva para academia sem internet.

O detalhe de cada versão está em [CHANGELOG.md](../CHANGELOG.md).

## Fase 1: paciente zero 👉 estamos aqui

**Decisão de 31/12/2026:** por enquanto, o aplicativo é só para o dono. O cadastro continua fechado. Ele usa, anota e só então se decide se vira produto.

**Primeiros passos**
- [ ] Aceitar os termos novos e conferir a ficha.
- [ ] Baixar a primeira cópia dos dados e ligar a segunda etapa no login.
- [ ] Fazer os 3 primeiros treinos.

**A cada treino**
- Antes: marcar **Como estou hoje?**.
- Durante: salvar cada série.
- Depois: escrever em **Meu dia**, no campo de observação, a coisa que mais irritou e a que mais ajudou.

**A cada 2 semanas:** peso e cintura, sempre do mesmo jeito.

**O que observar em 4 semanas**

| Pergunta | Como saber | Bom sinal |
| --- | --- | --- |
| Eu volto a treinar? | Treinos por semana, na Evolução | Pelo menos 3 em cada 4 semanas com a ficha cumprida |
| O aplicativo atrapalha? | Observações do dia | Nenhum treino abandonado por causa dele |
| O ajuste do dia faz sentido? | Dias cansado, com dor ou sono ruim | Na maioria, concordei com a sugestão |
| Aprendi a execução? | "Como se faz?" | Deixei de precisar abrir nos exercícios da ficha |
| Eu sentiria falta? | Pergunta no fim do mês | Sim |

Uma pessoa mostra o que atrapalha, mas não prova que funciona para outras nem que alguém pagaria. Para isso existe a fase 3.

**Também conferir**
- [ ] Alarme com fone e música tocando.
- [ ] Vídeos e desenhos combinam com os exercícios.
- [ ] Entrevista por voz, com peso e altura certos.
- [ ] Um iPhone e um Android.

Nesta fase, só entra o que resolver um problema anotado em treino real.

## Fase 2: preparar para outras pessoas

**Obrigatório**
- [ ] Consultar o nome Anilha no INPI, nas lojas e em registro.br.
- [ ] Advogado revisar termos, política e envio de dados para fora do Brasil. A lista está em [LGPD.md](LGPD.md).
- [ ] Profissional de educação física revisar as regras de treino, os textos de postura e os desenhos. O ideal é ele assinar como responsável técnico, com registro no CREF.
- [ ] Médico ou fisioterapeuta revisar os avisos de saúde e os limites em `streamlit_nuvem/especialistas.py`.
- [ ] Autorização por escrito do Leandro Twin para a lista de vídeos, ou vídeos próprios.
- [ ] Cópia automática do banco, que depende do plano pago do Supabase.
- [ ] Chave da IA paga, com limite de gasto, ou reservar a chave do dono e cada pessoa usar a sua.
- [ ] Preencher o contato do responsável pelos dados.
- [ ] Ligar "Esqueci minha senha" e o serviço de e-mail ([NUVEM.md](NUVEM.md), seção 5).
- [ ] **Cadastro por convite:** só entra quem recebe o link.
- [ ] **Entrar com a conta do Google**, para dispensar senha. Depende de criar o acesso no painel do Google.

**Recomendado**
- [ ] Tela inicial mais simples, com um botão principal: hoje há perto de 150 botões e campos no aplicativo todo.
- [ ] Avatar com desenhos prontos. Foto da pessoa só se fizer falta, porque é mais um dado pessoal para proteger.
- [ ] Tornar o código privado antes de vender, e conferir o que isso muda na publicação do aplicativo reserva e do Streamlit.
- [ ] Definir um substituto e simular uma vez o plano de resposta a vazamento.
- [ ] Medir quem voltou a usar, sem coletar dado novo de saúde.

## Fase 3: teste com 10 pessoas

- [ ] Convidar 5 mulheres e 5 homens, de preferência quem parou de treinar.
- [ ] Acompanhar 30 dias e conversar com cada pessoa no fim.

**O número que decide:** quantas ainda usam depois de 30 dias.

| Resultado | O que fazer |
| --- | --- |
| 5 ou mais | Seguir para a fase 4 |
| 3 ou 4 | Corrigir o principal motivo de abandono e repetir o teste |
| 0 a 2 | Parar e repensar a ideia antes de gastar mais |

## Fase 4: crescer, só se o teste der certo

### Integrações futuras

| Integração | Para que serve | Depende de |
| --- | --- | --- |
| E-mail | Chamar de volta quem sumiu | Serviço de e-mail e autorização da pessoa |
| Aplicativo nas lojas | Ícone no celular, avisos e uso sem internet de verdade | Reescrever a tela e pagar as contas de desenvolvedor |
| Avisos no celular | Lembrar do treino | Aplicativo nas lojas |
| Saúde da Apple e Health Connect | Trazer peso, sono e passos sem digitar | Aplicativo nas lojas e nova autorização |
| Relógio inteligente | Marcar a série e o descanso no pulso | Aplicativo nas lojas |
| WhatsApp | Conversar e registrar por mensagem | Conta comercial, custo por uso e nova revisão de privacidade |
| Spotify | Tocar a música sem sair do aplicativo | Cadastro e aprovação no Spotify. O atalho atual já resolve quase tudo |
| Academias e personais | O profissional acompanha o aluno | Acesso separado para profissional e contrato |
| Pagamento | Cobrar assinatura | Empresa aberta, nota fiscal e termos de venda |

Ordem sugerida: e-mail, aplicativo nas lojas, avisos, saúde do celular. As outras dependem do que as pessoas pedirem no teste.

### Android primeiro

Perto de 78% dos celulares no Brasil usam Android (StatCounter, julho de 2026). A conta do Google Play custa US$ 25, uma vez; a da Apple, US$ 99 por ano. Conta pessoal nova no Google Play precisa de 12 pessoas testando por 14 dias seguidos. As duas lojas exigem refazer a tela, então só depois do teste da fase 3. Conferir os valores na época.

### Receita, em ordem de teste

1. **Programa "Volta em 8 semanas", pago uma vez** (hipótese: R$ 29,90 por Pix). Combina com um público que precisa do aplicativo por 2 ou 3 meses. Precisa de um profissional com CREF assinando as fichas.
2. **Academia de bairro**, para trazer de volta o aluno que sumiu.
3. **Assinatura** (hipótese: R$ 9,90 por mês), só se as pessoas ainda usarem no terceiro mês.

Ficam de fora por enquanto: venda para personal, porque o mercado já tem opções baratas, e anúncio, que rende pouco e abala a confiança. Vídeo próprio com link de afiliado só marcado como **Publicidade**, sem usar dado de saúde para escolher o anúncio.

### O que um investidor perguntaria

- Quantas pessoas voltam no segundo mês?
- O que impede alguém de copiar? Regras gerais e desenhos são fáceis; dados de quem voltou a treinar e um profissional reconhecido, não.
- O que acontece com o cliente depois que ele volta à rotina?

## Ideias guardadas

- Missões semanais opcionais, sem punir quem falta.
- Bot que conversa e chama a pessoa de volta.
- Aquecimento guiado e calculadora de anilhas.
- Outros canais de vídeo além do Leandro Twin.
- Fotos de evolução, guardadas só no aparelho.

## O que não vamos fazer

- Dieta com meta de calorias: isso é trabalho do nutricionista.
- IA decidindo treino ou carga sozinha.
- Propaganda de aposta ou de namoro, e venda de dados.
- Diagnóstico ou promessa de resultado.

## Limites de hoje

- O aplicativo principal precisa de internet; o reserva registra o treino sem ela, mas não tem a voz.
- Os planos gratuitos dormem quando ninguém usa, e a primeira abertura demora.
- O alarme só toca com a tela ligada e o aplicativo aberto.
- Só uma pessoa usou até agora. Tudo o que se diz sobre o público ainda é suposição.

## Como manter este arquivo

Marque o que ficou pronto, atualize a data e a linha **Onde estamos** a cada mudança de fase. O que foi testado e o que não foi fica em [HANDOFF.md](HANDOFF.md).
