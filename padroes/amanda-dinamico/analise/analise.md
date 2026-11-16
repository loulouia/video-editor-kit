# Análise — padrão amanda-dinamico

Base: 6 editados da Amanda em `marcas/amanda/meus-editados/` (caminho A). Medidas por vídeo em `analise/<video>/medidas.json`; transcrição por palavra em `palavras.json`; folha de contato (1 quadro a cada 3 s) em `folha.jpg`; gancho (2 quadros/s nos primeiros 8 s) em `gancho.jpg`.
(M) = medido por script. (E) = estimado olhando os quadros.

Siglas: AC = alex-cooper, KR = ceo-kris-jenner, ER = erewhon, HB = hailey-bieber, KJ = kendall-jenner, MM = mira-murati.

## 1. Ritmo

| Medida | AC | KR | ER | HB | KJ | MM | Proposta (decidida pela Amanda em 2026-11-08) |
|---|---|---|---|---|---|---|---|
| Duração (M) | 1:30 | 1:30 | 2:20 | 2:21 | 1:30 | 2:11 | |
| Palavras/min (M) | 237 | 213 | 233 | 224 | 230 | 264 | |
| Pausas > 0,3 s (M) | 2 | 0 | 1 | 2 | 1 | 0 | **cortar todas; até 2 de efeito** |
| Maior pausa (M) | 1,8 s | 0,26 s | 0,32 s | 0,68 s | 0,38 s | 0,28 s | |
| Primeira palavra (M) | 0,0 s | 0,0 s | 0,0 s | 0,0 s | 0,0 s | 0,0 s | **0,0 s** |
| Trocas de imagem/min (M) | 33 | 56 | 9 | 24 | 48 | 14 | |
| Duração mediana de cada imagem (M) | 1,3 s | 0,8 s | 5,3 s | 2,2 s | 1,0 s | 4,1 s | **~2 s; máx. 6 s** |
| Palavras/s da fala (M) | 3,95 | 3,55 | 3,89 | 3,74 | 3,83 | 4,40 | **~3,9 palavras/s** |
| Pausas > 0,2 s (M) | 2 | 2 | 10 | 10 | 4 | 4 | |
| Trocas de layout/min (M, por_segundo.txt) | 17,3 | 4,0 | 3,4 | 14,5 | 8,7 | 9,6 | |
| Duração mediana de cada layout (M) | 2 s | 8 s | 11,5 s | 3 s | 4 s | 6 s | |
| Tempo em base, sem mídia (M) | 56% | 0% | 0% | 27% | 9% | 5% | **máx. ~30%** |
| Maior trecho seguido em base (M) | 13 s | — | — | 7 s | 3 s | 3 s | **até 7 s** |
| Cortes dentro da base (jump cut), por min de base (M) | 24 | — | — | 16 | 38 | 26 | **1 a cada ~3 s** |
| Zoom (B3) / preto e branco (B2) (M) | 2 / 0 | 0 / 0 | 0 / 0 | 0 / 1 | 0 / 0 | 1 / 0 | **zoom 1–2/vídeo (~1,2×); P&B opcional** |

Aceleração: não dá pra medir sem o bruto de cada editado; os editados já saem a ~3,6–4,4 palavras/s. O bruto em `brutos/` (2026-11-08) não serviu de referência (a transcrição não pegou fala contínua).

## 2. Catálogo de layouts (E) — quadros a cada 1 s dos 6 vídeos

Fonte: `analise/<video>/1s/` e a classificação de **cada segundo** em `analise/layouts/por_segundo.txt` (prova visual: `analise/layouts/prova_<video>.jpg`, todos os quadros com o código do layout). Os tempos abaixo saem desse arquivo.

Fonte dos quadros: `analise/<video>/1s/` (1 quadro por segundo + folhas com o tempo marcado). Exemplos em `analise/layouts/layouts_*.jpg`. Recorte = Amanda recortada do fundo.

**Como funcionam (decisão da Amanda):** os layouts de inserção são tipos para escolher quando há mídia (foto ou vídeo) para inserir. Cada layout define **placeholders** (os lugares da tela) e as mídias ocupam esses placeholders. Inclinação/rotação não é layout (removido).

### 2.1 Base — sem mídia inserida

