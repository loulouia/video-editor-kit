"""Ajuste fino — a aba Preview vira um editor com linha do tempo (Amanda, 2026-11-12, fase 1).

Ela clica num item da linha do tempo (título, imagem, legenda, zoom, som, música), escolhe a mudança e ela fica no
RASCUNHO (painel.json -> ajuste.rascunho). Nada é processado até ela clicar em "Salvar e refazer": aí este script
guarda a versão atual (versao/ajuste/vN.json = edicao.json + midias.json + projeto.json), aplica o rascunho, remonta
(montar_layouts.py + gerar.py, só os pedaços que mudaram) e roda a conferência automática. A página toca a montagem viva
(motor/montagem_viva.js), sem render; o mp4 sai só na Entrega. Toda versão pode voltar ("Versão N ▾").

  python motor/ajuste.py projetos/<slug> linha          # JSON da linha do tempo pra página (o servidor chama)
  python motor/ajuste.py projetos/<slug> refazer        # aplica o rascunho e remonta (o servidor chama no "Salvar e refazer")
  python motor/ajuste.py projetos/<slug> voltar <N>     # volta pra versão N e remonta

Mudanças do rascunho (lista; a última de cada item vale):
  {"tipo": "midia",    "i": <trecho>, "lugar": "M8", "opcao": <j>}     trocar a imagem por outra opção já buscada
  {"tipo": "jeito",    "i": <trecho>, "layout": "L09"}                  trocar o jeito de mostrar ("B1" = tirar a imagem)
  {"tipo": "inteira",  "i": <trecho>, "valor": true}                    mostrar inteira, sem cortar
  {"tipo": "legenda",  "n": <legenda>, "texto": "..."}                  corrigir o texto (mesmas palavras da fala)
  {"tipo": "grande",   "n": <legenda>, "palavra": <k> | null}           palavra grande (bloco composto) ou nenhuma
  {"tipo": "negativo", "n": <legenda>, "valor": true}                   efeito negativo na legenda
  {"tipo": "zoom",     "de": s, "ate": s, "corte": "sem|medio|forte", "animado": "sem|in|out"}
  {"tipo": "sons",     "de": s, "ate": s, "sons": ["whoosh", ...]}       sons daquele corte ([] = nenhum)
  {"tipo": "titulo",   "texto": "..."}                                  título do começo ("" = sem título)
  {"tipo": "musica",   "arquivo": "_audio/musicas/x.mp3" | null}
Fase 2 (Amanda, 2026-11-12) — arrastar:
  {"tipo": "tempo",    "i": <trecho>, "de": s, "ate": s}                 pontas do bloco da imagem (o vizinho acompanha)
  {"tipo": "titulo_tempo", "ate": s}                                     até quando o título do começo fica
  {"tipo": "som_mover", "t0": s, "t": s, "som": "whoosh"}               som arrastado pra outro ponto
  {"tipo": "caixa",    "i": <trecho>, "caixa": [x0, y0, x1, y1] | null}  lugar e tamanho da imagem na tela (% da tela)
  {"tipo": "midia_sua", "i": <trecho>, "arquivo": "img/x.jpg", "thumb": "cache/...", "video": false}
                                       foto/vídeo que ela mandou pelo "+" (qualquer trecho, inclusive tela preta e só ela falando)
"""
import json, os, re, shutil, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from config import Projeto, RAIZ  # noqa: E402

PY = [sys.executable, "-I"]
SALVOS = ("edicao.json", "midias.json", "projeto.json")


