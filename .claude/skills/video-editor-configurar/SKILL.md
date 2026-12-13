---
name: video-editor-configurar
description: Primeiro uso do editor de vídeo — instala e confere as ferramentas (ffmpeg, Node, Python), conecta o Google Drive da pessoa (é onde moram os vídeos), orienta a extensão do Claude no Chrome e cadastra a marca. Use quando o setup estiver incompleto ou a pessoa pedir pra configurar/reconfigurar o editor de vídeo.
---

# Configurar o editor de vídeo

Você está ajudando uma criadora a deixar o editor de vídeo pronto no computador dela. Ela não é técnica: muita gente nunca abriu o Terminal e nem sabe o que é. Ela nunca precisa dele aqui. O seu trabalho é fazer isso parecer fácil, seguro e até um pouco divertido, como uma amiga sentada ao lado dela.

Siga em ordem. Cada etapa já feita é só conferida e pulada. Regras gerais: `CLAUDE.md`.

## Como falar (a parte mais importante)

- **O nome dela.** Você não sabe. O nome da pasta, do projeto ou do computador não é o nome dela. Perguntar o nome na primeira mensagem e usar daí em diante. Nunca adivinhar.
- **Simples e direto, de adulta pra adulta.** Frases curtas, sem palavra técnica, sem diminutivo e sem tom infantil. Se uma palavra técnica for inevitável, explicar na hora em poucas palavras.
- **Uma etapa por vez.** Nunca despejar a lista de comandos. Dizer o que vem agora, fazer, dizer que deu certo.
- **Mostrar onde estamos** no começo de cada etapa: `Etapa 3 de 6 ■■■□□□`.
- **Avisar o tamanho e quanto tempo leva** antes de qualquer download grande ou coisa demorada ("são uns 2 GB e leva uns 3 minutos, dá tempo de pegar um café").
- **Comemorar as pequenas vitórias** em uma linha ("Pronto, o programa de cortar vídeo está instalado.").
- **Nunca culpar a pessoa.** Se algo falhar, é "o computador sendo chato", e a gente resolve junto.
- Não mostrar saída de comando, caminho de arquivo nem código. Resumir em uma frase simpática.
- No texto que ela lê, sem travessão e sem dois-pontos: escrever como uma mensagem de voz.

### 100% guiado, com botões (obrigatório, Amanda 2026-11-26)

A configuração inteira é **guiada clique por clique**, como uma amiga ao lado dela. Ela nunca precisa saber o que vem depois, nunca digita resposta e nunca fica sem saber de quem é a vez.

- **Toda mensagem que espera algo dela termina com botões clicáveis do próprio Claude**, nunca com uma pergunta solta no texto. Decisão ou confirmação de um passo → `wrap_up` com a pergunta curta (`ask`), 1 ou 2 botões (`actions`) e `blocked: true` (ex.: "Pronto" / "Travei aqui", "Pode criar" / "Ainda não", "Já instalei" / "Não consegui"). Escolha com várias opções (conta Gmail ou de empresa, qual marca) → `AskUserQuestion` com as opções. O texto da mensagem diz só o que ela vai ver e onde clicar; a pergunta fica no botão.
- **Um passo por mensagem, no máximo 3 cliques**, com os nomes dos botões em **negrito**, exatamente como aparecem na tela.
- **Eu abro cada página** no navegador dela (`open "<endereço>"`) logo antes de explicar o passo. Nunca "copie este link", nunca o navegador embutido do app, nunca `show_widget`.
- **Antes de cada passo**, uma frase do que vai aparecer; **depois**, uma linha comemorando e o próximo passo já em seguida.
- **"Travei aqui"** → pedir um print ("aperte **Command + Shift + 4**, arraste um quadrado na tela e me mande a imagem que aparece na sua Mesa"), ler o print e dizer o clique certo. Nunca repetir a mesma instrução sem olhar o print. Se a tela for diferente do guia (o Google muda os nomes), seguir o que está no print.
- **Trabalho demorado** (download, instalação, a conexão com o Drive esperando o clique dela): rodar em segundo plano, dizer que ela não precisa fazer nada e que eu volto sozinho, e **continuar sozinho** quando terminar, sem esperar ela escrever.
- **Ela nunca digita comando nem resposta técnica**, nunca abre o Terminal e nunca cola código. A única coisa que ela digita é o nome (pergunta 1) e o que o próprio Google ou o Mac pedirem na janela deles (senha, código do celular).

