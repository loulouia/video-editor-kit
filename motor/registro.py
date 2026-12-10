"""Registro dos vídeos (registro.json na raiz): o que é novo, o que está em andamento, o que foi entregue.

Lista os brutos pelo motor/armazem.py: modo local = brutos/ no disco; modo Drive = brutos/ no Drive da pessoa (com o
ID do arquivo, que continua o mesmo se ela renomear). Identifica pelo ID (Drive), senão por nome + tamanho.
Só arquivos DIRETO em brutos/ são brutos.

Uso:
  python motor/registro.py                          → tabela de status
  python motor/registro.py --json                   → o mesmo, em JSON
  python motor/registro.py iniciar "<bruto>" <padrão> <marca>   → cria projetos/<slug>/ e registra
  python motor/registro.py iniciar "<1ª parte>" <padrão> <marca> --partes "<2ª>" "<3ª>"   → um vídeo só, gravado em partes, na ordem
  python motor/registro.py etapa <slug> <etapa>     → plano | storyboard | montagem | preview | entregue
  python motor/registro.py copiar "<caminho do vídeo>"   → copia pra brutos/ com o MESMO nome (Amanda, 2026-11-18)
"""
import datetime, json, os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ

ARQ = os.path.join(RAIZ, "registro.json")
VIDEO = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi")
SUSPEITO = re.compile(r"(?i)b[-_ ]?roll|broll|insert|insercao|inserção")
ICONE = {"novo": "● novo", "plano": "◐ plano", "storyboard": "◐ storyboard", "montagem": "◐ montagem",
         "preview": "◎ preview", "entregue": "✓ entregue", "abandonado": "✕ abandonado"}


def carregar():
    if os.path.exists(ARQ):
        r = json.load(open(ARQ, encoding="utf-8"))
        for v in r.get("videos", []):          # registros do editor antigo dos clientes: saida = "editados/<nome>"
            if isinstance(v.get("saida"), str) and v["saida"].startswith("editados/"):
                v["saida"] = v["saida"][len("editados/"):]
        return r
    return {"videos": []}


