"""Leva pro edicao.json as várias mídias e a animação que ela escolheu em cada lugar da aba Mídias (Amanda, 2026-11-17).

midias.json -> lugares[i]:
  "escolhas": [j1, j2, j3]  até 3 mídias no mesmo momento (só quando há mais de uma; "escolha" = a 1ª, como sempre)
  "animacao": "pilha" | "polaroides" | "grade" | "mural" | "faixas" | "orbita"   (motor/animacoes.py)

No trecho do edicao.json que usa o lugar:
  - as mídias a mais vão primeiro pros lugares livres do layout (ex.: Topo tem 3 prints) e, sem lugar livre, como
    "<placeholder>#2", "<placeholder>#3" (o montar_layouts.py divide a caixa ou põe na fila);
  - "animacao": o id (grade, mural e órbita usam só as escolhidas, repetidas até encher: 2026-11-23; o antigo
    "animacao_midias" com as outras opções do lugar sai ao aplicar de novo) (grade, mural,
    órbita) — a cópia guardada ("guardada") ou baixada ("arquivo") vai pra composicao/assets/img/.
Cada opção escolhida precisa ter o "arquivo" (baixada antes, como sempre). O que faltar é listado e nada é gravado.

UNIR MOMENTOS (Amanda, 2026-11-18): na aba Mídias ela une dois ou mais momentos vizinhos. O 1º vira o momento unido:
  "uniao": [ids na ordem], "de"/"ate" = do começo do 1º ao fim do último ("de0"/"ate0"/"fala0" guardam os dele), e as
  opções de todos passam pra ele ("veio_de"); os outros ficam com "oculto_por" = o 1º. Aqui isso vira UM trecho (estilos
  com layouts: uma cópia do trecho do 1º, do começo ao fim) ou UM cartão (estilos de cartões). O que estava naquele
  tempo fica guardado em edicao.json -> "unioes"[id] e volta igual quando ela separa.

Uso: python motor/aplicar_midias.py projetos/<slug>          (aplica e grava)
     python motor/aplicar_midias.py projetos/<slug> --ver    (só mostra o que faria)
"""
import copy, json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ, tem_layouts_proprios
import animacoes as ANI


def arq_img(o):
    a = (o or {}).get("arquivo")
    if not a:
        return None
    if a.startswith("img/"):
        return a
    # gravado com o endereço da pasta dela (insercoes/<bruto>/x.png): a cópia usada no vídeo fica em img/ com o mesmo nome
    rel = "img/" + (os.path.basename(a) if a.startswith("insercoes/") else a)
    # a cópia que o vídeo usa: se ainda não está em composicao/assets/img, copiar da pasta dela (2026-11-17: a foto
    # escolhida estava em insercoes/ e o storyboard parou com "mídia não encontrada")
    if a.startswith("insercoes/") and "P" in globals():
        src, dst = os.path.join(RAIZ, a), os.path.join(P.assets, rel)
        if os.path.exists(src) and not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy(src, dst)
    return rel


def trecho_do_lugar(E, L):
    for t in E.get("trechos", []):
        for ph, v in (t.get("midias") or {}).items():
            if "#" in ph:
                continue
            if v == L["id"] or (isinstance(v, dict) and v.get("lugar") == L["id"]):
                return t, ph
    for t in E.get("trechos", []):
        if t.get("_lugar") == L["id"]:
            ph = next(iter(t.get("midias") or {}), None)
            return t, ph
    return None, None


def card_do_lugar(E, L):
    """padrões de cartões: o cartão do edicao.json que mais cobre o tempo do lugar."""
    cs = [c for c in E.get("cards") or [] if isinstance(c, dict)]
    c = max(cs, key=lambda c: min(L["ate"], c["ate"]) - max(L["de"], c["de"]), default=None)
    return c if c and min(L["ate"], c["ate"]) - max(L["de"], c["de"]) > 0 else None


