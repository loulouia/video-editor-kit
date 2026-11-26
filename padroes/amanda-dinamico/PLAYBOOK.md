# Playbook de edição — padrão "amanda-dinamico"

**Status:** v0.8 — **em criação** (decidido: catálogo e medidas dos layouts, legendas e fonte, ritmo, áudio e transições; **motor pronto**: layouts, legenda composta, música, flash e final preto — §8). Falta: o primeiro teste com um bruto de verdade. Histórico: `CHANGELOG.md`.

**Origem:** caminho A — 6 editados da Amanda em `marcas/amanda/meus-editados/` (alex-cooper, ceo-kris-jenner, erewhon, hailey-bieber, kendall-jenner, mira-murati). Padrão **só para uso da Amanda** (pode usar a identidade dela). Padrão novo: **não** é comparado com o padrão `amanda`; nasce só desses 6 vídeos.

**Material de base (não apagar):** `analise/` — `analise.md` (medidas e catálogo), `layouts/` (folhas de prova aprovadas, catálogo, classificação de cada segundo; ver `analise/layouts/LEIA-ME.md`), `<video>/1s/` (1 quadro por segundo).

## 0. Regras herdadas do motor

- **Nada cobre o rosto** (vale para todo padrão): cada elemento é posicionado pelo mapa do rosto (`motor/rosto.py`).
- Plano → storyboard → preview → render só com aprovação; confirmação das inserções e do gancho; cor original ou corrigir lavado.

## 1. Etapas da criação

| # | Etapa | Status |
|---|---|---|
| 1 | Marca (amanda), nome, caminho A, uso próprio | feito |
| 2 | Medidas de cada vídeo (ritmo, fala, pausas, volume, cor, transcrição) | feito — `analise/analise.md` §1, §6 |
| 3 | Quadros a cada 1 s dos 6 vídeos, layout de **cada segundo**, folhas de prova | feito e aprovado pela Amanda — `analise/layouts/` |
| 4 | Catálogo de layouts (bases + layouts de inserção com placeholders) | feito — §2 abaixo |
| 5 | **Mapa das legendas** (5 quadros/s, cada bloco medido e classificado, folhas de prova) | feito e **aprovado** — estrutura da legenda base (blocos simples + compostos, 3 tamanhos, encaixe, distância padrão) e efeitos/animação de fonte opcionais; §3 abaixo. Ligada ao motor (§8) |
| 6 | Medidas de cada layout (posição e tamanho de cada placeholder e do recorte) | feito e aprovado (2026-11-08) — §2.3 abaixo; prova em `analise/layouts/medidas/prova_medidas_*.jpg` |
| 7 | Fonte: feito (ExtraBold, tamanhos e espaçamento medidos). Ritmo: feito e decidido (2026-11-08, §4). Áudio e transições: feito e decidido (2026-11-08, §5) | feito |
| 8 | `padrao.json` completo + layouts no motor (configuráveis, sem quebrar os outros padrões) | feito (2026-11-08) — §8; prova com os 22 layouts num vídeo de teste |
| 9 | Teste com um bruto (storyboard primeiro) | pendente |

## 2. Layouts

**Como funcionam (decisão da Amanda):** os layouts de inserção são **tipos para escolher quando há mídia (foto ou vídeo) para inserir**. Cada layout define **placeholders** (os lugares da tela) e as mídias ocupam esses placeholders. As bases são os momentos sem mídia inserida. Exemplos reais de cada um: `analise/layouts/layouts_1.jpg` a `_3.jpg`; onde aparece em cada vídeo (segundo a segundo): `analise/analise.md` §2.

**Fora do catálogo (decisão da Amanda):** imagem ou recorte inclinado **não é layout**. Imagem baixada da internet usada como fundo (print de busca, colagem pronta) é só a mídia do placeholder, não um layout de colagem.

### 2.1 Bases (sem mídia)

| # | Base |
|---|---|
| B1 | Talking head limpo — Amanda inteira no cenário real |
| B2 | Talking head preto e branco |
| B3 | Zoom (punch-in) — enquadramento mais fechado |
| B4 | Tela preta só com texto |

### 2.2 Layouts de inserção

