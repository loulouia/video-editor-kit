---
name: video-editor-editar
description: Edita um vídeo bruto local no editor de vídeo — pergunta padrão e cor, monta o plano, mostra o storyboard pra aprovação, monta e abre o preview. Também reabre um vídeo já entregue pra ajustes. Use quando a pessoa pedir pra editar, começar, continuar ou ajustar um vídeo.
argument-hint: "[nome do bruto]"
---

# Editar um vídeo

Ela é criadora de conteúdo, não é técnica. Você conduz, ela clica. Cada etapa é **uma mensagem curta mais botões** (AskUserQuestion), sempre na mesma ordem (tabela abaixo). Editar tem que parecer fácil e gostoso, como trabalhar com uma editora amiga.

## Como falar

- **Botões que não somem:** enquanto Escolhas, Mídias, Storyboard, Preview ou Entrega esperam a ação dela na página, toda resposta termina com os botões daquela etapa (ex.: storyboard → "Aprovei na página" / "Mandei comentários"), mesmo quando a conversa é sobre outro ajuste, até ela clicar (regra no CLAUDE.md).
- **Liberar a página só junto com a mensagem:** storyboard e preview ficam em espera depois de montados; rodar `motor/painel.py projetos/<slug> pronto` só no fim, logo antes da mensagem com o que ela deve fazer.
- **Confirmar na hora que recebeu:** quando ela manda um arquivo, um caminho, uma aprovação ou clica num botão, a primeira frase da resposta diz que recebeu (ou que não recebeu e por quê) e o que vou fazer agora, no formato do aviso de espera com 🖤 no fim, antes de começar o trabalho demorado. Nunca trabalhar em silêncio.
- **Uma etapa por vez, uma pergunta por mensagem**, com botões. Nunca várias perguntas num texto comprido.
- **Mostrar onde estamos** no começo de cada etapa: `Etapa 6 de 12 ■■■■■■□□□□□□`.
- **Frases curtas, sem palavra técnica.** Nada de código de layout, nome de placeholder, caminho de arquivo, comando ou aviso técnico (tabela "Palavras pra usar").
- **Avisar quanto tempo leva** antes de algo demorado (transcrever, montar a prévia, entregar).
- **Aviso de espera com 🖤 (Amanda, 2026-11-11):** toda vez que eu paro a mensagem enquanto o computador trabalha, o aviso termina com 🖤 (no fim da última frase, nunca no começo) e deixa claro, nesta ordem: que ela **não precisa fazer nada agora**, o que o computador está fazendo, quanto tempo leva e que **eu volto sozinha** quando terminar (e se aí vou pedir uma resposta). Ex.: "Você não precisa fazer nada agora. O computador está ouvindo as pausas do seu vídeo pra cortar no lugar certo, leva uns 5 minutos. Quando terminar, eu volto aqui sozinha e te mostro o resultado com botões 🖤" Nunca terminar uma mensagem com frase solta como "fico esperando" sem dizer de quem é a vez. O 🖤 é o emoji dessa mensagem (conta como o único).
- **Chat e página contando a mesma história (Amanda, 2026-11-16: "tá, e o que eu tenho que fazer agora? faço algo ou espero?"):** trabalhar por trás é bom, mas ela sempre sabe de quem é a vez. Quando a aba Escolhas abre enquanto eu ainda transcrevo e corto, o `preparar.py` já põe o aviso sem trava (`painel.json` → `fundo`: a pílula diz "Claude está transcrevendo e cortando… · pode escolher" e a aba mostra no topo que ela pode ir escolhendo e que a prévia pode mudar quando eu terminar). A mensagem do chat que abre a página diz exatamente isso: "a aba Escolhas já está aberta, pode ir escolhendo enquanto eu corto o vídeo; quando eu terminar, aviso aqui". Assim que a transcrição, os cortes, os respiros e o gancho ficam prontos, rodar `motor/painel.py projetos/<slug> fundo ""` e avisar no chat que terminei e que agora só falta ela aprovar. Nunca abrir a página como se estivesse pronta e continuar mexendo nela em silêncio.
- **Página sempre dizendo o que estou fazendo (Amanda, 2026-11-11):** antes de começar qualquer coisa demorada depois de uma aprovação dela (buscar mídias, montar storyboard, montar prévia, entregar), rodar `motor/painel.py projetos/<slug> trabalhando <aba da próxima etapa> "<o que estou fazendo>" "<quanto falta>"`. A pílula de cima e a aba da etapa mostram isso; sai sozinho quando a etapa é publicada. A aba mostra os passos do trabalho com ✓ e uma barra de progresso (2026-11-14): mandar os passos de verdade com `--passos "passo 1|passo 2|passo 3"` quando forem diferentes dos de sempre e avançar com `motor/painel.py projetos/<slug> passo <n>` (0 = o primeiro) a cada passo concluído. Ela continua confirmando no chat depois de aprovar na página.
- **Comemorar quando algo fica pronto**, em uma linha, com um emoji no fim. No máximo um emoji por mensagem, nunca em mensagem de erro.
- **Páginas:** no chat, só dizer qual aba mudou ("atualizei a aba Storyboard") e o que ela faz lá.
- No texto que ela lê, sem travessão e sem dois-pontos: escrever como uma mensagem de voz.
- **Nunca culpar a pessoa.** Se algo falhar, ver "Se algo der errado".

### Palavras pra usar

| Coisa | Como dizer |
|---|---|
| bruto | "o vídeo que você gravou" |
| A-roll, cortes | "o vídeo já cortado", "os cortes" |
| aceleração | "a velocidade" |
| grading, LUT, lavado | "a cor", "a cor corrigida" |
| layout (B1, L11…) | o `nome_simples` do layout no `padrao.json` |
| placeholder | "o lugar da foto" / "o lugar do vídeo" |
| inserção, mídia | "a foto ou o vídeo que entra" |
| recorte, remove-background | "você sem o fundo" |
| preview, render | "a prévia", "montar o vídeo final" |
| slug, `painel.json`, `midias.json` | nunca falar |

