# Preview / Ajuste fino

O vídeo montado, tocando na página, onde ela mexe em tudo antes do vídeo final.

## Como sai
- Só com o **Aprovar storyboard** clicado na página (Direto ao resultado: sozinho). Monta só o que mudou e confere; **sem render**: a aba toca a montagem viva, a mesma que a entrega transforma em vídeo. Sai "conferindo"; libero logo antes da mensagem.
- **O que ela vê é o vídeo que sai**, em toda tela. Mudança na montagem viva é conferida lado a lado com um quadro do vídeo de verdade.
- Botões no chat: **Aprovei o vídeo** / **Mandei mudanças**. O vídeo final só sai com a aprovação dela.

## Um botão só: Salvar e refazer
- Ela clica num bloco, muda no painel, e a mudança aparece na hora. **Salvar e refazer** leva tudo de uma vez: as mudanças e os comentários pro Claude. Com qualquer coisa por salvar, o botão de baixo já é **Salvar e refazer** no lugar de **Aprovar o vídeo**.
- **Nunca aprovar com mudança fora do vídeo:** com "Falta salvar N", o Aprovar fica travado e diz o que fazer.
- Confirmado no chat, eu transformo cada comentário em mudança e refaço numa montagem só; comentário que não muda o vídeo eu respondo no chat. Já salvo nunca volta à lista.
- **Descartar mudanças** para na hora e põe de volta como estava, sem versão nova. **Versão N ▾** volta pra uma versão guardada (a de agora fica guardada).
- Salvar e refazer que parou na montagem com as mudanças já aplicadas: `motor/ajuste.py projetos/<slug> remontar`. Nunca montar à mão.
- Fora dos pedidos, eu entro em três coisas: os comentários dela, o que o editor não conseguiu fazer sozinho (vídeo ou foto que não baixou, link que é página e não foto, palavra que a transcrição não ouviu, jeito que precisa de imagem…) e erro.

## O que ela vê
- Nunca "rascunho": "Falta salvar 1 mudança", "Tudo salvo no vídeo", "como vai ficar".
- O celular à esquerda, parado ao rolar; a linha do tempo à direita (Título · Imagens · Legenda · Zoom · Sons · Música · Vídeo · Sua fala) e o painel do bloco embaixo. **Desfazer/Refazer** na barra de cima (⌘Z / ⌘⇧Z); espaço toca e pausa. "Assistir maior" ao lado do tempo total.
- Botão responde no primeiro clique. Avisos da última versão em português claro, no tempo do aviso.

