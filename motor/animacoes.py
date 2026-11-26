"""Animações das fotos e vídeos (Amanda, 2026-11-17) — motion design de como as mídias de um momento aparecem no vídeo.

Vale pra todo padrão. Ela escolhe na aba Mídias, embaixo do "Jeito de mostrar" de cada lugar (midias.json ->
lugares[i].animacao); o Claude aplica no edicao.json (trechos[i].animacao, + trechos[i].animacao_midias com as outras
opções do lugar quando a animação usa mais imagens que as escolhidas: grade, mural, órbita) e o montar_layouts.py desenha.

Este arquivo só faz CONTA (onde cada imagem fica, com que inclinação e em que instante entra): funções puras, testadas
no testar.py. Nada de ffmpeg aqui. Medidas em % da tela (0–100), tempos em segundos a partir do começo do trecho.

Cada item devolvido por `planejar`:
  {"caixa": [x0, y0, x1, y1], "inclinacao": graus, "anim": {...}, "polaroide": True (só nas polaroides)}
  anim["tipo"]:
    "pop"   entra crescendo (escala ini -> 1) e aparecendo, em st, durante dur
    "cai"   cai de cima até o lugar (polaroide), em st, durante dur
    "pisca" fica o tempo todo; acende na vez dele e apaga nas outras (período, vez, n)
    "orbita" gira em volta dela (centro cx, cy; raios rx, ry; fase; volta_s); a montagem desenha cada cartão atrás dela
             (quando o seno do ângulo é negativo) e na frente (o resto), com ela recortada no meio
"""
import math

# o catálogo que a página mostra (nome e explicação em português claro) — mesma ordem dos cartões
# SÓ AS QUE ELA ESCOLHEU (Amanda, 2026-11-23: "A animação 'Mural de vídeos', que inclusive pode mudar o nome só para
# 'Mural' pois deve acomodar vídeos e fotos, está bugado e não respeita minha seleção de itens. o dashboard não me deixa
# selecionar a quantidade necessária. além disso, não está removendo a seleção quando clico novamente"): grade, mural e
# órbita usam só as opções que ela escolheu (até "max": 9, 12, 5), repetidas até encher os quadros (quantas); nunca mais
# as outras opções do lugar (a que ela tirava continuava no mural). "usa_outras" = enche os quadros repetindo as dela.
CATALOGO = [
    {"id": "pilha", "nome": "Pilha de fotos", "explica": "as fotos entram uma a uma, empilhadas e inclinadas, acima da sua cabeça",
     "min": 1, "max": 3},
    {"id": "polaroides", "nome": "Polaroides caindo", "explica": "polaroides inclinadas caem ao seu lado, uma depois da outra",
     "min": 1, "max": 3},
    {"id": "grade", "nome": "Grade de fotos", "explica": "uma grade como o rolo da câmera se enche quadro a quadro ao seu lado",
     "min": 1, "max": 9, "usa_outras": True},
    {"id": "mural", "nome": "Mural", "explica": "a tela se enche de fotos e vídeos que entram um a um, bem rápido, e volta pra você",
     "min": 1, "max": 12, "usa_outras": True, "tela_inteira": True},
    {"id": "faixas", "nome": "Três faixas", "explica": "a tela se divide em 3 faixas que acendem uma de cada vez",
     "min": 1, "max": 3, "tela_inteira": True},
    {"id": "orbita", "nome": "Órbita", "explica": "cartões giram em volta de você, passando atrás da sua cabeça e na frente",
     "min": 1, "max": 5, "usa_outras": True, "recorte": True},
]
# animações em que o BLOCO inteiro pode ser movido e mudar de tamanho no Ajuste fino (Amanda, 2026-11-17: "precisa
# permitir que aumente ou diminua a proporção do bloco todo da animação na tela, mas não dá pra mudar a posição de
# elementos em específico, porque quem define a lógica é a animação"). Tela inteira e órbita (gira em volta dela) não.
BLOCO_MOVEL = {"pilha", "polaroides", "grade"}
IDS = [a["id"] for a in CATALOGO]
POR_ID = {a["id"]: a for a in CATALOGO}

# jeitos de mostrar em que a animação não entra: só você falando (sem mídia) e b-roll na tela inteira (uma mídia, sem
# sobreposição — Amanda, 2026-11-17)
JEITOS_SEM_ANIMACAO = ("B1", "B2", "B3", "B4", "L01", "L09G", "L15G", "LTM", "LTD")   # + Topo mesclado: uma imagem só   # + Topo/Embaixo maior: uma foto de lado a lado

