"""Monta o vídeo de TODO estilo em que ela aparece (2026-12-04: "todo estilo é montado pelo mesmo montador do estilo
Amanda"; o estilo só dá os valores): cada trecho de edicao.json usa um layout (jeito de mostrar), e o layout diz, em
padrao.json -> layouts -> camadas (ou nos universais, config.layouts_de), o que é desenhado e onde (nenhum valor visual
aqui). O plano é o mesmo em todo estilo (config.plano_unico, 2026-12-04).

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
Entrada: composicao/assets/aroll.mp4, ou o vídeo-base aroll_base.mp4 quando o compor_camadas.py juntou o fundo mesclado
        ou o texto atrás (com o deslocamento dela em cache/camadas.json)
Saída:  composicao/assets/aroll_comp.mp4 + cache/layouts.json (trechos finais, rosto na tela, centro da legenda)
"""
import json, os, re, shutil, subprocess, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import cartao_momento, BASES_FALANDO, Projeto, RAIZ, e_thumb_youtube, tela_segura, HYPERFRAMES_VERSION, hyperframes, layouts_de, jeitos_por_codigo

P = Projeto(sys.argv[1])
RASCUNHO = "--rascunho" in sys.argv
import legenda_divide as LD
LD.no_projeto(P)   # bloco simples nunca passa de legenda.palavras_max (Amanda, 2026-11-12)
S, E = P.S, P.edicao()
# sem legenda (2026-12-11): a montagem não reserva o lugar da legenda, e a imagem embaixo do rosto pode crescer ("Pode crescer")
E = __import__("config").textos_do_video(P, E)
W, H, FPS = 1080, 1920, 30
D = E["duracao"]
AS = P.assets
AROLL, SUB = os.path.join(AS, "aroll.mp4"), P.path("cache/subject.webm")
# o vídeo-base com o fundo mesclado ou o texto atrás (compor_camadas.py), quando o plano tem: a montagem parte dele
BASE = os.path.join(AS, "aroll_base.mp4")
if os.path.exists(BASE):
    AROLL = BASE
TMP = P.path("cache/layouts")
shutil.rmtree(TMP, ignore_errors=True)
os.makedirs(TMP)
LAY = jeitos_por_codigo(S)   # a lista única de jeitos
RIT = S.get("ritmo", {})
AVISOS = []


import regras   # FORMATO_MAX, COBRE_ROSTO_MAX e as outras regras ficam em motor/regras.py (testadas pelo testar.py)


def aviso(msg):
    AVISOS.append(msg)
    print("⚠️ ", msg)


# ---------- rosto (enquadramento original do A-roll) ----------
_rf = __import__("config").arquivo_do_rosto(P.dir)     # o mapa do rosto (o mesmo da aba Mídias e da prévia do celular)
FACE = json.load(open(_rf, encoding="utf-8"))["rostos"] if _rf else []


def zoom_no_momento(t):
    """o momento com foto aceita o zoom dela? Não nos jeitos em que ela desliza (Topo/Embaixo maior), nem nas animações
    de tela inteira ou com ela recortada (mural, três faixas, órbita)."""
    L_ = LAY.get(t["layout"], {})
    return not (L_.get("painel") or L_.get("mesclado")) and t.get("animacao") not in ("mural", "faixas", "orbita")


def rosto_zoom(face, t):
    """o rosto como fica na tela com o zoom do trecho (a mesma janela da camada "pessoa" do segmento); no zoom animado,
    o maior (fim do zoom in, começo do zoom out). Sem zoom, o próprio rosto. Usado pra pôr a foto e a legenda embaixo
    do queixo AMPLIADO (2026-11-17, zoom nos momentos com foto)."""
    z, g = t.get("zoom") or 1.0, abs(t.get("zoom_anim") or 0)
    if z <= 1.0 and not g:
        return face
    pc = next((c for c in LAY.get(t["layout"], {}).get("camadas", []) if c.get("tipo") == "pessoa"), {})
    fx, fy = (face[0] + face[2]) / 2, (face[1] + face[3]) / 2
    rx = pc.get("rosto_x", 0.5)
    if pc.get("rosto_x") is not None:
        z = max(z, (1 - rx) / max(1 - fx, 0.01) if rx < fx else rx / max(fx, 0.01))
    x0 = min(max(fx - rx / z, 0), 1 - 1 / z)
    y0 = min(max(fy - fy / z, 0), 1 - 1 / z)
    r = [(face[0] - x0) * z, (face[1] - y0) * z, (face[2] - x0) * z, (face[3] - y0) * z]
    if g:      # o zoom animado amplia em volta do rosto parado: o rosto cresce em volta do próprio centro
        cx, cy, k = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2, 1 + g
        r = [cx + (r[0] - cx) * k, cy + (r[1] - cy) * k, cx + (r[2] - cx) * k, cy + (r[3] - cy) * k]
    return r


def rosto(a, b):
    """caixa mediana do rosto [x0, y0 (topo da cabeça), x1, y1 (queixo)] no trecho, em fração do quadro."""
    return __import__("config").rosto_no_trecho(FACE, a, b) or [0.35, 0.22, 0.65, 0.45]     # a conta única


# ---------- thumbnail do YouTube nunca é cortada (Amanda, 2026-11-11) ----------
# Thumbnail = a foto 16:9 de um vídeo do YouTube, com o título escrito: entra sempre inteira ("ajuste": "conter").
# No celular entrando na tela (camada com moldura_pct) ela não cabe sem cortar: o trecho passa pro layout de
# config.JEITO_DA_THUMB_YOUTUBE (Embaixo), o mesmo em todo estilo, com os cantos do estilo.
# Reconhece pelo edicao.json ({"arquivo", "thumb_youtube": true}) ou pela opção escolhida no midias.json.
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
        dest = __import__("config").JEITO_DA_THUMB_YOUTUBE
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

# 3 enquadramentos alternando nos cortes: as regras únicas do config (2026-12-03, os mesmos números de antes, sem a frase
# forte), em todo estilo (2026-12-04)
ZM = __import__("config").zoom_regras(S)
if ZM:
    JC = ZM.get("cada_s", 2.5)
    NIV = ZM.get("enquadramentos", [1.0, 1.1, 1.25])
    _ws = json.load(open(_wp, encoding="utf-8")) if os.path.exists(_wp) else []
    FORTES = sorted(_ws[lg[1]]["s"] for lg in E.get("legendas", []) if "|2" in lg[0]) if _ws else []
    JZ = NIV[1]
else:          # sem ela na tela (Narrado, Caderno): sem zoom automático (o zoom é do editor, nunca um valor do estilo)
    JC, JZ = 2.5, None
# QUADROS UNIDOS no storyboard (Amanda, 2026-11-18; edicao.json -> "quadros_unidos": [{"de", "ate"}]): quadros vizinhos
# dela falando, sem mídia, viram UM corte — sem troca de zoom entre eles. Os trechos "só falando" dentro do mesmo
# tempo viram um, e o corte automático do zoom não cai dentro dele (regras.dentro_de_uniao).
import regras as _rgq     # a união em que entrou uma imagem depois não vale mais (regras.unioes_que_valem)
QU = [(u["de"], u["ate"]) for u in _rgq.unioes_que_valem(E.get("quadros_unidos"), E.get("trechos")) if u.get("ate", 0) > u.get("de", 0)]
if QU:
    import regras as _rg
    # o trecho do plano que passa da ponta da união é dividido ali, pra parte de dentro virar uma com as outras (2026-12-08:
    # a união de 0:14-0:19 do C0290 continuava em dois porque o trecho de 0:15 ia até 0:21)
    cheio = _rg.dividir_nas_unioes(cheio, QU)
    _cj = []
    for t in cheio:
        p = _cj[-1] if _cj else None
        if (p and p["layout"] == t["layout"] == "B1" and abs(p["ate"] - t["de"]) < 0.05 and not p.get("midias") and not t.get("midias")
                and _rg.dentro_de_uniao(p["de"], t["ate"], QU)):
            p["ate"] = t["ate"]
        else:
            _cj.append(dict(t))
    cheio = _cj
