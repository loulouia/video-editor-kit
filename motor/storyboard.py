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
from config import Projeto, HYPERFRAMES_VERSION, hyperframes

AQUI = os.path.dirname(os.path.abspath(__file__))
P = Projeto(sys.argv[1])
import legenda_divide as LD
LD.no_projeto(P)   # bloco simples nunca passa de legenda.palavras_max (Amanda, 2026-11-12)
E = P.edicao(); S = P.S; M = P.M


def _gravar_E(E_):
    """o plano gravado sob a trava e de uma vez só (2026-12-03: eram 5 gravações sem trava; um Salvar e refazer ou outro
    script ao mesmo tempo podia achar o arquivo pela metade)."""
    import json_seguro
    with json_seguro.trava(P.path("edicao.json")):
        json_seguro.gravar(P.path("edicao.json"), E_)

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
_tit_editor = " ".join((E.get("titulo") or {}).get("linhas") or []).strip()
if "--atualizar" not in sys.argv and _gq and _gq[0].get("resposta") == "sem" and _tit_editor and \
        _tit_editor == (_pl.get("titulo_aplicado") or "").strip():
    E.pop("titulo", None)            # o título que o editor pôs das Escolhas sai sozinho quando ela troca pra "Sem título"
    _gravar_E(E)
    import json_seguro as _js0
    with _js0.editar(P.path("painel.json")) as _d0:
        _d0.setdefault("plano", {}).pop("titulo_aplicado", None)
    _pl.pop("titulo_aplicado", None)
if "--atualizar" not in sys.argv and _gq and _gq[0].get("resposta") == "sem" and \
        "".join((E.get("titulo") or {}).get("linhas") or []).strip():
    sys.exit("PARADO: ela escolheu \"Sem título\" na aba Escolhas, mas o edicao.json tem título do começo. Tirar o \"titulo\" "
             "do edicao.json antes do storyboard.")
# O TÍTULO ESCOLHIDO NAS ESCOLHAS ENTRA SOZINHO (Amanda, 2026-12-09: o título que ela escolhia nunca entrava e o Claude
# escrevia à mão, vídeo após vídeo). Vale nos vídeos novos: vídeo que já passou do storyboard sem ele fica como está
# (decisão dela); o título que ela mudou no Ajuste fino depois nunca é trocado; o estilo sem título do começo, o Narrado e
# o Caderno (que têm o deles) ficam de fora. O que ela digitou sai como ela escreveu (como_escrito).
from painel import titulo_a_aplicar as _taplicar, titulo_escolhido as _tesc
from config import cartoes_visuais as _cvis
if "--atualizar" not in sys.argv and _cvis(S)["titulo"] and S.get("modo") not in ("narrado", "caderno"):
    _novo, _dela, _marcar = _taplicar(_pl, " ".join((E.get("titulo") or {}).get("linhas") or []),
                                      os.path.exists(P.path("storyboard", "momentos.json")))
    if _novo:
        _T = {"de": 0.0, "ate": round(min(4.0, float(E.get("duracao") or 4.0)), 3), "linhas": [_novo]}
        if _dela:
            _T["como_escrito"] = True
        E["titulo"] = _T
        _gravar_E(E)
        print(f"título do começo: \"{_novo}\" (o escolhido nas Escolhas)")
    if _marcar:
        import json_seguro as _js
        with _js.editar(P.path("painel.json")) as _d:
            _d.setdefault("plano", {})["titulo_aplicado"] = _tesc(_pl)[0]
# estilo com legenda composta sem nenhuma palavra grande (Amanda, 2026-12-01): o Claude marca antes (config.falta_palavra_grande)
from config import falta_palavra_grande as _fpg
if "--atualizar" not in sys.argv and _fpg(S, E) and not __import__("config").sem_legenda(P):   # sem legenda: não pede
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
# Amanda 2026-11-11): o motor/aplicar_midias.py aplica no plano, em todo estilo (layout do trecho = o escolhido; mídia no
# lugar do layout novo; "B1" = o trecho fica só ela falando). Se algum não estiver aplicado, para aqui (aplicar_midias.jeito_aplicado).
if os.path.exists(P.path("midias.json")) and S.get("modo") != "caderno":
    import aplicar_midias as _am
    _fe = []
    for L in json.load(open(P.path("midias.json"), encoding="utf-8")).get("lugares", []):
        if not _am.jeito_aplicado(E, L):
            _c = L["estilo_escolhido"]
            _nm = next((e.get("nome") for e in (L.get("estilos") or []) if e.get("codigo") == _c), _c)
            _fe.append(f"{int(L['de'] // 60)}:{int(L['de'] % 60):02d}: trocar o jeito de mostrar por \"{_nm}\" (rodar motor/aplicar_midias.py)")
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
            # a foto ou o vídeo que ELA mandou fica em "local" (2026-12-09): a cópia do vídeo tem o nome do aplicar_midias
            _esp = "img/" + o["arquivo"] if o.get("arquivo") else _am.nome_do_envio(o) if o.get("local") else None
            if not (L.get("escolha") == _tm["opcao"] and _esp and _esp in _arqs):
                _faltam.append(f"quadro {_n}: trocar a mídia por \"{_tm.get('titulo', '')}\" (marcar no midias.json com o "
                               f"\"arquivo\", baixar se precisar e pôr no trecho do edicao.json)")
        if _t.get("layout") and _tre.get("layout") != _t["layout"]["layout"]:
            _faltam.append(f"quadro {_n}: trocar o jeito de mostrar por \"{_t['layout'].get('nome', '')}\" (layout do trecho no edicao.json "
                           f"E o estilo_escolhido do lugar no midias.json, como na aba Mídias, depois aplicar_midias.py)")
    if _faltam:
        sys.exit("PARADO: ela escolheu outras opções que ainda não foram aplicadas:\n  " + "\n  ".join(_faltam))