| # | Layout | Placeholders |
|---|---|---|
| L01 | B-roll em tela cheia, só a voz | 1 mídia em tela cheia |
| L02 | Green screen: Amanda recortada no canto inferior | 1 mídia de fundo em tela cheia + recorte — **removido na v0.8: virou o L20 (tela verde)** |
| L03 | Imagem em faixa sobre fundo preto + recorte | 1 mídia numa faixa (não ocupa a tela toda) + recorte embaixo — **removido na v0.8: virou o L20 (tela verde)** |
| L04 | Imagem no topo + recorte embaixo sobre preto | 1 mídia na metade de cima + recorte embaixo — **removido na v0.8: virou o L20 (tela verde)** |
| L05 | Recorte dentro de site/infográfico branco | 1 print/página de fundo + recorte (muda de lugar na página) — **removido na v0.8: virou o L20 (tela verde)** |
| L06 | Teclado do app de IA + recorte na frente | 1 gravação de tela de fundo + recorte — **removido na v0.8: virou o L20 (tela verde)** |
| L07 | Gravação de tela do celular em tela cheia | 1 gravação de tela |
| L08 | Celular (mockup com moldura) entrando | 1 print/gravação dentro da moldura do celular — **thumbnail do YouTube nunca entra aqui** (seria cortada): vai inteira em L19 (`thumbnail_youtube`, Amanda 2026-11-11) |
| L09 | Print no topo sobre o talking head | 1 a 3 prints empilhados no topo |
| L10 | Card de vídeo arredondado flutuando sobre a Amanda | 1 vídeo vertical em card — **removido na v0.8: virou o L20 (tela verde)** |
| L11 | Card de vídeo em moldura sobre fundo claro | 1 vídeo vertical em card |
| L12 | Card no fundo preto com etiqueta em cima e legenda embaixo | 1 mídia em card + etiqueta |
| L13 | 3 imagens horizontais no fundo | 3 mídias horizontais, uma embaixo da outra |
| L14 | Cartela de título/logo em tela cheia | 1 imagem/logo |
| L15 | Fotos/logos embaixo, fora do rosto | **fotos que ela fala uma a uma** (artistas, pessoas, obras): **uma por vez, grandes**, na parte de baixo, cada uma **na hora do nome**; **logos/ícones que ela não fala um a um** (ChatGPT, Claude, Gemz): **juntos, lado a lado, menores (~13% da altura), com animação leve** — entram em sequência subindo e flutuam devagar (decisões da Amanda, 2026-11-09) + talking head |
| L16 | Matéria em tela cheia | 1 print de matéria |
| L17 | Amanda como b-roll (trabalhando, em evento) | 1 vídeo da Amanda em tela cheia |
| L18 | Lado a lado com a pessoa citada | 1 foto da pessoa + recorte ao lado — **removido na v0.8: virou o L20 (tela verde)** |
| L20 | **Tela verde: você recortada na frente da imagem** (decisão da Amanda, 2026-11-10, v0.8; substitui L02, L03, L04, L05, L06, L10 e L18) | 1 mídia atrás + ela sem fundo, do topo da cabeça à base do recorte = **40% da altura da tela** (corpo inteiro no vídeo: **cortada da cintura/peito pra cima**, topo da cabeça + 1,8 × altura do rosto, `corte_cabecas`; decisão da Amanda 2026-11-10), numa das **9 posições** (topo/meio/base × esquerda/meio/direita, `"posicao"` do trecho); o plano propõe a posição de cada trecho sem cobrir o que importa na mídia (rosto, manchete). Mídia vertical: tela cheia; outro formato: cortada pra encher a tela, ou **inteira sobre fundo preto** (`"ajuste": "conter"`, escolhido na aba Mídias; gravação de tela sempre inteira) no espaço livre do lado oposto a ela. **Só com pedido** (opcional "Tela verde" na aba Plano) |
| L21 | **Tela dividida com fade no meio** — *a definir* (criado 2026-11-11, sem especificações; a Amanda define depois) | — |
| L22 | **Tela dividida com você recortada por cima** — *a definir* (criado 2026-11-11, sem especificações; precisa do recorte, só com pedido) | — |
| L19 | **(fora do painel desde 2026-11-17: só vídeos antigos)** **Print ou vídeo à frente dela, sobreposto** (decisão da Amanda, 2026-11-09) | 1 print ou vídeo à frente do talking head, o maior possível na zona livre abaixo do queixo (até 80%), cantos arredondados e sombra; ela aparece atrás; **é o jeito padrão de mostrar print/matéria/vídeo de tela** — nada de tela cheia nem fundo preto pra isso |

### 2.3 Medidas (% da tela: esquerda, topo, direita, base)

