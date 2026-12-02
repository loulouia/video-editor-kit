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
| `$PY motor/escolhas_iniciais.py $PJ [segundo] [--gancho "t1" "t2" "t3"]` | aba Escolhas sem esperar os cortes: padrão, filtros (10 s do vídeo dela rodando no celular, no momento da frase da legenda), música, efeitos, fotos e vídeos, opcionais (`padrao.json` → `opcionais_escolha`); com `--gancho`, os títulos sugeridos (respostas dela continuam marcadas) |
| `$PY motor/escolhas_iniciais.py $PJ --automatico <estilo> --midias sim\|nao [--gancho "t1" "t2"]` | Direto ao resultado: as mesmas perguntas já respondidas pelo Claude (o estilo, o 1º título, sem música, a escolha de fábrica, opcionais nenhum, efeitos sonoros só com sons) e gravadas pelo `plano.py automatico` |
| `$PY motor/entregar.py $PJ` | render (`--gpu`, andamento real na página) → `editados/` + botão Baixar na aba Entrega → versão → limpeza → cópia de segurança por trás (rodar em segundo plano) |
| `$PY motor/entrega_fundo.py $PJ` | cópia de segurança (e, nas clientes, a subida pro Drive) por trás, com o andamento na aba Entrega |
| `$PY motor/diagnostico.py [<slug> …] [--dias N]` | pacote de diagnóstico pra autora: zip na pasta Downloads com os arquivos de texto dos vídeos, a lista de todos os arquivos, as conversas desta pasta e o computador (sem vídeo, foto, som, marca, chave nem código); só lê |
| `sh motor/python.sh -I motor/<x>.py` | o Python do editor em qualquer computador (Mac, Windows, plano B), usado por todos os avisos automáticos |
| `sh motor/sem_python.sh inicio\|regras` | quando nenhum Python abre: diz ao Claude o que falta neste computador e como consertar (configurar, passo 4); na cliente, o sistema não muda enquanto isso |
| `$PY motor/espaco.py ver` / `liberar <id>` / `lixeira "<caminho>"` / `esvaziar-lixeira` | espaço livre e o que dá pra apagar (do editor ou dela, só com o sim dela) |
| `$PY motor/post.py $PJ candidatos` · `capa <nº> "Título"` · `legenda <arquivo.txt>` | capa e legenda do post (aba Entrega): 12 quadros candidatos do bruto, capa no estilo do padrão (`padrao.json` → `capa`, fora do rosto, dentro do 4:5 do perfil), legenda escrita com `marcas/<marca>/legenda.md`; em `projetos/<slug>/entrega/`; a legenda também em `editados/` ao lado do vídeo (a capa não, por enquanto: `CAPA_NOS_EDITADOS`) |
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
| 2 | Propor cortes de pausa (pela energia do som, ~1 s) | `$PY motor/energia.py $PJ $B --sugerir --gravar` | `cortes.json` (+ repetição e início falso à mão) |
| 3 | **Validar cortes pela energia do áudio** | `$PY motor/energia.py $PJ $B` (`--perfil de ate` pros duvidosos) | relatório OK/⚠️ |
| 4a | **Filtros** (aba Escolhas): miniatura do vídeo dela em cada filtro do padrão + a pergunta pronta | `$PY motor/filtros.py $PJ [segundo]` | `escolhas/filtros/<id>.jpg`; o escolhido vai em `projeto.json` → `"filtro"` e entra no `cortes.py` e no `post.py` |
| 4 | Medir se o bruto está lavado (direto ao resultado) | `$PY motor/medir_cor.py $B` | JSON `lavado` |
| 4b | Gerar LUT de cor de um padrão (só ao criar padrão) | `$PY motor/grading.py --bruto $B --ref ... --saida padroes/<p>/cor/x.cube --comparar x.jpg` | `.cube` + comparação |
| 5 | A-roll: cortes + aceleração + cor | `$PY motor/cortes.py $PJ $B` (a imagem de cada gravação lida uma vez; `--um-por-um` lê pedaço por pedaço, como antes; 1º corte da preparação: `--rascunho`, o mesmo corte com a imagem pequena; o `respiros.py --aplicar` faz o de verdade) | `composicao/assets/aroll.mp4` |

