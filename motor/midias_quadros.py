"""Prévia de cada lugar no painel de mídias (Amanda, 2026-11-11): a aba Mídias mostra, em cada lugar, o vídeo dela
naquele momento com a foto escolhida já encaixada no jeito de mostrar (o layout do plano), a legenda escrita como vai
ficar e uma barra do vídeo inteiro com onde o lugar cai. Assim ela escolhe vendo o vídeo, não um número solto.

Pra cada lugar do midias.json, a partir do edicao.json (trecho que usa o lugar) e do vídeo já cortado (aroll.mp4):
- "quadro": um quadro dela no meio do trecho (cache/midias/quadro_<id>.jpg, 540x960);
- tela verde (recorte do padrão): "recorte" = ela sem fundo nesse quadro, cortada como o motor corta
  (topo da cabeça + corte_cabecas × altura do rosto), cache/midias/recorte_<id>.png, + "posicao";
- "de", "ate", "codigo" (layout), "ph" (placeholder), "caixa" (onde a mídia entra, % da tela), "ajuste",
  "irmaos" ({placeholder: caixa} dos outros lugares do mesmo trecho, ex.: as 3 faixas), "leg" (palavras da legenda no meio do trecho,
  [texto, tamanho 0/1/2]) e "leg_y" (centro da legenda, % da altura).
E no topo do midias.json: "duracao" (do vídeo cortado) e "fonte" (a fonte do vídeo, pra legenda da prévia).
Roda sozinho no fim do midias_miniaturas.py; rodar de novo se o plano mudar.

Uso: python motor/midias_quadros.py projetos/<slug>
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, e_thumb_youtube, layouts_de, estilos_de, tem_layouts_proprios

P = Projeto(sys.argv[1])
pj = P.dir
ARQ = os.path.join(pj, "midias.json")
OUT = os.path.join(pj, "cache", "midias")
os.makedirs(OUT, exist_ok=True)
D = json.load(open(ARQ, encoding="utf-8"))
import midias_arquivo as _MA
D0 = _MA.foto(D)   # o arquivo de quando começou: o que ela mudar enquanto isso volta no fim (juntar_dela)


def gravar(d):
    """midias.json de uma vez (2026-11-21, IMG_1238: duas gravações ao mesmo tempo deixaram um pedaço de uma no fim da
    outra e a aba Mídias não abria): escreve num arquivo ao lado e troca."""
    _MA.gravar(ARQ, d)


E = P.edicao() or {}
LAY = {v["codigo"]: v for g in ("bases", "insercao") for v in (layouts_de(P.S).get(g) or [])}   # os do padrão ou os universais
AROLL = P.path("composicao", "assets", "aroll.mp4")
SUBJ = P.path("cache", "subject.webm")
W = json.load(open(P.path("transcricao", "aroll.words.json"), encoding="utf-8")) if os.path.exists(P.path("transcricao", "aroll.words.json")) else []
ROSTO = (json.load(open(P.path("cache", "rosto.json"), encoding="utf-8")).get("rostos") or []) if os.path.exists(P.path("cache", "rosto.json")) else []
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", AROLL],
                           capture_output=True, text=True).stdout.strip() or 0)


def trecho_de(lid):
    for t in E.get("trechos", []):
        for ph, v in (t.get("midias") or {}).items():
            if v == lid or (isinstance(v, dict) and v.get("lugar") == lid):
                return t, ph
    # momento "só você falando" (sem mídia ligada): o trecho que contém o meio dele (pode ser um pedaço do trecho, cortado
    # nos quadros do storyboard)
    L = next((x for x in D.get("lugares", []) if x.get("id") == lid and x.get("so_falando")), None)
    if L:
        meio = (L["de"] + L["ate"]) / 2
        for t in E.get("trechos", []):
            if t.get("de", 9e9) - 0.01 <= meio < t.get("ate", -9) + 0.01:
                return t, None
    return None, None


# TODOS OS MOMENTOS NA ABA MÍDIAS (Amanda, 2026-11-23: "pode manter os momentos planejados como 'você falando', mas TODOS
# OS MOMENTOS DO VÍDEO PRECISAM aparecer na aba Mídias, com mídias vazias o jeito de mostrar 'só você falando', e a opção
# de eu carregar mídias se eu quiser ou incluir comentários para busca daquele momento"). Cada parte do vídeo sem momento
# vira um momento "só você falando" (sem opções): nos estilos com layouts, cada trecho do plano sem mídia; nos de cartões,
# o espaço entre cartões, em pedaços de até 4 s. O narrado já cobre o vídeo todo (lugares_narrado). Ela pode mandar a
# dela pelo "+" ou pedir na observação (o Claude busca só ali). Roda a cada preparação das prévias, sem refazer os outros.
def _fala(a, b):
    return " ".join(w["w"] for w in W if a - 0.01 <= w["s"] < b - 0.01).strip()


def _mm(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def completar_momentos():
    if P.S.get("modo") == "narrado":
        return []
    vivos = [l for l in D.get("lugares", []) if l.get("de") is not None and l.get("ate") is not None]
    cobre = lambda a, b: any(min(b, l["ate"]) - max(a, l["de"]) > 0.5 * (b - a) for l in vivos)
    partes = []
    if E.get("trechos"):
        partes = [(t["de"], t["ate"]) for t in E["trechos"] if t.get("de") is not None and t.get("ate") is not None
                  and not [c for c in (LAY.get(t.get("layout")) or {}).get("camadas", []) if c.get("tipo") == "midia"]]
    elif CARDS:
        dur = float(E.get("duracao") or 0)
        cs = sorted((c["de"], c["ate"]) for c in CARDS if c.get("de") is not None and c.get("ate") is not None)
        livres, t0 = [], 0.0
        for a, b in cs + [(dur, dur)]:
            if a - t0 > 0.8:
                livres.append((t0, a))
            t0 = max(t0, b)
        for a, b in livres:
            n = max(1, int(-(-(b - a) // 4.0)))
            partes += [(round(a + k * (b - a) / n, 2), round(a + (k + 1) * (b - a) / n, 2)) for k in range(n)]
    # um momento por quadro do storyboard (Amanda, 2026-11-23: "tinham frames na aba Storyboard que não aparecem na aba
    # Mídias ... deveriam aparecer TODOS os frames"): com o storyboard já feito, cada parte "só você falando" é dividida
    # nos cortes dos quadros dele (a troca de zoom corta um trecho em dois); o momento vazio feito antes também, se ela
    # ainda não mexeu nele
    sbf = P.path("storyboard", "momentos.json")
    cortes = sorted({round(q["de"], 2) for q in (json.load(open(sbf, encoding="utf-8")).get("momentos") or [])
                     if q.get("de") is not None}) if os.path.exists(sbf) else []
    def dividir(a, b):
        cs = [c for c in cortes if a + 0.3 < c < b - 0.3]
        return list(zip([a] + cs, cs + [b]))
    if cortes:
        intactos = [l for l in D.get("lugares", []) if l.get("so_falando") and not l.get("opcoes") and l.get("escolha") is None
                    and not l.get("nota") and not l.get("estilo_escolhido") and not l.get("uniao") and not l.get("oculto_por")]
        for l in intactos:
            pedacos = dividir(l["de"], l["ate"])
            if len(pedacos) > 1:
                D["lugares"].remove(l)
                partes.append((l["de"], l["ate"]))
        vivos = [l for l in D.get("lugares", []) if l.get("de") is not None and l.get("ate") is not None]
        partes = sorted({(round(x, 2), round(y, 2)) for a, b in partes for x, y in dividir(a, b)})
    ids = {l.get("id") for l in D.get("lugares", [])}
    novos = []
    for a, b in partes:
        for l in sorted(vivos, key=lambda x: x["de"]):     # nunca por cima de um momento que já existe: encosta nele
            if l["de"] - 0.05 <= a < l["ate"] - 0.05:
                a = l["ate"]
            if l["de"] + 0.05 < b <= l["ate"] + 0.05:
                b = l["de"]
        if b - a < 0.3 or cobre(a, b):
            continue
        k = 1
        while f"F{k}" in ids:
            k += 1
        ids.add(f"F{k}")
        novos.append({"id": f"F{k}", "tempo": f"{_mm(a)} – {_mm(b)}", "layout": "Só você falando", "placeholder": None,
                      "fala": _fala(a, b), "nota": "", "escolha": None, "de": round(a, 2), "ate": round(b, 2),
                      "codigo": "B1", "ph": None, "opcoes": [], "so_falando": True})
        vivos.append(novos[-1])        # o pedaço novo já conta como coberto
    if novos:
        D["lugares"] = sorted(D.get("lugares", []) + novos, key=lambda l: (l.get("de") is None, l.get("de") or 0, not l.get("so_midia")))
        print(f"momentos só você falando acrescentados na aba Mídias: {len(novos)}")
    return novos


def legenda_em(t):
    """o bloco de legenda falado no instante t: [[palavra, 0|1|2], ...] (|1 média, |2 grande; _ junta)."""
    for txt, i, j, *_ in E.get("legendas", []):
        if i < len(W) and W[i]["s"] - 0.05 <= t <= W[min(j, len(W) - 1)]["e"] + 0.3:
            out = []
            for parte in txt.replace(" / ", " ").split(" "):
                m = re.match(r"(.*?)\|([12])$", parte)
                if m:   # o nível vale pro grupo de palavras desde o último marcador
                    out.append([m.group(1).replace("_", " "), int(m.group(2))])
                elif parte:
                    out.append([parte.replace("_", " "), 0])
            return out
    return []


def rosto_em(t):
    if not ROSTO:
        return None
    return min(ROSTO, key=lambda r: abs(r[0] - t))


def caixa_do(lay, ph):
    for c in lay.get("camadas", []):
        if c.get("placeholder") == ph:
            fila = lay.get("fila") or {}
            if ph in (fila.get("placeholders") or []) and fila.get("zona_base"):
                return fila["zona_base"], c.get("ajuste", "conter")
            return c.get("caixa", [0, 0, 100, 100]), c.get("ajuste", "cobrir")
    return [0, 0, 100, 100], "cobrir"


def estilo_do(lay, ph):
    """cantos, sombra e moldura da mídia como o padrão manda (raio_pct/moldura_pct = % da largura da tela);
    na fila (fotos embaixo dela), os da fila. Sem raio no padrão = cantos retos."""
    fila = lay.get("fila") or {}
    if ph in (fila.get("placeholders") or []):
        return {"raio": fila.get("raio_pct", 0), "sombra": bool(fila.get("sombra")), "moldura": 0, "fila": True}
    c = next((c for c in lay.get("camadas", []) if c.get("placeholder") == ph), {})
    return {"raio": c.get("raio_pct", 0), "sombra": bool(c.get("sombra")), "moldura": c.get("moldura_pct", 0), "fila": False}


def caixa_sozinho(lay, ph, irmaos):
    """L09 com um print só: o card maior (caixa_sozinho)."""
    for c in lay.get("camadas", []):
        if c.get("placeholder") == ph and c.get("caixa_sozinho") and not irmaos:
            return c["caixa_sozinho"]
    return None


# "Jeito de mostrar" de cada lugar (Amanda, 2026-11-11): embaixo da prévia, ela troca o estilo daquele momento entre os
# que o padrão oferece (padrao.json -> estilos_painel: [{"codigo", "nome"}]). Grava "estilo_escolhido" no lugar; o Claude
# aplica no edicao.json antes do storyboard (o storyboard.py recusa enquanto não estiver aplicado).
ESTILOS = [(e["codigo"], e.get("curto") or e["nome"]) for e in estilos_de(P.S) if e.get("codigo") in LAY and not e.get("pendente")]
# estilos criados mas ainda sem especificação (padrao.json -> layouts_pendentes): aparecem como "em breve", sem clique
PENDENTES = [{"codigo": e["codigo"], "nome": e.get("curto") or e["nome"], "pendente": True} for e in estilos_de(P.S) if e.get("pendente")]


def estilo_painel(cod, nome, leg_padrao):
    ld = LAY[cod]
    cams = ld.get("camadas", [])
    m = next((c for c in cams if c.get("tipo") == "midia"), None)
    e = {"codigo": cod, "nome": nome, "pessoa": any(c.get("tipo") == "pessoa" for c in cams),
         "recorte": any(c.get("tipo") == "recorte" for c in cams), "leg_y": ld.get("legenda_centro", leg_padrao)}
    if m:
        cx, aj = caixa_do(ld, m["placeholder"])
        e.update({"caixa": m.get("caixa_sozinho") or cx, "ajuste": aj, "estilo": estilo_do(ld, m["placeholder"])})
        if e["recorte"]:
            rc = next(c for c in cams if c.get("tipo") == "recorte")
            pos = rc.get("posicao", "base-direita")
            e.update({"posicao": pos, "recorte_alt": rc.get("altura_pct", 40)})
            if ld.get("legenda_centro_por_posicao"):
                e["leg_y"] = ld["legenda_centro_por_posicao"].get(pos.split("-")[0], e["leg_y"])
    else:
        e["sem_midia"] = True   # só ela falando
    return e


def um(l):
    t, ph = trecho_de(l["id"])
    if not t:
        return
    lay = LAY.get(t["layout"], {})
    unido = len(l.get("uniao") or []) > 1   # momento unido na aba Mídias: o tempo dele é o dos momentos juntos, não o do 1º trecho
    proprio = unido or l.get("so_falando")    # o "só você falando" tem o tempo dele (um pedaço do trecho, às vezes)
    de_l, ate_l = (l.get("de"), l.get("ate")) if proprio and l.get("de") is not None and l.get("ate") is not None else (t["de"], t["ate"])
    meio = (de_l + ate_l) / 2
    q = os.path.join(OUT, f"quadro_{l['id']}.jpg")
    # o quadro só é tirado de novo quando muda o momento ou o vídeo cortado (2026-11-21: era refeito a cada rodada)
    _qch = f"{meio:.2f}:{int(os.path.getmtime(AROLL)) if os.path.exists(AROLL) else 0}"
    if not (os.path.exists(q) and l.get("quadro_chave") == _qch):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{meio:.2f}", "-i", AROLL, "-frames:v", "1",
                        "-vf", "scale=540:960", "-q:v", "4", q], capture_output=True, stdin=subprocess.DEVNULL)
        l["quadro_chave"] = _qch
    cx, aj = caixa_do(lay, ph)
    # os outros lugares do trecho; a 2ª e a 3ª foto que ELA escolheu neste mesmo momento (o aplicar_midias põe nas caixas
    # livres) não são outro momento: senão virava um "grupo" dele com ele mesmo e a página escondia o momento (2026-11-23)
    _dono = lambda v: v if isinstance(v, str) else (v or {}).get("lugar")
    irm = [p for p in (t.get("midias") or {}) if p != ph and _dono(t["midias"][p]) != l["id"]]
    cx = caixa_sozinho(lay, ph, irm) or cx
    # as caixas dos outros lugares do mesmo trecho (ex.: as 3 faixas), pra prévia mostrar onde cada uma fica
    irmaos = {p: {"caixa": caixa_do(lay, p)[0], "estilo": estilo_do(lay, p), "lugar": t["midias"][p] if isinstance(t["midias"][p], str) else t["midias"][p].get("lugar")} for p in irm}
    if unido and (l.get("de0") is None or l.get("ate0") is None):   # o que volta ao separar é o tempo do 1º trecho, guardado UMA
        l["de0"], l["ate0"] = round(t["de"], 2), round(t["ate"], 2)  # vez (2026-11-23: depois da união aplicada no plano, o trecho
                                                                    # já é o unido e o "separar" voltaria com o tempo errado)
    # o "só você falando" continua B1 mesmo num trecho com outro enquadramento dela (B2…): senão a página cobrava uma
    # mídia dele e o "Enviar escolhas" não liberava (2026-11-23)
    l.update({"de": round(de_l, 2), "ate": round(ate_l, 2), "codigo": "B1" if l.get("so_falando") else t["layout"], "ph": ph, "caixa": cx, "ajuste": aj, "estilo": estilo_do(lay, ph),
              "irmaos": irmaos,
              "leg": legenda_em(meio), "leg_y": lay.get("legenda_centro", 67),
              "pessoa": any(c.get("tipo") == "pessoa" for c in lay.get("camadas", [])),   # ela aparece atrás?
              "recorte_layout": any(c.get("tipo") == "recorte" for c in lay.get("camadas", []))})
    # thumbnail do YouTube nunca é cortada: marca a opção e, se o lugar é o celular (moldura), guarda o jeito que ela usa
    for o in l.get("opcoes", []):
        if e_thumb_youtube(o):
            o["thumb_youtube"] = True
    dest = (P.S.get("thumbnail_youtube") or {}).get("layout")
    cam = next((c for c in lay.get("camadas", []) if c.get("placeholder") == ph), {})
    l.pop("alt_thumb", None)
    if dest in LAY and not irm:   # vale pro celular do plano e pro celular escolhido como estilo
        ld = LAY[dest]
        ph2 = next(c["placeholder"] for c in ld["camadas"] if c.get("tipo") == "midia")
        l["alt_thumb"] = {"codigo": dest, "nome": ld.get("nome_simples", ""), "caixa": caixa_do(ld, ph2)[0],
                          "estilo": estilo_do(ld, ph2), "leg_y": ld.get("legenda_centro", l["leg_y"])}
    if os.path.exists(q):
        l["quadro"] = f"cache/midias/quadro_{l['id']}.jpg"
    # estilos que ela pode escolher pra este lugar (padrao.json -> estilos_painel), cada um com o desenho da prévia
    l.pop("estilos", None)
    for k in ("grupo", "parte_de", "parte_ate", "parte"):
        l.pop(k, None)
    l["layout_curto"] = next((e.get("curto") for e in (P.S.get("estilos_painel") or []) if e.get("codigo") == t["layout"] and e.get("curto")),
                             {"L13": "Três imagens empilhadas", "L15": "Embaixo", "L19": "Na sua frente"}.get(t["layout"], lay.get("nome_simples", "")))
    if ESTILOS:
        # jeito que saiu da lista (ex.: "Na sua frente", L19, 2026-11-17) continua só no lugar que já usa ele (vídeo antigo)
        _em_uso = [x for x in (t["layout"], l.get("estilo_escolhido")) if x and x in LAY and x not in dict(ESTILOS)
                   and any(c.get("tipo") == "midia" for c in LAY[x].get("camadas") or [])]
        _lista = ESTILOS + [(x, {"L19": "Na sua frente"}.get(x, LAY[x].get("nome_simples") or x)) for x in dict.fromkeys(_em_uso)]
        l["estilos"] = [e for e in (estilo_painel(c, nome, l["leg_y"]) for c, nome in _lista) if e] + PENDENTES
    if irm and ph is not None:   # momento com várias imagens juntas (três faixas, logos lado a lado): trocar o jeito vale pro grupo todo e
        # divide o trecho em partes seguidas, uma imagem por vez, na ordem do layout (Amanda, 2026-11-11); sem lugar de imagem
        # (ph None) não há o que dividir (2026-11-24: parava a prévia inteira)
        ordem = [c["placeholder"] for c in lay.get("camadas", []) if c.get("tipo") == "midia" and c.get("placeholder") in [ph] + irm]
        ids = list(dict.fromkeys(_dono(t["midias"][p]) for p in ordem))
        k, n = ordem.index(ph), len(ordem)
        passo = (t["ate"] - t["de"]) / n
        l.update({"grupo": ids, "parte": [k + 1, n], "parte_de": round(t["de"] + k * passo, 2), "parte_ate": round(t["de"] + (k + 1) * passo, 2)})
    rc = next((c for c in lay.get("camadas", []) if c.get("tipo") == "recorte"), None)
    rc_ok = rc or (l.get("estilos") and any(e.get("recorte") for e in l["estilos"]))   # tela verde só como escolha
    if not rc:
        rc = next((c for e in (l.get("estilos") or []) if e.get("recorte")
                   for c in LAY[e["codigo"]].get("camadas", []) if c.get("tipo") == "recorte"), None)
    if rc_ok and rc and os.path.exists(SUBJ):
        pos = t.get("posicao") or rc.get("posicao", "base-direita")
        if lay.get("legenda_centro_por_posicao"):
            l["leg_y"] = lay["legenda_centro_por_posicao"].get(pos.split("-")[0], l["leg_y"])
        tmp = os.path.join(OUT, f"_r_{l['id']}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-c:v", "libvpx-vp9", "-ss", f"{meio:.2f}", "-i", SUBJ,
                        "-frames:v", "1", tmp], capture_output=True, stdin=subprocess.DEVNULL)
        if os.path.exists(tmp):
            from PIL import Image
            im = Image.open(tmp).convert("RGBA")
            bb = im.split()[-1].getbbox()
            if bb:
                x0, y0, x1, y1 = bb
                r = rosto_em(meio)
                if r:   # topo da cabeça + corte_cabecas × altura do rosto (como o montar_layouts)
                    alt = (r[4] - r[2]) * im.height
                    y1 = min(y1, int(y0 + rc.get("corte_cabecas", 1.8) * alt + (r[2] * im.height - y0)))
                im = im.crop((x0, y0, x1, max(y1, y0 + 10)))
                im.thumbnail((400, 700))
                im.save(os.path.join(OUT, f"recorte_{l['id']}.png"))
                l["recorte"] = f"cache/midias/recorte_{l['id']}.png"
                l["posicao"] = pos
                l["recorte_alt"] = rc.get("altura_pct", 40)
            os.remove(tmp)


# ---- padrões sem layouts (amanda, topo-livre, basico; Amanda 2026-11-17: "precisa aparecer para todos os padrões") ----
# A foto entra como CARTÃO (gerar.py): a prévia desenha o cartão do padrão (largura, altura, cantos, sombra) por cima de um
# quadro dela no meio do momento. Lugar do cartão: o que o motor já usou (cache/cartoes.json, gravado pelo
# gerar.py) ou, antes da primeira montagem, a mesma conta do gerar.py (embaixo do queixo, com a legenda entre os dois).
CARDS = [c for c in (E.get("cards") or []) if isinstance(c, dict)] if not tem_layouts_proprios(P.S) and P.S.get("modo") != "narrado" else []
_EXATO = []
if CARDS and os.path.exists(P.path("cache", "cartoes.json")):
    try:
        _EXATO = [x for x in json.load(open(P.path("cache", "cartoes.json"), encoding="utf-8")).get("cartoes") or []
                  if (x.get("camada") or {}).get("tipo") == "midia"]
    except (ValueError, OSError):
        _EXATO = []
_FACE = []
if CARDS and os.path.exists(P.path("cache", "rosto_rapido.json")):
    _FACE = json.load(open(P.path("cache", "rosto_rapido.json"), encoding="utf-8")).get("rostos") or []


def um_card(l):
    if l.get("de") is None:
        return
    a, b = l["de"], l["ate"]
    c = max(CARDS, key=lambda x: min(b, x["ate"]) - max(a, x["de"]), default=None)
    if not c or min(b, c["ate"]) - max(a, c["de"]) <= 0:
        return
    CD, LG = P.S.get("cards") or {}, P.S.get("legenda") or {}
    from config import tela_segura
    TL = tela_segura(P.S)
    meio = (a + b) / 2
    q = os.path.join(OUT, f"quadro_{l['id']}.jpg")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{meio:.2f}", "-i", AROLL, "-frames:v", "1",
                    "-vf", "scale=540:960", "-q:v", "4", q], capture_output=True, stdin=subprocess.DEVNULL)
    raio_pct = round((CD.get("raio_px") or 0) / 1080 * 100, 2)
    estilo = {"raio": raio_pct, "sombra": bool(CD.get("sombra") and CD.get("sombra") != "none"), "moldura": 0, "fila": False}
    cap_h = LG.get("altura") or 0.04
    ex = next((x for x in _EXATO if abs(x["de"] - c["de"]) < 0.05), None)
    if c.get("tipo") == "tela-cheia":
        caixa, pessoa, leg_y = [0, 0, 100, 100], False, 80
    elif ex:
        bx, by, bw, bh = ex["camada"]["caixa"]
        caixa = [round(bx / 10.8, 2), round(by / 19.2, 2), round((bx + bw) / 10.8, 2), round((by + bh) / 19.2, 2)]
        pessoa, leg_y = True, round((by / 1920 - TL.get("folga_rosto", 0.02) - cap_h / 2) * 100, 1)
    else:
        pequeno = c.get("tipo") == "card-pequeno"
        w = CD.get("largura_pequeno" if pequeno else "largura", 0.8)
        h = CD.get("altura_pequeno" if pequeno else "altura", 0.25)
        chins = [r[4] for r in _FACE if a - 0.15 <= r[0] <= b + 0.15]
        gap = TL.get("folga_rosto", 0.02)
        regiao = max(CD.get("posicao", 0.47), (max(chins) + gap) if chins else 0)
        topo = min(regiao + cap_h + gap, TL["seguro_base"] - h)
        caixa = [round((0.5 - w / 2) * 100, 2), round(topo * 100, 2), round((0.5 + w / 2) * 100, 2), round((topo + h) * 100, 2)]
        pessoa, leg_y = True, round((regiao + cap_h / 2) * 100, 1)
    l.update({"codigo": "CARD", "ph": "card", "caixa": caixa, "ajuste": "conter" if c.get("tipo") == "noticia" else "cobrir",
              "estilo": estilo, "irmaos": {}, "leg": legenda_em(meio), "leg_y": leg_y, "pessoa": pessoa, "recorte_layout": False,
              "layout_curto": "Cartão do estilo"})
    # jeitos de mostrar (Amanda, 2026-11-17, todo padrão): "Cartão do estilo" (o de sempre) + os universais; a legenda
    # fica no lugar do padrão em todos (decisão dela: a foto desvia da legenda, nunca o contrário)
    l["estilos"] = [{"codigo": "CARD", "nome": "Cartão do estilo", "pessoa": pessoa, "recorte": False, "leg_y": leg_y,
                     "caixa": caixa, "ajuste": l["ajuste"], "estilo": estilo}]
    for cod, nome in ESTILOS:
        if cod == "CARD":
            continue
        e = estilo_painel(cod, nome, leg_y)
        if e:
            e["leg_y"] = leg_y
            l["estilos"].append(e)
    if os.path.exists(q):
        l["quadro"] = f"cache/midias/quadro_{l['id']}.jpg"


# --so <lugar>: só aquele lugar (a página pede o recorte dela ao escolher tela verde ou topo mesclado; 2026-11-18)
SO = sys.argv[sys.argv.index("--so") + 1] if "--so" in sys.argv else None
# --jeitos: só completa a lista de jeitos de cada lugar (jeito novo do editor num vídeo antigo; o servidor chama ao abrir a
# aba Mídias, 2026-11-18) — não refaz os quadros e grava só a lista, por cima do arquivo de agora
JEITOS = "--jeitos" in sys.argv
if not SO and not JEITOS and "--recortes" not in sys.argv:
    completar_momentos()
with ThreadPoolExecutor(6) as ex:
    list(ex.map(um_card if CARDS else um, [] if JEITOS else [l for l in D.get("lugares", []) if (not SO or l.get("id") == SO) and not l.get("so_midia")]))
# o momento "só a mídia" (insert, 2026-11-24): o vídeo dela pausa, então a prévia é preta com a mídia em tela inteira
_SM = [l for l in D.get("lugares", []) if l.get("so_midia")]
if _SM:
    _preto = os.path.join(OUT, "quadro_preto.jpg")
    if not os.path.exists(_preto):
        from PIL import Image as _Im
        _Im.new("RGB", (540, 960)).save(_preto, quality=90)
    for l in _SM:
        l.update({"quadro": "cache/midias/quadro_preto.jpg", "caixa": [0, 0, 100, 100], "ajuste": "cobrir", "estilo": {}, "pessoa": False,
                  "irmaos": {}, "leg": None, "codigo": "L01", "estilo_escolhido": "L01",
                  "estilos": [{"codigo": "L01", "nome": "B-roll na tela inteira", "caixa": [0, 0, 100, 100], "ajuste": "cobrir", "estilo": {}}]})
# padrão narrado (produzido; Amanda 2026-11-17): o Jeito de mostrar também. Só a voz, então onde ela estaria fica preto;
# a tela verde (precisa dela recortada) e as animações não entram. "Tela inteira" é o de sempre do padrão.
if P.S.get("modo") == "narrado":
    _nomes = dict((c, n) for c, n in ((e["codigo"], e.get("curto") or e["nome"]) for e in estilos_de(P.S)))
    _lista = [("L01", "Tela inteira (do estilo)"), ("B1", "Só a sua voz (tela preta)"), ("L08", _nomes.get("L08", "L08")),
              ("L09", "Topo"), ("L09G", "Topo maior"), ("L15", "Embaixo"), ("L15G", "Embaixo maior"), ("L12", _nomes.get("L12", "L12"))]
    # a prévia mostra cada jeito onde ele fica de verdade (as mesmas contas do montar_narrado: fundo preto, imagem inteira)
    import montar_narrado as _mn, narrado as _nr
    from config import tela_segura as _ts
    _tl, _px = _ts(P.S), round(P.S["legenda"]["tamanho_pct_altura"] * 1920)
    _cy = _nr.centro_legenda(P.S, _px)[1]

    def _caixa(c):
        if c in ("L01", "B1"):
            return {"leg_y": round(_cy / 19.2, 1)} if c == "B1" else {}
        box, cam, cyj = _mn.caixa_jeito(c, _cy, _px, _tl, P.S)
        if not box:
            return {}
        return {"caixa": [round(box[0] / 10.8, 1), round(box[1] / 19.2, 1), round(box[2] / 10.8, 1), round(box[3] / 19.2, 1)],
                "ajuste": "conter", "pessoa": False, "leg_y": round(cyj / 19.2, 1),
                "estilo": {k: cam[c2] for k, c2 in (("raio", "raio_pct"), ("moldura", "moldura_pct")) if cam.get(c2)}}
    # prévia à esquerda de cada momento (Amanda, 2026-11-17: "precisa aparecer em todos os padrões"): no produzido não
    # há ela, então o fundo é preto e a foto escolhida entra no jeito; a legenda daquele momento no meio da tela
    _preto = os.path.join(OUT, "quadro_preto.jpg")
    if not os.path.exists(_preto):
        from PIL import Image as _Im
        _Im.new("RGB", (540, 960)).save(_preto, quality=90)
    for l in D.get("lugares", []):
        l["codigo"], l["layout_curto"] = "L01", "Tela inteira (do estilo)"
        l["estilos"] = [dict({"codigo": c, "nome": n, "sem_midia": c == "B1"}, **_caixa(c)) for c, n in _lista]
        if l.get("de") is not None and l.get("ate") is not None:
            l.update({"quadro": "cache/midias/quadro_preto.jpg", "caixa": [0, 0, 100, 100], "ajuste": "cobrir", "estilo": {},
                      "pessoa": False, "irmaos": {}, "leg": legenda_em((l["de"] + l["ate"]) / 2), "leg_y": round(_cy / 19.2, 1)})
# jeito novo do editor chega em todo vídeo (2026-11-18: o Topo mesclado não aparecia no C0286 nem nos lugares do C0290
# que não passam pelo um()): todo lugar com a lista de jeitos ganha os que faltam, na ordem do padrão, sem mexer na escolha
if P.S.get("modo") != "narrado" and ESTILOS:
    _ordem = [c for c, _ in ESTILOS]
    for l in D.get("lugares", []):
        if not l.get("estilos") or l.get("so_midia"):
            continue
        _tem = {e.get("codigo") for e in l["estilos"]}
        for c, nome in ESTILOS:
            if c not in _tem:
                e = estilo_painel(c, nome, l.get("leg_y", 67))
                if e:
                    l["estilos"].append(e)
        l["estilos"].sort(key=lambda e: _ordem.index(e["codigo"]) if e.get("codigo") in _ordem else len(_ordem))
# VOCÊ RECORTADA NA PRÉVIA (Amanda, 2026-11-18: "a prévia da tela verde funciona como deveria?"): desde 2026-11-17 o
# recorte é feito só no momento, na montagem, então a prévia não tinha ela sem fundo. Agora, no lugar cujo jeito
# escolhido recorta (tela verde, topo mesclado), o motor recorta UM quadro (o do meio do momento; ~10 s,
# hyperframes remove-background numa imagem) e guarda em cache/midias/recq_<lugar>_<tempo>.png. Com o recorte do vídeo
# inteiro (vídeos antigos), usa o quadro dele. l["recorte"] = ela cortada como a tela verde corta; l["recorte_cheio"] =
# o quadro inteiro sem fundo (o topo mesclado põe ela no mesmo lugar, deslizada, na frente da imagem).
RECORTA = {c for c, L_ in LAY.items() if any(x.get("tipo") == "recorte" for x in L_.get("camadas", []))}


# Velocidade (Amanda, 2026-11-18: "dá pra fazer mais rápido que 15 s? … precisa ter uma solução pra Windows"): o
# hyperframes remove-background gasta ~9 s só pra carregar o modelo, a cada chamada.
#  - Mac: o recorte de pessoas do próprio sistema (Apple Vision, VNGeneratePersonSegmentationRequest, qualidade
#    equilibrada): ~0,2 s por quadro. Só pra prévia: o vídeo continua com o recorte fino do remove-background.
#  - Windows/Linux: todos os lugares de uma vez, ADIANTADO (motor/midias_quadros.py <pj> --recortes, em segundo plano,
#    no fim de cada preparação da aba): um vídeo com um quadro por lugar e UMA chamada do remove-background (o modelo
#    carrega uma vez só; ~9 s + ~0,3 s por lugar). Quando ela escolhe a tela verde, o recorte já está pronto.
def _vision():
    if sys.platform != "darwin":
        return False
    try:
        import Quartz, Vision  # noqa: F401
        return True
    except Exception:
        return False


def _vision_um(src, dst):
    import numpy as np
    import Quartz, Vision
    from Foundation import NSURL
    from PIL import Image
    req = Vision.VNGeneratePersonSegmentationRequest.alloc().initWithCompletionHandler_(None)
    req.setQualityLevel_(1)       # equilibrada (0,2 s); a "precisa" leva ~2 s e quase não muda numa prévia
    Vision.VNImageRequestHandler.alloc().initWithURL_options_(NSURL.fileURLWithPath_(src), None).performRequests_error_([req], None)
    res = req.results()
    if not res:
        return False
    pb = res[0].pixelBuffer()
    Quartz.CVPixelBufferLockBaseAddress(pb, 0)
    mw, mh, bpr = Quartz.CVPixelBufferGetWidth(pb), Quartz.CVPixelBufferGetHeight(pb), Quartz.CVPixelBufferGetBytesPerRow(pb)
    m = np.frombuffer(Quartz.CVPixelBufferGetBaseAddress(pb).as_buffer(bpr * mh), np.uint8).reshape(mh, bpr)[:, :mw].copy()
    Quartz.CVPixelBufferUnlockBaseAddress(pb, 0)
    im = Image.open(src).convert("RGBA")
    im.putalpha(Image.fromarray(m).resize(im.size, Image.BILINEAR))
    im.save(dst)
    return True


# Rosto no próprio quadro do lugar (Amanda, 2026-11-21: na tela dividida do IMG_1238 ela aparecia cortada no pé da
# tela): antes do mapa do rosto existir (ele só é feito na montagem), a prévia chutava o rosto em 22% da altura e
# empurrava o vídeo dela pra baixo demais (a cabeça dela estava em 44%). Agora a prévia acha o rosto no quadro do
# lugar: Mac = Apple Vision (~0,1 s), Windows/Linux = o detector de rostos do OpenCV. Mesmo formato do rosto.py:
# [x0, topo da cabeça (com cabelo), x1, queixo], em fração da tela. Guardado em cache/midias/rostos.json.
_ROSTOS_Q = os.path.join(OUT, "rostos.json")
try:
    _RQ = json.load(open(_ROSTOS_Q, encoding="utf-8"))
except Exception:
    _RQ = {}


def rosto_do_quadro(img):
    """Maior rosto do quadro (caminho relativo ao projeto ou absoluto). None se não achar."""
    if not img:
        return None
    src = img if os.path.isabs(img) else os.path.join(pj, img)
    if not os.path.exists(src):
        return None
    chave = f"{os.path.basename(src)}:{int(os.path.getmtime(src))}"
    if chave in _RQ:
        return _RQ[chave]
    r = None
    try:
        if _vision():
            import Vision
            from Foundation import NSURL
            req = Vision.VNDetectFaceRectanglesRequest.alloc().init()
            Vision.VNImageRequestHandler.alloc().initWithURL_options_(NSURL.fileURLWithPath_(src), None).performRequests_error_([req], None)
            cx = [(o.boundingBox().origin.x, 1 - o.boundingBox().origin.y - o.boundingBox().size.height,
                   o.boundingBox().origin.x + o.boundingBox().size.width, 1 - o.boundingBox().origin.y) for o in (req.results() or [])]
        else:
            import cv2
            im = cv2.imread(src, cv2.IMREAD_GRAYSCALE)
            hh, ww = im.shape[:2]
            det = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
            cx = [(x / ww, y / hh, (x + w) / ww, (y + h) / hh) for x, y, w, h in det.detectMultiScale(im, 1.1, 5, minSize=(ww // 20, ww // 20))]
        if cx:
            x0, y0, x1, y1 = max(cx, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
            h = y1 - y0
            # a caixa do detector vai da sobrancelha ao queixo; o topo da cabeça (com cabelo) fica ~0,5 altura acima (como o rosto.py)
            r = [round(max(0.0, x0 - 0.1 * h), 4), round(max(0.0, y0 - 0.5 * h), 4), round(min(1.0, x1 + 0.1 * h), 4), round(min(1.0, y1), 4)]
    except Exception:
        r = None
    _RQ[chave] = r
    for k in [k for k in _RQ if k.split(":")[0] == os.path.basename(src) and k != chave]:
        _RQ.pop(k)   # o quadro foi refeito: a medida do de antes sai (o arquivo não cresce pra sempre)
    try:   # de uma vez: duas rodadas juntas nunca deixam o arquivo pela metade
        import json_seguro
        json_seguro.gravar(_ROSTOS_Q, _RQ)
    except Exception:
        pass
    return r


def recortar_quadros(pares):
    """[(quadro.png, recortado.png)]: Mac = Vision, um por um; os outros = uma chamada só do remove-background."""
    pares = [(a, b) for a, b in pares if os.path.exists(a)]
    if not pares:
        return
    if _vision():
        for a, b in pares:
            try:
                _vision_um(a, b)
            except Exception:
                pass
        if all(os.path.exists(b) for _, b in pares):
            return
        pares = [(a, b) for a, b in pares if not os.path.exists(b)]
    from config import hyperframes
    if len(pares) == 1:
        subprocess.run([*hyperframes(), "remove-background", pares[0][0], "-o", pares[0][1]], capture_output=True,
                       text=True, stdin=subprocess.DEVNULL)
        return
    import shutil, tempfile
    tmp = tempfile.mkdtemp(dir=OUT)
    try:
        for k, (a, _) in enumerate(pares):
            shutil.copy(a, os.path.join(tmp, f"f_{k:04d}.png"))
        mp4, webm = os.path.join(tmp, "q.mp4"), os.path.join(tmp, "q.webm")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "2", "-i", os.path.join(tmp, "f_%04d.png"),
                        "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", mp4], capture_output=True, stdin=subprocess.DEVNULL)
        subprocess.run([*hyperframes(), "remove-background", mp4, "-o", webm], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-c:v", "libvpx-vp9", "-i", webm, "-vsync", "0",
                        os.path.join(tmp, "r_%04d.png")], capture_output=True, stdin=subprocess.DEVNULL)
        for k, (_, b) in enumerate(pares):
            r = os.path.join(tmp, f"r_{k + 1:04d}.png")
            if os.path.exists(r):
                shutil.move(r, b)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _arq_recorte(l):
    meio = round((l["de"] + l["ate"]) / 2, 2)
    return os.path.join(OUT, f"recq_{l['id']}_{meio:.2f}.png"), meio


def preparar_recortes(lugares):
    """recorta os quadros que faltam desses lugares (com o recorte do vídeo inteiro, usa o quadro dele)."""
    pares = []
    for l in lugares:
        if l.get("de") is None or l.get("ate") is None:
            continue
        fq, meio = _arq_recorte(l)
        if os.path.exists(fq):
            continue
        if os.path.exists(SUBJ):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-c:v", "libvpx-vp9", "-ss", f"{meio:.2f}", "-i", SUBJ,
                            "-frames:v", "1", fq], capture_output=True, stdin=subprocess.DEVNULL)
            continue
        src = os.path.join(OUT, f"_q_{l['id']}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{meio:.2f}", "-i", AROLL, "-frames:v", "1", src],
                       capture_output=True, stdin=subprocess.DEVNULL)
        pares.append((src, fq))
    recortar_quadros(pares)
    for a, _ in pares:
        if os.path.exists(a):
            os.remove(a)


def quadro_recortado(l, gerar):
    fq, meio = _arq_recorte(l)
    if not os.path.exists(fq) and (gerar or os.path.exists(SUBJ)):
        preparar_recortes([l])
    return (fq if os.path.exists(fq) else None), meio


def recorte_na_previa(l):
    if l.get("de") is None or l.get("ate") is None:
        return
    cod = l.get("estilo_escolhido") or l.get("codigo")
    fq, meio = quadro_recortado(l, cod in RECORTA)
    if not fq:
        return
    from PIL import Image
    im = Image.open(fq).convert("RGBA")
    ch = im.resize((540, 960))
    ch.save(os.path.join(OUT, f"recorte_cheio_{l['id']}.png"))
    l["recorte_cheio"] = f"cache/midias/recorte_cheio_{l['id']}.png"
    bb = im.split()[-1].getbbox()
    if not bb:
        return
    rc = next((c for c in (LAY.get("L20") or {}).get("camadas", []) if c.get("tipo") == "recorte"), {})
    x0, y0, x1, y1 = bb
    r = rosto_em(meio) if ROSTO else None
    if not r and _FACE:
        r = min(_FACE, key=lambda x: abs(x[0] - meio))
    if r:   # topo da cabeça + corte_cabecas × altura do rosto (como o montar_layouts)
        alt = (r[4] - r[2]) * im.height
        y1 = min(y1, int(y0 + rc.get("corte_cabecas", 1.8) * alt + (r[2] * im.height - y0)))
    cr = im.crop((x0, y0, x1, max(y1, y0 + 10)))
    cr.thumbnail((400, 700))
    cr.save(os.path.join(OUT, f"recorte_{l['id']}.png"))
    l["recorte"] = f"cache/midias/recorte_{l['id']}.png"
    l["posicao"] = l.get("posicao") or rc.get("posicao", "base-direita")
    l["recorte_alt"] = rc.get("altura_pct", 40)


if P.S.get("modo") != "narrado":
    TODOS = "--recortes" in sys.argv     # Windows/Linux: todos os lugares de uma vez, adiantado
    _alvo = [l for l in D.get("lugares", []) if not SO or l.get("id") == SO]
    if TODOS:
        preparar_recortes(_alvo)
    else:
        preparar_recortes([l for l in _alvo if (l.get("estilo_escolhido") or l.get("codigo")) in RECORTA])
    for l in _alvo:
        recorte_na_previa(l)
    if not SO and not TODOS and not _vision() and not os.path.exists(SUBJ):
        # sem o Vision: adianta o recorte de todos os lugares em segundo plano (pronto quando ela escolher a tela verde)
        subprocess.Popen([sys.executable, "-I", os.path.abspath(__file__), pj, "--recortes"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

# animação de cada lugar na prévia (Amanda, 2026-11-17: "escolho uma animação e não acontece nada"): a página toca a
# animação escolhida com as fotos dela, nas MESMAS posições e tempos que a montagem usa (motor/animacoes.planejar, com o
# rosto dela no meio do momento). Desde 2026-11-23 a conta é feita só quando ela escolhe a animação (servidor →
# animacoes.planos, < 1 ms): aqui fica só o rosto usado (`anim_rosto`); a conta de tudo em todo momento saiu do arquivo.
if P.S.get("modo") != "narrado":
    import animacoes as _AN
    from config import tela_segura as _tsa
    _TLA = _tsa(P.S)
    _ROS = ROSTO or _FACE

    def _face(t):
        r = min(_ROS, key=lambda x: abs(x[0] - t)) if _ROS else None
        return [r[1], r[2], r[3], r[4]] if r and abs(r[0] - t) < 1.5 else None
    for l in D.get("lugares", []):
        if l.get("de") is None or l.get("ate") is None:
            continue
        if "anim_rosto" in l and ((SO and l.get("id") != SO) or "--recortes" in sys.argv):
            continue   # só o lugar pedido (o resto já tem o rosto da animação e o arquivo junta: nada refeito à toa)
        f, du = _face((l["de"] + l["ate"]) / 2) or rosto_do_quadro(l.get("quadro")), max(l["ate"] - l["de"], 0.5)
        l["anim_rosto"] = f
        l.pop("anim_planos", None)    # a conta de todas as animações (até 2026-11-23): sai do arquivo
        l.pop("anim_dur", None)
        # Topo maior / Embaixo maior: a prévia mostra ela deslizada e a foto na faixa (mesma conta da montagem)
        import regras as _rg
        _CP = P.S.get("legenda") or {}
        _lh = (_CP.get("altura") or 0.045) * max(1, min(_CP.get("linhas_max") or 2, 3)) if not tem_layouts_proprios(P.S) \
            else (_CP.get("tamanho_px", 62) * 1.4 / 1920)
        for e in l.get("estilos") or []:
            _ms = (LAY.get(e.get("codigo")) or {}).get("mesclado")
            if _ms and _ms.get("divisao_pct"):   # Tela dividida: a mesma conta da montagem (regras.tela_dividida)
                dy, lt = _rg.tela_dividida(f or [0.3, 0.22, 0.7, 0.45], _TLA, _lh, _ms["divisao_pct"] / 100,
                                           _ms.get("degrade", [54, 66])[1] / 100, _ms.get("desce_max_pct", 50) / 100)
                e.update({"caixa": [0, 0, 100, _ms.get("imagem_pct", 66)], "ajuste": "cobrir", "estilo": {"degrade": _ms.get("degrade", [54, 66])},
                          "pessoa": True, "desliza_y": round(dy, 4), "dividida": True, "recorte": False, "leg_y": round((lt + _lh / 2) * 100, 1)})
                continue
            if _ms:   # Topo mesclado: ela desce, a foto no alto em degradê (mesma conta da montagem: regras.topo_mesclado)
                dy, lt = _rg.topo_mesclado(f or [0.3, 0.22, 0.7, 0.45], _TLA, _lh, _ms.get("cabeca_pct", 46) / 100, _ms.get("desce_max_pct", 30) / 100)
                e.update({"caixa": [0, 0, 100, _ms.get("imagem_pct", 64)], "ajuste": "cobrir", "estilo": {"degrade": _ms.get("degrade", [56, 64])},
                          "pessoa": True, "desliza_y": round(dy, 4), "mesclado": True, "recorte": False, "leg_y": round((lt + _lh / 2) * 100, 1)})
                continue
            _pn = (LAY.get(e.get("codigo")) or {}).get("painel")
            if not _pn:
                continue
            dy, cx, lt = _rg.desliza_trecho(f or [0.3, 0.22, 0.7, 0.45], _pn, _lh, _TLA)
            e.update({"caixa": cx, "ajuste": "cobrir", "estilo": {}, "pessoa": True, "desliza_y": round(dy, 4),
                      "leg_y": round((lt + _lh / 2) * 100, 1)})
D["duracao"] = round(dur, 2)


def pontos_insert():
    """os momentos antes dos quais a mídia que pausa o vídeo (insert) pode entrar, pelo id (o tempo anda; o id não)."""
    if P.S.get("modo") == "narrado":
        return []
    blocos = [(W[i]["s"], W[j]["e"]) for _, i, j, *_ in E.get("legendas", []) if j < len(W)]
    jan = [(x["de"], x["ate"]) for c in ("texto_atras", "topo_mesclado", "caixa_topo") for x in E.get(c) or []
           if isinstance(x, dict) and isinstance(x.get("de"), (int, float)) and isinstance(x.get("ate"), (int, float))]
    jan += [(0, x["ate"]) for x in (E.get("gancho"), E.get("titulo")) if isinstance(x, dict) and isinstance(x.get("ate"), (int, float))]
    fim = (E.get("final_preto") or {}).get("de") or dur
    Ls = sorted([l for l in D.get("lugares", []) if l.get("de") is not None and not l.get("oculto_por")], key=lambda l: (l["de"], not l.get("so_midia")))
    return list(dict.fromkeys(b["id"] for a, b in zip(Ls, Ls[1:]) if not a.get("so_midia") and not b.get("so_midia")
                              and b["de"] - a["de"] > 0.3 and b.get("id") not in (a.get("grupo") or [])      # nunca dentro de um grupo
                              and 0.5 < b["de"] < fim - 0.5 and not any(s + 0.01 < b["de"] < e - 0.01 for s, e in blocos + jan)))


if not SO and "--recortes" not in sys.argv:      # também no --jeitos: a página tem os pontos ao abrir (2026-11-24)
    D["pontos_insert"] = pontos_insert()
fa = (P.S.get("fonte") or {}).get("arquivo")
if fa:
    D["fonte"] = f"/fonte/{P.p.get('padrao')}/{fa}"
D["leg_escala"] = __import__("config").escala_legenda(P.p.get("legenda_escala") or 1)   # tamanho da legenda escolhido (só a proporção)
if SO or "--recortes" in sys.argv or JEITOS:   # um lugar (ou só os recortes, ou só os jeitos): grava só o que é da prévia, por cima do arquivo de agora
    _por = {l.get("id"): l for l in D.get("lugares", [])}
    # só o que esta rodada mudou entra; o que ela clicou e o que outro script gravou enquanto isso ficam (juntar3)
    for l in D.get("lugares", []):
        if not SO or l.get("id") == SO:
            l.pop("recortando", None)
    _MA.salvar_juntando(ARQ, D0, D)
    sys.exit(0)
_MA.salvar_juntando(ARQ, D0, D)   # o que ela clicou e o que outro script gravou enquanto as prévias eram feitas fica
print(f"prévias do painel: {sum(1 for l in D.get('lugares', []) if l.get('quadro'))} lugares,"
      f" {sum(1 for l in D.get('lugares', []) if l.get('recorte'))} com tela verde")
