"""Atualiza o editor de vídeo a partir do GitHub, sem precisar do programa git.

Pra instalações feitas pelo zip (sem pasta .git). Baixa a versão nova pela web (curl, que todo Mac tem)
e troca só as partes que são da autora: motor/, padroes/<cada padrão>, .claude/ (comandos, hook, painel),
CLAUDE.md, LEIA-ME.md. Nunca toca nos dados da pessoa: marcas/, config/, projetos/, registro.json, nem nas pastas
de mídia (brutos/, insercoes/, editados/, _audio/, _transicoes/, _backup/).

O que a pessoa mudou nessas partes é sobrescrito (decisão da autora), mas antes de trocar guarda uma cópia
em config/backups-atualizacao/ (as 3 mais recentes). Se algo falhar no meio, desfaz tudo.

Uso (de dentro da pasta do editor):
  python3 motor/atualizar.py checar     → JSON: {"disponivel", "local", "remoto", "mudancas"}
  python3 motor/atualizar.py aviso      → procura agora e diz em uma linha o que fazer (começo de cada vídeo: --video)
  python3 motor/atualizar.py registro   → as últimas procuras (quando, onde, o resultado) de config/atualizacao-checagem.json
  python3 motor/atualizar.py hook-mensagem → hook de cada mensagem (no máximo uma procura por hora)
  python3 motor/atualizar.py aplicar    → baixa e instala a versão mais recente
  python3 motor/atualizar.py desfazer   → volta pra versão de antes da última atualização (usa a cópia guardada)
  python3 motor/atualizar.py aplicar --zip <arquivo.zip>   → instala de um zip local (testes)

Se `python3` não funcionar, usar `~/.video-skill/bin/python` (criado no setup) no lugar.

Só biblioteca padrão do Python.
"""
import json, os, re, shutil, subprocess, sys, zipfile
from datetime import datetime

REPO = "loulouia/video-editor-kit"
RAMO = "main"
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ARQ_VERSAO = os.path.join(RAIZ, "config", "versao.json")
PASTA_BACKUP = os.path.join(RAIZ, "config", "backups-atualizacao")
MANTER_BACKUPS = 3
TMP_NOVO = os.path.join(RAIZ, ".atualizacao-novo")
TMP_ANTIGO = os.path.join(RAIZ, ".atualizacao-antigo")

# Dados da pessoa: nunca tocados, mesmo que venham na versão nova.
PROTEGIDOS = {"marcas", "config", "projetos", "registro.json", "editados", "saida", ".git",
              ".claude/settings.local.json",
              # pastas de mídia (modo local: os vídeos da pessoa; modo Drive: a cópia de trabalho no Mac) e dados dela
              "brutos", "insercoes", "_audio", "_transicoes", "_backup", "_historico", "semana.json", ".autora"}
# Pastas em que cada item é trocado separadamente (ex.: um padrão criado pela pessoa, que não existe
# na versão nova, continua lá). Fora delas, cada item é trocado inteiro (ex.: motor/).
DESCER = {"", ".claude", "padroes", ".claude/skills", ".claude/mods"}
IGNORAR = {".DS_Store", "__pycache__"}
# Sobras de versões antigas do editor que não são mais usadas: a atualização apaga (com cópia no backup).
OBSOLETOS = (".claude/painel.html", ".claude/mods/video-editor-painel")
# Sem estes, o zip baixado não é o editor: não instala.
OBRIGATORIOS = ("motor/inicio.py", "motor/atualizar.py", "CLAUDE.md", ".claude/settings.json")


class Erro(Exception):
    pass


SEM_INTERNET = ("não consegui baixar do GitHub (sem internet ou o site não respondeu). Nada foi trocado. "
                "Confira a conexão e tente de novo daqui a alguns minutos")


def curl(url, saida=None, tempo=20, cabecalhos=(), tentativas=3):
    cmd = ["curl", "-fsSL", "--max-time", str(tempo), "--retry", str(tentativas - 1), "--retry-delay", "3"]
    for h in cabecalhos:
        cmd += ["-H", h]
    if saida:
        cmd += ["-o", saida]
    cmd.append(url)
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=(tempo + 5) * tentativas + 10)
    except (OSError, subprocess.TimeoutExpired):
        raise Erro(SEM_INTERNET)
    if r.returncode != 0:
        raise Erro(SEM_INTERNET + f" [detalhe técnico: {r.stderr.decode(errors='replace').strip()[:150]}]")
    return r.stdout.decode(errors="replace")


