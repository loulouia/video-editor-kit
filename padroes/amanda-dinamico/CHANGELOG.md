# Histórico do padrão amanda-dinamico

## 2026-11-29 — estilo pronto (Amanda: "os estilos Amanda e Elegante já estão prontos"; "Pode mexer no Amanda")
- `status` "em criação" → "pronto": o cartão da aba Escolhas deixa de mostrar "em criação" (pra ela e pras clientes). Nada muda nos vídeos.

## 2026-11-21 — Topo centrado (Amanda: "quando escolho 'topo', não fica centralizado o elemento da mídia!"; "Sim, centralize")
- Topo (L09) com um print só: a caixa foi de 25–92% pra **16,5–83,5%** da largura (mesma largura e altura, agora no centro da tela). A medida antiga vinha de uma referência e puxava a foto pra direita. Os jeitos universais (`motor/layouts_universais.json`) mudaram igual.

## 2026-11-17 — jeitos de mostrar e celular no centro (Amanda)
- Aba Mídias: "Na sua frente" (L19) saiu da lista de jeitos de mostrar (o layout continua pros vídeos antigos e aparece só onde já é usado); "Print no alto" (L09) virou **Topo** e "Foto embaixo de você" (L15) virou **Embaixo**.
- Celular entrando (L08): no centro da tela, 3% à direita pra não tocar o rosto (caixa 29,9, 25,5, 76,1, 74,5 = 70% do tamanho de antes: primeiro metade, depois +40%; antes 34, 1, 100, 71, à direita, cortado na borda). Moldura e cantos proporcionais (`moldura_pct` 1,1, `raio_pct` 6,3) e o print inteiro dentro da tela do celular.
- Thumbnail do YouTube que cairia no celular e foto mandada num momento sem imagem no Ajuste fino agora vão pro **Embaixo** (L15), não mais pro L19.

## 2026-11-14 — área segura universal (regra do editor)
- As margens de legenda e título deixaram de ser do padrão: valem as do editor (`config.AREA_SEGURA`), medidas nos prints do Instagram da Amanda (topo 12%, esquerda 8,4%, direita 83,7% do coração pra baixo e 91,6% acima, coração a 50,7%, texto até 88,2% da altura). O `tela` do padrão ficou só com a folga do rosto.

## 2026-11-12 — legenda simples com no máximo 3 palavras

- O PLAYBOOK dizia "bloco simples = 1–3 palavras, uma linha", mas o número não estava no `padrao.json`, e o motor usava o limite de fábrica (30 letras, 2 linhas): saíam blocos de 4–5 palavras. Agora `legenda.palavras_max: 3`, `linhas_max: 1`, `caracteres_por_linha: 24`, e o motor divide sozinho o que passar (`motor/legenda_divide.py`).
- Também no motor (vale pra todo padrão): legenda desvia das imagens além do rosto, imagem abaixo do rosto deixa lugar pra legenda, legenda termina com folga acima da margem de baixo, foto com formato muito diferente do cartão entra inteira, respiros achados pelo som.

## 2026-11-11 — área segura do celular

- A área segura do celular passou a ser regra do editor, pra todo padrão (`config.AREA_SEGURA`: legenda, palavras grandes e título entre 110 e 850 px). Este padrão não define mais esses valores.

## 2026-11-11 — nome do L15

- O nome que aparece pra ela do L15 ficou só "Fotos embaixo de você" (era "Fotos embaixo de você: uma por vez (no nome) ou logos juntos com animação leve"). A regra de como entram as fotos continua igual.

## 2026-11-11 — jeito de mostrar na aba Mídias

- `estilos_painel`: os estilos que ela pode trocar em cada lugar da aba Mídias (só você falando/lo-fi, b-roll, na sua frente, celular, print no alto, foto embaixo de você, cartão no fundo preto, tela verde). Telas divididas criadas como L21 (com fade no meio) e L22 (com ela recortada por cima), **a definir**: em `layouts_pendentes`, sem camadas; no painel aparecem como "em breve" e não podem ser escolhidas até a Amanda definir as especificações.

