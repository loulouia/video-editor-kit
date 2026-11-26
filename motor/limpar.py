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
  - o projeto do CapCut (entrega/*-capcut.zip, ~500 MB) um dia depois de pronto: ele é preparado de novo no botão;
  - o histórico que o HyperFrames guarda de cada montagem (~/.cache/hyperframes/history, 15–70 MB por vídeo, nunca
    usado pelo editor e nunca limpo por ele mesmo): só as entradas de pastas DO EDITOR, de vídeo que não existe mais
    ou sem mudança há mais de 2 dias. As de outros projetos que usam o HyperFrames nunca são tocadas (2026-11-21).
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
    """algum render do HyperFrames rodando agora? Também pela trava da entrega (motor/trava.py): no Windows não há pgrep
    e a limpeza apagaria os quadros que o vídeo final está usando (2026-11-19)."""
    try:
        import trava
        if any(trava.quem(pd) == "entrega" for pd in glob.glob(os.path.join(RAIZ, "projetos", "*"))):
            return True
    except Exception:
        pass
    r = subprocess.run(["pgrep", "-f", "hyperframes"], capture_output=True, text=True) if os.name != "nt" else None
    return bool(r and r.stdout.strip())


def historico_hyperframes(raiz=RAIZ, pasta=None, dias=DIAS, agora=None):
    """entradas do histórico do HyperFrames que são do editor e não servem mais: a pasta da montagem fica dentro do
    editor e (sumiu, ou a entrada não muda há mais de `dias`). Entrada de outro projeto, ou sem dizer de quem é, fica."""
    pasta = pasta or os.path.join(os.path.expanduser("~"), ".cache", "hyperframes", "history")
    velho = (agora or time.time()) - dias * 86400
    raiz = os.path.realpath(raiz) + os.sep
    out = []
    for d in (os.listdir(pasta) if os.path.isdir(pasta) else []):
        e = os.path.join(pasta, d)
        try:
            dono = json.load(open(os.path.join(e, "project.json"), encoding="utf-8")).get("dir") or ""
        except Exception:
            continue
        if not dono or not os.path.realpath(dono).startswith(raiz):
            continue
        if not os.path.isdir(dono) or os.path.getmtime(e) < velho:
            out.append(e)
    return out


def _ajuste_aberto(pd):
    """um Salvar e refazer ou Versão N aberto neste vídeo (ou o trabalho dele rodando)."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import pedidos, trava
        return trava.quem(pd) == "ajuste" or any(p.get("tipo") in ("refazer", "voltar") for p in pedidos.abertos(pd))
    except Exception:  # noqa: BLE001 — na dúvida, fica
        return True


def _mexendo(pd):
    """o vídeo está sendo mexido agora: algum trabalho com a trava, um Salvar e refazer aberto ou um "Quero mexer"
    guardado (cache/_antes_mexer). Na dúvida, conta como mexendo (nada sai)."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import trava
        return bool(trava.quem(pd)) or _ajuste_aberto(pd) or os.path.isdir(os.path.join(pd, "cache", "_antes_mexer"))
    except Exception:  # noqa: BLE001
        return True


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
        prev = os.path.join(pd, "composicao", "preview.json")   # o preview mais recente (sem mp4 desde 2026-11-17)
        if not os.path.exists(prev):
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
        # a cópia do "texto na hora" do Ajuste fino (ajuste.py previa_texto): sobra de uma conversa velha, ou a de antes
        # que ficou no meio (.parte/.velha)
        for f in glob.glob(os.path.join(pd, "cache", "_sombra*")):
            if not f.endswith("_sombra") or os.path.getmtime(f) < velho:
                out.append(f)
        # a cópia do descarte rápido (ajuste.py executar) que sobrou de um trabalho que parou no meio: só sai sem nenhum
        # Salvar e refazer aberto neste vídeo (com ele aberto, é ela que volta o vídeo a como estava)
        f = os.path.join(pd, "cache", "_antes_ajuste")
        if os.path.isdir(f) and os.path.getmtime(f) < time.time() - 3600 and not _ajuste_aberto(pd):
            out.append(f)
        # vídeo entregue que está sendo mexido de novo (trabalho rodando, Salvar e refazer aberto, ou "Quero mexer"
        # guardado) não é limpo: a limpeza do começo de OUTRA conversa apagou os pedaços no meio da montagem
        # (Amanda, 2026-11-26, vídeo da Irit: "mandei mudanças" e o Salvar e refazer parou sem os pedaços)
        if os.path.basename(pd) in entregues and not _mexendo(pd):
            out += glob.glob(os.path.join(pd, "cache", "subject_todos*.webm"))
            p = os.path.join(pd, "cache", "segmentos")
            if os.path.exists(p):
                out.append(p)
    if not renderizando():
        out += glob.glob(os.path.join(tempfile.gettempdir(), "hyperframes-extract-cache-*"))
        out += historico_hyperframes()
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
