"""Mapa das legendas dos vídeos de referência de um padrão (criação de padrão).

Para cada vídeo: 5 quadros por segundo → leitura do texto na tela (Vision do macOS, com posição e tamanho de cada linha)
→ separa a LEGENDA (texto que bate com a fala na transcrição, `palavras.json` de motor/analisar_referencias.py)
do texto que faz parte das imagens (prints, logos) → agrupa em "telas" (mesmo texto em quadros seguidos) → medidas.

Saída em <analise>/<video>/: legendas_quadros.json (texto lido em cada quadro), legendas.json (telas de legenda)
e <analise>/legendas_resumo.json. Medidas em pixels de uma tela 1080×1920; posição em % da altura/largura.

Uso: python motor/legendas_ref.py <pasta dos vídeos> padroes/<padrão>/analise [--fps 5]
     python motor/legendas_ref.py --provas padroes/<padrão>/analise   (folhas de prova em analise/legendas/)
Precisa de macOS (Vision): pip install pyobjc-framework-Vision no Python do editor.
"""
import glob, json, os, re, statistics, subprocess, sys, unicodedata
try:   # as pastas onde o editor instala o ffmpeg e o ffprobe (~/.local/bin) entram no PATH (config.garantir_path)
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    import config as _config_path  # noqa: F401
except Exception:
    pass

try:
    import Quartz, Vision
    from Foundation import NSURL
except ImportError:
    sys.exit("Precisa do Vision do macOS: ~/.video-skill/bin/python -m pip install pyobjc-framework-Vision")

EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv")


def ler_texto(path):
    src = Quartz.CGImageSourceCreateWithURL(NSURL.fileURLWithPath_(path), None)
    img = Quartz.CGImageSourceCreateImageAtIndex(src, 0, None)
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(0)
    req.setRecognitionLanguages_(["pt-BR", "en-US"])
    req.setUsesLanguageCorrection_(False)
    Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None).performRequests_error_([req], None)
    out = []
    for o in req.results() or []:
        b = o.boundingBox()
        out.append({"x": round(b.origin.x, 4), "y": round(1 - b.origin.y - b.size.height, 4),
                    "w": round(b.size.width, 4), "h": round(b.size.height, 4), "txt": o.topCandidates_(1)[0].string()})
    return out


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9$%]+", s)


ALTURA_MIN_PX = 38  # texto menor que isso (em 1920 px) é de print/imagem, não legenda


def e_legenda(linha, t, palavras, janela=2.5):
    """A linha é legenda se a maioria das palavras dela é falada perto desse instante e o texto não é miúdo."""
    toks = norm(linha["txt"])
    if not toks or linha["h"] * 1920 < ALTURA_MIN_PX:
        return False
    perto = {w for p in palavras if p["s"] - janela <= t <= p["e"] + janela for w in norm(p["w"])}
    return sum(tok in perto for tok in toks) / len(toks) >= 0.6


def caixa(txt):
    letras = [c for c in txt if c.isalpha()]
    if not letras:
        return "—"
    up = sum(c.isupper() for c in letras) / len(letras)
    return "MAIÚSCULAS" if up > 0.8 else "minúsculas" if up < 0.2 else "mista"


