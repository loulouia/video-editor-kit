"""EFEITOS VISUAIS NOS QUADROS "SÓ VOCÊ FALANDO" (Amanda, 2026-11-24: "incluir a opção de 'Efeitos' na aba Storyboard").

Ela escolhe o efeito na fileira "Efeitos" de um quadro da aba Storyboard e preenche os campos dele; com o storyboard
aprovado, o efeito entra no plano do vídeo (edicao.json -> "efeitos_visuais") com os campos conferidos por limpar_params.

  edicao.json -> "efeitos_visuais": [{"id": "<id do catálogo>", "de": s, "ate": s, "params": {...}}]   (anda com o tempo:
                 cortar_video.CAMPOS_INTEIROS e respiros.py)
  motor/efeitos_visuais/catalogo.json: uma linha por efeito; motor/efeitos_visuais/<id>/: efeito.js, preview.mp4,
                 preview.jpg e os sons. O contrato único (efeito novo nunca cria regra nova): motor/efeitos_visuais/CONTRATO.md

O último passo da montagem (gerar.py, igual em todo estilo e depois do motor do estilo Amanda, que não muda) chama
aplicar(P), pela camada de cada efeito: "acima" (no espaço livre acima da cabeça) e "tela" (a tela inteira) viram um
clip acima do vídeo dela e abaixo da legenda, montado ao vivo pela mesma função da prévia; "atras" (atrás dela) sai
desenhado sozinho, com o contorno dela vazado (efeito_atras: uma cópia só dela); "fundo" (o fundo dela se mexe, ela fica
parada na frente) sai feito pelo motor, com a sala sem ela e ela recortada por cima (efeito_fundo); "camadas" (o quadro
se abre em folhas: a sala, ela, a fala e a voz) sai feito pelo motor, com cada folha num vídeo (efeito_camadas). "atras",
"fundo" e "camadas" são as camadas PRONTAS: o motor faz o arquivo e o vídeo e a prévia tocam esse mesmo arquivo. O lugar de cada um vai pra
cache/efeitos_visuais.json (a conferência e o CapCut leem). Sem efeito no plano, nada muda no index.html.
"""
import hashlib, html, json, os, re, shutil, subprocess, sys, wave

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.environ.get("VE_EFEITOS_DIR") or os.path.join(AQUI, "efeitos_visuais")
TRILHA = 5                  # acima do vídeo (0), abaixo da legenda (6)
# as bases em que ela está falando, sem foto ou vídeo: você falando e, em vídeo antigo, em preto e branco e com o zoom da
# antiga "frase de impacto" (aposentados, jeitos.md). Efeito e "Dividir este quadro" valem nelas; a tela preta só com
# texto (B4) não.
SO_FALANDO = ("B1", "B2", "B3")
# onde o efeito fica (catálogo -> "camada"; Amanda, 2026-12-02: efeito com pasta própria e camadas): "acima" = no espaço
# livre acima da cabeça (o de sempre); "tela" = a tela inteira, por cima dela e abaixo da legenda (pode cobrir o rosto:
# exceção dela, só nos efeitos curtos que terminam num corte, como o Mergulho na letra). Um efeito que precisa de mais
# de um arquivo mora numa pasta dentro de motor/efeitos_visuais/ (catálogo -> "js": "<pasta>/efeito.js").
TELA_INTEIRA = [0.0, 0.0, 1.0, 1.0]
# as camadas que o motor entrega prontas, num arquivo (o mesmo pro vídeo e pra prévia da fileira): "atras" (o efeito
# passa atrás dela), "fundo" (a sala dela sem ela se mexe e ela fica na frente, recortada; 2026-12-05, Zoom vertigem) e
# "camadas" (o quadro se abre em folhas soltas: a sala sem ela, ela recortada e o vídeo dela, com a fala e a voz do quadro;
# 2026-12-05, Camadas que se abrem)
PRONTAS = ("atras", "fundo", "camadas")
CAMADAS = ("acima", "tela") + PRONTAS       # as camadas que o motor sabe montar (a conferência recusa outra)
INTEIRAS = ("tela", "fundo", "camadas")     # as camadas que ocupam a tela inteira (a caixa é a tela toda)
# campo "imagem" (Amanda, 2026-12-06, Mensagem de voz: "deixe opção para o usuário carregar uma imagem (precisa ser leve
# e se não for leve comprima ao máximo para não perder a nitidez, mas também não pesar no vídeo)"): a imagem que ela
# carrega fica no vídeo (projetos/<slug>/efeitos_imagens/), com o lado menor reduzido ao do campo (catálogo -> "lado") e comprimida;
# o nome é o conteúdo dela (a mesma imagem duas vezes = um arquivo só). Vazio = o de fábrica do efeito.
IMAGENS = "efeitos_imagens"
NOME_IMAGEM = re.compile(r"[0-9a-f]{16}\.(jpg|png)")
IMAGEM_LADO = 800           # o lado menor de fábrica (px), se o campo não diz


def guardar_imagem(P, dados, lado=None):
    """a imagem que ela carregou num campo "imagem": o lado menor reduzido ao do campo (nunca aumentada), sem dados da câmera, em
    JPEG (qualidade 86, progressivo) ou PNG (só se tiver transparência de verdade). Grava em efeitos_imagens/ e na
    composição (pra prévia da fileira) e devolve o nome. Imagem que não abre = ValueError."""
    import io
    from PIL import Image, ImageOps
    try:
        im = Image.open(io.BytesIO(dados))
        im = ImageOps.exif_transpose(im)
    except Exception:
        im = _heic(dados)           # a foto do iPhone (HEIC): o Mac converte (sips) ou o ffmpeg
        if im is None:
            raise ValueError("esse arquivo não parece uma imagem: mande em jpg, png, webp ou heic")
    lado = int(lado or IMAGEM_LADO)
    if min(im.size) > lado:             # o lado menor fica no tamanho do campo (a imagem cobre o espaço sem perder nitidez)
        k = lado / min(im.size)
        im = im.resize((max(1, round(im.size[0] * k)), max(1, round(im.size[1] * k))), Image.LANCZOS)
    transp = im.mode in ("RGBA", "LA", "P") and im.convert("RGBA").getextrema()[3][0] < 255
    out = io.BytesIO()
    if transp:
        im.convert("RGBA").save(out, "PNG", optimize=True)
        ext = "png"
    else:
        im.convert("RGB").save(out, "JPEG", quality=86, optimize=True, progressive=True)
        ext = "jpg"
    b = out.getvalue()
    nome = hashlib.sha1(b).hexdigest()[:16] + "." + ext
    for pasta in (P.path(IMAGENS), P.path("composicao", "assets", "efeitos", "imagens")):
        os.makedirs(pasta, exist_ok=True)
        if not os.path.exists(os.path.join(pasta, nome)):
            open(os.path.join(pasta, nome), "wb").write(b)
    return nome


def _heic(dados):
    """uma imagem que o Pillow não abre (HEIC do iPhone), convertida em PNG pelo sips (Mac) ou pelo ffmpeg; None se não der."""
    import tempfile
    from PIL import Image
    with tempfile.TemporaryDirectory() as d:
        src, png = os.path.join(d, "foto.heic"), os.path.join(d, "foto.png")
        open(src, "wb").write(dados)
        for cmd in (["sips", "-s", "format", "png", src, "--out", png], ["ffmpeg", "-v", "error", "-y", "-i", src, "-frames:v", "1", png]):
            try:
                subprocess.run(cmd, capture_output=True, timeout=60)
                if os.path.isfile(png):
                    im = Image.open(png)
                    im.load()
                    return im
            except Exception:   # noqa: BLE001  (sem o programa ou arquivo estranho: tenta o próximo)
                continue
    return None


def imagem_valida(P, v):
    """o valor de um campo "imagem" como vai pro vídeo: o nome de uma imagem que ela carregou neste vídeo, ou vazio."""
    v = str(v or "")
    return v if NOME_IMAGEM.fullmatch(v) and (P is None or os.path.isfile(P.path(IMAGENS, v))) else ""


def imagens_no(e, params, P, destino, url):
    """os campos "imagem" do efeito como o efeito recebe: o arquivo copiado pra destino e o endereço (url + nome) no
    lugar do nome; imagem que sumiu = vazio (o de fábrica do efeito)."""
    out = dict(params)
    for c in e.get("campos") or []:
        if c["tipo"] != "imagem":
            continue
        v, out[c["chave"]] = out.get(c["chave"]) or "", ""
        src = P.path(IMAGENS, v) if NOME_IMAGEM.fullmatch(v) else None
        if src and os.path.isfile(src):
            os.makedirs(destino, exist_ok=True)
            shutil.copy2(src, os.path.join(destino, v))
            out[c["chave"]] = url + v
    return out


def camada(e):
    return (e or {}).get("camada") or "acima"


def caixa_do(e, P, de, ate, rostos=None, legendas=None):
    """o lugar do efeito pela camada dele: tela inteira, ou o espaço livre acima da cabeça (caixa)."""
    return (list(TELA_INTEIRA) if camada(e) in INTEIRAS else caixa_atras(P, de, ate, rostos=rostos) if camada(e) == "atras"
            else caixa(P, de, ate, rostos, legendas))
ALTURA_MIN = 0.05           # menos que isso acima da cabeça: o efeito vai pra baixo do queixo (0,08 errava no C0290: 2026-11-30)
CAIXA_MINIMA = 0.01         # a caixa nunca sai com altura zero (o efeito leria "sem caixa" e desenharia no tamanho cheio)


def catalogo():
    try:
        return {e["id"]: e for e in json.load(open(os.path.join(PASTA, "catalogo.json"), encoding="utf-8"))}
    except (OSError, ValueError):
        return {}


def palavra_padrao(fala, maximo=None):
    """o texto de fábrica dos efeitos de uma palavra só (catálogo -> "texto_da_fala": "palavra", como o Mergulho na
    letra): a palavra mais longa da fala do quadro que cabe no campo (a primeira, no empate), sem pontuação."""
    ps = [w for w in (re.sub(r"[^\w\-']", "", w) for w in (fala or "").replace("/", " ").split()) if w]
    cabem = [w for w in ps if not maximo or len(w) <= maximo]
    return max(cabem, key=len) if cabem else (max(ps, key=len)[:maximo] if ps else "")


def texto_padrao(fala, n=3, maximo=None):
    """o texto do efeito que escreve (catálogo -> "texto_da_fala"), sem ela ter escrito outro: as primeiras palavras da fala
    do quadro, sem pontuação, só as que cabem no campo (nunca corta uma palavra no meio, só se a primeira já não couber).
    A página (prévia na hora) e o storyboard.py (o vídeo) usam esta mesma conta."""
    ps = [w for w in (re.sub(r"[^\w\-']", "", w) for w in (fala or "").replace("/", " ").split()) if w][:n]
    while maximo and len(ps) > 1 and len(" ".join(ps)) > maximo:
        ps.pop()
    return " ".join(ps)[:maximo] if maximo else " ".join(ps)


# o volume de cada som do efeito (Amanda, 2026-12-02: "reduzir/aumentar volume dos sons e também deixar sem sons (um ou
# mais)"; os sons vêm sempre ligados): a fileira tem 3 barrinhas, e "sem" desliga. Multiplica o volume de fábrica do
# som (catálogo -> sons[].volume), com teto 1 (nunca estoura). A página usa esta mesma tabela (para_pagina).
NIVEIS_SOM = {"baixo": 0.5, "normal": 1.0, "alto": 1.6}
COR_LIVRE = re.compile(r"#[0-9A-Fa-f]{6}")


def volume_som(base, nivel):
    """o volume que vai pro vídeo: o de fábrica vezes o nível dela, com teto 1; None = som desligado."""
    return None if nivel == "sem" else round(min(1.0, float(base) * NIVEIS_SOM.get(nivel, 1.0)), 3)


# cores que os campos "Cor" oferecem (a página mostra estas bolinhas; o motor só aceita estas)
CORES = [["#FFFFFF", "branco"], ["#FFE14D", "amarelo"], ["#D7FF3C", "verde-limão"], ["#FF5C8A", "rosa"], ["#141414", "preto"]]