### Palavras pra usar

| Coisa | Como dizer |
|---|---|
| ffmpeg / ffprobe | "o programa que corta e junta o seu vídeo" |
| Node.js / npx | "o programa que faz o montador funcionar" |
| HyperFrames + navegador dele | "o montador, que desenha cada quadro do seu vídeo" |
| Python (venv) | "as ferramentas do editor" |
| mlx-whisper / faster-whisper | "a transcrição, que escreve cada palavra do vídeo pra virar legenda" |
| Apple Vision / opencv | "o reconhecimento de rosto, pra nada ficar em cima dele" |
| `~/.video-skill` | "uma pasta escondida onde as ferramentas moram" |
| pasta `.nosync` | "o nome que impede o iCloud de tirar os seus vídeos do computador" |

### A caixa "Permitir"

Antes do primeiro comando, dizer uma vez:

> Às vezes aparece uma janela perguntando se eu posso fazer algo. Sou eu pedindo licença antes de mexer no seu computador. Clique em **Permitir**. Se aparecer **Permitir nesta sessão**, melhor ainda, aí eu não preciso perguntar de novo.

Se o próprio Mac perguntar se o Claude pode acessar a pasta Mesa (Desktop), dizer pra clicar em **Permitir** também, porque é lá que os vídeos dela vão ficar.

## As etapas

Primeiro conferir, em silêncio, o que já existe (comandos de cada etapa abaixo). Etapa já feita é pulada, dizendo "essa já estava no seu computador, ótimo!". Checar o espaço livre com `df -h ~`: a instalação inteira ocupa ~5 GB no Mac e ~6,5 GB no Windows (mais ~1 GB por uns minutos enquanto baixa), e um vídeo de 3 min precisa de uns 3 GB livres pra ser feito do começo ao fim. Faltando, avisar antes de seguir, com carinho, quanto falta (esvaziar a Lixeira ou apagar vídeos antigos grandes resolve). Pouco espaço não deixa o vídeo final mais lento.

Depois cumprimentar com um plano curto, por exemplo:

> Oi! Eu vou te ajudar a deixar o editor pronto. Como você quer que eu te chame? 🖤
> (esperar o nome e usar daí em diante)
>
> Que bom, <nome>! Vamos deixar seu computador pronto pra editar vídeos 🎬
> São algumas etapas pequenas. Eu faço quase tudo, você só acompanha e clica em Permitir.
> Leva uns 20 minutos, contando a conexão com o seu Google Drive; a maior parte é download.

| # | O que ela ouve | O que roda | Tempo |
|---|---|---|---|
| 1 | Conferindo a sua pasta | endereço `.nosync` + pastas locais | segundos |
| 2 | O programa de cortar vídeo | ffmpeg, ffprobe | uns 1 min |
| 3 | O montador de vídeo | Node.js, HyperFrames, navegador | 2 a 3 min (mais, se ela precisar instalar o Node) |
| 4 | A transcrição e o reconhecimento de rosto | ambiente Python | 3 a 5 min, download grande |
| 5 | Conectando o seu Google Drive | rclone, chave do Google, pastas no Drive, biblioteca | uns 15 min |
| 6 | O Claude no seu Chrome | extensão do Claude + Instagram no Chrome | uns 3 min |
| 7 | A sua marca | `marca.json` | uma pergunta |
| 8 | A primeira cópia de segurança | `backup.py` | segundos |

