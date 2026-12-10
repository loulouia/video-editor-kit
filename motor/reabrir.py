"""Reabre um vídeo já entregue pra ajustar: copia inserções e remonta tudo a partir das decisões guardadas.

Uso: python motor/reabrir.py projetos/<slug> [--versao-entregue | --padrao-atual]
  --versao-entregue  (padrão) usa o motor e o padrão guardados na última entrega → abre IGUAL ao que foi entregue
  --padrao-atual     usa o motor e o padrão de hoje (aplica regras novas)
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ, HYPERFRAMES_VERSION, hyperframes

AQUI = os.path.dirname(os.path.abspath(__file__))
pj = os.path.abspath(sys.argv[1])
p = json.load(open(os.path.join(pj, "projeto.json"), encoding="utf-8"))
env = dict(os.environ, VE_RAIZ=RAIZ)
motor = AQUI
_estilo_entrega = None
if "--padrao-atual" not in sys.argv and p.get("entregas"):
    ver = os.path.join(pj, p["entregas"][-1]["versao"])
    if os.path.isdir(os.path.join(ver, "motor")):   # no Editor Reels comercial a versão não guarda o motor: usa o de hoje
        motor = os.path.join(ver, "motor")
    if os.path.exists(os.path.join(ver, "padrao.json")):
        env["VE_PADRAO_FIXO"] = os.path.join(ver, "padrao.json")
        _estilo_entrega = os.path.relpath(os.path.join(ver, "padrao.json"), pj).replace(os.sep, "/")
# o estilo escolhido aqui continua valendo depois de reabrir: igual à entregue = o da entrega em todo Salvar e refazer e na
# nova entrega; com o estilo atualizado = o de hoje (2026-12-09, decisão dela)
import json_seguro as _js
with _js.editar(os.path.join(pj, "projeto.json")) as _p:
    if _estilo_entrega:
        _p["estilo_da_entrega"] = _estilo_entrega
    else:
        _p.pop("estilo_da_entrega", None)
PY = [sys.executable, "-I"]

bruto = os.path.join(RAIZ, "brutos", p["bruto"])     # modo Drive: o preparar.py logo abaixo baixa do Drive se faltar
# o editor guardado na entrega é antigo demais pra reabrir igual (sem a porta única dos passos de cada estilo): recusa
# ANTES de qualquer trabalho (2026-12-09: quebrava no fim, depois de cortar e recortar o vídeo inteiro)
if motor != AQUI and "def passos_montagem(" not in open(os.path.join(motor, "config.py"), encoding="utf-8").read():
    sys.exit("PARADO: a versão entregue deste vídeo é de um editor antigo, que não reabre igual. Oferecer a ela reabrir "
             f"com o estilo atualizado: motor/reabrir.py {sys.argv[1]} --padrao-atual")


def rodar(*cmd, **kw):
    print("→", " ".join(os.path.basename(c) if c.endswith(".py") else c for c in cmd[:3]), flush=True)
    subprocess.run(list(cmd), check=True, env=env, **kw)


info = json.loads(subprocess.run(PY + [os.path.join(AQUI, "preparar.py"), pj], check=True, capture_output=True,
                                 text=True, env=env).stdout.strip().splitlines()[0])
if not os.path.exists(bruto):
    sys.exit(f"Bruto não encontrado: {bruto}")
rodar(*PY, os.path.join(motor, "cortes.py"), pj, bruto)
# o recorte dela no vídeo inteiro (7 s por segundo de vídeo: 7–12 min a cada reabrir) só quando o editor em uso precisa
# dele (2026-12-09): o de hoje recorta só os momentos que pedem (montar_layouts.recorte_trecho); o texto atrás ainda usa
# o recorte inteiro. Sem ele, o mapa rápido do rosto, o mesmo do storyboard (se o de antes não ficou)
_ml = os.path.join(motor, "montar_layouts.py")
_ed = os.path.join(pj, "edicao.json")
_inteiro = (not os.path.exists(_ml) or "def recorte_trecho(" not in open(_ml, encoding="utf-8").read()
            or (json.load(open(_ed, encoding="utf-8")) if os.path.exists(_ed) else {}).get("texto_atras"))
if _inteiro:
    rodar(*hyperframes(), "remove-background",
          os.path.join(pj, "composicao", "assets", "aroll.mp4"),
          "-o", os.path.join(pj, "cache", "subject.webm"), capture_output=True)
    rodar(*PY, os.path.join(motor, "rosto.py"), os.path.join(pj, "composicao", "assets", "aroll.mp4"),
          os.path.join(pj, "cache", "subject.webm"), os.path.join(pj, "cache", "rosto.json"), capture_output=True)
    if os.path.exists(os.path.join(motor, "recorte_pessoa.py")):
        rodar(*PY, os.path.join(motor, "recorte_pessoa.py"), pj, capture_output=True)
elif not any(os.path.exists(os.path.join(pj, "cache", n)) for n in ("rosto.json", "rosto_rapido.json")):
    os.makedirs(os.path.join(pj, "cache"), exist_ok=True)
    rodar(*PY, os.path.join(motor, "rosto.py"), os.path.join(pj, "composicao", "assets", "aroll.mp4"), "--rapido",
          os.path.join(pj, "cache", "rosto_rapido.json"), capture_output=True)
# os passos de cada estilo pela porta única (config.passos_montagem) do motor em uso (o de hoje ou o guardado na entrega)
_passos = json.loads(subprocess.run(PY + ["-c", "import json, sys; sys.path.insert(0, sys.argv[1]); import config; "
                                         "P = config.Projeto(sys.argv[2]); print(json.dumps(config.passos_montagem(P.S, P.edicao())))",
                                         motor, pj], check=True, capture_output=True, text=True, env=env).stdout.strip().splitlines()[-1])
for _passo in _passos:
    rodar(*PY, os.path.join(motor, _passo), pj)
print("pronto: abrir o preview em", os.path.join(pj, "composicao"))
