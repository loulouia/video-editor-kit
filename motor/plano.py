"""Aba ESCOLHAS da página do vídeo (antes "Plano"; as escolhas dela: gancho, fonte, música, efeitos, fotos e vídeos,
opcionais — ids e ordem na skill video-editor-editar, etapa 8; opção com "escrever": true abre um campo de texto que
fica em "texto"; opção com "fonte" aparece escrita nela; o plano detalhado fica em "Ver o plano completo").
Aba PLANO da página do vídeo (http://localhost:8787/video/<slug>): perguntas, respostas e comentários do plano.

A tabela do plano vem do edicao.json ("trechos"). As perguntas ficam em painel.json -> "plano" e aparecem na aba,
sempre nesta ordem: 1. gancho, 2. música, 3. opcionais do padrão escolhido (no amanda-dinamico, a "Tela verde"
é um deles). Ela responde, comenta cada linha (e um comentário geral), escolhe onde fica nos trechos de tela verde
e clica em "Aprovar plano" (ou "Enviar comentários"). O Claude lê com `ler` e aplica no edicao.json.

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
from painel import marcar, escolhas_valendo, visual_do_plano

pj, cmd = os.path.abspath(sys.argv[1]), sys.argv[2]
fp = os.path.join(pj, "painel.json")
d = json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else {}
fmt = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"

if cmd in ("perguntas", "automatico"):
    novas = json.load(open(sys.argv[3], encoding="utf-8"))
    aviso = sys.argv[4] if len(sys.argv) > 4 else "Plano pronto pra você ver"
    chave = lambda q: (q["id"], q.get("padrao"))       # a mesma pergunta em padrões diferentes é outra pergunta
    antigas = {chave(q): q.get("resposta") for q in (d.get("plano") or {}).get("perguntas", [])}
    for q in novas:
        ids = {o["id"] for o in q.get("opcoes", [])}
        # o que ela já marcou vale mais que a sugestão nova (ex.: o padrão que ela escolheu, o filtro) — senão uma
        # pergunta reenviada apagaria a escolha dela
        if cmd == "perguntas" and chave(q) in antigas and antigas[chave(q)] not in (None, []):
            r = antigas[chave(q)]
            if (isinstance(r, list) and all(x in ids for x in r)) or r in ids:
                q["resposta"] = r
        if q.get("tipo") == "varios" and q.get("resposta") is None:
            q["resposta"] = []
    pl = d.setdefault("plano", {})
    pl["perguntas"] = novas
    pl["automatico"] = cmd == "automatico"
    pl["aprovado"] = ("automático · " + time.strftime("%d/%m/%Y %H:%M")) if cmd == "automatico" else None
    json.dump(d, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    marcar(pj, "plano", aviso)
    print("aba Plano atualizada:", len(novas), "pergunta(s)", "(automático)" if cmd == "automatico" else "")

elif cmd == "ler":
    pl = d.get("plano") or {}
    fe = os.path.join(pj, "edicao.json")      # nas Escolhas o plano detalhado ainda não existe (é montado depois)
    E = json.load(open(fe, encoding="utf-8")) if os.path.exists(fe) else {}
    tr = E.get("trechos", [])
    ap = pl.get("aprovado")
    print("APROVADO:" if ap and not str(ap).startswith("com comentários") else "COMENTÁRIOS ENVIADOS:" if ap else "AINDA NÃO ENVIADO", ap or "")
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
        if any(vis[k] != (pjd.get(k) or None) for k in vis):
            print(f"⚠️  CORES/FONTE/MOVIMENTO NOVOS: rodar `motor/plano.py {sys.argv[1]} visual` (grava no projeto; o storyboard recusa sem isso).")
    for q in valendo:
        op = {o["id"]: o["texto"] for o in q.get("opcoes", [])}
        r = q.get("resposta")
        r = ", ".join(op.get(x, x) for x in r) or "nenhum" if isinstance(r, list) else op.get(r, "— sem resposta")
        print(f"- {q['titulo']}: {r}")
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
        if v:
            P[chave] = v
        else:
            P.pop(chave, None)
    json.dump(P, open(fpj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("cores:", P.get("cores") or "do padrão", "· fonte:", P.get("fonte_marca") or "do padrão", "· movimento:", P.get("movimento") or "nenhum",
          "· legenda:", f"{round((P.get('legenda_escala') or 1) * 100)}% do padrão")
    print("REFAZER: storyboard (as legendas e o gancho saem na cor, na fonte e no movimento novos; o vídeo-base não muda).")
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
    print(f"REFAZER: a velocidade é do padrão — recalcular a aceleração com o {escolhido} (entre {ac.get('min')}× e "
          f"{ac.get('max')}×, alvo {ac.get('alvo_palavras_s')} palavras/s), gravar em projeto.json e rodar o cortes.py de novo "
          f"(os cortes continuam os mesmos). O plano detalhado, as mídias e o storyboard já saem no padrão novo.")
else:
    sys.exit("comando: perguntas | automatico | ler | visual | padrao")
