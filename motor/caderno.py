"""Modo caderno (estilo Tutorial Caderno, Amanda, 2026-12-02): monta a composição da tela dividida.

Em cima, o quadro dela (largura toda, faixa do `padrao.json` -> caderno.quadro); embaixo, a folha creme com o
título do começo, o esquema feito pelo Claude pela fala (itens + chaves) e as marcas à mão (círculo, sublinhado,
seta, palavra escrita) que entram no tempo da palavra dita; a moldura fixa (estrelinha no alto, rodapé com a
marca e o assunto) e a legenda branca na base do quadro dela.

Uso (prévia, por enquanto fora das abas):
  motor/caderno.py <projeto> <spec.json> <pasta_saida> [--de S] [--ate S]
spec.json = {"assunto": "...", "titulo": {...}, "folhas": [...]} (formato em padroes/tutorial-caderno/PLAYBOOK.md).
Nenhum valor visual fixo aqui: medidas, cores e fontes vêm do padrao.json do estilo."""
import json
import os
import re
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
W, H = 1080, 1920


def _json(p):
    return json.load(open(p, encoding="utf-8"))


def _medir(texto, fonte, px, peso=400):
    """largura do texto em px, medida com a própria fonte (as marcas à mão precisam da caixa de cada item)."""
    from PIL import ImageFont
    f = ImageFont.truetype(fonte, px)
    try:
        f.set_variation_by_axes([peso])
    except Exception:
        pass
    return f.getlength(texto)


def _grupos(palavras, de, ate, maximo=3):
    """índices das palavras de cada bloco: até `maximo`, quebrando na pontuação."""
    B, cur = [], []
    for k, w in enumerate(palavras):
        if w["s"] < de - 0.01 or w["s"] >= ate:
            continue
        cur.append(k)
        if len(cur) >= maximo or re.search(r"[.,!?;:]$", w["w"]):
            B.append(cur)
            cur = []
    if cur:
        B.append(cur)
    return B


def _texto_bloco(palavras, idx):
    txt = " ".join(palavras[k]["w"] for k in idx).lower()
    return re.sub(r"[.,!?;:]+(\s|$)", r"\1", txt).strip()


def blocos_legenda(palavras, de, ate, maximo=3):
    """blocos de até `maximo` palavras, quebrando na pontuação; minúsculas e sem pontuação no fim (como a referência)."""
    B = _grupos(palavras, de, ate, maximo)
    out = []
    for i, b in enumerate(B):
        ini = palavras[b[0]]["s"] - de
        fim = (palavras[B[i + 1][0]]["s"] - de) if i + 1 < len(B) else min(palavras[b[-1]]["e"] + 0.3, ate) - de
        out.append((ini, max(fim, ini + 0.2), _texto_bloco(palavras, b)))
    return out


def _rng(semente):
    import random
    return random.Random(semente)


def _pontos_circulo(x, y, w, h, semente=0, justo=False, x_max=None):
    """volta feita à mão com caneta (Amanda, 2026-12-02: "mais orgânico, como no whiteboard do Canva"): torta, sem
    fechar certinho, o fim passando por fora do começo, o raio mudando devagar (nunca tremendo)."""
    import math
    r = _rng(semente)
    # medido na referência (2026-12-02, "como se fosse com uma caneta no iPad"): a volta tem ~2× a largura da palavra,
    # achatada, deitada com a direita mais alta; o traço entra por fora, à esquerda, corre por cima, dá a volta e
    # cruza por dentro do próprio começo
    cx, cy = x + w / 2 + (0.03 if justo else 0.1) * w + r.uniform(-6, 6), y + h / 2 + r.uniform(-3, 3)
    if justo:      # a pílula da palavra principal: a volta mais rente, pra não invadir os galhos ao lado
        rx, ry = w / 2 + 34 + r.uniform(-4, 6), h / 2 + 30 + r.uniform(-3, 6)
    else:
        rx, ry = w / 2 + 60 + 0.12 * w + r.uniform(-6, 10), h / 2 + 46 + r.uniform(-4, 8)
    tilt = math.radians(r.uniform(-8, -3))
    a0 = math.pi + r.uniform(-0.15, 0.1)        # começa na ponta esquerda e sobe por cima
    voltas = r.uniform(1.04, 1.12)
    ovo = r.uniform(0, 6.3)                    # um lado um pouco mais cheio (mão de verdade não faz elipse)
    f1 = r.uniform(0, 6.3)
    pts = []
    n = 110
    for i in range(n + 1):
        s = i / n
        a = a0 + 2 * math.pi * voltas * s
        k = (1 + 0.15 * max(0.0, 1 - s / 0.08)       # a entrada vem de fora
             - 0.06 * s                                 # e o fim fecha por dentro, cruzando o começo
             + 0.035 * math.sin(2 * math.pi * s + f1) + 0.04 * math.cos(a - ovo))
        ex, ey = rx * k * math.cos(a), ry * k * math.sin(a)
        pts.append((cx + ex * math.cos(tilt) - ey * math.sin(tilt), cy + ex * math.sin(tilt) + ey * math.cos(tilt)))
    # a volta nunca passa por cima dos itens à direita (x_max): aperta só o lado direito, a palavra continua dentro
    if x_max is not None:
        dir_ = max(p[0] for p in pts)
        if dir_ > x_max:
            k = max(0.0, (x_max - (x + w + 8)) / max(1.0, dir_ - (x + w + 8)))
            pts = [((x + w + 8) + (px - (x + w + 8)) * k, py) if px > x + w + 8 else (px, py) for px, py in pts]
    # a volta nunca sai da tela (item encostado na borda, como a palavra principal à esquerda): desliza pra dentro
    folga = 14
    dx = max(0, folga - min(p[0] for p in pts)) - max(0, max(p[0] for p in pts) - (W - folga))
    return [[(px + dx, py) for px, py in pts]]


def _pontos_sublinhado(x, y, w, h, semente=0):
    import math
    r = _rng(semente)
    yy = y + h * 1.45
    sobe = r.uniform(-8, 4)
    f = r.uniform(0, 6.3)
    n = 40
    return [[(x - 12 + (w + 30) * i / n, yy + sobe * i / n + 3 * math.sin(math.pi * i / n * 1.3 + f)) for i in range(n + 1)]]


def _pontos_seta(x0, y0, x1, y1, semente=0):
    """seta à mão: o corpo curvo e a ponta em dois traços (como quem desenha de verdade)."""
    import math
    r = _rng(semente)
    mx = (x0 + x1) / 2 + (y1 - y0) * r.uniform(0.18, 0.3)
    my = (y0 + y1) / 2 - (x1 - x0) * r.uniform(0.18, 0.3)
    n = 40
    corpo = [((1 - s) ** 2 * x0 + 2 * (1 - s) * s * mx + s * s * x1, (1 - s) ** 2 * y0 + 2 * (1 - s) * s * my + s * s * y1)
             for s in (i / n for i in range(n + 1))]
    ang = math.atan2(y1 - corpo[-4][1], x1 - corpo[-4][0])
    L = 30
    p1 = (x1 - L * math.cos(ang - 0.55), y1 - L * math.sin(ang - 0.55))
    p2 = (x1 - L * math.cos(ang + 0.5), y1 - L * math.sin(ang + 0.5))
    ponta = [(p1[0] + (x1 - p1[0]) * i / 10, p1[1] + (y1 - p1[1]) * i / 10) for i in range(11)] + \
            [(x1 + (p2[0] - x1) * i / 10, y1 + (p2[1] - y1) * i / 10) for i in range(1, 11)]
    return [corpo, ponta]


