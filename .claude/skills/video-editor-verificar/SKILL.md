---
name: video-editor-verificar
description: Verifica se tem vídeo novo na pasta brutos/ local e lista para o usuário escolher qual editar. Responde a "veja se tem vídeo novo", "subi vídeo novo", "coloquei video", "tem material novo?", "quero editar um vídeo", e variações.
---

# Verificar material novo

É o começo de todo vídeo: o primeiro passo da edição (skill `video-editor-editar`). Ela é criadora de conteúdo, não é técnica. Você conduz, ela clica.

## Como falar

- Sem contagem de etapas aqui (ela só aparece nas etapas da página, "Etapa N de 5").
- Uma mensagem curta, com botões (AskUserQuestion). Nada de caminho de arquivo, comando ou nome técnico: o vídeo pelo nome do arquivo e pela duração ("o vídeo de 1 minuto e 16").
- Sem travessão e sem dois-pontos no texto que ela lê: escrever como uma mensagem de voz. No máximo um emoji, nunca em erro.
- Enquanto o computador trabalha e a vez não é dela, o aviso termina com 🖤 (no fim da frase) e diz que ela não precisa fazer nada, o que está sendo feito, quanto tempo leva e que eu volto sozinha (regra completa na skill `video-editor-editar` → "Como falar").

## Os passos

0. **Um vídeo = uma conversa.** Se esta conversa já entregou um vídeo (a etapa 12 terminou aqui), antes de começar outro dizer em uma frase "Pra esse vídeo novo, abra uma conversa nova aqui no editor e me diga que tem vídeo novo, assim eu fico mais rápida." Botões **Vou abrir uma nova** e **Continuar aqui mesmo**. Com "continuar aqui mesmo", seguir normalmente.
1. Rodar `~/.video-skill/bin/python -I motor/registro.py --json`. Ela escaneia a pasta `brutos/` local e o `registro.json` — não listar os arquivos por conta própria. Ela já devolve, por bruto: nome, tamanho, etapa (`novo`, `plano`, `storyboard`, `montagem`, `preview`, `entregue`), padrão, e se o nome parece b-roll (`suspeito_broll`). Gravação dividida em vários arquivos (ex.: C0285 + C0286 no mesmo vídeo): cada arquivo já usado aparece com a etapa do vídeo e `parte_de` = o vídeo de que faz parte — nunca oferecer como novo.
2. Mostrar para o usuário de forma clara:
   - **Novos** (`etapa: novo`): nome e tamanho.
   - **Em andamento / entregues**: nome, etapa, padrão.
3. Avisos:
   - `suspeito_broll` → perguntar se é bruto ou inserção (nunca decidir sozinho).
   - Vídeo registrado que não está mais em `brutos/` → avisar que sem o bruto não dá pra reabrir a edição.
4. **Um vídeo só ou várias partes?** Antes de "qual vamos editar", sempre confirmar se cada vídeo novo é de fato um vídeo só:
   - **2 ou mais vídeos novos:** "Esses vídeos são separados ou partes de um vídeo só?" Botões **São vídeos separados**, **São partes de um vídeo só** e **Vou subir na pasta, abrir pasta**.
   - **1 vídeo novo:** a pergunta "Quer editar esse?" ganha o botão **Gravei em mais de uma parte** (as outras partes ainda não estão na pasta → abrir a pasta `brutos/` e esperar ela avisar).
   - **Partes de um vídeo só:** perguntar quais (AskUserQuestion com várias escolhas, um item por vídeo novo) e **a ordem**: propor pela hora em que cada um foi gravado (`ffprobe -show_entries format_tags=creation_time`; sem ela, ou com a parte ainda fora do computador, a data da lista de vídeos: `registro.py --json` → `data`) e confirmar com botões **Essa ordem está certa** / **Outra ordem** (outra → ela diz a ordem no chat). A ordem fica fixa desde o começo. Depois, um vídeo só com essas partes, nessa ordem: `motor/registro.py iniciar "<1ª parte>" <estilo> <marca> --partes "<2ª>" "<3ª>"` (o projeto com o nome da 1ª parte; `motor/LEIA-ME.md` → "Vídeo gravado em mais de um arquivo"), e o resto do fluxo com os mesmos comandos de sempre (a transcrição e o som juntam as partes sozinhos).
   Depois, se houver vídeos novos, perguntar: **"Qual você quer editar?"** e listar os novos com número para facilitar (as partes de um vídeo só contam como um).
   Mensagem, por exemplo: "Achei 2 vídeos novos na pasta brutos. Qual vamos editar?" Um botão por vídeo novo (nome e duração).
   **Sempre, como último botão, "Vou subir na pasta, abrir pasta"**, em toda pergunta desta etapa (vídeos novos, "Quer editar esse?", "É este o vídeo?"). Ela escolheu → abrir a pasta `brutos/` no Finder/Explorer dela (Mac `open brutos`; Windows `explorer brutos`; Linux `xdg-open brutos`), dizer "Abri a pasta brutos pra você. Ela fica em <o caminho em palavras simples, a partir da Mesa, ex.: Mesa → EditorReels.nosync → brutos>. Arraste o vídeo pra dentro dela e me avise." (as duas coisas: abrir e dizer onde fica, pra ela achar sozinha depois) e, quando ela avisar, rodar o passo 1 de novo.
