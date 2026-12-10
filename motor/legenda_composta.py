"""Legenda composta: monta um bloco de legenda com palavras em até 3 tamanhos, encaixadas pelo desenho das letras.

Entrada: grupos de frase (o bloco pode ter 1 ou 2), cada um uma lista de (texto, nível): 0 pequena, 1 média, 2 grande.
O nível de cada palavra é escolhido no plano (palavra-chave do trecho = grande). Valores em padrao.json -> legenda.composta.

Regras (medidas nos editados do padrão amanda-dinamico e corrigidas pela Amanda, PLAYBOOK §3.1):
  - tamanhos: média = pequena × `razao_media`, grande = pequena × `razao`; reduz se passar de `largura_max` da tela
  - palavra média ou grande fica sozinha na linha; pequenas seguidas são quebradas pela largura (até a largura
    da maior palavra do grupo), em linhas equilibradas; linha não termina em artigo/preposição e
    palavra de ligação nunca fica sozinha
  - escadinha: as linhas médias e grandes descem em degraus pra direita — no mesmo grupo, cada uma começa `degrau` ×
    a largura da maior palavra à direita da anterior; num grupo novo, a grande TERMINA esse degrau à direita da
    anterior ("inteiro / tá desesperado.", "a maioria / não sabe")
  - encaixe nas pontas (`encaixe_altas`): duas médias/grandes seguidas — a de baixo sai da escadinha se uma letra alta
    ou pingo dela pode subir ao lado da de cima, antes do começo ou depois do fim dela ("lead / frio")
  - pequenas de depois: alinhadas pela direita com a linha grande/média de cima ("bilionária / assim.")
  - pequenas de antes: alinhadas pela direita com o fim da PRIMEIRA palavra da linha de baixo ("nem é" termina no
    "ã" de "tão sexy"); a que encosta na grande vai pra esquerda quando ali encaixa bem melhor (a grande sobe
    mais de `0,15` × pequena) ou quando o plano marca a palavra com "<" — "<tá desesperado.|2" põe o "tá" no vão
    antes do "d" (escolha de olho quando os dois lados encaixam igual); grupo sem grande fica centralizado
  - o bloco inteiro fica centralizado na tela
  - distância padrão: da linha de base da linha de cima até o topo das minúsculas da de baixo = `distancia_em` ×
    pequena, sempre (letras altas, acentos e pernas não contam e ficam ao lado); as letras nunca encostam
    (`folga_em` × pequena, tinta contra tinta)
  - encaixe: cada linha sobe até ficar a `folga_em` × pequena da linha de cima, medindo o desenho das letras
    coluna a coluna (o "r" entra no vão do "d", "assim" sobe ao lado da perna do "y"); a linha nunca sobe acima
    da linha de base da de cima (só entra no espaço das pernas das letras, nunca fica lado a lado); o desvio é
    contra todas as linhas já colocadas, não só a de cima
  - entre dois grupos de frase, um respiro extra de `vao_grupos_em` × pequena

Uso: compor(grupos, cfg, fonte, centro_y) -> [{"txt", "px", "x", "y", "nivel", "esp"}] em pixels de 1080×1920.
Teste: python motor/legenda_composta.py <fonte.ttf> "o que a_maioria|1 / não sabe|2"
       (palavra com |n tem aquele nível; "_" junta palavras num trecho; " / " separa os grupos de frase)
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))     # roda também como programa (-I)
from regras import LIGACAO      # a lista única das palavras de ligação
PADRAO = {"pequena_px": 62, "razao_media": 1.45, "razao": 2.1, "largura_max": 0.82, "largura_linha": 1.0,
          "espacamento_pequena": -0.02, "espacamento_grande": -0.045, "folga_em": 0.10, "vao_grupos_em": 0.15,
          "degrau": 0.12, "vao_inicio_max": 0.4, "distancia_em": 0.15, "distancia_mesmo_tamanho_em": 0.15}
W_TELA = 1080


_EXATAS = {}


def _eixos(f, px, peso, largura=None):
    """os valores dos eixos da fonte variável como o navegador desenha a letra de `px` px na grossura `peso`: a grossura
    pedida, a largura da letra pedida (eixo wdth, %) e o tamanho óptico automático (o do tamanho da letra, dentro da faixa
    da fonte); os outros eixos no de fábrica. Fonte comum: None."""
    try:
        ax = f.get_variation_axes()
    except Exception:
        return None
    out = []
    for a in ax:
        nome = a["name"].decode() if isinstance(a["name"], bytes) else str(a["name"])
        v = a["default"]
        if nome == "Weight" and peso:
            v = float(peso)
        elif nome == "Width" and largura:
            v = float(largura)
        elif nome == "Optical size":
            v = float(px)
        out.append(min(a["maximum"], max(a["minimum"], v)))
    return out


def truetype(arq, px, peso=None, largura=None):
    """a fonte da legenda no tamanho `px`, com os eixos da fonte variável como o navegador desenha (2026-12-04, conserto:
    o PIL usava o de fábrica, o tamanho óptico de texto miúdo da Inter e a grossura 300 da TikTok Sans, e a palavra medida
    ficava mais larga ou mais estreita que a desenhada no vídeo: o vão entre as palavras saía desigual)."""
    f = ImageFont.truetype(arq, px)
    ex = _eixos(f, px, peso, largura)
    if ex:
        f.set_variation_by_axes(ex)
    f._eixos = ex
    return f


_PARES = {}


def _pares(arq):
    """os pares de letras que a fonte aproxima (kerning: GPOS "kern", ou a tabela kern antiga), em unidades da fonte, o
    mapa letra -> desenho e as unidades do em. O navegador aplica esse ajuste em todo texto; o PIL deste computador, não
    (sem libraqm). Fonte variável: o valor de fábrica do par."""
    if arq in _PARES:
        return _PARES[arq]
    from fontTools.ttLib import TTFont
    t, out = TTFont(arq, lazy=True), {}
    try:
        if "GPOS" in t:
            g = t["GPOS"].table
            idx = {i for fr in g.FeatureList.FeatureRecord if fr.FeatureTag == "kern" for i in fr.Feature.LookupListIndex}
            for li in sorted(idx):
                lk = g.LookupList.Lookup[li]
                for st in lk.SubTable:
                    st = st.ExtSubTable if lk.LookupType == 9 else st
                    if lk.LookupType not in (2, 9) or getattr(st, "LookupType", 2) != 2:
                        continue
                    if st.Format == 1:
                        cov = st.Coverage.glyphs
                        for i, ps in enumerate(st.PairSet):
                            for pr in ps.PairValueRecord:
                                v = getattr(pr.Value1, "XAdvance", 0) or 0
                                if v:
                                    out.setdefault((cov[i], pr.SecondGlyph), v)
                    elif st.Format == 2:
                        c1, por_classe = st.ClassDef1.classDefs, {}
                        for gn, k in st.ClassDef2.classDefs.items():
                            por_classe.setdefault(k, []).append(gn)
                        for g1 in st.Coverage.glyphs:
                            for k2, r2 in enumerate(st.Class1Record[c1.get(g1, 0)].Class2Record):
                                v = getattr(r2.Value1, "XAdvance", 0) or 0
                                if v and k2:
                                    for g2 in por_classe.get(k2, []):
                                        out.setdefault((g1, g2), v)
        elif "kern" in t:
            for st in t["kern"].kernTables:
                for k, v in st.kernTable.items():
                    out.setdefault(k, v)
        _PARES[arq] = (out, t.getBestCmap() or {}, t["head"].unitsPerEm)
    except Exception:  # noqa: BLE001 — fonte sem tabelas legíveis: sem ajuste de pares
        _PARES[arq] = ({}, {}, 1000)
    return _PARES[arq]


def ajuste_dos_pares(f, txt):
    """quanto os pares de letras do texto aproximam (px, negativo = mais estreito), como o navegador desenha"""
    arq = getattr(f, "path", None)
    if not arq or len(txt) < 2:
        return 0.0
    pares, cmap, upm = _pares(arq)
    gl = [cmap.get(ord(ch)) for ch in txt]
    return sum(pares.get((a, b), 0) for a, b in zip(gl, gl[1:])) * f.size / upm


def avanco(f, txt, pares=False):
    """a largura exata do texto, como o navegador desenha (2026-12-04, conserto: o PIL arredonda cada letra pro pixel
    inteiro de cima, pelo hinting da fonte; somado, a palavra longa ficava até 4 px mais larga que no vídeo e o vão até a
    palavra seguinte, desigual). Medida na fonte em 1000 px, com os mesmos eixos, e trazida pro tamanho da letra."""
    ex = getattr(f, "_eixos", None)
    k = (getattr(f, "path", None), getattr(f, "index", 0), tuple(ex) if ex else None)
    if not k[0]:
        return f.getlength(txt)
    if k not in _EXATAS:
        _EXATAS[k] = ImageFont.truetype(k[0], 1000, index=k[1])
        if ex:
            _EXATAS[k].set_variation_by_axes(ex)
    return _EXATAS[k].getlength(txt) * f.size / 1000 + (ajuste_dos_pares(f, txt) if pares else 0.0)


def largura(txt, f, px, esp, css=False):
    """A medida única da largura de um texto (2026-12-05, pente fino: era feita em 4 lugares, com 3 jeitos de abrir a
    fonte). `esp` = o espaçamento entre as letras em fração do tamanho (em). css=True: como o navegador encaixa um texto
    (o título, o bloco simples, as palavras em destaque, a caixa do topo): o espaço também depois da última letra (medido
    no Chrome: 23 letras × 1 px) e os pares de letras aproximados (kerning), até 0,7 px do Chrome. css=False: o encaixe da
    legenda, que põe cada palavra no lugar e mede como foi aprovado (sem o último espaço e sem os pares)."""
    n = len(txt) if css else max(len(txt) - 1, 0)
    return avanco(f, txt, pares=css) + esp * px * n


def mascara(txt, f, px, esp):
    """desenho da linha: matriz booleana (altura da tinta, largura) e onde a tinta começa em relação ao y do texto."""
    im = Image.new("L", (int(largura(txt, f, px, esp)) + 4, int(px * 1.6)), 0)
    d = ImageDraw.Draw(im)
    x, y0 = 0, int(px * 0.2)
    for ch in txt:
        d.text((x, y0), ch, font=f, fill=255)
        x += avanco(f, ch) + esp * px
    m = np.asarray(im) > 80
    ys = np.where(m.any(1))[0]
    return m[ys[0]:ys[-1] + 1], ys[0] - y0


def quebrar(ws, limite, f, px, esp):
    """pequenas em linhas equilibradas de até `limite` px; linha não termina em ligação; ligação nunca sozinha."""
    if not ws:
        return []
    total = largura(" ".join(ws), f, px, esp)
    n = max(1, -(-int(total) // max(int(limite), 1)))
    limite = min(limite, total / n * 1.15 + px)
    out, atual = [], []
    for w in ws:
        if atual and largura(" ".join(atual + [w]), f, px, esp) > limite:
            desce = []
            while len(atual) > 1 and atual[-1].lower() in LIGACAO:
                desce.insert(0, atual.pop())
            out.append(" ".join(atual))
            atual = desce + [w]
        else:
            atual.append(w)
    if atual:
        out.append(" ".join(atual))
    k = 0
    while k < len(out) - 1:
        if out[k].lower() in LIGACAO:
            out[k + 1] = out[k] + " " + out[k + 1]
            del out[k]
        else:
            k += 1
    return out


def compor(grupos, cfg=None, fonte=None, centro_y=960):
    """bloco simples (só palavras pequenas): uma linha até `largura_max` da tela; quebra só se passar (LG2)."""
    c = dict(PADRAO, **(cfg or {}))
    simples = all(n == 0 for g in grupos for _, n in g)
    pp = c["pequena_px"]
    tam = {0: pp, 1: round(pp * c["razao_media"]), 2: round(pp * c["razao"])}
    esp = {0: c["espacamento_pequena"], 1: (c["espacamento_pequena"] + c["espacamento_grande"]) / 2,
           2: c["espacamento_grande"]}

    def fonte_de(nivel, txt):
        px = tam[nivel]
        f = truetype(fonte, px, c.get("peso"))
        while nivel and largura(txt, f, px, esp[nivel]) > c["largura_max"] * W_TELA and px > pp:
            px -= 2
            f = truetype(fonte, px, c.get("peso"))
        return f, px

    fp = truetype(fonte, pp, c.get("peso"))
    linhas = []  # (txt, nivel, fonte, px, espacamento, grupo)
    for gi, grupo in enumerate(grupos):
        maiores = [largura(t, *fonte_de(n, t), esp[n]) for t, n in grupo if n]
        limite = c["largura_max"] * W_TELA if simples else max(max(maiores, default=0) * c["largura_linha"], 0.30 * W_TELA)
        pend = []
        for t, n in grupo + [("", -1)]:
            if n == 0:
                pend.extend(t.split())
                continue
            for q in quebrar(pend, limite, fp, pp, esp[0]):
                linhas.append((q, 0, fp, pp, esp[0], gi))
            pend = []
            if n > 0:
                f, px = fonte_de(n, t)
                linhas.append((t, n, f, px, esp[n], gi))

    # horizontal: escadinha das grandes/médias pra direita (cada uma começa um degrau à direita da anterior)
    larg = [largura(t, f, px, e) for t, n, f, px, e, g in linhas]
    ancoras = [k for k, l in enumerate(linhas) if l[1] > 0]
    maior = max((larg[k] for k in ancoras), default=max(larg))
    xs = [None] * len(linhas)
    for j, k in enumerate(ancoras):
        if not j:
            xs[k] = 0.0
            continue
        ant = ancoras[j - 1]
        if linhas[k][5] == linhas[ant][5]:
            xs[k] = xs[ant] + c["degrau"] * maior  # mesmo grupo: degrau pelo começo
        else:
            xs[k] = xs[ant] + larg[ant] + c["degrau"] * maior - larg[k]  # grupo novo: degrau pelo fim

    # encaixe das letras altas (Amanda, 2026-11-09): duas médias/grandes seguidas, a de baixo pode sair da escadinha
    # pra que uma letra alta ou pingo dela ("f", "i", "t", "l", "d", acento) suba AO LADO de uma letra da de cima,
    # na distância mínima de tinta — "lead / frio": o pingo do "i" fica ao lado do "l". Só nas pontas (as letras
    # altas da de baixo todas fora da palavra de cima, antes do começo ou depois do fim). Só quando encaixa de verdade
    # (letra alta encostada na distância de folga), sem empurrar a linha pra baixo, com as palavras ainda uma embaixo da
    # outra e o bloco dentro da largura máxima; entre os encaixes possíveis, o mais perto da escadinha.
    if c.get("encaixe_altas", True):
        for j in range(1, len(ancoras)):
            ant, k = ancoras[j - 1], ancoras[j]
            if k != ant + 1 or linhas[k][5] != linhas[ant][5]:
                continue
            ta, na, fa, pxa, ea, ga = linhas[ant]
            tk, nk, fk, pxk, ek, gk = linhas[k]
            ma, topa = mascara(ta, fa, pxa, ea)
            mk, topk = mascara(tk, fk, pxk, ek)
            bl_a = fa.getmetrics()[0] - topa
            xh_k = fk.getbbox("x")[1] - topk
            dy = int(round(bl_a + c["distancia_em"] * pp - xh_k))      # linha k no sistema da linha de cima
            folga = c["folga_em"] * pp
            fr = max(int(round(folga)), 1)
            # dilata a de cima pela folga (tinta nunca encosta)
            from PIL import ImageFilter
            PAD = int(larg[k]) + 40          # margem dos dois lados: a folga dilatada também vale fora do desenho da de cima
            mp = np.pad(ma, ((0, 0), (PAD, PAD)))
            ma_d = np.array(Image.fromarray((mp * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * fr + 1))) > 0
            ma_d2 = np.array(Image.fromarray((mp * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * fr + 9))) > 0
            altas_k = mk[:max(xh_k - int(0.04 * pxk), 0), :]            # só a parte acima das minúsculas
            if not altas_k.any():
                continue
            H = max(ma.shape[0], dy + mk.shape[0])
            def colide(dx, mapa):
                ok = False
                for r in range(mk.shape[0]):
                    ra = r + dy
                    if ra < 0 or ra >= mapa.shape[0]:
                        continue
                    cols = np.where(mk[r])[0] + dx + PAD
                    cols = cols[(cols >= 0) & (cols < mapa.shape[1])]
                    if len(cols) and mapa[ra, cols].any():
                        return True
                return ok
            x_esc = xs[k] - xs[ant]
            melhor = None
            for dx in range(int(-larg[k]), int(x_esc) + 1, 2):
                if colide(dx, ma_d):
                    continue                                          # encostaria ou desceria a linha
                # só nas pontas: as letras altas da de baixo ficam TODAS do lado de fora da palavra de cima (antes do
                # começo dela ou depois do fim) — no meio, as palavras empilhadas ficam apertadas
                cols_alt = np.where(altas_k.any(0))[0] + dx
                ink_a = np.where(ma.any(0))[0]
                if not (cols_alt.max() < ink_a[0] or cols_alt.min() > ink_a[-1]):
                    continue
                # encaixe de verdade: a parte alta da de baixo fica a ~folga da tinta da de cima
                enc = False
                for r in range(altas_k.shape[0]):
                    ra = r + dy
                    if 0 <= ra < ma_d2.shape[0]:
                        cols = np.where(altas_k[r])[0] + dx + PAD
                        cols = cols[(cols >= 0) & (cols < ma_d2.shape[1])]
                        if len(cols) and ma_d2[ra, cols].any():
                            enc = True
                            break
                if not enc:
                    continue
                w_bloco = max(larg[ant], dx + larg[k]) - min(0, dx)
                if w_bloco > c["largura_max"] * W_TELA:
                    continue
                # as duas palavras têm que continuar se sobrepondo (uma embaixo da outra, não lado a lado)
                if dx + larg[k] < 0.25 * larg[ant] or dx > 0.75 * larg[ant]:
                    continue
                chave = (abs(dx - x_esc),)                          # o encaixe mais perto da escadinha
                if melhor is None or chave < melhor[0]:
                    melhor = (chave, dx)
            if melhor:
                xs[k] = xs[ant] + melhor[1]

    def fim_primeira(k):
        """fim da primeira palavra de conteúdo da linha ("a maioria" -> fim de "maioria")."""
        t, n, f, px, e, g = linhas[k]
        ws = t.split()
        i = 0
        while i < len(ws) - 1 and ws[i].lower() in LIGACAO:
            i += 1
        return xs[k] + largura(" ".join(ws[:i + 1]), f, px, e)

    # pequenas, padrão: as de depois alinhadas pela direita com a linha de cima; as de antes com o fim da 1ª palavra
    # da de baixo
    vizinha = {}  # pequena encostada numa âncora -> (âncora, "acima" | "abaixo"): tenta entrar no desenho dela
    for k, l in enumerate(linhas):
        if xs[k] is not None:
            continue
        g = l[5]
        depois = [a for a in ancoras if a > k and linhas[a][5] == g]
        antes = [a for a in ancoras if a < k and linhas[a][5] == g]
        if depois:
            xs[k] = fim_primeira(depois[0]) - larg[k]
            if depois[0] == k + 1:
                vizinha[k] = (k + 1, "acima")
        elif antes:
            a = antes[-1]
            xs[k] = xs[a] + larg[a] - larg[k]
            if a == k - 1:
                vizinha[k] = (a, "abaixo")
    soltas = [k for k in range(len(linhas)) if xs[k] is None]
    if len(soltas) < len(linhas):
        e0 = min(xs[k] for k in range(len(linhas)) if xs[k] is not None)
        e1 = max(xs[k] + larg[k] for k in range(len(linhas)) if xs[k] is not None)
    else:
        e0, e1 = 0.0, max(larg)
    for k in soltas:
        xs[k] = (e0 + e1 - larg[k]) / 2

    # encaixe por dentro: a pequena entra no vão do desenho da grande, se couber legível
    #   acima: no primeiro trecho sem letra alta/acento depois da primeira letra alta ("tá" depois do "d",
    #          "nem é" depois do til do "ã")
    #   abaixo: no trecho sem perna mais à direita, alinhada pela direita ("assim" à esquerda da perna do "y")
    mascaras = [mascara(t, f, px, e) for t, n, f, px, e, g in linhas]

    def zonas(k):
        t, n, f, px, e, g = linhas[k]
        m, topo = mascaras[k]
        asc = f.getmetrics()[0]
        xh = f.getbbox("x")[1] - topo      # linha do topo das minúsculas, na máscara
        bl = asc - topo                    # linha de base, na máscara
        tol = 0.04 * px
        cols = m.any(0)
        livre_cima = np.array([not cols[x] or np.where(m[:, x])[0][0] >= xh - tol for x in range(m.shape[1])])
        livre_baixo = np.array([not cols[x] or np.where(m[:, x])[0][-1] <= bl + tol for x in range(m.shape[1])])
        return livre_cima, livre_baixo

    def trechos(livre):
        out, ini = [], None
        for x, v in enumerate(list(livre) + [False]):
            if v and ini is None:
                ini = x
            elif not v and ini is not None:
                out.append((ini, x))
                ini = None
        return out

    encaixe = {}  # pequena -> lado em que entrou no desenho da âncora
    for k, (a, lado) in vizinha.items():
        livre_cima, livre_baixo = zonas(a)
        folga = c["folga_em"] * pp
        for escala in (1.0, 0.92, 0.85):  # pode encolher um pouco pra caber, sem ficar ilegível
            w = larg[k] * escala
            if lado == "acima":
                altas = np.where(~livre_cima)[0]
                if not len(altas):
                    break
                # só vãos que começam na 1ª parte da palavra (depois da 1ª letra alta/acento); vão no fim ("sabe")
                # não conta — ali a pequena fica alinhada pela direita, como sempre
                cand = [(i, f) for i, f in trechos(livre_cima)
                        if i > altas[0] and i <= c["vao_inicio_max"] * len(livre_cima) and f - i - 2 * folga >= w]
                if cand:
                    xs[k] = xs[a] + cand[0][0] + folga
                    break
            else:
                pernas = np.where(~livre_baixo)[0]
                if not len(pernas):
                    break
                cand = [(i, f) for i, f in trechos(livre_baixo) if f - i - 2 * folga >= w]
                if cand:
                    xs[k] = xs[a] + cand[-1][1] - folga - w
                    break
        else:
            continue
        if escala < 1.0 and xs[k] is not None and (lado != "acima" or len(np.where(~livre_cima)[0])) and \
                (lado != "abaixo" or len(np.where(~livre_baixo)[0])):
            t, n, f, px, e, g = linhas[k]
            px2 = round(px * escala)
            f2 = truetype(fonte, px2, c.get("peso"))
            linhas[k] = (t, n, f2, px2, e, g)
            larg[k] = largura(t, f2, px2, e)
            mascaras[k] = mascara(t, f2, px2, e)
        encaixe[k] = lado

    # vertical: encaixe pelo desenho das letras, coluna a coluna, contra todas as linhas já colocadas
    def empilhar(xs):
        ys = []
        for k in range(len(linhas)):
            m, topo = mascaras[k]
            if not ys:
                ys.append(0.0)
                continue
            mudou_grupo = linhas[k][5] != linhas[k - 1][5]
            folga = c["folga_em"] * pp + (c["vao_grupos_em"] * pp if mudou_grupo else 0)
            fr = max(int(folga), 1)
            base = np.full(W_TELA * 3, -1e9)
            for j, yj in enumerate(ys):
                pm = mascaras[j][0]
                for cx in np.where(pm.any(0))[0]:
                    gx = int(xs[j]) + cx + W_TELA
                    base[gx - fr:gx + fr + 1] = np.maximum(base[gx - fr:gx + fr + 1], yj + np.where(pm[:, cx])[0][-1])
            # 1) letras nunca encostam: tinta contra tinta, coluna a coluna, contra todas as linhas já colocadas
            need = max((base[int(xs[k]) + cx + W_TELA] + folga - np.where(m[:, cx])[0][0]
                        for cx in np.where(m.any(0))[0]), default=-1e9)
            # 2) distância padrão entre linhas: da linha de base da de cima até o topo das minúsculas da de baixo
            #    (letras altas, acentos e pernas não contam — ficam ao lado)
            pf = linhas[k - 1][2]
            f = linhas[k][2]
            linha_base = ys[-1] - mascaras[k - 1][1] + pf.getmetrics()[0]
            xh = f.getbbox("x")[1] - topo
            tamanhos_diferentes = (linhas[k][1] > 0) != (linhas[k - 1][1] > 0)
            d = c["distancia_em"] if tamanhos_diferentes else c["distancia_mesmo_tamanho_em"]
            alvo = linha_base + d * pp + (c["vao_grupos_em"] * pp if mudou_grupo else 0) - xh
            ys.append(max(need, alvo))
        return ys

    ys = empilhar(xs)
    e0 = min(xs); e1 = max(x + w for x, w in zip(xs, larg))
    xs = [x - e0 + (W_TELA - (e1 - e0)) / 2 for x in xs]
    out = []
    for k, (t, n, f, px, e, g) in enumerate(linhas):
        m, topo = mascaras[k]
        out.append({"txt": t, "px": px, "x": round(xs[k]), "y": ys[k] - topo, "nivel": n, "esp": e,
                    "_yt": ys[k], "_h": m.shape[0]})
    topo_bloco = min(o["_yt"] for o in out)
    base_bloco = max(o["_yt"] + o["_h"] for o in out)
    dy = centro_y - (base_bloco - topo_bloco) / 2 - topo_bloco
    for o in out:
        o["y"] = round(o["y"] + dy)
        del o["_yt"], o["_h"]
    return out


def desenhar(bloco, fonte, tela=(W_TELA, 1920), fundo=(40, 40, 40), peso=None):
    im = Image.new("RGB", tela, fundo)
    d = ImageDraw.Draw(im)
    for o in bloco:
        f = truetype(fonte, o["px"], peso)
        x = o["x"]
        for ch in o["txt"]:
            d.text((x, o["y"]), ch, font=f, fill="white")
            x += avanco(f, ch) + o["esp"] * o["px"]
    return im


def ler(texto):
    """'o que a_maioria|1 / não sabe|2' -> grupos. Palavra com |n tem o nível n (o resto é pequeno);
    "_" junta palavras num trecho só ("tão_sexy|2")."""
    grupos = []
    for g in texto.split(" / "):
        itens, atual = [], []
        for w in g.split():
            if "|" in w:
                p, n = w.rsplit("|", 1)
                p = p.replace("_", " ")
                if int(n) == 0:
                    atual.append(p)
                    continue
                if atual:
                    itens.append((" ".join(atual), 0))
                itens.append((p, int(n)))
                atual = []
            else:
                atual.append(w)
        if atual:
            itens.append((" ".join(atual), 0))
        grupos.append(itens)
    return grupos


if __name__ == "__main__":
    for o in compor(ler(sys.argv[2]), fonte=sys.argv[1]):
        print(o)
