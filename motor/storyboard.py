"""Storyboard: uma folha com um quadro por momento do video, ANTES da edicao completa (vale pra todo padrao).

Cada quadro e a composicao real do motor (gerar.py) naquele instante — video do A-roll com cortes, aceleracao e cor,
mais caixa/cartoes/titulo/legendas/palavras-chave nas posicoes do padrao — com, embaixo: tempo, fala exata,
tipo da insercao, origem da imagem e ALERTAS de regra (rosto coberto, limites de caracteres, caixa vazia...).

Pre-requisitos: composicao/assets/aroll.mp4 (motor/cortes.py), transcricao/aroll.words.json, edicao.json.
O recorte completo NAO e necessario: sem cache/rosto.json, usa o mapa rapido (rosto.py --rapido).

Uso: python motor/storyboard.py projetos/<video> [--folha]
     (só roda com as escolhas aprovadas na aba Escolhas e as mídias enviadas na aba Mídias — senão para e avisa)
     (layout com recorte só se ela pediu no plano; aí o recorte precisa estar feito — sem isso o storyboard para e avisa)  -> aba Storyboard da página do vídeo (storyboard/momentos.json);
     --folha também gera storyboard/storyboard.jpg (+ _2, _3… — 12 momentos por folha)
"""
import html, json, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, HYPERFRAMES_VERSION, hyperframes, precisa_momentos, precisa_som

AQUI = os.path.dirname(os.path.abspath(__file__))
P = Projeto(sys.argv[1])
import legenda_divide as LD
LD.no_projeto(P)   # bloco simples nunca passa de legenda.palavras_max (Amanda, 2026-11-12)
E = P.edicao(); S = P.S; M = P.M

# trava (antes de apagar qualquer coisa): o storyboard só sai com as escolhas aprovadas na aba Escolhas e as mídias enviadas
# na aba Mídias — frase no chat não substitui os botões da página (no direto ao resultado o plano.py aprova sozinho)
if os.path.exists(P.path("composicao", "assets", "aroll.rascunho")):   # 2026-11-22: o 1º corte é só pra medir
    sys.exit("PARADO: o vídeo cortado ainda é o rascunho do 1º corte (cortes.py --rascunho). Rodar motor/respiros.py " + sys.argv[1] + " --aplicar antes.")
_pn = json.load(open(P.path("painel.json"), encoding="utf-8")) if os.path.exists(P.path("painel.json")) else {}
_pl = _pn.get("plano") or {}
if not _pl:
    sys.exit("PARADO: as perguntas ainda não estão na aba Escolhas da página do vídeo. Pôr as perguntas com motor/plano.py "
             "e esperar ela clicar em \"Aprovar escolhas\".")
if not _pl.get("aprovado"):
    sys.exit("PARADO: as escolhas ainda não foram aprovadas na aba Escolhas (botão \"Aprovar escolhas\").")
if str(_pl["aprovado"]).startswith("com comentários"):
    sys.exit("PARADO: ela mandou comentários no plano. Ler com motor/plano.py ler, ajustar, mandar o plano novo e "
             "esperar a aprovação.")
from painel import escolhas_valendo
_esc_padrao, _ = escolhas_valendo(_pl)
if _esc_padrao and _esc_padrao != P.p.get("padrao"):
    sys.exit(f"PARADO: ela escolheu o padrão {_esc_padrao} na aba Escolhas, mas o projeto está com {P.p.get('padrao')}. "
             f"Rodar motor/plano.py {sys.argv[1]} padrao (e refazer a velocidade/cortes que ele mandar) antes do storyboard.")
from painel import visual_do_plano, visual_igual
# SEM ESTILO (Amanda, 2026-11-19): as escolhas item por item já ficam guardadas, mas o motor ainda não monta o vídeo sem
# estilo (parte 3 em construção: legenda separada, zooms e layout em todos os momentos). Nunca montar como se fosse o
# estilo de base: o vídeo sairia diferente do que ela escolheu.
if visual_do_plano(_pl).get("sem_estilo") or P.p.get("sem_estilo"):
    sys.exit("PARADO: ela escolheu \"Sem estilo\" na aba Escolhas. O vídeo sem estilo ainda não é montado pelo motor (parte 3 "
             "em construção). Dizer isso a ela e oferecer marcar um estilo pronto enquanto isso.")
if not visual_igual(visual_do_plano(_pl), P.p):
    sys.exit(f"PARADO: ela escolheu cores/fonte/movimento na aba Escolhas que ainda não estão no projeto. Rodar motor/plano.py {sys.argv[1]} visual.")
# "Sem título" nas Escolhas = vídeo sem título do começo (Amanda, 2026-11-29: o título escondeu a legenda dos primeiros
# 3,5 s e "a legenda não está casando"). Depois do storyboard, o que ela mudar no Ajuste fino vale (--atualizar não confere).
_gq = [q for q in _pl.get("perguntas") or [] if q.get("id") == "gancho"]
if "--atualizar" not in sys.argv and _gq and _gq[0].get("resposta") == "sem" and \
        ((E.get("titulo") or {}).get("linhas") or (E.get("gancho") or {}).get("texto")):
    sys.exit("PARADO: ela escolheu \"Sem título\" na aba Escolhas, mas o edicao.json tem título do começo. Tirar o \"titulo\" "
             "(e o \"gancho\") do edicao.json antes do storyboard.")
