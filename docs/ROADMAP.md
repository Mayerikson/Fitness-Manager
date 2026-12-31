# Roadmap

Atualizado na 5.1.0-beta.36, em 30/12/2026. O histórico do que já saiu está em `CHANGELOG.md`.

Regra de prioridade: primeiro o que protege os dados, depois o que atrapalha o treino, depois o resto. Não construir para muitos usuários antes de o app ser útil para um.

## Feito

- Registro de treino, ficha, dia, evolução, cardio e vídeos em um app, com um login.
- Entrevista inicial por voz ou texto; as regras decidem o treino e explicam o motivo.
- Autorização separada para saúde e IA, política de privacidade, cópia completa, restauração e exclusão da conta.
- Segunda etapa no login, exigida pelo banco; sair dos outros aparelhos; troca de senha.
- Tela de treino com progresso, cronômetro e resumo; modo escuro.
- Ficha que sugere mais séries aos poucos para quem está começando ou voltando.
- Lembrete mensal de baixar a cópia dos dados.
- Resumo da semana, comparado com a anterior, na aba Evolução.
- Adicionar, corrigir e apagar vídeos próprios na aba Vídeos.
- Limite de 20 usos da IA por dia para cada pessoa.
- "Esqueci minha senha", pronto e desligado até a configuração em `docs/NUVEM.md`.
- Vídeos automáticos, avisos de saúde, termos e orientação geral de alimentação.
- Treino guiado, com vídeo oferecido por exercício, fichas e técnicas explicadas e cronômetro com alarme.
- Modo inteligente com chave própria, perguntas e respostas e mensagens de incentivo.
- Visual novo para celular e atalho para música.
- Nome Anilha, entrevista curta, prioridade por parte do corpo e treino só do que a pessoa quer.
- Inventário dos dados e plano de resposta a vazamento em `docs/LGPD.md`.

## Agora: uso real (3 a 4 semanas)

- [ ] Fazer ao menos 10 treinos reais no celular e anotar o que atrapalha.
- [ ] Ligar a segunda etapa e baixar a primeira cópia dos dados.
- [ ] Usar chave paga do Gemini, com limite de gasto, porque os relatos têm dados de saúde.
- [ ] Testar em iPhone (Safari): microfone, cronômetro e login lembrado.

## Depois: antes da segunda pessoa usar

- [ ] Plano pago do Supabase, com cópia diária automática.
- [ ] Ligar "Esqueci minha senha": endereço de retorno e serviço de e-mail próprio no Supabase.
- [ ] Contato oficial do responsável pelos dados em `[privacidade]`, nos Secrets.
- [ ] Revisão da política e da transferência internacional de dados por um advogado.
- [ ] Revisão das regras de treino por um profissional de educação física.
- [ ] Definir um substituto e simular uma vez o plano de resposta a vazamento, em `docs/LGPD.md`.
- [ ] Cadastro aberto, com confirmação de e-mail.
- [ ] Autorização por escrito para listas de vídeos de terceiros, ou vídeos próprios.

## Mais adiante: produto

- [ ] Consultar o nome Anilha no INPI, nas lojas de aplicativos e como endereço de internet, antes de divulgar.
- [ ] Teste gratuito com 10 pessoas, 5 mulheres e 5 homens, de preferência quem parou de treinar; medir quantas continuam depois de 1 mês.
- [ ] Só se 5 ou mais continuarem: testar preço e avaliar um app nativo para iPhone e Android.
- [ ] Lembretes fora do app (e-mail ou notificação), com autorização e opção de desligar.
- [ ] Missões semanais opcionais, sem punir quem falta.

## Não fazer por enquanto

- Módulo de dieta com metas de calorias.
- IA decidindo carga ou treino sozinha.
- Anúncios ou venda de dados.