def _j(p, padrao=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return padrao


def _grava(p, d):
    tmp = p + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def _painel(P):
    return _j(P.path("painel.json"), {}) or {}


def _ajuste(P):
    a = _painel(P).get("ajuste") or {}
    a.setdefault("rascunho", [])
    a.setdefault("versoes", [])
    return a


def _salva_ajuste(P, a):
    pn = _painel(P)
    pn["ajuste"] = a
    _grava(P.path("painel.json"), pn)


def _layouts(S):
    """padrão sem layouts (amanda, topo-livre, basico) devolve {} — o Ajuste fino usa o caminho simples (_trechos_simples)."""
    return {it["codigo"]: it for g in ("bases", "insercao") for it in (S.get("layouts") or {}).get(g, [])}


VIDEO_EXT = (".mp4", ".mov", ".webm", ".m4v")


def _opcoes(P, L, url_p):
    return [{"j": j, "titulo": o.get("titulo", ""), "fonte": o.get("fonte", ""), "tipo": o.get("tipo"),
             "thumb": url_p(o["thumb"]) if o.get("thumb") else None,
             "local": bool(_arquivo_local(P, o)), "seu": bool(o.get("seu"))} for j, o in enumerate((L or {}).get("opcoes") or [])]


def _trechos_simples(P, E, lug, url_p=lambda r: r, url_img=lambda r: r):
    """Ajuste fino nos padrões SEM layouts (C0286 basico, 2026-11-14: "Não consegui abrir a linha do tempo"): os momentos
    são os cards (foto/vídeo embaixo dela, edicao.json -> cards) e, entre eles, ela falando. Cada um com "card" = índice
    no edicao.json -> cards (None = só ela falando)."""
    dur = E.get("duracao") or 0
    cards = sorted(enumerate(E.get("cards") or []), key=lambda x: x[1]["de"])
    out, t = [], 0.0

    def add(de, ate, k=None, c=None):
        if ate - de < 0.05:
            return
        ms, L = [], None
        if c:
            arq = c.get("arquivo")
            ms = [{"ph": "card", "arquivo": arq, "url": url_img(arq) if arq else None, "inteira": False,
                   "video": bool(arq and arq.lower().endswith(VIDEO_EXT))}]
            L = _lugar_do_trecho(lug, {"de": de, "ate": ate})
        out.append({"i": len(out), "de": round(de, 3), "ate": round(ate, 3), "layout": "card" if c else "falando", "card": k,
                    "simples": True, "arrastavel": False, "caixa_dela": None,
                    "nome": "Foto ou vídeo abaixo de você" if c else "Você falando", "midias": ms,
                    "lugar": L["id"] if L else None, "fala": (L or {}).get("fala", ""), "escolha": (L or {}).get("escolha"),
                    "opcoes": _opcoes(P, L, url_p) if L else [], "alternativas": []})
    for k, c in cards:
        add(t, c["de"])
        add(max(t, c["de"]), c["ate"], k, c)
        t = max(t, c["ate"])
    add(t, dur)
    return out


def _zooms_simples(E):
    """zoom dos padrões sem layouts: edicao.json -> zoom.trechos (onde tem zoom no corte); o resto, sem zoom."""
    dur = E.get("duracao") or 0
    zt = (E.get("zoom") or {}).get("trechos") or []
    pts = sorted({0.0, dur, *[x for a, b in zt for x in (a, b) if 0 <= x <= dur]})
    return [{"de": a, "ate": b, "corte": "medio" if any(za <= (a + b) / 2 < zb for za, zb in zt) else "sem", "animado": "sem"}
            for a, b in zip(pts, pts[1:]) if b - a > 0.05]


def _nivel_zoom(S, z):
    niv = ((S.get("ritmo") or {}).get("zooms") or {}).get("enquadramentos", [1.0, 1.35, 1.7])
    if not z or z <= niv[0] + 0.01:
        return "sem"
    return "forte" if abs(z - niv[-1]) < abs(z - niv[min(1, len(niv) - 1)]) else "medio"


def _lugar_do_trecho(lugares, t):
    meio = (t["de"] + t["ate"]) / 2
    for L in lugares:
        if L.get("de") is not None and not L.get("oculto_por") and L["de"] - 0.05 <= meio < L["ate"] + 0.05:
            return L
    return None


def _arquivo_local(P, o):
    """caminho (absoluto) de uma opção já no computador, ou None se precisa baixar."""
    for k in ("local", "guardada"):
        if o.get(k):
            f = o[k] if os.path.isabs(o[k]) else os.path.join(RAIZ, o[k])
            if os.path.exists(f):
                return f
    if o.get("arquivo") and os.path.exists(P.path("composicao", "assets", "img", o["arquivo"])):
        return P.path("composicao", "assets", "img", o["arquivo"])
    if o.get("arquivo") and os.path.exists(P.path("composicao", "assets", o["arquivo"])):   # "img/x.jpg" (padrão narrado)
        return P.path("composicao", "assets", o["arquivo"])
    if o.get("tipo") in ("imagem", "foto", "logo", "pagina", "print") and o.get("print"):
        f = P.path(o["print"])
        return f if os.path.exists(f) else None
    return None


def _area(S):
    """margens que o motor usa nas imagens à frente (config.AREA_SEGURA via tela_segura) e o limite de baixo da imagem
    acima da legenda de 1 linha (montar_layouts.py: seguro_base − folga − altura da legenda − folga_rosto)."""
    from config import tela_segura
    T = tela_segura(S)
    leg = (S.get("legenda") or {}).get("tamanho_px", 62) * 1.4 / 1920
    return {"esq": T["midia_esquerda"], "dir": T["midia_direita"],
            "lim": round(T["seguro_base"] - T.get("folga_base_texto", 0) - leg - T["folga_rosto"], 4)}


# ------------------------------------------------------------------ linha do tempo (pra página)
def linha(pj):
    P = Projeto(pj)
    S, E = P.S, P.edicao()
    LAY = _layouts(S)
    W = _j(P.path("transcricao", "aroll.words.json"), []) or []
    LJ = _j(P.path("cache", "layouts.json"), {}) or {}
    MJ = _j(P.path("midias.json"), {}) or {}
    lug = MJ.get("lugares") or []
    slug = os.path.basename(P.dir)
    url_p = lambda rel: f"/projeto/{slug}/{rel}"
    url_img = lambda arq: f"/composicao/{slug}/assets/{arq}"
    def previa(cod):
        """como a imagem entra em cada jeito de mostrar, pra prévia do rascunho na página seguir as MESMAS regras do motor
        (Amanda, 2026-11-12: a prévia saía fora das margens e sem os cantos arredondados): caixa (ou a zona embaixo do rosto
        nos layouts em fila), cantos (raio_pct, % da largura), sombra, moldura do celular e fundo. A página aplica as
        margens das mídias e o limite acima da legenda (regras.encaixar_lateral / encolher_acima) com o rosto daquele corte."""
        L = LAY.get(cod) or {}
        cams = L.get("camadas") or []
        ms = [c for c in cams if c.get("tipo") == "midia"]
        if not ms:
            return None
        c, F = ms[0], L.get("fila") or {}
        cx = F.get("zona_base") or c.get("caixa_sozinho") or c.get("caixa")
        cheia = (cx[2] - cx[0]) >= 95 and (cx[3] - cx[1]) >= 95
        return {"caixa": cx, "fila": bool(F), "folga_rosto": F.get("folga_rosto", 2), "cheia": cheia,
                "raio_pct": F.get("raio_pct", c.get("raio_pct", 0)), "sombra": bool(F.get("sombra", c.get("sombra"))),
                "moldura_pct": c.get("moldura_pct") or 0, "fundo": next((x.get("cor") for x in cams if x.get("tipo") == "cor"), None),
                "ajuste": c.get("ajuste", "cobrir")}
    estilos = [{"codigo": e["codigo"], "nome": e.get("curto") or e.get("nome"), "pendente": bool(e.get("pendente")),
                "previa": previa(e["codigo"])} for e in S.get("estilos_painel") or []]

    SIMPLES = not S.get("layouts")          # padrão sem layouts: momentos = cards + ela falando
    trechos = _trechos_simples(P, E, lug, url_p, url_img) if SIMPLES else []
    for i, t in enumerate([] if SIMPLES else E.get("trechos", [])):
        lay = LAY.get(t.get("layout"), {})
        ms = []
        for ph, src in (t.get("midias") or {}).items():
            arq = src if isinstance(src, str) else (src or {}).get("arquivo")
            ms.append({"ph": ph, "arquivo": arq, "url": url_img(arq) if arq else None,
                       "inteira": isinstance(src, dict) and src.get("ajuste") == "conter",
                       "video": bool(arq and arq.lower().endswith((".mp4", ".mov", ".webm", ".m4v")))})
        L = _lugar_do_trecho(lug, t)
        ops = []
        if L:
            for j, o in enumerate(L.get("opcoes") or []):
                ops.append({"j": j, "titulo": o.get("titulo", ""), "fonte": o.get("fonte", ""), "tipo": o.get("tipo"),
                            "thumb": url_p(o["thumb"]) if o.get("thumb") else None,
                            "local": bool(_arquivo_local(P, o)), "seu": bool(o.get("seu"))})
        cam = next((c for c in lay.get("camadas", []) if c.get("tipo") == "midia"), {})
        cx = (cam.get("caixa") or [0, 0, 100, 100])
        arrastavel = bool(ms) and not cam.get("moldura_pct") and (cx[2] - cx[0]) < 95
        trechos.append({"i": i, "de": t["de"], "ate": t["ate"], "layout": t.get("layout"), "arrastavel": arrastavel,
                        "caixa_dela": next((src.get("caixa") for src in (t.get("midias") or {}).values() if isinstance(src, dict) and src.get("caixa")), None),
                        "nome": lay.get("nome_simples") or lay.get("nome") or t.get("layout"),
                        "midias": ms, "lugar": L["id"] if L else None, "fala": (L or {}).get("fala", ""),
                        "escolha": (L or {}).get("escolha"), "opcoes": ops,
                        "alternativas": t.get("alternativas") or []})

    legendas = []
    neg = set(E.get("legendas_negativo") or [])
    for n, (txt, a, b, *_) in enumerate(E.get("legendas", [])):
        if not W:
            break
        legendas.append({"n": n, "texto": txt, "de": W[a]["s"], "ate": W[min(b, len(W) - 1)]["e"],
                         "composta": "|" in txt, "negativo": n in neg,
                         "limpo": re.sub(r"\|\d", "", txt).replace(" / ", " ").replace("_", " ")})

    zooms = _zooms_simples(E) if SIMPLES else []
    for t in ([] if SIMPLES else LJ.get("trechos", [])):
        if t.get("layout") in ("B1", "B3"):
            zooms.append({"de": t["de"], "ate": t["ate"], "corte": _nivel_zoom(S, t.get("zoom")),
                          "animado": "sem" if not t.get("zoom_anim") else ("in" if t["zoom_anim"] > 0 else "out")})

    # onde cada coisa está na tela, por corte (cache/layouts.json): clicar no vídeo seleciona a imagem ou a legenda
    telas = []
    for t in LJ.get("trechos", []):
        meio = (t["de"] + t["ate"]) / 2
        i = next((k for k, x in enumerate(E.get("trechos", [])) if x["de"] - 0.01 <= meio < x["ate"] + 0.01), None)
        telas.append({"de": t["de"], "ate": t["ate"], "i": i, "midias": t.get("midias_tela") or [],
                      "rosto": t.get("rosto_tela"), "leg": t.get("legenda_centro")})

    sons = [{"t": s["t"], "som": s.get("som"), "origem": s.get("origem")} for s in (_j(P.path("cache", "efeitos.json"), []) or [])]
    biblioteca_sons = sorted({re.split(r"-\d", f)[0] for f in os.listdir(os.path.join(RAIZ, "_audio", "efeitos"))
                              if not f.startswith(".")}) if os.path.isdir(os.path.join(RAIZ, "_audio", "efeitos")) else []
    musicas = sorted(f for f in os.listdir(os.path.join(RAIZ, "_audio", "musicas")) if f.lower().endswith((".mp3", ".wav", ".m4a"))) \
        if os.path.isdir(os.path.join(RAIZ, "_audio", "musicas")) else []

    conf = _j(P.path("cache", "conferencia.json"), {}) or {}
    a = _ajuste(P)
    pn = _painel(P)
    return {
        "dur": E.get("duracao") or (W[-1]["e"] if W else 0),
        "palavras": [{"w": w.get("w") or w.get("word") or w.get("text", ""), "s": w["s"], "e": w["e"]} for w in W],
        "titulo": E.get("gancho") if not SIMPLES else ({"de": E["titulo"]["de"], "ate": E["titulo"]["ate"],
                                                         "texto": " ".join(E["titulo"].get("linhas") or [])} if E.get("titulo") else None),
        "simples": SIMPLES, "trechos": trechos, "telas": telas, "legendas": legendas, "zooms": zooms, "sons": sons,
        "musica": E.get("musica"), "musicas": musicas, "biblioteca_sons": biblioteca_sons, "estilos": estilos,
        "avisos": conf.get("problemas", []) + [{"t": 0, "tipo": "montagem", "texto": x} for x in LJ.get("avisos", [])],
        "conferido": conf.get("quando"),
        "notas": (pn.get("preview") or {}).get("notas") or [],
        "area": _area(S),
        "rascunho": a["rascunho"], "versoes": a["versoes"], "estado": a.get("estado"), "erro": a.get("erro"),
        "pede_claude": a.get("pede_claude") or [],
    }


# ------------------------------------------------------------------ aplicar o rascunho
def _ultimas(rascunho):
    """a última mudança de cada item vale."""
    chave = lambda m: (m["tipo"], m.get("i"), m.get("n"), round(m.get("de", -1), 2) if m["tipo"] in ("zoom", "sons") else
                       round(m.get("t0", -1), 2) if m["tipo"] == "som_mover" else None)
    vistos = {}
    for m in rascunho:
        vistos[chave(m)] = m
    prio = {"midia_sua": 0, "midia": 1, "jeito": 2}            # a mídia entra antes de trocar o jeito de mostrar
    return sorted(vistos.values(), key=lambda m: prio.get(m["tipo"], 3))


def previsao(rascunho, voltar=False):
    """quanto o Salvar e refazer leva, pro aviso da página (C0290, 2026-11-12: só zoom ~35 s; imagem/jeito/lugar ~5,5 min)."""
    pesadas = {"midia", "midia_sua", "jeito", "inteira", "caixa", "tempo", "titulo_tempo"}
    if voltar or any(m.get("tipo") in pesadas for m in rascunho or []):
        return "uns 6 min"
    return "uns 1 min"


def _baixar(P, o, destino):
    """vídeo escolhido que ainda não está no computador: baixa (como na aba Mídias). Devolve True se baixou."""
    if not o.get("link"):
        return False
    from config import ytdlp_bin
    if not ytdlp_bin():           # sem o yt-dlp: não baixa; vira pedido pro Claude (ele pede o arquivo na pasta)
        return False
    cmd = [ytdlp_bin(), "-q", "--no-warnings", "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]",
           "--merge-output-format", "mp4", "-o", destino, o["link"]]
    if "youtube" in o["link"] or "youtu.be" in o["link"]:
        cmd[1:1] = ["--js-runtimes", "node"]
    else:
        cmd[1:1] = ["--cookies-from-browser", "chrome"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    return r.returncode == 0 and os.path.exists(destino)


def aplicar(P, rascunho):
    """aplica as mudanças no edicao.json/midias.json. Devolve (feitas, pede_claude): o que não deu pra fazer sozinho
    (vídeo que não baixou, texto de legenda com outro número de palavras) vira pedido pro Claude, em português claro."""
    if not P.S.get("layouts"):
        return _aplicar_simples(P, rascunho)
    E = P.edicao()
    LAY = _layouts(P.S)
    MJ = _j(P.path("midias.json"), {}) or {}
    lug = {L["id"]: L for L in MJ.get("lugares") or []}
    esc_antes = {k: L.get("escolha") for k, L in lug.items()} if P.S.get("modo") == "narrado" else {}
    W = _j(P.path("transcricao", "aroll.words.json"), []) or []
    feitas, pede = 0, []
    fmt = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    img_dir = P.path("composicao", "assets", "img")
    os.makedirs(img_dir, exist_ok=True)
    for m in _ultimas(rascunho):
        tp = m["tipo"]
        if tp in ("midia", "jeito", "inteira", "midia_sua"):
            t = E["trechos"][m["i"]]
            if tp == "midia_sua":
                if not os.path.exists(P.path("composicao", "assets", m["arquivo"])):
                    pede.append(f"{fmt(t['de'])}: o arquivo que você mandou não está mais na pasta do vídeo")
                    continue
                phs = LAY.get(t["layout"], {}).get("placeholders") or []
                if phs:
                    ph = phs[0]
                    src = (t.get("midias") or {}).get(ph)
                    src = dict(src) if isinstance(src, dict) else {}
                    src.update({"arquivo": m["arquivo"]}); src.pop("inicio", None); src.pop("lugar", None)
                    t["midias"] = {ph: src}
                else:                                        # layout sem imagem (tela preta, só ela falando): guarda pra quando trocar o jeito
                    t["_midias_antes"] = {"midia": {"arquivo": m["arquivo"]}}
                feitas += 1
                continue
            if tp == "midia":
                L = lug.get(m.get("lugar"))
                o = (L.get("opcoes") or [])[m["opcao"]] if L and 0 <= m["opcao"] < len(L.get("opcoes") or []) else None
                if not o:
                    continue
                f = _arquivo_local(P, o)
                ext = os.path.splitext(f)[1] if f else (".mp4" if o.get("tipo") == "video" else ".jpg")
                nome = os.path.basename(o.get("arquivo") or "") or f"{L['id']}_op{m['opcao']}{ext}"
                dest = os.path.join(img_dir, nome)
                if f and os.path.abspath(f) != os.path.abspath(dest):
                    shutil.copy2(f, dest)
                # a escolhida também fica em insercoes/<bruto>/ (de onde nada é apagado): o restaurar.py acha ela igualzinha
                _ins = os.path.join(RAIZ, "insercoes", os.path.splitext(P.p.get("bruto", ""))[0])
                if os.path.exists(dest) and os.path.isdir(_ins) and not os.path.exists(os.path.join(_ins, nome)):
                    shutil.copy2(dest, os.path.join(_ins, nome))
                    import armazem; armazem.enviar_fundo_processo(f"insercoes/{os.path.basename(_ins)}/{nome}")
                elif not f and not _baixar(P, o, dest):
                    pede.append(f"{fmt(t['de'])}: o vídeo \"{o.get('titulo', '')}\" não baixou sozinho ({o.get('link', '')})")
                    continue
                o["arquivo"] = nome
                L["escolha"] = m["opcao"]
                if not t.get("midias"):
                    ph = (LAY.get(t["layout"], {}).get("placeholders") or [None])[0]
                    if not ph:                               # momento sem imagem (tela preta, só ela falando): guarda pro jeito novo
                        src = {"arquivo": "img/" + nome, "lugar": L["id"]}
                        if o.get("inicio"):
                            src["inicio"] = o["inicio"]
                        t["_midias_antes"] = {"midia": src}
                        feitas += 1
                        continue
                    t["midias"] = {ph: {}}
                ph = next(iter(t["midias"]))
                src = t["midias"][ph]
                src = dict(src) if isinstance(src, dict) else {}
                src.update({"arquivo": "img/" + nome, "lugar": L["id"]})
                src.pop("inicio", None)
                if o.get("inicio"):
                    src["inicio"] = o["inicio"]
                t["midias"][ph] = src
            elif tp == "jeito":
                novo = m["layout"]
                if novo not in LAY:
                    continue
                antigas = list((t.get("midias") or {}).values())
                t["layout"] = novo
                phs = LAY[novo].get("placeholders") or []
                if novo in ("B1", "B2", "B3", "B4") or not phs:
                    if antigas:
                        t["_midias_antes"] = t.get("midias")
                    t.pop("midias", None)
                else:
                    antigas = antigas or list((t.get("_midias_antes") or {}).values())
                    t["midias"] = {ph: src for ph, src in zip(phs, antigas)} if antigas else {}
                    if not t["midias"]:
                        pede.append(f"{fmt(t['de'])}: \"{LAY[novo].get('nome_simples', novo)}\" precisa de uma imagem — escolha uma opção")
                L = _lugar_do_trecho(MJ.get("lugares") or [], t)
                if L:
                    L["estilo_escolhido"] = novo
                    L["layout"] = LAY[novo].get("nome_simples") or novo
            else:
                for ph, src in list((t.get("midias") or {}).items()):
                    src = dict(src) if isinstance(src, dict) else {"arquivo": src}
                    if m.get("valor"):
                        src["ajuste"] = "conter"
                    else:
                        src.pop("ajuste", None)
                    t["midias"][ph] = src
            feitas += 1
        elif tp == "legenda":
            leg = E["legendas"][m["n"]]
            novo = m["texto"].strip()
            n_fala = leg[2] - leg[1] + 1
            if len(re.sub(r"\|\d", "", novo).replace(" / ", " ").replace("_", " ").split()) != n_fala:
                pede.append(f"legenda \"{leg[0]}\": o texto novo \"{novo}\" tem outro número de palavras que a fala ({n_fala})")
                continue
            leg[0] = novo
            feitas += 1
        elif tp == "grande":
            leg = E["legendas"][m["n"]]
            ws = re.sub(r"\|\d", "", leg[0]).replace(" / ", " ").replace("_", " ").split()
            k = m.get("palavra")
            leg[0] = " ".join(w + ("|2" if j == k else "") for j, w in enumerate(ws)) if k is not None else " ".join(ws)
            if k is not None and k > 0:     # as palavras de antes da grande ficam médias, como no padrão
                partes = leg[0].split()
                partes[k - 1] = partes[k - 1] + "|1"
                leg[0] = " ".join(partes)
            feitas += 1
        elif tp == "negativo":
            neg = set(E.get("legendas_negativo") or [])
            (neg.add if m.get("valor") else neg.discard)(m["n"])
            E["legendas_negativo"] = sorted(neg)
            feitas += 1
        elif tp == "zoom":
            fz = [f for f in E.get("zooms_forcados", []) if not (f["de"] < m["ate"] - 0.01 and f["ate"] > m["de"] + 0.01)]
            fz.append({"de": m["de"], "ate": m["ate"], "corte": m.get("corte", "sem"), "animado": m.get("animado", "sem")})
            E["zooms_forcados"] = sorted(fz, key=lambda f: f["de"])
            feitas += 1
        elif tp == "sons":
            ef = E.get("efeitos_forcados") or {"tirar": [], "por": []}
            dentro = lambda t: m["de"] - 0.01 <= t < m["ate"] - 0.01
            ef["por"] = [p for p in ef.get("por", []) if not dentro(p["t"])]
            ef["tirar"] = [x for x in ef.get("tirar", []) if not (x["de"] < m["ate"] - 0.01 and x["ate"] > m["de"] + 0.01)]
            ef["tirar"].append({"de": m["de"], "ate": m["ate"]})
            for som in m.get("sons") or []:
                ef["por"].append({"t": m["de"], "som": som})
            E["efeitos_forcados"] = ef
            if m.get("sons"):
                E["efeitos_sonoros"] = True
            feitas += 1
        elif tp == "titulo":
            if (m.get("texto") or "").strip():
                g = E.get("gancho") or {"de": 0.0, "ate": 4.0}
                g["texto"] = m["texto"].strip()
                E["gancho"] = g
            else:
                E.pop("gancho", None)
            feitas += 1
        elif tp == "tempo":
            tr = E["trechos"]
            i, a, b = m["i"], round(m["de"], 3), round(m["ate"], 3)
            lo = tr[i - 1]["de"] + 0.4 if i > 0 else 0.0
            hi = tr[i + 1]["ate"] - 0.4 if i + 1 < len(tr) else tr[i]["ate"]
            a, b = max(lo, min(a, b - 0.4)), min(hi, max(b, a + 0.4))
            if i > 0 and abs(tr[i - 1]["ate"] - tr[i]["de"]) < 0.02:
                tr[i - 1]["ate"] = a
            if i + 1 < len(tr) and abs(tr[i + 1]["de"] - tr[i]["ate"]) < 0.02:
                tr[i + 1]["de"] = b
            tr[i]["de"], tr[i]["ate"] = a, b
            feitas += 1
        elif tp == "titulo_tempo":
            if E.get("gancho"):
                E["gancho"]["ate"] = round(max(E["gancho"]["de"] + 0.8, m["ate"]), 3)
                feitas += 1
        elif tp == "som_mover":
            ef = E.get("efeitos_forcados") or {"tirar": [], "por": []}
            ef.setdefault("tirar", []).append({"de": round(m["t0"] - 0.06, 3), "ate": round(m["t0"] + 0.06, 3)})
            ef["por"] = [p for p in ef.get("por", []) if abs(p["t"] - m["t0"]) > 0.05]
            ef["por"].append({"t": round(m["t"], 3), "som": m["som"]})
            E["efeitos_forcados"] = ef
            feitas += 1
        elif tp == "caixa":
            t = E["trechos"][m["i"]]
            if not t.get("midias"):
                continue
            ph = next(iter(t["midias"]))
            src = t["midias"][ph]
            src = dict(src) if isinstance(src, dict) else {"arquivo": src}
            if m.get("caixa"):
                src["caixa"] = [round(max(-20, min(120, v)), 2) for v in m["caixa"]]
            else:
                src.pop("caixa", None)
            t["midias"][ph] = src
            feitas += 1
        elif tp == "musica":
            if m.get("arquivo"):
                E["musica"] = dict(E.get("musica") or {}, arquivo=m["arquivo"], confirmada=True)
            else:
                E.pop("musica", None)
            feitas += 1
    if P.S.get("modo") == "narrado":
        # padrão narrado: o narrado.py refaz as trocas a cada montagem, então a imagem que ela trocou num quadro vira
        # midias_fixas (só aquele quadro) e a ordem do lugar não muda (alex-cooper-video, 2026-11-16)
        fx = dict(E.get("midias_fixas") or {})
        for m in _ultimas(rascunho):
            if m["tipo"] in ("midia", "midia_sua"):
                t = E["trechos"][m["i"]]
                v = next(iter((t.get("midias") or {}).values()), None)
                a = v.get("arquivo") if isinstance(v, dict) else v
                if a:
                    fx[f'{t["de"]:.2f}'] = a
        E["midias_fixas"] = fx
        for lid, esc in esc_antes.items():
            lug[lid]["escolha"] = esc
    _grava(P.path("edicao.json"), E)
    if MJ:
        _grava(P.path("midias.json"), MJ)
    return feitas, pede


def _aplicar_simples(P, rascunho):
    """o Salvar e refazer nos padrões sem layouts: troca a foto do card, o texto da legenda, o zoom do corte e o título.
    O que esses padrões não têm (jeito de mostrar, arrastar a imagem, sons, música, palavra grande) vira pedido pro Claude."""
    E = P.edicao()
    MJ = _j(P.path("midias.json"), {}) or {}
    lug = {L["id"]: L for L in MJ.get("lugares") or []}
    TR = _trechos_simples(P, E, MJ.get("lugares") or [])
    W = _j(P.path("transcricao", "aroll.words.json"), []) or []
    feitas, pede = 0, []
    fmt = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    img_dir = P.path("composicao", "assets", "img")
    os.makedirs(img_dir, exist_ok=True)
    for m in _ultimas(rascunho):
        tp = m["tipo"]
        if tp in ("midia", "midia_sua"):
            t = TR[m["i"]] if 0 <= m.get("i", -1) < len(TR) else None
            if not t or t["card"] is None:
                pede.append(f"{fmt(t['de']) if t else 'um momento'}: pôr uma foto onde hoje é só você falando — o Claude monta o card")
                continue
            c = E["cards"][t["card"]]
            if tp == "midia_sua":
                if not os.path.exists(P.path("composicao", "assets", m["arquivo"])):
                    pede.append(f"{fmt(t['de'])}: o arquivo que você mandou não está mais na pasta do vídeo")
                    continue
                c["arquivo"] = m["arquivo"]
            else:
                L = lug.get(m.get("lugar"))
                o = (L.get("opcoes") or [])[m["opcao"]] if L and 0 <= m["opcao"] < len(L.get("opcoes") or []) else None
                if not o:
                    continue
                f = _arquivo_local(P, o)
                ext = os.path.splitext(f)[1] if f else (".mp4" if o.get("tipo") == "video" else ".jpg")
                nome = os.path.basename(o.get("arquivo") or "") or f"{L['id']}_op{m['opcao']}{ext}"
                dest = os.path.join(img_dir, nome)
                if f and os.path.abspath(f) != os.path.abspath(dest):
                    shutil.copy2(f, dest)
                elif not f and not _baixar(P, o, dest):
                    pede.append(f"{fmt(t['de'])}: o vídeo \"{o.get('titulo', '')}\" não baixou sozinho ({o.get('link', '')})")
                    continue
                _ins = os.path.join(RAIZ, "insercoes", os.path.splitext(P.p.get("bruto", ""))[0])
                if os.path.isdir(_ins) and not os.path.exists(os.path.join(_ins, nome)):
                    shutil.copy2(dest, os.path.join(_ins, nome))
                    import armazem; armazem.enviar_fundo_processo(f"insercoes/{os.path.basename(_ins)}/{nome}")
                o["arquivo"] = nome
                L["escolha"] = m["opcao"]
                c["arquivo"] = "img/" + nome
            feitas += 1
        elif tp == "legenda":
            leg = E["legendas"][m["n"]]
            novo = m["texto"].strip()
            n_fala = leg[2] - leg[1] + 1
            if len(novo.split()) != n_fala:
                pede.append(f"legenda \"{leg[0]}\": o texto novo \"{novo}\" tem outro número de palavras que a fala ({n_fala})")
                continue
            leg[0] = novo
            feitas += 1
        elif tp == "zoom":
            z = E.setdefault("zoom", {})
            zt = [[a, b] for a, b in z.get("trechos") or [] if not (a < m["ate"] - 0.01 and b > m["de"] + 0.01)]
            # pedaço do trecho antigo que ficava fora do momento mudado continua
            for a, b in z.get("trechos") or []:
                if a < m["de"] - 0.05 and b > m["de"] + 0.01:
                    zt.append([a, round(m["de"], 3)])
                if b > m["ate"] + 0.05 and a < m["ate"] - 0.01:
                    zt.append([round(m["ate"], 3), b])
            if m.get("corte", "sem") != "sem":
                zt.append([round(m["de"], 3), round(m["ate"], 3)])
            z["trechos"] = sorted(zt)
            if m.get("animado", "sem") != "sem":
                pede.append(f"{fmt(m['de'])}: zoom animado — este padrão só tem o zoom no corte; o Claude vê o que dá pra fazer")
            feitas += 1
        elif tp == "titulo":
            if (m.get("texto") or "").strip():
                T = E.get("titulo") or {"de": 0.0, "ate": 4.0}
                T["linhas"] = [m["texto"].strip()]
                E["titulo"] = T
            else:
                E.pop("titulo", None)
            feitas += 1
        elif tp == "titulo_tempo":
            if E.get("titulo"):
                E["titulo"]["ate"] = round(max(E["titulo"]["de"] + 0.8, m["ate"]), 3)
                feitas += 1
        else:
            quando = m.get("de", m.get("t", m.get("t0")))
            pede.append((f"{fmt(quando)}: " if isinstance(quando, (int, float)) else "") +
                        "essa mudança ainda não sai sozinha neste padrão — o Claude faz")
    _grava(P.path("edicao.json"), E)
    if MJ:
        _grava(P.path("midias.json"), MJ)
    return feitas, pede


# ------------------------------------------------------------------ versões e remontagem
def _guardar_versao(P, a, nome):
    pasta = P.path("versao", "ajuste")
    os.makedirs(pasta, exist_ok=True)
    n = (max([v["n"] for v in a["versoes"]] or [0])) + 1
    snap = {f: _j(P.path(f)) for f in SALVOS if os.path.exists(P.path(f))}
    _grava(os.path.join(pasta, f"v{n}.json"), snap)
    a["versoes"].append({"n": n, "quando": time.strftime("%d/%m %H:%M"), "nome": nome})
    return n


def _remontar(P):
    import restaurar    # depois da entrega, o vídeo cortado, o mapa do rosto e as imagens foram apagados: refaz antes
    falta = restaurar.restaurar(P.dir, avisar=lambda m: None)
    if falta:
        raise RuntimeError("; ".join(falta))
    from config import passos_montagem
    for passo in (passos_montagem(P.S, P.edicao()) if (P.S.get("layouts") or P.S.get("modo") == "narrado") else ["gerar.py"]):
        r = subprocess.run(PY + [os.path.join(AQUI, passo), P.dir], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"{passo}: {(r.stderr or r.stdout)[-400:]}")
    comp = P.path("composicao", "assets")
    if os.path.exists(os.path.join(comp, "aroll_comp.mp4")):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(comp, "aroll_comp.mp4"), "-vf", "scale=540:-2",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-g", "15", "-c:a", "aac", "-b:a", "96k",
                        "-movflags", "+faststart", os.path.join(comp, "aroll_comp_leve.mp4")], check=True)
    from conferir_video import conferir
    conferir(P.dir, corrigir=False)


