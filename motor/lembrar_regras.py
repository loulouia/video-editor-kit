"""Aviso automático das regras de cada área (Amanda, 2026-11-21: "como o sistema vai saber quando deve consultar esse
arquivo de consulta?").

Roda como hook PreToolUse (.claude/settings.json, Read|Edit|Write|Bash): antes de o Claude ler, editar ou rodar algo de
uma área do editor (aba Mídias, Escolhas, Ajuste fino, entrega…), põe na conversa as regras daquela área — o texto
destilado (motor/regras/<area>.md, até ~9,6 mil letras, que é o que cabe num aviso) ou, enquanto a área não foi
destilada, os títulos das seções que ele tem que ler no motor/REGRAS-COMPLETAS.md. As áreas e o que liga cada uma ficam
em motor/regras/areas.json.

- Cada área aparece UMA vez por conversa (não enche a conversa); área com vários arquivos ("arquivo": [lista]) mostra
  um arquivo por vez, o próximo que ainda não apareceu, cada um uma vez; depois de a conversa ser resumida (SessionStart
  "compact") a marca é zerada e as regras voltam a aparecer na próxima vez.
- O aviso do motor do estilo Amanda aparece TODA vez que um arquivo dele vai ser editado.
- Nunca atrapalha: qualquer erro sai calado, sem bloquear a ferramenta.

Uso (só pelo hook):  python motor/lembrar_regras.py            (lê o JSON do hook no stdin)
                     python motor/lembrar_regras.py --zerar    (SessionStart: as regras voltam a aparecer)
"""
import json, os, re, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
AREAS = os.path.join(AQUI, "regras", "areas.json")
LIMITE = 9800                 # o maior texto de uma área (cada destilado tem que caber nisso; o testar.py confere)
TOTAL = 9990                  # o Claude Code corta o aviso em 10 mil letras: área + a linha da cliente cabem aqui
MARCAS = os.path.join(tempfile.gettempdir(), "video-editor-regras")


def _marca(sessao):
    return os.path.join(MARCAS, "".join(c for c in str(sessao) if c.isalnum() or c in "-_")[:80] + ".json")


def ja_mostradas(sessao):
    try:
        return set(json.load(open(_marca(sessao), encoding="utf-8")))
    except Exception:
        return set()


def marcar(sessao, ids):
    try:
        os.makedirs(MARCAS, exist_ok=True)
        json.dump(sorted(ids), open(_marca(sessao), "w", encoding="utf-8"))
    except Exception:
        pass


def _rel(caminho):
    if not caminho:
        return ""
    c = os.path.abspath(caminho)
    try:
        r = os.path.relpath(c, RAIZ)
    except ValueError:
        return c.replace(os.sep, "/")
    return (c if r.startswith("..") else r).replace(os.sep, "/")


def areas_do_uso(ferramenta, entrada, areas):
    """as áreas que esse uso da ferramenta toca (pela pasta/arquivo, pelo comando ou, no video.html, pelo trecho editado)."""
    arq = _rel(entrada.get("file_path") or entrada.get("notebook_path") or "")
    cmd = (entrada.get("command") or "") if ferramenta == "Bash" else ""
    trecho = " ".join(str(entrada.get(k) or "") for k in ("old_string", "new_string", "content")) if ferramenta in ("Edit", "Write") else ""
    achou = []
    for aid, a in areas.items():
        if a.get("so_editar") and ferramenta not in ("Edit", "Write"):
            continue
        if arq and any(p in arq for p in a.get("arquivos", [])):
            achou.append(aid)
        elif cmd and any(p in cmd for p in a.get("comandos", [])):
            achou.append(aid)
        elif arq.endswith("motor/video.html") and trecho and any(p in trecho for p in a.get("palavras", [])):
            achou.append(aid)
    return achou


