"""EFEITOS VISUAIS NOS QUADROS "SÓ VOCÊ FALANDO" (Amanda, 2026-11-24: "incluir a opção de 'Efeitos' na aba Storyboard").

Ela copia o prompt de um efeito no banco de efeitos (link no topo da aba Storyboard), cola no comentário de um quadro
"Só você falando" e envia; o Claude grava o efeito no plano do vídeo (edicao.json -> "efeitos_visuais") e refaz o storyboard.

  edicao.json -> "efeitos_visuais": [{"id": "<id do catálogo>", "de": s, "ate": s, "params": {...}}]   (anda com o tempo:
                 cortar_video.CAMPOS_INTEIROS e respiros.py)
  motor/efeitos_visuais/catalogo.json: [{"id", "nome", "js", "precisa_recorte": false}]  (efeito novo = uma linha + o js)
  motor/efeitos_visuais/<id>.js: window.EFEITOS["<id>"] = function (el, params, inicio, duracao, tl) { tweens na timeline tl }
                 (como o motor/movimento.js: só tweens na `tl`, determinístico, pra o vídeo final sair igual à prévia)

O último passo da montagem (gerar.py, igual em todo estilo e depois do motor do estilo Amanda, que não muda) chama
aplicar(P): cada efeito vira um clip acima do vídeo dela e abaixo da legenda, no espaço livre acima da cabeça (entre o
topo da área segura e o rosto), e o lugar dele vai pra cache/efeitos_visuais.json (a conferência e o CapCut leem). Sem efeito
no plano, nada muda no index.html. O tocador do storyboard e o preview tocam a própria composição: o efeito aparece em
movimento sem renderizar nada.
"""
import html, json, os, re

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.environ.get("VE_EFEITOS_DIR") or os.path.join(AQUI, "efeitos_visuais")
TRILHA = 5                  # acima do vídeo (0), abaixo da legenda (6)
ALTURA_MIN = 0.05           # menos que isso acima da cabeça: o efeito não cabe (0,08 acusava no C0290 um texto que cabia bem: 2026-11-30)


def catalogo():
    try:
        return {e["id"]: e for e in json.load(open(os.path.join(PASTA, "catalogo.json"), encoding="utf-8"))}
    except (OSError, ValueError):
        return {}


def texto_padrao(fala, n=3):
    """o texto do efeito que escreve (catálogo -> "texto_da_fala"), sem ela ter escrito outro: as primeiras palavras da fala
    do quadro, sem pontuação. A página (prévia na hora) e o storyboard.py (o vídeo) usam esta mesma conta."""
    ps = [re.sub(r"[^\w\-']", "", w) for w in (fala or "").replace("/", " ").split()]
    return " ".join([w for w in ps if w][:n])


# cores que os campos "Cor" oferecem (a página mostra estas bolinhas; o motor só aceita estas)
CORES = [["#FFFFFF", "branco"], ["#FFE14D", "amarelo"], ["#D7FF3C", "verde-limão"], ["#FF5C8A", "rosa"], ["#141414", "preto"]]


def limpar_params(id_, params, fala=""):
    """os campos do efeito (catálogo -> "campos") como vão pro vídeo: exatamente o que ela escreveu ou escolheu, conferido.
    Texto: sem espaços sobrando, até o máximo do campo; vazio = o começo da fala (texto_padrao). Cor e emoji: só os da
    lista; fora dela = o padrão do efeito. A página (prévia) faz a mesma conta (efParams no video.html)."""
    e = catalogo().get(id_) or {}
    params, out = params if isinstance(params, dict) else {}, {}
    for c in e.get("campos") or []:
        k, v = c["chave"], params.get(c["chave"])
        if c["tipo"] == "texto":
            v = " ".join(str(v or "").split())[:int(c.get("max") or 40)].strip()
            out[k] = v or (texto_padrao(fala) if e.get("texto_da_fala") else (e.get("padrao") or {}).get(k, ""))
        elif c["tipo"] == "cor":
            out[k] = v if v in [x[0] for x in CORES] else (e.get("padrao") or {}).get(k, CORES[0][0])
        elif c["tipo"] == "emoji":
            out[k] = v if v in (c.get("opcoes") or []) else (e.get("padrao") or {}).get(k)
    return out


