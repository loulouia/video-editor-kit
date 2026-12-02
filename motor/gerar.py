"""Gera <projeto>/composicao/index.html (HyperFrames) a partir de edicao.json + transcricao/aroll.words.json,
usando os valores do PADRAO (padroes/<nome>/padrao.json) e da MARCA (marcas/<nome>/marca.json).

Uso: python motor/gerar.py projetos/<video>
"""
import html, json, os, shutil, sys
import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, tela_segura
import config as _c
from config import tempo_legenda as _tempo_legenda

P = Projeto(sys.argv[1])

# padrão narrado (padrão produzido: só a voz, imagens em tela cheia trocando com a fala): outro gerador
if P.S.get("modo") == "narrado":
    import runpy
    runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gerar_narrado.py"), run_name="__main__")
    sys.exit(0)
# estilo de modo caderno (Tutorial Caderno, 2026-12-02): ela em cima, a folha com o esquema embaixo — outro gerador
if P.S.get("modo") == "caderno":
    import caderno
    print(caderno.gerar_projeto(P.dir))
    if os.environ.get("VE_CAPCUT") == "1":      # só no clique do "Baixar projeto pro CapCut" (motor/capcut.py)
        print("capcut: %d imagens, %d legendas" % caderno.capcut_dados(P.dir))
    sys.exit(0)
# padrão com layouts (ex.: amanda-dinamico): outro gerador; os demais padrões seguem daqui pra baixo, sem mudança
if P.S.get("layouts") and "trechos" in P.edicao():
    import runpy
    runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gerar_layouts.py"), run_name="__main__")
    for _av in __import__("efeitos_visuais").aplicar(P):      # efeitos dos quadros "Só você falando" (motor/efeitos_visuais.py)
        print("⚠️ ", _av)
    sys.exit(0)
S, M = P.S, P.M
# legenda palavra por palavra em blocos com destaques (padrão basico, vindo do video-editor-kit v1.3, Amanda 2026-11-13).
# Só o padrão que tem legenda.palavra_por_palavra passa pelos trechos "if PP is not None"; os outros não mudam.
PP = (S.get("legenda") or {}).get("palavra_por_palavra")
PP = PP if isinstance(PP, dict) else ({} if PP else None)
import legenda_divide as LD
if PP is None:     # os blocos do basico já saem do legendas_blocos.py com o máximo de palavras do estilo
    LD.no_projeto(P)   # bloco simples nunca passa de legenda.palavras_max (Amanda, 2026-11-12)
E = P.edicao()
W = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
import voz   # legenda nunca antes da fala: o início de cada palavra pelo som da voz (Amanda, 2026-11-12)
W = voz.alinhar(P, W)   # (no basico não muda nada: as palavras já vêm acertadas pelo tom, motor/sincronizar.py)
from config import aplicar_caixa as _caixa
E = _caixa(E, W, P.caixa)   # maiúsculas/minúsculas escolhidas nos Detalhes da fonte (2026-11-18)
from config import caixa_palavras_chave
E = caixa_palavras_chave(E, W, S, P.caixa)   # sem escolha dela: as palavras grandes na caixa do estilo (2026-11-29)
if PP is not None and E.get("legendas_texto"):
    # legendas montadas sobre outro texto (transcrição corrigida depois do legendas.py): os índices das linhas e dos
    # destaques apontariam pras palavras erradas. Para e pede pra montar de novo.
    import hashlib
    if E["legendas_texto"] != hashlib.sha1("\n".join(w["w"] for w in W).encode("utf-8")).hexdigest()[:12]:
        sys.exit("ERRO: o texto da transcrição mudou depois que as legendas foram montadas. Rode de novo "
                 "motor/legendas.py projetos/<slug> --gravar (com os mesmos --destaques da revisão) e depois o gerar.py.")
D = E["duracao"]
ZOOM = P.zoom()
r3 = lambda x: round(x, 3)
esc = html.escape

# ---------- arquivos do padrao e da marca dentro da composicao ----------
os.makedirs(os.path.join(P.assets, "fonts"), exist_ok=True)
os.makedirs(os.path.join(P.assets, "img"), exist_ok=True)
FONTE_V, FONTE_MARCA = P.fonte_video()          # a fonte da marca escolhida na aba Escolhas, ou a do padrão
FONT_FILE = os.path.basename(FONTE_V)
shutil.copy2(FONTE_V, os.path.join(P.assets, "fonts", FONT_FILE))


def faces_padrao(pesos):
    """@font-face da fonte do vídeo. Grossura e itálico das Escolhas (Amanda, 2026-11-16): fonte variável = um arquivo com
    a faixa toda; família de arquivos (Regular, Bold...) ou itálico feito pelo motor = um arquivo por peso usado."""
    return P.faces_css(pesos, os.path.join(P.assets, "fonts"))


CORES = P.cores_video()                          # cor do texto e cor de destaque (palavras-chave) do vídeo
MOV = P.p.get("movimento") if P.p.get("movimento") in ("suave", "palavra", "maquina") else None   # motor/movimento.js
CUR = '<i class="mvcur"></i>' if MOV == "maquina" else ""


def mv_palavra(txt, t=None, d=0.3, dest=0):
    """uma palavra (ou linha) marcada pro movimento do texto (motor/movimento.js)"""
    return (f'<span class="mvw" data-t="{"" if t is None else r3(t)}" data-d="{r3(d)}" data-n="{len(txt)}" data-dest="{dest}" '
            f'style="display:inline-block;position:relative"><span class="mvx" style="display:inline-block">{txt}</span>{CUR}</span>')
for k in (("escuro", "claro") if M.get("logo") else ()):
    shutil.copy2(P.marca(M["logo"][k]), os.path.join(P.assets, "img", f"logo-{k}.png"))
FW = S["fonte"]["peso"]
FW_RANGE = S["fonte"].get("pesos", FW)
FC = S.get("fonte_cartoes")
if FC:
    for k in ("arquivo", "italico"):
        shutil.copy2(P.padrao(FC[k]), os.path.join(P.assets, "fonts", os.path.basename(FC[k])))

# ---------- janelas ----------
KW, CAP, TIT, CARD = S["palavras_chave"], S["legenda"], S["titulo"], S["cards"]
TELA = tela_segura(S)   # área segura do editor (config.AREA_SEGURA), a mesma pra todo padrão
kws = []
for k in E["palavras_chave"]:
    idx = [i for _, _, ids in k["partes"] for i in ids]
    kws.append((W[min(idx)]["s"] - 0.05, min(D, W[max(idx)]["e"] + k["segura"]), k))
atras = [(a["de"], a["ate"], a) for a in E["texto_atras"]]
T = E.get("titulo")
blocked = [(a, b) for a, b, _ in kws] + [(a, b) for a, b, _ in atras] + \
          ([(T["de"], T["ate"])] if T and S["titulo"].get("bloqueia_legenda", True) else [])
# jeitos de mostrar, várias mídias e animações nos padrões de cartões (Amanda, 2026-11-17): o cartão com outro jeito,
# mais de uma mídia ou animação foi montado à parte pelo montar_layouts.py (modo momentos) e já está dentro do
# composicao/assets/aroll_mom.mp4 (cache/momentos.json diz quais). Aqui ele não é desenhado; "só você falando" (B1) tira
# o cartão. Momento velho (o edicao.json mudou e a montagem não rodou) = cartão de sempre, com aviso.
from config import cartao_momento as _quer_momento   # porta única (2026-11-17: lugar e "inteira" do Ajuste fino também)
MOM = set()
_mj = P.path("cache/momentos.json")
_quer = {k for k, c in enumerate(E["cards"]) if _quer_momento(c)}
if _quer:
    _feitos = {}
    if os.path.exists(_mj) and os.path.exists(os.path.join(P.assets, "aroll_mom.mp4")):
        _feitos = {m["card"]: m for m in json.load(open(_mj, encoding="utf-8")).get("momentos", [])}
    MOM = {k for k in _quer if k in _feitos and abs(_feitos[k]["de"] - E["cards"][k]["de"]) < 0.06}
    if MOM != _quer:
        print("⚠️  momentos dos cartões desatualizados: rodar motor/montar_layouts.py antes (por ora, cartão de sempre)")
        MOM = set()
MOM_SPANS = [(E["cards"][k]["de"], E["cards"][k]["ate"]) for k in MOM]
# Topo maior / Embaixo maior (Amanda, 2026-11-17): nesses momentos ela foi deslizada (desliza_y, fração da tela) e a
# legenda fica no topo que a montagem calculou (logo embaixo do queixo, sem encostar na foto)
DESL = [(m["de"], m["ate"], m.get("desliza_y") or 0, m.get("leg_topo")) for k, m in (_feitos.items() if MOM else [])
        if k in MOM and (m.get("desliza_y") or m.get("leg_topo") is not None)] if _quer else []
cards = [(c["de"], c["ate"], c) for k, c in enumerate(E["cards"]) if k not in MOM and c.get("jeito") != "B1"]
if MOM_SPANS:   # sem zoom durante os momentos (o momento já vem montado com o enquadramento dele)
    ZOOM["trechos"] = [(a, b) for a, b in ZOOM["trechos"] if not any(a < y and b > x for x, y in MOM_SPANS)]
