# Regras do Preview / Ajuste fino: casos à parte (valem hoje)

Parte da área "Preview / Ajuste fino" (o principal: `ajuste.md`). Aqui ficam as regras que não couberam lá. O porquê e as palavras dela: `motor/REGRAS-COMPLETAS.md` (as linhas "Preview / Ajuste fino" do fim).

## Um botão só: Salvar e refazer
- (2026-12-01) leva tudo o que mudou na página, as mudanças da linha do tempo e os comentários pro Claude (só um, só o outro ou os dois); no topo e no rodapé ("Falta salvar N mudanças e K comentários", `ajFaltaTexto`); não existe mais "Enviar comentários" na Preview (na Entrega continua o do vídeo). O pedido `refazer` leva `comentarios`; o Claude transforma cada comentário em mudança (ex.: `ajuste.py devolver`) e só então roda o `executar`, uma montagem só; comentário que não muda o vídeo: o `executar` sem mudança fecha o pedido ("NADA A REFAZER") e ele responde no chat. Os comentários ficam ✓ atendidos quando o pedido fecha.

## Duplicar um pedaço do vídeo (2026-12-01)
- Na faixa Vídeo, no painel do bloco (ou do pedaço marcado), **Duplicar** ao lado de "Tirar este trecho" (`ajDuplicar`): a janela do sistema diz o que acontece e o clique **já vira o Salvar e refazer** ("Duplicar e refazer"; vai junto o que ainda não estava no vídeo, mudanças e comentários). Mínimo 0,4 s; pedaço com mídia que pausa o vídeo (só a mídia) é recusado com o porquê; dois cliques nunca duplicam duas vezes.
- O motor (`cortar_video.duplicar`, depois do tirar e do mover, na ordem dela) põe o pedaço de novo **logo depois dele** e a cópia fica **independente**: a fala, as palavras (copiadas, sem transcrever de novo), as legendas e o que aponta pra elas, imagens, zooms, sons, palavras-chave, efeitos e o mapa do rosto vão junto; o que se divide vai em pedaços e o resto é copiado quando a maior parte dele está no pedaço; os lugares da aba Mídias copiados ganham **nome novo** (`M1` → `M1c`). Título do começo, final preto e música não se repetem. A ordem com o pedaço repetido vai em `projeto.json` → `"ordem"` (`ordenar_keep` aceita repetição) e o corte lê o pedaço uma vez só (`split`). Tudo ou nada: falhou no meio, volta como estava. Vai pra cópia a palavra que se ouve no pedaço (o meio dela no som), e a legenda que só tem a borda no pedaço leva só essas palavras. **Zooms dinâmicos:** o plano de agora (com os cortes sem zoom) é congelado (`fixo`, `zooms_dinamicos.plano_de_agora`): a cópia sai com o zoom do original e o resto do vídeo não muda; o automático só preenche onde não há nada. Depois, a cópia se move, se tira e se muda como qualquer pedaço: num vídeo com pedaço repetido, **tirar tira só aquela vez** (`_tirar_com_repeticao`: sai da ordem; só o que não toca em outro lugar vira corte na gravação).

## Imagem marcada, mas escondida
- Num momento que ela passou pra "Só você falando", a imagem escolhida fica guardada e escondida. **Clicar nessa imagem (a sua ou uma opção) mostra ela de novo**, e o momento volta pro jeito dele. Só fora desse caso clicar de novo na imagem marcada desmarca.

## Aprovar o vídeo com mudança não salva
- Com "Falta salvar N" (`ajuste.rascunho`), o **Aprovar o vídeo** fica travado e o clique avisa "Falta salvar N mudanças · clique em Salvar e refazer" (`ajFaltaSalvar` no `video.html`): nunca aprovar com mudança fora do vídeo (2026-11-30: as mudanças do cliente não entraram no vídeo final).

## Devolver fim e começo de palavra no mesmo Salvar
- Devolver o fim de uma palavra deixa o vídeo mais longo dali em diante: o começo devolvido no mesmo Salvar anda junto (`ajuste.executar`, `fins`), pela mesma conta do corte: s/velocidade, inclusive quando o fim e o começo estão na mesma emenda. O `ajuste.py <pj> devolver` aceita os pontos `lado:tempo:segundos` separados por espaço ou linha, e ponto mal escrito dá o "uso", nunca um erro do Python (2026-11-30).

## Foto arrastada aparece uma vez só
- Só o lugar ou o tamanho mudado (`caixa`, sem trocar a imagem) já abre a prévia do momento (`ajPrevia`, `rCx`): o vídeo dela cobre a foto antiga (com o fundo do jeito, quando tem) e a foto aparece só no lugar novo; a cópia da caixa tracejada não se repete em cima (`pim0`). Vale também **enquanto ela arrasta**, antes de soltar (`__ajArrastaFoto`); um clique sem arrastar não deixa prévia. Nunca a foto no lugar antigo e no novo ao mesmo tempo (2026-11-30, cliente: "a parte da foto dos colaboradores ta duplicada").

## Salvar e refazer que parou na montagem
- Quando o `motor/ajuste.py projetos/<slug> executar` termina em **ERRO na montagem** e as mudanças dela já estão no vídeo: rodar `motor/ajuste.py projetos/<slug> remontar`. Ele monta de novo sem aplicar nada, com a trava e o aviso na página, e recusa se outro trabalho estiver rodando naquele vídeo. **Nunca montar à mão.**

## O botão de baixo da Preview (2026-12-01)
- Com qualquer mudança ou comentário por salvar, por menor que seja, o botão de baixo já é **Salvar e refazer** no lugar de **Aprovar o vídeo**, na hora da mudança (`rodapePV`, chamado pelo `ajGravar`: toda mudança, desfazer, refazer e descartar).

## O menor pedaço da faixa Vídeo (2026-12-01)
- Aparar pela ponta, marcar um pedaço arrastando e o **Cortar** na agulha aceitam pedaços de até `AJ_VID_MIN` (0,04 s, ~1 quadro) no `video.html`: um limite só pros três (antes a ponta deixava no mínimo 0,1 s e o Cortar pedia 0,05 s de cada lado). O ímã da agulha e da marcação nunca puxa de mais longe que esse mínimo (`ajImaCorte(…, AJ_VID_MIN)`, `ajIma`; a ponta das mídias continua com os 8 px), e o Cortar com a agulha colada na emenda avisa em vez de não fazer nada. O + da linha do tempo vai até `AJ_PX_MAX` (360 px por segundo; antes parava em 60).
