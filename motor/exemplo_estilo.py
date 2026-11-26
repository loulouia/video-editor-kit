"""VÍDEO DE EXEMPLO DE CADA ESTILO (Amanda, 2026-11-19: "ao invés de ver um vídeo do usuário na miniatura, ali aparece o
trecho de um vídeo exemplo desse criador que usa desse padrão"). Com um estilo marcado na aba Escolhas, o celular mostra
este trecho (um dos vídeos usados pra criar o estilo, ou um vídeo da autora feito nele); sem estilo, o vídeo da pessoa.

É só material de apresentação: nada da edição muda. Exceção autorizada pela Amanda à regra "nada de outro vídeo num vídeo
novo" (vale só pra esta prévia do estilo, nunca pra mídia do vídeo dela). O uso dos vídeos de outros criadores é decisão dela.

Fica em padroes/<estilo>/exemplo/exemplo.mp4 (+ exemplo.jpg, a capa do cartão) e padrao.json -> apresentacao.exemplo.

Pedido da Amanda pra trocar: "Troque o vídeo de exemplo do estilo <nome> por este: <arquivo> (do segundo X ao Y)".
Uso: python motor/exemplo_estilo.py <pasta do estilo> <vídeo> [--de S] [--ate S] [--capa S]
     python motor/exemplo_estilo.py --ver
"""
import glob, json, os, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from config import RAIZ  # noqa: E402

DURACAO = 12.0          # segundos do trecho (o celular toca em loop)


def _ffmpeg():
    try:
        from config import ffmpeg as _f      # noqa
        return _f()
    except Exception:
        return "ffmpeg"


def exemplo_de(pid):
    """{'video': '/estilo-exemplo/<pid>/exemplo.mp4', 'capa': ...} ou None."""
    pasta = os.path.join(RAIZ, "padroes", pid, "exemplo")
    v, c = os.path.join(pasta, "exemplo.mp4"), os.path.join(pasta, "exemplo.jpg")
    if not os.path.isfile(v):
        return None
    t = int(os.path.getmtime(v))
    return {"video": f"/estilo-exemplo/{pid}/exemplo.mp4?v={t}",
            "capa": f"/estilo-exemplo/{pid}/exemplo.jpg?v={t}" if os.path.isfile(c) else None}


def gravar(pid, video, de=0.0, ate=None, capa=None):
    pf = os.path.join(RAIZ, "padroes", pid, "padrao.json")
    if not os.path.isfile(pf):
        sys.exit(f"ERRO: não existe o estilo {pid}")
    if not os.path.isfile(video):
        sys.exit(f"ERRO: não achei o vídeo {video}")
    ate = ate if ate is not None else de + DURACAO
    pasta = os.path.join(RAIZ, "padroes", pid, "exemplo")
    os.makedirs(pasta, exist_ok=True)
    out = os.path.join(pasta, "exemplo.mp4")
    ff = _ffmpeg()
    subprocess.run([ff, "-y", "-v", "error", "-ss", f"{de:.2f}", "-to", f"{ate:.2f}", "-i", video,
                    "-vf", "scale=540:960:force_original_aspect_ratio=increase,crop=540:960",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", out + ".parte.mp4"], check=True)
    os.replace(out + ".parte.mp4", out)
    tc = capa if capa is not None else min(2.0, (ate - de) / 2)
    subprocess.run([ff, "-y", "-v", "error", "-ss", f"{tc:.2f}", "-i", out, "-frames:v", "1", "-q:v", "3",
                    os.path.join(pasta, "exemplo.jpg")], check=True)
    with open(pf, encoding="utf-8") as fh:
        S = json.load(fh)
    A = S.setdefault("apresentacao", {})
    A["exemplo"] = {"origem": os.path.basename(video), "de": round(de, 2), "ate": round(ate, 2)}
    with open(pf + ".parte", "w", encoding="utf-8") as fh:
        json.dump(S, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(pf + ".parte", pf)
    print(f"exemplo do estilo {pid}: {os.path.basename(video)} de {de:.1f} a {ate:.1f} s")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "--ver":
        for pf in sorted(glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json"))):
            pid = os.path.basename(os.path.dirname(pf))
            print(f"{pid}: {'tem exemplo' if exemplo_de(pid) else 'sem exemplo (o celular mostra o vídeo da pessoa)'}")
        sys.exit(0)

    def opt(k, d=None):
        return float(a[a.index(k) + 1]) if k in a else d
    gravar(a[0], os.path.abspath(a[1]), opt("--de", 0.0), opt("--ate"), opt("--capa"))
