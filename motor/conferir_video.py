"""Conferência automática do vídeo antes de chegar na pessoa (Amanda, 2026-11-12: "pra você não achar erro que a
máquina podia achar" — os 22 comentários do C0290 eram todos de regras que já existiam). Vale pra todo padrão.

Confere na montagem pronta (composicao/index.html + cache/layouts.json), com as regras do editor e do padrão:
  - respiro ou pausa acima do limite do padrão (pelo som e pelos espaços entre palavras — motor/respiros.py);
  - bloco simples da legenda com mais palavras que legenda.palavras_max;
  - legenda fora da área segura (laterais, topo, ou abaixo da margem de baixo menos a folga — config.AREA_SEGURA);
  - legenda por cima de uma imagem à frente (caixas que o montar_layouts.py mediu) ou do rosto;
  - avisos que o montar_layouts.py deixou (imagem cobrindo rosto, falta de mídia, falta de espaço).
Com --corrigir: o que tem conserto automático é consertado antes (respiros → respiros.py --aplicar + montar + gerar).

Resultado em cache/conferencia.json ({"quando", "problemas": [{"t", "tipo", "texto"}]}). O `painel.py <pj> pronto`
recusa liberar a etapa com problema aberto: o Claude resolve cada um (ou, se não tem como, explica à pessoa e libera
com `pronto --mesmo-assim`). Chamado sozinho pelo storyboard.py e pelo preview.py.

Uso: python motor/conferir_video.py projetos/<slug> [--corrigir]
"""
import json
import os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import regras
from config import Projeto, tela_segura

AQUI = os.path.dirname(os.path.abspath(__file__))
PY = [sys.executable, "-I"]
FOLGA_PAUSA = 0.05      # pausa até 0,05 s acima do limite não vale refazer o vídeo inteiro


def fmt(t):
    return __import__("config").mmss(t)      # a hora que ela lê: o segundo mais perto, igual em toda aba


def respiros(pj):
    """[(início, pausa)] das pausas/respiros acima do limite (só olha, não muda nada)."""
    r = subprocess.run(PY + [os.path.join(AQUI, "respiros.py"), pj], capture_output=True, text=True)
    lim = re.search(r"limite do padrão: ([\d.]+)", r.stdout)
    lim = float(lim.group(1)) if lim else 0.3
    out = []
    for l in r.stdout.splitlines():
        m = re.match(r"\s+([\d.]+)\s+–\s+([\d.]+)\s+\(pausa ([\d.]+) s\)", l)
        # só o que dá pra cortar: a pausa com som no nível da voz dentro (respiração forte) o respiros.py não corta
        # ("corte de pausa nunca leva voz"), e o aviso voltava em todo Salvar sem nada a fazer (2026-12-09, 1:23 do C0290)
        if m and float(m.group(3)) > lim + FOLGA_PAUSA and float(m.group(2)) - float(m.group(1)) >= 0.1:
            out.append((float(m.group(1)), float(m.group(3))))
    return out


def checar_parte(probs, parte, txt, a, b, L, TS, base, Wt, Ht):
    """uma parte de um bloco de legenda na tela (de a até b): a caixa de cada palavra como a montagem pôs (cache/textos.json,
    gravado pelo gerar_layouts.py: o lugar e o tamanho do desenho que mede a palavra, a mesma caixa do texto na tela)"""
    bx = [(p_["x"], p_["y"], p_["x"] + p_["w"], p_["y"] + p_["h"]) for p_ in parte.get("palavras") or []]
    if not bx or b <= a:
        return
    # a imagem da palavra tem uma margem pra sombra: desconta um pouco antes de comparar
    x0, y0 = min(q[0] for q in bx) + 8, min(q[1] for q in bx) + 8
    x1, y1 = max(q[2] for q in bx) - 8, max(q[3] for q in bx) - 8
    nome = re.sub(r"\|\d", "", txt).replace("_", " ")
    if y1 > base + 4:
        probs.append({"t": a, "tipo": "margem", "texto": f"\"{nome}\" desce até {y1 / Ht:.0%} da tela (máx. {base / Ht:.0%})"})
    _fx = regras.faixa_legenda(TS, y1 / Ht)            # a faixa da legenda, no centro da tela (2026-12-09)
    if x0 < _fx[0] * Wt - 4 or x1 > _fx[1] * Wt + 4:
        probs.append({"t": a, "tipo": "margem", "texto": f"\"{nome}\" passa das laterais seguras"})
    for tr in L.get("trechos", []):
        if not regras.ao_mesmo_tempo(tr["de"], tr["ate"], a, b):
            continue
        for m in tr.get("midias_tela") or []:
            if m[0] * Wt < x1 - 12 and m[2] * Wt > x0 + 12 and m[1] * Ht < y1 - 12 and m[3] * Ht > y0 + 12:
                probs.append({"t": a, "tipo": "sobre_imagem", "texto": f"\"{nome}\" por cima de uma imagem"})
                break
        rt = tr.get("rosto_tela")
        if rt and rt[0] * Wt < x1 and rt[2] * Wt > x0 and rt[1] * Ht < y1 - 6 and rt[3] * Ht > y0 + 6:
            probs.append({"t": a, "tipo": "rosto", "texto": f"\"{nome}\" encosta no rosto"})