5. **Nenhum vídeo novo em `brutos/`:**
   - **Procurar nos Downloads** o vídeo mais recente dos últimos 7 dias (Mac: `find ~/Downloads -maxdepth 1 -type f \( -iname "*.mp4" -o -iname "*.mov" -o -iname "*.m4v" \) -mtime -7`; Windows: a pasta Downloads do usuário). Achou → nunca pegar sozinho: perguntar "É este o vídeo? <nome>, de <duração>" com os botões **Sim, é este** e **Vou subir na pasta, abrir pasta**. Sim → **copiar** pra `brutos/` com `motor/registro.py copiar "<caminho>"` (nunca mover: o original nos Downloads fica intacto; **o vídeo fica com o mesmo nome do arquivo dela**, nunca renomeado — só ganha " (2)" se já existe em `brutos/` outro vídeo com esse nome; se é o mesmo vídeo, usa o que já está lá) e seguir pro passo 6.
   - **Não achou, ou "vou subir na pasta, abrir pasta"** → abrir a pasta `brutos/` pra ela (Mac `open brutos`; Windows `explorer brutos`; Linux `xdg-open brutos`) e dizer "Abri a pasta brutos pra você. Ela fica em <o caminho em palavras simples, a partir da Mesa, ex.: Mesa → EditorReels.nosync → brutos>. Arraste o vídeo pra dentro dela e me avise." (as duas coisas: abrir e dizer onde fica, pra ela achar sozinha depois) Quando ela avisar, rodar o passo 1 de novo.
6. Quando o usuário escolher, seguir eu mesmo o fluxo do `/video-editor-editar <nome>`.
   **Se o escolhido já foi editado** (etapa `entregue`, ou parte de um vídeo entregue): perguntar uma vez "Esse vídeo já foi editado. Quer fazer uma nova edição dele, ou era outro vídeo?" Botões **Nova edição dele** e **Era outro**. Nova edição → `/video-editor-editar` em "Vídeo já entregue (ajuste)". Era outro → voltar ao passo 4.

Se o setup estiver incompleto (o comando falha por falta de configuração), rodar eu mesmo o fluxo do `/video-editor-configurar`.

## Importante

- Usar o `motor/registro.py`, que escaneia a pasta `brutos/` local.
- Não perguntar confirmações desnecessárias; ir direto ao ponto.
- Se só tem 1 vídeo novo, já sugerir: "Quer editar esse?" (com o botão **Gravei em mais de uma parte**, passo 4)
- Nunca mover, renomear ou apagar os arquivos dela (Downloads e `brutos/`): só copiar, e só com o sim dela. O bruto mantém o nome que ela deu, mesmo que pareça estranho (código de câmera, letras e números): o nome só muda se for duplicado, com " (2)", pelo `motor/registro.py copiar`.

## Se algo der errado

Em até 3 frases curtas e com calma: o que aconteceu, o que eu fiz e o que ela faz agora. Sem mensagem técnica, sem culpar a pessoa.
