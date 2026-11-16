"""Estado da PÁGINA DO VÍDEO (http://localhost:8787/video/<slug>, motor/video.html).

Uma página só por vídeo, com abas Plano · Mídias · Storyboard · Preview · Entrega. A página lê projetos/<slug>/painel.json
a cada 2 s: quando a etapa muda, ela troca sozinha pra aba certa e mostra o aviso no topo. O Claude abre a página UMA vez
por vídeo e depois só atualiza este arquivo (nunca abre aba nova).

painel.json = {"etapa": "plano|midias|storyboard|preview|entrega", "aviso": "texto curto", "quando": "...",
               "plano": {"perguntas": [...], "notas": {"<nº do trecho>": "comentário"}, "geral": "comentário geral",
                         "posicoes": {"<nº do trecho>": "base-direita"}, "aprovado": "data" | null, "automatico": bool}
                        (perguntas e respostas: motor/plano.py),
               "storyboard": {"notas": {"<n>": "comentário"}, "zooms": {"<n>": {"corte": "medio", "animado": "in"}},
                              "sons": {"<n>": ["whoosh"]},
                              "trocas": {"<n>": {"midias": {"M4": {"tipo": "midia", "lugar": "M4", "opcao": 2, "titulo"}},
                                       "layout": {"tipo": "layout", "layout": "L09", "nome"}}},  ("outras opções" do quadro)
                              "respostas": {"<n>": "Achei 3 opções mais dinâmicas, estão aqui embaixo"},  (Claude responde no quadro)
                              "aprovado": "data" | null},   (zooms: o zoom que ela trocou no quadro; storyboard.py aplica)
               "historico": [{"etapa", "quando", "notas"}]  (comentários já atendidos — saem da página a cada etapa refeita),
               "preview": {"notas": [{"t": 12.3, "texto": "..."}], "aprovado": ...},
               "entrega": {"notas": "comentário sobre capa/legenda", "aprovado": ...}}  (capa e legenda: motor/post.py)

"trabalhando": {"aba", "texto", "tempo", "desde"}  (o que o Claude está fazendo agora pra próxima etapa; Amanda 2026-11-11:
               a pílula de cima diz "Claude está <texto> · <tempo>" e a aba que ainda não ficou pronta mostra um cartão de
               espera com isso; sai sozinho quando a etapa nova é publicada com marcar())

Uso: python motor/painel.py projetos/<slug> <etapa> "<aviso>"      (ou importar e chamar marcar())
     python motor/painel.py projetos/<slug> trabalhando <aba> "<o que estou fazendo>" "<quanto falta>"
          (ex.: trabalhando midias "buscando as fotos e os vídeos" "uns 20 min" — rodar SEMPRE que começar algo demorado
           depois de uma aprovação dela, antes de começar)
     python motor/painel.py projetos/<slug> pronto                   (tira o aviso de trabalho sem publicar etapa)
     python motor/painel.py projetos/<slug> resposta <nº do quadro> "texto"   (Claude responde um comentário no quadro)
     python motor/painel.py projetos/<slug> confirmado entrega "Feito. …"   (ela confirmou no chat: ✓ na caixa preta da aba)
"""
import json, os, sys, time

ETAPAS = ("plano", "midias", "storyboard", "preview", "entrega")


def visual_do_plano(plano):
    """cores, fonte e movimento do texto que ela escolheu na aba Escolhas, do jeito que vão pro projeto.json.
    Movimento sem escolha = "suave" (o de fábrica pra vídeo novo, com aba Escolhas); "nenhum" = sem movimento, como era
    antes no padrão (o texto aparece e some); vídeo antigo, sem Escolhas = nenhum."""
    pl = plano or {}
    from config import escala_legenda
    k = escala_legenda(pl.get("legenda_escala")) if pl.get("legenda_escala") is not None else 1.0
    return {"cores": pl.get("cores") or None, "fonte_marca": pl.get("fonte_marca") or None,
            "movimento": pl.get("movimento") or ("suave" if pl.get("perguntas") else None),
            # tamanho da legenda (Amanda, 2026-11-14): proporção do tamanho do padrão; 1 = do padrão (não grava)
            "legenda_escala": k if k != 1.0 else None}


