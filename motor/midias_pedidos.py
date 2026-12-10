"""Comentários da aba Mídias que pedem mídia nova (Amanda, 2026-11-21: "quando houver, precisa considerar os
comentários para, se for relacionado à busca de novas mídias, fazer a busca na web do que foi pedido e apresentar as
mídias para as respectivas sessões. SÓ PARA AS SESSÕES QUE TIVERAM COMENTÁRIOS, SEM REFAZER TUDO OU GERAR RETRABALHO
EM CIMA DO QUE JÁ FOI FEITO PARA A SESSÃO EM QUESTÃO E, PRINCIPALMENTE, DAS OUTRAS SESSÕES").

O comentário fica em midias.json -> lugares[i].nota (a caixa "observação" de cada momento). Um comentário está
PENDENTE enquanto o texto dela for diferente de `nota_atendida` (o que o Claude já atendeu). Assim um comentário novo,
ou mudado, volta a ser pendente, e um já atendido nunca é refeito.

  python motor/midias_pedidos.py projetos/<slug> ver
      os comentários pendentes: momento, tempo, fala, o pedido e os links que o lugar já tem (pra não repetir)
  python motor/midias_pedidos.py projetos/<slug> comecar
      liga o aviso da página ANTES de buscar: "buscando o que você pediu nos N comentários", os passos de um pedido
      (regras.PASSOS_PEDIDOS) e o tempo de verdade (regras.minutos_pedidos: ~1,5 min por comentário), nunca os 15–20 min
      da busca inteira; o aviso sai sozinho com `painel.py <pj> pronto` no fim
  python motor/midias_pedidos.py projetos/<slug> acrescentar <lugar> <opcoes.json> ["resposta"]
      acrescenta as opções da busca SÓ nesse lugar, no fim da lista (as opções e a escolha dela continuam onde estão),
      marcadas "nova" (etiqueta na página), sem repetir link que já existe; faz as miniaturas, a conferência e a
      prévia só desse lugar (--so); marca o comentário como atendido e grava a resposta que aparece embaixo dele.
      opcoes.json = [{"tipo", "titulo", "fonte", "link", ...}] no formato de sempre do midias.json
  python motor/midias_pedidos.py projetos/<slug> responder <lugar> "resposta"
      comentário que não é busca (ou sem nada bom pra trazer): responde e marca atendido, sem mexer nas opções

Nunca rodar o midias_miniaturas.py/midias_quadros.py do projeto inteiro pra atender um comentário.
"""
import json, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

AQUI = os.path.dirname(os.path.abspath(__file__))


def ler(pj):
    import json_seguro
    return json_seguro.ler(os.path.join(pj, "midias.json"))


def gravar(pj, D):
    import midias_arquivo
    midias_arquivo.gravar(os.path.join(pj, "midias.json"), D)


def pendente(l):
    n = (l.get("nota") or "").strip()
    import midias_arquivo     # momento que saiu do vídeo no Preview: o comentário dele não é pedido (fora_do_video)
    return bool(n) and not l.get("oculto_por") and not midias_arquivo.fora_do_video(l) and n != (l.get("nota_atendida") or "").strip()


def pendentes(D):
    return [l for l in D.get("lugares", []) if pendente(l)]


def mmss(t):
    s = round(t or 0)
    return f"{s // 60}:{s % 60:02d}"


def texto_pedidos(n):
    return "buscando o que você pediu " + (f"nos {n} comentários" if n > 1 else "no seu comentário")


def mudar_lugar(pj, lid, fn, tira_envio=False):
    """sob a trava entre programas, relê o arquivo de agora, aplica fn só no lugar `lid` e grava de uma vez (os outros
    lugares e os cliques dela não mudam). tira_envio: opção nova pede que ela envie de novo (o "enviado" sai junto)."""
    import json_seguro
    with json_seguro.editar(os.path.join(pj, "midias.json")) as D:
        l = next((x for x in D.get("lugares", []) if x.get("id") == lid), None)
        if l is None:
            raise SystemExit(f"lugar {lid} não existe no midias.json")
        r = fn(l)
        if tira_envio and r and D.get("enviado"):
            D["enviado"] = None
    return r