# estilo com legenda composta sem nenhuma palavra grande (Amanda, 2026-12-01): o Claude marca antes (config.falta_palavra_grande)
from config import falta_palavra_grande as _fpg
if "--atualizar" not in sys.argv and _fpg(S, E):
    sys.exit("PARADO: o estilo pede palavras grandes e médias na legenda e nenhuma foi marcada. Marcar no edicao.json → "
             "\"legendas\" (|1 média, |2 grande, ' / ' entre grupos; PLAYBOOK §3.1 do estilo: o número, a virada e a conclusão "
             "de cada frase, uns 10 a 15% dos blocos) e rodar o storyboard de novo.")
# velocidade da fala (aba Escolhas, 2026-11-18; motor/velocidade.py): a escolhida (ou a do estilo) tem que estar no
# projeto e no vídeo cortado — senão o storyboard sairia noutra velocidade que a que ela ouviu na prévia
if _pl.get("perguntas") and not _pl.get("legado"):
    import velocidade as _vel
    _vq = _vel.para_o_video(P.dir, _pl, P.p.get("padrao"))
    if _vq is not None and abs(_vq - float(P.p.get("aceleracao") or 1.0)) > 0.001:
        sys.exit(f"PARADO: a velocidade da fala na aba Escolhas ({_vq}×) não é a do projeto ({P.p.get('aceleracao')}×). "
                 f"Rodar motor/plano.py {sys.argv[1]} visual (e refazer a partir do cortes.py, como ele mandar).")
if os.path.exists(P.path("timeline.json")):
    _vt = json.load(open(P.path("timeline.json"), encoding="utf-8")).get("speed")
    if _vt and abs(float(_vt) - float(P.p.get("aceleracao") or 1.0)) > 0.001:
        sys.exit(f"PARADO: o vídeo cortado está em {_vt}× e o projeto pede {P.p.get('aceleracao')}×. Refazer a partir do cortes.py "
                 f"(cortes.py, respiros.py --aplicar e o que vem depois: CLAUDE.md → Ordem de dependência).")
if os.path.exists(P.path("timeline.json")) and (P.p.get("respiros") is False) != \
        (json.load(open(P.path("timeline.json"), encoding="utf-8")).get("respiros") is False):
    sys.exit(f"PARADO: a escolha Cortar respiros e pausas mudou e o vídeo cortado ainda está do outro jeito. Rodar "
             f"motor/cortar_video.py {sys.argv[1]} respiros antes do storyboard.")
if os.path.exists(P.path("midias.json")):
    _md = json.load(open(P.path("midias.json"), encoding="utf-8"))
    if _md.get("lugares") and not _md.get("enviado"):
        sys.exit("PARADO: as mídias ainda não foram enviadas na aba Mídias (botão \"Enviar escolhas\").")

# "Jeito de mostrar" que ela escolheu embaixo da prévia de cada lugar na aba Mídias (midias.json -> lugares[i].estilo_escolhido,
# Amanda 2026-11-11): o Claude aplica no edicao.json antes (layout do trecho = o escolhido; mídia no lugar do layout novo;
# "B1" = o trecho fica só ela falando; tela verde = ela pediu o recorte). Se algum não estiver aplicado, para aqui.
# (padrões de cartões: o jeito vai no cartão e quem confere é o aplicar_midias.pendentes, logo abaixo)
from config import tem_layouts_proprios as _tlp
if os.path.exists(P.path("midias.json")) and _tlp(S):
    _fe = []
    for L in json.load(open(P.path("midias.json"), encoding="utf-8")).get("lugares", []):
        _c = L.get("estilo_escolhido")
        if not _c or L.get("de") is None or L.get("oculto_por"):   # lugar juntado ao 1º do grupo: quem manda é o 1º
            continue
        if L["ate"] - L["de"] < 0.1:   # momento cuja fala saiu do vídeo (tirada no Ajuste fino, 2026-11-23): não existe mais
            continue
        _m = (L["de"] + L["ate"]) / 2
        _t = next((t for t in E.get("trechos", []) if t["de"] - 0.01 <= _m < t["ate"] + 0.01), {"layout": "B1"})
        # ela pode encurtar a imagem no Ajuste fino e o meio do momento cair num pedaço só falando (2026-11-24): vale se
        # algum trecho dentro do momento tem o jeito escolhido
        if _t.get("layout") != _c and any(t.get("layout") == _c for t in E.get("trechos", [])
                                         if min(t["ate"], L["ate"]) - max(t["de"], L["de"]) > 0.1):
            continue
        if _t.get("layout") != _c:
            _nm = next((e.get("nome") for e in (L.get("estilos") or []) if e.get("codigo") == _c), _c)
            _fe.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: trocar o jeito de mostrar por \"{_nm}\" (layout {_c} no trecho do edicao.json)")
    if _fe:
        sys.exit("PARADO: ela escolheu outro jeito de mostrar na aba Mídias que ainda não foi aplicado:\n  " + "\n  ".join(_fe))

# várias mídias no mesmo momento e animações (Amanda, 2026-11-17): o Claude aplica com motor/aplicar_midias.py
import aplicar_midias as _am
_pm = _am.pendentes(P)
if _pm:
    sys.exit("PARADO: ela escolheu várias mídias ou uma animação na aba Mídias que ainda não estão no edicao.json "
             f"(rodar motor/aplicar_midias.py {sys.argv[1]}):\n  " + "\n  ".join(_pm))

# o trecho de um vídeo que ela escolheu no player da aba Mídias (2026-11-23): o motor/midias_trecho.py baixa antes
import midias_trecho as _mt
_ft = _mt.faltam(P.dir)
if _ft:
    sys.exit("PARADO: ela escolheu o trecho de um vídeo na aba Mídias que ainda não foi baixado (rodar motor/midias_trecho.py "
             f"{sys.argv[1]}):\n  " + "\n  ".join(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: \"{o.get('titulo', '')}\"" for L, j, o in _ft))
