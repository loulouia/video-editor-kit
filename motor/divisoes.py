"""DIVIDIR UM QUADRO DO STORYBOARD (Amanda, 2026-12-02: "precisa ter a opção de separar quadros por meio das legendas!
Atualmente só tem a opção 'unir com quadro X'"; "e se o usuário quiser cortar em uma palavra diferente da sugerida?";
"Qualquer palavra"; "Sim, mesmo zoom").

O contrário do "Unir com o quadro N": num quadro dela falando, sem foto ou vídeo, ela clica entre duas palavras quaisquer
(as que ficam entre duas legendas vêm marcadas como sugestão) e o quadro vira dois, cada um com o seu zoom, efeito e som.

  edicao.json -> "divisoes": [{"t": s}]     o ponto de cada divisão (anda com o tempo: cortar_video.CAMPOS_INTEIROS e o
                                             respiros.py); {"t": s, "borda": t0} = a ponta do quadro que ela dividiu,
                                             presa no lugar (sai junto quando a divisão t0 é desfeita)

Dividir só ACRESCENTA um corte: nos estilos com layouts, as pontas do quadro dividido ficam presas (senão o trecho mais
curto perdia o corte automático do estilo e o quadro vizinho mudava; teste no C0290, 2026-12-02).

Dividir NUNCA tira nada do vídeo nem mexe no som: só a imagem troca de corte naquele instante, no silêncio entre as duas
palavras (logo antes da seguinte, pelo som da voz: voz.alinhar), no quadro exato. A legenda que atravessa o ponto vira
duas (a mesma conta do "tirar pedaço" do Ajuste fino: cortar_video.mapear_legendas); o efeito escolhido fica na parte em
que termina; a parte nova vem com o mesmo zoom (a página manda o zoom do quadro). Desfazer volta cada coisa como era.
"""
import copy, json, math, os, shutil

from efeitos_visuais import SO_FALANDO     # as bases dela falando, sem mídia (B1, B2, B3): as que se dividem

MIN_PARTE = 0.7      # s: cada parte de um quadro dividido tem pelo menos isso (a página só oferece os pontos que deixam)
FPS = 30


def ponto(W, k):
    """o instante do corte antes da palavra k: no silêncio entre as duas palavras, logo antes da seguinte (até 0,05 s
    antes, nunca mais que metade da pausa), num quadro inteiro; fala emendada = o começo da palavra."""
    s = float(W[k]["s"])
    e = float(W[k - 1]["e"]) if k else s
    pausa = s - e
    t = s - min(0.05, pausa / 2) if pausa >= 0.06 else s
    q = math.floor(t * FPS + 1e-6) / FPS
    if q < e - 1e-6:                        # o quadro inteiro caiu dentro da palavra de antes: o próximo
        q = math.ceil(t * FPS - 1e-6) / FPS
    return round(q, 3)


def palavra_de(W, t):
    """a palavra que começa logo depois do ponto t (a 1ª depois da divisão)."""
    return next((k for k, w in enumerate(W) if float(w["s"]) >= t - 0.06), len(W))


def textos_da_legenda(legendas):
    """{índice da palavra: como ela aparece na legenda} (o texto corrigido, sem as marcas |1 |2; "a_b" = duas palavras).
    A fala de cada quadro e a lista do "Dividir" usam isto, então mostram o mesmo texto que a legenda (2026-12-02: a
    transcrição crua dizia "blando" onde a legenda diz "blend")."""
    out = {}
    for lg in legendas or []:
        toks = []
        for tk in str(lg[0]).split(" "):
            if tk in ("", "/"):
                continue
            base = tk.rsplit("|", 1)[0] if "|" in tk else tk
            toks += base.split("_")
        if len(toks) == lg[2] - lg[1] + 1:          # só quando bate palavra a palavra
            out.update({lg[1] + i: t for i, t in enumerate(toks)})
    return out


def palavras_no(W, de, ate):
    """os índices das palavras faladas no quadro [de, ate): as que têm o MEIO dentro dele (a mesma conta pra fala do
    quadro e pro "Dividir", sempre com as palavras da transcrição: um relógio só; pelo começo, uma palavra que começa
    uma fração antes do corte pulava pro quadro vizinho numa das listas)."""
    return [k for k, w in enumerate(W) if de <= (float(w["s"]) + float(w["e"])) / 2 < ate]