def versao_local():
    try:
        with open(ARQ_VERSAO) as f:
            return json.load(f).get("commit") or None
    except Exception:
        return None


def versao_remota(tempo=8):
    sha = curl(f"https://api.github.com/repos/{REPO}/commits/{RAMO}", tempo=tempo, tentativas=1,
               cabecalhos=("Accept: application/vnd.github.sha",)).strip()
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise Erro("resposta inesperada do GitHub ao consultar a versão")
    return sha


def mudancas(local, remoto, tempo=8):
    """Títulos das mudanças entre a versão instalada e a nova (vazio se não der pra saber)."""
    if not local:
        return []
    try:
        dados = json.loads(curl(f"https://api.github.com/repos/{REPO}/compare/{local}...{remoto}", tempo=tempo,
                                tentativas=1))
        return [c["commit"]["message"].splitlines()[0] for c in dados.get("commits", [])]
    except Exception:
        return []


def checar(tempo=8):
    local = versao_local()
    remoto = versao_remota(tempo)
    disponivel = local != remoto
    return {"disponivel": disponivel, "local": local, "remoto": remoto,
            "mudancas": mudancas(local, remoto, tempo) if disponivel else []}


# ---- Aviso de atualização que não se perde (Amanda, 2026-11-27: a Mariana começou um vídeo novo e o Claude não
# perguntou da atualização). Antes o editor só procurava ao abrir uma conversa nova e, se falhasse, ficava quieto.
# Agora procura também a cada mensagem (no máximo uma vez por hora, pelo hook UserPromptSubmit) e no começo de cada
# vídeo (cliente.md), avisa quando não conseguiu conferir e guarda um registro de cada procura em config/.
ARQ_CHECAGEM = os.path.join(RAIZ, "config", "atualizacao-checagem.json")
MANTER_HISTORICO = 30
INTERVALO_MIN = 60          # minutos entre duas procuras pelo hook das mensagens
INTERVALO_FALHA_MIN = 10    # depois de uma procura que falhou, tenta de novo mais cedo


def ler_checagem():
    try:
        with open(ARQ_CHECAGEM, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def gravar_checagem(d):
    try:
        os.makedirs(os.path.dirname(ARQ_CHECAGEM), exist_ok=True)
        tmp = ARQ_CHECAGEM + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ARQ_CHECAGEM)
    except Exception:
        pass   # o registro nunca atrapalha o editor


def checar_e_registrar(momento, tempo=6, com_mudancas=True):
    """Procura a versão nova e guarda o resultado. Nunca levanta erro: falha vira {"falhou": True, "erro": ...}."""
    agora = datetime.now().isoformat(timespec="seconds")
    try:
        local = versao_local()
        remoto = versao_remota(tempo)
        disp = local != remoto
        info = {"disponivel": disp, "local": local, "remoto": remoto,
                "mudancas": mudancas(local, remoto, tempo) if (disp and com_mudancas) else []}
        linha = {"quando": agora, "momento": momento, "resultado": "disponivel" if disp else "em_dia",
                 "instalada": (local or "")[:7], "github": remoto[:7]}
    except Exception as e:
        info = {"falhou": True, "erro": str(e)[:200], "disponivel": False}
        linha = {"quando": agora, "momento": momento, "resultado": "falhou", "erro": str(e)[:200]}
    d = ler_checagem()
    d["ultima"] = dict(linha, remoto=info.get("remoto"))
    d["historico"] = ([linha] + [x for x in d.get("historico", []) if isinstance(x, dict)])[:MANTER_HISTORICO]
    gravar_checagem(d)
    return info


def videos_em_andamento():
    try:
        with open(os.path.join(RAIZ, "registro.json"), encoding="utf-8") as f:
            reg = json.load(f)
        return [f"{v['bruto']} ({v['etapa']})" for v in reg.get("videos", [])
                if v.get("etapa") not in ("novo", "entregue", "abandonado")]
    except Exception:
        return []


