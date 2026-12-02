# Entrada nutricional por imagem — integração opcional

## Fontes anexadas

O DOCX descreve um agente n8n que recebe texto/imagem via Evolution API,
classifica a mensagem, baixa imagem em Base64, converte para arquivo, analisa
alimentos com Vision, gera JSON estruturado e permite consultar registros do dia.
O JSON fornecido contém nós de webhook, switch de tipo, Evolution API, Vision,
Structured Output Parser e Google Sheets.

## Adaptação ao Fitness Manager

O fluxo é uma integração opcional, não substitui o registro local-first. O
Fitness Manager continua sendo a fonte canônica local; o n8n funciona como canal
de entrada. A estimativa visual nunca é tratada como medição ou dado nutricional
confirmado automaticamente.

### Contrato `fitness.meal-image-estimate.v1`

| Campo | Tipo | Regra |
|---|---|---|
| `schema_version` | string | valor fixo `fitness.meal-image-estimate.v1` |
| `event_id` | string | obrigatório, idempotente |
| `captured_at` | datetime | ISO 8601 com fuso |
| `source` | enum | `whatsapp_image` ou `manual_upload` |
| `foods` | array | nomes e porções estimadas; vazio se inconclusivo |
| `calories_kcal_estimate` | integer/null | estimativa, nunca valor medido |
| `protein_g_estimate` | number/null | estimativa, nunca valor medido |
| `confidence` | number/null | 0–1, se o modelo fornecer sinal calibrado |
| `review_status` | enum | `pending`, `confirmed`, `rejected` |
| `image_sha256` | string/null | hash; não guardar a imagem no log |
| `reviewed_at` | datetime/null | obrigatório após revisão |

## Gate obrigatório antes de gravar

1. Classificar texto, imagem e outros tipos.
2. Validar MIME type, tamanho, remetente e idempotência.
3. Analisar a imagem e gerar apenas uma estimativa.
4. Apresentar alimentos, porções e intervalo/estimativa ao usuário.
5. Solicitar confirmação ou correção.
6. Somente após confirmação, enviar o evento validado ao Fitness Manager.
7. Persistir como `source=estimate`, mantendo a distinção entre estimado,
   informado e confirmado.
8. Se imagem estiver inconclusiva, não registrar calorias/proteína.

## Limites de segurança

- Não diagnosticar doenças, prescrever dietas ou substituir nutricionista.
- Não inferir alergias, condições médicas ou composição exata a partir da imagem.
- Não assumir porção, óleo, molho ou ingredientes invisíveis como fatos.
- Respostas de visão são estimativas sujeitas a erro.
- A pessoa deve poder corrigir ou rejeitar o resultado.
- Não armazenar fotos nem transcrições em logs de observabilidade por padrão.

## Importação do workflow n8n

O arquivo `workflows/n8n/nutrition-image-agent.template.json` é uma cópia
sanitizada do JSON anexado: credenciais foram removidas, IDs da planilha foram
substituídos, o fluxo está inativo e os nós de envio/gravação estão desabilitados. Após importar, configurar credenciais e
IDs no ambiente próprio.

**Antes de produção:** inserir um nó explícito de confirmação humana antes do nó
`Append row in sheet`, revisar modelos/prompts, testar com imagens fictícias e
verificar o esquema de saída. O JSON original grava em Google Sheets; não deve
ser ativado sem esse gate e sem revisar as permissões.
