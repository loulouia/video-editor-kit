/* Parede de posts (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). Um
   calendário de quadradinhos aparece na parede atrás dela, um quadradinho por dia (o mais antigo embaixo, o mais novo em
   cima, como um feed; uma linha por mês): a grade vazia sobe pela parede, os dias caem em ordem, cada vez mais rápido,
   cada um com um piscar cheio de 1 quadro, enquanto o contador rola os algarismos até o número dela e o dia anda até o
   último. O último quadradinho estoura com um anel, e o contador chega na cor dos quadradinhos. A sombra dela cai
   na parede; perto do corte a grade sobe e some, e o vídeo dela volta um quadro antes do corte. Ela fica na frente o
   tempo todo (nada cobre o rosto).
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), a sala sem ela ("sala"), ela recortada ("voce") e
   o próprio vídeo dela ("original", no começo e no fim: sem emenda); e p._rosto (o centro do rosto: a luz da parede) e
   p._contorno (o contorno de cima dela: o "DIA" nunca fica atrás da cabeça). Os dias com post são um desenho fixo (sem
   sorteio: sai igual toda vez), um pouco mais cheios no fim; só o número do contador e os dias são dela. Sons: sopro (a
   grade subindo), tique (cada vez mais juntos) e chega (o último quadradinho), nesta pasta; o motor põe no vídeo
   pelo EFEITOS_SONS, só pela duração do quadro, então a prévia e o vídeo batem.
   params: texto (o número do contador), dias (quantos quadradinhos), rotulo (a palavra do contador), fonte (o motor manda
   _familia e _peso), cor (as letras e a grade vazia), destaque (os quadradinhos), sons.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var COLUNAS = 30;             // quadradinhos por linha (um mês por linha)
  var PASSO = 32;               // px: de um quadradinho ao próximo (diminui sozinho quando são muitas linhas)
  var QUADRADO = 27 / 32;       // o quadradinho em fração do passo (o resto é o vão)
  var TOPO = 290;               // px: a linha de cima da grade (a mais nova), logo abaixo do contador
  var BAIXO = 1250;             // px: a grade nunca desce disso (a legenda fica embaixo)
  var DIAS = [7, 999, 365];     // quadradinhos: o mínimo, o máximo e o de fábrica
  var NIVEIS = [0.1, 0.3, 0.55, 0.8, 1];    // a força da cor dos quadradinhos em cada dia: sem post, 1, 2, 3 ou 4, 5 ou mais posts
  var CRESCE = 0.6;             // quanto os dias vão ficando mais cheios do começo pro fim (0 = igual o tempo todo)
  var ACELERA = 1.65;           // a grade enche cada vez mais rápido (1 = sempre no mesmo ritmo)
  var LUZ = [700, 0.78];        // px no passo 32 e brilho: longe da cabeça dela os quadradinhos ficam assim (a luz da sala)
  var SOMBRA = [60, 30, 26, 0.3];   // a sombra dela na parede: deslocamento x e y (px), desfoque (px), força
  var LETRA = {numero: 66, dia: 34, rotulo: 22};   // px no passo 32: o contador, o dia e as palavras pequenas
  var CASA = 0.62, PONTO = 0.3; // em: a largura de cada algarismo e do ponto do milhar
  var POP = 3.6;                // o último quadradinho entra desse tamanho e assenta
  var ANEL = 2.8;               // o anel do último quadradinho abre até esse tamanho e some
  var GRADE = 0.07;             // s: a grade vazia começa a subir pela parede
  var DESENHO = 0.2;            // s: a grade subindo
  var ENCHE = 0.12;             // s depois da grade: os dias começam a cair
  var SEGURA = 0.45;            // s: a grade cheia parada depois do último quadradinho
  var LIMPA = 0.14;             // s: a grade sobe e some antes do corte
  var TIQUES = 12;              // o enchimento em tantas partes: um tique em cada divisa (11, cada vez mais juntos)
  var REF = 2.7;                // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, H = 1920, QD = 1 / 30;

  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.min(1, duracao / REF), fim = duracao - QD, volta = fim - QD, sai = volta - LIMPA * k;
    var snap = sai - SEGURA * k, grade = GRADE * k, enche = grade + ENCHE * k;
    return {k: k, volta: volta, sai: sai, snap: snap, grade: grade, enche: enche};
  }
  function quando(T, x) { return Math.round((T.enche + (T.snap - T.enche) * Math.pow(x, 1 / ACELERA)) / QD) * QD; }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["parede-posts"] = function (p, inicio, duracao) {
    var T = tempos(duracao), s = [[inicio + T.grade, "sopro.wav"]];
    for (var j = 1; j < TIQUES; j++) s.push([inicio + quando(T, j / TIQUES), "tique.wav"]);
    return s.concat([[inicio + T.snap, "chega.wav"]]);
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function rnd(i) { var x = Math.sin(i * 12.9898 + 7.3) * 43758.5453; return x - Math.floor(x); }   // fixo: sai igual toda vez
  function meio(a) { a = a.slice().sort(function (x, y) { return x - y; }); return a[Math.floor(a.length / 2)]; }
  function milhar(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
  function zeros(n, L) { var s = String(n); while (s.length < L) s = "0" + s; return s; }

window.EFEITOS["parede-posts"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, sala = el.querySelector(".sala"), voce = el.querySelector(".voce"), orig = el.querySelector(".original");
  if (!sala || !voce) return;
  var T = tempos(duracao), at = function (t) { return inicio + t; }, k = T.k;
  var cor = hex(p.cor, "#141414"), dest = hex(p.destaque, "#141414");
  var fam = p._familia ? "'" + p._familia + "', sans-serif" : "sans-serif", peso = Math.min(700, p._peso || 700);
  var N = parseInt(String(p.dias || "").replace(/\D/g, ""), 10) || DIAS[2];
  N = Math.max(DIAS[0], Math.min(DIAS[1], N));
  var total = parseInt(String(p.texto || "").replace(/\D/g, "").slice(0, 7), 10);
  if (!(total >= 0)) total = N;
  var rot = String(p.rotulo || "").trim().toLocaleUpperCase("pt-BR");
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  function div(pai, css, txt) { var d = doc.createElement("div"); d.style.cssText = css; if (txt != null) d.textContent = txt; pai.appendChild(d); return d; }

  // a grade: 30 colunas no meio, o passo pelo número de linhas que cabe acima da legenda
  var linhas = Math.ceil(N / COLUNAS);
  var passo = Math.max(12, Math.min(PASSO, Math.floor((BAIXO - TOPO - 34) / (linhas + 1))));
  var s = passo / 32, sq = Math.round(passo * QUADRADO);
  var x0 = Math.round((W - (COLUNAS * passo - (passo - sq))) / 2), dir = x0 + COLUNAS * passo - (passo - sq);
  var novo = (N - 1) % COLUNAS;                       // a coluna do dia mais novo, na linha de cima
  var numTxt = milhar(total), L = String(N).length;
  var fsN = LETRA.numero * s, fsD = LETRA.dia * s, fsR = LETRA.rotulo * s;
  var diaW = 3 * fsR * 0.75 + 10 * s + L * CASA * fsD;
  var postW = numTxt.length * CASA * fsN + rot.length * fsR * 0.75 + 12 * s;
  // o "DIA" vai na linha de cima, logo depois do dia mais novo; sem espaço ali (o contador em cima) ou com a cabeça dela
  // passando por ali, a grade desce uma linha e o "DIA" vai pro canto da esquerda
  var CH = (p._contorno || []).filter(function (c) { return c && c[1] && c[1].length; });
  function escondido(x, y, w, h) {
    if (!CH.length) return false;
    var NB = CH[0][1].length, FX = W / NB;
    for (var i = 0; i < CH.length; i++)
      for (var j = Math.max(0, Math.floor(x / FX)); j <= Math.min(NB - 1, Math.floor((x + w) / FX)); j++)
        if (CH[i][1][j] < 0.999 && CH[i][1][j] * H < y + h + 8) return true;
    return false;
  }
  var diaX = x0 + (novo + 1) * passo + 10 * s;
  var junto = diaX + diaW + 24 * s < dir - postW && !escondido(diaX, TOPO - 11 * s, diaW, 44 * s);
  var gy = junto ? TOPO : TOPO + passo;
  var diaXY = junto ? [diaX, gy - 11 * s] : [x0, TOPO - 11 * s];
  var fundo = gy + linhas * passo - (passo - sq);
  var CLIP = [Math.round(TOPO - 76 * s), Math.round(fundo + 16 * s)];   // a grade sobe e some entre essas duas linhas (px)

  // a luz da parede: o meio do rosto dela no quadro
  var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0; });
  var hx = rs.length ? meio(rs.map(function (x) { return x[1]; })) * W : W / 2;
  var hy = rs.length ? meio(rs.map(function (x) { return x[2]; })) * H : 0.34 * H;

  // a pilha: a sala, a parede (grade e letras), ela por cima com a sombra; o vídeo dela no começo e no fim
  sala.style.cssText = CHEIA + "object-fit:cover;";
  el.appendChild(sala);
  var parede = div(el, CHEIA + "clip-path:inset(" + CLIP[1] + "px 0px 0px 0px)");
  voce.style.cssText = CHEIA + "object-fit:cover;";
  el.appendChild(voce);
  if (orig) { orig.style.cssText = CHEIA + "object-fit:cover;"; el.appendChild(orig); }

  var mask = "radial-gradient(circle " + Math.round(LUZ[0] * s) + "px at " + hx.toFixed(0) + "px " + hy.toFixed(0) + "px, #000 0%, rgba(0,0,0," + LUZ[1] + ") 100%)";
  var grade = div(parede, CHEIA + "-webkit-mask-image:" + mask + ";mask-image:" + mask);
  // a grade vazia (o contorno de todos os dias), por baixo dos quadradinhos
  var d = "", cells = [], i;
  for (i = 0; i < N; i++) {
    var c = {x: x0 + (i % COLUNAS) * passo, y: gy + (linhas - 1 - Math.floor(i / COLUNAS)) * passo};
    d += "M" + (c.x + 0.5) + " " + (c.y + 0.5) + "h" + (sq - 1) + "v" + (sq - 1) + "h-" + (sq - 1) + "z";
    cells.push(c);
  }
  grade.innerHTML = '<svg width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + " " + H + '" style="position:absolute;left:0;top:0">' +
                    '<path d="' + d + '" fill="none" stroke="' + cor + '" stroke-opacity="0.22" stroke-width="1"/></svg>';

  // os dias: quantos posts (um desenho fixo, mais cheio no fim) e quando cada um cai (cada vez mais rápido)
  var soma = 0, grupos = {}, ordem = [];
  for (i = 0; i < N - 1; i++) {
    var x = N > 1 ? i / (N - 1) : 1, c2 = cells[i];
    var n = (rnd(i) < 0.62 + 0.3 * CRESCE * x ? 1 : 0) + (rnd(i + 999) < 0.1 + 0.25 * CRESCE * x ? 1 : 0) +
            (rnd(i + 77) < 0.02 + 0.08 * CRESCE * x ? 3 : 0);
    c2.n = n; c2.nv = n === 0 ? 0 : n === 1 ? 1 : n === 2 ? 2 : n < 5 ? 3 : 4;
    c2.t = Math.min(T.snap - QD, quando(T, x));
    c2.el = div(grade, "position:absolute;left:" + c2.x + "px;top:" + c2.y + "px;width:" + sq + "px;height:" + sq + "px;background:" +
                       dest + ";opacity:0");
    soma += n;
    var g = Math.round(c2.t / QD);
    if (!grupos[g]) { grupos[g] = []; ordem.push(g); }
    grupos[g].push(c2);
  }
  // o último dia: estoura com um anel
  var cu = cells[N - 1];
  var ult = div(grade, "position:absolute;left:" + cu.x + "px;top:" + cu.y + "px;width:" + sq + "px;height:" + sq + "px;background:" + dest +
                       ";opacity:0;transform-origin:50% 50%");
  var anel = div(parede, "position:absolute;left:" + cu.x + "px;top:" + cu.y + "px;width:" + sq + "px;height:" + sq + "px;box-sizing:border-box;border:" +
                         Math.max(2, 3 * s).toFixed(1) + "px solid " + dest + ";opacity:0;transform-origin:50% 50%");

  // os contadores: algarismos que rolam (cada casa é uma coluna de 0 a 9) e, por cima, o número final na cor dos quadradinhos
  function placar(pai, txt, fim, fs, lh, rola, pinta) {    // txt: o começo; fim: o número final (o mesmo tamanho)
    var box = div(pai, "position:relative;display:flex;height:" + lh.toFixed(1) + "px"), casas = [];
    var fixo = div(box, "position:absolute;left:0;top:0;display:flex;height:" + lh.toFixed(1) + "px;opacity:0;transform-origin:100% 100%");
    var F = Array.from(fim);
    Array.from(txt).forEach(function (ch, ix) {
      var w = (ch === "." ? PONTO : CASA) * fs, css = "position:relative;width:" + w.toFixed(1) + "px;height:" + lh.toFixed(1) +
          "px;overflow:hidden;text-align:center;font-family:" + fam + ";font-weight:" + peso + ";font-size:" + fs.toFixed(1) + "px;line-height:" + lh.toFixed(1) + "px;";
      var casa = div(box, css + "color:" + cor);
      div(fixo, css + "color:" + pinta, F[ix]);
      if (ch === "." || !rola) { casa.textContent = ch; casas.push({ponto: true, el: casa}); return; }
      var col = div(casa, "position:absolute;left:0;top:0;width:100%");
      for (var q = 0; q < 10; q++) div(col, "height:" + lh.toFixed(1) + "px", String(q));
      casas.push({el: casa, col: col, v: 0});
    });
    return {box: box, fixo: fixo, casas: casas};
  }
  var rotulo = "font-family:" + fam + ";font-weight:500;font-size:" + fsR.toFixed(1) + "px;line-height:1;letter-spacing:0.14em;color:" + cor + ";white-space:nowrap;";
  var lhN = 80 * s, lhD = 44 * s;
  var post = div(parede, "position:absolute;right:" + (W - dir) + "px;top:" + (TOPO - 56 * s).toFixed(1) + "px;display:flex;align-items:flex-end");
  var PN = placar(post, numTxt, numTxt, fsN, lhN, true, dest);
  if (rot) div(post, rotulo + "margin-left:" + (12 * s).toFixed(1) + "px;margin-bottom:" + (lhN / 2 - 0.36 * fsN).toFixed(1) + "px", rot);
  var dia = div(parede, "position:absolute;left:" + diaXY[0].toFixed(1) + "px;top:" + diaXY[1].toFixed(1) + "px;display:flex;align-items:flex-end");
  div(dia, rotulo + "margin-right:" + (10 * s).toFixed(1) + "px;margin-bottom:" + (lhD / 2 - 0.36 * fsD).toFixed(1) + "px", "DIA");
  var PD = placar(dia, zeros(1, L), String(N), fsD, lhD, true, dest);
  // começam no 0 (o contador, só a casa das unidades à mostra) e no dia 1. Cada casa (e cada ponto) do contador aparece
  // quando o número chega no tamanho dela: pos = quantos algarismos o número precisa ter
  var cnt = 0;
  for (var j = PN.casas.length - 1; j >= 0; j--) {
    var cc = PN.casas[j];
    if (!cc.ponto) cnt++;
    cc.pos = cc.ponto ? cnt + 1 : cnt;
    if (cc.pos > 1) cc.el.style.opacity = 0;
  }
  PD.casas[PD.casas.length - 1].col.style.transform = "translateY(" + (-lhD).toFixed(1) + "px)";
  PD.casas[PD.casas.length - 1].v = 1;

  function rola(P, txt, lh, t) {       // cada casa vai pro algarismo novo (rolando 1 quadro)
    var ds = Array.from(txt).filter(function (ch) { return ch !== "."; }).map(Number), cs = P.filter(function (c) { return !c.ponto; });
    while (ds.length < cs.length) ds.unshift(0);
    cs.forEach(function (c, j) {
      if (ds[j] === c.v) return;
      tl.fromTo(c.col, {y: -c.v * lh}, {y: -ds[j] * lh, duration: 0.8 * QD, ease: "power2.out", immediateRender: false}, at(t));
      c.v = ds[j];
    });
  }
  var visto = 1;                       // quantas casas do contador já aparecem (sem zero na frente)
  function mostra(n, t) {
    var precisa = String(n).length;
    var alvo = PN.casas.filter(function (c) { return c.pos > visto && c.pos <= precisa; }).map(function (c) { return c.el; });
    if (alvo.length) tl.fromTo(alvo, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(t));
    visto = Math.max(visto, precisa);
  }

  // ---- o movimento. O vídeo dela sai quando a grade começa a subir (atrás dela: nada muda na tela)
  if (orig) tl.fromTo(orig, {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, at(Math.max(0, T.grade - QD)));
  tl.fromTo(parede, {clipPath: "inset(" + CLIP[1] + "px 0px 0px 0px)"}, {clipPath: "inset(" + CLIP[0] + "px 0px 0px 0px)", duration: DESENHO * k + QD,
            ease: "power2.out", immediateRender: false}, at(T.grade));
  function sombra(o) {
    return "drop-shadow(" + (SOMBRA[0] * s).toFixed(1) + "px " + (SOMBRA[1] * s).toFixed(1) + "px " + SOMBRA[2] + "px rgba(0,0,0," + (SOMBRA[3] * o).toFixed(3) + "))";
  }
  tl.fromTo(voce, {filter: sombra(0)}, {filter: sombra(1), duration: T.snap - T.enche, ease: "power1.inOut", immediateRender: false}, at(T.enche));

  // os dias caem: no quadro em que cai, o quadradinho pisca cheio; no seguinte, assenta na força dele
  ordem.sort(function (a, b) { return a - b; });
  var feitos = 0, posts = 0;
  ordem.forEach(function (g) {
    var gr = grupos[g], t = g * QD;
    tl.set(gr.map(function (c) { return c.el; }), {opacity: 1}, at(t));
    var por = {};
    gr.forEach(function (c) { (por[c.nv] = por[c.nv] || []).push(c.el); posts += c.n; });
    for (var nv in por) tl.set(por[nv], {opacity: NIVEIS[nv]}, at(t + QD));
    feitos += gr.length;
    var v = soma ? Math.round(total * posts / soma) : Math.round(total * feitos / N);
    v = Math.min(total, v);
    mostra(v, t);
    rola(PN.casas, String(v), lhN, t);
    rola(PD.casas, zeros(Math.max(1, Math.min(N - 1, feitos)), L), lhD, t);
  });

  // o último dia: estoura com o anel; o contador e o dia chegam na cor dos quadradinhos, com um pulinho
  tl.fromTo(ult, {opacity: 1, scale: POP}, {opacity: 1, scale: 1, duration: 0.2 * k + QD, ease: "back.out(1.7)", immediateRender: false}, at(T.snap));
  tl.fromTo(anel, {opacity: 1, scale: 1}, {opacity: 0, scale: ANEL, duration: 0.35 * k + QD, ease: "power2.out", immediateRender: false}, at(T.snap + 2 * QD));
  [[PN, 1.14], [PD, 1.08]].forEach(function (a) {
    tl.set(a[0].casas.map(function (c) { return c.el; }), {opacity: 0}, at(T.snap));
    tl.fromTo(a[0].fixo, {opacity: 1, scale: a[1]}, {opacity: 1, scale: 1, duration: 0.2 * k + QD, ease: "back.out(1.8)", immediateRender: false}, at(T.snap));
  });

  // sai: a grade sobe pela parede e some, a sombra sai junto; o vídeo dela volta um quadro antes do corte
  tl.fromTo(parede, {clipPath: "inset(" + CLIP[0] + "px 0px " + (H - CLIP[1]) + "px 0px)"}, {clipPath: "inset(" + CLIP[0] + "px 0px " + (H - CLIP[0]) + "px 0px)",
            duration: T.volta - T.sai, ease: "power1.in", immediateRender: false}, at(T.sai));
  tl.to(voce, {filter: sombra(0), duration: T.volta - T.sai, ease: "power1.in"}, at(T.sai));
  if (orig) tl.fromTo(orig, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(T.volta));
};
})();
