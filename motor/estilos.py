"""ESTILOS DA PESSOA (Amanda, 2026-11-18). Dois tipos, os dois guardados onde a atualização do editor nunca mexe:

1) "Salvar minhas escolhas como estilo" (aba Escolhas): um ESTILO SALVO = um dos estilos prontos (a base) + as escolhas
   dela (filtro, efeitos, estilo e tamanho da legenda, opcionais, cores, fonte, grossura, itálico, maiúsculas, movimento,
   cantos, velocidade da fala). Fica em marcas/<marca>/estilos.json. O motor não muda nada: ao escolher o estilo salvo, a página marca a base
   e as escolhas dele, e o vídeo grava tudo como sempre gravou. Toda melhoria da autora na base chega sozinha.
   O título do começo, a música e as fotos e vídeos são conteúdo de cada vídeo: nunca entram no estilo.

2) "Criar meu próprio estilo" (do zero ou partindo de um pronto, pelo /video-editor-novo-padrao): um estilo completo em
   padroes/meu-<nome>/ quando quem cria NÃO é a autora. O atualizador das clientes só troca os estilos que vêm no pacote,
   e nenhum da autora começa com "meu-", então ele nunca é tocado. A autora cria os dela em padroes/<nome>/ (sem "meu-").

Uso (o Claude e o servidor):
  python motor/estilos.py listar <marca>                    estilos salvos da marca (JSON)
  python motor/estilos.py salvar <slug do vídeo> "<nome>"   salva as escolhas de agora do vídeo como estilo
  python motor/estilos.py renomear <marca> <id> "<nome>"
  python motor/estilos.py apagar <marca> <id>
  python motor/estilos.py autora                            esta pasta é a da autora? (sim/não)
  python motor/estilos.py nome-meu "<nome>"                 a pasta que um estilo próprio da pessoa recebe (meu-<nome>)
  python motor/estilos.py em-uso <estilo>                   vídeos em andamento que usam esse estilo
  python motor/estilos.py apagar-meu <estilo>               manda padroes/meu-<nome>/ pra Lixeira (recusa se em uso)
"""
import datetime, json, os, re, sys, threading, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ

# o que entra num estilo salvo: as perguntas de cada estilo (as que têm "padrao") e o visual do vídeo.
# Nunca: gancho (título do começo), música e fotos e vídeos (conteúdo de cada vídeo).
PERGUNTAS_FORA = {"padrao", "gancho", "musica", "midias"}
VISUAL = ("cores", "fonte_marca", "fonte_peso_delta", "fonte_italico", "fonte_caixa", "legenda_escala", "movimento",
          "titulo_escala", "titulo_peso_delta")     # tamanho e grossura do título (2026-12-09)
PREFIXO_MEU = "meu-"
NOME_MAX = 40
_LOCK = threading.RLock()


