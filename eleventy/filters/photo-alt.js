// The /photos/ albums' alt text (since round 35). Auto-loaded by eleventy.config.js.
//
//   photoAlts(items, album, lang)  an album's photos → each one's words (photoAlt, below), in order; when several
//                                  photos of the album have the same words, each gets its place among them —
//                                  "Grapevine, November 1960 (2 of 4)", "Panel 75 Displays (12 of 66)"
//                                  (committee.photos.alt_nth) — so no two links of an album share one name (a
//                                  screen reader's list of links; the photos are different pictures).
//   photoAlt(title, album, lang)   a photo's title (its Drive file name, without the extension) → the words for its
//                                  picture's alt text (and the photo link's "Open photo: …"). A title that is a
//                                  file name — a YYYY-MM or YYYY-MM-DD date first, then dash-separated words, no
//                                  spaces: "1951-10-Gv-Report-00", "1960-11-Gv-03-Intl-Long-Beach-01" — says nothing
//                                  to a screen reader or an image search, and the English file names showed on
//                                  /es/photos/ too. Such a title becomes the magazine (a "Gv" word: Grapevine; "Lv":
//                                  La Viña) or else the album's title, and the month and year in the page language:
//                                  "Grapevine, October 1951" / "Grapevine, octubre de 1951", "Historical Archive,
//                                  December 1955". Nothing else of the file name is kept: its other words can be
//                                  anything — a person's name among them ("…-Western-Union-Eisenhower"), and the
//                                  site never puts a name in alt text. A month "00" (or none that is a month) leaves
//                                  the year alone; a day is never said (most of these are magazine pages, dated by
//                                  their issue's month). Any other title is kept as it is: the owner's own words
//                                  ("Panel 75 Displays", "Austria Gemeinsam 1993-09").
//
//   worldAlt(name, lang)           (round 50) the words for a cover of another country's AA magazine — an album
//                                  config/site.yml booth.photos.world names ("International-Equivalent") — from its
//                                  file name, "Country_Magazine_Date" ("Canada_La-Vigne-AA_1993-04-05.jpg"): "La Vigne
//                                  AA, Canada, April–May 1993" / "La Vigne AA, Canadá, abril–mayo de 1993" — the
//                                  magazine's name as written (a proper noun), the country and the date in the page's
//                                  language, never the file's hyphens (they read "Canada La-Vigne-AA 1993-04-05", the
//                                  same English words on /es/). photoAlts uses it for a photo of such an album (its 4th
//                                  argument: the album names); the booth's slides say the same with " · "
//                                  (eleventy/filters/booth.js worldCaption, which takes COUNTRY_ES and SEASONS from here).
//
// The visible caption and the slideshow's title keep the file's name (they are what the committee called it;
// renaming the file on Drive changes all of them).

const FILE_NAME = /^(\d{4})-(\d{2})(?:-(\d{2}))?((?:-[\p{L}\p{N}]+)+)$/u;
const MAGAZINES = { gv: "Grapevine", lv: "La Viña" };

/* "1951-10-Gv-Report-00" → { year: 1951, month: 10, words: ["Gv", "Report", "00"] }; null for any other title */
export function fileNameParts(title) {
  const m = FILE_NAME.exec(String(title || "").trim());
  if (!m) return null;
  const year = Number(m[1]), month = Number(m[2]);
  if (year < 1900 || year > 2099) return null;
  return { year, month: month >= 1 && month <= 12 ? month : 0, words: m[4].slice(1).split("-") };
}

export function photoAlt(title, album, lang, fmtDate) {
  const t = String(title || "").trim();
  const parts = fileNameParts(t);
  if (!parts) return t;
  const mag = parts.words.map((w) => MAGAZINES[w.toLowerCase()]).find(Boolean);
  const what = mag || String(album || "").trim();
  const ym = parts.year + "-" + String(parts.month).padStart(2, "0");
  const when = parts.month && fmtDate ? fmtDate(ym, lang === "es" ? "es" : "en", "month") : String(parts.year);
  return what ? what + ", " + (when || parts.year) : when || String(parts.year);
}

// The Spanish names of the countries in the album of other countries' AA magazines (a country not here keeps its
// English name on the Spanish page and slides): every one of its files today, and a few more that may come
export const COUNTRY_ES = Object.freeze({
  "australia": "Australia", "austria": "Austria", "belgium": "Bélgica", "brazil": "Brasil", "canada": "Canadá",
  "colombia": "Colombia", "denmark": "Dinamarca", "el salvador": "El Salvador", "germany": "Alemania", "iceland": "Islandia",
  "india": "India", "ireland": "Irlanda", "italy": "Italia", "japan": "Japón", "mexico": "México", "netherlands": "Países Bajos",
  "new zealand": "Nueva Zelanda", "norway": "Noruega", "poland": "Polonia", "portugal": "Portugal", "russia": "Rusia",
  "scotland": "Escocia", "south africa": "Sudáfrica", "spain": "España", "sweden": "Suecia", "switzerland": "Suiza",
  "uk": "Reino Unido", "uruguay": "Uruguay",
  "argentina": "Argentina", "chile": "Chile", "costa rica": "Costa Rica", "england": "Inglaterra", "finland": "Finlandia",
  "france": "Francia", "guatemala": "Guatemala", "peru": "Perú", "united kingdom": "Reino Unido", "wales": "Gales",
});
export const SEASONS = Object.freeze({
  spring: { en: "Spring", es: "primavera" }, summer: { en: "Summer", es: "verano" }, fall: { en: "Fall", es: "otoño" },
  autumn: { en: "Autumn", es: "otoño" }, winter: { en: "Winter", es: "invierno" },
});
const oneLine = (s) => String(s ?? "").replace(/\s+/g, " ").trim();
// a file name's words: a hyphen between them is a space ("New-Zealand" → "New Zealand")
const nameWords = (s) => oneLine(String(s).replace(/-+/g, " "));
const MONTH_FMT = { en: new Intl.DateTimeFormat("en-US", { month: "long", timeZone: "UTC" }),
  es: new Intl.DateTimeFormat("es-US", { month: "long", timeZone: "UTC" }) };
