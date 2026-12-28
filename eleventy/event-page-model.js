// Round 37 · what an event's own page and a monthly series' page SAY beyond the event itself (reworked in round 54 —
// ONE details block, compact rows, one list of the other events): its one-sentence lede, its Details, its outside
// pages named for what they are, its flyer, its "Useful links" (the rows of its kind — its presentation, the booth
// display, its GVR/RLV Bingo cards, the guides and pages that go with it), a series' dates, the other events (the next
// of its kind first), a workshop's similar events with their flyers, and the magazines of its month. Worked out at
// build time from the data alone — the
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
//   committeePageModel(full, lang) → { full, flyer, useful, more } — the committee meeting's dates page (events-committee.njk)
//
// The model gives TRANSLATION KEYS and values; the templates translate them (src/_includes/partials/event-page.njk,
// macros/event-page.njk — every key in src/_i18n/evpage.json, evkind.json):
//   mode        "event" | "series"
//   hero        the line under an event's title (since round 43 the title names the day, so this one names the day of the
//               week and the time, "Wednesday · 7:00 – 8:00 PM CST"; since round 50 the time in its own page's words —
//               pageTime; several days given as DAYS: their days of the week only, "Friday – Sunday": the title has
//               the dates; several days WITH clock times: the whole range with its times, "Fri, May 14, 6:00 PM CDT –
//               Sun, May 16, 12:00 PM CDT" — ev.rangeLabel: the title has no times) — a series' page: its rule
//   heroIso     (round 50) the hero line's day for machines (isoOf: its <time datetime>), "" on a series' page
//   held        (round 50) the language its Details say ("en" | "es" | "both" | "": languageOf) — its Event's
//               inLanguage (event-page.njk: cmEventPageLd)
//   eyebrow     an event's page: its kind's label (a key) over its title — "" for an event the rules cannot place
//               and for a listing of a magazine's calendar (their label is "Event"; no "What" in their Details either)
//   directions  the hero's "Directions": a map link for an event still to come at a real street address, else ""
//   when        (round 50) its day and time in its own page's words (its share text; several days with clock times:
//               the range with its times, as the hero's line), a series' page: its rule
//   summary     an event that is over: its summary without how to join (else "": the page shows the whole text)
//   about       (round 54) an event still to come whose Details' "Join online" row is COMPLETE — it shows the passcode
//               (a content/events file's `passcode:`) together with the link or the meeting ID —: { body (its text, as
//               Markdown), summary (its plain summary) }, each WITHOUT the sentences that say how to join (committee.js
//               withoutJoinDetailsMd / withoutJoinDetails): Details says it all, and the text said the meeting ID a
//               second time. A sentence with no ID, code or link in it stays ("…or join on Zoom, which opens at 12:45
//               PM for fellowship."). null on every other page — an event without the line, one that is over, a
//               series' page —: the page prints the event's text exactly as it is written
//   lede        { key ("evpage.lede.is" — "<title> is <phrase>." —, "evpage.lede.was" once it is over, but a date of
//               a series that goes on keeps "is": what the series IS; a series' page: "is" too), title (without "(in
//               Spanish)" / "(en inglés)" at its end), next (a series' page only: its next date in words, the
//               sentence's last part — "Next: …", evpage.lede.next), nextTime (the last words of `next` that are its
//               time, "2:00 – 3:00 PM CST" — kept on one line by the template —, else ""), cal (since round 43: whose
//               calendar an outside event is from, "evpage.lede.cal_gv" / "cal_lv", else ""), held (the language it
//               is held in, in a
//               sentence of its own: "evpage.lede.es" / "evpage.lede.en" when its TITLE names it — the words the
//               sentence leaves out of the title —, else "evpage.lede.es" for an event the data says is held in
//               Spanish; "…_past" once it is over; never a guess that the others are in English), org (the
//               organizer's name in the page's language: our committee's committee_es on a Spanish
//               page — orgName —, another group's own name with its article, "el Comité Permanente de La Viña del
//               Distrito 90", "the District 90 La Viña Committee" — theIn —, else ""), orgKey ("evpage.lede.org",
//               "…_past"; our committee: "evpage.lede.org_ours", the Area: "evpage.lede.org_area") } — one quiet
//               sentence for people, search engines and AI answers alike: what it is, who organizes it, whose calendar
//               it is from (its day, time and place are the hero's and the Details'); never a meeting link, ID or
//               code, never a person's name
//   facts       the Details — the ONE complete block: [{ k ("what" | "when" | "where" | "district" | "join" |
//               "language" | "cost" | "who" | "organizer" | "contact" | "series"), labelKey (its own label, when it
//               is not its kind's: "evpage.facts.organizer_past" once the event is over — but never on a date of a
//               series that goes on, whose lede stays in the present: the label follows the lede),
//               v (a value) | vKey (a key to translate) | vOnline (a platform: "Online on …"), href, ext (outside),
//               mail, map (a map link: an upcoming event held at a real address), iso (since round 50, an event's
//               "when": its start for machines — a <time datetime> —: isoOf);
//               k "join" (how to join online, only while it is to come): platform ("" when "where" names it), on
//               (the platform's name for the button's words, "Join on Zoom" — the hero's own; "": "Join online"),
//               href (its link), id + idKey (its meeting ID or code), passcode (the record's own field — since
//               round 54 a content/events file's `passcode: "…"`, extra.passcode —, shown only with a link or an ID),
//               ask ({ href, label, mail }: "Ask by e-mail for the Zoom link" and the address it writes to — the
//               page then has no "contact" row with that same address) — the template keeps them out of search
//               snippets and untranslated;
//               k "series" ("Part of", a series' date): v + href (its series' page), rule (the series' rule) or moved
//               ("Moved from <its usual day>"), all (the series' page's #evp-all-dates) }]. An event's "when" is in
//               its own page's words (committee.js ownWhen: never "Time not listed — see event details" on its own
//               page). Once it is over: when, where, its district, language, organizer and its series only
//   banners     { past ({ key, day, next, lone, all (/events/) } | null: "This event took place on <day>." and the way
//               on — next ({ href, title }: a date of a series that goes on → the series' next date, named by its day;
//               else the next event of its kind, by its title) | null; lone: a workshop with none of its kind to
//               come ("No other workshop of this kind is on the calendar yet.")), tentative (what is still open, a
//               key — its place, its times, both, or the general sentence —, "" when nothing is) }
//   crumbs      [{ key | label, href }] — Home › Events › [its series ›] (the page itself last, no link): the visible
//               breadcrumb, and (since round 43) the site graph's BreadcrumbList too (base.njk ldTrail)
//   links       its outside pages, each named for what it is: [{ href, key ("evpage.link.*"), host, main }]
//               (pageLinks: all of outsideLinks while it is to come; once it is over none for the committee's own
//               workshops, the information pages of an event the committee does not organize)
//   flyer       its own flyer ({ view, preview, thumb, small }) | null — large while it is to come (thumb: Google's
//               picture of it, 1000px wide), SMALL once it is over (small: Google's picture 320px wide — whatever
//               width its record's own has —, not readable in place: a privacy ruling of round 54's review); a
//               series' page: its next date's, else the series'
//   useful      "Useful links": the rows of its kind, in the kind's own order (EVENT_KINDS resources — the ONE list) —
//               [{ id, labelKey, label, textKey, text (its line as written: a GVR / RLV 101 lesson's own summary, when
//               there is no textKey), href, ext, icon, bingo (the Bingo row: the builder filled in for this event),
//               act ({ href, labelKey, note } | null: its action, a button — "Start the presentation" (a deck written
//               in the other language than the page's says so: note), "Start the display"),
//               links: [{ href, labelKey, label, vars, ext, lang, note, file (a file of the site — the deadlines'
//               .ics —: the template gives it its language, `| lurl(lang)`, once the build knows which files it
//               writes in each language) }] }] — useful(), below: an event's own agenda first; no Bingo and no booth
//               tool for an event held online only or a bare listing of a magazine's calendar; once it is over no
//               agenda, no Bingo, no "official page" row; never a link the page already gives. [] when the Bingo
//               row would be ALONE (an Area assembly, an ACM): no card for one row —
//   bingo       — its address is then the page's foot's one quiet line ("" on any other page: the row is in `useful`)
//   chips       a series' date among its neighbours (dateChips: the date before it, its own, the next three — a date
//               that is over: its own, then the series' next three) → [{ label, iso, tail, href, current, moved }];
//               seriesHref: its series' page ("" for an event of no series)
//   nextDate    a series' page: its next date as a small card (mini, tag "date") | null
//   every       a series' page only: EVERY date of it still to come, by year —
//               { years: [{ year, notes, dates: [{ anchor, label ("Sat, Dec 12"; "sáb, 12 dic"), tail (", 2026 — <the
//               series>", in Spanish " de 2026 — …": said to screen readers and search engines, a link's words must
//               make sense alone), href (its own page, "" when it has none), moved (a date the host moved) }] }] }
//               | null (an event's page). A year's notes: what
//               changed about its dates (event-list.js seriesNotes — a date moved, cancelled, a month the rule skips,
//               through the lists' last month), so "Not held on Dec 24" is under its year; a year with notes and no
//               date has its own.
//   pastDates   a series' page only (since round 43): its dates that are over and still have a page, newest first →
//               [{ anchor, label ("Sat, Nov 14, 2026"; "sáb, 14 nov de 2026": chipDay, the ONE way a chip writes a
//               date), tail (" — <the series>", as above), href }] (absent on an
//               event's page) (since round 50 each of these dates — `every`'s too — has its iso: a <time datetime>
//               around its label)
//   more        "More events" — ONE list of small cards (mini + tag): the next event of the same kind first (tag
//               "next": one starting AFTER this one — relatedEvents `after` —, never for the generic kinds), then, for
//               an event still to come, the events nearest to ITS day (comingNear: within AROUND_DAYS of it); once it
//               is over the next of its kind and up to three past ones like it (tag "past", their flyers as their
//               thumbnails — a workshop's past ones are its `similar`), or, with none of either, what is coming up. A
//               series' page: the next three events of the lists
//   similar     "Similar events", on the page of a kind whose table gives a flyers pattern (EVENT_KINDS flyers: the
//               four workshops), to come or over: { events (up to SIMILAR_SHOWN past events of its kind, topped up
//               with the other workshop kinds' when it has fewer of its own — mini, tag
//               "past", with their flyers' thumbnails), flyers (the Drive flyers of similar events that are not one of
//               those cards: [{ title, titleLang, when (its event's day, "" for a flyer of no event of the lists),
//               view, preview, thumb }] × ≤ FLYERS_SHOWN — never its own, a date's of its own series, a cancelled
//               event's, nor one of an event the page shows as a card) } | null (no pattern, or nothing to show)
//   meeting     the quiet line under "More events": an event still to come — the committee's meeting of ITS month
//               ({ when: with its year, href: that date on the committee's dates page }), and when that month has
//               none to come, for an event within AROUND_DAYS, the committee's next meeting ({ when, start }: its
//               page is /meetings/#committee-meeting); an event that is over and a series' page — the next meeting;
//               else null
//   month       { key, current (this month), toolkit (/monthly/<key>/ when the toolkit has it), gv, lv ({ pub,
//               label, theme, themeLang, url, ext (url is on another site), cover, soon }) } | null — the magazines of
//               the event's month (monthly.js monthModel), only when at least one issue of that month is OUT (a
//               tile that is not "Coming soon": issueOut) and never once the event is over (since round 50 an issue that is out — its
//               stories on the site — is never "Coming soon", even before its own page is known: url is then /read/'s
//               newest issue, or the magazine's issues page)
//   latest      "gv" on the Grapevine Meeting's pages — its series' page and EVERY date of it still to come, whatever
//               its month: the page shows Grapevine's issue (we listen to a story from it) — the issue of the date's month
//               when it is out (`month`), else Grapevine's newest issue under its own name (the template:
//               homeLatestIssue) —, "" on any other page
//   mini        { href, title, when, iso, tile, location, locationTba, isOnline, platform, tone, tentative, thumb,
//               tag } — another event as a small card (its own page); a date in its own series' list leaves
//               out what every date shares (title and location ""): its day and time are its name. (round 50) `when`
//               in an event page's words (pageWhen), `iso` its start for machines (isoOf); (round 54) no day of the week
//               in a Spanish tile, several days written as the pages' titles write them (dateRange; with clock times:
//               the range with its times, ev.rangeLabel); tentative: ""
//               or the key of what is still open (its badge's words)
//
// Never `?booth=start&bs=…` (booth.js: `bs` REPLACES the settings that device keeps for its booth — the event's name,
// the languages, the slides). The "Booth display" link is the About page's #booth section (its preview, its own
// "Start" and Settings buttons, its words); its "Start the display" link is /about/?booth=start with NO `bs`: the
// show opens at once with the settings the device already has (or the defaults), and changes none of them
// (booth.js startPage: only a `bs` value is ever saved).
import { eventPagePlan, relatedEvents, bingoHref, eventKind, EVENT_KINDS } from "./event-pages.js";
import {
  eventOrganizer, isCommitteeOrganizer, eventPlace, driveMatch, photoAlbums, flyerLinks,
  withoutJoinDetails, withoutJoinDetailsMd, withoutJoinValues, normalizeEvents, ownPageOf, platformOf, placeWords, cityAlone, committeeDatesPage,
  localIso, pageTimeLabel, ownWhen, seriesNextWords, organizerArticle, movedFromYmd, driveImageWidth,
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
const upperFirst = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);
const line = (v) => String(v ?? "").replace(/\s+/g, " ").trim();
// a title that names its language ("… (in Spanish)", "Reunión de Grapevine (en inglés)": committee.js SAYS_LANG) —
// its lede leaves these words out of the title and says the language in a sentence of its own (lede, titleLang)
const SAYS_LANG = /\s*\((?:in|en) (?:english|spanish|inglés|español)\)/i;
const AROUND_DAYS = 31;         // "More events": the events at most this many days before or after an event's own day
const SIMILAR_SHOWN = 3;        // "Similar events": the past events of its kind shown as cards…
const FLYERS_SHOWN = 4;         // …and the flyers of other similar events shown as tiles