def acrescentar(l, novas, resposta=None):
    """acrescenta no fim (nunca mexe nos índices das opções que existem, onde ficam as escolhas dela)."""
    tem = {o.get("link") for o in l.get("opcoes", []) if o.get("link")}
    pedido = (l.get("nota") or "").strip()
    n = 0
    for o in novas:
        if not o.get("link") or o["link"] in tem:
            continue
        o = dict(o, nova=True, pedido_nota=pedido)
        # capa que o Claude já guardou (TikTok bloqueia baixar: foto tirada no Chrome dela) fica; sem capa local, o
        # midias_miniaturas faz (revisão de 2026-11-21: a capa do TikTok sumia e o cartão ficava vazio)
        if o.get("thumb") and not str(o["thumb"]).startswith("http"):
            o["thumb_de"] = o["link"]
        else:
            o.pop("thumb", None)
        l.setdefault("opcoes", []).append(o)
        tem.add(o["link"])
        n += 1
    l["nota_atendida"] = pedido
    l["nota_resposta"] = resposta or (f"Trouxe {n} opç{'ão' if n == 1 else 'ões'} nova{'' if n == 1 else 's'} pro seu pedido "
                                      f"(no fim da lista, com a etiqueta “nova”). Escolha e clique em Enviar escolhas de novo." if n else
                                      "Procurei, mas não achei nada melhor do que as opções que já estão aqui.")
    l["nota_resposta_em"] = time.strftime("%d/%m/%Y %H:%M")
    return n


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    pj, cmd = os.path.abspath(sys.argv[1]), sys.argv[2]
    if cmd == "ver":
        ps = pendentes(ler(pj))
        if not ps:
            print("nenhum comentário pendente na aba Mídias")
        for l in ps:
            print(f"PENDENTE {l['id']} · {mmss(l.get('de'))}–{mmss(l.get('ate'))} · {l.get('layout') or ''}")
            print(f"  fala: {l.get('fala', '')}")
            print(f"  pedido: {l.get('nota', '').strip()}")
            print(f"  já tem {len(l.get('opcoes', []))} opções: " + " | ".join(o.get("link", "") for o in l.get("opcoes", []) if o.get("link")))
        return
    if cmd == "comecar":
        import regras, painel
        n = len(pendentes(ler(pj)))
        if not n:
            print("nenhum comentário pendente: nada a ligar")
            return
        painel.trabalhando(pj, "midias", texto_pedidos(n), f"uns {regras.minutos_pedidos(n)} min", passos=regras.PASSOS_PEDIDOS)
        print(f"aviso ligado: {texto_pedidos(n)} · uns {regras.minutos_pedidos(n)} min")
        return
    if cmd == "acrescentar":
        lid, arq = sys.argv[3], sys.argv[4]
        resp = sys.argv[5] if len(sys.argv) > 5 else None
        novas = json.load(open(arq, encoding="utf-8"))
        # opção nova = ela escolhe e envia de novo (o "enviado" sai, como quando ela muda uma escolha), na mesma gravação
        n = mudar_lugar(pj, lid, lambda l: acrescentar(l, novas, resp), tira_envio=True)
        # miniaturas + conferência + prévia SÓ deste lugar
        subprocess.run([sys.executable, "-I", os.path.join(AQUI, "midias_miniaturas.py"), pj, "--so", lid])
        print(f"{lid}: {n} opção(ões) nova(s) acrescentada(s); comentário marcado como atendido")
        return
    if cmd == "responder":
        lid, resp = sys.argv[3], sys.argv[4]

        def f(l):
            l["nota_atendida"] = (l.get("nota") or "").strip()
            l["nota_resposta"], l["nota_resposta_em"] = resp, time.strftime("%d/%m/%Y %H:%M")
        mudar_lugar(pj, lid, f)
        print(f"{lid}: respondido")
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
