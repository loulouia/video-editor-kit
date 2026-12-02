# Regras da página do vídeo: desistir das mudanças e página presa (valem hoje)

Parte da área "Página do vídeo, geral" (os outros: `pagina.md`, `pagina-checklist.md`). Completa o "Mexer numa aba de antes" do `pagina.md`. O porquê e as palavras dela: `motor/REGRAS-COMPLETAS.md` ("Desistir das mudanças", "Desistir: dizer tudo o que se perde", "a cópia do Desistir por trás fora do Mac").

## A cópia de antes de mexer
- O 1º "Quero mexer em …" (Escolhas, Mídias ou storyboard) guarda o vídeo inteiro como está, o `painel.json` e a linha do vídeo na lista, em `cache/_antes_mexer` (`ajuste.guardar_antes_de_mexer`). Os cliques seguintes mantêm essa cópia de antes de tudo. Ela sai no desistir e na entrega nova.
- **No Mac** a cópia é instantânea e quase não ocupa espaço. **No Windows e no Linux** ela é inteira e vai por trás (`por_tras`): os `.json` e o painel na hora, o resto numa linha à parte do servidor. A marca `.mexer.json` só nasce no fim (`.mexer.parte.json` enquanto copia), então **o botão "Desistir das mudanças" só aparece quando a cópia termina**.
- Sem espaço pra cópia (o vídeo de novo + 1 GB): não há cópia nem botão, e nada mais muda.

## Desistir
- Enquanto a cópia existe, o rodapé das abas Escolhas, Mídias, Storyboard e Preview mostra **"Desistir das mudanças"**, ao lado do "Abandonar vídeo" (preto ao passar o mouse, nunca vermelho). O clique vira o pedido `desistir`: botão do chat **Desisti das mudanças**. Cancelar é "Continuar mexendo", que não desfaz nada.
- Confirmado no chat: `motor/ajuste.py projetos/<slug> desistir`. Arquivos, versões, painel e etapa voltam a como estavam, em segundos, sem montar nada, e as abas liberadas travam de novo.
- **A janela diz tudo o que se perde** (`textoDesistir`): chama-se "Desistir de tudo desde as Escolhas?" (ou as Mídias, ou o storyboard); diz "não só o que está nesta aba" quando ela está noutra aba ou liberou mais de uma; lista as mudanças de cada aba mais "tudo o que eu refiz depois disso"; e diz pra onde o vídeo volta (a etapa e a versão do vídeo final). O botão de confirmar é "Desistir de tudo".

## Página nunca presa em "O Claude começou" (2026-12-02)
- O pedido começado (`pedidos.py <pj> comecar <id>`) congela a página com "O Claude começou". Ele fica aberto só enquanto o Claude trabalha nele: com o aviso `trabalhando` no `painel.json` ou a trava de um processo vivo (`cache/trabalhando.json`).
- Parou pra perguntar algo a ela, ou o trabalho acabou: fechar o pedido **antes da mensagem** (`pedidos.py <pj> atender <id>` ou `painel.py <pj> pronto`) e rodar `painel.py <pj> conferir-pagina <aba>`. Nunca mandar ela pra uma aba sem conferir.
- Trava automática no fim de cada resposta, em toda pasta do editor (`pedidos.py --hook`, hook `Stop` do `.claude/settings.json`; `pedidos.presos()`): pedido em andamento sem ninguém trabalhando não deixa o Claude terminar a resposta. Na 2ª vez seguida passa com o aviso, pra nunca prender a conversa.
