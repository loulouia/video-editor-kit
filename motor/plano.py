"""Aba ESCOLHAS da página do vídeo (antes "Plano"; as escolhas dela: gancho, fonte, música, efeitos, fotos e vídeos,
opcionais — ids e ordem na skill video-editor-editar, etapa 8; opção com "escrever": true abre um campo de texto que
fica em "texto"; opção com "fonte" aparece escrita nela; o plano detalhado fica em "Ver o plano completo").
Aba Escolhas da página do vídeo (http://localhost:8787/video/<slug>; no painel.json, a chave "plano"): perguntas, respostas e comentários.

A tabela do plano vem do edicao.json ("trechos"). As perguntas ficam em painel.json -> "plano" e aparecem na aba,
sempre nesta ordem: 1. gancho, 2. música, 3. opcionais do padrão escolhido (no amanda-dinamico, a "Tela verde"
é um deles). Ela responde, comenta cada linha (e um comentário geral), escolhe onde fica nos trechos de tela verde
e clica em "Aprovar escolhas" (ou "Enviar comentários"). O Claude lê com `ler` e aplica no edicao.json.

Pergunta: {"id": "gancho", "titulo": "Gancho (primeiros segundos)", "explica": "uma linha",
           "tipo": "um" (uma opção) | "varios" (caixinhas, pode nenhuma),
           "opcoes": [{"id": "a", "texto": "...", "explica": "...", "audio": "faixa.mp3" (em _audio/musicas/, toca na aba)}],
           "resposta": null | "a" | ["x", "y"]}
Só entram as perguntas que valem pro vídeo e só os opcionais do padrão dele (nunca um opcional de outro padrão).

ESCOLHA DO PADRÃO (passo a passo, desde 2026-11-10): a 1ª pergunta é "padrao" (motor/padroes_escolha.py imprime pronta,
com a miniatura do vídeo dela em cada padrão). As perguntas que dependem do padrão (filtro, fonte, efeitos, opcionais)
vão UMA VEZ PRA CADA PADRÃO, cada uma com "padrao": "<id>"; a página só mostra as do padrão marcado, e as respostas de
cada padrão ficam guardadas (trocou e voltou, continua marcado). Gancho, música e fotos e vídeos não têm "padrao"
(valem pra todos). `ler` mostra só as do padrão escolhido; se ele for outro que o do projeto, rodar `padrao`.

Uso:
  python motor/plano.py projetos/<slug> perguntas <perguntas.json> "aviso"   plano novo na aba (passo a passo);
        respostas já dadas a perguntas com o mesmo id e a mesma opção continuam marcadas (a dela vale mais que a sugestão)
  python motor/plano.py projetos/<slug> automatico <perguntas.json> "aviso"  direto ao resultado: perguntas já
        respondidas pelo Claude; a aba mostra "decidido automaticamente" e o plano já fica aprovado
  python motor/plano.py projetos/<slug> ler                                   o que ela respondeu, comentou e escolheu
  python motor/plano.py projetos/<slug> visual                                grava no projeto as cores e a fonte que ela
        escolheu (projeto.json -> "cores", "fonte_marca", "movimento"; o motor usa na legenda e no gancho)
  python motor/plano.py projetos/<slug> padrao                                grava no projeto o padrão que ela escolheu
        na aba (projeto.json + registro.json) e diz o que refazer
"""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from painel import marcar, escolhas_valendo, visual_do_plano, visual_igual

pj, cmd = os.path.abspath(sys.argv[1]), sys.argv[2]
fp = os.path.join(pj, "painel.json")
d = json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {}
fmt = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"