# zoom que ela escolheu no storyboard (Amanda, 2026-11-17, todo padrão): edicao.json -> zooms_forcados
# [{"de", "ate", "corte": "sem|medio|forte|padrao", "animado": "sem|in|out"}] vale por cima do automático só naquele corte
from config import niveis_zoom, ganho_zoom_animado
ZF = []
_niv, _gz = niveis_zoom(S), ganho_zoom_animado(S)
for _f in E.get("zooms_forcados") or []:
    if any(_f["de"] < y and _f["ate"] > x for x, y in MOM_SPANS):
        continue
    ZOOM["trechos"] = [(a, b) for a, b, *_ in ZOOM["trechos"] if not (a < _f["ate"] - 0.01 and b > _f["de"] + 0.01)]
    _z = _niv.get(_f.get("corte") or "sem", 1.0)
    _an = _f.get("animado") or "sem"
    if _z > 1.0 or _an != "sem":
        ZF.append((_f["de"], _f["ate"], _z, _an))

def overlaps(a, b, spans):
    return any(a < y and b > x for x, y in spans)

# ---------- rosto: nada pode cobrir o rosto (PLAYBOOK §0) ----------
_rf = P.path("cache/rosto.json") if os.path.exists(P.path("cache/rosto.json")) else P.path("cache/rosto_rapido.json")
FACE = json.load(open(_rf, encoding="utf-8"))["rostos"]
SHIFT = json.load(open(P.path("cache/camadas.json"), encoding="utf-8")) if os.path.exists(P.path("cache/camadas.json")) else {"janelas": [], "deslocamentos_px": []}
ZS, ZO = ZOOM["escala"], float(ZOOM["origem"].split()[1].rstrip("%")) / 100
SAFE_TOP, SAFE_BOTTOM, GAP = TELA["seguro_topo"], TELA["seguro_base"], TELA["folga_rosto"]
BASE_LEG = SAFE_BOTTOM - TELA.get("folga_base_texto", 0)     # o pé da legenda nunca passa daqui (o mesmo BASE_TXT do basico)
SEG_L, SEG_R = TELA["seguro_esquerda"] * 100, (1 - TELA["seguro_direita"]) * 100
SEG_W = 100 - SEG_L - SEG_R
import regras


def alto(y_fim):
    """Acima do coração do Reels a coluna de ícones ainda não começou: o bloco que termina em y_fim (fração da altura)
    pode ir até a margem simétrica da esquerda (regras.direita_texto, Amanda 2026-11-13).
    Devolve (estilo do padding da direita, largura útil em %, fração da direita); ("", SEG_W, ...) = a margem de sempre."""
    d = regras.direita_texto(TELA, y_fim)
    if d <= TELA["seguro_direita"] + 1e-6:
        return "", SEG_W, TELA["seguro_direita"]
    r = (1 - d) * 100
    return f"padding-right:{r:.2f}%;", 100 - SEG_L - r, d

def face_span(a, b):
    """Topo e queixo do rosto (fracao da tela) no pior caso dentro de [a, b], ja com deslocamento e zoom."""
    tops, chins = [], []
    for t, x0, y0, x1, y1 in FACE:
        if a - 0.15 <= t <= b + 0.15:
            for (w0, w1), s in zip(SHIFT["janelas"], SHIFT["deslocamentos_px"]):
                if w0 <= t <= w1:
                    y0 += s / 1920; y1 += s / 1920
            if any(z0 <= t < z1 for z0, z1, *_ in ZOOM["trechos"]):
                y0, y1 = ZO + (y0 - ZO) * ZS, ZO + (y1 - ZO) * ZS
            _dl = next((dy for d0, d1, dy, _ in DESL if d0 <= t < d1), 0)   # Topo/Embaixo maior: ela deslizou
            y0 += _dl; y1 += _dl
            _zf = next((zz for z0, z1, zz, an in ZF if z0 <= t < z1), None)   # zoom que ela escolheu: o maior do corte
            if _zf:
                _zf = _zf * (1 + _gz) if any(z0 <= t < z1 and an != "sem" for z0, z1, zz, an in ZF) else _zf
                y0, y1 = ZO + (y0 - ZO) * _zf, ZO + (y1 - ZO) * _zf
            tops.append(y0); chins.append(y1)
    return (min(tops), max(chins)) if tops else (0.2, 0.45)

def topo_desliza(a, b, h):
    """topo da legenda num momento Topo/Embaixo maior (o da montagem), ou None."""
    lt = next((lt for d0, d1, _, lt in DESL if lt is not None and a < d1 and b > d0), None)
    return None if lt is None else round(min(lt, SAFE_BOTTOM - h), 4)


# lugar da legenda e deslocamento que ela escolheu nas Escolhas (Amanda, 2026-12-01): porta única config.lugar_legenda
from config import lugar_legenda as _lugar_leg
LUG_LEG = (P.p.get("legenda_lugar"), P.p.get("legenda_desloca") or 0)

def lugar_cap(a, b, h, top, dir_bloco):
    """o bloco de legenda JÁ MONTADO (no lugar do estilo, com a largura até `dir_bloco`) movido inteiro pro lugar e o
    deslocamento escolhidos; sem escolha, onde o estilo o pôs. Nunca entra na coluna de ícones do Reels sendo largo
    demais pra ela (a largura do bloco não muda)."""
    if not LUG_LEG[0] and not LUG_LEG[1]:
        return top
    ftop, chin = face_span(a, b)
    return _lugar_leg(top, h, ftop, chin, LUG_LEG[0], LUG_LEG[1], SAFE_TOP, BASE_LEG, GAP,
                      livre=lambda y: alto(y + h)[2] >= dir_bloco - 1e-6)


def place(a, b, height, default_top, below_only=False):
    """Topo do elemento: o padrao, empurrado pra baixo do queixo; se nao couber, acima do rosto."""
    if topo_desliza(a, b, height) is not None:
        return topo_desliza(a, b, height)
    ftop, chin = face_span(a, b)
    top = max(default_top, chin + GAP)
    if top + height > SAFE_BOTTOM and not below_only and ftop - GAP - height >= SAFE_TOP:
        return round(ftop - GAP - height, 4)
    return round(max(chin + GAP, min(top, SAFE_BOTTOM - height)), 4)

# ---------- legendas: comecam na 1a palavra, terminam na proxima legenda / bloqueio ----------
caps, CAPW = [], []      # CAPW: tempo de cada palavra de cada legenda (pro movimento palavra a palavra)
CAPIJ = []               # (primeira palavra, última, linhas/destaques) de cada legenda — usado só no basico (PP)
# legendas com efeito negativo: indices em edicao.json -> "legendas_negativo" (opcao por legenda; o padrao diz se o recurso existe)
# efeito negativo em todo estilo de cartão (Amanda, 2026-11-19, cartão "Efeitos da legenda"): vale o que o plano marcou,
# também no estilo que não tinha o recurso (o Elegante)
NEG_CAP = set(E.get("legendas_negativo", []))
for n, leg in enumerate(E["legendas"]):
    txt, i, j = leg[:3]
    s = W[i]["s"]
    e = W[j]["e"] + CAP["fim_extra_s"]
    if n + 1 < len(E["legendas"]):
        e = min(e, W[E["legendas"][n + 1][1]]["s"])
    _lt = _tempo_legenda(E, i, j)      # tempo puxado no Ajuste fino
    if _lt:
        s, e = _lt
    curta = e - s < 0.2          # curta de verdade (sem contar o que a palavra-chave / o título tapam)
    for x, y in blocked:
        if x <= s < y:
            s = y
        elif x > s:
            e = min(e, x)
    if e - s < 0.2:
        # legenda que some porque a palavra-chave, o texto atrás ou o título ocupam o lugar dela é o esperado: sem aviso
        # (Amanda, 2026-11-14: "o que é esse tanto de aviso?" — 3 avisos falsos em todo quadro do C0286)
        if PP is not None and curta:
            print(f"⚠️  a legenda \"{txt}\" ({s:.2f} s) passaria rápido demais na tela ({max(0, e - s):.2f} s) e ficou de fora")
        continue
    caps.append((r3(s), r3(e), (txt, n in NEG_CAP), overlaps(s, e, [(a, b) for a, b, _ in cards])))
    CAPW.append([(W[k]["s"], W[k]["e"]) for k in range(i, j + 1)])
    CAPIJ.append((i, j, leg[3] if len(leg) > 3 else None))

MAXC = CAP.get("caracteres_por_linha", 30) * CAP.get("linhas_max", 2)
for _, _, (txt, _), _ in caps:
    if len(txt) > MAXC:
        print(f"⚠️  legenda com {len(txt)} caracteres (max. {MAXC}): {txt!r} — divida com motor/legendas.py")
    if len(txt.split()) > CAP.get("palavras_max", 99):
        print(f"⚠️  legenda com {len(txt.split())} palavras (max. {CAP['palavras_max']}): {txt!r} — divida com motor/legendas.py")

topo_win = [(t["de"], t["ate"]) for t in E.get("topo_mesclado") or []]
caps = [(a, b, txt, up, overlaps(a, b, topo_win)) for a, b, txt, up in caps]

