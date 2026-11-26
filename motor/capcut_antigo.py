"""Projeto do CapCut nos padrões sem layouts (amanda, topo-livre — montados pelo gerar.py), Amanda 2026-11-12.

O gerar.py desses padrões deixa o navegador quebrar e medir os textos (CSS). Aqui o motor refaz as mesmas contas em
Python, com a fonte do vídeo, e grava no formato que o motor/capcut.py lê:
  cache/capcut_camadas.json  {trechos: [{de, camadas: [pessoa com o zoom]}], extras: [{de, ate, camada}], video_base, avisos}
  cache/capcut_textos.json   {fonte, textos: [{tipo: "legenda", de, ate, palavras: [{txt, x, y, w, h, px, oy, cor}], fonte?}]}
(nomes próprios: nada do storyboard, da conferência ou do Ajuste fino lê estes arquivos). Só são feitos quando ela clica
em "Baixar projeto pro CapCut" (Amanda, 2026-11-22: "tudo que seja relacionado ao Capcut seja montado apenas caso o
usuário clicar"): o motor/capcut.py remonta com VE_CAPCUT=1 e o gerar.py chama o `exportar`. Em toda montagem sai só o
lugar de cada cartão (`gravar_cartoes` -> cache/cartoes.json), que o Ajuste fino e a prévia da aba Mídias usam.

O que entra: o seu vídeo com o zoom de cada corte; as legendas, o título (e o subtítulo), as palavras-chave, cada uma no
lugar e no tamanho do Studio; os cards, a colagem do título, as imagens da caixa do topo e os cartões de frase (fundo como
imagem, o texto como texto do CapCut, na fonte dos cartões); a logo (escura e clara). Vão juntos no seu vídeo, numa camada
só: o fundo mesclado e o texto atrás de você (precisam de você recortada por cima).
"""
import json, os, re

import cv2
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
LIG = re.compile(r"(?i)^(pra|para|de|do|da|dos|das|que|e|o|a|os|as|um|uma|no|na|nos|nas|com|em|por|se|eu|the|to|of|and|in)$")


# ---------------------------------------------------------------- medidas de texto (as mesmas contas do CSS)
def em(v, px):
    """'-0.01em' / '0' / -0.02 -> px"""
    if isinstance(v, (int, float)):
        return float(v) * px
    v = str(v or "0").strip()
    return float(v[:-2]) * px if v.endswith("em") else (float(v[:-2]) if v.endswith("px") else float(v or 0) * px)


def pct(v, base):
    v = str(v).strip()
    return float(v[:-1]) / 100 * base if v.endswith("%") else float(v)


_ESTATICAS = {}
PASTA_FONTES = None      # cache/fontes do vídeo (exportar() define)


def estatica(arq, peso):
    """fonte variável (TikTok Sans: todos os pesos num arquivo) -> um arquivo só com o peso usado: o CapCut usa o peso de
    fábrica do arquivo (300, fininho) e não deixa escolher. O nome da família leva o peso, pra o CapCut não confundir."""
    if not peso or (arq, peso) in _ESTATICAS:
        return _ESTATICAS.get((arq, peso), arq)
    from fontTools.ttLib import TTFont
    t = TTFont(arq)
    if "fvar" not in t:
        _ESTATICAS[(arq, peso)] = arq
        return arq
    from fontTools.varLib import instancer
    eixos = {a.axisTag: a.defaultValue for a in t["fvar"].axes}
    eixos["wght"] = float(peso)
    if "opsz" in eixos:          # o navegador usa o tamanho óptico pelo tamanho da letra; os textos aqui são grandes
        eixos["opsz"] = max(a.maxValue for a in t["fvar"].axes if a.axisTag == "opsz")
    st = instancer.instantiateVariableFont(t, eixos)
    nome = t["name"].getDebugName(1) or os.path.splitext(os.path.basename(arq))[0]
    for rec in st["name"].names:
        if rec.nameID in (1, 4, 16):
            rec.string = f"{nome} {int(peso)}"
        elif rec.nameID == 6:
            rec.string = f"{nome.replace(' ', '')}-{int(peso)}"
    os.makedirs(PASTA_FONTES, exist_ok=True)
    out = os.path.join(PASTA_FONTES, f"{os.path.splitext(os.path.basename(arq))[0]}-{int(peso)}.ttf")
    st.save(out)
    _ESTATICAS[(arq, peso)] = out
    return out