# UM CARD SÓ (Amanda, 2026-12-08: "Um card só, na hora"): os quadros que ela uniu aparecem na página como um quadro só,
# com o número do primeiro; o zoom, os sons e o efeito escolhidos nele valem no trecho unido inteiro. Os quadros de antes
# (por número), com o primeiro de cada união esticado até o fim dela e os outros fora.
def _momentos_antes():
    ms = json.load(open(P.path("storyboard/momentos.json"), encoding="utf-8"))["momentos"]
    _sb = _pn.get("storyboard") or {}
    _sep = _sb.get("separar") or []
    us = [u for u in (_sb.get("unir") or []) + (E.get("quadros_unidos") or [])
          if not any(abs(s_["de"] - u["de"]) < 0.06 for s_ in _sep)]
    out = {}
    for m in ms:
        u = next((u for u in us if u["de"] - 0.06 <= m["de"] and m["ate"] <= u["ate"] + 0.06), None)
        p = next(reversed(out.values()), None) if out else None      # o de logo antes, como na página (juntarSB)
        if p is not None and not (u and p.get("_u") is u and abs(p["ate"] - m["de"]) < 0.35):
            p = None
        _fala = lambda x: not x.get("midias") and str(x.get("titulo", "")).startswith("Você falando")   # a conta da página (semMidiaSB)
        if p and _fala(m) and _fala(p):
            p["ate"] = max(p["ate"], m["ate"])
            p["fala"] = (p.get("fala", "") + " " + m.get("fala", "")).strip()
            continue
        out[str(m["n"])] = dict(m, _u=u)
    return out

# zoom escolhido por ela no storyboard anterior (painel.json -> storyboard.zooms, por número do quadro): vira
# "zooms_forcados" no edicao.json (por tempo, só naquele trecho) antes de refazer — o motor respeita a escolha dela
_zs = (_pn.get("storyboard") or {}).get("zooms") or {}
if _zs and os.path.exists(P.path("storyboard/momentos.json")):
    _ant = _momentos_antes()
    _fz = E.get("zooms_forcados", [])
    for _n, _z in _zs.items():
        _m = _ant.get(str(_n))
        if _m:
            _fz = [f for f in _fz if not (f["de"] < _m["ate"] - 0.01 and f["ate"] > _m["de"] + 0.01)]
            _fz.append(dict({k: v for k, v in _z.items() if k in ("corte", "animado")}, de=_m["de"], ate=_m["ate"]))
    E["zooms_forcados"] = sorted(_fz, key=lambda f: f["de"])
    _gravar_E(E)
    print(f"zoom escolhido por ela aplicado em {len(_zs)} quadro(s) (edicao.json -> zooms_forcados)")

# QUADROS UNIDOS (Amanda, 2026-11-18): no storyboard ela une quadros vizinhos dela falando, SEM mídia (painel.json ->
# storyboard.unir / separar, por tempo). Viram edicao.json -> "quadros_unidos": um corte só, sem troca de zoom entre eles
# (o montar_layouts.py não corta dentro, em todo estilo).
# Quadro com mídia não se une aqui: é na aba Mídias (unir momentos).
_su = (_pn.get("storyboard") or {})
# a união dela em que entrou uma imagem depois (regras.unioes_que_valem) sai pelo mesmo caminho do "desfazer a união":
# o zoom e a aba Mídias voltam como eram (2026-12-08, "pode seguir com cautela e inteligencia")
import regras as _rgs
_qu0 = E.get("quadros_unidos") or []
_auto_sep = [u for u in _qu0 if u not in _rgs.unioes_que_valem(_qu0, E.get("trechos"))]
if _auto_sep:
    print(f"{len(_auto_sep)} união(ões) desfeita(s): entrou uma imagem dentro depois de unir")
if _su.get("unir") or _su.get("separar") or _auto_sep:
    _qu, _fz = list(E.get("quadros_unidos") or []), list(E.get("zooms_forcados") or [])
    _cruza = lambda x, y: x["de"] < y["ate"] - 0.01 and x["ate"] > y["de"] + 0.01
    for _s in list(_su.get("separar") or []) + _auto_sep:
        _qu = [u for u in _qu if not _cruza(u, _s)]
        _fz = [f for f in _fz if not (f.get("uniao") and _cruza(f, _s))]
    for _u in _su.get("unir") or []:
        _novo = {"de": round(_u["de"], 3), "ate": round(_u["ate"], 3), "so_fala": True}    # a página só une quadros dela falando
        if not _rgs.unioes_que_valem([_novo], E.get("trechos")):
            continue          # já tem imagem dentro: não vale (sai como no desfazer)
        if isinstance(_u.get("zoom"), dict):      # o zoom do primeiro quadro na hora de unir (a página)
            _novo["zoom"] = {k: v for k, v in _u["zoom"].items() if k in ("corte", "animado")}
        _qu = [u for u in _qu if not _cruza(u, _novo)] + [_novo]
    E["quadros_unidos"] = sorted(_qu, key=lambda u: u["de"])
    E["zooms_forcados"] = sorted(_fz, key=lambda f: f["de"])
    if not E["quadros_unidos"]:
        E.pop("quadros_unidos")
    _gravar_E(E)
    print(f"quadros unidos: {len(E.get('quadros_unidos') or [])} (edicao.json -> quadros_unidos)")

# a aba Mídias também (2026-12-08, "Um card só, na hora"): os momentos "só você falando" ainda sem nada dela (sem mídia,
# comentário ou jeito) dentro de um trecho unido viram um momento só, pra ela pôr uma mídia no trecho inteiro; o
# "desfazer a união" devolve os de antes
if os.path.exists(P.path("midias.json")) and S.get("modo") != "narrado" and (E.get("quadros_unidos") or _su.get("separar") or _auto_sep):
    import json_seguro as _JS
    from config import mmss as _mmss
    import regras as _rgu
    with _JS.editar(P.path("midias.json"), {}) as _mj:
        _Wu = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8")) if os.path.exists(P.path("transcricao/aroll.words.json")) else []
        _mj["lugares"] = _rgu.lugares_unidos(_mj.get("lugares"), E.get("quadros_unidos"), list(_su.get("separar") or []) + _auto_sep, _mmss,
                                             lambda a, b: " ".join(w["w"] for w in _Wu if a - 0.01 <= w["s"] < b - 0.01).strip())