# ---------- legenda palavra por palavra (padrão basico — PLAYBOOK basico §0 e §3) ----------
# Linhas explícitas (legendas_blocos.py), destaques maiores, linha larga demais → o destaque diminui ou a linha quebra,
# bloco que não cabe entre o queixo e a margem de baixo → sobreposição leve do queixo, depois menos linhas, e a última
# palavra do bloco fica até `ultima_palavra_min_s` na tela, sem empurrar o bloco seguinte mais que
# `config.legenda_atraso_max` (a legenda nunca atrasa a fala). Margens: as do editor (config.AREA_SEGURA).
if PP is not None:
    from PIL import ImageFont
    DS = CAP.get("destaque") or {}
    PPL = CAP.get("palavras_por_linha", 3)
    XR = CAP.get("altura_x", 0.5)                         # altura do "x" / tamanho da fonte (estimativa da altura do bloco)
    SOBRE = (S.get("tela") or {}).get("sobreposicao_rosto", 0)   # quanto a legenda pode cobrir do rosto acima do queixo
    BASE_TXT = SAFE_BOTTOM - TELA.get("folga_base_texto", 0)     # legenda termina acima da margem de baixo, com folga
    TXT_L, TXT_W = TELA["seguro_esquerda"], TELA["seguro_direita"] - TELA["seguro_esquerda"]
    _FONTE = ImageFont.truetype(P.fonte_peso(CAP.get("peso", FW)), 1000)
    _TRACK = float(str(CAP.get("espacamento", "0")).replace("em", "") or 0)
    from legenda_pp import LIG_PP     # as palavras de ligação da legenda em blocos (porta única com o celular, 2026-11-19)

    def tok_de(txt, i, j):
        toks = txt.split()
        return (lambda k: toks[k - i]) if len(toks) == j - i + 1 else (lambda k: W[k]["w"].strip())

    def linhas_pp(i, j, meta):
        return (meta or {}).get("linhas") or [list(range(k, min(k + PPL, j + 1))) for k in range(i, j + 1, PPL)]

    def escala_linha(meta, n):
        """escala do destaque na linha n (a do padrão, ou menor quando a linha precisou caber na largura)"""
        e = (meta or {}).get("escalas")
        return e[n] if e and e[n] else DS.get("escala", 1)

    def largura_px(palavras):
        """largura aproximada de uma linha [(palavra, tamanho_px)], com espaçamento, espaço entre palavras e a sobra do itálico"""
        w = 0.0
        for n, (t, tam) in enumerate(palavras):
            w += _FONTE.getlength(t) / 1000 * tam + _TRACK * tam * max(0, len(t) - 1)
            if n:
                w += CAP.get("espaco_palavras", 0.25) * tam
        return w + 0.1 * palavras[-1][1]

    def ajustar_largura(c):
        """linha mais larga que a área do texto: primeiro o destaque daquela linha diminui (até `escala_min`);
        se não bastar, a linha quebra em duas (PLAYBOOK basico §0.1)"""
        i, j, meta = c["i"], c["j"], c["meta"]
        tok = tok_de(c["txt"], i, j)
        dest = set((meta or {}).get("destaques", []))
        maxw, base, emin, esc_pad = TXT_W * 1080, CAP["tamanho_px"], DS.get("escala_min", 1.4), DS.get("escala", 1)
        mede = lambda ks, e: largura_px([(tok(k), base * (e if k in dest else 1)) for k in ks])
        # a conta das linhas é a do legenda_pp (porta única: o celular das Escolhas usa a mesma, em legenda_pp.js)
        import legenda_pp
        novas, escalas = legenda_pp.ajustar_linhas(linhas_pp(i, j, meta), dest, mede,
                                                   lambda k: tok(k).strip(",.?!").lower() in LIG_PP, maxw, esc_pad, emin)
        if novas == linhas_pp(i, j, meta) and not any(escalas):
            return c
        m = dict(meta or {}); m["linhas"] = novas; m["escalas"] = escalas
        return dict(c, meta=m)

    def altura_pp(i, j, meta):
        """altura do bloco (fração da tela), conservadora: letras altas sobem ~0,72 do tamanho, perninhas descem ~0,22
        (o navegador mede o exato e nunca passa disso)"""
        dest = set((meta or {}).get("destaques", []))
        tams = [CAP["tamanho_px"] * (escala_linha(meta, n) if dest & set(ln) else 1) for n, ln in enumerate(linhas_pp(i, j, meta))]
        folga = CAP.get("folga_linhas", 0.65) * CAP["tamanho_px"] * XR
        h = 0.72 * tams[0] + sum(max(folga + XR * tams[n], 0.22 * tams[n - 1] + 0.72 * tams[n] + 3) for n in range(1, len(tams))) \
            + 0.25 * tams[-1]
        return h / 1920

    def topo_legenda(a, b, h, padrao_top):
        """topo da legenda: abaixo do queixo (+ folga); se não couber até a margem de baixo, pode subir e cobrir de leve a
        pontinha do queixo — no máximo `sobreposicao_rosto` da altura do rosto, longe da boca (PLAYBOOK basico §0)"""
        if topo_desliza(a, b, h) is not None:
            return topo_desliza(a, b, h)
        ftop, chin = face_span(a, b)
        top = max(padrao_top, chin + GAP)
        if top + h > BASE_TXT and SOBRE:
            top = max(chin - SOBRE * (chin - ftop), BASE_TXT - h)
        return round(top, 4)

    def cabe(a, b, h):
        ftop, chin = face_span(a, b)
        return chin - SOBRE * (chin - ftop) + h <= BASE_TXT

    def dividir(c):
        """bloco que não cabe abaixo do rosto → blocos menores (2 linhas, depois 1), cada um no tempo da sua fala;
        a letra mantém o tamanho (PLAYBOOK basico §0.1)"""
        a, b, i, j, meta = c["a"], c["b"], c["i"], c["j"], c["meta"]
        ls = linhas_pp(i, j, meta)
        LMAX = CAP.get("linhas_max", 3)
        if len(ls) == 1 or (len(ls) <= LMAX and cabe(a, b, altura_pp(i, j, meta))):
            return [c]
        escs = (meta or {}).get("escalas") or [None] * len(ls)
        tok = tok_de(c["txt"], i, j)
        dest, soz = set((meta or {}).get("destaques", [])), set((meta or {}).get("sozinha", []))
        for por in (LMAX, 2, 1):
            grupos = [ls[n:n + por] for n in range(0, len(ls), por)]
            egr = [escs[n:n + por] for n in range(0, len(ls), por)]
            subs = []
            for g, grupo in enumerate(grupos):
                ks = [k for ln in grupo for k in ln]
                ini = a if g == 0 else max(a, W[ks[0]]["s"])
                fim = b if g == len(grupos) - 1 else max(ini + 0.2, W[grupos[g + 1][0][0]]["s"])
                m = {"linhas": grupo, "destaques": [k for k in ks if k in dest], "sozinha": [k for k in ks if k in soz],
                     "escalas": egr[g]}
                subs.append(dict(c, a=r3(ini), b=r3(fim), txt=" ".join(tok(k) for k in ks), i=ks[0], j=ks[-1], meta=m))
            if all(cabe(s["a"], s["b"], altura_pp(s["i"], s["j"], s["meta"])) for s in subs) or por == 1:
                return subs

    pp = [dict(a=a, b=b, txt=t, neg=neg, up=up, low=low, i=i, j=j, meta=meta)
          for (a, b, (t, neg), up, low), (i, j, meta) in zip(caps, CAPIJ)]
    pp = [ajustar_largura(c) for c in pp]
    antes = len(pp)
    pp = [s for c in pp for s in dividir(c)]
    if len(pp) > antes:
        print(f"ℹ️  {len(pp) - antes} bloco(s) de legenda divididos em menos linhas (não cabiam entre o queixo e a margem de baixo)")
    # última palavra de cada bloco: fica até `ultima_palavra_min_s` nítida antes do bloco sair (na fala rápida ela piscava
    # 0,1 s), mas o bloco seguinte nunca entra mais de `config.legenda_atraso_max` depois da fala dele (Amanda, 2026-11-29:
    # "a palavra criada aparece na tela depois de eu já ter falado"); a legenda nunca adianta nem atrasa a fala.
    from config import legenda_atraso_max
    MINU, ATR = CAP.get("ultima_palavra_min_s", 0.4), legenda_atraso_max(S)
    _tapa = sorted(x for x, _ in blocked)   # palavra grande, texto atrás e título: a legenda nunca entra neles (2026-11-29)
    for n, c in enumerate(pp):
        ult = c["a"] if CAP.get("linha_inteira") else max(c["a"], W[c["j"]]["s"])
        if c["b"] < ult + MINU:
            _lim = [D, ult + MINU] + [x for x in _tapa if x >= c["b"] - 0.001]
            if n + 1 < len(pp):
                _lim.append(pp[n + 1]["a"] + ATR)
            c["b"] = r3(max(c["b"], min(_lim)))
            if n + 1 < len(pp) and pp[n + 1]["a"] < c["b"]:
                pp[n + 1]["a"] = c["b"]
                pp[n + 1]["b"] = r3(min(D, max(pp[n + 1]["b"], pp[n + 1]["a"] + 0.2)))
    from regras import fora_dos_tapados, palavras_no_tempo

    def aparar(c):
        """bloco cortado pela palavra grande, pelo texto atrás ou pelo título: mostra só as palavras faladas no tempo
        dele (Amanda, 2026-11-29: "a legenda não está casando e sincronizada com o texto que está sendo falado")"""
        ks = palavras_no_tempo([W[k]["s"] for k in range(c["i"], c["j"] + 1)], c["a"], c["b"])
        if not ks:
            return None
        i2, j2 = c["i"] + ks[0], c["i"] + ks[-1]
        if (i2, j2) == (c["i"], c["j"]):
            return c
        tok, meta = tok_de(c["txt"], c["i"], c["j"]), dict(c["meta"] or {})
        ls = linhas_pp(c["i"], c["j"], c["meta"])
        novas = [([k for k in ln if i2 <= k <= j2], e) for ln, e in zip(ls, meta.get("escalas") or [None] * len(ls))]
        novas = [(ln, e) for ln, e in novas if ln]
        meta["linhas"], meta["escalas"] = [ln for ln, _ in novas], [e for _, e in novas]
        for x in ("destaques", "sozinha"):
            meta[x] = [k for k in meta.get(x, []) if i2 <= k <= j2]
        return dict(c, i=i2, j=j2, txt=" ".join(tok(k) for k in range(i2, j2 + 1)), meta=meta)

    _pp = []
    for c in pp:   # o que mexeu nos tempos acima (divisão, última palavra, bloco empurrado) nunca entra nesses lugares
        _t = tuple(map(r3, fora_dos_tapados(c["a"], c["b"], blocked)))
        # as palavras do bloco cruzam um desses lugares (cortado aqui ou antes, no corte das legendas): só as do tempo dele
        if any(x < W[c["j"]]["e"] and y > W[c["i"]]["s"] - 0.05 for x, y in blocked):
            c = aparar(dict(c, a=_t[0], b=_t[1]))
        else:
            c = dict(c, a=_t[0], b=_t[1])
        if c:
            _pp.append(c)
    pp = [c for c in _pp if c["b"] - c["a"] >= 0.05]
    caps = [(c["a"], c["b"], (c["txt"], c["neg"]), c["up"], c["low"]) for c in pp]
    CAPIJ = [(c["i"], c["j"], c["meta"]) for c in pp]
    CAPW = [[(W[k]["s"], W[k]["e"]) for k in range(c["i"], c["j"] + 1)] for c in pp]

