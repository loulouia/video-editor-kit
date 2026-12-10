"""Filtros do vídeo (aba Escolhas): uma miniatura do vídeo dela em cada filtro do padrão (padrao.json -> filtros).

Pega um quadro do vídeo que ela gravou (o bruto, no meio, com o rosto) e aplica cada filtro da lista do padrão.
As miniaturas ficam em projetos/<slug>/escolhas/filtros/<id>.jpg (fora do cache: a página mostra, então fica guardado)
e o programa imprime as opções prontas pra pergunta "filtro" da aba Escolhas (motor/plano.py).
"Corrigir lavado" só entra nas opções se o vídeo estiver lavado (motor/medir_cor.py): em vídeo normal ele deixa a pele
laranja.

Com --padrao <id> (aba Escolhas com a escolha do padrão): usa a lista de filtros DESSE padrão, guarda as miniaturas em
escolhas/filtros/<id>/ e a pergunta sai com "padrao": "<id>" (a página só mostra a do padrão marcado). Rodar uma vez
pra cada padrão.

Com vários --padrao (aba Escolhas, motor/escolhas_iniciais.py): um run só pra todos os padrões; cada filtro diferente é
feito uma vez (os padrões repetem filtros: 27 opções, 9 diferentes), em escolhas/filtros/f-<impressão>.jpg/.mp4, e sai
uma lista de perguntas (uma por padrão).

Uso: python motor/filtros.py projetos/<slug> [segundo] [--padrao <id> [--padrao <id2> ...]]
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ

args = sys.argv[1:]
EVITAR = ""
if "--evitar" in args:
    i = args.index("--evitar"); EVITAR = args[i + 1]; del args[i:i + 2]
PADROES = []
while "--padrao" in args:
    i = args.index("--padrao"); PADROES.append(args[i + 1]); del args[i:i + 2]
PADRAO = PADROES[0] if len(PADROES) == 1 else None
P = Projeto(args[0])


def lista_do_sistema():
    """os filtros de quem não tem lista própria: os do estilo base do sistema (são iguais em todos os estilos de fábrica)."""
    import glob
    fs = [os.path.join(RAIZ, "padroes", __import__("config").ESTILO_DO_SISTEMA, "padrao.json")] + sorted(glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")))
    for f in fs:
        try:
            lst = (json.load(open(f, encoding="utf-8")).get("filtros") or {}).get("lista")
        except Exception:
            continue
        if lst:
            return lst
    return [{"id": "original", "nome": "Original", "ffmpeg": None}]


# estilo sem "filtros" no padrao.json (o estilo que a cliente está criando, "em criação", nasce sem: Amanda, 2026-12-02,
# cliente do Editor Reels: "não dá opção de nenhum filtro e não deixa avançar") usa a lista do sistema
LISTAS = {p: (json.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8")).get("filtros") or {}).get("lista")
          or lista_do_sistema() for p in PADROES} or {None: (P.S.get("filtros") or {}).get("lista") or lista_do_sistema()}
bruto = os.path.join(RAIZ, "brutos", (P.p.get("brutos") or [P.p["bruto"]])[0])
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", bruto],
                           capture_output=True, text=True).stdout.strip() or 10)
t = float(args[1]) if len(args) > 1 else max(0.0, min(dur * 0.4, dur - 10.5))

# O vídeo do celular é o momento da frase de exemplo (Amanda, 2026-11-13: "a ideia é conseguir ver como a legenda do
# padrão se comportará"): a mesma frase que a prévia escreve em cima, no tempo da fala e com o som (motor/previa_frase.py).
# Do vídeo cortado (aroll) quando ele existe e ainda não tem filtro; senão do bruto, com a transcrição do bruto.
import previa_frase
FONTE_V, FRASE = bruto, None
try:
    _pl = json.load(open(P.path("painel.json"), encoding="utf-8")).get("plano") or {}
    _gq = next((q for q in _pl.get("perguntas") or [] if q.get("id") == "gancho"), None)
    if _gq:
        EVITAR += " " + " ".join([o.get("texto") or "" for o in _gq.get("opcoes") or []] + [_gq.get("texto") or ""])
except Exception:
    pass
_ar, _wa, _wb = P.path("composicao", "assets", "aroll.mp4"), P.path("transcricao", "aroll.words.json"), P.path("transcricao", "bruto.words.json")
_com_filtro = (P.p.get("filtro") not in (None, "original")) or bool(P.p.get("grading"))
_rascunho = os.path.exists(P.path("composicao", "assets", "aroll.rascunho"))   # 1º corte (cortes.py --rascunho): imagem pequena
for _v, _w in ((_ar, _wa), (bruto, _wb)):
    if _v == _ar and (_com_filtro or _rascunho):     # o rascunho nunca vira a prévia dela: usa a gravação (2026-11-22)
        continue
    if os.path.exists(_v) and os.path.exists(_w) and len(args) < 2:
        try:
            _pw = [(w["s"], w["w"]) for w in json.load(open(_w, encoding="utf-8"))]
            FRASE = None
            try:   # a frase que o celular já mostra fica, se ainda vale (nada é cortado de novo à toa; 2026-11-21)
                _ja0 = json.load(open(P.path("escolhas", "previa.json"), encoding="utf-8"))
                if _ja0.get("fonte") == os.path.relpath(_v, RAIZ):
                    FRASE = previa_frase.ainda_vale(_pw, _ja0, EVITAR)
            except Exception:
                FRASE = None
            FRASE = FRASE or previa_frase.escolher(_pw, EVITAR)
        except Exception:
            FRASE = None
        if FRASE:
            FONTE_V, t = _v, FRASE["inicio"]
            break
OUT = P.path("escolhas", "filtros")
REL = "escolhas/filtros"
os.makedirs(OUT, exist_ok=True)

# lido do vídeo 4K uma vez só (Amanda, 2026-11-11: a aba Escolhas tem que sair rápido): a medida de cor, o quadro e os
# 5 s ficam guardados em escolhas/; cada filtro sai dessas cópias pequenas, todos ao mesmo tempo
from concurrent.futures import ThreadPoolExecutor
ESC = P.path("escolhas"); os.makedirs(ESC, exist_ok=True)
velho = lambda f: not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(FONTE_V)


def curto(f):
    """Prévia feita quando era mais curta (5 s) é refeita com o tamanho de agora."""
    try:
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                 capture_output=True, text=True).stdout.strip())
        df = dur if FONTE_V == bruto else float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "csv=p=0", FONTE_V], capture_output=True, text=True).stdout.strip() or dur)
        return d < min(SEG_PREVIA, df - t) - 0.6
    except Exception:
        return True
fl = os.path.join(ESC, "lavado.json")
SEG_PREVIA = 10         # prévia que roda no celular da aba Escolhas (Amanda, 2026-11-11: imagem parada não serve;
                        # 2026-11-13: 10 s, pra ver título, legenda e palavra grande de cada padrão — video.html PV_CICLO)
base = os.path.join(ESC, "previa.mp4")
fpj = os.path.join(ESC, "previa.json")         # a frase de exemplo e de onde saiu o vídeo (o servidor manda pra página)
_ja = {}
try:
    _ja = json.load(open(fpj, encoding="utf-8"))
except Exception:
    pass
_quer = {"fonte": os.path.relpath(FONTE_V, RAIZ), "inicio": round(t, 3)}
mudou = {k: _ja.get(k) for k in _quer} != _quer
quadro = os.path.join(ESC, "quadro.png")
PEQ = "scale=360:640:force_original_aspect_ratio=increase,crop=360:640"


def medir():
    if velho(fl):
        r = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "medir_cor.py"), bruto],
                           capture_output=True, text=True, timeout=300)
        json.dump(json.loads(r.stdout.strip().splitlines()[-1]), open(fl, "w", encoding="utf-8"))


def cortar():
    if velho(base) or velho(quadro) or curto(base) or mudou:
        # só o 1º som da gravação (2026-12-09): o iPhone grava um 2º som, espacial, que o ffmpeg não lê, e o "todos os
        # sons" fazia a prévia de todos os filtros falhar calada (IMG_7053: "no decoder found for apple_apac")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-t", str(SEG_PREVIA), "-i", FONTE_V,
                        "-filter_complex", f"[0:v]{PEQ},fps=30,split[a][b]",
                        "-map", "[a]", "-map", "0:a:0?", "-c:a", "aac", "-b:a", "96k", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", base,
                        "-map", "[b]", "-frames:v", "1", quadro],
                       capture_output=True, stdin=subprocess.DEVNULL)


with ThreadPoolExecutor(2) as ex:
    fm, fc = ex.submit(medir), ex.submit(cortar)
    fc.result()
    try:
        fm.result()
    except Exception:
        pass
# em que velocidade o vídeo do celular está (o cortado já vem acelerado; o bruto é 1×): a página toca na velocidade escolhida
_vf = 1.0
if FONTE_V == _ar:
    try:
        _vf = json.load(open(P.path("timeline.json"), encoding="utf-8")).get("speed") or 1.0
    except Exception:
        pass
json.dump(dict(_quer, palavras=(FRASE or {}).get("palavras") or [], velocidade_fonte=_vf), open(fpj, "w", encoding="utf-8"), ensure_ascii=False)
lavado = False
try:
    lavado = bool(json.load(open(fl, encoding="utf-8")).get("lavado"))
except Exception:
    pass

import hashlib
cadeia = lambda f: f["ffmpeg"].replace("{RAIZ}", RAIZ.replace("\\", "/")) if f.get("ffmpeg") else "null"
nome_arq = lambda cv: "f-" + hashlib.md5(cv.encode("utf-8")).hexdigest()[:10]


def um(cv):
    """Faz a miniatura e os 5 s de UM filtro (cadeia do ffmpeg); devolve (imagem, vídeo) relativos ou None."""
    n = nome_arq(cv)
    destino, vid = os.path.join(OUT, n + ".jpg"), os.path.join(OUT, n + ".mp4")
    pronto = lambda x: os.path.exists(x) and os.path.getmtime(x) >= max(os.path.getmtime(base), os.path.getmtime(quadro))
    if not (pronto(destino) and pronto(vid)):          # já feito (ex.: rodou de novo pra pôr o gancho): reaproveita
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", quadro, "-frames:v", "1", "-vf", cv, "-q:v", "3", destino],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r.returncode or not os.path.exists(destino):
            print(f"⚠️  filtro {cv[:40]}: não consegui aplicar ({r.stderr.strip()[-150:]})", file=sys.stderr)   # nunca na saída: o "[" do ffmpeg quebrava a lista e a pergunta sumia (2026-12-02)
            return None
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", base, "-map", "0:v", "-map", "0:a?", "-c:a", "copy", "-vf", cv, "-c:v", "libx264", "-preset", "ultrafast",
                        "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", vid], capture_output=True, stdin=subprocess.DEVNULL)
    return f"{REL}/{n}.jpg", (f"{REL}/{n}.mp4" if os.path.exists(vid) else None)


vale = lambda f: not (f.get("so_se_lavado") and not lavado)
unicas = sorted({cadeia(f) for lst in LISTAS.values() for f in lst if vale(f)})
with ThreadPoolExecutor(10) as ex:
    feito = dict(zip(unicas, ex.map(um, unicas)))

# padrão NARRADO (produzido, Amanda 2026-11-14): ela não aparece, então o celular mostra imagens trocando no ritmo do
# padrão (motor/previa_narrado.py), com a fala dela por baixo; cada filtro é aplicado nesse vídeo
NARR = {}
for pd in LISTAS:
    _sp = json.load(open(os.path.join(RAIZ, "padroes", pd, "padrao.json"), encoding="utf-8")) if pd else P.S
    if _sp.get("modo") == "narrado":
        try:
            import previa_narrado
            _nb = os.path.join(ESC, f"narrado_{pd or P.p['padrao']}.mp4")
            _mk = os.path.join(ESC, "narrado_amostra.txt")       # feita com as imagens de antes (fotos da aba Mídias): refaz
            _velha = (open(_mk, encoding="utf-8").read().strip() if os.path.exists(_mk) else "") != previa_narrado.AMOSTRA_V
            if _velha or not os.path.exists(_nb) or os.path.getmtime(_nb) < os.path.getmtime(base):
                previa_narrado.fazer(P, pd or P.p["padrao"], base, _nb, (FRASE or {}).get("palavras") or [])
            NARR[pd] = _nb
        except Exception as e:
            print(f"⚠️  prévia do padrão narrado {pd}: {e}", file=sys.stderr)


def um_narrado(cv, nb):
    n = "n-" + hashlib.md5((cv + nb).encode("utf-8")).hexdigest()[:10]
    vid = os.path.join(OUT, n + ".mp4")
    if not (os.path.exists(vid) and os.path.getmtime(vid) >= os.path.getmtime(nb)):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", nb, "-map", "0:v", "-map", "0:a?", "-c:a", "copy", "-vf", cv,
                        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", vid],
                       capture_output=True, stdin=subprocess.DEVNULL)
    return f"{REL}/{n}.mp4" if os.path.exists(vid) else None


perguntas = []
for pd, lst in LISTAS.items():
    opcoes = []
    for f in lst:
        if not vale(f):
            continue
        r = feito.get(cadeia(f))
        # miniatura que não saiu (quadro estragado, disco cheio): o filtro continua na lista, só sem a foto. A pergunta
        # nunca fica vazia e obrigatória (Amanda, 2026-12-02: "não dá opção de nenhum filtro e não deixa avançar")
        op = {"id": f["id"], "texto": f["nome"]}
        if r:
            op["imagem"] = r[0]
            if r[1]:
                op["video"] = r[1]
            if pd in NARR:
                vn = um_narrado(cadeia(f), NARR[pd])
                if vn:
                    op["video"] = vn
        else:
            print(f"⚠️  filtro {f['id']}: sem miniatura (a opção continua, só sem a foto)", file=sys.stderr)
        opcoes.append(op)
    if not opcoes:                       # estilo sem lista de filtros: pelo menos o Original
        opcoes = [{"id": "original", "texto": "Original"}]
    q = {"id": "filtro", "titulo": "Filtro", "explica": "Vale pro vídeo inteiro.", "tipo": "um", "opcoes": opcoes,
         "resposta": "corrigir_lavado" if lavado else None}
    if pd and PADROES:
        q["padrao"] = pd
    perguntas.append(q)
print(json.dumps(perguntas if len(PADROES) > 1 else perguntas[0], ensure_ascii=False, indent=1))
