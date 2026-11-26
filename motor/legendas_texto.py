"""DIVISÃO DA LEGENDA EM BLOCOS (estilos de cartão: Amanda 2, Shelby Sapp…) — porta única (Amanda, 2026-11-19: "NÃO PODE
TER NENHUMA DIFERENÇA. O que o usuário vê deve ser o que ele recebe!").

Usada pelo motor/legendas.py (o vídeo) e pelo servidor (o celular da aba Escolhas recebe os blocos prontos). Antes o
celular tinha uma cópia própria em JavaScript, que se desviou: outro máximo de palavras, sem o corte na vírgula, a 1ª
letra sempre minúscula e a vírgula do fim ficando.

dividir(W, L) -> [[texto, índice_da_1ª_palavra, índice_da_última], ...]  (W = [{"w": palavra, ...}], L = padrao["legenda"])
"""

LIGACAO = {"pra", "para", "de", "do", "da", "dos", "das", "que", "e", "o", "a", "os", "as", "um", "uma",
           "no", "na", "nos", "nas", "com", "em", "por", "se", "eu", "voce", "the", "a", "to", "of", "and", "in"}


def fmt(ws, L):
    t = " ".join(w["w"] for w in ws).strip()
    if L.get("minusculas"):
        return t.lower()
    return t.upper() if L.get("maiusculas", True) else t[:1].lower() + t[1:] if t[:2] != t[:2].upper() else t


def dividir(W, L, a=0, b=None):
    b = len(W) - 1 if b is None else b
    MAXC = L.get("caracteres_por_linha", 30) * L.get("linhas_max", 2)
    PMAX = L.get("palavras_max", 99)
    ALVO = int(MAXC * 0.88)
    f = lambda ws: fmt(ws, L)
    caps, cur = [], []
    for i in range(a, b + 1):
        w = W[i]
        if cur and (len(f(cur + [w])) > ALVO or len(cur) + 1 > PMAX):
            cut = len(cur)
            while cut > 2 and cur[cut - 1]["w"].lower().strip(",.") in LIGACAO:
                cut -= 1
            if cut == len(cur) and cut > 2 and cur[-2]["w"][-1] in ",;:" and cur[-1]["w"][-1] not in ".?!,":
                cut -= 1
            caps.append(cur[:cut]); cur = cur[cut:]
        cur.append(w)
        end = w["w"][-1]
        if end in ".?!" and len(f(cur)) >= 12:
            caps.append(cur); cur = []
        elif end in ",;:" and len(f(cur)) >= ALVO * 0.6:
            caps.append(cur); cur = []
    if cur:
        caps.append(cur)
    k = 1
    while k < len(caps):
        if len(f(caps[k])) < 12 and len(f(caps[k - 1] + caps[k])) <= MAXC and len(caps[k - 1] + caps[k]) <= PMAX:
            caps[k - 1] = caps[k - 1] + caps.pop(k)
        else:
            k += 1
    idx = {id(w): k for k, w in enumerate(W)}
    return [[f(c).rstrip(","), idx[id(c[0])], idx[id(c[-1])]] for c in caps]