## 2026-11-11 — thumbnail do YouTube inteira

- Thumbnail de vídeo do YouTube nunca é cortada (Amanda): entra inteira em qualquer layout; no celular entrando na tela (L08) vira L19, print ou vídeo à frente dela, com cantos e sombra. `padrao.json` → `thumbnail_youtube`.

## 2026-11-10 — filtros

- `padrao.json` → `filtros`: Original, Corrigir lavado (só em vídeo lavado), Quente, Frio, Vívido, Suave, Cinema, Vintage, Preto e branco. A etapa de cor virou a escolha de filtro na aba Escolhas (decisão da Amanda), com a miniatura do vídeo dela em cada um (`motor/filtros.py`).

## 2026-11-10 — v0.8: efeitos sonoros

- `padrao.json` → `audio.efeitos_sonoros`: gatilhos (final preto e zoom forte → impacto; flash → flash; print de conversa → notificação; número grande → pop; celular → swipe; entrada de mídia depois de ~4 s só falando → whoosh; temas da fala → dinheiro, relógio, vidro), volume abaixo da voz por gatilho, 1 a cada 5 s no máximo e 8 por minuto, prioridade quando dois disputam. Só com o opcional marcado na aba Plano. Motor: `motor/efeitos_sonoros.py` + mixagem no `montar_layouts.py`; storyboard com 🔊 por cartão.

## 2026-11-10 — capa do post

- `padrao.json` → `capa`: título no meio da tela, fonte "Classic" do Instagram (Instagram Sans, das fontes instaladas), menor, caixa arredondada por linha branca ou preta (ela escolhe a cor e a foto na aba Entrega), zona 4:5 do perfil e folga do rosto. Usado pelo `motor/post.py` na entrega.

## 2026-11-10 — v0.8 (em criação): tela verde

- Decisão da Amanda: os 7 layouts com ela recortada (L02, L03, L04, L05, L06, L10, L18) eram todos "ela sem fundo na frente de uma mídia". Viraram **um só, o L20 "Tela verde: você recortada na frente da imagem"**: ela do topo da cabeça à base do recorte com **40% da altura da tela**, numa das **9 posições** (topo/meio/base × esquerda/meio/direita), que o plano propõe por trecho. Quando ela aparece de corpo inteiro no vídeo, o recorte é **cortado da cintura/peito pra cima** (topo da cabeça + 1,8 × altura do rosto, `corte_cabecas` no `padrao.json`) e essa parte é que ocupa os 40%.
- Mídia atrás: vertical em tela cheia; outro formato cortado pra encher a tela, ou inteiro sobre fundo preto (`"ajuste": "conter"`) no espaço livre do lado oposto a ela.
- Continua **só com pedido** (opcional "Tela verde" na aba Plano). Sem pedido, nenhum recorte.
- Motor (`montar_layouts.py`): modo tela verde na camada `recorte` (`altura_pct`, `posicao`, medido pela silhueta do próprio recorte), mídia `livre_do_recorte`, legenda por posição e aviso quando ela fica na frente de um rosto da mídia. Testado com as 9 posições e com mídia 16:9 inteira.
- Os 7 layouts antigos saíram do `padrao.json`; as linhas deles no PLAYBOOK ficam marcadas "removido na v0.8", e as folhas de prova e a análise continuam guardadas. Nenhum vídeo entregue usou esses layouts.

## 2026-11-09 — v0.7 (em criação): correções do teste dos layouts

