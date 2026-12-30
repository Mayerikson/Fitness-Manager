# Ver os treinos em qualquer lugar

O celular registra o treino, com ou sem internet. Quando há conexão, ele envia os treinos concluídos ao seu banco privado. A aba **Evolução** do app mostra os gráficos, com o mesmo login. O painel do Streamlit é opcional e serve para ver em tela grande.

Só treinos são enviados. Peso, medidas e alimentação continuam no PC.

Os nomes dos menus podem mudar um pouco nos sites.

## 1. Criar o banco (Supabase)

1. Crie uma conta e um projeto gratuito em https://supabase.com.
2. Abra **SQL Editor**, cole todo o conteúdo de `supabase/schema.sql` e execute.
3. Em **Authentication**, abra **Users** e crie um usuário com seu e-mail e uma senha forte, que você não usa em outro lugar. Marque a opção de confirmar o e-mail automaticamente.
4. Nas configurações de **Authentication**, desligue **Allow new users to sign up**. Assim ninguém mais cria conta no seu banco.
5. Copie a **URL do projeto** e a chave **publicável**, que começa com `sb_publishable_`.

A chave publicável pode aparecer no site. **Nunca** use nem compartilhe a chave secreta (`sb_secret_` ou `service_role`): ela ignora as regras de privacidade.

## 2. Ligar o celular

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

## 3. Publicar o painel (Streamlit, opcional)

1. Entre em https://share.streamlit.io com sua conta do GitHub e crie um app a partir deste repositório.
2. Branch: `main`. Arquivo principal: `streamlit_nuvem/app.py`.
3. Em **Advanced settings**, no campo **Secrets**, cole:

   ```toml
   [supabase]
   url = "https://SEU-PROJETO.supabase.co"
   key = "sb_publishable_..."
   ```

4. Publique, abra o endereço e entre com o mesmo e-mail e senha.
5. Recomendado: em **Settings → Sharing**, restrinja o acesso ao seu e-mail. O painel já pede login; isso acrescenta uma segunda barreira. Para usar a demonstração como portfólio, deixe público: visitantes sem senha só veem dados fictícios.

## Confira a privacidade

Abra o painel em uma janela anônima. Sem sua senha, só a demonstração deve funcionar.

## Bom saber

- **Projeto pausado:** no plano gratuito, o Supabase pausa o projeto depois de uma semana com pouca atividade. Reative no painel do Supabase. Enquanto isso, os treinos ficam no celular e são enviados depois.
- **Painel dormindo:** o Streamlit hiberna o app sem visitas. Toque no botão para acordar.
- **Correções:** corrija no celular; o treino é reenviado. Se usar dois celulares, corrija no mesmo aparelho em que registrou.
- **Levar para o PC:** no painel, use **Baixar treinos para o PC** e importe o arquivo no Streamlit local.
- **Atualizar o projeto:** ao subir uma versão nova por zip, preserve o seu `config.js` preenchido.
- **Apagar tudo da nuvem:** exclua o projeto no Supabase. Os treinos do celular permanecem.
