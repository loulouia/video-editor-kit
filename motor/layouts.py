"""Catálogo de layouts de um padrão + prova de que cada segundo das referências foi lido.

Entrada (em padroes/<padrão>/analise/):
  layouts/catalogo.json   {"videos": {"<pasta do vídeo>": "SIGLA"},
                           "layouts": [{"codigo": "L01", "nome": "...", "placeholders": "...", "exemplos": [["SIGLA", seg], ...]}]}
                          códigos B* = bases sem mídia; L* = layouts de inserção (com placeholders)
  layouts/por_segundo.txt layout de cada segundo:  [<pasta do vídeo>]  e linhas "inicio-fim CODIGO"
  <video>/1s/s*.jpg       quadros 1/s (motor/analisar_referencias.py)

Saída (em layouts/):
  prova_<video>.jpg  todos os quadros do vídeo, com o segundo e o código do layout em cada um (para a pessoa conferir)
  layouts_N.jpg      catálogo com exemplos reais de cada layout
  resumo.json        segundos de cada layout por vídeo
Avisa se algum segundo ficou sem layout ou se algum código não está no catálogo.

Uso: python motor/layouts.py padroes/<padrão>/analise [--tabela]   (--tabela imprime os tempos em markdown, por layout)
"""
import glob, json, os, sys

from PIL import Image, ImageDraw, ImageFont

PALETA = [(230, 57, 70), (244, 162, 97), (233, 196, 106), (42, 157, 143), (38, 70, 83), (131, 56, 236), (58, 134, 255),
          (255, 0, 110), (251, 86, 7), (6, 214, 160), (17, 138, 178), (239, 71, 111), (255, 209, 102), (7, 59, 76),
          (114, 9, 183), (76, 201, 240), (247, 37, 133), (128, 185, 24)]


def fonte(tam):
    for f in ("/System/Library/Fonts/Helvetica.ttc", "C:\\Windows\\Fonts\\arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, tam)
    return ImageFont.load_default()


def cor(cod):
    if cod.startswith("B"):
        return (90, 90, 90)
    n = int("".join(c for c in cod if c.isdigit()) or 0)
    return PALETA[(n - 1) % len(PALETA)]


def ler_por_segundo(path):
    mapa, faixas, atual = {}, {}, None
    for ln in open(path, encoding="utf-8"):
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        if ln.startswith("["):
            atual = ln[1:-1]
            mapa[atual], faixas[atual] = {}, []
            continue
        faixa, cod = ln.split()
        a, b = (faixa.split("-") + [faixa])[:2]
        faixas[atual].append((int(a), int(b), cod))
        for t in range(int(a), int(b) + 1):
            mapa[atual][t] = cod
    return mapa, faixas


def prova(base, video, seg):
    qs = sorted(glob.glob(os.path.join(base, video, "1s", "s*.jpg")))
    W, H, COLS, P = 150, 267, 10, 4
    img = Image.new("RGB", (COLS * (W + P), 60 + ((len(qs) + COLS - 1) // COLS) * (H + P)), (15, 15, 15))
    d = ImageDraw.Draw(img)
    d.text((10, 14), f"{video}  —  {len(qs)} quadros (1 por segundo), layout de cada um", fill="white", font=fonte(28))
    falta = []
    for t, q in enumerate(qs):
        cod = seg.get(t)
        if cod is None:
            falta.append(t)
        x, y = (t % COLS) * (W + P), 60 + (t // COLS) * (H + P)
        img.paste(Image.open(q).resize((W, H)), (x, y))
        d.rectangle([x, y, x + 46, y + 22], fill="black")
        d.text((x + 3, y + 2), f"{t}s", fill=(255, 210, 0), font=fonte(17))
        d.rectangle([x, y + H - 34, x + 64, y + H], fill=cor(cod) if cod else (255, 0, 0))
        d.text((x + 5, y + H - 31), cod or "??", fill="white", font=fonte(24))
    img.save(os.path.join(base, "layouts", f"prova_{video}.jpg"), quality=82)
    return len(qs), falta


def catalogo(base, cat):
    sigla_pasta = {s: v for v, s in cat["videos"].items()}
    W, H, LAB, PAD, POR = 160, 284, 330, 6, 8
    itens = cat["layouts"]
    for p in range(0, len(itens), POR):
        lote = itens[p:p + POR]
        img = Image.new("RGB", (LAB + 4 * (W + PAD), len(lote) * (H + PAD)), (18, 18, 18))
        d = ImageDraw.Draw(img)
        for r, it in enumerate(lote):
            y = r * (H + PAD)
            d.text((12, y + 12), it["codigo"], fill=(255, 210, 0), font=fonte(30))
            linha, ly = "", y + 56
            for w in it["nome"].split():
                if d.textlength(linha + " " + w, font=fonte(22)) > LAB - 24:
                    d.text((12, ly), linha.strip(), fill="white", font=fonte(22))
                    ly, linha = ly + 28, ""
                linha += " " + w
            d.text((12, ly), linha.strip(), fill="white", font=fonte(22))
            for c, (sig, t) in enumerate(it["exemplos"][:4]):
                q = os.path.join(base, sigla_pasta[sig], "1s", f"s{t + 1:03d}.jpg")
                x = LAB + c * (W + PAD)
                img.paste(Image.open(q).resize((W, H)), (x, y))
                d.rectangle([x, y + H - 24, x + 74, y + H], fill="black")
                d.text((x + 4, y + H - 22), f"{sig} {t}s", fill=(255, 210, 0), font=fonte(18))
        img.save(os.path.join(base, "layouts", f"layouts_{p // POR + 1}.jpg"), quality=85)


if __name__ == "__main__":
    base = sys.argv[1]
    cat = json.load(open(os.path.join(base, "layouts", "catalogo.json"), encoding="utf-8"))
    mapa, faixas = ler_por_segundo(os.path.join(base, "layouts", "por_segundo.txt"))
    codigos = {it["codigo"] for it in cat["layouts"]}
    resumo, ok = {}, True
    for video, seg in mapa.items():
        n, falta = prova(base, video, seg)
        r = {}
        for c in seg.values():
            r[c] = r.get(c, 0) + 1
        resumo[video] = dict(sorted(r.items()))
        fora = sorted(set(seg.values()) - codigos)
        print(f"{video}: {n} quadros", f"| SEM LAYOUT: {falta}" if falta else "", f"| FORA DO CATÁLOGO: {fora}" if fora else "")
        ok = ok and not falta and not fora
    catalogo(base, cat)
    with open(os.path.join(base, "layouts", "resumo.json"), "w", encoding="utf-8") as f:
        json.dump(resumo, f, ensure_ascii=False, indent=1)
    if "--tabela" in sys.argv:
        for it in cat["layouts"]:
            partes = []
            for video, fx in faixas.items():
                tx = [f"{a}–{b}" if a != b else f"{a}" for a, b, c in fx if c == it["codigo"]]
                if tx:
                    partes.append(f"{cat['videos'][video]} " + ", ".join(tx))
            print(f"| {it['codigo']} | {' · '.join(partes) or '—'} |")
    print("tudo classificado" if ok else "⚠ corrigir por_segundo.txt antes de mostrar")
