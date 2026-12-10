"""Projeto do CapCut (Amanda, 2026-11-12): um .zip pra baixar na aba Preview e abrir no CapCut com tudo editável.

Uso: python motor/capcut.py projetos/<slug>     -> última linha: JSON {"zip": <caminho>, "avisos": [...]}
     python motor/capcut.py projetos/<slug> --previsao   -> quanto vai levar (texto curto)

Ela descompacta o .zip e põe a pasta dentro da pasta de projetos do CapCut (Mac: ~/Movies/CapCut/User Data/Projects/
com.lveditor.draft; Windows: %LOCALAPPDATA%\\CapCut\\User Data\\Projects\\com.lveditor.draft). O projeto aponta pras
mídias da pasta "midias" do próprio projeto, com a marcação de pasta do CapCut (funciona em qualquer computador).

O que entra, em camadas (lido do que o motor montou, o mesmo em todo estilo: cache/layouts.json -> trechos[].camadas e
audio, cache/textos.json -> legendas, título, palavras em destaque, textos, e as camadas que não são de um corte (extras:
a colagem do título, a caixa do topo, a logo); o Tutorial Caderno grava os dele em cache/capcut_*.json):
  - o vídeo dela cortado (aroll.mp4), um pedaço por trecho, com o zoom e o enquadramento do trecho (zoom animado =
    pontos de animação de tamanho e posição); a voz vai junto, no volume final do vídeo entregue;
  - cada foto/print na própria camada, no lugar e no tamanho do Studio, recortada, com os cantos, a sombra e a moldura
    do celular do padrão (PNG com transparência); foto com zoom lento vira vídeo com transparência (.mov, o zoom fica
    dentro do quadro como no Studio); entrada animada das fotos = pontos de animação (aparece e sobe);
    vídeos à frente recortados no tamanho e repetidos se forem mais curtos que o trecho (como no Studio);
  - fundo de cor (o preto é o fundo do próprio CapCut); o final preto cobre o vídeo; o recorte dela da tela verde
    como vídeo com transparência (.mov);
  - legendas (uma linha = um texto), título do começo, etiquetas/nomes (com o fundo) e a palavra do final como TEXTO;
  - música e efeitos sonoros, cada um na sua faixa, no momento, no volume e com o sumiço suave do Studio.
Não sai igual (cada um vira aviso, avisos_de_texto e os avisos de cada camada): o movimento do texto escolhido nas Escolhas
(as palavras entram na hora certa, paradas), as animações das imagens (paradas no lugar final), o efeito negativo, o
preto e branco, o título com a letra mais larga, a sombra do texto e a flutuação das fotos. Molde do formato: motor/capcut_modelo.json (CapCut do Mac). No Windows
ainda não foi testado. Sem caminho pessoal: o endereço da pasta de projetos é calculado no computador de quem baixa.
"""
import copy, glob, json, os, platform, re, shutil, subprocess, sys, tempfile, time, uuid, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ
import legenda_composta as LC       # a fonte e a medida únicas dos textos (2026-12-05, pente fino)
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
US = 1_000_000
# tamanho do texto: o CapCut mede a letra numa escala própria; 1 unidade ≈ CAPCUT_PX px num vídeo 1080×1920
# (medido abrindo o C0290 no CapCut 9.7.1 do Mac, 2026-11-12)
CAPCUT_PX = 6.1
# distância entre linhas no CapCut (medida no 9.7 com a fonte do padrão): distância / tamanho = LINHA_A + LINHA_B × ajuste
LINHA_A, LINHA_B = 18.77, 15.5
PASTA_DO_PROJETO = "##_draftpath_placeholder_0E685133-18CE-45ED-8CB8-2904A212EC80_##"
# medidas da sombra e da moldura do celular: as MESMAS do montar_layouts.py (sombra() e moldura())
SOMBRA_PAD, SOMBRA_DESCE, SOMBRA_BLUR, SOMBRA_ALFA, MOLDURA_COR = 60, 14, 26, 120, (18, 18, 18, 255)


def pasta_capcut():
    """onde o CapCut guarda os projetos neste computador."""
    if platform.system() == "Windows":
        return os.path.join(os.environ.get("LOCALAPPDATA", ""), "CapCut", "User Data", "Projects", "com.lveditor.draft")
    return os.path.join(os.path.expanduser("~"), "Movies", "CapCut", "User Data", "Projects", "com.lveditor.draft")


def nome_seguro(t):
    """nome da pasta do projeto: sem os caracteres que quebram pasta no Mac/Windows."""
    t = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "-", str(t or "")).strip(" .-")
    return t[:80] or "video"


def novo_id():
    return str(uuid.uuid4()).upper()


def us(s):
    return int(round(s * US))


def dur_midia(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def dims(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0:s=x", f], capture_output=True, text=True)
    w, h = (r.stdout.strip().split("\n")[0] or "0x0").split("x")[:2]
    return int(w), int(h)


def hexrgb(h):
    h = (h or "#ffffff").lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]


def eh_preto(cor):
    return str(cor).lower() in ("#000", "#000000", "black")


# ---------------------------------------------------------------- frescor e previsão
def _mt(f):
    return os.path.getmtime(f) if os.path.exists(f) else 0


def arquivos(pd):
    """de onde o projeto do CapCut lê as camadas e os textos, em todo estilo: a montagem (cache/layouts.json) e a
    composição (cache/textos.json)."""
    return os.path.join(pd, "cache", "layouts.json"), os.path.join(pd, "cache", "textos.json")


def base_na_caixa(P, B):
    """o vídeo da montagem numa caixa sobre uma cor (layouts.json -> base; o quadro de cima do Tutorial Caderno), na tela
    inteira: o vídeo-base do CapCut. Feito só no clique, a partir do vídeo da montagem."""
    x0, y0, x1, y1 = B["caixa"]
    w, h = int(round((x1 - x0) * 1080 / 2) * 2), int(round((y1 - y0) * 1920 / 2) * 2)
    src, out = P.path("composicao", "assets", B["arquivo"]), P.path("composicao", "assets", "aroll_caixa.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-f", "lavfi", "-i", f"color=c={B.get('fundo', '#000')}:s=1080x1920:r=30",
                    "-filter_complex", f"[0:v]scale={w}:{h}[q];[1][q]overlay={int(x0 * 1080)}:{int(y0 * 1920)}:shortest=1[v]",
                    "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-c:a", "copy", out], check=True)
    return out


def assinatura(pd):
    """o que entra no projeto do CapCut, pelos arquivos de onde ele é lido. Mudou = o .zip baixado ficou velho."""
    lj, tj = arquivos(pd)
    fs = [lj, tj] + [os.path.join(pd, *c) for c in (("edicao.json",), ("projeto.json",), ("composicao", "assets", "aroll.mp4"))]
    return "-".join(str(round(_mt(f))) for f in fs)


def precisa_montar(pd):
    """os dados da montagem não existem, são de antes do projeto do CapCut, ou a edição mudou depois da última montagem."""
    lj, tj = arquivos(pd)
    if not (os.path.exists(lj) and os.path.exists(tj)):
        return True
    try:
        L = json.load(open(lj, encoding="utf-8"))
        if not any("camadas" in t for t in L.get("trechos", [])):
            return True
        if L.get("video_base") and not os.path.exists(os.path.join(pd, "composicao", "assets", L["video_base"])):
            return True
    except Exception:
        return True
    return _mt(os.path.join(pd, "edicao.json")) > min(_mt(lj), _mt(tj)) + 2


def previsao(pd):
    """quanto leva, pro aviso da página. Medido no C0290 (3:15): gerar o .zip ~2 min; montar de novo ~20 min; refazer o
    recorte da tela verde (que a limpeza tira de vídeo entregue) ~20 min; refazer o vídeo cortado a partir do bruto ~20 min."""
    import restaurar
    m = 2
    if not os.path.exists(os.path.join(pd, "composicao", "assets", "aroll.mp4")):
        m += 20
    try:
        if restaurar.precisa_recorte(Projeto(pd)) and not os.path.exists(os.path.join(pd, "cache", "subject.webm")):
            m += 20
    except Exception:
        pass
    if precisa_montar(pd):     # a montagem velha é refeita no clique (o que não mudou pula)
        m += 20
    return f"uns {m} min"


