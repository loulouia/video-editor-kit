"""Limpeza automática do disco (Amanda, 2026-11-12: o espaço acabou duas vezes no C0290). Apaga SÓ o que o próprio
motor criou e não serve mais — nunca arquivo da pessoa (brutos, inserções, editados, músicas), nunca o que a página
mostra (storyboard/q, cache/midias, preview, entregues — regra "tudo que a página mostra fica guardado").

O que sai:
  - cópias de segurança grandes de antes dos respiros (*.antes-respiros.webm/.mp4) quando já existe preview depois delas;
  - pedaços e quadros em cache que nenhuma montagem usa há mais de 2 dias (cache/segmentos, cache/quadros);
  - sobras do render (composicao/renders, .hf-segments, snapshots, .thumbnails);
  - o cache de quadros que o HyperFrames deixa na pasta temporária do sistema (quando nenhum render está rodando);
  - vídeo já entregue: o recorte com todo mundo (cache/subject_todos.webm) e os pedaços (cache/segmentos). O recorte só
    dela (cache/subject.webm, ~60 MB num vídeo de 3 min) fica: refazê-lo leva ~20 min no Ajuste fino e no CapCut;
  - o projeto do CapCut (entrega/*-capcut.zip, ~500 MB) um dia depois de pronto: ele é preparado de novo no botão.
Roda sozinho no começo da sessão (inicio.py) e antes de cada preview (preview.py). À mão:
  python motor/limpar.py            (todos os projetos)   ·   --mostrar  (só lista, não apaga)
"""
import glob, json, os, shutil, subprocess, sys, tempfile, time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DIAS = 2
ZIP_HORAS = 24      # o .zip do CapCut fica um dia (dá tempo de baixar de novo) e depois sai


def tamanho(p):
    if os.path.isfile(p):
        return os.path.getsize(p)
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs if os.path.exists(os.path.join(r, f)))


def renderizando():
    r = subprocess.run(["pgrep", "-f", "hyperframes"], capture_output=True, text=True) if os.name != "nt" else None
    return bool(r and r.stdout.strip())


def alvos():
    out = []
    velho = time.time() - DIAS * 86400
    reg = {}
    try:
        reg = json.load(open(os.path.join(RAIZ, "registro.json"), encoding="utf-8"))
    except Exception:
        pass
    vs = reg.get("videos", []) if isinstance(reg, dict) else []
    entregues = {v.get("slug") for v in vs if isinstance(v, dict) and str(v.get("etapa", "")).startswith("entreg")}
    for pd in glob.glob(os.path.join(RAIZ, "projetos", "*")):
        if not os.path.isdir(pd):
            continue
        prev = os.path.join(pd, "composicao", "preview.mp4")
        tprev = os.path.getmtime(prev) if os.path.exists(prev) else 0
        for f in glob.glob(os.path.join(pd, "cache", "*.antes-*.webm")) + glob.glob(os.path.join(pd, "composicao", "assets", "*.antes-*.mp4")):
            if tprev > os.path.getmtime(f):
                out.append(f)
        for sub in ("segmentos", "quadros"):
            for f in glob.glob(os.path.join(pd, "cache", sub, "*")):
                if os.path.getatime(f) < velho and os.path.getmtime(f) < velho:
                    out.append(f)
        for d in ("renders", ".hf-segments", "snapshots", ".thumbnails"):
            p = os.path.join(pd, "composicao", d)
            if os.path.exists(p):
                out.append(p)
        for f in glob.glob(os.path.join(pd, "entrega", "*-capcut.zip")) + glob.glob(os.path.join(pd, "entrega", "*-capcut.zip.parte")):
            if os.path.getmtime(f) < time.time() - ZIP_HORAS * 3600:
                out.append(f)
        if os.path.basename(pd) in entregues:
            out += glob.glob(os.path.join(pd, "cache", "subject_todos*.webm"))
            p = os.path.join(pd, "cache", "segmentos")
            if os.path.exists(p):
                out.append(p)
    if not renderizando():
        out += glob.glob(os.path.join(tempfile.gettempdir(), "hyperframes-extract-cache-*"))
    return out


def limpar(mostrar=False):
    total = 0
    for p in alvos():
        t = tamanho(p)
        total += t
        if not mostrar:
            shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
    livre = shutil.disk_usage(os.path.expanduser("~")).free / 1e9
    print(f"limpeza: {total / 1e6:.0f} MB {'podem sair' if mostrar else 'liberados'} · {livre:.1f} GB livres no disco")
    return total, livre


if __name__ == "__main__":
    limpar("--mostrar" in sys.argv)
