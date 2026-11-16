"""Deixa no recorte SÓ a pessoa do vídeo (vale pra todo padrão).

O `hyperframes remove-background` recorta todo mundo que aparece (outra pessoa atrás, numa tela, numa foto).
Aqui, quadro a quadro, fica só a pessoa que tem o rosto dela (mapa do motor/rosto.py: o rosto de quem fala):
- Mac (Apple Vision, macOS 14+): o Vision separa cada pessoa (VNGeneratePersonInstanceMaskRequest), mesmo uma na
  frente da outra; fica a pessoa com o rosto dela, e a borda fina (cabelo) continua a do remove-background.
- Windows/Linux (ou Mac sem Vision): fica a mancha do recorte que contém o rosto dela; se outro rosto
  (rosto.json -> "outros") estiver na mesma mancha (pessoas encostadas), divide no meio entre os dois rostos.
  Não separa uma pessoa na frente da outra.
Sem rosto no quadro (mão na frente, virou), fica a pessoa/mancha que mais coincide com a do quadro anterior.

Uso:   python motor/recorte_pessoa.py projetos/<video>
       (depois do remove-background e do rosto.py; antes do compor_camadas.py)
Entra: cache/subject.webm, cache/rosto.json      Sai: cache/subject.webm só com ela (o original fica em cache/subject_todos.webm)
"""
import json, os, shutil, subprocess, sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto

P = Projeto(sys.argv[1])
SUB, TODOS, FEITO = P.path("cache/subject.webm"), P.path("cache/subject_todos.webm"), P.path("cache/subject_so_pessoa.txt")
# subject.webm novo (remove-background rodou de novo) -> vira o original; já filtrado antes -> refaz a partir do original
ja_filtrado = os.path.exists(FEITO) and os.path.exists(SUB) and open(FEITO, encoding="utf-8").read().strip() == str(os.path.getmtime(SUB))
if os.path.exists(SUB) and not ja_filtrado:
    shutil.move(SUB, TODOS)
R = json.load(open(P.path("cache/rosto.json"), encoding="utf-8"))
MEU = R["rostos"]
OUTROS = R.get("outros", [])

pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                     "-of", "csv=p=0", TODOS], capture_output=True, text=True).stdout.strip().split(",")
W, H, FPS = int(pr[0]), int(pr[1]), eval(pr[2])
w, h = W // 4, H // 4            # máscara de trabalho em 1/4 (rápido); o corte final volta pro tamanho cheio


def no_tempo(lista, t, janela):
    return [r[1:] for r in lista if abs(r[0] - t) <= janela]


def meu_rosto(t):
    """rosto dela mais perto no tempo (o mapa tem ~4 amostras/s); None se não há amostra perto."""
    perto = [r for r in MEU if abs(r[0] - t) <= 1.2 / R.get("fps", 4)]
    return min(perto, key=lambda r: abs(r[0] - t))[1:] if perto else None


def tem_instancias():
    if sys.platform != "darwin":
        return False
    try:
        import Quartz, Vision  # noqa: F401
        return hasattr(Vision, "VNGeneratePersonInstanceMaskRequest")
    except ImportError:
        return False


VISION = tem_instancias() and "--sem-vision" not in sys.argv
def limpar(mine, lbl, eu, fg, f):
    """acerta a máscara grossa do Vision com o recorte fino: (1) partes do recorte sem pessoa no Vision vão pra pessoa
    mais perto; (2) buracos dentro do corpo dela são preenchidos; (3) fica só o pedaço ligado ao rosto (tira restos
    soltos da outra pessoa, como uma mão)."""
    ids = [i for i in np.unique(lbl) if i]
    if len(ids) > 1:
        dist = np.stack([cv2.distanceTransform((lbl != i).astype(np.uint8), cv2.DIST_L2, 3) for i in ids])
        perto = np.array(ids)[dist.argmin(0)]
        mine = mine | (fg & (lbl == 0) & (perto == eu))
    else:
        mine = mine | (fg & (lbl == 0))
    mine = fg & mine
    # só o pedaço ligado ao rosto (antes de fechar buracos, pra não emendar a mão de outra pessoa encostada)
    k, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(mine.astype(np.uint8), cv2.MORPH_OPEN,
                                                                      np.ones((3, 3), np.uint8)), connectivity=8)
    if k > 2:
        j = 1 + int(st[1:, cv2.CC_STAT_AREA].argmax())
        if f:
            x0, y0, x1, y1 = int(f[0] * w), int(f[1] * h), int(np.ceil(f[2] * w)), int(np.ceil(f[3] * h))
            c = np.bincount(lab[y0:y1 + 1, x0:x1 + 1].ravel(), minlength=k)
            c[0] = 0
            j = int(c.argmax()) if c.max() else j
        mine = mine & cv2.dilate((lab == j).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    # buracos dentro do corpo dela
    m = cv2.morphologyEx(mine.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    cont, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cheio = np.zeros_like(m)
    cv2.drawContours(cheio, [max(cont, key=cv2.contourArea)] if cont else [], -1, 1, -1)
    m = ((cheio > 0) & fg) | mine
    return m


lbl_v = None
if VISION:
    import Quartz, Vision
    from Foundation import NSData
    VW, VH = 540, 960
    fonte = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", P.path("composicao/assets/aroll.mp4"), "-vf",
                              f"scale={VW}:{VH}", "-f", "rawvideo", "-pix_fmt", "rgba", "-"], stdout=subprocess.PIPE)
    CS = Quartz.CGColorSpaceCreateDeviceRGB()

    def pessoas(rgba):
        """máscara de instâncias do Vision (0 = fundo, 1..n = cada pessoa), no tamanho w×h de trabalho."""
        prov = Quartz.CGDataProviderCreateWithCFData(NSData.dataWithBytes_length_(rgba.tobytes(), rgba.nbytes))
        img = Quartz.CGImageCreate(VW, VH, 8, 32, VW * 4, CS, Quartz.kCGImageAlphaNoneSkipLast, prov, None, False, 0)
        req = Vision.VNGeneratePersonInstanceMaskRequest.alloc().init()
        Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None).performRequests_error_([req], None)
        res = req.results()
        if not res:
            return np.zeros((h, w), np.uint8)
        pb = res[0].instanceMask()
        Quartz.CVPixelBufferLockBaseAddress(pb, 0)
        mw, mh, bpr = Quartz.CVPixelBufferGetWidth(pb), Quartz.CVPixelBufferGetHeight(pb), Quartz.CVPixelBufferGetBytesPerRow(pb)
        m = np.frombuffer(Quartz.CVPixelBufferGetBaseAddress(pb).as_buffer(bpr * mh), np.uint8).reshape(mh, bpr)[:, :mw].copy()
        Quartz.CVPixelBufferUnlockBaseAddress(pb, 0)
        return cv2.resize(m, (w, h), interpolation=cv2.INTER_NEAREST)