| # | Base | Onde aparece (segundos) |
|---|---|---|
| B1 | **Talking head limpo** — Amanda inteira no cenário real | AC 5–9, 20–21, 24, 31, 37–45, 47–48, 50–51, 54–66, 76–80, 85–89 · HB 29–32, 53, 67–68, 73–79, 85–88, 95–100, 119–123, 134–137, 140 · KJ 73–74 · MM 122–124, 128–130 |
| B2 | **Talking head preto e branco** | HB 69–72 |
| B3 | **Zoom (punch-in)** — corte pra um enquadramento mais fechado | AC 36, 81–84 · MM 42 |
| B4 | **Tela preta só com texto** | KJ 45–46, 70–72, 75 |

### 2.2 Layouts de inserção — com placeholders

| # | Layout | Placeholders | Onde aparece (segundos) |
|---|---|---|---|
| L01 | **B-roll em tela cheia, só a voz** | 1 mídia em tela cheia | AC 10, 14–19, 22–23, 25–30, 46, 49, 52–53 · KR 0–16, 18–68, 79–88 · KJ 0–3, 6–44, 47–54, 58–69, 76–79, 86–89 |
| L02 | **Green screen: recorte no canto inferior** | 1 mídia de fundo em tela cheia + recorte da Amanda embaixo | AC 0–2 · ER 0–5, 7–70, 74–91, 128–139 · HB 0–8, 12–13, 19–21, 27–28, 42–44, 46–47, 51–52, 54–62, 89–92, 130–133, 138–139 · MM 0–3, 11–22, 30–33, 115–121 |
| L03 | **Imagem em faixa sobre fundo preto + recorte** | 1 mídia numa faixa (não ocupa a tela toda) + recorte embaixo | ER 6, 71–73 · HB 9–11, 14–18, 45, 63–64 |
| L04 | **Imagem no topo + recorte embaixo sobre preto** | 1 mídia na metade de cima + recorte embaixo | ER 92–116 · MM 4–10, 23–29, 34–41, 43–47, 51–56, 68–74, 75–81, 88–95, 100–103 |
| L05 | **Recorte dentro de site/infográfico branco** | 1 print/página de fundo + recorte (muda de lugar na página) | HB 22–26 · MM 57–67 |
| L06 | **Teclado do app de IA + recorte na frente** | 1 gravação de tela de fundo + recorte | ER 117–127 · MM 104–114 |
| L07 | **Gravação de tela do celular em tela cheia** | 1 gravação de tela | HB 101–118, 124–129 |
| L08 | **Celular (mockup com moldura) entrando** | 1 print/gravação dentro da moldura do celular, sobre a Amanda ou b-roll | AC 67–75 · KR 17 |
| L09 | **Print no topo sobre o talking head** | 1 a 3 prints (matéria, perfil, post), empilhados no topo | AC 34–35 · HB 33–41, 48–50, 65–66, 80–82 · KJ 4–5 · MM 125–127 |
| L10 | **Card de vídeo arredondado flutuando** sobre a Amanda | 1 vídeo vertical em card | HB 83–84, 93–94 |
| L11 | **Card de vídeo em moldura sobre fundo claro** | 1 vídeo vertical em card, fundo claro | KR 69–72 |
| L12 | **Card no fundo preto com etiqueta** em cima e legenda embaixo | 1 mídia em card + etiqueta | AC 3–4 |
| L13 | **3 imagens horizontais no fundo** | 3 mídias horizontais, uma embaixo da outra | AC 12–13 |
| L14 | **Cartela de título/logo** em tela cheia | 1 imagem/logo | AC 11 |
| L15 | **Logos animados flutuando ao redor da cabeça** | 2 a 4 logos/ícones (PNG) + talking head | AC 32–33 |
| L16 | **Matéria em tela cheia** | 1 print de matéria | KJ 55–57 |
| L17 | **Amanda como b-roll** (trabalhando, em evento, sem falar pra câmera) | 1 vídeo da Amanda em tela cheia | KR 73–78 · KJ 80–85 · MM 48–50 |
| L18 | **Lado a lado com a pessoa citada** | 1 foto da pessoa + recorte da Amanda ao lado | MM 82–87, 96–99 |

Observação: em ER 14–18 o fundo é um print da busca do Google Fotos e em ER 42–55 uma colagem baixada do Google Fotos — são só a mídia de fundo do L02, não um layout de colagem.

Layout principal de cada vídeo: AC = B1 · KR = L01 · ER = L02 · HB = B1 + L02 · KJ = L01 · MM = L04.

### 2.3 Estilos de texto vistos nos 6 vídeos