## O que dá pra mexer (em todo estilo)
- **Imagem:** trocar por outra opção (também de outro momento), mandar a dela, mudar o jeito, mostrar inteira, tirar, arrastar e redimensionar (menos tela inteira e celular), movimento da foto. Clicar no espaço vazio abre um momento novo ali. **Cada imagem é independente:** esticar uma nunca mexe na vizinha. Foto arrastada aparece uma vez só, no lugar novo, também enquanto ela arrasta. Imagem escondida num "Só você falando": clicar nela mostra de novo. **Também na aba Mídias** (2026-12-08, "Pode seguir"): mudar o jeito, a mídia ou o som de um pedaço grava só no momento daquele pedaço; se o momento era uma união da aba Mídias, ela se desfaz só na aba (o vídeo fica, cada momento com o pedaço dele); se cobria vários pedaços, ele se divide ali. A foto ou o vídeo dela pelo "+" vira a escolhida do momento do pedaço, e a imagem esticada ou encolhida leva junto o tamanho do momento dela e do vizinho falando (2026-12-08).
- **Ver meus arquivos** (2026-12-12): ao lado do "+ Mandar foto ou vídeo seu", em todo momento e no espaço sem imagem, abre a pasta da marca dela e o escolhido entra como a foto ou o vídeo dela daquele momento (a regra da pasta está na folha da aba Mídias).
- **A sua parte da tela** (Tela dividida e Topo mesclado, 2026-12-10): − e + no painel da imagem sobem a parte dela só naquele momento (o pé da mídia some no degradê). Como o movimento da foto, aparece no vídeo no Salvar e refazer, e o painel diz isso.
- **Momento com animação ou várias fotos:** "Trocar na aba Mídias →"; o bloco da animação se move e cresce inteiro.
- **Legenda:** texto, palavra grande, negativo, apagar, juntar com a vizinha, pontas do tempo ("Voltar a legenda pro tempo da fala" desfaz). **Título** e até quando ele fica.
- **Sem legenda** (2026-12-11): no painel de qualquer legenda, "Tirar a legenda do vídeo inteiro"; a faixa Legenda fica apagada com "Legenda desligada", e um clique nela liga de novo. O texto some do vídeo daqui na hora; a imagem embaixo do rosto cresce no Salvar e refazer, que grava no vídeo e na pergunta Legenda das Escolhas (as duas abas mostram o mesmo).
- **Tamanho e grossura do título** (2026-12-09, "Opção na página" e "Grossura só do título"): no painel do título, os mesmos − e + das Escolhas, só neste vídeo. Aparecem no vídeo na hora; o Salvar e refazer grava no vídeo e nas Escolhas, e as duas abas mostram o mesmo.
- **Zoom:** um bloco por pedaço do vídeo, com o zoom daquele corte ("automático", o do editor, igual em todo estilo; ou "você mudou · voltar ao automático").
- **Sons, música e som do vídeo.** O som do vídeo de uma mídia tem uma **régua de volume** no painel da imagem: 100% = como sai de fábrica, 0% = mudo, até 200% (2026-12-08, "pode ser só uma régua de volume normal e simples para aumentar ou reduzir o som do vídeo").
- **Faixa Vídeo:** aparar, marcar um pedaço, **Cortar** na agulha (num momento dela falando, cada pedaço entre os cortes ganha o seu **Jeito de mostrar**, pelo painel do pedaço ou clicando em cima dele na faixa Imagens: vira um momento dele no Salvar e refazer, 2026-12-09, "eu quero separar esse corte porque eu quero mudar o jeito de mostrar de um deles"), **Tirar este trecho** (com "Ouvir a emenda" e "Devolver este trecho"), **mover** um pedaço (solta numa emenda, nunca no meio) e **Duplicar** (entra de novo logo depois, independente, e já vai pro Salvar e refazer). O menor pedaço é ~1 quadro. **O momento "só a mídia" corta como o vídeo dela** (2026-12-09, "eu quero só poder 'cortar' ali embaixo o vídeo, normal"): o mesmo bloco escolhido, as pontas nas duas faixas, o Cortar e o Tirar este trecho no começo ou no fim, na hora; o começo cortado faz a mídia começar mais pra frente. Fica com pelo menos 1 s, nunca perde um pedaço do meio e nunca muda de lugar.
- O que um estilo ainda não faz sozinho vira pedido pro Claude, nunca some.

## Tudo aparece na hora
- Toda mudança aparece no vídeo antes do Salvar (imagem, jeito, tamanho, duração, tirar, mover, zoom, textos), nunca uma marca "entra aqui" pra ela imaginar. **Só o som** espera o Salvar e refazer (escolha dela: risco de sair de sincronia); pra ouvir antes, **"Ouvir agora"** refaz só a mistura do som numa cópia (~10 s) e o vídeo daqui toca com ela, sem mexer no vídeo de verdade (2026-12-08, "Ouvir agora (opção 1)"). Dizer a ela o que não fica exato na hora (o efeito que ainda não tem a camada pronta só aparece no Salvar e refazer; o texto na hora nunca recorta nem desenha efeito, 2026-12-09).
- Recurso novo: conferir numa cópia, parado e tocando, que o Salvar dá o mesmo resultado, num vídeo de cada tipo.

## Vídeo já entregue
- A primeira mudança abre "Esse vídeo já foi entregue", com os minutos a mais; "Quero mexer" vale até fechar a aba. Depois do Salvar e refazer, o vídeo final sai de novo (-v2) e a capa, se for o caso.
- O Salvar e refazer e o projeto do CapCut nunca rodam juntos no mesmo vídeo.