# ---------------------------------------------------------------- geometria (regras puras, testadas no testar.py)
def posicao(cx, cy):
    """centro em px na tela 1080×1920 -> deslocamento do CapCut (meia tela = 1; y pra cima é positivo)."""
    return round((cx - W / 2) / (W / 2), 6), round((H / 2 - cy) / (H / 2), 6)


def escala_para(mw, mh, largura_px):
    """o CapCut encaixa a mídia inteira na tela e depois aplica a escala: escala que deixa a mídia com largura_px."""
    caber = min(W / mw, H / mh)
    return largura_px / (mw * caber)


def desliza_no_clip(pes):
    """quanto o vídeo dela desce (negativo) ou sobe no CapCut pelo deslocamento da montagem (layouts.json -> pessoa ->
    desliza_y, fração da altura da tela, pra baixo positivo): o CapCut mede a posição em meia tela, pra cima positivo."""
    return round(-2 * float((pes or {}).get("desliza_y") or 0), 6)


def janela_para_clip(jan):
    """janela do vídeo dela mostrada [x, y, lado] (fração do quadro, lado = 1/zoom) -> escala e posição do CapCut."""
    x, y, lado = jan
    z = 1 / lado
    cx, cy = x + lado / 2, y + lado / 2                   # centro da janela, em fração do quadro original
    return z, round((0.5 - cx) * z * 2, 6), round(-(0.5 - cy) * z * 2, 6)


def linhas_do_bloco(palavras):
    """palavras de um bloco de legenda, na ordem da fala -> linhas. Nunca reordena (a legenda composta põe palavras
    em alturas diferentes; ordenar pela posição trocava "é curadoria" por "curadoria. é"): começa linha nova quando a
    palavra volta pra esquerda da anterior."""
    linhas = []
    for p in palavras:
        if linhas and p["x"] > linhas[-1][-1]["x"] + linhas[-1][-1]["w"] * 0.5:
            linhas[-1].append(p)
        else:
            linhas.append([p])
    return linhas


def entrada_da_palavra(t, k, de, ate, antes=0.0):
    """o instante em que o vídeo mostra a palavra k de um bloco de legenda [de, ate) que fala t (cache/textos.json): a
    mesma conta da composição (gerar_layouts.py). Palavra por palavra: o fade começa `antes` da fala; nas outras, a
    primeira palavra entra com o bloco e as seguintes quando são faladas (até 0,05 s antes do fim); sem tempo, com o bloco."""
    if t is None:
        return de
    if antes:
        return round(max(de, t - antes), 3)
    if k and t > de + 0.02:
        return round(min(t, ate - 0.05), 3)
    return de


def fade_antes_da_fala(S):
    """quanto a palavra começa a aparecer antes da fala na legenda palavra por palavra do estilo (o fade da entrada,
    legenda.palavra_por_palavra.entrada, a mesma conta da composição); nos outros tipos de legenda, 0."""
    pp = ((__import__("config").legenda_da_opcao(S) or {}).get("legenda") or {}).get("palavra_por_palavra")
    if not pp:
        return 0.0
    ent = (pp if isinstance(pp, dict) else {}).get("entrada") or {}
    return __import__("config").legenda_entrada_antes(ent.get("duracao", 0.12))


def niveis_das_palavras(texto, palavras):
    """o nível de cada palavra de um bloco de legenda (0 pequena, 1 média, 2 grande), pelo texto marcado do plano
    (edicao.json -> legendas, "o que a_maioria|1 / não sabe|2", o mesmo que o encaixe lê) casado em ordem com as palavras
    de cache/textos.json (o bloco dividido no corte tem só um pedaço delas). Sem casar: grande = 2, as outras 0."""
    import legenda_composta as LC
    marc = [(w.lstrip("<"), nv) for g in LC.ler(texto or "") for trecho, nv in g for w in trecho.split()]
    chave = lambda s: s.lower().strip()
    nomes = [chave(p["txt"]) for p in palavras]
    for ini in range(len(marc) - len(nomes) + 1):
        if [chave(w) for w, _ in marc[ini:ini + len(nomes)]] == nomes:
            return [nv for _, nv in marc[ini:ini + len(nomes)]]
    return [2 if p.get("grande") else 0 for p in palavras]


def espacamento_do_nivel(cfg, nivel):
    """o espaço entre as letras (fração do tamanho) com que o vídeo desenha a palavra desse nível: a mesma tabela do
    encaixe (legenda_composta.compor), com os valores da legenda do estilo (config.cfg_legenda)."""
    import legenda_composta as LC
    c = dict(LC.PADRAO, **(cfg or {}))
    pe, pg = c["espacamento_pequena"], c["espacamento_grande"]
    return {0: pe, 1: (pe + pg) / 2, 2: pg}.get(nivel, pe)


def ajuste_entrelinha(distancias, tamanhos):
    """distância (px) entre o meio de linhas seguidas no Studio e o tamanho do CapCut da linha de baixo -> o ajuste de
    entrelinha do CapCut que reproduz essas distâncias (média), dentro de limites que o CapCut aceita."""
    if not distancias:
        return 0.02
    alvo = sum(d / t for d, t in zip(distancias, tamanhos)) / len(distancias)
    return round(max(-1.2, min(0.6, (alvo - LINHA_A) / LINHA_B)), 3)


def faixa_livre(trilhas_existentes, ini, fim):
    """índice da primeira faixa em que [ini, fim) não encosta em nada (faixas = listas de (ini, fim)); nova se nenhuma."""
    for i, seg in enumerate(trilhas_existentes):
        if all(b <= ini or a >= fim for a, b in seg):
            return i
    return len(trilhas_existentes)


# ---------------------------------------------------------------- imagens prontas (recorte, cantos, sombra, moldura)
def _conteudo(src, cam):
    im = Image.open(src).convert("RGBA")
    u0, v0, u1, v1 = cam["corte"]
    mw, mh = im.size
    return im.crop((round(u0 * mw), round(v0 * mh), round(u1 * mw), round(v1 * mh)))


def mascara_do_degrade(cam, bw, bh):
    """o degradê da foto no Topo mesclado e na Tela dividida, a MESMA conta da montagem (montar_layouts.mascara_degrade):
    opaca até degrade[0]% da tela e some em linha reta até degrade[1]%, por cima do vídeo dela. Volta a máscara (L) no
    tamanho da caixa, que multiplica o alfa da foto (2026-12-05: "A divisão sutil e com fade no meio nao funciona no
    capcut! Corrija."; antes a foto entrava com a borda reta)."""
    by = cam["caixa"][1]
    a0, a1 = cam["degrade"][0] / 100 * H - by, cam["degrade"][1] / 100 * H - by
    col = [255 if y <= a0 else 0 if y >= a1 else round(255 * (a1 - y) / max(a1 - a0, 1)) for y in range(bh)]
    im = Image.new("L", (1, bh))
    im.putdata(col)
    return im.resize((bw, bh))


