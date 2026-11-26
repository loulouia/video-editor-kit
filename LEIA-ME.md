# Editor de Vídeo

Pipeline de edição de vídeos curtos (Reels/TikTok, 1080×1920) feito em código, orquestrado pelo Claude Code. A edição acontece no seu computador, com os vídeos nas pastas do Mac. Se a Amanda combinou com você o **Google Drive**, os vídeos ficam no seu Drive (você sobe pelo navegador, celular ou app do Drive, e o editado volta pra lá).

## Como funciona

Você coloca o vídeo bruto na pasta `brutos` (no Mac, ou no seu Drive se usar o Drive), pede no chat, e o Claude Code edita o vídeo no estilo que você escolher. Tudo acontece numa página do seu navegador (`http://localhost:8787`), com uma aba por etapa: **Escolhas · Mídias · Storyboard · Preview · Entrega** (+ Semana). Você escolhe, aprova e comenta ali; quando aprovar o vídeo, o Claude faz o vídeo final, a capa e a legenda do post.

## Requisitos

- **App do Claude** (aba Code) — os botões de confirmação do chat dependem dele
- **macOS** (de preferência com chip Apple: M1, M2…)
- **Google Drive** (só se a Amanda combinou com você; conectado uma vez, na configuração)
- **Google Chrome com a extensão do Claude** (opcional: pra buscar fotos e vídeos na internet)
- Espaço em disco: ~5 GB pros programas e uns 3 GB livres pra fazer um vídeo de 3 min do começo ao fim

## Sobre o nome `.nosync`

A pasta do editor termina em **`.nosync`** de propósito (instalação: `~/Desktop/ClaudeCode/video-editor.nosync`). O `.nosync` impede o iCloud de sincronizar a pasta — sem isso, com "Mesa e Documentos" no iCloud e pouco espaço, o macOS pode tirar os arquivos do disco. Não tire o `.nosync` do nome e não mude a pasta de lugar.

## Primeiro uso

1. Abra esta pasta no Claude Code
2. Escreva qualquer coisa no chat (ex.: "oi"). O Claude confere sozinho o que falta, instala (ffmpeg, Node.js, Python, HyperFrames), conecta o seu Google Drive se a Amanda combinou isso com você (você só autoriza o acesso uma vez, no navegador), te guia na extensão do Claude no Chrome e cadastra sua marca

## Pastas do projeto

Na pasta do editor, no Mac (quem usa o Google Drive tem as mesmas pastas no Drive, em `Edição de vídeos/`, e o Mac fica com a cópia de trabalho durante a edição):

```
brutos/           ← coloque aqui os vídeos pra editar
insercoes/        ← imagens e b-roll de cada vídeo (uma subpasta por bruto)
editados/         ← vídeos prontos saem aqui
projetos/         ← decisões de cada vídeo (gerenciado pelo motor)
padroes/          ← os estilos de edição
marcas/           ← cada criador (nome)
motor/            ← scripts do pipeline (não mexa aqui)
_backup/          ← backups automáticos (5 mais recentes)
_audio/musicas/   ← sua biblioteca de músicas
_audio/efeitos/   ← sua biblioteca de efeitos sonoros
_transicoes/      ← sua biblioteca de transições em vídeo
```

## Comandos

Você não precisa digitar comandos: peça em palavras ("tem vídeo novo?", "edita esse vídeo", "cria um estilo novo") e o Claude executa tudo. Os atalhos abaixo fazem o mesmo, se preferir.

| Atalho | O que faz |
|---|---|
| `/video-editor-configurar` | Primeiro uso: instala ferramentas e cadastra a marca (nome) |
| `/video-editor-videos` | Mostra os vídeos (novos, em andamento, entregues) |
| `/video-editor-verificar` | Verifica se tem vídeo novo em `brutos/` |
| `/video-editor-editar` | Edita um vídeo (ou reabre um já entregue) |
| `/video-editor-entregar` | Renderiza e entrega o vídeo aprovado |
| `/video-editor-novo-padrao` | Cria um estilo de edição novo |
| `/video-editor-atualizar` | Atualiza o editor e os estilos (quando houver versão nova) |

