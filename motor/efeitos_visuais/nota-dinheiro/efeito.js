/* Nota de dinheiro (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). No
   corte ela vira o retrato gravado de uma nota de dinheiro: a nota bate na tela, com a borda rendada, o fundo de linhas
   finas, o texto miúdo com a fala dela em volta do oval e, no oval, ela AO VIVO, falando, gravada em linhas de uma tinta
   só (as linhas engrossam no escuro e afinam no claro, curvadas por cima da cabeça), com uma trama de raios atrás. O valor
   se imprime na placa grande e nos quatro cantos, um algarismo de cada vez (cada um cai borrado de tinta e seca em 3
   quadros), com o que ele é escrito embaixo e o número de série na segunda tinta. Depois a prensa desce de novo (a nota
   inteira dá um tranco e o valor molha outra vez), e perto do corte a nota é puxada pra baixo e sai da tela, mostrando o
   vídeo dela por baixo: sai sem emenda, 1 quadro antes do corte.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), ela recortada ("voce", o retrato gravado), o vídeo
   dela ("original", que aparece quando a nota sai), p._palavras (a fala: o texto miúdo do oval) e p._rosto (o retrato
   anda com a cabeça dela quadro a quadro, então o rosto fica sempre no meio do oval, e o tamanho sai do rosto). A sala
   sem ela não entra (atrás dela no oval fica a trama, como numa nota). A legenda de verdade some no quadro (catálogo ->
   "tapa_legenda"): a nota tapa a tela inteira.
   Sons: a batida da nota, um tique por algarismo, a chancela e a nota saindo (nesta pasta; o motor põe no vídeo pelo
   EFEITOS_SONS, só pela duração do quadro e pelo valor, então a prévia e o vídeo batem).
   params: texto (o valor), rotulo (o que o valor é), fonte (o motor manda _familia e _peso), papel, tinta e serie (as
   cores da nota e do número de série), sons.
   Sem medir pelo navegador: a largura das letras é uma conta por letra, e todo o desenho da nota é conta (curvas de seno
   em volta de um retângulo e de um oval). Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var OVAL = {cx: 540, cy: 668, rx: 316, ry: 404};   // px: o oval do retrato (dentro da área segura)
  var ROSTO_NO_OVAL = 0.44;     // fração da largura do oval: a largura do rosto dela lá dentro
  var ROSTO_Y = -0.05;          // fração da altura do oval: onde fica o meio do rosto, contado do meio do oval (- = acima)
  var SUAVIZA = 3;              // amostras do rosto (cada uma 2 quadros) pra cada lado na média: o retrato anda macio
  var LINHA = 6.4;              // px: a distância entre as linhas da gravura
  var CURVA = 1400;             // px: o raio das linhas da gravura (curvadas por cima da cabeça; maior = mais retas)
  var MISTURA = 0.46;           // quanto as linhas pesam contra a imagem (menos = mais claro; perto de 0,5 = linhas inteiras)
  var NITIDEZ = 12;             // o contraste que vira as linhas (mais = borda mais seca)
  var TOM_VOCE = "grayscale(1) contrast(1.22) brightness(1.12)";   // ela no retrato (as luzes do rosto abrem um pouco)
  var TRAMA = {raios: 150, aneis: 24, traco: 1.1};   // a trama atrás dela no oval: raios, anéis e a espessura (px)
  var PLACA = [104, 1190, 976, 1452];   // px: a placa grande do valor (x0, y0, x1, y1)
  var VALOR = {max: 210, largura: 720, linhas: 4.2};
                                // px: o valor (o maior tamanho, a largura máxima: centrada, nunca passa dos ícones da
                                // direita; valor comprido diminui) e a distância entre as linhas gravadas dentro dos algarismos
  var ROTULO = {max: 46, largura: 700, y: 1412};   // px: o que o valor é (tamanho, largura máxima, o meio da linha)
  var CANTOS = [[34, 38, 330, 134], [750, 38, 1046, 134], [34, 1786, 330, 1882], [750, 1786, 1046, 1882]];
                                // px: as placas dos cantos com o valor pequeno (na faixa que o Instagram cobre: enfeite)
  var SERIE = [402, 46, 678, 126];   // px: a placa do número de série, no alto (enfeite)
  var BORDA = {fora: 22, dentro: 92, amp: 21, ondas: 120, fios: 8};
                                // px: a moldura (de onde a onde), a altura das ondas da renda, quantas ondas e fios
  var FUNDO = {passo: 7.5, tom: 0.2};   // o fundo de linhas finas: px de uma linha à outra e quanto a tinta pesa
  var FAIXA = {y: 1620, alt: 84, roseta: 150};   // px: a faixa de baixo com a roseta (o meio, a meia-altura, o raio)
  var MIUDO = 13;               // px: a letra do texto miúdo em volta do oval
  var ENTRA = [1.035, 4];       // a nota no 1º quadro (um tiquinho maior) e em quantos quadros ela assenta
  var IMPRIME = [0.16, 0.075];  // s: o primeiro algarismo e o tempo entre um e outro
  var MOLHADO = [4, 1.14, 3];   // o algarismo que cai: o borrão (px), o tamanho e em quantos quadros a tinta seca
  var CHANCELA = [0.6, 1.024, 5];   // a prensa de novo: em que fração do tempo antes da saída, o tranco e quantos quadros
  var SAI = [0.1, 0.32];        // s: a nota levanta um tiquinho e depois é puxada pra baixo (termina 1 quadro antes do corte)
  var LEVANTA = 26, GIRO = 5;   // px que ela levanta antes de sair e os graus que ela gira saindo
  var CURTO = 2.2;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  // o valor como ele sai na nota (o mesmo pro desenho e pros sons)
  function valorDe(p) { return String((p && p.texto) || "").replace(/\s+/g, " ").trim().toUpperCase() || "1"; }
  // os tempos: a mesma conta pro desenho e pros sons (pela duração do quadro e pelos algarismos do valor)
  function tempos(duracao, valor) {
    var k = Math.max(0.3, Math.min(1, duracao / CURTO)), fim = Math.max(2 * QD, duracao - QD);
    var sai = Math.max(ENTRA[1] * QD, fim - (SAI[0] + SAI[1]) * k), cai = sai + SAI[0] * k;
    var chancela = Math.max(2 * QD, CHANCELA[0] * sai);
    var n = Array.from(valor).filter(function (c) { return c !== " "; }).length;
    var t0 = Math.min(IMPRIME[0] * k, chancela / 3);
    var passo = n > 1 ? Math.max(0, Math.min(IMPRIME[1] * k, (chancela - 0.1 * k - t0) / (n - 1))) : 0;
    var g = [];
    for (var i = 0; i < n; i++) g.push(Math.min(chancela - QD, t0 + i * passo));
    return {k: k, g: g, chancela: chancela, sai: sai, cai: cai, fim: fim};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["nota-dinheiro"] = function (p, inicio, duracao) {
    var T = tempos(duracao, valorDe(p)), s = [[inicio, "batida.wav"]];
    T.g.forEach(function (t) { s.push([inicio + Math.max(QD, t), "tique.wav"]); });
    return s.concat([[inicio + T.chancela, "carimbo.wav"], [inicio + T.sai, "sai.wav"]]);
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function rgb(c) { return [1, 3, 5].map(function (i) { return (parseInt(c.substr(i, 2), 16) / 255).toFixed(4); }); }
  function mistura(a, b, u) {   // uma cor entre a e b (pro papel mais escuro nas beiradas)
    return "rgb(" + [1, 3, 5].map(function (i) { return Math.round(parseInt(a.substr(i, 2), 16) * (1 - u) + parseInt(b.substr(i, 2), 16) * u); }).join(",") + ")";
  }
  // a largura de um texto em "em" (uma conta por letra, sem medir no navegador): larga, estreita, média
  function largura(t) {
    var s = 0;
    Array.from(String(t).normalize("NFD").replace(/[̀-ͯ]/g, "")).forEach(function (c) {
      if (c === " ") s += 0.27;
      else if (/[MW]/.test(c)) s += 0.9;
      else if (/[mw]/.test(c)) s += 0.84;
      else if (/[IJ1]/.test(c)) s += 0.42;
      else if (/[iljtf]/.test(c) || /[.,:;'!|]/.test(c)) s += 0.3;
      else if (/[A-Z0-9$]/.test(c)) s += c === "O" || c === "Q" || c === "C" || c === "G" || c === "D" ? 0.76 : 0.69;
      else if (/[a-z]/.test(c)) s += 0.57;
      else s += 0.62;
    });
    return Math.max(0.3, s);
  }
  // curvas: um contorno fechado com pontos a cada `passo` px, as normais, e o caminho do SVG
  function reamostra(pts, passo) {
    var P = pts.concat([pts[0]]), L = [0];
    for (var i = 1; i < P.length; i++) L.push(L[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
    var tot = L[L.length - 1], n = Math.max(8, Math.floor(tot / passo)), out = [], j = 0;
    for (var k = 0; k < n; k++) {
      var u = k * tot / n; while (L[j + 1] < u) j++;
      var f = (u - L[j]) / ((L[j + 1] - L[j]) || 1);
      out.push([P[j][0] + (P[j + 1][0] - P[j][0]) * f, P[j][1] + (P[j + 1][1] - P[j][1]) * f]);
    }
    return out;
  }
  function retangulo(x0, y0, x1, y1, r) {
    var pts = [], C = [[x1 - r, y0 + r, -90], [x1 - r, y1 - r, 0], [x0 + r, y1 - r, 90], [x0 + r, y0 + r, 180]];
    C.forEach(function (c) { for (var a = 0; a <= 90; a += 3) { var g = (c[2] + a) * Math.PI / 180; pts.push([c[0] + r * Math.cos(g), c[1] + r * Math.sin(g)]); } });
    return reamostra(pts, 4);
  }
  function elipse(cx, cy, rx, ry) {
    var pts = [];
    for (var a = 0; a < 720; a++) { var g = a * Math.PI / 360; pts.push([cx + rx * Math.cos(g), cy + ry * Math.sin(g)]); }
    return reamostra(pts, 3.5);
  }
  function normais(P) {
    var n = P.length;
    return P.map(function (q, i) {
      var a = P[(i + n - 1) % n], b = P[(i + 1) % n], tx = b[0] - a[0], ty = b[1] - a[1], l = Math.hypot(tx, ty) || 1;
      return [ty / l, -tx / l];
    });
  }
  function caminho(P, fecha) { return "M" + P.map(function (q) { return q[0].toFixed(1) + " " + q[1].toFixed(1); }).join("L") + (fecha ? "Z" : ""); }
  // a renda: fios de uma mesma onda, cada um uma fase adiante, correndo em volta de um contorno (os cruzamentos fazem a renda)
  function renda(P, amp, ondas, fios, incha) {
    var N = normais(P), n = P.length, out = [];
    for (var k = 0; k < fios; k++) {
      out.push(caminho(P.map(function (q, i) {
        var s = i / n, o = amp * Math.sin(2 * Math.PI * ondas * s + 2 * Math.PI * k / fios);
        if (incha) o *= 1 - incha + incha * Math.cos(2 * Math.PI * 16 * s + 4 * Math.PI * k / fios);
        return [q[0] + N[i][0] * o, q[1] + N[i][1] * o];
      }), true));
    }
    return out;
  }
  function mediana(v) { v = v.slice().sort(function (a, b) { return a - b; }); return v[Math.floor(v.length / 2)]; }

window.EFEITOS["nota-dinheiro"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig || !voce) return;
  var valor = valorDe(p), T = tempos(duracao, valor), at = function (t) { return inicio + t; }, id = "nd" + Math.round(inicio * 1000);
  var papel = hex(p.papel, "#FFFFFF"), tinta = hex(p.tinta, "#141414"), serieCor = hex(p.serie, "#141414");
  var fam = '"' + (p._familia || "sans-serif") + '", sans-serif', famSvg = "'" + (p._familia || "sans-serif") + "', sans-serif";
  var peso = p._peso || 800;
  var rotulo = String(p.rotulo || "").replace(/\s+/g, " ").trim().toUpperCase();
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  if (sala) sala.style.opacity = 0;
  orig.style.cssText = CHEIA + "object-fit:cover;";
  el.appendChild(orig);

  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
  function no(pai, tag, a) { var e = doc.createElementNS(NS, tag); for (var k in a) e.setAttribute(k, a[k]); pai.appendChild(e); return e; }

  // a gravura vira as duas cores da nota (o preto vira a tinta, o branco vira o papel)
  var defs = no(no(el, "svg", {width: 0, height: 0, style: "position:absolute"}), "defs", {});
  var duo = no(no(defs, "filter", {id: id + "d", "color-interpolation-filters": "sRGB"}), "feComponentTransfer", {});
  var I = rgb(tinta), Pp = rgb(papel);
  ["R", "G", "B"].forEach(function (c, n) { no(duo, "feFunc" + c, {type: "table", tableValues: I[n] + " " + Pp[n]}); });

  // a nota: "nota" sai puxada pra baixo; por dentro, "prensa" leva a batida e a chancela
  var nota = div(el, CHEIA + "transform-origin:" + W / 2 + "px " + H + "px;box-shadow:0 -24px 60px rgba(0,0,0,0.35)");
  var prensa = div(nota, CHEIA + "transform-origin:" + OVAL.cx + "px " + OVAL.cy + "px;background:radial-gradient(ellipse 75% 60% at 50% 45%, " +
                         papel + " 55%, " + mistura(papel, tinta, 0.12) + " 100%)");
  var sv = no(prensa, "svg", {width: W, height: H, viewBox: "0 0 " + W + " " + H, style: "position:absolute;left:0;top:0"});
  var linhas = {fill: "none", stroke: tinta, "stroke-linejoin": "round"};
  function traco(d, w, op) { return no(sv, "path", Object.assign({d: d, "stroke-width": w, opacity: op === undefined ? 1 : op}, linhas)); }
  function vazio(x0, y0, x1, y1, r) { no(sv, "rect", {x: x0, y: y0, width: x1 - x0, height: y1 - y0, rx: r, fill: papel}); }

  // o fundo de linhas finas: ondas, cada uma um tiquinho fora de fase da anterior (fazem faixas lentas, como nas notas)
  var x0 = BORDA.dentro + 2, x1 = W - BORDA.dentro - 2, fundo = [];
  for (var k = 0, y = BORDA.dentro - 40; y < H - BORDA.dentro + 40; k++, y += FUNDO.passo) {
    var pts = [];
    for (var x = x0; x <= x1 + 6; x += 6) pts.push([x, y + 8 * Math.sin(2 * Math.PI * x / 152 + k * 0.06) + 3 * Math.sin(2 * Math.PI * x / 58 - k * 0.1)]);
    fundo.push(caminho(pts, false));
  }
  no(no(defs, "clipPath", {id: id + "f"}), "rect", {x: x0, y: BORDA.dentro + 2, width: x1 - x0, height: H - 2 * BORDA.dentro - 4});
  no(sv, "path", Object.assign({d: fundo.join(""), "stroke-width": 1.1, opacity: FUNDO.tom, "clip-path": "url(#" + id + "f)"}, linhas));

  // a moldura: dois trilhos de cada lado e duas rendas entre eles
  var meio = (BORDA.fora + BORDA.dentro) / 2, moldura = retangulo(meio, meio, W - meio, H - meio, 44);
  renda(moldura, BORDA.amp, BORDA.ondas, BORDA.fios).forEach(function (d) { traco(d, 1.4); });
  renda(moldura, BORDA.amp, BORDA.ondas / 4, 6, 0.5).forEach(function (d) { traco(d, 1.6); });
  [[BORDA.fora, 3.5], [BORDA.fora + 6, 1.5], [BORDA.dentro - 6, 1.5], [BORDA.dentro, 3.5]].forEach(function (b) {
    traco(caminho(retangulo(b[0], b[0], W - b[0], H - b[0], Math.max(8, 66 - b[0])), true), b[1]);
  });

  // os vazios (o fundo e a moldura somem onde a nota tem de ler limpo): em volta do oval, a placa, os cantos e a série
  no(sv, "ellipse", {cx: OVAL.cx, cy: OVAL.cy, rx: OVAL.rx + 62, ry: OVAL.ry + 62, fill: papel});
  vazio(PLACA[0], PLACA[1], PLACA[2], PLACA[3], 24);
  CANTOS.concat([SERIE]).forEach(function (c) { vazio(c[0], c[1], c[2], c[3], 20); });

  // o oval: o fio grosso, o texto miúdo com a fala dela, a corda rendada e o recorte em ondas por fora
  var ox = OVAL.cx, oy = OVAL.cy, rx = OVAL.rx, ry = OVAL.ry;
  traco(caminho(elipse(ox, oy, rx + 3, ry + 3), true), 4);
  var anel = no(defs, "path", {id: id + "a", d: "M" + (ox - rx - 17) + " " + oy + " a" + (rx + 17) + " " + (ry + 17) + " 0 1 1 " + 2 * (rx + 17) +
                                                " 0 a" + (rx + 17) + " " + (ry + 17) + " 0 1 1 " + (-2 * (rx + 17)) + " 0"});
  var fala = (p._palavras || []).map(function (w) { return String(w[0]).trim(); }).filter(Boolean).join(" ").toUpperCase().replace(/[.,;:!?]+/g, "");
  var volta = (fala ? fala + "  ✦  " : "") + (rotulo ? rotulo + "  ✦  " : "") + valor + "  ✦  ";
  var a1 = rx + 17, b1 = ry + 17, perim = Math.PI * (3 * (a1 + b1) - Math.sqrt((3 * a1 + b1) * (a1 + 3 * b1)));
  // a volta repetida até fechar o oval; fala comprida: cortada no que cabe (nunca letras espremidas umas nas outras)
  var miudo = volta;
  while (largura(miudo + volta) * MIUDO * 1.12 < perim) miudo += volta;
  while (miudo.length > 1 && largura(miudo) * MIUDO * 1.12 > perim) miudo = Array.from(miudo).slice(0, -1).join("");
  var tx = no(sv, "text", {"font-family": famSvg, "font-weight": 600, "font-size": MIUDO, fill: tinta, "letter-spacing": "1",
                           textLength: (perim - 6).toFixed(1), lengthAdjust: "spacing"});
  var tp = no(tx, "textPath", {href: "#" + id + "a"});
  tp.textContent = miudo.trim();
  traco(caminho(elipse(ox, oy, rx + 31, ry + 31), true), 1.6);
  renda(elipse(ox, oy, rx + 44, ry + 44), 9, 104, 6).forEach(function (d) { traco(d, 1.3); });
  traco(caminho(elipse(ox, oy, rx + 57, ry + 57), true), 1.6);
  var fora = elipse(ox, oy, rx + 59, ry + 59), Nf = normais(fora);
  for (var e = 0; e < 10; e++) {
    traco(caminho(fora.map(function (q, i) {
      var s = i / fora.length, o = -(10 + 9 * Math.sin(2 * Math.PI * 46 * s + 2 * Math.PI * e / 10) + 4 * Math.sin(2 * Math.PI * 138 * s - 4 * Math.PI * e / 10));
      return [q[0] + Nf[i][0] * o, q[1] + Nf[i][1] * o];
    }), true), 1, 0.8);
  }

  // a placa do valor (fio duplo), as placas dos cantos e a da série (fio duplo e uma rendinha)
  [[0, 3.5], [7, 1.5]].forEach(function (b) { traco(caminho(retangulo(PLACA[0] + b[0], PLACA[1] + b[0], PLACA[2] - b[0], PLACA[3] - b[0], 24 - b[0]), true), b[1]); });
  CANTOS.concat([SERIE]).forEach(function (c) {
    traco(caminho(retangulo(c[0], c[1], c[2], c[3], 20), true), 3);
    traco(caminho(retangulo(c[0] + 8, c[1] + 8, c[2] - 8, c[3] - 8, 13), true), 1.2);
    renda(retangulo(c[0] + 4, c[1] + 4, c[2] - 4, c[3] - 4, 16), 2.6, 80, 3).forEach(function (d) { traco(d, 0.8); });
  });

  // a faixa de baixo e a roseta no meio dela (na faixa que o Instagram cobre: enfeite)
  var fy = FAIXA.y, fx = [];
  for (var f = 0; f < 14; f++) {
    var pf = [];
    for (var xx = x0; xx <= x1; xx += 4) {
      var env = 0.55 + 0.45 * Math.abs(xx - W / 2) / (W / 2 - x0);
      pf.push([xx, fy + (FAIXA.alt - 22) * env * Math.sin(2 * Math.PI * xx / 46 + 2 * Math.PI * f / 14) + 8 * Math.sin(2 * Math.PI * xx / 15.3 - 4 * Math.PI * f / 14)]);
    }
    fx.push(caminho(pf, false));
  }
  no(no(defs, "clipPath", {id: id + "r"}), "path", {d: "M" + x0 + " " + (fy - FAIXA.alt) + "H" + x1 + "V" + (fy + FAIXA.alt) + "H" + x0 + "Z" +
                                                       "M" + (W / 2 + FAIXA.roseta + 30) + " " + fy + "a" + (FAIXA.roseta + 30) + " " + (FAIXA.roseta + 30) +
                                                       " 0 1 0 0 0.1Z", "clip-rule": "evenodd"});
  vazio(x0, fy - FAIXA.alt, x1, fy + FAIXA.alt, 0);
  no(sv, "path", Object.assign({d: fx.join(""), "stroke-width": 1, "clip-path": "url(#" + id + "r)"}, linhas));
  [[-FAIXA.alt, 3], [-FAIXA.alt - 6, 1.5], [FAIXA.alt, 3], [FAIXA.alt + 6, 1.5]].forEach(function (b) {
    traco("M" + x0 + " " + (fy + b[0]) + "H" + x1, b[1]);
  });
  no(sv, "circle", {cx: W / 2, cy: fy, r: FAIXA.roseta + 28, fill: papel});
  [[FAIXA.roseta, 26, 30, 7, 90, 18], [FAIXA.roseta * 0.72, 15, 24, 5, 72, 14]].forEach(function (r) {
    for (var k2 = 0; k2 < r[5]; k2++) {
      var ph = 2 * Math.PI * k2 / r[5], pr = [];
      for (var a = 0; a < 720; a++) {
        var g = a * Math.PI / 360, rr = r[0] + r[1] * Math.sin(r[2] * g + ph) + r[3] * Math.sin(r[4] * g - 2 * ph);
        pr.push([W / 2 + rr * Math.cos(g), fy + rr * Math.sin(g)]);
      }
      traco(caminho(pr, true), 0.9);
    }
  });
  no(sv, "circle", {cx: W / 2, cy: fy, r: FAIXA.roseta * 0.5, fill: papel});
  traco(caminho(elipse(W / 2, fy, FAIXA.roseta * 0.5, FAIXA.roseta * 0.5), true), 3);
  traco(caminho(elipse(W / 2, fy, FAIXA.roseta * 0.5 - 7, FAIXA.roseta * 0.5 - 7), true), 1.4);

  // o número de série, na segunda tinta (as iniciais do que o valor é e algarismos que saem sempre iguais do texto)
  var semente = 0;
  Array.from(valor + "|" + rotulo).forEach(function (c) { semente = (semente * 31 + c.charCodeAt(0)) % 99991; });
  var digitos = String(10000000 + (semente * 7919) % 89999999).slice(0, 8);
  var iniciais = (rotulo || valor).normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^A-Z ]/g, "").split(" ").filter(Boolean)
                   .map(function (w) { return w[0]; }).join("").slice(0, 2) || "LS";
  var serie = iniciais + " " + digitos + " " + String.fromCharCode(65 + semente % 26);
  var fs = Math.min(30, (SERIE[2] - SERIE[0] - 44) / largura(serie));
  var st = no(sv, "text", {x: (SERIE[0] + SERIE[2]) / 2, y: (SERIE[1] + SERIE[3]) / 2 + 0.36 * fs, "text-anchor": "middle", "font-family": famSvg,
                           "font-weight": peso, "font-size": fs.toFixed(1), fill: serieCor, "letter-spacing": "1.5"});
  st.textContent = serie;

  // o retrato: ela recortada, gravada em linhas (a trama de raios atrás dela; as linhas curvas por cima de tudo, e o
  // contraste que vira a mistura em linhas finas no claro e grossas no escuro)
  var ov = div(prensa, "position:absolute;left:" + (ox - rx) + "px;top:" + (oy - ry) + "px;width:" + 2 * rx + "px;height:" + 2 * ry +
                       "px;overflow:hidden;clip-path:ellipse(" + rx + "px " + ry + "px at 50% 50%)");
  var grava = div(ov, "position:absolute;left:0;top:0;width:" + 2 * rx + "px;height:" + 2 * ry + "px;background:#fff;filter:contrast(" + NITIDEZ +
                      ") url(#" + id + "d)");
  var tr = no(grava, "svg", {width: 2 * rx, height: 2 * ry, style: "position:absolute;left:0;top:0"});
  var cxl = rx, cyl = ry * 0.82, raios = "";
  for (var r2 = 0; r2 < TRAMA.raios; r2++) {
    var g2 = 2 * Math.PI * r2 / TRAMA.raios;
    raios += "M" + (cxl + 40 * Math.cos(g2)).toFixed(1) + " " + (cyl + 40 * Math.sin(g2)).toFixed(1) + "L" + (cxl + 1200 * Math.cos(g2)).toFixed(1) + " " + (cyl + 1200 * Math.sin(g2)).toFixed(1);
  }
  for (var a2 = 1; a2 <= TRAMA.aneis; a2++) {
    var ra = a2 * Math.hypot(rx, ry * 1.2) / TRAMA.aneis;
    raios += "M" + (cxl - ra).toFixed(1) + " " + cyl + "a" + ra.toFixed(1) + " " + (ra * 1.08).toFixed(1) + " 0 1 0 " + (2 * ra).toFixed(1) + " 0a" +
             ra.toFixed(1) + " " + (ra * 1.08).toFixed(1) + " 0 1 0 " + (-2 * ra).toFixed(1) + " 0";
  }
  no(tr, "path", {d: raios, fill: "none", stroke: "#000", "stroke-width": TRAMA.traco});
  var retrato = div(grava, "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;transform-origin:0 0");
  retrato.appendChild(voce);
  div(grava, "position:absolute;left:0;top:0;width:" + 2 * rx + "px;height:" + 2 * ry + "px;opacity:" + MISTURA +
             ";background:repeating-radial-gradient(circle at " + rx + "px " + (ry + CURVA) + "px, #000 0px, #fff " + LINHA / 2 + "px, #000 " + LINHA + "px)");

  // o rosto dela ao longo do quadro (suavizado): o retrato anda com a cabeça, sempre no meio do oval
  var R = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  if (!R.length) R = [[inicio, 0.5, 0.36, 0.14, 0.1]];
  var RS = R.map(function (x, i) {
    var a = Math.max(0, i - SUAVIZA), b = Math.min(R.length - 1, i + SUAVIZA), sx = 0, sy = 0;
    for (var j = a; j <= b; j++) { sx += R[j][1]; sy += R[j][2]; }
    return [x[0] - inicio, sx / (b - a + 1) * W, sy / (b - a + 1) * H];
  });
  function cabeca(t) {
    var k = 0; while (k + 1 < RS.length && RS[k + 1][0] <= t) k++;
    var a = RS[k], b = RS[Math.min(k + 1, RS.length - 1)], u = b[0] > a[0] ? Math.max(0, Math.min(1, (t - a[0]) / (b[0] - a[0]))) : 0;
    return [a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u];
  }
  var mw = mediana(R.map(function (x) { return x[3] * W; })), s = ROSTO_NO_OVAL * rx / mw;
  voce.style.cssText = CHEIA + "object-fit:cover;transform-origin:0 0;transform:scale(" + s.toFixed(4) + ");filter:" + TOM_VOCE;
  function lugar(t) {
    var h = cabeca(t), x = rx - h[0] * s, y = ry * (1 + 2 * ROSTO_Y) - h[1] * s;
    x = Math.min(0, Math.max(2 * rx - W * s, x));         // a beirada do vídeo nunca aparece no oval
    y = Math.min(0, Math.max(2 * ry - H * s, y));
    return {x: +x.toFixed(1), y: +y.toFixed(1)};
  }

  // o valor na placa grande: cada algarismo gravado (linhas dentro, contorno cheio), e o que ele é embaixo
  var fv = Math.min(VALOR.max, VALOR.largura / largura(valor));
  var baixo = rotulo ? ROTULO.y - 30 : PLACA[3] - 14;
  var caixa = div(prensa, "position:absolute;left:" + PLACA[0] + "px;top:" + (PLACA[1] + 10) + "px;width:" + (PLACA[2] - PLACA[0]) + "px;height:" +
                          (baixo - PLACA[1] - 10) + "px;display:flex;justify-content:center;align-items:center;white-space:pre;font-family:" + fam +
                          ";font-weight:" + peso + ";font-size:" + fv.toFixed(1) + "px;line-height:1;letter-spacing:0.02em;transform-origin:50% 50%");
  function letras(pai, gravada) {
    return Array.from(valor).map(function (c) {
      var sp = doc.createElement("span"); sp.textContent = c;
      sp.style.cssText = "display:inline-block;opacity:0;transform-origin:50% 55%;" + (gravada ?
        "color:transparent;-webkit-text-stroke:" + Math.max(1.5, fv / 70).toFixed(1) + "px " + tinta + ";background:repeating-linear-gradient(0deg, " + tinta +
        " 0px, " + tinta + " " + (VALOR.linhas * 0.5).toFixed(1) + "px, transparent " + (VALOR.linhas * 0.5).toFixed(1) + "px, transparent " + VALOR.linhas +
        "px);-webkit-background-clip:text;background-clip:text" : "color:" + tinta);
      pai.appendChild(sp); return sp;
    });
  }
  var grandes = letras(caixa, true);
  if (rotulo) {
    var fr = Math.min(ROTULO.max, ROTULO.largura / (largura(rotulo) * 1.12));
    div(prensa, "position:absolute;left:" + PLACA[0] + "px;width:" + (PLACA[2] - PLACA[0]) + "px;top:" + (ROTULO.y - fr / 2).toFixed(1) + "px;height:" + fr.toFixed(1) +
                "px;line-height:" + fr.toFixed(1) + "px;text-align:center;white-space:nowrap;font-family:" + fam + ";font-weight:" + peso + ";font-size:" +
                fr.toFixed(1) + "px;letter-spacing:0.12em;color:" + tinta).textContent = rotulo;
  }
  // o valor pequeno nos cantos
  var fc = Math.min(58, (CANTOS[0][2] - CANTOS[0][0] - 56) / largura(valor));
  var cantos = CANTOS.map(function (c) {
    var d = div(prensa, "position:absolute;left:" + c[0] + "px;top:" + c[1] + "px;width:" + (c[2] - c[0]) + "px;height:" + (c[3] - c[1]) +
                        "px;display:flex;justify-content:center;align-items:center;white-space:pre;font-family:" + fam + ";font-weight:" + peso +
                        ";font-size:" + fc.toFixed(1) + "px;line-height:1");
    return letras(d, false);
  });

  // o movimento. A nota bate na tela um tiquinho maior e assenta
  tl.fromTo(prensa, {scale: ENTRA[0]}, {scale: 1, duration: ENTRA[1] * QD, ease: "power2.out", immediateRender: false}, at(0));
  // o retrato anda com a cabeça dela, quadro a quadro (só quando muda)
  var antes = null, nq = Math.round(duracao * 30);
  for (var q = 0; q <= nq; q++) {
    var v = lugar(q / 30), js = v.x + "," + v.y;
    if (js === antes) continue;
    if (antes === null) tl.fromTo(retrato, v, {x: v.x, y: v.y, duration: QD, ease: "none", immediateRender: true}, at(0));
    else tl.set(retrato, v, at(q / 30));
    antes = js;
  }
  // o valor se imprime: cada algarismo (na placa e nos quatro cantos) cai borrado de tinta e seca
  var gi = 0;
  Array.from(valor).forEach(function (c, n) {
    var alvo = [grandes[n]].concat(cantos.map(function (l) { return l[n]; }));
    if (c === " ") { tl.fromTo(alvo, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(QD)); return; }
    var t = Math.max(QD, T.g[gi++]);
    tl.fromTo(alvo, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(t));
    tl.fromTo(alvo, {scale: MOLHADO[1], filter: "blur(" + MOLHADO[0] + "px)"}, {scale: 1, filter: "blur(0px)", duration: MOLHADO[2] * QD,
              ease: "power2.out", immediateRender: false}, at(t));
  });
  // a chancela: a prensa desce de novo, a nota dá um tranco e o valor molha outra vez
  tl.fromTo(prensa, {scale: CHANCELA[1]}, {scale: 1, duration: CHANCELA[2] * QD * T.k, ease: "power2.out", immediateRender: false}, at(T.chancela));
  tl.fromTo(caixa, {filter: "blur(" + (MOLHADO[0] * 0.6) + "px)", scale: 1.05}, {filter: "blur(0px)", scale: 1, duration: MOLHADO[2] * QD,
            ease: "power2.out", immediateRender: false}, at(T.chancela));
  // a saída: a nota levanta um tiquinho e é puxada pra baixo, girando, e o vídeo dela aparece por baixo
  tl.fromTo(nota, {y: 0, rotation: 0}, {y: -LEVANTA, rotation: -GIRO * 0.15, duration: T.cai - T.sai, ease: "power1.out", immediateRender: false}, at(T.sai));
  tl.fromTo(nota, {y: -LEVANTA, rotation: -GIRO * 0.15}, {y: H * 1.08, rotation: GIRO, duration: T.fim - T.cai, ease: "power2.in", immediateRender: false}, at(T.cai));
};
})();