def texto_aviso(info):
    """O recado pro Claude (vazio quando o editor está em dia)."""
    if info.get("falhou"):
        return ("[atualização] NÃO CONSEGUI CONFERIR se tem atualização do editor (sem internet ou o GitHub não respondeu). "
                "Antes de começar ou continuar um vídeo, conferir de novo você mesmo (motor/atualizar.py aviso). Se ainda "
                "falhar, dizer em uma frase simples que não deu pra conferir agora e seguir. ")
    if not info.get("disponivel"):
        return ""
    lista = info.get("mudancas") or []
    resumo = ("; ".join(lista[:5]) + (f" (+{len(lista) - 5} mais)" if len(lista) > 5 else "")) if lista else ""
    andamento = videos_em_andamento()
    aviso_andamento = (f" ATENÇÃO: há vídeo(s) em andamento: {', '.join(andamento[:5])}. Na pergunta, acrescentar: "
                       "'Você tem vídeo em edição. Se atualizar agora, ele pode mudar de aparência quando eu montar de "
                       "novo (o estilo pode ter mudado). Prefere terminar e entregar antes, ou atualizar agora?'"
                       ) if andamento else ""
    return ("[atualização] OBRIGATÓRIO, ANTES DE QUALQUER OUTRA COISA (inclusive antes de começar ou continuar um vídeo): "
            "ATUALIZAÇÃO DISPONÍVEL" + (f" (mudanças: {resumo})" if resumo else "") + ". "
            "Perguntar em linguagem simples, com botões: 'Tem uma atualização do editor de vídeo. Quer que eu atualize "
            "agora? Seus vídeos, sua marca e a conexão com o Drive não mudam.' Se a pessoa disser sim, rodar você mesmo o "
            "fluxo do /video-editor-atualizar; se disser não, seguir com o pedido dela e não perguntar de novo nesta "
            "conversa." + aviso_andamento + " ")


def marcar_avisado(sessao, chave):
    """Guarda que esta conversa já recebeu o recado desta versão (ou da falha), pra não repetir a cada mensagem."""
    if not sessao:
        return
    d = ler_checagem()
    av = [x for x in d.get("avisados", []) if isinstance(x, str)]
    marca = f"{sessao}|{chave}"
    if marca not in av:
        d["avisados"] = ([marca] + av)[:40]
        gravar_checagem(d)


def ja_avisado(sessao, chave):
    return bool(sessao) and f"{sessao}|{chave}" in ler_checagem().get("avisados", [])


def chave_aviso(info):
    return "falhou" if info.get("falhou") else (info.get("remoto") or "")[:12]


def minutos_desde(quando):
    try:
        return (datetime.now() - datetime.fromisoformat(quando)).total_seconds() / 60
    except Exception:
        return 1e9


def aviso_da_mensagem(sessao):
    """Hook UserPromptSubmit: no máximo uma procura por hora (10 min depois de uma falha); o recado de uma versão
    aparece uma vez por conversa (o de "não consegui conferir" também)."""
    if pasta_da_autora():
        return ""
    ult = ler_checagem().get("ultima") or {}
    espera = INTERVALO_FALHA_MIN if ult.get("resultado") == "falhou" else INTERVALO_MIN
    if ult and minutos_desde(ult.get("quando", "")) < espera:
        if ult.get("resultado") == "disponivel":
            if versao_local() == ult.get("remoto"):
                return ""       # já atualizou depois da procura
            info = {"disponivel": True, "remoto": ult.get("remoto"), "mudancas": []}
        elif ult.get("resultado") == "falhou":
            info = {"falhou": True}
        else:
            return ""           # procurou há pouco e está em dia
    else:
        info = checar_e_registrar("mensagem", tempo=4, com_mudancas=False)
    if not info.get("disponivel") and not info.get("falhou"):
        return ""
    chave = chave_aviso(info)
    if ja_avisado(sessao, chave):
        return ""
    marcar_avisado(sessao, chave)
    return texto_aviso(info)


