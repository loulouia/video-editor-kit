"""Aplica o filtro escolhido no vídeo JÁ CORTADO (Amanda, 2026-11-17: "lógica burra que faz demorar demais").

O filtro só muda a cor, nunca um tempo: refazer o corte a partir da gravação (cortes.py, lê o bruto de novo) era
desperdício. Aqui o aroll.mp4 recebe o filtro numa passada só (segundos), a partir da cópia sem filtro
(composicao/assets/aroll_sem_filtro.mp4, guardada na primeira vez).

  python motor/aplicar_filtro.py projetos/<slug>     (lê projeto.json -> "filtro"; grava antes o filtro lá)

O cortes.py grava cache/filtro_aplicado.json com o filtro que saiu no corte; daqui pra frente este arquivo sabe qual
filtro está no aroll.mp4. Depois: o storyboard/preview remontam sozinhos (a chave do cache muda com o aroll).
"""
import json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Projeto, RAIZ

MARCA = "cache/filtro_aplicado.json"


def gravar_marca(P, fid):
    os.makedirs(P.path("cache"), exist_ok=True)
    json.dump({"filtro": fid or "original"}, open(P.path(MARCA), "w", encoding="utf-8"))


def aplicado(P):
    try:
        return json.load(open(P.path(MARCA), encoding="utf-8")).get("filtro") or "original"
    except (OSError, ValueError):
        return None


def aplicar(P):
    quer = P.p.get("filtro") or "original"
    tem = aplicado(P)
    A = P.assets
    aroll, base = os.path.join(A, "aroll.mp4"), os.path.join(A, "aroll_sem_filtro.mp4")
    if tem == quer:
        print(f"filtro: {quer} já está no vídeo cortado — nada a fazer")
        return False
    if not os.path.exists(base):
        if tem == "original":
            shutil.copy2(aroll, base)          # o vídeo cortado sem filtro, guardado pras próximas trocas
        else:   # não sei qual era a cor original: refaz o corte (o único caso que lê a gravação de novo)
            print("filtro: sem a cópia sem filtro — refazendo o corte a partir da gravação")
            r = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cortes.py"),
                                P.dir, os.path.join(RAIZ, "brutos", P.p.get("bruto") or "")])
            if r.returncode:
                sys.exit("cortes.py falhou")
            return True
    cadeia = P.filtro()
    tmp = aroll + ".parte.mp4"
    if cadeia:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", base, "-vf", cadeia, "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", tmp], check=True)
        os.replace(tmp, aroll)
    else:
        shutil.copy2(base, aroll)
    gravar_marca(P, quer)
    # recortes de momento (tela verde, órbita) foram feitos com a cor antiga
    shutil.rmtree(P.path("cache", "recortes"), ignore_errors=True)
    if os.path.exists(P.path("cache", "subject.webm")):
        print("⚠️ o recorte do vídeo inteiro (cache/subject.webm) tem a cor antiga: refazer se ele for usado")
    print(f"filtro: {tem} → {quer} aplicado no vídeo cortado (sem ler a gravação de novo)")
    return True


if __name__ == "__main__":
    aplicar(Projeto(sys.argv[1]))