## Editar um vídeo

1. Coloque o vídeo bruto em `brutos/`
2. Se tiver imagens ou b-roll pra esse vídeo, coloque em `insercoes/<nome-do-bruto>/`
3. Avise no chat ("coloquei um vídeo novo") — o Claude confirma a marca e abre a página do vídeo
4. Escolha o modo: **Direto ao resultado** (rápido) ou **Passo a passo** (você aprova cada etapa na página)
5. No Preview (Ajuste fino), assista e mude o que quiser clicando na linha do tempo
6. Aprove o vídeo na página: o Claude faz o vídeo final, a capa e a legenda

O vídeo pronto vai pra `editados/`. Quem usa o Google Drive: vai pro `editados/` do Drive (conferido), e depois da entrega o Claude pergunta se pode apagar a cópia do Mac pra liberar espaço — tudo fica guardado no Drive.

## Biblioteca de áudio e transições

As pastas `_audio/` e `_transicoes/` são sua biblioteca pessoal. Coloque músicas, efeitos sonoros e transições que você tem direito de usar. Eles ficam disponíveis pra qualquer vídeo, e o estilo decide quando e como usar.

## Backup

Após cada entrega, o motor cria um backup automático (zip, 5 mais recentes) em `_backup/` (quem usa o Google Drive: no `_backup/` do Drive). Sem Drive, o backup fica no Mac: se quiser segurança extra, copie a pasta pra um HD externo ou serviço de nuvem.

## Atualizações

Ao abrir o projeto, o Claude verifica automaticamente se tem versão nova do editor ou dos estilos. Se tiver, ele pergunta se você quer atualizar. Você também pode digitar `/video-editor-atualizar` a qualquer momento.

## Os estilos

Cada estilo é um jeito pronto de editar (legenda, zoom, ritmo, como as fotos entram), e você ajusta o que quiser na aba Escolhas:
- **Amanda** (o mais completo: fotos e vídeos em vários jeitos, legenda em palavras de tamanhos diferentes, zooms), **Amanda 2**, **Shelby Sapp (TikTok)** e **Elegante** (legenda em itálico serifado, palavra por palavra, com as pausas cortadas sozinhas).
- Os estilos que você criar ou salvar na aba Escolhas ficam com você e nunca mudam nas atualizações.

## Criar um estilo novo

Dois caminhos:

**A. Partir dos seus vídeos editados:** coloque seus editados em `marcas/<sua-marca>/meus-editados/` e o Claude analisa seu estilo.

**B. Copiar referências:** coloque 2–3 vídeos do mesmo criador em `padroes/<nome>/referencias/` e diga o que gosta em cada um. O Claude mede o ritmo, legendas, inserções, cor e monta uma proposta. Você aprova cada decisão.

Nos dois caminhos o Claude lê **cada segundo** de cada vídeo e monta um catálogo de **layouts** (os jeitos de colocar foto ou vídeo na tela). Você recebe uma folha por vídeo com todos os quadros e o layout de cada um, pra conferir. O estilo é criado em etapas e fica marcado como "em criação" até você aprovar tudo.

Depois é só pedir no chat (ex.: "cria um estilo novo chamado minimalista"). O Claude confirma primeiro qual marca usar (ou cria a sua, se ainda não houver nenhuma) e roda tudo sozinho.

## Cross-platform

- **Apple Silicon Mac:** transcrição rápida com mlx-whisper (GPU nativa)
- **Intel Mac / Windows:** transcrição com faster-whisper (CPU)
- **ffmpeg:** instalado como binário direto (sem Homebrew)
- **Node.js:** instalador oficial de nodejs.org