**Vídeo gravado em mais de um arquivo** (ex.: a câmera dividiu em C0285 + C0286): `projeto.json` → `"brutos": ["C0285.MP4", "C0286.MP4"]`, na ordem. Também vale pra vários vídeos gravados separados que ela quer num só (a pergunta do começo: skill `video-editor-verificar`, passo 4). **Começar:** `$PY motor/registro.py iniciar "<1ª parte>" <estilo> <marca> --partes "<2ª>" "<3ª>"` (grava o `"brutos"` na ordem; cada parte aparece como "parte do vídeo …"). Depois os mesmos comandos de sempre: `transcrever.py $PJ <1ª parte> bruto` transcreve cada parte e emenda os tempos (cada parte pela duração dela, a mesma conta do `cortes.py`) num `transcricao/bruto.words.json` só; `energia.py` e `cortar_pausas.py` usam sozinhos o som emendado (`config.som_da_gravacao` → `cache/bruto_audio.wav`, refeito se as partes mudarem); `cortes.json` usa o tempo emendado; `cortes.py` lê os arquivos direto de `brutos/` (nada é copiado nem criado lá) e aceita partes de aparelhos diferentes (tamanho, quadros por segundo e som diferentes). Os quadros da capa (`post.py candidatos`) e o tempo previsto da página saem de todas as partes. A prévia das Escolhas e os filtros usam a 1ª parte. Mover no Ajuste fino leva um trecho de uma parte pra antes de outra, como numa gravação só.

