/* The Raffle number picker's logic (Committee › Games, /games/raffle/ — src/pages/games-raffle.njk): window.GVRaffle.
   A FREE door-prize drawing from the numbers already on the registration badges — nothing is sold, no tickets are
   bought or printed (AA's Seventh Tradition): the organizers type the badges' numbers ("1-150, 201-260, 300"), the
   numbers not handed out, the prizes, and draw at the event; each number is drawn fairly from the ones still in, with
   the browser's cryptographic random numbers. Screen only: nothing prints (a plain print stylesheet for the results
   list at most: areas/raffle.css).
   The screen — the form, the big number, the digit roll, presentation mode, the history, storage, copying and the CSV
   download — is raffle.js (Alpine `raffleApp`); the words are src/_i18n/raffle.json (raffle.*); the owner's guide is
   how-to/raffle.md. Built on games-core.js (window.GVGames, loaded just before this file): its fair draw
   (unbiasedIndex), its typed-words and value helpers. Tested in Node by tests/test_r40_raffle.py.
   Pure: no DOM, no storage, no network, no clock — the random source (uint32s: crypto.getRandomValues in the browser,
   a stub in a test) and the moment of a draw (ms) come in as arguments. A plain script (no imports; no optional
   chaining or ??, no let / const or arrow functions: an older phone must run it): window.GVRaffle (globalThis in Node).

   THE NUMBERS — parse(rangesText, outText) → the check the form shows live:
     { ok (a drawing can start), ranges [[a, b] …] (the badges' numbers: sorted, overlaps and neighbours merged),
       pool [[a, b] …] (the ranges without the left-out numbers: what is drawn from), total (numbers on the badges),
       out (of them, left out), count (in the drawing = total − out), max (the biggest badge number),
       errors [{ field ("ranges" | "out"), code, start, end, line, text }], notes [the same shape, + text2] }
     A list: pieces separated by commas, semicolons, new lines or spaces; a piece is a number ("300") or a range
     ("1-150", "1 – 150", "1 to 150", "1 a 150", "1 al 150", "1 hasta 150": a hyphen, an en or em dash, a minus sign,
     "~" — spaces around it or not —, or the words to / thru / through / a / al / hasta, any case, with spaces
     around them: "1to150" and "A-5" are letters). Leading zeros are fine ("007" is 7). A reversed range ("150-1") is read as 1–150 and said (note "reversed"); pieces that overlap are
     merged and said (note "overlap", or "twice" for the very same piece); neighbours ("1-150, 151-200") merge
     quietly. A left-out number that is not on the badges is said (note "outside") and changes nothing.
     A bad piece is pointed out by its place in the text — start / end (UTF-16 offsets: the textarea's own, to
     select it), line (1-based) and its text — and the drawing does not start until it is fixed:
       char       a sign that has no place in a list ("1.000", "#5", "5½")
       letters    letters that are not a range word ("A-5", "B12": the prefix goes under How the numbers look)
       start      a range without its first number ("-5", "to 20")
       end        a range without its last number ("5-", "5 to")
       shape      more than one dash in a piece ("1-5-9", "1--5")
       big        a number over MAX_NUMBER (9,999,999)
       thousands  a comma that reads as a thousands separator ("1,000", "2,500", "1-1,000"): written 1000, or with a
                  space after the comma for two numbers ("100, 200"). After a range's last number the comma is a
                  list's, spaces around the dash or word or not ("1-150,201-260" = "1 - 150,201 - 260" = "1 to
                  150,201 to 260"), unless the 3 digits after it start with 0 ("1-1,000"), that range would read
                  backwards or as one number ("1-1,500", "100 to 2,500": never a list), or the 3 digits end their
                  piece and the range read with the thousands is a drawing too ("1-2,500", "1 to 9,100": 1–2 and 500,
                  or 1–2500? — 2,500 badges are typed just so: asked, never read as 3 numbers in silence). Where that
                  one range would be more than MAX_POOL numbers the list is the only reading and stays one
                  ("1-150,300", "1-150,201-260,300")
       spaced     a space inside a number: the thousands grouped as Spanish pages and ISO write them ("10 000",
                  "1 000", "1-10 000" — read as two numbers they were 10 and 0, 0–10: the badge 0 drawn, in silence).
                  A space is a list's own separator, so only where the list cannot be meant: 3 digits that start with
                  0, ONE space after a number of 1–3 digits that does not (a zero-padded list pads every number:
                  "001 050" is two badges), when the 3 digits are 000 (no badge is 000) or, ending their piece, follow
                  a number under 100 ("1 050", "1-25 075": the badges 1 and 050 would be written two ways). "1-150
                  300", "100 050" (a padded list), "1 050-060" and "1-2 500" (1–2 and 500) stay lists
       long       the text is longer than MAX_TEXT characters (what is past it is not read; a setup keeps one character
                  more than MAX_TEXT — normalizeSetup —, so a box cut there is said, never read short in silence)
       pieces     more than MAX_PIECES pieces in one box (what is past them is not read)
       many       more than MAX_POOL numbers in the drawing (no place in the text: start = end = −1)
       empty      every number on the badges is left out (no place in the text)
     errors are in the order of the text (the badges' box, then Leave out), the first MAX_ERRORS of them; errorsMore
     says how many more there were. Hostile input (any type, control characters, emoji, a lone surrogate,
     "__proto__", megabytes) never throws.
   HOW A NUMBER LOOKS — display(n, show): show { mode: "plain" | "pad" | "prefix", digits (2–7: "pad" fills with
     zeros to that many digits, 7 → "0000042"), prefix (up to PREFIX_MAX characters: "A-" + 42 → "A-42") }.
   THE PRIZES — setup.prizes [{ name, qty (1–MAX_QTY) }] (at most MAX_PRIZES) and setup.order: "top" (the list top
     to bottom) or "bottom" (bottom to top: the list's first prize — the grand prize — drawn last). prizeTotal(setup),
     prizeAt(setup, slot) → { index (in the list), name, nth (1-based copy of its quantity), of (its quantity) } — or
     null past the last prize (an "extra" draw) or without prizes. A drawing without prizes just draws numbers.
   THE DRAWING — drawing(setup) → a drawing (an object raffle.js keeps outside Alpine's reactivity); its numbers are
     the pool's, its draws [{ n, s, t, x }]:
       n  the number; s  "p" (drawn, waiting: the only one that may be waiting is the last) | "c" (claimed) | "a" (not
       here: out for good, its prize drawn again); t  the moment (ms, from the caller: a whole number from 0 to the
       last moment a Date can hold, 8,640,000,000,000,000 — anything else is kept as 0); x  what this draw did to the
       one before it, "" | "c" | "a" (a draw made while that one was waiting closes it: Draw marks it claimed, "Not
       here — draw again" marks it not here) — so Undo puts it back as it was.
     A prize slot is taken by a claimed draw only: a draw's slot = the claimed draws before it (prize = prizeAt(slot);
     "Not here" leaves the slot for the next draw — the same prize is drawn again).
       draw(d, source, now)       → { ok, entry, index } | { ok: false, code: "setup" (the numbers have a mistake) |
                                    "empty" (every number is drawn) }: closes a waiting draw as claimed, then draws
                                    uniformly among the numbers NOT drawn yet (unbiasedIndex(left, source)) — the
                                    pool is never built as an array: an index is mapped onto the sorted ranges
                                    (numberAt: binary search over their running counts) past the drawn numbers' sorted
                                    indexes (availAt: the i-th index not taken = i + the taken indexes t_k with
                                    t_k − k ≤ i, a binary search) — so a 100,000-number pool draws in microseconds
       claim(d)                   → true when the waiting draw is now claimed
       notHere(d, source, now)    → the waiting draw marked not here (out for good), then a draw for the same prize
                                    (as draw(); { ok: false, code: "empty", closed: true } when no number is left)
       undo(d)                    → { ok, undid: "draw" (the last draw gone, its number back in; the one it closed
                                    waiting again) | "status" (the last draw waiting again) } | { ok: false }
       status(d)                  → { ready, size (numbers in the drawing), drawn, left, prizes (their total), given,
                                    absent, allGiven, pending (the waiting draw's place, or −1), slot (of the next draw
                                    or of the waiting one), next (prizeAt(slot)), extra (the next draw is an extra) }
       rows(d, from, to)          → the draws as rows [{ i (1-based), n, show (as it looks), s, t, slot, prize, extra }]
     numberAt(d, idx) / indexOf(d, n) — the pool's own mapping (for the tests and the history).
   KEEPING IT — serialize(d) → { v: STATE_VERSION, setup, draws: [[n, s, t, x] …] } (JSON for localStorage);
     deserialize(v) → a drawing, or null for anything that is not one: another version, a setup whose numbers have a
     mistake while draws are kept, a draw whose number is not in the pool or drawn twice, a waiting draw that is not
     the last, a bad status, time (not a whole number from 0 to 8,640,000,000,000,000: no Date could show it) or x,
     more draws than numbers.
   THE RESULTS — text(d, opts) (a line per draw, to copy) and csv(d, opts) (a header row, a row per draw; "\r\n";
     UTF-8 with a BOM, so Excel shows Ñ and accents; every cell through csvCell: a cell that starts with = + − @, a
     tab or a carriage return gets a ' first — a prize named "=SUM(…)" never becomes a formula — and a cell with a
     comma, a quote or a line break is quoted). opts: { words: { head, number, prize, status, time, n, claimed,
     absent, pending, extra, none, prizeN ("Prize {n}"), prizeOf ("{name} ({n} of {total})") }, time: ms → text }. */
