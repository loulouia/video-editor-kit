# Momento "só a mídia": o vídeo dela pausa e só a mídia aparece (valem hoje)

Só o que vale agora. Encosta nas áreas "Tempo do vídeo" (`tempo.md`) e "Aba Mídias" (`midias.md`). O porquê e as palavras dela: `motor/REGRAS-COMPLETAS.md` ("Momento só a mídia (insert)").

## O que ela vê
- **Aba Mídias:** entre dois momentos, o botão "+ Inserir só uma mídia aqui": cinza e pontilhado, sempre visível, ~23 px de altura (cabe no espaço de 36 px entre os cartões; letra de 11,5 px dentro dele); no hover fica preto com fundo branco e contorno contínuo; nunca com as cores do "Unir". Ele só aparece onde não corta nada no meio, antes dos momentos de `midias.json` → `pontos_insert` (pelo id do momento, que não muda quando o tempo anda; feitos pelo `midias_quadros.py`, também no `--jeitos` que o servidor roda ao abrir a aba quando faltam): entre dois blocos de legenda, depois do título do começo, antes do final preto, fora de texto atrás, topo mesclado e caixa do topo, fora de grupo e de união, um por ponto; ao lado do "Unir", que fica como sempre. Nunca no Narrado.
- O cartão "só a mídia" (`so_midia: true`, `id` S1, S2…): duração de 1 a 10 s (`dur`, de fábrica 3), uma mídia só, sem animação, jeito fixo "B-roll na tela inteira" (L01), "🔊 Com o som do vídeo" (toca no lugar da voz). A prévia é preta com a mídia em tela inteira, já na hora. "tirar este momento" apaga; Desfazer e Refazer voltam criar e tirar. Sem mídia escolhida conta como "falta"; a observação pede a busca ao Claude, como em qualquer momento. Não entra em "Unir".
- **Storyboard:** um cartão "Só a mídia (o seu vídeo pausa)", sem a fala de nenhuma legenda (`_tit`, `fala`: o quadro cujo meio cai no insert).
- **Ajuste fino:** um bloco "só a mídia" na faixa Vídeo (não se arrasta, não se apara, não se move, não se corta). O painel muda a duração ou tira (`inserto` {id, dur}, `dur` 0 = sai), só no Salvar e refazer. A lixeira tira a mídia inteira. Na faixa Imagens dá pra trocar a mídia; o jeito de mostrar não muda. Tirar um trecho marcado por cima dele tira só a fala em volta.

## Como entra no vídeo (o Claude, depois do "Enviei minhas escolhas")
1. Baixar as escolhidas e o trecho de vídeo (`midias_trecho.py` baixa a duração do momento + 1 s).
2. `motor/cortar_video.py <pj> inserir` (com a trava "inserir"; recusa enquanto o storyboard tiver zoom, som, troca ou união dela por aplicar, que vão pelo número do quadro): só a diferença entre o que ela quer e o que já está no vídeo (`insertos_pendentes`), nunca duas vezes. Sem a mídia baixada não entra (diz o que falta). O `storyboard.py` recusa enquanto faltar.
3. `aplicar_midias.py` e o resto, como sempre. No Salvar e refazer, o `inserto` passa pelo mesmo `inserir`.

## No motor
- `projeto.json` → `insertos` = [{id, t (segundo da gravação entre duas palavras), dur}]; sem insert, a chave não existe.
- `cortes.py`: cada insert é um pedaço de uma "gravação" preta e muda (1080×1920, 48 kHz) depois das de verdade, posto logo depois de t. Tudo que soma os pedaços conta ele sem mudar nada (tempo, cortes, zoom, storyboard, o motor do estilo Amanda). `timeline.json` → `insertos` [{id, de, ate, bruto}] só quando há algum.
- Pôr e tirar usam a conta do tirar e do devolver (`_refazer`): **o que começa no ponto anda; o que terminava nele fica (`_fim_no_ponto`); o que atravessa vira dois pedaços**, um de cada lado (plano, zoom, tudo dos `CAMPOS_INTEIROS`); entra o trecho L01 (estilos com layouts) ou o cartão L01 (estilos de cartões). Palavras, legendas, mídias, uniões, rosto, recortes e os comentários do preview andam junto (os comentários também no tirar e no devolver).
- **Nunca é cortado nem movido:** o `respiros.py` (e a conferência) pula o insert e não conta o silêncio dele no nível da voz; `tirar` tira só o que fica fora dele (`_sem_insertos`); `mover` recusa com frase clara e a ordem guarda só pedaços da gravação. Voltar uma versão ou descartar refaz o corte quando os insertos mudaram.
- **Sem insert, tudo sai igual byte a byte** (o mesmo `timeline.json` e o mesmo vídeo cortado). Pôr e tirar volta tudo idêntico.