def desejado_card(L):
    """o que o cartão deve ter pelo que ela escolheu: (jeito ou None, [arquivos], animação ou None)."""
    es = L.get("escolhas") or ([L["escolha"]] if L.get("escolha") is not None else [])
    ops = L.get("opcoes") or []
    arqs = [arq_img(ops[j]) if 0 <= j < len(ops) else None for j in es]
    jeito = L.get("estilo_escolhido") if L.get("estilo_escolhido") not in (None, "CARD") else None
    anim = L.get("animacao") if L.get("animacao") in ANI.POR_ID and jeito not in ANI.JEITOS_SEM_ANIMACAO else None
    return jeito, arqs, anim


def _inteira_vale(L):
    """a caixa "Mostrar inteira" só vale com mídia que não é em pé (a mesma conta do midias.html → mostraInteira)."""
    o = (L.get("opcoes") or [None] * (1 + (L.get("escolha") or 0)))[L["escolha"]] if L.get("escolha") is not None else None
    return (o.get("vertical") is not True and o.get("tipo") != "pagina") if o else bool(L.get("pode_inteira"))


VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm")


def _som_vale(L):
    """"Com o som do vídeo" ligado e a escolhida é um vídeo (buscado ou dela)."""
    if not L.get("som_video") or L.get("escolha") is None:
        return False
    ops = L.get("opcoes") or []
    o = ops[L["escolha"]] if 0 <= L["escolha"] < len(ops) else None
    return bool(o) and (o.get("tipo") in ("video", "youtube") or str(o.get("local") or o.get("arquivo") or "").lower().endswith(VIDEO_EXT))


def _sobrepoe(x, a, b):
    return min(x["ate"], b) - max(x["de"], a) > 0.01


def unioes_desejadas(D):
    """{id do 1º: (de, ate, [ids])} das uniões marcadas na aba Mídias (narrado não une)."""
    out = {}
    por = {L.get("id"): L for L in D.get("lugares", [])}
    for L in D.get("lugares", []):
        u = L.get("uniao")
        if u and len(u) > 1 and not L.get("oculto_por") and L.get("de") is not None:
            # sempre do começo do 1º ao fim do último, pelo tempo de cada um (nunca confiar só no de/ate gravado)
            ms = [por[i] for i in u[1:] if i in por and por[i].get("de") is not None]
            de = min([L.get("de0", L["de"])] + [m["de"] for m in ms])
            ate = max([L.get("ate0", L["ate"])] + [m["ate"] for m in ms])
            out[L["id"]] = (round(de, 3), round(ate, 3), list(u))
    return out


