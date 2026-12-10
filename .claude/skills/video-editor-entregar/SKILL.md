---
name: video-editor-entregar
description: Entrega um vídeo aprovado no editor de vídeo — renderiza, copia pra pasta editados/ local, guarda a versão, limpa os temporários e faz backup. Use quando a pessoa aprovar o preview e pedir pra finalizar, renderizar ou entregar.
argument-hint: "[nome do vídeo]"
---

# Entregar um vídeo

**As regras da Entrega estão em `motor/regras/entrega.md`: ler antes de começar.** Onde este passo a passo e elas não baterem, valem elas.

É a última etapa da edição (Entrega, "Etapa 5 de 5" na página) (skill `video-editor-editar`): o vídeo final, a capa e a legenda do post. Ela é criadora de conteúdo, não é técnica: você conduz, ela clica, e o fim tem que ter gosto de vídeo pronto.

## Como falar

- Começar com `Etapa 5 de 5 · Entrega` (a mesma contagem da página).
- Uma mensagem curta por vez, com botões. Frases curtas, sem palavra técnica, sem caminho de arquivo nem comando.
- Avisar o tempo antes de montar o vídeo final ("vou montar o seu vídeo final, leva uns minutos ⏳").
- Comemorar quando fica pronto, em uma linha, com um emoji no fim. No máximo um emoji por mensagem, nunca em erro.
- No chat, só dizer qual aba mudou ("atualizei a aba Entrega").
- Sem travessão e sem dois-pontos no texto que ela lê: escrever como uma mensagem de voz.

## Os passos

Vídeo: $ARGUMENTS (se vazio, usar o que está em preview; se houver mais de um, perguntar).

1. Só entregar com **aprovação explícita** do preview nesta conversa.
2. **Sempre em segundo plano:** antes, o aviso de espera 🖤 no chat ("estou fazendo o seu vídeo final, a aba Entrega mostra quanto falta; você não precisa fazer nada agora, eu volto sozinho"). Rodar `~/.video-skill/bin/python -I motor/entregar.py projetos/<slug>` com `run_in_background`, **nunca** em primeiro plano (o comando de primeiro plano morre em 10 min e o render recomeçaria do zero). Ler a saída uns 10 s depois:
   - `TEMPO: …` → repassar a ela o tempo previsto, em uma frase;
   - `POUCO ESPAÇO: …` (menos de 3 GB livres; o vídeo final sai na velocidade normal, mas pode faltar espaço) → dizer quanto há livre e oferecer apagar com botões, um item por vez, da lista que o script imprime (a página mostra a mesma lista no cartão de espera). Cada item é uma pergunta com os botões do chat, e o comando só roda depois do clique dela no sim, com `--ela-confirmou` (sem isso ele recusa). Itens "do editor" (temporários, backups antigos, CapCut): `motor/espaco.py liberar <id> --ela-confirmou`. Itens dela (Downloads, gravação de vídeo já entregue): `motor/espaco.py lixeira "<caminho>" --ela-confirmou`, avisando que o espaço só volta ao esvaziar a Lixeira; esvaziar a Lixeira (`motor/espaco.py esvaziar-lixeira --ela-confirmou`) apaga de vez **tudo** o que está na Lixeira do computador, não só o que o editor colocou: dizer isso na pergunta e pedir o sim dela pra isso separadamente. Rodar sempre o comando que a lista mostra em cada item (`motor/espaco.py ver`). `POUCO ESPAÇO NO RENDER: …` = faltou disco no meio e o render recomeçou sozinho com 1 ajudante (mais lento): dizer isso a ela em uma frase.
   - `❌ já estou fazendo o vídeo final neste vídeo` → já tem um render rodando: não rodar outro, esperar.
   - `MONTANDO: …` → reentrega: a montagem é refeita antes (a limpeza da entrega anterior tirou arquivos dela); segue sozinho.
   - **Comando que passa do limite do chat NÃO morre: vai pra segundo plano e continua**. Nunca rodar a entrega de novo por achar que ela falhou: conferir antes com `ps`/a trava (`cache/trabalhando.json`) e o `entrega/render.log`. Foi assim que as clientes ficaram com dois vídeos no Drive.
   - Reclamação de lentidão ou vídeo estranho: ler o `entrega/render.log` do projeto (espaço, memória, workers, o que o HyperFrames disse, tempo real) antes de supor qualquer coisa.
   O script:
   - faz o vídeo final com o chip de vídeo do computador (`--gpu`; sem o chip, cai sozinho no método de antes) e grava o andamento de verdade na página (porcentagem e "faltam uns N min", pela velocidade medida); se o render parar de andar por 8 min, para e diz que travou;
   - copia pra `editados/<nome-do-bruto>-<padrão>.mp4` (se já existir: `-v2`, `-v3`… nunca sobrescreve) e **na mesma hora** a aba Entrega mostra o vídeo com o botão **Baixar o vídeo** (vai pra pasta Downloads dela pelo navegador; o clique fica anotado em `painel.json` → `entrega.baixado`; o Claude não precisa fazer nada nem esperar por isso);
   - guarda as decisões e a versão do motor/padrão usada (pra reabrir igual);
   - apaga só os temporários (automático, sem perguntar) — o storyboard (`storyboard/q` + vídeo leve) fica, pra página do vídeo continuar mostrando tudo depois da entrega;
   - deixa rodando **por trás**, sem travar nada, o `motor/entrega_fundo.py`: a cópia de segurança em `_backup/` (5 mais recentes) e, no pacote das clientes, a subida pro Google Drive. A aba Entrega mostra cada item ("Cópia de segurança · compactando" → "guardada").
   Quando termina (`✅ VIDEO PRONTO`): dizer a ela, em uma linha, que o vídeo está pronto pra baixar na aba Entrega e que a capa e a legenda vêm em seguida, e seguir direto pra capa e a legenda. **Nunca** rodar `painel.py trabalhando entrega` pra capa e legenda (escondia o vídeo pronto): a aba já mostra "Capa e legenda do post · o Claude está preparando".
