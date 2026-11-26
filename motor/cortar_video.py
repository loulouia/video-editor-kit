"""Faixa Vídeo do Ajuste fino (Amanda, 2026-11-18: "a linha do vídeo, editável e já com cada frame separado em cada
local onde houve corte"). Vale pra TODO padrão (é do dashboard, não do padrão).

  - trechos(P): os pedaços do vídeo cortado, na ordem, um por trecho mantido do bruto (timeline.json -> keep), no
    tempo do vídeo cortado. A página desenha um bloco por pedaço, separado em cada corte.
  - tira(P): a tira de miniaturas do vídeo (uma a cada PASSO s), feita do vídeo leve do Ajuste fino; refeita sozinha
    quando o vídeo muda (cache/tira_video.jpg + .json).
  - tirar(P, tirados): tira do vídeo os trechos [(de, ate), …] (tempo do vídeo cortado de agora): acrescenta no
    cortes.json (tempo do bruto), refaz o A-roll (cortes.py) e ajusta TUDO que depende dele — palavras (e os índices
    das legendas, palavras-chave e destaques que apontam pra elas), edicao.json, midias.json, mapa do rosto. A mesma
    conta do respiros.py, mais as palavras que saem.

  - mover(P, de, ate, para): leva o pedaço [de, ate] (tempo do vídeo de agora) pra outra posição (para = o ponto entre
    dois pedaços onde ele entra). Grava a ordem em projeto.json -> "ordem" (trechos da gravação, na ordem do vídeo),
    refaz o A-roll (cortes.py) e TUDO que está ligado àquele pedaço vai junto: palavras (e as legendas, que se dividem
    se uma ficava metade em cada lado), imagens e cartões, zooms, sons, textos, mídias e o mapa do rosto. O título do
    começo e o final preto ficam onde estão (são do vídeo, não de um pedaço).

As funções puras (remapear, palavras_tiradas, filtrar_texto, mapear_legendas, ordenar_keep, plano_mover, Mapa) são
testadas no testar.py.
"""
import json, math, os, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
PY = [sys.executable, "-I"]
PASSO = 0.5          # uma miniatura a cada meio segundo
TW, TH = 40, 72      # tamanho de cada miniatura na tira (9:16)


# ------------------------------------------------------------------ campos do edicao.json com tempo
# LISTA ÚNICA (Amanda, 2026-11-18: "para não ter mais problema"): todo campo do edicao.json que algum script lê está numa
# destas listas, e o testar.py recusa campo novo que não esteja. Tirar e mover usam as mesmas listas.
CAMPOS_INTEIROS = ("textos", "zooms_forcados", "efeitos_forcados", "flash_branco", "cards", "texto_atras", "topo_mesclado",
                   "especiais", "assuntos", "lugares_narrado", "quadros_unidos", "caixa_topo", "efeitos_visuais")   # itens com de/ate (ou t)
CAMPOS_ESPECIAIS = ("trechos", "zoom", "unioes", "midias_fixas", "legendas", "legendas_negativo", "legenda_posicao",
                    "legendas_tempo", "legendas_texto", "palavras_chave", "legendas_compostas_antes", "duracao")  # tratados um a um
CAMPOS_DO_VIDEO = ("gancho", "titulo", "final_preto")     # do vídeo, não de um pedaço: o tirar ajusta, o mover não leva
CAMPOS_SEM_TEMPO = ("desfoque_px", "efeitos_sonoros", "escala_inicial", "jump_cut", "musica", "sobe_px")


# ------------------------------------------------------------------ contas puras
def _listas(v):
    """as listas com tempo de um campo: ele mesmo, ou as de dentro (efeitos_forcados = {"tirar": [...], "por": [...]}:
    os sons que ela tirou ou pôs à mão andam junto; 2026-11-24, revisão do insert)."""
    return [v] if isinstance(v, list) else [x for x in v.values() if isinstance(x, list)] if isinstance(v, dict) else []


def _fim_no_ponto(x, a, b, tc, te):
    """insert: a conta leva junto tudo que começa no ponto tc ou depois; o que começava antes e terminava no ponto (agora
    em te) volta a terminar nele (nunca atravessa a mídia)."""
    try:
        if x[a] < tc - 1e-3 and abs(x[b] - te) < 1e-3:
            x[b] = round(tc, 3)
    except (KeyError, IndexError, TypeError):
        pass


def _sem_insertos(intervalos, tl):
    """o que fica de cada trecho fora das mídias que pausam o vídeo (insert): tirar nunca corta dentro delas."""
    out = []
    for a, b in intervalos:
        partes = [(a, b)]
        for x in tl.get("insertos") or []:
            partes = [p for c, d in partes for p in ((c, min(d, x["de"])), (max(c, x["ate"]), d)) if p[1] - p[0] > 0.01]
        out += partes
    return out


def juntar(tirados):
    """ordena e junta trechos que se encostam ou se cruzam."""
    out = []
    for a, b in sorted((float(a), float(b)) for a, b in tirados if b - a > 0.005):
        if out and a <= out[-1][1] + 0.005:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(round(a, 3), round(b, 3)) for a, b in out]


def remapear(t, tirados):
    """tempo no vídeo de agora -> tempo no vídeo novo (o que sai some; dentro de um trecho tirado, vai pro começo dele)."""
    menos = 0.0
    for a, b in tirados:
        if t >= b:
            menos += b - a
        elif t > a:
            return round(a - menos, 3)
    return round(t - menos, 3)


def palavras_tiradas(W, tirados):
    """índices das palavras que saem: o meio da palavra cai num trecho tirado."""
    fora = set()
    for k, w in enumerate(W):
        s = w.get("s0", w["s"]) if w.get("s0", w["s"]) <= w["s"] else w["s"]
        m = (s + w["e"]) / 2
        if any(a <= m < b for a, b in tirados):
            fora.add(k)
    return fora


def mapa_indices(n, fora):
    """índice antigo -> novo (None = a palavra saiu)."""
    mp, j = {}, 0
    for k in range(n):
        if k in fora:
            mp[k] = None
        else:
            mp[k] = j
            j += 1
    return mp


