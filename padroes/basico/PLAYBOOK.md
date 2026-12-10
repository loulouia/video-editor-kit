# Playbook de edição — Padrão Básico

**Status:** em criação (2026-11-13) — trazido do `video-editor-kit` (v1.3, validado lá pela Amanda) e adaptado às regras do editor local. Valores lidos pelo motor: `padrao.json`. Histórico: `CHANGELOG.md`.

| Etapa | Estado |
|---|---|
| Trazer fontes, `padrao.json`, PLAYBOOK e CHANGELOG do kit | feito (2026-11-13) |
| Adaptar às regras do local (margens laterais do editor, capa, filtros, opcionais nas Escolhas) | feito (2026-11-13) |
| Motor: legenda palavra por palavra em blocos, 3 estilos, glow, sobreposição leve do queixo, última palavra 0,4 s, corte e sincronia pelo tom — ligados só por chaves deste `padrao.json` | feito (2026-11-13); amanda, topo-livre e amanda-dinamico conferidos: saem idênticos |
| Teste com trechos do C0290 nos 3 estilos (cópia, sem mexer no projeto) | feito (2026-11-13) |
| Primeiro storyboard com um bruto, aprovado pela Amanda | pendente |

**O que muda em relação ao kit (regras do editor local, que valem pra todo padrão):** as margens de legenda e título são as da área segura do editor, universais pra todo padrão (`config.AREA_SEGURA`, medidas nos prints do Instagram em 2026-11-14: o texto fica entre 8,4% e 83,7% da largura do coração pra baixo (91,6% acima do coração), de 12% a 88,2% da altura); nenhum padrão muda essas margens. Mídias em tela cheia ficam entre 9% e 91% da largura. Estilo da legenda e glow são escolhidos na aba **Escolhas**. O "Movimento do texto" das Escolhas vale pro título; a legenda tem o movimento próprio deste padrão (palavra por palavra saindo do desfocado). No projeto do CapCut, a legenda sai sem o palavra por palavra.

Tela: 1080×1920, 30 fps. Coordenadas em % da altura/largura da tela.

## 0. Regra de ouro: nada cobre o rosto

Legendas, título e qualquer elemento de texto **nunca ficam em cima do rosto** da pessoa que fala.

| Regra | Valor |
|---|---|
| Como | rosto mapeado ao longo do vídeo (`motor/rosto.py`, a partir do **recorte completo** da pessoa; o modo rápido só serve pro storyboard e erra em selfie de perto). Mede o rosto inteiro até o queixo, também em selfie de perto, sem se confundir com a mão encostada no rosto. Cada elemento fica abaixo do queixo, com folga de 2% da altura |
| Posição padrão da legenda | ~65% da altura — só vale quando o rosto está acima dessa linha |
| Sobreposição leve (só a legenda) | se o bloco não couber entre o queixo e a margem de baixo, ele pode subir e cobrir **até 6% da altura do rosto acima do queixo** (só a pontinha do queixo). Base medida no vídeo da Mari (IMG_4802): da boca ao queixo há 12–15% da altura do rosto, então 6% fica sempre longe da boca. Decisão da Amanda: manter as 3 linhas com uma sobreposição leve antes de dividir |
| Se nem assim couber | a legenda é dividida em menos linhas (§0.1); o card vira tela cheia. A boca e os olhos nunca são cobertos |
| Limites da tela | a área segura universal do editor (§0.1): o texto fica entre 8,4% e 83,7% da largura do coração pra baixo (91,6% acima do coração), de 12% a 88,2% da altura |

## 0.1 Área segura do Instagram (margens)

Legendas, título, cards e logo **nunca** passam da área segura. Valem as margens universais do editor (`config.AREA_SEGURA`), iguais pra todo padrão.

| Margem | Valor (1080×1920) | De onde vem |
|---|---|---|
| Em cima | **13%** (~250 px) | este padrão (Amanda, 2026-11-12, no kit) |
| Embaixo | **22%** (legenda até 78%, terminando 2,5% acima) | este padrão + folga do editor |
| Texto, esquerda | **8,4%** (91 px) | editor local, medido no Instagram (no kit era 11%) |
| Texto, direita | até **83,7%** (904 px) do coração pra baixo; **91,6%** acima | editor local, coluna de ícones medida (no kit era 89%) |
| Mídia em tela cheia | **9% a 91%** | editor local |

