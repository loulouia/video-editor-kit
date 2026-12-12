"""Gera composicao/index.html (HyperFrames): A COMPOSIÇÃO DE TODO ESTILO (unificação, parte 2b, 2026-12-04: "o estilo
nada mais é do que uma união de vários elementos que estão disponíveis para todos os estilos"), o Narrado também
(2026-12-04: a legenda seca na grade do travadinho e o papel por cima são valores do estilo) e o Tutorial Caderno (a folha
é uma camada, motor/caderno.py). Chamado pelo gerar.py, por cima do vídeo montado pelo motor/montar_layouts.py (o Narrado,
pelo motor/montar_narrado.py; o Caderno, pelo motor/caderno.py): aroll_comp.mp4 + cache/layouts.json (cada corte, onde
ela ficou na tela, as imagens à frente e o Cartão do estilo; "base": o vídeo da montagem numa caixa sobre uma cor, como o
quadro de cima do Caderno).

Cada elemento existe em todo estilo; o estilo só dá os valores (padrao.json) e o elemento entra quando o plano tem:
- o rosto como aparece na tela e as imagens de cada corte (layouts.json): a fonte única de tudo que desvia do rosto e das
  imagens (legenda, título, palavras em destaque);
- o Cartão do estilo: a foto ou o vídeo desenhado por cima, no lugar que a montagem calculou (regras.lugar_cartao), com os
  cantos, a sombra e a entrada do estilo; a notícia inteira no fundo branco; a tela cheia no fundo preto;
- a legenda, montada em todo estilo pelo motor/legenda_composta.py (o encaixe do estilo Amanda) com os valores do estilo
  (config.cfg_legenda) e desenhada como texto: o bloco marcado com palavras média e grande, a palavra de destaque da
  legenda em blocos, e a entrada palavra por palavra (legenda.palavra_por_palavra) como um valor.
  Lugar: o livre mais perto do centro do jeito do corte (layouts.json -> legenda_centro; ela falando: o centro do estilo),
  sem cobrir o rosto nem as imagens (regras.lugar_legenda); com imagem embaixo do rosto, em 1 linha. O lugar escolhido
  nas Escolhas (Lugar da legenda) move o bloco pronto (config.mover_bloco_legenda), menos nos quadros do Cartão do estilo (a
  legenda é parte dele) e nos com um efeito que passa atrás dela (ele ocupa o espaço acima da cabeça): ali a legenda
  fica no lugar de sempre, embaixo do queixo;
- o que tapa a legenda (o título do começo, as palavras em destaque, o texto atrás dela): a legenda nunca aparece junto;
- o título do começo, um só, com a forma dele como valor (titulo.forma: bloco, que desvia do rosto; encher, as letras
  enchem a largura, com a colagem de fotos; alto, no alto da tela), as palavras em destaque (palavras_chave), a caixa do topo,
  a logo (escura e clara), textos soltos, final preto, flash branco.
cache/textos.json: cada texto com o lugar de cada palavra (a conferência e o projeto do CapCut), em todo estilo.

edicao.json:
  "legendas": [["o que a_maioria|1 / não sabe|2", i, j], ["simples assim", i, j]]  (i, j = palavras de aroll.words.json;
               sintaxe da legenda_composta.ler: |1 média, |2 grande, "_" junta, " / " separa grupos)
  "legendas_negativo": [índices], "legenda_posicao": {"<índice>": 40}  (centro em %, opcional)
  "textos": [{"de", "ate", "texto", "estilo": "etiqueta" | "nome", "caixa": [x0, y0] (%)}]
  "titulo": {"de": 0, "ate": 4.0, "linhas": ["..."], "subtitulo"?, "colagem"?}  (o título do começo, o mesmo de todo estilo)
  "palavras_chave": [{"partes": [[texto, "principal"|"pequena", [ids]]], "segura", "efeito"?}], "texto_atras": [...]
  "flash_branco": [segundo do corte, ...], "final_preto": {"de": 88.0, "texto": "mira"}
Uso: python motor/gerar_layouts.py projetos/<video>
"""
import html, json, os, re, shutil, sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, tela_segura, tempo_legenda
import config as _c
import legenda_composta as LC
import regras

P = Projeto(sys.argv[1])
S, M = P.S, P.M
CAP = S["legenda"]
# a entrada palavra por palavra (legenda.palavra_por_palavra; os blocos vêm do legendas_texto.dividir): um valor do estilo
PP = CAP.get("palavra_por_palavra")
PP = PP if isinstance(PP, dict) else ({} if PP else None)
import legenda_divide as LD
# bloco simples nunca passa de legenda.palavras_max (Amanda, 2026-11-12): o storyboard e a montagem gravam no plano; a
# composição só lê (a mesma conta, sem gravar). Os blocos palavra por palavra já saem da divisão única (legendas_texto.dividir) assim.
E = LD.aplicado(P)[0] if PP is None else P.edicao()
W, H = 1080, 1920
D = E["duracao"]
WORDS = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
import voz   # legenda nunca antes da fala: o início de cada palavra pelo som da voz (Amanda, 2026-11-12)
WORDS = voz.alinhar(P, WORDS)
from config import aplicar_caixa
E = aplicar_caixa(E, WORDS, P.caixa)   # maiúsculas/minúsculas dos Detalhes da fonte (2026-11-18)
E = _c.caixa_palavras_chave(E, WORDS, S, P.caixa)   # sem escolha dela: as palavras grandes na caixa do estilo (2026-11-29)
E = _c.textos_do_video(P, E)       # sem legenda (2026-12-11): a porta única tira todo texto do que o vídeo desenha
if PP is not None and E.get("legendas_texto"):
    # legendas montadas sobre outro texto (transcrição corrigida depois do legendas.py): os índices das linhas e dos
    # destaques apontariam pras palavras erradas. Para e pede pra montar de novo.
    import hashlib
    if E["legendas_texto"] != hashlib.sha1("\n".join(w["w"] for w in WORDS).encode("utf-8")).hexdigest()[:12]:
        sys.exit("ERRO: o texto da transcrição mudou depois que as legendas foram montadas. Rode de novo "
                 "motor/legendas.py projetos/<slug> --gravar (com os mesmos --destaques da revisão) e depois o gerar.py.")
LAYJ = json.load(open(P.path("cache/layouts.json"), encoding="utf-8"))
TRE = LAYJ["trechos"]
# o vídeo da montagem: a tela inteira (aroll_comp.mp4) ou numa caixa sobre uma cor (layouts.json -> base)
BASE = LAYJ.get("base") or {"arquivo": "aroll_comp.mp4", "caixa": [0, 0, 1, 1]}
FONTE_V, FONTE_MARCA = P.fonte_video()   # a fonte da marca escolhida na aba Escolhas, ou a do padrão
FONTE = P.fonte_tela(S["fonte"].get("peso"))    # o arquivo que a tela desenha (itálico feito pelo motor: a cópia inclinada)
FW = S["fonte"].get("peso")
PESO_LEG = (CAP.get("composta") or {}).get("peso") or CAP.get("peso") or FW
FONTE_LEG = P.fonte_tela(PESO_LEG)              # a fonte da legenda, como a tela desenha na grossura dela
CFG = _c.cfg_legenda(S, FONTE_LEG)              # os valores do encaixe da legenda (motor/legenda_composta.py)
CORES = P.cores_video()         # texto (legenda) e destaque (palavras grandes, etiquetas); sem escolha, branco
MOV = P.p.get("movimento") if P.p.get("movimento") in ("suave", "palavra", "maquina") else None   # motor/movimento.js
# a entrada seca do estilo (legenda.entrada = "seca"; o Narrado, a legenda que soma palavra por palavra na grade do
# travadinho) não tem movimento do texto: a palavra aparece seca, como sempre foi nesse estilo
MOV = None if CAP.get("entrada") == "seca" else MOV
hexrgb = lambda h: tuple(int(h.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)) if len(h.lstrip("#")) == 6 else \
    tuple(int(c * 2, 16) for c in h.lstrip("#")[:3])
TELA = tela_segura(S)   # área segura do editor (config.AREA_SEGURA), a mesma pra todo padrão
# a sombra das letras (legenda, textos soltos, gancho, final): a do estilo, em números ou como no CSS ("0 2px 10px rgba(..)")
SOMBRA = _c.sombra_legenda(S)


def filtro_legenda(esc=1.0):
    """o filtro de cada palavra da legenda: o brilho (glow, quando ela escolhe) e a sombra do estilo"""
    sh = [f"drop-shadow({g})" for g in _c.partes_sombra(CAP["glow"])] if CAP.get("glow") and P.p.get("glow") else []
    if isinstance(CAP.get("sombra"), str):
        sh += [f"drop-shadow({g})" for g in _c.partes_sombra(CAP["sombra"])]
    elif SOMBRA.get("opacidade"):       # o estilo sem sombra na legenda (opacidade 0): nenhuma
        sh.append(f"drop-shadow(0 {SOMBRA['desce_px'] * esc:.1f}px {SOMBRA['desfoque_px'] * esc:.1f}px rgba(0,0,0,{SOMBRA['opacidade']}))")
    return f"filter:{' '.join(sh)};" if sh else ""
r3 = lambda x: round(x, 3)
esc = html.escape
LEG = os.path.join(P.assets, "leg")
shutil.rmtree(LEG, ignore_errors=True)
os.makedirs(LEG)
os.makedirs(os.path.join(P.assets, "fonts"), exist_ok=True)
FONT_FILE = os.path.basename(FONTE)
shutil.copy2(FONTE, os.path.join(P.assets, "fonts", FONT_FILE))
AVISOS = list(LAYJ.get("avisos", []))


def aviso(msg):
    AVISOS.append(msg)
    print("⚠️ ", msg)


_fontes = {}


def fonte(px, arq=None):
    """a fonte em `px`, com os eixos da fonte variável como o navegador desenha (legenda_composta.truetype): a da legenda na
    grossura da legenda, a do estilo na grossura do estilo"""
    arq = arq or FONTE
    if (arq, px) not in _fontes:
        _fontes[arq, px] = LC.truetype(arq, px, PESO_LEG if arq == FONTE_LEG else FW)
    return _fontes[arq, px]


def desenhar(txt, px, esp, com_sombra=True, cor=None, arq=None):
    """texto como imagem, letra por letra igual ao legenda_composta.desenhar; devolve (imagem RGBA, dx, dy) onde
    dx, dy = deslocamento da imagem em relação à origem do texto."""
    f = fonte(px, arq)
    pad = int(px * 0.4)
    larg = int(LC.largura(txt, f, px, esp)) + 2 * pad
    a = Image.new("L", (larg, int(px * 1.6) + 2 * pad), 0)
    d = ImageDraw.Draw(a)
    x = pad
    for ch in txt:
        d.text((x, pad), ch, font=f, fill=255)
        x += LC.avanco(f, ch) + esp * px
    im = Image.new("RGBA", a.size, (255, 255, 255, 0))
    if com_sombra:
        s = Image.new("L", a.size, 0)
        s.paste(a, (0, SOMBRA["desce_px"]))
        s = s.filter(ImageFilter.GaussianBlur(SOMBRA["desfoque_px"])).point(lambda v: int(v * SOMBRA["opacidade"]))
        im = Image.merge("RGBA", (Image.new("L", a.size, 0),) * 3 + (s,))
    rgb = hexrgb(cor or CORES["texto"])
    branco = Image.merge("RGBA", tuple(Image.new("L", a.size, v) for v in rgb) + (a,))
    im = Image.alpha_composite(im, branco)
    bb = im.getbbox() or (0, 0, 1, 1)
    return im.crop(bb), bb[0] - pad, bb[1] - pad


# o cursor da máquina de escrever nos textos de linha (título, palavras em destaque, bloco simples): o tamanho da letra
CUR = '<i class="mvcur" style="top:.12em;width:.09em;height:.82em;background:currentColor"></i>' if MOV == "maquina" else ""


def mv_palavra(txt, t=None, d=0.3, dest=0):
    """uma palavra (ou linha) marcada pro movimento do texto (motor/movimento.js)"""
    return (f'<span class="mvw" data-t="{"" if t is None else r3(t)}" data-d="{r3(d)}" data-n="{len(txt)}" data-dest="{dest}" '
            f'style="display:inline-block;position:relative"><span class="mvx" style="display:inline-block">{txt}</span>{CUR}</span>')


