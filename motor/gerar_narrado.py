"""Gera composicao/index.html (HyperFrames) de um padrão NARRADO (padrão produzido, Amanda 2026-11-14), por cima do
vídeo do motor/montar_narrado.py (aroll_comp.mp4). Chamado pelo gerar.py.

Legenda (medida na referência): pequena, branca, sem caixa, no meio da tela (legenda.posicao); blocos de até 3 palavras
(edicao.json -> legendas, do narrado.py). Cada palavra aparece SECA no quadro em que é falada, já no lugar final: o bloco
inteiro é centrado na área segura e a 1ª palavra não anda quando as outras chegam. O tempo de cada palavra cai na grade
de 12 quadros/s (o "travadinho"). Sem legenda na colagem, no print do perfil e enquanto o valor conta subindo (o valor
é a própria legenda daquele momento, desenhado no vídeo pelo montar_narrado.py).

Uso: python motor/gerar_narrado.py projetos/<video>
"""
import html, json, os, shutil, sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, tempo_legenda, caixa_txt
import narrado, regras

P = Projeto(sys.argv[1])
_LUG_D = P.p.get("legenda_desloca") or 0      # lugar da legenda escolhido nas Escolhas: no narrado, só o deslocamento
S, M, E = P.S, P.M, P.edicao()
W, H = 1080, 1920
D = E["duracao"]
LEGC = S["legenda"]
WORDS = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
import voz
WORDS = voz.alinhar(P, WORDS)
FONTE, _ = P.fonte_video()
COR = P.cores_video()["texto"]
PESO = (S.get("legenda") or {}).get("peso") or S["fonte"].get("peso", 500)
FONTE = P.fonte_peso(PESO)        # itálico feito pelo motor: a cópia inclinada (Escolhas, 2026-11-16)
PX = round(LEGC["tamanho_pct_altura"] * H)
ESP = float(str(LEGC.get("espacamento", "0")).replace("em", "") or 0)
CX, CY = narrado.centro_legenda(S, PX)
r3 = lambda x: round(x, 3)
FPS_T = int((S.get("travado") or {}).get("fps_efetivo", 12))
q = lambda t: r3(regras.quadro_travado(t + 1e-3, FPS_T))     # a palavra entra na grade do travadinho
hexrgb = lambda h: tuple(int(h.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)) if len(h.lstrip("#")) == 6 else \
    tuple(int(c * 2, 16) for c in h.lstrip("#")[:3])

LEG = os.path.join(P.assets, "leg")
shutil.rmtree(LEG, ignore_errors=True)
os.makedirs(LEG)
os.makedirs(os.path.join(P.assets, "fonts"), exist_ok=True)
shutil.copy2(FONTE, os.path.join(P.assets, "fonts", os.path.basename(FONTE)))

F = ImageFont.truetype(FONTE, PX)
try:
    F.set_variation_by_axes([14, PESO])
except Exception:
    try:
        F.set_variation_by_axes([PESO])
    except Exception:
        pass
ASC = F.getmetrics()[0]


def largura(txt):
    return sum(F.getlength(ch) for ch in txt) + ESP * PX * max(len(txt) - 1, 0)


def desenhar(txt):
    pad = round(PX * 0.4)
    a = Image.new("L", (round(largura(txt)) + 2 * pad, round(PX * 1.5) + 2 * pad), 0)
    d = ImageDraw.Draw(a)
    x = pad
    for ch in txt:
        d.text((x, pad), ch, font=F, fill=255)
        x += F.getlength(ch) + ESP * PX
    s = Image.new("L", a.size, 0)
    s.paste(a, (0, 2))
    s = s.filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.25))
    im = Image.merge("RGBA", (Image.new("L", a.size, 0),) * 3 + (s,))
    im = Image.alpha_composite(im, Image.merge("RGBA", tuple(Image.new("L", a.size, v) for v in hexrgb(COR)) + (a,)))
    return im, pad


