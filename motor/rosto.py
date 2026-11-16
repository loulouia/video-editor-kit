"""Mapeia onde esta o rosto ao longo do video (PLAYBOOK §0 — nada cobre o rosto).

Dois detectores (o mesmo arquivo de saida, o gerar.py nao muda):
- vision (padrao no Mac): Apple Vision acha os rostos de verdade (VNDetectFaceLandmarksRequest), com o queixo
  pelo contorno do rosto. Nao precisa do recorte. Com mais de um rosto no quadro (outra pessoa, foto, tela), o rosto
  de quem fala e o que aparece no maior numero de quadros; os outros vao em "outros".
- pele (Windows/Linux, ou Mac sem pyobjc-framework-Vision): recorte (alfa) da pessoa + cor de pele: dentro da mascara,
  na faixa da cabeca, a pele e a parte clara e rosada (o cabelo e escuro); a caixa e o maior bloco de pele perto do
  topo da pessoa. Menos preciso: pode pegar mao/braco e marca o queixo alto.

Uso: python rosto.py <video.mp4> <recorte.webm> <saida.json> [--fps 4] [--debug pasta] [--detector auto|vision|pele]
     python rosto.py <video.mp4> --rapido <saida.json>   -> 2 quadros/s, pro storyboard (motor/storyboard.py);
                                                           no detector pele, recorta so esses quadros (~15 s)
Saida: {"fps": 4, "detector": "vision", "rostos": [[t, x0, y0, x1, y1], ...], "outros": [[t, x0, y0, x1, y1], ...]}
em fracao da tela (0-1), no enquadramento ORIGINAL (sem zoom e sem o deslocamento do fundo mesclado; quem posiciona
aplica as transformacoes). y0 = topo da cabeca (com cabelo), y1 = queixo.
"""
import argparse, json, os, shutil, subprocess
import cv2
import numpy as np

import sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import HYPERFRAMES_VERSION


def tem_vision():
    if sys.platform != "darwin":
        return False
    try:
        import Quartz, Vision  # noqa: F401  (pyobjc-framework-Vision)
        return True
    except ImportError:
        return False


det = "auto"
if "--detector" in sys.argv:
    k = sys.argv.index("--detector"); det = sys.argv[k + 1]; del sys.argv[k:k + 2]
if det == "auto":
    det = "vision" if tem_vision() else "pele"
elif det == "vision" and not tem_vision():
    sys.exit("Vision indisponivel (so no Mac, com ~/.video-skill/bin/pip install pyobjc-framework-Vision)")

if "--rapido" in sys.argv:
    video, saida = sys.argv[1], sys.argv[sys.argv.index("--rapido") + 1]
    if det == "vision":
        sys.argv = [sys.argv[0], video, "-", saida, "--fps", "2"]
    else:
        tmp = tempfile.mkdtemp(); clip, matte = os.path.join(tmp, "q.mp4"), os.path.join(tmp, "q.webm")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", video, "-an", "-vf", "fps=2,scale=540:960",
                        "-c:v", "libx264", "-crf", "18", clip], check=True)
        subprocess.run(["npx", "-y", f"hyperframes@{HYPERFRAMES_VERSION}", "remove-background", clip, "-o", matte], capture_output=True, check=True)
        sys.argv = [sys.argv[0], clip, matte, saida, "--fps", "2"]
ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("recorte"); ap.add_argument("saida")
ap.add_argument("--fps", type=float, default=4); ap.add_argument("--debug")
A = ap.parse_args()


def caixas_vision():
    """Rostos de cada quadro pelo Apple Vision: [[(caixa, area), ...] por quadro] + tamanho (W, H) dos quadros."""
    import Quartz, Vision
    from Foundation import NSURL
    W, H = 540, 960
    tmp = tempfile.mkdtemp()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", A.video, "-vf", f"fps={A.fps},scale={W}:{H}", "-q:v", "3",
                    os.path.join(tmp, "%05d.jpg")], check=True)
    quadros = []
    for nome in sorted(os.listdir(tmp)):
        src = Quartz.CGImageSourceCreateWithURL(NSURL.fileURLWithPath_(os.path.join(tmp, nome)), None)
        img = Quartz.CGImageSourceCreateImageAtIndex(src, 0, None)
        req = Vision.VNDetectFaceLandmarksRequest.alloc().init()
        Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None).performRequests_error_([req], None)
        rostos = []
        for o in req.results() or []:
            bb = o.boundingBox()
            x0, x1 = bb.origin.x, bb.origin.x + bb.size.width
            y0, y1 = 1 - bb.origin.y - bb.size.height, 1 - bb.origin.y   # Vision: origem embaixo
            if bb.size.width < 0.02:
                continue
            c = o.landmarks() and o.landmarks().faceContour()
            if c and c.pointCount():
                p = c.normalizedPoints()
                y1 = max(y1, 1 - (bb.origin.y + min(p[k].y for k in range(c.pointCount())) * bb.size.height))
            h = y1 - y0
            # a caixa do Vision vai da sobrancelha ao queixo; o topo da cabeca (com cabelo) fica ~0,5 altura acima
            rostos.append([max(0.0, x0 - 0.1 * h), max(0.0, y0 - 0.5 * h), min(1.0, x1 + 0.1 * h), min(1.0, y1)])
        quadros.append(rostos)
    shutil.rmtree(tmp, ignore_errors=True)
    return quadros, W, H