def analisar(video, pasta, fps):
    d = os.path.join(pasta, "q5")
    os.makedirs(d, exist_ok=True)
    if not glob.glob(os.path.join(d, "*.jpg")):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", video, "-vf", f"fps={fps}", "-q:v", "3",
                        os.path.join(d, "q%05d.jpg")], check=True)
    palavras = json.load(open(os.path.join(pasta, "palavras.json"), encoding="utf-8"))
    qs = sorted(glob.glob(os.path.join(d, "*.jpg")))
    quadros = []
    for i, q in enumerate(qs):
        t = round(i / fps, 2)
        linhas = ler_texto(q)
        for ln in linhas:
            ln["legenda"] = e_legenda(ln, t, palavras)
        quadros.append({"t": t, "linhas": linhas})
    with open(os.path.join(pasta, "legendas_quadros.json"), "w", encoding="utf-8") as f:
        json.dump(quadros, f, ensure_ascii=False)

    # telas: quadros seguidos com o mesmo texto de legenda
    telas, atual = [], None
    for qd in quadros:
        leg = sorted((ln for ln in qd["linhas"] if ln["legenda"]), key=lambda l: l["y"])
        chave = " / ".join(" ".join(norm(l["txt"])) for l in leg)
        if atual and chave == atual["chave"]:
            atual["fim"] = qd["t"] + 1 / fps
            continue
        if atual and atual["chave"]:
            telas.append(atual)
        atual = {"chave": chave, "inicio": qd["t"], "fim": qd["t"] + 1 / fps, "linhas": leg}
    if atual and atual["chave"]:
        telas.append(atual)

    for tl in telas:
        ls = tl["linhas"]
        alturas = [l["h"] * 1920 for l in ls]
        tl.update(texto=" / ".join(l["txt"] for l in ls), palavras=sum(len(l["txt"].split()) for l in ls),
                  n_linhas=len(ls), caixa=caixa(" ".join(l["txt"] for l in ls)),
                  altura_px=[round(a) for a in alturas],
                  hierarquia=round(max(alturas) / min(alturas), 2) if len(ls) > 1 else 1.0,
                  y_centro=round((min(l["y"] for l in ls) + max(l["y"] + l["h"] for l in ls)) / 2 * 100, 1),
                  x_centro=round(statistics.mean(l["x"] + l["w"] / 2 for l in ls) * 100, 1),
                  largura=round(max(l["w"] for l in ls) * 100, 1),
                  duracao=round(tl["fim"] - tl["inicio"], 2))
        prim = norm(ls[0]["txt"])[:1]
        fala = [p["s"] for p in palavras if prim and norm(p["w"])[:1] == prim and abs(p["s"] - tl["inicio"]) < 2]
        tl["adianta_s"] = round(min(fala, key=lambda s: abs(s - tl["inicio"])) - tl["inicio"], 2) if fala else None
        del tl["chave"]
    # blocos: telas seguidas em que o texto só cresce (palavras entrando uma a uma) = um bloco de legenda
    blocos = []
    for tl in telas:
        toks = norm(tl["texto"])
        b = blocos[-1] if blocos else None
        if b and b["fim"] >= tl["inicio"] - 0.01 and set(b["_toks"]) <= set(toks):
            b.update(fim=tl["fim"], _toks=toks, final=tl, etapas=b["etapas"] + 1)
        else:
            blocos.append({"inicio": tl["inicio"], "fim": tl["fim"], "_toks": toks, "final": tl, "etapas": 1})
    for b in blocos:
        f = b.pop("final")
        b.pop("_toks")
        b.update({k: f[k] for k in ("texto", "palavras", "n_linhas", "caixa", "altura_px", "hierarquia", "y_centro",
                                     "x_centro", "largura")})
        b["duracao"] = round(b["fim"] - b["inicio"], 2)
        b["entrada"] = "palavra por palavra" if b["etapas"] > 1 else "inteira"
    with open(os.path.join(pasta, "legendas.json"), "w", encoding="utf-8") as f:
        json.dump({"blocos": blocos, "telas": telas}, f, ensure_ascii=False, indent=1)

    def med(xs):
        xs = [x for x in xs if x is not None]
        return round(statistics.median(xs), 2) if xs else None
    simples = [b for b in blocos if b["hierarquia"] < 1.5]
    dur_video = len(qs) / fps
    return {
        "blocos": len(blocos),
        "blocos_por_min": round(len(blocos) / dur_video * 60, 1),
        "tempo_com_legenda_pct": round(sum(b["duracao"] for b in blocos) / dur_video * 100, 1),
        "palavras_por_bloco_mediana": med([b["palavras"] for b in blocos]),
        "palavras_por_bloco_max": max((b["palavras"] for b in blocos), default=None),
        "linhas_por_bloco": {n: sum(b["n_linhas"] == n for b in blocos) for n in sorted({b["n_linhas"] for b in blocos})},
        "duracao_bloco_mediana_s": med([b["duracao"] for b in blocos]),
        "entrada_palavra_por_palavra": sum(b["entrada"] == "palavra por palavra" for b in blocos),
        "altura_linha_simples_px_mediana": med([a for b in simples for a in b["altura_px"]]),
        "blocos_com_hierarquia": sum(b["hierarquia"] >= 1.5 for b in blocos),
        "y_centro_pct_mediana": med([b["y_centro"] for b in blocos]),
        "x_centro_pct_mediana": med([b["x_centro"] for b in blocos]),
        "caixa": {c: sum(b["caixa"] == c for b in blocos) for c in {b["caixa"] for b in blocos}},
        "legenda_antes_da_fala_s_mediana": med([t["adianta_s"] for t in telas]),
    }


