/* Salto no tempo (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). Um
   letreiro de documentário pula o tempo e o vídeo dela vira o vídeo que toca num celular. Logo depois do corte o vídeo
   dela encolhe pra tela de um celular, num fundo escuro; em cima dele, como num documentário, o contador do tempo corre
   quadro a quadro e o letreiro sobe linha por linha, em maiúsculas, com um traço na cor de destaque embaixo. Na tela do
   celular, um tocador simples: o tempo e a barra correndo com o quadro. Perto do corte o letreiro sai seco, a câmera
   empurra na direção do rosto dela e mergulha na tela do celular, até a tela inteira, um quadro antes do corte (igual ao
   vídeo dela: a saída não se vê). O rosto dela nunca é coberto: ela fala o tempo todo, dentro do celular.
   (2026-12-06, pedido dela: "mockup do celular ficou achatado e amador ... deu bug na lateral direita do vídeo": o celular
   agora tem a proporção de um iPhone de verdade (tela 9:19,5, cantos bem redondos, borda preta fina e igual, aro de metal
   fino, a ilha preta em cima, botões, reflexo e sombra) e o vídeo dela cobre a tela inteira, centrado no rosto, com um
   pouco de zoom pra a beirada escurecida do vídeo ficar fora da tela.)
   Como a tela é mais alta que o vídeo, o vídeo dentro dela é um pouco maior que a tela; nas pontas (no 1º e no último
   quadro) a tela passa da altura do vídeo e o vídeo fica do tamanho exato da tela inteira: começa e termina igual ao
   vídeo dela. O caminho é calculado quadro a quadro (a mesma conta em todo quadro).
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original": o que encolhe e o que
   volta no mergulho); e os dados do quadro: p._rosto (o meio da tela do celular e pra onde a câmera empurra) e p._legenda
   (a fonte e o destaque do vídeo). Sons: encolhe, linha e mergulho (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS,
   só pela duração do quadro).
   params: texto (o letreiro; até 3 linhas, quebradas sozinhas), fonte (o motor manda _familia e _peso), fundo (o fundo),
   cor (as letras e o aro de metal do celular), destaque (o contador, o traço e a barra; de fábrica, o destaque do vídeo), sons.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var MEIO_X = 497;              // px: o centro de tudo (o meio da área segura dos lados: de 91 a 904)
  var TOPO = 230, BASE = 1713;   // px: a área segura de cima e a de baixo (o letreiro e o celular ficam no meio delas)
  // o celular, desenhado do tamanho do vídeo (a tela tem a altura do vídeo, 1920) e encolhido
  var PROPORCAO = 19.5 / 9;      // a altura da tela sobre a largura (a de um iPhone)
  var BORDA = 40;                // px (desenho): a borda preta em volta da tela, igual nos 4 lados
  var ARO = 11;                  // px (desenho): o aro de metal em volta da borda
  var RAIO = 0.135;              // o canto da tela, em fração da largura dela (o do corpo acompanha a borda)
  var ILHA = {larg: 0.3, alt: 80, topo: 30};   // a ilha preta: a largura (fração da tela), a altura e a distância do alto (px do desenho)
  var BOTOES = [[-1, 0.17, 0.215], [-1, 0.27, 0.35], [-1, 0.375, 0.455], [1, 0.3, 0.44]];   // lado (-1 esq., 1 dir.), de e até (fração da altura)
  var REFLEXO = 0.07;            // a força do reflexo no vidro (0 = sem)
  var ZOOM = 1.1;                // o vídeo dentro da tela, um pouco maior: a beirada escurecida do vídeo fica fora
  var CELULAR_MAX = 0.47;        // a escala máxima do celular (a tela fica com uns 415 px de largura)
  var CONTADOR = {letra: 30, vao: 30, espaco: 0.14};   // px: o contador do tempo (00:00:SS:QQ), o vão até o letreiro e o espaço entre os algarismos (em letras)
  var LETREIRO = {letra: 104, larg: 760, linha: 1.0, letras: 10, espaco: 0.03};   // px: a letra maior, a largura máxima, a altura da linha, quantas letras numa linha e o espaço entre as letras
  var TRACO = {larg: 120, alt: 4, vao: 34};  // px: o traço embaixo do letreiro e o vão até ele
  var VAO_CELULAR = 60;          // px: do traço até o celular
  var TOCADOR = {letra: 50, esquerda: 70, topo: 1686, barra: 1784, alt: 9};   // px do desenho: o tempo e a barra na tela do celular
  var EMPURRA = 1.12;            // o quanto a câmera empurra antes de mergulhar
  // os tempos (s), num quadro de REF segundos; num quadro mais curto tudo encolhe junto
  var ENCOLHE = [0.04, 0.46];    // o vídeo encolhe pra tela do celular: quando começa e quanto leva
  var CONTA = 0.34;              // o contador aparece
  var LINHAS = [0.5, 0.22, 0.26];    // a 1ª linha sobe, o passo entre as linhas, quanto cada uma leva subindo
  var TRACO_T = [0.12, 0.3];     // o traço: depois da última linha, e quanto leva se abrindo
  var SAI = 0.78;                // s antes do fim: o letreiro sai seco e a câmera empurra (leva 0,2 s)
  var MERGULHO = 0.5;            // s: o mergulho na tela, acelerando (acaba um quadro antes do corte)
  var REF = 3.0;
  var W = 1080, H = 1920, QD = 1 / 30;

  var SH = H, SW = H / PROPORCAO;   // a tela do celular no desenho (886 x 1920)
  var RT = Math.round(RAIO * SW);   // o canto da tela

  function linhas(p) {           // o letreiro em até 3 linhas: as palavras se juntam enquanto couberem
    var ws = String(p && p.texto != null ? p.texto : "").toUpperCase().split(/\s+/).filter(Boolean), L = [];
    if (!ws.length) ws = ["ALGUNS", "MINUTOS", "DEPOIS"];
    ws.forEach(function (w) {
      var u = L.length ? L[L.length - 1] : null;
      if (u !== null && (u + " " + w).length <= LETREIRO.letras) L[L.length - 1] = u + " " + w; else L.push(w);
    });
    while (L.length > 3) { var ult = L.pop(); L[L.length - 1] += " " + ult; }
    return L;
  }
  function tempos(p, duracao) {
    var k = Math.min(1, duracao / REF), fim = duracao - QD, n = linhas(p).length, ls = [];
    for (var i = 0; i < n; i++) ls.push((LINHAS[0] + i * LINHAS[1]) * k);
    var mg = fim - MERGULHO * k, sai = Math.max(ls[n - 1] + (LINHAS[2] + TRACO_T[0] + TRACO_T[1]) * k, fim - SAI * k);
    return {k: k, fim: fim, e0: ENCOLHE[0] * k, conta: CONTA * k, linhas: ls, traco: ls[n - 1] + TRACO_T[0] * k,
            sai: Math.min(sai, mg - 0.2 * k), mg: mg};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["salto-tempo"] = function (p, inicio, duracao) {
    var T = tempos(p, duracao), s = [[inicio + T.e0, "encolhe.wav"]];
    T.linhas.forEach(function (t) { s.push([inicio + t, "linha.wav"]); });
    s.push([inicio + T.mg, "mergulho.wav"]);
    return s;
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function mix(a, pct, b) { return "color-mix(in srgb, " + a + " " + pct + "%, " + (b || "transparent") + ")"; }
  function cubicIO(x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }

window.EFEITOS["salto-tempo"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original");
  if (!orig) return;
  ["voce", "sala"].forEach(function (c) { var v = el.querySelector("." + c); if (v) v.style.opacity = 0; });
  var T = tempos(p, duracao), k = T.k, at = function (t) { return inicio + t; };
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  var L = p._legenda || {};
  var fundo = hex(p.fundo, "#141414"), cor = hex(p.cor, "#FFFFFF"), dest = hex(p.destaque, hex(L.destaque, "#FFFFFF"));
  var fam = '"' + (p._familia || L.familia || "sans-serif") + '", sans-serif', peso = p._peso || L.peso || 700;
  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }

  // o letreiro: a letra diminui até a linha mais larga caber (medida na fonte já carregada)
  var TXT = linhas(p), cv = doc.createElement("canvas"), cx = cv.getContext("2d");
  function larg(t, f, w) { cx.font = (w || peso) + " " + f + "px " + fam; return cx.measureText(t).width || f * 0.62 * t.length; }
  var LT = LETREIRO.letra;
  TXT.forEach(function (t) { LT = Math.min(LT, LETREIRO.letra * LETREIRO.larg / Math.max(1, larg(t, LETREIRO.letra) + LETREIRO.espaco * LETREIRO.letra * t.length)); });
  LT = Math.floor(LT);
  var LH = Math.round(LT * LETREIRO.linha);

  // o lugar de tudo: o contador, o letreiro, o traço e o celular, no meio da área segura; o celular do maior tamanho que cabe
  var hCima = CONTADOR.letra + CONTADOR.vao + TXT.length * LH + TRACO.vao + TRACO.alt + VAO_CELULAR;
  var fora = BORDA + ARO;
  var K = Math.min(CELULAR_MAX, (BASE - TOPO - 40 - hCima) / (SH + 2 * fora));
  var y0 = Math.round(TOPO + (BASE - TOPO - hCima - (SH + 2 * fora) * K) / 2);
  var yTitulo = y0 + CONTADOR.letra + CONTADOR.vao, yTraco = yTitulo + TXT.length * LH + TRACO.vao;
  var CEL = {cx: MEIO_X, cy: yTraco + TRACO.alt + VAO_CELULAR + (fora + SH / 2) * K};   // o meio da tela do celular, parado

  // o fundo escuro, com uma luz macia atrás do celular, e o letreiro em cima
  div(el, CHEIA + "background:" + fundo);
  div(el, CHEIA + "background:radial-gradient(ellipse 62% 40% at " + MEIO_X + "px " + Math.round(CEL.cy) + "px, " + mix(cor, 10, fundo) + ", " + mix(cor, 0, fundo) + " 100%)");
  var cima = div(el, CHEIA);

  // o contador do tempo: 00:00:SS:QQ, os algarismos rolam (cada coluna só muda quando o algarismo muda)
  var CF = CONTADOR.letra, CL = Math.round(CF * 1.25);
  var DW = Math.ceil(Math.max.apply(null, "0123456789".split("").map(function (d) { return larg(d, CF, 600); })) + CONTADOR.espaco * CF);
  var DP = Math.ceil(larg(":", CF, 600) + 2 * CONTADOR.espaco * CF);
  var conta = div(cima, "position:absolute;left:" + Math.round(MEIO_X - (8 * DW + 3 * DP) / 2) + "px;top:" + y0 + "px;height:" + CL +
                        "px;display:flex;font-family:" + fam + ";font-weight:600;font-size:" + CF + "px;line-height:" + CL +
                        "px;font-variant-numeric:tabular-nums;color:" + mix(dest, 75, cor) + ";opacity:0");
  function fixo(pai, s, w, op) { var d = div(pai, "flex:none;width:" + w + "px;text-align:center" + (op ? ";opacity:" + op : "")); d.textContent = s; }
  function coluna(pai, max, w, lh) {   // os algarismos 0..max empilhados; o número rola com translateY
    var c = div(pai, "flex:none;position:relative;width:" + w + "px;height:" + lh + "px;overflow:hidden");
    var r = div(c, "position:absolute;left:0;top:0;width:100%;text-align:center");
    for (var n = 0; n <= max; n++) { var d = div(r, "height:" + lh + "px"); d.textContent = n; }
    return r;
  }
  "00:00:".split("").forEach(function (s) { fixo(conta, s, s === ":" ? DP : DW, s === ":" ? 0.6 : 0); });
  var cS = [coluna(conta, 5, DW, CL), coluna(conta, 9, DW, CL)];
  fixo(conta, ":", DP, 0.6);
  var cQ = [coluna(conta, 2, DW, CL), coluna(conta, 9, DW, CL)];

  // as linhas do letreiro, cada uma sobe de dentro da sua máscara
  var ls = TXT.map(function (t, i) {
    var m = div(cima, "position:absolute;left:" + (MEIO_X - 520) + "px;top:" + (yTitulo + i * LH - 0.1 * LH) + "px;width:1040px;height:" + Math.round(1.2 * LH) +
                      "px;overflow:hidden;text-align:center");
    var s = div(m, "display:inline-block;padding-top:" + Math.round(0.1 * LH) + "px;font-family:" + fam + ";font-weight:" + peso + ";font-size:" + LT +
                   "px;line-height:" + LH + "px;letter-spacing:" + LETREIRO.espaco + "em;white-space:nowrap;color:" + cor + ";transform:translateY(" + Math.round(1.25 * LH) + "px)");
    s.textContent = t;
    return s;
  });
  var traco = div(cima, "position:absolute;left:" + (MEIO_X - TRACO.larg / 2) + "px;top:" + yTraco + "px;width:" + TRACO.larg + "px;height:" +
                        TRACO.alt + "px;border-radius:" + TRACO.alt / 2 + "px;background:" + dest + ";transform-origin:50% 50%;transform:scaleX(0)");

  // ---- o celular, desenhado com a tela do tamanho de 886 x 1920 e encolhido (o canto de cima da tela é o 0,0 do desenho)
  var palco = div(el, CHEIA);
  var cel = div(palco, "position:absolute;left:0;top:0;width:" + SW + "px;height:" + SH + "px;transform-origin:0 0");
  var metal = "linear-gradient(135deg, " + mix(cor, 78, "#000") + ", " + mix(cor, 40, "#000") + " 42%, " + mix(cor, 66, "#000") + " 58%, " + mix(cor, 34, "#000") + ")";
  BOTOES.forEach(function (b) {
    div(cel, "position:absolute;left:" + (b[0] < 0 ? -fora - 9 : SW + fora - 3) + "px;top:" + Math.round(b[1] * SH) + "px;width:12px;height:" +
             Math.round((b[2] - b[1]) * SH) + "px;border-radius:6px;background:" + metal);
  });
  div(cel, "position:absolute;left:" + (-fora) + "px;top:" + (-fora) + "px;width:" + (SW + 2 * fora) + "px;height:" + (SH + 2 * fora) + "px;border-radius:" +
           (RT + fora) + "px;background:" + metal + ";box-shadow:0 90px 160px rgba(0,0,0,.55), 0 30px 60px rgba(0,0,0,.35), 0 0 0 2px " + mix(cor, 10));
  div(cel, "position:absolute;left:" + (-BORDA) + "px;top:" + (-BORDA) + "px;width:" + (SW + 2 * BORDA) + "px;height:" + (SH + 2 * BORDA) + "px;border-radius:" +
           (RT + BORDA) + "px;background:#050505;box-shadow:inset 0 0 0 2px rgba(255,255,255,.06)");
  var tela = div(cel, "position:absolute;left:0;top:0;width:" + SW + "px;height:" + SH + "px;border-radius:" + RT + "px;overflow:hidden;background:#000");
  var vid = div(tela, CHEIA + "transform-origin:0 0");
  orig.style.cssText = CHEIA + "object-fit:cover";
  vid.appendChild(orig);
  // na tela: a ilha, o tocador (o tempo do quadro e a barra que corre com ele) sobre uma sombra embaixo, e o reflexo do vidro
  var poe = div(tela, "position:absolute;left:0;top:0;width:" + SW + "px;height:" + SH + "px;opacity:0");
  div(poe, "position:absolute;left:0;top:" + (TOCADOR.topo - 220) + "px;width:" + SW + "px;height:" + (SH - TOCADOR.topo + 220) +
           "px;background:linear-gradient(" + mix("#000", 0) + ", " + mix("#000", 50) + ")");
  var IW = Math.round(ILHA.larg * SW);
  div(poe, "position:absolute;left:" + Math.round(SW / 2 - IW / 2) + "px;top:" + ILHA.topo + "px;width:" + IW + "px;height:" + ILHA.alt +
           "px;border-radius:" + (ILHA.alt / 2) + "px;background:#000");
  var TL = TOCADOR.letra + 8, tw = Math.ceil(larg("0", TOCADOR.letra, 600) + 2), tp = Math.ceil(larg(":", TOCADOR.letra, 600) + 4);
  var hora = div(poe, "position:absolute;left:" + TOCADOR.esquerda + "px;top:" + TOCADOR.topo + "px;height:" + TL + "px;display:flex;font-family:" + fam +
                      ";font-weight:600;font-size:" + TOCADOR.letra + "px;line-height:" + TL + "px;font-variant-numeric:tabular-nums;color:#FFFFFF");
  fixo(hora, "0", tw); fixo(hora, ":", tp);
  var cT = [coluna(hora, 5, tw, TL), coluna(hora, 9, tw, TL)];
  var tot = Math.max(1, Math.round(duracao));
  var resto = div(hora, "flex:none;padding-left:" + Math.round(TOCADOR.letra * 0.3) + "px;opacity:.6;white-space:nowrap");
  resto.textContent = "/ " + Math.floor(tot / 60) + ":" + (tot % 60 < 10 ? "0" : "") + (tot % 60);
  var BL = SW - 2 * TOCADOR.esquerda;
  var barra = div(poe, "position:absolute;left:" + TOCADOR.esquerda + "px;top:" + TOCADOR.barra + "px;width:" + BL + "px;height:" + TOCADOR.alt +
                       "px;border-radius:" + (TOCADOR.alt / 2) + "px;background:rgba(255,255,255,.3)");
  var cheio = div(barra, "position:absolute;left:0;top:0;width:100%;height:100%;border-radius:inherit;background:" + dest + ";transform-origin:0 50%;transform:scaleX(0)");
  var bola = div(barra, "position:absolute;left:-14px;top:" + (TOCADOR.alt / 2 - 14) + "px;width:28px;height:28px;border-radius:14px;background:#FFFFFF;" +
                        "box-shadow:0 2px 6px rgba(0,0,0,.35)");
  if (REFLEXO > 0) div(tela, "position:absolute;left:0;top:0;width:" + SW + "px;height:" + SH + "px;pointer-events:none;background:linear-gradient(118deg, " +
                             "rgba(255,255,255," + REFLEXO + ") 0%, rgba(255,255,255," + (REFLEXO * 0.35).toFixed(3) + ") 34%, rgba(255,255,255,0) 52%)");

  // ---- o caminho: e = 0 é o vídeo dela cheio (a tela passa da altura do vídeo e o vídeo fica do tamanho exato da tela
  // inteira), e = 1 é o celular parado. A escala anda em proporção; o vídeo dentro da tela cobre sempre o que aparece
  var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  function mediana(a) { a = a.slice().sort(function (x, y) { return x - y; }); return a[Math.floor(a.length / 2)]; }
  var fx = rs.length ? mediana(rs.map(function (x) { return x[1]; })) * W : W / 2, fy = rs.length ? mediana(rs.map(function (x) { return x[2]; })) * H : 0.4 * H;
  var SF = W / SW;                                       // a escala em que a tela tem a largura do vídeo
  var vF = [0, (SH * SF - H) / 2 / SF], vP = [Math.min(0, Math.max(SW - W * ZOOM, SW / 2 - ZOOM * fx)), -fy * (ZOOM - 1)];
  function estado(e) {
    var S = SF * Math.pow(K / SF, e), u = (SF - S) / (SF - K);
    var cxS = W / 2 + (CEL.cx - W / 2) * u, cyS = H / 2 + (CEL.cy - H / 2) * u;
    var px = cxS - SW * S / 2, py = cyS - SH * S / 2;
    var V = Math.min(S * ZOOM, 1), Vd = V / S;            // o vídeo: a escala na tela e no desenho
    var vx = vF[0] + (vP[0] - vF[0]) * u, vy = vF[1] + (vP[1] - vF[1]) * u;
    vx = Math.min(0, Math.max(SW - W * Vd, vx));
    var lo = Math.max(0, -py / S), hi = Math.min(SH, (H - py) / S);   // o pedaço da tela que aparece no quadro
    vy = Math.min(lo, Math.max(hi - H * Vd, vy));
    return {S: S, px: px, py: py, cel: "translate(" + px.toFixed(2) + "px," + py.toFixed(2) + "px) scale(" + S.toFixed(5) + ")",
            vid: "translate(" + vx.toFixed(2) + "px," + vy.toFixed(2) + "px) scale(" + Vd.toFixed(5) + ")", Vd: Vd, vx: vx, vy: vy};
  }
  var E0 = estado(0);
  cel.style.transform = E0.cel; vid.style.transform = E0.vid;
  function caminho(t0, dur, de, ate, curva) {           // um estado por quadro, de "de" a "ate"
    var n = Math.max(1, Math.round(dur / QD));
    for (var j = 1; j <= n; j++) {
      var x = curva(j / n), E = estado(de + (ate - de) * x);
      tl.set(cel, {transform: E.cel}, at(t0 + j * dur / n));
      tl.set(vid, {transform: E.vid}, at(t0 + j * dur / n));
    }
  }

  // pra onde a câmera empurra: o rosto dela na tela do celular, na hora do empurrão (sem rosto: o meio da tela)
  var EP = estado(1), alvo = [fx, fy];
  if (rs.length) {
    var tq = T.sai, b = rs[0];
    rs.forEach(function (x) { if (Math.abs(x[0] - tq) < Math.abs(b[0] - tq)) b = x; });
    alvo = [b[1] * W, b[2] * H];
  }
  palco.style.transformOrigin = (EP.px + EP.S * (alvo[0] * EP.Vd + EP.vx)).toFixed(1) + "px " + (EP.py + EP.S * (alvo[1] * EP.Vd + EP.vy)).toFixed(1) + "px";

  // 1) o vídeo dela encolhe pra tela do celular; o tocador aparece
  var DE = ENCOLHE[1] * k;
  caminho(T.e0, DE, 0, 1, cubicIO);
  tl.fromTo(poe, {opacity: 0}, {opacity: 1, duration: 0.12 * k, ease: "none", immediateRender: false}, at(T.e0 + DE * 0.8));
  tl.fromTo(cheio, {scaleX: 0}, {scaleX: T.fim / duracao, duration: T.fim, ease: "none", immediateRender: false}, at(0));
  tl.fromTo(bola, {x: 0}, {x: BL * T.fim / duracao, duration: T.fim, ease: "none", immediateRender: false}, at(0));

  // 2) o contador aparece e corre quadro a quadro; as linhas sobem uma a uma; o traço se abre
  tl.fromTo(conta, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(T.conta));
  var antes = [0, 0, 0, 0, 0, 0], cols = [cS[0], cS[1], cQ[0], cQ[1], cT[0], cT[1]];
  for (var fq = 1; fq <= Math.round(T.fim * 30); fq++) {
    var ss = Math.floor(fq / 30), ff = fq % 30;
    var dig = [Math.floor(ss / 10) % 6, ss % 10, Math.floor(ff / 10), ff % 10, Math.floor(ss / 10) % 6, ss % 10];
    for (var ci = 0; ci < 6; ci++) if (dig[ci] !== antes[ci]) { tl.set(cols[ci], {y: -dig[ci] * (ci < 4 ? CL : TL)}, at(fq / 30)); antes[ci] = dig[ci]; }
  }
  ls.forEach(function (s, i) {
    tl.fromTo(s, {y: Math.round(1.25 * LH)}, {y: 0, duration: LINHAS[2] * k, ease: "power3.out", immediateRender: false}, at(T.linhas[i]));
  });
  tl.fromTo(traco, {scaleX: 0}, {scaleX: 1, duration: TRACO_T[1] * k, ease: "expo.out", immediateRender: false}, at(T.traco));

  // 3) o letreiro sai seco e a câmera empurra na direção do rosto dela
  tl.to(cima, {opacity: 0, duration: QD, ease: "none"}, at(T.sai));
  tl.fromTo(palco, {scale: 1}, {scale: EMPURRA, duration: 0.2 * k, ease: "power3.out", immediateRender: false}, at(T.sai));

  // 4) o mergulho: o celular cresce até a tela inteira, acelerando; no último quadro a tela é o vídeo dela, sem moldura
  var DD = T.fim - T.mg;
  tl.to(palco, {scale: 1, duration: DD, ease: "power3.in"}, at(T.mg));
  caminho(T.mg, DD, 1, 0, function (x) { return x * x * x; });
  tl.to(poe, {opacity: 0, duration: Math.min(0.12, DD / 2), ease: "none"}, at(T.mg + DD * 0.3));
};
})();
