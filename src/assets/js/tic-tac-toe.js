/* Three on the Vine / Tres en racimo on /games/tic-tac-toe/ (src/pages/games-tic-tac-toe.njk): the page's Alpine component,
   "ticTacToe". The game's logic — the settings and the link, the board, the moves, the Harvest, the question cards, the
   computer, the series — is tic-tac-toe-core.js (window.GVTicTacToe, loaded just before this file; its API:
   aagrapevine-ops/r52/notes/game-core.md and the core's own header; tests/test_r52_tic_tac_toe_core.py); the games'
   shared pieces are games-core.js (window.GVGames) and games-ui.js (window.GVGamesUI: storage, the link, the live
   region, reduced motion, the wake lock, full screen, the fair random source). This file is the screen:
     · THE BOARD — a grid (role="grid": rows of squares, each square a button) of 3 × 3, 4 × 4 or 5 × 5 squares, one
       Tab stop (a roving tabindex: the arrow keys move between the squares, Home / End to a row's ends, Ctrl+Home /
       Ctrl+End to the first / last square), Enter or Space (or a tap) chooses one. A piece is its side's icon in its
       own SHAPE — a circle (grapes, coffee) or a diamond (leaves, books) — and colour; every square says in words what
       is on it (its aria-label: "Row 1, column 2: grape, Ana", "…: empty, a question on The Steps", "…, wilting",
       "…, in the winning line"). An empty square shows the small icon of its card's theme (Questions). A piece grows
       in (~250 ms), a harvested one falls away, the winning line is drawn as a growing vine (an SVG stroke, ~650 ms,
       with leaves) — and with reduced motion (the device's or the site's "Aa" panel's: GVGamesUI.reducedMotion) all of
       it is there at once.
     · A TURN — Questions off: the piece grows on the square chosen (GVTicTacToe.play). Questions on: the square's card
       opens in the question dialog (a native <dialog>, modal: the rest of the page — or of the presentation view — is
       out of reach while it is open; it lives inside the play area so it shows in full screen too): its theme, the
       question, the choices (A–D; in "Both", every line in both languages, the page's language first), "Ask for help"
       (once a game for each player: one wrong choice taken away, greyed out in its place) and "Choose another square"
       (Esc). An answer shows "Right!" or "Not quite — the answer is …" and the card's "Did you know?" line; Continue
       (the focus is on it) then grows the piece — or passes the turn — on the board, and the focus comes back to the
       board. Keys in the dialog: 1–4 or A–D answer, H asks for help, ↑ / ↓ move between the choices, Esc goes back.
     · THE COMPUTER (1 player: it is the second side) — it "thinks" GVTicTacToe.thinkMs (400–700 ms; a short moment with
       reduced motion) after choosing its square at once (GVTicTacToe.think: a node budget, never the clock), then grows
       its piece, or — Questions — opens its card in the dialog, "chooses" (GVTicTacToe.computerAnswer: right 55 / 75 /
       90 % of the time) and says plainly what it chose and whether it was right; Continue goes on. Nothing the
       visitor does reaches the board meanwhile; a new game or new settings cancel it (a generation number: a late
       timer of an older game does nothing). When it opens a game, it waits until the board is in sight (an
       IntersectionObserver): its card never comes up over #setup while the visitor is still choosing.
       Its 3 × 3 table of perfect play is filled while the page is idle (warm), not on its first move.
     · THE SERIES — the scoreboard (each side's wins with its name and piece, the draws, "Game 2 of 3", whose turn —
       in words, not colour; a screen reader hears each side as one line: "Grapes: 1 game won (turn)"), "Next game"
       and "New series" (the same deck of cards goes on through both: a card does not come back until every card was
       dealt); the series' end in words, with a small celebration of grapes and leaves (none with reduced motion).
       Kind words only: "Three on the vine! The grapes win." · "A draw — everybody stays on the vine." "Take turns"
       counts the games played since the page opened — a game counts once a move was made in it, so changing a
       setting before the first move never changes who starts.
     · THE SETTINGS (#setup) — GVTicTacToe.normalize on every change (a wrong value never gets in), kept in this browser
       (localStorage "gv-games:tic-tac-toe": { v, page, s } — the names too) and, once "Copy a link" is used, in the
       address's #hash (GVTicTacToe.encode: NEVER the names; a page opened with a link plays with its settings and keeps
       this browser's names). A change before the first move of a series starts the series again at once; later,
       the board and #setup say the new settings start with the next series ("Start a new series now"). The names and the
       pieces' look apply at once. Questions with fewer than 3 cards in reach: no game starts — the board says so,
       with each theme's count beside its chip. "Start over" asks first, in the page.
     · PRESENTATION MODE — the play area alone and big (the board as large as the screen allows): full screen
       (GVGamesUI.fullscreen), or, where the browser has none for an element (an iPhone), the page's own full view
       (.ttt-play.is-own); the screen stays on (GVGamesUI.wakeLock) while it lasts; Esc (or "Leave presentation mode")
       leaves.
     · PRINT A TABLE SET (#setup's fifth group; SPEC §G.4) — for a table with no screen: the board & pieces page (the
       board as big as the page allows, "How to play at the table" beside it, the pieces to cut out under them) and
       the question cards (8 a page, 2 × 4; the answer upside down at each card's foot), in English, Spanish or both.
       The pages are GVTicTacToe.printPlan's (the sizes in inches, the cards and their choices from the set's code —
       pcode: the same code, the same cards), drawn here (boardPage, cardsPage) into the print-only #ttt-print and
       fitted once laid out (fitHow: the rules' words; fitCards: each card's words, with its "Did you know?" while it
       fits; GVGamesUI.fitInfo: the Meetings & contact strip, on every page while the owner requires it — round 44,
       base.infoAlways). "Print, or save it as a document" (printNow) hands them to GVGamesUI.print; the browser's own
       Print (Ctrl+P, the menu) makes the same pages at once (GVGamesUI.watchPrint). The print settings (GVTicTacToe
       PRINT_KEYS) never change the game on the screen (gameKey leaves them out).
     · WHAT IS SAID — the site's one polite live region (GVGamesUI.announce): each move in words, the harvest, the
       wilting piece, the turn, the result; the dialog's own status line says the verdict. Presentation mode makes
       the rest of the page inert, never that live region (inertAround).
   window.GVTicTacToeReady = true says this file ran: the page's notice outside the component shows when it did not.
   The component's element comes with x-ignore (Alpine leaves it alone); this file takes it away on alpine:init — so a
   page whose script never arrived shows that notice, not a burst of errors.
   The cards (#ttt-data: ticTacToe.items, read and checked at build by eleventy/filters/tic-tac-toe.js) and the script's
   words (ttt.ui.*, the page's language) come from the page; the icons the script copies (the celebration's) from
   <template id="ttt-icons">. Every word from the CSV or typed goes in with x-text / textContent, never as HTML.
   Randomness only from GVGamesUI.randomUint32 (crypto), through GVTicTacToe.randFrom. */