def escolhas_valendo(plano):
    """Aba Escolhas com a escolha do padrão: as perguntas que dependem do padrão vêm uma vez pra cada padrão, com
    "padrao": "<id>". Valem só as do padrão marcado (e as sem "padrao"). Devolve (padrão marcado ou None, perguntas)."""
    qs = (plano or {}).get("perguntas", [])
    pq = next((q for q in qs if q.get("id") == "padrao"), None)
    escolhido = pq.get("resposta") if pq else None
    return escolhido, [q for q in qs if not q.get("padrao") or q.get("padrao") == escolhido]



def marcar(projeto_dir, etapa, aviso="", conferir=None):
    """conferir="o que falta conferir": publica a etapa mas a aba continua no cartão de espera ("Claude está conferindo…")
    até o Claude rodar `painel.py <pj> pronto` — logo antes de mandar no chat a mensagem com o que ela deve fazer
    (Amanda, 2026-11-11: nada liberado na página antes de estar pronto e com a mensagem no chat)."""
    if etapa not in ETAPAS:
        raise SystemExit(f"etapa desconhecida: {etapa} (use {', '.join(ETAPAS)})")
    f = os.path.join(projeto_dir, "painel.json")
    d = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    d.update({"etapa": etapa, "aviso": aviso, "quando": time.strftime("%d/%m %H:%M")})
    # a lista de vídeos (registro.json) acompanha a etapa sozinha — nunca fica "plano" com o vídeo já no preview
    if etapa in ("plano", "midias", "storyboard", "preview"):
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import registro
            registro.etapa(os.path.basename(os.path.abspath(projeto_dir)), etapa)
        except Exception:
            pass
    if conferir:   # pronta, mas o Claude ainda confere: a aba segue em espera até o "pronto"
        d["trabalhando"] = {"aba": etapa, "texto": conferir, "tempo": "uns minutos", "desde": time.strftime("%H:%M")}
    else:
        d.pop("trabalhando", None)      # a etapa chegou: acabou a espera
    # etapa refeita = comentários anteriores já atendidos: vão pro histórico e os campos ficam vazios
    # (senão voltam na página e são enviados de novo, duplicados)
    if etapa == "plano" and d.get("plano"):
        pl = d["plano"]
        notas = {k: v for k, v in {"trechos": pl.get("notas"), "geral": pl.get("geral"), "posicoes": pl.get("posicoes")}.items() if v}
        if notas:
            d.setdefault("historico", []).append({"etapa": "plano", "quando": time.strftime("%d/%m %H:%M"), "notas": notas})
        pl.update({"notas": {}, "geral": "", "posicoes": {}})
        if not pl.get("automatico"):
            pl["aprovado"] = None
    if etapa == "entrega" and (d.get("entrega") or {}).get("notas"):   # capa/legenda refeitas: comentário atendido
        d.setdefault("historico", []).append({"etapa": "entrega", "quando": time.strftime("%d/%m %H:%M"), "notas": d["entrega"]["notas"]})
        d["entrega"] = {"notas": "", "aprovado": None}
    if etapa == "storyboard" and (d.get("storyboard") or {}).get("respostas"):  # respostas do Claude aos comentários: atendidas
        d.setdefault("historico", []).append({"etapa": "storyboard-respostas", "quando": time.strftime("%d/%m %H:%M"),
                                              "notas": d["storyboard"]["respostas"]})
        d["storyboard"]["respostas"] = {}
    if etapa == "storyboard" and (d.get("storyboard") or {}).get("trocas"):  # "outras opções" escolhidas: já aplicadas
        d.setdefault("historico", []).append({"etapa": "storyboard-trocas", "quando": time.strftime("%d/%m %H:%M"),
                                              "notas": d["storyboard"]["trocas"]})
        d["storyboard"]["trocas"] = {}
    if etapa == "storyboard" and (d.get("storyboard") or {}).get("sons"):    # sons escolhidos por ela: já aplicados
        d.setdefault("historico", []).append({"etapa": "storyboard-sons", "quando": time.strftime("%d/%m %H:%M"),
                                              "notas": d["storyboard"]["sons"]})
        d["storyboard"]["sons"] = {}
    if etapa == "storyboard" and (d.get("storyboard") or {}).get("zooms"):   # zoom escolhido por ela: já aplicado
        d.setdefault("historico", []).append({"etapa": "storyboard-zoom", "quando": time.strftime("%d/%m %H:%M"),
                                              "notas": d["storyboard"]["zooms"]})
        d["storyboard"]["zooms"] = {}
    for k in ("storyboard", "preview"):
        if etapa == k:
            e = d.setdefault(k, {})
            notas = e.get("notas")
            if notas:
                d.setdefault("historico", []).append({"etapa": k, "quando": time.strftime("%d/%m %H:%M"), "notas": notas})
            e["notas"] = {} if k == "storyboard" else []
            e["aprovado"] = None
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return d


