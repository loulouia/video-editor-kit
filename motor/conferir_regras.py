"""NADA FICA SÓ NA CONVERSA (Amanda, 2026-11-18: "não pode mais correr risco de você deixar nada de fora. Já aconteceu
de eu pedir ajustes, você fazer, e depois quando abro outra sessão você dizer que esqueceu de adicionar nas regras").

Trava automática da pasta da autora: toda mudança no sistema (motor, páginas do dashboard, skills, estilos) só fica
"conferida" quando a regra foi escrita (CLAUDE.md, skill, PLAYBOOK ou LEIA-ME) E o teste entrou no testar.py.

  - O SISTEMA: motor/*.py|html|js|json|css (menos o testar.py), .claude/skills/*/SKILL.md, .claude/settings.json e
    padroes/*/padrao.json. As REGRAS: CLAUDE.md, LEIA-ME.md, motor/LEIA-ME.md, as skills e os PLAYBOOK.md. O TESTE:
    motor/testar.py.
  - motor/regras_conferidas.json guarda a impressão de cada arquivo da última vez que tudo foi conferido.
  - Mudou o sistema depois disso = pendente. No fim de cada resposta (hook Stop) e no começo de cada sessão (inicio.py)
    a pendência aparece pro Claude, com a lista dos arquivos, até ele registrar.
  - Registrar: python motor/conferir_regras.py --ok "o que mudou, em palavras dela"
      recusa se nenhum arquivo de regra mudou junto (use --sem-regra "porquê" só quando não há regra a escrever,
      ex.: só um comentário) ou se o testar.py não mudou (--sem-teste "porquê", ex.: só texto de página já testado).
    Cada registro vira uma linha em motor/HISTORICO-DE-AJUSTES.md (data, o que mudou, arquivos), que fica no projeto.
  - Só vale na pasta da autora (motor/estilos.py autora): nas clientes o pacote chega já conferido.

ENXUTO (Amanda, 2026-12-03: "história só pras minhas decisões; teste de uso real no lugar do teste de frase"):
  - DECISÃO DELA (o que o editor faz ou mostra mudou porque ela pediu) → a regra na área + uma linha de história + o teste.
  - CONSERTO sem decisão nova (defeito, código repetido, limpeza) → só o teste: `--conserto "o que foi consertado"`
    (nenhuma regra nova; regra nunca descreve o código).
  - O teste conta em motor/testar.py ou nos testes de uso real (motor/testar_uso.py).

Uso: python motor/conferir_regras.py               (lista o que está pendente)
     python motor/conferir_regras.py --ok "resumo" [--conserto "o quê"] [--sem-regra "porquê"] [--sem-teste "porquê"]
     python motor/conferir_regras.py --hook         (o hook Stop do .claude/settings.json)
     python motor/conferir_regras.py --inicio       (linha pro começo da sessão; vazio se nada pendente)
"""
import datetime, glob, hashlib, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
LEDGER = os.path.join(AQUI, "regras_conferidas.json")
HIST = os.path.join(AQUI, "HISTORICO-DE-AJUSTES.md")
FORA = {"testar.py", "regras_conferidas.json", "conferir_regras.py.bak"}


def _rel(f):
    return os.path.relpath(f, RAIZ).replace(os.sep, "/")


def sistema():
    fs = [f for e in ("py", "html", "js", "json", "css") for f in glob.glob(os.path.join(AQUI, f"*.{e}"))
          if os.path.basename(f) not in FORA]
    fs += glob.glob(os.path.join(RAIZ, ".claude", "skills", "*", "SKILL.md"))
    fs += [os.path.join(RAIZ, ".claude", "settings.json")]
    fs += glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json"))
    return sorted(_rel(f) for f in fs if os.path.isfile(f))