def item(id_, de, ate, fala="", params=None):
    """o efeito escolhido num quadro (fileira "Efeitos" da aba Storyboard) como entra em edicao.json -> efeitos_visuais,
    com os campos que ela preencheu (limpar_params)."""
    it = {"id": id_, "de": round(float(de), 3), "ate": round(float(ate), 3), "escolhido": True}
    pr = limpar_params(id_, params, fala)
    if pr:
        it["params"] = pr
    return it


def escolha(v):
    """o que a página grava em painel.json -> storyboard.efeitos["<n>"]: "<id>" | "nenhum" | {"id", "params"}."""
    return (v.get("id"), v.get("params") or {}) if isinstance(v, dict) else (v, {})


def para_pagina():
    """os efeitos que a fileira "Efeitos" mostra (Amanda, 2026-11-30: como o "Jeito de mostrar" da aba Mídias), com o js
    de cada um: clicar num efeito toca ele na hora sobre o vídeo dela, pela mesma função que monta o vídeo final."""
    out = []
    for e in catalogo().values():
        try:
            js = open(os.path.join(PASTA, e["js"]), encoding="utf-8").read()
        except OSError:
            continue
        out.append({"id": e["id"], "nome": e.get("nome", e["id"]), "explica": e.get("explica", ""), "padrao": e.get("padrao") or {},
                    "campos": e.get("campos") or [], "cores": CORES,
                    "texto_da_fala": bool(e.get("texto_da_fala")), "precisa_recorte": bool(e.get("precisa_recorte")), "js": js})
    return out


def _rostos(P):
    for f in ("rosto.json", "rosto_rapido.json"):
        try:
            return json.load(open(P.path("cache", f), encoding="utf-8")).get("rostos") or []
        except (OSError, ValueError):
            continue
    return []


ALTURA_ABAIXO = 0.20        # embaixo do queixo: o efeito fica perto do rosto, não desce pelo corpo todo


def _rosto_na_tela(P, de, ate, rostos):
    """topo da cabeça e queixo no tempo do efeito, como aparecem na tela: com o zoom do corte quando o estilo guarda
    (cache/layouts.json -> rosto_tela, estilos com layouts); senão o mapa do rosto ([t, x0, topo, x1, queixo])."""
    try:
        tr = [t["rosto_tela"] for t in json.load(open(P.path("cache", "layouts.json"), encoding="utf-8")).get("trechos") or []
              if t.get("rosto_tela") and t["de"] < ate - 0.01 and t["ate"] > de + 0.01]
    except (OSError, ValueError, TypeError, AttributeError):
        tr = []
    if tr:
        return min(r[1] for r in tr), max(r[3] for r in tr)
    rs = [r for r in (_rostos(P) if rostos is None else rostos) if de - 0.5 <= r[0] <= ate + 0.5]
    return min((r[2] for r in rs), default=0.40), max((r[4] for r in rs), default=0.45)


def _legendas(P):
    """[(início, fim, altura na tela)] de cada bloco de legenda da composição como ela foi montada (os dois motores:
    imagens das palavras em px, gerar_layouts.py; o bloco de texto em %, gerar.py)."""
    try:
        pg = open(P.path("composicao", "index.html"), encoding="utf-8").read()
    except (OSError, AttributeError, TypeError):
        return []
    out = []
    for m in re.finditer(r'<div id="cap\d+" class="clip cap[^"]*" data-start="([\d.]+)" data-duration="([\d.]+)"[^>]*>(.{0,600})', pg):
        a, d, dentro = float(m.group(1)), float(m.group(2)), m.group(3)
        px, pc = re.search(r"top:([\d.]+)px", dentro), re.search(r"top:([\d.]+)%", dentro)
        if px or pc:
            out.append((a, a + d, float(px.group(1)) / 1920 if px else float(pc.group(1)) / 100))
    return out