trechos = []
for t in cheio:
    base_simples = t["layout"] == "B1" and not t.get("zoom")   # o Cartão do estilo (CARD) fica sem o automático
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
    if QU:
        pts = [x for x in pts if not any(a + 0.02 < x < b - 0.02 for a, b in QU)]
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
# "animado": "sem|in|out"}]) vale por cima do automático, só nos cortes dela falando (B1) daquele trecho, no Cartão do
# estilo e nos cartões com foto que aceitam zoom (zoom_no_momento). Os que contam: config.zooms_dela (sem o plano
# automático antigo, de antes do zoom igual em todo estilo). O "zoom do estilo" de antes (edicao.json -> zoom.trechos)
# saiu no pente fino de 2026-12-05: nenhum vídeo usa.
from config import zooms_dela, niveis_zoom, ganho_zoom_animado
FZ = zooms_dela(E)
if FZ:
    _z, _g = dict(niveis_zoom(S)), ganho_zoom_animado(S)
    # o zoom dela vale exatamente no tempo do quadro dela: o pedaço do automático que ele corta no meio é dividido ali
    # (no estilo Amanda os quadros do storyboard são os próprios pedaços e nada muda; nos de cartões o quadro é o corte)
    _pts = sorted({round(x, 3) for f in FZ for x in (f["de"], f["ate"])})
    _div = []
    for t in trechos:
        ps = [x for x in _pts if t["de"] + 0.1 < x < t["ate"] - 0.1] if t["layout"] in ("B1", "B3", "CARD") else []
        _div += [dict(t, de=a, ate=b) for a, b in zip([t["de"]] + ps, ps + [t["ate"]])]
    trechos = _div
    for t in trechos:
        meio = (t["de"] + t["ate"]) / 2
        f = next((f for f in FZ if f["de"] - 0.01 <= meio < f["ate"] + 0.01), None)
        if not f:
            continue
        # momento com foto, em todo estilo (2026-12-04; Amanda, 2026-11-17: "também não tem para Foto ou vídeo abaixo de
        # você, inclua!"): o zoom dela vale onde ela aparece e o jeito aceita (a mesma conta da aba Storyboard,
        # storyboard.zoom_na_foto)
        if t["layout"] not in ("B1", "B3", "CARD") and (not t.get("midias") or not zoom_no_momento(t)
                                                        or not any(c.get("tipo") == "pessoa" for c in LAY[t["layout"]].get("camadas", []))):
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
RES_SIMPLES = __import__("config").altura_legenda_1linha(S)   # a conta única (config)
RES_COMPOSTA = _pq * (1 + _rz.get("razao_media", 1.45) + _rz.get("razao", 2.1)) * 1.1 / H
_wl = json.load(open(_wp, encoding="utf-8")) if os.path.exists(_wp) else []
for t in trechos:
    caps = [lg[0] for lg in E.get("legendas", []) for txt, i, j in [lg[:3]] if _wl and _wl[i]["s"] < t["ate"] and _wl[min(j, len(_wl) - 1)]["e"] > t["de"]]
    if caps:
        r_ = RES_COMPOSTA if any("|" in c for c in caps) else RES_SIMPLES
        t["_lim_midia"] = round(_TS["seguro_base"] - _TS.get("folga_base_texto", 0) - r_ - _TS["folga_rosto"], 4)

# Topo maior / Embaixo maior (Amanda, 2026-11-17: "você desliza"): a foto numa faixa de lado a lado e o vídeo dela
# desliza (regras.desliza_trecho); a legenda fica logo embaixo do queixo já deslizado. Sem zoom nesses momentos.
for t in trechos:
    _pn = LAY.get(t["layout"], {}).get("painel")
    _ms = __import__("config").mesclado_do_trecho(LAY.get(t["layout"], {}).get("mesclado"), t)   # Topo mesclado (2026-11-18): também desce, com a foto em degradê; a divisão do momento (2026-12-10)
    if not _pn and not _ms:
        continue
    t.pop("zoom", None), t.pop("zoom_anim", None)
    _caps = [lg[0] for lg in E.get("legendas", []) for txt, i, j in [lg[:3]] if _wl and _wl[i]["s"] < t["ate"] and _wl[min(j, len(_wl) - 1)]["e"] > t["de"]]
    _lh = RES_COMPOSTA if any("|" in c for c in _caps) else RES_SIMPLES
    if _ms and _ms.get("divisao_pct"):   # Tela dividida 60/40: legenda na divisão, ela embaixo
        _dy, _lt = regras.tela_dividida(rosto(t["de"], t["ate"]), _TS, _lh, _ms["divisao_pct"] / 100,
                                        _ms.get("degrade", [54, 66])[1] / 100, _ms.get("desce_max_pct", 50) / 100)
        _cx = [0.0, 0.0, 100.0, float(_ms.get("imagem_pct", 66))]
    elif _ms:
        _dy, _lt = regras.topo_mesclado(rosto(t["de"], t["ate"]), _TS, _lh, _ms.get("cabeca_pct", 46) / 100, _ms.get("desce_max_pct", 30) / 100)
        _cx = [0.0, 0.0, 100.0, float(_ms.get("imagem_pct", 64))]
    else:
        _dy, _cx, _lt = regras.desliza_trecho(rosto(t["de"], t["ate"]), _pn, _lh, _TS)
    t["_desliza"], t["_painel"], t["_leg_topo"] = round(_dy, 4), _cx, round(_lt, 4)


# ---------- arquivos auxiliares (máscaras, sombras, moldura, textura) ----------
def png(nome, im):
    p = os.path.join(TMP, nome)
    if not os.path.exists(p):
        im.save(p)
    return p


def mascara_degrade(bw, bh, by, deg):
    """Topo mesclado: opaca até deg[0]% da tela e some em linha reta até deg[1]% (a foto se mistura com o fundo dela)."""
    from PIL import Image as _I
    a0, a1 = deg[0] / 100 * H - by, deg[1] / 100 * H - by
    col = [255 if y <= a0 else 0 if y >= a1 else round(255 * (a1 - y) / max(a1 - a0, 1)) for y in range(bh)]
    im = _I.new("L", (1, bh))
    im.putdata(col)
    return png(f"degrade_{bw}x{bh}_{by}_{deg[0]}_{deg[1]}.png", im.resize((bw, bh)))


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


def fila(F, camadas, face, t, MID=None):
    """mídias "em fila" (ex.: L15): retas, lado a lado, na zona livre ABAIXO do rosto (base) ou, se não couber, ACIMA da
    cabeça (topo) — nunca em cima do rosto. Até "por_linha" por linha; mais que isso vira 2 linhas."""
    ms = [c for c in camadas if c["tipo"] == "midia" and c["placeholder"] in F["placeholders"]
          and c["placeholder"] in (MID if MID is not None else (t.get("midias") or {}))]   # lugar sem imagem fica vazio, nunca quebra a montagem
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
        src = (MID if MID is not None else t["midias"])[c["placeholder"]]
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
        _rq, _ss = recorte_trecho(a, d + 0.1) if not RASCUNHO else (None, 0)
        if _rq:
            png_ = os.path.join(TMP, f"silh_{k[0]}.png")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-c:v", "libvpx-vp9", "-ss", f"{_ss + min(d / 2, 1.0):.3f}",
                            "-i", _rq, "-frames:v", "1", png_], capture_output=True)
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