# a mídia que pausa o vídeo (insert, 2026-11-24): entra no vídeo antes (motor/cortar_video.py <pj> inserir)
_pi = __import__("cortar_video").insertos_pendentes(P)
if _pi:
    sys.exit(f"PARADO: momento \"só a mídia\" escolhido que ainda não está no vídeo (rodar motor/cortar_video.py {sys.argv[1]} inserir): "
             + ", ".join(i for i, _ in _pi))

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

# QUADROS UNIDOS (Amanda, 2026-11-18): no storyboard ela une quadros vizinhos dela falando, SEM mídia (painel.json ->
# storyboard.unir / separar, por tempo). Viram edicao.json -> "quadros_unidos": um corte só, sem troca de zoom entre eles
# (o montar_layouts.py não corta dentro; nos estilos de cartões, o zoom do 1º vale no tempo todo, por zooms_forcados).
# Quadro com mídia não se une aqui: é na aba Mídias (unir momentos).
_su = (_pn.get("storyboard") or {})
if _su.get("unir") or _su.get("separar"):
    _qu, _fz = list(E.get("quadros_unidos") or []), list(E.get("zooms_forcados") or [])
    _cruza = lambda x, y: x["de"] < y["ate"] - 0.01 and x["ate"] > y["de"] + 0.01
    for _s in _su.get("separar") or []:
        _qu = [u for u in _qu if not _cruza(u, _s)]
        _fz = [f for f in _fz if not (f.get("uniao") and _cruza(f, _s))]
    for _u in _su.get("unir") or []:
        _novo = {"de": round(_u["de"], 3), "ate": round(_u["ate"], 3)}
        _qu = [u for u in _qu if not _cruza(u, _novo)] + [_novo]
        if not (S.get("layouts") and "trechos" in E):     # estilos de cartões: o zoom do 1º no tempo todo
            _fz = [f for f in _fz if not _cruza(f, _novo)]
            _fz.append(dict(_novo, corte=((_u.get("zoom") or {}).get("corte") or "sem"), animado="sem", uniao=True))
    E["quadros_unidos"] = sorted(_qu, key=lambda u: u["de"])
    E["zooms_forcados"] = sorted(_fz, key=lambda f: f["de"])
    if not E["quadros_unidos"]:
        E.pop("quadros_unidos")
    json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"quadros unidos: {len(E.get('quadros_unidos') or [])} (edicao.json -> quadros_unidos)")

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

# EFEITOS escolhidos na fileira "Efeitos" de um quadro "Só você falando" (Amanda, 2026-11-30: como o "Jeito de mostrar"
# da aba Mídias; painel.json -> storyboard.efeitos = {"<n>": "<id do catálogo>" | "nenhum"}): viram edicao.json ->
# efeitos_visuais no tempo do quadro antes de refazer (o que estava naquele quadro sai; "nenhum" = sem efeito ali).
# O prompt "[Efeito: …]" no comentário continua com o Claude (texto, cor), por cima do que ela escolheu aqui.
_es = (_pn.get("storyboard") or {}).get("efeitos") or {}
if _es and os.path.exists(P.path("storyboard/momentos.json")):
    import efeitos_visuais as _EVm
    _ant = {str(m["n"]): m for m in json.load(open(P.path("storyboard/momentos.json"), encoding="utf-8"))["momentos"]}
    _ev = [x for x in E.get("efeitos_visuais") or [] if isinstance(x, dict)]
    for _n, _v in _es.items():
        _id, _pr = _EVm.escolha(_v)          # "<id>" | "nenhum" | {"id", "params"} (os campos que ela preencheu)
        _m = _ant.get(str(_n))
        if not _m or not _m.get("so_falando"):
            continue
        if _EVm.no_titulo(E, _m["de"], _m["ate"]):      # o título do vídeo ocupa o espaço acima da cabeça
            print(f"quadro {_n}: o efeito ficou de fora (o título do vídeo está na tela)")
            continue
        if _EVm.com_midia(E, _m["de"], _m["ate"]):      # o vídeo mudou depois do storyboard: o quadro não é mais só ela
            print(f"quadro {_n}: o efeito ficou de fora (o trecho {_m['de']:.1f}-{_m['ate']:.1f} s agora tem foto ou vídeo)")
            continue
        _ev = [x for x in _ev if not (x.get("de", 0) < _m["ate"] - 0.01 and x.get("ate", 0) > _m["de"] + 0.01)]
        if _id and _id != "nenhum" and _id in _EVm.catalogo():
            _ev.append(_EVm.item(_id, _m["de"], _m["ate"], _m.get("fala", ""), _pr))
    E["efeitos_visuais"] = sorted(_ev, key=lambda x: x.get("de", 0))
    if not E["efeitos_visuais"]:
        E.pop("efeitos_visuais")
    json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"efeitos escolhidos por ela aplicados em {len(_es)} quadro(s) (edicao.json -> efeitos_visuais)")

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
# tela verde sem o recorte do vídeo inteiro (Amanda, 2026-11-17: "lógica burra que faz demorar demais"): o
# montar_layouts recorta só cada momento da tela verde (recorte_trecho, ~1 min a cada 8 s); o vídeo inteiro (~23 min
# num vídeo de 3 min) nunca é pré-requisito. Continua: tela verde só com o pedido dela.
# --sem-montar (o preview.py acabou de montar com o mesmo edicao.json): só refaz os quadros, sem montar de novo
# (auditoria 2026-11-17: o preview montava tudo duas vezes)
SEM_MONTAR = "--sem-montar" in sys.argv and os.path.exists(P.path("composicao/index.html"))
CADERNO = S.get("modo") == "caderno"       # Tutorial Caderno (2026-12-02): só o gerar.py monta (folha + quadro dela)
if not SEM_MONTAR and S.get("modo") != "narrado" and not CADERNO:   # cartão Zooms (dinâmicos ou sem zoom) antes de montar (2026-11-29)
    subprocess.run(PY + [os.path.join(AQUI, "zooms_dinamicos.py"), P.dir], capture_output=True, text=True)
    E = P.edicao()