def _traco(pts, grossura, semente=0):
    """o traço de caneta: forma preenchida que afina no começo e no fim e muda de grossura devagar (pressão)."""
    import math
    r = _rng(semente)
    f = r.uniform(0, 6.3)
    n = len(pts) - 1
    esq, dir_ = [], []
    for i, (px, py) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(n, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        s = i / n
        pressao = min(1, (s / 0.07) ** 0.6) * min(1, ((1 - s) / 0.16) ** 0.8) * (0.86 + 0.14 * math.sin(2 * math.pi * s * 1.5 + f))
        g = max(0.6, grossura * pressao) / 2
        esq.append((px + nx * g, py + ny * g))
        dir_.append((px - nx * g, py - ny * g))
    contorno = esq + dir_[::-1]
    return "M" + " L".join(f"{qx:.1f},{qy:.1f}" for qx, qy in contorno) + "Z"


def _mao_inclina(semente):
    """a palavra escrita à mão sobe um pouco, como quem escreve rápido na tela."""
    r = _rng(semente)
    return f"transform:rotate({r.uniform(-7, -2):.1f}deg)"


def _mao_letras(texto, semente):
    """cada letra levemente torta, fora da linha e de tamanho diferente (caneta no iPad, nunca fonte certinha)."""
    r = _rng(semente + 3)
    out = []
    for ch in texto:
        if ch == " ":
            out.append('<span style="width:0.28em"></span>')
            continue
        out.append(f'<span style="transform:translateY({r.uniform(-4, 4):.1f}px) rotate({r.uniform(-6, 6):.1f}deg) '
                   f'scale({r.uniform(0.92, 1.1):.2f})">{ch}</span>')
    return "".join(out)


def _linhas_titulo(linhas):
    """as linhas do título do começo e do cartão final: partes [texto, "" normal (maiúsculas) | "b" negrito | "i" serifa itálica]."""
    return "<br>".join("".join(f'<span class="{k}">{t if k == "i" else t.upper()}</span>' for t, k in ln) for ln in linhas)


def _linha(pts):
    return "M" + " L".join(f"{qx:.1f},{qy:.1f}" for qx, qy in pts)


def _caminho_circulo(x, y, w, h, semente=0):
    """o caminho do meio da volta (usado pelo teste e pela máscara que revela o traço)."""
    return _linha(_pontos_circulo(x, y, w, h, semente)[0])


def _estrela(x, y, t):
    """estrelinha simples de 4 pontas (neutra, de qualquer marca)."""
    c, r, i = t / 2, t / 2, t * 0.12
    return (f'<svg class="estrela" style="position:absolute;left:{x}px;top:{y}px" width="{t}" height="{t}" viewBox="0 0 {t} {t}">'
            f'<path d="M{c},0 Q{c + i},{c - i} {t},{c} Q{c + i},{c + i} {c},{t} Q{c - i},{c + i} 0,{c} Q{c - i},{c - i} {c},0Z" fill="COR"/></svg>')


def _caber(txt, px, larg, fonte, minimo=20):
    while px > minimo and _medir(txt.upper(), fonte, px, 600) > larg:
        px -= 1
    return px


def folha_pronta(F, fonte=None):
    """a folha escrita pelo Claude do jeito simples ("esquema": {"raiz": "...", "galhos": [{"texto": "...", "itens":
    ["...", ...]}, ...]}, 1 a 3 galhos, até 6 itens num galho quando são 2) vira itens com lugar e tamanho + chaves, no
    desenho da referência (a palavra principal em pílula à esquerda, os galhos no meio, os itens à direita). Os ids pra
    as marcas: "raiz", "g1", "g2"…, e "g1.1", "g1.2"… (o 1º item do 1º galho). Folha com "itens" já prontos fica igual."""
    if "esquema" not in F or F.get("itens"):
        return F
    fonte = fonte or os.path.join(RAIZ, "padroes", "tutorial-caderno", "fontes", "Inter-Variable.ttf")
    es = F["esquema"]
    gs = es.get("galhos") or []
    ny = {1: [1222], 2: [1040, 1390], 3: [985, 1222, 1460]}.get(len(gs), [1222])
    passo = 40 if len(gs) < 3 else 34
    itens = [{"id": "raiz", "texto": es["raiz"], "x": 40, "y": 1222, "px": _caber(es["raiz"], 34, 240, fonte), "peso": 600, "pilula": True}]
    chaves = []
    if len(gs) > 1:
        chaves.append({"x": 345, "y1": ny[0] + 20, "y2": ny[-1] + 20})
    for gi, (g, y) in enumerate(zip(gs, ny), 1):
        itens.append({"id": f"g{gi}", "texto": g["texto"], "x": 380, "y": y, "px": _caber(g["texto"], 32, 255, fonte), "peso": 600})
        fs = g.get("itens") or []
        if not fs:
            continue
        ys = [y - 10 - passo * (len(fs) - 1) / 2 + passo * k for k in range(len(fs))]
        px = min(_caber("· " + f, 26, 315, fonte) for f in fs)
        for k, (f, yy) in enumerate(zip(fs, ys), 1):
            itens.append({"id": f"g{gi}.{k}", "texto": "· " + f, "x": 690, "y": int(yy), "px": px, "peso": 600})
        if len(fs) > 1:
            chaves.append({"x": 660, "y1": int(ys[0] - 5), "y2": int(ys[-1] + 35)})
    return dict(F, itens=itens, chaves=F.get("chaves") or chaves)


def topo_recorte(pj, C, de=0.0, ate=1e9):
    """onde começa o pedaço do vídeo dela que entra no quadro de cima (px do vídeo 1080×1920): a cabeça perto do alto,
    pelo mapa do rosto (o mesmo no vídeo e no celular das Escolhas)."""
    qh = int(C["quadro"]["base"] * H) - int(C["quadro"]["topo"] * H)
    rj = os.path.join(pj, "cache", "rosto.json") if pj else ""
    if pj and not os.path.isfile(rj):
        rj = os.path.join(pj, "cache", "rosto_rapido.json")
    ro = _json(rj)["rostos"] if pj and os.path.isfile(rj) else []
    tops = sorted(r[2] for r in ro if de <= r[0] < ate) or [0.2]
    cab = tops[len(tops) // 2] * H
    return int(max(0, min(H - qh, cab - qh * C["quadro"].get("folga_cabeca", 0.06))))


def previa_dados(S, pid, pj=None, marca=""):
    """o que o celular das Escolhas precisa pra mostrar o modo caderno como o vídeo sai (servidor -> cadernos_padroes):
    a folha creme com a janela do quadro dela, a estrelinha, o rodapé, o título no lugar dele e uma folha de exemplo
    (palavra principal, dois galhos, um círculo de caneta e uma palavra à mão) num outro lugar da lousa, com as mesmas
    contas do vídeo (_pontos_circulo, _traco, _mao_letras, arrastos)."""
    C = S["caderno"]
    tinta, fundo = C["tinta"], C["fundo"]
    qt, qb = int(C["quadro"]["topo"] * H), int(C["quadro"]["base"] * H)
    m = C["moldura"]
    fdir = f"/fonte/{pid}/fontes/"
    inter = os.path.join(RAIZ, "padroes", pid, "fontes", "Inter-Variable.ttf")
    LZ = C.get("lousa") or {}
    ox = int(LZ.get("passo_x", 1.08) * W)
    itens = [("raiz", "Sua ideia", 40, 1222, 34, True), ("a", "Ponto 1", 380, 1040, 32, False), ("b", "Ponto 2", 380, 1390, 32, False)]
    itens += [(f"a{k}", "· detalhe", 690, 990 + 40 * k, 26, False) for k in range(3)]
    itens += [(f"b{k}", "· detalhe", 690, 1340 + 40 * k, 26, False) for k in range(3)]
    partes, caixa = [], {}
    for i_, txt, x, y, px, pil in itens:
        w = _medir(txt.upper(), inter, px, 600) + (48 if pil else 0)
        caixa[i_] = (x, y, w, px * 1.0 + (22 if pil else 0))
        partes.append(f'<div class="{"pil" if pil else "it"}" style="left:{x}px;top:{y}px;font-size:{px}px">{txt}</div>')
    for x, y1, y2 in ((345, 1060, 1410), (660, 985, 1105), (660, 1335, 1455)):
        ym = (y1 + y2) / 2
        partes.append(f'<svg class="ch" width="{W}" height="{H}"><path d="M{x + 18},{y1} Q{x},{y1} {x},{y1 + 20} L{x},{ym - 14} '
                      f'Q{x},{ym} {x - 16},{ym} Q{x},{ym} {x},{ym + 14} L{x},{y2 - 20} Q{x},{y2} {x + 18},{y2}" '
                      f'fill="none" stroke="{tinta}" stroke-width="2.5"/></svg>')
    g = (C.get("marcas") or {}).get("circulo_grossura", 8)
    pts = _pontos_circulo(*caixa["a"], 5)[0]
    L = sum(((pts[j + 1][0] - pts[j][0]) ** 2 + (pts[j + 1][1] - pts[j][1]) ** 2) ** 0.5 for j in range(len(pts) - 1)) + 2 * g
    partes.append(f'<svg class="marcas" width="{W}" height="{H}"><defs><mask id="cadm" maskUnits="userSpaceOnUse" x="0" y="0" '
                  f'width="{W}" height="{H}"><path class="cad-k" d="{_linha(pts)}" fill="none" stroke="#fff" stroke-width="{g * 2.6:.1f}" '
                  f'stroke-dasharray="{L:.1f} {L:.1f}" stroke-dashoffset="{L:.1f}"/></mask></defs>'
                  f'<path d="{_traco(pts, g, 5)}" fill="{tinta}" mask="url(#cadm)"/></svg>')
    partes.append(f'<div class="mao cad-mao" style="left:520px;top:1560px;font-size:70px;{_mao_inclina(131)}">{_mao_letras("é isso!", 131)}</div>')
    Ct = C["titulo"]
    st = int((m["simbolo_y"][1] - m["simbolo_y"][0]) * H)
    ry = int(m["rodape_y"][0] * H)
    jan_b = ry - int(LZ.get("folga_rodape_px", 16))
    mao_arq = C["folha"].get("fonte_mao_arquivo", "Caveat-Variable.ttf")
    return {
        "fundo": fundo, "tinta": tinta, "qt": qt, "qb": qb, "jan_b": jan_b, "ox": ox, "L": round(L, 1),
        "dy": (topo_recorte(pj, C) - qt) if pj else 0,
        "arrasto": LZ.get("arrasto_s", [0.16, 0.5, 0.26]), "puxada": LZ.get("puxada", 0.07), "passa": LZ.get("passa_do_ponto", 0.035),
        "fontes": {"inter": fdir + "Inter-Variable.ttf", "serifa": fdir + "InstrumentSerif-Italic.ttf", "mao": fdir + mao_arq},
        "estrela": _estrela(int(m["simbolo_x"] * W), int(m["simbolo_y"][0] * H), st).replace("COR", tinta),
        "rodape": {"y": ry, "x": int(m["simbolo_x"] * W), "px": int(m.get("rodape_px", 30)),
                   "esq": (marca or "sua marca").upper(), "dir": "ASSUNTO DO VÍDEO"},
        "titulo": {"x": int(Ct["x"] * W), "y": int(Ct["topo"] * H), "px": int(Ct.get("px", 60)), "pxi": int(Ct.get("px_italico", 74))},
        "folha": "".join(partes), "mao_grossura": (C.get("marcas") or {}).get("mao_grossura_px", 1.4),
    }


def montar(pj, spec, saida, de=0.0, ate=None, S=None, palavras=None, pasta_estilo=None, opc=None):
    """opc = o que ela escolheu nas Escolhas pra legenda: {"fonte": arquivo, "peso", "cor", "caixa", "desloca", "mov",
    "som": vídeo com a música já mixada}. Sem opc: a legenda do estilo (prévia de fora das abas)."""
    opc = opc or {}
    P = _json(os.path.join(pj, "projeto.json"))
    pasta_estilo = pasta_estilo or os.path.join(RAIZ, "padroes", P.get("padrao") or "tutorial-caderno")
    if not os.path.isfile(os.path.join(pasta_estilo, "padrao.json")) or \
            _json(os.path.join(pasta_estilo, "padrao.json")).get("modo") != "caderno":
        pasta_estilo = os.path.join(RAIZ, "padroes", "tutorial-caderno")    # prévia de um vídeo de outro estilo
    S = S or _json(os.path.join(pasta_estilo, "padrao.json"))
    C = S["caderno"]
    mj = os.path.join(RAIZ, "marcas", P.get("marca") or "", "marca.json")
    marca = _json(mj).get("nome", "") if P.get("marca") and os.path.isfile(mj) else ""
    words = palavras
    if words is None:
        words = _json(os.path.join(pj, "transcricao", "aroll.words.json"))
        words = words.get("words", words) if isinstance(words, dict) else words
    aroll = opc.get("som") or os.path.join(pj, "composicao", "assets", "aroll.mp4")
    if ate is None:
        ate = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", aroll],
                                   capture_output=True, text=True).stdout)
    dur = round(ate - de, 3)
    os.makedirs(os.path.join(saida, "assets", "fonts"), exist_ok=True)
    fdir = os.path.join(pasta_estilo, "fontes")
    mao_arq = C["folha"].get("fonte_mao_arquivo", "Caveat-Variable.ttf")
    MK = C.get("marcas", {})
    for f in ("Inter-Variable.ttf", "InstrumentSerif-Italic.ttf", mao_arq):
        shutil.copy(os.path.join(fdir, f), os.path.join(saida, "assets", "fonts", f))
    inter = os.path.join(fdir, "Inter-Variable.ttf")

    # o quadro dela: largura toda, a cabeça perto do alto da faixa (pelo mapa do rosto)
    qt, qb = int(C["quadro"]["topo"] * H), int(C["quadro"]["base"] * H)
    qh = qb - qt
    y0 = topo_recorte(pj, C, de, ate)
    # o quadro cortado só é refeito quando o vídeo dela ou o corte mudam (leve por regra)
    qv, qk = os.path.join(saida, "assets", "quadro.mp4"), os.path.join(saida, "assets", "quadro.chave")
    chave = json.dumps([os.path.basename(aroll), os.path.getmtime(aroll), de, dur, y0, qh])
    if not (os.path.isfile(qv) and os.path.isfile(qk) and open(qk, encoding="utf-8").read() == chave):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(de), "-t", str(dur), "-i", aroll,
                        "-vf", f"crop={W}:{qh}:0:{y0}", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast",
                        "-c:a", "aac", qv], check=True)
        open(qk, "w", encoding="utf-8").write(chave)

    fundo, tinta = C["fundo"], C["tinta"]
    L = S["legenda"]
    html, tl = [], []
    # moldura
    m = C["moldura"]
    st = int((m["simbolo_y"][1] - m["simbolo_y"][0]) * H)
    html.append(_estrela(int(m["simbolo_x"] * W), int(m["simbolo_y"][0] * H), st).replace("COR", tinta))
    ry = int(m["rodape_y"][0] * H)
    esq = marca.upper() if m["rodape_esquerda"] == "marca" else ""
    dire = (spec.get("assunto") or "").upper() if m["rodape_direita"] == "assunto" else ""
    rpx = int(m.get("rodape_px", 30))
    html.append(f'<div class="rod" style="left:{int(m["simbolo_x"] * W)}px;top:{ry}px;font-size:{rpx}px">{esq}</div>')
    html.append(f'<div class="rod" style="right:{int(m["simbolo_x"] * W)}px;top:{ry}px;font-size:{rpx}px">{dire}</div>')

    # título do começo (B1): partes [texto, "i" itálico | "b" negrito | ""]
    T = spec.get("titulo")
    t_ate = 0
    if T:
        Ct = C["titulo"]
        t_ate = T["ate"]
        px, pxi = int(Ct.get("px", 60)), int(Ct.get("px_italico", 74))
        html.append(f'<div id="tit" class="tit" style="left:{int(Ct["x"] * W)}px;top:{int(Ct["topo"] * H)}px;'
                    f'font-size:{px}px;--pxi:{pxi}px">' + _linhas_titulo(T["linhas"]) + "</div>")

    # a lousa (Amanda, 2026-12-02: "como se fosse movendo um whiteboard e indo para outra parte dele"): título, folhas
    # e marcas ficam num quadro grande; cada folha (e cada tempo sem folha) é um lugar dele, e a lousa desliza até lá
    folhas = sorted((folha_pronta(f, inter) for f in spec.get("folhas", [])), key=lambda f: f["de"])
    # o cartão do final (B3): nos últimos segundos, a chamada na folha, no estilo do título, num lugar novo da lousa
    FIN = spec.get("final")
    if FIN and FIN.get("linhas"):
        de_f = float(FIN.get("de", dur + de - C.get("final", {}).get("ultimos_s", 4.0)))
        folhas = [dict(f, ate=min(f["ate"], de_f)) for f in folhas if f["de"] < de_f - 0.3]
        folhas.append({"de": de_f, "ate": dur + de, "_final": FIN})
    lugares = lugares_lousa(folhas, (T or {}).get("ate", 0), dur + de, C.get("lousa"))
    pos = {k: (x, y) for k, _, x, y in lugares}
    lousa_html = []
    for fi, F in enumerate(folhas):
        fid = f"f{fi}"
        ox, oy = pos[fid]
        svg_paths = []
        itens = {}
        partes = []
        if F.get("_final"):
            Ct = C["titulo"]
            partes.append(f'<div class="tit" style="left:{int(Ct["x"] * W)}px;top:{int(Ct["topo"] * H)}px;'
                          f'font-size:{int(Ct.get("px", 60))}px;--pxi:{int(Ct.get("px_italico", 74))}px">'
                          + _linhas_titulo(F["_final"]["linhas"]) + "</div>")
        for it in F.get("itens", []):
            px, peso = it.get("px", 30), it.get("peso", 600)
            w = _medir(it["texto"].upper(), inter, px, peso) + (48 if it.get("pilula") else 0)
            h = px * 1.0 + (22 if it.get("pilula") else 0)
            itens[it["id"]] = (it["x"], it["y"], w, h)
            cls = "pil" if it.get("pilula") else "it"
            partes.append(f'<div class="{cls}" style="left:{it["x"]}px;top:{it["y"]}px;font-size:{px}px;font-weight:{peso}">{it["texto"]}</div>')
        for ch in F.get("chaves", []):          # chave "{" ligando um item a outros
            x, y1, y2 = ch["x"], ch["y1"], ch["y2"]
            ym = (y1 + y2) / 2
            partes.append(f'<svg class="ch" width="{W}" height="{H}"><path d="M{x + 18},{y1} Q{x},{y1} {x},{y1 + 20} L{x},{ym - 14} '
                          f'Q{x},{ym} {x - 16},{ym} Q{x},{ym} {x},{ym + 14} L{x},{y2 - 20} Q{x},{y2} {x + 18},{y2}" '
                          f'fill="none" stroke="{tinta}" stroke-width="2.5"/></svg>')
        for mi, M in enumerate(F.get("marcas", [])):
            mid = f"{fid}m{mi}"
            dur_m = M.get("dur", 0.6)
            # a marca termina antes de a lousa sair dessa folha (arrasto começa ~0,4 s antes do fim): senão sai cortada
            t = max(F["de"], min(M["t"], F["ate"] - dur_m - (C.get("lousa") or {}).get("antes_s", 0.4) - 0.15)) - de
            if M["tipo"] in ("circulo", "sublinhado", "seta"):
                sem = (fi + 1) * 101 + mi * 7 + int(M.get("semente", 0))
                if M["tipo"] == "seta":
                    tracos, g, dm = _pontos_seta(*M["de_xy"], *M["ate_xy"], sem), M.get("grossura", MK.get("seta_grossura", 5)), M.get("dur", 0.45)
                else:
                    x, y, w, h = itens[M["alvo"]]
                    pilula = next((bool(i_.get("pilula")) for i_ in F.get("itens", []) if i_["id"] == M["alvo"]), False)
                    vizinhos = [ix for ix, iy, iw, ih in itens.values() if ix > x + w and abs(iy - y) < 130]
                    xm = (min(vizinhos) - 12) if vizinhos else None
                    fn = (lambda *a_: _pontos_circulo(*a_, justo=pilula, x_max=xm)) if M["tipo"] == "circulo" else _pontos_sublinhado
                    g0 = MK.get("circulo_grossura", 8) if M["tipo"] == "circulo" else MK.get("sublinhado_grossura", 6)
                    tracos, g, dm = fn(x, y, w, h, sem), M.get("grossura", g0), M.get("dur", 0.6)
                total = sum(len(p) for p in tracos)
                t0 = t
                for ti, pts in enumerate(tracos):
                    tid = f"{mid}t{ti}"
                    d_ = dm * len(pts) / total
                    comp = sum(((pts[j + 1][0] - pts[j][0]) ** 2 + (pts[j + 1][1] - pts[j][1]) ** 2) ** 0.5 for j in range(len(pts) - 1)) + 2 * g
                    svg_paths.append((tid, _traco(pts, g, sem + ti), _linha(pts), g, comp))
                    tl.append(f'tl.set("#{tid}",{{opacity:1}},{t0:.3f}); tl.fromTo("#{tid}k",{{attr:{{"stroke-dashoffset":{comp:.1f}}}}},'
                              f'{{attr:{{"stroke-dashoffset":0}},duration:{d_:.3f},ease:"power1.inOut",immediateRender:false}},{t0:.3f});')
                    t0 += d_ + 0.04
            elif M["tipo"] == "mao":
                partes.append(f'<div id="{mid}" class="mao" style="left:{M["x"]}px;top:{M["y"]}px;font-size:{M.get("px", 60)}px;'
                              f'{_mao_inclina(sem := (fi + 1) * 131 + mi * 11)}">{_mao_letras(M["texto"], sem)}</div>')
                tl.append(f'tl.set("#{mid}",{{opacity:1}},{t:.3f}); tl.fromTo("#{mid}",{{clipPath:"inset(0 100% 0 0)"}},'
                          f'{{clipPath:"inset(0 0% 0 0)",duration:{M.get("dur", 0.6)},ease:"none",immediateRender:false}},{t:.3f});')
        if svg_paths:     # cada traço: a forma de caneta, revelada por uma máscara que anda pelo meio dele
            partes.append(f'<svg class="marcas" width="{W}" height="{H}"><defs>' + "".join(
            f'<mask id="{i}m" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><path id="{i}k" d="{c}" fill="none" '
            f'stroke="#fff" stroke-width="{g * 2.6:.1f}" stroke-linecap="butt" stroke-linejoin="round" '
            f'stroke-dasharray="{L:.1f} {L:.1f}" stroke-dashoffset="{L:.1f}"/></mask>' for i, d, c, g, L in svg_paths) + "</defs>" + "".join(
            f'<path id="{i}" d="{d}" fill="{tinta}" mask="url(#{i}m)" opacity="0"/>' for i, d, c, g, L in svg_paths) + "</svg>")
        lousa_html.append(f'<div id="{fid}" class="folha" style="left:{ox}px;top:{oy}px">' + "".join(partes) + "</div>")
    tit_html = [h_ for h_ in html if 'id="tit"' in h_]
    html = [h_ for h_ in html if 'id="tit"' not in h_]
    # a lousa só aparece na janela da folha (do fim do quadro dela até antes do rodapé): ao deslizar, nada passa por
    # cima da estrelinha nem do rodapé
    jan_b = int(m["rodape_y"][0] * H) - int(C.get("lousa", {}).get("folga_rodape_px", 16))
    html.insert(0, f'<div id="janela" style="top:{qb}px;height:{jan_b - qb}px"><div id="lousa" style="top:{-qb}px">'
                + "".join(tit_html + lousa_html) + "</div></div>")
    tl.append('tl.set("#lousa",{x:0,y:0},0);')
    tl += arrastos_lousa(lugares, de, C.get("lousa"))

    # legenda: na base do quadro dela, fora do tempo do título, com o que ela escolheu (fonte, cor, tamanho, maiúsculas,
    # lugar, movimento) e nas margens de texto do editor (iguais em todo estilo); posicao = o alto do bloco, como no celular
    sys.path.insert(0, AQUI)
    from config import tela_segura, caixa_txt
    import regras as _rg
    tela = tela_segura(S)
    lh = L["tamanho_px"] * 1.18
    topo = L["posicao"] * H + float(opc.get("desloca") or 0) * H
    topo = max(qt + 8, min(qb - lh - 6, topo))
    esq = tela["seguro_esquerda"] * W
    dir_ = _rg.direita_texto(tela, (topo + lh) / H) * W
    caixa = opc.get("caixa") or ("minusculas" if L.get("minusculas", True) else "maiusculas" if L.get("maiusculas") else "normal")
    mov = opc.get("mov") if opc.get("mov") in ("suave", "palavra", "maquina") else None
    cur = '<i class="mvcur"></i>' if mov == "maquina" else ""
    LEGS = opc.get("legendas")          # [texto, i, j] do vídeo (o texto que ela pode ter mudado no Ajuste fino)
    grupos = [list(range(l_[1], l_[2] + 1)) for l_ in LEGS] if LEGS else _grupos(words, de, ate, L.get("palavras_max", 3))
    # o documento em tela inteira (L02): a página sobe por cima de tudo (você, a moldura e a legenda somem), fica e desce
    DOCS = sorted(spec.get("documentos") or [], key=lambda d_: d_["de"])
    for di, D in enumerate(DOCS):
        a_d, b_d = D["de"] - de, D["ate"] - de
        corpo = (f'<div class="doc-t">{D.get("titulo", "")}</div>' if D.get("titulo") else "") + "".join(
            f'<div class="doc-q"><b>{k}. {x.get("pergunta", "")}</b>{"<br>" + x["texto"] if x.get("texto") else ""}</div>'
            for k, x in enumerate(D.get("itens") or [], 1))
        html.append(f'<div id="doc{di}" class="doc">{corpo}</div>')
        tl.append(f'tl.fromTo("#doc{di}",{{y:{H}}},{{y:0,duration:0.5,ease:"power3.out",immediateRender:false}},{a_d:.3f});'
                  f'tl.fromTo("#doc{di}",{{y:0}},{{y:{H},duration:0.45,ease:"power2.in",immediateRender:false}},{max(a_d + 0.5, b_d - 0.45):.3f});')
    legs_capcut = []
    for i, g in enumerate(grupos):
        a = words[g[0]]["s"] - de
        b = (words[grupos[i + 1][0]]["s"] - de) if i + 1 < len(grupos) else min(words[g[-1]]["e"] + 0.3, ate) - de
        a, b = max(a, t_ate), max(b, a + 0.2)
        if b <= a or words[g[-1]]["e"] - de <= t_ate:
            continue
        if any(d_["de"] - de < b and d_["ate"] - de > a for d_ in DOCS):     # sem legenda por cima do documento
            continue
        pal = []
        txt_ela = re.sub(r"\|\d", "", LEGS[i][0]).replace(" / ", " ").replace("_", " ").split() if LEGS else None
        if txt_ela is not None and len(txt_ela) != len(g):       # ela mudou o número de palavras: o bloco inteiro de uma vez
            g_ = []
            w = " ".join(txt_ela)
            w = caixa_txt(w, caixa) if caixa != "normal" else w
            pal.append(f'<span class="mvw" data-t="{a:.3f}" data-d="{b - a:.3f}" data-n="{len(w)}" data-dest="0" '
                       f'style="display:inline-block;position:relative"><span class="mvx" style="display:inline-block">{w}</span>{cur}</span>')
        else:
            g_ = g
        for k in g_:
            w = txt_ela[g.index(k)] if txt_ela is not None else words[k]["w"]
            w = re.sub(r"[.,!?;:]+$", "", w) if k == g[-1] else w
            w = caixa_txt(w, caixa) if caixa != "normal" else w
            pal.append(f'<span class="mvw" data-t="{max(a, words[k]["s"] - de):.3f}" data-d="{words[k]["e"] - words[k]["s"]:.3f}" '
                       f'data-n="{len(w)}" data-dest="0" style="display:inline-block;position:relative">'
                       f'<span class="mvx" style="display:inline-block">{w}</span>{cur}</span>')
        legs_capcut.append({"de": round(a, 3), "ate": round(b, 3), "texto": " ".join(re.sub(r"<[^>]+>", "", x_) for x_ in pal).strip(),
                            "topo": round(topo, 1), "cx": round((esq + dir_) / 2, 1), "px": L["tamanho_px"]})
        html.append(f'<div id="lg{i}" class="leg" style="top:{topo:.0f}px;left:{esq:.0f}px;width:{dir_ - esq:.0f}px;'
                    f'font-size:{L["tamanho_px"]}px"><div class="lgb" data-mv-bloco="1" data-a="{a:.3f}" data-b="{b:.3f}" '
                    f'data-fala="1">{" ".join(pal)}</div></div>')
        tl.append(f'tl.set("#lg{i}",{{opacity:1}},{a:.3f}); tl.set("#lg{i}",{{opacity:0}},{b:.3f});')
    leg_fonte = opc.get("fonte")
    if leg_fonte and os.path.isfile(leg_fonte):
        shutil.copy(leg_fonte, os.path.join(saida, "assets", "fonts", "legenda" + os.path.splitext(leg_fonte)[1]))
        leg_face = f'@font-face {{ font-family: "Leg"; src: url("assets/fonts/legenda{os.path.splitext(leg_fonte)[1]}"); font-weight: 100 900; }}'
    else:
        leg_face = ""
    mov_js = open(os.path.join(AQUI, "movimento.js"), encoding="utf-8").read() if mov else ""
    try:      # as legendas como o vídeo mostra: o projeto do CapCut lê daqui (capcut_dados); só no vídeo de verdade
        if os.path.abspath(saida) != os.path.abspath(os.path.join(pj, "composicao")):
            raise OSError("prévia de fora das abas: nada grava no projeto")
        os.makedirs(os.path.join(pj, "cache"), exist_ok=True)
        json.dump({"legendas": legs_capcut, "lh": 1.18, "cor": opc.get("cor") or S.get("cor_texto", "#fff"),
                   "peso": opc.get("peso") or L.get("peso", 400), "fonte": leg_fonte if leg_fonte and os.path.isfile(leg_fonte) else None},
                  open(os.path.join(pj, "cache", "caderno_legendas.json"), "w", encoding="utf-8"), ensure_ascii=False)
    except OSError:
        pass

    doc = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="UTF-8" /><meta name="viewport" content="width={W}, height={H}" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
