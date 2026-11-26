"""Espaço livre no disco e o que dá pra apagar (Amanda, 2026-11-19: "mostrar essa mensagem, tipo, você só tem o espaço
livre de tantos gigas. O render está no modo lento porque você tá sem espaço. Pra liberar espaço, aí você pode sugerir
coisas que a pessoa pode apagar. E pode fazer isso por ela").

Com menos de regras.DISCO_MIN_GB (3 GB) livres, o editor avisa (um vídeo de 3 min, do começo ao fim, precisa de ~3 GB;
abaixo de regras.DISCO_RENDER_GB o vídeo final pode não caber). O render não fica mais lento por pouco espaço
(2026-11-22: os quadros vão direto pro vídeo, config.render_env). O entregar.py mostra o aviso na página (cartão de
espera da Entrega) e no chat, com as sugestões abaixo. O Claude oferece apagar com botões e só apaga com o "sim" dela,
item por item.

Dois tipos de sugestão:
  - "do_editor": arquivos que o próprio editor criou e refaz quando precisa (temporários, backups antigos, .zip do CapCut).
    Apagar libera o espaço na hora.
  - "dela": arquivos dela (Lixeira, Downloads, gravações de vídeos já entregues). Só com o "sim" dela. Ir pra Lixeira
    NÃO libera espaço: libera quando a Lixeira é esvaziada (apagar de vez, pedir confirmação dela antes).

Uso:
  python motor/espaco.py ver [--json]              o espaço livre e as sugestões
  python motor/espaco.py liberar <id> --ela-confirmou             apaga um item "do_editor" (temporarios, backups, capcut)
  python motor/espaco.py lixeira "<caminho>" --ela-confirmou      move um arquivo dela pra Lixeira
  python motor/espaco.py esvaziar-lixeira --ela-confirmou         esvazia a Lixeira INTEIRA do computador (apaga de vez)

Nada sai sem o clique dela (Amanda, 2026-11-26: "tudo bem apagar, só que precisa pedir para o cliente confirmar antes,
clicando no botão nativo dentro do chat com o Claude"): os três comandos que apagam recusam sem `--ela-confirmou`, que o
Claude só escreve DEPOIS de perguntar com os botões do chat (um item por pergunta) e ela clicar no sim. Esvaziar a Lixeira
apaga de vez TUDO o que está nela, não só o que o editor colocou: a pergunta tem que dizer isso, com o tamanho.

Modo Drive (pasta de uma cliente com o Google Drive conectado; o motor/armazem.py só existe no pacote delas): a cópia do
computador de uma gravação já entregue nunca vai pra Lixeira por aqui. Sai pelo `motor/armazem.py liberar <slug>`, que
confere cada arquivo no Drive antes de apagar (2026-11-26).
"""
import glob, json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ
import regras

GB = 1e9


def livre_gb():
    return shutil.disk_usage(os.path.expanduser("~")).free / GB


def _tam(p):
    try:
        if os.path.isfile(p):
            return os.path.getsize(p)
        return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs
                   if os.path.isfile(os.path.join(r, f)))
    except OSError:
        return 0


def _lixeira_dir():
    return os.path.expanduser("~/.Trash") if sys.platform == "darwin" else os.path.expanduser("~/.local/share/Trash/files")


def _modo_drive():
    """True só na pasta de uma cliente com o Google Drive conectado (na pasta da autora o armazem.py nem existe)."""
    try:
        import armazem
        return armazem.modo() == "drive"
    except Exception:
        return False


def _copia_do_drive(caminho, raiz=RAIZ):
    """o caminho é uma cópia de trabalho de um vídeo (brutos/, insercoes/, editados/) numa pasta em modo Drive?"""
    if not _modo_drive():
        return False
    c = os.path.realpath(caminho)
    return any(c.startswith(os.path.realpath(os.path.join(raiz, d)) + os.sep) for d in ("brutos", "insercoes", "editados"))


CONFIRMOU = "--ela-confirmou"


def _exigir_sim(o_que, mais=""):
    """os comandos que apagam só rodam com o clique dela no botão do chat (o Claude escreve a marca depois do sim)."""
    if CONFIRMOU not in sys.argv:
        raise SystemExit(f"NÃO APAGUEI NADA. Antes de {o_que}, perguntar a ela com os botões do chat (a caixa de perguntas do "
                         f"Claude, um item por pergunta), dizendo o que sai e quanto libera. {mais}"
                         f"Só depois do clique dela no sim, rodar de novo com {CONFIRMOU}.")


def _backups_antigos():
    zs = sorted(glob.glob(os.path.join(RAIZ, "_backup", "video-editor-*.zip")))
    return zs[:-1]          # o mais recente fica sempre


