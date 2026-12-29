// Shop filters (owned by the Shop page, /shop/; also used by the home page's Book of the Month teaser).
// Auto-loaded by eleventy.config.js. They read db.shop (data/site/shop.json, docs/DATA_SCHEMA.md → "shop.json")
// and never invent a price, percent or date: everything shown comes from the synced store data, so the
// Shop page stays the ONE canonical home for these numbers (other pages only show a compact teaser).
//
//   shopBotm(shop, lang)      → Book of the Month views, page-language publication first
//   shopSubs(shop, lang)      → subscription comparison: publications → regions → plan types → terms
//   shopBulk(shop, lang)      → bulk-book discount rows (tiers with a discount) + note + source
//   shopSpecialty(shop, lang) → specialty items: one card per kind (cards · planner · calendar · holiday), the
//                               page language's store first, the other store's item of that kind as `also`
//   shopBooks(shop, lang)     → /shop/#books: the two stores' books listings (shop.json books), the page language's
//                               store first, with the Book of the Month's sale price on its book and the notes of an
//                               announced book price change
//   shopFromMonthly(shop)     → lowest monthly price in the U.S. stores (for "Subscriptions from $2.99/month"), or null
//   shopMoney(n, lang)        → "$11.99" (USD, the stores' currency)
//   shopOldForms(items, shop, lang) → the note beside order forms / catalogs that still show the earlier prices
//   shopPriceChanges(shop, lang) → the price changes AA Grapevine announced (shop.json price_changes): the
//                               notices' views, each with the window it shows in (shopWindow)
//   shopCost(shop, lang)      → "What it would cost" (#group-cost): the U.S. plans' prices, volume tiers and announced
//                               changes as numbers, with the labels in both languages (assets/js/shop.js does the sums)
//   shopOffers(site, lang, driveItems) → the offers the stores announced (config/site.yml store_offers: free
//                               shipping …) that are not over: /shop/#offers and the monthly toolkit's rows, each with
//                               its window (shopWindow)
// (and, for the other filter files: shopWindow, shopPriceChangeIn, shopPlanPrice, shopNextChange, botmPriceState,
//  dayLabel, shopOfferIn, offerDates; for src/_data/db.js: fillPriceChangeWhy)
//
// Announced price changes (config/site.yml price_changes → build_data → shop.json): from the day a change was
// announced the pages say what changes; from the day it takes effect an affected 1-year plan shows its new price
// while the store data still has the old one (plans[].change.stale), and a Book of the Month price read before
// that day — or after it, but still the old one (botm[].price_stale) — is not shown. A page shows BOTH states
// around such a day, each with its window (shopWindow → data-gv-from / data-gv-expire: app.js GV.expire, applied
// before the first paint by base.njk), so a page built — or saved for offline use — the day before is right on
// the day; without JavaScript the state at build time shows. The build's clock is monthly.js nowDate (MONTHLY_NOW
// moves it for a preview build).

// (monthly.js imports this file too: the cycle is safe, both only call each other's functions.)
import { nowDate } from "./monthly.js";
// the store offers' days in Central time, and their banners on the committee's Drive
import { chicagoDayEndMs, driveMatch } from "./committee.js";
import { wallInstant, ymdOf } from "../central-time.js";
import { buildWarning } from "../build-warnings.js";
// an offer's own icon (store_offers `icon`), when the site has that icon
import { iconParts } from "../icons.js";
// the site's time zone: config/site.yml site.timezone (America/Chicago); a link from the settings (an offer's own
// page) as a safe address
import { TZ, safeUrl } from "../../eleventy.config.js";

const LOCALES = { en: "en-US", es: "es-US" };
const MAG = { gv: "Grapevine", lv: "La Viña" };
// The language each store writes its own texts in (plan-type descriptions, book titles).
const STORE_LANG = { gv: "en", lv: "es" };
const TYPE_ORDER = ["print", "digital", "complete", "other"];
const REGION_ORDER = ["us", "ca", "intl"];

const round2 = (n) => Math.round(n * 100) / 100;

function pubOrder(lang) {
  return lang === "es" ? ["lv", "gv"] : ["gv", "lv"];
}

export function todayYmd(now = new Date()) {
  return ymdOf(new Date(now).getTime(), TZ);
}

// Whole days from a to b (both YYYY-MM-DD, calendar dates).
function dayDiff(a, b) {
  const pa = String(a).slice(0, 10).split("-").map(Number);
  const pb = String(b).slice(0, 10).split("-").map(Number);
  if (pa.length < 3 || pb.length < 3 || pa.some(isNaN) || pb.some(isNaN)) return null;
  return Math.round((Date.UTC(pb[0], pb[1] - 1, pb[2]) - Date.UTC(pa[0], pa[1] - 1, pa[2])) / 864e5);
}

export function money(n, lang = "en", currency = "USD") {
  const v = Number(n);
  if (n === null || n === undefined || n === "" || !isFinite(v)) return "";
  try {
    return new Intl.NumberFormat(LOCALES[lang] || "en-US", { style: "currency", currency: currency || "USD" }).format(v);
  } catch (e) {
    return "$" + v.toFixed(2);
  }
}

// "October 14" / "14 de octubre" (a calendar date, so formatted in UTC: no time-zone shift).
function dayMonth(ymd, lang) {
  if (!ymd || dayDiff(ymd, ymd) === null) return "";
  const p = String(ymd).slice(0, 10).split("-").map(Number);
  try {
    return new Intl.DateTimeFormat(LOCALES[lang] || "en-US", { month: "long", day: "numeric", timeZone: "UTC" }).format(new Date(Date.UTC(p[0], p[1] - 1, p[2])));
  } catch (e) {
    return String(ymd);
  }
}

function i18nField(item, field, lang) {
  const tr = item && item.i18n && item.i18n[field];
  return (tr && tr[lang]) || "";
}

/* ---------------- Announced price changes: windows and dates ---------------- */
const INSTANT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,3})?)?(?:Z|[+-]\d{2}:\d{2})$/;
const msOf = (now) => (now instanceof Date ? now.getTime() : Number(now));

/** When an element shows: from `from` until `until` (ISO instants, either may be empty) → the attributes it still
 *  needs at `now` — { from (only while it is still ahead), until, hidden (not started yet) } — or null once `until`
 *  has passed (the element is not written at all). The template writes them with ui.when (macros/ui.njk). */
export function shopWindow(from, until, now = nowDate()) {
  const t = msOf(now);
  const f = INSTANT.test(String(from || "")) ? String(from) : "";
  const u = INSTANT.test(String(until || "")) ? String(until) : "";
  if (u && Date.parse(u) <= t) return null;
  const ahead = !!f && Date.parse(f) > t;
  return { from: ahead ? f : "", until: u, hidden: ahead };
}

/** The changes by key (shop.json price_changes), with only well-formed moments. */
function changeMap(shop) {
  const m = new Map();
  for (const c of (shop && Array.isArray(shop.price_changes) ? shop.price_changes : [])) {
    if (c && c.key && c.at && INSTANT.test(String(c.at.effective || ""))) m.set(c.key, c);
  }
  return m;
}
const passed = (iso, now) => INSTANT.test(String(iso || "")) && Date.parse(iso) <= msOf(now);

/** A calendar day in words: "January 1, 2027" / "1 de enero de 2027" (short: "Jan 1, 2027" / "1 de enero de
 *  2027" — Spanish keeps the month's name). */
export function dayLabel(ymd, lang, short = false) {
  if (!ymd || dayDiff(ymd, ymd) === null) return "";
  const p = String(ymd).slice(0, 10).split("-").map(Number);
  const opts = { month: short && lang !== "es" ? "short" : "long", day: "numeric", year: "numeric", timeZone: "UTC" };
  try {
    return new Intl.DateTimeFormat(LOCALES[lang] || "en-US", opts).format(new Date(Date.UTC(p[0], p[1] - 1, p[2])));
  } catch (e) {
    return String(ymd);
  }
}

