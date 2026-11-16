"""Vídeo do celular da aba Escolhas pra um padrão NARRADO (padrão produzido, Amanda 2026-11-14: a prévia mostrava o vídeo
gravado dela, mas nesse padrão ela não aparece).

Monta 10 s (o mesmo ciclo do celular: video.html -> PV_CICLO) com o motor do padrão (motor/montar_narrado.py): imagens em
tela cheia trocando no ritmo da fala, com o começo em rajada, o movimento, uma fusão e o "travadinho" do padrão, e o som
da fala dela (o mesmo trecho da prévia dos outros padrões, escolhas/previa.mp4: a legenda cai no tempo da fala). De
PV_COR_DE a PV_COR_ATE a tela fica preta: a página desenha por cima a tela de cor (na cor que ela escolher em Cores →
Fundo) com o valor subindo; a legenda também é desenhada pela página (fonte, cor e posição do padrão).

As imagens: sempre DESTE vídeo (as que ela pôs em insercoes/<bruto>/ ou quadros do vídeo gravado), nunca de outro
projeto (Amanda, 2026-11-16). São só pra mostrar o ritmo: no vídeo, entram as imagens de cada assunto.

Chamado pelo filtros.py (que depois aplica cada filtro, como faz com a prévia dos outros padrões).
Uso direto: python motor/previa_narrado.py projetos/<slug> <padrão>
"""
import json, os, subprocess, sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ
import regras
import montar_narrado as MN

SEG = 10
PV_COR_DE, PV_COR_ATE = 6.0, 7.6          # tela de cor com o valor subindo (video.html -> PV_NARR_COR)
EXT_IMG = (".jpg", ".jpeg", ".png", ".webp")


def imagens(P, base, n=10):
    """imagens da prévia, SEMPRE deste vídeo (Amanda, 2026-11-16: "a prévia apareceu com as mídias de outro vídeo"):
    as fotos e vídeos que ela já pôs em insercoes/<bruto>/; sem elas, quadros do vídeo gravado espalhados do começo ao
    fim. Vídeo só de áudio: cartões neutros. Nunca a biblioteca da marca nem outro projeto."""
    import glob
    bruto = (P.p.get("brutos") or [P.p.get("bruto")])[0] or ""
    ins = os.path.join(RAIZ, "insercoes", os.path.splitext(bruto)[0])
    out = sorted(f for f in glob.glob(os.path.join(ins, "*")) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp") + MN.EXT_VIDEO))[:n]
    if len(out) >= 4:
        return out
    tmp = P.path("escolhas", "narrado_quadros")
    os.makedirs(tmp, exist_ok=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    fonte = os.path.join(RAIZ, "brutos", bruto) if bruto and os.path.exists(os.path.join(RAIZ, "brutos", bruto)) else base
    try:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", fonte],
                                   capture_output=True, text=True).stdout.strip())
    except Exception:
        dur = 10.0
    tem_video = "video" in subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", fonte],
                                          capture_output=True, text=True).stdout
    for k in range(8):
        f = os.path.join(tmp, f"q{k}.jpg")
        if tem_video:
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{dur * (k + 0.5) / 8:.2f}", "-i", fonte, "-frames:v", "1", f],
                           capture_output=True, stdin=subprocess.DEVNULL)
        if not os.path.exists(f):        # só áudio: um cartão neutro, em tons diferentes
            Image.new("RGB", (540, 960), (70 + k * 12, 64 + k * 9, 58 + k * 6)).save(f)
        out.append(f)
    return out