def sugestoes(raiz=RAIZ):
    """lista de {id, o_que, gb, tipo ("do_editor"|"dela"), como, caminhos} — maior primeiro dentro de cada tipo."""
    out = []
    try:
        import limpar
        t = [a for a in limpar.alvos() if os.path.exists(a)]
        g = sum(_tam(a) for a in t) / GB
        if g >= 0.05:
            out.append({"id": "temporarios", "o_que": "arquivos temporários do editor", "gb": g, "tipo": "do_editor",
                        "como": "o editor refaz quando precisa", "caminhos": t})
    except Exception:
        pass
    b = _backups_antigos()
    if b:
        out.append({"id": "backups", "o_que": (f"{len(b)} cópias de segurança antigas" if len(b) > 1 else "uma cópia de segurança antiga") + " (fica a mais recente)",
                    "gb": sum(_tam(x) for x in b) / GB, "tipo": "do_editor", "como": "a mais recente continua guardada",
                    "caminhos": b})
    z = glob.glob(os.path.join(raiz, "projetos", "*", "entrega", "*-capcut.zip"))
    if z:
        out.append({"id": "capcut", "o_que": "projetos do CapCut já baixados", "gb": sum(_tam(x) for x in z) / GB,
                    "tipo": "do_editor", "como": "o botão do CapCut faz de novo", "caminhos": z})
    lx = _lixeira_dir()
    g = _tam(lx) / GB if os.path.isdir(lx) else 0
    if g >= 0.2:
        out.append({"id": "lixeira", "o_que": "a Lixeira do computador", "gb": g, "tipo": "dela",
                    "como": "esvaziar apaga de vez TUDO o que está na Lixeira, não só o que o editor colocou", "caminhos": [lx]})
    dl = os.path.expanduser("~/Downloads")
    try:      # só os ARQUIVOS soltos de Downloads (somar pastas inteiras podia levar minutos; sem permissão, pula)
        grandes = [e for e in os.scandir(dl) if e.is_file(follow_symlinks=False) and not e.name.startswith(".")
                   and e.stat().st_size >= 300e6]
    except OSError:
        grandes = []
    grandes = [e.path for e in sorted(grandes, key=lambda e: e.stat().st_size, reverse=True)[:5]]
    if grandes:
        for f in grandes:
            out.append({"id": "dl:" + os.path.basename(f), "o_que": f"Downloads: {os.path.basename(f)}", "gb": _tam(f) / GB,
                        "tipo": "dela", "como": "vai pra Lixeira (o espaço volta ao esvaziar a Lixeira)", "caminhos": [f]})
    try:
        reg = json.load(open(os.path.join(raiz, "registro.json"), encoding="utf-8"))
        vs = reg.get("videos", []) if isinstance(reg, dict) else []
        no_drive = _modo_drive()
        for v in vs:
            if isinstance(v, dict) and str(v.get("etapa", "")).startswith("entreg") and v.get("bruto"):
                f = os.path.join(raiz, "brutos", v["bruto"])
                if os.path.isfile(f) and _tam(f) >= 300e6 and no_drive and v.get("slug"):
                    out.append({"id": "bruto:" + v["bruto"], "o_que": f"a cópia no computador da gravação de um vídeo já entregue: {v['bruto']}",
                                "gb": _tam(f) / GB, "tipo": "dela", "slug": v["slug"],
                                "como": "confiro no seu Google Drive e apago só a cópia do computador; a gravação continua no Drive", "caminhos": [f]})
                elif os.path.isfile(f) and _tam(f) >= 300e6:
                    out.append({"id": "bruto:" + v["bruto"], "o_que": f"a gravação de um vídeo já entregue: {v['bruto']}",
                                "gb": _tam(f) / GB, "tipo": "dela",
                                "como": "vai pra Lixeira (o espaço volta ao esvaziar); sem ela não dá pra reeditar esse vídeo", "caminhos": [f]})
    except Exception:
        pass
    ordem = {"do_editor": 0, "dela": 1}
    return sorted(out, key=lambda s: (ordem[s["tipo"]], -s["gb"]))


def comando(s):
    """o comando de cada sugestão, sempre depois do clique dela no botão do chat."""
    if s.get("slug"):
        return f"motor/armazem.py liberar {s['slug']}"
    if s["id"] == "lixeira":
        return f"motor/espaco.py esvaziar-lixeira {CONFIRMOU}"
    if s["tipo"] == "do_editor":
        return f"motor/espaco.py liberar {s['id']} {CONFIRMOU}"
    return f'motor/espaco.py lixeira "{s["caminhos"][0]}" {CONFIRMOU}'


