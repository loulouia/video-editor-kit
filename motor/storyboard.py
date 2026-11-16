"""Storyboard: uma folha com um quadro por momento do video, ANTES da edicao completa (vale pra todo padrao).

Cada quadro e a composicao real do motor (gerar.py) naquele instante — video do A-roll com cortes, aceleracao e cor,
mais caixa/cartoes/titulo/legendas/palavras-chave nas posicoes do padrao — com, embaixo: tempo, fala exata,
tipo da insercao, origem da imagem e ALERTAS de regra (rosto coberto, limites de caracteres, caixa vazia...).

Pre-requisitos: composicao/assets/aroll.mp4 (motor/cortes.py), transcricao/aroll.words.json, edicao.json.
O recorte completo NAO e necessario: sem cache/rosto.json, usa o mapa rapido (rosto.py --rapido).

Uso: python motor/storyboard.py projetos/<video> [--folha]
     (só roda com o plano aprovado na aba Plano e as mídias enviadas na aba Mídias — senão para e avisa)
     (layout com recorte só se ela pediu no plano; aí o recorte precisa estar feito — sem isso o storyboard para e avisa)  -> aba Storyboard da página do vídeo (storyboard/momentos.json);
     --folha também gera storyboard/storyboard.jpg (+ _2, _3… — 12 momentos por folha)
"""
import html, json, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, HYPERFRAMES_VERSION

AQUI = os.path.dirname(os.path.abspath(__file__))
P = Projeto(sys.argv[1])
import legenda_divide as LD
LD.no_projeto(P)   # bloco simples nunca passa de legenda.palavras_max (Amanda, 2026-11-12)
E = P.edicao(); S = P.S; M = P.M

# trava (antes de apagar qualquer coisa): o storyboard só sai com o plano aprovado na aba Plano e as mídias enviadas
# na aba Mídias — frase no chat não substitui os botões da página (no direto ao resultado o plano.py aprova sozinho)
_pn = json.load(open(P.path("painel.json"), encoding="utf-8")) if os.path.exists(P.path("painel.json")) else {}
_pl = _pn.get("plano") or {}
if not _pl:
    sys.exit("PARADO: o plano ainda não está na aba Plano da página do vídeo. Pôr as perguntas com motor/plano.py "
             "e esperar ela clicar em \"Aprovar plano\".")
if not _pl.get("aprovado"):
    sys.exit("PARADO: o plano ainda não foi aprovado na aba Plano (botão \"Aprovar plano\").")
if str(_pl["aprovado"]).startswith("com comentários"):
    sys.exit("PARADO: ela mandou comentários no plano. Ler com motor/plano.py ler, ajustar, mandar o plano novo e "
             "esperar a aprovação.")
from painel import escolhas_valendo
_esc_padrao, _ = escolhas_valendo(_pl)
if _esc_padrao and _esc_padrao != P.p.get("padrao"):
    sys.exit(f"PARADO: ela escolheu o padrão {_esc_padrao} na aba Escolhas, mas o projeto está com {P.p.get('padrao')}. "
             f"Rodar motor/plano.py {sys.argv[1]} padrao (e refazer a velocidade/cortes que ele mandar) antes do storyboard.")
from painel import visual_do_plano
if any(v != (P.p.get(k) or None) for k, v in visual_do_plano(_pl).items()):
    sys.exit(f"PARADO: ela escolheu cores/fonte/movimento na aba Escolhas que ainda não estão no projeto. Rodar motor/plano.py {sys.argv[1]} visual.")
if os.path.exists(P.path("midias.json")):
    _md = json.load(open(P.path("midias.json"), encoding="utf-8"))
    if _md.get("lugares") and not _md.get("enviado"):
        sys.exit("PARADO: as mídias ainda não foram enviadas na aba Mídias (botão \"Enviar escolhas\").")

# "Jeito de mostrar" que ela escolheu embaixo da prévia de cada lugar na aba Mídias (midias.json -> lugares[i].estilo_escolhido,
# Amanda 2026-11-11): o Claude aplica no edicao.json antes (layout do trecho = o escolhido; mídia no lugar do layout novo;
# "B1" = o trecho fica só ela falando; tela verde = ela pediu o recorte). Se algum não estiver aplicado, para aqui.
if os.path.exists(P.path("midias.json")):
    _fe = []
    for L in json.load(open(P.path("midias.json"), encoding="utf-8")).get("lugares", []):
        _c = L.get("estilo_escolhido")
        if not _c or L.get("de") is None or L.get("oculto_por"):   # lugar juntado ao 1º do grupo: quem manda é o 1º
            continue
        _m = (L["de"] + L["ate"]) / 2
        _t = next((t for t in E.get("trechos", []) if t["de"] - 0.01 <= _m < t["ate"] + 0.01), {"layout": "B1"})
        if _t.get("layout") != _c:
            _nm = next((e.get("nome") for e in (L.get("estilos") or []) if e.get("codigo") == _c), _c)
            _fe.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: trocar o jeito de mostrar por \"{_nm}\" (layout {_c} no trecho do edicao.json)")
    if _fe:
        sys.exit("PARADO: ela escolheu outro jeito de mostrar na aba Mídias que ainda não foi aplicado:\n  " + "\n  ".join(_fe))