const monthWord = (m, lang) => MONTH_FMT[lang === "es" ? "es" : "en"].format(new Date(Date.UTC(2000, m - 1, 15)));

// English ordinal ending: 1st, 2nd, 3rd, 4th … 11th, 12th, 13th … 21st
const ordinalTail = (n) => (n % 100 >= 11 && n % 100 <= 13 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th");

/* One part of the date in such a file name: "1992-08" → "August 1992" / "agosto de 1992"; "1997-01-02" (two months)
   → "January–February 1997" / "enero–febrero de 1997"; "1998" as it is; "No2" → "No. 2" / "n.º 2"; "1991-Spring" →
   "Spring 1991" / "primavera de 1991"; "20th-Anniversary" → "20th Anniversary" / "20.º aniversario"; anything else its
   words. */
function worldDate(part, lang) {
  const es = lang === "es";
  let m = /^(\d{4})-(\d{2})(?:-(\d{2}))?$/.exec(part);
  if (m) {
    const a = Number(m[2]), b = m[3] ? Number(m[3]) : a;
    if (a >= 1 && b >= a && b <= 12) {
      const months = b > a ? `${monthWord(a, lang)}–${monthWord(b, lang)}` : monthWord(a, lang);
      return es ? `${months} de ${m[1]}` : `${months} ${m[1]}`;
    }
  }
  if (/^\d{4}$/.test(part)) return part;
  m = /^no\.?(\d+)$/i.exec(part);
  if (m) return es ? `n.º ${Number(m[1])}` : `No. ${Number(m[1])}`;
  m = /^(\d{4})-([a-z]+)$/i.exec(part);
  const season = m && SEASONS[m[2].toLowerCase()];
  if (season) return es ? `${season.es} de ${m[1]}` : `${season.en} ${m[1]}`;
  // an anniversary issue ("20th-Anniversary"): "20th Anniversary" / "20.º aniversario"
  m = /^(\d{1,3})(?:st|nd|rd|th)[-\s]?anniversary$/i.exec(part);
  if (m) return es ? `${Number(m[1])}.º aniversario` : `${Number(m[1])}${ordinalTail(Number(m[1]))} Anniversary`;
  return nameWords(part);
}

/** A cover of another country's AA magazine, from its file name ("Belgium_Partage_1992-08.jpg") → "Partage, Belgium,
 *  August 1992" / "Partage, Bélgica, agosto de 1992"; null when the name is not "Country_Magazine[_Date…]". */
export function worldAlt(name, lang) {
  const parts = String(name ?? "").replace(/\.[A-Za-z0-9]{2,5}$/, "").split("_").map((x) => x.trim()).filter(Boolean);
  if (parts.length < 2) return null;
  const country = nameWords(parts[0]);
  const place = lang === "es" ? COUNTRY_ES[country.toLowerCase()] || country : country;
  const when = parts.slice(2).map((x) => worldDate(x, lang)).filter(Boolean).join(", ");
  return [nameWords(parts[1]), place, when].filter(Boolean).join(", ") || null;
}

// (a Drive folder's name, as booth.photos names it: capitals ignored, and every folder inside it — "Historical
// Archive / 1960": the sync joins the folders below photos/ with " / ")
const foldName = (s) => oneLine(s).toLowerCase();
function inAlbums(names, item) {
  const x = (item && item.extra) || {};
  const folder = foldName(x.album || (Array.isArray(x.path) ? x.path.slice(1).join(" / ") : ""));
  return !!folder && names.some((n) => folder === n || folder.startsWith(`${n} / `));
}

/* An album's photos → their words (photoAlt — or, in an album of other countries' magazines (`world`: the album names
   of config/site.yml booth.photos.world), worldAlt from the photo's file name), a repeated one with its place:
   nth(words, n, total) */
export function photoAlts(items, album, lang, fmtDate, nth = (w, n, total) => `${w} (${n}/${total})`, world = []) {
  const names = (Array.isArray(world) ? world : world ? [world] : []).map(foldName).filter(Boolean);
  const alts = (Array.isArray(items) ? items : []).map((p) => {
    const it = p && (p.item || p);
    const own = names.length && inAlbums(names, it) ? worldAlt(it.extra && it.extra.name, lang) : null;
    return own || photoAlt(p && p.title, album, lang, fmtDate);
  });
  const total = new Map(), seen = new Map();
  for (const a of alts) total.set(a, (total.get(a) || 0) + 1);
  return alts.map((a) => {
    if (!a || total.get(a) < 2) return a;
    const n = (seen.get(a) || 0) + 1;
    seen.set(a, n);
    return nth(a, n, total.get(a));
  });
}

export default function (eleventyConfig, helpers = {}) {
  const nth = (lang) => (title, n, total) => (helpers.translateKey
    ? helpers.translateKey("committee.photos.alt_nth", lang, { title, n, total }) : `${title} (${n}/${total})`);
  eleventyConfig.addFilter("photoAlts", (items, album, lang, world) => photoAlts(items, album, lang, helpers.fmtDate, nth(lang), world));
}