def resumo(livre=None):
    """a frase pra ela (página e chat): quanto tem livre, o que isso causa e o que dá pra apagar."""
    livre = livre_gb() if livre is None else livre
    if livre >= regras.DISCO_MIN_GB:
        return None
    ss = [s for s in sugestoes() if s["gb"] >= 0.05]
    return {"livre_gb": round(livre, 1),
            "texto": (f"Você tem só {livre:.1f} GB livres no computador. ".replace(".", ",", 1)
                      + ("O vídeo final pode não caber: libere espaço antes." if livre < regras.DISCO_RENDER_GB else
                         f"O editor precisa de uns {regras.DISCO_MIN_GB} GB livres pra trabalhar com folga.")),
            "sugestoes": [{"id": s["id"], "o_que": s["o_que"], "gb": round(s["gb"], 1), "tipo": s["tipo"], "como": s["como"]}
                          for s in ss[:8]]}


def liberar(sid):
    s = next((x for x in sugestoes() if x["id"] == sid), None)
    if not s:
        raise SystemExit(f"não achei {sid}")
    if s["tipo"] != "do_editor":
        raise SystemExit("esse é arquivo dela: use 'lixeira' só com o sim dela")
    if sid == "temporarios":
        import limpar
        import trava
        fazendo = any(trava.quem(pd) == "entrega" for pd in glob.glob(os.path.join(RAIZ, "projetos", "*")))
        if fazendo or limpar.renderizando():   # o render usa esses arquivos agora (no Windows o pgrep não existe: vale a trava)
            raise SystemExit("o vídeo final está sendo feito agora: os temporários saem quando ele terminar")
    for c in s["caminhos"]:
        shutil.rmtree(c, ignore_errors=True) if os.path.isdir(c) else (os.remove(c) if os.path.exists(c) else None)
    return s["gb"]


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "ver"
    arg = [a for a in sys.argv[2:] if a != CONFIRMOU]
    if cmd == "ver":
        r = resumo() or {"livre_gb": round(livre_gb(), 1), "texto": "espaço suficiente", "sugestoes":
                         [{k: (round(v, 1) if k == "gb" else v) for k, v in s.items() if k != "caminhos"} for s in sugestoes()]}
        if "--json" in sys.argv:
            print(json.dumps(r, ensure_ascii=False, indent=1))
        else:
            cmds = {s["id"]: comando(s) for s in sugestoes()}
            print(f"{r['livre_gb']} GB livres · {r['texto']}")
            for s in r["sugestoes"]:
                print(f"  [{s['id']}] {s['o_que']}: {s['gb']} GB ({'do editor' if s['tipo'] == 'do_editor' else 'dela'}; {s['como']})"
                      + (f"\n      depois do clique dela no sim: {cmds[s['id']]}" if s["id"] in cmds else ""))
            if r["sugestoes"]:
                print("Nada sai sem o clique dela: perguntar com os botões do chat, um item por pergunta.")
    elif cmd == "liberar":
        _exigir_sim("apagar esse item")
        print(f"liberei {liberar(arg[0]):.1f} GB · {livre_gb():.1f} GB livres agora")
    elif cmd == "lixeira":
        import abandonar
        c = os.path.abspath(arg[0])
        if _copia_do_drive(c):
            raise SystemExit("NÃO APAGUEI NADA. Nesta pasta os vídeos moram no Google Drive: a cópia do computador sai pelo "
                             "`motor/armazem.py liberar <slug do vídeo>`, que confere cada arquivo no Drive antes de apagar "
                             "(perguntar a ela com os botões do chat antes).")
        _exigir_sim(f"mandar pra Lixeira \"{os.path.basename(c)}\"")
        print("na Lixeira:", abandonar.lixeira(c, os.path.basename(c)), "(o espaço volta quando a Lixeira for esvaziada)")
    elif cmd == "esvaziar-lixeira":
        lx = _lixeira_dir()
        try:
            quanto = f" ({len([f for f in os.listdir(lx) if not f.startswith('.')])} itens, {_tam(lx) / GB:.1f} GB)"
        except OSError:        # sem permissão pra olhar a Lixeira: a pergunta vai sem o tamanho
            quanto = ""
        _exigir_sim("esvaziar a Lixeira", f"A pergunta tem que dizer: isso apaga de vez TUDO o que está na Lixeira do computador"
                    f"{quanto}, não só o que o editor colocou lá, e não dá pra desfazer. ")
        if sys.platform == "darwin":
            subprocess.run(["osascript", "-e", 'tell application "Finder" to empty trash'], check=False)
        else:
            for f in os.listdir(lx) if os.path.isdir(lx) else []:
                p = os.path.join(lx, f)
                shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
        print(f"Lixeira esvaziada · {livre_gb():.1f} GB livres agora")
    else:
        raise SystemExit(__doc__)