| 5b | Painel de mídias (opções de imagem/vídeo pra ela escolher) | `$PY motor/midias_miniaturas.py $PJ` → aparece sozinho na aba Mídias da página do vídeo (nunca abrir `/midias/<slug>` numa aba nova) | miniaturas em `cache/midias/`; escolhas em `midias.json`. O painel se atualiza sozinho (consulta `/api/projeto/<slug>/midias/versao` a cada 2 s); miniatura refeita sozinha quando o link da opção muda (`--refazer` pra refazer todas) |
| 5c | Print de notícia/site (recorte real no celular: logo → manchete, subtítulo, autor, data) | `$PY motor/print_site.py <url> <saida.png>` | PNG 1170 px (usado pelo painel de mídias) |
| 10b | **Preview** (só com o storyboard aprovado pelo botão da página) | `$PY motor/preview.py $PJ` (sem render; `--mp4` só se precisar de um arquivo) | `composicao/preview.json` + aba Preview (a montagem viva) |
| 6 | Conferir o A-roll | `$PY motor/transcrever.py $PJ $PJ/composicao/assets/aroll.mp4 aroll` | `transcricao/aroll.words.json` |
| 6a | **Escolhas (aprovação na aba Escolhas; o plano detalhado fica em "Ver o plano completo")** | `$PY motor/plano.py $PJ perguntas <perguntas.json> "aviso"` · `... automatico <perguntas.json>` (direto ao resultado) · `... ler` | aba Escolhas da página do vídeo (`painel.json` → `plano`): tabela do `edicao.json`, perguntas (gancho → música → opcionais do padrão), comentários, posição na tela verde, botão Aprovar escolhas; o `storyboard.py` recusa sem as escolhas aprovadas e sem as mídias enviadas |
| 6b | **Storyboard (aprovação antes de montar)** | `$PY motor/storyboard.py $PJ` (`--folha` também gera o .jpg) | aba Storyboard da página do vídeo (`storyboard/momentos.json`): um cartão por corte (de `cache/layouts.json`), avisos de ritmo do padrão no topo; nos quadros dela falando, botões de zoom (do corte e animado) — a troca vira `edicao.json` → `zooms_forcados` ao refazer; "Outras opções pra este quadro" (outras mídias do `midias.json` + `trechos[i].alternativas`, calculadas pelo servidor) — a escolha dela fica em `storyboard.trocas` e o Claude aplica antes de refazer |
| — | **Dashboard único** (`http://localhost:8787` e `/video/<slug>`, a mesma `motor/video.html`) | abrir no navegador dela | lista "Meus vídeos" sempre do lado (`/api/meus-videos`: o que cada vídeo precisa dela, a etapa de 12, link pra aba certa `?aba=`); sem vídeo escolhido, a lista grande no meio |
| — | **Prévia de cada lugar** (aba Mídias) | `$PY motor/midias_quadros.py $PJ` (o `midias_miniaturas.py` roda no fim) | quadro dela no meio do trecho (`cache/midias/quadro_<id>.jpg`), recorte na tela verde, caixa do layout, cantos/sombra/moldura do padrão (`estilo`: só arredonda se o padrão tiver `raio_pct`), legenda e tempo no `midias.json`; aviso no topo da aba (prévia aproximada, encaixe exato no storyboard); "Jeito de mostrar" embaixo da prévia: estilos de `padrao.json` → `estilos_painel` (`l.estilos`), escolha em `estilo_escolhido` (o `storyboard.py` confere se foi aplicada no `edicao.json`); lugar de grupo (três faixas, logos juntos) também troca: o grupo vira um lugar só (o 1º recebe as opções, `veio_de`; os outros ficam `oculto_por`); rodar de novo quando o plano mudar; thumbnail do YouTube aparece inteira e, no celular, no layout `thumbnail_youtube` do padrão (o `montar_layouts.py` faz igual no vídeo) |
| — | **O trecho que ela escolheu num vídeo** (player da aba Mídias) | `$PY motor/midias_trecho.py $PJ` (baixa o pedaço de cada vídeo escolhido com `inicio_dela` ainda não baixado e troca no vídeo; `--ver` só lista; o `storyboard.py` recusa enquanto faltar) |
| — | **Print de matéria em português** | `motor/print_site.py <url> <saida.png>` traduz a página pro português antes do print (texto da página trocado no lugar, mesma diagramação); `--sem-traduzir` pula |
| — | **"+" da aba Mídias** | ela manda foto/vídeo do computador pra um lugar: `POST /api/projeto/<slug>/midias/<lugar>/arquivo` (corpo = o arquivo, `X-Nome` = nome) → `insercoes/<bruto>/`, miniatura em `cache/midias/<lugar>_seu<n>.jpg`, opção `"seu": true` já escolhida |
| — | **Conferência do painel** | `$PY motor/midias_conferir.py $PJ` (roda no fim do `midias_miniaturas.py`): tira thumbnail/capa do YouTube, desmarca escolha proibida, avisa título em inglês, Pinterest meme/cartaz, matéria sem tradução, lugar com < 2 opções |
| — | **Aviso automático das regras** | `motor/lembrar_regras.py` (hook `PreToolUse`, sozinho): antes de ler, editar ou rodar algo de uma área, mostra as regras dela (`motor/regras/<área>.md`, ou os títulos do `motor/REGRAS-COMPLETAS.md`); áreas em `motor/regras/areas.json`; `--zerar` no começo da sessão |
| — | **Gravar sem apagar o trabalho do outro** | `motor/json_seguro.py` (biblioteca, sem comando): `trava`, `ler` (nunca `{}` de arquivo pela metade), `gravar` (de uma vez), `editar` (trava + relê + grava) e `juntar3(base, minha, atual)`; pro `midias.json`, `midias_arquivo.salvar_juntando(arq, base, minha)` |
| — | **Comentários da aba Mídias** | `$PY motor/midias_pedidos.py $PJ ver` · `comecar` (liga o aviso com o tempo de verdade, ~1,5 min por comentário) · `acrescentar <lugar> <opcoes.json> ["resposta"]` · `responder <lugar> "texto"`: atende só os momentos comentados (opções novas no fim da lista, etiqueta "nova"; miniatura, conferência e prévia só dele com `--so`) |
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
| — | **Página do vídeo** (uma só, abas Plano · Mídias · Storyboard · Preview · Entrega) | conferir antes de dizer que abriu: `$PY motor/painel.py $PJ conferir-pagina <aba>` (OK ou PARADO com o motivo: painel parado, de outra pasta, vídeo ou aba que falta, pedido preso em "O Claude começou"; o `pronto` confere o mesmo); abrir uma vez `http://localhost:8787/video/<slug>`; avisar etapa nova: `$PY motor/painel.py $PJ <etapa> "<aviso>"` | `painel.json` (etapa, aviso, comentários e aprovações). Comentários também por voz: botão 🎤 em cada caixa (`motor/ditado.js`, servido em `/ditado.js`) |
| 7 | Recorte da pessoa | `npx hyperframes remove-background $PJ/composicao/assets/aroll.mp4 -o $PJ/cache/subject.webm` | `cache/subject.webm` |
| 8 | Mapa do rosto (completo; o storyboard usa `--rapido`) | `$PY motor/rosto.py $PJ/composicao/assets/aroll.mp4 $PJ/cache/subject.webm $PJ/cache/rosto.json` | `cache/rosto.json` (Mac: Apple Vision; Windows: pele no recorte — escolhido sozinho) |
| 8b | Só ela no recorte (tira outras pessoas; Mac: Apple Vision) | `$PY motor/recorte_pessoa.py $PJ` | `cache/subject.webm` (original em `subject_todos.webm`) |
| 9 | Camadas (fundo mesclado, texto atrás) — num padrão com layouts, monta os layouts (`montar_layouts.py`) | `$PY motor/compor_camadas.py $PJ` | `composicao/assets/aroll_comp.mp4` |
| 10 | Composição (legendas, palavras-chave, cards, título, logo) — num padrão com layouts, `gerar_layouts.py` | `$PY motor/gerar.py $PJ` | `composicao/index.html` |
| 11 | Validar e conferir | `npx hyperframes check` e `npx hyperframes snapshot --at ...` em `composicao/` | — |

