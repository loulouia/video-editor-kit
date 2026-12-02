"""Divide a fala em legendas respeitando o padrao: no maximo `linhas_max` linhas de `caracteres_por_linha`
e no maximo `palavras_max` palavras por tela (se o padrao definir)
(PLAYBOOK §4 de cada padrao). Prefere quebrar em pontuacao; nunca deixa uma palavra sozinha no fim.

Uso: python motor/legendas.py projetos/<video> [--de <indice> --ate <indice>] [--gravar]
     Le transcricao/aroll.words.json e imprime as legendas; com --gravar, escreve em edicao.json -> "legendas"
     (formato [texto, indice_da_primeira_palavra, indice_da_ultima]). Revisar a grafia antes de gravar:
     o texto vem do Whisper.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, tem_layouts_proprios

P = Projeto(sys.argv[1])
if P.S["legenda"].get("palavras_por_linha"):     # legenda em blocos com destaques (padrão basico): motor/legendas_blocos.py
    import runpy
    runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "legendas_blocos.py"), run_name="__main__")
    sys.exit(0)
L = P.S["legenda"]
# o texto guardado na caixa em que o vídeo mostra (Amanda, 2026-12-01: "as legendas estão aparecendo como se fosse tudo
# em uppercase"): a legenda desenhada dos estilos com layouts sai em minúsculas sem escolha nos Detalhes da fonte
# (gerar_layouts.py: CAP.get("minusculas", True)); sem isto o edicao.json, a linha do tempo e o Ajuste fino ficavam em
# MAIÚSCULAS. Com a caixa escolhida (ABC, abc, Abc) o Projeto já zera as regras do estilo e nada aqui muda.
if tem_layouts_proprios(P.S) and "minusculas" not in L:
    L = dict(L, minusculas=True)
MAXC = L.get("caracteres_por_linha", 30) * L.get("linhas_max", 2)
PMAX = L.get("palavras_max", 99)
W = json.load(open(P.path("transcricao/aroll.words.json"), encoding="utf-8"))
a = int(sys.argv[sys.argv.index("--de") + 1]) if "--de" in sys.argv else 0
b = int(sys.argv[sys.argv.index("--ate") + 1]) if "--ate" in sys.argv else len(W) - 1
# a divisão é a do legendas_texto.dividir: a mesma que o celular da aba Escolhas mostra (porta única, 2026-11-19)
from legendas_texto import dividir
out = dividir(W, L, a, b)
for t, i, j in out:
    print(f"{W[i]['s']:6.2f}  [{len(t):2d}] {t}")
if "--gravar" in sys.argv:
    e = P.edicao(); e["legendas"] = out
    json.dump(e, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(out)} legendas gravadas (max. {MAXC} caracteres, {L.get('linhas_max', 2)} linha(s), {PMAX} palavras)")