# "Outras opções" que ela escolheu (painel.json -> storyboard.trocas): o Claude aplica ANTES de refazer. Se alguma ainda
# não foi aplicada, para aqui (senão a escolha dela iria pro histórico sem ser feita). Confere: mídia = a opção dela é a
# escolhida no midias.json, tem "arquivo" e é a que está no trecho; layout = o trecho já tem o layout dela.
_tr = (_pn.get("storyboard") or {}).get("trocas") or {}
if _tr and os.path.exists(P.path("storyboard/momentos.json")):
    _antm = {str(m["n"]): m for m in json.load(open(P.path("storyboard/momentos.json"), encoding="utf-8"))["momentos"]}
    _mj = json.load(open(P.path("midias.json"), encoding="utf-8")) if os.path.exists(P.path("midias.json")) else {}
    _lug = {L["id"]: L for L in _mj.get("lugares", [])}
    _faltam = []
    for _n, _t in _tr.items():
        _m = _antm.get(str(_n))
        if not _m:
            continue
        _meio = (_m["de"] + _m["ate"]) / 2
        _tre = next((t for t in E.get("trechos", []) if t["de"] - 0.01 <= _meio < t["ate"] + 0.01), {})
        _arqs = {(v if isinstance(v, str) else (v or {}).get("arquivo")) for v in (_tre.get("midias") or {}).values()}
        for _tm in list((_t.get("midias") or {}).values()) + ([_t["midia"]] if _t.get("midia") else []):   # uma por lugar
            L = _lug.get(_tm["lugar"], {})
            _ops, _j = L.get("opcoes") or [], _tm["opcao"]
            o = _ops[_j] if 0 <= _j < len(_ops) else {}
            if S.get("modo") == "narrado":     # narrado: a troca vale só pro quadro (edicao.json -> midias_fixas)
                import narrado as _nr
                _ok = _nr.arquivo_da_opcao(P, o) and (E.get("midias_fixas") or {}).get(f'{_m["de"]:.2f}') == _nr.arquivo_da_opcao(P, o)
                if not _ok:
                    _faltam.append(f"quadro {_n}: pôr \"{_tm.get('titulo', '')}\" só neste quadro (motor/narrado.py {sys.argv[1]} trocas)")
                continue
            if not (L.get("escolha") == _tm["opcao"] and o.get("arquivo") and "img/" + o["arquivo"] in _arqs):
                _faltam.append(f"quadro {_n}: trocar a mídia por \"{_tm.get('titulo', '')}\" (marcar no midias.json com o "
                               f"\"arquivo\", baixar se precisar e pôr no trecho do edicao.json)")
        if _t.get("layout") and _tre.get("layout") != _t["layout"]["layout"]:
            _faltam.append(f"quadro {_n}: trocar o jeito de mostrar por \"{_t['layout'].get('nome', '')}\" (layout do trecho no edicao.json)")
    if _faltam:
        sys.exit("PARADO: ela escolheu outras opções que ainda não foram aplicadas:\n  " + "\n  ".join(_faltam))

# zoom escolhido por ela no storyboard anterior (painel.json -> storyboard.zooms, por número do quadro): vira
# "zooms_forcados" no edicao.json (por tempo, só naquele trecho) antes de refazer — o motor respeita a escolha dela
_zs = (_pn.get("storyboard") or {}).get("zooms") or {}
if _zs and os.path.exists(P.path("storyboard/momentos.json")):
    _ant = {str(m["n"]): m for m in json.load(open(P.path("storyboard/momentos.json"), encoding="utf-8"))["momentos"]}
    _fz = E.get("zooms_forcados", [])
    for _n, _z in _zs.items():
        _m = _ant.get(str(_n))
        if _m:
            _fz = [f for f in _fz if not (f["de"] < _m["ate"] - 0.01 and f["ate"] > _m["de"] + 0.01)]
            _fz.append(dict({k: v for k, v in _z.items() if k in ("corte", "animado")}, de=_m["de"], ate=_m["ate"]))
    E["zooms_forcados"] = sorted(_fz, key=lambda f: f["de"])
    json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"zoom escolhido por ela aplicado em {len(_zs)} quadro(s) (edicao.json -> zooms_forcados)")

# sons que ela tirou ou pôs no storyboard anterior (painel.json -> storyboard.sons, por número do quadro): viram
# "efeitos_forcados" no edicao.json (tirar = nenhum som automático naquele trecho; por = aquele som no começo dele)
_ss = (_pn.get("storyboard") or {}).get("sons") or {}
if _ss and os.path.exists(P.path("storyboard/momentos.json")):
    _ant = {str(m["n"]): m for m in json.load(open(P.path("storyboard/momentos.json"), encoding="utf-8"))["momentos"]}
    _ef = E.get("efeitos_forcados") or {"tirar": [], "por": []}
    for _n, _x in _ss.items():
        _m = _ant.get(str(_n))
        if not _m:
            continue
        dentro = lambda t: _m["de"] - 0.01 <= t < _m["ate"] - 0.01
        _ef["por"] = [p for p in _ef.get("por", []) if not dentro(p["t"])]
        _ef["tirar"] = [x for x in _ef.get("tirar", []) if not (x["de"] < _m["ate"] - 0.01 and x["ate"] > _m["de"] + 0.01)]
        _ef["tirar"].append({"de": _m["de"], "ate": _m["ate"]})       # o que ela escolheu pro cartão substitui o automático
        for som in _x:
            _ef["por"].append({"t": _m["de"], "som": som})
    E["efeitos_forcados"] = _ef
    json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"sons escolhidos por ela aplicados em {len(_ss)} quadro(s) (edicao.json -> efeitos_forcados)")

W = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
OUT = P.path("storyboard"); shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
PY = [sys.executable, "-I"]
esc = html.escape

# 1. mapa do rosto (rapido, se o completo ainda nao existe)
if S.get("modo") != "narrado" and not os.path.exists(P.path("cache/rosto.json")) and not os.path.exists(P.path("cache/rosto_rapido.json")):
    os.makedirs(P.path("cache"), exist_ok=True)
    print("mapa rapido do rosto...")
    subprocess.run(PY + [os.path.join(AQUI, "rosto.py"), os.path.join(P.assets, "aroll.mp4"), "--rapido",
                         P.path("cache/rosto_rapido.json")], check=True, capture_output=True)

# a lista de passos do cartão de espera da página anda com o trabalho (painel.py passo; video.html -> PASSOS_PADRAO)
def _passo(n):
    try:
        sys.path.insert(0, AQUI)
        import painel as _pl
        if ((json.load(open(P.path("painel.json"), encoding="utf-8")).get("trabalhando") or {}).get("aba")) == "storyboard":
            _pl.passo(P.dir, n)
    except Exception:
        pass
_passo(1)
# 2. composicao real + avisos do gerador
#    padrão com layouts: monta o vídeo antes (rascunho se o recorte ainda não existe)
LAYOUTS = bool(S.get("layouts") and "trechos" in E)
avisos = []
if LAYOUTS and not os.path.exists(P.path("cache/subject.webm")) and "--rascunho" not in sys.argv:
    # layout com recorte só entra se a pessoa pediu no plano (padrão: sem recorte) — e aí o recorte é feito antes
    LAYS = {it["codigo"]: it for g in ("bases", "insercao") for it in S["layouts"][g]}
    com_recorte = sorted({t["layout"] for t in E["trechos"] if LAYS.get(t["layout"], {}).get("recorte")})
    if com_recorte:
        sys.exit(f"o plano tem layout com recorte ({', '.join(com_recorte)}), mas o recorte não foi feito. Recorte só com pedido "
                 "dela no plano: se ela pediu, rodar remove-background + rosto.py + recorte_pessoa.py; se não pediu, trocar esses trechos.")
if LAYOUTS and S.get("modo") == "narrado":   # padrão produzido: plano das trocas (narrado.py) + vídeo (montar_narrado.py)
    for _scr in ("narrado.py", "montar_narrado.py"):
        m = subprocess.run(PY + [os.path.join(AQUI, _scr), P.dir], capture_output=True, text=True)
        if m.returncode:
            sys.exit(m.stderr or m.stdout)
        avisos += [l.strip() for l in m.stdout.splitlines() if "⚠️" in l]
    E = P.edicao()
elif LAYOUTS:
    m = subprocess.run(PY + [os.path.join(AQUI, "montar_layouts.py"), P.dir]
                       + ([] if os.path.exists(P.path("cache/subject.webm")) else ["--rascunho"]), capture_output=True, text=True)
    if m.returncode:
        sys.exit(m.stderr or m.stdout)
    avisos += [l.strip() for l in m.stdout.splitlines() if "⚠️" in l]
g = subprocess.run(PY + [os.path.join(AQUI, "gerar.py"), P.dir], capture_output=True, text=True)
if g.returncode:
    sys.exit(g.stderr)
avisos += [l.strip() for l in g.stdout.splitlines() if "⚠️" in l and l.strip() not in avisos]

def avisos_em(a, b):
    """os avisos daquele quadro: com intervalo (a–b) ou com um tempo só ("(9.28 s)") — cada um no quadro dele, nunca
    repetido em todos (Amanda, 2026-11-14). Aviso sem tempo vai uma vez só no topo da aba (avisos_sem_tempo)."""
    out = []
    for l in avisos:
        m = re.search(r"(\d+\.\d+)[–-](\d+\.\d+)", l)
        u = None if m else re.search(r"\((\d+\.\d+) s\)", l)
        if (m and float(m.group(1)) < b and float(m.group(2)) > a) or (u and a <= float(u.group(1)) < b):
            out.append(l.replace("⚠️", "").strip())
    return out

def fala(a, b):
    caps = [re.sub(r"\|\d", "", t).replace("_", " ") for t, i, j, *_ in E.get("legendas", []) if W[i]["s"] < b and W[j]["e"] > a]
    return " / ".join(caps) if caps else " ".join(w["w"] for w in W if w["s"] < b and w["e"] > a)

origens = {}
op = P.path("insercoes/ORIGEM.md")
if os.path.exists(op):
    for linha in open(op, encoding="utf-8"):
        c = [x.strip() for x in linha.split("|")]
        if len(c) > 3 and "." in c[1]:
            origens[c[1]] = c[3]