def quadro_imagem(conteudo, cam, zoom=1.0):
    """a imagem como o Studio desenha, num quadro: zoom dentro da caixa (zoom lento), cantos, moldura e sombra.
    Devolve (imagem RGBA, sobra) — sobra = px de sombra em volta (a imagem é maior que a caixa)."""
    bx, by, bw, bh = cam["caixa"]
    m, r = cam.get("moldura") or 0, cam.get("raio") or 0
    tw, th = (max(1, bw - 2 * m), max(1, bh - 2 * m)) if m else (max(1, bw), max(1, bh))
    im = conteudo.resize((tw, th), Image.LANCZOS)
    if zoom > 1.0001:   # zoom lento do Studio: amplia e corta no centro, o quadro continua do mesmo tamanho
        zw, zh = round(tw * zoom), round(th * zoom)
        im = im.resize((zw, zh), Image.LANCZOS).crop(((zw - tw) // 2, (zh - th) // 2, (zw - tw) // 2 + tw, (zh - th) // 2 + th))
    if m:     # celular: a imagem é a tela, dentro da moldura
        out = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        ImageDraw.Draw(out).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=r, fill=MOLDURA_COR)
        mk = Image.new("L", im.size, 0)
        ImageDraw.Draw(mk).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=max(r - m, 0), fill=255)
        out.paste(im, (m, m), mk)
        im = out
    elif cam.get("degrade"):   # Topo mesclado / Tela dividida: a foto some em degradê no vídeo dela, como na montagem
        im.putalpha(ImageChops.multiply(im.getchannel("A"), mascara_do_degrade(cam, im.width, im.height)))
    elif r:
        mk = Image.new("L", im.size, 0)
        ImageDraw.Draw(mk).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=r, fill=255)
        im.putalpha(Image.composite(im.getchannel("A"), Image.new("L", im.size, 0), mk))
    if not cam.get("sombra"):
        return im, 0
    p = SOMBRA_PAD
    base = Image.new("RGBA", (bw + 2 * p, bh + 2 * p), (0, 0, 0, 0))
    sh = Image.new("L", base.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((p, p + SOMBRA_DESCE, p + bw, p + bh + SOMBRA_DESCE), radius=r, fill=SOMBRA_ALFA)
    sh = sh.filter(ImageFilter.GaussianBlur(SOMBRA_BLUR))
    base.putalpha(sh)
    base.alpha_composite(im, (p, p))
    return base, p


def imagem_pronta(src, cam, destino):
    im, sobra = quadro_imagem(_conteudo(src, cam), cam)
    im.save(destino)
    return im.width, im.height, sobra


def saida_com_alfa(vf=None, grafo=None):
    """o fim do comando do ffmpeg de todo vídeo com transparência que vai pro CapCut (o recorte dela, a foto com zoom):
    ProRes 4444 com a cor PRÉ-MULTIPLICADA pelo alfa, que é como o CapCut junta as camadas. Com a cor reta, a borda
    meio transparente do recorte guardava a cor da parede e o CapCut somava de novo o fundo: um contorno claro em volta
    dela que o vídeo não tem (2026-12-04, conferido abrindo no CapCut; na borda, 215 contra 162 do vídeo)."""
    pre = ["-filter_complex", grafo + ",premultiply=inplace=1[o]", "-map", "[o]"] if grafo else \
        ["-vf", (vf + "," if vf else "") + "premultiply=inplace=1"]
    return pre + ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"]


def imagem_com_zoom(src, cam, dur, destino):
    """foto com zoom lento: vídeo com transparência (.mov) com o zoom dentro do quadro, como no Studio."""
    cont = _conteudo(src, cam)
    zl = float(cam["zoom_lento"])
    n = max(2, round(dur * FPS))
    primeiro, sobra = quadro_imagem(cont, cam, 1.0)
    w, h = primeiro.width + primeiro.width % 2, primeiro.height + primeiro.height % 2
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}",
                          "-r", str(FPS), "-i", "-"] + saida_com_alfa() + [destino], stdin=subprocess.PIPE)
    for k in range(n):
        q, _ = quadro_imagem(cont, cam, 1 + (zl - 1) * k / (n - 1))
        if q.size != (w, h):
            c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            c.paste(q, (0, 0))
            q = c
        p.stdin.write(q.tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("não consegui fazer o vídeo da foto com zoom")
    return w, h, sobra


def video_pronto(src, cam, de, dur, destino, com_som=False):
    """vídeo à frente recortado e no tamanho da caixa, só o pedaço usado; repete se for mais curto que o trecho
    (o Studio faz o mesmo: -stream_loop)."""
    u0, v0, u1, v1 = cam["corte"]
    bx, by, bw, bh = cam["caixa"]
    vf = f"crop=iw*{u1 - u0:.5f}:ih*{v1 - v0:.5f}:iw*{u0:.5f}:ih*{v0:.5f},scale={bw}:{bh},setsar=1"
    if cam.get("degrade"):   # vídeo em degradê (Topo mesclado / Tela dividida): .mov com transparência, a mesma máscara
        mk = destino + ".mascara.png"
        mascara_do_degrade(cam, bw, bh).save(mk)
        try:
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-stream_loop", "-1", "-ss", f"{de:.3f}", "-t", f"{dur:.3f}",
                            "-i", src, "-loop", "1", "-t", f"{dur:.3f}", "-i", mk]
                           + saida_com_alfa(grafo=f"[0:v]{vf},format=rgba[v];[1:v]format=gray,scale={bw}:{bh}[k];[v][k]alphamerge")
                           + (["-map", "0:a:0?", "-c:a", "aac", "-b:a", "192k"] if com_som else ["-an"]) + ["-t", f"{dur:.3f}", destino], check=True)
        finally:
            os.remove(mk)
        return
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-stream_loop", "-1", "-ss", f"{de:.3f}", "-t", f"{dur:.3f}",
                    "-i", src, "-vf", vf] + (["-c:a", "aac", "-b:a", "192k"] if com_som else ["-an"])
                   + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", destino], check=True)


def fonte_do_recorte(pd, sub, cam, de):
    """o arquivo do recorte dela daquele trecho e onde ele começa: o mesmo que a montagem usou (layouts.json -> recorte ->
    fonte, fonte_de: o recorte só do momento em cache/recortes, ou o do vídeo inteiro); sem a marca, o do vídeo
    inteiro no tempo do trecho. (None, 0) se o arquivo não está no computador."""
    if cam.get("fonte"):
        f = os.path.join(pd, cam["fonte"])
        return (f, float(cam.get("fonte_de") or 0)) if os.path.exists(f) else (None, 0)
    return (sub, de) if os.path.exists(sub) else (None, 0)


def recorte_pronto(sub, cam, de, dur, destino):
    """o recorte dela (tela verde) daquele trecho, no tamanho e no corte do Studio, com transparência (.mov). `sub` e
    `de`: o arquivo do recorte e onde o trecho começa nele (fonte_do_recorte)."""
    sw, sh = round(W * cam["escala"] / 2) * 2, round(H * cam["escala"] / 2) * 2
    vf = f"format=rgba,scale={sw}:{sh}" + (f",crop={sw}:{round(sh * cam['alto'] / 2) * 2}:0:0" if cam.get("alto", 1) < 0.999 else "")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-c:v", "libvpx-vp9", "-ss", f"{de:.3f}", "-t", f"{dur:.3f}",
                    "-i", sub, "-an"] + saida_com_alfa(vf) + [destino], check=True)
    return sw, round(sh * cam.get("alto", 1) / 2) * 2