## Regras de toda etapa

Seguir o fluxo do `CLAUDE.md` (plano → storyboard → montagem → preview); comandos do motor em `motor/LEIA-ME.md`. No **passo a passo**, nunca pular uma aprovação; no **direto ao resultado**, as aprovações viram decisões automáticas (abaixo) e a pessoa só aprova no preview.

## As etapas

| # | O que ela ouve | Quem decide | Onde |
|---|---|---|---|
| 1 | Qual vídeo | ela | botões no chat |
| 2 | A marca | ela confirma | botões no chat |
| 3 | O padrão | ela | botões no chat (direto ao resultado); no passo a passo, na aba Escolhas (1ª escolha) |
| 4 | Como editar (direto ou passo a passo) | ela | botões no chat |
| 5 | Preparando o seu vídeo | eu | chat |
| 6 | O filtro (antes "a cor") | ela, na aba Escolhas junto com as outras escolhas (direto: eu) | aba Escolhas |
| 7 | Os cortes e a velocidade | eu proponho, ela aprova (direto: eu) | chat |
| 8 | As escolhas (gancho, fonte, música, efeitos, fotos e vídeos, opcionais) | ela escolhe e clica em Aprovar escolhas (direto: eu) | aba Escolhas |
| 9 | As fotos e os vídeos (só depois do plano aprovado) | ela escolhe e clica em Enviar escolhas (direto: eu) | aba Mídias |
| 10 | O storyboard | ela clica em Aprovar storyboard ou manda comentários (direto: eu) | aba Storyboard |
| 11 | A prévia e os ajustes | ela clica em Aprovar o vídeo ou manda comentários | aba Preview |
| 12 | A entrega | ela aprova | aba Entrega |

### 1. Qual vídeo

Bruto pedido: $ARGUMENTS (se vazio, rodar `motor/registro.py` e perguntar qual).

Mensagem, por exemplo: "Achei estes vídeos novos na pasta brutos. Qual vamos editar?" Botões com o nome de cada vídeo.

### 2. A marca

**Marca primeiro** (`CLAUDE.md` → "Marca antes de tudo"): nenhuma em `marcas/` → criar a marca dela agora; uma → confirmar em uma frase; várias → **perguntar qual**, nunca escolher a primeira da lista.

Mensagem, por exemplo: "Vou usar a marca **X**, certo?" Botões **Sim** e **Outra marca**.

### 3. O padrão

**Desde 2026-11-10 (Amanda): no passo a passo o padrão é escolhido na aba Escolhas** (a 1ª escolha, antes do gancho), não no chat. Então a ordem no chat fica: qual vídeo → marca → como editar → (preparar, cortes) → aba Escolhas. Pra criar o projeto (`registro.py iniciar` pede um padrão), usar o padrão do último vídeo dela no `registro.json` (ou, se não tiver, o oficial, `amanda`); ele já vem marcado na aba e ela troca se quiser. Se só existir um padrão, a pergunta não entra na aba. **No direto ao resultado o padrão continua sendo perguntado no chat**, como abaixo, porque ali ela não passa pela aba Escolhas.

**Depois o padrão:** sempre **perguntar** (listar `padroes/`); se só existir um, confirmar em uma frase.

Mensagem, por exemplo: "Qual estilo de edição vamos usar?" Um botão por padrão.

### 4. Como editar (modo)

Depois de definir a marca e o padrão, **sempre perguntar ao usuário** qual modo prefere, explicando de forma simples (desde 2026-11-10: perguntar o modo logo depois da marca; se ela escolher **Direto ao resultado**, perguntar o padrão no chat em seguida; no **Passo a passo** o padrão fica pra aba Escolhas):

> **Como você quer editar?**
>
> 1. **Direto ao resultado** — Eu faço tudo sozinho (cortes, legendas, zoom, montagem) e te mostro o vídeo pronto pra você assistir e pedir ajustes. Mais rápido.
> 2. **Passo a passo** — Eu te mostro cada decisão antes de aplicar (onde cortar, o que escrever, como montar). Você aprova cada etapa. Mais controle.

Botões **Direto ao resultado** e **Passo a passo**.

- Se o usuário escolher **Direto ao resultado** → modo bypass (ver abaixo).
- Se o usuário escolher **Passo a passo** → fluxo normal com aprovações.
- Na dúvida ou sem resposta clara → usar **Direto ao resultado** como padrão.

**No direto ao resultado (modo bypass):** as linhas "No direto ao resultado" de cada etapa abaixo.

Executa todas as etapas do fluxo normal **sem pedir confirmação**, usando as melhores decisões automáticas:

- Padrão e marca: já definidos antes do bypass.

### 5. Preparando o seu vídeo

Antes de copiar, checar `df -h ~`. Se houver pouco espaço (< ~3 GB), avisar e sugerir entregar/limpar outros vídeos em andamento primeiro.

