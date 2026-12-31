# Dados pessoais e LGPD

Atualizado em 30/12/2026. Este documento organiza o que o app faz com os dados e o que falta decidir. **Não é parecer jurídico e não afirma que o app cumpre a LGPD.** Os pontos marcados com ⚖️ precisam de um advogado.

## 1. Situação de hoje

Há um único usuário, que é o dono do projeto. A lei não se aplica ao tratamento feito por pessoa natural para fins exclusivamente particulares e não econômicos (LGPD, art. 4º, I). ⚖️ Convidar outras pessoas, mesmo de graça e em teste, provavelmente muda essa situação. O restante deste documento considera o app já com outras pessoas.

- **Controlador** (quem decide sobre os dados): Mayerikson, como pessoa física.
- **Operadores** (quem trata os dados para o app): Supabase e Streamlit. ⚖️ Confirmar o papel do Google no Gemini e no YouTube.

## 2. Inventário dos dados

Dado de saúde é dado sensível (art. 5º, II).

| Dado | Para quê | Onde fica | Por quanto tempo |
| --- | --- | --- | --- |
| E-mail e senha (cifrada) | Entrar na conta | Supabase, serviço de login | Até excluir a conta |
| Segunda etapa do login | Proteger a conta | Supabase, serviço de login | Até desligar ou excluir a conta |
| Perfil: objetivo, experiência, dias, tempo, altura, idade, sexo | Montar a ficha e estimar a energia gasta em repouso | Supabase, `profiles` | Até apagar os registros ou a conta |
| **Saúde no perfil:** lesão, doença ou restrição, regiões com dor, como está a alimentação | Avisar para procurar um profissional e evitar exercícios | Supabase, `profiles` | Idem |
| **Saúde no dia:** sono, cansaço, dor, sinal de alerta, peso, medidas, observação | Ajustar o treino e mostrar evolução | Supabase, `checkins` | Idem |
| Treinos, fichas e cardio | Registrar e sugerir carga | Supabase, `workouts`, `plans`, `cardio` | Idem |
| Vídeos escolhidos | Mostrar a execução | Supabase, `videos` | Idem |
| Autorizações, aceite dos termos, liberação médica declarada e data da última cópia | Provar o consentimento e os avisos dados | Supabase, `privacy_events` | Até excluir a conta; a pessoa não altera |
| Usos da IA por dia | Limitar o uso | Supabase, `ai_usage` | Dias com mais de 30 dias são apagados no próximo uso da IA; o resto, com a conta |
| **Relato por voz ou texto** | Preencher campos | Passa pelo Streamlit e vai ao Google. O áudio não é guardado; o texto do dia vira a observação em `checkins` se a pessoa confirmar | No app, como `checkins`. No Google, conforme os termos dele |
| Sessão de login | Continuar conectado | Cookie no navegador; no app reserva, armazenamento do navegador | Cookie: 30 dias ou até sair. App reserva: até sair |
| Chave do Gemini da própria pessoa, se ela quiser | Usar a IA com a conta dela | Cookie no navegador; passa pela memória do Streamlit | Até 180 dias, ou até remover ou sair |
| Treinos feitos sem internet | Funcionar offline | Aparelho da pessoa | Até a pessoa apagar os dados do navegador |
| Cópia baixada | Guardar ou levar os dados | Aparelho da pessoa, sem cifra | Decisão da pessoa |
| Registros técnicos dos fornecedores, como endereço IP | Operação e segurança | Supabase, Streamlit, GitHub e Google | ⚖️ Verificar em cada fornecedor |

### Com quem é compartilhado

| Quem | Recebe | Observação |
| --- | --- | --- |
| Supabase | Todos os dados da conta | Banco nos Estados Unidos |
| Streamlit (Snowflake) | Tudo o que passa pela tela, sem banco próprio do app | Fora do Brasil |
| Google Gemini | Relato por voz ou texto, **só com autorização** | No plano gratuito, o Google usa o conteúdo para melhorar produtos, revisores podem ler, e os termos pedem para não enviar dado pessoal ou sensível. No plano pago, não usa para melhorar produtos, mas guarda por tempo limitado para detectar abuso |
| YouTube | Dados do navegador ao abrir um vídeo | Só depois de a pessoa escolher o vídeo |
| GitHub Pages | Acesso às páginas do app reserva e de nova senha | Não recebe treinos nem senha |
| Serviço de e-mail, se for configurado | E-mail e link de senha nova | Ainda não escolhido |