# ---------- HTML ----------
out, tl = [], []
add = out.append

video = "aroll_mom.mp4" if MOM else "aroll_comp.mp4" if os.path.exists(os.path.join(P.assets, "aroll_comp.mp4")) else "aroll.mp4"
# música e efeitos sonoros (Amanda, 2026-11-17: todo padrão): o motor/som.py grava o mesmo vídeo com o som novo
# (aroll_som.mp4). Vale só se foi feito em cima do vídeo-base de agora; senão, o som de sempre (com aviso).
_sj = P.path("cache/som.json")
if os.path.exists(_sj) and os.path.exists(os.path.join(P.assets, "aroll_som.mp4")):
    _so = json.load(open(_sj, encoding="utf-8"))
    if _so.get("base") == video and abs(_so.get("base_mtime", 0) - round(os.path.getmtime(os.path.join(P.assets, video)), 3)) < 0.01:
        video = "aroll_som.mp4"
    else:
        print("⚠️  o som (música/efeitos) está desatualizado: rodar motor/som.py antes (por ora, o som de sempre)")
add(f'<div id="cam" class="cam"><video id="aroll" src="assets/{video}" playsinline data-has-audio="true" '
    f'data-start="0" data-duration="{D}" data-track-index="0"></video></div>')

# ---------- posicoes pelo rosto (nada cobre o rosto) ----------
CAP_H, TITLE_H = CAP["altura"], TIT["altura"]
CAP_LARG = CAP.get("largura", "100%")

def card_h(c):
    if c["tipo"] == "noticia":
        im = cv2.imread(os.path.join(P.assets, c["arquivo"]))
        return min(CARD["altura_noticia_max"], CARD["largura"] * 1080 * im.shape[0] / im.shape[1] / 1920)
    return CARD["altura_pequeno"] if c["tipo"] == "card-pequeno" else CARD["altura"]

TC_BASE = CARD.get("tela_cheia_base", 0.55)   # (basico) mídia não vertical em tela cheia vai até aqui; a legenda fica abaixo
TC = []        # (basico) mídias que viraram tela cheia: sem rosto na tela, a legenda vai pra posição normal, embaixo da mídia
card_pos = []
for a, b, c in cards:
    if PP is not None and c["tipo"] == "tela-cheia":
        TC.append((a, b)); card_pos.append((a, b, None, 0, 1)); continue
    head = TITLE_H if T and overlaps(a, b, [(T["de"], T["ate"])]) else CAP_H
    if PP is not None and head == CAP_H:      # legenda em bloco grande: reserva o espaço do maior bloco que aparece junto
        head = max([altura_pp(i, j, m) for (x, y, *_), (i, j, m) in zip(caps, CAPIJ) if x < b and y > a] or [CAP_H])
    ch = card_h(c)
    region = place(a, b, head + GAP + ch, CARD["posicao"])
    ct = region + head + GAP
    if ct + ch > SAFE_BOTTOM:
        ch = max(CARD["altura_min"], SAFE_BOTTOM - ct)
        if PP is not None and ct + ch > SAFE_BOTTOM and S["recursos"].get("tela_cheia_se_nao_couber"):
            print(f"ℹ️  card {c['arquivo']} ({a:.1f}–{b:.1f} s) não cabe entre o rosto e a margem de baixo: vira tela cheia")
            c["tipo"] = "tela-cheia"; TC.append((a, b)); card_pos.append((a, b, None, 0, 1)); continue
    card_pos.append((a, b, region, ct, ch))

def header_top(a, b):
    for x, y, ht, *_ in card_pos:
        if a < y and b > x and ht is not None:
            return ht
    return None

CE = CARD["entrada"]
for n, ((a, b, c), (_, _, _, ct, ch)) in enumerate(zip(cards, card_pos)):
    cid = f"card{n}"
    if PP is not None and c["tipo"] == "tela-cheia":
        # mídia vertical (9:16) ocupa a tela inteira; as outras (capa, print, foto) ficam no alto da área segura, inteiras,
        # sobre fundo preto, dentro das margens das mídias do editor, e a legenda vai embaixo (PLAYBOOK basico §4)
        im = cv2.imread(os.path.join(P.assets, c["arquivo"]))
        vertical = abs(im.shape[1] / im.shape[0] - 1080 / 1920) < 0.03
        ml, mr = TELA["midia_esquerda"], TELA["midia_direita"]
        caixa = ('class="tc-cheia"' if vertical else
                 f'style="left:{ml*100:.2f}%;width:{(mr-ml)*100:.2f}%;top:{SAFE_TOP*100:.2f}%;height:{(TC_BASE-SAFE_TOP)*100:.2f}%;"')
        add(f'<div id="{cid}" class="clip" data-start="{r3(a)}" data-duration="{r3(b-a)}" data-track-index="4">'
            f'<div class="tela-cheia"><img {caixa} src="assets/{c["arquivo"]}" alt=""></div></div>')
        continue
    if c["tipo"] == "noticia":
        im = cv2.imread(os.path.join(P.assets, c["arquivo"]))
        wpx = min(CARD["largura"] * 1080, ch * 1920 * im.shape[1] / im.shape[0])
        size = f"width:{wpx / 1080 * 100:.2f}%"
    else:
        size = f"height:{ch*100:.2f}%"
        # foto com formato muito diferente do card entra inteira (regras.caixa_card): o card fica no formato dela
        im = cv2.imread(os.path.join(P.assets, c["arquivo"]))
        if im is not None:
            bw0 = (CARD["largura_pequeno"] if c["tipo"] == "card-pequeno" else CARD["largura"]) * 1080
            bw1, bh1 = regras.caixa_card(im.shape[1], im.shape[0], bw0, ch * 1920)
            if (bw1, bh1) != (bw0, ch * 1920):
                size = f"width:{bw1 / 1080 * 100:.2f}%;height:{bh1 / 1920 * 100:.2f}%"
    add(f'<div id="{cid}" class="clip card-slot" data-start="{r3(a)}" data-duration="{r3(b-a)}" data-track-index="4">'
        f'<div class="card {c["tipo"]}" style="top:{ct*100:.2f}%;{size}"><img src="assets/{c["arquivo"]}" alt=""></div></div>')
    prev_end = cards[n - 1][1] if n else -1
    if abs(prev_end - a) > 0.05:
        tl.append(f'tl.fromTo("#{cid} .card", {{opacity: 0, scale: {CE["escala_inicial"]}}}, {{opacity: 1, scale: 1, duration: {CE["duracao"]}, ease: "power2.out"}}, {r3(a)});')