def palavras_do_quadro(W, de, ate, legendas, cortes=(), Wvoz=None):
    """o que a página mostra pra ela dividir: as palavras faladas no quadro (palavras_no, com as palavras da transcrição
    W), cada uma com o ponto do corte antes dela (pelo som da voz, Wvoz; "t": None quando ali não dá, porque uma parte
    ficaria com menos de MIN_PARTE) e "sug" quando ali começa uma legenda (o corte mais natural)."""
    inicios, txt = {lg[1] for lg in legendas or []}, textos_da_legenda(legendas)
    ks = palavras_no(W, de, ate)
    out = []
    for n, k in enumerate(ks):
        t = ponto(Wvoz or W, k) if n else None
        if t is not None and (t - de < MIN_PARTE or ate - t < MIN_PARTE
                              or any(abs(t - c) < MIN_PARTE for c in cortes if abs(t - c) > 0.02)):
            t = None
        out.append({"w": txt.get(k, W[k].get("w", "")), "k": k, "t": t, "sug": bool(n and k in inicios)})
    return out


def _partir_legendas(E, W, k, d):
    """a legenda que atravessa a palavra k vira duas; o que aponta pras legendas pelo índice (negativo, posição) vale pras
    duas; o que não dá pra manter sai. A legenda de antes fica guardada na própria divisão (d["legenda"]), pra desfazer
    juntar de novo; a legenda continua no formato [texto, i, j] que os motores leem (o do estilo Amanda não muda)."""
    import cortar_video as CV
    L, txt = E.get("legendas") or [], [w.get("w", "") for w in W]
    n = next((i for i, lg in enumerate(L) if lg[1] < k <= lg[2]), None)
    if n is None:
        return
    lg = L[n]
    esq = CV.mapear_legendas([lg], {x: x for x in range(lg[1], k)}, txt)[0][0]
    dir_ = CV.mapear_legendas([lg], {x: x for x in range(k, lg[2] + 1)}, txt)[0][0]
    d["legenda"] = list(lg)
    E["legendas"] = L[:n] + [esq, dir_] + L[n + 1:]
    mexe = lambda i: i if i <= n else i + 1
    if E.get("legendas_negativo"):
        E["legendas_negativo"] = sorted({mexe(i) for i in E["legendas_negativo"]} | ({n + 1} if n in E["legendas_negativo"] else set()))
    if isinstance(E.get("legenda_posicao"), dict):
        pos = {str(mexe(int(i))): v for i, v in E["legenda_posicao"].items()}
        if str(n) in E["legenda_posicao"]:
            pos[str(n + 1)] = E["legenda_posicao"][str(n)]
        E["legenda_posicao"] = pos
    if isinstance(E.get("legendas_compostas_antes"), dict):
        E["legendas_compostas_antes"].pop(f"{lg[1]}-{lg[2]}", None)
    if E.get("legendas_tempo"):
        E["legendas_tempo"] = [x for x in E["legendas_tempo"] if not (x["i"] < k <= x["j"])]


def _juntar_legendas(E, d):
    """desfazer: a legenda que a divisão partiu volta a ser a de antes (d["legenda"]), se as duas partes continuam lá."""
    L, lg = E.get("legendas") or [], d.get("legenda")
    if not lg:
        return
    n = next((i for i in range(1, len(L)) if L[i - 1][1] == lg[1] and L[i][2] == lg[2] and L[i - 1][2] + 1 == L[i][1]), None)
    if n is None:
        return
    E["legendas"] = L[:n - 1] + [list(lg)] + L[n + 1:]
    menos = lambda i: i if i < n else i - 1
    if E.get("legendas_negativo"):
        E["legendas_negativo"] = sorted({menos(i) for i in E["legendas_negativo"]})
    if isinstance(E.get("legenda_posicao"), dict):
        E["legenda_posicao"] = {str(menos(int(i))): v for i, v in E["legenda_posicao"].items() if int(i) != n}


# QUADRO COM FOTO (Amanda, 2026-12-02: "Cada parte com sua imagem"; desenho aprovado: "Aprovo, pode construir"): a 1ª
# parte fica com a imagem de agora e a 2ª ganha a que ela escolher na divisão (painel.json -> storyboard.dividir[i].imagem):
#   {"tipo": "opcao", "lugar", "opcao"}   uma das opções já buscadas daquele momento (a cópia guardada vai pro vídeo)
#   {"tipo": "sem"}                       só ela falando (sem imagem)
#   {"tipo": "buscar"}                    um momento novo na aba Mídias (divisoes[i].lugar_novo), que o Claude busca e
#                                         ela escolhe; até lá o storyboard espera
# Um corte por vez; quadro com várias fotos ou animação não se divide aqui.
def midia_do_quadro(E, de, ate):
    """o lugar e o jeito da única imagem do quadro [de, ate], se ele pode ser dividido com foto; senão None. O plano é o
    mesmo em todo estilo (config.plano_unico, 2026-12-04)."""
    meio = (de + ate) / 2
    t = next((t for t in E.get("trechos") or [] if t["de"] - 0.02 <= meio < t["ate"] + 0.02), None)
    ms = [(k, v) for k, v in ((t or {}).get("midias") or {}).items() if "#" not in k]
    if not t or len(ms) != 1 or t.get("animacao") or any("#" in k for k in t.get("midias") or {}):
        return None
    v = ms[0][1]
    return {"lugar": v.get("lugar") if isinstance(v, dict) else v, "ph": ms[0][0]}


