# Efeitos visuais nos quadros "Só você falando" (valem hoje)

Só o que vale agora. Encosta nas áreas "Storyboard" (`storyboard.md`) e "Legenda, texto e rosto" (`legenda.md`). O porquê e as palavras dela: `motor/REGRAS-COMPLETAS.md` ("Efeitos visuais no storyboard").

## O que ela vê (aba Storyboard)
- No topo, o "Banco de efeitos" (`bancoEfeitos()`): o link `LINK_EFEITOS` abre o banco, onde ela copia o prompt de um efeito; sem link, "em breve". Nenhum catálogo nem prévia do banco dentro da página.
- Ela cola o prompt no comentário de um quadro e troca o que quiser nele. **Todo prompt começa com "[Efeito: nome]"** (`temEfeito`): é assim que a página e o Claude reconhecem um efeito.
- Efeito só em quadro "Só você falando" (`so_falando` no `momentos.json`: trecho B1 nos estilos com layouts, "Você falando…" nos de cartões). Em outro quadro aparece o aviso `.ef-fora` embaixo do comentário, e o Claude responde no quadro com as opções, sem aplicar.
- O rodapé conta "N mudança(s), M com efeito" (`nEfeitosSB`); os efeitos vão junto com todo o resto no "Enviar comentários".
- Quadro com efeito aplicado mostra "✨ Efeito: <nome> · clique no quadro pra ver em movimento". O tocador do quadro toca a própria composição: o efeito aparece em movimento sobre o vídeo dela, sem render e sem espaço a mais no disco.
- A legenda continua no quadro com efeito; o som do efeito (quando tiver) entra ligado.

## O que o Claude faz (depois do "Mandei comentários")
1. Comentário com "[Efeito: …]" num quadro "Só você falando": ler o prompt, aplicar o que ela trocou nele (texto, cor) e gravar em `edicao.json` → `efeitos_visuais` [{id, de, ate, params}] no tempo do quadro.
2. Refazer o storyboard (`storyboard.py`): a chave de cada quadro leva o efeito (`ef`), então só os quadros com efeito mudam.
3. Em quadro com foto ou vídeo: não aplicar; responder no quadro (`painel.py <pj> resposta <nº> "…"`).

## No motor
- Catálogo em `motor/efeitos_visuais/catalogo.json` [{id, nome, js, padrao, precisa_recorte}] e um `.js` por efeito: `window.EFEITOS[id] = function (el, params, inicio, duracao, tl)`, só tweens na `tl` (determinístico, como o `movimento.js`), pra prévia e vídeo final saírem iguais. Sons e fontes de cada efeito ficam dentro de `motor/efeitos_visuais/`, nunca em `_audio/`.
- O `gerar.py` chama `efeitos_visuais.aplicar(P)` por último, em todo estilo (depois do motor do estilo Amanda, que não muda): cada efeito vira um clip na trilha 5 (acima do vídeo dela, abaixo da legenda), na `caixa` livre acima da cabeça (do topo da área segura até o rosto menos a folga, entre as margens do texto acima do coração). O lugar vai pra `cache/efeitos_visuais.json`.
- **Sem efeito no plano, o vídeo sai igual byte a byte** (nada entra no index.html); o `aplicar` tira antes os efeitos de uma montagem anterior (`_sem_efeitos`), então nunca entra um efeito duas vezes, e efeito tirado sai da página.
- Efeito com `precisa_recorte` fica de fora no estilo Amanda (o recorte é do motor dele) até ela autorizar nomeando o estilo.
- `efeitos_visuais` anda com o tempo: `cortar_video.CAMPOS_INTEIROS` (tirar, devolver, mover, insert) e o `respiros.py`.
- Conferência (`conferir_video.py` → `efeitos_visuais.problemas`): efeito que não coube acima da cabeça (`ALTURA_MIN`), que encosta no rosto ou que caiu num momento com foto ou vídeo.
- CapCut: o efeito não vai; o `capcut.py` avisa "o efeito … não vai pro CapCut".
- Efeito novo: uma linha no catálogo e o js, dizendo antes a ela o custo (tempo e peso). Mexer no efeito no Ajuste fino ainda não existe.
