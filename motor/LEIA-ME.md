# Motor de edição

Scripts genéricos: leem `projetos/<slug>/projeto.json` (padrão, marca, aceleração, grading), o padrão (`padroes/<nome>/padrao.json`) e a marca (`marcas/<nome>/marca.json`). Rodar sempre de dentro da pasta do editor (a da autora: `~/Desktop/ClaudeCode/video-editor-local.nosync`; a dos clientes: a pasta onde instalaram, normalmente `~/Desktop/ClaudeCode/video-editor.nosync`), com o Python do ambiente `~/.video-skill` e `-I`.

**Modo local × modo Drive:** `motor/armazem.py` (ver `CLAUDE.md` → "Onde ficam os vídeos"). No modo Drive, `preparar.py` baixa o bruto e as inserções do Drive antes de tudo; os outros scripts leem as mesmas pastas do Mac nos dois modos.

```
PY="$HOME/.video-skill/bin/python -I"
PJ=projetos/<slug>
B=brutos/<nome-do-bruto>.<ext>   # o bruto é lido de brutos/ (modo Drive: depois do preparar.py, que baixa do Drive)
```

**Registro e entrega:**

| Comando | Faz |
|---|---|
| `$PY motor/registro.py` (`--json`) | status dos brutos em `brutos/` (novo / etapa / entregue); arquivo de um vídeo gravado em vários arquivos (`projeto.json` → `"brutos"`) aparece como "parte do vídeo …", nunca como novo, e `iniciar` não cria projeto novo pra ele |
| `$PY motor/registro.py iniciar "<bruto>" <padrão> <marca>` | cria `projetos/<slug>/` e registra |
| `$PY motor/registro.py etapa <slug> <etapa>` | plano · storyboard · montagem · preview · entregue |
| `$PY motor/preparar.py $PJ [--sem-escolhas]` | copia as inserções de `insercoes/<nome-do-bruto>/` pra `composicao/assets/img/` e monta a aba Escolhas sozinho (`escolhas_iniciais.py`) |
| `$PY motor/escolhas_iniciais.py $PJ [segundo] [--gancho "t1" "t2" "t3"]` | aba Escolhas sem esperar os cortes: padrão, filtros (5 s do vídeo dela rodando no celular), música, efeitos, fotos e vídeos, opcionais (`padrao.json` → `opcionais_escolha`); com `--gancho`, os títulos sugeridos (respostas dela continuam marcadas) |
| `$PY motor/entregar.py $PJ` | render → `editados/` → versão → limpeza → backup |
| `$PY motor/post.py $PJ candidatos` · `capa <nº> "Título"` · `legenda <arquivo.txt>` | capa e legenda do post (aba Entrega): 12 quadros candidatos do bruto, capa no estilo do padrão (`padrao.json` → `capa`, fora do rosto, dentro do 4:5 do perfil), legenda escrita com `marcas/<marca>/legenda.md`; em `projetos/<slug>/entrega/` e em `editados/` ao lado do vídeo |
| `$PY motor/reabrir.py $PJ [--padrao-atual]` | remonta um vídeo entregue a partir das decisões |
| `$PY motor/backup.py` | zip do projeto (sem vídeos) em `_backup/` (5 mais recentes) |
| `$PY motor/analisar_referencias.py <pasta dos vídeos> padroes/<p>/analise [--sem-transcricao]` | criação de padrão: medidas, transcrição e 1 quadro/s com folhas marcadas por vídeo |
| `$PY motor/legendas_ref.py <pasta dos vídeos> padroes/<p>/analise` e `--provas padroes/<p>/analise` | criação de padrão: mapa das legendas das referências (5 quadros/s; só macOS, precisa de `pyobjc-framework-Vision`) e folhas de prova |
| `$PY motor/layouts.py padroes/<p>/analise [--tabela]` | criação de padrão: folhas de prova (layout de cada segundo) e catálogo de layouts, a partir de `analise/layouts/catalogo.json` e `por_segundo.txt` |
| `$PY motor/servidor.py` | dashboard em `http://localhost:8787` (`.claude/launch.json` → `dashboard`); só aceita pedidos da própria página |
| `$PY motor/armazem.py <modo\|brutos\|baixar\|baixar-pasta\|enviar\|enviar-fundo\|enviar-pasta\|abrir\|url\|biblioteca\|espaco\|liberar>` | onde ficam os vídeos (modo local ou Drive): baixar do Drive, enviar conferindo, abrir a pasta, trazer a biblioteca, liberar o Mac depois da entrega (só com o OK da pessoa) |
| `python3 motor/inicio.py` | checagem do início de sessão (hook): endereço da pasta, setup, vídeos |