# 3. momentos: tudo que entra na tela, em ordem
mom = []
T = E.get("titulo")
if T:
    mom.append((T["de"], T["ate"], "Gancho", f'titulo "{" ".join(T["linhas"])}" ({len(" ".join(T["linhas"]))} car.)'
                + (f' . subtitulo ({len(T.get("subtitulo", ""))} car.)' if T.get("subtitulo") else "")
                + (f' . colagem: {", ".join(os.path.basename(x) for x in T.get("colagem", []))}' if T.get("colagem") else ""), ""))
for it in E.get("caixa_topo", []):
    if it["tipo"] == "imagem":
        nome = os.path.basename(it["arquivo"])
        mom.append((it["de"], it["ate"], "Caixa . imagem", nome, origens.get(nome, it.get("origem", ""))))
    else:
        txt = it.get("texto") or it.get("titulo", "")
        mom.append((it["de"], it["ate"], f'Caixa . cartao {it["modelo"]}', f'"{(it.get("destaque", "") + " " + txt).strip()}"', ""))
NOME_CARD = {"card": "Foto ou vídeo abaixo de você", "card-pequeno": "Foto pequena abaixo de você",
             "noticia": "Matéria abaixo de você", "tela-cheia": "Foto ou vídeo na tela inteira"}   # português claro na página
for c in E.get("cards", []):
    mom.append((c["de"], c["ate"], NOME_CARD.get(c["tipo"], "Foto ou vídeo"), os.path.basename(c["arquivo"]), origens.get(os.path.basename(c["arquivo"]), "")))
for t in E.get("topo_mesclado", []):
    mom.append((t["de"], t["ate"], "Fundo mesclado", ", ".join(os.path.basename(x) for x in t["imagens"]), ""))
for a in E.get("texto_atras", []):
    mom.append((a["de"], a["ate"], "Texto atras", f'"{a["texto"]}"', ""))
for k in E.get("palavras_chave", []):
    ids = [i for _, _, x in k["partes"] for i in x]
    a, b = W[min(ids)]["s"], W[max(ids)]["e"] + k.get("segura", 0)
    mom.append((a, b, "Palavra-chave" + (" . negativo" if k.get("efeito") == "negativo" else ""),
                " / ".join(p[0] for p in k["partes"]), ""))
if LAYOUTS:
    LAY = {it["codigo"]: it for g in ("bases", "insercao") for it in S["layouts"][g]}
    # um momento por CORTE de verdade (trechos já divididos pelos zooms em cache/layouts.json), não por trecho do plano
    ZN = (S.get("ritmo", {}).get("zooms") or {}).get("enquadramentos", [1.0, 1.1, 1.25])
    def trecho_plano(a, b):
        m = (a + b) / 2
        return next((t for t in E["trechos"] if t["de"] - 0.01 <= m < t["ate"] + 0.01), {"midias": {}})
    CORTES = []
    for c in json.load(open(P.path("cache/layouts.json"), encoding="utf-8"))["trechos"]:
        c = dict(c, midias=trecho_plano(c["de"], c["ate"]).get("midias", {}))
        CORTES.append(c)
    def titulo_corte(c):
        lay = LAY[c["layout"]]
        if c["layout"] == "B1":
            z = c.get("zoom") or 1.0
            nome = ("Você falando — zoom fechado, rosto e ombros (frase de impacto)" if z >= ZN[-1] - 0.01 else
                    "Você falando — zoom médio, da cintura pra cima" if z > 1.0 else "Você falando — corpo inteiro")
            za = c.get("zoom_anim")
            return nome + ("" if not za else " + zoom in lento" if za > 0 else " + zoom out lento")
        if c.get("assunto"):          # modo narrado: o assunto daquela imagem
            tema = next((a.get("tema") for a in E.get("assuntos", []) if a["id"] == c["assunto"]), None)
            if tema:
                return f'{lay.get("nome_simples", lay["nome"])} · {tema}'
        return lay.get("nome_simples", lay["nome"])
    for t in CORTES:
        md = ", ".join(f'{k}: {os.path.basename(v if isinstance(v, str) else v["arquivo"])}' for k, v in t.get("midias", {}).items())
        mom.append((t["de"], t["ate"], f'{t["layout"]} . {LAY[t["layout"]]["nome"]}', md,
                    " · ".join(origens.get(os.path.basename(v if isinstance(v, str) else v["arquivo"]), "") for v in t.get("midias", {}).values()).strip(" ·")))
