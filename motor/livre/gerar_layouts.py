"""Gera composicao/index.html (HyperFrames) de um padrão com LAYOUTS (ex.: amanda-dinamico), por cima do vídeo
montado por motor/montar_layouts.py (aroll_comp.mp4 + cache/layouts.json). Chamado pelo gerar.py.

- Legendas: cada bloco é montado pelo motor/legenda_composta.py (o mesmo código das provas aprovadas) e desenhado em
  imagens com a fonte do padrão — fica idêntico às provas. Bloco simples entra inteiro; bloco composto entra palavra
  por palavra, cada uma quando é falada, já na posição final. Posição: legenda_centro do layout do trecho, empurrada
  pra baixo do queixo (ou pra cima da cabeça) se encostar no rosto na tela (PLAYBOOK §0).
- Textos soltos (etiqueta amarela, nome da pessoa), flash branco e final preto com a palavra do CTA.

edicao.json:
  "legendas": [["o que a_maioria|1 / não sabe|2", i, j], ["simples assim", i, j]]  (i, j = palavras de aroll.words.json;
               sintaxe da legenda_composta.ler: |1 média, |2 grande, "_" junta, " / " separa grupos)
  "legendas_negativo": [índices], "legenda_posicao": {"<índice>": 40}  (centro em %, opcional)
  "textos": [{"de", "ate", "texto", "estilo": "etiqueta" | "nome", "caixa": [x0, y0] (%)}]
  "gancho": {"de": 0, "ate": 4.0, "texto": "..."}  (título do começo escolhido na aba Escolhas; padrao.json -> textos.gancho:
            no alto, centralizado, na fonte e na cor do texto do vídeo — igual à prévia do celular da aba Escolhas)
  "flash_branco": [segundo do corte, ...], "final_preto": {"de": 88.0, "texto": "mira"}
Uso: python motor/gerar_layouts.py projetos/<video>
"""
import html, json, os, shutil, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, tela_segura, tempo_legenda
import legenda_composta as LC
import regras

P = Projeto(sys.argv[1])
import legenda_divide as LD
LD.no_projeto(P)   # bloco simples nunca passa de legenda.palavras_max (Amanda, 2026-11-12)
S, M, E = P.S, P.M, P.edicao()
W, H = 1080, 1920
D = E["duracao"]
WORDS = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
import voz   # legenda nunca antes da fala: o início de cada palavra pelo som da voz (Amanda, 2026-11-12)
WORDS = voz.alinhar(P, WORDS)
from config import aplicar_caixa
E = aplicar_caixa(E, WORDS, P.caixa)   # maiúsculas/minúsculas dos Detalhes da fonte (2026-11-18)
LAYJ = json.load(open(P.path("cache/layouts.json"), encoding="utf-8"))
TRE = LAYJ["trechos"]
CAP = S["legenda"]
CFG = dict(CAP.get("composta", {}))
CFG["pequena_px"] = CFG.get("pequena_px", CAP.get("tamanho_px", 62))
FONTE, _ = P.fonte_video()     # a fonte da marca escolhida na aba Escolhas, ou a do padrão
FONTE = P.fonte_peso(S["fonte"].get("peso"))    # itálico feito pelo motor: a cópia inclinada (Escolhas, 2026-11-16)
CORES = P.cores_video()         # texto (legenda) e destaque (palavras grandes, etiquetas); sem escolha, branco
MOV = P.p.get("movimento") if P.p.get("movimento") in ("suave", "palavra", "maquina") else None   # motor/movimento.js
hexrgb = lambda h: tuple(int(h.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)) if len(h.lstrip("#")) == 6 else \
    tuple(int(c * 2, 16) for c in h.lstrip("#")[:3])