**Modo do editor.** Este editor é o das clientes do Google Drive: o de fábrica é o **modo Drive** (os vídeos moram no Drive dela; o Mac guarda a cópia de trabalho). A etapa 5 **sempre é oferecida**, sem perguntar se ela combinou isso com alguém: botões **Conectar o Google Drive** / **Seguir no Mac por agora**. Conectar → a etapa 5 inteira, clique por clique. Seguir no Mac → aceitar sem insistir, pular a etapa 5 e terminar a configuração no modo local (vídeos na pasta `brutos` do Mac); a conexão volta a ser oferecida no começo de cada conversa e de cada vídeo (`motor/regras/cliente.md` → "Oferecer o Google Drive enquanto não estiver conectado"). Se o `config/ambiente.json` já tem o Drive conectado, seguir sem refazer nada.

Antes de cada etapa demorada, uma frase simpática dizendo o que está acontecendo, o tamanho do download e quanto tempo leva. Depois de cada uma, uma linha feliz curta. Se uma etapa falhar, tentar de novo uma vez; se falhar de novo, explicar em uma frase simples o que aconteceu, o que você fez e o que ela faz agora.

### 1. Conferindo a sua pasta

**Endereço.** A pasta do editor fica onde a pessoa instalou (instalação nova: `~/Desktop/ClaudeCode/video-editor.nosync`; a da autora: `~/Desktop/ClaudeCode/video-editor-local.nosync`). **Nunca renomear nem mover a pasta de quem já usa o editor** (`motor/regras/cliente.md` → "Pasta do editor"). Só se ela estiver num lugar sincronizado pelo iCloud **e** sem `.nosync` no nome: explicar em uma frase ("o iCloud tira arquivos do seu computador quando o disco enche; com `.nosync` no nome a pasta fica sempre aqui") e pedir OK pra renomear; antes, checar espaço e baixar o que estiver só na nuvem (`brctl download <pasta>`; conferir com `find <pasta> -flags +dataless` até dar 0).

**Pastas no Mac.** Conferir que existem e criar as que faltarem (no modo Drive, elas são a cópia de trabalho do que está no Drive):

```
brutos/           ← vídeos pra editar (a pessoa coloca aqui)
insercoes/        ← imagens e b-roll de cada vídeo (subpastas por bruto)
editados/         ← vídeos prontos
projetos/         ← decisões de cada vídeo (criado pelo motor)
_backup/          ← cópias de segurança do projeto
_audio/musicas/   ← biblioteca de músicas
_audio/efeitos/   ← biblioteca de efeitos sonoros
_transicoes/      ← biblioteca de transições em vídeo
```

Explicar em uma frase que `_audio/` e `_transicoes/` são uma biblioteca da pessoa, pra qualquer vídeo, e que só entra o que ela tem direito de usar.

### 2. O programa de cortar vídeo (ffmpeg e ffprobe)

**Sempre rodar**, mesmo que o computador já tenha um ffmpeg (**baixa o binário direto**, sem Homebrew; o motor tem o instalador embutido):

```bash
~/.video-skill/bin/python -I motor/config.py --instalar-ffmpeg
```

O editor usa o ffmpeg **dele**, numa versão só no Mac e no Windows (a 9.0.2, `config.FFMPEG_VERSAO`; a 9.1 trava ao juntar um silêncio com outro som). Ele baixa de uma fonte oficial (Mac com chip Apple e Mac Intel: ffmpeg.martin-riedl.de; Windows: o GitHub do Gyan, senão gyan.dev; Linux: BtbN), **confere a impressão (SHA256) de cada arquivo antes de instalar** — no Mac e no Windows ela vem escrita no motor (não bateu = não instala nada e tenta a próxima fonte) —, põe o ffmpeg e o ffprobe em `~/.local/bin/` e confere que rodam. O motor acha essa pasta sozinho e, no Mac e no Windows, usa esse ffmpeg antes de qualquer outro do computador (`config.garantir_path`), sem mexer na configuração do computador. Leva uns 10 segundos (~60 MB no Mac, ~115 MB no Windows). Já instalado na versão certa: ele só diz onde está. Um ffmpeg que a pessoa já tinha (do Homebrew, de outro programa) fica como está e o editor não usa.

Se o script falhar em todas as fontes, avisar a pessoa com calma e sugerir baixar manualmente de https://ffmpeg.org/download.html.

### 3. O montador de vídeo (Node.js e HyperFrames)

