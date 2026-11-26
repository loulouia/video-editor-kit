---
name: video-editor-novo-padrao
description: Cria (ou atualiza) um padrão de edição no editor de vídeo a partir de vídeos de referência — analisa cada segundo, monta o catálogo de layouts com folhas de prova, a tabela de medidas, escreve PLAYBOOK.md e padrao.json e testa com um storyboard. Use quando a pessoa quiser um estilo novo, copiar o estilo de um criador ou mudar um padrão.
argument-hint: "[nome do padrão]"
---

# Criar um padrão novo

**As regras dos estilos estão em `motor/regras/estilos.md`: ler antes de começar.** Onde este passo a passo e elas não baterem, valem elas.

## Como conduzir

- **Como falar.** Ela é criadora de conteúdo, não é técnica: você conduz, ela decide. Cada decisão é **uma mensagem curta com botões** (AskUserQuestion), uma por vez. Mostrar onde estamos no começo de cada passo do método (`Passo 3 de 6 ■■■□□□`, contando o 0 como o primeiro). Avisar o tempo antes de algo demorado (a análise de cada segundo leva bem mais que uma edição: "vou analisar cada segundo dos vídeos, leva um bom tempo ⏳"). Comemorar quando uma etapa fica pronta, em uma linha, com um emoji no fim (no máximo um, nunca em erro). Sem caminho de arquivo, comando ou palavra técnica no que ela lê; sem travessão e sem dois-pontos, como uma mensagem de voz. Erro: até 3 frases com calma (o que houve, o que eu fiz, o que ela faz agora), sem culpar a pessoa.
- **Referências por link (caminho B).** Além de pôr os arquivos na pasta, ela pode colar os links (Instagram, TikTok, YouTube). Baixar com `yt-dlp` pra `padroes/<padrão>/referencias/`. Se o Instagram pedir login: pelo Chrome dela, **só depois de um sim claro** dela no chat; nunca pedir, ver ou digitar a senha dela.
- **Link solto no chat, sem dizer pra quê** → baixar, olhar e perguntar com botões: **Referência pra um estilo**, **Vídeo meu pra editar** (copiar pra `brutos/` e seguir o `/video-editor-verificar`) ou **Só guardar**.
- **"Por que funciona", antes da análise pesada.** Pra cada vídeo, 3 frases simples do que prende quem assiste ("mostra o resultado primeiro", "algo novo aparece a cada segundo"). Ela confirma se é isso que gosta nele; o que ela disser guia a análise.
- **Respeitar o criador.** A referência serve pra aprender a estrutura e o estilo: nunca reaproveitar imagem, voz ou música dela num vídeo editado. Os arquivos das referências ficam só neste computador.
- **Capa.** Todo padrão novo já nasce com a parte `"capa"` no `padrao.json` (estilo da capa do post; partir da de um padrão existente — `CLAUDE.md` → fluxo de cada edição, item 5).
- **Estilo × conteúdo.** Só estilo vai pro padrão, nunca conteúdo (`CLAUDE.md` → "O que pode ir pro padrão"). Quem não é a autora nunca altera um estilo pronto: cria o seu (`meu-`, abaixo).

## Estilo de quem não é a autora: sempre `padroes/meu-<nome>/`

