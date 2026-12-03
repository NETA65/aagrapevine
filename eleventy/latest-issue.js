// The newest issue of Grapevine or La Viña — the one the home page shows in its magazine columns, with its cover.
// ONE choice for every place that shows "the newest issue": Home (eleventy/filters/home.js homeLatestIssue, also on
// an event's page) and the presentations (a slide's `cover:` — eleventy/filters/presentations.js), so a deck always
// shows the cover Home shows. The data: data/site/articles.json — its `items` (the stories the sync read) and its
// `issues` (each issue's record: key, label, theme, the portrait front cover the sync keeps as
// /assets/cache/articles/<hash>.webp, 480 px wide, with a 256 px "<hash>.sm.webp" beside it).
//
//   magazineOf(item)                → "gv" | "lv": the magazine a story belongs to
//   latestIssue(articles, issues, pub) → { key: "2026-12", meta: its issue record or null, stories: [its stories],
//                                        all: [every story of the magazine] } — the newest issue is the newest key
//                                        among the magazine's stories and issue records; { key: "" … } with none
//   latestCover(articles, issues, pub) → { key, cover: "/assets/cache/articles/<hash>.webp" | "" } — that issue's
//                                        own cover (its record's `cover`), never another issue's and never the
//                                        issue's wide `image` (the hub's 3:2 banner, not a cover)
// Pure: nothing here reads a file.

const arr = (x) => (Array.isArray(x) ? x : []);
const alive = (i) => i && typeof i === "object" && i.status !== "gone";

/** The magazine of a story: its `extra.publication`, else what its source says ("lavina", category "lv", a crawled
 *  page on aalavina.org), else Grapevine. */
export function magazineOf(i) {
  const x = (i && i.extra) || {};
  if (x.publication === "lv" || x.publication === "gv") return x.publication;
  if (i && (i.source === "lavina" || i.category === "lv")) return "lv";
  if (i && i.source === "crawl") return /lavina/i.test(String(x.host || i.url || "")) ? "lv" : "gv";
  return "gv";
}

const keyOf = (a) => (a.extra && a.extra.issue_key) || String(a.date || "").slice(0, 7);

export function latestIssue(articles, issues, pub) {
  const all = arr(articles).filter((a) => alive(a) && a.kind !== "topic" && magazineOf(a) === pub);
  const metas = arr(issues).filter((m) => m && (m.publication === pub || String(m.id || "").startsWith(pub + ":")));
  const keys = [...all.map(keyOf), ...metas.map((m) => m.key)].filter((k) => /^\d{4}-\d{2}/.test(String(k || ""))).sort();
  const key = keys.pop() || "";
  const meta = metas.find((m) => m.key === key) || null;
  return { key, meta, stories: all.filter((a) => keyOf(a) === key), all };
}

export function latestCover(articles, issues, pub) {
  const { key, meta } = latestIssue(articles, issues, pub);
  return { key, cover: key ? String((meta && meta.cover) || "") : "" };
}
