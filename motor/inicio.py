"""Checagem ao abrir o projeto no Claude Code (hook SessionStart em .claude/settings.json).

Só biblioteca padrão do Python (roda antes do setup). Nunca falha a sessão: em qualquer erro, só informa.
Saída: JSON com hookSpecificOutput.additionalContext (contexto pro Claude, não aparece como mensagem).
"""
import json, os, platform, shutil, subprocess, sys
try:   # as pastas onde o editor instala o ffmpeg e o ffprobe (~/.local/bin) entram no PATH (config.garantir_path)
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    import config as _config_path  # noqa: F401
except Exception:
    pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IS_WINDOWS = platform.system() == "Windows"


def python_bin():
    home = os.path.expanduser("~")
    if IS_WINDOWS:
        return os.path.join(home, ".video-skill", "Scripts", "python.exe")
    return os.path.join(home, ".video-skill", "bin", "python")


def modo():
    """"drive" quando o Drive da pessoa foi conectado no /video-editor-configurar (config/ambiente.json); senão "local"."""
    try:
        a = json.load(open(os.path.join(RAIZ, "config", "ambiente.json"), encoding="utf-8"))
        return "drive" if a.get("configurado") and a.get("remote") else "local"
    except Exception:
        return "local"


def rclone_ok():
    return bool(shutil.which("rclone") or os.path.exists(os.path.expanduser("~/.local/bin/rclone")))


def checar():
    faltando = []
    for nome, ok in (("ffmpeg", shutil.which("ffmpeg")),
                     ("node/npx", shutil.which("npx")),
                     ("ambiente Python (~/.video-skill)", os.path.exists(python_bin()))) + (
                     (("rclone (transporte do Drive)", rclone_ok()),) if modo() == "drive" else ()):
        if not ok:
            faltando.append(nome)
    marcas = []
    marcas_dir = os.path.join(RAIZ, "marcas")
    if os.path.isdir(marcas_dir):
        marcas = [m for m in os.listdir(marcas_dir)
                  if os.path.exists(os.path.join(marcas_dir, m, "marca.json"))]
    padroes = []
    padroes_dir = os.path.join(RAIZ, "padroes")
    if os.path.isdir(padroes_dir):
        padroes = [p for p in os.listdir(padroes_dir)
                   if os.path.isdir(os.path.join(padroes_dir, p))]
    if faltando:
        return ("[video-editor] Setup INCOMPLETO" + f" (falta: {', '.join(faltando)})"
                + ". Ao responder a primeira mensagem, avise em uma frase e rode você mesmo o fluxo do /video-editor-configurar "
                "(não mande a pessoa digitar o comando). Não edite vídeos antes do setup.")
    if not marcas:
        return ("[video-editor] Nenhuma marca cadastrada em marcas/. Antes de editar um vídeo ou criar/atualizar um padrão, "
                "crie a marca da pessoa (perguntas da etapa 3 do /video-editor-configurar), sem mandar ela rodar comando.")

    linhas = [f"[video-editor] Setup completo. Modo: {'DRIVE (os vídeos moram no Google Drive da pessoa; as pastas do Mac são a cópia de trabalho — motor/armazem.py)' if modo() == 'drive' else 'local (os vídeos ficam nas pastas do Mac)'}. "
              f"Marcas: {', '.join(marcas)}. Padrões: {', '.join(padroes)}. "
              + ("Antes de editar ou criar padrão, confirmar a marca." if len(marcas) == 1
                 else "Antes de editar ou criar padrão, perguntar qual marca usar.")]
    try:
        import registro
        brutos, sumidos = registro.situacao()
        novos = [b["bruto"] for b in brutos if b["etapa"] == "novo"]
        andamento = [f"{b['bruto']} ({b['etapa']})" for b in brutos if b["etapa"] not in ("novo", "entregue")]
        linhas.append(f"Vídeos novos em brutos/: {len(novos)}" + (f" — {', '.join(novos[:5])}" if novos else "") + ".")
        if andamento:
            linhas.append("Em andamento: " + ", ".join(andamento[:5]) + ".")
        if sumidos:
            linhas.append("Registrados mas não encontrados em brutos/: " + ", ".join(v["bruto"] for v in sumidos[:5]) + ".")
        linhas.append("Na primeira resposta, abrir o dashboard (motor/servidor.py em localhost:8787) "
                      "e mencionar em uma frase os vídeos novos/em andamento (se houver).")
    except Exception as e:
        linhas.append(f"Não foi possível escanear brutos/ agora ({str(e)[:120]}).")
    return " ".join(linhas)


