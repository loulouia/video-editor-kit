"""Monta o vídeo de um padrão NARRADO (padrao.json -> "modo": "narrado"; padrão produzido, Amanda 2026-11-14).
Chamado pelo compor_camadas.py. Lê o plano do motor/narrado.py (edicao.json -> trechos) e grava:
  composicao/assets/aroll_comp.mp4  as imagens com movimento + telas especiais, com a voz (e música/efeitos), 24 quadros/s
                                    com cada quadro repetido (o "travadinho" da referência: a tela muda 12 vezes por segundo)
  cache/layouts.json                um trecho por troca de imagem (o storyboard faz um cartão por trecho)
A legenda NÃO entra aqui: é o gerar_narrado.py (por cima, no HyperFrames). O valor que conta subindo entra aqui.

Cada pedaço fica em cache/segmentos/<chave>.mp4: refazer depois de uma troca refaz só os pedaços que mudaram.
Uso: python motor/montar_narrado.py projetos/<video>
"""
import hashlib, json, os, re, subprocess, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ, tela_segura
import regras

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 12            # imagens novas por segundo (o "travadinho"); o montar() lê do padrão: travado.fps_efetivo
FPS_ARQ = 24                          # o arquivo sai com 24 quadros/s, cada imagem repetida 24/FPS vezes
EXT_VIDEO = (".mp4", ".mov", ".m4v", ".webm")
hexrgb = lambda h: tuple(int(h.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)) if len(h.lstrip("#")) == 6 else \
    tuple(int(c * 2, 16) for c in h.lstrip("#")[:3])