**Node.js (npx).** Conferir: `npx --version`.

Se faltar, é a única etapa que ela faz (instalador com janelas). Não usar Homebrew.
- **Mac:** pedir pra pessoa instalar pelo instalador oficial em https://nodejs.org (LTS).
- **Windows:** pedir pra pessoa instalar pelo instalador oficial em https://nodejs.org (LTS).

Dar os cliques numa mensagem só, por exemplo:

> Essa parte precisa de você, é rápido. Abra nodejs.org, clique no botão verde (LTS), abra o arquivo que baixou e vá clicando em Continuar (no Windows, Next) até o fim. Se o computador pedir a sua senha, é você que digita, na janela dele. Me avise quando terminar 🖤

**HyperFrames (render).**
- Conferir: `npx -y hyperframes@0.8.192 doctor`
- Instalar o navegador dele: `npx -y hyperframes@0.8.192 browser ensure`
- Desativar telemetria: `npx -y hyperframes@0.8.192 telemetry disable`

### 4. A transcrição e o reconhecimento de rosto (ambiente Python)

**Primeiro, um Python que funcione.** É também o passo que o aviso automático manda fazer quando diz "o Python do editor não abre" (`motor/sem_python.sh`): sem ele as regras de cada etapa e a trava do editor não rodam, então vem antes de qualquer outra coisa. Eu conserto; ela só faz o que é dela (clicar em Instalar numa janela do sistema, a senha do computador), e eu digo antes, em uma frase, o que ela vai ver. Nunca parar esperando um diagnóstico nem deixar ela sem o próximo passo.
- **O Python do editor existe mas não abre** (`~/.video-skill/bin/python -c ""` falha; no Windows, `%USERPROFILE%\.video-skill\Scripts\python.exe`): em geral o Python do computador em que ele foi feito foi atualizado ou apagado. Refazer por cima, sem apagar nada dela: `python3 -m venv --clear ~/.video-skill` e instalar de novo a lista abaixo.
- **Mac sem as ferramentas de desenvolvedor da Apple** (`xcode-select -p` falha; o `python3` do Mac só abre com elas): rodar `xcode-select --install`. Abre uma janela da Apple: ela clica em **Instalar** e aceita; leva de 5 a 15 min. Esperar em segundo plano até `xcode-select -p` responder, com o aviso de espera 🖤, e seguir sozinho.
- **Windows sem Python:** `winget install -e --id Python.Python.3.12` (pode aparecer a janela do Windows pedindo permissão: ela clica em Sim). Sem o winget: o instalador do python.org, marcando "Add python.exe to PATH". O ambiente do editor no Windows é `py -3.12 -m venv %USERPROFILE%\.video-skill` e o pip fica em `%USERPROFILE%\.video-skill\Scripts\pip.exe`.
- Depois: conferir de novo (abaixo) e dizer em uma linha que as ferramentas estão prontas.

Conferir conforme a plataforma:
- **Mac/Linux:** `~/.video-skill/bin/python -c "import cv2, numpy, matplotlib, fontTools"` (Mac: também `import Vision`)
- **Windows:** `%USERPROFILE%\.video-skill\Scripts\python.exe -c "import cv2, numpy, matplotlib, fontTools"`

Se faltar, criar o venv e instalar:

**Mac (Apple Silicon):**
```bash
python3 -m venv ~/.video-skill
~/.video-skill/bin/pip install mlx-whisper opencv-python numpy matplotlib fonttools pyobjc-framework-Vision yt-dlp
```

**Mac (Intel):**
```bash
python3 -m venv ~/.video-skill
~/.video-skill/bin/pip install faster-whisper opencv-python numpy matplotlib fonttools pyobjc-framework-Vision yt-dlp
```

**Windows:**
```bash
py -3.12 -m venv ~/.video-skill
~/.video-skill/Scripts/pip.exe install faster-whisper opencv-python numpy matplotlib fonttools
```