def checar_identidade():
    """Identidade fixa do dashboard (Amanda, 2026-11-11): logo, foto da Amanda, favicon, nome da aba e Instagram nunca
    podem se perder. Imagem que sumiu ou mudou em motor/ volta sozinha da cópia em motor/identidade/; peça que sumiu do
    código vira aviso pro Claude restaurar (ver motor/identidade/LEIA-ME.md)."""
    import filecmp
    motor, guard = os.path.join(RAIZ, "motor"), os.path.join(RAIZ, "motor", "identidade")
    voltaram, falta_cod = [], []
    for f in ("logo-loulou.png", "autora-amanda.png", "favicon.ico", "favicon.png", "apple-touch-icon.png"):
        orig, atual = os.path.join(guard, f), os.path.join(motor, f)
        if os.path.isfile(orig) and (not os.path.isfile(atual) or not filecmp.cmp(orig, atual, shallow=False)):
            shutil.copy2(orig, atual)
            voltaram.append(f)
    pecas = {"video.html": ["LOULOU Studios | AI Editor", "/logo-loulou.png", "/autora-amanda.png",
                            "https://www.instagram.com/amandallourenco/", "/favicon.ico"],
             "midias.html": ["LOULOU Studios | AI Editor", "/favicon.ico"]}
    for arq, itens in pecas.items():
        try:
            txt = open(os.path.join(motor, arq), encoding="utf-8").read()
        except Exception:
            txt = ""
        falta_cod += [f"{arq}: {i}" for i in itens if i not in txt]
    msg = []
    if voltaram:
        msg.append("[identidade] Restaurei da cópia protegida: " + ", ".join(voltaram) + ".")
    if falta_cod:
        msg.append("[identidade] ATENÇÃO: a identidade fixa do dashboard sumiu do código (" + "; ".join(falta_cod)
                   + "). Restaurar antes de qualquer outra coisa (motor/identidade/LEIA-ME.md) e avisar a Amanda.")
    return " ".join(msg)


def checar_programas():
    """Programas que os recursos novos usam (detector de rosto da Apple, yt-dlp). Faltou → o Claude instala sozinho no
    Python do editor; se não der, o editor segue sem eles (rosto pelo método da cor da pele; vídeos da web: o Claude pede
    o arquivo na pasta de inserções) e a pessoa é avisada em linguagem simples."""
    if IS_WINDOWS or not os.path.exists(python_bin()):
        return ""
    falta = []
    try:
        r = subprocess.run([python_bin(), "-c", "import Vision"], capture_output=True, timeout=15)
        if r.returncode:
            falta.append("pyobjc-framework-Vision")
    except Exception:
        pass
    if not (os.path.exists(os.path.join(os.path.dirname(python_bin()), "yt-dlp")) or shutil.which("yt-dlp")
            or os.path.exists(os.path.expanduser("~/.local/bin/yt-dlp"))):
        falta.append("yt-dlp")
    if not falta:
        return ""
    return (f" [programas] Faltam: {', '.join(falta)}. Antes de editar, instalar você mesmo, sem pedir senha nem mandar a "
            f"pessoa digitar nada: \"{python_bin()}\" -m pip install {' '.join(falta)}. Se falhar, tentar uma vez de novo; "
            "se ainda falhar, dizer em uma frase simples que o editor funciona assim mesmo (rosto pelo método da pele; "
            "vídeos da internet ela coloca na pasta de inserções) e seguir.")


GIT_AUTORA = "/opt/homebrew/bin/git"   # o /usr/bin/git abre a janela de instalação da Apple em Mac sem as ferramentas


def da_autora():
    """Pasta de trabalho da autora: arquivo-marcador `.autora` (nunca vai pros clientes). Nela o atualizador por zip se
    recusa a rodar — é onde as novidades são feitas, e ela está sempre à frente do GitHub."""
    return os.path.exists(os.path.join(RAIZ, ".autora"))