Estimadas sobre quadros reais com grade de 5% (`analise/layouts/medidas/medir_*.jpg`), desenhadas por cima pra conferir (`prova_medidas_*.jpg`). Valores em `padrao.json` → `layouts` → `medidas`. Confirmar no primeiro teste.

| # | Placeholder(s) | Amanda |
|---|---|---|
| B1 / B2 | — | vídeo inteiro; topo da cabeça a 20–30% |
| B3 | — | vídeo com zoom ~1,2×; topo da cabeça a ~20% |
| B4 | fundo preto; texto no meio (30–60%) | — |
| L01 | mídia: tela cheia | — |
| L02 | mídia: tela cheia ou 0, 10, 100, 93 (faixa preta em cima ~10% e embaixo ~7%) | recortada, ~60% da largura, presa na base num canto: 0, 49, 62, 100 — **removido na v0.8: virou o L20 (tela verde)** |
| L03 | mídia: largura toda, 0, 30, 100, 62 (16:9) ou mais alta (até ~60% da altura); etiqueta de ano amarela logo acima | recortada na base à esquerda: 0, 56, 60, 100, sobre a parte de baixo da mídia — **removido na v0.8: virou o L20 (tela verde)** |
| L04 | mídia: 0, 15, 100, 47 (16:9, largura toda) | vídeo dela reduzido, à esquerda, logo abaixo da mídia: 0, 47, 51, 82, recortada sobre o preto — **removido na v0.8: virou o L20 (tela verde)** |
| L05 | print/site: tela cheia | recortada pequena (40–60% da largura) num espaço vazio da página, levemente inclinada: ex. 0, 10, 66, 52 — **removido na v0.8: virou o L20 (tela verde)** |
| L06 | gravação do app de IA: tela cheia | recortada no centro, ~75% da largura: 12, 20, 88, 80 — **removido na v0.8: virou o L20 (tela verde)** |
| L07 | card arredondado (raio ~4%): 10, 3, 90, 93 | talking head atrás |
| L08 | **desde 2026-11-17:** mockup de celular no centro (3% à direita, pra não tocar o rosto), 70% do tamanho de antes: 29,9, 25,5, 76,1, 74,5 (antes: à direita, cortado na borda, 34, 1, 100, 71) | talking head atrás, à esquerda — **rosto dela a ~18% da largura** (o motor amplia o mínimo pra caber) |
| L09 | 1 a 3 prints empilhados, 75–90% da largura: 10, 17, 90, 37 · 8, 37, 92, 56 · 5, 56, 95, 79 (1 print: 16,5, 4, 83,5, 60, arredondado e centrado na tela; até 2026-11-21 era 25, 4, 92, 60, puxado pra direita) | talking head atrás |
| L10 | card de vídeo arredondado: 10, 6, 90, 89 | recortada NA FRENTE do card, embaixo à esquerda: 0, 70, 50, 100 — **removido na v0.8: virou o L20 (tela verde)** |
| L11 | moldura com sombra, cantos retos, sobre fundo claro: 10, 8, 90, 81 | (vídeo dela dentro da moldura) |
| L12 | card arredondado sobre preto: 5, 26, 93, 73; etiqueta acima (22–26%), legenda abaixo (74–78%) | — |
| L13 | 3 faixas de largura toda, coladas: 0–34% · 34–67% · 67–100% | — |
| L14 | tela cheia (logo centralizado sobre cor sólida) | — |
| L15 | **redefinido pela Amanda (2026-11-09):** 2–4 fotos/logos **retos, lado a lado**, na **base**: 4, 64, 96, 90 (começa abaixo do queixo, até 3 por linha, cantos arredondados, sombra); se a base não couber, no **topo**: 4, 6, 96, 30 (termina acima da cabeça). **Nunca em cima do rosto.** Legenda acima da fila (~56%) | talking head |
| L16 | matéria: tela cheia, leve zoom | — |
| L17 | vídeo dela: tela cheia | — |
| L18 | foto da pessoa: 0, 14, 100, 64, **com a pessoa citada à direita** (o motor acha o rosto e põe a ~70% da largura); nome embaixo sobre preto (~66%) | recortada DENTRO da foto, ao lado da pessoa: 0, 23, 40, 64 — **removido na v0.8: virou o L20 (tela verde)** |

Layout principal de cada referência: alex-cooper = B1 · kris-jenner = L01 · erewhon = L02 · hailey-bieber = B1 + L02 · kendall-jenner = L01 · mira-murati = L04 (segundos por layout: `analise/layouts/resumo.json`).

