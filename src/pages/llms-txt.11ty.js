// /llms.txt (English) and /es/llms.txt (Spanish) — since round 35: a short plain-text guide to the site for AI tools,
// in the llms.txt layout (llmstxt.org): "# <the site's name>", a "> " summary of who runs the site (and, since round
// 51, its e-mail group), the committee's monthly meetings as rules, then "## " lists of the main pages
// (src/_data/nav.js), each with that page's own meta description, then (since round 37) "## Upcoming events" — the
// monthly series' pages and the one-off events still to come —, and last the other language's file.
//
// Honest about what it is worth: Google says Google Search does not use llms.txt — it "will neither harm nor help"
// (Search Central, June 2026) — and no major AI platform (OpenAI, Anthropic, Perplexity, Google, Meta) has said it
// reads one; coding and agent tools do. It is made at every build from the same settings and strings as the pages,
// so it never goes stale, and it costs nothing: kept out of the collections, so out of the sitemap, IndexNow, the
// search index and the offline worker's list; never an [seo] problem (eleventy/seo-check.js reads .html pages only).
// GitHub Pages sends a .txt file as text/plain, UTF-8 here.
//
// Since round 50, after them, AA Grapevine's and La Viña's weekly open meetings (data/site/weekly_open.json, as
// /meetings/#weekly-open shows them: committee.js weeklyOpenAll): their name, day, time in Central (the host's own
// time beside it), language and platform — the site's most frequent meetings, and the answer to "is there an online
// AA meeting in Spanish?". Never their Zoom ID, passcode or link.
// The site's rules hold here as in the structured data (base.njk): no person's name (never a guest speaker), and how
// to join an online meeting — its link, its meeting ID or code, a passcode — stays on the pages for people, never in
// this machine-readable copy: the meetings are rules and times only ("online"), and the Meetings page is linked like
// every other page. Plain facts, attraction rather than promotion. Every link is absolute, on the site's address
// (site.url): only pages that are built (a page missing from this build is left out); outside addresses only in the
// summary (the Area's, the magazines' own sites — config/site.yml). tests/test_r35_head.py checks all of it.
// The events (since round 37; tests/test_r37_links.py): read from the build's plan of the events' pages
// (eleventy/event-pages.js eventPagePlan — the same answer the page templates paginate over, and their heads: a
// paginated page's own title and description, never its pagination's first page's, which the collections give for
// every one of its addresses), each line "- [<the page's title>](<its address>): <its meta description>": the series'
// pages first — the committee meeting's dates page (since round 38b: committee.js committeeDatesPage,
// /events/series/committee-meeting/; its card comes first on /events/' "Every month" too), then config/site.yml's
// series in its order —, then the one-off events still to come (short on purpose: never a series' date — its series'
// page has them all —, an event from the magazines' own calendars — theirs to announce —, one that is over or
// cancelled: a cancelled one's notice is no event to come), soonest first; at most UPCOMING_MAX of them, and none once the file would pass
// UPCOMING_BYTES (24 KB since round 50). Only pages this build writes (in its collections — a page
// left out of the build is left out here). The heads never give a meeting's link, ID or code (committee.js
// withoutJoinValues, plainLine), and each line is checked once more against its event's own (withoutJoinValues).
// Since round 50 a line's text is its page's description UNCUT (fullText): the meta description stops at 160
// characters, mid-sentence ("…on Zoom. 4–5…" — the GV Area Chairs' four time zones lost "Eastern", and the way to ask
// for the Zoom link; an ACM lost "the venue will be announced"), so a description its head had to cut is made again
// from its words before the cut (its day, time and place) and the whole summary, without the sentences that say how
// to join (summaryText: in plainLine's order, so the text made again starts with what the head kept), then cut at the
// end of a sentence (LINE_TEXT_MAX) — never inside one, and (since the round-50 review) never ending in a sentence that
// is only a link's words ("Agenda (a Word document).": the link is on the event's page, not here).
// (Not named "sitemap…": ONLY=sitemap test builds pick src/pages files by the start of their names.)
import { monthlyRule, TZ } from "../../eleventy.config.js";
import { recurrenceText, withoutJoinValues, withoutJoinDetails, committeeDatesPage, weeklyOpenAll } from "../../eleventy/filters/committee.js";
import { ymdOf } from "../../eleventy/central-time.js";
import { eventLinkPlan } from "../../eleventy/filters/event-links.js";

