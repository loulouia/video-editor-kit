"""Entrega de um vídeo aprovado: render → editados/ → (modo Drive: envio + conferência) → versão registrada → limpeza →
backup.

Modo Drive (motor/armazem.py): o vídeo vai pro editados/ do Drive e é CONFERIDO (tamanho + MD5); se não conferir, a
entrega para e nada é apagado. A limpeza automática só apaga os temporários de edição; as cópias do Mac que o Drive já
guarda (bruto, inserções, o vídeo entregue) só saem com o OK da pessoa: no fim, este script diz quanto dá pra liberar e
o Claude pergunta ("Posso apagar do Mac pra liberar X GB? Tudo está no seu Drive.") → motor/armazem.py liberar <slug>.

Uso: python motor/entregar.py projetos/<slug> [--ja-renderizado]
Regras:
  - saída: editados/<nome-do-bruto>-<padrão>.mp4 ; se já existir (reedição), -v2, -v3... (nunca sobrescreve)
  - guarda as decisões (< 1 MB) e uma cópia do motor + padrão usados (versao/<data>/), pra reabrir igual.
"""
import datetime, glob, json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ, HYPERFRAMES_VERSION
import registro, armazem

AQUI = os.path.dirname(os.path.abspath(__file__))
pj = os.path.abspath(sys.argv[1]); slug = os.path.basename(pj)
p = json.load(open(os.path.join(pj, "projeto.json"), encoding="utf-8"))
comp = os.path.join(pj, "composicao")

# 0. espaço: o render precisa de ~1 MB por quadro + o arquivo final; sem espaço, para antes de começar e avisa
#    (antes, faltava disco no meio do render e a entrega ficava pela metade)
import shutil as _sh
try:
    _dur = float(json.load(open(os.path.join(pj, "edicao.json"), encoding="utf-8")).get("duracao") or 0)
except Exception:
    _dur = 0
_precisa_gb = _dur * 30 * 1.05 / 1024 + 0.8
_livre_gb = _sh.disk_usage(RAIZ).free / 1e9
if "--ja-renderizado" not in sys.argv and _dur and _livre_gb < _precisa_gb:
    print(f"POUCO ESPAÇO: a entrega precisa de uns {_precisa_gb:.1f} GB livres e o Mac tem {_livre_gb:.1f} GB. "
          f"Libere uns {_precisa_gb - _livre_gb + 0.5:.1f} GB e rode de novo.")
    sys.exit(2)

# 1. render
os.makedirs(os.path.join(pj, "cache"), exist_ok=True)
local = os.path.join(pj, "cache", "entrega.mp4")
# pouco disco (o render com vários "workers" guarda cada quadro como imagem, ~3 GB num vídeo de 3 min): com menos de
# 8 GB livres, renderiza com 1 worker, que manda os quadros direto pro vídeo (mais lento, mas não falta espaço) —
# a mesma proteção do preview.py
import shutil, tempfile
_livre = shutil.disk_usage(tempfile.gettempdir()).free / 1e9
_extra = ["--workers", "1"] if _livre < 8 else []
if _extra:
    print(f"⚠️ só {_livre:.1f} GB livres no disco: renderizando com 1 worker (mais lento). Avisar a pessoa pra liberar espaço.")
_ja = "--ja-renderizado" in sys.argv and os.path.exists(local)   # o render já saiu (ex.: refeito à mão depois de faltar disco)
_r = subprocess.CompletedProcess([], 0) if _ja else subprocess.run(["npx", "--yes", f"hyperframes@{HYPERFRAMES_VERSION}", "render", "-q", "delivery", "-o", local] + _extra,
                    cwd=comp, capture_output=True, text=True)
if _r.returncode != 0:      # mostra o motivo (antes ficava escondido: C0290, 2026-11-12)
    print("❌ o render final falhou:\n" + "\n".join(((_r.stdout or "") + (_r.stderr or "")).strip().splitlines()[-25:]))
    print(f"disco livre: {shutil.disk_usage(tempfile.gettempdir()).free / 1e9:.1f} GB")
    sys.exit(1)

# 2. mover pra editados/ (nunca sobrescreve um anterior)
editados = os.path.join(RAIZ, "editados")
os.makedirs(editados, exist_ok=True)
base = f"{os.path.splitext(p['bruto'])[0]}-{p['padrao']}"
existentes = set(armazem.listar("editados"))      # modo Drive: o que já está no Drive também conta (nunca sobrescreve)
nome, v = base + ".mp4", 2
while nome in existentes:
    nome = f"{base}-v{v}.mp4"; v += 1
