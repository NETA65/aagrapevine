/* The Games section's shared logic (Committee › Games, /games/ — src/pages/games.njk, the hub; the games themselves:
   Bingo /games/bingo/ — which keeps its own core, bingo-core.js —, Word Search, Crossword, Missing Titles, the Prize
   Wheel and the Raffle number picker, /games/<slug>/). Every new game's own core (window.GVWordSearch,
   window.GVCrossword, window.GVTitles, window.GVWheel, window.GVRaffle) builds on these, so the games agree on the
   things a visitor sees in more than one of them: the game code and what it may hold, the same sheets from the same
   code on any device, the paper sizes, a letter of a puzzle grid, a settings link, a fair draw.
   The browser half — storage, "Copy a link", printing, the live region, reduced motion, the screen wake lock, full
   screen — is games-ui.js (window.GVGamesUI); the builder frame's look is src/assets/css/areas/games.css (gm-*); the
   words are src/_i18n/games.json (games.ui.*, games.sheet.*); the owner's guide is how-to/games.md.
   Pure functions, no DOM, no fetch, no storage, no clock: whatever is random comes in as an argument (a seeded
   rand() for the puzzles, a uint32 source for the wheel and the raffle). A plain script (no imports; no optional
   chaining or ??: an older phone must run it): it defines window.GVGames (globalThis.GVGames in Node). The build runs
   it in Node too (eleventy/game-cores.js gamesCore() / gameCore(): a vm context, as bingo-sample.js runs
   bingo-core.js) for the games' no-JavaScript sample sheets: the very sheets the browser would draw. Tested in Node
   by tests/test_r40_games_core.py.

   CHANCE (the puzzles: seeded — the same game code and settings give the same sheets, on any device)
     seedOf(v)                 → a uint32 seed from a number or a word (FNV-1a over its UTF-16 code units; the same
                                 as bingo-core.js's, so "GV65" seeds the same numbers in both)
     rng(seed)                 → mulberry32: a function giving numbers in [0, 1); seed: a number or a word (seedOf)
     subSeed(code, …parts)     → the seed of the word "<code>:<part>:<part>…" — one sheet's own numbers
                                 (rng(subSeed("K7Q2", 3)): sheet 3 of game K7Q2; "All the same" uses sheet 1's)
     shuffle(arr, rand)        → a NEW array, the items in a random order (Fisher–Yates); arr is left alone
     sample(arr, n, rand)      → n different items of arr (n clamped to 0…arr.length), in the order drawn
     randInt(rand, lo, hi)     → a whole number from lo to hi, both included (swapped when hi < lo)
     rand: a function like Math.random or rng(…) — a value outside [0, 1) (a broken one) counts as its fraction.
   THE GAME CODE — 4 to 6 characters of ALPHABET: A–Z and 2–9 without I, L, O, 0 and 1 (read aloud and typed back
   without a mix-up: no 0/O, 1/I/L)
     newCode(rand, len = 4)    → a new code (rand: Math.random when none is given; len clamped to 4…6)
     cleanCode(v)              → the code as typed, uppercase, spaces and dashes out — or "" when it is not one
   A FAIR DRAW (the Prize Wheel's spin, the raffle's number: never Math.random, never a seed)
     unbiasedIndex(n, source)  → a whole number in [0, n), every one equally likely. source() gives uint32s (0 …
                                 2^32 − 1): in the browser crypto.getRandomValues (uint32From(window.crypto);
                                 games-ui.js GVGamesUI.randomIndex), in a test a stub. Rejection sampling: a value
                                 at or above the largest multiple of n that fits in 2^32 (the "biased tail", where
                                 x % n would favour the small numbers) is thrown away and another is drawn. A value
                                 that is no uint32 (NaN, a fraction, out of range) is thrown away too; a source that
                                 gives none in TRIES draws (a broken stub) ends in an Error, never an endless loop.
                                 n: a whole number from 1 to 2^32 (else a RangeError).
     uint32From(cryptoLike)    → a source for unbiasedIndex: () → one uint32 from cryptoLike.getRandomValues
   WORDS
     letters(text, lang)       → the letters a puzzle grid gets from a word or a phrase: A–Z uppercase, accents
                                 taken off (á → A, ü → U, ç → C; Æ → AE, Œ → OE, ß → SS), spaces, hyphens,
                                 apostrophes, digits and every other sign dropped — and in Spanish ("es") Ñ kept as
                                 its own letter (in English it is N): letters("La Viña", "es") = "LAVIÑA",
                                 letters("La Viña", "en") = "LAVINA". One character per letter (Ñ included), so
                                 s.length is the word's length in squares.
     fmt(tpl, vars)            → "{n} of {total}" filled in; a {name} without a value stays as it is
     text(v, max, lines)       → typed words made safe to keep and show: control characters become a space (line
                                 breaks too, unless lines), cut at max characters, never half of an emoji
   PAPER (inches)
     PAPERS                    { letter: { w: 8.5, h: 11 }, a4: { w: 8.27, h: 11.69 } }
     sheetBox(paper, orient, margin) → { paper, orient, size ("letter portrait" | "A4 landscape" …: the @page
                                 size games-ui.js prints with), page: { w, h } (turned for landscape), margin,
                                 area: { w, h } (inside the margins) } — an unknown paper is Letter, an unknown
                                 orientation portrait, the margin MARGIN (0.5 in) unless given (0–1.5)
     MIN_PT                    7: no words on paper under 7 pt (the spec's floor for every printed game)
   THE LINK — "Copy a link" puts a game's settings in the address's #hash
     encodeHash(obj)           → "#lang=es&level=hard&themes=books,steps&count=10" — each key of obj in its own
                                 order (keys: a letter, then letters, digits, "_" or "-", 32 at most); a list is
                                 its items joined with "," (each URI-encoded, so a "," inside an item stays one);
                                 true / false → 1 / 0; null, undefined and maps left out; "" when nothing is left
     decodeHash(hash)          → { key: "value" | ["a", "b"] } — a value with a "," in it comes back as a list, any
                                 other as its string ("1" stays "1": the game's own normalize reads it with bool(),
                                 int() …, and drops the keys it does not know). Strict and safe: a key that is not
                                 one, a value that does not decode (a stray "%"), a name of Object.prototype
                                 ("__proto__", "constructor" …) is skipped; at most HASH_KEYS keys, LIST_MAX items
                                 a list, nothing at all past HASH_MAX characters; "+" is a space; it never throws.
     list(v)                   → a list from a decoded value: a list as it is, a non-empty string as [it], else []
   VALUES (for each game's normalize: anything from storage or a link made safe)
     clamp(n, lo, hi) (NaN → lo) · str(v) (a string, a number as its digits, anything else "") · num(v) (a number,
     a numeric string's number, else NaN) · int(v, lo, hi, dflt) (rounded and clamped; dflt when it is no number)
     · bool(v, dflt) (true / false, "1" / "0", "true" / "false", 1 / 0; dflt for anything else) · oneOf(v, list,
     dflt) · isMap(v) */
