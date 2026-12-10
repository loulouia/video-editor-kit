/* Capa de jornal (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). Ela vira
   a primeira página de um jornal: no corte a página bate na tela (a prensa), com o nome do jornal, a manchete enorme na
   medida inteira e, no meio, a foto dela AO VIVO, falando, impressa em pontinhos de uma tinta só (a retícula de jornal,
   parada na página: só os pontos em cima dela respiram). Embaixo da manchete, a linha fina se imprime palavra por palavra
   na hora em que ela fala (cada palavra cai borrada de tinta e seca em 3 quadros). Perto do corte a foto ganha cor e abre
   até a tela inteira, caindo no vídeo dela do jeito que ele é: sai sem emenda, 1 quadro antes do corte.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), a sala sem ela ("sala") e ela recortada ("voce"),
   que viram a foto em pontinhos (a sala mais clara e lisa, ela com mais contraste), o vídeo dela ("original", a foto que
   ganha cor e abre), p._palavras (a fala com os tempos: a linha fina), p._rosto e p._cabeca (o enquadramento da foto:
   cabeça e ombros). A legenda de verdade some no quadro (catálogo -> "tapa_legenda"): a linha fina leva as palavras.
   Sons: a batida da prensa e a foto abrindo (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do
   quadro, então a prévia e o vídeo batem).
   params: texto (a manchete), jornal (o nome no alto), fonte (o motor manda _familia e _peso), papel e tinta (as duas
   cores da página), destaque (a etiqueta AO VIVO), sons.
   Sem medir pelo navegador: a largura das letras é uma conta por letra e a manchete e o nome são esticados na medida
   exata pelo próprio desenho (textLength), então nunca passam da margem. Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var MEDIDA = [91, 989];       // px: a largura do jornal (a área segura dos lados, acima dos ícones do Instagram)
  var FOTO_X = [97, 983];       // px: a foto (a área das fotos e vídeos à frente)
  var INFO = 178;               // px: a linha da edição, na faixa de cima que o Instagram cobre (só enfeite)
  var NOME = {topo: 236, max: 104, largura: 0.78};
                                // px: o nome do jornal (o topo da letra mais alta, o maior tamanho) e a largura máxima
                                // (fração da medida)
  var MANCHETE = {max: 150, min: 64, entre: 0.96, letras: 15};
                                // px: o maior e o menor tamanho da manchete; o espaço entre as linhas (em vezes a letra);
                                // até "letras" letras ela fica numa linha só, senão duas
  var FINA = {max: 60, min: 36, linhas: 3, entre: 1.14};
                                // px: a linha fina (o maior e o menor tamanho, as linhas no máximo, o espaço entre elas)
  var FOTO_BASE = 1560;         // px: onde a foto termina
  var COLUNAS = {n: 3, vao: 26, linha: 19, tom: 0.42};
                                // o texto miúdo no pé da página (na faixa que o Instagram cobre): colunas, o vão entre
                                // elas, px de uma linha à outra e o cinza da tinta
  var ROSTO_NA_FOTO = 0.3;      // fração da largura da foto: a largura do rosto dela lá dentro
  var CABECA_NA_FOTO = 0.1;     // fração da altura da foto: o topo da cabeça dela
  var PONTO = 9;                // px: a distância entre os pontinhos da retícula (a 45 graus, como no jornal)
  var NITIDEZ = 14;             // o contraste que vira os pontinhos (mais = borda mais seca)
  var TOM_VOCE = "grayscale(1) contrast(1.3) brightness(1.06)";   // ela na foto: mais contraste (o rosto lê nos pontos)
  var TOM_SALA = "grayscale(1) contrast(0.62) brightness(1.32)";  // a sala na foto: mais clara e lisa (ela salta)
  var PRENSA = [1.035, 4];      // a página no 1º quadro (um tiquinho maior) e em quantos quadros ela assenta
  var TREME = [3, -1];          // px: o tranco da prensa no 3º e no 4º quadro
  var MOLHADA = [4.5, 1.1, 3];  // a palavra impressa: o borrão (px), o tamanho e em quantos quadros a tinta seca
  var SAI = [0.14, 0.36];       // s: a foto ganha cor e depois abre até a tela inteira (termina 1 quadro antes do corte)
  var EMPURRA = 1.1;            // a página chega perto enquanto a foto abre
  var PISCA = 0.6;              // s: o pontinho do AO VIVO pisca nesse ritmo
  var CURTO = 2.0;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.max(0.3, Math.min(1, duracao / CURTO)), fim = Math.max(2 * QD, duracao - QD);
    var abre = Math.max(0.1, fim - SAI[1] * k), cor = Math.max(PRENSA[1] * QD, abre - SAI[0] * k);
    return {k: k, cor: cor, abre: Math.max(abre, cor + QD), fim: fim};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["capa-jornal"] = function (p, inicio, duracao) {
    var T = tempos(duracao);
    return [[inicio, "prensa.wav"], [inicio + T.cor, "abre.wav"]];
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function rgb(c) { return [1, 3, 5].map(function (i) { return (parseInt(c.substr(i, 2), 16) / 255).toFixed(4); }); }
  function luz(c) { var v = rgb(c); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; }
  function sem(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9%$&]/g, ""); }
  // a largura de um texto em "em" (uma conta por letra, sem medir no navegador): larga, estreita, média
  function largura(t) {
    var s = 0;
    Array.from(String(t).normalize("NFD").replace(/[\u0300-\u036f]/g, "")).forEach(function (c) {
      if (c === " ") s += 0.27;
      else if (/[MW]/.test(c)) s += 0.9;
      else if (/[mw]/.test(c)) s += 0.84;
      else if (/[IJ1]/.test(c)) s += 0.34;
      else if (/[iljtf]/.test(c) || /[.,:;'!|]/.test(c)) s += 0.28;
      else if (/[A-Z0-9]/.test(c)) s += c === "O" || c === "Q" || c === "C" || c === "G" || c === "D" ? 0.76 : 0.69;
      else if (/[a-z]/.test(c)) s += 0.57;
      else s += 0.6;
    });
    return s;
  }
  // a manchete em linhas: uma só até MANCHETE.letras letras, senão duas, com a mais larga o menor possível
  function linhas(txt) {
    var ws = txt.split(" ").filter(Boolean);
    if (ws.length <= 1 || txt.length <= MANCHETE.letras) return [txt];
    var melhor = null;
    for (var k = 1; k < ws.length; k++) {
      var a = ws.slice(0, k).join(" "), b = ws.slice(k).join(" "), m = Math.max(largura(a), largura(b));
      if (!melhor || m < melhor[0]) melhor = [m, [a, b]];
    }
    return melhor[1];
  }
  // quantas linhas a linha fina ocupa nesse tamanho (a mesma conta por letra)
  function quebra(ws, f, med) {
    var n = ws.length ? 1 : 0, x = 0;
    ws.forEach(function (w) { var l = largura(w) * f; if (x && x + 0.27 * f + l > med) { n++; x = l; } else x += (x ? 0.27 * f : 0) + l; });
    return n;
  }

window.EFEITOS["capa-jornal"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig || !voce || !sala) return;
  var T = tempos(duracao), at = function (t) { return inicio + t; }, id = "cj" + Math.round(inicio * 1000);
  var papel = hex(p.papel, "#FFFFFF"), tinta = hex(p.tinta, "#141414"), dest = hex(p.destaque, "#FFFFFF");
  var fam = '"' + (p._familia || "sans-serif") + '", sans-serif', famSvg = "'" + (p._familia || "sans-serif") + "', sans-serif";
  var peso = p._peso || 800, med = MEDIDA[1] - MEDIDA[0], cx = (MEDIDA[0] + MEDIDA[1]) / 2;

  // o texto: a manchete (como ela escreveu, em maiúsculas) e a linha fina (a fala depois da manchete, com os tempos)
  var manchete = String(p.texto || "").replace(/\s+/g, " ").trim().toUpperCase();
  var jornal = String(p.jornal || "").replace(/\s+/g, " ").trim().toUpperCase() || "O DIÁRIO";
  var falas = (p._palavras || []).filter(function (w) { return w && String(w[0]).trim() && w[1] < T.fim - 0.05; });
  var hw = manchete.split(" ").map(sem).filter(Boolean), fs = falas.map(function (w) { return sem(w[0]); }), depois = 0;
  for (var i = 0; hw.length && i + hw.length <= fs.length; i++)
    if (fs.slice(i, i + hw.length).join(" ") === hw.join(" ")) { depois = i + hw.length; break; }
  var fina = falas.slice(depois);
  if (!manchete) { manchete = fina.slice(0, 4).map(function (w) { return String(w[0]).replace(/[.,;:!?]+$/, ""); }).join(" ").toUpperCase(); fina = fina.slice(4); }
  var finaTxt = fina.map(function (w) { return String(w[0]).trim(); });
  if (finaTxt.length) finaTxt[0] = finaTxt[0].charAt(0).toUpperCase() + finaTxt[0].slice(1);
  // fala comprida: a linha fina fica nas linhas dela no menor tamanho e o resto não entra (a foto nunca encolhe)
  while (quebra(finaTxt, FINA.min, med) > FINA.linhas) { finaTxt.pop(); fina.pop(); }

  // as medidas (contas por letra, nunca o navegador): o nome, a manchete, a linha fina e a foto embaixo
  var fn = Math.min(NOME.max, NOME.largura * med / Math.max(1, largura(jornal)));
  var nomeBase = NOME.topo + 0.95 * fn, regra1 = nomeBase + 0.16 * fn + 6;
  var LM = linhas(manchete), lmax = Math.max.apply(null, LM.map(largura).concat([0.1]));
  var fh = Math.max(MANCHETE.min, Math.min(MANCHETE.max, med / lmax));
  var mTopo = regra1 + 30, mBases = LM.map(function (l, n) { return mTopo + 0.93 * fh + n * MANCHETE.entre * fh; });
  var mFim = mBases[mBases.length - 1] + 0.2 * fh;
  var fd = FINA.max;
  while (fd > FINA.min && quebra(finaTxt, fd, med) > FINA.linhas) fd -= 1;
  var nf = quebra(finaTxt, fd, med), fTopo = mFim + 14, fAlt = nf * FINA.entre * fd;
  var regra2 = finaTxt.length ? fTopo + fAlt + 22 : mFim + 18;
  var F = {x: FOTO_X[0], y: Math.round(regra2 + 20), w: FOTO_X[1] - FOTO_X[0]};
  F.h = FOTO_BASE - F.y;

  // o enquadramento da foto: cabeça e ombros (o rosto do meio do quadro, a cabeça medida no recorte), sem mostrar a borda
  var R = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  function mediana(k, d) { if (!R.length) return d; var v = R.map(function (x) { return x[k]; }).sort(function (a, b) { return a - b; }); return v[Math.floor(v.length / 2)]; }
  var rcx = mediana(1, 0.5), rcy = mediana(2, 0.36), rrx = mediana(3, 0.14), rry = mediana(4, 0.1);
  var cab = p._cabeca > 0 ? p._cabeca : rcy - rry;
  var s = Math.max(F.w / W, F.h / H, ROSTO_NA_FOTO * F.w / (2 * rrx * W));
  var tx = Math.min(0, Math.max(F.w - W * s, F.w / 2 - rcx * W * s));
  var ty = Math.min(0, Math.max(F.h - H * s, CABECA_NA_FOTO * F.h - cab * H * s));
  var enquadra = "translate(" + tx.toFixed(1) + "px," + ty.toFixed(1) + "px) scale(" + s.toFixed(4) + ")";

  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
  function no(pai, tag, a) { var e = doc.createElementNS(NS, tag); for (var k in a) e.setAttribute(k, a[k]); pai.appendChild(e); return e; }
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";

  // a retícula vira as duas cores da página (o preto vira a tinta, o branco vira o papel)
  var defs = no(no(el, "svg", {width: 0, height: 0, style: "position:absolute"}), "defs", {});
  var duo = no(no(defs, "filter", {id: id + "d", "color-interpolation-filters": "sRGB"}), "feComponentTransfer", {});
  var I = rgb(tinta), P = rgb(papel);
  ["R", "G", "B"].forEach(function (c, n) { no(duo, "feFunc" + c, {type: "table", tableValues: I[n] + " " + P[n]}); });

  // a página: a prensa mexe nela inteira; por dentro, a "folha" chega perto quando a foto abre
  var pagina = div(el, CHEIA + "transform-origin:" + W / 2 + "px " + H / 2 + "px");
  var folha = div(pagina, CHEIA + "background:" + papel + ";transform-origin:" + (F.x + F.w / 2) + "px " + (F.y + F.h / 2) + "px");
  var sv = no(folha, "svg", {width: W, height: H, viewBox: "0 0 " + W + " " + H, style: "position:absolute;left:0;top:0"});
  function regua(y, alt) { no(sv, "rect", {x: MEDIDA[0], y: y.toFixed(1), width: med, height: alt, fill: tinta}); }
  function escreve(t, x, y, f, a) {
    var e = no(sv, "text", Object.assign({x: x, y: y.toFixed(1), "font-family": famSvg, "font-weight": peso, "font-size": f.toFixed(1), fill: tinta}, a || {}));
    e.textContent = t; return e;
  }
  // a linha da edição e as réguas de cima (na faixa que o Instagram cobre: só enfeite)
  escreve("EDIÇÃO EXTRA", MEDIDA[0], INFO, 22, {"letter-spacing": "3"});
  escreve("IMPRESSO AO VIVO", MEDIDA[1], INFO, 22, {"letter-spacing": "3", "text-anchor": "end"});
  regua(INFO + 16, 2); regua(INFO + 22, 1);
  // o nome do jornal, esticado na largura que a conta deu
  escreve(jornal, cx, nomeBase, fn, {"text-anchor": "middle", textLength: (largura(jornal) * fn).toFixed(1), lengthAdjust: "spacingAndGlyphs"});
  regua(regra1, 4); regua(regra1 + 8, 1.5);
  // a manchete: cada linha na medida inteira (a conta dá o tamanho; o desenho estica o que faltar, sem nunca passar)
  LM.forEach(function (l, n) {
    var lw = Math.min(med, largura(l) * fh);
    escreve(l, cx, mBases[n], fh, {"text-anchor": "middle", textLength: lw.toFixed(1), lengthAdjust: "spacingAndGlyphs"});
  });
  regua(regra2, 2);
  // a foto: a moldura e, embaixo, uma régua; as colunas de texto miúdo no pé da página (na faixa que o Instagram cobre)
  no(sv, "rect", {x: F.x - 1, y: F.y - 1, width: F.w + 2, height: F.h + 2, fill: "none", stroke: tinta, "stroke-width": 2});
  regua(FOTO_BASE + 18, 1);
  // (o texto miúdo é desenhado em palavrinhas cinza, sempre iguais: um título curto em cima de cada coluna e parágrafos)
  var cw = (med - (COLUNAS.n - 1) * COLUNAS.vao) / COLUNAS.n, y0 = FOTO_BASE + 40, miudo = no(sv, "g", {fill: tinta, opacity: COLUNAS.tom}), q = 0;
  function rnd(i) { var x = Math.sin(i * 12.9898 + 4.1) * 43758.5453; return x - Math.floor(x); }   // fixo: sai igual toda vez
  for (var c = 0; c < COLUNAS.n; c++) {
    var x0 = MEDIDA[0] + c * (cw + COLUNAS.vao);
    if (c) no(sv, "rect", {x: x0 - COLUNAS.vao / 2, y: y0 - 4, width: 1, height: H - y0 + 4, fill: tinta});
    no(sv, "rect", {x: x0, y: y0, width: (cw * (0.55 + 0.3 * rnd(c))).toFixed(1), height: 13, rx: 2, fill: tinta});
    for (var ln = 0, par = 0, tam = 4 + c; y0 + 30 + ln * COLUNAS.linha < H; ln++) {
      if (par === tam) { par = 0; tam = 4 + Math.floor(4 * rnd(q++)); continue; }       // o respiro entre parágrafos
      var y = y0 + 30 + ln * COLUNAS.linha, x = x0 + (par ? 0 : 18);                     // o recuo da 1ª linha
      var ate = x0 + (par === tam - 1 ? cw * (0.3 + 0.4 * rnd(q++)) : cw);              // a última linha, curta
      par++;
      while (x < ate - 12) {
        var pw = Math.min(ate - x, 18 + 70 * rnd(q++));
        no(miudo, "rect", {x: x.toFixed(1), y: y, width: pw.toFixed(1), height: 6, rx: 1.5});
        x += pw + 8;
      }
    }
  }

  // a linha fina: palavra por palavra, na hora em que ela fala (a quebra das linhas é a da própria letra, centrada)
  var finaBox = div(folha, "position:absolute;left:" + MEDIDA[0] + "px;top:" + fTopo.toFixed(1) + "px;width:" + med + "px;height:" + fAlt.toFixed(1) +
                           "px;display:flex;flex-wrap:wrap;justify-content:center;align-content:center;column-gap:" + (0.27 * fd).toFixed(1) +
                           "px;font-family:" + fam + ";font-weight:" + peso + ";font-size:" + fd + "px;line-height:" + (FINA.entre * fd).toFixed(1) +
                           "px;letter-spacing:-0.01em;color:" + tinta + ";opacity:0.9");
  var palavras = finaTxt.map(function (t, n) {
    var sp = doc.createElement("span"); sp.textContent = t;
    sp.style.cssText = "display:inline-block;white-space:nowrap;transform-origin:50% 60%;opacity:" + (fina[n][1] <= QD ? 1 : 0);
    finaBox.appendChild(sp); return sp;
  });

  // a foto em pontinhos: a sala (mais clara) e ela por cima, uma tela de pontos a 45 graus, e o contraste que vira pontos
  var foto = div(folha, "position:absolute;left:" + F.x + "px;top:" + F.y + "px;width:" + F.w + "px;height:" + F.h + "px;overflow:hidden");
  var ret = div(foto, "position:absolute;left:0;top:0;width:" + F.w + "px;height:" + F.h + "px;background:#fff;filter:contrast(" + NITIDEZ + ") url(#" + id + "d)");
  sala.style.cssText = CHEIA + "object-fit:cover;transform-origin:0 0;transform:" + enquadra + ";filter:" + TOM_SALA;
  voce.style.cssText = CHEIA + "object-fit:cover;transform-origin:0 0;transform:" + enquadra + ";filter:" + TOM_VOCE;
  ret.appendChild(sala); ret.appendChild(voce);
  var lado = Math.ceil((F.w + F.h) / Math.SQRT2) + 4 * PONTO;
  div(ret, "position:absolute;left:" + ((F.w - lado) / 2).toFixed(1) + "px;top:" + ((F.h - lado) / 2).toFixed(1) + "px;width:" + lado + "px;height:" + lado +
           "px;opacity:0.5;transform:rotate(45deg);background-image:radial-gradient(circle closest-corner at 50% 50%, #000 0%, #fff 100%);" +
           "background-size:" + PONTO + "px " + PONTO + "px");
  // a etiqueta AO VIVO no canto da foto, com o pontinho piscando
  // (das duas cores da página, a que mais aparece na cor da etiqueta: lê com qualquer destaque, até o branco)
  var sobre = Math.abs(luz(dest) - luz(tinta)) >= Math.abs(luz(dest) - luz(papel)) ? tinta : papel;
  var tag = div(folha, "position:absolute;left:" + (F.x + 22) + "px;top:" + (F.y + 22) + "px;height:46px;padding:0 18px 0 16px;display:flex;align-items:center;" +
                       "gap:11px;background:" + dest + ";color:" + sobre + ";font-family:" + fam + ";font-weight:" + peso + ";font-size:25px;line-height:46px;" +
                       "letter-spacing:0.08em;white-space:nowrap");
  var ponto = div(tag, "width:13px;height:13px;border-radius:50%;background:" + sobre);
  tag.appendChild(doc.createTextNode("AO VIVO"));

  // a saída: o vídeo dela, na foto (o mesmo enquadramento), ganha cor e abre até a tela inteira
  var sx = F.x + tx, sy = F.y + ty;
  var janela = "inset(" + F.y + "px " + (W - F.x - F.w) + "px " + (H - F.y - F.h) + "px " + F.x + "px)";
  var saida = div(el, CHEIA + "overflow:hidden;opacity:0;clip-path:" + janela);
  orig.style.cssText = CHEIA + "object-fit:cover;transform-origin:0 0;transform:translate(" + sx.toFixed(1) + "px," + sy.toFixed(1) + "px) scale(" + s.toFixed(4) + ")";
  saida.appendChild(orig);

  // o movimento. A prensa: a página bate um tiquinho maior e assenta, com um tranco
  var k = T.k;
  tl.fromTo(pagina, {scale: PRENSA[0]}, {scale: 1, duration: PRENSA[1] * QD, ease: "power2.out", immediateRender: false}, at(0));
  tl.to(pagina, {keyframes: [{y: 0, duration: 2 * QD}, {y: TREME[0], duration: QD, ease: "none"}, {y: TREME[1], duration: QD, ease: "none"},
                             {y: 0, duration: QD, ease: "none"}]}, at(0));
  // a linha fina se imprime: cada palavra cai borrada de tinta e seca
  fina.forEach(function (w, n) {
    if (w[1] <= QD) return;
    var t = Math.min(w[1], T.fim - QD);
    tl.fromTo(palavras[n], {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(t));
    tl.fromTo(palavras[n], {scale: MOLHADA[1], filter: "blur(" + MOLHADA[0] + "px)"}, {scale: 1, filter: "blur(0px)", duration: MOLHADA[2] * QD,
              ease: "power2.out", immediateRender: false}, at(t));
  });
  // o pontinho do AO VIVO pisca
  for (var b = PISCA / 2; b + 0.2 < T.cor; b += PISCA) {
    tl.fromTo(ponto, {opacity: 1}, {opacity: 0.15, duration: 0.08, ease: "none", immediateRender: false}, at(b));
    tl.fromTo(ponto, {opacity: 0.15}, {opacity: 1, duration: 0.08, ease: "none", immediateRender: false}, at(b + PISCA / 2));
  }
  // a foto ganha cor, abre até a tela inteira (caindo no vídeo dela do jeito que ele é) e a página chega perto
  tl.fromTo(saida, {opacity: 0}, {opacity: 1, duration: T.abre - T.cor, ease: "power1.inOut", immediateRender: false}, at(T.cor));
  tl.fromTo(saida, {clipPath: janela}, {clipPath: "inset(0px 0px 0px 0px)", duration: T.fim - T.abre, ease: "power2.inOut", immediateRender: false}, at(T.abre));
  tl.fromTo(orig, {x: sx, y: sy, scale: s, transformOrigin: "0 0"}, {x: 0, y: 0, scale: 1, duration: T.fim - T.abre, ease: "power2.inOut",
            immediateRender: false}, at(T.abre));
  tl.fromTo(folha, {scale: 1}, {scale: EMPURRA, duration: T.fim - T.abre, ease: "power2.in", immediateRender: false}, at(T.abre));
};
})();
