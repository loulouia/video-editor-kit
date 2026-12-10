/* Busca (Amanda, 2026-12-03; camada "atras"). Uma caixa de busca desce acima da cabeça dela e digita a frase enquanto
   ela fala, letra por letra, de palavra em palavra; embaixo abrem as sugestões, que se completam conforme a frase cresce
   (o já digitado em letra normal, o que completa em negrito, como numa busca de verdade). O painel passa atrás dela: o
   motor desenha o efeito sozinho e vaza nele o contorno dela, com a sombra dela (camada "atras"). No fim a 1ª sugestão
   acende, leva um toque e tudo sobe e sai antes do corte.
   Sons: o sopro da entrada e da saída, uma tecla por letra, o toque (sopro.wav, tecla.wav, toque.wav nesta pasta; o motor
   põe no vídeo pelo EFEITOS_SONS, a página toca na prévia).
   params: texto (a busca), sugestao1..4 (vazias = completadas sozinhas a partir da busca), cor (da caixa e do painel; as
   letras escolhem sozinhas escuro ou claro), fonte (Inter de fábrica; o motor manda _familia, _peso e _faixa, as
   grossuras que ela tem). Medidas pelo lugar que o editor dá (o espaço acima da cabeça): a caixa cabe nele, o painel
   desce atrás dela. Só tweens na `tl`; as letras aparecem com `display` (texto digitado: o cursor anda junto com elas).
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var CAIXA_H = 88, LINHA_H = 66, VAO = 10, BORDA = 8;   // px (antes de encolher): a caixa, cada sugestão, o vão, a borda do painel
  var LETRA_CAIXA = 46, LETRA_LINHA = 37, MARGEM_TXT = 92;   // px: as letras da busca, das sugestões, onde o texto começa
  var RAIO_CAIXA = 44, RAIO_PAINEL = 28;                // px: os cantos
  var MENOR = 0.72;                                     // o menor tamanho: só a caixa precisa caber acima da cabeça (o painel passa atrás)
  var PESO_BUSCA = 400, PESO_DIGITADO = 400, PESO_COMPLETA = 700;   // a grossura: a busca e o já digitado normais, o que completa forte
  var ESPACO_BUSCA = "-0.015em", ESPACO_LINHA = "-0.012em";         // as letras um tiquinho mais juntas, como numa busca de verdade
  var ACESA = 0.08, APERTADA = 0.15, ICONE = 0.42, DEDO = 0.22;     // a força da linha acesa, apertada, das lupas e do toque
  var MAX_SUG = 4;                                      // sugestões no painel
  var ABRE = 0.4;                                       // o painel abre quando 40% da busca foi digitada (ou na 2ª palavra)
  var DESCE = 0.14, SEGURA = 0.28, TOQUE = 0.2, SOBE = 0.2;   // s: a caixa desce; espera antes do toque; toque até subir; a subida
  var QD = 1 / 30;                                      // um quadro: uma letra por quadro, como dedos rápidos
  var COMPLETA = ["passo a passo", "como fazer", "o que significa", "pra iniciantes"];   // a sugestão vazia completa a busca com estas
  var SOMBRA = "0 14px 34px rgba(0,0,0,.26), 0 2px 6px rgba(0,0,0,.16)";   // a sombra da caixa e do painel no vídeo dela

  function busca(p) { return String(p.texto || "").replace(/\s+/g, " ").trim().toLowerCase(); }
  function sugestoes(p) {
    var q = busca(p), s = [];
    for (var k = 1; k <= MAX_SUG; k++) {
      var v = String(p["sugestao" + k] || "").replace(/\s+/g, " ").trim();
      s.push(v || (q + " " + COMPLETA[k - 1]));
    }
    return s;
  }
  // os tempos do efeito: a mesma conta pro desenho e pros sons. As palavras entram espalhadas pelo quadro (como a fala),
  // cada uma digitada uma letra por quadro; em quadro curto tudo encolhe junto, sem cortar nada
  function tempos(p, inicio, duracao) {
    var q = busca(p), fim = inicio + duracao, k = Math.min(1, duracao / 2.2);
    var desce = DESCE * Math.max(0.6, k), segura = SEGURA * k, toque = TOQUE * k, sobe = SOBE * Math.max(0.7, k);
    var a = inicio + desce + QD, b = fim - segura - toque - sobe - QD;
    var pal = q.split(" "), n = Array.from(q).length, letras = [], t = a;      // letra por letra (um emoji conta 1)
    pal.forEach(function (w, j) {
      var ini = a + (b - a) * j / Math.max(1, pal.length) * 0.92;
      t = Math.max(t, ini);
      for (var c = 0; c < Array.from(w).length + (j < pal.length - 1 ? 1 : 0); c++) { letras.push(t); t += QD; }
    });
    if (letras.length && letras[letras.length - 1] > b) letras = letras.map(function (x, j) { return a + (b - a) * j / Math.max(1, n - 1); });
    var ult = letras.length ? letras[letras.length - 1] : a;
    var abre = Math.max(Math.ceil(n * ABRE), Array.from(pal[0] || "").length + 1 + Math.min(1, (pal[1] || "").length)), estados = [];
    pal.reduce(function (cont, w, j) {        // as sugestões se completam no fim de cada palavra, depois de o painel abrir
      var fimW = cont + Array.from(w).length;
      if (fimW >= Math.min(abre, n)) estados.push([letras[Math.min(n, fimW) - 1], fimW]);
      return fimW + 1;
    }, 0);
    if (!estados.length || estados[estados.length - 1][1] < n) estados.push([ult, n]);
    var tq = ult + segura;
    return {desce: desce, letras: letras, estados: estados, ult: ult, toque: tq, sobe: tq + toque, dsobe: sobe};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["busca"] = function (p, inicio, duracao) {
    var q = Array.from(busca(p)); if (!q.length) return [];
    var T = tempos(p, inicio, duracao), s = [[inicio, "sopro.wav"]];      // o volume de cada som mora no catálogo
    T.letras.forEach(function (t, j) { if (q[j] !== " ") s.push([t, "tecla.wav"]); });
    s.push([T.toque, "toque.wav"], [T.sobe, "sopro.wav"]);
    return s;
  };

  function lupa(px, cor, traco) {
    return '<svg width="' + px + '" height="' + px + '" viewBox="0 0 40 40"><circle cx="17" cy="17" r="11" fill="none" stroke="' + cor +
      '" stroke-width="' + traco + '"/><path d="M25 25 L34 34" stroke="' + cor + '" stroke-width="' + traco + '" stroke-linecap="round"/></svg>';
  }
  function luz(h) { var n = parseInt(String(h).slice(1), 16) || 0; return (0.2126 * (n >> 16 & 255) + 0.7152 * (n >> 8 & 255) + 0.0722 * (n & 255)) / 255; }
  function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  function comum(a, b) { var n = 0; while (n < a.length && n < b.length && a[n].toLowerCase() === b[n].toLowerCase()) n++; return n; }

  window.EFEITOS["busca"] = function (el, p, inicio, duracao, tl) {
    var q = busca(p); if (!q) return;
    var T = tempos(p, inicio, duracao), S = sugestoes(p);
    // o tamanho pelo lugar que o editor dá (% da tela de 1080×1920), nunca pelo que o navegador mede (no vídeo o clip
    // ainda está escondido e mediria 0): só a caixa precisa caber no espaço acima da cabeça (o painel passa atrás dela)
    var w = parseFloat(el.style.width) / 100 * 1080 || 900;
    var h = parseFloat(el.style.height) / 100 * 1920 || 0;      // 0 = a cabeça no topo da área segura: a caixa no menor tamanho
    var e = Math.max(MENOR, Math.min(1, h / (CAIXA_H + VAO)));
    var v = function (x) { return Math.round(x * e * 10) / 10; };
    var fundo = /^#[0-9A-Fa-f]{6}$/.test(p.cor || "") ? p.cor : "#FFFFFF";
    var tinta = luz(fundo) > 0.55 ? "#16161A" : "#FFFFFF";
    var fam = p._familia ? '"' + p._familia + '"' : "inherit";
    // fonte com as grossuras todas (variável): normal e forte como numa busca; fonte de uma grossura só: a parte já
    // digitada fica mais clara, pra continuar dando pra ver o que completa
    var varia = /\d+\s+\d+/.test(String(p._faixa || "")), um = p._peso || PESO_BUSCA;
    var pBusca = varia ? PESO_BUSCA : um, pDig = varia ? PESO_DIGITADO : um, pForte = varia ? PESO_COMPLETA : um, clara = varia ? 1 : 0.6;
    var caixaH = v(CAIXA_H), linhaH = v(LINHA_H), borda = v(BORDA), mtx = v(MARGEM_TXT);
    var painelY = caixaH + v(VAO), painelH = 2 * borda + linhaH * MAX_SUG;
    var raiz = document.createElement("div");
    raiz.style.cssText = "position:absolute;left:0;top:0;width:" + w + "px;height:" + (painelY + painelH) + "px;font-family:" + fam + ";color:" + tinta;
    el.appendChild(raiz);

    // o painel das sugestões (passa atrás dela): um jogo de linhas por momento da digitação, o já digitado em letra
    // normal e o que completa em negrito
    var painel = document.createElement("div");
    painel.style.cssText = "position:absolute;left:0;top:" + painelY + "px;width:" + w + "px;height:" + painelH + "px;overflow:hidden;" +
      "background:" + fundo + ";border-radius:" + v(RAIO_PAINEL) + "px;box-shadow:" + SOMBRA + ";opacity:0";
    var luzLinha = "background:" + tinta + ";opacity:0;position:absolute;left:" + borda + "px;top:" + borda + "px;width:" + (w - 2 * borda) +
      "px;height:" + linhaH + "px;border-radius:" + (v(RAIO_PAINEL) - borda) + "px";
    var acesa = document.createElement("div"); acesa.style.cssText = luzLinha; painel.appendChild(acesa);
    for (var r = 0; r < MAX_SUG; r++) {
      var ic = document.createElement("div");
      ic.style.cssText = "position:absolute;left:" + (mtx / 2 - v(14)) + "px;top:" + (borda + r * linhaH + (linhaH - v(28)) / 2) + "px;opacity:" + ICONE;
      ic.innerHTML = lupa(v(28), tinta, 3.4); painel.appendChild(ic);
    }
    var jogos = T.estados.map(function (st) {
      var dig = Array.from(q).slice(0, st[1]).join("").replace(/\s+$/, ""), j = document.createElement("div");
      j.style.cssText = "position:absolute;inset:0;opacity:0";
      j.innerHTML = S.map(function (s, r) {
        var n = comum(dig, s);
        return '<div style="position:absolute;left:' + mtx + 'px;top:' + (borda + r * linhaH) + 'px;width:' + (w - mtx - borda) + 'px;height:' + linhaH +
          'px;line-height:' + linhaH + 'px;font-size:' + v(LETRA_LINHA) + 'px;letter-spacing:' + ESPACO_LINHA + ';white-space:pre;overflow:hidden">' +
          '<span style="opacity:' + clara + ';font-weight:' + pDig + '">' + esc(s.slice(0, n)) + '</span><span style="font-weight:' + pForte + '">' + esc(s.slice(n)) + '</span></div>';
      }).join("");
      painel.appendChild(j); return j;
    });
    raiz.appendChild(painel);

    // a caixa de busca: a lupa, as letras (uma por quadro), o cursor na frente, o "x" quando tem letra
    var caixa = document.createElement("div");
    caixa.style.cssText = "position:absolute;left:0;top:0;width:" + w + "px;height:" + caixaH + "px;background:" + fundo +
      ";border-radius:" + v(RAIO_CAIXA) + "px;box-shadow:" + SOMBRA;
    var lp = document.createElement("div");
    lp.style.cssText = "position:absolute;left:" + (mtx / 2 - v(21)) + "px;top:" + (caixaH - v(42)) / 2 + "px";
    lp.innerHTML = lupa(v(42), tinta, 2.9); caixa.appendChild(lp);
    var linha = document.createElement("div");
    linha.style.cssText = "position:absolute;left:" + mtx + "px;top:0;height:" + caixaH + "px;line-height:" + caixaH + "px;font-size:" +
      v(LETRA_CAIXA) + "px;font-weight:" + pBusca + ";letter-spacing:" + ESPACO_BUSCA + ";white-space:pre";
    var spans = Array.from(q).map(function (c) {
      var s = document.createElement("span"); s.textContent = c; s.style.display = "none"; linha.appendChild(s); return s;
    });
    var cursor = document.createElement("span");
    cursor.style.cssText = "display:inline-block;width:" + Math.max(2.5, v(3.5)) + "px;height:" + v(50) + "px;margin-left:" + v(3) +
      "px;vertical-align:middle;border-radius:2px;background:" + tinta;
    linha.appendChild(cursor); caixa.appendChild(linha);
    var x = document.createElement("div");
    x.style.cssText = "position:absolute;right:" + v(30) + "px;top:" + (caixaH - v(30)) / 2 + "px;opacity:0";
    x.innerHTML = '<svg width="' + v(30) + '" height="' + v(30) + '" viewBox="0 0 30 30"><path d="M7 7 L23 23 M23 7 L7 23" stroke="' + tinta +
      '" stroke-width="2.8" stroke-linecap="round" opacity=".5"/></svg>';
    caixa.appendChild(x); raiz.appendChild(caixa);
    var dedo = document.createElement("div"), dd = v(92);
    dedo.style.cssText = "position:absolute;left:" + (w * 0.66 - dd / 2) + "px;top:" + (painelY + borda + linhaH / 2 - dd / 2) + "px;width:" + dd +
      "px;height:" + dd + "px;border-radius:50%;background:" + tinta + ";box-shadow:0 0 0 2px " + tinta + ";opacity:0";
    raiz.appendChild(dedo);

    // a caixa desce do alto e assenta com um pulinho
    var alto = parseFloat(el.style.top) / 100 * 1920 + caixaH + 60;
    tl.fromTo(caixa, {y: -alto}, {y: 0, duration: T.desce, ease: "back.out(1.3)", immediateRender: false}, inicio);
    // as letras: cada uma no seu quadro (o cursor vai na frente, sozinho); o "x" com a primeira
    T.letras.forEach(function (t, j) { tl.set(spans[j], {display: "inline"}, t); });
    tl.fromTo(x, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, T.letras[0]);
    // o painel abre de cima pra baixo na 1ª sugestão e troca as linhas sem transição, como uma busca de verdade
    var a0 = T.estados[0][0];
    tl.fromTo(painel, {opacity: 0, clipPath: "inset(0px 0px " + painelH + "px 0px round " + v(RAIO_PAINEL) + "px)"},
      {opacity: 1, clipPath: "inset(-60px -60px -60px -60px round " + v(RAIO_PAINEL) + "px)", duration: 0.13, ease: "power3.out", immediateRender: false}, a0);
    // a troca é seca (um jogo some no mesmo instante em que o outro aparece; com fade, um quadro mostrava os dois misturados)
    jogos.forEach(function (j, k) {
      tl.set(j, {opacity: 1}, T.estados[k][0]);
      if (k) tl.set(jogos[k - 1], {opacity: 0}, T.estados[k][0]);
    });
    // a 1ª sugestão acende, o toque chega e aperta
    tl.fromTo(acesa, {opacity: 0}, {opacity: ACESA, duration: QD, ease: "none", immediateRender: false}, T.ult);
    tl.fromTo(dedo, {opacity: 0, scale: 1.6}, {opacity: DEDO, scale: 1, duration: 2 * QD, ease: "power2.out", immediateRender: false}, T.toque - 2 * QD);
    tl.to(dedo, {scale: 0.84, duration: 0.05, ease: "power2.out"}, T.toque);
    tl.to(acesa, {opacity: APERTADA, duration: QD, ease: "none"}, T.toque);
    tl.to(cursor, {opacity: 0, duration: QD, ease: "none"}, T.toque);
    tl.to(dedo, {scale: 1.2, opacity: 0, duration: 0.1, ease: "power2.out"}, T.toque + 2 * QD);
    // tudo sobe junto e sai (a caixa na frente, o painel um quadro depois), antes do fim do quadro
    var sai = painelY + painelH + parseFloat(el.style.top) / 100 * 1920 + 80;
    tl.to(caixa, {y: -sai, duration: T.dsobe, ease: "power2.in"}, T.sobe);
    tl.to(painel, {y: -sai, duration: T.dsobe, ease: "power2.in"}, T.sobe + QD);
  };
})();
