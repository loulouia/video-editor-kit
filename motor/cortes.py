"""Aplica os cortes aprovados (cortes.json), a aceleração e o grading de cor e gera o A-roll.

Uso: python motor/cortes.py projetos/<video> <bruto_local.mp4>
     Vídeo gravado em mais de um arquivo: projeto.json -> "brutos": ["C0285.MP4", "C0286.MP4"] (em brutos/, na ordem).
     Aí os tempos (cortes.json, bruto.words.json) são da gravação inteira, um arquivo emendado no outro, e o
     argumento <bruto_local.mp4> é ignorado.
Lê de projeto.json: "aceleracao" (PLAYBOOK §2, escolhida no plano), "filtro" (id da lista do padrão, padrao.json -> filtros; vídeos antigos: "grading" = caminho da LUT, ex.: padroes/amanda/cor/lavado.cube | null = original),
"fim" (opcional, segundo do bruto onde o vídeo termina; padrão = duração do bruto).
Saída: composicao/assets/aroll.mp4  +  timeline.json (trechos mantidos e palavras no tempo final)
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ

P = Projeto(sys.argv[1])
ARQS = [os.path.join(RAIZ, "brutos", b) for b in P.p["brutos"]] if P.p.get("brutos") else [sys.argv[2]]
import armazem      # modo Drive: depois da entrega o vídeo gravado pode ter saído do Mac (tirar/devolver/mover/versão)
if armazem.modo() == "drive":
    import shutil as _sh
    for _a in ARQS:
        if not os.path.exists(_a):
            _n = os.path.basename(_a)
            try:
                _r = next((f for f in armazem.drive().listar("brutos") if f["nome"] == _n), None) or {}
                _gb, _livre = _r.get("tamanho", 0) / 1e9, _sh.disk_usage(RAIZ).free / 1e9
                if _livre < _gb + 1.0:      # cabe com 1 GB de folga, senão nem começa
                    sys.exit(f"POUCO ESPAÇO: pra mexer de novo neste vídeo eu preciso baixar do Drive o vídeo gravado "
                             f"({_gb:.1f} GB) e só há {_livre:.1f} GB livres no computador: libere uns {_gb + 1 - _livre:.1f} GB")
                print(f"baixando do Drive o vídeo gravado ({_gb:.1f} GB, uns {max(1, round(_gb * 1000 / 5 / 60))} min)…", flush=True)
                armazem.garantir("brutos/" + _n)
            except Exception as _e:
                if os.path.exists(_a + ".parte"):       # o pedaço baixado pela metade não fica ocupando o disco
                    os.remove(_a + ".parte")
                sys.exit(f"não consegui baixar do Drive o vídeo gravado ({str(_e)[:100]})")
SPEED = P.p.get("aceleracao")
if not SPEED:
    # 1º corte antes de a velocidade ir pro projeto (o plano.py visual grava): a do estilo, pela mesma conta da página
    # (Amanda, 2026-11-30, pacote do cliente Thomaz: o corte travava na 1ª vez em todo vídeo, "velocidade não definida")
    import velocidade
    _pn = P.path("painel.json")
    _pl = (json.load(open(_pn, encoding="utf-8")).get("plano") or {}) if os.path.exists(_pn) else {}
    SPEED = velocidade.para_o_video(P.dir, _pl, P.p.get("padrao")) or 1.0
LUT = P.lut()
# sem a gravação original em brutos/ (2026-12-07): o corte sai do vídeo cortado de agora (cortar_video.antes_do_corte)
SEM_GRAVACAO = not all(os.path.isfile(b) for b in ARQS)
if SEM_GRAVACAO:
    import cortar_video as _cv
    if not P.p.get("sem_original"):      # primeiro procurar e pedir o original; sem ele, só com o sim dela
        sys.exit(_cv.aviso_sem_original(P, [os.path.basename(b) for b in ARQS if not os.path.isfile(b)]))
    ANTES, DURS = _cv.antes_do_corte(P, SPEED)
    ARQS = [None]
else:
    DURS = [float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", b],
                                 capture_output=True, text=True).stdout) for b in ARQS]
INI = [sum(DURS[:k]) for k in range(len(DURS))]   # onde cada arquivo começa na gravação inteira
dur = sum(DURS)
FIM = P.p.get("fim", dur)

words = json.load(open(P.path("transcricao/bruto.words.json"), encoding="utf-8"))
cuts = sorted((c["de"], c["ate"]) for c in json.load(open(P.path("cortes.json"), encoding="utf-8")))

keep, t = [], 0.0
for a, b in cuts:
    if a > t:
        keep.append((round(t, 3), round(a, 3)))
    t = max(t, b)
keep.append((round(t, 3), round(FIM, 3)))
# ORDEM DOS TRECHOS (Ajuste fino, Amanda 2026-11-18: "reposicionar a parte do vídeo"): projeto.json -> "ordem" = os
# trechos da gravação [de, ate] na ordem em que entram no vídeo (motor/cortar_video.py -> mover). Os trechos mantidos
# são divididos nas pontas da ordem, postos nessa ordem e os que voltam a ficar colados na gravação se juntam de novo.
keep = __import__("cortar_video").ordenar_keep(keep, P.p.get("ordem") or [])
# INSERT ("só a mídia", Amanda 2026-11-24): projeto.json -> "insertos" = [{id, t, dur}]: dur segundos em que o vídeo dela
# pausa e só a mídia aparece, logo depois do ponto t da gravação. Cada um é um pedaço de uma "gravação" preta e muda que
# vem depois das de verdade: tudo que soma os pedaços (tempo, cortes, zoom, storyboard) conta ele sem mudar nada.
REAL, _ID = dur, {}
for _ins in sorted(P.p.get("insertos") or [], key=lambda x: x["t"]):
    _v0, _d = round(sum(DURS), 3), round(_ins["dur"] * SPEED, 3)
    ARQS.append(None); INI.append(_v0); DURS.append(_d); _ID[_v0] = _ins["id"]
    _k = next((i for i, (a, b) in enumerate(keep) if a < _ins["t"] <= b), None)
    if _k is None:      # o ponto caiu num corte: logo depois do pedaço que termina antes dele
        _k = max((i for i, (a, b) in enumerate(keep) if b <= _ins["t"] < REAL), key=lambda i: keep[i][1], default=-1)
        keep.insert(_k + 1, (_v0, round(_v0 + _d, 3)))
    else:
        a, b = keep[_k]
        keep[_k:_k + 1] = [(a, round(_ins["t"], 3)), (_v0, round(_v0 + _d, 3))] + ([(round(_ins["t"], 3), b)] if b > _ins["t"] else [])

# PEDAÇOS NO QUADRO EXATO (Amanda, 2026-12-01, no IMG_1252: o corte dos respiros comeu o começo do "Numa", do "clica" e
# do "Eu"): cada pedaço de imagem tem um número inteiro de quadros e a junção espera o quadro inteiro acabar; o som do
# pedaço era mais curto e ganhava um silêncio de até 1 quadro em cada emenda. Somado (0,12 s em 23 emendas), o som do
# vídeo cortado ficava atrasado em relação à conta do editor (to_final / para_bruto), e o corte medido no vídeo cortado
# caía em cima do começo da palavra na gravação. Agora as pontas dos pedaços caem nos quadros da gravação (no máximo
# meio quadro de diferença), e imagem, som e conta andam juntos. Só nos vídeos novos ou já feitos assim
# (timeline.json -> "quadro_exato"): um vídeo em andamento do jeito antigo continua igual, sem mudar o tempo das legendas.
try:
    _tl_antes = json.load(open(P.path("timeline.json"), encoding="utf-8"))
except (OSError, ValueError):
    _tl_antes = None
QUADRO_EXATO = _tl_antes is None or bool(_tl_antes.get("quadro_exato"))
if QUADRO_EXATO:
    def _fps(arq):
        if arq is None:
            return 30.0
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate",
                            "-of", "csv=p=0", arq], capture_output=True, text=True).stdout.strip()
        try:
            n_, d_ = r.split("/")
            return float(n_) / float(d_) if float(d_) else 30.0
        except ValueError:
            return 30.0
    FPS = [_fps(a_) for a_ in ARQS]

    def _no_quadro(t):
        for f_, (i0, d0) in enumerate(zip(INI, DURS)):
            if i0 - 1e-6 <= t <= i0 + d0 + 1e-6:
                return round(i0 + round((t - i0) * FPS[f_]) / FPS[f_], 3)
        return t
    keep = [(x_, y_) for x_, y_ in ((_no_quadro(a_), _no_quadro(b_)) for a_, b_ in keep) if y_ - x_ > 0.02]

if SEM_GRAVACAO:
    keep, TRECHOS_CORTADO = _cv.no_cortado(keep, ANTES, SPEED, real=REAL)


def to_final(x):
    """Tempo do bruto -> tempo final (depois dos cortes, da ordem e da aceleracao)."""
    acc = 0.0
    for a, b in keep:
        if a <= x <= b:
            return (acc + x - a) / SPEED
        acc += b - a
    prox = [k for k in keep if x < k[0] < REAL]   # num corte: vai pro começo do trecho que vem depois na gravação
    return to_final(min(prox)[0]) if prox else acc / SPEED

final_words = sorted((dict(w, fs=round(to_final(w["s"]), 3), fe=round(to_final(w["e"]), 3))
                      for w in words if w["s"] < FIM and not any(a <= w["s"] < b for a, b in cuts)), key=lambda w: w["fs"])
total = sum(b - a for a, b in keep) / SPEED
# os tempos mudaram (cortes novos, outra velocidade) e quem chamou não vai remapear (o respiros.py remapeia e passa
# --manter-mapas): o mapa do rosto e os recortes apontam pros tempos velhos e saem — o storyboard faz o mapa rápido de
# novo (auditoria 2026-11-17: legenda e fotos ficavam encaixadas no rosto do lugar errado)
if _tl_antes and ([list(k) for k in _tl_antes.get("keep", [])] != [list(k) for k in keep] or _tl_antes.get("speed") != SPEED) \
        and "--manter-mapas" not in sys.argv:
    import shutil as _sh
    for _f in ("cache/rosto.json", "cache/rosto_rapido.json", "cache/subject.webm", "cache/subject_todos.webm"):
        if os.path.exists(P.path(_f)):
            os.remove(P.path(_f))
    _sh.rmtree(P.path("cache", "recortes"), ignore_errors=True)
    print("tempos novos: mapa do rosto e recortes velhos apagados (refeitos na montagem)")
# o timeline.json só é gravado com o vídeo pronto (2026-11-24: falhando no meio, ficava o novo ao lado do vídeo velho)
_TL = {"speed": SPEED, "keep": keep, "duration": round(total, 3), "words": final_words}
if P.p.get("respiros") is False:      # cortado com a fala natural (aba Escolhas, 2026-12-02): o storyboard confere
    _TL["respiros"] = False
if QUADRO_EXATO:
    _TL["quadro_exato"] = True
_acc, _ins_tl = 0.0, []
for a, b in keep:                    # onde cada insert ficou no vídeo cortado (só quando há algum)
    if a >= REAL and a in _ID:
        _ins_tl.append({"id": _ID[a], "de": round(_acc / SPEED, 3), "ate": round((_acc + b - a) / SPEED, 3), "bruto": [a, b]})
    _acc += b - a
if _ins_tl:
    _TL["insertos"] = _ins_tl

if SEM_GRAVACAO:      # a imagem e o som vêm do vídeo cortado de agora, já na velocidade e na cor (o filtro não muda)
    _cv.cortar_do_cortado(P, TRECHOS_CORTADO, os.path.join(P.assets, "aroll.mp4"))
    json.dump(_TL, open(P.path("timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.path.exists(os.path.join(P.assets, "aroll_sem_filtro.mp4")):
        os.remove(os.path.join(P.assets, "aroll_sem_filtro.mp4"))
    print(f"sem o original: cortado do vídeo cortado | trechos: {len(keep)} | duracao final: {total:.2f}s")
    sys.exit(0)

# arquivos intermediários (este, aplicar_filtro, compor_camadas, montar_layouts) em -preset veryfast crf 16 (2026-11-17):
# medido num trecho do C0286, 2,2× mais rápido que o medium com a mesma nota de qualidade (SSIM 0,9669 x 0,9653) e
# arquivo menor; o vídeo final é recodificado na entrega de qualquer jeito
# ffmpeg: recorta cada trecho, micro-fade de audio (evita estalo), concatena, acelera mantendo o tom e aplica a cor
pedacos = []   # (arquivo, início, fim) no tempo de cada arquivo; trecho que atravessa a emenda vira dois
for a, b in keep:
    for f, (i0, d0) in enumerate(zip(INI, DURS)):
        x, y = max(a, i0), min(b, i0 + d0)
        if y - x > 0.02:
            pedacos.append((f, round(x - i0, 3), round(y - i0, 3)))
# cada pedaço entra como uma entrada própria, já posicionada (-ss antes do -i): o ffmpeg só decodifica o que fica
# (Amanda, 2026-11-17: "lógica burra que faz demorar demais" — com trim numa entrada só ele lia a gravação inteira:
# no C0286, 2 min 54 s lidos pra ficar com 32 s). Com recodificação o -ss de entrada é exato no quadro.
parts, labels, entradas = [], [], []


def _entrada(f):
    """a gravação f; o insert é preto e mudo (48 kHz, estéreo), com folga no fim pro -ss/-t"""
    if ARQS[f] is not None:
        return ["-i", ARQS[f]]
    d = DURS[f] + 2
    return ["-f", "lavfi", "-i", f"color=c=black:s=1080x1920:r=30:d={d:.3f}[out0];anullsrc=r=48000:cl=stereo:d={d:.3f}[out1]"]


for k, (f, a, b) in enumerate(pedacos):
    d = b - a
    m = min(a, 1.0)     # entra 1 s antes e o trim corta nos MESMOS quadros de antes (o tempo da entrada = original − ss)
    # muitos pedaços = muitos decodificadores abertos ao mesmo tempo (~31 MB cada; 300 pedaços passariam de 9 GB):
    # acima de 80, cada um com menos threads (com 54, limitar deixava 30% mais lento e economizava pouco)
    entradas += (["-threads", "2"] if len(pedacos) > 80 else []) + ["-ss", f"{a - m:.3f}", "-t", f"{d + m + 0.5:.3f}"] + _entrada(f)
    parts.append(f"[{k}:v]trim={m:.3f}:{m + d:.3f},setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1[v{k}];"
                 f"[{k}:a]atrim={m:.3f}:{m + d:.3f},asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.012,afade=t=out:st={d-0.012:.3f}:d=0.012[a{k}];")
    labels.append(f"[v{k}][a{k}]")
# A IMAGEM DE CADA GRAVAÇÃO LIDA UMA VEZ SÓ (Amanda, 2026-11-22: "o que é melhor pro meu cliente e pro resultado???" →
# "Sim, aplique"): com um leitor de vídeo por pedaço, 161 pedaços (gravação da Sony, som limpo) abriam 161 leitores e
# esgotavam a memória (648 s). Agora cada gravação é lida uma vez, do começo ao fim, e cada pedaço pega os MESMOS quadros
# (os de tempo em [a, a+d), o mesmo trim) enquanto ela passa; o SOM continua como sempre, pedaço por pedaço (as entradas
# de cima, que não leem o vídeo). Conferido quadro a quadro e amostra a amostra: idêntico no C0290 (161 pedaços: 648 s →
# 242 s), no IMG_1238 (65 → 32 s), no alex-cooper e num vídeo de iPhone HEVC com quadros variáveis. Única exceção: pedaços
# fora da ordem da gravação ("mover" do Ajuste fino) ou --um-por-um: um leitor por pedaço, como antes (lidos uma vez,
# os quadros de um pedaço que vem antes no vídeo e depois na gravação ficariam todos guardados na memória).
_por_arq = {}
for k, (f, a, b) in enumerate(pedacos):
    _por_arq.setdefault(f, []).append(k)
UMA_LEITURA = "--um-por-um" not in sys.argv and all(
    pedacos[ks[i]][1] < pedacos[ks[i + 1]][1] for ks in _por_arq.values() for i in range(len(ks) - 1))
if UMA_LEITURA:
    _som = [p_.split(";")[1] + ";" for p_ in parts]       # o som de cada pedaço, exatamente como sempre
    parts = []
    for n_, (f, ks) in enumerate(sorted(_por_arq.items())):
        entradas += _entrada(f)                           # a gravação inteira, só a imagem
        parts.append(f"[{len(pedacos) + n_}:v]split={len(ks)}" + "".join(f"[sv{k}]" for k in ks) + ";")
    for k, (f, a, b) in enumerate(pedacos):
        parts.append(f"[sv{k}]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,"
                     f"crop=1080:1920,setsar=1[v{k}];" + _som[k])
# PEDAÇO REPETIDO (Duplicar, Amanda 2026-12-01): o mesmo pedaço da gravação lido UMA vez e dividido (split/asplit)
# em quantas vezes ele entra; sem repetição, nada aqui muda
_rep = {}
for k, pc in enumerate(pedacos):
    _rep.setdefault(pc, []).append(k)
if any(len(ks) > 1 for ks in _rep.values()):
    entradas, parts = [], []
    for n_, (pc, ks) in enumerate(_rep.items()):
        f, a, b = pc
        d, m = b - a, min(a, 1.0)
        entradas += (["-threads", "2"] if len(_rep) > 80 else []) + ["-ss", f"{a - m:.3f}", "-t", f"{d + m + 0.5:.3f}"] + _entrada(f)
        vs, as_ = "".join(f"[v{k}]" for k in ks), "".join(f"[a{k}]" for k in ks)
        parts.append(f"[{n_}:v]trim={m:.3f}:{m + d:.3f},setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
                     + (f",split={len(ks)}{vs};" if len(ks) > 1 else f"{vs};")
                     + f"[{n_}:a]atrim={m:.3f}:{m + d:.3f},asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.012,afade=t=out:st={d-0.012:.3f}:d=0.012"
                     + (f",asplit={len(ks)}{as_};" if len(ks) > 1 else f"{as_};"))
lut = ("," + P.filtro()) if P.filtro() else ""      # filtro escolhido (ou a LUT antiga do "grading")
ESCALA = "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1"
fc = "".join(parts) + "".join(labels) + f"concat=n={len(pedacos)}:v=1:a=1[vc][ac];" \
     f"[vc]setpts=PTS/{SPEED},fps=30,{ESCALA}{lut}[v];[ac]atempo={SPEED}[a]"
os.makedirs(P.assets, exist_ok=True)
out = os.path.join(P.assets, "aroll.mp4")
# --rascunho (2026-11-22, "OTIMIZAR TUDO, sem perder qualidade"): o 1º corte da preparação só serve pra transcrever e
# medir os respiros (o SOM), e o respiros.py faz o vídeo de novo logo depois. O rascunho é o MESMO corte (a mesma conta,
# então o som sai idêntico) com a imagem pequena (540x960, ultrafast), marcado por composicao/assets/aroll.rascunho:
# storyboard, preview e entrega recusam enquanto ela existir; o corte de verdade apaga a marca.
RASCUNHO = "--rascunho" in sys.argv
MARCA = os.path.join(P.assets, "aroll.rascunho")
if RASCUNHO:
    fc = fc.replace("1080:1920", "540:960")      # a imagem pequena desde o começo (o som não muda)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + entradas + ["-filter_complex", fc,
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264"] + (["-preset", "ultrafast", "-crf", "30"] if RASCUNHO else
                                                                       ["-preset", "veryfast", "-crf", "16"]) +
               ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out + ".parte.mp4"], check=True)
os.replace(out + ".parte.mp4", out)
json.dump(_TL, open(P.path("timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if RASCUNHO:
    open(MARCA, "w").write("1º corte da preparação: o respiros.py --aplicar faz o vídeo de verdade\n")
elif os.path.exists(MARCA):
    os.remove(MARCA)

# qual filtro saiu no corte (motor/aplicar_filtro.py troca o filtro depois sem ler a gravação de novo); a cópia sem
# filtro de um corte antigo não vale mais
import aplicar_filtro
aplicar_filtro.gravar_marca(P, P.p.get("filtro") or ("grading" if P.lut() else "original"))
if os.path.exists(os.path.join(P.assets, "aroll_sem_filtro.mp4")):
    os.remove(os.path.join(P.assets, "aroll_sem_filtro.mp4"))
print(f"trechos mantidos: {len(keep)} | cortes: {len(cuts)} | aceleracao {SPEED}x | cor: {os.path.basename(LUT) if LUT else 'original'} | duracao final: {total:.2f}s")
for a, b in cuts:
    print(f"  corte {a:6.2f}-{b:6.2f} ({b-a:.2f}s)")
