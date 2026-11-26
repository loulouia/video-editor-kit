"""Plano do MODO NARRADO (padrao.json -> "modo": "narrado"; padrão produzido, Amanda 2026-11-14).

Só a voz de quem fala; na tela, imagens em tela cheia trocando no ritmo da fala (~0,75 s, no começo de uma palavra),
cada uma com movimento, legenda pequena no meio juntando até 3 palavras, colagem de abertura, print do perfil e tela de
cor com data ou valor (o valor conta subindo).

O que o Claude escreve no edicao.json (tempos do A-roll, caminhos relativos a composicao/assets/):
  "assuntos":  [{"id": "M1", "de": 0, "ate": 4.2, "tema": "Apple"}]   — cada assunto é um LUGAR da aba Mídias (mesmo id)
  "especiais": [{"tipo": "colagem", "de": 0, "ate": 2.0, "titulo": "...", "nome": "...", "fotos": ["img/a.jpg", ...],
                 "recorte": "img/pessoa.png" (opcional, PNG sem fundo), "objeto": "img/carro.png" (opcional),
                 "etiquetas": ["quiet luxury", "alpine life", "Lifestyle"]},
                {"tipo": "perfil", "de": 2.0, "ate": 3.0, "arquivo": "img/perfil.png"},
                {"tipo": "tela_cor", "de": 15.0, "ate": 15.8, "contador": {"valor": 440000, "prefixo": "R$ "}} (contador opcional)]
  "midias_fixas": {"<de do trecho>": "img/x.jpg"}  — troca de um quadro só, escolhida no storyboard (vence o rodízio)
Este script escreve (e reescreve a cada mudança): "duracao", "trechos" (um por troca de imagem, com layout, mídia e
movimento) e "legendas" ([texto, i, j] = blocos de até 3 palavras do aroll.words.json).

As imagens de cada assunto vêm do midias.json (lugar com o mesmo id): a escolhida primeiro, depois as outras opções que
têm arquivo no computador; opção com "tirada": true (ela pediu na observação) não entra.

Uso: python motor/narrado.py projetos/<video>            (plano: trechos + legendas)
     python motor/narrado.py projetos/<video> trocas     (as "Outras opções" que ela escolheu no storyboard viram
                                                          midias_fixas: só aquele quadro muda; depois refazer o storyboard)
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ, tela_segura
import regras

MOVS = ["zoom_entrada", "deslize_esq", "aproximacao_lenta", "zoom_entrada", "deslize_dir", "aproximacao_lenta"]
LAYOUT_ESPECIAL = {"tela_cor": "N2", "colagem": "N3", "perfil": "N4"}
EXT_VIDEO = (".mp4", ".mov", ".m4v", ".webm")


def centro_legenda(S, px, W=1080, H=1920, jeito=None):
    """centro (x, y em px) da legenda do modo narrado: na altura do padrão (legenda.posicao; no Topo e no Embaixo,
    legenda.posicao_jeitos, pra foto crescer), centrada entre as margens da área segura do editor (a da direita depende
    de onde o bloco termina: regras.direita_texto)."""
    tela = tela_segura(S)
    cy = ((S["legenda"].get("posicao_jeitos") or {}).get(jeito) or S["legenda"]["posicao"]) * H
    dr = regras.direita_texto(tela, (cy + px * 0.6) / H)
    return round((tela["seguro_esquerda"] + dr) / 2 * W), round(cy)


def arquivo_da_opcao(P, o):
    """caminho (relativo a composicao/assets/) de uma opção do midias.json que já está no computador, ou None."""
    if o.get("arquivo"):
        if os.path.exists(os.path.join(P.assets, o["arquivo"])):
            return o["arquivo"]
        if os.path.exists(os.path.join(P.assets, "img", o["arquivo"])):    # nome sem "img/" (gravado pelo Ajuste fino)
            return "img/" + o["arquivo"]
    for k in ("local", "guardada"):
        v = o.get(k)
        if v:
            ab = v if os.path.isabs(v) else os.path.join(RAIZ, v)
            if os.path.exists(ab):
                return os.path.relpath(ab, P.assets)
    return None


def pool_do_assunto(P, lugar):
    ops = lugar.get("opcoes") or []
    ordem = list(range(len(ops)))
    esc = lugar.get("escolha")
    if isinstance(esc, int) and 0 <= esc < len(ops):
        ordem = [esc] + [k for k in ordem if k != esc]
    out = []
    for k in ordem:
        o = ops[k]
        if o.get("tirada"):
            continue
        f = arquivo_da_opcao(P, o)
        if f and f not in out:
            out.append(f)
            INICIO[f] = float(o.get("inicio") or 0)      # vídeo: começa no trecho que o Claude sugeriu
    return out


INICIO = {}     # arquivo -> segundo do vídeo onde ele começa (opção do midias.json -> "inicio")


def planejar(P):
    S, E = P.S, P.edicao()
    NR = S["narrado"]
    W = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
    D = E.get("duracao") or round(W[-1]["e"] + 0.3, 3)
    ini = [w["s"] for w in W]
    md = json.load(open(P.path("midias.json"), encoding="utf-8")) if os.path.exists(P.path("midias.json")) else {}
    lugares = {L["id"]: L for L in md.get("lugares", [])}
    fixas = {round(float(k), 2): v for k, v in (E.get("midias_fixas") or {}).items()}
    avisos = []

    esp = sorted(E.get("especiais", []), key=lambda x: x["de"])
    trechos = []
    # pedaços livres (sem especial) cortados pelos assuntos
    livres, t = [], 0.0
    for x in esp:
        if x["de"] > t + 0.01:
            livres.append((t, x["de"]))
        t = max(t, x["ate"])
    if D > t + 0.01:
        livres.append((t, D))
    cortes_por_assunto = {}
    for a, b in livres:
        for A in sorted(E.get("assuntos", []), key=lambda x: x["de"]):
            x0, x1 = max(a, A["de"]), min(b, A["ate"])
            if x1 - x0 > 0.05:
                raj, y0 = [], x0
                if x0 < 0.01 and NR.get("abertura"):     # começo em rajada (3 imagens de 0,25 s)
                    raj, y0 = regras.rajada_abertura(x0, x1, NR["abertura"]["imagens"], NR["abertura"]["troca_s"])
                for c in raj + regras.cortes_narrado(ini, y0, x1, NR["troca_imagem_s"], NR["troca_min_s"], NR["troca_max_s"]):
                    cortes_por_assunto.setdefault(A["id"], []).append(c)
        cobertos = sorted((max(a, A["de"]), min(b, A["ate"])) for A in E.get("assuntos", []) if min(b, A["ate"]) > max(a, A["de"]))
        y = a
        for x0, x1 in cobertos + [(b, b)]:
            if x0 - y > 0.05:
                avisos.append(f"{y:.1f}–{x0:.1f} s sem assunto: fica sem imagem")
            y = max(y, x1)
    # cada assunto em LUGARES de no máximo narrado.midias.lugar_max_s (3 s; Amanda, 2026-11-16); id "<assunto>.<n>".
    # Cada lugar tem as suas opções no midias.json; lugar sem opções usa as do assunto (vídeos de antes desta regra)
    lmax = (NR.get("midias") or {}).get("lugar_max_s", 3.0)
    E_lug = []
    usado = {}
    for aid, cs in cortes_por_assunto.items():
        for n, grupo in enumerate(regras.agrupar_lugares(cs, lmax), 1):
            lid = f"{aid}.{n}"
            E_lug.append({"id": lid, "assunto": aid, "de": grupo[0][0], "ate": grupo[-1][1]})
            pool = pool_do_assunto(P, lugares.get(lid) or lugares.get(aid, {}))
            if not pool:
                avisos.append(f"lugar {lid} ({grupo[0][0]:.1f}–{grupo[-1][1]:.1f} s) sem nenhuma imagem no computador")
            for (a, b), f in zip(grupo, regras.distribuir_imagens(len(grupo), pool)):
                f = fixas.get(round(a, 2), f)
                t = {"de": a, "ate": b, "layout": "N1", "assunto": aid, "lugar": lid,
                     "midias": {"M1": f} if f else {}, "video": bool(f and f.lower().endswith(EXT_VIDEO))}
                _jt = (lugares.get(lid) or lugares.get(aid, {})).get("estilo_escolhido")
                if _jt and _jt != "L01":     # jeito de mostrar escolhido na aba Mídias (Amanda, 2026-11-17)
                    t["jeito"] = _jt
                    _cd = (lugares.get(lid) or lugares.get(aid, {})).get("caixa_dela")
                    if _cd:                  # o lugar que ela arrastou no Ajuste fino (vale pro lugar inteiro)
                        t["caixa_jeito"] = _cd
                if t["video"]:     # o mesmo vídeo em várias trocas continua de onde parou, nunca repete o começo
                    t["inicio_midia"] = round(INICIO.get(f, 0) + usado.get(f, 0), 3)
                    usado[f] = usado.get(f, 0) + (b - a)
                trechos.append(t)
    E["lugares_narrado"] = sorted(E_lug, key=lambda x: x["de"])
    for x in esp:
        t = {"de": x["de"], "ate": x["ate"], "layout": LAYOUT_ESPECIAL[x["tipo"]], "especial": x["tipo"]}
        if x["tipo"] == "perfil" and x.get("arquivo"):
            t["midias"] = {"M1": x["arquivo"]}
        trechos.append(t)
    trechos.sort(key=lambda t: t["de"])
    k = 0
    for t in trechos:
        if t["layout"] == "N1":
            t["mov"] = MOVS[k % len(MOVS)]
            k += 1
    # transições (o resto é corte seco): fusão entre imagens do mesmo assunto, empurrar de cima pra baixo
    for k, tipo in regras.transicoes_narrado(trechos, NR.get("transicoes") or {}).items():
        trechos[k]["entrada"] = tipo
    # legenda: blocos de até 3 palavras, fechando na pontuação
    mx = (S.get("legenda") or {}).get("palavras_max", 3)
    legendas = [[" ".join(W[q]["w"].strip() for q in range(i, j + 1)), i, j]
                for i, j in regras.blocos_legenda([w["w"] for w in W], mx)]
    E.update({"duracao": D, "trechos": trechos, "legendas": legendas})
    json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return E, avisos


def aplicar_trocas(P):
    """painel.json -> storyboard.trocas (por nº do quadro) -> edicao.json -> midias_fixas (por início do quadro)."""
    pn = json.load(open(P.path("painel.json"), encoding="utf-8"))
    tr = (pn.get("storyboard") or {}).get("trocas") or {}
    mom = {str(m["n"]): m for m in json.load(open(P.path("storyboard/momentos.json"), encoding="utf-8"))["momentos"]}
    lug = {L["id"]: L for L in json.load(open(P.path("midias.json"), encoding="utf-8")).get("lugares", [])}
    E = P.edicao()
    fx, faltam = dict(E.get("midias_fixas") or {}), []
    for n, t in tr.items():
        m = mom.get(str(n))
        for tm in list((t.get("midias") or {}).values()) + ([t["midia"]] if t.get("midia") else []):
            o = (lug.get(tm["lugar"], {}).get("opcoes") or [])[tm["opcao"]]
            f = arquivo_da_opcao(P, o)
            if not m or not f:
                faltam.append(f"quadro {n}: \"{o.get('titulo', '')}\" ainda não está no computador (baixar e pôr \"arquivo\")")
                continue
            fx[f'{m["de"]:.2f}'] = f
    E["midias_fixas"] = fx
    json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return faltam


if __name__ == "__main__":
    P = Projeto(sys.argv[1])
    if sys.argv[2:3] == ["trocas"]:
        f = aplicar_trocas(P)
        print("\n".join("⚠️  " + x for x in f) or "trocas aplicadas (edicao.json -> midias_fixas)")
        sys.exit(1 if f else 0)
    if P.S.get("modo") != "narrado":
        sys.exit(f"o padrão {P.p['padrao']} não é narrado")
    E, av = planejar(P)
    n1 = [t for t in E["trechos"] if t["layout"] == "N1"]
    print(f"plano narrado: {len(n1)} trocas de imagem, {len(E['trechos']) - len(n1)} telas especiais, "
          f"{len(E['legendas'])} blocos de legenda, {E['duracao']:.1f} s")
    for a in av:
        print("⚠️ ", a)