def filtrar_texto(txt, i, j, mp, palavras):
    """texto de uma legenda (palavras i..j, com marcas |1 |2, "_" juntando palavras, " / " quebrando linha) sem as
    palavras que saíram. Se o texto não bate palavra a palavra, refaz com as palavras que ficaram."""
    toks = txt.split(" ")
    partes = []          # (token, [subpalavras]) — "/" não conta palavra
    conta = 0
    for tk in toks:
        if tk == "/" or tk == "":
            partes.append((tk, []))
            continue
        base, marca = (tk.rsplit("|", 1) + [""])[:2] if "|" in tk else (tk, "")
        subs = base.split("_")
        partes.append((tk, [(s, marca) for s in subs]))
        conta += len(subs)
    if conta != j - i + 1:
        return " ".join(palavras[k] for k in range(i, j + 1) if mp.get(k) is not None)
    k = i
    novos = []
    for tk, subs in partes:
        if not subs:
            novos.append(tk)
            continue
        ficam = []
        marca = subs[-1][1]
        for s, _ in subs:
            if mp.get(k) is not None:
                ficam.append(s)
            k += 1
        if ficam:
            novos.append("_".join(ficam) + (("|" + marca) if marca else ""))
    while novos and novos[0] == "/":
        novos.pop(0)
    while novos and novos[-1] == "/":
        novos.pop()
    return " ".join(x for n_, x in enumerate(novos) if not (x == "/" and n_ and novos[n_ - 1] == "/"))


def mapear_legendas(L, mp, palavras):
    """lista de legendas [txt, i, j, meta?] -> (lista nova, mapa índice antigo da legenda -> novo)."""
    novas, mL = [], {}
    for n, lg in enumerate(L):
        txt, i, j = lg[0], lg[1], lg[2]
        ficam = [mp[k] for k in range(i, j + 1) if mp.get(k) is not None]
        if not ficam:
            mL[n] = None
            continue
        nova = [filtrar_texto(txt, i, j, mp, palavras), ficam[0], ficam[-1]]
        if len(lg) > 3 and isinstance(lg[3], dict):
            meta = dict(lg[3])
            if "linhas" in meta:
                meta["linhas"] = [[mp[k] for k in ln if mp.get(k) is not None] for ln in meta["linhas"]]
                meta["linhas"] = [ln for ln in meta["linhas"] if ln]
            for c in ("destaques", "sozinha"):
                if c in meta:
                    meta[c] = [mp[k] for k in meta[c] if mp.get(k) is not None]
            nova.append(meta)
        elif len(lg) > 3:
            nova += lg[3:]
        mL[n] = len(novas)
        novas.append(nova)
    return novas, mL


def mapear_palavras_chave(PC, mp, palavras):
    out = []
    for x in PC or []:
        partes = []
        for p in x.get("partes", []):
            idx = p[2] if len(p) > 2 else []
            ficam = [mp[k] for k in idx if mp.get(k) is not None]
            if not ficam:
                continue
            txt = " ".join(t for t, k in zip(p[0].split(" "), idx) if mp.get(k) is not None) \
                if len(p[0].split(" ")) == len(idx) else " ".join(palavras[k] for k in idx if mp.get(k) is not None)
            partes.append([txt, p[1], ficam] + list(p[3:]))
        if any(p[1] == "principal" for p in partes):
            out.append(dict(x, partes=partes))
    return out


# ------------------------------------------------------------------ ordem dos pedaços (mover)
def ordenar_keep(keep, ordem):
    """trechos mantidos (tempo da gravação, em ordem) -> na ordem pedida. Divide nas pontas da ordem; o que não está
    na ordem fica logo depois do pedaço que vinha antes dele na gravação; pedaços que ficam colados se juntam."""
    if not ordem:
        return list(keep)
    pts = sorted({round(x, 3) for a, b in ordem for x in (a, b)})
    peq = []
    for a, b in keep:
        xs = [a] + [x for x in pts if a + 0.005 < x < b - 0.005] + [b]
        peq += [(round(x, 3), round(y, 3)) for x, y in zip(xs, xs[1:]) if y - x > 0.005]
    chave, ult = [], (-1, 0)
    for a, b in peq:
        m = (a + b) / 2
        k = next((i for i, (x, y) in enumerate(ordem) if x - 0.005 <= m <= y + 0.005), None)
        ult = (k, 0) if k is not None else (ult[0], ult[1] + 1)
        chave.append((ult, a))
    out = []
    for _, (a, b) in sorted(zip(chave, peq), key=lambda z: z[0]):
        if out and abs(out[-1][1] - a) < 0.005:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return out


class Mapa:
    """tempo do vídeo de antes -> tempo do vídeo novo, pedaço por pedaço (o0, o1 = antes; n0 = começo novo)."""
    def __init__(self, pedacos):
        self.p = sorted(pedacos)

    def t(self, x):
        for o0, o1, n0 in self.p:
            if o0 - 1e-6 <= x < o1 - 1e-6:
                return round(x - o0 + n0, 3)
        o0, o1, n0 = self.p[-1]
        return round(min(x, o1) - o0 + n0, 3)

    def partes(self, de, ate):
        """[de, ate] -> os pedaços dele no vídeo novo (juntos quando continuam colados)."""
        out = []
        for o0, o1, n0 in self.p:
            x, y = max(de, o0), min(ate, o1)
            if y - x > 0.005:
                out.append([round(x - o0 + n0, 3), round(y - o0 + n0, 3)])
        out.sort()
        j = []
        for a, b in out:
            if j and abs(j[-1][1] - a) < 0.01:
                j[-1][1] = b
            else:
                j.append([a, b])
        return j

    def maior(self, de, ate):
        """o pedaço maior: o lugar pra onde vai algo que não se divide (uma foto, um zoom, um som)."""
        ps = self.partes(de, ate)
        if not ps:
            x = self.t(de)
            return [x, x]
        return max(ps, key=lambda p: p[1] - p[0])


def prender(x, s0, s1, pares=(("de", "ate"),)):
    """o que é de uma união fica dentro dela (mover, 2026-11-25): o pedaço levado pra longe não estica a união
    (antes ela ia de 0:03 a 0:58); a fala que saiu dela vira só ela falando no lugar novo."""
    for a_, b_ in pares:
        if isinstance(x.get(a_), (int, float)) and isinstance(x.get(b_), (int, float)):
            x[a_], x[b_] = min(max(x[a_], s0), s1), min(max(x[b_], s0), s1)
    return x


