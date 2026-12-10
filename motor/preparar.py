"""Prepara um vídeo pra edição: copia as inserções pra dentro da composição.

O bruto é lido de brutos/ e as inserções vêm de insercoes/<nome-do-bruto>/ pra composicao/assets/img/.
Modo Drive (motor/armazem.py): antes, baixa do Drive pro Mac o bruto (todas as partes, se a gravação foi dividida) e
as inserções que ainda não estão no Mac. Confere o espaço livre antes de baixar.

Uso: python motor/preparar.py projetos/<slug>
"""
import json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ
import armazem

pj = os.path.abspath(sys.argv[1])
p = json.load(open(os.path.join(pj, "projeto.json"), encoding="utf-8"))

bruto_nome = p["bruto"]
if armazem.modo() == "drive":
    import shutil as _sh
    _faltam = [b for b in (p.get("brutos") or [bruto_nome]) if not os.path.exists(os.path.join(RAIZ, "brutos", b))]
    _tam = {f["nome"]: f["tamanho"] for f in armazem.listar_brutos()}
    _precisa = sum(_tam.get(b, 0) for b in _faltam) / 1e9
    _livre = _sh.disk_usage(RAIZ).free / 1e9
    if _faltam and _livre - _precisa < 3:
        sys.exit(f"POUCO ESPAÇO: o vídeo tem {_precisa:.1f} GB e o Mac tem {_livre:.1f} GB livres. "
                 "Pra baixar e editar com folga, libere pelo menos " f"{_precisa + 3 - _livre:.1f} GB e tente de novo.")
    for b in p.get("brutos") or [bruto_nome]:
        armazem.garantir(f"brutos/{b}")
    armazem.garantir_pasta(f"insercoes/{os.path.splitext(bruto_nome)[0]}")
bruto = os.path.join(RAIZ, "brutos", bruto_nome)
if not os.path.exists(bruto):
    sys.exit(f"Bruto não encontrado: {bruto}")

ins_origem = os.path.join(RAIZ, "insercoes", os.path.splitext(bruto_nome)[0])
ins_destino = os.path.join(pj, "composicao", "assets", "img")
copiados = []

if os.path.isdir(ins_origem):
    os.makedirs(ins_destino, exist_ok=True)
    for nome in os.listdir(ins_origem):
        src = os.path.join(ins_origem, nome)
        dst = os.path.join(ins_destino, nome)
        if os.path.isfile(src) and not nome.startswith("."):
            shutil.copy2(src, dst)
            copiados.append(nome)

print(json.dumps({"bruto_local": bruto, "insercoes": copiados}, ensure_ascii=False))

# a aba Escolhas se monta sozinha na hora (Amanda, 2026-11-11): nunca fica vazia esperando os cortes.
# O gancho entra depois da transcrição (motor/escolhas_iniciais.py --gancho). --sem-escolhas pula (direto ao resultado).
if "--sem-escolhas" not in sys.argv and not os.path.exists(os.path.join(pj, "painel.json")):
    import subprocess
    subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "escolhas_iniciais.py"), pj])
import painel as _pn
if "--sem-escolhas" not in sys.argv and not _pn.video_cortado(pj):
    # a aba Escolhas abre enquanto o computador ainda transcreve e corta (Amanda, 2026-11-16): a página diz isso, sem
    # travar; o aviso sai sozinho quando o vídeo cortado e os títulos ficam prontos (painel.fundo_terminou). Vídeo já
    # cortado (reabrir um vídeo entregue) não tem esse trabalho: sem aviso (2026-12-09, ficava pra sempre)
    _pn.fundo(pj, "transcrevendo e cortando o seu vídeo", "auto")   # tempo pela duração da gravação
