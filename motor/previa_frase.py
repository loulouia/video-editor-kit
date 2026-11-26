"""A frase de exemplo da prévia do celular na aba Escolhas (Amanda, 2026-11-13: "a ideia é conseguir ver como a legenda
do padrão se comportará para poder escolher").

Escolhe um trecho da fala dela (8 palavras ou mais, ~5 s), igual pra todos os padrões, e o filtros.py corta o vídeo do
celular EXATAMENTE nesse momento (com o som): a legenda de cada padrão aparece em cima da boca dela, no tempo da fala.
A 3ª palavra é a palavra forte (destaque do basico, palavra grande das palavras-chave e da legenda composta).
O resultado fica em escolhas/previa.json e o servidor manda pra página (video.html -> amostraPV).
"""
import re

ANTES = 0.5          # o vídeo começa meio segundo antes da 1ª palavra (video.html -> PV_INI)
ATE = 5.1            # a frase vai até ~5 s de fala (video.html -> PV_ATE - PV_INI)
SEG = 10             # duração do vídeo do celular (filtros.py -> SEG_PREVIA)

_limpa = lambda w: re.sub(r"[.,!?;:…“”\"]", "", w)


def escolher(palavras, evitar=""):
    """palavras: [(tempo, palavra)] na ordem da fala. evitar: texto dos títulos (a legenda não repete o título).
    Devolve {"inicio": s, "palavras": [[tempo desde o início do vídeo, palavra], ...]} ou None."""
    ps = [(t, w.replace("“", "").replace("”", "").replace('"', "")) for t, w in palavras if re.search(r"[^\W\d_]", w)]
    if len(ps) < 8:
        return None
    ws = [w for _, w in ps]
    evitar = (evitar or "").lower()
    melhor, k0 = -1e9, 0
    for k in range(len(ws) - 7):
        j = ws[k:k + 8]
        if ps[k + 7][0] - ps[k][0] > ATE + 1.5:       # pausa longa no meio: não serve
            continue
        d = len(_limpa(j[2]))
        n = (50 if len({_limpa(w).lower() for w in j}) == 8 else 0) + (30 if 6 <= d <= 10 else 0) \
            + (20 if k == 0 or re.search(r"[.!?]$", ws[k - 1]) else 0) \
            + (20 if re.search(r"[.!?]$", j[7]) else 8 if j[7].endswith(",") else 0) \
            - (15 if re.search(r"[.,!?;:]$", j[1]) or re.search(r"[.,!?;:]$", j[2]) else 0) \
            - abs(k / len(ws) - .35) * 10 \
            - 25 * sum(1 for w in j if len(_limpa(w)) > 3 and _limpa(w).lower() in evitar)
        if n > melhor:
            melhor, k0 = n, k
    t0 = ps[k0][0]
    n = 8
    while k0 + n < len(ps) and ps[k0 + n][0] - t0 <= ATE:
        n += 1
    inicio = max(0.0, t0 - ANTES)
    return {"inicio": round(inicio, 3), "palavras": [[round(t - inicio, 3), w] for t, w in ps[k0:k0 + n]]}


def ainda_vale(palavras, ja, evitar=""):
    """a frase que o celular já mostra continua (2026-11-21: um título novo mudava a frase e os vídeos de todos os
    filtros eram cortados de novo): vale se as mesmas palavras ainda estão no mesmo tempo da fala e nenhuma palavra
    longa dela está nos títulos. Devolve a frase guardada (no formato do escolher) ou None."""
    vel = [w for _, w in (ja or {}).get("palavras") or []]
    if len(vel) < 8 or (ja or {}).get("inicio") is None:
        return None
    ini = ja["inicio"]
    ps = [(t, w.replace("“", "").replace("”", "").replace('"', "")) for t, w in palavras if re.search(r"[^\W\d_]", w)]
    k = next((i for i, (t, _) in enumerate(ps) if abs(t - (ini + ja["palavras"][0][0])) < 0.05), None)
    if k is None or [w for _, w in ps[k:k + len(vel)]] != vel:
        return None
    ev = (evitar or "").lower()
    if any(len(_limpa(w)) > 3 and _limpa(w).lower() in ev for w in vel[:8]):
        return None
    return {"inicio": ini, "palavras": [list(x) for x in ja["palavras"]]}
