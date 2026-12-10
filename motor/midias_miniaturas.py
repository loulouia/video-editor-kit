"""Miniaturas do painel de mídias (motor/midias.html, aberto em http://localhost:8787/midias/<slug>).

Lê projetos/<slug>/midias.json e completa o "thumb" de cada opção que ainda não tem:
- "youtube": a capa do vídeo (o ▶ do painel toca o "trecho" sugerido);
- "pagina" (print de matéria/site): versão de celular, só o logo da fonte + a manchete (motor/print_site.py) — já é o print final;
- "imagem"/"logo": cópia pequena local da imagem (site que bloqueia imagem aberta de fora não deixa o painel vazio);
- "voce" (a pessoa manda) e "claude" (o Claude faz depois do OK, ex.: print pelo Chrome): sem miniatura.
As miniaturas ficam em projetos/<slug>/cache/midias/ (não são as mídias finais: estas só são baixadas depois do OK).

Uso:  python motor/midias_miniaturas.py projetos/<slug> [--refazer] [--so <lugar>]
      python motor/midias_miniaturas.py projetos/<slug> --guardar-opcoes
        (depois do "Enviar escolhas"): guarda em insercoes/<nome do bruto>/outras-opcoes/ as fotos, logos e prints
        que ela NÃO escolheu, em tamanho cheio — viram "Outras opções pra este quadro" no storyboard e a troca não
        depende do link continuar no ar. Vídeos não (pesam): só se ela escolher. Grava "guardada" em cada opção.
"""
import glob, json, os, re, shutil, subprocess, sys

