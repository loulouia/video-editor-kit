"""Divide a fala em legendas pelo jeito do estilo e da opção escolhida (a porta única: legendas_texto.dividir, em todo
estilo; o jeito de dividir sai dos valores da legenda, nunca do nome do estilo).

Uso: python motor/legendas.py projetos/<video> [--de <indice> --ate <indice>] [--destaques 15,16;43,44] [--gravar] [--json]
     Lê transcricao/aroll.words.json e imprime as legendas; com --gravar, escreve em edicao.json -> "legendas"
     (formato [texto, índice_da_primeira_palavra, índice_da_última], e na legenda em blocos o 4º item com as linhas e os
     destaques). Revisar a grafia (e, na legenda em blocos, os destaques) antes de gravar: o texto vem do Whisper.
     --destaques: os destaques escolhidos na revisão (grupos de 1–2 índices de palavras, separados por ";")
     --json: só imprime os blocos (o servidor: os blocos do celular das Escolhas, os MESMOS do vídeo; 2026-11-19)
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto
from legendas_texto import dividir

P = Projeto(sys.argv[1])
L = P.S["legenda"]
# o texto guardado na caixa em que o vídeo mostra (Amanda, 2026-12-01): a legenda composta (legenda.composta) sai em
# minúsculas sem escolha nos Detalhes da fonte; com a caixa escolhida o Projeto já zera as regras do estilo
if L.get("composta") and not L.get("palavra_por_palavra") and "caixa" not in L and "minusculas" not in L:
    L = dict(L, caixa="minusculas")
# VE_PALAVRAS: o servidor pede os blocos do celular das Escolhas também antes do corte, pela fala do bruto (2026-11-19)
W = json.load(open(os.environ.get("VE_PALAVRAS") or P.path("transcricao/aroll.words.json"), encoding="utf-8"))
arg = lambda n: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else None
a = int(arg("--de") or 0)
b = int(arg("--ate")) if arg("--ate") else len(W) - 1
out = dividir(W, L, a, b, arg("--destaques"))
if "--json" in sys.argv:
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)
for t, i, j, *meta in out:
    if meta:
        toks, m = t.split(), meta[0]
        mostra = " / ".join(" ".join((toks[k - i].upper() + ("(só)" if k in m["sozinha"] else "")) if k in m["destaques"]
                                     else toks[k - i] for k in l) for l in m["linhas"]) if len(toks) == j - i + 1 else t
        print(f"{W[i]['s']:6.2f}  {mostra}")
    else:
        print(f"{W[i]['s']:6.2f}  [{len(t):2d}] {t}")
if "--gravar" in sys.argv:
    e = P.edicao(); e["legendas"] = out
    blocos = bool(L.get("palavras_por_linha"))
    if blocos:      # "impressão digital" do texto: a composição recusa legendas em blocos montadas sobre outro texto
        import hashlib
        e["legendas_texto"] = hashlib.sha1("\n".join(w["w"] for w in W).encode("utf-8")).hexdigest()[:12]
    json.dump(e, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(out)} legendas gravadas (máx. {L.get('caracteres_por_linha', 30) * L.get('linhas_max', 2)} caracteres, "
          f"{L.get('linhas_max', 2)} linha(s), {L.get('palavras_max', 99)} palavras)"
          + (f", {sum(len(x[3]['destaques']) for x in out)} destaques" if blocos else ""))
