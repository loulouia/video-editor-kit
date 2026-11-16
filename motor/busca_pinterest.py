"""Busca no Pinterest (Amanda, 2026-11-11: além do YouTube, todo lugar do painel recebe opções do Pinterest —
fotos de famosos, imagens gerais, memes). Sem navegador e sem login: usa a busca pública do site.

Uso:
  python motor/busca_pinterest.py "rick rubin" "rick rubin studio" [--n 8] [--json saida.json] [--folha folha.jpg]
Imprime uma linha por pin: largura x altura | @perfil | título | link do pin | imagem em tamanho cheio (i.pinimg.com/originals).
--folha: faz uma folha de miniaturas numeradas pra conferir com os olhos antes de ir pro painel (critério editorial do CLAUDE.md).
No midias.json a opção vai como {"tipo": "imagem", "fonte": "Pinterest · @perfil", "link": <pin>, "link_imagem": <originals>}.
"""
import json, os, subprocess, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"


def buscar(q, n=8):
    data = json.dumps({"options": {"query": q, "scope": "pins", "page_size": 25}, "context": {}})
    u = ("https://br.pinterest.com/resource/BaseSearchResource/get/?source_url=" + urllib.parse.quote("/search/pins/?q=" + q)
         + "&data=" + urllib.parse.quote(data))
    r = subprocess.run(["curl", "-s", "-m", "25", "-A", UA, "-H", "X-Requested-With: XMLHttpRequest", "-H", "Accept: application/json",
                        "-H", "X-Pinterest-PWS-Handler: www/search/[scope].js", u], capture_output=True, text=True)
    try:
        res = json.loads(r.stdout)["resource_response"]["data"]["results"]
    except Exception:
        return []
    out = []
    for x in res:
        im = (x.get("images") or {}).get("orig") or {}
        if not im.get("url") or x.get("videos") or x.get("story_pin_data_id") and not im:
            continue
        pid = x.get("id") or ""
        out.append({"busca": q, "w": im.get("width"), "h": im.get("height"), "imagem": im["url"],
                    "perfil": ((x.get("pinner") or {}).get("username") or ""),
                    "titulo": (x.get("grid_title") or x.get("title") or x.get("auto_alt_text") or x.get("description") or "").strip()[:120],
                    "link": f"https://br.pinterest.com/pin/{pid}/" if str(pid).isdigit() else (x.get("link") or im["url"]),
                    "site": x.get("domain") or ""})
        if len(out) >= n:
            break
    return out


def folha(pins, arq, rotulo=""):
    from PIL import Image, ImageDraw
    pasta = os.path.splitext(arq)[0] + "_img"
    os.makedirs(pasta, exist_ok=True)

    def baixa(ip):
        i, p = ip
        f = os.path.join(pasta, f"{i}.jpg")
        if not os.path.exists(f):
            subprocess.run(["curl", "-s", "-m", "20", "-A", UA, "-o", f, p["imagem"].replace("/originals/", "/236x/").rsplit(".", 1)[0] + ".jpg"])
        return f
    fs = list(ThreadPoolExecutor(12).map(baixa, enumerate(pins, 1)))
    cel, alt = 170, 250
    por = 10
    linhas = (len(pins) + por - 1) // por
    W = Image.new("RGB", (cel * por, (alt + 18) * linhas + 22), "white")
    d = ImageDraw.Draw(W)
    d.text((4, 4), rotulo, fill="black")
    for i, f in enumerate(fs):
        x, y = (i % por) * cel, 22 + (i // por) * (alt + 18)
        try:
            im = Image.open(f).convert("RGB")
            im.thumbnail((cel - 6, alt))
            W.paste(im, (x + 3, y + 16))
        except Exception:
            pass
        d.text((x + 4, y + 2), str(i + 1), fill="red")
    W.save(arq, quality=82)


if __name__ == "__main__":
    args = sys.argv[1:]
    n = int(args[args.index("--n") + 1]) if "--n" in args else 8
    sj = args[args.index("--json") + 1] if "--json" in args else None
    sf = args[args.index("--folha") + 1] if "--folha" in args else None
    qs = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--n", "--json", "--folha"))]
    vistos, pins = set(), []
    for lista in ThreadPoolExecutor(4).map(lambda q: buscar(q, n), qs):
        for p in lista:
            if p["imagem"] not in vistos:
                vistos.add(p["imagem"]); pins.append(p)
    for i, p in enumerate(pins, 1):
        print(f"{i:2} {p['w']}x{p['h']} | @{p['perfil']} | {p['titulo'][:60]} | {p['link']} | {p['imagem']}")
    if sj:
        json.dump(pins, open(sj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if sf:
        folha(pins, sf, " / ".join(qs))
