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
from config import Projeto, e_thumb_youtube

P = Projeto(sys.argv[1])
pj = P.dir
ARQ = os.path.join(pj, "midias.json")
OUT = os.path.join(pj, "cache", "midias")
os.makedirs(OUT, exist_ok=True)
D = json.load(open(ARQ, encoding="utf-8"))
E = P.edicao() or {}
LAY = {v["codigo"]: v for g in ("bases", "insercao") for v in (P.S.get("layouts", {}).get(g) or [])}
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
    return None, None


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
ESTILOS = [(e["codigo"], e.get("curto") or e["nome"]) for e in (P.S.get("estilos_painel") or []) if e.get("codigo") in LAY and not e.get("pendente")]
# estilos criados mas ainda sem especificação (padrao.json -> layouts_pendentes): aparecem como "em breve", sem clique
PENDENTES = [{"codigo": e["codigo"], "nome": e.get("curto") or e["nome"], "pendente": True} for e in (P.S.get("estilos_painel") or []) if e.get("pendente")]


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
    meio = (t["de"] + t["ate"]) / 2
    q = os.path.join(OUT, f"quadro_{l['id']}.jpg")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{meio:.2f}", "-i", AROLL, "-frames:v", "1",
                    "-vf", "scale=540:960", "-q:v", "4", q], capture_output=True, stdin=subprocess.DEVNULL)
    cx, aj = caixa_do(lay, ph)
    irm = [p for p in (t.get("midias") or {}) if p != ph]
    cx = caixa_sozinho(lay, ph, irm) or cx
    # as caixas dos outros lugares do mesmo trecho (ex.: as 3 faixas), pra prévia mostrar onde cada uma fica
    irmaos = {p: {"caixa": caixa_do(lay, p)[0], "estilo": estilo_do(lay, p), "lugar": t["midias"][p] if isinstance(t["midias"][p], str) else t["midias"][p].get("lugar")} for p in irm}
    l.update({"de": round(t["de"], 2), "ate": round(t["ate"], 2), "codigo": t["layout"], "ph": ph, "caixa": cx, "ajuste": aj, "estilo": estilo_do(lay, ph),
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
                             {"L13": "Três imagens empilhadas", "L15": "Fotos embaixo de você"}.get(t["layout"], lay.get("nome_simples", "")))
    if ESTILOS:
        l["estilos"] = [e for e in (estilo_painel(c, nome, l["leg_y"]) for c, nome in ESTILOS) if e] + PENDENTES
    if irm:   # momento com várias imagens juntas (três faixas, logos lado a lado): trocar o jeito vale pro grupo todo e
        # divide o trecho em partes seguidas, uma imagem por vez, na ordem do layout (Amanda, 2026-11-11)
        ordem = [c["placeholder"] for c in lay.get("camadas", []) if c.get("tipo") == "midia" and c.get("placeholder") in (t.get("midias") or {})]
        ids = [(t["midias"][p] if isinstance(t["midias"][p], str) else t["midias"][p].get("lugar")) for p in ordem]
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


with ThreadPoolExecutor(6) as ex:
    list(ex.map(um, D.get("lugares", [])))
D["duracao"] = round(dur, 2)
fa = (P.S.get("fonte") or {}).get("arquivo")
if fa:
    D["fonte"] = f"/fonte/{P.p.get('padrao')}/{fa}"
D["leg_escala"] = __import__("config").escala_legenda(P.p.get("legenda_escala") or 1)   # tamanho da legenda escolhido (só a proporção)
json.dump(D, open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"prévias do painel: {sum(1 for l in D.get('lugares', []) if l.get('quadro'))} lugares,"
      f" {sum(1 for l in D.get('lugares', []) if l.get('recorte'))} com tela verde")
