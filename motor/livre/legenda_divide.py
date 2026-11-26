"""Bloco simples da legenda nunca passa do máximo de palavras do padrão (Amanda, 2026-11-12).

O PLAYBOOK do padrão diz quantas palavras cabem num bloco simples (amanda-dinamico: 1–3, uma linha); o número fica em
padrao.json -> legenda.palavras_max. Bloco simples (sem |1/|2) com mais palavras é dividido em pedaços equilibrados,
cada um com as suas palavras da fala (nunca terminando em artigo/preposição, preferindo quebrar depois de vírgula).
Blocos compostos ficam como estão. Os índices que apontam pra legendas (legendas_negativo, legenda_posicao) são
ajustados. Chamado sozinho pelo gerar_layouts.py e pelo gerar.py antes de montar; também à mão:
  python motor/legenda_divide.py projetos/<slug>
"""
import json, os, re, sys

LIGACAO = {"pra", "para", "de", "do", "da", "dos", "das", "que", "e", "o", "a", "os", "as", "um", "uma", "no", "na",
           "nos", "nas", "com", "em", "por", "se", "eu", "você", "voce", "ao", "à", "num", "numa", "pelo", "pela", "é"}


def _corte(ws, pmax):
    """onde dividir uma lista de palavras: pedaços de até pmax, equilibrados, sem terminar em palavra de ligação."""
    n = len(ws)
    partes = -(-n // pmax)
    base = [n // partes + (1 if k < n % partes else 0) for k in range(partes)]
    cortes, pos = [], 0
    for tam in base[:-1]:
        pos += tam
        cortes.append(pos)
    # ajusta cada corte: prefere logo depois de vírgula; evita terminar em ligação
    melhor = []
    ant = 0
    for c in cortes:
        opc = [x for x in (c, c - 1, c + 1) if ant < x < n and x - ant <= pmax]
        def nota(x):
            ult = ws[x - 1].lower().strip(",.;:!?…")
            return (0 if ws[x - 1][-1:] in ",;:." else 1, 1 if ult in LIGACAO else 0, abs(x - c))
        x = min(opc or [c], key=nota)
        melhor.append(x)
        ant = x
    return melhor


def dividir(E, pmax):
    """divide os blocos simples longos de E["legendas"]; devolve quantos foram divididos."""
    if not pmax:
        return 0
    novas, mapa, feitos = [], {}, 0
    for n, (txt, i, j, *_) in enumerate(E.get("legendas", [])):
        mapa[n] = len(novas)
        toks = txt.split()
        if "|" in txt or len(toks) <= pmax:
            novas.append([txt, i, j])
            continue
        if len(toks) != j - i + 1:      # a grafia juntou/separou palavras da fala: não dá pra saber o tempo de cada pedaço
            print(f"⚠️ legenda \"{txt}\": {len(toks)} palavras na tela × {j - i + 1} na fala — dividir à mão")
            novas.append([txt, i, j])
            continue
        feitos += 1
        ant = 0
        for c in _corte(toks, pmax) + [len(toks)]:
            novas.append([" ".join(toks[ant:c]), i + ant, i + c - 1])
            ant = c
    if feitos:
        E["legendas"] = novas
        if E.get("legendas_negativo"):
            E["legendas_negativo"] = sorted({mapa[k] for k in E["legendas_negativo"] if k in mapa})
        if E.get("legenda_posicao"):
            E["legenda_posicao"] = {str(mapa[int(k)]): v for k, v in E["legenda_posicao"].items() if int(k) in mapa}
    return feitos


def simples(txt):
    """o bloco composto escrito como bloco simples: sem |1/|2, sem "_" (junta) e sem " / " (grupos)."""
    return " ".join(re.sub(r"\|\d", "", txt).replace(" / ", " ").replace("_", " ").split())


def simplificar(E, intervalos, ws):
    """legenda em 1 linha enquanto uma imagem está embaixo do rosto (Amanda, 2026-11-12, opção A): o bloco composto
    (3–4 linhas, ~16% da altura) deixava só ~13% pra imagem entre o queixo e a legenda e ela ficava minúscula. Bloco
    composto que aparece junto com um desses intervalos [(de, ate)] vira simples (e o dividir() quebra em até
    palavras_max). O texto de antes fica em E["legendas_compostas_antes"]. Devolve quantos mudaram."""
    feitos = 0
    for leg in E.get("legendas", []):
        txt, i, j = leg[:3]
        if "|" not in txt or not ws:
            continue
        a, b = ws[i]["s"], ws[min(j, len(ws) - 1)]["e"]
        if any(a < ate - 0.05 and b > de + 0.05 for de, ate in intervalos):
            E.setdefault("legendas_compostas_antes", {})[f"{i}-{j}"] = txt
            leg[0] = simples(txt)
            feitos += 1
    return feitos


def intervalos_imagem_embaixo(P):
    """trechos com imagem na zona embaixo do rosto: layouts do padrão com "fila" (fotos embaixo de você, print à frente)."""
    LAY = {it["codigo"]: it for g in ("bases", "insercao") for it in P.S.get("layouts", {}).get(g, [])}
    return [(t["de"], t["ate"]) for t in P.edicao().get("trechos", [])
            if (LAY.get(t.get("layout")) or {}).get("fila") and t.get("midias")]


def no_projeto(P):
    """aplica no edicao.json do projeto (config.Projeto); devolve quantos blocos foram divididos."""
    pmax = (P.S.get("legenda") or {}).get("palavras_max")
    E = P.edicao()
    wp = P.path("transcricao/aroll.words.json")
    ws = json.load(open(wp, encoding="utf-8")) if os.path.exists(wp) else []
    k = simplificar(E, intervalos_imagem_embaixo(P), ws)
    if k:
        print(f"legenda: {k} bloco(s) composto(s) em 1 linha enquanto há imagem embaixo do rosto")
    n = dividir(E, pmax)
    if n or k:
        json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"legenda: {n} bloco(s) simples com mais de {pmax} palavras divididos (padrão: legenda.palavras_max)")
    return n


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from config import Projeto
    no_projeto(Projeto(sys.argv[1]))