def ler_entrada_hook():
    """O JSON que o Claude Code manda pro hook (session_id). Rodado à mão, sem nada na entrada: {}."""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return {}
        if os.name != "nt":            # nada chegou em 2 s (entrada aberta e vazia): segue sem ela, nunca espera pra sempre
            import select
            if not select.select([sys.stdin], [], [], 2)[0]:
                return {}
        t = sys.stdin.read()
        return json.loads(t) if t.strip() else {}
    except Exception:
        return {}


def unidades(base, rel=""):
    """Itens que a atualização troca, relativos à raiz (só os que vêm na versão nova)."""
    saida = []
    for nome in sorted(os.listdir(os.path.join(base, rel))):
        r = f"{rel}/{nome}" if rel else nome
        if nome in IGNORAR or r in PROTEGIDOS:
            continue
        if r in DESCER and os.path.isdir(os.path.join(base, r)):
            saida += unidades(base, r)
        else:
            saida.append(r)
    return saida


def extrair(arquivo_zip, destino):
    """Extrai o zip do GitHub (que tem uma pasta de topo) direto em `destino`, mantendo permissões."""
    destino_abs = os.path.abspath(destino)
    with zipfile.ZipFile(arquivo_zip) as z:
        nomes = [i.filename for i in z.infolist() if i.filename.strip("/")]
        topos = {n.split("/", 1)[0] for n in nomes}
        prefixo = (topos.pop() + "/") if len(topos) == 1 and all("/" in n for n in nomes) else ""
        for info in z.infolist():
            rel = info.filename[len(prefixo):] if info.filename.startswith(prefixo) else info.filename
            if not rel.strip("/"):
                continue
            alvo = os.path.abspath(os.path.join(destino_abs, rel))
            if not alvo.startswith(destino_abs + os.sep):
                raise Erro(f"caminho suspeito no zip: {info.filename}")
            if info.is_dir():
                os.makedirs(alvo, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(alvo), exist_ok=True)
            with z.open(info) as src, open(alvo, "wb") as dst:
                shutil.copyfileobj(src, dst)
            modo = (info.external_attr >> 16) & 0o777
            if modo:
                os.chmod(alvo, modo)


MANIFESTO = "_atualizacao.json"  # dentro do zip de cópia: itens trocados e versão anterior (usado pelo desfazer)