def por_que_nao_divide(E, de, ate):
    """quadro com imagem que ainda não se divide (Amanda, 2026-12-03: o botão aparece apagado e diz o que escolher antes):
    "animacao" (animação no quadro, como a órbita) ou "varias" (mais de uma foto); None se dá pra dividir ou não tem imagem."""
    if midia_do_quadro(E, de, ate):
        return None
    meio = (de + ate) / 2
    t = next((t for t in E.get("trechos") or [] if t["de"] - 0.02 <= meio < t["ate"] + 0.02), None)
    if not t or not t.get("midias"):
        return None
    return "animacao" if t.get("animacao") else "varias"


def arquivo_da_opcao(P, lugar, k):
    """o arquivo da opção k do lugar, onde o vídeo usa (composicao/assets/img/): a cópia que o editor já guardou da opção
    (o "arquivo" baixado ou a "guardada" do --guardar-opcoes). Sem cópia: None (o storyboard para e diz pra baixar)."""
    from config import RAIZ
    try:
        L = next(l for l in json.load(open(P.path("midias.json"), encoding="utf-8"))["lugares"] if l.get("id") == lugar)
        o = L["opcoes"][int(k)]
    except (OSError, ValueError, StopIteration, IndexError, KeyError, TypeError):
        return None
    for c in (o.get("arquivo"), o.get("guardada")):
        if not c:
            continue
        src = (os.path.join(P.assets, c) if c.startswith("img/") else os.path.join(RAIZ, c) if c.startswith("insercoes/")
               else os.path.join(P.assets, "img", c))
        if os.path.isfile(src):
            rel = f"img/{lugar}_op{int(k)}{os.path.splitext(src)[1].lower()}"
            if not os.path.isfile(os.path.join(P.assets, rel)):
                os.makedirs(os.path.join(P.assets, "img"), exist_ok=True)
                shutil.copy(src, os.path.join(P.assets, rel))
            return rel
    if o.get("local"):      # a foto ou o vídeo que ELA mandou (2026-12-09): a mesma cópia do aplicar_midias
        import aplicar_midias
        return aplicar_midias._do_envio_dela(o, P.assets)
    return None


def _midia_da_parte(x, d):
    """a imagem da 2ª parte (x = o trecho dela), pela escolha da divisão (d)."""
    img = d.get("imagem") or {}
    if img.get("tipo") == "sem":
        x["layout"], x["midias"] = "B1", {}
        return
    lugar = d.get("lugar_novo") or img.get("lugar")
    ph = next((k for k in x.get("midias") or {} if "#" not in k), None) or "midia"
    x["midias"] = {ph: {"lugar": lugar, **({"arquivo": d["arquivo"]} if d.get("arquivo") else {}),
                        **({"opcao": img["opcao"]} if img.get("tipo") == "opcao" else {})}}


def na_aba_midias(lugares, divisoes, fala, mmss):
    """a aba Mídias também (Amanda, 2026-12-09: "ainda está diferente entre a aba mídias e storyboard o que eu falo em cada
    momento"): o quadro dela falando que ela dividiu vira dois momentos lá, como a união do storyboard vira um (regras.
    lugares_unidos). Só o momento "só você falando" ainda sem nada dela (regras.lugar_livre); a 2ª parte ganha um id e fica
    em d["lugar_novo"], que o "desfazer" do storyboard já junta de volta. Pode rodar de novo: o que já está dividido fica."""
    import regras
    ls = [dict(l) for l in lugares or []]
    tempo = lambda a, b: f"{mmss(a)} – {mmss(b)}"
    for d in sorted(divisoes or [], key=lambda d: d["t"]):
        if "borda" in d or d.get("imagem"):
            continue
        t = round(float(d["t"]), 3)
        L = next((l for l in ls if regras.lugar_livre(l) and l["de"] + 0.3 < t < l["ate"] - 0.3), None)
        if not L:
            continue
        nid = f"{L['id']}d{int(round(t * 100))}"
        while any(l.get("id") == nid for l in ls):
            nid += "b"
        novo = dict(L, id=nid, de=t, ate=L["ate"], fala=fala(t, L["ate"]), tempo=tempo(t, L["ate"]), dividido_de=L["id"])
        L.update(ate=t, fala=fala(L["de"], t), tempo=tempo(L["de"], t))
        ls.insert(ls.index(L) + 1, novo)
        d["lugar_novo"] = nid
    return ls


