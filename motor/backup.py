"""Backup do projeto (tudo que NÃO é vídeo) num .zip em _backup/. Mantém os 5 mais recentes.
Modo Drive (motor/armazem.py): o zip vai pro _backup/ do Drive, é conferido e sai do Mac; os antigos são apagados no
Drive (único caso em que o motor apaga algo lá: só backups que ele mesmo criou).

Vai no zip: motor, padrões, marcas, decisões de cada vídeo (com storyboard e miniaturas do painel de mídias), registro, CLAUDE.md, LEIA-ME, comandos (.claude).
Fica fora: vídeos, arquivos temporários, ferramentas instaladas.
⚠ Backup local: se o disco falhar, o backup vai junto. Considere copiar _backup/ pra um HD externo ou nuvem.
Uso: python motor/backup.py
"""
import datetime, os, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ

FORA_PASTAS = {".git", "tools", "node_modules", "cache", "renders", "snapshots", ".thumbnails", ".waveform-cache",
               ".hyperframes", "saida", "entrada", "__pycache__", "q", "q5", "folha", "brutos", "editados",
               "_audio", "_transicoes", "_backup", "backups-atualizacao", ".atualizacao-novo", ".atualizacao-antigo"}
try:                       # modo Drive: as inserções já moram no Drive (cópia de trabalho no Mac não vai no zip)
    import armazem as _arm
    if _arm.modo() == "drive":
        FORA_PASTAS |= {"insercoes"}
except Exception:
    pass
FORA_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".wav", ".m4a", ".mp3", ".aac")


def guardar(d, p):
    """o que a página do vídeo mostra depois da entrega vai no backup: storyboard (projetos/<slug>/storyboard/q) e
    miniaturas do painel de mídias (projetos/<slug>/cache/midias) — Amanda, 2026-11-10: tem que ficar tudo guardado."""
    projeto = os.path.basename(os.path.dirname(d)) == "projetos"
    return projeto and p == "cache" or (p == "q" and os.path.basename(d) == "storyboard"
                                         and os.path.basename(os.path.dirname(os.path.dirname(d))) == "projetos")


def gerar_zip(destino):
    n = 0
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for d, pastas, arqs in os.walk(RAIZ):
            pastas[:] = [p for p in pastas if (p not in FORA_PASTAS or guardar(d, p)) and not (p == "img" and "composicao" in d)]
            if os.path.basename(d) == "cache" and os.path.basename(os.path.dirname(os.path.dirname(d))) == "projetos":
                pastas[:] = [p for p in pastas if p == "midias"]; arqs = []     # de cache/ do vídeo, só as miniaturas
            for a in arqs:
                if a.lower().endswith(FORA_EXT) or a == ".DS_Store" or a.endswith(("-capcut.zip", ".parte")):   # o projeto do CapCut (~500 MB) é refeito no botão
                    continue
                f = os.path.join(d, a)
                z.write(f, os.path.relpath(f, RAIZ)); n += 1
    return n


def limpar_antigos(manter=5):
    pasta = os.path.join(RAIZ, "_backup")
    if not os.path.isdir(pasta):
        return
    zips = sorted([f for f in os.listdir(pasta) if f.endswith(".zip") and f.startswith("video-editor-")])
    for f in zips[:-manter]:
        os.remove(os.path.join(pasta, f))


if __name__ == "__main__":
    pasta_backup = os.path.join(RAIZ, "_backup")
    os.makedirs(pasta_backup, exist_ok=True)
    nome = f"video-editor-{datetime.datetime.now():%Y-%m-%d-%H%M}.zip"
    destino = os.path.join(pasta_backup, nome)
    n = gerar_zip(destino)
    mb = os.path.getsize(destino) / 1e6
    import armazem
    if armazem.modo() == "drive":
        if not armazem.enviar("_backup/" + nome):
            sys.exit(f"o backup não conferiu no Drive; ficou no Mac em _backup/{nome}")
        os.remove(destino)
        armazem.drive().remover_backups_antigos(5)
        print(f"backup no Drive: _backup/{nome} ({n} arquivos, {mb:.1f} MB, conferido)")
    else:
        limpar_antigos(5)
        print(f"backup _backup/{nome} ({n} arquivos, {mb:.1f} MB)")
        print("⚠ Backup local: se o disco falhar, o backup vai junto. Copie _backup/ pra um HD externo ou nuvem.")