if cmd in ("perguntas", "automatico"):
    novas = json.load(open(sys.argv[3], encoding="utf-8"))
    aviso = sys.argv[4] if len(sys.argv) > 4 else "Plano pronto pra você ver"
    chave = lambda q: (q["id"], q.get("padrao"))       # a mesma pergunta em padrões diferentes é outra pergunta
    # o que ela respondeu NUNCA se perde quando as perguntas são reenviadas (revisão de 2026-11-21: o título sugerido
    # chegava depois da transcrição e apagava a aprovação, o título que ela escreveu, o subtítulo e a música)
    RESPOSTA = ("resposta", "texto", "subtitulo", "arquivo")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import json_seguro
    with json_seguro.editar(fp) as d:                  # sob a trava: a página e os outros scripts esperam a vez
        ja_tinha = bool((d.get("plano") or {}).get("perguntas"))
        antigas = {chave(q): q for q in (d.get("plano") or {}).get("perguntas", [])}
        for q in novas:
            ids = {o["id"] for o in q.get("opcoes", [])}
            velha = antigas.get(chave(q))
            if cmd == "perguntas" and velha:
                r = velha.get("resposta")
                if isinstance(r, list):                # várias: fica o que ainda existe (nunca descarta todas)
                    r = [x for x in r if x in ids]
                    if r or velha.get("resposta") == []:
                        q["resposta"] = r
                elif r is not None and r in ids:
                    q["resposta"] = r
                    # título sugerido que mudou de texto: o que ela escolheu continua, como "Escrever o meu"
                    tv = {o["id"]: o.get("texto") for o in velha.get("opcoes", [])}
                    tn = {o["id"]: o.get("texto") for o in q.get("opcoes", [])}
                    if q["id"] == "gancho" and r not in ("escrever", "sem") and tv.get(r) and tv.get(r) != tn.get(r) \
                            and "escrever" in ids:
                        q["resposta"], q["texto"] = "escrever", tv[r]
                for k in RESPOSTA[1:]:                 # o título que ela escreveu, o subtítulo, a faixa de música
                    if velha.get(k) not in (None, "") and k not in q:
                        q[k] = velha[k]
            if q.get("tipo") == "varios" and q.get("resposta") is None:
                q["resposta"] = []
        # pergunta que ela já respondeu e que não veio de novo (ex.: o título, numa rodada sem os títulos) fica
        for k, velha in antigas.items():
            if k not in {chave(q) for q in novas} and velha.get("resposta") not in (None, []) and velha["id"] == "gancho":
                novas.insert(1 if novas and novas[0]["id"] == "padrao" else 0, velha)
        pl = d.setdefault("plano", {})
        pl["perguntas"] = novas
        pl["automatico"] = cmd == "automatico"
        # só contam as perguntas que ela vê: as gerais e as do estilo marcado (as dos outros estilos ficam sem resposta
        # de propósito; antes contavam e todo reenvio tirava a aprovação, 2026-11-21)
        _est = next((q.get("resposta") for q in novas if q["id"] == "padrao"), None)
        _vale = [q for q in novas if not q.get("padrao") or q.get("padrao") == _est]
        tudo_respondido = all(q.get("resposta") not in (None,) for q in _vale if q.get("tipo") != "varios")
        # pergunta que ela ainda não viu (ex.: o título chegou depois de ela aprovar) pede o olho dela: a aprovação sai,
        # mas a etapa, os comentários e as outras respostas ficam
        tudo_respondido = tudo_respondido and all(chave(q) in antigas for q in _vale)
        if cmd == "automatico":
            pl["aprovado"] = "automático · " + time.strftime("%d/%m/%Y %H:%M")
        elif not (pl.get("aprovado") and tudo_respondido) and not __import__("painel").aprovacao_em_curso(d):
            pl["aprovado"] = None                       # só sai se apareceu pergunta nova sem resposta (e ela não aprovou ainda)
    if not ja_tinha:          # 1ª vez: publica a aba; reenviar NÃO volta a etapa nem tira os comentários dela
        marcar(pj, "plano", aviso)
    print("aba Escolhas atualizada:", len(novas), "pergunta(s)", "(automático)" if cmd == "automatico" else "")
    __import__("painel").fundo_terminou(pj)     # títulos chegaram: o aviso sai se o vídeo cortado já está pronto