@font-face {{ font-family: "Inter"; src: url("assets/fonts/Inter-Variable.ttf"); font-weight: 100 900; }}
@font-face {{ font-family: "Serifa"; src: url("assets/fonts/InstrumentSerif-Italic.ttf"); font-style: italic; }}
@font-face {{ font-family: "Mao"; src: url("assets/fonts/{mao_arq}"); }}
{leg_face}
body {{ margin: 0; background: {fundo}; -webkit-font-smoothing: antialiased; }}
#root {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; background: {fundo}; font-family: "Inter"; color: {tinta}; }}
.quadro {{ position: absolute; left: 0; top: {qt}px; width: {W}px; height: {qh}px; object-fit: cover; }}
.rod {{ position: absolute; font-weight: 500; letter-spacing: 0.01em; }}
#janela {{ position: absolute; left: 0; width: {W}px; overflow: hidden; z-index: 1; }}
#lousa {{ position: absolute; left: 0; width: {W}px; height: {H}px; will-change: transform; }}
.quadro, .rod, .estrela {{ z-index: 2; }} .leg {{ z-index: 3; }}
.tit {{ position: absolute; font-weight: 400; line-height: 1.22; width: {int(0.81 * W)}px; }}
.tit .b {{ font-weight: 700; }} .tit .i {{ font-family: "Serifa"; font-style: italic; font-size: var(--pxi); line-height: 0.8; }}
.folha {{ position: absolute; width: {W}px; height: {H}px; }}
.doc {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; z-index: 5; background: {fundo}; box-sizing: border-box;
        padding: 120px 90px; transform: translateY({H}px); font-size: 24px; line-height: 1.35; overflow: hidden; }}