# ---------- várias mídias no mesmo momento (Amanda, 2026-11-17) ----------
# Ela pode marcar até 3 mídias por lugar na aba Mídias. No edicao.json, as que passam do número de lugares do layout
# vão como "<placeholder>#2", "<placeholder>#3". Layout com fila (fotos embaixo do rosto): entram na fila, lado a lado.
# Os outros: a caixa do layout se divide em partes iguais (lado a lado se a caixa é larga, uma em cima da outra se é
# alta), cada mídia menor pra caber. Tela inteira (L01) é uma só, sem sobreposição: as extras não entram (aviso).
def varias(lay, camadas, MID, t):
    F = lay.get("fila")
    novas, mudou = [], False
    for c in camadas:
        extras = [k for k in sorted(MID) if c.get("tipo") == "midia" and k.startswith(c.get("placeholder", "") + "#")]
        if not extras or c["placeholder"] not in MID:
            novas.append(c)
            continue
        mudou = True
        cx = c.get("caixa_sozinho") or c["caixa"]
        if t["layout"] == "L01" or (not F and (cx[2] - cx[0]) >= 95 and (cx[3] - cx[1]) >= 95 and not any(
                x.get("tipo") == "recorte" for x in camadas)):
            aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}): na tela inteira entra uma mídia só — as outras ficaram de fora")
            novas.append(c)
            continue
        grupo = [c["placeholder"]] + extras
        if F and c["placeholder"] in F.get("placeholders", []):
            novas.append(c)
            novas.extend(dict(c, placeholder=k) for k in extras)
            continue
        if c.get("moldura_pct"):     # celulares: lado a lado no espaço livre ao lado do rosto (dividido na hora de desenhar)
            for k_, ph_ in enumerate(grupo):
                c2 = dict(c, placeholder=ph_, _parte=[k_, len(grupo)])
                c2.pop("caixa_sozinho", None)
                novas.append(c2)
            continue
        caixas = regras.dividir_caixa(cx, len(grupo))
        cheia = (cx[2] - cx[0]) >= 95 and (cx[3] - cx[1]) >= 95
        for k, sub in zip(grupo, caixas):
            c2 = dict(c, placeholder=k, caixa=sub)
            if cheia:                     # tela dividida (tela verde com várias): cada parte cheia, sem faixa preta
                c2["_cobrir"] = True
            c2.pop("caixa_sozinho", None)
            novas.append(c2)
    if mudou and F:
        ph_f = [p for p in F.get("placeholders", [])]
        for p in list(ph_f):
            ph_f += [k for k in sorted(MID) if k.startswith(p + "#")]
        lay = dict(lay, fila=dict(F, placeholders=ph_f))
    return novas, lay


# ---------- animações das mídias (Amanda, 2026-11-17; conta em motor/animacoes.py) ----------
import animacoes as ANI


def recorte_trecho(a, d):
    """ela recortada SÓ neste momento (órbita e tela verde, Amanda 2026-11-17: recortar o vídeo inteiro leva ~23 min; só o
    momento, ~1 min a cada 8 s). Usa o recorte do vídeo inteiro se já existe; senão faz cache/recortes/<a>_<d>.webm.
    a, d: começo e duração do pedaço (d = quadros/FPS + 0,1, o mesmo em todo lugar que pede o recorte)."""
    if os.path.exists(SUB):
        return SUB, a
    if RASCUNHO:
        return None, 0
    pasta = P.path("cache/recortes")
    os.makedirs(pasta, exist_ok=True)
    out = os.path.join(pasta, f"{a:.3f}_{d:.3f}.webm")
    if not os.path.exists(out):
        clip = os.path.join(pasta, f"{a:.3f}_{d:.3f}.mp4")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", AROLL, "-an",
                        "-c:v", "libx264", "-crf", "14", clip], check=True)
        print(f"  recortando você só neste momento ({d:.1f} s, ~{regras.minutos_recorte(d)} min)…")
        r = subprocess.run([*hyperframes(), "remove-background", clip, "-o", out],
                           capture_output=True, text=True)
        os.remove(clip)
        if r.returncode or not os.path.exists(out):
            aviso(f"não consegui recortar você em {a:.2f}-{a + d:.2f}: {(r.stderr or '')[-200:]}")
            return None, 0
    return out, 0.0


def cantos(src, mascara_k, out, rot):
    """cantos arredondados SEM perder a transparência da própria foto: a máscara MULTIPLICA o alfa da foto, nunca o
    troca (2026-11-17, C0286: a estrela do Gemini, PNG sem fundo, guardava o xadrez da imagem original por baixo da
    parte transparente; o alphamerge trocava o alfa pela máscara e o xadrez aparecia no vídeo)."""
    return (f"{src}format=rgba,split[{rot}x][{rot}y];[{rot}y]alphaextract[{rot}ya];"
            f"[{rot}ya]{mascara_k}blend=all_mode=multiply[{rot}kk];[{rot}x][{rot}kk]alphamerge{out}")


def animar(lay, camadas, MID, t):
    """troca as camadas de mídia do layout pelas da animação do trecho (edicao.json -> trechos[i].animacao).
    As imagens: as escolhidas (na ordem) + trechos[i].animacao_midias, repetindo se faltar. Mural e três faixas são
    tela inteira (fundo preto, sem ela); órbita põe ela recortada por cima dos cartões que passam atrás."""
    tipo = t.get("animacao")
    if tipo not in ANI.POR_ID or t["layout"] in ANI.JEITOS_SEM_ANIMACAO:
        if tipo:
            aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}): a animação '{tipo}' não entra neste jeito de mostrar")
        return camadas
    A = ANI.POR_ID[tipo]
    base_ph = [c["placeholder"] for c in camadas if c.get("tipo") == "midia" and c["placeholder"] in MID]
    srcs = [MID[p] for p in base_ph]
    srcs += [MID[k] for k in sorted(MID) if "#" in k and k not in base_ph]
    srcs += [x for x in (t.get("animacao_midias") or [])]
    if not srcs:
        aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f}: animação '{tipo}' sem nenhuma mídia")
        return camadas
    n = ANI.quantas(tipo, len(srcs))
    modelo = next((c for c in camadas if c.get("tipo") == "midia"), {})
    raio = 0 if tipo in ("faixas", "mural") else (modelo.get("raio_pct") or (lay.get("fila") or {}).get("raio_pct") or 0)
    for k in range(n):
        MID[f"anim_{k}"] = srcs[k % len(srcs)]
    cards = [{"tipo": "midia", "placeholder": f"anim_{k}", "_ak": k, "ajuste": "cobrir", "raio_pct": raio,
              "pode_cobrir_rosto": tipo in ("mural", "faixas")} for k in range(n)]
    if A.get("tela_inteira"):
        return [{"tipo": "cor", "cor": "#000000"}] + cards
    fundo = [c for c in camadas if c.get("tipo") in ("cor", "pessoa")]
    if tipo == "orbita":
        arq, ss = recorte_trecho(t["q0"] / FPS, (t["q1"] - t["q0"]) / FPS + 0.1) if not RASCUNHO else (SUB, None)
        if not arq or (not RASCUNHO and not os.path.exists(arq)):
            aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f}: órbita sem o recorte — os cartões passam só na frente")
            return [{"tipo": "pessoa", "_sem_zoom": True}] + [dict(c, _lado="frente") for c in cards]
        return ([{"tipo": "pessoa", "_sem_zoom": True}] + [dict(c, _lado="atras") for c in cards]
                + [{"tipo": "recorte", "alinhado": True, "_arq": arq, "_ss": ss}] + [dict(c, _lado="frente") for c in cards])
    if not fundo:
        fundo = [{"tipo": "pessoa"}]
    # tela verde: fundo do layout (cor) + a animação + ela recortada na frente; os outros: ela atrás + a animação
    return fundo + cards + [c for c in camadas if c.get("tipo") == "recorte"]


