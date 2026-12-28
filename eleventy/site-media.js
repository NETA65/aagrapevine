// The committee's own videos and audio (config/site.yml site.media), STREAMED from the committee's shared Drive
// folder booth/Media/ — the original files, never copied into the website or re-encoded.
//
// One helper for every place that plays them: /about/#videos and /gvr/ (about_videos[].media), the booth display,
// and the presentations (a `video` / `audio` slide's `media:`). Nothing here reads the network: the Drive answers
// the browser directly.
//
//   siteMedia(site.media, key, lang?) → {
//     key, kind ("video" | "audio"), lang, pub, seconds, width, height, burnedIn, mb (the file's size in MB, or 0:
//             the pages say it while Data saver is on — the original quality is a big download on a phone),
//     title, credit, issue  (the page language's text — `lang` — else the other one),
//     src     the stream:  https://drive.usercontent.google.com/download?id=<id>&export=download&confirm=t
//             (Drive answers byte ranges — 206, Accept-Ranges, video/mp4 or audio/mpeg, CORS * — so a <video> or
//             <audio> starts at once and seeks; checked 2026-11-28 on all three files, the 108.7 MB one included:
//             with confirm=t there is no "can't scan for viruses" page),
//     embed   Google Drive's OWN player for the file (https://drive.google.com/file/d/<id>/preview), for an <iframe>:
//             the way the site plays the file since 2026-11-29 (the owner's decision). Drive refuses `src` to a
//             <video>/<audio> on another site — drive.usercontent.google.com answers 403 text/html to every request
//             with Sec-Fetch-Site: cross-site, which browsers send for media on our pages (Chrome: ERR_BLOCKED_BY_ORB)
//             — while its /preview page may be framed by any site and streams the file (videoplayback, up to 1080p),
//     view    the file's Drive page (https://drive.google.com/file/d/<id>/view): "Open in Google Drive",
//     youtube the YouTube id when there is one ("Watch on YouTube"), youtubeUrl,
//     poster  a site path (/assets/img/media/…), captions [{ lang, label, src, automatic }]
//   } — or null for a key that isn't there, or an entry without a usable Drive id or kind.
//   allSiteMedia(site.media, lang?) → the same for every usable entry, in the file's order.
//   siteMediaKeyByDrive(site.media) → Map(Drive id → key) of the usable entries: the booth display tells its
//             folder's copy of one of these files by it (one slide per video, its words from site.media), and
//             scripts/build/booth-media.mjs never downloads them (its own tiny reader of config/site.yml,
//             booth-media-core.mjs streamOnlyIds, finds the same ids)
//   onBase(path, base) → a site path ("/assets/img/media/x.webp") under the site's base path ("/aagrapevine/…"):
//             for the files the HTML base plugin does not rewrite (the booth's show file /about/booth.json)
//   driveStreamUrl(id) / driveViewUrl(id) / driveEmbedUrl(id) → the Drive addresses for an id.
//
// A Drive id is 20 or more of A–Z a–z 0–9 _ - (the long part of drive.google.com/file/d/<id>/view).
// THE RULE (the owner, November 2026: "do not put the audio file on github but rather play it directly from google
// share"): these files are never committed, never downloaded by the build, never published with the site and never
// saved for offline — pages and the booth play them from the Drive share only (preload="none" on the pages: nothing
// is fetched until Play).

const ID = /^[A-Za-z0-9_-]{20,}$/;
const KINDS = new Set(["video", "audio"]);

export const driveStreamUrl = (id) => `https://drive.usercontent.google.com/download?id=${encodeURIComponent(id)}&export=download&confirm=t`;
export const driveViewUrl = (id) => `https://drive.google.com/file/d/${encodeURIComponent(id)}/view`;
export const driveEmbedUrl = (id) => `https://drive.google.com/file/d/${encodeURIComponent(id)}/preview`;

/** A text given as { en, es } or as one string: the `lang` one, else the other language's, else "". */
function pick(v, lang) {
  if (v == null) return "";
  if (typeof v !== "object") return String(v);
  const other = lang === "es" ? "en" : "es";
  return String(v[lang] ?? v[other] ?? "");
}

export function siteMedia(media, key, lang = "en") {
  const m = media && typeof media === "object" ? media[key] : null;
  if (!m || typeof m !== "object") return null;
  const id = String(m.drive || "").trim();
  const kind = String(m.kind || "").trim();
  if (!ID.test(id) || !KINDS.has(kind)) return null;
  const yt = String(m.youtube || "").trim();
  const num = (x) => (Number.isFinite(Number(x)) && Number(x) > 0 ? Number(x) : 0);
  return {
    key,
    kind,
    lang: m.lang === "es" ? "es" : "en",
    pub: ["gv", "lv"].includes(m.pub) ? m.pub : "",
    seconds: num(m.seconds),
    width: num(m.width),
    height: num(m.height),
    burnedIn: m.burned_in ? String(m.burned_in) : "",
    mb: num(m.mb),
    title: pick(m.title, lang),
    credit: pick(m.credit, lang),
    issue: pick(m.issue, lang),
    drive: id,
    src: driveStreamUrl(id),
    view: driveViewUrl(id),
    embed: driveEmbedUrl(id),
    youtube: yt,
    youtubeUrl: yt ? `https://www.youtube.com/watch?v=${encodeURIComponent(yt)}` : "",
    poster: String(m.poster || ""),
    captions: (Array.isArray(m.captions) ? m.captions : [])
      .filter((c) => c && c.src && c.lang)
      .map((c) => ({ lang: String(c.lang), label: String(c.label || c.lang), src: String(c.src), automatic: !!c.automatic })),
  };
}

export function allSiteMedia(media, lang = "en") {
  if (!media || typeof media !== "object") return [];
  return Object.keys(media).map((k) => siteMedia(media, k, lang)).filter(Boolean);
}

export function siteMediaKeyByDrive(media) {
  return new Map(allSiteMedia(media).map((m) => [m.drive, m.key]));
}

export function onBase(p, base = "/") {
  const s = String(p || "");
  if (!s.startsWith("/") || s.startsWith("//")) return s;
  const b = String(base || "/").replace(/\/*$/, "/");
  return b + s.replace(/^\/+/, "");
}
