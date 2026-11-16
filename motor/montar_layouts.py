"""Monta o vídeo de um padrão com LAYOUTS (ex.: amanda-dinamico): cada trecho de edicao.json usa um layout do
padrão, e o layout diz, em padrao.json -> layouts -> camadas, o que é desenhado e onde (nenhum valor visual aqui).

Tipos de camada (desenhadas em ordem):
  cor      fundo sólido ("cor"; "textura": grão leve)
  pessoa   o vídeo dela inteiro (A-roll); "pb" = preto e branco; "zoom" (+ "topo_cabeca" em %: onde o topo da cabeça fica)
  midia    um placeholder do trecho numa caixa (% da tela); "ajuste" cobrir | conter | largura ("altura_max" em %);
           "raio_pct" (% da largura da tela), "sombra", "moldura_pct" (moldura de celular), "inclinacao" (graus),
           "zoom_lento" (escala no fim do trecho), "opcional", "caixa_sozinho" (caixa quando só ela é usada),
           "sujeito_x" (foto de pessoa: o rosto dela vai pra essa fração da largura da caixa — achado pelo Apple Vision,
           ou "foco": [x, y] na mídia do edicao.json),
           "pode_cobrir_rosto" (o layout é feito pra cobrir a pessoa, ex.: L07; sem isso, cobrir o rosto gera aviso)
  recorte  ela recortada (cache/subject.webm, do hyperframes remove-background): escala que põe o topo da cabeça no
           topo da caixa e o corpo até a base; centro do rosto no centro da caixa; "lado" esquerda|direita espelha a caixa
           tela verde ("altura_pct", ex.: L20): sem caixa — ela inteira (topo da cabeça até a base do recorte) com essa
           altura da tela, numa das 9 posições "<topo|meio|base>-<esquerda|meio|direita>" ("posicao" do trecho ou da
           camada): topo = cabeça em "topo_cabeca_no_topo" %, meio = centrada, base = presa na base; esquerda/direita
           a "margem_lateral" % da borda. A mídia com "livre_do_recorte" e ajuste "conter" fica inteira no espaço livre
           do lado oposto a ela (sem espaço, centralizada); "cobrir" enche a tela, e o motor avisa se ela cobrir um rosto
Uma cópia só da pessoa por camada: tudo vira um vídeo único (composicao/assets/aroll_comp.mp4), sem <video> extra.

Também: zooms nas bases B1 (ritmo.zooms: 3 enquadramentos alternando nos cortes do A-roll a cada ~cada_s, o fechado
na frase de impacto = bloco de legenda com palavra grande, zoom animado em frase longa; sem ritmo.zooms, o jump cut antigo) e o áudio (música só com "confirmada": true + normalização em audio.lufs).

edicao.json:
  "duracao": D,
  "trechos": [{"de", "ate", "layout": "L01", "midias": {"midia_fundo": "img/x.jpg" | {"arquivo", "inicio", "ajuste"} | "aroll"},
  (print de notícia/site: {"arquivo": "img/print.png", "ajuste": "conter", "alinhar": "topo"} — inteiro, nunca cortado,
   no alto da caixa; a legenda do trecho vai pra baixo do print com "legenda_posicao")
               "lado": "direita", "legenda_centro": 70}],   (caminhos relativos a composicao/assets/)
  (tela verde: {"layout": "L20", "midias": {"midia_fundo": "img/x.jpg"}, "posicao": "base-direita"})
  "jump_cut": false (opcional, desliga a alternância), "musica": {"arquivo": "_audio/musicas/x.mp3", "confirmada": true,
  "abaixo_da_voz_db": 18, "inicio_s": 0}
Uso:    python motor/montar_layouts.py projetos/<video> [--rascunho]
        --rascunho: SÓ TESTE INTERNO do Claude (nunca mostrar à pessoa): sem cache/subject.webm o recorte vira o vídeo
                    dela reduzido, com o fundo — isso NÃO é nenhum layout do padrão
Saída:  composicao/assets/aroll_comp.mp4 + cache/layouts.json (trechos finais, rosto na tela, centro da legenda)
"""
import json, os, re, shutil, subprocess, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ, e_thumb_youtube, tela_segura

P = Projeto(sys.argv[1])
RASCUNHO = "--rascunho" in sys.argv
import legenda_divide as LD
LD.no_projeto(P)   # bloco simples nunca passa de legenda.palavras_max (Amanda, 2026-11-12)
S, E = P.S, P.edicao()
W, H, FPS = 1080, 1920, 30
D = E["duracao"]
AS = P.assets
AROLL, SUB = os.path.join(AS, "aroll.mp4"), P.path("cache/subject.webm")
TMP = P.path("cache/layouts")
shutil.rmtree(TMP, ignore_errors=True)
os.makedirs(TMP)
LAY = {it["codigo"]: it for g in ("bases", "insercao") for it in S["layouts"][g]}
RIT = S.get("ritmo", {})
AVISOS = []


import regras   # FORMATO_MAX, COBRE_ROSTO_MAX e as outras regras ficam em motor/regras.py (testadas pelo testar.py)


def aviso(msg):
    AVISOS.append(msg)
    print("⚠️ ", msg)


# ---------- rosto (enquadramento original do A-roll) ----------
_rf = next((P.path(f) for f in ("cache/rosto.json", "cache/rosto_rapido.json") if os.path.exists(P.path(f))), None)
FACE = json.load(open(_rf, encoding="utf-8"))["rostos"] if _rf else []


def rosto(a, b):
    """caixa mediana do rosto [x0, y0 (topo da cabeça), x1, y1 (queixo)] no trecho, em fração do quadro."""
    fs = [f[1:] for f in FACE if a - 0.2 <= f[0] <= b + 0.2]
    if not fs:
        fs = [min(FACE, key=lambda f: abs(f[0] - a))[1:]] if FACE else [[0.35, 0.22, 0.65, 0.45]]
    return [float(v) for v in np.median(np.array(fs), axis=0)]


# ---------- thumbnail do YouTube nunca é cortada (Amanda, 2026-11-11) ----------
# Thumbnail = a foto 16:9 de um vídeo do YouTube, com o título escrito: entra sempre inteira ("ajuste": "conter").
# No celular entrando na tela (camada com moldura_pct) ela não cabe sem cortar: o trecho passa pro layout de
# padrao.json -> thumbnail_youtube.layout (no amanda-dinamico, "Print ou vídeo à sua frente"), com os cantos do padrão.
# Reconhece pelo edicao.json ({"arquivo", "thumb_youtube": true}) ou pela opção escolhida no midias.json.
_TY = S.get("thumbnail_youtube") or {}
_ty_arqs = set()
if os.path.exists(P.path("midias.json")):
    for _l in json.load(open(P.path("midias.json"), encoding="utf-8")).get("lugares", []):
        for _o in _l.get("opcoes", []):
            if _o.get("arquivo") and e_thumb_youtube(_o):
                _ty_arqs.add("img/" + _o["arquivo"].removeprefix("img/"))
