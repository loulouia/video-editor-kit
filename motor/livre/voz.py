"""O tempo das palavras pelo SOM da voz (Amanda, 2026-11-12: "a legenda não está respeitando a fala, está aparecendo antes").

A transcrição (Whisper) marca o começo de cada palavra um pouco cedo — no C0290, depois de cada pausa, a voz começava em
média 0,05 s e até 0,24 s depois do tempo marcado — e a legenda aparecia antes da fala. Aqui o início de cada palavra é
acertado pelo som da voz do A-roll (composicao/assets/aroll.mp4, só a voz: sem música nem efeitos), com
regras.inicio_pela_voz. Vale pra todo padrão: o gerar.py e o gerar_layouts.py leem as palavras por alinhar().
O som fica guardado em cache/voz_db.npy (refeito quando o aroll.mp4 muda).
"""
import json, os, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import regras  # noqa: E402

FR = 0.01


def som(P):
    """dB da voz a cada 10 ms, ou None se não houver A-roll."""
    arq = P.path("composicao", "assets", "aroll.mp4")
    if not os.path.exists(arq):
        return None
    cache = P.path("cache", "voz_db.npy")
    chave = f"{os.path.getmtime(arq):.0f}-{os.path.getsize(arq)}"
    if os.path.exists(cache) and os.path.exists(cache + ".chave") and open(cache + ".chave").read() == chave:
        return np.load(cache)
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", arq, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                       capture_output=True, check=True)
    a = np.frombuffer(r.stdout, np.int16).astype(float)
    n = int(len(a) / 16000 / FR)
    q = int(16000 * FR)
    blocos = a[:n * q].reshape(n, q)
    db = 20 * np.log10(np.sqrt((blocos ** 2).mean(axis=1)) + 1e-9) - 90
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    np.save(cache, db)
    open(cache + ".chave", "w").write(chave)
    return db


def alinhar(P, W):
    """cópia das palavras com o início ("s") acertado pelo som da voz; o fim não muda. Sem A-roll, devolve como veio."""
    if ((P.S.get("legenda") or {}).get("sincronia")) == "tom":
        return W      # padrão basico: as palavras já foram acertadas pelo tom da voz (motor/sincronizar.py)
    db = som(P)
    if db is None or not W:
        return W
    out = []
    for k, w in enumerate(W):
        w = dict(w)
        s = regras.inicio_pela_voz(db, w["s"], W[k - 1]["e"] if k else None)
        w["s"] = min(s, w["e"] - 0.04) if w["e"] - 0.04 > w["s"] - 0.12 else w["s"]
        out.append(w)
    return out


if __name__ == "__main__":
    from config import Projeto
    P = Projeto(sys.argv[1])
    W = json.load(open(P.path("transcricao", "aroll.words.json"), encoding="utf-8"))
    A = alinhar(P, W)
    d = np.array([a["s"] - w["s"] for a, w in zip(A, W)])
    print(f"{len(W)} palavras · mudaram {int((abs(d) > 0.005).sum())} · média {d.mean():+.3f} s · maior atraso {d.max():+.3f} s · maior adiantamento {d.min():+.3f} s")
