# Efeitos visuais nos quadros "Só você falando" (valem hoje)

Só o que vale agora. Encosta nas áreas "Storyboard" (`storyboard.md`) e "Legenda, texto e rosto" (`legenda.md`). O porquê e as palavras dela: `motor/REGRAS-COMPLETAS.md` ("Efeitos visuais no storyboard").

## O que ela vê (aba Storyboard)
- **Fileira "Efeitos"** em cada quadro "Só você falando" (`so_falando`: trecho B1 nos estilos com layouts, "Você falando…" nos de cartões), como o "Jeito de mostrar" da aba Mídias (`efeitosBotoes()`): "Nenhum" + os efeitos do catálogo (`momentos.json` → `efeitos_disponiveis`; o que precisa do recorte fica fora no estilo Amanda); trocou, "você mudou · voltar ao de antes" e "agora" no que está no vídeo. Clicar (`escolherEfeito()`) grava `painel.json` → `storyboard.efeitos` {"<n>": {"id", "params"} | "nenhum"} e **toca o quadro na hora com o efeito** (`efPrevia()`: o mesmo js do vídeo, só na tela, no lugar `caixa_efeito`).
- **"O que vai aparecer"** (`camposEfeito()`): os campos do efeito escolhido (catálogo → `campos`: texto, cor, emoji), já preenchidos (texto = começo da fala, `ef_texto`/`texto_padrao`). Cor e emoji tocam na hora; texto no "▶ ver como fica". **O vídeo sai exatamente com os campos**: página e motor fazem a mesma conta (`efParams` / `limpar_params`: texto limpo até o máximo, vazio = começo da fala; cor e emoji só os da lista); igual ao vídeo (`efeito_params`) = nenhuma mudança.
- Escolher é escolha, não comentário: vai com o **Aprovar storyboard** (o `preview.py` aplica) ou junto com o **Enviar ajustes**; o rodapé conta "M com efeito" (`nEfeitosSB`).
- Sem efeito: quadro com o título do vídeo na tela (`no_titulo`, `ef_titulo`), quadro em que o zoom deixa menos que `ALTURA_MIN` fora do rosto (`ef_sem_espaco`: a fileira sugere Sem zoom; a conferência acusa o que sobrar) e quadro com foto ou vídeo (comentário com prompt ali mostra o aviso `.ef-fora`; o Claude responde no quadro, sem aplicar).
- Comentário com prompt (`temEfeito`: começa com "[Efeito: nome]") continua valendo pro que os campos não fazem. O cartão do topo (`bancoEfeitos()`) só aparece com efeitos no catálogo, e o link do banco só com `LINK_EFEITOS`.
- Quadro com efeito no vídeo: "✨ Efeito: <nome> · clique no quadro pra ver em movimento"; a legenda continua; o som do efeito (quando tiver) entra ligado.
- Efeitos de exemplo: **Texto que surge** (`texto-surge`), **Emojis subindo** (`emojis-sobem`), **Brilhos** (`brilhos`).

## O que o Claude faz
1. A escolha da fileira entra sozinha: o `storyboard.py` grava `edicao.json` → `efeitos_visuais` no tempo do quadro (`efeitos_visuais.item`; "nenhum" tira; quadro que ganhou foto ou vídeo fica sem, `com_midia`) e o `painel.py` leva pro histórico. Só os quadros com efeito são refeitos (chave `ef`; a impressão da página sem os efeitos, `_sem_efeitos`).
2. Prompt "[Efeito: …]" no comentário de um quadro "Só você falando": aplicar o que os campos não fazem, por cima, em `efeitos_visuais` [{id, de, ate, params}].

## No motor
- Catálogo em `motor/efeitos_visuais/catalogo.json` [{id, nome, js, padrao, precisa_recorte}] e um `.js` por efeito: `window.EFEITOS[id] = function (el, params, inicio, duracao, tl)`, só tweens na `tl` (determinístico, como o `movimento.js`), pra prévia e vídeo final saírem iguais; o tamanho vem do lugar em % (`el.style`, tela de 1080×1920), nunca de `clientHeight` (no vídeo o clip está escondido e mede 0). Sons e fontes de cada efeito ficam dentro de `motor/efeitos_visuais/`, nunca em `_audio/`.
- O `gerar.py` chama `efeitos_visuais.aplicar(P)` por último, em todo estilo (depois do motor do estilo Amanda, que não muda): cada efeito vira um clip na trilha 5 (acima do vídeo dela, abaixo da legenda), na `caixa` livre acima da cabeça (do topo da área segura até o rosto menos a folga, entre as margens do texto acima do coração); se a legenda daquele quadro ficou acima da cabeça (Lugar da legenda, quando coube: lida da composição, `_legendas`), embaixo do queixo (até `ALTURA_ABAIXO`, margem da direita pelo `regras.direita_texto`). O rosto é o da tela, com o zoom do corte (`cache/layouts.json` → `rosto_tela`), senão o mapa do rosto. O lugar vai pra `cache/efeitos_visuais.json`.
- **Sem efeito no plano, o vídeo sai igual byte a byte** (nada entra no index.html); o `aplicar` tira antes os efeitos de uma montagem anterior (`_sem_efeitos`), então nunca entra um efeito duas vezes, e efeito tirado sai da página.
- Efeito com `precisa_recorte` fica de fora no estilo Amanda (o recorte é do motor dele) até ela autorizar nomeando o estilo.
- `efeitos_visuais` anda com o tempo: `cortar_video.CAMPOS_INTEIROS` (tirar, devolver, mover, insert) e o `respiros.py`.
- Conferência (`conferir_video.py` → `efeitos_visuais.problemas`): efeito que não coube acima da cabeça (`ALTURA_MIN`), que encosta no rosto ou que caiu num momento com foto ou vídeo.
- CapCut: o efeito não vai; o `capcut.py` avisa "o efeito … não vai pro CapCut".
- Efeito novo: uma linha no catálogo e o js, dizendo antes a ela o custo (tempo e peso). Mexer no efeito no Ajuste fino ainda não existe.