for t in E["trechos"]:
    for ph, v in list((t.get("midias") or {}).items()):
        arq = v if isinstance(v, str) else (v or {}).get("arquivo")
        if not ((isinstance(v, dict) and v.get("thumb_youtube")) or arq in _ty_arqs):
            continue
        v = dict(v) if isinstance(v, dict) else {"arquivo": v}
        v["ajuste"], v["thumb_youtube"] = "conter", True
        t["midias"][ph] = v
        cam = next((c for c in LAY.get(t["layout"], {}).get("camadas", []) if c.get("placeholder") == ph), {})
        dest = _TY.get("layout")
        if cam.get("moldura_pct") and dest in LAY and len(t["midias"]) == 1:
            ph2 = next(c["placeholder"] for c in LAY[dest]["camadas"] if c.get("tipo") == "midia")
            aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f}: thumbnail do YouTube não entra no celular ({t['layout']}) — vai inteira em {dest}")
            t["layout"], t["midias"] = dest, {ph2: v}


# ---------- trechos: completos de 0 a D, e jump cuts nas bases ----------
tre = sorted(E["trechos"], key=lambda t: t["de"])
cheio, t0 = [], 0.0
for t in tre:
    if t["layout"] not in LAY:
        sys.exit(f"layout {t['layout']} não existe no padrão {S['nome']}")
    if t["de"] > t0 + 0.02:
        aviso(f"trecho vazio {t0:.2f}-{t['de']:.2f}: entra B1")
        cheio.append({"de": t0, "ate": t["de"], "layout": "B1"})
    cheio.append(dict(t, de=max(t["de"], t0)))
    t0 = t["ate"]
if t0 < D - 0.02:
    cheio.append({"de": t0, "ate": D, "layout": "B1"})
cheio[-1]["ate"] = D

cortes = []
if os.path.exists(P.path("timeline.json")):
    tl = json.load(open(P.path("timeline.json"), encoding="utf-8"))
    acc = 0.0
    for a, b in tl["keep"][:-1]:
        acc += b - a
        cortes.append(acc / tl["speed"])
_wp = P.path("transcricao/aroll.words.json")
INICIOS = [w["s"] for w in json.load(open(_wp, encoding="utf-8"))] if os.path.exists(_wp) else []

ZM = RIT.get("zooms")          # 3 enquadramentos alternando nos cortes (ritmo.zooms); sem isso, o jump cut antigo
if ZM:
    JC = ZM.get("cada_s", 2.5)
    NIV = ZM.get("enquadramentos", [1.0, 1.1, 1.25])
    _ws = json.load(open(_wp, encoding="utf-8")) if os.path.exists(_wp) else []
    FORTES = sorted(_ws[i]["s"] for txt, i, j in E.get("legendas", []) if "|2" in txt) if _ws else []
    JZ = NIV[1]
else:
    JC, JZ = RIT.get("jump_cut_cada_s", 3.0), RIT.get("jump_cut_zoom")
trechos = []
for t in cheio:
    base_simples = t["layout"] == "B1" and not t.get("zoom")
    if not (JZ and E.get("jump_cut", True) and base_simples and t["ate"] - t["de"] > JC * (1.2 if ZM else 1.5)):
        trechos.append(t)
        continue
    pts, last = [], t["de"]
    while t["ate"] - last > JC * 1.5:
        alvo = last + JC
        janela = lambda xs: [x for x in xs if last + 0.6 * JC <= x <= min(last + 1.6 * JC, t["ate"] - 0.6 * JC)]
        cand = janela(cortes) or janela(INICIOS)
        if not cand:
            break
        last = min(cand, key=lambda x: abs(x - alvo))
        pts.append(last)
    if not ZM:
        for k, (a, b) in enumerate(zip([t["de"]] + pts, pts + [t["ate"]])):
            trechos.append(dict(t, de=a, ate=b, **({"zoom": JZ} if k % 2 else {})))
        continue
    ant = None
    AN = ZM.get("animado") or {}
    n_anim = 0
    for k, (a, b) in enumerate(zip([t["de"]] + pts, pts + [t["ate"]])):
        forte = ZM.get("fechado_na_frase_forte", True) and any(a - 0.05 <= x < b for x in FORTES)
        if forte and ant != NIV[2]:
            z = NIV[2]                                   # zoom in na frase de impacto
        else:
            z = NIV[0] if ant in (NIV[1], NIV[2]) else NIV[1]   # alterna normal/médio, nunca repete
        novo = dict(t, de=a, ate=b)
        if z != 1.0:
            novo["zoom"] = z
        if AN and b - a >= AN.get("frase_longa_s", 3.0) and z != NIV[2]:
            # zoom animado lento na frase longa, alternando zoom in e zoom out
            g = AN.get("ganho", 0.08)
            novo["zoom_anim"] = -g if AN.get("alterna") == "in_out" and n_anim % 2 else g
            n_anim += 1
        trechos.append(novo)
        ant = z

# zoom que ela escolheu no storyboard (edicao.json -> "zooms_forcados": [{"de", "ate", "corte": "sem|medio|forte",
# "animado": "sem|in|out"}]) vale por cima do automático, só nos cortes dela falando (B1) daquele trecho
FZ = E.get("zooms_forcados") or []
if FZ:
    _niv = (RIT.get("zooms") or {}).get("enquadramentos", [1.0, 1.1, 1.25])
    _g = ((RIT.get("zooms") or {}).get("animado") or {}).get("ganho", 0.08)
    _z = {"sem": 1.0, "medio": _niv[1] if len(_niv) > 2 else _niv[-1], "forte": _niv[-1]}
    for t in trechos:
        meio = (t["de"] + t["ate"]) / 2
        f = next((f for f in FZ if f["de"] - 0.01 <= meio < f["ate"] + 0.01), None)
        if not f or t["layout"] not in ("B1", "B3"):
            continue
        if t["layout"] == "B3":   # frase de impacto em que ela trocou o zoom: vira ela falando com o zoom dela
            t["layout"] = "B1"
            t.setdefault("zoom", _z["forte"])
        if f.get("corte") in _z:
            t.pop("zoom", None)
            if _z[f["corte"]] != 1.0:
                t["zoom"] = _z[f["corte"]]
        if f.get("animado") in ("sem", "in", "out"):
            t.pop("zoom_anim", None)
            if f["animado"] != "sem":
                t["zoom_anim"] = _g if f["animado"] == "in" else -_g

# quadros inteiros: cada trecho começa no quadro em que o anterior termina
for t in trechos:
    t["q0"], t["q1"] = round(t["de"] * FPS), round(t["ate"] * FPS)
trechos = [t for t in trechos if t["q1"] > t["q0"]]

# lugar da legenda (Amanda, 2026-11-12: legenda caía na frente do print ou na margem de baixo do celular): imagem à frente
# que fica abaixo do rosto nunca desce até a área da legenda — o motor reserva, acima da margem de baixo da área segura,
# a altura da maior legenda do trecho (bloco simples = 1 linha; composto = até 4 linhas em 3 tamanhos) e a imagem diminui
# pra caber acima dela. A legenda (gerar_layouts.py) fica nesse espaço, sem cobrir rosto nem imagem.
_TS = tela_segura(S)
_CAPS = S.get("legenda") or {}
_pq = _CAPS.get("tamanho_px", 62)
_rz = (_CAPS.get("composta") or {})
RES_SIMPLES = _pq * 1.4 / H
RES_COMPOSTA = _pq * (1 + _rz.get("razao_media", 1.45) + _rz.get("razao", 2.1)) * 1.1 / H
_wl = json.load(open(_wp, encoding="utf-8")) if os.path.exists(_wp) else []
for t in trechos:
    caps = [txt for txt, i, j in E.get("legendas", []) if _wl and _wl[i]["s"] < t["ate"] and _wl[min(j, len(_wl) - 1)]["e"] > t["de"]]
    if caps:
        r_ = RES_COMPOSTA if any("|" in c for c in caps) else RES_SIMPLES
        t["_lim_midia"] = round(_TS["seguro_base"] - _TS.get("folga_base_texto", 0) - r_ - _TS["folga_rosto"], 4)