## 3. Legendas

**Fonte:** Helvetica Now Display **ExtraBold** em tudo (`fontes/HelveticaNowDisplay-ExtraBold.ttf`, enviada pela Amanda; uso próprio). Peso conferido lado a lado com os quadros (`analise/legendas/peso_fonte.jpg`). Minúsculas, branca, sombra leve, sem caixa; pontuação só quando fecha a frase no bloco composto.

### 3.1 Legenda base (decisão da Amanda: a mistura de palavras maiores e menores É a legenda base)

A fala vira uma sequência de **blocos**, sincronizados com a fala (troca a cada 0,4–0,6 s). Cada bloco é de um de dois jeitos:

| Bloco | Quando | Como |
|---|---|---|
| **Simples** | a maior parte (~82% dos blocos) | 1–3 palavras, uma linha, tamanho pequeno (~62 px, espaçamento −0,02 em) — **no `padrao.json`: `legenda.palavras_max: 3`, `linhas_max: 1`; o motor divide sozinho o que passar (2026-11-12)** |
| **Composto** | ~18% dos blocos, em sequência nos momentos fortes (um a cada ~2–4 s nesses trechos) | 3–6 palavras em 2–4 linhas, com palavras em **3 tamanhos** encaixadas |

**Tamanho de cada palavra** (escolha editorial — o Claude sugere no plano, a Amanda aprova):
- **grande** (~2,1× a pequena): a palavra-chave do trecho — número, conceito ou conclusão que fecha a frase ("sabe", "tudo.", "bilionária", "700"); em geral a última palavra de conteúdo.
- **média** (~1,45× a pequena): uma segunda palavra importante, antes da grande ("*a maioria* / **sabe**", "*transação* / **bilionária**", "*melhor* / **produto**").
- **pequena**: o resto.

**Blocos separados × grupos:** frases que aparecem em lugares diferentes da tela são **blocos separados**, cada um com a sua posição ("55 mi / de seguidores" em cima e "comprou / **acesso**" embaixo).

**Grupos de frase:** um bloco pode ter **dois grupos**, cada um com a sua palavra grande ou média ("o que *a maioria* / não **sabe**", "é o que o mercado **inteiro** / tá **desesperado.**"). A divisão segue o sentido da frase e também é marcada no plano.

**Disposição** (corrigida pela Amanda nos testes; gerada pelo `motor/legenda_composta.py`):

| Regra | Valor |
|---|---|
| Ordem | segue a fala, de cima pra baixo |
| Escadinha | as médias e grandes descem em degraus **pra direita** (~12% da largura da maior): no mesmo grupo, cada uma **começa** um degrau à direita da anterior; num grupo novo, a grande **termina** um degrau à direita da anterior ("*a maioria* / não **sabe**") |
| **Encaixe nas pontas** (decisão da Amanda, 2026-11-09) | duas médias/grandes seguidas: a de baixo **sai da escadinha** quando uma letra alta ou pingo dela (f, i, t, l, d, acento) pode subir **ao lado** da palavra de cima, **nas pontas** (antes do começo ou depois do fim dela), na distância mínima de tinta — "chegou um **lead** / **frio**": o pingo do "i" fica ao lado do "l"; também "mais / valiosa", "muito / dinheiro.", "três / elementos", "teu / rosto", "método, / clareza.". Entre os encaixes possíveis, o mais perto da escadinha; nunca desce a linha nem passa da largura máxima |
| Pequenas (padrão) | **alinhadas pela direita**: as de depois com a linha de cima ("**bilionária** / assim."); as de antes com o fim da primeira palavra de conteúdo da linha de baixo ("o que" termina no fim de "a **maioria**") |
| Pequenas **por dentro** da grande | quando cabem legíveis (pode encolher até ~85%), as pequenas entram nos vãos do desenho da grande. **Em cima:** no primeiro vão depois da primeira letra alta ou acento, se o vão começa na primeira parte da palavra ("tá" à direita do "d" de "**desesperado.**"; "nem é" à direita do til do "ã" de "**tão sexy**"); a grande sobe e a letra alta/acento fica ao lado da pequena, na distância padrão. **Embaixo:** no vão ao lado das letras com perna, encostada nela ("assim" à esquerda da perna do "y"). Se não cabe (ex.: "não tão / **bilionária**", "não / **sabe**"), fica no padrão |
| Quebra das pequenas | linhas equilibradas, mais ou menos da largura da grande; linha não termina em artigo/preposição; palavra de ligação nunca fica sozinha |
| **Distância entre linhas (padrão único)** | da **linha de base** da linha de cima até o **topo das minúsculas** (altura do "x") da linha de baixo = **0,15 × a pequena** (~9 px), em todo bloco (pequena↔grande, grande↔pequena, pequena↔pequena). Letras altas, acentos e pernas não contam: sobem/descem ao lado, nos vãos ("b" de "sabe" ao lado de "não", "d" ao lado de "tá", perna do "y" ao lado de "assim"). As letras nunca encostam (mín. 0,10 × a pequena, tinta contra tinta) |
| Entre grupos | respiro pequeno (~0,15 da pequena) |
| Número | número com unidade curta fica grande na mesma linha ("**55 mi**"); unidade longa pode ficar pequena embaixo ("**700** / milhões") ou grande também ("**$12** / **bilhões**") — escolha no plano |
| Espaçamento entre letras | pequena −0,02 em; média −0,03 em; grande −0,045 em |
| Montagem | palavra por palavra, cada uma entra quando é falada, já na posição final |
| Posição do bloco | centralizado na horizontal, na altura da legenda do layout (abaixo); nada cobre o rosto (§0) |

