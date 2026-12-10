# Estilos, motor e pacote das clientes

Como o editor é organizado, o que cada estilo é, como ele roda em qualquer computador e o que vai pras clientes. Criar um estilo, passo a passo: skill `video-editor-novo-padrao`. Levar pras clientes: skill `levar-pro-cliente`.

## Motor e estilos
- **Motor = como editar**, igual pra todos. **Estilo = o visual** (valores, PLAYBOOK com os porquês, CHANGELOG, fontes, exemplo). **Marca = quem grava** (nome, fontes, cores, estilos salvos, prompt da legenda do post). **Projeto = um vídeo.**
- **Todo estilo tem a mesma lógica de construção** (decisão dela, 2026-12-04: "todos os estilos tenham a mesma lógica de construção", "removendo complexidade do sistema e do código"): um plano só, uma montagem só (o zoom no vídeo, centrado no rosto), uma composição só, uma lista só de jeitos de mostrar e uma legenda só (o encaixe do estilo Amanda). **O estilo é só valores** (fonte, cores, medidas, tipo de legenda, título, palavras em destaque, lugar do Cartão); nunca um caminho "estilo de cartões". O que só um estilo tem (os momentos especiais do Narrado, a folha do Tutorial Caderno) é uma peça própria chamada pelo mesmo caminho, nunca uma rota separada.
- **Cada jeito de mostrar é montado de um jeito só, igual em todo estilo**; o estilo só põe os valores (decisão dela: pegar o que já funciona e aplicar nos outros). O Cartão do estilo é desenhado por cima do vídeo; os outros jeitos a montagem cola no vídeo. O motor do estilo Amanda só muda com muito cuidado, conferindo um vídeo dela igual antes e depois.
- **Nunca valor visual fixo no motor:** ele lê o estilo. **O estilo só escolhe valores do cardápio** (`.claude/skills/video-editor-novo-padrao/CARDAPIO.md`, decisão dela, 2026-12-04): todo valor de todo estilo está nele e todo item dele o editor lê; explicação vai no PLAYBOOK, nunca como valor.
- **Uma tabela de recursos, igual pra todo estilo**, cada um ligado, desligado ou opcional (ela escolhe nas Escolhas): título do começo · caixa no título · tipo de legenda · palavras em destaque · glow · negativo · flash branco · final preto · texto atrás · fundo mesclado · logo · efeitos · fotos e vídeos · zoom · colagem · tela de cor · print do perfil. Pergunta das Escolhas só aparece pro que o estilo tem.
- **Recurso da página vale pra todo estilo** (Ajuste fino, jeitos, prévias, botões), testado numa cópia de um vídeo de cada tipo.
- **Só estilo vai pro estilo, nunca conteúdo** (fotos, jeito de cada momento, cortes, velocidade, cor daquela gravação, música daquele vídeo).

## Os estilos de hoje
- **Amanda** (`amanda-dinamico`, pronto, o mais completo): legenda com palavras médias e grandes encaixadas (o encaixe de todo estilo), tela verde.
- **Amanda 2** (`amanda`, oficial), **Shelby Sapp (TikTok)** (`topo-livre`, as imagens no alto da tela), **Elegante** (`basico`, pronto, corte e legenda pelo tom da voz): com o Cartão do estilo como jeito de fábrica pra imagem.
- **Narrado** (`produzido`, em criação, **não vai pras clientes**): só a voz, imagens em tela cheia, papel amassado por cima, prévia com "sua imagem aqui".
- **Tutorial Caderno** (`tutorial-caderno`, em criação, vai pras clientes): ela num quadro em cima e a folha embaixo com o esquema que eu escrevo pela fala.
- **Narrado e Tutorial Caderno: sem zoom e sem efeitos.**
- Estilo da autora nunca sai do pacote (pra tirar da lista: aposentado). Estilo de cliente sempre começa com `meu-`; nenhum da autora começa assim.

## Criar ou atualizar um estilo
- **Estilo novo passa pela mesma lente dos estilos de hoje** (decisão dela, 2026-12-04): cada elemento da referência vira um item do cardápio com um valor; o que o cardápio ainda não tem vira **uma opção nova do cardápio, pra todo estilo** (na lista única de jeitos, na legenda única, no contrato dos efeitos), com o teste e a regra, e a pergunta nas Escolhas quando é escolha dela. Nunca código de um estilo só nem caminho separado. Antes de montar, ela vê a tabela elemento → item do cardápio → valor, com o que é "novo no cardápio".
- Marca primeiro. Base = os vídeos editados dela; referências só por elementos isolados, nunca copiar uma referência inteira.
- **Ler cada segundo de cada vídeo**, nunca amostrar. **Comparar sempre medindo no quadro**, nunca a olho.
- Em etapas, com status "em criação"; entregável = a tabela de valores, ela decide; só depois as regras no PLAYBOOK e no estilo.
- Estilo novo já nasce com os jeitos da lista única, a tabela de recursos e as perguntas chegando nos vídeos antigos. O vídeo de exemplo só a autora corta.