def independentes(P, E):
    """CADA TRECHO É INDEPENDENTE (Amanda, 2026-12-09: "Nada desses bugs podem acontecer, a regra já é clara, cada trecho é
    independente!"): nenhum pedaço do plano e nenhum momento da aba Mídias passa por cima do vizinho nem deixa buraco, e
    cada efeito fica dentro do quadro dele. O que escapar de qualquer caminho é pego aqui, antes de ela ver."""
    out, F = [], 0.02
    T = [t for t in E.get("trechos") or [] if isinstance(t, dict)]
    for a, b in zip(T, T[1:]):
        if abs(a["ate"] - b["de"]) > F:
            out.append({"t": a["ate"], "tipo": "independente", "texto": f"o pedaço {a['de']:.2f}–{a['ate']:.2f} e o seguinte "
                        f"({b['de']:.2f}) {'se cobrem' if a['ate'] > b['de'] else 'deixam um buraco'}"})
    if os.path.exists(P.path("midias.json")):
        D = json.load(open(P.path("midias.json"), encoding="utf-8"))
        vivos = sorted([L for L in D.get("lugares") or [] if L.get("de") is not None and L.get("ate") is not None
                        and not L.get("oculto_por") and not L.get("so_midia") and L["ate"] - L["de"] >= 0.07], key=lambda L: L["de"])
        for a, b in zip(vivos, vivos[1:]):
            if a["ate"] - b["de"] > F:
                out.append({"t": b["de"], "tipo": "independente", "texto": f"na aba Mídias, o momento de {fmt(a['de'])} passa por cima do de {fmt(b['de'])}"})
    lj = P.path("cache", "layouts.json")
    if os.path.exists(lj) and E.get("efeitos_visuais"):
        cs = json.load(open(lj, encoding="utf-8")).get("trechos") or []
        for x in E["efeitos_visuais"]:
            if isinstance(x, dict) and not any(abs(c["de"] - x["de"]) <= 0.05 and abs(c["ate"] - x["ate"]) <= 0.05 for c in cs):
                out.append({"t": x["de"], "tipo": "independente", "texto": f"o efeito de {fmt(x['de'])} não ocupa o quadro dele inteiro"})
    return out


