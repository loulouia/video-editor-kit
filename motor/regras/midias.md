# Regras da aba Mídias (valem hoje)

Só o que vale agora, sem história. Por que cada regra existe, com as palavras e a data da Amanda: `motor/REGRAS-COMPLETAS.md` (títulos citados entre parênteses). Os jeitos de mostrar têm regras próprias, na área "Jeitos de mostrar".

## Quando e onde
- A aba Mídias abre depois das Escolhas aprovadas, com "Fotos e vídeos no seu vídeo?" = sim. É uma aba da página do vídeo: nunca abrir `/midias/<slug>` numa aba nova.
- Dados em `projetos/<slug>/midias.json`; `motor/midias_miniaturas.py projetos/<slug>` faz as miniaturas (8 de cada vez, no máximo 3 de rede social; gravando uma de cada vez), roda a conferência (`midias_conferir.py`) e as prévias (`midias_quadros.py`) sozinho. A página se atualiza em ~2 s.
- Tela verde com mídia que não é em pé: `"pode_inteira": true` no lugar. O jeito de cada lugar acompanha o plano: mudou o layout no `edicao.json`, muda no `midias.json` e roda o `midias_quadros.py` de novo.
- Toda mudança em mídia, opção, print ou miniatura: gravar no `midias.json`, rodar o `midias_miniaturas.py` (`--refazer` se o print mudou com o mesmo link) e conferir na página antes de dizer a ela. Nunca mostrar mídia nova só no chat.
- Antes de buscar: `motor/painel.py projetos/<slug> trabalhando midias "buscando as fotos e os vídeos" "<tempo>"`.

## Buscar (critério editorial; objetivo: retenção)
- Ler o que a frase afirma (pessoa, ligação, número, acontecimento, ferramenta). Busca = nome + assunto da frase ("kanye west rick rubin"), nunca o nome solto.
- **Por tema, não lugar por lugar:** separar os temas do vídeo (6–8 em ~3 min), buscar cada um uma vez, em inglês e depois em português; primeiro TikTok (no Chrome dela; esconder os números da extensão antes da foto da página) e reels do Instagram (`site:instagram.com/reel <tema>`, capa pelo `yt-dlp --print thumbnail`); distribuir os melhores pelos lugares do mesmo tema.
- **Cada nome citado tem o seu lugar**, com as suas opções; se o layout tem menos lugares que nomes, dividir o trecho seguindo a fala.
- **4–6 opções por lugar** (narrado: 6–10), ≥2 buscas por lugar, olhando todos os resultados da 1ª tela; o mesmo cuidado em lugares do mesmo tipo. Ângulos diferentes: a prova (obra, capa, print, número) · a relação (a pessoa com o assunto) · o momento real em movimento. Menos só se não existir mais nada bom, e dizer.
- Fontes: vídeos das redes (Instagram, TikTok, YouTube, X); fotos, prints e logos do Google Imagens/Notícias e perfis oficiais; Pinterest só pra foto de verdade (a pessoa, a capa, o lugar real); YouTube só quando é o momento real (entrevista, bastidor, oficial); matérias pelo `motor/print_site.py`. **Como buscar em cada site (comandos e truques): `motor/regras/midias-busca.md`, ler antes de buscar.**
- **Tempo:** ~10 min; no máximo ~15 min no total, aí entregar o que tem e dizer.
- **Nunca no painel:** banco de imagens (Pexels, Unsplash, Shutterstock…), Wikipedia/Wikimedia, thumbnail do YouTube (nem como capa: o cartão mostra uma cena do vídeo), capa apelativa (letra gigante, seta, cifrão), cartaz/infográfico/carrossel, meme desenhado ou montagem, ilustração, foto de banco ou de IA, tela preta, cena que não mostra o assunto, imagem com texto em inglês (nome, logo, capa e marca não contam), matéria em inglês.
- **Conferir com os olhos antes de mostrar:** folha com as miniaturas numeradas; descartar dado diferente da fala, manchete que diz outra coisa, rosto escondido quando a frase é sobre a pessoa, bloqueio, foto pequena ou borrada, fora do tema; corrigir o crédito. Resolver todo aviso do `midias_conferir.py` (ele já tira thumbnail do YouTube e desmarca a escolhida que cair nisso: avisar a ela). Se a escolhida dela sair, avisar que precisa escolher de novo.
- Filtros: reconhecível em 1–2 s, literal ao que é dito naquele segundo, visual forte, atual, alta resolução, formato que cabe no lugar.
- Vídeo de rede: `"tipo": "video"`, `"vertical": true`, o @ na `fonte`, capa local (`"thumb"` + `"thumb_de"` = link). Título de cada opção em português claro.
- Direito de imagem não impede sugerir (é decisão dela). Só pedir a ela o que não está na web (prints e gravações dela, conversas de clientes, b-roll dela). Foto de cliente nunca é trocada por imagem aleatória.
- **Nada de outro vídeo:** nenhuma opção de outro projeto; a biblioteca da marca só com pedido dela no chat (`biblioteca_midias.py buscar … --ela-pediu`, opção com `"biblioteca": true`).

## Prints e formatos
- Print focado: só o que a fala precisa (conversa só com as mensagens citadas, sem cabeçalho nem teclado). Matéria: recorte real da página no celular, do logo até manchete, subtítulo, autor e data; nunca montado; conferir logo e manchete.
- Print alto (matéria inteira) → tela inteira; print baixo (mensagem, manchete) → no alto, acima da cabeça (o motor diminui se não couber).
- Thumbnail do YouTube entra sempre inteira (`"ajuste": "conter"`); no celular entrando, o trecho vai pro layout `thumbnail_youtube` do estilo (o motor faz sozinho). Vídeo deitado de tela (app, site) em tela cheia entra inteiro; vídeo de pessoa pode ser cortado, centrado no rosto.