- Pedido da Amanda depois do vídeo teste: o recorte pegou outra pessoa da imagem de fundo. Novo `motor/recorte_pessoa.py` (vale pra todo padrão, roda depois do `rosto.py`): no Mac, o Apple Vision separa cada pessoa (mesmo sobrepostas) e fica só a que tem o rosto dela; no Windows, fica a mancha do recorte com o rosto dela. Testado no vídeo com duas pessoas: a outra sai em todos os quadros; sobra às vezes a ponta da mão dela quando encosta no cabelo.
- Ruído de fundo: medido — o bruto é limpo nas pausas (−55 a −76 dB); o ruído do vídeo teste era a faixa sintética que entrou como "música" de teste. Nenhum filtro de ruído adicionado; conferir no primeiro teste com um bruto de verdade.
- Silêncios, frase repetida e poucos jump cuts: o teste pulou a etapa de cortes (usou o bruto direto). No vídeo real, `cortes.py` corta e os jump cuts entram nos cortes.

## 2026-11-08 — v0.7 (em criação): motor

- Layouts no motor: `motor/montar_layouts.py` (vídeo, camadas de cada layout, recorte posicionado pelo rosto, jump cuts, música e −14 LUFS) e `motor/gerar_layouts.py` (legenda composta palavra por palavra, etiquetas, flash branco, final preto). `gerar.py`, `compor_camadas.py` e `storyboard.py` passam pra eles só quando o padrão tem layouts — `amanda` e `topo-livre` seguem iguais.
- `padrao.json`: `camadas` e `legenda_centro` em cada layout, `tela`, `textos`, sombra da legenda, `ritmo.jump_cut_zoom` (1,1×), detalhes de música, flash e final preto. Valores não medidos marcados pra confirmar no primeiro teste.
- `legenda_composta.py`: bloco simples (só palavras pequenas) fica numa linha até 82% da largura (antes quebrava em 30%); blocos compostos não mudam.
- Prova: os 22 layouts num vídeo de teste de 60 s (fora da pasta de projetos).

## 2026-11-08 — v0.6 (em criação): áudio e transições

- Medido nos 6 vídeos (`analise/analise.md` §7, provas em `analise/audio_transicoes/`): volume −13,6 a −14,7 LUFS; nenhum som marcando as trocas de imagem; 140 trocas de 3+ quadros conferidas uma a uma — quase todas corte seco com movimento da filmagem; transições de edição: 3 flashes brancos/claros, 1 dissolve, 2 finais no preto. Música não dá pra medir (fala contínua).
- Decidido (PLAYBOOK §5): −14 LUFS; **música opcional e sempre confirmada com a Amanda** (decisão dela); sem efeitos sonoros por padrão; corte seco sempre; flash branco opcional (1–2 por vídeo); final preto opcional; dissolve não entra. `padrao.json` → `audio`, `transicoes`, `recursos`. O motor ainda não tem música, flash nem final preto.

## 2026-11-08 — v0.5 (em criação): ritmo

- Ritmo medido nos 6 vídeos (`analise/analise.md` §1: palavras/s, pausas, trocas de layout e de imagem, tempo em base, jump cuts, zoom, P&B) e **decidido pela Amanda** (aceitou a coluna Proposta): ~3,9 palavras/s; aceleração por bruto entre 1,10× e 1,20×; corta silêncio > 0,3 s (até 2 pausas de efeito); começa falando; troca de imagem ~2 s (máx. 6 s); base no máx. ~30% e até 7 s seguidos; jump cut a cada ~3 s; zoom forte 1–2 por vídeo (~1,2×); P&B opcional. PLAYBOOK §4, `padrao.json` → `ritmo` e `aceleracao` (o motor ainda não lê `ritmo`).

## 2026-10-28 — v0.4 (em criação): medidas dos layouts

- **Aprovado pela Amanda (2026-11-08):** medidas dos 22 layouts (`analise/layouts/medidas/prova_medidas_*.jpg`).

- Posição e tamanho de cada placeholder e do recorte da Amanda nos 22 layouts (B1–B4, L01–L18), medidos sobre quadros reais com grade de 5% e conferidos desenhados por cima (`analise/layouts/medidas/`). Valores no `padrao.json` (`layouts` → `medidas`) e no PLAYBOOK §2.3. A medição automática (recorte com `hyperframes remove-background`) foi testada e descartada: pegava outras pessoas do b-roll e não acha cards sobre fundos variados.