def aplicar_unioes(P, E, D):
    """leva as uniões da aba Mídias pro edicao.json (e desfaz as que ela separou). Devolve as linhas do que fez."""
    feitos = []
    chave = "cards" if not tem_layouts_proprios(P.S) else "trechos"
    lista = lambda: [x for x in E.get(chave) or [] if isinstance(x, dict) and x.get("de") is not None]
    quer = unioes_desejadas(D)
    reg = E.setdefault("unioes", {})
    tempo = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"
    # 1) separar: união guardada que ela desfez (ou mudou) volta ao que era
    for lid in list(reg):
        r = reg[lid]
        if lid in quer and quer[lid] == (r["de"], r["ate"], r["membros"]):
            continue
        a0, b0 = min(x["de"] for x in r["antes"]), max(x["ate"] for x in r["antes"])
        E[chave] = [x for x in E.get(chave) or [] if not (isinstance(x, dict) and x.get("de") is not None and _sobrepoe(x, a0, b0))] \
            + copy.deepcopy(r["antes"])
        E[chave].sort(key=lambda x: x.get("de", 0) if isinstance(x, dict) else 0)
        del reg[lid]
        feitos.append(f"{tempo(a0)}: momentos separados de novo")
    # 2) unir
    for lid, (a, b, membros) in quer.items():
        if lid in reg:
            continue
        L = next(x for x in D["lugares"] if x["id"] == lid)
        a1, b1 = L.get("de0", a), L.get("ate0", b)
        afet = [x for x in lista() if _sobrepoe(x, a, b)]
        if not afet:
            feitos.append(f"{tempo(a)}: não achei o que unir neste tempo")
            continue
        if chave == "trechos":
            base, _ = trecho_do_lugar(E, L)
        else:
            base = None
        if base is None:      # o do 1º momento: o que mais cobre o tempo original dele
            base = max(afet, key=lambda x: min(x["ate"], b1) - max(x["de"], a1))
        novo = dict(copy.deepcopy(base), de=a, ate=b)
        reg[lid] = {"de": a, "ate": b, "membros": membros, "antes": copy.deepcopy(afet)}
        resto = []
        for x in E.get(chave) or []:
            if not (isinstance(x, dict) and x.get("de") is not None and _sobrepoe(x, a, b)):
                resto.append(x)
            elif x["de"] < a - 0.01:          # começa antes: fica até o começo da união
                resto.append(dict(x, ate=a))
            elif x["ate"] > b + 0.01:         # termina depois: começa no fim da união
                resto.append(dict(x, de=b))
        resto.append(novo)
        resto.sort(key=lambda x: x.get("de", 0) if isinstance(x, dict) else 0)
        E[chave] = resto
        # a mídia escolhida no momento unido (pode ter vindo de outro momento): já com o arquivo, vai pro lugar
        o = (L.get("opcoes") or [None])[L["escolha"]] if L.get("escolha") is not None and L["escolha"] < len(L.get("opcoes") or []) else None
        arq = arq_img(o) if o else None
        if arq and chave == "trechos":
            ph = next((k for k, v in (novo.get("midias") or {}).items() if "#" not in k and (v == lid or (isinstance(v, dict) and v.get("lugar") == lid))), None) \
                or next((k for k in (novo.get("midias") or {}) if "#" not in k), None)
            if ph:
                v = novo["midias"][ph]
                novo["midias"][ph] = dict(v if isinstance(v, dict) else {}, arquivo=arq, lugar=lid)
        elif arq:
            novo["arquivo"] = arq
        feitos.append(f"{tempo(a)}: {len(membros)} momentos unidos num só ({tempo(a)} – {tempo(b)})")
    if not reg:
        E.pop("unioes", None)
    return feitos


def unioes_pendentes(P, E, D):
    reg = E.get("unioes") or {}
    quer = unioes_desejadas(D)
    out = [f"{int(a // 60)}:{int(a % 60):02d}: unir {len(m)} momentos" for lid, (a, b, m) in quer.items()
           if lid not in reg or (reg[lid]["de"], reg[lid]["ate"], reg[lid]["membros"]) != (a, b, m)]
    out += [f"{int(r['de'] // 60)}:{int(r['de'] % 60):02d}: separar os momentos" for lid, r in reg.items() if lid not in quer]
    return out


