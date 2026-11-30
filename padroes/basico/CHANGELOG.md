# Changelog — Padrão Básico

## 2026-11-30 — a legenda nunca atrasa a fala (Amanda, no teste como aluna: "a palavra criada aparece na tela depois de eu já ter falado no vídeo")
- Segurar a última palavra do bloco (até 0,4 s) não empurra mais o bloco seguinte: ele entra no máximo 0,08 s depois da fala (motor, `config.LEGENDA_ATRASO_MAX`; vale em toda legenda palavra por palavra). No vídeo de teste: de 77 palavras atrasadas para nenhuma.

## 2026-11-29 — palavras grandes sem bagunça (Amanda, no teste como aluna: "legendas completamente zoadas, uma aparecendo por cima da outra, com texto em destaque em uppercase... bizarro!")
- As palavras grandes (palavras em destaque) saem escritas como foram faladas, igual à legenda: `palavras_chave.caixa` "normal" (antes vinham em maiúsculas).
- A legenda some enquanto a palavra grande está na tela: a última palavra segurada 0,4 s e os blocos divididos ou empurrados não entram mais no tempo dela (correção do motor, vale em toda legenda palavra por palavra).

## 2026-11-29 — estilo pronto (Amanda: "os estilos Amanda e Elegante já estão prontos"; "Pode mexer no Amanda")
- `status` "em criação" → "pronto": o cartão da aba Escolhas deixa de mostrar "em criação" (pra ela e pras clientes). Nada muda nos vídeos.

## v1.4 (2026-11-14) — legenda 15% menor
- Pedido da Amanda: diminuir proporcionalmente a legenda, palavras normais e destaques. Escolhido numa simulação lado a lado com o C0286 (99 · 89 · 84 · 79 px): **84 px** (−15%). O destaque acompanha pela mesma escala (1,94× = 163 px; mínimo 1,4× quando a linha não cabe). `legenda.tamanho_px` 99 → 84, `legenda.altura` 0,045 → 0,0382.

## 2026-11-14 — área segura universal (regra do editor)
- As margens de legenda e título deixaram de ser do padrão: valem as do editor (`config.AREA_SEGURA`), medidas nos prints do Instagram da Amanda (topo 12%, esquerda 8,4%, direita 83,7% do coração pra baixo e 91,6% acima, coração a 50,7%, texto até 88,2% da altura). O `tela` do padrão ficou só com a folga do rosto.

## v1.3 no editor local (2026-11-13) — em criação

Pedido da Amanda: trazer o padrão basico do `video-editor-kit` (v1.3, validado lá) pro editor local, igual, respeitando só as regras universais do local. Os projetos não se misturam: nada no kit mudou.