def fazer_backup(itens):
    """Zip com o estado atual de tudo que vai ser trocado. Mantém os MANTER_BACKUPS mais recentes."""
    os.makedirs(PASTA_BACKUP, exist_ok=True)
    nome = os.path.join(PASTA_BACKUP, f"antes-da-atualizacao-{datetime.now():%Y-%m-%d-%H%M%S}.zip")
    with zipfile.ZipFile(nome, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(MANIFESTO, json.dumps({"itens": itens, "versao_anterior": versao_local()}, indent=2))
        for u in itens:
            p = os.path.join(RAIZ, u)
            if os.path.isfile(p):
                z.write(p, u)
            elif os.path.isdir(p):
                for pasta, subs, arqs in os.walk(p):
                    subs[:] = [s for s in subs if s not in IGNORAR]
                    for a in arqs:
                        if a in IGNORAR:
                            continue
                        cheio = os.path.join(pasta, a)
                        z.write(cheio, os.path.relpath(cheio, RAIZ))
    antigos = sorted(f for f in os.listdir(PASTA_BACKUP) if f.startswith("antes-da-atualizacao-"))
    for f in antigos[:-MANTER_BACKUPS]:
        os.remove(os.path.join(PASTA_BACKUP, f))
    return nome


def remover(p):
    if os.path.isdir(p) and not os.path.islink(p):
        shutil.rmtree(p)
    elif os.path.lexists(p):
        os.remove(p)


def obsoletos_presentes():
    return [o for o in OBSOLETOS if os.path.lexists(os.path.join(RAIZ, o))]


def limpar_vazias():
    p = os.path.join(RAIZ, ".claude", "mods")
    if os.path.isdir(p) and not [f for f in os.listdir(p) if f not in IGNORAR]:
        shutil.rmtree(p)


def limpar_obsoletos():
    """Apaga as sobras de versões antigas (OBSOLETOS). Chamado no início de cada sessão do cliente, porque a primeira
    atualização roda o atualizador antigo, que não conhece esta lista. Nunca na pasta da autora."""
    if pasta_da_autora():
        return []
    feitos = obsoletos_presentes()
    for o in feitos:
        remover(os.path.join(RAIZ, o))
    limpar_vazias()
    return feitos


AVISO_PASTA_DE_CIMA = """# Editor de vídeo

Se ela quiser editar um vídeo: o editor fica na pasta `{pasta}`, aqui dentro, e só funciona com a conversa aberta nela.
Antes de qualquer coisa, peça pra ela abrir a conversa nessa pasta: embaixo da caixa de mensagem, clicar na pasta,
**Abrir pasta…** e escolher **{pasta}**. Depois é só escrever "oi" lá.
"""


def aviso_pasta_de_cima():
    """o aviso na pasta de cima do editor (Amanda, 2026-12-09: uma cliente abria o Claude na pasta de cima e o editor nunca
    funcionava): um CLAUDE.md curto que faz o Claude pedir pra abrir a pasta do editor. Só se a pasta de cima não tiver um
    (nunca mexe no que é dela) e nunca na pasta pessoal nem na raiz do disco. Devolve True se criou."""
    if pasta_da_autora():
        return False
    cima = os.path.dirname(RAIZ)
    if cima == os.path.expanduser("~") or os.path.dirname(cima) == cima or not os.path.isdir(cima):
        return False
    f = os.path.join(cima, "CLAUDE.md")
    if os.path.lexists(f):
        return False
    try:
        open(f, "w", encoding="utf-8").write(AVISO_PASTA_DE_CIMA.format(pasta=os.path.basename(RAIZ)))
        return True
    except OSError:
        return False


def pasta_de_memoria(pasta):
    """onde o Claude Code guarda as anotações de uma pasta (~/.claude/projects/<o caminho com "-">/memory)."""
    return os.path.join(os.path.expanduser("~"), ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", pasta), "memory")


def anotacoes_antigas():
    """as anotações que o Claude guardou quando ela abria a pasta de cima (Amanda, 2026-12-09, "Perguntar e guardar na
    marca"): [(arquivo, nome, descrição)], vazio se não houver ou se ela já respondeu (config/anotacoes-antigas.json)."""
    if pasta_da_autora() or os.path.exists(os.path.join(RAIZ, "config", "anotacoes-antigas.json")):
        return []
    d = pasta_de_memoria(os.path.dirname(RAIZ))
    out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not f.endswith(".md") or f == "MEMORY.md":
            continue
        try:
            t = open(os.path.join(d, f), encoding="utf-8").read()
        except OSError:
            continue
        nome = (re.search(r"^name:\s*(.+)$", t, re.M) or [None, f[:-3]])[1].strip()
        desc = (re.search(r"^description:\s*(.+)$", t, re.M) or [None, ""])[1].strip().strip('"')
        out.append((os.path.join(d, f), nome, desc))
    return out


def anotacoes_feitas():
    """ela já respondeu sobre as anotações antigas: não pergunta de novo (nada é apagado)."""
    os.makedirs(os.path.join(RAIZ, "config"), exist_ok=True)
    json.dump({"feito": datetime.now().isoformat(timespec="seconds")},
              open(os.path.join(RAIZ, "config", "anotacoes-antigas.json"), "w", encoding="utf-8"), ensure_ascii=False)


def pasta_da_autora(raiz=None):
    """A pasta de trabalho da autora: tem o arquivo-marcador `.autora` (ignorado pelo git, nunca vai pros clientes) ou o
    repositório git com a marca dela. Só ela atualiza com git; todo cliente atualiza por aqui, mesmo que tenha instalado
    com git (git no Mac exige as ferramentas da Apple)."""
    raiz = raiz or RAIZ
    return os.path.exists(os.path.join(raiz, ".autora")) or \
        (os.path.isdir(os.path.join(raiz, ".git")) and os.path.isdir(os.path.join(raiz, "marcas", "amanda")))


def checar_pasta():
    if pasta_da_autora():
        raise Erro("esta é a pasta de trabalho da autora (git). Nela, atualizar é com git pull, não com este script")
    if not (os.path.isdir(os.path.join(RAIZ, "motor")) and os.path.isfile(os.path.join(RAIZ, "CLAUDE.md"))):
        raise Erro(f"{RAIZ} não parece a pasta do editor de vídeo (falta motor/ ou CLAUDE.md). "
                   "Rode de dentro da pasta do editor (a que tem as pastas motor e padroes)")


def trocar(origem, itens, guarda):
    """Troca cada item da raiz pelo de `origem` (item ausente em `origem` é só retirado).
    As versões atuais vão pra `guarda` até o fim; se qualquer passo falhar, devolve tudo como estava."""
    feitos = []  # (item, onde a versão atual ficou guardada ou None)
    try:
        for u in itens:
            destino = os.path.join(RAIZ, u)
            guardado = None
            if os.path.lexists(destino):
                guardado = os.path.join(guarda, u)
                os.makedirs(os.path.dirname(guardado), exist_ok=True)
                os.rename(destino, guardado)
            feitos.append((u, guardado))
            vindo = os.path.join(origem, u)
            if os.path.lexists(vindo):
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                os.rename(vindo, destino)
    except BaseException:
        for u, guardado in reversed(feitos):
            destino = os.path.join(RAIZ, u)
            remover(destino)
            if guardado:
                os.rename(guardado, destino)
        remover(guarda)
        raise
    remover(guarda)


def gravar_versao(versao):
    os.makedirs(os.path.dirname(ARQ_VERSAO), exist_ok=True)
    if versao is None:
        remover(ARQ_VERSAO)
        return
    with open(ARQ_VERSAO, "w") as f:
        json.dump({"commit": versao, "instalado_em": datetime.now().isoformat(timespec="seconds")}, f, indent=2)


def aplicar(zip_local=None):
    checar_pasta()
    if os.path.exists(TMP_ANTIGO):
        raise Erro("uma atualização anterior foi interrompida no meio (ex.: o Mac desligou). Nada foi apagado. "
                   "Rode primeiro: python3 motor/atualizar.py desfazer — e depois tente atualizar de novo")
    remover(TMP_NOVO)

    try:
        os.makedirs(TMP_NOVO)
        if zip_local:
            arquivo, versao = os.path.abspath(zip_local), "zip-local"
        else:
            # Um download só: o zip do GitHub traz o código da versão (commit) no comentário do arquivo.
            arquivo = os.path.join(TMP_NOVO, "_versao.zip")
            curl(f"https://codeload.github.com/{REPO}/zip/refs/heads/{RAMO}", saida=arquivo, tempo=600)
            try:
                with zipfile.ZipFile(arquivo) as z:
                    versao = z.comment.decode(errors="replace").strip()
            except zipfile.BadZipFile:
                raise Erro("o download veio incompleto ou corrompido. Nada foi trocado. Tente de novo")
            if not re.fullmatch(r"[0-9a-f]{40}", versao):
                versao = "desconhecida"
        novo = os.path.join(TMP_NOVO, "editor")
        extrair(arquivo, novo)
        falta = [o for o in OBRIGATORIOS if not os.path.isfile(os.path.join(novo, o))]
        if falta:
            raise Erro("o arquivo baixado não é o editor de vídeo (falta " + ", ".join(falta) + "). Nada foi trocado")

        itens = unidades(novo)
        itens += [o for o in obsoletos_presentes() if o not in itens]  # ausentes no novo: só retirados (ficam no backup)
        backup = fazer_backup(itens)
        trocar(novo, itens, TMP_ANTIGO)
        limpar_vazias()
        gravar_versao(versao)
        try:   # a procura de antes dizia "disponível": agora está em dia (o hook das mensagens não pergunta de novo)
            d = ler_checagem()
            d["ultima"] = {"quando": datetime.now().isoformat(timespec="seconds"), "momento": "atualizou",
                           "resultado": "em_dia", "instalada": (versao or "")[:7], "github": (versao or "")[:7],
                           "remoto": versao}
            d["historico"] = ([d["ultima"]] + d.get("historico", []))[:MANTER_HISTORICO]
            gravar_checagem(d)
        except Exception:
            pass
        aviso_pasta_de_cima()        # o aviso na pasta de cima (2026-12-09): já na 1ª atualização
        return {"versao": versao, "itens": itens, "backup": backup}
    finally:
        remover(TMP_NOVO)


def desfazer():
    """Volta pra versão de antes da última atualização, a partir da cópia em config/backups-atualizacao/.
    Também resolve uma atualização interrompida no meio (a cópia é feita antes de trocar qualquer coisa)."""
    checar_pasta()
    copias = sorted(f for f in os.listdir(PASTA_BACKUP) if f.startswith("antes-da-atualizacao-")) \
        if os.path.isdir(PASTA_BACKUP) else []
    if not copias:
        raise Erro("não há cópia guardada de antes de uma atualização. Nada foi alterado")
    copia = os.path.join(PASTA_BACKUP, copias[-1])
    with zipfile.ZipFile(copia) as z:
        manifesto = json.loads(z.read(MANIFESTO))
    restaurado = os.path.join(TMP_NOVO, "restaurar")
    interrompida = os.path.exists(TMP_ANTIGO)
    remover(TMP_NOVO)
    try:
        extrair(copia, restaurado)
        trocar(restaurado, manifesto["itens"], TMP_ANTIGO + "-desfazer")
        gravar_versao(manifesto.get("versao_anterior"))
        if interrompida:
            remover(TMP_ANTIGO)  # sobra da atualização interrompida; o conteúdo dela estava na cópia
        return {"copia": copia, "itens": manifesto["itens"], "interrompida": interrompida}
    finally:
        remover(TMP_NOVO)


def main():
    args = sys.argv[1:]
    cmd = args[0] if args else ""
    try:
        if cmd == "checar":
            print(json.dumps(checar(), ensure_ascii=False, indent=2))
        elif cmd == "aviso":
            # começo de cada vídeo (cliente.md) ou pedido dela: procura agora e diz em uma linha o que fazer
            info = checar_e_registrar("video" if "--video" in args else "pedido")
            t = texto_aviso(info)
            print(t.strip() if t else "EM DIA: o editor já está na versão mais recente. Seguir com o pedido.")
        elif cmd == "hook-mensagem":
            # hook UserPromptSubmit do .claude/settings.json: calado quando não há nada a dizer
            t = aviso_da_mensagem(ler_entrada_hook().get("session_id") or "")
            if t:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                         "additionalContext": t.strip()}}, ensure_ascii=False))
        elif cmd == "registro":
            # as últimas procuras (pra saber, se o aviso não aparecer, o que aconteceu)
            for x in ler_checagem().get("historico", [])[:15]:
                print(f"{x.get('quando')}  {x.get('momento'):9}  {x.get('resultado'):10}  "
                      f"instalada {x.get('instalada') or '-'}  GitHub {x.get('github') or '-'}  {x.get('erro') or ''}")
        elif cmd == "aplicar":
            zip_local = args[args.index("--zip") + 1] if "--zip" in args else None
            antes = versao_local()
            r = aplicar(zip_local)
            if antes == r["versao"]:
                print("O editor já estava na versão mais recente (reinstalei a mesma versão).")
            print(f"Atualização instalada ({len(r['itens'])} itens trocados: motor, padrões, comandos).")
            print("Marcas, projetos, vídeos e a conexão com o Drive não foram alterados.")
            print(f"Cópia do que existia antes: {os.path.relpath(r['backup'], RAIZ)}")
        elif cmd == "anotacoes-feitas":      # ela respondeu sobre as anotações antigas (2026-12-09)
            anotacoes_feitas()
            print("ok: não pergunto de novo sobre as anotações antigas (nada foi apagado)")
        elif cmd == "desfazer":
            r = desfazer()
            print("Pronto: o editor voltou pra versão de antes da última atualização"
                  + (" (a atualização interrompida foi desfeita)" if r["interrompida"] else "") + ".")
            print("Marcas, projetos, vídeos e a conexão com o Drive não foram alterados.")
        else:
            print(__doc__)
            sys.exit(2)
    except Erro as e:
        print(f"ERRO: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"ERRO inesperado: {e}. O que já tinha sido trocado foi desfeito; marcas, projetos e Drive não "
              "foram tocados. Mande esta mensagem pra autora do editor.")
        sys.exit(1)


if __name__ == "__main__":
    main()