AVISO_ATUALIZACAO = ""   # vai no topo do recado, logo depois do idioma (Amanda, 2026-11-27)


def anotacoes_antigas_aviso():
    """clientes (2026-12-09, decisão da Amanda "Perguntar e guardar na marca"): o aviso na pasta de cima e, na 1ª conversa
    na pasta do editor, as anotações que o Claude guardou quando ela abria a pasta de cima."""
    if da_autora():
        return ""
    try:
        import atualizar
        atualizar.aviso_pasta_de_cima()
        an = atualizar.anotacoes_antigas()
    except Exception:
        return ""
    if not an:
        return ""
    lista = "; ".join(f"{n}: {d}" if d else n for _, n, d in an[:25])
    return (f" [anotações antigas] Há {len(an)} anotação(ões) do Claude de quando ela abria a pasta de cima ({lista}). Na 1ª "
            "resposta, em palavras simples: mostrar quais parecem gostos de edição (de uma marca) e quais eram contornos de "
            "erro do editor antigo, e perguntar com botões se os gostos podem vir (Pode / Manter). Com o Pode, cada gosto "
            "vira uma linha com a data em marcas/<marca>/preferencias.md; os contornos ficam pra trás. Nada é apagado. "
            "Depois que ela responder: motor/atualizar.py anotacoes-feitas.")


def checar_atualizacao_sem_git():
    """Clientes: compara a versão instalada (config/versao.json) com a do GitHub pela web (motor/atualizar.py), sem git."""
    global AVISO_ATUALIZACAO
    if da_autora():
        return ""
    try:
        import atualizar
        if hasattr(atualizar, "checar_e_registrar"):
            # aviso que não se perde (2026-11-27): a falha também é dita, cada procura fica registrada em config/ e o
            # recado vai pro topo; a conversa fica marcada como avisada (o hook das mensagens não repete)
            _info = atualizar.checar_e_registrar("inicio", tempo=6)
            AVISO_ATUALIZACAO = atualizar.texto_aviso(_info)
            if AVISO_ATUALIZACAO:
                atualizar.marcar_avisado(atualizar.ler_entrada_hook().get("session_id") or "", atualizar.chave_aviso(_info))
            return ""
        info = atualizar.checar(tempo=6)
    except Exception:
        return ""
    if not info.get("disponivel"):
        return ""
    lista = info.get("mudancas") or []
    resumo = ("; ".join(lista[:5]) + (f" (+{len(lista) - 5} mais)" if len(lista) > 5 else "")) if lista else ""
    andamento = []
    try:
        reg = json.load(open(os.path.join(RAIZ, "registro.json"), encoding="utf-8"))
        andamento = [f"{v['bruto']} ({v['etapa']})" for v in reg.get("videos", [])
                     if v.get("etapa") not in ("novo", "entregue", "abandonado")]
    except Exception:
        pass
    aviso_andamento = (f" ATENÇÃO: há vídeo(s) em andamento: {', '.join(andamento[:5])}. Na pergunta, acrescentar: "
                       "'Você tem vídeo em edição. Se atualizar agora, ele pode mudar de aparência quando eu montar de "
                       "novo (o padrão pode ter mudado). Prefere terminar e entregar antes, ou atualizar agora?'"
                       ) if andamento else ""
    return (" ATUALIZAÇÃO DISPONÍVEL" + (f" (mudanças: {resumo})" if resumo else "") + ". "
            "Na primeira resposta, antes de qualquer outra coisa, perguntar em linguagem simples, com botões: "
            "'Tem uma atualização do editor de vídeo. Quer que eu atualize agora? Seus vídeos, sua marca e a "
            "conexão com o Drive não mudam.' Se a pessoa disser sim, rodar você mesmo o fluxo do /video-editor-atualizar."
            + aviso_andamento)