(function (root) {
  "use strict";

  var G = root.GVGames;
  var VERSION = "1.0.0";
  var STATE_VERSION = 1;
  var MAX_POOL = 100000;       // numbers in one drawing
  var MAX_NUMBER = 9999999;    // the biggest badge number
  var MAX_TEXT = 20000;        // characters read in a box
  var MAX_PIECES = 5000;       // pieces read in a box
  var MAX_ERRORS = 50;         // mistakes listed (errorsMore: the rest)
  var MAX_NOTES = 20;
  var MAX_PRIZES = 50, MAX_QTY = 999, NAME_MAX = 60, PREFIX_MAX = 8;
  var MAX_TIME = 8640000000000000;   // a draw's moment (ms): the last one a Date can hold
  var MODES = ["plain", "pad", "prefix"];
  var ORDERS = ["top", "bottom"];
  var STATUSES = ["p", "c", "a"];
  // a range's dash: hyphen-minus, hyphen, non-breaking hyphen, figure dash, en dash, em dash, minus sign, tilde
  var DASHES = "-‐‑‒–—−~";
  // a range's word (English, Spanish), with spaces around it: "1 to 150", "1 thru 150", "1 a 150", "1 al 150",
  // "1 hasta 150" (a word before the first number — "del 1 al 150", "from 1 to 150" — is letters: said, not read)
  var RANGE_WORDS = { to: 1, thru: 1, through: 1, a: 1, al: 1, hasta: 1 };
  var SEPS = ",;\n\r";
  var LETTER = /[A-Za-zÀ-ÖØ-öø-ɏ]/;
  var SPACE = /\s/;
  var DEFAULTS = { ranges: "", out: "", show: { mode: "plain", digits: 3, prefix: "A-" }, prizes: [], order: "top" };

  /* ------------------------------------------------------------------ small helpers */
  function has(o, k) { return !!o && Object.prototype.hasOwnProperty.call(o, k); }
  function isMap(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function copy(v) { return JSON.parse(JSON.stringify(v)); }
  function isInt(v) { return typeof v === "number" && isFinite(v) && Math.floor(v) === v; }
  /** A box's text, made safe to read with its places kept: anything but a string (or a number) is "", every control
   *  character but a line break is a space (one for one: the offsets stay the textarea's). */
  function boxText(v) {
    var s = typeof v === "string" ? v : (typeof v === "number" && isFinite(v) ? String(v) : "");
    return s.replace(/[\u0000-\u0009\u000b\u000c\u000e-\u001f\u007f]/g, " ");
  }
  /** At most max characters, never half of an emoji. */
  function cut(s, max) {
    if (s.length <= max) return s;
    var c = s.charCodeAt(max - 1);
    return s.slice(0, c >= 0xd800 && c <= 0xdbff ? max - 1 : max);
  }
  function lineOf(s, at) {
    var n = 1;
    for (var i = 0; i < at && i < s.length; i++) if (s.charCodeAt(i) === 10) n++;
    return n;
  }
  function fill(tpl, vars) {
    return String(tpl == null ? "" : tpl).replace(/\{(\w+)\}/g, function (m, k) {
      return vars && has(vars, k) && vars[k] != null ? String(vars[k]) : m;
    });
  }

  /* ------------------------------------------------------------------ reading a box */
  /** The box's tokens: { t: "num" | "dash" (a dash or a range word) | "word" | "bad" | "sep", start, end, text, gap
   *  (whitespace before it) }. */
  function tokens(s) {
    var out = [], i = 0, n = s.length, prevEnd = 0;
    while (i < n) {
      var c = s.charAt(i), start = i, t;
      if (SEPS.indexOf(c) >= 0) { i++; t = "sep"; }
      else if (SPACE.test(c)) { i++; continue; }
      else if (c >= "0" && c <= "9") { while (i < n && s.charAt(i) >= "0" && s.charAt(i) <= "9") i++; t = "num"; }
      else if (DASHES.indexOf(c) >= 0) { i++; t = "dash"; }
      else if (LETTER.test(c)) {
        while (i < n && LETTER.test(s.charAt(i))) i++;
        t = "word";
      } else {
        var cc = s.charCodeAt(i);
        i += cc >= 0xd800 && cc <= 0xdbff && i + 1 < n ? 2 : 1;
        t = "bad";
      }
      out.push({ t: t, start: start, end: i, text: s.slice(start, i), gap: start > prevEnd });
      prevEnd = i;
    }
    return out;
  }
  /** A number's value from its digits (leading zeros dropped), or −1 when it is over MAX_NUMBER. */
  function valueOf(digits) {
    var d = digits.replace(/^0+(?=\d)/, "");
    if (d.length > String(MAX_NUMBER).length) return -1;
    var v = parseInt(d, 10);
    return v > MAX_NUMBER ? -1 : v;
  }
  function isRangeWord(tk) { return !!tk && tk.t === "word" && has(RANGE_WORDS, tk.text.toLowerCase()); }
  /** One box read: { pieces [{ a, b, start, end, text, reversed }], errors (in the order of the text: the first
   *  MAX_ERRORS), more (errors not kept) }. */
  function readBox(raw, field) {
    var whole = boxText(raw), s = whole;
    var found = [], pieces = [];
    // (every mistake is noted as it is found — the thousands commas first, then the pieces —, then put in the
    // order of the text, and only the kept ones get their line and words: a box of 20,000 characters can hold
    // thousands of mistakes)
    function err(code, start, end) { found.push({ code: code, start: start, end: end, at: found.length }); }
    if (s.length > MAX_TEXT) {
      err("long", MAX_TEXT, s.length);
      s = cut(s, MAX_TEXT);
    }
    var toks = tokens(s);
    // a thousands separator ("1,000"): the comma between a number of 1–3 digits that starts its piece and one of
    // exactly 3 digits — or of 3 digits that start with 0, after any number ("1-1,000", "2,050": never a list).
    // A number after a range's dash or word ENDS that range, spaces around them or not ("1 - 150,201 - 260" is the
    // list "1-150,201-260" is); there the comma is a thousands one when the range would otherwise read backwards
    // or as one number ("1-1,500", "100 to 2,500": the first number not below the last — never a list), and when
    // the 3 digits end their piece (no dash or range word after them) and the range read with the thousands has
    // at most MAX_POOL numbers ("1-2,500": 1–2 and 500, or 1–2500? Both are a drawing; the count alone would not
    // show the 2,497 badges left out — asked). "1-150,300" stays the list it is: 1–150300 is no drawing
    for (var k = 1; k + 1 < toks.length; k++) {
      var cm = toks[k], p = toks[k - 1], q = toks[k + 1];
      if (cm.t !== "sep" || cm.text !== "," || p.t !== "num" || q.t !== "num" || p.end !== cm.start || q.start !== cm.end) continue;
      if (q.text.length !== 3 || p.text.length > 3) continue;
      var before = k >= 2 ? toks[k - 2] : null, after = toks[k + 2];
      var rangeEnd = !!before && (before.t === "dash" || isRangeWord(before));
      var from = rangeEnd && k >= 3 && toks[k - 3].t === "num" ? valueOf(toks[k - 3].text) : -1;
      var startsPiece = !before || before.t === "sep" || (p.gap && !rangeEnd);
      var ends = !after || !(after.t === "dash" || isRangeWord(after));
      var oneRange = from >= 0 && ends && valueOf(p.text) * 1000 + valueOf(q.text) - from + 1 <= MAX_POOL;
      if (startsPiece || q.text.charAt(0) === "0" || (from >= 0 && from >= valueOf(p.text)) || oneRange) {
        if (!p.thou && !q.thou) err("thousands", p.start, q.end);
        p.thou = q.thou = true;
      }
    }
    // …and a space as the thousands separator ("10 000", "1-10 000": "spaced", see the top) — 3 digits starting with
    // 0, one space (tokens() skipped it: a line break is a separator) after 1–3 digits that do not; 000 whatever
    // follows (a range from 0 — "1 000-2000" — is no badge's either), other ones ("050") when they end their piece
    // after a number under 100. (The verification of round 40: "1-10 000" was a drawing of 0–10, 11 numbers.)
    for (var z = 1; z < toks.length; z++) {
      var zp = toks[z - 1], zq = toks[z], zn = toks[z + 1];
      if (zp.t !== "num" || zq.t !== "num" || zq.start !== zp.end + 1 || zq.text.length !== 3 || zq.text.charAt(0) !== "0") continue;
      if (zp.text.length > 3 || zp.text.charAt(0) === "0") continue;
      if (valueOf(zq.text) !== 0 && (zp.text.length > 2 || (zn && (zn.t === "dash" || isRangeWord(zn))))) continue;
      if (!zp.thou && !zq.thou) err("spaced", zp.start, zq.end);
      zp.thou = zq.thou = true;
    }
    // the chunks between separators; in each, the clusters of tokens with no space between them
    var chunk = [], count = 0, stopped = false;
    function piece(a, b, start, end) {
      if (count >= MAX_PIECES) {
        if (!stopped) { err("pieces", start, s.length); stopped = true; }
        return;
      }
      count++;
      var va = valueOf(a.text), vb = b ? valueOf(b.text) : va;
      if (va < 0 || vb < 0) { err("big", start, end); return; }
      pieces.push({ a: Math.min(va, vb), b: Math.max(va, vb), start: start, end: end, text: s.slice(start, end), reversed: va > vb });
    }
    function readChunk(ts) {
      // a cluster with a sign or a word in it is one mistake, pointed out whole ("1.000", "A-5"); a range word is one
      // only on its own, with spaces around it ("1 to 150"; "1to150", "A-5" are letters)
      var ok = [], i = 0;
      while (i < ts.length) {
        var j = i + 1;
        while (j < ts.length && !ts[j].gap) j++;
        var cl = ts.slice(i, j), bad = "", thou = false;
        if (cl.length === 1 && cl[0].t === "word" && has(RANGE_WORDS, cl[0].text.toLowerCase())) {
          ok.push({ t: "dash", start: cl[0].start, end: cl[0].end, text: cl[0].text, gap: cl[0].gap });
          i = j;
          continue;
        }
        for (var m = 0; m < cl.length; m++) {
          if (cl[m].t === "bad") bad = "char";
          else if (cl[m].t === "word" && !bad) bad = "letters";
          if (cl[m].thou) thou = true;
        }
        // (a cluster that is also a thousands separator — "1,000.5" — is said once, as the sign)
        if (bad && !thou) err(bad, cl[0].start, cl[cl.length - 1].end);
        else if (!bad) for (m = 0; m < cl.length; m++) ok.push(cl[m]);
        i = j;
      }
      // the pieces: NUM, or NUM DASH NUM
      i = 0;
      while (i < ok.length) {
        var t = ok[i], n1 = ok[i + 1], n2 = ok[i + 2], n3 = ok[i + 3];
        if (t.t === "num") {
          if (n1 && n1.t === "dash") {
            if (n2 && n2.t === "num" && !(n3 && n3.t === "dash")) {
              if (!t.thou && !n2.thou) piece(t, n2, t.start, n2.end);
              i += 3;
            } else if (n2 && (n2.t === "dash" || (n2.t === "num" && n3 && n3.t === "dash"))) {
              // "1-5-9", "1--5", "1-5-": the run of dashes and numbers, pointed out whole
              var e = i + 1;
              while (e < ok.length && (ok[e].t === "dash" || ok[e - 1].t === "dash")) e++;
              err("shape", t.start, ok[e - 1].end);
              i = e;
            } else {
              if (!t.thou) err("end", t.start, n1.end);
              i += 2;
            }
          } else {
            if (!t.thou) piece(t, null, t.start, t.end);
            i += 1;
          }
        } else {
          // a dash or a range word with no number before it
          var last = n1 && n1.t === "num" ? n1 : t;
          if (!last.thou) err("start", t.start, last.end);
          i += last === t ? 1 : 2;
        }
      }
    }
    for (var x = 0; x <= toks.length; x++) {
      var tk = toks[x];
      if (!tk || tk.t === "sep") {
        if (chunk.length) readChunk(chunk);
        chunk = [];
      } else chunk.push(tk);
    }
    // the mistakes in the order of the text ("long" — at MAX_TEXT — last), then the first MAX_ERRORS kept
    found.sort(function (e1, e2) { return e1.start - e2.start || e1.end - e2.end || e1.at - e2.at; });
    var errors = found.slice(0, MAX_ERRORS).map(function (e) {
      return { field: field, code: e.code, start: e.start, end: e.end, line: lineOf(whole, e.start), text: whole.slice(e.start, e.end) };
    });
    return { text: s, pieces: pieces, errors: errors, more: found.length - errors.length };
  }
  /** Pieces merged: [[a, b] …] sorted, overlaps and neighbours joined — and the overlaps said (notes). */
  function merge(pieces, field, notes, text) {
    var list = pieces.slice().sort(function (p, q) { return p.a - q.a || p.b - q.b || p.start - q.start; });
    var out = [], last = null, lastPiece = null;
    for (var i = 0; i < list.length; i++) {
      var p = list[i];
      if (last && p.a <= last[1] + 1) {
        if (p.a <= last[1] && notes.length < MAX_NOTES) {
          var same = lastPiece.a === p.a && lastPiece.b === p.b;
          // (said at the later of the two in the text)
          var first = lastPiece.start < p.start ? lastPiece : p, second = first === p ? lastPiece : p;
          notes.push({ field: field, code: same ? "twice" : "overlap", start: second.start, end: second.end,
                       line: lineOf(text, second.start), text: first.text, text2: second.text });
        }
        if (p.b > last[1]) { last[1] = p.b; lastPiece = p; }
      } else {
        last = [p.a, p.b];
        lastPiece = p;
        out.push(last);
      }
    }
    return out;
  }
  function sizeOf(ranges) {
    var n = 0;
    for (var i = 0; i < ranges.length; i++) n += ranges[i][1] - ranges[i][0] + 1;
    return n;
  }
  /** a − b (both sorted, merged): the ranges of a without the numbers of b. */
  function subtract(a, b) {
    var out = [], j = 0;
    for (var i = 0; i < a.length; i++) {
      var lo = a[i][0], hi = a[i][1];
      while (j < b.length && b[j][1] < lo) j++;
      var k = j;
      while (k < b.length && b[k][0] <= hi && lo <= hi) {
        if (b[k][0] > lo) out.push([lo, b[k][0] - 1]);
        lo = Math.max(lo, b[k][1] + 1);
        k++;
      }
      if (lo <= hi) out.push([lo, hi]);
    }
    return out;
  }
  /** The check of the two boxes (see the top). */
  function parse(rangesText, outText) {
    var r = readBox(rangesText, "ranges"), o = readBox(outText, "out");
    var notes = [];
    r.pieces.forEach(function (p) {
      if (p.reversed && notes.length < MAX_NOTES) notes.push({ field: "ranges", code: "reversed", start: p.start, end: p.end, line: lineOf(r.text, p.start), text: p.text, a: p.a, b: p.b });
    });
    var ranges = merge(r.pieces, "ranges", notes, r.text);
    var outRanges = merge(o.pieces, "out", [], o.text);
    var pool = subtract(ranges, outRanges);
    var total = sizeOf(ranges), count = sizeOf(pool);
    // (a left-out piece with none of its numbers on the badges: said, changes nothing)
    if (ranges.length) {
      o.pieces.forEach(function (p) {
        if (notes.length < MAX_NOTES && sizeOf(subtract([[p.a, p.b]], ranges)) === p.b - p.a + 1) {
          notes.push({ field: "out", code: "outside", start: p.start, end: p.end, line: lineOf(o.text, p.start), text: p.text });
        }
      });
    }
    var errors = r.errors.concat(o.errors), more = r.more + o.more;
    if (count > MAX_POOL) errors.push({ field: "ranges", code: "many", start: -1, end: -1, line: 0, text: "", count: count });
    if (total > 0 && count === 0 && !errors.length) errors.push({ field: "out", code: "empty", start: -1, end: -1, line: 0, text: "" });
    if (errors.length > MAX_ERRORS) { more += errors.length - MAX_ERRORS; errors = errors.slice(0, MAX_ERRORS); }
    return {
      ok: !errors.length && !more && count > 0 && count <= MAX_POOL,
      ranges: ranges, pool: pool, total: total, out: total - count, count: count,
      max: ranges.length ? ranges[ranges.length - 1][1] : 0,
      errors: errors, errorsMore: more, notes: notes,
    };
  }

  /* ------------------------------------------------------------------ how a number looks */
  function pad(n, digits) {
    var s = String(n);
    while (s.length < digits) s = "0" + s;
    return s;
  }
  function display(n, show) {
    var sh = isMap(show) ? show : DEFAULTS.show;
    if (sh.mode === "pad") return pad(n, G.int(sh.digits, 2, 7, 3));
    if (sh.mode === "prefix") return G.text(sh.prefix, PREFIX_MAX) + String(n);
    return String(n);
  }

  /* ------------------------------------------------------------------ the setup */
  /** Anything (storage, a test) as a setup: every value made safe and kept in its bounds (the texts as typed: the
   *  check says what is wrong with them). */
  function normalizeSetup(v) {
    var o = isMap(v) ? v : {};
    var sh = isMap(o.show) ? o.show : {};
    var prizes = [];
    (Array.isArray(o.prizes) ? o.prizes : []).forEach(function (p) {
      if (!isMap(p) || prizes.length >= MAX_PRIZES) return;
      prizes.push({ name: G.text(p.name, NAME_MAX), qty: G.int(p.qty, 1, MAX_QTY, 1) });
    });
    return {
      // (one character past the limit is kept: the check says the box is too long — "long" — instead of reading it
      // cut short, maybe in the middle of a number, in silence)
      ranges: cut(boxText(o.ranges), MAX_TEXT + 1),
      out: cut(boxText(o.out), MAX_TEXT + 1),
      show: { mode: G.oneOf(sh.mode, MODES, DEFAULTS.show.mode), digits: G.int(sh.digits, 2, 7, DEFAULTS.show.digits),
              prefix: has(sh, "prefix") ? G.text(sh.prefix, PREFIX_MAX) : DEFAULTS.show.prefix },
      prizes: prizes,
      order: G.oneOf(o.order, ORDERS, DEFAULTS.order),
    };
  }
  /** The prizes of a (normalized) setup: its list, or [] for anything else. */
  function prizeList(setup) { return isMap(setup) && Array.isArray(setup.prizes) ? setup.prizes : []; }
  function qtyOf(p) { return isMap(p) && isInt(p.qty) && p.qty > 0 ? p.qty : 0; }
  function prizeTotal(setup) {
    var n = 0, list = prizeList(setup);
    for (var i = 0; i < list.length; i++) n += qtyOf(list[i]);
    return n;
  }
  /** The prize of a slot (the slot-th prize handed out, from 0), or null (an extra draw; no prizes). */
  function prizeAt(setup, slot) {
    var list = prizeList(setup);
    if (!isInt(slot) || slot < 0) return null;
    var left = slot;
    for (var k = 0; k < list.length; k++) {
      var idx = setup.order === "bottom" ? list.length - 1 - k : k;
      var q = qtyOf(list[idx]);
      if (left < q) return { index: idx, name: list[idx].name, nth: left + 1, of: q };
      left -= q;
    }
    return null;
  }

  /* ------------------------------------------------------------------ the pool and the drawing */
  /** The pool's mapping: its ranges and their running counts (starts[k] = the numbers before range k). */
  function makePool(ranges) {
    var starts = [], n = 0;
    for (var i = 0; i < ranges.length; i++) { starts.push(n); n += ranges[i][1] - ranges[i][0] + 1; }
    return { ranges: ranges, starts: starts, size: n };
  }
  /** The idx-th number of the pool (0-based; every number, drawn or not). */
  function numberAt(d, idx) {
    var p = d.pool;
    if (!isInt(idx) || idx < 0 || idx >= p.size) return -1;
    var lo = 0, hi = p.ranges.length - 1;
    while (lo < hi) {
      var mid = (lo + hi + 1) >> 1;
      if (p.starts[mid] <= idx) lo = mid; else hi = mid - 1;
    }
    return p.ranges[lo][0] + idx - p.starts[lo];
  }
  /** The place of a number in the pool, or −1 when it is not in it. */
  function indexOf(d, n) {
    var p = d.pool;
    if (!isInt(n)) return -1;
    var lo = 0, hi = p.ranges.length - 1;
    while (lo <= hi) {
      var mid = (lo + hi) >> 1, r = p.ranges[mid];
      if (n < r[0]) hi = mid - 1;
      else if (n > r[1]) lo = mid + 1;
      else return p.starts[mid] + n - r[0];
    }
    return -1;
  }
  /** Where idx goes in the sorted taken list (the first place whose index is ≥ idx). */
  function placeOf(taken, idx) {
    var lo = 0, hi = taken.length;
    while (lo < hi) {
      var mid = (lo + hi) >> 1;
      if (taken[mid] < idx) lo = mid + 1; else hi = mid;
    }
    return lo;
  }
  /** The i-th index NOT taken: i + the taken indexes t_k with t_k − k ≤ i (t_k − k only grows: a binary search). */
  function availAt(taken, i) {
    var lo = 0, hi = taken.length;
    while (lo < hi) {
      var mid = (lo + hi) >> 1;
      if (taken[mid] - mid <= i) lo = mid + 1; else hi = mid;
    }
    return i + lo;
  }
  function drawing(setup) {
    var su = normalizeSetup(setup);
    var check = parse(su.ranges, su.out);
    return { setup: su, check: check, pool: makePool(check.ok ? check.pool : []), taken: [], draws: [] };
  }
  function last(d) { return d.draws.length ? d.draws[d.draws.length - 1] : null; }
  function take(d, source, now, closing) {
    var left = d.pool.size - d.taken.length;
    var i = G.unbiasedIndex(left, source);
    var idx = availAt(d.taken, i);
    d.taken.splice(placeOf(d.taken, idx), 0, idx);
    var prev = last(d);
    if (prev && closing) prev.s = closing;
    var e = { n: numberAt(d, idx), s: "p", t: isInt(now) && now >= 0 && now <= MAX_TIME ? now : 0, x: prev && closing ? closing : "" };
    d.draws.push(e);
    return { ok: true, entry: e, index: d.draws.length - 1 };
  }
  function draw(d, source, now) {
    if (!d.check.ok) return { ok: false, code: "setup" };
    if (d.pool.size - d.taken.length < 1) return { ok: false, code: "empty" };
    var prev = last(d);
    return take(d, source, now, prev && prev.s === "p" ? "c" : "");
  }
  function claim(d) {
    var prev = last(d);
    if (!prev || prev.s !== "p") return false;
    prev.s = "c";
    return true;
  }
  function notHere(d, source, now) {
    var prev = last(d);
    if (!prev || prev.s !== "p") return { ok: false, code: "none" };
    if (d.pool.size - d.taken.length < 1) { prev.s = "a"; return { ok: false, code: "empty", closed: true }; }
    return take(d, source, now, "a");
  }
  function undo(d) {
    var e = last(d);
    if (!e) return { ok: false };
    if (e.s !== "p") { e.s = "p"; return { ok: true, undid: "status", entry: e }; }
    d.draws.pop();
    var idx = indexOf(d, e.n), at = placeOf(d.taken, idx);
    if (d.taken[at] === idx) d.taken.splice(at, 1);
    var prev = last(d);
    if (prev && e.x) prev.s = "p";
    return { ok: true, undid: "draw", entry: e };
  }
  /** Each draw's prize slot (the claimed draws before it). */
  function slots(d) {
    var out = [], cur = 0;
    for (var i = 0; i < d.draws.length; i++) {
      out.push(cur);
      if (d.draws[i].s === "c") cur++;
    }
    out.push(cur);      // (the next draw's)
    return out;
  }
  function status(d) {
    var tot = prizeTotal(d.setup), sl = slots(d), given = 0, absent = 0, pending = -1;
    for (var i = 0; i < d.draws.length; i++) {
      var s = d.draws[i].s;
      if (s === "c" && sl[i] < tot) given++;
      else if (s === "a") absent++;
      else if (s === "p") pending = i;
    }
    var slot = pending >= 0 ? sl[pending] : sl[sl.length - 1];
    return {
      ready: d.check.ok, size: d.pool.size, drawn: d.draws.length, left: d.pool.size - d.taken.length, prizes: tot,
      given: given, absent: absent, allGiven: tot > 0 && sl[sl.length - 1] >= tot, pending: pending, slot: slot,
      next: prizeAt(d.setup, slot), extra: tot > 0 && slot >= tot,
    };
  }
  /** The draws from..to (0-based, to excluded; default all) as rows. */
  function rows(d, from, to) {
    var sl = slots(d), tot = prizeTotal(d.setup), out = [];
    var a = isInt(from) ? Math.max(0, from) : 0, b = isInt(to) ? Math.min(d.draws.length, to) : d.draws.length;
    for (var i = a; i < b; i++) {
      var e = d.draws[i];
      out.push({ i: i + 1, n: e.n, show: display(e.n, d.setup.show), s: e.s, t: e.t, slot: sl[i],
                 prize: prizeAt(d.setup, sl[i]), extra: tot > 0 && sl[i] >= tot });
    }
    return out;
  }

  /* ------------------------------------------------------------------ keeping it */
  function serialize(d) {
    return { v: STATE_VERSION, setup: copy(d.setup),
             draws: d.draws.map(function (e) { return [e.n, e.s, e.t, e.x]; }) };
  }
  function deserialize(v) {
    try {
      if (!isMap(v) || v.v !== STATE_VERSION) return null;
      var d = drawing(v.setup);
      var list = v.draws === undefined ? [] : v.draws;
      if (!Array.isArray(list)) return null;
      if (!list.length) return d;
      if (!d.check.ok || list.length > d.pool.size) return null;
      var seen = [];
      for (var i = 0; i < list.length; i++) {
        var r = list[i];
        if (!Array.isArray(r) || r.length !== 4) return null;
        var n = r[0], s = r[1], t = r[2], x = r[3];
        var idx = indexOf(d, n);
        if (idx < 0) return null;
        if (STATUSES.indexOf(s) < 0 || (s === "p" && i !== list.length - 1)) return null;
        if (!isInt(t) || t < 0 || t > MAX_TIME) return null;
        if (x !== "" && x !== "c" && x !== "a") return null;
        if (x && (i === 0 || list[i - 1][1] !== x)) return null;
        seen.push(idx);
        d.draws.push({ n: n, s: s, t: t, x: x });
      }
      seen.sort(function (a, b) { return a - b; });
      for (var k = 1; k < seen.length; k++) if (seen[k] === seen[k - 1]) return null;
      d.taken = seen;
      return d;
    } catch (e) {
      return null;
    }
  }

  /* ------------------------------------------------------------------ the results */
  function words(opts) { return (opts && isMap(opts.words)) ? opts.words : {}; }
  function prizeLabel(row, w) {
    if (!row.prize) return row.extra ? (w.extra || "") : (w.none || "");
    var name = String(row.prize.name || "").trim() || fill(w.prizeN || "{n}", { n: row.prize.index + 1 });
    return row.prize.of > 1 ? fill(w.prizeOf || "{name}", { name: name, n: row.prize.nth, total: row.prize.of }) : name;
  }
  function statusWord(s, w) { return s === "c" ? w.claimed || "" : s === "a" ? w.absent || "" : w.pending || ""; }
  function timeOf(t, opts) {
    try { return opts && typeof opts.time === "function" ? String(opts.time(t)) : ""; } catch (e) { return ""; }
  }
  /** The results to copy: the head line, then "1. 042 · Big Book · Claimed · 7:42 PM" a draw. */
  function text(d, opts) {
    var w = words(opts), lines = [];
    if (w.head) lines.push(String(w.head));
    rows(d).forEach(function (r) {
      var bits = [r.show, prizeLabel(r, w), statusWord(r.s, w), timeOf(r.t, opts)].filter(function (b) { return b !== ""; });
      lines.push(r.i + ". " + bits.join(" · "));
    });
    return lines.join("\n");
  }
  /** One CSV cell: a formula-like start neutralized (a ' first), quoted when it must be. */
  function csvCell(v) {
    var s = v == null ? "" : String(v);
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
    if (/[",\r\n]/.test(s) || /^\s|\s$/.test(s)) s = '"' + s.replace(/"/g, '""') + '"';
    return s;
  }
  function csv(d, opts) {
    var w = words(opts);
    var out = [[w.n || "#", w.number || "Number", w.prize || "Prize", w.status || "Status", w.time || "Time"].map(csvCell).join(",")];
    rows(d).forEach(function (r) {
      out.push([r.i, r.show, prizeLabel(r, w), statusWord(r.s, w), timeOf(r.t, opts)].map(csvCell).join(","));
    });
    return "﻿" + out.join("\r\n") + "\r\n";
  }

  /* ------------------------------------------------------------------ the module */
  root.GVRaffle = {
    VERSION: VERSION, STATE_VERSION: STATE_VERSION, MAX_POOL: MAX_POOL, MAX_NUMBER: MAX_NUMBER, MAX_TEXT: MAX_TEXT,
    MAX_PIECES: MAX_PIECES, MAX_ERRORS: MAX_ERRORS, MAX_PRIZES: MAX_PRIZES, MAX_QTY: MAX_QTY, NAME_MAX: NAME_MAX,
    PREFIX_MAX: PREFIX_MAX, MODES: MODES.slice(), ORDERS: ORDERS.slice(), DEFAULTS: copy(DEFAULTS),
    // the numbers, how they look, the setup
    parse: parse, display: display, normalizeSetup: normalizeSetup, prizeTotal: prizeTotal, prizeAt: prizeAt,
    // the drawing
    drawing: drawing, draw: draw, claim: claim, notHere: notHere, undo: undo, status: status, rows: rows,
    numberAt: numberAt, indexOf: indexOf,
    // keeping it, the results
    serialize: serialize, deserialize: deserialize, text: text, csv: csv, csvCell: csvCell, prizeLabel: prizeLabel,
  };
})(typeof window !== "undefined" ? window : globalThis);
