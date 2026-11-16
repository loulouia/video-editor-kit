"""Trava de montagem por vídeo (Amanda, 2026-11-12): o "Salvar e refazer" do Ajuste fino e o projeto do CapCut remontam
o mesmo vídeo (montar_layouts.py, cache/layouts.json); rodando juntos, um estragava a montagem do outro. Quem monta
pega a trava (cache/trabalhando.json, com o número do processo); quem chega depois recusa com uma frase clara.
A trava de um processo que já morreu (computador reiniciou) não conta.

    with trava.segurar(pd, "capcut"):   ...      # RuntimeError("…") se outro trabalho está montando este vídeo
    trava.quem(pd)  ->  "ajuste" | "capcut" | None
"""
import contextlib, json, os, time

NOMES = {"ajuste": "refazendo o vídeo com as suas mudanças (Salvar e refazer)",
         "capcut": "preparando o projeto do CapCut"}


def _arq(pd):
    return os.path.join(pd, "cache", "trabalhando.json")


def _vivo(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError, TypeError):
        return False


def quem(pd):
    try:
        d = json.load(open(_arq(pd), encoding="utf-8"))
    except Exception:
        return None
    return d.get("o_que") if _vivo(d.get("pid")) else None


@contextlib.contextmanager
def segurar(pd, o_que):
    outro = quem(pd)
    if outro and outro != o_que:
        raise RuntimeError(f"espere terminar: estou {NOMES.get(outro, outro)} neste vídeo")
    if outro == o_que:
        raise RuntimeError(f"já estou {NOMES.get(o_que, o_que)} neste vídeo")
    os.makedirs(os.path.dirname(_arq(pd)), exist_ok=True)
    with open(_arq(pd), "w", encoding="utf-8") as f:
        json.dump({"o_que": o_que, "pid": os.getpid(), "desde": time.time()}, f)
    try:
        yield
    finally:
        try:
            if json.load(open(_arq(pd), encoding="utf-8")).get("pid") == os.getpid():
                os.remove(_arq(pd))
        except Exception:
            pass