dec = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-c:v", "libvpx-vp9", "-i", TODOS, "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS),
                        "-i", "-", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "30", "-deadline", "good",
                        "-cpu-used", "5", "-row-mt", "1", "-auto-alt-ref", "0", SUB], stdin=subprocess.PIPE)
anterior, n, tirados, divididos = None, 0, 0, 0
while True:
    raw = dec.stdout.read(W * H * 4)
    if len(raw) < W * H * 4:
        break
    q = np.frombuffer(raw, np.uint8).reshape(H, W, 4).copy()
    t = n / FPS
    a = cv2.resize(q[..., 3], (w, h), interpolation=cv2.INTER_AREA)
    if VISION:
        fr = fonte.stdout.read(VW * VH * 4)
        if n % 2 == 0 and len(fr) == VW * VH * 4:      # Vision a cada 2 quadros (a pessoa mexe pouco em 1/15 s)
            lbl_v = pessoas(np.frombuffer(fr, np.uint8).reshape(VH, VW, 4))
        k, lbl = int(lbl_v.max()) + 1, lbl_v
    else:
        k, lbl = cv2.connectedComponents((a > 40).astype(np.uint8), connectivity=8)
    manter = np.zeros((h, w), bool)
    if k > 1:
        f = meu_rosto(t)
        if f:
            x0, y0, x1, y1 = int(f[0] * w), int(f[1] * h), int(np.ceil(f[2] * w)), int(np.ceil(f[3] * h))
            caixa = lbl[y0:y1 + 1, x0:x1 + 1]
            if VISION:   # a pessoa que mais ocupa a caixa do rosto dela (a de trás também encosta na caixa)
                cont = np.bincount(caixa.ravel(), minlength=k)
                cont[0] = 0
                ids = [int(cont.argmax())] if cont.max() else []
            else:
                ids = [i for i in np.unique(caixa) if i]
        elif anterior is not None:
            cont = np.bincount(lbl[anterior], minlength=k)
            cont[0] = 0
            ids = [int(cont.argmax())] if cont.max() else []
        else:
            ids = list(range(1, k))
        manter = np.isin(lbl, ids)
        if VISION and ids:
            manter = limpar(manter, lbl, ids[0], a > 40, f)
        if f and not VISION:   # outra pessoa encostada (mesma mancha): divide no meio entre os rostos
            cx = (f[0] + f[2]) / 2
            for o in no_tempo(OUTROS, t, 0.3):
                ox, oy = (o[0] + o[2]) / 2, (o[1] + o[3]) / 2
                if manter[min(int(oy * h), h - 1), min(int(ox * w), w - 1)]:
                    meio = int((cx + ox) / 2 * w)
                    if ox > cx:
                        manter[:, meio:] = False
                    else:
                        manter[:, :meio] = False
                    divididos += 1
        anterior = manter
    if ((a > 40) & ~manter).sum() > 0.01 * w * h:
        tirados += 1
    # a máscara do Vision é grossa: alarga um pouco (o cabelo fino vem do remove-background) e suaviza a divisa
    m = cv2.dilate(manter.astype(np.uint8), np.ones((5, 5) if VISION else (3, 3), np.uint8))
    m = cv2.resize(m * 255, (W, H), interpolation=cv2.INTER_LINEAR)
    if VISION:
        m = cv2.GaussianBlur(m, (0, 0), 3)
    q[..., 3] = (q[..., 3].astype(np.uint16) * m // 255).astype(np.uint8)
    enc.stdin.write(q.tobytes())
    n += 1
enc.stdin.close()
enc.wait()
dec.wait()
open(FEITO, "w", encoding="utf-8").write(str(os.path.getmtime(SUB)))
print(f"recorte ({'Apple Vision' if VISION else 'manchas'}): {n} quadros; outra pessoa/objeto tirado em {tirados}" + (f"; {divididos} divididos ao meio (pessoas encostadas)" if divididos else ""))
