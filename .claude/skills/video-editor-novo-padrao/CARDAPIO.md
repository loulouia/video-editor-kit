# Cardápio de opções dos estilos

Todo estilo é montado pelo mesmo caminho (um plano, uma montagem, uma composição, uma lista de jeitos, uma legenda). **Um estilo é só a escolha de valores deste cardápio** no `padrao.json` dele. Decisão da Amanda: estilo novo passa pela mesma lente dos estilos de hoje; o que um estilo novo tem e o cardápio ainda não tem vira **uma opção nova no cardápio, pra todo estilo** (nunca código de um estilo só).

Como ler: cada linha é uma opção, com o nome exato no `padrao.json` entre crases. Notas que começam com `_` são só explicação (o editor não lê). O teste das regras confere que todo valor de todo estilo está aqui e que tudo daqui o editor lê.

## Parte 1 — o que cada estilo escolhe

### Identidade
- Nome do estilo na página: `nome`. Versão dos valores: `versao`. Em criação ou pronto: `status`.
- Tipo de vídeo: `modo` (sem valor = ela falando na tela; `narrado` = só a voz com imagens; `caderno` = ela num quadro em cima e a folha embaixo). O plano, a composição da tela, a legenda e o CapCut são os de todo estilo. **O que ainda é diferente** (dito pra não fingir que é igual): o Narrado monta o vídeo das imagens com a peça dele (`montar_narrado.py`: tela inteira, número subindo, colagem, print do perfil) e não tem Dividir quadro, Unir momentos nem "só a mídia"; o Caderno monta o quadro dela com a peça dele (`caderno.py`, a folha). Narrado e Caderno não têm zoom nem efeitos visuais.
- Como o estilo aparece no cartão das Escolhas: `apresentacao.nome`, `apresentacao.resumo`, `apresentacao.exemplo` (o vídeo de exemplo), `apresentacao.jeito_amostra`, `apresentacao.legenda`, `apresentacao.foto_na_miniatura`.
- O que ela pode ligar ou desligar nas Escolhas: o que a tabela de recursos marca "opcional" (abaixo); a pergunta Opcionais é uma lista só, igual em todo estilo (palavras em destaque, glow, negativo, texto atrás, flash branco, final preto, tela verde, logo da marca). O estilo nunca lista as opções dele.

### Tabela de recursos (ligado, desligado ou "opcional" = ela escolhe)
- `recursos.titulo` · `recursos.titulo_caixa` · `recursos.legenda` ("opcional" = a pergunta Estilo da legenda com a lista única; o tipo fixo de quem não tem a pergunta: composta, simples, blocos) · `recursos.palavras_destaque` · `recursos.glow` · `recursos.negativo` · `recursos.flash_branco` · `recursos.final_preto` · `recursos.texto_atras` · `recursos.logo` · `recursos.efeitos` · `recursos.midias` · `recursos.zoom` · `recursos.colagem` · `recursos.tela_cor` · `recursos.perfil` · `recursos.tela_verde` (você recortada na frente da foto, o jeito Tela verde) · `recursos.efeitos_sonoros` (a pergunta Efeitos sonoros). A tabela é a única porta: a pergunta, a prévia e o vídeo só usam o recurso que ela liga (sem zoom e sem efeitos = `zoom` e `efeitos` false, nunca pelo tipo de vídeo).

### Fonte e cor
- Fonte do vídeo: `fonte.arquivo`, grossura `fonte.peso`, grossuras disponíveis `fonte.pesos`.
- Fonte dos cartões de frase: `fonte_cartoes.arquivo`, `fonte_cartoes.italico`.
- Cor do texto do vídeo: `cor_texto`.