def plano_mover(pecas, de, ate, para):
    """pecas = [(f0, f1, b0, b1)] — cada pedaço do vídeo de agora (tempo do vídeo e da gravação), em ordem.
    Leva [de, ate] pra entrar em `para` (um ponto do vídeo de agora, fora dele). Devolve (ordem nova [(b0, b1)], Mapa)."""
    sp = None
    corta = []
    for f0, f1, b0, b1 in pecas:
        sp = (b1 - b0) / (f1 - f0) if f1 > f0 else (sp or 1.0)
        xs = [f0] + [x for x in (de, ate) if f0 + 0.005 < x < f1 - 0.005] + [f1]
        for x, y in zip(xs, xs[1:]):
            corta.append((round(x, 3), round(y, 3), round(b0 + (x - f0) * sp, 3), round(b0 + (y - f0) * sp, 3)))
    vai = [c for c in corta if c[0] >= de - 0.005 and c[1] <= ate + 0.005]
    fica = [c for c in corta if c not in vai]
    if not vai or not fica:
        raise ValueError("escolha um pedaço do vídeo e um lugar fora dele")
    j = sum(1 for c in fica if (c[0] + c[1]) / 2 < para)
    nova = fica[:j] + vai + fica[j:]
    acc, mp = 0.0, []
    for f0, f1, b0, b1 in nova:
        mp.append((f0, f1, round(acc, 3)))
        acc += f1 - f0
    return [(b0, b1) for _, _, b0, b1 in nova], Mapa(mp)


def cobrir(ts, fim):
    """o plano cobre o vídeo inteiro: começa em 0, cada trecho começa onde o outro acaba e o último vai até o fim de
    antes (o plano pode ir um pouco além do vídeo cortado; mover não encurta)."""
    if not ts:
        return ts
    ts[0]["de"] = 0.0
    for a, b in zip(ts, ts[1:]):
        b["de"] = a["ate"]
    ts[-1]["ate"] = max(ts[-1]["ate"], fim)
    return ts


def juntar_lascas(ts, minimo=0.25):
    """o plano não começa exatamente na emenda do vídeo: depois de mover sobram lascas de ~0,05 s de um trecho. Cada
    lasca curta some e o vizinho de antes (ou o de depois, no começo) cobre o tempo dela — nunca fica buraco."""
    out = []
    for t in ts:
        if t["ate"] - t["de"] < minimo and out:
            out[-1]["ate"] = t["ate"]
        elif out and out[-1]["ate"] - out[-1]["de"] < minimo:
            t = dict(t, de=out[-1]["de"])
            out[-1] = t
        else:
            out.append(t)
    return out


def _pecas(tl):
    sp, acc, out = tl.get("speed") or 1.0, 0.0, []
    for a, b in tl["keep"]:
        d = (b - a) / sp
        out.append((round(acc, 3), round(acc + d, 3), a, b))
        acc += d
    return out


def mapear_legendas_ordem(L, mp, palavras):
    """legendas depois de mudar a ordem: cada uma vai com as palavras dela; a que ficava metade num pedaço e metade
    noutro vira duas (uma em cada lugar). Devolve (lista nova, índice antigo -> o 1º novo)."""
    novas = []
    for n, lg in enumerate(L):
        txt, i, j = lg[0], lg[1], lg[2]
        novos = sorted(mp[k] for k in range(i, j + 1) if mp.get(k) is not None)
        runs = []
        for x in novos:
            if runs and x == runs[-1][-1] + 1:
                runs[-1].append(x)
            else:
                runs.append([x])
        inv = {mp[k]: k for k in range(i, j + 1) if mp.get(k) is not None}
        for r in runs:
            olds = {inv[x] for x in r}
            m2 = {k: (mp[k] if k in olds else None) for k in range(i, j + 1)}
            nova = [filtrar_texto(txt, i, j, m2, palavras) if len(runs) > 1 else txt, r[0], r[-1]]
            if len(lg) > 3 and isinstance(lg[3], dict):
                meta = dict(lg[3])
                if "linhas" in meta:
                    meta["linhas"] = [ln for ln in ([mp[k] for k in ln if k in olds] for ln in meta["linhas"]) if ln]
                for c in ("destaques", "sozinha"):
                    if c in meta:
                        meta[c] = [mp[k] for k in meta[c] if k in olds]
                nova.append(meta)
            elif len(lg) > 3:
                nova += lg[3:]
            novas.append((n, nova))
    novas.sort(key=lambda z: z[1][1])
    mL = {}
    for k, (n, _) in enumerate(novas):
        mL.setdefault(n, k)
    return [x for _, x in novas], mL


def deslocar_palavras(W, m):
    """palavras depois de mudar a ordem: cada uma anda com o pedaço onde está o meio dela; devolve (novas em ordem,
    índice antigo -> novo)."""
    novas = []
    for k, w in enumerate(W):
        w = dict(w)
        base = (min(w.get("s0", w["s"]), w["s"]) + w["e"]) / 2
        desl = m(base) - base
        for c in ("s", "e", "s0"):
            if c in w:
                w[c] = round(w[c] + desl, 3)
        novas.append((w["s"], k, w))
    novas.sort(key=lambda z: (z[0], z[1]))
    return [w for _, _, w in novas], {k: n for n, (_, k, _) in enumerate(novas)}


