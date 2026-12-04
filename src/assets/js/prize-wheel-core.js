/* The Prize Wheel's logic (Committee › Games › Prize Wheel: /games/prize-wheel/, /es/games/prize-wheel/ —
   src/pages/games-prize-wheel.njk): window.GVWheel. A wheel of 2, 4 or 8 small prizes to spin at our table (a
   Grapevine book wrapped for a "blind date", candy, a bookmark, a sticker …), on a screen or printed and spun by hand.
   The browser half — the wheel on the screen, the spin's animation, the sound, presentation mode, the history,
   printing — is prize-wheel.js (Alpine "prizeWheel"); the shared game logic is games-core.js (window.GVGames, loaded
   first: the fair draw unbiasedIndex, the link, the paper, the values); the look is src/assets/css/areas/
   prize-wheel.css (whl-*); the words src/_i18n/prize-wheel.json (wheel.*); the ready-made prizes
   content/games/prize-wheel.csv (read and checked at build: eleventy/filters/prize-wheel.js). Owner's guide:
   how-to/prize-wheel.md.
   Pure functions, no DOM, no clock, no storage: whatever is random comes in as a uint32 source (in the browser
   crypto.getRandomValues — GVGames.uint32From(window.crypto) —, in a test a stub). A plain script (no imports, no
   optional chaining or ??, no arrow functions, no let / const: an older phone must run it): it defines window.GVWheel
   (globalThis.GVWheel in Node). The build runs it too (eleventy/game-cores.js gameCore, a vm context where
   games-core.js ran first) for the page's no-JavaScript sample wheel — the very wheel the browser draws. Tested in
   Node by tests/test_r40_prize_wheel.py.

   THE SETTINGS — normalize(raw, opts) makes anything (a link, an old memory, junk) a safe settings object:
     { v: 1, lang: "en" | "es"   the wheel's language (its prizes' words and its printed sheets: chosen apart from
                                  the page's; opts.lang, the page's, by default)
       n: 2 | 4 | 8              how many segments (SEGMENTS; anything else → 8)
       slots: [{ p, t }] × 8     every segment's prize — p: the id of a ready-made prize (opts.presets; "" = the
                                  visitor's own words, t: at most LABEL_MAX characters). Always 8 (only the first n
                                  are on the wheel), so 8 → 2 → 8 gives the same wheel back. A slot that is not one
                                  (an id the CSV no longer has, junk) is the ready-made wheel's slot there.
       title                     the words above the wheel (TITLE_MAX; "" = the language's "Spin the wheel!")
       ink: "color" | "bw"       the site's colours, or the ink saver (white segments, black lines) — screen and paper
       sound: false              a tick at each peg while it spins (off unless turned on; never in a link)
       fmt: "wheel" | "pointer" | "sign"   what goes on paper: the wheel (one page), the wheel + a pointer and its stand
                                  to cut out (two pages), a sign that lists the prizes (one page)
       info: true                the Meetings & contact strip on every page (round 43; on at first, in a link only when off)
       paper: "letter" | "a4", orient: "portrait" | "landscape" }
     opts: { presets: [{ id, en, es, default }] — the ready-made prizes (eleventy/filters/prize-wheel.js items, file
             order), lang: the page's language, infoAlways (round 44: GVGamesUI.infoAlways — the owner requires the
             strip on every printed page: info stays on whatever a link, an old memory or the switch says) }
   defaultSlots(presets, lang) → the ready-made wheel: the prizes marked default first (file order), then the others,
             only those with words in lang — 8 slots ({ p: "", t: "" } when there are fewer prizes)
   fillFromPresets(s, presets) → s with the ready-made slots again ("Fill from presets")
   shuffleSlots(s, source)     → s with its n prizes in a new order (a fair shuffle from source — never Math.random)
   labels(s, presets, words)   → the n prizes' words, one line each (a ready-made prize's words in s.lang, else in the
                                 other language; an empty one of the visitor's own: words.prize "Prize {n}")
   titleText(s, words)         → the words above the wheel: the title typed (one line), else words.title
   THE LINK — encode(s) → "#lang=es&n=4&p=candy,sticker,,pen&t=,,Café,&title=…&ink=bw&fmt=sign&info=0&paper=a4&orient=…"
             (only the n slots on the wheel; t only when one of them has words; info only when it is off — an older
             link has none: on —; sound never) · decode(hash, opts) →
             the settings (normalize, on the defaults) or null when the hash holds none of them
   THE COLOURS — PALETTE: the site's colours (grape, gold, blue, peach, vine, mint, amber, lilac: a dark one, then a
             light one), each segment's text white or ink, whichever reads better — and at least 4.5:1 (WCAG AA for
             small text), CHECKED here: contrast(a, b), textOn(fill) → { color, ratio }, colors(n, ink) → [{ fill,
             text, ratio }] (n=2: grape, gold; n=4: + blue, peach; n=8: all eight; neighbours always differ, the last
             and the first too). The ink saver: white segments, ink words and lines (21:1 near enough).
   THE LABELS — fitLabel(text, geo) → { lines: ["…"] or ["…", "…"], font, w, fits }: a prize's words in its
             segment, as big as they can be (geo.maxFont) and never smaller than geo.minFont (9 px on a screen, 9 pt
             on paper: the page works out what that is in the wheel's own units — UNITS), on one line or wrapped onto
             two (at the space that balances the lines best; a word with no space is split in two). The sizes tried
             go down from maxFont by a fixed FIT_STEP (never a step worked out from the floor: two floors under the
             size that fits give the very same label — the build's no-JS sample is the browser's sheet). The width is
             an estimate (textWidth: each character's share of an em in the site's bold sans, never narrower than
             Chrome measures our alphabets; other alphabets and symbols an em or more); prize-wheel.js then measures
             the real words, on the screen and on paper, and makes any that still stick out smaller (never under the
             floor; on the screen one that sticks out at the floor gets the red line, on paper it is cut short with
             "…" — it never runs into the hub).
             A label's room: along the segment's middle line, from where the segment is wide enough for its lines
             (its sides open at 360/n degrees) to the rim. fits: false only when the words cannot fit at minFont.
   THE DRAWING — layout(s, labels, opts) → { size, c, r, n, ink, segments: [{ i, a0, a1, mid, path, fill, text,
             ratio, label: { lines, font, x, ys, rotate } }] }: the wheel in UNITS (a square of 1000), every number
             rounded to 0.01 — segment i from a0 to a1 degrees clockwise from the top (the pointer); its path; its
             label along its middle line, turned upright on the left half. opts: { minFont, maxFont (UNITS) }.
             svg(lay, opts) → { viewBox, nodes }: the drawing as plain nodes ({ tag, a: attributes, kids, text }) for
             the page's script (createElementNS) and the build's sample (src/pages/games-prize-wheel.njk) alike — the
             turning part (g.whl-rotor: the segments, their words, the pegs) and the still parts (the rim, the hub
             or the fastener's mark, the pointer, the dashed cut circle). opts: { pointer, hub ("hub" | "mark"), cut,
             title (the drawing's name for a screen reader) }.
   THE SPIN — the result is chosen FIRST, fairly, then the wheel is made to land on it:
     spin(n, from, source) → { index, angle, to, turns, ms }: index = GVGames.unbiasedIndex(n, source) (every
             segment equally likely); angle: a point inside that segment, at least EDGE of its width away from both
             its borders (never on a line); to: the wheel's final rotation (degrees, clockwise, from > from: TURNS
             whole turns and the rest); ms: SPIN_MS (4–6 s), all from source.
     ease(t) → the ease-out curve (t 0 … 1); rotationAt(plan, from, elapsedMs) → the wheel's rotation at that moment;
     indexAt(rotation, n) → the segment under the pointer; pegsPassed(from, to, n) → how many borders the pointer
             passed (the tick sound).
   THE HISTORY — every spin since "Start the count over", kept in the visitor's browser: history(kept) → { last: the
             last HISTORY_MAX spins [{ label, i }] (newest first), total: how many spins in all, by: [{ label, n }] each
             prize's count } (anything → safe: junk is never a blank line; an older keeping — the list alone — is
             counted from its list); record(h, entry) → h with one more spin (a total of 240 is 240, not the 20 the
             list keeps); addSpin(list, entry) → [entry, …list] (the last HISTORY_MAX; junk changes nothing);
             counts(h or list) → [{ label, n }] (most first, then the one drawn first); resultText(label, lang) →
             "Candy!" / "¡Dulces!" (a label with its own "!" or "?" as it is).
   ON PAPER — plan(s, labels) → { box (GVGames.sheetBox: the 0.4 in margin), pages: [{ kind, strip, … }] } — all in inches,
             the words in points. Every page: its head (HEAD_IN: a title of two lines), its body, the Meetings &
             contact strip (strip: GVGames.infoBox's box, or null with info off) and its small print (FOOT_IN: which
             page it is, "© 2026 …"):
               "wheel"   { d (the drawing's square), trim (its blank edge outside the dashed cut circle: taken off
                         around it, so the cut circle touches the margins), minFont (its labels' floor, 9 pt, in UNITS),
                         layout, col } — the wheel as big as the page allows, with its line of instructions ("Cut along
                         the dashed line …"). layout "under" (portrait: the width decides the wheel, so the line under
                         it and the strip across the page take nothing from it) or "side" (landscape: the height
                         decides, so both are in a column `col` wide beside it, the strip in Large print's size: the
                         column has the room — with no strip the line alone, the wheel in the page's middle)
               "pointer" { w, h (its drawing's room), arrow { x, y, w, h }, stand { dir: "v" | "h", x, y, w, panel, tab } }
                         — the steps under the drawing, the strip across the page
               "sign"    { pt (its words' size, every prize on one line, at 9 pt or more), rows, layout, col } — the strip
                         across the page ("under") or beside the list ("side", landscape; Large print's too),
                         whichever leaves the words bigger (across when they are the same) */