def anim_sobrepor(fc, entrada, cur, rot, item, bx, by, bw, bh, d, lado=None):
    """desenha a mídia [rot r] (já no tamanho bw x bh, com cantos) com a animação do item; devolve o rótulo novo."""
    A = item["anim"]
    ent = f"[{rot}r]"
    w, h = bw, bh
    if item.get("polaroide"):          # moldura branca de polaroide: fina dos lados e em cima, larga embaixo
        b, bb = max(2, round(bw * 0.05)), max(4, round(bw * 0.2))
        iw_, ih_ = par(bw - 2 * b), par(bh - b - bb)
        fc.append(f"{ent}scale={iw_}:{ih_},pad={bw}:{bh}:{b}:{b}:color=white[{rot}p]")
        ent = f"[{rot}p]"
    ang = (item.get("inclinacao") or 0) * np.pi / 180
    if ang:
        w = par(abs(bw * np.cos(ang)) + abs(bh * np.sin(ang)))
        h = par(abs(bw * np.sin(ang)) + abs(bh * np.cos(ang)))
        fc.append(f"{ent}rotate={ang:.4f}:c=none:ow={w}:oh={h}[{rot}g]")
        ent = f"[{rot}g]"
    x = round(bx + bw / 2 - w / 2)
    y = round(by + bh / 2 - h / 2)
    novo = f"s{len(fc)}"
    if A["tipo"] == "pop":
        st, du, ini = A["st"], A["dur"], A.get("ini", 0.5)
        k = f"({ini}+(1-{ini})*(1-pow(1-clip((t-{st:.3f})/{du:.3f}\\,0\\,1)\\,3)))"
        fc.append(f"{ent}scale=w='max(2\\,trunc({w}*{k}/2)*2)':h='max(2\\,trunc({h}*{k}/2)*2)':eval=frame,"
                  f"pad={w}:{h}:'(ow-iw)/2':'(oh-ih)/2':color=black@0:eval=frame,format=rgba,"
                  f"fade=t=in:st={st:.3f}:d={min(du, 0.2):.3f}:alpha=1[{rot}]")
        fc.append(f"[{cur}][{rot}]overlay=x={x}:y={y}:eof_action=repeat[{novo}]")
    elif A["tipo"] == "cai":
        st, du = A["st"], A["dur"]
        ys = f"'if(lt(t\\,{st:.3f})\\,-{h + 20}\\,{y}-({y}+{h + 20})*pow(1-clip((t-{st:.3f})/{du:.3f}\\,0\\,1)\\,3))'"
        fc.append(f"{ent}null[{rot}]")
        fc.append(f"[{cur}][{rot}]overlay=x={x}:y={ys}:eof_action=repeat[{novo}]")
    elif A["tipo"] == "pisca":
        passo = A["periodo"] / A["n"]
        fc.append(f"{ent}null[{rot}]")
        mid = f"s{len(fc)}"
        fc.append(f"[{cur}][{rot}]overlay=x={x}:y={y}:eof_action=repeat[{mid}]")
        fc.append(f"color=c=black@0.6:s={w}x{h}:r={FPS}:d={d:.3f},format=rgba[{rot}e]")
        novo = f"s{len(fc)}"
        fc.append(f"[{mid}][{rot}e]overlay=x={x}:y={y}:eof_action=repeat:"
                  f"enable='not(eq(mod(floor(t/{passo:.4f})\\,{A['n']})\\,{A['vez']}))'[{novo}]")
    elif A["tipo"] == "orbita":
        ang0 = f"({A['fase']:.4f}+2*PI*t/{A['volta_s']:.3f})"
        esc = 0.78 if lado == "atras" else 1.0
        if esc != 1.0:
            w2, h2 = par(w * esc), par(h * esc)
            fc.append(f"{ent}scale={w2}:{h2}[{rot}o]")
            ent, w, h = f"[{rot}o]", w2, h2
        fc.append(f"{ent}null[{rot}]")
        xs = f"'{A['cx'] * W / 100:.1f}+{A['rx'] * W / 100:.1f}*cos{ang0}-{w / 2:.1f}'"
        ys = f"'{A['cy'] * H / 100:.1f}+{A['ry'] * H / 100:.1f}*sin{ang0}-{h / 2:.1f}'"
        cond = f"lt(sin{ang0}\\,0)" if lado == "atras" else f"gte(sin{ang0}\\,0)"
        fc.append(f"[{cur}][{rot}]overlay=x={xs}:y={ys}:eof_action=repeat:enable='{cond}'[{novo}]")
    else:
        fc.append(f"{ent}null[{rot}]")
        fc.append(f"[{cur}][{rot}]overlay=x={x}:y={y}:eof_action=repeat[{novo}]")
    return novo



def lay_do(t):
    """o jeito montado no trecho: o do plano; o Cartão do estilo desenhado por cima (t["_cartao"]) é só ela falando aqui."""
    return __import__("config").cartao_so_ela() if t.get("_cartao") else LAY[t["layout"]]