**Edição:**

| # | Etapa | Comando | Saída |
|---|---|---|---|
| 1 | Transcrever o bruto | `$PY motor/transcrever.py $PJ $B bruto` | `transcricao/bruto.words.json` |
| 2 | Propor cortes de pausa/respiração | `$PY motor/refinar_cortes.py $PJ $B` | `cortes.json` (+ início falso à mão) |
| 3 | **Validar cortes pela energia do áudio** | `$PY motor/energia.py $PJ $B` (`--perfil de ate`; `--sugerir --gravar` propõe cortes nas pausas reais) | relatório OK/⚠️ |
| 4a | **Filtros** (aba Escolhas): miniatura do vídeo dela em cada filtro do padrão + a pergunta pronta | `$PY motor/filtros.py $PJ [segundo]` | `escolhas/filtros/<id>.jpg`; o escolhido vai em `projeto.json` → `"filtro"` e entra no `cortes.py` e no `post.py` |
| 4 | Medir se o bruto está lavado (direto ao resultado) | `$PY motor/medir_cor.py $B` | JSON `lavado` |
| 4b | Gerar LUT de cor de um padrão (só ao criar padrão) | `$PY motor/grading.py --bruto $B --ref ... --saida padroes/<p>/cor/x.cube --comparar x.jpg` | `.cube` + comparação |
| 5 | A-roll: cortes + aceleração + cor | `$PY motor/cortes.py $PJ $B` | `composicao/assets/aroll.mp4` |

**Vídeo gravado em mais de um arquivo** (ex.: a câmera dividiu em C0285 + C0286): `projeto.json` → `"brutos": ["C0285.MP4", "C0286.MP4"]`, na ordem. Transcrever cada um e juntar as palavras num `transcricao/bruto.words.json` só (tempos do 2º somados à duração do 1º); `cortes.json` usa esse tempo emendado; `cortes.py` lê os arquivos direto de `brutos/` (nada é copiado nem criado lá). Pro `energia.py`/`refinar_cortes.py`, passar um áudio emendado (`cache/bruto_audio.wav`). O `cortes.py` mantém a ordem da gravação: não dá pra pôr uma tomada gravada depois antes de outra.