Antes de criar a pasta, rodar `~/.video-skill/bin/python -I motor/estilos.py autora`.
- **"sim" (a pasta da Amanda):** o estilo é oficial e fica em `padroes/<nome>/`, como sempre. Nunca começar com `meu-` (é o que separa os estilos das clientes).
- **"não" (cliente):** a pasta é a que `motor/estilos.py nome-meu "<nome que ela deu>"` devolve (`padroes/meu-<nome>/`). O atualizador do editor só troca os estilos que vêm no pacote, e nenhum da autora começa com `meu-`, então o dela nunca é tocado nem apagado. Em todo o método abaixo, `<padrão>` = essa pasta. Na página ela lê só o nome que deu (`padrao.json` → `nome`).
- **Pela aba Escolhas** (botão "Criar meu próprio estilo", `plano.quer_estilo_proprio`): perguntar primeiro, com botões, **Partir de um estilo pronto** (copiar a pasta dele, sem `analise/` e `referencias/`, pra `padroes/meu-<nome>/` e mudar só o que as referências mostrarem; registrar a origem no `CHANGELOG.md`) ou **Do zero** (o método inteiro). O vídeo dela continua com o estilo marcado até o novo ficar pronto.
- **Quando ela colar o pedido** (mensagem que começa com "Criar meu próprio estilo de edição.", copiada do pop-up do botão; traz o vídeo, a marca e o estilo marcado), **na mesma hora, antes de qualquer outra coisa** (nunca deixar sem resposta):
  1. rodar `~/.video-skill/bin/python -I motor/painel.py projetos/<slug> estilo-novo "criando o seu estilo"`: a pílula de cima diz "Claude está criando o seu estilo · siga no chat do Claude" e a aba Escolhas mostra que os próximos passos chegam no chat (não trava nada);
  2. responder em uma frase que recebeu e o que vem agora, e já fazer a primeira pergunta com botões (**Partir de um estilo pronto** / **Do zero**). Nunca pensar ou ler arquivos em silêncio antes dessa resposta;
  3. a cada passo demorado (baixar referências, analisar cada segundo), avisar antes no chat com o tempo e o 🖤, como em toda edição;
  4. estilo pronto (ou ela desistiu): `painel.py projetos/<slug> estilo-novo ""` e avisar que ele já aparece no cartão Estilo de edição.
- **Só as escolhas da aba Escolhas** (fonte, cores, tamanho da legenda, filtro, opcionais…): não precisa deste método. É o "Salvar minhas escolhas como estilo" da própria aba (`motor/estilos.py`, guardado na marca); oferecer isso antes.
- **Nunca mudar um estilo da autora numa pasta de cliente:** "vale pra todos os vídeos" vira salvar as escolhas como estilo (se for das Escolhas) ou um ajuste no `meu-` dela. Mudança num estilo da autora some na próxima atualização.
- Apagar um estilo `meu-`: só a pedido dela, `motor/estilos.py apagar-meu <pasta>` (vai pra Lixeira; recusa se um vídeo não entregue usa).

Padrão: $ARGUMENTS (se vazio, perguntar o nome; slug sem acentos, ex.: `topo-livre`; cliente: `meu-<nome>`, ver acima). Método completo em `CLAUDE.md` → "Criação e atualização de um padrão". Todos os scripts e análises são executados pelo Claude; a pessoa só decide e coloca os vídeos nas pastas.

**O padrão é criado em etapas**, com decisões da pessoa entre elas. Desde a primeira etapa, criar `padroes/<padrão>/` com `PLAYBOOK.md` (status **em criação** + tabela de etapas feito/pendente), `CHANGELOG.md` e `padrao.json` com `"status": "em criação"` (o dashboard não mostra como pronto). A cada etapa concluída, registrar nesses arquivos o que foi feito e decidido (com o porquê) e o que falta. Nunca dar o padrão por terminado antes de a pessoa dizer.

0. **Marca primeiro** (`CLAUDE.md` → "Marca antes de tudo"): listar `marcas/`. Nenhuma → criar a marca dela agora. Uma → confirmar. Várias → perguntar qual. Nada abaixo começa antes disso.
1. **Caminho:** A (partir dos editados da marca, em `marcas/<nome>/meus-editados/`) ou B (copiar referências: 2–3 vídeos do mesmo criador, em `padroes/<padrão>/referencias/`). Perguntar também: o padrão é pra uso próprio ou pra clientes (clientes: só fontes livres, sem logo fixo).
   - **Caminho A, quais vídeos:** `meus-editados/` é **uma pasta só por marca**, o acervo dos editados dela, que pode ter vídeos de vários padrões. Listar os vídeos da pasta e **ela marca quais entram neste padrão** (caixinhas); só os marcados são analisados. A escolha fica registrada no PLAYBOOK do padrão ("Origem: …"). Nunca mover nem separar os vídeos em subpastas.
