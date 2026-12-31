// RSS 2.0 feeds of everything new (db.whatsnew): /feed.xml (English) and
// /es/feed.xml (Spanish). Titles/summaries are in the feed's language
// (machine-translated where needed, and marked as such). Podcast episodes
// carry their audio as an <enclosure>, so podcast apps can use the feed too.
// The channel's <copyright> is the site footer's credit line (footer.reprints); its <image> is the site's grape
// icon, 96 x 96 (favicon-96.png: RSS 2.0 allows 144 px wide at most, and a reader shows it as the feed's icon).
// An event's item links to the event's own page (since round 37; a date of a monthly series to its series' page:
// community.js hrefOf with the build's plan of the events' pages — eleventy/filters/event-links.js).
// A feed is a copy made for machines (feed readers, aggregators, AI tools): since round 37's fixer an item's summary
// never says how to join a meeting — its sentences with a meeting ID, code, passcode or a meeting app's link are left
// out (committee.js withoutJoinDetails, as for the search's snippets); the item's page gives them to people.
// Since round 50 an event's item says WHEN and WHERE, as What's New's entry does (whats-new.njk: "Event: Wed, Jan 13,
// 2027 · 3:00 PM CST · Online" — the same community.js eventWhen / eventWhere, so the feed and the page agree): its
// title ends with its day(s) ("Grapevine Area Chairs Service Meeting — Wed, Jan 13, 2027": the four dates of one
// meeting were four items with one title and one description, only their links apart) and its description starts
// with that line (an outside calendar's event had no other words: "Events"). Its place is readable; how to join
// never is (its place goes through withoutJoinDetails: since the round-50 review the place alone, never its day).
// Since round 51 the Area's e-mails are What's New entries too (build_data.email_news): an item each — its subject,
// its link to the e-mail on Mailchimp, NETA 65 · "Area e-mail" / "Correo del Área" (kind.email: its <category>, as
// the magazine covers' have theirs), and on the Spanish feed "Correo en inglés" and <dc:language>en</dc:language>:
// the subject is the Area's own English words, never translated (community.js prep _titleLang). Since round 64 the
// committee's own e-mails, sent to its Google Group, the same way: "Committee e-mail" / "Correo del comité"
// (kind.email_committee: community.js kindKey), the link to the group's page.
import { prepareWhatsNew, hrefOf, escapeXml as x, itemIssueName, eventWhen, eventWhere } from "../../eleventy/filters/community.js";
import { eventLinkPlan } from "../../eleventy/filters/event-links.js";
import { meetingTitleParts } from "../../eleventy/filters/media.js";
import { tidyBrackets, withoutJoinDetails } from "../../eleventy/filters/committee.js";

const MAX_ITEMS = 100;
const LANG_TAG = { en: "en-us", es: "es-us" };
const AUDIO_TYPES = { mp3: "audio/mpeg", m4a: "audio/mp4", aac: "audio/aac", ogg: "audio/ogg", opus: "audio/ogg", wav: "audio/wav" };

export const data = {
  pagination: { data: "languages", size: 1, alias: "lang" },
  permalink: (data) => (data.lang === "en" ? "/feed.xml" : `/${data.lang}/feed.xml`),
  eleventyExcludeFromCollections: true,
  layout: false,
};

function abs(site, url) {
  if (!url) return "";
  if (/^https?:/.test(url)) return url;
  return String(site.url || "").replace(/\/$/, "") + (url.startsWith("/") ? url : "/" + url);
}
function rfc822(v) {
  const d = v ? new Date(/^\d{4}-\d{2}-\d{2}$/.test(v) ? v + "T12:00:00Z" : v) : null;
  return d && !isNaN(d) ? d.toUTCString() : "";
}
function pick(item, field, lang) {
  const i = item?.i18n?.[field];
  if (i && (i[lang] || i[lang] === "")) return i[lang] || i[item.lang] || item[field] || "";
  return item?.[field] ?? "";
}
const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

