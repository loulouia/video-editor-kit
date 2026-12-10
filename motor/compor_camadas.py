"""Junta num unico video a camada que precisa da pessoa recortada na frente (uma copia so, sem "fantasma"): o texto
atras da pessoa (PLAYBOOK 3.2). O fundo com imagem no alto e ela na frente e o jeito Topo mesclado (LTM), montado pela
montagem como todo jeito (pente fino 2026-12-05: o caminho antigo daqui saiu; o plano antigo vira trechos LTM ao abrir).

Valores do texto atras vem do PADRAO (ou os de fabrica); o que vai em cada trecho vem de edicao.json.
Uso:     python motor/compor_camadas.py projetos/<video>
Entrada: composicao/assets/aroll.mp4, cache/subject.webm, edicao.json
Saida:   composicao/assets/aroll_base.mp4  +  cache/camadas.json (a chave), só quando o plano tem texto atrás. É o vídeo-base que a montagem (montar_layouts.py, todo estilo) lê no lugar do aroll.mp4;
         sem essas camadas, não há vídeo-base (os dois saem) e a montagem lê o aroll.mp4.
"""
import json, os, subprocess, sys
import cv2
import numpy as np
from matplotlib.ft2font import FT2Font

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto

P = Projeto(sys.argv[1])

AS = P.assets
AROLL, SUB = os.path.join(AS, "aroll.mp4"), P.path("cache/subject.webm")
OUT = os.path.join(AS, "aroll_base.mp4")
E = P.edicao()

if not E.get("texto_atras"):
    # sem camadas: não há vídeo-base, a montagem lê o próprio vídeo cortado (o vídeo-base e o deslocamento velhos saem)
    for f in (OUT, P.path("cache/camadas.json")):
        if os.path.exists(f):
            os.remove(f)
    print("sem camadas: a montagem usa o aroll"); sys.exit(0)
TMP = P.path("cache/camadas"); os.makedirs(TMP, exist_ok=True)
TA = __import__("config").texto_atras_de(P.S)
W, H, FPS, D = 1080, 1920, 30, E["duracao"]
FONT, _ = P.fonte_video()      # a fonte da marca escolhida na aba Escolhas, ou a do padrão
# com camadas: nada que entra nelas mudou -> não recodifica o vídeo inteiro
import hashlib
_mt = lambda f: round(os.path.getmtime(f), 3) if os.path.exists(f) else None
CHAVE = hashlib.sha1(json.dumps([E["texto_atras"], TA, FONT, _mt(FONT), D, _mt(AROLL), _mt(SUB),
                                 _mt(os.path.abspath(__file__))], sort_keys=True, default=str).encode()).hexdigest()[:20]
try:
    _ant = json.load(open(P.path("cache/camadas.json"), encoding="utf-8"))
except (OSError, ValueError):
    _ant = {}
if _ant.get("chave") == CHAVE and os.path.exists(OUT):
    print("camadas sem mudança: aroll_base reaproveitado"); sys.exit(0)


def ffpipe(path, w, h):
    """Abre um ffmpeg que recebe quadros RGBA crus e grava um .mov com alfa (PNG)."""
    return subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                             "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-c:v", "png", path], stdin=subprocess.PIPE)


