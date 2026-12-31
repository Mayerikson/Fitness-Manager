# Ver os treinos em qualquer lugar

O app do Streamlit é a tela principal: treino, meu dia, evolução e ficha, com um login só. O app offline é a reserva para quando não há internet na academia; ele envia os treinos depois.

Vão para o seu banco privado: treinos, ficha e o que você registrar em **Meu dia** (como se sente, peso, medidas, sono, dor e observação), além do perfil. O que está no SQLite do PC, como alimentação e registros antigos, continua só no PC.

Os nomes dos menus podem mudar um pouco nos sites.

## 1. Criar o banco (Supabase)

1. Crie uma conta e um projeto gratuito em https://supabase.com.
2. Abra **SQL Editor**, cole todo o conteúdo de `supabase/schema.sql` e execute.
3. Em **Authentication**, abra **Users** e crie um usuário com seu e-mail e uma senha forte, que você não usa em outro lugar. Marque a opção de confirmar o e-mail automaticamente.
4. Nas configurações de **Authentication**, desligue **Allow new users to sign up**. Assim ninguém mais cria conta no seu banco.
5. Copie a **URL do projeto** e a chave **publicável**, que começa com `sb_publishable_`.

A chave publicável pode aparecer no site. **Nunca** use nem compartilhe a chave secreta (`sb_secret_` ou `service_role`): ela ignora as regras de privacidade.

## 2. Ligar o app offline

1. Edite `academia_offline/config.js` no GitHub e preencha:

   ```js
   const SYNC_CONFIG = {
       url: "https://SEU-PROJETO.supabase.co",
       key: "sb_publishable_...",
   };
   ```

2. Salve na `main` e espere a publicação terminar em **Actions**.
3. No celular, com internet, abra o app, feche e abra de novo. O login aparece no topo da tela.
4. Entre com o e-mail e a senha do passo 1.3. Você entra uma vez só: o app continua conectado e sincroniza sozinho.

## 3. Publicar o app principal (Streamlit)

1. Entre em https://share.streamlit.io com sua conta do GitHub e crie um app a partir deste repositório.
2. Branch: `main`. Arquivo principal: `streamlit_nuvem/app.py`.
3. Em **Advanced settings**, escolha Python 3.11 ou mais novo e, no campo **Secrets**, cole:

   ```toml
   [supabase]
   url = "https://SEU-PROJETO.supabase.co"
   key = "sb_publishable_..."
   ```

4. Publique, abra o endereço e entre com o mesmo e-mail e senha.
5. Recomendado: em **Settings → Sharing**, restrinja o acesso ao seu e-mail. O painel já pede login; isso acrescenta uma segunda barreira. Para usar a demonstração como portfólio, deixe público: visitantes sem senha só veem dados fictícios.

## 4. Ligar a IA (opcional)

Permite escrever "dormi mal e meu ombro dói" em vez de marcar botões. A IA só entende o texto; as regras do app decidem o treino.

1. Crie uma chave em https://aistudio.google.com/apikey, com sua conta do Google.
2. No Streamlit, abra **Settings → Secrets** e acrescente, sem apagar o que já existe:

   ```toml
   [gemini]
   key = "SUA_CHAVE"
   ```

3. Salve. No primeiro acesso, a IA faz a entrevista inicial. Depois, o campo **Conte como você está** aparece na aba Treino.

**Gratuito ou pago?** No plano gratuito, o Google pode usar os textos para melhorar produtos, revisores humanos podem lê-los, e os termos pedem para não enviar informações sensíveis ou pessoais. Relato de dor é informação de saúde. Para uso real, ative o faturamento e um limite de gasto no projeto da chave; no plano pago, os textos não são usados para melhorar produtos.

Cada pessoa pode usar a IA 20 vezes por dia. O contador fica no banco; por isso, execute `supabase/schema.sql` antes de atualizar o app.

Esta chave é **secreta**: fica só nos Secrets, nunca no GitHub nem em conversas. São enviados apenas o que você escreve ou grava e as instruções; o app não guarda o áudio e não acrescenta peso, medidas nem e-mail.

## Confira a privacidade

Abra o painel em uma janela anônima. Sem sua senha, só a demonstração deve funcionar.

## Proteja a sua conta

No app, abra **Menu → Conta e privacidade**:

1. **Ligar a segunda etapa** e confirmar com um autenticador. Se perder o celular, remova o fator em **Authentication → Users**, no painel do Supabase.
2. **Baixar todos os meus dados** uma vez por mês. O plano gratuito não faz cópia automática.
3. Para mostrar um contato na política de privacidade, acrescente nos Secrets:

   ```toml
   [privacidade]
   contato = "SEU_CONTATO"
   ```

## Bom saber

- **Projeto pausado:** no plano gratuito, o Supabase pausa o projeto depois de uma semana com pouca atividade. Reative no painel do Supabase. Enquanto isso, os treinos ficam no celular e são enviados depois.
- **Painel dormindo:** o Streamlit hiberna o app sem visitas. Toque no botão para acordar.
- **Correções:** corrija no celular; o treino é reenviado. Se usar dois celulares, corrija no mesmo aparelho em que registrou.
- **Levar para o PC:** no painel, use **Baixar treinos para o PC** e importe o arquivo no Streamlit local.
- **Atualizar o projeto:** ao subir uma versão nova por zip, preserve o seu `config.js` preenchido.
- **Apagar tudo da nuvem:** exclua o projeto no Supabase. Os treinos do celular permanecem.
