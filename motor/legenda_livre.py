"""LEGENDA SEPARADA DO CAMINHO SEM ESTILO (Amanda, 2026-11-19: "SEM AFETAR OS ESTILOS/PADRÕES E A LÓGICA QUE JÁ FUNCIONA";
"deve realmente entrar como regra/diretriz essa questão de avisar se a cópia está diferente do padrão, pra mim autora.
porque se eu mudar o padrão, posso esquecer de cascatear as mudanças para a cópia").

O vídeo SEM ESTILO (motor/sem_estilo.py) desenha a legenda por uma CÓPIA do código de legenda dos estilos, em
motor/livre/. Os arquivos originais (motor/gerar.py, gerar_layouts.py, …) nunca mudam por causa do caminho sem estilo:
os estilos continuam exatamente como estão.

Como a cópia é feita, pra nunca ficar pra trás:
  cópia = arquivo original do estilo  +  as adaptações do caminho sem estilo (motor/livre/adaptacoes.diff)
  - `copiar`  refaz a cópia a partir dos originais de agora e reaplica as adaptações (é assim que uma mudança da autora
              na legenda de um estilo chega na cópia); se uma adaptação não encaixa mais, para e diz onde.
  - `guardar` depois de adaptar a cópia (parte 3), guarda as adaptações (o diff entre o original e a cópia).
  - `conferir` diz se algum original mudou depois da última cópia (= a cópia ficou diferente da legenda do estilo) ou
              se a cópia foi mexida sem `guardar`. Na pasta da autora, roda no começo da sessão (motor/inicio.py) e no
              fim de cada resposta (hook Stop): o aviso "[legenda] ATENÇÃO" vai pro Claude, que atualiza a cópia na hora
              (`copiar` + conferir a mesma frase nos dois) e avisa a Amanda em uma frase.

O que é copiado: o código que DESENHA a legenda (dividir em blocos, destaques, desviar do rosto/foto/título/palavra-chave,
movimento do texto, sincronia com a fala pelo som, sincronia pelo tom do Elegante, legenda desenhada do estilo Amanda,
projeto do CapCut dos estilos de cartão). O que NÃO é copiado, de propósito: as regras do sistema que valem igual pra
todos (config.py: área segura, tamanho escolhido, maiúsculas, fonte; regras.py: contas puras) e os valores de cada
legenda, que ficam no padrao.json do estilo e são lidos de lá (mudou o padrao.json, a cópia já usa o novo).

Uso: python motor/legenda_livre.py copiar | guardar | conferir [--hook | --inicio]
"""
import hashlib, json, os, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
LIVRE = os.path.join(AQUI, "livre")
ORIGEM = os.path.join(LIVRE, "origem.json")
ADAPT = os.path.join(LIVRE, "adaptacoes.diff")

# arquivo original -> as legendas (estilos) que ele desenha. A ordem é a do aviso.
# Sem estilo usa SÓ a legenda do sistema (estilo Amanda): o bloco "Estilo da legenda", que escolhia a legenda de outro
# estilo, saiu a pedido da Amanda (2026-11-19), então só a lógica dessa legenda é copiada.
ARQUIVOS = {
    "gerar_layouts.py": ["Amanda"],          # legenda do estilo Amanda (blocos simples e compostos, desviar do rosto e da foto)
    "legenda_composta.py": ["Amanda"],       # a legenda desenhada (tamanhos diferentes)
    "legenda_divide.py": ["Amanda"],         # bloco simples nunca passa do máximo de palavras
    "voz.py": ["Amanda"],                    # legenda nunca antes da fala (pelo som)
    "movimento.js": ["Amanda"],              # movimento do texto
}


def _sha(f):
    try:
        with open(f, "rb") as fh:
            return hashlib.sha1(fh.read()).hexdigest()[:16]
    except OSError:
        return None