| 5b | Painel de mídias (opções de imagem/vídeo pra ela escolher) | `$PY motor/midias_miniaturas.py $PJ` → abrir `http://localhost:8787/midias/<slug>` | miniaturas em `cache/midias/`; escolhas em `midias.json`. O painel se atualiza sozinho (consulta `/api/projeto/<slug>/midias/versao` a cada 2 s); miniatura refeita sozinha quando o link da opção muda (`--refazer` pra refazer todas) |
| 5c | Print de notícia/site (recorte real no celular: logo → manchete, subtítulo, autor, data) | `$PY motor/print_site.py <url> <saida.png>` | PNG 1170 px (usado pelo painel de mídias) |
| 10b | **Preview** (só com o storyboard aprovado pelo botão da página) | `$PY motor/preview.py $PJ` | `composicao/preview.mp4` + aba Preview |
| 6 | Conferir o A-roll | `$PY motor/transcrever.py $PJ $PJ/composicao/assets/aroll.mp4 aroll` | `transcricao/aroll.words.json` |
| 6a | **Escolhas (aprovação na aba Escolhas; o plano detalhado fica em "Ver o plano completo")** | `$PY motor/plano.py $PJ perguntas <perguntas.json> "aviso"` · `... automatico <perguntas.json>` (direto ao resultado) · `... ler` | aba Plano da página do vídeo (`painel.json` → `plano`): tabela do `edicao.json`, perguntas (gancho → música → opcionais do padrão), comentários, posição na tela verde, botão Aprovar plano; o `storyboard.py` recusa sem o plano aprovado e sem as mídias enviadas |
| 6b | **Storyboard (aprovação antes de montar)** | `$PY motor/storyboard.py $PJ` (`--folha` também gera o .jpg) | aba Storyboard da página do vídeo (`storyboard/momentos.json`): um cartão por corte (de `cache/layouts.json`), avisos de ritmo do padrão no topo; nos quadros dela falando, botões de zoom (do corte e animado) — a troca vira `edicao.json` → `zooms_forcados` ao refazer; "Outras opções pra este quadro" (outras mídias do `midias.json` + `trechos[i].alternativas`, calculadas pelo servidor) — a escolha dela fica em `storyboard.trocas` e o Claude aplica antes de refazer |
| — | **Dashboard único** (`http://localhost:8787` e `/video/<slug>`, a mesma `motor/video.html`) | abrir no navegador dela | lista "Meus vídeos" sempre do lado (`/api/meus-videos`: o que cada vídeo precisa dela, a etapa de 12, link pra aba certa `?aba=`); sem vídeo escolhido, a lista grande no meio; a página antiga em `/antigo` |
| — | **Prévia de cada lugar** (aba Mídias) | `$PY motor/midias_quadros.py $PJ` (o `midias_miniaturas.py` roda no fim) | quadro dela no meio do trecho (`cache/midias/quadro_<id>.jpg`), recorte na tela verde, caixa do layout, cantos/sombra/moldura do padrão (`estilo`: só arredonda se o padrão tiver `raio_pct`), legenda e tempo no `midias.json`; aviso no topo da aba (prévia aproximada, encaixe exato no storyboard); "Jeito de mostrar" embaixo da prévia: estilos de `padrao.json` → `estilos_painel` (`l.estilos`), escolha em `estilo_escolhido` (o `storyboard.py` confere se foi aplicada no `edicao.json`); lugar de grupo (três faixas, logos juntos) também troca: o grupo vira um lugar só (o 1º recebe as opções, `veio_de`; os outros ficam `oculto_por`); rodar de novo quando o plano mudar; thumbnail do YouTube aparece inteira e, no celular, no layout `thumbnail_youtube` do padrão (o `montar_layouts.py` faz igual no vídeo) |
| — | **Print de matéria em português** | `motor/print_site.py <url> <saida.png>` traduz a página pro português antes do print (texto da página trocado no lugar, mesma diagramação); `--sem-traduzir` pula |
| — | **"+" da aba Mídias** | ela manda foto/vídeo do computador pra um lugar: `POST /api/projeto/<slug>/midias/<lugar>/arquivo` (corpo = o arquivo, `X-Nome` = nome) → `insercoes/<bruto>/`, miniatura em `cache/midias/<lugar>_seu<n>.jpg`, opção `"seu": true` já escolhida |
| — | **Conferência do painel** | `$PY motor/midias_conferir.py $PJ` (roda no fim do `midias_miniaturas.py`): tira thumbnail/capa do YouTube, desmarca escolha proibida, avisa título em inglês, Pinterest meme/cartaz, matéria sem tradução, lugar com < 2 opções |
| — | **Área segura do celular** | `config.AREA_SEGURA` + `config.tela_segura(S)`: margens do Reels pra todo padrão (vídeo 9:16); usada por `gerar.py`, `gerar_layouts.py`, `montar_layouts.py` e `servidor.py` |
| — | **Corte pelo tom (só padrão com `cortes.detector: "tom"`, o basico)** | `$PY motor/cortar_pausas.py $PJ <bruto>` grava o `cortes.json` pelo detector de tom (`voz_tom.py`); depois do A-roll transcrito e do `respiros.py`, `$PY motor/sincronizar.py $PJ` acerta o começo de cada palavra pela voz. Legendas do basico: `legendas.py` chama o `legendas_blocos.py` (blocos, destaques, `--destaques`) |
| — | **Respiros e pausas que sobraram** | `$PY motor/respiros.py $PJ [--aplicar]` depois do A-roll transcrito: corta no vídeo cortado pausas/respiros acima de `ritmo.pausa_corte_s` do padrão (pelos espaços entre palavras e pelo som), ajusta todos os tempos (transcrição, edicao, midias, rosto, recorte) e confere as palavras |
| — | **Legenda: blocos simples longos** | `$PY motor/legenda_divide.py $PJ` divide o bloco simples que passar de `legenda.palavras_max` do padrão (os geradores chamam sozinhos) |
| — | **Conferência automática** | `$PY motor/conferir_video.py $PJ [--corrigir]` regras na montagem pronta → `cache/conferencia.json` (o `painel.py pronto` recusa com problema aberto; `--mesmo-assim`) |
| — | **Teste das regras** | `$PY motor/testar.py` (roda sozinho pelo hook depois de mudar o motor ou um padrão); regras em `motor/regras.py` |
| — | **Limpeza do disco** | `$PY motor/limpar.py [--mostrar]` só o que o motor criou e não serve mais |
| — | **Aviso do computador** | `$PY motor/avisar.py "título" "texto"` (o `painel.py pronto` chama sozinho) |
| — | **Biblioteca de mídias** | `$PY motor/biblioteca_midias.py guardar $PJ` (o entregar faz) · `buscar $PJ "tema"` antes de buscar na web |
| — | **Busca no Pinterest** | `$PY motor/busca_pinterest.py "busca 1" "busca 2" --n 6 --json saida.json --folha folha.jpg` — sem navegador; imagem cheia (`i.pinimg.com/originals`) + @ do perfil + folha numerada pra conferir; todo lugar do painel recebe 2–3 opções do Pinterest além do YouTube |
| — | **Player das mídias** (tela inteira) | `motor/player.js`, servido em `/player.js`; `MidiaPlayer.abrir({lugar, opcoes, k, escolhida, escolher})` | × fora do vídeo, Esc, clique fora; setas ‹ › entre as opções do lugar; "Escolher este"; Shorts em pé; começa no `trecho`/`inicio` da opção |
| — | **Claude trabalhando** (pílula de cima + cartão de espera na aba) | `$PY motor/painel.py $PJ trabalhando <aba> "<o que>" "<quanto falta>"` · `... pronto` | `painel.json` → `trabalhando`; sai sozinho no `painel.py <etapa>`. O Próximo da página vai sempre pra etapa seguinte (cartão de espera se não estiver pronta); a Semana fica sempre liberada |
| — | **Página do vídeo** (uma só, abas Plano · Mídias · Storyboard · Preview · Entrega) | abrir uma vez `http://localhost:8787/video/<slug>`; avisar etapa nova: `$PY motor/painel.py $PJ <etapa> "<aviso>"` | `painel.json` (etapa, aviso, comentários e aprovações). Comentários também por voz: botão 🎤 em cada caixa (`motor/ditado.js`, servido em `/ditado.js`) |
| 7 | Recorte da pessoa | `npx hyperframes remove-background $PJ/composicao/assets/aroll.mp4 -o $PJ/cache/subject.webm` | `cache/subject.webm` |
| 8 | Mapa do rosto (completo; o storyboard usa `--rapido`) | `$PY motor/rosto.py $PJ/composicao/assets/aroll.mp4 $PJ/cache/subject.webm $PJ/cache/rosto.json` | `cache/rosto.json` (Mac: Apple Vision; Windows: pele no recorte — escolhido sozinho) |
| 8b | Só ela no recorte (tira outras pessoas; Mac: Apple Vision) | `$PY motor/recorte_pessoa.py $PJ` | `cache/subject.webm` (original em `subject_todos.webm`) |
| 9 | Camadas (fundo mesclado, texto atrás) — num padrão com layouts, monta os layouts (`montar_layouts.py`) | `$PY motor/compor_camadas.py $PJ` | `composicao/assets/aroll_comp.mp4` |
| 10 | Composição (legendas, palavras-chave, cards, título, logo) — num padrão com layouts, `gerar_layouts.py` | `$PY motor/gerar.py $PJ` | `composicao/index.html` |
| 11 | Validar e conferir | `npx hyperframes check` e `npx hyperframes snapshot --at ...` em `composicao/` | — |