INCLINAR = None      # (arquivo da fonte do vídeo, Projeto) quando cada grossura tem o seu arquivo (Escolhas, 2026-11-16)


def fonte(arq, px, peso=None):
    if INCLINAR and arq == INCLINAR[0]:
        a = INCLINAR[1].fonte_peso(peso)        # família de arquivos ou itálico do motor: o arquivo daquele peso
    else:
        a = estatica(arq, peso) if PASTA_FONTES else arq
    f = ImageFont.truetype(a, max(1, round(px)))
    f.arq = a
    return f


def larg(f, s, esp):
    return f.getlength(s) + esp * len(s)       # o CSS põe o espaçamento depois de cada letra


def quebrar(palavras, f, esp, largura, equilibrar=False, prender=False):
    """linhas como o navegador quebra (largura máxima); prender = conectivo fica com a palavra seguinte (&nbsp;);
    equilibrar = text-wrap: balance (mesmo número de linhas, larguras parecidas)."""
    grupos = []
    for w in palavras:
        if prender and grupos and LIG.match(grupos[-1][-1]):
            grupos[-1].append(w)
        else:
            grupos.append([w])
    grupos = [" ".join(g) for g in grupos]

    def guloso(lim):
        ls = []
        for g in grupos:
            if ls and larg(f, ls[-1] + " " + g, esp) <= lim:
                ls[-1] += " " + g
            else:
                ls.append(g)
        return ls
    ls = guloso(largura)
    if equilibrar and len(ls) > 1:
        lo, hi = max(larg(f, g, esp) for g in grupos), largura
        for _ in range(20):
            m = (lo + hi) / 2
            if len(guloso(m)) <= len(ls):
                hi = m
            else:
                lo = m
        ls = guloso(hi)
    return ls


def palavras_da_linha(linha, f, px, esp, cx, oy, cor, h, alinhar="centro", x_esq=None):
    w = larg(f, linha, esp)
    x = cx - w / 2 if alinhar == "centro" else x_esq
    out = []
    for i, pal in enumerate(linha.split(" ")):
        out.append({"_f": getattr(f, "arq", None), "txt": pal, "x": round(x, 1), "y": round(oy, 1), "w": round(larg(f, pal, esp), 1), "h": round(h, 1),
                    "px": round(px, 1), "oy": round(oy, 1), "cor": cor})
        x += larg(f, pal + " ", esp)
    return out


def bloco(linhas, f, px, lh, esp, cx, topo, cor, alinhar="centro", x_esq=None):
    """linhas de um bloco de texto com line-height lh (× px), começando em topo -> palavras com o lugar de cada uma.
    No CSS a altura da letra (subida + descida da fonte) fica no meio da linha."""
    sobe, desce = f.getmetrics()
    out = []
    for i, ln in enumerate(linhas):
        oy = topo + i * lh * px + (lh * px - (sobe + desce)) / 2
        out += palavras_da_linha(ln, f, px, esp, cx, oy, cor, sobe + desce, alinhar, x_esq)
    return out


def tinta(f, s):
    """subida da tinta (acima da linha de base) e descida, como o actualBoundingBox do navegador"""
    b = f.getbbox(s, anchor="ls")
    return -b[1], b[3]


# ---------------------------------------------------------------- imagens (caixa, corte de "cover")
def corte_cover(arq, bw, bh, pos_v=0.5):
    im = cv2.imread(arq)
    if im is None:
        return [0, 0, 1, 1]
    ih, iw = im.shape[:2]
    if iw / ih > bw / bh:          # mais larga que o quadro: fica a altura inteira e corta os lados
        f = (bw / bh) * ih / iw      # fração da largura que aparece
        return [round((1 - f) / 2, 5), 0, round((1 + f) / 2, 5), 1]
    f = (bh / bw) * iw / ih          # mais alta: fica a largura inteira, corta em cima e embaixo
    return [0, round((1 - f) * pos_v, 5), 1, round((1 - f) * pos_v + f, 5)]