Teste do gerador × originais (**aprovado pela Amanda em 2026-10-28**): `analise/legendas/composta_teste.jpg` (casos reprovados pela Amanda refeitos). Três rodadas de correções da Amanda aplicadas.

**Posição da legenda por layout** (centro do bloco, % da altura): B1 ~67% · L01 ~51% · L02/L04/L06 ~78% · L03 ~68% · L05 ~55% · L07 ~65% · L09 ~65% · L17 e B4 ~50% · L20 pela posição dela: topo ~66%, meio ~82%, base ~48% (a legenda sai do rosto sozinha; confirmar no primeiro teste).

### 3.2 Outros textos

| # | Tipo | Resumo |
|---|---|---|
| LG4 | Palavra ou número gigante (sozinho) | ~120 px (100–150; até ~350); unidade pequena embaixo |
| LG5 | Título do gancho | caixa branca arredondada com texto preto (~48 px), 3 linhas, metade de cima, primeiros ~4 s; variação: texto branco no topo, sem caixa |
| LG6 | Palavra-chave do CTA | gigante, MAIÚSCULAS, no fim |
| V6 | Nome da pessoa citada | **bloco de legenda com o mesmo design** (palavra grande: "que é o **rick rubin**"), nunca etiqueta amarela (decisão da Amanda, 2026-11-09) |

### 3.3 Efeitos e animação de fonte (opcionais, só na palavra/frase que a Amanda escolher)

Decisão da Amanda: não entram sozinhos. O Claude pode sugerir no plano; só aplica com o OK dela.

| Tipo | Opção | Como é | No motor |
|---|---|---|---|
| Efeito de fonte | **Itálico** | a palavra/frase escolhida em itálico ("por *quatro* anos") | pendente (precisa do arquivo ExtraBold Italic da Helvetica Now Display em `fontes/`; sem ele o navegador inclina a letra artificialmente) |
| Efeito de fonte | **Efeito negativo** | as letras invertem as cores do vídeo atrás (escuras em fundo claro, coloridas em fundo colorido); sem sombra. Nas referências, quase sempre em palavra-chave e texto maior (`analise.md` §3.5) | pronto: `edicao.json` → `"legendas_negativo": [índices]` |
| Efeito de fonte | **Contorno** (letra vazada) | visto 1× ("LO-FI") | pendente |
| Animação de fonte | **Máquina de escrever** | a palavra/frase aparece letra por letra com cursor ("cre\|") | pendente |

## 4. Ritmo (decidido pela Amanda em 2026-11-08)

Medido nos 6 vídeos (`analise/analise.md` §1); a Amanda aceitou a coluna Proposta. Valores em `padrao.json` → `ritmo` e `aceleracao`.