if SEM_MONTAR:
    pass
elif LAYOUTS and S.get("modo") == "narrado":   # padrão produzido: plano das trocas (narrado.py) + vídeo (montar_narrado.py)
    for _scr in ("narrado.py", "montar_narrado.py"):
        m = subprocess.run(PY + [os.path.join(AQUI, _scr), P.dir], capture_output=True, text=True)
        if m.returncode:
            sys.exit(m.stderr or m.stdout)
        avisos += [l.strip() for l in m.stdout.splitlines() if "⚠️" in l]
    E = P.edicao()
elif not LAYOUTS and S.get("modo") != "narrado" and not CADERNO and \
        subprocess.run(PY + [os.path.join(AQUI, "compor_camadas.py"), P.dir], capture_output=True, text=True).returncode:
    sys.exit("compor_camadas.py falhou (o vídeo-base dos padrões de cartões)")
if not SEM_MONTAR and (LAYOUTS and S.get("modo") != "narrado" or precisa_momentos(S, E) or os.path.exists(P.path("cache/momentos.json"))):
    # sem o recorte do vídeo inteiro, o motor recorta só os momentos que precisam (tela verde, órbita; Amanda
    # 2026-11-17) — o storyboard nunca sai em rascunho. Padrões de cartões: monta só os momentos (montar_layouts.py)
    m = subprocess.run(PY + [os.path.join(AQUI, "montar_layouts.py"), P.dir], capture_output=True, text=True)
    if m.returncode:
        sys.exit(m.stderr or m.stdout)
    avisos += [l.strip() for l in m.stdout.splitlines() if "⚠️" in l]
if not SEM_MONTAR and not LAYOUTS and S.get("modo") != "narrado" and (precisa_som(E) or os.path.exists(P.path("cache/som.json"))):
    # padrões de cartões: música e efeitos sonoros (motor/som.py; Amanda 2026-11-17)
    m = subprocess.run(PY + [os.path.join(AQUI, "som.py"), P.dir], capture_output=True, text=True)
    if m.returncode:
        sys.exit(m.stderr or m.stdout)
if not SEM_MONTAR:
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

_INS = (json.load(open(P.path("timeline.json"), encoding="utf-8")).get("insertos") or []) if os.path.exists(P.path("timeline.json")) else []


def _no_insert(a, b):
    """o quadro é da mídia que pausa o vídeo (insert, 2026-11-24): o meio dele cai dentro de um"""
    return any(x["de"] <= (a + b) / 2 <= x["ate"] for x in _INS)


def _tit(a, b, tipo):
    return "Só a mídia (o seu vídeo pausa)" if _no_insert(a, b) else tipo


def fala(a, b):
    if _no_insert(a, b):
        return "só a mídia: aqui o seu vídeo pausa"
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
    if c.get("jeito") == "B1" or not c.get("arquivo"):   # "só você falando" (sem foto, escolha dela): não é cartão de foto,
        continue                                          # igual ao gerar.py (2026-11-30: travava com KeyError 'arquivo')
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
    LAY = {it["codigo"]: it for g in ("bases", "insercao") for it in __import__("config").layouts_de(S)[g]}   # + Topo/Embaixo maior
    # um momento por CORTE de verdade (trechos já divididos pelos zooms em cache/layouts.json), não por trecho do plano
    ZN = (S.get("ritmo", {}).get("zooms") or {}).get("enquadramentos", [1.0, 1.1, 1.25])
    def trecho_plano(a, b):
        m = (a + b) / 2
        return next((t for t in E["trechos"] if t["de"] - 0.01 <= m < t["ate"] + 0.01), {"midias": {}})
    CORTES = []
    for c in json.load(open(P.path("cache/layouts.json"), encoding="utf-8"))["trechos"]:
        c = dict(c, midias=trecho_plano(c["de"], c["ate"]).get("midias", {}))
        CORTES.append(c)
    def nome_layout(lay, cod):
        # os jeitos que valem em todo estilo (Topo mesclado, Tela dividida: config.SEMPRE) vêm do layouts_universais.json
        # só com o nome_simples; o storyboard parava com KeyError 'nome' (2026-11-23, vídeo img-1238)
        return lay.get("nome") or lay.get("nome_simples") or cod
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
                return f'{lay.get("nome_simples") or lay.get("nome")} · {tema}'
        return lay.get("nome_simples") or lay.get("nome") or c["layout"]
    for t in CORTES:
        md = ", ".join(f'{k}: {os.path.basename(v if isinstance(v, str) else v["arquivo"])}' for k, v in t.get("midias", {}).items())
        mom.append((t["de"], t["ate"], f'{t["layout"]} . {nome_layout(LAY[t["layout"]], t["layout"])}', md,
                    " · ".join(origens.get(os.path.basename(v if isinstance(v, str) else v["arquivo"]), "") for v in t.get("midias", {}).values()).strip(" ·")))
if CADERNO:      # um cartão por folha (a troca do esquema é o corte que se vê), a abertura e o tempo sem folha
    import caderno as _cd
    E = P.edicao()
    mom = [(a, b, t, d, "") for a, b, t, d in _cd.momentos(E.get("caderno") or {}, E["duracao"])]
