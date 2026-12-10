"""Efeitos sonoros de um vídeo (padrão com layouts). Vale pra todo padrão que tenha padrao.json -> audio -> efeitos_sonoros.

Só entram com "Efeitos sonoros" = Sim na aba Escolhas (edicao.json -> "efeitos_sonoros": true).
Os gatilhos, o som de cada um, o volume e os limites vêm do padrão (nenhum valor fixo aqui):
  final_preto · zoom_forte · flash_branco · trecho_com_som (trecho do plano com "som": "<uso>") · numero_grande
  (palavra grande |2 da legenda com número) · celular (layouts do gatilho) · entrada_midia (depois de ≥ N s só ela
  falando) · tema (palavras da fala).
Limites: intervalo_min_s entre dois sons e max_por_minuto; vence quem tem prioridade menor (1 = mais importante).
O pico de cada som cai no momento do gatilho (o som começa antes); "max_s" corta sons longos com fade.
Escolhas dela no storyboard (edicao.json -> "efeitos_forcados": {"tirar": [{"de", "ate"}], "por": [{"t", "som"}]}):
tirar = nenhum som automático naquele cartão; por = aquele som naquele momento, mesmo passando dos limites.
Som = arquivo de _audio/efeitos que começa com o uso (whoosh-1-…, whoosh-2-…): as variações se alternam.

Uso (pelo montar_layouts.py): planejar(E, S, trechos_finais, palavras) -> [{"t", "som", "arquivo", "inicio", "db",
"max_s", "origem"}]; também grava cache/efeitos.json (o storyboard mostra os sons de cada cartão).
"""
import json, os, re, subprocess, unicodedata

import numpy as np

from config import RAIZ

_pico_cache = {}


def pico(arq):
    """segundo em que o som chega no pico (pra alinhar o pico com o momento do gatilho)."""
    if arq not in _pico_cache:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", arq, "-ac", "1", "-ar", "8000", "-f", "f32le", "-"],
                             capture_output=True, stdin=subprocess.DEVNULL).stdout
        x = np.frombuffer(raw, np.float32)
        if len(x) < 80:
            _pico_cache[arq] = 0.0
        else:
            n = len(x) // 80
            e = np.sqrt((x[:n * 80].reshape(n, 80) ** 2).mean(1))
            _pico_cache[arq] = float(e.argmax() * 0.01)
    return _pico_cache[arq]


def arquivos(biblioteca):
    pasta = os.path.join(RAIZ, biblioteca)
    out = {}
    for f in sorted(os.listdir(pasta)) if os.path.isdir(pasta) else []:
        if f.lower().endswith((".wav", ".mp3", ".m4a", ".aac", ".aif", ".aiff")):
            out.setdefault(f.split("-")[0].lower(), []).append(os.path.join(pasta, f))
    return out