// "## Upcoming events": at most this many lines, and no line that would take the file past this size (UTF-8 bytes)
const UPCOMING_MAX = 20;
const UPCOMING_BYTES = 24 * 1024;
// (round 50) an event's line: its text cut at the end of the last sentence that fits this many characters (a first
// sentence longer than that stays whole — never cut inside a sentence)
const LINE_TEXT_MAX = 440;

export const data = {
  pagination: { data: "languages", size: 1, alias: "lang" },
  permalink: (data) => (data.lang === "en" ? "/llms.txt" : `/${data.lang}/llms.txt`),
  eleventyExcludeFromCollections: true,
  layout: false,
};

// The few words only this file says (the rest are the site's strings: src/_i18n).
const WORDS = {
  summary: {
    en: "The website of the {committee} of Alcoholics Anonymous (AA), a service committee of {area} ({area_link}). It shares the stories, podcasts and videos of AA Grapevine and La Viña, AA's magazines — \"our meeting in print\" — and service tools for AA groups, districts and their Grapevine and La Viña representatives (GVRs and RLVs), in English and Spanish. It is not the official site of AA Grapevine, Inc. or of Alcoholics Anonymous World Services, Inc. (A.A.W.S.): the magazines' own sites are {gv_link} and {lv_link}.",
    es: "El sitio web del {committee} de Alcohólicos Anónimos (AA), un comité de servicio del {area} ({area_link}). Comparte las historias, los podcasts y los videos de La Viña y AA Grapevine, las revistas de AA — «nuestra reunión impresa» — y recursos de servicio para los grupos y distritos de AA y sus representantes de La Viña y de Grapevine (RLV y GVR), en español y en inglés. No es el sitio oficial de AA Grapevine, Inc. ni de Alcoholics Anonymous World Services, Inc. (A.A.W.S.): los sitios propios de las revistas son {lv_link} y {gv_link}.",
  },
  meetings: {
    en: "The committee's monthly meetings are online and open to all AA members; how to join is on the Meetings page (below):",
    es: "Las reuniones mensuales del comité son en línea y abiertas a todos los miembros de AA; cómo unirse está en la página de Reuniones (abajo):",
  },
  weekly: {
    en: "AA Grapevine and La Viña also each hold a weekly open AA meeting online, open to anyone; how to join is on the Meetings page too:",
    es: "La Viña y AA Grapevine también tienen sus propias reuniones abiertas semanales de AA, en línea y abiertas a todos; cómo unirse también está en la página de Reuniones:",
  },
  in_lang: {
    en: { en: "in English", es: "in Spanish" },
    es: { en: "en inglés", es: "en español" },
  },
  contact: { en: "Contact: {email}.", es: "Contacto: {email}." },
  // (round 51) the committee's own e-mail group (config/site.yml links.google_group): where its announcements go
  group: {
    en: "Its announcements by e-mail: the committee's group on Google Groups, {link}.",
    es: "Sus anuncios por correo: el grupo del comité en Google Groups, {link}.",
  },
  online: { en: "online", es: "en línea" },
  from: { en: "first meeting {date}", es: "primera reunión el {date}" },
  main: { en: "Main pages", es: "Páginas principales" },
  upcoming: { en: "Upcoming events", es: "Próximos eventos" },
  optional: { en: "Optional", es: "Opcional" },
  sitemap: { en: "Sitemap", es: "Mapa del sitio" },
  sitemap_desc: {
    en: "every page of the site, in English and Spanish, with the date each one last changed.",
    es: "todas las páginas del sitio, en español y en inglés, con la fecha en que cambió cada una.",
  },
  other: { en: "En español", es: "In English" },
  other_desc: {
    en: "this guide for the site's pages in Spanish (/es/).",
    es: "esta guía para las páginas del sitio en inglés.",
  },
};
const word = (k, lang, vars = {}) => {
  const w = WORDS[k][lang] ?? WORDS[k].en;
  return typeof w === "string" ? w.replace(/\{(\w+)\}/g, (m, v) => (v in vars ? vars[v] : m)) : w;
};

