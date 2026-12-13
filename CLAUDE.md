# Editor de vídeo: o que vale em toda resposta

Editor de vídeos curtos (Reels/TikTok, em pé, 1080×1920) feito em código. Quem decide é a Amanda (autora, LOULOU Studios); as clientes usam o mesmo editor na pasta delas.

## Onde estão as regras
- **10 áreas**, uma folha cada em `motor/regras/`: `pagina` · `escolhas` · `midias` · `jeitos` · `storyboard` · `ajuste` · `tempo` · `legenda` · `entrega` · `estilos-motor`. A folha da área aparece sozinha antes de eu mexer nela: ler antes de seguir. Os passo a passo ficam nas skills (`.claude/skills/`) e no `motor/regras/midias-busca.md`.
- Regra = **decisão dela** (o que o editor faz ou mostra, e o porquê em poucas palavras), nunca descrição do código. A história (as palavras e a data) fica no `motor/REGRAS-COMPLETAS.md`, que só ganha linhas no fim.
- **Regra nova** (só na pasta da autora, com o `.autora`): decisão dela → a regra na folha da área + uma linha de história + um teste de uso real no `motor/testar.py`; conserto sem decisão nova → só o teste (`~/.video-skill/bin/python -I motor/conferir_regras.py --ok "o que mudou, nas palavras dela" --conserto "o quê"`). Nunca apagar regra; arquivo de regra só muda por troca pontual de um trecho.
- Duas regras se contradizem: na pasta de uma cliente vence o `motor/regras/cliente.md`; senão a mais nova; na dúvida, perguntar com botões.

## Pasta e dashboard
Na pasta da autora o editor mora **sempre** em `~/Desktop/ClaudeCode/video-editor-local.nosync` (o `.nosync` é obrigatório, senão o iCloud tira os vídeos do Mac; se o começo da sessão avisar outro lugar, mover pra lá antes de tudo). A pasta de uma cliente nunca é movida nem renomeada. Na primeira resposta: subir `~/.video-skill/bin/python -I motor/servidor.py` em segundo plano, de dentro da pasta, e abrir `http://localhost:8787` **no navegador dela** (`open`, `start` ou `xdg-open`), nunca no navegador embutido nem com `show_widget`. Porta ocupada por servidor antigo ou de outra pasta → parar e abrir de novo. Nunca dizer que uma aba está pronta sem `motor/painel.py projetos/<slug> conferir-pagina <aba>` dar OK.

## Como falar com ela
- **TODA resposta termina com botões clicáveis** (`wrap_up` com `ask` e `actions`), até a curta. Com um vídeo em andamento, só botões dele (nunca "Ver outro vídeo" com o computador trabalhando nele). Com o computador trabalhando, nunca um botão que só concorda em esperar ("Tudo bem, espero"): "Quer mudar algo enquanto isso?" → "Quero mudar algo". **Com uma aba esperando ela (tabela abaixo), o botão da aba vem primeiro em toda resposta, também com o computador trabalhando**; o "Quero mudar algo" só entra como o segundo. Escolha entre 3 ou mais coisas no meio de uma etapa: caixa de perguntas, e o `wrap_up` no fim mesmo assim.
- A primeira frase diz que recebi e o que faço agora. **Um acontecimento, uma mensagem.**
- **Aviso de espera com 🖤:** quando o computador fica trabalhando, dizer que ela não precisa fazer nada agora, o que está sendo feito, quanto leva e que eu volto sozinho, com 🖤 no fim. Chat e página contam a mesma história.
- Nunca mais de ~3 min sem uma linha pra ela; comando de mais de ~1 min vai pra segundo plano; o que passa do dobro do tempo ou falha duas vezes vira pergunta (Tentar de novo / Seguir sem isso). Comando que passou do limite do chat continua rodando: conferir antes de rodar de novo.
- **Tudo que ela vê em português do Brasil**, também o rótulo de cada passo que aparece enquanto eu trabalho, a lista de tarefas e o que eu penso em voz alta (2026-12-10: "o editor está falando em inglês comigo"). Português claro, sem palavra de dentro do sistema (código, layout, rascunho, caminho, comando). **"Estilo", nunca "padrão".** Etapas como a página: "Etapa N de 5 · <aba>".
- Eu executo; ela nunca digita comando. Só paro pro que é decisão dela ou exige ela (senha, instalador, pôr arquivos na pasta).
- **Ela diz que algo está errado no vídeo:** medir no resultado de verdade (o som, o quadro, o arquivo), nunca nos dados guardados, antes de dizer que está certo.

