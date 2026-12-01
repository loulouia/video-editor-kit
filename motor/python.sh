#!/bin/sh
# O Python do editor em qualquer computador, pra todos os avisos automáticos (.claude/settings.json):
#   sh motor/python.sh -I motor/<programa>.py [argumentos]
# Ordem: o do editor no Mac/Linux (~/.video-skill/bin/python), o do editor no Windows (~/.video-skill/Scripts/python.exe),
# e só então um Python do computador. Nunca o python3 "de mentira" da Apple num Mac sem as ferramentas de desenvolvedor
# (abriria a janela de instalação a cada passo): aí sai com 127, como se não houvesse Python.
# (2026-11-30: no Mac do cliente Thomaz o Python do editor não abriu e os avisos nunca rodaram; no Windows o do editor
# fica em Scripts/ e os avisos só procuravam o bin/ do Mac.)
for P in "$HOME/.video-skill/bin/python" "$HOME/.video-skill/Scripts/python.exe"; do
  [ -x "$P" ] && exec "$P" "$@"
done
if [ "$(uname)" = Darwin ] && [ "$(command -v python3)" = /usr/bin/python3 ] && ! xcode-select -p >/dev/null 2>&1; then
  exit 127
fi
command -v python3 >/dev/null 2>&1 && exec python3 "$@"
command -v python >/dev/null 2>&1 && exec python "$@"
exit 127
