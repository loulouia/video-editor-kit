"""Pergunta do PADRÃO na aba Escolhas (1ª escolha, antes do gancho): uma miniatura do vídeo dela em cada padrão.

Cada miniatura é um quadro do vídeo que ela gravou (o mesmo das miniaturas de filtro) com uma legenda escrita do jeito
daquele padrão: a fonte do padrão (padrao.json -> fonte), o tamanho e a posição da legenda (padrao.json -> legenda;
no padrão com layouts, a legenda_centro do primeiro layout de base), a cor do texto e a sombra. O texto da legenda são
as primeiras palavras que ela fala no vídeo (transcrição), ou "seu vídeo assim" se ainda não tiver transcrição.

As miniaturas ficam em projetos/<slug>/escolhas/padroes/<padrão>.jpg (fora do cache: a página mostra, fica guardado).
O programa imprime a pergunta pronta pro perguntas.json do motor/plano.py, já marcada no padrão atual do projeto.
As perguntas que dependem do padrão (filtro, fonte, efeitos sonoros, opcionais) vão uma vez pra cada padrão, com
"padrao": "<id>" — a página mostra só as do padrão marcado (ver a skill video-editor-editar, etapa 8).

Uso: python motor/padroes_escolha.py projetos/<slug> [segundo]
"""
import glob, json, os, subprocess, sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ

P = Projeto(sys.argv[1])
bruto = os.path.join(RAIZ, "brutos", (P.p.get("brutos") or [P.p["bruto"]])[0])
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", bruto],
                           capture_output=True, text=True).stdout.strip() or 10)
t = float(sys.argv[2]) if len(sys.argv) > 2 else dur * 0.4      # o mesmo quadro das miniaturas de filtro
OUT = P.path("escolhas", "padroes")
os.makedirs(OUT, exist_ok=True)
W, H = 360, 640
ESC = W / 1080                                                    # os tamanhos do padrão são no vídeo de 1080 de largura

base = os.path.join(OUT, "_quadro.jpg")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", bruto, "-frames:v", "1", "-vf",
                f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", "-q:v", "3", base],
               check=True, stdin=subprocess.DEVNULL)

# texto da legenda: as primeiras palavras que ela fala
palavras = []
for f in ("transcricao/aroll.words.json", "transcricao/bruto.words.json"):
    if os.path.exists(P.path(f)):
        palavras = [w["w"].strip() for w in json.load(open(P.path(f), encoding="utf-8")) if w.get("w", "").strip()]
        break
amostra = " ".join(palavras[:4]).strip(" ,.;:") or "seu vídeo assim"


def cor(v, padrao="#ffffff"):
    v = (v or padrao).lstrip("#")
    if len(v) == 3:                              # "#fff"
        v = "".join(c * 2 for c in v)
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def sombra_de(s):
    """sombra do padrão: CSS ("0 2px 10px rgba(0,0,0,.35)"), objeto ({opacidade, desfoque_px, desce_px}) ou "none"."""
    if isinstance(s, dict):
        return s.get("desce_px", 2), s.get("desfoque_px", 6), s.get("opacidade", .35)
    if not s or s == "none":
        return None
    try:
        partes = s.replace("rgba(", "").replace(")", "").replace(",", " ").split()
        return float(partes[1].rstrip("px")), float(partes[2].rstrip("px")), float(partes[-1])
    except Exception:
        return 2, 8, .35


def miniatura(pid, S, destino):
    leg = S.get("legenda") or {}
    fon = S.get("fonte") or {}
    fonte_arq = os.path.join(RAIZ, "padroes", pid, fon.get("arquivo", ""))
    px = (leg.get("pequena_px") or (leg.get("composta") or {}).get("pequena_px") or leg.get("tamanho_px") or 48) * ESC
    if os.path.isfile(fonte_arq):
        fonte = ImageFont.truetype(fonte_arq, max(8, round(px)))
        peso = leg.get("peso") or fon.get("peso")
        try:                                   # fonte variável (ex.: TikTok Sans): o peso do padrão
            eixos = fonte.get_variation_axes()
            if peso and eixos:
                fonte.set_variation_by_axes([peso if b"eight" in e["name"] else e["default"] for e in eixos])
        except Exception:
            pass
    else:
        fonte = ImageFont.load_default()
    # posição: centro da legenda em fração da altura
    if leg.get("posicao") is not None:
        cy = leg["posicao"]
    else:
        bases = ((S.get("layouts") or {}).get("bases") or [{}])
        cy = (bases[0].get("legenda_centro") or 67) / 100
    texto = amostra.upper() if leg.get("maiusculas") else amostra
    from config import tela_segura                 # área segura universal (Amanda, 2026-11-14): a miniatura respeita as margens
    import regras
    _tl = tela_segura(S)
    _d = regras.direita_texto(_tl, cy)
    largura_max = W * min(float(str(leg.get("largura", "88%")).rstrip("%")) / 100 if str(leg.get("largura", "")).endswith("%") else .88,
                          _d - _tl["seguro_esquerda"])
    CX = W * (_tl["seguro_esquerda"] + _d) / 2         # centrado entre as margens, como o motor
    linhas, atual = [], ""
    for p in texto.split():                      # quebra no tamanho da caixa da legenda
        teste = (atual + " " + p).strip()
        if atual and fonte.getlength(teste) > largura_max:
            linhas.append(atual); atual = p
        else:
            atual = teste
    linhas.append(atual)
    linhas = linhas[:max(1, leg.get("linhas_max") or 2)]
    alt = px * (leg.get("entrelinha") or 1.1)
    topo = cy * H - alt * len(linhas) / 2

    im = Image.open(base).convert("RGB")
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    sb = sombra_de(leg.get("sombra"))
    if sb:
        som = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ds = ImageDraw.Draw(som)
        for i, l in enumerate(linhas):
            ds.text((CX, topo + i * alt + alt / 2 + sb[0] * ESC * 2), l, font=fonte, anchor="mm", fill=(0, 0, 0, int(255 * sb[2] * 2)))
        som = som.filter(ImageFilter.GaussianBlur(max(1, sb[1] * ESC * 1.5)))
        im.paste(som, (0, 0), som)
    for i, l in enumerate(linhas):
        d.text((CX, topo + i * alt + alt / 2), l, font=fonte, anchor="mm", fill=cor(S.get("cor_texto")) + (255,))
    im.paste(camada, (0, 0), camada)
    im.save(destino, quality=88)


opcoes = []
for pf in sorted(glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json"))):
    pid = os.path.basename(os.path.dirname(pf))
    S = json.load(open(pf, encoding="utf-8"))
    destino = os.path.join(OUT, f"{pid}.jpg")
    try:
        miniatura(pid, S, destino)
    except Exception as e:
        print(f"⚠️  padrão {pid}: não consegui fazer a miniatura ({e})", file=sys.stderr)
        continue
    explica = "em criação" if str(S.get("status", "")).startswith("em cria") else ""
    opcoes.append({"id": pid, "texto": pid, "explica": explica, "imagem": f"escolhas/padroes/{pid}.jpg"})
os.remove(base)

pergunta = {"id": "padrao", "titulo": "Padrão (estilo de edição)",
            "explica": "Trocou o padrão, as escolhas de baixo mudam pras dele.", "tipo": "um", "opcoes": opcoes,
            "resposta": P.p.get("padrao") if any(o["id"] == P.p.get("padrao") for o in opcoes) else None}
print(json.dumps(pergunta, ensure_ascii=False, indent=1))
