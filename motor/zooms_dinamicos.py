"""ZOOM DE CADA VÍDEO: o "Sem zoom" e o plano congelado, em todo estilo em que ela aparece.

O zoom automático é UM SÓ, o da montagem (montar_layouts.py, config.ZOOM_REGRAS), igual em todo estilo (Amanda,
2026-12-03/04: "todo estilo é montado pelo mesmo montador do estilo Amanda"; até 2026-12-04 este script planejava uma
cópia dele pros estilos de cartões). Aqui fica só o que mexe em edicao.json -> zooms_forcados antes da montagem:

"SEM ZOOM" (Amanda, 2026-11-29: "precisa permitir que o usuário desligue os zooms em qualquer estilo"): projeto.json ->
"sem_zoom": true grava "sem" (corte e animado), com "dinamico": true, em todo o tempo que não tem escolha dela.

CONGELADO (Duplicar 2026-12-01; ordem nova 2026-12-03: "o que não foi pedido fica igual"): plano_de_agora lê o zoom que
a montagem fez em cada corte dela falando (cache/layouts.json) e o cortar_video.py grava com "dinamico" e "fixo"; com o
zoom ligado eles ficam, com "Sem zoom" saem. Os "dinamico" sem "fixo" (o plano automático antigo dos estilos de
cartões) saem aqui e a montagem não conta (config.zooms_dela). A escolha dela no storyboard ou no Ajuste fino vale
sempre. Roda antes de toda montagem (config.passos_montagem e o storyboard.py).

Uso: python motor/zooms_dinamicos.py projetos/<slug>
"""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)


def sem_zoom(deles, D):
    """os pedaços de 0 a D sem escolha dela: todos "sem" zoom (a escolha dela no storyboard ou no Ajuste fino vale)."""
    out, t = [], 0.0
    for f in sorted(deles, key=lambda f: f["de"]):
        if f["de"] - t > 0.05:
            out.append({"de": round(t, 3), "ate": round(f["de"], 3), "corte": "sem", "animado": "sem", "dinamico": True})
        t = max(t, f["ate"])
    if D - t > 0.05:
        out.append({"de": round(t, 3), "ate": round(D, 3), "corte": "sem", "animado": "sem", "dinamico": True})
    return out


def plano_de_agora(P, E):
    """o zoom de agora em cada corte dela falando, como a montagem fez (cache/layouts.json), INCLUSIVE os cortes "sem",
    pra congelar (Duplicar, ordem nova). Fora a escolha dela e o que já está congelado. Lista de {de, ate, corte,
    animado, dinamico, fixo}; None sem a montagem (o automático refaz)."""
    from config import zoom_regras, nivel_zoom
    if zoom_regras(P.S) is None or not os.path.exists(P.path("cache/layouts.json")):
        return None
    LJ = json.load(open(P.path("cache/layouts.json"), encoding="utf-8"))
    deles = [f for f in E.get("zooms_forcados") or [] if not f.get("dinamico")]
    fixos = [f for f in E.get("zooms_forcados") or [] if f.get("dinamico") and f.get("fixo")]
    out = [dict(f) for f in fixos]
    for t in LJ.get("trechos") or []:
        if t.get("layout") != "B1":
            continue
        de, ate = round(t["de"], 3), round(t["ate"], 3)
        if any(f["de"] < ate - 0.01 and f["ate"] > de + 0.01 for f in deles + fixos):
            continue
        za = t.get("zoom_anim") or 0
        out.append({"de": de, "ate": ate, "corte": nivel_zoom(P.S, t.get("zoom")), "animado": "sem" if not za else "in" if za > 0 else "out",
                    "dinamico": True, "fixo": True})
    return out


def aplicar(pd, ligado, sem=False):
    from config import Projeto
    P = Projeto(pd)
    fe = P.path("edicao.json")
    if not os.path.exists(fe):
        return 0
    E = json.load(open(fe, encoding="utf-8"))
    deles = [f for f in E.get("zooms_forcados") or [] if not f.get("dinamico")]
    # FIXOS (Duplicar, 2026-12-01: "o que não foi pedido fica igual"): o plano congelado fica como está e o automático da
    # montagem só preenche onde não há nada; desligar os zooms (ou "sem zoom") tira os fixos também
    fixos = [f for f in E.get("zooms_forcados") or [] if f.get("dinamico") and f.get("fixo")] if ligado and not sem else []
    novos = sem_zoom(deles, E.get("duracao") or 0) if sem else list(fixos)
    antes = E.get("zooms_forcados") or []
    E["zooms_forcados"] = sorted(deles + novos, key=lambda f: f["de"])
    if E["zooms_forcados"] != antes:
        with open(fe + ".parte", "w", encoding="utf-8") as fh:
            json.dump(E, fh, ensure_ascii=False, indent=1)
        os.replace(fe + ".parte", fe)
    return len([f for f in novos if f.get("corte") != "sem" or f.get("animado") != "sem"])


if __name__ == "__main__":
    pd = os.path.abspath(sys.argv[1])
    pj = json.load(open(os.path.join(pd, "projeto.json"), encoding="utf-8"))
    try:
        aplicar(pd, not pj.get("sem_zoom"), bool(pj.get("sem_zoom")))     # Com zoom é o de fábrica (2026-12-03)
    except Exception as e:  # noqa: BLE001 — nunca para a montagem: sem isto, o vídeo sai com o zoom automático
        print(f"⚠️  zooms não aplicados ({str(e)[:120]}); o vídeo sai com o zoom automático")
        sys.exit(0)
    print("sem zoom no vídeo todo" if pj.get("sem_zoom") else "zoom automático da montagem (+ a escolha dela)")