/* ------------------------------------------------------------------ */
/*  The resource catalogue (the judge's spec §4)                       */
/* ------------------------------------------------------------------ */
// The rows of "Useful links", by id — a kind's own list is eleventy/event-pages.js EVENT_KINDS resources (the ONE list
// of a kind's links: useful(), below, reads it; its "deck" and "bingo" are made there). A resource the data cannot
// give (no writer's guide among the official documents, no display album, no official page) is left out.
// Labels: "evpage.res." + id (and + "_t" for its line), a lesson's own title and summary (config/orientation.yml),
// or a key. `act`: a row's action, shown as a button ("Start the display").
const LESSON = { omag: "magazines", osubs: "subscriptions", role: "role", littable: "literature-table", stories: "stories" };
const DRIVE_OR_DOCS = /^https?:\/\/(?:drive|docs)\.google\.com\//;
const ICON = {
  contribute: "pen-line", tips: "lightbulb", submit: "send", deadlines: "calendar-clock", kit: "file-text", record: "mic",
  published: "book-open-check", stories: "graduation-cap", booth: "monitor-play", littable: "table-2", displays: "images",
  offers: "tag", mags: "book-open", omag: "graduation-cap", osubs: "graduation-cap", listen: "headphones", watch: "play",
  sessions: "graduation-cap", gvr: "users", register: "user-plus", role: "graduation-cap", area: "landmark",
  official: "external-link", gvm: "video", weekly: "calendar-sync", lvshare: "send", bulletin: "megaphone",
};

function resource(id, c) {
  const { ev, kind, lang, site, db, full } = c;
  const mag = kind.mag;
  const r = (href, extra = {}) => ({
    id, labelKey: `evpage.res.${id}`, label: "", textKey: `evpage.res.${id}_t`, text: "", href, ext: /^https?:/.test(href || ""),
    icon: ICON[id] || "arrow-right", links: [], act: null, bingo: false, ...extra,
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
      // (round 54) an event held in Spanish (La Viña's): the Spanish guide first; a guide in the other language than the
      // page's is marked "(in Spanish)" / "(en inglés)" — the Spanish pages listed three English titles unmarked, the
      // one Spanish guide last
      const first = c.kind.spanish ? "es" : "";
      const sorted = first ? [...kit.filter((p) => p.lang === first), ...kit.filter((p) => p.lang !== first)] : kit;
      return r("", { links: sorted.map((p) => {
        const other = p.lang && p.lang !== lang ? p.lang : "";
        return { href: p.url, labelKey: "", label: line(p.title), lang: other, ext: true,
          note: other === "es" ? "evpage.res.in_spanish" : other === "en" ? "evpage.res.in_english" : "" };
      }) });
    }
    case "record": {
      const line_ = db.audio_project?.[mag === "both" ? (lang === "es" ? "lv" : "gv") : mag];
      const phone = line_ && line_.phone && line_.tel ? line_ : null;
      return r(lurl("/contribute/#record", lang), phone ? { links: [sub(`tel:${phone.tel}`, "evpage.res.record_call", { phone: phone.phone })] } : {});
    }
    case "published": return r(lurl(`/published/?scope=neta65${mag === "both" ? "" : `&pub=${mag}`}`, lang));
    case "booth":
      // (see the top of this file: the section with its own Start button, and a start link WITHOUT `bs` — the row's
      // action, "Start the display")
      return r(lurl("/about/#booth", lang), { act: { href: lurl("/about/?booth=start", lang), labelKey: "evpage.res.booth_start", note: "" } });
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
      // (a series' page: its own site is its "About" card's link, named for what it is — outsideLinks)
      const own = !ev ? "" : kind.outside ? (ev.linkExternal ? String(ev.link || "") : "") : ownPageOf(ev, siteUrl("/", site));
      const link = own && own !== (ev.flyer ? ev.flyer.view : "") && !DRIVE_OR_DOCS.test(own) && !platformOf(own) ? own : "";
      return !link ? null : r(link, { labelKey: "evpage.sec.official" });
    }
    // (the Grapevine Meeting's own pages: its section on /meetings/ is what happens at it — not a link to "the
    // Grapevine Meeting" under its own presentation's card of the same name)
    case "gvm": return r(lurl("/meetings/#grapevine-meeting", lang), kind.series === "grapevine-meeting"
      ? { labelKey: "evpage.res.gvm_more", textKey: "evpage.res.gvm_more_t" } : {});
    case "weekly": return r(lurl("/meetings/#weekly-open", lang));
    case "lvshare": return site.links?.lv_share_story ? r(site.links.lv_share_story) : null;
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

/* ------------------------------------------------------------------ */
/*  Words                                                              */
/* ------------------------------------------------------------------ */
// An event's day (and time) in words for a sentence: "Saturday, December 12, 2026, 10:00 AM – 2:00 PM CST" — in
// Spanish its first letter small, after "el" ("el sábado, 12 de diciembre de 2026, …").
function whenWords(ev, lang) {
  const s = line(ev.allDay || !ev.timeLabel ? ev.dateLabel : `${ev.dateLabel}, ${ev.timeLabel}`);
  return lang === "es" ? lowerFirst(s) : s;
}

// (round 50) An event's start for machines — a <time datetime> on its page (the hero's line, its Details' "When", the
// lists of dates): the site's wall time with its offset, "2027-01-06T19:00:00-06:00" (committee.js localIso, as its
// Event's startDate), or its day, "2026-12-16", for an all-day event or a day only. 152 of the 214 event pages had no
// machine-readable date at all (no Event: online only, a place to be announced …); now every one of them has.
function isoOf(ev) {
  if (!ev || !ev.startYmd) return "";
  return ev.allDay ? String(ev.startYmd) : localIso(ev.startMs, TZ) || String(ev.startYmd);
}

// (round 54's review) An event's time in the words of the event PAGES — its own page's hero, Details and share text,
// and its small card on another event's page: as its lists give it (committee.js ownTimeLabel), but a day an outside
// calendar gives without its time names what the event's page really offers instead of "the organizer's page", which
// no button of the page is called any more (committee.js pageTimeLabel; `seeOf`: the page's own outside links —
// pageLinks, below — say which: the event's website, a magazine's calendar listing, its page on another site, none).
// Its description in its page's head keeps ownTimeLabel's words (eventPageMeta: unchanged since before round 54).
function seeOf(ev, kind) {
  if (!ev || !ev.timeNotListed || ev.seriesOf || !ev.linkExternal) return "";
  const keys = pageLinks(ev, kind).map((l) => l.key);
  return keys.includes("evpage.link.event_site") ? "site" : keys.includes("evpage.link.listing_gv") ? "gv"
    : keys.includes("evpage.link.listing_lv") ? "lv" : keys.length ? "page" : "none";
}
const pageTime = (ev, site, lang, kind) => line(pageTimeLabel(ev, site, lang, seeOf(ev, kind || eventKind(ev, site))));
// …and its whole line, its day and its time ("Sunday, March 1, 2099 · Time not listed — see Grapevine's calendar
// listing"): committee.js ownWhen with those words.
const pageWhen = (ev, site, lang, kind) => (ev.timeNotListed ? [line(ev.dateLabel), pageTime(ev, site, lang, kind)].filter(Boolean).join(" · ")
  : line(ownWhen(ev, site, lang)));

// The line under an event's title in the hero: its day of the week and its time (its title has the date: eventPageMeta).
// (round 50: its time in its own page's words — pageTime, above: never "Time not listed — see event details", the page
// itself)
// (round 54) An event over several days: its days of the week only, "Friday – Sunday" / "Viernes a domingo" — the title
// above it gives the dates ("…, January 8 – 10, 2027"); until then the line repeated them, abbreviated another way.
// (round 54's second review) …when it is given as DAYS (ev.allDay: every such event of the lists today). One given
// WITH clock times — a file whose `start:` and `end:` are times on different days, a calendar's listing with its
// hours — keeps them: the whole range, "Fri, May 14, 6:00 PM CDT – Sun, May 16, 12:00 PM CDT" (ev.rangeLabel, the
// words of its card on /events/). The days of the week alone dropped its times from its own page — the hero, the
// Details' "When", the share text and its small card (multiDayWhen and mini, below).
function heroLine(ev, lang, site, kind) {
  if (ev.multiDay) return ev.allDay ? weekdayRange(ev, lang) : line(ev.rangeLabel);
  const tz = ev.allDay ? "UTC" : TZ;
  const d = ev.allDay ? new Date(`${ev.startYmd}T12:00:00Z`) : new Date(ev.startMs);
  const day = new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { weekday: "long", timeZone: tz }).format(d);
  return [day.charAt(0).toUpperCase() + day.slice(1), pageTime(ev, site, lang, kind)].filter(Boolean).join(" · ");
}