## 2026-10-27 — v0.3 (em criação): estrutura da legenda base

- **Aprovado pela Amanda (2026-10-28):** blocos compostos gerados pelo `motor/legenda_composta.py` (`analise/legendas/composta_teste.jpg`).

- 4ª revisão da Amanda: **uma distância padrão** entre linhas — da linha de base da de cima ao topo das minúsculas da de baixo = 0,15 × pequena; letras altas, acentos e pernas ficam ao lado (pedido: padronizar; "não"/"sabe", "tá"/"desesperado.", "nem é"/"tão sexy"/"assim" estavam longe).

- 3ª revisão da Amanda: pequenas **por dentro** do desenho da grande quando cabem legíveis — em cima, no vão depois da 1ª letra alta/acento ("tá" à direita do "d", "nem é" à direita do til); embaixo, ao lado da perna ("assim" à esquerda do "y"); se não cabe, padrão (hailey 52.6 e 3.2 inalterados). "55 mi" grande na mesma linha; "$12 bilhões" é outro bloco. Corrigido: hailey 3.2 tinha mudado sem pedido (voltou o degrau do grupo novo pelo fim; alinhamento pela 1ª palavra de conteúdo).

- 2ª revisão da Amanda: frases em lugares diferentes da tela são **blocos separados** (hailey 40.4); pequena antes da grande alinha com o fim da **primeira palavra** da linha grande ("nem é" no "ã" de "tão sexy"); "tá" vai pra **esquerda**, encaixando no "d" de "desesperado.". No motor: grupo novo faz o degrau pelo fim da grande; a pequena escolhe o lado que encaixa melhor (ou "<" marcado no plano quando empata); cada linha desvia de todas as já colocadas.

- Revisão da Amanda nos blocos gerados (7 reprovados): o bloco pode ter **2 grupos de frase**; existem **3 tamanhos** (pequena, média ~1,45×, grande ~2,1×); pequenas **alinhadas pela direita** com a grande/média do grupo; grandes/médias em **escadinha pra direita**; **encaixe pelo desenho das letras** ("r" no vão do "d", "assim" ao lado da perna do "y"), sem subir acima da linha de base da linha de cima; "nem é" não pode encostar em "sexy". `motor/legenda_composta.py` reescrito com essas regras (entrada por grupos e níveis). Testes com as palavras certas da fala (o "não" que faltava era erro do leitor).

- Decisão da Amanda: a mistura de palavras maiores e menores **é a legenda base** — não um tipo separado. Medida nos 169 blocos compostos (`analise.md` §3.7): 18% dos blocos; 1 palavra grande (~2× a pequena) que fecha o trecho; pequenas de cima ancoradas à esquerda, de baixo à direita; linhas coladas; quebra pela largura. A escolha da palavra grande é editorial (número/fim de frase explicam só 27%), então é sugerida no plano.
- Novo `motor/legenda_composta.py`: gera o bloco composto com essas regras. Testado contra 16 blocos reais (`analise/legendas/composta_teste.jpg`); corrigidos no teste: quebra por largura (não por nº de palavras), linhas equilibradas, artigo/preposição sem ficar sozinho, respiro entre pequenas. Ainda não ligado ao `gerar.py`.
- Decisões da Amanda: **itálico** e **efeito negativo** são efeitos de fonte; **máquina de escrever** é animação de fonte — todos opcionais, só na palavra/frase que ela escolher. Contorno entra junto como efeito de fonte opcional.

## 2026-10-27 — v0.2 (em criação): mapa das legendas

