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
from config import RAIZ, HYPERFRAMES_VERSION, hyperframes, render_env
import registro, armazem

AQUI = os.path.dirname(os.path.abspath(__file__))
pj = os.path.abspath(sys.argv[1]); slug = os.path.basename(pj)
p = json.load(open(os.path.join(pj, "projeto.json"), encoding="utf-8"))
comp = os.path.join(pj, "composicao")
if os.path.exists(os.path.join(comp, "assets", "aroll.rascunho")):   # 2026-11-22: o 1º corte é só pra medir
    print("❌ o vídeo cortado ainda é o rascunho do 1º corte (cortes.py --rascunho): rodar motor/respiros.py " + sys.argv[1] + " --aplicar antes."); sys.exit(1)

# 1. render (2026-11-19, entrega das clientes passando de 83 min com "faltam 20" parado na página):
#    - o chip de vídeo do computador codifica o vídeo (--gpu): medido numa cópia do C0290 no Elegante, 7,6 -> 3,2 min
#      (1 worker: 10,6 -> 5,9 min), imagem igual (SSIM 0,990); sem o chip, o HyperFrames cai sozinho no método de antes;
#    - o tempo previsto sai do computador (memória, disco, núcleos: regras.segundos_render) e, com o render andando, da
#      velocidade de verdade (regras.faltam_render); a página mostra a porcentagem e "faltam uns N min";
#    - vários workers SEMPRE mandando os quadros direto pro vídeo (config.render_env, 2026-11-22): ~1,2 GB no pico num
#      vídeo de 3 min, na mesma velocidade (antes, com menos de 8 GB livres, ia com 1 worker, 2 a 2,5x mais lento); se o
#      render cair no caminho que guarda os quadros e faltar disco (regras.falta_disco_render), tenta de novo com 1 worker;
#    - pouco disco (< regras.DISCO_MIN_GB): a página e o chat dizem quanto há livre e o que dá pra apagar (motor/espaco.py);
#    - 8 min sem andar = travou: para e avisa (antes esperava pra sempre);
#    - trava (motor/trava.py): nunca dois renders do mesmo vídeo, nem junto com o Salvar e refazer ou o CapCut.
import math, shutil, tempfile, time
import regras, painel, trava, espaco
os.makedirs(os.path.join(pj, "cache"), exist_ok=True)
local = os.path.join(pj, "cache", "entrega.mp4")
try:
    _dur = float(json.load(open(os.path.join(pj, "edicao.json"), encoding="utf-8")).get("duracao") or 0)
except Exception:
    _dur = 0
_livre = shutil.disk_usage(tempfile.gettempdir()).free / 1e9
try:
    _ram_gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
except (ValueError, OSError, AttributeError):
    _ram_gb = 16
_pouco_disco = _livre < regras.DISCO_MIN_GB
_um = _ram_gb <= 8.5          # com 8 GB de memória o próprio HyperFrames já vai com 1 worker (o disco não decide mais)
_extra = ["--gpu"]
_est = regras.segundos_render(_dur or 120, _um, True, os.cpu_count() or 8)
_aviso = espaco.resumo(_livre) if _pouco_disco else None
PASSOS = ["Fazendo o vídeo final", "Guardando na pasta editados", "Preparando a capa e a legenda do post"]
_ja = "--ja-renderizado" in sys.argv and os.path.exists(local)   # o render já saiu (ex.: refeito à mão depois de faltar disco)

# a trava vale pra ENTREGA INTEIRA (render, cópia, limpeza): o Salvar e refazer ou o CapCut no meio da limpeza perderiam
# arquivos. Ela vem ANTES de mexer na página: uma 2ª entrega recusada nunca apaga o andamento da que está rodando.
import atexit, contextlib, signal
_pilha = contextlib.ExitStack()
try:
    _pilha.enter_context(trava.segurar(pj, "entrega"))
except RuntimeError as e:          # outro trabalho montando este vídeo
    print("❌ " + str(e)); sys.exit(3)
_ESTADO = {"pronto": False, "pr": None}