elif not LAYOUTS and os.path.exists(P.path("timeline.json")):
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
if not LAYOUTS and E.get("quadros_unidos"):    # estilos de cartões: os quadros dela falando que ela uniu viram um cartão
    import regras as _rg
    _q = [(u["de"], u["ate"]) for u in E["quadros_unidos"]]
    _fal = [m for m in mom if str(m[2]).startswith("Você falando") and not m[3]]
    _out = [m for m in mom if m not in _fal]
    mom = sorted(_out + _rg.juntar_unidos(sorted(_fal), _q))

# 4. quadros reais da composicao
_passo(2)
tempos = [round(min(b - 0.05, a + max(0.35, (b - a) * 0.4)), 2) for a, b, *_ in mom]
if CADERNO:      # a folha no fim do tempo dela: com todas as marcas à mão já desenhadas
    tempos = [round((a + b) / 2, 2) if str(t_).startswith("Documento") or b - a <= 0.7 else round(max(a + 0.35, b - 0.3), 2)
              for a, b, t_, *_ in mom]       # o documento no meio (no fim ele já está descendo)
# só tira de novo o quadro que mudou (Amanda, 2026-11-10): cada quadro fica em cache/quadros/<chave>.png; a chave junta
# o pedaço do vídeo daquele momento (cache/layouts.json -> chave), as legendas e textos que aparecem nele e o gerador
import hashlib
QC = P.path("cache/quadros")
os.makedirs(QC, exist_ok=True)
_lay_info = json.load(open(P.path("cache/layouts.json"), encoding="utf-8"))["trechos"] if LAYOUTS and os.path.exists(P.path("cache/layouts.json")) else []
_mt = lambda f: round(os.path.getmtime(f), 3) if os.path.exists(f) else None
import efeitos_visuais as _EV   # efeitos visuais nos quadros "Só você falando"
_GER = {k: E.get(k) for k in ("textos", "flash_branco", "final_preto", "legenda_posicao", "legendas_negativo", "titulo", "cards", "keywords",
                               "gancho", "palavras_chave")}   # gancho = título do amanda-dinamico (auditoria 2026-11-17)
_GER.update({"legenda": S.get("legenda"), "textos_padrao": S.get("textos"), "fonte": S.get("fonte"),
             "fonte_video": [P.fonte_video()[0], _mt(P.fonte_video()[0])], "cores_video": P.cores_video(),   # mudou a cor/fonte do vídeo: refaz o quadro
             "movimento": P.p.get("movimento"), "mov_js": _mt(os.path.join(AQUI, "movimento.js")),
             "cod": [_mt(os.path.join(AQUI, f)) for f in ("gerar.py", "gerar_layouts.py", "legenda_composta.py", "storyboard.py",
                                                       "gerar_narrado.py", "montar_narrado.py", "efeitos_visuais.py")],
             "ef_cod": sorted((f, _mt(os.path.join(_EV.PASTA, f))) for f in os.listdir(_EV.PASTA))
                       if os.path.isdir(_EV.PASTA) else []})
# a composição pelo CONTEÚDO, não pela data: o gerar.py reescreve o index.html a cada montagem, mesmo igual, e a data nova
# fazia todos os quadros dos padrões de cartões serem tirados de novo (Amanda, 2026-11-17: "lógica burra")
def _video_da_comp():
    """a data do vídeo que a composição toca (o aroll_som.mp4 só troca o som: vale a do vídeo-base dele)."""
    h_ = open(P.path("composicao/index.html"), encoding="utf-8").read()
    import re as _re
    m_ = _re.search(r'id="aroll"[^>]*src="assets/([^"]+)"', h_) or _re.search(r'src="assets/([^"]+)"[^>]*id="aroll"', h_)
    nome = m_.group(1) if m_ else None
    if nome == "aroll_som.mp4":
        try:
            sj = json.load(open(P.path("cache/som.json"), encoding="utf-8"))
            return [sj.get("base"), sj.get("base_mtime")]
        except (OSError, ValueError):
            pass
    return [nome, _mt(os.path.join(P.assets, nome)) if nome else None]
# a página SEM os efeitos visuais (2026-11-30, "eu mudei POUQUISSIMA COISA NO STORYBOARD, nao precisa remontar tudo!"):
# um efeito num quadro mudava a impressão da página inteira e refazia os 66 quadros; cada quadro já leva os SEUS efeitos
# na chave ("ef"), então só os quadros com efeito mudam
_COMP_H = hashlib.sha1(_EV._sem_efeitos(open(P.path("composicao/index.html"), encoding="utf-8").read()).encode()
                       + json.dumps(_video_da_comp()).encode()).hexdigest() if os.path.exists(P.path("composicao/index.html")) else None
