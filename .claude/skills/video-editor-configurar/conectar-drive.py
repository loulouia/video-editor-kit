"""Conecta o rclone ao Google Drive (guia: SKILL.md etapa 5.2; plano B: chave-google.md).

Chave usada, nesta ordem: o arquivo passado no comando; a chave já guardada desta pessoa (reconexão);
a chave do editor que vem no pacote (chave-google-editor.json, app "Editor de video" da Amanda, o caminho normal);
por último, um client_secret_*.json recente em Downloads (chave própria, plano B). `--propria` pula a do pacote.
Refaz a conexão "gdrive" do zero, abre o Google no navegador pra ela autorizar e confere a renovação do acesso.
Nunca imprime a chave. Chave própria baixada vai de Downloads pra junto da configuração do rclone.

Uso: ~/.video-skill/bin/python -I .claude/skills/video-editor-configurar/conectar-drive.py [--propria] [arquivo.json]
Saída: uma linha que começa com PRONTO, SEM_ARQUIVO, TIPO_ERRADO, SEM_CHAVE, CHAVE_ESTRANHA, NAO_AUTORIZOU ou FALHOU.
"""
import glob, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request

RECENTE_S = 12 * 3600
CHAVE_PACOTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chave-google-editor.json")


def rclone():
    r = shutil.which("rclone") or os.path.expanduser("~/.local/bin/rclone")
    return r if os.path.exists(r) else None


def pasta_config(r):
    out = subprocess.run([r, "config", "file"], capture_output=True, text=True).stdout.strip().splitlines()
    return os.path.dirname(out[-1]) if out else os.path.expanduser("~/.config/rclone")


def achar_arquivo(r, pedido, propria):
    if pedido:
        return pedido if os.path.exists(pedido) else None
    guardado = os.path.join(pasta_config(r), "chave-google.json")
    if os.path.exists(guardado):
        return guardado
    if not propria and os.path.exists(CHAVE_PACOTE):
        return CHAVE_PACOTE
    baixados = [a for a in glob.glob(os.path.expanduser("~/Downloads/client_secret_*.json"))
                if time.time() - os.path.getmtime(a) < RECENTE_S]
    return max(baixados, key=os.path.getmtime) if baixados else None


def sair(codigo, msg):
    print(msg, flush=True)
    sys.exit(codigo)


def main():
    r = rclone()
    if not r:
        sair(1, "FALHOU: o rclone não está instalado (etapa 5.1).")
    args = [a for a in sys.argv[1:] if a != "--propria"]
    arq = achar_arquivo(r, args[0] if args else None, "--propria" in sys.argv)
    if not arq:
        sair(2, "SEM_ARQUIVO: não achei o arquivo da chave em Downloads (client_secret_….json).")
    try:
        dados = json.load(open(arq, encoding="utf-8"))
    except Exception:
        sair(2, "SEM_ARQUIVO: o arquivo da chave não abriu (baixe de novo).")
    if "installed" not in dados:
        sair(3, "TIPO_ERRADO: a chave não é do tipo 'App para computador'. Criar outra com esse tipo.")
    c = dados["installed"]
    cid, seg = (c.get("client_id") or "").strip(), (c.get("client_secret") or "").strip()
    if not cid.endswith(".apps.googleusercontent.com"):
        sair(4, "CHAVE_ESTRANHA: o ID do cliente não parece certo. Baixar o arquivo de novo.")
    if not seg:
        sair(4, "SEM_CHAVE: o arquivo veio sem a chave secreta (o Google só a entrega na hora de criar). "
                "Criar um cliente novo e clicar em 'Fazer o download do JSON' na janela que aparece.")
    if not re.fullmatch(r"GOCSPX-[A-Za-z0-9_-]{20,40}", seg):
        sair(4, "CHAVE_ESTRANHA: a chave secreta tem um formato estranho. Baixar o arquivo de novo.")

    print("ABRINDO: o Google vai abrir no navegador. Escolher a conta do Drive e clicar em Permitir.", flush=True)
    subprocess.run([r, "config", "delete", "gdrive"], capture_output=True)
    try:
        # stdout tem a config com a chave: vai pro lixo. stderr (link de autorização, sem segredo) continua visível.
        p = subprocess.run([r, "config", "create", "gdrive", "drive", "scope=drive",
                            f"client_id={cid}", f"client_secret={seg}"],
                           stdout=subprocess.DEVNULL, timeout=900)
    except subprocess.TimeoutExpired:
        subprocess.run([r, "config", "delete", "gdrive"], capture_output=True)
        sair(5, "NAO_AUTORIZOU: passaram 15 minutos sem a autorização no navegador. Rodar de novo.")
    if p.returncode:
        sair(6, "FALHOU: o rclone não conseguiu criar a conexão. Se acabou de criar a chave, o Google pode levar "
                "alguns minutos: esperar e rodar de novo.")

    # Confere de verdade: pede ao Google um acesso novo com a chave gravada (é o que acontece a cada hora).
    try:
        conf = json.loads(subprocess.run([r, "config", "dump"], capture_output=True, text=True).stdout)["gdrive"]
        tok = json.loads(conf["token"])
        corpo = urllib.parse.urlencode(dict(client_id=conf["client_id"], client_secret=conf["client_secret"],
                                            refresh_token=tok["refresh_token"], grant_type="refresh_token")).encode()
        urllib.request.urlopen("https://oauth2.googleapis.com/token", corpo, timeout=30)
    except Exception:
        sair(6, "FALHOU: a autorização não se renovou com essa chave. Esperar uns minutos e rodar de novo.")
    if subprocess.run([r, "lsd", "gdrive:"], capture_output=True, timeout=120).returncode:
        sair(6, "FALHOU: conectou, mas não consegui listar o Drive. Conferir se a Google Drive API está ativada.")

    guardado = os.path.join(pasta_config(r), "chave-google.json")
    if os.path.abspath(arq) not in (os.path.abspath(guardado), CHAVE_PACOTE):
        os.makedirs(os.path.dirname(guardado), exist_ok=True)
        shutil.move(arq, guardado)
        os.chmod(guardado, 0o600)
    qual = "do editor" if os.path.abspath(arq) == CHAVE_PACOTE else "dela"
    sair(0, f"PRONTO: Drive conectado com a chave {qual} (renovação do acesso conferida).")


if __name__ == "__main__":
    main()