def opcoes(P):
    """as cores e as fontes que os campos oferecem neste vídeo (Amanda, 2026-12-02: "a fonte do estilo e as cores do
    próprio vídeo + a opção de o usuário escolher a cor da placa e a fonte"). Cores (campo "cor" com "cores": "video"):
    o destaque e o texto escolhidos nas Escolhas (senão os do estilo), as da paleta da marca, preto e branco; a de
    fábrica (cor_padrao) é a primeira que aparece bem atrás da legenda. Fontes (campo "fonte"): a fonte do vídeo (a das Escolhas, senão a do estilo; a de fábrica), as do
    sistema e as da marca: [valor, nome, caminho do arquivo]."""
    import config
    cores, fontes = [], []
    if P is not None:
        cv = P.cores_video()
        cores += [[cv["destaque"], "destaque do vídeo"], [cv["texto"], "texto do vídeo"]]
        cores += [[c.get("hex"), "da marca"] for c in (getattr(P, "M", None) or {}).get("cores") or [] if c.get("hex")]
        fontes.append(["video", "Fonte do vídeo", P.fonte_video()[0]])
    cores += [["#141414", "preto"], ["#FFFFFF", "branco"]]
    vistas, cs = set(), []
    for hx, nome in cores:
        if hx and hx.upper() not in vistas:
            vistas.add(hx.upper())
            cs.append([hx.upper(), nome])
    # a de fábrica: a primeira que aparece bem atrás da legenda (placa branca com legenda branca some a legenda)
    leg = (P.cores_video()["texto"] if P is not None else "#FFFFFF").upper()
    padrao = next((hx for hx, _ in cs if abs(_luz(hx) - _luz(leg)) >= 0.4), "#141414" if _luz(leg) > 0.5 else "#FFFFFF")
    for f in config.fontes_sistema():
        fontes.append([f["arquivo"], f["nome"], config.arquivo_fonte_escolhida(f["arquivo"], "")])
    if P is not None:
        for f in (getattr(P, "M", None) or {}).get("fontes") or []:
            arq = config.arquivo_fonte_escolhida(f.get("arquivo"), P.marca_dir)
            if arq:
                fontes.append([f["arquivo"], f.get("nome") or os.path.basename(arq), arq])
    destaque = (P.cores_video()["destaque"] if P is not None else "#FFFFFF").upper()
    return {"cores": cs, "cor_padrao": padrao, "destaque": destaque, "texto": leg, "fontes": [x for x in fontes if x[2]]}


