/* Legenda gigante (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). A
   legenda toma conta do quadro: no corte uma placa do tamanho da legenda sobe de trás dela e cresce enorme acima da cabeça
   com a 1ª parte da frase; embaixo dela a 2ª parte abre numa placa na cor de destaque (a gigante dá um tranquinho), as
   palavras do meio pulam em plaquinhas no peito dela, e a última palavra bate numa placa na cor de destaque, com a pilha
   inteira sentindo o golpe. Perto do corte cada placa se dobra, de cima pra baixo, 1 quadro antes do corte.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original") e ela recortada ("voce",
   por cima das placas de cima: a cabeça dela passa na frente quando falta lugar, nunca o contrário); e p._palavras (cada
   parte entra na hora em que ela fala a 1ª palavra dela), p._legenda (o tamanho e o lugar da legenda de verdade),
   p._cabeca (o topo da cabeça, medido no recorte: as placas de cima cabem entre a área segura e ela), p._ligacao (uma
   linha nunca termina numa palavra de ligação) e p._rosto (o queixo: as placas de baixo ficam sempre abaixo dele). A
   legenda de verdade some no quadro (catálogo -> "tapa_legenda"): as placas levam a fala.
   Sons: a placa crescendo (no corte), a batida da última palavra e as placas se dobrando (nesta pasta; o motor põe no
   vídeo pelo EFEITOS_SONS, só pela duração do quadro, então a prévia e o vídeo batem: por isso a gigante entra no corte
   e a batida cai num tempo fixo do fim do quadro).
   params: texto (a frase: a 1ª parte vira a gigante, a 2ª a linha de destaque, as do meio as plaquinhas e a última
   palavra a batida), fonte (o motor manda _familia e _peso), placa (a cor das placas), letra (a cor das letras),
   destaque (a linha e a batida; de fábrica o destaque do vídeo), sons.
   As letras são medidas quando cada placa entra, com a fonte já carregada (o tamanho que cabe na largura). Só tweens na
   `tl`. Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var LETRAS = {grande: 10, linha: 14};
                                // letras, no máximo, na placa gigante e na linha de destaque (palavra maior fica sozinha)
  var GRANDE = {letra: 236, alt: 1.06, x: 66, larg: 900, espaco: -0.035};
                                // a placa gigante: px da letra, altura da placa (em), a margem da esquerda, a largura
                                // máxima (px) e o espaço entre as letras (em)
  var LINHA = {letra: 214, alt: 1.12, x: 66, larg: 880, espaco: -0.02};
                                // a linha de destaque embaixo dela, encostada na direita (escada com a gigante)
  var SOBRE = 0.05;             // em da gigante: a linha de destaque sobe isso por cima da gigante (as duas encostadas)
  var ENTRA = 0.5;              // da altura da placa mais baixa de cima, isso pode ficar atrás da cabeça dela
  var MENOR = 0.42;             // as placas de cima encolhem até isso pra caber; menos lugar que isso, a cabeça passa na frente
  var TOPO = 0.12, FOLGA = 8;   // fração da tela: a área segura do Instagram em cima; e px de folga abaixo dela
  var CHIPS = {letra: 74, alt: 1.387, lado: 0.32, vao: 10, max: 5, espaco: -0.01};
                                // as plaquinhas das palavras do meio: px da letra, altura (em), margem (em), px entre
                                // elas, quantas no máximo e o espaço entre as letras
  var BATIDA = {letra: 206, alt: 1.12, giro: -2, espaco: -0.02};
                                // a placa da batida: px da letra, altura (em), o giro em que ela assenta (graus)
  var BAIXO = {x: 56, larg: 864, vao: 14, queixo: 60, fundo: 0.8};
                                // as placas de baixo: margem da esquerda e largura máxima (longe dos ícones do Instagram),
                                // px entre as plaquinhas e a batida, px abaixo do queixo e a linha (fração da tela) que
                                // elas não passam
  var MAIUSCULAS = true;        // a gigante e as plaquinhas em maiúsculas (a linha e a batida como ela escreveu)
  var T0 = {linha: 0.4, chip: 0.12, adianta: 0.04};
                                // s: a linha entra no mínimo isso depois da gigante; o mínimo entre duas plaquinhas; e cada
                                // parte entra isso antes da palavra dela
  var BATE = 0.95;              // s antes do corte: a batida da última palavra
  var SAI = 0.3;                // s antes do corte: as placas começam a se dobrar (somem 1 quadro antes do corte)
  var CURTO = 2.6;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, H = 1920, QD = 1 / 30;

  // os tempos fixos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.max(0.12, Math.min(1, duracao / CURTO)), fim = Math.max(4 * QD, duracao - QD);
    var sai = Math.max(3 * QD, fim - SAI * k), bate = Math.max(2 * QD, Math.min(duracao - BATE * k, sai - 0.25 * k));
    return {k: k, fim: fim, sai: sai, bate: bate};
  }
  function palavras(t) { return String(t || "").replace(/\s+/g, " ").trim().split(" ").filter(Boolean); }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["legenda-gigante"] = function (p, inicio, duracao) {
    var T = tempos(duracao), n = palavras((p || {}).texto).length, s = [[inicio, "cresce.wav"]];
    if (!n || n >= 3) s.push([inicio + T.bate, "batida.wav"]);
    s.push([inicio + T.sai, "fecha.wav"]);
    return s;
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function lum(c) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function contraste(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function sem(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9%$&]/g, ""); }

  // a frase nas partes: a última palavra (com 3 ou mais) vira a batida; o começo, a gigante (até LETRAS.grande letras);
  // o que vem depois, a linha de destaque (até LETRAS.linha); o resto, as plaquinhas. Nenhuma parte termina numa palavra
  // de ligação (ela passa pra parte seguinte), e a batida nunca é uma
  function partes(p) {
    var lig = {}, ws = palavras(p.texto);
    if (!ws.length) ws = palavras((p._palavras || []).map(function (w) { return w[0]; }).join(" "));
    ws = ws.map(function (w) { return w.replace(/[,;:]+$/, ""); }).filter(Boolean);
    (p._ligacao || []).forEach(function (w) { lig[sem(w)] = 1; });
    var R = {grande: [], linha: [], chips: [], bate: null};
    if (!ws.length) return R;
    if (ws.length >= 3) { while (ws.length > 3 && lig[sem(ws[ws.length - 1])]) ws.pop(); R.bate = ws.pop(); }
    function pega(max) {
      var out = [];
      while (ws.length && (!out.length || out.concat([ws[0]]).join(" ").length <= max)) out.push(ws.shift());
      while (out.length > 1 && lig[sem(out[out.length - 1])]) ws.unshift(out.pop());
      return out;
    }
    R.grande = pega(LETRAS.grande);
    if (ws.length) R.linha = pega(LETRAS.linha);
    R.chips = ws.slice(0, CHIPS.max);
    return R;
  }
  // a hora de cada parte que entra na fala (s do quadro): a 1ª palavra dela na fala, em ordem; sem achar, no meio do
  // caminho; tudo entre "ini" e "ult" (quadro curto: encolhe junto)
  function horas(p, grupos, ini, ult, k) {
    var falas = p._palavras || [], j0 = 0, t = [];
    grupos.forEach(function (g) {
      var achou = null;
      for (var j = j0; j < Math.min(falas.length, j0 + 10); j++) if (sem(falas[j][0]) === sem(g[0])) { achou = j; break; }
      if (achou !== null) { t.push(falas[achou][1] - T0.adianta); j0 = achou + g.length; } else t.push(null);
    });
    for (var i = 0; i < t.length; i++) {
      if (t[i] === null) {
        var ant = i ? t[i - 1] : ini, prox = ult, d = t.length - i;
        for (var j = i + 1; j < t.length; j++) if (t[j] !== null) { prox = t[j]; d = j - i + 1; break; }
        t[i] = ant + (prox - ant) / (i ? d : d + 1);
      }
      t[i] = Math.max(t[i], ini, i ? t[i - 1] + T0.chip * k : 0);
    }
    var fimL = t.length ? t[t.length - 1] : 0;
    if (fimL > ult) t = t.map(function (x) { return ini + (x - ini) * (ult - ini) / Math.max(1e-3, fimL - ini); });
    return t;
  }

window.EFEITOS["legenda-gigante"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig) return;
  var R = partes(p); if (!R.grande.length) return;
  var T = tempos(duracao), k = T.k, at = function (t) { return inicio + t; };
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  if (sala) sala.style.opacity = 0;
  orig.style.cssText = CHEIA + "object-fit:cover;";

  // as cores: a gigante e as plaquinhas com a letra na placa; a linha de destaque na placa (ou na letra, quando o
  // destaque é escuro e some na placa); a batida na placa de destaque, com a letra que lê melhor nela
  var LG = p._legenda || {};
  var placa = hex(p.placa, "#141414"), letra = hex(p.letra, "#FFFFFF"), dest = hex(p.destaque, "#FFFFFF");
  var fundoLinha = contraste(dest, placa) >= contraste(dest, letra) ? placa : letra;
  var sobreDest = contraste(letra, dest) >= contraste(placa, dest) ? letra : placa;
  var famN = p._familia || LG.familia || "sans-serif", fam = '"' + famN + '", sans-serif', peso = p._peso || LG.peso || 800;
  if (doc.fonts && doc.fonts.load) doc.fonts.load(peso + " 100px " + fam).catch(function () {});
  var tG = R.grande.join(" "), tL = R.linha.join(" "), tB = R.bate || "";
  var tC = R.chips.slice();
  if (MAIUSCULAS) { tG = tG.toUpperCase(); tC = tC.map(function (w) { return w.toUpperCase(); }); }

  // o rosto ao longo do quadro: o queixo mais baixo, o meio do rosto e o topo da cabeça (medido no recorte)
  var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  var queixo = rs.length ? Math.max.apply(null, rs.map(function (x) { return (x[2] + x[4]) * H; })) : 0.45 * H;
  var meioX = rs.length ? rs.reduce(function (a, x) { return a + x[1]; }, 0) / rs.length * W : W / 2;
  var cab = (p._cabeca > 0 ? p._cabeca : rs.length ? Math.min.apply(null, rs.map(function (x) { return x[2] - x[4]; })) : 0.3) * H;

  // ---- as placas de cima (a gigante e a linha), no espaço entre a área segura e a cabeça: encolhem juntas pra caber
  var topo = TOPO * H + FOLGA, temL = !!tL;
  var hG1 = GRANDE.alt * GRANDE.letra, hL1 = LINHA.alt * LINHA.letra, sob1 = SOBRE * GRANDE.letra;
  var precisa = temL ? hG1 + hL1 - sob1 - ENTRA * hL1 : hG1 * (1 - ENTRA);
  var kc = Math.max(MENOR, Math.min(1, (cab - topo) / precisa));
  var fG = GRANDE.letra * kc, fL = LINHA.letra * kc, hG = GRANDE.alt * fG, hL = LINHA.alt * fL;
  var y0 = Math.max(topo, cab - precisa * kc);                 // o topo da gigante: as placas pousam na cabeça
  var yL = y0 + hG - SOBRE * fG;

  // ---- as placas de baixo (as plaquinhas e a batida), no lugar da legenda, sempre abaixo do queixo
  var temC = tC.length > 0, temB = !!tB;
  var hC1 = CHIPS.alt * CHIPS.letra, hB1 = BATIDA.alt * BATIDA.letra;
  var alto1 = (temC ? hC1 : 0) + (temC && temB ? BAIXO.vao : 0) + (temB ? hB1 : 0);
  var min = queixo + BAIXO.queixo, max = BAIXO.fundo * H;
  var kb = alto1 ? Math.max(0.5, Math.min(1, (max - min) / alto1)) : 1, alto = alto1 * kb;
  var centro = (LG.centro > 0 ? LG.centro : 0.67) * H;
  var yb = Math.max(min, Math.min(max - alto, centro - alto / 2));
  var fC = CHIPS.letra * kb, hC = CHIPS.alt * fC, fB = BATIDA.letra * kb, hB = BATIDA.alt * fB;
  var yC = yb, yB = yb + (temC ? hC + BAIXO.vao * kb : 0);

  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
  var LETRA = "white-space:nowrap;font-family:" + fam + ";font-weight:" + peso + ";";
  // uma placa: o lugar (que encolhe pra caber na largura, pela borda de onde ela cresce) > a placa que mexe > as letras
  function placaEm(pai, o) {
    var lugar = div(pai, "position:absolute;" + (o.dir ? "right:" + o.x : "left:" + o.x) + "px;top:" + o.y.toFixed(1) + "px;height:" + o.h.toFixed(1) +
                          "px;transform-origin:" + (o.dir ? "100%" : "0") + " 50%");
    var mexe = div(lugar, "height:100%;box-sizing:border-box;padding:0 " + o.lado + "em;background:" + o.fundo + ";border-radius:" + (0.06 * o.f).toFixed(1) +
                          "px;box-shadow:0 10px 28px rgba(0,0,0,.22);opacity:0;" + LETRA + "font-size:" + o.f.toFixed(1) + "px;line-height:" + o.h.toFixed(1) +
                          "px;letter-spacing:" + o.espaco + "em;color:" + o.cor + ";transform-origin:" + (o.origem || "50% 50%"));
    var txt = div(mexe, "display:inline-block");
    txt.textContent = o.texto;
    return {lugar: lugar, mexe: mexe, txt: txt};
  }

  // ---- a pilha: o vídeo dela, as placas de cima, ela por cima, e na frente as placas de baixo
  var cima = div(el, CHEIA + "pointer-events:none");
  var G = placaEm(cima, {x: GRANDE.x, y: y0, h: hG, f: fG, lado: 0.14, fundo: placa, cor: letra, espaco: GRANDE.espaco, texto: tG});
  var L = temL ? placaEm(cima, {dir: true, x: LINHA.x, y: yL, h: hL, f: fL, lado: 0.17, fundo: fundoLinha, cor: dest, espaco: LINHA.espaco, texto: tL}) : null;
  if (voce) { voce.style.cssText = CHEIA + "object-fit:cover;"; el.appendChild(voce); }
  var baixo = div(el, CHEIA + "pointer-events:none");
  var fila = null, C = [];
  if (temC) {
    fila = div(baixo, "position:absolute;left:" + BAIXO.x + "px;top:" + yC.toFixed(1) + "px;height:" + hC.toFixed(1) + "px;display:flex;gap:" +
                      (CHIPS.vao * kb).toFixed(1) + "px;transform-origin:0 50%");
    C = tC.map(function (w) {
      var c = div(fila, "flex:none;height:100%;padding:0 " + CHIPS.lado + "em;background:" + placa + ";border-radius:" + (0.1 * fC).toFixed(1) +
                        "px;box-shadow:0 8px 20px rgba(0,0,0,.22);opacity:0;" + LETRA + "font-size:" + fC.toFixed(1) + "px;line-height:" + hC.toFixed(1) +
                        "px;letter-spacing:" + CHIPS.espaco + "em;color:" + letra + ";transform-origin:50% 100%");
      c.textContent = w;
      return c;
    });
  }
  var B = temB ? placaEm(baixo, {x: BAIXO.x, y: yB, h: hB, f: fB, lado: 0.2, fundo: dest, cor: sobreDest, espaco: BATIDA.espaco, texto: tB, origem: "30% 60%"}) : null;

  // ---- as medidas, quando cada placa entra (a fonte já carregou): quanto cada uma encolhe pra caber na largura
  var cv = doc.createElement("canvas"), cx = cv.getContext("2d"), M = null;
  function larg(t, f, esp, lado) { cx.font = peso + " " + f + "px " + fam; return cx.measureText(t).width + esp * f * Array.from(t).length + 2 * lado * f; }
  function m() {
    if (M && M.ok) return M;
    var ok = !doc.fonts || !doc.fonts.check || doc.fonts.check(peso + " 100px " + fam);
    var wG = larg(tG, fG, GRANDE.espaco, 0.14), wL = temL ? larg(tL, fL, LINHA.espaco, 0.17) : 1;
    var wC = temC ? tC.reduce(function (a, w) { return a + larg(w, fC, CHIPS.espaco, CHIPS.lado); }, 0) + CHIPS.vao * kb * (tC.length - 1) : 1;
    var wB = temB ? larg(tB, fB, BATIDA.espaco, 0.2) : 1;
    M = {ok: ok, wG: wG, eG: Math.min(1, GRANDE.larg / wG), eL: Math.min(1, LINHA.larg / wL), eC: Math.min(1, BAIXO.larg / wC), eB: Math.min(1, BAIXO.larg / wB)};
    return M;
  }

  // ---- as horas: a gigante no corte; a linha e as plaquinhas na fala; a batida num tempo fixo do fim (o som dela)
  var grupos = (temL ? [R.linha] : []).concat(R.chips.map(function (w) { return [w]; }));
  var ini = QD + T0.linha * k, ult = Math.max(ini, (temB ? T.bate - 0.15 * k : T.sai - 0.3 * k));
  var HS = horas(p, grupos, ini, ult, k), hL0 = temL ? HS[0] : null, hCs = HS.slice(temL ? 1 : 0);

  // a gigante: uma placa do tamanho da legenda sobe de trás dela (do meio do rosto) e cresce até o lugar, assentando de
  // um giro pequeno
  var s0 = Math.min(0.6, ((LG.px > 0 ? LG.px : 56) * 1.08 + 13) / hG);
  tl.fromTo(G.lugar, {scale: function () { return m().eG; }}, {scale: function () { return m().eG; }, duration: QD, ease: "none", immediateRender: false}, at(0));
  tl.fromTo(G.mexe, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(0));
  tl.fromTo(G.mexe, {scale: s0, x: function () { var e = m(); return (meioX - GRANDE.x - e.wG * e.eG / 2) / e.eG; },
                     y: function () { return (queixo - 0.5 * (queixo - cab) - y0 - hG / 2) / m().eG; }},
            {scale: 1, x: 0, y: 0, duration: 0.3 * k, ease: "expo.out", immediateRender: false}, at(0));
  tl.fromTo(G.mexe, {rotation: 4}, {rotation: 0, duration: 0.42 * k, ease: "back.out(2.2)", immediateRender: false}, at(0));

  // a linha de destaque: abre da direita, as letras sobem de dentro dela, e a gigante dá um tranquinho
  if (L) {
    tl.set(L.lugar, {scale: function () { return m().eL; }}, at(hL0));
    tl.fromTo(L.mexe, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(hL0));
    tl.fromTo(L.mexe, {clipPath: "inset(0% 0% 0% 100%)"}, {clipPath: "inset(0% 0% 0% 0%)", duration: 0.26 * k, ease: "expo.out", immediateRender: false}, at(hL0));
    tl.fromTo(L.txt, {yPercent: 100}, {yPercent: 0, duration: 0.34 * k, ease: "power4.out", immediateRender: false}, at(hL0 + 0.03 * k));
    if (hL0 > 0.32 * k + QD) tl.fromTo(G.mexe, {y: 0}, {y: -8 * kc, duration: 0.08 * k, ease: "power2.out", yoyo: true, repeat: 1, immediateRender: false}, at(hL0 + 0.04 * k));
  }
  // as plaquinhas: cada uma pula do pé na hora da palavra dela
  if (fila) tl.set(fila, {scale: function () { return m().eC; }}, at(hCs[0]));
  C.forEach(function (c, i) {
    tl.fromTo(c, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(hCs[i]));
    tl.fromTo(c, {scaleY: 0.2, scaleX: 0.85, y: 24 * kb}, {scaleY: 1, scaleX: 1, y: 0, duration: 0.24 * k, ease: "back.out(1.8)", immediateRender: false}, at(hCs[i]));
  });
  // a batida: a placa bate de grande e girada e assenta torta; a pilha toda sente o golpe
  if (B) {
    tl.set(B.lugar, {scale: function () { return m().eB; }}, at(T.bate));
    tl.fromTo(B.mexe, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(T.bate));
    tl.fromTo(B.mexe, {scale: 1.7, rotation: -7}, {scale: 1, rotation: BATIDA.giro, duration: 0.26 * k, ease: "power4.out", immediateRender: false}, at(T.bate));
    tl.fromTo([cima, baixo], {y: 0}, {y: 14 * kb, duration: 0.05 * k, ease: "power2.out", immediateRender: false}, at(T.bate + 0.07 * k));
    tl.to([cima, baixo], {y: 0, duration: 0.3 * k, ease: "back.out(3)"}, at(T.bate + 0.12 * k));
  }

  // ---- a saída: cada placa se dobra, de cima pra baixo, e some 1 quadro antes do corte
  var dobra = [G.mexe, L && L.mexe, C.length ? C : null, B && B.mexe].filter(Boolean);
  var d = Math.min(0.14, (T.fim - T.sai) * 0.6), passo = dobra.length > 1 ? Math.min(0.035, (T.fim - T.sai - d) / (dobra.length - 1)) : 0;
  dobra.forEach(function (e, i) {
    tl.fromTo(e, {scaleY: 1}, {scaleY: 0, duration: d, ease: "power3.in", immediateRender: false}, at(T.sai + i * passo));
  });
};
})();