# momentos sem legenda: colagem, perfil e tela com o valor subindo
SEM = [(x["de"], x["ate"]) for x in E.get("especiais", []) if x["tipo"] in ("colagem", "perfil") or x.get("contador")]
livre = lambda t: not any(a - 0.01 <= t < b for a, b in SEM)

out, tl, TEXTOS = [], [], []
L = E.get("legendas", [])
for n, (txt, i, j) in enumerate(L):
    ws = [w for w in WORDS[i:j + 1]]
    a = q(ws[0]["s"])
    prox = q(WORDS[L[n + 1][1]]["s"]) if n + 1 < len(L) else D
    b = min(prox, r3(ws[-1]["e"] + 0.4), D)
    _lt = tempo_legenda(E, i, j)      # tempo puxado no Ajuste fino (Amanda, 2026-11-18)
    if _lt:
        a, b = q(_lt[0]), min(r3(_lt[1]), D)
    corte = next((x for x, y in SEM if a < x < b), None)
    if corte is not None:
        b = corte
    if not livre(a) or b - a < 0.05:
        continue
    pal = [caixa_txt(w["w"].strip(), P.caixa) for w in ws]     # maiúsculas/minúsculas dos Detalhes da fonte
    esp_px = F.getlength(" ")
    total = sum(largura(p) for p in pal) + esp_px * (len(pal) - 1)
    x = CX - total / 2
    _jt = next((tt.get("jeito") for tt in E.get("trechos", []) if tt.get("de", 0) - 0.01 <= a < tt.get("ate", 0)), None)
    CX, CY = narrado.centro_legenda(S, PX, W, H, _jt)    # Topo/Embaixo: a legenda sai do meio (posicao_jeitos)
    x = CX - total / 2
    topo = CY - PX * 0.5            # meio da altura das letras no centro da legenda
    if _LUG_D:      # lugar da legenda (2026-12-01): só Cima/Baixo (no narrado não há rosto); a linha pronta, movida inteira
        _TS = __import__("config").tela_segura(S)
        topo = __import__("config").lugar_legenda(topo / H, PX / H, None, None, None, _LUG_D, _TS["seguro_topo"],
            _TS["seguro_base"] - _TS.get("folga_base_texto", 0), _TS["folga_rosto"],
            livre=lambda y: regras.direita_texto(_TS, y + PX / H) * W >= x + total - 1) * H
    imgs = []
    for o, (p, w) in enumerate(zip(pal, ws)):
        im, pad = desenhar(p)
        nome = f"leg/{n:03d}_{o}.png"
        im.save(os.path.join(P.assets, nome))
        imgs.append(f'<img class="w" id="c{n}w{o}" src="assets/{nome}" alt="" style="left:{round(x - pad)}px;top:{round(topo - pad)}px">')
        t = q(w["s"])
        if o and a < t < b - 0.02:
            tl.append(f'tl.set("#c{n}w{o}", {{opacity: 0}}, {a}); tl.set("#c{n}w{o}", {{opacity: 1}}, {t});')
        TEXTOS.append({"tipo": "legenda", "n": n, "txt": p, "x": round(x, 1), "y": round(topo, 1), "px": PX, "t": t,
                       "de": a, "ate": r3(b)})
        x += largura(p) + esp_px
    out.append(f'<div id="cap{n}" class="clip cap" data-start="{a}" data-duration="{r3(b - a)}" data-track-index="6">{"".join(imgs)}</div>')

