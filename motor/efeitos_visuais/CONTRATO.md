# Contrato dos efeitos visuais

Todo efeito da fileira "Efeitos" do storyboard segue este contrato, e só ele: efeito novo nunca cria regra nova. A
conferência automática (`motor/testar.py`, "efeitos: cada um na sua pasta…") recusa o efeito que fugir dele. Os efeitos
são de autoria da Amanda: efeito de outro kit só serve de base (a lógica), reescrito aqui; nada de código, exemplo,
vídeo, som ou aviso de licença de lá.

## Efeito novo, do começo ao fim
1. Dizer a ela antes o custo (tempo e peso) e combinar o que o efeito faz e quando ele entra.
2. **Copiar a pasta do efeito mais parecido** pra `motor/efeitos_visuais/<id>/` e trocar o desenho, o movimento e as
   constantes do topo. Nunca do zero. Efeito de outro kit que ela mandar serve de base (a lógica, os tempos, o passo a
   passo), reescrito neste formato e melhorado; nada de arquivo, vídeo, som ou texto copiado de lá.
3. **Uma linha em `catalogo.json`** (a tabela da biblioteca; a página, o vídeo e a conferência leem dela).
4. `motor/exemplo_efeito.py <id> --saida <pasta>` monta o efeito num vídeo dela (numa cópia) pra ela validar no chat; com
   o "sim" dela, o vídeo que ela aprovou vai pra pasta do efeito como `preview.mp4` e a foto (`preview.jpg`) é o quadro
   em que o efeito aparece inteiro (`--quadro S` quando a conta pega o efeito saindo).
5. `motor/testar.py` passa; conferir com os olhos a prévia na fileira e um quadro do vídeo montado, no mesmo segundo.

Nada mais: a fileira, a prévia na hora, os campos, os sons com volume, o lugar na tela, o vídeo final, o "Nenhum" e o
aviso do CapCut saem sozinhos da linha do catálogo e do arquivo do efeito.

## A pasta (o mesmo esqueleto em todos)
- `efeito.js`: o desenho e o movimento (o contrato do arquivo está abaixo).
- `preview.mp4` (540×960, o efeito num vídeo dela, sem legenda, com a voz e os sons) e `preview.jpg` (o quadro em que o
  efeito mais aparece): feitos só pelo `motor/exemplo_efeito.py`. Vão no pacote das clientes (o repositório é público).
- Os sons do efeito (`.wav`), quando tem. Sons e fontes de um efeito moram na pasta dele, nunca em `_audio/`.
- Nada mais na pasta. Efeito que precisa de algo tirado do vídeo dela usa o que o motor já faz: o recorte dela e a luz
  do fundo vêm pela camada `atras` (e `escurece_no_claro`); nunca um preparo próprio do efeito. Precisou de outra coisa do
  vídeo: vira um passo do motor, igual pra todo efeito, com a linha dele aqui.