`npx hyperframes` sempre com a versão de `config.py` (`hyperframes@{HYPERFRAMES_VERSION}`), nunca `@latest`. O projeto HyperFrames (`composicao/`) é criado com `npx hyperframes init composicao --example blank --resolution portrait --non-interactive --skill general-video`. Legendas: `motor/legendas.py $PJ --gravar` (limites do padrão; revisar a grafia antes de gravar).

**Legenda igual no celular e no vídeo (porta única):** a divisão da legenda simples é `motor/legendas_texto.py` → `dividir` (usada pelo `legendas.py` e pelo servidor); a legenda em blocos sai do próprio `motor/legendas_blocos.py` (`$PY motor/legendas_blocos.py $PJ --json` imprime os blocos sem gravar; `VE_PADRAO_FIXO=<padrao.json>`, `VE_LEGENDA_ESTILO=<divisão>` e `VE_PALAVRAS=<palavras.json>` escolhem o estilo, a divisão e a fala); a conta das linhas é `motor/legenda_pp.py` → `ajustar_linhas` (vídeo) = `motor/legenda_pp.js` → `ajustarLinhasPP` (celular), e o encaixe das linhas é `motor/legenda_pp.js` → `capLayoutPP`, embutido pelo `gerar.py` e carregado pela página em `/legenda_pp.js`. Mudou uma conta, muda nos dois arquivos `legenda_pp` (o `testar.py` confere que dão o mesmo resultado). O servidor (`motor/servidor.py`) se reinicia sozinho quando o código dele ou do motor que ele carregou muda (`vigiar_codigo`), sem trabalho rodando e com o código novo sem erro.