def conferir(pj, corrigir=False):
    P = Projeto(pj)
    probs = []
    # 1. respiros
    rs = respiros(pj)
    if rs and corrigir:
        print(f"conferência: {len(rs)} respiro(s)/pausa(s) acima do limite — cortando e remontando")
        from config import Projeto as _Pj, passos_montagem
        _p = _Pj(pj)
        for passo in [["respiros.py", pj, "--aplicar"]] + [[x, pj] for x in passos_montagem(_p.S, _p.edicao())]:
            r = subprocess.run(PY + [os.path.join(AQUI, passo[0])] + passo[1:], capture_output=True, text=True)
            if r.returncode:
                probs.append({"t": 0, "tipo": "motor", "texto": f"{passo[0]} falhou: {(r.stderr or r.stdout)[-300:]}"})
                break
        rs = respiros(pj)
    for t, p in rs:
        probs.append({"t": t, "tipo": "respiro", "texto": f"pausa/respiro de {p:.2f} s"})

    # 2. legendas na montagem
    S, E = P.S, P.edicao()
    E = __import__("config").textos_do_video(P, E)    # sem legenda (2026-12-11): confere o que o vídeo desenha
    idx = P.path("composicao", "index.html")
    lj = P.path("cache", "layouts.json")
    if os.path.exists(idx) and os.path.exists(lj):
        L = json.load(open(lj, encoding="utf-8"))
        W = json.load(open(P.path("transcricao", "aroll.words.json"), encoding="utf-8"))
        import voz
        W = voz.alinhar(P, W)   # os mesmos tempos que a legenda usa
        TS = tela_segura(S)
        Wt, Ht = 1080, 1920
        base = (TS["seguro_base"] - TS.get("folga_base_texto", 0)) * Ht
        pmax = (S.get("legenda") or {}).get("palavras_max")
        _tx = P.path("cache", "textos.json")
        # só os blocos de legenda (o título e as palavras em destaque não têm n); o bloco dividido (no corte de um quadro com
        # lugar reservado pra legenda, ou em 1 linha por vez) tem uma parte por pedaço, cada uma com o seu tempo e o seu lugar
        LEG_CX = {}
        for t_ in (json.load(open(_tx, encoding="utf-8")).get("textos") or []) if os.path.exists(_tx) else []:
            if t_.get("tipo") == "legenda" and "n" in t_:
                LEG_CX.setdefault(t_["n"], []).append(t_)
        for n, (txt, i, j, *_) in enumerate(E.get("legendas", [])):
            a = W[i]["s"]
            if pmax and "|" not in txt and len(txt.split()) > pmax:
                probs.append({"t": a, "tipo": "legenda", "texto": f"\"{txt}\": {len(txt.split())} palavras (máx. {pmax})"})
            for parte in LEG_CX.get(n, []):
                checar_parte(probs, parte, txt, max(a, parte.get("de", a)), min(W[j]["e"], parte.get("ate", W[j]["e"])),
                             L, TS, base, Wt, Ht)          # (o textos.json de antes, sem o tempo da parte: o da fala)
        # 2b. imagem sozinha que ficou minúscula (Amanda, 2026-11-12: print alto embaixo do rosto, 12% da tela)
        for tr in L.get("trechos", []):
            ms = tr.get("midias_tela") or []
            if len(ms) == 1 and regras.midia_minuscula(ms[0]):
                probs.append({"t": tr["de"], "tipo": "imagem_pequena", "texto": f"a imagem ficou minúscula ({ms[0][2] - ms[0][0]:.0%} da largura, {ms[0][3] - ms[0][1]:.0%} da altura): trocar o jeito de mostrar (print alto → tela inteira)"})
        # 3. avisos da montagem das imagens
        for av in L.get("avisos", []):
            m = re.search(r"trecho ([\d.]+)-", av)
            probs.append({"t": float(m.group(1)) if m else 0, "tipo": "montagem", "texto": av})
    probs += __import__("efeitos_visuais").problemas(P)      # efeitos dos quadros "Só você falando" (motor/efeitos_visuais.py)
    probs += independentes(P, E)
    # sem repetição
    vistos, unicos = set(), []
    for p in sorted(probs, key=lambda p: p["t"]):
        k = (round(p["t"], 1), p["tipo"], p["texto"])
        if k not in vistos:
            vistos.add(k); unicos.append(p)
    json.dump({"quando": time.strftime("%d/%m %H:%M"), "problemas": unicos},
              open(P.path("cache", "conferencia.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if unicos:
        print(f"conferência automática: {len(unicos)} problema(s) — resolver cada um antes de liberar a etapa:")
        for p in unicos:
            print(f"  ⚠️  {fmt(p['t'])} [{p['tipo']}] {p['texto']}")
    else:
        print("conferência automática: nada fora das regras ✓")
    return unicos


if __name__ == "__main__":
    conferir(sys.argv[1], "--corrigir" in sys.argv)
