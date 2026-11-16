# Editor de Vídeo

Pipeline de edição de vídeos curtos (Reels/TikTok, 1080×1920) feito em código, orquestrado pelo Claude Code. A edição acontece no seu computador; os vídeos ficam no seu **Google Drive** (você sobe o vídeo pelo navegador, celular ou app do Drive, e o editado volta pra lá).

## Como funciona

Você sobe o vídeo bruto na pasta `brutos` do seu Drive, pede a edição no chat, e o Claude Code edita o vídeo seguindo o padrão visual que você escolher. Você assiste ao preview, pede ajustes, e quando aprovar o Claude renderiza o vídeo final.

## Requisitos

- **App do Claude** (aba Code) — os botões de confirmação do chat dependem dele
- **macOS** (de preferência com chip Apple: M1, M2…)
- **Google Drive** (conectado uma vez, na configuração)
- **Google Chrome com a extensão do Claude** (opcional: pra buscar fotos e vídeos na internet)
- ~10 GB de espaço livre em disco enquanto edita (o vídeo vem do Drive só durante a edição)

## Sobre o nome `.nosync`

A pasta do editor termina em **`.nosync`** de propósito (instalação: `~/Desktop/ClaudeCode/video-editor.nosync`). O `.nosync` impede o iCloud de sincronizar a pasta — sem isso, com "Mesa e Documentos" no iCloud e pouco espaço, o macOS pode tirar os arquivos do disco. Não tire o `.nosync` do nome e não mude a pasta de lugar.

## Primeiro uso

1. Abra esta pasta no Claude Code
2. Escreva qualquer coisa no chat (ex.: "oi"). O Claude confere sozinho o que falta, instala (ffmpeg, Node.js, Python, HyperFrames), conecta o seu Google Drive (com uma chave sua, passo a passo), te guia na extensão do Claude no Chrome e cadastra sua marca

## Pastas do projeto

No seu Google Drive, em `Edição de vídeos/` (as mesmas pastas existem no Mac como cópia de trabalho durante a edição):

```
brutos/           ← suba aqui os vídeos pra editar
insercoes/        ← imagens e b-roll de cada vídeo (uma subpasta por bruto)
editados/         ← vídeos prontos saem aqui
projetos/         ← decisões de cada vídeo (gerenciado pelo motor)
padroes/          ← estilos visuais de edição
marcas/           ← cada criador (nome)
motor/            ← scripts do pipeline (não mexa aqui)
_backup/          ← backups automáticos (5 mais recentes)
_audio/musicas/   ← sua biblioteca de músicas
_audio/efeitos/   ← sua biblioteca de efeitos sonoros
_transicoes/      ← sua biblioteca de transições em vídeo
```

## Comandos

Você não precisa digitar comandos: peça em palavras ("tem vídeo novo?", "edita esse vídeo", "cria um padrão novo") e o Claude executa tudo. Os atalhos abaixo fazem o mesmo, se preferir.

| Atalho | O que faz |
|---|---|
| `/video-editor-configurar` | Primeiro uso: instala ferramentas e cadastra a marca (nome) |
| `/video-editor-videos` | Mostra os vídeos (novos, em andamento, entregues) |
| `/video-editor-verificar` | Verifica se tem vídeo novo em `brutos/` |
| `/video-editor-editar` | Edita um vídeo (ou reabre um já entregue) |
| `/video-editor-entregar` | Renderiza e entrega o vídeo aprovado |
| `/video-editor-novo-padrao` | Cria um padrão de edição novo |
| `/video-editor-atualizar` | Atualiza o motor e padrões (quando houver versão nova) |

## Editar um vídeo

1. Coloque o vídeo bruto em `brutos/`
2. Se tiver imagens ou b-roll pra esse vídeo, coloque em `insercoes/<nome-do-bruto>/`
3. Avise no chat ("coloquei um vídeo novo") — o Claude confirma a marca e o padrão
4. Escolha o modo: **Direto ao resultado** (rápido) ou **Passo a passo** (mais controle)
5. Assista ao preview e peça ajustes
6. Quando aprovar, diga "pode entregar"

O vídeo pronto vai pra `editados/` no seu Drive (conferido). Depois da entrega, o Claude pergunta se pode apagar a cópia do Mac pra liberar espaço — tudo fica guardado no Drive.

## Biblioteca de áudio e transições

As pastas `_audio/` e `_transicoes/` são sua biblioteca pessoal. Coloque músicas, efeitos sonoros e transições que você tem direito de usar. Eles ficam disponíveis pra qualquer vídeo, e o padrão de edição decide quando e como usar.

## Backup

Após cada entrega, o motor cria um backup automático (zip, 5 mais recentes) na pasta `_backup/` do seu Drive.

## Atualizações

Ao abrir o projeto, o Claude verifica automaticamente se tem versão nova do motor ou dos padrões. Se tiver, ele pergunta se você quer atualizar. Você também pode digitar `/video-editor-atualizar` a qualquer momento.

## Padrão básico

O padrão `basico` (em criação) tem legenda em itálico serifado (Instrument Serif, fonte livre), que aparece palavra por palavra junto com a sua voz, em blocos de até 3 linhas com uma palavra de destaque maior. Na aba Escolhas você escolhe o estilo da legenda (blocos com 3 linhas, blocos com 2 linhas ou simples) e se quer o brilho (glow). As pausas e os respiros são cortados sozinhos.

## Criar um padrão novo

Dois caminhos:

**A. Partir dos seus vídeos editados:** coloque seus editados em `marcas/<sua-marca>/meus-editados/` e o Claude analisa seu estilo.

**B. Copiar referências:** coloque 2–3 vídeos do mesmo criador em `padroes/<nome>/referencias/` e diga o que gosta em cada um. O Claude mede o ritmo, legendas, inserções, cor e monta uma proposta. Você aprova cada decisão.

Nos dois caminhos o Claude lê **cada segundo** de cada vídeo e monta um catálogo de **layouts** (os jeitos de colocar foto ou vídeo na tela). Você recebe uma folha por vídeo com todos os quadros e o layout de cada um, pra conferir. O padrão é criado em etapas e fica marcado como "em criação" até você aprovar tudo.

Depois é só pedir no chat (ex.: "cria um padrão novo chamado minimalista"). O Claude confirma primeiro qual marca usar (ou cria a sua, se ainda não houver nenhuma) e roda tudo sozinho.

## Cross-platform

- **Apple Silicon Mac:** transcrição rápida com mlx-whisper (GPU nativa)
- **Intel Mac / Windows:** transcrição com faster-whisper (CPU)
- **ffmpeg:** instalado como binário direto (sem Homebrew)
- **Node.js:** instalador oficial de nodejs.org
