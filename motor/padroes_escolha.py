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
from config import Projeto, RAIZ, tem_layouts_proprios

MINI_V = "2"        # 2 = a miniatura mostra o momento do estilo (2026-11-18); mudou o desenho, sobe: os vídeos antigos refazem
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


def _quadro_base():
    """o quadro do vídeo dela, tirado só quando alguma miniatura precisa ser refeita."""
    if not os.path.exists(base):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", bruto, "-frames:v", "1", "-vf",
                        f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", "-q:v", "3", base],
                       check=True, stdin=subprocess.DEVNULL)


# a miniatura de cada estilo só é refeita quando muda o que entra nela (2026-11-21: as 5 eram refeitas a cada rodada):
# o desenho (MINI_V), o vídeo e o segundo, o padrao.json e a fonte do estilo, o texto da amostra e este programa
_FCH = os.path.join(OUT, "_chaves.json")
try:
    _CH = json.load(open(_FCH, encoding="utf-8"))
except Exception:
    _CH = {}
_mt = lambda f: int(os.path.getmtime(f)) if os.path.exists(f) else 0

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


# A MINIATURA MOSTRA O MOMENTO QUE SÓ AQUELE ESTILO TEM (Amanda, 2026-11-18: "ainda não está perceptível a diferença entre
# os estilos de edição"): além da legenda, o zoom do estilo, o título do começo no lugar e no tamanho dele e a foto no
# jeito de mostrar que ele mais usa ("sua foto aqui", embaixo do queixo); o Narrado, a tela cheia de "sua imagem aqui".
# As medidas vêm do motor (motor/estilo_info.py) — a mesma amostra que a prévia do celular toca.
def _titulo_amostra():
    pl = (json.load(open(P.path("painel.json"), encoding="utf-8")) if os.path.exists(P.path("painel.json")) else {}).get("plano") or {}
    q = next((x for x in pl.get("perguntas") or [] if x.get("id") == "gancho"), None) or {}
    ops = [o for o in q.get("opcoes") or [] if o.get("id") in ("a", "b", "c") and o.get("texto")]
    o = next((x for x in ops if x["id"] == q.get("resposta")), ops[0] if ops else None)
    return (o or {}).get("texto") or "seu título aqui"


def _listrado(w, h, txt, sub=None, raio=0):
    t = Image.new("RGB", (max(1, w), max(1, h)), (236, 230, 220))
    d = ImageDraw.Draw(t)
    for x in range(-h, w, 14):
        d.line([(x, h), (x + h, 0)], fill=(224, 216, 204), width=6)
    try:
        f1 = ImageFont.truetype(os.path.join(RAIZ, "motor", "fontes", "Inter-Variable.ttf"), max(9, int(w * .085)))
        f2 = ImageFont.truetype(os.path.join(RAIZ, "motor", "fontes", "Inter-Variable.ttf"), max(7, int(w * .055)))
    except Exception:
        f1 = f2 = ImageFont.load_default()
    d.text((w / 2, h / 2 - (6 if sub else 0)), txt, font=f1, anchor="mm", fill=(74, 68, 60))
    if sub:
        d.text((w / 2, h / 2 + w * .07), sub, font=f2, anchor="mm", fill=(122, 114, 104))
    m = Image.new("L", t.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=int(raio), fill=255)
    return t, m


def _miniatura_caderno(S, im):
    """a miniatura do modo caderno: o vídeo dela no quadro de cima (a cabeça perto do alto), a folha creme com um
    esquema de exemplo (palavra principal, dois galhos, um deles circulado à mão), a estrelinha e o rodapé."""
    import math
    C = S["caderno"]
    tinta = tuple(int(C["tinta"][i:i + 2], 16) for i in (1, 3, 5))
    out = Image.new("RGB", (W, H), C["fundo"])
    qt, qb = int(C["quadro"]["topo"] * H), int(C["quadro"]["base"] * H)
    y0 = int(H * .1)
    out.paste(im.crop((0, y0, W, y0 + qb - qt)), (0, qt))
    d = ImageDraw.Draw(out)
    m = C["moldura"]
    sx, sy, st = m["simbolo_x"] * W, m["simbolo_y"][0] * H, (m["simbolo_y"][1] - m["simbolo_y"][0]) * H
    c, i = st / 2, st * .12
    d.polygon([(sx + c, sy), (sx + c + i, sy + c - i), (sx + st, sy + c), (sx + c + i, sy + c + i), (sx + c, sy + st),
               (sx + c - i, sy + c + i), (sx, sy + c), (sx + c - i, sy + c - i)], fill=tinta)
    try:
        fi = ImageFont.truetype(os.path.join(RAIZ, "motor", "fontes", "Inter-Variable.ttf"), 11)
        fi.set_variation_by_axes([600])
    except Exception:
        fi = ImageFont.load_default()
    d.rounded_rectangle([14, 404, 92, 426], radius=11, fill=tinta)
    d.text((53, 415), "SUA IDEIA", font=fi, anchor="mm", fill=C["fundo"])
    d.line([(112, 360), (106, 360), (106, 468), (112, 468)], fill=tinta, width=1)
    d.text((124, 360), "PONTO 1", font=fi, anchor="lm", fill=tinta)
    d.text((124, 468), "PONTO 2", font=fi, anchor="lm", fill=tinta)
    for k, yy in enumerate((345, 360, 375, 453, 468, 483)):
        d.text((222, yy), "· detalhe", font=fi, anchor="lm", fill=tinta)
    # a volta de caneta em volta do PONTO 1 (a mesma conta do vídeo, em miniatura)
    import caderno as _cd
    pts = _cd._pontos_circulo(124 * 3, 354 * 3, 62 * 3, 12 * 3, 5)[0]
    pts = [(x / 3, y / 3) for x, y in pts]
    for k in range(len(pts) - 1):
        s_ = k / (len(pts) - 1)
        g = max(1, round(4.2 * min(1, (s_ / .07) ** .6) * min(1, ((1 - s_) / .16) ** .8)))
        d.line([pts[k], pts[k + 1]], fill=tinta, width=g)
    ry = m["rodape_y"][0] * H
    d.text((sx, ry), "SUA MARCA", font=fi, anchor="lt", fill=tinta)
    d.text((W - sx, ry), "O ASSUNTO", font=fi, anchor="rt", fill=tinta)
    return out


