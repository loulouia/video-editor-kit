# Chave própria do Google (plano B, guia passo a passo)

**Quando usar:** só se a chave do editor que vem no pacote (`chave-google-editor.json`, app "Editor de video" da Amanda; SKILL.md etapa 5.2) não funcionar pra essa pessoa (o Google recusou o app, bateu o limite de pessoas, ou a Amanda pediu). O caminho normal não passa por aqui. No passo 5, rodar o script com `--propria`.

Por quê: com a chave própria, a conexão com o Drive é só da pessoa e não depende do app da Amanda. Grátis, uns 10 minutos.

## Regras de ouro (Amanda, 2026-11-26: a cliente se perdeu no Google Cloud)

- **Ela nunca abre o Terminal, nunca cola código e nunca digita nada técnico.** Nem a aba de terminal do app, nem o botão ▶ Run. Tudo que é comando o Claude roda sozinho. O que é dela são só cliques no navegador, e cada clique vem mastigado.
- **Cada página abre no navegador dela** com `open "<endereço>"` (o mesmo Chrome ou Safari onde ela entra no Google). **Nunca** no navegador embutido do app (painel do lado), nunca `show_widget`, nunca "copie este link". Antes de abrir, uma frase dizendo o que ela vai ver.
- **Um passo por mensagem**, sempre terminando com os botões clicáveis **Pronto** / **Travei aqui** (`wrap_up` com `ask`, `actions` e `blocked: true`; regra "100% guiado, com botões" do `SKILL.md`). Nomes de botão em **negrito**, exatamente como aparecem na tela. No máximo 3 cliques por mensagem.
- **Travei aqui** → pedir um print: "Aperte **Command + Shift + 4**, arraste um quadrado em volta da tela e me mande a imagem aqui (ela fica na sua Mesa)". Ler o print e dizer o próximo clique. Se a extensão do Claude no Chrome já estiver funcionando, dá pra olhar a aba sozinho (só ler; quem clica é ela).
- **Nunca pedir o ID nem a chave no chat.** A chave vem num arquivo que ela baixa no passo 4; o `conectar-drive.py` lê o arquivo e nunca mostra a chave.
- Aceitar termos do Google e clicar em **Criar**/**Publicar** é dela.
- Se o Google estiver em inglês, dar o nome do botão nas duas línguas na primeira vez ("**Criar** (ou **Create**)").

## Antes: qual conta

Perguntar com botões com qual conta Google ela usa o Drive: "Gmail (termina em @gmail.com)" / "Conta da minha empresa". Conta de empresa (Google Workspace) costuma ter **organização**, e isso muda os passos 1 e 3.

Avisar uma vez: "Se o Google pedir pra escolher a conta, escolha sempre a do seu Drive. Confira pela fotinho redonda no canto de cima à direita."

## Passo 0 — Verificação em duas etapas (obrigatória no Google Cloud desde 2026)

Sem ela, o Google Cloud mostra **"Acesso ao Google Cloud bloqueado"** e nada funciona. Conferir antes de tudo:
- `open "https://myaccount.google.com/signinoptions/twosv"`
- "Se aparecer **A verificação em duas etapas está ativada**, ótimo. Se não, clique em **Ativar a verificação em duas etapas** e siga o que o Google pedir (ele manda um código pro seu celular)."

Conta de empresa com a mensagem "entre em contato com o administrador": quem administra a conta precisa liberar primeiro. Se for ela mesma: `open "https://admin.google.com/ac/security/2sv"` → marcar **Permitir que os usuários ativem a verificação em duas etapas** → **Salvar**, esperar uns minutos e ativar no link de cima. Se for outra pessoa da empresa: explicar que ela precisa pedir isso à pessoa que cuida das contas, e parar a etapa com carinho (o editor espera).

Depois de ativar, o Google pode levar alguns minutos pra liberar o Cloud. Se o bloqueio continuar, esperar 5 min e atualizar a página.

## Passo 1 — Criar o projeto

`open "https://console.cloud.google.com/projectcreate"`
- Primeiro acesso: o Google pede pra aceitar os termos do Google Cloud. Ela marca e clica em **Concordar e continuar**.
- **Nome do projeto:** `Editor de video`.
- **Organização** (só conta de empresa): escolher a da empresa; o **Local** preenche sozinho. Gmail: deixar **Sem organização**.
- **Conta de faturamento** (se aparecer): pode deixar. Usar o Drive por aqui não gera cobrança.
- **Criar** → esperar uns 30 s. No sininho do canto aparece "Criar projeto: Editor de video"; clicar em **Selecionar projeto**.
- Pedir um print pra ler o **ID do projeto** (fica na página inicial do projeto, ex.: `editor-de-video-482915`). Com o ID, todos os próximos endereços levam `?project=<ID>` e abrem direto no projeto certo, sem a janela "Selecionar um recurso". Sem ID, abrir sem o `?project=` e conferir no print que o topo mostra **Editor de video**.

Problemas conhecidos:
- Abriu a janela **Selecionar um recurso** (lista de projetos): clicar no **Editor de video** da lista; se não tiver, **Cancelar** e abrir o endereço do passo 1 de novo.
- "Verifique se todos os campos estão corretos" ou Local vazio: a conta tem organização; escolher a organização.
- Aviso de cota de projetos: tudo bem enquanto houver ao menos 1 restante. Já existe um projeto `Editor de video` de antes: usar esse (não criar outro).

## Passo 2 — Ativar a Google Drive API

`open "https://console.cloud.google.com/apis/library/drive.googleapis.com?project=<ID>"`
- Clicar em **Ativar**. Pronto quando aparecer **API ativada** ou o botão **Gerenciar**/**Desativar API**.