**Modo narrado** (padrão com `"modo": "narrado"`, o produzido): só a voz, imagens em tela cheia trocando com a fala. `$PY motor/narrado.py $PJ` faz o plano (trocas de imagem no começo das palavras, rodízio das imagens de cada assunto, movimento, blocos de legenda de até 3 palavras) a partir de `edicao.json` → `assuntos` + `especiais` e do `midias.json` (um lugar por assunto); `trocas` aplica as trocas do storyboard (`midias_fixas`). `compor_camadas.py` chama o `montar_narrado.py` (vídeo a 8 imagens/s em 24 no produzido — o "travadinho", `travado.fps_efetivo` —, zoom de entrada, deslize, aproximação lenta, tela de cor com textura e contador, colagem, print do perfil, som) e o `gerar.py` chama o `gerar_narrado.py` (legenda que aparece palavra por palavra no lugar final). O storyboard faz os dois sozinho.

**Legenda composta** (palavras em 3 tamanhos, encaixadas pelo desenho das letras): `motor/legenda_composta.py` — `compor(grupos, cfg, fonte)` (grupos de frase com (texto, nível 0/1/2); `ler("o que a_maioria|1 / não sabe|2")` monta a entrada) devolve as linhas com tamanho e posição; valores em `padrao.json` → `legenda.composta`. Usada pelo `gerar_layouts.py`.

**Refaz só o que mudou:** `montar_layouts.py` reaproveita os pedaços de `cache/segmentos/` e `storyboard.py` os quadros de `cache/quadros/` cuja chave (tudo que entra neles) não mudou; os que não são mais usados saem sozinhos.

**Outras opções do storyboard:** `motor/midias_miniaturas.py $PJ --guardar-opcoes` (depois do "Enviar escolhas") guarda as fotos, logos e prints não escolhidos em `insercoes/<bruto>/outras-opcoes/`; o `storyboard.py` para se uma troca escolhida por ela (`storyboard.trocas`) ainda não foi aplicada.

**Efeitos sonoros** (`motor/efeitos_sonoros.py`, chamado pelo `montar_layouts.py`): só com `edicao.json` → `"efeitos_sonoros": true`; gatilhos, sons e limites em `padrao.json` → `audio.efeitos_sonoros`; sons de `_audio/efeitos/` pelo começo do nome; escolhas dela no storyboard em `efeitos_forcados`; sons de cada cartão em `cache/efeitos.json`.

**Padrão com layouts** (ex.: amanda-dinamico; `padrao.json` → `layouts` e `edicao.json` → `trechos`): `compor_camadas.py` chama `montar_layouts.py` (vídeo de cada trecho pelas `camadas` do layout, recorte pelo rosto, jump cuts, música só confirmada, LUFS) e `gerar.py` chama `gerar_layouts.py` (legendas, textos, flash branco, final preto). Formato do `edicao.json`: PLAYBOOK §8 do padrão. O storyboard nunca sai em rascunho (o recorte é só dos momentos que pedem, feito pela própria montagem).

**Efeito negativo** (letras invertem as cores do vídeo atrás): por palavra-chave (`"efeito": "negativo"`) ou por legenda (`edicao.json` → `"legendas_negativo": [índices de "legendas"]`); só vale se o padrão tiver `recursos.efeito_negativo`.

**Estilos da pessoa** (`motor/estilos.py`): `salvar <slug> "<nome>"` guarda as escolhas de agora da aba Escolhas como estilo (`marcas/<marca>/estilos.json`; a página faz pelo botão "Salvar minhas escolhas como estilo"), `listar <marca>`, `renomear`, `apagar`; `autora` diz se a pasta é a da autora; `nome-meu "<nome>"` dá a pasta de um estilo próprio de cliente (`padroes/meu-<nome>/`); `em-uso`/`apagar-meu` (Lixeira, recusa se um vídeo não entregue usa). Criando um estilo pelo chat: `$PY motor/painel.py $PJ estilo-novo "criando o seu estilo"` (pílula e aviso na aba Escolhas; `""` tira). Estilo da autora que sai da lista: `"aposentado": true` no `padrao.json` (continua valendo pra quem já usa).

