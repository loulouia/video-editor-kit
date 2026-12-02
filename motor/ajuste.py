"""Ajuste fino — a aba Preview vira um editor com linha do tempo (Amanda, 2026-11-12, fase 1).

Ela clica num item da linha do tempo (título, imagem, legenda, zoom, som, música), escolhe a mudança e ela fica no
RASCUNHO (painel.json -> ajuste.rascunho). Nada é processado até ela clicar em "Salvar e refazer": aí este script
guarda a versão atual (versao/ajuste/vN.json = edicao.json + midias.json + projeto.json), aplica o rascunho, remonta
(montar_layouts.py + gerar.py, só os pedaços que mudaram) e roda a conferência automática. A página toca a montagem viva
(motor/montagem_viva.js), sem render; o mp4 sai só na Entrega. Toda versão pode voltar ("Versão N ▾").

  python motor/ajuste.py projetos/<slug> linha          # JSON da linha do tempo pra página (o servidor chama)
  python motor/ajuste.py projetos/<slug> executar       # o pedido do "Salvar e refazer" ou do "Versão N" que ela confirmou
                                                        # no chat (motor/pedidos.py): o Claude roda em segundo plano
  python motor/ajuste.py projetos/<slug> refazer        # aplica o rascunho e remonta (sem pedido; o executar chama)
  python motor/ajuste.py projetos/<slug> voltar <N>     # volta pra versão N e remonta (sem pedido; o executar chama)

Mudanças do rascunho (lista; a última de cada item vale):
  {"tipo": "midia",    "i": <trecho>, "lugar": "M8", "opcao": <j>}     trocar a imagem por outra opção já buscada
  {"tipo": "jeito",    "i": <trecho>, "layout": "L09"}                  trocar o jeito de mostrar ("B1" = tirar a imagem)
  {"tipo": "inteira",  "i": <trecho>, "valor": true}                    mostrar inteira, sem cortar
  {"tipo": "mov_foto", "i": <trecho>, "valor": "in"|"out"|null}         a foto da mídia cresce ou diminui de leve (2026-11-26)
  {"tipo": "som_midia", "i": <trecho>, "valor": true}                   o vídeo entra com o som dele (2026-11-18)
  {"tipo": "legenda",  "n": <legenda>, "texto": "..."}                  corrigir o texto (mesmas palavras da fala)
  {"tipo": "grande",   "n": <legenda>, "palavra": <k> | null}           palavra grande (bloco composto) ou nenhuma
  {"tipo": "negativo", "n": <legenda>, "valor": true}                   efeito negativo na legenda
  {"tipo": "zoom",     "de": s, "ate": s, "corte": "sem|medio|forte", "animado": "sem|in|out"}
  {"tipo": "sons",     "de": s, "ate": s, "sons": [{"som": "whoosh", "t": s}, ...]}   sons daquele corte, cada um no tempo dele ([] = nenhum)
  {"tipo": "titulo",   "texto": "..."}                                  título do começo ("" = sem título)
  {"tipo": "musica",   "arquivo": "_audio/musicas/x.mp3" | null}
  {"tipo": "legenda_tirar", "n": <legenda>}                              apagar essa legenda (lixeira/Delete; Amanda 2026-11-23)
  {"tipo": "legenda_unir", "n": <legenda>}                               juntar a legenda n com a seguinte (2026-11-25)
  {"tipo": "midia", ..., "inicio_dela": s}                              o trecho do vídeo que ela escolheu no player (baixa só ele)
  {"tipo": "momento_novo", "de": s, "ate": s, "layout": "LTD", "de_lugar": "M3", "link": "...", "inicio_dela": s | "arquivo": "img/x.jpg"}
                                       o espaço que sobrou quando ela encurtou uma imagem, com o jeito e a mídia que ela
                                       escolheu ali (2026-11-23): aplicado DEPOIS das outras mudanças (elas criam o trecho)
  {"tipo": "som_tirar", "t0": s, "som": "pop"}                          apagar esse som, em qualquer momento (2026-11-23)
  {"tipo": "midia", ..., "de_lugar": "M3", "link": "...", "opcao": -1}  foto ou vídeo de OUTRO momento da aba Mídias: entra
                                       como opção deste momento (copiada, "copiada_de"); a escolha do outro não muda (2026-11-23)
Fase 2 (Amanda, 2026-11-12) — arrastar:
  {"tipo": "tempo",    "i": <trecho>, "de": s, "ate": s}                 pontas do bloco da imagem (cada imagem é
                                       independente, Amanda 2026-11-18: o vizinho NÃO acompanha; onde sobra fica só ela falando)
  {"tipo": "legenda_tempo", "n": <legenda>, "de": s, "ate": s}          pontas da legenda (Amanda, 2026-11-18)
  {"tipo": "titulo_tempo", "ate": s}                                     até quando o título do começo fica
  {"tipo": "som_mover", "t0": s, "t": s, "som": "whoosh"}               som arrastado pra outro ponto
  {"tipo": "caixa",    "i": <trecho>, "caixa": [x0, y0, x1, y1] | null}  lugar e tamanho da imagem na tela (% da tela)
  {"tipo": "midia_sua", "i": <trecho>, "arquivo": "img/x.jpg", "thumb": "cache/...", "video": false}
                                       foto/vídeo que ela mandou pelo "+" (qualquer trecho, inclusive tela preta e só ela falando)
Faixa Vídeo (Amanda, 2026-11-18), todo padrão:
  {"tipo": "video_tirar", "de": s, "ate": s}                           tirar esse trecho do vídeo (tempo do vídeo de agora);
                                       aplicado por último (motor/cortar_video.py: corta no bruto e ajusta todos os tempos)
  {"tipo": "video_mover", "de": s, "ate": s, "para": s}               levar esse pedaço pra entrar em `para` (um ponto entre
                                       dois pedaços, tempo do vídeo de agora); depois do tirar (os tempos passam pelo que
                                       saiu), um por um na ordem em que ela fez; tudo ligado ao pedaço vai junto
                                       (motor/cortar_video.py -> mover; Amanda 2026-11-18)
  {"tipo": "video_duplicar", "de": s, "ate": s}                        duplicar esse pedaço: ele entra de novo logo depois
                                       dele, com tudo o que é dele, e a cópia fica independente (lugares com nome novo);
                                       depois do tirar e do mover, na ordem em que ela fez (motor/cortar_video.py ->
                                       duplicar; Amanda 2026-12-01, "Duplicar já salva": o clique já vira o Salvar e refazer)
  {"tipo": "video_devolver", "t": s, "s": s, "lado": "fim"|"inicio"}  só o Claude grava (ajuste.py <pj> devolver …), pelo
                                       comentário dela de palavra comida pelo corte: devolve s segundos do bruto no fim ou no
                                       começo da palavra em t (tempo do vídeo de agora), DENTRO do mesmo Salvar e refazer,
                                       depois do tirar e do mover (o vídeo é montado uma vez só; Amanda, 2026-11-24)
  {"tipo": "inserto", "id": "S1", "dur": s}                          "só a mídia" (o vídeo dela pausa): duração nova, ou 0 =
                                       sai do vídeo; no Salvar e refazer, pelo cortar_video.inserir (Amanda, 2026-11-24)
"""
import hashlib, json, os, re, shutil, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from config import Projeto, RAIZ, tempo_legenda  # noqa: E402

PY = [sys.executable, "-I"]
SALVOS = ("edicao.json", "midias.json", "projeto.json", "cortes.json", "transcricao/aroll.words.json")


