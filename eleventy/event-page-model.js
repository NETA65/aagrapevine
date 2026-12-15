// Round 37 · what an event's own page and a monthly series' page SAY beyond the event itself: its one-sentence
// lede, its quick facts, "Get ready" (the kind's presentation, its GVR/RLV Bingo card, the pages and guides that go
// with it), the next dates of its series, the next event of its kind, what else is coming up, past events like it,
// the flyers of similar events and the magazines of its month. Worked out at build time from the data alone — the
// page plan (eleventy/event-pages.js eventPagePlan: which event gets which page), the event's kind (eventKind, the
// judge's spec §4) and the data the rest of the site shows (db.drive's flyers, db.pdfs' guides, the presentations,
// the photo albums, the month models) — so an event file, a dated Drive flyer or a recurring_events
// entry added tomorrow gets a full page with every section of its kind at the next build, and nobody writes one.
// A pure module (not in eleventy/filters/, whose files are plugins whose filters must all be used —
// test_unused_code), read by the two page templates' pagination `before` (src/pages/event-share-leaf.njk,
// event-share-series.njk), which hand each page its entry (`share`):
//
//   eventPageData(full) → { pages, hubs } — memoized: one answer for the two templates of a build (the same plan,
//                         the same data); full: a template's data (db, site, languages, presentations,
//                         orientation, monthlyKeys).
//     pages[]  { lang, anchor, path, tier, ld, target, hubKey, hubPath, head, ev, kind, m }   (plan.pages)
//     hubs[]   { lang, key, path, target, head, kind, ev (its next date), series, m }         (plan.hubs)
//     m        the page's model (below) — plain data: the other events as small copies (mini), never a page of the
//              plan, so no cycle (Eleventy deep-copies a pagination's items: a cycle would never end)
//
// The model gives TRANSLATION KEYS and values; the templates translate them (src/_includes/partials/event-page.njk,
// macros/event-page.njk — every key in src/_i18n/evpage.json, evkind.json):
//   mode        "event" | "series"
//   summary     an event that is over: its summary without how to join (else "": the page shows the whole text)
//   lede        { key ("evpage.lede.*"), when, from, to, place, platform, recurrence, next, cal (since round 43: whose
//               calendar an outside event is from, "evpage.lede.cal_gv" / "cal_lv", else ""), hybrid (a platform for
//               "You can also join online …", else ""), held ("evpage.lede.es", "…_past" once it is over: only for
//               an event the data says is held in Spanish — never a guess that the others are in English; "" too when
//               its title says its language), org (the organizer's name in the page's language: our committee's
//               committee_es on a Spanish page — orgName —, since round 50 another group's own Spanish name with its
//               article, "el Comité Permanente de La Viña del Distrito 90" — committee.js organizerArticle —, else
//               ""), orgKey ("evpage.lede.org", "…_past"; our committee: "evpage.lede.org_ours", "…_past" — "It is
//               organized by the …"), moved (since round 50: the usual day a date the host moved stands in for,
//               "Thursday, December 24, 2026" — evpage.lede.moved —, else "") } — one plain sentence for people,
//               search engines and AI answers alike; never a meeting link, ID or code (only the platform's name),
//               never a person's name
//   facts       [{ k ("what" | "when" | "where" | "district" | "language" | "organizer" | "cost" | "who" | "repeats" |
//               "contact"),
//               v (a value) | vKey (a key to translate) | vOnline (a platform: "Online on …"), href, ext (outside),
//               mail, map (a map link: an upcoming event held at a real address), iso (since round 50, an event's
//               "when": its start for machines — a <time datetime> —: isoOf) }]. An event's "when" is in its own
//               page's words (committee.js ownWhen: never "Time not listed — see event details" on its own page)
//   banners     { past, tentative, partOf ({ title, href }: its series' page) }
//   crumbs      [{ key | label, href }] — Home › Events › [its series ›] (the page itself last, no link): the visible
//               breadcrumb, and (since round 43) the site graph's BreadcrumbList too (base.njk ldTrail)
//   prep        { heading ("evpage.sec.prep", "evpage.sec.more" once it is over), deck ({ id, href (start it:
//               /orientation/?present=<id>), card (/orientation/#pres-<id>), title, summary, minutes, close } | null),
//               bingo (bingoHref: the builder filled in — upcoming events only), bingoOnline (round 50: held online
//               only — onlineOnly —: its card says "print them, or share them on screen", not "print and bring"),
//               resources: [{ id, labelKey, label,
//               textKey, text (its line as written: a GVR / RLV 101 lesson's own summary, when there is no textKey),
//               href, ext, icon, links: [{ href, labelKey, label, vars, ext, file (a file of the site — the deadlines'
//               .ics —: the template gives it its language, `| lurl(lang)`, once the build knows which files it
//               writes in each language) }] }] }
//   hero        the line under an event's title (since round 43 the title names the day, so this one names the day of the
//               week and the time, "Wednesday · 7:00 – 8:00 PM CST"; several days: their range; since round 50 the time
//               in its own page's words — ownTimeLabel) — a series' page: its rule
//   heroIso     (round 50) the hero line's day for machines (isoOf: its <time datetime>), "" on a series' page
//   held        (round 50) the language its Quick facts say ("en" | "es" | "both" | "": languageOf) — its Event's
//               inLanguage (event-page.njk: cmEventPageLd)
//   when        (round 50) its day and time in its own page's words (its share text), a series' page: its rule
//   dates       a series' next dates (its page's list; a date page's too, its own marked) → [mini]. Since round 43 a
//               date's page lists the DATES_SHOWN dates around its own (datesAround) — one that is months ahead listed
//               the series' next six, never itself —: its own list, and links to its neighbours
//   datesNear   those dates start after the series' next one: the list is "Dates around this one", not "Next dates"
//   every       a series' page only (since the events list's redesign): EVERY date of it still to come, by year —
//               { years: [{ year, notes, dates: [{ anchor, label ("Sat, Dec 12"), tail (", 2026 — <the series>": said to
//               screen readers and search engines, a link's words must make sense alone), href (its own page, "" when
//               it has none), moved (a date the host moved) }] }] } | null (an event's page). A year's notes: what
//               changed about its dates (event-list.js seriesNotes — a date moved, cancelled, a month the rule skips,
//               through the last date), so "Not held on Dec 24" is under its year; a year with notes and no date has
//               its own.
//   pastDates   a series' page only (since round 43): its dates that are over and still have a page, newest first →
//               [{ anchor, label ("Sat, Nov 14, 2026"), tail (" — <the series>", as above), href }] ([] on an event's page)
//               (since round 50 each of these dates — `every`'s too — has its iso: a <time datetime> around its label)
//   nextSame    the next event of the same kind (mini) | null — since round 50 one starting AFTER this one (relatedEvents
//               `after`): never an earlier event under "Next <kind>"
//   coming      the next events of any kind (mini × ≤ 3) — on the page of a series' date still to come (since round 43)
//               the nearest to ITS day, within AROUND_DAYS of it, "Around this date" (comingNear): the same next three on
//               each of 25 dates of a series said nothing about any of them
//   meeting     the committee's next meeting ({ when, start }: its day and time — its page is /meetings/#committee-meeting)
//               — under "Around this date" the committee meeting of that date's own month ({ when: with its year, href:
//               that date on the committee's dates page }; none listed, or it is over: null)
//   pastSame    past events of the same kind (mini × ≤ 3, newest first)
//   flyers      flyers of similar events (Drive: [{ title, titleLang, view, preview, thumb }] × ≤ 4, never its own)
//   flyer       a series page's own flyer ({ view, preview, thumb }) | null
//   month       { key, current (this month), toolkit (/monthly/<key>/ when the toolkit has it), gv, lv ({ pub,
//               label, theme, themeLang, url, ext (url is on another site), cover, soon }) } | null — the magazines of
//               the event's month (monthly.js monthModel: an issue not out yet has its theme and "Coming soon"; since
//               round 50 one that is out — its stories on the site — never, even before its own page is known: url is
//               then /read/'s newest issue, or the magazine's issues page)
//   latest      "gv" when the page shows Grapevine's newest issue too (the Grapevine Meeting: we read from it)
//   mini        { href, title, when, iso, tile, location, locationTba, isOnline, platform, tone, tentative, thumb,
//               current } — another event as a small card (its own page); a date in its own series' list leaves out
//               what every date shares (title and location ""): its day and time are its name. (round 50) `when` in an
//               event page's words (ownWhen), `iso` its start for machines (isoOf)
//
// Never `?booth=start&bs=…` (booth.js: `bs` REPLACES the settings that device keeps for its booth — the event's name,
// the languages, the slides). The "Booth display" link is the About page's #booth section (its preview, its own
// "Start" and Settings buttons, its words); its "Start the display" link is /about/?booth=start with NO `bs`: the
// show opens at once with the settings the device already has (or the defaults), and changes none of them
// (booth.js startPage: only a `bs` value is ever saved).
import { eventPagePlan, relatedEvents, bingoHref } from "./event-pages.js";
import {
  eventOrganizer, isCommitteeOrganizer, eventPlace, driveMatch, photoAlbums, flyerLinks,
  withoutJoinDetails, withoutJoinValues, normalizeEvents, ownPageOf, platformOf, placeWords, cityAlone, committeeDatesPage,
  localIso, ownTimeLabel, ownWhen, seriesNextWords, organizerArticle, movedFromYmd,
} from "./filters/committee.js";
import { eventTone } from "./filters/event-tone.js";
import { seriesNotes, heldInSaid } from "./filters/event-list.js";
import { cancelledPages } from "./cancelled-pages.js";
import { writerKit } from "./filters/read.js";
import { monthModel } from "./filters/monthly.js";
import { latestIssue } from "./latest-issue.js";
import { langPath, pickLang, siteUrl, TZ } from "../eleventy.config.js";