| # | Estilo | Onde |
|---|---|---|
| T1 | Legenda pequena, minúsculas, branca, 1–3 palavras | todos |
| T2 | Palavra-destaque com hierarquia (grande + ligação pequena) | todos |
| T3 | Número gigante ("$200 milhões", "$1.7 bilhão", "300 mil") | AC, KR, HB, MM |
| T4 | Título do gancho em caixa branca com letra preta | HB 0, MM 0, ER 0 |
| T5 | Título do gancho no topo sem caixa | AC 0, KJ 0 |
| T6 | Palavra em itálico ("por *quatro* anos", "virou *hype*") | KJ |
| T7 | Letras em cor/degradê dentro da palavra ("DA**DD**Y", "hai**l**ey", "CEO", "*multi*bilionário", "jenner") | AC, KR, HB, KJ |
| T8 | Máquina de escrever com cursor ("cre\|", "inf\|") | HB 76, 96 |
| T9 | Etiqueta de ano em amarelo ("2017", "2018") | HB 9–11 |
| T10 | Nome/legenda da pessoa citada ("Alex Cooper", "Kendall Jenner") | AC 10, ER 6–9 |
| T11 | Palavra-chave gigante do CTA ("DADDY", "KENDALL", "MIRA") | AC 87–89, KJ 89, MM 129–130 |
| T12 | Data gigante ("28/08 às 19 horas") | KJ 80–85 |

### 2.4 CTA

Os 6 vídeos terminam com um pedido de comentário com uma palavra-chave ("comenta DADDY", "MIRA", "KENDALL"), que aparece gigante na tela (T11).

## 3. Legendas — mapa completo (etapa 2)

Fonte: `motor/legendas_ref.py` — **5 quadros por segundo** de cada vídeo, texto lido com a posição e a altura de cada linha (Vision do macOS), separado em legenda (bate com a fala da transcrição) e texto das imagens. Dados: `<video>/legendas.json` (blocos e telas) e `legendas_resumo.json`. Folhas de prova (último quadro de cada bloco, linhas lidas como legenda em verde, tempo e classe): `legendas/prova_<video>_N.jpg` (19 folhas, 943 blocos). Exemplos ampliados: `legendas/estilos.jpg`. Medidas em pixels de uma tela 1080×1920; a **altura é a da caixa do texto lido**, não o tamanho da fonte (converter quando a fonte estiver em `fontes/`).

**Bloco** = o que fica na tela junto: palavras que vão entrando uma a uma no mesmo lugar contam como um bloco só.

### 3.1 Medidas por vídeo (M)

| Medida | AC | KR | ER | HB | KJ | MM |
|---|---|---|---|---|---|---|
| Blocos | 101 | 121 | 217 | 199 | 140 | 165 |
| Blocos por minuto | 67 | 81 | 93 | 85 | 93 | 76 |
| Tempo com legenda na tela | 75% | 85% | 83% | 84% | 86% | 90% |
| Palavras por bloco (mediana / máx.) | 3 / 9 | 2 / 9 | 2 / 11 | 2 / 15 | 3 / 10 | 2 / 12 |
| Blocos de 1 linha | 60% | 71% | 92% | 65% | 75% | 64% |
| Duração do bloco (mediana) | 0,6 s | 0,6 s | 0,4 s | 0,4 s | 0,6 s | 0,6 s |
| Blocos montados palavra por palavra | 27 | 24 | 18 | 57 | 14 | 55 |
| Altura da legenda simples (caixa, mediana) | 72 px | 73 px | 57 px | 68 px | 60 px | 60 px |
| Blocos com hierarquia (grande + pequena) | 19 | 10 | 11 | 45 | 25 | 38 |
| Minúsculas | 97% | 98% | 100% | 94% | 94% | 98% |
| Entrada em relação à fala | junto (a legenda aparece até ~0,2 s depois do início da palavra, dentro da precisão de 0,2 s da medida) ||||||

Nos 6 vídeos: legenda simples com caixa de **54–67 px** (mediana 60); maior linha dos destaques **104–155 px** (mediana 123); a palavra grande do destaque tem **1,6× (mediana) a 2,1×** a altura da pequena.

### 3.2 Posição da legenda simples por layout (M)

Centro do bloco em % da altura da tela (quartis); sempre centralizada na horizontal.

