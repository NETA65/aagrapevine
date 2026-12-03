/* Missing Titles (Títulos escondidos) — the book-covers game's logic, /games/missing-titles/ (src/pages/
   games-missing-titles.njk; Committee › Games). Players match Grapevine and La Viña book covers with their titles:
   the covers are the cropped cover ART the site keeps of each store book (data/site/shop.json `books`, the Shop's
   #books — scripts/sync/shop.py crops the art above each cover's title band, so no cover here shows its title).
   This file is the game's pure logic, window.GVTitles; the page's Alpine builder is missing-titles.js, its look
   areas/missing-titles.css (classes mtl-, on the shared builder frame and paper of areas/games.css, gm-), its words
   src/_i18n/missing-titles.json (titles.*: titles.sheet.* is what a SHEET prints, in the sheet's own language). The
   owner's guide: how-to/missing-titles.md.
   Built on window.GVGames (games-core.js, loaded first): the seeded chance (rng, subSeed, sample, shuffle), the game
   code, the paper (sheetBox), the link (encodeHash / decodeHash) and the value helpers. Pure: no DOM, no storage, no
   clock, no network. A plain script (no imports; no optional chaining, ??, arrow functions, let or const: an older
   phone must run it). The build runs it in Node too (eleventy/game-cores.js gameCore(), through
   eleventy/filters/missing-titles.js titlesSample) for the page's no-JavaScript sample: the very sheet the builder
   draws with the same settings and code. Tested in Node by tests/test_r40_missing_titles.py.

   THE BOOKS — books(list) cleans the page's list (eleventy/filters/missing-titles.js titlesBooks: only what the game
   needs, { id, pub "gv"|"lv", lang, short — the title the game prints, in the book's own language —, art — the
   site-relative address of the square art crop, "" when the book has none —, group — the same artwork in another
   edition or the other store: "best-of-bill" —, w, h — the art's pixels, aka — the other names the book goes by:
   its subtitle, its title in the other language }); a book without id, store or title is left out, an art address
   that is not a plain site path is "".
   THE FAMILIES — families(books) → { group: family }: the books that are ONE book to a player, whatever their
   cover: the same group (the same artwork: Best of Bill and its large print, El Lenguaje del Corazón and The
   Language of the Heart), the same title (two groups whose titles read the same — "Language of the Heart" / "The
   Language of the Heart": titleKey), and a book whose title is another's aka: the same book with other art in the
   other store (La Viña's "Sobriedad Emocional" is Grapevine's "Emotional Sobriety"; "El Grupo Base", "The Home
   Group"), or a book named by another book's subtitle (Emotional Sobriety: The Next Frontier, and a book called
   "The Next Frontier"). Two books of a family on one sheet would give a player two right answers (a bilingual player
   could match either title to either cover; "The Next Frontier" is the shown Emotional Sobriety's subtitle) — so a
   sheet has ONE book of a family, never another as its decoy. A family is named by its smallest group (the same
   name in every browser and in Node). (A box of several books — Grapevine's "The Next Frontier: Emotional Sobriety
   I & II" — never gets here: the build leaves it out of the game, eleventy/filters/missing-titles.js titlesBooks, as
   its volumes may be covers of their own: Emotional Sobriety II's cover would match the box's title too.)
   THE POOL — pool(books, s): the books of the chosen store(s) (s.pubs "gv" | "lv" | "both"), ONE per family. Of a
   family, the book of the sheet language's store first (a Spanish sheet shows "Bajo el Mismo Techo", an English one
   "One Big Tent"), then the store's own order. → { covers: the books with art (what a sheet can show), titles: the
   first book of every family, with art or not (the decoys come from these: a book without art is still a title) }
   — each list in id order (the store's order moves when a book comes or goes; ids stay), each book with its key
   (titleKey) and family. A shown cover's family has exactly one book in titles, so a sheet of n covers has
   titles.length − n possible decoys, whichever covers it shows.
   available(books, s) → how many covers the settings can show (covers.length).

   THE SETTINGS — normalize(raw, base) makes anything (a link, storage, junk) a complete, safe settings object
   (DEFAULTS; base.lang: the page's language, the default sheet language and store):
     pubs     "gv" | "lv" | "both"           whose books (default: the page language's store)
     lang     "en" | "es"                     the sheet's own words (titles stay as published, in their language)
     level    "easy" | "medium" | "hard"      Easy: the numbered list has exactly the shown titles · Medium: the list
                                              adds DECOYS, titles of books not shown, about half as many again
                                              (ceil(n / 2), as many as the pool has) · Hard: no list, a line under
                                              each cover to write its title
     format   "sheet" | "memory" | "show"     Sheet: ONE page, the covers' grid (a number box on each) and the list ·
                                              Memory cards: a cover card and a title card a book to cut apart, as
                                              many pages as needed · Show cards: one big cover a page (or two: per)
                                              for a group's "Name that book", the titles to choose from on a page of
                                              their own, the answers on the answer page
     count    6…60 (COUNT_MAX)                how many covers; the sheets show min(count, available) — so a count
                                              kept across a change of store comes back when the store does
     per      1 | 2                           show cards on a page
     sheets   1…100 (SHEETS_MAX)              sheets (Sheet) or sets of cards (Memory, Show) — each its own covers
                                              and order (sheet n: rng(subSeed(code, n)))
     same     true | false                    all the same: every sheet sheet 1's (one answer key)
     code     a game code (GVGames.cleanCode) "" until the builder draws one
     key      true | false                    the answer key, at the end
     paper    "letter" | "a4"   orient "portrait" | "landscape"
     title    typed (TITLE_MAX characters; "" = the sheet language's "Missing Titles")
     name     true | false                    a line for a name (Sheet)
     ink      "color" | "bw"                  the ink saver: the covers in grey, no colour on the sheet
   encode(s) → the "#…" link of the settings (GVGames.encodeHash) · fromHash(hash, base) → its settings (normalized),
   or null when the hash holds none of this game's keys.

   THE DRAW — draw(books, s, n): sheet (or set) n, 1-based — its covers (count of the pool, seeded: the same code,
   settings and books give the same sheet on any device), its numbered list (the shown titles and the decoys,
   shuffled; a decoy is never of a shown cover's family, never twice) and answer[i], the list number of cover i.
   decoys(books, s) → how many decoy titles each sheet's list has (Medium: min(ceil(n / 2), titles − n); else 0) —
   0 at Medium when the chosen books have no others (La Viña's 15 covers, all shown): the sheet then says what an
   Easy one says (no "some titles have no cover"), and the builder says why.

   THE PAGES — plan(books, s, words, opts) → { ok, error ("none": no covers at all, "short": fewer than MIN_COVERS),
   have, need, k (covers a sheet), decoys, sets, distinct (1 when all the same), total (pages), pages: [{ kind, sub,
   set, page, of }] } and page(books, s, words, i, opts) / pages(books, s, words, opts) → the page models the builder
   (and the build's sample) draw, everything measured in INCHES on the paper of sheetBox(s.paper, s.orient) and every
   word in points, never under MIN_PT (7) — the layout made to fit by estimated text widths (estIn: a little wider
   than the site's fonts, so the sheet fits; the builder measures again and only ever shrinks):
     sheet    the puzzle: head (title, subtitle, instructions), the name line, the grid { cols, rows, cell, gap, box
              (the number box), below / lines (Hard: the room and lines to write in) } of covers [{ n, art, w, h, alt
              "Cover n" — never the title: the alt text must not give the answer away }], the list { cols: [[{ num,
              title, lang }]], pt } (Easy, Medium), the footer (meta "Puzzle n of N · Code X", the books' address, the
              credit line)
     key      the answers: sub "sheet" (the sheet with each box's number or each line's title), "show" (the cards'
              numbers and titles) or "cards" (the memory cards: each cover small with its title, the decoys after);
              its footer names what the game's pages name ("Answers · Puzzle n" for sheets, "Answers · Set n" for
              cards)
     memory   one page of cut-apart cards: sub "covers" (the art; Hard: a line under it) or "titles" (each title
              centred, its size fitted), grid { cols, rows, card, pad, head — the head's height: the title and what
              the page holds on as many lines as they take } and the dashed cut lines
     show     one or two big covers, numbered, "Which book is this?"
     list     the titles to choose from for the show cards (Easy, Medium), alphabetical, in big print
   opts: { site — the site's address for the footer ("grapevine.neta65.org") }. words: the sheet's words in its language
   (titles.sheet.* and games.sheet.* without their prefixes; a word missing is "").

   ESTIMATES — estIn(text, pt, bold) the width in inches of a line of text; wrap(text, pt, width, bold) its lines. */