def _ler(f, padrao=None):
    try:
        with open(f, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return padrao


def copiar():
    """refaz motor/livre/ a partir dos originais de agora e reaplica as adaptações. Nada é trocado se uma adaptação não
    encaixar: a cópia de antes continua e a mensagem diz onde."""
    tmp = LIVRE + ".novo"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    for a in ARQUIVOS:
        shutil.copy2(os.path.join(AQUI, a), os.path.join(tmp, a))
    if os.path.isfile(ADAPT) and os.path.getsize(ADAPT):
        r = subprocess.run(["patch", "-p1", "--no-backup-if-mismatch", "-s", "-d", tmp, "-i", ADAPT],
                           capture_output=True, text=True)
        if r.returncode != 0:
            shutil.rmtree(tmp, ignore_errors=True)
            raise SystemExit("PARADO: uma adaptação do caminho sem estilo não encaixa mais no código novo da legenda. "
                             "Adaptar à mão em motor/livre/ e rodar `guardar`.\n" + (r.stdout + r.stderr).strip()[:1500])
    if os.path.isfile(ADAPT):
        shutil.copy2(ADAPT, os.path.join(tmp, "adaptacoes.diff"))
    with open(os.path.join(tmp, "__init__.py"), "w", encoding="utf-8") as fh:
        fh.write("# cópia da legenda do caminho sem estilo (motor/legenda_livre.py). Não editar sem `guardar` depois.\n")
    O = {"arquivos": {a: {"original": _sha(os.path.join(AQUI, a)), "copia": _sha(os.path.join(tmp, a))} for a in ARQUIVOS}}
    with open(os.path.join(tmp, "origem.json"), "w", encoding="utf-8") as fh:
        json.dump(O, fh, ensure_ascii=False, indent=1)
    velha = LIVRE + ".velha"
    shutil.rmtree(velha, ignore_errors=True)
    if os.path.isdir(LIVRE):
        os.replace(LIVRE, velha)
    os.replace(tmp, LIVRE)
    shutil.rmtree(velha, ignore_errors=True)
    return f"cópia da legenda refeita: {len(ARQUIVOS)} arquivo(s) em motor/livre/"


def guardar():
    """guarda as adaptações feitas em motor/livre/ (o diff entre o original e a cópia). Só com os originais iguais aos da
    última cópia: senão o diff misturaria a mudança da autora com a adaptação."""
    O = _ler(ORIGEM, {}).get("arquivos") or {}
    mudou = [a for a in ARQUIVOS if _sha(os.path.join(AQUI, a)) != (O.get(a) or {}).get("original")]
    if mudou:
        raise SystemExit("PARADO: o original mudou depois da última cópia (" + ", ".join(mudou) + "). Rodar `copiar` antes.")
    partes = []
    for a in ARQUIVOS:
        r = subprocess.run(["diff", "-u", "--label", f"a/{a}", "--label", f"b/{a}", os.path.join(AQUI, a), os.path.join(LIVRE, a)],
                           capture_output=True, text=True)
        if r.returncode == 1:
            partes.append(r.stdout)
    with open(ADAPT, "w", encoding="utf-8") as fh:
        fh.write("".join(partes))
    for a in ARQUIVOS:
        O.setdefault(a, {})["copia"] = _sha(os.path.join(LIVRE, a))
    with open(ORIGEM, "w", encoding="utf-8") as fh:
        json.dump({"arquivos": O}, fh, ensure_ascii=False, indent=1)
    return f"adaptações guardadas: {len(partes)} arquivo(s) adaptado(s)"


def conferir():
    """[(arquivo, o que houve, legendas afetadas)] — vazio = a cópia está igual à legenda dos estilos."""
    O = _ler(ORIGEM)
    if O is None:
        return [("livre/", "a cópia ainda não foi feita", ["todas"])]
    O = O.get("arquivos") or {}
    out = []
    for a, quem in ARQUIVOS.items():
        o = O.get(a) or {}
        if _sha(os.path.join(AQUI, a)) != o.get("original"):
            out.append((a, "a legenda do estilo mudou e a cópia não", quem))
        elif _sha(os.path.join(LIVRE, a)) != o.get("copia"):
            out.append((a, "a cópia foi mexida sem guardar as adaptações", quem))
    return out


def texto(prob):
    quem = []
    for _, _, q in prob:
        quem += [x for x in q if x not in quem]
    linhas = "; ".join(f"motor/{a}: {o} ({', '.join(q)})" for a, o, q in prob)
    return ("[legenda] ATENÇÃO: a cópia da legenda do caminho sem estilo ficou diferente da legenda "
            + ("de todos os estilos" if "todas" in quem else "do(s) estilo(s) " + ", ".join(quem)) + ". " + linhas
            + ". Atualizar a cópia AGORA: `~/.video-skill/bin/python -I motor/legenda_livre.py copiar` (reaplica as "
              "adaptações; se alguma não encaixar, adaptar à mão e rodar `guardar`), conferir com o motor/testar.py e "
              "avisar a Amanda em uma frase qual legenda foi atualizada na cópia.")


def _autora():
    try:
        sys.path.insert(0, AQUI)
        import estilos
        return estilos.autora()
    except Exception:
        return False


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else "conferir"
    if cmd == "copiar":
        print(copiar())
    elif cmd == "guardar":
        print(guardar())
    elif cmd == "conferir":
        if ("--hook" in a or "--inicio" in a) and not _autora():
            sys.exit(0)            # só na pasta da autora: a cliente nunca vê aviso de sistema
        p = conferir()
        if "--hook" in a:
            try:
                entrada = json.load(sys.stdin)
            except Exception:
                entrada = {}
            if not p:
                sys.exit(0)
            if entrada.get("stop_hook_active"):
                print(json.dumps({"systemMessage": "A cópia da legenda do caminho sem estilo está diferente da legenda dos estilos: a próxima sessão avisa no começo."}))
                sys.exit(0)
            sys.stderr.write(texto(p))
            sys.exit(2)
        if "--inicio" in a:
            if p:
                print(texto(p) + " Fazer isso ANTES de qualquer outra coisa.")
            sys.exit(0)
        print(texto(p) if p else "a cópia da legenda está igual à legenda dos estilos")
        sys.exit(1 if p else 0)
    else:
        sys.exit("comando: copiar | guardar | conferir [--hook | --inicio]")
