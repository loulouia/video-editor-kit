"""LEGENDA EM BLOCOS (palavra por palavra: Elegante e os "Blocos com 2/3 linhas" do Amanda 2 e do Shelby Sapp) — a conta
das linhas, PORTA ÚNICA (Amanda, 2026-11-19: "NÃO PODE TER NENHUMA DIFERENÇA. O que o usuário vê deve ser o que ele recebe!").

O vídeo (motor/gerar.py) usa esta função; o celular da aba Escolhas usa a cópia em JavaScript, motor/legenda_pp.js →
ajustarLinhasPP, que o testar.py roda com os mesmos casos e confere que dá o mesmo resultado.

ajustar_linhas: linha mais larga que a área do texto: primeiro o destaque daquela linha diminui (até `emin`); se não
bastar, a linha quebra em duas, o mais equilibrado possível (nunca no meio de um destaque de 2 palavras, nem deixando só
palavra de ligação num lado); se não der pra quebrar, o destaque diminui o quanto precisar (PLAYBOOK basico §0.1).
  linhas: [[índices]], dest: set de índices, mede(ks, e) -> largura em px, liga(k) -> a palavra k é de ligação
  -> (novas_linhas, escalas)  (escala None = a do estilo)
"""

# palavras de ligação da legenda em blocos (o gerar.py usa estas; = LIG_PP do legenda_pp.js, conferido pelo testar.py)
LIG_PP = {"pra", "para", "de", "do", "da", "dos", "das", "que", "e", "o", "a", "os", "as", "um", "uma", "no", "na",
          "nos", "nas", "com", "em", "por", "se", "ao", "aos", "à", "às", "pelo", "pela", "num", "numa", "mas", "ou", "nem"}


def ajustar_linhas(linhas, dest, mede, liga, maxw, esc_pad, emin):
    novas, escalas, pend = [], [], [list(ln) for ln in linhas]
    while pend:
        ln = pend.pop(0)
        if mede(ln, esc_pad) <= maxw:
            novas.append(ln); escalas.append(None); continue
        if dest & set(ln):
            e = esc_pad
            while e > emin and mede(ln, e) > maxw:
                e = round(e - 0.02, 2)
            if mede(ln, e) <= maxw:
                novas.append(ln); escalas.append(e); continue
        lig = lambda ks: all(liga(k) for k in ks)
        cortes = [x for x in range(1, len(ln))
                  if not (ln[x - 1] in dest and ln[x] in dest and ln[x] == ln[x - 1] + 1) and not lig(ln[:x]) and not lig(ln[x:])]
        if cortes:
            total = mede(ln, esc_pad)
            corte = min(cortes, key=lambda x: abs(total / 2 - mede(ln[:x], esc_pad)))
            pend[:0] = [ln[:corte], ln[corte:]]; continue
        e = esc_pad
        while e > 1 and mede(ln, e) > maxw:
            e = round(e - 0.02, 2)
        novas.append(ln); escalas.append(e if dest & set(ln) else None)
    return novas, escalas
