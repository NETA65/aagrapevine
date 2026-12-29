// Home-page filters (owned by the home page). Auto-loaded by eleventy.config.js.
// Every filter is defensive: the synced data may be empty, partial or odd
// (e.g. a crawled link titled just "Read"), and the home page must still look good.
//
// Dev tip: HOME_EMPTY=1 npx @11ty/eleventy …  renders the home page as if every
// data file were empty (to check the empty states). It only affects templates that
// read data through `db | homeData`, i.e. the home page.
//
// Podcast / video titles on the home page use the shared `mediaTitle` filter
// (eleventy/filters/media.js), so they read exactly like /listen/ and /watch/.

// The end of a Central-time day (an all-day event is upcoming through its last day), who holds an event and the time
// range /events/ writes (clockRange). (Where a home event links: its own page — evHref, eleventy/filters/event-links.js,
// since round 37.)
import { eventEndMs, eventHost, clockRange, timeNotListedLabel } from "./committee.js";
// the site's time zone: config/site.yml site.timezone (America/Chicago)
import { TZ } from "../../eleventy.config.js";
// an event over several days, not one that only runs past midnight: the rule of every page
import { spansDays, ymdOf } from "../central-time.js";
// the newest issue of a magazine and a story's magazine: one choice for Home and the presentations' covers
import { latestIssue, magazineOf } from "../latest-issue.js";
// a video's kind and the kinds Watch lists by default (videos and Shorts): Home's video strip picks one of those first
import { videoKind, WATCH_DEFAULT_KINDS } from "./media.js";

const LOCALES = { en: "en-US", es: "es-US" };
const DAY = 864e5;

// Link texts that say nothing about the item ("Read", "Leer más", "Download" …).
const JUNK_TITLE = /^(read|read more|read here|more|learn more|click here|here|download|download here|pdf|view|view pdf|open|link|leer|leer m[aá]s|m[aá]s|aqu[ií]|haga clic aqu[ií]|haz clic aqu[ií]|descargar|desc[aá]rgalo|ver|ver pdf|abrir|enlace|untitled|sin t[ií]tulo)$/i;

// Link texts like "Read more news here" / "Lee más noticias aquí".
const JUNK_PREFIX = /^(read more|learn more|click here|lee m[aá]s|leer m[aá]s|haz clic|haga clic)(\s.{0,20})?$/i;

// Podcast/video title tail "[Season 11, Episode 12]" / "[Temporada 11, Episodio 12]" —
// ignored when matching a podcast episode with its YouTube upload (titleKey below).
// The pattern stays broad on purpose (any trailing bracket mentioning a season/episode).
const SEASON_TAIL = /\s*[[(][^\])]*(season|temporada|episod)[^\])]*[\])]\s*$/i;

// Magazine sections that carry the issue's theme ("Featured Section", "Sección Especial" …).
const FEATURED_SECTION = /featured|special|especial|destacad/i;

// "2026-09-23" for a moment in time, as a calendar day in Central time (the site's time zone: central-time.js ymdOf).
function ymdCentral(ms) {
  return ymdOf(ms, TZ) || new Date(ms).toISOString().slice(0, 10);
}
// "2026-09-23" minus 60 days → "2026-07-25"
function ymdMinus(ymd, days) {
  const [y, m, d] = String(ymd).split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d - days)).toISOString().slice(0, 10);
}

const MONTHS = {
  // lower-case month names (en + es) → 0-based month index
  january: 0, february: 1, march: 2, april: 3, may: 4, june: 5, july: 6, august: 7, september: 8, october: 9, november: 10, december: 11,
  enero: 0, febrero: 1, marzo: 2, abril: 3, mayo: 4, junio: 5, julio: 6, agosto: 7, septiembre: 8, setiembre: 8, octubre: 9, noviembre: 10, diciembre: 11,
};