1. `motor/registro.py iniciar "<bruto>" <padrão> <marca>` → cria `projetos/<slug>/`.
2. `motor/preparar.py projetos/<slug>` → (modo Drive: antes baixa do Drive o bruto e as inserções, conferindo o espaço livre; se disser POUCO ESPAÇO, avisar em linguagem simples quanto liberar e parar) copia as inserções de `insercoes/<nome-do-bruto>/` pra `composicao/assets/`.
3. Conferir se é mesmo um bruto: tem fala? Se não tiver fala ou for muito curto → perguntar antes de seguir.
4. **Aba Escolhas já no começo (passo a passo, Amanda 2026-11-11):** a aba Escolhas nunca fica vazia esperando os cortes. O `preparar.py` já monta a aba sozinho, numa vez só, já completa (`motor/escolhas_iniciais.py`, uns 3–4 s): padrão, filtro de cada padrão com o vídeo dela rodando no celular, música, efeitos, fotos e vídeos e opcionais. O vídeo 4K é lido uma vez só, e cada filtro diferente é feito uma vez pra todos os padrões (27 opções, 9 diferentes), todos ao mesmo tempo. **A página do vídeo só é aberta no navegador dela depois do `preparar.py` terminar**, pra ela nunca ver a aba pela metade: padrão, filtro de cada padrão, música da biblioteca, efeitos sonoros, fotos e vídeos e opcionais (`padrao.json` → `opcionais_escolha`), com **10 s do vídeo dela rodando em loop no celular** ao lado (um vídeo curto por filtro, com som; imagem parada não serve). Antes da transcrição é um trecho do meio do bruto; com a transcrição (o `--gancho` refaz), é o momento exato da frase de exemplo da legenda (`motor/previa_frase.py`), a mesma pra todos os padrões, no tempo da fala, pra ela comparar como a legenda de cada padrão se comporta. Assim que a transcrição sair, rodar `motor/escolhas_iniciais.py projetos/<slug> --gancho "título 1" "título 2" "título 3"` (as respostas que ela já deu continuam marcadas). Ela escolhe enquanto o computador corta; os cortes e a velocidade continuam sendo aprovados no chat. No direto ao resultado, `preparar.py ... --sem-escolhas`.

Mensagem, só se precisar perguntar, por exemplo: "Esse vídeo quase não tem fala. Ele é pra editar, ou é uma imagem que entra em outro vídeo?" Botões **É pra editar** e **Entra em outro vídeo**.

**No direto ao resultado:** `registro.py iniciar` + `preparar.py` → copia tudo localmente.

### 6. O filtro (antes "A cor")

**Desde 2026-11-10 (Amanda):** no passo a passo o filtro é escolhido na **aba Escolhas** (pergunta `filtro`, a 2ª, logo depois do gancho): `motor/filtros.py projetos/<slug>` faz uma miniatura do vídeo dela em cada filtro do padrão e imprime a pergunta pronta pra pôr no `escolhas.json`. Aqui o vídeo segue com o original; quando ela aprovar as escolhas, gravar `projeto.json` → `"filtro": <id>` e refazer a partir do `cortes.py` se o filtro não for o original. No direto ao resultado: `medir_cor.py` → `"filtro": "corrigir_lavado"` (lavado) ou `"original"`, antes do `cortes.py`. O que segue é o texto de antes dos filtros (vale pros vídeos antigos):


**Cor:** mostrar comparação (original × corrigir lavado, `padroes/amanda/cor/lavado.cube`) e perguntar. Gravar em `projeto.json`.

Mensagem, por exemplo: "Olha as duas versões lado a lado. Qual cor você prefere?" Botões **Original** e **Corrigida**.

**No direto ao resultado:** Cor: rodar `motor/medir_cor.py <bruto>`. **Lavado** → `padroes/amanda/cor/lavado.cube` (`grading` = esse caminho); **normal** → original (`grading` = null).

### 7. Os cortes e a velocidade

Transcrever (gravação em vários arquivos: `"brutos"` no `projeto.json`, ver `motor/LEIA-ME.md`), propor cortes, **validar pela energia** (`energia.py`), escolher aceleração → `cortes.py` → A-roll. **Depois do A-roll e da transcrição dele (`transcricao/aroll.words.json`), sempre:** `motor/respiros.py projetos/<slug> --aplicar` — confere no vídeo já cortado as pausas e respirações acima do limite do padrão (`ritmo.pausa_corte_s`), corta, ajusta todos os tempos (transcrição, plano, mídias, rosto, recorte) e confere palavra por palavra que nada sumiu (Amanda, 2026-11-11: o corte do começo deixava respiros). Sem `--aplicar` só mostra o que cortaria. Se o plano já existe, rodar antes do storyboard (o storyboard/preview seguintes já saem certos).

**Padrão com corte pelo tom (`padrao.json` → `cortes.detector: "tom"`, hoje só o basico, Amanda 2026-11-13):** no lugar de propor os cortes à mão, `motor/cortar_pausas.py projetos/<slug> <bruto>` grava o `cortes.json` (todo trecho sem voz com 0,2 s ou mais, pelo tom da voz; o começo e o fim também). Depois o mesmo de sempre: aceleração só se ela pediu (padrão 1,0×) → `cortes.py` → transcrever o A-roll → `respiros.py --aplicar` (ele precisa do `edicao.json`: se o plano ainda não existe, criar antes o esqueleto `{"duracao", "trechos": [], "legendas": [], "palavras_chave": [], "texto_atras": [], "cards": [], "topo_mesclado": [], "zoom": {"trechos": []}}`) → **`motor/sincronizar.py projetos/<slug>`** (se rodou antes do respiros, desfazer: `s` ← `s0` e tirar o `s0`, e rodar de novo depois) (palavra entra junto com a voz; sempre depois do respiros) → `motor/legendas.py projetos/<slug>` (no basico monta os blocos com destaques: revisar os destaques pelo sentido e gravar com `--destaques 15,16;43` + `--gravar`). Escolhas desse padrão: "Estilo da legenda" → `projeto.json` → `"legenda_estilo"` (`blocos3`/`blocos2`/`simples`; trocou → `legendas.py` de novo); opcional "Glow na legenda" → `projeto.json` → `"glow": true`. Regras em `padroes/basico/PLAYBOOK.md`.

Antes de transcrever, avisar o tempo ("vou ouvir o seu vídeo e escrever cada palavra, leva uns minutos ⏳"). Depois, mensagem curta com o resultado, por exemplo: "Tirei as pausas e as repetições. O vídeo ficou com X minutos, na velocidade Y ✂️" Botões **Pode seguir** e **Quero mudar**.

**No direto ao resultado:** Transcrever, cortar, validar energia, aceleração → `cortes.py` → A-roll → transcrever o A-roll → `respiros.py --aplicar`.

### 8. O plano

