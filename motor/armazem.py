"""Onde ficam os vídeos: MODO LOCAL (pastas no Mac) ou MODO DRIVE (Google Drive da pessoa, via rclone).

As pastas são as mesmas nos dois modos (brutos/, insercoes/<bruto>/, editados/, _audio/, _transicoes/, _backup/).
- Modo local: elas são a casa dos vídeos. Nada a fazer aqui.
- Modo Drive: o Drive é a casa; as mesmas pastas no Mac são a CÓPIA DE TRABALHO. O motor sempre lê e grava nas pastas
  do Mac, como no modo local; este módulo baixa o que falta (bruto, inserções, biblioteca) e envia o que é novo
  (inserções, editados, capa, backups). Depois da entrega, o Claude pergunta se pode apagar as cópias do Mac
  (`liberar`), só depois de conferir que tudo está no Drive.

Regras do Drive (nunca quebrar): nunca renomeia, move ou apaga arquivo da pessoa no Drive. A única coisa que o motor
apaga lá são backups antigos que ele mesmo criou em _backup/ (drive.remover_backups_antigos). Envio é sempre `copy`
(acrescenta), nunca `sync` (que apagaria no Drive o que não existe no Mac).

O modo vem de config/ambiente.json: com "configurado": true e um "remote" (ex.: "gdrive:") → Drive; sem isso → local.

Uso (o Claude e as páginas chamam):
  python motor/armazem.py modo                     → "local" ou "drive"
  python motor/armazem.py brutos                   → JSON dos brutos (nome, tamanho, data, id)
  python motor/armazem.py baixar <rel>             → garante a cópia no Mac (modo Drive baixa se faltar)
  python motor/armazem.py baixar-pasta <rel>       → idem pra uma pasta (só o que falta)
  python motor/armazem.py enviar <rel>             → envia pro Drive e CONFERE (tamanho + MD5)
  python motor/armazem.py enviar-fundo <rel>       → envia em segundo plano, sem travar (registra em config/envios.log)
  python motor/armazem.py enviar-pasta <rel>       → envia o que é novo numa pasta (nunca apaga no Drive)
  python motor/armazem.py abrir <rel>              → abre a pasta: Finder (local) ou a pasta do Drive no navegador
  python motor/armazem.py url <rel>                → endereço da pasta no Drive (modo Drive)
  python motor/armazem.py biblioteca               → traz do Drive as músicas, efeitos e transições novas
  python motor/armazem.py espaco <slug>            → quanto se libera apagando as cópias do Mac desse vídeo
  python motor/armazem.py liberar <slug>           → confere no Drive e apaga as cópias do Mac (só com o OK da pessoa)
"""
import datetime, json, os, subprocess, sys, threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAIZ

VIDEO = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi")
BIBLIOTECA = ("_audio/musicas", "_audio/efeitos", "_transicoes")
LOG = os.path.join(RAIZ, "config", "envios.log")


def _amb():
    f = os.path.join(RAIZ, "config", "ambiente.json")
    try:
        return json.load(open(f, encoding="utf-8"))
    except Exception:
        return {}


def modo():
    a = _amb()
    return "drive" if a.get("configurado") and a.get("remote") else "local"


def drive():
    import drive as D
    return D


def local(rel):
    return os.path.join(RAIZ, *rel.strip("/").split("/"))


def _log(msg):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")
    except Exception:
        pass


# ---- listar ---------------------------------------------------------------------------------------------------------
_CACHE = {}
_BUSCANDO = set()        # pastas com a lista sendo buscada no Drive agora, por trás (só dentro da página)
_FALHOU = {}             # quando a última busca de cada pasta falhou: a página não insiste a cada pedido
_TRAVA_LISTA = threading.Lock()
ESPERA_PAGINA_S = 8      # na 1ª vez (sem lista guardada) a página espera só isto pela lista do Drive
INSISTE_S = 60           # depois de uma busca que falhou, a página só tenta de novo passado este tempo


def _na_pagina():
    """True dentro do servidor da página (motor/servidor.py), que atende UM pedido por vez. Lá nenhuma consulta ao Drive
    pode segurar o pedido (2026-11-26: a página pede a lista de vídeos a cada 4 s; com o Drive sem responder, a lista
    esperava minutos e a página inteira parava junto). Nos comandos do Claude (registro.py, preparar.py…) a consulta
    continua esperando a resposta, como sempre."""
    return os.path.basename(sys.argv[0] if sys.argv else "") == "servidor.py"