if not LAYOUTS and os.path.exists(P.path("timeline.json")):
    # padrões sem layouts (amanda, topo-livre, basico): um cartão por CORTE de verdade também (Amanda, 2026-11-14 — a
    # regra "um cartão por corte" valia só pros layouts): cada pedaço do vídeo cortado em que ela aparece só falando,
    # com o zoom daquele pedaço (edicao.json -> zoom.trechos). Pedaço com foto, palavra-chave ou título já tem cartão.
    _tl = json.load(open(P.path("timeline.json"), encoding="utf-8"))
    _sp, _t, _cs = _tl.get("speed", 1.0) or 1.0, 0.0, []
    for _a, _b in _tl.get("keep", []):
        _d = (_b - _a) / _sp
        if _cs and _d < 0.6:
            _cs[-1][1] = _t + _d          # pedaço curto junta ao anterior (como o plano do zoom)
        else:
            _cs.append([_t, _t + _d])
        _t += _d
    _zt = (E.get("zoom") or {}).get("trechos") or []
    _ocup = [(a, b) for a, b, *_ in mom]
    for _a, _b in _cs:
        _b = min(_b, E["duracao"])
        livre = (_b - _a) - sum(max(0, min(_b, y) - max(_a, x)) for x, y in _ocup)
        if _b - _a < 0.4 or livre < 0.5 * (_b - _a):
            continue
        z = any(x <= (_a + _b) / 2 < y for x, y in _zt)
        mom.append((round(_a, 2), round(_b, 2), "Você falando" + (" · zoom no corte" if z else ""), "", ""))
if not mom:
    d = E["duracao"]; mom = [(x, min(d, x + 4), "Legenda", "", "") for x in range(0, int(d), 4)]
mom.sort()

# 4. quadros reais da composicao
_passo(2)
tempos = [round(min(b - 0.05, a + max(0.35, (b - a) * 0.4)), 2) for a, b, *_ in mom]
# só tira de novo o quadro que mudou (Amanda, 2026-11-10): cada quadro fica em cache/quadros/<chave>.png; a chave junta
# o pedaço do vídeo daquele momento (cache/layouts.json -> chave), as legendas e textos que aparecem nele e o gerador
import hashlib
QC = P.path("cache/quadros")
os.makedirs(QC, exist_ok=True)
_lay_info = json.load(open(P.path("cache/layouts.json"), encoding="utf-8"))["trechos"] if LAYOUTS and os.path.exists(P.path("cache/layouts.json")) else []
_mt = lambda f: round(os.path.getmtime(f), 3) if os.path.exists(f) else None
_GER = {k: E.get(k) for k in ("textos", "flash_branco", "final_preto", "legenda_posicao", "legendas_negativo", "titulo", "cards", "keywords")}
_GER.update({"legenda": S.get("legenda"), "textos_padrao": S.get("textos"), "fonte": S.get("fonte"),
             "fonte_video": [P.fonte_video()[0], _mt(P.fonte_video()[0])], "cores_video": P.cores_video(),   # mudou a cor/fonte do vídeo: refaz o quadro
             "movimento": P.p.get("movimento"), "mov_js": _mt(os.path.join(AQUI, "movimento.js")),
             "cod": [_mt(os.path.join(AQUI, f)) for f in ("gerar.py", "gerar_layouts.py", "legenda_composta.py", "storyboard.py",
                                                       "gerar_narrado.py", "montar_narrado.py")]})
