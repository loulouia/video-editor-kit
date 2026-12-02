"""Monta a aba ESCOLHAS sozinha, logo que o vídeo é preparado (Amanda, 2026-11-11: a aba nunca fica vazia esperando).

Tudo o que não depende da fala sai aqui, na ordem da skill video-editor-editar (etapa 8):
padrão (miniatura de cada um, motor/padroes_escolha.py) → [gancho] → filtro de cada padrão (motor/filtros.py --padrao,
com os 5 s do vídeo dela rodando no celular) → música (faixas de _audio/musicas/) → efeitos sonoros (todo
padrão; o narrado só se tiver audio.efeitos_sonoros) → fotos e vídeos → opcionais (padrao.json -> opcionais_escolha).

O gancho depende da transcrição: o Claude escreve 2–3 títulos e roda de novo com --gancho; as respostas que ela já
deu continuam marcadas (motor/plano.py guarda a resposta dela).

Uso: python motor/escolhas_iniciais.py projetos/<slug> [segundo] [--gancho "título 1" "título 2" "título 3"]
     [--automatico <estilo> [--midias sim|nao]]   Direto ao resultado (2026-11-29): as mesmas perguntas, já respondidas
     (o estilo, o 1º título sugerido, sem música, a escolha de fábrica de cada pergunta, opcionais nenhum, efeitos
     sonoros só se houver sons na biblioteca; fotos e vídeos = --midias, sim de fábrica), gravadas pelo plano.py automatico
"""
import glob, json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ

M = os.path.dirname(os.path.abspath(__file__))
ganchos, pj, seg, q_padrao = [], None, [], None
padroes = sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json")))
S = {p: json.load(open(os.path.join(RAIZ, "padroes", p, "padrao.json"), encoding="utf-8")) for p in padroes}