`npx hyperframes` sempre com a versão de `config.py` (`hyperframes@{HYPERFRAMES_VERSION}`), nunca `@latest`. O projeto HyperFrames (`composicao/`) é criado com `npx hyperframes init composicao --example blank --resolution portrait --non-interactive --skill general-video`. Legendas: `motor/legendas.py $PJ --gravar` (limites do padrão; revisar a grafia antes de gravar).

**Modo narrado** (padrão com `"modo": "narrado"`, o produzido): só a voz, imagens em tela cheia trocando com a fala. `$PY motor/narrado.py $PJ` faz o plano (trocas de imagem no começo das palavras, rodízio das imagens de cada assunto, movimento, blocos de legenda de até 3 palavras) a partir de `edicao.json` → `assuntos` + `especiais` e do `midias.json` (um lugar por assunto); `trocas` aplica as trocas do storyboard (`midias_fixas`). `compor_camadas.py` chama o `montar_narrado.py` (vídeo a 8 imagens/s em 24 no produzido — o "travadinho", `travado.fps_efetivo` —, zoom de entrada, deslize, aproximação lenta, tela de cor com textura e contador, colagem, print do perfil, som) e o `gerar.py` chama o `gerar_narrado.py` (legenda que aparece palavra por palavra no lugar final). O storyboard faz os dois sozinho.