def _j(p, padrao=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return padrao


def _grava(p, d):
    tmp = p + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def _trazer_opcao(lug, m, L):
    """"Escolher da aba Mídias" no Ajuste fino (Amanda, 2026-11-23: "a opção de escolher entre imagens e vídeos da aba
    mídias, sem precisar montar todo o storyboard de novo"): a opção de OUTRO momento (`de_lugar`) vira uma opção copiada
    deste (`copiada_de`), achada depois pelo link como qualquer outra. A escolha do momento de onde ela veio não muda."""
    O = lug.get(m.get("de_lugar")) if m.get("de_lugar") and m.get("de_lugar") != m.get("lugar") else None
    if not O or L is None:
        return L
    o0 = next((o for o in O.get("opcoes") or [] if o.get("link") and o.get("link") == m.get("link")), None)
    if o0 and not any(o.get("link") == o0["link"] for o in L.get("opcoes") or []):
        L.setdefault("opcoes", []).append({**{k: v for k, v in o0.items() if k not in ("nova", "pedido_nota")}, "copiada_de": O["id"]})
    return L


def _unir_legendas(E, ns, tirar=()):
    """JUNTAR LEGENDAS (Amanda, 2026-11-25: "incluir a opção de unificar blocos de legendas"): cada n de `ns` junta a
    legenda n com a seguinte (n+1), se as palavras forem seguidas: texto emendado (uma palavra grande só: a 2ª perde a
    marca), da 1ª palavra da n à última da n+1. Junta do fim pro começo (n com n+1 já juntada vira um bloco só). Devolve
    os números que saem (a n+1 de cada junção), pra apagar junto com as legendas tiradas (os números de antes valem)."""
    L, sai = E.get("legendas") or [], []
    for n in sorted({n for n in ns if isinstance(n, int)}, reverse=True):
        if n < 0 or n + 1 >= len(L) or n in tirar or n + 1 in tirar or L[n][2] + 1 != L[n + 1][1]:
            continue
        ta, tb = L[n][0], L[n + 1][0]
        if re.search(r"\|\d", ta) and re.search(r"\|\d", tb):
            tb = re.sub(r"\|\d", "", tb)
        L[n] = [ta + " " + tb, L[n][1], L[n + 1][2]] + list(L[n][3:])
        sai.append(n + 1)
    return sai


def _tirar_legendas(E, ns):
    """apaga as legendas `ns` (índices) e acerta tudo que aponta pra elas pelo número (negativo, posição) ou pelas
    palavras (tempo puxado, composta guardada). Feito depois das outras mudanças de legenda (elas usam o número de antes)."""
    L = E.get("legendas") or []
    ns = {n for n in ns if isinstance(n, int) and 0 <= n < len(L)}
    if not ns:
        return 0
    mapa, novas, fora = {}, [], set()
    for n, leg in enumerate(L):
        if n in ns:
            fora.add((leg[1], leg[2]))
            continue
        mapa[n] = len(novas)
        novas.append(leg)
    E["legendas"] = novas
    if E.get("legendas_negativo"):
        E["legendas_negativo"] = sorted({mapa[k] for k in E["legendas_negativo"] if k in mapa})
    if isinstance(E.get("legenda_posicao"), dict):
        E["legenda_posicao"] = {str(mapa[int(k)]): v for k, v in E["legenda_posicao"].items() if int(k) in mapa}
    if E.get("legendas_tempo"):
        E["legendas_tempo"] = [x for x in E["legendas_tempo"] if (x.get("i"), x.get("j")) not in fora]
    if isinstance(E.get("legendas_compostas_antes"), dict):
        E["legendas_compostas_antes"] = {k: v for k, v in E["legendas_compostas_antes"].items()
                                         if tuple(int(x) for x in k.split("-")) not in fora}
    return len(ns)


def _trecho_dela(P, L, o, m, dur):
    """o trecho do vídeo que ela escolheu no player do Ajuste fino (Amanda, 2026-11-23: "quando for vídeo, precisa dar para
    escolher o trecho do vídeo"): `inicio_dela` na mudança. Baixa SÓ aquele pedaço, como a aba Mídias
    (`midias_trecho._baixar`, a duração do momento + 1 s), em insercoes/<bruto>/ com nome novo (o de antes fica), e a opção
    passa a apontar pra ele (`local`, `inicio` 0, `trecho_baixado`). Devolve "" ou o motivo de não ter baixado."""
    if m.get("inicio_dela") is None or not o.get("link") or o.get("tipo") not in ("video", "youtube"):
        return ""
    import midias_trecho as _MT
    ini = int(m["inicio_dela"])
    o["inicio_dela"] = ini
    if o.get("trecho_baixado") == ini and _arquivo_local(P, o):
        return ""
    ins = os.path.join(RAIZ, "insercoes", os.path.splitext(P.p.get("bruto", ""))[0])
    os.makedirs(ins, exist_ok=True)
    nome = _MT._nome(L or {"id": "M"}, o, ini)
    dest = os.path.join(ins, nome)
    ja = P.path("cache", "trechos", nome) if hasattr(P, "path") else ""
    if not os.path.exists(dest) and ja and os.path.exists(ja):      # a prévia já baixou este pedaço (2026-11-23)
        shutil.copy2(ja, dest)
    erro = "" if os.path.exists(dest) else _MT._baixar(o["link"], ini, ini + int(round(max(dur, 0.5) + 1)), dest)
    if erro:
        return erro
    import armazem; armazem.enviar_fundo_processo(f"insercoes/{os.path.basename(ins)}/{nome}")   # modo Drive: sobe pro Drive
    o.update({"local": os.path.relpath(dest, RAIZ), "arquivo": nome, "inicio": 0, "trecho_baixado": ini})
    return ""


def video_previa(P, lugar, de_lugar, link, ini, dur):
    """o vídeo trocado tocando na prévia do Ajuste fino (Amanda, 2026-11-23: "está bugado o vídeo da Virginia, não toca"
    → "Sim, tocar na hora"). Devolve ("arquivo", caminho, segundo de começo) quando o vídeo já está no computador (inteiro:
    toca do ponto; o pedaço certo: do começo), ou ("baixar", destino, segundo) pro servidor baixar SÓ o pedaço em
    cache/trechos/ (o _trecho_dela reaproveita no Salvar e refazer), ou ("nada", motivo, None)."""
    MJ = _j(P.path("midias.json"), {}) or {}
    lug = {L["id"]: L for L in MJ.get("lugares") or []}
    L = lug.get(de_lugar) or lug.get(lugar)
    o = next((x for x in (L or {}).get("opcoes") or [] if x.get("link") == link), None)
    if not o or o.get("tipo") not in ("video", "youtube"):
        return ("nada", "não é vídeo", None)
    ini = int(ini) if ini is not None else (int(o["inicio_dela"]) if o.get("inicio_dela") is not None else int(o.get("inicio") or 0))
    f = _arquivo_local(P, o)
    if f and o.get("trecho_baixado") is None:          # o vídeo inteiro já está aqui: toca do ponto
        return ("arquivo", f, ini)
    if f and o.get("trecho_baixado") == ini:           # o pedaço deste ponto já está aqui
        return ("arquivo", f, 0)
    import midias_trecho as _MT
    dest = P.path("cache", "trechos", _MT._nome(lug.get(lugar) or L, o, ini))   # o nome que o Salvar e refazer procura
    if os.path.exists(dest):
        return ("arquivo", dest, 0)
    if not o.get("link") or not str(o["link"]).startswith("http"):
        return ("nada", "sem link pra baixar", None)
    return ("baixar", dest, ini)


def _midia_de_agora(L, lugares, t, url_p):
    """qual opção é a mídia que ESTÁ neste trecho do vídeo (Amanda, 2026-11-23: "parece que perde a seleção do que estava
    selecionado (estava selecionado o vídeo da Silvia Braz e agora aparece como 'atual' o da Mônica)"): o "atual" do
    painel era a escolha da aba Mídias pro momento daquele tempo, não o que está no vídeo (mídia posta no espaço que sobrou,
    ou trocada de outro momento). Acha pelo link guardado na mídia, pelo nome do arquivo ou pelo nome que o editor dá
    ("<lugar>_op<n>"). Devolve (número da opção neste momento ou None, {"thumb", "titulo"} quando ela é de outro lugar)."""
    src = next(iter((t.get("midias") or {}).values()), None)
    arq = os.path.basename((src if isinstance(src, str) else (src or {}).get("arquivo")) or "")
    link = (src or {}).get("link") if isinstance(src, dict) else None
    if not arq:
        return (L or {}).get("escolha"), None
    base = lambda o: {os.path.basename(o.get(k) or "") for k in ("arquivo", "local", "guardada")} - {""}
    nome = re.match(r"([A-Za-z]+\d+)_op(\d+)\.", arq)
    def acha(Lx):
        ops = (Lx or {}).get("opcoes") or []
        for j, o in enumerate(ops):
            if (link and o.get("link") == link) or arq in base(o):
                return j
        if nome and Lx and Lx.get("id") == nome.group(1) and int(nome.group(2)) < len(ops):
            return int(nome.group(2))
        return None
    j = acha(L)
    if j is not None:
        return j, None
    for Lx in lugares or []:
        k = acha(Lx) if Lx is not L else None
        if k is not None:
            o = Lx["opcoes"][k]
            return None, {"thumb": url_p(o["thumb"]) if o.get("thumb") else None, "titulo": o.get("titulo", "")}
    return (L or {}).get("escolha"), None


def _opcao_por_link(L, m):
    """o número da opção escolhida no Ajuste fino, achado pelo link quando a página mandou (a lista da aba Mídias pode
    ter mudado entre o clique e o Salvar e refazer: opção nova no fim, opção que a conferência tirou)."""
    if L and m.get("link"):
        for k, o in enumerate(L.get("opcoes") or []):
            if o.get("link") == m["link"]:
                return k
    return m.get("opcao", -1)


def _painel(P):
    return _j(P.path("painel.json"), {}) or {}


def _ajuste(P):
    a = _painel(P).get("ajuste") or {}
    a.setdefault("rascunho", [])
    a.setdefault("versoes", [])
    return a


def _salva_ajuste(P, a):
    import json_seguro   # sob a trava entre programas: as Escolhas e o resto do painel nunca são apagados (2026-11-21)
    with json_seguro.editar(P.path("painel.json")) as pn:
        pn["ajuste"] = a


def _layouts(S):
    """padrão sem layouts (amanda, topo-livre, basico) devolve {} — o Ajuste fino usa o caminho simples (_trechos_simples)."""
    if not S.get("layouts"):
        return {}
    from config import layouts_de   # + Topo/Embaixo maior (universais)
    return {it["codigo"]: it for g in ("bases", "insercao") for it in layouts_de(S).get(g, [])}


def _layouts_todos(S):
    """os jeitos de mostrar de QUALQUER padrão (Amanda, 2026-11-17: "isso precisa valer para todos os padrões! É do
    dashboard e do preview, não do padrão"): os do padrão ou os universais (padrões de cartões: + "Cartão do padrão")."""
    from config import layouts_de
    return {it["codigo"]: it for g in ("bases", "insercao") for it in layouts_de(S).get(g, [])}


def _arrastavel(L):
    """a foto desse jeito pode ser arrastada e redimensionada no vídeo? (não na tela inteira nem no celular entrando)"""
    cam = next((c for c in (L or {}).get("camadas", []) if c.get("tipo") == "midia"), {})
    cx = (L or {}).get("fila", {}).get("zona_base") or cam.get("caixa") or [0, 0, 100, 100]
    return bool(cam) and not cam.get("moldura_pct") and (cx[2] - cx[0]) < 95 and not (L or {}).get("painel")


def _anim_bloco(animacao):
    """animação cujo bloco inteiro ela move e redimensiona no Ajuste fino (as fotos dentro seguem a animação)."""
    import animacoes
    return bool(animacao) and animacao in animacoes.BLOCO_MOVEL


def _selecao(animacao, L, url_p):
    """a animação aplicada e as fotos escolhidas na aba Mídias, na ordem (1, 2, 3), pra página mostrar no Ajuste fino
    (Amanda, 2026-11-17: "não aparece que tem 3 imagens selecionadas e que foi aplicada uma edição dinâmica e qual")."""
    import animacoes
    ops = (L or {}).get("opcoes") or []
    esc = (L or {}).get("escolhas") or ([L["escolha"]] if (L or {}).get("escolha") is not None else [])
    sel = [{"n": k + 1, "titulo": ops[j].get("titulo", ""), "thumb": url_p(ops[j]["thumb"]) if ops[j].get("thumb") else None}
           for k, j in enumerate(esc) if 0 <= j < len(ops)]
    A = animacoes.POR_ID.get(animacao or "")
    return ({"id": animacao, "nome": A["nome"], "explica": A.get("explica", "")} if A else None), sel


def _uniao(caixas):
    cs = [c for c in caixas or [] if c]
    return [[min(c[0] for c in cs), min(c[1] for c in cs), max(c[2] for c in cs), max(c[3] for c in cs)]] if cs else []


VIDEO_EXT = (".mp4", ".mov", ".webm", ".m4v")


def _opcoes(P, L, url_p):
    return [{"j": j, "link": o.get("link"), "titulo": o.get("titulo", ""), "fonte": o.get("fonte", ""), "tipo": o.get("tipo"),
             "trecho": o.get("trecho"), "inicio": o.get("inicio"), "inicio_dela": o.get("inicio_dela"), "vertical": o.get("vertical"),
             "thumb": url_p(o["thumb"]) if o.get("thumb") else None,
             "local": bool(_arquivo_local(P, o)), "seu": bool(o.get("seu"))} for j, o in enumerate((L or {}).get("opcoes") or [])]


def _trechos_simples(P, E, lug, url_p=lambda r: r, url_img=lambda r: r, LAYT=None):
    """Ajuste fino nos padrões SEM layouts (C0286 basico, 2026-11-14: "Não consegui abrir a linha do tempo"): os momentos
    são os cards (foto/vídeo embaixo dela, edicao.json -> cards) e, entre eles, ela falando. Cada um com "card" = índice
    no edicao.json -> cards (None = só ela falando)."""
    dur = E.get("duracao") or 0
    cards = sorted(enumerate(E.get("cards") or []), key=lambda x: x[1]["de"])
    out, t = [], 0.0

    def add(de, ate, k=None, c=None):
        if ate - de < 0.05:
            return
        ms, L = [], None
        jeito = "B1"
        if c and c.get("jeito") != "B1":
            arq = c.get("arquivo")
            ms = [{"ph": "card", "arquivo": arq, "url": url_img(arq) if arq else None, "inteira": c.get("ajuste") == "conter",
                   "video": bool(arq and arq.lower().endswith(VIDEO_EXT)), "som": bool(c.get("som")), "mov": c.get("mov")}]
            jeito = c.get("jeito") or "CARD"
        L = _lugar_do_trecho(lug, {"de": de, "ate": ate})
        LJ_ = (LAYT or {}).get(jeito) or {}
        # o Ajuste fino é do dashboard (2026-11-17): jeito de mostrar, arrastar e as pontas do bloco em todo padrão
        _an, _sel = _selecao((c or {}).get("animacao"), L, url_p) if ms else (None, [])
        out.append({"i": len(out), "de": round(de, 3), "ate": round(ate, 3), "layout": jeito, "card": k,
                    "animacao": _an, "selecionadas": _sel,
                    "simples": False, "arrastavel": bool(ms) and (_anim_bloco((c or {}).get("animacao")) if (c or {}).get("animacao")
                                                   else _arrastavel(LJ_) and not (c or {}).get("extras")),
                    "grupo": _anim_bloco((c or {}).get("animacao")),
                    "bloco_imgs": [url_img(x) for x in [(c or {}).get("arquivo")] + list((c or {}).get("extras") or [])
                                   + list((c or {}).get("animacao_midias") or []) if x] if _anim_bloco((c or {}).get("animacao")) else [],
                    "caixa_dela": (c or {}).get("caixa_anim") if (c or {}).get("animacao") else (c or {}).get("caixa"),
                    "nome": LJ_.get("nome_simples") or ("Foto ou vídeo abaixo de você" if ms else "Você falando"), "midias": ms,
                    "lugar": L["id"] if L else None, "fala": (L or {}).get("fala", ""), "escolha": (L or {}).get("escolha"),
                    "opcoes": _opcoes(P, L, url_p) if L else [], "alternativas": []})
    for k, c in cards:
        add(t, c["de"])
        add(max(t, c["de"]), c["ate"], k, c)
        t = max(t, c["ate"])
    add(t, dur)
    return out


NARRADO_JEITOS = [("L01", "Tela inteira (do estilo)"), ("B1", "Só a sua voz (tela preta)"), ("L08", "Celular entrando"),
                  ("L09", "Topo"), ("L09G", "Topo maior"), ("L15", "Embaixo"), ("L15G", "Embaixo maior"),
                  ("L12", "Cartão no fundo preto")]
NARRADO_ARRASTA = {"L09", "L09G", "L15", "L15G", "L12"}


def _narrado_jeitos(P, S, E, trechos, lug):
    """Ajuste fino no padrão narrado (produzido; 2026-11-17, todo padrão): os jeitos da aba Mídias, com a prévia nas
    mesmas contas do montar_narrado (fundo preto, imagem inteira); o jeito e o lugar arrastado valem pro LUGAR inteiro
    (lá dentro as imagens trocam no ritmo do padrão)."""
    import montar_narrado as mn, narrado as nr
    from config import tela_segura
    tl, px = tela_segura(S), round(S["legenda"]["tamanho_pct_altura"] * 1920)
    cy = nr.centro_legenda(S, px)[1]
    mn.S_JEITO = S
    estilos = []
    for c, n in NARRADO_JEITOS:
        pv = None
        if c not in ("L01", "B1"):
            box, cam, _ = mn.caixa_jeito(c, cy, px, tl, S)
            if box:
                pv = {"caixa": [round(box[0] / 10.8, 2), round(box[1] / 19.2, 2), round(box[2] / 10.8, 2), round(box[3] / 19.2, 2)],
                      "fila": False, "folga_rosto": 0, "cheia": False, "raio_pct": cam.get("raio_pct", 0), "sombra": bool(cam.get("sombra")),
                      "moldura_pct": cam.get("moldura_pct") or 0, "fundo": "#000000", "ajuste": "conter"}
        elif c == "L01":
            pv = {"caixa": [0, 0, 100, 100], "fila": False, "folga_rosto": 0, "cheia": True, "raio_pct": 0, "sombra": False,
                  "moldura_pct": 0, "fundo": None, "ajuste": "cobrir"}
        estilos.append({"codigo": c, "nome": n, "pendente": False, "previa": pv})
    LG = {L["id"]: L for L in lug}
    Et = E.get("trechos") or []
    for t in trechos:
        x = Et[t["i"]] if t["i"] < len(Et) else {}
        if x.get("especial") or not x.get("lugar"):
            continue
        L = LG.get(x["lugar"]) or LG.get(x.get("assunto")) or {}
        j = L.get("estilo_escolhido") or "L01"
        t.update({"layout": j, "lugar": L.get("id", t.get("lugar")), "arrastavel": bool(t.get("midias")) and j in NARRADO_ARRASTA,
                  "caixa_dela": L.get("caixa_dela"), "nome": dict(NARRADO_JEITOS).get(j, t.get("nome"))})
    return estilos, trechos


def _telas_simples(P, trechos):
    """onde cada coisa está na tela nos padrões de cartões (pra clicar e arrastar a foto no vídeo): os momentos montados
    à parte (cache/momentos.json) e o cartão do padrão (cache/cartoes.json, gravado pelo gerar.py); o rosto pelo
    mapa do rosto daquele trecho."""
    import statistics
    rf = next((P.path(f) for f in ("cache/rosto.json", "cache/rosto_rapido.json") if os.path.exists(P.path(f))), None)
    FACE = (_j(rf, {}) or {}).get("rostos") or [] if rf else []
    def rosto(a, b):
        fs = [f[1:5] for f in FACE if a - 0.2 <= f[0] <= b + 0.2]
        return [round(statistics.median(v), 4) for v in zip(*fs)] if fs else None
    MOM = {m.get("card"): m for m in (_j(P.path("cache", "momentos.json"), {}) or {}).get("momentos", [])}
    EXT = (_j(P.path("cache", "cartoes.json"), {}) or {}).get("cartoes") \
        or (_j(P.path("cache", "capcut_camadas.json"), {}) or {}).get("extras") or []    # vídeo montado antes de 2026-11-22
    out = []
    for t in trechos:
        m = MOM.get(t.get("card")) if t.get("card") is not None else None
        if m:
            mt = m.get("midias_tela") or []
            out.append({"de": t["de"], "ate": t["ate"], "i": t["i"], "midias": _uniao(mt) if t.get("grupo") else mt,
                        "itens": mt if t.get("grupo") else [],
                        "rosto": m.get("rosto_tela") or rosto(t["de"], t["ate"]), "leg": m.get("legenda_centro")})
            continue
        mt = []
        if t.get("card") is not None:
            x = next((x for x in EXT if abs(x.get("de", -9) - t["de"]) < 0.05 and (x.get("camada") or {}).get("caixa")), None)
            if x:
                bx, by, bw, bh = x["camada"]["caixa"]
                mt = [[round(bx / 1080, 4), round(by / 1920, 4), round((bx + bw) / 1080, 4), round((by + bh) / 1920, 4)]]
        out.append({"de": t["de"], "ate": t["ate"], "i": t["i"], "midias": mt, "rosto": rosto(t["de"], t["ate"]), "leg": None})
    return out


def _zooms_simples(E):
    """zoom dos padrões sem layouts: edicao.json -> zoom.trechos (onde tem zoom no corte); o resto, sem zoom."""
    dur = E.get("duracao") or 0
    zt = (E.get("zoom") or {}).get("trechos") or []
    pts = sorted({0.0, dur, *[x for a, b in zt for x in (a, b) if 0 <= x <= dur]})
    return [{"de": a, "ate": b, "corte": "medio" if any(za <= (a + b) / 2 < zb for za, zb in zt) else "sem", "animado": "sem"}
            for a, b in zip(pts, pts[1:]) if b - a > 0.05]


def _nivel_zoom(S, z):
    niv = ((S.get("ritmo") or {}).get("zooms") or {}).get("enquadramentos", [1.0, 1.35, 1.7])
    if not z or z <= niv[0] + 0.01:
        return "sem"
    return "forte" if abs(z - niv[-1]) < abs(z - niv[min(1, len(niv) - 1)]) else "medio"


def _lugar_do_trecho(lugares, t):
    meio = (t["de"] + t["ate"]) / 2
    for L in lugares:
        if L.get("de") is not None and not L.get("oculto_por") and L["de"] - 0.05 <= meio < L["ate"] + 0.05:
            return L
    return None


def _arquivo_local(P, o):
    """caminho (absoluto) de uma opção já no computador, ou None se precisa baixar."""
    for k in ("local", "guardada"):
        if o.get(k):
            f = o[k] if os.path.isabs(o[k]) else os.path.join(RAIZ, o[k])
            if os.path.exists(f):
                return f
    if o.get("arquivo") and os.path.exists(P.path("composicao", "assets", "img", o["arquivo"])):
        return P.path("composicao", "assets", "img", o["arquivo"])
    if o.get("arquivo") and os.path.exists(os.path.join(RAIZ, o["arquivo"])):     # "insercoes/<bruto>/x.png" (2026-11-25)
        return os.path.join(RAIZ, o["arquivo"])
    if o.get("arquivo") and os.path.exists(P.path("composicao", "assets", "img", os.path.basename(o["arquivo"]))):
        return P.path("composicao", "assets", "img", os.path.basename(o["arquivo"]))     # já copiada pro vídeo: nunca baixar de novo
    if o.get("arquivo") and os.path.exists(P.path("composicao", "assets", o["arquivo"])):   # "img/x.jpg" (padrão narrado)
        return P.path("composicao", "assets", o["arquivo"])
    if o.get("tipo") in ("imagem", "foto", "logo", "pagina", "print") and o.get("print"):
        f = P.path(o["print"])
        return f if os.path.exists(f) else None
    return None


def _area(S):
    """margens que o motor usa nas imagens à frente (config.AREA_SEGURA via tela_segura) e o limite de baixo da imagem
    acima da legenda de 1 linha (montar_layouts.py: seguro_base − folga − altura da legenda − folga_rosto)."""
    from config import tela_segura
    T = tela_segura(S)
    leg = (S.get("legenda") or {}).get("tamanho_px", 62) * 1.4 / 1920
    return {"esq": T["midia_esquerda"], "dir": T["midia_direita"],
            "lim": round(T["seguro_base"] - T.get("folga_base_texto", 0) - leg - T["folga_rosto"], 4)}


# ------------------------------------------------------------------ linha do tempo (pra página)
def linha(pj):
    P = Projeto(pj)
    S, E = P.S, P.edicao()
    SIMPLES = not S.get("layouts")          # padrão de cartões: momentos = cards + ela falando
    LAY = _layouts_todos(S) if SIMPLES else _layouts(S)
    W = _j(P.path("transcricao", "aroll.words.json"), []) or []
    LJ = _j(P.path("cache", "layouts.json"), {}) or {}
    MJ = _j(P.path("midias.json"), {}) or {}
    lug = MJ.get("lugares") or []
    slug = os.path.basename(P.dir)
    url_p = lambda rel: f"/projeto/{slug}/{rel}"
    url_img = lambda arq: f"/composicao/{slug}/assets/{arq}"
    def previa(cod):
        """como a imagem entra em cada jeito de mostrar, pra prévia do rascunho na página seguir as MESMAS regras do motor
        (Amanda, 2026-11-12: a prévia saía fora das margens e sem os cantos arredondados): caixa (ou a zona embaixo do rosto
        nos layouts em fila), cantos (raio_pct, % da largura), sombra, moldura do celular e fundo. A página aplica as
        margens das mídias e o limite acima da legenda (regras.encaixar_lateral / encolher_acima) com o rosto daquele corte."""
        L = LAY.get(cod) or {}
        cams = L.get("camadas") or []
        ms = [c for c in cams if c.get("tipo") == "midia"]
        if not ms:
            return None
        c, F = ms[0], L.get("fila") or {}
        cx = F.get("zona_base") or c.get("caixa_sozinho") or c.get("caixa")
        cheia = (cx[2] - cx[0]) >= 95 and (cx[3] - cx[1]) >= 95
        return {"caixa": cx, "fila": bool(F), "folga_rosto": F.get("folga_rosto", 2), "cheia": cheia,
                "raio_pct": F.get("raio_pct", c.get("raio_pct", 0)), "sombra": bool(F.get("sombra", c.get("sombra"))),
                "moldura_pct": c.get("moldura_pct") or 0, "fundo": next((x.get("cor") for x in cams if x.get("tipo") == "cor"), None),
                "ajuste": c.get("ajuste", "cobrir"),
                # de lado a lado (Topo/Embaixo maior, Topo mesclado, Tela dividida): a caixa do jeito, como está; com degradê
                "painel": bool(c.get("painel")), "degrade": c.get("degrade")}
    from config import estilos_de
    estilos = [{"codigo": e["codigo"], "nome": e.get("curto") or e.get("nome"), "pendente": bool(e.get("pendente")),
                "previa": previa(e["codigo"]), "recorte": bool((LAY.get(e["codigo"]) or {}).get("recorte"))}     # tela verde: ela recortada só no Salvar
               for e in ((estilos_de(S) if SIMPLES else S.get("estilos_painel")) or [])]
    # jeito que saiu da lista (ex.: "Na sua frente", L19, 2026-11-17) continua no vídeo antigo que já usa ele
    _tem = {e["codigo"] for e in estilos}
    for _c in dict.fromkeys(t.get("layout") for t in E.get("trechos") or []):
        if _c and _c not in _tem and _c in LAY and previa(_c):
            estilos.append({"codigo": _c, "nome": {"L19": "Na sua frente"}.get(_c, LAY[_c].get("nome_simples") or _c),
                            "pendente": False, "previa": previa(_c)})

    trechos = _trechos_simples(P, E, lug, url_p, url_img, LAY) if SIMPLES else []
    for i, t in enumerate([] if SIMPLES else E.get("trechos", [])):
        lay = LAY.get(t.get("layout"), {})
        ms = []
        for ph, src in (t.get("midias") or {}).items():
            arq = src if isinstance(src, str) else (src or {}).get("arquivo")
            ms.append({"ph": ph, "arquivo": arq, "url": url_img(arq) if arq else None,
                       "inicio": (src.get("inicio") or 0) if isinstance(src, dict) else 0,     # mídia arrastada: o vídeo dela começa daqui
                       "inteira": isinstance(src, dict) and src.get("ajuste") == "conter",
                       "video": bool(arq and arq.lower().endswith((".mp4", ".mov", ".webm", ".m4v"))),
                       "som": isinstance(src, dict) and bool(src.get("som")),
                       "mov": src.get("mov") if isinstance(src, dict) else None})
        L = _lugar_do_trecho(lug, t)
        ops = []
        if L:
            ops = _opcoes(P, L, url_p)      # a mesma lista do "Escolher da aba Mídias", com o trecho de cada vídeo (2026-11-23)
        esc_real, atual = _midia_de_agora(L, lug, t, url_p)
        cam = next((c for c in lay.get("camadas", []) if c.get("tipo") == "midia"), {})
        cx = (cam.get("caixa") or [0, 0, 100, 100])
        arrastavel = bool(ms) and not cam.get("moldura_pct") and (cx[2] - cx[0]) < 95
        if t.get("animacao"):        # animação: só o bloco inteiro se move (e só nas de bloco); as fotos seguem a animação
            arrastavel = bool(ms) and _anim_bloco(t["animacao"])
        _an, _sel = _selecao(t.get("animacao"), L, url_p) if ms else (None, [])
        trechos.append({"i": i, "de": t["de"], "ate": t["ate"], "layout": t.get("layout"), "arrastavel": arrastavel,
                        "animacao": _an, "selecionadas": _sel,
                        "grupo": _anim_bloco(t.get("animacao")),
                        "bloco_imgs": [m_["url"] for m_ in ms if m_.get("url")] if _anim_bloco(t.get("animacao")) else [],
                        "caixa_dela": t.get("caixa_anim") if t.get("animacao") else next((src.get("caixa") for src in (t.get("midias") or {}).values() if isinstance(src, dict) and src.get("caixa")), None),
                        "nome": lay.get("nome_simples") or lay.get("nome") or t.get("layout"),
                        "midias": ms, "lugar": L["id"] if L else None, "fala": (L or {}).get("fala", ""),
                        "escolha": esc_real, "atual": atual, "opcoes": ops,
                        "alternativas": t.get("alternativas") or []})

    if S.get("modo") == "narrado":
        estilos, trechos = _narrado_jeitos(P, S, E, trechos, lug)

    legendas = []
    neg = set(E.get("legendas_negativo") or [])
    for n, (txt, a, b, *_) in enumerate(E.get("legendas", [])):
        if not W:
            break
        _lt = tempo_legenda(E, a, b)
        legendas.append({"n": n, "texto": txt, "de": _lt[0] if _lt else W[a]["s"], "ate": _lt[1] if _lt else W[min(b, len(W) - 1)]["e"],
                         "composta": "|" in txt, "negativo": n in neg, "tempo_dela": bool(_lt),
                         "limpo": re.sub(r"\|\d", "", txt).replace(" / ", " ").replace("_", " ")})

    zooms = _zooms_simples(E) if SIMPLES else []
    for t in ([] if SIMPLES else LJ.get("trechos", [])):
        if t.get("layout") in ("B1", "B3"):
            zooms.append({"de": t["de"], "ate": t["ate"], "corte": _nivel_zoom(S, t.get("zoom")),
                          "animado": "sem" if not t.get("zoom_anim") else ("in" if t["zoom_anim"] > 0 else "out")})

    # onde cada coisa está na tela, por corte (cache/layouts.json): clicar no vídeo seleciona a imagem ou a legenda
    telas = []
    for t in LJ.get("trechos", []):
        meio = (t["de"] + t["ate"]) / 2
        i = next((k for k, x in enumerate(E.get("trechos", [])) if x["de"] - 0.01 <= meio < x["ate"] + 0.01), None)
        _gr = i is not None and _anim_bloco((E.get("trechos") or [{}] * (i + 1))[i].get("animacao"))
        telas.append({"de": t["de"], "ate": t["ate"], "i": i, "midias": _uniao(t.get("midias_tela")) if _gr else (t.get("midias_tela") or []),
                      "itens": (t.get("midias_tela") or []) if _gr else [],
                      "rosto": t.get("rosto_tela"), "leg": t.get("legenda_centro")})

    if SIMPLES:
        telas = _telas_simples(P, trechos)
    sons = [{"t": s["t"], "som": s.get("som"), "origem": s.get("origem")} for s in (_j(P.path("cache", "efeitos.json"), []) or [])]
    biblioteca_sons = sorted({re.split(r"-\d", f)[0] for f in os.listdir(os.path.join(RAIZ, "_audio", "efeitos"))
                              if not f.startswith(".")}) if os.path.isdir(os.path.join(RAIZ, "_audio", "efeitos")) else []
    musicas = sorted(f for f in os.listdir(os.path.join(RAIZ, "_audio", "musicas")) if f.lower().endswith((".mp3", ".wav", ".m4a"))) \
        if os.path.isdir(os.path.join(RAIZ, "_audio", "musicas")) else []

    conf = _j(P.path("cache", "conferencia.json"), {}) or {}
    a = _ajuste(P)
    pn = _painel(P)
    return {
        "dur": E.get("duracao") or (W[-1]["e"] if W else 0),
        "palavras": [{"w": w.get("w") or w.get("word") or w.get("text", ""), "s": w["s"], "e": w["e"]} for w in W],
        "titulo": E.get("gancho") if not SIMPLES else ({"de": E["titulo"]["de"], "ate": E["titulo"]["ate"],
                                                         "texto": " ".join(E["titulo"].get("linhas") or [])} if E.get("titulo") else None),
        "simples": SIMPLES, "trechos": trechos, "telas": telas, "legendas": legendas, "zooms": zooms, "sons": sons,
        "legenda_max": (P.S.get("legenda") or {}).get("palavras_max"),     # juntar legendas: até quantas palavras sem palavra grande
        # o zoom na hora no vídeo do Ajuste fino (Amanda, 2026-11-18): os níveis e o ganho do zoom animado do estilo
        "zoom_niveis": __import__("config").niveis_zoom(P.S), "zoom_ganho": __import__("config").ganho_zoom_animado(P.S),
        "musica": E.get("musica"), "musicas": musicas, "biblioteca_sons": biblioteca_sons, "estilos": estilos,
        # "Escolher da aba Mídias" (Amanda, 2026-11-23): as fotos e vídeos de todos os momentos, na ordem do tempo, pra
        # trocar a imagem de um momento por uma de outro sem refazer o storyboard
        "midias_todas": [{"lugar": L["id"], "de": L["de"], "fala": (L.get("fala") or "")[:80], "opcoes": _opcoes(P, L, url_p)}
                         for L in sorted((L for L in lug if isinstance(L, dict) and L.get("de") is not None and not L.get("oculto_por")
                                          and L.get("opcoes")), key=lambda L: L["de"])],
        # em português claro e no momento certo (Amanda, 2026-11-18: "esse texto não diz nada para o usuário!"; o aviso
        # do trecho 18.00–20.46 aparecia em 0:00 com "(L19): 'midia_frente' cobre 100% do rosto")
        "avisos": [dict(x, texto=__import__("regras").aviso_claro(x.get("texto", ""), "ajuste")) for x in conf.get("problemas", [])]
                  + [{"t": ((__import__("regras").tempo_aviso(x) or (0,))[0]), "tipo": "montagem",
                      "texto": __import__("regras").aviso_claro(x, "ajuste")} for x in LJ.get("avisos", [])],
        "conferido": conf.get("quando"),
        "notas": (pn.get("preview") or {}).get("notas") or [],
        "area": _area(S),
        "zooms_forcados": E.get("zooms_forcados") or [],
        "video": _video(P, E.get("duracao") or (W[-1]["e"] if W else 0)),
        "rascunho": a["rascunho"], "versoes": a["versoes"], "estado": a.get("estado"), "erro": a.get("erro"),
        "pede_claude": a.get("pede_claude") or [],
        # modo caderno (2026-12-02): as folhas, pra mexer no esquema e nas marcas (faixa Folhas)
        "caderno": [{"n": k, "de": F["de"], "ate": F["ate"], "esquema": F.get("esquema"), "marcas": F.get("marcas") or []}
                    for k, F in enumerate((E.get("caderno") or {}).get("folhas") or [])] if P.S.get("modo") == "caderno" else None,
    }


def _video(P, dur):
    """faixa Vídeo: os pedaços do vídeo cortado (um por corte) e a tira de miniaturas."""
    import cortar_video
    try:
        tl = _j(P.path("timeline.json"), {}) or {}
        return {"trechos": cortar_video.trechos(P), "tira": cortar_video.tira(P, dur), "insertos": tl.get("insertos") or []}
    except Exception:  # noqa: BLE001 — sem a faixa, o resto do Ajuste fino continua
        return {"trechos": [], "tira": None}


# ------------------------------------------------------------------ aplicar o rascunho
def _tem_midia(t):
    return bool(t.get("midias")) and t.get("layout") not in ("B1", "B2", "B3", "B4")


def tempo_trecho(tr, i, de, ate):
    """pontas de um trecho com imagem nos layouts (Amanda, 2026-11-18: "se eu mexo em um elemento de imagem, o outro
    não precisa acompanhar … onde fica vazio na timeline é porque não tem nada"): a imagem muda de tempo sozinha. Vizinho
    sem imagem (só ela falando) cresce ou encolhe; vizinho com imagem fica como está — a imagem não passa por cima dele
    (para na ponta dele) e, se ela encolhe, o espaço que sobra vira um trecho só ela falando. Mínimo 0,4 s.
    A imagem pode cobrir INTEIRO o só-falando vizinho, também o de uma imagem que ela apagou (2026-11-25: "cliquei em
    deletar em cima de uma mídia na timeline, mas o espaço dela continua ocupado"): ele sai; até a próxima imagem, como na
    página (ajLimites). O que sobraria com menos de 0,25 s some na imagem (lasca)."""
    tr = [dict(x) for x in tr]
    t, pre, pos = tr[i], tr[:i], tr[i + 1:]
    a, b = round(de, 3), round(ate, 3)
    lo = next((x["ate"] for x in reversed(pre) if _tem_midia(x)), 0.0)
    hi = next((x["de"] for x in pos if _tem_midia(x)), pos[-1]["ate"] if pos else t["ate"])
    a, b = max(lo, min(a, b - 0.4)), min(hi, max(b, a + 0.4))
    a = lo if a - lo < 0.25 else a       # perto da imagem vizinha (menos que uma lasca, 0,25 s): cola, sem sobra sem nada
    b = hi if hi - b < 0.25 else b       # (2026-11-25: sobrava 0,03 s de vídeo cru entre a Tela verde e a Tela dividida)
    while pre and not _tem_midia(pre[-1]) and a - pre[-1]["de"] < 0.25:      # coberto (ou quase) pela imagem: sai
        a = min(a, pre.pop()["de"])
    while pos and not _tem_midia(pos[0]) and pos[0]["ate"] - b < 0.25:
        b = max(b, pos.pop(0)["ate"])
    if pre:
        if _tem_midia(pre[-1]):
            if a > pre[-1]["ate"] + 0.02:
                pre.append({"de": pre[-1]["ate"], "ate": a, "layout": "B1"})
        else:
            pre[-1]["ate"] = a
    elif a > 0.02:
        pre.append({"de": 0.0, "ate": a, "layout": "B1"})
    if pos:
        if _tem_midia(pos[0]):
            if b < pos[0]["de"] - 0.02:
                pos.insert(0, {"de": b, "ate": pos[0]["de"], "layout": "B1"})
        else:
            pos[0]["de"] = b
    elif b < t["ate"] - 0.02:
        pos.insert(0, {"de": b, "ate": t["ate"], "layout": "B1"})
    t["de"], t["ate"] = a, b
    return pre + [t] + pos


def legenda_tempo(E, m):
    """pontas da legenda: o tempo fica preso às palavras dela (edicao.json -> legendas_tempo; config.tempo_legenda)."""
    leg = (E.get("legendas") or [])[m["n"]]
    i, j = leg[1], leg[2]
    lt = [x for x in E.get("legendas_tempo") or [] if not (x.get("i") == i and x.get("j") == j)]
    if m.get("de") is not None:
        lt.append({"i": i, "j": j, "de": round(max(0.0, m["de"]), 3), "ate": round(max(m["de"] + 0.15, m["ate"]), 3)})
    E["legendas_tempo"] = lt


def _ultimas(rascunho):
    """a última mudança de cada item vale."""
    # a imagem do momento: a sua (midia_sua) e a opção (midia) são a mesma escolha, vale a última (2026-11-25)
    chave = lambda m: ("midia" if m["tipo"] == "midia_sua" else m["tipo"], m.get("i"), m.get("n"), round(m.get("de", -1), 2) if m["tipo"] in ("zoom", "sons", "momento_novo", "video_tirar") else
                       len(vistos) if m["tipo"] in ("video_mover", "video_duplicar") else
                       round(m.get("t0", -1), 2) if m["tipo"] in ("som_mover", "som_tirar") else
                       (round(m.get("t", -1), 2), m.get("lado")) if m["tipo"] == "video_devolver" else
                       m.get("id") if m["tipo"] == "inserto" else None)
    vistos = {}
    for m in rascunho:
        vistos[chave(m)] = m
    prio = {"midia_sua": 0, "midia": 1, "jeito": 2, "tempo": 9}   # a mídia entra antes de trocar o jeito de mostrar
    # tempo por último e do fim pro começo: nos layouts ele pode criar um trecho "só você falando" no meio (os índices
    # dos trechos de depois mudam)
    return sorted(vistos.values(), key=lambda m: (prio.get(m["tipo"], 3), -(m.get("i") or 0) if m["tipo"] == "tempo" else 0))


def previsao(rascunho, voltar=False):
    """quanto o Salvar e refazer leva, pro aviso da página (C0290, 2026-11-12: só zoom ~35 s; imagem/jeito/lugar ~5,5 min)."""
    pesadas = {"midia", "midia_sua", "jeito", "inteira", "mov_foto", "caixa", "tempo", "titulo_tempo", "video_tirar", "video_mover", "momento_novo",
               "video_devolver", "inserto", "video_duplicar"}
    if voltar or any(m.get("tipo") in pesadas for m in rascunho or []):
        return "uns 6 min"
    return "uns 1 min"


def _baixar(P, o, destino):
    """vídeo escolhido que ainda não está no computador: baixa (como na aba Mídias). Devolve True se baixou."""
    if not o.get("link"):
        return False
    from config import ytdlp_bin
    if not ytdlp_bin():           # sem o yt-dlp: não baixa; vira pedido pro Claude (ele pede o arquivo na pasta)
        return False
    cmd = [ytdlp_bin(), "-q", "--no-warnings", "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]",
           "--merge-output-format", "mp4", "-o", destino, o["link"]]
    if "youtube" in o["link"] or "youtu.be" in o["link"]:
        cmd[1:1] = ["--js-runtimes", "node"]
    else:
        cmd[1:1] = ["--cookies-from-browser", "chrome"]
    for _vez in range(2):     # vídeo que não baixou tenta de novo uma vez sozinho, sem pedir nada a ela (2026-11-22)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if r.returncode == 0 and os.path.exists(destino):
            return True
    return False


def _indice_no_tempo(P, E, de, ate):
    """o trecho "só você falando" que ocupa o meio de [de, ate] (layouts: edicao.json -> trechos; cartões: os momentos
    entre os cartões), ou None."""
    meio = (de + ate) / 2
    if P.S.get("layouts"):
        tr = E.get("trechos") or []
    else:
        MJ = _j(P.path("midias.json"), {}) or {}
        tr = _trechos_simples(P, E, MJ.get("lugares") or [])
    for k, t in enumerate(tr):
        if t["de"] - 0.01 <= meio < t["ate"] + 0.01 and not t.get("midias") and t.get("card") is None:
            return k
    return None


def _momentos_novos(P, novos):
    """o espaço que sobrou de uma imagem encurtada ganha a mídia e o jeito que ela escolheu ali (Amanda, 2026-11-23: "aqui
    reduzi o tamanho da mídia no topo, mas não está aparecendo o jeito de mostrar para eu escolher" → "Sim, escolher na
    hora"). Roda depois das outras mudanças (o "tempo" já criou o trecho só ela falando): acha esse trecho pelo meio do
    espaço, deixa o arquivo pronto (a sua foto, ou a opção da aba Mídias: o trecho dela, o arquivo que já está aqui ou
    baixado; a escolha do momento de onde ela veio não muda) e aplica como o "+ Mandar" (midia_sua + jeito)."""
    feitas, pede = 0, []
    fmt = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    if P.S.get("modo") == "narrado":
        return 0, [f"{fmt(m['de'])}: pôr uma mídia no espaço que sobrou ainda não sai sozinho no estilo Narrado" for m in novos]
    img_dir = P.path("composicao", "assets", "img")
    os.makedirs(img_dir, exist_ok=True)
    for mn in novos:
        E = P.edicao()
        k = _indice_no_tempo(P, E, mn["de"], mn["ate"])
        if k is None:
            pede.append(f"{fmt(mn['de'])}: não achei o espaço sem imagem onde você pôs a mídia (o tempo mudou?)")
            continue
        if mn.get("arquivo"):
            arq, vid = mn["arquivo"], bool(mn.get("video"))
        else:
            MJ = _j(P.path("midias.json"), {}) or {}
            L = next((x for x in MJ.get("lugares") or [] if x.get("id") == mn.get("de_lugar")), None)
            o = next((x for x in (L or {}).get("opcoes") or [] if x.get("link") and x.get("link") == mn.get("link")), None)
            if not o:
                pede.append(f"{fmt(mn['de'])}: a mídia que você escolheu não está mais na aba Mídias")
                continue
            o2 = dict(o)          # a opção do outro momento não muda
            err = _trecho_dela(P, L, o2, mn, mn["ate"] - mn["de"])
            if err:
                pede.append(f"{fmt(mn['de'])}: o trecho de \"{o.get('titulo', '')}\" não baixou sozinho ({err})")
                continue
            f = _arquivo_local(P, o2)
            ext = os.path.splitext(f)[1] if f else (".mp4" if o2.get("tipo") in ("video", "youtube") else ".jpg")
            nome = os.path.basename(f) if f else f"{L['id']}_op{(L.get('opcoes') or []).index(o)}{ext}"
            dest = os.path.join(img_dir, nome)
            if f and os.path.abspath(f) != os.path.abspath(dest):
                shutil.copy2(f, dest)
            elif not f and not _baixar(P, o2, dest):
                pede.append(f"{fmt(mn['de'])}: o vídeo \"{o.get('titulo', '')}\" não baixou sozinho ({o.get('link', '')})")
                continue
            arq, vid = "img/" + nome, ext.lower() in VIDEO_EXT
        sint = [{"tipo": "midia_sua", "i": k, "arquivo": arq, "video": vid, "link": mn.get("link")}]
        if mn.get("layout") and mn["layout"] != "B1":
            sint.append({"tipo": "jeito", "i": k, "layout": mn["layout"]})
        tk = E["trechos"][k]      # ela puxou as pontas (2026-11-25): o momento novo do tamanho dela, o resto fica só ela falando
        if abs(tk["de"] - mn["de"]) > 0.03 or abs(tk["ate"] - mn["ate"]) > 0.03:
            sint.append({"tipo": "tempo", "i": k, "de": max(tk["de"], mn["de"]), "ate": min(tk["ate"], mn["ate"])})
        f2, p2 = aplicar(P, sint)
        feitas, pede = feitas + f2, pede + p2
    return feitas, pede


def aplicar(P, rascunho):
    """aplica as mudanças no edicao.json/midias.json. Devolve (feitas, pede_claude): o que não deu pra fazer sozinho
    (vídeo que não baixou, texto de legenda com outro número de palavras) vira pedido pro Claude, em português claro."""
    novos = [m for m in _ultimas(rascunho) if m.get("tipo") == "momento_novo" and (m.get("link") or m.get("arquivo"))]
    if novos or any(m.get("tipo") == "momento_novo" for m in rascunho):   # o espaço novo vem depois de tudo (2026-11-23)
        f1, p1 = aplicar(P, [m for m in rascunho if m.get("tipo") != "momento_novo"])
        f2, p2 = _momentos_novos(P, novos)
        return f1 + f2, p1 + p2
    if not P.S.get("layouts"):
        return _aplicar_simples(P, rascunho)
    E = P.edicao()
    LAY = _layouts(P.S)
    MJ = _j(P.path("midias.json"), {}) or {}
    MJ0 = json.loads(json.dumps(MJ))   # como estava: ao gravar, só o que o Ajuste fino mudou entra (2026-11-21)
    lug = {L["id"]: L for L in MJ.get("lugares") or []}
    esc_antes = {k: L.get("escolha") for k, L in lug.items()} if P.S.get("modo") == "narrado" else {}
    W = _j(P.path("transcricao", "aroll.words.json"), []) or []
    feitas, pede = 0, []
    fmt = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    img_dir = P.path("composicao", "assets", "img")
    os.makedirs(img_dir, exist_ok=True)
    for m in _ultimas(rascunho):
        tp = m["tipo"]
        if P.S.get("modo") == "narrado" and tp == "mov_foto":    # o motor do Narrado ainda não move a foto (2026-11-26)
            pede.append("o movimento da foto (zoom in ou zoom out leve) ainda não existe no estilo Narrado")
            continue
        if P.S.get("modo") == "narrado" and tp in ("jeito", "caixa"):
            # narrado: o jeito e o lugar arrastado ficam no LUGAR da aba Mídias (o narrado.py leva pro trecho a cada montagem)
            t = E["trechos"][m["i"]] if 0 <= m.get("i", -1) < len(E["trechos"]) else {}
            L = lug.get(t.get("lugar")) or lug.get(t.get("assunto"))
            if not L:
                continue
            if tp == "jeito":
                if m["layout"] == "L01":
                    L.pop("estilo_escolhido", None)
                else:
                    L["estilo_escolhido"] = m["layout"]
                L.pop("caixa_dela", None)
            elif m.get("caixa"):
                L["caixa_dela"] = [round(max(-20, min(120, v)), 2) for v in m["caixa"]]
            else:
                L.pop("caixa_dela", None)
            feitas += 1
            continue
        if tp in ("midia", "jeito", "inteira", "midia_sua", "som_midia", "mov_foto"):
            t = E["trechos"][m["i"]]
            if tp == "midia_sua":
                if not os.path.exists(P.path("composicao", "assets", m["arquivo"])):
                    pede.append(f"{fmt(t['de'])}: o arquivo que você mandou não está mais na pasta do vídeo")
                    continue
                phs = LAY.get(t["layout"], {}).get("placeholders") or []
                if phs:
                    ph = phs[0]
                    src = (t.get("midias") or {}).get(ph)
                    src = dict(src) if isinstance(src, dict) else {}
                    src.update({"arquivo": m["arquivo"]}); src.pop("inicio", None); src.pop("lugar", None)
                    if m.get("link"):
                        src["link"] = m["link"]       # de onde veio (o painel mostra qual é: _midia_de_agora)
                    t["midias"] = {ph: src}
                else:                                        # layout sem imagem (tela preta, só ela falando): guarda pra quando trocar o jeito
                    t["_midias_antes"] = {"midia": dict({"arquivo": m["arquivo"]}, **({"link": m["link"]} if m.get("link") else {}))}
                feitas += 1
                continue
            if tp == "midia":
                L = _trazer_opcao(lug, m, lug.get(m.get("lugar")))     # de outro momento: vira opção deste (2026-11-23)
                m["opcao"] = _opcao_por_link(L, m)     # pelo link: o número na lista pode ter mudado (2026-11-21)
                o = (L.get("opcoes") or [])[m["opcao"]] if L and 0 <= m["opcao"] < len(L.get("opcoes") or []) else None
                if not o:
                    continue
                _err = _trecho_dela(P, L, o, m, t["ate"] - t["de"])     # o trecho que ela escolheu no player (2026-11-23)
                if _err:
                    pede.append(f"{fmt(t['de'])}: o trecho de \"{o.get('titulo', '')}\" não baixou sozinho ({_err})")
                    continue
                f = _arquivo_local(P, o)
                ext = os.path.splitext(f)[1] if f else (".mp4" if o.get("tipo") == "video" else ".jpg")
                nome = os.path.basename(o.get("arquivo") or "") or f"{L['id']}_op{m['opcao']}{ext}"
                dest = os.path.join(img_dir, nome)
                if f and os.path.abspath(f) != os.path.abspath(dest):
                    shutil.copy2(f, dest)
                # a escolhida também fica em insercoes/<bruto>/ (de onde nada é apagado): o restaurar.py acha ela igualzinha
                _ins = os.path.join(RAIZ, "insercoes", os.path.splitext(P.p.get("bruto", ""))[0])
                if os.path.exists(dest) and os.path.isdir(_ins) and not os.path.exists(os.path.join(_ins, nome)):
                    shutil.copy2(dest, os.path.join(_ins, nome))
                    import armazem; armazem.enviar_fundo_processo(f"insercoes/{os.path.basename(_ins)}/{nome}")
                elif not f and not _baixar(P, o, dest):
                    pede.append(f"{fmt(t['de'])}: o vídeo \"{o.get('titulo', '')}\" não baixou sozinho ({o.get('link', '')})")
                    continue
                o["arquivo"] = nome
                L["escolha"] = m["opcao"]
                if L.get("escolhas"):   # várias escolhidas: a trocada vira a 1ª, as outras continuam
                    L["escolhas"] = [m["opcao"]] + [x for x in L["escolhas"][1:] if x != m["opcao"]]
                if not t.get("midias"):
                    ph = (LAY.get(t["layout"], {}).get("placeholders") or [None])[0]
                    if not ph:                               # momento sem imagem (tela preta, só ela falando): guarda pro jeito novo
                        src = {"arquivo": "img/" + nome, "lugar": L["id"]}
                        if o.get("inicio"):
                            src["inicio"] = o["inicio"]
                        t["_midias_antes"] = {"midia": src}
                        feitas += 1
                        continue
                    t["midias"] = {ph: {}}
                ph = next(iter(t["midias"]))
                src = t["midias"][ph]
                src = dict(src) if isinstance(src, dict) else {}
                src.update({"arquivo": "img/" + nome, "lugar": L["id"]})
                src.pop("inicio", None)
                if o.get("inicio"):
                    src["inicio"] = o["inicio"]
                t["midias"][ph] = src
            elif tp == "jeito":
                novo = m["layout"]
                if novo not in LAY:
                    continue
                antigas = list((t.get("midias") or {}).values())
                t["layout"] = novo
                phs = LAY[novo].get("placeholders") or []
                if novo in ("B1", "B2", "B3", "B4") or not phs:
                    if antigas:
                        t["_midias_antes"] = t.get("midias")
                    t.pop("midias", None)
                else:
                    antigas = antigas or list((t.get("_midias_antes") or {}).values())
                    t["midias"] = {ph: src for ph, src in zip(phs, antigas)} if antigas else {}
                    if not t["midias"]:
                        pede.append(f"{fmt(t['de'])}: \"{LAY[novo].get('nome_simples', novo)}\" precisa de uma imagem — escolha uma opção")
                L = _lugar_do_trecho(MJ.get("lugares") or [], t)
                if L:
                    L["estilo_escolhido"] = novo
                    L["layout"] = LAY[novo].get("nome_simples") or novo
            elif tp == "mov_foto":      # a foto cresce ou diminui de leve (2026-11-26; montar_layouts lê "mov")
                for ph, src in list((t.get("midias") or {}).items())[:1]:
                    src = dict(src) if isinstance(src, dict) else {"arquivo": src}
                    if m.get("valor") in ("in", "out"):
                        src["mov"] = m["valor"]
                    else:
                        src.pop("mov", None)
                    t["midias"][ph] = src
            elif tp == "som_midia":     # o vídeo com o som dele (a 1ª mídia do trecho; som.py mistura)
                for ph, src in list((t.get("midias") or {}).items())[:1]:
                    src = dict(src) if isinstance(src, dict) else {"arquivo": src}
                    if m.get("valor"):
                        src["som"] = True
                    else:
                        src.pop("som", None)
                    t["midias"][ph] = src
                L = _lugar_do_trecho(MJ.get("lugares") or [], t)
                if L:
                    L["som_video"] = bool(m.get("valor"))
            else:
                for ph, src in list((t.get("midias") or {}).items()):
                    src = dict(src) if isinstance(src, dict) else {"arquivo": src}
                    if m.get("valor"):
                        src["ajuste"] = "conter"
                    else:
                        src.pop("ajuste", None)
                    t["midias"][ph] = src
            feitas += 1
        elif tp == "legenda":
            leg = E["legendas"][m["n"]]
            novo = m["texto"].strip()
            n_fala = leg[2] - leg[1] + 1
            if len(re.sub(r"\|\d", "", novo).replace(" / ", " ").replace("_", " ").split()) != n_fala:
                pede.append(f"legenda \"{leg[0]}\": o texto novo \"{novo}\" tem outro número de palavras que a fala ({n_fala})")
                continue
            leg[0] = novo
            feitas += 1
        elif tp == "grande":
            leg = E["legendas"][m["n"]]
            ws = re.sub(r"\|\d", "", leg[0]).replace(" / ", " ").replace("_", " ").split()
            k = m.get("palavra")
            leg[0] = " ".join(w + ("|2" if j == k else "") for j, w in enumerate(ws)) if k is not None else " ".join(ws)
            if k is not None and k > 0:     # as palavras de antes da grande ficam médias, como no padrão
                partes = leg[0].split()
                partes[k - 1] = partes[k - 1] + "|1"
                leg[0] = " ".join(partes)
            feitas += 1
        elif tp == "negativo":
            neg = set(E.get("legendas_negativo") or [])
            (neg.add if m.get("valor") else neg.discard)(m["n"])
            E["legendas_negativo"] = sorted(neg)
            feitas += 1
        elif tp == "zoom":
            fz = [f for f in E.get("zooms_forcados", []) if not (f["de"] < m["ate"] - 0.01 and f["ate"] > m["de"] + 0.01)]
            fz.append({"de": m["de"], "ate": m["ate"], "corte": m.get("corte", "sem"), "animado": m.get("animado", "sem")})
            E["zooms_forcados"] = sorted(fz, key=lambda f: f["de"])
            feitas += 1
        elif tp in ("sons", "som_mover", "som_tirar", "musica"):
            _som_no_edicao(E, m)
            feitas += 1
        elif tp == "titulo":
            if (m.get("texto") or "").strip():
                g = E.get("gancho") or {"de": 0.0, "ate": 4.0}
                g["texto"] = m["texto"].strip()
                E["gancho"] = g
            else:
                E.pop("gancho", None)
            feitas += 1
        elif tp == "tempo":
            E["trechos"] = tempo_trecho(E["trechos"], m["i"], m["de"], m["ate"])
            feitas += 1
        elif tp == "legenda_tempo":
            legenda_tempo(E, m)
            feitas += 1
        elif tp == "titulo_tempo":
            if E.get("gancho"):
                E["gancho"]["ate"] = round(max(E["gancho"]["de"] + 0.8, m["ate"]), 3)
                feitas += 1
        elif tp == "caixa":
            t = E["trechos"][m["i"]]
            if _anim_bloco(t.get("animacao")):      # animação: o bloco inteiro (Amanda, 2026-11-17)
                if m.get("caixa"):
                    t["caixa_anim"] = [round(max(-20, min(120, v)), 2) for v in m["caixa"]]
                else:
                    t.pop("caixa_anim", None)
                feitas += 1
                continue
            if not t.get("midias"):
                continue
            ph = next(iter(t["midias"]))
            src = t["midias"][ph]
            src = dict(src) if isinstance(src, dict) else {"arquivo": src}
            if m.get("caixa"):
                src["caixa"] = [round(max(-20, min(120, v)), 2) for v in m["caixa"]]
            else:
                src.pop("caixa", None)
            t["midias"][ph] = src
            feitas += 1
    if P.S.get("modo") == "narrado":
        # padrão narrado: o narrado.py refaz as trocas a cada montagem, então a imagem que ela trocou num quadro vira
        # midias_fixas (só aquele quadro) e a ordem do lugar não muda (alex-cooper-video, 2026-11-16)
        fx = dict(E.get("midias_fixas") or {})
        for m in _ultimas(rascunho):
            if m["tipo"] in ("midia", "midia_sua"):
                t = E["trechos"][m["i"]]
                v = next(iter((t.get("midias") or {}).values()), None)
                a = v.get("arquivo") if isinstance(v, dict) else v
                if a:
                    fx[f'{t["de"]:.2f}'] = a
        E["midias_fixas"] = fx
        for lid, esc in esc_antes.items():
            lug[lid]["escolha"] = esc
    # legenda apagada (lixeira/Delete, 2026-11-23): por último, depois das outras mudanças de legenda (usam o número de antes)
    _tir = {m.get("n") for m in _ultimas(rascunho) if m["tipo"] == "legenda_tirar"}
    _jun = _unir_legendas(E, {m.get("n") for m in _ultimas(rascunho) if m["tipo"] == "legenda_unir"}, _tir)
    feitas += _tirar_legendas(E, _tir | set(_jun))
    # lasca (2026-11-25: "entre essas 2 partes aparece um glitch muito rapido de alguma configuracao antiga [...] é um
    # absurdo!"): pedaço do plano com menos de 0,25 s (ali, 0,03 s de "só você falando" entre a Tela verde e a Tela
    # dividida: um quadro do vídeo cru) some no vizinho de antes, como no tirar e no mover
    if E.get("trechos"):
        from cortar_video import juntar_lascas
        E["trechos"] = juntar_lascas(sorted(E["trechos"], key=lambda t: t["de"]))
    _grava(P.path("edicao.json"), E)
    if MJ:   # baixar um vídeo leva minutos: o que ela fez na aba Mídias enquanto isso fica
        import midias_arquivo
        midias_arquivo.salvar_juntando(P.path("midias.json"), MJ0, MJ)
    return feitas, pede


def _som_no_edicao(E, m):
    """sons, som arrastado e música do rascunho no edicao.json (todo padrão): efeitos_forcados e musica."""
    tp = m["tipo"]
    if tp == "sons":
        ef = E.get("efeitos_forcados") or {"tirar": [], "por": []}
        dentro = lambda t: m["de"] - 0.01 <= t < m["ate"] - 0.01
        ef["por"] = [p for p in ef.get("por", []) if not dentro(p["t"])]
        ef["tirar"] = [x for x in ef.get("tirar", []) if not (x["de"] < m["ate"] - 0.01 and x["ate"] > m["de"] + 0.01)]
        ef["tirar"].append({"de": m["de"], "ate": m["ate"]})
        for som in m.get("sons") or []:       # cada som no tempo dele (2026-11-25); o nome sozinho (rascunho antigo) no começo do corte
            if isinstance(som, dict):
                ef["por"].append({"t": round(float(som.get("t", m["de"])), 3), "som": som["som"]})
            else:
                ef["por"].append({"t": m["de"], "som": som})
        E["efeitos_forcados"] = ef
        if m.get("sons"):
            E["efeitos_sonoros"] = True
    elif tp == "som_mover":
        ef = E.get("efeitos_forcados") or {"tirar": [], "por": []}
        ef.setdefault("tirar", []).append({"de": round(m["t0"] - 0.06, 3), "ate": round(m["t0"] + 0.06, 3)})
        ef["por"] = [p for p in ef.get("por", []) if abs(p["t"] - m["t0"]) > 0.05]
        ef["por"].append({"t": round(m["t"], 3), "som": m["som"]})
        E["efeitos_forcados"] = ef
    elif tp == "som_tirar":     # apagar um som (lixeira/Delete, 2026-11-23): a mesma janela do som arrastado, sem pôr outro
        ef = E.get("efeitos_forcados") or {"tirar": [], "por": []}
        ef.setdefault("tirar", []).append({"de": round(m["t0"] - 0.06, 3), "ate": round(m["t0"] + 0.06, 3)})
        ef["por"] = [p for p in ef.get("por", []) if abs(p["t"] - m["t0"]) > 0.05]
        E["efeitos_forcados"] = ef
    elif tp == "musica":
        if m.get("arquivo"):
            E["musica"] = dict(E.get("musica") or {}, arquivo=m["arquivo"], confirmada=True)
        else:
            E.pop("musica", None)


def _aplicar_simples(P, rascunho):
    """o Salvar e refazer nos padrões sem layouts: troca a foto do card, o texto da legenda, o zoom do corte e o título.
    Sons, música e zoom animado (2026-11-17) também. O que ainda não sai sozinho (jeito de mostrar, arrastar a imagem,
    palavra grande) vira pedido pro Claude."""
    E = P.edicao()
    MJ = _j(P.path("midias.json"), {}) or {}
    MJ0 = json.loads(json.dumps(MJ))   # como estava: ao gravar, só o que o Ajuste fino mudou entra (2026-11-21)
    lug = {L["id"]: L for L in MJ.get("lugares") or []}
    TR = _trechos_simples(P, E, MJ.get("lugares") or [])
    W = _j(P.path("transcricao", "aroll.words.json"), []) or []
    feitas, pede = 0, []
    fmt = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    img_dir = P.path("composicao", "assets", "img")
    os.makedirs(img_dir, exist_ok=True)
    E.setdefault("cards", [])
    LAYT = _layouts_todos(P.S)

    def card_de(t, criar=False):
        """o cartão do trecho; num momento só falando, criar=True cria um (mídia nova ali: Amanda, 2026-11-17)."""
        if t.get("card") is not None:
            return E["cards"][t["card"]]
        if not criar:
            return None
        c = {"de": t["de"], "ate": t["ate"], "tipo": "card"}
        E["cards"].append(c)
        t["card"] = len(E["cards"]) - 1
        return c

    for m in _ultimas(rascunho):
        tp = m["tipo"]
        if tp == "som_midia":           # o vídeo do cartão com o som dele (2026-11-18)
            t = TR[m["i"]] if 0 <= m.get("i", -1) < len(TR) else None
            c = card_de(t) if t else None
            if c:
                if m.get("valor"):
                    c["som"] = True
                else:
                    c.pop("som", None)
                L = _lugar_do_trecho(MJ.get("lugares") or [], t)
                if L:
                    L["som_video"] = bool(m.get("valor"))
                feitas += 1
            continue
        if tp == "mov_foto":                # a foto do cartão cresce ou diminui de leve (2026-11-26)
            t = TR[m["i"]] if 0 <= m.get("i", -1) < len(TR) else None
            c = card_de(t) if t else None
            if c:
                if m.get("valor") in ("in", "out"):
                    c["mov"] = m["valor"]
                else:
                    c.pop("mov", None)
                feitas += 1
            continue
        if tp in ("jeito", "inteira", "caixa", "tempo"):
            t = TR[m["i"]] if 0 <= m.get("i", -1) < len(TR) else None
            if not t:
                continue
            c = card_de(t)
            if tp == "jeito":
                if m["layout"] not in LAYT and m["layout"] != "B1":
                    continue
                if not c or not c.get("arquivo"):
                    if m["layout"] != "B1":
                        pede.append(f"{fmt(t['de'])}: \"{(LAYT.get(m['layout']) or {}).get('nome_simples', m['layout'])}\" precisa de uma imagem — escolha uma opção ou mande a sua")
                    continue
                c["jeito"] = None if m["layout"] == "CARD" else m["layout"]
                if not c["jeito"]:
                    c.pop("jeito")
                if m["layout"] in ("B1", "L01", "L08", "L09G", "L15G", "L12", "LTM", "LTD"):
                    c.pop("caixa", None)            # jeito sem lugar livre: o lugar arrastado não vale mais
                L = _lugar_do_trecho(MJ.get("lugares") or [], t)
                if L and m["layout"] != "B1":
                    L["estilo_escolhido"] = m["layout"]
            elif not c:
                continue
            elif tp == "inteira":
                if m.get("valor"):
                    c["ajuste"] = "conter"
                else:
                    c.pop("ajuste", None)
            elif tp == "caixa":
                k_ = "caixa_anim" if _anim_bloco(c.get("animacao")) else "caixa"   # animação: o bloco inteiro
                if m.get("caixa"):
                    c[k_] = [round(max(-20, min(120, v)), 2) for v in m["caixa"]]
                else:
                    c.pop(k_, None)
            elif tp == "tempo":
                # puxar as pontas do bloco: o cartão muda de tempo, sem passar por cima de outro cartão (mínimo 0,4 s)
                outros = [x for x in E["cards"] if x is not c and isinstance(x, dict)]
                lo = max([x["ate"] for x in outros if x["ate"] <= c["de"] + 0.01] or [0.0])
                hi = min([x["de"] for x in outros if x["de"] >= c["ate"] - 0.01] or [E.get("duracao") or c["ate"]])
                a, b = round(m["de"], 3), round(m["ate"], 3)
                a, b = max(lo, min(a, b - 0.4)), min(hi, max(b, a + 0.4))
                c["de"], c["ate"] = a, b
            feitas += 1
            continue
        if tp in ("midia", "midia_sua"):
            t = TR[m["i"]] if 0 <= m.get("i", -1) < len(TR) else None
            if not t:
                continue
            c = card_de(t, criar=True)
            if tp == "midia_sua":
                if not os.path.exists(P.path("composicao", "assets", m["arquivo"])):
                    pede.append(f"{fmt(t['de'])}: o arquivo que você mandou não está mais na pasta do vídeo")
                    continue
                c["arquivo"] = m["arquivo"]
            else:
                L = _trazer_opcao(lug, m, lug.get(m.get("lugar")))     # de outro momento: vira opção deste (2026-11-23)
                m["opcao"] = _opcao_por_link(L, m)     # pelo link: o número na lista pode ter mudado (2026-11-21)
                o = (L.get("opcoes") or [])[m["opcao"]] if L and 0 <= m["opcao"] < len(L.get("opcoes") or []) else None
                if not o:
                    continue
                _err = _trecho_dela(P, L, o, m, t["ate"] - t["de"])     # o trecho que ela escolheu no player (2026-11-23)
                if _err:
                    pede.append(f"{fmt(t['de'])}: o trecho de \"{o.get('titulo', '')}\" não baixou sozinho ({_err})")
                    continue
                f = _arquivo_local(P, o)
                ext = os.path.splitext(f)[1] if f else (".mp4" if o.get("tipo") == "video" else ".jpg")
                nome = os.path.basename(o.get("arquivo") or "") or f"{L['id']}_op{m['opcao']}{ext}"
                dest = os.path.join(img_dir, nome)
                if f and os.path.abspath(f) != os.path.abspath(dest):
                    shutil.copy2(f, dest)
                elif not f and not _baixar(P, o, dest):
                    pede.append(f"{fmt(t['de'])}: o vídeo \"{o.get('titulo', '')}\" não baixou sozinho ({o.get('link', '')})")
                    continue
                _ins = os.path.join(RAIZ, "insercoes", os.path.splitext(P.p.get("bruto", ""))[0])
                if os.path.isdir(_ins) and not os.path.exists(os.path.join(_ins, nome)):
                    shutil.copy2(dest, os.path.join(_ins, nome))
                    import armazem; armazem.enviar_fundo_processo(f"insercoes/{os.path.basename(_ins)}/{nome}")
                o["arquivo"] = nome
                L["escolha"] = m["opcao"]
                if L.get("escolhas"):   # várias escolhidas: a trocada vira a 1ª, as outras continuam
                    L["escolhas"] = [m["opcao"]] + [x for x in L["escolhas"][1:] if x != m["opcao"]]
                c["arquivo"] = "img/" + nome
            feitas += 1
        elif tp == "legenda":
            leg = E["legendas"][m["n"]]
            novo = m["texto"].strip()
            n_fala = leg[2] - leg[1] + 1
            if len(novo.split()) != n_fala:
                pede.append(f"legenda \"{leg[0]}\": o texto novo \"{novo}\" tem outro número de palavras que a fala ({n_fala})")
                continue
            leg[0] = novo
            feitas += 1
        elif tp == "zoom":
            # zoom escolhido (Amanda, 2026-11-17: todo padrão tem sem/médio/forte/do padrão e o animado): vira
            # zooms_forcados, como nos layouts — o gerar.py aplica só naquele corte
            fz = [f for f in E.get("zooms_forcados", []) if not (f["de"] < m["ate"] - 0.01 and f["ate"] > m["de"] + 0.01)]
            fz.append({"de": m["de"], "ate": m["ate"], "corte": m.get("corte", "sem"), "animado": m.get("animado", "sem")})
            E["zooms_forcados"] = sorted(fz, key=lambda f: f["de"])
            feitas += 1
        elif tp in ("sons", "som_mover", "som_tirar", "musica"):     # som em todo padrão (2026-11-17): a mesma regra dos layouts
            _som_no_edicao(E, m)
            feitas += 1
        elif tp == "titulo":
            if (m.get("texto") or "").strip():
                T = E.get("titulo") or {"de": 0.0, "ate": 4.0}
                T["linhas"] = [m["texto"].strip()]
                E["titulo"] = T
            else:
                E.pop("titulo", None)
            feitas += 1
        elif tp == "legenda_tempo":
            legenda_tempo(E, m)
            feitas += 1
        elif tp == "titulo_tempo":
            if E.get("titulo"):
                E["titulo"]["ate"] = round(max(E["titulo"]["de"] + 0.8, m["ate"]), 3)
                feitas += 1
        elif tp == "folha" and isinstance(E.get("caderno"), dict):   # modo caderno (2026-12-02): o esquema e as marcas da folha
            fs = E["caderno"].get("folhas") or []
            n = m.get("n")
            if isinstance(n, int) and 0 <= n < len(fs):
                F = {k: v for k, v in fs[n].items() if k not in ("itens", "chaves")}    # o motor põe tudo no lugar de novo
                for k in ("esquema", "marcas", "de", "ate"):
                    if k in m:
                        F[k] = m[k]
                fs[n] = F
                feitas += 1
        else:
            quando = m.get("de", m.get("t", m.get("t0")))
            pede.append((f"{fmt(quando)}: " if isinstance(quando, (int, float)) else "") +
                        "essa mudança ainda não sai sozinha neste estilo — o Claude faz")
    E["cards"] = sorted([c for c in E["cards"] if isinstance(c, dict) and c.get("arquivo")], key=lambda c: c["de"])
    # legenda apagada (lixeira/Delete, 2026-11-23): por último, depois das outras mudanças de legenda (usam o número de antes)
    _tir = {m.get("n") for m in _ultimas(rascunho) if m["tipo"] == "legenda_tirar"}
    _jun = _unir_legendas(E, {m.get("n") for m in _ultimas(rascunho) if m["tipo"] == "legenda_unir"}, _tir)
    feitas += _tirar_legendas(E, _tir | set(_jun))
    _grava(P.path("edicao.json"), E)
    if MJ:   # baixar um vídeo leva minutos: o que ela fez na aba Mídias enquanto isso fica
        import midias_arquivo
        midias_arquivo.salvar_juntando(P.path("midias.json"), MJ0, MJ)
    return feitas, pede


# ------------------------------------------------------------------ versões e remontagem
def _guardar_versao(P, a, nome):
    pasta = P.path("versao", "ajuste")
    os.makedirs(pasta, exist_ok=True)
    n = (max([v["n"] for v in a["versoes"]] or [0])) + 1
    snap = {f: _j(P.path(f)) for f in SALVOS if os.path.exists(P.path(f))}
    _grava(os.path.join(pasta, f"v{n}.json"), snap)
    a["versoes"].append({"n": n, "quando": time.strftime("%d/%m %H:%M"), "nome": nome})
    return n


# QUANTO CADA PASSO LEVOU (Amanda, 2026-11-24: "15min só para incluir na frente de um dos momentos uma palavra que foi
# cortada?" → investigação → "Todos, em ordem"): o Salvar e refazer anota o tempo de cada passo (aplicar, tirar, mover,
# cada programa da montagem, a versão leve, a conferência) e guarda em painel.json → ajuste.tempos e em
# cache/ajuste_tempos.json. Só anota: nenhum resultado muda. Uma demora fica explicada pelo passo que a causou.
_TEMPOS = []


class _medir:
    def __init__(self, nome):
        self.nome = nome

    def __enter__(self):
        self.t0 = time.time()

    def __exit__(self, *a):
        s_ = round(time.time() - self.t0, 1)
        _TEMPOS.append({"passo": self.nome, "s": s_})
        print(f"⏱ {self.nome}: {s_:.0f} s", flush=True)


def _remontar(P):
    import restaurar    # depois da entrega, o vídeo cortado, o mapa do rosto e as imagens foram apagados: refaz antes
    with _medir("conferir o que falta (restaurar)"):
        falta = restaurar.restaurar(P.dir, avisar=lambda m: None)
    if falta:
        raise RuntimeError("; ".join(falta))
    from config import passos_montagem, precisa_momentos
    _Ea = P.edicao()
    from config import passos_cartoes
    _simples = passos_cartoes(P.S, _Ea, P.dir)
    for passo in (passos_montagem(P.S, _Ea) if (P.S.get("layouts") or P.S.get("modo") in ("narrado", "caderno")) else _simples):
        with _medir(passo):
            r = subprocess.run(PY + [os.path.join(AQUI, passo), P.dir], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"{passo}: {(r.stderr or r.stdout)[-400:]}")
    comp = P.path("composicao", "assets")
    _lv = os.path.join(comp, "aroll_comp_leve.mp4")
    if os.path.exists(os.path.join(comp, "aroll_comp.mp4")) and (not os.path.exists(_lv) or os.path.getmtime(_lv) < os.path.getmtime(os.path.join(comp, "aroll_comp.mp4"))):
        with _medir("vídeo leve da página"):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(comp, "aroll_comp.mp4"), "-vf", "scale=540:-2",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-g", "15", "-c:a", "aac", "-b:a", "96k",
                            "-movflags", "+faststart", os.path.join(comp, "aroll_comp_leve.mp4")], check=True)
    from conferir_video import conferir
    with _medir("conferência"):
        conferir(P.dir, corrigir=False)