/** The official subscription forms or catalogs with an earlier price printed in them (extra.old_prices_on, the day the
 *  new prices start: scripts/sync/pdf_curate.py rule e) → { win, date ("January 1, 2027") }: when the note beside them
 *  shows — and, asked for one of them alone, its own "Earlier prices" mark (shop.njk oldPricesMark) —: from that
 *  change's own moment (shop.json price_changes), for as long as one of them is listed, past the end of its "New
 *  prices" notice too — or null. Forms of before different changes: the newest change in effect, else the next one. */
export function shopOldForms(items, shop, lang = "en", now = nowDate()) {
  const days = (Array.isArray(items) ? items : []).map((i) => (i && i.extra && i.extra.old_prices_on) || "").filter(Boolean);
  const due = [...changeMap(shop).values()].filter((x) => days.includes(x.effective)).sort((x, y) => String(y.effective).localeCompare(String(x.effective)));
  const c = due.find((x) => passed(x.at.effective, now)) || due[due.length - 1];
  return c ? { win: shopWindow(c.at.effective, "", now), date: dayLabel(c.effective, lang) } : null;
}

/** A Book of the Month offer and the announced book price changes (books_more): { stale: its prices were read
 *  before a change that is now in effect — or on or after its day but still at the regular price read before it
 *  (b.price_stale: build_data, the store's page not updated yet) — so they are not shown, soon: the next change,
 *  when one is still ahead (its prices go stale on that day) }. The store's prices of a read made on or after the
 *  day are shown once they are new (or the book is: a new one starts on the 15th). */
export function botmPriceState(b, shop, now = nowDate()) {
  const books = [...changeMap(shop).values()].filter((c) => Number(c.books_more) > 0)
    .sort((x, y) => String(x.effective).localeCompare(String(y.effective)));
  const done = books.filter((c) => passed(c.at.effective, now));
  const last = done[done.length - 1] || null;
  const read = /^\d{4}-\d{2}-\d{2}$/.test(String(b && b.read || "")) ? b.read : "";
  return {
    stale: !!last && (!read || read < last.effective || !!(b && b.price_stale)),
    last,
    soon: books.find((c) => !passed(c.at.effective, now)) || null,
  };
}

/* ---------------- Book of the Month ---------------- */
function botmView(b, lang, today, shop, t, now) {
  const pub = b.pub === "lv" ? "lv" : "gv";
  const itemLang = b.lang || STORE_LANG[pub];
  const machine = Array.isArray(b.machine) ? b.machine : [];
  // The book is sold under its own title: that is the main title; the page-language title is a subtitle.
  const title = b.title || i18nField(b, "title", itemLang) || i18nField(b, "title", lang);
  const trTitle = lang !== itemLang ? i18nField(b, "title", lang) : "";
  const subtitle = trTitle && trTitle.trim().toLowerCase() !== String(title).trim().toLowerCase() ? trTitle : "";
  const trBlurb = i18nField(b, "blurb", lang);
  const blurb = trBlurb || b.blurb || "";
  const blurbLang = trBlurb ? lang : itemLang;
  const price = Number(b.price);
  const sale = Number(b.sale_price);
  const readPrices = isFinite(price) && price > 0 && isFinite(sale) && sale > 0 && sale < price;
  // An announced book price change (botmPriceState): prices read before it took effect are not shown — no
  // "you save" sums on an old price —, a note says the store has the current price; one still ahead gets its
  // line ("$2.00 more from …", from the day it was announced) and, from its day, the same note in place of
  // the prices (pcSwap).
  const pc = botmPriceState(b, shop, now);
  const hasPrices = readPrices && !pc.stale;
  const staleText = (c) => t("shop.pc_botm_after", lang, { date: dayLabel(c.effective, lang) });
  const days = b.ends ? dayDiff(today, b.ends) : null;
  return {
    id: b.id || "botm:" + pub,
    pub,
    // (the books listing's card of this book shows the offer's prices: shopBooks)
    sku: b.sku || "",
    isLv: pub === "lv",
    mag: MAG[pub],
    itemLang,
    title,
    subtitle,
    subtitleMachine: !!subtitle && machine.includes(lang),
    blurb,
    blurbLang,
    blurbMachine: blurbLang !== itemLang && machine.includes(lang),
    image: b.image || "",
    url: b.url || b.page_url || "",
    pageUrl: b.page_url || "",
    pct: Number(b.discount_pct) || (readPrices ? Math.round((1 - sale / price) * 100) : 0),
    hasPrices,
    price: hasPrices ? money(price, lang, b.currency) : "",
    sale: hasPrices ? money(sale, lang, b.currency) : "",
    save: hasPrices ? money(round2(price - sale), lang, b.currency) : "",
    saleNum: hasPrices ? sale : null,
    pcStale: readPrices && pc.stale ? staleText(pc.last) : "",
    pcBefore: pc.soon && shopWindow(pc.soon.at.announced, pc.soon.at.effective, now)
      ? { text: t("shop.pc_botm_before", lang, { date: dayLabel(pc.soon.effective, lang), amount: money(pc.soon.books_more, lang) }),
          win: shopWindow(pc.soon.at.announced, pc.soon.at.effective, now) }
      : null,
    pcSwap: hasPrices && pc.soon ? { at: pc.soon.at.effective, text: staleText(pc.soon) } : null,
    ends: b.ends || "",
    endsLabel: b.ends ? dayMonth(b.ends, lang) : "",
    starts: b.starts || "",
    startsLabel: b.starts ? dayMonth(b.starts, lang) : "",
    monthLabel: i18nField(b, "month_label", lang) || b.month_label || "",
    days,
    ended: days !== null && days < 0,
  };
}

export function shopBotm(shop, lang = "en", today = "", t = (k) => k, now = nowDate()) {
  const list = (shop && Array.isArray(shop.botm) ? shop.botm : []).filter((b) => b && (b.url || b.page_url));
  const order = pubOrder(lang);
  const day = today || todayYmd(now);
  return list
    .map((b) => botmView(b, lang, day, shop, t, now))
    .filter((v) => !v.ended)
    .sort((a, b) => order.indexOf(a.pub) - order.indexOf(b.pub));
}

/* ---------------- Subscriptions ---------------- */
function termKey(m) {
  if (m === 1) return { key: "shop.term_month" };
  if (m && m % 12 === 0) return m === 12 ? { key: "shop.term_year" } : { key: "shop.term_years", vars: { n: m / 12 } };
  if (m) return { key: "shop.term_months", vars: { n: m } };
  return null;
}

/* What a plan shows in one state of an announced change (plans[].change: build_data marks each 1-year plan a change
   affects, `stale` while the store data still has the old price):
     "now"    at build time — its store price; once the change's day has come and the store data is stale, the
              announced price instead;
     "after"  from the change's day on (the page switches to it in the browser, app.js GV.expire) — the announced
              price while the store data is stale.
   → { price, subst (the announced price stands in for the store's), note: { text, win, tone } | null — "From Jan 1,
   2027: $39.00" before the day (from the day it was announced), "New price as of Jan 1, 2027" after it: for good
   while the announced price stands in, else until the notice ends }. */
function planState(p, changes, state, lang, t, now) {
  const price = Number(p.price);
  const ch = p.change && changes.get(p.change.key);
  const newPrice = ch ? Number(p.change.new) : NaN;
  if (!ch || !(newPrice > 0)) return { price, subst: false, note: null };
  const isPassed = passed(ch.at.effective, now);
  const subst = !!p.change.stale && (state === "after" || isPassed);
  let note = null;
  if (state === "now" && !isPassed) {
    const win = shopWindow(ch.at.announced, ch.at.effective, now);
    if (win && round2(newPrice) !== round2(price)) {
      note = { text: t("shop.pc_from", lang, { date: dayLabel(ch.effective, lang, true), price: money(newPrice, lang, p.currency) }), win, tone: "soon" };
    }
  } else {
    const win = subst ? { from: "", until: "", hidden: false } : shopWindow("", ch.at.notice_end, now);
    if (win) note = { text: t("shop.pc_new_since", lang, { date: dayLabel(ch.effective, lang, true) }), win, tone: "new" };
  }
  return { price: subst ? newPrice : price, subst, note, change: ch };
}

