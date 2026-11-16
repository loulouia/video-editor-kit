"""ABANDONAR UM VÍDEO (Amanda, 2026-11-15: "abandonar o vídeo sendo editado e apagar o projeto criado da edição").
Vale em qualquer etapa (Escolhas, Mídias, Storyboard, Preview, Entrega). Botão na gaveta "Meus vídeos" da página
(servidor.py -> POST /api/projeto/<slug>/abandonar) ou pelo Claude:

  python motor/abandonar.py ver <slug>              o que sai e o que fica (JSON)
  python motor/abandonar.py abandonar <slug>        manda pra Lixeira e tira da lista
  python motor/abandonar.py voltar "<bruto>"        o bruto volta a aparecer como "novo" (começa do zero)

O que vai pra LIXEIRA (nunca apagado de vez; dá pra tirar de lá):
  - projetos/<slug>/ (escolhas, plano, mídias, storyboard, preview, tudo que o editor fez);
  - insercoes/<pasta do vídeo>/ (as fotos e vídeos dele, inclusive os que ela mandou pelo "+"), só se nenhum outro
    projeto usa a mesma pasta.
O que FICA, sempre: o vídeo gravado em brutos/ (arquivo dela, nunca mexido), o vídeo pronto em editados/ (se já
foi entregue) e os backups em _backup/ (são do editor inteiro, não de um vídeo).
O bruto fica marcado no registro.json como "abandonado" e não volta pra lista como novo; "voltar" desfaz a marca.
Recusa enquanto o Salvar e refazer ou o projeto do CapCut estão montando o vídeo (motor/trava.py).
"""
import datetime, json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ
import registro, trava