const LOCALES = { en: "en-US", es: "es-US" };
const lurl = (p, lang) => langPath(p, lang);
const lowerFirst = (s) => (s ? s.charAt(0).toLowerCase() + s.slice(1) : s);
const line = (v) => String(v ?? "").replace(/\s+/g, " ").trim();
// a title that names its language already ("… (in Spanish)", "Reunión de Grapevine (en inglés)": committee.js
// SAYS_LANG) — its lede says it no second time
const SAYS_LANG = /\((?:in|en) (?:english|spanish|inglés|español)\)/i;
const FLYERS_SHOWN = 4;
const DATES_SHOWN = 6;          // a series' dates on one of its dates' pages (as many as its hub's `dates`)
const AROUND_DAYS = 31;         // "Around this date": the events at most this many days before or after it

/* ------------------------------------------------------------------ */
/*  The resource catalogue (the judge's spec §4)                       */
/* ------------------------------------------------------------------ */
// Each kind's "Get ready" links, by id (eleventy/event-pages.js EVENT_KINDS resources). A resource the data cannot
// give (no writer's guide among the official documents, no display album, no official page) is left out.
// Labels: "evpage.res." + id (and + "_t" for its line), a lesson's own title and summary (config/orientation.yml),
// or a key.
const LESSON = { omag: "magazines", osubs: "subscriptions", role: "role", littable: "literature-table", stories: "stories" };
// A kind with no list of its own ("other": an event the rules cannot place — the judge's spec §4 gives it none): the
// magazines' own links, so that every event's page still has some — read them, buy them, write for them, our
// committee's latest news (the owner: "making sure they all get some information and links").
const GENERIC_RESOURCES = ["read", "mags", "contribute", "bulletin"];
const DRIVE_OR_DOCS = /^https?:\/\/(?:drive|docs)\.google\.com\//;
const ICON = {
  contribute: "pen-line", tips: "lightbulb", submit: "send", deadlines: "calendar-clock", kit: "file-text", record: "mic",
  published: "book-open-check", stories: "graduation-cap", booth: "monitor-play", littable: "table-2", displays: "images",
  offers: "tag", mags: "book-open", omag: "graduation-cap", osubs: "graduation-cap", listen: "headphones", watch: "play",
  sessions: "graduation-cap", gvr: "users", register: "user-plus", role: "graduation-cap", area: "landmark",
  official: "external-link", gvm: "video", weekly: "calendar-sync", read: "newspaper", lvshare: "send",
  calfilter: "calendar-search", bulletin: "megaphone",
};