COL = TIT.get("colagem")
# título que enche a largura (estilo Shelby Sapp): também sem as fotos da colagem (antes caía no título genérico, fora do
# estilo; Amanda, 2026-11-19); as linhas pela regra única regras.linhas_titulo (uma linha só enquanto a letra não fica
# pequena demais) e a letra na largura do estilo (titulo.largura_fonte, eixo wdth da fonte variável)
if T and COL and (T.get("colagem") or TIT.get("largura_alvo")):
    cw = COL["largura"]; gap = (1 - COL["quantidade"] * cw) / (COL["quantidade"] + 1)
    imgs = "".join(f'<img src="assets/{im}" alt="" style="position:absolute;left:{(gap + i*(cw+gap))*100:.2f}%;top:{COL["topo"]*100:.2f}%;'
                   f'width:{cw*100:.2f}%;height:{COL["altura"]*100:.2f}%;object-fit:cover;">' for i, im in enumerate(T.get("colagem") or []))
    texto, MAXL = " ".join(T["linhas"]), TIT.get("caracteres_por_linha", 99)
    if TIT.get("maiusculas") and not P.caixa:      # sem escolha nos Detalhes da fonte: a caixa do estilo (= a prévia)
        texto = texto.upper()
    from config import largura_texto_fn as _ltf
    _lf = _ltf(FONTE_V, TIT.get("peso"), TIT.get("largura_fonte"), TIT.get("altura_letras", 0.047) * 1920)
    # a largura que decide as linhas = a da área segura no pior caso (3 linhas), a MESMA que a prévia usa (servidor.gancho_de)
    _alvo_l = regras.largura_titulo_centrado(TELA, TIT["largura_alvo"], TIT["topo_letras"] + 3 * TIT.get("altura_letras", 0.047) * TIT.get("entrelinha_letras", 1.28))
    linhas_t = regras.linhas_titulo(texto, _lf, _alvo_l * 1080, TIT.get("uma_linha_min", 0), MAXL)
    _wd = (f"font-variation-settings:'wght' {TIT['peso']}, 'wdth' {TIT['largura_fonte']};" if TIT.get("largura_fonte") else "")
    # o título nunca passa da área segura (acima do coração do Reels, até a margem simétrica): Amanda, 2026-11-13
    _fim_t = TIT["topo_letras"] + len(linhas_t) * TIT.get("altura_letras", 0.047) * TIT.get("entrelinha_letras", 1.28)
    ALVO_T = regras.largura_titulo_centrado(TELA, TIT["largura_alvo"], _fim_t)
    if T.get("subtitulo") and len(T["subtitulo"]) > TIT.get("subtitulo_max_caracteres", 999):
        print(f"⚠️  subtitulo com {len(T['subtitulo'])} caracteres (max. {TIT['subtitulo_max_caracteres']})")
    sh = "" if TIT.get("sombra", "none") == "none" else f'text-shadow:{TIT["sombra"]};'
    sub = (f'<div class="t-fit-sub" data-alvo="{ALVO_T:.4f}" data-ref="{esc(TIT.get("subtitulo_referencia", ""))}" data-largura="{TIT["subtitulo_largura"]}" data-folga="{TIT["subtitulo_folga"]}" '
           f'style="position:absolute;left:0;right:0;text-align:center;white-space:nowrap;font-weight:{TIT["subtitulo_peso"]};{sh}">'
           f'{esc(T["subtitulo"])}</div>') if T.get("subtitulo") else ""
    mvt = f' data-mv-bloco data-a="{T["de"]}" data-b="{T["ate"]}" data-fala="0"' if MOV else ""
    add(f'<div id="titulo" class="clip titulo" data-start="{T["de"]}" data-duration="{r3(T["ate"]-T["de"])}" data-track-index="5"{mvt}>{imgs}'
        + "".join(f'<div class="t-fit{" mvw" if MOV else ""}" data-t="{r3(T["de"] + i * 0.12)}" data-d="0.6" data-n="{len(l)}" data-dest="0" data-linha="{i}" data-alvo="{ALVO_T:.4f}" data-topo="{TIT["topo_letras"]}" '
                  f'data-letras="{TIT.get("altura_letras", 0.047)}" data-entre="{TIT.get("entrelinha_letras", 1.28)}" style="position:absolute;left:0;right:0;text-align:center;'
                  f'white-space:nowrap;font-weight:{TIT["peso"]};{_wd}letter-spacing:{TIT["espacamento"]};{sh}">'
                  + (f'<span class="mvx" style="display:inline-block">{esc(l)}</span>{CUR}' if MOV else esc(l)) + '</div>' for i, l in enumerate(linhas_t))
        + f'{sub}</div>')
elif T:
    lines = "".join((f'<div class="t-line">{mv_palavra(esc(l), T["de"] + i * 0.12, 0.6)}</div>' if MOV else f'<div class="t-line">{esc(l)}</div>')
                    for i, l in enumerate(T["linhas"]))
    tt = header_top(T["de"], T["ate"])
    tt = tt if tt is not None else place(T["de"], T["ate"], TITLE_H, TIT["posicao"])
    TT_TOPO = tt
    sub = f'<div class="t-sub">{esc(T["subtitulo"])}</div>' if T.get("subtitulo") else ""
    mvt = f' data-mv-bloco data-a="{T["de"]}" data-b="{T["ate"]}" data-fala="0"' if MOV else ""
    _pd, _lw, _ = alto(tt + TITLE_H)
    add(f'<div id="titulo" class="clip titulo" data-start="{T["de"]}" data-duration="{r3(T["ate"]-T["de"])}" data-track-index="5"{mvt}'
        + (f' style="{_pd}"' if _pd else '') + '>'
        f'<div class="t-block" style="top:{tt*100:.2f}%;{f"width:min(90%, {_lw:.2f}%);" if _pd else ""}">{lines}{sub}</div></div>')

# ---------- caixa do topo (PLAYBOOK topo-livre §2) ----------
CX = S.get("caixa_topo")
CARD_FACES = ""
if FC:
    CARD_FACES = (f'@font-face {{ font-family: "Cartao"; src: url("assets/fonts/{os.path.basename(FC["arquivo"])}"); font-style: normal; }}\n'
                  f'@font-face {{ font-family: "Cartao"; src: url("assets/fonts/{os.path.basename(FC["italico"])}"); font-style: italic; }}')
if CX and E.get("caixa_topo"):
    PAL = dict(S["cartoes"]["paleta_neutra"]); PAL.update(M.get("paleta", {}))
    CT = S["cartoes"]
    GRAIN = ("background-image: repeating-radial-gradient(circle at 17% 32%, rgba(255,255,255,.03) 0 1px, transparent 1px 3px),"
             " repeating-radial-gradient(circle at 73% 61%, rgba(0,0,0,.035) 0 1px, transparent 1px 4px);") if CT.get("grao") else ""
    bw = CX["largura"] * 1080; bh = bw / CX["proporcao"]; k = bw / 713.0
    box_bottom = CX["topo"] + bh / 1920
    def cartao(it):
        m = it["modelo"]
        if m == "pedra":
            return (f'<div class="cx-in" style="background:{PAL["pedra"]};align-items:center;justify-content:center;"><div class="cx-grao" style="{GRAIN}"></div>'
                    f'<div style="position:relative;width:74%;text-align:center;color:{PAL["texto_escuro"]};font-size:{CT["tamanho_frase_px"]*k:.0f}px;line-height:1.04;">{esc(it["texto"])}</div></div>')
        if m == "carvao":
            dest = f'<span style="font-style:italic;">{esc(it["destaque"])}</span><br>' if it.get("destaque") else ""
            return (f'<div class="cx-in" style="background:radial-gradient(130% 150% at 30% 20%, #4A4540 0%, #2E2B27 55%, #1E1C1A 100%);'
                    f'align-items:center;justify-content:center;"><div class="cx-grao" style="{GRAIN}"></div>'
                    f'<div style="position:relative;width:84%;text-align:center;color:{PAL["texto_claro"]};font-size:{CT["tamanho_destaque_px"]*k*0.72:.0f}px;line-height:0.98;">'
                    f'<span style="font-size:1.4em;">{dest}</span>{esc(it["texto"])}</div></div>')
        itens = "".join(f'<div>{esc(x)}</div>' for x in it.get("itens", []))
        return (f'<div class="cx-in" style="background:{PAL["papel"]};flex-direction:column;justify-content:space-between;padding:{36*k:.0f}px {44*k:.0f}px;">'
                f'<div class="cx-grao" style="{GRAIN}"></div><div style="position:relative;">'
                f'<div style="color:{PAL["texto_escuro"]};font-size:{CT["tamanho_titulo_px"]*k:.0f}px;line-height:0.98;">{esc(it["titulo"])}</div>'
                f'<div style="margin-top:{14*k:.0f}px;width:{90*k:.0f}px;height:{3*k:.1f}px;background:{PAL["taupe"]};"></div></div>'
                f'<div style="position:relative;display:flex;justify-content:space-between;color:#4A443D;font-style:italic;font-size:{32*k:.0f}px;">{itens}</div></div>')
    for n, it in enumerate(E["caixa_topo"]):
        a, b = it["de"], it["ate"]
        inner = (f'<div class="cx-in"><img src="assets/{it["arquivo"]}" alt="" style="width:100%;height:100%;object-fit:cover;display:block;"></div>'
                 if it["tipo"] == "imagem" else cartao(it))
        add(f'<div id="cx{n}" class="clip" data-start="{r3(a)}" data-duration="{r3(b-a)}" data-track-index="3">'
            f'<div class="cx" style="left:{(1-CX["largura"])/2*100:.2f}%;top:{CX["topo"]*100:.2f}%;width:{CX["largura"]*100:.2f}%;height:{bh/1920*100:.2f}%;'
            f'border-radius:{CX["raio_px"]}px;">{inner}</div></div>')
        ftop, _ = face_span(a, b)
        if ftop < box_bottom + GAP:
            print(f"⚠️  caixa do topo {a:.2f}-{b:.2f}: topo da cabeca a {ftop*100:.0f}% (caixa termina a {box_bottom*100:.0f}%). Regravar com mais espaco acima da cabeca.")
    t0 = (T["ate"] if T else 0); itens = sorted((it["de"], it["ate"]) for it in E["caixa_topo"])
    furos = [(x1, y0) for (_, x1), (y0, _) in zip(itens, itens[1:]) if y0 - x1 > 0.05]
    if itens and itens[0][0] - t0 > 0.05: furos.insert(0, (t0, itens[0][0]))
    if itens and D - itens[-1][1] > 0.05: furos.append((itens[-1][1], D))
    for x, y in furos:
        print(f"⚠️  caixa do topo vazia de {x:.2f} a {y:.2f} (o padrao pede o topo sempre ocupado)")