(function (root) {
  "use strict";

  var G = root.GVGames || null;
  var VERSION = "1.0.0";
  var LANGS = ["en", "es"];
  var SEGMENTS = [2, 4, 8];
  var SLOTS = 8;
  var LABEL_MAX = 28;
  var TITLE_MAX = 60;
  var MIN_PX = 9, MIN_PT = 9;
  var HISTORY_MAX = 20;
  var SPIN_MS = [4000, 6000];
  var TURNS = [5, 7];
  var EDGE = 0.15;
  var UNITS = 1000;
  // the wheel in UNITS: its centre, the segments' radius, the rim ring around them, the hub, a label's margins
  var C = 500, R = 455, RIM = 22, HUB = 62, PAD = 0.045, LH = 1.14;
  // the biggest a label may be (UNITS), by how many segments share the wheel
  var MAX_FONT = { 2: 64, 4: 54, 8: 44 };
  var FIT_STEP = 0.25;    // a label's sizes are tried from its biggest down by this much (UNITS: fitLabel)
  var FORMATS = ["wheel", "pointer", "sign"];
  var INKS = ["color", "bw"];
  var PAPERS = ["letter", "a4"];
  var ORIENTS = ["portrait", "landscape"];
  var INK = "#1d1a26", WHITE = "#ffffff";
  var AA_TEXT = 4.5;
  // the site's colours (main.css --c-grape, --c-gv, --c-vine, --c-lv; the hero's warm gold; their soft tints made a
  // little stronger to stand apart on a wheel): a dark one, then a light one, so neighbours always differ
  var PALETTE = [
    { name: "grape", fill: "#5b2a86" }, { name: "gold", fill: "#ffd79a" },
    { name: "blue", fill: "#0a5fa8" }, { name: "peach", fill: "#fbc6a0" },
    { name: "vine", fill: "#2f6e2c" }, { name: "mint", fill: "#c6e6bf" },
    { name: "amber", fill: "#b8430b" }, { name: "lilac", fill: "#e0cdf2" },
  ];
  var RIM_FILL = { color: "#2a2140", bw: WHITE };
  var PEG_FILL = { color: "#ffd79a", bw: INK };

  /* ------------------------------------------------------------------ values */
  function isMap(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function has(o, k) { return !!o && Object.prototype.hasOwnProperty.call(o, k); }
  function r2(n) { return Math.round(n * 100) / 100; }
  function str(v) { return typeof v === "string" ? v : typeof v === "number" && isFinite(v) ? String(v) : ""; }
  /** Typed words as one line: control characters out, every run of white space one space, nothing around it, at most
   *  max characters (an emoji never cut in half: GVGames.text). */
  function oneLine(v, max) {
    var s = G ? G.text(str(v), max) : str(v).slice(0, max);
    s = s.replace(/\s+/g, " ").replace(/^ | $/g, "");
    return s;
  }
  /** Words as typed (a box's value, kept as it is while it is typed: its spaces too), made safe: control characters
   *  become a space, at most max characters (GVGames.text). Shown with oneLine. */
  function typed(v, max) { return G ? G.text(str(v), max) : str(v).slice(0, max); }
  function oneOf(v, list, dflt) { return list.indexOf(v) >= 0 ? v : dflt; }
  function int(v, dflt) {
    var n = typeof v === "number" ? v : typeof v === "string" && /^\s*\d+\s*$/.test(v) ? parseInt(v, 10) : NaN;
    return isFinite(n) ? n : dflt;
  }
  function bool(v, dflt) {
    if (v === true || v === 1 || v === "1" || v === "true") return true;
    if (v === false || v === 0 || v === "0" || v === "false") return false;
    return dflt;
  }

  /* ------------------------------------------------------------------ the prizes */
  /** The ready-made prizes as given (the build's items): only the well-formed ones, in their order. */
  function cleanPresets(presets) {
    var out = [], seen = {};
    (Array.isArray(presets) ? presets : []).forEach(function (p) {
      if (!isMap(p) || typeof p.id !== "string" || !p.id || has(seen, p.id)) return;
      seen[p.id] = 1;
      out.push({ id: p.id, en: oneLine(p.en, LABEL_MAX), es: oneLine(p.es, LABEL_MAX), "default": p["default"] === true });
    });
    return out;
  }
  function presetOf(presets, id) {
    for (var i = 0; i < presets.length; i++) if (presets[i].id === id) return presets[i];
    return null;
  }
  /** The ready-made wheel in a language: the default prizes first, then the others (file order) — 8 slots. */
  function defaultSlots(presets, lang) {
    var ps = cleanPresets(presets), L = lang === "es" ? "es" : "en";
    var offered = ps.filter(function (p) { return !!p[L]; });
    var order = offered.filter(function (p) { return p["default"]; }).concat(offered.filter(function (p) { return !p["default"]; }));
    var out = [];
    for (var i = 0; i < SLOTS; i++) out.push(i < order.length ? { p: order[i].id, t: "" } : { p: "", t: "" });
    return out;
  }
  function slotOf(v, presets, fallback) {
    if (!isMap(v)) return { p: fallback.p, t: fallback.t };
    var p = typeof v.p === "string" ? v.p : "";
    if (p && !presetOf(presets, p)) return { p: fallback.p, t: fallback.t };
    return { p: p, t: p ? "" : typed(v.t, LABEL_MAX) };
  }

  /** Anything → safe settings (the top says what each one is). */
  function normalize(raw, opts) {
    var o = isMap(opts) ? opts : {};
    var presets = cleanPresets(o.presets);
    var r = isMap(raw) ? raw : {};
    var lang = oneOf(r.lang, LANGS, oneOf(o.lang, LANGS, "en"));
    var n = int(r.n, 8);
    if (SEGMENTS.indexOf(n) < 0) n = 8;
    var dflt = defaultSlots(presets, lang);
    var slots = [];
    var given = Array.isArray(r.slots) ? r.slots : [];
    for (var i = 0; i < SLOTS; i++) slots.push(i < given.length ? slotOf(given[i], presets, dflt[i]) : { p: dflt[i].p, t: dflt[i].t });
    return {
      v: 1, lang: lang, n: n, slots: slots, title: typed(r.title, TITLE_MAX),
      ink: oneOf(r.ink, INKS, "color"), sound: bool(r.sound, false), fmt: oneOf(r.fmt, FORMATS, "wheel"),
      info: G.infoAlways(null, o) || bool(r.info, true), paper: oneOf(r.paper, PAPERS, "letter"), orient: oneOf(r.orient, ORIENTS, "portrait"),
    };
  }
  function copySettings(s) { return JSON.parse(JSON.stringify(s)); }
  /** "Fill from presets": every slot the ready-made wheel's again. */
  function fillFromPresets(s, presets) {
    var out = copySettings(s);
    out.slots = defaultSlots(presets, out.lang);
    return out;
  }
  /** "Shuffle order": the n prizes on the wheel in a new order (Fisher–Yates, each step a fair draw from source). */
  function shuffleSlots(s, source) {
    var out = copySettings(s);
    var a = out.slots.slice(0, out.n);
    for (var i = a.length - 1; i > 0; i--) {
      var j = G.unbiasedIndex(i + 1, source);
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    out.slots = a.concat(out.slots.slice(out.n));
    return out;
  }
  /** The n prizes' words (the top). */
  function labels(s, presets, words) {
    var ps = cleanPresets(presets);
    var w = isMap(words) ? words : {};
    var other = s.lang === "es" ? "en" : "es";
    var out = [];
    for (var i = 0; i < s.n; i++) {
      var sl = s.slots[i] || { p: "", t: "" };
      var p = sl.p ? presetOf(ps, sl.p) : null;
      var text = p ? (p[s.lang] || p[other]) : oneLine(sl.t, LABEL_MAX);
      if (!text) text = (str(w.prize) || "Prize {n}").replace("{n}", String(i + 1));
      out.push(text);
    }
    return out;
  }

  /** The words above the wheel: the title typed, else words.title (the language's "Spin the wheel!"). */
  function titleText(s, words) {
    var t = oneLine(isMap(s) ? s.title : "", TITLE_MAX);
    return t || str(isMap(words) ? words.title : "");
  }

  /* ------------------------------------------------------------------ the link */
  var HASH_KEYS = ["lang", "n", "p", "t", "title", "ink", "fmt", "info", "paper", "orient"];
  /** The settings as an address #hash (the n slots on the wheel; info only when off; sound stays on this device). */
  function encode(s) {
    var p = [], t = [], any = false;
    for (var i = 0; i < s.n; i++) {
      p.push(s.slots[i].p);
      t.push(s.slots[i].p ? "" : s.slots[i].t);
      if (!s.slots[i].p && s.slots[i].t) any = true;
    }
    var o = { lang: s.lang, n: s.n, p: p };
    if (any) o.t = t;
    if (s.title) o.title = s.title;
    o.ink = s.ink;
    o.fmt = s.fmt;
    if (!s.info) o.info = false;
    o.paper = s.paper;
    o.orient = s.orient;
    return G.encodeHash(o);
  }
  /** An address #hash → the settings (on the ready-made wheel), or null when it holds none of ours. */
  function decode(hash, opts) {
    var d = G.decodeHash(hash);
    var known = HASH_KEYS.filter(function (k) { return has(d, k); });
    if (!known.length) return null;
    var o = isMap(opts) ? opts : {};
    var raw = {};
    ["lang", "title", "ink", "fmt", "info", "paper", "orient"].forEach(function (k) { if (has(d, k) && typeof d[k] === "string") raw[k] = d[k]; });
    if (has(d, "n")) raw.n = d.n;
    var lang = oneOf(raw.lang, LANGS, oneOf(o.lang, LANGS, "en"));
    var dflt = defaultSlots(o.presets, lang);
    var ps = G.list(d.p), ts = G.list(d.t);
    if (has(d, "p")) {
      raw.slots = [];
      for (var i = 0; i < SLOTS; i++) {
        if (i < ps.length) raw.slots.push(ps[i] ? { p: ps[i], t: "" } : { p: "", t: ts[i] || "" });
        else raw.slots.push(dflt[i]);
      }
    }
    return normalize(raw, o);
  }

  /* ------------------------------------------------------------------ the colours */
  function channel(c) {
    var x = c / 255;
    return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
  }
  /** WCAG relative luminance of "#rrggbb". */
  function luminance(hex) {
    var m = /^#?([0-9a-f]{6})$/i.exec(str(hex));
    if (!m) return 0;
    var v = parseInt(m[1], 16);
    return 0.2126 * channel((v >> 16) & 255) + 0.7152 * channel((v >> 8) & 255) + 0.0722 * channel(v & 255);
  }
  /** WCAG contrast ratio of two "#rrggbb" colours (1 … 21). */
  function contrast(a, b) {
    var x = luminance(a), y = luminance(b);
    return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
  }
  /** The words' colour on a fill: white or ink, whichever reads better (ratio: its contrast; ok: ≥ 4.5). */
  function textOn(fill) {
    var w = contrast(fill, WHITE), k = contrast(fill, INK);
    var best = w >= k ? { color: WHITE, ratio: w } : { color: INK, ratio: k };
    best.ratio = r2(best.ratio);
    best.ok = best.ratio >= AA_TEXT;
    return best;
  }
  /** The n segments' colours: [{ fill, text, ratio }] — a colour whose words would read under 4.5:1 is never used
   *  (the next one of the palette that reads takes its place; the ink saver's white if none). */
  function colors(n, ink) {
    var out = [];
    var usable = PALETTE.filter(function (c) { return textOn(c.fill).ok; });
    for (var i = 0; i < n; i++) {
      if (ink === "bw" || !usable.length) { out.push({ fill: WHITE, text: INK, ratio: r2(contrast(WHITE, INK)) }); continue; }
      var c = usable[i % usable.length], t = textOn(c.fill);
      out.push({ fill: c.fill, text: t.color, ratio: t.ratio });
    }
    return out;
  }

  /* ------------------------------------------------------------------ the labels */
  // each character's share of an em in the site's bold sans (Inter Variable at 700): each class's widest character as
  // Chrome measured it (round 40: every ready-made prize and every letter below; tests/test_r40_prize_wheel.py
  // Labels holds the measures), and a little more. The estimate is never narrower than the real words: the printed
  // wheel and the sign are fitted on it alone (only the screen measures its words afterwards, prize-wheel.js).
  var NARROW = "iljIíìïîÍÌÏÎ|!¡.,:;'’‘·";   // ; 0.343
  var SEMI = "ftr()[]-/`";                  // r 0.423
  var QUOTE = "J\"“”";                     // J 0.584
  var LOWER_WIDE = "bdghnpquñúüùû";        // n, u 0.623 (the other small letters at most 0.602: y)
  var CAP_NARROW = "BEFLPRSTZÉÈÊË";         // Z 0.664 (the other capitals at most 0.777: Q)
  var WIDE = "mwMæœŵǣǽ";                    // œ 0.948 (ŵ: w's)
  var WIDEST = "WÆŒ@%—…ŴǢǼ";                // W 1.038 (Ŵ 1.057: W's, Ǣ Ǽ: Æ's)
  var DIGRAPH = "ǄǅǆǇǈǉǊǋǌǱǲǳĲĳ";
  function charWidth(ch) {
    if (ch === " ") return 0.3;                          // 0.237
    if (NARROW.indexOf(ch) >= 0) return 0.35;
    if (SEMI.indexOf(ch) >= 0) return 0.44;
    if (QUOTE.indexOf(ch) >= 0) return 0.6;
    if (LOWER_WIDE.indexOf(ch) >= 0) return 0.64;
    if (CAP_NARROW.indexOf(ch) >= 0) return 0.68;
    if (WIDE.indexOf(ch) >= 0) return 0.97;
    if (WIDEST.indexOf(ch) >= 0) return 1.06;
    if (DIGRAPH.indexOf(ch) >= 0) return 1.45;           // two letters in one (DŽ, LJ, NJ, DZ, IJ): two letters' room
    if (/[0-9]/.test(ch)) return 0.69;                   // 4 0.676
    var cp = ch.codePointAt ? ch.codePointAt(0) : ch.charCodeAt(0);
    // an emoji or a symbol, drawn from another font (an emoji 1.373; ★ 0.833, ✓ 0.749): the symbols' and the
    // pictographs' blocks (and half an emoji where a phone splits it in two)
    if ((cp >= 0x2600 && cp <= 0x27bf) || (cp >= 0x2b00 && cp <= 0x2bff) || (cp >= 0xd800 && cp <= 0xdfff) || cp >= 0x1f000) return 1.4;
    // the roman numerals (Ⅷ 1.859, from another font); Chinese, Japanese, Korean and the full-width forms (抽 1.0,
    // from another font); then every other alphabet past Latin and the other symbols: a capital 1.2 (Cyrillic Ю
    // 1.042, Cherokee Ꮚ 1.127), anything else an em (Ж 0.914, ω 0.854) — Chrome on Windows, round 40
    // (tests/test_r40_prize_wheel.py OTHER_700). An estimate all the same: prize-wheel.js measures the real words on
    // the screen AND on paper and makes a wider one smaller. The punctuation block (– 0.5) as the Latin letters
    if (cp >= 0x2150 && cp <= 0x218f) return 1.9;
    if ((cp >= 0x1100 && cp <= 0x11ff) || (cp >= 0x2e80 && cp <= 0xa4cf) || (cp >= 0xac00 && cp <= 0xd7af) ||
        (cp >= 0xf900 && cp <= 0xfaff) || (cp >= 0xfe30 && cp <= 0xfe4f) || (cp >= 0xff00 && cp <= 0xffef)) return 1.1;
    if (cp >= 0x250 && !(cp >= 0x2000 && cp <= 0x206f)) return ch !== ch.toLowerCase() ? 1.2 : 1.0;
    if (ch !== ch.toLowerCase()) return 0.79;
    if (/[a-zñáéóúü]/.test(ch)) return 0.62;
    return 0.72;                                         // anything else (& 0.672, ß 0.657, ? 0.56, – 0.5)
  }
  /** A line's width in ems (an estimate: see charWidth). */
  function textWidth(s) {
    var w = 0, a = Array.from ? Array.from(str(s)) : str(s).split("");
    for (var i = 0; i < a.length; i++) w += charWidth(a[i]);
    return w;
  }
  /** The ways to put the words on two lines: at each space; with none, between two characters. */
  function splits(text) {
    var out = [], a = Array.from ? Array.from(text) : text.split("");
    for (var i = 1; i < a.length - 1; i++) {
      if (a[i] === " ") out.push([a.slice(0, i).join(""), a.slice(i + 1).join("")]);
    }
    if (!out.length) for (var j = 1; j < a.length; j++) out.push([a.slice(0, j).join(""), a.slice(j).join("")]);
    return out;
  }
  /** The best two lines: the longer of the two as short as can be. */
  function bestSplit(text) {
    var best = null, bw = Infinity;
    splits(text).forEach(function (sp) {
      var w = Math.max(textWidth(sp[0]), textWidth(sp[1]));
      if (w < bw - 1e-9) { bw = w; best = sp; }
    });
    return best ? { lines: best, em: bw } : { lines: [text], em: textWidth(text) };
  }
  /** A label's room in a segment for `count` lines at `font` (UNITS): { from, to } along its middle line. */
  function room(n, font, count, r, hub) {
    var h = count * font * LH;
    var pad = r * PAD;
    var half = Math.PI / n;      // half the segment's angle, in radians
    var from = hub + pad;
    if (n > 2) from = Math.max(from, (h / 2 + pad * 0.6) / Math.tan(half));
    var outer = r - pad;
    var to = outer > h / 2 ? Math.sqrt(outer * outer - (h / 2) * (h / 2)) : 0;
    return { from: from, to: to };
  }
  /** A prize's words in its segment (the top): { lines, font, w (UNITS), fits, from, to }. geo: { n, minFont,
   *  maxFont, r, hub } (UNITS; r and hub: the wheel's own by default). */
  function fitLabel(text, geo) {
    var g = isMap(geo) ? geo : {};
    var n = SEGMENTS.indexOf(g.n) >= 0 ? g.n : 8;
    var r = g.r > 0 ? g.r : R, hub = g.hub >= 0 ? g.hub : HUB;
    var min = g.minFont > 0 ? g.minFont : 12;
    // (half the wheel at most: no label is bigger, and the sizes tried stay a few hundred)
    var max = Math.min(g.maxFont > 0 ? Math.max(g.maxFont, min) : Math.max(MAX_FONT[n], min), UNITS / 2);
    var words = oneLine(text, LABEL_MAX) || "?";
    var two = bestSplit(words);
    var one = { lines: [words], em: textWidth(words) };
    var tries = two.lines.length > 1 ? [one, two] : [one];
    // the sizes tried: max, then down a fixed STEP (a grid that does not depend on the floor: two floors under the size
    // that fits give the very same label — the build's sample and the browser's sheet), the floor itself last
    for (var k0 = 0; ; k0++) {
      var f = max - k0 * FIT_STEP;
      if (f < min - 1e-9) f = min;
      for (var k = 0; k < tries.length; k++) {
        var t = tries[k], rm = room(n, f, t.lines.length, r, hub);
        if (t.em * f <= rm.to - rm.from) return { lines: t.lines, font: r2(f), w: r2(t.em * f), fits: true, from: r2(rm.from), to: r2(rm.to) };
      }
      if (f <= min) break;
    }
    var last = two.lines.length > 1 ? two : one, rl = room(n, min, last.lines.length, r, hub);
    return { lines: last.lines, font: r2(min), w: r2(last.em * min), fits: false, from: r2(rl.from), to: r2(rl.to) };
  }

  /* ------------------------------------------------------------------ the drawing */
  /** The point at `deg` degrees clockwise from the top, `rad` from the centre. */
  function at(deg, rad) {
    var a = deg * Math.PI / 180;
    return { x: r2(C + rad * Math.sin(a)), y: r2(C - rad * Math.cos(a)) };
  }
  function segPath(a0, a1, r) {
    var p0 = at(a0, r), p1 = at(a1, r);
    return "M" + C + " " + C + "L" + p0.x + " " + p0.y + "A" + r + " " + r + " 0 " + (a1 - a0 > 180 ? 1 : 0) + " 1 " + p1.x + " " + p1.y + "Z";
  }
  /** The wheel (the top): every segment's angles, path, colours and label. opts: { minFont, maxFont } in UNITS. */
  function layout(s, words, opts) {
    var o = isMap(opts) ? opts : {};
    var n = SEGMENTS.indexOf(s.n) >= 0 ? s.n : 8;
    var span = 360 / n;
    var cols = colors(n, s.ink);
    var segs = [];
    for (var i = 0; i < n; i++) {
      var a0 = i * span, a1 = (i + 1) * span, mid = a0 + span / 2;
      var fit = fitLabel(words[i], { n: n, minFont: o.minFont, maxFont: o.maxFont });
      // along the middle line, a little nearer the rim than the centre of its room; upright on the left half
      var spare = Math.max(0, fit.to - fit.from - fit.w);
      var x = fit.to - spare * 0.4 - fit.w / 2;
      var left = mid > 180;
      var lh = fit.font * LH, ys = [];
      for (var k = 0; k < fit.lines.length; k++) ys.push(r2((k - (fit.lines.length - 1) / 2) * lh));
      segs.push({
        i: i, a0: r2(a0), a1: r2(a1), mid: r2(mid), path: segPath(a0, a1, R), fill: cols[i].fill, text: cols[i].text,
        ratio: cols[i].ratio,
        label: { lines: fit.lines, font: fit.font, x: r2(left ? -x : x), ys: ys, rotate: r2(left ? mid + 90 - 360 : mid - 90), fits: fit.fits, w: fit.w,
                 room: r2(fit.to - fit.from) },
      });
    }
    return { size: UNITS, c: C, r: R, rim: RIM, hub: HUB, n: n, ink: s.ink === "bw" ? "bw" : "color", segments: segs };
  }
  function node(tag, a, kids, text) {
    var o = { tag: tag, a: a || {} };
    if (kids && kids.length) o.kids = kids;
    if (text !== undefined) o.text = text;
    return o;
  }
  /** The drawing as plain nodes (the top). */
  function svg(lay, opts) {
    var o = isMap(opts) ? opts : {};
    var bw = lay.ink === "bw";
    var line = bw ? INK : WHITE;
    var rot = [];
    lay.segments.forEach(function (sg) {
      rot.push(node("path", { "class": "whl-seg", d: sg.path, fill: sg.fill, stroke: line, "stroke-width": bw ? 3 : 4, "stroke-linejoin": "round", "data-i": sg.i }));
    });
    lay.segments.forEach(function (sg) {
      var lb = sg.label;
      var spans = lb.lines.map(function (t, k) { return node("tspan", { x: lb.x, y: lb.ys[k] }, null, t); });
      rot.push(node("text", {
        "class": "whl-label", transform: "translate(" + C + " " + C + ") rotate(" + lb.rotate + ")", fill: sg.text,
        "font-size": lb.font, "font-weight": 700, "text-anchor": "middle", "dominant-baseline": "central", "data-i": sg.i,
      }, spans));
    });
    // the pegs: a dot on the rim at every border (the tick sound's)
    var pegR = R + RIM / 2;
    lay.segments.forEach(function (sg) {
      var p = at(sg.a0, pegR);
      rot.push(node("circle", { "class": "whl-peg", cx: p.x, cy: p.y, r: 6.5, fill: PEG_FILL[lay.ink] }));
    });
    var kids = [];
    if (o.cut) kids.push(node("circle", { "class": "whl-cut", cx: C, cy: C, r: R + RIM + 14, fill: "none", stroke: "#8d879a", "stroke-width": 2.5, "stroke-dasharray": "14 10" }));
    // the rim: a dark ring in colour; with the ink saver a white one between two thin lines (little ink)
    kids.push(node("circle", { "class": "whl-rim", cx: C, cy: C, r: R + RIM / 2, fill: "none", stroke: RIM_FILL[lay.ink], "stroke-width": RIM }));
    if (bw) kids.push(node("circle", { "class": "whl-rim-line", cx: C, cy: C, r: R + RIM, fill: "none", stroke: INK, "stroke-width": 3 }));
    kids.push(node("g", { "class": "whl-rotor", transform: "rotate(0 " + C + " " + C + ")" }, rot));
    if (o.hub === "mark") {
      // the brass fastener's mark: a small ring and a cross at the centre
      kids.push(node("circle", { "class": "whl-mark", cx: C, cy: C, r: 16, fill: WHITE, stroke: INK, "stroke-width": 2.5 }));
      kids.push(node("path", { "class": "whl-mark", d: "M" + (C - 26) + " " + C + "H" + (C + 26) + "M" + C + " " + (C - 26) + "V" + (C + 26), stroke: INK, "stroke-width": 2 }));
    } else {
      kids.push(node("circle", { "class": "whl-hub", cx: C, cy: C, r: HUB, fill: bw ? WHITE : RIM_FILL.color, stroke: bw ? INK : PEG_FILL.color, "stroke-width": 6 }));
      kids.push(node("circle", { "class": "whl-hub-dot", cx: C, cy: C, r: 14, fill: bw ? INK : PEG_FILL.color }));
    }
    if (o.pointer) {
      // the pointer: at the top, over the rim, pointing down into the segment that wins
      var top = C - R - RIM;
      kids.push(node("path", { "class": "whl-pointer", d: "M" + (C - 34) + " " + r2(top - 28) + "H" + (C + 34) + "L" + C + " " + r2(top + 58) + "Z",
        fill: bw ? WHITE : "#b42318", stroke: bw ? INK : WHITE, "stroke-width": 5, "stroke-linejoin": "round" }));
    }
    var vb = o.pointer ? "0 -10 " + UNITS + " " + (UNITS + 10) : "0 0 " + UNITS + " " + UNITS;
    return { viewBox: vb, nodes: kids, title: str(o.title) };
  }

  /* ------------------------------------------------------------------ the spin */
  /** A whole number from lo to hi (both included), a fair draw from source. */
  function between(lo, hi, source) { return lo + G.unbiasedIndex(hi - lo + 1, source); }
  /** The next spin (the top): the result first, then where the wheel stops. */
  function spin(n, from, source) {
    var k = SEGMENTS.indexOf(n) >= 0 ? n : 8;
    var start = typeof from === "number" && isFinite(from) ? from : 0;
    var index = G.unbiasedIndex(k, source);
    var span = 360 / k, edge = span * EDGE;
    // a point inside the segment, EDGE of its width from both borders: 10,000 places to choose from
    var angle = index * span + edge + (span - 2 * edge) * (G.unbiasedIndex(10001, source) / 10000);
    var turns = between(TURNS[0], TURNS[1], source);
    var ms = between(SPIN_MS[0], SPIN_MS[1], source);
    // the pointer reads the segment at wheel angle (−rotation): the wheel stops at a rotation ≡ −angle (mod 360)
    var target = ((360 - angle) % 360 + 360) % 360;
    var now = ((start % 360) + 360) % 360;
    var delta = ((target - now) % 360 + 360) % 360;
    if (delta > 360 - 1e-9) delta = 0;   // (a rounding error a hair under a whole turn: none)
    return { index: index, angle: angle, to: start + delta + 360 * turns, turns: turns, ms: ms };
  }
  /** The ease-out (quartic) curve: fast at first, slowing to a stop. */
  function ease(t) {
    var x = t <= 0 ? 0 : t >= 1 ? 1 : t;
    return 1 - Math.pow(1 - x, 4);
  }
  /** The wheel's rotation `elapsed` ms into a spin from `from` (plan: spin()'s). */
  function rotationAt(plan, from, elapsed) {
    var t = plan.ms > 0 ? elapsed / plan.ms : 1;
    return from + (plan.to - from) * ease(t);
  }
  /** The segment under the pointer when the wheel is turned `rotation` degrees clockwise. */
  function indexAt(rotation, n) {
    var k = SEGMENTS.indexOf(n) >= 0 ? n : 8;
    var a = ((-rotation % 360) + 360) % 360;
    var i = Math.floor(a / (360 / k));
    return i >= k ? k - 1 : i;
  }
  /** How many borders passed under the pointer between two rotations (a tick each). */
  function pegsPassed(from, to, n) {
    var span = 360 / (SEGMENTS.indexOf(n) >= 0 ? n : 8);
    return Math.abs(Math.floor(to / span) - Math.floor(from / span));
  }

  /* ------------------------------------------------------------------ the history */
  var TALLY_MAX = 100;    // different prizes counted one by one (a wheel holds 8; more are in the total only)
  /** A spin as kept: { label, i } — its words (one line, at most LABEL_MAX, never empty) and its segment (0 … 7) —
   *  or null when it is not one (junk, an older or broken keeping: never a blank line in the list). */
  function spinOf(e) {
    if (!isMap(e) || typeof e.label !== "string") return null;
    var label = oneLine(e.label, LABEL_MAX);
    if (!label) return null;
    var i = int(e.i, 0);
    return { label: label, i: i >= 0 && i < SLOTS && i % 1 === 0 ? i : 0 };
  }
  function spinList(list) {
    var out = [];
    (Array.isArray(list) ? list : []).forEach(function (e) { var x = spinOf(e); if (x) out.push(x); });
    return out;
  }
  /** A spin added to the list (newest first, the last HISTORY_MAX); an entry that is not a spin changes nothing. */
  function addSpin(list, entry) {
    var e = spinOf(entry), a = spinList(list);
    return (e ? [e].concat(a) : a).slice(0, HISTORY_MAX);
  }
  function countOf(by, label) {
    for (var k = 0; k < by.length; k++) if (by[k].label === label) return by[k];
    return null;
  }
  /** A list's (newest first) count of each prize: [{ label, n }] in the order first drawn. */
  function tallyOf(list) {
    var by = [];
    for (var k = list.length - 1; k >= 0; k--) {
      var c = countOf(by, list[k].label);
      if (c) c.n++;
      else if (by.length < TALLY_MAX) by.push({ label: list[k].label, n: 1 });
    }
    return by;
  }
  /** The spins so far as kept in this browser, made safe: { last: the last HISTORY_MAX spins (newest first), total:
   *  every spin since the count started over, by: [{ label, n }] each prize's count (in the order first drawn) }.
   *  raw: what was kept — such a history, or the list alone (an older keeping); a count that does not hold (none, a
   *  total under its own counts or under the list) is counted again from the list. */
  function history(raw) {
    var r = isMap(raw) ? raw : { last: raw };
    var last = spinList(r.last).slice(0, HISTORY_MAX);
    var by = [], sum = 0;
    (Array.isArray(r.by) ? r.by : []).forEach(function (c) {
      if (!isMap(c) || typeof c.label !== "string" || by.length >= TALLY_MAX) return;
      var label = oneLine(c.label, LABEL_MAX), n = typeof c.n === "number" ? c.n : NaN;
      if (!label || !(n >= 1 && n % 1 === 0 && n < 1e9) || countOf(by, label)) return;
      by.push({ label: label, n: n });
      sum += n;
    });
    var total = typeof r.total === "number" && r.total % 1 === 0 && r.total < 1e9 ? r.total : -1;
    if (!by.length || total < sum || total < last.length) {
      by = tallyOf(last);
      total = last.length;
    }
    return { last: last, total: total, by: by };
  }
  /** The history (history()'s) with one more spin: in the list, the total and its prize's count. An entry that is
   *  not a spin changes nothing. */
  function record(h, entry) {
    var x = history(h), e = spinOf(entry);
    if (!e) return x;
    x.last = [e].concat(x.last).slice(0, HISTORY_MAX);
    x.total += 1;
    var c = countOf(x.by, e.label);
    if (c) c.n++;
    else if (x.by.length < TALLY_MAX) x.by.push({ label: e.label, n: 1 });
    return x;
  }
  /** Each prize's count — of a history (history()'s: every spin since the count started over) or of a list (its
   *  spins) —: most first, then the one drawn first. */
  function counts(x) {
    var by = Array.isArray(x) ? tallyOf(spinList(x)) : history(x).by;
    var out = by.map(function (c, k) { return { label: c.label, n: c.n, first: k }; });
    out.sort(function (a, b) { return b.n - a.n || a.first - b.first; });
    return out.map(function (c) { return { label: c.label, n: c.n }; });
  }
  /** "Candy!" / "¡Dulces!" — a label with its own ! or ? as it is. */
  function resultText(label, lang) {
    var s = oneLine(label, LABEL_MAX);
    if (/[!?¡¿]/.test(s)) return s;
    return lang === "es" ? "¡" + s + "!" : s + "!";
  }

  /* ------------------------------------------------------------------ on paper */
  // the pages' fixed parts (areas/games.css .gm-sheet-head / -foot and areas/prize-wheel.css hold to them): the head —
  // a title of two lines at 24 pt (prize-wheel.js makes a longer one smaller, then cuts it: GVGamesUI.twoLines), the
  // sign's with its line under it —, the small print's one line, the room between the head and the body, the wheel's
  // line of instructions, the pointer page's steps, the stand
  var HEAD_IN = 0.86, HEAD_SIGN_IN = 1.06, FOOT_IN = 0.3, GAP_IN = 0.12, HOW_IN = 0.22, STEPS_IN = 0.85, STAND_W = 1.6, STAND_TAB = 0.5;
  // a column beside the wheel (or the sign's list): the room between them, its least and its most width (at the least
  // the strip still says where we meet: GVGames.INFO)
  var COL_GAP = 0.25, COL_MIN = 2.4, COL_MAX = 4.6;
  // …and the strip in it is Large print's: the column is empty above it, so its words are 9 pt or more, its code 0.8 in
  // (an ordinary one had 7 to 8 pt in Letter's column, and in Spanish the shorter words)
  var COL_STRIP = { large: true };
  // the cut circle's share of the drawing's width (the drawing is a little wider: the dashes' own thickness)
  var CUT = (R + RIM + 16) / C;
  function r3(n) { return Math.round(n * 1000) / 1000; }
  function floor2(n) { return Math.floor(n * 100 + 1e-6) / 100; }
  /** The wheel page (the top). */
  function wheelPage(s, area) {
    var bodyH = area.h - HEAD_IN - GAP_IN - FOOT_IN, full = s.info ? G.infoBox(area.w) : null;
    var under = Math.min(area.w, bodyH - HOW_IN - (full ? full.room : 0));
    var side = s.orient === "landscape" ? Math.min(bodyH, area.w - COL_GAP - COL_MIN) : 0;
    var page = { kind: "wheel", layout: side > under ? "side" : "under", col: 0, strip: full };
    var cut = Math.max(under, side);
    if (page.layout === "side") {
      // (with no strip the column is the wheel's own margin: the same on both sides of it)
      page.col = floor2(s.info ? Math.min(COL_MAX, area.w - cut - COL_GAP) : (area.w - cut) / 2 - COL_GAP / 2);
      page.strip = s.info ? G.infoBox(page.col, COL_STRIP) : null;
    }
    page.d = r3(cut / CUT);
    page.trim = r3(page.d * (1 - CUT) / 2);
    page.minFont = r2(MIN_PT / (page.d * 72 / UNITS));
    return page;
  }
  /** The pointer and its stand, in the room over the steps and the strip: the arrow on the left; the stand — three panels
   *  folded into a triangle and a glue tab — down the right (portrait), or across under the arrow (landscape: the page
   *  is not tall enough for it). */
  function pointerPage(s, area) {
    var strip = s.info ? G.infoBox(area.w) : null;
    var w = area.w, h = floor2(area.h - HEAD_IN - GAP_IN - STEPS_IN - (strip ? strip.room : 0) - FOOT_IN);
    var arrow = { x: 0.2, y: 0.15, w: 2.4, h: 3.4 }, stand;
    if (s.orient === "landscape") {
      arrow = { x: 0.2, y: 0.05, w: 1.9, h: floor2(Math.min(2.7, h - 0.05 - 0.2 - STAND_W - 0.05)) };
      stand = { dir: "h", x: 0.2, y: floor2(arrow.y + arrow.h + 0.2), w: STAND_W, panel: floor2(Math.min(2.2, (w - 0.4 - STAND_TAB) / 3)), tab: STAND_TAB };
    } else {
      stand = { dir: "v", x: floor2(w - STAND_W - 0.4), y: 0.15, w: STAND_W, panel: floor2(Math.min(2.2, (h - 0.3 - STAND_TAB) / 3)), tab: STAND_TAB };
    }
    return { kind: "pointer", w: w, h: h, arrow: arrow, stand: stand, strip: strip };
  }
  /** The prize sign: every prize on one line, as big as the page allows (60 pt at most, MIN_PT at least). */
  function signPage(s, area, words) {
    var n = Math.max(words.length, 1), widest = 1;
    words.forEach(function (w) { widest = Math.max(widest, textWidth(w)); });
    var sizeIn = function (w, h) {
      // (a line: its words at 1.15 and the gap of 0.45 between two — areas/prize-wheel.css .whl-sign-list — and room)
      return Math.floor(Math.max(MIN_PT, Math.min(60, h / n * 72 / 1.75, (w - 0.9) * 72 / widest)) * 2) / 2;
    };
    var bodyH = area.h - HEAD_SIGN_IN - GAP_IN - FOOT_IN, full = s.info ? G.infoBox(area.w) : null;
    var page = { kind: "sign", pt: sizeIn(area.w, bodyH - (full ? full.room : 0)), rows: words.length, layout: "under", col: 0, strip: full };
    if (s.info && s.orient === "landscape") {
      var pt = sizeIn(area.w - COL_GAP - COL_MIN, bodyH);
      if (pt > page.pt) {
        page.pt = pt;
        page.layout = "side";
        page.col = floor2(Math.max(COL_MIN, Math.min(COL_MAX, area.w - COL_GAP - 0.9 - widest * pt / 72)));
        page.strip = G.infoBox(page.col, COL_STRIP);
      }
    }
    return page;
  }
  /** The pages for s.fmt on s.paper / s.orient (the top). Sizes in inches; fonts in points. */
  function plan(s, words) {
    var box = G.sheetBox(s.paper, s.orient), area = box.area, pages = [];
    if (s.fmt === "sign") pages.push(signPage(s, area, words));
    else pages.push(wheelPage(s, area));
    if (s.fmt === "pointer") pages.push(pointerPage(s, area));
    return { box: box, pages: pages };
  }

  root.GVWheel = {
    VERSION: VERSION, LANGS: LANGS.slice(), SEGMENTS: SEGMENTS.slice(), SLOTS: SLOTS, LABEL_MAX: LABEL_MAX,
    TITLE_MAX: TITLE_MAX, MIN_PX: MIN_PX, MIN_PT: MIN_PT, HISTORY_MAX: HISTORY_MAX, SPIN_MS: SPIN_MS.slice(),
    TURNS: TURNS.slice(), EDGE: EDGE, UNITS: UNITS, FORMATS: FORMATS.slice(), INKS: INKS.slice(), INK: INK,
    WHITE: WHITE, AA_TEXT: AA_TEXT, PALETTE: PALETTE.map(function (c) { return { name: c.name, fill: c.fill }; }),
    GEOMETRY: { c: C, r: R, rim: RIM, hub: HUB, pad: PAD, lh: LH, maxFont: { 2: MAX_FONT[2], 4: MAX_FONT[4], 8: MAX_FONT[8] } },
    // the settings and the link
    normalize: normalize, defaultSlots: defaultSlots, fillFromPresets: fillFromPresets, shuffleSlots: shuffleSlots,
    labels: labels, titleText: titleText, encode: encode, decode: decode,
    // the colours
    luminance: luminance, contrast: contrast, textOn: textOn, colors: colors,
    // the labels and the drawing
    textWidth: textWidth, fitLabel: fitLabel, layout: layout, svg: svg,
    // the spin and the history
    spin: spin, ease: ease, rotationAt: rotationAt, indexAt: indexAt, pegsPassed: pegsPassed,
    addSpin: addSpin, history: history, record: record, counts: counts, resultText: resultText, TALLY_MAX: TALLY_MAX,
    // on paper
    plan: plan,
  };
})(typeof window !== "undefined" ? window : globalThis);