function resource(id, c) {
  const { ev, kind, lang, site, db, full } = c;
  const mag = kind.mag;
  const r = (href, extra = {}) => ({
    id, labelKey: `evpage.res.${id}`, label: "", textKey: `evpage.res.${id}_t`, text: "", href, ext: /^https?:/.test(href || ""),
    icon: ICON[id] || "arrow-right", links: [], ...extra,
  });
  const sub = (href, labelKey, vars = null) => ({ href, labelKey, label: "", vars, ext: /^https?:/.test(href || "") });
  const pick = (o) => (o && typeof o === "object" ? o[lang] || o.en || "" : String(o || ""));
  switch (id) {
    case "contribute": return r(lurl("/contribute/#workshop", lang));
    case "tips": return r(lurl("/contribute/#tips", lang));
    case "submit": return r(lurl("/contribute/#submit", lang));
    // (the deadlines' calendar is a FILE, written in each language — /es/deadlines.ics is La Viña's —: its address in
    // the page's language only once the build knows its files, which a pagination's `before` runs ahead of; so the
    // template gives it its language, `file`)
    case "deadlines": return r(lurl("/contribute/#deadlines", lang), { links: [{ ...sub("/deadlines.ics", "evpage.res.deadlines_ics"), file: true }] });
    case "kit": {
      const kit = writerKit(db.pdfs?.items || [], 4);
      if (!kit.length) return null;
      return r("", { links: kit.map((p) => ({ href: p.url, labelKey: "", label: line(p.title), lang: p.lang && p.lang !== lang ? p.lang : "", ext: true })) });
    }
    case "record": {
      const line_ = db.audio_project?.[mag === "both" ? (lang === "es" ? "lv" : "gv") : mag];
      const phone = line_ && line_.phone && line_.tel ? line_ : null;
      return r(lurl("/contribute/#record", lang), phone ? { links: [sub(`tel:${phone.tel}`, "evpage.res.record_call", { phone: phone.phone })] } : {});
    }
    case "published": return r(lurl(`/published/?scope=neta65${mag === "both" ? "" : `&pub=${mag}`}`, lang));
    case "booth":
      // (see the top of this file: the section with its own Start button, and a start link WITHOUT `bs`)
      return r(lurl("/about/#booth", lang), { links: [sub(lurl("/about/?booth=start", lang), "evpage.res.booth_start")] });
    case "displays": {
      const album = c.displays;
      return album ? r(lurl(`/photos/#${album.slug}`, lang)) : null;
    }
    // (the Shop itself: what the stores offer now is at its top, right under its menu — since round 43 never its #offers
    // section, which is there only while an offer the stores announced runs (config/site.yml store_offers): the link of
    // every booth's and assembly's page led to no section once the last one was over. The Books of the Month and the
    // bulk discounts stay, so the row's words stay true, and no page is dated again when an offer starts or ends)
    case "offers": return r(lurl("/shop/", lang));
    case "mags": {
      const links = mag === "both" ? [] : [sub(lurl(`/shop/#mag-${mag}`, lang), `evpage.res.mag_${mag}`)];
      return r(lurl("/shop/#magazines", lang), { links });
    }
    case "listen": return r(lurl(`/listen/${mag === "lv" ? "?show=lvo" : mag === "gv" ? "?show=wo" : ""}`, lang));
    case "watch": return r(lurl("/watch/", lang));
    case "sessions": return r(lurl("/orientation/#sessions", lang));
    case "gvr": {
      const anchors = (kind.resourceAnchors && kind.resourceAnchors.gvr) || ["job", "steps", "kits"];
      return r(lurl(`/gvr/#${anchors[0]}`, lang), {
        links: anchors.length > 1 ? anchors.map((a) => sub(lurl(`/gvr/#${a}`, lang), `evpage.res.gvr_${a}`)) : [],
      });
    }
    case "register": {
      const links = [];
      if (mag !== "lv" && site.links?.gvr_register) links.push(sub(site.links.gvr_register, "evpage.res.register_gvr"));
      if (mag !== "gv" && site.links?.rlv_register) links.push(sub(site.links.rlv_register, "evpage.res.register_rlv"));
      if (!links.length) return null;
      return r(links.length === 1 ? links[0].href : "", { links: links.length > 1 ? links : [] });
    }
    case "area": return site.area_website ? r(site.area_website) : null;
    case "official": {
      // an event from the magazines' own calendars: their page about it (its link); one of ours: its own page on
      // another site by eventLeaf's rule (committee.js ownPageOf: never a site's home page — the Area's, CityWide's —
      // nor a page of our own site); never its flyer on Drive / Docs, nor a meeting's room (Zoom, Google Meet …: how
      // to join, which a page that is over never shows). None: the kind's fallback (an assembly: the Area's site).
      // (round 37's fixer) a monthly series' page: the series' own site, its `url:` ("https://citywidedallasaa.org"
      // — the booth's dates link it as "Event details"; the series' page is the one place search engines may list)
      const own = !ev ? "" : kind.outside || c.hub ? (ev.linkExternal ? String(ev.link || "") : "") : ownPageOf(ev, siteUrl("/", site));
      const link = own && own !== (ev.flyer ? ev.flyer.view : "") && !DRIVE_OR_DOCS.test(own) && !platformOf(own) ? own : "";
      return !link ? null : c.hub ? r(link, { labelKey: "evpage.res.official_series", textKey: "evpage.res.official_series_t" })
        : r(link, { labelKey: "evpage.sec.official" });
    }
    // (the Grapevine Meeting's own pages: its section on /meetings/ is what happens at it — not a link to "the
    // Grapevine Meeting" under its own presentation's card of the same name)
    case "gvm": return r(lurl("/meetings/#grapevine-meeting", lang), kind.series === "grapevine-meeting"
      ? { labelKey: "evpage.res.gvm_more", textKey: "evpage.res.gvm_more_t" } : {});
    case "weekly": return r(lurl("/meetings/#weekly-open", lang));
    case "read": return r(lurl("/read/", lang));
    case "lvshare": return site.links?.lv_share_story ? r(site.links.lv_share_story) : null;
    case "calfilter": return r(lurl("/events/?kind=calendar", lang));
    // (the page, whose first post is the pinned one — since round 43 never the pinned post's own anchor: these links are
    // part of a page's sitemap date, and every date of the CityWide booth was dated again, and sent to IndexNow, each
    // time another post was pinned or one came to its last day)
    case "bulletin": return r(lurl("/bulletin/", lang));
    default: {
      if (LESSON[id]) {
        // (its title and its own one-line summary — "Set up a table people stop at …" —; a lesson without one: "A
        // short session of GVR / RLV 101.")
        const lesson = (full.orientation?.lessons || []).find((l) => l && l.id === LESSON[id]);
        if (!lesson) return null;
        const text = line(pick(lesson.summary));
        return r(lurl(`/orientation/${LESSON[id]}/`, lang), { labelKey: "", label: line(pick(lesson.title)),
          textKey: text ? "" : "evpage.res.lesson_t", text });
      }
      return null;
    }
  }
}

function resources(c) {
  const out = [];
  const listed = c.kind.resources && c.kind.resources.length ? c.kind.resources : GENERIC_RESOURCES;
  // (a series' page: its own site first, when it has one — the "official" resource, which the kind may list too)
  const ids = c.hub && !listed.includes("official") ? ["official", ...listed] : listed;
  for (const id of ids) {
    let res = resource(id, c);
    const fb = c.kind.resourceFallback && c.kind.resourceFallback[id];
    if (!res && fb) res = resource(fb, c);
    if (res && !out.some((o) => o.id === res.id)) out.push(res);
  }
  return out;
}

/* ------------------------------------------------------------------ */
/*  Words                                                              */
/* ------------------------------------------------------------------ */
// An event's day (and time) in words for a sentence: "Saturday, December 12, 2026, 10:00 AM – 2:00 PM CST" — in
// Spanish its first letter small, after "el" ("el sábado, 12 de diciembre de 2026, …").
function whenWords(ev, lang) {
  const s = line(ev.allDay || !ev.timeLabel ? ev.dateLabel : `${ev.dateLabel}, ${ev.timeLabel}`);
  return lang === "es" ? lowerFirst(s) : s;
}