## A página (o que ela vê)
- Cada momento pelo tempo ("0:18 – 0:21"), nunca "M1"; o jeito pelo `nome_simples`, nunca o código. Tempo fora do bloco, à esquerda (início grande, "até 0:21", duração em pílula verde-limão = escolhido, vermelha = falta).
- À esquerda, a **prévia** do momento: o vídeo dela, a foto escolhida no jeito de mostrar, a legenda daquele momento na fonte do vídeo, cantos/sombra/moldura só quando o estilo manda; passar o mouse numa opção mostra ela na prévia. O rosto vem do próprio quadro (`midias_quadros.rosto_do_quadro`). Carregando: o círculo pequeno no canto (`pvCarga`). Tela verde ou topo mesclado: ela recortada na prévia (`midias_quadros.py --so`; Windows/Linux adiantado com `--recortes`). O encaixe exato sai no storyboard.
- Embaixo da prévia: a fala, a observação, o **Jeito de mostrar** (grava `estilo_escolhido`; jeito que pede mídia sem nenhuma escolhida mostra o balão "Agora escolha a foto ou o vídeo deste momento") e a **Animação** (`animacao`; a prévia toca a animação com as fotos dela, conta pedida só com ela escolhida (`/midias/animacao`); órbita avisa antes os minutos a mais do recorte; "Ver mais" = `LINK_ANIMACOES`).
- Até 3 por momento (`escolhas`, na ordem do clique; grade/mural/órbita: 9/12/5; tela inteira, grupo, narrado e cartões = uma). "Mostrar inteira, sem cortar" (`inteira`) só aparece com tela verde e imagem que não é em pé, e muda a prévia na hora. "🔊 Com o som do vídeo" (`som_video`) quando a escolhida é vídeo (menos no Narrado).
- **Todos os momentos aparecem:** cada parte sem momento vira "só você falando" (`so_falando`, `midias_quadros.py`). Em todo momento: "+ Mandar foto ou vídeo seu" (`insercoes/<bruto>/`, já escolhida, `"seu": true`) ou o pedido na observação. No "Só você falando", escolher uma mídia ou mandar a sua troca o jeito pra Tela dividida (`JEITO_COM_MIDIA`), desmarcar a última volta (`jeito_auto`); o Claude aplica (cartões: cria o cartão).
- **Unir momentos** vizinhos: junta no 1º com as fotos de todos (`veio_de`, `oculto_por`, `de0`/`ate0`/`fala0`); "separar" volta como era; a etiqueta de tempo vem sempre da origem. Não existe no narrado nem em grupo.
- **Desfazer/Refazer** no título fixo (⌘Z / ⌘⇧Z) volta só o que é dela (`HIST_CAMPOS`); controle novo grava pelo `salvar()` e entra no `HIST_CAMPOS`. Limite: opção tirada pela conferência no meio pode fazer o desfazer apontar a vizinha.
- Player (`/player.js`) em tela inteira, com "Escolher este". "ver o que falta (N)" conta só os momentos que pedem mídia.

## Comentários dela (a observação de cada momento)
- Pendente = `nota` diferente de `nota_atendida`. Vão com o "Enviar escolhas"; confirmado no chat, `motor/midias_pedidos.py projetos/<slug> ver`.
- O pedido do comentário é SÓ daquele momento, pelo `midias_pedidos.py` (`comecar`, `acrescentar`, `responder`: o passo a passo em `midias-busca.md` → "Comentário dela"); nunca refazer o projeto nem os outros momentos. No fim, `painel.py <pj> pronto`: ela envia de novo.
- Comentário pendente libera o "Enviar escolhas" mesmo sem mídia (`pedeBusca`); enviado, fica na aba Mídias ("Estou buscando o que você pediu…"), nunca pula pro storyboard.

## Depois que ela envia
- "Enviar escolhas" grava `enviado` e vira pedido, confirmado com **Enviei minhas escolhas** no chat. Mudar uma escolha apaga o `enviado`. Sem `enviado`, não seguir.
- Baixar só as escolhidas (o lote todo com o OK dela), salvar em `insercoes/<bruto>/` e copiar pra `composicao/assets/img/`; opção `"seu"` já está no lugar. Vídeo que não baixa (TikTok): `midias-busca.md`.
- **Trecho dela num vídeo:** player → `inicio_dela`; `motor/midias_trecho.py <pj>` baixa o pedaço e troca no vídeo (o `storyboard.py` espera).
- `midias_miniaturas.py projetos/<slug> --guardar-opcoes` (guarda as outras opções em tamanho cheio pras trocas do storyboard).
- **Jeito de mostrar escolhido** (`estilo_escolhido`): nos estilos com layouts **o Claude aplica à mão** no `edicao.json` (layout do trecho = o escolhido, a mídia no lugar do layout novo; só você falando = trecho sem mídia; tela verde = pedido dela de recorte; grupo com outro jeito = um trecho só, com a imagem do 1º lugar); nos de cartões vai pelo `aplicar_midias.py`. Depois, sempre `motor/aplicar_midias.py projetos/<slug>` (várias mídias, animação, momentos unidos, "inteira", som do vídeo). O `storyboard.py` recusa enquanto faltar qualquer um.
- Comentário pendente é atendido antes do storyboard.

## Nunca apagar o trabalho do outro
- Scripts gravam com `midias_arquivo.salvar_juntando`, nunca a cópia lida antes; todo script da aba abre com `python -I`.