(function () {
  "use strict";

  var SVGNS = "http://www.w3.org/2000/svg";
  var GAME = "tic-tac-toe";
  var FALL_MS = 480;          // a harvested piece falls away
  var VINE_MS = 700;          // the winning vine grows (CSS: areas/tic-tac-toe.css), then the focus may move on
  var ANSWER_MS = [800, 1200];  // how long the computer "chooses" an answer
  var QUICK_MS = 160;         // the computer's moments with reduced motion
  var PARTY_MS = 3200;        // the celebration's pieces are taken away after this
  var PARTY_N = 22;

  window.GVTicTacToeReady = true;
  // (before Alpine walks the page: the component's x-ignore off — the page's own, src/pages/games-tic-tac-toe.njk)
  document.addEventListener("alpine:init", function () {
    var app = document.querySelector(".ttt-app[x-ignore]");
    if (app) app.removeAttribute("x-ignore");
  });

  /* ---------------- small helpers ---------------- */
  function clone(v) { return JSON.parse(JSON.stringify(v)); }
  function fill(tpl, vars) {
    return String(tpl == null ? "" : tpl).replace(/\{(\w+)\}/g, function (m, k) {
      return vars && Object.prototype.hasOwnProperty.call(vars, k) && vars[k] != null ? String(vars[k]) : m;
    });
  }
  function svgEl(tag, attrs) {
    var el = document.createElementNS(SVGNS, tag);
    Object.keys(attrs || {}).forEach(function (k) { el.setAttribute(k, String(attrs[k])); });
    return el;
  }
  /** A fresh copy of one of the page's icons (<template id="ttt-icons">). */
  function icon(name) {
    var t = document.getElementById("ttt-icons");
    var src = t && t.content ? t.content.querySelector('[data-i="' + name + '"] svg') : null;
    return src ? src.cloneNode(true) : null;
  }
  function r2(n) { return Math.round(n * 10) / 10; }

  /** Presentation mode is a view of its own (full screen, or the page's own over everything): the rest of the page
   *  is inert meanwhile — no Tab to a button behind it, nothing read out from behind it — and given back after. */
  var madeInert = { present: [], dialog: [] };
  function inertAround(el, on, which) {
    var w = which || "present";
    if (!on) {
      madeInert[w].forEach(function (n) { n.inert = false; n.removeAttribute("inert"); });
      madeInert[w] = [];
      return;
    }
    for (var n = el; n && n.parentElement && n !== document.body; n = n.parentElement) {
      Array.prototype.forEach.call(n.parentElement.children, function (sib) {
        // (never the site's live region — app.js's [data-gv-live], or games-ui.js's own: the moves are said there)
        if (sib === n || sib.inert || sib.hasAttribute("inert") || /^(SCRIPT|STYLE|TEMPLATE)$/.test(sib.tagName) ||
            sib.hasAttribute("data-gv-live") || sib.hasAttribute("aria-live")) return;
        sib.inert = true;
        sib.setAttribute("inert", "");
        madeInert[w].push(sib);
      });
    }
  }

  /** The winning line as a vine: a wavy stroke from the first square's middle to the last's (a little past both), and
   *  small leaves along it, in the board's units (each square 100). */
  function vineShape(line, n) {
    var c0 = line[0], c1 = line[line.length - 1];
    var x0 = (c0 % n) * 100 + 50, y0 = Math.floor(c0 / n) * 100 + 50;
    var x1 = (c1 % n) * 100 + 50, y1 = Math.floor(c1 / n) * 100 + 50;
    var dx = x1 - x0, dy = y1 - y0, len = Math.sqrt(dx * dx + dy * dy) || 1;
    var ux = dx / len, uy = dy / len, px = -uy, py = ux;
    var ext = 34;
    x0 -= ux * ext; y0 -= uy * ext; x1 += ux * ext; y1 += uy * ext;
    len += ext * 2;
    var waves = Math.max(2, Math.round(len / 110)), amp = 9, steps = waves * 10, d = "";
    var at = function (t, off) {
      var w = Math.sin(t * Math.PI * 2 * waves) * amp + (off || 0);
      return { x: x0 + ux * len * t + px * w, y: y0 + uy * len * t + py * w };
    };
    for (var i = 0; i <= steps; i++) {
      var p = at(i / steps);
      d += (i ? " L" : "M") + r2(p.x) + " " + r2(p.y);
    }
    var leaves = [];
    var spots = Math.max(3, line.length + 1);
    for (var j = 1; j <= spots; j++) {
      var t = j / (spots + 1), side = j % 2 ? 1 : -1;
      var b = at(t);
      // a leaf: from the vine outwards, two curves meeting at its tip
      var tipX = b.x + px * side * 30 + ux * 10, tipY = b.y + py * side * 30 + uy * 10;
      var mx = (b.x + tipX) / 2, my = (b.y + tipY) / 2;
      var wx = ux * 9, wy = uy * 9;
      leaves.push({
        d: "M" + r2(b.x) + " " + r2(b.y) + " Q" + r2(mx + wx) + " " + r2(my + wy) + " " + r2(tipX) + " " + r2(tipY) +
          " Q" + r2(mx - wx) + " " + r2(my - wy) + " " + r2(b.x) + " " + r2(b.y) + "Z",
        delay: Math.round(VINE_MS * (0.35 + 0.55 * t)),
      });
    }
    return { d: d, leaves: leaves };
  }

  /* ---------------- printing: a table set's pages ---------------- */
  // the "How to play at the table" box's words (one language, two), then smaller by PT_STEP down to HOW_MIN; a card's
  // question (one language, two: its choices half a point smaller, its answer a point and a half), its notes kept
  // down to NOTE_MIN, then the card goes on without them down to 7 pt (GVGames.MIN_PT). (NOTE_MIN is high on purpose:
  // the question is read aloud at the table, the note is a bonus — a card never shrinks far below its neighbours to
  // keep one)
  var HOW_PT = [9.5, 8.5], HOW_MIN = 7, PT_STEP = 0.25;
  var CARD_PT = { 1: [10.5, 10, 9.5, 9, 8.5, 8, 7.5, 7], 2: [8.5, 8, 7.5, 7] };
  var NOTE_MIN = { 1: 9, 2: 8 };
  // (what a box keeps to spare, in CSS px, once its words are in — Chrome's print lays the words out again, a hair
  // wider —; a card's choices keep their own room under them, CSS: 0.05in. Measured in the layout's own units —
  // offsetTop, offsetHeight —: in Chrome's print, where the browser's own Print makes the pages, rectangles are scaled)
  var SLACK = 2, OPTS_GAP = 0.05 * 96;
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  /** A copy of one of the page's icons for a printed page, with classes of its own. */
  function sheetIcon(name, cls) {
    var i = icon(name);
    if (i) i.setAttribute("class", "icon " + cls);
    return i;
  }
  /** Two texts that read the same (a name in both languages: said once). */
  function same(a, b) { return String(a || "").trim().toLowerCase() === String(b || "").trim().toLowerCase(); }
  /** A line in each of the set's languages (v.w: their words), " · " between them: said once where they read the same,
   *  and a lead they share ("5 × 5, ") said once too — "5 × 5, four in a row · cuatro en línea". */
  function inLangs(list) {
    var out = [];
    list.forEach(function (t) { if (t && !out.some(function (x) { return same(x, t); })) out.push(t); });
    var cut = out.length > 1 ? out[0].indexOf(", ") : -1, lead = cut > 0 ? out[0].slice(0, cut + 2) : "";
    if (lead && out.every(function (t) { return t.indexOf(lead) === 0; })) {
      return lead + out.map(function (t) { return t.slice(lead.length); }).join(" · ");
    }
    return out.join(" · ");
  }
  /** A run of words in a language (its lang said, for a screen reader and the hyphens). */
  function span(cls, text, lang) { var e = el("span", cls, text); if (lang) e.lang = lang; return e; }
  /** A printed page: <article class="gm-sheet ttt-sheet"> on its paper, its head (the grapes, the title — in both
   *  languages for a "both" set —, the line under it). v: the run's view (printView). */
  function sheetFrame(v, kind, sub) {
    var a = el("article", "gm-sheet ttt-sheet"), box = v.plan.box;
    a.lang = v.langs[0];
    a.setAttribute("data-kind", kind);
    a.setAttribute("data-pieces", v.plan.pieces);
    a.setAttribute("data-langs", String(v.langs.length));
    a.style.cssText = "--pw:" + box.page.w + "in;--ph:" + box.page.h + "in;--m:" + box.margin + "in";
    var h = el("header", "gm-sheet-head"), logo = el("span", "gm-sheet-logo");
    logo.setAttribute("aria-hidden", "true");
    var gr = sheetIcon("grapes", "ttt-logo-svg");
    if (gr) logo.appendChild(gr);
    h.appendChild(logo);
    var ts = el("div", "gm-sheet-titles");
    ts.appendChild(el("p", "gm-sheet-title", v.w.map(function (w) { return w.title; }).join(" · ")));
    ts.appendChild(el("p", "gm-sheet-sub", sub));
    h.appendChild(ts);
    a.appendChild(h);
    return a;
  }
  /** The Meetings & contact strip (the set's room for it: plan.strip — in the set's first language, as every game's)
   *  and the small print, "© 2026 …" at its right. meta(L, w) → which page it is, in a language: a "both" set says it in
   *  both, the second in italics after " / ". */
  function sheetEnd(a, v, meta) {
    var strip = v.plan.strip ? v.U.contactStrip(v.langs[0], v.plan.strip) : null;
    if (strip) a.appendChild(strip);
    var f = el("footer", "gm-sheet-foot"), pm = el("p", "gm-sheet-meta");
    v.langs.forEach(function (Lx, j) { pm.appendChild(span(j ? "is-alt" : "", (j ? " / " : "") + meta(Lx, v.w[j], j), Lx)); });
    f.appendChild(pm);
    var copy = v.U.copyright();
    if (copy) f.appendChild(el("p", "gm-sheet-copy", copy));
    a.appendChild(f);
  }
  /** The board & pieces page (the same markup as the page's no-JS sample: games-tic-tac-toe.njk boardSheet). */
  function boardPage(v, n) {
    var b = v.plan.board, w0 = v.w[0];
    var a = sheetFrame(v, "board", v.w.map(function (w) { return w.sub_board; }).join(" · ") + " · " +
      inLangs(v.w.map(function (w) { return w["size_" + b.n]; })));
    var body = el("div", "gm-sheet-body ttt-pb");
    body.style.cssText = "--side:" + b.side + "in;--how:" + b.how.w + "in;--gap:" + b.gap + "in;--tile:" + b.tile + "in;--cols:" +
      b.cols + ";--rows:" + b.rows + ";--ic:" + b.icon + "in;--sw:" + b.sw;
    var top = el("div", "ttt-pb-top");
    var svg = svgEl("svg", { "class": "ttt-pboard", viewBox: "0 0 " + b.n + " " + b.n, role: "img", "aria-label": fill(w0.board, { n: b.n }) });
    svg.appendChild(svgEl("rect", { "class": "ttt-pboard-frame", x: 0, y: 0, width: b.n, height: b.n, rx: 0.05, "vector-effect": "non-scaling-stroke" }));
    for (var i = 1; i < b.n; i++) {
      svg.appendChild(svgEl("line", { x1: i, y1: 0, x2: i, y2: b.n, "vector-effect": "non-scaling-stroke" }));
      svg.appendChild(svgEl("line", { x1: 0, y1: i, x2: b.n, y2: i, "vector-effect": "non-scaling-stroke" }));
    }
    top.appendChild(svg);
    var how = el("div", "ttt-phow");
    how.setAttribute("data-langs", String(v.w.length));
    v.w.forEach(function (w, j) {
      var inner = el("div", "ttt-phow-in");
      inner.lang = v.langs[j];
      inner.appendChild(el("p", "ttt-phow-h", w.how_h));
      var ol = el("ol", "ttt-phow-list");
      ["how1_" + v.plan.pieces, "how2_" + (b.k === 3 ? 3 : 4), "how3", "how4", "how5"].forEach(function (k) { ol.appendChild(el("li", "", w[k])); });
      inner.appendChild(ol);
      how.appendChild(inner);
    });
    top.appendChild(how);
    body.appendChild(top);
    var pc = el("div", "ttt-pieces"), ph = el("p", "ttt-pieces-h");
    var sc = sheetIcon("scissors", "ttt-pieces-ic");
    if (sc) ph.appendChild(sc);
    v.w.forEach(function (w, j) { ph.appendChild(span(j ? "is-alt" : "", (j ? "· " : "") + w.pieces_h + " · " + fill(w.pieces_n, { n: b.per }), v.langs[j])); });
    pc.appendChild(ph);
    var grid = el("div", "ttt-tiles");
    b.tiles.forEach(function (t) {
      var tile = el("span", "ttt-tile is-p" + t.p + (t.t ? " is-t" : "") + (t.l ? " is-l" : ""));
      tile.style.gridArea = (t.r + 1) + "/" + (t.c + 1);
      tile.appendChild(el("span", "ttt-tile-sh"));
      var ic = sheetIcon(v.plan.icons[t.p], "ttt-tile-ic");
      if (ic) tile.appendChild(ic);
      grid.appendChild(tile);
    });
    pc.appendChild(grid);
    body.appendChild(pc);
    a.appendChild(body);
    sheetEnd(a, v, function (Lx) { return v.U.sheetWord(Lx, "page_of", { n: n, total: v.plan.total }); });
    return a;
  }
  /** One question card: its theme and number, the question, the choices, the answer (upside down: CSS) and its notes. */
  function cardEl(v, c) {
    var L0 = v.langs[0], L1 = v.langs[1] || "";
    var box = el("section", "ttt-card");
    box.setAttribute("data-theme", c.theme);
    var top = el("p", "ttt-card-top"), ic = sheetIcon(c.icon, "ttt-card-ic");
    if (ic) top.appendChild(ic);
    var names = [];
    v.w.forEach(function (w) { var t = w["theme_" + c.theme] || ""; if (t && !names.some(function (x) { return same(x, t); })) names.push(t); });
    top.appendChild(el("span", "ttt-card-th", names.join(" · ")));
    top.appendChild(el("span", "ttt-card-n", String(c.n)));
    box.appendChild(top);
    var q0 = el("p", "ttt-card-q", c.q[L0]);
    q0.lang = L0;
    box.appendChild(q0);
    if (L1) {
      var q1 = el("p", "ttt-card-q is-alt", c.q[L1]);
      q1.lang = L1;
      box.appendChild(q1);
    }
    var ol = el("ol", "ttt-card-opts");
    c.choices.forEach(function (ch, i) {
      var li = el("li"), o = el("span", "ttt-card-o");
      li.appendChild(el("span", "ttt-card-k", "ABCD".charAt(i)));
      o.appendChild(span("", ch[L0], L0));
      if (L1 && !same(ch[L0], ch[L1])) o.appendChild(span("is-alt", " / " + ch[L1], L1));
      li.appendChild(o);
      ol.appendChild(li);
    });
    box.appendChild(ol);
    var ans = el("div", "ttt-card-ans"), right = c.choices[c.right] || {}, pa = el("p", "ttt-card-a");
    pa.appendChild(el("b", "", v.w.map(function (w) { return w.answer; }).join(" · ") + ": " + c.letter));
    pa.appendChild(span("", " " + (right[L0] || ""), L0));
    if (L1 && !same(right[L0], right[L1])) pa.appendChild(span("", " / " + (right[L1] || ""), L1));
    ans.appendChild(pa);
    v.langs.forEach(function (Lx, j) {
      if (!c.note[Lx]) return;
      var p = el("p", "ttt-card-note" + (j ? " is-alt" : ""));
      p.lang = Lx;
      p.appendChild(el("b", "", v.w[j].note));
      p.appendChild(document.createTextNode(" " + c.note[Lx]));
      ans.appendChild(p);
    });
    box.appendChild(ans);
    return box;
  }
  /** A page of question cards (CARDS_PAGE: 8, 2 × 4). */
  function cardsPage(v, pg, n) {
    var a = sheetFrame(v, "cards", v.w.map(function (w) { return w.sub_cards; }).join(" · "));
    var body = el("div", "gm-sheet-body ttt-cards");
    body.style.cssText = "--card-w:" + v.plan.card.w + "in;--card-h:" + v.plan.card.h + "in";
    pg.cards.forEach(function (ix) { body.appendChild(cardEl(v, v.plan.cards[ix])); });
    a.appendChild(body);
    sheetEnd(a, v, function (Lx, w, j) {
      var t = v.U.sheetWord(Lx, "page_of", { n: n, total: v.plan.total }) + " · " +
        fill(pg.from === pg.to ? w.card_of : w.cards_of, { from: pg.from, to: pg.to, total: v.plan.cards.length, code: v.plan.code });
      // (the second language leaves out the code — said once, in the first —: the line stays one line, beside the ©)
      var cut = t.lastIndexOf(" · ");
      return j && cut > 0 && t.slice(cut).indexOf(v.plan.code) >= 0 ? t.slice(0, cut) : t;
    });
    return a;
  }
  /** The rules' words at the biggest size that fits their box (HOW_PT, down to HOW_MIN) → true when they fit: what is
   *  left under the last words, inside the box's padding, is SLACK or more. */
  function fitHow(a) {
    var how = a.querySelector(".ttt-phow");
    if (!how || !how.lastElementChild) return true;
    var pad = parseFloat(getComputedStyle(how).paddingBottom) || 0, last = how.lastElementChild;
    for (var pt = HOW_PT[how.getAttribute("data-langs") === "2" ? 1 : 0]; pt >= HOW_MIN - 1e-9; pt -= PT_STEP) {
      how.style.setProperty("--hpt", pt + "pt");
      var left = how.clientHeight - pad - (last.offsetTop + last.offsetHeight);
      if (left >= SLACK) { how.setAttribute("data-fit", "1"); return true; }
    }
    how.setAttribute("data-fit", "0");
    return false;
  }
  /** Each card's words at the biggest size that fits it, its "Did you know?" lines while they fit (data-note: 2 all, 1
   *  the first language's, 0 none) → true when every card fits (data-fit="1"). */
  function fitCards(a, two) {
    var sizes = CARD_PT[two ? 2 : 1], modes = two ? [2, 1, 0] : [2, 0], all = true;
    Array.prototype.forEach.call(a.querySelectorAll(".ttt-card"), function (c) {
      var done = false;
      for (var m = 0; m < modes.length && !done; m++) {
        var least = modes[m] ? NOTE_MIN[two ? 2 : 1] : 7;
        c.setAttribute("data-note", String(modes[m]));
        for (var i = 0; i < sizes.length && !done && sizes[i] >= least - 1e-9; i++) {
          c.style.setProperty("--cq", sizes[i] + "pt");
          // (the answer sits at the card's foot — an automatic margin above it —: the room between the choices and it)
          var opts = c.querySelector(".ttt-card-opts"), ans = c.querySelector(".ttt-card-ans");
          done = !!(opts && ans) && ans.offsetTop - (opts.offsetTop + opts.offsetHeight) >= OPTS_GAP + SLACK - 0.01 &&
            c.scrollHeight <= c.clientHeight + 0.5 && c.scrollWidth <= c.clientWidth + 0.5;
        }
      }
      c.setAttribute("data-fit", done ? "1" : "0");
      if (!done) all = false;
    });
    return all;
  }

  /* ---------------- the component ---------------- */
  document.addEventListener("alpine:init", function () {
    var Alpine = window.Alpine;

    Alpine.data("ticTacToe", function (pageLang) {
      // outside Alpine's reactivity: the core, the page's data, the random source, timers, the generation
      var T = null, G = null, U = null, D = null, items = [], byId = {}, rand = null, base = null;
      var L = pageLang === "es" ? "es" : "en";
      var OL = L === "es" ? "en" : "es";
      // (io: the computer's opening move waiting for the board to come into sight; deck: the last deck, kept across a
      // series' end and a blocked spell — a used card does not come back until every card was dealt; warm: the 3 × 3
      // computer's table filled while the page is idle)
      var K = { think: 0, answer: 0, fall: 0, after: 0, save: 0, party: 0, followLink: false, gen: 0, dialog: false, closing: 0,
        io: null, deck: null, warm: false, plan: null };

      return {
        broken: false,
        s: {},            // the settings (normalized: what #setup shows, what is kept)
        gs: {},           // the settings the series is played with
        st: null,         // the game's state (GVTicTacToe's; replaced, never edited)
        sr: null,         // the series
        played: 0,        // games played since the page opened — a game counts once a move was made in it ("Take
                          // turns": who starts; a game started again before its first move, a setting changed, does not)
        blocked: false,   // Questions with too few cards in reach: no game
        pending: false,   // new settings wait for the next series
        focus: 0,         // the board's one Tab stop
        thinking: false,  // the computer is choosing its square
        q: null,          // the question shown: { data (GVTicTacToe.question's), who ("ask" | "computer"), phase ("ask" |
                          // "choosing" | "done"), picked, right, res (GVTicTacToe.answer's), said }
        fall: null,       // a harvested piece falling away: { cell, player }
        note: "",         // a short note under the board (the cards shuffled again)
        presenting: false,
        ownView: false,
        asking: false,    // "Start over" is asking
        busy: false,      // a printed set is being made
        codeDraft: "",    // the printed set's code as typed (s.pcode once it is one)
        codeErr: false,

        /* ================= start-up ================= */
        init: function () {
          var self = this;
          T = window.GVTicTacToe; G = window.GVGames; U = window.GVGamesUI;
          D = U ? U.readJson("ttt-data") : null;
          if (!T || !G || !U || !D || !Array.isArray(D.items) || U.randomUint32() === null) { this.broken = true; return; }
          items = D.items;
          items.forEach(function (it) { if (it && it.id) byId[it.id] = it; });
          rand = T.randFrom(function () { return U.randomUint32(); });
          // (infoAlways: the owner's rule — the Meetings & contact strip on every printed page, whatever a link or this
          // browser kept: round 44)
          base = { qlang: L, infoAlways: U.infoAlways() };
          var saved = U.storage.get(GAME);
          var kept = saved && saved.s && typeof saved.s === "object" ? saved.s : null;
          var s = T.fromHash(location.hash, base);
          K.followLink = !!s;
          if (s) {
            // (a link never holds the names: this browser's stay)
            if (kept) s.names = T.normalize({ names: kept.names }, base).names;
          } else if (kept) {
            var raw = clone(kept);
            // (the cards' language follows the page's when it was chosen on the other language's page — "Both" stays)
            if (saved.page !== L && raw.qlang !== "both") raw.qlang = L;
            s = T.normalize(raw, base);
          } else {
            s = T.normalize({}, base);
          }
          // (a printed set's code: drawn once, then kept — a link holds it)
          var drew = !s.pcode;
          if (drew) s.pcode = G.newCode(rand);
          this.s = s;
          this.codeDraft = s.pcode;
          if (drew && !K.followLink) this.save();
          this.newSeries(true);
          // a link pasted into this tab's address (a #hash only: no reload); "#play", "#setup" are no link of the game
          window.addEventListener("hashchange", function () {
            var n = T.fromHash(location.hash, base);
            if (!n) return;
            K.followLink = true;
            n.names = clone(self.s.names);
            if (!n.pcode) n.pcode = self.s.pcode;
            self.s = n;
            self.codeDraft = n.pcode;
            self.codeErr = false;
            self.save();
            self.newSeries(true);
          });
          // presentation mode: Esc leaves full screen (the browser's own), and the page's own view
          U.onFullscreenChange(function (on) { if (!on && self.presenting && !self.ownView) self.present(false); });
          window.addEventListener("keydown", function (e) { self.key(e); });
          // the browser's own Print (Ctrl+P, the menu): the table set's pages, made at once
          U.watchPrint(GAME, {
            prepare: function () {
              self.codeDone();
              return self.fill() ? { paper: self.s.paper, orient: "portrait" } : null;
            },
            cleanup: function () { self.empty(); self.busy = false; },
          });
        },

        /* ================= words ================= */
        ui: function (k, vars) { return fill(D && D.ui ? D.ui[k] : "", vars); },
        word: function (k, vars) { return U ? U.ui(k, vars) : ""; },
        pieceKey: function (p, set) { return T ? T.PIECES[(set || this.gs).pieces || "vine"].words[p === 1 ? 1 : 0] : "grapes"; },
        /** A side's name: the one typed — else "You" / "The computer" (1 player) or the team's ("Grapes", "Leaves"). */
        nameOf: function (p, set) {
          var x = set || this.gs;
          if (!T || !x || !x.names) return "";
          if (x.players === 1 && p === 1) return this.ui("computer");
          var typed = T.nameOf(x, p);
          if (typed) return typed;
          if (x.players === 1) return this.ui("you");
          return this.ui("team_" + this.pieceKey(p, x));
        },
        /** The scoreboard's shorter name for the computer. */
        shortName: function (p) { return this.gs.players === 1 && p === 1 ? this.ui("computer_short") : this.nameOf(p); },
        themeWord: function (t) { return this.ui("theme_" + t); },
        levelWord: function (lv) { return this.ui("level_" + lv); },
        /** The game's line in short: "You against the computer (Medium) · 3 × 3 · Questions (Easy)". */
        nowLine: function () {
          var x = this.gs;
          if (!x || !x.size) return "";
          var tw = [];
          if (x.questions) tw.push(this.ui("now_q", { level: this.levelWord(x.qlevel) }));
          if (x.harvest) tw.push(this.ui("now_h"));
          return this.ui("now_line", {
            players: x.players === 1 ? this.ui("now_1p", { level: this.levelWord(x.ai) }) : this.ui("now_2p"),
            size: x.size + " × " + x.size,
            twists: tw.length ? tw.join(" · ") : this.ui("now_plain"),
          });
        },
        boardLabel: function () {
          var n = this.n();
          return this.ui("board", { n: n, k: T ? T.ROW[n] : 3 });
        },

        /* ================= the board ================= */
        n: function () { return this.st ? this.st.n : (this.gs.size || 3); },
        rc: function (i) { var n = this.n(); return { r: Math.floor(i / n) + 1, c: (i % n) + 1 }; },
        cellOf: function (r, c) { return (r - 1) * this.n() + (c - 1); },
        pieceAt: function (i) { return this.st ? this.st.board[i] : -1; },
        themeOf: function (i) {
          var st = this.st;
          if (!st || !st.questions || st.board[i] !== -1 || st.over) return "";
          var it = byId[st.cards[i]];
          return it ? it.theme : "";
        },
        /** The themes of the cards on the empty squares, in the themes' order (the key under the board). */
        boardThemes: function () {
          var st = this.st, seen = {};
          if (!st || !st.questions || st.over || !T) return [];
          for (var i = 0; i < st.board.length; i++) { var t = this.themeOf(i); if (t) seen[t] = true; }
          return T.THEMES.filter(function (t) { return seen[t]; });
        },
        isWin: function (i) { return !!(this.st && this.st.over && this.st.line.indexOf(i) >= 0); },
        isLast: function (i) { return !!(this.st && this.st.last && this.st.last.cell === i && !this.st.over); },
        wiltingCell: function () { return this.st && T ? T.wilting(this.st) : -1; },
        /** The square may be chosen now (a human's turn, nothing else under way). */
        open: function () {
          var st = this.st;
          return !!(st && !st.over && !this.blocked && !this.q && !this.thinking && !(this.gs.players === 1 && st.turn === 1));
        },
        playable: function (i) { return this.open() && this.st.board[i] === -1; },
        cellLabel: function (i) {
          var at = this.rc(i), p = this.pieceAt(i), out;
          if (p === -1) {
            var th = this.themeOf(i);
            out = th ? this.ui("cell_card", { r: at.r, c: at.c, theme: this.themeWord(th) }) : this.ui("cell_empty", at);
          } else {
            var who = this.gs.players === 1 || T.nameOf(this.gs, p) ? this.nameOf(p) : "";
            var piece = this.ui("piece_" + this.pieceKey(p));
            out = who ? this.ui("cell_piece_who", { r: at.r, c: at.c, piece: piece, name: who }) : this.ui("cell_piece", { r: at.r, c: at.c, piece: piece });
            if (this.isWin(i)) out += ", " + this.ui("cell_win");
            else if (this.wiltingCell() === i) out += ", " + this.ui("cell_wilting");
            else if (this.isLast(i)) out += ", " + this.ui("cell_last");
          }
          return out;
        },
        /** Keys on a square: the arrows (± a column / a row), Home / End (the row's ends; with Ctrl the board's). */
        cellKey: function (e, i) {
          var n = this.n(), r = Math.floor(i / n), c = i % n, to = -1;
          switch (e.key) {
            case "ArrowRight": to = c < n - 1 ? i + 1 : -1; break;
            case "ArrowLeft": to = c > 0 ? i - 1 : -1; break;
            case "ArrowDown": to = r < n - 1 ? i + n : -1; break;
            case "ArrowUp": to = r > 0 ? i - n : -1; break;
            case "Home": to = e.ctrlKey ? 0 : r * n; break;
            case "End": to = e.ctrlKey ? n * n - 1 : r * n + n - 1; break;
            default: return;
          }
          e.preventDefault();
          if (to >= 0) this.focusCell(to);
        },
        /** The focus to square i at once (the next arrow key goes from there, however fast it comes; tabindex -1 is
         *  focusable: the roving tabindex follows at Alpine's next tick). */
        focusCell: function (i) {
          var self = this;
          this.focus = i;
          var find = function () { return self.$refs.board ? self.$refs.board.querySelector('.ttt-sq[data-i="' + i + '"]') : null; };
          var put = function (b) { try { b.focus({ preventScroll: false }); } catch (err) { b.focus(); } };
          var b = find();
          if (b) put(b);
          else this.$nextTick(function () { var x = find(); if (x) put(x); });
        },
        /** The focus back on the board's square (after the dialog: Safari leaves it on <main>, not on the button). */
        backToBoard: function (i) {
          var self = this;
          if (i >= 0) this.focus = i;
          U.focusShown(function () { return self.$refs.board ? self.$refs.board.querySelector('.ttt-sq[data-i="' + self.focus + '"]') : null; }, { preventScroll: true });
        },

        /* ================= a turn ================= */
        choose: function (i) {
          if (!this.st || this.st.over || this.blocked) return;
          this.focus = i;
          if (!this.open()) return;
          if (this.st.board[i] !== -1) { U.announce(this.ui("said_taken")); return; }
          if (!this.gs.questions) {
            var r = T.play(this.st, i, rand);
            if (!r.ok) return;
            this.st = r.state;
            this.handle(r.events);
            return;
          }
          var q = T.question(this.st, i, items, this.gs, rand);
          if (q) this.openQuestion(q, "ask");
        },
        /** The events of a move, in order: what the board shows, what is said. */
        handle: function (events) {
          var self = this, said = [], gen = K.gen, ended = false, toComputer = false;
          events.forEach(function (ev) {
            var at;
            switch (ev.type) {
              case "grow":
                at = self.rc(ev.cell);
                said.push(self.ui("said_grow", { name: self.nameOf(ev.player), apiece: self.ui("a_" + self.pieceKey(ev.player)), r: at.r, c: at.c }));
                break;
              case "harvest":
                at = self.rc(ev.cell);
                self.dropPiece(ev.cell, ev.player);
                said.push(self.ui("said_harvest", { name: self.nameOf(ev.player), r: at.r, c: at.c }));
                break;
              case "reshuffle":
                self.note = self.ui("said_reshuffle");
                said.push(self.note);
                break;
              case "win":
              case "draw":
                ended = true;
                break;
              case "turn":
                said.push(self.turnLine());
                if (self.gs.players === 1 && ev.player === 1) toComputer = true;
                break;
              case "wilting":
                at = self.rc(ev.cell);
                said.push(self.ui("said_wilting", { name: self.nameOf(ev.player), r: at.r, c: at.c }));
                break;
            }
          });
          if (ended) {
            this.sr = T.record(this.sr, this.st);
            if (this.st.winner >= 0) this.drawVine(true);
            said.push(this.resultLine());
            if (this.sr.over) said.push(this.seriesLine());
            this.afterEnd(gen);
          }
          if (said.length) U.announce(said.join(" "));
          if (toComputer) this.computerTurn();
        },
        /** The game is over: the celebration at a series' end; the focus on Next game / New series when it was on the
         *  board (once the vine has grown). */
        afterEnd: function (gen) {
          var self = this, quick = U.reducedMotion();
          var wasHere = function () {
            var a = document.activeElement;
            return !a || a === document.body || a.tagName === "MAIN" || (self.$refs.play && self.$refs.play.contains(a));
          };
          if (this.sr.over && this.sr.winner >= 0) this.celebrate(this.sr.winner);
          clearTimeout(K.after);
          K.after = setTimeout(function () {
            if (gen !== K.gen || self.q || !wasHere()) return;
            U.focusShown(function () { return self.sr && !self.sr.over ? self.$refs.nextBtn : self.$refs.seriesBtn; }, { preventScroll: true });
          }, quick ? 30 : VINE_MS);
        },
        dropPiece: function (cell, player) {
          var self = this;
          clearTimeout(K.fall);
          if (U.reducedMotion()) { this.fall = null; return; }
          this.fall = { cell: cell, player: player };
          K.fall = setTimeout(function () { self.fall = null; }, FALL_MS);
        },

        /* ================= the question dialog ================= */
        dlg: function () { return this.$refs.dlg; },
        openQuestion: function (q, who) {
          var self = this;
          this.q = { data: q, who: who, phase: who === "ask" ? "ask" : "choosing", picked: -1, right: false, res: null, said: "" };
          var d = this.dlg();
          if (d && !d.open) {
            K.dialog = true;
            try {
              if (typeof d.showModal === "function") d.showModal();
              else { d.setAttribute("open", ""); d.classList.add("is-fallback"); inertAround(d, true, "dialog"); }
            } catch (e) { d.setAttribute("open", ""); }
          }
          // (the choices are drawn by Alpine in its next tick; the dialog's own first focus may land before them)
          U.focusShown(function () {
            if (!self.q) return null;
            if (self.q.phase === "ask") return self.choiceBtn(self.firstChoice());
            return self.$refs.qText;
          }, { preventScroll: true });
        },
        choiceBtn: function (i) { return this.dlg() ? this.dlg().querySelector('.ttt-choice[data-k="' + i + '"]') : null; },
        firstChoice: function () {
          var q = this.q;
          if (!q) return 0;
          for (var i = 0; i < q.data.choices.length; i++) if (q.data.out.indexOf(i) < 0) return i;
          return 0;
        },
        closeDialog: function () {
          var d = this.dlg();
          K.dialog = false;
          if (d && d.open) {
            if (d.classList.contains("is-fallback")) { d.removeAttribute("open"); d.classList.remove("is-fallback"); inertAround(d, false, "dialog"); }
            else { K.closing += 1; try { d.close(); } catch (e) { K.closing -= 1; d.removeAttribute("open"); } }
          }
        },
        /** The languages the card shows, the first one first: the chosen one — "Both": the page's, then the other. */
        qLangs: function () {
          var q = this.q, lg = q ? q.data.lang : this.gs.qlang;
          return lg === "both" ? [L, OL] : [lg === "es" ? "es" : "en"];
        },
        both: function () { return this.qLangs().length > 1; },
        qText: function (k) { var q = this.q; return q ? q.data.q[this.qLangs()[k] || "en"] || "" : ""; },
        choiceText: function (i, k) {
          var q = this.q, c = q ? q.data.choices[i] : null;
          return c ? c[this.qLangs()[k] || "en"] || "" : "";
        },
        /** A choice's words in every language shown ("Grapevine / Grapevine" said once). */
        choiceAll: function (i) {
          var self = this, seen = [];
          this.qLangs().forEach(function (lg, k) { var w = self.choiceText(i, k); if (w && seen.indexOf(w) < 0) seen.push(w); });
          return seen.join(" / ");
        },
        noteText: function (k) { var q = this.q; return q ? q.data.note[this.qLangs()[k] || "en"] || "" : ""; },
        hasNote: function () { return !!(this.q && this.q.phase === "done" && this.noteText(0)); },
        letter: function (i) { return "ABCD".charAt(i); },
        isOut: function (i) { return !!(this.q && this.q.data.out.indexOf(i) >= 0); },
        qWho: function () {
          var q = this.q;
          if (!q) return "";
          if (q.who === "computer") return this.ui("q_for_computer");
          if (this.gs.players === 1) return this.ui("q_for_you");
          return this.ui("q_for_name", { name: this.nameOf(this.st.turn) });
        },
        qWhere: function () { var q = this.q; return q ? this.ui("q_where", this.rc(q.data.cell)) : ""; },
        qTheme: function () { var q = this.q; return q ? this.themeWord(q.data.theme) : ""; },
        helpUsed: function () { return !!(this.st && this.st.help[this.st.turn]); },
        helpOff: function () { return !this.q || this.q.phase !== "ask" || this.helpUsed() || this.q.data.out.length > 0; },
        choiceState: function (i) {
          var q = this.q;
          if (!q) return "";
          if (q.phase === "done" && i === q.data.right) return "is-right";
          if (q.phase === "done" && i === q.picked) return "is-picked";
          if (this.isOut(i)) return "is-out";
          return "";
        },
        /** What the dialog's status line says (role="status"): the verdict, help taken, the computer choosing. */
        qStatus: function () {
          var q = this.q;
          if (!q) return "";
          if (q.phase === "choosing") return this.ui("choosing");
          if (q.phase === "done") return this.verdict();
          return q.said;
        },
        verdict: function () {
          var q = this.q;
          if (!q || q.phase !== "done") return "";
          var a = this.choiceAll(q.data.right);
          if (q.who === "computer") return q.right ? this.ui("computer_right", { c: this.choiceAll(q.picked) }) : this.ui("computer_wrong", { c: this.choiceAll(q.picked), a: a });
          if (!q.right) return this.ui("wrong", { a: a }) + " " + this.ui("wrong_more");
          var p = this.st.turn, apiece = this.ui("a_" + this.pieceKey(p));
          return this.gs.players === 1 ? this.ui("right", { apiece: apiece }) : this.ui("right_name", { name: this.nameOf(p), apiece: apiece });
        },
        answer: function (i) {
          var q = this.q, self = this;
          if (!q || q.phase !== "ask" || q.who !== "ask" || this.isOut(i)) return;
          var r = T.answer(this.st, q.data, i, rand);
          if (!r.ok) { this.leaveQuestion(); return; }
          this.q = Object.assign({}, q, { phase: "done", picked: i, right: r.right, res: r });
          this.showDone();
        },
        /** After an answer: Continue has the focus (it stays pinned at the card's foot, areas/tic-tac-toe.css .ttt-q-go),
         *  and the "Did you know?" line and the verdict scroll into sight above it (a small phone, a Both card: the
         *  focus alone, preventScroll, left them under the fold) — a frame after Continue shows, once the card has its
         *  answered layout (the answers' marks and the bar come in a frame of their own; and the verdict's line has no
         *  transition, areas/tic-tac-toe.css: with reduced motion its margin came a frame late and its last line stayed
         *  under the pinned bar); the note first and the verdict last, so a note taller than the room (a small phone,
         *  large text) never pushes the verdict out of sight above the card. */
        showDone: function () {
          var self = this;
          var cont = function () { return self.q && self.q.phase === "done" ? self.$refs.contBtn : null; };
          U.focusShown(cont, { preventScroll: true });
          U.afterShown(cont, function () {
            var later = document.visibilityState === "visible" && typeof window.requestAnimationFrame === "function"
              ? window.requestAnimationFrame : function (fn) { setTimeout(fn, 0); };
            later(function () {
              var d = self.dlg();
              if (!d || !self.q || self.q.phase !== "done") return;
              var all = [d.querySelector(".ttt-q-note"), d.querySelector(".ttt-q-status")];
              for (var k = 0; k < all.length; k++) {
                var el = all[k];
                if (el && el.getClientRects().length && typeof el.scrollIntoView === "function") {
                  try { el.scrollIntoView({ block: "nearest" }); } catch (e) { /* an old browser: no options */ }
                }
              }
            });
          });
        },
        askHelp: function () {
          var q = this.q, self = this;
          if (this.helpOff()) return;
          var h = T.help(this.st, q.data, rand);
          if (!h.ok) return;
          this.st = h.state;
          this.q = Object.assign({}, q, { data: h.question, said: this.ui("helped") });
          // (the focus stays on the button — now aria-disabled —, or goes to the first choice left when it was on the
          // one taken away)
          var a = document.activeElement;
          if (a && a.classList && a.classList.contains("ttt-choice") && +a.getAttribute("data-k") === h.removed) {
            this.$nextTick(function () { var b = self.choiceBtn(self.firstChoice()); if (b) b.focus(); });
          }
        },
        /** Back to the board without answering (Esc, "Choose another square"): nothing changes, the card stays there. */
        leaveQuestion: function () {
          var cell = this.q ? this.q.data.cell : this.focus;
          this.q = null;
          this.closeDialog();
          this.backToBoard(cell);
        },
        /** Continue: the answer's move on the board (the piece grows, or the turn passes). */
        goOn: function () {
          var q = this.q;
          if (!q || q.phase !== "done") return;
          var r = q.res, human = q.who === "ask";
          this.q = null;
          this.closeDialog();
          this.st = r.state;
          if (human) this.backToBoard(q.data.cell);
          this.handle(r.events);
          if (!human && !(this.st.over) && this.gs.players === 1) this.backToBoard(-1);
        },
        /** Esc (the dialog's cancel): back to the board before an answer; Continue after one; nothing while the
         *  computer chooses. */
        cancel: function (e) {
          if (e) e.preventDefault();
          var q = this.q;
          if (!q) { this.closeDialog(); return; }
          if (q.phase === "done") this.goOn();
          else if (q.phase === "ask") this.leaveQuestion();
        },
        /** The dialog closed by the browser itself (a second Esc in Chrome closes it whatever the page says): the
         *  page follows — a question still under way opens again. */
        closed: function () {
          var self = this;
          // (the close events of the page's own d.close(): one each, later — never the browser's)
          if (K.closing > 0) { K.closing -= 1; return; }
          if (!K.dialog || !this.q) return;
          var q = this.q;
          if (q.phase === "ask") { this.leaveQuestion(); return; }
          if (q.phase === "done") { this.goOn(); return; }
          // (the computer is choosing: its card comes back)
          K.dialog = false;
          setTimeout(function () { if (self.q === q || (self.q && self.q.data === q.data)) { var d = self.dlg(); if (d && !d.open) { K.dialog = true; try { d.showModal(); } catch (e) { d.setAttribute("open", ""); } } } }, 0);
        },
        dlgKey: function (e) {
          var q = this.q;
          if (!q) return;
          if (e.key === "Escape" && this.dlg() && this.dlg().classList.contains("is-fallback")) { this.cancel(e); return; }
          if (e.altKey || e.ctrlKey || e.metaKey) return;
          var k = (e.key || "").toLowerCase();
          if (q.phase === "ask") {
            var i = "1234".indexOf(k) >= 0 && k ? "1234".indexOf(k) : "abcd".indexOf(k);
            if (k.length === 1 && i >= 0 && i < q.data.choices.length) {
              e.preventDefault();
              if (!this.isOut(i)) this.answer(i);
              return;
            }
            if (k === "h") { e.preventDefault(); this.askHelp(); return; }
          }
          if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            var a = document.activeElement;
            if (!a || !a.classList || !a.classList.contains("ttt-choice")) return;
            var btns = Array.prototype.slice.call(this.dlg().querySelectorAll(".ttt-choice:not([disabled])"));
            var at = btns.indexOf(a);
            if (at < 0) return;
            e.preventDefault();
            var to = btns[(at + (e.key === "ArrowDown" ? 1 : btns.length - 1)) % btns.length];
            if (to) to.focus();
          }
        },

        /* ================= the computer ================= */
        /** The computer's turn. Its OPENING move of a game (nothing played yet) waits until the board is in sight (seen
         *  true: it is): a setting changed in #setup, or a link opened at the top of the page, never brings its card
         *  up over the settings — and the visitor sees the move. */
        computerTurn: function (seen) {
          var self = this, gen = K.gen;
          if (!this.st || this.st.over || this.gs.players !== 1 || this.st.turn !== 1) return;
          if (!seen && this.st.turns === 0 && this.waitForBoard()) return;
          this.thinking = true;
          var quick = U.reducedMotion();
          var m = T.think(this.st, this.gs, rand);
          var wait = quick ? QUICK_MS : T.thinkMs(rand);
          clearTimeout(K.think);
          K.think = setTimeout(function () {
            if (gen !== K.gen || !self.st || self.st.over) return;
            self.thinking = false;
            if (m.cell < 0) return;
            if (!self.gs.questions) {
              var r = T.play(self.st, m.cell, rand);
              if (!r.ok) return;
              self.st = r.state;
              self.handle(r.events);
              return;
            }
            var q = T.question(self.st, m.cell, items, self.gs, rand);
            if (!q) return;
            self.openQuestion(q, "computer");
            var more = quick ? QUICK_MS : ANSWER_MS[0] + Math.floor(rand() * (ANSWER_MS[1] - ANSWER_MS[0]));
            clearTimeout(K.answer);
            K.answer = setTimeout(function () {
              if (gen !== K.gen || !self.q || self.q.who !== "computer") return;
              var cq = self.q;
              var a = T.computerAnswer(cq.data, self.gs.ai, rand);
              var res = T.answer(self.st, cq.data, a.choice, rand);
              if (!res.ok) { self.q = null; self.closeDialog(); return; }
              self.q = Object.assign({}, cq, { phase: "done", picked: a.choice, right: res.right, res: res });
              self.showDone();
            }, more);
          }, wait);
        },
        /** The board's coming into sight (40 % of it in the window, or presentation mode): then the computer opens the
         *  game (computerTurn(true): in sight). false when there is nothing to wait for (no board, no
         *  IntersectionObserver: it plays at once). */
        waitForBoard: function () {
          var self = this, gen = K.gen, b = this.$refs.board;
          this.stopWaiting();
          if (!b || typeof window.IntersectionObserver !== "function") return false;
          K.io = new IntersectionObserver(function (entries) {
            if (gen !== K.gen) { self.stopWaiting(); return; }
            var on = self.presenting || entries.some(function (e) { return e.isIntersecting && e.intersectionRatio >= 0.4; });
            if (!on) return;
            self.stopWaiting();
            self.computerTurn(true);
          }, { threshold: [0, 0.4, 0.7, 1] });
          K.io.observe(b);
          return true;
        },
        stopWaiting: function () { if (K.io) { K.io.disconnect(); K.io = null; } },
        /** The 3 × 3 computer's perfect play is a table filled on its first move (~10 ms on a desktop, more on an old
         *  phone): filled while the page is idle instead, never in the middle of a piece growing. */
        warm: function () {
          if (K.warm || !T) return;
          K.warm = true;
          var run = function () { try { T.scores3(T.newGame({ size: 3, questions: false, harvest: false }, {}).state); } catch (e) { /* on its first move, then */ } };
          if (typeof window.requestIdleCallback === "function") window.requestIdleCallback(run, { timeout: 2000 });
          else setTimeout(run, 400);
        },
        stopTimers: function () {
          K.gen += 1;
          clearTimeout(K.think); clearTimeout(K.answer); clearTimeout(K.fall); clearTimeout(K.after);
          this.stopWaiting();
          this.thinking = false;
          this.fall = null;
        },

        /* ================= games and the series ================= */
        /** A new series with the settings of #setup. quiet: nothing said (the page opening). */
        newSeries: function (quiet) {
          this.stopTimers();
          if (this.q) { this.q = null; this.closeDialog(); }
          this.countGame();
          // (the same deck goes on into the new series: newGame keeps it when it still holds these settings' cards)
          var deck = this.lastDeck();
          this.gs = clone(this.s);
          this.sr = T.newSeries(this.gs);
          this.pending = false;
          this.st = null;
          this.startGame(quiet, deck);
        },
        nextGame: function () {
          if (!this.sr || this.sr.over || !this.st || !this.st.over) return;
          this.countGame();
          this.startGame(false, this.lastDeck());
        },
        /** The game on the board counts for "Take turns" once a move was made in it (called before it is replaced). */
        countGame: function () { if (this.st && this.st.turns > 0) this.played += 1; },
        /** The deck to go on with: the game's, else the last one kept (a blocked spell has no game). */
        lastDeck: function () {
          if (this.st && this.st.deck) K.deck = clone(this.st.deck);
          return K.deck ? clone(K.deck) : undefined;
        },
        startGame: function (quiet, deck) {
          this.stopTimers();
          if (this.q) { this.q = null; this.closeDialog(); }
          this.note = "";
          this.clearVine();
          this.clearParty();
          this.blocked = !!(this.gs.questions && !T.ready(items, this.gs).ok);
          if (this.blocked) { this.st = null; return; }
          var starter = T.starterOf(this.gs, this.played);
          var r = T.newGame(this.gs, { starter: starter, items: items, rand: rand, deck: deck });
          this.st = r.state;
          var n = this.st.n;
          this.focus = Math.floor(n / 2) * n + Math.floor(n / 2);
          if (!quiet) U.announce(this.ui("said_new", { line: this.turnLine() }));
          if (this.gs.players === 1 && this.gs.size === 3 && !this.gs.harvest) this.warm();
          if (this.gs.players === 1 && this.st.turn === 1) this.computerTurn();
        },
        gameLine: function () {
          var sr = this.sr;
          if (!sr || this.blocked) return "";
          if (sr.best === 1) return this.ui("game_one");
          var n = Math.min(sr.best, sr.games + (this.st && this.st.over ? 0 : 1));
          return this.ui("game_of", { n: Math.max(1, n), best: sr.best });
        },
        wins: function (p) { return this.sr ? this.sr.wins[p] : 0; },
        /** A side of the scoreboard in words (its screen-reader line: the name, the games won, whose turn). */
        scoreSr: function (p) {
          var n = this.wins(p), line = this.ui(n === 1 ? "score_sr_one" : "score_sr", { name: this.nameOf(p), n: n });
          return this.isTurn(p) ? line + " " + this.ui("score_turn") : line;
        },
        isTurn: function (p) { return !!(this.st && !this.st.over && this.st.turn === p); },
        resultLine: function () {
          var st = this.st;
          if (!st || !st.over) return "";
          if (st.draw) return this.ui(st.reason === "long" ? "draw_long" : "draw_full");
          var head = this.ui(st.k >= 4 ? "win4" : "win3"), p = st.winner, tail;
          if (this.gs.players === 1) tail = p === 0 ? this.ui("wins_you") : this.ui("wins_computer");
          else tail = T.nameOf(this.gs, p) ? this.ui("wins_name", { name: T.nameOf(this.gs, p) }) : this.ui("wins_" + this.pieceKey(p));
          return head + " " + tail;
        },
        seriesLine: function () {
          var sr = this.sr;
          if (!sr || !sr.over || sr.best === 1) return "";
          var w = sr.wins;
          if (sr.winner < 0) return this.ui("series_tie", { a: w[0], b: w[1] });
          var o = 1 - sr.winner;
          if (this.gs.players === 1) return sr.winner === 0 ? this.ui("series_you", { a: w[0], b: w[1] }) : this.ui("series_computer", { a: w[1], b: w[0] });
          // (a typed name — else the team's own words: "The grapes win the series", "¡Las uvas ganan la serie")
          var typed = T.nameOf(this.gs, sr.winner);
          if (typed) return this.ui("series_name", { name: typed, a: w[sr.winner], b: w[o] });
          return this.ui("series_" + this.pieceKey(sr.winner), { a: w[sr.winner], b: w[o] });
        },
        turnLine: function () {
          var st = this.st;
          if (!st || this.blocked) return "";
          if (st.over) return this.resultLine();
          if (this.gs.players === 1 && st.turn === 1) return this.ui("thinking");
          if (this.q && this.q.who === "ask") return this.gs.players === 1 ? this.ui("answering_you") : this.ui("answering", { name: this.nameOf(st.turn) });
          return this.gs.players === 1 ? this.ui("turn_you") : this.ui("turn_name", { name: this.nameOf(st.turn) });
        },
        /** The piece of the side whose turn it is (the turn line's icon): 0, 1, or -1 when the game is over. */
        turnPiece: function () { return this.st && !this.st.over ? this.st.turn : (this.st && this.st.winner >= 0 ? this.st.winner : -1); },

        /* ================= the vine and the celebration ================= */
        clearVine: function () {
          var v = this.$refs.vine;
          if (v) while (v.firstChild) v.removeChild(v.firstChild);
          if (v) v.classList.remove("is-on");
        },
        drawVine: function (grow) {
          var v = this.$refs.vine, st = this.st;
          if (!v || !st || !st.line || st.line.length < 2) return;
          this.clearVine();
          var size = st.n * 100, shape = vineShape(st.line, st.n);
          v.setAttribute("viewBox", "0 0 " + size + " " + size);
          v.setAttribute("data-grow", grow && !U.reducedMotion() ? "1" : "0");
          v.style.setProperty("--vine-ms", VINE_MS + "ms");
          v.appendChild(svgEl("path", { "class": "ttt-vine-halo", d: shape.d, pathLength: 1 }));
          v.appendChild(svgEl("path", { "class": "ttt-vine-path", d: shape.d, pathLength: 1 }));
          shape.leaves.forEach(function (lf) {
            var p = svgEl("path", { "class": "ttt-vine-leaf", d: lf.d });
            p.style.setProperty("--d", lf.delay + "ms");
            v.appendChild(p);
          });
          v.classList.add("is-on");
        },
        clearParty: function () {
          var box = this.$refs.party;
          clearTimeout(K.party);
          if (box) while (box.firstChild) box.removeChild(box.firstChild);
        },
        /** A small celebration at a series' end: the winner's pieces (and some of the other's: everybody stays on the
         *  vine) drift down over the board. None with reduced motion. */
        celebrate: function (winner) {
          var box = this.$refs.party, self = this;
          if (!box || U.reducedMotion()) return;
          this.clearParty();
          var icons = T.PIECES[this.gs.pieces].icons;
          for (var i = 0; i < PARTY_N; i++) {
            var name = icons[i % 4 === 3 ? 1 - winner : winner];
            var sp = document.createElement("span");
            sp.className = "ttt-confetti is-p" + (name === icons[0] ? 0 : 1);
            sp.setAttribute("aria-hidden", "true");
            var g = icon(name);
            if (g) sp.appendChild(g);
            sp.style.setProperty("--x", Math.round(rand() * 96) + "%");
            sp.style.setProperty("--t", Math.round(rand() * 700) + "ms");
            sp.style.setProperty("--dur", Math.round(1600 + rand() * 1100) + "ms");
            sp.style.setProperty("--rot", Math.round(rand() * 540 - 270) + "deg");
            sp.style.setProperty("--s", (0.7 + rand() * 0.6).toFixed(2));
            box.appendChild(sp);
          }
          K.party = setTimeout(function () { self.clearParty(); }, PARTY_MS);
        },

        /* ================= the settings ================= */
        set: function (k, v) {
          var raw = clone(this.s);
          raw[k] = v;
          this.apply(raw);
        },
        /** The name box shows the name kept — unless what it holds already IS that name as the settings keep it (a
         *  space typed at its end stays while one types: "Team " before "Team A"). */
        keepName: function (box, p) {
          if (!box || !T) return;
          var want = this.s.names ? this.s.names[p] : "";
          var raw = ["", ""];
          raw[p] = box.value;
          if (T.normalize({ names: raw }, base).names[p] !== want) box.value = want;
        },
        isOff: function (t) { return !!(this.s.off && this.s.off.indexOf(t) >= 0); },
        toggleTheme: function (t) {
          var raw = clone(this.s), off = raw.off || [];
          raw.off = off.indexOf(t) >= 0 ? off.filter(function (x) { return x !== t; }) : off.concat([t]);
          this.apply(raw);
        },
        setName: function (p, v) {
          var raw = clone(this.s);
          raw.names[p === 1 ? 1 : 0] = v;
          this.s = T.normalize(raw, base);
          // (names never start a new series: the scoreboard and the words follow at once)
          var g = clone(this.gs);
          g.names = clone(this.s.names);
          this.gs = g;
          this.queueSave();
        },
        /** What makes a different game (everything but the names, the pieces' look and a printed set's settings — and,
         *  with Questions off, the cards' language, level and themes: then they are the printed cards' alone). */
        gameKey: function (x) {
          var y = clone(x);
          y.pieces = "vine";
          y.names = ["", ""];
          T.PRINT_KEYS.forEach(function (k) { y[k] = clone(T.DEFAULTS[k]); });
          if (!y.questions) ["qlang", "qlevel", "off"].forEach(function (k) { y[k] = clone(T.DEFAULTS[k]); });
          return T.encode(y);
        },
        apply: function (raw) {
          var n = T.normalize(raw, base);
          this.s = n;
          this.queueSave();
          if (this.gameKey(n) === this.gameKey(this.gs)) {
            var g = clone(this.gs);
            g.pieces = n.pieces;
            g.names = clone(n.names);
            this.gs = g;
            this.pending = false;
            return;
          }
          // (nothing played yet: the new settings at once; else they wait for the next series — said once, and shown
          // beside the settings too)
          if (this.untouched()) this.newSeries(true);
          else {
            if (!this.pending) U.announce(this.ui("said_pending"));
            this.pending = true;
          }
        },
        untouched: function () {
          return !!(this.blocked || !this.sr || (this.sr.games === 0 && (!this.st || (this.st.turns === 0 && !this.q))));
        },
        queueSave: function () {
          var self = this;
          clearTimeout(K.save);
          K.save = setTimeout(function () { self.save(); }, 150);
        },
        save: function () {
          U.storage.set(GAME, { v: 1, page: L, s: this.s });
          // a page opened with a link follows every change in its address (no new history entry; never the names)
          if (K.followLink) {
            try { history.replaceState(history.state, "", location.pathname + location.search + T.encode(this.s)); } catch (e) { /* the address stays */ }
          }
        },
        copyLink: function (btn) {
          K.followLink = true;
          U.copyLink(T.encode(this.s), { btn: btn, field: this.$refs.linkField });
        },
        isFresh: function () {
          var fresh = T.normalize({}, base);
          fresh.pcode = this.s.pcode;
          return T.encode(this.s) === T.encode(fresh) && !T.nameOf(this.s, 0) && !T.nameOf(this.s, 1);
        },
        askStartOver: function () {
          var self = this;
          if (this.isFresh()) { this.startOver(); return; }
          this.asking = true;
          U.focusShown(function () { return self.asking ? self.$refs.overNo : null; });
        },
        keepSettings: function () {
          this.asking = false;
          if (this.$refs.overBtn) this.$refs.overBtn.focus();
        },
        startOver: function () {
          this.asking = false;
          K.followLink = false;
          U.clearHash();
          U.storage.remove(GAME);
          this.s = T.normalize({}, base);
          this.s.pcode = G.newCode(rand);
          this.codeDraft = this.s.pcode;
          this.codeErr = false;
          this.newSeries(true);
          if (this.$refs.overBtn) this.$refs.overBtn.focus();
        },
        // the settings' words
        nameLabel: function (p) {
          var team = this.ui("team_" + this.pieceKey(p, this.s));
          return this.s.players === 1 ? this.ui("name_you", { team: team }) : this.ui("name_for", { team: team });
        },
        /** "Who starts": a typed name ("Ana first", "Empieza Ana"), else each side's own words ("You first", "Empiezas
         *  tú", "The computer first", "Empiezan las uvas"). */
        startWord: function (p) {
          var typed = this.s.players === 1 && p === 1 ? "" : T.nameOf(this.s, p);
          if (typed) return this.ui("first", { name: typed });
          if (this.s.players === 1) return this.ui(p === 1 ? "first_computer" : "first_you");
          return this.ui("first_" + this.pieceKey(p, this.s));
        },
        themeCount: function (t) {
          if (!T) return 0;
          var c = T.themeCounts(items, this.s);
          return c[t] || 0;
        },
        themeSr: function (t) {
          var n = this.themeCount(t);
          return n === 1 ? this.ui("theme_n_one", { theme: this.themeWord(t) }) : this.ui("theme_n", { theme: this.themeWord(t), n: n });
        },
        readyNow: function () { return T ? T.ready(items, this.s) : { ok: true, count: 0 }; },
        readyLine: function () {
          var r = this.readyNow();
          if (r.ok) return this.ui("cards_ready", { n: r.count });
          if (!r.count) return this.ui("cards_none");
          return r.count === 1 ? this.ui("cards_short_one") : this.ui("cards_short", { n: r.count });
        },

        /* ================= printing a table set ================= */
        // (each reads this.s FIRST: Alpine tracks what an expression reads, and one that stopped at "no core yet" before
        // reading the settings would never be drawn again)
        printSize: function () { var s = this.s; return T && s.v ? T.printSize(s) : 3; },
        printLang: function () { var s = this.s; return T && s.v ? T.printLang(s) : L; },
        /** The set these settings print (GVTicTacToe.printPlan), kept while they stay the same. */
        plan: function () {
          var key = T.encode(this.s);
          if (!K.plan || K.plan.key !== key) K.plan = { key: key, val: T.printPlan(items, this.s, { lang: L }) };
          return K.plan.val;
        },
        printOk: function () { var s = this.s; return !!(T && s.pwhat && this.plan().ok); },
        allLabel: function () { var s = this.s; return T && s.pwhat ? this.ui("pcount_all", { n: this.plan().pool }) : ""; },
        /** "4 pages on Letter paper: the board and its pieces, and 18 question cards." */
        printLine: function () {
          if (!this.printOk()) return "";
          var p = this.plan(), n = p.cards.length, what;
          if (this.s.pwhat === "board") what = this.ui("print_what_board");
          else if (this.s.pwhat === "cards") what = n === 1 ? this.ui("print_what_cards_one") : this.ui("print_what_cards", { n: n });
          else what = n === 1 ? this.ui("print_what_both_one") : n ? this.ui("print_what_both", { n: n }) : this.ui("print_what_board");
          var paper = this.word("paper_" + this.s.paper);
          var pages = p.total === 1 ? this.word("pages_one", { paper: paper }) : this.word("pages_many", { n: p.total, paper: paper });
          return this.ui("print_line", { pages: pages, what: what });
        },
        /** Fewer cards than asked ("Only 12 cards fit these choices…"), or none at all — else "". */
        printNote: function () {
          var s = this.s;
          if (!T || !s.pwhat || s.pwhat === "board") return "";
          var p = this.plan();
          if (!p.pool) return this.ui("print_none");
          if (!p.short) return "";
          return p.pool === 1 ? this.ui("print_short_one") : this.ui("print_short", { n: p.pool });
        },
        /** The code as typed, once it is one (else it says how a code looks, and the set keeps its own). */
        codeDone: function () {
          if (!G || !T) return;
          var typed = String(this.codeDraft || "").trim();
          var c = G.cleanCode(typed);
          if (!c) {
            this.codeErr = typed !== "";
            if (!typed) this.codeDraft = this.s.pcode;
            return;
          }
          this.codeErr = false;
          this.codeDraft = c;
          if (c !== this.s.pcode) this.set("pcode", c);
        },
        newCode: function () {
          var c = G.newCode(rand);
          this.codeDraft = c;
          this.codeErr = false;
          this.set("pcode", c);
        },
        printArea: function () { return document.getElementById("ttt-print"); },
        /** Every page of the set into #ttt-print, drawn and fitted (laid out out of sight meanwhile) → true when there
         *  are pages. At once: the browser's own Print (beforeprint) cannot wait. */
        fill: function () {
          var box = this.printArea(), plan = this.plan();
          if (!box || !plan.ok) return false;
          box.textContent = "";
          box.classList.add("is-measuring");
          var v = { U: U, plan: plan, langs: plan.langs, w: plan.langs.map(function (x) { return (D.sheet && D.sheet[x]) || {}; }) };
          var two = plan.langs.length > 1;
          plan.pages.forEach(function (pg, i) {
            var a = pg.kind === "board" ? boardPage(v, i + 1) : cardsPage(v, pg, i + 1);
            box.appendChild(a);
            if (pg.kind === "board") fitHow(a); else fitCards(a, two);
            U.fitInfo(a);
          });
          box.classList.remove("is-measuring");
          return plan.pages.length > 0;
        },
        empty: function () {
          var box = this.printArea();
          if (box) { box.textContent = ""; box.classList.remove("is-measuring"); }
        },
        /** "Print, or save it as a document": the pages made (a frame later, so "Getting the sheets ready…" shows
         *  first), then GVGamesUI.print — which waits for the fonts, prints, and gives the page back on afterprint. */
        printNow: function () {
          var self = this;
          if (this.busy || !this.printOk()) return;
          this.codeDone();
          this.busy = true;
          // (the button says aria-disabled while busy, never disabled — which would drop the keyboard's focus to the
          // page's top; and if the page lost it anyway, it comes back to the button)
          var btn = this.$refs.printBtn, had = !!btn && document.activeElement === btn;
          var done = function () {
            self.empty();
            self.busy = false;
            var at = document.activeElement;
            if (had && btn.isConnected && (!at || at === document.body)) { try { btn.focus({ preventScroll: true }); } catch (e) { btn.focus(); } }
          };
          var go = function () {
            var ok = false;
            try { ok = self.fill(); } catch (e) { if (window.console) console.error("[tic-tac-toe]", e); }
            if (!ok) { done(); return; }
            U.print(GAME, { paper: self.s.paper, orient: "portrait", root: self.printArea(), cleanup: done })
              .then(function (printed) { if (!printed) done(); }, done);
          };
          requestAnimationFrame(function () { requestAnimationFrame(go); });
        },

        /* ================= presentation mode ================= */
        present: function (on) {
          var self = this, el = this.$refs.play;
          if (on) {
            if (this.presenting) return;
            this.presenting = true;
            inertAround(el, true);
            U.wakeLock(true);
            U.announce(this.ui("said_present"));
            U.fullscreen(el, true).then(function (ok) {
              if (!ok && self.presenting) {
                self.ownView = true;
                document.documentElement.classList.add("ttt-own-view");
              }
              self.backToBoard(-1);
            });
            return;
          }
          if (!this.presenting) return;
          this.presenting = false;
          this.ownView = false;
          inertAround(el, false);
          document.documentElement.classList.remove("ttt-own-view");
          U.wakeLock(false);
          if (U.isFullscreen()) U.fullscreen(el, false);
          this.$nextTick(function () { if (self.$refs.presentBtn) self.$refs.presentBtn.focus(); });
        },
        /** Esc leaves the page's own presentation view (not while a question is open: the dialog takes it first). */
        key: function (e) {
          if (!this.presenting || this.q) return;
          if (e.key === "Escape" && this.ownView) { e.preventDefault(); this.present(false); }
        },
        copyright: function () { return this.presenting !== undefined && U ? U.copyright() : ""; },
      };
    });
  });
})();