// (round 50) An event's start for machines — a <time datetime> on its page (the hero's line, Quick facts' "When", the
// lists of dates): the site's wall time with its offset, "2027-01-06T19:00:00-06:00" (committee.js localIso, as its
// Event's startDate), or its day, "2026-12-16", for an all-day event or a day only. 152 of the 214 event pages had no
// machine-readable date at all (no Event: online only, a place to be announced …); now every one of them has.
function isoOf(ev) {
  if (!ev || !ev.startYmd) return "";
  return ev.allDay ? String(ev.startYmd) : localIso(ev.startMs, TZ) || String(ev.startYmd);
}

// The line under an event's title in the hero: its day of the week and its time (its title has the date: eventPageMeta),
// or its range of days.
// (round 50: its time in its own page's words — committee.js ownTimeLabel: never "Time not listed — see event details",
// the page itself)
function heroLine(ev, lang, site) {
  if (ev.multiDay) return multiDayWhen(ev, lang, site);
  const tz = ev.allDay ? "UTC" : TZ;
  const d = ev.allDay ? new Date(`${ev.startYmd}T12:00:00Z`) : new Date(ev.startMs);
  const day = new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { weekday: "long", timeZone: tz }).format(d);
  return [day.charAt(0).toUpperCase() + day.slice(1), line(ownTimeLabel(ev, site, lang))].filter(Boolean).join(" · ");
}

// (round 50's acceptance) An event over several days: its range of days, and — given without its times (an outside
// calendar's listing: ev.timeNotListed) — what its lists say of its time (ownTimeLabel: "Fri, Jan 8 – Sun, Jan 10, 2027 ·
// Time not listed — see the organizer's page"). Its lists said "see event details", and this page then gave the days
// only.
function multiDayWhen(ev, lang, site) {
  return [line(ev.rangeLabel), ev.timeNotListed ? line(ownTimeLabel(ev, site, lang)) : ""].filter(Boolean).join(" · ");
}

// A day in a few characters: "Sat, Nov 14, 2026" ("Sáb, 14 de nov de 2026").
function shortDay(ev, lang) {
  const d = ev.allDay ? new Date(`${ev.startYmd}T12:00:00Z`) : new Date(ev.startMs);
  const s = new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { weekday: "short", month: "short", day: "numeric", year: "numeric", timeZone: ev.allDay ? "UTC" : TZ }).format(d);
  return s.charAt(0).toUpperCase() + s.slice(1);
}

// The first and last day of an event over several days, in full words: { from: "Friday, March 19", to: "Sunday,
// March 21, 2027" } (the year once, on the last day; on both when they differ) — "from … to …", "del … al …".
function dayRange(ev, lang) {
  const tz = ev.allDay ? "UTC" : TZ;          // (the site's zone: config/site.yml site.timezone)
  const a = ev.allDay ? new Date(`${ev.startYmd}T12:00:00Z`) : new Date(ev.startMs);
  const b = ev.allDay ? new Date(`${ev.endYmd}T12:00:00Z`) : new Date(ev.endMs - 1);
  const f = (d, year) => new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { weekday: "long", month: "long", day: "numeric", ...(year ? { year: "numeric" } : {}), timeZone: tz }).format(d);
  const sameYear = ev.startYmd.slice(0, 4) === ev.endYmd.slice(0, 4);
  const from = f(a, !sameYear), to = f(b, true);
  return lang === "es" ? { from: lowerFirst(from), to: lowerFirst(to) } : { from, to };
}

// An event's place for people, its platform's name only (never a link): "Online on Zoom".
function onlinePlatform(ev) {
  return ev.isOnline ? line(ev.platform) : "";
}

// (round 50, events-13) Held online only — joined from home, no place to come to (a place to be announced is still a
// place: a hybrid event's venue not known yet): its Bingo card says "print them, or share them on screen" — the
// Grapevine Meeting's dates, La Viña's workshop on Zoom — instead of "print the cards and bring them".
function onlineOnly(ev) {
  return !!ev && !!ev.isOnline && !ev.locationTba && !placeWords(ev);
}

// Held at a place people can be shown on a map (a city, a state or a ZIP code — committee.js heldAt, for search
// engines, asks for a street too; never one "to be announced", never an outside calendar's online event) → its place's
// text, else "".
function realAddress(ev) {
  if (!ev || ev.locationTba || !ev.location || ev.item?.extra?.scope === "online") return "";
  const p = eventPlace(String(ev.location), ev.item?.extra);
  const a = (p && p.address) || {};
  return a.addressLocality || a.addressRegion || a.postalCode ? line(ev.location) : "";
}

// Who organizes an event in the page's words: our committee by its name in the page's language (config/site.yml
// committee_es — "Comité de Grapevine y La Viña de NETA 65" — on a Spanish page), anyone else as the data names them.
// (eventOrganizer keeps the committee's one name, site.committee: its Organization in the structured data.)
function orgName(org, site, lang) {
  if (!org || !org.name) return "";
  return line(isCommitteeOrganizer(org, site) ? (lang !== "en" && site[`committee_${lang}`]) || org.name : org.name);
}

// (round 50) The day a date the host moved stands in for, in words for its lede ("Thursday, December 24, 2026" /
// "jueves, 24 de diciembre de 2026"), "" for any other date (committee.js movedFromYmd: its series' rule's day of its
// month).
function movedFrom(ev, rule, lang) {
  const ymd = ev && ev.seriesOf && !ev.past ? movedFromYmd(ev, rule) : "";
  if (!ymd) return "";
  const s = new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric", timeZone: "UTC" })
    .format(new Date(`${ymd}T12:00:00Z`));
  return lang === "es" ? lowerFirst(s) : s;
}