(function (root) {
  "use strict";

  var VERSION = "1.0.0";
  var LANGS = ["en", "es"];
  // the game code's characters: A–Z and 2–9 without I, L, O, 0 and 1
  var ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789";
  var CODE = /^[ABCDEFGHJKMNPQRSTUVWXYZ2-9]{4,6}$/;
  var PAPERS = { letter: { w: 8.5, h: 11 }, a4: { w: 8.27, h: 11.69 } };
  var ORIENTS = ["portrait", "landscape"];
  var MARGIN = 0.5, MARGIN_MAX = 1.5;
  var MIN_PT = 7;
  // a link: its keys, its length, a list's items (a game's settings are a few dozen keys; a custom word list a few
  // hundred words)
  var HASH_KEY = /^[A-Za-z][A-Za-z0-9_-]{0,31}$/;
  var HASH_MAX = 30000, HASH_KEYS = 200, LIST_MAX = 1000;
  var UINT32 = 4294967296;
  // draws unbiasedIndex makes before it gives up on its source (a real one rejects a draw with a chance under ½)
  var TRIES = 1000;
  // letters with no accent to take off: what they become in a puzzle grid
  var FOLD = { "Æ": "AE", "Œ": "OE", "Ø": "O", "Đ": "D", "Ł": "L", "Þ": "TH", "Ð": "D", "ẞ": "SS" };
  // (a browser without String.prototype.normalize: the accented capitals of Spanish, Portuguese, French, German;
  // Ñ among them: N in an English grid — a Spanish one splits on Ñ before it gets here and keeps it)
  var PLAIN = {};
  [["A", "ÀÁÂÃÄÅĀĂĄ"], ["C", "ÇĆĈĊČ"], ["E", "ÈÉÊËĒĔĖĘĚ"], ["I", "ÌÍÎÏĨĪĬĮİ"], ["N", "ÑŃŅŇ"], ["O", "ÒÓÔÕÖŌŎŐ"],
   ["U", "ÙÚÛÜŨŪŬŮŰŲ"], ["Y", "ÝŸŶ"], ["S", "ŚŜŞŠ"], ["Z", "ŹŻŽ"], ["G", "ĜĞĠĢ"]].forEach(function (p) {
    for (var i = 0; i < p[1].length; i++) PLAIN[p[1].charAt(i)] = p[0];
  });

  /* ------------------------------------------------------------------ values */
  function isMap(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function isStr(v) { return typeof v === "string"; }
  function isNum(v) { return typeof v === "number" && isFinite(v); }
  function has(o, k) { return !!o && Object.prototype.hasOwnProperty.call(o, k); }
  function copy(v) { return v === undefined ? undefined : JSON.parse(JSON.stringify(v)); }
  function r3(n) { return Math.round(n * 1000) / 1000; }
  /** n kept between lo and hi (NaN → lo). */
  function clamp(n, lo, hi) {
    if (!(n === n)) return lo;
    return n < lo ? lo : n > hi ? hi : n;
  }
  /** A string as it is, a number as its digits, anything else "". */
  function str(v) { return isStr(v) ? v : isNum(v) ? String(v) : ""; }
  /** A number from a number or a numeric string ("12", " 4 ", "-1.5"); NaN for anything else. */
  function num(v) {
    if (isNum(v)) return v;
    if (isStr(v) && /^\s*-?\d+(?:\.\d+)?\s*$/.test(v)) return parseFloat(v);
    return NaN;
  }
  /** A whole number from lo to hi (rounded, clamped); dflt when v is no number at all. */
  function int(v, lo, hi, dflt) {
    var n = num(v);
    if (!isFinite(n)) return dflt;
    return clamp(Math.round(n), lo, hi);
  }
  /** A switch's value: true / false (also "true" / "false", "1" / "0", 1 / 0); dflt for anything else. */
  function bool(v, dflt) {
    if (v === true || v === 1 || v === "true" || v === "1") return true;
    if (v === false || v === 0 || v === "false" || v === "0") return false;
    return dflt;
  }
  /** v when it is one of the list's values, else dflt. */
  function oneOf(v, list, dflt) { return Array.isArray(list) && list.indexOf(v) >= 0 ? v : dflt; }
  /** Without a half of a surrogate pair (one cut at the end, or pasted alone): encodeURIComponent throws on one. */
  function wellFormed(s) {
    var out = "";
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      if (c >= 0xd800 && c <= 0xdbff) {
        var d = i + 1 < s.length ? s.charCodeAt(i + 1) : 0;
        if (d >= 0xdc00 && d <= 0xdfff) { out += s.charAt(i) + s.charAt(i + 1); i++; }
      } else if (c < 0xdc00 || c > 0xdfff) out += s.charAt(i);
    }
    return out;
  }
  /** Typed words, safe to keep and show: control characters → a space (line breaks too, unless `lines`), at most
   *  `max` characters (no max: all of them), never half of an emoji. */
  function text(v, max, lines) {
    var s = str(v);
    s = lines ? s.replace(/\r\n?/g, "\n").replace(/[\u0000-\u0009\u000b-\u001f\u007f]+/g, " ")
              : s.replace(/[\u0000-\u001f\u007f]+/g, " ");
    if (isNum(max) && max >= 0 && s.length > max) s = s.slice(0, Math.floor(max));
    return wellFormed(s);
  }
  /** "{n} of {total}" filled in from vars; a {name} without a value stays. */
  function fmt(tpl, vars) {
    return str(tpl).replace(/\{(\w+)\}/g, function (m, k) {
      return vars && has(vars, k) && vars[k] != null ? String(vars[k]) : m;
    });
  }

  /* ------------------------------------------------------------------ chance */
  /** A uint32 seed from a number or a word (FNV-1a). */
  function seedOf(v) {
    if (isNum(v)) return Math.floor(Math.abs(v)) >>> 0;
    if (isStr(v) && v) {
      var h = 2166136261;
      for (var i = 0; i < v.length; i++) h = Math.imul(h ^ v.charCodeAt(i), 16777619);
      return h >>> 0;
    }
    return 0;
  }
  /** mulberry32: a small seeded generator → a function giving numbers in [0, 1). The same seed, the same numbers. */
  function rng(seed) {
    var a = seedOf(seed);
    return function () {
      a = (a + 0x6d2b79f5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  /** One number of rand in [0, 1) — a broken rand's value as its fraction, junk as 0. */
  function unit(rand) {
    var x = Number(typeof rand === "function" ? rand() : Math.random());
    if (!isFinite(x)) return 0;
    x = Math.abs(x) % 1;
    return x;
  }
  /** The seed of "<code>:<part>:<part>…" (sheet 3 of game K7Q2: subSeed("K7Q2", 3)). */
  function subSeed(code) {
    var parts = [str(code)];
    for (var i = 1; i < arguments.length; i++) parts.push(str(arguments[i]));
    return seedOf(parts.join(":"));
  }
  /** A new array: arr's items in a random order (Fisher–Yates over a copy). */
  function shuffle(arr, rand) {
    var a = Array.isArray(arr) ? arr.slice() : [];
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(unit(rand) * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  /** n different items of arr, in the order drawn (a partial Fisher–Yates over a copy). */
  function sample(arr, n, rand) {
    var a = Array.isArray(arr) ? arr.slice() : [];
    var k = clamp(Math.floor(num(n)), 0, a.length);
    for (var i = 0; i < k; i++) {
      var j = i + Math.floor(unit(rand) * (a.length - i));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a.slice(0, k);
  }
  /** A whole number from lo to hi, both included. */
  function randInt(rand, lo, hi) {
    var a = Math.round(num(lo)), b = Math.round(num(hi));
    if (!isFinite(a)) a = 0;
    if (!isFinite(b)) b = a;
    if (b < a) { var t = a; a = b; b = t; }
    return a + Math.floor(unit(rand) * (b - a + 1));
  }

  /* ------------------------------------------------------------------ the game code */
  /** A new game code: len (4–6, default 4) of ALPHABET, from rand (Math.random when none is given). */
  function newCode(rand, len) {
    var n = clamp(Math.round(isNum(len) ? len : 4), 4, 6);
    var out = "";
    for (var i = 0; i < n; i++) out += ALPHABET.charAt(Math.floor(unit(rand) * ALPHABET.length));
    return out;
  }
  /** The code as typed, uppercase, spaces and dashes out — or "" when it is not one. */
  function cleanCode(v) {
    var c = isStr(v) ? v.replace(/[\s-]+/g, "").toUpperCase() : "";
    return CODE.test(c) ? c : "";
  }

  /* ------------------------------------------------------------------ a fair draw */
  /** A whole number in [0, n), each equally likely, from source() (uint32s): rejection sampling (see the top). */
  function unbiasedIndex(n, source) {
    if (!(isNum(n) && n >= 1 && n <= UINT32 && Math.floor(n) === n)) throw new RangeError("unbiasedIndex: n must be a whole number from 1 to 2^32");
    if (typeof source !== "function") throw new TypeError("unbiasedIndex: no random source");
    if (n === 1) return 0;
    // the largest multiple of n that is ≤ 2^32: a value at or above it is the biased tail
    var limit = UINT32 - (UINT32 % n);
    for (var i = 0; i < TRIES; i++) {
      var x = source();
      if (!(isNum(x) && x >= 0 && x < UINT32 && Math.floor(x) === x)) continue;
      if (x < limit) return x % n;
    }
    throw new Error("unbiasedIndex: the random source gave no usable number");
  }
  /** A uint32 source for unbiasedIndex from crypto (window.crypto; a stub in a test). */
  function uint32From(cryptoLike) {
    return function () {
      var a = new Uint32Array(1);
      cryptoLike.getRandomValues(a);
      return a[0];
    };
  }

  /* ------------------------------------------------------------------ words */
  function stripMarks(s) {
    if (typeof s.normalize === "function") return s.normalize("NFD").replace(/[̀-ͯ]/g, "");
    return s.replace(/[À-ſ]/g, function (c) { return PLAIN[c] || c; });
  }
  /** The letters a puzzle grid gets from a word or a phrase (see the top). */
  function letters(v, lang) {
    var s = str(v);
    if (!s) return "";
    if (typeof s.normalize === "function") s = s.normalize("NFC");
    s = s.toUpperCase().replace(/[ÆŒØĐŁÞÐẞ]/g, function (c) { return FOLD[c]; });
    if (lang === "es") {
      var parts = s.split("Ñ");
      for (var i = 0; i < parts.length; i++) parts[i] = stripMarks(parts[i]).replace(/[^A-Z]+/g, "");
      return parts.join("Ñ");
    }
    return stripMarks(s).replace(/[^A-Z]+/g, "");
  }

  /* ------------------------------------------------------------------ paper */
  /** The printed page in inches: its size, the margin and the area inside it (see the top). */
  function sheetBox(paper, orient, margin) {
    var p = has(PAPERS, paper) ? paper : "letter";
    var o = orient === "landscape" ? "landscape" : "portrait";
    var m = num(margin);
    m = isFinite(m) ? clamp(m, 0, MARGIN_MAX) : MARGIN;
    var d = PAPERS[p], land = o === "landscape";
    var page = { w: land ? d.h : d.w, h: land ? d.w : d.h };
    return {
      paper: p, orient: o, size: (p === "a4" ? "A4" : "letter") + " " + o, page: page, margin: r3(m),
      area: { w: r3(page.w - 2 * m), h: r3(page.h - 2 * m) },
    };
  }

  /* ------------------------------------------------------------------ the link */
  // (a key that is a name of Object.prototype would reach the object's prototype — "__proto__" — or shadow one of
  // its methods: never a setting)
  function okKey(k) { return HASH_KEY.test(k) && k !== "prototype" && !(k in Object.prototype); }
  function scalar(v) {
    if (v === true) return "1";
    if (v === false) return "0";
    return str(v);
  }
  function enc(v) { return encodeURIComponent(wellFormed(scalar(v))); }
  function dec(s) { try { return decodeURIComponent(s); } catch (e) { return null; } }
  /** A game's settings as an address #hash (see the top). */
  function encodeHash(obj) {
    if (!isMap(obj)) return "";
    var parts = [];
    Object.keys(obj).forEach(function (k) {
      var v = obj[k];
      if (!okKey(k) || v === undefined || v === null || isMap(v)) return;
      if (Array.isArray(v)) {
        parts.push(k + "=" + v.slice(0, LIST_MAX).map(enc).join(","));
        return;
      }
      parts.push(k + "=" + enc(v));
    });
    return parts.length ? "#" + parts.join("&") : "";
  }
  /** An address #hash (or the whole address) as { key: string | [strings] } — strict, safe, never throws. */
  function decodeHash(hash) {
    var out = {};
    try {
      var h = str(hash);
      var at = h.indexOf("#");
      if (at >= 0) h = h.slice(at + 1);
      if (!h || h.length > HASH_MAX) return out;
      var keys = 0;
      h.split("&").forEach(function (part) {
        var eq = part.indexOf("=");
        if (eq < 1) return;
        var k = part.slice(0, eq);
        if (!okKey(k)) return;
        if (!has(out, k) && keys >= HASH_KEYS) return;
        var raw = part.slice(eq + 1).replace(/\+/g, " "), v;
        if (raw.indexOf(",") >= 0) {
          var bits = raw.split(",").slice(0, LIST_MAX);
          v = [];
          for (var i = 0; i < bits.length; i++) {
            var d = dec(bits[i]);
            if (d === null) return;
            v.push(d);
          }
        } else {
          v = dec(raw);
          if (v === null) return;
        }
        if (!has(out, k)) keys++;
        out[k] = v;
      });
    } catch (e) {
      return {};
    }
    return out;
  }
  /** A decoded value as a list: a list as it is (its strings), a non-empty string as [it], else []. */
  function list(v) {
    if (Array.isArray(v)) return v.filter(isStr);
    return isStr(v) && v !== "" ? [v] : [];
  }

  /* ------------------------------------------------------------------ the module */
  root.GVGames = {
    VERSION: VERSION, LANGS: LANGS.slice(), ALPHABET: ALPHABET, PAPERS: copy(PAPERS), ORIENTS: ORIENTS.slice(),
    MARGIN: MARGIN, MIN_PT: MIN_PT, HASH_MAX: HASH_MAX, HASH_KEYS: HASH_KEYS, LIST_MAX: LIST_MAX, TRIES: TRIES,
    // chance (seeded) and the game code
    seedOf: seedOf, rng: rng, subSeed: subSeed, shuffle: shuffle, sample: sample, randInt: randInt,
    newCode: newCode, cleanCode: cleanCode,
    // a fair draw
    unbiasedIndex: unbiasedIndex, uint32From: uint32From,
    // words, paper
    letters: letters, fmt: fmt, text: text, sheetBox: sheetBox,
    // the link
    encodeHash: encodeHash, decodeHash: decodeHash, list: list,
    // values
    clamp: clamp, str: str, num: num, int: int, bool: bool, oneOf: oneOf, isMap: isMap,
  };
})(typeof window !== "undefined" ? window : globalThis);