# o "papel amassadinho" por cima de TUDO, legenda inclusive (padrao.json -> papel; Amanda, 2026-11-14): uma textura em
# soft-light (montar_narrado.textura_papel_overlay, algumas variações) e a tela inteira ondulando de leve (filtro SVG no
# #root), os dois trocando `troca_por_segundo` vezes por segundo, no relógio da composição (igual no vídeo, no storyboard
# e no Ajuste fino)
PAPEL = S.get("papel")
papel_html, svg_html, root_filtro = "", "", ""
if PAPEL:
    import hashlib as _h
    import montar_narrado as _mn
    pasta = os.path.join(P.assets, "papel")
    os.makedirs(pasta, exist_ok=True)
    nv = int(PAPEL.get("variacoes", 4))
    marca = _h.md5(json.dumps(PAPEL.get("textura") or {}, sort_keys=True).encode()).hexdigest()[:10]
    for k in range(nv):
        f = os.path.join(pasta, f"p{k}_{marca}.png")
        if not os.path.exists(f):
            _mn.textura_papel_overlay(100 + k, PAPEL.get("textura") or {}).save(f)
    for f in os.listdir(pasta):                     # variações de antes (outra textura) saem
        if marca not in f:
            os.remove(os.path.join(pasta, f))
    imgs = "".join(f'<img id="pp{k}" src="assets/papel/p{k}_{marca}.png" alt="" style="position:absolute;inset:0;width:100%;height:100%;opacity:{1 if k == 0 else 0}">'
                   for k in range(nv))
    papel_html = (f'<div id="papel" class="clip" data-start="0" data-duration="{D}" data-track-index="9" '
                  f'style="mix-blend-mode:soft-light;pointer-events:none">{imgs}</div>')
    ON = PAPEL.get("ondula") or {}
    svg_html = (f'<svg width="0" height="0" style="position:absolute"><filter id="amassa" x="0" y="0" width="100%" height="100%" '
                f'color-interpolation-filters="sRGB"><feTurbulence id="turb" type="fractalNoise" baseFrequency="{ON.get("frequencia", 0.05)}" '
                f'numOctaves="1" seed="1" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="{ON.get("forca_px", 2.8)}" '
                f'xChannelSelector="R" yChannelSelector="G"/></filter></svg>')
    # a ondulação puxa pixel de fora da tela nas bordas e deixava uma linha pontilhada em cima e embaixo (alex-cooper-video,
    # 2026-11-16): a tela inteira cresce um tiquinho (mais que a ondulação) e a borda fica fora do quadro
    _cresce = 1 + 2 * (ON.get("forca_px", 2.8) / 2 + 1) / 1080
    root_filtro = f' style="filter:url(#amassa);transform:scale({_cresce:.4f})"' if ON.get("forca_px", 2.8) else ""
    passo = 1 / float(PAPEL.get("troca_por_segundo", 4))
    for i in range(1, int(D / passo) + 1):
        t = r3(i * passo)
        tl.append(f'tl.set("#pp{(i - 1) % nv}", {{opacity: 0}}, {t}); tl.set("#pp{i % nv}", {{opacity: 1}}, {t});'
                  + (f' tl.set("#turb", {{attr: {{seed: {i + 1}}}}}, {t});' if root_filtro else ""))

page = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<title>{html.escape(P.p.get("titulo", os.path.basename(P.dir)))}</title>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
body {{ margin: 0; background: #000; }}
#root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}
.clip {{ position: absolute; inset: 0; }}
.cam {{ position: absolute; inset: 0; }}
.cam video {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
.cap .w {{ position: absolute; }}
</style>
</head>
<body>
{svg_html}
<div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{D}"{root_filtro}>
<div id="cam" class="cam"><video id="aroll" src="assets/aroll_comp.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{D}" data-track-index="0"></video></div>
{chr(10).join(out)}
{papel_html}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(tl)}
window.__timelines["main"] = tl;
</script>
</body>
</html>
"""
open(P.path("composicao/index.html"), "w", encoding="utf-8").write(page)
json.dump({"fonte": FONTE, "peso": PESO, "textos": TEXTOS, "modo": "narrado"},
          open(P.path("cache/textos.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"index.html gerado ({S['nome']} v{S['versao']} / marca {M['nome']}): {len(out)} blocos de legenda, "
      f"{len(E.get('trechos', []))} trechos (modo narrado)")
