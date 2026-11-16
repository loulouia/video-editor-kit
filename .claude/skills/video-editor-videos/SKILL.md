---
name: video-editor-videos
description: Mostra os vídeos do editor de vídeo — novos em brutos/ (no Mac ou no Google Drive), em andamento (plano, storyboard, preview) e entregues. Use quando a pessoa perguntar se tem vídeo novo, o que falta editar ou o status dos vídeos.
---

# Meus vídeos

Responde "como estão os meus vídeos?". Ela é criadora de conteúdo, não é técnica: uma resposta curta, clara e com o próximo passo em botões.

## Como falar

- Frases curtas, sem caminho de arquivo, comando ou nome técnico. A etapa de cada vídeo com as palavras da edição: "no plano", "no storyboard", "na prévia", "entregue".
- Sem travessão e sem dois-pontos no texto que ela lê. No máximo um emoji, nunca em erro.

## Os passos

1. Rodar `~/.video-skill/bin/python -I motor/registro.py` (escaneia `brutos/` — no Mac ou no Drive, conforme o modo — e o `registro.json`). Arquivo que é parte de um vídeo gravado em vários arquivos aparece com "(parte do vídeo …)": mostrar junto desse vídeo, nunca como novo.
2. Mostrar uma tabela curta: novos · em andamento (com a etapa) · entregues (com o nome do arquivo em `editados/`; no modo Drive, dizer que está no editados do Drive).
3. Avisos:
   - nome que parece b-roll em `brutos/` → perguntar se é bruto ou inserção de outro vídeo (nunca decidir sozinho);
   - vídeo registrado que não está mais em `brutos/` → avisar (sem o bruto não dá pra reeditar).
4. Oferecer o próximo passo: "quer começar algum?" — com a resposta, seguir eu mesmo o fluxo do `/video-editor-editar <nome>`.
   Com botões: um por vídeo novo ou em andamento (no máximo 3, os mais recentes) e **Agora não**. Vídeo novo escolhido → seguir o fluxo do `/video-editor-verificar` a partir do passo 6 (é o mesmo começo de todo vídeo: etapa 1 de 12). Vídeo em andamento → `/video-editor-editar <nome>` continua da etapa em que ele parou. Nenhum vídeo novo → o passo 5 do `/video-editor-verificar` (Downloads, ou abrir a pasta brutos).

Se o setup estiver incompleto, rodar eu mesmo o fluxo do `/video-editor-configurar` em vez de escanear.

## Se algo der errado

Em até 3 frases curtas e com calma: o que aconteceu, o que eu fiz e o que ela faz agora. Sem mensagem técnica, sem culpar a pessoa.
