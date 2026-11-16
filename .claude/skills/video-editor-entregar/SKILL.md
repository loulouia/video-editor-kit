---
name: video-editor-entregar
description: Entrega um vídeo aprovado no editor de vídeo — renderiza, põe na pasta editados (no Mac ou no Google Drive, conferido), guarda a versão, limpa os temporários e faz backup. Use quando a pessoa aprovar o preview e pedir pra finalizar, renderizar ou entregar.
argument-hint: "[nome do vídeo]"
---

# Entregar um vídeo

É a etapa 12 de 12 da edição (skill `video-editor-editar`): o vídeo final, a capa e a legenda do post. Ela é criadora de conteúdo, não é técnica: você conduz, ela clica, e o fim tem que ter gosto de vídeo pronto.

## Como falar

- Começar com `Etapa 12 de 12 ■■■■■■■■■■■■`.
- Uma mensagem curta por vez, com botões. Frases curtas, sem palavra técnica, sem caminho de arquivo nem comando.
- Avisar o tempo antes de montar o vídeo final ("vou montar o seu vídeo final, leva uns minutos ⏳").
- Comemorar quando fica pronto, em uma linha, com um emoji no fim. No máximo um emoji por mensagem, nunca em erro.
- No chat, só dizer qual aba mudou ("atualizei a aba Entrega").
- Sem travessão e sem dois-pontos no texto que ela lê: escrever como uma mensagem de voz.

## Os passos

Vídeo: $ARGUMENTS (se vazio, usar o que está em preview; se houver mais de um, perguntar).

1. Só entregar com **aprovação explícita** do preview nesta conversa.
2. Rodar `~/.video-skill/bin/python -I motor/entregar.py projetos/<slug>`. Ele:
   - renderiza (MP4 1080×1920);
   - confere antes o espaço livre: se faltar, para **antes** de começar e diz `POUCO ESPAÇO: ...` (sai com código 2). Aí repassar em linguagem simples quanto ela precisa liberar (Lixeira, Downloads, vídeos antigos) e parar até ela avisar — nunca apagar nada dela por conta própria;
   - copia pra `editados/<nome-do-bruto>-<padrão>.mp4` (se já existir — no Mac ou no Drive —: `-v2`, `-v3`… nunca sobrescreve);
   - **modo Drive:** envia pro `editados/` do Drive dela e **confere (tamanho + MD5)**; se não conferir, para e nada é apagado (o vídeo fica no Mac; rodar de novo com `--ja-renderizado` quando a internet voltar). As imagens novas que ainda não tinham subido sobem junto;
   - guarda as decisões e a versão do motor/padrão usada (pra reabrir igual);
   - apaga só os temporários (automático, sem perguntar) — o storyboard (`storyboard/q` + vídeo leve) fica, pra página do vídeo continuar mostrando tudo depois da entrega;
   - faz o backup do projeto em `_backup/` (5 mais recentes; modo local: no Mac; modo Drive: no `_backup/` do Drive, conferido).
3. Conferir 3–4 quadros do MP4 antes de anunciar (se algo estiver diferente do preview, avisar). Conferir também a página do vídeo: Storyboard (quadros aparecem), Mídias (miniaturas aparecem) e Entrega (vídeo toca) — nada que a página mostra pode sumir na entrega.
4. **Capa e legenda do post** (`motor/post.py`, decisão da Amanda 2026-11-10):
   - **Capa.** `motor/post.py projetos/<slug> candidatos` separa 12 quadros do vídeo que ela gravou (limpos, com a cor escolhida, rosto visível e nítidos) numa folha numerada (`entrega/candidatos.jpg`). Olhar a folha e escolher o melhor pra primeira versão: olhos abertos, expressão forte, nunca no meio de uma palavra com a boca torta. Título de 2 a 5 palavras tirado do gancho. `motor/post.py projetos/<slug> capa <nº> "Título"` faz a capa no estilo do padrão (`padrao.json` → `capa`: fonte "Classic" do Instagram, caixa arredondada por linha, no meio da tela), sem cobrir o rosto e dentro do recorte 4:5 do perfil. **Na aba Entrega, ela mesma troca a foto (os 12 candidatos) e a cor da caixa (branca ou preta)**: a capa é refeita na hora e a aprovação volta a zero (decisão da Amanda, 2026-11-10). Conferir a capa com os olhos antes de mostrar (título inteiro, rosto livre, dentro da linha tracejada); se o programa avisar que não há espaço, escolher outro quadro ou um título mais curto.
   - **Legenda.** Só com o prompt da marca (`marcas/<marca>/legenda.md`): seguir esse prompt a partir do roteiro ou da transcrição (`transcricao/aroll.txt`), escrever num arquivo temporário e gravar com `motor/post.py projetos/<slug> legenda <arquivo.txt>`. **Sem o prompt, não há legenda** (nunca inventar uma): a aba avisa que ela entra quando o prompt estiver pronto.
   - `motor/painel.py projetos/<slug> entrega "Seu vídeo, a capa e a legenda estão prontos"` → a aba **Entrega** mostra o vídeo, a capa (com a linha do recorte do perfil), a legenda com o botão Copiar, a caixa de comentário (🎤) e o botão **Aprovar capa e legenda**. As cópias ficam em `editados/` ao lado do vídeo (`<nome>-capa.jpg`, `<nome>-legenda.txt`).
