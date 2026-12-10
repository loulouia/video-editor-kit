"""Bloco simples da legenda nunca passa do máximo de palavras do padrão (Amanda, 2026-11-12).

O PLAYBOOK do padrão diz quantas palavras cabem num bloco simples (amanda-dinamico: 1–3, uma linha); o número fica em
padrao.json -> legenda.palavras_max. Bloco simples (sem |1/|2) com mais palavras é dividido em pedaços equilibrados,
cada um com as suas palavras da fala (nunca terminando em artigo/preposição, preferindo quebrar depois de vírgula).
Blocos compostos ficam como estão. Os índices que apontam pra legendas (legendas_negativo, legenda_posicao) são
ajustados. Chamado sozinho antes de montar (storyboard e montagem); também à mão:
  python motor/legenda_divide.py projetos/<slug>
"""
import json, os, re, sys

import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))     # roda também como programa (-I)
from legendas_texto import dividir_bloco      # a divisão única da legenda (o corte de um bloco já escrito)


def dividir(E, pmax):
    """divide os blocos simples longos de E["legendas"]; devolve quantos foram divididos."""
    if not pmax:
        return 0
    novas, mapa, feitos = [], {}, 0
    for n, leg in enumerate(E.get("legendas", [])):
        txt, i, j = leg[:3]
        mapa[n] = len(novas)
        toks = txt.split()
        # a legenda que não é dividida fica inteira, com as linhas e os destaques dela (2026-12-09: um bloco dividido
        # refazia TODAS as legendas sem eles — 38 destaques viraram 0 num vídeo)
        if "|" in txt or len(toks) <= pmax:
            novas.append(list(leg))
            continue
        if len(toks) != j - i + 1:      # a grafia juntou/separou palavras da fala: não dá pra saber o tempo de cada pedaço
            print(f"⚠️ legenda \"{txt}\": {len(toks)} palavras na tela × {j - i + 1} na fala — dividir à mão")
            novas.append(list(leg))
            continue
        feitos += 1
        meta = leg[3] if len(leg) > 3 and isinstance(leg[3], dict) else None
        dest = set((meta or {}).get("destaques") or [])
        juntos = {x for x in range(1, len(toks)) if i + x - 1 in dest and i + x in dest}    # destaque de 2 palavras: inteiro
        ant = 0
        for c in dividir_bloco(toks, pmax, juntos) + [len(toks)]:
            peca = [" ".join(toks[ant:c]), i + ant, i + c - 1]
            if meta is not None:      # os índices são das palavras da fala: cada pedaço fica com os seus
                dentro = lambda k: i + ant <= k <= i + c - 1
                m = {k: v for k, v in meta.items() if k not in ("linhas", "destaques", "sozinha")}
                if "linhas" in meta:
                    m["linhas"] = [l2 for l2 in ([k for k in ln if dentro(k)] for ln in meta["linhas"]) if l2]
                for k_ in ("destaques", "sozinha"):
                    if k_ in meta:
                        m[k_] = [k for k in meta[k_] if dentro(k)]
                peca.append(m)
            novas.append(peca)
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
    """trechos com imagem na zona embaixo do rosto: os jeitos com "fila" (fotos embaixo de você, print à frente) da tabela
    única, em todo estilo."""
    from config import jeitos_por_codigo
    LAY = jeitos_por_codigo(P.S)
    return [(t["de"], t["ate"]) for t in P.edicao().get("trechos", [])
            if ((LAY.get(t.get("layout")) or {}).get("fila") or t.get("layout") == "CARD") and t.get("midias")]   # o cartão também (2026-12-03)


def aplicado(P):
    """o plano com os blocos já divididos, sem gravar: (E, n divididos pelo máximo de palavras, k em 1 linha). A
    composição lê por aqui (só lê, nunca grava o plano; pente fino 2026-12-05)."""
    pmax = (P.S.get("legenda") or {}).get("palavras_max")
    E = P.edicao()
    wp = P.path("transcricao/aroll.words.json")
    ws = json.load(open(wp, encoding="utf-8")) if os.path.exists(wp) else []
    k = simplificar(E, intervalos_imagem_embaixo(P), ws)
    n = dividir(E, pmax)
    return E, n, k


def no_projeto(P):
    """aplica no edicao.json do projeto (config.Projeto), sob a trava e com a gravação segura de todo o editor
    (json_seguro: quem grava relê o arquivo de agora); devolve quantos blocos foram divididos. Roda no storyboard e na
    montagem; a composição só lê (aplicado)."""
    import json_seguro
    pmax = (P.S.get("legenda") or {}).get("palavras_max")
    with json_seguro.trava(P.path("edicao.json")):
        E, n, k = aplicado(P)
        if n or k:
            json_seguro.gravar(P.path("edicao.json"), E)
    if k:
        print(f"legenda: {k} bloco(s) composto(s) em 1 linha enquanto há imagem embaixo do rosto")
    if n:
        print(f"legenda: {n} bloco(s) simples com mais de {pmax} palavras divididos (padrão: legenda.palavras_max)")
    return n


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from config import Projeto
    no_projeto(Projeto(sys.argv[1]))