const recordCategory = (ev) => String(ev.category || ev.item?.category || "");
// (round 50) an event of the magazines' calendars that a content/events file writes up (`type: calendar`: committee.js
// calendarOf) — its `organizer:` is said, as the listing named them; a bare listing's never (not ours to say)
const writtenUp = (ev) => ev?.item?.category === "manual";
function lede(ev, kind, site, lang, opt = {}) {
  const org = opt.outside && !writtenUp(ev) ? null : eventOrganizer(ev, site, lang);
  const ours = isCommitteeOrganizer(org, site);
  const named = SAYS_LANG.test(String(ev.title || "")) || (opt.series && opt.series.saysLang);
  // (an event that is over: "It was held in Spanish.", "It was organized by …")
  const was = !opt.series && ev.past ? "_past" : "";
  // (its language only when the data says Spanish — heldInSpanish —: one that does not say so may be in English, in
  // both languages — our literature table — or interpreted — an Area assembly —; the Language fact says the rest)
  const held = named || !kind.spanish ? "" : `evpage.lede.es${was}`;
  // (our committee: "It is organized by the NETA 65 Grapevine & La Viña Committee." — "Lo organiza el Comité …")
  // (round 37's fixer: the Area by its name, with its article in Spanish — "Lo organiza el Área 65 del Noreste de
  // Texas" —, as eventOrganizer names it for an assembly; any other organizer as the data writes it)
  const area = !ours && org && org.name && line(org.name) === line((lang !== "en" && site[`area_${lang}`]) || site.area);
  const cal = !opt.outside ? "" : recordCategory(ev) === "gv-calendar" ? "evpage.lede.cal_gv" : recordCategory(ev) === "lv-calendar" ? "evpage.lede.cal_lv" : "";
  // (round 50) another organizer's own name in Spanish takes its article in the sentence ("Lo organiza el Comité
  // Permanente de La Viña del Distrito 90." — committee.js organizerArticle; it read "Lo organizó District 90 La Viña
  // Committee.")
  const orgWords = orgName(org, site, lang);
  const the = !ours && !area ? organizerArticle(orgWords, lang) : "";
  const base = { cal, when: "", from: "", to: "", place: "", platform: "", recurrence: "", next: "", hybrid: "", held,
    org: the ? `${the} ${orgWords}` : orgWords, moved: "",
    orgKey: ours ? `evpage.lede.org_ours${was}` : area ? `evpage.lede.org_area${was}` : `evpage.lede.org${was}` };
  if (opt.series) {
    const s = opt.series;
    // (round 50: a next date the host moved, or given without a time, says so — committee.js seriesNextWords: "…
    // Next: Wednesday, December 16, 2026 (instead of Thursday, December 24; time not announced).")
    const odd = !s.next.multiDay && (s.next.seriesOf || s.next.timeNotListed);
    const next = odd ? seriesNextWords(s.next, lang, s.rule)
      : line(s.next.multiDay ? s.next.rangeLabel : s.next.allDay ? s.next.dateLabel : `${s.next.dateLabel}, ${s.next.timeLabel}`);
    // (in Spanish after "Próxima fecha:" its first letter small, as after any colon)
    return { ...base, key: "evpage.lede.series", recurrence: lowerFirst(line(s.recurrenceDay || s.recurrence)),
      next: lang === "es" ? lowerFirst(next) : next };
  }
  // (round 50: a date the host moved says which date it stands in for — "It takes the place of the usual date, Thursday,
  // December 24, 2026.")
  base.moved = movedFrom(ev, opt.rule, lang);
  const range = ev.multiDay ? dayRange(ev, lang) : null;
  const when = range ? "" : whenWords(ev, lang);
  const R = range ? "_range" : "";
  if (ev.past) return { ...base, key: `evpage.lede.past${R}`, when, ...(range || {}) };
  const platform = onlinePlatform(ev);
  const place = placeWords(ev);
  if (ev.locationTba) return { ...base, key: `evpage.lede.tba${R}`, when, ...(range || {}) };
  // (a city alone: "in El Paso, Texas", never "at" it)
  if (place) return { ...base, key: `evpage.lede.${cityAlone(place, ev.item?.extra) ? "city" : "place"}${R}`, when, place, hybrid: platform, ...(range || {}) };
  // (a kind that says "online" itself — "an online AA meeting" —: "… on <its day>, on Google Meet", never "online … held
  // online"; over several days: "… held online on Zoom, from <its first day> to <its last>")
  const saysOnline = kind.kind === "online-meeting" || kind.kind === "magazine-workshop";
  if (ev.isOnline) {
    const key = !platform ? `evpage.lede.online_plain${R}` : saysOnline ? `evpage.lede.online_on${R}` : `evpage.lede.online${R}`;
    return { ...base, key, when, platform, ...(range || {}) };
  }
  return { ...base, key: `evpage.lede.date${R}`, when, ...(range || {}) };
}

// (round 39) An event's language only when the data says it (event-list.js heldInSaid: its `language:`, its series'
// setting, its words, La Viña as its host) — or a Grapevine event's (kind.mag "gv": the English magazine's): never
// "English" as a guess for the GV/LV booth (both languages), an Area assembly (often interpreted) or an orientation — nor
// (round 43) beside the "ES — Originally in Spanish" of a listing on Grapevine's calendar whose own words are Spanish.
// "en" | "es" | "both" | "". Its Quick facts' "Language", and since round 50 its Event's inLanguage (the model's `held`).
function languageOf(ev, kind, site) {
  return heldInSaid(ev, site) || (kind.mag === "gv" && ev.item?.lang !== "es" ? "en" : "");
}