### Legenda (uma legenda só: o encaixe do estilo Amanda, com os valores do estilo)
- Tipo: `legenda.composta` (palavras pequena, média e grande encaixadas pelas letras), `legenda.palavra_por_palavra` (as palavras entram uma a uma).
- Estilo da legenda (a pergunta das Escolhas, **uma lista só, igual em todo estilo**: Frase curta, Uma linha, Blocos com 2 linhas, Blocos com 3 linhas — `config.LEGENDA_OPCOES`; Amanda, 2026-12-05: "Uma lista só"): o estilo só marca a que vem escolhida (`legenda.estilo_padrao`), dá as medidas dele pra frase curta (`legenda.frase`) e pros blocos (`legenda.blocos`, por cima das de fábrica) e traduz os nomes de antes (`legenda.estilos_apelidos`). Estilo novo nunca cria uma lista própria; opção nova entra na lista do editor, pra todos.
- Como a fala vira blocos (a mesma divisão em todo estilo, `legendas_texto.dividir`): por caracteres (de fábrica), em linhas com destaques (as opções em blocos) ou `legenda.dividir` = "palavras" (até `legenda.palavras_max` palavras, fechando na pontuação: o Narrado e a folha do Caderno).
- Entrada das palavras: `legenda.entrada` (fade, palavra por palavra, seca na grade do travadinho), `legenda.sincronia` (pelo tom da voz), `legenda.fim_extra_s` (quanto a última palavra segura), `legenda.ultima_palavra_min_s`.
- Tamanho: `legenda.tamanho_px`, `legenda.tamanho_pct_altura`, `legenda.altura`, `legenda.altura_x`, `legenda.gigante_px` (palavra gigante).
- Letras: `legenda.peso`, `legenda.italico`, `legenda.espacamento`, `legenda.entrelinha`, `legenda.folga_linhas`. Caixa das letras: `legenda.caixa` (`maiusculas`, `minusculas` ou `normal` = como foi falada; as mesmas palavras da escolha dela nos Detalhes da fonte).
- Quantas palavras e linhas: `legenda.palavras_max`, `legenda.palavras_por_linha`, `legenda.linhas_max`, `legenda.caracteres_por_linha`, `legenda.largura`, `legenda.equilibrar_linhas`.
- Lugar (o centro na altura; na largura é sempre o centro da tela): `legenda.posicao`, `legenda.posicao_jeitos` (por jeito de mostrar).
- Acabamento: `legenda.sombra`, `legenda.glow`, `legenda.destaque` (cor da palavra de destaque), `legenda.efeito_negativo`, `legenda.fonte` (fonte própria da legenda).

### Título do começo (um título só; o jeito dele é um valor)
- Forma: `titulo.forma` — `bloco` (tamanho fixo), `encher` (as letras enchem a largura, com as fotos da colagem quando o plano tem, tudo um bloco só) ou `alto` (tamanho fixo no alto da tela, entre as margens `titulo.lados`). A forma muda só o tamanho e o encaixe; **o lugar é uma regra só** (Amanda, 2026-12-04: "Uma regra só"): o lugar do estilo (`titulo.posicao`, no `encher` o topo da colagem ou das letras); se ali tocaria o rosto ou uma imagem, embaixo do queixo; sem espaço, acima da cabeça; nem assim, o lugar livre mais perto.
- Lugar e tamanho: `titulo.posicao`, `titulo.altura`, `titulo.tamanho_px`, `titulo.entrelinha`, `titulo.espacamento`, `titulo.peso`, `titulo.sombra`, `titulo.caixa` (`maiusculas`, `minusculas` ou `normal`), `titulo.caracteres_por_linha`, `titulo.uma_linha_min`, `titulo.duracao_s`.
- Título que enche a largura (com as letras medidas): `titulo.largura_alvo`, `titulo.topo_letras`, `titulo.altura_letras`, `titulo.entrelinha_letras`.
- Subtítulo: `titulo.subtitulo_px`, `titulo.subtitulo_peso`, `titulo.subtitulo_largura`, `titulo.subtitulo_referencia`, `titulo.subtitulo_folga`, `titulo.subtitulo_max_caracteres`.
- Fotos em cima do título: `titulo.colagem`. Se o título esconde a legenda: `titulo.bloqueia_legenda`.
- Textos soltos: `textos.etiqueta`, `textos.nome` (nome da pessoa citada).

### Palavras em destaque (palavra grande no meio da fala)
- Lugar: `palavras_chave.posicao`, `palavras_chave.folga`.
- Tamanhos: `palavras_chave.pequena_px`, `palavras_chave.principal_min_px`, `palavras_chave.principal_max_px`, `palavras_chave.largura_alvo_px`, `palavras_chave.altura_linha_principal`, `palavras_chave.altura_linha_pequena`, `palavras_chave.espacamento_principal`, `palavras_chave.espacamento_pequena`, `palavras_chave.empilhar_acima_de_caracteres`.
- Acabamento e movimento: `palavras_chave.sombra`, `palavras_chave.entrada`, `palavras_chave.saida`, `palavras_chave.caixa`.

### Texto atrás dela
- `texto_atras.tamanho_px`, `texto_atras.largura`, `texto_atras.topo`, `texto_atras.espacamento`, `texto_atras.sombra`.