export function render(data) {
  const { site, db, lang } = data;
  const t = (key, vars) => this.t(key, lang, vars);
  const home = abs(site, lang === "en" ? "/" : `/${lang}/`);
  const self = abs(site, lang === "en" ? "/feed.xml" : `/${lang}/feed.xml`);
  const items = prepareWhatsNew(db?.whatsnew?.items || []).slice(0, MAX_ITEMS);
  const links = eventLinkPlan(db, site, data.languages);
  const newest = items.find((i) => i._when)?._when || site.built;
  // the build's moment (an event's day carries its year when it is another year's or far ahead: eventWhen)
  const now = Date.parse(site.built || "") || Date.now();
  const tl = (key, l, vars) => this.t(key, l, vars);

  const out = [];
  out.push('<?xml version="1.0" encoding="UTF-8"?>');
  out.push('<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">');
  out.push("<channel>");
  out.push(`<title>${x(t("feeds.rss_title"))}</title>`);
  out.push(`<link>${x(home)}</link>`);
  out.push(`<atom:link href="${x(self)}" rel="self" type="application/rss+xml"/>`);
  out.push(`<atom:link href="${x(abs(site, lang === "en" ? "/es/feed.xml" : "/feed.xml"))}" rel="alternate" type="application/rss+xml" hreflang="${lang === "en" ? "es" : "en"}"/>`);
  out.push(`<description>${x(t("site.description"))}</description>`);
  out.push(`<language>${LANG_TAG[lang] || lang}</language>`);
  // the publishers' credits of the site footer (footer.reprints): the items carry their teasers and pictures
  out.push(`<copyright>${x(t("footer.reprints"))}</copyright>`);
  out.push(`<lastBuildDate>${rfc822(site.built)}</lastBuildDate>`);
  out.push(`<pubDate>${rfc822(newest)}</pubDate>`);
  out.push("<ttl>720</ttl>");
  out.push("<generator>Eleventy — NETA 65 Grapevine / La Viña</generator>");
  if (site.contact_email) out.push(`<managingEditor>${x(site.contact_email)} (${x(t("site.tagline"))})</managingEditor>`);
  out.push("<image>");
  out.push(`<url>${x(abs(site, "/assets/img/favicon-96.png"))}</url>`);
  out.push(`<title>${x(t("feeds.rss_title"))}</title>`);
  out.push(`<link>${x(home)}</link>`);
  out.push("<width>96</width>");
  out.push("<height>96</height>");
  out.push("</image>");

  for (const it of items) {
    // A weekly open meeting's episode that its feed calls only by its show's name (La Viña's): its meeting and date,
    // "La Viña Open Meeting, November 5, 2026" (media.js meetingTitleParts) — every episode of it has its own title.
    // An event's title as /events/ shows it (committee.js tidyBrackets: no spaces a calendar left inside its brackets).
    const mt = meetingTitleParts(it);
    const raw = String(pick(it, "title", lang) || it.title || "");
    // (an event: its day(s) after its title — never its time, which the description gives)
    const day = it.kind === "event" ? eventWhen(it, lang, now, { time: false }) : "";
    const name = (mt ? `${t(mt.label)}, ${this.fmtDate(mt.date, lang, "medium")}`
      : it.kind === "event" ? tidyBrackets(raw, lang) : raw).replace(/\s+/g, " ").trim();
    if (!name) continue;
    const title = day ? `${name} — ${day}` : name;
    const link = abs(site, hrefOf(it, lang, links)) || home;
    const summary = withoutJoinDetails(String(pick(it, "summary", lang) || "")).trim();
    // (the magazine covers added on a day — build_data.cover_news — are the magazines' work, not a committee upload;
    // an e-mail is one, the Area's or the committee's own, not a bulletin post)
    const groupLabel = it.extra?.covers ? t("community.wn.covers_kind")
      : it.kind === "email" ? t(it._kindKey) : t(`community.group.${it._group}`);
    const source = sourceName(it);
    // a title in another language than the feed's that nobody translates (an e-mail's English subject)
    const ownLang = it._titleLang && it._titleLang !== lang ? it._titleLang : "";

    // Description: HTML (escaped) — summary, a context line, auto-translation note.
    const bits = [];
    // an event: "Event: Wed, Jan 13, 2027 · 3:00 PM CST · Online" (What's New's line), before its summary — its place
    // without how to join (a place typed as "Zoom ID 858 8611 9524" or a Zoom link goes; since the round-50 review its
    // day stays then: the whole line through withoutJoinDetails lost the day with it)
    if (it.kind === "event") {
      const when = eventWhen(it, lang, now);
      const place = withoutJoinDetails(eventWhere(it, lang, tl)).replace(/\s+/g, " ").trim();
      if (when) bits.push(`<p>${esc(t("community.wn.event_on", { date: when }) + (place ? ` · ${place}` : ""))}</p>`);
    }
    if (summary) bits.push(`<p>${esc(summary)}</p>`);
    const ctx = [source, groupLabel];
    if (it.kind === "article" && it.extra?.issue_label) ctx.push(itemIssueName(it, lang)); // La Viña's: "September–October 2026"
    if (it.kind === "article" && it.extra?.free === false) ctx.push(t("community.wn.subscriber"));
    if (it.kind === "episode" && it.extra?.show_name) ctx.push(it.extra.show_name);
    if (it.kind === "email" && ownLang) ctx.push(t(`community.wn.mail_${ownLang}`));      // "Correo en inglés"
    bits.push(`<p><em>${esc(ctx.filter(Boolean).join(" · "))}</em></p>`);
    if (Array.isArray(it.machine) && it.machine.includes(lang)) bits.push(`<p><small>${esc(t("common.auto_translated"))}</small></p>`);
    // Site-relative images (cached Instagram / PDF / article thumbnails) become absolute.
    const img = it.image || it.extra?.thumb || "";
    if (img && (/^https?:/.test(img) || img.startsWith("/"))) bits.push(`<p><img src="${esc(abs(site, img))}" alt="" width="480"/></p>`);

    out.push("<item>");
    out.push(`<title>${x(title)}</title>`);
    out.push(`<link>${x(link)}</link>`);
    out.push(`<guid isPermaLink="false">${x(it.id || link)}</guid>`);
    const pub = rfc822(it._when);
    if (pub) out.push(`<pubDate>${pub}</pubDate>`);
    out.push(`<description>${x(bits.join(""))}</description>`);
    out.push(`<category>${x(groupLabel)}</category>`);
    if (source && source !== groupLabel) out.push(`<category>${x(source)}</category>`);
    if (it.extra?.author && it.extra.author !== "Anonymous") out.push(`<dc:creator>${x(it.extra.author)}</dc:creator>`);
    if (ownLang) out.push(`<dc:language>${x(ownLang)}</dc:language>`);
    const audio = it.kind === "episode" ? it.extra?.audio_url : null;
    if (audio && /^https?:/.test(audio)) {
      const ext = (audio.split("?")[0].match(/\.([a-z0-9]+)$/i) || [])[1]?.toLowerCase();
      // RSS 2.0 requires a length; the podcast feed gives it (audio_bytes). 0 is the accepted "unknown".
      const type = /^audio\//.test(it.extra?.audio_type || "") ? it.extra.audio_type : AUDIO_TYPES[ext] || "audio/mpeg";
      out.push(`<enclosure url="${x(audio)}" length="${Number(it.extra?.audio_bytes) || 0}" type="${x(type)}"/>`);
    }
    out.push("</item>");
  }
  out.push("</channel>");
  out.push("</rss>");
  return out.join("\n") + "\n";
}

function sourceName(it) {
  const host = it.extra?.host || "";
  if (it.source === "lavina" || it.category === "lv" || host.includes("lavina")) return "La Viña";
  if (it.source === "grapevine" || it.source === "crawl") return "AA Grapevine";
  if (it.source === "podcast") return it.extra?.show_name || "Podcast";
  if (it.source === "youtube") return "YouTube";
  if (it.source === "instagram") return "Instagram";
  if (it.source === "drive" || it.source === "committee" || it.source === "neta65") return "NETA 65";   // (committee: its own e-mails too; neta65: the Area's)
  return "";
}