# TEXTO NA HORA (Amanda, 2026-11-18: "o preview é pra ele ver como de fato vai ficar"). As mudanças de texto da linha do
# tempo (texto da legenda, palavra grande, negativo, pontas da legenda, título e até quando ele fica) aparecem no vídeo
# do Ajuste fino em poucos segundos, sem Salvar e refazer: uma CÓPIA do projeto (clone do APFS: instantâneo e sem gastar
# espaço; nos outros sistemas, cópia comum) em cache/_sombra recebe só essas mudanças e refaz só a camada de texto
# (gerar_layouts.py / gerar.py / gerar_narrado.py, o mesmo de sempre, ~3 s no C0290). Nada do projeto de verdade muda:
# nem versão, nem edicao.json. O servidor mostra a composição da cópia em /previa-texto/<slug>/index.html.
TEXTO_NA_HORA = ("legenda", "grande", "negativo", "titulo", "legenda_tempo", "titulo_tempo", "legenda_tirar", "legenda_unir")


def _clonar(orig, dest):
    if sys.platform == "darwin":
        r = subprocess.run(["cp", "-cR", orig, dest], capture_output=True)
        if r.returncode == 0:
            return
    if os.path.isdir(orig):
        shutil.copytree(orig, dest, symlinks=True)
    else:
        shutil.copy2(orig, dest)


