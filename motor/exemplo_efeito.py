"""VÍDEO E FOTO DE EXEMPLO DE UM EFEITO (Amanda, 2026-12-03: cada efeito na sua pasta, com o mesmo esqueleto). O mesmo
jeito pra todo efeito: o efeito num vídeo dela, sem legenda, com a voz e os sons do efeito, num quadro "Só você falando".
Grava motor/efeitos_visuais/<id>/preview.mp4 (540×960) e preview.jpg (um quadro com o efeito inteiro).

Trabalha numa cópia do vídeo (apagada no fim): o vídeo dela não muda. Contrato dos efeitos: motor/efeitos_visuais/CONTRATO.md.
Uso: python motor/exemplo_efeito.py <id do efeito> [--pj projetos/<slug>] [--de S --ate S] [--quadro S]
                                    [--params '{"texto": "..."}'] [--saida <pasta>]
     sem --pj: o vídeo montado mais recente desta pasta que tem um quadro dela falando, sem foto, com 3 s ou mais
     sem --de/--ate: o primeiro quadro assim (depois do começo do vídeo)
     --saida: grava o vídeo e a foto nessa pasta, pra ela validar antes (a pasta do efeito só recebe depois do "sim" dela)
"""
import json, os, re, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from config import RAIZ, hyperframes, render_env  # noqa: E402
import efeitos_visuais as EV  # noqa: E402

FORA = ("legendas", "titulo", "textos", "palavras_chave", "final_preto", "flash_branco", "efeitos_visuais",
        "texto_atras", "legendas_negativo", "legenda_posicao")


def arg(nome, padrao=None):
    return sys.argv[sys.argv.index(nome) + 1] if nome in sys.argv else padrao


def quadro_falando(pj, minimo=3.0):
    """o primeiro quadro dela falando, sem foto, com `minimo` segundos ou mais (depois dos 2 s do começo), ou None."""
    try:
        L = json.load(open(os.path.join(pj, "cache", "layouts.json"), encoding="utf-8"))["trechos"]
    except (OSError, ValueError, KeyError):
        return None
    for t in L:
        if t["layout"] in EV.SO_FALANDO and not t.get("midias_tela") and t["ate"] - t["de"] >= minimo and t["de"] >= 2.0:
            return t["de"], min(t["ate"], t["de"] + 4.0)
    return None


def video_de_exemplo():
    """o vídeo montado mais recente da pasta com um quadro dela falando, sem foto (nunca um vídeo fixo no código)."""
    base = os.path.join(RAIZ, "projetos")
    pjs = [os.path.join(base, d) for d in os.listdir(base) if not d.startswith("zz-")] if os.path.isdir(base) else []
    pjs = [p for p in pjs if os.path.isfile(os.path.join(p, "composicao", "index.html")) and quadro_falando(p)]
    if not pjs:
        sys.exit("PARADO: nenhum vídeo montado com um quadro dela falando, sem foto, de 3 s ou mais: passe --pj, --de e --ate")
    return max(pjs, key=lambda p: os.path.getmtime(os.path.join(p, "composicao", "index.html")))


