"""SEMANA (etapa 6 da página do vídeo, Amanda 2026-11-10): o quadro da semana com os vídeos editados aqui.

Um quadro só pra todos os vídeos (seg a dom). Cada vídeo editado aqui vira um cartão (etiqueta REEL, a capa, o gancho)
no dia em que vai pro ar. Os 4 quadradinhos de cada cartão acendem em verde-limão: vídeo (entregue) · capa (aprovada) ·
legenda (aprovada) · postado (ela avisou que postou). Ela mexe na semana pelo chat do Claude ("mova o reel de sexta pra
quinta"); o Claude roda este comando, o cartão desliza pro dia novo na página e a caixa preta do chat mostra o pedido
dela e a resposta do Claude.

Fica em semana.json, na pasta do projeto (do editor, não de um vídeo):
  {"itens": {"<slug>": {"dia": "AAAA-MM-DD", "postado": "AAAA-MM-DD HH:MM" | null}},
   "chat": {"pedido": "o que ela pediu", "resposta": "o que o Claude fez", "quando": "AAAA-MM-DD HH:MM"},
   "versao": <número que muda a cada alteração; a página se atualiza sozinha>}

Uso:
  python motor/semana.py ver                                   o que está em cada dia (e os vídeos sem dia)
  python motor/semana.py dia <slug> <AAAA-MM-DD>               põe (ou muda) o vídeo num dia
  python motor/semana.py tirar <slug>                          tira o vídeo da semana (volta pra "sem dia")
  python motor/semana.py trocar <slug1> <slug2>                troca os dias de dois vídeos
  python motor/semana.py postado <slug> [desfazer]             marca (ou desmarca) que ela postou
  python motor/semana.py chat "pedido dela" "resposta curta"   mostra na caixa do chat da página (sempre depois de mexer)
"""
import datetime, json, os, sys, time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ARQ = os.path.join(RAIZ, "semana.json")
DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


def carregar():
    try:
        with open(ARQ, encoding="utf-8") as fh:
            d = json.load(fh)
    except Exception:
        d = {}
    d.setdefault("itens", {})
    return d


def salvar(d):
    d["versao"] = time.time()
    with open(ARQ, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)


def existe(slug):
    if not os.path.isfile(os.path.join(RAIZ, "projetos", slug, "projeto.json")):
        sys.exit(f"não existe o vídeo {slug} em projetos/")


def data(s):
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        sys.exit(f"data inválida: {s} (use AAAA-MM-DD)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd, a = sys.argv[1], sys.argv[2:]
    d = carregar()
    agora = time.strftime("%Y-%m-%d %H:%M")
    if cmd == "ver":
        por_dia = {}
        for slug, it in d["itens"].items():
            if it.get("dia"):
                por_dia.setdefault(it["dia"], []).append(slug + (" (postado)" if it.get("postado") else ""))
        for dia in sorted(por_dia):
            dt = data(dia)
            print(f"{DIAS[dt.weekday()]} {dt.strftime('%d/%m')}: {', '.join(por_dia[dia])}")
        pr = os.path.join(RAIZ, "projetos")
        sem = [s for s in sorted(os.listdir(pr)) if os.path.isdir(os.path.join(pr, s)) and not (d["itens"].get(s) or {}).get("dia")]
        print("sem dia:", ", ".join(sem) or "nenhum")
        if d.get("chat"):
            print(f"chat: \"{d['chat'].get('pedido')}\" → {d['chat'].get('resposta')}")
    elif cmd == "dia":
        existe(a[0]); data(a[1])
        d["itens"].setdefault(a[0], {})["dia"] = a[1]
        salvar(d); print(f"{a[0]} → {a[1]}")
    elif cmd == "tirar":
        (d["itens"].get(a[0]) or {}).pop("dia", None)
        salvar(d); print(f"{a[0]} sem dia")
    elif cmd == "trocar":
        for s in a[:2]:
            existe(s)
        i1, i2 = d["itens"].setdefault(a[0], {}), d["itens"].setdefault(a[1], {})
        i1["dia"], i2["dia"] = i2.get("dia"), i1.get("dia")
        for i in (i1, i2):
            if not i.get("dia"):
                i.pop("dia", None)
        salvar(d); print(f"trocados: {a[0]} ↔ {a[1]}")
    elif cmd == "postado":
        existe(a[0])
        d["itens"].setdefault(a[0], {})["postado"] = None if (len(a) > 1 and a[1] == "desfazer") else agora
        salvar(d); print(f"{a[0]} postado: {d['itens'][a[0]]['postado']}")
    elif cmd == "chat":
        d["chat"] = {"pedido": a[0], "resposta": a[1] if len(a) > 1 else "", "quando": agora}
        salvar(d); print("caixa do chat atualizada")
    else:
        sys.exit(__doc__)