- Legendas mapeadas com `motor/legendas_ref.py` (novo): 5 quadros/s de cada vídeo, texto lido com posição e altura, separado em legenda × texto das imagens pela transcrição; 943 blocos. Folhas de prova de todos os blocos em `analise/legendas/` (conferidas uma a uma), exemplos ampliados em `analise/legendas/estilos.jpg`.
- Estrutura: 6 tipos (LG1 base, LG2 base em 2 linhas, LG3 destaque com hierarquia, LG4 palavra/número gigante, LG5 título do gancho, LG6 palavra do CTA) e 6 variações (itálico, transparência, contorno, texto preto, máquina de escrever, nome da pessoa). A posição da legenda base depende do layout.
- Correção da Amanda: o que eu tinha chamado de "transparência" (V2) e "texto preto em fundo claro" (V4) é o **efeito negativo** — as letras invertem as cores do vídeo atrás. Mapeado em todos os vídeos (`analise.md` §3.5: 147 candidatos conferidos ampliados; ≈50 trechos em AC, KR, KJ, HB, ER). Sem regra fixa; normalmente em palavras-chave e textos maiores.
- **Efeito negativo virou opção de configuração da legenda** (decisão da Amanda): `motor/gerar.py` aceita `edicao.json` → `"legendas_negativo": [índices]` (mesmo `mix-blend-mode: difference` das palavras-chave), ligado pelo `recursos.efeito_negativo` do padrão. Vale para qualquer padrão que tenha o recurso.
- Fonte: Helvetica Now Display **ExtraBold** (`fontes/`, enviada pela Amanda). Calibração do leitor com a fonte (caixa ≈ 0,97 × tamanho), peso conferido lado a lado (`analise/legendas/peso_fonte.jpg`), tamanho e espaçamento ajustados pela tinta das letras: base ~62 px (−0,02 em), destaque grande ~130 px, gigante ~120 px (−0,045 em), gancho ~48 px (`analise.md` §3.6).
- Pendente: frequência de cada tipo de legenda; confirmar tamanhos no primeiro teste.

## 2026-10-27 — v0.1 (em criação): análise e catálogo de layouts

- Padrão criado pelo caminho A a partir de 6 editados da Amanda (`marcas/amanda/meus-editados/`), só para uso dela. Não é comparado com o padrão `amanda` (decisão da Amanda: é um padrão novo).
- Medidas de cada vídeo com `motor/analisar_referencias.py`; quadros a cada 1 s dos 6 vídeos (681), layout de **cada segundo** em `analise/layouts/por_segundo.txt`, folhas de prova (`analise/layouts/prova_<video>.jpg`) geradas com `motor/layouts.py` e **aprovadas pela Amanda**.
- Catálogo: 4 bases (B1–B4) e 18 layouts de inserção (L01–L18). Decisões da Amanda: layouts são tipos para escolher quando há mídia para inserir, com placeholders; "imagem ou recorte inclinado" não é layout; L13 = 3 imagens horizontais no fundo (alex-cooper 12–13 s); fundos baixados da internet (erewhon 15 s e 45 s) são só a mídia do L02.
- Correções feitas ao conferir as folhas: erewhon 96–101 e 116 s → L04; mira-murati 42 s → B3; 75–81 e 88–95 s → L04 (L18 só em 82–87 e 96–99 s).
- Pendente: medidas dos layouts, texto, fonte, ritmo, áudio, motor, teste (ver PLAYBOOK §4).

## 2026-11-09 — L18 e storyboard
- L18: a foto da pessoa citada é enquadrada pelo rosto (Apple Vision) com a pessoa a ~70% da largura (`sujeito_x`), deixando o lado esquerdo pra Amanda; nome da pessoa embaixo da foto, sobre o preto (`texto_nome`, ~66%). Antes a foto entrava centralizada e a Amanda cobria a pessoa, e o nome ficava por cima dela (erro apontado pela Amanda no c0286).
- Storyboard sempre com o recorte de verdade; o rascunho (vídeo dela reduzido, sem tirar o fundo) não vai mais pra ela.