def _ler(f, padrao=None):
    try:
        with open(f, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return padrao


def _gravar(f, d):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + ".parte", "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=2)
    os.replace(f + ".parte", f)


def slug(nome):
    s = unicodedata.normalize("NFKD", str(nome or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40] or "estilo"


def limpar_nome(nome):
    n = re.sub(r"\s+", " ", str(nome or "")).strip()[:NOME_MAX]
    if not n:
        raise ValueError("dê um nome pro estilo")
    return n


def arquivo(marca):
    if not marca or "/" in marca or "\\" in marca or marca.startswith("."):
        raise ValueError("marca inválida")
    return os.path.join(RAIZ, "marcas", marca, "estilos.json")


def existe_padrao(pid):
    return bool(pid) and os.path.isfile(os.path.join(RAIZ, "padroes", pid, "padrao.json"))


def do_plano(plano):
    """as escolhas de agora da aba Escolhas, do jeito que vão pro estilo salvo: {base, respostas, visual, bordas}."""
    pl = plano or {}
    qs = pl.get("perguntas") or []
    base = next((q.get("resposta") for q in qs if q.get("id") == "padrao"), None)
    if not base:
        raise ValueError("escolha um estilo antes de salvar")
    respostas = {}
    for q in qs:
        if q.get("id") in PERGUNTAS_FORA or (q.get("padrao") and q.get("padrao") != base):
            continue
        if q.get("resposta") is not None:
            respostas[q["id"]] = q["resposta"]
    visual = {k: pl[k] for k in VISUAL if pl.get(k) is not None}
    vel = (pl.get("velocidade") or {}).get(base) if isinstance(pl.get("velocidade"), dict) else None
    if isinstance(vel, (int, float)):
        visual["velocidade"] = vel      # velocidade da fala escolhida pra esse estilo (2026-11-18)
    b = pl.get("bordas")
    bordas = b.get(base) if isinstance(b, dict) and b.get(base) in ("arredondada", "reta") else None
    return {"base": base, "respostas": respostas, "visual": visual, "bordas": bordas}


def listar(marca):
    """os estilos salvos da marca, cada um com "ok" = a base ainda existe (se a autora tirou, ele aparece apagado)."""
    d = _ler(arquivo(marca), {}) or {}
    out = []
    for e in d.get("estilos") or []:
        if not isinstance(e, dict) or not e.get("id"):
            continue
        out.append({**e, "ok": existe_padrao(e.get("base"))})
    return out


def nome_automatico(marca, lst):
    """o nome do estilo salvo sai sozinho (Amanda, 2026-11-19): "<nome da marca> 1", "2", "3"… o primeiro livre."""
    m = _ler(os.path.join(RAIZ, "marcas", marca, "marca.json"), {}) or {}
    base = re.sub(r"\s+", " ", str(m.get("nome") or marca or "Meu estilo")).strip()[:NOME_MAX - 4] or "Meu estilo"
    usados = {(e.get("nome") or "").strip().lower() for e in lst}
    n = 1
    while f"{base} {n}".lower() in usados:
        n += 1
    return f"{base} {n}"


def salvar(marca, nome, plano, de_video=None):
    if str(nome or "").strip():
        nome = limpar_nome(nome)
    else:
        with _LOCK:
            nome = nome_automatico(marca, (_ler(arquivo(marca), {}) or {}).get("estilos") or [])
    esc = do_plano(plano)
    if not existe_padrao(esc["base"]):
        raise ValueError("o estilo de base não existe mais")
    with _LOCK:
        f = arquivo(marca)
        d = _ler(f, {}) or {}
        lst = d.setdefault("estilos", [])
        if any((e.get("nome") or "").strip().lower() == nome.lower() for e in lst):
            raise ValueError(f"você já tem um estilo chamado “{nome}”: escolha outro nome")
        ids = {e.get("id") for e in lst}
        i, n = slug(nome), 2
        while i in ids:
            i, n = f"{slug(nome)}-{n}", n + 1
        novo = {"id": i, "nome": nome, **esc, "criado_em": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                "de_video": de_video}
        lst.append(novo)
        _gravar(f, d)
    return {**novo, "ok": True}


def atualizar(marca, eid, plano):
    """troca as escolhas de um estilo salvo pelas de agora (mesmo nome)."""
    esc = do_plano(plano)
    with _LOCK:
        f = arquivo(marca)
        d = _ler(f, {}) or {}
        e = next((x for x in d.get("estilos") or [] if x.get("id") == eid), None)
        if not e:
            raise ValueError("estilo não encontrado")
        e.update(esc, atualizado_em=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
        _gravar(f, d)
    return {**e, "ok": existe_padrao(e.get("base"))}


def renomear(marca, eid, nome):
    nome = limpar_nome(nome)
    with _LOCK:
        f = arquivo(marca)
        d = _ler(f, {}) or {}
        lst = d.get("estilos") or []
        e = next((x for x in lst if x.get("id") == eid), None)
        if not e:
            raise ValueError("estilo não encontrado")
        if any(x is not e and (x.get("nome") or "").strip().lower() == nome.lower() for x in lst):
            raise ValueError(f"você já tem um estilo chamado “{nome}”")
        e["nome"] = nome          # o id fica: os vídeos que partiram dele continuam ligados a ele
        _gravar(f, d)
    return e


def apagar(marca, eid):
    """tira o estilo salvo da lista. Os vídeos que já usaram continuam iguais (cada um tem a cópia das escolhas)."""
    with _LOCK:
        f = arquivo(marca)
        d = _ler(f, {}) or {}
        lst = d.get("estilos") or []
        e = next((x for x in lst if x.get("id") == eid), None)
        if not e:
            raise ValueError("estilo não encontrado")
        lst.remove(e)
        d.setdefault("apagados", []).append({**e, "apagado_em": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")})
        d["apagados"] = d["apagados"][-20:]      # dá pra recuperar pelo chat
        _gravar(f, d)
    return {"id": eid}


# ---------- estilos próprios completos (padroes/meu-<nome>/) ----------

def autora():
    """a pasta da autora (Amanda): o marcador .autora (nunca vai pros clientes).
    É ela quem cria os estilos oficiais em padroes/<nome>/; qualquer outra pessoa cria em padroes/meu-<nome>/."""
    # só o marcador (2026-11-18): a pasta da autora não tem .git próprio (o histórico fica na pasta de cima) e uma cliente
    # pode ter .git e uma marca com o mesmo nome — o marcador nunca vai no pacote (levar-pro-cliente recusa)
    return os.path.isfile(os.path.join(RAIZ, ".autora"))


def nome_meu(nome):
    """a pasta de um estilo próprio de quem não é a autora: meu-<nome>, sem repetir uma que já existe."""
    base = PREFIXO_MEU + slug(nome).removeprefix(PREFIXO_MEU)
    i, n = base, 2
    while os.path.exists(os.path.join(RAIZ, "padroes", i)):
        i, n = f"{base}-{n}", n + 1
    return i


def e_meu(pid):
    return str(pid or "").startswith(PREFIXO_MEU)


def em_uso(pid):
    """vídeos ainda não entregues que usam esse estilo (o projeto.json ou a escolha marcada na aba Escolhas)."""
    pr = os.path.join(RAIZ, "projetos")
    usam = []
    for s in sorted(os.listdir(pr)) if os.path.isdir(pr) else []:
        pj = _ler(os.path.join(pr, s, "projeto.json"))
        if not pj or pj.get("entregas"):
            continue
        pl = (_ler(os.path.join(pr, s, "painel.json"), {}) or {}).get("plano") or {}
        marcado = next((q.get("resposta") for q in pl.get("perguntas") or [] if q.get("id") == "padrao"), None)
        if pid in (pj.get("padrao"), marcado):
            usam.append(s)
    return usam


def apagar_meu(pid):
    if not e_meu(pid):
        raise ValueError("só os estilos criados por você (meu-…) podem ser apagados por aqui")
    pasta = os.path.join(RAIZ, "padroes", pid)
    if not os.path.isfile(os.path.join(pasta, "padrao.json")):
        raise ValueError("estilo não encontrado")
    usam = em_uso(pid)
    if usam:
        raise RuntimeError("esse estilo está sendo usado em vídeo que ainda não foi entregue: " + ", ".join(usam))
    import abandonar
    return {"foi": abandonar.lixeira(pasta, f"{pid} (estilo do editor)")}


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if a[:1] == ["listar"] and len(a) == 2:
            print(json.dumps(listar(a[1]), ensure_ascii=False, indent=1))
        elif a[:1] == ["salvar"] and len(a) == 3:
            pd = os.path.join(RAIZ, "projetos", a[1])
            pj = _ler(os.path.join(pd, "projeto.json")) or {}
            pl = (_ler(os.path.join(pd, "painel.json"), {}) or {}).get("plano")
            print(json.dumps(salvar(pj.get("marca"), a[2], pl, a[1]), ensure_ascii=False, indent=1))
        elif a[:1] == ["renomear"] and len(a) == 4:
            print(json.dumps(renomear(a[1], a[2], a[3]), ensure_ascii=False))
        elif a[:1] == ["apagar"] and len(a) == 3:
            print(json.dumps(apagar(a[1], a[2]), ensure_ascii=False))
        elif a == ["autora"]:
            print("sim" if autora() else "não")
        elif a[:1] == ["nome-meu"] and len(a) == 2:
            print(nome_meu(a[1]))
        elif a[:1] == ["em-uso"] and len(a) == 2:
            print(json.dumps(em_uso(a[1]), ensure_ascii=False))
        elif a[:1] == ["apagar-meu"] and len(a) == 2:
            print(json.dumps(apagar_meu(a[1]), ensure_ascii=False))
        else:
            sys.exit(__doc__)
    except (ValueError, RuntimeError) as e:
        sys.exit(str(e))
