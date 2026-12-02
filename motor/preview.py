"""Preview do vídeo — SÓ depois que a pessoa clicou em "Aprovar storyboard" na página do vídeo.

Regra (Amanda, 2026-11-09): o preview nunca é gerado sem a aprovação do storyboard pelo botão da página
(painel.json -> storyboard.aprovado). Frase no chat ("siga", "pode seguir") não substitui o botão.
Se ela mandou comentários ("Enviar comentários"), o Claude ajusta, roda o storyboard de novo (a aprovação volta a
ficar vazia) e espera ela aprovar a versão nova.

Uso:  python motor/preview.py projetos/<slug>
Faz:  confere a aprovação -> monta (o mesmo vídeo que a entrega renderiza) -> conferência -> hyperframes check -> aba Preview.
      Sem render (Amanda, 2026-11-17, "tirar o mp4"): o Ajuste fino toca a montagem viva; o mp4 só sai na entrega.
      --mp4 (ou --final) ainda grava composicao/preview.mp4, se precisar de um arquivo.
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, HYPERFRAMES_VERSION, hyperframes
from painel import marcar

P = Projeto(sys.argv[1])
if os.path.exists(P.path("composicao", "assets", "aroll.rascunho")):   # 2026-11-22: o 1º corte é só pra medir
    sys.exit("PARADO: o vídeo cortado ainda é o rascunho do 1º corte (cortes.py --rascunho). Rodar motor/respiros.py " + sys.argv[1] + " --aplicar antes.")
pj = P.path("painel.json")
painel = json.load(open(pj, encoding="utf-8")) if os.path.exists(pj) else {}
sb = painel.get("storyboard") or {}
# direto ao resultado (plano.py automatico): ela não passa pela aba Storyboard, então o storyboard conta como aprovado
# automaticamente (revisão de 2026-11-21: o preview.py recusava e o direto ao resultado nunca chegava ao fim)
if not sb.get("aprovado") and (painel.get("plano") or {}).get("automatico"):
    import json_seguro, time as _t
    with json_seguro.editar(pj) as _d:
        _d.setdefault("storyboard", {})["aprovado"] = "automático · " + _t.strftime("%d/%m/%Y %H:%M")
        sb = _d["storyboard"]
if not sb.get("aprovado"):
    sys.exit("PARADO: o storyboard ainda não foi aprovado na página do vídeo (botão \"Aprovar storyboard\"). "
             "Esperar ela aprovar — não gerar o preview antes.")
if sb.get("notas") and str(sb["aprovado"]).startswith("com comentários"):
    sys.exit("PARADO: ela mandou comentários no storyboard. Ajustar cada um, rodar o storyboard de novo e esperar "
             "a aprovação da versão nova.")
# aprovou com escolhas nos quadros (zoom, som, foto, unir, efeito) e sem comentário escrito: as escolhas entram agora, no
# storyboard refeito sem tirar a aprovação, e o preview segue (Amanda, 2026-11-30: "Sim, aprova direto")
if any(sb.get(k) for k in ("zooms", "sons", "trocas", "unir", "separar", "efeitos")):
    print("aplicando as escolhas dela no storyboard (a aprovação continua)", flush=True)
    _r = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "storyboard.py"), P.dir,
                         "--manter-aprovacao"], capture_output=True, text=True)
    if _r.returncode:
        sys.exit((_r.stdout + _r.stderr).strip()[-1500:] or "PARADO: o storyboard com as escolhas dela não saiu")
    painel = json.load(open(pj, encoding="utf-8"))
    sb = painel.get("storyboard") or {}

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
from config import precisa_momentos
from config import passos_cartoes
_PASSOS = passos_montagem(P.S, _E) if (P.S.get("modo") in ("narrado", "caderno") or _COM_LAYOUTS) else passos_cartoes(P.S, _E, P.dir)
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
# sem o teste de contraste (2026-11-22, "OTIMIZAR TUDO, sem perder qualidade"): no C0290 ele conferia 0 elementos e
# levava ~10 s dos ~40 s do check; o resto (erros da montagem, o que roda, layout, a varredura) continua igual
r = subprocess.run([*hyperframes(), "check", ".", "--no-contrast"], cwd=comp, capture_output=True, text=True)
print((r.stdout + r.stderr)[-1500:])
if r.returncode:
    sys.exit("hyperframes check falhou — corrigir antes do preview")
GRAVAR_MP4 = "--mp4" in sys.argv or "--final" in sys.argv
# o vídeo-base leve (540 de largura) que o Ajuste fino toca (montagem viva com ?leve=1): sempre em dia, com ou sem mp4
_bc, _bl = os.path.join(comp, "assets", "aroll_comp.mp4"), os.path.join(comp, "assets", "aroll_comp_leve.mp4")
if os.path.exists(_bc) and (not os.path.exists(_bl) or os.path.getmtime(_bl) < os.path.getmtime(_bc)):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", _bc, "-vf", "scale=540:-2", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "28", "-g", "15", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", _bl], check=True)
# o preview NÃO renderiza mais um mp4 (Amanda, 2026-11-17: "tirar o mp4"): a aba Preview (Ajuste fino) toca a MONTAGEM
# VIVA, que é a mesma composição que a entrega renderiza — o que ela vê é o que sai. O render leve levava ~3,7× a duração
# do vídeo (uns 12 min num vídeo de 3 min) e ninguém assistia. composicao/preview.json marca que o preview está pronto.
import time as _time
_pmp4 = os.path.join(comp, "preview.mp4")
if not GRAVAR_MP4:
    if os.path.exists(_pmp4):
        os.remove(_pmp4)        # um mp4 de antes ficaria velho (mostraria uma montagem que não é a de agora)
    json.dump({"pronto": _time.strftime("%d/%m %H:%M"), "composicao": os.path.getmtime(os.path.join(comp, "index.html"))},
              open(os.path.join(comp, "preview.json"), "w", encoding="utf-8"))
else:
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
    # vários workers mandando os quadros direto pro vídeo (config.render_env, 2026-11-22: ~0,4 GB por minuto no pico, na
    # mesma velocidade; antes, com menos de 8 GB livres, ia com 1 worker); se faltar disco no caminho que ainda guarda os
    # quadros (regras.falta_disco_render), tenta de novo com 1 worker
    import shutil, tempfile, regras
    from config import render_env
    livre_gb = shutil.disk_usage(tempfile.gettempdir()).free / 1e9
    if livre_gb < regras.DISCO_MIN_GB:
        print(f"⚠️ só {livre_gb:.1f} GB livres no disco. Avisar a pessoa pra liberar espaço (motor/espaco.py ver).")
    _leve = [] if FINAL or not os.path.exists(os.path.join(comp, "index_leve.html")) else ["-c", "index_leve.html", "--quality", "draft"]
    try:
        for extra in (["--gpu"], ["--gpu", "--workers", "1"]):     # chip de vídeo, como a entrega (2026-11-19)
            _pr = subprocess.Popen([*hyperframes(), "render", ".", "--sdr", "-o", saida] + _leve + extra, cwd=comp, env=render_env(),   # sempre SDR (2026-11-30)
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            _cauda = []
            for _ln in _pr.stdout:
                print(_ln, end=""); _cauda = (_cauda + [_ln.rstrip()])[-40:]
            if _pr.wait() == 0:
                break
            if "--workers" in extra or not regras.falta_disco_render(_cauda):
                raise subprocess.CalledProcessError(_pr.returncode, "hyperframes render")
            print("⚠️ faltou disco no render: tentando de novo com 1 worker (mais lento)", flush=True)
    finally:
        if os.path.exists(_LEVE):
            os.remove(_LEVE)
# o storyboard tem que mostrar exatamente o que o preview mostra (mesmo motor, mesma área segura, mesmas regras): os quadros
# são refeitos com o motor de agora, sem mexer na aprovação nem na etapa (só os quadros que mudaram são refeitos)
if os.path.exists(P.path("storyboard/momentos.json")):
    _sb = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "storyboard.py"), P.dir, "--atualizar", "--sem-montar"],
                         capture_output=True, text=True)
    print("storyboard atualizado junto com o preview" if _sb.returncode == 0 else f"⚠️ storyboard não atualizou: {(_sb.stderr or _sb.stdout)[-300:]}")
# mexeu numa aba de antes com o preview já feito: o vídeo novo vira versão nova (Amanda, 2026-11-23; ajuste.py)
import ajuste as _aj
_vn = _aj.versao_depois_de_mexer(P.dir)
if _vn:
    print(f"versão {_vn} guardada (o vídeo de antes continua na lista de versões do Ajuste fino)")
marcar(P.dir, "preview", "Preview pronto pra você ver", conferir="conferindo o preview")
print("preview pronto -> aba Preview da página do vídeo")