.doc-t {{ font-weight: 700; font-size: 34px; text-transform: uppercase; margin-bottom: 34px; }}
.doc-q {{ margin-bottom: 22px; }} .doc-q b {{ font-weight: 700; }}
.it {{ position: absolute; white-space: nowrap; text-transform: uppercase; }}
.pil {{ position: absolute; white-space: nowrap; background: {tinta}; color: {fundo}; border-radius: 999px; padding: 11px 24px; text-transform: uppercase; }}
.ch, .marcas {{ position: absolute; left: 0; top: 0; }}
.mao {{ position: absolute; opacity: 0; font-family: "Mao"; white-space: nowrap; padding: 0.1em 0.35em 0.2em 0;
        -webkit-text-stroke: {MK.get("mao_grossura_px", 1.4)}px {tinta}; transform-origin: left center; }}
.mao span {{ display: inline-block; }}
.leg {{ position: absolute; text-align: center; color: {opc.get("cor") or S.get("cor_texto", "#fff")}; opacity: 0;
       font-family: {'"Leg", ' if leg_face else ''}"Inter"; font-weight: {opc.get("peso") or L.get("peso", 400)}; line-height: 1.18; }}
.lgb {{ position: relative; }}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-width="{W}" data-height="{H}" data-duration="{dur}">
<video id="aroll" class="quadro" src="assets/quadro.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{dur}" data-track-index="0"></video>
{chr(10).join(html)}
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{paused: true}});
tl.set({{}}, {{}}, {dur});
{chr(10).join(tl)}
window.MV_MODO = {json.dumps(mov or "")};
{mov_js}
window.__timelines["main"] = tl;
</script></body></html>"""
    open(os.path.join(saida, "index.html"), "w", encoding="utf-8").write(doc)
    return saida


def lugares_lousa(folhas, t_titulo, fim, cfg=None):
    """onde cada parte mora na lousa: o título no começo (0, 0); cada folha, e cada tempo sem folha de 0,4 s ou mais,
    num lugar novo, um passo pro lado ou pra baixo (às vezes na diagonal), como quem arrasta o whiteboard com o dedo.
    [(id, de, x, y)] em ordem; o passo vem do padrao.json -> caderno.lousa."""
    cfg = cfg or {}
    passo_x, passo_y = cfg.get("passo_x", 1.08) * W, cfg.get("passo_y", 0.62) * H
    r = _rng(cfg.get("semente", 7))
    out, x, y, t = [("tit", 0.0, 0, 0)], 0, 0, t_titulo
    def anda(ident, de):
        nonlocal x, y
        d = r.choice(cfg.get("direcoes") or [[1, 0], [1, 0], [0, 1], [1, 0.45], [1, -0.35], [0.4, 1]])
        x += int(d[0] * passo_x + r.uniform(-30, 30))
        y += int(d[1] * passo_y + r.uniform(-20, 20))
        out.append((ident, de, x, y))
    for fi, F in enumerate(folhas):
        # tempo sem folha vira um lugar vazio da lousa (sem título, o começo já é um lugar vazio)
        if F["de"] - t >= 0.4 and (out[-1][0] != "tit" or t_titulo > 0):
            anda(f"vazio{fi}", t)
        anda(f"f{fi}", F["de"])
        t = max(t, F["ate"])
    if fim - t >= 0.4 and folhas:
        anda("vazio_fim", t)
    return out


def arrastos_lousa(lugares, de=0.0, cfg=None):
    """o arrasto de um lugar ao outro, como um dedo no touch: segura e puxa devagar, embala, passa um pouco do ponto
    (com um leve desvio de lado, mão não anda em linha reta) e assenta. Tudo com fromTo (a página pode pular pra
    qualquer segundo)."""
    cfg = cfg or {}
    dur_a, dur_b, dur_c = cfg.get("arrasto_s", [0.16, 0.5, 0.26])
    passa, puxa = cfg.get("passa_do_ponto", 0.035), cfg.get("puxada", 0.07)
    r = _rng(cfg.get("semente", 7) + 1)
    out, ant = [], (0, 0)
    fim_ant = 0.0
    for ident, t, x, y in lugares[1:]:
        x0, y0 = -ant[0], -ant[1]
        x1, y1 = -x, -y
        dx, dy = x1 - x0, y1 - y0
        n = max(1.0, (dx * dx + dy * dy) ** 0.5)
        lado = r.uniform(-22, 22)
        px, py = -dy / n * lado, dx / n * lado              # desvio pro lado do caminho
        t0 = max(fim_ant + 0.05, t - de - cfg.get("antes_s", 0.4))
        ax, ay = x0 + dx * puxa, y0 + dy * puxa
        bx, by = x1 + dx / n * min(60, n * passa) + px, y1 + dy / n * min(60, n * passa) + py
        out.append(f'tl.fromTo("#lousa",{{x:{x0:.1f},y:{y0:.1f}}},{{x:{ax:.1f},y:{ay:.1f},duration:{dur_a},ease:"power2.in",immediateRender:false}},{t0:.3f});'
                   f'tl.fromTo("#lousa",{{x:{ax:.1f},y:{ay:.1f}}},{{x:{bx:.1f},y:{by:.1f},duration:{dur_b},ease:"power3.out",immediateRender:false}},{t0 + dur_a:.3f});'
                   f'tl.fromTo("#lousa",{{x:{bx:.1f},y:{by:.1f}}},{{x:{x1:.1f},y:{y1:.1f},duration:{dur_c},ease:"sine.inOut",immediateRender:false}},{t0 + dur_a + dur_b:.3f});')
        fim_ant = t0 + dur_a + dur_b + dur_c
        ant = (x, y)
    return out


def _mmss(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def momentos(spec, dur):
    """os cartões do storyboard: a abertura com o título, cada folha (com o que é circulado, sublinhado, apontado ou
    escrito à mão, e quando) e o tempo sem folha. [(de, ate, título, detalhe)], em português claro."""
    out = []
    T = spec.get("titulo")
    if T and T.get("ate", 0) > 0:
        txt = " ".join("".join(p[0] for p in ln).strip() for ln in T.get("linhas") or [])
        out.append((0.0, T["ate"], "Abertura com o título", f'"{txt}"'))
    VERBO = {"circulo": "circula", "sublinhado": "sublinha", "seta": "seta", "mao": "escreve"}
    FIN = spec.get("final")
    fim_folhas = dur
    if FIN and FIN.get("linhas"):
        fim_folhas = float(FIN.get("de", dur - 4.0))
        txt = " ".join("".join(p[0] for p in ln).strip() for ln in FIN["linhas"])
        out.append((fim_folhas, dur, "Cartão do final", f'"{txt}"'))
    for D in spec.get("documentos") or []:
        out.append((D["de"], D["ate"], "Documento na tela inteira", D.get("titulo") or ""))
    for F in spec.get("folhas") or []:
        if F["de"] >= fim_folhas - 0.3:
            continue
        F = dict(F, ate=min(F["ate"], fim_folhas))
        F = folha_pronta(F)
        its = {i["id"]: i["texto"] for i in F.get("itens") or []}
        raiz = next((i["texto"] for i in F.get("itens") or [] if i.get("pilula")), None) or \
            next(iter(its.values()), "esquema")
        marcas = []
        for M in F.get("marcas") or []:
            alvo = M.get("texto") or its.get(M.get("alvo"), "")
            marcas.append(f'{VERBO.get(M["tipo"], M["tipo"])}{(" " + chr(34) + alvo + chr(34)) if alvo else ""} em {_mmss(M["t"])}')
        out.append((F["de"], F["ate"], f"Folha · {raiz}", " · ".join(marcas)))
    out.sort()
    vazios, t = [], 0.0
    for a, b, *_ in out:
        if a - t >= 0.4:
            vazios.append((t, a, "Folha vazia", ""))
        t = max(t, b)
    if dur - t >= 0.4:
        vazios.append((t, dur, "Folha vazia", ""))
    return sorted(out + vazios)


def capcut_dados(pj):
    """o que o projeto do CapCut lê no modo caderno (só no clique do botão: gerar.py com VE_CAPCUT=1):
    - o vídeo-base: a faixa dela (quadro.mp4) no lugar do quadro de cima, num fundo da cor da folha;
    - cada momento (título, folha, folha vazia, documento, final) como uma imagem da tela inteira no fim do tempo dela,
      já com as marcas desenhadas e com a janela do quadro transparente (o documento cobre tudo);
    - a legenda como texto do CapCut, no lugar e na fonte do vídeo.
    Grava cache/capcut_camadas.json e cache/capcut_textos.json (o formato do capcut_antigo.py)."""
    sys.path.insert(0, AQUI)
    from config import Projeto, hyperframes
    from PIL import Image
    import capcut_antigo as ca
    P = Projeto(pj)
    E, S = P.edicao(), P.S
    C, spec, dur = S["caderno"], E.get("caderno") or {}, float(E["duracao"])
    comp = P.path("composicao")
    qt, qb = int(C["quadro"]["topo"] * H), int(C["quadro"]["base"] * H)
    base = os.path.join(comp, "assets", "aroll_caderno.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(comp, "assets", "quadro.mp4"),
                    "-f", "lavfi", "-i", f"color=c={C['fundo']}:s={W}x{H}:r=30", "-filter_complex",
                    f"[1][0]overlay=0:{qt}:shortest=1[v]", "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "18",
                    "-preset", "veryfast", "-c:a", "copy", base], check=True)
    # as imagens: a composição sem o vídeo e sem a legenda, fotografada no fim de cada momento
    tmp = P.path("cache", "capcut_caderno")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    h_ = open(os.path.join(comp, "index.html"), encoding="utf-8").read()
    h_ = h_.replace("</style>", ".leg, #aroll { visibility: hidden !important; }\n</style>", 1)
    open(os.path.join(tmp, "index.html"), "w", encoding="utf-8").write(h_)
    os.symlink(os.path.join(comp, "assets"), os.path.join(tmp, "assets"))
    mom = momentos(spec, dur)
    tempos = [round((a + b) / 2, 2) if t_.startswith("Documento") or b - a <= 0.7 else round(max(a + 0.35, b - 0.3), 2)
              for a, b, t_, _ in mom]
    subprocess.run([*hyperframes(), "snapshot", "--at", ",".join(map(str, tempos)), "--no-end", "--describe", "false",
                    "-o", os.path.join(tmp, "q"), "--timeout", "30000"], cwd=tmp, check=True, capture_output=True)
    import regras
    fotos = regras.ordem_quadros([f for f in os.listdir(os.path.join(tmp, "q")) if f.startswith("frame-")])
    os.makedirs(os.path.join(comp, "assets", "img"), exist_ok=True)
    extras, avisos = [], ["a lousa troca de folha sem deslizar no CapCut, e os círculos, sublinhados e palavras à mão "
                          "aparecem já desenhados (cada folha é uma imagem)"]
    for k, ((a, b, t_, _), f) in enumerate(zip(mom, fotos)):
        im = Image.open(os.path.join(tmp, "q", f)).convert("RGBA").resize((W, H))
        if not t_.startswith("Documento"):          # a janela do quadro dela fica transparente (o vídeo-base aparece)
            buraco = Image.new("RGBA", (W, qb - qt), (0, 0, 0, 0))
            im.paste(buraco, (0, qt))
        arq = f"img/caderno-{k:02d}.png"
        im.save(os.path.join(comp, "assets", arq))
        extras.append({"de": round(a, 3), "ate": round(b, 3), "camada": ca.midia(arq, (0, 0, W, H))})
    shutil.rmtree(tmp, ignore_errors=True)
    # a legenda
    LJ = _json(P.path("cache", "caderno_legendas.json"))
    fonte_arq = LJ.get("fonte") or os.path.join(P.padrao_dir, "fontes", "Inter-Variable.ttf")
    ca.PASTA_FONTES = P.path("cache", "fontes")
    os.makedirs(ca.PASTA_FONTES, exist_ok=True)
    textos = []
    for x in LJ.get("legendas") or []:
        f = ca.fonte(fonte_arq, x["px"], LJ.get("peso"))
        pal = ca.bloco([x["texto"]], f, x["px"], LJ.get("lh", 1.18), 0, x["cx"], x["topo"], LJ.get("cor", "#ffffff"))
        fs_ = [p.pop("_f", None) for p in pal]
        textos.append({"tipo": "legenda", "de": x["de"], "ate": x["ate"], "palavras": pal, "fonte": next((v for v in fs_ if v), None)})
    if P.p.get("movimento") in ("suave", "palavra", "maquina"):
        avisos.append("o movimento da legenda não vai pro CapCut (ela aparece e some)")
    json.dump({"trechos": [{"de": 0.0, "camadas": [{"tipo": "pessoa", "janela_ini": [0, 0, 1], "janela_fim": [0, 0, 1], "pb": False}]}],
               "extras": extras, "video_base": os.path.basename(base), "avisos": avisos, "audio": {}},
              open(P.path("cache", "capcut_camadas.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"fonte": fonte_arq, "textos": textos}, open(P.path("cache", "capcut_textos.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    return len(extras), len(textos)


def gerar_projeto(pj):
    """o vídeo de verdade (chamado pelo gerar.py no estilo de modo caderno): o esquema que o Claude escreveu em
    edicao.json -> "caderno" ({"assunto", "titulo", "folhas"}, formato no PLAYBOOK do estilo) vira composicao/index.html.
    Grava também a duração e as legendas ([texto, i, j]) que o storyboard, a conferência e o Ajuste fino leem."""
    sys.path.insert(0, AQUI)
    from config import Projeto
    import voz
    P = Projeto(pj)
    E = P.edicao()
    spec = E.get("caderno")
    if not spec:
        sys.exit("falta o esquema da folha (edicao.json -> caderno): o Claude escreve pela fala antes de montar")
    W_ = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
    W_ = voz.alinhar(P, W_)                    # legenda nunca antes da fala
    som = P.path("composicao/assets/aroll_som.mp4")      # música escolhida (motor/som.py), senão o som do vídeo dela
    opc = {"fonte": P.fonte_video()[0], "peso": (P.S.get("legenda") or {}).get("peso") or P.S["fonte"].get("peso"),
           "cor": P.cores_video()["texto"], "caixa": P.p.get("fonte_caixa"), "desloca": P.p.get("legenda_desloca"),
           "mov": P.p.get("movimento"), "som": som if os.path.isfile(som) else None}
    aroll = P.path("composicao/assets/aroll.mp4")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", aroll],
                               capture_output=True, text=True).stdout)
    t_ate = (spec.get("titulo") or {}).get("ate", 0)
    # as legendas: as que o caderno já fez ficam (ela pode ter mudado o texto no Ajuste fino; tirar e mover ajustam os
    # números das palavras); a 1ª vez, ou se não batem mais com a fala, o motor divide em blocos de até 3 palavras
    E0 = P.edicao()
    legs = E0.get("legendas") if "legendas_caderno" in E0 else None
    if not legs or any(not (0 <= l_[1] <= l_[2] < len(W_)) for l_ in legs):
        legs = [[_texto_bloco(W_, b_), b_[0], b_[-1]] for b_ in _grupos(W_, 0, dur, P.S["legenda"].get("palavras_max", 3))
                if W_[b_[-1]]["e"] > t_ate]
    opc["legendas"] = legs
    assin = "1"
    montar(P.dir, spec, P.path("composicao"), 0.0, None, P.S, W_, P.padrao_dir, opc)
    h_ = open(P.path("composicao/index.html"), encoding="utf-8").read()
    dur = float(re.search(r'data-duration="([\d.]+)"', h_).group(1))
    sys.path.insert(0, AQUI)
    import json_seguro
    with json_seguro.editar(P.path("edicao.json")) as e:
        e["duracao"], e["legendas"], e["legendas_caderno"] = dur, legs, assin
    return P.path("composicao/index.html")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 1:
        print(gerar_projeto(a[0]))
        sys.exit(0)
    de = float(a[a.index("--de") + 1]) if "--de" in a else 0.0
    ate = float(a[a.index("--ate") + 1]) if "--ate" in a else None
    print(montar(a[0], _json(a[1]), a[2], de, ate))