def caixa(P, de, ate, rostos=None, legendas=None):
    """o espaço livre do efeito no tempo dele, em fração da tela [x0, y0, x1, y1], pelo rosto como aparece na tela:
    acima da cabeça (do topo da área segura até o topo da cabeça menos a folga, entre as margens do texto acima do
    coração); se a legenda ficou acima da cabeça (Lugar da legenda, quando coube), o lugar é dela e o efeito vai pra
    baixo do queixo (Amanda, 2026-12-01: "Efeito embaixo do queixo"), com a margem da direita de onde ele termina."""
    from config import tela_segura
    import regras
    T = tela_segura(P.S)
    topo, queixo = _rosto_na_tela(P, de, ate, rostos)
    legs = _legendas(P) if legendas is None else legendas
    if any(a < ate - 0.05 and b > de + 0.05 and y < topo for a, b, y in legs):
        y0 = min(queixo + T["folga_rosto"], T["seguro_base"])
        y1 = max(y0, min(y0 + ALTURA_ABAIXO, T["seguro_base"] - T["folga_base_texto"]))
        return [round(T["seguro_esquerda"], 4), round(y0, 4), round(regras.direita_texto(T, y1), 4), round(y1, 4)]
    return [round(T["seguro_esquerda"], 4), round(T["seguro_topo"], 4), round(T["seguro_direita_alto"], 4),
            round(max(T["seguro_topo"], topo - T["folga_rosto"]), 4)]