def previa_texto(pj):
    """refaz a camada de texto numa cópia, com as mudanças de texto do rascunho. Devolve a chave do que foi feito
    (None = nenhuma mudança de texto: a cópia sai e a página volta pra composição de verdade)."""
    P = Projeto(pj)
    rasc = [m for m in _ajuste(P)["rascunho"] if m.get("tipo") in TEXTO_NA_HORA]
    sombra = P.path("cache", "_sombra")
    chave = hashlib.md5(json.dumps(rasc, sort_keys=True).encode()).hexdigest()[:12] if rasc else None
    if not rasc:
        shutil.rmtree(sombra, ignore_errors=True)
        return None
    if shutil.disk_usage(P.dir).free < 300 * 1024 * 1024:     # disco cheio: não arrisca; o texto entra no Salvar e refazer
        raise RuntimeError("o computador está sem espaço pra mostrar o texto novo agora")
    nova = sombra + ".parte"
    shutil.rmtree(nova, ignore_errors=True)
    os.makedirs(os.path.join(nova, "cache"))
    for e in os.listdir(P.dir):
        if e != "cache":
            _clonar(os.path.join(P.dir, e), os.path.join(nova, e))
    for e in os.listdir(P.path("cache")):
        if not e.startswith("_sombra"):
            _clonar(P.path("cache", e), os.path.join(nova, "cache", e))
    Q = Projeto(nova)
    aplicar(Q, rasc)
    # o MESMO gerador do Salvar e refazer (_remontar), pela mesma lista de passos de cada tipo de estilo (layouts,
    # cartões, narrado): o último passo "gerar…" é a camada de texto (2026-11-18: o narrado tem "layouts" e caía no errado)
    from config import passos_montagem, passos_cartoes
    _E = Q.edicao()
    _ps = passos_montagem(Q.S, _E) if (Q.S.get("layouts") or Q.S.get("modo") in ("narrado", "caderno")) else passos_cartoes(Q.S, _E, Q.dir)
    passo = next((x for x in reversed(_ps) if x.startswith("gerar")), "gerar.py")
    r = subprocess.run(PY + [os.path.join(AQUI, passo), nova], capture_output=True, text=True)
    if r.returncode:
        shutil.rmtree(nova, ignore_errors=True)
        raise RuntimeError(f"{passo}: {(r.stderr or r.stdout)[-300:]}")
    with open(os.path.join(nova, "chave_previa.txt"), "w", encoding="utf-8") as fh:
        fh.write(chave)
    velha = sombra + ".velha"
    shutil.rmtree(velha, ignore_errors=True)
    if os.path.exists(sombra):
        os.rename(sombra, velha)
    os.rename(nova, sombra)
    shutil.rmtree(velha, ignore_errors=True)
    return chave


