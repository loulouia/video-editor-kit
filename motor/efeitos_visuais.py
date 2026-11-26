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
ALTURA_MIN = 0.08           # menos que isso acima da cabeça: o efeito não cabe


def catalogo():
    try:
        return {e["id"]: e for e in json.load(open(os.path.join(PASTA, "catalogo.json"), encoding="utf-8"))}
    except (OSError, ValueError):
        return {}


def _rostos(P):
    for f in ("rosto.json", "rosto_rapido.json"):
        try:
            return json.load(open(P.path("cache", f), encoding="utf-8")).get("rostos") or []
        except (OSError, ValueError):
            continue
    return []


def caixa(P, de, ate, rostos=None):
    """o espaço livre acima da cabeça durante o efeito, em fração da tela [x0, y0, x1, y1]: do topo da área segura até
    o ponto mais alto do rosto no tempo do efeito (com a folga do rosto), entre as margens do texto acima do coração."""
    from config import tela_segura
    T = tela_segura(P.S)
    rs = [r for r in (_rostos(P) if rostos is None else rostos) if de - 0.5 <= r[0] <= ate + 0.5]
    topo_rosto = min((r[2] for r in rs), default=0.40)
    return [round(T["seguro_esquerda"], 4), round(T["seguro_topo"], 4), round(T["seguro_direita_alto"], 4),
            round(max(T["seguro_topo"], topo_rosto - T["folga_rosto"]), 4)]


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
    C, rostos, avisos = catalogo(), _rostos(P), []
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
        cx = caixa(P, de, ate, rostos)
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
            out.append({"t": de, "tipo": "efeito", "texto": f"o efeito \"{c['nome']}\" não coube acima da sua cabeça"})
        if any(de <= r[0] <= ate and r[2] < cx[3] - 0.005 and r[1] < cx[2] and r[3] > cx[0] for r in rostos):
            out.append({"t": de, "tipo": "efeito", "texto": f"o efeito \"{c['nome']}\" encosta no seu rosto"})
        com_midia = [t for t in E.get("trechos") or [] if t.get("de", 0) < ate - 0.05 and t.get("ate", 0) > de + 0.05
                     and t.get("layout") != "B1"] + \
                    [k for k in E.get("cards") or [] if isinstance(k, dict) and k.get("arquivo") and k.get("jeito") != "B1"
                     and k.get("de", 0) < ate - 0.05 and k.get("ate", 0) > de + 0.05]
        if com_midia:
            out.append({"t": de, "tipo": "efeito", "texto": f"o efeito \"{c['nome']}\" caiu num momento com foto ou vídeo "
                                                            "(efeito só nos quadros \"Só você falando\")"})
    return out