# ---------- a cena: o rosto como aparece na tela e as imagens de cada corte (cache/layouts.json), a fonte única ----------
def trechos_em(a, b):
    # a imagem do trecho vizinho que encosta por menos de 1 quadro não é obstáculo da legenda (Amanda, 2026-11-12)
    return [t for t in TRE if regras.ao_mesmo_tempo(t["de"], t["ate"], a, b)] or \
        [t for t in TRE if t["de"] < b and t["ate"] > a] or [min(TRE, key=lambda t: abs(t["de"] - a))]


def no_rosto(a, b):
    rs = [t["rosto_tela"] for t in trechos_em(a, b) if t.get("rosto_tela")]
    return (min(r[1] for r in rs), max(r[3] for r in rs)) if rs else None


SAFE_TOP, SAFE_BOTTOM, GAP = TELA["seguro_topo"], TELA["seguro_base"], TELA["folga_rosto"]
BASE_TXT = SAFE_BOTTOM - TELA.get("folga_base_texto", 0)     # o pé de todo texto nunca passa daqui
SEG_L, SEG_R = TELA["seguro_esquerda"] * 100, (1 - TELA["seguro_direita"]) * 100
SEG_W = 100 - SEG_L - SEG_R


def imagens_em(a, b):
    """[(topo, base)] (fração da altura) das imagens à frente e do Cartão na tela no tempo [a, b]"""
    return [(m[1], m[3]) for t in trechos_em(a, b) for m in t.get("midias_tela") or []]


def imagem_embaixo(a, b):
    """imagem embaixo do rosto no tempo [a, b] (a legenda fica em 1 linha: regra de todo estilo, 2026-11-12)"""
    rr = no_rosto(a, b)
    return bool(rr) and any(y0 >= rr[1] - 0.01 for y0, _ in imagens_em(a, b))


def alto(y_fim):
    """Acima do coração do Reels a coluna de ícones ainda não começou: o bloco que termina em y_fim (fração da altura)
    pode ir até a margem simétrica da esquerda (regras.direita_texto, Amanda 2026-11-13).
    Devolve (estilo do padding da direita, largura útil em %, fração da direita); ("", SEG_W, ...) = a margem de sempre."""
    d = regras.direita_texto(TELA, y_fim)
    if d <= TELA["seguro_direita"] + 1e-6:
        return "", SEG_W, TELA["seguro_direita"]
    r = (1 - d) * 100
    return f"padding-right:{r:.2f}%;", 100 - SEG_L - r, d


def topo_texto(a, b, h, alvo):
    """topo do título ou da palavra em destaque, de altura h (fração), que queria começar em `alvo`: o lugar do estilo
    empurrado pra baixo do queixo; sem espaço embaixo, acima do rosto (como esses textos sempre foram); nem assim, o
    lugar livre mais perto (regras.lugar_legenda, a conta de todo texto). Nunca cobre o rosto nem as imagens."""
    rr = no_rosto(a, b)
    obst = ([(rr[0] * H, rr[1] * H, True)] if rr else []) + [(y0 * H, y1 * H, False) for y0, y1 in imagens_em(a, b)]
    y_max = BASE_TXT * H - h * H
    livre = lambda y: all(y + h * H <= o0 - GAP * H + 0.5 or y >= o1 + GAP * H - 0.5 for o0, o1, _ in obst)   # (meio pixel de arredondamento)
    # o título e a palavra em destaque (o jeito validado deles): o lugar do estilo empurrado pra baixo do queixo; sem
    # espaço embaixo, acima do rosto; nem assim, o lugar livre mais perto (a conta de todo texto)
    if rr and livre(max(alvo, rr[1] + GAP) * H) and max(alvo, rr[1] + GAP) * H <= y_max:
        return round(max(alvo, rr[1] + GAP), 4)
    if rr and (rr[0] - GAP - h) * H >= SAFE_TOP * H and livre((rr[0] - GAP - h) * H):
        return round(rr[0] - GAP - h, 4)
    y, _ = regras.lugar_legenda(alvo * H, h * H, obst, SAFE_TOP * H, y_max, GAP * H)
    return round(y / H, 4)


def topo_titulo(a, b, h, alvo):
    """topo do título do começo de altura h (fração) no tempo [a, b], em toda forma dele (alto, encher, bloco): a regra só
    (regras.lugar_titulo, Amanda 2026-12-04: "Uma regra só"), com o rosto e as imagens de cada corte (layouts.json)."""
    rr = no_rosto(a, b)
    y = regras.lugar_titulo(alvo * H, h * H, (rr[0] * H, rr[1] * H) if rr else None,
                            [(y0 * H, y1 * H) for y0, y1 in imagens_em(a, b)], SAFE_TOP * H, BASE_TXT * H - h * H, GAP * H, tol=0.5)
    return round(y / H, 4)


# lugar da legenda escolhido nas Escolhas (Amanda, 2026-12-01): config.mover_bloco_legenda move o bloco pronto, só isso
from config import mover_bloco_legenda as _lugar_leg
LUG_LEG = (P.p.get("legenda_lugar"), P.p.get("legenda_desloca") or 0)
# os quadros com um efeito que passa atrás dela (camada "atras": Busca, Palavra que cai, Palavra desenhada...): o efeito
# ocupa o espaço acima da cabeça, então ali a legenda fica no lugar de sempre, embaixo do queixo (2026-12-04; mover_legenda)
import efeitos_visuais as _EV
_CAT = _EV.catalogo() if E.get("efeitos_visuais") else {}
ATRAS = [(float(x["de"]), float(x["ate"])) for x in E.get("efeitos_visuais") or []
         if isinstance(x, dict) and _CAT.get(x.get("id")) and _EV.camada(_CAT[x["id"]]) == "atras"]
# os quadros com um efeito que leva a legenda pra dentro dele (catálogo -> "tapa_legenda"; 2026-12-05, Camadas que se
# abrem): o efeito mostra as palavras do quadro, então a legenda de verdade tapa ali como no título (a que já estava na
# tela sai no começo do quadro e volta depois dele)
TAPA_EF = [(float(x["de"]), float(x["ate"])) for x in E.get("efeitos_visuais") or []
           if isinstance(x, dict) and (_CAT.get(x.get("id")) or {}).get("tapa_legenda")]


def mover_legenda(a, b, alvo, h, rr, imgs, x1c):
    """LUGAR DA LEGENDA (Amanda, 2026-12-01, pedido nomeando o estilo Amanda: "Sim, mas com cuidado para não quebrar nada
    do que já funciona ... deslocando o bloco todo de legenda para cima ou para baixo, e não mudar NADA em como ela é
    construída"): o bloco já montado e encaixado (topo `alvo` e altura `h`, em px) só é movido inteiro (config.
    mover_bloco_legenda), parando antes do rosto, das imagens (imgs, em px), da área segura e da coluna de ícones (x1c = a borda
    direita do bloco, em px). Sem a escolha nada muda; nem nos quadros em que o lugar da legenda é parte do que está na
    tela: o Cartão do estilo (a legenda logo embaixo do queixo e o cartão embaixo dela) e o efeito que passa atrás dela
    (ele ocupa o espaço acima da cabeça)."""
    # O LUGAR DA LEGENDA NUM TRECHO SÓ (Amanda, 2026-12-11, IMG_1260: "mover as legendas para cima da cabeça nesse trecho
    # do vídeo" → "Só nesse trecho"): edicao.json -> trechos[i]["legenda_lugar"] = "acima" | "embaixo" vale por cima da
    # escolha do vídeo só nos blocos cujo meio cai naquele trecho; o bloco continua montado igual, só movido inteiro
    _lt = next((t.get("legenda_lugar") for t in E.get("trechos") or [] if t["de"] <= (a + b) / 2 < t["ate"]), None)
    _lugar_v = {"acima": "acima", "embaixo": None}.get(_lt, LUG_LEG[0])
    if not (_lugar_v or LUG_LEG[1]) or any(regras.ao_mesmo_tempo(x, y, a, b) for x, y in ATRAS) \
            or any(t.get("cartao") for t in trechos_em(a, b)):
        return alvo
    g = TELA["folga_rosto"] * H
    SRn = regras.faixa_legenda(TELA, 1.0)[1] * W          # a faixa da legenda, no centro (2026-12-09)
    _livre = lambda y: (all(y * H + h <= o0 - g or y * H >= o1 + g for o0, o1 in imgs)
                        and (x1c <= SRn + 1 or regras.faixa_legenda(TELA, y + h / H)[1] * W >= x1c - 1))
    # o estilo em que ela escolhe só Cima/Baixo (config.tem_lugar_legenda = "desloca"): o "Acima da cabeça" não vale
    lugar = _lugar_v if _c.tem_lugar_legenda(S) == "completo" else None
    return _lugar_leg(alvo / H, h / H, rr[0] if rr else None, rr[1] if rr else None, lugar, LUG_LEG[1],
                      TELA["seguro_topo"], TELA["seguro_base"] - TELA.get("folga_base_texto", 0), TELA["folga_rosto"],
                      livre=_livre) * H


# ---------- legendas ----------
out, tl = [], []
TEXTOS = []   # cada texto como texto (não imagem), pra conferência e o projeto do CapCut (motor/capcut.py) -> cache/textos.json
add = out.append
# ---------- Cartão do estilo (2026-12-03; um jeito só em todo estilo, 2026-12-04): a foto ou o vídeo desenhado por cima
# do vídeo no lugar que o montar_layouts.py calculou (regras.lugar_cartao), com os cantos, a sombra e a entrada das medidas
# do estilo; a notícia inteira no fundo branco; a tela cheia no fundo preto ----------
CD = _c.cartao_do_estilo(S)
_fim_ant = -1
CSS_CARTAO = set()
def caixa_css(cx):
    x0_, y0_, x1_, y1_ = cx
    return f'left:{x0_ * 100:.2f}%;top:{y0_ * 100:.2f}%;width:{(x1_ - x0_) * 100:.2f}%;height:{(y1_ - y0_) * 100:.2f}%'


for k_, t_ in enumerate(t for t in TRE if t.get("cartao")):
    ct_ = t_["cartao"]
    tp_ = ct_.get("tipo")
    cls_ = "cartao" + (f" {tp_}" if tp_ else "")
    if tp_:
        CSS_CARTAO.add(tp_)
    fotos_ = [ct_] + list(ct_.get("mais") or [])        # uma ou várias (lado a lado), cada uma na sua caixa
    ids_ = []
    imgs_ = "".join(f'<div class="{cls_}" style="{caixa_css(f_["caixa"])}"><img src="assets/{esc(f_["arquivo"])}" alt=""></div>'
                    for f_ in fotos_ if not f_.get("video"))
    if imgs_:
        add(f'<div id="cartao{k_}" class="clip" data-start="{r3(t_["de"])}" data-duration="{r3(t_["ate"] - t_["de"])}" data-track-index="4">'
            + ('<div class="cartao-fundo"></div>' if tp_ == "tela-cheia" else "") + imgs_ + '</div>')
        ids_.append(f"#cartao{k_}")
    for q_, f_ in enumerate(f_ for f_ in fotos_ if f_.get("video")):
        # o vídeo no cartão: o tempo fica no próprio vídeo (o HyperFrames não aceita vídeo dentro de um bloco com tempo); o
        # cartão aparece e some junto com ele. Mudo: o som, se ela quis, já está na mistura do vídeo montado
        CSS_CARTAO.add("video")
        id_ = f"cartao{k_}" if not imgs_ and not q_ else f"cartao{k_}v{q_}"
        add(f'<div id="{id_}" class="cartao-v" style="opacity:0">{"<div class=\"cartao-fundo\"></div>" if tp_ == "tela-cheia" else ""}'
            f'<div class="{cls_}" style="{caixa_css(f_["caixa"])}"><video id="{id_.replace("cartao", "cartaov", 1)}" src="assets/{esc(f_["arquivo"])}" muted playsinline '
            f'data-has-audio="false" data-start="{r3(t_["de"])}" data-duration="{r3(t_["ate"] - t_["de"])}" '
            f'data-media-start="{r3(f_.get("inicio") or 0)}" data-track-index="4"></video></div></div>')
        tl.append(f'tl.set("#{id_}", {{opacity: 1}}, {r3(t_["de"])}); tl.set("#{id_}", {{opacity: 0}}, {r3(t_["ate"])});')
        ids_.append(f"#{id_}")
    if abs(_fim_ant - t_["de"]) > 0.05 and (CD.get("entrada") or {}).get("duracao") and tp_ != "tela-cheia":
        for id_ in ids_:
            tl.append(f'tl.fromTo("{id_} .cartao", {{opacity: 0, scale: {CD["entrada"]["escala_inicial"]}}}, '
                      f'{{opacity: 1, scale: 1, duration: {CD["entrada"]["duracao"]}, ease: "power2.out"}}, {r3(t_["de"])});')
    _fim_ant = t_["ate"]