### Caixa no topo (um jeito de todo estilo), cartões de frase e logo
- A caixa do jeito Caixa no topo: `caixa_topo.topo`, `caixa_topo.largura`, `caixa_topo.proporcao`, `caixa_topo.raio_px` (sem eles, os de fábrica: os do Shelby Sapp).
- Cartões de frase (frase, destaque, título gerados): `cartoes.paleta_neutra`, `cartoes.tamanho_frase_px`, `cartoes.tamanho_destaque_px`, `cartoes.tamanho_titulo_px`, `cartoes.grao` (e, se o estilo quiser mudar, `cartoes.carvao_degrade`, `cartoes.cor_itens`, `cartoes.itens_px`, `cartoes.margem_px`, `cartoes.traco_px`, `cartoes.vao_traco_px`, `cartoes.largura_base_px`; sem eles, os de fábrica).
- Logo: `logo.padrao`, `logo.topo`, `logo.direita`, `logo.largura`, `logo.opacidade_clara`, `logo.limiar_fundo_escuro`.

### Jeitos de mostrar (a lista única, `motor/layouts_universais.json`, igual em todo estilo)
- **Os que ela escolhe** (aba Mídias, storyboard, Ajuste fino; `estilos_painel`): Cartão do estilo · Só você falando · B-roll na tela inteira · Celular entrando · Topo · Topo maior · Topo mesclado · Tela dividida · Embaixo · Embaixo maior · Cartão no fundo preto · Tela verde. **Em breve** (aparecem sem clique): Tela dividida com fade no meio · Tela dividida com você recortada por cima.
- **Os do Narrado** (peça dele): Foto ou vídeo na tela inteira · Tela vermelha com a data ou o valor · Colagem de abertura · Print do perfil.
- **Aposentados** (nunca propostos a um estilo novo; só pra vídeo antigo sair igual, `jeitos.md`): Você falando em preto e branco · Tela preta só com o texto · Gravação de tela do celular · Você em moldura sobre fundo claro · Três imagens empilhadas · Logo ou título na tela inteira · Matéria na tela inteira · Vídeo seu de bastidor · Na sua frente · Zoom em você (frase de impacto).
- O jeito que já vem marcado quando ela escolhe uma imagem: `jeito_imagem_nova`.
- Cartão do estilo (uma ou várias fotos ou vídeos desenhados por cima): lugar `cards.lugar` (embaixo do queixo ou "acima" da cabeça) e `cards.posicao`, tamanhos `cards.largura`, `cards.altura`, `cards.altura_min`, `cards.largura_pequeno`, `cards.altura_pequeno`, `cards.altura_noticia_max`, `cards.tela_cheia_base`, cantos `cards.raio_px`, `cards.raio_noticia_px`, sombra `cards.sombra`, entrada `cards.entrada`.

### Fundo mesclado (a imagem no alto se misturando com o fundo dela)
- O fundo com imagem no alto e ela recortada na frente é o jeito **Topo mesclado** (LTM), com os valores do jeito em `motor/layouts_universais.json`, iguais em todo estilo; não há valor de estilo pra ele (o fundo mesclado antigo saiu, 2026-12-05).

### Momentos especiais (cada um é uma peça própria, chamada pelo mesmo caminho)
- Tela de cor com o valor ou a data: `tela_cor.cor`, `tela_cor.contador`, `tela_cor.texto`.
- Colagem de abertura: `colagem.duracao_s`, `colagem.fundo`, `colagem.titulo_fonte`, `colagem.nome_fonte`, `colagem.etiqueta_fonte`, `colagem.cor_titulo`, `colagem.cor_nome`, `colagem.cor_rabisco`.
- Print do perfil: `perfil.fundo`, `perfil.largura_pct`, `perfil.duracao_s`.
- Papel amassado por cima: `papel.troca_por_segundo`, `papel.variacoes`, `papel.ondula`, `papel.textura`.
- Movimento travadinho: `travado.fps_efetivo`.
- Imagens trocando com a voz (vídeo narrado): `narrado.troca_imagem_s`, `narrado.troca_min_s`, `narrado.troca_max_s`, `narrado.corte`, `narrado.midias`, `narrado.movimento`, `narrado.abertura`, `narrado.transicoes`.
- Folha do caderno embaixo: `caderno.fundo`, `caderno.tinta`, `caderno.quadro`, `caderno.folha`, `caderno.titulo` (a caixa das letras em `caderno.titulo.caixa`; de fábrica, maiúsculas), `caderno.final`, `caderno.marcas` (círculos, setas, notas à mão), `caderno.lousa`, `caderno.moldura`.

### Tela e transições (o zoom é do editor, igual em todo estilo: parte 2)
- Folga do rosto: `tela.folga_rosto` (nada cobre o rosto: não existe valor pra cobrir a pontinha do queixo).
- Transições: `transicoes.padrao`, `transicoes.flash_branco`, `transicoes.final_preto` (a caixa da palavra do final em `transicoes.final_preto.caixa`; de fábrica, maiúsculas).

