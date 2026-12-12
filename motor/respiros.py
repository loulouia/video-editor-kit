"""Conferência de pausas e respiros no vídeo JÁ CORTADO (Amanda, 2026-11-11): o corte de pausas do começo (cortes.py, a
partir da transcrição do bruto) erra o tempo das palavras e não ouve as respirações; sobravam pausas e respiros acima do
limite do padrão. Este passo vale pra TODO padrão: mede no aroll.mp4 (a transcrição dele, tempo por palavra) cada espaço
entre palavras e corta o que passar do limite do padrão (padrao.json -> ritmo.pausa_corte_s; 0,3 s se o padrão não
disser), respiração inclusive, deixando um respiro curto e natural (RESPIRO_S) e nunca comendo o fim da palavra (o fim é
estendido enquanto o som ainda é de voz). Mantém as pausas de efeito que o padrão permite (ritmo.pausas_mantidas_max:
as mais longas que vêm antes de uma frase de impacto, legenda com palavra grande).

O que faz, em ordem:
  1. acha os cortes (tempo do vídeo cortado) e converte pro tempo do bruto (timeline.json);
  2. acrescenta em cortes.json ("entre": "respiro …") e roda o cortes.py de novo (A-roll novo);
  3. ajusta TODOS os tempos que dependem do A-roll: transcrição (aroll.words.json), edicao.json (trechos, gancho,
     textos, zooms e efeitos escolhidos, duração), midias.json (tempo de cada lugar), mapa do rosto (cache/rosto.json)
     e o recorte dela (cache/subject.webm, cortado nos mesmos pontos) — as legendas apontam pras palavras, então seguem;
  4. confere: transcreve o A-roll novo e compara as palavras (nenhuma pode sumir) e mede o que sobrou.

Uso: python motor/respiros.py projetos/<slug>            (mostra o que cortaria, não muda nada)
     python motor/respiros.py projetos/<slug> --aplicar  (corta e ajusta tudo)
Depois: montar_layouts/gerar (o storyboard.py ou o preview.py fazem) — o storyboard se atualiza junto com o preview.
"""
import json, os, re, shutil, subprocess, sys, tempfile
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ

P = Projeto(sys.argv[1])
APLICAR = "--aplicar" in sys.argv
_PZ = __import__("config").pausas_do_video(P)  # o do estilo (ritmo), ou a fala natural se ela escolheu não cortar respiros
LIMITE = _PZ["limite"]                         # silêncio/respiro acima disso é cortado (tempo do vídeo final)
MANTER = _PZ["manter"]                         # pausas de efeito que podem ficar
RESPIRO_S = 0.10                               # o que sobra entre as palavras depois do corte
CAUDA_MAX = 0.14                               # quanto o fim da palavra pode se estender além do que a transcrição marca
PY = [sys.executable, "-I"]
AQUI = os.path.dirname(os.path.abspath(__file__))
AROLL = P.path("composicao", "assets", "aroll.mp4")
WJ = P.path("transcricao", "aroll.words.json")