CLIENTE = os.path.join("motor", "regras", "cliente.md")   # só no pacote das clientes (2026-11-21)
NOTA_CLIENTE = ("Nesta pasta (de uma cliente) vale também `motor/regras/cliente.md`, que vence onde for diferente "
                "(a pasta do editor, o modo Drive, a instalação e a atualização).")


def eh_cliente(raiz=RAIZ):
    """pasta de uma cliente: tem o arquivo das clientes e não tem o marcador da autora."""
    return os.path.isfile(os.path.join(raiz, CLIENTE)) and not os.path.exists(os.path.join(raiz, ".autora"))


def cliente_sempre(raiz=RAIZ, limite=6000):
    """a parte "Vale em toda resposta" do cliente.md (o motor/inicio.py põe no começo da sessão); vazio na pasta da autora."""
    if not eh_cliente(raiz):
        return ""
    t = open(os.path.join(raiz, CLIENTE), encoding="utf-8").read()
    i = t.find("## Vale em toda resposta")
    if i < 0:
        return ""
    j = t.find("\n## ", i + 5)
    return t[i:j if j > 0 else len(t)].strip()[:limite]


def preferencias_marcas(raiz=RAIZ, limite=1500):
    """os gostos de edição de cada marca (marcas/<marca>/preferencias.md, 2026-12-09, decisão dela: os gostos moram na marca,
    nunca na memória do Claude): o motor/inicio.py põe no começo de toda conversa. Vazio sem nenhum arquivo."""
    out = []
    base = os.path.join(raiz, "marcas")
    for m in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        f = os.path.join(base, m, "preferencias.md")
        if not os.path.isfile(f):
            continue
        t = "\n".join(l for l in open(f, encoding="utf-8").read().splitlines() if l.strip() and not l.startswith("#")).strip()
        if t:
            out.append(f"Marca {m}:\n{t[:limite]}")
    return "\n".join(out)


def arquivos_da_area(a):
    """o destilado da área: um arquivo ou uma lista (área grande, como a aba Escolhas, 2026-11-21)."""
    v = a.get("arquivo")
    return [v] if isinstance(v, str) else list(v or [])


def chave(aid, arq):
    """a marca de "já mostrado": a área (um arquivo só) ou área#arquivo (área com vários)."""
    return f"{aid}#{arq}"


def proximo_arquivo(aid, a, vistas):
    """área com vários arquivos: o primeiro que ainda não apareceu nesta conversa (None = todos já apareceram)."""
    for arq in arquivos_da_area(a):
        if chave(aid, arq) not in vistas:
            return arq
    return None


def texto_da_area(aid, a, curto=False, arq=None):
    if a.get("texto"):
        return a["texto"]
    todos = arquivos_da_area(a)
    if todos:
        arq = arq or todos[0]
        outros = [x for x in todos if x != arq]
        resto = (f"\n\n(A área tem também {', '.join('`' + x + '`' for x in outros)} (cada um aparece uma vez na conversa): "
                 f"ler o que cobre o que vou mexer antes de seguir.)") if outros else ""
        f = os.path.join(RAIZ, arq)
        if curto or not os.path.exists(f):
            return f"Regras da área {a['nome']}: ler `{arq}` antes de seguir." + resto
        corpo = open(f, encoding="utf-8").read().strip()
        texto = f"Regras da área {a['nome']} (`{arq}`, mostradas sozinhas antes de mexer nela; valem hoje):\n\n{corpo}"
        # a linha das outras folhas só entra se couber (2026-11-26, Amanda: "as 4 regras pequenas precisam caber nos
        # resumos"): folha cheia nunca é cortada nem encurtada por causa dela; a folha seguinte da área aparece sozinha
        # na próxima vez que o Claude mexer na área (proximo_arquivo)
        return texto + (resto if len(texto) + len(resto) <= LIMITE else "")
    secs = " · ".join(a.get("secoes", []))
    return (f"Regras da área {a['nome']} (ainda não destiladas): antes de seguir, ler no `motor/REGRAS-COMPLETAS.md` as seções "
            f"(procurar o título com grep -n): {secs}. Onde duas versões se contradizem, vale a mais nova; na dúvida, perguntar a ela.")


