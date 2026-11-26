"""SOM NA PRÉVIA DO CELULAR (aba Escolhas; Amanda, 2026-11-18: "ouvir sua fala com a legenda não está funcionando").

As prévias de vídeos feitos antes de 2026-11-13 (o C0290, por exemplo) foram cortadas sem o áudio: o botão "Ouvir a sua
fala com a legenda" ligava o som de um vídeo mudo. Aqui a prévia é refeita com o som (motor/filtros.py, o mesmo dos
vídeos novos) e só os endereços dos vídeos e miniaturas de cada filtro são trocados nas perguntas da aba — as respostas
dela continuam, e nada mais muda (nem a etapa do vídeo). O servidor chama sozinho, em segundo plano, quando a aba
Escolhas abre com uma prévia sem som.

Uso: python motor/previa_som.py projetos/<slug>            (refaz se precisar)
     python motor/previa_som.py projetos/<slug> --ver      (só diz se precisa)
"""
import json, os, subprocess, sys
try:   # as pastas onde o editor instala o ffmpeg e o ffprobe (~/.local/bin) entram no PATH (config.garantir_path)
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    import config as _config_path  # noqa: F401
except Exception:
    pass

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)


def _ler(f, padrao=None):
    try:
        with open(f, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return padrao


def tem_audio(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0", arq],
                       capture_output=True, text=True)
    return "audio" in r.stdout


def videos_da_previa(pd):
    pl = (_ler(os.path.join(pd, "painel.json"), {}) or {}).get("plano") or {}
    out = []
    for q in pl.get("perguntas") or []:
        if q.get("id") == "filtro":
            out += [o["video"] for o in q.get("opcoes") or [] if o.get("video")]
    return out


def precisa(pd):
    """alguma prévia de filtro sem som (ou o vídeo sumiu), ou a prévia do estilo narrado feita com as fotos da aba Mídias
    (antes de 2026-11-18; previa_narrado.AMOSTRA_V): refazer."""
    vs = videos_da_previa(pd)
    if not vs:
        return False
    pl = (_ler(os.path.join(pd, "painel.json"), {}) or {}).get("plano") or {}
    narr = [q for q in pl.get("perguntas") or [] if q.get("id") == "filtro" and q.get("padrao") and
            (_ler(os.path.join(os.path.dirname(os.path.dirname(pd)), "padroes", q["padrao"], "padrao.json"), {}) or {}).get("modo") == "narrado"]
    if narr:
        try:
            with open(os.path.join(pd, "escolhas", "narrado_amostra.txt"), encoding="utf-8") as fh:
                feita = fh.read().strip()
        except OSError:
            feita = ""
        import previa_narrado
        if feita != previa_narrado.AMOSTRA_V:
            return True
    for v in vs[:3]:          # os vídeos de uma mesma passada são feitos iguais: 3 bastam
        f = os.path.join(pd, v)
        if not os.path.exists(f) or not tem_audio(f):
            return True
    return False


def consertar(pd, trava=None):
    pl = (_ler(os.path.join(pd, "painel.json"), {}) or {}).get("plano") or {}
    qs = pl.get("perguntas") or []
    padroes = sorted({q["padrao"] for q in qs if q.get("id") == "filtro" and q.get("padrao")})
    gq = next((q for q in qs if q.get("id") == "gancho"), None)
    ganchos = [o["texto"] for o in (gq or {}).get("opcoes") or [] if o.get("id") in ("a", "b", "c") and o.get("texto")]
    cmd = [sys.executable, "-I", os.path.join(AQUI, "filtros.py"), pd] + sum((["--padrao", p] for p in padroes), []) \
        + (["--evitar", " ".join(ganchos)] if ganchos else [])
    r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    txt = r.stdout
    try:
        novas = json.loads(txt[min(i for i in (txt.find("["), txt.find("{")) if i >= 0):])
    except Exception:
        raise RuntimeError("não consegui refazer a prévia: " + (r.stderr or "").strip()[-200:])
    novas = novas if isinstance(novas, list) else [novas]
    por_padrao = {q.get("padrao"): {o["id"]: o for o in q.get("opcoes") or []} for q in novas}

    def gravar():
        f = os.path.join(pd, "painel.json")
        import json_seguro   # sob a trava entre programas; arquivo que não abre NUNCA vira {} (revisão de 2026-11-21)
        n = 0
        with json_seguro.editar(f) as d:
            for q in (d.get("plano") or {}).get("perguntas") or []:
                if q.get("id") != "filtro":
                    continue
                nv = por_padrao.get(q.get("padrao")) or (por_padrao.get(None) if len(por_padrao) == 1 else None) or {}
                for o in q.get("opcoes") or []:
                    x = nv.get(o["id"])
                    if x:
                        for k in ("imagem", "video"):
                            if x.get(k):
                                o[k] = x[k]
                                n += 1
        return n
    if trava:
        with trava:
            return gravar()
    return gravar()


if __name__ == "__main__":
    pd = os.path.abspath(sys.argv[1])
    if "--ver" in sys.argv:
        print("precisa refazer" if precisa(pd) else "a prévia já tem som")
    elif precisa(pd):
        print(f"prévia refeita com som ({consertar(pd)} endereços trocados)")
    else:
        print("a prévia já tem som")