5. Repassar o aviso do script em linguagem simples (modo Drive: "está no editados do seu Google Drive, conferido", e sem o lembrete de backup local), por exemplo:
   > **Entregue:** aula-03-topo-livre.mp4 está em `editados/`.
   > Liberei 240 MB de temporários. O vídeo e tudo pra reeditar estão guardados.
   >
   > **Importante:** o backup é local (em `_backup/`). Se quiser segurança extra, copie a pasta pra um HD externo ou nuvem.

   No tom da etapa, por exemplo: "Etapa 12 de 12 ■■■■■■■■■■■■ Pronto! Seu vídeo está na pasta editados, junto com a capa e a legenda. Atualizei a aba Entrega, dá uma olhada na capa e na legenda e clique em Aprovar capa e legenda. Se quiser mudar algo, escreva no comentário (pode ditar no 🎤) e clique em Enviar comentários 🎬" Na mesma mensagem, o lembrete do backup em uma frase ("o backup fica só neste computador, vale copiar a pasta _backup pra um HD externo ou pra nuvem de vez em quando"). Botões **Aprovei** e **Mandei comentários**.
6. **Capa e legenda aprovadas na página** (`painel.json` → `entrega.aprovado`; o botão do chat não substitui o da página). Comentário → refazer a capa e/ou a legenda, rodar `motor/painel.py projetos/<slug> entrega "…"` de novo (o comentário atendido vai pro histórico) e esperar a nova aprovação. Aprovado → `~/.video-skill/bin/python -I motor/backup.py` de novo, pra capa e legenda irem no backup.
6.1 **Modo Drive: liberar o Mac (só depois da capa e da legenda aprovadas — a capa usa o vídeo gravado).** O `entregar.py` termina com uma linha `PERGUNTAR: ...` dizendo quanto ocupam as cópias do Mac (vídeo gravado, imagens, vídeo entregue) que já estão no Drive. Perguntar uma vez, com botões **Pode apagar** e **Deixar no Mac**: "Seu vídeo, as imagens e o vídeo gravado já estão guardados no seu Drive. Posso apagar a cópia do Mac pra liberar <X> GB?" Com o sim: `~/.video-skill/bin/python -I motor/armazem.py liberar <slug>` (confere cada arquivo no Drive antes de apagar; o que não conferir fica no Mac) e dizer quanto foi liberado. Se depois ela quiser reabrir, ajustar ou fazer o CapCut, o editor baixa de novo do Drive o que precisar.
7. **"O que achou?"** Uma pergunta só, com os botões **Amei**, **Está bom** e **Quero ajustar**. Amei ou Está bom → nada a fazer. Quero ajustar → uma pergunta curta do que não ficou bom e seguir "Vídeo já entregue (ajuste)" da skill `video-editor-editar` (a nova entrega vira `-v2`).
8. **Última linha, sempre:** "Pro próximo vídeo, abra uma conversa nova aqui no editor e me diga que tem vídeo novo." (Um vídeo = uma conversa: o Claude fica mais rápido e a conversa não precisa ser resumida no meio.)
9. Se o backup falhar, dizer que o vídeo está entregue e que o backup será tentado de novo na próxima entrega.

## Se algo der errado

Em até 3 frases curtas e com calma: o que aconteceu, o que eu fiz e o que ela faz agora. Sem mensagem técnica, sem culpar a pessoa.

**Semana (Amanda, 2026-11-10):** depois de entregar, perguntar em que dia o vídeo vai ao ar ("Em que dia esse vai pro ar?", botões com os próximos dias) e pôr no quadro da semana com `motor/semana.py dia <slug> <AAAA-MM-DD>` + `motor/semana.py chat "<o que ela pediu>" "<o que eu fiz>"`; a etapa 6 **Semana** da página do vídeo (e `http://localhost:8787/semana`) mostra todos os vídeos editados aqui, um quadro só. Pedidos dela no chat sobre a semana ("mova o reel de sexta pra quinta", "troca os dois", "tira esse da semana", "postei o de segunda") → `semana.py dia` / `trocar` / `tirar` / `postado`, sempre seguido do `semana.py chat` com o pedido e uma resposta curta ("Feito. Quinta agora é o reel …"); o cartão desliza pro dia novo na página sozinho.

