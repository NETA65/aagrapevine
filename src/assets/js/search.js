/* NETA 65 Grapevine / La Viña — search kit + /search/ page.
   ------------------------------------------------------------------
   GV.searchKit: small helpers around MiniSearch (vendored at
   /assets/vendor/minisearch.js), shared with /assets/js/library.js:
     - accent- and case-insensitive terms ("catálogo" = "catalogo"), except that ñ is
       a letter of its own: "año" never finds "anónimo"; typed without its tilde a
       word still finds the ñ one ("vina" finds "Viña", "ano" finds "año")
     - English + Spanish stop words ignored (so "libro de trabajo" works), and in a query its question words too
       ("how to subscribe" looks for "subscribe": QSTOP); "A.A." is the word "AA" (INITIALS)
     - prefix + light fuzzy matching (from six letters); AND first, falls back to OR ("partial"); a word's other number
       where those can't reach it ("assemblies" finds "assembly", "veces" finds "vez": numberForms), a plural's
       singular ("meetings" finds "meeting", "big books" the "Big Book": singulars), an English -e word's -ing form and
       back, far lower than the word typed ("price" finds "pricing": ingForms); a number finds its word ("12" finds
       "twelve"), a number's word its digit in a title, after its own matches (NUMBERS)
     - AA's own words in the other language too (BILINGUAL: "sobriety" also finds
       "sobriedad", "padrino" finds "sponsor" — those words exactly, or in the plural: no
       prefix or fuzzy matching on them); those matches come after the others, which the words typed alone rank
     - highlight(text, terms) → safe HTML with <mark> around matches
     - fetchJson(url, opts): an index's JSON; a server that doesn't answer within 20 s counts as failed
     - siteIndex(items) / siteIndexAsync(items): the /search/ page's MiniSearch index of /search-index.json's entries
       (fields, weights, ranking; the page builds it a chunk at a time), suggest(ms, q): "Did you mean …?"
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
  /* (since round 50) Question and filler words, left out of a QUERY only — never of the index ("What's new" and "My First
     Step" keep their words): "how to subscribe" looks for "subscribe", "dónde es la reunión" for "reunión". Before, "how"
     had to match too, so "how to subscribe" found one 2020 video and no fallback ran. (Accents are off by then: "cómo"
     is "como".) A query of nothing else ("what is") still looks for its words (kit.search). */
  var QSTOP = {};
  ("how what where when which why do does can i my como donde cuando cual puedo hay mi")
    .split(" ").forEach(function (w) { QSTOP[w] = 1; });

  /* Unicode classes in a regular expression (\p{…}) are missing in some older browsers, where one written out
     would stop this whole file: each is made inside try, with a plainer stand-in (Latin letters, the usual
     accents and punctuation) where the browser can't. */
  function re(src, flags, plain) { try { return new RegExp(src, flags); } catch (e) { return plain; } }
  var MARKS = re("\\p{M}", "gu", /[\u0300-\u036f]/g);
  var WORDCH = re("[\\p{L}\\p{N}]", "u", /[0-9A-Za-z\u00aa\u00b5\u00ba\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f]/);
  var SPLIT = re("[\\s\\p{P}]+", "u", /[\s!-\/:-@\[-`{-~\u00a1\u00ab\u00b7\u00bb\u00bf\u2010-\u2027\u2030-\u205e]+/);
  /* (since round 50) Letters each followed by a dot, two or more, are one word without their dots: "A.A." → "AA" (how AA
     writes its own name, in titles such as "XLII North Texas Zone A.A. Gathering"), "U.S." → "US". The splitting on
     punctuation made "A.A." two "a"s — stop words, never in the index — so "a.a." found nothing, and the titles that
     say "A.A." were not found by "AA". The same in the index and in a query (kit.create's tokenize, kit.search,
     queryWords); never inside a longer word ("A.A.World" stays as it is). */
  var INITIALS = re("(^|[^\\p{L}\\p{N}])((?:\\p{L}\\.){2,})(?![\\p{L}\\p{N}])", "gu",
    /(^|[^0-9A-Za-z\u00c0-\u024f])((?:[A-Za-z\u00c0-\u024f]\.){2,})(?![0-9A-Za-z\u00c0-\u024f])/g);
  function initials(s) {
    return String(s == null ? "" : s).replace(INITIALS, function (m, before, dotted) { return before + dotted.replace(/\./g, ""); });
  }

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
  /* (since round 50) A number from 1 to 12 and its word in both languages: the index has a number's word under its digit
     too (indexTerm), so a number typed finds its words — "12 traditions" finds the "Twelve Traditions" and "Tradición
     Doce" (it found one story), and an entry that says "Doce" and "Twelve" is one match on "12", not two added up (it
     came before "Our 12 Steps" so). A number's WORD typed is looked for as itself, a start of a word as any word typed
     ("four" finds "fourth"), and its digit only in a title (an entry's t and o) and only after: what the digit alone
     finds comes after the matches on the word, as the other language's words do (expand: `num`; kit.search). Looked for
     as its bare digit (this round's first fix), "eleven" found every "11 AM", "Season 11, Episode 11" and November 11
     first, and "step four" lost "The Fourth Step Is Private". (No "once": the Spanish 11 is an English word; "uno" is a
     stop word.) */
  var NUMBERS = {}, NUMBER_WORDS = {};
  ["1 one", "2 two dos", "3 three tres", "4 four cuatro", "5 five cinco", "6 six seis", "7 seven siete", "8 eight ocho",
    "9 nine nueve", "10 ten diez", "11 eleven", "12 twelve doce"].forEach(function (line) {
    var ws = line.split(" ");
    ws.slice(1).forEach(function (w) { NUMBERS[w] = ws[0]; });
    NUMBER_WORDS[ws[0]] = ws.slice(1);
  });
  function digit(t) { return Object.prototype.hasOwnProperty.call(NUMBERS, t) ? NUMBERS[t] : t; }
  // (the fields a number word's digit is looked for in: the titles — never the dates, times and seasons of the lines)
  var TITLE_FIELDS = ["t", "o"];
  // A query's word: neither a stop word nor a question word (QSTOP — a query's only)
  function queryTerm(term) { var t = processTerm(term); return t && !QSTOP[t] ? t : null; }
  // Indexing: a word with ñ goes in under both spellings, so a query typed without the tilde still finds it; a
  // query keeps the spelling it was typed with (processTerm): "año" finds "año" and "años", never "anónimo".
  function indexTerm(term) {
    var t = processTerm(term);
    if (!t) return null;
    var out = [t], p = plainN(t), n = digit(t);
    if (p !== t) out.push(p);
    if (n !== t) out.push(n); // (a number's word under its digit too: NUMBERS)
    return out.length === 1 ? t : out;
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
  /* (since round 50) A presentation ranks higher (KIND_RANK) on the words that name it ("presentation", "slides",
     "diapositivas"): they are in its keywords only, a long field, and "presentation" listed a 2018 video first once the
     other language's "presentación" no longer added to them (kit.search: the words typed alone rank). */
  var PRES_TERM = /^(?:presentations?|presentacion(?:es)?|slides?|slideshows?|diapositivas?|decks?)$/, KIND_RANK = 2;
  /* (since round 50) A game's page (/games/…: the Bingo, the Crossword …) ranks far lower (GAME_RANK) on any other word
     than a game's: its title carries both magazines' names ("Grapevine & La Viña Crossword", weighted as a title), so
     "grapevine", "la viña" and "vina" put the Crossword and the Bingo first among the "Jump to" pages, before Read, the
     magazines' lesson and Home. "bingo", "crossword", "juegos" … still find them first. */
  var GAME_TERM = /^(?:games?|juegos?|jugar|play|bingo|crosswords?|crucigramas?|word|wordsearch|sopas?|letras|puzzles?|pasatiempos?|missing|titles?|titulos?|escondidos|prizes?|premios?|wheel|rueda|ruleta|spin|girar|raffles?|sorteos?|rifas?|drawing|icebreaker|rompehielos|quiz|trivia)$/;
  var GAME_RANK = 0.1;
  /* (round 37's fixer) A month or a day of the month, in either language ("december", "dic", "march 19"): an event still
     to come ranks well up on it (DATE_RANK) — "december" lists December's events before the many posts and articles that
     name the month in their titles, "march 19" the Spring Assembly before a year of covers. Since round 50 a day's
     number counts only beside a month's name in the same query ("march 19", "19 de marzo", "dec 16"): AA's own numbers
     ("12 steps", "12 and 12", "step 4") put whichever event to come had a 12 or a 4 in its date or time first (the El
     Paso Jamboree on February 12, the Area Chairs' "4–5 PM"). And an entry that is the place to go itself (`pr`: a weekly
     open meeting's section — when and how to join) ranks above the many dated recordings that share its title's words
     (PRIME_RANK; and as new as today: boostDocument). */
  var DATE_TERM = /^(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|ene(?:ro)?|febrero|marzo|abr(?:il)?|mayo|jun(?:io)?|jul(?:io)?|ago(?:sto)?|septiembre|setiembre|octubre|noviembre|dic(?:iembre)?|0?[1-9]|[12]\d|3[01])$/;
  var DATE_RANK = 10, PRIME_RANK = 1.8;
  /* (since round 50) …and without a month's name, a day's number found in an event's, a flyer's or a meeting's date
     counts for little (DAY_ALONE): "12 pasos" listed the El Paso Jamboree first — "12" in its date, February 12, and
     "paso" in its town. Only a number that can be a day, 1 to 31 (DAY; since the review of round 50): the Area's own
     name, "NETA 65" / "Area 65", put the posts that mention an assembly before the assemblies. (Any day of the month,
     not only the entry's own: an hour of its time, "4–5 PM", is as little the number of "step 4".) */
  var DAY_ALONE = 0.2, DATED_KINDS = { event: 1, flyer: 1, meeting: 1 }, DAY = /^(?:0?[1-9]|[12]\d|3[01])$/;
  // (a number beside "am" / "pm" — "7 PM", "11 a.m.", "7 p. m." — is a time, not a day: never DAY_ALONE)
  var TIME_TERM = /^(?:am|pm|p)$/;
  /* (since round 50) Something over — a past event, its flyer, a cancelled one, a PDF no page links any more ("z") — ranks
     at PAST_RANK (0.6 until round 50): a past event never comes before one still to come of the same words. And a query
     of nothing but "events" / "eventos" / "upcoming" / "próximos" lists the events still to come soonest first
     (EVENT_TERM, kit.search) — before, the order among them was their keywords' length, a past one at #4. */
  var PAST_RANK = 0.35;
  var EVENT_TERM = /^(?:events?|eventos?|upcoming|proxim[oa]s?)$/;
  /* (kit.search) The entries that say their words in both languages and keep what the other language's add: an event, a
     meeting or a flyer still to come — dated (an event, its flyer, the next committee meeting) or the place to go (`pr`:
     a weekly open meeting). (A flyer as its event: else "flyer" lists the events with a flyer, whose words say "flyer"
     and "volante", before the flyers themselves.) Not the groups' cards on /meetings/ (undated: sixteen that each say
     "group" and "grupo" — "grupo" would list them all before the book "El Grupo Base"). And how few results found only
     with a plural's singular also bring the partial ones (FEW). */
  var BOTH_KINDS = { meeting: 1, event: 1, flyer: 1 }, FEW = 2;
  function saysBoth(h) { return !!BOTH_KINDS[h.k] && !h.z && !!(h.d || h.pr); }
  function wordsOf(s) { return String(s || "").split(SPLIT).map(processTerm).filter(Boolean); }
  // A query's own words (since round 50): its initials made words ("A.A." → "aa"), without its stop and question words
  function queryWords(q) { return initials(q).split(SPLIT).map(queryTerm).filter(Boolean); }
  var DICT = null; // "<words, ñ as n>" → [the other language's phrases, each a list of words]
  function dict() {
    if (DICT) return DICT;
    DICT = {};
    BILINGUAL.forEach(function (line) {
      var sides = line.split("|").map(function (side) {
        return side.split("/").map(function (ph) { return wordsOf(ph); }).filter(function (w) { return w.length; });
      });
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
  /* (since round 50, pass 2) An English word in -e and its form in -ing, both ways, where prefix matching can't reach the
     one from the other ("price" is no start of "pricing"): "price" finds the "Pricing Update - Effective January 1, 2027"
     (the Documents page's "price" never did), "pricing" the "price" notices, "writing" "write". A plural's singular
     has it too ("prices" → "pricing": expand). Looked for exactly: a guess that is no word ("meeting" → "meete") finds
     nothing. Not after a vowel ("free", "true", "see" keep their e: "seeing"). A list of its own (`ing`, never `vars`)
     that counts for far less than the word typed (ING_BOOST, since the review of round 50's second pass): searched at
     full weight, the rarer -ing word outranked the word typed all over the site — "give" listed "Giving Back" before
     "Give a Gift Subscription", "change" "Truly Life-Changing" before "Prices change on January 1, 2027", "price" the
     2024 "AAGV 2024 Pricing" second. */
  function ingForms(w) {
    var out = [];
    if (w.length > 3 && /[^aeiouy]e$/.test(w)) out.push(w.slice(0, -1) + "ing");
    else if (w.length > 5 && /[^aeiouy]ing$/.test(w)) { var stem = w.slice(0, -3); out.push(stem + "e", stem + "es"); }
    return out;
  }
  /* (since round 50) A plural typed finds its singular as well, nearly as high (SING_BOOST): "meetings" → "meeting",
     "steps" → "step", "reuniones" → "reunion" (the index's "reunión"). Before, only the dictionary's lookup knew a plural
     (forms) — "meetings" reached "meeting" only as a near spelling, counted at less than half, so the committee meeting
     came 43rd, after the 18 groups whose words say "meetings". Never a word that only looks plural (-ss, -us, -is:
     "class", "status", "crisis"; NOT_PLURAL); -es comes off only where a plural takes it (after s, x, z, ch, sh, and a
     Spanish -n, -r, -l, -d, -j — with the -s off too, since "lines" is "line"), never after a t ("notes" is "note", not
     "not"). Looked for exactly: a guess that is no word ("reunione") finds nothing. Since the review of round 50: the
     Spanish -es comes off only when four letters or more are left ("reuniones" → "reunion", "mujeres" → "mujer",
     "flores" → "flor"; "jones" is no "jon", "lines" no "lin"), and a word typed with its stress on an accented last
     syllable is no plural at all ("francés", "cortés", "inglés", "país": `stressed`, expand). */
  var SING_BOOST = 0.9, ING_BOOST = 0.4;
  var NOT_PLURAL = { news: 1, always: 1, perhaps: 1, dios: 1, menos: 1, lunes: 1, martes: 1, miercoles: 1, jueves: 1, viernes: 1 };
  function singulars(w, stressed) {
    var out = [];
    var add = function (f) { if (f.length > 2 && out.indexOf(f) === -1) out.push(f); };
    if (w.length < 4 || !/s$/.test(w) || /(?:ss|us|is|ies)$/.test(w) || NOT_PLURAL[plainN(w)] || (stressed && stressed[w])) return out;
    add(w.slice(0, -1));
    if (/(?:[sxz]|ch|sh)es$/.test(w) || (/[nrldj]es$/.test(w) && w.length > 5)) add(w.slice(0, -2));
    return out;
  }
  // The words of a query typed with an accent on their last syllable before an -s ("francés", "país"): never plurals
  var STRESSED_END = /[\u00e1\u00e9\u00ed\u00f3\u00fa]s$/;
  function stressedOf(q) {
    var out = {};
    initials(q).split(SPLIT).forEach(function (w) {
      w = String(w || "");
      if (STRESSED_END.test((w.normalize ? w.normalize("NFC") : w).toLowerCase())) out[norm(w)] = 1;
    });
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
     word on its own with its other number (numberForms: `vars`), a plural's singular (singulars: `sing`) and its -e /
     -ing form (ingForms: `ing`, far lower) — each looked for exactly; a match on one counts as on the word typed. A phrase's words
     each have theirs too (since the review of round 50: `each`, a list beside its words — "big books" finds the "Big
     Book", "libros grandes" the "Libro Grande": fuzzy matching starts at six letters, so "books" no longer reached "book"
     by a near spelling). A number's word on its own has its digit (`num`: NUMBERS). null when none of its words is one
     of them or has another form (then the query runs as it is). Its words are the query's own (queryWords: no stop or
     question word). */
  function expand(q) {
    var words = queryWords(q), groups = [], any = false, stressed = stressedOf(q);
    var formsOf = function (w, alone) {
      // (a word stressed on its last syllable has no other number either: "francés" is no "franz")
      if (stressed[w]) return { vars: [], sing: [], ing: [] };
      var sing = singulars(w, stressed), vars = numberForms(w), ing = [];
      // (since round 50, pass 2) a word on its own: its -e / -ing form, and its singular's — "price" → "pricing", "prices"
      // → "pricing" (ingForms); never a word of one of AA's phrases ("home group" is no "homing group", "general
      // service" no "general servicing": `alone` is true only for a word on its own — never Array.map's index)
      if (alone === true) [w].concat(sing).forEach(function (f) {
        ingForms(f).forEach(function (g) { if (g !== w && vars.indexOf(g) === -1 && sing.indexOf(g) === -1 && ing.indexOf(g) === -1) ing.push(g); });
      });
      return { vars: vars, sing: sing.filter(function (f) { return vars.indexOf(f) === -1; }), ing: ing };
    };
    for (var i = 0, n; i < words.length; i += n) {
      var alts = null;
      for (n = Math.min(4, words.length - i); n > 0; n--) if ((alts = lookup(words.slice(i, i + n)))) break;
      if (!alts) n = 1;
      var g = { words: words.slice(i, i + n), alts: alts || [] };
      if (n === 1) {
        var f = formsOf(words[i], true);
        if (f.vars.length) g.vars = f.vars;
        if (f.sing.length) g.sing = f.sing;
        if (f.ing.length) g.ing = f.ing;
        if (Object.prototype.hasOwnProperty.call(NUMBERS, words[i])) g.num = NUMBERS[words[i]];
      } else {
        var each = g.words.map(function (w) { var e = formsOf(w, false); return { vars: e.vars, sing: e.sing }; });
        if (each.some(function (e) { return e.vars.length || e.sing.length; })) g.each = each;
      }
      groups.push(g);
      if (alts || g.vars || g.sing || g.ing || g.num || g.each) any = true;
    }
    return any ? { words: words, groups: groups } : null;
  }
  // The same groups without a plural's singular (kit.search: did the words as typed find it all?)
  function bare(ex) {
    return { words: ex.words, groups: ex.groups.map(function (g) {
      var b = Object.assign({}, g);
      delete b.sing;
      if (g.each) b.each = g.each.map(function (e) { return { vars: e.vars, sing: [] }; });
      return b;
    }) };
  }
  function hasSing(ex) {
    return ex.groups.some(function (g) { return (g.sing && g.sing.length) || (g.each || []).some(function (e) { return e.sing.length; }); });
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
  // words (or a word's other number, exactly: vars; a plural's singular, exactly and a little lower:
  // sing; its -e / -ing form, exactly and far lower: ing; a phrase's words each so: each) or — unless ownOnly — by one
  // of its other-language phrases (each word exactly:
  // exactForms), or a number word's digit in a title (num), which count for less (ALT_BOOST)
  function treeOf(ex, combine, ownOnly, noNum) {
    var lower = function () { return ALT_BOOST; }, singly = function () { return SING_BOOST; }, ingly = function () { return ING_BOOST; };
    var withForms = function (w, vars, sing, ing) {
      var more = [];
      if (vars && vars.length) more.push({ combineWith: "OR", queries: vars, prefix: false, fuzzy: false });
      if (sing && sing.length) more.push({ combineWith: "OR", queries: sing, prefix: false, fuzzy: false, boostTerm: singly });
      if (ing && ing.length) more.push({ combineWith: "OR", queries: ing, prefix: false, fuzzy: false, boostTerm: ingly });
      return more.length ? { combineWith: "OR", queries: [w].concat(more) } : w;
    };
    return {
      combineWith: combine,
      queries: ex.groups.map(function (g) {
        // (a phrase's words combine as its text would: the query's way when alone, all of them beside its alternatives)
        var own = g.each
          ? { combineWith: ownOnly ? combine : "AND", queries: g.words.map(function (w, k) { return withForms(w, g.each[k].vars, g.each[k].sing); }) }
          : withForms(g.words.join(" "), g.vars, g.sing, g.ing);
        var more = [];
        if (!ownOnly && !noNum && g.num) more.push({ combineWith: "OR", queries: [g.num], fields: TITLE_FIELDS, prefix: false, fuzzy: false, boostTerm: lower });
        if (!ownOnly) g.alts.forEach(function (a) {
          more.push({ combineWith: "AND", queries: a.map(exactForms), prefix: false, fuzzy: false, boostTerm: lower });
        });
        if (!more.length) return own;
        return { combineWith: "OR", queries: [{ combineWith: "AND", queries: [own] }].concat(more) };
      }),
    };
  }
  // The matches on the words typed (or their other forms) first, then the ones found only through the other
  // language's words (alt: true)
  function ranked(hits, ex) {
    var typed = {}, own = [], other = [];
    ex.words.forEach(function (w) { typed[w] = 1; });
    ex.groups.forEach(function (g) {
      (g.vars || []).concat(g.sing || [], g.ing || []).forEach(function (w) { typed[w] = 1; });
      (g.each || []).forEach(function (e) { e.vars.concat(e.sing).forEach(function (w) { typed[w] = 1; }); });
    });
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

  // (since round 50) Light fuzzy matching from six letters (five until round 50: "price" found the Prize Wheel's "prize"
  // first, "plano" posts about a "plan" or a "plane", "booth" "both" and "tooth"); a longer word keeps it ("grapvine",
  // "orientaton", "asambela")
  function fuzzy(term) { return term.length > 5 ? 0.2 : false; }
  // …and from five letters only for a query that finds nothing otherwise (kit.search): "la vinya" finds La Viña, while
  // "price", "Plano" and "steps" keep to their own words
  function looseFuzzy(term) { return term.length > 4 ? 0.2 : false; }
  /* (since round 50) A near spelling counts for less than a word that starts with what was typed (MiniSearch's own
     weights: 0.45 and 0.375): a word the index has as it was typed is the word meant. "treasurer" put five "Treasure"
     stories (near spellings, but in a title) before the bulletin's sections about treasurers. A query of typos only
     ("orientaton") still finds its words, in the same order. */
  var WEIGHTS = { fuzzy: 0.3, prefix: 0.375 };
  // MiniSearch's own splitting into words, after the initials are made words (INITIALS); kit.create's, for both indexing
  // and queries
  var splitWords = null;
  function tokenize(text, field) {
    if (!splitWords) splitWords = window.MiniSearch.getDefault ? window.MiniSearch.getDefault("tokenize") : function (t) { return t.split(SPLIT); };
    return splitWords(initials(text), field);
  }
  /* (round 50's acceptance) Indexing only: a word with an apostrophe inside also goes in whole, without it — "What's"
     is "what" and "s" (SPLIT) and also "whats", so "whats new", typed without the apostrophe, finds the What's new page
     (it found it through a near spelling from five letters until round 50 — fuzzy — and then only "WhatsApp" posts).
     A query keeps tokenize: "what's new" is still "what" and "new". */
  var APOS_WORD = re("\\p{L}+['\u2019]\\p{L}+", "gu", /[A-Za-z\u00c0-\u024f]+['\u2019][A-Za-z\u00c0-\u024f]+/g);
  function indexTokenize(text, field) {
    var words = tokenize(text, field), joined = String(text == null ? "" : text).match(APOS_WORD);
    return joined ? words.concat(joined.map(function (w) { return w.replace(/['\u2019]/g, ""); })) : words;
  }

  // kit.siteIndex's MiniSearch (its options, ranking and `gv`: what kit.search and kit.suggest ask of it) and its documents
  var GAME_PAGE = /^(?:\/[a-z]{2})?\/games\//;
  function siteMs(items) {
    var boost = { t: 3, o: 2, x: 1.3, s: 0.8, a: 1.3 };
    var asked = { month: false, time: false }; // the query being run: a month's name, a time in it (kit.search → gv.query)
    var vocab = null;
    var ms = kit.create(["t", "o", "x", "s", "a"], boost, {
      storeFields: ["k", "d", "z", "lw", "pr", "gm", "tw"],
      searchOptions: {
        boost: boost,
        combineWith: "AND",
        prefix: function (term) { return term.length > 1; },
        fuzzy: fuzzy,
        weights: WEIGHTS,
        boostDocument: function (id, term, stored) {
          if (!stored) return 1;
          if (stored.k === "page") return stored.gm && !GAME_TERM.test(term) ? 1.6 * GAME_RANK : 1.6;
          var z = (stored.z ? PAST_RANK : 1) * (stored.lw ? 0.7 : 1) * (stored.pr ? PRIME_RANK : 1)
            * (stored.k === "flyer" && !FLYER_TERM.test(term) ? FLYER_RANK : 1) * (stored.k === "presentation" && PRES_TERM.test(term) ? KIND_RANK : 1);
          // (since the review of round 50 a weekly open meeting's section — `pr`, no date — is as new as today: it meets
          // every week, and its recordings of last week, as new as they come, no longer pass it on "reunión")
          if (!stored.d) return stored.pr ? z * 1.25 : z;
          var age = (Date.now() - new Date(stored.d + "T12:00:00Z").getTime()) / 864e5;
          // (a day's number only beside a month's name: DATE_TERM; alone it is hardly a match: DAY_ALONE)
          if (age < 0 && stored.k === "event" && !stored.z && DATE_TERM.test(term) && (asked.month || /\D/.test(term))) z *= DATE_RANK;
          else if (DATED_KINDS[stored.k] && !asked.month && !asked.time && DAY.test(term)) z *= DAY_ALONE;
          // (the newer, the higher; since round 50 a date still to come counts as today — ×1.05 until then, below last
          // week's video of the same words)
          return z * (1 + 0.25 * Math.max(0, Math.min(1, 1 - age / 730)));
        },
      },
    });
    ms.gv = {
      query: function (words) {
        asked.month = words.some(function (w) { return /\D/.test(w) && DATE_TERM.test(w); });
        asked.time = words.some(function (w) { return TIME_TERM.test(w); });
      },
      vocab: function () { return vocab || (vocab = vocabOf(items)); },
    };
    return ms;
  }
  function siteDocs(items) {
    return (items || []).map(function (e, i) {
      return { id: i, t: e.t, o: e.o || "", x: e.x || "", s: e.s || "", a: e.a || "", k: e.k, d: e.d || "", z: e.z ? 1 : 0, lw: e.lw ? 1 : 0, pr: e.pr ? 1 : 0,
        gm: e.k === "page" && GAME_PAGE.test(e.u || "") ? 1 : 0,
        // (an event's title words, as a query has them: NAME_RANK; a post's too: eventsBeforeTheirPosts)
        tw: e.k === "event" || e.k === "post" ? queryWords(e.t).map(plainN).join(" ") : "" };
    });
  }
  /* (since round 50) A query that names an event still to come — every word of it in the event's title, and two words or
     more ("Grapevine Meeting", "Area Chairs", "La Viña Monthly Virtual Workshop"; one word only for a title of one
     word) — ranks that event NAME_RANK higher. Its page is the place to go; the posts, flyers, reports and recordings
     that repeat its name came first (the Grapevine Meeting's series 77th, behind a year of the weekly meeting's
     recordings). Not one word of a longer title (since the review of round 50: "meeting", half of "Grapevine Meeting",
     put that monthly meeting before the weekly open meetings). */
  var NAME_RANK = 1.5;
  function namesEvent(h, words) {
    if (h.k !== "event" || h.z || !h.tw || !h.d || !words.length) return false;
    if ((Date.now() - new Date(h.d + "T12:00:00Z").getTime()) / 864e5 >= 1) return false; // (still to come, or today)
    var title = h.tw.split(" ");
    var named = words.filter(function (w) {
      var forms = [w].concat(singulars(w)).map(plainN);
      return title.some(function (t) { return forms.some(function (f) { return t.indexOf(f) === 0; }); });
    }).length;
    return named === words.length && (words.length > 1 || title.length === 1);
  }
  function namedFirst(hits, words) {
    var any = false;
    hits.forEach(function (h) { if (!h.alt && namesEvent(h, words)) { h.score *= NAME_RANK; any = true; } });
    if (!any) return hits;
    var own = hits.filter(function (h) { return !h.alt; }), alt = hits.filter(function (h) { return h.alt; });
    return own.sort(function (a, b) { return b.score - a.score; }).concat(alt);
  }
  /* (round 50's acceptance) What is over never ranks above what is still to come among the events and their flyers: in
     the places the events and flyers hold in the list (the other kinds keep theirs), those still to come first, then
     those over (`z`), each in its order — the found-by-its-own-words ones and the other language's apart (`alt`, last).
     A past event with the town in its title (×PAST_RANK) still came before one to come that has it in its place only:
     "Tyler" listed October's Tyler workshop above the GSR/DCM Orientation held in Tyler on January 31. */
  function datedKind(h) { return h.k === "event" || h.k === "flyer"; }
  function upcomingFirst(hits) {
    [false, true].forEach(function (alt) {
      var at = [], items = [];
      hits.forEach(function (h, i) { if (!!h.alt === alt && datedKind(h)) { at.push(i); items.push(h); } });
      var sorted = items.filter(function (h) { return !h.z; }).concat(items.filter(function (h) { return h.z; }));
      at.forEach(function (i, n) { hits[i] = sorted[n]; });
    });
    return hits;
  }
  /* (round 50's acceptance) An event still to come above the posts that only repeat its name: a post whose title's words
     (two or more) are all words of the event's title ("La Viña Monthly and Virtual Workshop!" — Instagram's for each
     month's session) is about it, and the event's own page is the place to go. "virtual" and "workshop" listed three
     such posts of past sessions first, the December 16 workshop 18th and 4th. */
  function eventsBeforeTheirPosts(hits) {
    var now = Date.now();
    var soon = hits.filter(function (h) {
      return !h.alt && h.k === "event" && !h.z && h.tw && h.d && (now - new Date(h.d + "T12:00:00Z").getTime()) / 864e5 < 1;
    });
    if (!soon.length) return hits;
    soon.forEach(function (ev) {
      var mine = ev.tw.split(" ");
      var at = hits.indexOf(ev), first = -1;
      for (var i = 0; i < at; i++) {
        var h = hits[i];
        if (h.alt || h.k !== "post" || !h.tw) continue;
        var words = h.tw.split(" ");
        if (words.length > 1 && words.every(function (w) { return mine.indexOf(w) >= 0; })) { first = i; break; }
      }
      if (first >= 0) { hits.splice(at, 1); hits.splice(first, 0, ev); }
    });
    return hits;
  }
  /* (round 50's acceptance, search-7) A date typed in figures — "12/16", "1/17", "2026-12-16" ("16/12" on a Spanish
     page, as Spanish writes a day first) — as its month's name and its day ("december 16"), the words the events'
     entries have: "12/16" found the episodes of September 16 ("12" a number, "16" their day), never December 16's
     workshop. A figure that is no date ("24/7" on an English page, "12/12") stays as typed. */
  var MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"];
  var MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  function datesInWords(q) {
    var es = !!(window.GV && window.GV.lang === "es");
    var day = function (m, d) {
      m = Number(m); d = Number(d);
      return m >= 1 && m <= 12 && d >= 1 && d <= 31 ? (es ? d + " " + MESES[m - 1] : MONTHS[m - 1] + " " + d) : "";
    };
    return q.replace(/(^|[^\d\/-])(?:(\d{4})-(\d{1,2})-(\d{1,2})|(\d{1,2})\/(\d{1,2})(?:\/(\d{2}|\d{4}))?)(?![\d\/-])/g,
      function (m, before, y, im, id, a, b, y2) {
        if (y) { var iso = day(im, id); return iso ? before + iso + " " + y : m; }
        if (a === b) return m;
        var w = (es ? day(b, a) : "") || day(a, b);
        return w ? before + w + (y2 && y2.length === 4 ? " " + y2 : "") : m;
      });
  }
  // The events still to come first, soonest first, then the rest in their order (kit.search: a query of EVENT_TERM words)
  function soonestFirst(hits) {
    var soon = [], rest = [];
    hits.forEach(function (h) { (h.k === "event" && !h.z && h.d ? soon : rest).push(h); });
    soon.sort(function (a, b) { return a.d < b.d ? -1 : a.d > b.d ? 1 : b.score - a.score; });
    return soon.concat(rest);
  }

  /* (since round 50) The words "Did you mean …?" may offer: the site's own — the titles of its pages, sections, events,
     meetings, presentations, month toolkits and issues, the pages' and sections' keywords, the dictionary's words
     (BILINGUAL) — and a word of the other titles only when two entries or more have it. Never a byline's, nor a word
     of one story or post only: a first name or a rare word ("donate" offered "nate", "cancelled" "janelle", "zom" "mom").
     → { w: {word: weight}, plain: {word without its ñ's tilde: word} } */
  var VOCAB_OWN = { page: 1, section: 1, event: 1, meeting: 1, presentation: 1, month: 1, issue: 1 };
  function vocabOf(items) {
    var own = {}, other = {};
    var add = function (to, text) {
      String(text || "").split(SPLIT).forEach(function (w) {
        w = norm(w);
        if (w.length > 2 && !STOP[w] && !QSTOP[w] && !/\d/.test(w)) to[w] = (to[w] || 0) + 1;
      });
    };
    (items || []).forEach(function (e) {
      var to = VOCAB_OWN[e.k] ? own : other;
      add(to, e.t);
      add(to, e.o);
      if (e.k === "page" || e.k === "section") add(own, e.x);
    });
    BILINGUAL.forEach(function (line) { add(own, line.replace(/[|/]/g, " ")); });
    var v = { w: {}, plain: {} };
    Object.keys(other).forEach(function (w) { if (other[w] > 1) v.w[w] = other[w]; });
    Object.keys(own).forEach(function (w) { v.w[w] = (v.w[w] || 0) + 10 * own[w]; });
    Object.keys(v.w).forEach(function (w) { v.plain[plainN(w)] = w; });
    return v;
  }
  // Letters apart (insertions, deletions, changes and two letters swapped), or more than `max` as soon as it is clear
  function distance(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    var prev2 = null, prev = [], cur, i, j;
    for (j = 0; j <= b.length; j++) prev[j] = j;
    for (i = 1; i <= a.length; i++) {
      cur = [i];
      var low = i;
      for (j = 1; j <= b.length; j++) {
        var c = a[i - 1] === b[j - 1] ? 0 : 1;
        var d = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + c);
        if (prev2 && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d = Math.min(d, prev2[j - 2] + 1);
        cur[j] = d;
        if (d < low) low = d;
      }
      if (low > max) return max + 1;
      prev2 = prev;
      prev = cur;
    }
    return prev[b.length];
  }
  /* A query that found nothing → the same query with each word the site doesn't know (in the vocabulary or, exactly, in
     the index) changed to the site's word nearest to it (one letter apart up to 7 letters, two beyond — a typo, not
     another word: "donate" is no "date"; the nearest, then one with its first letter, then the one more entries say) —
     "" when no word changed or the new query finds nothing either. ("zom" → "zoom"; "mtg", "xyzzy": nothing.) */
  function vocabSuggest(ms, voc, q) {
    var changed = false;
    var words = initials(q).split(SPLIT).filter(Boolean).map(function (w) {
      var n = norm(w), p = plainN(n);
      if (n.length < 3 || !processTerm(n) || QSTOP[n] || /\d/.test(n) || voc.plain[p]) return w;
      if (ms.search(n, { prefix: false, fuzzy: false, processTerm: processTerm }).length) return w;
      var max = p.length <= 7 ? 1 : 2, best = null, bestKey = null;
      Object.keys(voc.plain).forEach(function (k) {
        var dist = distance(p, k, max);
        if (dist > max) return;
        var key = [dist, k[0] === p[0] ? 0 : 1, -voc.w[voc.plain[k]]];
        if (!bestKey || key[0] < bestKey[0] || (key[0] === bestKey[0] && (key[1] < bestKey[1] || (key[1] === bestKey[1] && key[2] < bestKey[2])))) {
          best = voc.plain[k];
          bestKey = key;
        }
      });
      if (!best) return w;
      changed = true;
      return best;
    });
    if (!changed) return "";
    var s = words.join(" ");
    return kit.search(ms, s).hits.length ? s : "";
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
          fuzzy: fuzzy,
          weights: WEIGHTS,
        },
      }, extra || {});
      // (always these: indexing keeps both spellings of a ñ word, a query only its own — see indexTerm; and initials are
      // one word in both — INITIALS)
      opts.processTerm = indexTerm;
      opts.tokenize = indexTokenize;
      opts.searchOptions = Object.assign({}, opts.searchOptions, { processTerm: processTerm, tokenize: tokenize });
      return new window.MiniSearch(opts);
    },

    /* The /search/ page's index of /search-index.json's entries (items, in their order: an entry's id is its place in
       the list) — its fields and their weights (a story's byline `a` too: a writer or a city finds their stories) and
       its ranking (boostDocument): the site's pages first (a game's below the rest on any word but a game's: GAME_TERM,
       GAME_RANK); then a gentle boost for recent content; a PDF no page links to any more, a past or cancelled event
       and a past event's flyer ("z": PAST_RANK) and a year of magazine covers ("lw": its keywords name every month)
       rank lower; an event still to come ranks higher on a month, or on a day beside its month (DATE_TERM, DATE_RANK),
       a weekly open meeting's section above its recordings (`pr`, PRIME_RANK). So does a flyer rank lower
       (FLYER_RANK), on every word but "flyer" / "volante"
       (FLYER_TERM, the word as the index has it): a flyer repeats its event's title in a short entry, and would come
       before the event, its presentation and its section — "writing workshop" lists the next workshop first, while
       "volante" still lists the flyers first. The tests (tests/test_r37_search.py, test_r50_search.py) build it this
       way; the page's load() the same index without blocking the page (siteIndexAsync). */
    siteIndex: function (items) {
      var ms = siteMs(items);
      ms.addAll(siteDocs(items));
      return ms;
    },
    /* (since round 50) The same index, built a chunk at a time (MiniSearch's addAllAsync): the page stays free between
       chunks. Built in one go, the ~3,300 entries kept a phone's page from answering a tap or a keystroke for about a
       second (two on a slow one) — at 4× CPU one long task of 0.8–2 s, and the results came after it. → a promise of
       the index. */
    siteIndexAsync: function (items) {
      var ms = siteMs(items);
      // (and once more after the last chunk: the first results are drawn in a task of their own)
      return ms.addAllAsync(siteDocs(items), { chunkSize: 200 }).then(function () {
        return new Promise(function (done) { setTimeout(function () { done(ms); }, 0); });
      });
    },

    /* Run a query. Returns {hits:[{id,score,terms,queryTerms,alt}], partial:bool} — alt: found only through
       the other language's words (they come last). */
    search: function (ms, q, opts) {
      q = datesInWords(initials(String(q || ""))).trim();
      if (!q) return { hits: [], partial: false };
      opts = opts || {};
      // A query of words that say what is looked for (the usual): without its stop and question words (queryTerm). One
      // of question words and the like only ("what is"): those. One of stop words only ("la", "the"): searched literally.
      var raw = q.split(SPLIT);
      var content = raw.some(queryTerm), questionsOnly = !content && raw.some(processTerm);
      var base = content ? { processTerm: queryTerm } : questionsOnly ? {} : { processTerm: processTermKeep };
      var ex = content ? expand(q) : null;
      var words = content ? queryWords(q) : [];
      if (ms.gv) ms.gv.query(words);
      var alts = !!ex && ex.groups.some(function (g) { return g.alts.length > 0 || !!g.num; });
      var bilingual = !!ex && ex.groups.some(function (g) { return g.alts.length > 0; });
      var numbers = !!ex && ex.groups.some(function (g) { return !!g.num; });
      var run = function (or, loose, plain) {
        var o = Object.assign({}, opts, base, or ? { combineWith: "OR" } : {}, loose ? { fuzzy: looseFuzzy } : {});
        if (!ex) return ms.search(q, o);
        var e = plain ? bare(ex) : ex;
        var combine = o.combineWith || "AND";
        /* (since round 50) The words typed (and their other forms) alone decide the order of everything they find; the
           other language's words (and a number word's digit) only add, after it, what is found with their help. In one
           query their scores added up: "El Paso" listed three articles about a "step" (the English for "paso") before
           the El Paso Jamboree. */
        var own = ms.search(treeOf(e, combine, true), o);
        if (!alts) return own;
        var full = ms.search(treeOf(e, combine), o);
        /* (since the review of round 50) …except for the site's own meetings and events still to come (saysBoth): their
           entries say their words in both languages on purpose (since round 37: "reunión" in a meeting's keywords,
           "meeting" in its Spanish title's original), and keep what the other language's words add to them. Without it
           the Spanish "reunión" listed five recordings of La Viña's open meeting before the meeting itself (`pr`), and
           "meeting" the committee's meeting dates 119th. (Their score with the other language's words only — never with
           a number word's digit; never one that is over: "workshop" would list last October's before January's. And
           those words' score is added, not multiplied: MiniSearch multiplies a score by the number of the query's words
           an entry has, and a "volante" counted as a second word put every event with a flyer before the flyers on
           "flyer".) */
        if (bilingual) {
          var withAlts = {};
          (numbers ? ms.search(treeOf(e, combine, false, true), o) : full).forEach(function (h) {
            withAlts[h.id] = h.score / Math.max(1, (h.queryTerms || []).length);
          });
          var lifted = false;
          own.forEach(function (h) {
            var more = withAlts[h.id] * Math.max(1, (h.queryTerms || []).length);
            if (saysBoth(h) && more > h.score) { h.score = more; lifted = true; }
          });
          if (lifted) own.sort(function (a, b) { return b.score - a.score; });
        }
        var seen = {};
        own.forEach(function (h) { seen[h.id] = 1; });
        return own.concat(ranked(full, e).filter(function (h) {
          if (seen[h.id]) return false;
          h.alt = true;
          return true;
        }));
      };
      var hits = run(false);
      var partial = false;
      /* (since the review of round 50) A query of several words that all of them found only with a plural's singular,
         and in FEW entries at most, also lists what some of its words find (as "partial" does): "as bill sees it" found
         one story ("bill" and "see") and none of the books "The Best of Bill", "Lo Mejor de Bill" — the fallback to
         some of the words never ran. */
      if (hits.length && hits.length <= FEW && /\s/.test(q) && ex && hasSing(ex) && !run(false, false, true).length) {
        var had = {};
        hits.forEach(function (h) { had[h.id] = 1; });
        var some = run(true).filter(function (h) { return !had[h.id]; });
        if (some.length) {
          hits = hits.concat(some);
          partial = true;
        }
      }
      if (!hits.length && /\s/.test(q)) {
        hits = run(true);
        partial = hits.length > 0;
      }
      // (since round 50) nothing at all: once more with a near spelling from five letters (looseFuzzy)
      if (!hits.length) {
        hits = run(false, true);
        if (!hits.length && /\s/.test(q)) {
          hits = run(true, true);
          partial = hits.length > 0;
        }
      }
      // (since round 50) a query that names an event still to come: that event higher (NAME_RANK); "events", "upcoming
      // events", "próximos eventos": the events still to come, soonest first
      hits = eventsBeforeTheirPosts(upcomingFirst(namedFirst(hits, words)));
      if (words.length && words.every(function (w) { return EVENT_TERM.test(w); })) hits = soonestFirst(hits);
      return { hits: hits, partial: partial };
    },

    /* "Did you mean …?" — a query that found nothing, with its unknown words in the site's own words (since round 50:
       the /search/ page's index, vocabSuggest), else the best fuzzy suggestion that differs from the query and has as
       many words. A word with ñ is in the index under both spellings (indexTerm): it is suggested once, with its ñ
       ("español", not "español espanol"). */
    suggest: function (ms, q) {
      try {
        var voc = ms.gv ? ms.gv.vocab() : null;
        if (voc) return vocabSuggest(ms, voc, q);
        var s = ms.autoSuggest(q, { fuzzy: 0.34, prefix: false, combineWith: "AND" });
        var nq = norm(q).trim(), count = q.split(SPLIT).filter(function (w) { return processTerm(w); }).length;
        for (var i = 0; i < s.length && i < 5; i++) {
          var ws = s[i].suggestion.split(" "), enye = {};
          ws.forEach(function (w) { if (plainN(w) !== w) enye[plainN(w)] = 1; });
          var one = ws.filter(function (w, k) { return !enye[w] && ws.indexOf(w) === k; });
          // (never more words than the query: "canceled" offered "wandered called")
          if (norm(one.join(" ")) !== nq && one.length === count) return one.join(" ");
        }
      } catch (e) {}
      return "";
    },

    /* Escape text and wrap every word that STARTS with one of `terms`
       (already normalized index terms) in <mark>. Accent-insensitive; a term
       without ñ marks the ñ word too (the index's "ano" for "Año"); a number's digit its words too ("12": "Twelve",
       "Doce" — NUMBERS). */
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
      // (a digit's words, whole: "12" marks "Twelve", never "Ten" in "Tennessee" for "10" — since the review of round 50)
      var marks = [];
      terms.forEach(function (t) {
        marks.push([t, false]);
        if (Object.prototype.hasOwnProperty.call(NUMBER_WORDS, t)) NUMBER_WORDS[t].forEach(function (w) { marks.push([w, true]); });
      });
      marks.forEach(function (m) {
        var t = m[0], whole = m[1];
        if (!t || t.length < 1) return;
        var hay = t.indexOf("\u00f1") === -1 ? np : ns;
        var from = 0, idx;
        while ((idx = hay.indexOf(t, from)) !== -1) {
          var end = idx + t.length;
          if ((idx === 0 || !WORDCH.test(ns[idx - 1])) && (!whole || end >= ns.length || !WORDCH.test(ns[end]))) ranges.push([st[idx], en[end - 1]]);
          from = end;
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
    /* (the kinds whose language badge says "Document in …": the Documents page's files; "Originally in …": what the
       page it opens shows in a translation — a story, an episode, a video, a post, a call for stories' topic, and a
       bulletin post (the bulletin's own "Show original · Originally in English" says the same: lang.*); anything else
       "In …" — an event or a meeting is held in its language, a magazine issue or a flyer published in it. Since the
       review of round 50's second pass: "Originally in Spanish" for La Viña's Spanish meeting said it had been
       something else.) */
    var DOC_KINDS = { pdf: 1, document: 1, slides: 1, form: 1 };
    var ORIG_KINDS = { article: 1, episode: 1, video: 1, video_file: 1, post: 1, topic: 1, announcement: 1 };
    var PAGE = 20;

    var state = { q: "", kind: "all", shown: PAGE };
    var items = null, ms = null, loading = false, lastHits = [], lastView = [];

    /* (since round 50) A Drive picture (a flyer, a deck's first slide, an album's cover: lh3.googleusercontent.com/…=w600,
       the size the Documents page's cards draw) at the width a result's thumbnail needs — 88 to 120 CSS px
       (areas/library.css .ss-thumb), three device pixels each on a phone: =w320, a quarter of the bytes */
    function smallThumb(u) {
      return /^https:\/\/lh3\.googleusercontent\.com\/[^?#]*=w\d+$/.test(u) ? u.replace(/=w\d+$/, "=w320") : u;
    }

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
          var list = (json.items || []).map(function (e, i) { e._i = i; return e; });
          // (its fields, weights and ranking: kit.siteIndex — an entry's id is its place in the list, e._i. Since round 50
          // built a chunk at a time, siteIndexAsync: the page answers taps and keys meanwhile; "Loading…" stays up for a
          // query, and `loading` stays true, so a word typed meanwhile waits for it)
          return kit.siteIndexAsync(list).then(function (built) {
            items = list;
            ms = built;
            loading = false;
            loadingEl.hidden = true;
            run();
            revealChip();
          });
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
      var img = e.yt ? "https://i.ytimg.com/vi/" + encodeURIComponent(e.yt) + "/mqdefault.jpg" : e.im ? kit.href(smallThumb(e.im)) : "";
      var kindLabel = CFG.kinds[e.k] || e.k;
      var ic = (e.k === "page" || e.k === "meeting" || e.k === "section") && e.ic ? e.ic : KIND_ICON[e.k] || "file-text";
      var meta = '<span class="ss-kind">' + icon(ic, "size-3.5") + esc(kindLabel) + "</span>";
      if (e.src && e.src !== "site" && CFG.src[e.src] && CFG.src[e.src] !== kindLabel) meta += "<span>" + esc(CFG.src[e.src]) + "</span>";
      if (e.d && e.k !== "page") meta += '<time datetime="' + esc(e.d) + '">' + esc(kit.fmtYmd(e.d, e.dp === "m" ? "month" : "medium")) + "</time>";
      // (the entry's language: its code to the eye, its words to a screen reader — since round 50; "es" read aloud is a
      // word, on a Spanish page "en" is "in", and the words were in the title alone. A document's "Document in Spanish",
      // a story's, a video's or a post's "Originally in Spanish", an event's or a meeting's "In Spanish": ORIG_KINDS)
      if (e.l && e.l !== CFG.lang && e.l !== "und") {
        var words = DOC_KINDS[e.k] ? CFG.langTitle : ORIG_KINDS[e.k] ? CFG.langOrig : CFG.langIn;
        var lt = (words && words[e.l]) || (CFG.langTitle && CFG.langTitle[e.l]) || e.l;
        meta += '<span class="badge-muted" title="' + esc(lt) + '"><span class="uppercase" aria-hidden="true">' + esc(e.l) + '</span><span class="sr-only">' + esc(lt) + "</span></span>";
      }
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
