"""Miniaturas do painel de mídias (motor/midias.html, aberto em http://localhost:8787/midias/<slug>).

Lê projetos/<slug>/midias.json e completa o "thumb" de cada opção que ainda não tem:
- "youtube": a capa do vídeo (o ▶ do painel toca o "trecho" sugerido);
- "pagina" (print de matéria/site): versão de celular, só o logo da fonte + a manchete (motor/print_site.py) — já é o print final;
- "imagem"/"logo": cópia pequena local da imagem (site que bloqueia imagem aberta de fora não deixa o painel vazio);
- "voce" (a pessoa manda) e "claude" (o Claude faz depois do OK, ex.: print pelo Chrome): sem miniatura.
As miniaturas ficam em projetos/<slug>/cache/midias/ (não são as mídias finais: estas só são baixadas depois do OK).

Uso:  python motor/midias_miniaturas.py projetos/<slug> [--refazer]
      python motor/midias_miniaturas.py projetos/<slug> --guardar-opcoes
        (depois do "Enviar escolhas"): guarda em insercoes/<nome do bruto>/outras-opcoes/ as fotos, logos e prints
        que ela NÃO escolheu, em tamanho cheio — viram "Outras opções pra este quadro" no storyboard e a troca não
        depende do link continuar no ar. Vídeos não (pesam): só se ela escolher. Grava "guardada" em cada opção.
"""
import glob, json, os, re, shutil, subprocess, sys

PROJ = os.path.abspath(sys.argv[1])
REFAZER = "--refazer" in sys.argv
ARQ = os.path.join(PROJ, "midias.json")
OUT = os.path.join(PROJ, "cache", "midias")
os.makedirs(OUT, exist_ok=True)
D = json.load(open(ARQ, encoding="utf-8"))
# os lugares aparecem sempre na ordem do vídeo (Amanda, 2026-11-16: a colagem de 0:09 ficou no fim, depois do 1:13)
D["lugares"] = sorted(D.get("lugares", []), key=lambda l: (l.get("de") if l.get("de") is not None else 1e9))


def chrome():
    """um Chrome que roda sem janela: o do HyperFrames (puppeteer) ou o Chrome instalado."""
    achados = sorted(glob.glob(os.path.expanduser("~/.cache/puppeteer/chrome-headless-shell/*/*/chrome-headless-shell*")))
    achados = [a for a in achados if os.path.isfile(a) and os.access(a, os.X_OK)]
    for c in achados[::-1] + ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                              shutil.which("google-chrome") or "", shutil.which("chromium") or "",
                              r"C:\Program Files\Google\Chrome\Application\chrome.exe"]:
        if c and os.path.isfile(c):
            return c
    return None


def yt_id(u):
    m = re.search(r"(?:youtu\.be/|v=|shorts/)([\w-]{11})", u or "")
    return m.group(1) if m else None


