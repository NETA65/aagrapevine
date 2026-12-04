// Round 37 · where a link to an event goes, on this site — one rule for every place that links to an event: the
// cards of /events/ (their titles) and its "Save the date" card, the home page's "Upcoming events", the monthly
// toolkit's dates (monthly.js dateRow), What's New, the monthly digest and its texts, the RSS feeds (community.js
// hrefOf), the Bulletin's and Photos' "next event", Contribute's next workshops and the district report's upcoming
// events (report.js). Since round 37 every event has a page of its own (eleventy/event-pages.js eventPagePlan — the
// pages a build writes), so a link goes there, never to the event's card on /events/:
//   - an event → its own page, "/events/<anchor>/" ("/es/events/<anchor>/": committee.js eventPageHref);
//   - a date of a monthly series (config/site.yml recurring_events: the CityWide booth's Saturdays, a date the host
//     moved — ev.seriesOf) → its series' page, "/events/series/<key>/" (committee.js seriesPagePath), the page people
//     and search engines should find for it: every date's own page is linked from there ("All dates", "Past dates");
//   - a committee meeting → "/meetings/#committee-meeting" (COMMITTEE_MEETING_PATH): it has no page of its own;
//   - a cancelled event → its notice page while its day is still to come, then "/events/" (eventPageHref);
//   - an event the build writes no page for (an anchor unfit for an address, met twice …) → its card,
//     "/events/#<anchor>" — once it is over, "/events/".
// Paths without the site's address or path prefix, already in the page's language (never through lurl again: it
// would add a second "/es"); the `url` filter / the base plugin / siteUrl add the rest.
// (The Details button of a card keeps the event's outside page. The calendars' link — committee.js shapeEvent's
// detailsUrl — is the event's own page too, since round 37; the booth's QR codes and the presentations' rows keep
// their old link, shapeEvent's cardUrl: the event's own link, else its card.)
//
//   {{ ev | evHref(lang, db, site) }}           → the address above (ev: a /events/ event — normalizeEvents — or a
//                                                 data item of db.events.items / db.whatsnew.items)
//   {{ ev | evHref(lang, db, site, "page") }}   → the same, but "" when the event has no page: /events/' own cards
//                                                 (a title linking to its own card goes nowhere)
//   {{ past | evPastRows(db, site) }}           → the rows of /events/' "Past events" (pastRows, since round 43)
//   {{ upcoming | evListLd(db, site, lang, pageAbs) }} → /events/' structured data: its events' pages
//                                                 (eventListLd, since round 43)
//   {{ "/events/2026-12-…/" | evTargetHead(db, site) }} → the head (title, headTitle, titleTail, description, ogImage) of the event's
//                                                 page at that address (event-share-redirect.njk: the old addresses)
// JavaScript: eventLink(x, lang, plan, { page }) and eventLinkPlan(db, site, langs) — the plan (one per build:
// eventPagePlan is memoized on db.events.items, site.built, site.url and the languages).
import LANGUAGES from "../../src/_data/languages.js";
import { eventPagePlan } from "../event-pages.js";
import { cancelledPages } from "../cancelled-pages.js";
import { eventPageHref, seriesPagePath, eventCancelled, committeeDatesPage } from "./committee.js";
import { siteUrl } from "../../eleventy.config.js";

/** The build's plan of the events' pages (eleventy/event-pages.js eventPagePlan) from the `db` and `site` globals:
 *  db.events.items and db.events.cancelled, in the site's languages (src/_data/languages.js) — the same plan the page
 *  templates paginate over, worked out once. */
export function eventLinkPlan(db, site, langs = LANGUAGES) {
  const events = (db && db.events) || {};
  return eventPagePlan(events.items, site || {}, langs, { cancelled: events.cancelled });
}

// The series an event is a date of — a /events/ event's (ev.series of a monthly date, ev.seriesOf of a date the host
// moved) or a data item's (extra.series of a "recurring" item, extra.series_of) —, else "".
function seriesKeyOf(x) {
  if (typeof x.recurring === "boolean" || typeof x.seriesOf === "string") return String((x.recurring ? x.series : x.seriesOf) || "");
  const ex = x.extra || {};
  return String((x.category === "recurring" ? ex.series : ex.series_of) || "");
}

/**
 * Where a link to an event goes (see the top of this file) → a path in `lang`, without the site's address.
 *   x     a /events/ event (normalizeEvents) or a data item (db.events.items, db.whatsnew.items, a monthly toolkit's
 *         date's record)
 *   plan  eventLinkPlan's answer (or eventPagePlan's): the series that have a page (plan.hubKeys) and the events that
 *         have one in this language — without it, a series' date links to its own page and every other event to
 *         "/events/<anchor>/" (committee.js eventPageHref's own rules)
 *   opt   { page: true — "" for an event with no page of its own (its card on /events/, or /events/ itself) }
 */
