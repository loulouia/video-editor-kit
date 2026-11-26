"""ESTILO NOVO CHEGA SOZINHO NOS VÍDEOS QUE JÁ EXISTEM (Amanda, 2026-11-18: no C0290 a lista "Estilo de edição" só
tinha 3 dos 5 estilos — a pergunta foi gravada quando o vídeo começou, antes do Elegante e do Narrado existirem).

Ao abrir a página de um vídeo, o servidor confere se falta na pergunta do estilo algum estilo da pasta padroes/ e, se
faltar, roda isto em segundo plano: a miniatura de cada estilo (motor/padroes_escolha.py), o filtro de cada estilo novo
(motor/filtros.py --padrao, com os mesmos títulos a evitar, então a frase do celular não muda) e as perguntas que
dependem dele (escolhas_iniciais.perguntas_estilo — a MESMA função da aba nova). Só ACRESCENTA: as respostas dela, o
estilo marcado, a aprovação e a etapa do vídeo ficam como estão. A página se atualiza sozinha.

Uso: python motor/estilos_em_dia.py projetos/<slug>          (completa se faltar)
     python motor/estilos_em_dia.py projetos/<slug> --ver    (só diz o que falta)
"""
import glob, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from config import RAIZ  # noqa: E402


def _ler(f, padrao=None):
    try:
        with open(f, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return padrao


def faltam(pd):
    """os estilos da pasta padroes/ que não estão na pergunta do estilo deste vídeo (vazio = em dia ou sem a pergunta)."""
    pl = (_ler(os.path.join(pd, "painel.json"), {}) or {}).get("plano") or {}
    q = next((x for x in pl.get("perguntas") or [] if x.get("id") == "padrao"), None)
    if not q or pl.get("legado"):
        return []
    tem = {o.get("id") for o in q.get("opcoes") or []}
    todos = sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")))
    return [p for p in todos if p not in tem]


def legendas_faltando(pd):
    """perguntas "Estilo da legenda" (divisão da legenda) que faltam neste vídeo: estilo que ganhou variações depois que a
    aba Escolhas foi montada (Amanda 2 e Shelby Sapp, 2026-11-19). A mesma pergunta do escolhas_iniciais.perguntas_estilo."""
    pl = (_ler(os.path.join(pd, "painel.json"), {}) or {}).get("plano") or {}
    qs = pl.get("perguntas") or []
    q = next((x for x in qs if x.get("id") == "padrao"), None)
    if not q or pl.get("legado"):
        return []
    tem = {x.get("padrao") for x in qs if x.get("id") == "legenda_estilo"}
    out = []
    for o in q.get("opcoes") or []:
        S = _ler(os.path.join(RAIZ, "padroes", o.get("id") or "", "padrao.json"), {}) or {}
        leg = S.get("legenda") or {}
        if leg.get("variacoes") and o["id"] not in tem:
            out.append({"id": "legenda_estilo", "titulo": "Estilo da legenda", "explica": "do jeito que as palavras aparecem", "tipo": "um",
                        "opcoes": [{"id": k, "texto": v.get("texto", k), "explica": v.get("explica", "")} for k, v in leg["variacoes"].items()],
                        "resposta": leg.get("estilo_padrao"), "padrao": o["id"]})
    return out


MINI_V = "2"        # = padroes_escolha.MINI_V (o testar.py confere que são iguais)


def miniaturas_velhas(pd):
    """as miniaturas dos estilos foram feitas com o desenho de antes (sem o momento do estilo)."""
    pl = (_ler(os.path.join(pd, "painel.json"), {}) or {}).get("plano") or {}
    if pl.get("legado") or not any(x.get("id") == "padrao" for x in pl.get("perguntas") or []):
        return False
    try:
        with open(os.path.join(pd, "escolhas", "padroes", "_versao.txt"), encoding="utf-8") as fh:
            return fh.read().strip() != MINI_V
    except OSError:
        return True


def completar(pd, trava=None):
    falta = faltam(pd)
    novas_leg = legendas_faltando(pd)
    if novas_leg:          # só acrescenta a pergunta que falta; respostas, estilo marcado e aprovação ficam como estão
        def _grava_leg():
            fp = os.path.join(pd, "painel.json")
            import json_seguro   # sob a trava entre programas; arquivo que não abre NUNCA vira {} (revisão de 2026-11-21)
            with json_seguro.editar(fp) as d:
                qs = d.setdefault("plano", {}).setdefault("perguntas", [])
                chaves = {(x.get("id"), x.get("padrao")) for x in qs}
                qs += [x for x in novas_leg if (x["id"], x["padrao"]) not in chaves]
        if trava:
            with trava:
                _grava_leg()
        else:
            _grava_leg()
    if not falta:
        if miniaturas_velhas(pd):          # só refaz as imagens (mesmos endereços): nada da pergunta muda
            import escolhas_iniciais as EI
            EI.rodar([os.path.join(AQUI, "padroes_escolha.py"), pd])
        return []
    import escolhas_iniciais as EI
    pl = (_ler(os.path.join(pd, "painel.json"), {}) or {}).get("plano") or {}
    gq = next((x for x in pl.get("perguntas") or [] if x.get("id") == "gancho"), None)
    ganchos = [o["texto"] for o in (gq or {}).get("opcoes") or [] if o.get("id") in ("a", "b", "c") and o.get("texto")]
    qp = EI.rodar([os.path.join(AQUI, "padroes_escolha.py"), pd]) or {}
    novas_op = [o for o in qp.get("opcoes") or [] if o.get("id") in falta]
    novas_q = []
    for p in falta:
        f = EI.rodar_lista([os.path.join(AQUI, "filtros.py"), pd, "--padrao", p] + (["--evitar", " ".join(ganchos)] if ganchos else []))
        f = f[0] if isinstance(f, list) and f else f if isinstance(f, dict) else None
        novas_q += EI.perguntas_estilo(p, EI.S[p], f, True)

    def gravar():
        fp = os.path.join(pd, "painel.json")
        import json_seguro   # sob a trava entre programas; arquivo que não abre NUNCA vira {} (revisão de 2026-11-21)
        with json_seguro.editar(fp) as d:
            qs = (d.get("plano") or {}).get("perguntas") or []
            q = next((x for x in qs if x.get("id") == "padrao"), None)
            if not q:
                return []
            tem = {o.get("id") for o in q.get("opcoes") or []}
            q["opcoes"] = (q.get("opcoes") or []) + [o for o in novas_op if o["id"] not in tem]
            chaves = {(x.get("id"), x.get("padrao")) for x in qs}
            qs += [x for x in novas_q if (x.get("id"), x.get("padrao")) not in chaves]
        return [o["id"] for o in novas_op]
    if trava:
        with trava:
            return gravar()
    return gravar()


if __name__ == "__main__":
    pd = os.path.abspath(sys.argv[1])
    if "--ver" in sys.argv:
        print("faltam: " + ", ".join(faltam(pd)) if faltam(pd) else "a lista de estilos está em dia")
    else:
        feitos = completar(pd)
        print("estilos acrescentados: " + ", ".join(feitos) if feitos else "a lista de estilos já estava em dia")