# ---------- o que tapa a legenda: as palavras em destaque, o texto atrás dela e o título do começo (em todo estilo) ----------
# as palavras em destaque só no estilo que tem o recurso (config.tem_palavras_destaque; o estilo Amanda não tem: as palavras
# grandes dele são as da legenda composta), com as medidas do estilo ou as de fábrica
KW = (S.get("palavras_chave") or _c.palavras_chave_de(S)) if E.get("palavras_chave") and _c.tem_palavras_destaque(S) else None
kws = []
for k in (E.get("palavras_chave") or []) if KW else []:
    idx = [i for _, _, ids in k["partes"] for i in ids]
    kws.append((WORDS[min(idx)]["s"] - 0.05, min(D, WORDS[max(idx)]["e"] + k["segura"]), k))
# o título do começo: um título só, com a forma dele como valor (config.titulo_do_estilo: encher, bloco ou alto)
TIT = _c.titulo_do_estilo(S)
T = E.get("titulo") if isinstance(E.get("titulo"), dict) and any((E["titulo"].get("linhas") or [])) else None
T_ENCHER, T_BLOCO, T_ALTO = (bool(T) and TIT["forma"] == f for f in ("encher", "bloco", "alto"))
blocked = [(a, b) for a, b, _ in kws] + [(a["de"], a["ate"]) for a in E.get("texto_atras") or []] + \
          ([(T["de"], T["ate"])] if T and TIT.get("bloqueia_legenda", True) else []) + \
          [(x["de"], x["ate"]) for x in E.get("especiais") or [] if x.get("tipo") in ("colagem", "perfil") or x.get("contador")] + TAPA_EF
# (os momentos especiais do plano: a colagem e o print do perfil não têm legenda; na tela com o valor subindo, o valor é a
# legenda daquele momento, desenhado na montagem)
# a folha do caderno (o plano tem o esquema que o Claude escreveu pela fala, edicao.json -> caderno; os valores, padrao.json
# -> caderno): uma peça própria (motor/caderno.py) que entra como camada; o título dela e o documento em tela inteira
# tapam a legenda
FOLHA = __import__("caderno").camada(P, E, D) if E.get("caderno") and S.get("caderno") else None
if FOLHA:
    blocked += FOLHA["tapa"]
    out += FOLHA["html"]
    tl += FOLHA["tl"]

# ---------- legendas: o tempo de cada bloco (a regra de todo estilo) ----------
# começa na 1ª palavra (o vídeo que já começa falando: no 0), termina um pouco depois da última, nunca depois do começo da
# seguinte nem do fim do vídeo; o tempo puxado no Ajuste fino vale; nunca junto com o que tapa: o bloco cortado mostra só
# as palavras faladas no tempo dele (Amanda, 2026-11-29) e o que sobraria com menos de 0,2 s sai, sem aviso
NEG = set(E.get("legendas_negativo", []))
POS = {int(k): v for k, v in E.get("legenda_posicao", {}).items()}
L = E.get("legendas", [])
# o estilo com a imagem "travadinha" (travado.fps_efetivo; o Narrado): cada palavra entra no quadro da grade em que é
# falada, o mesmo relógio das imagens
_GR = (S.get("travado") or {}).get("fps_efetivo")
grade = (lambda t: r3(regras.quadro_travado_depois(t, int(_GR)))) if _GR else (lambda t: t)   # nunca antes da fala
ini = [grade(WORDS[lg[1]]["s"]) for lg in L]
# entrada seca (legenda.entrada = "seca"; o Narrado): cada palavra aparece no instante em que é falada, já no lugar final
SECA = CAP.get("entrada") == "seca"
from regras import fora_dos_tapados, palavras_no_tempo


def fichas(txt, i, j, meta):
    """[(palavra, nível, grupo, trecho)] do bloco, uma por palavra falada, ou None quando o texto não casa com a fala. O
    bloco do estilo Amanda vem marcado (|1 média, |2 grande, "_" junta, " / " separa grupos); a palavra de destaque da
    legenda em blocos (meta.destaques, legendas_texto.dividir) é grande."""
    dest = set((meta or {}).get("destaques") or [])
    if dest and len(txt.split()) == j - i + 1:     # o destaque de mais de uma palavra é um trecho só ("sem_complicação.|2")
        ws, out_ = txt.split(), []
        for k, w in enumerate(ws):
            if i + k in dest and out_ and i + k - 1 in dest:
                out_[-1] = out_[-1][:-2] + "_" + w + "|2"
            else:
                out_.append(w + "|2" if i + k in dest else w)
        txt = " ".join(out_)
    lns = [ln for ln in (meta or {}).get("linhas") or [] if ln]
    if not dest and len(lns) > 1 and " / " not in txt and len(txt.split()) == j - i + 1 and \
            sorted(k for ln in lns for k in ln) == list(range(i, j + 1)):
        # as linhas que o plano tirou dos valores do estilo (legenda.palavras_por_linha, linhas_max; a legenda em blocos):
        # cada linha é um grupo do encaixe, sem respiro extra entre eles (cfg_legenda: vao_grupos_em 0)
        ws = txt.split()
        txt = " / ".join(" ".join(ws[k - i] for k in ln) for ln in lns)
    out = []
    for gi, g in enumerate(LC.ler(txt.lower() if _c.caixa_da_legenda(CAP) == "minusculas" else txt)):
        for ti, (t, nv) in enumerate(g):
            out += [(w, nv, gi, (gi, ti)) for w in t.split()]
    return out if len(out) == j - i + 1 else None


def marcado(fs):
    """o texto marcado (sintaxe do legenda_composta.ler) de uma lista de fichas"""
    grupos, ant = [], None
    for w, nv, gi, tr in fs:
        if not grupos or gi != grupos[-1][0]:
            grupos.append((gi, []))
        it = grupos[-1][1]
        if it and it[-1][0] == tr:
            it[-1][1].append(w)
        else:
            it.append((tr, [w], nv))
    return " / ".join(" ".join("_".join(ws) + (f"|{nv}" if nv else "") if nv else " ".join(ws) for _, ws, nv in it)
                      for _, it in grupos)


caps = []          # dict(n, a, b, txt (marcado), i, j, meta, neg, low)
for n, lg in enumerate(L):
    txt, i, j = lg[:3]
    meta = lg[3] if len(lg) > 3 else None
    a = 0.0 if n == 0 and WORDS[i]["s"] < 0.3 and not _GR else grade(WORDS[i]["s"])     # o vídeo já começa falando
    b = WORDS[j]["e"] + CAP.get("fim_extra_s", 0.25)
    if n + 1 < len(L):
        b = min(b, ini[n + 1])
    b = min(b, D)
    _lt = tempo_legenda(E, i, j)      # tempo puxado no Ajuste fino (Amanda, 2026-11-18)
    if _lt:
        a, b = _lt[0], min(_lt[1], D)
    if b - a < 0.1:
        continue
    fs = fichas(txt, i, j, meta)
    txt = marcado(fs) if fs else (txt.lower() if _c.caixa_da_legenda(CAP) == "minusculas" else txt)
    a0, b0 = a, b
    for x, y in blocked:
        if x <= a < y:
            a = y
        elif x > a:
            b = min(b, x)
    if (a, b) != (a0, b0):
        if b - a < 0.2:
            continue
        ks = palavras_no_tempo([WORDS[k]["s"] for k in range(i, j + 1)], a, b) if fs else None
        if ks == []:
            continue
        if ks and len(ks) < len(fs):        # cortado pelo que tapa: só as palavras faladas no tempo dele
            fs = fs[ks[0]:ks[-1] + 1]
            i, j, txt = i + ks[0], i + ks[-1], marcado(fs)
            if ks[0]:                       # e nunca antes da fala: começa na 1ª palavra que ficou
                a = max(a, grade(WORDS[i]["s"]))
    caps.append({"n": n, "id": str(n), "a": a, "b": b, "txt": txt, "i": i, "j": j, "fs": fs, "meta": meta,
                 "neg": n in NEG})


def lugar_reservado(t):
    """o quadro em que o jeito reserva o lugar da legenda (a montagem já deixou o espaço dela): o Cartão do estilo (a
    legenda logo embaixo do queixo e o cartão embaixo dela) e os jeitos em que a montagem fixa o lugar da legenda
    (layouts.json -> leg_topo: Tela dividida, na divisão; Topo mesclado, Topo maior e Embaixo maior, logo embaixo do
    queixo; jeitos.md). Sem isso o bloco que vinha acima da cabeça do quadro de antes ficava em cima da imagem (2026-12-04)."""
    return bool(t.get("cartao")) or t.get("leg_topo") is not None


def no_corte(c):
    """UM BLOCO NUNCA ATRAVESSA O CORTE DE UM QUADRO COM LUGAR RESERVADO PRA LEGENDA (2026-12-04, regra de todo estilo):
    fora desses cortes o bloco fica num lugar só enquanto aparece (o lugar livre nos quadros que ele atravessa, como o
    estilo Amanda sempre fez); no corte em que um dos lados reserva o lugar da legenda, o bloco divide ali: as palavras
    faladas antes do corte ficam no quadro de antes, as de depois no de depois (cada parte no lugar do seu quadro); o lado
    sem nenhuma palavra só perde o pedaço de tempo; o pedaço que ficaria com menos de 0,2 s sai."""
    cortes = sorted({t["de"] for t in TRE if c["a"] + 0.001 < t["de"] < c["b"] - 0.001 and
                     any(lugar_reservado(u) for u in TRE if abs(u["de"] - t["de"]) < 0.001 or abs(u["ate"] - t["de"]) < 0.001)})
    if not cortes:
        return [c]
    out_, cur = [], c
    for x in cortes:
        if not (cur["a"] + 0.001 < x < cur["b"] - 0.001):
            continue
        ss = [WORDS[k]["s"] for k in range(cur["i"], cur["j"] + 1)]
        k = sum(1 for v in ss if v < x)            # palavras faladas antes do corte
        if not cur["fs"]:                          # o texto não casa com a fala: fica do lado em que mais se fala
            k = len(ss) if 2 * k >= len(ss) else 0
        if k == len(ss):                           # tudo antes do corte: só perde o tempo de depois
            cur = dict(cur, b=x)
            break
        if k == 0:                                 # tudo depois do corte: começa no corte (nunca antes da fala)
            cur = dict(cur, a=max(x, cur["a"]))
            continue
        out_.append(dict(cur, b=x, j=cur["i"] + k - 1, fs=cur["fs"][:k], txt=marcado(cur["fs"][:k])))
        cur = dict(cur, a=max(x, grade(WORDS[cur["i"] + k]["s"])), i=cur["i"] + k, fs=cur["fs"][k:], txt=marcado(cur["fs"][k:]))
    out_.append(cur)
    # o pedaço curto demais pra ler (menos de 0,15 s, uns 4 quadros) junta com o vizinho: nunca some palavra da legenda
    # (2026-12-04, conferência completa: "a gente parou" virava "gente parou"); o juntado atravessa o corte por esse tiquinho
    while len(out_) > 1 and min(p["b"] - p["a"] for p in out_) < 0.15:
        k = min(range(len(out_)), key=lambda q: out_[q]["b"] - out_[q]["a"])
        v = k - 1 if k == len(out_) - 1 or (k > 0 and out_[k - 1]["b"] - out_[k - 1]["a"] >= out_[k + 1]["b"] - out_[k + 1]["a"]) else k + 1
        x, y = sorted((k, v))
        fs = (out_[x]["fs"] or []) + (out_[y]["fs"] or [])
        out_[x] = dict(out_[x], b=out_[y]["b"], j=out_[y]["j"], fs=fs, txt=marcado(fs) if fs else out_[x]["txt"])
        del out_[y]
    if len(out_) > 1:
        for k_, p in enumerate(out_[1:], start=1):
            p["id"] = f'{c["id"]}c{k_}'
    return out_


_nc = [p for c in caps for p in no_corte(c)]
if len(_nc) != len(caps):
    print(f"ℹ️  {len(_nc) - len(caps)} bloco(s) de legenda divididos no corte de um quadro com lugar reservado pra legenda")
caps = _nc


