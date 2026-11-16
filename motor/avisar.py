"""Aviso do computador quando um trabalho longo termina (Amanda, 2026-11-12: "o preview do C0290 está pronto" sem
precisar ficar olhando o chat). Mac: notificação do sistema com som; Windows: balão do PowerShell; Linux: notify-send.
Nunca trava nada: se não der pra avisar, segue em silêncio.
Chamado pelo painel.py quando a etapa é liberada pra pessoa (`pronto`). À mão: python motor/avisar.py "título" "texto"
"""
import platform, subprocess, sys


def avisar(titulo, texto):
    try:
        s = platform.system()
        if s == "Darwin":
            esc = lambda x: x.replace("\\", "\\\\").replace('"', '\\"')
            subprocess.run(["osascript", "-e", f'display notification "{esc(texto)}" with title "{esc(titulo)}" sound name "Glass"'],
                           capture_output=True, timeout=10)
        elif s == "Windows":
            ps = ("[reflection.assembly]::loadwithpartialname('System.Windows.Forms')|Out-Null;"
                  "$n=New-Object System.Windows.Forms.NotifyIcon;$n.Icon=[System.Drawing.SystemIcons]::Information;"
                  f"$n.Visible=$true;$n.ShowBalloonTip(8000,'{titulo}','{texto}',0);Start-Sleep 9")
            subprocess.Popen(["powershell", "-NoProfile", "-Command", ps])
        else:
            subprocess.run(["notify-send", titulo, texto], capture_output=True, timeout=10)
    except Exception:
        pass


if __name__ == "__main__":
    avisar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "")