**Unir momentos e quadros:** na aba Mídias (`midias.json` → `uniao`, `de0`/`ate0`/`fala0`, `oculto_por`, `veio_de`) o `$PY motor/aplicar_midias.py $PJ` faz um trecho/cartão só e guarda o que era em `edicao.json` → `unioes` (separar devolve); no storyboard (`painel.json` → `storyboard.unir`/`separar`) o `storyboard.py` grava `edicao.json` → `quadros_unidos` e o `montar_layouts.py` não corta dentro.

**Duplicar um pedaço:** `$PY motor/cortar_video.py $PJ duplicar <de> <ate>` (tempos do vídeo de agora): o pedaço entra de novo logo depois dele, com tudo o que é dele, e a cópia fica independente (lugares com nome novo); tudo ou nada. Pela página, o botão Duplicar vira o Salvar e refazer (`video_duplicar` no `ajuste.py executar`).

**Devolver o fim de uma palavra que o corte comeu:** `$PY motor/cortar_video.py $PJ devolver <t>:<s>` (t = fim da palavra no vídeo de agora; s = segundos do bruto, medidos no `energia.py --perfil`): o corte começa s mais tarde e tudo depois anda junto, pela mesma conta do tirar. O começo de uma palavra: `devolver_inicio <t>:<s>` (t = onde a palavra começa). Com um Salvar e refazer esperando: `$PY motor/ajuste.py $PJ devolver fim:<t>:<s> inicio:<t>:<s>` antes do `executar` (entra no mesmo Salvar; o vídeo é montado uma vez só).

**Momento "só a mídia" (o vídeo dela pausa):** `$PY motor/cortar_video.py $PJ inserir` depois do "Enviei minhas escolhas" (e do `midias_trecho.py`), antes do `aplicar_midias.py`: põe no vídeo (ou tira) os momentos "só a mídia" da aba Mídias, só a diferença. Regras: `motor/regras/so-midia.md`.

**Efeito visual num quadro "Só você falando":** gravar em `projetos/<slug>/edicao.json` → `"efeitos_visuais": [{"id", "de", "ate", "params"}]` (id do `motor/efeitos_visuais/catalogo.json`) e rodar `$PY motor/storyboard.py $PJ`; o `gerar.py` põe o efeito acima da cabeça sozinho. Regras: `motor/regras/efeitos-visuais.md`.

**Cortar respiros e pausas mudou na aba Escolhas:** `$PY motor/cortar_video.py $PJ respiros` (depois do `plano.py visual` avisar "REFAZER RESPIROS"): no Não (fala natural) as pausas curtas voltam e tudo anda junto; no Sim o `respiros.py` corta de novo pelo estilo. Regras: `motor/regras/tempo-casos.md`.

**Mover um pedaço do vídeo:** `$PY motor/cortar_video.py $PJ mover <de> <ate> <para>` (o Ajuste fino faz pelo "mover" da faixa Vídeo + Salvar e refazer): ordem em `projeto.json` → `ordem`, A-roll refeito pelo `cortes.py` e tudo ligado ao pedaço vai junto.

**Nada fica só na conversa:** `$PY motor/conferir_regras.py` (o que mudou no sistema sem regra/teste) · `--ok "o que mudou"` registra (recusa sem regra ou sem teste) · roda sozinho no fim de cada resposta (hook Stop) e no começo da sessão; histórico em `motor/HISTORICO-DE-AJUSTES.md`.

**Como cada estilo se apresenta:** `$PY motor/estilo_info.py` (nome e resumo pelo resultado, marcas do que vem junto e a amostra da prévia do celular; lido pela aba Escolhas e pelo `padroes_escolha.py`; nome e resumo em `padroes/<estilo>/padrao.json` → `apresentacao`).