elif cmd == "ler":
    pl = d.get("plano") or {}
    fe = os.path.join(pj, "edicao.json")      # nas Escolhas o plano detalhado ainda não existe (é montado depois)
    E = json.load(open(fe, encoding="utf-8")) if os.path.exists(fe) else {}
    tr = E.get("trechos", [])
    ap = pl.get("aprovado")
    print("APROVADO:" if ap and not str(ap).startswith("com comentários") else "COMENTÁRIOS ENVIADOS:" if ap else "AINDA NÃO ENVIADO", ap or "")
    if d.get("fundo") and __import__("painel").video_cortado(pj) and not any(q.get("id") == "gancho" for q in pl.get("perguntas") or []):
        print(f"⚠️  O VÍDEO JÁ ESTÁ CORTADO E OS TÍTULOS NÃO FORAM ENVIADOS: o botão de aprovar espera por eles. Rodar "
              f"`motor/escolhas_iniciais.py {sys.argv[1]} --gancho \"título 1\" \"título 2\" \"título 3\"`.")
    if pl.get("quer_estilo_proprio"):   # clicou em "Criar meu próprio estilo" (2026-11-18): perguntar no chat e seguir o /video-editor-novo-padrao
        print(f"⚠️  ELA QUER UM ESTILO PRÓPRIO (clicou em {pl['quer_estilo_proprio']}): perguntar no chat como ela quer e criar com /video-editor-novo-padrao")
    if pl.get("estilo_salvo"):   # partiu de um estilo salvo dela (motor/estilos.py, 2026-11-18): as escolhas já estão no plano
        print(f"- Partiu do estilo salvo dela: {pl['estilo_salvo']} (as escolhas abaixo já vieram dele)")
    escolhido, valendo = escolhas_valendo(pl)
    pj_padrao = json.load(open(os.path.join(pj, "projeto.json"), encoding="utf-8")).get("padrao")
    if escolhido and escolhido != pj_padrao:
        print(f"⚠️  PADRÃO TROCADO: ela escolheu {escolhido} (o projeto está com {pj_padrao}). Rodar "
              f"`motor/plano.py {sys.argv[1]} padrao` antes de montar o plano.")
    pjd = json.load(open(os.path.join(pj, "projeto.json"), encoding="utf-8"))
    vis = visual_do_plano(pl)
    if pl.get("perguntas"):
        c = vis["cores"] or {}
        print(f"- Cores: texto {c.get('texto') or 'do padrão'}, destaque {c.get('destaque') or 'igual ao texto'}")
        print(f"- Fonte: {vis['fonte_marca'] or 'do padrão'}")
        print(f"- Movimento do texto: {({'nenhum': 'Sem movimento', 'suave': 'Suave', 'palavra': 'Palavra a palavra', 'maquina': 'Máquina de escrever'}).get(vis['movimento'], vis['movimento'])}")
        print(f"- Tamanho da legenda: {round((vis['legenda_escala'] or 1) * 100)}% do padrão")
        _td = vis["titulo_peso_delta"] or 0
        print(f"- Título do começo: {round((vis['titulo_escala'] or 1) * 100)}% do tamanho do estilo · grossura só do título: "
              + ("a do estilo" if not _td else f"{_td:+d}"))
        if vis.get("sem_legenda"):    # Sem legenda (2026-12-11): o título do começo e o estilo da legenda não valem
            print("- Legenda: SEM LEGENDA (o vídeo sai sem legenda, título do começo, palavras grandes e texto atrás; "
                  "as legendas do plano continuam sendo feitas e ficam guardadas pra ela ligar de novo)")
        _dl = vis.get("legenda_desloca") or 0
        print(f"- Lugar da legenda: {'acima da cabeça' if vis.get('legenda_lugar') == 'acima' else 'embaixo do queixo'}"
              + (f" · {abs(round(_dl * 100))}% mais pra {'cima' if _dl < 0 else 'baixo'}" if _dl else ""))
        print(f"- Grossura da fonte: {'do padrão' if not vis['fonte_peso_delta'] else str(vis['fonte_peso_delta']) + ' a partir do padrão'}"
              f" · itálico: {'como o padrão' if vis['fonte_italico'] is None else 'sim' if vis['fonte_italico'] else 'não'}"
              f" · letras: {dict(normal='Abc', maiusculas='ABC', minusculas='abc').get(vis['fonte_caixa'], 'como o padrão')}")
        print(f"- Cantos das fotos e vídeos: {({'arredondada': 'arredondados', 'reta': 'retos'}).get(vis['bordas'], 'do padrão')}")
        if vis.get("sem_estilo"):     # sem estilo (2026-11-19): os três itens dela; o resto é o sistema (sem_estilo.BASE)
            import sem_estilo as _se
            _L = vis["sem_estilo"]; _o = _se.opcoes()
            _nj = {o["codigo"]: o["curto"] for o in _o["layouts"]}
            print(f"- SEM ESTILO (item por item; a legenda e o resto são os do sistema, {_se.BASE}, com as variáveis acima):"
                  f" zooms {'sim' if _L.get('zooms') is True else 'não' if _L.get('zooms') is False else '— falta'}"
                  f" · layout {_nj.get(_L.get('layout'), '— falta')}")
        # zooms e velocidade também aparecem (Amanda, 2026-12-01: ela trocou pra Zooms dinâmicos, o resumo não mostrava os
        # zooms, o Claude achou que nada tinha mudado e cancelou a aprovação dela)
        _z = vis.get("zooms_dinamicos") and "Zooms dinâmicos" or vis.get("sem_zoom") and "Sem zoom" or "o do estilo"
        print(f"- Zooms: {_z}")
        _vel = (pl.get("velocidade") or {}).get(escolhido) if isinstance(pl.get("velocidade"), dict) else None
        print(f"- Velocidade da fala: {str(_vel) + '×' if _vel else 'a do estilo'}")
        if not visual_igual(vis, pjd):
            _nomes = {"cores": "cores", "fonte_marca": "fonte", "movimento": "movimento do texto", "legenda_escala": "tamanho da legenda",
                      "titulo_escala": "tamanho do título", "titulo_peso_delta": "grossura do título",
                      "fonte_peso_delta": "grossura da fonte", "fonte_italico": "itálico", "fonte_caixa": "maiúsculas e minúsculas",
                      "bordas": "cantos das fotos", "sem_estilo": "sem estilo", "glow": "glow", "legenda_estilo": "estilo da legenda",
                      "zooms_dinamicos": "zooms", "sem_zoom": "zooms",
                      "legenda_lugar": "lugar da legenda", "legenda_desloca": "lugar da legenda", "sem_legenda": "com ou sem legenda"}
            _vz = lambda x: None if x is None or x == "" or x == {} or (type(x) in (int, float) and x == 0) else x
            _mud = sorted({_nomes.get(k, k) for k, v in vis.items() if _vz(v) != _vz(pjd.get(k))})
            print(f"⚠️  ESCOLHAS NOVAS desde a última montagem: {', '.join(_mud)} (CORES/FONTE/MOVIMENTO NOVOS). Rodar "
                  f"`motor/plano.py {sys.argv[1]} visual` (grava no projeto; o storyboard recusa sem isso) e refazer o que ele mandar. "
                  "Ela mudou algo: a aprovação dela vale, nunca cancelar.")
    for q in valendo:
        op = {o["id"]: o["texto"] for o in q.get("opcoes", [])}
        r = q.get("resposta")
        r = ", ".join(op.get(x, x) for x in r) or "nenhum" if isinstance(r, list) else op.get(r, "— sem resposta")
        if q.get("id") == "gancho" and any(o.get("escrever") and o.get("id") == q.get("resposta") for o in q.get("opcoes", [])):
            r = f"o que ela escreveu: \"{(q.get('texto') or '').strip()}\" (entra como ela escreveu)"    # nunca "Escrever o meu"
        if q.get("id") == "musica" and q.get("resposta") == "com":     # Com música (2026-11-16): a faixa escolhida/enviada
            r = f"{q['arquivo']}  (gravar em edicao.json -> musica: {{\"arquivo\": \"_audio/musicas/{q['arquivo']}\", \"confirmada\": true}})" \
                if q.get("arquivo") else "Com música — ainda sem faixa escolhida"
        print(f"- {q['titulo']}: {r}")
        if q.get("id") == "gancho" and q.get("subtitulo"):    # subtítulo (estilo Shelby Sapp, 2026-11-19)
            print(f"  subtítulo: {q['subtitulo']}  (gravar em edicao.json -> titulo.subtitulo; a colagem do título = 3 fotos do vídeo em titulo.colagem)")
    for i, n in sorted((pl.get("notas") or {}).items(), key=lambda x: int(x[0])):
        t = tr[int(i)] if int(i) < len(tr) else {}
        print(f"- comentário no trecho {i} ({fmt(t.get('de', 0))}–{fmt(t.get('ate', 0))}, {t.get('layout', '')}): {n}")
    if pl.get("geral"):
        print("- comentário geral:", pl["geral"])
    for i, p in sorted((pl.get("posicoes") or {}).items(), key=lambda x: int(x[0])):
        print(f"- posição no trecho {i}: {p}  (gravar em edicao.json -> trechos[{i}].posicao)")