def _chave_q(tq):
    seg = next((x.get("chave") for x in _lay_info if x["de"] - 0.001 <= tq < x["ate"] + 0.001), None)
    legs = [l for l in E.get("legendas", []) if W[l[1]]["s"] - 0.5 <= tq <= W[min(l[2], len(W) - 1)]["e"] + 0.6] if W else []
    d_ = {"t": tq, "seg": seg, "legs": legs, "ger": _GER, "comp": None if seg else _mt(P.path("composicao/index.html"))}
    return hashlib.sha1(json.dumps(d_, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:20]
_chaves = [_chave_q(tq) for tq in tempos]
_faltam = [i for i, k in enumerate(_chaves) if not os.path.exists(os.path.join(QC, k + ".png"))]
os.makedirs(os.path.join(OUT, "q"), exist_ok=True)
if _faltam:
    _tmpq = P.path("cache/quadros_novos")
    shutil.rmtree(_tmpq, ignore_errors=True)
    subprocess.run(["npx", "--yes", f"hyperframes@{HYPERFRAMES_VERSION}", "snapshot", "--at", ",".join(str(tempos[i]) for i in _faltam), "--no-end",
                    "--describe", "false", "-o", _tmpq, "--timeout", "20000"],
                   cwd=P.path("composicao"), capture_output=True, check=True)
    import regras as _rq
    _novos = _rq.ordem_quadros(os.listdir(_tmpq))      # pelo número: "frame-100" depois do "frame-99"
    for i, f in zip(_faltam, _novos):
        shutil.copy(os.path.join(_tmpq, f), os.path.join(QC, _chaves[i] + ".png"))
    shutil.rmtree(_tmpq, ignore_errors=True)
for i, (k, tq) in enumerate(zip(_chaves, tempos)):
    shutil.copy(os.path.join(QC, k + ".png"), os.path.join(OUT, "q", f"frame-{i:03d}-at-{tq}s.png"))
for f in os.listdir(QC):          # quadros que não são mais usados saem
    if f[:-4] not in _chaves:
        os.remove(os.path.join(QC, f))
print(f"quadros: {len(_faltam)} novos, {len(tempos) - len(_faltam)} reaproveitados")
pngs = sorted(f for f in os.listdir(os.path.join(OUT, "q")) if f.startswith("frame-"))

# 4b. dados pra PÁGINA DO VÍDEO (aba Storyboard): cartões em português claro, sem código técnico
def aviso_simples(l):
    l = l.replace("⚠️", "").strip()
    if "cobre o rosto" in l:
        return "a imagem pode encostar no seu rosto — confiro de novo no preview"
    if "falta a mídia" in l:
        return "falta a mídia deste trecho"
    if "não cabe sem encostar no rosto" in l or "não cabe entre o queixo" in l:
        return "a legenda pode encostar no seu rosto — confiro no preview"
    if "passaria rápido demais" in l:
        return "uma legenda ficaria pouco tempo na tela e saiu — confiro no preview"
    if re.search(r"legenda com \d+ (caracteres|palavras)", l):
        return "uma legenda ficou comprida demais — divido antes do preview"
    if "palavras no texto e" in l:
        return "o texto de uma legenda não bate com a sua fala — usei a fala"
    if "caixa do topo" in l:
        return "o alto da tela ficou vazio ou perto da sua cabeça neste trecho"
    if "subtitulo com" in l:
        return "o subtítulo ficou comprido demais"
    l = re.sub(r"trecho [\d.]+[–-][\d.]+ \([A-Z]\d+\):\s*", "", l)
    return re.sub(r"\b[LBM]\d{1,2}\b\s*", "", l).strip()
titulos = {}
mj = P.path("midias.json")
if os.path.exists(mj):
    for l in json.load(open(mj, encoding="utf-8")).get("lugares", []):
        if l.get("escolha") is not None:
            o = l["opcoes"][l["escolha"]]
            if o.get("arquivo"):
                titulos[o["arquivo"]] = o.get("titulo", "")
        if S.get("modo") == "narrado":     # narrado: todas as opções do assunto entram no vídeo, cada uma com o seu nome
            import narrado as _nr
            for o in l.get("opcoes", []):
                f = _nr.arquivo_da_opcao(P, o)
                if f:
                    titulos[f] = titulos[os.path.basename(f)] = o.get("titulo", "")
dados = []
# cada aviso UMA vez só na página (regras.distribuir_avisos): no quadro em que começa; sem tempo, no topo (Amanda, 2026-11-14)
import regras as _rg
_cts = [(t["de"], t["ate"]) for t in sorted(CORTES, key=lambda x: x["de"])] if LAYOUTS else [(a, b) for a, b, *_ in mom]
def _simples(x):
    """em português claro, com o momento (0:26) quando o aviso tem tempo: dois quadros nunca ficam com o mesmo texto"""
    t, tp = aviso_simples(x), _rg.tempo_aviso(x.replace("⚠️", ""))
    return f"{t} (em {int(tp[0] // 60)}:{int(tp[0] % 60):02d})" if tp and not _rg.tempo_aviso(t) else t
_q, _t = _rg.distribuir_avisos(avisos, _cts)          # distribui pelo texto original (com o tempo)
_AV_Q = [list(dict.fromkeys(_simples(x) for x in q)) for q in _q]
_AV_TOPO = list(dict.fromkeys(_simples(x) for x in _t))
# zoom de cada quadro em que ela aparece falando (B1): o que o sistema escolheu, pra ela ver e trocar na página
_rf = next((P.path(f) for f in ("cache/rosto.json", "cache/rosto_rapido.json") if os.path.exists(P.path(f))), None)
_FACE = json.load(open(_rf, encoding="utf-8"))["rostos"] if _rf else []
def _foco(a, b):
    fs = [f[1:] for f in _FACE if a - 0.2 <= f[0] <= b + 0.2] or ([min(_FACE, key=lambda f: abs(f[0] - a))[1:]] if _FACE else [])
    if not fs:
        return [0.5, 0.33]
    x0, y0, x1, y1 = (sorted(v)[len(v) // 2] for v in zip(*fs))
    return [round((x0 + x1) / 2, 3), round((y0 + y1) / 2, 3)]
def _zoom(c):
    z = c.get("zoom") or 1.0
    za = c.get("zoom_anim")
    return {"corte": "forte" if z >= ZN[-1] - 0.01 else "medio" if z > 1.0 + 0.01 else "sem",
            "animado": "sem" if not za else "in" if za > 0 else "out",
            "niveis": {"sem": 1.0, "medio": ZN[1] if len(ZN) > 2 else ZN[-1], "forte": ZN[-1]}}
if LAYOUTS:
    for n, (t, png) in enumerate(zip(sorted(CORTES, key=lambda x: x["de"]), pngs)):
        meds = [v if isinstance(v, str) else v["arquivo"] for v in t.get("midias", {}).values()]
        meds = [titulos.get(os.path.basename(v), os.path.basename(v)) for v in meds if v != "aroll"]
        dd = {"n": n + 1, "de": t["de"], "ate": t["ate"], "titulo": titulo_corte(t),
              "midias": meds, "fala": fala(t["de"], t["ate"]).replace(" / ", " "),
              "quadro": f"storyboard/q/{png}", "avisos": list(_AV_Q[n])}
        if E.get("efeitos_sonoros"):      # sons deste cartão (do montar_layouts -> cache/efeitos.json)
            _efs = json.load(open(P.path("cache/efeitos.json"), encoding="utf-8")) if os.path.exists(P.path("cache/efeitos.json")) else []
            dd["sons"] = [e["som"] for e in _efs if t["de"] - 0.01 <= e["t"] < t["ate"] - 0.01]
        if t["layout"] in ("B1", "B3"):   # B3 (frase de impacto) também mostra os zooms, com o forte marcado (Amanda, 2026-11-11)
            # quadro dela sem zoom (miniaturas dos botões de zoom na página) + centro do rosto (o zoom é em volta dele)
            base = f"storyboard/q/base-{n + 1:02d}.jpg"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{tempos[n]:.2f}", "-i", os.path.join(P.assets, "aroll.mp4"),
                            "-frames:v", "1", "-vf", "scale=300:-2", P.path(base)], capture_output=True, stdin=subprocess.DEVNULL)
            _zz = _zoom(t)
            if t["layout"] == "B3":
                _zz["corte"] = "forte"
            dd.update({"titulo": "Você falando · frase de impacto" if t["layout"] == "B3" else "Você falando", "zoom": _zz,
                       "foco": _foco(t["de"], t["ate"]),
                       "base": base if os.path.exists(P.path(base)) else None})
        dados.append(dd)
else:
    for n, ((a, b, tipo, det, orig), png) in enumerate(zip(mom, pngs)):
        _tb = {os.path.basename(k): v for k, v in titulos.items() if v}      # o nome da foto, nunca o do arquivo
        dados.append({"n": n + 1, "de": a, "ate": b, "titulo": tipo, "midias": [_tb.get(det, det)] if det else [], "fala": fala(a, b),
                      "quadro": f"storyboard/q/{png}", "avisos": list(_AV_Q[n])})
leve = None
if LAYOUTS and os.path.exists(os.path.join(P.assets, "aroll_comp.mp4")):   # versão leve (540p) pra tocar rápido na página
    leve = "composicao/assets/aroll_comp_leve.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(P.assets, "aroll_comp.mp4"), "-vf", "scale=540:-2",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-g", "15", "-c:a", "aac", "-b:a", "96k",
                    "-movflags", "+faststart", P.path(leve)], check=True)