// Where an online meeting is held, by its link's host — the platform's name only, never the link itself.
const PLATFORMS = [[/(^|\.)meet\.google\.com$/i, "Google Meet"], [/(^|\.)zoom\.us$/i, "Zoom"], [/(^|\.)teams\.microsoft\.com$/i, "Microsoft Teams"]];
function platformOf(url) {
  try {
    const host = new URL(String(url)).hostname;
    return (PLATFORMS.find(([re]) => re.test(host)) || [null, ""])[1];
  } catch {
    return "";
  }
}

// One line of text: no markup, no line breaks, no Markdown that would start a link.
const oneLine = (s) => String(s ?? "").replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").replace(/[[\]]/g, "").trim();

export function render(data) {
  const { site, lang, nav, collections } = data;
  const t = (key, vars) => this.t(key, lang, vars);
  const abs = (u) => this.siteUrl(u, site);
  const local = (u) => this.lurl(u, lang);
  // the built pages by address, each language's: their data says their description, as base.njk prints it. (A page
  // made for both languages is in the collections once, as its first — English — page: its pagination.hrefs name
  // both addresses, and its descKey is the same in both; the sitemap reads them the same way.)
  const built = new Map();
  for (const p of collections?.all || []) {
    for (const u of p.data?.pagination?.hrefs || [p.url]) if (u && !built.has(u)) built.set(u, p);
  }
  const descOf = (p) => {
    const d = p.data || {};
    if (d.descKey) return oneLine(t(d.descKey, { platform: site.meeting?.platform || "Zoom" }));
    return oneLine(d.description || t("site.description"));
  };
  const item = (label, url) => {
    const p = built.get(url);
    if (!p || p.data?.sitemap === false) return null;
    return `- [${oneLine(label)}](${abs(url)}): ${descOf(p)}`;
  };
  const md = (label, href) => `[${label}](${href})`;
  const out = [];

  // the site's name (base.njk's WebSite name) and who runs it
  out.push(`# ${site.title} — NETA 65`, "");
  const host = (u) => String(u || "").replace(/^https?:\/\/(?:www\.)?/, "").replace(/\/+$/, "");
  out.push("> " + word("summary", lang, {
    committee: lang === "es" ? site.committee_es || site.committee : site.committee,
    area: lang === "es" ? site.area_es || site.area : site.area,
    area_link: site.area_website ? md(host(site.area_website), site.area_website) : "NETA 65",
    gv_link: md(host(site.links?.gv_home || "https://www.aagrapevine.org"), site.links?.gv_home || "https://www.aagrapevine.org"),
    lv_link: md(host(site.links?.lv_home || "https://www.aalavina.org"), site.links?.lv_home || "https://www.aalavina.org"),
  }) + (site.contact_email ? " " + word("contact", lang, { email: site.contact_email }) : "")
    + (site.links?.google_group ? " " + word("group", lang, { link: md(host(site.links.google_group), site.links.google_group) }) : ""), "");

  // the committee's own monthly meetings online, as rules (config/site.yml meeting: and the recurring_events that
  // are ours and online) — times and days only, read the way the pages read them (monthlyRule: "7:00 PM" or
  // "sábado" count; presentations.js and bingo.js do the same)
  const meetings = [];
  const ruleLine = (name, rule, platform, extra = "") => {
    let when = recurrenceText(rule, lang);
    if (!when) return;
    when = when.charAt(0).toLowerCase() + when.slice(1);          // after a colon: "every third Wednesday …"
    const where = word("online", lang) + (platform ? ` (${platform})` : "");
    meetings.push(`- ${oneLine(name)}: ${when}, ${where}${extra ? `, ${extra}` : ""}.`);
  };
  const m = site.meeting || {};
  if (Object.keys(m).length) ruleLine(t("nav.meeting"), monthlyRule(m), m.platform || platformOf(m.online_url));
  // a series still to start says its first date until that day comes — the build's day in Central time (site.built,
  // as the pages read it), never the UTC date, which turns at 6 or 7 PM the evening before
  const today = ymdOf(Date.parse(site.built || "") || Date.now(), TZ);
  for (const r of site.recurring_events || []) {
    if (!r || typeof r !== "object" || r.enabled === false || (r.host && r.host !== "neta") || !r.online_url || r.location) continue;
    const starts = /^\d{4}-\d{2}-\d{2}$/.test(String(r.starts || "")) ? String(r.starts) : "";
    const first = starts > today
      ? word("from", lang, { date: new Intl.DateTimeFormat(lang === "es" ? "es-US" : "en-US", { dateStyle: "long", timeZone: "UTC" }).format(new Date(`${starts}T12:00:00Z`)) })
      : "";
    const name = (lang === "es" && r.title_es) || r.title;
    if (name) ruleLine(name, monthlyRule(r, true), platformOf(r.online_url), first);
  }
  if (meetings.length) out.push(word("meetings", lang), "", ...meetings, "");

  // (round 50) the weekly open meetings of AA Grapevine and La Viña, as /meetings/#weekly-open gives them — the page
  // language's first —: "- Grapevine Weekly Open AA Meeting: Wednesdays at 11:00 AM Central (Noon Eastern), in
  // English, online (Zoom)." Its day and time in Central (the host's own time beside it in English; the Spanish one
  // already says "hora del Centro"), its language and its platform — never its ID, passcode or link.
  const weekly = [];
  for (const w of weeklyOpenAll(data.db?.weekly_open?.items || [], lang, new Date(Date.parse(site.built || "") || Date.now()))) {
    // ("La Viña Open Meeting (in Spanish)": the line says the language itself)
    const name = oneLine(w.title).replace(/\s*\((?:in (?:english|spanish)|en (?:ingl[eé]s|espa[nñ]ol))\)$/i, "");
    let when = oneLine(w.when);
    if (!name || !when) continue;
    if (lang === "es") when = when.charAt(0).toLowerCase() + when.slice(1);      // after a colon: "los jueves a las …"
    const host = lang === "en" && w.hostTime ? ` (${oneLine(w.hostTime)})` : "";
    const platform = platformOf(w.zoomUrl) || (w.zoomId ? "Zoom" : "");
    const language = word("in_lang", lang)[w.lang === "es" ? "es" : "en"];
    weekly.push(`- ${name}: ${when}${host}, ${language}, ${word("online", lang)}${platform ? ` (${platform})` : ""}.`);
  }
  if (weekly.length) out.push(word("weekly", lang), "", ...weekly, "");

  // the pages, as the menus group them: the top-level ones, then each menu, then the footer's
  const main = [item(t("nav.home"), local("/"))];
  const groups = [];
  for (const it of nav.primary || []) {
    if (it.url) main.push(item(t(it.key), local(it.url)));
    else if (it.children) groups.push([t(it.key), it.children.map((c) => item(t(c.key), local(c.url)))]);
  }
  groups.unshift([word("main", lang), main]);
  groups.push([t("nav.more"), (nav.footer || []).map((f) => item(t(f.key), local(f.url)))]);
  for (const [title, lines] of groups) {
    const kept = lines.filter(Boolean);
    if (kept.length) out.push(`## ${oneLine(title)}`, "", ...kept, "");
  }

  // last: the sitemap and the other language's guide
  const other = lang === "es" ? "en" : "es";
  const tail = [`## ${word("optional", lang)}`, ""];
  tail.push(`- [${word("sitemap", lang)}](${abs("/sitemap.xml")}): ${word("sitemap_desc", lang)}`);
  tail.push(`- [${word("other", lang)}](${abs(other === "en" ? "/llms.txt" : `/${other}/llms.txt`)}): ${word("other_desc", lang)}`);

  // before them, the events still to come (see the top of this file): line by line while the file stays under
  // UPCOMING_BYTES
  const events = upcomingLines(eventLinkPlan(data.db, site, data.languages), lang, built, abs,
    committeeDatesPage(data.db?.events?.items, site, lang), t);
  const size = (lines) => Buffer.byteLength(lines.join("\n") + "\n", "utf8");
  const kept = [];
  for (const line of events) {
    if (kept.length >= UPCOMING_MAX) break;
    if (size([...out, `## ${word("upcoming", lang)}`, "", ...kept, line, "", ...tail]) > UPCOMING_BYTES) break;
    kept.push(line);
  }
  if (kept.length) out.push(`## ${word("upcoming", lang)}`, "", ...kept, "");
  out.push(...tail);
  return out.join("\n") + "\n";
}

