// The Games section (Committee › Games: the hub /games/, src/pages/games.njk) — every game it can list, exposed as
// `games` in every template:
//   games.all       every game the site knows, in the hub's order (GAMES below): [{ slug, key, icon, kinds, group,
//                   order, url, page, shown }]
//   games.shown     the games whose page template exists (src/pages/games-<slug>.njk): the ones the hub shows
//   games.slugs     their slugs (["bingo", …]): a hub tip that names a game shows only when that game is there
//   games.print     the shown games of the "Printable games" group (Bingo, Word Search, Crossword, Missing Titles)
//   games.event     the shown games of the "At the event" group (the Prize Wheel, the Raffle number picker,
//                   Three on the Vine)
//   games.site      the site's address for a sheet's small print, as Bingo's cards print it: no https://, no www.
//                   ("grapevine.neta65.org" on the live site — GitHub's SITE_URL —; config/site.yml's site.url
//                   elsewhere, "neta65.github.io/aagrapevine")
//   games.copyright "© 2026 grapevine.neta65.org" (round 43: GVGames.copyright) with the BUILD's year in Central time —
//                   for the no-JavaScript sample sheets only (mark its line data-lastmod="skip": the year moves with the
//                   clock, not with the page); the browser works out the year whenever it draws a sheet
//                   (GVGamesUI.copyright)
//   games.contactOptional  (round 44) config/site.yml games.contact_optional — may a visitor print without the
//                   Meetings & contact strip? false (the owner's rule of December 4, 2026, and the value whenever the
//                   setting is left out or is neither true nor false — then with a build warning "[config] …"): every
//                   page a game prints carries it, answer keys too, and each game's switch is greyed out, on
//                   (macros/games.njk infoSwitch; the browser reads it from #gm-info's `optional` — Bingo's from
//                   #bingo-data's `infoOptional` — through GVGamesUI.infoAlways). true: the switch works, as in round 43.
// One entry a game:
//   slug    its address under /games/ (/games/<slug>/, /es/games/<slug>/) and its page file games-<slug>.njk
//   key     its words' key in src/_i18n/games.json: games.list.<key>.name (the card's name), .text (what it is, one
//           or two lines), .cta (the card's button)
//   icon    a Lucide icon (node_modules/lucide-static; also in src/pages/search.njk's ss-icons, for its search entry)
//   kinds   what it is for: "print" (a sheet to print or save as a PDF) and / or "screen" (played on a screen) — the
//           card's "Print" / "On screen" chips
//   group   "print" (the hub's "Printable games") or "event" ("At the event")
//   tab     (optional) the words' key of its tab in the games bar, when its card's name is too long for a tab
//           (eleventy/filters/committee.js gamesNav; else games.list.<key>.name)
// A game shows on the hub ONLY when its page template exists, so a game's page file is all it takes to add it (and
// a game whose page is not there yet is simply not listed — no link to a page that is not built). To add a game:
// how-to/games.md "Adding a game". Every game page has pageKey "games" (the menu marks Committee › Games; the
// breadcrumb reads Home › Games › <game>: base.njk).
// (Only the default export here: with a named one, Eleventy would hand the pages the module object instead.)
import fs from "node:fs";
import * as yaml from "js-yaml";
import siteData from "./site.js";
import { gamesCore } from "../../eleventy/game-cores.js";
import { nowDate } from "../../eleventy/filters/monthly.js";
import { ymdOf } from "../../eleventy/central-time.js";
import { buildWarning } from "../../eleventy/build-warnings.js";
import { contactOptional } from "../../eleventy/filters/games.js";

const GAMES = [
  { slug: "bingo", key: "bingo", icon: "grid-3x3", kinds: ["print"], group: "print" },
  { slug: "word-search", key: "word_search", icon: "text-search", kinds: ["print"], group: "print" },
  { slug: "crossword", key: "crossword", icon: "square-pen", kinds: ["print"], group: "print" },
  { slug: "missing-titles", key: "missing_titles", icon: "book-image", kinds: ["print"], group: "print" },
  { slug: "prize-wheel", key: "prize_wheel", icon: "loader-pinwheel", kinds: ["screen", "print"], group: "event" },
  { slug: "raffle", key: "raffle", icon: "ticket", kinds: ["screen"], group: "event", tab: "games.subnav.raffle" },
  // (round 52) Three on the Vine / Tres en racimo: tic-tac-toe with question cards, played on a screen — and a table
  // set to print (the board, its pieces, the question cards); its tab: "Racimo" in Spanish, the games bar's one line
  // from 768px
  { slug: "tic-tac-toe", key: "tic_tac_toe", icon: "grape", kinds: ["screen", "print"], group: "event", tab: "games.subnav.tic_tac_toe" },
];

/** games.contact_optional as written in config/site.yml (undefined when it, its section or the file cannot be read). */
function contactSetting() {
  let cfg = {};
  try { cfg = yaml.load(fs.readFileSync("config/site.yml", "utf8")) || {}; } catch { return undefined; }
  const games = cfg && typeof cfg === "object" && cfg.games && typeof cfg.games === "object" ? cfg.games : {};
  return games.contact_optional;
}

/** The site's address without https:// and www. ("grapevine.neta65.org"), as eleventy/filters/bingo.js bingoInfo
 *  writes it for the bingo cards. */
function hostOf(url) {
  return String(url || "").replace(/\/+$/, "").replace(/^https?:\/\//i, "").replace(/^www\./i, "");
}

export default function () {
  const all = GAMES.map((g, i) => {
    const page = `src/pages/games-${g.slug}.njk`;
    return { ...g, order: i + 1, url: `/games/${g.slug}/`, page, shown: fs.existsSync(new URL(`../pages/games-${g.slug}.njk`, import.meta.url)) };
  });
  const shown = all.filter((g) => g.shown);
  const site = hostOf(siteData().url);
  const contact = contactOptional(contactSetting());
  if (contact.problem) buildWarning("config", contact.problem);
  return {
    all,
    shown,
    slugs: shown.map((g) => g.slug),
    print: shown.filter((g) => g.group === "print"),
    event: shown.filter((g) => g.group === "event"),
    site,
    copyright: gamesCore().copyright(site, ymdOf(nowDate().getTime()).slice(0, 4)),
    contactOptional: contact.optional,
  };
}