- **Igual ao kit:** fonte Instrument Serif (Italic e Regular, OFL), legenda palavra por palavra em blocos de até 3 linhas × 3 palavras, quase encostadas letra por letra, destaques de 1–2 palavras (~1,94×), sobreposição leve do queixo (6%), menos linhas quando não cabe, última palavra 0,4 s, sincronia pelo tom, corte de pausas e respiros ≥ 0,2 s pelo tom, zoom 1,08× nos jump cuts, sem aceleração por padrão, card que não cabe vira tela cheia.
- **Adaptado às regras do local:** laterais do texto = área segura do editor (10,2% a 78,7%; no kit eram 11% dos dois lados, mais folgadas, e um padrão só aperta); legenda termina 2,5% acima da margem de baixo (folga do editor); mídia em tela cheia entre 12,7% e 87,3%; `respiros.py` roda depois do A-roll como em todo padrão (`ritmo.pausa_corte_s` 0,2); `capa` e `filtros` iguais aos do topo-livre; status "em criação".
- **Escolhas:** pergunta "Estilo da legenda" (os 3 estilos deste padrão) e o opcional "Glow na legenda"; também o opcional "Palavras-chave".
- **Motor (só liga por chaves deste padrão; amanda, topo-livre e amanda-dinamico conferidos byte a byte, saem idênticos):** `gerar.py` (trechos `if PP is not None`), `legendas_blocos.py` (o `legendas.py` do kit, chamado pelo `legendas.py` quando há `palavras_por_linha`), `voz_tom.py` (detector de tom, o `voz.py` do kit com outro nome), `cortar_pausas.py`, `sincronizar.py`, `config.py` (variação da legenda), `voz.py` (não acerta de novo quando `legenda.sincronia` = "tom"), `escolhas_iniciais.py` (pergunta do estilo); leitores de legendas aceitam o 4º campo (linhas/destaques). Testes novos no `testar.py`.
- **Prévia da aba Escolhas (Amanda, 2026-11-13: "não dá pra saber como é a legenda do padrão quando clica nele"):** com o basico marcado, o celular mostra um bloco de legenda do basico no estilo escolhido (blocos com 3 linhas, 2 linhas ou simples), na fonte, no tamanho e na posição do padrão, com o destaque maior, o glow se marcado e as palavras entrando saindo do desfocado, em loop; antes do corte usa a fala do vídeo gravado (`servidor.py` → `legendas_padroes`, `palavras_amostra`; `video.html` → `legBlocoPrevia`). O título do começo na prévia usa as medidas do basico (`padrao.json` → `textos.gancho`, iguais ao `titulo`) e o peso da fonte (antes saía em negrito forçado e no alto). Aproximado: o encaixe letra por letra das linhas sai no storyboard. Os outros padrões continuam com a prévia de antes.
- **Não veio do kit:** as mudanças do `rosto.py` do kit (o do local é outro, com o Apple Vision) e do `storyboard.py` do kit (o do local já sai igual ao preview).


## v1.3 (2026-11-12)

Pedido da Amanda.

- **Estilo de legenda escolhido por vídeo:** **blocos com 3 linhas** (padrão, o da v1.2), **blocos com 2 linhas** (igual, até 2 linhas) ou **simples** — 1 linha por vez, até 3 palavras, que aparece **inteira de uma vez** quando a primeira palavra é falada (decisão da Amanda), com os mesmos destaques (o destaque sozinho ocupa a tela só com ele). Pergunta no começo da edição; no direto ao resultado vale blocos com 3 linhas. `projeto.json` → `"legenda_estilo"`; valores em `legenda.variacoes`.
- **Sobreposição leve do queixo** (decisão da Amanda): bloco que não cabe abaixo do queixo pode cobrir até 6% da altura do rosto acima do queixo (metade da distância boca→queixo, medida no IMG_4802) antes de ser dividido. Nos 31 s iniciais da Mari, blocos de 3 linhas divididos caíram de 15 para 3 de 16.
- `rosto.py`: mão encostada no rosto não alarga mais a medida do rosto (antes o queixo era estimado até 18% abaixo do real; agora +0,4% a +5%, sempre a favor da segurança). Enquadramentos normais não mudam (vídeo do Adel idêntico).
- **Última palavra do bloco** fica pelo menos 0,4 s nítida (achado pelo storyboard novo: "tempo." aparecia só 0,1 s); o bloco seguinte espera.
- **Storyboard igual ao preview:** usa o recorte completo e o mapa completo do rosto (faz se faltar) e mostra cada bloco de legenda completo; o fluxo passa a ser recorte → storyboard → preview.
- **Legendas nunca desatualizadas:** o `legendas.py` grava a impressão digital do texto; se o texto mudar depois, o `gerar.py` para e pede pra montar de novo.
- Na simples, fala rápida: as palavras se redistribuem entre a linha e a vizinha pra nenhuma linha piscar (< 0,35 s); 4 palavras só quando uma palavra sumiria (< 0,2 s).
- Motor: `config.py` aplica a variação escolhida; `legendas.py` (linhas pelo tempo da fala; lista de palavras de ligação mais completa — "ao", "à", "mas", "pelo"... — só nesse tipo de legenda); `sincronizar.py` (palavras empurradas pro mesmo instante entram em sequência, 0,06 s uma da outra); `gerar.py` avisa se uma legenda for descartada por ser curta demais. `legendas.py --destaques` monta as linhas em volta dos destaques escolhidos na revisão; palavra de ligação sozinha ("em", "nos") fica na linha do destaque (o destaque diminui pra caber); a simples não junta fim de uma frase com o começo da outra. `cortes.py`: vídeo com "fim" antes do último corte não quebra mais.

