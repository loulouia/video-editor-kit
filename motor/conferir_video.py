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
import regras, os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, tela_segura

AQUI = os.path.dirname(os.path.abspath(__file__))
PY = [sys.executable, "-I"]
FOLGA_PAUSA = 0.05      # pausa até 0,05 s acima do limite não vale refazer o vídeo inteiro


def fmt(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def respiros(pj):
    """[(início, pausa)] das pausas/respiros acima do limite (só olha, não muda nada)."""
    r = subprocess.run(PY + [os.path.join(AQUI, "respiros.py"), pj], capture_output=True, text=True)
    lim = re.search(r"limite do padrão: ([\d.]+)", r.stdout)
    lim = float(lim.group(1)) if lim else 0.3
    out = []
    for l in r.stdout.splitlines():
        m = re.match(r"\s+([\d.]+)\s+–\s+([\d.]+)\s+\(pausa ([\d.]+) s\)", l)
        if m and float(m.group(3)) > lim + FOLGA_PAUSA:
            out.append((float(m.group(1)), float(m.group(3))))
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
    idx = P.path("composicao", "index.html")
    lj = P.path("cache", "layouts.json")
    if os.path.exists(idx) and os.path.exists(lj):
        from PIL import Image
        h = open(idx, encoding="utf-8").read()
        L = json.load(open(lj, encoding="utf-8"))
        W = json.load(open(P.path("transcricao", "aroll.words.json"), encoding="utf-8"))
        import voz
        W = voz.alinhar(P, W)   # os mesmos tempos que a legenda usa
        TS = tela_segura(S)
        Wt, Ht = 1080, 1920
        base = (TS["seguro_base"] - TS.get("folga_base_texto", 0)) * Ht
        pmax = (S.get("legenda") or {}).get("palavras_max")
        for n, (txt, i, j, *_) in enumerate(E.get("legendas", [])):
            a = W[i]["s"]
            if pmax and "|" not in txt and len(txt.split()) > pmax:
                probs.append({"t": a, "tipo": "legenda", "texto": f"\"{txt}\": {len(txt.split())} palavras (máx. {pmax})"})
            bx = []
            for o, x, y in re.findall(r'id="c%dw(\d+)"[^>]*?left:([\d.-]+)px;top:([\d.-]+)px' % n, h):
                f = P.path("composicao", "assets", "leg", f"{n:03d}_{int(o):02d}.png")
                if os.path.exists(f):
                    w_, h_ = Image.open(f).size
                    bx.append((float(x), float(y), float(x) + w_, float(y) + h_))
            if not bx:
                continue
            # a imagem da palavra tem uma margem pra sombra: desconta um pouco antes de comparar
            x0, y0 = min(b[0] for b in bx) + 8, min(b[1] for b in bx) + 8
            x1, y1 = max(b[2] for b in bx) - 8, max(b[3] for b in bx) - 8
            nome = re.sub(r"\|\d", "", txt).replace("_", " ")
            if y1 > base + 4:
                probs.append({"t": a, "tipo": "margem", "texto": f"\"{nome}\" desce até {y1 / Ht:.0%} da tela (máx. {base / Ht:.0%})"})
            if x0 < TS["seguro_esquerda"] * Wt - 4 or x1 > regras.direita_texto(TS, y1 / Ht) * Wt + 4:   # acima do coração, mais larga
                probs.append({"t": a, "tipo": "margem", "texto": f"\"{nome}\" passa das laterais seguras"})
            for tr in L.get("trechos", []):
                if not regras.ao_mesmo_tempo(tr["de"], tr["ate"], a, W[j]["e"]):
                    continue
                for m in tr.get("midias_tela") or []:
                    if m[0] * Wt < x1 - 12 and m[2] * Wt > x0 + 12 and m[1] * Ht < y1 - 12 and m[3] * Ht > y0 + 12:
                        probs.append({"t": a, "tipo": "sobre_imagem", "texto": f"\"{nome}\" por cima de uma imagem"})
                        break
                rt = tr.get("rosto_tela")
                if rt and rt[0] * Wt < x1 and rt[2] * Wt > x0 and rt[1] * Ht < y1 - 6 and rt[3] * Ht > y0 + 6:
                    probs.append({"t": a, "tipo": "rosto", "texto": f"\"{nome}\" encosta no rosto"})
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