INTERVALO = {"pilha": 0.22, "polaroides": 0.35, "grade": 0.09, "mural": 0.07}
ENTRADA = {"pilha": 0.3, "polaroides": 0.5, "grade": 0.22, "mural": 0.18}


def quantas(tipo, n_escolhidas):
    """quantas imagens a animação usa: as escolhidas (até o máximo) e, nas que usam as outras opções, completa até o
    número dela (grade 9, mural 12, órbita 5) repetindo se faltar."""
    A = POR_ID[tipo]
    alvo = {"grade": 9, "mural": 12, "orbita": 5}.get(tipo)
    if alvo:
        return alvo
    return max(A["min"], min(A["max"], n_escolhidas))


def _zona_livre(face, tela, altura_min=14.0):
    """a zona fora do rosto: acima da cabeça (do topo seguro até a cabeça) ou, se não couber, abaixo do queixo (até a
    margem de baixo). face = [x0, y0, x1, y1] em fração da tela. Devolve [y0, y1] em %."""
    topo = tela["seguro_topo"] * 100
    base = tela["seguro_base"] * 100
    folga = tela.get("folga_rosto", 0.02) * 100
    acima = [topo, face[1] * 100 - folga]
    abaixo = [face[3] * 100 + folga, base]
    if acima[1] - acima[0] >= altura_min:
        return acima, "acima"
    return abaixo, "abaixo"