TELA = tela_segura(S)   # área segura do editor (config.AREA_SEGURA), a mesma pra todo padrão
SOMBRA = CAP.get("sombra", {"opacidade": 0.35, "desfoque_px": 6, "desce_px": 3})
r3 = lambda x: round(x, 3)
esc = html.escape
LEG = os.path.join(P.assets, "leg")
shutil.rmtree(LEG, ignore_errors=True)
os.makedirs(LEG)
os.makedirs(os.path.join(P.assets, "fonts"), exist_ok=True)
FONT_FILE = os.path.basename(FONTE)
shutil.copy2(FONTE, os.path.join(P.assets, "fonts", FONT_FILE))
AVISOS = list(LAYJ.get("avisos", []))


def aviso(msg):
    AVISOS.append(msg)
    print("⚠️ ", msg)


_fontes = {}


def fonte(px):
    if px not in _fontes:
        _fontes[px] = ImageFont.truetype(FONTE, px)
    return _fontes[px]


def desenhar(txt, px, esp, com_sombra=True, cor=None):
    """texto como imagem, letra por letra igual ao legenda_composta.desenhar; devolve (imagem RGBA, dx, dy) onde
    dx, dy = deslocamento da imagem em relação à origem do texto."""
    f = fonte(px)
    pad = int(px * 0.4)
    larg = int(LC.largura(txt, f, px, esp)) + 2 * pad
    a = Image.new("L", (larg, int(px * 1.6) + 2 * pad), 0)
    d = ImageDraw.Draw(a)
    x = pad
    for ch in txt:
        d.text((x, pad), ch, font=f, fill=255)
        x += f.getlength(ch) + esp * px
    im = Image.new("RGBA", a.size, (255, 255, 255, 0))
    if com_sombra:
        s = Image.new("L", a.size, 0)
        s.paste(a, (0, SOMBRA["desce_px"]))
        s = s.filter(ImageFilter.GaussianBlur(SOMBRA["desfoque_px"])).point(lambda v: int(v * SOMBRA["opacidade"]))
        im = Image.merge("RGBA", (Image.new("L", a.size, 0),) * 3 + (s,))
    rgb = hexrgb(cor or CORES["texto"])
    branco = Image.merge("RGBA", tuple(Image.new("L", a.size, v) for v in rgb) + (a,))
    im = Image.alpha_composite(im, branco)
    bb = im.getbbox() or (0, 0, 1, 1)
    return im.crop(bb), bb[0] - pad, bb[1] - pad


def trechos_em(a, b):
    # a imagem do trecho vizinho que encosta por menos de 1 quadro não é obstáculo da legenda (Amanda, 2026-11-12)
    return [t for t in TRE if regras.ao_mesmo_tempo(t["de"], t["ate"], a, b)] or \
        [t for t in TRE if t["de"] < b and t["ate"] > a] or [min(TRE, key=lambda t: abs(t["de"] - a))]


def no_rosto(a, b):
    rs = [t["rosto_tela"] for t in trechos_em(a, b) if t.get("rosto_tela")]
    return (min(r[1] for r in rs), max(r[3] for r in rs)) if rs else None


# lugar da legenda escolhido nas Escolhas (Amanda, 2026-12-01): config.lugar_legenda move o bloco pronto, só isso
from config import lugar_legenda as _lugar_leg
LUG_LEG = (P.p.get("legenda_lugar"), P.p.get("legenda_desloca") or 0)