## Cor, som e efeitos
- **Filtros** por estilo, escolhidos nas Escolhas, valem pro vídeo inteiro e pra capa; mudou o filtro → só aplicar o filtro. Direto ao resultado: o editor mede e decide (lavado → corrigir).
- **Som:** uma mistura só (voz + música escolhida + efeitos + volume final). **Sem música de fábrica**; música só entra quando ela escolhe.
- **Efeitos visuais:** **de autoria dela**: efeito de outro kit só serve de base (a lógica), reescrito aqui, nunca arquivo, vídeo, som ou aviso de licença de lá. Cada efeito com o seu exemplo em vídeo e os seus sons, ligados de fábrica. O caminho de cada efeito no editor depende só do lugar dele (a camada), nunca do nome do efeito nem do estilo; o contrato único é `motor/efeitos_visuais/CONTRATO.md`. Sem efeito no vídeo, o vídeo sai exatamente igual. Não vão pro CapCut (aviso). Efeito novo: dizer antes a ela o custo (tempo e peso).

## Conferência e testes
- **Regra nova enxuta:** decisão dela → regra na área + uma linha de história + teste de uso real; conserto → só o teste. Regra nunca descreve código.
- Toda regra nova ou erro corrigido ganha teste no mesmo passo; teste falhou = consertar antes de seguir. Os testes rodam também no editor das clientes (nada só da autora derruba um teste) e nunca dependem do espaço livre do computador.
- **Simples primeiro:** um caminho só pra todos os casos; caso especial só quando o caminho único não dá o mesmo resultado.
- Mudança testada numa **cópia** de um vídeo de verdade, apagada no fim; teste que marca algo no vídeo dela é desfeito.
- A conferência automática roda no storyboard e no preview e nada é liberado com problema aberto; o olho do Claude continua obrigatório.

## Nada se perde
- **Ninguém apaga o trabalho do outro:** quem grava relê o arquivo de agora e grava só o que mudou; arquivo pela metade nunca vira vazio. Opção sempre pelo link, nunca pelo número.
- Entrega, Salvar e refazer e CapCut nunca juntos no mesmo vídeo. "Ainda está rodando?" sempre pelo jeito seguro pro Windows (nunca um comando que mata o processo lá).
- Nada refeito à toa: cada passo pula quando nada dele mudou.
- **A base nunca é apagada** (vídeo cortado, mapa do rosto, imagens, decisões); faltou num vídeo antigo, o editor refaz a partir do bruto, procurando cada mídia primeiro na pasta dela.
- Toda mídia feita por mim ou escolhida no Ajuste fino vai também pra pasta de inserções dela.

## Disco
- Cópia de segurança só do que não dá pra refazer (decisões, miniaturas, prints, marcas, estilos dela); vídeos não. Limpeza automática só do que o editor criou e não serve mais, nunca arquivo dela, o que a página mostra ou um vídeo sendo mexido.
- **Pouco espaço (menos de 3 GB):** avisar, aviso fixo no dashboard e a lista do que dá pra apagar; **cada item é uma pergunta com botões e o sim dela**. Esvaziar a Lixeira apaga de vez tudo o que está nela, não só o que o editor colocou: a pergunta diz isso.

## Em todo computador
- Mac, Windows e Linux: transcrição certa pra cada máquina, texto sempre em UTF-8, nada de caminho com nome de usuário, ferramentas pela versão fixa do editor (ffmpeg de fonte oficial conferida).

## Pacote das clientes
- **Vai:** motor, regras, skills, configurações, e os estilos da autora publicados (com fontes e exemplo). **Não vai:** o marcador `.autora`, marcas, projetos, vídeos, referências, o Narrado, o histórico de ajustes. Fonte nova: perguntar antes se a licença permite.
- O repositório é **público** (decisão dela): tudo do pacote fica visível. **Só publica com o "pode publicar" dela, naquela conversa**; nunca mudar a visibilidade nem forçar o envio. As clientes instalam e atualizam pelo zip, sem git.
- Os três editores: correção feita aqui vai pros clientes do Drive pela levada e pro Editor Reels na próxima versão; o que o Editor Reels tem próprio é mudado lá no mesmo passo.
- **Na pasta de uma cliente o sistema não muda:** pedido vai pro vídeo ou pro estilo `meu-` dela. O que o editor ainda não faz: dizer em uma frase que hoje não tem essa opção e oferecer a **solicitação de melhoria** pro time LOULOU Studios (`motor/pedido_melhoria.py`), nunca falar em pasta original, atualização que vai chegar ou "a Amanda".
- O `cliente.md` vence lá e guarda o que é só delas (idioma, pasta, Drive, instalação, confidencialidade das regras); **regra só das clientes nunca entra nos arquivos que vão iguais pras duas pastas**.
- Os avisos e a trava rodam mesmo sem o Python do editor (`motor/python.sh` acha um Python; sem nenhum, o editor diz o que falta, nunca calado). A pasta dela nunca é movida. A atualização troca motor, estilos da autora, skills e regras; nunca toca em marcas, projetos, vídeos e estilos `meu-`.
- **Problema numa cliente:** primeiro a evidência (o que a máquina dela registrou: os registros do vídeo, a conversa), a causa medida, depois a solução, que vale em qualquer computador; nunca mexer no vídeo dela pra esconder o sintoma. Sem causa à vista: oferecer o pacote de diagnóstico (`motor/diagnostico.py`, dizendo antes que ele leva as conversas da pasta).
- Trava dos estilos por senha: só ideia, não construir sem ela pedir.