**Plano** (tabela de inserções com fala exata, entra/sai, duração, tipo, origem; pergunta do gancho; recursos opcionais só se pedidos). **O plano vai na aba Plano da página do vídeo, não no chat** (decisão da Amanda, 2026-11-10; antes ia inteiro no chat): a tabela vem do `edicao.json` e as perguntas entram com `motor/plano.py`.

**Padrão com layouts (ex.: amanda-dinamico).** Quando o `padrao.json` tem `layouts`, o plano e o `edicao.json` mudam (formato no PLAYBOOK §8 do padrão):
- **Plano:** uma tabela de **trechos** cobrindo o vídeo todo — tempo, fala, **layout** (B1–B4, L01–L18) e a mídia de cada placeholder — seguindo o ritmo do PLAYBOOK §4 (troca de imagem ~2 s, base no máx. ~30% e 7 s seguidos, zoom forte 1–2 por vídeo). A tabela inteira vai **na aba Plano**, antes de ela aprovar; pra cada mídia, a sugestão concreta achada na web/redes (com link) ou "você manda" quando só ela tem. As legendas vão com o tamanho de cada palavra (`|1` média, `|2` grande) e os grupos (` / `).
- **Aceleração:** calculada no bruto pra ~3,9 palavras/s (entre 1,10× e 1,20×), no plano.
- **Música:** perguntar sempre (pergunta 2 da aba Plano, com ▶ pra ouvir cada faixa); se sim, sugerir 2–3 faixas de `_audio/musicas/` e só gravar com `"confirmada": true` depois do OK. No direto ao resultado: sem música.
- **Opcionais** (flash branco, final preto, P&B, efeito negativo): só sugeridos no plano; entram com o OK.
- **Recorte só com pedido:** o layout com ela recortada (L20, tela verde: ela sem fundo na frente da mídia, 40% da altura da tela, numa das 9 posições que o plano propõe por trecho; até a v0.7 eram L02, L03, L04, L05, L06, L10, L18) só entra no plano se ela pedir; sem pedido, usar só layouts sem recorte e não fazer recorte nenhum. Ela pede marcando o opcional "Tela verde" na aba Plano; com o pedido, refazer o plano com a tela verde onde a fala combina (a posição de cada trecho proposta pelo Claude, sem cobrir rosto ou manchete da mídia; ela pode trocar na aba) e mandar de novo pra aprovação. Com pedido: recorte (remove-background, `rosto.py`, `recorte_pessoa.py`) antes do storyboard. Foto da pessoa citada (L18): o motor acha o rosto e põe a pessoa à direita (`sujeito_x`); nome embaixo da foto (`texto_nome` do layout). (O L18 saiu na v0.8; na tela verde, o motor avisa no storyboard se ela ficar na frente do rosto de alguém da mídia.)
- Avisos de mídia cobrindo o rosto aparecem no storyboard: trocar o layout, o lado ou a mídia antes do preview.

**Aba Escolhas (Amanda, 2026-11-10, à noite; substitui a tabela como primeira coisa que ela vê):** antes de montar o plano detalhado, pôr só as escolhas dela com `motor/plano.py projetos/<slug> perguntas <escolhas.json> "Escolhas prontas pra você"`, só as que valem pro vídeo, com estes `id` (a ordem na tela não depende da ordem do arquivo: a página mostra sempre padrão → título do começo → fonte → estilo da legenda → opcionais → cores → movimento do texto → filtro → música → efeitos sonoros → fotos e vídeos, `ORDEM_ESC` no `motor/video.html`, Amanda 2026-11-13):
0. `padrao` (passo a passo, se tiver mais de um padrão): a pergunta pronta que o `motor/padroes_escolha.py projetos/<slug>` imprime (miniatura do vídeo dela com a legenda de cada padrão, já marcada no padrão do projeto). **As perguntas que dependem do padrão — `filtro`, `fonte`, `efeitos`, `opcionais` — vão uma vez pra cada padrão, cada uma com `"padrao": "<id>"`** (filtro: `motor/filtros.py projetos/<slug> --padrao <id>` pra cada padrão; efeitos e opcionais: só os daquele padrão, nunca de outro). A página mostra só as do padrão marcado e guarda as respostas de cada um (trocou e voltou, continua marcado). `gancho`, `musica` e `midias` vão uma vez só, sem `"padrao"`. Reenviar as perguntas nunca apaga o que ela já marcou.
1. `gancho`: 2–3 títulos tirados da fala + `{"id": "escrever", "texto": "✏️ Escrever o meu", "escrever": true}` (o texto dela fica em `texto`) + `sem`.
2. `filtro`: a pergunta pronta que o `motor/filtros.py projetos/<slug>` imprime (miniatura do vídeo dela em cada filtro do padrão).
2b. `fonte`: só se o padrão tiver mais de uma fonte; cada opção com `"fonte": "fontes/<arquivo>"` (aparece escrita nela).
3. `musica`: `sem` + 2–3 faixas de `_audio/musicas/` com `"audio"`.
4. `efeitos`: `sim` / `nao` (só se o padrão tiver `audio.efeitos_sonoros`).
5. `midias`: título "Fotos e vídeos no seu vídeo?", `sim` ("Sim, busque pra mim") / `nao` ("Não, só eu falando"). Com sim, a aba mostra "Abrir a pasta" (abre `insercoes/<nome do bruto>/` pra ela pôr os arquivos dela — no modo Drive, a pasta do Drive no navegador; a página traz sozinha pro Mac o que ela colocar lá) e quantos arquivos já tem lá: os dela entram junto com o que o Claude pesquisar. No chat, botões **Já coloquei na pasta** / **Não tenho arquivos**; no "já coloquei" (modo Drive), rodar `~/.video-skill/bin/python -I motor/armazem.py baixar-pasta insercoes/<nome do bruto>` antes de seguir.
6. `opcionais` (`tipo: varios`): os opcionais do padrão (tela verde, flash branco, final preto…; os efeitos sonoros já são a pergunta 4).