def _sem_acento(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def candidatos(E, S, trechos, palavras):
    ES = S.get("audio", {}).get("efeitos_sonoros") or {}
    out = []
    BASES = {"B1", "B2", "B3", "B4"}
    # os níveis do zoom são os do editor, iguais em todo estilo (config.ZOOM_REGRAS): "zoom forte" = o forte, nunca o médio
    niv = __import__("config").ZOOM_REGRAS["enquadramentos"]
    for g in ES.get("gatilhos", []):
        q = g["quando"]
        add = lambda t, som=None, o=q: out.append(dict(g, t=round(t, 3), som=som or g.get("som"), origem=o))
        if q == "final_preto" and E.get("final_preto"):
            add(E["final_preto"]["de"])
        elif q == "zoom_forte":
            ant = None
            for t in trechos:
                forte = t["layout"] == "B3" or (t["layout"] == "B1" and (t.get("zoom") or 1.0) >= niv[-1] - 0.01)
                if forte and not ant:
                    add(t["de"])
                ant = forte
        elif q == "flash_branco":
            for s in E.get("flash_branco", []):
                add(s)
        elif q == "trecho_com_som":
            for t in E.get("trechos", []):
                if t.get("som"):
                    add(t["de"], t["som"])
        elif q == "numero_grande":
            for txt, i, j, *_ in E.get("legendas", []):
                k = i
                for tok in txt.replace(" / ", " ").split():
                    w = tok.lstrip("<")
                    # o número é da palavra, nunca o "2" da marca de destaque (Amanda, 2026-11-26: "os efeitos sonoros ficam
                    # voltando"): antes toda palavra grande contava como número e o pop voltava noutra palavra a cada versão
                    if "|2" in w and re.search(r"\d", w.split("|")[0]) and k < len(palavras):
                        add(palavras[k]["s"])
                    k += w.split("|")[0].count("_") + 1
        elif q == "celular":
            for t in trechos:
                if t["layout"] in g.get("layouts", []):
                    add(t["de"])
        elif q == "entrada_midia":
            base = 0.0
            for t in trechos:
                if t["layout"] in BASES:
                    base += t["ate"] - t["de"]
                    continue
                if base >= g.get("so_depois_de_base_s", 4.0) and t["layout"] not in sum((x.get("layouts", []) for x in ES.get("gatilhos", []) if x["quando"] == "celular"), []):
                    add(t["de"])
                base = 0.0
        elif q == "tema":
            frases = [_sem_acento(p) for p in g.get("palavras", [])]
            ws = [_sem_acento(re.sub(r"[^\w$]", "", w["w"])) for w in palavras]
            for k in range(len(ws)):
                for f in frases:
                    partes = f.split()
                    if ws[k:k + len(partes)] == partes:
                        add(palavras[k]["s"])
    return out


def planejar(E, S, trechos, palavras, P=None):
    ES = S.get("audio", {}).get("efeitos_sonoros") or {}
    if not ES or not E.get("efeitos_sonoros"):
        return []
    sons = arquivos(ES.get("biblioteca", "_audio/efeitos"))
    FZ = E.get("efeitos_forcados") or {}
    tirar = FZ.get("tirar", [])
    cands = [c for c in candidatos(E, S, trechos, palavras)
             if not any(x["de"] - 0.01 <= c["t"] < x["ate"] - 0.01 for x in tirar)]
    cands.sort(key=lambda c: (c.get("prioridade", 9), c["t"]))
    gap, porm = ES.get("intervalo_min_s", 5.0), ES.get("max_por_minuto", 8)
    aceitos = []
    # som que ELA tirou (ponto pequeno) guarda o lugar dele como "aqui não tem som" (Amanda, 2026-11-26: "de novo está
    # incluindo efeitos sonoros novos mesmo depois de eu ter apagado todos!"): antes, tirar um som abria o espaço e o
    # candidato vizinho, barrado pelo intervalo mínimo, entrava no lugar
    bloq = [(x["de"] + x["ate"]) / 2 for x in tirar if x["ate"] - x["de"] < 0.5]
    for c in cands:
        if c["som"] not in sons:
            continue
        if any(abs(c["t"] - a["t"]) < gap for a in aceitos) or any(abs(c["t"] - b) < gap for b in bloq):
            continue
        if sum(1 for a in aceitos if abs(a["t"] - c["t"]) < 30) >= porm:
            continue
        aceitos.append(c)
    gt = {g.get("som"): g for g in ES.get("gatilhos", []) if g.get("som")}
    for x in FZ.get("por", []):      # escolha dela: sempre entra
        if x["som"] in sons:
            aceitos.append(dict(gt.get(x["som"], {}), t=x["t"], som=x["som"], origem="escolha dela",
                                abaixo_da_voz_db=gt.get(x["som"], {}).get("abaixo_da_voz_db", 10)))
    aceitos.sort(key=lambda c: c["t"])
    uso = {}
    final = []
    for c in aceitos:
        lista = sons[c["som"]]
        arq = lista[uso.get(c["som"], 0) % len(lista)]
        uso[c["som"]] = uso.get(c["som"], 0) + 1
        ini = c["t"] - pico(arq)          # o som começa antes, pro pico cair no momento
        pula = max(0.0, -ini)             # gatilho logo no começo do vídeo: corta o começo do som
        final.append({"t": round(c["t"], 3), "som": c["som"], "arquivo": os.path.relpath(arq, RAIZ),
                      "inicio": round(max(0.0, ini), 3), "pula": round(pula, 3),
                      "db": c.get("abaixo_da_voz_db", 10), "max_s": c.get("max_s"), "origem": c["origem"]})
    if P is not None:
        json.dump(final, open(P.path("cache/efeitos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return final
