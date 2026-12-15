// /library-index.json and /es/library-index.json — every document of the Documents page (/documents/: since round 41
// the Library and the committee's Portfolio in one page; the file keeps its old name) for client-side search &
// filtering (fetched by /assets/js/library.js).
// Compact on purpose (it can hold 3,000+ documents): short keys, empty fields
// omitted, "found on" pages de-duplicated into `refs`. Field meanings:
//   id, t (title in page language), o (original title if different), s (gv|lv|neta),
//   c (document type: the Type facet; a committee Drive folder the site has no word for is "folder-<slug>" — its
//   name, like every type's label, is in the top-level `cats`), l (document language), d (YYYY-MM-DD),
//   dp ("m" = month precision), ad (1 = `d` is the day a committee file was added: it has no date of its own —
//   "Added …"), ev (event date of a flyer), th (thumbnail), u (open URL), dl (download URL: a committee file's —
//   none for a Google Form or a native Google file Drive can't hand over that way), pv (Drive preview URL: committee
//   files but forms, pictures and videos too), sz (bytes), pg (pages), hx (file lives on another site, e.g. aa.org),
//   r (index into refs), n (new: the "Only new" filter), m (title machine-translated), or (no page links to it any
//   more), k (kind if not pdf: document, slides, form, photo, video_file), ft (file format if not pdf — the Format
//   facet: doc, slides, form, image, video, file), co (collection codes), x (extra search words: file name, the other
//   language editions' titles), ls (languages of all its editions, when 2+: the language facet), vs ([[lang, url], …]
//   links to each language edition, this page's first),
//   pn (a committee file's panel number: the Panel facet; its name in the top-level `panels`),
//   pin (one of the committee's pinned flyers — config/site.yml drive.pinned_flyers — its place from 1: "Pinned", and
//   first whenever the list shows flyers only), wd (a deck's web presentation: /orientation/?present=<wd>),
//   op (round 50: an old price sheet — extra.old_prices, the day the newest prices apply: "Earlier prices", listed last).
// Top level beside them: lang, count, updated (the data's time) and h — the list's content version (round 41b): the page names
// the one it was built with (lib-config `list`, the libIndexStamp filter), asks for it (?v=<h>) and draws an older one only
// when that cannot be had, with a line that says so (one without `h`, from before: never).
// Built by the libIndexJson filter in eleventy/filters/library.js (with `site` and `presentations`: the pins and the
// decks, as the page's own cards).
export default class LibraryIndex {
  data() {
    return {
      pagination: { data: "languages", size: 1, alias: "lang" },
      permalink: (data) => (data.lang === "en" ? "/library-index.json" : `/${data.lang}/library-index.json`),
      eleventyExcludeFromCollections: true,
      layout: null,
    };
  }

  render(data) {
    return this.libIndexJson(data.db, data.lang, data.site, data.presentations);
  }
}