**Legenda separada do caminho sem estilo:** `$PY motor/legenda_livre.py copiar` (refaz `motor/livre/` = originais + adaptações), `guardar` (grava as adaptações feitas na cópia), `conferir` (diz se a cópia ficou diferente da legenda de algum estilo; `--inicio`/`--hook` só na pasta da autora).

**Zooms dinâmicos nos estilos de cartão:** `$PY motor/zooms_dinamicos.py projetos/<slug>` grava ou tira os cortes com zoom (`zooms_forcados` com `"dinamico": true`) conforme `projeto.json` → `"zooms_dinamicos"`; roda sozinho como 1º passo dos estilos de cartão.

**Escolhas sem estilo:** `$PY motor/sem_estilo.py` mostra as opções dos três itens (legenda, zooms, layout) que a aba Escolhas oferece quando ela marca "Sem estilo" (porta única; o sistema = `BASE`).

**Vídeo de exemplo de um estilo:** `$PY motor/exemplo_estilo.py <estilo> <vídeo> [--de S] [--ate S] [--capa S]` (corta ~12 s em `padroes/<estilo>/exemplo/`, o celular das Escolhas mostra com o estilo marcado); `--ver` lista quem tem.

**Estilo novo num vídeo que já existe:** `$PY motor/estilos_em_dia.py $PJ [--ver]` (o servidor roda sozinho ao abrir a página: acrescenta na aba Escolhas o estilo que falta, com a miniatura, o filtro e as perguntas dele; nada do que ela marcou muda).

**Texto na hora no Ajuste fino:** `$PY motor/ajuste.py $PJ previa_texto` (a página chama sozinha pelo `/api/projeto/<slug>/ajuste/previa-texto`): refaz só a camada de texto numa cópia do projeto (`cache/_sombra`) com as mudanças de texto que ainda não estão no vídeo; o vídeo do Ajuste fino mostra a cópia (`/previa-texto/<slug>/index.html`). Nada do projeto de verdade muda. A cópia sai sozinha quando não há mudança de texto, no Salvar e refazer e na limpeza (`limpar.py`, depois de 2 dias).

**Abandonar um vídeo:** `$PY motor/abandonar.py ver|abandonar <slug>` · `voltar "<bruto>"` (projeto e fotos pra Lixeira; bruto e editados ficam).

**Desfazer e Refazer:** na aba Mídias (`midias.html` → `salvar()` com histórico, `HIST_CAMPOS`; botões no título fixo da aba) e no Ajuste fino (`ajGravar()`); ⌘Z/Ctrl+Z e ⌘⇧Z/Ctrl+Y.

`config.py` carrega tudo; `Projeto(pasta)` expõe `S` (padrão), `M` (marca), `p` (projeto), `edicao()`, `lut()`, `fundo_mesclado()`, `zoom()`.

**Outros comandos** (cada um com o uso completo no topo do próprio arquivo):