/** The price a plan shows in a state of its announced change ("now", or "after" — from the next change's day on):
 *  for the pages that quote one price (the GV/LV report). */
export function shopPlanPrice(p, shop, state = "now", now = nowDate()) {
  return planState(p, changeMap(shop), state, "en", (k) => k, now).price;
}

/** The next announced change whose day is still ahead at `now` (shop.json price_changes), or null. */
export function shopNextChange(shop, now = nowDate()) {
  return [...changeMap(shop).values()].filter((c) => !passed(c.at.effective, now))
    .sort((a, b) => String(a.at.effective).localeCompare(String(b.at.effective)))[0] || null;
}

/* One plan type's terms, volume table and lowest monthly rate in one state (planState). A saving set against an
   announced price that stands in for the store's would compare it with prices the store may change the same day,
   and that plan's volume prices are the ones read with its old price: both are left out (a note under the table
   sends readers to the store for them — and claims nothing: an announcement names no volume prices). */
function typeState(plans, lang, t, changes, now, state) {
  const cur = plans[0].currency || "USD";
  const sorted = plans.slice().sort((a, b) => (a.term_months || 999) - (b.term_months || 999));
  const st = new Map(sorted.map((p) => [p, planState(p, changes, state, lang, t, now)]));
  const priceOf = (p) => st.get(p).price;
  const withMonths = sorted.filter((p) => p.term_months && priceOf(p) > 0);
  // Baseline for "save": the shortest term's price per month (monthly plans, or the 1-year plan for print).
  const base = withMonths[0] || null;
  const baseRate = base ? priceOf(base) / base.term_months : null;
  let best = null;
  if (withMonths.length > 1) {
    for (const p of withMonths) if (!best || priceOf(p) / p.term_months < priceOf(best) / best.term_months - 1e-9) best = p;
  }
  const terms = sorted.map((p) => {
    const s = st.get(p);
    const m = p.term_months || null;
    const price = s.price;
    const tk = termKey(m);
    const perMonth = m && m > 1 && price > 0 ? price / m : null;
    let save = null;
    if (base && m && p !== base && baseRate && !s.subst && !st.get(base).subst) {
      const v = round2(baseRate * m - price);
      const key = base.term_months === 1 ? "shop.save_vs_monthly" : base.term_months === 12 ? "shop.save_vs_yearly" : "shop.save_plain";
      if (v >= 0.5) save = t(key, lang, { amount: money(v, lang, cur) });
    }
    return {
      months: m,
      label: tk ? t(tk.key, lang, tk.vars) : p.title || "",
      price: money(price, lang, cur),
      monthly: m === 1,
      perMonth: perMonth ? money(round2(perMonth), lang, cur) : "",
      save,
      best: !!best && p === best,
      note: s.note,
      url: p.url || "",
      sku: p.sku || "",
      title: p.title || "",
    };
  });
  // Group / volume pricing (print): rows = quantity tiers, columns = terms.
  let volume = null;
  const hasVol = (p) => Array.isArray(p.volume) && p.volume.length;
  const volPlans = sorted.filter((p) => hasVol(p) && !st.get(p).subst);
  const stoodIn = sorted.find((p) => hasVol(p) && st.get(p).subst);
  if (volPlans.length || stoodIn) {
    const rowsByKey = new Map();
    volPlans.forEach((p, col) => {
      for (const v of p.volume) {
        const k = `${v.min}-${v.max}`;
        if (!rowsByKey.has(k)) rowsByKey.set(k, { min: v.min, max: v.max, prices: new Array(volPlans.length).fill("") });
        rowsByKey.get(k).prices[col] = money(v.price, lang, cur);
      }
    });
    const rows = [...rowsByKey.values()].sort((a, b) => a.min - b.min).map((r) => ({
      label: r.max ? t("shop.copies_range", lang, { a: r.min, b: r.max }) : t("shop.copies_plus", lang, { a: r.min }),
      prices: r.prices,
    }));
    volume = {
      cols: volPlans.map((p) => { const tk = termKey(p.term_months); return tk ? t(tk.key, lang, tk.vars) : p.title; }),
      rows,
      note: stoodIn ? t("shop.pc_volume", lang, { term: t("shop.term_year", lang) }) : "",
    };
  }
  // the change whose announced price stands in for a store price here (shopSubs: the note under the prices)
  const stood = sorted.map((p) => st.get(p)).find((x) => x.subst);
  return {
    terms,
    volume,
    fromPerMonth: withMonths.length ? money(round2(Math.min(...withMonths.map((p) => priceOf(p) / p.term_months))), lang, cur) : "",
    stoodIn: stood ? stood.change : null,
  };
}

function typeView(pub, type, plans, shop, lang, t, changes = new Map(), now = nowDate()) {
  // Description: the store's own words when they are in the page's language (not a machine translation),
  // else our short i18n text.
  const official = shop.types && shop.types[pub] && shop.types[pub][type];
  // The card lists every term, so a description written for one term ("Un año de acceso…",
  // "One year of online access…") loses that lead-in. The print text is always ours: the store's
  // ("seis (6) ejemplares…") counts one year's copies and would read as the total on a 1–3 year card.
  const officialText = official && lang === STORE_LANG[pub] && type !== "print"
    ? String(official[lang] || "").replace(/^(un|1)\s+años?\s+de\s+|^(one|1)\s+years?\s+of\s+/i, "").replace(/^./, (c) => c.toUpperCase())
    : "";
  const fallbackKey = type === "print" ? "shop.desc_print_" + pub : type === "other" ? "" : "shop.desc_" + type;
  // The next announced change of one of these plans that is still ahead: the card holds both lists, and the
  // browser switches to the second at that moment (`swap`).
  const ahead = plans.map((p) => p.change && p.change.stale && changes.get(p.change.key))
    .filter((c) => c && !passed(c.at.effective, now))
    .sort((a, b) => String(a.at.effective).localeCompare(String(b.at.effective)))[0];
  return {
    type,
    name: type === "other" ? (plans[0].title || "") : t("shop.type_" + type, lang),
    desc: officialText || (fallbackKey ? t(fallbackKey, lang) : ""),
    descLang: officialText ? lang : "",
    ...typeState(plans, lang, t, changes, now, "now"),
    swap: ahead ? { at: ahead.at.effective, ...typeState(plans, lang, t, changes, now, "after") } : null,
  };
}

export function shopSubs(shop, lang = "en", t = (k) => k, now = nowDate()) {
  const subs = shop && Array.isArray(shop.subscriptions) ? shop.subscriptions : [];
  const changes = changeMap(shop);
  const pubs = [];
  for (const pub of pubOrder(lang)) {
    const regions = [];
    for (const region of REGION_ORDER) {
      const entry = subs.find((s) => s && s.pub === pub && s.region === region);
      const plans = entry && Array.isArray(entry.plans) ? entry.plans.filter((p) => p && Number(p.price) > 0 && p.url) : [];
      if (!plans.length) continue;
      const types = [];
      for (const type of TYPE_ORDER) {
        const tp = plans.filter((p) => (TYPE_ORDER.includes(p.type) ? p.type : "other") === type);
        if (tp.length) types.push(typeView(pub, type, tp, shop, lang, t, changes, now));
      }
      regions.push({ region, url: entry.url || "", types });
    }
    if (regions.length) pubs.push({ pub, isLv: pub === "lv", mag: MAG[pub], regions });
  }
  // Every region that any publication offers, in the fixed order (a region missing for the selected
  // publication is hidden by the page's switch).
  const regionList = REGION_ORDER.filter((r) => pubs.some((p) => p.regions.some((x) => x.region === r)));
  // Client-side switch config: which regions each publication offers, and the default (U.S. when offered).
  const avail = {};
  for (const p of pubs) avail[p.pub] = p.regions.map((r) => r.region);
  for (const p of pubs) p.defaultRegion = avail[p.pub].includes("us") ? "us" : avail[p.pub][0];
  // The prices come from the stores — except an announced price standing in for a store's old one: the note
  // under the prices says so (now, or from the moment the page switches to the new prices: `win`).
  const types = pubs.flatMap((p) => p.regions.flatMap((r) => r.types));
  const now0 = types.find((tp) => tp.stoodIn);
  const later = types.find((tp) => tp.swap && tp.swap.stoodIn);
  // (the date as the plans' own mark writes it: "New price as of Jan 1, 2027")
  const pcNote = now0 ? { date: dayLabel(now0.stoodIn.effective, lang, true), win: null }
    : later ? { date: dayLabel(later.swap.stoodIn.effective, lang, true), win: { from: later.swap.at, until: "", hidden: true } } : null;
  return { pubs, regions: regionList, first: pubs.length ? pubs[0].pub : "", avail, pcNote };
}