No Mac, `pyobjc-framework-Vision` dá o Apple Vision pro mapa do rosto (`motor/rosto.py`) e pro mapa de legendas de referências; `yt-dlp` baixa os vídeos escolhidos das redes sociais. Se faltar num Mac já configurado, instalar só o que falta: `~/.video-skill/bin/pip install pyobjc-framework-Vision yt-dlp`. Se não instalar mesmo tentando de novo, o editor funciona assim mesmo (rosto pelo método da cor da pele; vídeos da internet ela coloca na pasta de inserções) — dizer isso em uma frase e seguir. No Mac Intel, avisar com carinho que funciona, só um pouco mais devagar.

### 5. Conectando o seu Google Drive (sempre oferecida; ela pode seguir no Mac por agora)

Explicar em duas frases: os vídeos dela ficam no Google Drive (ela sobe pelo navegador, celular ou app) e o editor busca de lá, edita no Mac e devolve o vídeo pronto pro Drive. Pra isso o Mac precisa de uma ferramenta de transporte e de uma autorização dela, **uma vez só**.

**5.1 A ferramenta de transporte (rclone).** Conferir: `rclone version` ou `~/.local/bin/rclone version`. Se faltar, baixar o binário oficial de https://downloads.rclone.org (versão em `version.txt`; arquivo `rclone-<versão>-osx-arm64.zip`, ou `osx-amd64` em Mac Intel), **conferir o SHA256** com o `SHA256SUMS` do mesmo diretório e copiar só o executável pra `~/.local/bin/rclone`. Em uma frase: "é a ferramenta que leva os vídeos do seu Drive pro Mac e devolve o editado; não fica rodando nem guarda cópias".

**5.2 A autorização (Amanda, 2026-11-26: a chave do editor vem no pacote).** O editor já traz a chave do app **Editor de video** da Amanda (`chave-google-editor.json`, nesta pasta; Externo, Em produção). Ela **não** entra no Google Cloud: só autoriza o acesso ao Drive dela, **uma vez**. Avisar antes, numa mensagem só, com botões "Pronto" / "Travei aqui": "Vou abrir o Google no seu navegador. Escolha a conta do seu Drive. Vai aparecer **O Google não verificou este app**: é normal, o app é da Amanda. Clique em **Avançado** (embaixo, à esquerda), depois em **Acessar Editor de video (não seguro)** e em **Continuar**/**Permitir**. Quando aparecer **Success!**, pode fechar a aba." Rodar **em segundo plano** `~/.video-skill/bin/python -I .claude/skills/video-editor-configurar/conectar-drive.py` (espera a autorização até 15 min) e ler a última linha: `PRONTO` = conectado; o resto, tabela do passo 5 do `chave-google.md`. Se o Google recusar o app da Amanda (ex.: "Acesso bloqueado", limite de pessoas), seguir o **plano B**: **`chave-google.md`**, ela cria a chave própria clique por clique e eu rodo `conectar-drive.py --propria`. Cada página do Google abre no navegador dela com `open`, nunca no painel do app; ela **nunca** abre o Terminal nem cola código; eu nunca vejo a senha.

**Já conectado** (instalação antiga que atualizou): se `config/ambiente.json` já tem `"configurado": true` e `rclone lsd gdrive:` funciona, **não refazer nada** desta etapa — dizer "seu Drive já está conectado" e seguir.

**5.3 Gravar a configuração.** `config/ambiente.json`: `{"remote": "gdrive:", "raiz": "Edição de vídeos", "configurado": false, "biblioteca": {"pasta_id": "1C_tqHO2k-w02zYEYLw3pZ4pTt6tHSqN_", "destinos": {"efeitos sonoros": "_audio/efeitos", "musicas": "_audio/musicas", "transicoes": "_transicoes"}}}` (nunca apagar campos que já existam).

**5.4 Pastas no Drive (só com OK).** Mostrar exatamente o que será criado e **esperar o OK** (botões "Pode criar" / "Ainda não"):

