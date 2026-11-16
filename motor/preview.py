"""Preview do vídeo — SÓ depois que a pessoa clicou em "Aprovar storyboard" na página do vídeo.

Regra (Amanda, 2026-11-09): o preview nunca é gerado sem a aprovação do storyboard pelo botão da página
(painel.json -> storyboard.aprovado). Frase no chat ("siga", "pode seguir") não substitui o botão.
Se ela mandou comentários ("Enviar comentários"), o Claude ajusta, roda o storyboard de novo (a aprovação volta a
ficar vazia) e espera ela aprovar a versão nova.

Uso:  python motor/preview.py projetos/<slug>
Faz:  confere a aprovação -> hyperframes check -> render de composicao/preview.mp4 -> aba Preview da página do vídeo.
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, HYPERFRAMES_VERSION
from painel import marcar

P = Projeto(sys.argv[1])
pj = P.path("painel.json")
painel = json.load(open(pj, encoding="utf-8")) if os.path.exists(pj) else {}
sb = painel.get("storyboard") or {}
if not sb.get("aprovado"):
    sys.exit("PARADO: o storyboard ainda não foi aprovado na página do vídeo (botão \"Aprovar storyboard\"). "
             "Esperar ela aprovar — não gerar o preview antes.")
if sb.get("notas") and str(sb["aprovado"]).startswith("com comentários"):
    sys.exit("PARADO: ela mandou comentários no storyboard. Ajustar cada um, rodar o storyboard de novo e esperar "
             "a aprovação da versão nova.")

# conferência automática antes de gerar (Amanda, 2026-11-12): o que a máquina sabe achar não chega até ela;
# respiro que sobrou é cortado e remontado sozinho; o resto vira lista em cache/conferencia.json
# remonta antes de tudo com o edicao.json e o motor de agora (Amanda, 2026-11-12: o preview saiu com a montagem antiga —
# só o storyboard --atualizar, que roda DEPOIS do render, remontava). O cache dos pedaços faz isso levar segundos.
# padrão sem layouts (amanda, topo-livre, basico): não tem montar_layouts — só o gerar.py (C0286, 2026-11-14)
_E = json.load(open(P.path("edicao.json"), encoding="utf-8"))
_COM_LAYOUTS = bool(P.S.get("layouts") and "trechos" in _E)
# padrão narrado (produzido): plano das trocas + vídeo das imagens + composição (alex-cooper-video, 2026-11-16: o preview
# chamava o montar_layouts.py, que não sabe montar o narrado)
from config import passos_montagem
_PASSOS = passos_montagem(P.S, _E) if (P.S.get("modo") == "narrado" or _COM_LAYOUTS) else ["gerar.py"]
for _passo in _PASSOS:
    _r = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), _passo), P.dir])
    if _r.returncode:
        sys.exit(f"{_passo} falhou — corrigir antes do preview")
from conferir_video import conferir
conferir(P.dir, corrigir=True)
import limpar          # limpeza automática do disco antes do render (só o que o motor criou e não serve mais)
limpar.limpar()

comp = P.path("composicao")
# o index_leve.html só existe durante o render: com ele na pasta, o "check" do HyperFrames vê duas páginas principais e
# falha (multiple_root_compositions). Sobra de um render interrompido sai antes; o check roda só com o index.html.
_LEVE = os.path.join(comp, "index_leve.html")
if os.path.exists(_LEVE):
    os.remove(_LEVE)
r = subprocess.run(["npx", "--yes", f"hyperframes@{HYPERFRAMES_VERSION}", "check", "."], cwd=comp, capture_output=True, text=True)
print((r.stdout + r.stderr)[-1500:])
if r.returncode:
    sys.exit("hyperframes check falhou — corrigir antes do preview")
# preview LEVE (Amanda, 2026-11-12): pra revisar, 540×960 com o vídeo base leve e qualidade de rascunho — a mesma
# montagem, menor; a qualidade final sai só na entrega (entregar.py renderiza o index.html inteiro). --final: o de antes.
FINAL = "--final" in sys.argv
if not FINAL and os.path.exists(os.path.join(comp, "assets", "aroll_comp.mp4")):
    _s = open(os.path.join(comp, "index.html"), encoding="utf-8").read()
    if not os.path.exists(os.path.join(comp, "assets", "aroll_comp_leve.mp4")) or \
            os.path.getmtime(os.path.join(comp, "assets", "aroll_comp_leve.mp4")) < os.path.getmtime(os.path.join(comp, "assets", "aroll_comp.mp4")):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(comp, "assets", "aroll_comp.mp4"), "-vf", "scale=540:-2",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-g", "15", "-c:a", "aac", "-b:a", "96k",
                        "-movflags", "+faststart", os.path.join(comp, "assets", "aroll_comp_leve.mp4")], check=True)
    _l = (_s.replace('content="width=1080, height=1920"', 'content="width=540, height=960"')
            .replace('data-width="1080" data-height="1920"', 'data-width="540" data-height="960"')
            .replace("#root { position: relative; width: 100%; height: 100%;", "#root { position: relative; width: 540px; height: 960px;")
            .replace('<div id="cam" class="cam">', '<div id="esc" style="position:absolute;left:0;top:0;width:1080px;height:1920px;'
                     'transform:scale(.5);transform-origin:0 0"><div id="cam" class="cam">', 1)
            .replace("assets/aroll_comp.mp4", "assets/aroll_comp_leve.mp4"))
    _i = _l.index("<script", _l.index('id="esc"'))
    _k = _l.rindex("</div>", 0, _i)
    open(os.path.join(comp, "index_leve.html"), "w", encoding="utf-8").write(_l[:_k] + "</div></div>" + _l[_k + 6:])
saida = os.path.join(comp, "preview.mp4")
# pouco disco (o render com vários "workers" guarda cada quadro como imagem, ~3 GB num vídeo de 3 min): com menos de
# 8 GB livres, renderiza com 1 worker, que manda os quadros direto pro vídeo (mais lento, mas não falta espaço)
import shutil, tempfile
livre_gb = shutil.disk_usage(tempfile.gettempdir()).free / 1e9
extra = ["--workers", "1"] if livre_gb < 8 else []
if extra:
    print(f"⚠️ só {livre_gb:.1f} GB livres no disco: renderizando com 1 worker (mais lento). Avisar a pessoa pra liberar espaço.")
_leve = [] if FINAL or not os.path.exists(os.path.join(comp, "index_leve.html")) else ["-c", "index_leve.html", "--quality", "draft"]
try:
    subprocess.run(["npx", "--yes", f"hyperframes@{HYPERFRAMES_VERSION}", "render", ".", "-o", saida] + _leve + extra, cwd=comp, check=True)
finally:
    if os.path.exists(_LEVE):
        os.remove(_LEVE)
# o storyboard tem que mostrar exatamente o que o preview mostra (mesmo motor, mesma área segura, mesmas regras): os quadros
# são refeitos com o motor de agora, sem mexer na aprovação nem na etapa (só os quadros que mudaram são refeitos)
if os.path.exists(P.path("storyboard/momentos.json")):
    _sb = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "storyboard.py"), P.dir, "--atualizar"],
                         capture_output=True, text=True)
    print("storyboard atualizado junto com o preview" if _sb.returncode == 0 else f"⚠️ storyboard não atualizou: {(_sb.stderr or _sb.stdout)[-300:]}")
marcar(P.dir, "preview", "Preview pronto pra você ver", conferir="conferindo o preview")
print("preview pronto -> aba Preview da página do vídeo")