def _chave_q(tq):
    seg = next((x.get("chave") for x in _lay_info if x["de"] - 0.001 <= tq < x["ate"] + 0.001), None)
    legs = [l for l in E.get("legendas", []) if W[l[1]]["s"] - 0.5 <= tq <= W[min(l[2], len(W) - 1)]["e"] + 0.6] if W else []
    efs = [[x.get("id"), x.get("de"), x.get("ate"), x.get("params")] for x in E.get("efeitos_visuais") or []
           if isinstance(x, dict) and x.get("de", 0) - 0.05 <= tq <= x.get("ate", 0) + 0.05]       # efeitos visuais (motor/efeitos_visuais.py)
    d_ = {"t": tq, "seg": seg, "legs": legs, "ger": _GER, "comp": None if seg else _COMP_H, "ef": efs}
    return hashlib.sha1(json.dumps(d_, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:20]
_chaves = [_chave_q(tq) for tq in tempos]
_faltam = [i for i, k in enumerate(_chaves) if not os.path.exists(os.path.join(QC, k + ".png"))]
os.makedirs(os.path.join(OUT, "q"), exist_ok=True)
if _faltam:
    # os quadros saem em grupos ao mesmo tempo, cada grupo num navegador (Amanda, 2026-11-22: "OTIMIZAR TUDO, sem perder
    # qualidade"): um só navegador fotografava os 66 quadros do C0290 um por um (~1,5 min). regras.grupos_quadros decide
    # quantos (menos memória = menos grupos); cada grupo na sua pasta, os arquivos voltam pro quadro certo pela ordem.
    import regras as _rq
    _grupos = _rq.grupos_quadros(_faltam)
    _procs = []
    for g, idx in enumerate(_grupos):
        _tmpq = P.path(f"cache/quadros_novos{g}")
        shutil.rmtree(_tmpq, ignore_errors=True)
        _procs.append((idx, _tmpq, subprocess.Popen(
            [*hyperframes(), "snapshot", "--at", ",".join(str(tempos[i]) for i in idx), "--no-end",
             "--describe", "false", "-o", _tmpq, "--timeout", "20000"],
            cwd=P.path("composicao"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)))
    for idx, _tmpq, _pr in _procs:
        _out = _pr.communicate()[0]
        if _pr.returncode:
            raise subprocess.CalledProcessError(_pr.returncode, "hyperframes snapshot", _out)
        _novos = _rq.ordem_quadros(os.listdir(_tmpq))      # pelo número: "frame-100" depois do "frame-99"
        for i, f in zip(idx, _novos):
            shutil.copy(os.path.join(_tmpq, f), os.path.join(QC, _chaves[i] + ".png"))
        shutil.rmtree(_tmpq, ignore_errors=True)
import regras as _rqp
for i, (k, tq) in enumerate(zip(_chaves, tempos)):   # a página recebe o quadro pequeno (regras.gravar_quadro_pagina)
    _rqp.gravar_quadro_pagina(os.path.join(QC, k + ".png"), os.path.join(OUT, "q", f"frame-{i:03d}-at-{tq}s.jpg"))
for f in os.listdir(QC):          # quadros que não são mais usados saem
    if f[:-4] not in _chaves:
        os.remove(os.path.join(QC, f))
print(f"quadros: {len(_faltam)} novos, {len(tempos) - len(_faltam)} reaproveitados")
pngs = sorted(f for f in os.listdir(os.path.join(OUT, "q")) if f.startswith("frame-"))

# 4b. dados pra PÁGINA DO VÍDEO (aba Storyboard): cartões em português claro, sem código técnico
def aviso_simples(l):        # porta única: regras.aviso_claro (Amanda, 2026-11-18)
    import regras as _r
    return _r.aviso_claro(l, "storyboard")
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
# miniatura dela sem zoom de cada cartão (os botões de zoom da página): guardada em cache/bases/ com o segundo e o vídeo
# cortado no nome (a pasta storyboard/ é refeita a cada vez) e só refeita quando um dos dois muda; as que faltam saem 6
# de cada vez (Amanda, 2026-11-22: "OTIMIZAR TUDO, sem perder qualidade": eram 47 ffmpeg um por um a cada atualização,
# ~23 s, até no preview em que nada mudou)
from concurrent.futures import ThreadPoolExecutor as _TPE
_EX_BASE = _TPE(6)
_BASES_DIR = P.path("cache/bases")
os.makedirs(_BASES_DIR, exist_ok=True)
_AROLL = os.path.join(P.assets, "aroll.mp4")
_AROLL_ID = f"{os.path.getmtime(_AROLL):.0f}-{os.path.getsize(_AROLL)}" if os.path.exists(_AROLL) else "x"
_BASE_JOBS, _BASES_USADAS = [], set()


def _base_jpg(tq, base):
    """a miniatura sem zoom do segundo tq em `base` (storyboard/q/...): copiada do cache, ou feita e guardada."""
    guard = os.path.join(_BASES_DIR, f"{tq:.2f}_{_AROLL_ID}.jpg")
    _BASES_USADAS.add(os.path.basename(guard))

    def fazer():
        if not os.path.exists(guard):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{tq:.2f}", "-i", _AROLL, "-frames:v", "1",
                            "-vf", "scale=300:-2", guard + ".parte.jpg"], capture_output=True, stdin=subprocess.DEVNULL)
            if os.path.exists(guard + ".parte.jpg"):
                os.replace(guard + ".parte.jpg", guard)
        if os.path.exists(guard):
            shutil.copy(guard, P.path(base))
    if os.path.exists(guard):
        fazer()
    else:
        _BASE_JOBS.append(_EX_BASE.submit(fazer))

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
        dd = {"n": n + 1, "de": t["de"], "ate": t["ate"], "titulo": _tit(t["de"], t["ate"], titulo_corte(t)),
              "midias": meds, "fala": fala(t["de"], t["ate"]).replace(" / ", " "),
              "quadro": f"storyboard/q/{png}", "avisos": list(_AV_Q[n])}
        if E.get("efeitos_sonoros"):      # sons deste cartão (do montar_layouts -> cache/efeitos.json)
            _efs = json.load(open(P.path("cache/efeitos.json"), encoding="utf-8")) if os.path.exists(P.path("cache/efeitos.json")) else []
            dd["sons"] = [e["som"] for e in _efs if t["de"] - 0.01 <= e["t"] < t["ate"] - 0.01]
        if t["layout"] in ("B1", "B3"):   # B3 (frase de impacto) também mostra os zooms, com o forte marcado (Amanda, 2026-11-11)
            # quadro dela sem zoom (miniaturas dos botões de zoom na página) + centro do rosto (o zoom é em volta dele)
            base = f"storyboard/q/base-{n + 1:02d}.jpg"
            _base_jpg(tempos[n], base)
            _zz = _zoom(t)
            if t["layout"] == "B3":
                _zz["corte"] = "forte"
            dd["so_falando"] = t["layout"] == "B1"     # efeitos só aqui (motor/efeitos_visuais.py)
            dd.update({"titulo": "Você falando · frase de impacto" if t["layout"] == "B3" else "Você falando", "zoom": _zz,
                       "foco": _foco(t["de"], t["ate"]),
                       "base": base})
        dados.append(dd)