def _ler(f):
    try:
        with open(f, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def _pd(slug):
    pd = os.path.realpath(os.path.join(RAIZ, "projetos", slug))
    base = os.path.realpath(os.path.join(RAIZ, "projetos"))
    if os.path.dirname(pd) != base or not os.path.isfile(os.path.join(pd, "projeto.json")):
        raise ValueError("vídeo não encontrado")
    return pd


def _brutos(pj):
    return [b for b in (pj.get("brutos") or [pj.get("bruto")]) if b]


def pasta_insercoes(pd):
    """a pasta de fotos e vídeos do projeto (a mesma conta do midias_miniaturas.py), ou None."""
    pj = _ler(os.path.join(pd, "projeto.json")) or {}
    md = _ler(os.path.join(pd, "midias.json")) or {}
    nome = md.get("pasta_insercoes") or os.path.splitext(os.path.basename(pj.get("bruto") or os.path.basename(pd)))[0]
    nome = os.path.basename(os.path.normpath(nome))      # o midias.json pode guardar "insercoes/C0290"
    f = os.path.join(RAIZ, "insercoes", nome)
    return f if nome and os.path.isdir(f) else None


def compartilhada(pasta, slug):
    """outro projeto usa a mesma pasta de inserções? (o Mac não diferencia C0286 de c0286)"""
    alvo = os.path.basename(pasta).lower()
    pr = os.path.join(RAIZ, "projetos")
    for s in os.listdir(pr):
        if s == slug or not os.path.isfile(os.path.join(pr, s, "projeto.json")):
            continue
        p = pasta_insercoes(os.path.join(pr, s))
        if p and os.path.basename(p).lower() == alvo:
            return s
    return None


def ver(slug):
    pd = _pd(slug)
    pj = _ler(os.path.join(pd, "projeto.json")) or {}
    ins = pasta_insercoes(pd)
    outro = compartilhada(ins, slug) if ins else None
    entregues = [e.get("arquivo") or e.get("saida") for e in pj.get("entregas") or []]
    return {"slug": slug, "titulo": pj.get("titulo") or slug, "brutos": _brutos(pj),
            "lixeira": [os.path.relpath(pd, RAIZ)] + ([os.path.relpath(ins, RAIZ)] if ins and not outro else []),
            "insercoes_fica": os.path.relpath(ins, RAIZ) if ins and outro else None, "insercoes_de": outro,
            "entregue": bool(pj.get("entregas")), "editados_fica": [x for x in entregues if x],
            "ocupado": trava.quem(pd)}


def lixeira(caminho, nome):
    """move pra Lixeira do computador (nunca apaga de vez). Mac/Linux: a pasta da Lixeira; Windows: a Lixeira do sistema."""
    if sys.platform == "win32":
        ps = ("Add-Type -AssemblyName Microsoft.VisualBasic; [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory("
              f"'{caminho}','OnlyErrorDialogs','SendToRecycleBin')")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
        return "Lixeira"
    dest = os.path.expanduser("~/.Trash") if sys.platform == "darwin" else os.path.expanduser("~/.local/share/Trash/files")
    os.makedirs(dest, exist_ok=True)
    alvo, n = os.path.join(dest, nome), 2
    while os.path.exists(alvo):
        alvo = os.path.join(dest, f"{nome} {n}"); n += 1
    shutil.move(caminho, alvo)
    return alvo


def abandonar(slug):
    info = ver(slug)
    if info["ocupado"]:
        raise RuntimeError(f"espere terminar: estou {trava.NOMES.get(info['ocupado'], info['ocupado'])} neste vídeo")
    pd = _pd(slug)
    hoje = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    # 1) o bruto não volta como "novo": marca no registro (cada arquivo, se a gravação era em partes)
    r = registro.carregar()
    disco = {a["nome"]: a for a in registro.listar_brutos()}
    for b in info["brutos"]:
        v = next((x for x in r["videos"] if x["slug"] == slug and x["bruto"] == b), None)
        if v is None and b in disco:
            v = {"bruto": b, "tamanho": disco[b]["tamanho"], "data": disco[b]["data"], "slug": slug}
            r["videos"].append(v)
        if v is not None:
            v.update({"etapa": "abandonado", "abandonado_em": hoje, "etapa_antes": v.get("etapa")})
    for v in r["videos"]:          # entrada do registro sem o bruto na lista (nome antigo)
        if v["slug"] == slug and v.get("etapa") != "abandonado":
            v.update({"etapa": "abandonado", "abandonado_em": hoje, "etapa_antes": v.get("etapa")})
    # 2) sai da Semana
    sem = _ler(os.path.join(RAIZ, "semana.json"))
    if sem and slug in (sem.get("itens") or {}):
        import semana
        d = semana.carregar(); d["itens"].pop(slug, None); semana.salvar(d)
    # 3) pra Lixeira (do Mac). Modo Drive: nada é apagado no Drive; antes, o que só estava no Mac sobe pra lá
    import armazem
    drive_ = armazem.modo() == "drive"
    foram = []
    for rel in info["lixeira"]:
        if drive_ and rel.startswith("insercoes"):
            armazem.enviar_pasta(rel)
        tipo = "projeto do editor" if rel.startswith("projetos") else (
            "cópia no Mac das fotos e vídeos; no seu Drive continuam" if drive_ else "fotos e vídeos do editor")
        foram.append(lixeira(os.path.join(RAIZ, rel), f"{os.path.basename(rel)} ({tipo})"))
    registro.salvar(r)
    return {**info, "foram": foram}


def voltar(bruto):
    """tira a marca de abandonado: o bruto volta pra lista como novo (o projeto antigo continua na Lixeira)."""
    r = registro.carregar()
    antes = len(r["videos"])
    r["videos"] = [v for v in r["videos"] if not (v["bruto"] == bruto and v.get("etapa") == "abandonado")]
    if len(r["videos"]) == antes:
        raise ValueError("esse vídeo não está entre os abandonados")
    registro.salvar(r)
    return {"bruto": bruto}


def abandonados():
    """brutos abandonados que ainda estão em brutos/ (a lista "Abandonados" da gaveta)."""
    disco = {a["nome"] for a in registro.listar_brutos()} - set(registro.partes())   # usado por outro vídeo vivo: não está abandonado
    return [{"bruto": v["bruto"], "quando": v.get("abandonado_em"), "slug": v.get("slug")}
            for v in registro.carregar()["videos"] if v.get("etapa") == "abandonado" and v["bruto"] in disco]


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if len(a) == 2 and a[0] == "ver":
            print(json.dumps(ver(a[1]), ensure_ascii=False, indent=1))
        elif len(a) == 2 and a[0] == "abandonar":
            print(json.dumps(abandonar(a[1]), ensure_ascii=False, indent=1))
        elif len(a) == 2 and a[0] == "voltar":
            print(json.dumps(voltar(a[1]), ensure_ascii=False))
        else:
            sys.exit(__doc__)
    except (ValueError, RuntimeError) as e:
        sys.exit(str(e))
