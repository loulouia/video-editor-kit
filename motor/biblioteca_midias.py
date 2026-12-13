"""Biblioteca de mídias da marca (Amanda, 2026-11-12): toda foto, print ou vídeo que ela ESCOLHEU num vídeo fica guardado
por tema e aparece primeiro na próxima busca do mesmo assunto (Rick Rubin, ChatGPT, Codex…) — menos tempo de busca e a
qualidade que ela já aprovou. Fica na marca (marcas/<marca>/biblioteca_midias.json + biblioteca/), não no projeto.

  python motor/biblioteca_midias.py guardar projetos/<slug>        guarda as escolhas do vídeo (o entregar.py faz sozinho)
  python motor/biblioteca_midias.py buscar projetos/<slug> "rick rubin" ["estúdio" …] --ela-pediu
        lista o que a biblioteca tem pra esses temas. SÓ QUANDO ELA PEDE no chat (Amanda, 2026-11-16: "misturar imagens
        de vídeos anteriores em um vídeo novo não é permitido em lugar nenhum do editor"): sem --ela-pediu, recusa.
        Com o pedido, o que servir entra no midias.json como opção com "biblioteca": true ("da sua biblioteca").

Cada item: tema (palavras do título, da fala e da busca), título, fonte, link, tipo, arquivo guardado (cópia em
biblioteca/arquivos/ quando existe local), miniatura (biblioteca/miniaturas/), de qual vídeo e quando.
Nunca guarda o que ela mandou como "seu" (foto/vídeo dela ou de cliente): isso vai pra pasta "Meus arquivos" da marca
(motor/meus_arquivos.py, 2026-12-12), que ela usa clicando em "Ver meus arquivos".
"""
import json, os, re, shutil, sys, time, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ

VAZIAS = set("a o e de da do das dos que com pra para por em no na nos nas um uma uns umas ao à é foi ser seu sua "
             "você eu ele ela isso esse essa este esta the and of to in on for with".split())


def palavras(*txts):
    t = " ".join(x or "" for x in txts).lower()
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return sorted({w for w in re.findall(r"[a-z0-9]{3,}", t) if w not in VAZIAS})


def pasta_marca(P):
    m = P.p.get("marca") or ""
    d = os.path.join(RAIZ, "marcas", m)
    return d if m and os.path.isdir(d) else None


def carregar(dm):
    f = os.path.join(dm, "biblioteca_midias.json")
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {"itens": []}


def guardar(pj):
    P = Projeto(pj)
    dm = pasta_marca(P)
    # cópia de teste (zz-…) nunca entra na biblioteca da marca: ela sugere mídias pros vídeos de verdade (2026-12-09, a
    # entrega da cópia do C0290 guardou 10 escolhas de teste)
    if not dm or os.path.basename(os.path.abspath(pj)).startswith("zz-") or not os.path.exists(P.path("midias.json")):
        return 0
    B = carregar(dm)
    ja = {(i.get("link") or i.get("arquivo")) for i in B["itens"]}
    M = json.load(open(P.path("midias.json"), encoding="utf-8"))
    os.makedirs(os.path.join(dm, "biblioteca", "miniaturas"), exist_ok=True)
    os.makedirs(os.path.join(dm, "biblioteca", "arquivos"), exist_ok=True)
    # arquivo baixado de cada lugar: o trecho do edicao.json aponta pra composicao/assets/<arquivo> com o "lugar"
    baixado = {}
    for t in (P.edicao() or {}).get("trechos", []):
        for v in (t.get("midias") or {}).values():
            if isinstance(v, dict) and v.get("lugar") and v.get("arquivo"):
                baixado[v["lugar"]] = os.path.join("composicao", "assets", v["arquivo"])
    novos = 0
    for L in M.get("lugares", []):
        e = L.get("escolha")
        if e is None or e >= len(L.get("opcoes", [])):
            continue
        o = L["opcoes"][e]
        if o.get("seu") or o.get("tipo") in ("voce", "claude"):
            continue
        if "ytimg.com" in (o.get("link") or "") + (o.get("thumb_de") or "") or o.get("thumb_youtube"):
            continue          # thumbnail do YouTube: proibida no painel (CLAUDE.md, critério editorial)
        chave = o.get("link") or o.get("local") or o.get("arquivo")
        if not chave or chave in ja:
            continue
        item = {"tema": palavras(o.get("titulo"), L.get("fala"), o.get("busca"), L.get("tema")), "titulo": o.get("titulo"),
                "fonte": o.get("fonte"), "link": o.get("link"), "tipo": o.get("tipo"), "vertical": o.get("vertical"),
                "trecho": o.get("trecho") or o.get("inicio"), "video": os.path.basename(P.dir), "quando": time.strftime("%Y-%m-%d")}
        th = o.get("thumb")
        if th and os.path.exists(P.path(th)):
            dst = os.path.join("biblioteca", "miniaturas", f"{os.path.basename(P.dir)}_{os.path.basename(th)}")
            shutil.copy(P.path(th), os.path.join(dm, dst)); item["miniatura"] = dst
        for cand in (o.get("local"), o.get("guardada"), o.get("arquivo"), baixado.get(L.get("id"))):
            if cand:
                src = cand if os.path.isabs(cand) else os.path.join(RAIZ, cand)
                if not os.path.exists(src):
                    src = P.path(cand)
                if os.path.isfile(src):
                    dst = os.path.join("biblioteca", "arquivos", f"{os.path.basename(P.dir)}_{os.path.basename(src)}")
                    if not os.path.exists(os.path.join(dm, dst)):
                        shutil.copy(src, os.path.join(dm, dst))
                    item["arquivo"] = dst
                    break
        B["itens"].append(item); ja.add(chave); novos += 1
    json.dump(B, open(os.path.join(dm, "biblioteca_midias.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"biblioteca de mídias: {novos} escolha(s) nova(s) guardada(s) · {len(B['itens'])} no total")
    return novos


def buscar(pj, temas, n=8):
    P = Projeto(pj)
    dm = pasta_marca(P)
    if not dm:
        return []
    B = carregar(dm)
    q = palavras(*temas)
    res = []
    for i in B["itens"]:
        pt = len(set(q) & set(i.get("tema", [])))
        if pt:
            res.append((pt, i))
    res.sort(key=lambda x: x[1].get("quando", ""), reverse=True)     # mais recente primeiro…
    res.sort(key=lambda x: -x[0])                                     # …dentro de cada nível de acerto
    return [dict(i, pontos=pt, miniatura_abs=os.path.join(dm, i["miniatura"]) if i.get("miniatura") else None) for pt, i in res[:n]]


if __name__ == "__main__":
    if sys.argv[1] == "guardar":
        guardar(sys.argv[2])
    elif sys.argv[1] == "buscar":
        if "--ela-pediu" not in sys.argv:
            sys.exit("PARADO: imagem de vídeo anterior só entra num vídeo novo quando ela pede no chat (Amanda, 2026-11-16). "
                     "Buscar na web. Se ela pediu, rodar de novo com --ela-pediu.")
        r = buscar(sys.argv[2], [a for a in sys.argv[3:] if a != "--ela-pediu"])
        if not r:
            print("biblioteca de mídias: nada pra esses temas — buscar na web")
        for i in r:
            print(f"[{i['pontos']}] {i.get('tipo')} | {i.get('titulo')} | {i.get('fonte')} | {i.get('link')} | "
                  f"arquivo: {i.get('arquivo')} | usada em {i.get('video')}")
