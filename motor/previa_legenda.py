"""Prévia da legenda de todo estilo: o bloco como o vídeo faz, com o mesmo código (o encaixe legenda_composta.compor,
o mesmo da composição gerar_layouts.py), numa imagem transparente de
1080×1920 que a aba Escolhas põe por cima do vídeo dela (Amanda, 2026-11-13: "a prévia não está fidedigna ao padrão").

Uso (pelo servidor.py, /legenda-previa.png): png(S, texto, fonte, cor_texto, cor_destaque, so) -> bytes PNG.
texto na sintaxe do legenda_composta.ler ("o nome dessa habilidade|1 é / curadoria.|2"; sem "|" = bloco simples).
so = número da palavra (0, 1, ...): só ela desenhada, no lugar final dela no bloco inteiro (a entrada palavra por palavra
do celular: uma imagem por palavra, como o vídeo põe uma peça por palavra).
"""
import io, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import legenda_composta as LC
from config import layouts_de, tela_segura
import regras

W, H = 1080, 1920


def _rgb(h):
    h = (h or "#ffffff").lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def png(S, texto, fonte, cor_texto=None, cor_destaque=None, so=None):
    cap = S.get("legenda") or {}
    import config
    cfg = config.cfg_legenda(S, fonte)
    sombra = config.sombra_legenda(S)
    bases = layouts_de(S)["bases"]
    centro = (bases[0].get("legenda_centro") or 67) / 100 * H
    grupos = LC.ler(config.caixa_txt(texto, config.caixa_da_legenda(cap)))     # legenda.caixa, um valor só ("normal": como veio)
    bloco = LC.compor(grupos, cfg, fonte, centro_y=centro)
    ct, cd = _rgb(cor_texto), _rgb(cor_destaque or cor_texto)
    fontes = {}
    mask_txt = Image.new("L", (W, H), 0)
    mask_dst = Image.new("L", (W, H), 0)
    todas = Image.new("L", (W, H), 0)          # o bloco inteiro: o lugar e a redução são sempre os do bloco todo
    ordem = 0
    for ln in bloco:
        f = fontes.setdefault(ln["px"], LC.truetype(fonte, ln["px"], cfg.get("peso")))
        d = ImageDraw.Draw(mask_dst if ln.get("nivel") == 2 else mask_txt)   # palavra grande = cor de destaque
        dt = ImageDraw.Draw(todas)
        x, antes = ln["x"], " "
        for ch in ln["txt"]:
            if ch != " " and antes == " " and x != ln["x"]:
                ordem += 1
            if so is None or ordem == so:
                d.text((x, ln["y"]), ch, font=f, fill=255)
            dt.text((x, ln["y"]), ch, font=f, fill=255)
            x += LC.avanco(f, ch) + ln["esp"] * ln["px"]
            antes = ch
        ordem += 1
    tinta = Image.composite(Image.new("L", (W, H), 255), mask_txt, mask_dst)
    bb = todas.getbbox()
    # área segura do editor: bloco mais largo que a área diminui por igual e fica dentro (como o gerar_layouts.py)
    t = tela_segura(S)
    SL, SR = (v * W for v in regras.faixa_legenda(t, None if not bb else bb[3] / H))   # no centro, como o vídeo (2026-12-09)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if not bb:
        b = io.BytesIO(); out.save(b, "PNG"); return b.getvalue()
    esc = min(1.0, (SR - SL) / (bb[2] - bb[0]))
    camadas = []
    for m, cor in ((mask_txt, ct), (mask_dst, cd)):
        im = Image.merge("RGBA", tuple(Image.new("L", (W, H), v) for v in cor) + (m,))
        camadas.append(im)
    s = Image.new("L", (W, H), 0)
    s.paste(tinta, (0, sombra.get("desce_px", 3)))
    s = s.filter(ImageFilter.GaussianBlur(sombra.get("desfoque_px", 6))).point(lambda v: int(v * sombra.get("opacidade", .35)))
    sombra_im = Image.merge("RGBA", (Image.new("L", (W, H), 0),) * 3 + (s,))
    for c in [sombra_im] + camadas:
        out = Image.alpha_composite(out, c)
    pad = 24
    box = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(W, bb[2] + pad), min(H, bb[3] + pad))
    pedaco = out.crop(box)
    if esc < 0.999:
        pedaco = pedaco.resize((round(pedaco.width * esc), round(pedaco.height * esc)), Image.LANCZOS)
    cx, cy = (bb[0] + bb[2]) / 2, (box[1] + box[3]) / 2
    x0 = cx - pedaco.width / 2
    x0 = SL - (bb[0] - box[0]) * esc if x0 + (bb[0] - box[0]) * esc < SL else x0
    x0 = min(x0, SR - pedaco.width + (box[2] - bb[2]) * esc)
    final = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    final.alpha_composite(pedaco, (round(x0), round(cy - pedaco.height / 2)))
    b = io.BytesIO()
    final.save(b, "PNG", optimize=True)
    return b.getvalue()