/** The "## Upcoming events" lines of a language, in order (see the top of this file): its series' pages — the
 *  committee meeting's dates page (`dates`: committeeDatesPage — not one of plan.hubs, which are config/site.yml's
 *  series; none while it has no date to come: no head) and plan.hubs —, then its pages of one-off events still to come
 *  (plan.pages: not over, no series' date, not from the magazines' own calendars — the plan has no ordinary page for a
 *  cancelled event) — each one this build writes (`built`: the collections' addresses) —, each "- [title](address): description" from its head
 *  (eventPageHead / seriesPageMeta / committeeDatesPage's), without a sentence that gives its meeting's own link, ID
 *  or code (withoutJoinValues: the event's — the committee meeting's next date's —, the series'). */
export function upcomingLines(plan, lang, built, abs, dates, t) {
  const committee = dates && dates.head && dates.next ? [{ path: dates.path, head: dates.head, next: dates.next, committee: true }] : [];
  const hubs = (plan.hubs || []).filter((h) => h.lang === lang);
  const pages = (plan.pages || []).filter((p) => p.lang === lang && p.ev && !p.ev.past && !p.ev.cancelled
    && !p.ev.recurring && !p.ev.seriesOf && !p.kind.outside);
  const lines = [];
  for (const p of [...committee, ...hubs, ...pages]) {
    if (!p.head || !built.has(p.path)) continue;
    const ev = p.ev || p.next || {};
    const join = (p.series && p.series.join) || {};
    const own = [ev.meetingId, ev.online, join.id, join.url];
    // (round 50) the words after its day, time and place, whole: the committee meeting's page says what it holds, a
    // series its next date and its summary, an event its summary (each without how to join — summaryText, fullText)
    const said = (s) => summaryText(s, own);
    const nextText = oneLine(p.head.nextText);
    const description = oneLine(p.head.description);
    // (round 50's acceptance) a series' line is made from its parts — its rule with its usual time and where
    // (seriesPageMeta's lead), then its next date and its summary —, never from its description: a moved next date's
    // description starts with that date and gives the rule's day only, and its cut left the line that date alone
    // ("Next: Wednesday, December 16, 2026 (instead of Thursday, December 24; time not announced).": no time, no Zoom,
    // no "in Spanish"). That date then goes first again, as its page's description has it (below).
    const lead = p.series && !p.committee ? oneLine(p.head.lead) : "";
    const moved = !!lead && !!nextText && description.startsWith(nextText);
    const after = p.committee ? [p.head.nextText, t("evlist.cm_dates_desc")]
      : p.series ? [moved ? "" : p.head.nextText, said(p.series.summary ?? ev.summary)] : [said(ev.summary)];
    // (round 50 review) the words of its own text's links: "[Agenda](https://docs.google.com/…) (a Word document)." is
    // "Agenda (a Word document)." in its summary — a sentence that promises a document this line does not link
    let desc = oneLine(withoutJoinValues(fullText(description, after.map(oneLine).filter(Boolean).join(" "),
      linkWords(ev.body), lead), own));
    // (a series: its next date always — "Next: Thursday, January 28, 2027." — even when its description had to be
    // cut before it; the rule alone lets a reader work out a date that does not happen: committee.js seriesNextText)
    if (nextText && desc && !desc.includes(nextText)) desc = `${nextText} ${desc}`;
    const title = oneLine(p.head.title);
    if (title && desc) lines.push(`- [${title}](${abs(p.path)}): ${desc}`);
  }
  return lines;
}