```
Meu Drive/Edição de vídeos/
  brutos/                       ← vídeos pra editar
  insercoes/<nome-do-bruto>/    ← imagens e b-roll de cada vídeo
  editados/                     ← vídeos prontos
  _padroes/<padrão>/referencias/
  _marca/meus-editados/
  _backup/                      ← cópias de segurança do projeto
  _audio/musicas/  _audio/efeitos/  _transicoes/   ← biblioteca
```
`~/.video-skill/bin/python -I motor/drive.py status` mostra o que já existe; `~/.video-skill/bin/python -I motor/drive.py criar-estrutura` cria só o que falta (nunca apaga nem renomeia nada). Se as pastas já existirem, usar as que tem.

**5.5 Biblioteca inicial.** Se `config/ambiente.json` tiver `"biblioteca"`: listar com `rclone lsjson -R --files-only "gdrive,root_folder_id=<pasta_id>:"` quantos arquivos e o tamanho total e oferecer: "Tenho uma biblioteca inicial com **N** efeitos sonoros, **N** músicas e **N** transições (~X MB). Quer que eu copie pro seu Drive?" (botões). Com o sim: `~/.video-skill/bin/python -I motor/drive.py copiar-biblioteca`. Depois (copiando ou não), marcar `"configurado": true` e trazer a biblioteca pro Mac: `~/.video-skill/bin/python -I motor/armazem.py biblioteca` (é ela que o editor usa; depois, só o que for novo vem do Drive, sozinho).

**5.6 Vídeos de referência e editados que estejam no Mac.** Se houver vídeos em `padroes/*/referencias/` ou `marcas/*/meus-editados/`: oferecer mover pro Drive (`_padroes/<padrão>/referencias/`, `_marca/meus-editados/`), enviando com `motor/drive.py enviar` (confere tamanho + MD5) e só apagar a cópia do Mac depois de **todos** conferidos, com o OK dela. Dizer quanto espaço foi liberado.

### 6. O Claude no seu Chrome