## Passo 3 — Tela de autorização

`open "https://console.cloud.google.com/auth/overview?project=<ID>"` → **Começar**. Ela preenche, uma tela de cada vez (dar tudo numa mensagem só, é um formulário):
- **Informações do app:** Nome do app `Editor de video` · E-mail para suporte do usuário: o dela → **Próxima**.
- **Público-alvo:** **Interno** se a conta for de empresa (melhor: sem aviso de "app não verificado" e o acesso não expira); **Externo** se for Gmail → **Próxima**.
- **Dados de contato:** o e-mail dela → **Próxima**.
- **Concluir:** marcar a concordância com a política de dados → **Continuar** → **Criar**.

**Só se for Externo**, mais um passo (sem ele, a conexão cai a cada 7 dias):
`open "https://console.cloud.google.com/auth/audience?project=<ID>"` → **Publicar app** → **Confirmar**.

## Passo 4 — Criar a chave e baixar o arquivo

`open "https://console.cloud.google.com/auth/clients/create?project=<ID>"`
- **Tipo de aplicativo:** **App para computador** (Desktop app). Nunca "Aplicativo da Web".
- **Nome:** `Editor de video`.
- **Criar**.
- Abre a janela **Cliente OAuth criado**. **Este é o clique mais importante:** clicar em **Fazer o download do JSON** (Download JSON). O arquivo vai pra pasta Downloads. Depois, **OK**.

Dizer a ela: "Não precisa abrir nem copiar nada desse arquivo. Eu leio ele sozinho."

Se ela fechou a janela sem baixar: o Google não mostra a chave de novo. Criar outra chave do mesmo jeito (abrir o endereço do passo 4 de novo) e dessa vez baixar o arquivo.

## Passo 5 — O Claude conecta (ela só escolhe a conta)

Avisar antes: "Agora é comigo. Vou abrir o Google no seu navegador. Escolha a conta do seu Drive e clique em **Permitir**. Se o Mac perguntar se eu posso ver a pasta Downloads, clique em **Permitir**."

Rodar **em segundo plano** (ele espera a autorização dela por até 15 min):

```bash
~/.video-skill/bin/python -I .claude/skills/video-editor-configurar/conectar-drive.py --propria
```

O navegador abre sozinho no Google. Ela:
- escolhe a conta do Drive → **Permitir** (ou **Continuar**);
- **só se for Externo**: aparece "O Google não verificou este app" → **Avançado** → **Acessar Editor de video (não seguro)**. Explicar: "é normal, o app é seu mesmo, foi você que criou agora";
- vê a página "Success!" do rclone e pode fechar a aba.

Ler a última linha do script:

| Resultado | O que fazer |
|---|---|
| `PRONTO` | comemorar ("Seu Drive está conectado! 🎉") e seguir pra 5.3. O arquivo saiu de Downloads e ficou guardado junto da conexão |
| `SEM_ARQUIVO` | o arquivo não está em Downloads: perguntar se ela clicou em **Fazer o download do JSON**; se baixou em outro lugar, procurar `client_secret_*.json` na Mesa e passar o caminho pro script; senão, refazer o passo 4 |
| `TIPO_ERRADO` | a chave foi criada como "Aplicativo da Web": refazer o passo 4 escolhendo **App para computador** |
| `SEM_CHAVE` / `CHAVE_ESTRANHA` | refazer o passo 4 e baixar o arquivo na janela que aparece logo depois de criar |
| `NAO_AUTORIZOU` | ela não clicou em Permitir a tempo: rodar de novo (não estraga nada) |
| `FALHOU` logo depois de criar a chave | o Google pode levar de 5 min a algumas horas pra ativar: esperar e rodar de novo |
| `FALHOU` e a Drive API | voltar ao passo 2 |

Se o navegador não abrir sozinho: ler na saída do script a linha com `http://127.0.0.1:53682/auth…` e abrir com `open "<esse endereço>"` (é um endereço do próprio Mac dela, sem segredo).

Se o modo Auto bloquear o script: pedir uma vez "Embaixo da caixa de mensagem, clique em **Auto** e escolha **Manual**, depois me escreva oi de novo", e rodar de novo (aí aparece o **Permitir**). Nunca mandar pro Terminal.

O script só diz `PRONTO` depois de pedir ao Google um acesso novo com a chave gravada (é o que acontece a cada hora): `rclone lsd gdrive:` logo depois não basta, o acesso antigo vale até 1 h e esconde uma chave errada (aconteceu em 2026-10-21).

**Reconectar mais tarde** (trocou de computador, conexão caiu): o script acha sozinho o arquivo guardado (`chave-google.json` junto da configuração do rclone) e só pede a autorização de novo, sem refazer os passos 0–4.
