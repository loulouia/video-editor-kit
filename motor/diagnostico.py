"""Pacote de diagnóstico: junta num zip o que a autora precisa pra achar a causa de um problema no editor de uma cliente,
sem mexer em nada (Amanda, 2026-11-30: o pacote do cliente Thomaz foi montado à mão e achou a causa da legenda cinza no
`entrega/render.log`; "Implemente e formalize nas regras do sistema todos esses ajustes e solução definitiva" → "Pacote
de diagnóstico").

  python motor/diagnostico.py                    os vídeos mexidos nos últimos 10 dias
  python motor/diagnostico.py <slug> [<slug>…]   só esses vídeos
  python motor/diagnostico.py --dias 3           outro período

O zip vai pra pasta Downloads (`diagnostico-editor-<data>.zip`) e leva:
  projetos/<slug>/        os arquivos de texto do vídeo (escolhas, cortes, legenda, painel, registros como o render.log),
                          nunca vídeo, áudio, imagem ou arquivo grande
  projetos/lista-arquivos-<slug>.tsv   a lista de TODOS os arquivos do vídeo (tamanho, data, caminho), sem o conteúdo
  conversas/              as conversas do Claude Code desta pasta no mesmo período (inteiras)
  computador.txt          sistema, processador, memória, disco, ffmpeg, Node, Python, versão do editor
  LEIA-ME.txt             o que tem no zip e o que não tem
Nunca leva: marcas, configuração, chaves, senhas, o código do editor, vídeos, fotos, sons.
Só usa o que vem com o Python (roda até sem o Python do editor) e nunca grava nada fora do zip.
"""
import datetime, json, os, platform, re, shutil, subprocess, sys, time, zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PESADOS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus",
           ".jpg", ".jpeg", ".png", ".webp", ".heic", ".gif", ".tif", ".tiff", ".bmp", ".zip", ".bin", ".ttf", ".otf",
           ".woff", ".woff2", ".pdf", ".npy", ".npz", ".pt", ".onnx"}
SEGREDO = re.compile(r"(token|chave|credential|secret|senha|password|\.key$|\.pem$|cookies?)", re.I)
MAX_ARQ = 5 * 1024 * 1024          # arquivo de texto maior que isto fica só na lista
MAX_CONVERSA = 40 * 1024 * 1024