## v1.2 (2026-11-12)

Pedido da Amanda, a partir de um vídeo de referência e de testes nos vídeos do Adel (C5824) e da Mariana (IMG_4802). A v1.1 (Playfair, legenda pequena) foi testada e reprovada ("fonte muito pequena, estranho") e não chegou a ser publicada.

**Legenda**
- Fonte: Playfair Display Italic → **Instrument Serif Italic** (a fonte da referência; a Playfair foi comparada lado a lado). Letras juntas (−3%).
- Tamanho: texto normal 42 → **99 px**; destaque **~1,94×** (192 px). Medidos na referência.
- Blocos de **até 3 linhas**, no máximo 3 palavras por linha, **quase encostadas e encaixadas letra por letra** (o espaço é medido coluna por coluna pelo desenho real das letras — acentos, pingos, hastes, maiúsculas, números, perninhas —, com o mínimo medido na referência; nunca se sobrepõem).
- **Palavra por palavra**: cada palavra entra no tempo da fala, saindo do desfocado; as anteriores ficam; o bloco desfoca ao sair.
- **Destaques** de 1 ou 2 palavras (expressão: "não tem", "de volume"), pelo menos um a cada 4 s, alternando sozinho numa linha e junto.
- **Sincronia**: a palavra entra junto com a voz, nunca antes (o Whisper adiantava até 0,45 s; medido 0 de 286 palavras antes da voz no IMG_4802).
- **Glow** opcional (`projeto.json` → `"glow": true`).

**Área segura do Instagram e rosto**
- Legendas, cards, título e logo dentro da área segura de post orgânico: 13% em cima, 22% embaixo; texto entre 11% e 89% da largura (centralizado pelo desenho das letras); cards entre 4% e 89%; logo a 14% do topo e 12% da direita.
- Linha larga: o destaque diminui (até 1,4×) ou a linha quebra em duas.
- Sem espaço entre o queixo e a margem: o bloco vira menos linhas (mesmo tamanho de letra); só em último caso a letra encolhe.
- Card que não cabe vira tela cheia; capa/print/foto ficam no alto (13%–55%) sobre fundo preto, com a legenda embaixo.
- `rosto.py` passou a medir o rosto inteiro em selfie de perto (antes parava nos olhos); enquadramentos normais não mudam.

**Ritmo**
- **Pausas e respiros** com 0,2 s ou mais são cortados (antes, só silêncio absoluto > 0,5 s e sobravam 18–25 s sem voz em 1 min 50 s). Detector de fala pelo **tom** (`motor/voz.py`): o respiro, mesmo alto, não tem tom. No IMG_4802: respiros de 10 para 1; 20,9 s tirados; nenhuma palavra perdida (conferido retranscrevendo).
- **Aceleração**: nenhuma por padrão (1,0×); opcional 1,05–1,15× se o usuário pedir.

**Motor** (tudo configurável; só liga em padrões que pedem — o padrão `amanda` não muda): `voz.py`, `cortar_pausas.py`, `sincronizar.py` (novos); `legendas.py` (blocos e destaques); `gerar.py` (palavra por palavra, encaixe, área segura, menos linhas, tela cheia, glow); `rosto.py` (selfie de perto).

## v1.0 (2026-10-24)

Criação do padrão a partir de vídeo de referência (Mariana & Adel Bark).

- Legenda dinâmica: Playfair Display Italic, branca, word-by-word, posição inferior (~65%)
- Corte de silêncio > 0,5 s
- Zoom alternado nos jump cuts (1,08×)
- Detecção de rosto: legenda nunca sobre o rosto
- Aceleração sutil (1,0–1,1×)
- Sem logo, título, cards ou fundo mesclado por padrão (todos opcionais)