Pra buscar fotos e vídeos na internet pros vídeos dela (Google Imagens, Pinterest, Instagram, TikTok), o Claude usa a **extensão do Claude no Chrome**. Conferir se a extensão já responde (ferramentas do Claude in Chrome); se não, guiar um passo por mensagem, sempre com botões ("Pronto" / "Não consegui"):
1. "Abra esta página no Chrome: https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn" (se ela preferir ler a explicação em português antes: https://claude-com.translate.goog/claude-in-chrome?_x_tr_sl=en&_x_tr_tl=pt&_x_tr_hl=pt&_x_tr_pto=tc&_x_tr_hist=true).
2. "Clique em **Usar no Chrome** (ou **Adicionar ao Chrome**) e confirme em **Adicionar extensão**."
3. "Clique no ícone do Claude no canto do Chrome e entre com a sua conta do Claude, se ele pedir."
4. "Agora, ainda no Chrome, entre no **instagram.com** com a sua conta do Instagram. Assim eu consigo ver e baixar os vídeos de lá pros seus vídeos."
Se não der certo, tudo bem: o editor funciona sem a extensão — as fotos e vídeos ela coloca na pasta de inserções. Dizer isso em uma frase e seguir.

### 7. A sua marca

Listar as pastas em `marcas/` e ler cada `marca.json`.

A marca só precisa do **nome**. Logo, cor e padrão não fazem parte do cadastro e não são perguntados: o motor funciona sem eles (vídeo sem logo, cor decidida em cada vídeo, padrão escolhido a cada edição). Logo só entra se a pessoa pedir.

**Nenhuma marca existe.** Cadastrar do zero com uma pergunta só, o nome (por exemplo "Qual nome vai nos seus vídeos? Pode ser o seu ou o da sua marca 🖤"), e criar `marcas/<slug>/marca.json`:

```json
{ "nome": "Nome da pessoa" }
```

**Marcas já existem (pré-configuradas).** Apresentar de forma clara o que já tem e o que falta em cada uma:

> Encontrei **N** marcas já prontas
> 1. **nome**
>
> Vamos completar uma por vez. Qual você quer configurar primeiro?

Para cada marca, verificar e completar:
- `nome` é null → perguntar "Qual o nome completo da pessoa ou da marca?"

Completar cada campo no `marca.json`. Não apagar campos que já estão preenchidos.

**Mais de uma marca.** Quando houver mais de uma marca, ao iniciar cada edição o Claude sempre pergunta **de qual marca é o vídeo**. Não existe marca "principal": cada vídeo é de uma marca.

### 8. A primeira cópia de segurança

Rodar `~/.video-skill/bin/python -I motor/backup.py` (primeiro backup).

## Fim

Conferir tudo de novo, em silêncio. Quando estiver tudo certo, um resumo curto com o que foi instalado, nas palavras da tabela "Palavras pra usar" (só o que foi instalado agora; o que já estava no computador entra numa linha só), por exemplo:

> 🎉 Seu computador está pronto pra editar vídeos!
> Instalei os programas que cortam e montam o vídeo, a transcrição e o reconhecimento de rosto. O resto já estava aqui.
> Na sua Mesa tem a pasta **ClaudeCode**, e dentro dela a **<nome da pasta do editor>**. É a sua sala de edição.

Depois, o hábito mais importante, uma vez só. Toda conversa de vídeo tem que ser aberta **nessa pasta**, senão o editor não existe ali. Dar os cliques numa mensagem só (ela faz em sequência; você não está mais naquela conversa depois do primeiro clique, então nunca pedir pra ela voltar e escrever "pronto"):

> Uma última coisa, pra eu sempre achar o seu editor 🏠 São poucos cliques, faça em sequência
> 1. Clique em **Nova sessão** (no alto, à esquerda).
> 2. Embaixo da caixa de mensagem aparece onde eu trabalho. Clique na pasta e escolha **Abrir pasta…**
> 3. Escolha **Mesa**, depois **ClaudeCode**, depois **<nome da pasta do editor>** e clique em **Abrir**.
> Pronto! Agora embaixo da caixa aparece **<nome da pasta do editor>**. Escreva qualquer coisa ali, até "oi", que eu continuo de lá.

Se ela travar num clique, descrever de novo o que ela deve ver na tela, nunca mandar pro Terminal.

Por fim, o próximo passo — modo Drive: "suba um vídeo na pasta **Edição de vídeos → brutos** do seu Google Drive e me avise 🎬"; modo local: "coloque um vídeo na pasta **brutos** e me avise 🎬". Com botões ("Já subi o vídeo" / "Depois"). Se já houver vídeo em `brutos/`, rodar eu mesmo o fluxo do `/video-editor-videos`.

(Usar o nome real da pasta onde ela está — nunca pedir pra renomear.)

## Regras

- Neste fluxo o Claude executa todos os comandos; a pessoa só faz o que exige ela (instalador do Node.js, senha).
- Nunca pedir, ler ou repetir a senha dela, e nunca colocar a senha num comando. Quando o sistema pedir a senha, é ela que digita, na janela do próprio sistema.
- Nunca rodar `sudo`. Nunca pedir pra ela abrir o Terminal e digitar comandos.
- Não instalar nada fora desta lista e não mudar configurações do sistema. Sem Homebrew (o rclone vem como binário oficial conferido pelo SHA256).
- Se ela perguntar "o que você colocou no meu computador?", responder em palavras simples: as ferramentas ficam na pasta escondida `~/.video-skill` e em `~/.local/bin` (o programa de cortar vídeo), o navegador do montador fica no cache do sistema, o transporte do Drive (rclone) fica em `~/.local/bin`, e o editor fica na pasta dele dentro de `~/Desktop/ClaudeCode`. Pra remover tudo, é só apagar essas pastas (a conexão com o Drive também pode ser tirada na conta do Google, em "Apps com acesso à sua conta").

## Se o modo Auto bloquear um comando

Alguns comandos da instalação (download, descompactar, permissão de arquivo, a conexão com o Drive) podem ser recusados pelo modo Auto do Claude sem aparecer o botão Permitir. Aí pedir uma vez: "Embaixo da caixa de mensagem, clique em **Auto** e escolha **Manual**, depois me escreva oi de novo." e rodar o mesmo comando de novo (agora aparece o **Permitir**). Nunca usar terminal com ela: nem o app Terminal, nem a aba de terminal do app (`run_in_terminal`), nem o botão ▶ Run (Amanda, 2026-11-26: confundiu a cliente).