PROJ = os.path.abspath(sys.argv[1])
REFAZER = "--refazer" in sys.argv
# --so <lugar> (Amanda, 2026-11-21: comentário pedindo mídia nova): só as opções daquele lugar, gravando só nele —
# os outros lugares (e os cliques dela enquanto isso) nunca são reescritos
SO = sys.argv[sys.argv.index("--so") + 1] if "--so" in sys.argv else None
ARQ = os.path.join(PROJ, "midias.json")
OUT = os.path.join(PROJ, "cache", "midias")
os.makedirs(OUT, exist_ok=True)
D = json.load(open(ARQ, encoding="utf-8"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import midias_arquivo as _MA
D0 = _MA.foto(D)


def nome_de(o):
    """parte do nome do arquivo de uma opção, tirada do LINK (estável; o número da opção na lista muda)."""
    import hashlib
    return hashlib.md5(str(o.get("link") or o.get("titulo") or "").encode()).hexdigest()[:10]


# os lugares aparecem sempre na ordem do vídeo (Amanda, 2026-11-16: a colagem de 0:09 ficou no fim, depois do 1:13)
D["lugares"] = sorted(D.get("lugares", []), key=lambda l: (l.get("de") if l.get("de") is not None else 1e9, not l.get("so_midia")))


def chrome():
    """um Chrome que roda sem janela (porta única: config.chrome_sem_janela)."""
    import config
    return config.chrome_sem_janela()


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
                    alvo = os.path.join(dest, f"{l['id']}_{nome_de(o)}.png")
                    shutil.copy(src, alvo)
                    o["guardada"] = os.path.relpath(alvo, raiz); n_ok += 1
                else:
                    n_falha.append(f"{l['id']} opção {j + 1} (print)")
                continue
            u = o.get("link_imagem") or o.get("link") or ""
            ext = os.path.splitext(u.split("?")[0])[1].lower()
            ext = ext if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif") else ".jpg"
            alvo = os.path.join(dest, f"{l['id']}_{nome_de(o)}{ext}")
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
        _MA.salvar_juntando(ARQ, D0, D)
    import armazem; armazem.enviar_pasta(f"insercoes/{pasta}/outras-opcoes")   # modo Drive: as opções guardadas sobem pro Drive
    print(f"guardadas {n_ok} opções em insercoes/{pasta}/outras-opcoes/" + (f"; não deu: {', '.join(n_falha)}" if n_falha else ""))
    sys.exit(0)

def gravar():
    """midias.json sem apagar o que ela clicou nem o que outro script gravou enquanto as miniaturas eram feitas: aplica
    só o que esta rodada mudou (midias_arquivo.salvar_juntando, revisão de 2026-11-21)."""
    _MA.salvar_juntando(ARQ, D0, D)


def fazer(l, j, o):
    """a miniatura de uma opção (roda junto com as outras: cada uma mexe só na sua opção)."""
    local = not (o.get("thumb") or "").startswith("http") or o.get("tipo") not in ("imagem", "logo")
    th = o.get("thumb") or ""
    sumiu = bool(th) and not th.startswith("http") and not os.path.isfile(os.path.join(PROJ, th))   # sumiu do disco
    capa_yt = "ytimg.com" in th or ("youtube" in th and th.startswith("http"))   # capa do YouTube: nunca fica
    # nome antigo, pelo NÚMERO da opção (até 2026-11-21): quando a lista mudava, a miniatura de uma opção gravava por
    # cima da de outra e o cartão mostrava a foto errada. Nome pelo número que não é mais o dela = refazer; menos a capa
    # marcada como desta mídia (thumb_de = link): é dela, e a do TikTok não dá pra baixar de novo (2026-12-08)
    _velho = re.fullmatch(r"cache/midias/" + re.escape(l["id"]) + r"_(\d+)\.(?:jpg|png)", th)
    trocado = bool(_velho) and int(_velho.group(1)) != j and o.get("thumb_de") != o.get("link")
    if o.get("thumb") and o.get("thumb_de") == o.get("link") and local and not REFAZER and not sumiu and not capa_yt and not trocado:
        return                                   # miniatura já é desta mídia
    th_ant = th if th and not th.startswith("http") and not sumiu and not trocado and not capa_yt else ""
    o["thumb"] = ""
    o["thumb_de"] = o.get("link")
    nome = f"{l['id']}_{nome_de(o)}.jpg"          # pelo LINK, nunca pelo número da lista (que muda)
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
            return
        with _REDES:          # no máximo 3 downloads de rede social ao mesmo tempo (o site não acha que é robô)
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
    elif tipo == "video" and o.get("link"):
        # vídeo do Instagram/TikTok (2026-11-21: ficava sem capa): a capa pelo yt-dlp; o TikTok costuma bloquear, aí
        # fica a capa que o Claude já tinha guardado (foto do vídeo no Chrome dela)
        from config import ytdlp_bin
        with _REDES:
            r = subprocess.run([ytdlp_bin(), "-q", "--no-warnings", "--print", "thumbnail", o["link"]], capture_output=True,
                               text=True, timeout=60) if ytdlp_bin() else subprocess.CompletedProcess([], 1, "", "")
        u = (r.stdout or "").strip().splitlines()[-1:] or [""]
        if u[0].startswith("http"):
            subprocess.run(["curl", "-sL", "-m", "30", "-A", "Mozilla/5.0", "-o", destino + ".orig", u[0]], capture_output=True)
            try:
                from PIL import Image
                im = Image.open(destino + ".orig").convert("RGB"); im.thumbnail((600, 600)); im.save(destino, quality=85)
                o["thumb"] = rel
            except Exception:
                pass
            if os.path.exists(destino + ".orig"):
                os.remove(destino + ".orig")
    if not o.get("thumb") and th_ant:
        o["thumb"] = th_ant                        # não deu pra refazer: a capa que já existia continua
    print(f"{l['id']} opção {j + 1}: {o.get('thumb') or 'sem miniatura'}", flush=True)
    with _TRAVA_GRAVAR:
        gravar()   # grava a cada uma (uma de cada vez)

# 8 de cada vez (Amanda, 2026-11-22: "OTIMIZAR TUDO, sem perder qualidade"): cada opção é baixar uma foto, cortar 2 s de
# um vídeo ou tirar um print, quase tudo esperando a internet; uma por vez, 108 opções levavam 2 min
import threading
from concurrent.futures import ThreadPoolExecutor
_TRAVA_GRAVAR = threading.Lock()
_REDES = threading.Semaphore(3)   # downloads de rede social (yt-dlp) ao mesmo tempo
MINIATURAS_JUNTAS = 8
_fila = []
for l in D.get("lugares", []):
    if SO and l.get("id") != SO:      # comentário num momento: só as miniaturas dele
        continue
    _fila += [(l, j, o) for j, o in enumerate(l.get("opcoes", []))]
with ThreadPoolExecutor(MINIATURAS_JUNTAS) as _ex:
    list(_ex.map(lambda a: fazer(*a), _fila))
gravar()

# conferência automática do painel (Amanda, 2026-11-11): tira o que ela proibiu antes de ela ver (motor/midias_conferir.py)
if "--guardar-opcoes" not in sys.argv:
    subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "midias_conferir.py"), PROJ]
                   + (["--so", SO] if SO else []))

# prévia de cada lugar (o vídeo dela naquele momento, a foto encaixada, a legenda e a barra do tempo) — Amanda, 2026-11-11
if "--guardar-opcoes" not in sys.argv and os.path.exists(os.path.join(PROJ, "edicao.json")) \
        and os.path.exists(os.path.join(PROJ, "composicao", "assets", "aroll.mp4")):
    subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "midias_quadros.py"), PROJ]
                   + (["--so", SO] if SO else []))