(function (root) {
  "use strict";

  var G = root.GVGames;
  var VERSION = "1.0.0";
  var LEVELS = ["easy", "medium", "hard"];
  var FORMATS = ["sheet", "memory", "show"];
  var PUBS = ["gv", "lv", "both"];
  var PRESETS = [6, 9, 12, 16, 20, 24];
  var MIN_COVERS = 6, COUNT_MAX = 60, SHEETS_MAX = 100, TITLE_MAX = 60;
  var AKA_MAX = 4;          // a book's other names kept (its subtitle, its title in the other language)
  var MIN_PT = 7;
  var DEFAULTS = {
    pubs: "gv", lang: "en", level: "easy", format: "sheet", count: 12, per: 1, sheets: 1, same: false, code: "",
    key: true, paper: "letter", orient: "portrait", title: "", name: true, ink: "color",
  };
  var KEYS = ["pubs", "lang", "level", "format", "count", "per", "sheets", "same", "code", "key", "paper", "orient", "title",
    "name", "ink"];
  // (the store of a language: a Spanish sheet shows La Viña's book of a group first)
  var STORE_OF = { en: "gv", es: "lv" };

  // ---- the paper (inches; points / 72) — the sizes areas/games.css and areas/missing-titles.css draw with
  var LH = 1.25;            // the line height the estimates count (the stylesheet's is 1.2)
  var SAFE = 0.06;          // inches kept free on every page: a rounding never pushes a page onto two
  var HEAD = { logo: 0.56, titlePt: 20, subPt: 10, base: 0.14, introPt: 10.5, introTop: 0.08 };
  var NAME_H = 0.34, BODY_TOP = 0.12, FOOT_PT = 7.5, FOOT_TOP = 0.15;
  var GAP = 0.14;           // between the covers of a sheet
  var LIST_GAP = 0.16, LIST_H = 0.22, LIST_PTS = [11, 10.5, 10, 9.5, 9, 8.5, 8, 7.5, 7], COL_GAP = 0.22;
  var CELL_MAX = 2.6, CELL_GOOD = 1.3;
  var WRITE_LINE = 0.3;     // a line to write a title on (Hard)
  var MEMORY = { pad: 0.14, headPt: 12, introPt: 8, max: 2.6, write: 0.56, titleMax: 18 };
  var SHOW = { head1: 0.85, head2: 0.5, max: 6.5, gap: 0.3 };
  var KEY = { heading: 0.4, thumbMax: 1.3, gap: 0.14, capPt: 7.5, capLines: 3 };
  var BIG_PTS = [22, 20, 18, 16, 15, 14, 13, 12, 11, 10, 9, 8, 7.5, 7];
  var BIG_WRAP = 14;        // a big list's titles each on one line above this size (a title in two is harder to read)
  var BIG_MB = 0.06;        // inches under each title of a big list

  /* ------------------------------------------------------------------ small helpers */
  function isMap(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function has(o, k) { return !!o && Object.prototype.hasOwnProperty.call(o, k); }
  function str(v) { return G.str(v); }
  function r3(n) { return Math.round(n * 1000) / 1000; }
  function word(words, k) { return isMap(words) && typeof words[k] === "string" ? words[k] : ""; }
  function fmt(tpl, vars) { return G.fmt(tpl, vars); }
  function stripMarks(s) {
    if (typeof s.normalize === "function") return s.normalize("NFD").replace(/[̀-ͯ]/g, "");
    return s;
  }
  /** Two titles that read the same ("The Language of the Heart" / "Language of the Heart", "Lo Mejor de Bill" /
   *  "lo mejor de bill") have the same key: one of them is enough on a sheet. */
  function titleKey(t) {
    var s = stripMarks(str(t)).toLowerCase().replace(/^\s*(the|el|la|los|las|lo)\s+/, "");
    return s.replace(/[^a-z0-9ñ]+/g, "");
  }
  /** A plain sort key for the alphabetical lists (the same order in every browser and in Node). */
  function sortKey(t) { return stripMarks(str(t)).toLowerCase().replace(/[^a-z0-9 ]+/g, "").replace(/\s+/g, " ").trim(); }

  /* ------------------------------------------------------------------ text estimates */
  // the widths of the site's fonts (Inter on the sheet; Fraunces for the titles) in ems, a little generous
  var NARROW = " iljI.,:;'’!|()[]-ftr";
  function charEm(c) {
    if (c === " ") return 0.28;
    if (NARROW.indexOf(c) >= 0) return 0.33;
    if (c === "m" || c === "w" || c === "M" || c === "W") return 0.88;
    if (c >= "0" && c <= "9") return 0.6;
    if (c.toUpperCase() === c && c.toLowerCase() !== c) return 0.7;
    return 0.56;
  }
  /** The width in inches of one line of `text` at `pt` (bold: a little wider). */
  function estIn(text, pt, bold) {
    var s = str(text), em = 0;
    for (var i = 0; i < s.length; i++) em += charEm(s.charAt(i));
    return em * pt / 72 * (bold ? 1.07 : 1) * 1.04;
  }
  /** The lines `text` takes at `pt` in a box `width` inches wide (words wrapped whole; a word wider than the box
   *  takes as many lines as it needs). */
  function wrap(text, pt, width, bold) {
    var words = str(text).split(/\s+/).filter(Boolean);
    if (!words.length) return 1;
    var lines = 1, line = 0, space = estIn(" ", pt, bold);
    for (var i = 0; i < words.length; i++) {
      var w = estIn(words[i], pt, bold);
      if (w > width) {
        // a word too long for the box: on lines of its own
        if (line > 0) lines++;
        lines += Math.ceil(w / width) - 1;
        line = w - (Math.ceil(w / width) - 1) * width;
        continue;
      }
      if (line === 0) line = w;
      else if (line + space + w <= width) line += space + w;
      else { lines++; line = w; }
    }
    return lines;
  }
  function lineIn(pt) { return pt * LH / 72; }

  /* ------------------------------------------------------------------ the books */
  var ART = /^\/[A-Za-z0-9_\-./]+$/;
  /** The page's books, cleaned (the top of the file says what each has). */
  function books(list) {
    var out = [], seen = {};
    (Array.isArray(list) ? list : []).forEach(function (b) {
      if (!isMap(b)) return;
      var id = G.text(b.id, 80).trim();
      var pub = b.pub === "gv" || b.pub === "lv" ? b.pub : "";
      var short = G.text(b.short, 120).replace(/\s+/g, " ").trim();
      if (!id || !pub || !short || has(seen, id)) return;
      seen[id] = 1;
      var art = str(b.art);
      if (!ART.test(art) || art.indexOf("..") >= 0 || art.indexOf("//") >= 0) art = "";
      var aka = [];
      (Array.isArray(b.aka) ? b.aka : []).forEach(function (a) {
        var t = typeof a === "string" ? G.text(a, 120).replace(/\s+/g, " ").trim() : "";
        if (t && aka.length < AKA_MAX) aka.push(t);
      });
      out.push({
        id: id, pub: pub, lang: b.lang === "en" || b.lang === "es" ? b.lang : (pub === "lv" ? "es" : "en"), short: short,
        art: art, group: G.text(b.group, 120).trim() || "id:" + id,
        w: art ? G.int(b.w, 0, 10000, 0) : 0, h: art ? G.int(b.h, 0, 10000, 0) : 0, aka: aka,
      });
    });
    return out;
  }
  /** The books' families (THE FAMILIES, at the top): { group: the family's name }, for books(list)'s books. */
  function families(all) {
    var parent = {}, byKey = {};
    function find(x) {
      while (parent[x] !== x) { parent[x] = parent[parent[x]]; x = parent[x]; }
      return x;
    }
    function join(a, b) {
      a = find(a); b = find(b);
      if (a === b) return;
      if (a < b) parent[b] = a; else parent[a] = b;
    }
    // (the keys are "g" + the group: never a name Object.prototype has)
    all.forEach(function (b) { if (!has(parent, "g" + b.group)) parent["g" + b.group] = "g" + b.group; });
    // the same title: one family (each group joined to the first group of its title)
    all.forEach(function (b) {
      var k = titleKey(b.short);
      if (!k) return;
      if (has(byKey, k)) join(byKey[k], "g" + b.group); else byKey[k] = "g" + b.group;
    });
    // a book one of whose other names is another book's title: one family
    all.forEach(function (b) {
      (b.aka || []).forEach(function (a) {
        var k = titleKey(a);
        if (k && has(byKey, k)) join(byKey[k], "g" + b.group);
      });
    });
    // (an object without a prototype: a group may be named anything, "__proto__" too)
    var out = Object.create(null);
    Object.keys(parent).forEach(function (g) { out[g.slice(1)] = find(g).slice(1); });
    return out;
  }
  function byId(a, b) { return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; }
  /** One book a family, of the chosen stores — the top of the file says which. */
  function pool(list, s) {
    var all = books(list);
    var fam = families(all);
    var pubs = s && s.pubs === "both" ? ["gv", "lv"] : [s && s.pubs === "lv" ? "lv" : "gv"];
    var pref = STORE_OF[s && s.lang === "es" ? "es" : "en"];
    var mine = [];
    all.forEach(function (b, i) { if (pubs.indexOf(b.pub) >= 0) mine.push({ b: b, i: i }); });
    // the sheet language's store first, then the store's own order (the page's list is in store order)
    mine.sort(function (x, y) {
      var px = x.b.pub === pref ? 0 : 1, py = y.b.pub === pref ? 0 : 1;
      return px - py || x.i - y.i;
    });
    function pick(withArt) {
      var seen = {}, out = [];
      mine.forEach(function (x) {
        var b = x.b, f = fam[b.group];
        if (withArt && !b.art) return;
        var k = titleKey(b.short);
        if (!k || has(seen, "f" + f)) return;
        seen["f" + f] = 1;
        out.push({ id: b.id, pub: b.pub, lang: b.lang, short: b.short, art: b.art, group: b.group, w: b.w, h: b.h, key: k,
          family: f });
      });
      return out.sort(byId);
    }
    return { covers: pick(true), titles: pick(false) };
  }
  function available(list, s) { return pool(list, s).covers.length; }

  /* ------------------------------------------------------------------ the settings */
  function normalize(raw, base) {
    var r = isMap(raw) ? raw : {};
    var b = isMap(base) ? base : {};
    var page = b.lang === "es" ? "es" : "en";
    var s = {};
    s.lang = G.oneOf(r.lang, G.LANGS, page);
    s.pubs = G.oneOf(r.pubs, PUBS, STORE_OF[page]);
    s.level = G.oneOf(r.level, LEVELS, DEFAULTS.level);
    s.format = G.oneOf(r.format, FORMATS, DEFAULTS.format);
    s.count = G.int(r.count, MIN_COVERS, COUNT_MAX, DEFAULTS.count);
    s.per = G.int(r.per, 1, 2, DEFAULTS.per);
    s.sheets = G.int(r.sheets, 1, SHEETS_MAX, DEFAULTS.sheets);
    s.same = G.bool(r.same, DEFAULTS.same);
    s.code = G.cleanCode(r.code);
    s.key = G.bool(r.key, DEFAULTS.key);
    s.paper = G.oneOf(r.paper, ["letter", "a4"], DEFAULTS.paper);
    s.orient = G.oneOf(r.orient, G.ORIENTS, DEFAULTS.orient);
    s.title = G.text(r.title, TITLE_MAX);
    s.name = G.bool(r.name, DEFAULTS.name);
    s.ink = G.oneOf(r.ink, ["color", "bw"], DEFAULTS.ink);
    return s;
  }
  function encode(s) {
    var o = {};
    KEYS.forEach(function (k) { if (has(s, k)) o[k] = s[k]; });
    return G.encodeHash(o);
  }
  function fromHash(hash, base) {
    var d = G.decodeHash(hash);
    var known = KEYS.filter(function (k) { return has(d, k); });
    if (!known.length) return null;
    return normalize(d, base);
  }

  /* ------------------------------------------------------------------ the draw */
  function decoyCount(k) { return Math.ceil(k / 2); }
  /** How many decoys a sheet's list has (the top of the file): the same on every sheet of the settings. */
  function decoysOf(P, s) {
    var k = Math.min(s.count, P.covers.length);
    return s.level === "medium" ? Math.max(0, Math.min(decoyCount(k), P.titles.length - k)) : 0;
  }
  /** Sheet (or set) n, 1-based: its covers, its numbered list and the answers (the top of the file). */
  function drawFrom(P, s, n) {
    var part = s.same ? 1 : Math.max(1, Math.floor(G.num(n)) || 1);
    var rand = G.rng(G.subSeed(s.code || "", part));
    var k = Math.min(s.count, P.covers.length);
    var covers = G.sample(P.covers, k, rand);
    var fams = {};
    covers.forEach(function (c) { fams["f" + c.family] = 1; });
    var decoys = [];
    if (s.level === "medium") {
      var cand = P.titles.filter(function (t) { return !has(fams, "f" + t.family); });
      decoys = G.sample(cand, decoyCount(k), rand);
    }
    var entries = [];
    covers.forEach(function (c, i) { entries.push({ book: c, cover: i }); });
    decoys.forEach(function (d) { entries.push({ book: d, cover: -1 }); });
    entries = G.shuffle(entries, rand);
    var answer = [];
    entries.forEach(function (e, j) { if (e.cover >= 0) answer[e.cover] = j + 1; });
    return {
      n: part, covers: covers,
      list: entries.map(function (e, j) { return { num: j + 1, book: e.book, decoy: e.cover < 0 }; }),
      answer: answer,
    };
  }
  function draw(list, s, n) {
    var st = normalize(s, { lang: s && s.lang });
    return drawFrom(pool(list, st), st, n);
  }
  function decoys(list, s) {
    var st = normalize(s, { lang: s && s.lang });
    return decoysOf(pool(list, st), st);
  }

  /* ------------------------------------------------------------------ the layouts */
  /** The best grid of k squares in a box w × h (each square with `below` inches under it): { cols, rows, cell }. */
  function bestGrid(k, w, h, below, gap, max) {
    var best = { cols: 1, rows: k, cell: 0 };
    for (var c = 1; c <= k; c++) {
      var rows = Math.ceil(k / c);
      var cell = Math.min((w - (c - 1) * gap) / c, (h - (rows - 1) * gap) / rows - below, max);
      if (cell <= 0) continue;
      var empty = c * rows - k, bestEmpty = best.cols * best.rows - k;
      if (cell > best.cell + 1e-6 || (Math.abs(cell - best.cell) <= 1e-6 && empty < bestEmpty)) best = { cols: c, rows: rows, cell: cell };
    }
    best.cell = Math.floor(Math.max(0, best.cell) * 1000) / 1000;   // (rounded down: never wider than the page)
    return best;
  }
  /** Entries split into `cols` columns (down, then across) and the tallest column's height at pt in a column
   *  colW wide (a number column first when numbered). */
  function columns(entries, cols, pt, colW, numbered, mb) {
    var per = Math.ceil(entries.length / cols), out = [], tallest = 0, most = 1;
    var numW = numbered ? estIn("88.", pt, true) + 0.06 : 0;
    var under = mb == null ? 0.02 : mb;
    for (var c = 0; c < cols; c++) {
      var col = entries.slice(c * per, (c + 1) * per), h = 0;
      col.forEach(function (e) {
        var lines = wrap(e.title, pt, colW - numW, false);
        most = Math.max(most, lines);
        h += lines * lineIn(pt) + under;
      });
      if (col.length) out.push(col);
      tallest = Math.max(tallest, h);
    }
    return { cols: out, h: tallest, numW: numW, most: most };
  }
  /** The biggest size (and columns) at which `entries` fit a box w × h — above BIG_WRAP points only with every
   *  title on one line: { pt, cols, h, numW, fits }. */
  function fitList(entries, w, h, pts, maxCols, numbered, minColW) {
    var last = null;
    for (var i = 0; i < pts.length; i++) {
      for (var c = 1; c <= maxCols; c++) {
        var colW = (w - (c - 1) * COL_GAP) / c;
        if (c > 1 && colW < minColW) break;
        var L = columns(entries, c, pts[i], colW, numbered, BIG_MB);
        last = { pt: pts[i], cols: L.cols, h: L.h, numW: L.numW, n: c };
        if (L.h <= h && (pts[i] <= BIG_WRAP || L.most === 1)) { last.fits = true; return last; }
      }
    }
    if (last) last.fits = false;
    return last || { pt: pts[pts.length - 1], cols: [], h: 0, numW: 0, n: 1, fits: true };
  }

  /* ------------------------------------------------------------------ the planner */
  function Planner(list, s, words, opts) {
    var o = isMap(opts) ? opts : {};
    var P = pool(list, s);
    var have = P.covers.length;
    var box = G.sheetBox(s.paper, s.orient);
    var W = box.area.w, H = box.area.h;
    var k = Math.min(s.count, have);
    var draws = {};
    function drawOf(n) {
      var key = s.same ? 1 : n;
      if (!has(draws, key)) draws[key] = drawFrom(P, s, key);
      return draws[key];
    }
    var ok = have >= MIN_COVERS;
    var sets = s.sheets, distinct = s.same ? 1 : s.sheets;
    var decoys = ok ? decoysOf(P, s) : 0;
    var nTitles = k + decoys;
    // the words of the level: Medium without a decoy (every book of the stores shown) says what Easy says — never
    // "some titles have no cover" over a list that has none
    var lv = s.level === "medium" && decoys === 0 ? "easy" : s.level;
    var FOOT = FOOT_TOP + 2 * lineIn(FOOT_PT) + 0.03;

    /* ---- the words every page shares */
    function title() { return s.title.replace(/\s+/g, " ").trim() || word(words, "title"); }
    function sub() { return word(words, "sub_" + s.pubs); }
    /** The head's height: the grapes and the title (its lines), the subtitle, the line under them; the
     *  instructions under it when there are any. */
    function headIn(intro) {
      var lines = wrap(title(), HEAD.titlePt, W - HEAD.logo, true);
      var h = HEAD.base + lines * HEAD.titlePt * 1.3 / 72 + HEAD.subPt * 1.3 / 72;
      if (intro) h += HEAD.introTop + wrap(intro, HEAD.introPt, W, false) * HEAD.introPt * 1.35 / 72;
      return h;
    }
    function meta(p) {
      if (p.kind === "key") {
        // (a key names what its game's pages name: "Puzzle 2" for a sheet, "Set 2" for cards — "Set 2 of 3" on them)
        var cards = s.format !== "sheet";
        var a = s.same ? fmt(word(words, cards ? "answers_all_sets" : "answers_all"), { code: s.code })
          : fmt(word(words, cards ? "answers_set" : "answers_for"), { n: p.set, code: s.code });
        return p.of > 1 ? a + " · " + fmt(word(words, "page_of"), { n: p.page, total: p.of }) : a;
      }
      if (s.format === "sheet") return fmt(word(words, "puzzle_of"), { n: p.set, total: sets, code: s.code });
      var m = fmt(word(words, "set_of"), { n: p.set, total: sets, code: s.code });
      return p.of > 1 ? m + " · " + fmt(word(words, "page_of"), { n: p.page, total: p.of }) : m;
    }
    function art(b, n) {
      return { n: n, art: b.art, w: b.w, h: b.h, alt: fmt(word(words, "cover_alt"), { n: n }) };
    }
    function base(p) {
      return {
        kind: p.kind, sub: p.sub, set: p.set, page: p.page, of: p.of, lang: s.lang, ink: s.ink,
        paper: { w: box.page.w, h: box.page.h, m: box.margin, size: box.size, area: { w: W, h: H } },
        foot: { meta: meta(p), books: fmt(word(words, "books"), { site: str(o.site) }), credit: word(words, "credit") },
      };
    }
    /** The biggest size from max down to MIN_PT at which text fits a box w × h (MIN_PT when none does). */
    function fitPt(text, w, h, max, bold) {
      for (var pt = max; pt >= MIN_PT; pt -= 0.5) if (wrap(text, pt, w, bold) * lineIn(pt) <= h) return pt;
      return MIN_PT;
    }

    // ---- memory cards: the grid every page of cards shares (a small head: the title and what the page holds — on one
    // line, or on as many as a long typed title takes: the cards get smaller, never cut off at the bottom —, the
    // instructions under it)
    var memIntro = word(words, lv === "hard" ? "memory_hard" : (lv === "medium" ? "memory_medium" : "memory_intro"));
    var mem = (function () {
      var cols = s.orient === "landscape" ? 4 : 3, rows = s.orient === "landscape" ? 3 : 4;
      var headLines = Math.max(wrap(title() + " · " + word(words, "memory_covers"), MEMORY.headPt, W, true),
        wrap(title() + " · " + word(words, "memory_titles"), MEMORY.headPt, W, true));
      var head = headLines * MEMORY.headPt * 1.2 / 72 + 0.03 + wrap(memIntro, MEMORY.introPt, W, false) * lineIn(MEMORY.introPt) + 0.08 + BODY_TOP;
      var card = Math.min(MEMORY.max, W / cols, (H - head - FOOT - SAFE) / rows);
      return { cols: cols, rows: rows, per: cols * rows, card: r3(card), pad: MEMORY.pad, head: r3(head) };
    })();
    // ---- the memory cards' answer key: small covers with their titles under them
    var mkey = (function () {
      var cols = s.orient === "landscape" ? 7 : 5;
      var thumb = Math.min(KEY.thumbMax, (W - (cols - 1) * KEY.gap) / cols);
      var capH = KEY.capLines * lineIn(KEY.capPt);
      var rowH = thumb + 0.06 + capH + KEY.gap;
      var rows = Math.max(1, Math.floor((H - headIn("") - BODY_TOP - KEY.heading - FOOT - SAFE + KEY.gap) / rowH));
      return { cols: cols, rows: rows, per: cols * rows, thumb: r3(thumb), capH: r3(capH) };
    })();

    // ---- the pages, in order
    var seq = [];
    if (ok) {
      var set, j, n;
      if (s.format === "sheet") {
        for (set = 1; set <= sets; set++) seq.push({ kind: "sheet", sub: "", set: set, page: 1, of: 1 });
        if (s.key) for (set = 1; set <= distinct; set++) seq.push({ kind: "key", sub: "sheet", set: set, page: 1, of: 1 });
      } else if (s.format === "memory") {
        var coverPages = Math.ceil(k / mem.per);
        var titlePages = s.level === "hard" ? 0 : Math.ceil(nTitles / mem.per);
        for (set = 1; set <= sets; set++) {
          n = coverPages + titlePages;
          for (j = 0; j < coverPages; j++) seq.push({ kind: "memory", sub: "covers", set: set, page: j + 1, of: n });
          for (j = 0; j < titlePages; j++) seq.push({ kind: "memory", sub: "titles", set: set, page: coverPages + j + 1, of: n });
        }
        if (s.key) {
          var keyPages = Math.ceil(nTitles / mkey.per);
          for (set = 1; set <= distinct; set++) for (j = 0; j < keyPages; j++) seq.push({ kind: "key", sub: "cards", set: set, page: j + 1, of: keyPages });
        }
      } else {
        var per = s.per === 2 ? 2 : 1;
        var showPages = Math.ceil(k / per), lists = s.level === "hard" ? 0 : 1;
        for (set = 1; set <= sets; set++) {
          n = lists + showPages;
          if (lists) seq.push({ kind: "list", sub: "show", set: set, page: 1, of: n });
          for (j = 0; j < showPages; j++) seq.push({ kind: "show", sub: "", set: set, page: lists + j + 1, of: n });
        }
        if (s.key) for (set = 1; set <= distinct; set++) seq.push({ kind: "key", sub: "show", set: set, page: 1, of: 1 });
      }
    }

    /* ---- the sheet (and its key: the same sheet, the numbers in the boxes or the titles on the lines) */
    function sheetPage(p, key) {
      var d = drawOf(p.set);
      var m = base(p);
      var intro = word(words, "intro_" + lv);
      var nameH = s.name && !key ? NAME_H : 0;
      var room = H - headIn(intro) - nameH - BODY_TOP - FOOT - SAFE;
      m.head = { title: title(), sub: sub(), intro: intro };
      m.name = nameH > 0;
      m.nameWord = word(words, "name");
      m.key = !!key;
      m.keyWord = key ? word(words, "answer_key") : "";
      var hard = s.level === "hard";
      m.list = null;
      if (!hard) {
        var entries = d.list.map(function (e) { return { num: e.num, title: e.book.short, lang: e.book.lang }; });
        // the list as big as it can be while the covers stay CELL_GOOD or bigger — or, when no size of the list
        // leaves them that big (many covers, many titles), within a tenth of the biggest covers any size gives (a
        // list a little bigger beats covers a little bigger; its words at 7 pt at the least). At each size, the
        // columns that give the biggest covers.
        var sizes = [], biggest = 0;
        for (var i = 0; i < LIST_PTS.length; i++) {
          var here = null;
          for (var c = 1; c <= 4; c++) {
            var colW = (W - (c - 1) * COL_GAP) / c;
            if (c > 1 && colW < 1.7) break;
            var L = columns(entries, c, LIST_PTS[i], colW, true);
            var g = bestGrid(k, W, room - LIST_GAP - LIST_H - L.h, 0, GAP, CELL_MAX);
            if (!here || g.cell > here.grid.cell + 1e-6) here = { pt: LIST_PTS[i], n: c, cols: L.cols, h: L.h, numW: L.numW, grid: g };
          }
          sizes.push(here);
          biggest = Math.max(biggest, here.grid.cell);
        }
        var enough = Math.min(CELL_GOOD, 0.9 * biggest), best = sizes[sizes.length - 1];
        for (i = 0; i < sizes.length; i++) if (sizes[i].grid.cell >= enough - 1e-6) { best = sizes[i]; break; }
        m.list = { pt: best.pt, colsN: best.n, cols: best.cols, numW: r3(best.numW), h: r3(best.h), heading: word(words, "list_h") };
        m.grid = best.grid;
        m.grid.lines = 0;
        m.grid.below = 0;
      } else {
        // Hard: a line under each cover to write its title on — two while the covers are small
        var one = bestGrid(k, W, room, WRITE_LINE + 0.06, GAP, CELL_MAX);
        var lines = one.cell >= 1.7 ? 1 : 2;
        m.grid = lines === 1 ? one : bestGrid(k, W, room, 2 * WRITE_LINE + 0.06, GAP, CELL_MAX);
        m.grid.lines = lines;
        m.grid.below = r3(lines * WRITE_LINE + 0.06);
      }
      m.grid.gap = GAP;
      m.grid.box = r3(Math.max(0.26, Math.min(0.42, m.grid.cell * 0.24)));
      m.covers = d.covers.map(function (b, i) {
        var c = art(b, i + 1);
        if (key && hard) {
          c.title = b.short;
          c.lang = b.lang;
          c.pt = fitPt(b.short, m.grid.cell, m.grid.below - 0.04, 10, true);
        } else if (key) {
          c.answer = d.answer[i];
        }
        return c;
      });
      return m;
    }

    /* ---- memory cards */
    function memoryPage(p) {
      var d = drawOf(p.set);
      var m = base(p);
      m.head = { title: title(), sub: word(words, p.sub === "covers" ? "memory_covers" : "memory_titles"), intro: memIntro };
      m.grid = { cols: mem.cols, rows: mem.rows, card: mem.card, pad: mem.pad, head: mem.head };
      var inner = mem.card - 2 * mem.pad;
      var cards = [];
      if (p.sub === "covers") {
        var start = (p.page - 1) * mem.per;
        d.covers.slice(start, start + mem.per).forEach(function (b, i) {
          var c = art(b, start + i + 1);
          c.type = "cover";
          c.side = r3(s.level === "hard" ? inner - MEMORY.write : inner);
          c.write = s.level === "hard";
          cards.push(c);
        });
      } else {
        // (the title cards come after the cover pages)
        var ts = (p.page - 1 - Math.ceil(d.covers.length / mem.per)) * mem.per;
        d.list.slice(ts, ts + mem.per).forEach(function (e) {
          cards.push({ type: "title", title: e.book.short, lang: e.book.lang,
            pt: fitPt(e.book.short, inner - 0.08, inner - 0.36, MEMORY.titleMax, true) });
        });
      }
      m.cards = cards;
      m.grid.used = Math.ceil(cards.length / mem.cols);
      return m;
    }

    /* ---- show cards: one or two big covers a page, numbered */
    function showPage(p) {
      var d = drawOf(p.set);
      var m = base(p);
      var per = s.per === 2 ? 2 : 1;
      var lists = s.level === "hard" ? 0 : 1;
      var start = (p.page - 1 - lists) * per;
      var side = s.orient === "landscape" && per === 2;
      var headH = per === 1 ? SHOW.head1 : SHOW.head2;
      var avail = H - BODY_TOP - FOOT - SAFE;
      var cover;
      if (per === 1) cover = Math.min(SHOW.max, W, avail - headH);
      else if (side) cover = Math.min(SHOW.max, (W - SHOW.gap) / 2, avail - headH);
      else cover = Math.min(SHOW.max, W, (avail - SHOW.gap) / 2 - headH);
      m.per = per;
      m.side = side;
      m.q = word(words, "show_q");
      m.cover = r3(cover);
      m.headH = headH;
      m.cards = d.covers.slice(start, start + per).map(function (b, i) { return art(b, start + i + 1); });
      return m;
    }
    /** A page's list in big print: the biggest size (and columns) that fits under the head and a heading. */
    function bigList(heading, intro, entries, numbered) {
      var avail = H - headIn(intro) - BODY_TOP - KEY.heading - FOOT - SAFE;
      var L = fitList(entries, W, avail, BIG_PTS, 3, numbered, 2.2);
      return { heading: heading, pt: L.pt, colsN: L.n, cols: L.cols, numW: r3(L.numW) };
    }
    /** The show cards' titles to choose from (Easy, Medium): alphabetical. */
    function listPage(p) {
      var d = drawOf(p.set);
      var m = base(p);
      var intro = word(words, lv === "medium" ? "show_list_medium" : "show_list_intro");
      var entries = d.list.map(function (e) { return { title: e.book.short, lang: e.book.lang, key: sortKey(e.book.short) }; })
        .sort(function (a, b) { return a.key < b.key ? -1 : a.key > b.key ? 1 : 0; })
        .map(function (e) { return { title: e.title, lang: e.lang }; });
      m.head = { title: title(), sub: sub(), intro: intro };
      m.list = bigList(word(words, "show_list_h"), intro, entries, false);
      return m;
    }
    function showKey(p) {
      var d = drawOf(p.set);
      var m = base(p);
      m.head = { title: title(), sub: sub(), intro: "" };
      var entries = d.covers.map(function (b, i) { return { num: i + 1, title: b.short, lang: b.lang }; });
      m.list = bigList(word(words, "answer_key"), "", entries, true);
      return m;
    }
    /** The memory cards' key: each cover small with its title, then the decoys' titles ("no cover"). */
    function cardsKey(p) {
      var d = drawOf(p.set);
      var m = base(p);
      m.head = { title: title(), sub: sub(), intro: "" };
      m.heading = word(words, "answer_key");
      var items = d.covers.map(function (b, i) { var c = art(b, i + 1); c.title = b.short; c.lang = b.lang; return c; });
      d.list.forEach(function (e) { if (e.decoy) items.push({ n: 0, art: "", w: 0, h: 0, alt: "", title: e.book.short, lang: e.book.lang, decoy: true }); });
      var start = (p.page - 1) * mkey.per;
      m.thumbs = items.slice(start, start + mkey.per);
      m.grid = { cols: mkey.cols, thumb: mkey.thumb, capH: mkey.capH, gap: KEY.gap, pt: KEY.capPt };
      m.noCover = word(words, "no_cover");
      return m;
    }

    function pageAt(i) {
      var p = seq[i];
      if (!p) return null;
      if (p.kind === "sheet") return sheetPage(p, false);
      if (p.kind === "memory") return memoryPage(p);
      if (p.kind === "show") return showPage(p);
      if (p.kind === "list") return listPage(p);
      if (p.sub === "sheet") return sheetPage(p, true);
      if (p.sub === "cards") return cardsKey(p);
      return showKey(p);
    }
    return {
      info: {
        ok: ok, error: have === 0 ? "none" : (ok ? "" : "short"), have: have, need: MIN_COVERS, k: ok ? k : 0, decoys: decoys,
        sets: sets, distinct: distinct, total: seq.length,
        perPage: s.format === "memory" ? mem.per : (s.format === "show" ? (s.per === 2 ? 2 : 1) : 1),
        pages: seq.map(function (p) { return { kind: p.kind, sub: p.sub, set: p.set, page: p.page, of: p.of }; }),
      },
      page: pageAt,
    };
  }

  function plan(list, s, words, opts) { return Planner(list, s, words, opts).info; }
  function page(list, s, words, i, opts) { return Planner(list, s, words, opts).page(Math.floor(G.num(i)) || 0); }
  function pages(list, s, words, opts) {
    var p = Planner(list, s, words, opts), out = [];
    for (var i = 0; i < p.info.total; i++) out.push(p.page(i));
    return out;
  }

  root.GVTitles = {
    VERSION: VERSION, LEVELS: LEVELS.slice(), FORMATS: FORMATS.slice(), PUBS: PUBS.slice(), PRESETS: PRESETS.slice(),
    MIN_COVERS: MIN_COVERS, COUNT_MAX: COUNT_MAX, SHEETS_MAX: SHEETS_MAX, TITLE_MAX: TITLE_MAX, MIN_PT: MIN_PT,
    DEFAULTS: JSON.parse(JSON.stringify(DEFAULTS)), KEYS: KEYS.slice(),
    // the books
    books: books, families: families, pool: pool, available: available, titleKey: titleKey,
    // the settings and the link
    normalize: normalize, encode: encode, fromHash: fromHash,
    // the draw and the pages
    draw: draw, decoyCount: decoyCount, decoys: decoys, plan: plan, page: page, pages: pages,
    // estimates
    estIn: estIn, wrap: wrap,
  };
})(typeof window !== "undefined" ? window : globalThis);