def aplicar_cards(P, gravar=True):
    """padrões de cartões (amanda, basico, topo-livre; Amanda 2026-11-17): o jeito de mostrar, as mídias a mais e a
    animação vão no próprio cartão do edicao.json (cards[i].jeito / extras / animacao / animacao_midias); o
    motor/momentos.py monta à parte os cartões com algo disso e o gerar.py encaixa."""
    E = P.edicao()
    D = json.load(open(P.path("midias.json"), encoding="utf-8"))
    faltas, feitos = [], aplicar_unioes(P, E, D)
    for L in D.get("lugares", []):
        if L.get("oculto_por") or L.get("de") is None:
            continue
        tempo = f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}"
        c = card_do_lugar(E, L)
        jeito, arqs, anim = desejado_card(L)
        tem = jeito or len(arqs) > 1 or anim or any(k in (c or {}) for k in ("jeito", "extras", "animacao"))
        if c and (_som_vale(L) or c.get("som")):          # "Com o som do vídeo" (2026-11-18), com ou sem jeito
            if _som_vale(L):
                c["som"] = True
                o = (L.get("opcoes") or [])[L["escolha"]]
                if o.get("inicio") is not None and c.get("inicio") is None:
                    c["inicio"] = o["inicio"]
            else:
                c.pop("som", None)
            tem = True
        if not tem:
            continue
        if not c:
            faltas.append(f"{tempo}: não achei o cartão deste lugar no edicao.json")
            continue
        if jeito != "B1" and (not arqs or any(a is None for a in arqs)):
            faltas.append(f"{tempo}: baixar as escolhidas antes (falta o \"arquivo\")")
            continue
        if arqs:
            c["arquivo"] = arqs[0]
        for k in ("jeito", "extras", "animacao", "animacao_midias"):
            c.pop(k, None)
        if jeito:
            c["jeito"] = jeito
        if len(arqs) > 1 and jeito not in ("B1", "L01"):
            c["extras"] = arqs[1:]
        if jeito == "L20":   # "Mostrar inteira, sem cortar" da tela verde (2026-11-18: a caixa não chegava no vídeo)
            if L.get("inteira") and _inteira_vale(L):
                c["ajuste"] = "conter"
            else:
                c.pop("ajuste", None)
        if anim:
            c["animacao"] = anim
            c.pop("animacao_midias", None)      # só as escolhidas dela (2026-11-23)
        feitos.append(f"{tempo}: " + ", ".join(x for x in (f"jeito {jeito}" if jeito else "", f"{len(arqs)} mídias" if len(arqs) > 1 else "",
                                                           f"animação {anim}" if anim else "", "com o som do vídeo" if c.get("som") else "") if x) or f"{tempo}: cartão do estilo")
    if faltas:
        return False, faltas
    if gravar and feitos:
        json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return True, feitos