// The first and last moment of an event over several days, and the zone to read them in.
function span(ev) {
  return { tz: ev.allDay ? "UTC" : TZ, a: ev.allDay ? new Date(`${ev.startYmd}T12:00:00Z`) : new Date(ev.startMs),
    b: ev.allDay ? new Date(`${ev.endYmd}T12:00:00Z`) : new Date(ev.endMs - 1) };
}

// (round 54) "Friday – Sunday" / "Viernes a domingo": the days of the week of an event over several days.
function weekdayRange(ev, lang) {
  const { tz, a, b } = span(ev);
  const f = (d) => new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { weekday: "long", timeZone: tz }).format(d);
  const cap = (w) => w.charAt(0).toUpperCase() + w.slice(1);
  return lang === "es" ? `${cap(f(a))} a ${f(b)}` : `${cap(f(a))} – ${cap(f(b))}`;
}

// (round 54) The dates of an event over several days, written ONE way on its page — as its title writes them
// (committee.js eventDay: Intl's range): "January 8 – 10, 2027", "8–10 de enero de 2027". Until then the page had three:
// "Vie, 8 de ene – dom, 10 de ene de 2027", "8–10 de enero de 2027" and "del viernes, 8 de enero al domingo, 10 de enero".
function dateRange(ev, lang) {
  const { tz, a, b } = span(ev);
  return line(new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { month: "long", day: "numeric", year: "numeric", timeZone: tz }).formatRange(a, b));
}

// (round 50's acceptance) An event over several days, in its Details' "When": its days of the week and its dates
// ("Friday – Sunday, January 8 – 10, 2027"), and — given without its times (an outside calendar's listing:
// ev.timeNotListed) — where its page sends the reader for them (pageTime: "… · Time not listed — see the event website").
// One given WITH clock times: the range with its times (ev.rangeLabel — heroLine, above).
function multiDayWhen(ev, lang, site, kind) {
  if (!ev.allDay) return line(ev.rangeLabel);
  return [`${weekdayRange(ev, lang)}, ${dateRange(ev, lang)}`, ev.timeNotListed ? pageTime(ev, site, lang, kind) : ""].filter(Boolean).join(" · ");
}

// An event's place for people, its platform's name only (never a link): "Online on Zoom".
function onlinePlatform(ev) {
  return ev.isOnline ? line(ev.platform) : "";
}

// Held online only — joined from home, no place to come to (a place to be announced is still a place: a hybrid
// event's venue not known yet): its page has none of a table's tools — no Bingo cards to print and bring, no booth
// display (useful, below: TABLE).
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

// (round 50) The day a date the host moved stands in for, in words ("Thursday, November 26" / "jueves, 26 de
// noviembre"), "" for any other date (committee.js movedFromYmd: its series' rule's day of its month). (round 54) Its
// Details' "Part of" row says it — "Moved from Thursday, November 26" — in place of the series' rule, on a date that is
// over too: the November 18 workshop, a Wednesday, read "Repeats: Every fourth Thursday of the month".
function movedFrom(ev, rule, lang) {
  const ymd = ev && ev.seriesOf ? movedFromYmd(ev, rule) : "";
  if (!ymd) return "";
  const s = new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { weekday: "long", month: "long", day: "numeric", timeZone: "UTC" })
    .format(new Date(`${ymd}T12:00:00Z`));
  return lang === "es" ? lowerFirst(s) : s;
}

// (round 54) An organizer's name in an English sentence takes "the" when it is a committee's, a group's or an office's
// ("It was organized by the District 90 La Viña Committee."): the names a content/events file writes (`organizer:`).
const EN_THE = /\b(?:committee|intergroup|working group|group|office|district \d+)$/i;
function theIn(name, lang) {
  const known = organizerArticle(name, lang);
  if (known || lang !== "en") return known;
  return EN_THE.test(name) && !/^the\s/i.test(name) ? "the" : "";
}

const recordCategory = (ev) => String(ev.category || ev.item?.category || "");
// (round 50) an event of the magazines' calendars that a content/events file writes up (`type: calendar`: committee.js
// calendarOf) — its `organizer:` is said, as the listing named them; a bare listing's never (not ours to say)
const writtenUp = (ev) => ev?.item?.category === "manual";
// The language a title names at its end — "… (in Spanish)", "Reunión de Grapevine (en inglés)" —: "es" | "en" | "".
function titleLang(title) {
  const m = String(title || "").match(/\((?:in|en) (english|spanish|inglés|español)\)/i);
  return !m ? "" : /^(?:spanish|español)$/i.test(m[1]) ? "es" : "en";
}
function lede(ev, kind, site, lang, opt = {}) {
  const org = opt.outside && !writtenUp(ev) ? null : eventOrganizer(ev, site, lang);
  const ours = isCommitteeOrganizer(org, site);
  // (round 54's review) The sentence leaves the "(in Spanish)" / "(en inglés)" out of the title — so it says the
  // language itself, in a sentence of its own, in both directions: "It is held in Spanish." on the English page of La
  // Viña's workshop, "Es en inglés." on the Spanish page of the Grapevine Meeting. Until then the title's own words
  // were taken for said, and the lede said the language nowhere.
  const said = titleLang((opt.series && opt.series.title) || ev.title);
  // (an event that is over: "It was held in Spanish.", "It was organized by …" — but a date of a series that goes on
  // (opt.goesOn: its series has a page, dates still to come): what the series IS stays in the present tense, "… is
  // our AA Grapevine and La Viña literature table"; the banner above it says that THIS date took place)
  const was = !opt.series && ev.past && !opt.goesOn ? "_past" : "";
  // (its language when its title names it, else only when the data says Spanish — heldInSpanish —: one that does not
  // say so may be in English, in both languages — our literature table — or interpreted — an Area assembly —; the
  // Language fact says the rest)
  const held = said ? `evpage.lede.${said}${was}` : kind.spanish ? `evpage.lede.es${was}` : "";
  // (our committee: "It is organized by the NETA 65 Grapevine & La Viña Committee." — "Organiza: el Comité …")
  // (round 37's fixer: the Area by its name, with its article in Spanish — "Organiza: el Área 65 del Noreste de
  // Texas" —, as eventOrganizer names it for an assembly; any other organizer as the data writes it)
  const area = !ours && org && org.name && line(org.name) === line((lang !== "en" && site[`area_${lang}`]) || site.area);
  const cal = !opt.outside ? "" : recordCategory(ev) === "gv-calendar" ? "evpage.lede.cal_gv" : recordCategory(ev) === "lv-calendar" ? "evpage.lede.cal_lv" : "";
  // (round 50) another organizer's own name in Spanish takes its article in the sentence ("Organiza: el Comité
  // Permanente de La Viña del Distrito 90." — committee.js organizerArticle); (round 54) in English "the" before a
  // committee's, a group's or an office's name (theIn)
  const orgWords = orgName(org, site, lang);
  const the = !ours && !area ? theIn(orgWords, lang) : "";
  // (round 55) an event named after the group that holds it ("41st Annual Dallas Gathering of Eagles", by the Dallas
  // Gathering of Eagles): its title has said who — the sentence does not say the name again; Details still does
  const inTitle = !ours && !area && !ev.host && !!orgWords && line(ev.title).toLowerCase().includes(line(orgWords).toLowerCase());
  const base = { cal, title: "", next: "", nextTime: "", held, org: inTitle ? "" : the ? `${the} ${orgWords}` : orgWords,
    orgKey: ours ? `evpage.lede.org_ours${was}` : area ? `evpage.lede.org_area${was}` : `evpage.lede.org${was}` };
  if (opt.series) {
    const s = opt.series;
    // (round 50: a next date the host moved, or given without a time, says so — committee.js seriesNextWords: "…
    // Next: Wednesday, December 16, 2026 (instead of Thursday, December 24; time not announced).")
    const odd = !s.next.multiDay && (s.next.seriesOf || s.next.timeNotListed);
    // (the sentence ends with the date's TIME only for a date of one day with its hours: `timed`)
    const timed = !odd && !s.next.multiDay && !s.next.allDay && !!line(s.next.timeLabel);
    const next = odd ? seriesNextWords(s.next, lang, s.rule)
      : line(s.next.multiDay ? s.next.rangeLabel : s.next.allDay ? s.next.dateLabel : `${s.next.dateLabel}, ${s.next.timeLabel}`);
    // (in Spanish after "Próxima fecha:" its first letter small, as after any colon)
    // (round 54) a series' page: what it is, the language its title named, and its next date ("Next: …", the
    // sentence's last words: evpage.lede.next) — how often and who organizes it are its hero's line and its Details',
    // right beside it (until then said four times before anything new)
    // (round 54's second review) nextTime: the words of `next` that are its time, its last ones ("2:00 – 3:00 PM CST")
    // — the template keeps them, their zone and the sentence's full stop in one piece on a phone (macros lede); "" when
    // the sentence ends with no time (a day only, a range of days, a date the host moved or given without a time)
    return { ...base, key: "evpage.lede.is", title: line(String(s.title || ev.title || "").replace(SAYS_LANG, "")), org: "", cal: "",
      next: lang === "es" ? lowerFirst(next) : next, nextTime: timed ? line(s.next.timeLabel) : "" };
  }
  // (round 54) An event's own page: ONE quiet intro sentence — what it is ("… is an AA writing workshop."), then who
  // organizes it and whose calendar it is from. Its day, time and place are the hero's and its Details' — until then
  // this sentence gave them a third time (and the card a fourth). Its title here without the "(in Spanish)" /
  // "(en inglés)" at its end ("Reunión de … (en inglés) es una reunión …" read as a machine's): the sentence after it
  // says the language (`held`).
  return { ...base, key: was ? "evpage.lede.was" : "evpage.lede.is", title: line(String(ev.title || "").replace(SAYS_LANG, "")) };
}