def _buscar_lista(rel):
    import time
    try:
        v = drive().listar(rel)
        _CACHE[rel] = (time.time(), v)
        _FALHOU.pop(rel, None)
    except Exception as e:
        _FALHOU[rel] = time.time()
        _log(f"ERRO lista {rel}: {str(e)[:160]}")
    finally:
        _BUSCANDO.discard(rel)


def _do_drive(rel, segundos=20):
    """lista do Drive guardada por alguns segundos (a página consulta várias vezes; cada consulta ao Drive leva ~1-3 s).
    Na página, a busca é POR TRÁS: o pedido responde na hora com a última lista que chegou (vazia, se nunca chegou) e a
    nova entra no pedido seguinte."""
    import time
    t, v = _CACHE.get(rel, (0, None))
    velha = v is None or time.time() - t > segundos
    if not _na_pagina():
        if velha:
            v = drive().listar(rel)
            _CACHE[rel] = (time.time(), v)
        return v
    if velha and time.time() - _FALHOU.get(rel, 0) > INSISTE_S:
        with _TRAVA_LISTA:
            comecar = rel not in _BUSCANDO
            if comecar:
                _BUSCANDO.add(rel)
        if comecar:
            th = threading.Thread(target=_buscar_lista, args=(rel,), daemon=True)
            th.start()
            if v is None:
                th.join(ESPERA_PAGINA_S)
    return (_CACHE.get(rel) or (0, None))[1] or []