else:
    ZOOM_CARTOES = ("Você falando", "Palavra-chave", "Gancho", "Texto atras")
    from config import layouts_de as _lde
    _LZ = {l["codigo"]: l for g in ("bases", "insercao") for l in _lde(S).get(g, [])}

    def zoom_no_cartao(a, b):
        """cartão com foto também tem zoom (Amanda, 2026-11-17: "inclua!"): a foto e a legenda seguem o queixo ampliado
        (montar_layouts.rosto_zoom; no cartão do padrão, o gerar.py já mede o rosto com o zoom). Fora: jeito em que ela
        não aparece (tela inteira), em que ela desliza (Topo/Embaixo maior) e animação de tela inteira ou com recorte."""
        c = next((c for c in E.get("cards") or [] if isinstance(c, dict) and abs(c["de"] - a) < 0.05), None)
        if not c or c.get("jeito") == "B1":
            return False
        j = c.get("jeito")
        if j:
            L = _LZ.get(j) or {}
            if L.get("painel") or L.get("mesclado") or not any(k.get("tipo") == "pessoa" for k in L.get("camadas", [])):
                return False
        return c.get("animacao") not in ("mural", "faixas", "orbita")
    for n, ((a, b, tipo, det, orig), png) in enumerate(zip(mom, pngs)):
        _tb = {os.path.basename(k): v for k, v in titulos.items() if v}      # o nome da foto, nunca o do arquivo
        dd = {"n": n + 1, "de": a, "ate": b, "titulo": _tit(a, b, tipo), "midias": [_tb.get(det, det)] if det else [], "fala": fala(a, b),
              "quadro": f"storyboard/q/{png}", "avisos": list(_AV_Q[n])}
        if E.get("efeitos_sonoros"):      # sons deste cartão em todo padrão (motor/som.py -> cache/efeitos.json; 2026-11-17)
            _efs = json.load(open(P.path("cache/efeitos.json"), encoding="utf-8")) if os.path.exists(P.path("cache/efeitos.json")) else []
            dd["sons"] = [e["som"] for e in _efs if a - 0.01 <= e["t"] < b - 0.01]
        # zoom em todo cartão em que ela aparece inteira, sem foto por cima (Amanda, 2026-11-17: "por que não apareceram
        # as opções de zoom em todos os quadros?"): só falando, palavra-chave, título e texto atrás. Cartão com foto não:
        # a foto é posicionada pelo rosto dela parado (o gerar.py e a montagem dos momentos tiram o zoom ali).
        dd["so_falando"] = tipo.startswith("Você falando")     # efeitos só aqui (motor/efeitos_visuais.py)
        if tipo.startswith(ZOOM_CARTOES) or zoom_no_cartao(a, b):
            # zoom em todo padrão (Amanda, 2026-11-17, item 10): sem, médio, forte (+ o do padrão, se for outro) e animado
            from config import niveis_zoom
            _nv = niveis_zoom(S)
            _m_ = (a + b) / 2
            _ff = next((f for f in E.get("zooms_forcados") or [] if f["de"] - 0.01 <= _m_ < f["ate"] + 0.01), None)
            _auto = any(x <= _m_ < y for x, y, *_ in ((E.get("zoom") or {}).get("trechos") or []))
            _ze = (S.get("zoom") or {}).get("escala") or 1.0
            _cauto = "sem" if not _auto or _ze <= 1.001 else ("padrao" if "padrao" in _nv else min(("medio", "forte"), key=lambda k: abs(_nv[k] - _ze)))
            base = f"storyboard/q/base-{n + 1:02d}.jpg"
            _base_jpg(_m_, base)
            dd.update({"zoom": {"corte": (_ff or {}).get("corte") or _cauto, "animado": (_ff or {}).get("animado") or "sem", "niveis": _nv},
                       "foco": _foco(a, b), "base": base})
        dados.append(dd)
for _j in _BASE_JOBS:      # as miniaturas sem zoom que estavam saindo
    _j.result()
_EX_BASE.shutdown()
for dd in dados:
    if dd.get("base") and not os.path.exists(P.path(dd["base"])):
        dd["base"] = None                 # não saiu: tenta de novo na próxima vez
for _f in os.listdir(_BASES_DIR):         # as que não servem mais (outro corte, outro segundo) saem
    if _f not in _BASES_USADAS:
        os.remove(os.path.join(_BASES_DIR, _f))
for dd in dados:    # quadro que ela uniu (2026-11-18): a página mostra "quadros unidos · separar"
    _u = next((u for u in E.get("quadros_unidos") or [] if u["de"] - 0.06 <= dd["de"] and dd["ate"] <= u["ate"] + 0.06), None)
    if _u:
        dd["unido"] = {"de": _u["de"], "ate": _u["ate"]}