# ---------- arquivos auxiliares (máscaras, sombras, moldura, textura) ----------
def png(nome, im):
    p = os.path.join(TMP, nome)
    if not os.path.exists(p):
        im.save(p)
    return p


def mascara(w, h, r):
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
    return png(f"mask_{w}x{h}_{r}.png", im)


def sombra(w, h, r):
    pad = 60
    a = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(a).rounded_rectangle([pad, pad + 14, pad + w, pad + h + 14], radius=r, fill=120)
    a = a.filter(ImageFilter.GaussianBlur(26))
    im = Image.new("RGBA", a.size, (0, 0, 0, 0))
    im.putalpha(a)
    return png(f"sombra_{w}x{h}_{r}.png", im), pad


def moldura(w, h, r, m):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=(18, 18, 18, 255))
    d.rounded_rectangle([m, m, w - 1 - m, h - 1 - m], radius=max(r - m, 0), fill=(0, 0, 0, 0))
    return png(f"moldura_{w}x{h}_{r}_{m}.png", im)


def textura(cor):
    rgb = np.array([int(cor[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    ruido = np.random.default_rng(7).normal(0, 6, (H, W, 1)).astype(np.float32)
    return png(f"textura_{cor[1:]}.png", Image.fromarray(np.clip(rgb + ruido, 0, 255).astype(np.uint8)))


VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv")


def dims(arq):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", arq], capture_output=True, text=True).stdout.strip().split(",")
    return int(o[0]), int(o[1])


par = lambda x: int(round(x / 2)) * 2


# ---------- um trecho -> um pedaço de vídeo ----------
def rosto_na_imagem(arq):
    """centro do maior rosto da foto (fração x, y), pra enquadrar a pessoa citada no lugar certo do layout.
    Mac: Apple Vision; sem Vision: None (fica o centro da foto, e o storyboard avisa)."""
    try:
        import Quartz, Vision
        from Foundation import NSURL
        req = Vision.VNDetectFaceRectanglesRequest.alloc().init()
        h = Vision.VNImageRequestHandler.alloc().initWithURL_options_(NSURL.fileURLWithPath_(os.path.abspath(arq)), None)
        h.performRequests_error_([req], None)
        rs = req.results() or []
        if not rs:
            return None
        b = max(rs, key=lambda r: r.boundingBox().size.width * r.boundingBox().size.height).boundingBox()
        return (b.origin.x + b.size.width / 2, 1 - (b.origin.y + b.size.height / 2))   # Vision conta y de baixo
    except Exception:
        return None


def fila(F, camadas, face, t):
    """mídias "em fila" (ex.: L15): retas, lado a lado, na zona livre ABAIXO do rosto (base) ou, se não couber, ACIMA da
    cabeça (topo) — nunca em cima do rosto. Até "por_linha" por linha; mais que isso vira 2 linhas."""
    ms = [c for c in camadas if c["tipo"] == "midia" and c["placeholder"] in F["placeholders"]
          and c["placeholder"] in (t.get("midias") or {})]          # lugar sem imagem fica vazio, nunca quebra a montagem
    if not ms:
        return camadas
    folga = F.get("folga_rosto", 3)
    queixo, topo_cab = face[3] * 100, face[1] * 100
    zonas = [(nome, F["zona_" + nome]) for nome in F.get("ordem", ["base", "topo"])]
    zona = None
    for nome, z in zonas:   # base: começa abaixo do queixo; topo: termina acima da cabeça (pelo nome, não pela altura)
        z = list(z)
        if nome == "topo":
            z[3] = min(z[3], topo_cab - folga)
        else:
            z[1] = max(z[1], queixo + folga)
            if t.get("_lim_midia"):
                z[3] = min(z[3], t["_lim_midia"] * 100)
        if z[3] - z[1] >= F.get("altura_min", 12):
            zona = z
            break
    if zona is None:
        aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}): não há espaço livre fora do rosto pras imagens")
        zona = list(zonas[0][1])
    # cada foto mantém o próprio formato (ninguém é cortado), todas na mesma altura; a fila fica centrada na zona
    def asp(c):
        src = t["midias"][c["placeholder"]]
        arq = os.path.join(AS, src if isinstance(src, str) else src["arquivo"])
        mw, mh = dims(arq)
        return mw / mh
    n = len(ms)
    por = F.get("por_linha", 3)
    grupos = [ms[:por], ms[por:]] if n > por else [ms]
    g = F.get("espaco", 2) / 100 * W
    zx, zy, zw, zh = zona[0] / 100 * W, zona[1] / 100 * H, (zona[2] - zona[0]) / 100 * W, (zona[3] - zona[1]) / 100 * H
    hl = (zh - g * (len(grupos) - 1)) / len(grupos)
    if n > 1 and F.get("altura_max_varias"):          # várias juntas: menores (decisão da Amanda: logos não tão grandes)
        hl = min(hl, F["altura_max_varias"] / 100 * H)
    caixas = {}
    y = zy
    for gr in grupos:
        a = [asp(c) for c in gr]
        h = min(hl, (zw - g * (len(gr) - 1)) / sum(a))
        x = zx + (zw - (sum(a) * h + g * (len(gr) - 1))) / 2
        for c, ak in zip(gr, a):
            caixas[id(c)] = [x / W * 100, y / H * 100, (x + ak * h) / W * 100, (y + h) / H * 100]
            x += ak * h + g
        y += h + g
    if n == 1:
        cx = list(caixas.values())[0]
        if regras.midia_minuscula([v / 100 for v in cx]):
            aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}): a imagem ficou minúscula embaixo do rosto — print alto vai na tela inteira")
    novas = []
    for c in camadas:
        if id(c) in caixas:
            c = dict(c, caixa=caixas[id(c)], ajuste="cobrir", raio_pct=F.get("raio_pct", 0), sombra=F.get("sombra", False))
            if n > 1 and F.get("animacao_varias"):
                c["_anim"] = (len(novas_anim := [x for x in novas if x.get("_anim") is not None]), F["animacao_varias"])
            c.pop("inclinacao", None)
        novas.append(c)
    return novas


_foco_cache = {}
def foco_midia(arq, inicio=0.0):
    """rosto principal da mídia (foto ou quadro do vídeo no ponto de entrada), pra cortar centrado nele — nunca meio rosto."""
    k = (arq, round(inicio, 1))
    if k not in _foco_cache:
        alvo = arq
        if arq.lower().endswith(VIDEO_EXT):
            alvo = os.path.join(P.path("cache/layouts"), f"foco_{abs(hash(k))}.jpg")
            os.makedirs(os.path.dirname(alvo), exist_ok=True)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{inicio + 0.3:.2f}", "-i", arq, "-frames:v", "1", alvo],
                           capture_output=True)
        _foco_cache[k] = rosto_na_imagem(alvo) if os.path.exists(alvo) else None
    return _foco_cache[k]