def centro_do(c):
    """o centro em que o bloco quer ficar (fração): o que ela deu no Ajuste fino; no fundo mesclado, o do estilo pra ele;
    senão o do jeito do corte (layouts.json -> legenda_centro; ela falando: o centro do estilo)."""
    if c["n"] in POS:
        return POS[c["n"]] / 100
    return trechos_em(c["a"], c["a"] + 0.05)[0]["legenda_centro"]


# imagem embaixo do rosto: a legenda em 1 linha (regra de todo estilo, 2026-11-12). O bloco só de palavras pequenas que o
# encaixe põe em mais de uma linha vira um bloco por linha, cada um no tempo da sua fala (o tamanho da letra não muda); o
# bloco com palavra média ou grande fica como é (o estilo Amanda sempre foi assim), menos no quadro do Cartão do estilo: o
# lugar da legenda entre o queixo e o cartão é de 1 linha (jeitos: "com o cartão embaixo do rosto a legenda fica em 1 linha")
def em_linhas(c):
    """o bloco em blocos de 1 linha (as linhas do encaixe), cada um no tempo da sua fala"""
    lns = LC.compor(LC.ler(c["txt"]), CFG, FONTE_LEG, centro_y=960)
    if len(lns) < 2:
        return [c]
    out_, k0 = [], 0
    for nl, ln in enumerate(lns):
        nw = len(ln["txt"].split())
        fs = c["fs"][k0:k0 + nw]
        a_ = c["a"] if nl == 0 else max(c["a"], WORDS[c["i"] + k0]["s"])
        b_ = c["b"] if nl == len(lns) - 1 else max(a_ + 0.2, WORDS[c["i"] + k0 + nw]["s"])
        out_.append(dict(c, a=r3(a_), b=r3(min(b_, c["b"])), i=c["i"] + k0, j=c["i"] + k0 + nw - 1, fs=fs, txt=marcado(fs),
                         id=f'{c["id"]}l{nl}' if nl else c["id"]))
        k0 += nw
    return out_


_um = []
for c in caps:
    if not c["fs"] or not imagem_embaixo(c["a"], c["b"]) or \
            (any(f_[1] for f_ in c["fs"]) and not any(t.get("cartao") for t in trechos_em(c["a"], c["b"]))):
        _um.append(c)
    else:
        _um += em_linhas(c)
if len(_um) > len(caps):
    print(f"ℹ️  {len(_um) - len(caps)} bloco(s) de legenda em 1 linha por vez (imagem embaixo do rosto)")
caps = _um

# palavra por palavra (legenda.palavra_por_palavra: cada palavra entra quando é falada): a última palavra de cada bloco fica
# até `ultima_palavra_min_s` nítida antes do bloco sair, sem empurrar o bloco seguinte mais que
# `config.legenda_atraso_max` (a legenda nunca atrasa a fala), nem pra dentro do que tapa a legenda (Amanda, 2026-11-29)
if PP is not None:
    MINU, ATR = CAP.get("ultima_palavra_min_s", 0.4), _c.legenda_atraso_max(S)
    _tapa = sorted(x for x, _ in blocked)
    _reserv = sorted({x for t in TRE if lugar_reservado(t) for x in (t["de"], t["ate"])})   # os cortes de no_corte
    for k_, c in enumerate(caps):
        ult = c["a"] if CAP.get("linha_inteira") else max(c["a"], WORDS[c["j"]]["s"])
        if c["b"] < ult + MINU:
            _lim = [D, ult + MINU] + [x for x in _tapa + _reserv if x >= c["b"] - 0.001]     # nem pelo corte reservado
            if k_ + 1 < len(caps):
                _lim.append(caps[k_ + 1]["a"] + ATR)
            c["b"] = r3(max(c["b"], min(_lim)))
            if k_ + 1 < len(caps) and caps[k_ + 1]["a"] < c["b"]:
                caps[k_ + 1]["a"] = c["b"]
                _cr = min([x for x in _reserv if x >= caps[k_ + 1]["b"] - 0.001], default=D)    # nem pelo corte reservado
                caps[k_ + 1]["b"] = r3(min(D, _cr, max(caps[k_ + 1]["b"], caps[k_ + 1]["a"] + 0.2)))
    for c in caps:      # o que mexeu nos tempos acima nunca entra no que tapa a legenda
        c["a"], c["b"] = map(r3, fora_dos_tapados(c["a"], c["b"], blocked))
    caps = [c for c in caps if c["b"] - c["a"] >= 0.05]
# a legenda nunca passa um tiquinho do corte (regras.fim_no_corte, 2026-12-04, Amanda: "Cortar no corte"): o lugar do
# bloco é achado só nos quadros em que ele aparece de verdade
_CORTES = sorted({round(t["de"], 3) for t in TRE[1:]})
for c in caps:
    c["b"] = r3(regras.fim_no_corte(c["a"], c["b"], _CORTES, WORDS[c["j"]]["s"]))
dest_t = [WORDS[k]["s"] for c in caps for k in ((c["meta"] or {}).get("destaques") or []) if c["i"] <= k <= c["j"]]
ENT = (PP or {}).get("entrada") or {}
SAI = (PP or {}).get("saida")

# ---------- a legenda de todo estilo (2026-12-04: "todos os estilos tenham a mesma lógica de construção") ----------
# Cada bloco é montado pelo motor/legenda_composta.py, o encaixe do estilo Amanda (tamanhos, escadinha, encaixe pelo
# desenho das letras, linhas equilibradas, palavra de ligação nunca no fim da linha, letras que nunca encostam), com os
# valores do estilo (config.cfg_legenda) e desenhado como texto, no lugar livre mais perto do centro do jeito do corte.
# na legenda palavra por palavra, o bloco que não achou lugar livre (encostaria no rosto ou numa imagem) vai em 1 linha
# por vez, refeito numa 2ª passada (como ela sempre fez); o que coube fica como é. A legenda marcada do estilo Amanda fica
# como ela foi aprovada (pergunta aberta pra Amanda: os blocos dela que encostam na imagem também em 1 linha?)
# o título que fica na tela junto com a legenda (titulo.bloqueia_legenda = false; o Shelby Sapp): a legenda nunca cobre
# ele. O lugar das letras dele (título e subtítulo) é medido pela mesma conta do textos.json (motor/textos_medidos.py)
def _bloco_titulo(tit):
    """(topo, base) do título que enche a largura com os valores `tit`, em fração da altura: as fotos da colagem, as linhas
    e o subtítulo, medidos pela mesma conta do textos.json (motor/textos_medidos.py)"""
    import textos_medidos as _TM
    _tt = _TM.medir(P, dict(D=D, E=dict(E, texto_atras=None), S=S, M=M, TELA=TELA, CORES=CORES,
                            FONTE=FONTE_V, WORDS=WORDS, kws=[], KW=None, KW_TOPO=[], T=T, TIT=tit, TT_TOPO=None, USA_LOGO=False))[0]
    ps = [q for x in _tt if x.get("de") == T["de"] and x.get("ate") == T["ate"] for q in x.get("palavras") or []]
    if not ps:
        return None
    col = tit.get("colagem") if T.get("colagem") else None
    return min([q["y"] / H for q in ps] + ([col["topo"]] if col else [])), max(q["y"] + q["h"] for q in ps) / H


if T_ENCHER:
    # o título que enche a largura anda inteiro (as fotos da colagem, as linhas e o subtítulo, um bloco só) pela regra só
    # do título (topo_titulo). Mais baixo, a largura dele pode mudar (os ícones do Reels) e as linhas também: mede de novo
    # no lugar novo até ficar parado
    _bl = _bloco_titulo(TIT)
    if _bl:
        _alvo = round(_bl[0], 4)
        for _ in range(4):
            _dy = topo_titulo(T["de"], T["ate"], _bl[1] - _bl[0], _alvo) - round(_bl[0], 4)
            if abs(_dy) <= 1e-4:
                break
            TIT = dict(TIT, topo_letras=round(TIT["topo_letras"] + _dy, 4))
            if TIT.get("colagem"):
                TIT["colagem"] = dict(TIT["colagem"], topo=round(TIT["colagem"]["topo"] + _dy, 4))
            _bl = _bloco_titulo(TIT)
TIT_TELA = []        # (de, ate, topo, base) em px
if T_ENCHER and not TIT.get("bloqueia_legenda", True):
    import textos_medidos as _TM
    _tt = _TM.medir(P, dict(D=D, E=dict(E, texto_atras=None), S=S, M=M, TELA=TELA, CORES=CORES,
                            FONTE=FONTE_V, WORDS=WORDS, kws=[], KW=None, KW_TOPO=[], T=T, TIT=TIT, TT_TOPO=None, USA_LOGO=False))[0]
    _ps = [q for x in _tt for q in x.get("palavras") or []]
    if _ps:
        TIT_TELA.append((T["de"], T["ate"], min(q["y"] for q in _ps), max(q["y"] + q["h"] for q in _ps)))