def _matar_tudo(pr):
    """encerra o render E tudo que ele abriu (Chrome, ffmpeg): matar só o node deixava o ffmpeg codificando sozinho
    (2026-11-19, visto num teste interrompido). Mac/Linux: o grupo de processos; Windows: a árvore (taskkill /T)."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(pr.pid)], capture_output=True)
        else:
            os.killpg(os.getpgid(pr.pid), signal.SIGKILL)
    except Exception:
        try:
            pr.kill()
        except Exception:
            pass


def _fim():
    """saiu sem terminar (erro, interrompida): a página nunca fica presa em "fazendo o seu vídeo final"."""
    if _ESTADO["pr"] is not None and _ESTADO["pr"].poll() is None:
        _matar_tudo(_ESTADO["pr"])   # nunca deixa um render órfão gastando o computador
    if not _ESTADO["pronto"]:
        try:
            if (json.load(open(os.path.join(pj, "painel.json"), encoding="utf-8")).get("trabalhando") or {}).get("render"):
                painel.trabalhando(pj, "entrega", "")
        except Exception:
            pass
    _pilha.close()


atexit.register(_fim)
signal.signal(signal.SIGTERM, lambda *a: sys.exit(143))   # interrompida pelo Claude: passa pelo _fim
if not _ja:
    painel.zerar_entrega(pj)
    painel.trabalhando(pj, "entrega", "fazendo o seu vídeo final", regras.texto_minutos(math.ceil(_est / 60)), PASSOS,
                       {"render": True, "aviso": _aviso, "passo": 0})
    painel.progresso(pj, 0, regras.texto_minutos(math.ceil(_est / 60)))
    print(f"TEMPO: o vídeo final leva {regras.texto_minutos(math.ceil(_est / 60))} "
          f"({'1 worker' if _um else 'vários workers'}, {_livre:.1f} GB livres, {_ram_gb:.0f} GB de memória)", flush=True)
    if _aviso:
        print("POUCO ESPAÇO: " + _aviso["texto"], flush=True)
        for _s in _aviso["sugestoes"]:
            print(f"  [{_s['id']}] {_s['o_que']}: {_s['gb']} GB ({'do editor, posso apagar' if _s['tipo'] == 'do_editor' else 'dela, só com o sim dela'})", flush=True)


_tmp = os.path.join(pj, "cache", f"entrega.render-{os.getpid()}.mp4")


def _render(extra=_extra, modo="w"):
    """roda o render lendo a porcentagem que o HyperFrames imprime; devolve (código, últimas linhas, segundos).
    A saída é lida em UTF-8 (a barra de progresso usa █: no Windows a leitura padrão quebrava)."""
    # cada render grava num arquivo SÓ DELE e só vira o cache/entrega.mp4 inteiro, no fim (2026-11-19: duas entregas do
    # mesmo vídeo escreviam o mesmo arquivo; uma copiava o vídeo da outra pela metade e as duas subiam pro Drive)
    # qualidade "standard" (2026-11-19): o HyperFrames só usa o chip se um teste dele responder em 2 s; com o computador
    # ocupado (medido: 1-1,4 s carregado) ele volta CALADO pro x264 — no "delivery" era o x264 "slow" (C0290: 22 min).
    # No "standard" a volta é o x264 "medium" (~2x mais rápido); com o chip, ~10 Mbps (o Instagram recomprime pra ~4).
    # (não dá pra saber de fora se o chip falhou: o aviso de teste do HyperFrames aparece mesmo quando ele acaba usando o
    # chip; o "quanto falta" se corrige sozinho na codificação, pela velocidade medida)
    # sempre o vídeo comum (SDR), o do Instagram: gravação em HDR do iPhone fazia o montador sair em HDR e o branco da
    # legenda virar cinza (Amanda, 2026-11-30, vídeo de uma cliente: "ELA PRECISA SAIR BRANCA ...")
    pr = subprocess.Popen([*hyperframes(), "render", "-q", "standard", "--sdr", "-o", _tmp] + extra, cwd=comp,
                          env=render_env(dict(os.environ, HYPERFRAMES_DEBUG_GPU_PROBE="1")),   # o teste do chip vai pro render.log
                          **({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                          errors="replace", bufsize=1)
    _ESTADO["pr"] = pr
    t0 = ult_grav = time.time(); pct_ult = 0.0; cauda = []
    fase = {"nome": None, "desde": t0, "feitos": 0, "total": 0}; chip = {"ok": True}
    direto = {"sim": False}   # os quadros vão direto pro vídeo: a codificação anda junto com a captura (não vem depois)
    os.makedirs(os.path.join(pj, "entrega"), exist_ok=True)
    reg = open(os.path.join(pj, "entrega", "render.log"), modo, encoding="utf-8")
    reg.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} · {_livre:.1f} GB livres · {_ram_gb:.0f} GB de memória · "
              f"{os.cpu_count()} núcleos · {'1 worker' if _um else 'vários workers'} · previsto {_est / 60:.1f} min\n")
    parado = {"sim": False}
    ult_avanco_box = [t0]

    def vigia():          # thread: mata o render se a porcentagem parar de andar
        while pr.poll() is None:
            time.sleep(15)
            if regras.render_parado(ult_avanco_box[0], time.time()):
                parado["sim"] = True; _matar_tudo(pr); return
    import threading
    threading.Thread(target=vigia, daemon=True).start()
    for linha in pr.stdout:
        cauda = (cauda + [linha.rstrip()])[-40:]
        if "stream to the encoder" in linha or "Streaming frame" in linha:
            direto["sim"] = True
        if (not linha.startswith("@hf-progress") and "Capturing frame" not in linha and "Encoding frame" not in linha
                and "Streaming frame" not in linha):
            try:
                reg.write(linha)   # o registro do render fica no projeto (entrega/render.log): dá pra ver o que houve
            except Exception:
                pass
        if linha.startswith("@hf-progress"):
            try:
                _j = json.loads(linha.split(" ", 1)[1])
                pct = float(_j.get("pct") or 0)
            except Exception:
                continue
            if _j.get("code") != fase["nome"]:
                fase.update(nome=_j.get("code"), desde=time.time())
            fase.update(feitos=_j.get("done") or 0, total=_j.get("total") or 0)
            if pct > pct_ult:
                pct_ult = pct; ult_avanco_box[0] = time.time()
            if time.time() - ult_grav >= 10:
                ult_grav = time.time()
                try:
                    falta = regras.faltam_fase(fase["nome"], fase["feitos"], fase["total"], time.time() - fase["desde"],
                                               not _um and not direto["sim"], chip["ok"], pct_ult, time.time() - t0, _est)
                    painel.progresso(pj, pct_ult, regras.texto_faltam(falta))
                except Exception:
                    pass
    pr.wait()
    try:
        reg.write(f"{datetime.datetime.now():%H:%M:%S} · fim (código {pr.returncode}) · {(time.time() - t0) / 60:.1f} min\n"); reg.close()
    except Exception:
        pass
    if pr.returncode == 0 and os.path.isfile(_tmp) and os.path.getsize(_tmp) > 0:
        os.replace(_tmp, local)
    elif os.path.exists(_tmp):
        os.remove(_tmp)
    if parado["sim"]:
        cauda.append(f"o render parou de andar por {regras.RENDER_PARADO_S // 60} min em {pct_ult:.0f}% e foi interrompido")
    return pr.returncode, cauda, time.time() - t0


def _faltando():
    """arquivos que a montagem (composicao/index.html) usa e não existem — a limpeza de uma entrega anterior tira os
    vídeos intermediários (aroll_som.mp4, aroll_comp.mp4…), e a entrega de novo falhava na hora (2026-11-19)."""
    import re
    try:
        h = open(os.path.join(comp, "index.html"), encoding="utf-8").read()
    except OSError:
        return ["index.html"]
    return sorted({r for r in re.findall(r'src="(assets/[^"]+)"', h) if not os.path.exists(os.path.join(comp, r))})


if not _ja and _faltando():
    # reentrega (-v2) ou entrega rodada de novo: monta de novo com os mesmos passos do preview (porta única) antes do render
    print("MONTANDO: refazendo os arquivos da montagem que a entrega anterior limpou: " + ", ".join(_faltando()), flush=True)
    from config import Projeto, passos_montagem
    _P = Projeto(pj)
    _E = json.load(open(os.path.join(pj, "edicao.json"), encoding="utf-8"))
    for _passo in passos_montagem(_P.S, _E):
        _r = subprocess.run([sys.executable, "-I", os.path.join(AQUI, _passo), pj], capture_output=True, text=True)
        if _r.returncode:
            print(f"❌ não consegui montar de novo ({_passo}): " + (_r.stderr or _r.stdout).strip()[-400:]); sys.exit(1)
    if _faltando():
        print("❌ a montagem continua sem: " + ", ".join(_faltando())); sys.exit(1)

_rc, _cauda, _seg = (0, [], 0) if _ja else _render()
if _rc != 0 and regras.falta_disco_render(_cauda):
    # rede de segurança (2026-11-22): o render caiu no caminho que guarda os quadros e faltou disco → 1 worker, que manda
    # os quadros direto pro vídeo (mais lento, mas cabe). A página continua em "fazendo o seu vídeo final".
    print(f"POUCO ESPAÇO NO RENDER: faltou disco ({shutil.disk_usage(tempfile.gettempdir()).free / 1e9:.1f} GB livres); "
          "tentando de novo com 1 worker (mais lento)", flush=True)
    _um = True
    _rc, _cauda, _seg = _render(["--gpu", "--workers", "1"], "a")

if _rc != 0:      # mostra o motivo (antes ficava escondido: C0290, 2026-11-12); o _fim tira a espera da página
    print("❌ o render final falhou:\n" + "\n".join(_cauda[-25:]))
    print(f"disco livre: {shutil.disk_usage(tempfile.gettempdir()).free / 1e9:.1f} GB")
    sys.exit(1)
if not _ja:
    print(f"render: {_seg / 60:.1f} min", flush=True)

# 2. mover pra editados/ (nunca sobrescreve um anterior)
editados = os.path.join(RAIZ, "editados")
os.makedirs(editados, exist_ok=True)
base = f"{os.path.splitext(p['bruto'])[0]}-{p['padrao']}"
existentes = set(armazem.listar("editados"))      # modo Drive: o que já está no Drive também conta (nunca sobrescreve)
existentes -= armazem.sobras_de_envio("editados", local, p.get("entregas"))   # envio que falhou antes: a nova tentativa usa o mesmo nome
existentes |= {os.path.basename(e.get("arquivo") or "") for e in p.get("entregas", [])}   # nome de entrega já registrada nunca volta (mesmo que o arquivo tenha saído do Mac e do Drive)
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

# 3. versão usada (motor + padrão), pra reabrir exatamente igual. No Editor Reels comercial o motor e os estilos
# chegam por atalho, só com a chave: nunca viram cópia aberta na pasta dela (a versão guarda só a data)
hoje = datetime.datetime.now().strftime("%Y-%m-%d-%H%M")
ver = os.path.join(pj, "versao", hoje)
os.makedirs(ver, exist_ok=True)
if not os.path.islink(os.path.abspath(__file__)):
    shutil.copytree(AQUI, os.path.join(ver, "motor"), ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
    for f in ("padrao.json", "PLAYBOOK.md"):
        src = os.path.join(RAIZ, "padroes", p["padrao"], f)
        # reaberto "igual à entregue": a versão guarda o estilo que o vídeo usou de fato, o da entrega (2026-12-09)
        if f == "padrao.json" and p.get("estilo_da_entrega") and os.path.isfile(os.path.join(pj, p["estilo_da_entrega"])):
            src = os.path.join(pj, p["estilo_da_entrega"])
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(ver, f))
p.setdefault("entregas", []).append({"data": hoje, "arquivo": nome, "versao": "versao/" + hoje})
json.dump(p, open(os.path.join(pj, "projeto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# o vídeo aparece na aba Entrega NA HORA, com o botão Baixar (Amanda, 2026-11-19: "precisa ficar disponível assim que
# finalizar o vídeo"): logo depois de ir pra pasta editados, antes de qualquer outro passo — um erro adiante nunca deixa
# a página presa em "fazendo o vídeo final"
painel.marcar(pj, "entrega", "Seu vídeo está pronto pra baixar. A capa e a legenda vêm logo em seguida.")
_ESTADO["pronto"] = True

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

try:
    registro.etapa(slug, "entregue", saida=nome, entregue_em=hoje)
except Exception as e:
    print("⚠ não consegui marcar como entregue na lista de vídeos:", repr(e))

# inserções novas que ainda não subiram (imagens que a pessoa mandou pela página, opções guardadas): sobem agora
if armazem.modo() == "drive":
    armazem.enviar_pasta("insercoes/" + os.path.splitext(p["bruto"])[0])

# 5. a cópia de segurança (e, nas clientes, a subida pro Google Drive) segue por trás, no motor/entrega_fundo.py, sem
#    travar nada; a aba Entrega mostra o que está sendo feito.
painel.guardar(pj, "backup", "Cópia de segurança", "fazendo", "compactando")
subprocess.Popen([sys.executable, "-I", os.path.join(AQUI, "entrega_fundo.py"), pj],
                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

print(f"✅ VIDEO PRONTO: {nome} está em editados/ e já aparece na aba Entrega com o botão Baixar.")
print(f"Liberei {liberado / 1e6:.0f} MB no disco (só arquivos temporários de edição). "
      "Tudo pra reeditar está guardado.")
print("Seguindo por trás, sem travar: a cópia de segurança (motor/entrega_fundo.py; a aba Entrega mostra o andamento).")
if armazem.modo() == "drive":
    print(f"✅ Entregue: {nome} está no editados/ do seu Drive (conferido).")
    _mb = armazem.espaco(slug) / 1e6
    if _mb > 1:
        print(f"PERGUNTAR: as cópias deste vídeo no Mac (vídeo gravado, imagens e o vídeo entregue) ocupam "
              f"{_mb / 1000:.1f} GB e já estão no Drive. Perguntar se pode apagar do Mac; com o sim: "
              f"python motor/armazem.py liberar {slug}")