# QUADROS DIVIDIDOS (Amanda, 2026-12-02: "precisa ter a opção de separar quadros por meio das legendas"; motor/divisoes.py):
# ela clica entre duas palavras quaisquer de um quadro dela falando, sem mídia (painel.json -> storyboard.dividir, com o
# ponto de cada corte e o zoom do quadro; storyboard.desfazer_divisao). Viram edicao.json -> "divisoes"; o plano, a
# legenda e o efeito que atravessam o ponto se dividem (divisoes.aplicar, que roda de novo a cada storyboard, pra valer
# também depois de o plano ou a legenda serem refeitos). A parte nova vem com o mesmo zoom (decisão dela). Nada sai do
# vídeo nem do som: só a imagem troca de corte, no silêncio entre as duas palavras.
import divisoes as _DV
_WDV = None
if _su.get("dividir") or _su.get("desfazer_divisao") or E.get("divisoes"):
    import voz as _vz
    _WDV = _vz.alinhar(P, json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8")))
    for _t in _su.get("desfazer_divisao") or []:
        _novos = [d.get("lugar_novo") for d in E.get("divisoes") or [] if abs(float(d["t"]) - float(_t)) < 0.02 and d.get("lugar_novo")]
        _DV.desfazer(E, float(_t))
        if _novos and os.path.exists(P.path("midias.json")):      # o momento novo da aba Mídias sai junto
            import json_seguro as _JS
            with _JS.editar(P.path("midias.json"), {}) as _mj:
                _fim = {l.get("dividido_de"): l.get("ate") for l in _mj.get("lugares") or [] if l.get("id") in _novos}
                _mj["lugares"] = [l for l in _mj.get("lugares") or [] if l.get("id") not in _novos]
                for _l in _mj["lugares"]:            # o momento de antes volta ao tamanho dele: até o fim do novo
                    if _l.get("id") in _fim and isinstance(_fim[_l["id"]], (int, float)):
                        _l["ate"] = _fim[_l["id"]]
    for _d in _su.get("dividir") or []:
        _ts = [round(float(_t), 3) for _t in _d.get("cortes") or [] if isinstance(_t, (int, float))
               and _d["de"] + _DV.MIN_PARTE - 0.05 <= float(_t) <= _d["ate"] - _DV.MIN_PARTE + 0.05]
        _img = _d.get("imagem") if isinstance(_d.get("imagem"), dict) else None
        if _img and _ts:                       # quadro com foto: um corte só, e a imagem da 2ª parte (motor/divisoes.py)
            _ts = _ts[:1]
            _nd = {"t": _ts[0], "imagem": _img}
            if _img.get("tipo") == "buscar" and os.path.exists(P.path("midias.json")):     # um momento novo na aba Mídias
                import json_seguro as _JS
                _lg = (_DV.midia_do_quadro(E, _d["de"], _d["ate"]) or {}).get("lugar")
                with _JS.editar(P.path("midias.json"), {}) as _mj:
                    _base = next((l for l in _mj.get("lugares") or [] if l.get("id") == _lg), None)
                    if _base:
                        _id = f"{_lg}d{int(round(_ts[0] * 100))}"
                        _Wr = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
                        _tx = _DV.textos_da_legenda(E.get("legendas"))
                        _f2 = " ".join(_tx.get(k, _Wr[k]["w"]) for k in _DV.palavras_no(_Wr, _ts[0], _d["ate"]))
                        _nl = {k: v for k, v in _base.items() if k not in ("escolha", "escolhas", "uniao", "oculto_por", "veio_de",
                               "nota", "nota_atendida", "animacao", "de0", "ate0", "fala0", "parte_de", "quadro", "quadro_chave",
                               "recorte", "recorte_cheio", "leg")}
                        _tm = lambda x: f"{x:.1f}".replace(".", ",")
                        _nl.update(id=_id, de=_ts[0], ate=_d["ate"], opcoes=[], dividido_de=_lg, fala=_f2,
                                   tempo=f"{_tm(_ts[0])}–{_tm(_d['ate'])} s",
                                   nota="opções novas pra 2ª parte do quadro que ela dividiu")
                        _base["ate"] = _ts[0]      # o momento de antes termina no corte (ao desfazer, volta até o fim do novo)
                        _mj["lugares"] = [l for l in _mj["lugares"] if l.get("id") != _id] + [_nl]
                        _nd["lugar_novo"] = _id
            E["divisoes"] = [x for x in E.get("divisoes") or [] if abs(float(x["t"]) - _ts[0]) >= 0.02] + [_nd]
        for _t in ([] if _img else _ts):
            if not any(abs(float(x["t"]) - _t) < 0.02 for x in E.get("divisoes") or []):
                E.setdefault("divisoes", []).append({"t": _t})
        for _b in ((_d["de"], _d["ate"]) if _ts and not _img else ()):     # as pontas do quadro ficam presas: dividir só acrescenta um corte
            if 0.05 < _b < E.get("duracao", 1e9) - 0.05 and not any(abs(float(x["t"]) - _b) < 0.02 for x in E.get("divisoes") or []):
                E.setdefault("divisoes", []).append({"t": round(float(_b), 3), "borda": _ts[0]})
        _z = _d.get("zoom") or {}
        # a parte nova vem com o mesmo zoom (decisão dela): o zoom do quadro vale no tempo todo dele; o zoom automático
        # (zooms dinâmicos) sai dali; o que ela mesma escolheu nesse quadro continua valendo
        if _ts and _z and not any(f["de"] < _d["ate"] - 0.01 and f["ate"] > _d["de"] + 0.01 and not f.get("dinamico")
                                  for f in E.get("zooms_forcados") or []):
            E["zooms_forcados"] = [f for f in E.get("zooms_forcados") or []
                                   if not (f.get("dinamico") and f["de"] < _d["ate"] - 0.01 and f["ate"] > _d["de"] + 0.01)]
            E["zooms_forcados"].append({"de": _d["de"], "ate": _d["ate"], "corte": _z.get("corte") or "sem",
                                        "animado": _z.get("animado") or "sem", "divisao": True})
            E["zooms_forcados"].sort(key=lambda f: f["de"])
    _falta_dv = []
    for _x in E.get("divisoes") or []:        # a imagem da 2ª parte: a cópia guardada da opção (ou a que ela escolheu na
        _im = _x.get("imagem") or {}            # aba Mídias pro momento novo) vai pro vídeo; sem cópia, o storyboard espera
        if _im.get("tipo") not in ("opcao", "buscar") or _x.get("arquivo"):
            continue
        _lug, _k = (_im.get("lugar"), _im.get("opcao")) if _im["tipo"] == "opcao" else (_x.get("lugar_novo"), None)
        if _im["tipo"] == "buscar" and _lug and os.path.exists(P.path("midias.json")):
            _k = next((l.get("escolha") for l in json.load(open(P.path("midias.json"), encoding="utf-8"))["lugares"] if l.get("id") == _lug), None)
        _a = _DV.arquivo_da_opcao(P, _lug, _k) if _k is not None else None
        if _a:
            _x["arquivo"] = _a
        else:
            _q = f"{int(_x['t'] // 60)}:{int(_x['t'] % 60):02d}"
            _falta_dv.append(f"{_q}: a 2ª parte do quadro dividido pede opções novas (momento {_lug} da aba Mídias: buscar pelo "
                             f"midias_pedidos.py e ela escolhe e envia)" if _im["tipo"] == "buscar" else
                             f"{_q}: baixar a opção {_k} do momento {_lug} (a 2ª parte do quadro dividido)")
    if E.get("divisoes") and os.path.exists(P.path("midias.json")) and S.get("modo") != "narrado":   # a aba Mídias também
        import json_seguro as _JS
        from config import mmss as _mmss
        _Wd = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
        with _JS.editar(P.path("midias.json"), {}) as _mj:
            _fala = lambda a, b: " ".join(_Wd[k]["w"] for k in _DV.palavras_no(_Wd, a, b))
            _mj["lugares"] = _DV.na_aba_midias(_mj.get("lugares"), E["divisoes"], _fala, _mmss)
    if E.get("divisoes"):
        E["divisoes"].sort(key=lambda d: d["t"])
        _DV.aplicar(E, _WDV)
    _gravar_E(E)
    print(f"quadros divididos: {len(E.get('divisoes') or [])} ponto(s) (edicao.json -> divisoes)")
    if _falta_dv:
        sys.exit("PARADO: a imagem da parte nova de um quadro dividido ainda não está pronta:\n  " + "\n  ".join(_falta_dv))

# sons que ela tirou ou pôs no storyboard anterior (painel.json -> storyboard.sons, por número do quadro): viram
# "efeitos_forcados" no edicao.json (tirar = nenhum som automático naquele trecho; por = aquele som no começo dele)
_ss = (_pn.get("storyboard") or {}).get("sons") or {}
if _ss and os.path.exists(P.path("storyboard/momentos.json")):
    _ant = _momentos_antes()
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
    _gravar_E(E)
    print(f"sons escolhidos por ela aplicados em {len(_ss)} quadro(s) (edicao.json -> efeitos_forcados)")

# EFEITOS escolhidos na fileira "Efeitos" de um quadro "Só você falando" (Amanda, 2026-11-30: como o "Jeito de mostrar"
# da aba Mídias; painel.json -> storyboard.efeitos = {"<n>": "<id do catálogo>" | "nenhum"}): viram edicao.json ->
# efeitos_visuais no tempo do quadro antes de refazer (o que estava naquele quadro sai; "nenhum" = sem efeito ali).
# O prompt "[Efeito: …]" no comentário continua com o Claude (texto, cor), por cima do que ela escolheu aqui.
_es = (_pn.get("storyboard") or {}).get("efeitos") or {}
if _es and os.path.exists(P.path("storyboard/momentos.json")):
    import efeitos_visuais as _EVm
    _ant = _momentos_antes()
    _ev = [x for x in E.get("efeitos_visuais") or [] if isinstance(x, dict)]
    for _n, _v in _es.items():
        _id, _pr = _EVm.escolha(_v)          # "<id>" | "nenhum" | {"id", "params"} (os campos que ela preencheu)
        _m = _ant.get(str(_n))
        # quadro com foto que ela trocou pra "Só você falando" (Amanda, 2026-12-03: "Na hora, sem zoom"): a fileira
        # abriu na hora (momentos.json -> ef_se_falar), com a prévia dela sem foto e sem zoom; aplicada a troca, o efeito
        # entra e o quadro fica Sem zoom, pra sair igual à prévia
        _virou = bool(_m and not _m.get("so_falando") and _m.get("midias") and "trechos" in E and S.get("modo") != "narrado")
        if not _m or not (_m.get("so_falando") or _virou):
            continue
        if _EVm.no_titulo(E, _m["de"], _m["ate"]):      # o título do vídeo ocupa o espaço acima da cabeça
            print(f"quadro {_n}: o efeito ficou de fora (o título do vídeo está na tela)")
            continue
        if _EVm.com_midia(E, _m["de"], _m["ate"]):      # o vídeo mudou depois do storyboard: o quadro não é mais só ela
            print(f"quadro {_n}: o efeito ficou de fora (o trecho {_m['de']:.1f}-{_m['ate']:.1f} s agora tem foto ou vídeo)")
            continue
        _ev = [x for x in _ev if not (x.get("de", 0) < _m["ate"] - 0.01 and x.get("ate", 0) > _m["de"] + 0.01)]
        if _id and _id != "nenhum" and _id in _EVm.catalogo():
            _ev.append(_EVm.item(_id, _m["de"], _m["ate"], _m.get("fala", ""), _pr, P))
            if _virou:
                E["zooms_forcados"] = sorted([f for f in E.get("zooms_forcados") or []
                                              if not (f["de"] < _m["ate"] - 0.01 and f["ate"] > _m["de"] + 0.01)]
                                             + [{"corte": "sem", "animado": "sem", "de": _m["de"], "ate": _m["ate"]}], key=lambda f: f["de"])
    E["efeitos_visuais"] = sorted(_ev, key=lambda x: x.get("de", 0))
    if not E["efeitos_visuais"]:
        E.pop("efeitos_visuais")
    _gravar_E(E)
    print(f"efeitos escolhidos por ela aplicados em {len(_es)} quadro(s) (edicao.json -> efeitos_visuais)")

W = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
# as escolhas dela já estão no edicao.json: vão pro histórico agora, antes de os quadros mudarem de número (2026-12-03)
__import__("painel").escolhas_aplicadas(P.dir)
# a mídia que pausa o vídeo (insert, 2026-11-24): entra no vídeo antes (motor/cortar_video.py <pj> inserir). Só depois de
# as escolhas dela irem pro tempo (acima): elas foram feitas nos quadros de antes do insert e andam junto com ele; antes
# este aviso vinha primeiro e o inserir recusava as escolhas ainda por número de quadro (os dois se travavam, 2026-12-08)
_pi = __import__("cortar_video").insertos_pendentes(P)
if _pi:
    sys.exit(f"PARADO: momento \"só a mídia\" escolhido que ainda não está no vídeo (rodar motor/cortar_video.py {sys.argv[1]} inserir, "
             "depois o storyboard de novo): " + ", ".join(i for i, _ in _pi))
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
#    todo estilo com montagem (2026-12-04: o plano e a montagem são os mesmos; menos o Caderno): os quadros são os cortes
CADERNO = S.get("modo") == "caderno"       # Tutorial Caderno: os quadros são as folhas (motor/caderno.py -> momentos)
LAYOUTS = not CADERNO
avisos = []
# tela verde sem o recorte do vídeo inteiro (Amanda, 2026-11-17: "lógica burra que faz demorar demais"): o
# montar_layouts recorta só cada momento da tela verde (recorte_trecho, ~1 min a cada 8 s); o vídeo inteiro (~23 min
# num vídeo de 3 min) nunca é pré-requisito. Continua: tela verde só com o pedido dela.
# --sem-montar (o preview.py acabou de montar com o mesmo edicao.json): só refaz os quadros, sem montar de novo
# (auditoria 2026-11-17: o preview montava tudo duas vezes)
SEM_MONTAR = "--sem-montar" in sys.argv and os.path.exists(P.path("composicao/index.html"))
if not SEM_MONTAR:
    # os passos de cada estilo pela porta única (config.passos_montagem): em todo estilo em que ela aparece, o "Sem zoom"
    # antes (2026-11-29), o vídeo-base, a montagem (o zoom, os jeitos, o som) e a composição (2026-12-04: o mesmo
    # caminho em todo estilo); narrado: plano das trocas + vídeo das imagens; caderno: a música e a folha
    from config import passos_montagem
    _ps = passos_montagem(S, E)
    if CADERNO and "som.py" not in _ps and os.path.exists(P.path("cache/som.json")):
        _ps.insert(0, "som.py")             # a música que ela tirou: o som velho sai
    for _scr in _ps:
        m = subprocess.run(PY + [os.path.join(AQUI, _scr), P.dir], capture_output=True, text=True)
        if m.returncode:
            sys.exit((m.stderr or m.stdout) if _scr != "compor_camadas.py" else "compor_camadas.py falhou (o vídeo-base com o fundo mesclado ou o texto atrás)")
        _av = [l.strip() for l in m.stdout.splitlines() if "⚠️" in l]
        avisos += [l for l in _av if l not in avisos] if _scr.startswith("gerar") else _av
        E = P.edicao()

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


_TXT_LEG = None
def fala(a, b):
    if _no_insert(a, b):
        return "só a mídia: aqui o seu vídeo pausa"
    # só a fala daquele corte, escrita como na legenda (2026-12-02: a fala do quadro pegava a legenda inteira que só começava
    # no fim dele, e a lista do "Dividir" usava a transcrição crua): a mesma conta do "Dividir" (divisoes.palavras_no)
    global _TXT_LEG
    if _TXT_LEG is None:
        _TXT_LEG = _DV.textos_da_legenda(E.get("legendas"))
    return " ".join(_TXT_LEG.get(k, W[k]["w"]) for k in _DV.palavras_no(W, a, b))

origens = {}
op = P.path("insercoes/ORIGEM.md")
if os.path.exists(op):
    for linha in open(op, encoding="utf-8"):
        c = [x.strip() for x in linha.split("|")]
        if len(c) > 3 and "." in c[1]:
            origens[c[1]] = c[3]

# 3. momentos: um quadro por CORTE de verdade, em todo estilo (2026-12-04: o plano e a montagem são os mesmos); no Caderno,
# um por folha. O título, as palavras em destaque e os textos aparecem no quadro do corte em que estão.
mom = []
NOME_CARD = {"card-pequeno": "Foto pequena abaixo de você", "noticia": "Matéria abaixo de você",
             "tela-cheia": "Foto ou vídeo na tela inteira"}   # o Cartão do estilo com outro tipo (português claro na página)
if LAYOUTS:
    LAY = __import__("config").jeitos_por_codigo(S)
    # um momento por CORTE de verdade (trechos já divididos pelos zooms em cache/layouts.json), não por trecho do plano
    def trecho_plano(a, b):
        m = (a + b) / 2
        return next((t for t in E["trechos"] if t["de"] - 0.01 <= m < t["ate"] + 0.01), {"midias": {}})
    CORTES = []
    for c in json.load(open(P.path("cache/layouts.json"), encoding="utf-8"))["trechos"]:
        _tp = trecho_plano(c["de"], c["ate"])
        c = dict(c, midias=_tp.get("midias", {}), animacao=_tp.get("animacao"), tipo=_tp.get("tipo"))
        CORTES.append(c)
    def nome_layout(lay, cod):
        # os jeitos que valem em todo estilo (Topo mesclado, Tela dividida: config.SEMPRE) vêm do layouts_universais.json
        # só com o nome_simples; o storyboard parava com KeyError 'nome' (2026-11-23, vídeo img-1238)
        return lay.get("nome") or lay.get("nome_simples") or cod
    from config import niveis_zoom, nivel_zoom
    def titulo_corte(c):
        lay = LAY[c["layout"]]
        if c["layout"] == "CARD" and c.get("tipo") in NOME_CARD:
            return NOME_CARD[c["tipo"]]
        if c["layout"] == "B1":
            z = nivel_zoom(S, c.get("zoom"))
            nome = ("Você falando — zoom fechado, rosto e ombros (frase de impacto)" if z == "forte" else
                    "Você falando — zoom médio, da cintura pra cima" if z != "sem" else "Você falando — corpo inteiro")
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
if not mom:
    d = E["duracao"]; mom = [(x, min(d, x + 4), "Legenda", "", "") for x in range(0, int(d), 4)]
mom.sort()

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
_GER = {k: E.get(k) for k in ("textos", "flash_branco", "final_preto", "legenda_posicao", "legendas_negativo", "titulo", "keywords",
                               "palavras_chave", "texto_atras")}
_GER.update({"sem_legenda": __import__("config").sem_legenda(P),       # ligou ou desligou a legenda: refaz os quadros
             "legenda": S.get("legenda"), "textos_padrao": S.get("textos"), "fonte": S.get("fonte"),
             "fonte_video": [P.fonte_video()[0], _mt(P.fonte_video()[0])], "cores_video": P.cores_video(),   # mudou a cor/fonte do vídeo: refaz o quadro
             "movimento": P.p.get("movimento"), "mov_js": _mt(os.path.join(AQUI, "movimento.js")),
             "cod": [_mt(os.path.join(AQUI, f)) for f in ("gerar.py", "gerar_layouts.py", "legenda_composta.py", "storyboard.py",
                                                       "montar_narrado.py", "efeitos_visuais.py")],
             # cada efeito na sua pasta (2026-12-03): mudou qualquer arquivo dentro dela, o quadro com o efeito é refeito
             "ef_cod": sorted((os.path.relpath(os.path.join(r_, f), _EV.PASTA), _mt(os.path.join(r_, f)))
                              for r_, _d, fs in os.walk(_EV.PASTA) for f in fs if not f.endswith((".mp4", ".jpg")))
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
    legs = [l for l in E.get("legendas", []) if not _GER["sem_legenda"] and W[l[1]]["s"] - 0.5 <= tq <= W[min(l[2], len(W) - 1)]["e"] + 0.6] if W else []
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
            for _a in {o.get(k) for k in ("arquivo", "local") if o.get(k)}:     # o nome da foto, nunca o do arquivo
                _a = str(_a)                                                     # (config.nome_da_opcao), por qualquer
                for _ch in (_a, os.path.basename(_a), os.path.splitext(os.path.basename(_a))[0]):   # jeito de achar o arquivo
                    titulos[_ch] = __import__("config").nome_da_opcao(o)
        for _k, _o in enumerate(l.get("opcoes") or []):   # a opção que entrou na 2ª parte de um quadro dividido (o arquivo
            titulos.setdefault(f'{l.get("id")}_op{_k}', __import__("config").nome_da_opcao(_o))   # vira img/<lugar>_op<k>.<ext>: divisoes.arquivo_da_opcao)
        if S.get("modo") == "narrado":     # narrado: todas as opções do assunto entram no vídeo, cada uma com o seu nome
            import narrado as _nr
            for o in l.get("opcoes", []):
                f = _nr.arquivo_da_opcao(P, o)
                if f:
                    titulos[f] = titulos[os.path.basename(f)] = __import__("config").nome_da_opcao(o)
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
    return f"{t} (em {__import__('config').mmss(tp[0])})" if tp and not _rg.tempo_aviso(t) else t
_q, _t = _rg.distribuir_avisos(avisos, _cts)          # distribui pelo texto original (com o tempo)
_AV_Q = [list(dict.fromkeys(_simples(x) for x in q)) for q in _q]
_AV_TOPO = list(dict.fromkeys(_simples(x) for x in _t))
# zoom de cada quadro em que ela aparece falando (B1): o que o sistema escolheu, pra ela ver e trocar na página
_FACE = __import__("config").mapa_do_rosto(P.dir)      # o mapa do rosto de todo leitor
def _foco(a, b):
    r = __import__("config").rosto_no_trecho(_FACE, a, b, modo="meio")     # a conta única
    if not r:
        return [0.5, 0.33]
    x0, y0, x1, y1 = r
    return [round((x0 + x1) / 2, 3), round((y0 + y1) / 2, 3)]
def _zoom(c):
    """o zoom que está no vídeo naquele corte (o automático ou o que ela escolheu) e as opções, iguais em todo estilo."""
    from config import niveis_zoom, nivel_zoom
    za = c.get("zoom_anim")
    return {"corte": nivel_zoom(S, c.get("zoom")), "animado": "sem" if not za else "in" if za > 0 else "out", "niveis": niveis_zoom(S)}
# o zoom dela também nos quadros com foto em que ela aparece, em todo estilo (Amanda, 2026-11-17: "inclua!"): a foto e a
# legenda seguem o queixo ampliado (a montagem conta a foto e a composição a legenda pelo rosto na tela). A mesma conta
# da montagem (montar_layouts: zoom_no_momento + ela aparece); fora: jeito em que ela não aparece, em que ela desliza ou
# se mistura (Topo/Embaixo maior, Topo mesclado, Tela dividida) e as animações de tela inteira ou com recorte
def zoom_na_foto(c):
    L = LAY.get(c["layout"]) or {}
    return (bool(c.get("midias")) and not (L.get("painel") or L.get("mesclado"))
            and any(k.get("tipo") == "pessoa" for k in L.get("camadas", [])) and c.get("animacao") not in ("mural", "faixas", "orbita"))
if LAYOUTS:
    for n, (t, png) in enumerate(zip(sorted(CORTES, key=lambda x: x["de"]), pngs)):
        meds = [v if isinstance(v, str) else v["arquivo"] for v in t.get("midias", {}).values()]
        meds = [titulos.get(os.path.basename(v)) or titulos.get(os.path.splitext(os.path.basename(v))[0])
                or __import__("config").nome_do_arquivo_de_midia(v) for v in meds if v != "aroll"]   # nunca o nome do arquivo
        dd = {"n": n + 1, "de": t["de"], "ate": t["ate"], "titulo": _tit(t["de"], t["ate"], titulo_corte(t)),
              "midias": meds, "fala": fala(t["de"], t["ate"]).replace(" / ", " "),
              "quadro": f"storyboard/q/{png}", "avisos": list(_AV_Q[n])}
        if E.get("efeitos_sonoros"):      # sons deste cartão (do montar_layouts -> cache/efeitos.json)
            _efs = json.load(open(P.path("cache/efeitos.json"), encoding="utf-8")) if os.path.exists(P.path("cache/efeitos.json")) else []
            dd["sons"] = [e["som"] for e in _efs if t["de"] - 0.01 <= e["t"] < t["ate"] - 0.01]
        if t["layout"] in ("B1", "B3", "CARD") or zoom_na_foto(t):   # B3 (frase de impacto) também mostra os zooms, com o forte marcado (Amanda, 2026-11-11); o Cartão do estilo também, como nos estilos de cartões (2026-12-03)
            # quadro dela sem zoom (miniaturas dos botões de zoom na página) + centro do rosto (o zoom é em volta dele)
            base = f"storyboard/q/base-{n + 1:02d}.jpg"
            _base_jpg(tempos[n], base)
            _zz = _zoom(t)
            if t["layout"] == "B3":
                _zz["corte"] = "forte"
            dd["so_falando"] = t["layout"] in _EV.SO_FALANDO and not t.get("midias")   # efeitos só aqui (motor/efeitos_visuais.py)
            dd.update({"titulo": "Você falando · frase de impacto" if t["layout"] == "B3" else "Você falando" if t["layout"] in ("B1", "B2", "B4") else dd["titulo"], "zoom": _zz,
                       "foco": _foco(t["de"], t["ate"]),
                       "base": base})
        dados.append(dd)
else:      # Tutorial Caderno: um cartão por folha (sem zoom: a tabela de recursos dele)
    for n, ((a, b, tipo, det, orig), png) in enumerate(zip(mom, pngs)):
        _tb = {os.path.basename(k): v for k, v in titulos.items() if v}      # o nome da foto, nunca o do arquivo
        dd = {"n": n + 1, "de": a, "ate": b, "titulo": _tit(a, b, tipo), "midias": [_tb.get(det, det)] if det else [], "fala": fala(a, b),
              "quadro": f"storyboard/q/{png}", "avisos": list(_AV_Q[n])}
        if E.get("efeitos_sonoros"):
            _efs = json.load(open(P.path("cache/efeitos.json"), encoding="utf-8")) if os.path.exists(P.path("cache/efeitos.json")) else []
            dd["sons"] = [e["som"] for e in _efs if a - 0.01 <= e["t"] < b - 0.01]
        dd["so_falando"] = tipo.startswith("Você falando")     # efeitos só aqui (motor/efeitos_visuais.py)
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
# os momentos da aba Mídias de cada quadro (Amanda, 2026-12-08, "Pode seguir"): o Unir do storyboard só aparece onde a
# aba Mídias fica igual, ou seja, entre quadros do mesmo momento ou de momentos "só você falando" que ela ainda não mexeu
# (a aba Mídias junta esses sozinha); entre momentos diferentes em que um tem algo dela, a união é na aba Mídias
_LUG_SB = []
if S.get("modo") != "narrado" and os.path.exists(P.path("midias.json")):
    import midias_arquivo as _MAs
    _LUG_SB = [l for l in json.load(open(P.path("midias.json"), encoding="utf-8")).get("lugares") or []
               if isinstance(l.get("de"), (int, float)) and isinstance(l.get("ate"), (int, float)) and not l.get("oculto_por")
               and not l.get("so_midia") and not _MAs.fora_do_video(l)]
for dd in dados:    # quadro que ela uniu (2026-11-18): a página mostra "quadros unidos · separar"
    _lq = [l for l in _LUG_SB if min(dd["ate"], l["ate"]) - max(dd["de"], l["de"]) > 0.07]
    if _lq:
        dd["lugares"] = [{"id": l["id"], "livre": _rgs.lugar_livre(l)} for l in _lq]
    _u = next((u for u in _rgs.unioes_que_valem(E.get("quadros_unidos"), E.get("trechos"))
               if u["de"] - 0.06 <= dd["de"] and dd["ate"] <= u["ate"] + 0.06), None)
    if _u:
        dd["unido"] = {"de": _u["de"], "ate": _u["ate"]}
    # dividir (2026-12-02): as palavras do quadro, com o ponto de corte antes de cada uma e as sugestões entre legendas;
    # o quadro que começa numa divisão mostra "dividido aqui · desfazer"
    _dv = next((float(x["t"]) for x in E.get("divisoes") or [] if "borda" not in x and abs(float(x["t"]) - dd["de"]) < 0.08), None)
    if _dv is not None:
        dd["divisao"] = _dv
    # (a marca de "unido" não conta em quadro com foto: ali a imagem já faz do trecho um quadro só)
    _narr = S.get("modo") == "narrado"   # Narrado: sem Dividir (as fotos dele não são lugares da aba Mídias; 2026-12-03)
    _md = None if not dd.get("midias") or _narr else _DV.midia_do_quadro(E, dd["de"], dd["ate"])
    if _md and _md.get("lugar") and os.path.exists(P.path("midias.json")):   # quadro com uma foto: dá pra dividir, e a 2ª
        _ml = next((l for l in json.load(open(P.path("midias.json"), encoding="utf-8"))["lugares"] if l.get("id") == _md["lugar"]), None)
        if _ml:                                                     # parte escolhe a imagem entre as opções do momento
            dd["dividir_midia"] = {"lugar": _md["lugar"], "atual": _ml.get("escolha"),
                                   "opcoes": [{"k": k, "titulo": o.get("titulo", ""), "thumb": o.get("thumb")}
                                              for k, o in enumerate(_ml.get("opcoes") or []) if o.get("thumb")]}
    elif dd.get("midias") and not _narr:   # várias fotos ou animação: o botão aparece apagado, dizendo o que escolher antes (2026-12-03)
        _pq = _DV.por_que_nao_divide(E, dd["de"], dd["ate"])
        if _pq:
            dd["dividir_bloqueado"] = _pq
            # o que destrava: um jeito de uma foto só (tira a animação e as outras fotos: animacoes.JEITOS_SEM_ANIMACAO),
            # com o nome da aba Mídias (2026-12-03: animação não é jeito; trocar pra Topo ou Embaixo não tira a órbita)
            from config import estilos_de as _est_de
            import animacoes as _ANI
            dd["dividir_jeitos"] = [e.get("curto") or e["nome"] for e in _est_de(S) if not e.get("pendente")
                                    and e.get("codigo") in _ANI.JEITOS_SEM_ANIMACAO and not str(e.get("codigo")).startswith("B")]
    if dd.get("dividir_midia") or not _u and not dd.get("midias") and str(dd.get("titulo", "")).startswith("Você falando"):
        if _WDV is None:
            import voz as _vz
            _WDV = _vz.alinhar(P, json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8")))
        dd["palavras"] = _DV.palavras_do_quadro(W, dd["de"], dd["ate"], E.get("legendas"),
                                                [float(x["t"]) for x in E.get("divisoes") or []], _WDV)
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
    # o ritmo de troca de imagem é um valor do estilo (padrao.json -> ritmo): estilo sem ele não tem esta conferência
    mx_img = RT.get("troca_imagem_max_s")
    BASES = ("B1", "B2", "B3")
    for dd, c in zip(dados, sorted(CORTES, key=lambda x: x["de"])):
        if mx_img and dd["ate"] - dd["de"] > mx_img + 0.05 and not c.get("midias"):
            dd["avisos"].append(f"{dd['ate'] - dd['de']:.0f} s sem trocar de imagem (de {__import__('config').mmss(dd['de'])}) — o estilo pede no máximo {mx_img:.0f} s")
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
    lim_seg, lim_fr = RT.get("base_seguida_max_s") or 9e9, RT.get("base_max_fracao") or 9e9
    from config import mmss as fmt     # a hora que ela lê: o segundo mais perto, igual em toda aba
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
# o efeito de cada quadro pela MESMA conta do vídeo (efeitos_visuais.no_quadro: o quadro onde ele está quase todo; o
# 1º num quadro unido; nenhum no quadro com foto), nunca outra: o card e o vídeo mostram o mesmo (2026-12-09)
_EFS = sorted([y for y in E.get("efeitos_visuais") or [] if isinstance(y, dict)], key=lambda y: y.get("de", 0))
_EFK, _ = _EV.no_quadro([dict(y, _k=k) for k, y in enumerate(_EFS)], [{"de": d_["de"], "ate": d_["ate"]} for d_ in dados], E)
for _d in dados:        # o efeito aplicado no quadro (a página mostra o nome; clicar no quadro toca ele em movimento)
    _ef = next((_EFS[x["_k"]] for x in _EFK if abs(float(x["de"]) - _d["de"]) <= 0.03 and abs(float(x["ate"]) - _d["ate"]) <= 0.03), None)
    if _ef:
        _d["efeito"] = (_EFC.get(_ef.get("id")) or {}).get("nome") or _ef.get("id")
        _d["efeito_id"] = _ef.get("id")
        _d["efeito_params"] = _ef.get("params") or {}    # os campos que estão no vídeo (a página mostra e compara)
    if _d.get("so_falando") and _EV.no_titulo(E, _d["de"], _d["ate"]):
        _d["ef_titulo"] = True   # com o título do vídeo na tela não entra efeito: a fileira diz isso no lugar das opções
    elif _d.get("so_falando"):   # a fileira "Efeitos" toca o efeito na hora: o lugar fora do rosto e o texto padrão
        _d["ef_texto"] = _EV.texto_padrao(_d.get("fala", ""))
        _d["ef_palavra"] = _EV.palavra_padrao(_d.get("fala", ""))     # efeitos de uma palavra só (Mergulho na letra)
        _d.update(_EV.lugares(P, _d["de"], _d["ate"]))   # todo efeito vale em todo zoom (Amanda, 2026-12-03)
    elif _d.get("midias") and LAYOUTS and S.get("modo") != "narrado":
        # quadro com foto: se ela trocar pra "Só você falando" aqui, a fileira Efeitos abre na hora (2026-12-03: "Na hora,
        # sem zoom"); o lugar é o de sem zoom, porque a prévia toca o vídeo dela cru e o quadro sai Sem zoom
        _d["ef_se_falar"] = _EV.se_falar(P, E, _d["de"], _d["ate"], _d.get("fala", ""))
# a lista dos efeitos deste vídeo, sem o código: o código de cada efeito a página recebe sempre do arquivo dele
# (servidor.efeitos_de_agora), nunca uma cópia guardada aqui que envelhece quando o efeito muda (2026-12-03)
_EFD = _EV.disponiveis(P)        # tabela de recursos: Narrado e Caderno sem; o recorte do estilo Amanda é do motor dele
json.dump({"momentos": dados, "avisos_gerais": gerais, "sons_disponiveis": _SONS, "efeitos_disponiveis": _EFD, "rascunho": False,
           "video": leve or ("composicao/assets/aroll_comp.mp4" if LAYOUTS else None),
           "tempo_do_video": __import__("cortar_video").tempo_do_video(P.dir)},
          open(os.path.join(OUT, "momentos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if os.path.exists(P.path("painel.json")):       # os quadros são do vídeo de agora (ajuste.storyboard_em_dia, 2026-12-08)
    import json_seguro as _JSd
    with _JSd.trava(P.path("painel.json")):
        _pd_ = _JSd.ler(P.path("painel.json"))
        if _pd_.pop("storyboard_desatualizado", None):
            _JSd.gravar(P.path("painel.json"), _pd_)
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
# os quadros "Só você falando" já ficam prontos pros efeitos das camadas prontas, em segundo plano (2026-12-07, "Sim,
# acelere"): escolher um efeito na fileira só espera o desenho dele
if any(d_.get("so_falando") for d_ in dados):
    _EV.preparar_em_segundo_plano(P)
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
