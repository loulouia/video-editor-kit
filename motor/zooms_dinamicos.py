"""ZOOMS DINÂMICOS NOS ESTILOS DE CARTÃO (Amanda, 2026-11-19: cartão "Zooms dinâmicos" em todo estilo; "Pode marcar Sim").

"Sim" = os zooms do jeito do estilo Amanda: nos momentos em que ela aparece falando, troca de enquadramento a cada
~2,5 s num corte (normal 1,0× · médio 1,35× · fechado 1,7×), nunca o mesmo duas vezes seguidas, fechado na frase
forte, e zoom animado lento (in/out alternando) na frase longa. As REGRAS são lidas do padrao.json do estilo Amanda
(ritmo.zooms, só leitura); a conta é uma CÓPIA da do montar_layouts.py (o motor do estilo Amanda não muda: Amanda,
2026-11-19, "NAO MEXA NO MOTOR DO ESTILO amanda dinamico!").

Grava no edicao.json -> zooms_forcados os cortes com "dinamico": true (o gerar.py dos estilos de cartão já aplica
zooms_forcados, parado ou animado). Escolha dela no storyboard ou no Ajuste fino vale por cima (fica, e o dinâmico
daquele tempo sai). Com "Não", os "dinamico" saem. Roda sozinho nos passos dos estilos de cartão (config.passos_cartoes).

"SEM ZOOM" (Amanda, 2026-11-29: "precisa permitir que o usuário desligue os zooms em qualquer estilo"): projeto.json ->
"sem_zoom": true grava "sem" (corte e animado) em todo o tempo que não tem escolha dela, em TODO estilo (também no Amanda,
pelos mesmos zooms_forcados que o montar_layouts.py já respeita: o motor dele não muda). Roda antes de toda montagem
(config.passos_montagem, passos_cartoes e o storyboard.py).

Uso: python motor/zooms_dinamicos.py projetos/<slug>
"""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from config import RAIZ  # noqa: E402

FONTE_REGRAS = "amanda-dinamico"     # de onde vêm as regras (só leitura)


def regras_zoom():
    S = json.load(open(os.path.join(RAIZ, "padroes", FONTE_REGRAS, "padrao.json"), encoding="utf-8"))
    return (S.get("ritmo") or {}).get("zooms") or {}


def nivel(z, NIV):
    return "forte" if abs(z - NIV[2]) < 0.01 else "medio" if abs(z - NIV[1]) < 0.01 else "sem"


def planejar(spans, cortes, inicios, fortes, ZM):
    """[(de, ate, corte, animado)] pros trechos dela falando (spans). A mesma conta do montar_layouts.py (estilo Amanda)."""
    JC = ZM.get("cada_s", 2.5)
    NIV = ZM.get("enquadramentos", [1.0, 1.35, 1.7])
    AN = ZM.get("animado") or {}
    out = []
    for de, ate in spans:
        if ate - de <= JC * 1.2:
            pts = []
        else:
            pts, last = [], de
            while ate - last > JC * 1.5:
                alvo = last + JC
                janela = lambda xs: [x for x in xs if last + 0.6 * JC <= x <= min(last + 1.6 * JC, ate - 0.6 * JC)]
                cand = janela(cortes) or janela(inicios)
                if not cand:
                    break
                last = min(cand, key=lambda x: abs(x - alvo))
                pts.append(last)
        ant, n_anim = None, 0
        for a, b in zip([de] + pts, pts + [ate]):
            forte = ZM.get("fechado_na_frase_forte", True) and any(a - 0.05 <= x < b for x in fortes)
            z = NIV[2] if forte and ant != NIV[2] else (NIV[0] if ant in (NIV[1], NIV[2]) else NIV[1])
            an = "sem"
            if AN and b - a >= AN.get("frase_longa_s", 3.0) and z != NIV[2]:
                an = "out" if AN.get("alterna") == "in_out" and n_anim % 2 else "in"
                n_anim += 1
            out.append((round(a, 3), round(b, 3), nivel(z, NIV), an))
            ant = z
    return out


