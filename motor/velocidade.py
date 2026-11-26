"""VELOCIDADE DA FALA (aba Escolhas; Amanda, 2026-11-18). PORTA ÚNICA: a página (o cartão "Velocidade da fala" e a
prévia do celular), o plano.py visual e o storyboard.py usam estas contas, então o que vem marcado é o que o vídeo usa.

  - Sugerida pelo estilo (padrao.json -> "aceleracao"): "padrao" fixo quando o estilo diz (basico: 1,0×); senão o alvo
    de palavras por segundo dividido pelo ritmo da fala dela (sem as pausas), preso entre "min" e "max" do estilo e
    arredondado de 0,05 em 0,05. Estilo sem "aceleracao" (produzido): 1,0× (normal).
  - Ela muda com − e + de 0,05 em 0,05, de VEL_MIN a VEL_MAX. Uma escolha por estilo (painel.json -> plano.velocidade =
    {estilo: fator}): trocou o estilo, vem a do estilo novo (ou a que ela já escolheu nele).
  - Vai pro projeto.json -> "aceleracao" no plano.py visual; mudou a velocidade do vídeo já cortado = refazer a partir do
    cortes.py (o storyboard.py recusa enquanto o vídeo cortado estiver noutra velocidade).

Uso: python motor/velocidade.py projetos/<slug>     (o ritmo da fala e a sugerida de cada estilo)
"""
import glob, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from config import RAIZ

VEL_MIN, VEL_MAX, VEL_PASSO = 0.9, 1.5, 0.05


def arred(v):
    return round(min(VEL_MAX, max(VEL_MIN, round(float(v) / VEL_PASSO) * VEL_PASSO)), 2)


def pps_das_palavras(ws):
    """palavras por segundo da fala dela, sem as pausas (cada espaço entre palavras conta no máximo 0,12 s)."""
    ws = [w for w in ws or [] if w.get("e") is not None and w.get("s") is not None and w["e"] > w["s"]]
    if len(ws) < 8:
        return None
    falado = sum(min(w["e"] - w["s"], 1.0) for w in ws)
    falado += sum(min(max(0.0, b["s"] - a["e"]), 0.12) for a, b in zip(ws, ws[1:]))
    return round(len(ws) / falado, 2) if falado > 0 else None


def fala_pps(pd):
    """o ritmo da fala do bruto (velocidade 1): a transcrição do bruto; sem ela, None."""
    for f in ("transcricao/bruto.words.json",):
        try:
            with open(os.path.join(pd, f), encoding="utf-8") as fh:
                return pps_das_palavras(json.load(fh))
        except Exception:
            pass
    return None


def faixa(S):
    ac = (S or {}).get("aceleracao") or {}
    if not ac:
        return None
    return {"min": ac.get("min", 1.0), "max": ac.get("max", 1.0), "alvo": ac.get("alvo_palavras_s"), "fixa": ac.get("padrao")}


def sugerida(S, pps):
    f = faixa(S)
    if not f:
        return 1.0
    if f["fixa"] is not None:
        return arred(f["fixa"])
    if pps and f["alvo"]:
        v = f["alvo"] / pps
    else:
        v = (f["min"] + f["max"]) / 2
    v = min(f["max"], max(f["min"], v))
    return arred(v)


def do_plano(plano, pid):
    """a velocidade que ela escolheu pro estilo pid, ou None (= a sugerida)."""
    v = ((plano or {}).get("velocidade") or {})
    v = v.get(pid) if isinstance(v, dict) else None
    return arred(v) if isinstance(v, (int, float)) else None


def para_o_video(pd, plano, pid):
    """a velocidade que o vídeo deve ter: a escolhida por ela, ou a sugerida pelo estilo."""
    esc = do_plano(plano, pid)
    if esc is not None:
        return esc
    try:
        with open(os.path.join(RAIZ, "padroes", pid, "padrao.json"), encoding="utf-8") as fh:
            S = json.load(fh)
    except Exception:
        return None
    return sugerida(S, fala_pps(pd))


def de_cada_estilo(pd):
    """{estilo: {"sugerida", "min", "max", "fixa"}} pra página (cartão e prévia)."""
    pps = fala_pps(pd)
    out = {}
    for pf in sorted(glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json"))):
        pid = os.path.basename(os.path.dirname(pf))
        try:
            with open(pf, encoding="utf-8") as fh:
                S = json.load(fh)
        except Exception:
            continue
        f = faixa(S) or {}
        out[pid] = {"sugerida": sugerida(S, pps), "min": f.get("min"), "max": f.get("max"), "fixa": f.get("fixa")}
    return {"pps": pps, "estilos": out, "limites": [VEL_MIN, VEL_MAX, VEL_PASSO]}


if __name__ == "__main__":
    print(json.dumps(de_cada_estilo(os.path.abspath(sys.argv[1])), ensure_ascii=False, indent=1))