def salvar(r):
    json.dump(r, open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def slugify(nome):
    base = os.path.splitext(nome)[0]
    s = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "video"


def nome_em_brutos(origem, pasta, lista=None):
    """o nome que o vídeo dela ganha em brutos/: SEMPRE o mesmo nome do arquivo dela (Amanda, 2026-11-18: "não renomear
    o vídeo bruto que o usuário disponibilizar, a não ser que seja necessário por estar duplicado com outro arquivo").
    Já tem um arquivo com esse nome: o mesmo vídeo (mesmo tamanho) → usa o que está lá, sem copiar de novo; outro vídeo
    → o nome dela + " (2)", " (3)"… (a única mudança permitida). Devolve (nome, já_existe).
    `lista` = {nome: tamanho} dos vídeos da lista do editor (listar_brutos): um vídeo que está na lista e não está na
    pasta (2026-11-26) conta do mesmo jeito, pra um vídeo novo nunca ganhar o nome de outro vídeo que já existe."""
    nome = os.path.basename(origem)
    base, ext = os.path.splitext(nome)
    tam = os.path.getsize(origem)
    k = 1
    while True:
        cand = nome if k == 1 else f"{base} ({k}){ext}"
        alvo = os.path.join(pasta, cand)
        tams = [os.path.getsize(alvo)] if os.path.exists(alvo) else []
        if (lista or {}).get(cand) is not None:
            tams.append(lista[cand])
        if not tams:
            return cand, False
        if all(t == tam for t in tams):
            return cand, True
        k += 1


def copiar(origem):
    """copia o vídeo dela pra brutos/ (nunca move: o original fica onde está), com o nome dela."""
    import shutil
    pasta = os.path.join(RAIZ, "brutos")
    os.makedirs(pasta, exist_ok=True)
    try:        # os vídeos que a lista do editor já conhece, estejam ou não na pasta (2026-11-26)
        lista = {a["nome"]: a.get("tamanho") for a in listar_brutos()}
    except Exception:
        lista = {}
    nome, ja = nome_em_brutos(origem, pasta, lista)
    if not ja:
        shutil.copy2(origem, os.path.join(pasta, nome))
    return {"nome": nome, "ja_estava": ja, "nome_mudou": nome != os.path.basename(origem)}


def listar_brutos():
    import armazem
    return armazem.listar_brutos()


def achar(r, arq):
    vivos = [v for v in r["videos"] if v.get("etapa") != "abandonado"]     # o abandonado só conta se não há outro
    if arq.get("id"):                       # Drive: o ID do arquivo não muda quando a pessoa renomeia
        for v in vivos + [v for v in r["videos"] if v not in vivos]:
            if v.get("id") == arq["id"]:
                if v["bruto"] != arq["nome"]:
                    v["bruto_antes"] = v["bruto"]
                return v
    for v in vivos + [v for v in r["videos"] if v not in vivos]:
        if v["bruto"] == arq["nome"] and v.get("tamanho") == arq["tamanho"]:
            return v
    for v in vivos + [v for v in r["videos"] if v not in vivos]:
        if v.get("tamanho") == arq["tamanho"] and (v.get("data") or "")[:10] == (arq["data"] or "")[:10]:
            return v
    return None


def partes():
    """gravação dividida em vários arquivos (projeto.json -> "brutos", ex.: C0285 + C0286): cada arquivo aponta pro
    vídeo do projeto que o usa, pra nunca aparecer como "novo" depois de editado."""
    out = {}
    pasta = os.path.join(RAIZ, "projetos")
    for slug in os.listdir(pasta) if os.path.isdir(pasta) else []:
        f = os.path.join(pasta, slug, "projeto.json")
        if os.path.isfile(f):
            pj = json.load(open(f, encoding="utf-8"))
            for b in pj.get("brutos") or [pj.get("bruto")]:
                if b:
                    out.setdefault(b, slug)
    return out


def situacao():
    r = carregar()
    usados = partes()
    brutos = listar_brutos()
    linhas = []
    for a in brutos:
        v = achar(r, a)
        parte_de = None
        if v and v.get("etapa") == "abandonado" and a["nome"] in usados:   # abandonado num projeto, mas outro vivo usa (motor/abandonar.py)
            v = None
        if not v and a["nome"] in usados:     # parte de um vídeo dividido em arquivos, já usado num projeto
            v = next((x for x in r["videos"] if x["slug"] == usados[a["nome"]]), None)
            parte_de = usados[a["nome"]]
        linhas.append({"parte_de": parte_de, "bruto": a["nome"], "tamanho_mb": round(a["tamanho"] / 1e6, 1),
                       "etapa": v["etapa"] if v else "novo", "slug": v["slug"] if v else None,
                       "padrao": v.get("padrao") if v else None, "saida": v.get("saida") if v else None,
                       "suspeito_broll": bool(SUSPEITO.search(a["nome"]))})
    nomes_brutos = {a["nome"] for a in brutos}
    sumidos = [v for v in r["videos"] if v["bruto"] not in nomes_brutos and v["etapa"] not in ("entregue", "abandonado")]
    return linhas, sumidos


def iniciar(nome, padrao, marca, outras=()):
    """outras = as outras partes de um vídeo gravado em vários arquivos, na ordem (2026-11-25): viram projeto.json ->
    "brutos" = [nome, *outras], e cada uma aparece como "parte do vídeo …", nunca como vídeo novo."""
    r = carregar()
    arq = next((a for a in listar_brutos() if a["nome"] == nome), None)
    if not arq:
        sys.exit(f"'{nome}' não está em brutos/")
    for o in outras:
        if not any(a["nome"] == o for a in listar_brutos()):
            sys.exit(f"'{o}' não está em brutos/")
        if o in partes() or any(x["bruto"] == o and x.get("etapa") != "abandonado" for x in r["videos"]):
            sys.exit(f"'{o}' já é de outro vídeo")
    v = achar(r, arq)
    if v and v.get("etapa") == "abandonado":   # ela quis editar de novo um vídeo abandonado: começa do zero
        r["videos"] = [x for x in r["videos"] if not (x["bruto"] == nome and x.get("etapa") == "abandonado")]
        v = None
    if v:
        return v
    if nome in partes():   # já é parte de outro projeto: nunca criar um projeto novo por engano
        slug_ = partes()[nome]
        return next((x for x in r["videos"] if x["slug"] == slug_), {"slug": slug_, "bruto": nome, "etapa": "?"})
    slug, n = slugify(nome), 2
    while any(x["slug"] == slug for x in r["videos"]) or os.path.exists(os.path.join(RAIZ, "projetos", slug)):
        slug = f"{slugify(nome)}-{n}"; n += 1
    pj = os.path.join(RAIZ, "projetos", slug)
    os.makedirs(os.path.join(pj, "transcricao"), exist_ok=True)
    pjd = {"titulo": os.path.splitext(nome)[0], "padrao": padrao, "marca": marca, "bruto": nome,
           "aceleracao": None, "grading": None, "logo": None}
    if outras:
        pjd["brutos"] = [nome] + list(outras)
    json.dump(pjd, open(os.path.join(pj, "projeto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    v = {"bruto": nome, "tamanho": arq["tamanho"], "data": arq["data"], "slug": slug, **({"id": arq["id"]} if arq.get("id") else {}),
         "padrao": padrao, "marca": marca, "etapa": "plano", "inicio": datetime.date.today().isoformat()}
    r["videos"].append(v); salvar(r)
    return v


def etapa(slug, nova, **extra):
    r = carregar()
    v = next((x for x in r["videos"] if x["slug"].lower() == slug.lower()), None)   # a pasta pode vir com outra caixa (C0290 × c0290)
    if v is None:       # vídeo fora da lista (uma cópia de teste): nada a marcar (2026-12-09, a entrega avisava "StopIteration")
        return False
    v["etapa"] = nova; v.update(extra); salvar(r)
    return True


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "iniciar":
        print(json.dumps(iniciar(a[1], a[2], a[3], a[a.index("--partes") + 1:] if "--partes" in a else ()), ensure_ascii=False))
    elif a and a[0] == "copiar":
        print(json.dumps(copiar(a[1]), ensure_ascii=False))
    elif a and a[0] == "etapa":
        print("ok" if etapa(a[1], a[2]) else "vídeo fora da lista: nada marcado")
    else:
        linhas, sumidos = situacao()
        if "--json" in a:
            print(json.dumps({"brutos": linhas, "sumidos": sumidos}, ensure_ascii=False, indent=1))
        else:
            if not linhas:
                print("Nenhum vídeo em brutos/.")
            for l in linhas:
                extra = (f" → {l['saida']}" if l["saida"] else "") + (f" (parte do vídeo {l['parte_de']})" if l["parte_de"] else "")
                aviso = "   ⚠ nome parece de b-roll: confirmar" if l["suspeito_broll"] and l["etapa"] == "novo" else ""
                print(f"{ICONE.get(l['etapa'], l['etapa']):16} {l['bruto']} ({l['tamanho_mb']} MB){extra}{aviso}")
            for v in sumidos:
                print(f"⚠  {v['bruto']} ({v['etapa']}) não está mais em brutos/")
