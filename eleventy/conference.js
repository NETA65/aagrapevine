// The General Service Conference (round 46) — AA's yearly Conference: the 1st met in 1951, the 77th meets in 2027.
//
// The committee keeps one Conference's documents (its agenda, the status grid of its proposed agenda items …) in a
// Drive folder named for it: "77gsc", "77 GSC", "77th GSC", "GSC 77", "General Service Conference", "77.ª Conferencia de
// Servicios Generales", "CSG" (scripts/sync/drive.py category_for → the category "gsc"; the Conference's number, when
// the name has one, is the file's extra.gsc = 77 — drive.py gsc_number). On the site each Conference is a document type
// of its own (the Documents page's Type filter, its cards, its quick collection, its JSON, the site search, the hero's
// "Latest upload" card): "gsc-77", "77th General Service Conference" / "77.ª Conferencia de Servicios Generales", a short
// "77th GSC" / "77.ª CSG" where room is short (a card's badge, the quick collection); a Conference folder without a
// number is "gsc", "General Service Conference" / "Conferencia de Servicios Generales". The words are src/_i18n/library.json
// library.cat.gsc*. Read by eleventy/filters/library.js (catLabel, catIcon, driveType …) and committee.js (documentTabs);
// tests/test_r46_gsc.py.

/** n (a whole number from 1) → its ordinal: English 1st 2nd 3rd 4th … 11th 12th 13th … 21st 22nd 23rd … 77th … 101st
 *  111th; Spanish "77.ª" (la Conferencia: feminine, the RAE's way — a period, then the raised a). "" for anything else. */
export function ordinal(n, lang) {
  const v = Number(n);
  if (!Number.isInteger(v) || v < 1) return "";
  if (lang === "es") return `${v}.ª`;
  const tens = v % 100, ones = v % 10;
  const suffix = tens >= 11 && tens <= 13 ? "th" : ones === 1 ? "st" : ones === 2 ? "nd" : ones === 3 ? "rd" : "th";
  return `${v}${suffix}`;
}

const TYPE = /^gsc(?:-([1-9]\d{0,2}))?$/;

/** A document type that is a General Service Conference's: "gsc-77", "gsc". */
export const isGscType = (key) => TYPE.test(String(key || ""));

/** A Conference type's number: "gsc-77" → 77; "gsc" (no number) and any other type → 0. */
export function gscNumber(key) {
  const m = TYPE.exec(String(key || ""));
  return m && m[1] ? Number(m[1]) : 0;
}

/** A committee Drive file's Conference type: "gsc-77" (the folder's number, extra.gsc), "gsc" (a Conference folder
 *  without one), "" (a file of another folder). */
export function gscType(item) {
  if (String((item && item.category) || "").toLowerCase().trim() !== "gsc") return "";
  const n = Number(item.extra && item.extra.gsc);
  return Number.isInteger(n) && n >= 1 && n <= 999 ? `gsc-${n}` : "gsc";
}

/** A Conference type's words in a language: { label: "77th General Service Conference", short: "77th GSC" } ("gsc":
 *  "General Service Conference", "GSC"). `translate(key, lang, vars)` — the site's translateKey. */
export function gscWords(translate, key, lang) {
  const n = gscNumber(key);
  if (!n) return { label: translate("library.cat.gsc", lang), short: translate("library.cat.gsc_short", lang) };
  const nth = ordinal(n, lang);
  return { label: translate("library.cat.gsc_n", lang, { nth }), short: translate("library.cat.gsc_short_n", lang, { nth }) };
}

/** Where a Conference type sorts among its own: the newest Conference first ("gsc-78", "gsc-77"), a folder without a
 *  number last — a fraction below 1, added to the type's place in a list. */
export function gscRank(key) {
  const n = gscNumber(key);
  return n ? (1000 - Math.min(n, 999)) / 10000 : 0.5;
}