# ---------- legendas ----------
out, tl = [], []
TEXTOS = []   # cada texto como texto (não imagem), pro projeto do CapCut (motor/capcut.py) -> cache/textos.json
add = out.append
NEG = set(E.get("legendas_negativo", []))
POS = {int(k): v for k, v in E.get("legenda_posicao", {}).items()}
L = E.get("legendas", [])
ini = [WORDS[i]["s"] for _, i, _ in L]
nimg = 0
for n, (txt, i, j) in enumerate(L):
    a = 0.0 if n == 0 and WORDS[i]["s"] < 0.3 else WORDS[i]["s"]     # o vídeo já começa falando
    b = WORDS[j]["e"] + CAP.get("fim_extra_s", 0.25)
    if n + 1 < len(L):
        b = min(b, ini[n + 1])
    b = min(b, D)
    _lt = tempo_legenda(E, i, j)      # tempo puxado no Ajuste fino (Amanda, 2026-11-18)
    if _lt:
        a, b = _lt[0], min(_lt[1], D)
    if b - a < 0.1:
        continue
    grupos = LC.ler(txt.lower() if CAP.get("minusculas", True) else txt)
    composto = any(nv for g in grupos for _, nv in g)
    bloco = LC.compor(grupos, CFG, FONTE, centro_y=960)
    neg = n in NEG
    pecas = []      # (imagem, x, y, ordem da palavra)
    ordem = 0
    for ln in bloco:
        f = fonte(ln["px"])
        x = ln["x"]
        palavra, x_ini = "", x
        for ch in ln["txt"] + " ":
            if ch == " ":
                if palavra:
                    im, dx, dy = desenhar(palavra, ln["px"], ln["esp"], not neg,
                                          CORES["destaque"] if ln.get("nivel") == 2 and not neg else None)   # palavra grande = destaque
                    pecas.append((im, x_ini + dx, ln["y"] + dy, ordem, ln.get("nivel"), palavra, ln["px"], ln["y"]))   # último: topo do texto (origem da linha)
                    ordem += 1
                palavra = ""
                x += f.getlength(ch) + ln["esp"] * ln["px"]
                x_ini = x
                continue
            palavra += ch
            x += f.getlength(ch) + ln["esp"] * ln["px"]
    # área segura do celular (Amanda, 2026-11-11): o bloco nunca encosta nas laterais cortadas nem embaixo da coluna de
    # ícones à direita (config.AREA_SEGURA, igual pra todo padrão; fração da largura). Bloco mais largo que a área:
    # diminui por igual (as imagens das palavras), centralizado na área segura; nunca cortado
    # acima do coração do Reels a coluna de ícones ainda não começou: o bloco que fica todo acima dela pode ir até a
    # margem simétrica da esquerda (regras.direita_texto, Amanda 2026-11-13). Tenta primeiro com a margem do lugar do
    # layout; se o bloco acabar descendo até os ícones, encaixa de novo com a margem dos ícones.
    SL, SRn = TELA.get("seguro_esquerda", 0) * W, TELA.get("seguro_direita", 1) * W
    centro = POS.get(n, None)
    centro = centro / 100 if centro is not None else trechos_em(a, a + 0.05)[0]["legenda_centro"]
    h0 = max(pc[2] + pc[0].height for pc in pecas) - min(pc[2] for pc in pecas)
    SR = regras.direita_texto(TELA, centro + h0 / 2 / H) * W
    pecas0 = pecas
    for _vez in range(2):
        pecas = pecas0
        x0b, x1b = min(pc[1] for pc in pecas), max(pc[1] + pc[0].width for pc in pecas)
        if x0b < SL - 1 or x1b > SR + 1:
            esc_ = min(1.0, (SR - SL) / (x1b - x0b))
            cxb, cyb = (x0b + x1b) / 2, (min(pc[2] for pc in pecas) + max(pc[2] + pc[0].height for pc in pecas)) / 2
            novos = []
            for im, x, y, o, nv, pal, px, oy in pecas:
                if esc_ < 0.999:
                    im = im.resize((max(1, round(im.width * esc_)), max(1, round(im.height * esc_))), Image.LANCZOS)
                novos.append((im, cxb + (x - cxb) * esc_, cyb + (y - cyb) * esc_, o, nv, pal, px * esc_, cyb + (oy - cyb) * esc_))
            nx0, nx1 = min(pc[1] for pc in novos), max(pc[1] + pc[0].width for pc in novos)
            desl = (SL - nx0) if nx0 < SL else (SR - nx1) if nx1 > SR else 0
            pecas = [(im, round(x + desl, 2), y, o, nv, pal, px, oy) for im, x, y, o, nv, pal, px, oy in novos]
        topo = min(pc[2] for pc in pecas)
        base = max(pc[2] + pc[0].height for pc in pecas)
        h = base - topo
        alvo = centro * H - h / 2
        # nada embaixo da legenda que importa (Amanda, 2026-11-12): ela não cobre o rosto NEM as imagens à frente
        # (caixas que o montar_layouts.py mediu na tela, "midias_tela") e termina acima da margem de baixo da área segura,
        # com folga (config.AREA_SEGURA → folga_base_texto). Escolhe a posição livre mais perto da do layout.
        g = TELA["folga_rosto"] * H
        y_min = TELA["seguro_topo"] * H
        y_max = (TELA["seguro_base"] - TELA.get("folga_base_texto", 0)) * H - h
        x0c, x1c = min(pc[1] for pc in pecas), max(pc[1] + pc[0].width for pc in pecas)
        obst = []
        rr = no_rosto(a, b)
        if rr:
            obst.append((rr[0] * H, rr[1] * H, True))
        for tr in trechos_em(a, b):
            for mx0, my0, mx1, my1 in tr.get("midias_tela") or []:
                if mx0 * W < x1c and mx1 * W > x0c:
                    obst.append((my0 * H, my1 * H, False))
        prob = None
        if n not in POS:
            alvo, prob = regras.lugar_legenda(alvo, h, obst, y_min, y_max, g)   # motor/regras.py (testado)
        else:
            alvo = min(max(alvo, y_min), y_max)
        if SR > SRn + 1 and x1c > SRn + 1 and regras.direita_texto(TELA, (alvo + h) / H) * W < SR - 1:
            SR = SRn          # desceu até os ícones: volta pra margem dos ícones e encaixa de novo
            continue
        break
    if prob:
        aviso(f"legenda {n} {a:.2f}-{b:.2f} \"{txt}\": sem lugar livre — encostou {'na imagem' if prob == 'imagem' else 'no rosto'}")
    # LUGAR DA LEGENDA (Amanda, 2026-12-01, pedido nomeando o estilo Amanda: "Sim, mas com cuidado para não quebrar nada do
    # que já funciona ... deslocando o bloco todo de legenda para cima ou para baixo, e não mudar NADA em como ela é
    # construída"): o bloco acima já está montado e encaixado como sempre; aqui ele só é movido inteiro (config.lugar_legenda),
    # parando antes do rosto, das imagens, da área segura e da coluna de ícones. Sem a escolha (ou com a posição que ela
    # mesma deu a esta legenda) nada muda.
    if (LUG_LEG[0] or LUG_LEG[1]) and n not in POS:
        _im = [(o0, o1) for o0, o1, r in obst if not r]
        _livre = lambda y: (all(y * H + h <= o0 - g or y * H >= o1 + g for o0, o1 in _im)
                            and (x1c <= SRn + 1 or regras.direita_texto(TELA, y + h / H) * W >= x1c - 1))
        alvo = _lugar_leg(alvo / H, h / H, rr[0] if rr else None, rr[1] if rr else None, LUG_LEG[0], LUG_LEG[1],
                          TELA["seguro_topo"], TELA["seguro_base"] - TELA.get("folga_base_texto", 0), TELA["folga_rosto"],
                          livre=_livre) * H
    dy = alvo - topo
    timing = None
    if composto:
        if ordem == j - i + 1:
            timing = [WORDS[i + k]["s"] for k in range(ordem)]
        else:
            aviso(f"legenda {n} \"{txt}\": {ordem} palavras na legenda × {j - i + 1} na fala — entra inteira")
    imgs = []
    casa = ordem == j - i + 1          # cada imagem é uma palavra falada: dá pra saber o tempo de cada uma
    for im, x, y, o, nv, pal, px, oy in pecas:
        nome = f"leg/{n:03d}_{o:02d}.png"
        im.save(os.path.join(P.assets, nome))
        nimg += 1
        if MOV:   # movimento do texto (motor/movimento.js): a palavra vira um bloco com tempo, duração, letras e destaque
            tw = WORDS[i + o] if casa else None
            cur = (f'<i class="mvcur" style="width:{max(5, round(px * 0.09))}px;height:{round(im.height * 0.8)}px;'
                   f'top:{round(im.height * 0.1)}px"></i>') if MOV == "maquina" else ""
            imgs.append(f'<span class="w mvw" id="c{n}w{o}" data-t="{r3(tw["s"]) if tw else ""}" data-d="{r3(tw["e"] - tw["s"]) if tw else 0.3}" '
                        f'data-n="{len(pal)}" data-dest="{1 if nv == 2 else 0}" style="left:{x}px;top:{round(y + dy)}px;'
                        f'width:{im.width}px;height:{im.height}px"><img class="mvx" src="assets/{nome}" alt="">{cur}</span>')
            continue
        imgs.append(f'<img class="w" id="c{n}w{o}" src="assets/{nome}" alt="" style="left:{x}px;top:{round(y + dy)}px">')
        if timing and o and timing[o] > a + 0.02:
            tl.append(f'tl.set("#c{n}w{o}", {{opacity: 0}}, {r3(a)}); tl.set("#c{n}w{o}", {{opacity: 1}}, {r3(min(timing[o], b - 0.05))});')
    TEXTOS.append({"tipo": "legenda", "n": n, "de": r3(a), "ate": r3(b), "negativo": neg,
                   "palavras": [{"txt": pal, "x": round(x, 1), "y": round(y + dy, 1), "w": im.width, "h": im.height,
                                 "px": round(px, 1), "grande": nv == 2, "oy": round(oy + dy, 1),
                                 "cor": CORES["destaque"] if nv == 2 and not neg else CORES["texto"],
                                 "t": r3(timing[o]) if timing and o < len(timing) else None}
                                for im, x, y, o, nv, pal, px, oy in pecas]})
    mv = f' data-mv-bloco data-a="{r3(a)}" data-b="{r3(b)}" data-fala="{1 if timing else 0}"' if MOV else ""
    add(f'<div id="cap{n}" class="clip cap{" neg" if neg else ""}" data-start="{r3(a)}" data-duration="{r3(b - a)}" '
        f'data-track-index="6"{mv}>{"".join(imgs)}</div>')

