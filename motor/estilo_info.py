"""COMO CADA ESTILO SE APRESENTA na aba Escolhas (Amanda, 2026-11-18: "não faz muito sentido para o usuário dar de cara
com isso… parece que a única coisa que muda são as legendas"). PORTA ÚNICA: a página (cartão Estilo de edição e a
prévia do celular) e o padroes_escolha.py leem daqui.

  - nome e resumo pelo RESULTADO, em português claro: padrao.json -> "apresentacao" {"nome", "resumo", "legenda",
    "jeito_amostra"}. Sem "apresentacao" (estilo novo, estilo da cliente): o nome do estilo e um resumo montado das marcas.
  - marcas: o que vem junto com o estilo, tiradas do próprio padrao.json (você aparece ou só a voz, como as imagens
    entram, zoom, velocidade da fala, legenda, efeitos sonoros). Estilo novo já ganha as marcas sozinho.
  - amostra: o que a prévia do celular mostra além da legenda (zoom num corte, um momento com imagem no jeito de mostrar
    que o estilo mais usa, com "sua foto aqui" — nunca foto de outro vídeo). As medidas são as do motor (config.layouts_de).

Uso: python motor/estilo_info.py            (mostra a apresentação de cada estilo)
"""
import glob, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from config import RAIZ, layouts_de, niveis_zoom, tem_layouts_proprios  # noqa: E402


def _jeito(S, cod):
    """a caixa da imagem do jeito `cod`, com cantos, sombra e moldura do estilo (as mesmas medidas da montagem)."""
    L = {l["codigo"]: l for l in (layouts_de(S).get("insercao") or [])}.get(cod)
    if not L:
        return None
    ms = [c for c in L.get("camadas") or [] if c.get("tipo") == "midia"]
    if not ms:
        return None
    c, F = ms[0], L.get("fila") or {}
    cx = c.get("caixa_sozinho") or c.get("caixa") or F.get("zona_base")      # o tamanho de uma foto, não a zona inteira
    return {"codigo": cod, "nome": L.get("nome_simples") or cod, "caixa": cx, "fila": bool(F),
            "raio_pct": F.get("raio_pct", c.get("raio_pct", 0)), "sombra": bool(F.get("sombra", c.get("sombra"))),
            "moldura_pct": c.get("moldura_pct") or 0, "cheia": (cx[2] - cx[0]) >= 95 and (cx[3] - cx[1]) >= 95}


def marcas(S):
    """o que vem junto com o estilo, em frases curtas (a ordem é sempre a mesma, pra comparar de olho)."""
    A = S.get("apresentacao") or {}
    narrado = S.get("modo") == "narrado"
    caderno = S.get("modo") == "caderno"
    out = ["só a sua voz" if narrado else "você no quadro de cima" if caderno else "você aparece falando"]
    out.append("imagens o tempo todo" if narrado else "esquema desenhado na folha" if caderno
               else "muitas fotos e vídeos" if tem_layouts_proprios(S) else "fotos em cartão")
    if caderno:
        out.append("círculos e notas à mão")
    if not narrado and not caderno:
        zm = ((S.get("ritmo") or {}).get("zooms") or {})
        esc = (S.get("zoom") or {}).get("escala")
        out.append("zoom nos cortes" if zm else "zoom leve" if isinstance(esc, (int, float)) and esc > 1.001 else "sem zoom")
    ac = S.get("aceleracao") or {}
    if ac.get("padrao") is not None and abs(float(ac["padrao"]) - 1) < 0.01:
        out.append("fala no ritmo natural")
    elif ac and (ac.get("min") or 1) >= 1.05:
        out.append("fala um pouco mais rápida")
    out.append(A.get("legenda") or ("legenda em tamanhos diferentes" if (S.get("legenda") or {}).get("composta") else "legenda simples"))
    if (S.get("audio") or {}).get("efeitos_sonoros"):
        out.append("efeitos sonoros")
    return out


def apresentacao(pid, S):
    A = S.get("apresentacao") or {}
    nome = A.get("nome") or (S.get("nome") if pid.startswith("meu-") else None) or pid.replace("-", " ").capitalize()
    mc = marcas(S)
    amostra = None
    if S.get("modo") not in ("narrado", "caderno"):
        cod = A.get("jeito_amostra") or ("CARD" if not tem_layouts_proprios(S) else None)
        j = _jeito(S, cod) if cod else None
        if not j:          # o primeiro jeito com imagem que não seja tela inteira
            for e in (layouts_de(S).get("insercao") or []):
                j = _jeito(S, e["codigo"])
                if j and not j["cheia"]:
                    break
        nz = niveis_zoom(S)
        zm = ((S.get("ritmo") or {}).get("zooms") or {})
        leg = S.get("legenda") or {}
        bases = ((S.get("layouts") or {}).get("bases") or [{}]) if tem_layouts_proprios(S) else [{}]
        lc = leg.get("posicao") if leg.get("posicao") is not None else (bases[0].get("legenda_centro") or 67) / 100
        amostra = {"zoom": nz.get("padrao") or (nz["medio"] if zm else 1.0), "jeito": j, "leg_centro": lc,
                   "cartoes": not tem_layouts_proprios(S)}
    import exemplo_estilo
    return {"nome": nome, "resumo": A.get("resumo") or ", ".join(mc[:3]), "marcas": mc, "amostra": amostra,
            "narrado": S.get("modo") == "narrado", "caderno": S.get("modo") == "caderno", "exemplo": exemplo_estilo.exemplo_de(pid),
            "sistema": not pid.startswith("meu-")}


def todos():
    out = {}
    for pf in sorted(glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json"))):
        pid = os.path.basename(os.path.dirname(pf))
        try:
            with open(pf, encoding="utf-8") as fh:
                out[pid] = apresentacao(pid, json.load(fh))
        except Exception as e:  # noqa: BLE001
            print(f"estilo {pid}: {e}", file=sys.stderr)
    return out


if __name__ == "__main__":
    print(json.dumps(todos(), ensure_ascii=False, indent=1))