_silh_cache = {}
def silhueta(a, d, face, cabecas=None):
    """caixa dela no quadro do recorte [x0, y0, x1, y1] (fração), pelo canal alfa do subject.webm no meio do trecho.
    cabecas: corte da cintura/peito pra cima — a silhueta para em topo da cabeça + cabecas × altura do rosto (corpo
    inteiro no vídeo não aparece inteiro); enquadrada mais perto, para na base do quadro mesmo.
    Sem recorte (rascunho): estimada pelo rosto (o corpo ~3 rostos de largura, até a base do quadro)."""
    k = (round(a, 2), cabecas)
    if k not in _silh_cache:
        cx = None
        corte = face[1] + cabecas * (face[3] - face[1]) if cabecas else 1.0
        if os.path.exists(SUB) and not RASCUNHO:
            png_ = os.path.join(TMP, f"silh_{k[0]}.png")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-c:v", "libvpx-vp9", "-ss", f"{a + min(d / 2, 1.0):.3f}",
                            "-i", SUB, "-frames:v", "1", png_], capture_output=True)
            if os.path.exists(png_):
                al = np.array(Image.open(png_).convert("RGBA"))[:, :, 3] > 100
                h_, w_ = al.shape
                ys, xs = np.where(al)
                if len(xs):
                    topo = ys.min() / h_
                    corte = topo + cabecas * (face[3] - face[1]) if cabecas else 1.0
                    dentro = ys < corte * h_
                    ys, xs = ys[dentro], xs[dentro]
                if len(xs):
                    cx = [xs.min() / w_, ys.min() / h_, (xs.max() + 1) / w_, (ys.max() + 1) / h_]
        if cx is None:
            fw = face[2] - face[0]
            fcx = (face[0] + face[2]) / 2
            cx = [max(fcx - 1.5 * fw, 0), face[1], min(fcx + 1.5 * fw, 1), min(corte, 1.0)]
        _silh_cache[k] = cx
    return _silh_cache[k]


def tela_verde(c, t, face, a, d):
    """posição dela na tela verde: escala k (do quadro dela pra tela) e canto (ox, oy) do quadro escalado, mais a caixa
    dela na tela (fração). Altura = topo da cabeça até a base do recorte = altura_pct da tela."""
    pos = (t.get("posicao") or c.get("posicao") or "base-direita").split("-")
    vert, hor = (pos + ["meio"])[:2]
    sx0, sy0, sx1, sy1 = silhueta(a, d, face, c.get("corte_cabecas"))
    k_ = c["altura_pct"] / 100 / max(sy1 - sy0, 0.2)
    larg, alt = (sx1 - sx0) * k_ * W, (sy1 - sy0) * k_ * H
    mg = c.get("margem_lateral", 0) / 100 * W
    x_esq = {"esquerda": mg, "meio": (W - larg) / 2, "direita": W - mg - larg}.get(hor, (W - larg) / 2)
    y_top = {"topo": c.get("topo_cabeca_no_topo", 8) / 100 * H, "meio": (H - alt) / 2, "base": H - alt}.get(vert, H - alt)
    ox, oy = round(x_esq - sx0 * k_ * W), round(y_top - sy0 * k_ * H)
    caixa = [x_esq / W, y_top / H, (x_esq + larg) / W, (y_top + alt) / H]
    return k_, ox, oy, caixa, vert, sy1   # sy1: onde o recorte é cortado (fração do quadro dela)