def _rodar(P, a, trabalho):
    a["estado"], a["erro"] = "refazendo", None
    a["desde"] = time.time()
    _salva_ajuste(P, a)
    try:
        import trava    # o projeto do CapCut monta o mesmo vídeo: nunca os dois juntos (Amanda, 2026-11-12)
        with trava.segurar(P.dir, "ajuste"):
            trabalho()
            _remontar(P)
        a = _ajuste(P)
        a["estado"] = "pronto"
        a["pronto_em"] = time.strftime("%d/%m %H:%M")
    except Exception as e:  # noqa: BLE001 — o erro aparece na página e pro Claude
        a = _ajuste(P)
        a["estado"], a["erro"] = "erro", str(e)[-500:]
    _salva_ajuste(P, a)
    return a["estado"] == "pronto"


def refazer(pj):
    P = Projeto(pj)
    a = _ajuste(P)
    if not a["versoes"]:                       # a primeira versão é a do preview aprovado/visto antes de qualquer ajuste
        _guardar_versao(P, a, "como saiu do preview")
    rasc = list(a["rascunho"])

    def trabalho():
        b = _ajuste(P)
        feitas, pede = aplicar(P, rasc)
        if (_j(P.path("projeto.json"), {}) or {}).get("entregas"):     # já entregue: o vídeo final precisa sair de novo
            pede.append("este vídeo já tinha sido entregue: o vídeo final precisa ser montado de novo com estas mudanças (sai como versão nova)")
        b["pede_claude"] = pede
        b["rascunho"] = [m for m in b["rascunho"] if m not in rasc]     # o que ela mudou enquanto refazia fica
        _guardar_versao(P, b, f"{feitas} mudança(s)")
        _salva_ajuste(P, b)
    return _rodar(P, a, trabalho)


def voltar(pj, n):
    P = Projeto(pj)
    a = _ajuste(P)
    snap = _j(P.path("versao", "ajuste", f"v{n}.json"))
    if not snap:
        raise SystemExit(f"versão {n} não existe")

    def trabalho():
        b = _ajuste(P)
        _guardar_versao(P, b, f"antes de voltar pra versão {n}")
        for f, d in snap.items():
            if d is not None:
                _grava(P.path(f), d)
        b["rascunho"] = []
        _salva_ajuste(P, b)
    return _rodar(P, a, trabalho)


if __name__ == "__main__":
    pj, cmd = sys.argv[1], sys.argv[2]
    if cmd == "linha":
        print(json.dumps(linha(pj), ensure_ascii=False))
    elif cmd == "refazer":
        sys.exit(0 if refazer(pj) else 1)
    elif cmd == "voltar":
        sys.exit(0 if voltar(pj, int(sys.argv[3])) else 1)
    else:
        sys.exit(__doc__)