function facts(ev, kind, site, lang, opt = {}) {
  const out = [];
  const outside = opt.outside;
  out.push({ k: "what", vKey: kind.label });
  // (round 50: its time in its own page's words — committee.js ownWhen —, and its start for machines: iso, a <time>)
  out.push(opt.series ? { k: "when", v: line(opt.series.recurrence) }
    : { k: "when", v: ev.multiDay ? multiDayWhen(ev, lang, site) : line(ownWhen(ev, site, lang)), iso: isoOf(ev) });
  const where = placeWords(ev);
  const platform = onlinePlatform(ev);
  if (ev.locationTba) out.push({ k: "where", vKey: "evpage.where_tba" });
  else if (where || ev.isOnline) {
    const addr = !ev.past && !opt.noMap ? realAddress(ev) : "";
    out.push({ k: "where", v: where, vOnline: ev.isOnline ? platform || "-" : "",
      map: addr ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(addr)}` : "" });
  }
  // (a content/events file's `district:` — the district that holds it, "87": shown only when the file names one)
  const district = String(ev.item?.extra?.district ?? "").trim();
  if (/^\d{1,3}$/.test(district)) out.push({ k: "district", v: district });
  // (its language only when the data says it: languageOf)
  const held = languageOf(ev, kind, site);
  if (held) out.push({ k: "language", vKey: `evpage.lang_${held}` });
  const org = outside && !writtenUp(ev) ? null : eventOrganizer(ev, site, lang);
  // (the committee itself: its About page on this site — its Organization's url is the site's own home; anyone else:
  // its own site, when the data gives one)
  const ours = isCommitteeOrganizer(org, site);
  if (org && org.name) out.push({ k: "organizer", v: orgName(org, site, lang), href: ours ? lurl("/about/", lang) : org.url || "", ext: !ours && /^https?:/.test(org.url || "") });
  if (ours) out.push({ k: "cost", vKey: "evpage.free" });
  if (kind.who) out.push({ k: "who", vKey: kind.who });
  if (!opt.series && (ev.recurring || ev.seriesOf) && opt.recurrence) out.push({ k: "repeats", v: line(opt.recurrence) });
  // (who to write to: the event's own contact — La Viña's workshop: lveditorial@ —, else the committee's address for
  // the committee's own events; never ours for an event someone else holds)
  const mail = line(opt.contact || ev.contact || (org && isCommitteeOrganizer(org, site) ? site.contact_email : ""));
  if (/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(mail)) out.push({ k: "contact", v: mail, mail: true });
  return out;
}

/* ------------------------------------------------------------------ */
/*  Small cards                                                        */
/* ------------------------------------------------------------------ */
// (opt.same: a series' date among its series' dates — { title, location }: what every date shares is left out, so
// the list says each date's day and time, and only what differs)
// (round 50) c: { site, lang } — its time in an event page's words (committee.js ownWhen: these cards are on the events'
// own pages, which never say "see event details"), and its start for machines (iso: a <time datetime>)
const placeOf = (ev) => (ev.locationTba ? line(ev.location) : placeWords(ev));
function mini(ev, href, current = false, same = null, c = null) {
  const title = line(ev.title), location = placeOf(ev);
  return {
    href, current, title: same && same.title === title ? "" : title, iso: isoOf(ev),
    when: line(ev.multiDay ? ev.rangeLabel : c ? ownWhen(ev, c.site, c.lang) : ev.shareWhen),
    tile: { ...ev.tile }, location: same && same.location === location ? "" : location, locationTba: !!ev.locationTba,
    isOnline: !!ev.isOnline, platform: line(ev.platform), tone: eventTone(ev), tentative: !!ev.tentative,
    thumb: ev.flyer && ev.flyer.thumb ? ev.flyer.thumb : "",
  };
}
const miniOf = (p, c) => mini(p.ev, p.path, false, null, c);

function driveIdOf(url) {
  const m = String(url || "").match(/\/d\/([\w-]{10,})/) || String(url || "").match(/[?&]id=([\w-]{10,})/);
  return m ? m[1] : "";
}

// (round 50: `ownViews` — the page's own flyer, and a moved date's series flyers it never shows, ev.ruleFlyers: they
// name the series' usual weekday and time, so they are not a "similar event" of that date either)
function similarFlyers(c, ...ownViews) {
  const pattern = c.kind.flyers;
  if (!pattern) return [];
  const own = new Set(ownViews.map(driveIdOf).filter(Boolean));
  return (driveMatch(c.db.drive?.items || [], pattern, "flyers", FLYERS_SHOWN + 2 + own.size) || [])
    .filter((it) => !own.has(driveIdOf(it.extra?.view_url || it.url)))
    .slice(0, FLYERS_SHOWN)
    .map((it) => {
      const title = line(pickLang(it, "title", c.lang) || it.title);
      const f = flyerLinks(it.extra?.view_url || it.url) || {};
      return { title, titleLang: it.lang && it.lang !== c.lang && title === line(it.title) ? it.lang : "", view: f.view || "",
        preview: f.preview || "", thumb: f.thumb || "" };
    })
    .filter((f) => f.view);
}

/* ------------------------------------------------------------------ */
/*  The magazines of a month                                           */
/* ------------------------------------------------------------------ */
function monthOf(c, key) {
  if (!/^\d{4}-\d{2}$/.test(String(key || ""))) return null;
  const memo = c.months;
  const k = `${key}|${c.lang}`;
  if (!memo.has(k)) {
    let m = null;
    try {
      m = monthModel(key, c.db, c.full.carry || {}, c.site, c.lang, c.now);
    } catch {
      m = null;
    }
    const keys = Array.isArray(c.full.monthlyKeys) ? c.full.monthlyKeys : [];
    // (round 50) An issue that is OUT (monthly.js: the site has its stories) is never "Coming soon", even before its
    // issue page is known (url ""; the January 2027 issues, already on Home and /read/, read "Coming soon" on 76 event
    // pages): it links where it can be read — /read/'s newest-issue section while it is its magazine's newest issue
    // (latest-issue.js, the one Home shows), else the magazine's own issues page (an issue record's hub, else its home).
    const hubOf = (pub) => ((c.db.articles?.issues || []).find((i) => i && i.publication === pub && i.hub) || {}).hub
      || (pub === "lv" ? c.site.links?.lv_home : c.site.links?.gv_home) || "";
    const issue = (x, pub) => {
      if (!x || !(x.theme || x.url || x.out)) return null;
      const newest = !x.url && x.out && latestIssue(c.db.articles?.items, c.db.articles?.issues, pub).key === x.key;
      const url = x.url || (!x.out ? "" : newest ? lurl(`/read/#${pub}-current`, c.lang) : hubOf(pub));
      return { pub, label: line(x.label), theme: line(x.theme), themeLang: pub === "lv" ? x.themeLang || "" : "",
        url, ext: /^https?:/.test(url), cover: x.cover || "", soon: !x.url && !x.out };
    };
    const gv = m ? issue(m.gv, "gv") : null, lv = m ? issue(m.lv, "lv") : null;
    memo.set(k, gv || lv || keys.includes(key) ? {
      key, current: keys[0] === key, toolkit: keys.includes(key) ? lurl(`/monthly/${key}/`, c.lang) : "", gv, lv,
    } : null);
  }
  return memo.get(k);
}

/* ------------------------------------------------------------------ */
/*  The models                                                         */
/* ------------------------------------------------------------------ */
function context(full, plan) {
  const db = full.db || {};
  const site = full.site || {};
  const albums = photoAlbums(db.drive?.items || [], "en").filter((a) => /display/.test(String(a.slug || "")));
  albums.sort((a, b) => String(b.newest || "").localeCompare(String(a.newest || "")));
  return { full, db, site, plan, now: new Date(plan.now), displays: albums[0] || null,
    months: new Map(), meetings: new Map(), decks: Array.isArray(full.presentations?.decks) ? full.presentations.decks : [] };
}

// The kind's presentation (event-pages.js eventKind): for an event held in Spanish, its Spanish deck (deckEs: La
// Viña's writing workshop → taller-de-escritura) while the site has it, else the kind's own; `lang`, the language the
// deck is written in (the card's "Presentation in English / in Spanish" badge where it isn't the page's).
function deckOf(c, kind, lang) {
  const byId = (id) => (id ? c.decks.find((x) => x && x.id === id) : null);
  const d = byId(kind.deckEs) || byId(kind.deck);
  if (!d) return null;
  const pick = (o) => (o && typeof o === "object" ? o[lang] || o.en || "" : String(o || ""));
  return { id: d.id, href: lurl(`/orientation/?present=${encodeURIComponent(d.id)}`, lang),
    card: lurl(`/orientation/#pres-${d.id}`, lang), title: line(pick(d.card?.title) || pick(d.title)),
    summary: line(pick(d.card?.summary)), minutes: Number(d.minutes) || 0, close: !!kind.deckClose,
    lang: d.lang === "es" ? "es" : "en" };
}