def mais_visivel(com, sem, de, ate, n=16):
    """o segundo, entre de e ate, em que o vídeo com o efeito mais difere do vídeo dela sem nada."""
    import numpy as np
    def quadro(arq, t):
        o = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", arq, "-frames:v", "1", "-vf", "scale=108:192",
                            "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        return np.frombuffer(o, np.uint8).astype(np.int16) if len(o) == 108 * 192 else None
    melhor, tq = -1, (de + ate) / 2
    for k in range(n):
        t = de + (ate - de) * (k + 0.5) / n
        a, b = quadro(com, t), quadro(sem, t)
        if a is None or b is None:
            continue
        d = float(np.abs(a - b).mean())
        if d > melhor:
            melhor, tq = d, t
    return tq


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("--"):
        sys.exit(__doc__)
    ef = sys.argv[1]
    C = EV.catalogo()
    if ef not in C:
        sys.exit(f"PARADO: o efeito {ef} não está no catálogo")
    pasta_ef = os.path.join(EV.PASTA, os.path.dirname(C[ef]["js"]))
    if not os.path.dirname(C[ef]["js"]):
        sys.exit(f"PARADO: o efeito {ef} não está na pasta dele (motor/efeitos_visuais/{ef}/efeito.js)")
    if arg("--saida"):
        pasta_ef = os.path.abspath(arg("--saida"))
        os.makedirs(pasta_ef, exist_ok=True)
    org = os.path.join(RAIZ, arg("--pj")) if arg("--pj") else video_de_exemplo()
    if not os.path.isfile(os.path.join(org, "composicao", "index.html")):
        sys.exit(f"PARADO: {org} ainda não foi montado (rodar o storyboard antes)")
    de = float(arg("--de")) if arg("--de") else None
    ate = float(arg("--ate")) if arg("--ate") else None
    if de is None or ate is None:
        de, ate = quadro_falando(org) or sys.exit("PARADO: nenhum quadro dela falando sem foto, com 3 s ou mais, neste vídeo: "
                                                  "passe --de e --ate")
    pj = os.path.join(RAIZ, "projetos", f"zz-exemplo-{ef}")
    shutil.rmtree(pj, ignore_errors=True)
    if subprocess.run(["cp", "-cR", org, pj], capture_output=True).returncode:     # cópia instantânea (APFS); senão, inteira
        shutil.copytree(org, pj)
    try:
        sys.path.insert(0, AQUI)
        from config import Projeto
        P = Projeto(pj)
        E = P.edicao()
        W = json.load(open(P.path("transcricao", "aroll.words.json"), encoding="utf-8"))
        fala = " ".join(w["w"].strip() for w in W if de - 0.05 <= (w["s"] + w["e"]) / 2 <= ate + 0.05)
        for k in FORA:
            E.pop(k, None)
        E["legendas"] = []
        params = json.loads(arg("--params", "{}"))
        E["efeitos_visuais"] = [EV.item(ef, de, ate, fala, params, P)]
        json.dump(E, open(P.path("edicao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        r = subprocess.run([sys.executable, "-I", os.path.join(AQUI, "gerar.py"), pj], capture_output=True, text=True)
        if r.returncode:
            sys.exit("ERRO na montagem:\n" + (r.stdout + r.stderr)[-1500:])
        comp = P.path("composicao")
        fim = round(ate + 0.4, 3)
        src = open(os.path.join(comp, "index.html"), encoding="utf-8").read()
        src = re.sub(r'(id="root"[^>]*data-duration=")[0-9.]+', rf"\g<1>{fim}", src)
        src = re.sub(r'(<video id="aroll"[^>]*data-duration=")[0-9.]+', rf"\g<1>{fim}", src)
        open(os.path.join(comp, "index.html"), "w", encoding="utf-8").write(src)
        tmp = os.path.join(pj, "cache", "exemplo.mp4")
        r = subprocess.run([*hyperframes(), "render", "-q", "standard", "--sdr", "-o", tmp], cwd=comp, capture_output=True, text=True,
                           env=render_env())
        if r.returncode or not os.path.isfile(tmp):
            sys.exit("ERRO no vídeo:\n" + (r.stdout + r.stderr)[-1500:])
        a, b = max(0.0, de - 0.3), ate + 0.2
        saida = os.path.join(pasta_ef, "preview.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", tmp,
                        "-vf", "scale=540:960", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", saida], check=True)
        # a foto: o quadro em que o efeito mais aparece (o que mais difere do vídeo dela sem nada), o mesmo jeito pra todos
        q = float(arg("--quadro")) if arg("--quadro") else mais_visivel(tmp, P.path("composicao", "assets", "aroll_comp.mp4"), de, ate)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{q:.3f}", "-i", tmp, "-frames:v", "1",
                        "-vf", "scale=540:960", "-q:v", "3", os.path.join(pasta_ef, "preview.jpg")], check=True)
        print(f"exemplo do efeito {ef}: {saida} ({b - a:.1f} s, do segundo {de:.2f} ao {ate:.2f} de {os.path.basename(org)})")
    finally:
        shutil.rmtree(pj, ignore_errors=True)


if __name__ == "__main__":
    main()