def assinatura(pid, S, im, fonte_arq, cy):
    import estilo_info
    I = estilo_info.apresentacao(pid, S)
    A = I.get("amostra") or {}
    if I.get("caderno"):                           # Tutorial Caderno: ela no quadro de cima, a folha com um esquema embaixo
        return _miniatura_caderno(S, im), (S.get("legenda") or {}).get("posicao", .4) + .012
    if I.get("narrado"):                           # só a voz: a tela é das imagens do assunto
        t, m = _listrado(W, H, "sua imagem aqui", "imagens trocando com a fala")
        im.paste(t, (0, 0), m)
        return im, cy
    z = A.get("zoom") or 1
    if z > 1.001:                                  # o zoom do estilo, em volta do rosto (como a prévia do celular)
        w2, h2 = W / z, H / z
        x0, y0 = (W - w2) * .5, max(0, H * .3 - h2 * .3)
        im = im.crop((int(x0), int(y0), int(x0 + w2), int(y0 + h2))).resize((W, H))
    j = A.get("jeito") if (S.get("apresentacao") or {}).get("foto_na_miniatura", True) else None
    if j and j.get("caixa"):
        c = list(j["caixa"])
        if not j.get("cheia") and c[1] < 46:       # nada cobre o rosto: embaixo do queixo, diminuindo por igual
            h, w, cx = c[3] - c[1], c[2] - c[0], (c[0] + c[2]) / 2
            k = min(1, 40 / h); c = [cx - w * k / 2, 46, cx + w * k / 2, 46 + h * k]
        # nunca em cima da legenda (como a montagem): nos estilos de cartões a foto desvia pra baixo da legenda; se não
        # couber, ela diminui até 75% e a legenda vai pro lugar livre logo embaixo dela
        b0, b1 = cy * 100 - 5, cy * 100 + 5
        if c[1] < b1 and c[3] > b0:
            h, w, cx = c[3] - c[1], c[2] - c[0], (c[0] + c[2]) / 2
            if not tem_layouts_proprios(S) and (86 - (b1 + 1)) >= .5 * h:
                k = min(1, (86 - (b1 + 1)) / h); c = [cx - w * k / 2, b1 + 1, cx + w * k / 2, b1 + 1 + h * k]
            else:
                k = max(.75, (b0 - 2 - c[1]) / h); c = [cx - w * k / 2, c[1], cx + w * k / 2, c[1] + h * k]
                if c[3] > b0 - 2:
                    cy = min(.86, (c[3] + 5) / 100)
        bx = [int(c[0] / 100 * W), int(c[1] / 100 * H), int(c[2] / 100 * W), int(c[3] / 100 * H)]
        bw, bh = bx[2] - bx[0], bx[3] - bx[1]
        mold = int((j.get("moldura_pct") or 0) / 100 * W)
        if j.get("sombra"):
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle([bx[0], bx[1] + 6, bx[2], bx[3] + 6], radius=int((j.get("raio_pct") or 0) / 100 * W), fill=(0, 0, 0, 110))
            sh = sh.filter(ImageFilter.GaussianBlur(8)); im.paste(sh, (0, 0), sh)
        if mold:
            ImageDraw.Draw(im).rounded_rectangle(bx, radius=int((j.get("raio_pct") or 0) / 100 * W) + mold, fill=(17, 17, 17))
            bx = [bx[0] + mold, bx[1] + mold, bx[2] - mold, bx[3] - mold]; bw, bh = bx[2] - bx[0], bx[3] - bx[1]
        t, m = _listrado(bw, bh, "sua foto aqui", raio=(j.get("raio_pct") or 0) / 100 * W)
        im.paste(t, (bx[0], bx[1]), m)
    # o título do começo do estilo, no lugar e no tamanho dele
    T = S.get("titulo") if isinstance(S.get("titulo"), dict) and S["titulo"].get("tamanho_px") else None
    G = (S.get("textos") or {}).get("gancho") or {}
    px = (T or {}).get("tamanho_px") or G.get("px")
    if px:
        topo = (T["posicao"] if T else (G.get("topo") or 15) / 100)
        txt = _titulo_amostra()
        if (T or {}).get("maiusculas"):
            txt = txt.upper()
        tf = os.path.join(RAIZ, "padroes", pid, ((S.get("titulo") or {}).get("fonte") or {}).get("arquivo", "")) if T and isinstance(T.get("fonte"), dict) else fonte_arq
        try:
            f = ImageFont.truetype(tf if os.path.isfile(tf) else fonte_arq, max(9, round(px * ESC)))
            try:
                ex = f.get_variation_axes()
                if ex:
                    f.set_variation_by_axes([((T or {}).get("peso") or 800) if b"eight" in e["name"] else e["default"] for e in ex])
            except Exception:
                pass
        except Exception:
            f = ImageFont.load_default()
        larg = W * (((T or {}).get("largura_alvo")) or .82)
        linhas, at = [], ""
        for p in txt.split():
            tt = (at + " " + p).strip()
            if at and f.getlength(tt) > larg:
                linhas.append(at); at = p
            else:
                at = tt
        linhas.append(at)
        lh = px * ESC * 1.08
        dd = ImageDraw.Draw(im)
        for i, l in enumerate(linhas[:3]):
            y = topo * H + i * lh
            dd.text((W / 2 + 1, y + 2), l, font=f, anchor="ma", fill=(0, 0, 0))
            dd.text((W / 2, y), l, font=f, anchor="ma", fill=cor(S.get("cor_texto")))
    return im, cy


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

    im, cy = assinatura(pid, S, Image.open(base).convert("RGB"), fonte_arq, cy)
    topo = cy * H - alt * len(linhas) / 2           # a legenda pode ter ido pra baixo da imagem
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
    _ch = "|".join(map(str, (MINI_V, bruto, _mt(bruto), round(t, 2), _mt(pf), _mt(os.path.join(RAIZ, "padroes", pid, (S.get("fonte") or {}).get("arquivo", "") or "-")),
                              amostra, _titulo_amostra(), _mt(os.path.abspath(__file__)), _mt(os.path.join(os.path.dirname(os.path.abspath(__file__)), "estilo_info.py")))))
    try:
        if not (os.path.exists(destino) and _CH.get(pid) == _ch):
            _quadro_base()
            miniatura(pid, S, destino)
            _CH[pid] = _ch
    except Exception as e:
        print(f"⚠️  padrão {pid}: não consegui fazer a miniatura ({e})", file=sys.stderr)
        continue
    explica = "em criação" if str(S.get("status", "")).startswith("em cria") else ""
    import estilo_info      # o nome pelo resultado ("Dinâmico", "Narrado"…), nunca a pasta (Amanda, 2026-11-18)
    o = {"id": pid, "texto": estilo_info.apresentacao(pid, S)["nome"], "explica": explica, "imagem": f"escolhas/padroes/{pid}.jpg"}
    if pid.startswith("meu-"):    # estilo próprio da pessoa (motor/estilos.py): ela lê o nome que deu, nunca a pasta
        o["texto"] = S.get("nome") or pid[4:].replace("-", " ")
        o["explica"] = "seu estilo" + (" · em criação" if explica else "")
    if S.get("aposentado"):       # estilo que a autora tirou da lista: continua valendo pra quem já usa, mas não aparece
        o["aposentado"] = True    # pra escolher (a página mostra só se já estiver marcado; estilos salvos dela seguem)
    opcoes.append(o)
if os.path.exists(base):
    os.remove(base)
try:
    import json_seguro
    json_seguro.gravar(_FCH, _CH)
except Exception:
    pass
with open(os.path.join(OUT, "_versao.txt"), "w", encoding="utf-8") as fh:   # miniatura do jeito de agora (estilos_em_dia.MINI_V)
    fh.write(MINI_V)

pergunta = {"id": "padrao", "titulo": "Estilo de edição",
            "explica": "Trocou o estilo, as escolhas de baixo mudam pras dele.", "tipo": "um", "opcoes": opcoes,
            "resposta": P.p.get("padrao") if any(o["id"] == P.p.get("padrao") for o in opcoes) else None}
print(json.dumps(pergunta, ensure_ascii=False, indent=1))