| Regra | Valor | Por quê |
|---|---|---|
| Velocidade da fala no vídeo pronto | **~3,9 palavras/s** | os 6 vídeos ficam entre 3,55 e 4,40 (mediana ~3,9) |
| Aceleração do bruto | calculada **em cada bruto**, entre **1,10× e 1,20×**, pra chegar a ~3,9 palavras/s (medir já sem as pausas). O fator vai no plano, pra aprovação. A voz mantém o tom; só a gravação da Amanda acelera (b-roll e vídeos de terceiros na velocidade original) | não há os brutos dos editados pra medir o fator; a velocidade final é o que se repete |
| Pausas | cortar **todo silêncio > 0,3 s**; manter **no máximo 2 por vídeo**, só as de efeito (antes de frase de impacto) | 0 a 2 pausas > 0,3 s por vídeo |
| Começo | **já começa falando** (primeira palavra no quadro 0, sem respiro) | os 6 começam em 0,0 s |
| Troca de imagem | a cada **~2 s** (mediana); **nunca mais de 6 s** na mesma imagem — exceção: gravação de tela explicando algo | mediana de 0,8 s (muito b-roll) a 5,3 s (explicação sobre imagem de fundo) |
| Tempo só falando (bases, sem mídia) | **no máximo ~30%** do vídeo | 0% a 56% (só AC passa de 27%) |
| Maior trecho seguido só falando | **até 7 s** — passou disso (ou de ~30% do vídeo): **faltam mídias e faltam cortes de zoom**; buscar/pedir mídias, nunca inventar layout | 3 a 7 s (AC chega a 13 s, exceção) |
| Cortes enquanto fala (zooms) — **em teste, 2026-11-09 (valores fortalecidos pela Amanda)** | todo trecho só falando alterna **3 enquadramentos por corte seco a cada ~2–3 s, sempre na pausa da fala**: normal 1,0× (corpo inteiro) · médio **~1,35×** (cintura pra cima) · fechado **~1,7×** (rosto e ombros). O **fechado (zoom in) entra na frase de impacto** (bloco de legenda com palavra grande) e o corte seguinte volta (zoom out). Nunca o mesmo enquadramento duas vezes seguidas. **Frase longa (≥3 s): zoom animado lento, alternando zoom in (1,0→1,15×) e zoom out (1,15→1,0×)**. Com 1,1/1,25 a Amanda não via zoom nenhum. Gravação em 1080×1920 deixa o fechado um pouco menos nítido — pra punch-in nítido, gravar em 4K | decisão da Amanda: só-falando sem zoom fica parado |
| Zoom forte | virou o enquadramento **fechado** da linha acima (~1,25× na frase de impacto, quantas vezes a fala pedir) | em teste |
| Preto e branco (B2) | **opcional**, só quando a Amanda pedir | 1 vez nos 6 vídeos |

## 5. Áudio e transições (2026-11-08)

Medido nos 6 vídeos (`analise/analise.md` §7, provas em `analise/audio_transicoes/`). Valores em `padrao.json` → `audio` e `transicoes`.

| Regra | Valor | Por quê |
|---|---|---|
| Volume final | **−14 LUFS** | os 6 vídeos ficam entre −13,6 e −14,7 |
| Música de fundo | **opcional e sempre confirmada com a Amanda** (decisão dela: "às vezes uso, mas precisa ser confirmado comigo"). No plano de cada vídeo, perguntar se entra música; se sim, sugerir 2–3 faixas da biblioteca `_audio/musicas/` pelo nome e ela escolhe. Nunca colocar música sem essa confirmação. Volume: bem abaixo da voz (ponto de partida ~18 dB abaixo, a confirmar no primeiro vídeo com música) | não dá pra medir nos editados: a fala é contínua demais |
| Efeitos sonoros | **nenhum por padrão**; só quando a Amanda pedir (biblioteca `_audio/efeitos/`) | as trocas de imagem não têm som marcado (igual ao acaso) |
| Efeitos sonoros — quando ela pede (decidido 2026-11-10; motor pronto em 2026-11-10: `motor/efeitos_sonoros.py`, valores em `padrao.json` → `audio.efeitos_sonoros`; riser e suspense só quando ela põe no storyboard) | opcional **"Efeitos sonoros"** na aba Plano. Gatilhos: entrada de foto/vídeo/print depois de ≥ ~4 s só falando → **whoosh** curto e baixo; corte de zoom forte (frase de impacto) → **impacto**; palavra gigante ou número → **pop**; print de conversa/mensagem → **notificação**; celular entrando (L08) → **swipe**; flash branco → **flash**; final preto com o CTA → **impacto**. Limites: no máximo 1 a cada ~5 s e ~8 por minuto, bem abaixo da voz, nunca em cima de palavra importante. No storyboard, 🔊 no cartão: um clique tira ou põe. Arquivos pelo uso (`whoosh-1.mp3`, `whoosh-2.mp3`… o motor alterna as variações) | ela pediu o recurso; os gatilhos reforçam o que acontece na tela, sem cansar |
| Transição entre imagens e layouts | **corte seco sempre** | das 140 trocas que duraram mais de 1 quadro, quase todas eram corte seco com movimento da filmagem |
| Flash branco | **opcional, 1–2 por vídeo, em momento de virada**; 2–4 quadros: a imagem clareia até o branco e a próxima entra | KR 8 s e 20 s, HB 105 s |
| Dissolve | **não entra no padrão** | apareceu 1 vez (KJ 55 s) |
| Final | **opcional:** último quadro preto com a palavra do CTA | AC e KJ |

