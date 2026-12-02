"""Acerta o começo de cada palavra (transcricao/aroll.words.json) pela voz real do A-roll.

O Whisper marca o começo das palavras ADIANTADO (medido no IMG_4802: 56 de 286 palavras entravam antes da voz,
até 0,45 s). Na legenda palavra por palavra isso aparece: a palavra surge antes de ser falada.
Usa o detector de fala (motor/voz_tom.py: decide pelo tom; respiro e ruído não contam como fala):
1. Palavra cujo começo cai perto de um início de voz (silêncio/respiro → fala, entre -0,2 e +0,45 s) → começa
   exatamente nesse início.
2. Senão (fala corrida): atrasa pela mediana do erro medido nas palavras do caso 1 (entre 0 e 0,2 s).
3. Regra final: a palavra NUNCA começa num trecho sem voz — se cair em silêncio/respiro, espera a voz voltar.
O atraso estimado não passa do fim da palavra; nunca volta antes da anterior. Idempotente: guarda o tempo do Whisper em "s0".

Uso: python motor/sincronizar.py projetos/<video>     (depois de transcrever o A-roll, antes de legendas.py)
"""
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto
from voz_tom import fala_ativa, PASSO

P = Projeto(sys.argv[1])
if (P.S.get("cortes") or {}).get("detector") != "tom":
    sys.exit(f"o padrão {P.p['padrao']} não usa o detector de tom (padrao.json -> cortes.detector); este passo é só do basico")
arq = P.path("transcricao/aroll.words.json")
W = json.load(open(arq, encoding="utf-8"))
for w in W:
    w.setdefault("s0", w["s"])

t, ativo, e, piso = fala_ativa(os.path.join(P.assets, "aroll.mp4"), P.S.get("cortes", {}))
n = len(ativo)
idx = lambda x: min(n - 1, max(0, int(round(x / PASSO))))
inicios = [k for k in range(1, n) if ativo[k] and not ativo[k - 1]]       # silêncio/respiro → voz
inicios_t = np.array([t[k] for k in inicios]) if inicios else np.array([])


def inicio_perto(s0, teto=None):
    """teto: o começo da palavra seguinte (menos 0,05 s): um início de voz depois dele é o DELA, nunca desta
    (Amanda, 2026-12-01, "a legenda está atrasada": o "deu" pegava o início do "tudo" e entrava 0,24 s depois)."""
    if not len(inicios_t):
        return None
    perto = inicios_t[(inicios_t >= s0 - 0.2) & (inicios_t <= min(s0 + 0.45, teto if teto is not None else 1e9))]
    return float(perto[np.argmin(np.abs(perto - (s0 + 0.1)))]) if len(perto) else None


def proxima_voz(x):
    k = idx(x)
    while k < n and not ativo[k]:
        k += 1
    return float(t[min(k, n - 1)])


achados = {k: inicio_perto(w["s0"], W[k + 1]["s0"] - 0.05 if k + 1 < len(W) else None) for k, w in enumerate(W)}
dif = [v - W[k]["s0"] for k, v in achados.items() if v is not None]
atraso = float(min(0.2, max(0.0, np.median(dif)))) if dif else 0.0

ant, movidas = 0.0, 0
ESCADA = 0.06    # intervalo mínimo entre o começo de duas palavras seguidas
for k, w in enumerate(W):
    s = achados[k] if achados[k] is not None else w["s0"] + atraso
    s = min(s, max(w["s0"], w["e"] - 0.05))     # o atraso estimado não passa do fim da palavra
    s = max(s, ant + (ESCADA if k else 0))       # palavras empurradas pro mesmo ponto entram uma depois da outra
    if not ativo[idx(s)]:                       # regra mais forte: nunca em silêncio/respiro
        base = max(w["s0"], ant + (ESCADA if k else 0))
        voz_antes = [j for j in range(idx(base), idx(s)) if ativo[j]]
        # a voz da palavra já tinha começado (o atraso a jogou no silêncio depois dela): volta pro começo dessa voz;
        # senão (o Whisper adiantou pro silêncio antes da palavra), espera a voz
        s = float(t[voz_antes[0]]) if voz_antes else proxima_voz(s)
    s = max(s, ant + (ESCADA if k else 0))
    movidas += abs(s - w["s0"]) > 0.02
    w["s"] = round(s, 3)
    ant = w["s"]
json.dump(W, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{sum(v is not None for v in achados.values())} palavras alinhadas no início da voz; as da fala corrida "
      f"atrasadas {atraso*1000:.0f} ms; {movidas} palavras mudaram (erro do Whisper: mediana "
      f"{np.median(dif)*1000 if dif else 0:+.0f} ms)")
