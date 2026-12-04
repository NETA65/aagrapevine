// The Games section (Committee › Games: /games/…) at build time: the Meetings & contact strip every game's sheet can
// print (round 43). Auto-loaded by eleventy.config.js like every eleventy/filters/*.js: its default export registers
// the two filters below. The facts are bingo.info's (eleventy/filters/bingo.js bingoInfo: config/site.yml — the strip
// follows it by itself) and the words bingo.card.*'s (src/_i18n/bingo.json: the strip of Bingo's cards) — never a
// second copy. The strip's words, its box and its sizes are games-core.js's (infoForms, infoBox, infoGuess), run here
// as the browser runs them (eleventy/game-cores.js).
//
//   gamesInfo(info, site)        → what a game's page hands its script (base.njk, gamesWords: #gm-info → games-ui.js
//                                  contactStrip): { site (games.site: the sheets' "© 2026 …"), info (only the facts the
//                                  strip prints), words: { en, es } (only the strip's words) }
//   gamesStrip(info, L, w, opts) → the strip as the build draws it on a no-JavaScript sample sheet (macros/games.njk
//                                  contactStrip): { box (GVGames.infoBox), pt, id, h, qr, lines: [{ label, pieces }] } —
//                                  the longest words that should fit (infoGuess: the build cannot measure) — or null
//                                  (no room that narrow, or nothing to say). w: inches; opts: { large, compact, lang } (infoBox)

import { gamesCore } from "../game-cores.js";
import { translateKey } from "../../eleventy.config.js";

const isMap = (v) => !!v && typeof v === "object" && !Array.isArray(v);
const plain = (v) => JSON.parse(JSON.stringify(v));

/** bingo.card.* the strip prints, without the prefix. */
export const STRIP_WORDS = ["info_h", "gv_meeting", "gv_meeting_short", "committee_meeting", "committee_short", "write_us", "qr"];
/** bingo.info's facts the strip prints. */
export const STRIP_INFO = ["email", "site", "gvMeeting", "gvMeetingMid", "gvMeetingShortFrom", "gvMeetingMidPlain", "gvMeetingShort",
  "committeeMeeting", "committeeMeetingMid", "committeeMeetingShort"];

const wordsOf = (L) => Object.fromEntries(STRIP_WORDS.map((k) => [k, translateKey("bingo.card." + k, L)]));
const factsOf = (info) => Object.fromEntries(STRIP_INFO.map((k) => [k, (isMap(info) && info[k]) || null]));

export function gamesInfo(info, site = "") {
  return { site: String(site || ""), info: factsOf(info), words: { en: wordsOf("en"), es: wordsOf("es") } };
}

export function gamesStrip(info, lang, w, opts = {}) {
  const G = gamesCore();
  const L = lang === "es" ? "es" : "en";
  const box = G.infoBox(w, opts || {});
  const got = box ? G.infoGuess(box, G.infoForms(factsOf(info), wordsOf(L), L)) : null;
  if (!got) return null;
  const form = plain(got.form);
  return {
    box: plain(box), pt: got.pt, id: form.id, h: form.h, qr: isMap(info) && isMap(info.home) && info.home[L] ? form.qr : "",
    lines: form.lines.map((ln) => ({ label: ln.label, pieces: plain(G.infoPieces(ln.text)) })),
  };
}

export default function (eleventyConfig) {
  // {{ bingo.info | gamesInfo(games.site) | jsonScript | safe }} — src/_includes/layouts/base.njk (a game page's #gm-info)
  eleventyConfig.addFilter("gamesInfo", (info, site) => gamesInfo(info, site));
  // {% set strip = info | gamesStrip(L, w, { large: false }) %} — src/_includes/macros/games.njk contactStrip
  eleventyConfig.addFilter("gamesStrip", (info, lang, w, opts) => gamesStrip(info, lang, w, opts));
}
