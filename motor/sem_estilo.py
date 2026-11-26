"""ESCOLHAS SEM ESTILO (Amanda, 2026-11-19): na aba Escolhas, em vez de marcar um estilo pronto, ela escolhe item por item:
  - a legenda é a do SISTEMA (a do estilo de base), ajustada pelas variáveis que já existem na aba (fonte, detalhes da
    fonte, tamanho, cores, movimento). O bloco "Estilo da legenda" (escolher a legenda de outro estilo) saiu a pedido
    dela (2026-11-19: "não faz sentido algum… não foi isso que te pedi");
  - Zooms dinâmicos: sim (o zoom do corte e o zoom animado do jeito que o sistema faz no estilo Amanda, no vídeo inteiro)
    ou não;
  - Layout: um jeito de mostrar da aba Mídias, que entra em todos os momentos com mídia (ela troca momento a momento na
    aba Mídias; momento sem mídia = ela falando).
O resto (divisão dos momentos, ritmo, som, filtros, velocidade, opcionais) é o do SISTEMA, igual ao estilo de BASE
(amanda-dinamico hoje). Os estilos nunca mudam por causa disso.

PORTA ÚNICA das opções: a página (servidor -> "sem_estilo") e o motor (plano.py ler/visual, storyboard.py) leem daqui.
Gravado em painel.json -> plano.sem_estilo (true) + plano.livre {"zooms": true|false, "layout": <código>} e, aprovado,
em projeto.json -> "sem_estilo" {zooms, layout}.

Uso: python motor/sem_estilo.py        (mostra as opções)
"""
import glob, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from config import RAIZ, estilos_de  # noqa: E402

BASE = "amanda-dinamico"        # o "sistema": divisão dos momentos, ritmo e motor de quem não marca estilo
ITENS = ("zooms", "layout")
LAYOUT_FORA = {"B1"}            # "só você falando" é o momento sem mídia, não um layout pra escolher


def _ler(f):
    with open(f, encoding="utf-8") as fh:
        return json.load(fh)


def legendas():   # não aparece mais na aba (o bloco saiu); fica pra quem quiser listar as legendas dos estilos
    """[{id, nome}] as legendas dos estilos da autora que dá pra escolher (nunca o narrado, nem estilo aposentado ou de cliente)."""
    import estilo_info
    out = []
    for pf in sorted(glob.glob(os.path.join(RAIZ, "padroes", "*", "padrao.json"))):
        pid = os.path.basename(os.path.dirname(pf))
        try:
            S = _ler(pf)
        except Exception:  # noqa: BLE001
            continue
        if pid.startswith("meu-") or S.get("modo") == "narrado" or S.get("aposentado"):
            continue
        out.append({"id": pid, "nome": estilo_info.apresentacao(pid, S)["nome"]})
    base = [o for o in out if o["id"] == BASE]          # a do sistema primeiro
    return base + [o for o in out if o["id"] != BASE]


def layouts():
    """[{codigo, nome, curto, jeito}] os jeitos de mostrar da base, sem os pendentes e sem o "só você falando"."""
    import estilo_info
    S = _ler(os.path.join(RAIZ, "padroes", BASE, "padrao.json"))
    out = []
    for e in estilos_de(S):
        if e.get("pendente") or e["codigo"] in LAYOUT_FORA:
            continue
        out.append({"codigo": e["codigo"], "nome": e.get("nome") or e["codigo"], "curto": e.get("curto") or e.get("nome"),
                    "jeito": estilo_info._jeito(S, e["codigo"])})
    return out


def opcoes():
    """o que a página precisa pra desenhar os três itens."""
    return {"base": BASE, "layouts": layouts()}


def falta(livre):
    """os itens que ainda faltam escolher (vazio = completo)."""
    L = livre or {}
    out = []
    if not isinstance(L.get("zooms"), bool):
        out.append("zooms")
    if L.get("layout") not in {o["codigo"] for o in layouts()}:
        out.append("layout")
    return out


def do_plano(pl):
    """{zooms, layout} do painel.json -> plano, ou None quando ela marcou um estilo."""
    if not (pl or {}).get("sem_estilo"):
        return None
    L = pl.get("livre") or {}
    return {k: L.get(k) for k in ITENS}


if __name__ == "__main__":
    print(json.dumps(opcoes(), ensure_ascii=False, indent=1))