def aviso(ferramenta, entrada, sessao):
    areas = json.load(open(AREAS, encoding="utf-8"))
    ids = areas_do_uso(ferramenta, entrada, areas)
    if not ids:
        return None, set()
    vistas = ja_mostradas(sessao)
    novas = []                         # (área, arquivo da vez ou None, marca a gravar ou None)
    for i in ids:
        a = areas[i]
        if a.get("sempre"):
            novas.append((i, None, None))
        elif len(arquivos_da_area(a)) > 1:
            arq = proximo_arquivo(i, a, vistas)
            if arq:
                novas.append((i, arq, chave(i, arq)))
        elif i not in vistas:
            novas.append((i, None, i))
    if not novas:
        return None, set()
    nota = NOTA_CLIENTE if eh_cliente(RAIZ) else ""
    partes, usado, marcas = [], len(nota) + 2, set()
    for i, arq, m in novas:
        t = texto_da_area(i, areas[i], arq=arq)
        if usado + len(t) > TOTAL:
            t = texto_da_area(i, areas[i], curto=True, arq=arq)
        if usado + len(t) > TOTAL:
            continue
        partes.append(t)
        usado += len(t) + 2
        if m:
            marcas.add(m)
    if not partes:
        return None, set()
    return "\n\n".join(partes + ([nota] if nota else [])), marcas


# O SISTEMA SÓ MUDA NA PASTA DA AUTORA (Amanda, 2026-11-23: "o editor está decidindo sozinho gravar regras no sistema.
# depois, na versão que vai pro cliente, eu preciso cortar isso e proibir o sistema de ficar criando novas regras, só eu
# como autora posso fazer isso ... por enquanto não pode travar isso pra mim"). Fora da pasta com o `.autora`, o Claude
# nunca edita as regras, o motor, as páginas, as instruções nem os estilos da autora (o que mudasse lá sumiria na próxima
# atualização): o pedido dela vai pro vídeo (projetos/) ou pro estilo dela (padroes/meu-<nome>). Na pasta da autora, nada trava.
PROTEGIDO = re.compile(r"^(CLAUDE\.md|LEIA-ME\.md|motor/|\.claude/(?!settings\.local\.json)|padroes/(?!meu-))")
# Uma linha por vez (2026-11-26, Amanda: "Sim, conserte"): o comando de apagar/copiar/gravar e o arquivo do sistema têm
# que estar na MESMA linha. Antes, um `rm` de um temporário numa linha e `python motor/…` na linha de baixo eram
# barrados sem motivo, e a cliente ouvia "é um erro do sistema, conte à Amanda" sem erro nenhum.
ESCREVE = re.compile(r"(>>?|\btee\b|\bsed\s+-i|\bcp\b|\bmv\b|\brm\b|\brsync\b)[^|;&\n]*?(?:^|[\s'\"=/])"
                     r"(CLAUDE\.md|LEIA-ME\.md|motor/|\.claude/(?!settings\.local\.json)|padroes/(?!meu-))")
# O download do atualizador oficial passa (2026-11-26): a frase que a Amanda manda pras clientes baixa o
# motor/atualizar.py do GitHub dela pra dentro do motor. Só passa vindo do endereço oficial, que é lido do próprio
# atualizador desta pasta (REPO e RAMO); de qualquer outro endereço, ou sem o atualizador, a trava continua valendo.
_GRAVA_ATUALIZADOR = re.compile(r"(>>?|\btee\b)\s*[\"']?(?:\./)?motor/atualizar\.py[\"']?")


def _endereco_do_atualizador(raiz):
    try:
        src = open(os.path.join(raiz, "motor", "atualizar.py"), encoding="utf-8").read()
        repo, ramo = re.search(r'^REPO = "([^"]+)"', src, re.M), re.search(r'^RAMO = "([^"]+)"', src, re.M)
        return f"raw.githubusercontent.com/{repo.group(1)}/{ramo.group(1)}/motor/atualizar.py"
    except Exception:
        return ""