export function eventLink(x, lang = "en", plan = null, opt = {}) {
  const L = lang || "en";
  const events = eventPageHref(null, L);
  if (!x || typeof x !== "object") return opt && opt.page ? "" : events;
  const p = plan && typeof plan === "object" && plan.byAnchor ? plan : null;
  // (a cancelled date of a series: its notice, as any cancelled event — eventPageHref)
  if (p && !eventCancelled(x)) {
    const key = seriesKeyOf(x);
    if (key && Array.isArray(p.hubKeys) && p.hubKeys.includes(key)) return seriesPagePath(key, L);
  }
  const href = eventPageHref(x, L, p ? { plan: p, now: p.now } : {});
  if (opt && opt.page && (href === events || href.startsWith(events + "#"))) return "";
  return href;
}

/** The rows of /events/' "Past events" among the events that are over (no committee meeting), in their order: the one-off
 *  events, and a monthly series' dates only when the series has no page of its own to list them ("Past dates": none
 *  once it has no date still to come, or when its entry was taken out of config/site.yml) — each of those dates has a page
 *  the sitemap lists, and nothing else would link it. plan: eventLinkPlan's answer. */
export function pastRows(events, plan) {
  const hubs = (plan && plan.hubKeys) || [];
  return (Array.isArray(events) ? events : []).filter((ev) => ev && (!ev.recurring || !hubs.includes(ev.series)));
}

/**
 * What /events/ (/es/events/) tells search engines about the events it lists (events.njk), since round 43: one
 * schema.org ItemList — every event still to come and every monthly series, each by its own page's address and its name,
 * soonest first (a series where its next date comes) —, or null when it lists none. Each event's
 * facts (its Event) are on its own page alone (committee.js eventLd): "The event experience on Google only supports
 * pages that focus on a single event … We recommend focusing on adding markup to your event posting pages instead of
 * pages that list schedules or multiple events." Until round 43 this page carried every event's Event, the series' and
 * several others' with a "#card" as their address.
 *   events   the /events/ events still to come, soonest first (normalizeEvents)
 *   plan     the build's plan (eventLinkPlan); committee: the committee meeting's dates page (committee.js
 *            committeeDatesPage: the committee meeting's entry, "" without one)
 * An event without a page of its own (an anchor unfit for an address) is left out: it has no address to give.
 */
export function eventListLd(events, plan, site, lang = "en", pageAbs = "", committee = null) {
  const seen = new Set();
  const items = [];
  for (const ev of Array.isArray(events) ? events : []) {
    if (!ev || ev.past || ev.cancelled) continue;
    let path = "", name = ev.title;
    if (ev.committee) {
      path = committee && committee.head ? committee.path : "";
    } else {
      path = eventLink(ev, lang, plan, { page: true });
      const hub = plan && plan.byPath ? plan.byPath[path] : null;
      if (hub && hub.series) name = hub.series.title || ev.title;
    }
    if (!path || seen.has(path)) continue;
    seen.add(path);
    items.push({ "@type": "ListItem", position: items.length + 1, url: siteUrl(path, site), name: String(name || "").replace(/\s+/g, " ").trim() });
  }
  if (!items.length) return null;
  return { "@context": "https://schema.org", "@type": "ItemList", "@id": pageAbs + "#event-list", mainEntityOfPage: { "@id": pageAbs + "#webpage" },
    itemListOrder: "https://schema.org/ItemListOrderAscending", numberOfItems: items.length, itemListElement: items };
}

export default function (eleventyConfig) {
  // {{ ev | evHref(lang, db, site) }} · {{ ev | evHref(lang, db, site, "page") }} — see the top of this file
  eleventyConfig.addFilter("evHref", (x, lang, db, site, mode) =>
    eventLink(x, lang, db && site ? eventLinkPlan(db, site) : null, { page: mode === "page" }));
  // {{ path | evTargetHead(db, site) }} (since round 43): what the page at an event's address gives its layout — its own
  // page's head, or a cancelled event's notice's —, {} for an address no event's page has. For the forwarding page at
  // its old address (src/pages/event-share-redirect.njk), whose link previews are its target's.
  eleventyConfig.addFilter("evTargetHead", (path, db, site) => {
    const page = eventLinkPlan(db, site).byPath[path];
    if (page) return page.head;
    const notice = cancelledPages(db?.events?.cancelled, db?.events?.items, site, LANGUAGES).find((c) => c.path === path);
    return notice ? notice.meta : {};
  });
  // {{ past | evPastRows(db, site) }} — see pastRows
  eleventyConfig.addFilter("evPastRows", (events, db, site) => pastRows(events, eventLinkPlan(db, site)));
  // {{ upcoming | evListLd(db, site, lang, pageAbs) }} — see eventListLd
  eleventyConfig.addFilter("evListLd", (events, db, site, lang, pageAbs) =>
    eventListLd(events, eventLinkPlan(db, site), site, lang, pageAbs, committeeDatesPage(db?.events?.items, site, lang)));
}