## 6. O que já foi medido (sem decisão ainda)

| Medida | Valor nos 6 vídeos |
|---|---|
| Duração | 1:30 a 2:21 |
| Cor | original do celular, sem LUT |
| CTA | os 6 terminam com "comenta + palavra-chave", com a palavra gigante na tela |

Detalhes, estilos de texto (T1–T12) e estrutura: `analise/analise.md`.

## 7. Decisões pendentes

- [x] Medidas de cada layout (§2.3) — aprovadas 2026-11-08; confirmar no primeiro teste
- [x] Legendas: estrutura decidida — legenda base com blocos simples e compostos (§3.1); efeitos e animação de fonte opcionais por palavra/frase (§3.3)
- [ ] Itálico: arquivo HelveticaNowDisplay-ExtraBoldItalic em `fontes/`
- [x] Motor: `legenda_composta.py` ligada (montagem palavra por palavra, 2026-11-08)
- [ ] Motor: itálico, contorno e máquina de escrever (opcionais)
- [ ] Título do gancho (LG5, caixa branca) e palavra/número gigante (LG4) no motor
- [x] Fonte: Helvetica Now Display ExtraBold; tamanhos e espaçamento medidos (§3) — confirmar no primeiro teste
- [x] Ritmo: troca de imagem, aceleração, pausas (§4, decidido 2026-11-08)
- [x] Música, efeitos sonoros e transições (§5, 2026-11-08)
- [ ] Biblioteca de músicas: a Amanda coloca as faixas em `_audio/musicas/` (hoje vazia)
- [x] Motor: música (só confirmada), −14 LUFS, flash branco e final preto (2026-11-08)
- [x] Layouts no motor e `padrao.json` completo (2026-11-08)
- [ ] Confirmar no primeiro teste: centro da legenda dos layouts não medidos (L08, L10–L16, L18), zoom do jump cut (1,1×), inclinações, volume da música
- [ ] Teste com um bruto

## 8. Como o motor monta (2026-11-08)

**O vídeo dela nunca é mídia (decisão da Amanda, 2026-11-09):** layouts de cartão/moldura (L10, L11, L12…) são pra um vídeo ou foto **inserido**; nunca pôr o próprio vídeo dela dentro deles pra "encher" trecho sem mídia. Trecho sem mídia = ela falando (B1, com jump cuts) — e se isso passar dos limites do §4 (máx. ~7 s seguidos, ~30% do vídeo), **faltam mídias**: buscar mais (critério editorial) ou pedir a ela, nunca inventar layout.

**Recorte só com pedido (decisão da Amanda, 2026-11-09):** o layout em que ela aparece recortada — desde a v0.8 só o **L20, a tela verde** (até a v0.7: L02, L03, L04, L05, L06, L10 e L18) (`"recorte": true` no `padrao.json`) — **só entra no plano se ela pedir** (opcional "Tela verde" na aba Plano). Sem pedido, o plano usa só os layouts sem recorte (B1–B4, L01, L07, L08, L09, L11–L17, L19) e **nenhum recorte de fundo é feito**. Quando ela pede: o recorte (`remove-background` + `recorte_pessoa.py`) é feito antes do storyboard, e esses layouts nunca são montados nem mostrados com o vídeo dela "reduzido com o fundo".


Vale só pra padrões com `layouts` no `padrao.json` e vídeos com `"trechos"` no `edicao.json`; os outros padrões não mudam.