| Layout | Blocos | Altura na tela | Onde fica |
|---|---|---|---|
| B1 talking head | 67 | 66–67% (mediana 67%) | no peito, abaixo do queixo |
| L01 b-roll tela cheia | 166 | 50–64% (mediana 51%) | no meio da tela |
| L02 green screen | 197 | 71–78% (mediana 78%) | sobre o recorte, embaixo |
| L03 faixa + recorte | 21 | 57–78% (mediana 68%) | |
| L04 topo + recorte | 87 | 55–78% (mediana 78%) | embaixo; às vezes ao lado da cabeça (MM) |
| L05 site/infográfico | 24 | 55–64% (mediana 55%) | |
| L06 teclado de IA | 29 | 71–78% (mediana 78%) | sobre o teclado |
| L07 gravação de tela | 31 | 64–65% | |
| L09 print no topo | 26 | 50–71% (mediana 65%) | abaixo do print |
| L17 Amanda como b-roll | 12 | 50–62% (mediana 50%) | no meio |
| B4 tela preta | 3 | 50% | no meio |

### 3.3 Estrutura: tipos de texto (E, conferidos nas folhas de prova)

| # | Tipo | Como é | Exemplos |
|---|---|---|---|
| LG1 | **Legenda base** | 1–3 palavras, **minúsculas**, branca, negrito, sombra leve, sem caixa; troca a cada 0,4–0,6 s, sincronizada com a fala; sem pontuação; na posição do layout (3.2) | quase todo o tempo, nos 6 vídeos |
| LG2 | **Legenda base em 2 linhas** | igual à LG1, quebrada em 2 linhas do mesmo tamanho | "uma beleza ridícula / educação privilegiada" (AC 26.6) |
| LG3 | **Destaque com hierarquia** | bloco montado **palavra por palavra**: palavra principal grande (~1,6–2,1× a pequena), palavras de ligação pequenas encaixadas acima/abaixo, linhas desencontradas (esquerda/direita), entrelinha bem fechada; ponto final quando fecha a frase. Fica no topo (~15–25%), ao lado da cabeça ou no peito | "o que / a maioria / não / **sabe**" (HB 3.2), "**700** / milhões" (AC 7.2), "seu sucesso / não precisa / **seguir** / as fórmulas" (KR 68.8), "não tão / **bilionária** / assim." (HB 52.6) |
| LG4 | **Palavra ou número gigante** | 1 palavra ou número muito grande, com unidade pequena embaixo | "**$200** milhões" (KR 9), "**$1.7** bilhão" (KR 29), "**200** mil/mês" (HB 55.8), "**CTO**" (MM 12.8), "**workshop**" (MM 51.6) |
| LG5 | **Título do gancho** | **caixa branca arredondada com texto preto**, negrito, 3 linhas centralizadas, na metade de cima (~33–37%), nos primeiros ~4 s | MM 1.2, ER 0.2, HB 0.4. Variação sem caixa: texto branco no topo (~10%) (AC 0–2; KJ 0–3 com hierarquia) |
| LG6 | **Palavra-chave do CTA** | a palavra pra comentar, gigante, em MAIÚSCULAS, no fim do vídeo, com a legenda base embaixo | "DADDY" (AC 86–89), "KENDALL" (KJ 89), "MIRA" (MM 129) |

**Variações (aparecem dentro de LG1, LG3 e LG4):**

| # | Variação | Exemplos |
|---|---|---|
| V1 | **Itálico** numa palavra | "por *quatro* anos" (KJ 10.6), "*jogada de*" (KJ 31.4), "virou *hype*", "no *zoom*", "esse *presente*" — quase só no KJ |
| V2 | **Efeito negativo** (corrigido pela Amanda; antes eu tinha chamado de "transparência" e "texto preto"): as letras **invertem as cores do vídeo atrás delas** — escuras sobre parede clara, verde-água sobre roxo, rosa-claro sobre vermelho; sobre fundo escuro ficam brancas, então em fundo preto não dá pra distinguir da legenda normal. Sem regra fixa de quando aparece (decisão da Amanda): **normalmente em palavras-chave e em textos maiores** (LG3/LG4/LG6), às vezes na legenda base. Lista completa em 3.5 | "$200 milhões" (KR 9), "multibilionário" (KR 7.8), "DADDY" (AC 86–89), "como fazer isso?" (AC 63.8), "mas calma" (AC 36), "que você escolhe usar no caminho" (KR 54–55), "28/08" (KJ 81–85) |
| V3 | **Contorno** (letra vazada) | "LO-FI" (KJ 38) |
| V4 | — | (removida: "texto preto em fundo claro" era o efeito negativo, V2) |
| V5 | **Máquina de escrever** com cursor | HB 76.2 ("cre\|"), HB 96 |
| V6 | **Nome da pessoa citada** em legenda (etiqueta) | "Hailey Bieber", "Kendall Jenner" (ER 6–8), "Alex Cooper" (AC 9.8), "Amanda Lourenço" (ER 9.2, MM 44.2) |