/* ---------------- "What it would cost": the group-subscription calculator ---------------- */
// The texts the calculator and its information sheet put together in the browser (shopCost → s.en / s.es: the
// sheet prints in English, Spanish or both, whatever the page's language).
const COST_STRINGS = {
  copies_one: "shop.cost_copies_one", copies_n: "shop.cost_copies_n", for_term: "shop.cost_for_term",
  each_month: "shop.cost_each_month", per_month: "shop.per_month_eq", per_year: "shop.cost_per_year",
  unit: "shop.cost_unit", note_vol: "shop.cost_note_vol", note_novol: "shop.cost_note_novol",
  note_later: "shop.cost_note_later", range: "shop.copies_range", range_plus: "shop.copies_plus",
  next_one: "shop.pc_from", next_many: "shop.cost_next_many", next_vol: "shop.cost_next_vol",
  next_none: "shop.cost_next_none", since: "shop.pc_new_since", vol_hint: "shop.cost_vol_hint",
  sheet_title: "shop.sheet_title", order: "shop.sheet_order", store: "shop.cost_store",
};

/** A plan's volume prices as the store lists them ({ min, max (null: "or more"), price }, fewest copies first). */
function volTiers(p) {
  return (Array.isArray(p.volume) ? p.volume : [])
    .filter((v) => v && Number(v.price) > 0 && Number(v.min) > 0)
    .map((v) => ({ min: Number(v.min), max: Number(v.max) > 0 ? Number(v.max) : null, price: Number(v.price) }))
    .sort((a, b) => a.min - b.min);
}

/**
 * "What it would cost" (shop.njk #group-cost → assets/js/shop.js shopCost and GV.shopQuote): the U.S. store's
 * subscription plans of both magazines as numbers — the browser does the sums for the magazine, format, term and
 * number of copies a visitor picks. Each plan (the U.S. listing only: a home group here subscribes there):
 *   now    what the page shows at build time (planState): its price per copy and its volume prices (the store's own
 *          tiers, plans[].volume — none for an announced price standing in for the store's old one: those are the
 *          ones read with the old price);
 *   after  the same from the day of an announced change still ahead (the browser switches at that instant, as the
 *          page's ui.when parts do), or null;
 *   next   while AA Grapevine's notice is up and the day still ahead: the announced price and that window (the
 *          plan's "From Jan 1, 2027: $39.00" line), or null;
 *   none   the same window for a plan the notice names no new price for, or null.
 * The dates and every label in both languages (s.en / s.es). Never a price of our own: only the store data's and
 * the announcement's.
 */
export function shopCost(shop, lang = "en", t = (k) => k, now = nowDate()) {
  const changes = changeMap(shop);
  const subs = shop && Array.isArray(shop.subscriptions) ? shop.subscriptions : [];
  const dates = (c) => ({ en: dayLabel(c.effective, "en"), es: dayLabel(c.effective, "es") });
  // the notice still ahead (from the day it was announced to the day before): "none" for the plans it leaves out
  const ahead = shopNextChange(shop, now);
  const aheadWin = ahead ? shopWindow(ahead.at.announced, ahead.at.effective, now) : null;
  const plans = [];
  for (const pub of ["gv", "lv"]) {
    const entry = subs.find((s) => s && s.pub === pub && s.region === "us");
    for (const p of entry && Array.isArray(entry.plans) ? entry.plans : []) {
      if (!p || !(Number(p.price) > 0) || !p.url || !["print", "digital", "complete"].includes(p.type) || !(p.term_months > 0)) continue;
      const vol = volTiers(p);
      const ch = (p.change && changes.get(p.change.key)) || null;
      const s = planState(p, changes, "now", "en", t, now);
      const later = ch && p.change.stale && !passed(ch.at.effective, now) ? planState(p, changes, "after", "en", t, now) : null;
      const soon = s.note && s.note.tone === "soon" ? s.note.win : null;
      plans.push({
        pub, type: p.type, months: p.term_months, url: p.url, hasVol: vol.length > 0,
        now: { price: s.price, vol: s.subst ? null : vol, subst: s.subst, date: s.subst ? dates(ch) : null },
        after: later ? { at: ch.at.effective, price: later.price, vol: later.subst ? null : vol, subst: later.subst, date: dates(ch) } : null,
        next: soon ? { from: soon.from, until: soon.until, price: Number(p.change.new), date: dates(ch) } : null,
        none: !ch && aheadWin ? { from: aheadWin.from, until: aheadWin.until, date: dates(ahead) } : null,
      });
    }
  }
  const has = (k) => (v) => plans.some((p) => p[k] === v);
  const strings = {};
  for (const L of ["en", "es"]) {
    const o = (strings[L] = { locale: LOCALES[L], mag: { ...MAG }, type: {}, desc: {}, term: {} });
    for (const [k, key] of Object.entries(COST_STRINGS)) o[k] = t(key, L);
    for (const type of ["print", "digital", "complete"]) {
      o.type[type] = t("shop.type_" + type, L);
      for (const pub of ["gv", "lv"]) o.desc[pub + "." + type] = t(type === "print" ? "shop.desc_print_" + pub : "shop.desc_" + type, L);
    }
    for (const p of plans) { const tk = termKey(p.months); if (tk) o.term[p.months] = t(tk.key, L, tk.vars); }
  }
  return {
    pubs: pubOrder(lang).filter(has("pub")),     // the page language's magazine first
    types: ["print", "digital", "complete"].filter(has("type")),
    terms: [...new Set(plans.map((p) => p.months))].sort((a, b) => a - b).map((m) => ({ months: m, ...termKey(m) })),
    plans,
    s: strings,
  };
}

// "Subscriptions from $2.99/month" (home page, monthly toolkit, orientation): the U.S. store's prices only — the
// Canadian and international listings are other prices for other readers (no U.S. listing: null, no line).
export function shopFromMonthly(shop) {
  const subs = (shop && Array.isArray(shop.subscriptions) ? shop.subscriptions : []).filter((s) => s && s.region === "us");
  const plans = subs.flatMap((s) => (Array.isArray(s.plans) ? s.plans : [])).filter((p) => p && Number(p.price) > 0);
  const monthly = plans.filter((p) => p.term_months === 1).map((p) => Number(p.price));
  if (monthly.length) return Math.min(...monthly);
  const rates = plans.filter((p) => p.term_months).map((p) => Number(p.price) / p.term_months);
  return rates.length ? round2(Math.min(...rates)) : null;
}

/* ---------------- Announced price changes: the notices ---------------- */
/**
 * The notices of the announced price changes that still have something to say at `now`, soonest first → [{
 *   key, effective, at, date ("January 1, 2027"), dateShort ("Jan 1, 2027"),
 *   before: { win, rows, books } | null   "Prices change on …": from the day it was announced to the day before
 *                                          (books: "$2.00" more each, or "")
 *   after:  { win, rows, books } | null    "New prices as of …": from the day through notice_until (books: true when
 *                                          book prices changed — the amount is said only before the day)
 *   source, sourceLang, docMatch (finds AA Grapevine's notice among the Drive files: committee.js driveMatch),
 *   why, whyLang (AA Grapevine's reason, as config/site.yml price_changes `why` / `why_es` gives it; "" without one —
 *   the notice then gives no reason)
 * }]. Rows (shop.json price_changes[].yearly, the page language's magazine first): { pub, isLv, mag, type, typeName,
 * term, now (the store's price today, "" when the stores list none), new, same (the store already shows it),
 * after (what the plan shows from the day) }.
 */