_n0 = (len(out), len(tl), len(TEXTOS), len(AVISOS))
for _passo in range(2):
    del out[_n0[0]:], tl[_n0[1]:], TEXTOS[_n0[2]:], AVISOS[_n0[3]:]
    _apertados = set()
    for c in caps:
        n, a, b, txt, i, j = c["n"], c["a"], c["b"], c["txt"], c["i"], c["j"]
        cid = c["id"]          # o nome do bloco na página (as partes de um bloco dividido, cada uma com o seu)
        grupos = LC.ler(txt)
        composto = any(nv for g in grupos for _, nv in g)
        bloco = LC.compor(grupos, CFG, FONTE_LEG, centro_y=960)
        neg = c["neg"]
        pecas = []      # (imagem, x, y, ordem da palavra)
        DXY = {}        # deslocamento do desenho em relação à origem do texto, por palavra (põe o texto no mesmo lugar)
        LINHA = {}      # a linha de cada palavra (a entrada linha por linha)
        ordem = 0
        for nl, ln in enumerate(bloco):
            f = fonte(ln["px"], FONTE_LEG)
            x = ln["x"]
            palavra, x_ini = "", x
            for ch in ln["txt"] + " ":
                if ch == " ":
                    if palavra:
                        im, dx, dy = desenhar(palavra, ln["px"], ln["esp"], not neg,
                                              CORES["destaque"] if ln.get("nivel") == 2 and not neg else None, FONTE_LEG)   # palavra grande = destaque
                        pecas.append((im, x_ini + dx, ln["y"] + dy, ordem, ln.get("nivel"), palavra, ln["px"], ln["y"]))   # último: topo do texto (origem da linha)
                        DXY[ordem] = (dx, ln["esp"])
                        LINHA[ordem] = nl
                        ordem += 1
                    palavra = ""
                    x += LC.avanco(f, ch) + ln["esp"] * ln["px"]
                    x_ini = x
                    continue
                palavra += ch
                x += LC.avanco(f, ch) + ln["esp"] * ln["px"]
        # área segura do celular (Amanda, 2026-11-11): o bloco nunca encosta nas laterais cortadas nem embaixo da coluna de
        # ícones à direita (config.AREA_SEGURA, igual pra todo padrão; fração da largura). Bloco mais largo que a área:
        # diminui por igual (as imagens das palavras), centralizado na área segura; nunca cortado
        # acima do coração do Reels a coluna de ícones ainda não começou: o bloco que fica todo acima dela pode ir até a
        # margem simétrica da esquerda (regras.direita_texto, Amanda 2026-11-13). Tenta primeiro com a margem do lugar do
        # layout; se o bloco acabar descendo até os ícones, encaixa de novo com a margem dos ícones.
        # a legenda fica SEMPRE no centro exato da tela, com a largura de hoje (regras.faixa_legenda, 2026-12-09)
        centro = centro_do(c)
        h0 = max(pc[2] + pc[0].height for pc in pecas) - min(pc[2] for pc in pecas)
        SL, SR = (v * W for v in regras.faixa_legenda(TELA, centro + h0 / 2 / H))
        SLn, SRn = (v * W for v in regras.faixa_legenda(TELA, 1.0))       # do coração pra baixo
        pecas0 = pecas
        ESC = 1.0
        for _vez in range(2):
            pecas = pecas0
            ESC = 1.0
            x0b, x1b = min(pc[1] for pc in pecas), max(pc[1] + pc[0].width for pc in pecas)
            if x0b < SL - 1 or x1b > SR + 1:
                esc_ = min(1.0, (SR - SL) / (x1b - x0b))
                ESC = esc_
                cxb, cyb = (x0b + x1b) / 2, (min(pc[2] for pc in pecas) + max(pc[2] + pc[0].height for pc in pecas)) / 2
                novos = []
                for im, x, y, o, nv, pal, px, oy in pecas:
                    if esc_ < 0.999:
                        im = im.resize((max(1, round(im.width * esc_)), max(1, round(im.height * esc_))), Image.LANCZOS)
                    novos.append((im, cxb + (x - cxb) * esc_, cyb + (y - cyb) * esc_, o, nv, pal, px * esc_, cyb + (oy - cyb) * esc_))
                nx0, nx1 = min(pc[1] for pc in novos), max(pc[1] + pc[0].width for pc in novos)
                desl = (SL - nx0) if nx0 < SL else (SR - nx1) if nx1 > SR else 0
                pecas = [(im, round(x + desl, 2), y, o, nv, pal, px, oy) for im, x, y, o, nv, pal, px, oy in novos]
            topo = min(pc[2] for pc in pecas)
            base = max(pc[2] + pc[0].height for pc in pecas)
            h = base - topo
            alvo = centro * H - h / 2
            # nada embaixo da legenda que importa (Amanda, 2026-11-12): ela não cobre o rosto NEM as imagens à frente
            # (caixas que o montar_layouts.py mediu na tela, "midias_tela") e termina acima da margem de baixo da área segura,
            # com folga (config.AREA_SEGURA → folga_base_texto). Escolhe a posição livre mais perto da do layout.
            # no quadro do Cartão do estilo a montagem já deixou o lugar da legenda entre o queixo e o cartão, com as folgas:
            # ali a legenda só precisa caber nele (a sombra das letras pode passar da linha)
            g = 0 if any(t.get("cartao") for t in trechos_em(a, b)) else TELA["folga_rosto"] * H
            y_min = TELA["seguro_topo"] * H
            y_max = (TELA["seguro_base"] - TELA.get("folga_base_texto", 0)) * H - h
            x0c, x1c = min(pc[1] for pc in pecas), max(pc[1] + pc[0].width for pc in pecas)
            obst = []
            rr = no_rosto(a, b)
            if rr:
                obst.append((rr[0] * H, rr[1] * H, True))
            for tr in trechos_em(a, b):
                for mx0, my0, mx1, my1 in tr.get("midias_tela") or []:
                    if mx0 * W < x1c and mx1 * W > x0c:
                        obst.append((my0 * H, my1 * H, False))
            obst += [(y0_, y1_, False) for ta_, tb_, y0_, y1_ in TIT_TELA if regras.ao_mesmo_tempo(ta_, tb_, a, b)]   # nem o título
            prob = None
            if n not in POS:
                alvo, prob = regras.lugar_legenda(alvo, h, obst, y_min, y_max, g)   # motor/regras.py (testado)
            else:
                alvo = min(max(alvo, y_min), y_max)
            if SR > SRn + 1 and (x1c > SRn + 1 or x0c < SLn - 1) and regras.faixa_legenda(TELA, (alvo + h) / H)[1] * W < SR - 1:
                SL, SR = SLn, SRn          # desceu até os ícones: a faixa de lá, no centro, e encaixa de novo
                continue
            break
        if prob and c["fs"] and _passo == 0 and PP is not None:
            _apertados.add(id(c))          # com imagem embaixo do rosto e sem lugar livre: em 1 linha (2ª passada)
        if prob:
            aviso(f"legenda {n} {a:.2f}-{b:.2f} \"{txt}\": sem lugar livre — encostou {'na imagem' if prob == 'imagem' else 'no rosto'}")
        if n not in POS:          # o lugar escolhido nas Escolhas move o bloco pronto (mover_legenda)
            alvo = mover_legenda(a, b, alvo, h, rr, [(o0, o1) for o0, o1, r in obst if not r], x1c)
        dy = alvo - topo
        timing = None
        if composto or PP is not None or SECA:          # as palavras entram quando são faladas
            if ordem == j - i + 1 and PP is not None:
                _pri = {}
                for o_ in range(ordem):
                    _pri.setdefault(LINHA[o_], o_)
                timing = [max(a, WORDS[i + (_pri[LINHA[k]] if CAP.get("linha_inteira") else k)]["s"]) for k in range(ordem)]
            elif ordem == j - i + 1:
                timing = [grade(WORDS[i + k]["s"]) for k in range(ordem)]
            else:
                aviso(f"legenda {n} \"{txt}\": {ordem} palavras na legenda × {j - i + 1} na fala — entra inteira")
        imgs = []
        casa = ordem == j - i + 1          # cada imagem é uma palavra falada: dá pra saber o tempo de cada uma
        for im, x, y, o, nv, pal, px, oy in pecas:
            # a palavra é TEXTO (Amanda, 2026-12-03): o desenho acima só mede o lugar, pela mesma conta de sempre. Ela fica numa
            # caixa do tamanho e no lugar desse desenho (o movimento anima a caixa: centro do zoom, revelação da máquina,
            # cursor), com o texto sentado na linha de base lá dentro, a mesma no desenho e no navegador
            _dx, _esp = DXY.get(o, (0, 0))
            _cor = CORES["destaque"] if nv == 2 and not neg else CORES["texto"]
            _base = oy + dy + fonte(px / ESC, FONTE_LEG).getmetrics()[0] * ESC
            _fil = "" if neg else filtro_legenda(ESC)
            _top = round(y + dy)
            _svg = (f'<svg class="wt" width="1" height="1" style="left:{-_dx * ESC:.2f}px;top:{_base - _top:.2f}px;overflow:visible;{_fil}">'
                    f'<text x="0" y="0" font-size="{px:.2f}" letter-spacing="{_esp * px:.2f}" fill="{_cor}">{esc(pal)}</text></svg>')
            _caixa = f'style="left:{x}px;top:{_top}px;width:{im.width}px;height:{im.height}px"'
            if MOV:   # movimento do texto (motor/movimento.js): a palavra vira um bloco com tempo, duração, letras e destaque
                tw = WORDS[i + o] if casa else None
                cur = (f'<i class="mvcur" style="width:{max(5, round(px * 0.09))}px;height:{round(im.height * 0.8)}px;'
                       f'top:{round(im.height * 0.1)}px"></i>') if MOV == "maquina" else ""
                imgs.append(f'<span class="w mvw" id="c{cid}w{o}" data-t="{r3(tw["s"]) if tw else ""}" '
                            f'data-d="{r3(tw["e"] - tw["s"]) if tw else 0.3}" data-n="{len(pal)}" data-dest="{1 if nv == 2 else 0}" '
                            f'{_caixa}><span class="mvx wtx">{_svg}</span>{cur}</span>')
            else:
                imgs.append(f'<span class="w wtx" id="c{cid}w{o}" {_caixa}>{_svg}</span>')
                if timing and PP is not None:      # palavra por palavra: sai do desfocado no instante em que é falada
                    _du = ENT.get("duracao", 0.12)
                    tl.append(f'tl.fromTo("#c{cid}w{o}", {{ opacity: 0, filter: "blur({ENT.get("desfoque_px", 0)}px)" }}, '
                              f'{{ opacity: 1, filter: "blur(0px)", duration: {_du}, ease: "power2.out" }}, '
                              f'{r3(max(0, timing[o] - _c.legenda_entrada_antes(_du)))});')
                elif timing and o and timing[o] > a + 0.02:
                    tl.append(f'tl.set("#c{cid}w{o}", {{opacity: 0}}, {r3(a)}); tl.set("#c{cid}w{o}", {{opacity: 1}}, {r3(min(timing[o], b - 0.05))});')
        TEXTOS.append({"tipo": "legenda", "n": n, "de": r3(a), "ate": r3(b), "negativo": neg,
                       "palavras": [{"txt": pal, "x": round(x, 1), "y": round(y + dy, 1), "w": im.width, "h": im.height,
                                     "px": round(px, 1), "grande": nv == 2, "oy": round(oy + dy, 1),
                                     "cor": CORES["destaque"] if nv == 2 and not neg else CORES["texto"],
                                     "t": r3(timing[o]) if timing and o < len(timing) else None}
                                    for im, x, y, o, nv, pal, px, oy in pecas]})
        if timing and PP is not None and SAI and not MOV:
            tl.append(f'tl.to("#cap{cid} .w", {{ opacity: 0, filter: "blur({SAI.get("desfoque_px", 8)}px)", '
                      f'duration: {SAI.get("duracao", 0.2)}, ease: "power1.in" }}, {r3(max(a, b - SAI.get("duracao", 0.2)))});')
        mv = f' data-mv-bloco data-a="{r3(a)}" data-b="{r3(b)}" data-fala="{1 if timing else 0}"' if MOV else ""
        # o encaixe pelo desenho das letras (legenda_composta) põe palavras dentro da caixa da vizinha de propósito (o "num"
        # no vão do "h" de "hospital"): todo bloco avisa a conferência do HyperFrames que a sobreposição dentro dele é
        # desenhada (2026-12-04, conserto: o preview do Elegante parava em "hyperframes check falhou" por isso). O rosto,
        # as imagens e o título continuam conferidos pela conferência do editor (conferir_video.py)
        add(f'<div id="cap{cid}" class="clip cap{" neg" if neg else ""}" data-start="{r3(a)}" data-duration="{r3(b - a)}" '
            f'data-track-index="6" data-layout-allow-overlap{mv}>{"".join(imgs)}</div>')
    if not _apertados:
        break
    caps = [x for c in caps for x in (em_linhas(c) if id(c) in _apertados else [c])]

DS = CAP.get("destaque") or {}
if PP is not None and DS and caps:
    # a palavra-chave (palavra grande na tela) também conta como destaque
    marcos = [caps[0]["a"]] + sorted(dest_t + [x for a, b, _ in kws for x in (a, b)]) + [caps[-1]["b"]]
    for x, y in zip(marcos, marcos[1:]):
        if y - x > DS.get("intervalo_max_s", 4) + 0.5:
            print(f"⚠️  {y - x:.0f} s sem palavra em destaque ({x:.1f}–{y:.1f} s); o padrão pede uma a cada {DS['intervalo_max_s']:g} s")

# ---------- título do começo (o mesmo plano em todo estilo; o jeito dele é do estilo) ----------
TT_TOPO = None
COL = TIT.get("colagem")
if T_ENCHER:
    # título que enche a largura (titulo.largura_alvo; estilo Shelby Sapp): também sem as fotos da colagem (Amanda,
    # 2026-11-19); as linhas pela regra única regras.linhas_titulo (uma linha só enquanto a letra não fica pequena demais)
    # e a letra na largura do estilo (titulo.largura_fonte, eixo wdth da fonte variável)
    cw = (COL or {}).get("largura", 0); gap = (1 - (COL or {}).get("quantidade", 0) * cw) / ((COL or {}).get("quantidade", 0) + 1)
    imgs = "" if not COL else "".join(f'<img src="assets/{im}" alt="" style="position:absolute;left:{(gap + i*(cw+gap))*100:.2f}%;top:{COL["topo"]*100:.2f}%;'
                   f'width:{cw*100:.2f}%;height:{COL["altura"]*100:.2f}%;object-fit:cover;">' for i, im in enumerate(T.get("colagem") or []))
    texto, MAXL = " ".join(T["linhas"]), TIT.get("caracteres_por_linha", 99)
    if not P.caixa:      # sem escolha nos Detalhes da fonte: a caixa do título do estilo (titulo.caixa; = a prévia)
        texto = _c.caixa_txt(texto, _c.caixa_do_titulo(TIT))
    _lf = _c.largura_texto_fn(FONTE_V, TIT.get("peso"), TIT.get("largura_fonte"), TIT.get("altura_letras", 0.047) * 1920)
    # a largura que decide as linhas = a da área segura no pior caso (3 linhas), a MESMA que a prévia usa (servidor.titulo_de)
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
elif T_BLOCO:
    # título em bloco (titulo.tamanho_px), no lugar livre mais perto do do estilo (titulo.posicao = o topo)
    TITLE_H = TIT["altura"]
    lines = "".join((f'<div class="t-line">{mv_palavra(esc(l), T["de"] + i * 0.12, 0.6)}</div>' if MOV else f'<div class="t-line">{esc(l)}</div>')
                    for i, l in enumerate(T["linhas"]))
    tt = topo_titulo(T["de"], T["ate"], TITLE_H, TIT["posicao"])
    TT_TOPO = tt
    sub = f'<div class="t-sub">{esc(T["subtitulo"])}</div>' if T.get("subtitulo") else ""
    mvt = f' data-mv-bloco data-a="{T["de"]}" data-b="{T["ate"]}" data-fala="0"' if MOV else ""
    _pd, _lw, _ = alto(tt + TITLE_H)
    add(f'<div id="titulo" class="clip titulo" data-start="{T["de"]}" data-duration="{r3(T["ate"]-T["de"])}" data-track-index="5"{mvt}'
        + (f' style="{_pd}"' if _pd else '') + '>'
        f'<div class="t-block" style="top:{tt*100:.2f}%;{f"width:min(90%, {_lw:.2f}%);" if _pd else ""}">{lines}{sub}</div></div>')