### 3.4 A decidir com a Amanda

- Quais tipos (LG1–LG6) e variações (V1, V3, V5, V6) entram no padrão, e com que frequência (ex.: destaque LG3 a cada quantos segundos).
- Peso da fonte em cada tipo (precisa dos arquivos da Helvetica Now Display em `fontes/`); tamanho final em px.
- ~~V2: transparência?~~ Resolvido: é efeito negativo, opção de configuração da legenda (decisão da Amanda).

### 3.6 Fonte, peso e tamanho (com a fonte da Amanda)

Fonte enviada pela Amanda: `fontes/HelveticaNowDisplay-ExtraBold.ttf`.
- **Calibração:** o mesmo texto escrito com a fonte em tamanhos conhecidos (40–180 px) e lido pelo mesmo leitor: caixa lida ≈ **0,97 × o tamanho da fonte**. Por isso as alturas de §3.1 já são, na prática, o tamanho em px.
- **Peso:** trechos reais lado a lado com o mesmo texto em ExtraBold (`legendas/peso_fonte.jpg`): **bate com a ExtraBold** em todos os tipos (base, destaque, gigante, gancho).
- **Espaçamento:** o texto dos vídeos é mais estreito que a fonte com espaçamento normal. Ajuste pela tinta das letras (altura e largura de cada trecho):

| Trecho | Tipo | Fonte | Espaçamento |
|---|---|---|---|
| "de produto" (ER 60) | LG1 | 61 px | −0,035 em |
| "começar" (MM 8.2) | LG1 | 59 px | −0,01 em |
| "com um podcast" (AC 9) | LG1 | 70 px | 0 |
| "das filhas" (KR 15.2) | LG1 | 54 px | +0,025 em (vídeo em baixa resolução) |
| "ninguém a comprar" (ER 64.6) | LG1 | 60 px | −0,03 em |
| "entra o" (HB 96) | LG1 | 81 px | −0,02 em |
| "workshop" (MM 51.6) | LG4 | 156 px | −0,045 em |
| "sabe" (HB 3.2) | LG3 grande | ~160 px | ≤ −0,1 em (medida menos precisa) |

**Tamanhos por tipo** (todos os blocos, fonte em px de uma tela 1080×1920, quartis):

| Tipo | Fonte (q1 – mediana – q3) |
|---|---|
| LG1/LG2 legenda base | 56 – **62** – 69 |
| LG3 destaque: palavras pequenas | 56 – **62** – 74 (o mesmo tamanho da legenda base) |
| LG3 destaque: palavra grande | 109 – **130** – 173 (até 6 linhas; mediana 3) |
| LG4 palavra/número gigante | 102 – **120** – 148 (máximo 346: "CEO") |
| LG5 título do gancho (dentro da caixa branca) | ~45 – **48** – 57 |

Leitura: a legenda base fica entre 55 e 70 px, com letras levemente juntas (≈ −0,02 em); quanto maior a palavra, mais juntas as letras (≈ −0,045 em nas gigantes).

### 3.7 Composição da legenda base: palavras maiores e menores (M)

Decisão da Amanda: a mistura de palavras grandes e pequenas **é a própria legenda base** (não um tipo à parte). Medido nos **169 blocos compostos** (de 943) dos 6 vídeos, linha a linha:

