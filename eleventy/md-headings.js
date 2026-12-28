// The headings of the committee's Markdown (bulletin posts, event descriptions): their ids, levels and words — ONE
// set of rules for the page and the search (since the review of round 50). eleventy.config.js's `md` filter gives each
// heading its id and level with them, its `mdToc` filter lists a post's sections ("In this post") with them, and the
// search index (eleventy/filters/library.js postSections) makes each of those sections an entry of its own at the same
// id. Until then the search had a copy of these rules, which could drift from the page's: a section's link would then
// open at no heading. (eleventy.config.js says what the options h, ids and idsFrom do.)
import markdownIt from "markdown-it";

// The options every reading of the committee's Markdown takes (the `md` filter's, the search's): the same text gives
// the same headings
export const MD_OPTIONS = Object.freeze({ html: false, linkify: true, breaks: true });
const plain = markdownIt(MD_OPTIONS);

// A heading's words as the end of its id: "Why it matters" → "why-it-matters" (accents off, 50 characters at most)
export const mdSlug = (s) => String(s || "").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase()
  .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 50).replace(/-+$/, "") || "section";

// An inline token's words as plain text ("Why it **matters**" → "Why it matters"; a link keeps its words; a line
// break is a space)
export const mdInlineWords = (tok) => (tok && tok.type === "inline" ? tok.children || [] : [])
  .map((c) => (c.type === "text" || c.type === "code_inline" ? c.content : c.type === "softbreak" || c.type === "hardbreak" ? " " : ""))
  .join("").replace(/\s+/g, " ").trim();
// A heading's words: tokens[i] is its heading_open, tokens[i + 1] the inline content
export const mdHeadingWords = (tokens, i) => mdInlineWords(tokens[i + 1]);

// Every heading of the text at once: its level on the page — with option h, its depth among the headings above it
// that are bigger (a stack of the text's own levels), never more than one step deeper, h6 at most — its words, and
// with option ids its id (from the words of idsFrom's headings when it has as many). Sets the tokens' tags and ids;
// returns [{ id, text, level, at }] in order (at: its heading_open's place in tokens).
export function mdHeadingPlan(tokens, env) {
  const h = Math.min(6, Math.max(1, Number(env?.h) || 1));
  const open = [], used = new Map(), list = [];
  const heads = tokens.map((t, i) => (t.type === "heading_open" ? i : -1)).filter((i) => i >= 0);
  let named = null;
  if (env?.ids && env.idsFrom) {
    const other = plain.parse(String(env.idsFrom), {});
    const words = other.map((t, i) => (t.type === "heading_open" ? mdHeadingWords(other, i) : null)).filter((w) => w !== null);
    if (words.length === heads.length) named = words;
  }
  heads.forEach((i, k) => {
    const t = tokens[i];
    const lv = Number(t.tag.slice(1));
    let tag = t.tag;
    if (h > 1) {
      while (open.length && open[open.length - 1] >= lv) open.pop();
      tag = "h" + Math.min(6, h + open.length);
      open.push(lv);
    }
    t.tag = tag;
    const close = tokens.findIndex((c, j) => j > i && c.type === "heading_close");
    if (close > 0) tokens[close].tag = tag;
    const text = mdHeadingWords(tokens, i);
    let id = "";
    if (env?.ids) {
      const base = `${env.ids}--${mdSlug(named ? named[k] : text)}`;
      const n = (used.get(base) || 0) + 1;
      used.set(base, n);
      id = n > 1 ? `${base}-${n}` : base;
      t.attrSet("id", id);
    }
    list.push({ id, text, level: Number(tag.slice(1)), at: i });
  });
  return list;
}

// The sections of a text, for an "In this post" list, from its plan (mdHeadingPlan with ids): its top-level headings
// — or, when there is only one of them, the headings right under it ("# Details" over "## Parking", "## Food" …).
// Fewer than two sections: [] (a list of one says nothing). → the plan's entries
export function mdSections(plan) {
  const list = plan.filter((x) => x.id && x.text);
  if (!list.length) return [];
  const top = Math.min(...list.map((x) => x.level));
  let out = list.filter((x) => x.level === top);
  if (out.length === 1) out = list.filter((x) => x.level === top + 1);
  return out.length >= 2 ? out : [];
}