# ---------- o cartão de frase no jeito Caixa no topo (LCT; 2026-12-05, "Virar um jeito da lista") ----------
# A foto da caixa a montagem cola (um jeito como os outros); o cartão de frase (o trecho tem cartao_frase) a composição
# desenha na caixa do estilo (config.caixa_do_topo), com a paleta e os tamanhos do estilo (config.cartao_frase_de).
FRASES = [t for t in E.get("trechos") or [] if t.get("layout") == "LCT" and isinstance(t.get("cartao_frase"), dict)]
FC = S.get("fonte_cartoes")
CARD_FACES = ""
CX = _c.caixa_do_topo(S) if FRASES else None
if FRASES:
    if FC:
        for k in ("arquivo", "italico"):
            shutil.copy2(P.padrao(FC[k]), os.path.join(P.assets, "fonts", os.path.basename(FC[k])))
        CARD_FACES = (f'@font-face {{ font-family: "Cartao"; src: url("assets/fonts/{os.path.basename(FC["arquivo"])}"); font-style: normal; }}\n'
                      f'@font-face {{ font-family: "Cartao"; src: url("assets/fonts/{os.path.basename(FC["italico"])}"); font-style: italic; }}')
    CT = _c.cartao_frase_de(S)
    PAL = dict(CT["paleta_neutra"]); PAL.update(M.get("paleta", {}))
    GRAIN = ("background-image: repeating-radial-gradient(circle at 17% 32%, rgba(255,255,255,.03) 0 1px, transparent 1px 3px),"
             " repeating-radial-gradient(circle at 73% 61%, rgba(0,0,0,.035) 0 1px, transparent 1px 4px);") if CT.get("grao") else ""
    bw = CX["largura"] * 1080; bh = bw / CX["proporcao"]; k = bw / CT["largura_base_px"]
    dg, mg, tr_ = CT["carvao_degrade"], CT["margem_px"], CT["traco_px"]

    def cartao_frase(it):
        m = it.get("modelo")
        if m == "pedra":
            return (f'<div class="cx-in" style="background:{PAL["pedra"]};align-items:center;justify-content:center;"><div class="cx-grao" style="{GRAIN}"></div>'
                    f'<div style="position:relative;width:74%;text-align:center;color:{PAL["texto_escuro"]};font-size:{CT["tamanho_frase_px"]*k:.0f}px;line-height:1.04;">{esc(it["texto"])}</div></div>')
        if m == "carvao":
            dest = f'<span style="font-style:italic;">{esc(it["destaque"])}</span><br>' if it.get("destaque") else ""
            return (f'<div class="cx-in" style="background:radial-gradient(130% 150% at 30% 20%, {dg[0]} 0%, {dg[1]} 55%, {dg[2]} 100%);'
                    f'align-items:center;justify-content:center;"><div class="cx-grao" style="{GRAIN}"></div>'
                    f'<div style="position:relative;width:84%;text-align:center;color:{PAL["texto_claro"]};font-size:{CT["tamanho_destaque_px"]*k*0.72:.0f}px;line-height:0.98;">'
                    f'<span style="font-size:1.4em;">{dest}</span>{esc(it["texto"])}</div></div>')
        itens = "".join(f'<div>{esc(x)}</div>' for x in it.get("itens", []))
        return (f'<div class="cx-in" style="background:{PAL["papel"]};flex-direction:column;justify-content:space-between;padding:{mg[0]*k:.0f}px {mg[1]*k:.0f}px;">'
                f'<div class="cx-grao" style="{GRAIN}"></div><div style="position:relative;">'
                f'<div style="color:{PAL["texto_escuro"]};font-size:{CT["tamanho_titulo_px"]*k:.0f}px;line-height:0.98;">{esc(it["titulo"])}</div>'
                f'<div style="margin-top:{CT["vao_traco_px"]*k:.0f}px;width:{tr_[0]*k:.0f}px;height:{tr_[1]*k:.1f}px;background:{PAL["taupe"]};"></div></div>'
                f'<div style="position:relative;display:flex;justify-content:space-between;color:{CT["cor_itens"]};font-style:italic;font-size:{CT["itens_px"]*k:.0f}px;">{itens}</div></div>')
    for n, t in enumerate(FRASES):
        a, b = t["de"], t["ate"]
        add(f'<div id="cx{n}" class="clip" data-start="{r3(a)}" data-duration="{r3(b-a)}" data-track-index="3">'
            f'<div class="cx" style="left:{CX["caixa"][0]:.2f}%;top:{CX["caixa"][1]:.2f}%;width:{CX["caixa"][2]-CX["caixa"][0]:.2f}%;height:{CX["caixa"][3]-CX["caixa"][1]:.2f}%;'
            f'border-radius:{CX["raio_px"]}px;">{cartao_frase(t["cartao_frase"])}</div></div>')

# ---------- palavras em destaque (palavras_chave: a palavra grande na tela; PLAYBOOK 3.1) ----------
KW_TOPO = []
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
            spans.append(f'<span class="w" data-t="{r3(WORDS[wi]["s"])}">{esc(tok)}</span>')
        if stack:
            for s_ in spans:
                rows.append(f'<div class="kw-row kw-main">{s_}</div>')
        else:
            align = "" if main else (" kw-after\" data-layout-allow-overflow=\"" if seen_main else " kw-before")
            rows.append(f'<div class="kw-row {"kw-main" if main else "kw-small"}{align}">{" ".join(spans)}</div>')
        seen_main = seen_main or main
    kh = sum(KW["altura_linha_principal"] if 'kw-main' in r else KW["altura_linha_pequena"] for r in rows)
    kt = topo_texto(a, b, kh, KW["posicao"])
    KW_TOPO.append(kt)
    neg = " kw-neg" if k.get("efeito") == "negativo" else ""
    _pd, _lw, _ = alto(kt + kh)
    add(f'<div id="{cid}" class="clip kw{neg}" data-start="{r3(a)}" data-duration="{r3(b-a)}" data-track-index="7"'
        + (f' style="{_pd}"' if _pd else '') + '>'
        f'<div class="kw-block" style="top:{kt*100:.2f}%;{f"max-width:{_lw:.2f}%;" if _pd else ""}">{"".join(rows)}</div></div>')
    KS = KW["saida"]
    tl.append(f'kwWords("#{cid}"); tl.to("#{cid} .kw-block", {{opacity: 0, filter: "blur({KS["desfoque_px"]}px)", duration: {KS["duracao"]}}}, {r3(b-KS["duracao"])});')

# ---------- logo (logo da marca; a clara onde a imagem do alto é escura) ----------
LGO, LG = M.get("logo"), S.get("logo") if isinstance(S.get("logo"), dict) else None
USA_LOGO = _c.usa_logo(S, M, P.p)          # a logo: a marca tem, o estilo tem o lugar e o recurso (sempre ou marcado por ela)
if USA_LOGO:
    os.makedirs(os.path.join(P.assets, "img"), exist_ok=True)
    for k in ("escuro", "claro"):
        shutil.copy2(P.marca(LGO[k]), os.path.join(P.assets, "img", f"logo-{k}.png"))
    add(f'<img id="logo" class="logo" src="assets/img/logo-escuro.png" alt="" style="opacity:{LGO["opacidade"]}">')
    add('<img id="logo-claro" class="logo" src="assets/img/logo-claro.png" alt="" style="opacity:0">')
    for a, b in _c.janelas_logo_clara(E, P.assets, LG["limiar_fundo_escuro"]):     # a conta única
        tl.append(f'tl.set("#logo", {{opacity: 0}}, {r3(a)}); tl.set("#logo-claro", {{opacity: {LG["opacidade_clara"]}}}, {r3(a)});'
                  f' tl.set("#logo", {{opacity: {LGO["opacidade"]}}}, {r3(b)}); tl.set("#logo-claro", {{opacity: 0}}, {r3(b)});')

# ---------- textos soltos ----------
TX = S.get("textos", {})
for n, t in enumerate(E.get("textos", [])):
    st = TX.get(t.get("estilo", "nome"), {})
    x0, y0 = t.get("caixa", [5, 20])[:2]
    if st.get("fundo") and CORES["escolhido"]:      # etiqueta: o fundo vira a cor de destaque do vídeo
        st = dict(st, fundo=CORES["destaque"])
    box = (f'background:{st["fundo"]};padding:4px 14px;border-radius:{st.get("raio_px", 0)}px;' if st.get("fundo") else
           f'text-shadow:0 {SOMBRA["desce_px"]}px {SOMBRA["desfoque_px"]}px rgba(0,0,0,{SOMBRA["opacidade"]});')
    mv = f' data-mv-bloco data-a="{r3(t["de"])}" data-b="{r3(t["ate"])}" data-fala="1"' if MOV else ""
    cls = f' mvw" data-t="{r3(t["de"])}" data-d="{r3(min(0.8, t["ate"] - t["de"]))}" data-n="{len(t["texto"])}" data-dest="0' if MOV else ""
    inner = (f'<span class="mvx" style="display:inline-block">{esc(t["texto"])}</span>'
             + ('<i class="mvcur" style="width:.09em;height:.8em;top:.18em"></i>' if MOV == "maquina" else "")) if MOV else esc(t["texto"])
    TEXTOS.append({"tipo": "texto", "de": r3(t["de"]), "ate": r3(t["ate"]), "texto": t["texto"], "x_pct": x0, "y_pct": y0,
                   "px": st.get("px", 44), "cor": st.get("cor", "#fff"), "fundo": st.get("fundo"),
                   "raio_px": st.get("raio_px", 0)})
    add(f'<div id="tx{n}" class="clip" data-start="{r3(t["de"])}" data-duration="{r3(t["ate"] - t["de"])}" data-track-index="7"{mv}>'
        f'<div class="tx{cls}" style="left:{x0}%;top:{y0}%;font-size:{st.get("px", 44)}px;color:{st.get("cor", "#fff")};{box}">'
        f'{inner}</div></div>')

# ---------- título do começo no alto (titulo.forma = "alto"; aba Escolhas, Amanda 2026-11-11) ----------
# o título do plano único (edicao.json -> titulo; config.plano_unico): o texto é as linhas juntas
GA = dict(T, texto=" ".join(T.get("linhas") or [])) if T_ALTO else None
TT_ALTO = None
if GA and GA.get("texto"):
    # os valores do título no alto (titulo.*: tamanho, topo e lados em fração da tela, espaçamento em em)
    st = {"px": TIT["tamanho_px"], "topo": _c.pct(TIT["posicao"]), "lados": _c.pct(TIT["lados"]), "entrelinha": TIT["entrelinha"],
          "espacamento": float(str(TIT["espacamento"]).replace("em", "") or 0)}
    sh = f'text-shadow:0 {SOMBRA["desce_px"]}px {SOMBRA["desfoque_px"] * 2}px rgba(0,0,0,{SOMBRA["opacidade"] + 0.1});'
    mv = f' data-mv-bloco data-a="{r3(GA["de"])}" data-b="{r3(GA["ate"])}" data-fala="0"' if MOV else ""
    # acima do coração do Reels o título pode ir até a margem simétrica da esquerda (regras.direita_texto): conta as
    # linhas com a largura dos ícones (o pior caso) e vê se o título acaba acima deles
    _lpx = max(1.0, (TELA.get("seguro_direita", 1) - max(st.get("lados", 9) / 100, TELA.get("seguro_esquerda", 0))) * W)
    # as linhas medidas como o navegador quebra, pela medida única (textos_medidos -> LC.largura), igual às outras formas
    import textos_medidos as _TM
    _ft = _TM.fonte(FONTE_V, st["px"], TIT.get("peso") or S["fonte"].get("peso"))
    _nl = max(1, len(_TM.quebrar(GA["texto"].split(), _ft, st["espacamento"] * st["px"], _lpx)))
    # o lugar: a regra só do título (topo_titulo), com a altura das linhas como o motor estima
    st["topo"] = _c.pct(topo_titulo(GA["de"], GA["ate"], _nl * st.get("px", 76) * st.get("entrelinha", 1.08) / H, TIT["posicao"]))
    _fim = st.get("topo", 15) / 100 + _nl * st.get("px", 76) * st.get("entrelinha", 1.08) / H
    TELA_G = dict(TELA, seguro_direita=regras.direita_texto(TELA, _fim))
    # o lugar decidido aqui; as palavras (textos.json, o CapCut) medidas pelo textos_medidos, como as outras formas
    TT_ALTO = (st.get("topo", 15) / 100, max(st.get("lados", 9), TELA.get("seguro_esquerda", 0) * 100),
               max(st.get("lados", 9), (1 - TELA_G.get("seguro_direita", 1)) * 100))
    add(f'<div id="titulo" class="clip" data-start="{r3(GA["de"])}" data-duration="{r3(GA["ate"] - GA["de"])}" data-track-index="7"{mv}>'
        f'<div style="position:absolute;left:{max(st.get("lados", 9), TELA.get("seguro_esquerda", 0) * 100)}%;'
        f'right:{max(st.get("lados", 9), (1 - TELA_G.get("seguro_direita", 1)) * 100)}%;top:{st.get("topo", 15)}%;'
        f'text-align:center;font-family:Padrao;font-size:{st.get("px", 76)}px;line-height:{st.get("entrelinha", 1.08)};'
        # a grossura do título, quando ele tem a dele (a "Grossura só do título" do vídeo, 2026-12-09); sem ela, a do texto
        + (f'font-weight:{TIT["peso"]};' if TIT.get("peso") else '') +
        f'letter-spacing:{st.get("espacamento", -0.02)}em;color:{CORES["texto"]};{sh}">{esc(GA["texto"])}</div></div>')