export default function (eleventyConfig, helpers) {
  const { toDate, pickLang, translateKey } = helpers;

  const time = (v) => { const d = toDate(v); return d ? d.getTime() : 0; };
  const itemTime = (i) => (i ? time((i.extra && i.extra.start) || i.date || i.first_seen) : 0);
  const byNewest = (a, b) => itemTime(b) - itemTime(a);
  const alive = (i) => i && typeof i === "object" && i.status !== "gone";
  // Lists from the data files: anything that isn't an array counts as empty.
  const arr = (x) => (Array.isArray(x) ? x : []);
  const pubOf = magazineOf;

  function goodTitle(item) {
    const t = String((item && item.title) || "").replace(/[\s.…:!»«"'“”→>-]+$/g, "").replace(/^[\s«"'“]+/, "").trim();
    return t.length >= 3 && !JUNK_TITLE.test(t) && !JUNK_PREFIX.test(t);
  }

  // Normalized title without the season/episode tail (to spot a podcast episode and its YouTube upload).
  const titleKey = (i) => String((i && i.title) || "").toLowerCase().replace(SEASON_TAIL, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim();

  // Monday-based week number — used to rotate evergreen lists once a week
  // (stable within a week, so daily builds don't reshuffle the page).
  const weekSeed = () => Math.floor((Date.now() + 3 * DAY) / (7 * DAY));

  /* All data the home page reads goes through this, so HOME_EMPTY=1 can blank it. */
  eleventyConfig.addFilter("homeData", (db) => {
    if (!process.env.HOME_EMPTY) return db || {};
    const out = {};
    for (const k of Object.keys(db || {})) out[k] = { updated: null, items: [] };
    out.status = { generated: null, sources: [], items: [] };
    return out;
  });

  /* Next-meeting date for the compact meeting card, without the year (the next meeting is
     at most a few weeks away): "Wednesday, October 21" / "Miércoles, 21 de octubre".
     home.js writes the same format when it moves on to the following meeting. */
  eleventyConfig.addFilter("homeMeetingDate", (v, lang = "en") => {
    const d = toDate(v);
    if (!d) return "";
    let s = new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { weekday: "long", month: "long", day: "numeric", timeZone: TZ }).format(d);
    if (lang === "es") s = s.charAt(0).toUpperCase() + s.slice(1);
    return s;
  });

  /* Latest issue of a publication ("gv" | "lv") for the page language:
     { key, label, topic, topicLang, cover, url, total, items[], from[] }.
     `issues` = articles.json `issues` (cover, theme + its translation, issue page URL).
     Stories: the issue's featured section first, then other stories, departments
     ("Letter from the Editor", "Dear Grapevine" …) last. A brand-new issue with fewer than 2 stories yet (its
     record synced before its stories) is padded with the newest stories of earlier issues; `from` says, for each
     of `items`, null (the issue's own) or { label } — the earlier issue's name ("" when it has none) —, so the
     column says "From the November–December 2026 issue" on those rows: the new issue's name, theme, cover and
     link above them never pass for theirs. */
  eleventyConfig.addFilter("homeLatestIssue", (articles, pub, n = 5, issues = [], lang = "en") => {
    // the newest issue: eleventy/latest-issue.js, the choice the presentations' covers (`cover:`) make too
    const { key, meta, stories: issue, all: list } = latestIssue(articles, issues, pub);
    const keyOf = (a) => (a.extra && a.extra.issue_key) || String(a.date || "").slice(0, 7);
    const first = issue[0] || null;
    if (!meta && !issue.length) return { key: "", label: "", topic: "", topicLang: "", cover: "", url: "", total: 0, items: [], from: [] };

    const good = issue.filter(goodTitle);
    const featured = good.filter((a) => !(a.extra && a.extra.department) && FEATURED_SECTION.test(String((a.extra && a.extra.section) || "")));
    const regular = good.filter((a) => !(a.extra && a.extra.department) && !featured.includes(a));
    const depts = good.filter((a) => a.extra && a.extra.department);
    const withTeaser = (xs) => [...xs.filter((a) => a.summary), ...xs.filter((a) => !a.summary)];
    // Up to three featured stories, then the rest (a mix of sections reads better than 5 of one kind).
    const ranked = [...withTeaser(featured).slice(0, 3), ...withTeaser(regular), ...withTeaser(featured).slice(3), ...withTeaser(depts)];
    const items = ranked.slice(0, n);
    if (items.length < Math.min(2, n)) {
      // A brand-new issue with hardly any stories yet: pad with the previous issue.
      for (const a of list.filter((x) => keyOf(x) !== key && goodTitle(x)).sort(byNewest)) {
        if (items.length >= n) break;
        items.push(a);
      }
    }

    // Theme: from the issue record (with its translation); else only if the stories agree.
    let topic = "", topicOrig = "", topicLang = "";
    if (meta && meta.theme) {
      topicOrig = String(meta.theme);
      topic = String(pickLang(meta, "theme", lang) || topicOrig);
    } else {
      const topics = [...new Set(issue.map((a) => a.extra && a.extra.topic).filter(Boolean))];
      if (topics.length === 1) {
        topicOrig = String(topics[0]);
        topic = String((first && pickLang(first, "topic", lang)) || topicOrig);
      }
    }
    const origLang = (meta && meta.lang) || (first && first.lang) || (pub === "lv" ? "es" : "en");
    // Not translated (yet): mark the original language so screen readers pronounce it right.
    if (topic && topic === topicOrig && origLang !== lang) topicLang = origLang;

    const rawLabel = (meta && meta.label) || (first && first.extra && first.extra.issue_label) || "";
    // a padded story's issue: its own label, else its issue record's
    const labelOf = (a) => {
      const own = a.extra && a.extra.issue_label;
      if (own) return String(own);
      const rec = (issues || []).find((m) => m && m.key && m.key === keyOf(a) && (m.publication === pub || String(m.id || "").startsWith(pub + ":")));
      return rec && rec.label ? String(rec.label) : "";
    };
    return {
      key,
      label: rawLabel,
      topic,
      topicLang,
      // Only the portrait front cover the sync keeps (scripts/sync/articles.py, from the editor's letter) — never the
      // issue's `image`: that is the hub's wide 3:2 hero banner, which the 480 × 686 frame would crop into a "cover"
      // that is not one. No cover yet → the column's drawn grapes (index.njk magColumn).
      cover: (meta && meta.cover) || "",
      url: (meta && meta.url) || (first && first.extra && first.extra.issue_url) || "",
      total: issue.length,
      items,
      from: items.map((a) => (keyOf(a) === key ? null : { label: labelOf(a) })),
    };
  });

  /* Localize an issue label like "October 2026" or "Septiembre / Octubre 2026":
     en "October 2026" · "September–October 2026"; es "octubre de 2026" · "septiembre–octubre de 2026"
     (lower case: the label is used inside sentences such as "Edición de …"). */
  eleventyConfig.addFilter("homeIssueLabel", (label, lang = "en") => {
    const s = String(label || "");
    const found = [];
    for (const m of s.toLowerCase().matchAll(/[a-záéíóú]+/g)) if (MONTHS[m[0]] !== undefined) found.push(MONTHS[m[0]]);
    const year = (s.match(/\b(19|20)\d{2}\b/) || [])[0];
    if (!found.length || !year) return s;
    const loc = LOCALES[lang] || "en-US";
    const name = (mi) => {
      const t = new Intl.DateTimeFormat(loc, { month: "long", timeZone: "UTC" }).format(new Date(Date.UTC(2020, mi, 15)));
      return t.charAt(0).toUpperCase() + t.slice(1);
    };
    const months = [...new Set(found)].slice(0, 2).map(name).join("–");
    return lang === "es" ? `${months.toLowerCase()} de ${year}` : `${months} ${year}`;
  });

  /* Upcoming events for the home page, shown by date. The very next committee meeting is already
     in the hero, so it is skipped. The NEXT date of every monthly recurring event WE hold (config/site.yml
     `recurring_events:`, e.g. the booth at CityWide Dallas) always keeps a place — even when several one-off
     events come sooner — and only its next date (one series never fills several places); our online
     Grapevine Meeting is in the hero instead (heroSeries, below).
     A series La Viña or Grapevine holds themselves (`host: lv` / `gv`: La Viña's monthly workshop on
     Zoom) keeps no place of its own: its next date competes by date like a one-off event, so it never
     pushes off one of our workshops that comes sooner (it is theirs, shown with the GV & LV calendars).
     The other places go to the soonest one-off events (workshops, assemblies …); a place still free
     takes at most ONE more committee meeting (a row of identical monthly meetings says little).
     heroSeries (optional, round 30): the key of a series of ours the hero already shows — index.njk passes
     "grapevine-meeting" when the hero has the next Grapevine Meeting's card: that series keeps no place here
     (none of its dates: a later date would only repeat the hero's card), so its place goes to another event;
     its dates stay on /events/. Without it (the series has no date to come) the row is as before. */
  const isYmd = (v) => /^\d{4}-\d{2}-\d{2}$/.test(String(v || ""));
  const evStart = (e) => time((e.extra && e.extra.start) || e.date);
  // When an event is over: committee.js eventEndMs — the rule of /events/, the monthly toolkit and the
  // report too: an all-day event at midnight Central after its LAST day (an assembly Fri–Sun stays upcoming
  // all Sunday); a timed one at its end (no end: one hour after the start).
  const evEnd = (e) => eventEndMs(e);
  eleventyConfig.addFilter("homeEvents", (events, next, n = 4, heroSeries = "") => {
    const now = Date.now();
    const nextT = next && next.start ? time(next.start) : 0;
    const series = new Set();
    const seriesOf = (e) => String((e.extra && e.extra.series) || e.id);
    const up = arr(events).filter((e) => alive(e) && evStart(e) && evEnd(e) >= now)
      .filter((e) => !(e.category === "committee" && nextT && Math.abs(evStart(e) - nextT) < 36 * 3600e3))
      .filter((e) => !(heroSeries && e.category === "recurring" && seriesOf(e) === String(heroSeries)))
      .sort((a, b) => evStart(a) - evStart(b))
      .filter((e) => {
        if (e.category !== "recurring") return true;
        const k = seriesOf(e);
        if (series.has(k)) return false;
        series.add(k);
        return true;
      });
    // our own series (a host's series is theirs: eventHost "lv" / "gv" — it takes its turn with the one-off events)
    const ownSeries = (e) => e.category === "recurring" && !eventHost(e);
    const monthly = up.filter(ownSeries);                                                // next date of each series
    const oneOff = up.filter((e) => !ownSeries(e) && e.category !== "committee");
    // Every series of ours keeps a place, but one place always stays for the soonest one-off event.
    const reserved = monthly.slice(0, Math.max(0, n - (oneOff.length ? 1 : 0)));
    const pick = [...reserved, ...oneOff.slice(0, n - reserved.length)];
    const committee = up.find((e) => e.category === "committee");
    if (pick.length < n && committee) pick.push(committee);
    return pick.sort((a, b) => evStart(a) - evStart(b));
  });

  /* The moment a home-page event is over (the same evEnd homeEvents uses — the instant /events/ writes as
     its card's data-cm-expire and the toolkit as data-mp-over), as an ISO instant for the card's
     data-gv-expire: src/assets/js/app.js (GV.expire) hides the card once it has passed, so a page read
     between the daily builds (or kept for offline use) never lists an event that has ended. "" when the
     event has no usable date. */
  eleventyConfig.addFilter("homeEventEnd", (e) => {
    const t = e && evStart(e) ? evEnd(e) : NaN;
    return Number.isFinite(t) && t > 0 ? new Date(t).toISOString() : "";
  });

  /* How a home-page event card shows its date, time and place (the same rules as /events/):
     { tile: {mon, day, wd, range}, srDate, when, location, tba, tentative, multiDay, online }.
     An event over several days (an Area assembly Fri–Sun) gets a date RANGE — on the tile
     ("MAR · 19–21 · Fri–Sun") and as its "when" line ("Fri, Mar 19 – Sun, Mar 21, 2027");
     the place is in the page language (content/events `location_es` → i18n.location). An event with
     no place but an online link (La Viña's monthly workshop on Zoom) says where in words instead —
     `online`: "Online on Zoom" / "En línea por Zoom", as its card on /events/ does. */
  eleventyConfig.addFilter("homeEventInfo", (e, lang = "en", site = null) => {
    const x = (e && e.extra) || {};
    const loc = LOCALES[lang] || "en-US";
    const s = x.start || (e && e.date) || "";
    const dateOnly = !!x.all_day || isYmd(s);
    const ymdOf = (v) => (isYmd(v) ? String(v) : v ? ymdCentral(time(v)) : "");
    const startYmd = ymdOf(s);
    let endYmd = x.end ? (isYmd(x.end) ? String(x.end) : ymdCentral(time(x.end) - 1)) : startYmd;
    if (!endYmd || endYmd < startYmd) endYmd = startYmd;
    const multiDay = spansDays(startYmd, endYmd, time(x.end) - time(s), dateOnly);
    // date-only values are read at noon UTC: the same calendar day in Central time
    const at = (ymdOrIso) => (isYmd(ymdOrIso) ? new Date(ymdOrIso + "T12:00:00Z") : new Date(time(ymdOrIso)));
    const f = (d, o) => {
      try {
        const out = new Intl.DateTimeFormat(loc, { timeZone: TZ, ...o }).format(d);
        return lang === "es" && helpers.esMeridiem ? helpers.esMeridiem(out) : out;
      } catch { return ""; }
    };
    const fr = (a, b, o) => {
      try {
        const out = new Intl.DateTimeFormat(loc, { timeZone: TZ, ...o }).formatRange(a, b);
        return lang === "es" && helpers.esMeridiem ? helpers.esMeridiem(out) : out;
      } catch { return ""; }
    };
    const capital = (v) => (v ? v.charAt(0).toUpperCase() + v.slice(1) : v);
    const a = at(dateOnly ? startYmd : s);
    const b = multiDay ? (dateOnly ? at(endYmd) : new Date(time(x.end) - 1)) : a;
    const part = (d, o) => f(d, o).replace(/\./g, "");
    const tile = { mon: part(a, { month: "short" }), day: part(a, { day: "numeric" }), wd: part(a, { weekday: "short" }), range: multiDay };
    if (multiDay) {
      const mon2 = part(b, { month: "short" });
      if (mon2 !== tile.mon) tile.mon += "–" + mon2;
      tile.day += "–" + part(b, { day: "numeric" });
      tile.wd += "–" + part(b, { weekday: "short" });
    }
    let when;
    if (multiDay) {
      when = dateOnly
        ? capital(fr(a, b, { weekday: "short", month: "short", day: "numeric", year: "numeric" }))
        : capital(fr(time(s), time(x.end), { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short" }));
    } else if (dateOnly) {
      // An outside calendar that only gives a date: the time isn't listed (as on /events/), not "all day" — since round
      // 50's acceptance in its own page's words (committee.js timeNotListedLabel: "Time not announced yet", with a
      // moved date's usual time — `site`'s series —, or "Time not listed — see the organizer's page"), never "see event
      // details" (the page said nothing more)
      when = e && e.source === "calendar"
        ? timeNotListedLabel({ seriesOf: String(x.series_of || ""), linkExternal: /^https?:\/\//.test(String(e.url || "")) }, site, lang)
        : translateKey("home.all_day", lang);
    } else {
      // "7:00 – 9:00 PM CDT"; one that ends after midnight "7:00 PM – 12:00 AM CST" (as on /events/: clockRange) —
      // not Intl's "12/31/2026, 7:00 PM – 1/1/2027, 12:00 AM"; over 12 hours into the next day, the day at both
      // ends: "Fri, Oct 2, 7:00 PM – Sat, Oct 3, 12:00 PM CDT"
      const st = time(s), en = time(x.end);
      when = en > st ? capital(clockRange(st, en, lang)) : f(st, { hour: "numeric", minute: "2-digit", timeZoneName: "short" });
    }
    const srDate = multiDay
      ? capital(fr(a, b, { weekday: "long", month: "long", day: "numeric", year: "numeric" }))
      : capital(f(a, { weekday: "long", month: "long", day: "numeric", year: "numeric" }));
    const place = String(pickLang(e, "location", lang) || x.location || x.city || "").trim();
    const platform = String(x.platform || "").trim();
    const online = !place && (x.online_url || x.online === true)
      ? (platform ? translateKey("committee.events.online_on", lang, { platform }) : translateKey("committee.events.online", lang))
      : "";
    return {
      tile, when, srDate, multiDay,
      location: place,
      tba: !!place && x.location_tba === true,
      tentative: x.tentative === true,
      online,
    };
  });

  /* "Write for the magazines": half Grapevine, half La Viña, so both magazines are always invited.
     Grapevine's half: its themes with an upcoming deadline (soonest first), then its suggested topics (no
     deadline: its departments and what it always needs — only when it has fewer coming themes than places).
     La Viña's half: its soonest dated theme (its yearly themes document), then its evergreen topics, then its
     later dated themes — so La Viña's deadlines never take Grapevine's places. Each magazine's topics turn
     on their own, a different pair each week. A magazine with too few fills from the other. Shown: the
     dated themes soonest first, then the topics with no deadline (/es/ puts La Viña's first: index.njk). */
  eleventyConfig.addFilter("homeThemes", (items, n = 4) => {
    const today = ymdCentral(Date.now()); // Central-time day, like /contribute/
    const live = arr(items).filter((t) => alive(t) && t.extra && goodTitle(t));
    const due = (t) => String(t.extra.deadline || "").slice(0, 10);
    const dated = live.filter((t) => t.extra.deadline && due(t) >= today).sort((a, b) => due(a).localeCompare(due(b)));
    const evergreen = live.filter((t) => t.extra.evergreen === true && !t.extra.deadline);
    const turn = (list) => {
      if (!list.length) return [];
      const s = weekSeed() % list.length;
      return [...list.slice(s), ...list.slice(0, s)];
    };
    const isLv = (t) => pubOf(t) === "lv";
    const gvPool = [...dated.filter((t) => !isLv(t)), ...turn(evergreen.filter((t) => !isLv(t)))];
    const lvDated = dated.filter(isLv);
    const lvPool = [...lvDated.slice(0, 1), ...turn(evergreen.filter(isLv)), ...lvDated.slice(1)];
    let ng = Math.min(gvPool.length, Math.ceil(n / 2));
    const nl = Math.min(lvPool.length, n - ng);
    ng = Math.min(gvPool.length, n - nl);
    const picks = [...gvPool.slice(0, ng), ...lvPool.slice(0, nl)];
    return [...picks.filter((t) => t.extra.deadline).sort((a, b) => due(a).localeCompare(due(b))),
      ...picks.filter((t) => !t.extra.deadline)];
  });

  /* Podcast episodes for "Listen & watch": { featured, more[] }.
     Featured = newest episode of the first show in config (AA Grapevine's Podcast),
     unless it is over a month older than the newest episode of any show.
     More = the next newest, but every show gets a row: a show missing from the list (the
     other one published several in a row) replaces the oldest row of a show that has two. */
  eleventyConfig.addFilter("homeEpisodes", (items, shows = [], nMore = 3) => {
    const list = arr(items).filter((e) => alive(e) && (e.extra && (e.extra.audio_url || e.url))).sort(byNewest);
    if (!list.length) return { featured: null, more: [] };
    const showOf = (e) => String((e.extra && e.extra.show) || e.category || "");
    const mainKey = (Array.isArray(shows) && shows[0] && shows[0].key) || "gv";
    const main = list.find((e) => showOf(e) === mainKey);
    const featured = main && itemTime(list[0]) - itemTime(main) <= 30 * DAY ? main : list[0];
    const more = list.filter((e) => e !== featured).slice(0, nMore);
    const rows = (k) => (showOf(featured) === k ? 1 : 0) + more.filter((e) => showOf(e) === k).length;
    for (const e of list) {
      const k = showOf(e);
      if (!k || rows(k)) continue;
      let i = more.length - 1;
      while (i >= 0 && rows(showOf(more[i])) < 2) i--;
      if (i < 0) break;
      more.splice(i, 1, e); // e = the newest episode of the missing show
    }
    return { featured, more: more.sort(byNewest) };
  });

  /* The show record for an episode from a list of shows (episodes.json `shows`
     or config sources.podcasts), matched by key; {} when not found. */
  eleventyConfig.addFilter("homeShow", (shows, ep) => {
    const key = ep && ((ep.extra && ep.extra.show) || ep.category);
    return (key && Array.isArray(shows) && shows.find((s) => s && s.key === key)) || {};
  });

  /* Videos for the home page: regular videos (not Shorts), newest first, skipping the
     YouTube copies of the podcast episodes already shown just above (pass them as extra
     arguments: single items or arrays); at least one La Viña video when there is a recent one.
     (round 41) The kinds Watch lists by default come first — a story or an ASL share, not a weekly open meeting's
     recording or a podcast episode (Watch hides those until their chip is on; Home has the weekly open meetings'
     line and the episodes above) — so the strip's video is on the page its "All videos" link opens (/watch/, as it
     opens: usually its "Latest video"). Those two kinds only when there is no other. */
  eleventyConfig.addFilter("homeVideos", (items, n = 4, ...shown) => {
    const now = Date.now();
    const skip = new Set(shown.flat().filter(Boolean).map(titleKey));
    const list = arr(items).filter((v) => alive(v) && v.extra && v.extra.video_id && !v.extra.no_embed).sort(byNewest); // no_embed: YouTube only (config/site.yml)
    const onWatch = (v) => WATCH_DEFAULT_KINDS.includes(videoKind(v));
    const fresh = list.filter((v) => !v.extra.is_short && !skip.has(titleKey(v)));
    let pool = [...fresh.filter(onWatch), ...fresh.filter((v) => !onWatch(v))];
    if (pool.length < n) pool = [...pool, ...list.filter((v) => !pool.includes(v))];
    const out = pool.slice(0, n);
    const isLv = (v) => v.category === "lv" || v.lang === "es";
    if (n > 1 && !out.some(isLv)) {
      const lv = pool.find((v) => isLv(v) && !v.extra.is_short && now - itemTime(v) <= 365 * DAY);
      if (lv) out[out.length - 1] = lv;
    }
    return out.sort(byNewest);
  });

  /* "7:00 – 8:00 PM CDT" in Central time (an end after midnight: "7:00 PM – 1:00 AM CST" — clockRange, with the
     site's Spanish "p. m.") */
  eleventyConfig.addFilter("homeTimeRange", (start, end, lang = "en") => {
    const s = toDate(start), e = toDate(end);
    return s ? clockRange(s, e && e > s ? e : s, lang) : "";
  });

  /* Weekday name (0 = Sunday) in the page language: "Wednesday" / "miércoles". */
  eleventyConfig.addFilter("homeWeekday", (idx, lang = "en") => {
    const d = new Date(Date.UTC(2023, 0, 1 + (Number(idx) || 0), 12)); // 2023-01-01 was a Sunday
    return new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { weekday: "long", timeZone: "UTC" }).format(d);
  });

  /* The original language when EVERY item is a machine translation from that same
     language for this page (one note per list instead of a note on every row); else "". */
  eleventyConfig.addFilter("homeAllMachine", (items, lang = "en") => {
    const list = arr(items);
    if (!list.length || !list[0]) return "";
    const src = list[0].lang;
    const all = list.every((i) => i && i.lang === src && i.lang !== lang && Array.isArray(i.machine) && i.machine.includes(lang));
    return all ? src : "";
  });

  /* DAILY QUOTE card (db.quote ← scripts/sync/quote.py): the newest Grapevine Daily Quote and Cita Diaria
     de La Viña, the page language's magazine first (La Viña first on /es/). Adds `day` — the quote's OWN
     day in the page language ("September 25" / "25 de septiembre"; never "today": the
     page may be a day old when it is read, so home.js adds "Today" in the browser) — and `host`
     ("aagrapevine.org") for the "More on …" link. A quote more than `maxAgeDays` days old (its source
     stopped updating) is left out, so the card goes away instead of showing a stale "daily" quote. */
  /* The daily quotes for the home card: the page language's magazine first, only quotes of the last
     `maxAgeDays` days (Central time). `fresh` = the quote is of the build day (the server's guess for
     the link name; home.js corrects it in the visitor's browser). */
  eleventyConfig.addFilter("homeDailyQuotes", (quote, lang = "en", maxAgeDays = 2) => {
    const today = ymdCentral(Date.now());
    const cutoff = ymdMinus(today, maxAgeDays);
    const order = lang === "es" ? ["lv", "gv"] : ["gv", "lv"];
    const loc = LOCALES[lang] || "en-US";
    return arr(quote && quote.items)
      .filter((q) => q && order.includes(q.pub) && String(q.text || "").trim() && /^https?:\/\//.test(String(q.url || ""))
        && /^\d{4}-\d{2}-\d{2}$/.test(String(q.date || "").slice(0, 10)) && String(q.date).slice(0, 10) >= cutoff)
      .sort((a, b) => order.indexOf(a.pub) - order.indexOf(b.pub))
      .map((q) => {
        const ymd = String(q.date).slice(0, 10);
        let day = ymd;
        try { day = new Intl.DateTimeFormat(loc, { month: "long", day: "numeric", timeZone: "UTC" }).format(new Date(`${ymd}T12:00:00Z`)); } catch { /* keep the ISO day */ }
        let host = "";
        try { host = new URL(q.url).hostname.replace(/^www\./, ""); } catch { /* no host */ }
        return { ...q, date: ymd, day, host, fresh: ymd === today };
      });
  });
}