- L15 redefinido pela Amanda: nada de fotos pequenas e tortas juntas em volta/acima da cabeça (cobriam o rosto). Agora as fotos/logos ficam retas e lado a lado numa fila na base, abaixo do queixo (ou no topo, acima da cabeça, se a base não couber), com cantos arredondados e sombra; legenda acima da fila. O motor calcula a fila pela posição do rosto (`fila` no `padrao.json`, `fila()` no `montar_layouts.py`).
- Recorte obrigatório nos layouts com ela recortada (L02, L03, L04, L05, L06, L10, L18): o rascunho com o vídeo dela reduzido e o fundo junto saiu de tudo que vai pra ela (storyboard só com o recorte; a página do vídeo não mostra storyboard em rascunho).
- Corrigido no mesmo dia: o recorte de fundo NÃO é padrão. Layouts com recorte (L02, L03, L04, L05, L06, L10, L18) só entram se a Amanda pedir no plano; sem pedido, nada de recorte.
- Mídia em "cobrir" (foto ou vídeo horizontal em tela vertical) agora é cortada centrada no rosto da mídia (Apple Vision), nunca no meio da imagem cortando o rosto. L12: legenda a 80% (76% encostava no card).
- O vídeo dela nunca vai dentro de cartão/moldura como enchimento (L11 com o próprio vídeo dela saiu). Trecho sem mídia = B1; se passar dos limites do §4, faltam mídias.
- Legendas do c0286: 58 blocos compostos de 175 (~33%) depois do pedido da Amanda por mais mistura de palavras grandes e pequenas (o §3.1 dizia ~18%).
- EM TESTE (Amanda): zooms nos trechos só falando — 3 enquadramentos (1,0 / 1,1 / ~1,25×) alternando a cada corte de ~2–3 s nas pausas; fechado na frase de impacto; zoom animado lento (+0,08×) em frase longa. Tempo só falando acima do limite = faltam mídias E cortes de zoom.
- Storyboard: um cartão por corte de verdade (trocas de imagem e cortes de zoom), não por trecho do plano — antes um trecho de 74 s virava um cartão só. O storyboard confere o ritmo do §4 sozinho e mostra os avisos no topo.
- L08: o motor agora põe o rosto dela à esquerda (~18% da largura, `rosto_x`), como diz o padrão ("talking head atrás, à esquerda"); antes ela ficava no centro e o celular cobria o rosto. Vídeo horizontal de tela (texto, app) em tela cheia entra inteiro ("conter"), nunca cortado.
- L08: legenda a 80% (abaixo do celular; 67% caía em cima da tela dele); rosto dela a ~16%.
- Legenda composta — encaixe nas pontas (Amanda aprovou nos 6 exemplos): a palavra média/grande de baixo pode sair da escadinha pra encaixar uma letra alta/pingo ao lado da palavra de cima ("lead / frio"). `legenda.composta.encaixe_altas` no padrao.json; `motor/legenda_composta.py`.
- Prints focados: conversa cortada só nas mensagens citadas. L09 (print no alto): o print diminui pra caber acima da cabeça; print alto demais vai pra L16 (tela inteira). Motor: mídia que cairia no rosto sobe acima da cabeça ou desce abaixo do queixo.
- Zooms fortalecidos (Amanda: "inexistentes"): corte seco 1,0 / ~1,35 / ~1,7× (era 1,0/1,1/1,25) e zoom animado alternando in (1,0→1,15×) e out (1,15→1,0×) (era só in, +0,08×).
- Comentários da Amanda no storyboard do c0286 (2026-11-09): (1) novo L19 — print/vídeo À FRENTE dela, sobreposto, o maior possível abaixo do queixo; vira o jeito padrão de mostrar print, matéria e vídeo de tela (nada de tela cheia nem fundo preto pra isso). (2) L15 — imagens UMA POR VEZ, grandes, na parte de baixo, cada uma na hora em que ela fala o nome. (3) Nome da pessoa citada = bloco de legenda (mesmo design), não etiqueta amarela.
- L15: logos que ela não fala um a um entram juntos, menores (~13% da altura), com animação leve (entrada em sequência + flutuação); fotos faladas uma a uma continuam uma por vez, grandes.