def segmento(n, t):
    lay = lay_do(t)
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
    # várias mídias no mesmo momento e animação (Amanda, 2026-11-17): as mídias ficam num dicionário local (MID), o
    # trecho não muda (a chave do cache continua a mesma)
    MID = dict(t.get("midias") or {})
    camadas, lay_f = varias(lay, camadas, MID, t)
    ANIM = t.get("animacao") if t.get("animacao") in ANI.POR_ID and t["layout"] not in ANI.JEITOS_SEM_ANIMACAO else None
    if t.get("animacao"):
        camadas = animar(lay, camadas, MID, t)
    AN = {"n": sum(1 for c in camadas if c.get("_ak") is not None and c.get("_lado") != "atras")}
    n_midias = sum(1 for c in camadas if c["tipo"] == "midia")
    if lay_f.get("fila") and not ANIM:
        camadas = fila(lay_f["fila"], camadas, rosto_zoom(face, t), t, MID)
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
            z = 1.0 if c.get("_sem_zoom") else (t.get("zoom") or c.get("zoom") or 1.0)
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
            if t.get("zoom_anim") and not c.get("_sem_zoom"):        # zoom animado: cresce +ganho ao longo do trecho, com o rosto parado no lugar
                g = t["zoom_anim"]
                fxs, fys = (fx - x0) * z, (fy - y0) * z
                # g > 0: zoom in (1 -> 1+g); g < 0: zoom out (1+|g| -> 1)
                k = f"(1+{g}*t/{d:.3f})" if g > 0 else f"(1+{-g}*(1-t/{d:.3f}))"
                anim = (f",scale=w='{W}*{k}':h='{H}*{k}':eval=frame,"
                        f"crop={W}:{H}:'(iw-{W})*{fxs:.4f}':'(ih-{H})*{fys:.4f}'")
            _dz = round((t.get("_desliza") or 0) * H) if c.get("desliza") else 0   # Topo/Embaixo maior: ela desliza
            _desl = (f",crop={W}:{H - abs(_dz)}:0:{0 if _dz > 0 else -_dz},pad={W}:{H}:0:{_dz if _dz > 0 else 0}:black" if _dz else "")
            fc.append(f"[{i}:v]setpts=PTS-STARTPTS,{crop}scale={W}:{H}{anim}{_desl},setsar=1{',hue=s=0' if c.get('pb') else ''},fps={FPS}[{rot}]")
            cur = sobrepor(cur, rot)
            tela["rosto"] = [(face[0] - x0) * z, (face[1] - y0) * z + _dz / H, (face[2] - x0) * z, (face[3] - y0) * z + _dz / H]
            if t.get("zoom_anim") and not c.get("_sem_zoom"):     # zoom animado: o rosto no tamanho maior (nada encosta nele)
                _r, _k = tela["rosto"], 1 + abs(t["zoom_anim"])
                _cx, _cy = (_r[0] + _r[2]) / 2, (_r[1] + _r[3]) / 2
                tela["rosto"] = [_cx + (_r[0] - _cx) * _k, _cy + (_r[1] - _cy) * _k, _cx + (_r[2] - _cx) * _k, _cy + (_r[3] - _cy) * _k]
            _g = (t.get("zoom_anim") or 0) if not c.get("_sem_zoom") else 0
            _ja = [x0, y0, 1 / z]                            # janela do vídeo dela mostrada (fração): x, y, lado
            if _g:   # zoom animado: no fim, a janela fecha em volta do ponto parado (fxs, fys)
                _k = 1 + abs(_g)
                _jb = [x0 + (1 / z) * (1 - 1 / _k) * fxs, y0 + (1 / z) * (1 - 1 / _k) * fys, 1 / (z * _k)]
                if _g < 0:
                    _ja, _jb = _jb, _ja
            else:
                _jb = _ja
            cam({"tipo": "pessoa", "janela_ini": [round(v, 5) for v in _ja], "janela_fim": [round(v, 5) for v in _jb],
                 "pb": bool(c.get("pb")), "desliza_y": round(_dz / H, 4)})
        elif c["tipo"] == "midia":
            src = MID.get(c["placeholder"])
            if src is None:
                aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}): falta a mídia '{c['placeholder']}'")
                continue
            src = {"arquivo": src} if isinstance(src, str) else src
            _dg = __import__("config").degrade_do_trecho(c.get("degrade"), t)   # o degradê sobe com a divisão do momento (2026-12-10)
            # lugar e tamanho que ela escolheu arrastando a imagem no Ajuste fino (edicao.json -> trechos[i].midias[ph].caixa,
            # em % da tela; Amanda 2026-11-12, fase 2): vale como ela pôs — o motor não move nem encolhe; a conferência
            # automática ainda acusa se cobrir o rosto ou a legenda
            item = None
            if c.get("_ak") is not None:   # animação: o lugar vem da conta da animação (motor/animacoes.py), sem ajustes
                if "plano" not in AN:
                    AN["plano"] = ANI.planejar(ANIM, AN["n"], tela["rosto"] or None, tela_segura(S), nq / FPS)
                    if t.get("caixa_anim") and ANIM in ANI.BLOCO_MOVEL:   # o bloco que ela moveu/redimensionou no Ajuste fino
                        AN["plano"] = ANI.mover_bloco(AN["plano"], t["caixa_anim"])
                item = AN["plano"][c["_ak"]]
            dela = src.get("caixa")              # o lugar que ela arrastou no Ajuste fino vale como ela pôs
            if c.get("painel") and t.get("_painel") and not dela:   # Topo/Embaixo maior: a faixa de lado a lado, como está
                dela = t["_painel"]
            if item:
                dela = item["caixa"]
            caixa = dela if dela else c.get("caixa_sozinho") if n_midias == 1 and c.get("caixa_sozinho") else c["caixa"]
            _fpar = 1.0                        # celular menor (vários): moldura e cantos na proporção dele
            if c.get("_parte") and not dela:   # vários celulares: só no lado livre do rosto, lado a lado
                _rt, _fo = tela["rosto"], S.get("tela", {}).get("folga_rosto", 0.02) * 100
                _cx = list(caixa)
                if _rt and _rt[2] * 100 + _fo < _cx[2] and _rt[0] * 100 < _cx[2]:
                    _cx[0] = max(_cx[0], _rt[2] * 100 + _fo)
                caixa = regras.dividir_caixa(_cx, c["_parte"][1], lado_a_lado=True)[c["_parte"][0]]
                # formato de celular (largura ~ metade da altura, na tela): mais baixo e centrado na altura da caixa
                _alt = min(caixa[3] - caixa[1], (caixa[2] - caixa[0]) * 1080 / 1920 / 0.5)
                _cy = (caixa[1] + caixa[3]) / 2
                caixa = [caixa[0], _cy - _alt / 2, caixa[2], _cy + _alt / 2]
                _fpar = (caixa[2] - caixa[0]) / max(c["caixa"][2] - c["caixa"][0], 1)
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
            aj = src.get("ajuste") or c.get("ajuste", "cobrir")
            if item is not None and ANIM in ("faixas", "mural", "grade") or c.get("_cobrir"):
                aj = "cobrir"                 # quadros da animação e partes da tela dividida enchem a caixa   # a mídia pode pedir o seu ajuste (print: "conter", inteiro)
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
                    and (caixa[2] - caixa[0]) < 95 and not c.get("moldura_pct") and not c.get("sujeito_x") and item is None \
                    and not c.get("_cobrir"):
                if regras.foto_inteira(mw, mh, bw, bh):
                    aj = "conter"
            if aj == "conter":
                s = min(bw / mw, bh / mh)
                ow, oh = par(mw * s), par(mh * s)
                if c.get("moldura_pct"):   # celular: a imagem inteira cabe DENTRO da tela, a moldura fica em volta (2026-11-17)
                    _m = round(c["moldura_pct"] * W / 100 * _fpar)
                    s = min((bw - 2 * _m) / mw, (bh - 2 * _m) / mh)
                    ow, oh = par(mw * s + 2 * _m), par(mh * s + 2 * _m)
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
                    # CENTRADO COMO NA PRÉVIA (Amanda, 2026-11-26: "nao está o frame correto que selecionei do video da
                    # Silvia! e o video final também está saindo errado"; "Pode mexer" no motor do estilo Amanda): o corte
                    # fica no meio, como a prévia do Ajuste fino e da aba Mídias mostram; só anda até o rosto quando o rosto
                    # da mídia ficaria cortado no corte do meio (nunca meio rosto)
                    xc, yc = (W2 - bw) // 2, (H2 - bh) // 2
                    if xc + 0.06 * bw <= fo[0] * W2 <= xc + 0.94 * bw and yc + 0.08 * bh <= fo[1] * H2 <= yc + 0.92 * bh:
                        x0, y0 = int(xc), int(yc)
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
            if c.get("zoom_lento") and not (isinstance(src, dict) and src.get("mov") in ("in", "out")):   # a escolha dela vale no lugar
                zl = c["zoom_lento"]
                cadeia += (f",scale=w='{bw}*(1+{zl - 1}*t/{d:.3f})':h='{bh}*(1+{zl - 1}*t/{d:.3f})':eval=frame,"
                           f"crop={bw}:{bh}:(iw-ow)/2:(ih-oh)/2")
            # movimento da FOTO escolhido no Ajuste fino (2026-11-26, Amanda: "Pode mexer" no motor do estilo Amanda):
            # "in" cresce e "out" diminui até config.MOV_FOTO_ZOOM, dentro da própria caixa (só foto; vídeo não)
            _mv = src.get("mov") if isinstance(src, dict) else None
            if _mv in ("in", "out") and src["arquivo"] != "aroll" and not arq.lower().endswith(VIDEO_EXT):
                from config import MOV_FOTO_ZOOM as _mz
                _f = f"(1+{_mz - 1}*t/{d:.3f})" if _mv == "in" else f"(1+{_mz - 1}*(1-t/{d:.3f}))"
                cadeia += (f",scale=w='trunc({bw}*{_f}/2)*2':h='trunc({bh}*{_f}/2)*2':eval=frame,"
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
                _yb = min(by + bh, _dg[0] / 100 * H) if _dg else by + bh   # degradê: só a parte sólida conta
                tela.setdefault("midias", []).append([round(bx / W, 4), round(by / H, 4), round((bx + bw) / W, 4), round(_yb / H, 4)])
            # cobre o rosto = tapa mais que COBRE_ROSTO_MAX do retângulo do rosto (encostar no cabelo/borda não conta)
            if rt and not c.get("pode_cobrir_rosto"):
                # no degradê só a parte sólida cobre (a que some no degradê deixa o rosto à mostra; 2026-12-10, a divisão subida)
                _fr = regras.fracao_rosto_coberta([bx, by, bx + bw, min(by + bh, _dg[0] / 100 * H) if _dg else by + bh],
                                                  [rt[0] * W, rt[1] * H, rt[2] * W, rt[3] * H])
                if _fr > regras.COBRE_ROSTO_MAX:
                    aviso(f"trecho {t['de']:.2f}-{t['ate']:.2f} ({t['layout']}): '{c['placeholder']}' cobre {_fr:.0%} do rosto")
            r = round(c.get("raio_pct", 0) * W / 100 * _fpar)
            m = round(c.get("moldura_pct", 0) * W / 100 * _fpar)
            cam({"tipo": "midia", "arquivo": src["arquivo"], "inicio": src.get("inicio", 0), "video": src["arquivo"] == "aroll"
                 or arq.lower().endswith(VIDEO_EXT), "caixa": [bx, by, bw, bh], "corte": [round(v, 5) for v in _corte],
                 "raio": r, "moldura": m, "sombra": bool(c.get("sombra")), "inclinacao": c.get("inclinacao", 0), "degrade": _dg,
                 "zoom_lento": c.get("zoom_lento"), "animacao": ANIM if item is not None else None,
                 # entrada animada (fotos em fila): começa em st, dura entrada_s, sobe de sobe_px até o lugar
                 "entra": [round(c["_anim"][0] * c["_anim"][1].get("intervalo_s", 0.18), 3), c["_anim"][1].get("entrada_s", 0.35),
                           c["_anim"][1].get("sobe_px", 30)] if c.get("_anim") else None})
            if m:   # celular: a mídia é a tela, dentro da moldura (inteira: diminui pra tela; cobrindo: corta a borda)
                fc.append(f"[{rot}m]{'scale' if aj == 'conter' else 'crop'}={bw - 2 * m}:{bh - 2 * m}[{rot}t]")
                mi = entrada("-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", mascara(bw - 2 * m, bh - 2 * m, max(r - m, 0)))
                fi = entrada("-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", moldura(bw, bh, r, m))
                fc.append(f"[{mi}:v]format=gray[{rot}k];" + cantos(f"[{rot}t]", f"[{rot}k]", f"[{rot}a]", rot) + ";"
                          f"[{fi}:v]format=rgba[{rot}f];[{rot}f][{rot}a]overlay={m}:{m}[{rot}r]")
            elif _dg:   # Topo mesclado: a foto some em degradê no fundo do vídeo dela
                mi = entrada("-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", mascara_degrade(bw, bh, by, _dg))
                fc.append(f"[{mi}:v]format=gray[{rot}k];" + cantos(f"[{rot}m]", f"[{rot}k]", f"[{rot}r]", rot))
            elif r:
                mi = entrada("-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", mascara(bw, bh, r))
                fc.append(f"[{mi}:v]format=gray[{rot}k];" + cantos(f"[{rot}m]", f"[{rot}k]", f"[{rot}r]", rot))
            else:
                fc.append(f"[{rot}m]null[{rot}r]")
            if c.get("sombra"):
                sp, pad = sombra(bw, bh, r)
                si = entrada("-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", sp)
                fc.append(f"[{si}:v]format=rgba[{rot}s]")
                cur = sobrepor(cur, f"{rot}s", bx - pad, by - pad)
            if item is not None:
                cur = anim_sobrepor(fc, entrada, cur, rot, item, bx, by, bw, bh, d, c.get("_lado"))
            elif c.get("inclinacao"):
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
            if c.get("alinhado"):   # órbita: ela recortada exatamente em cima do vídeo dela (sem zoom)
                k_, ox, oy = 1.0, 0, 0
            elif c.get("desliza"):  # Topo mesclado: ela recortada em cima do vídeo dela já deslizado (na frente da foto)
                k_, ox, oy = 1.0, 0, round((t.get("_desliza") or 0) * H)
            elif c.get("altura_pct") and TV:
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
            _fonte = None    # o arquivo do recorte usado e onde começa nele (o projeto pro CapCut lê o mesmo)
            if c.get("_arq") and not RASCUNHO:   # recorte só deste momento (órbita): começa no 0 do arquivo dele
                _fonte = (c["_arq"], a if c.get("_ss") is None else c["_ss"])
                i = entrada("-c:v", "libvpx-vp9", "-ss", f"{_fonte[1]:.3f}", "-t", f"{d:.3f}", "-i", c["_arq"])
                cadeia = f"format=rgba,scale={sw}:{sh}"
            elif os.path.exists(SUB) and not RASCUNHO:
                _fonte = (SUB, a)
                i = entrada("-c:v", "libvpx-vp9", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", SUB)
                cadeia = f"format=rgba,scale={sw}:{sh}"
            elif RASCUNHO:
                i = entrada("-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", AROLL)
                cadeia = f"scale={sw}:{sh},format=rgba,colorchannelmixer=aa=0.85"
            else:   # sem o recorte do vídeo inteiro: recorta só este momento (~1 min a cada 8 s; Amanda 2026-11-17)
                _rq, _ss = recorte_trecho(a, d)
                if not _rq:
                    sys.exit(f"não consegui recortar você em {a:.2f}-{a + d:.2f} (hyperframes remove-background)")
                _fonte = (_rq, _ss)
                i = entrada("-c:v", "libvpx-vp9", "-ss", f"{_ss:.3f}", "-t", f"{d:.3f}", "-i", _rq)
                cadeia = f"format=rgba,scale={sw}:{sh}"
            if c.get("altura_pct") and TV and TV[5] < 0.999:   # tela verde: só da cintura/peito pra cima
                cadeia += f",crop={sw}:{par(sh * TV[5])}:0:0"
            if c.get("inclinacao"):
                ang = c["inclinacao"] * np.pi / 180
                cadeia += f",rotate={ang:.4f}:c=none"
            fc.append(f"[{i}:v]setpts=PTS-STARTPTS,{cadeia},fps={FPS}[{rot}]")
            cur = sobrepor(cur, rot, ox, oy)
            cam({"tipo": "recorte", "escala": round(k_, 5), "x": ox, "y": oy, "alto": round(TV[5], 4) if c.get("altura_pct") and TV else 1,
                 "inclinacao": c.get("inclinacao", 0),
                 **({"fonte": os.path.relpath(_fonte[0], P.dir), "fonte_de": round(float(_fonte[1]), 3)} if _fonte else {})})
            tela["rosto"] = [(ox + k_ * face[0] * W) / W, (oy + k_ * face[1] * H) / H,
                             (ox + k_ * face[2] * W) / W, (oy + k_ * face[3] * H) / H]
    fc.append(f"[{cur}]format=yuv420p[v]")
    out = os.path.join(TMP, f"seg{n:03d}.mp4")
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + ent +
                       ["-filter_complex", ";".join(fc), "-map", "[v]", "-frames:v", str(nq), "-r", str(FPS),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-an", out], capture_output=True, text=True)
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
_COD = hashlib.sha1("".join(inspect.getsource(f) for f in (segmento, fila, tela_verde, silhueta, foco_midia, varias, animar, anim_sobrepor, recorte_trecho, rosto_zoom, zoom_no_momento)).encode()
                    + open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "animacoes.py"), "rb").read()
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
    dados = {"t": {k: v for k, v in t.items() if k not in ("de", "ate")}, "lay": lay_do(t), "arqs": arqs, "base": _BASE}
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


# ---------- CARTÃO DO ESTILO: um jeito só em todo estilo (2026-12-03: "pega o que já funciona e aplica para os outros";
# 2026-12-04, a composição única) ----------
# Com uma foto ou um vídeo, sem animação (config.cartao_momento), o trecho fica ela falando (a pessoa, com o zoom dela) e o
# cartão é desenhado por cima pela composição (gerar_layouts.py), no lugar da conta única regras.lugar_cartao: a legenda
# logo embaixo do queixo (em 1 linha) e o cartão embaixo dela, nas medidas e no tipo do estilo (config.cartao_do_estilo:
# cartão, cartão pequeno, notícia inteira no fundo branco). Foto com formato muito diferente entra inteira; "Mostrar
# inteira" do Ajuste fino também; o lugar e o tamanho que ela arrastou valem. Sem espaço nem na altura mínima (ou o tipo
# "tela cheia"): a mídia em tela cheia no fundo preto (vertical, a tela toda; as outras, inteiras no alto) e a legenda
# embaixo dela. O vídeo no cartão toca no tempo do trecho (o som, se ela quis, entra na mistura: som.sons_de_midia).
_CD = __import__("config").cartao_do_estilo(S)
for t in trechos:
    if t["layout"] != "CARD" or cartao_momento(t):
        continue
    _m = (t.get("midias") or {}).get("card")
    _arq = _m if isinstance(_m, str) else (_m or {}).get("arquivo")
    _m = _m if isinstance(_m, dict) else {}
    if not _arq or not os.path.exists(os.path.join(AS, _arq)):
        aviso(f"{t['de']:.2f}-{t['ate']:.2f}: Cartão do estilo sem a foto — fica você falando")
        continue
    _vid = _arq.lower().endswith(VIDEO_EXT)
    _iw, _ih = dims(os.path.join(AS, _arq)) if _vid else Image.open(os.path.join(AS, _arq)).size
    _tipo = t.get("tipo") if t.get("tipo") in ("card-pequeno", "noticia", "tela-cheia") else "card"
    # várias fotos ou vídeos no Cartão (2026-12-04, um jeito só): lado a lado no lugar do cartão, até 3 por linha
    _mais = [v for k, v in sorted(((k, v) for k, v in (t.get("midias") or {}).items() if k.startswith("card#")),
                                  key=lambda kv: int(kv[0].split("#")[1]) if kv[0].split("#")[1].isdigit() else 99)]
    _mais = [v if isinstance(v, dict) else {"arquivo": v} for v in _mais
             if os.path.exists(os.path.join(AS, v if isinstance(v, str) else (v or {}).get("arquivo") or "_"))]
    _rc = (__import__("config").rosto_no_trecho(FACE, t["de"], t["ate"], modo="pior", folga=0.15, perto_se_vazio=False)
           or rosto(t["de"], t["ate"]))      # o pior caso do trecho
    _rc = rosto_zoom(_rc, t)
    _g = __import__("config").geometria_do_cartao(S, _rc[1], _rc[3], _iw, _ih, _tipo, _m, 1 + len(_mais))   # a conta única
    _tipo, _cheia, _x0, _ct, _bw, _bh, _caixas = _g["tipo"], _g["cheia"], _g["x0"], _g["topo"], _g["bw"], _g["bh"], _g["caixas"]
    if _g["aviso"]:
        aviso(f"{t['de']:.2f}-{t['ate']:.2f}: o Cartão não cabe entre o rosto e a margem de baixo — a mídia vai em tela cheia")
    if _g["legenda_centro"] is not None:
        t["legenda_centro"] = round(_g["legenda_centro"] * 100, 3)
    t["_cartao"] = {"arquivo": _arq, "caixa": [round(_x0 / W, 4), round(_ct, 4), round((_x0 + _bw) / W, 4), round(_ct + _bh / H, 4)]}
    if _tipo != "card":
        t["_cartao"]["tipo"] = _tipo
    if _vid:
        t["_cartao"]["video"], t["_cartao"]["inicio"] = True, round(float(_m.get("inicio") or 0), 3)
    # a mesma mídia como camada (o projeto do CapCut lê as camadas): recortada como o object-fit: cover do cartão
    _ba, _ia = _bw / max(_bh, 1), _iw / max(_ih, 1)
    _crt = [(1 - _ba / _ia) / 2, 0.0, 1 - (1 - _ba / _ia) / 2, 1.0] if _ia > _ba else [0.0, (1 - _ia / _ba) / 2, 1.0, 1 - (1 - _ia / _ba) / 2]
    t["_cartao"]["camada"] = {"tipo": "midia", "arquivo": _arq, "inicio": float(_m.get("inicio") or 0) if _vid else 0, "video": _vid,
                              # vídeo: largura e altura pares (o vídeo pronto do CapCut só codifica assim, como as outras camadas)
                              "caixa": [round(_x0), round(_ct * H)] + ([par(_bw), par(_bh)] if _vid else [round(_bw), round(_bh)]),
                              "corte": [round(v, 5) for v in _crt],
                              "raio": 0 if _tipo == "tela-cheia" else round(_CD.get("raio_noticia_px", _CD["raio_px"]) if _tipo == "noticia" else _CD["raio_px"]),
                              "moldura": 0, "sombra": _tipo != "tela-cheia" and bool(_CD.get("sombra") and _CD["sombra"] != "none"),
                              "inclinacao": 0, "degrade": None, "zoom_lento": None, "animacao": None, "entra": None}
    if _tipo == "tela-cheia":
        t["_cartao"]["fundo_preto"] = True
    if _mais and not _cheia:      # as outras fotos do Cartão, desenhadas do mesmo jeito, cada uma na sua caixa
        t["_cartao"]["mais"], t["_cartao"]["camadas_mais"] = [], []
        for _mm, (_ex, _ey, _ew, _eh) in zip(_mais, _caixas[1:]):
            _ea = _mm["arquivo"]
            _ev = _ea.lower().endswith(VIDEO_EXT)
            _eiw, _eih = dims(os.path.join(AS, _ea)) if _ev else Image.open(os.path.join(AS, _ea)).size
            _f = {"arquivo": _ea, "caixa": [round(_ex / W, 4), round(_ey / H, 4), round((_ex + _ew) / W, 4), round((_ey + _eh) / H, 4)]}
            if _ev:
                _f["video"], _f["inicio"] = True, round(float(_mm.get("inicio") or 0), 3)
            t["_cartao"]["mais"].append(_f)
            _ba, _ia = _ew / max(_eh, 1), _eiw / max(_eih, 1)
            _crt = [(1 - _ba / _ia) / 2, 0.0, 1 - (1 - _ba / _ia) / 2, 1.0] if _ia > _ba else [0.0, (1 - _ia / _ba) / 2, 1.0, 1 - (1 - _ia / _ba) / 2]
            t["_cartao"]["camadas_mais"].append(dict(t["_cartao"]["camada"], arquivo=_ea, video=_ev,
                                                     inicio=float(_mm.get("inicio") or 0) if _ev else 0,
                                                     caixa=[round(_ex), round(_ey)] + ([par(_ew), par(_eh)] if _ev else [round(_ew), round(_eh)]),
                                                     corte=[round(v, 5) for v in _crt]))

segs, info = [], []
for n, t in enumerate(trechos):
    out, tela = segmento_rapido(n, t)
    segs.append(out)
    lay = LAY[t["layout"]]
    info.append({"de": round(t["q0"] / FPS, 3), "ate": round(t["q1"] / FPS, 3), "layout": t["layout"], "chave": chave(t),
                 "zoom": t.get("zoom"), "zoom_anim": t.get("zoom_anim"), "rosto_tela": [round(v, 4) for v in tela["rosto"]] if tela["rosto"] else None, "midias_tela": tela.get("midias") or [],
                 "desliza_y": t.get("_desliza") or 0, "leg_topo": t.get("_leg_topo"),
                 "camadas": tela.get("camadas") or [],
                 "legenda_centro": t.get("legenda_centro", lay.get("legenda_centro_por_posicao", {}).get(tela.get("vert"))
                                         or lay.get("legenda_centro", 67)) / 100})
    if t.get("cartao_frase"):  # o cartão de frase da Caixa no topo, desenhado por cima: a legenda desvia dele como de uma imagem
        info[-1]["midias_tela"] = info[-1]["midias_tela"] + [[round(v / 100, 4) for v in __import__("config").caixa_do_topo(S)["caixa"]]]
    if t.get("_cartao"):      # o cartão desenhado por cima: a legenda desvia dele como de qualquer imagem
        info[-1]["cartao"] = {k: v for k, v in t["_cartao"].items() if k not in ("camada", "camadas_mais")}
        info[-1]["midias_tela"] = info[-1]["midias_tela"] + [t["_cartao"]["caixa"]] + [f["caixa"] for f in t["_cartao"].get("mais") or []]
        info[-1]["camadas"] = info[-1]["camadas"] + [t["_cartao"]["camada"]] + (t["_cartao"].get("camadas_mais") or [])
        if t["_cartao"].get("fundo_preto"):      # tela cheia: ela não aparece (o fundo preto cobre)
            info[-1]["rosto_tela"] = None
    print(f"  {t['de']:6.2f}-{t['ate']:6.2f} {t['layout']}{' zoom ' + str(t['zoom']) if t.get('zoom') else ''}{' animado' if t.get('zoom_anim') else ''}")


# ---------- áudio: voz + música (só confirmada) + efeitos + volume final (motor/som.py, a mesma conta em todo padrão) ----------
import som
_wsx = json.load(open(_wp, encoding="utf-8")) if os.path.exists(_wp) else []
OUT = os.path.join(AS, "aroll_comp.mp4")
# sobras da montagem à parte dos estilos de cartões (até 2026-12-04: os momentos num vídeo e o som noutro) saem
for f_ in (os.path.join(AS, "aroll_mom.mp4"), P.path("cache/momentos.json")):
    if os.path.exists(f_):
        os.remove(f_)
# nada mudou (mesmos pedaços, mesmo som pedido, mesma voz): não mixa nem regrava o vídeo montado (auditoria 2026-11-17:
# o preview mixava e regravava o aroll_comp.mp4 a cada vez, e isso fazia o vídeo leve e os quadros serem refeitos)
_AQ = os.path.dirname(os.path.abspath(__file__))
# o som do vídeo de uma mídia ("Com o som do vídeo") não muda o pedaço: entra na conta
_scs = [[t.get("de"), t.get("ate"), m.get("arquivo"), m.get("inicio")] for t in E.get("trechos") or []
        for m in (t.get("midias") or {}).values() if isinstance(m, dict) and m.get("som")]
_chf = hashlib.sha1(json.dumps(info + [      # o que a montagem grava de cada corte (o rosto, as imagens na tela, a legenda)
    E.get("musica"), E.get("efeitos_sonoros"), E.get("efeitos_forcados"), S.get("audio"), D, _mt(AROLL), _mt(_wp),
    [_mt(os.path.join(_AQ, f)) for f in ("som.py", "efeitos_sonoros.py")]] + ([_scs] if _scs else []),
    sort_keys=True, default=str).encode()).hexdigest()[:20]
try:
    _antf = json.load(open(P.path("cache/layouts.json"), encoding="utf-8"))
except (OSError, ValueError):
    _antf = {}
if _antf.get("chave") == _chf and os.path.exists(OUT) and not RASCUNHO:
    for s_ in segs:
        os.remove(s_)
    print(f"pedaços: {len(trechos) - n_cache} refeitos, {n_cache} reaproveitados")
    print(f"sem mudança: {OUT} reaproveitado ({len(info)} trechos)")
    sys.exit(0)
# os quadros do storyboard são os próprios cortes (no quadro inteiro do vídeo) em todo estilo: as escolhas dela nos sons
# ("tirar" num quadro) e os sons automáticos caem no mesmo tempo
audio, AUDIO_INFO = som.mixar(P, S, E, D, AROLL, TMP, info, _wsx, aviso)

lista = os.path.join(TMP, "lista.txt")
open(lista, "w", encoding="utf-8").write("".join(f"file '{s}'\n" for s in segs))
# grava ao lado e troca (nunca escreve por cima do arquivo velho, que pode ser o mesmo arquivo do aroll.mp4)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-i", audio,
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart", OUT + ".parte.mp4"], check=True)
os.replace(OUT + ".parte.mp4", OUT)
# o vídeo-base com o fundo mesclado ou o texto atrás (compor_camadas.py) é o "seu vídeo" do projeto do CapCut
json.dump(dict({"chave": _chf, "trechos": info, "rascunho": RASCUNHO, "avisos": AVISOS, "audio": AUDIO_INFO},
               **({"video_base": os.path.basename(BASE)} if AROLL == BASE else {})), open(P.path("cache/layouts.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
for s in segs:
    os.remove(s)
for f in os.listdir(SEGC):      # pedaços que não são mais usados saem (o cache não cresce à toa)
    if f.split(".")[0] not in usadas:
        os.remove(os.path.join(SEGC, f))
print(f"pedaços: {len(trechos) - n_cache} refeitos, {n_cache} reaproveitados")
print(f"gerado: {OUT} ({len(info)} trechos{', RASCUNHO: recorte sem tirar o fundo' if RASCUNHO else ''})")