def segmento(n, t):
    lay = LAY[t["layout"]]
    a, nq = t["q0"] / FPS, t["q1"] - t["q0"]
    d = nq / FPS + 0.1
    ent, fc = [], []
    face = rosto(a, a + nq / FPS)
    tela = {"rosto": None, "camadas": []}   # camadas = o que foi desenhado, em ordem (motor/capcut.py monta o projeto do CapCut)
    cam = tela["camadas"].append

    # cada entrada começa no tempo 0 (setpts=PTS-STARTPTS): sem isso, o vídeo dela chegava 1 quadro atrasado depois
    # do -ss e o 1º quadro do pedaço saía PRETO — um "piscar" preto em cada corte (apontado pela Amanda no c0286)
    def entrada(*args):
        ent.extend(args)
        return sum(1 for x in ent if x == "-i") - 1

    def sobrepor(cur, rotulo, x=0, y=0):
        novo = f"s{len(fc)}"
        fc.append(f"[{cur}][{rotulo}]overlay=x={x}:y={y}:eof_action=repeat[{novo}]")
        return novo

    fc.append(f"color=c=black:s={W}x{H}:r={FPS}:d={d:.3f}[s0]")
    cur = "s0"
    camadas = [c for c in lay["camadas"] if c["tipo"] != "midia" or c["placeholder"] in t.get("midias", {})
               or not c.get("opcional")]
    n_midias = sum(1 for c in camadas if c["tipo"] == "midia")
    if lay.get("fila"):
        camadas = fila(lay["fila"], camadas, face, t)
    tv_c = next((c for c in camadas if c["tipo"] == "recorte" and c.get("altura_pct")), None)
    TV = tela_verde(tv_c, t, face, a, nq / FPS) if tv_c else None   # onde ela fica, antes de desenhar a mídia
    if TV:
        tela["vert"] = TV[4]
    for k, c in enumerate(camadas):
        rot = f"c{k}"
        if c["tipo"] == "cor":
            if c.get("textura"):
                i = entrada("-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", textura(c["cor"]))
                fc.append(f"[{i}:v]format=rgba[{rot}]")
            else:
                fc.append(f"color=c={c['cor']}:s={W}x{H}:r={FPS}:d={d:.3f}[{rot}]")
            cur = sobrepor(cur, rot)
            cam({"tipo": "cor", "cor": c["cor"], "textura": bool(c.get("textura"))})
        elif c["tipo"] == "pessoa":
            z = t.get("zoom") or c.get("zoom") or 1.0
            fx, fy = (face[0] + face[2]) / 2, (face[1] + face[3]) / 2
            if c.get("rosto_x") is not None:   # o layout quer o rosto dela num lado (ex.: L08, celular à direita): amplia o mínimo pra caber
                rx = c["rosto_x"]
                # rosto à esquerda do centro (rx < fx): a janela encosta na direita -> z >= (1-rx)/(1-fx); à direita: z >= rx/fx
                z = max(z, (1 - rx) / max(1 - fx, 0.01) if rx < fx else rx / max(fx, 0.01))
            if c.get("topo_cabeca") and not t.get("zoom"):
                y0 = face[1] - c["topo_cabeca"] / 100 / z
            else:
                y0 = fy - fy / z             # zoom em volta do rosto: o rosto fica no mesmo lugar
            x0 = min(max(fx - (c.get("rosto_x", 0.5)) / z, 0), 1 - 1 / z)
            y0 = min(max(y0, 0), 1 - 1 / z)
            i = entrada("-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", AROLL)
            crop = f"crop=iw/{z}:ih/{z}:iw*{x0:.4f}:ih*{y0:.4f}," if z != 1 else ""
            anim = ""
            if t.get("zoom_anim"):        # zoom animado: cresce +ganho ao longo do trecho, com o rosto parado no lugar
                g = t["zoom_anim"]
                fxs, fys = (fx - x0) * z, (fy - y0) * z
                # g > 0: zoom in (1 -> 1+g); g < 0: zoom out (1+|g| -> 1)
                k = f"(1+{g}*t/{d:.3f})" if g > 0 else f"(1+{-g}*(1-t/{d:.3f}))"
                anim = (f",scale=w='{W}*{k}':h='{H}*{k}':eval=frame,"
                        f"crop={W}:{H}:'(iw-{W})*{fxs:.4f}':'(ih-{H})*{fys:.4f}'")
            fc.append(f"[{i}:v]setpts=PTS-STARTPTS,{crop}scale={W}:{H}{anim},setsar=1{',hue=s=0' if c.get('pb') else ''},fps={FPS}[{rot}]")
            cur = sobrepor(cur, rot)
            tela["rosto"] = [(face[0] - x0) * z, (face[1] - y0) * z, (face[2] - x0) * z, (face[3] - y0) * z]
            _g = t.get("zoom_anim") or 0
            _ja = [x0, y0, 1 / z]                            # janela do vídeo dela mostrada (fração): x, y, lado
            if _g:   # zoom animado: no fim, a janela fecha em volta do ponto parado (fxs, fys)
                _k = 1 + abs(_g)
                _jb = [x0 + (1 / z) * (1 - 1 / _k) * fxs, y0 + (1 / z) * (1 - 1 / _k) * fys, 1 / (z * _k)]
                if _g < 0:
                    _ja, _jb = _jb, _ja
            else:
                _jb = _ja
            cam({"tipo": "pessoa", "janela_ini": [round(v, 5) for v in _ja], "janela_fim": [round(v, 5) for v in _jb],
                 "pb": bool(c.get("pb"))})
        elif c["tipo"] == "midia":
            src = t.get("midias", {}).get(c["placeholder"])
            if src is None:
                aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}): falta a mídia '{c['placeholder']}'")
                continue
            src = {"arquivo": src} if isinstance(src, str) else src
            # lugar e tamanho que ela escolheu arrastando a imagem no Ajuste fino (edicao.json -> trechos[i].midias[ph].caixa,
            # em % da tela; Amanda 2026-11-12, fase 2): vale como ela pôs — o motor não move nem encolhe; a conferência
            # automática ainda acusa se cobrir o rosto ou a legenda
            dela = src.get("caixa")
            caixa = dela if dela else c.get("caixa_sozinho") if n_midias == 1 and c.get("caixa_sozinho") else c["caixa"]
            bx, by = round(caixa[0] * W / 100), round(caixa[1] * H / 100)
            bw, bh = par((caixa[2] - caixa[0]) * W / 100), par((caixa[3] - caixa[1]) * H / 100)
            # área segura do celular (config.AREA_SEGURA, regra do editor pra todo padrão; Amanda 2026-11-11): foto, print ou
            # vídeo à frente nunca passa das laterais seguras — sem aviso, o motor encaixa: diminui por igual (mantém o formato)
            # e centraliza na área. Tela inteira, três faixas e o celular entrando (moldura que sai pela borda) não entram nisso.
            # Mídia usa as laterais DELA (midia_esquerda/midia_direita, centradas na tela; Amanda 2026-11-12): pode passar um pouco
            # por baixo dos ícones da direita. A legenda nunca (gerar_layouts.py usa seguro_esquerda/seguro_direita).
            _tl = tela_segura(S)
            _sl, _sr = _tl["midia_esquerda"] * W, _tl["midia_direita"] * W
            if (caixa[2] - caixa[0]) < 95 and not c.get("moldura_pct") and not dela:
                bx, by, bw, bh = regras.encaixar_lateral(bx, by, bw, bh, _sl, _sr)
            if src["arquivo"] == "aroll":
                arq, mw, mh = AROLL, W, H
                i = entrada("-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", AROLL)
            else:
                arq = os.path.join(AS, src["arquivo"])
                if not os.path.exists(arq):
                    sys.exit(f"mídia não encontrada: {arq}")
                mw, mh = dims(arq)
                if arq.lower().endswith(VIDEO_EXT):
                    i = entrada("-stream_loop", "-1", "-ss", f"{src.get('inicio', 0)}", "-t", f"{d:.3f}", "-i", arq)
                else:
                    i = entrada("-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", arq)
            aj = src.get("ajuste") or c.get("ajuste", "cobrir")   # a mídia pode pedir o seu ajuste (print: "conter", inteiro)
            if aj == "conter" and c.get("livre_do_recorte") and TV:
                # tela verde com a mídia inteira: na faixa livre do lado oposto a ela (acima ou abaixo); sem espaço, centralizada
                cv = TV[3]
                TL0 = tela_segura(S)
                cima = (TL0.get("seguro_topo", 0.08) * H, cv[1] * H)
                baixo = (cv[3] * H, TL0["seguro_base"] * H)
                y0_, y1_ = max(cima, baixo, key=lambda z: z[1] - z[0])
                if y1_ - y0_ >= 0.2 * H:
                    bx, by, bw, bh = 0, round(y0_), W, par(y1_ - y0_)
                else:
                    bx, by, bw, bh = 0, 0, W, H
            if aj == "largura":
                bh = par(min(max(bw * mh / mw, bh), c.get("altura_max", 100) * H / 100))
                aj = "cobrir"
            # foto com formato muito diferente da caixa (Amanda, 2026-11-12: a foto larga do Kanye com o Rick Rubin num cartão
            # quase quadrado perdeu o Rubin e ficou "desenquadrada"): entra INTEIRA, a caixa toma o formato da foto.
            # Vale pra foto/print à frente (não tela inteira, não celular com moldura, não vídeo, não foto posicionada pelo
            # rosto); o limite é FORMATO_MAX (diferença de proporção que ainda pode ser cortada sem perder o assunto)
            if aj == "cobrir" and src["arquivo"] != "aroll" and not arq.lower().endswith(VIDEO_EXT) \
                    and (caixa[2] - caixa[0]) < 95 and not c.get("moldura_pct") and not c.get("sujeito_x"):
                if regras.foto_inteira(mw, mh, bw, bh):
                    aj = "conter"
            if aj == "conter":
                s = min(bw / mw, bh / mh)
                ow, oh = par(mw * s), par(mh * s)
                bx, by = bx + (bw - ow) // 2, by + ((bh - oh) // 2 if src.get("alinhar") != "topo" else 0)   # print: no alto, legenda embaixo
                rt0 = tela["rosto"]
                if rt0 and not dela and not c.get("pode_cobrir_rosto") and by < rt0[1] * H and by + oh > rt0[1] * H:
                    # o print do alto bateria no rosto: diminui pra caber entre o topo seguro e a cabeça (continua no alto)
                    fol = S.get("tela", {}).get("folga_rosto", 0.02) * H
                    topo = 0.04 * H
                    cabe = rt0[1] * H - fol - topo
                    if cabe >= 0.5 * oh:
                        f2 = min(1.0, cabe / oh)
                        cx = bx + ow / 2
                        ow, oh = par(ow * f2), par(oh * f2)
                        bx, by = int(cx - ow / 2), int(rt0[1] * H - fol - oh)
                bw, bh = ow, oh
                cadeia = f"scale={bw}:{bh}"
                _corte = [0, 0, 1, 1]
            elif c.get("sujeito_x") and src["arquivo"] != "aroll" and not arq.lower().endswith(VIDEO_EXT):
                # foto da pessoa citada: o rosto dela vai pra "sujeito_x" da caixa (L18: à direita, o lado esquerdo é da Amanda)
                fx, fy = src.get("foco") or rosto_na_imagem(arq) or (None, None)
                if fx is None:
                    aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}): não achei o rosto na foto; ela pode cobrir a pessoa")
                    fx, fy = 0.5, 0.4
                sx = c["sujeito_x"]
                s = max(bw / mw, bh / mh, sx * bw / max(fx * mw, 1), (1 - sx) * bw / max((1 - fx) * mw, 1))
                W2, H2 = par(mw * s), par(mh * s)
                x0 = int(min(max(fx * W2 - sx * bw, 0), W2 - bw))
                y0 = int(min(max(fy * H2 - 0.38 * bh, 0), H2 - bh))
                cadeia = f"scale={W2}:{H2},crop={bw}:{bh}:{x0}:{y0}"
                _corte = [x0 / W2, y0 / H2, (x0 + bw) / W2, (y0 + bh) / H2]
            else:
                # cobrir: o corte fica centrado no rosto da mídia (se tiver), senão no centro
                fo = src.get("foco") or (foco_midia(arq, src.get("inicio", 0)) if src["arquivo"] != "aroll" else None)
                if fo:
                    s = max(bw / mw, bh / mh)
                    W2, H2 = par(mw * s), par(mh * s)
                    x0 = int(min(max(fo[0] * W2 - bw / 2, 0), W2 - bw))
                    y0 = int(min(max(fo[1] * H2 - 0.4 * bh, 0), H2 - bh))
                    cadeia = f"scale={W2}:{H2},crop={bw}:{bh}:{x0}:{y0}"
                    _corte = [x0 / W2, y0 / H2, (x0 + bw) / W2, (y0 + bh) / H2]
                    if TV:   # tela verde: ela na frente de um rosto da mídia = aviso (trocar a posição dela)
                        rx_, ry_ = (bx + fo[0] * W2 - x0) / W, (by + fo[1] * H2 - y0) / H
                        cv = TV[3]
                        if cv[0] < rx_ < cv[2] and cv[1] < ry_ < cv[3]:
                            aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}): você está na frente do rosto da "
                                  f"pessoa na mídia — trocar a sua posição")
                else:
                    cadeia = f"scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh}"
                    _s = max(bw / mw, bh / mh)
                    _cw, _ch = bw / (mw * _s), bh / (mh * _s)
                    _corte = [(1 - _cw) / 2, (1 - _ch) / 2, (1 + _cw) / 2, (1 + _ch) / 2]
            if c.get("zoom_lento"):
                zl = c["zoom_lento"]
                cadeia += (f",scale=w='{bw}*(1+{zl - 1}*t/{d:.3f})':h='{bh}*(1+{zl - 1}*t/{d:.3f})':eval=frame,"
                           f"crop={bw}:{bh}:(iw-ow)/2:(ih-oh)/2")
            fc.append(f"[{i}:v]setpts=PTS-STARTPTS,{cadeia},setsar=1,fps={FPS},format=rgba[{rot}m]")
            rt = tela["rosto"]   # nada cobre o rosto (PLAYBOOK §0), salvo layout feito pra isso ("pode_cobrir_rosto")
            TL = tela_segura(S)
            if rt and not dela and not c.get("pode_cobrir_rosto") and not c.get("moldura_pct") and bx < rt[2] * W and bx + bw > rt[0] * W \
                    and by < rt[3] * H and by + bh > rt[1] * H:
                # a mídia cairia no rosto: sobe pra acima da cabeça ou desce pra baixo do queixo, se couber na tela
                fol = TL.get("folga_rosto", 0.02) * H
                acima, abaixo = int(rt[1] * H - fol - bh), int(rt[3] * H + fol)
                if acima >= 0.03 * H:
                    by = acima
                elif abaixo + bh <= TL["seguro_base"] * H:
                    by = abaixo
            inteira = (caixa[2] - caixa[0]) >= 95 and (caixa[3] - caixa[1]) >= 95
            lim = t.get("_lim_midia")
            # celular entrando (moldura) também (Amanda, 2026-11-12: com a margem de baixo no lugar certo, o celular do L08 ia
            # até 71% e a legenda caía em cima dele): diminui por igual e continua preso na borda por onde entra
            celular = bool(c.get("moldura_pct"))
            if lim and not dela and not inteira and (celular or (not rt or by >= rt[3] * H - 2)) and by + bh > lim * H:
                anc = "direita" if celular and caixa[2] >= 100 else "esquerda" if celular and caixa[0] <= 0 else "centro"
                nbx, nw, nh = regras.encolher_acima(bx, by, bw, bh, lim * H, anc)
                if nh != bh:
                    fc[-1] = fc[-1].replace(f",setsar=1,fps={FPS},format=rgba[{rot}m]", f",scale={nw}:{nh},setsar=1,fps={FPS},format=rgba[{rot}m]")
                    bx, bw, bh = nbx, nw, nh
                else:
                    # só anotação: se a legenda acabar mesmo em cima da imagem, a conferência (conferir_video.py) acusa
                    print(f"  (nota) trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}): pouco espaço entre o queixo e a legenda pra imagem")
            if not inteira:
                tela.setdefault("midias", []).append([round(bx / W, 4), round(by / H, 4), round((bx + bw) / W, 4), round((by + bh) / H, 4)])
            # cobre o rosto = tapa mais que COBRE_ROSTO_MAX do retângulo do rosto (encostar no cabelo/borda não conta)
            if rt and not c.get("pode_cobrir_rosto"):
                _fr = regras.fracao_rosto_coberta([bx, by, bx + bw, by + bh], [rt[0] * W, rt[1] * H, rt[2] * W, rt[3] * H])
                if _fr > regras.COBRE_ROSTO_MAX:
                    aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}): '{c['placeholder']}' cobre {_fr:.0%} do rosto")
            r = round(c.get("raio_pct", 0) * W / 100)
            m = round(c.get("moldura_pct", 0) * W / 100)
            cam({"tipo": "midia", "arquivo": src["arquivo"], "inicio": src.get("inicio", 0), "video": src["arquivo"] == "aroll"
                 or arq.lower().endswith(VIDEO_EXT), "caixa": [bx, by, bw, bh], "corte": [round(v, 5) for v in _corte],
                 "raio": r, "moldura": m, "sombra": bool(c.get("sombra")), "inclinacao": c.get("inclinacao", 0),
                 "zoom_lento": c.get("zoom_lento"),
                 # entrada animada (fotos em fila): começa em st, dura entrada_s, sobe de sobe_px até o lugar
                 "entra": [round(c["_anim"][0] * c["_anim"][1].get("intervalo_s", 0.18), 3), c["_anim"][1].get("entrada_s", 0.35),
                           c["_anim"][1].get("sobe_px", 30)] if c.get("_anim") else None})
            if m:   # celular: a mídia é a tela, dentro da moldura
                fc.append(f"[{rot}m]crop={bw - 2 * m}:{bh - 2 * m}[{rot}t]")
                mi = entrada("-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", mascara(bw - 2 * m, bh - 2 * m, max(r - m, 0)))
                fi = entrada("-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", moldura(bw, bh, r, m))
                fc.append(f"[{mi}:v]format=gray[{rot}k];[{rot}t][{rot}k]alphamerge[{rot}a];"
                          f"[{fi}:v]format=rgba[{rot}f];[{rot}f][{rot}a]overlay={m}:{m}[{rot}r]")
            elif r:
                mi = entrada("-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", mascara(bw, bh, r))
                fc.append(f"[{mi}:v]format=gray[{rot}k];[{rot}m][{rot}k]alphamerge[{rot}r]")
            else:
                fc.append(f"[{rot}m]null[{rot}r]")
            if c.get("sombra"):
                sp, pad = sombra(bw, bh, r)
                si = entrada("-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", sp)
                fc.append(f"[{si}:v]format=rgba[{rot}s]")
                cur = sobrepor(cur, f"{rot}s", bx - pad, by - pad)
            if c.get("inclinacao"):
                ang = c["inclinacao"] * np.pi / 180
                fc.append(f"[{rot}r]rotate={ang:.4f}:c=none:ow=rotw({ang:.4f}):oh=roth({ang:.4f})[{rot}]")
                rw = abs(bw * np.cos(ang)) + abs(bh * np.sin(ang))
                rh = abs(bw * np.sin(ang)) + abs(bh * np.cos(ang))
                cur = sobrepor(cur, rot, round(bx + bw / 2 - rw / 2), round(by + bh / 2 - rh / 2))
            elif c.get("_anim"):
                k_a, A = c["_anim"]
                st = k_a * A.get("intervalo_s", 0.18)
                fc.append(f"[{rot}r]fade=t=in:st={st:.2f}:d={A.get('entrada_s', 0.35)}:alpha=1[{rot}]")
                amp, per = A.get("flutua_px", 8), A.get("periodo_s", 2.4)
                ys = (f"'{by}+{A.get('sobe_px', 30)}*max(0\\,1-(t-{st:.2f})/{A.get('entrada_s', 0.35)})"
                      f"+{amp}*sin(2*PI*t/{per}+{k_a * 1.3:.2f})'")
                novo = f"s{len(fc)}"
                fc.append(f"[{cur}][{rot}]overlay=x={bx}:y={ys}:eof_action=repeat[{novo}]")
                cur = novo
            else:
                fc.append(f"[{rot}r]null[{rot}]")
                cur = sobrepor(cur, rot, bx, by)
        elif c["tipo"] == "recorte":
            if c.get("altura_pct") and TV:
                k_, ox, oy = TV[0], TV[1], TV[2]
            else:
                cx = list(c["caixa"])
                if t.get("lado", c.get("lado")) == "direita" and c.get("lado"):
                    cx = [100 - cx[2], cx[1], 100 - cx[0], cx[3]]
                bx0, by0, bx1, by1 = (v / 100 for v in cx)
                ht = face[1]
                k_ = min(max((by1 - by0) / max(1 - ht, 0.3), 0.25), 1.2)
                fcx = (face[0] + face[2]) / 2
                ox, oy = round(((bx0 + bx1) / 2 - k_ * fcx) * W), round((by0 - k_ * ht) * H)
            sw, sh = par(W * k_), par(H * k_)
            if os.path.exists(SUB) and not RASCUNHO:
                i = entrada("-c:v", "libvpx-vp9", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", SUB)
                cadeia = f"format=rgba,scale={sw}:{sh}"
            elif RASCUNHO:
                i = entrada("-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", AROLL)
                cadeia = f"scale={sw}:{sh},format=rgba,colorchannelmixer=aa=0.85"
            else:
                sys.exit("falta cache/subject.webm (recorte): rodar o hyperframes remove-background antes, ou --rascunho")
            if c.get("altura_pct") and TV and TV[5] < 0.999:   # tela verde: só da cintura/peito pra cima
                cadeia += f",crop={sw}:{par(sh * TV[5])}:0:0"
            if c.get("inclinacao"):
                ang = c["inclinacao"] * np.pi / 180
                cadeia += f",rotate={ang:.4f}:c=none"
            fc.append(f"[{i}:v]setpts=PTS-STARTPTS,{cadeia},fps={FPS}[{rot}]")
            cur = sobrepor(cur, rot, ox, oy)
            cam({"tipo": "recorte", "escala": round(k_, 5), "x": ox, "y": oy, "alto": round(TV[5], 4) if c.get("altura_pct") and TV else 1,
                 "inclinacao": c.get("inclinacao", 0)})
            tela["rosto"] = [(ox + k_ * face[0] * W) / W, (oy + k_ * face[1] * H) / H,
                             (ox + k_ * face[2] * W) / W, (oy + k_ * face[3] * H) / H]
    fc.append(f"[{cur}]format=yuv420p[v]")
    out = os.path.join(TMP, f"seg{n:03d}.mp4")
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + ent +
                       ["-filter_complex", ";".join(fc), "-map", "[v]", "-frames:v", str(nq), "-r", str(FPS),
                        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-an", out], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"erro no trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}):\n{r.stderr[-1500:]}")
    return out, tela