def aplicar(P, gravar=True):
    if not tem_layouts_proprios(P.S) and P.S.get("modo") != "narrado":
        return aplicar_cards(P, gravar)
    E = P.edicao()
    D = json.load(open(P.path("midias.json"), encoding="utf-8"))
    LAY = {it["codigo"]: it for g in ("bases", "insercao") for it in (__import__("config").layouts_de(P.S) if P.S.get("layouts") else {}).get(g, [])}
    img_dir = os.path.join(P.assets, "img")
    faltas, feitos = [], (aplicar_unioes(P, E, D) if P.S.get("modo") != "narrado" else [])
    for L in D.get("lugares", []):
        if L.get("oculto_por") or L.get("de") is None:
            continue
        es = L.get("escolhas") or ([L["escolha"]] if L.get("escolha") is not None else [])
        anim = L.get("animacao")
        # jeito de UMA mídia só (Tela dividida, Topo mesclado, tela inteira…): nunca mais de uma no vídeo, nem animação, mesmo
        # que o midias.json guarde mais (2026-11-23: um momento unido em Tela dividida ia com dois vídeos empilhados)
        so_uma = (L.get("estilo_escolhido") or L.get("codigo")) in ANI.JEITOS_SEM_ANIMACAO
        if so_uma:
            es, anim = es[:1], None
        if len(es) < 2:
            # ficou uma (ela desmarcou a 2ª, ou o jeito leva uma só): a mídia a mais que já estava no vídeo sai também. Antes
            # só saía com duas escolhidas, e a desmarcada continuava no vídeo (2026-11-23: "essa seleção ainda está bugada")
            t0, ph0 = trecho_do_lugar(E, L)
            mids0 = (t0 or {}).get("midias") or {}
            extras = [k for k, v in mids0.items() if k != ph0 and isinstance(v, dict) and v.get("lugar") == L["id"] and v.get("_extra")]
            for k in extras:
                del mids0[k]
            tirou_anim = bool(so_uma and t0 and t0.get("animacao"))
            if tirou_anim:
                t0.pop("animacao", None); t0.pop("animacao_midias", None)
            if extras or tirou_anim:
                feitos.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: " + ("uma mídia só (o jeito de mostrar leva uma)" if so_uma else "tirei a mídia que você desmarcou"))
            if not anim:
                continue
        t, ph = trecho_do_lugar(E, L)
        tempo = f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}"
        if not t or not ph:
            faltas.append(f"{tempo}: não achei o trecho deste lugar no edicao.json")
            continue
        ops = L.get("opcoes") or []
        arqs = [arq_img(ops[j]) if 0 <= j < len(ops) else None for j in es]
        if any(a is None for a in arqs):
            faltas.append(f"{tempo}: baixar as escolhidas antes (falta o \"arquivo\" em {sum(a is None for a in arqs)} opção(ões))")
            continue
        # tira as extras de antes deste lugar e põe as de agora
        mids = t.setdefault("midias", {})
        for k in [k for k, v in mids.items() if k != ph and isinstance(v, dict) and v.get("lugar") == L["id"] and v.get("_extra")]:
            del mids[k]
        if len(es) > 1:
            base = mids.get(ph) if isinstance(mids.get(ph), dict) else {"arquivo": mids.get(ph)} if mids.get(ph) else {}
            mids[ph] = dict(base, arquivo=arqs[0], lugar=L["id"])
            livres = [c["placeholder"] for c in (LAY.get(t["layout"], {}).get("camadas") or [])
                      if c.get("tipo") == "midia" and c.get("placeholder") not in mids]
            for n, a in enumerate(arqs[1:], start=2):
                k = livres.pop(0) if livres else f"{ph}#{n}"
                mids[k] = {"arquivo": a, "lugar": L["id"], "_extra": True}
        if anim and anim in ANI.POR_ID:
            t["animacao"] = anim
            t.pop("animacao_midias", None)      # só as escolhidas dela, repetidas até encher (2026-11-23)
        elif not anim:
            t.pop("animacao", None)
            t.pop("animacao_midias", None)
        feitos.append(f"{tempo}: {len(es)} mídia(s)" + (f" · animação {ANI.POR_ID[anim]['nome']}" if anim in ANI.POR_ID else ""))
    # "Mostrar inteira, sem cortar" na tela verde (2026-11-18): a mídia do trecho vai inteira, no espaço livre longe dela
    for L in D.get("lugares", []):
        if L.get("oculto_por") or L.get("de") is None or "inteira" not in L:
            continue
        t, ph = trecho_do_lugar(E, L)
        if not t or not ph or t.get("layout") != "L20" or not t.get("midias", {}).get(ph):
            continue
        m = t["midias"][ph] if isinstance(t["midias"][ph], dict) else {"arquivo": t["midias"][ph]}
        antes = m.get("ajuste")
        if L.get("inteira") and _inteira_vale(L):
            m["ajuste"] = "conter"
        else:
            m.pop("ajuste", None)
        t["midias"][ph] = m
        if m.get("ajuste") != antes:
            feitos.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: " + ("mostrar inteira" if m.get("ajuste") else "enche a tela"))
    # "Com o som do vídeo" (2026-11-18): a mídia do trecho leva "som": true
    for L in D.get("lugares", []):
        if L.get("oculto_por") or L.get("de") is None:
            continue
        t, ph = trecho_do_lugar(E, L)
        if not t or not ph or not (t.get("midias") or {}).get(ph):
            continue
        m = t["midias"][ph] if isinstance(t["midias"][ph], dict) else {"arquivo": t["midias"][ph]}
        antes, quer = bool(m.get("som")), _som_vale(L)
        if quer:
            m["som"] = True
            o = (L.get("opcoes") or [])[L["escolha"]]
            if o.get("inicio") is not None and m.get("inicio") is None:
                m["inicio"] = o["inicio"]
        else:
            m.pop("som", None)
        t["midias"][ph] = m
        if quer != antes:
            feitos.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: " + ("com o som do vídeo" if quer else "vídeo mudo"))
    # lugar que perdeu a animação: tira do trecho
    for L in D.get("lugares", []):
        if L.get("animacao") or L.get("oculto_por"):
            continue
        t, _ = trecho_do_lugar(E, L)
        if t and t.get("animacao"):
            t.pop("animacao", None)
            t.pop("animacao_midias", None)
            feitos.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: sem animação")
    if faltas:
        return False, faltas
    if gravar and feitos:
        json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return True, feitos