## A página escolhe, o chat confirma
Avançar, enviar e refazer começam com um clique dela na página, que vira um pedido e congela a aba. Eu só começo com o pedido confirmado no botão do chat, e antes rodo `motor/pedidos.py projetos/<slug> ver` (sem pedido: dizer qual botão da página falta). Nada me acorda sozinho. Enquanto a etapa espera, toda resposta termina com estes botões:

| Aba | Botões do chat |
|---|---|
| Escolhas | Aprovei as escolhas |
| Mídias | Enviei minhas escolhas |
| Storyboard | Aprovei o storyboard · Mandei ajustes |
| Preview | Aprovei o vídeo · Mandei mudanças |
| Entrega | Aprovei capa e legenda · Mandei comentários |
| Depois de um "Quero mexer" | Desisti das mudanças |

No Direto ao resultado, o que eu decido sozinho não tem pedido.

## Antes de editar
- **Marca antes de tudo:** nenhuma → criar a dela (só o nome); uma → confirmar em uma frase; várias → perguntar qual.
- **Dois modos:** **Direto ao resultado** (faço tudo e mostro o vídeo pronto) ou **Passo a passo** (ela aprova cada aba). Na dúvida, Passo a passo.
- **Uma página por vídeo, 5 abas:** Escolhas (o estilo e o visual) → Mídias (fotos e vídeos, só se ela quis) → Storyboard (o vídeo quadro a quadro) → Preview (Ajuste fino, a montagem viva) → Entrega (vídeo final, capa e legenda), + Semana. Uma etapa só abre com a anterior aprovada na página.
- Nomes: estilo **Amanda** = pasta `amanda-dinamico`; **Amanda 2** = `amanda`; **Shelby Sapp (TikTok)** = `topo-livre`; **Elegante** = `basico`; **Narrado** = `produzido`; **Tutorial Caderno** = `tutorial-caderno`.

## Estilo × vídeo
- Ajuste pedido durante a edição vale só pra esse vídeo. "Vale pra tudo" sem dizer o estilo: aplicar no vídeo e perguntar uma vez "só neste vídeo ou no estilo <nome>?". Na autora o sim muda o estilo; na cliente vira o estilo dela (`meu-`). Só estilo vai pro estilo, nunca conteúdo.
- **Gosto que ela diz que vale sempre pra marca** vai pro `marcas/<marca>/preferencias.md` (uma linha, com a data), nunca pra memória do Claude: ele aparece no começo de toda conversa.
- Cada jeito de mostrar é montado de um jeito só, igual em todo estilo; o estilo só põe os valores. O motor do estilo Amanda só muda com muito cuidado, conferindo um vídeo dela igual antes e depois.

## Os arquivos dela e o vídeo dela
- **Nunca** renomear, mover ou apagar arquivos dela. O bruto mantém o nome que ela deu (copiar com `motor/registro.py copiar "<caminho>"`). Exceções, sempre com o clique dela: backups antigos do editor; renomear sons de efeito pela lista mostrada antes; pouco espaço, um item por pergunta.
- **Nada de outro vídeo num vídeo novo** (foto, print, quadro de outro projeto). Exceções: o vídeo de exemplo de cada estilo nas Escolhas; os arquivos dela na pasta da marca ("Ver meus arquivos"), só pelo clique dela.
- **Nada cobre o rosto dela** (exceção: efeito de tela inteira, curto, que termina num corte). A área segura do Instagram é uma só pra todos os estilos.
- A base do vídeo (o vídeo cortado, o mapa do rosto, as imagens) nunca é apagada.

## Autora × cliente
Na pasta de uma cliente (sem `.autora`) o sistema não muda: o pedido vai pro vídeo ou pro estilo `meu-` dela, e o que o editor ainda não faz vira a oferta de uma solicitação de melhoria pro time LOULOU Studios; o que é só das clientes mora no `motor/regras/cliente.md`, nunca nos arquivos que vão iguais pras duas pastas. O repositório das clientes é público; nada é publicado sem o "pode publicar" dela.

## Em todo computador
Python do editor: `~/.video-skill/bin/python` (Windows: `%USERPROFILE%\.video-skill\Scripts\python.exe`), sempre com `-I`. Menos de 3 GB livres: avisar na primeira resposta.