export function shopPriceChanges(shop, lang = "en", t = (k) => k, now = nowDate()) {
  const order = pubOrder(lang);
  const out = [];
  for (const c of changeMap(shop).values()) {
    const before = shopWindow(c.at.announced, c.at.effective, now);
    const after = shopWindow(c.at.effective, c.at.notice_end, now);
    if (!before && !after) continue;
    const rows = (Array.isArray(c.yearly) ? c.yearly : [])
      .filter((r) => r && MAG[r.pub] && Number(r.new) > 0)
      .map((r, i) => ({ r, i }))
      .sort((a, b) => order.indexOf(a.r.pub) - order.indexOf(b.r.pub) || a.i - b.i)
      .map(({ r }) => ({
        pub: r.pub, isLv: r.pub === "lv", mag: MAG[r.pub], type: r.type,
        typeName: t("shop.type_" + r.type, lang), term: t("shop.term_year", lang),
        now: Number(r.now) > 0 ? money(r.now, lang) : "",
        new: money(r.new, lang),
        same: Number(r.now) > 0 && round2(Number(r.now)) === round2(Number(r.new)),
        after: money(Number(r.after) > 0 ? r.after : r.new, lang),
      }));
    const books = Number(c.books_more) > 0 ? money(c.books_more, lang) : "";
    out.push({
      key: c.key, effective: c.effective, at: c.at,
      date: dayLabel(c.effective, lang), dateShort: dayLabel(c.effective, lang, true),
      before: before ? { win: before, rows, books } : null,
      after: after ? { win: after, rows, books: !!books } : null,
      source: (c.source && c.source[lang]) || "",
      sourceLang: (c.source_lang && c.source_lang[lang]) || lang,
      why: (c.why && c.why[lang]) || "",
      whyLang: (c.why_lang && c.why_lang[lang]) || lang,
      docMatch: c.doc_match || "",
    });
  }
  return out.sort((a, b) => String(a.effective).localeCompare(String(b.effective)));
}

/**
 * AA Grapevine's reason for each announced change (shop.json price_changes[].why / why_lang: "Why:" / "Por qué:" on
 * the notices) when the file has NO `why` at all — a shop.json an older build_data wrote (before round 39), as the
 * robots' data may still be until the next sync: the reason is then taken from config/site.yml price_changes, the
 * block with the same effective day, as build_data writes it (scripts/sync/build_data.py price_changes_doc, from
 * price_changes.py specs: `why` / `why_es`, one text each — anything else gives none —; one language only is shown as
 * written on both pages; neither: none). A `why` the file has — null too: its block gives none — is kept as it is, so
 * what a sync writes always wins. src/_data/db.js runs it on db.shop with every build. In place → how many it filled.
 */
export function fillPriceChangeWhy(shop, blocks) {
  const list = shop && Array.isArray(shop.price_changes) ? shop.price_changes : [];
  // (a single block written without the leading "- " counts too, as in price_changes.py specs)
  const raw = blocks && typeof blocks === "object" && !Array.isArray(blocks) ? [blocks] : blocks;
  const specs = Array.isArray(raw) ? raw.filter((b) => b && typeof b === "object" && !Array.isArray(b)) : [];
  // (common.clean_text: no-break and zero-width spaces, runs of spaces as one)
  const text = (v) => (typeof v === "string" ? v.replace(/​/g, "").replace(/\s+/g, " ").trim() : "");
  let filled = 0;
  for (const c of list) {
    if (!c || typeof c !== "object" || Object.hasOwn(c, "why")) continue;
    const day = offerDay(c.effective);
    const same = day ? specs.filter((b) => offerDay(b.effective) === day) : [];
    if (same.length !== 1) continue;                       // no block of that day (or two): no reason
    const en = text(same[0].why);
    const es = text(same[0].why_es);
    if (!en && !es) continue;
    c.why = { en: en || es, es: es || en };
    c.why_lang = { en: en ? "en" : "es", es: es ? "es" : "en" };
    filled++;
  }
  return filled;
}

/**
 * The announced change to mention for the days `first`–`last` (YYYY-MM-DD, Central) — a month of the toolkit, the
 * month a digest goes out in, or one day → { kind, c } or null: "before" when those days meet the days from its
 * announcement to the day before it takes effect, else "after" when they meet the days from it through
 * notice_until (the soonest such change). The monthly toolkit's message (monthly.js priceMention), the GV/LV
 * report (report.js shopSection) and the monthly digest (community.js digestPrice; its e-mail twin:
 * scripts/notify/send_digest.py price_change) say it in one line: shop.pc_line_before / shop.pc_line_after.
 */
export function shopPriceChangeIn(shop, first, last = first) {
  const ymd = /^\d{4}-\d{2}-\d{2}$/;
  if (!ymd.test(String(first)) || !ymd.test(String(last))) return null;
  const list = [...changeMap(shop).values()]
    .filter((c) => ymd.test(String(c.effective)) && ymd.test(String(c.announced)))
    .sort((a, b) => String(a.effective).localeCompare(String(b.effective)));
  for (const c of list) {
    const until = ymd.test(String(c.notice_until)) ? c.notice_until : c.effective;
    if (first < c.effective && last >= c.announced) return { kind: "before", c };
    if (first <= until && last >= c.effective) return { kind: "after", c };
  }
  return null;
}

/* ---------------- Offers the stores announced (config/site.yml store_offers) ---------------- */
// Each store's link (config/site.yml links) and the words of its button.
const STORES = { gv: { link: "gv_store", label: "read.subs.gv_store" }, lv: { link: "lv_store", label: "read.subs.lv_store" } };
// A banner in its card: Google's copy of the Drive picture, 1200px wide — sharp in a card half a computer screen
// wide and across a phone at 3× (the stores' banners are 1920 × 770).
const BANNER_W = 1200;
const isoOf = (ms) => new Date(ms).toISOString().replace(/\.000Z$/, "Z");
// An offer's icon on /shop/ and in the toolkit's row, unless its block names another (`icon: gift`)
const OFFER_ICON = "truck";

/** A day of the settings — "2026-11-01", or the date YAML makes of 2026-11-01 written without quotes — as
 *  "YYYY-MM-DD" when it is a real calendar day, else "". */
function offerDay(v) {
  const s = v instanceof Date ? (isNaN(v) ? "" : v.toISOString().slice(0, 10)) : String(v ?? "").trim();
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return "";
  const d = new Date(Date.UTC(Number(s.slice(0, 4)), Number(s.slice(5, 7)) - 1, Number(s.slice(8, 10))));
  return d.toISOString().slice(0, 10) === s ? s : "";
}

/** A setting in the page's language — `<name>_es` on the Spanish pages, `<name>` on the English ones —, else the one
 *  in the other language → { text, lang } (text "" when neither is written). */
function twinOf(o, name, lang) {
  const val = (k) => (o && typeof o === "object" && typeof o[k] === "string" ? o[k].trim() : "");
  const own = val(lang === "es" ? `${name}_es` : name);
  if (own) return { text: own, lang };
  const other = val(lang === "es" ? name : `${name}_es`);
  return { text: other, lang: other ? (lang === "es" ? "en" : "es") : lang };
}

/** An offer's days in words, inside a sentence: "November 1 – December 31, 2026" / "del 1 de noviembre al 31 de
 *  diciembre de 2026" (shop.offer_dates; the first day's year only when it is another one; a single day: that day).
 *  Without a first day (`starts` "": a block with show_starts: false, whose stores give none) its last day only:
 *  "through December 31, 2026" / "hasta el 31 de diciembre de 2026" (shop.offer_until). A line of its own starts
 *  with a capital (shopOffers `dates`). */