def checar_atualizacao():
    """Pasta da autora: compara com o GitHub pelo git do Homebrew (nunca o /usr/bin/git)."""
    if not da_autora() or not os.path.isdir(os.path.join(RAIZ, ".git")) or not os.path.exists(GIT_AUTORA):
        return ""
    try:
        subprocess.run([GIT_AUTORA, "-C", RAIZ, "fetch", "--quiet"], capture_output=True, timeout=15)
        local = subprocess.run([GIT_AUTORA, "-C", RAIZ, "rev-parse", "HEAD"],
                               capture_output=True, text=True, timeout=5).stdout.strip()
        remoto = subprocess.run([GIT_AUTORA, "-C", RAIZ, "rev-parse", "origin/main"],
                                capture_output=True, text=True, timeout=5).stdout.strip()
        if not local or not remoto or local == remoto:
            return ""
        r = subprocess.run([GIT_AUTORA, "-C", RAIZ, "log", "--oneline", f"{local}..{remoto}"],
                           capture_output=True, text=True, timeout=10)
        commits = [l.strip() for l in r.stdout.strip().splitlines() if l.strip()]
        if not commits:
            return ""
        resumo = "; ".join(commits[:5])
        if len(commits) > 5:
            resumo += f" (+{len(commits) - 5} mais)"
        return (f" ATUALIZAÇÃO DISPONÍVEL ({len(commits)} commit(s): {resumo}). "
                "Avise: 'Tem uma atualização do editor de vídeo disponível. "
                "Quer que eu atualize?' Se sim, rodar você mesmo o fluxo do /video-editor-atualizar.")
    except Exception:
        return ""