| Comando | Faz |
|---|---|
| `$PY motor/config.py --instalar-ffmpeg` (`--destino <pasta>`, `--forcar`) | instala o ffmpeg e o ffprobe (fonte oficial, SHA256 conferido) em `~/.local/bin`; já instalado, só diz onde está |
| `$PY motor/pedidos.py $PJ ver` | os pedidos da página esperando a confirmação no chat e o que ela já fez em cada etapa (rodar sempre que ela clica num botão do chat) |
| `$PY motor/pedido_melhoria.py "o pedido nas palavras dela" [--video <slug>] [--porque "…"]` | solicitação de melhoria pro time LOULOU Studios (pasta de cliente, quando o editor ainda não faz o que ela pediu): grava `solicitacao-de-melhoria-<data>.txt` em Downloads e imprime a mensagem pra ela colar na aba Ajuda do GEMZ |
| `$PY motor/pedidos.py $PJ comecar\|atender\|cancelar <id> [--ela-pediu]` (cancelar só com o pedido dela) | o Claude começou / terminou / parou pelo chat (cancelar volta a etapa a como estava antes do clique); `pedidos.py todos` = vídeos com pedido esperando |
| `$PY motor/pedidos.py --hook` (hook `Stop`, sozinho) | no fim de cada resposta: pedido começado sem ninguém trabalhando (página presa em "O Claude começou") não deixa o Claude terminar sem liberar |
| `$PY motor/ajuste.py $PJ executar` | o Salvar e refazer ou a Versão N que ela confirmou no chat, em segundo plano; se ela descartar, para na hora e põe de volta a cópia de antes (segundos; sem espaço pra cópia, no próximo ponto seguro); conversa que parou no meio: rodar de novo volta pra cópia e termina (ou descarta); RODANDO = o trabalho ainda roda; imprime PRONTO (no Voltar: pra qual versão voltou e onde ficou a de antes) / DESCARTADO / ERRO |
| `$PY motor/ajuste.py $PJ remontar` | o Salvar e refazer parou NA MONTAGEM (ERRO, ex.: faltou um pedaço) com as mudanças já no vídeo: monta de novo sem aplicar nada, com a trava e o aviso na página (recusa com outro trabalho rodando); imprime PRONTO / ERRO |
| `$PY motor/ajuste.py $PJ versao_antes <aba>` | o mesmo que o "Quero mexer em …" da página faz (aba: escolhas, midias ou storyboard): com o preview já feito, guarda o vídeo de agora como versão (sem repetir) e o próximo `preview.py` guarda o refeito como versão nova; sem preview, nada |
| `$PY motor/aplicar_filtro.py $PJ` | põe o filtro do `projeto.json` → `"filtro"` no vídeo já cortado (nunca refaz o corte) |
| `$PY motor/velocidade.py $PJ` | o ritmo da fala e a velocidade sugerida de cada estilo (a mesma conta da aba Escolhas) |
| `$PY motor/som.py $PJ` | estilos de cartões: planeja os efeitos pelos momentos e faz a mistura do som (`composicao/assets/aroll_som.mp4`) |
| `$PY motor/capcut.py $PJ` · `--previsao` | o projeto pro CapCut (`entrega/<título>-capcut.zip`, com os avisos) · quanto vai levar |
| `$PY motor/restaurar.py $PJ` · `--montar` | confere a base de um vídeo e refaz o que falta (a partir do bruto e de `insercoes/`) · e depois monta |
| `$PY motor/semana.py ver\|dia <slug> <AAAA-MM-DD>\|tirar <slug>\|trocar <slug1> <slug2>\|postado <slug> [desfazer]` · `chat "<pedido>" "<resposta>"` | o quadro da Semana |
| `$PY motor/previa_som.py $PJ` · `--ver` | refaz a prévia das Escolhas de vídeo antigo sem som (o servidor faz sozinho ao abrir a página) |
| `$PY motor/previa_narrado.py $PJ <estilo>` | a prévia do celular do Narrado (o `filtros.py` faz sozinho) |
| `$PY motor/caderno.py $PJ <spec.json> <pasta> [--de S] [--ate S]` | modo caderno (Tutorial Caderno, em criação): monta a tela dividida (quadro dela em cima, folha creme com título, esquema e marcas à mão no tempo da fala, moldura, legenda) pra prévia. Com só o projeto (`$PY motor/caderno.py $PJ`): monta o vídeo pelo esquema do `edicao.json` → `caderno` (é o que o `gerar.py` chama no estilo de modo caderno; o storyboard mostra um quadro por folha) |
| `motor/voz.py` (sem comando) | acerta o começo de cada palavra pelo som da voz (`voz.alinhar()`, usado pelo `gerar.py`, `gerar_layouts.py` e a conferência) |