# conferência automática do ritmo (padrão §4): cartão longo demais, só-falando seguido demais, só-falando demais no total
RT = S.get("ritmo", {})
gerais = list(_AV_TOPO)
if LAYOUTS:
    mx_img = RT.get("troca_imagem_max_s", 6.0)
    BASES = ("B1", "B2", "B3")
    for dd, c in zip(dados, sorted(CORTES, key=lambda x: x["de"])):
        if dd["ate"] - dd["de"] > mx_img + 0.05 and not c.get("midias"):
            dd["avisos"].append(f"{dd['ate'] - dd['de']:.0f} s sem trocar de imagem (de {int(dd['de'] // 60)}:{int(dd['de'] % 60):02d}) — o padrão pede no máximo {mx_img:.0f} s")
    seg, mx_seg, tot = 0.0, (0.0, 0.0, 0.0), 0.0
    ini = 0.0
    for c in sorted(E["trechos"], key=lambda x: x["de"]):
        if c["layout"] in BASES:
            if seg == 0:
                ini = c["de"]
            seg += c["ate"] - c["de"]; tot += c["ate"] - c["de"]
            if seg > mx_seg[0]:
                mx_seg = (seg, ini, c["ate"])
        else:
            seg = 0.0
    lim_seg, lim_fr = RT.get("base_seguida_max_s", 7.0), RT.get("base_max_fracao", 0.3)
    fmt = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"
    if mx_seg[0] > lim_seg + 0.5:
        gerais.append(f"De {fmt(mx_seg[1])} a {fmt(mx_seg[2])} são {mx_seg[0]:.0f} s seguidos só você falando (o padrão pede até {lim_seg:.0f} s): "
                      "faltam mídias nesse trecho — os cortes de zoom já ajudam, mas não substituem.")
    if tot / E["duracao"] > lim_fr + 0.02:
        gerais.append(f"Você só falando em {100 * tot / E['duracao']:.0f}% do vídeo (o padrão pede ~{100 * lim_fr:.0f}%): faltam mídias.")
usa_recorte = LAYOUTS and any(LAY.get(t["layout"], {}).get("recorte") for t in E["trechos"])
_SONS = sorted(__import__("efeitos_sonoros").arquivos((S.get("audio", {}).get("efeitos_sonoros") or {}).get("biblioteca", "_audio/efeitos"))) \
    if E.get("efeitos_sonoros") else []
gerais = list(dict.fromkeys(gerais))
for _p in _rg.avisos_com_problema(dados, gerais):     # o painel.py pronto recusa liberar enquanto houver
    print("[avisos] ATENÇÃO " + _p)