export function offerDates(starts, ends, lang = "en", t = (k) => k) {
  if (!ends) return "";
  if (!starts) return t("shop.offer_until", lang, { end: dayLabel(ends, lang) });
  if (starts === ends) return dayLabel(starts, lang);
  const start = starts.slice(0, 4) === ends.slice(0, 4) ? dayMonth(starts, lang) : dayLabel(starts, lang);
  return t("shop.offer_dates", lang, { start, end: dayLabel(ends, lang) });
}

/** A yes/no setting that is "no": false, or the words false / no (as typed in quotes). */
const saysNo = (v) => v === false || /^(?:false|no)$/i.test(String(v ?? "").trim());
/** A web address from the settings (an offer's own page: "https://…", or "www.…" without its https://) → the
 *  address, else "" (a site path, an e-mail, anything else). */
const webUrl = (v) => (v === null || v === undefined || typeof v === "object" ? "" : /^https?:/i.test(safeUrl(v)) ? safeUrl(v) : "");

/** The blocks of config/site.yml store_offers that can be shown (a list; one block written without its leading "- "
 *  counts too), first day first → [{ key, starts, ends, showStarts (false: `show_starts: false` — the stores give no
 *  first day, so its days are said as "through <ends>"; `starts` is then only the day the site shows it from), icon
 *  (its `icon`, one of the site's icons — else, and by default, the truck), from,
 *  until (ISO: 00:00 Central on its first day, the midnight after its last), o (the block) }]. A block with a mistake
 *  is left out and named (`warn`: the /shop/ filter passes buildWarning — "[settings] …" is listed in Website
 *  update's run summary, and fails the Code check's strict build): a day that cannot be read, `ends` before
 *  `starts`, no title, no words for either store, a key used twice. A banner_match that is not a pattern, and a store's
 *  `url` / `url_ca` that is not a web address, or an `icon` the site does not have, are named too (that card shows
 *  without its banner; its button goes to the store, its Canada link is left out; the truck). */
function offerSpecs(site, warn = null) {
  const raw = site && site.store_offers;
  const list = Array.isArray(raw) ? raw : raw && typeof raw === "object" ? [raw] : [];
  const out = [];
  const keys = new Set();
  for (const [i, o] of list.entries()) {
    const say = (why, kept = false) => warn && warn("settings",
      `store_offers entry ${i + 1}${o && o.key ? ` (${o.key})` : ""}: ${why}${kept ? "" : " — left out"}`);
    if (!o || typeof o !== "object" || Array.isArray(o)) { say("not a block of settings"); continue; }
    const starts = offerDay(o.starts), ends = offerDay(o.ends);
    const bad = !starts ? ["starts", o.starts] : !ends ? ["ends", o.ends] : null;
    if (bad) { say(`${bad[0]} “${bad[1] instanceof Date ? "?" : String(bad[1] ?? "")}” is not a day like "2026-11-01"`); continue; }
    if (ends < starts) { say(`ends ${ends} is before starts ${starts}`); continue; }
    if (!twinOf(o, "title", "en").text) { say("it has no title"); continue; }
    const pubs = ["gv", "lv"].filter((pub) => twinOf(o[pub], "text", "en").text);
    if (!pubs.length) { say("it has no text for either store (gv / lv)"); continue; }
    const key = String(o.key ?? "").trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || starts;
    if (keys.has(key)) { say(`the key “${key}” is used twice (each offer needs its own)`); continue; }
    keys.add(key);
    for (const pub of pubs) {
      const pattern = o[pub].banner_match;
      try { if (pattern) new RegExp(String(pattern), "i"); } catch { say(`${pub} banner_match “${pattern}” is not a valid pattern — no banner`, true); }
      for (const [name, then] of [["url", "the button goes to the store"], ["url_ca", "no Canada link"]]) {
        const u = o[pub][name];
        if (u !== undefined && u !== null && String(u).trim() && !webUrl(u)) {
          say(`${pub} ${name} “${typeof u === "object" ? "?" : String(u)}” is not a web address — ${then}`, true);
        }
      }
    }
    // its icon (a gift, say: a truck by a gift offer would read as shipping) — one of the site's icons, else the truck
    let icon = String(o.icon ?? "").trim().toLowerCase();
    if (icon && !iconParts(icon)) { say(`icon “${icon}” is not one of the site's icons — the truck`, true); icon = ""; }
    out.push({ key, starts, ends, showStarts: !saysNo(o.show_starts), icon: icon || OFFER_ICON,
      from: isoOf(wallInstant(starts, "00:00", TZ)), until: isoOf(chicagoDayEndMs(ends)), o });
  }
  return out.sort((a, b) => a.starts.localeCompare(b.starts) || a.key.localeCompare(b.key));
}

/**
 * The offers the stores announced (config/site.yml store_offers) that are not over at `now`, first day first → [{
 *   key, title, titleLang, starts, ends, icon (the section's and the toolkit row's: "truck", or the block's `icon`),
 *   dates       its days on a line of their own: "November 1 – December 31, 2026" / "Del 1 de noviembre al 31 de
 *               diciembre de 2026" (with show_starts: false, its last day only: "Through December 31, 2026" /
 *               "Hasta el 31 de diciembre de 2026"); dateRange: the same inside a sentence ("del 1 de noviembre …")
 *   win         when it shows (shopWindow → ui.when): from 00:00 Central on its first day (until then it is written
 *               hidden) to the midnight after its last — an offer that is over is not in the list at all
 *   stores      [{ key ("gv" | "lv"), name, isLv, text, textLang, href (the store's own page for the offer — its
 *               `url` —, else config/site.yml links: gv_store / lv_store), label (the button's words: "Grapevine
 *               store"; with a `url`, "Grapevine's offer page"), hrefCa + labelCa (its `url_ca`, the offer's page
 *               for Canadian addresses, else ""; in both labels "La Viña" has a no-break space), banner ({ src, view } — the newest picture in Drive `flyers` its
 *               banner_match finds, passing over a PDF or video it finds too — or null), alt, altLang }]: the page
 *               language's magazine first (/es/: La Viña), only the stores the block has words for
 *   source, sourceLang
 * }]. The block's words in the page's language (`…_es` on the Spanish pages), else in the other one (with its lang).
 */
export function shopOffers(site, lang = "en", items = [], t = (k) => k, now = nowDate(), warn = null) {
  const L = lang === "es" ? "es" : "en";
  const links = (site && site.links) || {};
  const out = [];
  for (const s of offerSpecs(site, warn)) {
    const win = shopWindow(s.from, s.until, now);
    if (!win) continue;
    const stores = [];
    for (const pub of pubOrder(L)) {
      const b = s.o[pub];
      const text = twinOf(b, "text", L);
      if (!text.text) continue;
      // the newest picture among the matches: a newer PDF or video with the same words (the store's e-mail kept
      // in flyers, say) never hides the banner
      const pic = b.banner_match
        ? driveMatch(items, b.banner_match, "flyers", Infinity).find((p) => p.extra && p.extra.is_image) || null : null;
      const x = (pic && pic.extra) || {};
      const src = pic ? (x.file_id ? `https://lh3.googleusercontent.com/d/${x.file_id}=w${BANNER_W}` : x.image_url || pic.image || "") : "";
      const alt = twinOf(b, "banner_alt", L);
      // the store's own page for the offer (its `url`: AA Grapevine's /2gifts, say), else the store itself. In
      // those labels the magazine's name never breaks ("Página de la oferta de La / Viña" on a phone): a no-break
      // space inside it
      const own = webUrl(b.url), ca = webUrl(b.url_ca);
      const whole = MAG[pub].replace(/ /g, "\u00a0");
      stores.push({
        key: pub, name: MAG[pub], isLv: pub === "lv", text: text.text, textLang: text.lang,
        href: own || String(links[STORES[pub].link] || ""),
        label: own ? t("shop.offer_page", L, { name: whole }) : t(STORES[pub].label, L),
        hrefCa: ca, labelCa: ca ? t("shop.offer_page_ca", L, { name: whole }) : "",
        banner: src ? { src, view: x.view_url || pic.url || "" } : null, alt: alt.text, altLang: alt.lang,
      });
    }
    const title = twinOf(s.o, "title", L);
    const source = twinOf(s.o, "source", L);
    const dateRange = offerDates(s.showStarts ? s.starts : "", s.ends, L, t);
    out.push({
      key: s.key, title: title.text, titleLang: title.lang, starts: s.starts, ends: s.ends, icon: s.icon,
      dates: dateRange.charAt(0).toUpperCase() + dateRange.slice(1), dateRange, win, stores,
      source: source.text, sourceLang: source.lang,
    });
  }
  return out;
}

