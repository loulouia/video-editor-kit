"""Capa e legenda do post de um vídeo entregue (aba Entrega da página do vídeo). Vale pra todo padrão.

Capa: o melhor quadro do vídeo que ela gravou (o bruto com a cor escolhida, ou o vídeo cortado quando o bruto não está no
computador — limpo, sem legenda nem mídia por cima) + um título de 2 a 5 palavras do gancho, no estilo do padrão
(padrao.json -> "capa": "caixa" = caixa arredondada com texto, "sombra" = texto com sombra), sem cobrir o rosto
(acima da cabeça; sem espaço, abaixo do queixo) e dentro do recorte 4:5 que aparece no perfil.
Legenda: escrita pelo Claude com o prompt da marca (marcas/<marca>/legenda.md), a partir do roteiro/transcrição.
Sem esse arquivo, não há legenda (nunca inventar): a aba avisa que entra quando o prompt estiver pronto.

Arquivos: projetos/<slug>/entrega/ (capa.jpg, legenda.txt, candidatos) — vão no backup — e cópia da legenda em editados/
ao lado do vídeo (<nome>-legenda.txt). A capa NÃO vai pro editados/ por enquanto (CAPA_NOS_EDITADOS). Registrados em
projeto.json -> entregas[-1].

Uso:
  python motor/post.py projetos/<slug> candidatos            12 quadros candidatos (folha numerada entrega/candidatos.jpg)
  python motor/post.py projetos/<slug> capa <nº> "Título" [--cor branca|preta]
        capa com o candidato nº (ou um segundo: 12.5s, do bruto; sem o bruto no computador, do vídeo cortado);
        sem título/cor, repete os da capa anterior.
        A pessoa também escolhe o quadro e a cor da caixa na aba Entrega (o servidor chama este mesmo comando).
  python motor/post.py projetos/<slug> legenda <arquivo.txt>  grava a legenda escrita pelo Claude
"""
import json, os, shutil, subprocess, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ

P = Projeto(sys.argv[1])
cmd = sys.argv[2]
p = json.load(open(P.path("projeto.json"), encoding="utf-8"))
if not p.get("entregas"):
    sys.exit("o vídeo ainda não foi entregue (motor/entregar.py)")
ent = p["entregas"][-1]
# os quadros da capa vêm do bruto (o vídeo entregue tem legenda e mídias por cima); com a cor escolhida no vídeo
# gravação em partes (projeto.json -> "brutos", 2026-11-25): os quadros saem de todas as partes, no tempo emendado
ARQS = __import__("config").partes_da_gravacao(p)
import armazem
for VIDEO in ARQS:
    if not os.path.exists(VIDEO) and armazem.modo() == "drive":     # o Mac já foi liberado depois da entrega: baixa de novo
        armazem.garantir("brutos/" + os.path.basename(VIDEO))
# SEM A GRAVAÇÃO neste computador (o original apagado depois da entrega, ou uma cópia de teste; 2026-12-09, a reentrega
# da cópia do C0290 parava na capa): os quadros saem do vídeo cortado, que já tem só o que ficou no vídeo e a cor escolhida
SEM_GRAVACAO = not all(os.path.isfile(a) for a in ARQS) and os.path.isfile(os.path.join(P.assets, "aroll.mp4"))
if SEM_GRAVACAO:
    ARQS = [os.path.join(P.assets, "aroll.mp4")]
FONTE = "cortado" if SEM_GRAVACAO else "gravacao"     # o tempo dos quadros guardados (candidatos.json, capa) é desta fonte
LUT = P.lut()
# A CAPA FICA SÓ NO EDITOR, POR ENQUANTO (Amanda, 2026-11-23: "todos os vídeos entregues estão sendo entregues com uma
# versão com essa faixa branca no fundo, remova isso por enquanto até eu lapidar sobre a capa do vídeo. As clientes que
# usam o fluxo do drive estão recebendo isso junto com o vídeo e não estão entendendo nada"; "Só do que é entregue"):
# a capa continua na aba Entrega e na Semana (projetos/<slug>/entrega/capa.jpg), mas não vai pro editados/ (nem pro Drive
# das clientes). Pra voltar: True. No editor das clientes, o envio da capa pro Drive fica DENTRO do mesmo `if`.
CAPA_NOS_EDITADOS = False
FILTRO = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" + (("," + P.filtro()) if P.filtro() and not SEM_GRAVACAO else "")
BASE = os.path.splitext(os.path.basename(ent["arquivo"]))[0]     # editor antigo dos clientes guardava "editados/<nome>"
PASTA = P.path("entrega")
os.makedirs(PASTA, exist_ok=True)
C = P.S.get("capa") or {}