def midia(arquivo, caixa, corte=(0, 0, 1, 1), raio=0, sombra=False, alpha=1.0, entra=None):
    return {"tipo": "midia", "arquivo": arquivo, "inicio": 0, "video": arquivo.lower().endswith((".mp4", ".mov", ".webm")),
            "caixa": [round(v) for v in caixa], "corte": list(corte), "raio": round(raio), "moldura": 0, "sombra": bool(sombra),
            "inclinacao": 0, "zoom_lento": None, "entra": entra, "alpha": alpha}


# ---------------------------------------------------------------- o lugar dos cartões
def cartoes(P, c):
    """o lugar de cada cartão (foto, print, notícia) na tela, como o gerar.py desenha: sem fonte nenhuma (rápido)."""
    import regras
    CARD, out = c["S"]["cards"], []
    for n, ((a, b, cd), (_, _, _, ct, ch)) in enumerate(zip(c["cards"], c["card_pos"])):
        arq = os.path.join(P.assets, cd["arquivo"])
        if cd["tipo"] == "noticia":
            im = cv2.imread(arq)
            ih, iw = im.shape[:2] if im is not None else (1, 1)
            bw = min(CARD["largura"] * W, ch * H * iw / ih)
            bh, corte, raio = bw * ih / iw, (0, 0, 1, 1), CARD.get("raio_noticia_px", 0)
        else:
            bw = (CARD["largura_pequeno"] if cd["tipo"] == "card-pequeno" else CARD["largura"]) * W
            bh, raio = ch * H, CARD.get("raio_px", 0)
            im = cv2.imread(arq)
            if im is not None:      # foto com formato muito diferente entra inteira (o gerar.py faz igual)
                bw, bh = regras.caixa_card(im.shape[1], im.shape[0], bw, bh)
            corte = corte_cover(arq, bw, bh)
        ant = c["cards"][n - 1][1] if n else -1
        ent = CARD.get("entrada", {}).get("duracao", 0)
        out.append({"de": a, "ate": b, "camada": midia(cd["arquivo"], ((W - bw) / 2, ct * H, bw, bh), corte, raio,
                                                          str(CARD.get("sombra", "none")) != "none",
                                                          entra=[0, ent, 0] if ent and abs(ant - a) > 0.05 else None)})
    return out


def gravar_cartoes(P, c):
    """toda montagem: cache/cartoes.json (o Ajuste fino arrasta a foto e a aba Mídias desenha o cartão por ele)."""
    json.dump({"cartoes": cartoes(P, c)}, open(P.path("cache", "cartoes.json"), "w", encoding="utf-8"), ensure_ascii=False)