# ---------------------------------------------------------------- montagem do projeto
class Projeto_CapCut:
    def __init__(self, modelo, nome, pasta_final):
        self.M = modelo
        self.nome = nome
        self.pasta = pasta_final                 # onde a pasta do projeto vai ficar (dentro da pasta do CapCut)
        self.d = copy.deepcopy(modelo["esqueleto"])
        self.d["id"] = novo_id()
        self.d["name"] = ""
        self.d["canvas_config"] = {"ratio": "9:16", "width": W, "height": H, "background": None}
        self.d["fps"] = float(FPS)
        self.trilhas = {}

    def material(self, chave, valor):
        self.d["materials"].setdefault(chave, []).append(valor)

    def extras(self, tipo, **muda):
        """cópias novas dos materiais de apoio do segmento (velocidade, tela, sumiço do som…); muda = {tipo: {campo: valor}}."""
        refs = []
        for k, v in self.M[tipo]["extras"].items():
            x = copy.deepcopy(v)
            x["id"] = novo_id()
            if k == "speeds":
                x["speed"] = 1.0
            if k == "audio_fades":
                x.update({"fade_in_duration": 0, "fade_out_duration": 0})
            x.update(muda.get(k, {}))
            self.material(k, x)
            refs.append(x["id"])
        return refs

    def trilha(self, nome, tipo, modelo):
        if nome not in self.trilhas:
            t = copy.deepcopy(self.M[modelo]["track"])
            t.update({"id": novo_id(), "type": tipo, "segments": [], "name": "", "is_default_name": True,
                      "flag": 0 if nome == "principal" else (1 if tipo == "text" else (2 if tipo == "video" else 0))})
            self.trilhas[nome] = t
        return self.trilhas[nome]

    def segmento(self, modelo, mat_id, de, dur, fonte_de=0.0, refs=(), **campos):
        s = copy.deepcopy(self.M[modelo]["segment"])
        s.update({"id": novo_id(), "material_id": mat_id, "extra_material_refs": list(refs),
                  "target_timerange": {"start": us(de), "duration": us(dur)},
                  "source_timerange": {"start": us(fonte_de), "duration": us(dur)} if modelo != "texto" else None,
                  "common_keyframes": [], "keyframe_refs": [], "speed": 1.0})
        if "render_timerange" in s:
            s["render_timerange"] = {"start": 0, "duration": 0}
        s.update(campos)
        return s

    def video(self, caminho, tipo, mw, mh, dur_total):
        m = copy.deepcopy(self.M["foto" if tipo == "photo" else "video"]["material"])
        m.update({"id": novo_id(), "path": caminho, "material_name": os.path.basename(caminho), "type": tipo,
                  "width": mw, "height": mh, "duration": 10800000000 if tipo == "photo" else us(dur_total),
                  "local_material_id": "", "media_path": "",
                  # mídia LOCAL: sem estes campos zerados o CapCut troca a foto por uma imagem da biblioteca online dele
                  # (aconteceu no C0290: as 15 fotos viraram a mesma imagem preta da nuvem)
                  "material_id": "", "category_id": "", "category_name": "local", "source": 0, "unique_id": "",
                  "has_audio": tipo != "photo"})
        m["crop"] = {"upper_left_x": 0.0, "upper_left_y": 0.0, "upper_right_x": 1.0, "upper_right_y": 0.0,
                     "lower_left_x": 0.0, "lower_left_y": 1.0, "lower_right_x": 1.0, "lower_right_y": 1.0}
        self.material("videos", m)
        return m["id"]

    def audio(self, caminho, dur_total):
        m = copy.deepcopy(self.M["audio"]["material"])
        m.update({"id": novo_id(), "path": caminho, "name": os.path.basename(caminho), "type": "music",
                  "duration": us(dur_total), "local_material_id": "", "music_id": "", "category_name": "local",
                  "category_id": "", "material_id": "", "source_platform": 0 if isinstance(m.get("source_platform"), int) else ""})
        self.material("audios", m)
        return m["id"]

    def chave(self, prop, pontos):
        k = copy.deepcopy(self.M["keyframe"])
        k["id"] = novo_id()
        k["property_type"] = prop
        modelo = k["keyframe_list"][0]
        k["keyframe_list"] = []
        for t, v in pontos:
            p = copy.deepcopy(modelo)
            p.update({"id": novo_id(), "time_offset": us(t), "values": [v], "curveType": "Line",
                      "left_control": {"x": 0.0, "y": 0.0}, "right_control": {"x": 0.0, "y": 0.0}})
            k["keyframe_list"].append(p)
        return k

    def texto(self, linhas, fonte, de, dur, cx, cy, entrelinha=0.02, fundo=None, raio_px=0, espaco=0.0):
        """linhas = [[(palavra, tamanho_px, cor_hex), ...], ...] -> um texto do CapCut com cada palavra no tamanho e na cor
        dela. fundo = cor do fundo da etiqueta (como no Studio). espaco = o espaço entre as letras, em fração do tamanho
        (em): a MESMA unidade do vídeo (medido no CapCut, 2026-12-05: 0 / -0,05 / -0,1 deram 459,7 / 432,0 / 404,3 px
        de largura pra "mudam" a 130 px, 26 px a cada 0,05 nos 4 vãos)."""
        txt, estilos = "", []
        for li, ln in enumerate(linhas):
            for wi, (pal, px, cor) in enumerate(ln):
                ini = len(txt.encode("utf-16-le")) // 2    # o espaço antes entra na palavra: sem estilo, ele saía enorme
                if wi:
                    txt += " "
                txt += pal
                fim = len(txt.encode("utf-16-le")) // 2
                estilos.append({"fill": {"alpha": 1.0, "content": {"render_type": "solid", "solid": {"alpha": 1.0, "color": hexrgb(cor)}}},
                                "font": {"id": "", "path": fonte}, "range": [ini, fim], "size": round(px / CAPCUT_PX, 2)})
            if li < len(linhas) - 1:
                txt += "\n"     # a quebra fica SEM estilo: a entrelinha medida no CapCut (LINHA_A/LINHA_B) depende disso
        m = copy.deepcopy(self.M["texto"]["material"])
        maior = max(px for ln in linhas for _, px, _ in ln)
        m.update({"id": novo_id(), "type": "text", "content": json.dumps({"styles": estilos, "text": txt}, ensure_ascii=False),
                  "base_content": "", "font_path": fonte, "font_size": round(maior / CAPCUT_PX, 2), "alignment": 1,
                  "text_color": "#FFFFFF", "words": {"start_time": [], "end_time": [], "text": []}, "fonts": [],
                  "line_spacing": entrelinha, "letter_spacing": round(float(espaco or 0.0), 4), "name": "", "recognize_type": 0, "check_flag": 7,
                  "line_max_width": 0.95, "has_shadow": False})
        if fundo:     # etiqueta: o fundo colorido do Studio (cor de destaque), com os cantos do padrão
            m.update({"background_color": fundo if fundo.startswith("#") else "#000000", "background_alpha": 1.0,
                      "background_style": 1, "background_round_radius": round(min(1.0, raio_px / max(maior, 1)), 3),
                      "background_width": 0.14, "background_height": 0.14,
                      "check_flag": 7 | 16})      # 16 = fundo ligado (sem isso o CapCut não desenha o fundo)
        self.material("texts", m)
        x, y = posicao(cx, cy)
        s = self.segmento("texto", m["id"], de, dur, refs=self.extras("texto"),
                          clip={"alpha": 1.0, "flip": {"horizontal": False, "vertical": False}, "rotation": 0.0,
                                "scale": {"x": 1.0, "y": 1.0}, "transform": {"x": x, "y": y}})
        s["render_index"] = 14000 + len(self.d["materials"]["texts"])
        return s

    def gravar(self, pasta_saida, duracao, capa=None):
        ordem = ["principal"] + sorted(k for k in self.trilhas if k.startswith("v")) + \
                sorted(k for k in self.trilhas if k.startswith("t")) + sorted(k for k in self.trilhas if k.startswith("a"))
        self.d["tracks"] = []
        for k in ordem:
            if k not in self.trilhas:
                continue
            t = self.trilhas[k]
            t["segments"].sort(key=lambda s: s["target_timerange"]["start"])
            for s in t["segments"]:
                s["track_render_index"] = len(self.d["tracks"])
                if t["type"] == "video":
                    s["render_index"] = len(self.d["tracks"])
            self.d["tracks"].append(t)
        self.d["duration"] = us(duracao)
        agora = int(time.time() * US)
        self.d["create_time"] = self.d["update_time"] = int(time.time())
        tl = self.d["id"]          # a linha do tempo principal tem o MESMO código do projeto (sem isso o CapCut não abre)
        os.makedirs(os.path.join(pasta_saida, "Timelines", tl), exist_ok=True)
        js = json.dumps(self.d, ensure_ascii=False)
        for f in (os.path.join(pasta_saida, "draft_info.json"), os.path.join(pasta_saida, "Timelines", tl, "draft_info.json")):
            open(f, "w", encoding="utf-8").write(js)
        json.dump({"config": {"color_space": -1, "hdr_vivid": False, "mixed_track_mode_on": False,
                              "render_index_track_mode_on": False, "use_float_render": False},
                   "create_time": agora, "id": novo_id(), "main_timeline_id": tl,
                   "timelines": [{"create_time": agora, "id": tl, "is_marked_delete": False, "name": "Timeline 01",
                                  "update_time": agora}], "update_time": agora, "version": 0},
                  open(os.path.join(pasta_saida, "Timelines", "project.json"), "w", encoding="utf-8"))
        json.dump({"dockItems": [{"dockIndex": 0, "ratio": 1, "timelineIds": [tl], "timelineNames": ["Timeline 01"]}],
                   "layoutOrientation": 1}, open(os.path.join(pasta_saida, "timeline_layout.json"), "w", encoding="utf-8"))
        json.dump({"draft_materials": [], "draft_virtual_store": [{"type": t, "value": []} for t in (0, 1, 2)]},
                  open(os.path.join(pasta_saida, "draft_virtual_store.json"), "w", encoding="utf-8"))
        meta = copy.deepcopy(self.M["meta"])
        meta.update({"draft_id": novo_id(), "draft_name": self.nome, "draft_fold_path": self.pasta,
                     "draft_root_path": os.path.dirname(self.pasta), "draft_cover": "draft_cover.jpg",
                     "tm_draft_create": agora, "tm_draft_modified": agora, "tm_duration": us(duracao),
                     "draft_timeline_materials_size_": 0, "tm_draft_cloud_entry_id": -1, "tm_draft_cloud_space_id": -1,
                     "tm_draft_cloud_user_id": -1, "tm_draft_cloud_parent_entry_id": -1, "tm_draft_cloud_modified": 0,
                     "tm_draft_cloud_completed": "", "cloud_package_completed_time": ""})
        json.dump(meta, open(os.path.join(pasta_saida, "draft_meta_info.json"), "w", encoding="utf-8"), ensure_ascii=False)
        plat = "windows" if platform.system() == "Windows" else "mac"
        open(os.path.join(pasta_saida, "draft_settings"), "w", encoding="utf-8").write(
            f"[General]\ncloud_last_modify_platform={plat}\ndraft_create_time={int(time.time())}\n"
            f"draft_last_edit_time={int(time.time())}\nreal_edit_keys=0\nreal_edit_seconds=0\n")
        if capa and os.path.exists(capa):
            Image.open(capa).convert("RGB").resize((360, 640)).save(os.path.join(pasta_saida, "draft_cover.jpg"), quality=85)