def _rodar(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[:1] or ["(nada)"]
    except Exception as e:      # noqa: BLE001 — programa que falta só vira uma linha no relatório
        return [f"(não rodou: {str(e)[:80]})"]


def computador():
    L = [f"sistema: {platform.system()} {platform.release()} ({platform.platform()})",
         f"processador: {platform.machine()} {platform.processor()}"]
    if platform.system() == "Darwin":
        L.append("chip: " + _rodar(["sysctl", "-n", "machdep.cpu.brand_string"])[0])
        L.append("memória (bytes): " + _rodar(["sysctl", "-n", "hw.memsize"])[0])
    du = shutil.disk_usage(os.path.expanduser("~"))
    L.append(f"disco: {du.free / 1e9:.1f} GB livres de {du.total / 1e9:.0f} GB")
    L.append("ffmpeg: " + _rodar(["ffmpeg", "-version"])[0])
    L.append("node: " + _rodar(["node", "-v"])[0])
    L.append(f"python deste pacote: {sys.version.split()[0]} ({sys.executable})")
    for p in ("~/.video-skill/bin/python", "~/.video-skill/Scripts/python.exe"):
        p = os.path.expanduser(p)
        if os.path.exists(p):
            L.append(f"python do editor: {_rodar([p, '--version'])[0]} ({p})")
    for f in (".editor-reels", "motor/VERSAO", "VERSAO"):
        if os.path.isfile(os.path.join(RAIZ, f)):
            L.append(f"versão do editor ({f}): " + open(os.path.join(RAIZ, f), encoding="utf-8").read().strip()[:40])
    L.append("pasta do editor: " + RAIZ)
    L.append("pasta da autora: " + ("sim" if os.path.exists(os.path.join(RAIZ, ".autora")) else "não"))
    return "\n".join(L) + "\n"


def videos(slugs, dias):
    pj = os.path.join(RAIZ, "projetos")
    if not os.path.isdir(pj):
        return []
    todos = [d for d in sorted(os.listdir(pj)) if os.path.isdir(os.path.join(pj, d)) and not d.startswith((".", "zz-teste"))]
    if slugs:
        falta = [s for s in slugs if s not in todos]
        if falta:
            sys.exit("vídeo não encontrado em projetos/: " + ", ".join(falta) + "\nvídeos: " + ", ".join(todos))
        return slugs
    corte = time.time() - dias * 86400

    def mexido(d):
        mais = 0
        for raiz, _, arqs in os.walk(os.path.join(pj, d)):
            for a in arqs:
                try:
                    mais = max(mais, os.path.getmtime(os.path.join(raiz, a)))
                except OSError:
                    pass
        return mais
    return [d for d in todos if mexido(d) >= corte]


def pasta_das_conversas():
    """onde o Claude Code guarda as conversas desta pasta (o caminho com tudo que não é letra ou número trocado por -)."""
    nome = re.sub(r"[^A-Za-z0-9]", "-", RAIZ)
    p = os.path.join(os.path.expanduser("~"), ".claude", "projects", nome)
    return p if os.path.isdir(p) else None


def montar(slugs=None, dias=10, destino=None):
    vs = videos(slugs or [], dias)
    agora = datetime.datetime.now()
    destino = destino or os.path.join(os.path.expanduser("~"), "Downloads")
    os.makedirs(destino, exist_ok=True)
    saida = os.path.join(destino, f"diagnostico-editor-{agora:%Y-%m-%d-%H%M}.zip")
    corte = time.time() - dias * 86400
    leia = [f"PACOTE DE DIAGNÓSTICO DO EDITOR DE VÍDEO (motor/diagnostico.py)",
            f"Montado em {agora:%d/%m/%Y %H:%M}, só lendo: nada do editor nem dos vídeos foi mudado.", "",
            "O QUE TEM", "  computador.txt   o computador e os programas do editor"]
    ng = 0
    with zipfile.ZipFile(saida + ".parte", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("diagnostico-editor/computador.txt", computador())
        for v in vs:
            base = os.path.join(RAIZ, "projetos", v)
            lista = ["tamanho\tdata\tcaminho"]
            for raiz, pastas, arqs in os.walk(base):
                pastas[:] = [p for p in pastas if p not in ("__pycache__", "node_modules")]
                for a in sorted(arqs):
                    f = os.path.join(raiz, a); rel = os.path.relpath(f, base)
                    try:
                        st = os.stat(f)
                    except OSError:
                        continue
                    lista.append(f"{st.st_size}\t{time.strftime('%Y-%m-%d %H:%M', time.localtime(st.st_mtime))}\t{rel}")
                    if (os.path.splitext(a)[1].lower() in PESADOS or st.st_size > MAX_ARQ or SEGREDO.search(rel)
                            or a.endswith((".trava", ".tmp", ".parte"))):
                        continue
                    try:
                        z.write(f, f"diagnostico-editor/projetos/{v}/{rel}")
                    except OSError:
                        pass
            z.writestr(f"diagnostico-editor/projetos/lista-arquivos-{v}.tsv", "\n".join(lista) + "\n")
            leia.append(f"  projetos/{v}/   os arquivos de texto do vídeo (sem vídeo, áudio, imagem nem arquivo grande)")
        if vs:
            leia.append("  projetos/lista-arquivos-*.tsv   a lista de todos os arquivos de cada vídeo, sem o conteúdo")
        pc = pasta_das_conversas()
        for a in sorted(os.listdir(pc)) if pc else []:
            f = os.path.join(pc, a)
            if a.endswith(".jsonl") and os.path.isfile(f) and os.path.getmtime(f) >= corte and os.path.getsize(f) <= MAX_CONVERSA:
                z.write(f, f"diagnostico-editor/conversas/{a}")
                ng += 1
        leia.append(f"  conversas/   {ng} conversa(s) do Claude Code desta pasta, inteiras" if ng else
                    "  conversas/   nenhuma conversa encontrada desta pasta")
        leia += ["", "O QUE NÃO TEM", "  vídeos, fotos, sons, marcas, configuração, chaves, senhas e o código do editor", "",
                 "ATENÇÃO", "  As conversas vão inteiras: tudo o que foi escrito ao Claude nesta pasta no período.",
                 f"  Vídeos incluídos: {', '.join(vs) if vs else 'nenhum'} (últimos {dias} dias, ou os escolhidos)."]
        z.writestr("diagnostico-editor/LEIA-ME.txt", "\n".join(leia) + "\n")
    os.replace(saida + ".parte", saida)
    return saida, vs, ng


if __name__ == "__main__":
    a = sys.argv[1:]
    dias = 10
    if "--dias" in a:
        i = a.index("--dias")
        try:
            dias = max(1, int(a[i + 1]))
        except (IndexError, ValueError):
            sys.exit("uso: motor/diagnostico.py [<slug> …] [--dias N]")
        del a[i:i + 2]
    saida, vs, ng = montar([s for s in a if not s.startswith("-")], dias)
    mb = os.path.getsize(saida) / 1e6
    print(f"PACOTE PRONTO: {saida} ({mb:.1f} MB) · vídeos: {', '.join(vs) or 'nenhum'} · conversas: {ng}")
    print("Leva as conversas desta pasta inteiras: dizer isso a ela antes de ela mandar o arquivo.")