// (round 39) An event's language only when the data says it (event-list.js heldInSaid: its `language:`, its series'
// setting, its words, La Viña as its host) — or a Grapevine event's (kind.mag "gv": the English magazine's): never
// "English" as a guess for the GV/LV booth (both languages), an Area assembly (often interpreted) or an orientation — nor
// (round 43) beside the "ES — Originally in Spanish" of a listing on Grapevine's calendar whose own words are Spanish.
// "en" | "es" | "both" | "". Its Details' "Language", and since round 50 its Event's inLanguage (the model's `held`).
function languageOf(ev, kind, site) {
  // (round 54) never a guess for a bare listing of a magazine's calendar (the SETA convention and El Paso's Jamboree
  // read "Language: English": Grapevine lists them, it does not hold them) — its own words or a file's `language:` only
  const guess = kind.mag === "gv" && !(kind.outside && !writtenUp(ev)) && ev.item?.lang !== "es";
  return heldInSaid(ev, site) || (guess ? "en" : "");
}

// (round 54) Details — the ONE complete block of an event's page (until then "Quick facts", beside a card that said
// the place, the platform, the meeting ID and the contact again). Its rows, each only when the data has it, in this
// order: what (its kind — never the generic "Event"), when, where (the venue and its address with a map; online only:
// "Online on Zoom"), district, join (how to join online: the platform when it is held at a place too, the link, the
// meeting ID, the passcode — only while it is to come), language, cost, who, organizer, contact, series ("Part of": its
// series' page, its rule — or "Moved from <the usual day>" on a date the host moved —, "All dates").
// An event that is OVER keeps when, where, language, organizer and its series only: nothing to decide any more (no
// cost, who can come, questions, map or way to join).
function facts(ev, kind, site, lang, opt = {}) {
  const out = [];
  const outside = opt.outside;
  const past = !opt.series && !!ev.past;
  const generic = kind.kind === "other" || kind.kind === "calendar";
  if (!past && !generic) out.push({ k: "what", vKey: kind.label });
  // (round 50: its time in its own page's words — pageWhen —, and its start for machines: iso, a <time>)
  out.push(opt.series ? { k: "when", v: line(opt.series.recurrence) }
    : { k: "when", v: ev.multiDay ? multiDayWhen(ev, lang, site, kind) : pageWhen(ev, site, lang, kind), iso: isoOf(ev) });
  const where = placeWords(ev);
  const platform = onlinePlatform(ev);
  if (ev.locationTba) out.push({ k: "where", vKey: "evpage.where_tba" });
  else if (where || ev.isOnline) {
    const addr = !past && !opt.noMap ? realAddress(ev) : "";
    out.push({ k: "where", v: where, vOnline: ev.isOnline && !where ? platform || "-" : "",
      map: addr ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(addr)}` : "" });
  }
  // (a content/events file's `district:` — the district that holds it, "87": shown only when the file names one)
  const district = String(ev.item?.extra?.district ?? "").trim();
  if (/^\d{1,3}$/.test(district)) out.push({ k: "district", v: district });
  // (how to join online, while it is to come: the template keeps the link, the ID and the passcode out of search
  // snippets and untranslated — data-nosnippet, translate="no"; held at a place too, the row names the platform, which
  // "Where" then does not)
  // (round 54: the passcode is the record's own field — a content/events file's `passcode: "…"`, extra.passcode: the
  // sync takes only a Zoom passcode written in quotes, in a file that gives a link or a meeting ID —, shown here and
  // NOWHERE else on the site: the calendars, the cards and the search keep the text's own sentence. Only with a link
  // or an ID in the row, never once the event is over — this whole row is for an event to come. A file that gives a
  // meeting ID and its passcode and no more — no link, no `online:` line — has the row too, for the two of them: its
  // card on /events/ has always shown that meeting ID; without a passcode such a file's page is as it was)
  // (`on`: the platform's name for the button's words — "Join on Zoom", the hero's own —, "" when the data names none:
  // "Join online". `ask`: the link is shared on request — an e-mail to the event's contact, whose address the row
  // shows as words too (`mail`: who cannot open a mailto: link, and the printed sheet, still have it))
  const askMail = !past && ev.isOnline && ev.askLink ? line(ev.contact) : "";
  const passcode = past ? "" : line(ev.item?.extra?.passcode);
  if (!past && (ev.isOnline || (ev.meetingId && passcode))) {
    const join = { k: "join", platform: where || ev.locationTba ? platform || "-" : "", on: platform, href: line(ev.online), id: line(ev.meetingId),
      idKey: ev.meetingIdKey || "committee.meeting.id", passcode: ev.meetingId || ev.online ? passcode : "",
      ask: ev.askLink ? { href: ev.askLink.href, label: ev.askLink.label, mail: askMail } : null };
    if (join.platform || join.href || join.id || join.ask) out.push(join);
  }
  // (its language only when the data says it: languageOf)
  const held = languageOf(ev, kind, site);
  if (held) out.push({ k: "language", vKey: `evpage.lang_${held}` });
  const org = outside && !writtenUp(ev) ? null : eventOrganizer(ev, site, lang);
  // (the committee itself: its About page on this site — its Organization's url is the site's own home; anyone else:
  // its own site, when the data gives one)
  const ours = isCommitteeOrganizer(org, site);
  // ("Free" for the committee's own events. A record's own cost would be shown as written, in the page's language —
  // pickLang: its i18n.cost, else extra.cost —, but no event file can give one today: the sync reads no `cost:`
  // (how-to/flyers-and-events.md 13.3 is the worked example that adds it))
  const cost = line(pickLang(ev.item, "cost", lang));
  if (!past && cost) out.push({ k: "cost", v: cost });
  else if (!past && ours) out.push({ k: "cost", vKey: "evpage.free" });
  // (round 54's second review: never on a bare listing of a magazine's calendar — its kind is its title's, and the
  // kind's sentence is about OUR events: another Area's "GSR/DCM Orientation" on Grapevine's calendar read "All AA
  // members of NETA 65 — GSRs and DCMs above all." Not ours to say who may come to someone else's event: the guard of
  // the Language row and of the table's tools)
  if (!past && kind.who && !(outside && !writtenUp(ev))) out.push({ k: "who", vKey: kind.who });
  // (once it is over its label is in the past too — "Organizó" under a lede that says "Organizó: …"; the English
  // "Organized by" reads both ways: labelKey, the row's own label. (round 54's second review) ONLY where the lede is
  // in the past too: a date of a series that goes on (opt.partOf — its series has a page: the lede's own `goesOn`,
  // both from the page's hub) keeps "Organiza" — its lede says "Organiza: …", what the series IS, and the Spanish
  // page said who organizes it in two tenses five lines apart; the banner above says that this date took place)
  if (org && org.name) out.push({ k: "organizer", ...(past && !opt.partOf ? { labelKey: "evpage.facts.organizer_past" } : {}), v: orgName(org, site, lang),
    href: ours ? lurl("/about/", lang) : org.url || "", ext: !ours && /^https?:/.test(org.url || "") });
  // (who to write to: the event's own contact — La Viña's workshop: lveditorial@ —, else the committee's address for
  // the committee's own events; never ours for an event someone else holds. Left out when it is the very address the
  // "Ask by e-mail for the link" row above writes to and shows: the Area Chairs meetings offered one e-mail four times)
  const mail = line(opt.contact || ev.contact || (org && isCommitteeOrganizer(org, site) ? site.contact_email : ""));
  if (!past && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(mail) && mail.toLowerCase() !== askMail.toLowerCase()) out.push({ k: "contact", v: mail, mail: true });
  // (a date of a series: its series' page, its rule — a date the host moved says the day it stands in for instead — and
  // every date of it; until round 54 a banner, a "Repeats" row and a button in the hero)
  if (!opt.series && opt.partOf) {
    const moved = movedFrom(ev, opt.rule, lang);
    out.push({ k: "series", v: opt.partOf.title, href: opt.partOf.href, rule: moved ? "" : line(opt.recurrence), moved,
      all: `${opt.partOf.href}#evp-all-dates` });
  }
  return out;
}

/* ------------------------------------------------------------------ */
/*  Small cards                                                        */
/* ------------------------------------------------------------------ */
// c: { site, lang, kind (the event's own, when the caller has it) } — (round 50) its time in an event page's words
// (pageWhen: these cards are on the events' own pages, which never say "see event details"), and its start for
// machines (iso: a <time datetime>)
// (same: a series' date among its series' dates — { title, location }: what every date shares is left out, so the
// list says each date's day and time, and only what differs)
// (round 54's review) `tentative`: its "Details to be confirmed" badge — with what is still open as its tooltip and
// its words for who listens (openParts, as its own page's banner: the general "The date, place or times may still
// change" only when the data knows no better) —, "" when nothing is, when it is over, and on a card that says the
// one open thing itself ("Venue to be announced" right above a badge that said it again); a card that says so with
// its times open too keeps the badge for the times alone — the place is said once.
const placeOf = (ev) => (ev.locationTba ? line(ev.location) : placeWords(ev));
function mini(ev, href, c, same = null) {
  const title = line(ev.title), place = placeOf(ev);
  const location = same && same.location === place ? "" : place;
  const open = ev.tentative && !ev.past ? openParts(ev) : "";
  // (the card's own line says "Venue to be announced")
  const saysPlace = !!ev.locationTba && !!location;
  return {
    href, title: same && same.title === title ? "" : title, iso: isoOf(ev),
    // (round 54: several days, written as the pages' titles write them — "January 8 – 10, 2027", "8–10 de enero de 2027";
    // several days WITH clock times: the range with its times, as its own page's hero — heroLine)
    when: ev.multiDay ? (ev.allDay ? dateRange(ev, c.lang) : line(ev.rangeLabel)) : pageWhen(ev, c.site, c.lang, c.kind),
    // (round 54: in Spanish no day of the week in the tile — "DIC 22 mar" read as two months; the line beside it says
    // "martes" in full)
    tile: { ...ev.tile, wd: c.lang === "es" ? "" : ev.tile.wd }, location, locationTba: !!ev.locationTba,
    isOnline: !!ev.isOnline, platform: line(ev.platform), tone: eventTone(ev),
    tentative: !saysPlace ? open : open === "evpage.status.tbc_place" ? "" : open === "evpage.status.tbc_both" ? "evpage.status.tbc_times" : open,
    thumb: ev.flyer && ev.flyer.thumb ? ev.flyer.thumb : "",
  };
}
const miniOf = (p, c) => mini(p.ev, p.path, { ...c, kind: p.kind });
// A plan's page as a small card of "More events" or "Similar events": its tag ("next": the next of the page's kind,
// "past": one that is over, "": neither) and its flyer's thumbnail only where the list shows them.
function card(x, c, tag = "", thumbs = false) {
  const mi = miniOf(x, c);
  return { ...mi, tag, thumb: thumbs ? mi.thumb : "" };
}

/* ------------------------------------------------------------------ */
/*  The magazines of a month                                           */
/* ------------------------------------------------------------------ */
// An issue of a month's model that is OUT: its tile is not "Coming soon" (monthOf's `soon`: it has its page at the
// magazine, or its stories are on the site). A cover alone — captured ahead of the issue — does not make it out.
const issueOut = (x) => !!x && !x.soon;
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
// Viña's writing workshop → taller-de-escritura) while the site has it, else the kind's own → { href (it starts:
// /orientation/?present=<id>), card (its card on /orientation/: what it is about), title, close (the closest deck, not
// the kind's own), lang (the language the deck is written in: its row's button says so where it isn't the page's) }.
// c: { decks } — the presentations the site has.
function deckOf(c, kind, lang) {
  const byId = (id) => (id ? c.decks.find((x) => x && x.id === id) : null);
  const d = byId(kind.deckEs) || byId(kind.deck);
  if (!d) return null;
  const pick = (o) => (o && typeof o === "object" ? o[lang] || o.en || "" : String(o || ""));
  return { href: lurl(`/orientation/?present=${encodeURIComponent(d.id)}`, lang),
    card: lurl(`/orientation/#pres-${d.id}`, lang), title: line(pick(d.card?.title) || pick(d.title)), close: !!kind.deckClose,
    lang: d.lang === "es" ? "es" : "en" };
}

// A row of "Useful links" (macros/event-page.njk useful), every field given.
const usefulRow = (id, extra) => ({ id, labelKey: "", label: "", textKey: "", text: "", href: "", ext: false, icon: "arrow-right", links: [], act: null, bingo: false, ...extra });
// The row of a kind's presentation, null when the site has none for it: its title — its card on /orientation/, what it
// is about —, its action — start it. A deck written in the other language than the page's says so on its button
// ("Start the presentation (in Spanish)", "Iniciar la presentación (en inglés)": until round 54 a badge on its card).
function deckRow(c, kind, lang) {
  const d = deckOf(c, kind, lang);
  return !d ? null : usefulRow("deck", { label: d.title, textKey: d.close ? "evpage.res.deck_close_t" : "evpage.res.deck_t", href: d.card, icon: "presentation",
    act: { href: d.href, labelKey: "evpage.cta.start", note: d.lang === lang ? "" : d.lang === "es" ? "evpage.res.in_spanish" : "evpage.res.in_english" } });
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
// (/events/series/committee-meeting/#ev-committee-2028-12-20) } — or null. The quiet line under an event's "More
// events" (since round 43's review; round 54: no "Around this date" section any more): the NEXT meeting, without its
// year, on the page of a date of 2028 read as a day of 2028.
function meetingOfMonth(c, lang, monthKey) {
  const page = committeeDatesPage(c.db.events?.items, c.site, lang);
  const ev = page.dates.find((d) => d.monthKey === monthKey);
  return ev ? { when: whenWords(ev, lang), href: `${page.path}#${ev.anchor}` } : null;
}

// what a series' dates share (its title, its next date's place): left out of each date's small card
const sameOf = (h) => ({ title: line(h.series.title), location: placeOf(h.next) });

// The (at most) n events still to come nearest to an event's own day, within AROUND_DAYS of it (of any kind; never itself
// or a date of its own series; of another series the date nearest to it), in date order. Fewer, or none, when nothing is
// near: without the limit the one event of the last year's list was "around" every date of the year after it.
// `taken`: the pages the list shows already (the next of its kind) — never one of them again, nor another date of
// their series; the n nearest are chosen among the rest (cutting the list after the fact dropped its last by date,
// which could be the nearest of all).
function comingNear(c, p, n, taken = []) {
  const near = (x) => Math.abs(x.ev.startMs - p.ev.startMs);
  // (a date of its own series: only for a page that IS a series' date — an event of no series has hubKey "", as every
  // other event of no series does: comparing the keys alone kept all of them out, and its "More events" listed the
  // monthly series' dates only)
  const own = (x) => !!p.hubKey && x.hubKey === p.hubKey;
  const pool = c.plan.pages.filter((x) => x.lang === p.lang && !x.ev.past && x.anchor !== p.anchor && !own(x)
    && !taken.some((t) => t.anchor === x.anchor) && near(x) <= AROUND_DAYS * 864e5)
    .sort((a, b) => near(a) - near(b) || a.ev.startMs - b.ev.startMs || a.anchor.localeCompare(b.anchor));
  const out = [], seen = new Set(taken.map((t) => t.hubKey).filter(Boolean));
  for (const x of pool) {
    if (out.length >= n) break;
    if (x.hubKey && seen.has(x.hubKey)) continue;
    if (x.hubKey) seen.add(x.hubKey);
    out.push(x);
  }
  return out.sort((a, b) => a.ev.startMs - b.ev.startMs || a.anchor.localeCompare(b.anchor));
}

/* ------------------------------------------------------------------ */
/*  An event's own page (round 54)                                     */
/* ------------------------------------------------------------------ */
const hostOfUrl = (u) => {
  try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return ""; }
};
const rootPage = (u) => {
  try { return new URL(u).pathname.replace(/\/(?:home|index\.\w+)?$/, "") === ""; } catch { return false; }
};
const MAG_SITE = /(?:^|\.)(?:aagrapevine|aalavina)\.org$/;

// The outside pages of an event, each labelled for what it IS (until round 54 every one was "Organizer's page" — the
// SETA convention's opened AA Grapevine's listing, the CityWide booth's the host gathering's site — and the same link
// was offered again as an "Official page" card): [{ href, key, host, main }] — which of them its page shows: pageLinks
//   evpage.link.event_site   the event's own website, which a magazine's listing names (extra.website: an https page,
//                            never a Drive / Docs file, a meeting's room or the listing itself) — first;
//                            (the event's OWN link — a file's `url:`, a listing's address, the four below — may be
//                            http:// too: the sync asks https of `organizer_url:` only, and until round 54 the page
//                            showed its button for any outside link; an http `url:` vanished without a word)
//   evpage.link.listing_gv / _lv   a magazine's calendar listing of it;
//   evpage.link.on_host      its page on another site ("Event page on neta65.org");
//   evpage.link.website      a site's home page (the CityWide booth's link: the host gathering's site);
//   evpage.link.gfile        a file on Google Drive or Google Docs that its `url:` gives — a program, a sign-up form —
//                            ("Event information on Google Drive"): /events/' card offers it too (its "Organizer's
//                            page" button), and the page would be the only place without it.
// Never its flyer (the page shows it — the same Drive file under any address of it), nor a meeting's room (how to
// join: its Details); the event's own website is never a Drive / Docs file.
function outsideLinks(ev) {
  const flyers = new Set(flyersOf(ev).filter(Boolean));
  const flyerIds = new Set([...flyers].map(driveIdOf).filter(Boolean));
  const ok = (u, scheme = /^https?:\/\//) => scheme.test(u) && !flyers.has(u) && !(DRIVE_OR_DOCS.test(u) && flyerIds.has(driveIdOf(u))) && !platformOf(u);
  const link = ev.linkExternal && ok(String(ev.link || "")) ? String(ev.link) : "";
  const cat = recordCategory(ev);
  const listing = link && MAG_SITE.test(hostOfUrl(link)) && (cat === "gv-calendar" || cat === "lv-calendar");
  const site_ = line(ev.item?.extra?.website);
  const out = [];
  if (ok(site_, /^https:\/\//) && !DRIVE_OR_DOCS.test(site_) && site_ !== link && !MAG_SITE.test(hostOfUrl(site_))) out.push({ href: site_, key: "evpage.link.event_site", host: hostOfUrl(site_), main: true });
  if (link) out.push({ href: link, host: hostOfUrl(link), main: !out.length,
    key: listing ? (cat === "lv-calendar" ? "evpage.link.listing_lv" : "evpage.link.listing_gv")
      : DRIVE_OR_DOCS.test(link) ? "evpage.link.gfile" : rootPage(link) ? "evpage.link.website" : "evpage.link.on_host" });
  return out;
}

// The committee's OWN workshop kinds (eleventy/event-pages.js EVENT_KINDS: the four with a flyers pattern — a writing,
// a recording, an information workshop, a GVR/RLV orientation; never La Viña's own monthly workshop on Zoom). A kind
// is given by an event's TITLE to any event — also to a bare listing of a magazine's calendar ("Taller de escritura
// …" on La Viña's calendar): whose event it is, is another question (pageLinks, below: kind.outside, writtenUp).
const ownWorkshop = (kind) => !!kind && kind.family === "workshop" && !!kind.flyers;

// The outside pages an event's page SHOWS — its "About" card's buttons, its printed lines (round 54's review):
//   · while it is to come: every one of outsideLinks;
//   · once it is over: none for the committee's own workshop kinds (a workshop's page on the Area's site is its
//     calendar entry there: nothing to read once its day is over — the audit's case); an event the committee does NOT
//     organize — an assembly, an ACM, a town hall, a GSR/DCM orientation, the booth's host gathering, a magazine
//     calendar's listing, an intergroup's meeting, any other — keeps its information pages, labelled as before its day
//     (until then a town hall that was over linked the Area's site nowhere), but never a file on Google Drive / Docs (a
//     program, a sign-up form: nothing to sign up for any more).
//     (round 54's second review) A bare listing of a magazine's calendar (kind.outside, written up by no
//     content/events file: writtenUp) keeps its link WHATEVER its title: one titled as a workshop ("Taller de
//     Escritura de La Viña — Houston", "Writing workshop …") has a workshop's kind and is still someone else's event
//     — it lost its calendar listing with its day, and its page and its small cards then said "Time not announced
//     yet" about a day that was over (seeOf reads these links).
// A page that is over never gives a way to join, to register or to add the event to a calendar: a meeting's room is
// no outside page at any time (outsideLinks), and the hero's actions and the Details' "Join" row are gone with the day.
function pageLinks(ev, kind) {
  const links = outsideLinks(ev);
  if (!ev.past) return links;
  return ownWorkshop(kind) && !(kind.outside && !writtenUp(ev)) ? [] : links.filter((l) => l.key !== "evpage.link.gfile");
}

// "Useful links": the rows of an event's (or a series') page, compact — its agenda (a link its own text names
// "Agenda…": its own, no kind's), then the rows of its KIND in the kind's own order (eleventy/event-pages.js
// EVENT_KINDS resources, the ONE list of a kind's links: its presentation(s) — "deck", with its "Start the
// presentation" action; "booth", the booth display, with "Start the display" —, "bingo" — the builder filled in for
// this event —, its guides, then the rep's and the booth's tools). Until round 54 "Get ready": a card for the
// presentation, one for the Bingo cards and the kind's whole catalogue as a grid of cards.
//   · A table's tools (TABLE: the Bingo cards, the booth display, the literature-table lesson, our displays' photos,
//     the stores' offers) need a place to bring them to: none on the page of an event held online only, nor of a bare
//     listing of a magazine's calendar (someone else's event, which that magazine lists — not ours to set a table at).
//   · (round 54's third review) Nor, on such a bare listing, the row "Our Area's website" (`area` — a kind's own row
//     or its fallback): the listing's kind is only its TITLE's — another Area's "GSR/DCM Orientation" or assembly on
//     Grapevine's calendar —, and the Area whose event it is, is not ours (the guard of its "Who can come" and its
//     Language rows: facts).
//   · Once it is over (PAST_OFF): no agenda and no Bingo cards — nothing to get ready any more —, and no "official
//     page" row (an event the committee does not organize keeps its outside page as its "About" card's button:
//     pageLinks). Its presentation, the booth display and its guides stay.
//   · Never a row that only repeats a link the page already gives (`shown`: its outside pages' buttons, its
//     organizer's own site), never a row twice.
const TABLE = new Set(["bingo", "booth", "littable", "displays", "offers"]);
const PAST_OFF = new Set(["agenda", "bingo", "official"]);
const AGENDA_LINK = /\[(agenda[^\]]{0,40})\]\((https?:\/\/[^)\s]+)\)/i;

function useful(c, shown) {
  const { ev, kind, lang } = c;
  const over = !c.hub && !!ev.past;
  const bare = !!(kind.outside && !writtenUp(ev));
  const table = !onlineOnly(ev) && !bare;
  const out = [];
  const row = usefulRow;
  for (const id of ["agenda", ...kind.resources]) {
    if ((over && PAST_OFF.has(id)) || (TABLE.has(id) && !table) || (bare && id === "area")) continue;
    let r = null;
    if (id === "agenda") {
      const m = String(ev.body || "").match(AGENDA_LINK);
      if (m) r = row(id, { label: line(m[1]), textKey: "evpage.res.agenda_t", href: m[2], ext: true, icon: "list-checks" });
    } else if (id === "deck") {
      r = deckRow(c, kind, lang);
    } else if (id === "bingo") {
      const href = bingoHref(ev, kind, lang);
      if (href) r = row(id, { labelKey: "evpage.sec.bingo", textKey: "evpage.sec.bingo_text", href, icon: "grid-3x3", bingo: true });
    } else {
      r = resource(id, c);
      const fb = kind.resourceFallback && kind.resourceFallback[id];
      if (!r && fb && !(bare && fb === "area")) r = resource(fb, c);
    }
    // (never a link the page already gives: its outside page's button, its organizer's own site)
    if (!r || (r.href && shown.includes(r.href.replace(/\/$/, ""))) || out.some((o) => o.id === r.id)) continue;
    out.push(r);
  }
  return out;
}

// "Similar events", on the page of a kind that has a flyers pattern (EVENT_KINDS flyers: the four workshops — the
// owner's list for a workshop's page: "similar events, their flyers"), to come or over: up to SIMILAR_SHOWN past
// events of its kind as small cards, each with its flyer's thumbnail, then the Drive flyers of OTHER similar events
// as tiles (the newest FLYERS_SHOWN the pattern finds) — nothing shown twice. Never among the tiles:
//   · its own flyer (and, for a date the host moved, its series' flyers, which it does not show: ev.ruleFlyers);
//   · a flyer of another date of its own series — the flyers of that series' events, and whatever the series' own
//     config/site.yml flyer_match finds (until round 54 La Viña's workshop of November 18 was a "similar event" on
//     every other date of that workshop);
//   · the flyer of an event the page already shows as a card (`cards`: these past ones, and "More events");
//   · a cancelled event's flyer (db.events.cancelled: it is off the site).
// A tile is named as its event is, with its day, when the flyer is an event's of the lists (its title in the page's
// language, without the hours and the place a dated flyer's file name carries; `when`: "Sat, Sep 26, 2026" — the
// chips' one short date, chipDay); else by its Drive title alone.
// (round 54's review — the owner's list holds for EVERY workshop's page) A kind with fewer past events of its own than
// the section shows — the one recording workshop, the one information workshop: until then their pages had no
// "Similar events" at all — is topped up with past events of the OTHER workshop kinds, those of its magazine first
// (La Viña's recording workshop: La Viña's writing workshops), and its tiles are then the flyers the workshop kinds'
// patterns find together (workshopsLike). Every rule above holds for them too.
//   past   the past events to show as cards (plan pages);   cards   every event the page shows as a card;
//   pattern   the flyers' pattern (a RegExp source): the kind's own, or the workshop kinds' together
// → { events: [mini], flyers: [{ title, titleLang, when, view, preview, thumb }] } | null (no pattern, or nothing to show).
function driveIdOf(url) {
  const m = String(url || "").match(/\/d\/([\w-]{10,})/) || String(url || "").match(/[?&]id=([\w-]{10,})/);
  return m ? m[1] : "";
}
const flyersOf = (ev) => [ev && ev.flyer ? ev.flyer.view : "", ...((ev && ev.ruleFlyers) || []).map((f) => f.view)];

const WORKSHOP_FLYERS = Object.values(EVENT_KINDS).filter(ownWorkshop).map((k) => `(?:${k.flyers})`).join("|");
// The past events a workshop's "Similar events" shows as cards, and the pattern of its flyer tiles: its own kind's —
// or, with fewer than SIMILAR_SHOWN of its own, those and past events of the other workshop kinds (its magazine's
// first; each group newest first, one date of a series: relatedEvents) and the workshop kinds' patterns together.
// page: a plan's page or hub; own: the past events of its own kind (relatedEvents sameKind).
function workshopsLike(c, page, kind, own) {
  if (!ownWorkshop(kind) || own.length >= SIMILAR_SHOWN) return { past: own, pattern: kind.flyers };
  const others = relatedEvents(c.plan, page, { past: true, n: c.plan.pages.length, site: c.site })
    .filter((x) => ownWorkshop(x.kind) && x.kind.kind !== kind.kind && !own.includes(x));
  const mine = (x) => x.kind.mag === kind.mag;
  return { past: [...own, ...[...others.filter(mine), ...others.filter((x) => !mine(x))].slice(0, SIMILAR_SHOWN - own.length)],
    pattern: WORKSHOP_FLYERS };
}

function similar(c, past, cards, pattern) {
  const { ev, kind, lang, db, site } = c;
  if (!kind.flyers || !pattern) return null;
  const drive = db.drive?.items || [];
  const skip = new Set();
  const add = (url) => { const id = driveIdOf(url); if (id) skip.add(id); };
  flyersOf(ev).forEach(add);
  for (const x of cards) flyersOf(x.ev).forEach(add);
  const named = new Map();           // a Drive file → the event of the lists whose flyer it is: { title, when }
  for (const x of c.plan.pages) {
    if (x.lang !== lang) continue;
    if (kind.series && x.kind.series === kind.series) flyersOf(x.ev).forEach(add);
    const id = x.ev.flyer ? driveIdOf(x.ev.flyer.view) : "";
    // (its day as the chips write a date — chipDay, the ONE short form with its year, its first letter capital: "Sat,
    // Sep 26, 2026", "Sáb, 26 sept de 2026"; until round 54's second review a formatter of its own gave Spanish a
    // third form, "Sáb, 26 de sept de 2026")
    if (id && !named.has(id)) named.set(id, { title: line(x.ev.title), when: x.ev.multiDay ? dateRange(x.ev, lang) : upperFirst(chipDay(x.ev, lang, { wd: true, year: true })) });
  }
  if (kind.series) {
    const raw = site.recurring_events;
    const entry = (Array.isArray(raw) ? raw : raw && typeof raw === "object" ? [raw] : []).find((e) => e && String(e.key ?? "") === kind.series);
    for (const it of (entry && entry.flyer_match ? driveMatch(drive, entry.flyer_match, "flyers", drive.length + 1) : null) || []) add(it.extra?.view_url || it.url);
  }
  for (const it of db.events?.cancelled || []) {
    if (!it || typeof it !== "object") continue;
    [it.url, it.extra?.flyer_url].forEach(add);
  }
  const flyers = (driveMatch(drive, pattern, "flyers", drive.length + 1) || [])
    .filter((it) => !skip.has(driveIdOf(it.extra?.view_url || it.url)))
    .slice(0, FLYERS_SHOWN)
    .map((it) => {
      const view = it.extra?.view_url || it.url;
      const own = line(pickLang(it, "title", lang) || it.title);
      const of = named.get(driveIdOf(view));
      const f = flyerLinks(view) || {};
      // (a Drive title shown as uploaded, in another language than the page's: marked for who listens)
      return { title: of ? of.title : own, when: of ? of.when : "",
        titleLang: !of && it.lang && it.lang !== lang && own === line(it.title) ? it.lang : "",
        view: f.view || "", preview: f.preview || "", thumb: f.thumb || "" };
    })
    .filter((f) => f.view);
  const events = past.map((x) => card(x, { site, lang }, "past", true));
  return events.length || flyers.length ? { events, flyers } : null;
}

// A date of a series in a few characters, for a chip — written ONE way on its series' page and on its dates' pages
// (round 54's review: in Spanish there were three — "sáb, 9 ene", "sáb, 12 de dic de 2026", "12 dic de 2026"): its day
// as the lists' tiles write it (ev.shortLabel: "Jan 9", "9 ene"), its day of the week before it when asked (wd: "Sat,
// Jan 9", "sáb, 9 ene") and its year after it when asked (year: "Jan 9, 2027", "9 ene de 2027").
function chipDay(d, lang, { wd = false, year = false } = {}) {
  const day = `${wd && d.tile && d.tile.wd ? `${d.tile.wd}, ` : ""}${line(d.shortLabel)}`;
  return year ? `${day}${lang === "es" ? " de " : ", "}${String(d.startYmd || "").slice(0, 4)}` : day;
}
// …and the rest of a chip's words for who hears only the link (sr-only): its year, when the chip does not show it, as
// each language says it — ", 2027", " de 2027" (the Spanish series pages said ", 2027") —, then the series.
const chipTail = (d, lang, title, year) => `${year ? "" : `${lang === "es" ? " de " : ", "}${String(d.startYmd || "").slice(0, 4)}`} — ${title}`;

// A series' date among its neighbours, as chips (until round 54 six cards): the date before it, its own (current), the
// three after it — a date that is over: the series' next three —, each to its own page → [{ label ("Jan 6", with its
// year when it is not this date's: "Jan 5, 2028" — no day of the week: the dates of a series share it, and the Spanish
// "mar" reads as March), iso, tail (for who hears only the link: ", 2027 — <the series>"), href, current, moved ("new
// date": a date the host moved that is still to come — never one that is over, "Nov 18, 2026 NEW DATE" beside the
// January date read as a date rescheduled) }].
const CHIPS_AFTER = 3;
function dateChips(hub, ev, lang) {
  const all = hub.allDates, pages = hub.allPages;
  const i = ev.past ? -1 : all.findIndex((d) => d.anchor === ev.anchor);
  const list = [];
  const add = (d, page, current) => { if (d && (page || current)) list.push({ d, href: page ? page.path : "", current }); };
  if (i === 0 && hub.pastDates[0] && !ev.past) add(hub.pastDates[0], hub.pastPages[0], false);
  if (i > 0) add(all[i - 1], pages[i - 1], false);
  if (i >= 0) add(all[i], pages[i], true);
  else list.push({ d: ev, href: "", current: true });
  for (let n = i + 1; n < all.length && n <= i + CHIPS_AFTER; n++) add(all[n], pages[n], false);
  const year = String(ev.startYmd || "").slice(0, 4);
  const title = line(hub.series.title);
  return list.map(({ d, href, current }) => {
    const other = String(d.startYmd || "").slice(0, 4) !== year;
    return { label: chipDay(d, lang, { year: other }), iso: isoOf(d), tail: chipTail(d, lang, title, other),
      href: current ? "" : href, current, moved: !!d.seriesOf && !d.past };
  });
}

// What is still open about a tentative event, as far as the data knows (its banner — until round 54 "The date, place
// or times may still change" on every one): its place (a place to be announced), its times (given as days only),
// both, or "" — the general sentence.
function openParts(ev) {
  const place = !!ev.locationTba, times = !!ev.allDay && !ev.timeNotListed;
  return place && times ? "evpage.status.tbc_both" : place ? "evpage.status.tbc_place" : times ? "evpage.status.tbc_times" : "committee.events.tentative_help";
}

// The day(s) of an event that is over, for its banner: { key, day } — "This event took place on Saturday, December
// 12, 2026." (in Spanish after "el": its first letter small), several days: "… took place on January 8 – 10, 2027."
function tookPlace(ev, lang) {
  if (ev.multiDay) return { key: "evpage.status.took_range", day: dateRange(ev, lang) };
  const day = line(ev.dateLabel);
  return { key: "evpage.status.took", day: lang === "es" ? lowerFirst(day) : day };
}

function eventModel(c, p) {
  const lang = p.lang, ev = p.ev, kind = p.kind, site = c.site;
  const cl = { ...c, lang, ev, kind };
  const outside = kind.outside;
  const hub = p.hubPath ? c.plan.byPath[p.hubPath] : null;
  const series = hub ? { title: line(hub.series.title), href: hub.path } : null;
  const own = { site, lang };
  const generic = kind.kind === "other" || kind.kind === "calendar";
  // ---- the other events: ONE list, at most 3 small cards (4 once it is over)
  // (round 50) the next of its kind AFTER this one: never an earlier event under "Next <kind>" (none later: no box);
  // (round 54) never for the generic kinds ("Next event" said nothing)
  const nextSame = generic ? null
    : relatedEvents(c.plan, p, { sameKind: true, n: 1, site, after: ev.past ? undefined : ev.startMs })[0] || null;
  // (the past events of its kind: a workshop's — a kind with a flyers pattern — are its "Similar events", on its page
  // to come too, topped up with the other workshop kinds' when it has few of its own (workshopsLike); any other kind's
  // are among "More events" once it is over)
  const pastSame = generic || (!kind.flyers && !ev.past) ? []
    : relatedEvents(c.plan, p, { sameKind: true, past: true, n: SIMILAR_SHOWN, site });
  const like = workshopsLike(c, p, kind, pastSame);
  let shownMore = nextSame ? [nextSame] : [];
  let more = nextSame ? [card(nextSame, own, "next")] : [];
  if (ev.past) {
    // (once it is over: the next of its kind, then up to 3 past ones like it — their flyers as their thumbnails; none of
    // either: what is coming up)
    if (!kind.flyers) {
      shownMore.push(...pastSame);
      more.push(...pastSame.map((x) => card(x, own, "past", true)));
    }
    if (!more.length) {
      shownMore = relatedEvents(c.plan, p, { n: 3, site });
      more = shownMore.map((x) => card(x, own));
    }
  } else {
    // (still to come: the events nearest to ITS day — until round 54 the site's next three, the same on every page, for
    // an event eleven months away)
    shownMore.push(...comingNear(c, p, 3 - shownMore.length, shownMore));
    more = shownMore.map((x) => card(x, own, x === nextSame ? "next" : ""));
  }
  // (the committee's meeting of ITS month — once it is over, or when that one is over, the next one)
  const soon = !ev.past && ev.startMs - c.now.getTime() <= AROUND_DAYS * 864e5;
  const meeting = (ev.past ? null : meetingOfMonth(c, lang, ev.monthKey)) || (ev.past || soon ? nextMeeting(c, lang) : null);
  // ---- its own words
  // once it is over: its summary without how to join (withoutJoinDetails: the sentences that say it; withoutJoinValues:
  // those that give its own meeting ID or link bare) — never its body, which the page then leaves out
  const summary = ev.past ? withoutJoinValues(withoutJoinDetails(ev.summary), [ev.meetingId, ev.online]).trim() : "";
  // (its outside pages: all of them while it is to come; once it is over none for the committee's own workshops, the
  // information pages of an event the committee does not organize — pageLinks)
  const links = pageLinks(ev, kind);
  const factList = facts(ev, kind, site, lang, { outside, recurrence: hub ? hub.series.recurrenceDay || hub.series.recurrence : "",
    contact: hub ? hub.series.contact : "", partOf: series, rule: hub ? hub.series.rule : null });
  // (round 54) "About this event" beside a COMPLETE "Join online" row — one that shows the passcode (the event file's
  // `passcode:`) together with the link or the meeting ID: the event's text without the sentences that say how to join
  // (withoutJoinDetailsMd on its Markdown, line by line — lists, links and line breaks stay; withoutJoinDetails on its
  // plain summary). Details is the one complete block: until then the text said the meeting ID a second time, and the
  // passcode was only there. A sentence with no ID, code or link stays ("…or join on Zoom, which opens at 12:45 PM for
  // fellowship."). null on every other page — no passcode, or the event is over (no such row: `summary`, above) —: the
  // template prints the text exactly as it is written
  const joinRow = factList.find((f) => f.k === "join");
  const about = joinRow && joinRow.passcode && (joinRow.href || joinRow.id)
    ? { body: withoutJoinDetailsMd(ev.body), summary: withoutJoinDetails(ev.summary) } : null;
  // (what the page links already: never again among its useful links)
  const shown = [...links.map((l) => l.href), ...factList.filter((f) => f.href && f.ext).map((f) => f.href)].map((u) => u.replace(/\/$/, ""));
  // (round 54's review — a privacy ruling) Its flyer large enough to read only while the event is to come. Once it is
  // over it is SMALL again (`small`: the card's own 320px picture in a tile about 7.5rem wide, as before round 54 — not
  // readable in place, one tap opens the viewer): several flyers print a Zoom meeting ID with its passcode, or a
  // member's first name and personal phone number, which the page's own words never give — and never show once the
  // day is over.
  // (round 54's second review) …the 320px picture on EVERY page that is over: a Drive flyer's own record gives its
  // picture 600px wide (the Committee Crash, the La Viña workshop's dates) — a tile of 120px that a pinch reads in
  // place. driveImageWidth: Google's picture at the width asked for (an address without a width — another site's
  // picture — as it is).
  const flyer = ev.flyer && ev.flyer.view ? { view: ev.flyer.view, preview: ev.flyer.preview, small: !!ev.past,
    thumb: !ev.flyer.thumb ? "" : driveImageWidth(ev.flyer.thumb, ev.past ? 320 : 1000) } : null;
  // (a real street address: the hero's Directions — a city alone keeps its Details' map link only)
  const mapRow = factList.find((f) => f.map);
  const street = mapRow && !cityAlone(placeWords(ev), ev.item?.extra);
  // (the magazines of its month: only when at least one issue of that month is OUT — a tile that is not "Coming
  // soon": issueOut —, never a block of "Coming soon" tiles alone; never once it is over. A rule on the data, whatever
  // the event's kind and however far ahead its day)
  const mo = ev.past ? null : monthOf(cl, ev.monthKey);
  // (round 54's review) The way on from a page that is over, in this order: a date of a series that goes on — the
  // series' NEXT date, named by its day ("The next one: Saturday, January 9, 2027": every date shares the series'
  // title), to that date's page — until then such a page sent people to the whole list, its own next date two cards
  // below —; another event of its kind to come, by its title; a workshop with none of its kind to come: "No other
  // workshop of this kind is on the calendar yet." (`lone`), then what is coming up; anything else: what is coming up.
  const nextDay = hub && ev.past ? line(hub.next.multiDay ? dateRange(hub.next, lang) : hub.next.dateLabel) : "";
  const nextOne = nextDay ? { href: hub.datePages[0] ? hub.datePages[0].path : hub.path, title: lang === "es" ? lowerFirst(nextDay) : nextDay }
    : nextSame ? { href: nextSame.path, title: line(nextSame.ev.title) } : null;
  // ("Useful links": every page of a kind carries the kind's rows — a date of a series far ahead too: the Grapevine
  // Meeting's presentation, the booth's Bingo cards. (round 54's review) The Bingo row ALONE is no card — an Area
  // assembly's and an ACM's page had a "Useful links" card for it, right under a one-line description: its link is
  // then one quiet line at the page's foot (`bingo`: the same address, the builder filled in for this event), and
  // `useful` is empty. A page with other rows keeps the Bingo cards as a row.)
  const rows = useful(cl, shown);
  const loneBingo = rows.length === 1 && rows[0].bingo;
  return {
    mode: "event",
    hero: heroLine(ev, lang, site, kind),
    // (round 50) the hero line's day for machines (<time datetime>), and the language its Details say — its Event's
    // inLanguage (event-page.njk: cmEventPageLd)
    heroIso: isoOf(ev),
    held: languageOf(ev, kind, site),
    // (round 54: no eyebrow for an event the rules cannot place, nor for a listing of a magazine's calendar — "EVENT"
    // over a title said nothing; the same two kinds have no "What" in their Details: the kind is named one way on a page)
    eyebrow: generic ? "" : kind.label,
    directions: street ? mapRow.map : "",
    // (round 50) its day and time in its own page's words (the share text; its Details' "When")
    when: ev.multiDay ? multiDayWhen(ev, lang, site, kind) : pageWhen(ev, site, lang, kind),
    summary,
    about,
    lede: lede(ev, kind, site, lang, { outside, goesOn: !!hub }),
    facts: factList,
    banners: {
      past: ev.past ? { ...tookPlace(ev, lang), next: nextOne, lone: !nextOne && kind.family === "workshop", all: lurl("/events/", lang) } : null,
      tentative: ev.tentative && !ev.past ? openParts(ev) : "",
    },
    crumbs: crumbs(lang, series),
    links,
    flyer,
    useful: loneBingo ? [] : rows,
    bingo: loneBingo ? rows[0].href : "",
    chips: hub ? dateChips(hub, ev, lang) : [],
    seriesHref: series ? series.href : "",
    more,
    similar: similar(cl, kind.flyers ? like.past : [], [...shownMore, ...like.past], like.pattern),
    meeting,
    month: mo && (issueOut(mo.gv) || issueOut(mo.lv)) ? mo : null,
    // (the Grapevine Meeting, every date of it still to come — whatever its month, however far ahead: Grapevine's
    // issue, "we listen to a story from it" — its month's when that one is out (`month`), else the newest one)
    latest: kind.kind === "online-meeting" && !ev.past ? "gv" : "",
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
    yearOf(d.startYmd).dates.push({ anchor: d.anchor, label: chipDay(d, h.lang, { wd: true }), iso: isoOf(d),
      tail: chipTail(d, h.lang, line(h.series.title), false), href: pages[i] ? pages[i].path : "", moved: !!d.seriesOf });
  });
  const cancelled = c.notices.filter((p) => p.lang === h.lang && String(p.ev.seriesOf || (p.ev.recurring ? p.ev.series : "")) === h.key);
  // (round 54) the months the rule skips are said through the lists' last month (config/site.yml events_until: until
  // then through the series' last date — 2028 stopped at October with no word on November and December), and never
  // for a day before the series' next date (a year's heading over "Not held on Dec 24" alone, a day already near)
  const horizon = c.site.events_until instanceof Date ? c.site.events_until.toISOString().slice(0, 10) : String(c.site.events_until || "").slice(0, 10);
  const last = dates[dates.length - 1].startYmd;
  const notes = seriesNotes({ dates, rule: h.series.rule, skip: h.series.rule?.skip || [], lang: h.lang,
    from: String(c.plan.now).slice(0, 10), until: /^\d{4}-\d{2}-\d{2}$/.test(horizon) && horizon > last ? horizon : last, cancelled })
    .filter((n) => n.type !== "skipped" || n.ymd >= dates[0].startYmd);
  // (a moved date's note links its own page here — on /events/ it links its entry on the series' card)
  const pageOf = new Map(dates.map((d, i) => [d.anchor, pages[i] ? pages[i].path : ""]));
  for (const n of notes) {
    if (n.type === "moved") n.href = pageOf.get(n.anchor) || "";
    yearOf(n.ymd).notes.push(n);
  }
  return { years: [...byYear.values()].sort((a, b) => a.year.localeCompare(b.year)) };
}

// (round 54) A series' page, of one family with its dates' pages: the same Details (with how to join), the same
// "About" card with its outside page named for what it is, its flyer large, ONE dates section (its next date as a
// card, then every date by year and its past ones as chips: `nextDate`, `every`, `pastDates`), its kind's useful
// links as rows, "More events", a workshop series' "Similar events", and the magazines of its next date's month only
// when an issue of it is out (the Grapevine Meeting: Grapevine's issue always — `latest`). Until then: its
// next six dates as cards AND as the first six chips, how to join in a card and in Details, "Get ready" with a Bingo
// card on every series, "Flyers of similar events" (La Viña's workshop's own past flyer).
function hubModel(c, h) {
  const lang = h.lang, next = h.next, kind = h.kind, site = c.site;
  const cl = { ...c, lang, ev: next, kind, hub: true };
  const s = h.series;
  const own = { site, lang };
  // (round 50: a moved next date shows no flyer of its own — the series' page still shows the series' flyer)
  const flyer = next.flyer || (next.ruleFlyers || [])[0] || null;
  const links = outsideLinks(next);
  const factList = facts(next, kind, site, lang, { series: s, contact: s.contact, noMap: false });
  const shown = [...links.map((l) => l.href), ...factList.filter((f) => f.href && f.ext).map((f) => f.href)].map((u) => u.replace(/\/$/, ""));
  const mapRow = factList.find((f) => f.map);
  const mo = monthOf(cl, next.monthKey);
  const nextPage = h.datePages[0] ? h.datePages[0].path : "";
  const coming = relatedEvents(c.plan, h, { n: 3, site });
  const like = workshopsLike(c, h, kind, kind.flyers ? relatedEvents(c.plan, h, { sameKind: true, past: true, n: SIMILAR_SHOWN, site }) : []);
  // (the Bingo row alone is no card: one line at the page's foot — as an event's page, eventModel)
  const rows = useful(cl, shown);
  const loneBingo = rows.length === 1 && rows[0].bingo;
  return {
    mode: "series",
    hero: line(s.recurrence),
    heroIso: "",
    held: languageOf(next, kind, site),
    when: line(s.recurrence),
    lede: lede(next, kind, site, lang, { series: s }),
    facts: factList,
    banners: { past: null, tentative: "" },
    crumbs: crumbs(lang, null),
    directions: mapRow && !cityAlone(placeWords(next), next.item?.extra) ? mapRow.map : "",
    links,
    flyer: flyer && flyer.view ? { view: flyer.view, preview: flyer.preview, thumb: flyer.thumb ? driveImageWidth(flyer.thumb, 1000) : "" } : null,
    // (its next date, highlighted: a card to that date's own page — what every date shares left out)
    nextDate: nextPage ? { ...mini(next, nextPage, { ...own, kind }, sameOf(h)), tag: "date" } : null,
    every: everyDate(c, h),
    // (written as the dates above it, with its year: "mié, 18 nov de 2026" under "jue, 28 ene" — chipDay)
    pastDates: h.pastDates.map((d, i) => ({ anchor: d.anchor, label: chipDay(d, lang, { wd: true, year: true }), iso: isoOf(d),
      tail: chipTail(d, lang, line(s.title), true), href: h.pastPages[i] ? h.pastPages[i].path : "" }))
      .filter((d) => d.href),
    useful: loneBingo ? [] : rows,
    bingo: loneBingo ? rows[0].href : "",
    more: coming.map((x) => card(x, own)),
    similar: similar(cl, like.past, [...coming, ...like.past], like.pattern),
    meeting: nextMeeting(c, lang),
    month: mo && (issueOut(mo.gv) || issueOut(mo.lv)) ? mo : null,
    latest: kind.kind === "online-meeting" ? "gv" : "",
  };
}

// a series' words for its page (no dates of it: the model lists those, as small cards)
function leanSeries(s) {
  return { key: s.key, title: line(s.title), summary: String(s.summary ?? "").trim(), recurrence: line(s.recurrence),
    recurrenceDay: line(s.recurrenceDay), time: line(s.time), contact: line(s.contact),
    join: { platform: line(s.join?.platform), url: s.join?.url || "", id: s.join?.id || "", idKey: s.join?.idKey || "" } };
}

/**
 * (round 54) The committee meeting's dates page (src/pages/events-committee.njk — a template of its own: the meeting
 * is not a recurring_events series), beyond committee.js committeeDatesPage → {
 *   full   the anchors of the dates that get a FULL card: one with a guest speaker, or with a flyer of its own (a flyer
 *          no other date shows — the meeting's general flyer is every other date's). The rest are compact rows: until
 *          then 24 full cards, the twelve of 2028 alike but for their day;
 *   flyer  the next date's flyer, large ({ view, preview, thumb: 1000px wide }) | null;
 *   useful (round 54's review) its "Useful links", as every other kind that has a presentation: the ONE row of the
 *          meeting's own (EVENT_KINDS committee-meeting: deck — its title its card on /orientation/, its action
 *          "Start the presentation"), [] while the site has no such presentation;
 *   more   "More events": the next three events of the lists (mini — never a committee meeting) }.
 */
export function committeePageModel(full, lang = "en") {
  const f = full || {}, db = f.db || {}, site = f.site || {};
  const none = { full: [], flyer: null, useful: [], more: [] };
  if (!Array.isArray(db.events?.items)) return none;
  const page = committeeDatesPage(db.events.items, site, lang);
  const next = page.next;
  if (!next) return none;
  const shown = new Map();
  for (const ev of page.dates) if (ev.flyer && ev.flyer.view) shown.set(ev.flyer.view, (shown.get(ev.flyer.view) || 0) + 1);
  const plan = eventPagePlan(db.events.items, site, f.languages, { cancelled: db.events.cancelled });
  const fl = next.flyer && next.flyer.view ? next.flyer : null;
  const deck = deckRow({ decks: Array.isArray(f.presentations?.decks) ? f.presentations.decks : [] }, eventKind(next, site), lang);
  return {
    full: page.dates.filter((ev) => ev.speaker || (ev.flyer && ev.flyer.view && shown.get(ev.flyer.view) === 1)).map((ev) => ev.anchor),
    flyer: fl ? { view: fl.view, preview: fl.preview, thumb: fl.thumb ? driveImageWidth(fl.thumb, 1000) : "" } : null,
    useful: deck ? [deck] : [],
    more: relatedEvents(plan, { lang, ev: next, kind: { kind: "committee-meeting" } }, { n: 3, site })
      .map((x) => ({ ...mini(x.ev, x.path, { site, lang, kind: x.kind }), tag: "", thumb: "" })),
  };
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