destino = os.path.join(editados, nome)
shutil.copy2(local, destino)
if armazem.modo() == "drive":
    print("enviando pro seu Drive…", flush=True)
    if not (armazem.enviar("editados/" + nome) or armazem.enviar("editados/" + nome)):
        print(f"❌ o envio de {nome} pro Drive não conferiu (tamanho/MD5). Nada foi apagado: o vídeo está no Mac em "
              f"editados/{nome}. Confira a internet e rode a entrega de novo com --ja-renderizado.")
        sys.exit(1)
    print(f"conferido no Drive: editados/{nome}")

# 3. versão usada (motor + padrão), pra reabrir exatamente igual
hoje = datetime.datetime.now().strftime("%Y-%m-%d-%H%M")
ver = os.path.join(pj, "versao", hoje)
shutil.copytree(AQUI, os.path.join(ver, "motor"), ignore=shutil.ignore_patterns("__pycache__"))
for f in ("padrao.json", "PLAYBOOK.md"):
    src = os.path.join(RAIZ, "padroes", p["padrao"], f)
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(ver, f))
p.setdefault("entregas", []).append({"data": hoje, "arquivo": nome, "versao": "versao/" + hoje})
json.dump(p, open(os.path.join(pj, "projeto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 4. limpeza: só arquivos temporários de edição (as decisões ficam)
def tamanho(c):
    return sum(os.path.getsize(os.path.join(d, a)) for d, _, aa in os.walk(c) for a in aa) if os.path.isdir(c) else (os.path.getsize(c) if os.path.exists(c) else 0)

# o storyboard e o painel de mídias ficam (quadros em storyboard/q + vídeo leve de 540p): a página do vídeo continua mostrando tudo depois
# da entrega (Amanda, 2026-11-10 — a aba Storyboard ficava com os quadros pretos)
# biblioteca de mídias da marca (Amanda, 2026-11-12): as escolhas deste vídeo ficam guardadas por tema pra próxima
# busca — antes da limpeza, que apaga as cópias em composicao/assets
subprocess.run([sys.executable, "-I", os.path.join(AQUI, "biblioteca_midias.py"), "guardar", pj])
# a base (o vídeo dela cortado, sem nada por cima) nunca é apagada (Amanda, 2026-11-12): o projeto do CapCut, o Ajuste
# fino e a reedição partem dela
FICA = {os.path.join(comp, "assets", "aroll_comp_leve.mp4"), os.path.join(comp, "assets", "aroll.mp4")}
# o painel de mídias também fica (miniaturas em cache/midias): o resto de cache/ sai
# ficam também os dados pequenos (camadas, textos, mapa do rosto, efeitos: cache/*.json) e as imagens (assets/img): o
# projeto do CapCut (motor/capcut.py) e o Ajuste fino depois da entrega precisam deles (Amanda, 2026-11-12)
alvos = [c for c in glob.glob(os.path.join(pj, "cache", "*")) if os.path.basename(c) != "midias" and not c.endswith(".json")]
alvos += [os.path.join(comp, "renders"), os.path.join(comp, "snapshots"), os.path.join(comp, ".thumbnails"),
         os.path.join(comp, ".waveform-cache")]
alvos += [a for a in glob.glob(os.path.join(comp, "assets", "*.mp4")) + glob.glob(os.path.join(comp, "assets", "*.webm"))
          if a not in FICA]
liberado = sum(tamanho(a) for a in alvos)
for a in alvos:
    shutil.rmtree(a, ignore_errors=True) if os.path.isdir(a) else (os.remove(a) if os.path.exists(a) else None)

registro.etapa(slug, "entregue", saida=nome, entregue_em=hoje)

# 5. inserções novas que ainda não subiram (imagens que a pessoa mandou pela página, opções guardadas): sobem agora
if armazem.modo() == "drive":
    armazem.enviar_pasta("insercoes/" + os.path.splitext(p["bruto"])[0])

# 6. backup (modo Drive: o zip vai pro _backup/ do Drive)
b = subprocess.run([sys.executable, "-I", os.path.join(AQUI, "backup.py")], capture_output=True, text=True)

if armazem.modo() == "drive":
    print(f"✅ Entregue: {nome} está no editados/ do seu Drive (conferido).")
else:
    print(f"✅ Entregue: {nome} está em editados/.")
print(f"Liberei {liberado / 1e6:.0f} MB no disco (só arquivos temporários de edição). "
      "Tudo pra reeditar está guardado.")
print(("Backup: " + b.stdout.strip()) if b.returncode == 0 else f"⚠ Backup não concluído: {b.stderr.strip()[-300:]}")
if armazem.modo() == "drive":
    _mb = armazem.espaco(slug) / 1e6
    if _mb > 1:
        print(f"PERGUNTAR: as cópias deste vídeo no Mac (vídeo gravado, imagens e o vídeo entregue) ocupam "
              f"{_mb / 1000:.1f} GB e já estão no Drive. Perguntar se pode apagar do Mac; com o sim: "
              f"python motor/armazem.py liberar {slug}")
