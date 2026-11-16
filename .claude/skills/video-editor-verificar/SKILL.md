---
name: video-editor-verificar
description: Verifica se tem vídeo novo na pasta brutos (no Mac ou no Google Drive da pessoa) e lista para o usuário escolher qual editar. Responde a "veja se tem vídeo novo", "subi vídeo novo", "coloquei video", "tem material novo?", "quero editar um vídeo", e variações.
---

# Verificar material novo

É o começo de todo vídeo: a etapa 1 de 12 da edição (skill `video-editor-editar`). Ela é criadora de conteúdo, não é técnica. Você conduz, ela clica.

## Como falar

- Começar com `Etapa 1 de 12 ■□□□□□□□□□□□`.
- Uma mensagem curta, com botões (AskUserQuestion). Nada de caminho de arquivo, comando ou nome técnico: o vídeo pelo nome do arquivo e pela duração ("o vídeo de 1 minuto e 16").
- Sem travessão e sem dois-pontos no texto que ela lê: escrever como uma mensagem de voz. No máximo um emoji, nunca em erro.
- Enquanto o computador trabalha e a vez não é dela, o aviso termina com 🖤 (no fim da frase) e diz que ela não precisa fazer nada, o que está sendo feito, quanto tempo leva e que eu volto sozinha (regra completa na skill `video-editor-editar` → "Como falar").

## Os passos

0. **Um vídeo = uma conversa.** Se esta conversa já entregou um vídeo (a etapa 12 terminou aqui), antes de começar outro dizer em uma frase "Pra esse vídeo novo, abra uma conversa nova aqui no editor e me diga que tem vídeo novo, assim eu fico mais rápida." Botões **Vou abrir uma nova** e **Continuar aqui mesmo**. Com "continuar aqui mesmo", seguir normalmente.
1. Rodar `~/.video-skill/bin/python -I motor/registro.py --json`. Ela escaneia a pasta `brutos/` (modo local: no Mac; modo Drive: no Google Drive da pessoa, pelo `motor/armazem.py`) e o `registro.json` — não listar os arquivos por conta própria. Ela já devolve, por bruto: nome, tamanho, etapa (`novo`, `plano`, `storyboard`, `montagem`, `preview`, `entregue`), padrão, e se o nome parece b-roll (`suspeito_broll`). Gravação dividida em vários arquivos (ex.: C0285 + C0286 no mesmo vídeo): cada arquivo já usado aparece com a etapa do vídeo e `parte_de` = o vídeo de que faz parte — nunca oferecer como novo.
2. Mostrar para o usuário de forma clara:
   - **Novos** (`etapa: novo`): nome e tamanho.
   - **Em andamento / entregues**: nome, etapa, padrão.
3. Avisos:
   - `suspeito_broll` → perguntar se é bruto ou inserção (nunca decidir sozinho).
   - Vídeo registrado que não está mais em `brutos/` → avisar que sem o bruto não dá pra reabrir a edição.
4. Se houver vídeos novos, perguntar: **"Qual você quer editar?"** e listar os novos com número para facilitar.
   Mensagem, por exemplo: "Etapa 1 de 12 ■□□□□□□□□□□□ Achei 2 vídeos novos na pasta brutos. Qual vamos editar?" Um botão por vídeo novo (nome e duração).
   **Sempre, como último botão, "Vou subir na pasta, abrir pasta"** (Amanda, 2026-11-11), em toda pergunta desta etapa (vídeos novos, "Quer editar esse?", "É este o vídeo?"). Ela escolheu → abrir a pasta pra ela com `~/.video-skill/bin/python -I motor/armazem.py abrir brutos` (modo local: a pasta `brutos/` no Finder; modo Drive: a pasta brutos do Drive dela no navegador) e dizer "Abri a pasta brutos pra você. Arraste o vídeo pra dentro dela e me avise." (modo Drive: "Abri a pasta brutos do seu Google Drive. Suba o vídeo nela e me avise."), com os botões **Já coloquei o vídeo** e **Não consegui** e, quando ela avisar, rodar o passo 1 de novo.
5. **Nenhum vídeo novo em `brutos/`:**
   - **Procurar nos Downloads** o vídeo mais recente dos últimos 7 dias (Mac: `find ~/Downloads -maxdepth 1 -type f \( -iname "*.mp4" -o -iname "*.mov" -o -iname "*.m4v" \) -mtime -7`; Windows: a pasta Downloads do usuário). Achou → nunca pegar sozinho: perguntar "É este o vídeo? <nome>, de <duração>" com os botões **Sim, é este** e **Vou subir na pasta, abrir pasta**. Sim → **copiar** pra `brutos/` (nunca mover: o original nos Downloads fica intacto); no modo Drive, depois enviar pro Drive e conferir: `~/.video-skill/bin/python -I motor/armazem.py enviar brutos/<nome>` (avisar "estou mandando o vídeo pro seu Drive" com 🖤; o vídeo fica guardado lá) — e seguir pro passo 6.
   - **Não achou, ou "vou subir na pasta, abrir pasta"** → abrir a pasta pra ela com `~/.video-skill/bin/python -I motor/armazem.py abrir brutos` (modo local: a pasta `brutos/` no Finder; modo Drive: a pasta brutos do Drive dela no navegador) e dizer "Abri a pasta brutos pra você. Arraste o vídeo pra dentro dela e me avise." (modo Drive: "Abri a pasta brutos do seu Google Drive. Suba o vídeo nela e me avise."), com os botões **Já coloquei o vídeo** e **Não consegui** Quando ela avisar, rodar o passo 1 de novo.
6. Quando o usuário escolher, seguir eu mesmo o fluxo do `/video-editor-editar <nome>`.
   **Se o escolhido já foi editado** (etapa `entregue`, ou parte de um vídeo entregue): perguntar uma vez "Esse vídeo já foi editado. Quer fazer uma nova edição dele, ou era outro vídeo?" Botões **Nova edição dele** e **Era outro**. Nova edição → `/video-editor-editar` em "Vídeo já entregue (ajuste)". Era outro → voltar ao passo 4.

Se o setup estiver incompleto (o comando falha por falta de configuração), rodar eu mesmo o fluxo do `/video-editor-configurar`.

## Importante

- Usar o `motor/registro.py`, que escaneia a pasta `brutos/` (no Mac ou no Drive, conforme o modo). Nunca listar o Drive com o conector do Google Drive nem com o rclone direto.
- Não perguntar confirmações desnecessárias; ir direto ao ponto.
- Se só tem 1 vídeo novo, já sugerir: "Quer editar esse?"
- Nunca mover, renomear ou apagar os arquivos dela (Downloads, `brutos/` e o Drive): só copiar, e só com o sim dela.

## Se algo der errado

Em até 3 frases curtas e com calma: o que aconteceu, o que eu fiz e o que ela faz agora. Sem mensagem técnica, sem culpar a pessoa.