3. Conferir 3–4 quadros do MP4 antes de anunciar (se algo estiver diferente do preview, avisar). Conferir também a página do vídeo: Storyboard (quadros aparecem), Mídias (miniaturas aparecem) e Entrega (vídeo toca) — nada que a página mostra pode sumir na entrega.
4. **Capa e legenda do post** (`motor/post.py`):
   - **Capa.** `motor/post.py projetos/<slug> candidatos` separa 12 quadros do vídeo que ela gravou (do vídeo cortado quando o original não está no computador; limpos, com a cor escolhida, rosto visível e nítidos) numa folha numerada (`entrega/candidatos.jpg`). Olhar a folha e escolher o melhor pra primeira versão: olhos abertos, expressão forte, nunca no meio de uma palavra com a boca torta. Título de 2 a 5 palavras tirado do gancho. `motor/post.py projetos/<slug> capa <nº> "Título"` faz a capa no estilo do padrão (`padrao.json` → `capa`: fonte "Classic" do Instagram, caixa arredondada por linha, no meio da tela), sem cobrir o rosto e dentro do recorte 4:5 do perfil. **Na aba Entrega, ela mesma troca a foto (os 12 candidatos) e a cor da caixa (branca ou preta)**: a capa é refeita na hora e a aprovação volta a zero. Conferir a capa com os olhos antes de mostrar (título inteiro, rosto livre, dentro da linha tracejada); se o programa avisar que não há espaço, escolher outro quadro ou um título mais curto.
   - **Legenda.** Só com o prompt da marca (`marcas/<marca>/legenda.md`): seguir esse prompt a partir do roteiro ou da transcrição (`transcricao/aroll.txt`), escrever num arquivo temporário e gravar com `motor/post.py projetos/<slug> legenda <arquivo.txt>`. **Sem o prompt, não há legenda** (nunca inventar uma): a aba avisa que ela entra quando o prompt estiver pronto.
   - `motor/painel.py projetos/<slug> entrega "Seu vídeo, a capa e a legenda estão prontos"` → a aba **Entrega** mostra o vídeo, a capa (com a linha do recorte do perfil), a legenda com o botão Copiar, a caixa de comentário (🎤) e o botão **Aprovar capa e legenda**. A legenda também vai pra `editados/` ao lado do vídeo (`<nome>-legenda.txt`); a capa fica só no editor, por enquanto (`motor/post.py` → `CAPA_NOS_EDITADOS`).