**Legenda composta** (palavras em 3 tamanhos, encaixadas pelo desenho das letras): `motor/legenda_composta.py` — `compor(grupos, cfg, fonte)` (grupos de frase com (texto, nível 0/1/2); `ler("o que a_maioria|1 / não sabe|2")` monta a entrada) devolve as linhas com tamanho e posição; valores em `padrao.json` → `legenda.composta`. Usada pelo `gerar_layouts.py`.

**Refaz só o que mudou:** `montar_layouts.py` reaproveita os pedaços de `cache/segmentos/` e `storyboard.py` os quadros de `cache/quadros/` cuja chave (tudo que entra neles) não mudou; os que não são mais usados saem sozinhos.

**Outras opções do storyboard:** `motor/midias_miniaturas.py $PJ --guardar-opcoes` (depois do "Enviar escolhas") guarda as fotos, logos e prints não escolhidos em `insercoes/<bruto>/outras-opcoes/`; o `storyboard.py` para se uma troca escolhida por ela (`storyboard.trocas`) ainda não foi aplicada.

**Efeitos sonoros** (`motor/efeitos_sonoros.py`, chamado pelo `montar_layouts.py`): só com `edicao.json` → `"efeitos_sonoros": true`; gatilhos, sons e limites em `padrao.json` → `audio.efeitos_sonoros`; sons de `_audio/efeitos/` pelo começo do nome; escolhas dela no storyboard em `efeitos_forcados`; sons de cada cartão em `cache/efeitos.json`.

**Padrão com layouts** (ex.: amanda-dinamico; `padrao.json` → `layouts` e `edicao.json` → `trechos`): `compor_camadas.py` chama `montar_layouts.py` (vídeo de cada trecho pelas `camadas` do layout, recorte pelo rosto, jump cuts, música só confirmada, LUFS) e `gerar.py` chama `gerar_layouts.py` (legendas, textos, flash branco, final preto). Formato do `edicao.json`: PLAYBOOK §8 do padrão. Antes do recorte: `montar_layouts.py $PJ --rascunho` (o storyboard faz sozinho).

**Efeito negativo** (letras invertem as cores do vídeo atrás): por palavra-chave (`"efeito": "negativo"`) ou por legenda (`edicao.json` → `"legendas_negativo": [índices de "legendas"]`); só vale se o padrão tiver `recursos.efeito_negativo`.

`config.py` carrega tudo; `Projeto(pasta)` expõe `S` (padrão), `M` (marca), `p` (projeto), `edicao()`, `lut()`, `fundo_mesclado()`, `zoom()`.