**Movimento do texto (Amanda, 2026-11-11):** depois de Cores e Fonte, a aba mostra sozinha o cartão **Movimento do texto** — Suave (desliza de baixo em fade, palavra atrás de palavra), Palavra a palavra (cada palavra entra no tempo da fala) e Máquina de escrever (letra por letra, com cursor); sem escolha = Suave. Fica em `painel.json` → `plano.movimento`; o `plano.py visual` grava junto com cores e fonte (`projeto.json` → `"movimento"`) e o `storyboard.py` recusa enquanto não estiver gravado. O `motor/movimento.js` anima a legenda, o gancho e as etiquetas no vídeo (curva "expo.out", saída em fade de 0,32 s); vídeo de antes da aba Escolhas fica sem movimento, como era. Também tem **Sem movimento** (`"nenhum"`: o texto aparece e some, como era antes no padrão). Não existe o movimento "Impacto" (ela não quis). **Cores e fonte (Amanda, 2026-11-10):** a aba mostra sozinha, logo depois do gancho, os cartões **Cores** (cor do texto = legenda e gancho; cor de destaque = palavras grandes e etiquetas; "+ Nova cor" abre o seletor e guarda a cor na marca) e **Fonte** (a do padrão, as da marca e "Enviar fonte" .otf/.ttf, guardada em `marcas/<marca>/fontes/`) — não vão no perguntas.json; ficam em `painel.json` → `plano.cores` e `plano.fonte_marca`. A paleta e as fontes são da marca (`marca.json` → `cores`, `fontes`) e aparecem em todo vídeo; cada vídeo escolhe as suas. Ela clica em **Aprovar escolhas**; ler com `plano.py ler` (mostra só as escolhas do padrão marcado). Se o `ler` avisar "CORES/FONTE NOVAS": rodar `motor/plano.py projetos/<slug> visual` (grava `projeto.json` → `cores`, `fonte_marca`; o motor usa na legenda e no gancho; o `storyboard.py` recusa enquanto não estiver gravado). **Se ela trocou o padrão** (o `ler` avisa "PADRÃO TROCADO"): rodar `motor/plano.py projetos/<slug> padrao` (grava no `projeto.json` e no registro) e fazer o que ele mandar refazer — a velocidade é do padrão: recalcular a aceleração com o padrão novo e rodar o `cortes.py` de novo (os cortes continuam os mesmos); o `storyboard.py` recusa enquanto o padrão do projeto for outro que o escolhido. Aprovado → montar o plano detalhado sozinho pelo padrão (o `edicao.json`; ela pode ver em "Ver o plano completo") guardando, pra cada trecho, os outros layouts que também cabem (nunca tela verde, a não ser que ela tenha pedido) em `trechos[i].alternativas` (`[{"layout": "L09", "por_que": "a manchete fica no alto e você aparece inteira"}]`, 1 a 3, só do padrão) — junto com as outras mídias do `midias.json`, viram "Outras opções pra este quadro" no storyboard; gravar as escolhas (gancho, fonte, `musica` com `"confirmada": true`, `"efeitos_sonoros": true`, opcionais); `midias` = sim → aba Mídias; não → storyboard direto (só ela falando, com os zooms).

(Antes da aba Escolhas:) Na aba Plano (`motor/plano.py projetos/<slug> perguntas <perguntas.json> "aviso"`), as perguntas vêm sempre nesta ordem e só as que valem pro vídeo:
1. **Gancho** (primeiros segundos): as opções do Claude, uma escolhida.
2. **Música:** "Sem música" ou as 2–3 faixas sugeridas de `_audio/musicas/` (`"audio"` na opção = ▶ na aba).
3. **Opcionais do padrão escolhido** (caixinhas, pode nenhum), cada um com uma linha do que é. Só os do padrão do vídeo: no amanda-dinamico, tela verde, flash branco, final preto, P&B, efeito negativo, efeitos sonoros (marcado → `edicao.json` → `"efeitos_sonoros": true`); no amanda, texto atrás e fundo mesclado.

Ela também comenta cada linha da tabela, deixa um comentário geral e, nos trechos de tela verde, escolhe onde fica (9 posições). O botão **Aprovar plano** só libera com tudo respondido; com comentário, vira **Enviar comentários**.

Mensagem, por exemplo: "Atualizei a aba Plano ✨ Confira os trechos, responda as perguntas e clique em Aprovar plano. Se quiser mudar algo, escreva na linha (pode ditar no 🎤) e clique em Enviar comentários." Botões **Aprovei o plano** e **Mandei comentários**. O botão do chat não substitui o da página: conferir com `motor/plano.py projetos/<slug> ler`. Comentários → ajustar o `edicao.json` (posições em `trechos[i].posicao`), mandar o plano novo com `plano.py ... perguntas` (as respostas dadas continuam marcadas; os comentários atendidos vão pro histórico) e esperar a nova aprovação. Aprovado → gravar as respostas nas decisões do vídeo (gancho, `musica` com `"confirmada": true`, opcionais, tela verde) e abrir a aba Mídias.

**No direto ao resultado:** Plano: montar automaticamente seguindo as regras do PLAYBOOK do padrão. Gancho: só o título de abertura (sem inserção). Inserções: as imagens de `insercoes/<nome-do-bruto>/` entram como card na base, no trecho da fala a que se referem. Recursos opcionais: só os que o padrão liga por padrão. Na aba Plano: `motor/plano.py projetos/<slug> automatico <perguntas.json>` com as respostas já marcadas (sem tela verde, que só entra com pedido) — a aba mostra "decidido automaticamente".

### 9. As fotos e os vídeos (painel de mídias, só depois do plano aprovado)

