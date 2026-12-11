/* NETA 65 Grapevine / La Viña — search kit + /search/ page.
   ------------------------------------------------------------------
   GV.searchKit: small helpers around MiniSearch (vendored at
   /assets/vendor/minisearch.js), shared with /assets/js/library.js:
     - accent- and case-insensitive terms ("catálogo" = "catalogo"), except that ñ is
       a letter of its own: "año" never finds "anónimo"; typed without its tilde a
       word still finds the ñ one ("vina" finds "Viña", "ano" finds "año")
     - English + Spanish stop words ignored (so "libro de trabajo" works)
     - prefix + light fuzzy matching; AND first, falls back to OR ("partial"); a word's other number where those
       can't reach it ("assemblies" finds "assembly", "veces" finds "vez": numberForms)
     - AA's own words in the other language too (BILINGUAL: "sobriety" also finds
       "sobriedad", "padrino" finds "sponsor" — those words exactly, or in the plural: no
       prefix or fuzzy matching on them); those matches come after the others
     - highlight(text, terms) → safe HTML with <mark> around matches
     - fetchJson(url, opts): an index's JSON; a server that doesn't answer within 20 s counts as failed
     - siteIndex(items): the /search/ page's MiniSearch index of /search-index.json's entries (fields, weights, ranking)
   The /search/ page part only runs when #site-search exists. Its search box sits in the
   block below the hero; #ss-layout (type filters + results) shows only while there is a
   query, #ss-start (tips + browse) only while there is none. A visit that ARRIVES with ?q=
   gets that state before the first paint (the small script after #site-search in search.njk
   sets the `hidden` attributes of run()'s query state — and shows the type filters early, which
   run() does only once results exist; load() hides them again if the index fails), so the page
   doesn't jump when this runs.
   No build step, no dependencies besides MiniSearch. */