import re
LIG = r"(?i)\b(pra|para|de|do|da|dos|das|que|e|o|a|os|as|um|uma|no|na|nos|nas|com|em|por|se|eu|the|to|of|and|in)\s+"
def cap_html(txt):
    h = esc(txt)
    return re.sub(LIG, lambda m: m.group(1) + "&nbsp;", h) if CAP.get("prender_ligacao") else h

def cap_pp(a, txt, i, j, meta):
    """(basico) HTML das linhas do bloco: cada palavra com o instante em que entra (data-t); a posição exata das linhas
    é feita no navegador (capLayout). "linha_inteira" (estilo simples): a linha toda entra quando a 1ª palavra é falada."""
    toks = txt.split()
    if len(toks) != j - i + 1:
        print(f"⚠️  legenda {txt!r}: {len(toks)} palavras no texto e {j - i + 1} na transcrição — usando a transcrição")
        toks = [W[k]["w"].strip() for k in range(i, j + 1)]
    dest = set((meta or {}).get("destaques", []))
    rows = []
    for nl, ln in enumerate(linhas_pp(i, j, meta)):
        e = (meta or {}).get("escalas") and meta["escalas"][nl]
        st = f' style="font-size:{e}em"' if e else ""
        ws = [f'<span class="cw{" cw-d" if k in dest else ""}"{st if k in dest else ""} '
              f'data-t="{r3(a if CAP.get("linha_inteira") else max(a, W[k]["s"]))}">{esc(toks[k - i])}</span>' for k in ln]
        rows.append(f'<div class="cap-l">{"".join(ws)}</div>')
    return "".join(rows), altura_pp(i, j, meta)

CAP_TOPO, KW_TOPO = [], []     # onde ficou cada legenda e cada palavra-chave (pro projeto do CapCut: capcut_antigo.py)
dest_t = []                    # (basico) instante de cada destaque, pra conferir a frequência
for n, (a, b, (txt, neg), up, low) in enumerate(caps):
    if PP is not None:         # legenda palavra por palavra (basico); o movimento do texto não vale aqui (ela tem o seu)
        i, j, meta = CAPIJ[n]
        inner, hc = cap_pp(a, txt, i, j, meta)
        dest_t += [W[k]["s"] for k in (meta or {}).get("destaques", [])]
        ht = header_top(a, b)
        if any(x <= a and b <= y for x, y in TC):
            top = max(CAP["posicao"] - hc / 2, TC_BASE + GAP)        # abaixo da mídia em tela cheia, nunca por cima dela
        else:
            alvo = (CAP["posicao_fundo_mesclado"] if low else CAP["posicao"]) - hc / 2
            top = ht if ht is not None else topo_legenda(a, b, hc, alvo)
        extra = ""
        if top + hc > BASE_TXT:   # nem dividido cabe entre o queixo e a margem de baixo: o rosto e a margem não cedem, a letra encolhe
            k = max(0.7, (BASE_TXT - top) / hc)
            if k == 0.7:
                print(f"⚠️  legenda {txt!r} ({a:.1f} s) não cabe entre o queixo e a margem de baixo nem encolhida a 70%")
            extra += f"font-size:{CAP['tamanho_px'] * k:.1f}px;"
            hc *= k
        _d = alto(top + hc)[2]
        extra += f"left:{TXT_L*100:.2f}%;width:{(_d - TXT_L)*100:.2f}%;"
        if ht is None and not any(x <= a and b <= y for x, y in TC):   # o bloco pronto, movido inteiro (lugar da legenda)
            top = lugar_cap(a, b, hc, top, _d)
        CAP_TOPO.append(top)
        add(f'<div id="cap{n}" class="clip cap{" cap-neg" if neg else ""}" data-start="{a}" data-duration="{r3(b-a)}" data-track-index="6">'
            f'<div class="cap-txt cap-pp" style="top:{(top + hc / 2)*100:.2f}%;{extra}">{inner}</div></div>')
        tl.append(f'capWords("#cap{n}", {b});')
        continue
    ht = header_top(a, b)
    top = ht if ht is not None else place(a, b, CAP_H, (CAP["posicao_fundo_mesclado"] if low else CAP["posicao"]) - CAP_H / 2)
    _pd, _lw, _dd = alto(top + CAP_H)                 # a largura do bloco no lugar do estilo (não muda ao mover)
    if ht is None:
        top = lugar_cap(a, b, CAP_H, top, _dd)        # o bloco pronto, movido inteiro (lugar da legenda)
    CAP_TOPO.append(top)
    corpo, mv = cap_html(txt), ""
    if MOV:      # cada palavra marcada com o tempo em que é falada (se a legenda bate com a fala)
        toks = corpo.split(" ")
        tw = CAPW[n] if len(CAPW[n]) == len(toks) else None
        corpo = " ".join(mv_palavra(w, tw[k][0] if tw else None, (tw[k][1] - tw[k][0]) if tw else 0.3) for k, w in enumerate(toks))
        mv = f' data-mv-bloco data-a="{a}" data-b="{b}" data-fala="{1 if tw else 0}"'
    add(f'<div id="cap{n}" class="clip cap{" cap-neg" if neg else ""}" data-start="{a}" data-duration="{r3(b-a)}" data-track-index="6"{mv}'
        + (f' style="{_pd}"' if _pd else '') + '>'
        f'<div class="cap-txt" style="top:{(top + CAP_H / 2)*100:.2f}%;{f"width:min({CAP_LARG}, {_lw:.2f}%);" if _pd else ""}">{corpo}</div></div>')

if PP is not None and DS and caps:
    # a palavra-chave (palavra grande na tela) também conta como destaque
    marcos = [caps[0][0]] + sorted(dest_t + [x for a, b, _ in kws for x in (a, b)]) + [caps[-1][1]]
    for x, y in zip(marcos, marcos[1:]):
        if y - x > DS.get("intervalo_max_s", 4) + 0.5:
            print(f"⚠️  {y - x:.0f} s sem palavra em destaque ({x:.1f}–{y:.1f} s); o padrão pede uma a cada {DS['intervalo_max_s']:g} s")

KS = KW["saida"]
for n, (a, b, k) in enumerate(kws):
    cid = f"kw{n}"
    rows = []
    seen_main = False
    for texto, papel, ids in k["partes"]:
        tokens = texto.split()
        main = papel == "principal"
        stack = main and len(texto) > KW["empilhar_acima_de_caracteres"]
        spans = []
        for wi, tok in zip(ids if len(ids) == len(tokens) else [ids[0]] * len(tokens), tokens):
            spans.append(f'<span class="w" data-t="{r3(W[wi]["s"])}">{esc(tok)}</span>')
        if stack:
            for s in spans:
                rows.append(f'<div class="kw-row kw-main">{s}</div>')
        else:
            align = "" if main else (" kw-after\" data-layout-allow-overflow=\"" if seen_main else " kw-before")
            rows.append(f'<div class="kw-row {"kw-main" if main else "kw-small"}{align}">{" ".join(spans)}</div>')
        seen_main = seen_main or main
    kh = sum(KW["altura_linha_principal"] if 'kw-main' in r else KW["altura_linha_pequena"] for r in rows)
    kt = place(a, b, kh, KW["posicao_fundo_mesclado"] if overlaps(a, b, topo_win) else KW["posicao"])
    KW_TOPO.append(kt)
    neg = " kw-neg" if k.get("efeito") == "negativo" else ""
    _pd, _lw, _ = alto(kt + kh)
    add(f'<div id="{cid}" class="clip kw{neg}" data-start="{r3(a)}" data-duration="{r3(b-a)}" data-track-index="7"'
        + (f' style="{_pd}"' if _pd else '') + '>'
        f'<div class="kw-block" style="top:{kt*100:.2f}%;{f"max-width:{_lw:.2f}%;" if _pd else ""}">{"".join(rows)}</div></div>')
    tl.append(f'kwWords("#{cid}"); tl.to("#{cid} .kw-block", {{opacity: 0, filter: "blur({KS["desfoque_px"]}px)", duration: {KS["duracao"]}}}, {r3(b-KS["duracao"])});')

for a, b, *_ in ZOOM["trechos"]:
    tl.append(f'tl.set(".cam", {{scale: {ZOOM["escala"]}}}, {a}); tl.set(".cam", {{scale: 1}}, {b});')
for a, b, z, an in ZF:      # zoom escolhido no storyboard: no corte dela, parado ou animado (in = chega perto, out = afasta)
    if an == "sem":
        tl.append(f'tl.set(".cam", {{scale: {z}}}, {a}); tl.set(".cam", {{scale: 1}}, {b});')
    else:
        z0, z1 = (z, round(z * (1 + _gz), 4)) if an == "in" else (round(z * (1 + _gz), 4), z)
        tl.append(f'tl.fromTo(".cam", {{scale: {z0}}}, {{scale: {z1}, duration: {r3(b - a)}, ease: "none"}}, {a}); '
                  f'tl.set(".cam", {{scale: 1}}, {b});')

L, LG = M.get("logo"), S["logo"]
USA_LOGO = bool(L) and P.p.get("logo", LG.get("padrao", True))
if USA_LOGO:
    add(f'<img id="logo" class="logo" src="assets/img/logo-escuro.png" alt="" style="opacity:{L["opacidade"]}">')
    add('<img id="logo-claro" class="logo" src="assets/img/logo-claro.png" alt="" style="opacity:0">')