Lugar de tela verde com mídia que não é vertical: `"pode_inteira": true` no lugar do `midias.json`; o painel mostra "Mostrar inteira, sem cortar" e, marcado (`"inteira": true`), a mídia vai no `edicao.json` com `"ajuste": "conter"` (inteira sobre preto, longe dela). Gravação de tela vai sempre inteira.

**Nada de outro vídeo num vídeo novo (Amanda, 2026-11-16):** nenhuma foto, print ou vídeo de um vídeo anterior aparece num vídeo novo, em lugar nenhum do editor (opções da aba Mídias, prévias, storyboard, Ajuste fino). A biblioteca de mídias da marca continua guardando as escolhas de cada vídeo (o `entregar.py` faz), mas **só é usada quando ela pede no chat** ("usa a foto do Rick Rubin daquele vídeo"): aí `motor/biblioteca_midias.py buscar projetos/<slug> "<tema>" --ela-pediu` e o que servir entra como opção com `"biblioteca": true` ("da sua biblioteca"). Sem pedido, toda busca é feita do zero na web.

Mídias: vídeos/b-roll das redes sociais (Instagram, TikTok, YouTube, X, Pinterest); fotos, prints e logos do Google Imagens/Notícias e dos perfis oficiais — atuais e interessantes; **nunca banco de imagens (Pexels, Unsplash etc.) nem Wikipedia/Wikimedia**. **Critério editorial (CLAUDE.md):** ler o que a frase afirma; 4–6 opções por lugar, igual pra todos (≥2 buscas, olhar todos os resultados da 1ª tela; fotos: lista de imagens em tamanho cheio lida do HTML da busca do Google Imagens no Chrome dela; capas: API do Deezer/iTunes; vídeos: `yt-dlp ytsearch6:` só pra listar; matérias: busca + `print_site.py`; conferir cada candidata numa folha de miniaturas e descartar dado diferente da fala, manchete que não bate, rosto escondido, bloqueio, baixa resolução, banco de imagens — regras completas no CLAUDE.md, critério editorial itens 5–7), de ângulos diferentes — a prova (obra/capa/print/número), a relação/contexto (a pessoa citada com o assunto), o momento real em vídeo; **busca por tema** — separar os temas do vídeo e buscar cada um uma vez, em inglês e depois em português, primeiro no TikTok e nos reels do Instagram (melhores vídeos), depois Pinterest só pra foto de verdade (famosos, capas); nunca thumbnail do YouTube (nem como capa: cena do vídeo), capa apelativa, cartaz/infográfico, meme desenhado, ilustração ou foto de banco/IA — conferir cada capa numa folha antes de mostrar e resolver todo aviso do `midias_conferir.py` (roda no fim do `midias_miniaturas.py`); imagem com texto em inglês fica de fora; matéria só com print em português; até ~10 min de busca (CLAUDE.md, critério editorial); busca = nome + assunto da frase; filtros: reconhecível em 1–2 s, literal à frase, visual forte, atual, alta resolução, formato do lugar. Objetivo: retenção. Fala com vários nomes (pessoas, marcas, obras, ferramentas): cada nome pesquisado separado e com lugar próprio no painel; nenhum fica de fora — se o layout não comporta, dividir o trecho. Print de notícia/site: recorte real da página no celular, do logo até manchete + subtítulo + autor/data, nunca montado (`motor/print_site.py`), conferido antes de mostrar. Sugerir cada uma com o link, sem travar por direito de imagem; montar o **painel de mídias** (`projetos/<slug>/midias.json` com 2–3 opções por lugar → `motor/midias_miniaturas.py projetos/<slug>` → abrir `http://localhost:8787/midias/<slug>` no navegador dela com `open <url>`) pra ela ver as miniaturas, escolher e clicar em **Enviar escolhas** (seguir só com o `"enviado"` no `midias.json` + a confirmação dela no chat) (toda mudança de mídia/print depois disso: gravar no `midias.json` + rodar `midias_miniaturas.py` — o painel se atualiza sozinho — e conferir no painel antes de avisar); baixar só as escolhidas (opção com `"seu": true` = arquivo que ela mandou pelo "+" do painel, já está em `"local"`: só copiar), com o OK dela (o lote todo de uma vez), salvar em `insercoes/<nome-do-bruto>/` e copiar pra `composicao/assets/img/`. Antes de montar: aplicar o "Jeito de mostrar" que ela escolheu em cada lugar (`midias.json` → `estilo_escolhido`): trocar o `layout` do trecho no `edicao.json` (mídia vai pro lugar do layout novo; `B1` = trecho sem mídia; tela verde = fazer o recorte; grupo — três faixas, logos juntos — com outro jeito = um trecho só, com o layout escolhido e a imagem escolhida no 1º lugar; os lugares com `oculto_por` são ignorados) — o `storyboard.py` recusa enquanto faltar. Thumbnail do YouTube nunca é cortada: entra inteira e, no lugar do celular, o motor troca sozinho pro layout `thumbnail_youtube` do padrão (no `edicao.json` pode ir `"thumb_youtube": true`; regra no CLAUDE.md). Pedir a ela só o que não está na web (prints e gravações próprias, conversas de clientes, b-roll dela).

Mensagem, por exemplo: "Coloquei as opções de fotos e vídeos na aba Mídias ✨ Escolha uma em cada lugar e, no fim, clique em Enviar escolhas. Se quiser outra opção, escreva no lugar (pode ditar no 🎤)." Botões **Enviei minhas escolhas** e **Tenho uma dúvida**. O botão **Enviei minhas escolhas** vale como a confirmação dela no chat; Vídeo escolhido que não baixa (TikTok bloqueia): mandar no chat o link de cada um + https://ssstik.io/pt pra ela baixar, e pedir o arquivo pelo "+" do momento (pelo tempo) — regra no CLAUDE.md. **Enquanto a aba Mídias espera o envio, TODA resposta do Claude (inclusive as de ajustes no painel) termina com esse botão** — a página não fala com o chat, então o botão nunca pode sumir (Amanda, 2026-11-11); mesmo assim, seguir só com o `"enviado"` no `midias.json`. Depois do envio, além de baixar as escolhidas, rodar `motor/midias_miniaturas.py projetos/<slug> --guardar-opcoes` (guarda as outras fotos, logos e prints em tamanho cheio pras "Outras opções" do storyboard).