def mover(P, de, ate, para):
    """leva o pedaço [de, ate] pra `para` e ajusta tudo que está ligado a ele. Devolve o Mapa usado."""
    from config import RAIZ
    tl = json.load(open(P.path("timeline.json"), encoding="utf-8"))
    for x in tl.get("insertos") or []:
        if (float(de) < x["ate"] and float(ate) > x["de"]) or x["de"] < float(para) < x["ate"]:
            raise RuntimeError("a mídia que pausa o vídeo não se move: tire ou mude a duração dela")
    ordem, M = plano_mover(_pecas(tl), float(de), float(ate), float(para))
    virt = min((x["bruto"][0] for x in tl.get("insertos") or []), default=None)
    if virt is not None:     # o insert anda com o pedaço onde está o ponto dele (projeto.json -> insertos)
        ordem = [o for o in ordem if o[0] < virt]
    fpj = P.path("projeto.json")
    antes = {f: open(P.path(f), encoding="utf-8").read() for f in ("projeto.json", "timeline.json")}
    pj = json.load(open(fpj, encoding="utf-8"))
    natural = all(ordem[k][1] <= ordem[k + 1][0] + 0.005 for k in range(len(ordem) - 1))
    if natural:
        pj.pop("ordem", None)                 # voltou à ordem da gravação
    else:
        pj["ordem"] = [[a, b] for a, b in ordem]
    json.dump(pj, open(fpj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    P.p = pj
    bruto = os.path.join(RAIZ, "brutos", pj.get("bruto", ""))
    r = subprocess.run(PY + [os.path.join(AQUI, "cortes.py"), P.dir, bruto, "--manter-mapas"], capture_output=True, text=True)
    if r.returncode:
        for f, txt in antes.items():
            open(P.path(f), "w", encoding="utf-8").write(txt)
        raise RuntimeError("não consegui mudar a ordem do vídeo: " + (r.stderr or r.stdout)[-400:])
    m = M.t

    # palavras (e o que aponta pra elas)
    WJ = P.path("transcricao", "aroll.words.json")
    W = json.load(open(WJ, encoding="utf-8"))
    sincronizado = any("s0" in w for w in W)
    # a palavra anda com o pedaço onde está o MEIO dela (2026-11-18: no C0290, 21 palavras começam uma fração antes
    # da emenda — "raramente" ficava pra trás quando era pelo começo)
    Wn, mp = deslocar_palavras(W, m)
    txt_pal = [w.get("w", "") for w in W]
    json.dump(Wn, open(WJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    E = P.edicao()
    if E.get("legendas"):
        E["legendas"], mL = mapear_legendas_ordem(E["legendas"], mp, txt_pal)
        if E.get("legendas_negativo"):
            E["legendas_negativo"] = sorted({mL[k] for k in E["legendas_negativo"] if mL.get(k) is not None})
        if isinstance(E.get("legenda_posicao"), dict):
            E["legenda_posicao"] = {str(mL[int(k)]): v for k, v in E["legenda_posicao"].items() if mL.get(int(k)) is not None}
    if E.get("palavras_chave"):
        E["palavras_chave"] = mapear_palavras_chave(E["palavras_chave"], mp, txt_pal)
    if isinstance(E.get("legendas_compostas_antes"), dict):
        novo = {}
        for k, v in E["legendas_compostas_antes"].items():
            i, j = (int(x) for x in k.split("-"))
            f = sorted(mp[x] for x in range(i, j + 1))
            if f and f[-1] - f[0] == j - i:
                novo[f"{f[0]}-{f[-1]}"] = v
        E["legendas_compostas_antes"] = novo
    if E.get("legendas_tempo"):              # tempo puxado no Ajuste fino: vai junto se a legenda não se dividiu
        lt = []
        for x in E["legendas_tempo"]:
            f = sorted(mp[k] for k in range(x["i"], x["j"] + 1))
            if f and f[-1] - f[0] == x["j"] - x["i"]:
                a, b = M.maior(x["de"], x["ate"])
                lt.append({"i": f[0], "j": f[-1], "de": a, "ate": b})
        E["legendas_tempo"] = lt
    if E.get("legendas_texto"):
        import hashlib
        E["legendas_texto"] = hashlib.sha1("\n".join(w["w"] for w in Wn).encode("utf-8")).hexdigest()[:12]

    # o que tem tempo: o que se divide (o plano dos trechos, os pedaços de zoom) vai em pedaços; o resto vai inteiro
    # pro lugar do pedaço em que estava a maior parte dele
    def inteiro(x):
        if isinstance(x, dict):
            if isinstance(x.get("de"), (int, float)) and isinstance(x.get("ate"), (int, float)):
                x["de"], x["ate"] = M.maior(x["de"], x["ate"])
            elif isinstance(x.get("t"), (int, float)):
                x["t"] = m(x["t"])
    for lista in CAMPOS_INTEIROS:
        for x in [y for l_ in _listas(E.get(lista)) for y in l_]:
            inteiro(x)
        if isinstance(E.get(lista), list):
            E[lista] = sorted([x for x in E[lista] if not (isinstance(x, dict) and "de" in x and "ate" in x and x["ate"] - x["de"] < 0.03)],
                              key=lambda x: x.get("de", x.get("t", 0)) if isinstance(x, dict) else 0)
    if E.get("trechos"):
        nt = []
        for t in E["trechos"]:
            for a, b in M.partes(t["de"], t["ate"]):
                nt.append(dict(t, de=a, ate=b))
        nt.sort(key=lambda t: t["de"])
        j = []
        for t in nt:      # dois pedaços do mesmo trecho que ficaram colados voltam a ser um
            if j and abs(j[-1]["ate"] - t["de"]) < 0.01 and {k: v for k, v in j[-1].items() if k not in ("de", "ate")} == \
                    {k: v for k, v in t.items() if k not in ("de", "ate")}:
                j[-1]["ate"] = t["ate"]
            else:
                j.append(t)
        fim_antes = max(t["ate"] for t in E["trechos"])
        E["trechos"] = cobrir(juntar_lascas(j), fim_antes)
    if isinstance(E.get("unioes"), dict):
        for u in E["unioes"].values():
            u["de"], u["ate"] = M.maior(u["de"], u["ate"])
            for x in u.get("antes") or []:
                inteiro(x)
                prender(x, u["de"], u["ate"])
            u["antes"] = [x for x in u.get("antes") or [] if not isinstance(x, dict) or x.get("ate", 1) - x.get("de", 0) >= 0.03] or u.get("antes")
    if isinstance(E.get("zoom"), dict) and isinstance(E["zoom"].get("trechos"), list):
        zt = []
        for z in E["zoom"]["trechos"]:
            zt += [[a, b] + list(z[2:]) for a, b in M.partes(z[0], z[1])]
        E["zoom"]["trechos"] = sorted(zt)
    if isinstance(E.get("midias_fixas"), dict):      # trocas do storyboard do narrado, pelo começo do quadro
        E["midias_fixas"] = {str(m(float(k))): v for k, v in E["midias_fixas"].items()}
    json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    if os.path.exists(P.path("midias.json")):
        D = json.load(open(P.path("midias.json"), encoding="utf-8")); _D0 = __import__("copy").deepcopy(D)
        for L in D.get("lugares", []):
            for a_, b_ in (("de", "ate"), ("de0", "ate0"), ("parte_de", "parte_ate")):
                if isinstance(L.get(a_), (int, float)) and isinstance(L.get(b_), (int, float)):
                    L[a_], L[b_] = M.maior(L[a_], L[b_])
        por = {L.get("id"): L for L in D.get("lugares", [])}
        for L in D.get("lugares", []):          # momentos unidos: todos dentro do lugar novo da união
            if len(L.get("uniao") or []) > 1 and not L.get("oculto_por") and isinstance(L.get("de"), (int, float)):
                for i in L["uniao"]:
                    if i in por:
                        prender(por[i], L["de"], L["ate"], (("de0", "ate0"),) if i == L["id"] else (("de", "ate"), ("de0", "ate0")))
        __import__("midias_arquivo").salvar_juntando(P.path("midias.json"), _D0, D)

    for nome in ("cache/rosto.json", "cache/rosto_rapido.json"):
        if os.path.exists(P.path(nome)):
            R = json.load(open(P.path(nome), encoding="utf-8"))
            R["rostos"] = sorted(([m(f[0])] + list(f[1:]) for f in R.get("rostos", [])), key=lambda f: f[0])
            json.dump(R, open(P.path(nome), "w", encoding="utf-8"))
    for f in ("cache/subject.webm", "cache/subject_todos.webm"):
        if os.path.exists(P.path(f)):
            os.remove(P.path(f))
    manter_recortes(P, min(float(de), float(para)))     # antes do 1º pedaço que mudou de lugar, nada mudou
    if sincronizado:
        subprocess.run(PY + [os.path.join(AQUI, "sincronizar.py"), P.dir], capture_output=True, text=True)
    return M


# ------------------------------------------------------------------ dados pra página
def trechos(P):
    """[(de, ate)] no tempo do vídeo cortado: um por trecho mantido do bruto."""
    try:
        tl = json.load(open(P.path("timeline.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return []
    sp, acc, out = tl.get("speed") or 1.0, 0.0, []
    for a, b in tl.get("keep", []):
        d = (b - a) / sp
        if d > 0.005:
            out.append([round(acc, 3), round(acc + d, 3)])
        acc += d
    return out


def tira(P, dur):
    """tira de miniaturas do vídeo pra faixa Vídeo (cache/tira_video.jpg). Feita do vídeo leve (menos de 1 s num vídeo
    de 3 min); o vídeo cortado só se ainda não há leve."""
    comp = P.path("composicao", "assets")
    fonte = next((os.path.join(comp, f) for f in ("aroll_comp_leve.mp4", "aroll.mp4") if os.path.exists(os.path.join(comp, f))), None)
    if not fonte or not dur:
        return None
    passo = PASSO if dur <= 700 else math.ceil(dur / 1400 * 2) / 2      # jpeg até 65 mil px de largura
    n = max(1, int(math.ceil(dur / passo)))
    jpg, js = P.path("cache", "tira_video.jpg"), P.path("cache", "tira_video.json")
    chave = {"fonte": os.path.basename(fonte), "mtime": round(os.path.getmtime(fonte), 2), "n": n, "passo": passo}
    try:
        if json.load(open(js, encoding="utf-8")) == chave and os.path.exists(jpg):
            return dict(chave, url="cache/tira_video.jpg", w=TW, h=TH)
    except (OSError, ValueError):
        pass
    os.makedirs(P.path("cache"), exist_ok=True)
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", fonte, "-an",
                        "-vf", f"fps={1 / passo},scale={TW}:{TH}:force_original_aspect_ratio=increase,crop={TW}:{TH},tile={n}x1",
                        "-frames:v", "1", "-q:v", "5", jpg], capture_output=True, text=True)
    if r.returncode or not os.path.exists(jpg):
        return None
    json.dump(chave, open(js, "w", encoding="utf-8"))
    return dict(chave, url="cache/tira_video.jpg", w=TW, h=TH)


# ------------------------------------------------------------------ tirar do vídeo
def _para_bruto(t, tl):
    acc, sp = 0.0, tl.get("speed") or 1.0
    for a, b in tl["keep"]:
        d = (b - a) / sp
        if t <= acc + d + 1e-6:
            return a + (t - acc) * sp
        acc += d
    return tl["keep"][-1][1]


def _dur(arq):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq],
                                capture_output=True, text=True).stdout or 0)


def tirar(P, tirados):
    """tira os trechos do vídeo e ajusta tudo. Devolve quantos segundos saíram."""
    from config import RAIZ
    tl = json.load(open(P.path("timeline.json"), encoding="utf-8"))
    tirados = juntar(_sem_insertos(tirados, tl))
    if not tirados:
        return 0.0
    cj = json.load(open(P.path("cortes.json"), encoding="utf-8"))
    antes = {f: open(P.path(f), encoding="utf-8").read() for f in ("cortes.json", "timeline.json") if os.path.exists(P.path(f))}
    for a, b in tirados:
        cj.append({"de": round(_para_bruto(a, tl), 3), "ate": round(_para_bruto(b, tl), 3), "motivo": "tirado no Ajuste fino"})
    return _refazer(P, cj, antes, lambda t: remapear(t, tirados), lambda W: palavras_tiradas(W, tirados), tirados)


def devolver(P, pontas):
    """devolve o fim de uma palavra que o corte comeu (2026-11-23, IMG_1238: "cortou a palavra e ficou só 'arquitetur'").
    pontas = [(t, s)]: t = onde a palavra termina no vídeo de agora, s = segundos DO BRUTO a devolver. O primeiro corte que
    começa perto de t (até 0,4 s do bruto depois) passa a começar s depois (corte que cabia inteiro nesse espaço sai), o
    vídeo cortado fica s/velocidade mais longo ali e tudo depois anda junto; a palavra que termina em t ganha o fim de
    volta. Devolve -N (N = quantas pontas foram devolvidas)."""
    tl = json.load(open(P.path("timeline.json"), encoding="utf-8"))
    cj = json.load(open(P.path("cortes.json"), encoding="utf-8"))
    antes = {f: open(P.path(f), encoding="utf-8").read() for f in ("cortes.json", "timeline.json") if os.path.exists(P.path(f))}
    sp = tl.get("speed") or 1.0
    andar = []
    for t, s in sorted(pontas):
        b = _para_bruto(t, tl)
        perto = [c for c in cj if b - 0.12 <= c["de"] <= b + 0.4]
        if not perto:
            raise RuntimeError(f"nenhum corte começa logo depois de {t:.2f} s")
        c0 = min(c["de"] for c in perto)
        novo = round(c0 + s, 3)
        for c in list(cj):
            if c0 <= c["de"] < novo:
                if c["ate"] <= novo:
                    cj.remove(c)
                else:
                    c["de"] = novo
        tc = t + max(0.0, c0 - b) / sp          # onde o corte está no vídeo de agora
        andar.append((tc, s / sp, t))
    m = lambda x: round(x + sum(d for tc, d, _ in andar if x > tc - 0.005), 3)   # o que começa no corte anda junto
    return _refazer(P, cj, antes, m, lambda W: set(), [], esticar=[(t, tc + d) for tc, d, t in andar])


def devolver_inicio(P, pontas):
    """devolve o COMEÇO de uma palavra que o corte comeu (2026-11-24, IMG_1238: "aqui ainda está cortando o começo da
    palavra 'neuroarquitetura'"). pontas = [(t, s)]: t = onde a palavra começa no vídeo de agora, s = segundos DO BRUTO a
    devolver antes dela. O corte que termina perto de t passa a terminar s antes (corte que cabia inteiro nesse espaço
    sai), o vídeo fica s/velocidade mais longo ali, tudo dali pra frente anda junto e a palavra começa no ponto do corte."""
    tl = json.load(open(P.path("timeline.json"), encoding="utf-8"))
    cj = json.load(open(P.path("cortes.json"), encoding="utf-8"))
    antes = {f: open(P.path(f), encoding="utf-8").read() for f in ("cortes.json", "timeline.json") if os.path.exists(P.path(f))}
    sp = tl.get("speed") or 1.0
    andar = []
    for t, s in sorted(pontas):
        b = _para_bruto(t, tl)
        # o corte que termina logo antes da palavra, ou o que a engoliu inteira (o tempo dela cai no começo dele: 2026-11-24,
        # "faltou no áudio a palavra 'é'")
        perto = [c for c in cj if b - 0.4 <= c["ate"] <= b + 0.12 or c["de"] - 0.02 <= b < c["ate"]]
        if not perto:
            raise RuntimeError(f"nenhum corte termina logo antes de {t:.2f} s")
        c1 = max(c["ate"] for c in perto)
        novo = round(c1 - s, 3)
        for c in list(cj):
            if novo < c["ate"] <= c1:
                if c["de"] >= novo:
                    cj.remove(c)
                else:
                    c["ate"] = novo
        tc = t - max(0.0, b - c1) / sp          # onde o corte está no vídeo de agora
        andar.append((tc, s / sp, t))
    m = lambda x: round(x + sum(d for tc, d, _ in andar if x > tc - 0.005), 3)
    return _refazer(P, cj, antes, m, lambda W: set(), [], comecar=[(t, tc) for tc, d, t in andar])


def manter_recortes(P, ate):
    """o vídeo cortado só mudou de `ate` em diante: os recortes dela de antes (cache/recortes/<a>_<d>.webm, pelo tempo do
    vídeo cortado) continuam valendo e ficam; os que chegam até `ate` saem e a montagem refaz (Amanda, 2026-11-24: cada
    Salvar que tirava um trecho recortava de novo todos os momentos, ~1 min cada). Devolve quantos ficaram."""
    pasta = P.path("cache", "recortes")
    ficou = 0
    for f in (os.listdir(pasta) if os.path.isdir(pasta) else []):
        try:
            a, d = (float(x) for x in os.path.splitext(f)[0].split("_"))
        except ValueError:
            a, d = None, None
        if a is not None and f.endswith(".webm") and a + d <= ate - 0.01:
            ficou += 1
            continue
        try:
            os.remove(os.path.join(pasta, f))
        except OSError:
            pass
    return ficou


def _refazer(P, cj, antes, m, fora_de, tirados, esticar=(), comecar=(), abrir=()):
    """grava o cortes.json novo, refaz o vídeo cortado e leva TODOS os tempos pela conta m (tirar e devolver)."""
    from config import RAIZ
    json.dump(sorted(cj, key=lambda c: c["de"]), open(P.path("cortes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bruto = os.path.join(RAIZ, "brutos", P.p.get("bruto", ""))
    r = subprocess.run(PY + [os.path.join(AQUI, "cortes.py"), P.dir, bruto, "--manter-mapas"], capture_output=True, text=True)
    if r.returncode:
        for f, txt in antes.items():
            open(P.path(f), "w", encoding="utf-8").write(txt)
        raise RuntimeError("não consegui cortar o vídeo: " + (r.stderr or r.stdout)[-400:])

    # palavras (e tudo que aponta pra elas pelo índice)
    WJ = P.path("transcricao", "aroll.words.json")
    W = json.load(open(WJ, encoding="utf-8"))
    sincronizado = any("s0" in w for w in W)
    fora = fora_de(W)
    mp = mapa_indices(len(W), fora)
    txt_pal = [w.get("w", "") for w in W]
    Wn, feitos = [], set()
    for k, w in enumerate(W):
        if k in fora:
            continue
        w = dict(w)
        fim0, ini0 = w.get("e"), w.get("s")
        for c in ("s", "e", "s0"):
            if c in w:
                w[c] = m(w[c])
        for t_, fim_ in esticar:            # a palavra que o corte tinha comido fica com o fim de volta
            if fim0 is not None and abs(fim0 - t_) < 0.03:
                w["e"] = round(fim_, 3)
        for ab in abrir:
            _fim_no_ponto(w, "s", "e", ab["tc"], ab["tc"] + ab["n"])
        for t_, ini_ in comecar:            # e a que tinha perdido o começo começa no ponto do corte (só a 1ª
            if ini0 is not None and abs(ini0 - t_) < 0.03 and t_ not in feitos:   # palavra que caía ali)
                w["s"] = round(ini_, 3)
                feitos.add(t_)
        Wn.append(w)
    json.dump(Wn, open(WJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    E = P.edicao()
    if E.get("legendas"):
        E["legendas"], mL = mapear_legendas(E["legendas"], mp, txt_pal)
        if E.get("legendas_negativo"):
            E["legendas_negativo"] = sorted({mL[k] for k in E["legendas_negativo"] if mL.get(k) is not None})
        if isinstance(E.get("legenda_posicao"), dict):
            E["legenda_posicao"] = {str(mL[int(k)]): v for k, v in E["legenda_posicao"].items() if mL.get(int(k)) is not None}
    if E.get("palavras_chave"):
        E["palavras_chave"] = mapear_palavras_chave(E["palavras_chave"], mp, txt_pal)
    if isinstance(E.get("legendas_compostas_antes"), dict):
        novo = {}
        for k, v in E["legendas_compostas_antes"].items():
            i, j = (int(x) for x in k.split("-"))
            f = [mp[x] for x in range(i, j + 1) if mp.get(x) is not None]
            if f:
                novo[f"{f[0]}-{f[-1]}"] = v
        E["legendas_compostas_antes"] = novo
    if E.get("legendas_tempo"):         # tempo puxado no Ajuste fino: preso às palavras
        lt = []
        for x in E["legendas_tempo"]:
            f = [mp[k] for k in range(x["i"], x["j"] + 1) if mp.get(k) is not None]
            if f:
                lt.append({"i": f[0], "j": f[-1], "de": m(x["de"]), "ate": m(x["ate"])})
        E["legendas_tempo"] = lt
    if E.get("legendas_texto"):
        import hashlib
        E["legendas_texto"] = hashlib.sha1("\n".join(w["w"] for w in Wn).encode("utf-8")).hexdigest()[:12]

    # tempos
    def tempos(x):
        if isinstance(x, dict):
            for c in ("de", "ate", "t"):
                if isinstance(x.get(c), (int, float)):
                    x[c] = m(x[c])
    for chave in ("gancho", "titulo", "final_preto"):
        tempos(E.get(chave))
    for lista in ("trechos",) + CAMPOS_INTEIROS:
        for l_ in _listas(E.get(lista)):
            for x in l_:
                tempos(x)
            l_[:] = [x for x in l_ if not (isinstance(x, dict) and "de" in x and "ate" in x and x["ate"] - x["de"] < 0.03)]
    if isinstance(E.get("zoom"), dict) and isinstance(E["zoom"].get("trechos"), list):
        E["zoom"]["trechos"] = [[m(a), m(b)] for a, b in E["zoom"]["trechos"] if m(b) - m(a) >= 0.03]
    if isinstance(E.get("midias_fixas"), dict):      # trocas do storyboard do narrado, pelo começo do quadro
        E["midias_fixas"] = {str(m(float(k))): v for k, v in E["midias_fixas"].items()}
    if isinstance(E.get("unioes"), dict):            # momentos unidos na aba Mídias (2026-11-18: faltava no tirar —
        for u in E["unioes"].values():               # com os tempos velhos o aplicar_midias desfazia no lugar errado)
            tempos(u)
            for x in u.get("antes") or []:
                tempos(x)
    for ab in abrir:        # insert: o que atravessava o ponto fica dos dois lados, e o espaço é dele
        tc, te = ab["tc"], ab["tc"] + ab["n"]
        for x in [E.get("gancho"), E.get("titulo")] + list(E.get("legendas_tempo") or []) + \
                 [y for u in (E.get("unioes") or {}).values() for y in [u] + list(u.get("antes") or [])]:
            _fim_no_ponto(x, "de", "ate", tc, te)
        for l_ in [E.get("trechos"), (E.get("zoom") or {}).get("trechos")] + [y for c in CAMPOS_INTEIROS for y in _listas(E.get(c))]:
            if not isinstance(l_, list):
                continue
            novos = []
            for x in l_:
                _fim_no_ponto(x, "de", "ate", tc, te) if isinstance(x, dict) else _fim_no_ponto(x, 0, 1, tc, te)
                de_, ate_ = (x.get("de"), x.get("ate")) if isinstance(x, dict) else (x[0], x[1]) if isinstance(x, list) else (None, None)
                if not isinstance(de_, (int, float)) or not isinstance(ate_, (int, float)) or not (de_ < te and ate_ > tc):
                    novos.append(x)
                    continue
                for a_, b_ in ((de_, min(ate_, tc)), (max(de_, te), ate_)):
                    if b_ - a_ >= 0.03:
                        y = json.loads(json.dumps(x))
                        if isinstance(y, dict):
                            y["de"], y["ate"] = round(a_, 3), round(b_, 3)
                        else:
                            y[0], y[1] = round(a_, 3), round(b_, 3)
                        novos.append(y)
            l_[:] = novos
        if ab.get("trecho") and isinstance(E.get("trechos"), list):
            E["trechos"] = sorted(E["trechos"] + [ab["trecho"]], key=lambda t: t["de"])
        if ab.get("card"):
            E["cards"] = sorted((E.get("cards") or []) + [ab["card"]], key=lambda c: c["de"])
    novo_dur = round(_dur(P.path("composicao", "assets", "aroll.mp4")), 3)
    E["duracao"] = novo_dur
    if E.get("trechos"):
        E["trechos"][-1]["ate"] = novo_dur
        for a_, b_ in zip(E["trechos"], E["trechos"][1:]):       # sem buraco entre trechos
            b_["de"] = a_["ate"]
    json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    if os.path.exists(P.path("midias.json")):
        D = json.load(open(P.path("midias.json"), encoding="utf-8")); _D0 = __import__("copy").deepcopy(D)
        for L in D.get("lugares", []):
            for c in ("de", "ate", "parte_de", "parte_ate", "de0", "ate0"):   # de0/ate0: momentos unidos (2026-11-23)
                if isinstance(L.get(c), (int, float)):
                    L[c] = m(L[c])
            for ab in abrir:
                if L.get("id") == ab["id"]:
                    L["de"], L["ate"] = ab["tc"], round(ab["tc"] + ab["n"], 3)
                else:       # o momento que terminava no ponto continua terminando nele
                    for a_, b_ in (("de", "ate"), ("de0", "ate0"), ("parte_de", "parte_ate")):
                        _fim_no_ponto(L, a_, b_, ab["tc"], ab["tc"] + ab["n"])
        if D.get("duracao"):
            D["duracao"] = novo_dur
        __import__("midias_arquivo").salvar_juntando(P.path("midias.json"), _D0, D)

    for nome in ("cache/rosto.json", "cache/rosto_rapido.json"):
        if os.path.exists(P.path(nome)):
            R = json.load(open(P.path(nome), encoding="utf-8"))
            R["rostos"] = [[m(f[0])] + list(f[1:]) for f in R.get("rostos", []) if not any(a < f[0] < b for a, b in tirados)]
            json.dump(R, open(P.path(nome), "w", encoding="utf-8"))
    # o recorte dela é refeito só nos momentos que precisam (montar_layouts.recorte_trecho)
    for f in ("cache/subject.webm", "cache/subject_todos.webm"):
        if os.path.exists(P.path(f)):
            os.remove(P.path(f))
    if os.path.exists(P.path("painel.json")):       # os comentários do preview (no tempo do vídeo) andam junto (2026-11-24)
        import json_seguro
        with json_seguro.editar(P.path("painel.json")) as pn:
            for n_ in (pn.get("preview") or {}).get("notas") or []:
                if isinstance(n_, dict) and isinstance(n_.get("t"), (int, float)):
                    n_["t"] = round(m(n_["t"]), 1)
    # antes do 1º ponto que mudou o vídeo cortado é o mesmo: os recortes de lá ficam
    _pontos = [a for a, b in tirados] + [t_ for t_, _ in esticar] + [min(t_, x_) for t_, x_ in comecar] + [ab["tc"] for ab in abrir]
    manter_recortes(P, min(_pontos) if _pontos else 0.0)
    if sincronizado:
        subprocess.run(PY + [os.path.join(AQUI, "sincronizar.py"), P.dir], capture_output=True, text=True)
    return round(sum(b - a for a, b in tirados), 3) if tirados else -(len(esticar) + len(comecar))


# ------------------------------------------------------------------ insert ("só a mídia", Amanda 2026-11-24)
def _midia_do_inserto(P, L):
    """img/<arquivo> da mídia escolhida no momento (copiada pra composicao/assets/img), ou None se ainda não baixou."""
    from config import RAIZ
    ops = L.get("opcoes") or []
    o = ops[L["escolha"]] if isinstance(L.get("escolha"), int) and 0 <= L["escolha"] < len(ops) else {}
    a = o.get("arquivo") or o.get("local") or ""
    dst = P.path("composicao", "assets", "img", os.path.basename(a)) if a else ""
    if a and not os.path.exists(dst):
        src = os.path.join(RAIZ, a) if not a.startswith("img/") else P.path("composicao", "assets", a)
        if not os.path.exists(src):
            return None
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    return "img/" + os.path.basename(a) if a else None


def insertos_pendentes(P):
    """[(id, o que falta)]: os momentos "só a mídia" escolhidos que ainda não estão no vídeo, ou que saíram/mudaram."""
    D = json.load(open(P.path("midias.json"), encoding="utf-8")) if os.path.exists(P.path("midias.json")) else {}
    quer = {L["id"]: L for L in D.get("lugares") or [] if L.get("so_midia") and L.get("escolha") is not None and not L.get("oculto_por")}
    tem = {x["id"]: x for x in P.p.get("insertos") or []}
    out = [(i, "sair") for i in tem if i not in quer or abs(tem[i]["dur"] - float(quer[i].get("dur") or 3)) > 0.01]
    return out + [(i, "entrar") for i in quer if i not in tem or (i, "sair") in out]


def inserir(P):
    """põe no vídeo (e tira) os momentos "só a mídia" da aba Mídias: só a diferença, nunca duas vezes. Cada um tira o
    vídeo dela de cena por N s logo depois do ponto (cortes.py: um pedaço preto e mudo) e leva tudo depois junto pela
    mesma conta do tirar e do devolver (_refazer). Devolve [o que fez ou o que faltou]."""
    from config import Projeto
    pend = insertos_pendentes(P)
    sb = (json.load(open(P.path("painel.json"), encoding="utf-8")).get("storyboard") or {}) if pend and os.path.exists(P.path("painel.json")) else {}
    if any(sb.get(k) for k in ("zooms", "sons", "trocas", "unir", "separar")):
        raise RuntimeError("o storyboard tem escolhas dela ainda não aplicadas (zoom, som, troca ou união, pelo número do quadro): "
                           "rodar o storyboard.py antes, senão elas cairiam no quadro errado")
    feitos = []
    for i, oq in pend:
        P = Projeto(P.dir)
        tl = json.load(open(P.path("timeline.json"), encoding="utf-8"))
        cj = json.load(open(P.path("cortes.json"), encoding="utf-8"))
        antes = {f: open(P.path(f), encoding="utf-8").read() for f in ("cortes.json", "timeline.json", "projeto.json")}
        pj = json.loads(antes["projeto.json"])
        if oq == "sair":
            x = next(x for x in tl.get("insertos") or [] if x["id"] == i)
            pj["insertos"] = [y for y in pj["insertos"] if y["id"] != i]
            if not pj["insertos"]:
                pj.pop("insertos")       # sem insert, o projeto fica como era
            json.dump(pj, open(P.path("projeto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            P.p = pj
            _refazer(P, cj, antes, lambda t, x=x: remapear(t, [(x["de"], x["ate"])]), lambda W: set(), [(x["de"], x["ate"])])
            feitos.append(f"{i}: saiu do vídeo")
            continue
        L = next(L for L in json.load(open(P.path("midias.json"), encoding="utf-8"))["lugares"] if L["id"] == i)
        arq = _midia_do_inserto(P, L)
        if not arq:
            feitos.append(f"{i}: falta baixar a mídia escolhida")
            continue
        tc, n = round(L["de"], 3), round(min(10.0, max(1.0, float(L.get("dur") or 3))), 2)
        pj.setdefault("insertos", []).append({"id": i, "t": round(_para_bruto(tc, tl), 3), "dur": n})
        json.dump(pj, open(P.path("projeto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        P.p = pj
        ab = {"id": i, "tc": tc, "n": n}
        if P.S.get("layouts"):
            ab["trecho"] = {"de": tc, "ate": round(tc + n, 3), "layout": "L01", "midias": {"midia_tela_cheia": {"arquivo": arq, "lugar": i}}}
        else:
            ab["card"] = {"de": tc, "ate": round(tc + n, 3), "tipo": "card", "arquivo": arq, "jeito": "L01"}
        _refazer(P, cj, antes, lambda t, tc=tc, n=n: round(t + n, 3) if t >= tc - 1e-3 else t, lambda W: set(), [], abrir=[ab])
        feitos.append(f"{i}: entrou no vídeo ({n:g} s)")
    return feitos


if __name__ == "__main__":
    from config import Projeto
    P = Projeto(sys.argv[1])
    if sys.argv[2] == "trechos":
        print(json.dumps(trechos(P)))
    elif sys.argv[2] == "tirar":
        print(tirar(P, [tuple(map(float, x.split(":"))) for x in sys.argv[3:]]))
    elif sys.argv[2] == "devolver":     # devolver <t>:<segundos do bruto> …
        print(devolver(P, [tuple(map(float, x.split(":"))) for x in sys.argv[3:]]))
    elif sys.argv[2] == "devolver_inicio":     # devolver_inicio <t>:<segundos do bruto> …
        print(devolver_inicio(P, [tuple(map(float, x.split(":"))) for x in sys.argv[3:]]))
    elif sys.argv[2] == "inserir":     # inserir: os momentos "só a mídia" da aba Mídias entram (ou saem) do vídeo
        import trava
        with trava.segurar(P.dir, "inserir"):
            try:
                print("\n".join(inserir(P)) or "nada a mudar")
            except RuntimeError as e:
                sys.exit("PARADO: " + str(e))
    elif sys.argv[2] == "mover":       # mover <de> <ate> <para>
        mover(P, *map(float, sys.argv[3:6]))
        print("ordem nova gravada e tudo ajustado")