def responder(projeto_dir, n, texto):
    """resposta do Claude no quadro n do storyboard (aparece no cartão, em cima das "Outras opções" novas)."""
    f = os.path.join(projeto_dir, "painel.json")
    d = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    d.setdefault("storyboard", {}).setdefault("respostas", {})[str(n)] = texto
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def trabalhando(projeto_dir, aba, texto, tempo="", passos=None):
    """passos: as etapas do trabalho, em português claro (a página mostra uma lista com ✓ nas feitas, a atual girando e
    uma barra de progresso pelo tempo; Amanda, 2026-11-14: "mostrar que está trabalhando, de forma bonita e organizada").
    Sem passos, a página usa os de sempre daquela aba (video.html -> PASSOS_PADRAO). `painel.py <pj> passo <n>` avança."""
    f = os.path.join(projeto_dir, "painel.json")
    d = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    if texto:
        d["trabalhando"] = {"aba": aba, "texto": texto, "tempo": tempo, "desde": time.strftime("%H:%M"),
                            "desde_ts": int(time.time() * 1000)}
        if passos:
            d["trabalhando"]["passos"] = passos
    else:
        d.pop("trabalhando", None)
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def fundo(projeto_dir, texto, tempo=""):
    """trabalho do Claude que NÃO trava a aba (Amanda, 2026-11-16: "o chat tem que sincronizar com o que ela vê"):
    ex. transcrever e cortar enquanto ela responde as Escolhas. A pílula diz "Claude está <texto> · pode escolher" e a
    aba mostra um aviso no topo de que ela pode ir escolhendo. Texto vazio tira o aviso — rodar assim que terminar."""
    f = os.path.join(projeto_dir, "painel.json")
    d = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    if texto:
        d["fundo"] = {"texto": texto, "tempo": tempo, "desde": time.strftime("%H:%M")}
    else:
        d.pop("fundo", None)
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def passo(projeto_dir, n):
    """marca em que passo do trabalho o Claude está (a página mostra ✓ nos anteriores e o atual girando)."""
    f = os.path.join(projeto_dir, "painel.json")
    d = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    if d.get("trabalhando"):
        d["trabalhando"]["passo"] = n
        json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if sys.argv[2] == "trabalhando":  # python motor/painel.py projetos/<slug> trabalhando <aba> "texto" "tempo" [--passos "a|b|c"]
        _ps = sys.argv[sys.argv.index("--passos") + 1].split("|") if "--passos" in sys.argv else None
        _ar = [a for i, a in enumerate(sys.argv) if a != "--passos" and (i == 0 or sys.argv[i - 1] != "--passos")]
        trabalhando(os.path.abspath(_ar[1]), _ar[3], _ar[4], _ar[5] if len(_ar) > 5 else "", _ps)
        print("página do vídeo: Claude", _ar[4]); sys.exit(0)
    if sys.argv[2] == "fundo":        # python motor/painel.py projetos/<slug> fundo "texto" "tempo"   (fundo "" = terminou)
        fundo(os.path.abspath(sys.argv[1]), sys.argv[3] if len(sys.argv) > 3 else "", sys.argv[4] if len(sys.argv) > 4 else "")
        print("página do vídeo:", ("Claude " + sys.argv[3] + " (sem travar)") if len(sys.argv) > 3 and sys.argv[3] else "aviso tirado"); sys.exit(0)
    if sys.argv[2] == "passo":        # python motor/painel.py projetos/<slug> passo <n>  (0 = o primeiro)
        passo(os.path.abspath(sys.argv[1]), int(sys.argv[3])); sys.exit(0)
    if sys.argv[2] == "pronto":
        # conferência automática com problema aberto: não libera (Amanda, 2026-11-12). O Claude resolve cada um;
        # se não tem conserto, explica à pessoa e libera com --mesmo-assim
        _cf = os.path.join(os.path.abspath(sys.argv[1]), "cache", "conferencia.json")
        if os.path.exists(_cf) and "--mesmo-assim" not in sys.argv:
            _pb = json.load(open(_cf, encoding="utf-8")).get("problemas") or []
            if _pb:
                sys.exit(f"PARADO: a conferência automática achou {len(_pb)} problema(s) (cache/conferencia.json). "
                         "Resolver cada um; o que não tiver conserto, explicar à pessoa e liberar com --mesmo-assim.")
        # avisos do storyboard: repetido, técnico ou em excesso = defeito do motor, nunca vai pra ela (Amanda, 2026-11-14)
        _mj = os.path.join(os.path.abspath(sys.argv[1]), "storyboard", "momentos.json")
        if os.path.exists(_mj) and "--mesmo-assim" not in sys.argv:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import regras
            _m = json.load(open(_mj, encoding="utf-8"))
            _pa = regras.avisos_com_problema(_m.get("momentos", []), _m.get("avisos_gerais", []))
            if _pa:
                sys.exit("PARADO: os avisos do storyboard estão errados:\n  " + "\n  ".join(_pa) +
                         "\nConsertar no motor (aviso falso, repetido ou técnico) e refazer o storyboard; "
                         "só liberar com --mesmo-assim se cada aviso for real e estiver explicado a ela.")
        _d = json.load(open(os.path.join(os.path.abspath(sys.argv[1]), "painel.json"), encoding="utf-8")) \
            if os.path.exists(os.path.join(os.path.abspath(sys.argv[1]), "painel.json")) else {}
        _era = (_d.get("trabalhando") or {}).get("aba")
        trabalhando(os.path.abspath(sys.argv[1]), "", ""); print("página do vídeo: sem aviso de trabalho")
        if _era:   # um trabalho terminou e a etapa foi liberada: aviso do computador (Amanda, 2026-11-12)
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import avisar
            _nome = {"plano": "As escolhas", "midias": "As fotos e vídeos", "storyboard": "O storyboard", "preview": "O preview",
                     "entrega": "A entrega"}.get(_era, "A etapa")
            avisar.avisar("LOULOU Studios", f"{_nome} do {os.path.basename(os.path.abspath(sys.argv[1])).upper()} está pronto pra você")
        sys.exit(0)
    if sys.argv[2] == "confirmado":   # python motor/painel.py projetos/<slug> confirmado entrega "Feito. …"
        # ela confirmou no chat o que aprovou na página: a caixa preta "Digite no chat do Claude" da aba mostra ✓ e a resposta
        _pf = os.path.join(os.path.abspath(sys.argv[1]), "painel.json")
        _d = json.load(open(_pf, encoding="utf-8"))
        _d.setdefault(sys.argv[3], {})["confirmado"] = {"quando": time.strftime("%d/%m/%Y %H:%M"),
                                                        "resposta": sys.argv[4] if len(sys.argv) > 4 else "Feito."}
        json.dump(_d, open(_pf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("confirmado no chat:", sys.argv[3])
        sys.exit(0)
    if sys.argv[2] == "resposta":     # python motor/painel.py projetos/<slug> resposta <nº do quadro> "texto"
        responder(os.path.abspath(sys.argv[1]), sys.argv[3], sys.argv[4])
        print("resposta no quadro", sys.argv[3])
        sys.exit(0)
    marcar(os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
    print("página do vídeo atualizada:", sys.argv[2])