def regras():
    fs = [os.path.join(RAIZ, "CLAUDE.md"), os.path.join(RAIZ, "LEIA-ME.md"), os.path.join(AQUI, "LEIA-ME.md"),
          os.path.join(AQUI, "REGRAS-COMPLETAS.md")]   # as regras com a história (o CLAUDE.md resume, 2026-11-21)
    fs += glob.glob(os.path.join(RAIZ, ".claude", "skills", "*", "SKILL.md"))
    fs += glob.glob(os.path.join(RAIZ, "padroes", "*", "PLAYBOOK.md"))
    return sorted(_rel(f) for f in fs if os.path.isfile(f))


TESTE = "motor/testar.py"
TESTE_USO = "motor/testar_uso.py"      # os testes de uso real (montagem e página), só na pasta da autora


def impressao(rel):
    try:
        with open(os.path.join(RAIZ, rel), "rb") as fh:
            return hashlib.sha1(fh.read()).hexdigest()[:16]
    except OSError:
        return None


def _ledger():
    try:
        with open(LEDGER, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def autora():
    try:
        sys.path.insert(0, AQUI)
        import estilos
        return estilos.autora()
    except Exception:
        return False


def pendentes(L=None):
    """(sistema mudado, regras mudadas, teste mudou) desde o último registro."""
    L = _ledger() if L is None else L
    if L is None:
        return [], [], False
    I = L.get("arquivos", {})
    mud = [f for f in sistema() if I.get(f) != impressao(f)]
    mud += [f for f in I if f not in set(sistema()) | set(regras()) | {TESTE, TESTE_USO} and os.path.basename(f) != "testar.py"
            and not os.path.exists(os.path.join(RAIZ, f))]          # apagado também conta
    reg = [f for f in regras() if I.get(f) != impressao(f)]
    return sorted(set(mud)), reg, I.get(TESTE) != impressao(TESTE) or I.get(TESTE_USO) != impressao(TESTE_USO)


def registrar(resumo, sem_regra=None, sem_teste=None, primeira=False, conserto=None):
    sem_regra = sem_regra or (f"conserto: {conserto}" if conserto else None)    # conserto não pede regra nova
    L = _ledger()
    mud, reg, tst = pendentes(L) if L else (sistema(), regras(), True)
    if not primeira:
        if not mud and not reg and not tst:
            return "nada pendente"
        if mud and not reg and not sem_regra:
            raise SystemExit("RECUSADO: o sistema mudou e nenhuma regra foi escrita. Se foi DECISÃO DELA, escreva a regra na "
                             "área com a data e as palavras dela. Se foi CONSERTO sem decisão nova: --conserto \"o quê\".\n  "
                             + "\n  ".join(mud))
        if mud and not tst and not sem_teste:
            raise SystemExit("RECUSADO: o sistema mudou e nenhum teste mudou (motor/testar.py ou motor/testar_uso.py). Toda "
                             "decisão nova ou conserto ganha um teste de uso real no mesmo passo. Só sem teste: --sem-teste \"porquê\".\n  "
                             + "\n  ".join(mud))
    novo = {"quando": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "arquivos": {f: impressao(f) for f in sistema() + regras() + [TESTE, TESTE_USO]}}
    with open(LEDGER + ".parte", "w", encoding="utf-8") as fh:
        json.dump(novo, fh, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(LEDGER + ".parte", LEDGER)
    novo_hist = not os.path.exists(HIST)
    with open(HIST, "a", encoding="utf-8") as fh:
        if novo_hist:
            fh.write("# Histórico de ajustes do sistema\n\nCada linha = um pedido formalizado: o que mudou, as regras e o teste "
                     "(motor/conferir_regras.py). Uma sessão nova lê daqui o que já foi feito.\n\n")
        extra = "".join(f" · sem {k}: {v}" for k, v in (("regra", sem_regra), ("teste", sem_teste)) if v)
        fh.write(f"- **{novo['quando']}** — {resumo}{extra}\n  - sistema: {', '.join(mud) or '—'}\n"
                 f"  - regras: {', '.join(reg) or '—'}{' · teste: motor/testar.py' if tst else ''}\n")
    return (f"registrado: {len(mud)} arquivo(s) do sistema, {len(reg)} de regra" + (", teste" if tst else "")
            + lembrete_comercial(mud + reg))


# o que o Editor Reels comercial tem PRÓPRIO (não vem daqui pelo montar.py): mudou o equivalente aqui, mudar lá no mesmo
# passo (2026-11-30: a regra do botão de espera entrou aqui e faltou no CLAUDE.md próprio dele)
PROPRIO_DO_COMERCIAL = {
    "CLAUDE.md": "modelo/CLAUDE.md",
    ".claude/settings.json": "modelo/scripts/hook.sh e modelo/settings.json",
    ".claude/skills/video-editor-configurar/SKILL.md": "modelo/passos/configurar.md",
    ".claude/skills/video-editor-atualizar/SKILL.md": "modelo/passos/atualizar.md",
}


def lembrete_comercial(mudados):
    """o que conferir no editor-comercial.nosync depois deste registro (vazio = nada)."""
    lst = [f"{f} → {PROPRIO_DO_COMERCIAL[f]}" for f in sorted(set(mudados)) if f in PROPRIO_DO_COMERCIAL]
    return ("\nEditor Reels: estes têm versão própria lá (editor-comercial.nosync), conferir se a mesma mudança vale: "
            + "; ".join(lst)) if lst else ""


def texto_pendente(mud, reg, tst):
    falta = []
    if not reg:
        falta.append("a REGRA, se foi decisão dela (conserto sem decisão nova: --conserto)")
    if not tst:
        falta.append("o TESTE de uso real (motor/testar.py ou motor/testar_uso.py)")
    return ("[regras] ATENÇÃO: o sistema mudou e ainda não foi formalizado: " + ", ".join(mud[:12])
            + (f" (+{len(mud) - 12})" if len(mud) > 12 else "") + ". "
            + (("Falta " + " e ".join(falta) + ". ") if falta else "")
            + "Conferir que TODO ajuste pedido está na regra e no teste, depois rodar "
              "~/.video-skill/bin/python -I motor/conferir_regras.py --ok \"o que mudou\".")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--hook" in a:
        # fim de cada resposta: pendente = o Claude continua e formaliza (uma vez; na 2ª vez passa, com o aviso, e a
        # próxima sessão avisa de novo no começo)
        try:
            entrada = json.load(sys.stdin)
        except Exception:
            entrada = {}
        if not autora() or _ledger() is None:
            sys.exit(0)
        mud, reg, tst = pendentes()
        if not mud:
            sys.exit(0)
        if entrada.get("stop_hook_active"):
            print(json.dumps({"systemMessage": "Ainda há ajustes do sistema sem regra registrada: a próxima sessão avisa no começo."}))
            sys.exit(0)
        sys.stderr.write(texto_pendente(mud, reg, tst))
        sys.exit(2)
    if "--inicio" in a:
        if autora() and _ledger() is not None:
            mud, reg, tst = pendentes()
            if mud:
                print(texto_pendente(mud, reg, tst) + " Fazer isso ANTES de qualquer outra coisa e avisar a Amanda em uma frase.")
        sys.exit(0)
    if "--ok" in a:
        i = a.index("--ok")
        opc = lambda k: a[a.index(k) + 1] if k in a else None
        print(registrar(a[i + 1], opc("--sem-regra"), opc("--sem-teste"), primeira="--primeira" in a, conserto=opc("--conserto")))
        sys.exit(0)
    mud, reg, tst = pendentes()
    if _ledger() is None:
        print("ainda sem registro: rodar --ok \"...\" --primeira depois de conferir que tudo está nas regras")
    elif not mud:
        print("tudo formalizado ✓")
    else:
        print(texto_pendente(mud, reg, tst))