def aplicar(E, W):
    """leva as divisões do edicao.json pro plano: o trecho dela falando que atravessa cada ponto vira dois, a legenda que
    atravessa vira duas e o efeito que atravessa fica na parte em que termina. Pode rodar de novo: o que já foi dividido
    não divide outra vez. O plano é o mesmo em todo estilo (2026-12-04)."""
    for d in sorted(E.get("divisoes") or [], key=lambda d: d["t"]):
        t = float(d["t"])
        if "borda" in d:                        # a ponta do quadro: só segura o corte que já existia (trecho, nada mais)
            if E.get("trechos"):
                tr = E["trechos"]
                i = next((i for i, x in enumerate(tr) if x["de"] + 0.02 < t < x["ate"] - 0.02), None)
                if i is not None and tr[i].get("layout") in SO_FALANDO and not tr[i].get("midias"):
                    E["trechos"] = tr[:i] + [dict(tr[i], ate=round(t, 3)), dict(tr[i], de=round(t, 3), divisao=t)] + tr[i + 1:]
                    E["trechos"][i + 1].pop("alternativas", None)
            continue
        if d.get("imagem"):                     # quadro com foto: a 2ª parte com a imagem que ela escolheu
            xs = E.get("trechos") or []
            i = next((i for i, x in enumerate(xs) if isinstance(x, dict) and x["de"] + 0.02 < t < x["ate"] - 0.02
                      and x.get("midias")), None)
            if i is not None:
                a, b = dict(xs[i], ate=round(t, 3)), copy.deepcopy(dict(xs[i], de=round(t, 3), divisao=t))
                b.pop("alternativas", None)
                E["trechos"] = xs[:i] + [a, b] + xs[i + 1:]
            b = next((x for x in E.get("trechos") or [] if isinstance(x, dict) and abs(float(x.get("divisao", -9)) - t) < 0.02), None)
            if b is not None:
                _midia_da_parte(b, d)
        elif E.get("trechos"):
            tr = E["trechos"]
            i = next((i for i, x in enumerate(tr) if x["de"] + 0.02 < t < x["ate"] - 0.02), None)
            if i is not None and tr[i].get("layout") in SO_FALANDO and not tr[i].get("midias"):
                a = dict(tr[i], ate=round(t, 3))
                b = dict(tr[i], de=round(t, 3), divisao=t)
                b.pop("alternativas", None)
                E["trechos"] = tr[:i] + [a, b] + tr[i + 1:]
        _partir_legendas(E, W, palavra_de(W, t), d)
        for ef in E.get("efeitos_visuais") or []:
            if isinstance(ef, dict) and ef["de"] < t - 0.02 and ef["ate"] > t + 0.02:
                ef["de_antes_divisao"] = ef.get("de_antes_divisao", ef["de"])
                ef["de"] = round(t, 3)
    return E


def desfazer(E, t):
    """tira a divisão em t e volta o que ela mudou: os dois trechos viram um, a legenda volta inteira, o efeito volta
    pro quadro todo e o zoom que a divisão pôs sai."""
    sai = [d for d in E.get("divisoes") or [] if abs(float(d["t"]) - t) <= 0.02 and "borda" not in d]
    bordas = [float(d["t"]) for d in E.get("divisoes") or [] if abs(float(d.get("borda", -9)) - t) <= 0.02]
    E["divisoes"] = [d for d in E.get("divisoes") or [] if abs(float(d["t"]) - t) > 0.02 and abs(float(d.get("borda", -9)) - t) > 0.02]
    if not E["divisoes"]:
        E.pop("divisoes")
    for p in [t] + bordas:                    # os trechos que a divisão e as pontas presas partiram voltam a ser um
        tr = E.get("trechos") or []               # (a 1ª parte fica: com a imagem de agora)
        i = next((i for i, x in enumerate(tr) if i and isinstance(x, dict) and abs(float(x.get("divisao", -9)) - p) < 0.02), None)
        if i is not None:
            E["trechos"] = tr[:i - 1] + [dict(tr[i - 1], ate=tr[i]["ate"])] + tr[i + 1:]
    for d in sai:
        _juntar_legendas(E, d)
    for ef in E.get("efeitos_visuais") or []:
        if isinstance(ef, dict) and abs(ef["de"] - t) < 0.02 and "de_antes_divisao" in ef:
            ef["de"] = ef.pop("de_antes_divisao")
    if E.get("zooms_forcados"):
        E["zooms_forcados"] = [f for f in E["zooms_forcados"] if not (f.get("divisao") and f["de"] - 0.02 < t < f["ate"] + 0.02)]
    return E