| Medida | Valor |
|---|---|
| Blocos compostos | 18% dos blocos; um a cada 0,8–4,4 s (mediana 1,8 s), em sequência nos momentos fortes |
| Tamanho do bloco composto | 3–6 palavras (mediana 4), 2–3 linhas |
| Linhas grandes por bloco | 1 (79%), 2 (19%), 3 (2%) |
| Palavras na linha grande | 1 (75%), 2 (21%: artigo/preposição + palavra — "a maioria", "de marketing?") |
| A linha grande tem palavra de conteúdo (não só ligação) | 89% |
| Onde fica a linha grande | no fim (50%), no meio (28%), no topo (22%) — quase sempre fecha o trecho |
| Grande ÷ pequena | 1,6 – **1,9** – 2,2× |
| Linhas pequenas | 1–2 palavras (77%), 3–4 (23%); quebradas pela largura, mais ou menos da largura da grande |
| Pequena ACIMA da grande | deslocada pra **esquerda** (84) > centro (44) > direita (37) |
| Pequena ABAIXO da grande | deslocada pra **direita** (45) > esquerda (25) > centro (22) |
| Vão vertical pequena ↔ grande | ~0 (mediana −0,01 em da grande; um quarto se sobrepõe até −0,14 em) |

**O que vira palavra grande não é mecânico:** número ou fim de frase aparecem em só 27% dos blocos compostos (contra 15% dos simples). É escolha editorial: a palavra-chave do trecho — conceito, número, nome, conclusão ("sabe", "tudo.", "bilionária", "700", "personalidade", "artificial").

**Teste do gerador** (`motor/legenda_composta.py`, mesmas palavras e mesma palavra grande dos originais): `legendas/composta_teste.jpg` — 16 blocos, original × gerado. A disposição bate; diferenças restantes: blocos com 2 palavras grandes ("inteiro" + "desesperado.") e erros de leitura do OCR nas palavras.

### 3.5 Efeito negativo — onde aparece (conferido em quadros ampliados)

Detecção: linhas de legenda com quase nenhum pixel branco (`< 12%`), 147 candidatos, cada um conferido ampliado; os falsos (texto de produto/print: "CALL HER DADDY", "818", "TEQUILA", "Gemini", manchete da CazéTV) foram descartados. Casos em fundo escuro não aparecem na detecção (o negativo fica branco). Somados os vistos nas folhas de prova.

| Vídeo | Trechos com efeito negativo (segundos — texto) |
|---|---|
| AC | 10.6–11.2 "é host do podcast" · 17.6 "de fãs" · 18.8–19.2 "daddy gang" · 20.8–21.0 "barbie" · 29.8–30.6 "seus olhos" · 30.8 "tá cedo" · 36.4–36.8 "mas calma" · 42.6 "de reels" · 43.6–44.4 "em 20 min de youtube?" · 50.8–51.8 "pensam sobre relacionamento" · 53.2–54.0 "ou dos seus convidados" · 54.4–54.6 "então para agora" · 56.6 "do que fazer" · 60.6 "que conectam" · 63.2–63.8 "como fazer isso?" · 77.6–78.2 "e não curioso é" · 83.2–84.0 "esse 80 20" · 86.2–89.0 "DADDY" |
| KR | 5.6–6.2 "de reality show" · 7.8 "multibilionário" · 9.0–10.4 "$200 milhões" · 23.0–23.8 "a bilionária" · 26.6 "do mundo" · 40.4–41.2 "de marketing?" · 44.8 "marca pessoal" · 48.2–48.4 "milionárias" · 50.6 "talento" · 54.8–55.0 "que você escolhe usar no caminho" · 60.2–61.0 "ferramenta" · 79.2–79.8 "uma marca sólida" · 81.2–82.4 "como usar IA no seu negócio" · 86.2–86.6 "CEO" |
| ER | 34.8–35.2 "pó de pérola" |
| HB | 100.8–101.2 "nele / você / assuntos" · 102.6–103.2 "tipo / essa / da" · 105.4 "a" · 107.4 "informar" · 108.2–109.8 "entreter / e mostrar / seu ponto / de vista" |
| KJ | 2.4–2.6 "vai conseguir ver tequila na sua frente" · 6.2–6.8 "jenner" · 7.4 "tequila" · 17.0 "super cool" · 31.4 "marketing" · 38.0 "conteúdo" · 47.8–49.2 "com personalidade" · 51.8 "de consciência" · 74.0–74.6 "criar conteúdo" · 77.6–78.0 "delivery system" · 81.6–85.8 "28/08 às 19 horas" · 89.0 "KENDALL" |
| MM | não medível (fundo preto na maior parte; o negativo fica branco) |

Leitura: AC e KR usam muito (≈18 e ≈14 trechos), KJ ≈12, HB ≈5, ER 1. Quase sempre em palavra-chave, número, nome (barbie, jenner, CEO, DADDY, KENDALL, $200 milhões, talento) ou bloco maior de 2–4 linhas; às vezes numa legenda base curta ("de reels", "do que fazer"). Muitas vezes só parte da frase muda de cor — é a inversão acompanhando o fundo, não uma escolha por letra.

