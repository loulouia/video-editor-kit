#!/bin/sh
# Quando o aviso automático não consegue rodar (sem Python que abra), o Claude da pessoa nunca segue calado:
#   sh motor/sem_python.sh inicio    no começo da conversa (o motor/inicio.py não rodou)
#   sh motor/sem_python.sh regras    antes de cada ferramenta (o motor/lembrar_regras.py não rodou)
# Diz o que falta neste computador e manda o Claude consertar na hora, ele mesmo, pelo passo 4 do /video-editor-configurar
# ("Primeiro, um Python que funcione"), dizendo à pessoa só o que é dela fazer (clicar em Instalar na janela da Apple, a
# senha do computador). Na pasta de uma cliente, enquanto as regras não rodam, recusa mexer no sistema do editor (motor,
# regras, páginas, skills, estilos prontos), como a trava de verdade faria. Só usa o sh: roda sem Python nenhum.
# (Amanda, 2026-12-01: "O Claude e o editor dele precisam direcionar caso ele precise fazer algo ou instalar algo ou
# alguma ferramenta que nao tem instalada ou pronta, e nao simplesmente travar e esperar um diagnóstico!")
MODO="$1"
ENTRADA=""
[ "$MODO" = regras ] && [ ! -t 0 ] && ENTRADA="$(cat 2>/dev/null)"

# um Python que abre de verdade? (só roda aqui, quando o aviso já falhou: nunca a cada passo)
abre() { [ -x "$1" ] && "$1" -c "" >/dev/null 2>&1; }
ED=""
for P in "$HOME/.video-skill/bin/python" "$HOME/.video-skill/Scripts/python.exe"; do
  { [ -e "$P" ] || [ -L "$P" ]; } && ED="$P"
done
STUB=""
[ "$(uname)" = Darwin ] && [ "$(command -v python3)" = "${EDITOR_TESTE_PY_APPLE:-/usr/bin/python3}" ] && ! xcode-select -p >/dev/null 2>&1 && STUB=1
OUTRO=""
if [ -z "$STUB" ]; then
  for c in python3 python; do
    q="$(command -v $c 2>/dev/null)"; [ -n "$q" ] && abre "$q" && { OUTRO="$q"; break; }
  done
fi

if [ -n "$ED" ] && abre "$ED"; then
  # o Python do editor abre: quem falhou foi o programa, não o computador
  [ "$MODO" = inicio ] && printf '%s\n' '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"[editor] O começo do editor deu erro (motor/inicio.py), mas as ferramentas abrem. Antes de editar, rode você mesmo sh motor/python.sh -I motor/inicio.py pra ver o erro e resolver o que for deste computador; se a causa não aparecer, ofereça à pessoa o pacote de diagnóstico (motor/diagnostico.py)."}}'
  exit 0
fi
[ -n "$OUTRO" ] && [ "$MODO" = regras ] && exit 0   # o python.sh já usa esse: aqui só cai por erro do programa

if [ -n "$ED" ]; then
  FALTA="o Python do editor (a pasta escondida ~/.video-skill) existe mas não abre, em geral porque o Python do computador em que ele foi feito foi atualizado ou apagado"
else
  FALTA="o Python do editor (a pasta escondida ~/.video-skill) não está instalado"
fi
if [ -n "$STUB" ]; then
  FALTA="$FALTA, e o Mac não tem as ferramentas de desenvolvedor da Apple (sem elas o python3 do Mac não abre)"
elif [ -z "$OUTRO" ]; then
  FALTA="$FALTA, e não há outro Python neste computador"
fi
# no Editor Reels (pasta com .editor-reels) o passo a passo de configurar é o do plugin
PASSO="pelo passo 4 do /video-editor-configurar (Primeiro, um Python que funcione)"
[ -f .editor-reels ] && PASSO="pela etapa 6 da skill configurar do Editor Reels (o ambiente Python)"
TEXTO="[editor] ATENÇÃO, antes de qualquer outra coisa: $FALTA. Por isso as regras de cada etapa e a trava do editor NÃO estão rodando. Conserte agora, você mesmo, $PASSO, e só então siga com o que a pessoa pediu. Diga a ela em uma frase o que falta e o que ela vai ver (por exemplo a janela da Apple pra instalar as ferramentas: ela clica em Instalar e espera). Nunca deixe a pessoa sem o próximo passo, nunca peça um diagnóstico pra isso e nunca siga editando sem consertar."

if [ "$MODO" = inicio ]; then
  printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$TEXTO"
  exit 0
fi

# antes de cada ferramenta: na pasta de uma cliente, nada do sistema do editor muda enquanto as regras não rodam
if [ ! -f .autora ] && [ -n "$ENTRADA" ]; then
  RAIZ="$(pwd)"
  FERR="$(printf '%s' "$ENTRADA" | sed -n 's/.*"tool_name" *: *"\([A-Za-z]*\)".*/\1/p')"
  ALVO=""
  case "$FERR" in
    Edit|Write|MultiEdit|NotebookEdit)
      ALVO="$(printf '%s' "$ENTRADA" | sed -n -E 's/.*"(file_path|notebook_path)" *: *"([^"]*)".*/\2/p')"
      for R in "$RAIZ" "$(pwd -P)" "$PWD" "/private$RAIZ" "${RAIZ#/private}"; do ALVO="${ALVO#"$R"/}"; done ;;
    Bash)
      ALVO="$(printf '%s' "$ENTRADA" | sed -n 's/.*"command" *: *"\(.*\)".*/\1/p' | sed 's/\\n/\
/g' | grep -E '(>|(^|[^A-Za-z])(tee|cp|mv|rm|rsync)[[:space:]]|sed[[:space:]]+-i)[^|;&]*(CLAUDE\.md|LEIA-ME\.md|motor/|\.claude/|padroes/)' \
        | grep -v -E 'settings\.local\.json|padroes/meu-' | head -1)"
      [ -n "$ALVO" ] && ALVO="motor/" ;;
  esac
  case "$ALVO" in
    CLAUDE.md|LEIA-ME.md|motor/*|.claude/settings.local.json) [ "$ALVO" = .claude/settings.local.json ] && ALVO="" ;;
    .claude/*) ;;
    padroes/meu-*) ALVO="" ;;
    padroes/*) ;;
    *) ALVO="" ;;
  esac
  if [ -n "$ALVO" ]; then
    printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"%s Nesta pasta o sistema do editor não muda."}}\n' "$TEXTO"
    exit 0
  fi
fi
# o resto passa, com o aviso uma vez por conversa (a correção pede comandos: nada aqui trava o conserto)
SID="$(printf '%s' "$ENTRADA" | sed -n 's/.*"session_id" *: *"\([A-Za-z0-9_-]*\)".*/\1/p')"
MARCA="${TMPDIR:-/tmp}/editor-sem-python-${SID:-sem-sessao}"
[ -f "$MARCA" ] && exit 0
: > "$MARCA" 2>/dev/null
printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","additionalContext":"%s"}}\n' "$TEXTO"
exit 0