def _escreve_no_sistema(cmd, raiz):
    cmd = (cmd or "").replace("\\\n", " ")          # linha continuada com \ é a mesma linha
    oficial = _endereco_do_atualizador(raiz)
    if oficial and oficial in cmd:
        cmd = _GRAVA_ATUALIZADOR.sub(" ", cmd)
    return bool(ESCREVE.search(cmd))
# o que o Claude diz à pessoa quando ela pede algo que o editor ainda não faz (Amanda, 2026-12-01: "não pode mencionar
# coisas como 'ela precisa ser criada na pasta original do editor ... e depois ela chega pra cá numa atualização' ... eles
# não devem receber informações como essa que geram confusão e frustração de depender de alguém para fazer algo")
MOTIVO = ("Nesta pasta o sistema do editor não muda (regras, motor, páginas, instruções e estilos prontos). O que a pessoa "
          "pediu vai no vídeo (projetos/<vídeo>) ou num estilo dela (padroes/meu-<nome>), se der. Se o editor ainda não faz "
          "isso: dizer em uma frase simples que hoje o editor não tem essa opção e oferecer, com botões: \"Quer que eu gere "
          "uma solicitação de melhoria para o time autor deste editor, da empresa LOULOU Studios? Eu gero uma mensagem e um "
          "arquivo para você subir na aba de Ajuda do GEMZ.\" (sim → motor/pedido_melhoria.py \"o pedido nas palavras dela\" "
          "--video <slug>; mostrar a mensagem e onde ficou o arquivo). NUNCA falar em pasta original, pasta da autora, "
          "atualização que vai chegar, \"a Amanda\" ou depender de alguém, nem que algo foi bloqueado.")


def bloqueio(tool, entrada, raiz=RAIZ):
    """o motivo pra recusar a ação numa pasta de cliente; "" quando pode (e sempre na pasta da autora)."""
    if os.path.exists(os.path.join(raiz, ".autora")):
        return ""
    if tool in ("Edit", "Write", "NotebookEdit", "MultiEdit"):
        p = entrada.get("file_path") or entrada.get("notebook_path") or ""
        rel = os.path.relpath(os.path.abspath(p), raiz) if p else ""
        if rel and not rel.startswith("..") and PROTEGIDO.match(rel.replace(os.sep, "/")):
            return MOTIVO
    if tool == "Bash" and _escreve_no_sistema(entrada.get("command"), raiz):
        return MOTIVO
    return ""


def main():
    try:
        dados = json.load(sys.stdin)
    except Exception:
        return
    sessao = dados.get("session_id") or "sem-sessao"
    if "--zerar" in sys.argv:
        try:
            os.remove(_marca(sessao))
        except Exception:
            pass
        # pasta de uma cliente, depois de a conversa ser resumida (2026-11-21, Amanda: "PRECISO QUE ISSO ESTEJA À PROVA
        # DE BALAS"): lá o motor/inicio.py só roda ao abrir o Claude (matcher "startup"), então as regras só das
        # clientes (idioma, pasta, modo Drive) voltam por aqui
        if dados.get("source") == "compact" and eh_cliente(RAIZ):
            cs = cliente_sempre(RAIZ)
            if cs:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext":
                    "[cliente] Regras desta pasta (motor/regras/cliente.md; vencem o CLAUDE.md onde forem diferentes):\n" + cs}},
                    ensure_ascii=False))
        return
    nao = bloqueio(dados.get("tool_name") or "", dados.get("tool_input") or {})
    if nao:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": nao}}, ensure_ascii=False))
        return
    texto, mostradas = aviso(dados.get("tool_name") or "", dados.get("tool_input") or {}, sessao)
    if not texto:
        return
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": texto}}, ensure_ascii=False))
    if mostradas:
        marcar(sessao, ja_mostradas(sessao) | mostradas)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