def fazer(P, pid, base, saida, palavras):
    """base = escolhas/previa.mp4 (a fala dela); palavras = [[tempo no vídeo, palavra]] (escolhas/previa.json)."""
    S = json.load(open(os.path.join(RAIZ, "padroes", pid, "padrao.json"), encoding="utf-8"))
    NR = S["narrado"]
    MN.FPS = int((S.get("travado") or {}).get("fps_efetivo", 12))
    rep = max(1, MN.FPS_ARQ // MN.FPS)
    ini = [p[0] for p in palavras] or [0.5 + k * 0.4 for k in range(20)]
    cortes = []
    raj, t0 = regras.rajada_abertura(0, PV_COR_DE, NR["abertura"]["imagens"], NR["abertura"]["troca_s"]) if NR.get("abertura") else ([], 0)
    cortes += raj + regras.cortes_narrado(ini, t0, PV_COR_DE, NR["troca_imagem_s"], NR["troca_min_s"], NR["troca_max_s"])
    cortes += [(PV_COR_DE, PV_COR_ATE)]
    cortes += regras.cortes_narrado([], PV_COR_ATE, SEG, NR["troca_imagem_s"], NR["troca_min_s"], NR["troca_max_s"])
    ims = imagens(P, base)
    movs = ["zoom_entrada", "deslize_esq", "aproximacao_lenta", "zoom_entrada", "deslize_dir", "aproximacao_lenta"]
    trechos, k = [], 0
    for a, b in cortes:
        if a == PV_COR_DE:
            trechos.append({"de": a, "ate": b, "layout": "N2"})
            continue
        trechos.append({"de": a, "ate": b, "layout": "N1", "midias": {"M1": ims[k % len(ims)]} if ims else {}, "mov": movs[k % len(movs)]})
        k += 1
    n1 = [i for i, t in enumerate(trechos) if t["layout"] == "N1"]
    if len(n1) > 6:
        trechos[n1[5]]["entrada"] = "fusao"          # uma fusão pra mostrar a transição
    abs_ = lambda f: f
    pr = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "360x640",
                           "-r", str(MN.FPS_ARQ), "-i", "-", "-i", base, "-map", "0:v", "-map", "1:a?", "-c:a", "aac", "-b:a", "96k",
                           "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", "-pix_fmt", "yuv420p", "-t", str(SEG),
                           "-movflags", "+faststart", saida + ".parte.mp4"], stdin=subprocess.PIPE)
    preto = Image.new("RGB", (360, 640))
    for i, t in enumerate(trechos):
        f0, f1 = int(round(t["de"] * MN.FPS)), int(round(t["ate"] * MN.FPS))
        tempos = [(f0 + j) / MN.FPS - t["de"] for j in range(f1 - f0)]
        if t["layout"] == "N2":
            qs = [preto] * len(tempos)
        else:
            qs = MN.quadros_n1(t, tempos, NR, abs_)
            if t.get("entrada") and i and trechos[i - 1]["layout"] == "N1":
                ant = trechos[i - 1]
                m = max(1, round(NR["transicoes"]["fusao"]["duracao_s"] * MN.FPS))
                d = ant["ate"] - ant["de"]
                qs = MN.transicao(qs, MN.quadros_n1(ant, [d + x for x in tempos[:m]], NR, abs_, desde=d), "fusao", m)
            qs = [q.resize((360, 640), Image.BICUBIC) for q in qs]
        for q in qs:
            b = q.convert("RGB").tobytes()
            for _ in range(rep):
                pr.stdin.write(b)
    pr.stdin.close()
    pr.wait()
    os.replace(saida + ".parte.mp4", saida)
    # o papel amassadinho por cima (a página põe em soft-light e troca no ritmo do padrão, como o gerar_narrado.py)
    PA = S.get("papel")
    if PA:
        for k in range(int(PA.get("variacoes", 4))):
            MN.textura_papel_overlay(100 + k, PA.get("textura") or {}, 360, 640).save(
                os.path.join(os.path.dirname(saida), f"papel_{pid}_{k}.png"))
    return saida


if __name__ == "__main__":
    P = Projeto(sys.argv[1])
    pid = sys.argv[2]
    pv = json.load(open(P.path("escolhas", "previa.json"), encoding="utf-8"))
    print(fazer(P, pid, P.path("escolhas", "previa.mp4"), P.path("escolhas", f"narrado_{pid}.mp4"), pv.get("palavras") or []))