## A linha do catálogo
`{"id", "nome", "js": "<id>/efeito.js", "camada", "explica", "quando", "padrao", "campos"}` e, quando tem, `"sons"`,
`"texto_da_fala"`, `"palavras_da_fala"`, `"escurece_no_claro"` e `"tapa_legenda"`.
- `nome`: o que ela lê. `explica`: o que o efeito faz, numa frase. `quando`: a frase da fala que pede esse efeito.
- `camada`: onde ele fica; é a única coisa que muda o caminho do efeito no editor (nunca o nome do efeito). Hoje:
  - `acima`: o espaço livre acima da cabeça (o de fábrica); sem espaço ali, embaixo do queixo.
  - `tela`: a tela inteira, abaixo da legenda; pode cobrir o rosto (exceção dela: só efeito curto que termina num corte).
  - `atras` (2026-12-03): da área segura até o topo da cabeça, medido no recorte dela daquele quadro, sem folga; o
    efeito desce atrás dela. O motor desenha o efeito sozinho, vaza o contorno dela com a sombra dela por cima e põe no
    vídeo sobre a imagem: uma cópia só dela. Custa o recorte só daquele quadro (~1 min a cada 3 s, uma vez) e o desenho
    (~45 s a cada mudança).
  - `fundo` (2026-12-05, Zoom vertigem): a sala dela sem ela se mexe e ela fica parada na frente. O motor entrega na
    caixa do efeito (a tela inteira) a sala sem ela do quadro, um vídeo de classe `sala` com o zoom do corte: onde ela
    saiu do lugar, a sala de verdade vista nos outros quadros; o que ela cobriu o tempo todo, preenchido da sala em
    volta. O efeito só mexe nesse vídeo (`transform`, `filter`) pela `tl`; depois o motor põe ela por cima, com os
    pixels do próprio vídeo e o contorno do recorte do quadro (uma cópia só dela), reto até a borda onde o quadro corta
    o corpo dela. O escurecido preso à tela (o da lente, o da gravação) sai da sala antes e volta uma vez só, por cima
    de tudo: fica parado na tela, nunca anda com a sala. Custa o recorte do quadro (~1 min a
    cada 3 s, uma vez), a sala sem ela (~10 s a cada 3 s, uma vez) e o movimento (~45 s a cada mudança).
  - `camadas` (2026-12-05, Camadas que se abrem): o quadro vira folhas soltas que o efeito mexe em 3D. O motor entrega
    na caixa do efeito (a tela inteira) três vídeos do quadro: a sala sem ela (classe `sala`, a mesma do `fundo`, com o
    escurecido da tela de volta, igual à que o vídeo mostra), ela recortada com o fundo transparente (classe `voce`) e
    o próprio vídeo dela (classe `original`, pros quadros em que tudo está fechado e plano: sem emenda no começo e no
    fim); e os dados do quadro, em s contados do começo dele: `p._palavras` (`[[palavra, começo, fim]]`, a fala),
    `p._onda` (`{de, ate, barras}`: a voz em barras de 0,035 a 1, de 0,8 s antes a 0,8 s depois), `p._legenda`
    (`{familia, peso, cor, destaque, caixa, px, centro}`: a legenda como ela aparece, com a fonte do vídeo já carregada),
    `p._ligacao` (a lista única das palavras de ligação, pro efeito que quebra a frase em linhas: uma linha nunca termina
    nelas; Frase montada), `p._cabeca` (o topo da cabeça dela em fração da tela, medido no recorte do quadro: o mapa do
    rosto erra o topo), `p._contorno` (o contorno de cima dela ao longo do quadro, pro efeito que pousa coisas na cabeça e
    nos ombros dela e anda com ela: `[[t, [y, …]], …]`, 15 vezes por segundo, a linha mais alta com ela em cada uma de 54
    faixas da largura, em fração da tela, 1 onde ela não está; medido no mesmo recorte, uma vez; Pilha na cabeça) e `p._rosto`. O efeito monta as folhas com esses vídeos e mexe nelas pela `tl` (`transform`, `opacity`); sai um vídeo
    da tela inteira no lugar do vídeo dela no quadro. Os sons seguem só a duração do quadro (a prévia não tem a fala com
    os tempos). Ela recortada vem com o contorno 2 px pra dentro e a beirada meio transparente escurecida junto (sem a beirada
    clara da parede sobre o vazio ou um fundo escuro). Custa o
    recorte do quadro (~1 min a cada 3 s, uma vez), a sala sem ela e ela solta (~25 s a cada 3 s, uma vez) e o
    movimento (~15 s a cada mudança).
  `atras`, `fundo` e `camadas` são as camadas prontas: o vídeo e a prévia da fileira tocam o mesmo arquivo.
  Prevista, ainda não feita: `video` (sobre o vídeo dela, como um filtro ou um movimento de câmera). Camada nova só com
  o motor sabendo montar; a conferência recusa camada desconhecida.
- `campos`: o que ela preenche na fileira, cada um com o valor de fábrica em `padrao`. Tipos: `texto` (com `max`),
  `cor` (`"cores": "video"` = as cores do vídeo e da marca; `"livre": true` = o "+" do seletor, que vale só no quadro).
  **Cor de fábrica nunca inventada** (2026-12-06, regra das cores em `regras/escolhas.md`): o `padrao` de todo campo de cor
  é `"destaque"` (a cor de destaque do vídeo: o que chama atenção), `"texto"` (a cor do texto do vídeo: as letras),
  `"#141414"` ou `"#FFFFFF"` (o que precisa contrastar: cartão, papel, fundo); `"contra": "<outro campo>"` = a cor é
  desenhada em cima daquele campo (que vem antes na lista) e o motor nunca a deixa sumir nele (vira preto ou branco).
  Dentro de uma cor, ícone e letra saem pretos ou brancos pela luz dela. `emoji` (com `opcoes`), `escolha` (com
  `opcoes`: botões com o nome de cada opção, como o lugar do cartão no Botão seguir; o `padrao` é uma delas),
  `fonte` (a do vídeo, as do sistema e as da marca), `imagem` (opcional, `padrao` vazio = o de fábrica do efeito; ela
  carrega e o motor reduz o lado menor ao `lado` do campo e comprime; o efeito recebe o endereço da imagem, ou vazio) e `sons`.
- `texto_da_fala`: `true` = o texto de fábrica é o começo da fala do quadro (`palavras_da_fala` palavras, 3 de fábrica);
  `"palavra"` = a palavra mais forte. Vale só pro campo `texto`; os outros campos de texto começam com o `padrao`.
- `sons`: `[{id, nome, arquivo, volume}]`, o volume de fábrica de cada um; ela liga, desliga e muda o volume. Sempre ligados
  de fábrica.
- `tapa_legenda`: `true` = o efeito leva a legenda pra dentro dele (mostra as palavras do quadro): a legenda de verdade
  some no quadro, como no título (a que já estava na tela sai no começo do quadro e volta depois dele).
- `escurece_no_claro`: só na camada `atras`; a cor que a letra clara pega onde passa por uma parte clara do vídeo dela
  (medida quadro a quadro), pra nunca sumir; clara ou escura, nunca cinza.