Não há venda de dados nem anúncio.

## 3. Bases e direitos

- **Consentimento.** Para dado sensível, a lei pede consentimento específico e destacado, para finalidades específicas (art. 11, I), que possa ser retirado de forma gratuita e fácil (art. 8º, § 5º). No app: caixas separadas para saúde e para IA, versão da política e data guardadas pelo banco. A IA é desligada em Conta e privacidade.
- **Direitos (art. 18).** Ver, corrigir, baixar, restaurar e apagar já funcionam no app. Pedidos por mensagem dependem do contato em `[privacidade]`, nos Secrets, **ainda não preenchido**.
- **Idade.** O app pede a declaração de 18 anos ou mais. Não há verificação.
- **Decisão automática.** As sugestões vêm de regras fixas e mostram o motivo. A IA só preenche campos, e a pessoa confirma.

## 4. Plano de resposta a vazamento

Incidente é qualquer evento **confirmado** que afete o sigilo, a integridade, a disponibilidade ou a autenticidade dos dados. Exemplos: alguém entrar na conta de outra pessoa, uma chave secreta publicada, cópias expostas ou perda do banco.

**Responsável:** Mayerikson. **Substituto:** a definir.

### Primeiras horas: conter

1. Anote a data e a hora em que soube. Os prazos contam a partir de quando se sabe que dados pessoais foram afetados.
2. Feche a porta, conforme o caso:
   - **chave secreta do Supabase exposta:** troque no painel do Supabase;
   - **chave do Gemini exposta:** apague no Google AI Studio e crie outra nos Secrets;
   - **conta invadida:** troque a senha, encerre as sessões e confira a segunda etapa;
   - **falha no app:** desligue o app no Streamlit até corrigir;
   - **conta do GitHub, Supabase ou Streamlit invadida:** recupere a conta e troque todas as chaves.
3. Guarde provas antes de limpar: registros do Supabase, telas e horários. Não coloque nada disso no GitHub.

### Primeiro dia: avaliar

Responda por escrito: quais dados, de quantas pessoas, desde quando, por qual causa e que mal isso pode fazer.

A comunicação é obrigatória quando o incidente pode causar **risco ou dano relevante**. Pela Resolução CD/ANPD nº 15/2024 (art. 5º), isso exige duas condições: poder afetar de forma significativa interesses e direitos das pessoas **e** envolver ao menos um dos tipos listados, como dado sensível, senha ou grande escala. Quase tudo aqui é dado de saúde; portanto, considere a segunda condição atendida.

### Até 3 dias úteis: avisar

| Quem | Prazo | Como |
| --- | --- | --- |
| ANPD | 3 dias úteis; complemento em até 20 dias úteis (art. 6º) | Formulário e petição eletrônica em https://www.gov.br/anpd/pt-br/assuntos/incidente-de-seguranca |
| Pessoas afetadas | 3 dias úteis (art. 9º) | E-mail individual, em linguagem simples |
| ANPD, de novo | Até 3 dias úteis depois do prazo acima (art. 9º, § 4º) | Declaração de que as pessoas foram avisadas |

⚖️ Agentes de pequeno porte podem ter prazo em dobro, mas quem faz tratamento de alto risco pode perder esse benefício (Resolução CD/ANPD nº 2/2022, arts. 3º, 4º e 14). **Planeje com 3 dias úteis.**

Modelo de aviso às pessoas:

> Em [data], soubemos que [o que aconteceu, em uma frase]. Foram afetados estes dados seus: [quais]. Isso pode causar [riscos]. Já fizemos: [medidas]. Recomendamos que você: [trocar a senha, desconfiar de mensagens etc.]. Dúvidas: [contato]. [Se houve demora, o motivo.]

### Depois: registrar

Guarde por **no mínimo 5 anos** o registro de todo incidente, comunicado ou não (art. 10): quando soube, o que houve, dados e número de pessoas, avaliação do risco, correções e os avisos feitos, ou por que não houve aviso. Guarde fora do repositório, que é público.