def salvar_projeto():
    json.dump(p, open(P.path("projeto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def duracao(v):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v],
                                capture_output=True, text=True).stdout.strip())


_DURS = []


def quadro(t, saida):
    """o quadro no segundo t da gravação (com partes, na parte em que t cai)."""
    if not _DURS:
        _DURS.extend(duracao(a) for a in ARQS)
    k = 0
    while k < len(ARQS) - 1 and t >= _DURS[k]:
        t -= _DURS[k]; k += 1
    t = max(0.0, min(t, _DURS[k] - 0.1))      # nunca no último instante de uma parte (ali não há quadro)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", ARQS[k], "-frames:v", "1", "-vf", FILTRO, "-q:v", "2", saida],
                   check=True, stdin=subprocess.DEVNULL)


def rostos(arq):
    """caixas dos rostos [x0, y0, x1, y1] em fração (y de cima pra baixo). Mac: Apple Vision; sem ele, lista vazia."""
    try:
        import Vision
        from Foundation import NSURL
        req = Vision.VNDetectFaceRectanglesRequest.alloc().init()
        h = Vision.VNImageRequestHandler.alloc().initWithURL_options_(NSURL.fileURLWithPath_(os.path.abspath(arq)), None)
        h.performRequests_error_([req], None)
        out = []
        for r in req.results() or []:
            b = r.boundingBox()
            out.append([b.origin.x, 1 - b.origin.y - b.size.height, b.origin.x + b.size.width, 1 - b.origin.y])
        return out
    except Exception:
        return []


def nitidez(arq):
    g = np.asarray(Image.open(arq).convert("L").resize((270, 480)), np.float32)
    lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var())


def amostras(D, n, inteira=False):
    """n segundos da gravação espalhados só pelo que ficou no vídeo (timeline.json -> keep; Amanda, 2026-11-29: a capa
    nunca sai de um trecho cortado) e quantos segundos ficaram; sem o timeline, a gravação inteira."""
    try:
        keep = [] if inteira else json.load(open(P.path("timeline.json"), encoding="utf-8"))["keep"]
    except (OSError, ValueError, KeyError):
        keep = []
    keep = [(max(0.0, a), min(D - 0.1, b)) for a, b in keep if min(D - 0.1, b) - max(0.0, a) > 0.3]
    if not keep:
        return [0.6 + (D - 1.6) * k / (n - 1) for k in range(n)], D
    tot, out = sum(b - a for a, b in keep), []
    for k in range(n):
        x = tot * (k + 0.5) / n
        for a, b in keep:
            if x <= b - a:
                out.append(a + x)
                break
            x -= b - a
    return out, tot


