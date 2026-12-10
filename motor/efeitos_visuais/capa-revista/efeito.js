/* Capa de revista (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). Ela
   vira a capa de uma revista sem sair do vídeo dela: no corte uma moldura fina se desenha pelos cantos, o nome da revista
   cai letra por letra atrás da cabeça dela (a cabeça quebra o nome, como nas capas de verdade) e a linha da edição abre
   em cima. As chamadas da capa são a fala dela: cada uma entra numa faixa na hora em que ela fala a primeira palavra
   dela, na frente do corpo e sempre abaixo do queixo; o selo bate ao lado do rosto e o código de barras se imprime.
   Perto do corte tudo sai: as letras caem atrás dela, as faixas se recolhem e o selo some, 1 quadro antes do corte.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original") e ela recortada ("voce",
   por cima do nome e da moldura: ela fica na frente da capa); e p._palavras (as chamadas na hora da fala), p._cabeca (o
   topo da cabeça, medido no recorte: onde o nome fica) e p._rosto (o queixo e os lados do rosto: as chamadas e o selo
   nunca passam no rosto). A legenda de verdade some no quadro (catálogo -> "tapa_legenda"): as chamadas levam a fala.
   Sons: a capa chegando, o selo batendo e a capa saindo (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela
   duração do quadro, então a prévia e o vídeo batem).
   params: revista (o nome), texto (as chamadas), selo, fonte (o motor manda _familia e _peso), destaque (o nome, a
   moldura, o selo e a 1ª faixa de cada bloco; de fábrica o destaque do vídeo), tinta (as letras escuras), papel (as
   faixas e o código de barras), sons.
   As letras do nome são medidas quando ele entra, com a fonte já carregada; o resto tem tamanho fixo (faixas da altura
   da letra), sem medir pelo navegador. Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var MOLDURA = {esq: 62, dir: 1018, topo: 236, grossa: 4};
                                // px: a moldura fina da capa (as laterais, o topo e a grossura da linha)
  var MEDIDA = [91, 989];       // px: a largura do nome (a área segura dos lados, acima dos ícones do Instagram)
  var NOME = {max: 290, min: 120, quebra: 0.5, esconde: 0.62, espaco: -0.035};
                                // o nome da revista: o maior e o menor tamanho (px), quanto da altura da letra fica atrás
                                // da cabeça (de fábrica; até "esconde" se faltar lugar em cima) e o espaço entre as letras
  var EDICAO = {texto: "EDIÇÃO Nº 01 · ESPECIAL", letra: 26, vao: 24};
                                // a linha da edição em cima do nome: o texto, o tamanho da letra e px até o nome
  var FAIXA = {letra: 54, alt: 78, lado: 20, vao: 10, letras: 15, max: 6, menor: 0.7};
                                // as chamadas: px da letra, da faixa e da margem dentro dela, px entre as faixas, letras por
                                // linha, linhas no máximo e o quanto elas encolhem pra caber
  var DIREITA = 904;            // px: a borda direita das chamadas (a área segura, abaixo dos ícones do Instagram)
  var QUEIXO = 70;              // px: o vão entre o queixo dela (o mais baixo do quadro) e a 1ª chamada
  var BLOCOS = 26;              // px entre o bloco da esquerda e o da direita
  var FUNDO_CAPA = 0.86;        // fração da tela: as chamadas e o código nunca passam daqui
  var SELO = {lado: 184, giro: -12, vao: 28};
                                // px: o selo (redondo), o giro (graus) e o vão até o rosto e até a 1ª chamada
  var BARRAS = {larg: 150, alt: 64, letra: 15};   // px: o código de barras e o número embaixo dele
  var T0 = {regua: 0.5, letra: 0.05, cai: 0.36, edicao: 0.2, barras: 0.5, selo: 1.2, chamada: 0.4};
                                // s depois do começo do quadro: a moldura se desenhando, o passo entre as letras do nome e
                                // a queda de cada uma, a linha da edição, o código, o selo e a 1ª chamada (no mínimo)
  var ABRE = 0.3;               // s: uma faixa abrindo
  var ADIANTA = 0.05;           // s: cada chamada entra isso antes da palavra dela
  var INTERVALO = 0.14;         // s: o mínimo entre duas chamadas
  var SAI = 0.36;               // s antes do corte: tudo começa a sair (some 1 quadro antes do corte)
  var CURTO = 2.6;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  // os tempos fixos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.max(0.12, Math.min(1, duracao / CURTO)), fim = Math.max(3 * QD, duracao - QD);
    var sai = Math.max(2 * QD, fim - SAI * k);
    return {k: k, fim: fim, sai: sai, selo: Math.min(T0.selo * k, sai - 0.3 * k)};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["capa-revista"] = function (p, inicio, duracao) {
    var T = tempos(duracao), s = [[inicio, "capa.wav"], [inicio + T.sai, "sai.wav"]];
    if (String((p || {}).selo || "").trim()) s.splice(1, 0, [inicio + T.selo, "selo.wav"]);
    return s;
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function clara(c) {          // a cor é clara? (pra letra sair escura nela)
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2] > 0.35;
  }
  function sem(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9%$&]/g, ""); }

  // as chamadas em linhas de até FAIXA.letras letras; uma palavra de ligação nunca termina uma linha
  function linhas(p) {
    var lig = {}, L = [], cur = [], txt = String(p.texto || "").replace(/\s+/g, " ").trim();
    if (!txt) txt = (p._palavras || []).map(function (w) { return w[0]; }).join(" ");
    (p._ligacao || []).forEach(function (w) { lig[sem(w)] = 1; });
    txt.split(" ").filter(Boolean).forEach(function (w) {
      if (cur.length && cur.concat([w]).join(" ").length > FAIXA.letras) { L.push(cur); cur = []; }
      cur.push(w);
    });
    if (cur.length) L.push(cur);
    for (var i = 0; i < L.length - 1; i++)
      while (L[i].length > 1 && lig[sem(L[i][L[i].length - 1])] && (L[i][L[i].length - 1] + " " + L[i + 1].join(" ")).length <= FAIXA.letras + 4)
        L[i + 1].unshift(L[i].pop());
    return L.slice(0, FAIXA.max);
  }
  // os dois blocos: a esquerda leva a 1ª metade; o corte cai numa vírgula ou num ponto, quando tem um perto do meio
  function blocos(L) {
    if (L.length < 2) return [L, []];
    var meio = Math.ceil(L.length / 2), c = meio;
    [meio, meio - 1, meio + 1].some(function (m) {
      if (m >= 1 && m < L.length && /[,.;:!?]$/.test(L[m - 1][L[m - 1].length - 1])) { c = m; return true; }
      return false;
    });
    return [L.slice(0, c), L.slice(c)];
  }
  // a hora de cada chamada (s do quadro): a 1ª palavra dela na fala, em ordem; sem achar, no meio do caminho
  function horas(p, L, T) {
    var falas = p._palavras || [], k = 0, t = [], ini = T0.chamada * T.k, ult = Math.max(ini, T.sai - 0.3 * T.k);
    L.forEach(function (ln) {
      var achou = null;
      for (var j = k; j < Math.min(falas.length, k + 8); j++) if (sem(falas[j][0]) === sem(ln[0])) { achou = j; break; }
      if (achou !== null) { t.push(falas[achou][1] - ADIANTA); k = achou + ln.length; } else t.push(null);
    });
    for (var i = 0; i < t.length; i++) {
      if (t[i] === null) {
        var ant = i ? t[i - 1] : ini, prox = ult, d = t.length - i;
        for (var j = i + 1; j < t.length; j++) if (t[j] !== null) { prox = t[j]; d = j - i + 1; break; }
        t[i] = ant + (prox - ant) / (i ? d : d + 1);
      }
      t[i] = Math.max(t[i], ini, i ? t[i - 1] + INTERVALO * T.k : 0);
    }
    var fimL = t.length ? t[t.length - 1] : 0;
    if (fimL > ult) t = t.map(function (x) { return ini + (x - ini) * (ult - ini) / Math.max(1e-3, fimL - ini); });
    return t;
  }

window.EFEITOS["capa-revista"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig) return;
  var T = tempos(duracao), k = T.k, at = function (t) { return inicio + t; };
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  if (sala) sala.style.opacity = 0;
  orig.style.cssText = CHEIA + "object-fit:cover;";

  // as cores e a fonte
  var LG = p._legenda || {};
  var dest = hex(p.destaque, "#FFFFFF"), tinta = hex(p.tinta, "#141414"), papel = hex(p.papel, "#FFFFFF");
  // a letra dentro de uma cor clara é a tinta (preta, se ela escolheu uma tinta clara: nunca some); na escura, branca
  var escura = clara(tinta) ? "#141414" : tinta;
  var sobreDest = clara(dest) ? escura : "#FFFFFF", sobrePapel = clara(papel) ? escura : "#FFFFFF";
  var famN = p._familia || LG.familia || "sans-serif", fam = '"' + famN + '", sans-serif', peso = p._peso || LG.peso || 800;
  var nome = String(p.revista || "").replace(/\s+/g, " ").trim().toUpperCase() || "EM FOCO";
  var selo = String(p.selo || "").replace(/\s+/g, " ").trim().toUpperCase();
  if (doc.fonts && doc.fonts.load) doc.fonts.load(peso + " 100px " + fam).catch(function () {});

  // o rosto ao longo do quadro: o queixo mais baixo e os lados mais abertos
  var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  var queixo = rs.length ? Math.max.apply(null, rs.map(function (x) { return (x[2] + x[4]) * H; })) : 0.45 * H;
  var rEsq = rs.length ? Math.min.apply(null, rs.map(function (x) { return (x[1] - x[3]) * W; })) : 0.3 * W;
  var rDir = rs.length ? Math.max.apply(null, rs.map(function (x) { return (x[1] + x[3]) * W; })) : 0.7 * W;
  var cab = (p._cabeca > 0 ? p._cabeca : rs.length ? Math.min.apply(null, rs.map(function (x) { return x[2] - x[4]; })) : 0.3) * H;

  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
  function no(pai, tag, a) { var e = doc.createElementNS(NS, tag); for (var n in a) e.setAttribute(n, a[n]); pai.appendChild(e); return e; }

  // ---- o lugar de cada coisa na frente (sem medir pelo navegador: faixas de altura fixa, abaixo do queixo)
  var L = linhas(p), B = blocos(L), esc = 1, passo, alto, selo0 = null;
  var y0 = queixo + QUEIXO, temBarras = true;
  // o selo: ao lado do rosto, à direita (ou à esquerda), logo acima da 1ª chamada; sem lugar, entra no começo das chamadas
  var lado = SELO.lado, seloX = null, seloY = y0 - lado - SELO.vao * 0.6;
  if (selo) {
    if (MEDIDA[1] - lado >= rDir + SELO.vao) seloX = MEDIDA[1] - lado;
    else if (MEDIDA[0] + lado <= rEsq - SELO.vao) seloX = MEDIDA[0];
    else { seloX = DIREITA - lado; seloY = y0; y0 += lado + SELO.vao; }
    seloY = Math.max(MOLDURA.topo + SELO.vao, seloY);
  }
  function altura(e, barras) {
    passo = (FAIXA.alt + FAIXA.vao) * e;
    var a = B[0].length * passo + (B[1].length ? BLOCOS * e + B[1].length * passo : 0);
    if (barras) a = Math.max(a, B[0].length * passo + BLOCOS * e + (BARRAS.alt + 34) * e);
    return a;
  }
  alto = altura(1, true);
  if (y0 + alto > FUNDO_CAPA * H) { esc = Math.max(FAIXA.menor, (FUNDO_CAPA * H - y0) / altura(1, false)); alto = altura(esc, true); }
  if (y0 + alto > FUNDO_CAPA * H) { temBarras = false; alto = altura(esc, false); }
  var yB = y0 + B[0].length * passo + BLOCOS * esc;          // o topo do bloco da direita (e do código, à esquerda)
  var fundoCapa = Math.min(FUNDO_CAPA * H, Math.max(0.62 * H, y0 + alto + 44));

  // ---- a pilha: o vídeo dela, a moldura e o nome, ela por cima, e na frente as chamadas, o selo e o código
  var atras = div(el, CHEIA + "pointer-events:none");
  var reguas = [
    {css: "left:" + MOLDURA.esq + "px;top:" + MOLDURA.topo + "px;width:" + (MOLDURA.dir - MOLDURA.esq) + "px;height:" + MOLDURA.grossa + "px;transform-origin:0 50%", eixo: "scaleX"},
    {css: "left:" + MOLDURA.esq + "px;top:" + MOLDURA.topo + "px;width:" + MOLDURA.grossa + "px;height:" + (fundoCapa - MOLDURA.topo) + "px;transform-origin:50% 0", eixo: "scaleY"},
    {css: "left:" + MOLDURA.esq + "px;top:" + (fundoCapa - MOLDURA.grossa) + "px;width:" + (MOLDURA.dir - MOLDURA.esq) + "px;height:" + MOLDURA.grossa + "px;transform-origin:100% 50%", eixo: "scaleX"},
    {css: "left:" + (MOLDURA.dir - MOLDURA.grossa) + "px;top:" + MOLDURA.topo + "px;width:" + MOLDURA.grossa + "px;height:" + (fundoCapa - MOLDURA.topo) + "px;transform-origin:50% 100%", eixo: "scaleY"}
  ].map(function (r) { r.el = div(atras, "position:absolute;background:" + dest + ";opacity:0;" + r.css); return r; });

  var svg = no(atras, "svg", {viewBox: "0 0 " + W + " " + H, width: W, height: H});
  svg.style.cssText = CHEIA + "overflow:visible";
  var tx = {"font-family": fam.replace(/"/g, "'"), "font-weight": Math.max(700, peso)};
  var ed = div(atras, "position:absolute;left:0;top:0;width:" + W + "px;height:" + EDICAO.letra + "px;text-align:center;white-space:nowrap;font-family:" +
                     fam + ";font-weight:600;font-size:" + EDICAO.letra + "px;line-height:" + EDICAO.letra + "px;letter-spacing:.22em;color:" + tinta +
                     ";opacity:0;clip-path:inset(0% 100% 0% 0%)");
  ed.textContent = EDICAO.texto;
  var letras = [];
  Array.from(nome).forEach(function (c, i) {
    if (c === " ") return;
    var g = no(svg, "g", {}), t = no(g, "text", Object.assign({}, tx, {fill: dest, x: 0, y: 0, "font-size": 100}));
    t.textContent = c; g.style.opacity = 0;
    letras.push({c: c, i: i, g: g, t: t});
  });
  if (voce) { voce.style.cssText = CHEIA + "object-fit:cover;"; el.appendChild(voce); }
  var frente = div(el, CHEIA + "pointer-events:none");

  // as medidas do nome, quando ele entra (a fonte já carregou): o tamanho que cabe na medida, a linha de base atrás da
  // cabeça (só a parte de baixo das letras do meio fica escondida) e a linha da edição logo acima
  var cv = doc.createElement("canvas"), cx = cv.getContext("2d"), M = null;
  function larg(t, f) { cx.font = Math.max(700, peso) + " " + f + "px " + fam; return cx.measureText(t).width + NOME.espaco * f * Array.from(t).length; }
  function m() {
    var ok = !doc.fonts || !doc.fonts.check || doc.fonts.check(Math.max(700, peso) + " 100px " + fam);
    if (M && M.ok) return M;
    cx.font = Math.max(700, peso) + " 100px " + fam;
    var cap = (cx.measureText("H").actualBoundingBoxAscent || 72) / 100;
    var f = Math.max(NOME.min, Math.min(NOME.max, (MEDIDA[1] - MEDIDA[0]) / Math.max(1, larg(nome, 100)) * 100));
    var minTopo = MOLDURA.topo + EDICAO.vao + EDICAO.letra + EDICAO.vao;      // o topo das letras nunca sobe da linha da edição
    var lim = (cab - minTopo) / (cap * (1 - NOME.esconde));                    // o maior tamanho com no máximo "esconde" atrás
    if (lim > 0 && f > lim) f = Math.max(NOME.min, lim);
    var base = Math.max(cab + NOME.quebra * cap * f, minTopo + cap * f), x0 = W / 2 - larg(nome, f) / 2;
    M = {ok: ok, f: f, base: base, topo: base - cap * f, xs: letras.map(function (l) { return x0 + larg(nome.slice(0, l.i), f); })};
    return M;
  }

  // ---- as chamadas: uma faixa por linha (a 1ª de cada bloco no destaque), a da esquerda e a da direita
  var hF = FAIXA.alt * esc, fF = FAIXA.letra * esc, lF = FAIXA.lado * esc;
  var faixas = [];
  B.forEach(function (bl, b) {
    bl.forEach(function (ws, j) {
      var y = (b ? yB : y0) + j * passo;
      var linha = div(frente, "position:absolute;left:" + MEDIDA[0] + "px;top:" + y.toFixed(1) + "px;width:" + (DIREITA - MEDIDA[0]) + "px;height:" + hF +
                              "px;text-align:" + (b ? "right" : "left"));
      var cheia = j === 0, txt = ws.join(" ");
      var fs = Math.min(fF, (DIREITA - MEDIDA[0] - 2 * lF) / (0.62 * txt.length));   // palavra enorme: a letra diminui pra caber
      var fx = div(linha, "display:inline-block;height:" + hF + "px;padding:0 " + lF + "px;white-space:nowrap;font-family:" + fam + ";font-weight:" +
                          Math.max(700, peso) + ";font-size:" + fs.toFixed(1) + "px;line-height:" + hF + "px;letter-spacing:-.02em;background:" +
                          (cheia ? dest : papel) + ";color:" + (cheia ? sobreDest : sobrePapel) + ";box-shadow:0 6px 16px rgba(0,0,0,.16);clip-path:" +
                          (b ? "inset(0% 0% 0% 100%)" : "inset(0% 100% 0% 0%)"));
      fx.textContent = txt;
      faixas.push({el: fx, dir: b === 1});
    });
  });

  // o selo e o código de barras
  var sl = null;
  if (selo && seloX !== null) {
    sl = div(frente, "position:absolute;left:" + seloX + "px;top:" + seloY.toFixed(1) + "px;width:" + lado + "px;height:" + lado +
                     "px;border-radius:50%;background:" + dest + ";box-shadow:0 8px 22px rgba(0,0,0,.22);opacity:0;transform-origin:50% 50%");
    div(sl, "position:absolute;inset:9px;border-radius:50%;box-shadow:inset 0 0 0 2px " + sobreDest + ";opacity:.55");
    var ps = selo.split(" "), ls = ps.length > 1 ? [ps.slice(0, Math.ceil(ps.length / 2)).join(" "), ps.slice(Math.ceil(ps.length / 2)).join(" ")] : [selo];
    var maior = Math.max.apply(null, ls.map(function (s) { return s.length; }));
    var fs = Math.min(54, (lado - 44) / (0.64 * maior), (lado - 50) / (1.0 * ls.length));
    var st = div(sl, "position:absolute;left:0;top:0;width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;" +
                     "font-family:" + fam + ";font-weight:" + Math.max(800, peso) + ";font-size:" + fs.toFixed(1) + "px;line-height:.98;letter-spacing:-.02em;" +
                     "text-align:center;color:" + sobreDest + ";transform:rotate(" + SELO.giro + "deg)");
    ls.forEach(function (s) { div(st, "white-space:nowrap").textContent = s; });
  }
  var bc = null;
  if (temBarras) {
    bc = div(frente, "position:absolute;left:" + MEDIDA[0] + "px;top:" + yB.toFixed(1) + "px;width:" + BARRAS.larg * esc + "px;padding:" + 10 * esc + "px " +
                     11 * esc + "px " + 7 * esc + "px;box-sizing:border-box;background:" + papel + ";box-shadow:0 6px 16px rgba(0,0,0,.16);clip-path:inset(0% 100% 0% 0%)");
    var bs = div(bc, "display:flex;align-items:stretch;height:" + BARRAS.alt * esc + "px;overflow:hidden");
    for (var i = 0, w = 0, lim = (BARRAS.larg - 22) * esc; w < lim; i++) {        // as barras: uma conta fixa (sai igual toda vez)
      var bw = (i < 2 || w > lim - 8) ? 2 : 1 + ((i * 7 + 3) % 4), vz = 1 + ((i * 5 + 1) % 3);
      div(bs, "flex:none;width:" + bw + "px;margin-right:" + vz + "px;background:" + sobrePapel);
      w += bw + vz;
    }
    var bn = div(bc, "display:flex;justify-content:space-between;margin-top:" + 5 * esc + "px;font-family:" + fam + ";font-weight:600;font-size:" +
                     BARRAS.letra * esc + "px;line-height:1;letter-spacing:.06em;color:" + sobrePapel + ";white-space:nowrap");
    div(bn, "").textContent = "Nº 01"; div(bn, "").textContent = "ESPECIAL";
  }

  // ---- a chegada: a moldura dos dois cantos, o nome letra por letra (cada uma cai e assenta), a linha da edição, o
  // código, as chamadas na hora da fala e o selo
  var ZERO = "matrix(1 0 0 1 0 0)";
  reguas.forEach(function (r) {
    var de = {opacity: 0}, para = {opacity: 1, duration: QD, ease: "none", immediateRender: false};
    tl.fromTo(r.el, de, para, at(0));
    var a = {}, b = {duration: T0.regua * k, ease: "expo.out", immediateRender: false};
    a[r.eixo] = 0; b[r.eixo] = 1;
    tl.fromTo(r.el, a, b, at(0));
  });
  letras.forEach(function (l, n) {
    var t = Math.max(QD, QD + T0.letra * k * n);
    tl.set(l.t, {attr: {x: function () { return m().xs[n].toFixed(2); }, y: function () { return m().base.toFixed(2); },
                        "font-size": function () { return m().f.toFixed(2); }}}, at(QD));
    tl.fromTo(l.g, {opacity: 0}, {opacity: 1, duration: Math.max(QD, 0.1 * k), ease: "none", immediateRender: false}, at(t));
    tl.fromTo(l.g, {attr: {transform: function () { return "matrix(1 0 0 1 0 " + (-0.7 * m().f).toFixed(2) + ")"; }}},
      {attr: {transform: ZERO}, duration: T0.cai * k, ease: "back.out(1.6)", immediateRender: false}, at(t));
  });
  tl.set(ed, {y: function () { return m().topo - EDICAO.vao - EDICAO.letra; }}, at(QD));
  tl.fromTo(ed, {opacity: 0, clipPath: "inset(0% 100% 0% 0%)"}, {opacity: 1, clipPath: "inset(0% 0% 0% 0%)", duration: 0.4 * k, ease: "power3.out",
            immediateRender: false}, at(T0.edicao * k));
  if (bc) tl.fromTo(bc, {clipPath: "inset(0% 100% 0% 0%)"}, {clipPath: "inset(0% 0% 0% 0%)", duration: 0.24 * k, ease: "power2.out", immediateRender: false},
                    at(Math.min(T0.barras * k, T.sai - 0.3 * k)));
  var H0 = horas(p, L, T);
  faixas.forEach(function (fx, n) {
    var fecha = fx.dir ? "inset(0% 0% 0% 100%)" : "inset(0% 100% 0% 0%)";
    tl.fromTo(fx.el, {clipPath: fecha, x: fx.dir ? 26 : -26}, {clipPath: "inset(0% 0% 0% 0%)", x: 0, duration: ABRE * k, ease: "power3.out",
              immediateRender: false}, at(H0[n]));
  });
  if (sl) {
    tl.fromTo(sl, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(T.selo));
    tl.fromTo(sl, {scale: 1.7, rotation: 24}, {scale: 1, rotation: 0, duration: 0.26 * k, ease: "back.out(1.7)", immediateRender: false}, at(T.selo));
  }

  // ---- a saída: as letras caem atrás dela, uma a uma na ordem, as faixas se recolhem pro lado de onde
  // vieram, o selo encolhe, a moldura se recolhe; tudo termina 1 quadro antes do corte
  var d = Math.min(0.16, (T.fim - T.sai) * 0.6), gap = letras.length > 1 ? (T.fim - T.sai - d) / (letras.length - 1) : 0;
  letras.forEach(function (l, n) {
    tl.fromTo(l.g, {opacity: 1, attr: {transform: ZERO}}, {opacity: 0, attr: {transform: function () { return "matrix(1 0 0 1 0 " + (0.45 * m().f).toFixed(2) + ")"; }},
              duration: d, ease: "power2.in", immediateRender: false}, at(T.sai + gap * n));
  });
  faixas.forEach(function (fx, n) {
    var fecha = fx.dir ? "inset(0% 0% 0% 100%)" : "inset(0% 100% 0% 0%)";
    tl.fromTo(fx.el, {clipPath: "inset(0% 0% 0% 0%)"}, {clipPath: fecha, duration: d, ease: "power2.in", immediateRender: false},
              at(T.sai + Math.min(0.02 * n, T.fim - T.sai - d)));
  });
  reguas.forEach(function (r) {
    var a = {}, b = {duration: d, ease: "power2.in", immediateRender: false};
    a[r.eixo] = 1; b[r.eixo] = 0;
    tl.fromTo(r.el, a, b, at(T.sai));
  });
  tl.fromTo(ed, {clipPath: "inset(0% 0% 0% 0%)"}, {clipPath: "inset(0% 0% 0% 100%)", duration: d, ease: "power2.in", immediateRender: false}, at(T.sai));
  if (bc) tl.fromTo(bc, {clipPath: "inset(0% 0% 0% 0%)"}, {clipPath: "inset(0% 0% 0% 100%)", duration: d, ease: "power2.in", immediateRender: false}, at(T.sai));
  if (sl) tl.fromTo(sl, {opacity: 1, scale: 1}, {opacity: 0, scale: 0.6, duration: d, ease: "power2.in", immediateRender: false}, at(T.sai));
};
})();