2. **Vídeos:** criar a pasta do caminho escolhido, abrir no Finder e pedir que a pessoa coloque os vídeos e diga o que gosta em cada um. Se tiver o bruto de algum editado, pedir também (comparar bruto × editado mostra as regras de corte reais).
3. **Analisar — cada segundo de cada vídeo:**
   1. Espaço: `df -h ~`; abaixo de ~3 GB, avisar e esperar liberar (a análise baixa as referências e tira um quadro por segundo: pouco disco, mas não nada). Os ~3 GB são o mesmo que um vídeo precisa (`motor/regras/motor-disco.md`).
   2. `motor/analisar_referencias.py <pasta dos vídeos> padroes/<padrão>/analise` (em background): medidas (trocas de imagem, pausas, palavras/min, volume, cor), transcrição por palavra, **1 quadro por segundo** e folhas com o segundo marcado (`analise/<video>/1s/folha_NN.jpg`).
   3. **Ler todas as folhas de 1 s de todos os vídeos.** Nunca amostrar (ex.: 1 quadro a cada 3 s) nem juntar vídeos parecidos num grupo só: cada vídeo pode ter vários layouts e cada um conta.
   4. **Catálogo de layouts** em `analise/layouts/catalogo.json`: **bases** (`B*`, sem mídia inserida: talking head, zoom, tela de texto…) e **layouts de inserção** (`L*`, escolhidos quando há foto/vídeo para inserir), cada um com os seus **placeholders** (os lugares da tela que as mídias ocupam) e exemplos reais (vídeo + segundo). Inclinação, filtro ou o conteúdo da mídia (print, colagem baixada) não são layout — confirmar com a pessoa em caso de dúvida.
   5. **Layout de cada segundo** em `analise/layouts/por_segundo.txt` e `motor/layouts.py padroes/<padrão>/analise --tabela`: gera `prova_<video>.jpg` (todos os quadros com o segundo e o código do layout), `layouts_N.jpg` (catálogo com exemplos) e `resumo.json`, e avisa segundo sem layout. **Conferir eu mesmo cada folha de prova e corrigir antes de mostrar.** Depois mostrar as folhas (`SendUserFile`) e pedir aprovação; correção da pessoa → atualizar `por_segundo.txt`/`catalogo.json` e gerar de novo.
   6. **Legendas** (se houver): `motor/legendas_ref.py <pasta dos vídeos> padroes/<padrão>/analise` (5 quadros/s, posição e altura de cada linha, legenda separada do texto das imagens pela transcrição; só macOS) e `--provas padroes/<padrão>/analise` (folhas de prova em `analise/legendas/`). Ler todas as folhas, conferir de perto (quadros ampliados) os estilos que o leitor não vê — itálico, transparência, contorno, peso — e montar a estrutura: tipos de texto, variações e posição por layout, com exemplos (vídeo + segundo).
   7. As folhas aprovadas são material do padrão: ficam em `analise/layouts/` (com `LEIA-ME.md`), nunca são apagadas; rodar `motor/backup.py` depois.
   8. **Tabela de medidas** em `analise/analise.md`: uma coluna por vídeo, valores medidos (M) × estimados (E), e a coluna **Proposta** que a pessoa decide (ritmo, legendas, gancho, inserções, efeitos, cor, **música, efeitos sonoros e transições** — o que usar da biblioteca `_audio/` e `_transicoes/`). Padrão novo: **não comparar com outro padrão**, a não ser que a pessoa peça; atualização de padrão: comparar com o atual. Decisões são da pessoa; confirmar antes de mudar qualquer regra.
4. Completar `padroes/<padrão>/`: `PLAYBOOK.md` (regras e porquês), `padrao.json` (valores que o motor lê — partir do mais parecido entre os existentes), `fontes/` (com a licença) e `analise/`. Recurso que o motor ainda não tem (ex.: um layout novo) → implementar no motor de forma configurável (sem quebrar os padrões existentes). Tirar o `"status": "em criação"` só quando estiver tudo decidido e testado.
5. **Testar** com um bruto: storyboard primeiro; montagem só se a pessoa pedir.
6. Registrar no `CLAUDE.md` (lista de padrões) e no `LEIA-ME.md` — **só a autora**. Estilo `meu-` de cliente fica registrado só no PLAYBOOK e no CHANGELOG dele (o CLAUDE.md e o LEIA-ME são trocados a cada atualização).


## Área segura do celular (regra do editor)

O padrão novo **não** define as margens do celular: o motor já usa `config.AREA_SEGURA` (vídeo 9:16; laterais cortadas no celular, ícones à direita, nome e legenda do post embaixo) pra todo padrão. Ao medir as referências, posições de legenda, título e textos ficam dentro dessa área. **As margens de texto são universais: nenhum estilo muda** (`config.TEXTO_UNIVERSAL`; o `testar.py` recusa); o `padrao.json` → `tela` só pode mudar a folga do rosto e apertar as margens das fotos e vídeos (regras em `motor/regras/legenda.md`).
