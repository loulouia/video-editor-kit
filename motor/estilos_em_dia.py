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


def filtros_vazios(pd):
    """estilos cuja pergunta Filtro saiu sem opções (ou só com o Original que a página põe no lugar, sem foto): o estilo
    estava sem lista de filtros quando a aba foi montada (Amanda, 2026-12-02, cliente do Editor Reels travado)."""
    pl = (_ler(os.path.join(pd, "painel.json"), {}) or {}).get("plano") or {}
    if pl.get("legado"):
        return []
    out = []
    for q in pl.get("perguntas") or []:
        ops = q.get("opcoes") or []
        if q.get("id") == "filtro" and (not ops or (len(ops) == 1 and not ops[0].get("imagem"))):
            out.append(q.get("padrao"))
    return out


def refazer_filtros(pd, trava=None):
    """troca as opções das perguntas Filtro vazias pelas do filtros.py (a resposta dela fica, se ainda existe)."""
    vazios = filtros_vazios(pd)
    if not vazios:
        return []
    import escolhas_iniciais as EI
    pl = (_ler(os.path.join(pd, "painel.json"), {}) or {}).get("plano") or {}
    gq = next((x for x in pl.get("perguntas") or [] if x.get("id") == "gancho"), None)
    ganchos = [o["texto"] for o in (gq or {}).get("opcoes") or [] if o.get("id") in ("a", "b", "c") and o.get("texto")]
    novas = {}
    for p in vazios:
        f = EI.rodar_lista([os.path.join(AQUI, "filtros.py"), pd] + (["--padrao", p] if p else [])
                           + (["--evitar", " ".join(ganchos)] if ganchos else []))
        f = f[0] if isinstance(f, list) and f else f if isinstance(f, dict) else None
        if f and f.get("opcoes"):
            novas[p] = f

    def gravar():
        import json_seguro
        with json_seguro.editar(os.path.join(pd, "painel.json")) as d:
            for q in (d.get("plano") or {}).get("perguntas") or []:
                f = novas.get(q.get("padrao")) if q.get("id") == "filtro" else None
                if f:
                    q["opcoes"] = f["opcoes"]
                    if q.get("resposta") not in {o["id"] for o in f["opcoes"]}:
                        q["resposta"] = f.get("resposta")
    if novas:
        if trava:
            with trava:
                gravar()
        else:
            gravar()
    return list(novas)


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
    refazer_filtros(pd, trava)          # pergunta Filtro vazia ganha os filtros de verdade (2026-12-02)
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