for t in ((E.get("topo_mesclado") or []) if USA_LOGO else []):
    k = len(t["imagens"]); step = (t["ate"] - t["de"]) / k
    for m, img in enumerate(t["imagens"]):
        im = cv2.imread(os.path.join(P.assets, img), cv2.IMREAD_GRAYSCALE)
        h, w = im.shape
        if float(im[int(h * .05):int(h * .25), int(w * .65):].mean()) < LG["limiar_fundo_escuro"]:
            a, b = t["de"] + m * step, t["de"] + (m + 1) * step
            tl.append(f'tl.set("#logo", {{opacity: 0}}, {r3(a)}); tl.set("#logo-claro", {{opacity: {LG["opacidade_clara"]}}}, {r3(a)});'
                      f' tl.set("#logo", {{opacity: {L["opacidade"]}}}, {r3(b)}); tl.set("#logo-claro", {{opacity: 0}}, {r3(b)});')

# (basico) CSS/JS da legenda palavra por palavra: só entram na página quando o padrão usa (os outros padrões não mudam).
# As linhas ficam quase encostadas: a distância entre a base de uma linha e o topo do "x" da seguinte é `folga_linhas` ×
# a altura do "x" do texto normal, medida pelo contorno real das letras no navegador (capLayout). PLAYBOOK basico §3.
CSS_PP = JS_PP = ""
if PP is not None:
    FWJ = FW
    ent, sai = PP.get("entrada", {}), PP.get("saida")
    CSS_PP = (f"\n.cap-l {{ position: absolute; left: 50%; transform: translateX(-50%); width: max-content; white-space: nowrap; line-height: normal; }}"
              f"\n.cw {{ display: inline-block; }}\n.cw + .cw {{ margin-left: {CAP.get('espaco_palavras', 0.25)}em; }}"
              f"\n.cw-d {{ font-size: {DS.get('escala', 1)}em; color: {CORES['destaque']}; }}")
    saida_js = (f"  if (fim !== undefined) tl.to(sel + \" .cw\", {{ opacity: 0, filter: \"blur({sai.get('desfoque_px', 8)}px)\", "
                f"duration: {sai.get('duracao', 0.2)}, ease: \"power1.in\" }}, fim - {sai.get('duracao', 0.2)});\n") if sai else ""
    # o encaixe das linhas é o do motor/legenda_pp.js (porta única: o celular das Escolhas carrega o mesmo arquivo, 2026-11-19)
    _cfg_pp = json.dumps({"peso": FWJ, "fam": "Padrao", "folga_linhas": CAP.get("folga_linhas", 0.65),
                          "folga_minima": CAP.get("folga_minima", 0.06), "lim": BASE_TXT * 1920, "limTop": SAFE_TOP * 1920})
    JS_PP = (open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "legenda_pp.js"), encoding="utf-8").read() + "\n"
             f"const CFG_PP = {_cfg_pp};\n"
             "function capLayout(sel) { capLayoutPP(document.querySelector(sel + \" .cap-pp\"), CFG_PP); }\n"
             "function capWords(sel, fim) {\n"
             "  // cada palavra aparece no instante em que é falada, saindo do desfocado; as anteriores ficam\n"
             "  capLayout(sel);\n"
             "  document.querySelectorAll(sel + \" .cw\").forEach((w) => {\n"
             f"    tl.fromTo(w, {{ opacity: 0, filter: \"blur({ent.get('desfoque_px', 0)}px)\" }}, {{ opacity: 1, filter: \"blur(0px)\", duration: {ent.get('duracao', 0.12)}, ease: \"power2.out\" }}, Math.max(0, parseFloat(w.dataset.t) - {_c.legenda_entrada_antes(ent.get('duracao', 0.12))}));\n"
             "  });\n" + saida_js + "}\n")
    if TC:
        CSS_PP += ("\n.tela-cheia { position: absolute; inset: 0; background: #000; }"
                   "\n.tela-cheia img { position: absolute; object-fit: contain; }"
                   "\n.tela-cheia img.tc-cheia { inset: 0; width: 100%; height: 100%; object-fit: " + CARD.get("tela_cheia_ajuste", "cover") + "; }")

# glow em todo estilo de cartão (Amanda, 2026-11-19, cartão "Efeitos da legenda"; antes só no Elegante): projeto.json ->
# "glow": true; o estilo sem legenda.glow usa o de fábrica (config.GLOW_UNIVERSAL, posto pelo config.Projeto)
if CAP.get("glow") and P.p.get("glow"):
    CSS_PP += f"\n.cap-txt {{ text-shadow: {CAP['glow']}, {CAP['sombra']}; }}"