def falando(E, D):
    """os trechos em que ela aparece falando sem cartão por cima (cartão "só você falando" = B1 conta como falando)."""
    cs = sorted((c["de"], c["ate"]) for c in E.get("cards") or [] if c.get("jeito") != "B1" and c.get("ate", 0) > c.get("de", 0))
    out, t = [], 0.0
    for a, b in cs:
        if a - t > 0.3:
            out.append((t, a))
        t = max(t, b)
    if D - t > 0.3:
        out.append((t, D))
    return out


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
    """o plano dos zooms dinâmicos do vídeo de agora, INCLUSIVE os cortes "sem" (pra congelar: Duplicar, 2026-12-01).
    Fora a escolha dela. Lista de {de, ate, corte, animado, dinamico, fixo}."""
    import cortar_video
    D = E.get("duracao") or 0
    W = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
    cortes = [b for _, b in cortar_video.trechos(P)][:-1]
    fortes = []
    for k in E.get("palavras_chave") or []:
        idx = [i for _, _, ids in k.get("partes") or [] for i in ids if i < len(W)]
        if idx:
            fortes.append(W[min(idx)]["s"])
    deles = [f for f in E.get("zooms_forcados") or [] if not f.get("dinamico")]
    fixos = [f for f in E.get("zooms_forcados") or [] if f.get("dinamico") and f.get("fixo")]
    out = [dict(f) for f in fixos]
    for de, ate, corte, an in planejar(falando(E, D), cortes, [w["s"] for w in W], sorted(fortes), regras_zoom()):
        if any(f["de"] < ate - 0.01 and f["ate"] > de + 0.01 for f in deles + fixos):
            continue
        out.append({"de": de, "ate": ate, "corte": corte, "animado": an, "dinamico": True, "fixo": True})
    return out


def aplicar(pd, ligado, sem=False):
    import cortar_video
    from config import Projeto
    P = Projeto(pd)
    fe = P.path("edicao.json")
    if not os.path.exists(fe):
        return 0
    E = json.load(open(fe, encoding="utf-8"))
    deles = [f for f in E.get("zooms_forcados") or [] if not f.get("dinamico")]
    # FIXOS (Duplicar, 2026-12-01: "o que não foi pedido fica igual"): o plano congelado no duplicar fica como está e o
    # automático só preenche onde não há nada; desligar os zooms (ou "sem zoom") tira os fixos também
    fixos = [f for f in E.get("zooms_forcados") or [] if f.get("dinamico") and f.get("fixo")] if ligado and not sem else []
    novos = list(fixos)
    if sem:
        novos = sem_zoom(deles, E.get("duracao") or 0)
    elif ligado:
        D = E.get("duracao") or 0
        W = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
        cortes = [b for _, b in cortar_video.trechos(P)][:-1]
        inicios = [w["s"] for w in W]
        fortes = []
        for k in E.get("palavras_chave") or []:
            idx = [i for _, _, ids in k.get("partes") or [] for i in ids if i < len(W)]
            if idx:
                fortes.append(W[min(idx)]["s"])
        for de, ate, corte, an in planejar(falando(E, D), cortes, inicios, sorted(fortes), regras_zoom()):
            if any(f["de"] < ate - 0.01 and f["ate"] > de + 0.01 for f in deles + fixos):
                continue          # escolha dela no storyboard ou no Ajuste fino vale (e o plano congelado)
            if corte != "sem" or an != "sem":
                novos.append({"de": de, "ate": ate, "corte": corte, "animado": an, "dinamico": True})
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
        n = aplicar(pd, bool(pj.get("zooms_dinamicos")), bool(pj.get("sem_zoom")))
    except Exception as e:  # noqa: BLE001 — nunca para a montagem: sem os zooms dinâmicos, o vídeo sai com os do estilo
        print(f"⚠️  zooms dinâmicos não aplicados ({str(e)[:120]}); o vídeo sai com os zooms do estilo")
        sys.exit(0)
    print("sem zoom no vídeo todo" if pj.get("sem_zoom") else f"zooms dinâmicos: {n} corte(s) com zoom" if pj.get("zooms_dinamicos") else "zooms dinâmicos desligados")
