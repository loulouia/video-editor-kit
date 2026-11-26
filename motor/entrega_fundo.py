"""O que segue por trás depois do vídeo final (Amanda, 2026-11-19: "enquanto isso ele vai subindo ... pra não travar as
coisas" e "o sistema fica enrolando até subir no drive, e não informa o usuário ... que ele está compactando, subindo pro
Google Drive"). O entregar.py chama este script em segundo plano logo depois de pôr o vídeo na pasta editados: o vídeo
já aparece na aba Entrega com o botão Baixar e o Claude segue pra capa e a legenda, sem esperar.

Cada passo vira um item na aba Entrega (painel.json -> guardar.itens, painel.guardar): "fazendo" com o detalhe
("compactando"), depois "feito" ou "erro" com uma frase clara.

Passos:
  1. guardar_fora(): nada na versão local. No pacote das clientes (modo Google Drive) é AQUI que entra a subida do
     vídeo final e das inserções pro Drive, conferida (antes ficava no entregar.py, travando a entrega).
  2. a cópia de segurança (motor/backup.py): "compactando" -> "guardada" (nas clientes, o backup.py também sobe pro Drive).

Uso: python motor/entrega_fundo.py projetos/<slug>     (também depois da capa e da legenda aprovadas: refaz só a cópia)
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painel, trava

AQUI = os.path.dirname(os.path.abspath(__file__))


def guardar_fora(pj, nome):
    """versão local: o vídeo já está na pasta editados do computador, nada a enviar."""
    return True


def _uma_por_vez(limite_s=1800):
    """uma cópia de segurança por vez no computador inteiro (a da entrega e a de depois da capa aprovada podiam rodar
    juntas e escrever o mesmo .zip no mesmo minuto): espera a outra terminar (até 30 min) e pega a vez."""
    import time
    marca = os.path.join(os.path.dirname(AQUI), "_backup", ".fazendo")
    os.makedirs(os.path.dirname(marca), exist_ok=True)
    t0 = time.time()
    while time.time() - t0 < limite_s:
        try:
            fd = os.open(marca, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode()); os.close(fd)
            import atexit
            atexit.register(lambda: os.path.exists(marca) and os.remove(marca))
            return
        except FileExistsError:
            try:
                pid = open(marca).read().strip()
                if pid and not trava.vivo(pid):
                    raise OSError("a outra morreu")
            except OSError:
                try:
                    os.remove(marca)               # sobra de uma que morreu
                except OSError:
                    pass
                continue
            time.sleep(3)


def main(pj):
    p = json.load(open(os.path.join(pj, "projeto.json"), encoding="utf-8"))
    nome = ((p.get("entregas") or [{}])[-1]).get("arquivo") or ""
    try:
        guardar_fora(pj, nome)
    except Exception as e:      # nunca derruba a cópia de segurança
        print("guardar_fora:", repr(e), file=sys.stderr)
    painel.guardar(pj, "backup", "Cópia de segurança", "fazendo", "compactando")
    _uma_por_vez()
    b = subprocess.run([sys.executable, "-I", os.path.join(AQUI, "backup.py")], capture_output=True, text=True)
    if b.returncode == 0:
        painel.guardar(pj, "backup", "Cópia de segurança", "feito", "guardada")
    else:
        painel.guardar(pj, "backup", "Cópia de segurança", "erro",
                       "não deu agora; tento de novo na próxima entrega")
        print(b.stderr[-500:], file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