if "--guardar-opcoes" in sys.argv:
    raiz = os.path.dirname(os.path.dirname(PROJ))
    pj = json.load(open(os.path.join(PROJ, "projeto.json"), encoding="utf-8"))
    pasta = D.get("pasta_insercoes") or os.path.splitext(pj.get("bruto") or os.path.basename(PROJ))[0]
    pasta = pasta.replace("\\", "/").split("insercoes/", 1)[-1].strip("/")   # aceita "C0290" ou "insercoes/C0290"
    dest = os.path.join(raiz, "insercoes", pasta, "outras-opcoes")
    os.makedirs(dest, exist_ok=True)
    n_ok, n_falha = 0, []
    for l in D.get("lugares", []):
        for j, o in enumerate(l.get("opcoes", [])):
            if j == l.get("escolha") or o.get("tipo") not in ("imagem", "logo", "pagina"):
                continue
            if o.get("guardada") and os.path.isfile(os.path.join(raiz, o["guardada"])):
                continue
            if o.get("tipo") == "pagina":
                src = os.path.join(PROJ, o.get("print") or "")
                if o.get("print") and os.path.isfile(src):
                    alvo = os.path.join(dest, f"{l['id']}_{j}.png")
                    shutil.copy(src, alvo)
                    o["guardada"] = os.path.relpath(alvo, raiz); n_ok += 1
                else:
                    n_falha.append(f"{l['id']} opção {j + 1} (print)")
                continue
            u = o.get("link_imagem") or o.get("link") or ""
            ext = os.path.splitext(u.split("?")[0])[1].lower()
            ext = ext if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif") else ".jpg"
            alvo = os.path.join(dest, f"{l['id']}_{j}{ext}")
            if u and not u.startswith("http") and os.path.isfile(os.path.join(raiz, u)):
                shutil.copy(os.path.join(raiz, u), alvo)
            else:
                subprocess.run(["curl", "-sL", "-m", "40", "-A", "Mozilla/5.0 (Macintosh) Chrome/120 Safari/537.36", "-o", alvo, u],
                               capture_output=True)
            ok = False
            try:
                from PIL import Image
                Image.open(alvo).verify()
                ok = True
            except Exception:
                pass
            if ok:
                o["guardada"] = os.path.relpath(alvo, raiz); n_ok += 1
            else:
                if os.path.exists(alvo):
                    os.remove(alvo)
                n_falha.append(f"{l['id']} opção {j + 1}")
        json.dump(D, open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import armazem; armazem.enviar_pasta(f"insercoes/{pasta}/outras-opcoes")   # modo Drive: as opções guardadas sobem pro Drive
    print(f"guardadas {n_ok} opções em insercoes/{pasta}/outras-opcoes/" + (f"; não deu: {', '.join(n_falha)}" if n_falha else ""))
    sys.exit(0)

for l in D.get("lugares", []):
    for j, o in enumerate(l.get("opcoes", [])):
        local = not (o.get("thumb") or "").startswith("http") or o.get("tipo") not in ("imagem", "logo")
        th = o.get("thumb") or ""
        sumiu = bool(th) and not th.startswith("http") and not os.path.isfile(os.path.join(PROJ, th))   # sumiu do disco
        capa_yt = "ytimg.com" in th or ("youtube" in th and th.startswith("http"))   # capa do YouTube: nunca fica
        if o.get("thumb") and o.get("thumb_de") == o.get("link") and local and not REFAZER and not sumiu and not capa_yt:
            continue                                   # miniatura já é desta mídia
        o["thumb"] = ""
        o["thumb_de"] = o.get("link")
        nome = f"{l['id']}_{j}.jpg"
        destino = os.path.join(OUT, nome)
        rel = f"cache/midias/{nome}"
        tipo = o.get("tipo")
        if tipo in ("imagem", "logo"):
            # cópia pequena local: muitos sites bloqueiam a imagem aberta de outra página (o painel ficava sem miniatura)
            u = o.get("link_imagem") or o.get("link")
            tmp = destino + ".orig"
            raiz = os.path.dirname(os.path.dirname(PROJ))
            if u and not u.startswith("http") and os.path.isfile(os.path.join(raiz, u)):     # arquivo dela (insercoes/...)
                shutil.copy(os.path.join(raiz, u), tmp)
            else:
                subprocess.run(["curl", "-sL", "-m", "30", "-A", "Mozilla/5.0 (Macintosh) Chrome/120 Safari/537.36", "-o", tmp, u],
                               capture_output=True)
            try:
                from PIL import Image
                im = Image.open(tmp)
                im = im.convert("RGBA")
                fundo = Image.new("RGBA", im.size, (255, 255, 255, 255)) if tipo == "logo" or im.getextrema()[3][0] < 255 else None
                if fundo is not None:
                    fundo.alpha_composite(im)
                    im = fundo
                im = im.convert("RGB")
                im.thumbnail((600, 600))
                im.save(destino, quality=85)
                o["thumb"] = rel
            except Exception:
                o["thumb"] = u
            if os.path.exists(tmp):
                os.remove(tmp)
        elif tipo == "youtube" or (tipo == "video" and yt_id(o.get("link"))):
            # NUNCA a capa (thumbnail) do YouTube (Amanda, 2026-11-11: poluída, apelativa): uma cena do próprio vídeo,
            # no trecho sugerido (yt-dlp baixa 2 s em 480p + ffmpeg tira o quadro). Sem cena, fica sem miniatura.
            ini = 20
            tr = str(o.get("trecho") or o.get("inicio") or "").split("–")[0].split("-")[0].strip()
            if tr:
                p = [int(x) for x in tr.split(":") if x.strip().isdigit()]
                ini = p[0] * 60 + p[1] if len(p) == 2 else (p[0] if p else 20)
            tmpv = os.path.join(OUT, f"_yt_{l['id']}_{j}")
            from config import ytdlp_bin
            if not ytdlp_bin():       # sem o yt-dlp: fica sem miniatura (a opção continua, com o link)
                continue
            subprocess.run([ytdlp_bin(), "--js-runtimes", "node", "-q", "--no-warnings", "-f", "b[height<=480]/bv*[height<=480]",
                            "--download-sections", f"*{ini + 2}-{ini + 4}", "-o", tmpv + ".%(ext)s", o.get("link", "")],
                           capture_output=True, timeout=180)
            arqv = next((f for f in glob.glob(tmpv + ".*")), None)
            if arqv:
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", arqv, "-frames:v", "1", "-q:v", "3", destino], capture_output=True)
                os.remove(arqv)
            o["thumb"] = rel if os.path.exists(destino) else ""
            o["cena"] = bool(o["thumb"])
        elif tipo == "pagina":
            # print de notícia/site: versão de celular, só logo da fonte + manchete (motor/print_site.py)
            png = destino[:-4] + ".png"
            r = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "print_site.py"),
                                o["link"], png], capture_output=True, text=True, timeout=300)
            try:   # a matéria saiu traduzida pro português? (print_site.py traduz antes do print)
                o["traduzida"] = bool(json.loads(r.stdout.strip().splitlines()[-1]).get("traduzida")) or None
            except Exception:
                pass
            if os.path.exists(png):
                o["thumb"] = rel[:-4] + ".png"
                o["print"] = rel[:-4] + ".png"
            else:
                print(f"  {l['id']}: o site não deixou tirar o print sozinho ({r.stdout.strip()[-120:]}) — tirar pelo Chrome")
        print(f"{l['id']} opção {j + 1}: {o.get('thumb') or 'sem miniatura'}")
        json.dump(D, open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)   # grava a cada uma
json.dump(D, open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# conferência automática do painel (Amanda, 2026-11-11): tira o que ela proibiu antes de ela ver (motor/midias_conferir.py)
if "--guardar-opcoes" not in sys.argv:
    subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "midias_conferir.py"), PROJ])

# prévia de cada lugar (o vídeo dela naquele momento, a foto encaixada, a legenda e a barra do tempo) — Amanda, 2026-11-11
if "--guardar-opcoes" not in sys.argv and os.path.exists(os.path.join(PROJ, "edicao.json")) \
        and os.path.exists(os.path.join(PROJ, "composicao", "assets", "aroll.mp4")):
    subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "midias_quadros.py"), PROJ])