elif cmd == "visual":
    pl = d.get("plano") or {}
    fpj = os.path.join(pj, "projeto.json")
    P = json.load(open(fpj, encoding="utf-8"))
    for chave, v in visual_do_plano(pl).items():
        if v is not None and v != "" and v != {}:
            P[chave] = v
        else:
            P.pop(chave, None)
    # velocidade da fala (2026-11-18): a escolhida na aba Escolhas, ou a sugerida pelo estilo (motor/velocidade.py)
    import velocidade
    _v_antes = P.get("aceleracao")
    # divisão da legenda mudou (Simples <-> Blocos): as legendas do edicao.json têm outro formato e precisam ser refeitas
    _le_antes = json.load(open(fpj, encoding="utf-8")).get("legenda_estilo")
    if (_le_antes or None) != (P.get("legenda_estilo") or None) and os.path.exists(os.path.join(pj, "edicao.json")):
        print(f"REFAZER LEGENDAS: a divisão da legenda mudou ({_le_antes or 'a do estilo'} → {P.get('legenda_estilo') or 'a do estilo'}). "
              f"Rodar motor/legendas.py {sys.argv[1]} --gravar (com os destaques revisados) e depois o storyboard.")
    # cortar respiros e pausas mudou com o vídeo já cortado (2026-12-02): o cortar_video.py deixa como ela escolheu
    _rs_antes = json.load(open(fpj, encoding="utf-8")).get("respiros")
    if (_rs_antes is False) != (P.get("respiros") is False) and os.path.exists(os.path.join(pj, "timeline.json")):
        print(f"REFAZER RESPIROS: {'fala natural' if P.get('respiros') is False else 'cortar pelo estilo'}. Rodar motor/cortar_video.py "
              f"{sys.argv[1]} respiros (na fala natural devolve as pausas curtas e tudo anda junto; com Sim corta de novo pelo "
              f"respiros.py) e depois o storyboard.")
    _v = velocidade.para_o_video(pj, pl, P.get("padrao")) if pl.get("perguntas") else None
    if _v is not None:
        P["aceleracao"] = _v
    json.dump(P, open(fpj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if _v is not None and (_v_antes is None or abs(float(_v_antes) - _v) > 0.001):
        _tl = os.path.join(pj, "timeline.json")
        if os.path.exists(_tl):
            print(f"REFAZER VELOCIDADE: {_v_antes}× → {_v}×. Refazer a partir do cortes.py (cortes.py --rascunho, respiros.py --aplicar, "
                  f"que faz o vídeo de verdade, e o que vem depois: CLAUDE.md → Ordem de dependência). Os cortes continuam os mesmos.")
        else:
            print(f"velocidade da fala: {_v}× (entra quando o cortes.py rodar)")
    print("cores:", P.get("cores") or "do padrão", "· fonte:", P.get("fonte_marca") or "do padrão", "· movimento:", P.get("movimento") or "nenhum",
          "· legenda:", f"{round((P.get('legenda_escala') or 1) * 100)}% do padrão",
          "· título:", f"{round((P.get('titulo_escala') or 1) * 100)}%, grossura {P.get('titulo_peso_delta') or 0:+d}",
          "· grossura:", f"{P.get('fonte_peso_delta') or 0:+d}", "· itálico:", {None: "como o padrão", True: "sim", False: "não"}[P.get("fonte_italico")],
          "· letras:", {"normal": "Abc", "maiusculas": "ABC", "minusculas": "abc"}.get(P.get("fonte_caixa"), "como o padrão"),
          "· cantos:", {"arredondada": "arredondados", "reta": "retos"}.get(P.get("bordas"), "do padrão"))
    print("REFAZER: storyboard (as legendas e o gancho saem na cor, na fonte e no movimento novos; o vídeo-base não muda;"
          " cantos das fotos novos refazem só os pedaços com mídia).")
elif cmd == "padrao":
    escolhido, _ = escolhas_valendo(d.get("plano"))
    if not escolhido:
        sys.exit("ela ainda não escolheu o padrão na aba Escolhas")
    if not os.path.isfile(os.path.join(os.path.dirname(os.path.dirname(pj)), "padroes", escolhido, "padrao.json")):
        sys.exit(f"o padrão {escolhido} não existe em padroes/")
    fpj = os.path.join(pj, "projeto.json")
    P = json.load(open(fpj, encoding="utf-8"))
    antes = P.get("padrao")
    if antes == escolhido:
        print(f"o projeto já está com o padrão {escolhido}: nada a refazer")
        sys.exit(0)
    P["padrao"] = escolhido
    P.pop("estilo_da_entrega", None)      # outro estilo escolhido: o da entrega reaberta não vale mais (2026-12-09)
    json.dump(P, open(fpj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from registro import carregar, salvar        # a lista "Meus vídeos" e o registro mostram o padrão novo
    r = carregar()
    for v in r.get("videos", []):
        if v.get("slug") == os.path.basename(pj):
            v["padrao"] = escolhido
    salvar(r)
    S = json.load(open(os.path.join(os.path.dirname(os.path.dirname(pj)), "padroes", escolhido, "padrao.json"), encoding="utf-8"))
    ac = S.get("aceleracao") or {}
    print(f"padrão do projeto: {antes} → {escolhido}")
    print(f"REFAZER: a velocidade é a da aba Escolhas pro {escolhido} — rodar motor/plano.py {sys.argv[1]} visual (grava a "
          f"velocidade pelo motor/velocidade.py) e o cortes.py de novo (os cortes continuam os mesmos). O plano detalhado, as "
          f"mídias e o storyboard já saem no padrão novo.")
    # trocou o estilo com o vídeo já montado (Amanda, 2026-12-01, no IMG_1252: Elegante → Amanda saiu sem palavra grande e
    # com o mapa do rosto da velocidade antiga): o passo a passo inteiro, sempre
    print("TROCA DE ESTILO — nesta ordem: (1) cortes.py <pj> <bruto> --rascunho SEM --manter-mapas (a velocidade mudou: o "
          "mapa do rosto e os recortes velhos têm que sair); (2) transcrever o vídeo cortado (transcrever.py <pj> "
          "composicao/assets/aroll.mp4 aroll) e reaplicar as correções de grafia já feitas (cache/aroll.words.antes-grafia.json "
          "× a transcrição corrigida); (3) respiros.py <pj> --aplicar; no estilo pelo tom, sincronizar.py; (4) legendas.py <pj> "
          "--gravar e, no estilo com legenda composta (o estilo Amanda), marcar as palavras grandes e médias (|1/|2; o "
          "storyboard recusa sem elas: config.falta_palavra_grande); (5) o plano do estilo novo no edicao.json (trechos), "
          "sem as escolhas do Ajuste fino do estilo de antes que apontam pra tempos ou legendas velhas (zooms_forcados, "
          "legendas_tempo, legendas_negativo, legendas_texto, palavras_chave de outro estilo) — guardar o edicao.json de antes "
          "em cache/; (6) storyboard.py. A versão de antes fica no Ajuste fino (Versão N) e o Desistir das mudanças volta tudo.")
else:
    sys.exit("comando: perguntas | automatico | ler | visual | padrao")