def listar_brutos():
    """Brutos = só arquivos de vídeo direto em brutos/. Modo Drive: a lista vem do Drive (com o ID do arquivo, que não
    muda se a pessoa renomear); modo local: do disco."""
    if modo() == "drive":
        return [{"nome": f["nome"], "tamanho": f["tamanho"], "data": (f["data"] or "")[:10], "id": f["id"]}
                for f in _do_drive("brutos")
                if "/" not in f["nome"] and f["nome"].lower().endswith(VIDEO) and not f["nome"].startswith(".")]
    pasta = local("brutos")
    out = []
    for nome in os.listdir(pasta) if os.path.isdir(pasta) else []:
        c = os.path.join(pasta, nome)
        if os.path.isfile(c) and nome.lower().endswith(VIDEO) and not nome.startswith("."):
            st = os.stat(c)
            out.append({"nome": nome, "tamanho": st.st_size,
                        "data": datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d")})
    return out


def listar(rel):
    """Nomes dos arquivos direto numa pasta. Modo Drive: o que está no Drive (mais o que só existe no Mac, ainda sendo
    enviado), pra numeração de versões (-v2, -v3) nunca repetir um nome."""
    nomes = set()
    p = local(rel)
    if os.path.isdir(p):
        nomes |= {n for n in os.listdir(p) if os.path.isfile(os.path.join(p, n)) and not n.startswith(".")}
    if modo() == "drive":
        nomes |= {f["nome"] for f in drive().listar(rel) if "/" not in f["nome"]}
    return sorted(nomes)


def sobras_de_envio(rel, arquivo, entregas=None):
    """Nomes em `rel` que são sobra de um envio que falhou antes (2026-11-26): cópia que ficou SÓ no Mac, igual ao
    `arquivo` que vai ser entregue agora (mesmo tamanho) e que não é de nenhuma entrega registrada. A nova tentativa usa
    esse mesmo nome, em vez de virar -v2 e deixar a primeira cópia esquecida no Mac. Modo local: nada (conjunto vazio)."""
    if modo() != "drive" or not os.path.isfile(arquivo):
        return set()
    p = local(rel)
    if not os.path.isdir(p):
        return set()
    no_drive = {f["nome"] for f in drive().listar(rel) if "/" not in f["nome"]}
    registradas = {os.path.basename((e or {}).get("arquivo") or "") for e in (entregas or [])}
    tam = os.path.getsize(arquivo)
    return {n for n in os.listdir(p)
            if not n.startswith(".") and os.path.isfile(os.path.join(p, n)) and n not in no_drive and n not in registradas
            and os.path.getsize(os.path.join(p, n)) == tam}


# ---- baixar ---------------------------------------------------------------------------------------------------------
_PARCIAL = __import__("re").compile(r"\.[0-9a-f]{8}\.partial$")     # o arquivo temporário do próprio rclone


def sobras(caminho, parado_ha=0):
    """Apaga o que um download interrompido deixa no Mac (2026-11-26): o `.parte` do editor e o temporário do rclone
    (`<nome>.<código>.partial`), que ninguém apagava e ia ocupando espaço. `caminho` = o arquivo de destino (saem o
    `.parte` dele e os temporários dele) ou uma pasta (saem só os temporários do rclone de dentro dela, parados há pelo
    menos `parado_ha` segundos, pra nunca tirar o de um download que está andando). Nunca um arquivo dela."""
    import glob, time
    if os.path.isdir(caminho):
        alvos = [os.path.join(d, a) for d, _, aa in os.walk(caminho) for a in aa if _PARCIAL.search(a)]
    else:
        alvos = [caminho + ".parte"] + [a for a in glob.glob(glob.escape(caminho) + ".parte.*") if _PARCIAL.search(a)]
    n = 0
    for a in alvos:
        try:
            if os.path.isfile(a) and time.time() - os.path.getmtime(a) >= parado_ha:
                os.remove(a); n += 1
        except OSError:
            pass
    if n:
        _log(f"limpei {n} sobra(s) de download interrompido em {os.path.relpath(caminho, RAIZ)}")
    return n


def garantir(rel):
    """Caminho no Mac do arquivo `rel`. Modo Drive: baixa se ainda não está no Mac (ou se veio pela metade)."""
    p = local(rel)
    if modo() == "drive":
        pasta, nome = os.path.split(rel.strip("/"))
        remoto = next((f for f in drive().listar(pasta) if f["nome"] == nome), None)
        if remoto and (not os.path.exists(p) or os.path.getsize(p) != remoto["tamanho"]):
            mb = remoto["tamanho"] / 1e6
            print(f"baixando do Drive: {rel} ({mb:.0f} MB, uns {max(1, round(mb / 5 / 60))} min)", file=sys.stderr, flush=True)
            try:
                drive().baixar(rel, p + ".parte", remoto["tamanho"])     # com limite de tempo pelo tamanho (drive.limite)
            except Exception:
                sobras(p)       # pela metade não fica (o .parte e o temporário do rclone): a próxima tentativa começa limpa
                raise
            os.replace(p + ".parte", p)
    return p


def garantir_pasta(rel):
    """Pasta `rel` no Mac. Modo Drive: traz do Drive só o que falta (nunca apaga nada no Mac nem no Drive)."""
    p = local(rel)
    if modo() == "drive":
        os.makedirs(p, exist_ok=True)
        sobras(p, parado_ha=120)        # o que um download interrompido antes deixou nesta pasta
        r = drive().rc("copy", drive().caminho(rel), p, check=False, timeout=1800)
        if r.returncode and "directory not found" not in r.stderr:
            raise RuntimeError(r.stderr.strip())
    return p


def biblioteca():
    """Modo Drive: traz pro Mac as músicas, efeitos e transições novas da biblioteca do Drive (só o que falta: rápido
    depois da primeira vez). As pastas do Mac são a biblioteca que o motor usa."""
    if modo() != "drive":
        return {"modo": "local"}
    out = {}
    for rel in BIBLIOTECA:
        try:
            garantir_pasta(rel)
            out[rel] = len([n for n in os.listdir(local(rel)) if not n.startswith(".")])
        except Exception as e:
            out[rel] = f"erro: {str(e)[:120]}"
    return out


# ---- enviar ---------------------------------------------------------------------------------------------------------
_SEM_REDE = {}      # quando o envio de cada arquivo falhou por falta de rede


def enviar(rel):
    """Envia o arquivo `rel` do Mac pro Drive e confere (tamanho + MD5). Modo local: nada a fazer (True)."""
    if modo() != "drive":
        return True
    rel = rel.strip("/")
    if rel.startswith("brutos/"):
        # A gravação dela nunca é trocada no Drive (2026-11-26): um vídeo novo com o nome de outra gravação que já está
        # no Drive era enviado por cima da antiga, e o editor respondia "conferido".
        pasta, nome = os.path.split(rel)
        try:
            remoto = next((f for f in drive().listar(pasta) if f["nome"] == nome), None)
        except Exception as e:      # sem internet: sem saber o que há no Drive, nada é enviado (nunca arriscar trocar a antiga)
            _log(f"ERRO {rel}: {str(e)[:200]}")
            print(f"NÃO ENVIEI pro Drive: {rel}. A internet caiu ou o Google Drive não respondeu; nada foi perdido e o arquivo "
                  f"continua no Mac. Tentar de novo quando a internet voltar. (detalhe técnico: {str(e).strip()[:160]})",
                  file=sys.stderr, flush=True)
            return False
        aqui = local(rel)
        if remoto:
            if not os.path.exists(aqui) or (remoto["tamanho"] == os.path.getsize(aqui)
                                            and (not remoto["md5"] or remoto["md5"] == drive().md5(aqui))):
                _log("ok (já estava no Drive) " + rel)
                return True
            _log("RECUSADO (outro vídeo com o mesmo nome no Drive) " + rel)
            print(f"NÃO ENVIEI: no Drive já existe OUTRO vídeo com o nome \"{nome}\". Nada foi trocado no Drive. Copiar o vídeo "
                  "novo de novo, do lugar de onde ele veio, com motor/registro.py copiar (ele ganha ' (2)' no nome) e enviar "
                  "esse; dizer a ela o nome novo.", file=sys.stderr, flush=True)
            return False
    import time
    if time.time() - _SEM_REDE.get(rel, 0) < 30:      # acabou de falhar por falta de rede: a 2ª tentativa colada não espera tudo de novo
        return False
    try:
        ok = drive().enviar(local(rel), rel)
    except Exception as e:
        # sem internet ou o Drive não respondeu (2026-11-26): antes isso estourava um erro técnico em inglês no meio da
        # entrega, no lugar do aviso que manda tentar de novo sem refazer o vídeo
        _SEM_REDE[rel] = time.time()
        _log(f"ERRO {rel}: {str(e)[:200]}")
        print(f"NÃO ENVIEI pro Drive: {rel}. A internet caiu ou o Google Drive não respondeu; nada foi perdido e o arquivo "
              f"continua no Mac. Tentar de novo quando a internet voltar. (detalhe técnico: {str(e).strip()[:160]})",
              file=sys.stderr, flush=True)
        return False
    _log(("ok " if ok else "FALHOU ") + rel)
    return ok


def enviar_fundo(rel):
    """Envia em segundo plano (imagem nova da página, opção guardada...): a edição não espera. Modo local: nada."""
    if modo() != "drive":
        return
    def _vai():
        try:
            if not enviar(rel):
                enviar(rel)          # uma segunda tentativa
        except Exception as e:
            _log(f"ERRO {rel}: {str(e)[:200]}")
    threading.Thread(target=_vai, daemon=False).start()


def enviar_fundo_processo(rel):
    """Como enviar_fundo, mas num processo à parte (pra scripts que terminam logo depois de gravar)."""
    if modo() != "drive":
        return
    subprocess.Popen([sys.executable, "-I", os.path.abspath(__file__), "enviar", rel],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def enviar_pasta(rel):
    """Envia o que é novo ou mudou na pasta `rel` (copy: nunca apaga nada no Drive). Modo local: nada."""
    if modo() != "drive" or not os.path.isdir(local(rel)):
        return True
    r = drive().rc("copy", local(rel), drive().caminho(rel), "--exclude", ".*", "--exclude", "*.parte",
                   check=False, timeout=3600)
    _log(("ok pasta " if r.returncode == 0 else "FALHOU pasta ") + rel)
    return r.returncode == 0


# ---- abrir pasta ----------------------------------------------------------------------------------------------------
def url(rel):
    """Endereço da pasta `rel` no Drive (cria a pasta se não existir). None no modo local."""
    if modo() != "drive":
        return None
    D = drive()
    D.rc("mkdir", D.caminho(rel), check=False)
    pai, nome = os.path.split(rel.strip("/"))
    r = D.rc("lsjson", "--dirs-only", D.caminho(pai), check=False, timeout=60)
    for d in json.loads(r.stdout or "[]") if r.returncode == 0 else []:
        if d.get("Path") == nome and d.get("ID"):
            return "https://drive.google.com/drive/folders/" + d["ID"]
    return None


def abrir(rel):
    """Abre a pasta pra pessoa: no modo local, no Finder; no modo Drive, a pasta do Drive no navegador."""
    if modo() == "drive":
        u = url(rel)
        if u:
            subprocess.Popen(["open", u])
        return u
    p = local(rel)
    os.makedirs(p, exist_ok=True)
    subprocess.Popen(["open", p])
    return p


# ---- depois da entrega: liberar o Mac ------------------------------------------------------------------------------
def _projeto(slug):
    return json.load(open(os.path.join(RAIZ, "projetos", slug, "projeto.json"), encoding="utf-8"))


def copias(slug):
    """As cópias do Mac que o Drive já guarda, deste vídeo: bruto(s), inserções e o(s) editado(s) entregue(s)."""
    p = _projeto(slug)
    out = [f"brutos/{b}" for b in (p.get("brutos") or [p.get("bruto")]) if b]
    ins = f"insercoes/{os.path.splitext(p.get('bruto') or '')[0]}"
    if os.path.isdir(local(ins)):
        for d, _, aa in os.walk(local(ins)):
            out += [os.path.relpath(os.path.join(d, a), RAIZ).replace(os.sep, "/") for a in aa if not a.startswith(".")]
    for e in p.get("entregas", []):
        nome = os.path.basename(e.get("arquivo", ""))
        if nome:
            out.append(f"editados/{nome}")
            base = os.path.splitext(nome)[0]
            out += [f"editados/{x}" for x in (f"{base}-capa.jpg", f"{base}-legenda.txt") if os.path.exists(local(f"editados/{x}"))]
    # sem repetidos (2026-11-26): duas entregas com o mesmo nome de arquivo punham o vídeo duas vezes na lista, e o
    # `liberar` quebrava ao procurar pela 2ª vez a cópia que tinha acabado de apagar
    return [r for r in dict.fromkeys(out) if os.path.exists(local(r))]


def espaco(slug):
    return sum(os.path.getsize(local(r)) for r in copias(slug))


def liberar(slug):
    """Apaga do Mac as cópias que o Drive já guarda — cada uma só depois de conferir que no Drive existe o mesmo arquivo
    (mesmo tamanho). O que não estiver no Drive é enviado antes; se o envio falhar, fica no Mac."""
    if modo() != "drive":
        return {"modo": "local", "liberado_mb": 0, "ficou": []}
    D = drive()
    liberado, ficou = 0, []
    por_pasta = {}
    for rel in copias(slug):
        pasta, nome = os.path.split(rel)
        if pasta not in por_pasta:
            por_pasta[pasta] = {f["nome"]: f for f in D.listar(pasta)}
        remoto = por_pasta[pasta].get(nome)
        if not os.path.exists(local(rel)):      # já saiu do Mac: nada a fazer
            continue
        tam = os.path.getsize(local(rel))
        if not remoto or remoto["tamanho"] != tam:
            if not enviar(rel):
                ficou.append(rel); continue
        os.remove(local(rel)); liberado += tam
    for rel in ("insercoes",):
        for d, pastas, aa in sorted(os.walk(local(rel)), key=lambda x: -len(x[0])):   # pastas que ficaram vazias
            if d != local(rel) and not os.listdir(d):
                os.rmdir(d)
    return {"modo": "drive", "liberado_mb": round(liberado / 1e6), "ficou": ficou}


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else "modo"
    if cmd == "modo":
        print(modo())
    elif cmd == "brutos":
        print(json.dumps(listar_brutos(), ensure_ascii=False, indent=1))
    elif cmd == "baixar":
        print(garantir(a[1]))
    elif cmd == "baixar-pasta":
        print(garantir_pasta(a[1]))
    elif cmd == "enviar":
        ok = enviar(a[1]); print("conferido" if ok else "FALHOU"); sys.exit(0 if ok else 1)
    elif cmd == "enviar-fundo":
        enviar_fundo_processo(a[1]); print("enviando em segundo plano")
    elif cmd == "enviar-pasta":
        ok = enviar_pasta(a[1]); print("ok" if ok else "FALHOU"); sys.exit(0 if ok else 1)
    elif cmd == "abrir":
        print(abrir(a[1]) or "")
    elif cmd == "url":
        print(url(a[1]) or "")
    elif cmd == "biblioteca":
        print(json.dumps(biblioteca(), ensure_ascii=False))
    elif cmd == "espaco":
        print(json.dumps({"mb": round(espaco(a[1]) / 1e6), "arquivos": copias(a[1])}, ensure_ascii=False, indent=1))
    elif cmd == "liberar":
        print(json.dumps(liberar(a[1]), ensure_ascii=False))
    else:
        sys.exit(__doc__)