def _luz(hx):
    """o claro de uma cor (0 = preto, 1 = branco)."""
    try:
        r, g, b = (int(hx.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return 1.0
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# AS CORES DE FÁBRICA DOS EFEITOS (Amanda, 2026-12-06: "Aprovo as regras"; o efeito nunca nasce com cor inventada): no
# catálogo, todo campo de cor ("cores": "video") vem com "destaque" (a cor de destaque do vídeo, a das Escolhas: o que
# chama atenção), "texto" (a cor do texto do vídeo: as letras) ou preto/branco (o que precisa contrastar: cartão, papel,
# fundo). Campo com "contra": "<outro campo>" (o que é desenhado em cima dele): se a cor de fábrica some nele (a mesma
# luz), vira preto ou branco, o que aparecer. Fora da regra só as cores que ela pediu com todas as letras e os efeitos
# aprovados antes dela (testar.py -> CORES_FORA_DA_REGRA).
CORES_DE_FABRICA = ("destaque", "texto", "#141414", "#FFFFFF")
CONTRASTE = 0.4             # a diferença mínima de luz entre a cor e a do campo embaixo dela


def cor_de_fabrica(e, k, op, valores=None):
    """a cor de fábrica de um campo "cores": "video": "destaque" ou "texto" = a cor do vídeo; uma cor do catálogo, quando
    ela está entre as cores do vídeo (a Busca nasce branca) ou quando o campo é livre (o "+" do seletor); senão a de
    fábrica do vídeo (a que aparece atrás da legenda). Com "contra", nunca some no campo embaixo dela (valores = o que já
    foi escolhido nos outros campos)."""
    v = str((e.get("padrao") or {}).get(k) or "").upper()
    c = next((x for x in e.get("campos") or [] if x.get("chave") == k), {})
    if v == "DESTAQUE":
        cor = op.get("destaque") or op["cor_padrao"]
    elif v == "TEXTO":
        cor = op.get("texto") or op["cor_padrao"]
    else:
        cor = v if v in [x[0] for x in op["cores"]] or (c.get("livre") and COR_LIVRE.fullmatch(v)) else op["cor_padrao"]
    ref = c.get("contra")
    if ref:
        embaixo = (valores or {}).get(ref) or cor_de_fabrica(e, ref, op)
        if abs(_luz(cor) - _luz(embaixo)) < CONTRASTE:
            cor = "#141414" if _luz(embaixo) > 0.5 else "#FFFFFF"
    return cor


def fonte_de_fabrica(e, k, op):
    """a fonte de fábrica de um campo "fonte": a do catálogo, quando ela está na lista (a Busca nasce em Inter, a letra de
    uma busca de verdade), senão "video" (a do vídeo)."""
    v = (e.get("padrao") or {}).get(k)
    return v if v in [x[0] for x in op["fontes"]] else "video"


def limpar_params(id_, params, fala="", P=None):
    """os campos do efeito (catálogo -> "campos") como vão pro vídeo: exatamente o que ela escreveu ou escolheu, conferido.
    Texto: sem espaços sobrando, até o máximo do campo; vazio = o começo da fala (texto_padrao). Cor e emoji: só os da
    lista; fora dela = o padrão do efeito. A única conferência: a página pede ao servidor (rota efeito-campos)
    e a prévia usa o que volta."""
    e = catalogo().get(id_) or {}
    params, out = params if isinstance(params, dict) else {}, {}
    op = opcoes(P) if any(c["tipo"] == "fonte" or c.get("cores") == "video" for c in e.get("campos") or []) else None
    for c in e.get("campos") or []:
        k, v = c["chave"], params.get(c["chave"])
        if c["tipo"] == "texto":
            mx = int(c.get("max") or 40)
            v = " ".join(str(v or "").split())[:mx].strip()
            da_fala = e.get("texto_da_fala") if k == "texto" else None     # só o campo "texto" vem da fala; os outros, do catálogo
            out[k] = v or (palavra_padrao(fala, mx) if da_fala == "palavra" else texto_padrao(fala, e.get("palavras_da_fala", 3), mx)
                           if da_fala else (e.get("padrao") or {}).get(k, ""))
        elif c["tipo"] == "cor" and c.get("cores") == "video":           # as cores do vídeo, ou a do seletor ("livre")
            v = str(v or "").upper()
            # a cor de fábrica que a página guardou (ela não mexeu) volta a ser conferida com o campo de baixo de agora
            # ("contra"): ela troca o papel e a letra que estava na cor de fábrica nunca some nele
            if v == cor_de_fabrica(e, k, op) and c.get("contra"):
                v = ""
            out[k] = v if v in [x[0] for x in op["cores"]] or (c.get("livre") and COR_LIVRE.fullmatch(v)) else cor_de_fabrica(e, k, op, out)
        elif c["tipo"] == "sons":                                           # cada som: baixo | normal | alto | sem
            d = v if isinstance(v, dict) else {}
            out[k] = {s["id"]: d.get(s["id"]) if d.get(s["id"]) in (*NIVEIS_SOM, "sem") else "normal" for s in e.get("sons") or []}
        elif c["tipo"] == "cor":
            out[k] = v if v in [x[0] for x in CORES] else (e.get("padrao") or {}).get(k, CORES[0][0])
        elif c["tipo"] == "fonte":                                          # "video" (a de fábrica) ou uma da lista
            out[k] = v if v in [x[0] for x in op["fontes"]] else fonte_de_fabrica(e, k, op)
        elif c["tipo"] in ("emoji", "escolha"):                           # uma das opções do campo, ou a de fábrica
            out[k] = v if v in (c.get("opcoes") or []) else (e.get("padrao") or {}).get(k)
        elif c["tipo"] == "imagem":                                         # a que ela carregou (guardar_imagem) ou vazio
            out[k] = imagem_valida(P, v)
    return out


def item(id_, de, ate, fala="", params=None, P=None):
    """o efeito escolhido num quadro (fileira "Efeitos" da aba Storyboard) como entra em edicao.json -> efeitos_visuais,
    com os campos que ela preencheu (limpar_params)."""
    it = {"id": id_, "de": round(float(de), 3), "ate": round(float(ate), 3), "escolhido": True}
    pr = limpar_params(id_, params, fala, P)
    if pr:
        it["params"] = pr
    return it


def escolha(v):
    """o que a página grava em painel.json -> storyboard.efeitos["<n>"]: "<id>" | "nenhum" | {"id", "params"}."""
    return (v.get("id"), v.get("params") or {}) if isinstance(v, dict) else (v, {})


def para_pagina(P=None):
    """os efeitos que a fileira "Efeitos" mostra (Amanda, 2026-11-30: como o "Jeito de mostrar" da aba Mídias), com o js
    de cada um: clicar num efeito toca ele na hora sobre o vídeo dela, pela mesma função que monta o vídeo final."""
    out, op = [], None
    for e in catalogo().values():
        try:
            js = open(os.path.join(PASTA, e["js"]), encoding="utf-8").read()
        except OSError:
            continue
        cs, fs, pad, leg = CORES, [], dict(e.get("padrao") or {}), "#FFFFFF"
        for c in e.get("campos") or []:
            if c["tipo"] == "fonte" or c.get("cores") == "video":
                op = op or opcoes(P)
                if c["tipo"] == "fonte":      # [valor, nome, endereço pra página, faixa de peso, peso usado]
                    fs = [[v, n, _url_fonte(a)] + _pesos(a) for v, n, a in op["fontes"]]
                    pad[c["chave"]] = fonte_de_fabrica(e, c["chave"], op)
                else:
                    cs, pad[c["chave"]] = op["cores"], cor_de_fabrica(e, c["chave"], op, pad)
                    leg = P.cores_video()["texto"].upper() if P is not None else "#FFFFFF"
            if c["tipo"] == "sons":
                pad[c["chave"]] = {s["id"]: "normal" for s in e.get("sons") or []}
        out.append({"id": e["id"], "nome": e.get("nome", e["id"]), "explica": e.get("explica", ""), "padrao": pad,
                    "campos": e.get("campos") or [], "cores": cs, "fontes": fs, "camada": camada(e), "pronta": camada(e) in PRONTAS,
                    "pasta": os.path.dirname(e["js"]).replace(os.sep, "/"), "sons": e.get("sons") or [],
                    "niveis_som": NIVEIS_SOM, "cor_legenda": None if e.get("tapa_legenda") else leg,   # a legenda some no quadro: sem aviso de cor
                    "texto_da_fala": e.get("texto_da_fala") if e.get("texto_da_fala") == "palavra" else bool(e.get("texto_da_fala")), "js": js})
    return out


def disponiveis(P):
    """os efeitos da fileira "Efeitos" deste vídeo, sem o código (a página recebe o código do arquivo, na hora): o storyboard
    guarda esta lista e o servidor manda a de agora, então efeito novo aparece num vídeo de antes ao abrir a página
    (2026-12-03, Busca). Narrado e Caderno não têm efeitos (tabela de recursos)."""
    import config
    if not config.recurso(P.S, "efeitos", lambda: True):
        return []
    return [{k: v for k, v in e.items() if k != "js"} for e in para_pagina(P)]


def _url_fonte(arq):
    """endereço do arquivo de fonte pro servidor da página (as mesmas rotas das Escolhas)."""
    import urllib.parse
    from config import RAIZ
    q = lambda rel: "/".join(urllib.parse.quote(x) for x in rel.replace(os.sep, "/").split("/"))
    rf = os.path.abspath(arq)
    for base, pre in ((os.path.join(RAIZ, "motor", "fontes"), "/fonte-sistema/"), (os.path.join(RAIZ, "padroes"), "/fonte/"),
                      (os.path.join(RAIZ, "marcas"), "/marca-fonte/")):
        if rf.startswith(base + os.sep):
            return pre + q(os.path.relpath(rf, base))
    return None


def _pesos(arq):
    """[faixa de peso do @font-face, peso que o efeito usa]: o mais grosso que a fonte tem, até 900."""
    from config import faixa_fonte
    fx = faixa_fonte(arq)
    return [f'{fx["min"]} {fx["max"]}' if fx["min"] != fx["max"] else str(fx["min"]), min(900, int(fx["max"]))]


def sons(e, params, de, ate):
    """os sons do efeito no tempo dele [[t, arquivo]], pela conta do próprio js (window.EFEITOS_SONS, a mesma que a
    página usa na prévia): uma fonte só pros tempos do desenho e do som. O volume vem do catálogo e da escolha dela."""
    js = open(os.path.join(PASTA, e["js"]), encoding="utf-8").read()
    if "EFEITOS_SONS" not in js:
        return []
    import config
    hf = config.hyperframes()
    node = hf[0] if hf and os.path.basename(hf[0]).startswith("node") else shutil.which("node") or shutil.which("node.exe")
    prog = ("global.window = {EFEITOS: {}, EFEITOS_SONS: {}};\n" + js + "\nprocess.stdout.write(JSON.stringify(window.EFEITOS_SONS["
            + json.dumps(e["id"]) + "](" + json.dumps(params, ensure_ascii=False) + f", {de}, {ate - de})))")
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
    if r.returncode:
        raise RuntimeError(f"os sons do efeito {e['id']} não saíram: {r.stderr[-300:]}")
    return json.loads(r.stdout or "[]")


def _duracao_wav(arq):
    with wave.open(arq) as w:
        return w.getnframes() / float(w.getframerate())


def _rostos(P):
    """o mapa do rosto de todo leitor (config.mapa_do_rosto: o completo, ou o rápido)."""
    return __import__("config").mapa_do_rosto(os.path.dirname(P.path("cache")))


ALTURA_ABAIXO = 0.20        # embaixo do queixo: o efeito fica perto do rosto, não desce pelo corpo todo


def _rosto_na_tela(P, de, ate, rostos, sem_zoom=False):
    """topo da cabeça e queixo no tempo do efeito, como aparecem na tela: com o zoom do corte (cache/layouts.json ->
    rosto_tela, a montagem de todo estilo em que ela aparece); sem a montagem (ou sem_zoom: como fica se ela escolher
    Sem zoom), o mapa do rosto ([t, x0, topo, x1, queixo])."""
    try:
        if sem_zoom:
            raise ValueError
        tr = [t["rosto_tela"] for t in json.load(open(P.path("cache", "layouts.json"), encoding="utf-8")).get("trechos") or []
              if t.get("rosto_tela") and t["de"] < ate - 0.01 and t["ate"] > de + 0.01]
    except (OSError, ValueError, TypeError, AttributeError):
        tr = []
    if tr:
        return min(r[1] for r in tr), max(r[3] for r in tr)
    r = __import__("config").rosto_no_trecho(_rostos(P) if rostos is None else rostos, de, ate, modo="pior", folga=0.5,
                                              perto_se_vazio=False)     # a conta única
    return (r[1], r[3]) if r else (0.40, 0.45)


ROSTO_PASSO = 2 / 30        # s: de quanto em quanto tempo o efeito recebe o rosto (15 por segundo; o efeito anda entre eles)


def _no_mapa(R, t):
    """o rosto do mapa no instante t, entre as duas amostras vizinhas (o mapa tem uma amostra a cada 0,25 s)."""
    if not R:
        return None
    if t <= R[0][0] or len(R) == 1:
        return R[0][1:5]
    for a, b in zip(R, R[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / max(b[0] - a[0], 1e-6)
            return [a[k] + (b[k] - a[k]) * u for k in range(1, 5)]
    return R[-1][1:5]


def _janela(c, t, de, ate, g):
    """a janela do vídeo dela mostrada na tela no instante t ([x, y, lado], em fração), pela camada "pessoa" que a montagem
    gravou (janela_ini, janela_fim): no zoom animado ela fecha ou abre como a montagem faz (k = 1 + g·u)."""
    a, b = c.get("janela_ini") or [0, 0, 1], c.get("janela_fim") or c.get("janela_ini") or [0, 0, 1]
    if not g or a == b:
        return a
    u, K = min(1.0, max(0.0, (t - de) / max(ate - de, 1e-6))), 1 + abs(g)
    if g > 0:                                    # zoom in: de a (inteira) até b (fechada)
        f = (1 - 1 / (1 + g * u)) / (1 - 1 / K)
        return [a[i] + (b[i] - a[i]) * f for i in range(3)]
    f = (1 - 1 / (1 + abs(g) * (1 - u))) / (1 - 1 / K)   # zoom out: de a (fechada) até b (inteira)
    return [b[i] + (a[i] - b[i]) * f for i in range(3)]


def rosto_por_quadro(P, de, ate, sem_zoom=False, rostos=None):
    """O ROSTO DELA NA TELA AO LONGO DO QUADRO, pra todo efeito (params._rosto; contrato dos efeitos): [[t, cx, cy, rx, ry],
    ...] a cada ROSTO_PASSO, em fração da tela (centro e meio tamanho da caixa do rosto, do topo da cabeça ao queixo). Vem
    do mapa do rosto (config.mapa_do_rosto) com o zoom de cada corte que a montagem gravou (cache/layouts.json -> a camada
    "pessoa": janela_ini, janela_fim, desliza_y), os mesmos números do vídeo; sem_zoom (ou sem a montagem): o vídeo cru,
    como a prévia toca o quadro quando ela escolhe Sem zoom. Sem mapa do rosto: []."""
    R = _rostos(P) if rostos is None else rostos
    if not R:
        return []
    try:
        tr = [] if sem_zoom else json.load(open(P.path("cache", "layouts.json"), encoding="utf-8")).get("trechos") or []
    except (OSError, ValueError, AttributeError):
        tr = []
    out, n = [], max(1, int(round((ate - de) / ROSTO_PASSO)))
    for i in range(n + 1):
        t = min(ate, de + i * ROSTO_PASSO)
        f = _no_mapa(R, t)
        # o zoom é sempre o do corte do próprio quadro: na beirada (t = de ou t = ate) o corte vizinho não vale
        tq = min(max(t, de + 0.01), ate - 0.01) if ate - de > 0.02 else t
        q = next((x for x in tr if x["de"] - 1e-3 <= tq < x["ate"] + 1e-3), None)
        c = next((x for x in (q or {}).get("camadas") or [] if x.get("tipo") == "pessoa"), None)
        w = _janela(c, t, q["de"], q["ate"], q.get("zoom_anim") or 0) if c else [0, 0, 1]
        dz = (c or {}).get("desliza_y") or 0
        x0, y0, x1, y1 = ((f[0] - w[0]) / w[2], (f[1] - w[1]) / w[2] + dz, (f[2] - w[0]) / w[2], (f[3] - w[1]) / w[2] + dz)
        out.append([round(t, 3), round((x0 + x1) / 2, 4), round((y0 + y1) / 2, 4), round((x1 - x0) / 2, 4), round((y1 - y0) / 2, 4)])
    return out


# o "inicio" que a função do efeito recebe: no vídeo e na prévia montados na hora, o segundo do quadro no vídeo (de); nas
# camadas prontas, 0 (o efeito sai num vídeo próprio, que começa no 0)
INICIO_PRONTA = 0


def rosto_do_efeito(P, de, ate, inicio, rostos=None, sem_zoom=False):
    """p._rosto na mesma conta de tempo do arquivo do efeito, em toda camada (2026-12-05, conserto: o Zoom vertigem
    recebia os segundos do vídeo e contava do 0, e o centro dele era o rosto do começo do quadro, não o da chegada): o
    rosto_por_quadro com os tempos contados de `inicio`, o mesmo `inicio` que a função do efeito recebe (de no vídeo e na
    prévia montados na hora; INICIO_PRONTA nas camadas prontas)."""
    return [[round(r[0] - de + inicio, 3)] + r[1:] for r in rosto_por_quadro(P, de, ate, sem_zoom=sem_zoom, rostos=rostos)]


def _legendas(P):
    """[(início, fim, altura na tela)] de cada bloco de legenda da composição como ela foi montada (os dois motores:
    a composição de todo estilo, gerar_layouts.py)."""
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


def caixa(P, de, ate, rostos=None, legendas=None, sem_zoom=False):
    """o espaço livre do efeito no tempo dele, em fração da tela [x0, y0, x1, y1], pelo rosto como aparece na tela:
    acima da cabeça (do topo da área segura até o topo da cabeça menos a folga, entre as margens do texto acima do
    coração). Vai pra baixo do queixo (Amanda, 2026-12-01: "Efeito embaixo do queixo"), com a margem da direita de onde
    ele termina e sem descer até a legenda, quando a legenda ficou acima da cabeça (Lugar da legenda) ou quando o zoom
    deixou pouco espaço acima dela (Amanda, 2026-12-03: "Todos os efeitos devem ser aplicados a todos os tipos de Zoom")."""
    from config import tela_segura
    import regras
    T = tela_segura(P.S)
    topo, queixo = _rosto_na_tela(P, de, ate, rostos, sem_zoom)
    legs = [y for a, b, y in (_legendas(P) if legendas is None else legendas) if a < ate - 0.05 and b > de + 0.05]
    y1 = max(T["seguro_topo"], topo - T["folga_rosto"])
    if any(y < topo for y in legs) or y1 - T["seguro_topo"] < ALTURA_MIN:
        y0 = min(queixo + T["folga_rosto"], T["seguro_base"])
        fim = min([T["seguro_base"] - T["folga_base_texto"]] + [y - T["folga_rosto"] for y in legs if y > queixo])
        yb = max(y0, min(y0 + ALTURA_ABAIXO, fim))
        # sem lugar embaixo do queixo (a legenda está ali): o espaço acima da cabeça, até a legenda que estiver lá em cima,
        # quando ele cabe; o efeito nunca vai pro rosto (2026-12-04, conferência completa: o "Texto que surge" no queixo)
        ya = min([y1] + [y - T["folga_rosto"] for y in legs if y < topo])
        # sem lugar bom em nenhum dos dois: o maior deles, nunca de altura zero (o efeito diminui pra caber; pente fino
        # 2026-12-06: a caixa de altura zero fazia o efeito desenhar no tamanho cheio por cima da legenda)
        if yb - y0 < ALTURA_MIN and ya - T["seguro_topo"] >= min(ALTURA_MIN, yb - y0 + 1e-6):
            return [round(T["seguro_esquerda"], 4), round(T["seguro_topo"], 4), round(T["seguro_direita_alto"], 4), round(ya, 4)]
        yb = max(yb, y0 + CAIXA_MINIMA)
        return [round(T["seguro_esquerda"], 4), round(y0, 4), round(regras.direita_texto(T, yb), 4), round(yb, 4)]
    return [round(T["seguro_esquerda"], 4), round(T["seguro_topo"], 4), round(T["seguro_direita_alto"], 4), round(y1, 4)]


def fonte_do_efeito(e, params, P):
    """a fonte escolhida no campo "fonte" do efeito: põe em params _familia (um nome só dela), _peso e _faixa e devolve o
    arquivo (ou None, efeito sem campo de fonte). A mesma conta pro vídeo e pro efeito atrás dela feito pra prévia."""
    for c in e.get("campos") or []:
        if c["tipo"] == "fonte":
            v = params.get(c["chave"]) or "video"
            op = {x[0]: x[2] for x in opcoes(P)["fontes"]}
            fonte = op.get(v) or op.get("video")
            if fonte:
                faixa, peso = _pesos(fonte)
                params["_familia"] = "EfFonte" + hashlib.sha1(fonte.encode("utf-8")).hexdigest()[:8]
                params["_peso"], params["_faixa"] = peso, faixa
            return fonte
    return None


def pronto_pra_previa(P, id_, params, de, ate):
    """o efeito de uma camada pronta (PRONTAS: "atras", "fundo", "camadas") de um quadro, pra prévia da fileira tocar (Amanda,
    2026-12-03: "não deu certo na prática"): o mesmo arquivo que vai pro vídeo, nunca uma imitação na página. Devolve o
    nome do arquivo em composicao/assets/efeitos/."""
    e = catalogo()[id_]
    params = dict(e.get("padrao") or {}, **(params or {}))
    fonte = fonte_do_efeito(e, params, P)
    page = open(P.path("composicao", "index.html"), encoding="utf-8").read()
    return efeito_pronto(P, page, e, params, de, ate, fonte)[0]


def efeito_pronto(P, page, e, params, de, ate, fonte=None):
    """o arquivo do efeito de uma camada pronta e o lugar dele: (nome em composicao/assets/efeitos/, caixa). O rosto
    dela vai pra toda camada pronta pelo mesmo caminho, contado do começo do vídeo próprio do efeito (rosto_do_efeito)."""
    params = dict(params, _rosto=rosto_do_efeito(P, de, ate, INICIO_PRONTA))
    if camada(e) == "fundo":
        return efeito_fundo(P, page, e, params, de, ate)
    if camada(e) == "camadas":
        return efeito_camadas(P, page, e, params, de, ate, fonte)
    return efeito_atras(P, page, e, params, de, ate, fonte)


def caixa_atras(P, de, ate, rec=None, rostos=None):
    """o lugar dos efeitos que passam atrás dela (camada "atras"): do topo da área segura até o topo da cabeça, sem folga
    (a cabeça passa na frente do efeito de propósito), em todo zoom (Amanda, 2026-12-03). A cabeça é medida no recorte
    dela daquele quadro (rec), o mesmo que vaza o contorno: o mapa do rosto erra o topo da cabeça (no C0290, com zoom, em
    140 px) e só vale enquanto não há recorte."""
    from config import tela_segura
    T = tela_segura(P.S)
    topo = topo_pelo_recorte(P, rec) if rec else None
    if topo is None:
        topo = _rosto_na_tela(P, de, ate, rostos)[0]
    return [round(T["seguro_esquerda"], 4), round(T["seguro_topo"], 4), round(T["seguro_direita_alto"], 4),
            round(max(T["seguro_topo"], topo), 4)]


def lugares(P, de, ate, rostos=None, legendas=None):
    """o lugar dos efeitos de cima num quadro dela falando, com o zoom de agora e como fica se ela escolher Sem zoom (a
    prévia da fileira usa o da escolha dela). Todo efeito tem lugar em todo zoom (Amanda, 2026-12-03); os de tela inteira
    e os atrás dela o motor acha sozinho."""
    return {"caixa_efeito": caixa(P, de, ate, rostos, legendas), "caixa_efeito_sem_zoom": caixa(P, de, ate, rostos, legendas, sem_zoom=True),
            # o rosto dela na tela ao longo do quadro (params._rosto, pra todo efeito), com o zoom de agora e sem zoom
            "rosto_efeito": rosto_do_efeito(P, de, ate, de, rostos=rostos),
            "rosto_efeito_sem_zoom": rosto_do_efeito(P, de, ate, de, rostos=rostos, sem_zoom=True)}


def se_falar(P, E, de, ate, fala):
    """o lugar do efeito num quadro com foto se ela trocar pra "Só você falando" (2026-12-03: "Na hora, sem zoom"):
    sem foto e sem zoom, como a prévia toca e o quadro sai. Usado pelo storyboard.py e, num vídeo de antes, pelo servidor
    na hora da troca (nada a refazer)."""
    if no_titulo(E, de, ate):
        return {"titulo": True}
    cs = caixa(P, de, ate, sem_zoom=True)
    return {"texto": texto_padrao(fala or ""), "palavra": palavra_padrao(fala or ""), "caixa": cs}


def no_quadro(itens, cortes, E):
    """cada efeito vale no QUADRO em que está quase todo, do começo ao fim dele (Amanda, 2026-12-09: "Mapeie e corrija esse bug
    dos efeitos [...] o efeito nao refletir para o trecho/momento que aparece no storyboard"). O quadro é o corte da
    montagem (cache/layouts.json -> trechos), o mesmo de cada card do storyboard; um caminho só pra todo caso em que o
    quadro muda depois da escolha: união (no storyboard ou na aba Mídias), divisão desfeita, corte de zoom refeito, tempo
    mudado no Preview. Dois efeitos no mesmo quadro (a união): vale o primeiro, como o zoom. O quadro que agora tem foto
    ou vídeo fica sem o efeito (fora do vídeo, guardado no plano). Devolve (os efeitos do vídeo, o plano mudou?)."""
    out, mudou, usados = [], False, set()
    junto = lambda it, c: min(float(it["ate"]), float(c["ate"])) - max(float(it["de"]), float(c["de"]))
    for it in itens:
        # o quadro onde ele está quase todo, nunca só pela ponta do fim (2026-12-09, Amanda: "parece que agora o efeito
        # ficou deslocado do momento que ele ficava antes": os zooms refeitos depois de um tirar deixaram o quadro 0,4 s
        # mais curto, o fim do efeito caiu no quadro seguinte e o "afundando" pulou de frase)
        c = max(cortes, key=lambda c: junto(it, c), default=None)
        if c is not None and junto(it, c) <= 0.02:
            c = None
        if c is None:
            out.append(it)
            continue
        a, b = round(float(c["de"]), 3), round(float(c["ate"]), 3)
        if (a, b) in usados:
            continue
        usados.add((a, b))
        if com_midia(E, a, b):
            continue
        if abs(float(it["de"]) - a) > 0.001 or abs(float(it["ate"]) - b) > 0.001:     # exatamente o quadro (a etiqueta
            it["de"], it["ate"], mudou = a, b, True                                    # do recorte é a do quadro)
        out.append(it)
    return out, mudou


def aplicar(P):
    """põe os efeitos do plano na composição (composicao/index.html). Devolve os avisos (efeito que não existe)."""
    E = P.edicao() or {}
    itens = sorted([x for x in E.get("efeitos_visuais") or [] if isinstance(x, dict)], key=lambda x: x.get("de", 0))
    if itens and os.path.exists(P.path("cache", "layouts.json")):      # o tempo do quadro do storyboard (no_quadro)
        _cs = sorted(json.load(open(P.path("cache", "layouts.json"), encoding="utf-8")).get("trechos") or [], key=lambda c: c["de"])
        itens, _mudou = no_quadro(itens, _cs, E)
        if _mudou:
            import json_seguro
            with json_seguro.editar(P.path("edicao.json")) as _E:     # o plano fica com o MESMO quadro do vídeo (a mesma
                no_quadro(sorted([x for x in _E.get("efeitos_visuais") or [] if isinstance(x, dict)],     # conta, nos
                                 key=lambda x: x.get("de", 0)), _cs, _E)                                  # itens do plano)
    cache = P.path("cache", "efeitos_visuais.json")
    fora_arq = P.path("cache", "efeitos_fora.json")      # o que ficou de fora do vídeo, com o motivo (a conferência acusa)
    if os.path.exists(fora_arq):
        os.remove(fora_arq)
    if not itens:
        if os.path.exists(cache):
            os.remove(cache)
        arq = P.path("composicao", "index.html")       # efeito tirado sem a página refeita: sai dela também
        if os.path.exists(arq):
            pg = open(arq, encoding="utf-8").read()
            if INICIO_JS in pg:                         # sem efeito nenhum antes, nada é tocado (igual byte a byte)
                open(arq, "w", encoding="utf-8").write(_sem_efeitos(pg))
        return []
    pagina = P.path("composicao", "index.html")
    page = _sem_efeitos(open(pagina, encoding="utf-8").read())      # nunca dois: tira os de uma montagem anterior
    C, rostos, legs, avisos, fora = catalogo(), _rostos(P), _legendas(P), [], []
    clips, codigos, caixas, faces, audios, arq_fonte = [], {}, [], {}, [], {}
    for k, it in enumerate(itens):
        e = C.get(it.get("id"))
        if not e:
            avisos.append(f"o efeito \"{it.get('id')}\" não existe no catálogo e ficou de fora")
            fora.append({"id": it.get("id"), "nome": it.get("id"), "de": float(it.get("de") or 0), "motivo": "não existe no catálogo"})
            continue
        de, ate = float(it["de"]), float(it["ate"])
        cx = caixa_do(e, P, de, ate, rostos, legs)
        params = dict(e.get("padrao") or {}, **(it.get("params") or {}))
        fonte = fonte_do_efeito(e, params, P)   # a fonte do efeito: o arquivo vai pra composição, com um nome de família só dele
        if fonte:
            fam = params["_familia"]
            arq_fonte[fam] = fonte
            if fam not in faces:
                os.makedirs(P.path("composicao", "assets", "fonts"), exist_ok=True)
                shutil.copy2(fonte, P.path("composicao", "assets", "fonts", fam + os.path.splitext(fonte)[1]))
                faces[fam] = (f'@font-face {{ font-family: "{fam}"; src: url("assets/fonts/{fam}{os.path.splitext(fonte)[1]}"); '
                              f'font-weight: {params["_faixa"]}; }}')
        pasta = os.path.dirname(e["js"])
        cat_sons = {s["arquivo"]: s for s in e.get("sons") or []}
        niveis = params.get("sons") if isinstance(params.get("sons"), dict) else {}
        for j, (t, som) in enumerate(x[:2] for x in sons(e, params, float(it["de"]), float(it["ate"]))):   # os sons do efeito
            s_ = cat_sons.get(som) or {"id": som, "volume": 1.0}
            vol = volume_som(s_["volume"], niveis.get(s_["id"], "normal"))
            if vol is None:                     # som que ela desligou: não entra no vídeo
                continue
            src = os.path.join(PASTA, pasta, som)
            if not os.path.isfile(src):
                avisos.append(f"o som {som} do efeito \"{e.get('nome', e['id'])}\" não existe")
                continue
            os.makedirs(P.path("composicao", "assets", "efeitos", pasta), exist_ok=True)
            shutil.copy2(src, P.path("composicao", "assets", "efeitos", pasta, som))
            audios.append(f'<audio id="efs{k}_{j}" class="efeito-som" src="assets/efeitos/{pasta}/{som}" data-start="{max(0.0, t):.3f}" '
                          f'data-duration="{_duracao_wav(src):.3f}" data-track-index="{SOM_TRILHA + len(audios)}" data-volume="{vol}"></audio>')
        if camada(e) in PRONTAS:      # atrás dela, no fundo ou em folhas: o motor faz o arquivo (uma cópia só dela)
            try:
                arq, cx = efeito_pronto(P, page, e, params, de, ate, arq_fonte.get(params.get("_familia")))
            except Exception as ex:   # noqa: BLE001  (o vídeo sai, sem este efeito, e o Claude fica sabendo pela conferência)
                avisos.append(f"o efeito \"{e.get('nome', e['id'])}\" em {de:.1f} s ficou de fora: {str(ex)[-200:]}")
                fora.append({"id": e["id"], "nome": e.get("nome", e["id"]), "de": de, "motivo": _motivo_curto(ex)})
                continue
            clips.append(f'<video id="efa{k}" class="clip efeito-atras" src="assets/efeitos/{arq}" muted playsinline '
                         f'data-has-audio="false" data-start="{de:.3f}" data-duration="{ate - de:.3f}" data-track-index="{TRILHA}" '
                         f'style="position:absolute;inset:0;width:100%;height:100%"></video>')
            caixas.append({"id": e["id"], "nome": e.get("nome", e["id"]), "de": de, "ate": ate, "caixa": cx, "camada": camada(e)})
            continue
        # o rosto dela na tela ao longo do quadro, pra todo efeito desenhado na página (contrato; o de "atras" se guia pelo recorte)
        params["_rosto"] = rosto_do_efeito(P, de, ate, de, rostos=rostos)
        params = imagens_no(e, params, P, P.path("composicao", "assets", "efeitos", "imagens"), "assets/efeitos/imagens/")
        clips.append(f'<div id="ef{k}" class="clip efeito" data-efeito="{html.escape(e["id"])}" data-start="{de:.3f}" '
                     f'data-duration="{ate - de:.3f}" data-track-index="{TRILHA}" data-params="{html.escape(json.dumps(params, ensure_ascii=False))}" '
                     f'style="position:absolute;left:{cx[0] * 100:.2f}%;top:{cx[1] * 100:.2f}%;width:{(cx[2] - cx[0]) * 100:.2f}%;'
                     f'height:{(cx[3] - cx[1]) * 100:.2f}%"></div>')
        codigos[e["id"]] = open(os.path.join(PASTA, e["js"]), encoding="utf-8").read()
        caixas.append({"id": e["id"], "nome": e.get("nome", e["id"]), "de": de, "ate": ate, "caixa": cx, "camada": camada(e)})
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
            page = page[:m.end()] + "\n" + "\n".join(clips + audios) + page[m.end():]
            if faces:
                h = page.find("</head>")
                page = page[:h] + INICIO_CSS + "\n<style>\n" + "\n".join(faces.values()) + "\n</style>\n" + FIM_CSS + "\n" + page[h:]
            open(pagina, "w", encoding="utf-8").write(page)
    os.makedirs(P.path("cache"), exist_ok=True)
    json.dump(caixas, open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if fora:
        json.dump(fora, open(fora_arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return avisos


def _motivo_curto(ex):
    """o motivo de um efeito que não saiu, curto e em palavras dela: o do editor (faltou espaço…) como está; o de um
    programa (em inglês, com o caminho) vira "o desenho do efeito falhou" + a última linha, pro Claude."""
    t = str(ex).strip()
    if t.startswith("faltou espaço"):
        return t
    ult = [x.strip() for x in t.splitlines() if x.strip()]
    return "o desenho do efeito falhou" + (f" ({ult[-1][-120:]})" if ult else "")


# o que muda no quadro da montagem sem mudar a imagem dela (a legenda é uma camada à parte): fica fora da etiqueta
_FORA_DA_ETIQUETA = ("de", "ate", "chave", "leg_topo", "legenda_centro")


def marca_do_trecho(P, de, ate):
    """A ETIQUETA DO RECORTE PELO QUE ELE MOSTRA (Amanda, 2026-12-09, "Sim, pode fazer": cada Salvar e refazer recortava
    ela de novo em todos os quadros, 7 a 13 min, mesmo nos que não mudaram): o pedaço da gravação que o quadro mostra (a
    conta do corte, timeline.json), a velocidade, a cor, o estilo e o quadro como a montagem o pôs (cache/layouts.json:
    jeito, zoom, janela), nunca o tempo no vídeo nem a data do arquivo de base. Tirar um trecho noutro lugar não muda a
    etiqueta, e o recorte (com a sala, ela solta, o topo e o contorno, que levam o mesmo nome) continua valendo.
    None = sem essas contas: a etiqueta pela data do vídeo de base, como antes."""
    try:
        tl = json.load(open(P.path("timeline.json"), encoding="utf-8"))
        L = json.load(open(P.path("cache", "layouts.json"), encoding="utf-8")).get("trechos") or []
    except (OSError, ValueError, AttributeError):
        return None
    if not tl.get("keep") or not L:
        return None
    sp, F = tl.get("speed") or 1.0, 30.0           # o vídeo cortado é sempre de 30 quadros por segundo (cortes.py)
    a_, b_ = round(float(de) * F) / F, round(float(ate) * F) / F     # o quadro, em quadros inteiros (sem a folga do fim)
    pedacos, acc = [], 0.0
    for A, B in tl["keep"]:
        d = (B - A) / sp
        x0, x1 = max(a_, acc), min(b_, acc + d)
        if x1 - x0 > 0.5 / F:
            pedacos.append([round(A + round((x0 - acc) * F) / F * sp, 3), round(A + round((x1 - acc) * F) / F * sp, 3)])
        acc += d
    lay = [dict({k: v for k, v in q.items() if k not in _FORA_DA_ETIQUETA},
                r0=round((max(float(q["de"]), a_) - a_) * F), r1=round((min(float(q["ate"]), b_) - a_) * F))
           for q in L if min(float(q["ate"]), b_) - max(float(q["de"]), a_) > 0.5 / F]
    p = getattr(P, "p", {}) or {}
    dados = [1, pedacos, sp, p.get("filtro"), p.get("grading"), p.get("padrao"), p.get("bruto"), p.get("brutos"), lay]
    return "c" + hashlib.sha1(json.dumps(dados, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:16]


def marcas_vivas(P):
    """as etiquetas dos quadros de agora: os "só você falando" do storyboard e os com efeito (None = sem como saber)."""
    try:
        ms = json.load(open(P.path("storyboard", "momentos.json"), encoding="utf-8")).get("momentos") or []
        efs = (P.edicao() or {}).get("efeitos_visuais") or []
    except (OSError, ValueError, AttributeError):
        return None
    out = {marca_do_trecho(P, float(m["de"]), float(m["ate"])) for m in ms if m.get("so_falando")}
    out |= {marca_do_trecho(P, float(x["de"]), float(x["ate"])) for x in efs if isinstance(x, dict) and "de" in x}
    return {k for k in out if k}


def caminho_recorte(P, base, de, ate):
    """onde fica o recorte dela no trecho (o mesmo arquivo pro vídeo e pra prévia da aba Storyboard): pela etiqueta do
    que o quadro mostra (marca_do_trecho); sem ela, pela data do vídeo de base."""
    pasta = P.path("cache", "efeitos_atras")
    os.makedirs(pasta, exist_ok=True)
    k = marca_do_trecho(P, de, ate)
    if k:
        return os.path.join(pasta, f"recorte_{k}.webm")
    st = os.stat(base)
    return os.path.join(pasta, f"recorte_{de:.3f}_{ate:.3f}_{int(st.st_mtime)}_{st.st_size}.webm")


def recortes_velhos(pasta, marca, vivas=None):
    """os recortes dela e as salas sem ela que o vídeo de agora não usa mais. Pela data do vídeo de base (a marca no nome:
    _<data>_<tamanho>): os de outro vídeo de base. Pela etiqueta do quadro (recorte_c…): os que nenhum quadro de agora
    tem (vivas; sem a lista, nenhum). Saem na hora (Amanda, 2026-12-09: 2,2 GB em um dia na cópia de teste, uma leva a
    cada Salvar, e o Mac ficou com 450 MB e os efeitos não saíram)."""
    import glob
    out = []
    for f in glob.glob(os.path.join(pasta, "recorte_*")) + glob.glob(os.path.join(pasta, "salaplana_*")):
        n = os.path.basename(f)
        k = re.match(r"(?:recorte|salaplana)_(c[0-9a-f]{16})", n)
        if k:
            if vivas is not None and k.group(1) not in vivas:
                out.append(f)
        elif re.search(r"_\d{9,}_\d+", n) and marca not in n:
            out.append(f)
    return out


def base_da_montagem(P):
    """o vídeo dela que a montagem mostra (o de base da composição, com o zoom que já está nele), ou None."""
    try:
        m = re.search(r'<video id="aroll" src="assets/([^"]+)"', open(P.path("composicao", "index.html"), encoding="utf-8").read())
    except OSError:
        return None
    return P.path("composicao", "assets", m.group(1)) if m else None


def topo_pelo_recorte(P, rec):
    """o topo da cabeça dela (fração da tela) medido no recorte do quadro: a linha mais alta com ela, em 6 quadros, entre
    as margens do texto (o mais alto, tirando um quadro solto). O mapa do rosto erra o topo da cabeça (no C0290, com zoom,
    em 140 px; 2026-12-03): o efeito atrás dela se guia por esta medida quando o recorte existe. Guardada ao lado dele."""
    import numpy as np
    from config import tela_segura
    guardado = rec + ".topo.json"
    try:
        return json.load(open(guardado))["topo"]
    except (OSError, ValueError, KeyError):
        pass
    T = tela_segura(P.S)
    x0, x1 = int(T["seguro_esquerda"] * 1080), int(T["seguro_direita_alto"] * 1080)
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", rec],
                             capture_output=True, text=True).stdout.strip() or 1)
    topos = []
    for k in range(6):
        a = subprocess.run(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-ss", f"{d * (k + 0.5) / 6:.3f}", "-i", rec, "-frames:v", "1",
                            "-vf", "alphaextract", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        if len(a) == 1080 * 1920:
            linhas = np.nonzero((np.frombuffer(a, np.uint8).reshape(1920, 1080)[:, x0:x1] > 128).sum(axis=1) >= 6)[0]
            if len(linhas):
                topos.append(int(linhas[0]))
    topo = round(sorted(topos)[1] / 1920, 4) if len(topos) >= 2 else (round(topos[0] / 1920, 4) if topos else None)
    json.dump({"topo": topo}, open(guardado, "w"))
    return topo


EFEITO_DISCO_MIN_GB = 1.5      # o recorte, a sala sem ela e o desenho de um quadro, com folga (o arquivo de trabalho ~1 GB)


def _nunca_na_previa():
    """o texto na hora do Ajuste fino (ajuste.previa_texto, numa cópia) nunca recorta nem desenha efeito: usa o que o
    vídeo já tem, e o que falta fica pronto no Salvar e refazer (2026-12-09: a cópia refazia os recortes dos efeitos,
    passava de 5 min e encheu o disco com 3 GB)."""
    if os.environ.get("VE_PREVIA_TEXTO"):
        raise RuntimeError("fica pronto no Salvar e refazer")
    # ESPAÇO ANTES DE DESENHAR (Amanda, 2026-12-11, no IMG_1263: o Botão seguir saiu do vídeo sem aviso e a prévia mostrou
    # o erro técnico em inglês com o disco cheio → "esse tipo de erro o editor tem que mandar para o Claude"): sem o
    # espaço mínimo, para antes de começar, com o motivo em palavras dela (vai pro Claude, nunca some)
    livre = shutil.disk_usage(PASTA).free / 1e9
    if livre < EFEITO_DISCO_MIN_GB:
        raise RuntimeError(f"faltou espaço no computador: só {livre:.1f} GB livres, e o efeito precisa de {EFEITO_DISCO_MIN_GB:g} GB")


def recorte_janela(P, base, de, ate):
    """ela recortada só no trecho [de, ate], do vídeo como aparece na tela (o de base da composição, com o zoom que já
    está nele): cache/efeitos_atras/recorte_<de>_<ate>_<marca do vídeo>.webm. ~1 min a cada 3 s, uma vez só."""
    from config import hyperframes
    out = caminho_recorte(P, base, de, ate)
    if os.path.exists(out):
        return out
    _nunca_na_previa()
    clip = out[:-5] + ".mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{de:.3f}", "-t", f"{ate - de + 0.1:.3f}", "-i", base, "-an",
                    "-c:v", "libx264", "-crf", "14", clip], check=True)
    r = subprocess.run([*hyperframes(), "remove-background", clip, "-o", out + ".parte.webm"], capture_output=True, text=True)
    os.remove(clip)
    if r.returncode or not os.path.exists(out + ".parte.webm"):
        raise RuntimeError("não consegui recortar você nesse trecho: " + (r.stderr or r.stdout or "")[-200:])
    os.replace(out + ".parte.webm", out)
    return out


SOMBRA_ATRAS = (26, 20, 18, 0.5)   # a sombra dela no que passa atrás: px pra direita, px pra baixo, desfoque, força
CLARO = (110, 40, 10)              # "escurece_no_claro": fundo com luz (0 a 255) típica de 110 ou mais = letra escura, menos
                                   # onde o fundo é 40 abaixo do típico (um objeto escuro: ali ela fica clara), numa passagem
                                   # de 10 (a letra fica clara ou escura, nunca cinza; 2026-12-03: a parede dela é meio-tom)


def _luz_atras(efeito, base, de, d):
    """a luz típica (mediana, 0 a 255) do vídeo dela atrás do desenho do efeito, em 6 quadros do tempo dele."""
    import numpy as np
    vals = []
    for k in range(6):
        t = d * (k + 0.5) / 6
        a = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", efeito, "-frames:v", "1", "-vf", "alphaextract,scale=270:480",
                            "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{de + t:.3f}", "-i", base, "-frames:v", "1", "-vf", "scale=270:480",
                            "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        if len(a) == len(b) == 270 * 480:
            m = np.frombuffer(a, np.uint8) > 128
            vals.extend(np.frombuffer(b, np.uint8)[m].tolist())
    return float(np.median(vals)) if vals else 255.0


def efeito_atras(P, page, e, params, de, ate, fonte=None):
    """camada "atras" (Amanda, 2026-12-03, Busca: "Atrás de você"): o efeito desenhado sozinho (a mesma função do vídeo,
    num fundo transparente), com o contorno dela vazado e a sombra dela por cima; entra no vídeo como um clip sobre a
    imagem dela, e ela aparece pelo buraco (nunca uma segunda cópia dela). Guarda em cache/efeitos_atras e devolve o
    (nome do arquivo em composicao/assets/efeitos/, o lugar dele)."""
    from config import hyperframes, render_env
    m = re.search(r'<video id="aroll" src="assets/([^"]+)"', page)
    if not m:
        raise RuntimeError("não achei o seu vídeo na montagem")
    base = P.path("composicao", "assets", m.group(1))
    d = round(ate - de, 3)
    rec = recorte_janela(P, base, de, ate)
    cx = caixa_atras(P, de, ate, rec)              # a cabeça medida no recorte do quadro
    js = open(os.path.join(PASTA, e["js"]), encoding="utf-8").read()
    escuro = e.get("escurece_no_claro") if _luz(params.get("cor") or "#FFFFFF") > 0.55 else None   # só pra letra clara
    chave = hashlib.sha1(json.dumps([js, params, cx, d, os.path.basename(fonte) if fonte else None, os.path.getmtime(fonte) if fonte else None, SOMBRA_ATRAS, escuro, CLARO],
                                    sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:14]
    pasta = P.path("cache", "efeitos_atras")
    os.makedirs(pasta, exist_ok=True)
    nome = f"atras_{hashlib.sha1((chave + os.path.basename(rec)).encode()).hexdigest()[:14]}.webm"
    pronto = os.path.join(pasta, nome)
    if not os.path.exists(pronto):     # o efeito sozinho (um arquivo de trabalho), depois o contorno dela vazado
        _nunca_na_previa()
        so = os.path.join(pasta, f"efeito_{chave}.mov")
        if not os.path.exists(so):          # o efeito sozinho, transparente, do tamanho da tela, só o tempo do quadro
            comp = os.path.join(pasta, f"comp_{chave}")
            shutil.rmtree(comp, ignore_errors=True)
            os.makedirs(os.path.join(comp, "assets"))
            face = ""
            if fonte and params.get("_familia"):
                ext = os.path.splitext(fonte)[1]
                shutil.copy2(fonte, os.path.join(comp, "assets", "fonte" + ext))
                face = f'@font-face {{ font-family: "{params["_familia"]}"; src: url("assets/fonte{ext}"); font-weight: {_pesos(fonte)[0]}; }}'
            open(os.path.join(comp, "index.html"), "w", encoding="utf-8").write(f"""<!doctype html>
<html><head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>{face} body {{ margin: 0; background: transparent; }} #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}</style>
</head><body><div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{d}">
<div id="ef" class="clip efeito" data-start="0" data-duration="{d}" data-track-index="1" style="position:absolute;left:{cx[0] * 100:.2f}%;top:{cx[1] * 100:.2f}%;width:{(cx[2] - cx[0]) * 100:.2f}%;height:{(cx[3] - cx[1]) * 100:.2f}%"></div>
</div><script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
window.EFEITOS = {{}};
{js}
window.EFEITOS[{json.dumps(e["id"])}](document.getElementById("ef"), {json.dumps(imagens_no(e, params, P, os.path.join(comp, "assets"), "assets/"), ensure_ascii=False)}, {INICIO_PRONTA}, {d}, tl);
window.__timelines["main"] = tl;
</script></body></html>""")
            r = subprocess.run([*hyperframes(), "render", "--format", "mov", "-o", so + ".parte.mov"], cwd=comp, capture_output=True,
                               text=True, env=render_env())
            shutil.rmtree(comp, ignore_errors=True)
            if r.returncode or not os.path.exists(so + ".parte.mov"):
                raise RuntimeError("o desenho do efeito não saiu: " + (r.stderr or r.stdout or "")[-200:])
            os.replace(so + ".parte.mov", so)
        dx, dy, bl, forca = SOMBRA_ATRAS
        # catálogo -> "escurece_no_claro": letra clara sobre fundo claro (a luz típica atrás dela de CLARO[0] pra cima) fica
        # dessa cor, quadro a quadro, menos onde o fundo é bem mais escuro que o típico; nunca cinza (passagem curta)
        tipico = _luz_atras(so, base, de, d) if escuro else 0
        if escuro and tipico < CLARO[0]:
            escuro = None                      # fundo escuro: a letra clara já se lê, fica clara inteira
        lo = tipico - CLARO[1] - CLARO[2]
        tinta = (f"[2:v]format=gray,lut=c0='clip((val-{lo})*255/{CLARO[2]},0,255)',gblur=sigma=1.5[luz];"
                 f"[ea3][luz]blend=all_mode=multiply[ma];color=c=0x{escuro.lstrip('#')}:s=1080x1920:r=30:d={d},format=rgba[tt];"
                 f"[tt][ma]alphamerge[tinta];[e0][tinta]overlay=format=auto[e1];") if escuro else ""
        fc = (f"[1:v]format=rgba,alphaextract,split[ca1][ca2];"
              f"[ca2]pad={1080 + 2 * dx}:{1920 + 2 * dy}:0:0,crop=1080:1920:{-dx}:{-dy},boxblur={bl}:2[sh0];"
              + (f"[0:v]format=rgba,split[e0][e2];[e2]alphaextract,split=3[ea1][ea2][ea3];" + tinta if escuro else
                 f"[0:v]format=rgba,split[e1][e2];[e2]alphaextract,split[ea1][ea2];") +
              f"[ca1]negate[nca];[ea1][nca]blend=all_mode=multiply[na];"
              f"[sh0][ea2]blend=all_mode=multiply,lutyuv=y=val*{forca}[sha];"
              f"color=c=black:s=1080x1920:r=30:d={d},format=rgba[preto];[preto][sha]alphamerge[sombra];"
              f"[e1][sombra]overlay=format=auto[cor];[cor][na]alphamerge,format=yuva420p[out]")
        base_in = ["-ss", f"{de:.3f}", "-t", f"{d + 0.1:.3f}", "-i", base] if escuro else []
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", so, "-c:v", "libvpx-vp9", "-i", rec, *base_in, "-filter_complex", fc,
                            "-map", "[out]", "-t", f"{d}", "-r", "30", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
                            "-auto-alt-ref", "0", "-b:v", "0", "-crf", "26", pronto + ".parte.webm"], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("não consegui vazar o seu contorno no efeito: " + r.stderr[-200:])
        os.replace(pronto + ".parte.webm", pronto)
        os.remove(so)      # o arquivo de trabalho (10 a 23 MB) não serve mais: o pronto é que vai pro vídeo
    os.makedirs(P.path("composicao", "assets", "efeitos"), exist_ok=True)
    shutil.copy2(pronto, P.path("composicao", "assets", "efeitos", nome))
    return nome, cx



# ---------- camada "fundo": a sala dela sem ela se mexe, ela fica parada na frente (2026-12-05, Zoom vertigem) ----------
SALA_FOLGA = 28             # px: quanto o contorno dela cresce antes de virar "buraco" na sala (o cabelo solto, a borda macia)
SALA_VIZINHOS = 4           # quadros: o buraco de cada quadro junta o contorno dela nos vizinhos (a mão rápida que o recorte perde)
SALA_VISTA = 3              # quadros: um ponto da sala visto sem ela pelo menos isso no quadro vale como a sala de verdade
SALA_REDUZ = 4              # o que ninguém viu é continuado da sala em volta numa cópia 4× menor (é macio de todo jeito)
MOLDURA_FAIXA = 240         # px: até onde, de cada borda pra dentro, se mede o escurecido preso à tela (o da lente, o da gravação);
                            # ele é rápido: escurece mais de 20% na borda e já nada no meio da faixa (um degradê da sala não conta)
BORDA_TELA = 8              # px: além do escurecido, onde ela encosta na borda da tela o contorno dela segue reto até a borda


def moldura(quadros):
    """o escurecido preso à tela (2026-12-05: o canto escuro da lente ou da gravação, que fica parado na tela e nunca
    anda com a sala): (HxW de 0 a 1, 1 = nada; quantos px de cada borda ele pega: cima, baixo, esquerda, direita). Medido
    em cada borda: cada linha perto dela contra a linha de dentro, na mediana das colunas e dos quadros; só a borda que
    escurece de verdade e de repente (mais de 20% na borda, nada no meio da faixa). A sala anda sem ele e ele volta uma vez só, por cima de tudo (efeito_fundo)."""
    import cv2
    import numpy as np
    amostra = quadros[::max(1, len(quadros) // 12)]
    cinza = np.median(np.stack([q.astype(np.float32).mean(2) for q in amostra]), 0) + 1
    h, w = cinza.shape
    G = np.ones((h, w), np.float32)
    F, fundos = MOLDURA_FAIXA, []
    for lado in range(4):                  # cada borda vista como linhas a partir dela (0 = a borda)
        tira = (cinza, cinza[::-1], cinza.T, cinza.T[::-1])[lado][:F]
        r = np.clip(np.median(tira / tira[-1][None], 1), 0.04, 1)
        g = np.minimum.accumulate(r[::-1])[::-1]          # nunca clareia indo pra borda
        if g[0] > 0.8 or g[F // 2] < 0.95:
            fundos.append(BORDA_TELA)
            continue
        g = np.where(g > 0.97, 1, g)
        g = cv2.GaussianBlur(g.reshape(-1, 1).astype(np.float32), (1, 0), 2).ravel() if len(g) > 6 else g
        g = np.minimum(g, 1)
        v = (G, G[::-1], G.T, G.T[::-1])[lado]
        v[:F] *= g[:, None]
        fundos.append(int((g < 0.97).sum()) + BORDA_TELA)
    return G, fundos


def ate_a_borda(contorno, fundos):
    """a borda da tela não é o contorno dela (2026-12-05): onde ela encosta numa borda (o corpo cortado pelo quadro), o
    contorno segue reto até a borda, sem a beirada macia nem escura que o recorte põe ali. fundos: quantos px de cada
    borda (cima, baixo, esquerda, direita), passando do escurecido preso à tela."""
    import numpy as np
    a = contorno.copy()
    for lado, m in enumerate(fundos):
        v = (a, a[::-1], a.T, a.T[::-1])[lado]
        if 0 < m < v.shape[0]:
            v[:m] = np.maximum(v[:m], v[m][None])
    return a


def sala_dos_quadros(quadros, contornos, parada=True):
    """a sala sem ela, quadro a quadro (listas de numpy: quadros HxWx3 uint8 e contornos HxW 0..255 dela). Onde ela sai do
    lugar dentro do quadro, a sala de verdade, vista nos outros quadros (a média de onde ela não estava; só com o vídeo
    parado, sem zoom animado); o que ela cobriu o tempo todo, continuado da sala em volta (as bordas da parede, da
    poltrona e do chão seguem pra dentro), macio. Fora dela, cada quadro é o próprio vídeo, igual. Devolve a lista (uint8)."""
    import cv2
    import numpy as np
    k = np.ones((2 * SALA_FOLGA + 1, 2 * SALA_FOLGA + 1), np.uint8)
    dela = [c > 20 for c in contornos]
    buracos = []
    for i in range(len(dela)):             # o contorno dela neste quadro e nos vizinhos, um pouco maior
        u = np.zeros_like(dela[i])
        for j in range(max(0, i - SALA_VIZINHOS), min(len(dela), i + SALA_VIZINHOS + 1)):
            u |= dela[j]
        buracos.append(cv2.dilate(u.astype(np.uint8), k) > 0)
    h, w = quadros[0].shape[:2]

    def continua(img, falta):
        """o que falta, continuado da sala em volta (numa cópia menor, depois macio na volta ao tamanho)"""
        r = SALA_REDUZ
        p = cv2.resize(np.clip(img, 0, 255).astype(np.uint8), (w // r, h // r), interpolation=cv2.INTER_AREA)
        f = cv2.resize(falta.astype(np.uint8), (w // r, h // r), interpolation=cv2.INTER_NEAREST)
        cheio = cv2.inpaint(p, cv2.dilate(f, np.ones((3, 3), np.uint8)), 12, cv2.INPAINT_TELEA)
        cheio = cv2.GaussianBlur(cv2.resize(cheio, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32), (0, 0), 3)
        return np.where(falta[..., None], cheio, img)

    if parada:      # o vídeo não mexe: a sala é uma só pro quadro inteiro (a vista sem ela + o resto continuado, uma vez)
        soma = np.zeros(quadros[0].shape, np.float32)
        vezes = np.zeros((h, w), np.float32)
        for q, b in zip(quadros, buracos):
            soma += q.astype(np.float32) * (~b)[..., None]
            vezes += ~b
        vista = vezes >= SALA_VISTA
        placa = np.where(vista[..., None], soma / np.maximum(vezes, 1)[..., None], 0)
        placa = continua(placa, ~vista)
    saida = []
    for q, b in zip(quadros, buracos):
        qf = q.astype(np.float32)
        cheio = np.where(b[..., None], placa, qf) if parada else continua(qf, b)
        borda = cv2.GaussianBlur(b.astype(np.float32), (0, 0), 3)[..., None]   # a passagem pro vídeo de verdade, sem degrau
        saida.append(np.clip(qf * (1 - borda) + cheio * borda, 0, 255).astype(np.uint8))
    return saida


def sala_sem_ela(P, base, rec, de, ate):
    """o vídeo da sala sem ela no quadro [de, ate] (o vídeo de base da composição, com o zoom que já está nele; o buraco
    pelo recorte dela do mesmo quadro), sem o escurecido preso à tela (moldura, guardado ao lado em _moldura.npz):
    cache/efeitos_atras/salaplana_<de>_<ate>_<marca>.mp4. Uma vez só por quadro (~10 s a cada 3 s, além do recorte)."""
    import numpy as np
    out = rec.replace("recorte_", "salaplana_")[:-5] + ".mp4"
    if os.path.exists(out) and os.path.exists(out[:-4] + "_moldura.npz"):
        return out
    _nunca_na_previa()
    d = ate - de
    n = max(1, round(d * 30))
    def ler(args, c):
        raw = subprocess.run(["ffmpeg", "-v", "error", *args, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt",
                              "rgb24" if c == 3 else "gray", "-"], capture_output=True, check=True).stdout
        a = np.frombuffer(raw, np.uint8).reshape(-1, 1920, 1080, c) if c == 3 else np.frombuffer(raw, np.uint8).reshape(-1, 1920, 1080)
        return [a[i] for i in range(len(a))]
    quadros = ler(["-ss", f"{de:.3f}", "-i", base, "-vf", "fps=30,scale=1080:1920"], 3)
    contornos = ler(["-c:v", "libvpx-vp9", "-i", rec, "-vf", "fps=30,alphaextract,scale=1080:1920"], 1)
    m = min(len(quadros), len(contornos))
    try:
        E = json.load(open(P.path("cache", "layouts.json"), encoding="utf-8"))["trechos"]
        parada = not any(t.get("zoom_anim") for t in E if t["de"] < ate - 0.01 and t["ate"] > de + 0.01)
    except (OSError, ValueError, KeyError):
        parada = False
    G, fundos = moldura(quadros[:m])        # o escurecido preso à tela sai da sala (volta por cima de tudo, uma vez só)
    np.savez(out[:-4] + "_moldura.npz", G=G.astype(np.float16), fundos=np.array(fundos))
    plano = [np.clip(q.astype(np.float32) / G[..., None], 0, 255).astype(np.uint8) for q in quadros[:m]]
    sala = sala_dos_quadros(plano, contornos[:m], parada)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", "30", "-i", "-",
                        "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", out + ".parte.mp4"],
                       input=b"".join(q.tobytes() for q in sala), capture_output=True)
    if r.returncode:
        raise RuntimeError("não consegui fazer a sala sem você: " + r.stderr.decode()[-200:])
    os.replace(out + ".parte.mp4", out)
    return out


def compor_fundo(mov, base, rec, de, d, arq_moldura, saida):
    """a tela do efeito "fundo", quadro a quadro: ela (o vídeo de base) pelo contorno do recorte, reto até a borda da
    tela, sobre a sala andando (mov) com o escurecido preso à tela de volta (moldura): ela·a + sala·G·(1 − a)."""
    import numpy as np
    z = np.load(arq_moldura)
    G, fundos = z["G"].astype(np.float32)[..., None], [int(x) for x in z["fundos"]]
    n, Q = max(1, round(d * 30)), 1080 * 1920
    ler = lambda args, fmt: subprocess.Popen(["ffmpeg", "-v", "error", *args, "-vf", "fps=30," + ("alphaextract," if fmt == "gray" else "")
                                              + "scale=1080:1920", "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", fmt, "-"],
                                             stdout=subprocess.PIPE)
    fs, fb, fa = ler(["-i", mov], "rgb24"), ler(["-ss", f"{de:.3f}", "-i", base], "rgb24"), ler(["-c:v", "libvpx-vp9", "-i", rec], "gray")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", "30", "-i", "-",
                            "-t", f"{d}", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-an", saida],
                           stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    ultimo = None
    for _ in range(n):
        bs, bb, ba = fs.stdout.read(Q * 3), fb.stdout.read(Q * 3), fa.stdout.read(Q)
        if len(bs) < Q * 3 or len(bb) < Q * 3:
            break
        if len(ba) == Q:
            ultimo = ate_a_borda(np.frombuffer(ba, np.uint8).reshape(1920, 1080), fundos).astype(np.float32)[..., None] / 255
        a = ultimo if ultimo is not None else 0
        q = np.frombuffer(bb, np.uint8).reshape(1920, 1080, 3) * a + np.frombuffer(bs, np.uint8).reshape(1920, 1080, 3) * G * (1 - a)
        enc.stdin.write(np.clip(q + 0.5, 0, 255).astype(np.uint8).tobytes())
    for f in (fs, fb, fa):
        f.stdout.close(); f.wait()
    enc.stdin.close()
    err = enc.stderr.read().decode()
    if enc.wait():
        raise RuntimeError("não consegui pôr você na frente do fundo: " + err[-200:])


def efeito_fundo(P, page, e, params, de, ate):
    """camada "fundo" (Amanda, 2026-12-05, Zoom vertigem): a sala dela sem ela (sala_sem_ela) entra na caixa do efeito
    como um vídeo (classe "sala"), e o efeito anima só ela pela linha do tempo (o tamanho, o centro, o desfoque); por
    cima, ela, com os pixels do próprio vídeo e o contorno do recorte do quadro (uma cópia só dela, igual ao vídeo). Sai
    um vídeo da tela inteira que entra no lugar do vídeo dela no quadro. Guarda em cache/efeitos_atras e devolve o
    (nome do arquivo em composicao/assets/efeitos/, a caixa)."""
    from config import hyperframes, render_env
    m = re.search(r'<video id="aroll" src="assets/([^"]+)"', page)
    if not m:
        raise RuntimeError("não achei o seu vídeo na montagem")
    base = P.path("composicao", "assets", m.group(1))
    d = round(ate - de, 3)
    rec = recorte_janela(P, base, de, ate)
    sala = sala_sem_ela(P, base, rec, de, ate)
    js = open(os.path.join(PASTA, e["js"]), encoding="utf-8").read()
    chave = hashlib.sha1(json.dumps([js, params, d, os.path.basename(sala)], sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:14]
    pasta = P.path("cache", "efeitos_atras")
    nome = f"fundo_{chave}.mp4"
    pronto = os.path.join(pasta, nome)
    if not os.path.exists(pronto):
        _nunca_na_previa()
        comp = os.path.join(pasta, f"comp_{chave}")
        shutil.rmtree(comp, ignore_errors=True)
        os.makedirs(os.path.join(comp, "assets"))
        shutil.copy2(sala, os.path.join(comp, "assets", "sala.mp4"))
        open(os.path.join(comp, "index.html"), "w", encoding="utf-8").write(f"""<!doctype html>
<html><head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>body {{ margin: 0; background: #000; }} #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}</style>
</head><body><div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{d}">
<div id="ef" class="clip efeito" data-start="0" data-duration="{d}" data-track-index="1" style="position:absolute;inset:0;overflow:hidden">
<video class="sala" src="assets/sala.mp4" muted playsinline data-start="0" data-duration="{d}" data-track-index="2" style="position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover"></video>
</div>
</div><script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
window.EFEITOS = {{}};
{js}
window.EFEITOS[{json.dumps(e["id"])}](document.getElementById("ef"), {json.dumps(imagens_no(e, params, P, os.path.join(comp, "assets"), "assets/"), ensure_ascii=False)}, {INICIO_PRONTA}, {d}, tl);
window.__timelines["main"] = tl;
</script></body></html>""")
        mov = os.path.join(pasta, f"fundo_{chave}_sala.mp4")
        r = subprocess.run([*hyperframes(), "render", "--sdr", "-o", mov], cwd=comp, capture_output=True, text=True, env=render_env())
        shutil.rmtree(comp, ignore_errors=True)
        if r.returncode or not os.path.exists(mov):
            raise RuntimeError("o movimento do fundo não saiu: " + (r.stderr or r.stdout or "")[-200:])
        # ela por cima: os pixels do próprio vídeo, com o contorno do recorte do quadro (uma cópia só dela, igual ao vídeo),
        # reto até a borda onde o quadro corta o corpo dela; a sala andando ganha o escurecido preso à tela de volta, uma
        # vez só: tela = ela·a + sala·moldura·(1 − a) (o vídeo dela já tem o escurecido, a sala andando não)
        try:
            compor_fundo(mov, base, rec, de, d, sala[:-4] + "_moldura.npz", pronto + ".parte.mp4")
        finally:
            os.remove(mov)
        os.replace(pronto + ".parte.mp4", pronto)
    os.makedirs(P.path("composicao", "assets", "efeitos"), exist_ok=True)
    shutil.copy2(pronto, P.path("composicao", "assets", "efeitos", nome))
    return nome, list(TELA_INTEIRA)

# ---------- camada "camadas": o quadro se abre em folhas soltas (2026-12-05, Camadas que se abrem) ----------
ONDA = (72, 0.8)            # a voz do quadro que o motor manda (p._onda): quantas barras e quantos s antes e depois do quadro


def sala_na_tela(sala):
    """a sala sem ela com o escurecido preso à tela de volta (moldura): pra quando a sala é uma folha que anda junto com
    a tela inteira (camada "camadas"), igual à sala que o vídeo mostra. Uma vez só, ao lado da sala (~3 s a cada 3 s)."""
    import numpy as np
    out = sala[:-4] + "_tela.mp4"
    if os.path.exists(out):
        return out
    _nunca_na_previa()
    G = np.load(sala[:-4] + "_moldura.npz")["G"].astype(np.float32)[..., None]
    Q = 1080 * 1920 * 3
    le = subprocess.Popen(["ffmpeg", "-v", "error", "-i", sala, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", "30", "-i", "-",
                            "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", out + ".parte.mp4"], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    while True:
        b = le.stdout.read(Q)
        if len(b) < Q:
            break
        enc.stdin.write(np.clip(np.frombuffer(b, np.uint8).reshape(1920, 1080, 3) * G + 0.5, 0, 255).astype(np.uint8).tobytes())
    le.stdout.close(); le.wait(); enc.stdin.close()
    err = enc.stderr.read().decode()
    if enc.wait():
        raise RuntimeError("não consegui fazer a sala: " + err[-200:])
    os.replace(out + ".parte.mp4", out)
    return out


VOCE_BORDA = 2             # px: quanto o contorno dela encolhe na folha solta (a beirada clara do recorte, que sobre o
                           # vazio escuro vira uma linha clara em volta dela)


def voce_solta(rec):
    """ela recortada pra folha solta (camada "camadas"): o recorte do quadro com o contorno VOCE_BORDA px pra dentro e
    macio, sem a beirada clara da parede em volta do cabelo. Na beirada meio transparente (os fios soltos, onde a parede
    aparece entre eles) a cor escurece junto com a transparência: sobre um fundo escuro não fica contorno claro
    (2026-12-05, Frase montada). Uma vez só, ao lado do recorte (~15 s a cada 3 s)."""
    out = rec[:-5] + "_solta2.webm"
    if os.path.exists(out):
        return out
    _nunca_na_previa()
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-c:v", "libvpx-vp9", "-i", rec, "-filter_complex",
                        "[0:v]format=yuva420p,split[c][a];[a]alphaextract," + ",".join(["erosion"] * VOCE_BORDA)
                        + ",gblur=sigma=0.8,split[m][m2];[m2]format=gbrp[mc];[c]format=gbrp[cc];"
                        "[cc][mc]blend=all_mode=multiply[d];[d][m]alphamerge,format=yuva420p[o]", "-map", "[o]", "-c:v", "libvpx-vp9",
                        "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", "-b:v", "0", "-crf", "20", "-row-mt", "1", out + ".parte.webm"],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("não consegui soltar o seu recorte: " + r.stderr[-200:])
    os.replace(out + ".parte.webm", out)
    return out


CONTORNO = (54, 15)          # o contorno de cima dela que o motor manda (p._contorno): faixas de 20 px e medidas por segundo


# UM POR VEZ (2026-12-07, a prévia mais rápida): o preparo do quadro roda também em segundo plano (preparar_quadros); a
# prévia que pede o mesmo quadro espera o que já está sendo feito e usa o mesmo arquivo, nunca faz duas vezes nem escreve
# por cima. Uma trava por arquivo (json_seguro.trava, a mesma em todo computador).
def _fazendo(P, page, e, params, de, ate, fonte=None):
    """a trava da camada pronta de um efeito num quadro: feita uma vez só (2026-12-09: o storyboard e a prévia de um quadro
    faziam a mesma camada juntos, e o segundo a terminar não achava mais o arquivo de trabalho: "Não consegui preparar o
    efeito"). O que pede o mesmo quadro espera e usa o arquivo que ficou pronto."""
    import tempfile
    pasta = os.path.join(getattr(P, "dir", None) or tempfile.gettempdir(), "cache", "efeitos_atras")
    os.makedirs(pasta, exist_ok=True)
    return os.path.join(pasta, f"fazendo_{e.get('id') or e.get('camada')}_{float(de):.3f}_{float(ate):.3f}")


def _um_por_vez(chave):
    import functools

    def deco(f):
        @functools.wraps(f)
        def g(*a):
            import json_seguro
            with json_seguro.trava(chave(*a), espera=900):
                return f(*a)
        return g
    return deco


recorte_janela = _um_por_vez(lambda P, base, de, ate: caminho_recorte(P, base, de, ate))(recorte_janela)
efeito_pronto = _um_por_vez(_fazendo)(efeito_pronto)
sala_sem_ela = _um_por_vez(lambda P, base, rec, de, ate: rec[:-5] + ".sala")(sala_sem_ela)
sala_na_tela = _um_por_vez(lambda sala: sala[:-4] + ".tela")(sala_na_tela)
voce_solta = _um_por_vez(lambda rec: rec[:-5] + ".solta")(voce_solta)


def preparar_quadros(P):
    """A PRÉVIA DO EFEITO SEM A ESPERA DO RECORTE (Amanda, 2026-12-07: "é isso mesmo? demora tudo isso para mostrar um
    efeito que eu escolhi?" → "Sim, acelere"): assim que o storyboard fica pronto, em segundo plano, cada quadro "Só você
    falando" já ganha o que as camadas prontas precisam (ela recortada, a sala sem ela, ela solta, o topo e o contorno),
    uma vez só e nos mesmos arquivos que o vídeo usa. Escolher um efeito na fileira só espera o desenho dele (~10 s num
    quadro de 2,5 s, em vez de ~1 min). Um de cada vez, do primeiro quadro ao último; um só por vídeo."""
    import json_seguro
    mom = P.path("storyboard", "momentos.json")
    feitos = 0
    try:
        with json_seguro.trava(P.path("cache", "preparar_quadros"), espera=0.1):
            # o storyboard refeito enquanto este preparo roda (o outro preparo desiste, porque este está rodando): os
            # quadros novos entram na volta seguinte, até não sobrar nenhum (no máximo 5 voltas)
            for _volta in range(5):
                base = base_da_montagem(P)
                if not base or not os.path.exists(base) or not os.path.exists(mom):
                    break
                _st = os.stat(base)
                for f in recortes_velhos(P.path("cache", "efeitos_atras"), f"_{int(_st.st_mtime)}_{_st.st_size}", marcas_vivas(P)):
                    try:
                        os.remove(f)
                    except OSError:
                        pass
                ms = [m for m in json.load(open(mom, encoding="utf-8")).get("momentos") or [] if m.get("so_falando")
                      and not os.path.exists(caminho_recorte(P, base, float(m["de"]), float(m["ate"])))]
                if not ms:
                    break
                feitos += _preparar(P, base, ms)
    except OSError:          # já tem um preparo rodando neste vídeo (ele pega os quadros novos)
        return 0
    return feitos


def _preparar(P, base, ms):
    """uma volta do preparo: cada quadro da lista, enquanto o vídeo for o mesmo."""
    feitos = 0
    for m in ms:
        if base_da_montagem(P) != base or not os.path.exists(base):    # o vídeo mudou: a próxima volta recomeça
            break
        de, ate = float(m["de"]), float(m["ate"])
        try:
            rec = recorte_janela(P, base, de, ate)
            sala_na_tela(sala_sem_ela(P, base, rec, de, ate))
            voce_solta(rec)
            topo_pelo_recorte(P, rec)
            contorno_do_recorte(rec)
            feitos += 1
        except Exception as e:  # noqa: BLE001 — um quadro que não deu não para os outros; a prévia faz na hora
            print(f"quadro {m.get('n')}: {e}")
    return feitos


def preparar_em_segundo_plano(P):
    """roda o preparar_quadros sozinho, sem prender quem chamou (o storyboard), com prioridade baixa."""
    cmd = [sys.executable, "-I", os.path.abspath(__file__), "preparar", P.dir]
    if os.name == "nt":
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0) | getattr(subprocess, "DETACHED_PROCESS", 0))
    else:
        subprocess.Popen(["nice", "-n", "10"] + cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def contorno_do_recorte(rec):
    """o contorno de cima dela ao longo do quadro (p._contorno), pra efeito que pousa coisas na cabeça e nos ombros dela:
    [[t, [y, …]], …], CONTORNO[1] vezes por segundo (t em s do começo do quadro), y em fração da tela da linha mais alta
    com ela em cada uma das CONTORNO[0] faixas da largura (1 = ela não está na faixa). Medido no recorte do quadro (o
    mesmo que vaza o contorno), sem fios soltos (a faixa conta só onde ela cobre mais da metade). Guardado ao lado dele."""
    import numpy as np
    guardado = rec + ".contorno.json"
    try:
        return json.load(open(guardado))
    except (OSError, ValueError):
        pass
    n, fps = CONTORNO
    raw = subprocess.run(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", rec, "-vf", f"fps={fps},alphaextract,scale={n}:1920:flags=area",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    q = n * 1920
    out = []
    for k in range(len(raw) // q):
        a = np.frombuffer(raw[k * q:(k + 1) * q], np.uint8).reshape(1920, n) > 128
        ys = np.where(a.any(axis=0), a.argmax(axis=0), 1920) / 1920.0
        out.append([round(k / fps, 3), [round(float(y), 4) for y in ys]])
    json.dump(out, open(guardado, "w"))
    return out


def palavras_do_quadro(P, de, ate):
    """a fala do quadro com os tempos (p._palavras): [[palavra, começo, fim]], em s contados do começo do quadro."""
    try:
        W = json.load(open(P.path("transcricao", "aroll.words.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [[w["w"].strip(), round(max(0.0, w["s"] - de), 3), round(min(ate, w["e"]) - de, 3)] for w in W
            if w.get("w", "").strip() and de - 0.05 <= (w["s"] + w["e"]) / 2 <= ate + 0.05]


def onda_do_quadro(base, de, ate):
    """a voz do quadro em barras (p._onda): o nível (RMS) da voz de ONDA[1] s antes a ONDA[1] s depois do quadro, de 0,035
    a 1, e o trecho que as barras cobrem, em s contados do começo do quadro: {"de", "ate", "barras"}."""
    import numpy as np
    n, folga = ONDA
    a, b = max(0.0, de - folga), ate + folga
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", base, "-vn", "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    if len(x) < n:
        return {"de": round(a - de, 3), "ate": round(b - de, 3), "barras": [0.035] * n}
    lim = np.linspace(0, len(x), n + 1).astype(int)
    v = np.array([np.sqrt(np.mean(x[lim[i]:lim[i + 1]] ** 2)) for i in range(n)])
    v = np.clip((v / max(1e-9, v.max())) ** 0.75, 0.035, 1)
    return {"de": round(a - de, 3), "ate": round(b - de, 3), "barras": [round(float(y), 3) for y in v]}


def legenda_do_quadro(P, de):
    """como a legenda de verdade aparece no quadro (p._legenda), pra o efeito que leva a legenda pra dentro dele: a fonte
    do vídeo (num nome só dela), a grossura, as cores, a caixa (maiúsculas ou não), o tamanho e o centro na tela (o que a
    montagem gravou). Devolve (dados, arquivo da fonte)."""
    import config
    arq = P.fonte_video()[0]
    S = P.S or {}
    L = S.get("legenda") or {}
    peso = ((L.get("composta") or {}).get("peso") if isinstance(L.get("composta"), dict) else None) or L.get("peso") \
        or (S.get("fonte") or {}).get("peso") or _pesos(arq)[1]
    centro = 0.67
    try:
        tr = json.load(open(P.path("cache", "layouts.json"), encoding="utf-8")).get("trechos") or []
        q = next((x for x in tr if x["de"] - 1e-3 <= de < x["ate"]), None)
        centro = (q or {}).get("legenda_centro") or centro
    except (OSError, ValueError, AttributeError):
        pass
    cv = P.cores_video()
    return {"familia": "EfLegenda", "peso": int(peso), "cor": cv["texto"].upper(), "destaque": cv["destaque"].upper(),
            "caixa": config.caixa_da_legenda(L), "px": int(L.get("tamanho_px") or 56), "centro": round(float(centro), 4)}, arq


def efeito_camadas(P, page, e, params, de, ate, fonte=None):
    """camada "camadas" (Amanda, 2026-12-05, Camadas que se abrem): o quadro vira folhas soltas que o efeito mexe em 3D.
    O motor entrega na caixa do efeito (a tela inteira) três vídeos do quadro: a sala dela sem ela (classe "sala", com o
    escurecido da tela, igual à que o vídeo mostra), ela recortada (classe "voce", com o fundo transparente) e o próprio
    vídeo dela (classe "original", pros quadros em que tudo está fechado e plano, sem emenda); e os dados do quadro: a
    fala com os tempos (p._palavras), a voz em barras (p._onda), a legenda como ela aparece (p._legenda) e o rosto
    (p._rosto), tudo em s contados do começo do quadro. Sai um vídeo da tela inteira que entra no lugar do vídeo dela
    no quadro. Guarda em cache/efeitos_atras e devolve o (nome do arquivo em composicao/assets/efeitos/, a caixa)."""
    from config import hyperframes, render_env
    m = re.search(r'<video id="aroll" src="assets/([^"]+)"', page)
    if not m:
        raise RuntimeError("não achei o seu vídeo na montagem")
    base = P.path("composicao", "assets", m.group(1))
    d = round(ate - de, 3)
    rec = recorte_janela(P, base, de, ate)
    sala = sala_na_tela(sala_sem_ela(P, base, rec, de, ate))
    leg, arq_leg = legenda_do_quadro(P, de)
    import regras
    params = dict(params, _palavras=palavras_do_quadro(P, de, ate), _onda=onda_do_quadro(base, de, ate), _legenda=leg,
                  _ligacao=sorted(regras.LIGACAO),      # a lista única das palavras de ligação (efeito que quebra texto em linhas)
                  _cabeca=topo_pelo_recorte(P, rec),    # o topo da cabeça dela, medido no recorte (o mapa do rosto erra o topo)
                  _contorno=contorno_do_recorte(rec))   # o contorno de cima dela, quadro a quadro (efeito que pousa coisas nela)
    js = open(os.path.join(PASTA, e["js"]), encoding="utf-8").read()
    fontes = [f for f in (fonte, arq_leg) if f]
    chave = hashlib.sha1(json.dumps([js, params, d, os.path.basename(sala), [os.path.basename(f) for f in fontes], [os.path.getmtime(f) for f in fontes], VOCE_BORDA, "solta2"],
                                    sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:14]
    pasta = P.path("cache", "efeitos_atras")
    nome = f"camadas_{chave}.mp4"
    pronto = os.path.join(pasta, nome)
    if not os.path.exists(pronto):
        _nunca_na_previa()
        comp = os.path.join(pasta, f"comp_{chave}")
        shutil.rmtree(comp, ignore_errors=True)
        os.makedirs(os.path.join(comp, "assets"))
        shutil.copy2(sala, os.path.join(comp, "assets", "sala.mp4"))
        shutil.copy2(voce_solta(rec), os.path.join(comp, "assets", "voce.webm"))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{de:.3f}", "-t", f"{d + 0.1:.3f}", "-i", base, "-an", "-c:v", "libx264",
                        "-crf", "12", "-pix_fmt", "yuv420p", os.path.join(comp, "assets", "original.mp4")], check=True)
        faces = []
        for fam, arq in ((params.get("_familia"), fonte), (leg["familia"], arq_leg)):
            if fam and arq:
                ext = os.path.splitext(arq)[1]
                shutil.copy2(arq, os.path.join(comp, "assets", fam + ext))
                faces.append(f'@font-face {{ font-family: "{fam}"; src: url("assets/{fam}{ext}"); font-weight: {_pesos(arq)[0]}; }}')
        vid = lambda c, src: (f'<video class="{c}" src="assets/{src}" muted playsinline data-start="0" data-duration="{d}" '
                              f'data-track-index="{2 + ("sala", "voce", "original").index(c)}" style="position:absolute;left:0;top:0;width:100%;height:100%"></video>')
        open(os.path.join(comp, "index.html"), "w", encoding="utf-8").write(f"""<!doctype html>
<html><head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>{" ".join(faces)} body {{ margin: 0; background: #000; }} #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}</style>
</head><body><div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{d}">
<div id="ef" class="clip efeito" data-start="0" data-duration="{d}" data-track-index="1" style="position:absolute;inset:0;overflow:hidden">
{vid("sala", "sala.mp4")}
{vid("voce", "voce.webm")}
{vid("original", "original.mp4")}
</div>
</div><script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
window.EFEITOS = {{}};
{js}
window.EFEITOS[{json.dumps(e["id"])}](document.getElementById("ef"), {json.dumps(imagens_no(e, params, P, os.path.join(comp, "assets"), "assets/"), ensure_ascii=False)}, {INICIO_PRONTA}, {d}, tl);
window.__timelines["main"] = tl;
</script></body></html>""")
        r = subprocess.run([*hyperframes(), "render", "--sdr", "-o", pronto + ".parte.mp4"], cwd=comp, capture_output=True, text=True,
                           env=render_env())
        shutil.rmtree(comp, ignore_errors=True)
        if r.returncode or not os.path.exists(pronto + ".parte.mp4"):
            raise RuntimeError("as folhas do efeito não saíram: " + (r.stderr or r.stdout or "")[-200:])
        os.replace(pronto + ".parte.mp4", pronto)
    os.makedirs(P.path("composicao", "assets", "efeitos"), exist_ok=True)
    shutil.copy2(pronto, P.path("composicao", "assets", "efeitos", nome))
    return nome, list(TELA_INTEIRA)


INICIO_JS, FIM_JS = "/* efeitos visuais (motor/efeitos_visuais.py) */", "/* fim dos efeitos visuais */"
INICIO_CSS, FIM_CSS = "<!-- fontes dos efeitos visuais (motor/efeitos_visuais.py) -->", "<!-- fim das fontes dos efeitos -->"
SOM_TRILHA = 40             # os sons dos efeitos, um por trilha (longe das do vídeo, da música e dos efeitos sonoros)


def _sem_efeitos(page):
    """a página sem os efeitos de uma montagem anterior (o aplicar pode rodar de novo na mesma página sem duplicar)."""
    page = re.sub(r'\n<div id="ef\d+" class="clip efeito"[^>]*></div>', "", page)
    page = re.sub(r'\n<video id="efa\d+" class="clip efeito-atras"[^>]*></video>', "", page)
    page = re.sub(r'\n<audio id="efs\d+_\d+" class="efeito-som"[^>]*></audio>', "", page)
    i = page.find(INICIO_CSS)
    j = page.find(FIM_CSS, i) if i >= 0 else -1
    if i >= 0 and j >= 0:
        page = page[:i] + page[j + len(FIM_CSS) + 1:]
    i = page.find(INICIO_JS)
    j = page.find(FIM_JS, i) if i >= 0 else -1
    return page[:i] + page[j + len(FIM_JS) + 1:] if i >= 0 and j >= 0 else page


def no_titulo(E, de, ate):
    """o título do vídeo (edicao.json -> titulo, o mesmo em todo estilo) está na tela em [de, ate]? Ele ocupa o espaço
    acima da cabeça: nesse tempo não entra efeito (2026-11-30, teste no C0290: o "Texto que surge" ficou em cima do título)."""
    g = E.get("titulo") if isinstance(E.get("titulo"), dict) else None
    return bool(g and "".join(g.get("linhas") or []).strip() and g.get("de", 0) < ate - 0.05 and g.get("ate", 0) > de + 0.05)


def com_midia(E, de, ate):
    """o tempo [de, ate] tem foto ou vídeo no plano (trecho com outro jeito que não "só você falando")? A conferência e
    o storyboard.py (antes de gravar o efeito escolhido na fileira) usam a mesma conta."""
    return bool([t for t in E.get("trechos") or [] if t.get("de", 0) < ate - 0.05 and t.get("ate", 0) > de + 0.05
                 and (t.get("layout") not in SO_FALANDO or t.get("midias"))])


def problemas(P):
    """o que a conferência automática acusa: efeito que não coube acima da cabeça, que encosta no rosto ou que caiu
    num momento com foto ou vídeo (efeito só nos quadros "Só você falando")."""
    out = []
    try:      # NADA SOME SEM AVISO (2026-12-11): efeito do plano que ficou de fora do vídeo, com o motivo
        for f in json.load(open(P.path("cache", "efeitos_fora.json"), encoding="utf-8")):
            out.append({"t": f.get("de", 0), "tipo": "efeito_fora", "texto": f"o efeito \"{f.get('nome')}\" ficou de fora do vídeo: {f.get('motivo')}"})
    except (OSError, ValueError):
        pass
    try:
        caixas = json.load(open(P.path("cache", "efeitos_visuais.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return out
    E, rostos = P.edicao() or {}, _rostos(P)
    for c in caixas:
        de, ate, cx = c["de"], c["ate"], c["caixa"]
        if c.get("camada", "acima") == "acima" and cx[3] - cx[1] < ALTURA_MIN:
            out.append({"t": de, "tipo": "efeito", "texto": f"o efeito \"{c['nome']}\" não coube fora do seu rosto"})
        if c.get("camada", "acima") == "acima" and any(de <= r[0] <= ate and r[2] < cx[3] - 0.005 and r[4] > cx[1] + 0.005 and r[1] < cx[2] and r[3] > cx[0] for r in rostos):
            out.append({"t": de, "tipo": "efeito", "texto": f"o efeito \"{c['nome']}\" encosta no seu rosto"})
        if no_titulo(E, de, ate):
            out.append({"t": de, "tipo": "efeito", "texto": f"o efeito \"{c['nome']}\" caiu em cima do título do vídeo"})
        if com_midia(E, de, ate):
            out.append({"t": de, "tipo": "efeito", "texto": f"o efeito \"{c['nome']}\" caiu num momento com foto ou vídeo "
                                                            "(efeito só nos quadros \"Só você falando\")"})
    return out


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "preparar":     # python motor/efeitos_visuais.py preparar projetos/<slug>
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from config import Projeto
        print(f"quadros preparados: {preparar_quadros(Projeto(sys.argv[2]))}")
