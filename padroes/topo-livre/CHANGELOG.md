# Histórico do padrão topo-livre

## 2026-11-19 — subtítulo com tamanho fixo
- O subtítulo tinha o tamanho do texto (enchia 78% da largura), e um subtítulo curto saía enorme (Amanda: "deveria ter um tamanho padrão, conforme o exemplo da Shelby"). Agora o tamanho é sempre o da frase da Shelby ocupando 78% (`titulo.subtitulo_referencia`), e só diminui se não couber na largura do título. Vale no vídeo, no CapCut e na prévia do celular.

## 2026-11-19 — fotos do título entram mais na 1ª linha
- A colagem vai de 12% a **28,7%** (era 28%): medido no quadro de 1 s do vídeo da Shelby, a base das fotos fica ~1% abaixo do topo das letras (~28% da altura delas). Antes a sobreposição era de 0,4% e quase não aparecia (Amanda: "a primeira linha não sobrepõe levemente as imagens"; "Sim, como a Shelby"). Vale no vídeo, no CapCut e na prévia do celular (todos leem `titulo.colagem`).

## 2026-11-19 — divisão da legenda
- Estilo da legenda nas Escolhas (Amanda, 2026-11-19: "inclua a opção de divisão de blocos de 3 linhas, bloco com 2 linhas, simples, que já existe mas atualmente só para o Elegante"): **Simples** (a de sempre deste estilo, de fábrica: sem escolha nada muda), **Blocos com 2 linhas** e **Blocos com 3 linhas** — o jeito do Elegante (palavra por palavra, palavra de destaque 1,94× maior), na fonte e no tamanho deste estilo (`legenda.variacoes`; `altura_x` medida na fonte). Conferido em quadros renderizados de uma cópia do C0290 (`padroes/topo-livre/analise/divisao_legenda_conferencia.png`).

## 2026-11-19 — v0.3: revisão com o vídeo da Shelby Sapp
- A referência de outubro (`ref-topo-livre1`) é o mesmo vídeo que a Amanda mandou como exemplo (`referencias/shelby-sapp-1.mp4`); analisado de novo, segundo a segundo. O ritmo, a caixa do topo e a legenda batem; o título foi revisto.
- Título medido pixel a pixel no vídeo dela: letras de 3,75% (eram 4,7%), topo a 27,6%, grossura 600 na largura normal (a 700 com largura 115%, escolhida a olho no mesmo dia, ficou "muito espessa"), 2 linhas mais juntas (entrelinha 1,2), uma linha só enquanto a letra não ficar menor que 64% do tamanho do estilo (`titulo.uma_linha_min`), senão 2 linhas equilibradas; MAIÚSCULAS também sem escolha nos Detalhes da fonte; sem as fotos da colagem, o título continua no jeito do estilo.
- Subtítulo: campo opcional no Título do começo da aba Escolhas.
- Prévia do celular: a colagem ("sua foto aqui"), o título e o subtítulo como no vídeo.

## 2026-11-14 — área segura universal (regra do editor)
- As margens de legenda e título deixaram de ser do padrão: valem as do editor (`config.AREA_SEGURA`), medidas nos prints do Instagram da Amanda (topo 12%, esquerda 8,4%, direita 83,7% do coração pra baixo e 91,6% acima, coração a 50,7%, texto até 88,2% da altura). O `tela` do padrão ficou só com a folga do rosto.

## 2026-11-10 — filtros

- `padrao.json` → `filtros`: Original, Corrigir lavado (só em vídeo lavado), Quente, Frio, Vívido, Suave, Cinema, Vintage, Preto e branco. A etapa de cor virou a escolha de filtro na aba Escolhas (decisão da Amanda), com a miniatura do vídeo dela em cada um (`motor/filtros.py`).

## 2026-11-10 — capa do post

- `padrao.json` → `capa`: título no meio da tela, fonte "Classic" do Instagram (Instagram Sans, das fontes instaladas), menor, caixa arredondada por linha branca ou preta (ela escolhe a cor e a foto na aba Entrega), zona 4:5 do perfil e folga do rosto. Usado pelo `motor/post.py` na entrega.

## 2026-10-21 — biblioteca de áudio e transições

- Nova seção/linha: música, efeitos sonoros e transições vêm da biblioteca do Drive (`_audio/musicas/`, `_audio/efeitos/`, `_transicoes/`) e só entram com aprovação no plano. Regras de volume e uso a definir no primeiro vídeo com áudio. Motivo: pedido da Amanda.

## 2026-10-12 — v0.1

- Padrão criado pelo caminho B a partir de `referencias/ref-topo-livre1.mp4`. Para clientes: TikTok Sans, sem identidade da Amanda.
- Decisões da Amanda: o **topo é o lugar das inserções** (caixa 16:9 fixa, nunca vazia); **cantos retos**; **cartões de frase automáticos** com fonte serifada e layout com design; legenda em TikTok Sans no tamanho da referência; enquadramento **opção B** (a criadora grava com espaço acima da cabeça; o motor só avisa, não desloca); logo pequeno só sob pedido.
- Recursos (confirmado pela Amanda): palavras-chave/efeito negativo sob pedido; fundo mesclado e texto atrás desligados (conflitam com a caixa do topo).

## 2026-10-12 — v0.2

- **Gancho (§5) detalhado** com as medidas da referência: colagem de 3 imagens (27% da largura cada, 12–28% da altura), título em maiúsculas a 91% da largura encostando na colagem, subtítulo fino com uma palavra em MAIÚSCULAS, ~2 s. Motivo: pergunta da Amanda.
- **Cartões:** fonte **Instrument Serif**, maior. **Paleta (§6):** a da marca do cliente; sem paleta, tons neutros suaves. Motivo: a primeira prévia foi reprovada ("cores muito fortes e bregas").

## 2026-10-12 — v0.3

- **Legenda (§4):** largura máxima ~55% da tela, no máximo 2 linhas de ~31 caracteres, linhas equilibradas. Motivo: correção da Amanda (a prévia tinha texto demais na mesma linha). Medido na referência (leituras limpas: 49–55% da largura, linha mais longa com 31 caracteres).
- Quebras de legenda: nunca terminar legenda nem linha em palavra de ligação; sobras curtas juntam na anterior. O motor ganhou `legendas.py` (divisão automática pelo limite do padrão) e o gerador avisa quando uma legenda passa do limite.

## 2026-10-12 — v0.4

- **Gancho (§5) refeito pela referência:** título peso ~600 sem sombra, letras com 4,7% da altura sobrepondo a base da colagem, até ~18 caracteres; subtítulo fino colado embaixo (78% da largura); colagem de 3 × 29%. Motivo: correção da Amanda (sombra feia; subtítulo distante e pequeno; título fora do padrão).
- **Cartões (§3) passam a ser pontuais:** só pra frase muito importante ou esquema visual. O resto da caixa do topo são imagens de Google/Pinterest ou do usuário. Motivo: decisão da Amanda.

## 2026-10-12 — v0.5

- **Título do gancho:** tamanho fixo; até 18 caracteres por linha — passou disso, quebra em nova linha abaixo (não diminui, não reescreve). **Subtítulo:** até 45 caracteres. Motivo: definição da Amanda, só pro topo-livre.
- Correção: removido o limite "1–2 cartões por vídeo", que o Claude tinha inventado. Vale só o critério da Amanda (frase muito importante ou esquema visual; o resto é imagem).
