"""Monta a aba ESCOLHAS sozinha, logo que o vídeo é preparado (Amanda, 2026-11-11: a aba nunca fica vazia esperando).

Tudo o que não depende da fala sai aqui, na ordem da skill video-editor-editar (etapa 8):
padrão (miniatura de cada um, motor/padroes_escolha.py) → [gancho] → filtro de cada padrão (motor/filtros.py --padrao,
com os 5 s do vídeo dela rodando no celular) → música (faixas de _audio/musicas/) → efeitos sonoros (padrão com
audio.efeitos_sonoros) → fotos e vídeos → opcionais (padrao.json -> opcionais_escolha).

O gancho depende da transcrição: o Claude escreve 2–3 títulos e roda de novo com --gancho; as respostas que ela já
deu continuam marcadas (motor/plano.py guarda a resposta dela).

Uso: python motor/escolhas_iniciais.py projetos/<slug> [segundo] [--gancho "título 1" "título 2" "título 3"]
"""
import glob, json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ

M = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
ganchos = []
if "--gancho" in args:
    i = args.index("--gancho"); ganchos = [g for g in args[i + 1:] if g.strip()]; del args[i:]
pj = os.path.abspath(args[0])
seg = args[1:2]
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


# Tudo de uma vez (Amanda, 2026-11-11: a aba abre já completa, com os filtros e os 5 s dela rodando no celular).
def montar(filtros):
    qs = []
    if q_padrao:
        qs.append(q_padrao)
    if ganchos:
        qs.append({"id": "gancho", "titulo": "Título do começo", "explica": "aparece escrito nos primeiros segundos", "tipo": "um",
                   "opcoes": [{"id": chr(97 + k), "texto": g} for k, g in enumerate(ganchos[:3])]
                   + [{"id": "escrever", "texto": "✏️ Escrever o meu", "escrever": True}, {"id": "sem", "texto": "Sem título"}],
                   "resposta": "a"})
    for p in padroes:
        if filtros.get(p):
            q = filtros[p]
            if len(padroes) > 1:
                q["padrao"] = p
            qs.append(q)
    mus = sorted(f for f in os.listdir(os.path.join(RAIZ, "_audio", "musicas")) if f.lower().endswith((".mp3", ".wav", ".m4a"))) \
        if os.path.isdir(os.path.join(RAIZ, "_audio", "musicas")) else []
    qs.append({"id": "musica", "titulo": "Música", "tipo": "um",
               "explica": "toque no ▶ pra ouvir" if mus else "a pasta de músicas ainda está vazia",
               "opcoes": [{"id": "sem", "texto": "Sem música"}]
               + [{"id": f"m{k}", "texto": os.path.splitext(f)[0].replace("-", " ").replace("_", " "), "audio": f} for k, f in enumerate(mus)],
               "resposta": None if mus else "sem"})
    for p in padroes:
        if (S[p].get("audio") or {}).get("efeitos_sonoros"):
            q = {"id": "efeitos", "titulo": "Efeitos sonoros", "explica": "whoosh, pop e impacto nos momentos fortes", "tipo": "um",
                 "opcoes": [{"id": "sim", "texto": "Sim"}, {"id": "nao", "texto": "Não"}], "resposta": None}
            if len(padroes) > 1:
                q["padrao"] = p
            qs.append(q)
    for p in padroes:
        # estilo da legenda DENTRO do padrão (basico: blocos com 3 linhas, blocos com 2 linhas, simples). Só aparece no
        # padrão que tem legenda.variacoes; grava projeto.json -> "legenda_estilo" (Amanda, 2026-11-13: estilo é do padrão)
        leg = S[p].get("legenda") or {}
        if leg.get("variacoes"):
            q = {"id": "legenda_estilo", "titulo": "Estilo da legenda", "explica": "do jeito que as palavras aparecem", "tipo": "um",
                 "opcoes": [{"id": k, "texto": v.get("texto", k), "explica": v.get("explica", "")} for k, v in leg["variacoes"].items()],
                 "resposta": leg.get("estilo_padrao")}
            if len(padroes) > 1:
                q["padrao"] = p
            qs.append(q)
    qs.append({"id": "midias", "titulo": "Fotos e vídeos no seu vídeo?", "tipo": "um",
               "opcoes": [{"id": "sim", "texto": "Sim, busque pra mim"}, {"id": "nao", "texto": "Não, só eu falando"}], "resposta": None})
    for p in padroes:
        ops = S[p].get("opcionais_escolha") or []
        if ops:
            q = {"id": "opcionais", "titulo": "Opcionais", "explica": "pode marcar nenhum", "tipo": "varios", "opcoes": ops, "resposta": []}
            if len(padroes) > 1:
                q["padrao"] = p
            qs.append(q)
    return qs


def publicar(qs, aviso):
    arq = os.path.join(tempfile.mkdtemp(), "perguntas.json")
    json.dump(qs, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    subprocess.run([sys.executable, "-I", os.path.join(M, "plano.py"), pj, "perguntas", arq, aviso], check=True)


def todos_filtros():
    r = rodar_lista([os.path.join(M, "filtros.py"), pj] + seg + sum((["--padrao", p] for p in padroes), [])
                    + (["--evitar", " ".join(ganchos)] if ganchos else []))
    return dict(zip(padroes, r)) if len(padroes) > 1 and isinstance(r, list) else {padroes[0]: r}


with ThreadPoolExecutor(2) as ex:
    fq = ex.submit(rodar, [os.path.join(M, "padroes_escolha.py"), pj] + seg) if len(padroes) > 1 else None
    filtros = todos_filtros()
    q_padrao = fq.result() if fq else None
publicar(montar(filtros), "Chegaram as sugestões de título" if ganchos else "Escolhas prontas pra você")
