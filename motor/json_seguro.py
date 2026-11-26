"""Ler e gravar os arquivos que a página e o Claude mexem ao mesmo tempo (painel.json, midias.json) sem que um apague o
trabalho do outro (Amanda, 2026-11-21: "Mapeie novamente tudo o que gera retrabalho, apaga coisas que já foram feitas …
ISSO NÃO PODE ACONTECER").

- `editar(arq)`: trava o arquivo entre TODOS os programas (o servidor e cada script do motor: uma trava do sistema,
  não só dentro de um programa), lê, entrega o dicionário pra mudar e grava de uma vez (arquivo ao lado + troca) só se
  mudou. Quem chegar depois espera a vez (no máximo ~10 s) e lê o que o primeiro gravou.
- `ler(arq)`: lê com nova tentativa; arquivo que existe mas não abre (gravado pela metade por um programa antigo) NUNCA
  vira {} — dá erro, pra ninguém gravar um arquivo vazio por cima de um cheio.
- `juntar3(base, minha, atual)`: junta três versões. `base` = como estava quando EU li; `minha` = o que eu quero gravar;
  `atual` = o que está no arquivo agora (outro pode ter mudado). Vale o que eu mudei (minha ≠ base) e, no resto, o atual.
  Listas de lugares (por `id`), de opções (por `link`) e de perguntas (por `id` + `padrao`) são juntadas item a item;
  opção que eu acrescentei entra no fim; a que eu tirei sai; as escolhas (números da lista) andam junto com as opções.
"""
import contextlib, copy, json, os, time

_N = object()


@contextlib.contextmanager
def trava(arq, espera=10.0):
    caminho = arq + ".trava"
    fh = open(caminho, "a+")
    try:
        if os.name == "nt":
            import msvcrt
            fim = time.time() + espera
            while True:
                try:
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if time.time() > fim:
                        raise
                    time.sleep(0.05)
            try:
                yield
            finally:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fim = time.time() + espera
            while True:
                try:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError:
                    if time.time() > fim:
                        raise
                    time.sleep(0.05)
            try:
                yield
            finally:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    finally:
        fh.close()


def ler(arq, vazio=None):
    if not os.path.exists(arq):
        return {} if vazio is None else vazio
    erro = None
    for _ in range(6):
        try:
            with open(arq, encoding="utf-8") as f:
                return json.load(f)
        except ValueError as e:     # pela metade (um programa antigo gravando agora): espera e tenta de novo
            erro = e
            time.sleep(0.1)
    raise ValueError(f"{os.path.basename(arq)} não abre ({erro}); nada foi gravado por cima")


def gravar(arq, d):
    tmp = f"{arq}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, arq)


@contextlib.contextmanager
def editar(arq, vazio=None):
    with trava(arq):
        d = ler(arq, vazio)
        antes = json.dumps(d, sort_keys=True, ensure_ascii=False)
        yield d
        if json.dumps(d, sort_keys=True, ensure_ascii=False) != antes:
            gravar(arq, d)


# ---------- juntar três versões ----------
def _chave_item(x, tipo):
    if not isinstance(x, dict):
        return None
    if tipo == "lugares":
        return x.get("id")
    if tipo == "opcoes":
        if x.get("link"):
            return x["link"]
        if x.get("id") is not None:                    # opções das perguntas das Escolhas
            return "id:" + str(x["id"])
        return "t:" + str(x.get("tipo")) + "|" + str(x.get("titulo"))
    if tipo == "perguntas":
        return (x.get("id"), x.get("padrao"))
    return None


LISTAS = {"lugares": "lugares", "opcoes": "opcoes", "perguntas": "perguntas"}
INDICES = ("escolha", "escolhas")      # números que apontam pra lista de opções do mesmo lugar


def _lista(base, minha, atual, tipo):
    base, minha, atual = base or [], minha or [], atual or []
    B = {_chave_item(x, tipo): x for x in base}
    M = {_chave_item(x, tipo): x for x in minha}
    out = []
    for x in atual:
        k = _chave_item(x, tipo)
        if k in B and k not in M:
            continue                                  # eu tirei
        if k in M:
            out.append(juntar3(B.get(k, {}), M[k], x) if isinstance(x, dict) else M[k])
        else:
            out.append(copy.deepcopy(x))               # é do outro (ou eu não mexi)
    tem = {_chave_item(x, tipo) for x in out}
    for x in minha:                                    # eu acrescentei: entra no fim
        k = _chave_item(x, tipo)
        if k not in B and k not in tem:
            out.append(copy.deepcopy(x))
            tem.add(k)
    return out


def _remapear(indices, de_lista, para_lista):
    """números de `de_lista` -> números da mesma opção em `para_lista` (pelo link); a que sumiu sai."""
    chave = lambda o: _chave_item(o, "opcoes")
    pos = {chave(o): i for i, o in enumerate(para_lista)}
    def um(i):
        if isinstance(i, int) and 0 <= i < len(de_lista):
            return pos.get(chave(de_lista[i]))
        return None
    if isinstance(indices, list):
        r = [um(i) for i in indices]
        return [i for i in r if i is not None]
    return um(indices)


def juntar3(base, minha, atual):
    if not isinstance(minha, dict) or not isinstance(atual, dict):
        return copy.deepcopy(minha if minha != base else atual)
    base = base if isinstance(base, dict) else {}
    out = copy.deepcopy(atual)
    for k in set(base) | set(minha):
        if k in INDICES:
            continue
        b, m, a = base.get(k, _N), minha.get(k, _N), atual.get(k, _N)
        if k in LISTAS and isinstance(m, list):
            out[k] = _lista(b if isinstance(b, list) else [], m, a if isinstance(a, list) else [], LISTAS[k])
        elif m is _N:
            if b is not _N:
                out.pop(k, None)                       # eu tirei
        elif m == b:
            continue                                   # eu não mexi: vale o de agora
        elif isinstance(m, dict) and isinstance(a, dict) and isinstance(b, dict):
            out[k] = juntar3(b, m, a)
        else:
            out[k] = copy.deepcopy(m)
    if "opcoes" in out or any(k in minha for k in INDICES):   # as escolhas andam junto com as opções
        nova = out.get("opcoes") or []
        for k in INDICES:
            b, m, a = base.get(k, _N), minha.get(k, _N), atual.get(k, _N)
            if m is not _N and m != b:
                v = _remapear(m, minha.get("opcoes") or [], nova)
            elif m is _N and b is not _N:
                # EU tirei (ex.: de duas escolhidas pra uma, a página apaga "escolhas"): sai também do arquivo. Antes voltava
                # a de agora e a escolha desmarcada reaparecia na próxima atualização da página (Amanda, 2026-11-23: "não
                # está removendo a seleção quando clico novamente em cima de algo já selecionado")
                v = None
            elif a is not _N:
                v = _remapear(a, atual.get("opcoes") or [], nova)
            else:
                continue
            if v is None or v == []:
                out.pop(k, None)
                if k == "escolha":
                    out[k] = None
            else:
                out[k] = v
        if not out.get("escolha") and out.get("escolha") != 0 and out.get("escolhas"):
            out["escolha"] = out["escolhas"][0]
    return out