def aplicar(P):
    """põe os efeitos do plano na composição (composicao/index.html). Devolve os avisos (efeito que não existe)."""
    E = P.edicao() or {}
    itens = sorted([x for x in E.get("efeitos_visuais") or [] if isinstance(x, dict)], key=lambda x: x.get("de", 0))
    cache = P.path("cache", "efeitos_visuais.json")
    if not itens:
        if os.path.exists(cache):
            os.remove(cache)
        arq = P.path("composicao", "index.html")       # efeito tirado sem a página refeita: sai dela também
        if os.path.exists(arq):
            pg = open(arq, encoding="utf-8").read()
            if INICIO_JS in pg:                         # sem efeito nenhum antes, nada é tocado (igual byte a byte)
                open(arq, "w", encoding="utf-8").write(_sem_efeitos(pg))
        return []
    arq = P.path("composicao", "index.html")
    page = _sem_efeitos(open(arq, encoding="utf-8").read())      # nunca dois: tira os de uma montagem anterior
    C, rostos, legs, avisos = catalogo(), _rostos(P), _legendas(P), []
    clips, codigos, caixas = [], {}, []
    for k, it in enumerate(itens):
        e = C.get(it.get("id"))
        if not e:
            avisos.append(f"o efeito \"{it.get('id')}\" não existe no catálogo e ficou de fora")
            continue
        if e.get("precisa_recorte") and P.p.get("padrao") == "amanda-dinamico":     # o recorte do estilo Amanda é do motor dele
            avisos.append(f"o efeito \"{e.get('nome', e['id'])}\" precisa do seu recorte e ainda não vale no estilo Amanda")
            continue
        de, ate = float(it["de"]), float(it["ate"])
        cx = caixa(P, de, ate, rostos, legs)
        params = dict(e.get("padrao") or {}, **(it.get("params") or {}))
        clips.append(f'<div id="ef{k}" class="clip efeito" data-efeito="{html.escape(e["id"])}" data-start="{de:.3f}" '
                     f'data-duration="{ate - de:.3f}" data-track-index="{TRILHA}" data-params="{html.escape(json.dumps(params, ensure_ascii=False))}" '
                     f'style="position:absolute;left:{cx[0] * 100:.2f}%;top:{cx[1] * 100:.2f}%;width:{(cx[2] - cx[0]) * 100:.2f}%;'
                     f'height:{(cx[3] - cx[1]) * 100:.2f}%"></div>')
        codigos[e["id"]] = open(os.path.join(PASTA, e["js"]), encoding="utf-8").read()
        caixas.append({"id": e["id"], "nome": e.get("nome", e["id"]), "de": de, "ate": ate, "caixa": cx})
    if clips:
        m = re.search(r'<div id="cam" class="cam">.*?</video></div>', page, re.S)
        reg = page.rfind('window.__timelines["main"] = tl;')
        if not m or reg < 0:
            avisos.append("não achei onde pôr os efeitos na composição")
        else:
            js = (INICIO_JS + "\nwindow.EFEITOS = window.EFEITOS || {};\n" + "\n".join(codigos.values()) +
                  "\ndocument.querySelectorAll('.efeito').forEach(function (el) { var f = window.EFEITOS[el.dataset.efeito]; "
                  "if (f) f(el, JSON.parse(el.dataset.params || '{}'), +el.dataset.start, +el.dataset.duration, tl); });\n"
                  + FIM_JS + "\n")
            page = page[:reg] + js + page[reg:]
            page = page[:m.end()] + "\n" + "\n".join(clips) + page[m.end():]
            open(arq, "w", encoding="utf-8").write(page)
    os.makedirs(P.path("cache"), exist_ok=True)
    json.dump(caixas, open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return avisos


INICIO_JS, FIM_JS = "/* efeitos visuais (motor/efeitos_visuais.py) */", "/* fim dos efeitos visuais */"


def _sem_efeitos(page):
    """a página sem os efeitos de uma montagem anterior (o aplicar pode rodar de novo na mesma página sem duplicar)."""
    page = re.sub(r'\n<div id="ef\d+" class="clip efeito"[^>]*></div>', "", page)
    i = page.find(INICIO_JS)
    j = page.find(FIM_JS, i) if i >= 0 else -1
    return page[:i] + page[j + len(FIM_JS) + 1:] if i >= 0 and j >= 0 else page


def no_titulo(E, de, ate):
    """o título do vídeo (edicao.json -> gancho) está na tela em [de, ate]? Ele ocupa o espaço acima da cabeça: nesse
    tempo não entra efeito (2026-11-30, teste no C0290: o "Texto que surge" ficou em cima do título)."""
    g = E.get("gancho") if isinstance(E.get("gancho"), dict) else None
    return bool(g and (g.get("texto") or "").strip() and g.get("de", 0) < ate - 0.05 and g.get("ate", 0) > de + 0.05)


def com_midia(E, de, ate):
    """o tempo [de, ate] tem foto ou vídeo no plano (trecho com outro jeito que não "só você falando", ou cartão com foto)?
    A conferência e o storyboard.py (antes de gravar o efeito escolhido na fileira) usam a mesma conta."""
    return bool([t for t in E.get("trechos") or [] if t.get("de", 0) < ate - 0.05 and t.get("ate", 0) > de + 0.05
                 and t.get("layout") != "B1"] +
                [k for k in E.get("cards") or [] if isinstance(k, dict) and k.get("arquivo") and k.get("jeito") != "B1"
                 and k.get("de", 0) < ate - 0.05 and k.get("ate", 0) > de + 0.05])


def problemas(P):
    """o que a conferência automática acusa: efeito que não coube acima da cabeça, que encosta no rosto ou que caiu
    num momento com foto ou vídeo (efeito só nos quadros "Só você falando")."""
    try:
        caixas = json.load(open(P.path("cache", "efeitos_visuais.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return []
    E, rostos, out = P.edicao() or {}, _rostos(P), []
    for c in caixas:
        de, ate, cx = c["de"], c["ate"], c["caixa"]
        if cx[3] - cx[1] < ALTURA_MIN:
            out.append({"t": de, "tipo": "efeito", "texto": f"o efeito \"{c['nome']}\" não coube fora do seu rosto"})
        if any(de <= r[0] <= ate and r[2] < cx[3] - 0.005 and r[4] > cx[1] + 0.005 and r[1] < cx[2] and r[3] > cx[0] for r in rostos):
            out.append({"t": de, "tipo": "efeito", "texto": f"o efeito \"{c['nome']}\" encosta no seu rosto"})
        if no_titulo(E, de, ate):
            out.append({"t": de, "tipo": "efeito", "texto": f"o efeito \"{c['nome']}\" caiu em cima do título do vídeo"})
        if com_midia(E, de, ate):
            out.append({"t": de, "tipo": "efeito", "texto": f"o efeito \"{c['nome']}\" caiu num momento com foto ou vídeo "
                                                            "(efeito só nos quadros \"Só você falando\")"})
    return out
