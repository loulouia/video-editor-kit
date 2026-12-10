/* Pilha na cabeça (Amanda, 2026-12-05; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). Plaquinhas
   com as palavras dela caem do alto, uma de cada vez, e pousam de verdade em cima dela: na cabeça (empilhando) e nos
   ombros (acompanhando a inclinação do ombro). A pilha anda junto com ela quadro a quadro; cada plaquinha que chega quica,
   assenta e faz as de baixo afundarem um tiquinho. Perto do corte a pilha desaba: a torre da cabeça escorrega pela cabeça
   pro lado com mais espaço e cai, e as dos ombros despencam. Nada passa na frente do rosto dela; tudo sai da tela antes do
   corte.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o próprio vídeo dela (classe "original") e o
   contorno de cima dela quadro a quadro (p._contorno: [[t, [y por faixa de 20 px]]], medido no recorte), com o rosto
   (p._rosto) pro tamanho das plaquinhas. As posições são contadas aqui, uma vez, quadro a quadro (sem sorteio: sai igual
   toda vez). Sons: um toque por plaquinha que pousa e a queda da pilha (nesta pasta; o motor põe no vídeo pelo
   EFEITOS_SONS, só pela duração do quadro, então a prévia e o vídeo batem).
   params: texto (as etiquetas, separadas por vírgula), fonte (o motor manda _familia e _peso), cor (a plaquinha), letra (a
   cor da letra), sons. Só tl.set na `tl`, um por quadro e por plaquinha.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var MAX = 10;                 // plaquinhas, no máximo
  var ROSTO_REF = 400;          // px: a largura de rosto (a do mapa do rosto, com o cabelo dos lados) em que os tamanhos abaixo valem
  var PLACA = {alt: 60, min: 140, letra: 34, folga: 48, raio: 11, beirada: 5, borda: 2.5};
                                // px: altura, largura mínima, tamanho da letra, folga dos lados, canto, a beirada de
                                // baixo mais escura (como uma tecla) e o contorno
  var TOPO = 0.12;              // fração da tela: a área segura do Instagram em cima (a torre não passa dela)
  var OMBRO = 0.7;              // alturas de rosto abaixo do topo da cabeça: onde começa o ombro (medido no contorno dela)
  var INCLINA = 36;             // graus: a plaquinha no ombro inclina com ele, até isso
  var OMBRO_MAX = 0.72;         // fração da tela: ombro mais baixo que isso (perto da legenda) não segura plaquinha
  var ORDEM = "CLRCLCRCLR";     // onde cada uma pousa: C cabeça, L ombro da esquerda, R ombro da direita
  var PRIMEIRA = 0.35;          // s: a primeira pousa isso depois do começo do quadro
  var INTERVALO = [0.16, 0.34]; // s: o menor e o maior tempo entre duas plaquinhas
  var DESABA = 0.85;            // s antes do corte: a pilha desaba (todas saem da tela antes do corte)
  var ASSENTA = 0.35;           // s: a última pousa isso antes de a pilha desabar
  var CURTO = 1.6;              // s: quadro mais curto que isso: todos os tempos encolhem juntos (e a queda acelera)
  var GRAVIDADE = [10500, 13000];   // px/s² (no rosto de referência): na queda de cada uma e depois que a pilha desaba
  var QUIQUE = [14, 4];         // px: o primeiro e o segundo pulinho ao pousar
  var AFUNDA = 4;               // px: as de baixo afundam quando uma nova pousa
  var W = 1080, H = 1920, QD = 1 / 30, PASSO = 1 / 240;

  function rnd(i) { var x = Math.sin(i * 12.9898 + 4.1) * 43758.5453; return x - Math.floor(x); }   // fixo: sai igual toda vez
  function etiquetas(p) {
    return String(p.texto || "").split(",").map(function (s) { return s.replace(/\s+/g, " ").trim(); }).filter(Boolean).slice(0, MAX);
  }
  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro); S < 1 = quadro curto, tudo encolhe
  function tempos(n, duracao) {
    var S = Math.min(1, duracao / CURTO), primeira = PRIMEIRA * S, solta = duracao - DESABA * S, ult = solta - ASSENTA * S;
    var passo = n > 1 ? Math.max(INTERVALO[0] * S, Math.min(INTERVALO[1] * S, (ult - primeira) / (n - 1))) : 0;
    var t = [];
    for (var i = 0; i < n && primeira + i * passo <= ult + 1e-6; i++) t.push(primeira + i * passo);
    return {pousa: t, solta: solta, S: S};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["pilha-cabeca"] = function (p, inicio, duracao) {
    var T = tempos(etiquetas(p).length, duracao);
    return T.pousa.map(function (t) { return [inicio + t, "toque.wav"]; }).concat(T.pousa.length ? [[inicio + T.solta, "cai.wav"]] : []);
  };

window.EFEITOS["pilha-cabeca"] = function (el, p, inicio, duracao, tl) {
  var orig = el.querySelector(".original"), doc = el.ownerDocument;
  ["sala", "voce"].forEach(function (c) { var v = el.querySelector("." + c); if (v) v.style.opacity = 0; });
  var CH = (p._contorno || []).filter(function (c) { return c && c[1] && c[1].length; });
  var E = etiquetas(p); if (!orig || !CH.length || !E.length) return;
  var T = tempos(E.length, duracao); E = E.slice(0, T.pousa.length);
  orig.style.cssText = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;object-fit:cover;";

  // o contorno de cima dela no tempo t (s do quadro), entre duas medidas: a linha mais alta dela em [x0, x1]
  var NB = CH[0][1].length, FX = W / NB;
  function linha(t) {
    var k = 0; while (k + 1 < CH.length && CH[k + 1][0] <= t) k++;
    var a = CH[k], b = CH[Math.min(k + 1, CH.length - 1)], u = b[0] > a[0] ? Math.max(0, Math.min(1, (t - a[0]) / (b[0] - a[0]))) : 0;
    return a[1].map(function (y, j) { return (y + (b[1][j] - y) * u) * H; });
  }
  function chao(L, x0, x1) {
    var m = H + 600;
    for (var j = Math.max(0, Math.floor(x0 / FX)); j <= Math.min(NB - 1, Math.floor(x1 / FX)); j++) m = Math.min(m, L[j] >= H - 1 ? H + 600 : L[j]);
    return m;
  }
  function cabeca(L) {        // o meio e o topo da cabeça: as faixas a até 4% da tela do ponto mais alto
    var top = Math.min.apply(null, L), s = 0, n = 0;
    L.forEach(function (y, j) { if (y < top + 0.04 * H) { s += (j + 0.5) * FX; n++; } });
    return {x: s / n, top: top};
  }
  // o tamanho: pela largura do rosto (o mapa do rosto); a plaquinha cabe a etiqueta mais longa
  var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0; });
  var fw = rs.length ? rs.map(function (x) { return 2 * x[3] * W; }).sort(function (a, b) { return a - b; })[rs.length >> 1] : ROSTO_REF;
  var fh = rs.length ? rs.map(function (x) { return 2 * x[4] * H; }).sort(function (a, b) { return a - b; })[rs.length >> 1] : 1.3 * fw;
  var K = Math.max(0.55, Math.min(1.6, fw / ROSTO_REF));
  var h = PLACA.alt * K, fs = PLACA.letra * K, maior = Math.max.apply(null, E.map(function (s) { return Array.from(s).length; }));
  var w = Math.max(PLACA.min * K, 0.64 * fs * maior + PLACA.folga * K);

  // onde cada uma pousa: a cabeça até a área segura em cima; o resto nos ombros (se o ombro estiver na tela e alto)
  var L0 = linha(T.pousa[0]), C0 = cabeca(L0), cabem = Math.max(1, Math.floor((C0.top - TOPO * H) / h));
  // o ombro de cada lado: do meio da cabeça pra fora, o primeiro lugar em que a plaquinha inteira fica sobre ela na
  // altura do ombro (nada do cabelo ou da cabeça embaixo dela), dentro da tela e acima da legenda
  var ombro = {}, nivel = C0.top + OMBRO * fh;
  [-1, 1].forEach(function (sd) {
    for (var x = C0.x + sd * w / 2; x - w / 2 >= 12 * K && x + w / 2 <= W - 12 * K; x += sd * FX / 2) {
      var ok = true;
      for (var j = Math.floor((x - w / 2) / FX); j <= Math.floor((x + w / 2) / FX); j++)
        if (!(L0[j] >= nivel && L0[j] < OMBRO_MAX * H)) { ok = false; break; }
      if (ok) { ombro[sd] = x - C0.x; break; }
    }
  });
  var lados = [-1, 1].filter(function (sd) { return ombro[sd] !== undefined; });
  // onde cada uma pousa. A que não cabe mais (a torre já na área segura e sem ombro livre) pousa no alto da torre e
  // escorrega por ela pro lado, caindo (como no "mais uma" que transborda); nenhuma fica de fora e os sons batem
  var naCabeca = 0, pilhas = {C: [], L: [], R: []}, lado = C0.x <= W / 2 ? 1 : -1;
  var alvo = E.map(function (s, i) {
    var c = ORDEM[i % ORDEM.length], sobra = false;
    if (c !== "C" && lados.indexOf(c === "L" ? -1 : 1) < 0) c = lados.length ? (lados[0] < 0 ? "L" : "R") : "C";
    if (c === "C" && naCabeca >= cabem) {             // a cabeça cheia: o ombro com menos plaquinhas
      if (lados.length) c = lados.length > 1 ? (pilhas.L.length <= pilhas.R.length ? "L" : "R") : (lados[0] < 0 ? "L" : "R"); else sobra = true;
    }
    if (c === "C" && !sobra) naCabeca++;
    if (!sobra) pilhas[c].push(i);
    return {pilha: c, sobra: sobra, nivel: sobra ? naCabeca : pilhas[c].length - 1,
            dx: c === "C" ? (rnd(i) - 0.5) * 0.12 * fw : (rnd(i) - 0.5) * 0.18 * fw,
            giro0: (rnd(i * 3 + 1) - 0.5) * 0.14, giro: (rnd(i * 7 + 2) - 0.5) * 0.06};
  });

  // onde a plaquinha de baixo de uma pilha se apoia, em x: o ângulo pelo contorno nas duas pontas dela e a altura em que
  // nenhum ponto do contorno embaixo dela fura a beirada de baixo
  function apoio(L, x, fator) {
    x = Math.max(w / 2 + 12 * K, Math.min(W - w / 2 - 12 * K, x));     // a plaquinha inteira na tela
    var j0 = Math.max(0, Math.floor((x - w / 2) / FX)), j1 = Math.min(NB - 1, Math.floor((x + w / 2) / FX)), js = [];
    for (var j = j0; j <= j1; j++) if (L[j] < H - 1) js.push(j);
    if (!js.length) return {x: x, sob: H + 600, ang: 0};
    var lim = INCLINA * Math.PI / 180, a = js[0], b = js[js.length - 1];
    var ang = b > a ? Math.max(-lim, Math.min(lim, fator * Math.atan2(L[b] - L[a], (b - a) * FX))) : 0, tg = Math.tan(ang);
    var sob = Math.min.apply(null, js.map(function (j) { return L[j] - tg * ((j + 0.5) * FX - x); }));
    return {x: x, sob: sob, ang: ang};
  }
  // o pé de cada pilha no tempo t: a da cabeça pelo contorno de agora; a de um ombro medida quando a primeira pousa e
  // depois andando com a cabeça dela (uma mão que sobe perto do ombro nunca carrega a pilha)
  var pe = {};
  function base(pilha, t) {
    var L = linha(t), C = cabeca(L), b = alvo[pilhas[pilha][0]];
    if (pilha === "C") return apoio(L, C.x + b.dx, 0.5);
    if (!pe[pilha]) {
      var tr = T.pousa[pilhas[pilha][0]], Lr = linha(tr), Cr = cabeca(Lr);
      pe[pilha] = {C: Cr, a: apoio(Lr, Cr.x + ombro[pilha === "L" ? -1 : 1] + 0.3 * b.dx, 1)};
    }
    var o = pe[pilha];
    return {x: o.a.x + C.x - o.C.x, sob: o.a.sob + C.top - o.C.top, ang: o.a.ang};
  }
  // a pose de uma plaquinha em pé na pilha no tempo t: em cima do pé, pelo lado de dentro da inclinação
  function deitada(a, t) {
    var b = alvoBase(a), B = base(a.pilha, t), xs = a === b ? 0 : 0.35 * a.dx;   // as de cima, um tiquinho fora do prumo
    var afunda = 0;
    pilhas[a.pilha].forEach(function (j) {            // a que pousa por cima empurra as de baixo um tiquinho
      var d = (t - T.pousa[j]) / T.S; if (alvo[j].nivel > a.nivel && d > 0 && d < 0.14) afunda += AFUNDA * K * Math.sin(Math.PI * d / 0.14);
    });
    var d = h / 2 + a.nivel * h, sob = B.sob + 3 * K + afunda;
    var x = Math.max(w / 2 + 6 * K, Math.min(W - w / 2 - 6 * K, B.x + xs + Math.sin(B.ang) * d));   // a pilha inteira na tela
    return {x: x, y: sob - Math.cos(B.ang) * d, a: B.ang + a.giro};
  }
  function alvoBase(a) { return alvo[pilhas[a.pilha][0]]; }

  // as poses quadro a quadro: cai (gravidade), pousa com quique e anda com ela; solta (a sobra logo depois de pousar,
  // todas quando a pilha desaba), cai de verdade, contada a 240 por s: a cabeça segura a torre enquanto ela está em
  // cima, e a sobra escorrega pelo alto da torre
  var g = GRAVIDADE[0] * K / (T.S * T.S), gq = GRAVIDADE[1] * K / (T.S * T.S), nq = Math.round(duracao * 30);
  var poses = E.map(function () { return []; }), solto = E.map(function () { return null; });
  function solta(a, i, t0) {
    var q = deitada(a, t0), r = rnd(i * 5 + 3), sd = a.pilha === "L" ? -1 : 1;
    var v = a.sobra ? [lado * 650 * K, -120 * K, lado * 5]
          : a.pilha === "C" ? [lado * (900 + 210 * a.nivel + 90 * r) * K, -(240 + 60 * a.nivel) * K, lado * (4 + 2.6 * a.nivel + 2 * r)]
          : [sd * (40 + 220 * r) * K, 0, sd * (3 + 8 * r)];
    return {t: t0, x: q.x, y: q.y, a: q.a, vx: v[0] / T.S, vy: v[1] / T.S, va: v[2] / T.S, C: a.pilha === "C", sobra: a.sobra};
  }
  for (var f = 0; f <= nq; f++) {
    var t = f / 30;
    alvo.forEach(function (a, i) {
      var tp = T.pousa[i], o;
      var t0 = a.sobra ? Math.min(tp + 0.05 * T.S, T.solta) : T.solta;
      if (!solto[i] && t >= t0 && tp <= T.solta) solto[i] = solta(a, i, t0);
      if (solto[i]) o = {x: solto[i].x, y: solto[i].y, a: solto[i].a};
      else {
        var q = deitada(a, Math.max(t, tp));
        if (t < tp) {                                     // caindo do alto, reto, girando um tiquinho
          var fy = 0.5 * g * (tp - t) * (tp - t);
          o = q.y - fy < -h ? null : {x: q.x, y: q.y - fy, a: q.a + a.giro0 * (tp - t) / (0.3 * T.S)};
        } else {                                          // pousou: dois pulinhos e assenta
          var d = (t - tp) / T.S, pulo = d < 0.12 ? QUIQUE[0] * Math.sin(Math.PI * d / 0.12) : d < 0.2 ? QUIQUE[1] * Math.sin(Math.PI * (d - 0.12) / 0.08) : 0;
          o = {x: q.x, y: q.y - pulo * K, a: q.a + a.giro0 * Math.exp(-d / 0.08) * Math.cos(25 * d)};
        }
      }
      poses[i].push(o && o.y < H + h && o.x > -w && o.x < W + w ? o : null);
    });
    solto.forEach(function (s) {                          // até o próximo quadro
      if (!s) return;
      for (; s.t + PASSO <= t + QD + 1e-9; s.t += PASSO) {
        var L = linha(Math.min(s.t, duracao)), C = cabeca(L), mc = 0, piso = null;
        L.forEach(function (y, j) { if (y < C.top + 0.18 * H) mc = Math.max(mc, Math.abs((j + 0.5) * FX - C.x)); });
        s.vy += gq * PASSO; s.x += s.vx * PASSO; s.y += s.vy * PASSO; s.a += s.va * PASSO;
        if (s.sobra && s.t < T.solta && pilhas.C.length) {   // o alto da torre
          var topo = deitada(alvo[pilhas.C[pilhas.C.length - 1]], s.t);
          if (Math.abs(s.x - topo.x) < 0.9 * w) piso = topo.y - h;
        }
        if (piso === null && s.C && Math.abs(s.x - C.x) < mc + w / 2) piso = chao(L, s.x - w / 2, s.x + w / 2) - h / 2;
        if (piso !== null && s.y > piso) { s.y = piso; s.vy = Math.min(0, s.vy); s.vx *= 0.995; }
      }
    });
  }

  // as plaquinhas: a cor da placa, a beirada de baixo mais escura, o contorno e a letra
  var cor = /^#[0-9A-Fa-f]{6}$/.test(p.cor || "") ? p.cor : "#F4EFE6", letra = /^#[0-9A-Fa-f]{6}$/.test(p.letra || "") ? p.letra : "#1F3B2D";
  var fam = p._familia ? '"' + p._familia + '", sans-serif' : "sans-serif";
  E.forEach(function (s, i) {
    var d = doc.createElement("div");
    d.style.cssText = "position:absolute;left:0;top:0;width:" + w.toFixed(1) + "px;height:" + h.toFixed(1) + "px;box-sizing:border-box;border-radius:" +
      (PLACA.raio * K).toFixed(1) + "px;background:" + cor + ";border:" + (PLACA.borda * K).toFixed(1) + "px solid " + letra + ";box-shadow:inset 0 -" +
      (PLACA.beirada * K).toFixed(1) + "px 0 rgba(0,0,0,.16), 0 " + (3 * K).toFixed(1) + "px " + (5 * K).toFixed(1) + "px rgba(0,0,0,.38);" +
      "display:flex;align-items:center;justify-content:center;padding-bottom:" + (PLACA.beirada * K * 0.6).toFixed(1) + "px;color:" + letra +
      ";font-family:" + fam + ";font-weight:" + (p._peso || 700) + ";font-size:" + fs.toFixed(1) + "px;letter-spacing:-.01em;white-space:nowrap;opacity:0;" +
      "will-change:transform";
    d.textContent = s;
    el.appendChild(d);
    var antes = null;
    poses[i].forEach(function (o, f) {
      var v = o ? {x: +(o.x - w / 2).toFixed(1), y: +(o.y - h / 2).toFixed(1), rotation: +(o.a * 180 / Math.PI).toFixed(2), opacity: 1}
                : {x: 0, y: -2 * h, rotation: 0, opacity: 0};
      if (antes && antes.x === v.x && antes.y === v.y && antes.rotation === v.rotation && antes.opacity === v.opacity) return;
      if (!antes && !o) { antes = v; return; }        // invisível desde o começo: nada a fazer
      tl.set(d, v, inicio + f / 30);
      antes = v;
    });
  });
};
})();