## 4. Inserções (E)

| Tipo | Onde aparece |
|---|---|
| Foto/vídeo da pessoa citada tela cheia | todos, sobretudo KR e KJ |
| Prints: matéria, post de Instagram, perfil, story | todos (AC, HB, KJ, MM muito) |
| Tela de IA (ChatGPT, Perplexity, Claude) gravada no celular | AC, ER, HB, MM — sempre no trecho "como usar IA" |
| Gráfico/infográfico ("$1 BILLION" pizza) | HB |
| Colagem de várias imagens | ER, AC |
| Celular (mockup) entrando de lado | AC |

## 5. Estrutura (E)

| Parte | Padrão observado |
|---|---|
| Gancho (0–5 s) | fala começa no quadro 0; imagem do assunto + título; primeira troca de imagem em ~1–3 s |
| Apresentação | só ER tem "Eu sou Amanda Lourenço e falo sobre…" |
| Miolo | história contada com b-roll da pessoa, números em destaque |
| Virada | "o que isso tem a ver com você/seu negócio" → volta a Amanda limpa ou tela de IA |
| CTA | convite (playbook de IA, workshop, "é só comentar", data "28/08 às 19 horas") |

## 6. Cor e som

| Medida | AC | KR | ER | HB | KJ | MM |
|---|---|---|---|---|---|---|
| Brilho médio (M, 0–255) | 121 | 123 | 102 | 104 | 104 | 81 |
| Saturação média (M) | 8,2 | 15,4 | 13,2 | 7,8 | 11,4 | 8,3 |
| Volume integrado (M) | −14,1 LUFS | −14,2 | −14,6 | −14,4 | −14,1 | −14,2 |
| Silêncios > 0,25 s abaixo de −35 dB (M) | 0 | 0 | 0 | 0 | 0 | 0 |

Cor: original do celular, sem LUT. Som: volume final de −14 LUFS (o alvo do Instagram) e nenhum silêncio, nem nas pausas: indica uma trilha contínua baixa por baixo da voz (E, a confirmar). Transições: corte seco (nenhuma transição em vídeo vista nos quadros) (E).

## 7. Áudio e transições (M + E) — 2026-11-08

Material: `audio_transicoes/` (`audio.json`, `transicoes.json`, `espectros.jpg`, `transicoes_exemplos.jpg`).

| Medida | AC | KR | ER | HB | KJ | MM | Proposta |
|---|---|---|---|---|---|---|---|
| Volume final (M, LUFS) | −14,1 | −13,6 | −14,7 | −14,4 | −13,6 | −14,4 | **−14 LUFS** |
| Música por baixo da voz (E, espectrograma) | não identificada | não identificada | não identificada | não identificada | não identificada | não identificada | **opcional, sempre confirmada com a Amanda** |
| Som marcando a troca de imagem (M: % das trocas com ataque × 10% ao acaso) | 8% | 5% | 18% | 18% | 14% | 19% | **sem efeito sonoro por padrão** |
| Whoosh antes da troca (M: % das trocas × ao acaso) | 14 × 15% | 18 × 19% | 18 × 19% | 28 × 19% | 14 × 15% | 32 × 24% | |
| Trocas de imagem (M, quadro a quadro) | 63 | 94 | 39 | 94 | 76 | 45 | |
| Transição feita na edição (E, conferida nas folhas) | corte seco; final corta pro preto | corte seco; 2 flashes brancos | corte seco | corte seco; 1 flash claro | corte seco; 1 dissolve; final corta pro preto | corte seco | **corte seco; flash branco opcional (1–2); final preto opcional; sem dissolve** |

Como foi medido: música — energia nos vãos entre palavras, graves (40–120 Hz) e periodicidade de batida; a fala é tão contínua (quase sem vãos) que não dá pra afirmar que não tem trilha baixinha. Efeitos sonoros — ataque e ruído agudo crescente nos 0,3 s antes de cada troca, comparados com 300 momentos ao acaso: igual ao acaso, então não há som marcando as trocas. Transições — diferença entre quadros vizinhos em todas as trocas; as 140 que duraram 3+ quadros foram conferidas uma a uma em folhas: quase todas eram corte seco com movimento da própria filmagem; transições feitas na edição estão em `transicoes_exemplos.jpg`.