function crumbs(lang, hub) {
  const out = [{ key: "nav.home", href: lurl("/", lang) }, { key: "nav.events", href: lurl("/events/", lang) }];
  if (hub) out.push({ label: hub.title, href: hub.href });
  return out;
}

// The committee's next meeting in a language, once per build (its section on /meetings/ is its page): { when, start } —
// its day and time ("Wednesday, December 16 · 7:00 PM CST"), never its speaker's name, and its start (ISO: the page's
// line rolls on to the next date in the browser once it is over, app.js GV.meetingLines) — or null.
function nextMeeting(c, lang) {
  if (!c.meetings.has(lang)) {
    const nm = normalizeEvents([], c.site, lang, { monthsBack: 0, monthsAhead: 14, now: c.now }).find((e) => e.committee && !e.past);
    // (in Spanish inside a sentence: "…del comité: miércoles, 16 de diciembre")
    c.meetings.set(lang, nm ? { when: lang === "es" ? lowerFirst(line(nm.whenLabel)) : line(nm.whenLabel), start: nm.startIso } : null);
  }
  return c.meetings.get(lang);
}

// The committee's meeting of a month ("2028-12": an event's monthKey), while it is to come: { when: its day WITH its year
// and its time ("Wednesday, December 20, 2028, 7:00 – 8:00 PM CST"), href: that date on the committee's dates page
// (/events/series/committee-meeting/#ev-committee-2028-12-20) } — or null. For a series' date's "Around this date"
// (since round 43's review): the NEXT meeting, without its year, on the page of a date of 2028 read as a day of 2028.
function meetingOfMonth(c, lang, monthKey) {
  const page = committeeDatesPage(c.db.events?.items, c.site, lang);
  const ev = page.dates.find((d) => d.monthKey === monthKey);
  return ev ? { when: whenWords(ev, lang), href: `${page.path}#${ev.anchor}` } : null;
}

// what a series' dates share (its title, its next date's place): left out of each date's small card
const sameOf = (h) => ({ title: line(h.series.title), location: placeOf(h.next) });

// The dates a series' date page lists: at most DATES_SHOWN of its series' dates still to come, around its own — one or
// two before it, the rest after, always its own among them —, or the series' next ones for a date that is over →
// { dates, pages, near (they start after the next one) }.
function datesAround(hub, ev) {
  const i = ev.past ? -1 : hub.allDates.findIndex((d) => d.anchor === ev.anchor);
  const from = Math.max(0, Math.min(i - 2, hub.allDates.length - DATES_SHOWN));
  return { dates: hub.allDates.slice(from, from + DATES_SHOWN), pages: hub.allPages.slice(from, from + DATES_SHOWN), near: from > 0 };
}

// The (at most) n events still to come nearest to an event's own day, within AROUND_DAYS of it (of any kind; never itself
// or a date of its own series; of another series the date nearest to it), in date order. Fewer, or none, when nothing is
// near: without the limit the one event of the last year's list was "around" every date of the year after it.
function comingNear(c, p, n) {
  const near = (x) => Math.abs(x.ev.startMs - p.ev.startMs);
  const pool = c.plan.pages.filter((x) => x.lang === p.lang && !x.ev.past && x.anchor !== p.anchor && x.hubKey !== p.hubKey
    && near(x) <= AROUND_DAYS * 864e5)
    .sort((a, b) => near(a) - near(b) || a.ev.startMs - b.ev.startMs || a.anchor.localeCompare(b.anchor));
  const out = [], seen = new Set();
  for (const x of pool) {
    if (out.length >= n) break;
    if (x.hubKey && seen.has(x.hubKey)) continue;
    if (x.hubKey) seen.add(x.hubKey);
    out.push(x);
  }
  return out.sort((a, b) => a.ev.startMs - b.ev.startMs || a.anchor.localeCompare(b.anchor));
}

function eventModel(c, p) {
  const lang = p.lang, ev = p.ev, kind = p.kind, site = c.site;
  const cl = { ...c, lang, ev, kind };
  const outside = kind.outside;
  const hub = p.hubPath ? c.plan.byPath[p.hubPath] : null;
  const series = hub ? { title: line(hub.series.title), href: hub.path } : null;
  const recurrence = hub ? hub.series.recurrence : ev.recurrence;
  const near = hub ? datesAround(hub, ev) : null;
  const own = { site, lang };
  const dates = near ? near.dates.map((d, i) => mini(d, near.pages[i] ? near.pages[i].path : hub.path, d.anchor === ev.anchor,
    sameOf(hub), own)) : [];
  // (round 50) the next of its kind AFTER this one: never an earlier event under "Next <kind>" (none later: no box)
  const nextSame = relatedEvents(c.plan, p, { sameKind: true, n: 1, site, after: ev.past ? undefined : ev.startMs })[0] || null;
  const around = !!hub && !ev.past;
  const coming = around ? comingNear(c, p, 3)
    : relatedEvents(c.plan, p, { n: 4, site }).filter((x) => !nextSame || x.anchor !== nextSame.anchor).slice(0, 3);
  const pastSame = relatedEvents(c.plan, p, { sameKind: true, past: true, n: 3, site });
  return {
    mode: "event",
    hero: heroLine(ev, lang, site),
    // (round 50) the hero line's day for machines (<time datetime>), and the language its Quick facts say — its Event's
    // inLanguage (event-page.njk: cmEventPageLd)
    heroIso: isoOf(ev),
    held: languageOf(ev, kind, site),
    // (round 50) its day and time in its own page's words (the share text; its Quick facts' "When")
    when: ev.multiDay ? multiDayWhen(ev, lang, site) : line(ownWhen(ev, site, lang)),
    // once it is over: its summary without how to join (withoutJoinDetails: the sentences that say it; withoutJoinValues:
    // those that give its own meeting ID or link bare) — never its body, which the page then leaves out
    summary: ev.past ? withoutJoinValues(withoutJoinDetails(ev.summary), [ev.meetingId, ev.online]).trim() : "",
    lede: lede(ev, kind, site, lang, { outside, rule: hub ? hub.series.rule : null }),
    facts: facts(ev, kind, site, lang, { outside, recurrence, contact: hub ? hub.series.contact : "" }),
    banners: { past: !!ev.past, tentative: !!ev.tentative, partOf: series },
    crumbs: crumbs(lang, series),
    prep: { heading: ev.past ? "evpage.sec.more" : "evpage.sec.prep", deck: ev.past ? null : deckOf(c, kind, lang),
      bingo: bingoHref(ev, kind, lang), bingoOnline: onlineOnly(ev), resources: resources(cl) },
    dates,
    datesNear: !!near && near.near,
    every: null,
    pastDates: [],
    nextSame: nextSame ? miniOf(nextSame, own) : null,
    coming: coming.map((x) => miniOf(x, own)),
    comingNear: around,
    meeting: around ? meetingOfMonth(c, lang, ev.monthKey) : nextMeeting(c, lang),
    pastSame: pastSame.map((x) => miniOf(x, own)),
    flyers: similarFlyers(cl, ev.flyer ? ev.flyer.view : "", ...(ev.ruleFlyers || []).map((f) => f.view)),
    flyer: null,
    month: monthOf(cl, ev.monthKey),
    latest: kind.kind === "online-meeting" ? "gv" : "",
  };
}

