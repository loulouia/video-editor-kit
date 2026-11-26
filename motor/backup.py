"""Backup do projeto (tudo que NÃO é vídeo) num .zip em _backup/. Mantém os 5 mais recentes.
Modo Drive (motor/armazem.py): o zip vai pro _backup/ do Drive, é conferido e sai do Mac; os antigos são apagados no
Drive (único caso em que o motor apaga algo lá: só backups que ele mesmo criou).

Só o que não dá pra refazer (Amanda, 2026-11-21: "Nas clientes com Drive, precisa subir cópia de segurança???" → "Sim, as duas"):
  vai: as decisões de cada vídeo (json, transcrição, versões, capa e legenda, os cache/*.json), as miniaturas e os
  prints do painel de mídias (o link pode sair do ar), as fotos e vídeos de cada vídeo no modo local (no modo Drive
  já estão no Drive), marcas, estilos da pessoa (padroes/meu-*), registro, semana; na pasta da autora também o motor,
  os estilos dela, as regras e os comandos (ela é a fonte deles).
  fica fora: vídeos (menos o trecho de exemplo de cada estilo), os quadros do storyboard e os recortes/quadros das
  prévias (o editor refaz a partir do vídeo gravado e das fotos), temporários, ferramentas; numa cliente, o motor, os
  estilos da autora, as regras e os comandos (voltam na instalação).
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


REFAZ_MIDIAS = ("recq_", "quadro_")   # em cache/midias: o recorte dela e o quadro do vídeo dela (o editor refaz)
SO_DA_AUTORA = {"motor", ".claude"}   # numa cliente voltam na instalação (com CLAUDE.md, LEIA-ME.md e os estilos dela)


def da_autora():
    return os.path.isfile(os.path.join(RAIZ, ".autora"))


def guardar(d, p):
    """de cache/ do vídeo entra só o que não se refaz (o storyboard/q fica fora: o editor refaz os quadros)."""
    return os.path.basename(os.path.dirname(d)) == "projetos" and p == "cache"


def gerar_zip(destino, autora=None):
    autora = da_autora() if autora is None else autora
    n = 0
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for d, pastas, arqs in os.walk(RAIZ):
            pastas[:] = [p for p in pastas if (p not in FORA_PASTAS or guardar(d, p)) and not (p == "img" and "composicao" in d)]
            if not autora and d == RAIZ:
                pastas[:] = [p for p in pastas if p not in SO_DA_AUTORA]
                arqs = [a for a in arqs if a not in ("CLAUDE.md", "LEIA-ME.md")]
            if not autora and d == os.path.join(RAIZ, "padroes"):
                pastas[:] = [p for p in pastas if p.startswith("meu-")]
            if os.path.basename(d) == "cache" and os.path.basename(os.path.dirname(os.path.dirname(d))) == "projetos":
                pastas[:] = [p for p in pastas if p == "midias"]
                arqs = [a for a in arqs if a.endswith(".json")]                  # de cache/ do vídeo: os dados e as miniaturas
            if os.path.basename(d) == "midias" and os.path.basename(os.path.dirname(d)) == "cache":
                arqs = [a for a in arqs if not a.startswith(REFAZ_MIDIAS)]
            for a in arqs:
                exemplo = os.path.basename(d) == "exemplo" and os.path.basename(os.path.dirname(os.path.dirname(d))) == "padroes"
                if (a.lower().endswith(FORA_EXT) and not exemplo) or a == ".DS_Store" or a.endswith(("-capcut.zip", ".parte")):   # o projeto do CapCut (~500 MB) é refeito no botão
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