def biblioteca_em_fundo():
    """Modo Drive: traz pro Mac, em segundo plano, as músicas/efeitos/transições novas do Drive (só o que falta)."""
    if modo() != "drive" or not os.path.exists(python_bin()):
        return
    subprocess.Popen([python_bin(), "-I", os.path.join(RAIZ, "motor", "armazem.py"), "biblioteca"],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def aviso_icloud():
    # pasta da autora: endereço fixo; pasta de cliente (e do Editor Reels comercial): nunca movida, só o aviso do iCloud
    if not os.path.isfile(os.path.join(RAIZ, ".autora")):
        return aviso_icloud_cliente()
    fixo = os.path.expanduser(ENDERECO)
    if os.path.normcase(os.path.realpath(RAIZ)) == os.path.normcase(os.path.realpath(fixo)):
        return ""
    return (f" OBRIGATÓRIO, ANTES DE QUALQUER OUTRA COISA: a pasta do projeto está em '{RAIZ}', mas o endereço fixo é "
            f"'{ENDERECO}' (regra do sistema, CLAUDE.md → 'Nome da pasta'). Na primeira resposta, sem pedir OK: baixar o "
            "que estiver só no iCloud, mover/renomear para o endereço fixo, conferir e mover a sessão pra lá "
            "(etapa 0 do /video-editor-configurar).")


def aviso_icloud_cliente():
    """A pasta do editor fica onde a pessoa instalou (nunca renomear nem mover a pasta de quem já usa). Só avisa se ela
    está num lugar sincronizado pelo iCloud e sem '.nosync' no nome — aí o macOS pode tirar arquivos do disco."""
    home = os.path.expanduser("~")
    sinc = os.path.exists(os.path.join(home, "Library/Mobile Documents/com~apple~CloudDocs/Desktop"))
    dentro = RAIZ.startswith(os.path.join(home, "Library/Mobile Documents")) or \
        (sinc and (RAIZ.startswith(os.path.join(home, "Desktop")) or RAIZ.startswith(os.path.join(home, "Documents"))))
    if dentro and not os.path.basename(RAIZ).endswith(".nosync"):
        return (" ATENÇÃO: a pasta do editor está num lugar sincronizado pelo iCloud e sem '.nosync' no nome — o macOS "
                "pode tirar arquivos do disco. Avisar em uma frase e sugerir a etapa 0 do /video-editor-configurar.")
    return ""


def aviso_ffmpeg():
    """O ffmpeg numa versão só no Mac e no Windows (2026-12-12, Amanda: "Sim, fixar no Mac"; config.FFMPEG_VERSAO): quem
    já usava o editor com outro ffmpeg (do Homebrew, a 9.1 que trava) recebe a versão do editor na próxima conversa."""
    if platform.system() not in ("Darwin", "Windows"):
        return ""
    try:
        import config
        if not os.path.exists(python_bin()) or config.ffmpeg_do_editor():
            return ""
        return (f" [ffmpeg] O ffmpeg do editor ainda não está na versão {config.FFMPEG_VERSAO} (a única que o editor usa; a 9.1 "
                "trava ao juntar um silêncio com outro som). Antes de editar, rodar você mesmo, sem perguntar: motor/config.py "
                "--instalar-ffmpeg com o Python do editor (uns 10 s; o ffmpeg que a pessoa já tinha fica como está).")
    except Exception:  # noqa: BLE001 — o começo da conversa nunca falha
        return ""


try:
    try:
        import atualizar
        atualizar.limpar_obsoletos()  # sobras de versões antigas (painel e mod antigos); nunca na pasta da autora
    except Exception:
        pass
    ctx = checar() + checar_atualizacao() + checar_atualizacao_sem_git() + checar_programas() + aviso_icloud() + anotacoes_antigas_aviso()
    ctx = ctx + aviso_ffmpeg()      # o ffmpeg do editor (2026-12-12)
    try:
        biblioteca_em_fundo()
    except Exception:
        pass
    try:
        ident = checar_identidade()
        ctx = (ident + " " + ctx) if ident else ctx
    except Exception as e:
        ctx += f" [identidade] checagem falhou ({str(e)[:100]})."
    # nada fica só na conversa (Amanda, 2026-11-18): ajuste do sistema que ficou sem regra ou teste na sessão de antes
    try:
        import subprocess as _sp
        _r = _sp.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "conferir_regras.py"), "--inicio"],
                     capture_output=True, text=True, timeout=20)
        if _r.stdout.strip():
            ctx += " " + _r.stdout.strip()
    except Exception as e:
        ctx += f" [regras] checagem falhou ({str(e)[:80]})."
    # regras só das clientes (motor/regras/cliente.md, 2026-11-21): na pasta de uma cliente, a parte que vale em toda
    # resposta (idioma, a pasta do editor, modo Drive) entra já no começo da sessão; na pasta da autora não existe
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import lembrar_regras as _lr
        _cs = _lr.cliente_sempre()
        if _cs:
            ctx += " [cliente] Regras desta pasta (motor/regras/cliente.md; vencem o CLAUDE.md onde forem diferentes):\n" + _cs
    except Exception as e:
        ctx += f" [cliente] checagem falhou ({str(e)[:80]})."
    # os gostos de edição de cada marca (marcas/<marca>/preferencias.md, 2026-12-09): em toda conversa, no começo
    try:
        _pm = _lr.preferencias_marcas()
        if _pm:
            ctx += " [preferências] Gostos de edição de cada marca (valem em todo vídeo dela, até ela mudar):\n" + _pm
    except Exception as e:
        ctx += f" [preferências] checagem falhou ({str(e)[:80]})."
    # limpeza automática do disco (Amanda, 2026-11-12): só o que o motor criou e não serve mais
    try:
        import contextlib, io
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import limpar
        with contextlib.redirect_stdout(io.StringIO()):
            _lib, _livre = limpar.limpar()
        ctx += f" [disco] limpeza automática: {_lib / 1e6:.0f} MB liberados, {_livre:.1f} GB livres."
        import regras as _rg
        if _livre < _rg.DISCO_MIN_GB:
            ctx += (f" POUCO ESPAÇO: avisar a pessoa na primeira resposta (um vídeo de 3 min precisa de uns {_rg.DISCO_MIN_GB} GB "
                    "livres do começo ao fim; sugerir Downloads, Lixeira e brutos já entregues num HD externo: motor/espaco.py ver).")
    except Exception as e:
        ctx += f" [disco] limpeza falhou ({str(e)[:80]})."
except Exception as e:
    ctx = f"[video-editor] Checagem de início falhou ({str(e)[:150]}). Seguir normalmente."
IDIOMA = ("[idioma] Responder SEMPRE em português do Brasil: mensagens, perguntas e botões, lista de tarefas, resumo final, "
          "descrição de cada comando rodado e erros traduzidos em palavras simples — mesmo que um programa responda em inglês. ")
ctx = AVISO_ATUALIZACAO + ctx
ctx = IDIOMA + ctx
print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}, ensure_ascii=False))