// A series' every date still to come, by year, and what changed about them (the model's `every`, above). The cancelled
// dates' notices once per build and language (eleventy/cancelled-pages.js: every language at once).
function everyDate(c, h) {
  const dates = Array.isArray(h.allDates) ? h.allDates : h.dates;
  const pages = Array.isArray(h.allPages) ? h.allPages : h.datePages;
  if (!dates.length) return null;
  if (!c.notices) c.notices = cancelledPages(c.db.events?.cancelled || [], c.db.events?.items || [], c.site, c.plan.langs);
  const byYear = new Map();
  const yearOf = (ymd) => {
    const y = String(ymd || "").slice(0, 4);
    if (!byYear.has(y)) byYear.set(y, { year: y, notes: [], dates: [] });
    return byYear.get(y);
  };
  dates.forEach((d, i) => {
    yearOf(d.startYmd).dates.push({ anchor: d.anchor, label: `${d.tile.wd}, ${d.shortLabel}`, iso: isoOf(d),
      tail: `, ${d.startYmd.slice(0, 4)} — ${line(h.series.title)}`, href: pages[i] ? pages[i].path : "", moved: !!d.seriesOf });
  });
  const cancelled = c.notices.filter((p) => p.lang === h.lang && String(p.ev.seriesOf || (p.ev.recurring ? p.ev.series : "")) === h.key);
  const notes = seriesNotes({ dates, rule: h.series.rule, skip: h.series.rule?.skip || [], lang: h.lang,
    from: String(c.plan.now).slice(0, 10), until: dates[dates.length - 1].startYmd, cancelled });
  // (a moved date's note links its own page here — on /events/ it links its entry on the series' card)
  const pageOf = new Map(dates.map((d, i) => [d.anchor, pages[i] ? pages[i].path : ""]));
  for (const n of notes) {
    if (n.type === "moved") n.href = pageOf.get(n.anchor) || "";
    yearOf(n.ymd).notes.push(n);
  }
  return { years: [...byYear.values()].sort((a, b) => a.year.localeCompare(b.year)) };
}

function hubModel(c, h) {
  const lang = h.lang, next = h.next, kind = h.kind, site = c.site;
  const cl = { ...c, lang, ev: next, kind, hub: true };
  const s = h.series;
  const coming = relatedEvents(c.plan, h, { n: 3, site });
  // (round 50: a moved next date shows no flyer of its own — the series' page still shows the series' flyer)
  const flyer = next.flyer || (next.ruleFlyers || [])[0] || null;
  const own = { site, lang };
  return {
    mode: "series",
    hero: line(s.recurrence),
    heroIso: "",
    held: languageOf(next, kind, site),
    when: line(s.recurrence),
    lede: lede(next, kind, site, lang, { series: s }),
    facts: facts(next, kind, site, lang, { series: s, contact: s.contact, noMap: false }),
    banners: { past: false, tentative: false, partOf: null },
    crumbs: crumbs(lang, null),
    prep: { heading: "evpage.sec.prep", deck: deckOf(c, kind, lang), bingo: bingoHref(next, kind, lang), bingoOnline: onlineOnly(next),
      resources: resources(cl) },
    dates: h.dates.map((d, i) => mini(d, h.datePages[i] ? h.datePages[i].path : h.target, false, sameOf(h), own)),
    datesNear: false,
    every: everyDate(c, h),
    pastDates: h.pastDates.map((d, i) => ({ anchor: d.anchor, label: shortDay(d, lang), iso: isoOf(d), tail: ` — ${line(s.title)}`, href: h.pastPages[i] ? h.pastPages[i].path : "" }))
      .filter((d) => d.href),
    nextSame: null,
    coming: coming.map((x) => miniOf(x, own)),
    comingNear: false,
    meeting: nextMeeting(c, lang),
    pastSame: [],
    flyers: similarFlyers(cl, flyer ? flyer.view : ""),
    flyer: flyer ? { view: flyer.view, preview: flyer.preview, thumb: flyer.thumb } : null,
    month: monthOf(cl, next.monthKey),
    latest: kind.kind === "online-meeting" ? "gv" : "",
  };
}

// a series' words for its page (no dates of it: the model lists those, as small cards)
function leanSeries(s) {
  return { key: s.key, title: line(s.title), summary: String(s.summary ?? "").trim(), recurrence: line(s.recurrence),
    recurrenceDay: line(s.recurrenceDay), time: line(s.time), contact: line(s.contact), saysLang: !!s.saysLang,
    join: { platform: line(s.join?.platform), url: s.join?.url || "", id: s.join?.id || "", idKey: s.join?.idKey || "" } };
}

const memo = new WeakMap();          // plan → [{ keys, data }]

/**
 * Every event page's and series page's entry, with its model (see the top of this file) → { pages, hubs }. One
 * answer per build: the plan is memoized (eventPagePlan), and so is this for that plan and the same data (db's
 * drive, pdfs, articles and audio_project, the presentations, the GVR / RLV 101 lessons).
 */
export function eventPageData(full) {
  const f = full || {};
  const db = f.db || {};
  const plan = eventPagePlan(db.events?.items, f.site, f.languages, { cancelled: db.events?.cancelled });
  const keys = [db.drive, db.pdfs, db.articles, db.audio_project, f.presentations, f.orientation, f.carry];
  const list = memo.get(plan) || [];
  const hit = list.find((m) => m.keys.every((k, i) => k === keys[i]));
  if (hit) return hit.data;
  const c = context(f, plan);
  const pages = plan.pages.map((p) => ({
    lang: p.lang, anchor: p.anchor, path: p.path, tier: p.tier, ld: p.ld, target: p.target,
    hubKey: p.hubKey, hubPath: p.hubPath, head: { ...p.head }, ev: p.ev, kind: p.kind, m: eventModel(c, p),
  }));
  const hubs = plan.hubs.map((h) => ({
    lang: h.lang, key: h.key, path: h.path, target: h.target, head: { ...h.head }, kind: h.kind,
    ev: h.next, series: leanSeries(h.series), m: hubModel(c, h),
  }));
  const data = { pages, hubs };
  list.push({ keys, data });
  memo.set(plan, list);
  return data;
}