def _tamanho(fs):
    return sum(os.path.getsize(f) for f in fs if os.path.exists(f))


def serve(P):
    """dá pra fazer o projeto do CapCut deste vídeo? Devolve None, ou a frase pra página."""
    try:
        E = P.edicao()
    except Exception:
        return "este vídeo ainda não tem a edição montada"
    if "trechos" in E or "legendas" in E:
        return None
    return "este vídeo ainda não tem a edição montada"


def marcar_painel(pd, **k):
    """grava o estado do projeto do CapCut no painel.json (o servidor e o próprio gerador): a página lê dali."""
    fp = os.path.join(pd, "painel.json")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import json_seguro   # sob a trava entre programas; arquivo que não abre NUNCA vira {} (até 2026-11-21 apagava o painel)
    with json_seguro.editar(fp) as d:
        d["capcut"] = dict(d.get("capcut") or {}, **k)


def gerar(pj, avisar=print):
    """monta o .zip e marca no painel que está pronto (vale também rodado fora do botão: a página reconhece quando o vídeo
    muda depois). Devolve (caminho do zip, avisos). Nunca junto com o "Salvar e refazer" do mesmo vídeo (trava.py)."""
    import trava
    P = Projeto(pj)
    nao = serve(P)
    if nao:
        raise RuntimeError(nao)
    with trava.segurar(P.dir, "capcut"):
        marcar_painel(P.dir, estado="gerando", desde=time.time(), erro=None, avisos=[], previsto=previsao(P.dir))
        try:
            z, avisos = _gerar(P, avisar)
        except Exception as e:
            marcar_painel(P.dir, estado="erro", erro=(str(e) if isinstance(e, RuntimeError) else f"erro inesperado ({type(e).__name__})")[-300:])
            raise
    marcar_painel(P.dir, estado="pronto", arquivo=os.path.relpath(z, P.dir).replace(os.sep, "/"),
                  quando=time.strftime("%d/%m %H:%M"), feito=time.time(), avisos=avisos, assinatura=assinatura(P.dir), erro=None)
    return z, avisos


def avisos_de_texto(P, E, TXJ):
    """o que dos textos não sai igual no CapCut vira aviso (entrega.md: "Tudo que não sai igual vira aviso"): o efeito
    negativo da legenda e da palavra em destaque (no CapCut a letra fica na cor normal), o movimento do texto escolhido
    nas Escolhas (as palavras entram na hora certa, mas paradas) e o título com a letra mais larga (o CapCut não alarga a
    letra). Os avisos que a rota antiga dava (capcut_antigo.py) e a rota única tinha perdido."""
    from config import mmss
    av = []
    for tx in (TXJ or {}).get("textos") or []:
        if tx.get("tipo") == "legenda" and tx.get("negativo"):
            av.append(f"{mmss(tx['de'])}: o efeito negativo da legenda não vai pro CapCut (ela ficou na cor normal)")
    if any((k or {}).get("efeito") == "negativo" for k in (E or {}).get("palavras_chave") or []):
        av.append("o efeito negativo da palavra em destaque não vai pro CapCut (ela ficou na cor de destaque)")
    mov = (getattr(P, "p", None) or {}).get("movimento")
    if mov in ("suave", "palavra", "maquina") and ((P.S or {}).get("legenda") or {}).get("entrada") != "seca":
        nome = {"suave": "Suave", "palavra": "Palavra por palavra", "maquina": "Máquina de escrever"}[mov]
        av.append(f"o movimento do texto ({nome}) não vai pro CapCut: as palavras entram na hora certa, mas paradas")
    from config import titulo_do_estilo
    if (E or {}).get("titulo") and (titulo_do_estilo(P.S) or {}).get("largura_fonte"):
        av.append(f"{mmss(E['titulo'].get('de', 0))}: no CapCut o título do começo sai com a letra na largura normal (no vídeo ela é mais larga)")
    return av