def classe(b):
    """LG1 legenda simples · LG2 legenda em várias linhas · LG3 destaque com hierarquia · LG4 palavra/número grande sozinho."""
    if b["hierarquia"] >= 1.5:
        return "LG3"
    if max(b["altura_px"]) >= 90:
        return "LG4"
    return "LG2" if b["n_linhas"] > 1 else "LG1"


def provas(saida, fps):
    """Folhas de prova: o último quadro de cada bloco, com as linhas lidas como legenda em verde, o tempo e a classe."""
    from PIL import Image, ImageDraw, ImageFont
    def fonte(t):
        for f in ("/System/Library/Fonts/Helvetica.ttc", "C:\\Windows\\Fonts\\arial.ttf"):
            if os.path.exists(f):
                return ImageFont.truetype(f, t)
        return ImageFont.load_default()
    cores = {"LG1": (90, 90, 90), "LG2": (42, 157, 143), "LG3": (230, 57, 70), "LG4": (131, 56, 236)}
    W, H, COLS, POR = 150, 267, 10, 60
    os.makedirs(os.path.join(saida, "legendas"), exist_ok=True)
    for lj in sorted(glob.glob(os.path.join(saida, "*", "legendas.json"))):
        pasta = os.path.dirname(lj)
        nome = os.path.basename(pasta)
        blocos = json.load(open(lj, encoding="utf-8"))["blocos"]
        quadros = json.load(open(os.path.join(pasta, "legendas_quadros.json"), encoding="utf-8"))
        for pg in range(0, len(blocos), POR):
            lote = blocos[pg:pg + POR]
            img = Image.new("RGB", (COLS * (W + 4), 50 + ((len(lote) + COLS - 1) // COLS) * (H + 4)), (15, 15, 15))
            d = ImageDraw.Draw(img)
            d.text((8, 12), f"{nome} — legendas, blocos {pg + 1}–{pg + len(lote)} de {len(blocos)}", fill="white", font=fonte(24))
            for j, b in enumerate(lote):
                i = min(int(round((b["fim"] - 1 / fps) * fps)), len(quadros) - 1)
                q = Image.open(os.path.join(pasta, "q5", f"q{i + 1:05d}.jpg")).resize((W, H))
                dq = ImageDraw.Draw(q)
                for ln in quadros[i]["linhas"]:
                    if ln["legenda"]:
                        dq.rectangle([ln["x"] * W, ln["y"] * H, (ln["x"] + ln["w"]) * W, (ln["y"] + ln["h"]) * H],
                                     outline=(0, 255, 0), width=2)
                x, y = (j % COLS) * (W + 4), 50 + (j // COLS) * (H + 4)
                img.paste(q, (x, y))
                c = b.get("classe") or classe(b)
                d.rectangle([x, y, x + 62, y + 20], fill="black")
                d.text((x + 3, y + 2), f"{b['inicio']:.1f}s", fill=(255, 210, 0), font=fonte(16))
                d.rectangle([x, y + H - 26, x + 52, y + H], fill=cores.get(c, (255, 0, 0)))
                d.text((x + 4, y + H - 24), c, fill="white", font=fonte(19))
            img.save(os.path.join(saida, "legendas", f"prova_{nome}_{pg // POR + 1}.jpg"), quality=80)
        print(nome, len(blocos), "blocos")


if __name__ == "__main__":
    if "--provas" in sys.argv:
        provas(sys.argv[sys.argv.index("--provas") + 1], 5)
        sys.exit()
    entrada, saida = sys.argv[1], sys.argv[2]
    fps = int(sys.argv[sys.argv.index("--fps") + 1]) if "--fps" in sys.argv else 5
    resumo = {}
    for v in sorted(glob.glob(os.path.join(entrada, "*"))):
        if not v.lower().endswith(EXT):
            continue
        nome = os.path.splitext(os.path.basename(v))[0]
        resumo[nome] = analisar(v, os.path.join(saida, nome), fps)
        print(nome, json.dumps(resumo[nome], ensure_ascii=False), flush=True)
    with open(os.path.join(saida, "legendas_resumo.json"), "w", encoding="utf-8") as f:
        json.dump(resumo, f, ensure_ascii=False, indent=1)