## O arquivo do efeito (`efeito.js`)
- Registra uma função com o próprio id: `window.EFEITOS["<id>"] = function (el, p, inicio, duracao, tl) { … }`.
  `el` = a caixa do efeito (já no lugar da camada), `p` = os campos preenchidos, `inicio`/`duracao` = o quadro, em segundos
  do vídeo, `tl` = a linha do tempo do vídeo.
- **O que se ajusta mora no topo**, como constantes com um comentário cada (tempos, tamanhos, curvas, posições). Usar o
  efeito de outro jeito = mudar só essas linhas.
- **Sai igual toda vez que monta:** só tweens na `tl`, em tempos dados; nada de sorteio, relógio, timer ou animação de CSS.
- **Mede pelo lugar que o editor dá** (`el.style`, em % da tela de 1080×1920; o de tela inteira usa 1080×1920 direto),
  nunca pelo que o navegador mede: no vídeo o clip ainda está escondido e mediria 0.
- **O rosto dela ao longo do quadro vem do motor** (2026-12-05, igual pra todo efeito desenhado na página): `p._rosto` =
  `[[t, cx, cy, rx, ry], …]` a cada 2 quadros, com `t` na mesma conta do `inicio` que a função recebe (em toda camada, pelo `efeitos_visuais.rosto_do_efeito`: o segundo do vídeo nas montadas na hora, do 0 nas prontas), em fração da tela (centro e meio tamanho do rosto, do topo da cabeça ao
  queixo), já com o zoom de cada corte (`efeitos_visuais.rosto_por_quadro`: o mapa do rosto e a janela que a montagem
  gravou); a prévia recebe o mesmo, com a escolha de zoom dela. Efeito que segue a cabeça usa isso, nunca um rastreio próprio.
- **Cores e fontes vêm dos campos** (as do vídeo e da marca), nunca uma cor ou fonte escrita no arquivo fora do valor de
  fábrica do catálogo. Com o campo `fonte`, o motor manda `p._familia` e `p._peso`, já carregados; medir as letras só
  quando o efeito aparece (a fonte já carregou).
- **Sons:** o próprio arquivo diz quando cada som toca: `window.EFEITOS_SONS["<id>"] = function (p, inicio, duracao) {
  return [[t, "arquivo.wav"], …] }`, com a mesma conta de tempo do desenho; o motor põe no vídeo e a página toca na prévia.
- Só `opacity`, `transform`, `filter` e `clipPath` nos elementos do efeito (nunca no clip); `clipPath` animado com
  `fromTo`. Desenho em SVG anima também os atributos do próprio desenho (o traço com `stroke-dashoffset` e `pathLength`,
  a posição, o `viewBox`, a semente de um filtro), sempre pela `tl`. Exceção: texto que aparece letra por letra
  (digitado) pode usar `display` em cada letra, pra o que vem depois dela (um cursor, a próxima letra) andar junto.

## O que o editor faz sozinho (não precisa fazer nada)
- Põe o efeito só nos quadros "Só você falando", fora do título e de quadro com foto, **em todo zoom**, no lugar da camada
  dele.
- **A prévia da fileira mostra o que sai no vídeo**, pela camada: `acima` e `tela` montados na hora pela mesma função do
  vídeo; `atras` tocando o mesmo arquivo pronto que vai pro vídeo (nunca uma imitação na página). Enquanto esse arquivo
  fica pronto, o tocador fica parado no quadro com o aviso e quanto falta, e toca sozinho quando fica pronto. Um lugar
  só decide tocar ou esperar, com a escolha dela já guardada.
- Efeito novo aparece sozinho na fileira de um vídeo de antes, ao abrir a página.
- Os campos são conferidos só pelo motor (`limpar_params`): a página manda o que ela escolheu, guarda o que volta, e a
  prévia e o vídeo usam esses mesmos valores. Efeito novo não escreve conferência na página.
- Sem efeito no plano, o vídeo sai igual byte a byte; tirado o efeito, saem junto os sons e as fontes.
- O efeito anda com o tempo quando ela tira, move ou devolve um pedaço.
- A conferência do storyboard acusa efeito que não coube, que encosta no rosto (menos na camada `tela`) ou que caiu num
  quadro com foto. No CapCut o efeito não vai: o botão avisa.
- Narrado e Tutorial Caderno não têm efeitos.

## Lições que já custaram (não repetir)
- Medir pelo navegador deixava o efeito do tamanho errado no vídeo (o clip escondido mede 0).
- A fonte do efeito tem nome de família só dele na composição, e as letras são medidas quando ele aparece.
- Num quadro curto (0,3 s) o efeito ainda tem que acontecer inteiro: encolher os tempos pelo quadro, nunca cortar no meio.
- Efeito que precisa abrir antes do corte termina um quadro antes dele (o último quadro do clip ainda mostra o fim).
- Nunca dois comandos instantâneos (`tl.set`) no mesmo elemento e no mesmo instante (um "apaga" e um "acende"): no 1º
  quadro do vídeo eles caem no segundo 0 e, quando o tocador volta a esse segundo, o segundo comando não é refeito. O que
  aparece no começo do efeito entra com `fromTo` de 1 quadro. Conferir sempre a prévia reaberta no 1º quadro do vídeo.
