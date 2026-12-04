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
     intro    typed instructions (GVGames.introText: "" = the game's own line for the format and the level) — TWO
              lines at most on the sheet, however many are typed (GVGamesUI.twoLines; every layout here counts two at
              most): under a sheet's title, in the memory cards' head, over the show cards' titles to choose from —
              at Hard, which has no such page, over each show card
     info     true | false                    Meetings & contact, the strip of every game's sheets (GVGames.infoBox)
     infoAlways true | false                  (round 44; never in a link: GVGames.infoAlways — the page's base says
                                              it) the owner requires the strip on EVERY page: info stays on, the
                                              answer keys have it too, and the memory cards give way for it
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
   set, page, of, how (the page prints the instructions) }], intro (the game's own instructions for these settings), bare
   (Meetings & contact is on, and some pages of memory cards are too full for it: the builder says so — never while
   s.infoAlways) } and
   page(books, s, words, i, opts) / pages(books, s, words, opts) / maker(books, s, words, opts) → { info (plan's),
   page(i) } → the page models the builder (and the build's sample) draw, everything measured in INCHES on the paper of
   sheetBox(s.paper, s.orient) and every word in points, never under MIN_PT (7) — the layout made to fit by estimated
   text widths (estIn: a little wider than the site's fonts, so the sheet fits; the builder measures again and only ever
   shrinks):
     sheet    the puzzle: head (title, subtitle, instructions), the name line, the grid { cols, rows, cell, gap, box
              (the number box), below / lines (Hard: the room and lines to write in) } of covers [{ n, art, w, h, alt
              "Cover n" — never the title: the alt text must not give the answer away }], the list { cols: [[{ num,
              title, lang }]], pt } (Easy, Medium), layout ("under": the list under the covers; "row": the same, the strip
              at the list's right; "side", landscape only: the list beside the covers — whichever gives the bigger covers;
              side: the width of the strip's place at the list's right, of the column beside the covers), the footer (meta
              "Puzzle n of N · Code X", where all these books are on our site, its © line, the covers' credit)
     key      the answers: sub "sheet" (the sheet with each box's number or each line's title — the covers in the very
              rows and columns of its sheet, as big as they can be without the sheet's name line and strip — with s.infoAlways
              the strip stays, where the sheet has it), "show"
              (the cards' numbers and titles) or "cards" (the memory cards: each cover small with its title, the
              decoys after — grid { cols, col (a column's width: its titles'), thumb (a cover's: col, or a little less
              where the strip would cost a page), capH, gap, pt }); its footer names what the game's pages name
              ("Answers · Puzzle n" for sheets, "Answers · Set n" for cards)
     memory   one page of cut-apart cards: sub "covers" (the art; Hard: a line under it) or "titles" (each title
              centred, its size fitted), grid { cols, rows, card, pad, head — the head's height: the title and what
              the page holds on as many lines as they take } and the dashed cut lines
     show     one or two big covers, numbered, "Which book is this?" — over each cover (layout "under") or at its right
              ("side"), whichever gives the bigger covers
     list     the titles to choose from for the show cards (Easy, Medium), alphabetical, in big print
   opts: { copy — the © line of the footer ("© 2026 grapevine.neta65.org": GVGames.copyright), site — our site's address
   ("grapevine.neta65.org") for its line about the books ("All these books: …/shop/": none without it) }. words: the sheet's words
   in its language (titles.sheet.* and games.sheet.* without their prefixes; a word missing is "").

   MEETINGS & CONTACT — page.strip: { box (GVGames.infoBox: its fixed size), at: "foot" (across the page, over the small
   print) or "side" (a column at the right) } or null (settings.info off; every answer key — but while the owner requires
   the strip on every printed page, s.infoAlways, every page has one, keys too: a sheet's key where its sheet has it, the
   cards' and the show cards' keys "foot" — the cards' key's small covers a little smaller where it would cost a page).
   Its room is taken off the page here, so that it costs the covers as little as it can:
     sheet    "foot", or "side" at the right of the list under the covers (layout "row") when that leaves them more than
              STRIP.slack bigger — in landscape, with the list beside the covers (layout "side"), "foot" under them both where
              that leaves the covers as big, else "side", under the list; Hard in landscape
              beside the covers when that makes them bigger —, in its compact size where its own leaves the covers under
              CELL_GOOD and the compact one leaves them bigger
     memory   outside the cut lines, the cards as big as they can be: a column at the right where it costs them nothing
              (A4 landscape); else "foot" on the pages that have an empty row of cards for it (a page full of cards then
              has none — with s.infoAlways only when EVERY page of the set has that row); when no page of a set has
              one, a column at the right that makes them no more than STRIP.slack smaller (Letter landscape: 2.09 in
              instead of 2.21), else "foot" on every page with all the cards a little smaller (on paper held upright:
              2.08 in instead of 2.28 on Letter, 2.25 instead of 2.46 on A4)
     show     "foot"; or, where the covers are bigger with their numbers and questions in a column at their right
              (layout "side": one landscape card, two on a page held upright), at that column's foot
     list     "foot"

   ESTIMATES — estIn(text, pt, bold) the width in inches of a line of text; wrap(text, pt, width, bold) its lines. */
(function (root) {
  "use strict";

  var G = root.GVGames;
  var VERSION = "1.1.0";
  var LEVELS = ["easy", "medium", "hard"];
  var FORMATS = ["sheet", "memory", "show"];
  var PUBS = ["gv", "lv", "both"];
  var PRESETS = [6, 9, 12, 16, 20, 24];
  var MIN_COVERS = 6, COUNT_MAX = 60, SHEETS_MAX = 100, TITLE_MAX = 60;
  var AKA_MAX = 4;          // a book's other names kept (its subtitle, its title in the other language)
  var MIN_PT = 7;
  var DEFAULTS = {
    pubs: "gv", lang: "en", level: "easy", format: "sheet", count: 12, per: 1, sheets: 1, same: false, code: "",
    key: true, paper: "letter", orient: "portrait", title: "", intro: "", info: true, infoAlways: false, name: true, ink: "color",
  };
  var KEYS = ["pubs", "lang", "level", "format", "count", "per", "sheets", "same", "code", "key", "paper", "orient", "title",
    "intro", "info", "name", "ink"];
  // (the store of a language: a Spanish sheet shows La Viña's book of a group first)
  var STORE_OF = { en: "gv", es: "lv" };

  // ---- the paper (inches; points / 72) — the sizes areas/games.css and areas/missing-titles.css draw with
  var LH = 1.25;            // the line height the estimates count (the stylesheet's is 1.2)
  var SAFE = 0.06;          // inches kept free on every page: a rounding never pushes a page onto two
  var HEAD = { logo: 0.56, titlePt: 20, subPt: 10, base: 0.14, introPt: 10.5, introTop: 0.08 };
  var NAME_H = 0.34, BODY_TOP = 0.12, FOOT_PT = 7.5, FOOT_TOP = 0.15;
  var GAP = 0.14;           // between the covers of a sheet
  var LIST_GAP = 0.16, LIST_H = 0.22, LIST_PTS = [11, 10.5, 10, 9.5, 9, 8.5, 8, 7.5, 7], LIST_GOOD = 9, COL_GAP = 0.22;
  // a column at the covers' right: the list beside them (tenths of an inch: from – to by step; landscape only), the gap
  // before it (the strip at the list's right, under the covers: the same widths and gap)
  var SIDE = { from: 22, to: 50, step: 2, gap: 0.25 };
  // the Meetings & contact strip in a column: the room over it (or between it and the memory cards), its least width
  // (the meeting place always said from 2.2 in: GVGames.infoBox) — beside memory cards, with little to spare: narrow, the
  // least that still says it in both languages —, how much smaller it may make the cards or the covers before another
  // place is looked for, how much smaller for a wider strip (more of its words) at the list's right, and the widest one
  // there (all its words in both languages: the rest is the list's)
  var STRIP = { gap: 0.14, col: 2.2, narrow: 1.7, wide: 3.4, slack: 0.06, near: 0.02, right: 4.4 };
  var CELL_MAX = 2.6, CELL_GOOD = 1.3;
  var WRITE_LINE = 0.3;     // a line to write a title on (Hard)
  var MEMORY = { pad: 0.14, headPt: 12, introPt: 8, max: 2.6, write: 0.56, titleMax: 18 };
  var SHOW = { head1: 0.85, head2: 0.5, max: 6.5, gap: 0.3 };
  // (thumbMin: the memory cards' key's covers when the strip would cost them a row — final review of round 44)
  var KEY = { heading: 0.4, thumbMax: 1.3, thumbMin: 1, gap: 0.14, capPt: 7.5, capLines: 3 };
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
  /** The lines a sheet's instructions take: two at most, whatever is typed (GVGamesUI.twoLines prints them so). */
  function introRows(intro, pt, width) {
    var n = 0;
    str(intro).split("\n").forEach(function (row) { n += wrap(row, pt, width, false); });
    return Math.min(2, n);
  }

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
    // (a link's value with a "," as it is comes decoded as a list)
    s.intro = G.introText(Array.isArray(r.intro) ? r.intro.join(",") : r.intro);
    s.info = G.bool(r.info, DEFAULTS.info);
    // (the owner's rule, from the page — never from a link: GVGames.infoAlways)
    s.infoAlways = G.infoAlways(r, base);
    if (s.infoAlways) s.info = true;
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
    // (only the link's own keys: never infoAlways, the page's own — GVGames.infoAlways)
    var raw = {};
    known.forEach(function (k) { raw[k] = d[k]; });
    return normalize(raw, base);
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
    var typed = G.introLines(s.intro);
    function title() { return s.title.replace(/\s+/g, " ").trim() || word(words, "title"); }
    function sub() { return word(words, "sub_" + s.pubs); }
    /** The head's height: the grapes and the title (its lines), the subtitle, the line under them; the
     *  instructions under it when there are any. */
    function headIn(intro) {
      var lines = wrap(title(), HEAD.titlePt, W - HEAD.logo, true);
      var h = HEAD.base + lines * HEAD.titlePt * 1.3 / 72 + HEAD.subPt * 1.3 / 72;
      if (intro) h += HEAD.introTop + introRows(intro, HEAD.introPt, W) * HEAD.introPt * 1.35 / 72;
      return h;
    }
    /** The game's own instructions for this format and level ("": a page of show cards without its list has none). */
    function ownIntro() {
      if (s.format === "memory") return word(words, lv === "hard" ? "memory_hard" : (lv === "medium" ? "memory_medium" : "memory_intro"));
      if (s.format === "sheet") return word(words, "intro_" + lv);
      return lv === "hard" ? "" : word(words, lv === "medium" ? "show_list_medium" : "show_list_intro");
    }
    var intro = typed || ownIntro();
    /** The Meetings & contact strip's box for a place w inches wide — null when it is off (or there is no room). */
    function infoBox(w, compact) { return s.info ? G.infoBox(w, { compact: !!compact, lang: s.lang }) : null; }
    function strip(box, at) { return box ? { box: box, at: at } : null; }
    function roomOf(box) { return box ? box.room : 0; }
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
        foot: { meta: meta(p), copy: str(o.copy), books: o.site ? fmt(word(words, "books"), { site: str(o.site) }) : "", credit: word(words, "credit") }, strip: null,
      };
    }
    /** The biggest size from max down to MIN_PT at which text fits a box w × h (MIN_PT when none does). */
    function fitPt(text, w, h, max, bold) {
      for (var pt = max; pt >= MIN_PT; pt -= 0.5) if (wrap(text, pt, w, bold) * lineIn(pt) <= h) return pt;
      return MIN_PT;
    }

    // ---- memory cards: the grid every page of cards shares (a small head: the title and what the page holds — on one
    // line, or on as many as a long typed title takes: the cards get smaller, never cut off at the bottom —, the
    // instructions under it), and where the Meetings & contact strip goes, outside the cut lines (the top of the file):
    // at "side" (every page), "free" (the pages with an empty row of cards: the cards as they are) or "foot" (every page,
    // the cards smaller)
    var coverPages = 0, titlePages = 0;
    var mem = (function () {
      var cols = s.orient === "landscape" ? 4 : 3, rows = s.orient === "landscape" ? 3 : 4, per = cols * rows;
      coverPages = Math.ceil(k / per);
      titlePages = s.level === "hard" ? 0 : Math.ceil(nTitles / per);
      var headLines = Math.max(wrap(title() + " · " + word(words, "memory_covers"), MEMORY.headPt, W, true),
        wrap(title() + " · " + word(words, "memory_titles"), MEMORY.headPt, W, true));
      var head = headLines * MEMORY.headPt * 1.2 / 72 + 0.03 + introRows(intro, MEMORY.introPt, W) * lineIn(MEMORY.introPt) + 0.08 + BODY_TOP;
      var room = H - head - FOOT - SAFE;
      var cardIn = function (w, h) { return Math.min(MEMORY.max, w / cols, h / rows); };
      var card = cardIn(W, room), at = "", side = null;
      if (s.info) {
        var last = [k % per, titlePages ? nTitles % per : 0];      // (a set's last page of covers, of titles; 0: full)
        var roomy = function (n) { return n > 0 && (rows - Math.ceil(n / cols)) * card >= roomOf(infoBox(W, true)); };
        var free = last.some(roomy);
        // (while the owner requires the strip on EVERY page: "free" only when every page of a set has that empty row —
        // one page of covers, at most one of titles —, else the cards give way for it as when no page has one)
        if (s.infoAlways) free = coverPages === 1 && titlePages <= 1 && roomy(last[0]) && (!titlePages || roomy(last[1]));
        [STRIP.col, STRIP.narrow].forEach(function (w) {
          var c = cardIn(W - w - STRIP.gap, room);
          if (at || c < card * (1 - (free ? 0 : STRIP.slack)) - 1e-6) return;
          side = infoBox(Math.min(STRIP.wide, Math.floor((W - STRIP.gap - cols * c) * 100 + 1e-6) / 100));
          if (side && side.h <= room) { at = "side"; card = c; }
        });
        if (!at && free) at = "free";
        if (!at) { at = "foot"; card = cardIn(W, room - roomOf(infoBox(W, true))); }
      }
      return { cols: cols, rows: rows, per: per, card: r3(Math.floor(card * 1000) / 1000), pad: MEMORY.pad, head: r3(head), room: room, at: at, side: side };
    })();
    /** The rows of cards on page p (seq's) of a set of memory cards. */
    function memRows(p) {
      var left = p.sub === "covers" ? k - (p.page - 1) * mem.per : nTitles - (p.page - 1 - coverPages) * mem.per;
      return Math.ceil(Math.min(mem.per, left) / mem.cols);
    }
    /** The strip of a page of memory cards with `used` rows of them. */
    function memStrip(used) {
      if (mem.at === "side") return strip(mem.side, "side");
      if (mem.at === "foot") return strip(infoBox(W, true), "foot");
      if (mem.at !== "free") return null;
      var left = mem.room - used * mem.card, box = infoBox(W);
      if (roomOf(box) > left) box = infoBox(W, true);
      return roomOf(box) > left ? null : strip(box, "foot");
    }
    // ---- the memory cards' answer key: small covers with their titles under them, in columns `col` wide (and, while the
    // owner requires it on every page, the strip across the page under them). Where the strip would cost the key a page
    // (landscape: 2 rows of 7 a page instead of 3 — final review of round 44), its covers are a little smaller instead,
    // just enough for the rows its pages need (Letter 1.13 in, A4 1.05 in instead of 1.3 for 3 rows; never under
    // KEY.thumbMin), their titles as wide as before
    var mkey = (function () {
      var cols = s.orient === "landscape" ? 7 : 5;
      var col = Math.min(KEY.thumbMax, (W - (cols - 1) * KEY.gap) / cols);
      var capH = KEY.capLines * lineIn(KEY.capPt);
      var box = s.infoAlways ? infoBox(W) : null;
      var room = H - headIn("") - BODY_TOP - KEY.heading - FOOT - SAFE + KEY.gap;
      var rowsOf = function (thumb, h) { return Math.max(1, Math.floor(h / (thumb + 0.06 + capH + KEY.gap))); };
      var want = rowsOf(col, room), rows = rowsOf(col, room - roomOf(box)), thumb = col;
      // (the rows a page needs to print the key on as many pages as without the strip)
      var need = Math.min(want, Math.ceil(nTitles / (cols * Math.max(1, Math.ceil(nTitles / (cols * want))))));
      if (rows < need) {
        var t = Math.floor(((room - roomOf(box)) / need - 0.06 - capH - KEY.gap) * 1000) / 1000;
        if (t >= KEY.thumbMin) { thumb = t; rows = need; }
      }
      return { cols: cols, rows: rows, per: cols * rows, col: r3(col), thumb: r3(thumb), capH: r3(capH), strip: strip(box, "foot") };
    })();

    // ---- the pages, in order
    var seq = [];
    if (ok) {
      var set, j, n;
      if (s.format === "sheet") {
        for (set = 1; set <= sets; set++) seq.push({ kind: "sheet", sub: "", set: set, page: 1, of: 1 });
        if (s.key) for (set = 1; set <= distinct; set++) seq.push({ kind: "key", sub: "sheet", set: set, page: 1, of: 1 });
      } else if (s.format === "memory") {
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
    function sheetRoom(name) { return H - headIn(intro) - (name ? NAME_H : 0) - BODY_TOP - FOOT - SAFE; }
    /** Easy, Medium: the list, the covers and the strip on the sheet, the strip in its size or its compact one. The list
     *  as big as it can be while the covers stay CELL_GOOD or bigger — or, when no size of the list leaves them that big
     *  (many covers, many titles), within a tenth of the biggest covers any size gives (a list a little bigger beats
     *  covers a little bigger; its words at 7 pt at the least) — within a fifth, for a list of LIST_GOOD points instead
     *  of one smaller. At each size, the place and the columns that give the biggest covers: under them (1–4 columns), in
     *  landscape beside them too (the narrowest column the list fits in — the strip across the page, or under the list —,
     *  then as wide as the covers leave it) — or under them with the strip at the list's right (listRow), when that leaves them more than
     *  STRIP.slack bigger. */
    function listLayout(entries, compact) {
      var room = sheetRoom(s.name), full = infoBox(W, compact), sizes = [], biggest = 0;
      LIST_PTS.forEach(function (pt) {
        var here = null;
        var take = function (x) { if (!here || x.grid.cell > here.grid.cell + 1e-6) here = x; };
        for (var c = 1; c <= 4; c++) {
          var colW = (W - (c - 1) * COL_GAP) / c;
          if (c > 1 && colW < 1.7) break;
          var L = columns(entries, c, pt, colW, true);
          take({ layout: "under", pt: pt, n: c, cols: L.cols, h: L.h, numW: L.numW, side: 0, strip: strip(full, "foot"),
            grid: bestGrid(k, W, room - roomOf(full) - LIST_GAP - LIST_H - L.h, 0, GAP, CELL_MAX) });
        }
        var beside = function (M, c, pt, cw, strip, h) {
          take({ layout: "side", pt: pt, n: c, cols: M.cols, h: M.h, numW: M.numW, side: cw, strip: strip,
            grid: bestGrid(k, W - cw - SIDE.gap, h, 0, GAP, CELL_MAX) });
        };
        for (c = 1; c <= 2 && s.orient === "landscape"; c++) {
          var foot = false;
          for (var t = SIDE.from; t <= SIDE.to; t += SIDE.step) {
            var cw = t / 10, one = (cw - (c - 1) * COL_GAP) / c, box = infoBox(cw, compact);
            var left = room - LIST_H - (box ? box.h + STRIP.gap : 0), low = room - roomOf(full) - LIST_H;
            if ((c > 1 && one < 1.7) || Math.ceil(entries.length / c) * lineIn(pt) > Math.max(left, low)) continue;
            var M = columns(entries, c, pt, one, true);
            // (the strip across the page under them both, where that leaves the covers as big — they are as wide as they
            // can be, with room under them —; else under the list)
            if (full && !foot && M.h <= low) { foot = true; beside(M, c, pt, cw, strip(full, "foot"), room - roomOf(full)); }
            if (M.h > left) continue;
            beside(M, c, pt, cw, strip(box, "side"), room);
            break;
          }
        }
        here = (full && listRow(entries, pt, compact, room, here.grid.cell / (1 - STRIP.slack))) || here;
        sizes.push(here);
        biggest = Math.max(biggest, here.grid.cell);
      });
      var enough = function (x, share) { return x.grid.cell >= Math.min(CELL_GOOD, share * biggest) - 1e-6; };
      var pick = sizes.filter(function (x) { return enough(x, 0.9); })[0], good = null;
      if (pick.pt < LIST_GOOD) {
        sizes.forEach(function (x) { if (x.pt >= LIST_GOOD && enough(x, 0.8) && (!good || x.grid.cell > good.grid.cell + 1e-6)) good = x; });
        pick = good || pick;
      }
      var wide = pick.layout === "side" ? besideWidth(pick.grid, SIDE.to / 10) : 0;
      if (wide > pick.side) {
        var N = columns(entries, pick.n, pick.pt, (wide - (pick.n - 1) * COL_GAP) / pick.n, true);
        pick.cols = N.cols;
        pick.h = N.h;
        pick.side = wide;
        if (pick.strip && pick.strip.at === "side") pick.strip = strip(infoBox(wide, compact), "side");
      }
      return pick;
    }
    /** The list in 1–3 columns under the covers with the strip at its right — when that leaves the covers more than `least`
     *  inches big (else null): of the strip's widths (those of SIDE, up to STRIP.right) the widest that leaves them as
     *  big as any does, but for STRIP.near. */
    function listRow(entries, pt, compact, room, least) {
      var found = [], most = least, x = null;
      var gridOver = function (h, box) { return bestGrid(k, W, room - LIST_GAP - Math.max(LIST_H + h, box.h), 0, GAP, CELL_MAX); };
      for (var t = SIDE.from; t / 10 <= Math.min(STRIP.right, W / 2); t += SIDE.step) {
        var box = infoBox(t / 10, compact), here = null;
        for (var c = 1; c <= 3; c++) {
          var colW = (W - t / 10 - SIDE.gap - (c - 1) * COL_GAP) / c;
          // (not measured at all when even a list without a title on two lines leaves them smaller)
          if (colW < 1.7) break;
          if (gridOver(Math.ceil(entries.length / c) * lineIn(pt), box).cell <= most * (1 - STRIP.near)) continue;
          var L = columns(entries, c, pt, colW, true), g = gridOver(L.h, box);
          if (g.cell > least && (!here || g.cell > here.grid.cell + 1e-6)) {
            here = { layout: "row", pt: pt, n: c, cols: L.cols, h: L.h, numW: L.numW, side: t / 10, strip: strip(box, "side"), grid: g };
          }
        }
        if (here) { found.push(here); most = Math.max(most, here.grid.cell); }
      }
      found.forEach(function (f) { if (f.grid.cell >= most * (1 - STRIP.near)) x = f; });
      return x;
    }
    /** The width a column beside this grid of covers can have: all that is left (at most max inches). */
    function besideWidth(g, max) {
      return Math.min(max, Math.floor((W - SIDE.gap - g.cols * g.cell - (g.cols - 1) * GAP) * 100 + 1e-6) / 100);
    }
    /** Hard: a line under each cover to write its title on — two while the covers are small. */
    function lineGrid(w, h) {
      var one = bestGrid(k, w, h, WRITE_LINE + 0.06, GAP, CELL_MAX), lines = one.cell >= 1.7 ? 1 : 2;
      var g = lines === 1 ? one : bestGrid(k, w, h, 2 * WRITE_LINE + 0.06, GAP, CELL_MAX);
      g.lines = lines;
      return g;
    }
    function hardLayout(compact) {
      var room = sheetRoom(s.name), full = infoBox(W, compact), side = s.orient === "landscape" ? infoBox(STRIP.col) : null;
      var under = { layout: "under", side: 0, strip: strip(full, "foot"), grid: lineGrid(W, room - roomOf(full)) };
      if (!side) return under;
      var beside = { layout: "side", side: side.w, strip: strip(side, "side"), grid: lineGrid(W - side.w - SIDE.gap, room) };
      if (beside.grid.cell * (1 - STRIP.slack) <= under.grid.cell) return under;
      beside.side = Math.max(beside.side, besideWidth(beside.grid, STRIP.wide));
      beside.strip = strip(infoBox(beside.side), "side");
      return beside;
    }
    /** Sheet n's layout (its key has the very same rows, columns and list): the strip in its own size, or compact when
     *  that leaves the covers bigger while they are under CELL_GOOD. */
    var layouts = {};
    function sheetLayout(n) {
      var key = s.same ? 1 : n;
      if (has(layouts, key)) return layouts[key];
      var entries = drawOf(n).list.map(function (e) { return { num: e.num, title: e.book.short, lang: e.book.lang }; });
      var make = function (compact) { return s.level === "hard" ? hardLayout(compact) : listLayout(entries, compact); };
      var x = make(false);
      if (s.info && x.grid.cell < CELL_GOOD) {
        var y = make(true);
        if (y.grid.cell > x.grid.cell + 1e-6) x = y;
      }
      layouts[key] = x;
      return x;
    }
    function sheetPage(p, key) {
      var d = drawOf(p.set), x = sheetLayout(p.set), hard = s.level === "hard";
      var m = base(p);
      m.head = { title: title(), sub: sub(), intro: intro };
      m.name = s.name && !key;
      m.nameWord = word(words, "name");
      m.key = !!key;
      m.keyWord = key ? word(words, "answer_key") : "";
      m.layout = x.layout;
      m.side = r3(x.side);
      // (an answer key keeps the sheet's strip, in its place, while the owner requires it on every page; else none)
      m.strip = key && !s.infoAlways ? null : x.strip;
      m.list = hard ? null
        : { pt: x.pt, colsN: x.n, cols: x.cols, numW: r3(x.numW), h: r3(x.h), heading: word(words, "list_h") };
      var below = hard ? x.grid.lines * WRITE_LINE + 0.06 : 0, cell = x.grid.cell;
      if (key) {
        // (the sheet's rows and columns; without its name line — and without its strip, unless the owner requires it on
        // every page: then where the sheet has it — there is room for bigger covers)
        var st = m.strip, listH = 0;
        if (m.list && x.layout !== "side") listH = LIST_GAP + (st && st.at === "side" ? Math.max(LIST_H + x.h, st.box.h) : LIST_H + x.h);
        var room = sheetRoom(false) - listH - (st && st.at === "foot" ? roomOf(st.box) : 0);
        cell = Math.max(cell, Math.min(CELL_MAX, (W - (x.layout === "side" ? x.side + SIDE.gap : 0) - (x.grid.cols - 1) * GAP) / x.grid.cols,
          (room - (x.grid.rows - 1) * GAP) / x.grid.rows - below));
        cell = Math.floor(cell * 1000) / 1000;
      }
      m.grid = { cols: x.grid.cols, rows: x.grid.rows, cell: cell, lines: hard ? x.grid.lines : 0, below: r3(below), gap: GAP,
        box: r3(Math.max(0.26, Math.min(0.42, cell * 0.24))) };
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
      m.head = { title: title(), sub: word(words, p.sub === "covers" ? "memory_covers" : "memory_titles"), intro: intro };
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
        var ts = (p.page - 1 - coverPages) * mem.per;
        d.list.slice(ts, ts + mem.per).forEach(function (e) {
          cards.push({ type: "title", title: e.book.short, lang: e.book.lang,
            pt: fitPt(e.book.short, inner - 0.08, inner - 0.36, MEMORY.titleMax, true) });
        });
      }
      m.cards = cards;
      m.grid.used = memRows(p);
      m.strip = memStrip(m.grid.used);
      return m;
    }

    /* ---- show cards: one or two big covers a page, numbered */
    /** The covers' side on a page h inches tall of show cards: the number and the question over each cover (two covers
     *  side by side, or one over the other), or in a column at its right. */
    function coverOver(per, two, h) {
      var headH = per === 1 ? SHOW.head1 : SHOW.head2;
      if (per === 1) return Math.min(SHOW.max, W, h - headH);
      return two ? Math.min(SHOW.max, (W - SHOW.gap) / 2, h - headH) : Math.min(SHOW.max, W, (h - SHOW.gap) / 2 - headH);
    }
    function coverBeside(per, h) { return Math.min(SHOW.max, W - STRIP.col - SIDE.gap, per === 1 ? h : (h - SHOW.gap) / 2); }
    /** The typed instructions over each show card, at Hard (no page of titles has them). */
    var showIntro = s.format === "show" && s.level === "hard" ? typed : "";
    var show = (function () {
      var per = s.per === 2 ? 2 : 1, two = s.orient === "landscape" && per === 2;
      var h = H - BODY_TOP - FOOT - SAFE - (showIntro ? introRows(showIntro, HEAD.introPt, W) * HEAD.introPt * 1.35 / 72 : 0);
      // the number and the question over the cover and the strip across the page — in its compact size when its own makes
      // the cover much smaller —, or both in a column at the cover's right, when that gives a bigger one
      var box = infoBox(W), cover = coverOver(per, two, h - roomOf(box));
      if (box && cover < coverOver(per, two, h) * (1 - STRIP.slack)) {
        box = infoBox(W, true);
        cover = coverOver(per, two, h - roomOf(box));
      }
      var out = { per: per, two: two, layout: "under", cover: cover, side: 0, strip: strip(box, "foot"), headH: per === 1 ? SHOW.head1 : SHOW.head2 };
      var beside = two ? 0 : coverBeside(per, h);
      if (beside * (1 - STRIP.slack) <= cover) return out;
      out.layout = "side";
      out.cover = beside;
      out.headH = 0;
      out.side = Math.floor((W - SIDE.gap - beside) * 100 + 1e-6) / 100;
      out.strip = strip(infoBox(out.side), "side");
      return out;
    })();
    function showPage(p) {
      var d = drawOf(p.set);
      var m = base(p);
      var lists = s.level === "hard" ? 0 : 1;
      var start = (p.page - 1 - lists) * show.per;
      m.head = { title: "", sub: "", intro: showIntro };
      m.per = show.per;
      m.two = show.two;
      m.q = word(words, "show_q");
      m.cover = r3(Math.floor(show.cover * 1000) / 1000);
      m.headH = show.headH;
      m.layout = show.layout;
      m.side = r3(show.side);
      m.strip = show.strip;
      m.cards = d.covers.slice(start, start + show.per).map(function (b, i) { return art(b, start + i + 1); });
      return m;
    }
    /** A page's list in big print: the biggest size (and columns) that fits under the head and a heading. */
    function bigList(heading, intro, entries, numbered, box) {
      var avail = H - headIn(intro) - BODY_TOP - KEY.heading - FOOT - SAFE - roomOf(box);
      var L = fitList(entries, W, avail, BIG_PTS, 3, numbered, 2.2);
      return { heading: heading, pt: L.pt, colsN: L.n, cols: L.cols, numW: r3(L.numW) };
    }
    /** The show cards' titles to choose from (Easy, Medium): alphabetical. */
    function listPage(p) {
      var d = drawOf(p.set);
      var m = base(p);
      var box = infoBox(W);
      var entries = d.list.map(function (e) { return { title: e.book.short, lang: e.book.lang, key: sortKey(e.book.short) }; })
        .sort(function (a, b) { return a.key < b.key ? -1 : a.key > b.key ? 1 : 0; })
        .map(function (e) { return { title: e.title, lang: e.lang }; });
      m.head = { title: title(), sub: sub(), intro: intro };
      m.list = bigList(word(words, "show_list_h"), intro, entries, false, box);
      m.strip = strip(box, "foot");
      return m;
    }
    function showKey(p) {
      var d = drawOf(p.set);
      var m = base(p);
      m.head = { title: title(), sub: sub(), intro: "" };
      var entries = d.covers.map(function (b, i) { return { num: i + 1, title: b.short, lang: b.lang }; });
      // (the strip across the page while the owner requires it on every page)
      var box = s.infoAlways ? infoBox(W) : null;
      m.list = bigList(word(words, "answer_key"), "", entries, true, box);
      m.strip = strip(box, "foot");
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
      m.grid = { cols: mkey.cols, col: mkey.col, thumb: mkey.thumb, capH: mkey.capH, gap: KEY.gap, pt: KEY.capPt };
      m.noCover = word(words, "no_cover");
      m.strip = mkey.strip;
      return m;
    }

    /** The page prints the instructions (typed or the game's own). */
    function hasHow(p) {
      return p.kind === "sheet" || p.kind === "memory" || p.kind === "list" || (p.kind === "key" && p.sub === "sheet") ||
        (p.kind === "show" && !!showIntro);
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
        sets: sets, distinct: distinct, total: seq.length, intro: ownIntro(),
        bare: s.info && seq.some(function (p) { return p.kind === "memory" && !memStrip(memRows(p)); }),
        perPage: s.format === "memory" ? mem.per : (s.format === "show" ? (s.per === 2 ? 2 : 1) : 1),
        pages: seq.map(function (p) { return { kind: p.kind, sub: p.sub, set: p.set, page: p.page, of: p.of, how: hasHow(p) }; }),
      },
      page: pageAt,
    };
  }

  /** { info (plan's), page(i) } — the pages of one game, one at a time (the print's: a slice of them between two frames). */
  function maker(list, s, words, opts) { return Planner(list, s, words, opts); }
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
    draw: draw, decoyCount: decoyCount, decoys: decoys, maker: maker, plan: plan, page: page, pages: pages,
    // estimates
    estIn: estIn, wrap: wrap,
  };
})(typeof window !== "undefined" ? window : globalThis);
