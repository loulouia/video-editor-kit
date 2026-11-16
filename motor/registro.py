"""Registro dos vídeos (registro.json na raiz): o que é novo, o que está em andamento, o que foi entregue.

Lista os brutos pelo motor/armazem.py: modo local = brutos/ no disco; modo Drive = brutos/ no Drive da pessoa (com o
ID do arquivo, que continua o mesmo se ela renomear). Identifica pelo ID (Drive), senão por nome + tamanho.
Só arquivos DIRETO em brutos/ são brutos.

Uso:
  python motor/registro.py                          → tabela de status
  python motor/registro.py --json                   → o mesmo, em JSON
  python motor/registro.py iniciar "<bruto>" <padrão> <marca>   → cria projetos/<slug>/ e registra
  python motor/registro.py etapa <slug> <etapa>     → plano | storyboard | montagem | preview | entregue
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


def iniciar(nome, padrao, marca):
    r = carregar()
    arq = next((a for a in listar_brutos() if a["nome"] == nome), None)
    if not arq:
        sys.exit(f"'{nome}' não está em brutos/")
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
    json.dump({"titulo": os.path.splitext(nome)[0], "padrao": padrao, "marca": marca, "bruto": nome,
               "aceleracao": None, "grading": None, "logo": None},
              open(os.path.join(pj, "projeto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    v = {"bruto": nome, "tamanho": arq["tamanho"], "data": arq["data"], "slug": slug, **({"id": arq["id"]} if arq.get("id") else {}),
         "padrao": padrao, "marca": marca, "etapa": "plano", "inicio": datetime.date.today().isoformat()}
    r["videos"].append(v); salvar(r)
    return v


def etapa(slug, nova, **extra):
    r = carregar()
    v = next(x for x in r["videos"] if x["slug"].lower() == slug.lower())   # a pasta pode vir com outra caixa (C0290 × c0290)
    v["etapa"] = nova; v.update(extra); salvar(r)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "iniciar":
        print(json.dumps(iniciar(a[1], a[2], a[3]), ensure_ascii=False))
    elif a and a[0] == "etapa":
        etapa(a[1], a[2]); print("ok")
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