def pendentes(P):
    """o que ela escolheu (várias mídias, animação) e ainda não está no edicao.json — o storyboard.py recusa com isso."""
    if not os.path.exists(P.path("midias.json")):
        return []
    E = P.edicao()
    out = [] if P.S.get("modo") == "narrado" else unioes_pendentes(P, E, json.load(open(P.path("midias.json"), encoding="utf-8")))
    if not tem_layouts_proprios(P.S) and P.S.get("modo") != "narrado":
        for L in json.load(open(P.path("midias.json"), encoding="utf-8")).get("lugares", []):
            if L.get("oculto_por") or L.get("de") is None:
                continue
            jeito, arqs, anim = desejado_card(L)
            c = card_do_lugar(E, L) or {}
            tempo = f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}"
            if (c.get("jeito") or None) != jeito:
                out.append(f"{tempo}: jeito de mostrar no cartão")
            if len(arqs) > 1 and jeito not in ("B1", "L01") and (c.get("extras") or []) != arqs[1:]:
                out.append(f"{tempo}: as {len(arqs)} mídias no cartão")
            if (c.get("animacao") or None) != anim:
                out.append(f"{tempo}: animação no cartão")
        return out
    for L in json.load(open(P.path("midias.json"), encoding="utf-8")).get("lugares", []):
        if L.get("oculto_por") or L.get("de") is None:
            continue
        es = L.get("escolhas") or []
        anim = L.get("animacao")
        if (L.get("estilo_escolhido") or L.get("codigo")) in ANI.JEITOS_SEM_ANIMACAO:    # uma mídia só (2026-11-23)
            es, anim = es[:1], None
        if len(es) < 2:     # ficou uma: a mídia a mais que está no vídeo tem que sair (2026-11-23)
            t0, ph0 = trecho_do_lugar(E, L)
            if any(k != ph0 and isinstance(v, dict) and v.get("lugar") == L["id"] and v.get("_extra") for k, v in ((t0 or {}).get("midias") or {}).items()):
                out.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: tirar a mídia a mais")
        if len(es) < 2 and not anim:
            continue
        t, _ = trecho_do_lugar(E, L)
        tempo = f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}"
        if not t:
            out.append(f"{tempo}: trecho do lugar não achado")
            continue
        noss = {(v if isinstance(v, str) else (v or {}).get("arquivo")) for v in (t.get("midias") or {}).values()}
        ops = L.get("opcoes") or []
        quer = [arq_img(ops[j]) if 0 <= j < len(ops) else None for j in es]
        if len(es) > 1 and not all(a and a in noss for a in quer):
            out.append(f"{tempo}: pôr as {len(es)} mídias escolhidas no trecho")
        if (anim or None) != (t.get("animacao") or None):
            out.append(f"{tempo}: animação \"{ANI.POR_ID.get(anim, {}).get('nome', anim)}\" no trecho")
    return out


if __name__ == "__main__":
    P = Projeto(sys.argv[1])
    ok, linhas = aplicar(P, gravar="--ver" not in sys.argv)
    print(("aplicado:" if ok else "FALTA (nada gravado):") + ("\n  " + "\n  ".join(linhas) if linhas else " nada a fazer"))
    sys.exit(0 if ok else 1)