5. Repassar o aviso do script em linguagem simples, por exemplo:
   > **Entregue:** aula-03-topo-livre.mp4 está em `editados/`.
   > Liberei 240 MB de temporários. O vídeo e tudo pra reeditar estão guardados.
   >
   > **Importante:** o backup é local (em `_backup/`). Se quiser segurança extra, copie a pasta pra um HD externo ou nuvem.

   No tom da etapa, por exemplo: "Etapa 5 de 5 · Entrega. Pronto! Seu vídeo está na pasta editados, junto com a legenda. Atualizei a aba Entrega, dá uma olhada na capa e na legenda e clique em Aprovar capa e legenda. Se quiser mudar algo, escreva no comentário (pode ditar no 🎤) e clique em Enviar comentários 🎬" Na mesma mensagem, o lembrete do backup em uma frase ("o backup fica só neste computador, vale copiar a pasta _backup pra um HD externo ou pra nuvem de vez em quando"). Botões **Aprovei capa e legenda** e **Mandei comentários** (ela aprova na página e confirma no chat; ao receber, `motor/pedidos.py projetos/<slug> ver`, e no fim `pedidos.py <pj> atender <id>`).
6. **Capa e legenda aprovadas na página** (`painel.json` → `entrega.aprovado`, confirmado no chat; o botão do chat não substitui o da página). Comentário → refazer a capa e/ou a legenda, rodar `motor/painel.py projetos/<slug> entrega "…"` de novo (o comentário atendido vai pro histórico) e esperar a nova aprovação. Aprovado → `~/.video-skill/bin/python -I motor/entrega_fundo.py projetos/<slug>` em segundo plano, pra capa e legenda irem na cópia de segurança (sem travar o chat).
7. **"O que achou?"** Uma pergunta só, com os botões **Amei**, **Está bom** e **Quero ajustar**. Amei ou Está bom → nada a fazer. Quero ajustar → uma pergunta curta do que não ficou bom e seguir "Vídeo já entregue (ajuste)" da skill `video-editor-editar` (a nova entrega vira `-v2`).
8. **Última linha, sempre:** "Pro próximo vídeo, abra uma conversa nova aqui no editor e me diga que tem vídeo novo." (Um vídeo = uma conversa: o Claude fica mais rápido e a conversa não precisa ser resumida no meio.)
9. Se o backup falhar, dizer que o vídeo está entregue e que o backup será tentado de novo na próxima entrega.

## Se algo der errado

Em até 3 frases curtas e com calma: o que aconteceu, o que eu fiz e o que ela faz agora. Sem mensagem técnica, sem culpar a pessoa.

**Semana:** depois de entregar, perguntar em que dia o vídeo vai ao ar ("Em que dia esse vai pro ar?", botões com os próximos dias) e pôr no quadro da semana com `motor/semana.py dia <slug> <AAAA-MM-DD>` + `motor/semana.py chat "<o que ela pediu>" "<o que eu fiz>"`; a etapa 6 **Semana** da página do vídeo (e `http://localhost:8787/semana`) mostra todos os vídeos editados aqui, um quadro só. Pedidos dela no chat sobre a semana ("mova o reel de sexta pra quinta", "troca os dois", "tira esse da semana", "postei o de segunda") → `semana.py dia` / `trocar` / `tirar` / `postado`, sempre seguido do `semana.py chat` com o pedido e uma resposta curta ("Feito. Quinta agora é o reel …"); o cartão desliza pro dia novo na página sozinho.