| Regra | Valor |
|---|---|
| Legendas | o bloco fica dentro da área, centralizado pelo desenho real das letras (o itálico pende pra direita) no espaço do editor (8,4% a 83,7%). Linha larga demais: **primeiro o destaque daquela linha diminui** (até 1,4×); se não bastar, **a linha quebra em duas** |
| Sem espaço entre o queixo e a margem de baixo | primeiro a **sobreposição leve** do queixo (§0); se ainda faltar, o bloco é **dividido em menos linhas** (2, depois 1), cada pedaço no tempo da sua fala, com o mesmo tamanho de letra (decisão da Amanda). Só se nem 1 linha couber, a letra encolhe (até 70%) e o motor avisa |
| Cards (imagem/vídeo em quadro) | dentro da área; se não couber entre o rosto e a margem de baixo, **vira tela cheia** automaticamente. Mídia vertical (9:16) ocupa a tela inteira; as outras (capa de livro, print, foto) ficam **no alto da área segura, inteiras, sobre fundo preto**, e a legenda vai **embaixo**, nunca por cima do texto da imagem |
| Mídia em tela cheia | **permitida** (é fundo); só o texto por cima respeita a área |
| Logo (se a marca usar) | canto superior direito, a 14% do topo e 12% da direita (fora do nome do perfil e da faixa dos botões) |
| Gravação | selfie muito de perto deixa pouco espaço abaixo do queixo (no IMG_4802 o queixo chega a ~60% da altura): os blocos ficam mais curtos. Orientação pra quem grava: câmera um pouco mais longe, rosto na metade de cima da tela |
| Fonte das medidas | a Meta não publica margens oficiais pra post orgânico; valores de guias de criadores. Pra **anúncio**, o guia da Meta pede 14% / 35% / 6% (mais rígido) |

## 1. Identidade visual

| Elemento | Regra |
|---|---|
| Fonte das legendas | **Instrument Serif Italic** (`fontes/InstrumentSerif-Italic.ttf`), livre (SIL OFL, `fontes/OFL-InstrumentSerif.txt`) |
| Fonte de apoio | Instrument Serif Regular (`fontes/InstrumentSerif-Regular.ttf`), pra cards e títulos quando necessário |
| Cor do texto | Branco (#FFFFFF) |
| Glow (opcional) | brilho branco leve em volta das letras da legenda. **Desligado por padrão**; é um opcional da aba **Escolhas** ("Glow na legenda", `padrao.json` → `opcionais_escolha`) e grava `projeto.json` → `"glow": true`. Fica junto com a sombra suave (a sombra garante a leitura em fundo claro) |
| Logo | **Opcional** — não tem logo fixo por padrão. Se a marca do cliente tiver logo, canto superior direito dentro da área segura (14% do topo, 12% da direita), ~13% da largura |
| Título de abertura | **Opcional** — se usado, serif italic, centralizado a ~35% da altura, com sombra suave |

### 1.1 Cor e iluminação

Sem grading por padrão. O vídeo mantém as cores originais da gravação, a menos que a marca do cliente tenha LUT definida (`marcas/<marca>/cor/*.cube`).

Se o cliente tiver LUT:
1. Aplicar no A-roll, **antes do recorte**
2. Inserções mantêm cores originais
3. Mostrar comparação lado a lado antes de aplicar

## 2. Ritmo e cortes

| Regra | Valor |
|---|---|
| Corte de pausas e respiros | **todo trecho sem voz com 0,2 s ou mais** (silêncio, respiro, ruído) é cortado, ficando ~0,16 s entre as falas (pedido da Amanda, 2026-11-12). O detector (`motor/voz_tom.py`) decide pelo **tom** (vibração das cordas vocais), não pelo volume: com o celular perto da boca, o respiro é tão alto quanto a fala. Fala = som com tom + 0,06 s antes e 0,10 s depois pras consoantes sem tom ("s", "f", "ch") |
| Pausas intencionais | só quando pedidas/aprovadas: o trecho vai em `projeto.json` → `cortes_config.manter` |
| Conferência | depois do corte, o vídeo cortado é transcrito de novo e comparado palavra por palavra com o original: nenhuma palavra pode sumir |
| Aceleração | **Nenhuma por padrão (1,0×).** Opcional: o Claude oferece no início da edição; se o usuário quiser, de **1,05× a 1,15×**, mirando ~3,5 palavras/s. No modo direto ao resultado, não acelera |
| Como cortar | `motor/cortar_pausas.py` (detector de fala pelo tom), **não** pelos tempos da transcrição (o Whisper erra até ~1 s). A folga das consoantes protege o começo e o fim das palavras |
| Ordem | 1) transcrever o bruto, 2) cortar pausas e respiros (`cortar_pausas.py`, no lugar dos cortes propostos à mão), 3) acelerar (só se pediu), 4) gerar o A-roll (`cortes.py`), 5) transcrever o A-roll e `respiros.py --aplicar` (regra do editor, limite `ritmo.pausa_corte_s` = 0,2 s) com a conferência retranscrevendo, 6) **sincronizar** (`sincronizar.py`, depois do respiros), 7) legendas (`legendas.py`, a divisão única `legendas_texto.dividir`, com os blocos e destaques da opção escolhida) e inserções na timeline final |