# DESCARTAR NO MEIO (Amanda, 2026-11-22: "se o usuário clicar em 'descartar mudanças' após clicar em 'salvar e refazer'
# ... a renderizacao do novo vídeo será cancelada"): o pedido vira "descartando" (motor/pedidos.py); o trabalho confere
# entre um passo e outro (nunca no meio de um, pra não deixar nada pela metade), para e volta tudo como estava antes.
_PEDIDO = {"id": None, "antes": None}


class Descartado(Exception):
    pass


def _checar(P):
    if not _PEDIDO["id"]:
        return
    import pedidos
    if any(p["id"] == _PEDIDO["id"] and p["estado"] == "descartando" for p in pedidos.abertos(P.dir)):
        raise Descartado()


def _foto_antes(P):
    a = _ajuste(P)
    return {"snap": {f: _j(P.path(f)) for f in SALVOS if os.path.exists(P.path(f))},
            "n": max([v["n"] for v in a["versoes"]] or [0])}


def _por_snap(P, snap, volta_midias=True):
    """grava os arquivos de uma versão e, se os cortes ou a ordem dos pedaços mudaram, refaz o vídeo cortado."""
    cortes_antes = _j(P.path("cortes.json"))
    ordem_antes = (_j(P.path("projeto.json"), {}) or {}).get("ordem")
    insertos_antes = (_j(P.path("projeto.json"), {}) or {}).get("insertos")
    # tudo calculado antes de gravar o primeiro arquivo: um erro no meio nunca deixa um arquivo da versão e os outros de
    # agora (2026-11-22: o voltar quebrava na aba Mídias depois de já ter trocado o edicao.json)
    novos = {f: (_volta_midias(d, _j(P.path(f), {}) or {}) if f == "midias.json" and volta_midias else d)
             for f, d in snap.items() if d is not None}
    for f, d in novos.items():
        if f == "midias.json":   # voltar a versão volta as escolhas, mas o que veio depois fica (2026-11-21)
            import midias_arquivo
            midias_arquivo.gravar(P.path(f), d)
            continue
        _grava(P.path(f), d)
    ordem_volta = (snap.get("projeto.json") or {}).get("ordem")   # a versão tinha outra ordem dos pedaços (mover)
    ins_mudou = (snap.get("projeto.json") or {}).get("insertos") != insertos_antes    # a mídia que pausa o vídeo (2026-11-24)
    if (snap.get("cortes.json") is not None and snap["cortes.json"] != cortes_antes) or ordem_volta != ordem_antes or ins_mudou:
        # outros cortes (faixa Vídeo): refaz o vídeo cortado; o mapa do rosto e o recorte velhos saem e o restaurar.py
        # refaz antes de montar
        r = subprocess.run(PY + [os.path.join(AQUI, "cortes.py"), P.dir, os.path.join(RAIZ, "brutos", P.p.get("bruto", ""))],
                           capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("cortes.py: " + (r.stderr or r.stdout)[-400:])


def remontar(pj):
    """o Salvar e refazer parou NA MONTAGEM (estado erro) depois de as mudanças já estarem no vídeo: monta de novo sem
    aplicar nada (Amanda, 2026-11-26, vídeo da Irit: a limpeza de outra conversa apagou os pedaços no meio). Com a
    trava e o aviso na página, como o Salvar e refazer; nunca com outro trabalho rodando neste vídeo."""
    import painel, trava
    P = Projeto(pj)
    if trava.quem(P.dir):
        raise SystemExit(f"o computador está trabalhando neste vídeo ({trava.quem(P.dir)}): espere terminar")
    a = _ajuste(P)
    painel.trabalhando(P.dir, "ajuste", "terminando de refazer o vídeo com as suas mudanças",
                       a.get("previsto") or previsao([]))
    try:
        return _rodar(P, a, lambda: None)
    finally:
        painel.trabalhando(P.dir, "", "")


def final_velho(pj, final):
    """o vídeo final entregue ficou atrás do vídeo de agora: alguma versão do Ajuste fino (Salvar e refazer, Versão N, o
    preview refeito depois de um "Quero mexer") foi guardada depois dele. Vídeo final fora deste computador (o Drive das
    clientes) não conta: sem a data dele, nada é afirmado."""
    if not os.path.isfile(final):
        return False
    vs = __import__("glob").glob(os.path.join(pj, "versao", "ajuste", "v*.json"))
    return bool(vs) and max(os.path.getmtime(v) for v in vs) > os.path.getmtime(final)


def _desfazer_tudo(P):
    """ela descartou: os arquivos voltam a como estavam antes do Salvar e refazer, a versão nova sai e o vídeo é remontado."""
    antes = _PEDIDO["antes"] or {}
    P = Projeto(P.dir)
    _por_snap(P, antes.get("snap") or {}, volta_midias=False)
    b = _ajuste(P)
    for v in [v for v in b["versoes"] if v["n"] > antes.get("n", 0) and v.get("nome") != "como saiu do preview"]:
        try:
            os.remove(P.path("versao", "ajuste", f"v{v['n']}.json"))
        except OSError:
            pass
        b["versoes"].remove(v)
    b["ultimas_aplicadas"] = list(b.get("rascunho") or [])     # descartadas: uma página atrasada não traz de volta (2026-11-26)
    b.pop("aplicadas", None)       # a versão descartada some e o número dela pode voltar: nada dela engole uma mudança nova
    b["rascunho"], b["pede_claude"] = [], []
    shutil.rmtree(P.path("cache", "_sombra"), ignore_errors=True)
    _salva_ajuste(P, b)
    _remontar(Projeto(P.dir))


def _rodar(P, a, trabalho):
    a["estado"], a["erro"] = "refazendo", None
    a["desde"] = time.time()
    _TEMPOS.clear()
    _salva_ajuste(P, a)
    descartou = False
    try:
        import contextlib, trava    # o projeto do CapCut monta o mesmo vídeo: nunca os dois juntos (Amanda, 2026-11-12)
        # no descarte rápido quem segura a trava é o processo de fora (executar), até a cópia voltar pro lugar
        with (contextlib.nullcontext() if os.environ.get("VE_AJUSTE_PAI") else trava.segurar(P.dir, "ajuste")):
            try:
                _checar(P)
                trabalho()
                _checar(P)
                _remontar(P)
                _checar(P)
            except Descartado:
                _desfazer_tudo(P)
                descartou = True
        a = _ajuste(P)
        a["estado"] = "pronto"
        a["pronto_em"] = time.strftime("%d/%m %H:%M")
        if descartou:
            a["descartado_em"] = a["pronto_em"]
    except Exception as e:  # noqa: BLE001 — o erro aparece na página e pro Claude
        a = _ajuste(P)
        a["estado"], a["erro"] = "erro", str(e)[-500:]
    a["tempos"] = list(_TEMPOS) + [{"passo": "total", "s": round(time.time() - (a.get("desde") or time.time()), 1)}]
    try:
        json.dump(a["tempos"], open(P.path("cache", "ajuste_tempos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except OSError:
        pass
    _salva_ajuste(P, a)
    _PEDIDO["descartou"] = descartou
    return a["estado"] == "pronto"


def refazer(pj):
    P = Projeto(pj)
    a = _ajuste(P)
    if not a["versoes"]:                       # a primeira versão é a do preview aprovado/visto antes de qualquer ajuste
        _guardar_versao(P, a, "como saiu do preview")
    rasc = list(a["rascunho"])

    def trabalho():
        b = _ajuste(P)
        corta = [m for m in rasc if m.get("tipo") == "video_tirar"]
        move = [m for m in rasc if m.get("tipo") == "video_mover"]
        dup = [m for m in rasc if m.get("tipo") == "video_duplicar"]
        devolve = [m for m in rasc if m.get("tipo") == "video_devolver"]
        insm = [m for m in _ultimas(rasc) if m.get("tipo") == "inserto"]
        with _medir("aplicar as mudanças"):
            feitas, pede = aplicar(P, [m for m in rasc if m.get("tipo") not in ("video_tirar", "video_mover", "video_devolver", "inserto", "video_duplicar")])
        _checar(P)
        import cortar_video
        tirados = cortar_video.juntar([(m["de"], m["ate"]) for m in corta])
        if corta:          # por último: as outras mudanças estão no tempo do vídeo de agora
            with _medir("tirar trechos (vídeo cortado de novo)"):
                cortar_video.tirar(P, tirados)
            feitas += len(corta)
            _checar(P)
        # mudar a ordem (2026-11-18): depois do tirar, um por um; os tempos de cada um passam pelo que saiu e pelas
        # ordens de antes (ela marcou todos no vídeo de antes do Salvar e refazer)
        mapas = []
        for mv in move:
            de, ate, para = (cortar_video.remapear(mv[k], tirados) for k in ("de", "ate", "para"))
            for Mx in mapas:
                de, ate = Mx.maior(de, ate)
                para = Mx.t(para)
            if ate - de > 0.05:
                with _medir("mover um pedaço"):
                    mapas.append(cortar_video.mover(Projeto(pj), de, ate, para))     # o projeto lido de novo a cada um
                feitas += 1
                _checar(P)
        # duplicar (2026-12-01): depois do mover, um por um; os tempos de cada um passam pelo que saiu e pelo que mudou de lugar
        for dp in dup:
            de, ate = (cortar_video.remapear(dp[k], tirados) for k in ("de", "ate"))
            for Mx in mapas:
                de, ate = Mx.maior(de, ate)
            if ate - de > 0.05:
                with _medir("duplicar um pedaço"):
                    try:
                        mapas.append(cortar_video.duplicar(Projeto(pj), de, ate))
                        feitas += 1
                    except (RuntimeError, ValueError) as e:
                        pede.append(f"não deu pra duplicar o pedaço de {de:.1f} s a {ate:.1f} s: {e}")
                _checar(P)
        # devolver a palavra comida pelo corte (o Claude, pelo comentário dela): no mesmo Salvar, por último, com o ponto
        # levado pelo que saiu e pelo que mudou de lugar; o vídeo é montado uma vez só (Amanda, 2026-11-24)
        sp = (_j(P.path("timeline.json"), {}) or {}).get("speed") or 1.0
        fins = []   # os fins já devolvidos: o vídeo ficou s mais longo depois de cada um, e o começo devolvido no mesmo
        #             Salvar anda junto (2026-11-30, achado no Mac do cliente Thomaz: "nenhum corte termina logo antes de…")
        for lado in ("fim", "inicio"):
            pts = []
            for dv in [m for m in devolve if (m.get("lado") or "fim") == lado]:
                t = cortar_video.remapear(float(dv["t"]), tirados)
                for Mx in mapas:
                    t = Mx.t(t)
                if lado == "inicio":    # pela mesma conta do cortar_video.devolver: s/velocidade, do ponto do corte em diante
                    t = round(t + sum(s / sp for tf, s in fins if t > tf - 0.005), 3)
                pts.append((t, float(dv["s"])))
            if lado == "fim":
                fins = list(pts)
            if pts:
                with _medir("devolver o pedaço da palavra"):
                    (cortar_video.devolver if lado == "fim" else cortar_video.devolver_inicio)(Projeto(pj), pts)
                feitas += len(pts)
                _checar(P)
        if insm:    # "só a mídia": a duração nova ou a saída vai pro momento da aba Mídias, e o vídeo muda pela mesma conta
            import copy, midias_arquivo
            D0 = _j(P.path("midias.json"), {}) or {}
            D = copy.deepcopy(D0)
            for m in insm:
                D["lugares"] = [L for L in D.get("lugares") or [] if not (L.get("id") == m["id"] and not m.get("dur"))]
                for L in D["lugares"]:
                    if L.get("id") == m["id"]:
                        L["dur"] = m["dur"]
            midias_arquivo.salvar_juntando(P.path("midias.json"), D0, D)
            with _medir("mídia que pausa o vídeo"):
                cortar_video.inserir(Projeto(pj))
            feitas += len(insm)
            _checar(P)
        if (_j(P.path("projeto.json"), {}) or {}).get("entregas"):     # já entregue: o vídeo final precisa sair de novo
            pede.append("este vídeo já tinha sido entregue: o vídeo final precisa ser montado de novo com estas mudanças (sai como versão nova)")
        b["pede_claude"] = pede
        # o que ela mudou enquanto refazia fica: a lista lida AGORA, não a do começo do trabalho (2026-11-26)
        b["rascunho"] = [m for m in (_ajuste(P).get("rascunho") or []) if m not in rasc]
        # MUDANÇA JÁ SALVA NUNCA VOLTA (Amanda, 2026-11-26: "algumas coisas mudaram sem eu pedir"): uma página que ainda não
        # recarregou mandava a lista velha de volta, e a mudança caía noutro momento (os números dos momentos andam com os
        # cortes). O servidor tira desta lista o que vem de uma página atrasada (servidor.py → ajuste/rascunho)
        b["ultimas_aplicadas"] = rasc
        shutil.rmtree(P.path("cache", "_sombra"), ignore_errors=True)    # o texto já entrou no vídeo: a cópia do "texto na hora" sai
        # o que entrou NESTA versão (2026-11-26): a versão nasce antes da remontagem terminar; uma página que já viu o
        # número novo mas ainda tem a lista velha devolvia a mudança aplicada pra "Falta salvar" (rascunho_da_pagina)
        b["aplicadas"] = {"n": _guardar_versao(P, b, f"{feitas} mudança(s)"), "itens": rasc}
        _salva_ajuste(P, b)
    return _rodar(P, a, trabalho)


def _volta_midias(snap, atual):
    """a aba Mídias da versão (as escolhas e os jeitos daquele momento) + o que foi feito depois e não pode sumir: as
    opções novas (no fim da lista, as escolhas continuam apontando certo), os comentários dela e as respostas do Claude,
    e as miniaturas e prévias de agora."""
    import copy
    res = copy.deepcopy(snap)
    A = {l.get("id"): l for l in atual.get("lugares") or []}
    for l in res.get("lugares") or []:
        a = A.get(l.get("id"))
        if not a:
            continue
        tem = {o.get("link") for o in l.get("opcoes") or []}
        for o in a.get("opcoes") or []:
            if o.get("link") and o["link"] not in tem and not o.get("veio_de"):
                l.setdefault("opcoes", []).append(copy.deepcopy(o)); tem.add(o["link"])
        for k in ("nota", "nota_atendida", "nota_resposta", "nota_resposta_em", "quadro", "recorte", "recorte_cheio"):
            if k in a:
                l[k] = copy.deepcopy(a[k])
        th = {o.get("link"): o for o in a.get("opcoes") or []}
        for o in l.get("opcoes") or []:
            for k in ("thumb", "thumb_de", "print", "guardada"):
                if k in (th.get(o.get("link")) or {}):     # opção sem link (a foto dela): sem KeyError (2026-11-22)
                    o[k] = th[o.get("link")][k]
    return res


def voltar(pj, n):
    P = Projeto(pj)
    a = _ajuste(P)
    snap = _j(P.path("versao", "ajuste", f"v{n}.json"))
    if not snap:
        raise SystemExit(f"versão {n} não existe")

    def trabalho():
        b = _ajuste(P)
        _guardar_versao(P, b, f"antes de voltar pra versão {n}")
        _salva_ajuste(P, b)
        _checar(P)
        _por_snap(P, snap)
        b = _ajuste(P)
        b["ultimas_aplicadas"] = list(b.get("rascunho") or [])     # voltar descarta a lista: uma página atrasada não traz de volta
        b["rascunho"] = []
        _salva_ajuste(P, b)
    return _rodar(P, a, trabalho)


# MEXER NUMA ABA DE ANTES (Amanda, 2026-11-23: "se a pessoa mudar algo, o sistema terá que refazer todo o processo e
# gerar uma nova versão do vídeo - ou descartar as mudanças e substituir pelo que o usuário selecionou, caso ainda não
# tenha sido criado nenhuma versão"). Com o preview já feito, o clique em "Quero mexer em …" (página → servidor) guarda o
# vídeo de agora como versão ANTES de qualquer mudança (as mudanças dela e as do Claude vêm depois); o preview.py, no fim,
# guarda o vídeo novo como versão nova. Sem preview não existe versão: o storyboard novo só substitui o de antes.
ABA_NOME = {"escolhas": "Escolhas", "plano": "Escolhas", "midias": "Mídias", "storyboard": "Storyboard"}


def _tem_preview(P):
    return os.path.isfile(P.path("composicao", "preview.json")) or os.path.isfile(P.path("composicao", "preview.mp4"))


def versao_antes_de_mexer(pj, aba, etapa=None):
    """o vídeo de agora vira versão (só se ainda não for igual à última), e o próximo preview sai como versão nova.
    Devolve o número da versão de agora, ou None sem preview."""
    P = Projeto(pj)
    if aba in ABA_NOME:
        guardar_antes_de_mexer(P, aba, etapa)      # o "Desistir das mudanças" volta pra cá (2026-11-26)
    if not _tem_preview(P) or aba not in ABA_NOME:
        return None
    a = _ajuste(P)
    snap = {f: _j(P.path(f)) for f in SALVOS if os.path.exists(P.path(f))}
    ult = a["versoes"][-1] if a["versoes"] else None
    if not ult:
        n = _guardar_versao(P, a, "como saiu do preview")
    elif _j(P.path("versao", "ajuste", f"v{ult['n']}.json")) != snap:
        n = _guardar_versao(P, a, f"antes de mudar a aba {ABA_NOME[aba]}")
    else:
        n = ult["n"]
    a["versao_pendente"] = ABA_NOME[aba]
    _salva_ajuste(P, a)
    return n


def versao_depois_de_mexer(pj):
    """no fim do preview.py: o vídeo refeito por uma mudança numa aba de antes vira versão nova."""
    P = Projeto(pj)
    a = _ajuste(P)
    aba = a.pop("versao_pendente", None)
    if not aba:
        return None
    n = _guardar_versao(P, a, f"mudança na aba {aba}")
    _salva_ajuste(P, a)
    return n


# A LISTA QUE A PÁGINA MANDA (servidor.py → ajuste/rascunho). Página atrasada (base ≠ última versão): o que já entrou
# no vídeo (ultimas_aplicadas) não volta. MUDANÇA APLICADA NUNCA VOLTA PRA "FALTA SALVAR" (2026-11-26, revisão pedida pela
# Amanda: "soluções definitivas para os problemas identificados"; no IMG_1238 o Claude tirava à mão, umas 5 vezes, a troca
# de mídia que voltava depois do Salvar e refazer, e uma vez tirou uma mudança dela que ainda não estava no vídeo): a
# versão nasce antes de a remontagem terminar, e a página que grava nesse meio já tem o número novo e a lista velha. O que
# entrou na última versão (aplicadas, com o número dela) sai da lista enquanto essa versão for a última; voltar pra outra
# versão ou descartar cria outro número, então uma mudança refeita depois nunca é engolida.
def rascunho_da_pagina(a, r, base):
    """(lista que fica, a página precisa recarregar?)"""
    ult = max([v.get("n", 0) for v in a.get("versoes") or []] or [0])
    velha = base is not None and int(base or 0) != ult
    if velha:
        ja = a.get("ultimas_aplicadas") or []
        r = [x for x in r if x not in ja]
    ap = a.get("aplicadas") or {}
    if ap.get("n") == ult:
        antes = len(r)
        r = [x for x in r if x not in (ap.get("itens") or [])]
        velha = velha or len(r) != antes
    return r, velha


# DESISTIR DAS MUDANÇAS (Amanda, 2026-11-26: "se eu mudar as coisas na aba escolhas, vir o storyboard novo gerado e decidir
# nao avançar e voltar para a aba escolhas como ela estava antes, é possível abandonar esses ajustes e voltar ao estágio
# anterior com a tela de escolhas "travada"?" → "quero."). O 1º clique em "Quero mexer em …" guarda o vídeo inteiro como
# está (clone do APFS, como a cópia do Salvar e refazer) + o painel.json + a linha do vídeo na lista, em cache/_antes_mexer;
# os cliques seguintes (outra aba) mantêm essa cópia, a de antes de tudo. "Desistir das mudanças" (pedido confirmado no
# chat → ajuste.py <pj> desistir) põe tudo de volta: as Escolhas, as Mídias, o storyboard, o preview, as versões e a etapa
# em que o vídeo estava, com as abas de antes travadas de novo (painel.json → "desistiu" avisa a página). Os pedidos
# ficam os de agora. A cópia sai no desistir e na entrega nova (a limpeza do entregar.py tira cache/*).
MEXER = ("cache", "_antes_mexer")


def marca_mexer(pj):
    """{aba, quando} da cópia de antes de mexer, ou None (a página mostra o "Desistir das mudanças" só com ela)."""
    m = _j(os.path.join(pj, *MEXER, ".mexer.json"))
    return m if isinstance(m, dict) and m.get("aba") else None


# FORA DO MAC A CÓPIA VAI POR TRÁS (Amanda, 2026-11-26: "Sim, por trás"): no Mac o clone do APFS é instantâneo; no Windows
# e no Linux a cópia é inteira (o vídeo de novo no disco) e travava o clique em "Quero mexer". Lá os .json (as escolhas, o
# painel, a lista) são copiados na hora, o resto numa linha à parte do servidor; a marca .mexer.json só nasce no fim, então
# o "Desistir das mudanças" aparece quando a cópia termina (.mexer.parte.json guarda as abas liberadas enquanto isso).
_COPIANDO = set()


def guardar_antes_de_mexer(P, aba, etapa=None, por_tras=None):
    por_tras = sys.platform != "darwin" if por_tras is None else por_tras
    dest = P.path(*MEXER)
    parte = os.path.join(dest, ".mexer.parte.json")
    for marca_ in (os.path.join(dest, ".mexer.json"), parte if P.dir in _COPIANDO else None):
        m = _j(marca_) if marca_ else None
        if isinstance(m, dict) and m.get("aba"):     # outra aba liberada depois: a cópia continua a de antes de tudo
            if ABA_NOME[aba] not in m.setdefault("abas", [m["aba"]]):
                m["abas"].append(ABA_NOME[aba])
                _grava(marca_, m)
            return True
    shutil.rmtree(dest, ignore_errors=True)
    itens = list(_itens(P.dir))
    if shutil.disk_usage(P.dir).free < sum(_tamanho(P.path(i)) for i in itens) + 1e9:
        return False
    try:
        import registro
        linha = next((v for v in registro.carregar()["videos"] if v["slug"].lower() == os.path.basename(P.dir).lower()), None)
    except Exception:  # noqa: BLE001 — a lista de vídeos é só o resumo: sem ela o desistir continua valendo
        linha = None
    # etapa = onde o vídeo estava no clique (a janela do desistir diz pra onde ele volta); entregue = tinha vídeo final
    marca = {"aba": ABA_NOME[aba], "abas": [ABA_NOME[aba]], "quando": time.strftime("%d/%m %H:%M"), "etapa": etapa,
             "entregues": len((getattr(P, "p", None) or {}).get("entregas") or []), "registro": linha}
    leves = [i for i in itens if i.endswith(".json") and os.path.isfile(P.path(i))]
    pesados = [i for i in itens if i not in leves] if por_tras else []
    try:
        os.makedirs(os.path.join(dest, "cache"), exist_ok=True)
        for i in (leves if por_tras else itens):
            _copiar_igual(P.path(i), os.path.join(dest, i))
        if os.path.exists(P.path("painel.json")):
            _copiar_igual(P.path("painel.json"), os.path.join(dest, "painel.json"))
    except Exception:  # noqa: BLE001 — cópia pela metade não serve
        shutil.rmtree(dest, ignore_errors=True)
        return False
    if not por_tras:
        _grava(os.path.join(dest, ".mexer.json"), marca)
        return True
    _grava(parte, marca)
    _COPIANDO.add(P.dir)

    def resto():
        try:
            for i in pesados:
                if os.path.exists(P.path(i)):
                    _copiar_igual(P.path(i), os.path.join(dest, i))
            os.replace(parte, os.path.join(dest, ".mexer.json"))      # com as abas liberadas enquanto copiava
        except Exception:  # noqa: BLE001 — cópia pela metade não serve: sem o botão, nada se perde
            shutil.rmtree(dest, ignore_errors=True)
        finally:
            _COPIANDO.discard(P.dir)
    import threading
    threading.Thread(target=resto, daemon=True).start()
    return True


def desistir(pj):
    """tudo volta a como estava no 1º "Quero mexer": arquivos do vídeo, painel (menos os pedidos) e a linha da lista."""
    import json_seguro, trava
    P = Projeto(pj)
    m = marca_mexer(P.dir)
    if not m:
        raise SystemExit("não há cópia de antes de mexer neste vídeo: nada pra desistir")
    if trava.quem(P.dir):
        raise SystemExit(f"o computador está trabalhando neste vídeo ({trava.quem(P.dir)}): espere terminar")
    src = P.path(*MEXER)
    painel_antes = _j(os.path.join(src, "painel.json"), {}) or {}
    _por_copia_de_volta(P, MEXER)          # apaga a cópia no fim (também o painel.json e a marca que estavam nela)
    with json_seguro.editar(P.path("painel.json")) as d:
        fica = {k: d[k] for k in ("pedidos", "feitos") if k in d}
        d.clear()
        d.update(painel_antes)
        d.update(fica)
        d.pop("trabalhando", None)
        d["desistiu"] = int(time.time() * 1000)     # a página trava de novo as abas que ela tinha liberado
    if m.get("registro"):
        try:
            import registro
            r = registro.carregar()
            for i, v in enumerate(r["videos"]):
                if v["slug"].lower() == m["registro"]["slug"].lower():
                    r["videos"][i] = m["registro"]
            registro.salvar(r)
        except Exception as e:  # noqa: BLE001
            print("⚠ não consegui voltar a linha do vídeo na lista:", repr(e))
    return m


# DESCARTE RÁPIDO (Amanda, 2026-11-23: "4 minutos para o 'Descartar mudanças' no meio do salvar e refazer é muito. Pode
# parar no meio de um passo sim, o usuário vai perder a versão do vídeo"). Antes do trabalho, uma cópia do vídeo como está
# (clone do APFS: ~0,2 s e sem gastar espaço no começo; nos outros sistemas, cópia comum) em cache/_antes_ajuste; o
# trabalho roda num processo à parte; ela descartou → o processo inteiro (com a montagem e o que ele chamou) para na hora
# e a cópia volta pro lugar (~0,3 s, sem montar nada: no C0290 parado aos 6, 15 e 40 s, idêntico ao de antes). Fica fora
# da cópia o painel.json (os pedidos e as outras abas; o "ajuste" dele vai junto na marca .pedido.json), a trava e a
# cópia do texto na hora. Todas as abas ficam paradas enquanto isso (video.html), então nada que ela faz se perde. Sem
# espaço pra cópia: o jeito de antes (para no próximo ponto seguro e remonta como estava).
COPIA = ("cache", "_antes_ajuste")
_FORA_CACHE = ("_antes_ajuste", "_antes_mexer", "_sombra", "trabalhando.json")


def _itens(base):
    """o que entra na cópia: tudo do vídeo, menos o painel.json, as travas, os .tmp e, em cache/, a trava e as cópias."""
    for n in sorted(os.listdir(base)):
        if n.startswith(".") or n == "painel.json" or n.endswith((".tmp", ".trava")):
            continue
        if n == "cache" and os.path.isdir(os.path.join(base, n)):
            for c in sorted(os.listdir(os.path.join(base, n))):
                if not (c.startswith(".") or c.startswith(_FORA_CACHE) or c.endswith((".tmp", ".trava"))):
                    yield os.path.join("cache", c)
            continue
        yield n


def _tamanho(p):
    if os.path.isfile(p):
        return os.path.getsize(p)
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs
               if not os.path.islink(os.path.join(r, f)))


def _copiar_igual(orig, dest):
    """cópia com as mesmas datas (o CapCut e a montagem comparam datas: sem isso, o "vídeo mudou" apareceria à toa)."""
    if sys.platform == "darwin" and subprocess.run(["cp", "-cRp", orig, dest], capture_output=True).returncode == 0:
        return
    if os.path.isdir(orig) and not os.path.islink(orig):
        shutil.copytree(orig, dest, symlinks=True)
    else:
        shutil.copy2(orig, dest, follow_symlinks=False)


def _guardar_copia(P, pedido_id):
    """a cópia de antes do trabalho; False quando não dá (sem espaço): aí vale o jeito de antes."""
    dest = P.path(*COPIA)
    shutil.rmtree(dest, ignore_errors=True)
    itens = list(_itens(P.dir))
    # o clone só passa a gastar quando o trabalho reescreve um arquivo: no pior caso, o vídeo inteiro de novo
    if shutil.disk_usage(P.dir).free < sum(_tamanho(P.path(i)) for i in itens) + 1e9:
        return False
    try:
        os.makedirs(os.path.join(dest, "cache"), exist_ok=True)
        for i in itens:
            _copiar_igual(P.path(i), os.path.join(dest, i))
        _grava(os.path.join(dest, ".pedido.json"), {"id": pedido_id, "ajuste": _ajuste(P), "quando": time.time()})
        return True
    except Exception:  # noqa: BLE001 — cópia pela metade não serve: o jeito de antes
        shutil.rmtree(dest, ignore_errors=True)
        return False


def _por_copia_de_volta(P, copia=COPIA):
    """o vídeo volta a ser exatamente a cópia de antes (o que o trabalho mudou ou criou sai). Devolve a marca da cópia."""
    import trava
    src = P.path(*copia)
    marca = _j(os.path.join(src, ".pedido.json"), {}) or {}
    for i in list(_itens(P.dir)):
        p = P.path(i)
        if os.path.isdir(p) and not os.path.islink(p):
            shutil.rmtree(p)
        else:
            os.remove(p)
    for i in list(_itens(src)):
        os.replace(os.path.join(src, i), P.path(i))
    for d in (P.dir, P.path("cache")):    # sobra de uma gravação parada no meio (o .tmp de quem não está mais rodando)
        for f in os.listdir(d):
            m = re.search(r"\.(\d+)\.tmp$", f)
            if f.endswith(".tmp") and not (m and int(m.group(1)) != os.getpid() and trava.vivo(int(m.group(1)))):
                try:
                    os.remove(os.path.join(d, f))
                except OSError:
                    pass
    shutil.rmtree(src, ignore_errors=True)
    shutil.rmtree(P.path("cache", "_sombra"), ignore_errors=True)
    return marca


def _parar(f):
    """para o trabalho inteiro: o processo e tudo o que ele chamou (montagem, ffmpeg, HyperFrames)."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(f.pid)], capture_output=True)
    else:
        import signal
        for sinal in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(f.pid, sinal)
            except (ProcessLookupError, PermissionError):
                break
            for _ in range(30):
                f.poll()
                try:
                    os.killpg(f.pid, 0)
                except (ProcessLookupError, PermissionError):
                    break
                time.sleep(0.1)
            else:
                continue
            break
    f.wait()


def _descartando(P, pid):
    import pedidos
    return any(p["id"] == pid and p["estado"] == "descartando" for p in pedidos.abertos(P.dir))


def _depois_do_descarte(P, ajuste_antes=None, rascunho=False):
    """o painel do Ajuste fino como estava: sem a versão nova; o que ela tinha mudado sai (descartou), ou volta
    (rascunho=True: uma conversa que parou no meio, pra terminar o mesmo pedido)."""
    b = dict(ajuste_antes) if (rascunho and ajuste_antes) else _ajuste(P)
    b["versoes"] = [v for v in b.get("versoes") or [] if os.path.exists(P.path("versao", "ajuste", f"v{v['n']}.json"))]
    if not rascunho:
        b["rascunho"], b["pede_claude"] = [], []
        b["pronto_em"] = b["descartado_em"] = time.strftime("%d/%m %H:%M")
    b["estado"], b["erro"] = "pronto", None
    _salva_ajuste(P, b)


def _copia_que_sobrou(P, p):
    """cópia de um trabalho que parou no meio (conversa que parou, computador desligado): do mesmo pedido, o vídeo volta
    pra ela antes de seguir (descartar ou fazer de novo do começo); de outro, sai. "RODANDO" se o trabalho ainda roda."""
    import trava
    marca = _j(P.path(*COPIA, ".pedido.json"))
    if not os.path.isdir(P.path(*COPIA)):
        return None
    if trava.quem(P.dir) == "ajuste" or trava.vivo((marca or {}).get("filho")):
        return "RODANDO"
    if marca and marca.get("id") == p["id"]:
        _por_copia_de_volta(P)
        _depois_do_descarte(P, marca.get("ajuste"), rascunho=p["estado"] != "descartando")
        return "VOLTOU"
    shutil.rmtree(P.path(*COPIA), ignore_errors=True)
    return None


def executar(pj):
    """o pedido do Ajuste fino que ela confirmou no chat (Amanda, 2026-11-22: "quem manda o computador fazer é o claude").
    Faz o mesmo que a página fazia sozinha antes: o aviso na página, o refazer (ou voltar), e fecha o pedido. Imprime uma
    linha pro Claude contar no chat: PRONTO, DESCARTADO, ERRO, RODANDO ou SEM PEDIDO."""
    import pedidos, painel, trava
    P = Projeto(pj)
    ab = [p for p in pedidos.abertos(P.dir) if p["tipo"] in ("refazer", "voltar")]
    if not ab:
        print("SEM PEDIDO: nenhum Salvar e refazer nem Versão N esperando (ela não clicou, ou cancelou na página)")
        return 2
    p = ab[0]
    sobra = _copia_que_sobrou(P, p)
    if sobra == "RODANDO":
        print("RODANDO: esse Salvar e refazer ainda está rodando; espere ele terminar")
        return 2
    if p["estado"] == "descartando":
        if ((_painel(P).get("trabalhando") or {}).get("aba")) == "ajuste":    # o aviso de um trabalho que parou no meio
            painel.trabalhando(P.dir, "", "")
        a = _ajuste(P)
        if a.get("estado") == "refazendo":
            a["estado"], a["erro"] = "pronto", None
            _salva_ajuste(P, a)
        pedidos.atender(P.dir, p["id"], "descartado", "antes de começar" if not sobra else "depois de parar no meio")
        print("DESCARTADO: " + ("o vídeo voltou a como estava antes do Salvar e refazer" if sobra
                                else "ela descartou as mudanças antes de o trabalho começar; nada mudou no vídeo"))
        return 0
    if p["tipo"] == "refazer" and not _ajuste(P).get("rascunho"):
        # só comentários, e nenhum virou mudança no vídeo (uma pergunta, um elogio): nada a montar (2026-12-01)
        pedidos.atender(P.dir, p["id"], "atendido", "comentários respondidos, sem mudança no vídeo")
        print("NADA A REFAZER: os comentários não mudaram o vídeo; responder a ela no chat e dar os botões da etapa")
        return 0
    if p["estado"] == "esperando":
        pedidos.comecar(P.dir, p["id"])
    _PEDIDO.update(id=p["id"], antes=_foto_antes(P))
    a = _ajuste(P)
    tempo = a.get("previsto") or previsao(a.get("rascunho"), voltar=p["tipo"] == "voltar")
    painel.trabalhando(P.dir, "ajuste", "refazendo o vídeo com as suas mudanças" if p["tipo"] == "refazer"
                       else f"voltando o vídeo pra versão {p.get('n')}", tempo)
    descartou = False
    try:
        try:
            tr = trava.segurar(P.dir, "ajuste")
            tr.__enter__()
        except RuntimeError as e:      # o projeto do CapCut ou uma entrega rodando neste vídeo
            a = _ajuste(P)
            a["estado"], a["erro"] = "erro", str(e)
            _salva_ajuste(P, a)
            tr = None
        if tr is not None:
            try:
                # no Windows, o descarte de antes (Amanda, 2026-11-23, revisão pras clientes: lá não dá pra apagar um
                # arquivo que outro programa está usando, como o vídeo aberto na página; e nunca foi testado lá)
                rapido = os.name != "nt" and _guardar_copia(P, p["id"])
                a = _ajuste(P)
                a["descarte_rapido"] = rapido
                _salva_ajuste(P, a)
                if rapido:
                    kw = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt"
                          else {"start_new_session": True})
                    f = subprocess.Popen(PY + [os.path.abspath(__file__), P.dir, "_filho", p["tipo"], str(p.get("n") or "")],
                                         env=dict(os.environ, VE_AJUSTE_PAI="1"), stdin=subprocess.DEVNULL, **kw)
                    marca = _j(P.path(*COPIA, ".pedido.json"), {})
                    _grava(P.path(*COPIA, ".pedido.json"), dict(marca, filho=f.pid))
                    while f.poll() is None:
                        if _descartando(P, p["id"]):
                            _parar(f)
                            break
                        time.sleep(0.5)
                    descartou = _descartando(P, p["id"])      # clicou bem no fim: vale igual
                    if descartou:
                        _por_copia_de_volta(P)
                        _depois_do_descarte(P)
                    else:
                        shutil.rmtree(P.path(*COPIA), ignore_errors=True)
                else:      # sem espaço pra cópia: o jeito de antes, no mesmo processo
                    _PEDIDO["descartou"] = False
                    os.environ["VE_AJUSTE_PAI"] = "1"      # a trava já está com este processo
                    refazer(pj) if p["tipo"] == "refazer" else voltar(pj, int(p.get("n")))
                    descartou = bool(_PEDIDO.get("descartou"))
            finally:
                tr.__exit__(None, None, None)
    finally:
        painel.trabalhando(P.dir, "", "")
    a = _ajuste(Projeto(pj))
    if descartou:
        pedidos.atender(P.dir, p["id"], "descartado", "no meio do trabalho")
        print("DESCARTADO: ela descartou no meio; o vídeo voltou a como estava antes do Salvar e refazer")
        return 0
    if a.get("estado") == "pronto":
        pedidos.atender(P.dir, p["id"])
        v = (a.get("versoes") or [{}])[-1]
        pede = a.get("pede_claude") or []
        feito = (f"voltou pra versão {p.get('n')} (a de antes ficou guardada como versão {v.get('n')})" if p["tipo"] == "voltar"
                 else f"versão {v.get('n')} ({v.get('nome', '')})")
        print(f"PRONTO: {feito}" + (f"; o Claude precisa ver: {' | '.join(pede)}" if pede else ""))
        return 0
    pedidos.atender(P.dir, p["id"], "erro", a.get("erro") or "")
    print(f"ERRO: {a.get('erro')}")
    return 1


if __name__ == "__main__":
    pj, cmd = sys.argv[1], sys.argv[2]
    if cmd == "linha":
        print(json.dumps(linha(pj), ensure_ascii=False))
    elif cmd == "previa_texto":
        print(previa_texto(pj) or "")
    elif cmd == "executar":
        sys.exit(executar(pj))
    elif cmd == "devolver":     # ajuste.py <pj> devolver fim:<t>:<s> inicio:<t>:<s> …: entra no próximo Salvar e refazer
        import json_seguro
        # os pontos podem vir separados por espaço ou por linha, num argumento só (2026-11-30: o Claude do cliente mandou
        # tudo junto e o comando parava com "could not convert string to float")
        try:
            novos = [{"tipo": "video_devolver", "lado": x.split(":")[0], "t": float(x.split(":")[1]), "s": float(x.split(":")[2])}
                     for x in " ".join(sys.argv[3:]).split()]
        except (ValueError, IndexError):
            sys.exit("uso: devolver fim:<t>:<s> inicio:<t>:<s> … (cada ponto como lado:tempo:segundos)")
        if not novos or not all(n["lado"] in ("fim", "inicio") for n in novos):
            sys.exit("uso: devolver fim:<t>:<s> inicio:<t>:<s> … (lado = fim ou inicio)")
        with json_seguro.editar(Projeto(pj).path("painel.json")) as pn:
            aj = pn.setdefault("ajuste", {})
            aj["rascunho"] = (aj.get("rascunho") or []) + novos
        print(f"{len(novos)} devolução(ões) no rascunho: entram no próximo Salvar e refazer")
    elif cmd == "remontar":         # ajuste.py <pj> remontar: o Salvar e refazer parou na montagem (estado erro)
        ok = remontar(pj)
        print("PRONTO: vídeo remontado" if ok else f"ERRO: {_ajuste(Projeto(pj)).get('erro')}")
        sys.exit(0 if ok else 1)
    elif cmd == "desistir":         # ajuste.py <pj> desistir: o "Desistir das mudanças" da página, confirmado no chat
        m = desistir(pj)
        print(f"✅ voltou a como estava antes de mexer na aba {m['aba']} ({m['quando']})")
    elif cmd == "versao_antes":      # ajuste.py <pj> versao_antes <aba>: o "Quero mexer em …" da página
        print(versao_antes_de_mexer(pj, sys.argv[3]))
    elif cmd == "_filho":        # o trabalho do descarte rápido, num processo à parte (executar)
        sys.exit(0 if (refazer(pj) if sys.argv[3] == "refazer" else voltar(pj, int(sys.argv[4]))) else 1)
    elif cmd == "refazer":
        sys.exit(0 if refazer(pj) else 1)
    elif cmd == "voltar":
        sys.exit(0 if voltar(pj, int(sys.argv[3])) else 1)
    else:
        sys.exit(__doc__)
