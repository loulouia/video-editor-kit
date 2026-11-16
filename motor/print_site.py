"""Print de notícia/site pra inserção (regra do projeto): um RECORTE REAL da página na versão de CELULAR,
do cabeçalho com o logo do site até o fim do bloco do título (manchete, subtítulo, autor, data), antes da foto da
matéria — como a pessoa veria no celular, sem montar nada. Só sai o que flutua por cima (cookie, anúncio, barra de app).

Uso:  python motor/print_site.py <url> <saida.png> [--sem-traduzir]
Matéria que não está em português é aberta pelo tradutor do Google antes do print (Amanda, 2026-11-11): o print
sai com a página inteira em português.
Sai:  <saida.png> (1170 px de largura, iPhone 390 px × 3) e uma linha JSON com {"ok", "titulo"}.
Site que bloqueia robô (tela de verificação) ou sem manchete: "ok": false — tirar pelo Chrome da pessoa no modo celular.
"""
import glob, json, os, re, shutil, subprocess, sys


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import HYPERFRAMES_VERSION

AQUI = os.path.dirname(os.path.abspath(__file__))


def chrome():
    """um Chrome que roda sem janela: o do HyperFrames (puppeteer) ou o Chrome instalado."""
    achados = sorted(glob.glob(os.path.expanduser("~/.cache/puppeteer/chrome-headless-shell/*/*/chrome-headless-shell*")))
    achados = [a for a in achados if os.path.isfile(a) and os.access(a, os.X_OK)]
    for c in achados[::-1] + ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                              shutil.which("google-chrome") or "", shutil.which("chromium") or "",
                              r"C:\Program Files\Google\Chrome\Application\chrome.exe"]:
        if c and os.path.isfile(c):
            return c
    return None


def node_modules():
    """a pasta node_modules do HyperFrames (tem o puppeteer-core)."""
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    r = subprocess.run([npx, "-y", "-p", f"hyperframes@{HYPERFRAMES_VERSION}", "-c",
                        "node -e \"console.log(process.env.PATH)\""], capture_output=True, text=True, timeout=300)
    for p in r.stdout.strip().split(os.pathsep):
        if "_npx" in p and p.rstrip("/\\").endswith(".bin"):
            return os.path.dirname(p.rstrip("/\\"))
    return None


def printar(url, saida, traduzir=True):
    ch, nm = chrome(), node_modules()
    if not ch or not nm:
        return {"ok": False, "erro": "sem Chrome ou sem o HyperFrames instalado"}
    env = dict(os.environ, NODE_PATH=nm)
    r = subprocess.run(["node", os.path.join(AQUI, "print_site.cjs"), url, saida, ch] + ([] if traduzir else ["sem-traduzir"]),
                       capture_output=True, text=True,
                       env=env, timeout=120)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return {"ok": False, "erro": (r.stderr or r.stdout)[-300:]}


if __name__ == "__main__":
    print(json.dumps(printar(sys.argv[1], sys.argv[2], "--sem-traduzir" not in sys.argv), ensure_ascii=False))