# ---------- textos soltos ----------
TX = S.get("textos", {})
for n, t in enumerate(E.get("textos", [])):
    st = TX.get(t.get("estilo", "nome"), {})
    x0, y0 = t.get("caixa", [5, 20])[:2]
    if st.get("fundo") and CORES["escolhido"]:      # etiqueta: o fundo vira a cor de destaque do vídeo
        st = dict(st, fundo=CORES["destaque"])
    box = (f'background:{st["fundo"]};padding:4px 14px;border-radius:{st.get("raio_px", 0)}px;' if st.get("fundo") else
           f'text-shadow:0 {SOMBRA["desce_px"]}px {SOMBRA["desfoque_px"]}px rgba(0,0,0,{SOMBRA["opacidade"]});')
    mv = f' data-mv-bloco data-a="{r3(t["de"])}" data-b="{r3(t["ate"])}" data-fala="1"' if MOV else ""
    cls = f' mvw" data-t="{r3(t["de"])}" data-d="{r3(min(0.8, t["ate"] - t["de"]))}" data-n="{len(t["texto"])}" data-dest="0' if MOV else ""
    inner = (f'<span class="mvx" style="display:inline-block">{esc(t["texto"])}</span>'
             + ('<i class="mvcur" style="width:.09em;height:.8em;top:.18em"></i>' if MOV == "maquina" else "")) if MOV else esc(t["texto"])
    TEXTOS.append({"tipo": "texto", "de": r3(t["de"]), "ate": r3(t["ate"]), "texto": t["texto"], "x_pct": x0, "y_pct": y0,
                   "px": st.get("px", 44), "cor": st.get("cor", "#fff"), "fundo": st.get("fundo"),
                   "raio_px": st.get("raio_px", 0)})
    add(f'<div id="tx{n}" class="clip" data-start="{r3(t["de"])}" data-duration="{r3(t["ate"] - t["de"])}" data-track-index="7"{mv}>'
        f'<div class="tx{cls}" style="left:{x0}%;top:{y0}%;font-size:{st.get("px", 44)}px;color:{st.get("cor", "#fff")};{box}">'
        f'{inner}</div></div>')