def _gerar(P, avisar):
    import restaurar
    avisos = []
    falta = restaurar.restaurar(P.dir, avisar=avisar)   # o vídeo cortado, o mapa do rosto, as imagens, o recorte
    if falta:
        raise RuntimeError("; ".join(falta))
    # os textos medidos com a fonte de cada peso num arquivo próprio só são feitos agora, no clique, a partir do vídeo
    # como ele está (Amanda, 2026-11-22); cada passo da montagem pula sozinho o que não mudou
    avisar("preparando os textos e as camadas pro CapCut…")
    restaurar.montar(P.dir, capcut=True)
    E = P.edicao()
    LJ, TJ = arquivos(P.dir)
    LAYJ = json.load(open(LJ, encoding="utf-8"))
    import config as _cf          # o nome de cada jeito nos avisos (o mesmo da aba Mídias), nunca o de outro jeito
    NOME_JEITO = {it["codigo"]: it.get("nome_simples") or it.get("nome") or it["codigo"]
                  for g in ("bases", "insercao") for it in _cf.layouts_de(P.S).get(g) or []}
    TXJ = json.load(open(TJ, encoding="utf-8"))
    ENTRADA_ANTES = fade_antes_da_fala(P.S)
    CFG_LEG = _cf.cfg_legenda(P.S, TXJ.get("fonte"))     # o espaço entre as letras de cada nível, o do vídeo
    M = json.load(open(os.path.join(AQUI, "capcut_modelo.json"), encoding="utf-8"))
    D = E["duracao"]
    titulo = nome_seguro(P.p.get("titulo") or os.path.basename(P.dir))
    nome = f"{titulo} (Studio)"
    assets = P.path("composicao", "assets")
    aroll = os.path.join(assets, LAYJ.get("video_base") or "aroll.mp4")   # com o fundo mesclado ou o texto atrás já junto
    if LAYJ.get("base") and not LAYJ.get("video_base"):     # o vídeo da montagem numa caixa (o quadro de cima do Caderno)
        aroll = base_na_caixa(P, LAYJ["base"])
    avisos += TXJ.get("avisos") or []          # o que a medida dos textos e a folha do caderno já sabem que não entra igual
    sub = P.path("cache", "subject.webm")

    # espaço: a cópia de trabalho + o .zip ficam no mesmo disco (~2× as mídias); com pouco espaço, parar antes de começar
    midias = [aroll] + [os.path.join(assets, c["arquivo"]) for c in [c for t in LAYJ["trechos"] for c in t.get("camadas") or []]
                        + [x["camada"] for x in (LAYJ.get("extras") or []) + (TXJ.get("extras") or [])] if c["tipo"] == "midia" and c["arquivo"] != "aroll"]
    preciso = 2 * _tamanho(set(midias)) + 300e6
    livre = shutil.disk_usage(P.dir).free
    if livre < preciso:
        raise RuntimeError(f"falta espaço no computador: preciso de uns {preciso / 1e9:.1f} GB livres e tem {livre / 1e9:.1f} GB")

    os.makedirs(P.path("cache"), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="capcut-", dir=P.path("cache"))    # no mesmo disco; sai sempre, mesmo com erro
    try:
        raiz = os.path.join(tmp, nome)
        med = os.path.join(raiz, "midias")
        os.makedirs(med)
        # endereço da mídia DENTRO da pasta do projeto: o CapCut troca a pasta do projeto por esta marcação fixa (visto no
        # projeto regravado pelo CapCut 9.7, 2026-11-12) — assim o .zip abre em qualquer computador
        no_capcut = lambda f: PASTA_DO_PROJETO + "/midias/" + f
        C = Projeto_CapCut(M, nome, os.path.join(pasta_capcut(), nome))
        AU = LAYJ.get("audio") or {}
        ganho = 10 ** ((AU.get("ganho_final_db") or 0) / 20)     # o volume final do vídeo entregue (igualado pelo padrão)
        mmss = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"

        # ---- o vídeo dela (com a voz) + as camadas de cada trecho
        shutil.copy2(aroll, os.path.join(med, "seu-video.mp4"))
        aw, ah = dims(aroll)
        vid_ar = C.video(no_capcut("seu-video.mp4"), "video", aw, ah, dur_midia(aroll))
        principal = C.trilha("principal", "video", "video")
        cores_feitas = {}
        n_fotos = n_vid = 0
        cont = {"foto": 0, "video": 0}

        def seg_midia(c, de, dur):
            """foto, print ou vídeo à frente: o arquivo pronto (recortado, cantos, sombra) e o segmento no lugar do Studio."""
            bx, by, bw, bh = c["caixa"]
            if c.get("animacao"):   # animações das mídias (2026-11-17): no CapCut a imagem fica parada no lugar final
                _av = f"{mmss(de)}: a animação das imagens desse momento ficou parada no CapCut (cada imagem no lugar final)"
                if _av not in avisos:
                    avisos.append(_av)
            arq = aroll if c["arquivo"] == "aroll" else os.path.join(assets, c["arquivo"])
            if not os.path.exists(arq):
                avisos.append(f"{mmss(de)}: a imagem {os.path.basename(arq)} não está no computador e ficou de fora")
                return None
            vol_mid = 0.0
            if c["video"]:
                cont["video"] += 1
                f = f"video-{cont['video']:02d}.{'mov' if c.get('degrade') else 'mp4'}"
                ini = de if c["arquivo"] == "aroll" else float(c.get("inicio") or 0)
                # "Com o som do vídeo" (2026-11-18): o clipe leva o som, no mesmo volume da mistura do vídeo
                _sm = next((x for x in AU.get("midias") or [] if x.get("arquivo") == c["arquivo"] and abs(x.get("de", -9) - de) < 0.1), None)
                vol_mid = round(10 ** (_sm["ganho_db"] / 20) * ganho, 4) if _sm else 0.0
                video_pronto(arq, c, ini, dur, os.path.join(med, f), com_som=bool(_sm))
                mid = C.video(no_capcut(f), "video", bw, bh, dur)
                larg, alt, sobra, modelo = bw, bh, 0, "video"
            elif c.get("zoom_lento"):
                cont["video"] += 1
                f = f"imagem-zoom-{cont['video']:02d}.mov"
                larg, alt, sobra = imagem_com_zoom(arq, c, dur, os.path.join(med, f))
                mid = C.video(no_capcut(f), "video", larg, alt, dur)
                modelo = "video"
            else:
                cont["foto"] += 1
                f = f"imagem-{cont['foto']:02d}.png"
                larg, alt, sobra = imagem_pronta(arq, c, os.path.join(med, f))
                mid = C.video(no_capcut(f), "photo", larg, alt, 0)
                modelo = "foto"
            esc = escala_para(larg, alt, larg)
            x, y = posicao(bx - sobra + larg / 2, by - sobra + alt / 2)
            s = C.segmento(modelo, mid, de, dur, refs=C.extras(modelo), volume=vol_mid if modelo == "video" and c["video"] else 0.0,
                           clip={"alpha": float(c.get("alpha", 1.0)), "flip": {"horizontal": False, "vertical": False},
                                 "rotation": float(c.get("inclinacao") or 0),
                                 "scale": {"x": esc, "y": esc}, "transform": {"x": x, "y": y}})
            en = c.get("entra")
            if en and isinstance(en, list):   # entrada animada (fotos em fila): aparece e sobe até o lugar
                st, ent, sobe = en
                y0 = posicao(0, by - sobra + alt / 2 + sobe)[1]
                al = float(c.get("alpha", 1.0))
                s["common_keyframes"] = [C.chave("KFTypeAlpha", [(0, 0.0), (st, 0.0), (st + ent, al)]),
                                         C.chave("KFTypePositionY", [(0, y0), (st, y0), (st + ent, y)])]
            return s
        for k, t in enumerate(LAYJ["trechos"]):
            de, ate = t["de"], (LAYJ["trechos"][k + 1]["de"] if k + 1 < len(LAYJ["trechos"]) else D)
            dur = max(ate - de, 1 / FPS)
            cams = t.get("camadas") or []
            pes = next((c for c in cams if c["tipo"] == "pessoa"), None)
            rec = next((c for c in cams if c["tipo"] == "recorte"), None)
            rec_arq, rec_de = fonte_do_recorte(P.dir, sub, rec, de) if rec else (None, 0)
            sem_recorte = rec is not None and not rec_arq
            if sem_recorte:   # tela verde sem o recorte: ela aparece inteira, nunca some do trecho
                avisos.append(f"{mmss(de)}: {NOME_JEITO.get(t.get('layout'), 'este momento')}: você ficou inteira no CapCut (o recorte não está no computador)")
            jan = pes["janela_ini"] if pes else [0, 0, 1]
            # ela deslizada (Tela dividida, Topo mesclado, Topo/Embaixo maior): o mesmo deslocamento da montagem
            # (layouts.json -> desliza_y, fração da altura, pra baixo positivo), em todo estilo (2026-12-04: no CapCut a
            # foto tapava o rosto dela porque o vídeo dela ficava no lugar de sempre)
            dy = desliza_no_clip(pes)
            z, x, y = janela_para_clip(jan)
            y = round(y + dy, 6)
            s = C.segmento("video", vid_ar, de, dur, fonte_de=de, refs=C.extras("video"),
                           clip={"alpha": 1.0 if (pes or sem_recorte) else 0.0, "flip": {"horizontal": False, "vertical": False},
                                 "rotation": 0.0, "scale": {"x": z, "y": z}, "transform": {"x": x, "y": y}},
                           volume=round(ganho, 4))
            if pes and pes["janela_fim"] != pes["janela_ini"]:     # zoom animado: tamanho e posição do começo ao fim
                z2, x2, y2 = janela_para_clip(pes["janela_fim"])
                y2 = round(y2 + dy, 6)
                # o tempo dos pontos é o do arquivo de origem (início do pedaço no vídeo dela + deslocamento)
                s["common_keyframes"] = [C.chave("KFTypeScaleX", [(de, z), (de + dur, z2)]),
                                         C.chave("KFTypePositionX", [(de, x), (de + dur, x2)]),
                                         C.chave("KFTypePositionY", [(de, y), (de + dur, y2)])]
            principal["segments"].append(s)
            camada = 0
            for c in cams:
                if c["tipo"] == "cor" and (pes or (eh_preto(c["cor"]) and not c.get("textura"))):
                    continue   # atrás dela não aparece; preto = o fundo do próprio CapCut (camada preta tapava o resto)
                if c["tipo"] == "cor":
                    cor = c["cor"]
                    if c.get("textura"):
                        avisos.append(f"{mmss(de)}: o fundo com textura virou fundo liso na cor {cor}")
                    if cor not in cores_feitas:
                        f = f"fundo-{re.sub(r'[^0-9a-zA-Z]', '', cor)}.png"
                        Image.new("RGB", (W, H), tuple(int(v * 255) for v in hexrgb(cor))).save(os.path.join(med, f))
                        cores_feitas[cor] = C.video(no_capcut(f), "photo", W, H, 0)
                    camada += 1
                    C.trilha(f"v{camada:02d}", "video", "foto")["segments"].append(
                        C.segmento("foto", cores_feitas[cor], de, dur, refs=C.extras("foto"),
                                   clip={"alpha": 1.0, "flip": {"horizontal": False, "vertical": False}, "rotation": 0.0,
                                         "scale": {"x": 1.0, "y": 1.0}, "transform": {"x": 0.0, "y": 0.0}}))
                elif c["tipo"] == "midia":
                    camada += 1
                    sm = seg_midia(c, de, dur)
                    if sm:
                        C.trilha(f"v{camada:02d}", "video", "foto")["segments"].append(sm)
                elif c["tipo"] == "recorte" and not sem_recorte:
                    camada += 1
                    n_vid += 1
                    f = f"voce-recortada-{n_vid:02d}.mov"
                    rw, rh = recorte_pronto(rec_arq, c, rec_de, dur, os.path.join(med, f))
                    mid = C.video(no_capcut(f), "video", rw, rh, dur)
                    x, y = posicao(c["x"] + rw / 2, c["y"] + rh / 2)
                    esc = escala_para(rw, rh, rw)
                    C.trilha(f"v{camada:02d}", "video", "video")["segments"].append(
                        C.segmento("video", mid, de, dur, refs=C.extras("video"), volume=0.0,
                                   clip={"alpha": 1.0, "flip": {"horizontal": False, "vertical": False},
                                         "rotation": float(c.get("inclinacao") or 0),
                                         "scale": {"x": esc, "y": esc}, "transform": {"x": x, "y": y}}))
            if pes and pes.get("pb"):
                avisos.append(f"{mmss(de)}: o preto e branco desse trecho não vai pro CapCut (é um filtro de lá)")

        # ---- camadas que não dependem dos trechos (colagem do título, caixa do topo, logo; as folhas do Caderno):
        # cada uma na primeira faixa livre, acima das camadas dos trechos
        livres = []
        for x in sorted((LAYJ.get("extras") or []) + (TXJ.get("extras") or []), key=lambda x: x["de"]):
            de, dur = x["de"], max(min(x["ate"], D) - x["de"], 1 / FPS)
            sm = seg_midia(x["camada"], de, dur)
            if not sm:
                continue
            i = faixa_livre(livres, de, de + dur)
            if i == len(livres):
                livres.append([])
            livres[i].append((de, de + dur))
            C.trilha(f"vx{i + 1:02d}", "video", "foto")["segments"].append(sm)

        # ---- textos (legenda, título do começo, etiquetas/nomes, palavra do final)
        fonte_arq = TXJ.get("fonte")
        fonte = ""
        if fonte_arq and os.path.exists(fonte_arq):
            fb = os.path.basename(fonte_arq)
            shutil.copy2(fonte_arq, os.path.join(med, fb))
            fonte = no_capcut(fb)
        else:
            avisos.append("a fonte do vídeo não está no computador: os textos ficaram com a fonte do CapCut")
        fnt = lambda px: LC.truetype(fonte_arq, px) if fonte else ImageFont.load_default()
        outras = {}
        faixas_t = []     # tempos ocupados em cada faixa de legenda (t01, t02…)

        def fonte_de(arq):
            """fonte própria do texto (o peso certo da fonte do vídeo, os cartões de frase da caixa do topo): copiada
            junto, como a do vídeo"""
            if not arq or arq == fonte_arq or not os.path.exists(arq):
                return fonte, fnt
            if arq not in outras:
                shutil.copy2(arq, os.path.join(med, os.path.basename(arq)))
                outras[arq] = (no_capcut(os.path.basename(arq)), lambda px, a=arq: LC.truetype(a, px))
            return outras[arq]
        avisos += avisos_de_texto(P, E, TXJ)
        for tx in TXJ["textos"]:
            dur = max(tx["ate"] - tx["de"], 0.05)
            if tx["tipo"] in ("legenda", "titulo"):
                fonte_tx, fnt_tx = fonte_de(tx.get("fonte"))
                if tx["tipo"] == "legenda" and any(p.get("t") is not None for p in tx["palavras"]):
                    # as palavras entram quando são faladas (legenda composta, palavra por palavra, entrada seca): cada
                    # palavra = um texto do CapCut, no lugar, no tamanho e na cor dela, do instante em que o vídeo mostra
                    # até o fim do bloco (2026-12-05, Amanda: "aparece o bloco todo junto, e não palavra a palavra")
                    # cada palavra com o tamanho, a largura e o meio dela no vídeo: o mesmo espaço entre as letras do nível
                    # dela (o do encaixe, config.cfg_legenda), centrada no meio da caixa dela e sentada na mesma linha de
                    # base (2026-12-05: "mudamtudo." no CapCut)
                    leg_txt = (E.get("legendas") or [[""]])[tx["n"]][0] \
                        if isinstance(tx.get("n"), int) and tx["n"] < len(E.get("legendas") or []) else ""
                    niv = niveis_das_palavras(leg_txt, tx["palavras"])
                    for wi, pw in enumerate(tx["palavras"]):
                        w0 = entrada_da_palavra(pw.get("t"), wi, tx["de"], tx["ate"], ENTRADA_ANTES)
                        esp_w = espacamento_do_nivel(CFG_LEG, niv[wi])
                        cy = pw["y"] + pw["h"] / 2
                        if pw.get("oy") is not None and fonte_tx:
                            # a linha de base do vídeo (topo do texto + subida no tamanho do vídeo); o CapCut centra a caixa
                            # da linha (subida + descida) no tamanho dele
                            sobe, desce = fnt_tx(pw["px"]).getmetrics()
                            cy = pw["oy"] + (sobe + desce) / 2
                        while len(faixas_t) <= wi:
                            faixas_t.append([])
                        i = wi if faixa_livre([faixas_t[wi]], w0, tx["ate"]) == 0 else \
                            wi + 1 + faixa_livre(faixas_t[wi + 1:], w0, tx["ate"])
                        while len(faixas_t) <= i:
                            faixas_t.append([])
                        faixas_t[i].append((w0, tx["ate"]))
                        C.trilha(f"t{i + 1:02d}", "text", "texto")["segments"].append(
                            C.texto([[(pw["txt"], pw["px"], pw["cor"])]], fonte_tx, w0, max(tx["ate"] - w0, 0.05),
                                    pw["x"] + pw["w"] / 2, cy, espaco=esp_w))
                    continue
                # bloco que entra inteiro: uma linha = um texto do CapCut, no lugar exato da linha no Studio (a entrelinha
                # do CapCut não é estável com linhas de tamanhos diferentes: as linhas caíam umas em cima das outras)
                # o mesmo espaço entre as letras do vídeo (o nível da maior palavra da linha; numa linha inteira o
                # CapCut tem um espaço só por texto)
                leg_txt = (E.get("legendas") or [[""]])[tx["n"]][0] \
                    if isinstance(tx.get("n"), int) and tx["n"] < len(E.get("legendas") or []) else ""
                niv_b = dict(zip(map(id, tx["palavras"]), niveis_das_palavras(leg_txt, tx["palavras"])))
                for li, ln in enumerate(linhas_do_bloco(tx["palavras"])):
                    x0 = min(p["x"] for p in ln); x1 = max(p["x"] + p["w"] for p in ln)
                    # o título (3 formas, e o subtítulo): o espaçamento dele; a legenda: o do nível da maior palavra
                    esp_l = tx.get("esp", 0) if tx["tipo"] == "titulo" else \
                        espacamento_do_nivel(CFG_LEG, niv_b[id(max(ln, key=lambda p: p["px"]))])
                    cy = sum(p["y"] + p["h"] / 2 for p in ln) / len(ln)
                    if ln[0].get("oy") is not None and fonte_tx:
                        # pela linha do texto, como o Studio desenha: o CapCut centra a caixa da linha (subida + descida)
                        sobe, desce = fnt_tx(max(p["px"] for p in ln)).getmetrics()
                        cy = min(p["oy"] for p in ln) + (sobe + desce) / 2
                    # faixa da linha: a de número li se estiver livre nesse tempo (título e legenda podem estar juntos)
                    while len(faixas_t) <= li:
                        faixas_t.append([])
                    i = li if faixa_livre([faixas_t[li]], tx["de"], tx["de"] + dur) == 0 else \
                        li + 1 + faixa_livre(faixas_t[li + 1:], tx["de"], tx["de"] + dur)
                    while len(faixas_t) <= i:
                        faixas_t.append([])
                    faixas_t[i].append((tx["de"], tx["de"] + dur))
                    C.trilha(f"t{i + 1:02d}", "text", "texto")["segments"].append(
                        C.texto([[(p["txt"], p["px"], p["cor"]) for p in ln]], fonte_tx, tx["de"], dur, (x0 + x1) / 2, cy,
                                espaco=esp_l))
            elif tx["tipo"] == "texto":
                # etiqueta/nome: no Studio o canto de cima à esquerda fica em (x%, y%), com 4 px em cima e 14 px dos lados de
                # folga quando tem fundo; no CapCut a posição é pelo meio
                fol_x, fol_y = (14, 4) if tx.get("fundo") else (0, 0)
                larg = LC.largura(tx["texto"], fnt(tx["px"]), tx["px"], 0, css=True) + 2 * fol_x
                alto = tx["px"] * 1.15 + 2 * fol_y
                C.trilha("t80", "text", "texto")["segments"].append(
                    C.texto([[(tx["texto"], tx["px"], tx["cor"])]], fonte, tx["de"], dur,
                            tx["x_pct"] / 100 * W + larg / 2, tx["y_pct"] / 100 * H + alto / 2,
                            fundo=tx.get("fundo"), raio_px=tx.get("raio_px", 0)))
            elif tx["tipo"] == "final":
                # final preto: um fundo preto por cima de tudo (as imagens e ela somem) e a palavra no meio
                if "preto-final.png" not in os.listdir(med):
                    Image.new("RGB", (W, H), (0, 0, 0)).save(os.path.join(med, "preto-final.png"))
                    C._preto_final = C.video(no_capcut("preto-final.png"), "photo", W, H, 0)
                C.trilha("vz9", "video", "foto")["segments"].append(
                    C.segmento("foto", C._preto_final, tx["de"], dur, refs=C.extras("foto"),
                               clip={"alpha": 1.0, "flip": {"horizontal": False, "vertical": False}, "rotation": 0.0,
                                     "scale": {"x": 1.0, "y": 1.0}, "transform": {"x": 0.0, "y": 0.0}}))
                C.trilha("t91", "text", "texto")["segments"].append(
                    C.texto([[(tx["texto"], tx["px"], tx["cor"])]], fonte, tx["de"], dur, W / 2, tx["y"]))

        # ---- música e efeitos sonoros (volume e sumiço suave como no Studio)
        if AU.get("musica"):
            mu = AU["musica"]
            src = os.path.join(RAIZ, mu["arquivo"])
            if os.path.exists(src):
                f = "musica" + os.path.splitext(src)[1]
                shutil.copy2(src, os.path.join(med, f))
                dm = dur_midia(src)
                mid = C.audio(no_capcut(f), dm)
                ini, t0 = float(mu.get("inicio_s") or 0), 0.0
                tr = C.trilha("a01", "audio", "audio")
                while t0 < D - 0.05 and dm - ini > 0.1:          # música mais curta que o vídeo: repete, como no Studio
                    pedaco = min(dm - ini, D - t0)
                    ultimo = t0 + pedaco >= D - 0.05
                    tr["segments"].append(C.segmento("audio", mid, t0, pedaco, fonte_de=ini, clip=None,
                                                     refs=C.extras("audio", audio_fades={"fade_out_duration":
                                                                   us(mu.get("fade_s") or 0) if ultimo else 0}),
                                                     volume=round(10 ** (mu["ganho_db"] / 20) * ganho, 4)))
                    t0 += pedaco
                    ini = 0.0
            else:
                avisos.append(f"a música {os.path.basename(src)} não está mais na biblioteca e ficou de fora")
        ocupadas = []     # faixas de efeitos: um som por vez em cada faixa; abre quantas precisar
        for ef in AU.get("efeitos") or []:
            src = os.path.join(RAIZ, ef["arquivo"])
            if not os.path.exists(src):
                avisos.append(f"{mmss(ef['inicio'])}: o efeito sonoro {os.path.basename(src)} não está mais na biblioteca")
                continue
            f = os.path.basename(src)
            if not os.path.exists(os.path.join(med, f)):
                shutil.copy2(src, os.path.join(med, f))
            dm = dur_midia(src)
            pula = float(ef.get("pula") or 0)
            dur = min(dm - pula, ef.get("max_s") or 99, D - ef["inicio"])
            if dur <= 0.02:
                continue
            i = faixa_livre(ocupadas, ef["inicio"], ef["inicio"] + dur)
            if i == len(ocupadas):
                ocupadas.append([])
            ocupadas[i].append((ef["inicio"], ef["inicio"] + dur))
            C.trilha(f"a{2 + i:02d}", "audio", "audio")["segments"].append(
                C.segmento("audio", C.audio(no_capcut(f), dm), ef["inicio"], dur, fonte_de=pula, clip=None,
                           refs=C.extras("audio", audio_fades={"fade_out_duration": us(ef.get("fade_s") or 0)}),
                           volume=round(10 ** (ef["ganho_db"] / 20) * ganho, 4)))
        for k in [k for k, t in C.trilhas.items() if not t["segments"]]:
            del C.trilhas[k]

        capa = P.path("entrega", "capa.jpg")
        C.gravar(raiz, D, capa if os.path.exists(capa) else None)
        os.makedirs(P.path("entrega"), exist_ok=True)
        saida = P.path("entrega", f"{titulo}-capcut.zip")
        for f in glob.glob(P.path("entrega", "*-capcut.zip")):    # o de antes (o título pode ter mudado): um .zip só por vídeo
            if f != saida:
                os.remove(f)
        parte = saida + ".parte"          # escreve ao lado e troca no fim: o download nunca pega um arquivo pela metade
        with zipfile.ZipFile(parte, "w", zipfile.ZIP_DEFLATED) as z:
            for d_, _, fs in os.walk(raiz):
                for f in fs:
                    c_ = os.path.join(d_, f)
                    z.write(c_, os.path.relpath(c_, tmp), compress_type=zipfile.ZIP_STORED
                            if f.lower().endswith((".mp4", ".mov", ".png", ".jpg", ".mp3", ".wav", ".m4a")) else zipfile.ZIP_DEFLATED)
        os.replace(parte, saida)
        try:      # efeitos dos quadros "Só você falando" (motor/efeitos_visuais.py): o CapCut não tem como fazer
            for _c in json.load(open(P.path("cache", "efeitos_visuais.json"), encoding="utf-8")):
                avisos.append(f"{int(_c['de'] // 60)}:{int(_c['de'] % 60):02d}: o efeito \"{_c['nome']}\" não vai pro CapCut")
        except (OSError, ValueError):
            pass
        if P.S.get("papel"):      # o papel amassadinho por cima de tudo (composição): o CapCut não tem
            avisos.append("o papel amassadinho por cima do vídeo não vai pro CapCut")
        return saida, avisos
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        for f in (P.path("entrega", f"{titulo}-capcut.zip.parte"),):
            if os.path.exists(f):
                os.remove(f)


if __name__ == "__main__":
    if "--previsao" in sys.argv:
        print(previsao(os.path.abspath(sys.argv[1])))
        sys.exit(0)
    try:
        z, av = gerar(sys.argv[1], avisar=lambda m: print(m, file=sys.stderr))
    except RuntimeError as e:          # o que a página mostra: em português, sem o texto técnico
        print(str(e), file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"erro inesperado ({type(e).__name__})", file=sys.stderr)
        sys.exit(1)
    print(json.dumps({"zip": z, "avisos": av}, ensure_ascii=False))