(function () {
  "use strict";
  var GV = (window.GV = window.GV || {});

  /* ================================================================ */
  /*  Search kit                                                        */
  /* ================================================================ */
  var STOP = {};
  ("a an and are as at be by for from in is it of on or the to with " +
    "al con de del el en es la las lo los o para por que se su sus un una uno y e")
    .split(" ").forEach(function (w) { STOP[w] = 1; });

  /* Unicode classes in a regular expression (\p{…}) are missing in some older browsers, where one written out
     would stop this whole file: each is made inside try, with a plainer stand-in (Latin letters, the usual
     accents and punctuation) where the browser can't. */
  function re(src, flags, plain) { try { return new RegExp(src, flags); } catch (e) { return plain; } }
  var MARKS = re("\\p{M}", "gu", /[\u0300-\u036f]/g);
  var WORDCH = re("[\\p{L}\\p{N}]", "u", /[0-9A-Za-z\u00aa\u00b5\u00ba\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f]/);
  var SPLIT = re("[\\s\\p{P}]+", "u", /[\s!-\/:-@\[-`{-~\u00a1\u00ab\u00b7\u00bb\u00bf\u2010-\u2027\u2030-\u205e]+/);

  // Lower case, accents off — but ñ stays ñ: n and its tilde are put back together before the other marks go.
  function norm(s) {
    s = String(s == null ? "" : s);
    if (s.normalize) s = s.normalize("NFD");
    return s.replace(/n\u0303/g, "\u00f1").replace(/N\u0303/g, "\u00d1").replace(MARKS, "").toLowerCase();
  }
  // The same word typed without the tilde ("ano" for "año")
  function plainN(t) { return t.replace(/\u00f1/g, "n"); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function processTerm(term) { var t = norm(term); return !t || STOP[t] ? null : t; }
  function processTermKeep(term) { var t = norm(term); return t || null; }
  // Indexing: a word with ñ goes in under both spellings, so a query typed without the tilde still finds it; a
  // query keeps the spelling it was typed with (processTerm): "año" finds "año" and "años", never "anónimo".
  function indexTerm(term) {
    var t = processTerm(term);
    if (!t) return null;
    var p = plainN(t);
    return p === t ? t : [t, p];
  }

  /* ---------- AA's words in the other language ----------
     A search on an English page for "sponsor" also finds the Spanish stories about a "padrino", and one for
     "reunión" finds the English "meeting" pages. Each line: English | Spanish, several words for one thing with
     "/" (a phrase of up to four words). A word typed in the plural is found too ("meetings", "reuniones").
     The other language's words are looked for as written here or in the plural, nothing near them (exactForms):
     a form of a word that matters ("woman", "recovered", "bebía", "sponsorship") is a word of its own on its line.
     Such matches rank after the ones on the words typed (ALT_BOOST, then ranked()). */
  var BILINGUAL = [
    "sobriety|sobriedad", "sober|sobrio/sobria", "meeting|reunión/junta", "sponsor/sponsored/sponsorship|padrino/madrina",
    "sponsorship|apadrinamiento", "sponsee|ahijado/ahijada", "service|servicio", "general service|servicios generales",
    "step|paso", "tradition|tradición", "concept|concepto", "home group|grupo base", "group|grupo",
    "big book|libro grande", "newcomer|recién llegado/recién llegada/principiante", "alcoholic|alcohólico/alcohólica",
    "alcoholism|alcoholismo", "drinking/drink|beber/bebida/bebía/bebido", "recovery/recovered/recover|recuperación/recuperado/recuperada",
    "unity|unidad", "fellowship|comunidad/compañerismo", "higher power|poder superior", "god|dios", "prayer|oración",
    "meditation|meditación", "serenity|serenidad", "anonymity|anonimato", "anonymous|anónimo/anónima/anónimos",
    "story/testimony|historia/testimonio", "magazine|revista", "literature|literatura", "pamphlet|folleto", "book|libro",
    "convention|convención", "assembly|asamblea", "district|distrito", "delegate|delegado/delegada",
    "intergroup|intergrupo", "central office|oficina central", "gsr/general service representative|rsg/representante de servicios generales",
    "gvr/grapevine representative|rlv/representante de la viña", "hope|esperanza", "gratitude|gratitud",
    "honesty/honest|honestidad/honesto/honesta", "humility|humildad", "relapse/relapsed|recaída/recaía", "amends|enmiendas/enmienda/reparaciones",
    "inventory|inventario", "anniversary|aniversario", "resentment|resentimiento", "spirituality/spiritual/spiritually|espiritualidad/espiritual",
    "women/woman|mujeres/mujer", "young people/youth|jóvenes/joven", "corrections/prison|correccionales/cárcel/prisión",
    "workshop|taller", "subscription|suscripción", "one day at a time|un día a la vez",
    // (round 37: the site's own things — the booth display, flyers, presentations, issues, the month toolkits, the FAQ,
    // a cancelled event, the workshops' kinds and the orientation)
    "booth|exhibidor/pantalla", "flyer|volante/folleto", "presentation|presentación", "issue|número/edición", "toolkit|kit",
    "faq|preguntas frecuentes", "cancelled/canceled|cancelado/cancelada", "recording|grabación", "writing|escritura",
    "orientation|orientación",
    // (round 46: the General Service Conference's documents — the Documents page's type "77th General Service Conference")
    "conference|conferencia", "gsc|csg",
  ];
  var ALT_BOOST = 0.5;
  // A flyer's rank on any other word than these (kit.siteIndex): below the event it is the flyer of
  var FLYER_TERM = /^(?:flyers?|volantes?|folletos?)$/, FLYER_RANK = 0.5;
  // (round 37's fixer) A month or a day of the month, in either language ("december", "dic", "19"): an event still to
  // come ranks well up on it (DATE_RANK) — "december" lists December's events before the many posts and articles that
  // name the month in their titles, "march 19" the Spring Assembly before a year of covers. And an entry that is the
  // place to go itself (`pr`: a weekly open meeting's section — when and how to join) ranks above the many dated
  // recordings that share its title's words (PRIME_RANK).
  var DATE_TERM = /^(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|ene(?:ro)?|febrero|marzo|abr(?:il)?|mayo|jun(?:io)?|jul(?:io)?|ago(?:sto)?|septiembre|setiembre|octubre|noviembre|dic(?:iembre)?|\d{1,2})$/;
  var DATE_RANK = 10, PRIME_RANK = 1.8;
  function wordsOf(s) { return String(s || "").split(SPLIT).map(processTerm).filter(Boolean); }
  var DICT = null; // "<words, ñ as n>" → [the other language's phrases, each a list of words]
  function dict() {
    if (DICT) return DICT;
    DICT = {};
    BILINGUAL.forEach(function (line) {
      var sides = line.split("|").map(function (side) { return side.split("/").map(wordsOf).filter(function (w) { return w.length; }); });
      [0, 1].forEach(function (i) {
        sides[i].forEach(function (ws) {
          var key = plainN(ws.join(" "));
          var alts = sides[1 - i].filter(function (a) { return plainN(a.join(" ")) !== key; });
          if (alts.length) DICT[key] = (DICT[key] || []).concat(alts);
        });
      });
    });
    return DICT;
  }
  /* A word's other number where prefix and light fuzzy matching can't reach it (since round 37): a plural in -ies and
     its singular in -y ("assemblies" ↔ "assembly", "stories" ↔ "story": three letters apart, and "assembly" is no
     start of "assemblies"), a Spanish plural in -ces and its singular in -z ("veces" ↔ "vez", "luces" ↔ "luz"). A
     guess that is no word ("series" → "sery", "places" → "plaz") finds nothing: these forms are looked for exactly. */
  function numberForms(w) {
    var out = [];
    if (w.length > 4 && /[^aeiou]ies$/.test(w)) out.push(w.slice(0, -3) + "y");
    else if (w.length > 3 && /[^aeiou]y$/.test(w)) out.push(w.slice(0, -1) + "ies");
    if (w.length > 4 && /ces$/.test(w)) out.push(w.slice(0, -3) + "z");
    else if (w.length > 2 && /z$/.test(w)) out.push(w.slice(0, -1) + "ces");
    return out;
  }
  // A word as typed, then without a plural's -s or -es ("meetings" → "meeting", "reuniones" → "reunion"), then in its
  // other number (numberForms: "assemblies" → "assembly", "veces" → "vez")
  function forms(w) {
    w = plainN(w);
    var out = [w];
    if (w.length > 3 && /s$/.test(w)) out.push(w.slice(0, -1));
    if (w.length > 4 && /es$/.test(w)) out.push(w.slice(0, -2));
    numberForms(w).forEach(function (f) { if (out.indexOf(f) === -1) out.push(f); });
    return out;
  }
  // The dictionary's phrase for these words (in any of their forms) → its other-language phrases, or null
  function lookup(ws) {
    var d = dict(), keys = [""];
    ws.forEach(function (w) {
      var next = [];
      keys.forEach(function (k) { forms(w).forEach(function (f) { next.push(k ? k + " " + f : f); }); });
      keys = next;
    });
    for (var i = 0; i < keys.length; i++) if (Object.prototype.hasOwnProperty.call(d, keys[i])) return d[keys[i]];
    return null;
  }
  /* A query's words in groups: AA's words (and phrases, the longest first) with the other language's for them, and a
     word on its own with its other number (numberForms: `vars`, looked for exactly; a match on one counts as on the
     word typed). null when none of its words is one of them or has another number (then the query runs as it is). */
  function expand(q) {
    var words = wordsOf(q), groups = [], any = false;
    for (var i = 0, n; i < words.length; i += n) {
      var alts = null;
      for (n = Math.min(4, words.length - i); n > 0; n--) if ((alts = lookup(words.slice(i, i + n)))) break;
      if (!alts) n = 1;
      var vars = n === 1 ? numberForms(words[i]) : [];
      var g = { words: words.slice(i, i + n), alts: alts || [] };
      if (vars.length) g.vars = vars;
      groups.push(g);
      if (alts || vars.length) any = true;
    }
    return any ? { words: words, groups: groups } : null;
  }
  /* An other-language word as the dictionary writes it, or in the plural (-s, -es; -ies for a -y: "stories",
     "pasos", "reuniones") — never as the start of a longer word or a near spelling: the visitor didn't type it and
     couldn't tell why "cartel" (for "cárcel"), the name "Marina" (for "madrina") or "history" (for "historia")
     matched. (The words typed keep the prefix and light fuzzy matching.) */
  function exactForms(w) {
    var out = [w, w + "s", w + "es"];
    if (/[^aeiou]y$/.test(w)) out.push(w.slice(0, -1) + "ies");
    if (/z$/.test(w)) out.push(w.slice(0, -1) + "ces");
    return { combineWith: "OR", queries: out };
  }
  // The query for MiniSearch: every group must match (combine: AND, or OR for "partial") — a group by its own
  // words (or a word's other number, exactly: vars) or by one of its other-language phrases (each word exactly:
  // exactForms), which counts for less (ALT_BOOST)
  function treeOf(ex, combine) {
    var lower = function () { return ALT_BOOST; };
    return {
      combineWith: combine,
      queries: ex.groups.map(function (g) {
        var own = g.words.join(" ");
        if (g.vars && g.vars.length) own = { combineWith: "OR", queries: [own, { combineWith: "OR", queries: g.vars, prefix: false, fuzzy: false }] };
        if (!g.alts.length) return own;
        return {
          combineWith: "OR",
          queries: [{ combineWith: "AND", queries: [own] }].concat(g.alts.map(function (a) {
            return { combineWith: "AND", queries: a.map(exactForms), prefix: false, fuzzy: false, boostTerm: lower };
          })),
        };
      }),
    };
  }
  // The matches on the words typed (or their other number) first, then the ones found only through the other
  // language's words (alt: true)
  function ranked(hits, ex) {
    var typed = {}, own = [], other = [];
    ex.words.forEach(function (w) { typed[w] = 1; });
    ex.groups.forEach(function (g) { (g.vars || []).forEach(function (w) { typed[w] = 1; }); });
    hits.forEach(function (h) {
      if ((h.queryTerms || []).some(function (t) { return typed[t]; })) own.push(h);
      else { h.alt = true; other.push(h); }
    });
    return own.concat(other);
  }

  /* The search indexes (this page's /search-index.json, the Documents page's /library-index.json) as JSON — with a time limit
     on the wait for the server's ANSWER only. A stalled connection must not leave "Loading…" on screen forever (it did:
     no limit at all, and Search's `loading` stayed true, so typing again or Retry did nothing): when the response's
     headers haven't come within HEAD_TIMEOUT the request is given up, the promise rejects and the page shows its error
     box with Retry. The download itself is never timed: an index is ~200 KB compressed, which a slow but working phone
     connection (2G / EDGE, under ~10 KB/s) needs more than 20 s to bring — cutting the whole download off would turn
     "slow" into "never" (the reasoning of NAV_GIVEUP in sw-core.js: fetch() settles when the headers arrive; media.js
     can time its far smaller list whole). A browser without AbortController keeps waiting, as before. Only `ok` and
     json() of the response are used. */
  var HEAD_TIMEOUT = 20000;
  function fetchJson(url, opts) {
    var ctrl = typeof window.AbortController === "function" ? new window.AbortController() : null;
    var timer = ctrl ? setTimeout(function () { ctrl.abort(); }, HEAD_TIMEOUT) : 0;
    return fetch(url, ctrl ? Object.assign({}, opts, { signal: ctrl.signal }) : opts).then(function (r) {
      clearTimeout(timer);   // the server answered: from here the download takes as long as it takes
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    }, function (e) {
      clearTimeout(timer);
      throw e;
    });
  }

  var kit = {
    norm: norm,
    esc: esc,
    processTerm: processTerm,
    expand: expand,
    fetchJson: fetchJson,

    /* Create a MiniSearch index. fields: ["t","o",…]; boost: {t: 3, …} */
    create: function (fields, boost, extra) {
      if (typeof window.MiniSearch !== "function") throw new Error("MiniSearch not loaded");
      var opts = Object.assign({
        idField: "id",
        fields: fields,
        storeFields: [],
        searchOptions: {
          boost: boost || {},
          combineWith: "AND",
          prefix: function (term) { return term.length > 1; },
          fuzzy: function (term) { return term.length > 4 ? 0.2 : false; },
        },
      }, extra || {});
      // (always these two: indexing keeps both spellings of a ñ word, a query only its own — see indexTerm)
      opts.processTerm = indexTerm;
      opts.searchOptions = Object.assign({}, opts.searchOptions, { processTerm: processTerm });
      return new window.MiniSearch(opts);
    },

    /* The /search/ page's index of /search-index.json's entries (items, in their order: an entry's id is its place in
       the list) — its fields and their weights (a story's byline `a` too: a writer or a city finds their stories) and
       its ranking (boostDocument): the site's pages first; then a gentle boost for recent content; a PDF no page links
       to any more, a past or cancelled event and a past event's flyer ("z") and a year of magazine covers ("lw": its
       keywords name every month) rank lower; an event still to come ranks higher on a month or a day (DATE_TERM,
       DATE_RANK), a weekly open meeting's section above its recordings (`pr`, PRIME_RANK). So does a flyer rank lower
       (FLYER_RANK), on every word but "flyer" / "volante"
       (FLYER_TERM, the word as the index has it): a flyer repeats its event's title in a short entry, and would come
       before the event, its presentation and its section — "writing workshop" lists the next workshop first, while
       "volante" still lists the flyers first. The page's load() and the tests (tests/test_r37_search.py) build it the
       same way. */
    siteIndex: function (items) {
      var boost = { t: 3, o: 2, x: 1.3, s: 0.8, a: 1.3 };
      var ms = kit.create(["t", "o", "x", "s", "a"], boost, {
        storeFields: ["k", "d", "z", "lw", "pr"],
        searchOptions: {
          boost: boost,
          combineWith: "AND",
          prefix: function (term) { return term.length > 1; },
          fuzzy: function (term) { return term.length > 4 ? 0.2 : false; },
          boostDocument: function (id, term, stored) {
            if (!stored) return 1;
            if (stored.k === "page") return 1.6;
            var z = (stored.z ? 0.6 : 1) * (stored.lw ? 0.7 : 1) * (stored.pr ? PRIME_RANK : 1)
              * (stored.k === "flyer" && !FLYER_TERM.test(term) ? FLYER_RANK : 1);
            if (!stored.d) return z;
            var age = (Date.now() - new Date(stored.d + "T12:00:00Z").getTime()) / 864e5;
            if (age < 0 && stored.k === "event" && !stored.z && DATE_TERM.test(term)) z *= DATE_RANK;
            return z * (age < 0 ? 1.05 : 1 + 0.25 * Math.max(0, 1 - age / 730));
          },
        },
      });
      ms.addAll((items || []).map(function (e, i) {
        return { id: i, t: e.t, o: e.o || "", x: e.x || "", s: e.s || "", a: e.a || "", k: e.k, d: e.d || "", z: e.z ? 1 : 0, lw: e.lw ? 1 : 0, pr: e.pr ? 1 : 0 };
      }));
      return ms;
    },

    /* Run a query. Returns {hits:[{id,score,terms,queryTerms,alt}], partial:bool} — alt: found only through
       the other language's words (they come last). */
    search: function (ms, q, opts) {
      q = String(q || "").trim();
      if (!q) return { hits: [], partial: false };
      opts = opts || {};
      // Query made only of stop words ("la", "the") → search them literally.
      var keep = !q.split(SPLIT).some(function (w) { return processTerm(w); });
      var base = keep ? { processTerm: processTermKeep } : {};
      var ex = keep ? null : expand(q);
      var run = function (or) {
        var o = Object.assign({}, opts, base, or ? { combineWith: "OR" } : {});
        return ex ? ranked(ms.search(treeOf(ex, o.combineWith || "AND"), o), ex) : ms.search(q, o);
      };
      var hits = run(false);
      var partial = false;
      if (!hits.length && /\s/.test(q)) {
        hits = run(true);
        partial = hits.length > 0;
      }
      return { hits: hits, partial: partial };
    },

    /* "Did you mean …?" — best fuzzy suggestion that differs from the query. A word with ñ is in the index
       under both spellings (indexTerm): it is suggested once, with its ñ ("español", not "español espanol"). */
    suggest: function (ms, q) {
      try {
        var s = ms.autoSuggest(q, { fuzzy: 0.34, prefix: false, combineWith: "AND" });
        var nq = norm(q).trim();
        for (var i = 0; i < s.length && i < 5; i++) {
          var ws = s[i].suggestion.split(" "), enye = {};
          ws.forEach(function (w) { if (plainN(w) !== w) enye[plainN(w)] = 1; });
          var one = ws.filter(function (w, k) { return !enye[w] && ws.indexOf(w) === k; }).join(" ");
          if (norm(one) !== nq) return one;
        }
      } catch (e) {}
      return "";
    },

    /* Escape text and wrap every word that STARTS with one of `terms`
       (already normalized index terms) in <mark>. Accent-insensitive; a term
       without ñ marks the ñ word too (the index's "ano" for "Año"). */
    highlight: function (text, terms) {
      text = String(text == null ? "" : text);
      if (text.normalize) text = text.normalize("NFC");
      if (!text || !terms || !terms.length) return esc(text);
      var ns = "", st = [], en = [], pos = 0;
      for (var ch of text) {
        var n = norm(ch);
        for (var k = 0; k < n.length; k++) { ns += n[k]; st.push(pos); en.push(pos + ch.length); }
        pos += ch.length;
      }
      var np = plainN(ns); // (one letter for one: the positions stay the same)
      var ranges = [];
      terms.forEach(function (t) {
        if (!t || t.length < 1) return;
        var hay = t.indexOf("\u00f1") === -1 ? np : ns;
        var from = 0, idx;
        while ((idx = hay.indexOf(t, from)) !== -1) {
          if (idx === 0 || !WORDCH.test(ns[idx - 1])) ranges.push([st[idx], en[idx + t.length - 1]]);
          from = idx + t.length;
        }
      });
      if (!ranges.length) return esc(text);
      ranges.sort(function (a, b) { return a[0] - b[0]; });
      var out = "", last = 0, merged = [];
      ranges.forEach(function (r) {
        var m = merged[merged.length - 1];
        if (m && r[0] <= m[1]) m[1] = Math.max(m[1], r[1]); else merged.push([r[0], r[1]]);
      });
      merged.forEach(function (r) { out += esc(text.slice(last, r[0])) + "<mark>" + esc(text.slice(r[0], r[1])) + "</mark>"; last = r[1]; });
      return out + esc(text.slice(last));
    },

    /* "2026-09-01" → "September 2026" / "Sep 1, 2026" in the page language. */
    fmtYmd: function (ymd, style) {
      if (!ymd) return "";
      var d = new Date(String(ymd).slice(0, 10) + "T12:00:00Z");
      if (isNaN(d)) return "";
      var opts = style === "month" ? { month: "long", year: "numeric" } : style === "long" ? { month: "long", day: "numeric", year: "numeric" } : { month: "short", day: "numeric", year: "numeric" };
      var s = GV.fmtDate ? GV.fmtDate(d, opts) : d.toDateString();
      return GV.lang === "es" ? s.charAt(0).toUpperCase() + s.slice(1) : s;
    },

    /* Base-path-safe URL for internal paths ("/es/documents/"); web links unchanged;
       anything else (javascript:, data:, …) becomes "#". */
    href: function (u) {
      u = String(u || "");
      if (/^\/(?!\/)/.test(u)) return GV.url ? GV.url(u) : u;
      return /^https?:\/\//i.test(u) ? u : "#";
    },

    icons: function (templateId) {
      var map = {}, tpl = document.getElementById(templateId);
      if (tpl && tpl.content) [].forEach.call(tpl.content.querySelectorAll("[data-icon]"), function (el) { map[el.getAttribute("data-icon")] = el.innerHTML.trim(); });
      return function (name, cls) {
        var svg = map[name] || map["file-text"] || "";
        return cls ? svg.replace(/class="icon [^"]*"/, 'class="icon ' + cls + '"') : svg;
      };
    },

    debounce: function (fn, ms) {
      var t;
      return function () { var a = arguments, self = this; clearTimeout(t); t = setTimeout(function () { fn.apply(self, a); }, ms); };
    },

    fill: function (tpl, vars) { return String(tpl || "").replace(/\{(\w+)\}/g, function (m, k) { return vars && vars[k] != null ? vars[k] : m; }); },

    /* "/" focuses the given input unless the user is typing somewhere. */
    slashFocus: function (input) {
      document.addEventListener("keydown", function (e) {
        if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey) return;
        var el = document.activeElement, tag = el && el.tagName;
        if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (el && el.isContentEditable)) return;
        e.preventDefault();
        input.focus();
        input.select();
      });
    },
  };
  GV.searchKit = kit;

  /* ================================================================ */
  /*  /search/ page                                                     */
  /* ================================================================ */
  function initSearchPage() {
    var root = document.getElementById("site-search");
    var cfgEl = document.getElementById("ss-config");
    if (!root || !cfgEl) return;
    var CFG = JSON.parse(cfgEl.textContent);
    var S = CFG.s;
    var $ = function (id) { return document.getElementById(id); };
    var input = $("ss-q"), form = $("ss-form"), clearBtn = $("ss-clear");
    var statusEl = $("ss-status"), list = $("ss-results"), moreBtn = $("ss-more");
    var jumpWrap = $("ss-jump-wrap"), jumpEl = $("ss-jump"), kindsWrap = $("ss-kinds-wrap");
    var startEl = $("ss-start"), noneEl = $("ss-none"), partialEl = $("ss-partial"), errorEl = $("ss-error"), loadingEl = $("ss-loading");
    var didEl = $("ss-did"), noneKindEl = $("ss-none-kind"), layoutEl = $("ss-layout");
    // "See all N pages" under the jump links (search.njk; a page without it: nothing to show)
    var jumpMore = $("ss-jump-more"), jumpMoreBtn = jumpMore && jumpMore.querySelector("button");
    var chips = [].slice.call(root.querySelectorAll("[data-kind]"));
    var icon = kit.icons("ss-icons");
    var numFmt = null;
    try { numFmt = new Intl.NumberFormat(CFG.locale || (CFG.lang === "es" ? "es-US" : "en-US")); } catch (e) {}
    function num(n) { return numFmt ? numFmt.format(Number(n) || 0) : String(n); }

    // Each kind's filter (an unknown kind: "committee") and icon (search.njk ss-icons has them all). Since round 37: a
    // page's section and a month toolkit are pages, a presentation and a flyer documents, an issue the magazines'.
    var GROUP = { page: "pages", section: "pages", month: "pages", article: "articles", topic: "articles", issue: "articles",
      pdf: "docs", document: "docs", slides: "docs", form: "docs", presentation: "docs", flyer: "docs",
      episode: "podcasts", video: "videos", video_file: "videos", post: "instagram",
      album: "committee", photo: "committee", announcement: "committee", event: "committee", meeting: "committee" };
    var KIND_ICON = { article: "book-open", topic: "pen-line", pdf: "file-text", document: "file-text", slides: "presentation", form: "file-pen-line",
      episode: "headphones", video: "circle-play", video_file: "circle-play", post: "instagram", album: "images", announcement: "megaphone",
      event: "calendar-days", meeting: "video", page: "file-text", section: "bookmark", month: "calendar-range",
      presentation: "presentation", issue: "newspaper", flyer: "megaphone" };
    var PAGE = 20;

    var state = { q: "", kind: "all", shown: PAGE };
    var items = null, ms = null, loading = false, lastHits = [], lastView = [];

    function tone(e) {
      if (e.src === "lv") return "lv";
      if (e.src === "neta") return "neta";
      if (e.k === "episode" || e.k === "video" || e.k === "post") return "grape";
      return "gv";
    }

    /* ---------- URL state ---------- */
    function readUrl() {
      var p = new URLSearchParams(location.search);
      state.q = p.get("q") || "";
      var k = p.get("type") || "all";
      state.kind = chips.some(function (c) { return c.getAttribute("data-kind") === k; }) ? k : "all";
    }
    function writeUrl() {
      var p = new URLSearchParams();
      if (state.q.trim()) p.set("q", state.q.trim());
      if (state.kind !== "all") p.set("type", state.kind);
      var qs = p.toString();
      try { history.replaceState(null, "", location.pathname + (qs ? "?" + qs : "") + location.hash); } catch (e) {}
    }

    /* ---------- data ---------- */
    // (kit.fetchJson: a server that doesn't answer within 20 s counts as failed → the error box and its Retry, and
    // `loading` is free again — before, a stalled connection kept "Loading the search index…" up for good)
    function load() {
      if (loading || items) return;
      loading = true;
      errorEl.hidden = true;
      if (state.q.trim()) loadingEl.hidden = false;
      kit.fetchJson(kit.href(CFG.index), { credentials: "same-origin" })
        .then(function (json) {
          items = (json.items || []).map(function (e, i) { e._i = i; return e; });
          // (its fields, weights and ranking: kit.siteIndex — an entry's id is its place in the list, e._i)
          ms = kit.siteIndex(items);
          loading = false;
          loadingEl.hidden = true;
          run();
          revealChip();
        })
        .catch(function () {   // (an error, or no answer within 20 s: kit.fetchJson)
          loading = false;
          loadingEl.hidden = true;
          errorEl.hidden = false;
          // the type filters go too (search.njk's first-paint script shows them early for a visit that arrived with
          // ?q=): without an index they would sit beside "Try again" with no counts; run() shows them with results
          kindsWrap.hidden = true;
        });
    }

    /* ---------- rendering ---------- */
    function resultHtml(h) {
      var e = items[h.id], terms = h.terms;
      var ext = !(e.u && e.u.charAt(0) === "/");
      var t = tone(e);
      var img = e.yt ? "https://i.ytimg.com/vi/" + encodeURIComponent(e.yt) + "/mqdefault.jpg" : e.im ? kit.href(e.im) : "";
      var kindLabel = CFG.kinds[e.k] || e.k;
      var ic = (e.k === "page" || e.k === "meeting" || e.k === "section") && e.ic ? e.ic : KIND_ICON[e.k] || "file-text";
      var meta = '<span class="ss-kind">' + icon(ic, "size-3.5") + esc(kindLabel) + "</span>";
      if (e.src && e.src !== "site" && CFG.src[e.src] && CFG.src[e.src] !== kindLabel) meta += "<span>" + esc(CFG.src[e.src]) + "</span>";
      if (e.d && e.k !== "page") meta += '<time datetime="' + esc(e.d) + '">' + esc(kit.fmtYmd(e.d, e.dp === "m" ? "month" : "medium")) + "</time>";
      if (e.l && e.l !== CFG.lang && e.l !== "und") meta += '<span class="badge-muted uppercase" title="' + esc(CFG.langTitle[e.l] || "") + '">' + esc(e.l) + "</span>";
      if (e.n) meta += '<span class="badge-new">' + esc(S.isNew) + "</span>";
      if (e.pw) meta += '<span class="badge-muted" title="' + esc(S.subscriberTitle) + '">' + esc(S.subscriber) + "</span>";
      // e.tb: an event whose details are not final yet (content/events `tentative: true`)
      if (e.tb) meta += '<span class="badge-tbc" title="' + esc(S.tbcHelp) + '">' + icon("calendar-clock", "size-3") + esc(S.tbc) + '<span class="sr-only">: ' + esc(S.tbcHelp) + "</span></span>";
      var host = "";
      if (ext) { try { host = new URL(e.u).hostname.replace(/^www\./, ""); } catch (x) {} }
      return '<li class="ss-result"><a data-nav href="' + esc(kit.href(e.u)) + '"' + (ext ? ' target="_blank" rel="noopener"' : "") + ">" +
        '<span class="ss-thumb' + (img ? " has-img" : "") + '" data-tone="' + t + '" aria-hidden="true">' + icon(ic, "size-5") +
        (img ? '<img src="' + esc(img) + '" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.parentNode.classList.remove(\'has-img\');this.remove()">' : "") + "</span>" +
        '<span class="ss-body" data-tone="' + t + '"><span class="ss-meta">' + meta + "</span>" +
        // Languages: e.tl = the shown title's, when it is an untranslated original in another
        // language; e.ol || e.l = the original title's (e.l alone is the item's own language).
        '<span class="ss-title"' + (e.tl ? ' lang="' + esc(e.tl) + '"' : "") + ">" + kit.highlight(e.t, terms) + "</span>" +
        (e.o ? '<span class="ss-orig"' + (e.ol || e.l ? ' lang="' + esc(e.ol || e.l) + '"' : "") + ">" + kit.highlight(e.o, terms) + "</span>" : "") +
        (e.s ? '<span class="ss-snippet">' + kit.highlight(e.s, terms) + "</span>" : "") +
        (e.m || host || e.a ? '<span class="ss-foot">' +
          (e.a ? '<span class="ss-by">' + icon("pen-line", "size-3") + '<span class="sr-only">' + esc(S.byline) + " </span><span>" + kit.highlight(e.a, terms) + "</span></span>" : "") +
          (host ? '<span class="ss-host">' + esc(host) + " " + icon("arrow-up-right", "size-3") + '<span class="sr-only"> (' + esc(S.external) + ")</span></span>" : "") +
          (e.m ? '<span class="auto-note" title="' + esc(S.autoHelp) + '">' + icon("languages", "size-3") + " " + esc(S.auto) + "</span>" : "") +
          "</span>" : "") +
        "</span></a>" + altLink(e) + "</li>";
    }
    /* A second choice beside the result (never inside its link): an episode, which opens in the site's own
       player, also links to its page at the podcast host (e.u2); a presentation, whose result opens its card on
       /orientation/, also starts it (e.u2: /orientation/?present=<id> — one of our own pages, same tab). */
    function altLink(e) {
      if (e.u2 && /^\/(?!\/)/.test(e.u2)) {
        return '<a class="ss-alt" href="' + esc(kit.href(e.u2)) + '">' + icon("monitor-play", "size-3") + " " +
          esc(e.k === "presentation" ? S.present : S.episodePage) + "</a>";
      }
      if (!e.u2 || !/^https?:\/\//i.test(e.u2)) return "";
      var host = "";
      try { host = new URL(e.u2).hostname.replace(/^www\./, ""); } catch (x) {}
      return '<a class="ss-alt" href="' + esc(kit.href(e.u2)) + '" target="_blank" rel="noopener">' + esc(S.episodePage) +
        (host ? ' <span class="ss-alt-host">· ' + esc(host) + "</span>" : "") + " " + icon("arrow-up-right", "size-3") +
        '<span class="sr-only"> (' + esc(S.external) + ")</span></a>";
    }

    function jumpHtml(h) {
      var e = items[h.id];
      return '<a data-nav href="' + esc(kit.href(e.u)) + '"><span class="ss-jump-icon" aria-hidden="true">' + icon(e.ic || "file-text", "size-[1.1rem]") + "</span>" +
        '<span class="min-w-0"><span class="ss-jump-t">' + kit.highlight(e.t, h.terms) + "</span>" + (e.s ? '<span class="ss-jump-d">' + esc(e.s) + "</span>" : "") + "</span></a>";
    }

    function setStatus(txt) { if (statusEl.textContent !== txt) statusEl.textContent = txt; }

    function run(keepShown) {
      var q = state.q.trim();
      writeUrl();
      clearBtn.hidden = !state.q;
      chips.forEach(function (c) { c.setAttribute("aria-pressed", String(c.getAttribute("data-kind") === state.kind)); });
      if (!q) {
        startEl.hidden = false;
        if (layoutEl) layoutEl.hidden = true;
        [kindsWrap, jumpWrap, jumpMore, noneEl, noneKindEl, partialEl, moreBtn].forEach(function (el) { if (el) el.hidden = true; });
        list.innerHTML = "";
        setStatus("");
        document.title = CFG.title;
        return;
      }
      startEl.hidden = true;
      if (layoutEl) layoutEl.hidden = false;
      document.title = "“" + q + "” · " + CFG.title;
      if (!ms) { load(); loadingEl.hidden = !loading; return; } // index still downloading
      if (!keepShown) state.shown = PAGE;

      var res = kit.search(ms, q);
      lastHits = res.hits;
      var counts = { all: 0 };
      res.hits.forEach(function (h) { var g = GROUP[items[h.id].k] || "committee"; counts[g] = (counts[g] || 0) + 1; counts.all++; });
      chips.forEach(function (c) {
        var k = c.getAttribute("data-kind"), n = counts[k] || 0;
        var el = c.querySelector("[data-n]"); if (el) el.textContent = num(n);
        c.toggleAttribute("data-zero", !n);
      });

      var pages = res.hits.filter(function (h) { return items[h.id].k === "page"; });
      var view = state.kind === "all"
        ? res.hits.filter(function (h) { return items[h.id].k !== "page"; })
        : res.hits.filter(function (h) { return GROUP[items[h.id].k] === state.kind; });
      lastView = view;

      kindsWrap.hidden = !res.hits.length;
      partialEl.hidden = !res.partial;
      jumpWrap.hidden = !(state.kind === "all" && pages.length);
      jumpEl.innerHTML = state.kind === "all" ? pages.slice(0, 4).map(jumpHtml).join("") : "";
      // The All view lists the site's pages only as these four jump links: with more, "See all N pages" opens the
      // Pages filter (N: its chip's count — the pages and their sections and month toolkits)
      if (jumpMore) {
        jumpMore.hidden = !(state.kind === "all" && pages.length > 4);
        if (!jumpMore.hidden) jumpMoreBtn.textContent = kit.fill(S.jumpAll, { n: num(counts.pages || pages.length) });
      }

      if (!res.hits.length) {
        noneEl.hidden = false;
        noneKindEl.hidden = true;
        $("ss-none-title").textContent = kit.fill(S.noneTitle, { q: q });
        var sug = kit.suggest(ms, q);
        didEl.hidden = !sug;
        if (sug) { var b = didEl.querySelector("button"); b.textContent = sug; b.setAttribute("data-q", sug); }
        list.innerHTML = "";
        moreBtn.hidden = true;
        setStatus(kit.fill(S.noneTitle, { q: q }));
        statusEl.classList.add("sr-only");
        return;
      }
      noneEl.hidden = true;
      statusEl.classList.remove("sr-only");
      noneKindEl.hidden = !(state.kind !== "all" && !view.length);
      if (!noneKindEl.hidden) $("ss-none-kind-btn").textContent = kit.fill(S.noneKind, { kind: CFG.groups[state.kind] || state.kind });
      list.innerHTML = view.slice(0, state.shown).map(resultHtml).join("");
      moreBtn.hidden = view.length <= state.shown;

      var n = res.hits.length;
      if (state.kind === "all") setStatus(kit.fill(n === 1 ? S.countOne : S.count, { n: num(n), q: q }));
      else setStatus(kit.fill(S.countIn, { n: num(view.length), total: num(n), q: q, kind: CFG.groups[state.kind] || state.kind }));
    }

    /* ---------- events ---------- */
    var onType = kit.debounce(function () { state.q = input.value; run(); }, 140);
    input.addEventListener("input", function () { clearBtn.hidden = !input.value; if (!items) load(); onType(); });
    input.addEventListener("focus", load, { once: true });
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      state.q = input.value; run();
      var first = root.querySelector("[data-nav]");
      if (first && window.matchMedia("(pointer: coarse)").matches) input.blur();
    });
    clearBtn.addEventListener("click", function () { input.value = ""; state.q = ""; run(); input.focus(); });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && input.value) { e.preventDefault(); input.value = ""; state.q = ""; run(); }
      else if (e.key === "ArrowDown") { var f = root.querySelector("[data-nav]"); if (f) { e.preventDefault(); f.focus(); } }
    });
    // Arrow keys move between results (jump links + result links).
    root.addEventListener("keydown", function (e) {
      if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
      var links = [].slice.call(root.querySelectorAll("[data-nav]")).filter(function (a) { return a.offsetParent !== null; });
      var i = links.indexOf(document.activeElement);
      if (i === -1) return;
      e.preventDefault();
      if (e.key === "ArrowDown" && i < links.length - 1) links[i + 1].focus();
      else if (e.key === "ArrowUp") (i > 0 ? links[i - 1] : input).focus();
    });
    chips.forEach(function (c) {
      c.addEventListener("click", function () { state.kind = c.getAttribute("data-kind"); run(); });
    });
    // "See all N pages": the Pages filter, with the keyboard on its chip (the button itself goes away)
    if (jumpMoreBtn) jumpMoreBtn.addEventListener("click", function () {
      state.kind = "pages"; run(); revealChip();
      var c = root.querySelector('[data-kind="pages"]');
      if (c) c.focus();
    });
    moreBtn.addEventListener("click", function () {
      var before = state.shown;
      state.shown += PAGE;
      list.insertAdjacentHTML("beforeend", lastView.slice(before, state.shown).map(resultHtml).join(""));
      moreBtn.hidden = lastView.length <= state.shown;
      var next = list.children[before] && list.children[before].querySelector("a");
      if (next) next.focus();
    });
    root.addEventListener("click", function (e) {
      var b = e.target.closest("[data-q]");
      if (b) { e.preventDefault(); input.value = b.getAttribute("data-q"); state.q = input.value; state.kind = "all"; run(); input.focus(); }
      var all = e.target.closest("[data-show-all]");
      if (all) { e.preventDefault(); state.kind = "all"; run(); }
    });
    $("ss-retry").addEventListener("click", function () { load(); });
    kit.slashFocus(input);
    window.addEventListener("popstate", function () { readUrl(); input.value = state.q; run(); revealChip(); });

    // On phones the type chips scroll sideways: bring the selected one into view.
    function revealChip() {
      var c = root.querySelector('[data-kind][aria-pressed="true"]'), row = c && c.parentNode;
      if (row && row.scrollWidth > row.clientWidth) row.scrollLeft += c.getBoundingClientRect().left - row.getBoundingClientRect().left - 24;
    }

    /* ---------- start ---------- */
    readUrl();
    input.value = state.q;
    run();
    if (state.q) load();
    else if ("requestIdleCallback" in window) requestIdleCallback(load, { timeout: 2500 }); else setTimeout(load, 1200);
    if (!state.q && window.matchMedia("(pointer: fine)").matches) input.focus({ preventScroll: true });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initSearchPage); else initSearchPage();
})();