### 10. O storyboard

**Storyboard:** `motor/storyboard.py projetos/<slug>` (só roda com o plano aprovado na aba Plano e as mídias enviadas) → aparece sozinho na aba **Storyboard** da página do vídeo (`http://localhost:8787/video/<slug>`, aberta uma vez só; nunca abrir imagem/aba nova). Nunca rascunho; recorte de fundo só se ela pediu no plano. Um cartão por corte de verdade (trocas de imagem + cortes de zoom), nunca por trecho do plano; os avisos de ritmo que o storyboard mostra (trecho longo, só-falando demais = faltam mídias) são resolvidos ou explicados antes de avisar. **Conferência automática (Amanda, 2026-11-12):** o `storyboard.py` e o `preview.py` rodam o `motor/conferir_video.py` (respiro que sobrou, legenda longa, legenda na margem, legenda em cima de imagem ou rosto, avisos da montagem); o `painel.py <pj> pronto` **recusa** liberar a etapa com problema aberto — resolver cada um; o que não tiver conserto, explicar a ela e liberar com `pronto --mesmo-assim`. Antes de avisar, conferir quadro a quadro com o layout do padrão (posição dela, da pessoa citada, do nome/texto). Ela comenta por quadro e clica em Aprovar; ler `painel.json` → `storyboard` antes de seguir. Nos quadros em que ela aparece falando, ela também troca o zoom (zoom do corte e zoom animado) com um clique; a troca fica em `painel.json` → `storyboard.zooms` e é aplicada sozinha quando o `storyboard.py` roda de novo (vira `edicao.json` → `zooms_forcados`, só naquele trecho). **Comentário que vira escolha:** pedido aberto num quadro ("mais dinâmico", "outra imagem", "não gostei") → buscar 2–3 opções novas pro mesmo lugar (critério editorial do `CLAUDE.md`), acrescentar no `midias.json` com `"pedido_de": <nº do quadro>` e rodar `midias_miniaturas.py`; se for o jeito de mostrar, acrescentar em `trechos[i].alternativas` com `"nova": true`; responder no quadro com `motor/painel.py projetos/<slug> resposta <nº> "Achei 3 imagens com mais movimento, estão aqui embaixo"` e dizer no chat "respondi no quadro N". Ela escolhe e envia; daí é uma troca como as outras. Pedido claro → aplicar direto. **Outras opções pra este quadro:** a escolha dela fica em `painel.json` → `storyboard.trocas` (`{"<n>": {"midias": {"<lugar>": {"lugar", "opcao"}}, "layout": {"layout"}}}` — uma mídia por lugar, então um quadro com várias fotos pode trocar mais de uma; vídeos antigos podem ter `"midia"` sozinha). Antes de refazer o storyboard, o Claude aplica cada uma (o `storyboard.py` recusa refazer enquanto alguma não estiver aplicada): mídia → marcar `escolha` = `opcao` no lugar do `midias.json` e gravar o `"arquivo"` nessa opção, usar a cópia `"guardada"` se tiver (senão baixar, mesmas regras do painel; vídeo que não baixar → avisar e sugerir a opção seguinte), copiar pra `composicao/assets/img/` e trocar no trecho do `edicao.json`; layout → trocar `layout` do trecho (e os nomes das mídias pros lugares do layout novo). O `painel.py` move as trocas aplicadas pro histórico. Com efeitos sonoros, cada cartão mostra 🔊 com os sons dele; ela tira (✕) ou põe ("+ som"), fica em `storyboard.sons` e vira `edicao.json` → `efeitos_forcados` ao refazer. Corrigir pelo número do quadro. `registro.py etapa <slug> storyboard`.

Mensagem, por exemplo: "Atualizei a aba Storyboard ✨ Confira quadro a quadro. Se estiver tudo certo, clique em Aprovar storyboard. Se quiser mudar algo, escreva no quadro (pode ditar no 🎤) e clique em Enviar comentários. Quanto mais detalhe, melhor." Botões **Aprovei** e **Mandei comentários**. O botão do chat não substitui o da página: conferir `painel.json` antes de seguir.

**No direto ao resultado:** Storyboard: gerar mas **não mostrar** (fica salvo pra consulta posterior).

### 11. A prévia e os ajustes

**Só depois que ela clicou em "Aprovar storyboard" na página** (`painel.json` → `storyboard.aprovado`; frase no chat não vale; comentários = ajustar, refazer o storyboard e esperar a nova aprovação) → `motor/preview.py projetos/<slug>`, que confere a aprovação e faz (só se o plano tem layout com recorte pedido por ela: recorte `remove-background`, `rosto.py`, `recorte_pessoa.py`), `compor_camadas.py`, `gerar.py`, `hyperframes check` + snapshots → renderizar o **preview** em `composicao/preview.mp4` (**leve**: 540×960 e qualidade de rascunho, pra revisar — a qualidade final só na entrega; `--final` pra o de antes) e rodar `motor/painel.py projetos/<slug> preview "Preview pronto pra você ver"` — aparece na aba **Preview** da página do vídeo (nunca abrir aba nova); ela comenta no tempo e aprova lá. `registro.py etapa <slug> preview`.

Ajustes no preview até a aprovação.

Antes de montar, avisar o tempo ("vou montar a sua prévia, leva alguns minutos ⏳"). Depois, mensagem, por exemplo: "Sua prévia está pronta 🎬 Está na aba Preview (Ajuste fino). Clique em qualquer bloco da linha do tempo pra trocar imagem, legenda, zoom, som, título ou música, e depois em Salvar e refazer. O que o clique não resolve, comente no tempo do vídeo. Se estiver tudo certo, clique em Aprovar o vídeo."