def escolher(quadros):
    """O rosto de quem fala = o grupo de rostos (pela posicao) que aparece em mais quadros; segue ele quadro a quadro."""
    centro = lambda b: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    grupos = []                                   # [cx, cy, n]
    for rostos in quadros:
        for b in rostos:
            cx, cy = centro(b)
            g = min(grupos, key=lambda g: (g[0] - cx) ** 2 + (g[1] - cy) ** 2, default=None)
            if g and (g[0] - cx) ** 2 + (g[1] - cy) ** 2 < 0.15 ** 2:
                g[0] += (cx - g[0]) / (g[2] + 1); g[1] += (cy - g[1]) / (g[2] + 1); g[2] += 1
            else:
                grupos.append([cx, cy, 1])
    if not grupos:
        return [None] * len(quadros), [[] for _ in quadros]
    ref = max(grupos, key=lambda g: g[2])[:2]
    meu, outros = [], []
    for rostos in quadros:
        d = [((centro(b)[0] - ref[0]) ** 2 + (centro(b)[1] - ref[1]) ** 2, b) for b in rostos]
        perto = min(d, key=lambda x: x[0], default=None)
        b = perto[1] if perto and perto[0] < 0.25 ** 2 else None
        if b:
            ref = centro(b)
        meu.append(b); outros.append([r for r in rostos if r is not b])
    return meu, outros


def caixas_pele():
    """Metodo sem Vision: recorte + cor de pele (ver docstring)."""
    W, H = 270, 480

    def frames(args, pix, ch):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error"] + args + ["-vf", f"fps={A.fps},scale={W}:{H}" + (",format=rgba,alphaextract" if pix == "gray" else ""),
                              "-f", "rawvideo", "-pix_fmt", pix, "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(-1, H, W, ch) if ch > 1 else np.frombuffer(raw, np.uint8).reshape(-1, H, W)

    rgb = frames(["-i", A.video], "rgb24", 3)
    alpha = frames(["-c:v", "libvpx-vp9", "-i", A.recorte], "gray", 1)
    meu = []
    for i in range(min(len(rgb), len(alpha))):
        person = alpha[i] > 128
        rows = np.nonzero(person.sum(1) > W * 0.04)[0]
        box = None
        if len(rows):
            top = rows[0]
            lab = cv2.cvtColor(rgb[i].astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
            band = np.zeros_like(person); band[top: min(H, top + int(H * 0.24))] = True
            skin = (person & band & (lab[..., 0] > 42) & (lab[..., 1] > 6) & (lab[..., 2] > 5)).astype(np.uint8)
            skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            k, lbl, st, _ = cv2.connectedComponentsWithStats(skin)
            if k > 1:
                j = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
                x, y, w, h, area = st[j]
                if area > W * H * 0.003:
                    box = [x / W, top / H, (x + w) / W, (y + h) / H]
        meu.append(box)
    return meu, [[] for _ in meu], W, H


if det == "vision":
    q, W, H = caixas_vision()
    meu, outros = escolher(q)
else:
    meu, outros, W, H = caixas_pele()

out, outs, last, sem = [], [], None, 0
for i, box in enumerate(meu):
    t = round(i / A.fps, 2)
    if not box:
        sem += 1
    box = box or last                     # rosto escondido (mao na frente, virou): fica onde estava
    if box:
        out.append([t] + [round(v, 4) for v in box]); last = box
    outs += [[t] + [round(v, 4) for v in b] for b in outros[i]]
    if A.debug and box and i % 8 == 0:
        os.makedirs(A.debug, exist_ok=True)
        im = np.zeros((H, W, 3), np.uint8)
        cap = cv2.VideoCapture(A.video); cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, fr = cap.read()
        if ok:
            im = cv2.resize(fr, (W, H))
        cv2.rectangle(im, (int(box[0] * W), int(box[1] * H)), (int(box[2] * W), int(box[3] * H)), (0, 255, 255), 2)
        for b in outros[i]:
            cv2.rectangle(im, (int(b[0] * W), int(b[1] * H)), (int(b[2] * W), int(b[3] * H)), (255, 0, 255), 1)
        cv2.imwrite(os.path.join(A.debug, f"rosto_{t:05.1f}.jpg"), im)
json.dump({"fps": A.fps, "detector": det, "rostos": out, "outros": outs}, open(A.saida, "w", encoding="utf-8"), ensure_ascii=False)
if not out:
    sys.exit(f"[{det}] nenhum rosto encontrado no video")
print(f"[{det}] {len(out)} amostras ({sem} sem rosto, mantida a posicao anterior); "
      f"queixo (y1) min {min(r[4] for r in out):.2f} max {max(r[4] for r in out):.2f}"
      + (f"; {len(outs)} outros rostos" if outs else ""))
