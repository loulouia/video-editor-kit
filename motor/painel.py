"""Estado da PÁGINA DO VÍDEO (http://localhost:8787/video/<slug>, motor/video.html).

Uma página só por vídeo, com abas Plano · Mídias · Storyboard · Preview · Entrega. A página lê projetos/<slug>/painel.json
a cada 2 s: quando a etapa muda, ela troca sozinha pra aba certa e mostra o aviso no topo. O Claude abre a página UMA vez
por vídeo e depois só atualiza este arquivo (nunca abre aba nova).

painel.json = {"etapa": "plano|midias|storyboard|preview|entrega", "aviso": "texto curto", "quando": "...",
               "plano": {"perguntas": [...], "notas": {"<nº do trecho>": "comentário"}, "geral": "comentário geral",
                         "posicoes": {"<nº do trecho>": "base-direita"}, "aprovado": "data" | null, "automatico": bool}
                        (perguntas e respostas: motor/plano.py),
               "storyboard": {"notas": {"<n>": "comentário"}, "zooms": {"<n>": {"corte": "medio", "animado": "in"}},
                              "sons": {"<n>": ["whoosh"]}, "efeitos": {"<n>": {"id": "<id do efeito>", "params": {campos}} | "nenhum"},
                              "unir": [{"de", "ate", "zoom": {"corte"}}], "separar": [{"de", "ate"}],  (quadros sem mídia unidos)
                              "dividir": [{"de", "ate", "cortes": [t], "zoom"}], "desfazer_divisao": [t]  (quadro dividido)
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
import json, os, re, sys, time

ETAPAS = ("plano", "midias", "storyboard", "preview", "entrega")


def visual_do_plano(plano):
    """cores, fonte e movimento do texto que ela escolheu na aba Escolhas, do jeito que vão pro projeto.json.
    Movimento sem escolha = "suave" (o de fábrica pra vídeo novo, com aba Escolhas); "nenhum" = sem movimento, como era
    antes no padrão (o texto aparece e some); vídeo antigo, sem Escolhas = nenhum."""
    pl = plano or {}
    from config import escala_legenda, passo_peso, escala_titulo
    k = escala_legenda(pl.get("legenda_escala")) if pl.get("legenda_escala") is not None else 1.0
    kt = escala_titulo(pl.get("titulo_escala")) if pl.get("titulo_escala") is not None else 1.0
    return {"cores": pl.get("cores") or None, "fonte_marca": pl.get("fonte_marca") or None,
            "movimento": pl.get("movimento") or ("suave" if pl.get("perguntas") else None),
            # tamanho da legenda (Amanda, 2026-11-14): proporção do tamanho do padrão; 1 = do padrão (não grava)
            "legenda_escala": k if k != 1.0 else None,
            # tamanho e grossura do título (Amanda, 2026-12-09: "Opção na página", "Grossura só do título"): proporção do
            # tamanho do estilo (1 = do estilo, não grava) e o delta só do título, de 100 em 100 (0 = o que ele tem)
            "titulo_escala": kt if kt != 1.0 else None,
            "titulo_peso_delta": passo_peso(pl.get("titulo_peso_delta")) or None,
            # grossura e itálico da fonte (Amanda, 2026-11-16): delta de 100 em 100 a partir do padrão (0 = do padrão, não
            # grava) e itálico ligado/desligado (sem escolha = como o padrão; False também é escolha e é gravado)
            "fonte_peso_delta": passo_peso(pl.get("fonte_peso_delta")) or None,
            "fonte_italico": pl["fonte_italico"] if isinstance(pl.get("fonte_italico"), bool) else None,
            # maiúsculas e minúsculas (Detalhes da fonte, 2026-11-18): normal/maiusculas/minusculas; sem = como o padrão
            "fonte_caixa": pl["fonte_caixa"] if pl.get("fonte_caixa") in ("normal", "maiusculas", "minusculas") else None,
            # cantos das fotos e vídeos (Amanda, 2026-11-17): "arredondada"/"reta"; sem escolha = o do padrão
            "bordas": _bordas(pl),
            # SEM ESTILO (Amanda, 2026-11-19; motor/sem_estilo.py): {zooms, layout} que ela escolheu item por item;
            # com um estilo marcado = None (não grava). Vai pro projeto.json -> "sem_estilo" como as outras escolhas.
            "sem_estilo": __import__("sem_estilo").do_plano(pl),
            # glow (cartão Efeitos da legenda, 2026-11-19): marcado nos opcionais do estilo marcado -> projeto.json "glow"
            "glow": True if "glow" in _opcionais(pl) else None,
            # logo da marca (opcional da lista única, 2026-12-05) -> projeto.json "logo" (config.usa_logo)
            "logo": True if "logo" in _opcionais(pl) else None,
            # divisão da legenda (Estilo da legenda, 2026-11-19: agora também no Amanda 2 e no Shelby Sapp) -> "legenda_estilo"
            "legenda_estilo": _resposta(pl, "legenda_estilo"),
            # Com legenda · Sem legenda (2026-12-11): true = sem; false só quando o estilo marca "sem" e ela quis com
            # (sem a chave = o do estilo; config.sem_legenda)
            "sem_legenda": _sem_legenda(pl),
            # lugar e deslocamento da legenda (Amanda, 2026-12-01; config.mover_bloco_legenda): "acima" (sem = embaixo do queixo)
            # e a fração da altura (negativo = pra cima). Valem só nos estilos que deixam (config.tem_lugar_legenda)
            "legenda_lugar": "acima" if pl.get("legenda_lugar") == "acima" else None,
            "legenda_desloca": __import__("config").desloca_legenda(pl.get("legenda_desloca")) or None,
            # cartão Zooms (2026-11-19; "Sem zoom" em todo estilo, 2026-11-29): plano.zooms_din = {estilo: true (dinâmicos) |
            # false (o do estilo) | "sem"} -> "zooms_dinamicos" / "sem_zoom" (motor/zooms_dinamicos.py aplica os dois)
            "zooms_dinamicos": True if _zoom(pl) is True else None,   # "Com zoom" é o de fábrica sem gravar nada (2026-12-03)
            "sem_zoom": True if _zoom(pl) == "sem" else None,
            # Cortar respiros e pausas (2026-12-02): "nao" -> projeto.json "respiros": false (config.pausas_do_video)
            "respiros": False if _resposta(pl, "respiros") == "nao" else None}


def _zoom(pl):
    """a escolha do cartão Zooms no estilo marcado: True, "sem" ou None (o do estilo)."""
    if pl.get("sem_estilo"):
        return None
    est = escolhas_valendo(dict(pl, perguntas=[x for x in pl.get("perguntas") or [] if isinstance(x, dict)]))[0]
    v = (pl.get("zooms_din") or {}).get(est)
    return v if v is True or v == "sem" else None


def _resposta(pl, qid):
    """a resposta de uma pergunta do estilo marcado (None se não há a pergunta)."""
    pl = dict(pl or {}, perguntas=[x for x in (pl or {}).get("perguntas") or [] if isinstance(x, dict)])
    _, qs = escolhas_valendo(pl)
    q = next((x for x in qs if x.get("id") == qid), None)
    return (q or {}).get("resposta")


def _sem_legenda(pl):
    """a resposta da pergunta Legenda do estilo marcado, do jeito que vai pro projeto.json (None = a do estilo)."""
    pl = dict(pl or {}, perguntas=[x for x in (pl or {}).get("perguntas") or [] if isinstance(x, dict)])
    q = next((x for x in escolhas_valendo(pl)[1] if x.get("id") == "legenda"), None)
    r = (q or {}).get("resposta")
    return True if r == "sem" else False if r == "com" and (q or {}).get("fabrica") == "sem" else None


def _opcionais(pl):
    """as respostas do opcional do estilo marcado (lista de ids)."""
    pl = dict(pl or {}, perguntas=[x for x in (pl or {}).get("perguntas") or [] if isinstance(x, dict)])
    _, qs = escolhas_valendo(pl)
    q = next((x for x in qs if x.get("id") == "opcionais"), None)
    return list((q or {}).get("resposta") or [])


def _bordas(pl):
    """cantos escolhidos pro padrão marcado (plano.bordas = {padrão: "arredondada"|"reta"}); sem escolha = None."""
    b = pl.get("bordas")
    if not isinstance(b, dict):
        return None        # texto solto (gravação antiga) a página ignora: o motor também (2026-11-17, C0286 saía "retos")
    if True:
        pq = next((q for q in pl.get("perguntas") or [] if q.get("id") == "padrao"), None)
        b = b.get(pq.get("resposta")) if pq else (next(iter(b.values())) if len(b) == 1 else None)
    return b if b in ("arredondada", "reta") else None


def aprovacao_em_curso(d):
    """ela já aprovou as Escolhas e o pedido está aberto (esperando o chat ou o Claude trabalhando): nenhum passo do
    Claude apaga essa aprovação (Amanda, 2026-11-29: a aprovação sumia com os títulos ou a troca de estilo e o storyboard
    recusava; "ISSO NAO PODE ACONTECER")."""
    return any((p.get("tipo") or "").startswith("aprovar_escolhas") and p.get("estado") in ("esperando", "em_andamento")
               for p in (d.get("pedidos") or []))


def visual_igual(vis, pj):
    """o que ela escolheu (visual_do_plano) já está no projeto.json? (False é escolha, 0/""/{} não)"""
    vazio = lambda x: x is None or x == "" or x == {} or (type(x) in (int, float) and x == 0)
    return all((None if vazio(v) else v) == (None if vazio(pj.get(k)) else pj.get(k)) for k, v in vis.items())


def escolhas_valendo(plano):
    """Aba Escolhas com a escolha do padrão: as perguntas que dependem do padrão vêm uma vez pra cada padrão, com
    "padrao": "<id>". Valem só as do padrão marcado (e as sem "padrao"). Devolve (padrão marcado ou None, perguntas)."""
    qs = (plano or {}).get("perguntas", [])
    pq = next((q for q in qs if q.get("id") == "padrao"), None)
    escolhido = pq.get("resposta") if pq else None
    return escolhido, [q for q in qs if not q.get("padrao") or q.get("padrao") == escolhido]




def _editar(f):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import json_seguro
    return json_seguro.editar(f)


def _gravar(f, d):
    """grava o json de uma vez (arquivo temporário + troca): o servidor nunca lê um painel.json pela metade enquanto o
    motor grava (2026-11-19: o andamento do render passou a gravar durante a entrega)."""
    tmp = f + f".{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, f)


ESCOLHAS_SB = ("trocas", "sons", "zooms", "efeitos", "unir", "separar", "dividir", "desfazer_divisao")


def escolhas_aplicadas(projeto_dir):
    """as escolhas do storyboard (trocas, sons, zooms, efeitos, unir, separar, dividir) já gravadas no edicao.json vão pro
    histórico NA HORA em que o storyboard.py as aplica, numa gravação só, sob a trava (2026-12-03): antes iam só no fim,
    no marcar; se o storyboard parava no meio (ou rodava com --atualizar, que não marca), a próxima rodada aplicava de
    novo com a numeração nova dos quadros, em quadros errados."""
    import json_seguro
    fp = os.path.join(projeto_dir, "painel.json")
    if not os.path.exists(fp):
        return
    quando = time.strftime("%d/%m %H:%M")
    with json_seguro.editar(fp) as d:
        sb = d.get("storyboard") or {}
        for k in ESCOLHAS_SB:
            if sb.get(k):
                d.setdefault("historico", []).append({"etapa": f"storyboard-{k}", "quando": quando, "notas": sb[k]})
                sb[k] = [] if isinstance(sb[k], list) else {}


def marcar(projeto_dir, etapa, aviso="", conferir=None, manter_aprovacao=False):
    """conferir="o que falta conferir": publica a etapa mas a aba continua no cartão de espera ("Claude está conferindo…")
    até o Claude rodar `painel.py <pj> pronto` — logo antes de mandar no chat a mensagem com o que ela deve fazer
    (Amanda, 2026-11-11: nada liberado na página antes de estar pronto e com a mensagem no chat)."""
    if etapa not in ETAPAS:
        raise SystemExit(f"etapa desconhecida: {etapa} (use {', '.join(ETAPAS)})")
    f = os.path.join(projeto_dir, "painel.json")
    with _editar(f) as d:   # sob a trava entre programas; grava só se mudou (revisão de 2026-11-21)
        # manter_aprovacao (o preview.py aplicando as escolhas que ela aprovou): só registra as escolhas; a etapa, o aviso
        # e a espera da página continuam os do preview que está sendo montado (2026-11-30)
        if not manter_aprovacao:
            d.update({"etapa": etapa, "aviso": aviso, "quando": time.strftime("%d/%m %H:%M")})
            if etapa != "plano":
                d.pop("fundo", None)    # o "transcrevendo e cortando" é só das Escolhas: passou delas, acabou (2026-12-09)
        # a lista de vídeos (registro.json) acompanha a etapa sozinha — nunca fica "plano" com o vídeo já no preview
        if etapa in ("plano", "midias", "storyboard", "preview") and not manter_aprovacao:
            try:
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                import registro
                registro.etapa(os.path.basename(os.path.abspath(projeto_dir)), etapa)
            except Exception:
                pass
        if manter_aprovacao:
            pass
        elif conferir:   # pronta, mas o Claude ainda confere: a aba segue em espera até o "pronto"
            # já montou: os passos aparecem feitos e o atual é o último (conferir), nunca de volta no primeiro
            # (2026-11-17: a aba mostrava "Baixando as fotos" com o storyboard já pronto)
            d["trabalhando"] = {"aba": etapa, "texto": conferir, "tempo": "uns minutos", "desde": time.strftime("%H:%M"),
                                "passo": 99}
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
            if not pl.get("automatico") and not aprovacao_em_curso(d):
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
        for _k in ("unir", "separar", "dividir", "desfazer_divisao"):   # quadros que ela uniu, separou ou dividiu (2026-11-18,
            # 2026-12-02): já aplicados no edicao.json
            if etapa == "storyboard" and (d.get("storyboard") or {}).get(_k):
                d.setdefault("historico", []).append({"etapa": f"storyboard-{_k}", "quando": time.strftime("%d/%m %H:%M"),
                                                      "notas": d["storyboard"][_k]})
                d["storyboard"][_k] = []
        if etapa == "storyboard" and (d.get("storyboard") or {}).get("zooms"):   # zoom escolhido por ela: já aplicado
            d.setdefault("historico", []).append({"etapa": "storyboard-zoom", "quando": time.strftime("%d/%m %H:%M"),
                                                  "notas": d["storyboard"]["zooms"]})
            d["storyboard"]["zooms"] = {}
        if etapa == "storyboard" and (d.get("storyboard") or {}).get("efeitos"):  # efeito escolhido na fileira: já aplicado
            d.setdefault("historico", []).append({"etapa": "storyboard-efeitos", "quando": time.strftime("%d/%m %H:%M"),
                                                  "notas": d["storyboard"]["efeitos"]})
            d["storyboard"]["efeitos"] = {}
        for k in ("storyboard", "preview"):
            if etapa == k:
                e = d.setdefault(k, {})
                notas = e.get("notas")
                if notas:
                    d.setdefault("historico", []).append({"etapa": k, "quando": time.strftime("%d/%m %H:%M"), "notas": notas})
                e["notas"] = {} if k == "storyboard" else []
                if not (manter_aprovacao and k == "storyboard"):   # escolhas aplicadas com a aprovação dela (2026-11-30)
                    e["aprovado"] = None
    # a etapa foi publicada: o pedido confirmado no chat que levou até ela está atendido (motor/pedidos.py). Sem isso a
    # entrega (que publica pelo marcar, sem o "pronto") deixava a aba Preview parada em "O Claude começou" (2026-11-22)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import pedidos
    if not manter_aprovacao:
        pedidos.atender_etapa(projeto_dir, etapa)
    return d


def responder(projeto_dir, n, texto):
    """resposta do Claude no quadro n do storyboard (aparece no cartão, em cima das "Outras opções" novas)."""
    f = os.path.join(projeto_dir, "painel.json")
    with _editar(f) as d:   # sob a trava entre programas; grava só se mudou (revisão de 2026-11-21)
        d.setdefault("storyboard", {}).setdefault("respostas", {})[str(n)] = texto


def painel_responde(projeto_dir, porta=8787):
    """a página só mostra o que o chat diz se o painel (motor/servidor.py) estiver rodando (Amanda, 2026-11-29:
    "Novamente falta de sincronia entre o chat do Claude e a página..." — o painel tinha parado e a aba ficou em
    "Conferindo o vídeo" com o chat dizendo pronto). Desde 2026-12-01, também o painel ser DESTA pasta."""
    return pagina_no_ar(projeto_dir, porta=porta) is None


def pagina_no_ar(projeto_dir, aba=None, porta=8787):
    """None = a página dela mostra mesmo este vídeo (e a aba, se dada); senão, o problema em uma frase.
    Amanda, 2026-12-01: "você falou que a aba Escolhas já está aberta, mas não estava. Corrija isso nas suas regras do
    editor." — o painel na porta 8787 era o de OUTRA pasta do editor, e a página do vídeo saía em branco. Confere:
    (1) o painel responde; (2) é o desta pasta (/api/pasta); (3) o vídeo existe nele; (4) a aba já foi publicada."""
    import urllib.request
    raiz = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    slug = os.path.basename(os.path.abspath(projeto_dir))
    base = f"http://localhost:{porta}"
    try:
        pasta = json.loads(urllib.request.urlopen(base + "/api/pasta", timeout=3).read().decode("utf-8")).get("pasta")
    except urllib.error.HTTPError:
        pasta = "um painel que não diz a pasta"
    except Exception:
        return (f"o painel não está rodando na porta {porta}: subir `~/.video-skill/bin/python -I motor/servidor.py` "
                "em segundo plano, de dentro da pasta do editor, e conferir de novo")
    if not pasta or os.path.realpath(pasta) != raiz:
        return (f"o painel na porta {porta} é de outra pasta do editor ou antigo: {pasta}, por isso a página sai em branco: parar "
                f"ele (`lsof -ti tcp:{porta} -sTCP:LISTEN | xargs kill`), subir o desta pasta e conferir de novo")
    try:
        urllib.request.urlopen(f"{base}/api/video/{slug}/mudou", timeout=3)
    except Exception:
        return f"o painel desta pasta não acha o vídeo {slug} (a pasta projetos/{slug} existe?)"
    if aba:
        aba = {"escolhas": "plano", "mídias": "midias"}.get(aba.lower(), aba.lower())
        if aba not in ETAPAS:
            return f"aba desconhecida: {aba} (use escolhas, {', '.join(ETAPAS[1:])})"
        try:
            d = json.load(open(os.path.join(projeto_dir, "painel.json"), encoding="utf-8"))
        except Exception:
            d = {}
        if d.get("etapa") not in ETAPAS or ETAPAS.index(d["etapa"]) < ETAPAS.index(aba):
            return f"a aba {aba} ainda não foi publicada (a página está em {d.get('etapa') or 'nenhuma etapa'})"
        # pedido começado que ficou aberto: a página continua em "O Claude começou" por cima da aba pronta
        # (Amanda, 2026-12-01: "de novo descompasso entre o que o claude está falando no chat e o que aparece na página")
        presos = [p for p in d.get("pedidos") or [] if p.get("estado") == "em_andamento" and p.get("tipo") != "desistir"]
        if presos:
            return ("a página continua em \"O Claude começou\" (pedido " + ", ".join(f"{p.get('id')}: {p.get('tipo')}" for p in presos)
                    + " aberto): fechar com `pedidos.py <pj> atender <id>` e conferir de novo")
    return None


def trabalhando(projeto_dir, aba, texto, tempo="", passos=None, extra=None):
    """passos: as etapas do trabalho, em português claro (a página mostra uma lista com ✓ nas feitas, a atual girando e
    uma barra de progresso pelo tempo; Amanda, 2026-11-14: "mostrar que está trabalhando, de forma bonita e organizada").
    Sem passos, a página usa os de sempre daquela aba (video.html -> PASSOS_PADRAO). `painel.py <pj> passo <n>` avança."""
    if tempo in ("", "auto"):   # pela duração do vídeo (regras.minutos_etapa), nunca um número fixo
        tempo = tempo_etapa(projeto_dir, aba) or tempo
    f = os.path.join(projeto_dir, "painel.json")
    with _editar(f) as d:   # sob a trava entre programas; grava só se mudou (revisão de 2026-11-21)
        if texto:
            d["trabalhando"] = {"aba": aba, "texto": texto, "tempo": tempo, "desde": time.strftime("%H:%M"),
                                "desde_ts": int(time.time() * 1000)}
            if passos:
                d["trabalhando"]["passos"] = passos
            if extra:      # ex.: render da entrega: {"render": True, "aviso": {espaço livre e o que apagar}} (2026-11-19)
                d["trabalhando"].update(extra)
        else:
            d.pop("trabalhando", None)


# ANDAMENTO DA ENTREGA E O QUE SEGUE POR TRÁS (2026-11-19) ficam FORA do painel.json, em cache/andamento.json e
# cache/guardar.json: o painel.json faz a página se redesenhar inteira (a "versão" do vídeo) e o render grava o andamento a
# cada 10 s — a aba aberta (até o Ajuste fino) seria redesenhada a cada 10 s, com o vídeo dela recomeçando. O servidor
# junta os dois na resposta (painel.trabalhando.pct/tempo e painel.guardar) e a página troca só aquele pedaço da tela.
def _cache(projeto_dir, nome):
    os.makedirs(os.path.join(projeto_dir, "cache"), exist_ok=True)
    return os.path.join(projeto_dir, "cache", nome)


def progresso(projeto_dir, pct=None, tempo=None):
    """o render da entrega conta o quanto andou de verdade (2026-11-19: o "faltam 20" ficava parado 83 min): a barra usa a
    porcentagem e o tempo vira "faltam uns N min", medido pela velocidade real (regras.faltam_render)."""
    f = _cache(projeto_dir, "andamento.json")
    _gravar(f, {"pct": None if pct is None else round(float(pct), 1), "tempo": tempo or "", "ts": int(time.time() * 1000)})


def guardar(projeto_dir, item, texto, estado, detalhe=""):
    """o que segue por trás depois do vídeo final (2026-11-19, Amanda: "enquanto isso ele vai subindo ... pra não travar
    as coisas"): a aba Entrega mostra cada item (cópia de segurança, e nas clientes a subida pro Google Drive) com o
    estado ("fazendo" | "feito" | "erro") e o detalhe ("compactando", "subindo pro Google Drive"), sem travar nada."""
    f = _cache(projeto_dir, "guardar.json")
    try:
        g = json.load(open(f, encoding="utf-8"))
    except Exception:
        g = {"itens": []}
    it = next((x for x in g["itens"] if x.get("id") == item), None)
    if not it:
        it = {"id": item}; g["itens"].append(it)
    it.update({"texto": texto, "estado": estado, "detalhe": detalhe, "quando": time.strftime("%H:%M")})
    _gravar(f, g)


def zerar_entrega(projeto_dir):
    """entrega nova (inclusive a -v2): o andamento, a lista de por trás e o "baixado"/aprovação da entrega de antes saem,
    senão a página mostraria "✓ Baixado" e "guardada" de outro vídeo."""
    for n in ("andamento.json", "guardar.json"):
        try:
            os.remove(os.path.join(projeto_dir, "cache", n))
        except OSError:
            pass
    f = os.path.join(projeto_dir, "painel.json")
    with _editar(f) as d:   # sob a trava entre programas; grava só se mudou (revisão de 2026-11-21)
        e = d.get("entrega") or {}
        if e.get("baixado") or e.get("aprovado"):
            e.pop("baixado", None); e["aprovado"] = None
            d["entrega"] = e


def trabalho_vivo(pd, tb):
    """o "trabalhando" do painel.json com o andamento de verdade do render da entrega (cache/andamento.json, fora da
    "versão" da página; 2026-11-19). Entrega que morreu no meio (a trava sumiu há mais de 1 min) = None: a página e a
    lista nunca ficam presas em "fazendo o seu vídeo final"."""
    if not isinstance(tb, dict) or not tb.get("render"):
        return tb
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import trava as _tv
    if _tv.quem(pd) != "entrega" and time.time() * 1000 - (tb.get("desde_ts") or 0) > 60000:
        return None
    try:
        with open(os.path.join(pd, "cache", "andamento.json"), encoding="utf-8") as fh:
            an = json.load(fh)
    except (OSError, ValueError):
        an = {}
    return dict(tb, pct=an.get("pct"), tempo=an.get("tempo") or tb.get("tempo"))


def tempo_etapa(projeto_dir, aba):
    """"uns N min" da etapa (aba da página: midias, storyboard, preview, entrega; "cortar" = transcrever e cortar) pela
    duração deste vídeo. Sem duração conhecida, ""."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import regras, subprocess
    from config import Projeto, RAIZ
    try:
        P = Projeto(projeto_dir)
    except Exception:
        return ""
    # vídeo novo ainda não tem edicao.json (o preparar.py chama isto antes do plano): sem ele, só a gravação conta
    E = (P.edicao() or {}) if os.path.exists(P.path("edicao.json")) else {}
    dur = E.get("duracao")
    if not dur and os.path.exists(P.path("timeline.json")):
        dur = json.load(open(P.path("timeline.json"), encoding="utf-8")).get("duration")
    bruto_s = None
    from config import partes_da_gravacao, duracao_arquivo
    arqs = [b for b in partes_da_gravacao(P.p) if os.path.isfile(b)]     # gravação em partes: a soma de todas (2026-11-25)
    if aba == "cortar" and arqs:
        bruto_s = sum(duracao_arquivo(b) for b in arqs) or None
        dur = dur or (bruto_s or 0) * 0.3
    if not dur:
        return ""
    com = "narrado" if P.S.get("modo") == "narrado" else P.S.get("modo") != "caderno"   # a montagem é a mesma em todo estilo
    try:
        return regras.texto_minutos(regras.minutos_etapa(aba, float(dur), com, bruto_s))
    except ValueError:
        return ""


def minutos_etapas(projeto_dir):
    """minutos (inteiros) de cada etapa que se refaz quando ela mexe numa aba de antes (o aviso "Quero mexer em …" da
    página; Amanda, 2026-11-23), pela mesma conta das outras etapas (regras.minutos_etapa). Sem duração, {}."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import regras
    from config import Projeto
    try:
        P = Projeto(projeto_dir)
        E = P.edicao() or {}
        dur = float(E.get("duracao") or 0)
        if not dur:
            return {}
        com = "narrado" if P.S.get("modo") == "narrado" else P.S.get("modo") != "caderno"   # a montagem é a mesma em todo estilo
        return {k: regras.minutos_etapa(k, dur, com) for k in ("midias", "storyboard", "preview")}
    except Exception:  # noqa: BLE001 — o aviso só deixa de dizer os minutos
        return {}


def texto_fundo(texto):
    """a página já escreve "Claude está … · pode escolher" em volta do texto: o que vier com esse começo ou esse fim
    perde a parte repetida (conserto, 2026-12-09: a pílula dizia "Claude está está transcrevendo")."""
    t = re.sub(r"^\s*(claude\s+)?(est[áa]\s+)?", "", str(texto or ""), flags=re.I)
    return re.sub(r"\s*[·•-]\s*pode escolher\.?\s*$", "", t, flags=re.I).strip()


def fundo(projeto_dir, texto, tempo=""):
    """trabalho do Claude que NÃO trava a aba (Amanda, 2026-11-16: "o chat tem que sincronizar com o que ela vê"):
    ex. transcrever e cortar enquanto ela responde as Escolhas. A pílula diz "Claude está <texto> · pode escolher" e a
    aba mostra um aviso no topo de que ela pode ir escolhendo. Texto vazio tira o aviso — rodar assim que terminar."""
    if tempo == "auto":
        tempo = tempo_etapa(projeto_dir, "cortar")
    texto = texto_fundo(texto)
    f = os.path.join(projeto_dir, "painel.json")
    with _editar(f) as d:   # sob a trava entre programas; grava só se mudou (revisão de 2026-11-21)
        if texto:
            d["fundo"] = {"texto": texto, "tempo": tempo, "desde": time.strftime("%H:%M")}
        else:
            d.pop("fundo", None)


def titulo_escolhido(plano):
    """o título que vale nas Escolhas, pela mesma conta da página: o texto DELA em "Escrever o meu", nenhum em "Sem
    título", senão o da opção marcada. Devolve (texto, escrito_por_ela); ("", False) sem título."""
    q = next((q for q in (plano or {}).get("perguntas") or [] if isinstance(q, dict) and q.get("id") == "gancho"), None)
    if not q or q.get("resposta") in (None, "sem"):
        return "", False
    o = next((o for o in q.get("opcoes") or [] if isinstance(o, dict) and o.get("id") == q.get("resposta")), None)
    if not o:
        return "", False
    if o.get("escrever"):
        return (q.get("texto") or "").strip(), True
    t = (o.get("texto") or "").strip()
    return ("", False) if t.lower().startswith("sem t") else (t.strip("“”\""), False)


def titulo_a_aplicar(plano, titulo_atual, ja_teve_storyboard):
    """o título escolhido nas Escolhas entra sozinho no vídeo (2026-12-09)? Devolve (texto, escrito_por_ela, marcar):
    texto = o que pôr no vídeo (None = não mexer); marcar = gravar plano.titulo_aplicado. Vídeo que já passou do
    storyboard antes desta regra (sem a marca) fica como está; título que ela mudou no Ajuste fino depois nunca é trocado."""
    tit, dela = titulo_escolhido(plano)
    if not tit:
        return None, False, False
    aplicado = (plano or {}).get("titulo_aplicado")
    tem = (titulo_atual or "").strip()
    if aplicado is None and ja_teve_storyboard:          # vídeo de antes: nunca preenchido depois (decisão dela)
        return None, False, False
    if tem and aplicado is not None and tem != aplicado:  # ela mudou no Ajuste fino: vale o dela
        return None, False, False
    return (tit if tem != tit else None), dela, aplicado != tit


def video_cortado(projeto_dir):
    """o vídeo cortado de verdade existe (não o rascunho do 1º corte, cortes.py --rascunho)."""
    a = os.path.join(projeto_dir, "composicao", "assets")
    return os.path.exists(os.path.join(a, "aroll.mp4")) and not os.path.exists(os.path.join(a, "aroll.rascunho"))


def fundo_terminou(projeto_dir):
    """o aviso "transcrevendo e cortando" sai sozinho quando o trabalho que ele anuncia acabou: o vídeo cortado de verdade
    E os títulos sugeridos na aba (a aprovação espera os títulos, 2026-11-29). Em qualquer ordem: o respiros.py chama
    quando o vídeo fica pronto e o plano.py quando os títulos chegam (2026-12-09: o aviso ficava pra sempre quando o
    Claude não tirava, e o "Aprovar escolhas" ficava cinza esperando títulos que já tinham chegado)."""
    f = os.path.join(projeto_dir, "painel.json")
    if not os.path.exists(f) or not video_cortado(projeto_dir):
        return False
    with _editar(f) as d:
        tem_titulos = any(isinstance(q, dict) and q.get("id") == "gancho" for q in (d.get("plano") or {}).get("perguntas") or [])
        if not d.get("fundo") or not tem_titulos:
            return False
        d.pop("fundo", None)
    return True


def estilo_novo(projeto_dir, texto):
    """o Claude está criando um estilo novo com ela pelo chat (Amanda, 2026-11-18): a pílula diz "Claude está criando o seu
    estilo · siga no chat do Claude" e a aba Escolhas mostra o aviso de que os próximos passos chegam no chat. Não trava
    nada: o vídeo segue com o estilo marcado. Texto vazio tira o aviso (estilo pronto ou ela desistiu)."""
    f = os.path.join(projeto_dir, "painel.json")
    with _editar(f) as d:   # sob a trava entre programas; grava só se mudou (revisão de 2026-11-21)
        if texto:
            d["estilo_novo"] = {"texto": texto, "desde": time.strftime("%H:%M")}
        else:
            d.pop("estilo_novo", None)


def passo(projeto_dir, n):
    """marca em que passo do trabalho o Claude está (a página mostra ✓ nos anteriores e o atual girando)."""
    f = os.path.join(projeto_dir, "painel.json")
    with _editar(f) as d:   # sob a trava entre programas; grava só se mudou (revisão de 2026-11-21)
        if d.get("trabalhando"):
            d["trabalhando"]["passo"] = n


if __name__ == "__main__":
    if sys.argv[2] == "trabalhando":  # python motor/painel.py projetos/<slug> trabalhando <aba> "texto" "tempo" [--passos "a|b|c"]
        _ps = sys.argv[sys.argv.index("--passos") + 1].split("|") if "--passos" in sys.argv else None
        _ar = [a for i, a in enumerate(sys.argv) if a != "--passos" and (i == 0 or sys.argv[i - 1] != "--passos")]
        trabalhando(os.path.abspath(_ar[1]), _ar[3], _ar[4], _ar[5] if len(_ar) > 5 else "", _ps)
        print("página do vídeo: Claude", _ar[4]); sys.exit(0)
    if sys.argv[2] == "fundo":        # python motor/painel.py projetos/<slug> fundo "texto" "tempo"   (fundo "" = terminou)
        fundo(os.path.abspath(sys.argv[1]), sys.argv[3] if len(sys.argv) > 3 else "", sys.argv[4] if len(sys.argv) > 4 else "")
        print("página do vídeo:", ("Claude " + sys.argv[3] + " (sem travar)") if len(sys.argv) > 3 and sys.argv[3] else "aviso tirado"); sys.exit(0)
    if sys.argv[2] == "estilo-novo":  # python motor/painel.py projetos/<slug> estilo-novo "criando o seu estilo"  ("" = pronto)
        estilo_novo(os.path.abspath(sys.argv[1]), sys.argv[3] if len(sys.argv) > 3 else "")
        print("página do vídeo:", ("Claude " + sys.argv[3] + " · siga no chat") if len(sys.argv) > 3 and sys.argv[3] else "aviso do estilo novo tirado"); sys.exit(0)
    if sys.argv[2] == "conferir-pagina":   # python motor/painel.py projetos/<slug> conferir-pagina [aba]
        # ANTES de dizer a ela que uma aba está aberta, atualizada ou pronta (Amanda, 2026-12-01)
        _pb = pagina_no_ar(os.path.abspath(sys.argv[1]), sys.argv[3] if len(sys.argv) > 3 else None)
        if _pb:
            sys.exit("PARADO: " + _pb + ". Não dizer a ela que a página está aberta antes de resolver.")
        print(f"OK: a página http://localhost:8787/video/{os.path.basename(os.path.abspath(sys.argv[1]))} é desta pasta e mostra"
              + (f" a aba {sys.argv[3]}" if len(sys.argv) > 3 else " o vídeo")); sys.exit(0)
    if sys.argv[2] == "passo":        # python motor/painel.py projetos/<slug> passo <n>  (0 = o primeiro)
        passo(os.path.abspath(sys.argv[1]), int(sys.argv[3])); sys.exit(0)
    if sys.argv[2] == "pronto":
        # conferência automática com problema aberto: não libera (Amanda, 2026-11-12). O Claude resolve cada um;
        # se não tem conserto, explica à pessoa e libera com --mesmo-assim
        _cf = os.path.join(os.path.abspath(sys.argv[1]), "cache", "conferencia.json")
        # a conferência e os avisos são do storyboard e do preview: ao liberar as Escolhas ou as Mídias (comentário atendido)
        # nunca seguram a aba (2026-12-10, IMG_1252: a busca do comentário terminou e a aba Mídias ficou 19 min em "Estou
        # buscando", presa pela conferência do storyboard de antes)
        _trab0 = ((json.load(open(os.path.join(os.path.abspath(sys.argv[1]), "painel.json"), encoding="utf-8"))
                   if os.path.exists(os.path.join(os.path.abspath(sys.argv[1]), "painel.json")) else {}).get("trabalhando") or {}).get("aba")
        _so_montagem = _trab0 not in ("plano", "midias")
        if _so_montagem and os.path.exists(_cf) and "--mesmo-assim" not in sys.argv:
            _pb = json.load(open(_cf, encoding="utf-8")).get("problemas") or []
            if _pb:
                sys.exit(f"PARADO: a conferência automática achou {len(_pb)} problema(s) (cache/conferencia.json). "
                         "Resolver cada um; o que não tiver conserto, explicar à pessoa e liberar com --mesmo-assim.")
        # avisos do storyboard: repetido, técnico ou em excesso = defeito do motor, nunca vai pra ela (Amanda, 2026-11-14)
        _mj = os.path.join(os.path.abspath(sys.argv[1]), "storyboard", "momentos.json")
        if _so_montagem and os.path.exists(_mj) and "--mesmo-assim" not in sys.argv:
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
        if not painel_responde(sys.argv[1]):
            print("ATENÇÃO: o painel não está respondendo (a página dela não mostra isto): "
                  + (pagina_no_ar(os.path.abspath(sys.argv[1])) or "") + ". Antes da mensagem: resolver, rodar "
                  "`painel.py <pj> conferir-pagina <aba>` até dar OK; só então dizer que está pronto.")
        # a etapa ficou pronta: o pedido confirmado no chat que levou até ela está atendido (motor/pedidos.py)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import pedidos
        for _ab in {_era, _d.get("etapa")} - {None}:
            pedidos.atender_etapa(os.path.abspath(sys.argv[1]), _ab)
        _pb = _d.get("etapa") and pagina_no_ar(os.path.abspath(sys.argv[1]), _d["etapa"])
        if _pb and painel_responde(sys.argv[1]):   # a mesma conferência do conferir-pagina, já com a etapa (2026-12-01)
            print("ATENÇÃO: " + _pb + ". Não dizer a ela que está pronto antes de resolver.")
        if _era:   # um trabalho terminou e a etapa foi liberada: aviso do computador (Amanda, 2026-11-12)
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import avisar
            _nome = {"plano": "As escolhas", "midias": "As fotos e vídeos", "storyboard": "O storyboard", "preview": "O preview",
                     "entrega": "A entrega"}.get(_era, "A etapa")
            avisar.avisar("LOULOU Studios", f"{_nome} do {os.path.basename(os.path.abspath(sys.argv[1])).upper()} está pronto pra você")
        sys.exit(0)
    if sys.argv[2] == "resposta":     # python motor/painel.py projetos/<slug> resposta <nº do quadro> "texto"
        responder(os.path.abspath(sys.argv[1]), sys.argv[3], sys.argv[4])
        print("resposta no quadro", sys.argv[3])
        sys.exit(0)
    marcar(os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
    print("página do vídeo atualizada:", sys.argv[2])