/** The offers whose days meet `first`–`last` (YYYY-MM-DD: a month of the toolkit) → [{ key, title, titleLang, starts,
 *  ends, showStarts (false: its days are said "through <ends>"), icon ("truck", or the block's `icon`), past (over by
 *  `today`, YYYY-MM-DD Central) }], first day first: the month's message names them (monthly.js monthModel `offers`
 *  → monthMessage, its days in words with offerDates); what each store says is on /shop/#offers-<key>. */
export function shopOfferIn(site, first, last, lang = "en", today = "") {
  const L = lang === "es" ? "es" : "en";
  return offerSpecs(site).filter((s) => s.starts <= last && s.ends >= first).map((s) => {
    const title = twinOf(s.o, "title", L);
    return { key: s.key, title: title.text, titleLang: title.lang, starts: s.starts, ends: s.ends, showStarts: s.showStarts,
      icon: s.icon, past: !!today && s.ends < today };
  });
}

/* ---------------- Specialty items (greeting cards, pocket planner, wall calendar, holiday cards) ---------------- */
// The page order. The holiday cards come last: the stores sell them in season only (from about September), so
// out of season the other three keep their places (build_data leaves a seasonal item off two weeks after its store
// stopped showing it: SHOP_SEASONAL_GRACE_DAYS).
const SPECIAL_ORDER = ["cards", "planner", "calendar", "holiday"];
const SEASONAL = ["holiday"];
// The same product sold by both stores: "MS08LV" (La Viña) is "MS08" (Grapevine).
const skuRoot = (sku) => String(sku || "").trim().toUpperCase().replace(/-?LV$/, "");
// The pack size at the end of a store's product name: "Holiday Greeting Cards - 12 pack", "¡Tarjetas de ocasión
// para las fiestas! Paquete de 12", "… (Pack of 12)". Shown as the badge right above the title instead.
const PACK_TAIL = /\s*(?:[-–—:,]\s*)?\(?\s*(?:\d{1,3}[\s-]*pack|(?:pack|box)\s+of\s+\d{1,3}|(?:paquete|caja)\s+de\s+\d{1,3})\s*\)?\s*$/i;

// The name a card shows: the store's own, without a pack size the badge already gives ("12 pack" → "Pack of 12")
function cardTitle(p) {
  const title = String(p.title || "");
  return (Number(p.pack) > 1 && title.replace(PACK_TAIL, "").trim()) || title;
}

function specialView(p, lang, twin, t) {
  const pub = p.pub === "lv" ? "lv" : "gv";
  const itemLang = p.lang || STORE_LANG[pub];
  const cur = p.currency || "USD";
  // The store's own words only in the page's language (never a machine translation); else our own line.
  const own = p.text && itemLang === lang ? p.text : "";
  const vol = (Array.isArray(p.volume) ? p.volume : []).filter((v) => v && Number(v.price) > 0 && v.min > 1)[0];
  return {
    id: p.id || "",
    type: p.type,
    anchor: "special-" + p.type,
    pub,
    isLv: pub === "lv",
    mag: MAG[pub],
    store: pub === "lv" ? "aalavina.org" : "aagrapevine.org",
    title: cardTitle(p),
    titleLang: itemLang,
    // what the kind is called in the page language: shown under a title in the other language (a store that
    // does not sell this kind right now: the other store's item fills in)
    typeName: t("shop.special_type_" + p.type, lang),
    url: p.url || "",
    // the same product's picture from the other store when this one has none yet
    image: p.image || (twin && twin.image) || "",
    price: money(p.price, lang, cur),
    volume: vol ? t(vol.max ? "shop.special_vol_range" : "shop.special_vol", lang, { a: vol.min, b: vol.max, price: money(vol.price, lang, cur) }) : "",
    // the stores sell the greeting cards by the box ("box of 24"), the holiday cards by the pack ("12 pack",
    // "Paquete de 12")
    pack: Number(p.pack) > 1 ? t(p.type === "holiday" ? "shop.special_pack_of" : "shop.special_pack", lang, { n: p.pack }) : "",
    trilingual: !!(p.trilingual || (twin && twin.trilingual)),
    seasonal: SEASONAL.includes(p.type),
    text: own || t("shop.special_desc_" + p.type, lang),
    textLang: own ? itemLang : lang,
  };
}

// One card per kind (cards · planner · calendar · holiday): the page language's store first (/es/: La Viña),
// the other store's item of the same kind as `also` (a link). Kinds the stores do not list are left out.
export function shopSpecialty(shop, lang = "en", t = (k) => k) {
  const all = (shop && Array.isArray(shop.specialty) ? shop.specialty : [])
    .filter((p) => p && p.url && p.title && Number(p.price) > 0 && SPECIAL_ORDER.includes(p.type));
  const order = pubOrder(lang);
  const out = [];
  for (const type of SPECIAL_ORDER) {
    const of = (pub) => all.filter((p) => p.type === type && (p.pub === "lv" ? "lv" : "gv") === pub);
    const first = of(order[0])[0] || of(order[1])[0];
    if (!first) continue;
    const otherPub = (first.pub === "lv" ? "lv" : "gv") === "lv" ? "gv" : "lv";
    const other = of(otherPub)[0] || null;
    const twin = other && skuRoot(other.sku) && skuRoot(other.sku) === skuRoot(first.sku) ? other : null;
    const v = specialView(first, lang, twin, t);
    v.also = other ? { url: other.url, title: cardTitle(other), titleLang: other.lang || STORE_LANG[other.pub === "lv" ? "lv" : "gv"],
      mag: MAG[otherPub], store: otherPub === "lv" ? "aalavina.org" : "aagrapevine.org", isLv: otherPub === "lv", same: !!twin } : null;
    out.push(v);
  }
  return out;
}

/* ---------------- Books (the stores' books listings: shop.json books) ---------------- */
// The kinds, in the filter's order, and the editions a card names in a chip (softcover is every other book: no chip).
const BOOK_KINDS = ["book", "set", "other"];
// With JavaScript each store shows its first BOOKS_FOLD titles and a "Show all" button (src/assets/js/shop.js
// shopBooks; shop.css hides the rest with .shop-bk:nth-child(n + 9) — change both together).
export const BOOKS_FOLD = 8;
const EDITION_CHIP = { "large-print": "shop.books_ed_large", hardcover: "shop.books_ed_hard", convention: "shop.books_ed_conv",
  trilingual: "shop.special_trilingual" };
const sameText = (a, b) => String(a || "").trim().toLowerCase() === String(b || "").trim().toLowerCase();