def planejar(tipo, n, face, tela, dur):
    """lista de n itens (um por imagem, na ordem) pra animação `tipo` num trecho de `dur` s.
    face: rosto dela na tela [x0, y0, x1, y1] (fração) ou None; tela: config.tela_segura(S)."""
    if tipo not in POR_ID:
        raise ValueError(f"animação desconhecida: {tipo}")
    face = face or [0.3, 0.18, 0.7, 0.45]
    ml, mr = tela["midia_esquerda"] * 100, tela["midia_direita"] * 100
    out = []
    if tipo == "pilha":
        (z0, z1), _ = _zona_livre(face, tela)
        h = min(z1 - z0, 22.0)
        w = min(h * 1920 / 1080 * 0.78, 30.0)  # cartão em pé (~3:4 na tela)
        passo = min(w * 0.62, (mr - ml - w) / max(n - 1, 1)) if n > 1 else 0   # cada uma mostra boa parte dela
        x_ini = 50 - (w + passo * (n - 1)) / 2
        angs = [-8, 5, -3]
        for k in range(n):
            x0 = x_ini + k * passo
            y0 = z0 + (z1 - z0 - h) / 2 + (2.0 if k % 2 else 0.0)
            out.append({"caixa": [x0, y0, x0 + w, y0 + h], "inclinacao": angs[k % 3],
                        "anim": {"tipo": "pop", "st": 0.1 + k * INTERVALO["pilha"], "dur": ENTRADA["pilha"], "ini": 0.55}})
    elif tipo == "polaroides":
        # ao lado do rosto, nunca em cima: cada lado tem a largura que sobra entre a margem das mídias e o rosto (com
        # folga); polaroide de 20–30% da largura. Sem espaço dos lados, elas caem embaixo do queixo, lado a lado.
        folga = tela.get("folga_rosto", 0.02) * 100
        esq = (ml, face[0] * 100 - folga)
        dir_ = (face[2] * 100 + folga, mr)
        lados = sorted([("esq", esq), ("dir", dir_)], key=lambda x: -(x[1][1] - x[1][0]))
        angs = [-7, 6, -4]
        livres = [(nm, z) for nm, z in lados if z[1] - z[0] >= 20.0]
        if livres:
            y_base = max(tela["seguro_topo"] * 100 + 2, face[1] * 100 - 2)
            for k in range(n):
                nm, (z0, z1) = livres[k % len(livres)]
                w = min(30.0, z1 - z0)
                h = w * 1080 / 1920 * 1.18
                x0 = z0 if nm == "dir" else z1 - w
                y0 = min(y_base + (8.0 if k % 2 else 0.0) + (h * 0.55) * (k // len(livres)), tela["seguro_base"] * 100 - h)
                out.append({"caixa": [x0, y0, x0 + w, y0 + h], "inclinacao": angs[k % 3], "polaroide": True,
                            "anim": {"tipo": "cai", "st": 0.1 + k * INTERVALO["polaroides"], "dur": ENTRADA["polaroides"]}})
        else:
            (z0, z1), _ = _zona_livre(face, tela)
            h = min(z1 - z0, 22.0)
            w = h * 1920 / 1080 / 1.18
            passo = min(w + 2, (mr - ml - w) / max(n - 1, 1)) if n > 1 else 0
            x_ini = 50 - (w + passo * (n - 1)) / 2
            for k in range(n):
                x0 = x_ini + k * passo
                out.append({"caixa": [x0, z0, x0 + w, z0 + h], "inclinacao": angs[k % 3], "polaroide": True,
                            "anim": {"tipo": "cai", "st": 0.1 + k * INTERVALO["polaroides"], "dur": ENTRADA["polaroides"]}})
    elif tipo == "grade":
        (z0, z1), _ = _zona_livre(face, tela, altura_min=18.0)
        lado = min((z1 - z0) / 3 * 1920 / 1080, (mr - ml) / 3 * 0.8)   # quadrado na tela, em % da largura
        g = 0.8
        tw = (lado - g)                                                  # largura de cada quadrado (%)
        th = tw * 1080 / 1920                                            # altura (%)
        gw = 3 * tw + 2 * g
        x_ini = mr - gw                                                   # encostada na direita, como no modelo
        y_ini = z0 + (z1 - z0 - (3 * th + 2 * g * 1080 / 1920)) / 2
        for k in range(n):
            r, c = divmod(k % 9, 3)
            x0 = x_ini + c * (tw + g)
            y0 = y_ini + r * (th + g * 1080 / 1920)
            out.append({"caixa": [x0, y0, x0 + tw, y0 + th], "inclinacao": 0,
                        "anim": {"tipo": "pop", "st": 0.1 + k * INTERVALO["grade"], "dur": ENTRADA["grade"], "ini": 0.4}})
    elif tipo == "mural":
        cols, rows = 3, 4
        g = 0.8
        tw = (100 - (cols + 1) * g) / cols
        th = (100 - (rows + 1) * g * 1080 / 1920) / rows
        for k in range(n):
            r, c = divmod(k % 12, cols)
            x0 = g + c * (tw + g)
            y0 = g * 1080 / 1920 + r * (th + g * 1080 / 1920)
            out.append({"caixa": [x0, y0, x0 + tw, y0 + th], "inclinacao": 0,
                        "anim": {"tipo": "pop", "st": 0.05 + k * INTERVALO["mural"], "dur": ENTRADA["mural"], "ini": 0.5}})
    elif tipo == "faixas":
        g = 0.6
        tw = (100 - 2 * g) / 3
        per = 0.35 * 3
        for k in range(n):
            x0 = k * (tw + g)
            out.append({"caixa": [x0, 0, x0 + tw, 100], "inclinacao": 0,
                        "anim": {"tipo": "pisca", "periodo": per, "vez": k, "n": 3}})
    elif tipo == "orbita":
        cx = (face[0] + face[2]) / 2 * 100
        cy = min(face[3] * 100 + 6.0, 62.0)           # na altura do pescoço/peito: passa atrás da cabeça e na frente
        rx = max(30.0, min(cx - ml + 4, mr - cx + 4, 40.0))
        ry = 7.0
        w = 17.0
        h = w * 1920 / 1080 * 0.42 * 1.35
        volta = max(2.4, min(dur, 4.0))
        for k in range(n):   # um item por cartão; a montagem desenha cada um duas vezes (atrás dela e na frente)
            fase = 2 * math.pi * k / n
            out.append({"caixa": [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], "inclinacao": [-8, 6, -4, 8, -6][k % 5],
                        "anim": {"tipo": "orbita", "cx": cx, "cy": cy, "rx": rx, "ry": ry, "fase": fase, "volta_s": volta}})
    return out


def orbita_pos(A, t):
    """posição (centro, em %) e profundidade (−1 atrás … +1 na frente) de um cartão da órbita no instante t."""
    ang = A["fase"] + 2 * math.pi * t / A["volta_s"]
    return A["cx"] + A["rx"] * math.cos(ang), A["cy"] + A["ry"] * math.sin(ang), math.sin(ang)


def bloco(plano):
    """a caixa que envolve todas as fotos da animação [x0, y0, x1, y1] (% da tela), ou None."""
    cs = [it["caixa"] for it in plano or [] if it.get("caixa")]
    if not cs:
        return None
    return [min(c[0] for c in cs), min(c[1] for c in cs), max(c[2] for c in cs), max(c[3] for c in cs)]


def mover_bloco(plano, alvo):
    """o mesmo plano com o bloco inteiro no lugar `alvo` (% da tela): muda de tamanho por igual (a proporção do bloco
    não muda) e fica centrado no alvo. As posições de cada foto DENTRO do bloco continuam as da animação."""
    b = bloco(plano)
    if not b or not alvo:
        return plano
    bw, bh = max(b[2] - b[0], 0.01), max(b[3] - b[1], 0.01)
    k = min((alvo[2] - alvo[0]) / bw, (alvo[3] - alvo[1]) / bh)
    ox = alvo[0] + ((alvo[2] - alvo[0]) - bw * k) / 2
    oy = alvo[1] + ((alvo[3] - alvo[1]) - bh * k) / 2
    out = []
    for it in plano:
        it = dict(it)
        if it.get("caixa"):
            c = it["caixa"]
            it["caixa"] = [round(ox + (c[0] - b[0]) * k, 3), round(oy + (c[1] - b[1]) * k, 3),
                           round(ox + (c[2] - b[0]) * k, 3), round(oy + (c[3] - b[1]) * k, 3)]
        out.append(it)
    return out


# A CONTA DA PRÉVIA NA HORA DO CLIQUE (Amanda, 2026-11-23: "o desenho das animações não deveria acontecer para todos os
# frames da aba Mídias, e sim só se o usuário clicar na opção de animação para visualizar"). Antes o midias_quadros.py
# gravava no midias.json a conta de todas as animações em todos os momentos (~1/3 do arquivo, usada em 0 a 2 momentos).
# Agora ele grava só o rosto usado (`anim_rosto`) e o servidor faz a conta do momento pedido (< 1 ms), com a MESMA
# função da montagem (planejar) e o mesmo rosto: conferido idêntico ao que ficava guardado (IMG_1238 20/20, C0290 42/44;
# os 2 diferentes eram momentos unidos depois, com a duração velha guardada).
def _redondo(it):
    return {"caixa": [round(v, 2) for v in it["caixa"]], "inclinacao": it["inclinacao"], "polaroide": bool(it.get("polaroide")),
            "anim": {k: (round(v, 3) if isinstance(v, float) else v) for k, v in it["anim"].items()}}


def planos(tipo, rosto, tela, dur):
    """{"1": [...], "2": [...], ...}: a animação `tipo` pra cada número de fotos que a página pode mostrar."""
    ns = sorted({quantas(tipo, k) for k in (1, 2, 3)})
    return {str(n): [_redondo(it) for it in planejar(tipo, n, rosto, tela, dur)] for n in ns}


def rosto_do_lugar(pd, l, S, E=None):
    """o rosto que a prévia usa no momento `l` (o mesmo do midias_quadros.py): o que ele gravou (`anim_rosto`); senão
    (arquivo de antes de 2026-11-23) o mapa do rosto no meio do momento, ou o rosto achado no quadro dele."""
    import json, os
    if "anim_rosto" in l:
        return l["anim_rosto"]
    ler = lambda *p: json.load(open(os.path.join(pd, *p), encoding="utf-8")) if os.path.exists(os.path.join(pd, *p)) else {}
    R = ler("cache", "rosto.json").get("rostos") or []
    from config import tem_layouts_proprios
    cards = [c for c in ((E or {}).get("cards") or []) if isinstance(c, dict)]
    if not R and S.get("modo") != "narrado" and not tem_layouts_proprios(S) and cards:
        R = ler("cache", "rosto_rapido.json").get("rostos") or []
    t = (l["de"] + l["ate"]) / 2
    r = min(R, key=lambda x: abs(x[0] - t)) if R else None
    if r and abs(r[0] - t) < 1.5:
        return [r[1], r[2], r[3], r[4]]
    q = l.get("quadro")
    src = (q if os.path.isabs(q) else os.path.join(pd, q)) if q else ""
    if src and os.path.exists(src):
        return ler("cache", "midias", "rostos.json").get(f"{os.path.basename(src)}:{int(os.path.getmtime(src))}")
    return None