# só refaz os pedaços que mudaram (Amanda, 2026-11-10): cada pedaço pronto fica em cache/segmentos/<chave>.mp4, e a
# chave muda se mudar qualquer coisa que entra nele (trecho, layout do padrão, mídias, vídeo dela, recorte, este código)
import hashlib
SEGC = P.path("cache/segmentos")
os.makedirs(SEGC, exist_ok=True)
_mt = lambda f: round(os.path.getmtime(f), 3) if os.path.exists(f) else None
# a chave depende do CÓDIGO que monta os pedaços (segmento, fila, tela verde, regras), não da data do arquivo:
# mexer em outra parte do motor não refaz o vídeo inteiro (Amanda, 2026-11-12: a espera de 25 min era isso)
import inspect
_COD = hashlib.sha1("".join(inspect.getsource(f) for f in (segmento, fila, tela_verde, silhueta, foco_midia)).encode()
                    + open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "regras.py"), "rb").read()).hexdigest()[:12]
_BASE = {"codigo": _COD, "aroll": _mt(AROLL), "sub": _mt(SUB), "rosto": _mt(_rf) if _rf else None,
         # a área segura EFETIVA (a do editor, config.AREA_SEGURA, apertada pelo padrão): mudou uma margem, os pedaços são
         # refeitos (Amanda, 2026-11-12: a margem das fotos mudou e o cache devolveu os pedaços com a margem antiga)
         "rascunho": RASCUNHO, "tela": tela_segura(S), "ritmo": RIT}