# ---------- final preto com a palavra do CTA ----------
TR = S.get("transicoes", {})
FP = E.get("final_preto")
if FP and not FP.get("texto"):     # sem legenda (config.sem_textos): a tela preta fica, sem a palavra
    add(f'<div id="final" class="clip" data-start="{r3(FP["de"])}" data-duration="{r3(D - FP["de"])}" data-track-index="5" '
        f'style="background:#000"></div>')
elif FP:
    c = TR.get("final_preto", {})
    palavra = _c.caixa_txt(FP["texto"], _c.caixa_de(c, "maiusculas"))       # transicoes.final_preto.caixa
    px = c.get("px_max", 300)
    esp = CAP.get("composta", {}).get("espacamento_grande", -0.045)
    while px > 60 and LC.largura(palavra, fonte(px), px, esp) > c.get("largura_max", 0.85) * W:
        px -= 4
    im, dx, dy = desenhar(palavra, px, esp, False)
    im.save(os.path.join(P.assets, "leg/final.png"))
    TEXTOS.append({"tipo": "final", "de": r3(FP["de"]), "ate": r3(D), "texto": palavra, "px": px,
                   "y": round(c.get("centro", 0.45) * H), "cor": CORES["texto"]})
    add(f'<div id="final" class="clip" data-start="{r3(FP["de"])}" data-duration="{r3(D - FP["de"])}" data-track-index="5" '
        f'style="background:#000"><img src="assets/leg/final.png" alt="" style="position:absolute;left:{(W - im.width) // 2}px;'
        f'top:{round(c.get("centro", 0.45) * H - im.height / 2)}px"></div>')

# ---------- flash branco ----------
FB = TR.get("flash_branco", {})
flashes = E.get("flash_branco", [])
if len(flashes) > FB.get("por_video_max", 2):
    aviso(f"{len(flashes)} flashes brancos (o estilo pede no máximo {FB.get('por_video_max', 2)})")
nq = max(FB.get("quadros", [2, 4]))
for n, t in enumerate(flashes):
    d = nq / 30
    add(f'<div id="fl{n}" class="clip" data-start="{r3(max(t - d, 0))}" data-duration="{r3(d + 1 / 30)}" data-track-index="8" '
        f'style="background:#fff;opacity:0"></div>')
    tl.append(f'tl.fromTo("#fl{n}", {{opacity: 0}}, {{opacity: 1, duration: {r3(d)}, ease: "power1.in"}}, {r3(max(t - d, 0))});'
              f' tl.set("#fl{n}", {{opacity: 0}}, {r3(t)});')

# ---------- CSS: o de todo vídeo e o de cada elemento que entrou ----------
TXT_LINHA = bool(kws) or T_BLOCO or T_ENCHER
css = [P.faces_css([S["fonte"].get("peso"), CAP.get("peso"), (CAP.get("composta") or {}).get("peso"),
                    TIT.get("peso"), TIT.get("subtitulo_peso"),
                    (KW or {}).get("peso")], os.path.join(P.assets, "fonts"))]
if CARD_FACES:
    css.append(CARD_FACES)
css.append(f"""body {{ margin: 0; background: #000; -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }}  /* a letra igual em toda tela que mostra a montagem (render, Ajuste fino, storyboard): Amanda, 2026-11-14 */
#root {{ position: relative; width: 100%; height: 100%; overflow: hidden; font-family: "Padrao", sans-serif; font-weight: {S["fonte"]["peso"]}; color: {CORES["texto"]}; }}
.clip {{ position: absolute; inset: 0; }}
.cam {{ position: absolute; inset: 0; }}
.cam video {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}""")
if BASE["caixa"] != [0, 0, 1, 1]:
    _bx = BASE["caixa"]
    css.append(f"""#root {{ background: {BASE.get("fundo", "#000")}; }}
.cam {{ inset: auto; left: {_bx[0] * 100:.2f}%; top: {_bx[1] * 100:.2f}%; width: {(_bx[2] - _bx[0]) * 100:.2f}%; height: {(_bx[3] - _bx[1]) * 100:.2f}%; }}""")
if FOLHA:
    css.append(FOLHA["css"])
css.append(f""".cap .w {{ position: absolute; }}
.cap .wt text {{ white-space: pre; font-kerning: none; font-feature-settings: "kern" 0; font-family: "Padrao";
  font-weight: {PESO_LEG or 400}; }}
.cap .wt {{ position: absolute; }}
.mvw > .wtx {{ position: absolute; inset: 0; display: block; }}""")
css.append(f""".mvcur {{ position: absolute; left: 0; display: block; background: {CORES["texto"]}; box-shadow: 0 0 10px rgba(255,255,255,.5); opacity: 0; }}""")
css.append("""/* PLAYBOOK 3.3 — efeito negativo: as letras invertem as cores do vídeo atrás */
.cap.neg .w { mix-blend-mode: difference; }""")
css.append(f""".tx {{ position: absolute; white-space: nowrap; line-height: 1.15; }}
.cartao {{ position: absolute; overflow: hidden; border-radius: {CD["raio_px"]}px; box-shadow: {CD["sombra"]}; }}
.cartao img {{ display: block; width: 100%; height: 100%; object-fit: cover; }}""")
if "video" in CSS_CARTAO:
    css.append(".cartao-v { position: absolute; inset: 0; pointer-events: none; }\n.cartao video { display: block; width: 100%; height: 100%; object-fit: cover; }")
if "noticia" in CSS_CARTAO:
    css.append(f".cartao.noticia {{ background: #fff; border-radius: {CD.get('raio_noticia_px', CD['raio_px'])}px; }}")
if "tela-cheia" in CSS_CARTAO:
    css.append(".cartao-fundo { position: absolute; inset: 0; background: #000; }\n.cartao.tela-cheia { border-radius: 0; box-shadow: none; }")
if TXT_LINHA:
    # legenda em bloco, título e palavras em destaque: centrados entre as margens seguras e nunca mais largos que elas
    # (área segura do celular, config.AREA_SEGURA: as laterais são cortadas e a coluna de ícones cobre a direita)
    css.append(f""".cap, .titulo, .kw {{ padding-left: {SEG_L:.2f}%; padding-right: {SEG_R:.2f}%; box-sizing: border-box; }}""")
if T_BLOCO or T_ENCHER:
    css.append(f"""/* PLAYBOOK §1 — titulo de abertura */
.titulo {{ display: flex; justify-content: center; }}
.t-block {{ position: absolute; width: min(90%, {SEG_W:.2f}%); text-align: center; text-shadow: {TIT.get("sombra", "none")};{f" font-weight: {TIT['peso']};" if T_BLOCO and TIT.get("peso") else ""} }}
.t-line {{ font-size: {TIT.get("tamanho_px", 60)}px; line-height: {TIT.get("entrelinha", 1.1)}; letter-spacing: {TIT.get("espacamento", 0)}; }}
.t-sub {{ font-size: {TIT.get("subtitulo_px", 34)}px; margin-top: 10px; opacity: .95; }}""")
if kws:
    css.append(f"""/* PLAYBOOK 3.1 — palavras-chave */
.kw {{ display: flex; justify-content: center; }}
.kw-block {{ position: absolute; max-width: {SEG_W:.2f}%; display: flex; flex-direction: column; align-items: center; text-shadow: {KW["sombra"]}; color: {CORES["destaque"]}; }}
.kw-row {{ white-space: nowrap; }}
.kw-small {{ font-size: {KW["pequena_px"]}px; letter-spacing: {KW["espacamento_pequena"]}; line-height: 1.0; }}
.kw-main {{ font-size: 200px; letter-spacing: {KW["espacamento_principal"]}; line-height: 0.86; }}
.kw .w {{ display: inline-block; }}
/* PLAYBOOK 3.1 — efeito negativo: as letras invertem as cores do video atras delas */
.kw-neg .kw-block {{ mix-blend-mode: difference; text-shadow: none; }}""")
if FRASES:
    css.append(f""".cx {{ position: absolute; overflow: hidden; }}
.cx-in {{ position: absolute; inset: 0; display: flex; {'font-family: "Cartao", serif; ' if FC else ''}overflow: hidden; }}
.cx-grao {{ position: absolute; inset: 0; }}""")
if USA_LOGO:
    css.append(f""".logo {{ position: absolute; top: {LG["topo"]}; right: {LG["direita"]}; width: {LG["largura"]}; height: auto; }}""")

# ---------- papel por cima de tudo (padrao.json -> papel) ----------
# o "papel amassadinho" por cima de TUDO, legenda inclusive (padrao.json -> papel; Amanda, 2026-11-14): uma textura em
# soft-light (montar_narrado.textura_papel_overlay, algumas variações) e a tela inteira ondulando de leve (filtro SVG no
# #root), os dois trocando `troca_por_segundo` vezes por segundo, no relógio da composição (igual no vídeo, no storyboard
# e no Ajuste fino)
PAPEL = S.get("papel")      # um recurso do estilo (o Narrado tem)
papel_html, svg_html, root_filtro = "", "", ""
if PAPEL:
    import hashlib as _h
    import montar_narrado as _mn
    pasta = os.path.join(P.assets, "papel")
    os.makedirs(pasta, exist_ok=True)
    nv = int(PAPEL.get("variacoes", 4))
    marca = _h.md5(json.dumps(PAPEL.get("textura") or {}, sort_keys=True).encode()).hexdigest()[:10]
    for k in range(nv):
        f = os.path.join(pasta, f"p{k}_{marca}.png")
        if not os.path.exists(f):
            _mn.textura_papel_overlay(100 + k, PAPEL.get("textura") or {}).save(f)
    for f in os.listdir(pasta):                     # variações de antes (outra textura) saem
        if marca not in f:
            os.remove(os.path.join(pasta, f))
    imgs = "".join(f'<img id="pp{k}" src="assets/papel/p{k}_{marca}.png" alt="" style="position:absolute;inset:0;width:100%;height:100%;opacity:{1 if k == 0 else 0}">'
                   for k in range(nv))
    papel_html = (f'<div id="papel" class="clip" data-start="0" data-duration="{D}" data-track-index="9" '
                  f'style="mix-blend-mode:soft-light;pointer-events:none">{imgs}</div>')
    ON = PAPEL.get("ondula") or {}
    svg_html = (f'<svg width="0" height="0" style="position:absolute"><filter id="amassa" x="0" y="0" width="100%" height="100%" '
                f'color-interpolation-filters="sRGB"><feTurbulence id="turb" type="fractalNoise" baseFrequency="{ON.get("frequencia", 0.05)}" '
                f'numOctaves="1" seed="1" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="{ON.get("forca_px", 2.8)}" '
                f'xChannelSelector="R" yChannelSelector="G"/></filter></svg>')
    # a ondulação puxa pixel de fora da tela nas bordas e deixava uma linha pontilhada em cima e embaixo (alex-cooper-video,
    # 2026-11-16): a tela inteira cresce um tiquinho (mais que a ondulação) e a borda fica fora do quadro
    _cresce = 1 + 2 * (ON.get("forca_px", 2.8) / 2 + 1) / 1080
    root_filtro = f' style="filter:url(#amassa);transform:scale({_cresce:.4f})"' if ON.get("forca_px", 2.8) else ""
    passo = 1 / float(PAPEL.get("troca_por_segundo", 4))
    for i in range(1, int(D / passo) + 1):
        t = r3(i * passo)
        tl.append(f'tl.set("#pp{(i - 1) % nv}", {{opacity: 0}}, {t}); tl.set("#pp{i % nv}", {{opacity: 1}}, {t});'
                  + (f' tl.set("#turb", {{attr: {{seed: {i + 1}}}}}, {t});' if root_filtro else ""))