# ---------- texturas ----------
def textura_tecido(cor, seed=7):
    """cor chapada com os cantos um pouco mais escuros. A trama de tecido, o grão e o amassadinho vêm do papel que passa
    por cima de tudo (textura_papel_overlay, na composição), como na referência."""
    base = np.ones((H, W, 3), np.float32) * np.array(hexrgb(cor), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    vin = 1 - 0.06 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
    return Image.fromarray(np.clip(base * vin[..., None], 0, 255).astype(np.uint8))


def textura_papel_overlay(seed, cfg, w=W, h=H):
    """o "papel amassadinho" que passa por cima de TUDO, legenda inclusive (Amanda, 2026-11-14, escolhida numa comparação):
    cinza médio (128 = não muda nada) com a trama de tecido da referência (linhas finas a cada `trama_px`), grão fino,
    um amassado bem pequeno (células de ~8 e ~24 px) e os cantos mais escuros. Entra em "soft-light" por cima do vídeo.
    cfg = padrao.json -> papel.textura. Devolve uma imagem cinza (L) do tamanho do vídeo."""
    import cv2
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    tr = cfg.get("trama_px", 11)
    lh = (np.sin(2 * np.pi * yy / tr + r.normal(0, 0.6, (H, 1)).cumsum(0) * 0.02) > 0.86).astype(np.float32) * r.uniform(0.5, 1, (H, 1))
    lv = (np.sin(2 * np.pi * xx / tr + r.normal(0, 0.6, (1, W)).cumsum(1) * 0.02) > 0.86).astype(np.float32) * r.uniform(0.5, 1, (1, W))
    t = -(lh + lv) * cfg.get("trama", 5.0)
    g = r.normal(0, 1, (H, W)).astype(np.float32)
    t += (g + cv2.GaussianBlur(g, (0, 0), 0.8) * 1.5) * cfg.get("grao", 2.6)
    m1 = cv2.resize(r.normal(0, 1, (H // 8, W // 8)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    m2 = cv2.resize(r.normal(0, 1, (H // 24, W // 24)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    t += (np.abs(m1) * -1 + 0.6) * cfg.get("amassado", 3.2) + m2 * cfg.get("amassado", 3.2) / 2
    vin = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
    t -= vin * cfg.get("vinheta", 0.10) * 128
    im = Image.fromarray(np.clip(128 + t, 0, 255).astype(np.uint8))
    return im if (w, h) == (W, H) else im.resize((w, h), Image.LANCZOS)


def textura_papel(cor, seed=11):
    rng = np.random.default_rng(seed)
    base = np.ones((H, W, 3), np.float32) * np.array(hexrgb(cor), np.float32)
    ruido = np.asarray(Image.fromarray((rng.normal(128, 40, (H // 2, W // 2))).clip(0, 255).astype(np.uint8))
                       .resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2)), np.float32) - 128
    yy, xx = np.mgrid[0:H, 0:W]
    vin = 1 - 0.07 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
    out = (base + ruido[..., None] * 0.06) * vin[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# ---------- imagem em tela cheia com movimento ----------
def quadro_movido(img, s, dx):
    """img já do tamanho que cobre a tela (mesma proporção ou mais); s = escala (≥1), dx = deslocamento em fração da largura."""
    iw, ih = img.size
    c = max(W / iw, H / ih)
    vw, vh = W / (c * s), H / (c * s)
    cx = iw / 2 + dx * W / c
    cx = min(max(cx, vw / 2), iw - vw / 2)
    cy = ih / 2
    x0, y0 = max(0.0, cx - vw / 2), max(0.0, cy - vh / 2)      # arredondamento nunca deixa a caixa sair da imagem
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, min(iw, x0 + vw), min(ih, y0 + vh)))


def carregar_imagem(caminho):
    im = ImageOps.exif_transpose(Image.open(caminho)).convert("RGB")
    c = max(W / im.width, H / im.height) * 1.2       # folga pro zoom sem perder nitidez
    if c > 1:
        im = im.resize((round(im.width * c), round(im.height * c)), Image.LANCZOS)
    return im


def quadros_de_video(caminho, inicio, n):
    """n quadros a 12/s de um vídeo, a partir de `inicio`, cobrindo a tela com folga; repete se o vídeo acabar."""
    tw, th = round(W * 1.2), round(H * 1.2)
    vf = f"fps={FPS},scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th}"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{inicio}", "-i", caminho, "-vf", vf, "-frames:v", str(n),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, stdin=subprocess.DEVNULL).stdout
    k = len(raw) // (tw * th * 3)
    fr = [Image.frombuffer("RGB", (tw, th), raw[i * tw * th * 3:(i + 1) * tw * th * 3]) for i in range(k)]
    if not fr:
        return []
    return [fr[i % len(fr)] for i in range(n)]


# ---------- jeito de mostrar no narrado (Amanda, 2026-11-17: "para os jeitos que não têm mídia, deixe o fundo preto") ----
# Só a voz: onde ela apareceria, fica preto. B1 = tela preta (só a legenda); L08 celular no centro; L09 topo e L15 embaixo
# (acima e abaixo da legenda do meio, nunca em cima dela; L09G/L15G = maiores, a legenda sai do meio); L12 cartão no fundo preto. Medidas: motor/layouts_universais.json.
S_JEITO = None   # o padrão (posto pelo montar), pra altura da legenda no Topo maior/Embaixo maior


JEITOS_GRANDES = {"L09G": "L09", "L15G": "L15"}   # Topo maior / Embaixo maior: a legenda sai do meio e a foto cresce


def caixa_jeito(jeito, cy_leg, px_leg, tela, S=None):
    """onde a imagem de um jeito fica (px: x0, y0, x1, y1), a camada do layout universal e o centro da legenda.
    Topo/Embaixo: acima/abaixo da legenda do meio; Topo maior/Embaixo maior (Amanda, 2026-11-17: "as 2 opções de
    tamanho"): a legenda vai pra legenda.posicao_jeitos do padrão e a foto ocupa o espaço que sobra."""
    base_j = JEITOS_GRANDES.get(jeito, jeito)
    U = {l["codigo"]: l for l in json.load(open(os.path.join(AQUI, "layouts_universais.json"), encoding="utf-8"))["insercao"]}
    if base_j not in U:
        return None, None, cy_leg
    cam = next(c for c in U[base_j]["camadas"] if c.get("tipo") == "midia")
    folga = px_leg * 1.1
    if jeito in JEITOS_GRANDES and S:
        import narrado
        cy_leg = narrado.centro_legenda(S, px_leg, W, H, jeito)[1]
    topo, base = tela["seguro_topo"] * H + 0.01 * H, (tela["seguro_base"] - tela.get("folga_base_texto", 0)) * H
    ml, mr = tela["midia_esquerda"] * W, tela["midia_direita"] * W
    if base_j == "L08":
        cx = cam["caixa"]
        bw, bh = (cx[2] - cx[0]) / 100 * W, (cx[3] - cx[1]) / 100 * H
        box = [(W - bw) / 2, (H - bh) / 2, (W + bw) / 2, (H + bh) / 2]
    elif base_j == "L09":
        box = [ml, topo, mr, cy_leg - folga]
    elif base_j == "L15":
        box = [ml, cy_leg + folga, mr, base]
    else:   # L12
        cx = cam["caixa"]
        box = [cx[0] / 100 * W, cx[1] / 100 * H, cx[2] / 100 * W, cx[3] / 100 * H]
    return box, cam, cy_leg


def midias_tela_jeito(t, cy_leg, px_leg, S):
    """onde a imagem do jeito fica (fração da tela), pro Ajuste fino clicar e arrastar: a caixa do jeito ou a dela."""
    j = t.get("jeito")
    if not j or j == "B1":
        return []
    if t.get("caixa_jeito"):
        c = t["caixa_jeito"]
        return [[round(c[0] / 100, 4), round(c[1] / 100, 4), round(c[2] / 100, 4), round(c[3] / 100, 4)]]
    from config import tela_segura
    box, _, _ = caixa_jeito(j, cy_leg, px_leg, tela_segura(S), S)
    return [[round(box[0] / W, 4), round(box[1] / H, 4), round(box[2] / W, 4), round(box[3] / H, 4)]] if box else []


def quadro_jeito(q, jeito, cy_leg, px_leg, tela, caixa=None):
    """caixa = o lugar que ela arrastou no Ajuste fino (% da tela; 2026-11-17, todo padrão): vale como ela pôs."""
    if jeito == "B1":
        return Image.new("RGB", (W, H))
    box, cam, _ = caixa_jeito(jeito, cy_leg, px_leg, tela, S_JEITO)
    if box is not None and caixa:
        box = [caixa[0] / 100 * W, caixa[1] / 100 * H, caixa[2] / 100 * W, caixa[3] / 100 * H]
    if box is None:
        return q
    bx0, by0, bx1, by1 = (round(v) for v in box)
    bw, bh = max(bx1 - bx0, 10), max(by1 - by0, 10)
    m = round((cam.get("moldura_pct") or 0) * W / 100)
    r = round((cam.get("raio_pct") or 0) * W / 100)
    # a imagem entra INTEIRA, nunca cortada (Amanda, 2026-11-17: "cortando a imagem não faz sentido"): q é a imagem
    # original (não o quadro de tela cheia); fora do celular a caixa encolhe pro formato dela, centrada no lugar
    if not m:
        k = min(bw / q.width, bh / q.height)
        nw, nh = max(round(q.width * k), 2), max(round(q.height * k), 2)
        bx0, by0 = bx0 + (bw - nw) // 2, by0 + (bh - nh) // 2
        bw, bh = nw, nh
        peca = q.resize((bw, bh), Image.BICUBIC)
    else:   # celular: a imagem inteira dentro da tela, a moldura em volta (sobra = tela escura do celular)
        iw, ih = bw - 2 * m, bh - 2 * m
        k = min(iw / q.width, ih / q.height)
        im = q.resize((max(round(q.width * k), 2), max(round(q.height * k), 2)), Image.BICUBIC)
        kf = max(iw / q.width, ih / q.height)    # o que sobra na tela do celular = a mesma foto, desfocada e escura
        fundo = q.resize((max(round(q.width * kf), iw), max(round(q.height * kf), ih)), Image.BICUBIC)
        fundo = fundo.crop(((fundo.width - iw) // 2, (fundo.height - ih) // 2, (fundo.width - iw) // 2 + iw, (fundo.height - ih) // 2 + ih))
        tela_cel = Image.eval(fundo.filter(ImageFilter.GaussianBlur(max(iw // 18, 4))), lambda v: int(v * 0.55))
        tela_cel.paste(im, ((iw - im.width) // 2, (ih - im.height) // 2))
        mi = Image.new("L", (iw, ih), 0)
        ImageDraw.Draw(mi).rounded_rectangle([0, 0, iw - 1, ih - 1], radius=max(r - m, 0), fill=255)
        peca = Image.new("RGB", (bw, bh), (18, 18, 18))
        peca.paste(tela_cel, (m, m), mi)
    out = Image.new("RGB", (W, H))
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=min(r, bw // 2, bh // 2), fill=255)
    out.paste(peca, (bx0, by0), mask)
    return out


def quadros_jeito(t, tempos, abs_, desde=0.0):
    """os quadros ORIGINAIS de um trecho com jeito de mostrar (sem o corte de tela cheia): a foto inteira, ou o vídeo
    no formato dele."""
    arq = abs_(t["midias"]["M1"]) if (t.get("midias") or {}).get("M1") else None
    if not arq or not os.path.exists(arq):
        return [Image.new("RGB", (W, H))] * len(tempos)
    if arq.lower().endswith(EXT_VIDEO):
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", arq], capture_output=True, text=True).stdout.strip().split(",")
        vw, vh = (int(r[0]), int(r[1])) if len(r) >= 2 and r[0].isdigit() else (W, H)
        k = min(W / vw, H / vh)
        tw, th = max(round(vw * k / 2) * 2, 2), max(round(vh * k / 2) * 2, 2)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t.get('inicio_midia', 0) + desde}", "-i", arq, "-vf",
                              f"fps={FPS},scale={tw}:{th}", "-frames:v", str(len(tempos)), "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, stdin=subprocess.DEVNULL).stdout
        n = len(raw) // (tw * th * 3)
        fr = [Image.frombuffer("RGB", (tw, th), raw[i * tw * th * 3:(i + 1) * tw * th * 3]) for i in range(n)]
        return [fr[i % len(fr)] for i in range(len(tempos))] if fr else [Image.new("RGB", (W, H))] * len(tempos)
    im = ImageOps.exif_transpose(Image.open(arq)).convert("RGB")
    return [im] * len(tempos)


def quadros_n1(t, tempos, NR, abs_, desde=0.0):
    """quadros de um trecho de foto/vídeo em tela cheia, nos `tempos` (s desde o começo do trecho); `desde` = quanto
    do vídeo já passou (a imagem que sai numa transição continua de onde estava)."""
    arq = abs_(t["midias"]["M1"]) if (t.get("midias") or {}).get("M1") else None
    dur = t["ate"] - t["de"]
    if not arq or not os.path.exists(arq):
        return [Image.new("RGB", (W, H))] * len(tempos)
    mv = lambda tt: regras.movimento_narrado(t["mov"], tt, NR["movimento"]["tipos"], dur)
    if arq.lower().endswith(EXT_VIDEO):
        fr = quadros_de_video(arq, t.get("inicio_midia", 0) + desde, len(tempos))
        return [quadro_movido(q, *mv(tt)) for q, tt in zip(fr, tempos)] or [Image.new("RGB", (W, H))] * len(tempos)
    im = carregar_imagem(arq)
    return [quadro_movido(im, *mv(tt)) for tt in tempos]


def transicao(novos, antigos, tipo, m):
    """os primeiros `m` quadros entram com a transição: fusão (a nova aparece por cima da antiga em degraus, no
    travadinho) ou empurrar (a nova desce de cima e empurra a antiga pra baixo, freando)."""
    out = list(novos)
    for k in range(min(m, len(novos), len(antigos))):
        p = (k + 1) / (m + 1)
        if tipo == "fusao":
            out[k] = Image.blend(antigos[k], novos[k], p)
        else:
            e = regras._sai_freando(p)
            tela = Image.new("RGB", (W, H))
            tela.paste(antigos[k], (0, round(H * e)))
            tela.paste(novos[k], (0, round(-H + H * e)))
            out[k] = tela
    return out


# ---------- colagem tipo álbum ----------
def polaroid(img, larg, pb=True, borda=0.06, rot=0.0):
    im = ImageOps.exif_transpose(Image.open(img)).convert("RGB")
    if pb:
        im = ImageOps.grayscale(im).convert("RGB")
        im = ImageOps.autocontrast(im, cutoff=1)
    alt = round(larg * 1.12)
    im = ImageOps.fit(im, (larg, alt), Image.LANCZOS, centering=(0.5, 0.35))
    b = round(larg * borda)
    f = Image.new("RGBA", (larg + 2 * b, alt + 2 * b + round(b * 1.6)), (244, 240, 230, 255))
    f.paste(im, (b, b))
    return sombra(f.rotate(rot, Image.BICUBIC, expand=True))


def sombra(im, raio=14, opac=0.28, desce=8):
    pad = raio * 3
    s = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    a = im.getchannel("A").point(lambda v: int(v * opac))
    s.paste(Image.new("RGBA", im.size, (40, 30, 20, 255)), (pad, pad + desce), a)
    s = s.filter(ImageFilter.GaussianBlur(raio))
    s.alpha_composite(im, (pad, pad))
    return s


def recorte_png(caminho, larg):
    im = Image.open(caminho).convert("RGBA")
    im = im.resize((larg, round(im.height * larg / im.width)), Image.LANCZOS)
    return sombra(im, raio=10, opac=0.22, desce=5)


def texto_img(txt, fonte, px, cor, rot=0.0, peso=None):
    f = ImageFont.truetype(fonte, px)
    if peso:
        try:
            f.set_variation_by_axes([peso])
        except Exception:
            pass
    bb = f.getbbox(txt)
    im = Image.new("RGBA", (bb[2] - bb[0] + px, bb[3] - bb[1] + px), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((px / 2 - bb[0], px / 2 - bb[1]), txt, font=f, fill=hexrgb(cor) + (255,))
    return im.rotate(rot, Image.BICUBIC, expand=True) if rot else im


def rabisco(pontos, cor, larg=4, w=W, h=H):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(x * w, y * h) for x, y in pontos]
    d.line(pts, fill=hexrgb(cor) + (230,), width=larg, joint="curve")
    return im


def curva(p0, p1, p2, n=24):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]


def pecas_colagem(P, x, C, abs_):
    """peças da colagem na ordem em que entram: [(imagem RGBA, centro x, centro y em fração da tela)].
    Posições medidas na referência (Gstaad Guy, 6–7 s)."""
    F = lambda k: P.padrao(C[k])
    fotos = [abs_(f) for f in x.get("fotos", []) if os.path.exists(abs_(f))]
    out = []
    if x.get("titulo"):
        out.append((texto_img(x["titulo"], F("titulo_fonte"), 92, C["cor_titulo"]), 0.5, 0.31))
    if len(fotos) > 0:
        out.append((polaroid(fotos[0], 290, rot=-3), 0.28, 0.52))
    if len(fotos) > 1:
        out.append((polaroid(fotos[1], 280, rot=2.5), 0.73, 0.51))
    if x.get("recorte") and os.path.exists(abs_(x["recorte"])):
        out.append((recorte_png(abs_(x["recorte"]), 330), 0.5, 0.55))
    elif len(fotos) > 2:
        out.append((polaroid(fotos[2], 320, pb=False, rot=0.5), 0.5, 0.55))
    if x.get("objeto") and os.path.exists(abs_(x["objeto"])):
        out.append((recorte_png(abs_(x["objeto"]), 360), 0.47, 0.61))
    et = x.get("etiquetas", [])
    for k, (tx, cx, cy, r) in enumerate([(e, *pos) for e, pos in zip(et, [(0.34, 0.375, 4), (0.68, 0.37, -3), (0.25, 0.655, 0)])]):
        im = texto_img(tx, F("etiqueta_fonte"), 34 if k < 2 else 40, C["cor_rabisco"], rot=r, peso=600)
        fundo = Image.new("RGBA", (im.width + 24, im.height + 8), (238, 233, 220, 235))
        fundo.alpha_composite(im, (12, 4))
        out.append((sombra(fundo, raio=6, opac=0.15, desce=3), cx, cy))
    rab = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for pts in (curva((0.40, 0.385), (0.43, 0.395), (0.44, 0.43)), curva((0.61, 0.38), (0.58, 0.39), (0.565, 0.43)),
                curva((0.36, 0.69), (0.55, 0.675), (0.72, 0.688)), curva((0.40, 0.703), (0.55, 0.694), (0.68, 0.70))):
        rab.alpha_composite(rabisco(pts, C["cor_rabisco"], 4))
    out.append((rab, 0.5, 0.5))
    if x.get("nome"):
        out.append((texto_img(x["nome"], F("nome_fonte"), 96, C["cor_nome"], rot=12), 0.71, 0.655))
    return out


def quadro_colagem(fundo, pecas, t, dur):
    """t em s desde o começo; as peças entram uma a cada 2 quadros (12/s) com um pulinho; a colagem toda aproxima devagar."""
    tela = fundo.copy().convert("RGBA")
    entra = min(0.12, (dur * 0.6) / max(len(pecas), 1))
    for k, (im, cx, cy) in enumerate(pecas):
        t0 = k * entra
        if t < t0:
            continue
        e = 0.9 + 0.1 * min((t - t0) / (2 / FPS), 1)
        pi = im if e >= 0.999 else im.resize((max(1, round(im.width * e)), max(1, round(im.height * e))), Image.BICUBIC)
        tela.alpha_composite(pi, (round(cx * W - pi.width / 2), round(cy * H - pi.height / 2)))
    s = 1 + 0.06 * min(t / max(dur, 0.1), 1)
    return quadro_movido(tela.convert("RGB"), s, 0)


# ---------- contador ----------
def fmt_valor(v, sep):
    return f"{int(round(v)):,}".replace(",", sep)


def quadro_contador(fundo, ct, t, dur, fonte, px, peso, cx, cy, cor):
    alvo = float(ct["valor"])
    k = regras._sai_freando(t / max(min(ct.get("duracao_s", 1.2), dur), 0.1))
    txt = f'{ct.get("prefixo", "")}{fmt_valor(alvo * k, ct.get("sep", "."))}{ct.get("sufixo", "")}'
    im = fundo.copy()
    f = ImageFont.truetype(fonte, px)
    try:
        f.set_variation_by_axes([14, peso])
    except Exception:
        pass
    bb = f.getbbox(txt)
    ImageDraw.Draw(im).text((cx - (bb[2] - bb[0]) / 2 - bb[0], cy - (bb[3] - bb[1]) / 2 - bb[1]), txt, font=f, fill=cor)
    return im


# ---------- som ----------
def lufs(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args + ["-vn", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return float(m[-1]) if m else None


def efeitos_narrado(E, S):
    """sons só nos momentos fortes (decisão da Amanda): começo da colagem, tela de cor e valor subindo."""
    if not E.get("efeitos_sonoros"):
        return []
    ES = (S.get("audio") or {}).get("efeitos_sonoros") or {}
    usos = ES.get("sons", {"colagem": "whoosh", "tela_cor": "impacto", "contador": "dinheiro"})
    pasta = os.path.join(RAIZ, "_audio", "efeitos")
    arqs = sorted(os.listdir(pasta)) if os.path.isdir(pasta) else []
    out, vez = [], {}
    for x in E.get("especiais", []):
        uso = usos.get("contador" if x.get("contador") else x["tipo"])
        cand = [f for f in arqs if f.lower().startswith((uso or "-") + "-")]
        if not cand:
            continue
        k = vez.get(uso, 0); vez[uso] = k + 1
        out.append({"t": x["de"], "arquivo": os.path.join(pasta, cand[k % len(cand)]), "uso": uso})
    return out


def montar(P):
    global FPS, S_JEITO
    S, E = P.S, P.edicao()
    FPS = int((S.get("travado") or {}).get("fps_efetivo", 12))   # Amanda escolheu 8 numa comparação (2026-11-14)
    REP = max(1, FPS_ARQ // FPS)
    NR, TC, C = S["narrado"], S["tela_cor"], S["colagem"]
    D = E["duracao"]
    AS = P.assets
    abs_ = lambda f: f if os.path.isabs(f) else os.path.join(AS, f)
    SEGC = P.path("cache", "segmentos")
    os.makedirs(SEGC, exist_ok=True)
    TMP = P.path("cache", "narrado_tmp")
    os.makedirs(TMP, exist_ok=True)
    AVISOS = []
    cor_tela = (P.p.get("cores") or {}).get("fundo") or TC["cor"]   # a cor que ela escolheu na aba Escolhas (Cores → Fundo)
    leg = S["legenda"]
    px_leg = round(leg["tamanho_pct_altura"] * H)
    import narrado
    cx_leg, cy_leg = narrado.centro_legenda(S, px_leg)
    filtro = P.filtro()
    cod = [os.path.getmtime(os.path.join(AQUI, f)) for f in ("montar_narrado.py", "regras.py")]
    fundos = {}

    def fundo(tipo):
        if tipo not in fundos:
            fundos[tipo] = textura_tecido(cor_tela) if tipo == "cor" else textura_papel(C["fundo"])
        return fundos[tipo]

    segs, info, usadas, n_cache = [], [], set(), 0
    TRS = E["trechos"]
    for k_t, t in enumerate(TRS):
        ant = TRS[k_t - 1] if t.get("entrada") and k_t else None
        f0, f1 = int(np.ceil(t["de"] * FPS - 1e-6)), int(np.ceil(t["ate"] * FPS - 1e-6))
        if f1 <= f0:
            continue
        n = f1 - f0
        esp = next((x for x in E.get("especiais", []) if abs(x["de"] - t["de"]) < 0.01), {}) if t.get("especial") else {}
        arq = abs_(t["midias"]["M1"]) if (t.get("midias") or {}).get("M1") else None
        dep = {"t": t, "n": n, "esp": esp, "cor": cor_tela if t["layout"] == "N2" else None, "filtro": filtro if t["layout"] == "N1" else "",
               "arq": [arq, os.path.getmtime(arq) if arq and os.path.exists(arq) else None], "cod": cod, "fps": FPS, "ant": ant and [ant, (lambda f: os.path.getmtime(f) if f and os.path.exists(f) else None)(abs_(ant["midias"]["M1"]) if (ant.get("midias") or {}).get("M1") else None)],
               "S": {k: S.get(k) for k in ("narrado", "tela_cor", "colagem", "perfil", "legenda", "fonte")}}
        if esp.get("tipo") == "colagem":
            dep["fotos"] = [(f, os.path.getmtime(abs_(f)) if os.path.exists(abs_(f)) else None)
                            for f in esp.get("fotos", []) + [esp.get("recorte"), esp.get("objeto")] if f]
        chave = hashlib.sha1(json.dumps(dep, sort_keys=True, default=str).encode()).hexdigest()[:20]
        seg = os.path.join(SEGC, chave + ".mp4")
        usadas.add(chave)
        info.append({"de": t["de"], "ate": t["ate"], "layout": t["layout"], "chave": chave, "zoom": None, "zoom_anim": None,
                     "rosto_tela": None, "midias_tela": midias_tela_jeito(t, cy_leg, px_leg, S), "camadas": [], "legenda_centro": leg["posicao"],
                     "assunto": t.get("assunto"), "mov": t.get("mov")})
        segs.append(seg)
        if os.path.exists(seg):
            n_cache += 1
            continue
        tempos = [(f0 + k) / FPS - t["de"] for k in range(n)]
        if t["layout"] == "N1":
            if not arq or not os.path.exists(arq):
                AVISOS.append(f"{t['de']:.1f} s: imagem que falta ({(t.get('midias') or {}).get('M1') or 'nenhuma'}) — tela preta")
            _tl = tela_segura(S)
            S_JEITO = S

            def _q(tt, ts, desde=0.0):   # jeito de mostrar escolhido na aba Mídias: a imagem inteira, fundo preto
                if tt.get("jeito"):
                    return [quadro_jeito(q, tt["jeito"], cy_leg, px_leg, _tl, tt.get("caixa_jeito")) for q in quadros_jeito(tt, ts, abs_, desde)]
                return quadros_n1(tt, ts, NR, abs_, desde)
            quadros = _q(t, tempos)
            if ant and ant.get("layout") == "N1":
                tr = (NR.get("transicoes") or {}).get(t["entrada"], {})
                m = max(1, round(tr.get("duracao_s", 0.3) * FPS))
                d_ant = ant["ate"] - ant["de"]
                antigos = _q(ant, [d_ant + x for x in tempos[:m]], d_ant)
                quadros = transicao(quadros, antigos, t["entrada"], m)
        elif t["layout"] == "N2":
            ct = esp.get("contador")
            if ct:
                ct = dict(ct, sep=TC["contador"].get("separador_milhar", "."), duracao_s=TC["contador"].get("duracao_s", 1.2))
                quadros = [quadro_contador(fundo("cor"), ct, tt, t["ate"] - t["de"], P.fonte_video()[0], px_leg,
                                           S["fonte"].get("peso", 500), cx_leg, cy_leg, hexrgb(P.cores_video()["texto"])) for tt in tempos]
            else:
                quadros = [fundo("cor")] * n
        elif t["layout"] == "N3":
            pecas = pecas_colagem(P, esp, C, abs_)
            quadros = [quadro_colagem(fundo("papel"), pecas, tt, t["ate"] - t["de"]) for tt in tempos]
        else:   # N4 print do perfil
            tela = fundo("papel").copy().convert("RGBA")
            if arq and os.path.exists(arq):
                pr = Image.open(arq).convert("RGBA")
                lw = round(W * S.get("perfil", {}).get("largura_pct", 0.62))
                pr = pr.resize((lw, round(pr.height * lw / pr.width)), Image.LANCZOS)
                pr = sombra(pr, raio=12, opac=0.18, desce=6)
                tela.alpha_composite(pr, (round(W / 2 - pr.width / 2), round(H * 0.5 - pr.height / 2)))
            else:
                AVISOS.append(f"{t['de']:.1f} s: print do perfil sem arquivo")
            tela = tela.convert("RGB")
            quadros = [quadro_movido(tela, 1 + 0.03 * tt / max(t["ate"] - t["de"], 0.1), 0) for tt in tempos]
        vf = ["-vf", filtro] if filtro and t["layout"] == "N1" else []
        pr = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(FPS_ARQ), "-i", "-"] + vf + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                               "-pix_fmt", "yuv420p", "-r", str(FPS_ARQ), seg + ".parte.mp4"], stdin=subprocess.PIPE)
        for q in quadros:
            b = q.convert("RGB").tobytes()
            for _ in range(REP):   # cada imagem repetida: o "travadinho" (8 imagens por segundo num vídeo de 24)
                pr.stdin.write(b)
        pr.stdin.close()
        pr.wait()
        os.replace(seg + ".parte.mp4", seg)

    # som (Amanda, 2026-11-14: "mesma altura do vídeo original"): voz firme e constante (compressor), música um tanto
    # abaixo da voz, efeitos com o pico um tanto abaixo do pico da voz, e no fim o volume total do padrão (audio.lufs)
    AROLL = os.path.join(AS, "aroll.mp4")
    AU = S.get("audio") or {}
    VZ = AU.get("voz") or {}
    voz_wav = os.path.join(TMP, "voz.wav")
    cadeia = VZ.get("ffmpeg") or "anull"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", AROLL, "-vn", "-af", cadeia, "-ac", "2", "-ar", "48000", voz_wav], check=True)
    aud, af, k_in = ["-i", voz_wav], "[0:a]anull", 1
    MU = E.get("musica")
    if MU and not MU.get("confirmada"):
        AVISOS.append("música sem \"confirmada\": true — não entrou (a música é sempre confirmada com ela)")
        MU = None
    voz_lufs = lufs(["-i", voz_wav])
    if MU:
        marq = os.path.join(RAIZ, MU["arquivo"])
        mus = lufs(["-t", f"{D}", "-i", marq])
        abaixo = MU.get("abaixo_da_voz_db", (AU.get("musica") or {}).get("abaixo_da_voz_db", 11))
        ganho = (voz_lufs - abaixo) - mus if voz_lufs is not None and mus is not None else -abaixo
        aud += ["-stream_loop", "-1", "-ss", f"{MU.get('inicio_s', 0)}", "-t", f"{D}", "-i", marq]
        af = f"[1:a]volume={ganho:.2f}dB,afade=t=out:st={max(D - 1.5, 0):.3f}:d=1.5[m];[0:a][m]amix=inputs=2:normalize=0:duration=first"
        print(f"música: {MU['arquivo']} ({ganho:+.1f} dB, {abaixo} dB abaixo da voz)")
        k_in = 2
    EF = efeitos_narrado(E, S)
    if EF:
        def pico(arq):
            r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", arq, "-vn", "-af", "volumedetect", "-f", "null", "-"],
                               capture_output=True, text=True).stderr
            m = re.findall(r"max_volume:\s+(-?[\d.]+) dB", r)
            return float(m[-1]) if m else -6.0
        pv = pico(voz_wav)
        abaixo_ef = ((AU.get("efeitos_sonoros") or {}).get("abaixo_do_pico_da_voz_db", 3))
        partes = []
        for k, ef in enumerate(EF):
            aud += ["-i", ef["arquivo"]]
            g = (pv - abaixo_ef) - pico(ef["arquivo"])
            ms = int(max(ef["t"] - 0.05, 0) * 1000)
            partes.append(f"[{k_in + k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={g:.2f}dB,adelay={ms}|{ms}[e{k}]")
        af = af + "[vz];" + ";".join(partes) + ";[vz]" + "".join(f"[e{k}]" for k in range(len(EF))) + \
             f"amix=inputs={len(EF) + 1}:normalize=0:duration=first"
    mix = os.path.join(TMP, "mix.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + aud + ["-filter_complex", af + "[a]", "-map", "[a]", "-t", f"{D}",
                    "-ar", "48000", mix], check=True)
    audio = os.path.join(TMP, "audio.m4a")
    norm = "anull"
    if AU.get("lufs") is not None and lufs(["-i", mix]) is not None:
        # volume total do padrão (a referência é bem alta, -7,6 LUFS): ganho + limitador, medindo o resultado e
        # corrigindo até chegar perto do alvo; o limitador come volume, então o ganho sobe a cada volta
        lim = 10 ** (AU.get("pico_max_db", -1.5) / 20)
        ganho, final = AU["lufs"] - lufs(["-i", mix]), None
        for _ in range(6):
            norm = f"volume={ganho:.2f}dB,alimiter=limit={lim:.3f}:level=false:attack=1:release=50:asc=1"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mix, "-af", norm, "-c:a", "aac", "-b:a", "192k", audio], check=True)
            final = lufs(["-i", audio])
            if final is None or abs(AU["lufs"] - final) < 0.3:
                break
            ganho += (AU["lufs"] - final) * 1.5
            if ganho > 24:
                break
        print(f"volume final: {final} LUFS (alvo {AU['lufs']})")
        if final is not None and AU["lufs"] - final > 1:
            AVISOS.append(f"o volume ficou em {final:.1f} LUFS, abaixo do alvo do estilo ({AU['lufs']}): mais que isso distorce")
    else:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mix, "-c:a", "aac", "-b:a", "192k", audio], check=True)
    lista = os.path.join(TMP, "lista.txt")
    open(lista, "w", encoding="utf-8").write("".join(f"file '{s}'\n" for s in segs))
    OUT = os.path.join(AS, "aroll_comp.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-i", audio, "-map", "0:v",
                    "-map", "1:a", "-c:v", "copy", "-c:a", "copy", "-t", f"{D}", "-movflags", "+faststart", OUT], check=True)
    json.dump({"trechos": info, "rascunho": False, "avisos": AVISOS, "modo": "narrado",
               "audio": {"musica": MU and {"arquivo": MU["arquivo"]}, "efeitos": [{"t": e["t"], "arquivo": os.path.relpath(e["arquivo"], RAIZ)} for e in EF]}},
              open(P.path("cache/layouts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for f in os.listdir(SEGC):
        if f.endswith(".mp4") and f.split(".")[0] not in usadas:
            os.remove(os.path.join(SEGC, f))
    for a in AVISOS:
        print("⚠️ ", a)
    print(f"pedaços: {len(segs) - n_cache} refeitos, {n_cache} reaproveitados")
    print(f"gerado: {OUT} ({len(info)} trechos, {FPS} imagens por segundo)")


if __name__ == "__main__":
    montar(Projeto(sys.argv[1]))