// A text's sentences, each with its end mark and the space after it trimmed. A sentence ends at ".", "!", "?" or "…"
// (a closing quote or bracket may follow) before a space and a capital letter, a digit or an opening mark — never
// after a single letter ("p. m.", "a. m.", "E.") or a short title ("Dr. Bob", "St.", "Sra."): those are not ends.
const NOT_AN_END = /(?:^|[\s(«“"'])(?:\p{L}|Dr|Mr|Mrs|Ms|Sr|Sra|Srta|St|Jr|No|Nº|Vol|pág|p|pp|etc)\.$/u;
function sentences(s) {
  const out = [];
  let from = 0;
  for (const hit of String(s).matchAll(/[.!?…]+["'”»)\]]*\s+(?=[\p{Lu}\p{N}¿¡“«"(])/gu)) {
    const end = hit.index + hit[0].trimEnd().length;
    if (NOT_AN_END.test(s.slice(Math.max(from, hit.index - 6), hit.index + 1))) continue;
    out.push(s.slice(from, end));
    from = hit.index + hit[0].length;
  }
  if (from < s.length) out.push(s.slice(from));
  return out.map((x) => x.trim()).filter(Boolean);
}

// A summary's few HTML entities as characters (plainLine does the same before it cuts).
const ENTITIES = { "&nbsp;": " ", "&quot;": "\"", "&#39;": "'", "&apos;": "'", "&lt;": "<", "&gt;": ">", "&amp;": "&" };
const plainEntities = (s) => String(s ?? "").replace(/&(?:nbsp|quot|#39|apos|lt|gt|amp);/g, (e) => ENTITIES[e]);

/** (round 50) A summary as its page's head says it — committee.js plainLine's words, uncut: without a sentence that
 *  gives the event's own ways in (withoutJoinValues: `own`, line by line, as the heads do before plainLine), its tags
 *  and entities, in ONE line, then without a sentence that says how to join (withoutJoinDetails on that one line:
 *  plainLine's sentences). In that order since the round-50 review: a sentence broken across a line of the summary
 *  ("…Meeting ID⏎858 8611 9524 is the one.") is one sentence to plainLine, so it goes whole here too — line by line,
 *  its second half stayed, and the text no longer matched what the head kept (fullText's fallback). → the text. */
export function summaryText(s, own = []) {
  const line = plainEntities(String(withoutJoinValues(s ?? "", own) ?? "").replace(/<[^>]*>/g, " ")).replace(/\s+/g, " ").trim();
  return withoutJoinDetails(line);
}

// (round 50 review) The words of a Markdown text's web links, "[Agenda](https://docs.google.com/…)" → "Agenda" (a
// link's words as the plain summary keeps them: committee.js textLinks' rule, its emphasis marks left out).
const MD_LINK = /(?<!!)\[([^\]\n]+)\]\(\s*<?https?:\/\/[^\s<>()]+>?(?:\s+(?:"[^"\n]*"|'[^'\n]*'))?\s*\)/g;
export function linkWords(md) {
  return [...String(md ?? "").matchAll(MD_LINK)]
    .map((m) => m[1].replace(/(\*\*|__|\*|_|~~|`)(?=\S)(.+?)(?<=\S)\1/g, "$2").replace(/\s+/g, " ").trim()).filter(Boolean);
}
// A sentence that is only a link's words, with at most a note in brackets or a few words after a comma about what it
// is: "Agenda (a Word document).", "Agenda (programa), en un documento de Word.", "Flyer."
const escRe = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
function onlyLinkWords(sentence, labels) {
  return labels.some((l) => new RegExp(`^${escRe(l)}(?:\\s*\\([^)]*\\))?(?:,\\s[^.!?]{0,40})?[.!]?$`, "u").test(sentence));
}

/** (round 50) A page's description uncut: `desc` as its head gives it (committee.js clipDescription: at most 160
 *  characters, cut at a whole sentence, else at a word with "…"), made again when it was cut — its words before " — "
 *  (the day, time and place; a series' rule) and `after`, the words its head cut (the whole summary: summaryText) —
 *  when that whole text does start with what the head kept and says more (since round 50's acceptance also a
 *  description cut after a whole sentence, with no "…": "…three weeks after the Spring Assembly." had lost "The host
 *  group and the venue will be announced."); else (a head this file cannot make again) a description cut at a word
 *  back to its last whole sentence. `given` (a series: seriesPageMeta's lead) gives the words before " — " itself: the
 *  text is then always made from it and `after`. Then at most LINE_TEXT_MAX characters, cut after a whole sentence
 *  (the first one stays whole, however long), and never ending in an unfinished one ("…") nor — a text made again
 *  (since the round-50 review) — in a sentence that is only one of its links' words (`labels`: linkWords; "Agenda (a
 *  Word document)." — the link is on its page). A description its head did not cut stays exactly that description.
 *  → the text. */
export function fullText(desc, after, labels = [], given = "") {
  let text = desc;
  let remade = false;
  const clipped = /…$/.test(desc);
  const cut = clipped ? desc.slice(0, -1).trimEnd() : desc;
  const facts = given || (desc.includes(" — ") ? desc.slice(0, desc.indexOf(" — ")) : "");
  const whole = facts && after ? `${facts} — ${after}` : "";
  if (whole && (given || (whole.startsWith(cut) && (clipped || whole.length > cut.length)))) {
    text = whole;
    remade = true;
  } else if (clipped) {
    // (its last whole sentence — or its day, time and place alone)
    const kept = sentences(cut).slice(0, -1).join(" ");
    text = kept && /[.!?]$/.test(kept) ? kept : facts || desc;
  }
  // its sentences after its day, time and place — never an unfinished one at its end (a summary the sync had already
  // cut: "… son bienvenidos. Agenda…") —, as many as LINE_TEXT_MAX characters hold (the first one whole)
  const at = text.indexOf(" — ");
  const lead = at >= 0 ? text.slice(0, at) : "";
  const parts = sentences(at >= 0 ? text.slice(at + 3) : text);
  while (parts.length && /…$/.test(parts[parts.length - 1])) parts.pop();
  if (!parts.length) return lead || text;
  const head = lead ? `${lead} — ` : "";
  const kept = [parts[0]];
  for (const part of parts.slice(1)) {
    if ((head + [...kept, part].join(" ")).length > LINE_TEXT_MAX) break;
    kept.push(part);
  }
  // (a text made again) nor a link's words at its end: "…are welcome. Agenda (a Word document)." → "…are welcome."
  while (remade && kept.length > 1 && onlyLinkWords(kept[kept.length - 1], labels)) kept.pop();
  return head + kept.join(" ");
}