leve = None
if LAYOUTS and os.path.exists(os.path.join(P.assets, "aroll_comp.mp4")):   # versão leve (540p) pra tocar rápido na página
    leve = "composicao/assets/aroll_comp_leve.mp4"
    if not os.path.exists(P.path(leve)) or os.path.getmtime(P.path(leve)) < os.path.getmtime(os.path.join(P.assets, "aroll_comp.mp4")):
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
            dd["avisos"].append(f"{dd['ate'] - dd['de']:.0f} s sem trocar de imagem (de {int(dd['de'] // 60)}:{int(dd['de'] % 60):02d}) — o estilo pede no máximo {mx_img:.0f} s")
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
    # "Não, só eu falando" nas Escolhas: ela escolheu não ter mídias, então não é aviso (Amanda, 2026-11-29)
    so_falando = any(isinstance(q, dict) and q.get("id") == "midias" and q.get("resposta") == "nao"
                     for q in (_pn.get("plano") or {}).get("perguntas") or [])
    if mx_seg[0] > lim_seg + 0.5 and not so_falando:
        gerais.append(f"De {fmt(mx_seg[1])} a {fmt(mx_seg[2])} são {mx_seg[0]:.0f} s seguidos só você falando (o estilo pede até {lim_seg:.0f} s): "
                      "faltam mídias nesse trecho — os cortes de zoom já ajudam, mas não substituem.")
    if tot / E["duracao"] > lim_fr + 0.02 and not so_falando:
        gerais.append(f"Você só falando em {100 * tot / E['duracao']:.0f}% do vídeo (o estilo pede ~{100 * lim_fr:.0f}%): faltam mídias.")
usa_recorte = LAYOUTS and any(LAY.get(t["layout"], {}).get("recorte") for t in E["trechos"])
from config import audio_de as _audio_de       # som em todo padrão (2026-11-17): as regras do padrão ou as universais
_SONS = sorted(__import__("efeitos_sonoros").arquivos((_audio_de(S).get("efeitos_sonoros") or {}).get("biblioteca", "_audio/efeitos"))) \
    if E.get("efeitos_sonoros") else []
gerais = list(dict.fromkeys(gerais))
for _p in _rg.avisos_com_problema(dados, gerais):     # o painel.py pronto recusa liberar enquanto houver
    print("[avisos] ATENÇÃO " + _p)
_EFC = _EV.catalogo()
for _d in dados:        # o efeito aplicado no quadro (a página mostra o nome; clicar no quadro toca ele em movimento)
    _ef = next((x for x in E.get("efeitos_visuais") or [] if isinstance(x, dict)       # aparece pelo menos 0,3 s no quadro
                and min(_d["ate"], x.get("ate", 0)) - max(_d["de"], x.get("de", 0)) >= 0.3), None)
    if _ef:
        _d["efeito"] = (_EFC.get(_ef.get("id")) or {}).get("nome") or _ef.get("id")
        _d["efeito_id"] = _ef.get("id")
        _d["efeito_params"] = _ef.get("params") or {}    # os campos que estão no vídeo (a página mostra e compara)
    if _d.get("so_falando") and _EV.no_titulo(E, _d["de"], _d["ate"]):
        _d["ef_titulo"] = True   # com o título do vídeo na tela não entra efeito: a fileira diz isso no lugar das opções
    elif _d.get("so_falando"):   # a fileira "Efeitos" toca o efeito na hora: o lugar fora do rosto e o texto padrão
        _cx = _EV.caixa(P, _d["de"], _d["ate"])
        if _cx[3] - _cx[1] < _EV.ALTURA_MIN:
            _d["ef_sem_espaco"] = True   # o zoom deixa pouco espaço fora do rosto: a fileira diz isso (2026-12-01)
        else:
            _d["caixa_efeito"], _d["ef_texto"] = _cx, _EV.texto_padrao(_d.get("fala", ""))
_EFD = [e for e in _EV.para_pagina()
        if not (e["precisa_recorte"] and P.p.get("padrao") == "amanda-dinamico")]   # o recorte do estilo Amanda é do motor dele
json.dump({"momentos": dados, "avisos_gerais": gerais, "sons_disponiveis": _SONS, "efeitos_disponiveis": _EFD, "rascunho": False,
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
    # storyboard novo (refeito depois de comentários): o preview de antes não vale mais — a aba Preview volta a esperar
    # a aprovação do storyboard novo (auditoria 2026-11-17: ela via "Aprovar o vídeo" de um storyboard não aprovado)
    for _f in ("composicao/preview.json", "composicao/preview.mp4"):
        if os.path.exists(P.path(_f)):
            os.remove(P.path(_f))
    marcar(P.dir, "storyboard", "Storyboard pronto pra você ver", conferir="conferindo cada quadro",
           manter_aprovacao="--manter-aprovacao" in sys.argv)   # chamado pelo preview.py: as escolhas dela, já aprovadas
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
<div class="tp">{esc(_tit(a, b, tipo))}</div><div class="det">{esc(det)}</div>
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
    subprocess.run([*hyperframes(), "snapshot", ".", "--at", "0.5", "--no-end", "--describe", "false",
                    "-o", "folha", "--timeout", "20000"], cwd=OUT, capture_output=True, check=True)
    nome = "storyboard.jpg" if pg == 1 else f"storyboard_{pg}.jpg"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(OUT, "folha", "frame-00-at-0.5s.png"),
                    "-vf", "scale=1600:-2", "-q:v", "3", os.path.join(OUT, nome)], check=True)
    shutil.rmtree(os.path.join(OUT, "folha"))
print(f"storyboard: {len(cards)} momentos em {len(paginas)} folha(s), {len(avisos)} alerta(s) -> {os.path.join(OUT, 'storyboard*.jpg')}")