function bookView(b, lang, offers, shop, t, now) {
  const pub = b.pub === "lv" ? "lv" : "gv";
  const itemLang = b.lang || STORE_LANG[pub];
  const tr = (b && b.title_tr) || {};
  // the card's title: the book's own title without its edition words (title_tr in its own language), else the store's
  const title = tr[itemLang] || b.title || b.short || "";
  const other = lang !== itemLang ? tr[lang] || "" : "";
  const subtitle = other && !sameText(other, title) ? other : "";
  const price = Number(b.price);
  const kind = BOOK_KINDS.includes(b.kind) ? b.kind : "book";
  // An announced book price change (botmPriceState, as for the Book of the Month): a price read before the change
  // took effect — or after it, but still the old one (price_stale) — is not shown; the store has the current price.
  // A journal or an agenda (kind "other") is no book: the change (books_more) does not name it.
  const pc = kind === "other" ? { stale: false, last: null, soon: null } : botmPriceState(b, shop, now);
  const hasPrice = price > 0 && !pc.stale;
  // this month's Book of the Month, while its offer runs (shopBotm leaves out an offer that has ended): its sale price
  const offer = (b.sku && offers.get(pub + ":" + String(b.sku).toUpperCase())) || null;
  const sale = offer && offer.hasPrices ? offer : null;
  return {
    id: b.id || "",
    anchor: "book-" + String(b.id || "").replace(/^book:/, "").replace(/[^A-Za-z0-9_-]+/g, "-").toLowerCase(),
    pub,
    isLv: pub === "lv",
    mag: MAG[pub],
    kind,
    title,
    titleLang: itemLang,
    subtitle,
    subtitleMachine: !!subtitle && Array.isArray(b.machine) && b.machine.includes(lang),
    edition: EDITION_CHIP[b.edition] ? t(EDITION_CHIP[b.edition], lang) : "",
    image: b.image || "",
    // (the store's page for the book, an http(s) address only — the listing is scraped, so a javascript: or other
    // link never reaches the Buy button: webUrl, as the offers' links; shopBooks leaves a book without one out)
    url: webUrl(b.url),
    hasPrice,
    price: hasPrice ? money(price, lang, b.currency) : "",
    // (the Book of the Month: its sale price and the struck regular price while its offer runs — data-shop-offer —,
    // then this card's own price again)
    botm: offer ? { ends: offer.ends || "", sale: sale ? sale.sale : "", regular: sale ? sale.price : "", pct: offer.pct || 0 } : null,
    // a change still ahead: the price goes at its moment (ui.when) — the section's note says why. The Book of the
    // Month's sale and regular prices go too, even when the listing gave this card no price of its own (review of
    // round 40: an offer from the 15th runs past the change)
    swapAt: (hasPrice || !!(sale && sale.sale)) && pc.soon ? pc.soon.at.effective : "",
    stale: price > 0 && pc.stale,
  };
}

/**
 * /shop/#books → { pubs: [{ pub, isLv, mag, books: [view] }] (the page language's store first: La Viña on /es/),
 *   kinds (the kinds there are, in order — the filter's chips when there is more than one), counts ({ pub: { kind: n } }),
 *   count, fold (BOOKS_FOLD: the titles each store shows before its "Show all" button), mags ({ gv, lv }: the names),
 *   pcBefore ({ text, win }: "From January 1, 2027, Grapevine and La Viña books cost $2.00 more." from the day it was
 *   announced), pcAfter ({ text, win }: "Book prices changed on …: the store shows each book's current price." — now,
 *   when a price is not shown, or from the moment the prices go: win.from), read (the day the prices were read) and
 *   readLabel ("Nov 30, 2026" / "30 de noviembre de 2026") }.
 * A view: { id, anchor, pub, isLv, mag, kind, title (its own language: titleLang), subtitle (its title in the page's
 * language, on the other language's page; subtitleMachine), edition (a chip: large print, hardcover, convention
 * edition, trilingual), image, url, hasPrice, price, botm ({ ends, sale, regular, pct } while it is this month's
 * Book of the Month), swapAt, stale }. Prices only ever come from the store data.
 */
export function shopBooks(shop, lang = "en", t = (k) => k, now = nowDate()) {
  const list = (shop && Array.isArray(shop.books) ? shop.books : []).filter((b) => b && webUrl(b.url) && (b.title || b.short));
  const offers = new Map(shopBotm(shop, lang, "", t, now).filter((v) => v.sku).map((v) => [v.pub + ":" + String(v.sku).toUpperCase(), v]));
  const views = list.map((b) => bookView(b, lang, offers, shop, t, now));
  const pubs = pubOrder(lang).map((pub) => ({ pub, isLv: pub === "lv", mag: MAG[pub], books: views.filter((v) => v.pub === pub) }))
    .filter((p) => p.books.length);
  const changes = [...changeMap(shop).values()].filter((c) => Number(c.books_more) > 0)
    .sort((x, y) => String(x.effective).localeCompare(String(y.effective)));
  const soon = changes.find((c) => !passed(c.at.effective, now)) || null;
  const done = changes.filter((c) => passed(c.at.effective, now));
  const last = done[done.length - 1] || null;
  const winBefore = soon ? shopWindow(soon.at.announced, soon.at.effective, now) : null;
  const swapAt = views.map((v) => v.swapAt).find(Boolean) || "";
  const afterText = (c) => t("shop.books_pc_after", lang, { date: dayLabel(c.effective, lang) });
  const reads = list.map((b) => String(b.read || "")).filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d)).sort();
  const kinds = BOOK_KINDS.filter((k) => views.some((v) => v.kind === k));
  // how many of each kind each store has (the filter's live line, and a store with none of a kind hides its group)
  const counts = {};
  for (const p of pubs) counts[p.pub] = Object.fromEntries(kinds.map((k) => [k, p.books.filter((v) => v.kind === k).length]));
  const read = reads.length ? reads[reads.length - 1] : "";
  return {
    pubs,
    kinds,
    counts,
    count: views.length,
    fold: BOOKS_FOLD,
    mags: MAG,
    pcBefore: winBefore ? { text: t("shop.pc_botm_before", lang, { date: dayLabel(soon.effective, lang), amount: money(soon.books_more, lang) }), win: winBefore } : null,
    pcAfter: views.some((v) => v.stale) && last ? { text: afterText(last), win: null }
      : swapAt && soon ? { text: afterText(soon), win: { from: swapAt, until: "", hidden: true } } : null,
    read,
    readLabel: read ? dayLabel(read, lang, true) : "",
  };
}

/* ---------------- Bulk-book discounts ---------------- */
export function shopBulk(shop, lang = "en", t = (k) => k) {
  const bd = shop && shop.bulk_discounts;
  const tiers = bd && Array.isArray(bd.tiers) ? bd.tiers : [];
  const rows = tiers
    .filter((x) => x && Number(x.off) > 0)
    .sort((a, b) => a.min - b.min)
    .map((x) => ({
      label: x.max ? t("shop.books_range", lang, { a: x.min, b: x.max }) : t("shop.books_plus", lang, { a: x.min }),
      off: money(x.off, lang),
    }));
  const note = bd && bd.note ? bd.note[lang] || "" : "";
  return { rows, note, source: (bd && bd.source_url) || "" };
}

export default function (eleventyConfig, helpers) {
  const t = helpers.translateKey;
  eleventyConfig.addFilter("shopBotm", (shop, lang) => shopBotm(shop, lang, "", t));
  eleventyConfig.addFilter("shopSubs", (shop, lang) => shopSubs(shop, lang, t));
  eleventyConfig.addFilter("shopPriceChanges", (shop, lang) => shopPriceChanges(shop, lang, t));
  eleventyConfig.addFilter("shopOldForms", (items, shop, lang) => shopOldForms(items, shop, lang));
  eleventyConfig.addFilter("shopOffers", (site, lang, items) => shopOffers(site, lang, items, t, nowDate(), buildWarning));
  eleventyConfig.addFilter("shopCost", (shop, lang) => shopCost(shop, lang, t));
  eleventyConfig.addFilter("shopBulk", (shop, lang) => shopBulk(shop, lang, t));
  eleventyConfig.addFilter("shopSpecialty", (shop, lang) => shopSpecialty(shop, lang, t));
  eleventyConfig.addFilter("shopBooks", (shop, lang) => shopBooks(shop, lang, t));
  eleventyConfig.addFilter("shopFromMonthly", (shop) => shopFromMonthly(shop));
  eleventyConfig.addFilter("shopMoney", (n, lang) => money(n, lang));
}