### 2.1 Zoom (jump cut)

Alternância sutil entre o enquadramento original e um zoom suave pra dar ritmo aos cortes.

| Regra | Valor |
|---|---|
| Escala do zoom | 1,08× (8% de aproximação) |
| Origem | centro horizontal, 38% da altura (na região do peito/rosto) |
| Quando aplicar | nos jump cuts — a cada corte (pausa ou respiro), alternar entre enquadramento original e zoom |
| Duração | instantâneo no corte (sem transição animada) |

## 3. Legendas

Referência visual: vídeo de referência enviado pela Amanda em 2026-11-12 (blocos de texto serifado em itálico, empilhados, com uma linha grande no meio). Medidas abaixo tiradas dele, convertidas pra 1080×1920. Diferença intencional: a referência alterna com uma fonte sem serifa nas frases comuns; aqui **tudo é na serifada**.

| Regra | Valor |
|---|---|
| Fonte | **Instrument Serif Italic** (a mesma da referência), letras juntas (espaçamento −3%) |
| Cor | branca (#FFFFFF), sombra suave `0 2px 10px rgba(0,0,0,.45)`; glow opcional (§1) |
| Tamanho do texto normal | **84 px** (altura do "x" ≈ 43 px). Era 99 px (o "x" ≈ 51 px, medido na referência do kit); a Amanda diminuiu 15% em 2026-11-14 |
| Posição | centro do bloco a ~65% da altura, na altura do peito; texto entre 8,4% e 83,7% da largura (área do editor), centralizado pelo desenho das letras; nunca sobre o rosto (§0) nem fora da área segura (§0.1) |
| Bloco | **até 3 linhas, no máximo 3 palavras por linha**. Formato típico da referência: linha pequena / **linha grande** / linha pequena ("marca grande / **não tem** / um segredo.") |
| Espaço entre as linhas | **quase encostadas, encaixadas letra por letra**: cada linha desce até o desenho das letras quase tocar o da linha de cima (folga ~6 px), coluna por coluna. As palavras pequenas encaixam no vão das letras baixas da palavra grande; só um acento, o pingo do i ou a haste do t no caminho seguram a linha naquele ponto. Mínimo: da base de uma linha até o topo do "x" da seguinte, 0,65 × a altura do "x" do texto normal (as perninhas de "g", "p" quase tocam a linha de baixo). Medido pelo contorno real das letras, não pela caixa da fonte. **Nunca se sobrepõem:** números e letras altas (1, d, l, t) da linha de baixo ficam sempre abaixo das perninhas da linha de cima |
| Espaço entre palavras | 0,2 × o tamanho de cada palavra (entre palavras grandes, o espaço é grande também) |
| Aparecimento | **palavra por palavra**: cada palavra aparece no instante em que é falada, **saindo do desfocado** (0,25 s), e as anteriores **continuam na tela** até completar o bloco; aí o bloco desfoca e some (0,18 s) e entra o próximo. As palavras já nascem na posição final |
| Sincronia | a palavra aparece **junto com a voz, nunca antes**: `motor/sincronizar.py` usa o mesmo detector de fala (pelo tom). Palavra perto de um início de voz começa exatamente nele; na fala corrida, atrasa pelo erro médio medido no vídeo; e a palavra **nunca** entra num trecho sem voz (silêncio/respiro) |
| Última palavra do bloco | fica **até 0,4 s nítida** antes do bloco sair (fala rápida fazia ela piscar 0,1 s), mas **o bloco seguinte nunca espera mais que 0,08 s** (`config.LEGENDA_ATRASO_MAX`; Amanda, 2026-11-29: "a palavra criada aparece na tela depois de eu já ter falado"): a legenda nunca adianta nem atrasa a fala |
| Linha larga demais | primeiro o destaque daquela linha diminui (até 1,4×); se não bastar, a linha quebra em duas; só uma palavra sozinha larga demais encolhe (§0.1) |
| Quebras | fim de frase troca o bloco; vírgula fecha a linha; palavra de ligação (de, que, a, o...) nunca fica no fim da linha nem do bloco |
| Fim extra | o bloco permanece 0,3 s depois da última palavra |
| Grafia | pelo glossário da marca (`marcas/<marca>/glossario.md`) |

### 3.0a Estilo da legenda (escolhido por vídeo)

| Estilo | Como é |
|---|---|
| **Blocos com 3 linhas** (padrão) | o descrito acima: até 3 linhas por bloco, com a palavra de destaque grande no meio, palavra por palavra |
| **Blocos com 2 linhas** | igual, com **no máximo 2 linhas** por bloco (até 3 palavras por linha), palavra por palavra |
| **Simples** | **1 linha por vez, até 3 palavras**, que aparece **inteira de uma vez** (saindo do desfocado) quando a primeira palavra é falada; tudo o mais igual (fonte, tamanho, desfoque, sincronia, destaques, área segura). O destaque "sozinho" ocupa a tela só com ele; nas outras vezes divide a linha. Fala muito rápida: as palavras são redistribuídas entre a linha e a vizinha pra nenhuma linha piscar na tela (menos de 0,35 s); só em último caso, quando uma palavra sumiria (menos de 0,2 s), a linha leva 4 palavras |

Escolhido na aba **Escolhas** (pergunta "Estilo da legenda", só aparece neste padrão); no direto ao resultado vale **blocos com 3 linhas**. Fica em `projeto.json` → `"legenda_estilo"` (`blocos3`, `blocos2`, `simples`). O estilo é deste padrão: nenhum outro padrão oferece estas variações. Valores em `padrao.json` → `legenda.variacoes`.

### 3.0 Palavras de destaque (dentro da legenda)

| Regra | Valor |
|---|---|
| O que é | **1 ou 2 palavras** em tamanho **~1,94× maior** (163 px com o texto de 84 px; altura do "x" ≈ 84 px), mesma fonte e cor. Duas palavras quando formam expressão: "**não tem**", "**de volume**", "**das mamas**", "**sem nada**" |
| Frequência | **pelo menos um a cada 4 s** (o motor avisa se passar disso); de preferência não mais que um a cada ~2,5 s |
| Qual palavra | a que carrega o sentido: números, nomes, o conceito do trecho, a conclusão da frase. Nunca palavra vazia ("isso", "muito", "vamos") nem de ligação |
| Sozinho numa linha | **alterna**: um destaque ocupa uma linha só dele (a linha grande do bloco), o seguinte divide a linha com outras palavras, e assim por diante. Quando ficar sozinho deixaria um pedaço solto, ele divide a linha dessa vez e o próximo fica sozinho. Destaque de 2 palavras nunca é separado |
| Como é feito | `motor/legendas.py` (no basico, `motor/legendas_blocos.py`) propõe blocos e destaques automaticamente; o Claude **revisa no plano**, escolhe os destaques de sentido e roda `legendas.py --destaques ...`, que monta as linhas em volta deles. No `edicao.json`, cada legenda leva `{"linhas", "destaques", "sozinha"}` |

### 3.1 Palavras-chave em destaque (opcional)

Só quando o cliente pedir. Palavra ou trecho curto em tamanho maior, centralizado, com entrada em fade+subida e saída em fade. **Escritas como foram faladas, igual à legenda, nunca em maiúsculas** (`palavras_chave.caixa` "normal"; a escolha dela nos Detalhes da fonte vale por cima). **Nunca junto com a legenda:** enquanto a palavra grande está na tela, a legenda some (2026-11-29).

## 4. Inserções (b-roll e imagens)

Se o cliente colocar imagens em `insercoes/<nome-do-bruto>/`, elas entram no momento da fala a que se referem:

| Regra | Valor |
|---|---|
| Como entra | **card** abaixo do rosto, dentro da área segura (§0.1), com a legenda logo acima |
| Não cabe como card | vira **tela cheia** automaticamente: mídia vertical (9:16) ocupa a tela inteira; capa, print ou foto ficam **no alto da área segura (12%–55% da altura, 9%–91% da largura), inteiras, sobre fundo preto**, com a legenda **embaixo**, nunca por cima do texto da imagem |
| Duração | o trecho da fala (2–4 s, em geral) |
| Transição | corte seco (sem efeito) |
| Legenda durante inserção | continua aparecendo, palavra por palavra |

## 5. Cards e telas de texto (opcional)

Desligados por padrão. Se o cliente pedir:

| Regra | Valor |
|---|---|
| Estilo | fundo semi-transparente com bordas arredondadas (raio 16 px) |
| Posição | ~47% da altura |
| Largura | 82% da tela, sempre dentro da área segura lateral (§0.1) |
| Sombra | `0 12px 40px rgba(0,0,0,.25)` |
| Fonte | Instrument Serif Regular |

## 6. Áudio

| Regra | Valor |
|---|---|
| Música de fundo | **Opcional** — só com aprovação. Volume baixo (~15–20% do volume da voz), fade in/out suaves |
| Efeitos sonoros | **Opcional** — whoosh sutil nos cortes de cena, pop nos destaques. Só com aprovação |
| Normalização / tratamento da voz | **pendente** — decisão da Amanda (CLAUDE.md, "Tratamento de áudio"). Até lá o áudio sai original |
| Status | o motor ainda não mixa música nem efeitos (CLAUDE.md, biblioteca `_audio/`) |

## 7. Resumo: o que o padrão básico faz por padrão

| Recurso | Estado |
|---|---|
| Legendas palavra por palavra (Instrument Serif Italic, até 3 linhas × 3 palavras, linhas quase encostadas) | **Ligado** (estilo blocos com 3 linhas) |
| Estilo blocos com 2 linhas | Opcional, por vídeo |
| Estilo de legenda simples (1 linha inteira por vez, até 3 palavras) | Opcional, por vídeo |
| Palavras de destaque na legenda (1–2 palavras, 1 a cada 4 s, alternando sozinha) | **Ligado** |
| Aceleração | Opcional (padrão: sem aceleração) |
| Glow na legenda | Opcional |
| Corte de pausas e respiros ≥ 0,2 s (detector pelo tom) + conferência por retranscrição | **Ligado** |
| Sincronia: palavra entra junto com a voz | **Ligado** |
| Área segura (13% / 22% deste padrão; laterais do editor) | **Ligado** |
| Card que não cabe vira tela cheia | **Ligado** |
| Zoom alternado nos jump cuts | **Ligado** |
| Detecção de rosto (legenda nunca sobre o rosto; menos linhas quando falta espaço) | **Ligado** |
| Título de abertura | Opcional |
| Logo | Opcional |
| Palavras-chave em destaque | Opcional |
| Cards de texto | Opcional |
| Fundo mesclado | Desligado |
| Texto atrás da pessoa | Desligado |
| Efeito negativo | Desligado |
| Música de fundo | Opcional |
| Efeitos sonoros | Opcional |