def chave(t):
    arqs = []
    for v in (t.get("midias") or {}).values():
        a_ = v if isinstance(v, str) else (v or {}).get("arquivo")
        if a_ and a_ != "aroll":
            arqs.append((a_, _mt(os.path.join(AS, a_))))
    dados = {"t": {k: v for k, v in t.items() if k not in ("de", "ate")}, "lay": LAY[t["layout"]], "arqs": arqs, "base": _BASE}
    return hashlib.sha1(json.dumps(dados, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:20]
usadas, n_cache = set(), 0
def segmento_rapido(n, t):
    global n_cache
    k = chave(t)
    usadas.add(k)
    mp4, js = os.path.join(SEGC, k + ".mp4"), os.path.join(SEGC, k + ".json")
    if os.path.exists(mp4) and os.path.exists(js):
        d_ = json.load(open(js, encoding="utf-8"))
        for a_ in d_.get("avisos", []):
            aviso(a_)
        out = os.path.join(TMP, f"seg{n:03d}.mp4")
        shutil.copy(mp4, out)
        n_cache += 1
        return out, d_["tela"]
    antes = len(AVISOS)
    out, tela = segmento(n, t)
    shutil.copy(out, mp4)
    json.dump({"tela": tela, "avisos": AVISOS[antes:]}, open(js, "w", encoding="utf-8"), ensure_ascii=False)
    return out, tela


segs, info = [], []
for n, t in enumerate(trechos):
    out, tela = segmento_rapido(n, t)
    segs.append(out)
    lay = LAY[t["layout"]]
    info.append({"de": round(t["q0"] / FPS, 3), "ate": round(t["q1"] / FPS, 3), "layout": t["layout"], "chave": chave(t),
                 "zoom": t.get("zoom"), "zoom_anim": t.get("zoom_anim"), "rosto_tela": [round(v, 4) for v in tela["rosto"]] if tela["rosto"] else None, "midias_tela": tela.get("midias") or [],
                 "camadas": tela.get("camadas") or [],
                 "legenda_centro": t.get("legenda_centro", lay.get("legenda_centro_por_posicao", {}).get(tela.get("vert"))
                                         or lay.get("legenda_centro", 67)) / 100})
    print(f"  {t['de']:6.2f}-{t['ate']:6.2f} {t['layout']}{' zoom ' + str(t['zoom']) if t.get('zoom') else ''}{' animado' if t.get('zoom_anim') else ''}")


# ---------- áudio: voz + música (só confirmada) + volume final ----------
def lufs(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args + ["-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return float(m[-1]) if m else None


AU = S.get("audio", {})
MU = E.get("musica")
AUDIO_INFO = {"musica": None, "efeitos": []}   # pro projeto do CapCut (motor/capcut.py): cada som com o volume usado
aud = ["-i", AROLL]
if MU and not MU.get("confirmada"):
    aviso("música em edicao.json sem \"confirmada\": true — não entrou (PLAYBOOK §5: sempre confirmada com a Amanda)")
    MU = None
if MU:
    marq = os.path.join(RAIZ, MU["arquivo"])
    voz, mus = lufs(["-i", AROLL]), lufs(["-t", f"{D}", "-i", marq])
    abaixo = MU.get("abaixo_da_voz_db", AU.get("musica", {}).get("abaixo_da_voz_db", 18))
    ganho = (voz - abaixo) - mus if voz is not None and mus is not None else -abaixo
    fade = AU.get("musica", {}).get("fade_saida_s", 1.5)
    aud += ["-stream_loop", "-1", "-ss", f"{MU.get('inicio_s', 0)}", "-t", f"{D}", "-i", marq]
    af = (f"[1:a]volume={ganho:.2f}dB,afade=t=out:st={max(D - fade, 0):.3f}:d={fade}[m];"
          f"[0:a][m]amix=inputs=2:normalize=0:duration=first")
    print(f"música: {MU['arquivo']} ({ganho:+.1f} dB, ~{abaixo} dB abaixo da voz)")
    AUDIO_INFO["musica"] = {"arquivo": MU["arquivo"], "inicio_s": MU.get("inicio_s", 0), "ganho_db": round(ganho, 2), "fade_s": fade}
else:
    af = "[0:a]anull"
# efeitos sonoros (só com o opcional da aba Plano: edicao.json -> "efeitos_sonoros": true; motor/efeitos_sonoros.py)
import efeitos_sonoros
_wsx = json.load(open(_wp, encoding="utf-8")) if os.path.exists(_wp) else []
EF = efeitos_sonoros.planejar(E, S, info, _wsx, P)
if not EF and os.path.exists(P.path("cache/efeitos.json")):
    os.remove(P.path("cache/efeitos.json"))
if EF:
    voz = lufs(["-i", AROLL])
    base_lbl = "vz"
    af = af + f"[{base_lbl}]"
    partes, n0 = [], len([x for x in aud if x == "-i"])
    for k, ef in enumerate(EF):
        arq = os.path.join(RAIZ, ef["arquivo"])
        aud += ["-i", arq]
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", arq, "-af", "volumedetect", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        mx = re.findall(r"max_volume:\s+(-?[\d.]+) dB", r)
        pk = float(mx[-1]) if mx else -6.0
        ganho = ((voz if voz is not None else -20) + 10 - ef["db"]) - pk     # pico do som ~ (db) abaixo do pico da voz
        corte = f"atrim=start={ef['pula']}" + (f":duration={ef['max_s']}" if ef.get("max_s") else "") + ",asetpts=PTS-STARTPTS"
        fade = f",afade=t=out:st={max(ef['max_s'] - 0.3, 0)}:d=0.3" if ef.get("max_s") else ""
        ms = int(ef["inicio"] * 1000)
        AUDIO_INFO["efeitos"].append({"arquivo": ef["arquivo"], "inicio": ef["inicio"], "pula": ef["pula"],
                                      "max_s": ef.get("max_s"), "ganho_db": round(ganho, 2), "som": ef.get("som"),
                                      "fade_s": 0.3 if ef.get("max_s") else 0})
        partes.append(f"[{n0 + k}:a]aformat=sample_rates=48000:channel_layouts=stereo,{corte}{fade},volume={ganho:.2f}dB,adelay={ms}|{ms}[e{k}]")
    af = af + ";" + ";".join(partes) + f";[{base_lbl}]" + "".join(f"[e{k}]" for k in range(len(EF))) + \
         f"amix=inputs={len(EF) + 1}:normalize=0:duration=first"
    print(f"efeitos sonoros: {len(EF)} (" + ", ".join(f"{e['som']} {e['t']:.1f}s" for e in EF) + ")")
mix = os.path.join(TMP, "mix.wav")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + aud + ["-filter_complex", af + "[a]", "-map", "[a]",
                "-t", f"{D}", "-ar", "48000", mix], check=True)
norm = "anull"
if AU.get("lufs") is not None:   # mede o volume e aplica o ganho que falta + limitador de pico (-1,5 dBTP)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", mix, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    medido = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    AUDIO_INFO["ganho_final_db"] = round(AU["lufs"] - medido, 2)   # o mesmo ganho vai pro projeto do CapCut
    norm = f"volume={AU['lufs'] - medido:.2f}dB,alimiter=limit={10 ** (-1.5 / 20):.3f}:level=false:attack=2:release=60,aresample=48000"
audio = os.path.join(TMP, "audio.m4a")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mix, "-af", norm, "-c:a", "aac", "-b:a", "192k", audio], check=True)

lista = os.path.join(TMP, "lista.txt")
open(lista, "w", encoding="utf-8").write("".join(f"file '{s}'\n" for s in segs))
OUT = os.path.join(AS, "aroll_comp.mp4")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-i", audio,
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart", OUT], check=True)
json.dump({"trechos": info, "rascunho": RASCUNHO, "avisos": AVISOS, "audio": AUDIO_INFO}, open(P.path("cache/layouts.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
for s in segs:
    os.remove(s)
for f in os.listdir(SEGC):      # pedaços que não são mais usados saem (o cache não cresce à toa)
    if f.split(".")[0] not in usadas:
        os.remove(os.path.join(SEGC, f))
print(f"pedaços: {len(trechos) - n_cache} refeitos, {n_cache} reaproveitados")
print(f"gerado: {OUT} ({len(info)} trechos{', RASCUNHO: recorte sem tirar o fundo' if RASCUNHO else ''})")