def rodar_lista(cmd):
    r = subprocess.run([sys.executable, "-I"] + cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    txt = r.stdout
    try:
        k = min(i for i in (txt.find("["), txt.find("{")) if i >= 0)
        return json.loads(txt[k:])
    except Exception:
        print(f"⚠️  filtros: {r.stderr.strip()[-200:]}")
        return None


def rodar(cmd):
    r = subprocess.run([sys.executable, "-I"] + cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    txt = r.stdout
    try:
        return json.loads(txt[txt.index("{"):])
    except Exception:
        print(f"⚠️  {' '.join(cmd[:1])}: {r.stderr.strip()[-200:]}")
        return None


def perguntas_estilo(p, Sp, filtro, multi=True):
    """as perguntas que dependem do estilo `p` (filtro, efeitos sonoros, estilo da legenda, opcionais). PORTA ÚNICA: a aba
    nova (montar) e o vídeo antigo que ganha um estilo novo (motor/estilos_em_dia.py) usam esta mesma função."""
    qs = []
    if filtro:
        q = dict(filtro)
        if multi:
            q["padrao"] = p
        qs.append(q)
    if (Sp.get("modo") != "narrado" or (Sp.get("audio") or {}).get("efeitos_sonoros")) and Sp.get("modo") != "caderno":   # todo padrão (2026-11-17); o caderno não tem sons
        q = {"id": "efeitos", "titulo": "Efeitos sonoros", "explica": "whoosh, pop e impacto nos momentos fortes", "tipo": "um",
             "opcoes": [{"id": "sim", "texto": "Sim"}, {"id": "nao", "texto": "Não"}], "resposta": None}
        if multi:
            q["padrao"] = p
        qs.append(q)
    # estilo da legenda DENTRO do padrão (basico: blocos com 3 linhas, blocos com 2 linhas, simples). Só aparece no
    # padrão que tem legenda.variacoes; grava projeto.json -> "legenda_estilo" (Amanda, 2026-11-13: estilo é do padrão)
    leg = Sp.get("legenda") or {}
    if leg.get("variacoes"):
        q = {"id": "legenda_estilo", "titulo": "Estilo da legenda", "explica": "do jeito que as palavras aparecem", "tipo": "um",
             "opcoes": [{"id": k, "texto": v.get("texto", k), "explica": v.get("explica", "")} for k, v in leg["variacoes"].items()],
             "resposta": leg.get("estilo_padrao")}
        if multi:
            q["padrao"] = p
        qs.append(q)
    ops = list(Sp.get("opcionais_escolha") or [])
    from config import tem_palavras_destaque, OPCAO_DESTAQUE, efeitos_legenda, OPCAO_GLOW, OPCAO_NEGATIVO
    # palavras em destaque e efeitos da legenda em todo estilo de cartão (2026-11-19): a opção entra se o estilo não tem
    _ef = efeitos_legenda(Sp)
    for _tem, _op in ((tem_palavras_destaque(Sp), OPCAO_DESTAQUE), (_ef["glow"], OPCAO_GLOW), (_ef["negativo"], OPCAO_NEGATIVO)):
        if _tem and not any(o.get("id") == _op["id"] for o in ops):
            ops.append(dict(_op))
    if ops:
        q = {"id": "opcionais", "titulo": "Opcionais", "explica": "pode marcar nenhum", "tipo": "varios", "opcoes": ops, "resposta": []}
        if multi:
            q["padrao"] = p
        qs.append(q)
    return qs


# Tudo de uma vez (Amanda, 2026-11-11: a aba abre já completa, com os filtros e os 5 s dela rodando no celular).
def montar(filtros):
    qs = []
    if q_padrao:
        qs.append(q_padrao)
    if not ganchos:   # rodada sem os títulos: a pergunta do título que já existe fica (2026-11-21: sumia inteira)
        try:
            _pl = json.load(open(os.path.join(pj, "painel.json"), encoding="utf-8")).get("plano") or {}
            _g = next((q for q in _pl.get("perguntas", []) if q.get("id") == "gancho"), None)
            if _g:
                qs.append(_g)
        except (OSError, ValueError):
            pass
    if ganchos:
        qs.append({"id": "gancho", "titulo": "Título do começo", "explica": "aparece escrito nos primeiros segundos", "tipo": "um",
                   "opcoes": [{"id": chr(97 + k), "texto": g} for k, g in enumerate(ganchos[:3])]
                   + [{"id": "escrever", "texto": "✏️ Escrever o meu", "escrever": True}, {"id": "sem", "texto": "Sem título"}],
                   "resposta": "a"})
    for p in padroes:
        qs += perguntas_estilo(p, S[p], filtros.get(p), len(padroes) > 1)
    # Sem música / Com música (Amanda, 2026-11-16): com música, a página mostra as faixas da biblioteca (▶ pra ouvir) e
    # "+ Enviar música"; a faixa escolhida fica em "arquivo" (nome em _audio/musicas/)
    qs.append({"id": "musica", "titulo": "Música", "tipo": "um",
               "explica": "com música: escolha uma da sua biblioteca ou envie a sua",
               "opcoes": [{"id": "sem", "texto": "Sem música"}, {"id": "com", "texto": "Com música"}],
               "resposta": None})
    # Cortar respiros e pausas (Amanda, 2026-12-02: liga/desliga, em todo estilo): Não = a fala natural (config.pausas_do_video)
    qs.append({"id": "respiros", "titulo": "Cortar respiros e pausas?", "tipo": "um",
               "explica": "Não: ficam os respiros e as pausas curtas, e a fala soa natural; só os silêncios longos saem",
               "opcoes": [{"id": "sim", "texto": "Sim, fala corrida"}, {"id": "nao", "texto": "Não, fala natural"}], "resposta": "sim"})
    qs.append({"id": "midias", "titulo": "Fotos e vídeos no seu vídeo?", "tipo": "um",
               "opcoes": [{"id": "sim", "texto": "Sim, busque pra mim"}, {"id": "nao", "texto": "Não, só eu falando"}], "resposta": None})
    return qs


def publicar(qs, aviso, cmd="perguntas"):
    arq = os.path.join(tempfile.mkdtemp(), "perguntas.json")
    json.dump(qs, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    subprocess.run([sys.executable, "-I", os.path.join(M, "plano.py"), pj, cmd, arq, aviso], check=True)


def responder(qs, estilo, midias):
    """Direto ao resultado: cada pergunta com a resposta que o Claude escolhe sozinho (nunca tela verde nem música)."""
    import efeitos_sonoros
    from config import audio_de
    sons = efeitos_sonoros.arquivos((audio_de(S[estilo]).get("efeitos_sonoros") or {}).get("biblioteca", "_audio/efeitos"))
    fixas = {"padrao": estilo, "musica": "sem", "midias": midias, "efeitos": "sim" if sons else "nao"}
    for q in qs:
        if q["id"] in fixas:
            q["resposta"] = fixas[q["id"]]
        elif q.get("tipo") == "um" and q.get("resposta") is None and q.get("opcoes"):
            q["resposta"] = q["opcoes"][0]["id"]
    return qs


def todos_filtros():
    r = rodar_lista([os.path.join(M, "filtros.py"), pj] + seg + sum((["--padrao", p] for p in padroes), [])
                    + (["--evitar", " ".join(ganchos)] if ganchos else []))
    return dict(zip(padroes, r)) if len(padroes) > 1 and isinstance(r, list) else {padroes[0]: r}


if __name__ == "__main__":
  args = sys.argv[1:]
  auto, midias = None, "sim"
  if "--midias" in args:
      i = args.index("--midias"); midias = args[i + 1]; del args[i:i + 2]
  if "--automatico" in args:
      i = args.index("--automatico"); auto = args[i + 1]; del args[i:i + 2]
      if auto not in padroes or midias not in ("sim", "nao"):
          sys.exit(f"estilo {auto} não existe aqui, ou --midias não é sim/nao")
  if "--gancho" in args:
      i = args.index("--gancho"); ganchos = [g for g in args[i + 1:] if g.strip()]; del args[i:]
  pj = os.path.abspath(args[0])
  seg = args[1:2]
  with ThreadPoolExecutor(2) as ex:
      fq = ex.submit(rodar, [os.path.join(M, "padroes_escolha.py"), pj] + seg) if len(padroes) > 1 else None
      filtros = todos_filtros()
      q_padrao = fq.result() if fq else None
  if auto:
      publicar(responder(montar(filtros), auto, midias), "Escolhas decididas automaticamente", "automatico")
  else:
      publicar(montar(filtros), "Chegaram as sugestões de título" if ganchos else "Escolhas prontas pra você")