def energia(arq):
    raw = os.path.join(tempfile.mkdtemp(), "a.raw")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", arq, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", raw], check=True)
    a = np.fromfile(raw, np.int16).astype(float)
    n = len(a) // 160
    return 20 * np.log10(np.sqrt((a[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-9) - 90   # dB a cada 10 ms


def achar_cortes(W, db):
    # a mídia que pausa o vídeo (insert, 2026-11-24) é silêncio de propósito: nunca é pausa e não conta no nível da voz
    _tl = json.load(open(P.path("timeline.json"), encoding="utf-8")) if os.path.exists(P.path("timeline.json")) else {}
    INS = [(x["de"], x["ate"]) for x in _tl.get("insertos") or []]
    _ok = np.ones(len(db), bool)
    for a_, b_ in INS:
        _ok[int(a_ * 100):int(b_ * 100) + 1] = False
    voz = np.percentile(db[_ok] if _ok.any() else db, 50) - 14   # abaixo disso não é mais a voz cheia (fim de palavra decaindo)
    if not os.path.exists(P.path("edicao.json")):   # sem plano ainda: o esqueleto vazio que o respiros precisa (2026-11-29)
        json.dump({"duracao": _tl.get("duration", 0), "trechos": [], "legendas": [], "palavras_chave": [], "texto_atras": []},
                  open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    E = P.edicao() or {}
    fortes = set()
    for txt, i, j, *_ in E.get("legendas", []):
        if "|2" in txt:
            fortes.add(i)                            # frase de impacto começa nesta palavra
    cand = []
    for k in range(len(W) - 1):
        e, s = W[k]["e"], W[k + 1]["s"]
        if s - e < LIMITE:
            continue
        # o fim real da palavra: enquanto o som segue no nível da voz, ainda é a palavra (até CAUDA_MAX)
        x = int(e * 100)
        lim = int((e + CAUDA_MAX) * 100)
        while x < lim and x < len(db) and db[x] > voz:
            x += 1
        fim_palavra = max(e, x / 100)
        a, b = fim_palavra + RESPIRO_S / 2, s - RESPIRO_S / 2
        if b - a >= 0.06:
            cand.append({"k": k, "de": round(a, 3), "ate": round(b, 3), "pausa": round(s - e, 2),
                         "antes": W[k]["w"], "depois": W[k + 1]["w"], "efeito": (k + 1) in fortes})
    # pelo SOM (Amanda, 2026-11-12): a transcrição gruda a respiração na palavra vizinha ("e" marcado com 0,8 s, sendo
    # 0,1 s de palavra e 0,7 s de respiro) e o espaço entre as palavras fica curto — o corte acima nem via. Aqui: todo
    # trecho com o som abaixo do nível da voz por mais que o limite, que encosta numa fronteira entre palavras, é pausa
    # ou respiro (respiração fica bem abaixo da voz cheia); a conferência no fim garante que nenhuma palavra sumiu
    import regras
    for ra, rb in regras.pausas_pelo_som(db, W, LIMITE, voz):
        a, b = ra + RESPIRO_S / 2, rb - RESPIRO_S / 2
        if any(c["de"] < b and c["ate"] > a for c in cand):          # já achado pelo espaço entre palavras: junta
            for c in cand:
                if c["de"] < b and c["ate"] > a:
                    c["de"], c["ate"] = round(min(c["de"], a), 3), round(max(c["ate"], b), 3)
            continue
        k = max([n for n, w in enumerate(W) if w["s"] <= ra] or [0])
        cand.append({"k": k, "de": round(a, 3), "ate": round(b, 3), "pausa": round(rb - ra, 2), "antes": W[k]["w"],
                     "depois": W[min(k + 1, len(W) - 1)]["w"], "efeito": (k + 1) in fortes, "som": True})
    # nenhum corte leva voz: palavra que a transcrição não viu, ou marcou com duração zero, fica (2026-11-24, o "É")
    cand = regras.sem_cortar_voz(cand, db, voz, RESPIRO_S)
    cand = [c for c in cand if not any(c["de"] < b_ and c["ate"] > a_ for a_, b_ in INS)]     # o insert nunca é pausa
    # a fala devolvida a uma palavra e as pausas que ela quis manter nunca são cortadas de novo (2026-12-09)
    cand = regras.fora_dos_protegidos(cand, regras.protegidos_no_video((P.p.get("cortes_config") or {}).get("manter"), _tl),
                                      RESPIRO_S / 2)
    cand.sort(key=lambda c: c["de"])
    # pausas de efeito que o padrão deixa ficar: as mais longas antes de frase de impacto
    ef = sorted([c for c in cand if c["efeito"]], key=lambda c: -c["pausa"])[:MANTER]
    return [c for c in cand if c not in ef], ef


def para_bruto(t, tl):
    """tempo do vídeo cortado -> tempo do bruto (inverso do to_final do cortes.py)."""
    acc = 0.0
    for a, b in tl["keep"]:
        d = (b - a) / tl["speed"]
        if t <= acc + d:
            return a + (t - acc) * tl["speed"]
        acc += d
    return tl["keep"][-1][1]


def remapear(t, tirados):
    """tempo no A-roll antigo -> tempo no A-roll novo (os trechos tirados somem; dentro de um, vai pro começo dele)."""
    menos = 0.0
    for a, b in tirados:
        if t >= b:
            menos += b - a
        elif t > a:
            return round(a - menos, 3)
    return round(t - menos, 3)


W = json.load(open(WJ, encoding="utf-8"))
# padrão com sincronia pelo tom (basico): o sincronizar.py atrasa o início de cada palavra até a voz começar e guarda o
# tempo da transcrição em "s0". Os espaços entre palavras são medidos com o tempo da transcrição (senão cada atraso vira
# uma "pausa" que não existe: no C0286, 6 falsas); ao cortar, volta pro "s0" e roda o sincronizar.py de novo no fim.
SINCRONIZADO = any("s0" in w for w in W)
for w in W:
    if "s0" in w:
        w["s"] = w.pop("s0")
db = energia(AROLL)
cortar, efeito = achar_cortes(W, db)
total = sum(c["ate"] - c["de"] for c in cortar)
print(f"limite do padrão: {LIMITE} s · pausas de efeito mantidas: {len(efeito)} de até {MANTER}")
for c in cortar:
    print(f"  {c['de']:7.2f} – {c['ate']:7.2f}  (pausa {c['pausa']:.2f} s)  …{c['antes']} · {c['depois']}…")
for c in efeito:
    print(f"  mantida (efeito): {c['de']:.2f}  …{c['antes']} · {c['depois']}…")
print(f"{len(cortar)} cortes, {total:.1f} s a menos")
if APLICAR and not cortar and os.path.exists(P.path("composicao", "assets", "aroll.rascunho")):
    # nada a cortar, mas o vídeo cortado ainda é o rascunho do 1º corte (cortes.py --rascunho): faz o de verdade
    bruto = os.path.join(RAIZ, "brutos", P.p.get("bruto", ""))
    r = subprocess.run(PY + [os.path.join(AQUI, "cortes.py"), P.dir, bruto, "--manter-mapas"], capture_output=True, text=True)
    if r.returncode:
        sys.exit("cortes.py falhou:\n" + (r.stderr or r.stdout)[-800:])
    __import__("painel").fundo_terminou(P.dir)     # vídeo cortado pronto: o aviso das Escolhas sai se os títulos já chegaram
    sys.exit(0)
if APLICAR and not cortar:
    __import__("painel").fundo_terminou(P.dir)
if not APLICAR or not cortar:
    sys.exit(0)

# ---------- 1-2. cortes no bruto + A-roll novo ----------
tl = json.load(open(P.path("timeline.json"), encoding="utf-8"))
CJ0 = json.load(open(P.path("cortes.json"), encoding="utf-8"))
shutil.copy(P.path("cortes.json"), P.path("cortes.antes-respiros.json"))
# o vídeo cortado e a linha do tempo de antes ficam guardados até o fim: se um corte comer palavra, o corte é refeito
# sem ele a partir deles (vale também sem a gravação original, que corta do vídeo cortado de agora)
GUARDA = {AROLL: AROLL + ".antes-respiros.mp4", P.path("timeline.json"): P.path("timeline.antes-respiros.json")}
for _f, _g in GUARDA.items():
    if os.path.exists(_g):
        os.remove(_g)
    try:
        os.link(_f, _g)          # o mesmo arquivo, sem copiar (o cortes.py grava um vídeo novo, este continua o de antes)
    except OSError:
        shutil.copy2(_f, _g)
bruto = os.path.join(RAIZ, "brutos", P.p.get("bruto", ""))
antes_dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", AROLL],
                                 capture_output=True, text=True).stdout)


def voltar_guardados():
    for f, g in GUARDA.items():
        if os.path.exists(g):
            if os.path.exists(f):
                os.remove(f)
            try:
                os.link(g, f)
            except OSError:
                shutil.copy2(g, f)


def cortar_com(lista):
    cj = [dict(c) for c in CJ0] + [{"de": round(para_bruto(c["de"], tl), 3), "ate": round(para_bruto(c["ate"], tl), 3),
                                    "entre": f"respiro {c['pausa']:.2f}s (conferência no vídeo cortado)"} for c in lista]
    json.dump(sorted(cj, key=lambda c: c["de"]), open(P.path("cortes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = subprocess.run(PY + [os.path.join(AQUI, "cortes.py"), P.dir, bruto, "--manter-mapas"], capture_output=True, text=True)
    if r.returncode:
        shutil.copy(P.path("cortes.antes-respiros.json"), P.path("cortes.json"))
        voltar_guardados()
        sys.exit("cortes.py falhou — cortes.json voltou ao de antes:\n" + (r.stderr or r.stdout)[-800:])


def mapa_rapido():
    """vídeo novo, ainda sem mapa do rosto: o mesmo mapa rápido que o storyboard faria no começo (rosto.py --rapido, ~1
    min) sai junto com a transcrição da conferência (2026-11-22, "OTIMIZAR TUDO, sem perder qualidade")."""
    if P.S.get("modo") != "narrado" and not os.path.exists(P.path("cache/rosto.json")) and not os.path.exists(P.path("cache/rosto_rapido.json")):
        os.makedirs(P.path("cache"), exist_ok=True)
        return subprocess.Popen(PY + [os.path.join(AQUI, "rosto.py"), AROLL, "--rapido", P.path("cache/rosto_rapido.json")],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return None


cortar_com(cortar)
_rosto = mapa_rapido()

# ---------- 2b. conferência: nenhuma palavra pode sumir — ANTES de mexer em qualquer tempo (2026-12-09) ----------
# o corte que comeu uma palavra sai e o trecho fica protegido (nenhum corte de pausa volta ali); antes só avisava, e o
# Claude devolvia a palavra à mão, vídeo após vídeo
import regras
cw = P.path("transcricao", "conferencia_respiros.words.json")
if os.path.exists(cw):
    os.remove(cw)            # nunca comparar com a conferência da vez anterior
subprocess.run(PY + [os.path.join(AQUI, "transcrever.py"), P.dir, AROLL, "conferencia_respiros"], capture_output=True, text=True)
culpados, faltam = (regras.palavras_comidas(W, [w["w"] for w in json.load(open(cw, encoding="utf-8"))], cortar)
                    if os.path.exists(cw) else ([], []))
if culpados:
    if _rosto is not None:
        _rosto.kill(); _rosto.wait(); _rosto = None
        if os.path.exists(P.path("cache/rosto_rapido.json")):
            os.remove(P.path("cache/rosto_rapido.json"))
    __import__("cortar_video").proteger_trechos(P, [(para_bruto(c["de"], tl), para_bruto(c["ate"], tl)) for c in culpados],
                                                "palavra que o corte de respiro comia")
    cortar = [c for c in cortar if c not in culpados]
    print(f"conferência: {len(culpados)} corte(s) comiam palavra e não foram feitos (o trecho fica protegido)")
    voltar_guardados()
    cortar_com(cortar)
    _rosto = mapa_rapido()
for _g in GUARDA.values():
    if os.path.exists(_g):
        os.remove(_g)
# o respiro sai da GRAVAÇÃO: num pedaço que o Duplicar repetiu, ele sai de todas as vezes que o pedaço toca, e a conta de
# tempo anda em cada uma (2026-12-10, IMG_1252)
_CV = __import__("cortar_video")
tirados = _CV.juntar([v for c in cortar for v in _CV.vezes_do_trecho(tl, para_bruto(c["de"], tl), para_bruto(c["ate"], tl))]
                     or [(c["de"], c["ate"]) for c in cortar])
m = lambda t: remapear(t, tirados)

# ---------- 3. todos os tempos que dependem do A-roll ----------
shutil.copy(WJ, WJ.replace(".json", ".antes-respiros.json"))
for w in W:
    w["s"], w["e"] = m(w["s"]), m(w["e"])
json.dump(W, open(WJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

E = P.edicao()
shutil.copy(P.path("edicao.json"), P.path("edicao.antes-respiros.json"))
for t in E.get("trechos", []):
    t["de"], t["ate"] = m(t["de"]), m(t["ate"])
for chave in ("titulo",):     # o título do começo, o mesmo em todo estilo (config.plano_unico)
    if E.get(chave):
        E[chave]["de"], E[chave]["ate"] = m(E[chave]["de"]), m(E[chave]["ate"])
import cortar_video as _CV    # efeitos_forcados {"tirar", "por"} e legendas_tempo também andam (2026-11-24)
# a lista única do cortar_video (2026-12-03: a lista escrita à mão aqui esquecia campos e a ponta presa do Dividir)
for lista in tuple(_CV.CAMPOS_INTEIROS) + ("legendas_tempo",):
    for x in [y for l_ in _CV._listas(E.get(lista)) for y in l_]:
        if isinstance(x, dict):
            for c in ("de", "ate") + _CV.CHAVES_PONTO:
                if isinstance(x.get(c), (int, float)):
                    x[c] = m(x[c])
for _u in (E.get("unioes") or {}).values():   # momentos unidos na aba Mídias: o tempo da união e o de cada trecho guardado
    for x in [_u] + list(_u.get("antes") or []):
        for c in ("de", "ate"):
            if isinstance(x, dict) and x.get(c) is not None:
                x[c] = m(x[c])
if isinstance(E.get("final_preto"), dict):
    for c in ("de", "ate"):
        if c in E["final_preto"]:
            E["final_preto"][c] = m(E["final_preto"][c])
novo_dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", AROLL],
                                capture_output=True, text=True).stdout)
E["duracao"] = round(novo_dur, 3)
E["trechos"] = [t for t in E["trechos"] if t["ate"] - t["de"] > 0.02]
if E["trechos"]:
    E["trechos"][-1]["ate"] = E["duracao"]
json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if os.path.exists(P.path("midias.json")):
    D = json.load(open(P.path("midias.json"), encoding="utf-8")); _D0 = __import__("copy").deepcopy(D)
    for L in D.get("lugares", []):
        for c in ("de", "ate", "parte_de", "parte_ate", "de0", "ate0"):   # de0/ate0: o tempo de cada um dos momentos unidos
            if L.get(c) is not None:                                       # (2026-11-23: sem eles, o aplicar_midias separava e
                L[c] = m(L[c])                                             # unia de novo com o tempo de antes e abria buracos)
    if D.get("duracao"):
        D["duracao"] = E["duracao"]
    __import__("midias_arquivo").salvar_juntando(P.path("midias.json"), _D0, D)

for nome in ("cache/rosto.json", "cache/rosto_rapido.json"):
    if os.path.exists(P.path(nome)):
        R = json.load(open(P.path(nome), encoding="utf-8"))
        R["rostos"] = [[m(f[0])] + list(f[1:]) for f in R.get("rostos", [])
                       if not any(a < f[0] < b for a, b in tirados)]
        json.dump(R, open(P.path(nome), "w", encoding="utf-8"))

SUB = P.path("cache", "subject.webm")
if os.path.exists(SUB) and tirados:   # o recorte dela: mesmos pontos de corte (sem refazer o recorte inteiro)
    expr = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in tirados)
    tmp = SUB + ".novo.webm"
    rr = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-c:v", "libvpx-vp9", "-i", SUB,
                         "-vf", f"select='not({expr})',setpts=N/FRAME_RATE/TB", "-an",
                         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "28", "-row-mt", "1", tmp],
                        capture_output=True, text=True)
    if rr.returncode == 0 and os.path.exists(tmp):
        shutil.move(SUB, SUB.replace(".webm", ".antes-respiros.webm"))
        shutil.move(tmp, SUB)
    else:
        print("⚠️ recorte não foi cortado — refazer o recorte (remove-background) antes da tela verde:", rr.stderr[-300:])

# ---------- 4. o mapa rápido do rosto e o que a conferência achou ----------
if _rosto is not None and _rosto.wait() != 0 and os.path.exists(P.path("cache/rosto_rapido.json")):
    os.remove(P.path("cache/rosto_rapido.json"))      # saiu pela metade: o storyboard faz de novo
if os.path.exists(cw):
    print(f"conferência: {len(W)} palavras antes; diferenças na transcrição: {len(faltam)} (só a grafia não conta)")
    for f in faltam[:15]:
        print("  ⚠️ conferir:", f)
print(f"A-roll: {antes_dur:.2f} s -> {novo_dur:.2f} s ({antes_dur - novo_dur:.1f} s de pausas e respiros a menos)")
if SINCRONIZADO:          # a sincronia pelo tom é refeita no vídeo novo (sempre depois do respiros)
    r_ = subprocess.run(PY + [os.path.join(AQUI, "sincronizar.py"), P.dir], capture_output=True, text=True)
    print((r_.stdout.strip().splitlines() or ["sincronia refeita"])[-1])
__import__("painel").fundo_terminou(P.dir)     # vídeo cortado pronto: o aviso das Escolhas sai se os títulos já chegaram