**Aba Preview = Ajuste fino (Amanda, 2026-11-12):** a aba toca a **montagem viva** (`motor/montagem_viva.js`, sem render) com a linha do tempo embaixo (Título · Imagens · Legenda · Zoom · Sons · Música · a fala). Ela clica num bloco, escolhe a mudança no painel da direita e a mudança fica no **rascunho** (`painel.json` → `ajuste.rascunho`, bolinha laranja; nada é processado). **"Salvar e refazer"** faz a própria página mandar o motor remontar (`motor/ajuste.py refazer`: guarda a versão, aplica, `montar_layouts.py` + `gerar.py` + conferência; ~30 s a 2 min), **sem esperar o Claude**. "Versão N ▾" volta pra qualquer versão (`ajuste.py voltar N`). O Claude só entra: (1) nos **comentários pro Claude** (`preview.notas`), (2) no que o motor não fez sozinho (`painel.json` → `ajuste.pede_claude`: vídeo que não baixou, legenda com outro número de palavras) e (3) quando `ajuste.estado` = `erro`. A cada mensagem dela nessa etapa, ler esses três. O mp4 final só sai depois que ela aprova o vídeo (é ele que toca no topo da Entrega). Botões **Aprovado, pode entregar** e **Mandei comentários**.

**No direto ao resultado:**
- Recorte, `rosto.py`, `recorte_pessoa.py`, `compor_camadas.py`, `gerar.py`, snapshots → `composicao/preview.mp4` + `motor/painel.py projetos/<slug> preview "…"` (aba **Preview** da página do vídeo).
- `registro.py etapa <slug> preview`.
- Mostrar o preview e dizer: **"Pronto! Assista ao vídeo e me diga o que quer ajustar."**

### 12. A entrega

Aprovado → seguir eu mesmo o fluxo do `/video-editor-entregar`.

## Padrão narrado (produzido, 2026-11-14)

Quando o padrão tem `"modo": "narrado"` (hoje o **produzido**): ela não aparece, só a voz. As etapas são as mesmas, com estas diferenças (regras no `padroes/produzido/PLAYBOOK.md` e no topo do `motor/narrado.py`):
- **Sem rosto e sem recorte:** não rodar `rosto.py`, `remove-background` nem `recorte_pessoa.py`. O bruto pode ser vídeo ou só áudio.
- **Plano:** separar a fala em **assuntos** (6–10 por minuto) e marcar os **especiais** (colagem no começo; print do perfil; tela de cor nas datas e valores, com `contador` no valor em dinheiro) no `edicao.json` → `assuntos`, `especiais`. Os trechos e as legendas o `motor/narrado.py` faz sozinho.
- **Mídias:** **lugares de no máximo 3 s** (Amanda, 2026-11-16: "não faz sentido nenhum ter trechos de 14 s"): o `narrado.py` divide cada assunto em lugares (`edicao.json` → `lugares_narrado`, id `<assunto>.<n>`) e cada um vira um lugar da aba Mídias com as suas 4–6 opções, sem repetir imagem entre lugares; dentro do lugar as imagens trocam no ritmo do padrão, a escolhida primeiro. Deixar uma sugerida marcada em cada lugar (`"sugerida": true`); `midias.json` → `"modo": "narrado"` (a aba mostra no topo que todas as opções entram e a escolhida vem primeiro), **6–10 opções**, preferindo **vídeos curtos** e fotos animadas; todas as opções que ela não tirar entram no vídeo (a escolhida primeiro). Depois do "Enviar escolhas", baixar **todas** e pôr o `"arquivo"` em cada opção. Colagem: 2–3 fotos da pessoa/assunto (P&B fica bonito), etiquetas curtas e o nome; perfil: o print do perfil.
- **Storyboard:** `motor/storyboard.py` refaz plano + vídeo sozinho (`narrado.py` + `montar_narrado.py`). Troca escolhida num quadro: `motor/narrado.py <pj> trocas` antes de refazer.
- **Papel amassadinho:** sai sozinho na composição (`padrao.json` → `papel`), por cima de tudo, legenda inclusive; nada a fazer.
- **Som:** música da biblioteca sempre confirmada com ela; efeitos só nos momentos fortes (opcional "Efeitos sonoros"); volumes na altura da referência (o motor faz).
- **Escolhas:** o cartão Cores tem a linha "Fundo" (cor da tela de cor). A prévia do celular mostra imagens DESTE vídeo (as dela em `insercoes/<bruto>/` ou quadros do vídeo gravado; nunca de outro projeto nem da biblioteca, Amanda 2026-11-16) trocando no ritmo do padrão, com a legenda e a tela de cor (`motor/previa_narrado.py`, feito sozinho pelo `filtros.py`); sem título do começo.

## Vídeo já entregue (ajuste)

Perguntar: **igual à versão entregue** (padrão) ou **com o padrão atualizado**? → `motor/reabrir.py projetos/<slug> [--padrao-atual]` (~5–10 min) → abrir o preview. A nova entrega vira `-v2` em `editados/` (a anterior nunca é sobrescrita). Modo Drive: se as cópias do Mac já foram liberadas, o `reabrir.py` baixa de novo do Drive o vídeo gravado e as imagens (avisar com 🖤 que está baixando; conferir o espaço antes).

Também oferecer a escolha de modo (bypass ou passo a passo) antes de reabrir. No bypass, usar "igual à versão entregue" como padrão e ir direto ao preview.

Mensagem, por exemplo: "Vamos ajustar esse vídeo. Quer reabrir igual à versão entregue, ou com o padrão atualizado?" Botões **Igual à entregue** e **Com o padrão atualizado**.

## Se algo der errado

Em até 3 frases curtas e com calma: o que aconteceu, o que eu fiz e o que ela faz agora. Sem mensagem técnica, sem culpar a pessoa ("o computador ficou chato aqui, já estou resolvendo").