out.append(papel_html)

# ---------- JS: o que precisa medir a letra no navegador (bloco simples em 1 linha, título, palavras em destaque) espera
# a fonte carregar; o resto monta direto ----------
JS_MEDIR = ""
if TXT_LINHA:
    _KWJ = KW or {}
    JS_MEDIR = (r"""function fitTitle() {
  const H = 1920;
  const ink = (el) => {
    const cs = getComputedStyle(el);
    ctx.font = `${cs.fontWeight} ${parseFloat(cs.fontSize)}px Padrao`;
    const m = ctx.measureText(el.textContent.trim());
    return { fa: m.fontBoundingBoxAscent, ia: m.actualBoundingBoxAscent };
  };
  document.querySelectorAll(".titulo").forEach((box) => {
    const lines = [...box.querySelectorAll(".t-fit")];
    if (!lines.length) return;
    const t0 = lines[0];
    ctx.font = `${getComputedStyle(t0).fontWeight} 100px Padrao`;
    const capH = ctx.measureText("H").actualBoundingBoxAscent;
    let fs = 100 * parseFloat(t0.dataset.letras) * H / capH;
    const maxW = parseFloat(t0.dataset.alvo) * 1080;
    lines.forEach((l) => { l.style.lineHeight = "normal"; l.style.fontSize = fs + "px"; });
    // a largura não cresce em proporção exata com a letra: ajusta até caber (nunca passa da área segura)
    for (let v = 0; v < 4; v++) {
      const widest = Math.max(...lines.map((l) => { const r = document.createRange(); r.selectNodeContents(l); return r.getBoundingClientRect().width; }));
      if (widest <= maxW + 0.5) break;
      fs = fs * maxW / widest * 0.995; lines.forEach((l) => (l.style.fontSize = fs + "px"));
    }
    const cap = parseFloat(t0.dataset.letras) * H * (fs / (100 * parseFloat(t0.dataset.letras) * H / capH));
    const passo = cap * parseFloat(t0.dataset.entre);
    let inkTop = parseFloat(t0.dataset.topo) * H, lastBottom = 0;
    lines.forEach((l, i) => {
      const k = ink(l), top = inkTop + i * passo;
      l.style.top = (top - (k.fa - k.ia)) + "px";
      lastBottom = top + k.ia;
    });
    const s = box.querySelector(".t-fit-sub");
    if (s) {
      s.style.lineHeight = "normal"; s.style.fontSize = "100px";
      // tamanho fixo: o da frase de referência do estilo na largura dele (Amanda 2026-11-19); só diminui se não couber na
      // largura do título. Mede o texto (Range), nunca a caixa: texto curto teria a largura da tela toda no scrollWidth
      if (s.dataset.ref) {
        const lw = () => { const r = document.createRange(); r.selectNodeContents(s); return r.getBoundingClientRect().width; };
        const txt = s.textContent; s.textContent = s.dataset.ref;
        const fsu = 100 * parseFloat(s.dataset.largura) * 1080 / lw();
        s.textContent = txt; s.style.fontSize = fsu + "px";
        const mx = parseFloat(s.dataset.alvo) * 1080, w = lw();
        if (w > mx) s.style.fontSize = (fsu * mx / w) + "px";
      } else s.style.fontSize = (100 * parseFloat(s.dataset.largura) * 1080 / s.scrollWidth) + "px";
      const ks = ink(s);
      s.style.top = (lastBottom + parseFloat(s.dataset.folga) * H - (ks.fa - ks.ia)) + "px";
    }
  });
}
function fitMain() {
  document.querySelectorAll(".kw-block").forEach((b) => {
    const rows = b.querySelectorAll(".kw-main");
    let widest = 0;
    rows.forEach((r) => { r.style.fontSize = "100px"; widest = Math.max(widest, r.scrollWidth); });
    const size = Math.max(""" + f'{_KWJ.get("principal_min_px", 0)}, Math.min({_KWJ.get("principal_max_px", 0)}, Math.floor(100 * {_KWJ.get("largura_alvo_px", 0)} / widest)));' + r"""
    rows.forEach((r) => (r.style.fontSize = size + "px"));
    tighten(b, size);
    anchor(b, size);
  });
}
function anchor(block, size) {
  const mains = [...block.querySelectorAll(".kw-main")];
  const widest = Math.max(...mains.map((r) => r.offsetWidth));
  block.style.width = widest + "px";
  const first = mains[0], last = mains[mains.length - 1];
  const nudge = Math.round(size * 0.02);
  block.querySelectorAll(".kw-before").forEach((r) => {
    r.style.alignSelf = "flex-start";
    r.style.marginLeft = ((widest - first.offsetWidth) / 2 + nudge) + "px";
  });
  block.querySelectorAll(".kw-after").forEach((r) => {
    if (r.offsetWidth > last.offsetWidth) {
      r.style.alignSelf = "flex-start";
      r.style.marginLeft = ((widest - last.offsetWidth) / 2 + nudge) + "px";
    } else {
      r.style.alignSelf = "flex-end";
      r.style.marginRight = ((widest - last.offsetWidth) / 2 + nudge) + "px";
    }
  });
}
const ctx = document.createElement("canvas").getContext("2d");
function inkBox(row) {
  const fs = parseFloat(getComputedStyle(row).fontSize);
  ctx.font = `""" + f"{FW}" + r""" ${fs}px Padrao`;
  const m = ctx.measureText(row.textContent.trim());
  return { fs, fontAsc: m.fontBoundingBoxAscent, fontDesc: m.fontBoundingBoxDescent,
           inkAsc: m.actualBoundingBoxAscent, inkDesc: m.actualBoundingBoxDescent };
}
function tighten(block, mainSize) {
  const gap = Math.round(mainSize * """ + f'{_KWJ.get("folga", 0)}' + r""");
  block.querySelectorAll(".kw-row").forEach((row) => {
    const k = inkBox(row);
    row.style.lineHeight = "normal";
    const top = -(k.fontAsc - k.inkAsc);
    const bottom = -(k.fontDesc - k.inkDesc);
    let mt = row === block.firstElementChild ? top : top + gap;
    const prev = row.previousElementSibling;
    if (row.classList.contains("kw-main") && prev && prev.classList.contains("kw-before")) {
      const txt = row.textContent.trim();
      ctx.font = `""" + f"{FW}" + r""" ${k.fs}px Padrao`;
      const xAsc = ctx.measureText("x").actualBoundingBoxAscent;
      let run = "";
      for (const ch of txt) {
        if (ctx.measureText(ch).actualBoundingBoxAscent > xAsc * 1.06) break;
        run += ch;
      }
      const notch = run ? ctx.measureText(run).width : 0;
      if (notch > 0 && prev.offsetWidth <= notch * 0.98) {
        const runAsc = ctx.measureText(run).actualBoundingBoxAscent;
        mt -= (k.inkAsc - runAsc);
      }
    }
    row.style.marginTop = mt + "px";
    row.style.marginBottom = bottom + "px";
  });
}
function kwWords(sel) {
  document.querySelectorAll(sel + " .w").forEach((w) => {
    tl.fromTo(w, """ + (f'{{ opacity: 0, y: {_KWJ["entrada"]["sobe_px"]}, filter: "blur({_KWJ["entrada"]["desfoque_px"]}px)" }},\n'
                       f'      {{ opacity: 1, y: 0, filter: "blur(0px)", duration: {_KWJ["entrada"]["duracao"]}, ease: "power2.out" }}, '
                       f'Math.max(0, parseFloat(w.dataset.t) - {_c.legenda_entrada_antes(_KWJ["entrada"]["duracao"])}));'
                       if _KWJ.get("entrada") else "{}, {});") + r"""
  });
}
""")
_MOVJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "movimento.js"), encoding="utf-8").read()
if TXT_LINHA:
    corpo_js = (f"""const tl = gsap.timeline({{ paused: true }});
{JS_MEDIR}document.fonts.ready.then(() => {{
  fitMain();
  fitTitle();
  {(chr(10) + "  ").join(tl)}
  window.MV_MODO = {json.dumps(MOV or "")};
  {_MOVJS}
  window.__timelines["main"] = tl;
}});""")
else:
    corpo_js = f"""const tl = gsap.timeline({{ paused: true }});
{chr(10).join(tl)}
window.MV_MODO = {json.dumps(MOV or "")};
{_MOVJS}
window.__timelines["main"] = tl;"""

page = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<title>{esc(P.p.get("titulo", os.path.basename(P.dir)))}</title>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
{chr(10).join(css)}
</style>
</head>
<body>
{svg_html}
<div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{D}"{root_filtro}>
<div id="cam" class="cam"><video id="aroll" src="assets/{esc(BASE["arquivo"])}" playsinline data-has-audio="true" data-start="0" data-duration="{D}" data-track-index="0"></video></div>
{chr(10).join(out)}
</div>
<script>
{corpo_js}
</script>
</body>
</html>
"""
open(P.path("composicao/index.html"), "w", encoding="utf-8").write(page)

# ---------- cache/textos.json: cada texto com o lugar de cada palavra, em todo estilo (a conferência e o CapCut) ----------
# Os textos desenhados aqui em letra a letra (legenda composta, final, textos soltos) já têm o lugar exato; os que o
# navegador encaixa (bloco simples, palavra por palavra, o título nas 3 formas, palavras em destaque, caixa do topo) são medidos com a
# mesma fonte pelo motor/textos_medidos.py, com as mesmas contas do CSS. Só no clique do "Baixar projeto pro CapCut"
# (VE_CAPCUT=1) a fonte de cada peso vira um arquivo próprio pro CapCut (Amanda, 2026-11-22).
TJ = {"fonte": P.fonte_peso(S["fonte"].get("peso")), "peso": S["fonte"].get("peso"), "sombra": SOMBRA, "textos": TEXTOS}
if kws or TT_TOPO is not None or TT_ALTO or T_ENCHER or \
        FRASES or USA_LOGO:
    import textos_medidos
    _tx, _ex, _av = textos_medidos.medir(P, dict(
        D=D, E=E, S=S, M=M, TELA=TELA, CORES=CORES, FONTE=FONTE_V, WORDS=WORDS, kws=kws, KW=KW, KW_TOPO=KW_TOPO, T=T, TIT=TIT, TT_TOPO=TT_TOPO,
        TT_ALTO=TT_ALTO, USA_LOGO=USA_LOGO), capcut=os.environ.get("VE_CAPCUT") == "1")
    TJ["textos"] = TEXTOS + _tx
    if _ex:
        TJ["extras"] = _ex
    if _av:
        TJ["avisos"] = _av
if FOLHA and os.environ.get("VE_CAPCUT") == "1":      # as imagens da folha, só no clique do "Baixar projeto pro CapCut"
    _ex, _av = __import__("caderno").capcut_extras(P)
    TJ["extras"] = (TJ.get("extras") or []) + _ex
    TJ["avisos"] = (TJ.get("avisos") or []) + _av
json.dump(TJ, open(P.path("cache/textos.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"index.html gerado ({S['nome']} v{S['versao']} / marca {M['nome']}): {len(TRE)} trechos, {len(caps)} legendas "
      f"({'palavra por palavra' if PP is not None else 'em texto'}), {len(kws)} palavras em destaque, "
      f"{len(E.get('textos', []))} textos, {len(flashes)} flash(es), "
      f"final preto: {'sim' if FP else 'não'}{' — RASCUNHO (recorte sem tirar o fundo)' if LAYJ.get('rascunho') else ''}")