# ---------- 3. texto atras da pessoa ----------
def render_text(txt, size, track=-0.045):
    f = FT2Font(FONT); f.set_size(size, 72)
    glyphs, x = [], 0.0
    for ch in txt:
        f.set_text(ch); f.draw_glyphs_to_bitmap()
        bmp = np.asarray(f.get_image()); ox, oy = f.get_bitmap_offset()
        adv = f.get_width_height()[0] / 64
        glyphs.append((x, bmp, f.get_descent() / 64))
        x += adv + track * size
    asc = size * 0.95; h = int(size * 1.3); canvas = np.zeros((h, int(x + size * 0.2)), np.float32)
    for gx, bmp, desc in glyphs:
        top = int(asc - (bmp.shape[0] - desc)); xx = int(gx)
        canvas[top:top + bmp.shape[0], xx:xx + bmp.shape[1]] = np.maximum(canvas[top:top + bmp.shape[0], xx:xx + bmp.shape[1]], bmp / 255.0)
    ys, xs = np.nonzero(canvas > 0.02)
    return canvas[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

atras_movs = []
for k, a in enumerate(E["texto_atras"]):
    ink = render_text(a["texto"], TA["tamanho_px"], TA["espacamento"])
    target = TA["largura"] * W       # o zoom entra depois, na montagem (montar_layouts), igual em todo estilo
    if ink.shape[1] > target:
        f = target / ink.shape[1]
        ink = cv2.resize(ink, (round(ink.shape[1] * f), round(ink.shape[0] * f)), interpolation=cv2.INTER_AREA)
    BH, BY = 520, int(TA["topo"] * H)
    path = os.path.join(TMP, f"atras{k}.mov"); p = ffpipe(path, W, BH)
    n = round((a["ate"] - a["de"]) * FPS)
    for i in range(n):
        t = i / FPS; dur = a["ate"] - a["de"]
        pin = min(1, t / 0.3); e = 1 - (1 - pin) ** 3
        pout = max(0, (t - (dur - 0.2)) / 0.2)
        alpha = np.zeros((BH, W), np.float32)
        y = int(100 + 80 * (1 - e)); x = (W - ink.shape[1]) // 2
        hh = min(ink.shape[0], BH - y); alpha[y:y + hh, x:x + ink.shape[1]] = ink[:hh]
        blur = 18 * (1 - e) + 12 * pout
        if blur > 0.5:
            alpha = cv2.GaussianBlur(alpha, (0, 0), blur / 2)
        op = e * (1 - pout)
        sh = cv2.GaussianBlur(np.roll(alpha, 10, axis=0), (0, 0), 20) * TA["sombra"]
        a_tot = np.clip(alpha + sh * (1 - alpha), 0, 1) * op
        col = np.where(a_tot > 0, alpha * op / np.maximum(a_tot, 1e-6), 0)
        rgb = (np.clip(col, 0, 1)[..., None] * 255).repeat(3, 2).astype(np.uint8)
        p.stdin.write(np.dstack([rgb, (a_tot * 255).astype(np.uint8)]).tobytes())
    p.stdin.close(); p.wait()
    atras_movs.append((a["de"], a["ate"], path, BY))

# ---------- 4. composicao final com ffmpeg ----------
win_sub = [(a, b) for a, b, *_ in atras_movs]
args = ["ffmpeg", "-loglevel", "error", "-y", "-i", AROLL, "-c:v", "libvpx-vp9", "-i", SUB]
for a, b, path, _ in atras_movs:
    args += ["-itsoffset", f"{a}", "-i", path]
fc = [f"color=black:s={W}x{H}:r={FPS}:d={D}[bg]",
      f"[bg][0:v]overlay=x=0:y=0:shortest=1[b0]"]
cur, idx = "b0", 2
for n, (a, b, _, by) in enumerate(atras_movs):
    fc.append(f"[{cur}][{idx}:v]overlay=0:{by}:eof_action=pass:enable='between(t,{a},{b})'[x{n}]"); cur, idx = f"x{n}", idx + 1
en = "+".join(f"between(t,{a},{b})" for a, b in win_sub)
fc.append(f"[{cur}][1:v]overlay=x=0:y=0:enable='{en}',format=yuv420p[v]")
args += ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "16", "-c:a", "copy", "-movflags", "+faststart", OUT + ".parte.mp4"]
subprocess.run(args, check=True)
os.replace(OUT + ".parte.mp4", OUT)
json.dump({"chave": CHAVE},
          open(P.path("cache/camadas.json"), "w", encoding="utf-8"), indent=1)
print("gerado:", OUT)