| Etapa | Script | O que faz |
|---|---|---|
| Vídeo | `motor/montar_layouts.py` (chamado pelo `compor_camadas.py`) | cada trecho vira um pedaço de vídeo com as **camadas** do layout (`padrao.json` → `layouts` → `camadas`): fundo, mídias nas caixas medidas (cobrir/conter, cantos, sombra, moldura de celular, inclinação, zoom lento), o vídeo dela inteiro (normal, P&B, zoom) ou **recortada** (`cache/subject.webm`). Uma cópia só dela, num vídeo único (`aroll_comp.mp4`) |
| Recorte | — | escala que põe o **topo da cabeça no topo da caixa** do layout e o corpo até a base; centro do rosto no centro da caixa; `"lado": "direita"` espelha a caixa. **Tela verde (L20):** ela inteira (topo da cabeça à base do recorte, medidos no próprio recorte) com 40% da altura da tela, na `"posicao"` do trecho; aviso no storyboard se ela ficar na frente de um rosto da mídia |
| Zoom escolhido por ela | — | no storyboard ela troca o zoom de cada quadro dela falando (zoom do corte: sem · médio · forte; zoom animado: sem · in · out); vira `edicao.json` → `"zooms_forcados": [{"de", "ate", "corte", "animado"}]` e vale por cima do automático só naquele trecho (decisão da Amanda, 2026-11-10) |
| Jump cut | — | nas bases B1 mais longas que ~4,5 s, alterna enquadramento normal e zoom 1,1× nos cortes do A-roll, a cada ~3 s (`"jump_cut": false` desliga) |
| Rosto | — | se uma mídia cair em cima do rosto, aviso no storyboard (exceto L07, feito pra cobrir) |
| Áudio | — | música **só com `"confirmada": true`** (~18 dB abaixo da voz, saída em 1,5 s) e volume final em −14 LUFS |
| Legendas e o resto | `motor/gerar_layouts.py` (chamado pelo `gerar.py`) | blocos da legenda montados pelo `legenda_composta.py` e desenhados com a fonte (iguais às provas aprovadas); composto entra palavra por palavra; centro no `legenda_centro` do layout, empurrado pra fora do rosto; etiqueta amarela e nome da pessoa; flash branco; final preto com a palavra do CTA |
| Storyboard | `motor/storyboard.py` | **um quadro por corte de verdade** (cada troca de imagem e cada corte de zoom, de `cache/layouts.json`), com o enquadramento (normal/médio/fechado, zoom lento) e a fala só daquele corte; confere o ritmo do §4 e avisa (cartão sem troca de imagem > 6 s, só-falando > 7 s seguidos ou > ~30%) |

**`edicao.json` deste padrão:**

```json
{
 "duracao": 62.4,
 "trechos": [
  {"de": 0, "ate": 3.1, "layout": "B1"},
  {"de": 3.1, "ate": 5.4, "layout": "L20", "midias": {"midia_fundo": "img/loja.jpg"}, "posicao": "base-direita"},
  {"de": 5.4, "ate": 7.0, "layout": "L01", "midias": {"midia_tela_cheia": {"arquivo": "img/broll.mp4", "inicio": 2}}},
  {"de": 7.0, "ate": 9.0, "layout": "L11", "midias": {"video_card": "aroll"}}
 ],
 "legendas": [["o que a_maioria|1 / não sabe|2", 0, 4], ["simples assim", 5, 6]],
 "legendas_negativo": [3],
 "textos": [{"de": 3.1, "ate": 5.4, "texto": "2024", "estilo": "etiqueta", "caixa": [4, 26]}],
 "flash_branco": [21.3],
 "final_preto": {"de": 60.2, "texto": "mira"},
 "musica": {"arquivo": "_audio/musicas/calma-piano.mp3", "confirmada": true}
}
```

Placeholders de cada layout: §2.2. Mídias: caminhos relativos a `composicao/assets/`; `"aroll"` = o vídeo dela. Legenda: `|1` média, `|2` grande, `_` junta palavras, ` / ` separa grupos (§3.1); `i, j` = primeira e última palavra em `transcricao/aroll.words.json`.

## Capa do post (2026-11-10)

Na entrega, junto com o vídeo: um quadro do vídeo gravado (limpo, com a cor escolhida) + título de 2 a 5 palavras do gancho, **no meio da tela**, com a fonte **"Classic" do Instagram** (Instagram Sans, procurada nas fontes instaladas; nunca vai no pacote — sem ela, a fonte do padrão), **menor**, numa **caixa arredondada por linha** como o texto com fundo do Instagram, **branca (texto preto) ou preta (texto branco)**. Ela escolhe a foto (12 candidatos) e a cor da caixa na aba Entrega. Nunca em cima do rosto (se o meio bater no rosto, o lugar livre mais perto do meio) e dentro do recorte 4:5 do perfil. Valores em `padrao.json` → `capa`; feito por `motor/post.py`. Decisões da Amanda, 2026-11-10.