## 5. O que um advogado precisa revisar

- [ ] **Aplicação da lei** ao teste com 10 pessoas e a uma futura cobrança.
- [ ] **Transferência para fora do Brasil** (art. 33). Supabase, Streamlit e Google ficam no exterior. Verificar o mecanismo adequado, como as cláusulas-padrão da Resolução CD/ANPD nº 19/2024, e se os contratos dos fornecedores as adotam. Avaliar se o consentimento atual, que cita "servidores fora do Brasil", basta.
- [ ] **Texto do consentimento** e da política, inclusive a declaração de idade.
- [ ] **Contratos** de tratamento de dados com Supabase, Streamlit e Google.
- [ ] **Gemini:** uso com dado de saúde. O plano gratuito não serve para isso, pelos próprios termos. Os termos também proíbem uso em prática clínica ou para dar orientação médica.
- [ ] **Chave gratuita da própria pessoa:** o app avisa para não falar de doença nesse modo, mas não consegue impedir. Avaliar se basta.
- [ ] **Encarregado** (art. 41): se pode ser dispensado como agente de pequeno porte ou se o tratamento é de alto risco. Mesmo com dispensa, é preciso um canal de contato.
- [ ] **Relatório de impacto** (art. 38): a ANPD pode exigir, inclusive para dado sensível.
- [ ] **Registro das operações** (art. 37): se a seção 2 basta.
- [ ] **Prazos de guarda:** a conta excluída apaga também a prova do consentimento. Decidir se algo deve ser mantido e por quanto tempo.
- [ ] **Contas paradas:** hoje os dados ficam até a pessoa excluir. Definir um prazo.
- [ ] **Saúde e responsabilidade:** o aceite informa, mas não elimina a responsabilidade. O CDC (Lei nº 8.078/1990) responsabiliza o serviço por informação insuficiente sobre riscos (art. 14), manda informar o risco de forma ostensiva (art. 9º) e anula cláusula que afaste essa responsabilidade (arts. 25 e 51, I). Rever o texto dos termos com isso em mente.
- [ ] **Profissão de educação física:** a Lei nº 9.696/1998 reserva a atividade a quem tem registro no CREF. Como o app monta uma ficha, avaliar se é preciso um responsável técnico e se a empresa precisa de registro.
- [ ] **Vídeos de terceiros:** a lista com links do Leandro Twin aparece para todas as contas. Pedir autorização por escrito, sobretudo antes de cobrar.
- [ ] **Termos e avisos de saúde** (`streamlit_nuvem/termos.md`): ajudam a informar a pessoa, mas não afastam sozinhos a responsabilidade.
- [ ] **Alimentação:** se a estimativa de energia e as orientações gerais ficam fora do que é privativo do nutricionista (Lei nº 8.234/1991).

## 6. O que falta fazer, sem advogado

- [ ] Preencher o contato em `[privacidade]`, nos Secrets.
- [ ] Usar chave paga do Gemini, com limite de gasto.
- [ ] Ligar a segunda etapa no app, no GitHub, no Supabase e no Google.
- [ ] Definir um substituto para o plano de resposta e simular um incidente uma vez.
- [ ] Rever este documento quando mudar um fornecedor, um dado guardado ou a política.

## Fontes consultadas em 30/12/2026

- LGPD, Lei nº 13.709/2018: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm
- ANPD, comunicação de incidente: https://www.gov.br/anpd/pt-br/assuntos/incidente-de-seguranca
- Resolução CD/ANPD nº 15/2024, incidentes: https://www.legisweb.com.br/legislacao/?id=458235 (reprodução; confira no Diário Oficial)
- Resolução CD/ANPD nº 2/2022, pequeno porte: https://www.normasbrasil.com.br/norma/resolucao-2-2022_426801.html (reprodução)
- Resolução CD/ANPD nº 19/2024, transferência internacional: https://www.in.gov.br/en/web/dou/-/resolucao-cd/anpd-n-19-de-23-de-agosto-de-2024-580095396
- Termos da API do Gemini: https://ai.google.dev/gemini-api/terms