# ---------- título do começo (gancho, aba Escolhas; Amanda 2026-11-11) ----------
GA = E.get("gancho")
if GA and GA.get("texto"):
    st = TX.get("gancho", {})
    sh = f'text-shadow:0 {SOMBRA["desce_px"]}px {SOMBRA["desfoque_px"] * 2}px rgba(0,0,0,{SOMBRA["opacidade"] + 0.1});'
    mv = f' data-mv-bloco data-a="{r3(GA["de"])}" data-b="{r3(GA["ate"])}" data-fala="0"' if MOV else ""
    # acima do coração do Reels o título pode ir até a margem simétrica da esquerda (regras.direita_texto): conta as
    # linhas com a largura dos ícones (o pior caso) e vê se o título acaba acima deles
    _lpx = max(1.0, (TELA.get("seguro_direita", 1) - max(st.get("lados", 9) / 100, TELA.get("seguro_esquerda", 0))) * W)
    _nl = max(1, -(-len(GA["texto"]) * st.get("px", 76) * 0.56 // _lpx))
    _fim = st.get("topo", 15) / 100 + _nl * st.get("px", 76) * st.get("entrelinha", 1.08) / H
    TELA_G = dict(TELA, seguro_direita=regras.direita_texto(TELA, _fim))
    TEXTOS.append({"tipo": "gancho", "de": r3(GA["de"]), "ate": r3(GA["ate"]), "texto": GA["texto"], "px": st.get("px", 76),
                   "topo_pct": st.get("topo", 15), "esq_pct": max(st.get("lados", 9), TELA.get("seguro_esquerda", 0) * 100),
                   "dir_pct": max(st.get("lados", 9), (1 - TELA_G.get("seguro_direita", 1)) * 100),
                   "entrelinha": st.get("entrelinha", 1.08), "espacamento": st.get("espacamento", -0.02), "cor": CORES["texto"]})
    add(f'<div id="gancho" class="clip" data-start="{r3(GA["de"])}" data-duration="{r3(GA["ate"] - GA["de"])}" data-track-index="7"{mv}>'
        f'<div style="position:absolute;left:{max(st.get("lados", 9), TELA.get("seguro_esquerda", 0) * 100)}%;'
        f'right:{max(st.get("lados", 9), (1 - TELA_G.get("seguro_direita", 1)) * 100)}%;top:{st.get("topo", 15)}%;'
        f'text-align:center;font-family:Padrao;font-size:{st.get("px", 76)}px;line-height:{st.get("entrelinha", 1.08)};'
        f'letter-spacing:{st.get("espacamento", -0.02)}em;color:{CORES["texto"]};{sh}">{esc(GA["texto"])}</div></div>')

# ---------- final preto com a palavra do CTA ----------
TR = S.get("transicoes", {})
FP = E.get("final_preto")
if FP:
    c = TR.get("final_preto", {})
    palavra = FP["texto"].upper() if c.get("maiusculas", True) else FP["texto"]
    px = c.get("px_max", 300)
    esp = CAP.get("composta", {}).get("espacamento_grande", -0.045)
    while px > 60 and LC.largura(palavra, fonte(px), px, esp) > c.get("largura_max", 0.85) * W:
        px -= 4
    im, dx, dy = desenhar(palavra, px, esp, False)
    im.save(os.path.join(P.assets, "leg/final.png"))
    TEXTOS.append({"tipo": "final", "de": r3(FP["de"]), "ate": r3(D), "texto": palavra, "px": px,
                   "y": round(c.get("centro", 0.45) * H), "cor": CORES["texto"]})
    add(f'<div id="final" class="clip" data-start="{r3(FP["de"])}" data-duration="{r3(D - FP["de"])}" data-track-index="5" '
        f'style="background:#000"><img src="assets/leg/final.png" alt="" style="position:absolute;left:{(W - im.width) // 2}px;'
        f'top:{round(c.get("centro", 0.45) * H - im.height / 2)}px"></div>')

# ---------- flash branco ----------
FB = TR.get("flash_branco", {})
flashes = E.get("flash_branco", [])
if len(flashes) > FB.get("por_video_max", 2):
    aviso(f"{len(flashes)} flashes brancos (o estilo pede no máximo {FB.get('por_video_max', 2)})")
nq = max(FB.get("quadros", [2, 4]))
for n, t in enumerate(flashes):
    d = nq / 30
    add(f'<div id="fl{n}" class="clip" data-start="{r3(max(t - d, 0))}" data-duration="{r3(d + 1 / 30)}" data-track-index="8" '
        f'style="background:#fff;opacity:0"></div>')
    tl.append(f'tl.fromTo("#fl{n}", {{opacity: 0}}, {{opacity: 1, duration: {r3(d)}, ease: "power1.in"}}, {r3(max(t - d, 0))});'
              f' tl.set("#fl{n}", {{opacity: 0}}, {r3(t)});')

page = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<title>{esc(P.p.get("titulo", os.path.basename(P.dir)))}</title>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
{P.faces_css([S["fonte"].get("peso"), (S.get("legenda") or {}).get("peso"), ((S.get("legenda") or {}).get("composta") or {}).get("peso"), ((S.get("textos") or {}).get("gancho") or {}).get("peso"), (S.get("titulo") or {}).get("peso")], os.path.join(P.assets, "fonts"))}
body {{ margin: 0; background: #000; -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }}  /* a letra igual em toda tela que mostra a montagem (render, Ajuste fino, storyboard): Amanda, 2026-11-14 */
#root {{ position: relative; width: 100%; height: 100%; overflow: hidden; font-family: "Padrao", sans-serif; font-weight: {S["fonte"]["peso"]}; color: {CORES["texto"]}; }}
.clip {{ position: absolute; inset: 0; }}
.cam {{ position: absolute; inset: 0; }}
.cam video {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
.cap .w {{ position: absolute; }}
.mvw img {{ display: block; }}
.mvcur {{ position: absolute; left: 0; display: block; background: {CORES["texto"]}; box-shadow: 0 0 10px rgba(255,255,255,.5); opacity: 0; }}
/* PLAYBOOK 3.3 — efeito negativo: as letras invertem as cores do vídeo atrás */
.cap.neg .w {{ mix-blend-mode: difference; }}
.tx {{ position: absolute; white-space: nowrap; line-height: 1.15; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{D}">
<div id="cam" class="cam"><video id="aroll" src="assets/aroll_comp.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{D}" data-track-index="0"></video></div>
{chr(10).join(out)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(tl)}
window.MV_MODO = {json.dumps(MOV or "")};
{open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "movimento.js"), encoding="utf-8").read()}
window.__timelines["main"] = tl;
</script>
</body>
</html>
"""
open(P.path("composicao/index.html"), "w", encoding="utf-8").write(page)
json.dump({"fonte": FONTE, "peso": S["fonte"].get("peso"), "sombra": SOMBRA, "textos": TEXTOS},
          open(P.path("cache/textos.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"index.html gerado ({S['nome']} v{S['versao']} / marca {M['nome']}): {len(TRE)} trechos, {len(L)} legendas "
      f"({nimg} imagens de palavra), {len(E.get('textos', []))} textos, {len(flashes)} flash(es), "
      f"final preto: {'sim' if FP else 'não'}{' — RASCUNHO (recorte sem tirar o fundo)' if LAYJ.get('rascunho') else ''}")