# ---------------------------------------------------------------- exportar
def exportar(P, c):
    global PASTA_FONTES, INCLINAR
    PASTA_FONTES = P.path("cache", "fontes")
    INCLINAR = (c["FONTE"], P) if getattr(P, "por_peso", False) else None
    D, E, S, M = c["D"], c["E"], c["S"], c["M"]
    TELA, CORES, ZOOM = c["TELA"], c["CORES"], c["ZOOM"]
    FONTE = c["FONTE"]
    peso_base = S["fonte"].get("peso")      # a grossura das Escolhas já está no S (config.Projeto); vale também pra fonte da marca
    CAP, TIT, KW, CARD = S["legenda"], S["titulo"], S["palavras_chave"], S["cards"]
    cxs = (TELA["seguro_esquerda"] + TELA["seguro_direita"]) / 2 * W       # centro entre as margens seguras
    seg_w = (TELA["seguro_direita"] - TELA["seguro_esquerda"]) * W
    import regras

    def area(y_fim):
        """centro e largura da área do texto pra um bloco que termina em y_fim (fração da altura): acima do coração do
        Reels, até a margem simétrica da esquerda (regras.direita_texto; o gerar.py faz igual)"""
        d = regras.direita_texto(TELA, y_fim)
        return (TELA["seguro_esquerda"] + d) / 2 * W, (d - TELA["seguro_esquerda"]) * W
    textos, extras, avisos = [], [], []
    mmss = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"

    # ---- o seu vídeo: um trecho por mudança de zoom (o zoom do corte do padrão, parado)
    zs = float(ZOOM.get("escala", 1))
    ox, oy_ = [float(v.rstrip("%")) / 100 for v in str(ZOOM.get("origem", "50% 50%")).split()[:2]]
    jan_zoom = [round(ox - ox / zs, 5), round(oy_ - oy_ / zs, 5), round(1 / zs, 5)] if zs > 1.0001 else [0, 0, 1]
    marcas = sorted({0.0, D} | {float(x) for a, b in ZOOM.get("trechos", []) for x in (a, b) if 0 <= x <= D})
    trechos = []
    for a, b in zip(marcas, marcas[1:]):
        if b - a < 1e-3:
            continue
        z = any(z0 <= a < z1 for z0, z1 in ZOOM.get("trechos", []))
        j = jan_zoom if z else [0, 0, 1]
        trechos.append({"de": round(a, 3), "camadas": [{"tipo": "pessoa", "janela_ini": j, "janela_fim": j, "pb": False}]})
    for c_ in E.get("cards") or []:   # "Com o som do vídeo" (2026-11-18): nos estilos de cartões o som não vai pro CapCut
        if isinstance(c_, dict) and c_.get("som"):
            avisos.append(f"{mmss(c_['de'])}: o som do vídeo desse momento não foi pro CapCut (o vídeo entrou mudo)")
    if E.get("topo_mesclado") or E.get("texto_atras"):
        avisos.append("o fundo com imagem no alto e o texto atrás de você vieram juntos com o seu vídeo, numa camada só "
                      "(eles precisam de você recortada por cima)")

    # ---- legendas
    for n, ((a, b, (txt, neg), up, low), top) in enumerate(zip(c["caps"], c["CAP_TOPO"])):
        px = CAP["tamanho_px"]
        cxs, seg_w = area(top + CAP["altura"])
        f = fonte(FONTE, px, CAP.get("peso", peso_base))
        esp = em(CAP.get("espacamento"), px)
        largura = min(pct(CAP.get("largura", "100%"), W), seg_w)
        linhas = quebrar(txt.split(), f, esp, largura, CAP.get("equilibrar_linhas"), CAP.get("prender_ligacao"))
        lh = CAP["entrelinha"]
        centro = (top + CAP["altura"] / 2) * H
        textos.append({"tipo": "legenda", "de": round(a, 3), "ate": round(b, 3),
                       "palavras": bloco(linhas, f, px, lh, esp, cxs, centro - len(linhas) * lh * px / 2, CORES["texto"])})
        if neg:
            avisos.append(f"{mmss(a)}: o efeito negativo da legenda não vai pro CapCut (ela ficou na cor normal)")

    # ---- título do começo
    T = c["T"]
    COL = TIT.get("colagem")
    if T and COL and (T.get("colagem") or TIT.get("largura_alvo")):      # = gerar.py (2026-11-19)
        cw = COL["largura"]
        gap = (1 - COL["quantidade"] * cw) / (COL["quantidade"] + 1)
        for i, im in enumerate(T.get("colagem") or []):
            bx, by, bw, bh = (gap + i * (cw + gap)) * W, COL["topo"] * H, cw * W, COL["altura"] * H
            extras.append({"de": T["de"], "ate": T["ate"], "camada": midia(im, (bx, by, bw, bh),
                                                                           corte_cover(os.path.join(P.assets, im), bw, bh))})
        texto, MAXL = " ".join(T["linhas"]), TIT.get("caracteres_por_linha", 99)
        if TIT.get("maiusculas") and not getattr(P, "caixa", None):     # = gerar.py
            texto = texto.upper()
        from config import largura_texto_fn as _ltf      # as mesmas linhas do gerar.py (regras.linhas_titulo)
        lt = regras.linhas_titulo(texto, _ltf(FONTE, TIT.get("peso"), TIT.get("largura_fonte"), TIT.get("altura_letras", 0.047) * H),
                                  regras.largura_titulo_centrado(TELA, TIT["largura_alvo"], TIT["topo_letras"] + 3 * TIT.get("altura_letras", 0.047) * TIT.get("entrelinha_letras", 1.28)) * W,
                                  TIT.get("uma_linha_min", 0), MAXL)      # = gerar.py e a prévia
        if TIT.get("largura_fonte"):
            avisos.append(f"{mmss(T['de'])}: no CapCut o título do começo sai com a letra na largura normal (no vídeo ela é mais larga)")
        f100 = fonte(FONTE, 100, TIT.get("peso", peso_base))
        cap100 = tinta(f100, "H")[0]
        fs = 100 * TIT.get("altura_letras", 0.047) * H / cap100
        esp_r = TIT.get("espacamento", "0")
        f = fonte(FONTE, fs, TIT.get("peso", peso_base))
        mais = max(larg(f, l, em(esp_r, fs)) for l in lt)
        _alvo = regras.largura_titulo_centrado(TELA, TIT["largura_alvo"], TIT.get("topo_letras", TIT.get("posicao", .27))
                                               + len(lt) * TIT.get("altura_letras", 0.047) * TIT.get("entrelinha_letras", 1.28))
        if mais > _alvo * W:
            fs *= _alvo * W / mais
            f = fonte(FONTE, fs, TIT.get("peso", peso_base))
        passo = tinta(f, "H")[0] * TIT.get("entrelinha_letras", 1.28)
        sobe, desce = f.getmetrics()
        pals, fim = [], 0
        for i, l in enumerate(lt):
            ia, idsc = tinta(f, l)
            ink = TIT["topo_letras"] * H + i * passo
            pals += palavras_da_linha(l, f, fs, em(esp_r, fs), W / 2, ink - (sobe - ia), CORES["texto"], sobe + desce)
            fim = ink + ia
        textos.append({"tipo": "legenda", "de": T["de"], "ate": T["ate"], "palavras": pals})
        if T.get("subtitulo"):
            fsu = fonte(FONTE, 100, TIT.get("subtitulo_peso"))
            if TIT.get("subtitulo_referencia"):      # tamanho fixo, só diminui se não couber (Amanda, 2026-11-19)
                ps = 100 * TIT["subtitulo_largura"] * W / max(1, larg(fsu, TIT["subtitulo_referencia"], 0))
                ps = min(ps, ps * _alvo * W / max(1, larg(fonte(FONTE, ps, TIT.get("subtitulo_peso")), T["subtitulo"], 0)))
            else:
                ps = 100 * TIT["subtitulo_largura"] * W / max(1, larg(fsu, T["subtitulo"], 0))
            fsu = fonte(FONTE, ps, TIT.get("subtitulo_peso"))
            s2, d2 = fsu.getmetrics()
            ia, _ = tinta(fsu, T["subtitulo"])
            textos.append({"tipo": "legenda", "de": T["de"], "ate": T["ate"], "palavras": palavras_da_linha(
                T["subtitulo"], fsu, ps, 0, W / 2, fim + TIT["subtitulo_folga"] * H - (s2 - ia), CORES["texto"], s2 + d2)})
    elif T:
        px = TIT["tamanho_px"]
        f = fonte(FONTE, px, TIT.get("peso", peso_base))
        esp = em(TIT.get("espacamento"), px)
        cxs, seg_w = area((c["TT_TOPO"] or TIT["posicao"]) + TIT["altura"])
        larg_b = min(0.9 * W, seg_w)
        linhas = [x for l in T["linhas"] for x in quebrar(l.split(), f, esp, larg_b)]
        topo = (c["TT_TOPO"] or TIT["posicao"]) * H
        pals = bloco(linhas, f, px, TIT["entrelinha"], esp, cxs, topo, CORES["texto"])
        if T.get("subtitulo"):
            psu = TIT.get("subtitulo_px", 34)
            fsu = fonte(FONTE, psu, peso_base)
            pals += bloco([T["subtitulo"]], fsu, psu, 1.2, 0, cxs, topo + len(linhas) * TIT["entrelinha"] * px + 10,
                          CORES["texto"])
        textos.append({"tipo": "legenda", "de": T["de"], "ate": T["ate"], "palavras": pals})

    # ---- palavras-chave: cada palavra entra quando é falada (como no Studio), no lugar dela no bloco
    Wd = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
    for (a, b, k), kt in zip(c["kws"], c["KW_TOPO"]):
        linhas, visto_principal = [], False      # (palavras, tempos, principal?, antes_da_principal?)
        for texto, papel, ids in k["partes"]:
            toks = texto.split()
            principal = papel == "principal"
            tempos = [Wd[i]["s"] for i in (ids if len(ids) == len(toks) else [ids[0]] * len(toks))]
            if principal and len(texto) > KW["empilhar_acima_de_caracteres"]:
                linhas += [([t_], [tt], True, False) for t_, tt in zip(toks, tempos)]
            else:
                linhas.append((toks, tempos, principal, not visto_principal and not principal))
            visto_principal = visto_principal or principal
        f100 = fonte(FONTE, 100, peso_base)
        mais = max([larg(f100, " ".join(t_), em(KW["espacamento_principal"], 100)) for t_, _, p_, _ in linhas if p_] or [1])
        tam = max(KW["principal_min_px"], min(KW["principal_max_px"], int(100 * KW["largura_alvo_px"] / mais)))
        folga, empurra = round(tam * KW["folga"]), round(tam * 0.02)
        med = []        # (linha, fonte, px, espaçamento, largura)
        for toks, tempos, p_, antes in linhas:
            px = tam if p_ else KW["pequena_px"]
            f = fonte(FONTE, px, peso_base)
            esp = em(KW["espacamento_principal"] if p_ else KW["espacamento_pequena"], px)
            med.append((" ".join(toks), f, px, esp, larg(f, " ".join(toks), esp)))
        prin = [m for m, l in zip(med, linhas) if l[2]] or med
        cxs, seg_w = area(kt + sum(KW["altura_linha_principal"] if l[2] else KW["altura_linha_pequena"] for l in linhas))
        bloco_l = max(m[4] for m in prin)
        esq = cxs - bloco_l / 2
        y = kt * H
        for i, ((toks, tempos, p_, antes), (txt, f, px, esp, w)) in enumerate(zip(linhas, med)):
            # lugar na horizontal (anchor() do gerar.py): a principal no meio; a pequena de antes encosta na esquerda da 1ª
            # principal; a de depois encosta na direita da última (ou na esquerda, se for mais larga que ela)
            if p_:
                x0 = cxs - w / 2
            elif antes:
                x0 = esq + (bloco_l - prin[0][4]) / 2 + empurra
            elif w > prin[-1][4]:
                x0 = esq + (bloco_l - prin[-1][4]) / 2 + empurra
            else:
                x0 = esq + (bloco_l + prin[-1][4]) / 2 - empurra - w
            sobe, desce = f.getmetrics()
            ia, idsc = tinta(f, txt)
            if i:
                y += folga
            if p_ and i and linhas[i - 1][3]:
                # o "dente" do gerar.py (tighten): a pequena de antes cabe em cima das letras baixas do começo da principal
                # ("um" em cima do "v" de "vilão"): a principal sobe até a altura dessas letras
                xa = tinta(f, "x")[0]
                run = ""
                for ch in txt:
                    if tinta(f, ch)[0] > xa * 1.06:
                        break
                    run += ch
                if run and med[i - 1][4] <= larg(f, run, 0) * 0.98:
                    y -= ia - tinta(f, run)[0]
            pals = palavras_da_linha(txt, f, px, esp, 0, y - (sobe - ia), CORES["destaque"], sobe + desce, "esquerda", x0)
            # a linha vai crescendo: até a palavra k aparece de quando ela é falada até a próxima (um texto por pedaço,
            # com os espaços de verdade; palavra solta virava "numlivrode" no CapCut)
            ini = [max(a, tt) for tt in tempos]
            for k_ in range(len(pals)):
                fim_k = ini[k_ + 1] if k_ + 1 < len(pals) else b
                if fim_k - ini[k_] > 0.02:
                    textos.append({"tipo": "legenda", "de": round(ini[k_], 3), "ate": round(fim_k, 3), "palavras": pals[:k_ + 1]})
            y += ia + idsc
        if k.get("efeito") == "negativo":
            avisos.append(f"{mmss(a)}: o efeito negativo da palavra-chave não vai pro CapCut (ela ficou na cor de destaque)")

    # ---- cards (fotos, prints, notícias): a mesma conta do lugar de cada cartão que toda montagem grava
    extras += cartoes(P, c)

    # ---- caixa do topo (topo-livre): imagens e cartões de frase
    CX = S.get("caixa_topo")
    if CX and E.get("caixa_topo"):
        bw = CX["largura"] * W
        bh = bw / CX["proporcao"]
        bx, by = (W - bw) / 2, CX["topo"] * H
        PAL = dict(S["cartoes"]["paleta_neutra"])
        PAL.update(M.get("paleta", {}))
        CT = S["cartoes"]
        FC = S.get("fonte_cartoes") or {}
        f_reg = P.padrao(FC["arquivo"]) if FC.get("arquivo") else FONTE
        f_ita = P.padrao(FC["italico"]) if FC.get("italico") else f_reg
        k = bw / 713.0
        os.makedirs(os.path.join(P.assets, "img"), exist_ok=True)
        for n, it in enumerate(E["caixa_topo"]):
            a, b = it["de"], it["ate"]
            if it["tipo"] == "imagem":
                extras.append({"de": a, "ate": b, "camada": midia(it["arquivo"], (bx, by, bw, bh),
                                                                  corte_cover(os.path.join(P.assets, it["arquivo"]), bw, bh),
                                                                  CX.get("raio_px", 0))})
                continue
            m = it["modelo"]
            fundo = Image.new("RGB", (round(bw), round(bh)), PAL["pedra"] if m == "pedra" else (PAL["papel"] if m not in ("carvao",) else "#2E2B27"))
            if m == "carvao":           # o degradê escuro do Studio
                dr = ImageDraw.Draw(fundo)
                for r in range(int(max(bw, bh) * 1.3), 0, -6):
                    t_ = r / (max(bw, bh) * 1.3)
                    cor = tuple(int(x + (y - x) * t_) for x, y in zip((0x4A, 0x45, 0x40), (0x1E, 0x1C, 0x1A)))
                    dr.ellipse((0.3 * bw - r, 0.2 * bh - r, 0.3 * bw + r, 0.2 * bh + r), fill=cor)
            if m not in ("pedra", "carvao"):   # papel: o traço embaixo do título
                ImageDraw.Draw(fundo).rectangle((44 * k, 36 * k + CT["tamanho_titulo_px"] * k * 0.98 * 2 + 14 * k,
                                                 44 * k + 90 * k, 36 * k + CT["tamanho_titulo_px"] * k * 0.98 * 2 + 17 * k),
                                                fill=PAL["taupe"])
            nome = f"img/capcut-cartao-{n:02d}.png"
            fundo.save(os.path.join(P.assets, nome))
            extras.append({"de": a, "ate": b, "camada": midia(nome, (bx, by, bw, bh), raio=CX.get("raio_px", 0))})
            if m == "pedra":
                px = CT["tamanho_frase_px"] * k
                f = fonte(f_reg, px)
                ls = quebrar(it["texto"].split(), f, 0, 0.74 * bw)
                textos.append({"tipo": "legenda", "de": a, "ate": b, "fonte": f_reg,
                               "palavras": bloco(ls, f, px, 1.04, 0, W / 2, by + (bh - len(ls) * 1.04 * px) / 2, PAL["texto_escuro"])})
            elif m == "carvao":
                px = CT["tamanho_destaque_px"] * k * 0.72
                f = fonte(f_reg, px)
                ls = quebrar(it["texto"].split(), f, 0, 0.84 * bw)
                alto = len(ls) * 0.98 * px + (0.98 * px * 1.4 if it.get("destaque") else 0)
                y0 = by + (bh - alto) / 2
                if it.get("destaque"):
                    fd = fonte(f_ita, px * 1.4)
                    textos.append({"tipo": "legenda", "de": a, "ate": b, "fonte": f_ita,
                                   "palavras": bloco([it["destaque"]], fd, px * 1.4, 0.98, 0, W / 2, y0, PAL["texto_claro"])})
                    y0 += 0.98 * px * 1.4
                textos.append({"tipo": "legenda", "de": a, "ate": b, "fonte": f_reg,
                               "palavras": bloco(ls, f, px, 0.98, 0, W / 2, y0, PAL["texto_claro"])})
            else:
                px = CT["tamanho_titulo_px"] * k
                f = fonte(f_reg, px)
                ls = quebrar(it["titulo"].split(), f, 0, bw - 88 * k)
                pals = []
                for i, l in enumerate(ls):
                    pals += bloco([l], f, px, 0.98, 0, 0, by + 36 * k + i * 0.98 * px, PAL["texto_escuro"],
                                  alinhar="esquerda", x_esq=bx + 44 * k)
                textos.append({"tipo": "legenda", "de": a, "ate": b, "fonte": f_reg, "palavras": pals})
                itens = it.get("itens", [])
                pi = 32 * k
                fi = fonte(f_ita, pi)
                if itens:
                    total = sum(larg(fi, x, 0) for x in itens)
                    vao = (bw - 88 * k - total) / max(1, len(itens) - 1)
                    x = bx + 44 * k
                    for x_txt in itens:
                        textos.append({"tipo": "legenda", "de": a, "ate": b, "fonte": f_ita, "palavras": bloco(
                            [x_txt], fi, pi, 1.2, 0, 0, by + bh - 36 * k - 1.2 * pi, "#4A443D", alinhar="esquerda", x_esq=x)})
                        x += larg(fi, x_txt, 0) + vao

    # ---- logo (escura; a clara onde a imagem do alto é escura)
    L, LG = M.get("logo"), S["logo"]
    if c["USA_LOGO"] and L:
        lw = pct(LG["largura"], W)
        claros = []
        for t in E.get("topo_mesclado", []):
            step = (t["ate"] - t["de"]) / len(t["imagens"])
            for m_, img in enumerate(t["imagens"]):
                im = cv2.imread(os.path.join(P.assets, img), cv2.IMREAD_GRAYSCALE)
                h_, w_ = im.shape
                if float(im[int(h_ * .05):int(h_ * .25), int(w_ * .65):].mean()) < LG["limiar_fundo_escuro"]:
                    claros.append((t["de"] + m_ * step, t["de"] + (m_ + 1) * step))
        for k_, alpha in (("escuro", L["opacidade"]), ("claro", LG["opacidade_clara"])):
            arq = f"img/logo-{k_}.png"
            im = cv2.imread(os.path.join(P.assets, arq), cv2.IMREAD_UNCHANGED)
            if im is None:
                continue
            lh = lw * im.shape[0] / im.shape[1]
            caixa = (W - pct(LG["direita"], W) - lw, pct(LG["topo"], H), lw, lh)
            if k_ == "claro":
                janelas = claros
            else:
                janelas, t0 = [], 0.0
                for x0, x1 in sorted(claros):
                    if x0 > t0:
                        janelas.append((t0, x0))
                    t0 = max(t0, x1)
                if t0 < D:
                    janelas.append((t0, D))
            for x0, x1 in janelas:
                extras.append({"de": round(x0, 3), "ate": round(x1, 3), "camada": midia(arq, caixa, alpha=alpha)})

    for t in textos:         # a fonte de cada texto (o peso certo, ou a dos cartões); a do vídeo fica como reserva
        fs_ = [p.pop("_f", None) for p in t["palavras"]]
        t.setdefault("fonte", next((x for x in fs_ if x), None))
    json.dump({"trechos": trechos, "extras": extras, "video_base": c["video"], "avisos": avisos, "audio": {}},
              open(P.path("cache", "capcut_camadas.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"fonte": FONTE, "textos": textos}, open(P.path("cache", "capcut_textos.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