def no_tempo_de_agora(t, fonte):
    """o segundo guardado (de quando a capa foi escolhida) no tempo da fonte de agora: a gravação pode ter saído ou
    voltado desde então (2026-12-09). Pela conta do vídeo cortado (timeline.json -> keep, speed), a mesma do corte."""
    if (fonte or "gravacao") == FONTE:
        return t
    try:
        tl = json.load(open(P.path("timeline.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return t
    sp, acc = tl.get("speed") or 1.0, 0.0
    for a, b in tl.get("keep") or []:
        d = (b - a) / sp
        if FONTE == "cortado" and a - 1e-6 <= t <= b + 1e-6:
            return acc + (t - a) / sp
        if FONTE == "gravacao" and t <= acc + d + 1e-6:
            return a + (t - acc) * sp
        acc += d
    return t


if cmd == "candidatos":
    D = sum(duracao(a) for a in ARQS)     # a gravação inteira, com todas as partes
    n = 36
    tmp = []
    tempos, ficou = amostras(D, n, SEM_GRAVACAO)   # o vídeo cortado já é só o que ficou
    for k, t in enumerate(tempos):
        a = os.path.join(PASTA, f"_t{k:02d}.jpg")
        quadro(t, a)
        fs = rostos(a)
        rosto = max(fs, key=lambda f: (f[2] - f[0]) * (f[3] - f[1])) if fs else None
        area = (rosto[2] - rosto[0]) * (rosto[3] - rosto[1]) if rosto else 0
        tmp.append((nitidez(a) * (0.2 + area), t, a, bool(rosto)))
    # os 12 melhores, com pelo menos ~D/20 s entre eles (momentos diferentes), sempre com rosto se houver
    esc, gap = [], ficou / 20
    for s, t, a, r in sorted(tmp, key=lambda x: (not x[3], -x[0])):
        if len(esc) < 12 and all(abs(t - e[1]) >= gap for e in esc):
            esc.append((s, t, a, r))
    esc.sort(key=lambda x: x[1])
    lista, ims = [], []
    for i, (_, t, a, _) in enumerate(esc, 1):
        dst = os.path.join(PASTA, f"candidato_{i:02d}.jpg")
        shutil.copy(a, dst)
        lista.append({"n": i, "t": round(t, 2), "fonte": FONTE, "arquivo": f"entrega/candidato_{i:02d}.jpg"})
        im = Image.open(dst).convert("RGB").resize((216, 384))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 64, 28], fill="black")
        d.text((6, 6), f"{i}  {t:.1f}s", fill="white")
        ims.append(im)
    for _, _, a, _ in tmp:
        os.remove(a)
    cols = 6
    folha = Image.new("RGB", (cols * 220, ((len(ims) + cols - 1) // cols) * 388), "gray")
    for i, im in enumerate(ims):
        folha.paste(im, ((i % cols) * 220, (i // cols) * 388))
    folha.save(os.path.join(PASTA, "candidatos.jpg"), quality=88)
    json.dump(lista, open(os.path.join(PASTA, "candidatos.json"), "w", encoding="utf-8"), indent=1)
    print("folha:", os.path.join(PASTA, "candidatos.jpg"))
    for c in lista:
        print(f"  {c['n']:2d}  {c['t']:6.2f} s")

elif cmd == "capa":
    if not C:
        sys.exit(f"o padrão {P.p['padrao']} não tem \"capa\" no padrao.json")
    args = sys.argv[3:]
    cor_esc = None
    if "--cor" in args:
        k = args.index("--cor"); cor_esc = args[k + 1]; del args[k:k + 2]
    ant = ent.get("capa") or {}
    alvo = args[0] if args else str(ant.get("n") or ant.get("segundo", 0)) + ("" if ant.get("n") else "s")
    titulo = args[1] if len(args) > 1 else ant.get("titulo")
    if not titulo:
        sys.exit("falta o título da capa")
    cores = C.get("cores") or {}
    cor_esc = cor_esc or ant.get("cor") or C.get("cor_padrao") or next(iter(cores), None)
    n_esc = None
    if alvo.endswith("s"):
        t = no_tempo_de_agora(float(alvo[:-1].replace(",", ".")), ant.get("fonte") if not args else FONTE)
    else:
        lista = json.load(open(os.path.join(PASTA, "candidatos.json"), encoding="utf-8"))
        n_esc = int(alvo)
        c_ = next(c for c in lista if c["n"] == n_esc)
        t = no_tempo_de_agora(c_["t"], c_.get("fonte"))
    base_q = os.path.join(PASTA, "_quadro.jpg")
    quadro(t, base_q)
    im = Image.open(base_q).convert("RGB")
    W, H = im.size
    titulo = __import__("config").caixa_txt(titulo, __import__("config").caixa_de(C, "normal"))   # capa.caixa

    # fonte: a do sistema pedida pelo padrão (ex.: Instagram Sans, a "Classic" do Instagram — nunca vai no pacote,
    # é procurada nas fontes instaladas do computador); sem ela, a fonte do padrão
    fonte_arq = os.path.join(P.padrao_dir, P.S["fonte"]["arquivo"])
    pastas = [os.path.expanduser("~/Library/Fonts"), "/Library/Fonts", os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"),
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"), os.path.expanduser("~/.local/share/fonts")]
    for nome in C.get("fonte_sistema", []):
        achou = next((os.path.join(d, nome) for d in pastas if os.path.isfile(os.path.join(d, nome))), None)
        if achou:
            fonte_arq = achou
            break
    else:
        if C.get("fonte_sistema"):
            print(f"⚠️  a fonte {C['fonte_sistema'][0]} não está instalada neste computador — usei a fonte do padrão")

    # a grossura só do título do vídeo (Amanda, 2026-12-09: "Grossura só do título") vale na capa, na fonte da capa: a
    # mesma conta do vídeo (config.peso_titulo_com), presa ao que essa fonte tem; o tamanho já vem no C (config.Projeto)
    peso_capa = C.get("peso")
    _dt = __import__("config").passo_peso(P.p.get("titulo_peso_delta"))
    if _dt:
        import config as _cf
        _fx = _cf.faixa_familia(fonte_arq)
        peso_capa = _cf.peso_titulo_com(peso_capa or _cf.faixa_fonte(fonte_arq)["padrao"], _dt, _fx)
        if not _fx["variavel"]:        # família de arquivos (Instagram Sans Medium, Bold...): o arquivo dessa grossura
            fonte_arq = _cf.arquivo_peso(fonte_arq, peso_capa, False, P.path("cache", "fontes"))

    def fonte(px):
        f = ImageFont.truetype(fonte_arq, px)
        if peso_capa:
            try:
                f.set_variation_by_axes([peso_capa])
            except Exception:
                pass
        return f

    caixa = C.get("estilo") in ("caixa", "caixa_linhas")
    pad = C.get("folga_px", 0) if caixa else 0
    larg_max = C.get("largura_max", 0.85) * W - 2 * pad

    from regras import equilibrar_linhas as equilibrar   # nada de palavra sozinha na última linha (C0290, 2026-11-12)

    def quebrar(px):
        f, palavras, linhas = fonte(px), titulo.split(), []
        for w in palavras:
            if linhas and f.getlength(linhas[-1] + " " + w) <= larg_max:
                linhas[-1] += " " + w
            else:
                linhas.append(w)
        return f, equilibrar(palavras, len(linhas), f.getlength) if len(linhas) > 1 else linhas

    px = C.get("px", 90)
    f, linhas = quebrar(px)
    while px > C.get("px_min", 50) and (len(linhas) > C.get("linhas_max", 3) or max(f.getlength(l) for l in linhas) > larg_max):
        px -= 4
        f, linhas = quebrar(px)
    alt_l = int(px * C.get("entrelinha", 1.05))
    tw = int(max(f.getlength(l) for l in linhas))
    th = alt_l * len(linhas)
    bw, bh = tw + 2 * pad, th + 2 * pad
    z0, z1 = (v * H for v in C.get("zona_4x5", [0.148, 0.852]))
    fr = rostos(base_q)
    rosto = max(fr, key=lambda r: (r[2] - r[0]) * (r[3] - r[1])) if fr else None
    fol = C.get("folga_rosto", 0.025) * H
    if rosto:
        topo_cab = rosto[1] * H - 0.35 * (rosto[3] - rosto[1]) * H      # Vision pega do supercílio: o cabelo fica acima
        queixo = rosto[3] * H
        livre = lambda yy: yy + bh <= topo_cab - fol or yy >= queixo + fol
        if C.get("posicao") == "meio":
            # no meio da tela; se bater no rosto, o lugar livre mais perto do meio (abaixo do queixo ou acima da cabeça)
            meio = H / 2 - bh / 2
            opcoes = [yy for yy in (meio, queixo + fol, topo_cab - fol - bh) if z0 <= yy and yy + bh <= z1 and livre(yy)]
            y = min(opcoes, key=lambda yy: abs(yy - meio)) if opcoes else None
        elif topo_cab - fol - bh >= z0:
            y = max(z0, (z0 + topo_cab - fol - bh) / 2)                 # acima da cabeça, no meio do espaço livre
        elif queixo + fol + bh <= z1:
            y = queixo + fol
        else:
            y = None
        if y is None:
            y = z0
            print("⚠️  não há espaço fora do rosto dentro do recorte 4:5 — escolher outro quadro ou um título mais curto")
    else:
        y = H / 2 - bh / 2 if C.get("posicao") == "meio" else z0 + 0.06 * H
        print("⚠️  não achei o rosto neste quadro — conferir se o título não cobre ninguém")
    x = (W - bw) / 2
    cor = (cores.get(cor_esc) or {}).get("cor", C.get("cor", "#FFFFFF"))
    fundo = (cores.get(cor_esc) or {}).get("fundo", C.get("fundo", "#FFFFFF"))
    cam = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(cam)
    if C.get("estilo") == "caixa_linhas":
        # como o texto "Classic" com fundo do Instagram: uma caixa arredondada por linha, encostadas
        r_ = int(C.get("raio_fator", 0.32) * px)
        for i, l in enumerate(linhas):
            lw = f.getlength(l)
            d.rounded_rectangle([(W - lw) / 2 - pad, y + i * alt_l, (W + lw) / 2 + pad, y + (i + 1) * alt_l + 2 * pad],
                                radius=r_, fill=fundo)
    elif caixa:
        d.rounded_rectangle([x, y, x + bw, y + bh], radius=C.get("raio_px", 24), fill=fundo)
    else:
        sombra = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ds = ImageDraw.Draw(sombra)
        for i, l in enumerate(linhas):
            lw = f.getlength(l)
            ds.text(((W - lw) / 2, y + pad + i * alt_l + 3), l, font=f, fill=(0, 0, 0, 150))
        cam = Image.alpha_composite(cam, sombra.filter(ImageFilter.GaussianBlur(8)))
        d = ImageDraw.Draw(cam)
    asc, desc = f.getmetrics()
    ajuste = (alt_l - (asc + desc)) / 2      # texto centrado na altura da linha
    for i, l in enumerate(linhas):
        lw = f.getlength(l)
        d.text(((W - lw) / 2, y + pad + i * alt_l + ajuste), l, font=f, fill=cor)
    final = Image.alpha_composite(im.convert("RGBA"), cam).convert("RGB")
    out = os.path.join(PASTA, "capa.jpg")
    final.save(out, quality=92)
    os.remove(base_q)
    if CAPA_NOS_EDITADOS:     # (cliente: o armazem.enviar da capa pro Drive fica aqui dentro, logo depois da cópia)
        shutil.copy(out, os.path.join(RAIZ, "editados", BASE + "-capa.jpg"))
        armazem.enviar("editados/" + BASE + "-capa.jpg")          # modo Drive: a capa vai pro editados/ do Drive (conferida)
    ent["capa"] = {"arquivo": "entrega/capa.jpg", "segundo": round(t, 2), "fonte": FONTE, "n": n_esc,
                   "titulo": args[1] if len(args) > 1 else ant.get("titulo"), "cor": cor_esc}
    if CAPA_NOS_EDITADOS:
        ent["capa"]["editados"] = BASE + "-capa.jpg"
    salvar_projeto()
    print("capa:", out, f"(quadro de {t:.2f} s{', caixa ' + cor_esc if cor_esc else ''})")

elif cmd == "legenda":
    txt = open(sys.argv[3], encoding="utf-8").read().strip() + "\n"
    open(os.path.join(PASTA, "legenda.txt"), "w", encoding="utf-8").write(txt)
    open(os.path.join(RAIZ, "editados", BASE + "-legenda.txt"), "w", encoding="utf-8").write(txt)
    armazem.enviar("editados/" + BASE + "-legenda.txt")
    ent["legenda"] = {"arquivo": "entrega/legenda.txt", "editados": BASE + "-legenda.txt"}
    salvar_projeto()
    print("legenda gravada:", len(txt), "caracteres")
else:
    sys.exit("comando: candidatos | capa | legenda")