KE = KW["entrada"]
page = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<title>{esc(P.p.get("titulo", os.path.basename(P.dir)))}</title>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
{faces_padrao([FW, CAP.get("peso"), TIT.get("peso"), TIT.get("subtitulo_peso"), KW.get("peso")])}
{CARD_FACES}
body {{ margin: 0; background: #000; -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }}  /* a letra igual em toda tela que mostra a montagem (render, Ajuste fino, storyboard): Amanda, 2026-11-14 */
#root {{ position: relative; width: 100%; height: 100%; overflow: hidden; font-family: "Padrao", sans-serif; font-weight: {FW}; color: {CORES["texto"]}; }}
.clip {{ position: absolute; inset: 0; }}
.cam {{ position: absolute; inset: 0; transform-origin: {ZOOM["origem"]}; }}
.cam video {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
/* PLAYBOOK 4.1-4.2 — cards */
.card-slot {{ display: flex; justify-content: center; }}
.card {{ position: absolute; top: 54%; overflow: hidden; border-radius: {CARD["raio_px"]}px; box-shadow: {CARD["sombra"]}; }}
.card img {{ display: block; width: 100%; height: 100%; object-fit: cover; }}
.card.card {{ width: {CARD["largura"]*100:g}%; height: {CARD["altura"]*100:g}%; }}
.card.card-pequeno {{ width: {CARD["largura_pequeno"]*100:g}%; height: {CARD["altura_pequeno"]*100:g}%; }}
.card.noticia {{ width: {CARD["largura"]*100:g}%; height: auto; max-height: {CARD["altura_noticia_max"]*100:g}%; background: #fff; border-radius: {CARD["raio_noticia_px"]}px; }}
.card.noticia img {{ height: auto; object-fit: contain; }}
/* PLAYBOOK §1 — titulo de abertura */
.titulo {{ display: flex; justify-content: center; }}
.t-block {{ position: absolute; width: min(90%, {SEG_W:.2f}%); text-align: center; text-shadow: {TIT["sombra"]}; }}
.t-line {{ font-size: {TIT["tamanho_px"]}px; line-height: {TIT["entrelinha"]}; letter-spacing: {TIT["espacamento"]}; }}
.t-sub {{ font-size: {TIT.get("subtitulo_px", 34)}px; margin-top: 10px; opacity: .95; }}
/* PLAYBOOK §3 — legenda */
/* área segura do celular (config.AREA_SEGURA, pra todo padrão): legenda, título e palavras-chave centrados entre as margens
   seguras e nunca mais largos que elas (no celular as laterais são cortadas e a coluna de ícones cobre a direita) */
.cap, .titulo, .kw {{ padding-left: {SEG_L:.2f}%; padding-right: {SEG_R:.2f}%; box-sizing: border-box; }}
.cap {{ display: flex; justify-content: center; }}
.cap-txt {{ position: absolute; transform: translateY(-50%); width: min({CAP["largura"]}, {SEG_W:.2f}%); text-align: center; font-size: {CAP["tamanho_px"]}px;
  font-weight: {CAP.get("peso", FW)}; line-height: {CAP["entrelinha"]}; letter-spacing: {CAP["espacamento"]}; text-shadow: {CAP["sombra"]};
  {"text-wrap: balance;" if CAP.get("equilibrar_linhas") else ""} }}{CSS_PP}
/* PLAYBOOK 3.1 — palavras-chave */
.kw {{ display: flex; justify-content: center; }}
.kw-block {{ position: absolute; max-width: {SEG_W:.2f}%; display: flex; flex-direction: column; align-items: center; text-shadow: {KW["sombra"]}; color: {CORES["destaque"]}; }}
.kw-row {{ white-space: nowrap; }}
.kw-small {{ font-size: {KW["pequena_px"]}px; letter-spacing: {KW["espacamento_pequena"]}; line-height: 1.0; }}
.kw-main {{ font-size: 200px; letter-spacing: {KW["espacamento_principal"]}; line-height: 0.86; }}
.w {{ display: inline-block; }}
/* PLAYBOOK 3.1 — efeito negativo: as letras invertem as cores do video atras delas */
.kw-neg .kw-block, .cap-neg .cap-txt {{ mix-blend-mode: difference; text-shadow: none; }}
.mvcur {{ position: absolute; left: 0; top: .12em; width: .09em; height: .82em; background: currentColor; box-shadow: 0 0 10px rgba(255,255,255,.5); opacity: 0; }}
.cx {{ position: absolute; overflow: hidden; }}
.cx-in {{ position: absolute; inset: 0; display: flex; {'font-family: "Cartao", serif; ' if FC else ''}overflow: hidden; }}
.cx-grao {{ position: absolute; inset: 0; }}
.logo {{ position: absolute; top: {LG["topo"]}; right: {LG["direita"]}; width: {LG["largura"]}; height: auto; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{D}">
{chr(10).join(out)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
function fitTitle() {{
  const H = 1920;
  const ink = (el) => {{
    const cs = getComputedStyle(el);
    ctx.font = `${{cs.fontWeight}} ${{parseFloat(cs.fontSize)}}px Padrao`;
    const m = ctx.measureText(el.textContent.trim());
    return {{ fa: m.fontBoundingBoxAscent, ia: m.actualBoundingBoxAscent }};
  }};
  document.querySelectorAll(".titulo").forEach((box) => {{
    const lines = [...box.querySelectorAll(".t-fit")];
    if (!lines.length) return;
    const t0 = lines[0];
    ctx.font = `${{getComputedStyle(t0).fontWeight}} 100px Padrao`;
    const capH = ctx.measureText("H").actualBoundingBoxAscent;
    let fs = 100 * parseFloat(t0.dataset.letras) * H / capH;
    const maxW = parseFloat(t0.dataset.alvo) * 1080;
    lines.forEach((l) => {{ l.style.lineHeight = "normal"; l.style.fontSize = fs + "px"; }});
    // a largura não cresce em proporção exata com a letra: ajusta até caber (nunca passa da área segura)
    for (let v = 0; v < 4; v++) {{
      const widest = Math.max(...lines.map((l) => {{ const r = document.createRange(); r.selectNodeContents(l); return r.getBoundingClientRect().width; }}));
      if (widest <= maxW + 0.5) break;
      fs = fs * maxW / widest * 0.995; lines.forEach((l) => (l.style.fontSize = fs + "px"));
    }}
    const cap = parseFloat(t0.dataset.letras) * H * (fs / (100 * parseFloat(t0.dataset.letras) * H / capH));
    const passo = cap * parseFloat(t0.dataset.entre);
    let inkTop = parseFloat(t0.dataset.topo) * H, lastBottom = 0;
    lines.forEach((l, i) => {{
      const k = ink(l), top = inkTop + i * passo;
      l.style.top = (top - (k.fa - k.ia)) + "px";
      lastBottom = top + k.ia;
    }});
    const s = box.querySelector(".t-fit-sub");
    if (s) {{
      s.style.lineHeight = "normal"; s.style.fontSize = "100px";
      // tamanho fixo: o da frase de referência do estilo na largura dele (Amanda 2026-11-19); só diminui se não couber na
      // largura do título. Mede o texto (Range), nunca a caixa: texto curto teria a largura da tela toda no scrollWidth
      if (s.dataset.ref) {{
        const lw = () => {{ const r = document.createRange(); r.selectNodeContents(s); return r.getBoundingClientRect().width; }};
        const txt = s.textContent; s.textContent = s.dataset.ref;
        const fsu = 100 * parseFloat(s.dataset.largura) * 1080 / lw();
        s.textContent = txt; s.style.fontSize = fsu + "px";
        const mx = parseFloat(s.dataset.alvo) * 1080, w = lw();
        if (w > mx) s.style.fontSize = (fsu * mx / w) + "px";
      }} else s.style.fontSize = (100 * parseFloat(s.dataset.largura) * 1080 / s.scrollWidth) + "px";
      const ks = ink(s);
      s.style.top = (lastBottom + parseFloat(s.dataset.folga) * H - (ks.fa - ks.ia)) + "px";
    }}
  }});
}}
function fitMain() {{
  document.querySelectorAll(".kw-block").forEach((b) => {{
    const rows = b.querySelectorAll(".kw-main");
    let widest = 0;
    rows.forEach((r) => {{ r.style.fontSize = "100px"; widest = Math.max(widest, r.scrollWidth); }});
    const size = Math.max({KW["principal_min_px"]}, Math.min({KW["principal_max_px"]}, Math.floor(100 * {KW["largura_alvo_px"]} / widest)));
    rows.forEach((r) => (r.style.fontSize = size + "px"));
    tighten(b, size);
    anchor(b, size);
  }});
}}
function anchor(block, size) {{
  const mains = [...block.querySelectorAll(".kw-main")];
  const widest = Math.max(...mains.map((r) => r.offsetWidth));
  block.style.width = widest + "px";
  const first = mains[0], last = mains[mains.length - 1];
  const nudge = Math.round(size * 0.02);
  block.querySelectorAll(".kw-before").forEach((r) => {{
    r.style.alignSelf = "flex-start";
    r.style.marginLeft = ((widest - first.offsetWidth) / 2 + nudge) + "px";
  }});
  block.querySelectorAll(".kw-after").forEach((r) => {{
    if (r.offsetWidth > last.offsetWidth) {{
      r.style.alignSelf = "flex-start";
      r.style.marginLeft = ((widest - last.offsetWidth) / 2 + nudge) + "px";
    }} else {{
      r.style.alignSelf = "flex-end";
      r.style.marginRight = ((widest - last.offsetWidth) / 2 + nudge) + "px";
    }}
  }});
}}
const ctx = document.createElement("canvas").getContext("2d");
function inkBox(row) {{
  const fs = parseFloat(getComputedStyle(row).fontSize);
  ctx.font = `{FW} ${{fs}}px Padrao`;
  const m = ctx.measureText(row.textContent.trim());
  return {{ fs, fontAsc: m.fontBoundingBoxAscent, fontDesc: m.fontBoundingBoxDescent,
           inkAsc: m.actualBoundingBoxAscent, inkDesc: m.actualBoundingBoxDescent }};
}}
function tighten(block, mainSize) {{
  const gap = Math.round(mainSize * {KW["folga"]});
  block.querySelectorAll(".kw-row").forEach((row) => {{
    const k = inkBox(row);
    row.style.lineHeight = "normal";
    const top = -(k.fontAsc - k.inkAsc);
    const bottom = -(k.fontDesc - k.inkDesc);
    let mt = row === block.firstElementChild ? top : top + gap;
    const prev = row.previousElementSibling;
    if (row.classList.contains("kw-main") && prev && prev.classList.contains("kw-before")) {{
      const txt = row.textContent.trim();
      ctx.font = `{FW} ${{k.fs}}px Padrao`;
      const xAsc = ctx.measureText("x").actualBoundingBoxAscent;
      let run = "";
      for (const ch of txt) {{
        if (ctx.measureText(ch).actualBoundingBoxAscent > xAsc * 1.06) break;
        run += ch;
      }}
      const notch = run ? ctx.measureText(run).width : 0;
      if (notch > 0 && prev.offsetWidth <= notch * 0.98) {{
        const runAsc = ctx.measureText(run).actualBoundingBoxAscent;
        mt -= (k.inkAsc - runAsc);
      }}
    }}
    row.style.marginTop = mt + "px";
    row.style.marginBottom = bottom + "px";
  }});
}}
{JS_PP}function kwWords(sel) {{
  document.querySelectorAll(sel + " .w").forEach((w) => {{
    tl.fromTo(w, {{ opacity: 0, y: {KE["sobe_px"]}, filter: "blur({KE["desfoque_px"]}px)" }},
      {{ opacity: 1, y: 0, filter: "blur(0px)", duration: {KE["duracao"]}, ease: "power2.out" }}, Math.max(0, parseFloat(w.dataset.t) - {_c.legenda_entrada_antes(KE["duracao"])}));
  }});
}}
document.fonts.ready.then(() => {{
  fitMain();
  fitTitle();
  tl.set(".cam", {{ scale: 1 }}, 0);
  {(chr(10) + "  ").join(tl)}
  window.MV_MODO = {json.dumps(MOV or "")};
  {open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "movimento.js"), encoding="utf-8").read()}
  window.__timelines["main"] = tl;
}});
</script>
</body>
</html>
"""
open(P.path("composicao/index.html"), "w", encoding="utf-8").write(page)
for _av in __import__("efeitos_visuais").aplicar(P):      # efeitos dos quadros "Só você falando" (motor/efeitos_visuais.py)
    print("⚠️ ", _av)
# o lugar de cada cartão (o Ajuste fino e a prévia da aba Mídias usam) sai em toda montagem; o que o projeto do CapCut lê
# (cada texto e cada imagem no lugar em que o Studio desenha) só quando ela clica em "Baixar projeto pro CapCut": o
# motor/capcut.py remonta com VE_CAPCUT=1 (Amanda, 2026-11-22: "tudo que seja relacionado ao Capcut seja montado apenas
# caso o usuário clicar no botão")
try:      # nunca quebra a montagem: no máximo o projeto do CapCut avisa que faltam os dados
    import capcut_antigo
    _CA = dict(D=D, E=E, S=S, M=M, ZOOM=ZOOM, TELA=TELA, CORES=CORES, FONTE=FONTE_V, FONTE_MARCA=FONTE_MARCA,
               caps=caps, CAPW=CAPW, CAP_TOPO=CAP_TOPO, kws=kws, KW_TOPO=KW_TOPO, T=T,
               TT_TOPO=globals().get("TT_TOPO"), cards=cards, card_pos=card_pos, USA_LOGO=USA_LOGO, video=video)
    capcut_antigo.gravar_cartoes(P, _CA)
    if os.environ.get("VE_CAPCUT") == "1":
        capcut_antigo.exportar(P, _CA)
except Exception as e:    # noqa: BLE001
    import traceback
    traceback.print_exc()
    print(f"⚠️  dados do projeto do CapCut não saíram ({type(e).__name__}: {e})")
print(f"index.html gerado ({S['nome']} v{S['versao']} / marca {M['nome']}): {len(caps)} legendas, {len(kws)} palavras-chave, "
      f"{len(cards)} cards, {sum(len(t['imagens']) for t in E.get('topo_mesclado') or [])} imagens no fundo mesclado")