json.dump({"momentos": dados, "avisos_gerais": gerais, "sons_disponiveis": _SONS, "rascunho": bool(usa_recorte and not os.path.exists(P.path("cache/subject.webm"))),
           "video": leve or ("composicao/assets/aroll_comp.mp4" if LAYOUTS else None)},
          open(os.path.join(OUT, "momentos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
sys.path.insert(0, AQUI)
from painel import marcar
# conferência automática (Amanda, 2026-11-12): as regras que a máquina sabe conferir, antes de ela ver o storyboard
from conferir_video import conferir
_passo(3)
conferir(P.dir)
# --atualizar: só refaz os quadros com o motor de agora (mesmo storyboard, mesma aprovação, a página não troca de etapa) —
# o preview.py chama assim, pra o storyboard e o preview nunca mostrarem coisas diferentes (Amanda, 2026-11-11)
if "--atualizar" not in sys.argv:
    marcar(P.dir, "storyboard", "Storyboard pronto pra você ver", conferir="conferindo cada quadro")
if "--folha" not in sys.argv:      # padrão: só a página do vídeo; a folha .jpg só com --folha
    print(f"storyboard: {len(dados)} momentos (um por corte) -> aba Storyboard da página do vídeo")
    for x in gerais:
        print("⚠️ " + x)
    sys.exit(0)

# 5. folha (imagem .jpg, opcional — a pessoa vê na página do vídeo)
cards = []
for n, ((a, b, tipo, det, orig), png) in enumerate(zip(mom, pngs)):
    al = avisos_em(a, b)
    alert = "".join(f'<div class="al">⚠ {esc(x)}</div>' for x in al)
    cards.append(f'''<div class="q{' tem-alerta' if al else ''}"><img src="q/{png}"><div class="info">
<div class="n">{n+1}<span>{a:.1f}–{b:.1f} s . {b-a:.1f} s</span></div>
<div class="tp">{esc(tipo)}</div><div class="det">{esc(det)}</div>
<div class="fala">"{esc(fala(a, b))}"</div>{f'<div class="or">origem: {esc(orig)}</div>' if orig else ''}{alert}</div></div>''')
COLS, POR_PAGINA = 4, 12          # a foto da página tem altura máxima: 3 linhas por folha
geral = "".join(f"<li>{esc(x.replace(chr(0x26a0) + chr(0xfe0f), '').strip())}</li>" for x in avisos)
M = P.M
paginas = [cards[k:k + POR_PAGINA] for k in range(0, len(cards), POR_PAGINA)]
for f in os.listdir(OUT):
    if f.startswith("storyboard") and f.endswith(".jpg"):
        os.remove(os.path.join(OUT, f))
for pg, grupo in enumerate(paginas, 1):
    linhas = (len(grupo) + COLS - 1) // COLS
    topo = 160 + (60 + 34 * len(avisos) if pg == 1 and avisos else 0)
    alto = min(4096, linhas * 1330 + topo + 80)
    page = f"""<!doctype html><html><head><meta charset="UTF-8">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
body{{margin:0;background:#141414;font-family:-apple-system,Helvetica,sans-serif;color:#eee}}
#root{{position:relative;width:100%;height:100%;padding:36px;box-sizing:border-box;}}
h1{{margin:0 0 6px;font-size:40px}} .sub{{color:#aaa;font-size:24px;margin-bottom:24px}}
.grid{{display:grid;grid-template-columns:repeat({COLS},1fr);gap:28px}}
.q{{background:#1f1f1f;border:2px solid #2c2c2c;border-radius:10px;overflow:hidden}}
.q.tem-alerta{{border-color:#e5484d}}
.q img{{width:100%;display:block}}
.info{{padding:14px 16px 18px;font-size:21px;line-height:1.35}}
.n{{font-size:34px;font-weight:700}} .n span{{font-size:20px;font-weight:400;color:#aaa;margin-left:10px}}
.tp{{color:#f5d76e;font-weight:600;margin-top:4px}} .det{{color:#ddd}} .fala{{color:#9ad;margin-top:6px;font-style:italic}}
.or{{color:#888;font-size:18px;margin-top:4px;word-break:break-all}} .al{{color:#ff6b6b;font-weight:600;margin-top:8px}}
ul{{color:#ff6b6b;font-size:22px}}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-width="2400" data-height="{alto}" data-duration="1">
<h1>Storyboard — {esc(P.p.get("titulo", os.path.basename(P.dir)))} <span style="color:#888;font-size:28px">({pg}/{len(paginas)})</span></h1>
<div class="sub">padrao {S["nome"]} v{S["versao"]} . marca {esc(M["nome"])} . {E["duracao"]:.1f} s . {len(cards)} momentos
 . aceleracao {P.p.get("aceleracao")}x . cor: {P.p.get("grading") or "original"}</div>
{f"<ul>{geral}</ul>" if geral and pg == 1 else ""}
<div class="grid">{"".join(grupo)}</div></div>
<script>window.__timelines["main"]=gsap.timeline({{paused:true}});</script></body></html>"""
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page)
    subprocess.run(["npx", "--yes", f"hyperframes@{HYPERFRAMES_VERSION}", "snapshot", ".", "--at", "0.5", "--no-end", "--describe", "false",
                    "-o", "folha", "--timeout", "20000"], cwd=OUT, capture_output=True, check=True)
    nome = "storyboard.jpg" if pg == 1 else f"storyboard_{pg}.jpg"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(OUT, "folha", "frame-00-at-0.5s.png"),
                    "-vf", "scale=1600:-2", "-q:v", "3", os.path.join(OUT, nome)], check=True)
    shutil.rmtree(os.path.join(OUT, "folha"))
print(f"storyboard: {len(cards)} momentos em {len(paginas)} folha(s), {len(avisos)} alerta(s) -> {os.path.join(OUT, 'storyboard*.jpg')}")
