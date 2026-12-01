"""Solicitação de melhoria pro time autor do editor (LOULOU Studios), feita a pedido da pessoa que usa o editor.

Amanda, 2026-12-01: "não pode mencionar coisas como 'Se você quiser essa opção, ela precisa ser criada na pasta original do
editor ... e depois ela chega pra cá numa atualização' para o usuário que usar o Editor Reels ou clientes com Drive. ...
O que você pode fazer, é dizer algo como 'Quer que eu gere uma solicitação de melhoria para o time autor deste editor, da
empresa LOULOU Studios? eu gero uma mensagem e um arquivo para você subir na aba de Ajuda do GEMZ.'"

  python motor/pedido_melhoria.py "o que ela quer, nas palavras dela" [--video <slug>] [--porque "o que ela tentou"]

Grava `solicitacao-de-melhoria-<data>.txt` na pasta Downloads e imprime a mensagem curta pra ela colar na aba Ajuda do GEMZ
junto com o arquivo. Leva só: o pedido nas palavras dela, o que ela tentou, o estilo e a etapa do vídeo (se dado), a versão
do editor e o sistema. Nunca leva as regras, o código, marcas, configuração, chaves, vídeos ou fotos. Só usa o que vem com
o Python e não muda nada no editor.
"""
import datetime, json, os, platform, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOMES_ESTILO = {"amanda-dinamico": "Amanda", "amanda": "Amanda 2", "topo-livre": "Shelby Sapp (TikTok)", "basico": "Elegante",
                "produzido": "Narrado"}
ETAPAS = {"plano": "Escolhas", "midias": "Mídias", "storyboard": "Storyboard", "preview": "Preview", "entrega": "Entrega"}


def _ler(f):
    try:
        return json.load(open(f, encoding="utf-8"))
    except Exception:       # noqa: BLE001 — o que faltar só não entra no arquivo
        return {}


def versao():
    for f in (".editor-reels", "motor/VERSAO", "VERSAO"):
        if os.path.isfile(os.path.join(RAIZ, f)):
            return open(os.path.join(RAIZ, f), encoding="utf-8").read().strip()[:40]
    return "sem número"


def do_video(slug):
    pd = os.path.join(RAIZ, "projetos", os.path.basename(slug or ""))
    if not slug or not os.path.isdir(pd):
        return []
    pj, pn = _ler(os.path.join(pd, "projeto.json")), _ler(os.path.join(pd, "painel.json"))
    est = pj.get("padrao") or ""
    nome = NOMES_ESTILO.get(est) or (_ler(os.path.join(RAIZ, "padroes", est, "padrao.json")).get("nome") if est else "") or est
    return [f"Estilo do vídeo: {nome or 'não definido'}", f"Etapa: {ETAPAS.get(pn.get('etapa'), pn.get('etapa') or 'começo')}"]


def montar(pedido, video=None, porque=None, destino=None):
    """grava o arquivo e devolve (caminho, mensagem pra colar)."""
    pedido = " ".join((pedido or "").split())
    if not pedido:
        raise ValueError("falta o pedido, nas palavras dela")
    hoje = datetime.datetime.now()
    destino = destino or os.path.join(os.path.expanduser("~"), "Downloads")
    os.makedirs(destino, exist_ok=True)
    nome = f"solicitacao-de-melhoria-{hoje:%Y-%m-%d-%H%M}.txt"
    L = ["SOLICITAÇÃO DE MELHORIA · Editor de vídeo LOULOU Studios", "",
         f"Data: {hoje:%d/%m/%Y %H:%M}", "", "O que eu gostaria que o editor fizesse:", pedido, ""]
    if porque:
        L += ["O que eu tentei / em que momento senti falta:", " ".join(porque.split()), ""]
    L += do_video(video)
    L += [f"Versão do editor: {versao()}", f"Computador: {platform.system()} {platform.release()} ({platform.machine()})"]
    caminho = os.path.join(destino, nome)
    with open(caminho, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L).strip() + "\n")
    frase = pedido if pedido[-1] in ".!?" else pedido + "."
    msg = (f"Olá, time LOULOU Studios! Tenho uma sugestão de melhoria pro editor de vídeo: {frase} "
           "Anexei o arquivo com os detalhes. Desde já, agradeço!")
    return caminho, msg


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0].startswith("--"):
        sys.exit(__doc__)
    op = lambda k: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else None
    c, m = montar(a[0], op("--video"), op("--porque"))
    print(f"ARQUIVO: {c}")
    print(f"MENSAGEM: {m}")
