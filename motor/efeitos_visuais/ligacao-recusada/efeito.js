/* Ligação recusada (Amanda, 2026-12-06; camada "acima"; base: a lógica de um efeito do Reel kit, reescrita aqui). O
   celular dela toca no meio da frase e ela nem liga: um aviso de ligação desce no topo da tela e pousa, e vibra em pares
   (dois tremidinhos pros lados, como um celular na mesa; o fone de atender balança e um anel pulsa em volta dele) enquanto
   ela continua falando. Perto do corte um toque cai no recusar, o aviso amassa embaixo do dedo e vai embora, e uma
   plaquinha "Ligação recusada" aparece no lugar dele e some antes do corte. A graça é ela não reagir.
   O lugar é o espaço livre acima da cabeça que o editor dá (a caixa do efeito); sem espaço ali, embaixo do queixo. Acima
   da cabeça o aviso desce do topo da tela e sai voando pra cima; embaixo do queixo ele surge no lugar e sai pro lado,
   pra nunca passar pelo rosto. O aviso diminui pra caber na caixa. A foto do contato são as iniciais de quem liga, na
   cor do texto do vídeo (sem nome, ou "desconhecido": o bonequinho). Sons: vibra (um por par), toque, sai e aviso (nesta
   pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro, então o toque cai num tempo fixo do fim).
   params: texto (quem está ligando), aviso (a plaquinha do fim), fonte (o motor manda _familia e _peso), fundo (o aviso
   e a plaquinha), cor (a foto do contato), recusar e atender (os dois botões), sons. Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var LARG = 900, ALT = 164;    // px: o aviso no tamanho cheio (diminui pra caber na caixa que o editor dá)
  var MENOR = 0.45;             // o aviso nunca diminui mais que isso
  var RAIO = 40;                // px: o canto do aviso
  var FOTO = 108;               // px: a foto do contato
  var BOTAO = 104;              // px: os botões recusar e atender
  var MARGEM = 28, VAO_BOTAO = 20, VAO_TEXTO = 26;   // px: a margem de dentro, o vão entre os botões e entre a foto e o nome
  var LETRA_NOME = 46, LETRA_LINHA = 32;             // px: o nome e a linha de baixo
  var ALT_AVISO = 68, LETRA_AVISO = 36, ICONE = 44;  // px: a plaquinha do fim
  var LINHA = "Ligação recebida";                    // a linha embaixo do nome
  var CHEGA = 0.44;             // s depois do começo do quadro: o aviso pousa (o 1º tremor)
  var DESCE = 0.17;             // s: a queda do aviso (começa 0,07 s antes de pousar, com um leve quique)
  var TOQUE = 0.97;             // s antes do corte: o toque no recusar
  var SOME = 0.49;              // s antes do corte: a plaquinha já sumiu
  var CADA = 0.62;              // s entre dois pares de tremor (um motor de verdade mantém o ritmo)
  var LIGA = 5, PARA = 2;       // quadros: 5 tremendo, 2 parado, 5 tremendo (o mesmo ritmo do som vibra.wav)
  var TREME = 6;                // px: o tremor pros lados no pico (bem pequeno)
  var FORCA = [0.62, 0.92, 1, 0.9, 0.55];   // a força do tremor em cada um dos 5 quadros
  var GIRA = 9;                 // graus: o quanto o fone verde balança
  var ANEL = [1.5, 0.45, 0.85]; // o halo em volta do atender a cada par: até quanto cresce, em quantos s some e a força no começo
  var CURTO = 1.9;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var MESMA_LUZ = 0.25;         // botão ou foto com a luz mais perto que isso da do aviso ganha um aro fino na cor da letra
  var SEGURO_TOPO = 0.12;       // a área segura de cima (config.AREA_SEGURA): caixa colada nela = acima da cabeça
  var W = 1080, H = 1920, QD = 1 / 30;

  // o fone (num quadrado de 64): no gancho, o arco pra cima e as duas pontas pra baixo; girado, é o fone de atender
  var FONE = "M7 39 C7 30 18 23 32 23 C46 23 57 30 57 39 L57 42 Q57 45 54 45 L45 45 Q42 45 42 42 L42 37 " +
             "C36 35 28 35 22 37 L22 42 Q22 45 19 45 L10 45 Q7 45 7 42 Z";
  var PESSOA = '<circle cx="54" cy="43" r="18"/><path d="M17 108 C19 82 35 71 54 71 C73 71 89 82 91 108 Z"/>';

  // os tempos: a mesma conta pro desenho e pros sons; em quadro curto tudo encolhe junto
  function tempos(duracao) {
    var k = Math.min(1, duracao / CURTO), D = duracao / k;      // D: o quadro "de casa" (nunca menor que CURTO)
    var toque = D - TOQUE, pares = [], t = CHEGA;
    while (t + (2 * LIGA + PARA) * QD <= toque - 0.02 || !pares.length) { pares.push(t * k); t += CADA; }
    return {k: k, chega: CHEGA * k, toque: toque * k, some: (D - SOME) * k, pares: pares};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["ligacao-recusada"] = function (p, inicio, duracao) {
    var T = tempos(duracao);
    return T.pares.map(function (t) { return [inicio + t, "vibra.wav"]; })
      .concat([[inicio + T.toque, "toque.wav"], [inicio + T.toque + 0.12 * T.k, "aviso.wav"], [inicio + T.toque + 0.1 * T.k, "sai.wav"]]);
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function clara(c) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2] > 0.4;
  }
  function luz(c) { var n = parseInt(c.slice(1), 16); return (0.2126 * (n >> 16 & 255) + 0.7152 * (n >> 8 & 255) + 0.0722 * (n & 255)) / 255; }
  function sobre(c) { return clara(c) ? "#141414" : "#FFFFFF"; }    // o que se desenha dentro de uma cor: preto ou branco, o que aparecer
  // as iniciais de quem liga (até 2: a 1ª e a última palavra que não é de ligação); "" = o bonequinho
  function iniciais(nome) {
    if (!nome || /desconhecid|privad|an[oô]nim/i.test(nome)) return "";
    var w = nome.split(/\s+/).filter(function (x) { return /[A-Za-zÀ-ÿ0-9]/.test(x); });
    var g = w.filter(function (x) { return x.replace(/[^A-Za-zÀ-ÿ0-9]/g, "").length > 2; });
    if (!g.length) g = w;
    if (!g.length) return "";
    var a = g[0].replace(/[^A-Za-zÀ-ÿ0-9]/g, "").charAt(0), b = g.length > 1 ? g[g.length - 1].replace(/[^A-Za-zÀ-ÿ0-9]/g, "").charAt(0) : "";
    return (a + b).toUpperCase();
  }

  window.EFEITOS["ligacao-recusada"] = function (el, p, inicio, duracao, tl) {
    var T = tempos(duracao), k = T.k;
    var fundo = hex(p.fundo, "#141414"), corFoto = hex(p.cor, "#FFFFFF"), red = hex(p.recusar, "#FFFFFF"), green = hex(p.atender, "#FFFFFF");
    var letra = sobre(fundo), apagada = clara(fundo) ? "rgba(20,20,20,.6)" : "rgba(255,255,255,.62)";
    var fam = (p._familia ? '"' + p._familia + '", ' : "") + "sans-serif", peso = p._peso || 700;
    var nome = String(p.texto || "Número desconhecido"), aviso = String(p.aviso || "Ligação recusada");

    // o lugar pelo que o editor dá (% da tela de 1080×1920), nunca pelo que o navegador mede
    var bx = parseFloat(el.style.left) / 100 * W || 91, by = parseFloat(el.style.top) / 100 * H || SEGURO_TOPO * H;
    var bw = parseFloat(el.style.width) / 100 * W || 898, bh = parseFloat(el.style.height) / 100 * 1920 || ALT;
    var emCima = by <= SEGURO_TOPO * H + 4;                     // acima da cabeça (senão, embaixo do queixo)
    var s = Math.max(MENOR, Math.min(1, bw / LARG, bh / ALT));
    function v(x) { return Math.round(x * s * 10) / 10; }
    var cw = v(LARG), ch = v(ALT), x0 = Math.round((bw - cw) / 2 * 10) / 10;
    var foto = v(FOTO), bt = v(BOTAO), mg = v(MARGEM), btY = (ch - bt) / 2;
    var recX = cw - mg - bt - v(VAO_BOTAO) - bt, atX = cw - mg - bt, txX = mg + foto + v(VAO_TEXTO);
    var cabe = recX - v(VAO_BOTAO) - txX;                       // a largura que o nome tem

    function div(css, pai, html) { var d = document.createElement("div"); d.style.cssText = css; if (html) d.innerHTML = html; (pai || el).appendChild(d); return d; }
    function fone(rot, esc, cor) {    // o fone dentro do botão: preto ou branco pela luz do botão (lê em qualquer cor)
      var g = Math.round(64 * esc * 10) / 10;
      return '<svg width="' + g + '" height="' + g + '" viewBox="0 0 64 64" style="display:block"><path d="' + FONE + '" fill="' + sobre(cor) + '" transform="rotate(' + rot + ' 32 32)"/></svg>';
    }
    // botão quase da cor do aviso (ela escolheu as duas parecidas): um aro fino na cor da letra, pra o botão não sumir
    function aro(cor) { return Math.abs(luz(cor) - luz(fundo)) >= MESMA_LUZ ? "" : "box-shadow:inset 0 0 0 " + v(3) + "px " + letra + ";"; }
    function botao(x, cor, rot, esc) {
      var w = div("position:absolute;left:" + x + "px;top:" + btY + "px;width:" + bt + "px;height:" + bt + "px;", card);
      var anel = div("position:absolute;inset:0;border-radius:50%;background:" + cor + ";opacity:0;", w);   // o halo que pulsa atrás do botão
      var disco = div("position:absolute;inset:0;border-radius:50%;background:" + cor + ";" + aro(cor), w);
      var gl = div("position:absolute;inset:0;display:flex;align-items:center;justify-content:center;", disco, fone(rot, bt / 64 * esc, cor));
      var escuro = div("position:absolute;inset:0;border-radius:50%;background:#000;opacity:0;", disco);
      return {w: disco, anel: anel, gl: gl, escuro: escuro};
    }

    // a plaquinha do fim, no lugar do aviso (por baixo dele: aparece quando ele vai embora)
    var pAlt = v(ALT_AVISO), pRow = div("position:absolute;left:" + x0 + "px;top:" + Math.round(ch / 2 - pAlt / 2) + "px;width:" + cw +
      "px;height:" + pAlt + "px;display:flex;justify-content:center;");
    var pill = div("display:flex;align-items:center;height:" + pAlt + "px;padding:0 " + v(26) + "px 0 " + v(12) + "px;border-radius:" + pAlt / 2 +
      "px;background:" + fundo + ";box-shadow:0 8px 20px rgba(0,0,0,.24),inset 0 0 0 1.5px rgba(255,255,255,.08);opacity:0;", pRow);
    div("flex:none;width:" + v(ICONE) + "px;height:" + v(ICONE) + "px;border-radius:50%;background:" + red + ";display:flex;align-items:center;justify-content:center;" + aro(red),
      pill, fone(0, v(ICONE) / 64 * 0.66, red));
    var pTxt = div("margin-left:" + v(14) + "px;white-space:nowrap;font-family:" + fam + ";font-weight:" + peso + ";font-size:" + v(LETRA_AVISO) +
      "px;line-height:" + pAlt + "px;letter-spacing:-.01em;color:" + letra + ";", pill);
    pTxt.textContent = aviso;

    // o aviso: a caixa que voa, a que treme por dentro, e o cartão
    var cardw = div("position:absolute;left:" + x0 + "px;top:0;width:" + cw + "px;height:" + ch + "px;opacity:0;");
    var treme = div("position:absolute;inset:0;", cardw);
    var card = div("position:absolute;inset:0;background:" + fundo + ";border-radius:" + v(RAIO) + "px;box-shadow:0 14px 34px rgba(0,0,0,.26)," +
      "0 2px 6px rgba(0,0,0,.16),inset 0 0 0 1.5px rgba(255,255,255,.08);", treme);
    var ini = iniciais(nome), ft = div("position:absolute;left:" + mg + "px;top:" + (ch - foto) / 2 + "px;width:" + foto + "px;height:" + foto +
      "px;border-radius:50%;overflow:hidden;background:" + corFoto + ";display:flex;align-items:center;justify-content:center;" + aro(corFoto), card);
    if (ini) {
      ft.style.cssText += "font-family:" + fam + ";font-weight:" + peso + ";font-size:" + v(ini.length > 1 ? 40 : 48) + "px;letter-spacing:.02em;color:" +
        sobre(corFoto) + ";";
      ft.textContent = ini;
    } else {
      ft.innerHTML = '<svg width="' + foto + '" height="' + foto + '" viewBox="0 0 108 108" style="display:block" fill="' +
        (clara(corFoto) ? "rgba(20,20,20,.55)" : "rgba(255,255,255,.85)") + '">' + PESSOA + "</svg>";
    }
    var nm = div("position:absolute;left:" + txX + "px;top:" + (ch / 2 - v(56)) + "px;white-space:nowrap;font-family:" + fam + ";font-weight:" + peso +
      ";font-size:" + v(LETRA_NOME) + "px;line-height:" + v(56) + "px;letter-spacing:-.02em;color:" + letra + ";transform-origin:0% 50%;", card);
    nm.textContent = nome;
    var ln = div("position:absolute;left:" + txX + "px;top:" + (ch / 2 + v(4)) + "px;white-space:nowrap;font-family:" + fam + ";font-weight:500;" +
      "font-size:" + v(LETRA_LINHA) + "px;line-height:" + v(42) + "px;color:" + apagada + ";transform-origin:0% 50%;", card);
    ln.textContent = LINHA;
    var rec = botao(recX, red, 0, 0.74), at = botao(atX, green, -135, 0.62);
    var dedo = div("position:absolute;left:" + (recX + bt / 2 - v(46)) + "px;top:" + (ch / 2 - v(46)) + "px;width:" + v(92) + "px;height:" + v(92) +
      "px;border-radius:50%;background:" + (clara(red) ? "rgba(20,20,20,.22);box-shadow:0 0 0 2px rgba(20,20,20,.6)" : "rgba(255,255,255,.3);box-shadow:0 0 0 2px rgba(255,255,255,.7)") +
      ";opacity:0;", card);   // o dedo aparece no recusar de qualquer cor

    // o nome e a linha cabem antes dos botões: medidos quando o aviso aparece (a fonte já carregou)
    var cv = document.createElement("canvas"), cx = cv.getContext("2d");
    function encaixe(txt, px, w) { cx.font = w + " " + px + "px " + fam; var m = cx.measureText(txt).width || px * 0.55 * txt.length; return Math.min(1, cabe / m); }
    var t0 = inicio + T.chega - 0.07 * k;                        // o aviso começa a descer
    tl.set(nm, {scale: function () { return encaixe(nome, v(LETRA_NOME), peso); }}, Math.max(inicio, t0 - QD));
    tl.set(ln, {scale: function () { return encaixe(LINHA, v(LETRA_LINHA), 500); }}, Math.max(inicio, t0 - QD));

    // a chegada: acima da cabeça desce do topo da tela; embaixo do queixo surge no lugar (nunca passa pelo rosto)
    var meioRec = (recX + bt / 2) + "px 50%", longe = by + ch + 60;
    tl.fromTo(cardw, {opacity: 0}, {opacity: 1, duration: QD, immediateRender: false}, t0);
    if (emCima) {
      tl.fromTo(cardw, {y: -longe, transformOrigin: meioRec}, {y: 0, duration: DESCE * k, ease: "back.out(1.25)", immediateRender: false}, t0);
    } else {
      tl.fromTo(cardw, {y: -v(30), scale: 0.92, transformOrigin: meioRec}, {y: 0, scale: 1, duration: 0.2 * k, ease: "back.out(1.6)", immediateRender: false}, t0);
    }

    // os pares de tremor: um comando por quadro (o tremidinho pros lados e o fone de atender balançando), e o anel pulsando
    var sinal = 1;
    T.pares.forEach(function (t) {
      [0, LIGA + PARA].forEach(function (b) {
        for (var i = 0; i < LIGA; i++) {
          sinal = -sinal;
          var ti = inicio + t + (b + i) * QD * k;
          tl.set(treme, {x: sinal * TREME * FORCA[i] * s, rotation: sinal * 0.2 * FORCA[i]}, ti);
          tl.set(at.gl, {rotation: sinal * GIRA * FORCA[i]}, ti);
        }
        var tf = inicio + t + (b + LIGA) * QD * k;
        tl.set(treme, {x: 0, rotation: 0}, tf);
        tl.set(at.gl, {rotation: 0}, tf);
      });
      tl.fromTo(at.anel, {scale: 1, opacity: ANEL[2]}, {scale: ANEL[0], opacity: 0, duration: ANEL[1] * k, ease: "power2.out", immediateRender: false}, inicio + t);
    });

    // o toque no recusar: o dedo chega, aperta, o botão afunda e escurece
    var tq = inicio + T.toque;
    tl.fromTo(dedo, {opacity: 0, scale: 1.7}, {opacity: 1, scale: 1, duration: 0.1 * k, ease: "power2.out", immediateRender: false}, tq - 0.1 * k);
    tl.to(dedo, {scale: 0.84, duration: 0.05 * k, ease: "power2.out"}, tq);
    tl.to(dedo, {scale: 1.2, opacity: 0, duration: 0.1 * k, ease: "power2.out"}, tq + 0.07 * k);
    tl.to(rec.w, {scale: 0.86, duration: 0.05 * k, ease: "power2.out"}, tq);
    tl.fromTo(rec.escuro, {opacity: 0}, {opacity: 0.22, duration: QD, immediateRender: false}, tq);

    // o aviso amassa embaixo do dedo e vai embora: pra cima (acima da cabeça) ou pro lado (embaixo do queixo)
    tl.to(cardw, {scaleY: 0.84, scaleX: 1.03, y: v(6), duration: 0.067 * k, ease: "power2.out"}, tq + 0.033 * k);
    if (emCima) tl.to(cardw, {y: -longe, scaleY: 1.05, scaleX: 0.97, duration: 0.17 * k, ease: "power2.in"}, tq + 0.1 * k);
    else tl.to(cardw, {x: W - bx - x0 + 40, y: 0, rotation: 3, scaleY: 1, scaleX: 1, duration: 0.2 * k, ease: "power2.in"}, tq + 0.1 * k);
    tl.fromTo(cardw, {opacity: 1}, {opacity: 0, duration: QD, immediateRender: false}, tq + 0.3 * k);

    // a plaquinha: pula no lugar do aviso enquanto ele sai, e some antes do corte
    var tp = tq + 0.034 * k;
    tl.fromTo(pill, {opacity: 0}, {opacity: 1, duration: QD, immediateRender: false}, tp);
    tl.fromTo(pill, {scale: 0.7}, {scale: 1, duration: 0.16 * k, ease: "back.out(1.8)", immediateRender: false}, tp);
    tl.to(pill, {scale: 0.86, opacity: 0, duration: 0.067 * k, ease: "power1.in"}, inicio + T.some - 0.067 * k);
  };
})();
