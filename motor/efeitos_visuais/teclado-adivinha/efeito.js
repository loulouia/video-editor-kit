/* Teclado que adivinha (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui).
   Um teclado de celular sobe do pé da tela e digita a fala dela na hora em que ela fala, letra por letra: a tecla
   afunda, o balãozinho da letra pula em cima dela, e a barra de sugestões muda a cada tecla (o que já foi digitado, a
   palavra que o teclado adivinha e outra). Quando falta só a última palavra, a barra oferece três, o cursor espera
   piscando, um toque escolhe a do meio, ela pula pra frase na cor de destaque, o enviar aperta e o teclado cai. Tudo sai
   um quadro antes do corte. A legenda de verdade some no quadro (catálogo -> "tapa_legenda"): o teclado leva a fala.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original"), p._palavras (a fala com
   os tempos), p._legenda (a fonte da legenda, se faltar a do campo) e p._rosto (o queixo: o teclado encolhe pra nunca
   chegar no rosto).
   Sons: sobe, teclas, toque, envia (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro, então
   o toque e o enviar caem em tempos fixos do fim do quadro, e as teclas em rajadas fixas enquanto digita).
   params: texto (a palavra escolhida no fim; vazia = a última palavra da fala), fonte (o motor manda _familia), cor (as
   teclas claras; a letra delas sai clara ou escura sozinha), fundo (o campo do texto e as teclas escuras), destaque (a
   palavra escolhida, o cursor e o enviar; de fábrica, o destaque do vídeo), sons.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var KX = 92, KW = 812;        // px: a esquerda e a largura do teclado (a área segura do Instagram, sem passar por baixo dos ícones)
  var BAIXO = 1676;             // px: o pé do teclado (logo acima do nome do perfil no Instagram)
  var TECLA = {alt: 78, vaoY: 12, vaoX: 8, raio: 14, letra: 40};   // px: as teclas
  var BARRA = {alt: 62, vao: 12, letra: 33};                       // px: a barra de sugestões e o vão até as teclas
  var CAMPO = {letra: 42, linha: 52, linhas: 2, folgaY: 16, folgaX: 28, vao: 12, raio: 30};  // px: o campo do texto (cresce até 2 linhas e rola)
  var ENVIA = 60;               // px: o botão de enviar, dentro do campo
  var CHIP = [8, 4, 10];        // px: a plaquinha da palavra escolhida (folga dos lados, de cima e de baixo, o canto)
  var BALAO = {larg: 112, alt: 152, letra: 62};                    // px: o balãozinho da letra
  var QUEIXO = 44;              // px entre o queixo dela e o topo do campo (o teclado encolhe pra isso)
  var MENOR = 0.62;             // o teclado nunca encolhe mais que isso (as teclas deixam de ler)
  var SOBE = 0.22;              // s: o teclado sobe do pé da tela
  var ESPERA = 0.2;             // s: as sugestões chegam e o cursor espera pelo menos isso antes do toque
  var ENVIAR = 0.3;             // s depois do toque na palavra: o enviar aperta
  var CAI = 0.05;               // s depois do enviar: o teclado começa a cair
  var QUEDA = 1 / 6;            // s: o teclado caindo (some um quadro antes do corte)
  var RAJADA = 0.45;            // s entre as rajadas do som das teclas
  var CURTO = 2.4;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var DEPOIS = [",", "!", "."]; // a barra depois da palavra escolhida
  var COMUNS = ("de que e o a pra com não uma os no se na por mais as como mas foi ao ele das tem seu sua ou ser quando " +
                "muito já está eu também só pelo até isso ela entre depois sem mesmo ter quem me esse você essa nem meu minha " +
                "nós tudo agora aqui gente vai fazer bem então sempre hoje coisa ainda tempo dia vida sobre porque").split(" ");
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro); o fim conta de trás pra frente, a
  // partir do corte, então num quadro curto tudo encolhe junto e ainda acaba um quadro antes dele
  function tempos(duracao) {
    var k = Math.min(1, duracao / CURTO), fim = duracao - QD;
    var cai = fim - Math.max(2 * QD, QUEDA * k), envia = cai - CAI * k, toque = envia - ENVIAR * k, sobe = SOBE * k;
    return {k: k, sobe: sobe, espera: Math.max(sobe + QD, toque - ESPERA * k), toque: toque, envia: envia, cai: cai, fim: fim};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["teclado-adivinha"] = function (p, inicio, duracao) {
    var T = tempos(duracao), s = [[inicio + 0.02, "sobe.wav"]];
    for (var t = T.sobe; t + 0.2 < T.espera; t += RAJADA) s.push([inicio + t, "teclas.wav"]);
    s.push([inicio + T.toque, "toque.wav"], [inicio + T.envia, "envia.wav"]);
    return s;
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function clara(c) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2] > 0.35;
  }
  function rnd(i) { var x = Math.sin(i * 12.9898) * 43758.5453; return x - Math.floor(x); }   // sempre o mesmo número pro mesmo i
  function limpa(w) { return String(w).replace(/^[^\wÀ-ÿ']+|[^\wÀ-ÿ']+$/g, ""); }
  function base(c) { return c.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
  function tecla(c) {           // a tecla de cada letra: a dela (sem acento), a vírgula, o ponto, o espaço; o resto no 123
    var b = base(c);
    if (/^[a-z]$/.test(b)) return b;
    return c === " " ? "espaco" : c === "," ? "virgula" : c === "." ? "ponto" : "n123";
  }

window.EFEITOS["teclado-adivinha"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig) return;
  var T = tempos(duracao), at = function (t) { return inicio + t; }, fr = function (t) { return Math.round(t / QD); };
  if (sala) sala.style.opacity = 0;
  if (voce) voce.style.opacity = 0;
  orig.style.cssText = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;object-fit:cover;";

  // as cores e a letra
  var L = p._legenda || {};
  var cor = hex(p.cor, "#FFFFFF"), fundo = hex(p.fundo, "#141414"), dest = hex(p.destaque, "#FFFFFF");
  var tinta = clara(cor) ? "#141414" : "#FFFFFF", tintaF = clara(fundo) ? "#141414" : "#FFFFFF", sobreDest = clara(dest) ? "#141414" : "#FFFFFF";
  var fam = '"' + (p._familia || L.familia || "sans-serif") + '", sans-serif';
  function mix(a, b, pct) { return "color-mix(in srgb, " + a + " " + pct + "%, " + b + ")"; }

  // a fala: tudo menos a última palavra é digitado; a última (ou a dela) é a que o toque escolhe
  var falas = (p._palavras || []).filter(function (w) { return w && String(w[0]).trim(); });
  var ult = falas.length ? falas[falas.length - 1] : null;
  var escolhida = limpa(String(p.texto || "").trim()) || (ult ? limpa(ult[0]) : "") || "ok";
  var digita = falas.slice(0, Math.max(0, falas.length - 1)).map(function (w) { return [String(w[0]).trim(), w[1]]; });
  var limpas = falas.map(function (w) { return limpa(w[0]).toLowerCase(); }).filter(function (w) { return w.length > 1; });

  // o que a barra mostra: a palavra que o teclado adivinha e outra parecida (da própria fala dela ou das comuns)
  function outras(w, fora, n) {
    var lw = base(w), out = [], usados = fora.map(base).concat([lw]);
    function comum(v) { var i = 0; while (i < v.length && i < lw.length && v[i] === lw[i]) i++; return i; }
    var pool = limpas.concat(COMUNS).filter(function (v, i, a) { return a.indexOf(v) === i; });
    var mesmas = pool.filter(function (v) { return base(v)[0] === lw[0]; })
                     .sort(function (a, b) { return comum(base(b)) - comum(base(a)) || Math.abs(a.length - lw.length) - Math.abs(b.length - lw.length); });
    mesmas.concat(pool).forEach(function (v) { if (out.length < n && usados.indexOf(base(v)) < 0) { out.push(v); usados.push(base(v)); } });
    return out;
  }
  function seguintes(real, i) {   // depois de um espaço: a próxima palavra de verdade no meio, duas comuns dos lados
    var g = [], j = i * 7;
    while (g.length < 2 && j < i * 7 + COMUNS.length) { var v = COMUNS[j % COMUNS.length]; if (base(v) !== base(real) && g.indexOf(v) < 0) g.push(v); j += 3; }
    return [g[0], real, g[1]];
  }

  // as letras no tempo: cada palavra digitada a partir da hora em que ela fala, as letras desiguais (um polegar de
  // verdade) em 80% do espaço até a próxima palavra, o espaço logo antes dela; o que passar da espera se aperta no fim
  var ev = [];
  digita.forEach(function (w, i) {
    var t0 = w[1], t1 = i + 1 < digita.length ? digita[i + 1][1] : Math.min(T.espera, t0 + 0.3), gap = Math.max(0.08, t1 - t0);
    var cs = Array.from(w[0]), peso = [], soma = 0;
    cs.forEach(function (c, j) { peso.push(soma); soma += 0.7 + 0.6 * rnd(i * 31 + j); });
    cs.forEach(function (c, j) { ev.push({t: t0 + peso[j] / Math.max(soma, 1e-6) * gap * 0.8, c: c, w: i, pre: cs.slice(0, j + 1).join("")}); });
    ev.push({t: t0 + gap * 0.9, c: " ", w: i});
  });
  var ini = T.sobe + QD, n = ev.length;
  ev.forEach(function (e, j) { e.t = Math.max(e.t, ini, j ? ev[j - 1].t : 0); });
  ev.forEach(function (e, j) { e.t = Math.max(ini, Math.min(e.t, T.espera - (n - 1 - j) * QD / 2)); });
  ev.forEach(function (e) { e.f = fr(e.t); });

  // o tamanho: o topo do campo (com 2 linhas) fica QUEIXO px abaixo do queixo mais baixo do quadro; senão o teclado
  // encolhe em volta do pé, até MENOR
  var pitch = (KW + TECLA.vaoX) / 10, kw = pitch - TECLA.vaoX, y3 = BAIXO - TECLA.alt;
  var linhasY = [y3 - 3 * (TECLA.alt + TECLA.vaoY), y3 - 2 * (TECLA.alt + TECLA.vaoY), y3 - (TECLA.alt + TECLA.vaoY), y3];
  var barraY = linhasY[0] - BARRA.vao - BARRA.alt, campoB = barraY - CAMPO.vao;
  var campoTopo = campoB - CAMPO.linhas * CAMPO.linha - 2 * CAMPO.folgaY;
  var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0; });
  var queixo = rs.length ? Math.max.apply(null, rs.map(function (x) { return (x[2] + x[4]) * H; })) : null, esc = 1;
  if (queixo !== null && queixo + QUEIXO > campoTopo) esc = Math.max(MENOR, (BAIXO - queixo - QUEIXO) / (BAIXO - campoTopo));
  var FORA = (H - BAIXO) / esc + BAIXO - campoTopo + 60;      // px (antes de encolher): o quanto desce pra sumir inteiro

  function div(pai, css, txt) { var d = doc.createElement("div"); d.style.cssText = css; if (txt !== undefined) d.textContent = txt; pai.appendChild(d); return d; }
  function span(pai, css, txt) { var s = doc.createElement("span"); s.style.cssText = css; if (txt !== undefined) s.textContent = txt; pai.appendChild(s); return s; }
  function svg(pai, w, h, css, inner) { var s = doc.createElementNS(NS, "svg"); s.setAttribute("width", w); s.setAttribute("height", h); s.setAttribute("viewBox", "0 0 " + w + " " + h); s.style.cssText = css || ""; s.innerHTML = inner; pai.appendChild(s); return s; }
  var cheio = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  var encolhe = div(el, cheio + "transform-origin:" + (KX + KW / 2) + "px " + BAIXO + "px;transform:scale(" + esc.toFixed(3) + ")");
  var tudo = div(encolhe, cheio + "transform:translateY(" + FORA + "px)");

  // as teclas: sólidas, flutuando no vídeo (sem bandeja), as de letra claras e as de função escuras
  var sombra = "box-shadow:0 2px 0 rgba(0,0,0,.28), 0 8px 18px rgba(0,0,0,.18);";
  var K = {};
  function poe(id, x, y, w, escura, rotulo, icone) {
    var d = div(tudo, "position:absolute;left:" + x.toFixed(1) + "px;top:" + y + "px;width:" + w.toFixed(1) + "px;height:" + TECLA.alt + "px;border-radius:" +
                TECLA.raio + "px;display:flex;align-items:center;justify-content:center;font-family:" + fam + ";font-weight:500;line-height:1;" +
                "font-size:" + (rotulo && rotulo.length > 1 ? 30 : TECLA.letra) + "px;background:" + (escura ? fundo : cor) + ";color:" + (escura ? tintaF : tinta) + ";" +
                sombra + (escura ? "box-shadow:inset 0 0 0 1.5px " + mix(tintaF, "transparent", 14) + ", 0 2px 0 rgba(0,0,0,.35), 0 8px 18px rgba(0,0,0,.18);" : ""));
    if (icone) svg(d, 40, 34, "", icone); else d.textContent = rotulo;
    K[id] = {el: d, x: x, y: y, w: w};
  }
  "qwertyuiop".split("").forEach(function (c, i) { poe(c, KX + i * pitch, linhasY[0], kw, false, c); });
  "asdfghjkl".split("").forEach(function (c, i) { poe(c, KX + pitch / 2 + i * pitch, linhasY[1], kw, false, c); });
  var lado = 1.5 * pitch - TECLA.vaoX, ico = 'fill="none" stroke="' + tintaF + '" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"';
  poe("shift", KX, linhasY[2], lado, true, "", '<path ' + ico + ' d="M20 5 L33 18 H26 V29 H14 V18 H7 Z"/>');
  "zxcvbnm".split("").forEach(function (c, i) { poe(c, KX + 1.5 * pitch + i * pitch, linhasY[2], kw, false, c); });
  poe("apaga", KX + KW - lado, linhasY[2], lado, true, "", '<path ' + ico + ' d="M13 6 H35 V28 H13 L4 17 Z"/><path ' + ico + ' d="M18 12 L28 22 M28 12 L18 22"/>');
  var fw = 1.5 * pitch + kw / 2 - TECLA.vaoX / 2;
  poe("n123", KX, linhasY[3], fw, true, "123");
  poe("virgula", KX + fw + TECLA.vaoX, linhasY[3], kw, false, ",");
  poe("retorno", KX + KW - fw, linhasY[3], fw, true, "", '<path ' + ico + ' d="M31 7 V19 H10 M16 13 L10 19 L16 25"/>');
  poe("ponto", KX + KW - fw - TECLA.vaoX - kw, linhasY[3], kw, false, ".");
  var ex = KX + fw + TECLA.vaoX + kw + TECLA.vaoX;
  poe("espaco", ex, linhasY[3], K.ponto.x - TECLA.vaoX - ex, false, "espaço");

  // a barra de sugestões: três pílulas; o texto de cada momento numa fileira só (troca seca, como num teclado)
  var sw = (KW - 2 * TECLA.vaoX) / 3, slots = [];
  for (var i = 0; i < 3; i++) {
    slots.push(div(tudo, "position:absolute;left:" + (KX + i * (sw + TECLA.vaoX)).toFixed(1) + "px;top:" + barraY + "px;width:" + sw.toFixed(1) + "px;height:" +
                         BARRA.alt + "px;border-radius:" + TECLA.raio + "px;background:" + mix(cor, tinta, 90) + ";" + sombra));
  }
  function fileira(vals, aspas) {
    var f = div(tudo, "position:absolute;left:0;top:" + barraY + "px;width:" + W + "px;height:" + BARRA.alt + "px;opacity:0");
    return {el: f, sp: vals.map(function (v, i) {
      var txt = (i === 0 && aspas) ? "“" + v + "”" : v;
      return div(f, "position:absolute;left:" + (KX + i * (sw + TECLA.vaoX) + 10).toFixed(1) + "px;top:0;width:" + (sw - 20).toFixed(1) + "px;height:" + BARRA.alt +
                    "px;line-height:" + BARRA.alt + "px;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-family:" + fam +
                    ";font-size:" + BARRA.letra + "px;letter-spacing:-.01em;font-weight:" + (i === 1 ? 600 : 400) + ";color:" + tinta, txt || "");
    })};
  }

  // o campo do texto: escuro, cresce pra cima quando a frase quebra a linha e rola depois de 2 linhas (as letras
  // aparecem uma a uma com display: o cursor anda junto, sozinho)
  var campo = div(tudo, "position:absolute;left:" + KX + "px;bottom:" + (H - campoB) + "px;width:" + KW + "px;box-sizing:border-box;padding:" + CAMPO.folgaY +
                        "px " + (CAMPO.folgaX + ENVIA + 16) + "px " + CAMPO.folgaY + "px " + CAMPO.folgaX + "px;min-height:" + (CAMPO.linha + 2 * CAMPO.folgaY) +
                        "px;border-radius:" + CAMPO.raio + "px;background:" + fundo + ";box-shadow:inset 0 0 0 1.5px " + mix(tintaF, "transparent", 16) +
                        ", 0 14px 26px rgba(0,0,0,.26)");
  var janela = div(campo, "max-height:" + CAMPO.linhas * CAMPO.linha + "px;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end");
  var texto = div(janela, "flex:none;font-family:" + fam + ";font-weight:400;font-size:" + CAMPO.letra + "px;line-height:" + CAMPO.linha +
                          "px;letter-spacing:-.015em;color:" + tintaF + ";overflow-wrap:anywhere");
  var letras = ev.map(function (e) { return span(texto, "display:none", e.c); });
  var fora = span(texto, "display:none");
  // a palavra escolhida pula pra frase numa plaquinha do destaque (lê em qualquer cor de campo)
  var pula = span(fora, "display:inline-block;padding:0 " + CHIP[0] + "px;margin:0 -" + CHIP[0] + "px;line-height:" + (CAMPO.linha - 2 * CHIP[1]) + "px;border-radius:" +
                        CHIP[2] + "px;background:" + dest + ";color:" + sobreDest + ";font-weight:500;transform-origin:50% 50%", escolhida);
  var cursor = span(texto, "display:inline-block;width:4px;height:" + Math.round(CAMPO.letra * 1.02) + "px;margin-left:2px;vertical-align:-" +
                           Math.round(CAMPO.letra * 0.2) + "px;border-radius:2px;background:" + dest);
  var envW = svg(campo, ENVIA, ENVIA, "position:absolute;right:12px;bottom:" + (CAMPO.linha + 2 * CAMPO.folgaY - ENVIA) / 2 + "px;transform-origin:50% 50%;overflow:visible",
                 '<circle cx="30" cy="30" r="30" fill="' + mix(tintaF, fundo, 85) + '"/><path d="M30 44 V17 M19 28 L30 17 L41 28" fill="none" stroke="' + fundo + '" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>' +
                 // aceso: o círculo no destaque e a seta clara ou escura pela luz dele (lê com qualquer destaque)
                 '<g class="acesa" opacity="0"><circle cx="30" cy="30" r="30" fill="' + dest + '"/>' +
                 '<path d="M30 44 V17 M19 28 L30 17 L41 28" fill="none" stroke="' + sobreDest + '" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></g>');
  var envAcesa = envW.querySelector(".acesa");

  // os balõezinhos: um por letra digitada, em cima da tecla dela
  var bw = BALAO.larg, bh = BALAO.alt, bs = (bw - kw) / 2;
  var forma = "M20 0 H" + (bw - 20) + " A20 20 0 0 1 " + bw + " 20 V62 C" + bw + " 84 " + (bw - bs) + " 88 " + (bw - bs) + " 106 V" + (bh - 12) + " A12 12 0 0 1 " +
              (bw - bs - 12) + " " + bh + " H" + (bs + 12) + " A12 12 0 0 1 " + bs + " " + (bh - 12) + " V106 C" + bs + " 88 0 84 0 62 V20 A20 20 0 0 1 20 0 Z";
  var B = {};
  function balao(c) {
    if (B[c]) return B[c];
    var k = K[tecla(c)];
    if (!k || k.w > kw + 1) return null;
    var w = div(tudo, "position:absolute;left:" + (k.x + k.w / 2 - bw / 2).toFixed(1) + "px;top:" + (k.y + TECLA.alt - bh) + "px;width:" + bw + "px;height:" + bh +
                      "px;opacity:0;filter:drop-shadow(0 6px 10px rgba(0,0,0,.3))");
    var d = div(w, "position:absolute;left:0;top:0;width:100%;height:100%;transform-origin:50% 100%");
    svg(d, bw, bh, "position:absolute;left:0;top:0", '<path d="' + forma + '" fill="' + cor + '"/>');
    div(d, "position:absolute;left:0;top:8px;width:" + bw + "px;text-align:center;font-family:" + fam + ";font-weight:500;font-size:" + BALAO.letra + "px;line-height:76px;color:" + tinta, c);
    return (B[c] = {el: w, d: d});
  }
  var dedo = function (x, y) {
    return div(tudo, "position:absolute;left:" + (x - 46) + "px;top:" + (y - 46) + "px;width:92px;height:92px;border-radius:50%;background:" + mix(tinta, "transparent", 26) +
                     ";box-shadow:0 0 0 2px " + mix(cor, "transparent", 55) + ";opacity:0");
  };

  // ---- o movimento. Liga e desliga sem dois comandos no mesmo elemento no mesmo quadro (os pulsos que se encostam viram um)
  var pulsos = [];
  function pulso(alvo, f, dur, liga, desliga, pop) {
    var l = pulsos.filter(function (x) { return x.alvo === alvo; })[0];
    if (!l) pulsos.push(l = {alvo: alvo, liga: liga, desliga: desliga, pop: pop, iv: []});
    var u = l.iv[l.iv.length - 1];
    var fimP = Math.max(f + 1, ate(f + dur));
    if (u && f <= u[1]) u[1] = Math.max(u[1], fimP); else l.iv.push([f, fimP]);
  }
  var f0 = fr(T.sobe) + 1, fEspera = fr(T.espera), fToque = fr(T.toque), fEnvia = fr(T.envia), fFim = fr(T.fim);
  function ate(f) { return Math.min(f, fFim); }   // o que vem depois do toque nunca passa do último quadro

  // o teclado sobe
  tl.fromTo(tudo, {y: FORA}, {y: 0, duration: T.sobe, ease: "expo.out", immediateRender: false}, at(0));

  // a barra: a 1ª fileira já vem com o teclado; depois uma por quadro em que algo foi digitado
  var primeira = digita.length ? limpa(digita[0][0]) : escolhida;
  var atual = fileira(["Então", primeira, primeira.toLowerCase() === "eu" ? "Oi" : "Eu"]);
  tl.fromTo(atual.el, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(0));
  var porQuadro = {};
  ev.forEach(function (e) { (porQuadro[e.f] = porQuadro[e.f] || []).push(e); });
  var quadros = Object.keys(porQuadro).map(Number).sort(function (a, b) { return a - b; });
  var ultEspaco = null;
  // o balãozinho fica até o próximo aparecer (um de cada vez, como num celular), no máximo 3 quadros
  var comBalao = quadros.filter(function (f) { var c = porQuadro[f][porQuadro[f].length - 1].c; return c !== " " && balao(c); });
  quadros.forEach(function (f) {
    var es = porQuadro[f], e = es[es.length - 1];
    es.forEach(function (x) {
      tl.set(letras[ev.indexOf(x)], {display: "inline"}, at(f * QD));
      pulso(K[tecla(x.c)].el, f, 2, {y: 3, filter: "brightness(0.8)"}, {y: 0, filter: "brightness(1)"});
      if (x.c !== x.c.toLowerCase() && x.c.toLowerCase() !== x.c.toUpperCase()) pulso(K.shift.el, Math.max(f0, f - 1), 2, {filter: "brightness(1.6)"}, {filter: "brightness(1)"});
    });
    var b = e.c !== " " ? balao(e.c) : null;
    var depois = comBalao[comBalao.indexOf(f) + 1];
    if (b) pulso(b.el, f, Math.max(1, Math.min(3, depois === undefined ? 3 : depois - f)), {opacity: 1}, {opacity: 0}, b.d);
    // a fileira da barra: digitando = o já digitado, a palavra adivinhada, outra; depois do espaço = a próxima palavra
    var w = limpa(digita[e.w][0]), vals = null, aspas = false;
    if (e.c === " ") {
      var prox = e.w + 1 < digita.length ? limpa(digita[e.w + 1][0]) : escolhida;
      vals = e.w + 1 < digita.length ? seguintes(prox, e.w) : (function () { var o = outras(escolhida, [], 2); return [o[0], escolhida, o[1]]; })();
      if (e.w + 1 >= digita.length) ultEspaco = f;
    } else if (/[\wÀ-ÿ']/.test(e.c)) {
      var pre = limpa(e.pre);
      vals = pre.toLowerCase() !== w.toLowerCase() ? [pre, w].concat(outras(w, [pre], 1)) : [w].concat(outras(w, [], 2));
      aspas = true;
    }
    if (!vals) return;
    var nova = fileira(vals, aspas);
    tl.set(nova.el, {opacity: 1}, at(f * QD));
    tl.set(atual.el, {opacity: 0}, at(f * QD));
    if (e.c === " " && ultEspaco === f) nova.sp.forEach(function (s, j) {      // a última: as três chegam com um pulinho
      tl.fromTo(s, {scale: 0.82, opacity: 0}, {scale: 1, opacity: 1, duration: 0.12, ease: "back.out(2)", immediateRender: false}, at((f + j) * QD));
    });
    atual = nova;
  });
  if (ultEspaco === null) {     // nada digitado (uma palavra só no quadro): as três chegam na espera
    var o = outras(escolhida, [], 2), nova = fileira([o[0], escolhida, o[1]]);
    tl.set(nova.el, {opacity: 1}, at(Math.max(f0, fEspera) * QD));
    tl.set(atual.el, {opacity: 0}, at(Math.max(f0, fEspera) * QD));
    atual = nova; ultEspaco = Math.max(f0, fEspera);
  }

  // o cursor espera piscando até o toque
  var pisca = [], fc = ultEspaco + 4;
  while (fc + 8 <= fToque - 2) { pisca.push([fc, 0], [fc + 8, 1]); fc += 16; }
  pisca.forEach(function (x) { tl.fromTo(cursor, {opacity: 1 - x[1]}, {opacity: x[1], duration: QD, ease: "none", immediateRender: false}, at(x[0] * QD)); });

  // o toque escolhe a palavra do meio: ela pula pra frase na cor de destaque, a barra passa pra pontuação
  var cx = KX + sw + TECLA.vaoX + sw / 2, cy = barraY + BARRA.alt / 2, d1 = dedo(cx, cy);
  tl.fromTo(d1, {opacity: 0, scale: 1.7}, {opacity: 1, scale: 1, duration: 3 * QD, ease: "power2.out", immediateRender: false}, at((fToque - 3) * QD));
  tl.to(d1, {scale: 0.84, duration: 0.05 * T.k, ease: "power2.out"}, at(fToque * QD));
  tl.to(d1, {scale: 1.2, opacity: 0, duration: 0.12 * T.k, ease: "power2.out"}, at(ate(fToque + 2) * QD));
  pulso(slots[1], fToque, 5, {y: 2, filter: "brightness(0.85)"}, {y: 0, filter: "brightness(1)"});
  tl.set(atual.sp[1], {opacity: 0}, at(fToque * QD));
  var fim = fileira(DEPOIS);
  tl.set(fim.el, {opacity: 1}, at(ate(fToque + 6) * QD));
  tl.set(atual.el, {opacity: 0}, at(ate(fToque + 6) * QD));
  var linhaY = campoB - CAMPO.folgaY - CAMPO.linha / 2;
  tl.set(fora, {display: "inline"}, at(fToque * QD));
  tl.fromTo(pula, {y: cy - linhaY, scale: 0.8, opacity: 0}, {y: 0, scale: 1, opacity: 1, duration: 0.17 * T.k, ease: "power3.out", immediateRender: false}, at(fToque * QD));
  tl.fromTo(cursor, {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, at(fToque * QD));
  if (fToque + 5 < fEnvia) tl.fromTo(cursor, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at((fToque + 5) * QD));

  // o enviar: um toque na seta, ela acende no destaque, e o teclado cai, sumindo um quadro antes do corte
  var d2 = dedo(KX + KW - 12 - ENVIA / 2, campoB - (CAMPO.linha + 2 * CAMPO.folgaY) / 2);
  if (fEnvia - 3 > fToque + 3) {
    tl.fromTo(d2, {opacity: 0, scale: 1.5}, {opacity: 1, scale: 1, duration: 3 * QD, ease: "power2.out", immediateRender: false}, at((fEnvia - 3) * QD));
    tl.to(d2, {scale: 0.84, opacity: 0, duration: 0.12 * T.k, ease: "power2.out"}, at(fEnvia * QD));
  }
  tl.fromTo(envW, {scale: 0.82}, {scale: 1, duration: 0.18 * T.k, ease: "back.out(2.2)", immediateRender: false}, at(fEnvia * QD));
  tl.fromTo(envAcesa, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(fEnvia * QD));
  if (fToque + 5 < fEnvia) tl.fromTo(cursor, {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, at(fEnvia * QD));
  tl.to(tudo, {y: FORA, duration: T.fim - T.cai, ease: "power3.in"}, at(T.cai));

  // os pulsos: liga e desliga, cada um num quadro só dele
  pulsos.forEach(function (l) {
    l.iv.forEach(function (v) {
      tl.set(l.alvo, l.liga, at(v[0] * QD));
      if (l.pop) tl.fromTo(l.pop, {scale: 0.86}, {scale: 1, duration: QD, ease: "none", immediateRender: false}, at(v[0] * QD));
      tl.set(l.alvo, l.desliga, at(v[1] * QD));
    });
  });
};
})();