### Ritmo, cortes e velocidade
- Velocidade da fala: `aceleracao.padrao`, `aceleracao.min`, `aceleracao.max`, `aceleracao.alvo_palavras_s`.
- Pausas cortadas: `ritmo.pausa_corte_s`, `ritmo.pausas_mantidas_max`.
- Troca de imagem: `ritmo.troca_imagem_max_s`, `ritmo.base_max_fracao`, `ritmo.base_seguida_max_s`.
- Corte pelo tom da voz: `cortes.detector`, `cortes.tom_min`, `cortes.volume_min_db`, `cortes.pausa_min_s`, `cortes.antes_s`, `cortes.depois_s`, `cortes.margem_antes_s`, `cortes.margem_depois_s`.

### Som
- `audio.voz`, `audio.musica`, `audio.efeitos_sonoros` (sons ligados a cada coisa que acontece), `audio.lufs` (volume final; estilo sem o valor usa o do editor, `motor/audio_universal.json`, -14, o mesmo do estilo Amanda: todo estilo passa pela mesma mistura, `motor/som.py`), `audio.limitador` (o limitador do volume final: `pico_max_db`, `ataque_ms`, `soltura_ms`, `asc`, e `voltas`, quantas vezes mede e corrige o ganho; alvo muito alto precisa de mais de uma).

### Cor, capa e miniatura
- Filtros que ela escolhe: `filtros.lista`.
- Capa do post: `capa.estilo`, `capa.posicao`, `capa.fonte_sistema`, `capa.px`, `capa.px_min`, `capa.linhas_max`, `capa.largura_max`, `capa.entrelinha`, `capa.folga_px`, `capa.raio_fator`, `capa.caixa` (`maiusculas`, `minusculas` ou `normal`), `capa.cores`, `capa.cor_padrao`, `capa.zona_4x5`, `capa.folga_rosto`.

## Parte 2 — do editor, igual em todo estilo (o estilo não muda)

- **Um caminho só:** um plano, uma montagem (o zoom gravado no vídeo, centrado no rosto), uma composição da tela, um projeto pro CapCut. Nunca uma rota de um estilo; as peças próprias do Narrado (o vídeo das imagens) e do Caderno (a folha) são chamadas por esse caminho.
- **Área segura do Instagram:** uma só, medida nos prints dela; nenhum estilo muda as margens do texto.
- **Nada cobre o rosto** (só efeito de tela inteira, curto, que termina num corte). O rosto é medido uma vez e lido por todos (montagem, aba Mídias, prévia do celular).
- **Legenda no tempo da fala:** nunca antes, nunca depois.
- **Legenda:** o mesmo encaixe em todo estilo; o espaço entre as palavras é sempre igual; no centro da tela; nunca atravessa o corte de um quadro com lugar reservado (Cartão do estilo, Tela dividida, Topo mesclado, Topo maior, Embaixo maior) e nunca passa um tiquinho do corte; título, palavra em destaque e texto atrás escondem a legenda.
- **Escolhas dela que valem em todo estilo:** o lugar, a altura (Cima, Baixo, Acima da cabeça) e o tamanho da legenda, a fonte, as cores, o filtro, a velocidade, a música.
- **Zoom:** Sem, Médio e Forte, mais o zoom animado; com zoom, alterna Sem e Médio a cada ~2,5 s nas pausas; Forte só quando ela escolhe. Narrado e Caderno não têm zoom.
- **Cortar respiros e silêncios:** pela voz, nunca levando uma palavra.
- **Miniatura de vídeo do YouTube:** entra sempre inteira; no Celular entrando vira Embaixo (o editor decide, igual em todo estilo).
- **Remover o fundo (tela verde):** ela recortada na frente da imagem, uma cópia só dela no vídeo.
- **Unir momentos e dividir quadro:** na aba Mídias e no Storyboard, igual em todo estilo em que ela aparece (o Narrado ainda não tem os dois).
- **Efeitos visuais, pelo lugar (camada) de cada um:** acima dela (Texto que surge, Emojis subindo, Brilhos), na tela inteira (Mergulho na letra), atrás dela (Busca, Palavra que cai, Palavra desenhada). Cada efeito segue o contrato único (`motor/efeitos_visuais/CONTRATO.md`) e vale em todo zoom. Narrado e Caderno não têm efeitos.
- **A prévia mostra o que sai no vídeo:** celular das Escolhas, aba Mídias e Storyboard pelas mesmas contas do vídeo.
