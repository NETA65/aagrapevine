"""The service worker's BEHAVIOUR ("works with a weak signal"): /sw.js is built from src/pages/sw.11ty.js
+ src/_includes/pwa/sw-core.js and run in Node.js against a pretend network and pretend caches.

  * install    — the app shell and both offline pages are kept; a missing required file (the CSS, the
                 scripts, an offline page) makes the install fail so the browser tries again; a missing
                 optional file does not (a font, install-core.js — the "Install as an app" rules).
  * activate   — old versions' gvlv-* caches go; visitors' pages, saved pages, the booth display's copy and
                 other sites' caches stay; the page open during a first visit is kept WITH its own styles and
                 scripts — after activation, in the background (class Updates: "Reload" after an update never
                 waits for the open tabs; a tab whose page never answers is given up in time).
  * pages      — online: the page from the site (kept for later); offline, a server error or no answer
                 in time: the kept copy (and pwa.js is told it is a copy); no copy: the offline page in
                 the address's language; GitHub Pages' 404 passes through and is never kept; an old
                 address's forwarding page is kept (it still forwards offline), marked so the offline page
                 doesn't list it; an address without its last slash ("…/es") is the same page offline.
  * circles    — (round 41b) kept forwarding pages that lead to each other (an address that turned around: /documents/ →
                 /portfolio/ before round 41, /portfolio/ → /documents/ since) never answer round and round: the older
                 copy goes, the page or the offline page answers; a new version takes them apart as it installs,
                 before it fetches its own files (class Circles).
  * stand-in   — the offline pages follow the daily content, which brings no new worker: a page opened
                 online brings the one in its language up to date once a day; /offline/ opened online
                 replaces it at once (fetched once).
  * files      — the site's own GET requests only (other sites — the Drive streams of the committee's own videos and sound
                 that About, /gvr/, the booth and the presentations play too —, POST, byte ranges, the worker, the
                 manifest and the build note are never touched); styles/images/JSON work offline once seen.
  * versions of an index — (round 41b) the Documents page's list is asked for by its content version (?v=): a weak signal
                 waits for it unless that very copy is kept, offline any kept copy answers, one copy at a time (class
                 VersionedIndex). That list only: the Texas writers archive, asked for with a ?v= too, has its one copy
                 under the address without it — where "Save key pages for offline" puts it —, which answers after 6 s.
  * Save       — "Save key pages for offline" keeps the visitor's pages in their language, this month's
                 toolkit page when there is one, and reports progress and what failed.
  * the booth  — the booth display's offline copy (gvlv-booth-v1, class Booth): BOOTH_SAVE saves the About
                 page like a key page and the booth's files (the show always fetched again, kept photos and
                 videos not), with progress after each file — and while a big one downloads, or while the
                 save waits its turn —, the failed ones (at most 20 listed), prune (once the show is saved
                 fresh), a stop in time ("more"), on a full device and when BOOTH_CLEAR comes, a broken
                 download tried once more, one save at a time; BOOTH_STATUS counts;
                 BOOTH_CLEAR removes the copy. Its photos and videos answer from the copy, in the parts a
                 media player asks for (206 / 416 — "Range: bytes=a-b, a-, -n"); a file not saved goes to
                 the network with its range and is never kept; the show (/about/booth.json) is network
                 first, then the booth's copy, then the data cache's.
  * fresh      — saved pages not opened for a week are fetched again once a page opened online shows there
                 is a signal — and says Data saver is off (HOW_SERVED; else the browser's Save-Data / 2G):
                 one at a time, the first that fails ends the round, at most every 6 hours; a page gone (404),
                 or one whose new styles and scripts did not all come, keeps its copy; a save stops a running
                 round and none runs beside it; a page removed meanwhile stays removed (class Updates).
  * versions   — a page kept (opened, not saved) keeps its own area stylesheet offline after new versions:
                 the old static cache's stylesheets go on into the new one (class Updates) — and, since round 38b, its
                 own scripts after an update, and a page kept while the new version waited its new ones: the old
                 caches' scripts of their own version (and of the new one) go on for one update; further only while a
                 kept copy names that version (x-gvlv-version), at most 3 copies of one file (the newest); never
                 another project's or site's; the static cache's cap holds; a script a kept page shares with a saved
                 page (it came from the saved pages' cache) goes into the static cache, not away, when the saved
                 pages are saved again under the new version, while a kept copy names its version.
  * the page   — pwa.js's side, run against a pretend page and worker: "Save key pages" gives up only
                 after 45 s without news from the worker (a weak signal saves slowly, not never), ignores
                 what a save it gave up on still says (a worker ready only by then gets no SAVE) and saves
                 again when asked, and asks the browser to keep the pages (navigator.storage.persist: its
                 answer joins the result line, or follows it when it comes late — with what helps on this
                 device: an iPhone's installed app keeps its own copy); each page tells the worker whether
                 Data saver is on (HOW_SERVED); "Reload" applies a new
                 version — or, applied already in another tab, just reloads; while the story recorder makes a
                 take or has one not saved yet, the "Updated" notice and its screen-reader line wait (said once it
                 shows, once per new version) and a "Reload" tapped just before never reloads under the take;
                 a YouTube preview is told to
                 keep youtube-nocookie.com before it starts (a click, Enter or Space) — and the preview the build
                 ships (node_modules/lite-youtube-embed) still reads that switch (class ShippedPlayer: 0.4 does
                 not; held on 0.3.x).

Skipped without Node.js (tests/nodejs.py). The page-level checks (the panel, the banner) are in the
browser QA scripts; the static contract checks are in tests/test_pwa.py.

    python -m unittest tests.test_pwa_worker -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

# The pretend world each worker script below starts with: /sw.js built for "/aagrapevine/", world() → a fresh
# worker with its own pretend network and caches. (Several scripts, not one: Node gets each on its command line,
# which Windows caps at 32 767 characters — so class Updates runs two, UPDATE_JS and CARRY_JS.)
HARNESS_JS = r"""
import vm from "node:vm";
const SW = await imp("src/pages/sw.11ty.js");
const ORIGIN = "https://example.test";
const B = "/aagrapevine/";
const build = (version) => SW.render({
  build: { version },
  collections: { all: ["/", "/meetings/", "/monthly/", "/contribute/", "/shop/", "/accessibility/", "/orientation/",
                       "/orientation/magazines/"].map((url) => ({ url })) },
  orientation: { lessons: [{ id: "magazines" }] },
});
const code = build("t1");

const html = (title, extra = "") => `<!doctype html><html><head><title>${title}</title>` +
  `<link rel="stylesheet" href="${B}assets/css/main.css?v=t1"><script src="${B}assets/js/app.js?v=t1"></script></head><body>${extra}</body></html>`;
const marker = (res) => (res && res.body ? (/<body>(.*?)<\/body>/.exec(res.body) || [])[1] : res);   // which page answered

// world({ v, store }): another version of the worker (v: "t2" …) on the same device — the caches `store` of an earlier one
function world({ v = "t1", store: kept = null } = {}) {
  const store = kept || new Map();
  // absolute URL → { status, body, ct, ranges (answers "Range: bytes=a-b" with 206), takes (ms the clock moves on
  // before it arrives), chunks + gap (a body arriving in parts, the clock moving on `gap` ms between them),
  // breaksOnce (the first download breaks off), wait (a promise: no answer before it resolves) }
  // | "offline" | "hang" (never answers — until let go: AbortSignal)
  const net = new Map();
  const fetched = [];
  const log = [];                 // every fetch: { url, range, cache } (the Range header and cache mode it was asked with)
  const order = [];               // "<tag>:<type>" of the answers to messages sent with a tag, in the order they came
  const hooks = {};               // hooks.onFetch(url): called as each fetch starts
  const intervals = new Map();    // the worker's setInterval timers (id → { fn, ms }): a test runs them by hand
  let intervalId = 0;
  let fast = false;
  const handlers = {};
  const make = (url, status, body, headers) => {
    const res = new Response(body, { status, headers });
    Object.defineProperty(res, "type", { value: "basic" });
    Object.defineProperty(res, "url", { value: url });
    return res;
  };
  class FakeCache {
    constructor() { this.m = new Map(); this.room = Infinity; }   // room: puts left before the device is full
    key(r) { return typeof r === "string" ? new URL(r, ORIGIN).href : r.url; }
    async put(r, res) {
      if (this.room <= 0) throw new DOMException("The quota has been exceeded.", "QuotaExceededError");
      this.room -= 1;
      const k = this.key(r); const body = await res.arrayBuffer(); this.m.delete(k); this.m.set(k, { body, status: res.status, headers: [...res.headers] });
    }
    async match(r, o = {}) {
      const k = this.key(r);
      if (this.m.has(k)) { const e = this.m.get(k); return make(k, e.status, e.body, e.headers); }
      if (o.ignoreSearch) for (const [kk, e] of this.m) if (kk.split("?")[0] === k.split("?")[0]) return make(kk, e.status, e.body, e.headers);
      return undefined;
    }
    async delete(r) { return this.m.delete(this.key(r)); }
    async keys() { return [...this.m.keys()].map((u) => new Request(u)); }
    async matchAll() { return [...this.m].map(([k, e]) => make(k, e.status, e.body, e.headers)); }
  }
  const caches = {
    async open(n) { if (!store.has(n)) store.set(n, new FakeCache()); return store.get(n); },
    async keys() { return [...store.keys()]; },
    async delete(n) { return store.delete(n); },
    async has(n) { return store.has(n); },
    async match(r, o) { for (const c of store.values()) { const hit = await c.match(r, o); if (hit) return hit; } return undefined; },
  };
  async function fetch(input, init = {}) {
    const url = new URL(typeof input === "string" ? input : input.url, ORIGIN).href;
    fetched.push(url);
    const asked = new Headers(typeof input === "string" ? init.headers : input.headers);
    log.push({ url, range: asked.get("range"), cache: init.cache || (typeof input === "string" ? "default" : input.cache) });
    if (hooks.onFetch) hooks.onFetch(url);
    const spec = net.has(url) ? net.get(url) : "offline";
    if (spec === "offline") throw new TypeError("Failed to fetch");
    if (spec === "hang") {
      const signal = init.signal || (typeof input === "string" ? null : input.signal);
      return new Promise((resolve, reject) => {
        if (signal) signal.addEventListener("abort", () => reject(new DOMException("The operation was aborted.", "AbortError")));
      });
    }
    if (spec.wait) await spec.wait;
    if (spec.takes) ctx.__skew += spec.takes;
    const headers = { "content-type": spec.ct || "text/html; charset=utf-8", date: new Date().toUTCString() };
    if (spec.breaksOnce && !spec.broke) {                          // the first download breaks off after 100 bytes
      spec.broke = true;
      let sent = false;
      return make(url, 200, new ReadableStream({
        pull(c) { if (sent) c.error(new TypeError("network error")); else { sent = true; c.enqueue(new TextEncoder().encode(String(spec.body).slice(0, 100))); } },
      }), headers);
    }
    if (spec.chunks) {
      let i = 0;
      const enc = new TextEncoder();
      return make(url, spec.status || 200, new ReadableStream({
        pull(c) {
          if (i >= spec.chunks.length) { c.close(); return; }
          if (i > 0) ctx.__skew += spec.gap || 0;
          c.enqueue(enc.encode(spec.chunks[i++]));
        },
      }), headers);
    }
    const r = /^bytes=(\d+)-(\d*)$/.exec(asked.get("range") || "");
    if (spec.ranges && r) {
      const body = String(spec.body ?? ""), a = Number(r[1]), b = r[2] ? Math.min(Number(r[2]), body.length - 1) : body.length - 1;
      return make(url, 206, body.slice(a, b + 1), { ...headers, "content-range": `bytes ${a}-${b}/${body.length}` });
    }
    return make(url, spec.status || 200, spec.body ?? "", headers);
  }
  let skipped = false;
  const wins = [];                // the tabs open while the worker starts (a first visit)
  const self = {
    addEventListener: (t, fn) => { handlers[t] = fn; },
    location: { origin: ORIGIN },
    navigator: {},                // (a test sets navigator.connection: the browser's own data saver, 2G)
    registration: {},
    clients: { claim: async () => {}, matchAll: async () => wins.slice() },
    skipWaiting: () => { skipped = true; },
  };
  // In a worker a relative address is read against the worker's own; Node's Request needs it whole.
  class WorkerRequest extends Request {
    constructor(input, init) { super(typeof input === "string" ? new URL(input, ORIGIN).href : input, init); }
  }
  const ctx = vm.createContext({
    self, caches, fetch, Request: WorkerRequest, Response, Headers, URL, console, TransformStream, AbortController,
    // (fast: every timer at once; a number: only the timers of up to that many ms — the longer ones keep real time)
    setTimeout: (fn, ms, ...a) => (fast === true || (typeof fast === "number" && ms <= fast) ? (queueMicrotask(() => fn(...a)), 0) : setTimeout(fn, ms, ...a)),
    clearTimeout: (t) => { if (t) clearTimeout(t); },
    setInterval: (fn, ms) => { intervalId += 1; intervals.set(intervalId, { fn, ms }); return intervalId; },
    clearInterval: (id) => { intervals.delete(id); },
  });
  // the worker's clock (Date.now) runs __skew ms ahead: a download that "takes" minutes moves it on
  ctx.__skew = 0;
  vm.runInContext("{ const now = Date.now; Date.now = () => now() + __skew; }", ctx);
  vm.runInContext(v === "t1" ? code : build(v), ctx);
  const CONFIG = vm.runInContext("CONFIG", ctx);
  const until = async (waits) => { let n = -1; while (n !== waits.length) { n = waits.length; await Promise.allSettled(waits.slice()); } };

  return {
    CONFIG, store, net, fetched, log, order, hooks, intervals, handlers, wins, self,
    set fast(v) { fast = v; },
    get skipped() { return skipped; },
    cache: (name) => caches.open(name),
    page: (path, spec) => net.set(ORIGIN + path, spec),
    async lifecycle(type) {
      const waits = [];
      handlers[type]({ waitUntil: (p) => waits.push(p) });
      await until(waits);
      return (await Promise.allSettled(waits)).map((x) => x.status);
    },
    async request(path, { navigate = false, method = "GET", headers = {}, settle = true } = {}) {
      const req = new Request(new URL(path, ORIGIN).href, { method, headers });
      if (navigate) Object.defineProperty(req, "mode", { value: "navigate" });
      const waits = [];
      let answer = null;
      handlers.fetch({ request: req, clientId: "", resultingClientId: "tab-1", respondWith: (p) => { answer = p; }, waitUntil: (p) => waits.push(p) });
      if (!answer) return null;
      let res;
      try { res = await answer; } catch (e) { return { error: String(e && e.message || e) }; }
      if (settle) await until(waits);
      return { status: res.status, body: await res.text(), saved: res.headers.get("x-gvlv-saved"), title: res.headers.get("x-gvlv-title"),
               headers: Object.fromEntries(res.headers) };
    },
    async message(data) {
      const replies = [];
      const waits = [];
      handlers.message({ data, ports: [{ postMessage: (m) => replies.push(m) }], source: { id: "tab-1", postMessage: (m) => replies.push(m) },
                         waitUntil: (p) => waits.push(p) });
      await until(waits);
      return replies;
    },
    // a message whose answers aren't waited for: { replies (as they come), settled (once its work is done) };
    // tag: its answers are also noted in `order`; port: false — no MessageChannel port (answers go to event.source)
    send(data, tag = "", { port = true } = {}) {
      const replies = [];
      const waits = [];
      const got = (m) => { replies.push(m); if (tag) order.push(tag + ":" + m.type); };
      handlers.message({ data, ports: port ? [{ postMessage: got }] : [], source: { id: "tab-1", postMessage: got }, waitUntil: (p) => waits.push(p) });
      return { replies, settled: until(waits) };
    },
    async keys(name) { return store.has(name) ? [...store.get(name).m.keys()] : null; },
    // the open tabs being kept after activation (keepOpenTabs), done
    settled: () => Promise.resolve(vm.runInContext("settling", ctx)),
    // the worker's clock moves on
    skew(ms) { ctx.__skew += ms; },
    // a line run inside the worker (a test watching one of its functions)
    run: (src) => vm.runInContext(src, ctx),
  };
}

function shellOnline(w) {
  for (const u of w.CONFIG.shell) {
    const offline = u === w.CONFIG.offline.en || u === w.CONFIG.offline.es;
    w.net.set(ORIGIN + u, offline ? { body: html(u.includes("/es/") ? "Sin conexión" : "Offline", u.includes("/es/") ? "OFFLINE-ES" : "OFFLINE-EN") }
                                  : { body: "/* " + u + " */", ct: /\.css/.test(u) ? "text/css" : /\.js/.test(u) ? "text/javascript" : "application/octet-stream" });
  }
}
const R = {};
"""

WORLD_JS = HARNESS_JS + r"""
/* ---------------- install / activate ---------------- */
{
  const w = world();
  shellOnline(w);
  w.net.set(ORIGIN + B + "assets/fonts/fraunces-latin-opsz-normal.woff2", { status: 404, body: "" });   // an optional file is missing
  R.config = { base: w.CONFIG.base, save: w.CONFIG.save, required: w.CONFIG.required, offline: w.CONFIG.offline, shell: w.CONFIG.shell,
               booth: w.CONFIG.booth };
  R.install = await w.lifecycle("install");

  const nc = world();                                                                                   // install-core.js is missing:
  shellOnline(nc);                                                                                      // pwa.js falls back to links to the steps
  R.coreUrl = nc.CONFIG.shell.find((u) => u.includes("assets/js/install-core.js")) || "";
  nc.net.set(ORIGIN + R.coreUrl, { status: 404, body: "" });
  R.installNoCore = await nc.lifecycle("install");
  R.shellNoCore = await nc.keys("gvlv-shell-t1");
  R.shell = await w.keys("gvlv-shell-t1");
  const off = await w.store.get("gvlv-shell-t1").match(ORIGIN + w.CONFIG.offline.es);
  R.offlineStamped = !!(off && off.headers.get("x-gvlv-saved"));
  R.skippedOnInstall = w.skipped;

  const bad = world();
  shellOnline(bad);
  bad.net.set(ORIGIN + bad.CONFIG.required[0], { status: 404, body: "" });                              // the CSS is missing
  R.installBad = await bad.lifecycle("install");

  for (const n of ["gvlv-shell-t0", "gvlv-static-t0", "gvlv-pages-v1", "gvlv-saved-v1", "gvlv-img-v1", "gvlv-booth-v1", "someone-else"]) await w.store.set(n, new (w.store.get("gvlv-shell-t1").constructor)());
  R.activate = await w.lifecycle("activate");
  R.cachesAfter = [...w.store.keys()].sort();

  /* ---------------- pages ---------------- */
  w.page(B + "meetings/", { body: html("Meetings &amp; more", "ONLINE") });
  R.online = await w.request(B + "meetings/", { navigate: true });
  R.kept = await w.keys("gvlv-pages-v1");
  const copy = await w.store.get("gvlv-pages-v1").match(ORIGIN + B + "meetings/");
  R.keptTitle = copy && decodeURIComponent(copy.headers.get("x-gvlv-title") || "");
  R.howServedOnline = (await w.message({ type: "HOW_SERVED" }))[0];

  w.net.delete(ORIGIN + B + "meetings/");                                                                // the signal is gone
  R.offlineCopy = await w.request(B + "meetings/", { navigate: true });
  R.howServedCopy = (await w.message({ type: "HOW_SERVED" }))[0];
  R.offlineEs = await w.request(B + "es/shop/", { navigate: true });
  R.offlineEn = await w.request(B + "shop/", { navigate: true });

  // an old address's forwarding page (a meta refresh): kept like any page, and marked
  w.page(B + "meeting/", { body: `<!doctype html><html lang="en"><head><meta charset="utf-8"><script>location.replace("${B}meetings/");</script>` +
    `<meta http-equiv="refresh" content="0; url=${B}meetings/"><title>Meetings</title></head><body>MOVED</body></html>` });
  await w.request(B + "meeting/", { navigate: true });
  const fwd = await w.store.get("gvlv-pages-v1").match(ORIGIN + B + "meeting/");
  R.moved = { forwarding: fwd ? fwd.headers.get("x-gvlv-moved") : "not kept", page: copy.headers.get("x-gvlv-moved") };
  w.net.delete(ORIGIN + B + "meeting/");
  R.movedOffline = await w.request(B + "meeting/", { navigate: true });

  w.page(B + "meetings/", { status: 503, body: "Server trouble" });
  R.serverError = await w.request(B + "meetings/", { navigate: true });
  w.page(B + "nope/", { status: 404, body: html("Page not found", "404") });
  R.notFound = await w.request(B + "nope/", { navigate: true });
  R.keptAfter404 = await w.keys("gvlv-pages-v1");

  w.page(B + "meetings/", "hang");                                                                        // a weak signal: no answer in time
  w.fast = true;
  R.slow = await w.request(B + "meetings/", { navigate: true, settle: false });
  w.fast = false;
  // a connection that hangs (signal bars, no data) and a page never saved: the offline page in the address's language once
  // NAV_GIVEUP has passed, not a blank screen for as long as the phone waits — and the page, when it does come, is kept,
  // so "Try again" finds it (the worker's timers run at once here; the page comes a moment after the answer)
  let late;
  w.page(B + "es/orientation/", { body: html("Orientación", "LATE"), wait: new Promise((r) => { late = r; }) });
  w.fast = true;
  setTimeout(() => late(), 30);
  R.hangNew = await w.request(B + "es/orientation/", { navigate: true });
  w.fast = false;
  R.hangNewKept = (await w.keys("gvlv-pages-v1")).includes(ORIGIN + B + "es/orientation/");
  // …but a page never saved that comes after the 4 s and before NAV_GIVEUP is shown itself, not the offline page
  // (the 4 s timer runs at once here, the give-up timer on the real clock; the page comes a moment later)
  let later;
  w.page(B + "es/contribute/", { body: html("Contribuir", "LATER"), wait: new Promise((r) => { later = r; }) });
  w.fast = 4000;
  setTimeout(() => later(), 30);
  R.lateNew = await w.request(B + "es/contribute/", { navigate: true });
  w.fast = false;

  /* ---------------- other requests ---------------- */
  R.untouched = {
    otherSite: await w.request("https://www.aagrapevine.org/store", { navigate: true }),
    // (round 39) the committee's own videos and sound, streamed from its Drive share by About, /gvr/ and the booth:
    // a player's byte ranges and a plain request alike — never answered, never kept
    driveStream: await w.request("https://drive.usercontent.google.com/download?id=1Q-44DGXePyyKnfrmivYMWDA87VgvBY-g&export=download&confirm=t",
                                 { headers: { range: "bytes=0-" } }),
    driveWhole: await w.request("https://drive.usercontent.google.com/download?id=1I0pa8oucU7snsQoTgNCehJLFvfBIszlI&export=download&confirm=t"),
    otherProject: await w.request("/another-project/", { navigate: true }),
    post: await w.request(B + "search.json", { method: "POST" }),
    range: await w.request(B + "assets/audio/x.mp3", { headers: { range: "bytes=0-" } }),
    // the committee's videos and recordings, streamed from its Drive (the presentations' video and audio slides,
    // config/site.yml site.media): another site's — never kept, in parts or whole
    driveStream: await w.request("https://drive.usercontent.google.com/download?id=1Q-44DGXePyyKnfrmivYMWDA87VgvBY-g&export=download&confirm=t",
      { headers: { range: "bytes=0-" } }),
    driveWhole: await w.request("https://drive.usercontent.google.com/download?id=1I0pa8oucU7snsQoTgNCehJLFvfBIszlI&export=download&confirm=t"),
    // …and the captions beside a video: a file of the site the worker passes on as it is
    captions: await w.request(B + "assets/captions/gv-twelfth-step-tools.en.vtt"),
    worker: await w.request(B + "sw.js"),
    manifest: await w.request(B + "manifest.webmanifest"),
    feed: await w.request(B + "feed.xml"),
    buildNote: await w.request(B + "build.json?booth=3"),       // the booth display's "are we online?" check
  };
  R.cssOffline = await w.request(w.CONFIG.required[0]);                                                  // from the app shell
  w.page(B + "assets/img/cover.webp", { body: "IMG", ct: "image/webp" });
  R.imgOnline = await w.request(B + "assets/img/cover.webp");
  w.net.delete(ORIGIN + B + "assets/img/cover.webp");
  R.imgOffline = await w.request(B + "assets/img/cover.webp");
  R.imgNever = await w.request(B + "assets/img/never-seen.webp");
  w.page(B + "search-index.json?x=1", { body: '{"v":1}', ct: "application/json" });
  R.jsonOnline = await w.request(B + "search-index.json?x=1");
  w.net.delete(ORIGIN + B + "search-index.json?x=1");
  R.jsonOffline = await w.request(B + "search-index.json?x=2");
  // the live vine in the hero (round 56): the .json with its parts' places goes with the picture they are on — fixed, by its ?v=
  const parts = B + "assets/img/hero/live-wide.json?v=a1";
  w.page(parts, { body: "PARTS", ct: "application/json" });
  R.parts = [(await w.request(parts)).body];
  w.page(parts, { body: "ASKED AGAIN", ct: "application/json" });
  R.parts.push((await w.request(parts)).body);
  R.partsKept = [(await w.keys("gvlv-static-" + w.CONFIG.version)).includes(ORIGIN + parts), (await w.keys("gvlv-data-v1")).some((k) => k.includes("live-wide"))];
  // … and offline another version's stands in for neither (they would not fit together: the still picture stays), as it does for a script
  const other = B + "assets/js/other.js?v=a1";
  w.page(other, { body: "OTHER", ct: "text/javascript" }); await w.request(other);
  for (const u of [parts, other]) w.net.delete(ORIGIN + u);
  R.partsOther = [];
  for (const u of [parts, other]) R.partsOther.push((await Promise.resolve(w.request(u.replace("a1", "b2"))).catch(() => null))?.body ?? null);

  /* ---------------- a first visit: the open page is kept with its own files; then the signal goes ---------------- */
  const f = world();
  shellOnline(f);
  await f.lifecycle("install");
  const own = [B + "assets/js/home.js?v=t1", B + "assets/vendor/lite-yt-embed.css?v=t1"];
  f.page(B, { body: html("Home", `<script src="${own[0]}" defer></script><link rel="stylesheet" href="${own[1]}">FIRST`) });
  f.page(own[0], { body: "/* home */", ct: "text/javascript" });
  f.page(own[1], { body: "/* lyt */", ct: "text/css" });
  f.wins.push({ url: ORIGIN + B });
  R.firstActivate = await f.lifecycle("activate");
  await f.settled();                                                                                     // (kept after activation)
  for (const u of [B, ...own]) f.net.delete(ORIGIN + u);
  R.firstVisit = { page: await f.request(B, { navigate: true }), js: await f.request(own[0]), css: await f.request(own[1]) };

  /* ---------------- "Save key pages for offline" (Spanish) ---------------- */
  const s = world();
  shellOnline(s);
  await s.lifecycle("install");
  const pages = s.CONFIG.save.filter((p) => !p.includes("{month}"));
  for (const p of pages) s.page(B + "es/" + p, { body: html("ES " + (p || "inicio")) });
  s.page(B + "es/contribute/", "offline");                                                               // one page can't be reached
  const before = s.fetched.length;
  R.saveReplies = await s.message({ type: "SAVE", lang: "es" });
  R.saved = (await s.keys("gvlv-saved-v1")) || [];
  R.savePages = pages;
  R.saveFetchedEnglish = s.fetched.slice(before).some((u) => u.startsWith(ORIGIN + B) && !u.startsWith(ORIGIN + B + "es/") && !u.includes("/assets/"));

  /* ---------------- the stand-in follows the daily content (a content-only deploy: the same worker) ---------------- */
  const o = world();
  shellOnline(o);
  await o.lifecycle("install");
  const EN = ORIGIN + o.CONFIG.offline.en, ES = ORIGIN + o.CONFIG.offline.es;
  const n = (u) => o.fetched.filter((x) => x === u).length;
  const age = (u, hours) => {                                                                            // the copy was stamped that long ago
    const e = o.store.get("gvlv-shell-t1").m.get(u);
    e.headers = e.headers.map(([k, v]) => [k, k === "x-gvlv-saved" ? new Date(Date.now() - hours * 3600e3).toISOString() : v]);
  };
  const standIn = async (path) => marker(await o.request(path, { navigate: true }));                    // a page not saved, no signal for it
  o.net.set(EN, { body: html("Offline", "EN-NEW-ID") });                                                 // the next day's sync: a new meeting ID
  o.net.set(ES, { body: html("Sin conexión", "ES-NEW-ID") });
  for (const p of ["meetings/", "contribute/", "es/meetings/"]) o.page(B + p, { body: html(p) });
  await o.request(B + "meetings/", { navigate: true });
  R.standIn = { sameDay: { fetched: n(EN), shown: await standIn(B + "shop/") } };
  age(EN, 25); age(ES, 25);
  await o.request(B + "meetings/", { navigate: true });
  R.standIn.nextDay = { fetchedEn: n(EN), fetchedEs: n(ES), en: await standIn(B + "shop/"), es: await standIn(B + "es/shop/") };
  await o.request(B + "es/meetings/", { navigate: true });
  R.standIn.spanishPage = { fetchedEs: n(ES), es: await standIn(B + "es/shop/") };
  age(EN, 25);
  let was = n(EN);
  await Promise.all([o.request(B + "meetings/", { navigate: true }), o.request(B + "contribute/", { navigate: true })]);
  R.standIn.twoPagesAtOnce = n(EN) - was;
  // /offline/ itself opened online: its answer is the new copy — a day-old copy or not, and fetched once
  o.net.set(EN, { body: html("Offline", "EN-OPENED") });
  age(EN, 25);
  was = n(EN);
  await o.request(B + "offline/", { navigate: true });
  R.standIn.opened = { fetched: n(EN) - was, shown: await standIn(B + "shop/") };
  o.net.set(EN + "?from=menu", { body: html("Offline", "EN-OPENED-AGAIN") });
  await o.request(B + "offline/?from=menu", { navigate: true });
  R.standIn.openedAgain = await standIn(B + "shop/");
  const kept = await o.store.get("gvlv-shell-t1").match(EN);
  R.standIn.stamped = !!(kept && kept.headers.get("x-gvlv-saved"));
  R.standIn.inPages = ((await o.keys("gvlv-pages-v1")) || []).filter((u) => u.includes("/offline/"));

  /* ---------------- an address without its last slash (typed, or printed: the Spanish poster's …/aagrapevine/es) ---------------- */
  const ns = world();
  shellOnline(ns);
  await ns.lifecycle("install");
  for (const [p, m] of [["meetings/", "EN-MEETINGS"], ["es/meetings/", "ES-MEETINGS"]]) {
    ns.page(B + p, { body: html(p, m) });
    await ns.request(B + p, { navigate: true });
    ns.net.delete(ORIGIN + B + p);                                                                        // then the signal goes
  }
  const at = async (path) => marker(await ns.request(path, { navigate: true }));
  R.noSlash = { es: await at(B + "es"), esMeetings: await at(B + "es/meetings"), meetings: await at(B + "meetings"),
                esShop: await at(B + "es/shop"), shop: await at(B + "shop") };
  ns.page(B + "es/", { body: html("Inicio", "ES-HOME") });
  await ns.request(B + "es/", { navigate: true });
  ns.net.delete(ORIGIN + B + "es/");
  R.noSlash.esKept = await at(B + "es");
  R.noSlash.kept = ((await ns.keys("gvlv-pages-v1")) || []).map((u) => u.slice(ORIGIN.length)).sort();
}
out(R);
"""

# A new version taking over, and the saved pages kept fresh: their own worlds, same harness.
UPDATE_JS = HARNESS_JS + r"""
const kept = async (w, p) => ((await w.keys("gvlv-pages-v1")) || []).includes(ORIGIN + B + p);
// a page opened online, then its script's word as it loads (pwa.js HOW_SERVED — saver: Data saver on; null: an older
// script, which says nothing about it): what starts a round over the saved pages
const opened = async (w, path, saver = false) => {
  await w.request(path, { navigate: true });
  return w.message(saver === null ? { type: "HOW_SERVED" } : { type: "HOW_SERVED", saver });
};
const rel = (u) => u.slice(ORIGIN.length + B.length) || "home";
const aged = (w, pages, days) => {                                    // saved that many days ago
  for (const p of pages) {
    const e = w.store.get("gvlv-saved-v1").m.get(ORIGIN + B + p);
    e.headers = e.headers.map(([n, v]) => [n, n === "x-gvlv-saved" ? new Date(Date.now() - days * 864e5).toISOString() : v]);
  }
};
// a world whose pages were saved a week ago and have changed since; accessibility/: a page to open
const savedWeekAgo = async (pages) => {
  const w = world();
  shellOnline(w);
  await w.lifecycle("install");
  for (const p of pages) w.page(B + p, { body: html(rel(ORIGIN + B + p), "OLD") });
  await w.message({ type: "SAVE", lang: "en" });
  aged(w, pages, 8);
  for (const p of pages) w.page(B + p, { body: html(rel(ORIGIN + B + p), "NEW") });
  w.page(B + "accessibility/", { body: html("Accessibility", "A11Y") });
  return w;
};
const pagesAsked = async (w, go) => {
  const from = w.fetched.length;
  await go();
  return w.fetched.slice(from).map(rel).filter((x) => !x.includes("assets/"));
};
const savedNow = async (w) => ((await w.keys("gvlv-saved-v1")) || []).map(rel);
const copyOf = (w, p) => marker({ body: new TextDecoder().decode(w.store.get("gvlv-saved-v1").m.get(ORIGIN + B + p).body) });
/* ---------------- "Reload" after an update: activation never waits for the open tabs ---------------- */
{
  const u = world();
  shellOnline(u);
  await u.lifecycle("install");
  let release = null;
  u.page(B + "shop/", { body: html("Shop", "SHOP-TAB"), wait: new Promise((r) => { release = r; }) });   // an open tab, its page slow
  u.page(B + "meetings/", { body: html("Meetings", "RELOADED") });
  u.wins.push({ url: ORIGIN + B + "shop/" });
  R.update = { activate: await Promise.race([u.lifecycle("activate"), new Promise((r) => setTimeout(r, 3000, "still waiting"))]) };
  R.update.reload = marker(await u.request(B + "meetings/", { navigate: true, settle: false }));   // the reloaded page: at once
  R.update.keptMeanwhile = await kept(u, "shop/");
  release();
  await u.settled();
  R.update.keptAfter = await kept(u, "shop/");                                                    // the tab, kept afterwards

  const h = world();                                                                               // a tab whose page never comes
  shellOnline(h);
  await h.lifecycle("install");
  h.page(B + "shop/", "hang");
  h.wins.push({ url: ORIGIN + B + "shop/" });
  h.fast = true;                                                                                   // (its time limit: at once)
  R.hang = { activate: await h.lifecycle("activate") };
  await h.settled();
  h.fast = false;
  R.hang.kept = await kept(h, "shop/");
}

/* ---------------- saved pages not opened for a week are fetched again once there is a signal ---------------- */
{
  const k = world();
  shellOnline(k);
  await k.lifecycle("install");
  const PAGES = ["", "meetings/", "monthly/", "contribute/", "shop/"];
  const name = (p) => p.slice(0, -1) || "home";
  for (const p of PAGES) k.page(B + p, { body: html(name(p), "OLD-" + name(p)) });
  await k.message({ type: "SAVE", lang: "en" });
  const entry = (p) => k.store.get("gvlv-saved-v1").m.get(ORIGIN + B + p);
  const age = (p, days) => {
    const e = entry(p);
    e.headers = e.headers.map(([n, v]) => [n, n === "x-gvlv-saved" ? new Date(Date.now() - days * 864e5).toISOString() : v]);
  };
  const copies = () => Object.fromEntries(PAGES.map((p) => [name(p), marker({ body: new TextDecoder().decode(entry(p).body) })]));
  const asked = (from) => k.fetched.slice(from).map((x) => x.slice(ORIGIN.length + B.length) || "home").filter((x) => !x.includes("assets/"));
  for (const p of PAGES) k.page(B + p, { body: html(name(p), "NEW-" + name(p)) });
  k.page(B + "monthly/", { status: 404, body: html("Page not found", "404") });                 // gone: its copy stays
  k.page(B + "accessibility/", { body: html("Accessibility", "A11Y") });
  age("", 8); age("meetings/", 8); age("monthly/", 9); age("contribute/", 2); age("shop/", 10);
  k.page(B + "meetings/", "offline");                                                              // the signal fails on it
  let from = k.fetched.length;
  await opened(k, B + "accessibility/");                                                            // a page opened online
  R.refresh = { weak: { copies: copies(), asked: asked(from) } };
  from = k.fetched.length;
  await opened(k, B + "accessibility/");                                                            // again soon: no new round
  R.refresh.soon = asked(from);
  k.page(B + "meetings/", { body: html("meetings", "NEW-meetings") });
  k.skew(7 * 3600e3);                                                                              // 7 hours later
  from = k.fetched.length;
  await opened(k, B + "accessibility/");
  R.refresh.later = { copies: copies(), asked: asked(from) };
  R.refresh.stamped = Math.abs(Date.now() - Date.parse(entry("shop/").headers.find(([n]) => n === "x-gvlv-saved")[1])) < 60e3;   // (stamped now)
}

/* ---------------- a saved page whose new copy's own files don't come keeps its old copy ---------------- */
{
  const k = world();
  shellOnline(k);
  await k.lifecycle("install");
  k.page(B + "shop/", { body: html("shop", "OLD-shop") });
  k.page(B + "meetings/", { body: html("meetings", "OLD-meetings") });
  await k.message({ type: "SAVE", lang: "en" });
  const entry = (p) => k.store.get("gvlv-saved-v1").m.get(ORIGIN + B + p);
  for (const p of ["shop/", "meetings/"]) {
    const e = entry(p);
    e.headers = e.headers.map(([n, v]) => [n, n === "x-gvlv-saved" ? new Date(Date.now() - 8 * 864e5).toISOString() : v]);
  }
  const copy = (p) => marker({ body: new TextDecoder().decode(entry(p).body) });
  const SCRIPT = `<script src="${B}assets/js/shop.js?v=t2"></script>`;                 // a new version's script …
  k.page(B + "shop/", { body: html("shop", "NEW-shop" + SCRIPT) });                    // … not reachable yet
  k.page(B + "meetings/", { body: html("meetings", "NEW-meetings") });
  k.page(B + "accessibility/", { body: html("Accessibility", "A11Y") });
  await opened(k, B + "accessibility/");
  R.partial = { shop: copy("shop/"), meetings: copy("meetings/") };
  k.page(B + "assets/js/shop.js?v=t2", { body: "/* shop */", ct: "text/javascript" });   // there now
  k.skew(7 * 3600e3);
  await opened(k, B + "accessibility/");
  R.partial.later = copy("shop/");
  R.partial.script = ((await k.keys("gvlv-saved-assets-v1")) || []).includes(ORIGIN + B + "assets/js/shop.js?v=t2");
}

/* ---------------- Data saver on: no round (the page's word; an older page's: the browser's) ---------------- */
{
  const k = await savedWeekAgo(["", "meetings/", "shop/"]);
  const go = (saver) => pagesAsked(k, () => opened(k, B + "accessibility/", saver));
  R.saver = { on: await go(true) };                                                   // the visitor's Data saver
  k.self.navigator.connection = { saveData: true };                                   // the browser's own data saver …
  R.saver.browser = await go(null);                                                   // … an older page's script says nothing
  k.self.navigator.connection = { saveData: false, effectiveType: "2g" };
  R.saver.slow = await go(null);
  k.net.delete(ORIGIN + B + "accessibility/");
  R.saver.offline = await go(false);                                                  // the stand-in answered: no signal
  k.page(B + "accessibility/", { body: html("Accessibility", "A11Y") });
  R.saver.unsaid = await pagesAsked(k, () => k.request(B + "accessibility/", { navigate: true }));   // no word yet
  R.saver.off = await go(false);                     // off: the visitor's choice (over the browser's 2G) — the round
  R.saver.copies = ["", "meetings/", "shop/"].map((p) => copyOf(k, p));
}

/* ---------------- a save stops a running round, and none starts beside it ---------------- */
{
  const k = await savedWeekAgo(["", "meetings/", "shop/"]);
  let release = null, homes = 0;
  const at = [];                                                                       // the round's, then the save's, on home
  const onHome = [new Promise((r) => { at[0] = r; }), new Promise((r) => { at[1] = r; })];
  k.page(B, { body: html("home", "NEW"), wait: new Promise((r) => { release = r; }) });          // a slow first page
  k.hooks.onFetch = (u) => { if (u === ORIGIN + B && homes < 2) at[homes++](); };
  await k.request(B + "accessibility/", { navigate: true });
  const from = k.fetched.length;
  const round = k.send({ type: "HOW_SERVED", saver: false });
  await onHome[0];                                                                     // the round is on its first page …
  const save = k.send({ type: "SAVE", lang: "en" });                                   // … when "Save key pages" is tapped
  await onHome[1];
  const during = await pagesAsked(k, () => opened(k, B + "accessibility/"));           // a page opened meanwhile: no round
  release();
  await save.settled;
  await round.settled;
  const n = (p) => k.fetched.slice(from).filter((u) => u === ORIGIN + B + p).length;
  R.lock = { fetched: { home: n(""), meetings: n("meetings/"), shop: n("shop/") }, during,
             copies: ["", "meetings/", "shop/"].map((p) => copyOf(k, p)), done: save.replies[save.replies.length - 1].type };
}

/* ---------------- a round stopped by a save leaves the pruning of the saved files to it ---------------- */
{
  const k = await savedWeekAgo(["", "meetings/", "shop/"]);
  let release = null, reached = null;
  const onMeetings = new Promise((r) => { reached = r; });
  k.page(B + "meetings/", { body: html("meetings", "NEW"), wait: new Promise((r) => { release = r; }) });   // slow
  k.hooks.onFetch = (u) => { if (u === ORIGIN + B + "meetings/") reached(); };
  k.run("globalThis.__prunes = 0; { const prune = pruneSavedAssets; pruneSavedAssets = () => { __prunes += 1; return prune(); }; }");
  await k.request(B + "accessibility/", { navigate: true });
  const round = k.send({ type: "HOW_SERVED", saver: false });
  await onMeetings;                                                     // home refreshed; the round is on meetings/ …
  const save = k.send({ type: "SAVE", lang: "en" });                    // … when "Save key pages" is tapped
  release();
  await save.settled;
  await round.settled;
  R.stoppedPrune = { prunes: k.run("__prunes"), copies: ["", "meetings/", "shop/"].map((p) => copyOf(k, p)),
                     done: save.replies[save.replies.length - 1].type };
}

/* ---------------- a page removed while the round runs stays removed ---------------- */
{
  const k = await savedWeekAgo(["", "meetings/", "contribute/", "shop/"]);
  const drop = (p) => k.store.get("gvlv-saved-v1").m.delete(ORIGIN + B + p);
  // removed before the round reaches it (meetings/), and while it downloads (shop/)
  k.hooks.onFetch = (u) => { if (u === ORIGIN + B) drop("meetings/"); if (u === ORIGIN + B + "shop/") drop("shop/"); };
  R.removed = { asked: await pagesAsked(k, () => opened(k, B + "accessibility/")), saved: await savedNow(k) };
}

out(R);
"""

# What a new version carries on from the old ones (carryFiles; class Updates — its own script: UPDATE_JS alone would
# pass the command line's cap).
CARRY_JS = HARNESS_JS + r"""
/* ---------------- a page kept (opened, not saved) keeps its own stylesheet offline after new versions ---------------- */
{
  const a = world();
  shellOnline(a);
  await a.lifecycle("install");
  await a.lifecycle("activate");
  const AREA = B + "assets/css/monthly.css?v=t1", JS = B + "assets/js/monthly.js?v=t1";
  a.page(B + "monthly/2026-11/", { body: html("November", `<link rel="stylesheet" href="${AREA}"><script src="${JS}"></script>NOV`) });
  a.page(AREA, { body: "/* monthly t1 */", ct: "text/css" });
  a.page(JS, { body: "/* monthly */", ct: "text/javascript" });
  await a.request(B + "monthly/2026-11/", { navigate: true });
  await a.request(AREA);                                                               // (the page's files, as the
  await a.request(JS);                                                                 //  browser asks for them)
  const POSTER = B + "assets/vendor/html-to-image.js";                                // (the poster's picture maker:
  a.page(POSTER, { body: "/* html-to-image */", ct: "text/javascript" });             //  fetched on first use, no ?v=)
  await a.request(POSTER);
  R.carry = {};
  let c = null;
  for (const v of ["t2", "t3"]) {                                                      // two new versions on this device
    c = world({ v, store: a.store });
    shellOnline(c);
    await c.lifecycle("install");
    R.carry[v] = await c.lifecycle("activate");
  }
  // then the signal is gone (t3's network knows nothing but its app shell's addresses)
  for (const u of [...c.net.keys()]) c.net.delete(u);
  R.carry.page = marker(await c.request(B + "monthly/2026-11/", { navigate: true }));
  R.carry.css = await c.request(AREA);
  R.carry.main = (await c.request(B + "assets/css/main.css?v=t1")).body;
  R.carry.home = (await c.request(B + "assets/css/home.css?v=t1")).body;
  R.carry.js = (await c.request(JS)).body;                                             // its scripts too, while it is kept
  R.carry.app = (await c.request(B + "assets/js/app.js?v=t1")).body;
  R.carry.poster = (await c.request(POSTER)).body;
  R.carry.mark = (await a.store.get("gvlv-pages-v1").match(ORIGIN + B + "monthly/2026-11/")).headers.get("x-gvlv-version");
  R.carry.caches = [...a.store.keys()].filter((n) => /^gvlv-(shell|static)-/.test(n)).sort();
  R.carry.static = ((await c.keys("gvlv-static-t3")) || []).map((u) => u.slice(ORIGIN.length)).sort();
}

/* ---------------- a page kept (opened, not saved) keeps its own scripts offline after an update ---------------- */
{
  const a = world();
  shellOnline(a);
  await a.lifecycle("install");
  await a.lifecycle("activate");
  const OWN = B + "assets/js/committee.js?v=t1", NEW = B + "assets/js/monthly.js?v=t2", LIB = B + "assets/js/library.js?v=t1";
  const html2 = (title, extra) => html(title, extra).replaceAll("?v=t1", "?v=t2");     // a page of version t2
  a.page(B + "events/", { body: html("Events", `<script src="${OWN}"></script>EVENTS`) });
  a.page(OWN, { body: "/* committee t1 */", ct: "text/javascript" });
  await a.request(B + "events/", { navigate: true });
  await a.request(OWN);                                                                // (as the browser asks for it)
  // a copy kept by a worker from before round 38b: it names no version
  a.page(B + "library/", { body: html("Library", `<script src="${LIB}"></script>LIBRARY`) });
  a.page(LIB, { body: "/* library t1 */", ct: "text/javascript" });
  await a.request(B + "library/", { navigate: true });
  await a.request(LIB);
  const lib = a.store.get("gvlv-pages-v1").m.get(ORIGIN + B + "library/");
  lib.headers = lib.headers.filter(([n]) => n !== "x-gvlv-version");
  // a new version is deployed: it installs and waits — the old worker still answers, and the site sends the new pages
  const b = world({ v: "t2", store: a.store });
  shellOnline(b);
  await b.lifecycle("install");
  a.page(B + "monthly/2026-12/", { body: html2("December", `<script src="${NEW}"></script>DEC`) });
  a.page(NEW, { body: "/* monthly t2 */", ct: "text/javascript" });
  await a.request(B + "monthly/2026-12/", { navigate: true });
  await a.request(NEW);                                                                // (into the old static cache)
  // … kept by the worker live before round 38b (the first update after round 38b ships): its copy names no version
  // either — only the new version's own rule (its V, `wanted`) carries its new monthly.js on
  const dec = a.store.get("gvlv-pages-v1").m.get(ORIGIN + B + "monthly/2026-12/");
  dec.headers = dec.headers.filter(([n]) => n !== "x-gvlv-version");
  // never carried on: another GitHub Pages project's script and another site's (put into the old cache by hand)
  const old = await a.cache("gvlv-static-t1");
  await old.put(ORIGIN + "/another-project/assets/js/x.js?v=t1", new Response("/* x */"));
  await old.put("https://elsewhere.test" + B + "assets/js/y.js?v=t1", new Response("/* y */"));
  R.scripts = { activate: await b.lifecycle("activate") };
  for (const u of [...b.net.keys()]) b.net.delete(u);                                  // then the signal is gone
  const body = async (w, u) => { const r = await w.request(u); return r && (r.body || r.error); };
  R.scripts.page = marker(await b.request(B + "events/", { navigate: true }));         // the copy kept from t1 …
  R.scripts.own = await body(b, OWN);                                                  // … its own script
  R.scripts.app = await body(b, B + "assets/js/app.js?v=t1");                          // … t1's app.js, not t2's
  R.scripts.alpine = await body(b, B + "assets/vendor/alpine.min.js?v=t1");
  R.scripts.unmarked = await body(b, LIB);
  R.scripts.waited = { page: marker(await b.request(B + "monthly/2026-12/", { navigate: true })), js: await body(b, NEW) };
  R.scripts.static = ((await b.keys("gvlv-static-t2")) || []).map((u) => u.startsWith(ORIGIN) ? u.slice(ORIGIN.length) : u).sort();
  // Events is opened again online (kept anew, as a page of t2); then one more update: no page kept asks for t1 any more
  // (the Library's copy names no version) — t1's scripts go no further, t2's go on
  b.page(B + "events/", { body: html2("Events", `<script src="${OWN.replace("t1", "t2")}"></script>EVENTS-2`) });
  b.page(OWN.replace("t1", "t2"), { body: "/* committee t2 */", ct: "text/javascript" });
  await b.request(B + "events/", { navigate: true });
  await b.request(OWN.replace("t1", "t2"));
  const c = world({ v: "t3", store: a.store });
  shellOnline(c);
  await c.lifecycle("install");
  await c.lifecycle("activate");
  const t3 = ((await c.keys("gvlv-static-t3")) || []).map((u) => u.slice(ORIGIN.length));
  R.scripts.next = { t1: t3.filter((u) => /\.js\?v=t1$/.test(u)).sort(), t2: t3.filter((u) => /\.js\?v=t2$/.test(u)).sort() };
}

/* ---------------- a script a kept page shares with a saved page: its own version still, once they are saved again ---------------- */
{
  const a = world();
  shellOnline(a);
  await a.lifecycle("install");
  await a.lifecycle("activate");
  const OWN = B + "assets/js/committee.js?v=t1", OWN2 = B + "assets/js/committee.js?v=t2";
  const html2 = (title, extra) => html(title, extra).replaceAll("?v=t1", "?v=t2");     // a page of version t2
  const rel = (u) => (u.startsWith(ORIGIN) ? u.slice(ORIGIN.length) : u);
  const body = async (w, u) => { const r = await w.request(u); return r && (r.body || r.error); };
  // Meetings saved for offline (its committee.js into gvlv-saved-assets-v1), then Events only opened (kept): the
  // browser's committee.js comes from the saved pages' copy, so t1's static cache never holds it
  a.page(B + "meetings/", { body: html("Meetings", `<script src="${OWN}"></script>MEETINGS`) });
  a.page(OWN, { body: "/* committee t1 */", ct: "text/javascript" });
  await a.message({ type: "SAVE", lang: "en" });
  a.page(B + "events/", { body: html("Events", `<script src="${OWN}"></script>EVENTS`) });
  await a.request(B + "events/", { navigate: true });
  await a.request(OWN);                                                                // (as the browser asks for it)
  R.shared = { t1static: ((await a.keys("gvlv-static-t1")) || []).includes(ORIGIN + OWN) };
  // t2 takes over; then the saved pages are saved again, as t2's pages (their committee.js?v=t2) — with, in the saved
  // pages' cache besides (put there by hand), a file of a version no copy names and another GitHub Pages project's
  const b = world({ v: "t2", store: a.store });
  shellOnline(b);
  await b.lifecycle("install");
  await b.lifecycle("activate");
  b.page(B + "meetings/", { body: html2("Meetings", `<script src="${OWN2}"></script>MEETINGS-2`) });
  b.page(OWN2, { body: "/* committee t2 */", ct: "text/javascript" });
  const sa = await b.cache("gvlv-saved-assets-v1");
  await sa.put(ORIGIN + B + "assets/js/old.js?v=t0", new Response("/* t0 */"));
  await sa.put(ORIGIN + "/another-project/assets/js/x.js?v=t1", new Response("/* x */"));
  await b.message({ type: "SAVE", lang: "en" });
  R.shared.assets = ((await b.keys("gvlv-saved-assets-v1")) || []).map(rel).filter((u) => /\.js\?/.test(u)).sort();
  R.shared.static = ((await b.keys("gvlv-static-t2")) || []).map(rel).filter((u) => /committee|old\.js|another-project/.test(u)).sort();
  const net = new Map(b.net);
  for (const u of [...b.net.keys()]) b.net.delete(u);                                  // then the signal is gone
  R.shared.page = marker(await b.request(B + "events/", { navigate: true }));          // Events, kept from t1 …
  R.shared.own = await body(b, OWN);                                                   // … its own committee.js
  R.shared.saved = marker(await b.request(B + "meetings/", { navigate: true }));       // Meetings, saved as t2's page
  R.shared.saved2 = await body(b, OWN2);
  // the signal is back: Events opened again online (kept as t2's page); one more update — no copy names t1 any more
  for (const [u, v] of net) b.net.set(u, v);
  b.page(B + "events/", { body: html2("Events", `<script src="${OWN2}"></script>EVENTS-2`) });
  await b.request(B + "events/", { navigate: true });
  const c = world({ v: "t3", store: a.store });
  shellOnline(c);
  await c.lifecycle("install");
  await c.lifecycle("activate");
  R.shared.next = ((await c.keys("gvlv-static-t3")) || []).map(rel).filter((u) => /\.js\?v=t1$/.test(u));
}

/* ---------------- …and on a full device: the files the saved pages no longer ask for still go ---------------- */
{
  const a = world();
  shellOnline(a);
  await a.lifecycle("install");
  await a.lifecycle("activate");
  const OWN = B + "assets/js/committee.js?v=t1", OWN2 = B + "assets/js/committee.js?v=t2";
  const html2 = (title, extra) => html(title, extra).replaceAll("?v=t1", "?v=t2");
  const rel = (u) => (u.startsWith(ORIGIN) ? u.slice(ORIGIN.length) : u);
  // the same start: Meetings saved, Events only opened (kept), both with committee.js?v=t1
  a.page(B + "meetings/", { body: html("Meetings", `<script src="${OWN}"></script>MEETINGS`) });
  a.page(OWN, { body: "/* committee t1 */", ct: "text/javascript" });
  await a.message({ type: "SAVE", lang: "en" });
  a.page(B + "events/", { body: html("Events", `<script src="${OWN}"></script>EVENTS`) });
  await a.request(B + "events/", { navigate: true });
  await a.request(OWN);
  const b = world({ v: "t2", store: a.store });
  shellOnline(b);
  await b.lifecycle("install");
  await b.lifecycle("activate");
  b.page(B + "meetings/", { body: html2("Meetings", `<script src="${OWN2}"></script>MEETINGS-2`) });
  b.page(OWN2, { body: "/* committee t2 */", ct: "text/javascript" });
  await (await b.cache("gvlv-saved-assets-v1")).put(ORIGIN + B + "assets/js/old.js?v=t0", new Response("/* t0 */"));
  (await b.cache("gvlv-static-t2")).room = 0;                                          // the device is full there
  R.full = { reply: (await b.message({ type: "SAVE", lang: "en" })).at(-1).type };
  R.full.assets = ((await b.keys("gvlv-saved-assets-v1")) || []).map(rel).filter((u) => /\.js\?/.test(u)).sort();
  R.full.static = ((await b.keys("gvlv-static-t2")) || []).map(rel).filter((u) => /committee|old\.js/.test(u));
}

/* ---------------- many files going on: the static cache's cap holds, the newest stay ---------------- */
{
  const a = world();
  shellOnline(a);
  await a.lifecycle("install");
  await a.lifecycle("activate");
  const old = await a.cache("gvlv-static-t1");
  for (let i = 0; i < 150; i++) await old.put(ORIGIN + B + `assets/js/p${i}.js?v=t1`, new Response(`/* p${i} */`));
  const b = world({ v: "t2", store: a.store });
  shellOnline(b);
  await b.lifecycle("install");
  R.cap = { activate: await b.lifecycle("activate") };
  const kept = ((await b.keys("gvlv-static-t2")) || []).map((u) => u.slice(ORIGIN.length + B.length));
  R.cap.n = kept.length;
  R.cap.limit = b.run("LIMIT.static");
  R.cap.first = kept.find((u) => u.startsWith("assets/js/p"));
  R.cap.has = ["assets/js/p149.js?v=t1", "assets/js/app.js?v=t1", "assets/css/main.css?v=t1"].filter((u) => kept.includes(u));
}

/* ---------------- at most three copies of one stylesheet go on, the newest — and of one script ---------------- */
// five new versions on one device; withPages: under each of t1 … t5 one page is opened online (kept, naming its
// version), so every old version's scripts are still asked for when t6 takes over
async function versions(withPages) {
  const a = world();
  shellOnline(a);
  await a.lifecycle("install");
  await a.lifecycle("activate");
  let c = a;
  for (const v of ["t2", "t3", "t4", "t5", "t6"]) {
    if (withPages) {
      const was = c.CONFIG.version;
      c.page(B + `kept-${was}/`, { body: html("Kept " + was, "KEPT").replaceAll("?v=t1", "?v=" + was) });
      await c.request(B + `kept-${was}/`, { navigate: true });
    }
    c = world({ v, store: a.store });
    shellOnline(c);
    await c.lifecycle("install");
    await c.lifecycle("activate");
  }
  for (const u of [...c.net.keys()]) c.net.delete(u);
  const kept = ((await c.keys("gvlv-static-t6")) || []).map((u) => u.slice(ORIGIN.length));
  const marks = [];
  for (const r of await (await a.cache("gvlv-pages-v1")).matchAll()) marks.push(r.headers.get("x-gvlv-version"));
  return { main: kept.filter((u) => /main\.css/.test(u)), home: kept.filter((u) => /home\.css/.test(u)),
           t3: (await c.request(B + "assets/css/main.css?v=t3")).body,
           scripts: kept.filter((u) => /\.js\?/.test(u)).sort(), app: kept.filter((u) => /\/app\.js\?/.test(u)),
           marks: marks.sort() };
}
R.copies = await versions(false);
R.copiesKept = await versions(true);
out(R);
"""

# The booth display's offline copy (class Booth): its own worlds, same harness.
BOOTH_JS = HARNESS_JS + r"""
/* ---------------- the booth display (the About page's #booth): its offline copy, gvlv-booth-v1 ---------------- */
const MEDIA = B + "about/booth/media/", SHOW = B + "about/booth.json";
const abs = (p) => ORIGIN + p;
const rel = (u) => u.replace(ORIGIN, "");
const show = (v) => ({ body: `{"version":"${v}"}`, ct: "application/json" });                       // 16 bytes (a 2-character v)
const aboutPage = (title, mark) => ({ body: `<!doctype html><html><head><title>${title}</title><link rel="stylesheet" href="${B}assets/css/main.css?v=t1">` +
  `<script src="${B}assets/js/app.js?v=t1"></script><script src="${B}assets/js/booth.js?v=t1" defer></script></head><body>${mark}</body></html>` });
const bodyOf = async (w, name, path) => { const c = w.store.get(name); const r = c && (await c.match(abs(path))); return r ? r.text() : null; };
const keptIn = async (w, name) => ((await w.keys(name)) || []).map(rel).sort();
const booted = async () => { const w = world(); shellOnline(w); await w.lifecycle("install"); return w; };
{
  const b = await booted();
  const vid = MEDIA + "a1b2c3-welcome.mp4", pic = MEDIA + "d4e5f6-table.jpg", lost = MEDIA + "a0a0a0-lost.mp4";
  const thumb = B + "assets/cache/pod/ep1.webp";
  const VIDEO = "0123456789".repeat(100);                                                                  // 1000 bytes: byte i is the digit i % 10
  b.page(SHOW, show("v1"));
  b.page(vid, { body: VIDEO, ct: "video/mp4" });
  b.page(pic, { body: "p".repeat(300), ct: "image/jpeg" });
  b.page(thumb, { body: "t".repeat(50), ct: "image/webp" });
  b.page(lost, { status: 404, body: "Not found" });
  b.page(B + "about/", aboutPage("About", "ABOUT-EN"));
  b.page(B + "es/about/", aboutPage("Acerca de", "ABOUT-ES"));
  b.page(B + "assets/js/booth.js?v=t1", { body: "/* booth */", ct: "text/javascript" });
  const pages = [abs(B + "about/"), abs(B + "es/about/")];
  // other sites, another Pages project, a file twice, the photo again by its address from the base: left out
  const files = [abs(SHOW), abs(vid), abs(pic), abs(thumb), abs(lost), "https://www.youtube.com/watch?v=abc", abs("/another-project/x.mp4"),
                 abs(vid), "about/booth/media/d4e5f6-table.jpg"];
  const n0 = b.log.length;
  const save = await b.message({ type: "BOOTH_SAVE", pages, files, prune: true });
  R.booth = {
    save: save.map((m) => (m.type === "BOOTH_PROGRESS" ? [m.done, m.total, m.bytes] : m)),
    asked: b.log.slice(n0).map((x) => rel(x.url)),
    kept: await keptIn(b, "gvlv-booth-v1"),
    saved: await keptIn(b, "gvlv-saved-v1"),
    assets: await keptIn(b, "gvlv-saved-assets-v1"),
  };

  // offline: the About page (either language, the kiosk address too) from its saved copy, its script, the show, the posters
  for (const p of [B + "about/", B + "es/about/", B + "assets/js/booth.js?v=t1", SHOW, vid, pic, thumb]) b.net.delete(abs(p));
  const aboutEn = await b.request(B + "about/", { navigate: true });
  R.booth.offline = {
    about: [marker(aboutEn), !!aboutEn.saved],
    aboutEs: marker(await b.request(B + "es/about/?booth=start", { navigate: true })),
    script: (await b.request(B + "assets/js/booth.js?v=t1")).body,
    show: (await b.request(SHOW + "?t=17")).body,
    thumb: (await b.request(thumb)).body,
    pic: (await b.request(pic)).body.length,
  };

  // the video: the saved copy first (the site has another one now — never asked), in the parts a media player asks for
  b.page(vid, { body: "THE-SITE-HAS-ANOTHER-COPY", ct: "video/mp4" });
  const n1 = b.log.length;
  const part = async (range) => {
    const r = await b.request(vid, { headers: range === null ? {} : { range } });
    return { status: r.status, body: r.body, range: r.headers["content-range"] || null, length: r.headers["content-length"] || null,
             accept: r.headers["accept-ranges"] || null, type: r.headers["content-type"] || null };
  };
  R.booth.ranges = {
    whole: await part(null), first100: await part("bytes=0-99"), tail: await part("bytes=990-"), last10: await part("bytes=-10"),
    clamped: await part("bytes=900-5000"), bigSuffix: await part("bytes=-5000"), spaced: await part("bytes = 10 - 19"),
    pastEnd: await part("bytes=1000-"), farPast: await part("bytes=2000-3000"), lastZero: await part("bytes=-0"),
    backwards: await part("bytes=9-3"), several: await part("bytes=0-1,5-6"), otherUnit: await part("items=0-5"),
  };
  R.booth.rangesAskedSite = b.log.slice(n1).length;

  // a file not saved: the network, its range passed on — and never kept
  const fresh = MEDIA + "b7b7b7-new.mp4";
  b.page(fresh, { body: "NEW-VIDEO-BYTES", ct: "video/mp4", ranges: true });
  const n2 = b.log.length;
  const net = await b.request(fresh, { headers: { range: "bytes=0-3" } });
  R.booth.notSaved = {
    answer: [net.status, net.body, net.headers["content-range"] || null],
    asked: b.log.slice(n2).map((x) => [rel(x.url), x.range]),
    keptIn: [...b.store.entries()].filter(([, c]) => c.m.has(abs(fresh))).map(([n]) => n),
  };
  b.net.delete(abs(fresh));
  R.booth.notSavedOffline = await b.request(fresh, { headers: { range: "bytes=0-" } });

  // saved again (the show listed last): the show first and fetched again, like the thumbnail ("no-cache");
  // the video and the photo are kept already — not fetched
  b.page(B + "about/", aboutPage("About", "ABOUT-EN-2"));
  b.page(B + "es/about/", aboutPage("Acerca de", "ABOUT-ES-2"));
  b.page(SHOW, show("v2"));
  b.page(thumb, { body: "T".repeat(60), ct: "image/webp" });
  b.page(vid, { body: "NEVER-FETCHED", ct: "video/mp4" });
  b.page(pic, { body: "NEVER-FETCHED", ct: "image/jpeg" });
  const n3 = b.log.length;
  const again = await b.message({ type: "BOOTH_SAVE", pages, files: [abs(vid), abs(pic), abs(thumb), abs(SHOW)] });
  R.booth.again = {
    done: again.at(-1),
    asked: b.log.slice(n3).map((x) => [rel(x.url), x.cache]),
    show: await bodyOf(b, "gvlv-booth-v1", SHOW),
    video: (await bodyOf(b, "gvlv-booth-v1", vid)) === VIDEO,
    thumb: await bodyOf(b, "gvlv-booth-v1", thumb),
    about: await bodyOf(b, "gvlv-saved-v1", B + "about/"),
  };

  // prune: the new show no longer uses the photo or the thumbnail — they go once it is saved, before the new file downloads
  const added = MEDIA + "c8c8c8-new.jpg";
  b.page(SHOW, show("v3"));
  b.page(added, { body: "n".repeat(40), ct: "image/jpeg" });
  let whenAdded = null;
  b.hooks.onFetch = (url) => { if (url === abs(added)) whenAdded = [...b.store.get("gvlv-booth-v1").m.keys()].map(rel).sort(); };
  const pruning = await b.message({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW), abs(vid), abs(added)], prune: true });
  b.hooks.onFetch = null;
  R.booth.prune = { done: pruning.at(-1), kept: await keptIn(b, "gvlv-booth-v1"), whenAdded };
  // …but not while the show can't be fetched (the copy keeps what its show still names); a list without files prunes nothing
  b.page(SHOW, { status: 500, body: "Server trouble" });
  const stale = await b.message({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW), abs(vid)], prune: true });
  R.booth.noPrune = { done: stale.at(-1), kept: await keptIn(b, "gvlv-booth-v1"), show: await bodyOf(b, "gvlv-booth-v1", SHOW) };
  b.page(B + "about/", aboutPage("About", "ABOUT-EN-3"));
  const pagesOnly = await b.message({ type: "BOOTH_SAVE", pages: [abs(B + "about/")], files: [], prune: true });
  R.booth.emptyList = { done: pagesOnly.at(-1), kept: await keptIn(b, "gvlv-booth-v1") };

  // how much of a list is saved
  const absent = Array.from({ length: 25 }, (_, i) => abs(MEDIA + `zz${i}.jpg`));
  R.booth.absent = absent;
  R.booth.status = (await b.message({ type: "BOOTH_STATUS", files: [abs(SHOW), abs(vid), abs(added), ...absent, "https://elsewhere.test/x.jpg"] }))[0];

  // 30 files that can't be saved: the first 20 listed
  b.page(SHOW, show("v4"));
  const broken = Array.from({ length: 30 }, (_, i) => abs(MEDIA + `bad${i}.mp4`));
  R.booth.broken = broken;
  const capped = await b.message({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW), ...broken] });
  R.booth.capped = { done: capped.at(-1), progress: capped.filter((m) => m.type === "BOOTH_PROGRESS").length };

  // the copy removed: nothing of it answers any more; the About page stays among the saved pages
  R.booth.clear = await b.message({ type: "BOOTH_CLEAR" });
  R.booth.afterClear = {
    status: (await b.message({ type: "BOOTH_STATUS", files: [abs(SHOW)] }))[0],
    cache: b.store.has("gvlv-booth-v1"),
    saved: await keptIn(b, "gvlv-saved-v1"),
  };
  b.net.delete(abs(vid));
  R.booth.afterClear.video = await b.request(vid, { headers: { range: "bytes=0-" } });
}

/* ---------------- the show (/about/booth.json): network first; offline the booth's copy, then the data cache's ---------------- */
{
  const j = await booted();
  const text = async (path, opts) => { const r = await j.request(path, opts); return r.error ? "ERROR" : r.body; };
  const S = {};
  S.none = await text(SHOW);                                                                                // offline, no copy anywhere
  j.page(SHOW + "?t=1", show("n1"));
  S.online = await text(SHOW + "?t=1");
  S.dataKeys = await keptIn(j, "gvlv-data-v1");                                                            // kept without its ?query
  S.boothCache = j.store.has("gvlv-booth-v1");                                                             // no empty copy made
  j.net.delete(abs(SHOW + "?t=1"));
  S.offlineData = await text(SHOW);
  j.page(SHOW, show("v1"));
  await j.message({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW)] });                                   // the booth saves its copy
  j.page(SHOW, show("v2"));
  S.online2 = await text(SHOW);
  S.copies = { booth: await bodyOf(j, "gvlv-booth-v1", SHOW), data: await bodyOf(j, "gvlv-data-v1", SHOW) };
  await j.store.get("gvlv-data-v1").put(abs(SHOW), new Response("DATA-COPY", { headers: { "content-type": "application/json" } }));
  j.net.delete(abs(SHOW));
  S.offline = await text(SHOW + "?t=2");
  j.page(SHOW, "hang");                                                                                     // no answer in time
  j.fast = true;
  S.slow = await text(SHOW, { settle: false });
  j.fast = false;
  j.page(SHOW, { status: 503, body: "Server trouble" });
  S.serverError = await text(SHOW);
  await j.message({ type: "BOOTH_CLEAR" });
  j.net.delete(abs(SHOW));
  S.afterClear = await text(SHOW);
  j.page(SHOW, show("v3"));
  S.onlineAfterClear = await text(SHOW);
  S.boothAfterClear = j.store.has("gvlv-booth-v1");                                                         // not brought back by the show
  S.dataAfterClear = await bodyOf(j, "gvlv-data-v1", SHOW);
  R.boothShow = S;
}

/* ---------------- the booth's long saves ---------------- */
{
  const L = {};
  // a big video's news while it downloads: bytes growing, `done` unchanged
  const k = await booted();
  const big = MEDIA + "d9d9d9-big.mp4";
  k.page(SHOW, show("v1"));
  k.page(big, { chunks: ["a".repeat(100), "b".repeat(100), "c".repeat(100), "d".repeat(100)], gap: 2500, ct: "video/mp4" });
  const news = await k.message({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW), abs(big)] });
  L.news = news.map((m) => [m.type, m.done, m.bytes]);
  L.big = ((await bodyOf(k, "gvlv-booth-v1", big)) || "").length;

  // four minutes gone: no new file starts — BOOTH_DONE says "more" — and the next save goes on from there
  const t = await booted();
  const [m1, m2, m3] = ["e1", "e2", "e3"].map((x) => MEDIA + x + ".jpg");
  t.page(SHOW, show("v1"));
  t.page(m1, { body: "1".repeat(10), ct: "image/jpeg", takes: 5 * 60e3 });                                  // arrives five minutes later
  t.page(m2, { body: "2".repeat(10), ct: "image/jpeg" });
  t.page(m3, { body: "3".repeat(10), ct: "image/jpeg" });
  const list = [abs(SHOW), abs(m1), abs(m2), abs(m3)];
  L.list = list;
  const first = await t.message({ type: "BOOTH_SAVE", pages: [], files: list });
  const n = t.log.length;
  const next = await t.message({ type: "BOOTH_SAVE", pages: [], files: list });
  L.more = { first: first.at(-1), next: next.at(-1), nextAsked: t.log.slice(n).map((x) => rel(x.url)) };

  // the device is full: the save stops (nothing more is downloaded) and says so
  const q = await booted();
  q.page(SHOW, show("v1"));
  for (const m of [m1, m2, m3]) q.page(m, { body: "x".repeat(10), ct: "image/jpeg" });
  (await q.cache("gvlv-booth-v1")).room = 2;
  const full = await q.message({ type: "BOOTH_SAVE", pages: [], files: list });
  L.full = { done: full.at(-1), asked: q.log.map((x) => rel(x.url)).filter((u) => u.includes("/booth")) };

  // a video whose download breaks off: fetched once more, and kept whole
  const f = await booted();
  const flaky = MEDIA + "a9a9a9-flaky.mp4";
  f.page(flaky, { body: "F".repeat(500), ct: "video/mp4", breaksOnce: true });
  const flakyDone = await f.message({ type: "BOOTH_SAVE", pages: [], files: [abs(flaky)] });
  L.flaky = { done: flakyDone.at(-1), asked: f.log.filter((x) => x.url === abs(flaky)).length, kept: await bodyOf(f, "gvlv-booth-v1", flaky) };

  // a removal stops the saves asked before it (the download under way is let go); a save asked after it runs
  const c = await booted();
  const slow = MEDIA + "f0f0f0-slow.mp4";
  c.page(SHOW, show("v1"));
  c.page(slow, "hang");
  c.page(m2, { body: "2".repeat(10), ct: "image/jpeg" });
  const running = c.send({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW), abs(slow), abs(m2)] }, "running");
  while (!c.log.some((x) => x.url === abs(slow))) await new Promise((r) => setImmediate(r));
  const waiting = c.send({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW), abs(m2)] }, "waiting");
  const clear = c.send({ type: "BOOTH_CLEAR" }, "clear");
  await Promise.all([running.settled, waiting.settled, clear.settled]);
  const after = c.send({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW), abs(m2)] }, "after");
  await after.settled;
  L.clear = {
    slow: abs(slow),
    running: running.replies.at(-1), waiting: waiting.replies.at(-1), cleared: clear.replies, after: after.replies.at(-1),
    order: c.order.filter((x) => !x.endsWith("PROGRESS")),
    m2Asked: c.log.filter((x) => x.url === abs(m2)).length,
    kept: await keptIn(c, "gvlv-booth-v1"),
  };

  // two saves at once: one after the other — the second finds the files kept (nothing downloaded twice)
  const d = await booted();
  d.page(SHOW, show("v1"));
  d.page(m1, { body: "1".repeat(10), ct: "image/jpeg" });
  const one = d.send({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW), abs(m1)] }, "one");
  const two = d.send({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW), abs(m1)] }, "two");
  await Promise.all([one.settled, two.settled]);
  L.twice = { first: [one.replies[0], two.replies[0]], order: d.order.slice(), m1Asked: d.log.filter((x) => x.url === abs(m1)).length,
              done: [one.replies.at(-1), two.replies.at(-1)] };

  // a save waiting for its turn keeps saying so (every 10 s) — and stops once its turn comes
  const g = await booted();
  let open = null;
  const held = MEDIA + "b1b1b1-held.mp4";
  g.page(SHOW, show("v1"));
  g.page(held, { body: "h".repeat(10), ct: "video/mp4", wait: new Promise((r) => { open = r; }) });   // arrives when let through
  const ahead = g.send({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW), abs(held)] }, "ahead");
  while (!g.log.some((x) => x.url === abs(held))) await new Promise((r) => setImmediate(r));
  const behind = g.send({ type: "BOOTH_SAVE", pages: [], files: [abs(SHOW)] }, "behind");
  const beats = [...g.intervals.values()];
  for (let i = 0; i < 2; i++) for (const b of beats) b.fn();                                               // 20 s go by
  L.waiting = { every: beats.map((b) => b.ms), meanwhile: behind.replies.map((m) => [m.type, m.done]) };
  open();
  await Promise.all([ahead.settled, behind.settled]);
  L.waiting.after = behind.replies.map((m) => [m.type, m.done ?? null]);
  L.waiting.timersLeft = g.intervals.size;

  // no MessageChannel port: the answer goes to the page that asked (event.source), as for SAVE
  const p = d.send({ type: "BOOTH_STATUS", files: [abs(SHOW)] }, "", { port: false });
  await p.settled;
  L.noPort = p.replies;
  R.boothLong = L;
}
out(R);
"""

# pwa.js on a pretend page, talking to a pretend worker: boot({ lang, waiting, installing }) → { tick(ms) (the clock
# moves on and the timers due by then run), click(button(act)) (a [data-pwa-act] control), announced (GV.announce),
# saves() (the SAVE messages posted, each with its reply port: port.peer.onmessage({ data }) is the worker answering),
# activate() (installing: the worker is in charge at last), reloads, sw (the service worker container's listeners:
# controllerchange), reg + regL (the registration and its listeners: updatefound), root (<html>: a change to its
# classList reaches the MutationObservers watching its class, after the change, as in a browser), toast() (the bottom
# notice, once drawn) }. The page is loaded; the worker registers at tick(0).
PAGE_JS = r"""
import vm from "node:vm";
// ua: the device (install-core.js, window.GVInstall, then says which); app: running as the installed app; connection:
// navigator.connection (the browser's own data saver, 2G)
// offline: the page is /offline/, with its "Saved on this device" box (saved: its parts — status, list, empty,
// unsupported) over caches the test can fill (cached: a Map of cache name → [[url, title]])
// online: false = the device has no connection; prefs: what the visitor chose in Reading & display (localStorage)
// classes: on <html> before pwa.js runs (cm-rec-on: the story recorder is making a take; cm-rec-hold: one isn't saved yet)
function boot({ lang = "en", waiting = null, installing = false, storage = undefined, ua = "", app = false, connection = undefined, offline = false, classes = [], online = true, prefs = null, heroLinks = [], computer = false } = {}) {
  const clock = { now: Date.parse("2026-10-03T20:00:00Z") };
  let activate = () => {};
  let timers = [], seq = 0;
  class FakeDate extends Date { constructor(...a) { if (a.length) super(...a); else super(clock.now); } static now() { return clock.now; } }
  const announced = [], posted = [], fetched = [], reloads = { n: 0 }, sw = {}, docL = {}, winL = {}, regL = {}, made = [];
  const on = (bag) => (t, fn) => { (bag[t] ||= []).push(fn); };
  // MutationObservers watching <html>'s class: called once after the changes made meanwhile (a microtask, as in a browser)
  const classWatchers = [];
  const classChanged = (el) => {
    if (el !== root) return;
    for (const w of classWatchers) if (!w.due) { w.due = true; queueMicrotask(() => { w.due = false; w.fn([], w.mo); }); }
  };
  class El {
    constructor(tag) {
      this.tagName = String(tag).toUpperCase(); this.attrs = {}; this.hidden = false; this.innerHTML = ""; this.className = "";
      const s = new Set(), changed = (r) => { classChanged(this); return r; };
      this.classList = { add: (...c) => changed(c.forEach((x) => s.add(x))), remove: (...c) => changed(c.forEach((x) => s.delete(x))),
                         toggle: (c, v) => changed((v === undefined ? !s.has(c) : v) ? s.add(c) : s.delete(c)), contains: (c) => s.has(c) };
      this.style = { setProperty() {}, removeProperty() {} };
    }
    getAttribute(n) { return n in this.attrs ? this.attrs[n] : null; }
    setAttribute(n, v) { this.attrs[n] = String(v); }
    hasAttribute(n) { return n in this.attrs; }
    removeAttribute(n) { delete this.attrs[n]; }
    addEventListener() {}
    appendChild(c) { return c; }
    contains(o) { return o === this; }
    closest() { return null; }
    querySelector() { return null; }
    querySelectorAll() { return []; }
    getBoundingClientRect() { return { width: 320, height: this.hidden ? 0 : 56 }; }
    focus() {}
  }
  const root = new El("html"), body = new El("body");
  root.lang = lang;
  root.classList.add(...classes);
  const saved = {}, cached = new Map();
  let savedBox = null;
  if (offline) {
    savedBox = new El("div");
    for (const k of ["status", "list", "empty", "unsupported"]) saved[k] = new El(k === "list" ? "div" : "p");
    saved.status.textContent = "Loading…";
    saved.empty.hidden = saved.unsupported.hidden = true;
    savedBox.querySelector = (sel) => { const m = /^\[data-pwa-saved-(\w+)\]$/.exec(sel); return (m && saved[m[1]]) || null; };
  }
  const document = { documentElement: root, body, readyState: "complete", hidden: false, visibilityState: "visible", activeElement: body,
                     querySelector: (sel) => (sel === "[data-pwa-saved]" ? savedBox : null), querySelectorAll: (sel) => (sel.includes("/img/hero/") ? heroLinks : []), getElementById: () => null,
                     createElement: (t) => { const e = new El(t); made.push(e); return e; }, addEventListener: on(docL) };
  const active = { state: "activated", postMessage(msg, ports) { posted.push({ msg, port: ports && ports[0] }); } };
  const reg = { active, waiting, installing: null, addEventListener: on(regL), update: () => Promise.resolve() };
  // installing: a first visit — no worker in charge yet, `ready` waits until activate()
  const ready = installing ? new Promise((r) => { activate = () => r(reg); }) : Promise.resolve(reg);
  const serviceWorker = { controller: installing ? null : active, ready, register: () => Promise.resolve(reg), addEventListener: on(sw) };
  class MessageChannel { constructor() { this.port1 = {}; this.port2 = { peer: this.port1 }; } }
  class MutationObserver {
    constructor(fn) { this.fn = fn; }
    observe(el, o) { if (el === root && o && o.attributeFilter && o.attributeFilter.includes("class")) classWatchers.push({ fn: this.fn, mo: this, due: false }); }
    disconnect() {}
  }
  const store = { getItem: (k) => (k === "gvlv-prefs" && prefs ? JSON.stringify(prefs) : null), setItem() {}, removeItem() {} };
  const path = "/aagrapevine/" + (lang === "es" ? "es/" : "") + (offline ? "offline/" : "meetings/");
  const cacheOf = (name) => ({
    keys: () => Promise.resolve((cached.get(name) || []).map(([url]) => ({ url }))),
    match: (k) => Promise.resolve({ headers: { get: (h) => (h === "x-gvlv-title" ? encodeURIComponent((cached.get(name) || []).find(([u]) => u === k.url)?.[1] || "") : null) } }),
  });
  const ctx = {
    console, URL, Date: FakeDate, document, MessageChannel, MutationObserver,
    navigator: { onLine: online, serviceWorker, userAgent: ua, maxTouchPoints: /iPhone|iPad|Android/.test(ua) ? 5 : 0, storage, connection,
                 standalone: app || undefined },
    location: { pathname: path, search: "", hash: "", href: "https://example.test" + path, reload: () => { reloads.n += 1; } },
    history: { state: null, replaceState() {} }, sessionStorage: store, localStorage: store, isSecureContext: true,
    caches: { has: (name) => Promise.resolve(cached.has(name)), open: (name) => Promise.resolve(cacheOf(name)) },
    GV: { announce: (m) => announced.push(m) }, SITE: { lang, base: "/aagrapevine/" },
    matchMedia: (q) => ({ matches: q === "this screen" || (computer && q === "(min-width: 64rem) and (forced-colors: none)") }), fetch: (u) => { fetched.push(u); return u.includes("lost") ? Promise.reject(new Error("no signal")) : Promise.resolve({ blob: () => { fetched.push("read"); return Promise.resolve({}); } }); },
    requestAnimationFrame: () => 0, screen: { width: 390, height: 844 }, scrollY: 0,
    performance: { getEntriesByType: () => [] }, addEventListener: on(winL), removeEventListener() {},
    setTimeout: (fn, ms, ...a) => { seq += 1; timers.push({ id: seq, fn, a, at: clock.now + (ms || 0) }); return seq; },
    clearTimeout: (id) => { timers = timers.filter((t) => t.id !== id); },
    setInterval: () => 0, clearInterval() {},
  };
  ctx.window = ctx;
  vm.createContext(ctx);
  if (ua) vm.runInContext(fs.readFileSync("src/assets/js/install-core.js", "utf8"), ctx, { filename: "install-core.js" });
  vm.runInContext(fs.readFileSync("src/assets/js/pwa.js", "utf8"), ctx, { filename: "pwa.js" });
  const flush = () => new Promise((r) => setImmediate(r));
  const tick = async (ms) => {
    const end = clock.now + ms;
    for (;;) {
      await flush();
      timers.sort((x, y) => x.at - y.at || x.id - y.id);
      if (!timers.length || timers[0].at > end) break;
      const t = timers.shift();
      clock.now = t.at;
      t.fn(...t.a);
    }
    clock.now = end;
    await flush();
  };
  const button = (act, attrs = {}) => ({ disabled: false, closest() { return this; }, hasAttribute: () => false,
                                        getAttribute: (n) => (n === "data-pwa-act" ? act : n in attrs ? attrs[n] : null) });
  const click = async (b) => { for (const fn of docL.click || []) fn({ target: b, preventDefault() {} }); await flush(); return b; };
  return { nav: ctx.navigator, winL, announced, reloads, sw, swc: serviceWorker, tick, click, button, activate: () => activate(), saves: () => posted.filter((p) => p.msg.type === "SAVE"), docL,
           posted, fetched, saved, cached, reg, regL, root, toast: () => made.find((e) => e.className === "pwa-toast") || null };
}
const R = {};

/* ---------------- "Save key pages" on a weak signal: 15 pages, one every 6 s (90 s in all) ---------------- */
{
  const p = boot({ lang: "es" });
  await p.tick(0);
  await p.click(p.button("save"));
  const port = p.saves()[0].port.peer;
  port.onmessage({ data: { type: "SAVE_PROGRESS", done: 0, total: 15 } });
  for (let i = 1; i <= 15; i++) { await p.tick(6000); port.onmessage({ data: { type: "SAVE_PROGRESS", done: i, total: 15 } }); }
  port.onmessage({ data: { type: "SAVE_DONE", saved: 15, total: 15, failed: [] } });
  await p.tick(0);
  R.slow = { saves: p.saves().length, said: p.announced.slice() };
}

/* ---------------- a save that stops giving news: given up after 45 s of silence; then tapped again ---------------- */
{
  const p = boot({ lang: "es" });
  await p.tick(0);
  await p.click(p.button("save"));
  const first = p.saves()[0].port.peer;
  first.onmessage({ data: { type: "SAVE_PROGRESS", done: 0, total: 15 } });
  await p.tick(20000);
  first.onmessage({ data: { type: "SAVE_PROGRESS", done: 1, total: 15 } });
  await p.tick(44000);
  const quiet = p.announced.slice(1);                                             // 44 s without news: still saving
  await p.tick(2000);
  const gaveUp = p.announced.slice(1);
  first.onmessage({ data: { type: "SAVE_PROGRESS", done: 2, total: 15 } });      // that save's late news …
  await p.click(p.button("save"));                                                // … and "Try again": a new save
  const second = p.saves()[1] && p.saves()[1].port.peer;
  first.onmessage({ data: { type: "SAVE_DONE", saved: 15, total: 15, failed: [] } });   // the first one's end is not this one's
  if (second) {
    second.onmessage({ data: { type: "SAVE_PROGRESS", done: 0, total: 15 } });
    await p.tick(3000);
    second.onmessage({ data: { type: "SAVE_DONE", saved: 14, total: 15, failed: ["/aagrapevine/es/shop/"] } });
  }
  await p.tick(0);
  R.stalled = { quiet, gaveUp, saves: p.saves().length, said: p.announced.slice() };
}

/* ---------------- a first visit: tapped while the worker is still installing, which takes longer than 45 s ---------------- */
{
  const p = boot({ lang: "es", installing: true });
  await p.tick(0);
  await p.click(p.button("save"));
  await p.tick(46000);
  const gaveUp = p.announced.slice(1);
  p.activate();                                                                   // the worker is in charge at last
  await p.tick(0);
  const behindTheBack = p.saves().length;                                         // no save the page no longer follows
  await p.click(p.button("save"));
  R.late = { gaveUp, behindTheBack, saves: p.saves().length };
}

/* ---------------- a new version: "Reload" applies it; in a second tab, after the first has, "Reload" reloads ---------------- */
for (const [name, appliedElsewhere] of [["update", false], ["secondTab", true]]) {
  const w = { state: "installed", sent: [], postMessage(m) { this.sent.push(m.type); } };
  const p = boot({ waiting: w });
  await p.tick(0);                                                                // the "Updated — Reload" toast
  const offered = p.announced.slice();
  if (appliedElsewhere) {
    w.state = "activated";                                                        // the other tab chose Reload …
    for (const fn of p.sw.controllerchange || []) fn();                           // … and the new version claimed this one too
  }
  const before = p.reloads.n;
  const b = await p.click(p.button("update"));
  const pressed = { reloads: p.reloads.n - before, sent: w.sent.slice(), disabled: b.disabled };
  if (!appliedElsewhere) {
    w.state = "activated";
    for (const fn of p.sw.controllerchange || []) fn();                           // it takes over: this tab reloads
  }
  R[name] = { offered, before, pressed, reloads: p.reloads.n };
}

/* ---------------- a new version while the story recorder holds the page (html.cm-rec-on / cm-rec-hold) ---------------- */
// a worker that can be watched: fire(type) runs its listeners (statechange)
const newWorker = (state) => {
  const L = {};
  return { state, sent: [], addEventListener: (t, fn) => { (L[t] ||= []).push(fn); }, fire: (t) => (L[t] || []).forEach((fn) => fn()),
           postMessage(m) { this.sent.push(m.type); } };
};
for (const lang of ["en", "es"]) {
  const w = newWorker("installed");
  const p = boot({ lang, waiting: w, classes: ["cm-rec-on"] });                   // a take is being made as the page opens
  const L = {};
  const look = (at) => { const t = p.toast(); L[at] = { said: p.announced.slice(), toast: t && !t.hidden ? t.getAttribute("data-kind") : null }; };
  const cls = async (add, remove) => { if (remove) p.root.classList.remove(remove); if (add) p.root.classList.add(add); await p.tick(0); };
  await p.tick(0);
  look("recording");                                                              // the new version is found mid-take
  await cls("cm-rec-hold", "cm-rec-on");                                          // Stop: the take is being saved
  look("saving");
  await cls(null, "cm-rec-hold");                                                 // saved: the notice shows — and is said
  look("shown");
  await cls("cm-rec-hold");                                                       // a star or a new name: another save
  look("again");
  await cls(null, "cm-rec-hold");
  look("back");                                                                   // the same notice back: not news
  const w2 = newWorker("installing");                                             // a newer version (the hourly check)
  p.reg.installing = w2;
  for (const fn of p.regL.updatefound || []) fn();
  w2.state = "installed";
  w2.fire("statechange");
  await p.tick(0);
  look("newer");                                                                  // a new version: said again
  await p.click(p.button("close-toast", { "data-kind": "update" }));              // the visitor closes the notice …
  await cls("cm-rec-on");
  await cls(null, "cm-rec-on");
  look("closed");                                                                 // … it stays closed after the next take
  R["held_" + lang] = L;
}
/* ---------------- (round 50) a first visit's own worker is never "a new version" ---------------- */
// Safari's order (round 45 F3): the very first worker reaches "installed" with navigator.serviceWorker.controller already
// set (its activate claims the page, and WebKit reports that first) — no worker was in charge when it started to install
// (reg.active null). Then the worker that IS the page's controller reaching "installed". Then a real new version found later
// in that same tab (the hourly check): the first worker is reg.active by then — offered, as ever.
{
  const L = {};
  const look = (p, at) => { const t = p.toast(); L[at] = { said: p.announced.slice(), toast: t && !t.hidden ? t.getAttribute("data-kind") : null }; };
  const p = boot({});
  p.reg.active = null;                                                            // a first visit: no worker in charge
  await p.tick(0);
  const w = newWorker("installing");
  p.reg.installing = w;
  for (const fn of p.regL.updatefound || []) fn();
  p.swc.controller = w;                                                           // WebKit: claimed before "installed"
  w.state = "installed";
  w.fire("statechange");
  await p.tick(0);
  look(p, "firstInstall");
  p.reg.active = w;                                                               // it is in charge now
  const self = newWorker("installing");                                           // a worker that is the page's own controller
  p.reg.installing = self;
  for (const fn of p.regL.updatefound || []) fn();
  p.swc.controller = self;
  self.state = "installed";
  self.fire("statechange");
  await p.tick(0);
  look(p, "itsOwnController");
  p.swc.controller = w;
  const next = newWorker("installing");                                           // a new version, an hour later
  p.reg.installing = next;
  for (const fn of p.regL.updatefound || []) fn();
  next.state = "installed";
  next.fire("statechange");
  await p.tick(0);
  look(p, "laterVersion");
  R.firstInstall = L;
}
// "Reload" tapped, then a take starts before the new version has taken over: no reload; the notice comes back (not said
// again) once the take is saved, and its Reload reloads then
{
  const w = newWorker("installed");
  const p = boot({ waiting: w });
  await p.tick(0);
  const said = p.announced.slice();
  await p.click(p.button("update"));
  p.root.classList.add("cm-rec-on");
  await p.tick(0);
  w.state = "activated";
  for (const fn of p.sw.controllerchange || []) fn();
  const during = { reloads: p.reloads.n, toast: !!(p.toast() && !p.toast().hidden) };
  p.root.classList.remove("cm-rec-on");
  await p.tick(0);
  const after = { said: p.announced.slice(), toast: p.toast() && !p.toast().hidden ? p.toast().getAttribute("data-kind") : null };
  await p.click(p.button("update"));
  R.reloadThenTake = { said, sent: w.sent.slice(), during, after, reloads: p.reloads.n };
}

/* ---------------- "Save key pages" asks the browser to keep them (navigator.storage.persist) ---------------- */
const saveWith = async (lang, persist, late, device = {}) => {
  let answer = null, asked = 0;
  const storage = persist === undefined ? undefined : { persist: () => { asked += 1; return late ? new Promise((r) => { answer = () => r(persist); }) : Promise.resolve(persist); } };
  const p = boot({ lang, storage, ...device });
  await p.tick(0);
  await p.click(p.button("save"));
  const port = p.saves()[0].port.peer;
  port.onmessage({ data: { type: "SAVE_PROGRESS", done: 0, total: 9 } });
  await p.tick(3000);
  port.onmessage({ data: { type: "SAVE_DONE", saved: 9, total: 9, failed: [] } });
  await p.tick(0);
  if (answer) { answer(); await p.tick(0); }                                      // Firefox: the visitor answered its question late
  return { asked, said: p.announced.slice() };
};
R.persist = { yes: await saveWith("en", true), no: await saveWith("es", false), none: await saveWith("en", undefined),
              late: await saveWith("en", true, true) };
// "no": what helps on this device — an iPhone's (or iPad's) installed app keeps a storage of its own
const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1";
const IPAD = "Mozilla/5.0 (iPad; CPU OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1";
const ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Mobile Safari/537.36";
const MAC_SAFARI = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15";
const EDGE = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36 Edg/129.0.0.0";
const FIREFOX = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:131.0) Gecko/20100101 Firefox/131.0";
const FACEBOOK = "Mozilla/5.0 (Linux; Android 14; Pixel 8 Build/AP2A; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/129.0.0.0 Mobile Safari/537.36 [FB_IAB/FB4A;FBAV/480.0.0.0;]";
const lastSaid = async (lang, device) => (await saveWith(lang, false, false, device)).said[1];
R.persistNo = { iphone: await lastSaid("en", { ua: IPHONE }), iphoneEs: await lastSaid("es", { ua: IPHONE }), ipad: await lastSaid("en", { ua: IPAD }),
                android: await lastSaid("en", { ua: ANDROID }), androidEs: await lastSaid("es", { ua: ANDROID }),
                iphoneApp: await lastSaid("en", { ua: IPHONE, app: true }), androidApp: await lastSaid("es", { ua: ANDROID, app: true }),
                // a Mac's Safari ("Add to Dock": an app with its own storage too); Edge on a computer (it shares the
                // browser's); browsers that can't install one: Firefox on a computer, an app's own browser (Facebook)
                mac: await lastSaid("en", { ua: MAC_SAFARI }), edge: await lastSaid("en", { ua: EDGE }),
                firefox: await lastSaid("en", { ua: FIREFOX }), facebookEs: await lastSaid("es", { ua: FACEBOOK }) };

/* ---------------- each page tells the worker whether Data saver is on (its round over the saved pages waits for it) ---- */
const howServed = async (o) => { const p = boot(o); await p.tick(0); return p.posted.filter((x) => x.msg.type === "HOW_SERVED").map((x) => x.msg); };
R.howServed = { plain: await howServed({}), saveData: await howServed({ connection: { saveData: true } }),
                slow: await howServed({ connection: { effectiveType: "2g" } }), fast: await howServed({ connection: { effectiveType: "4g", saveData: false } }) };

/* ---------------- offline the hero keeps its vine (html.hero-kept), but not for a visitor who asked for Data saver ---------------- */
R.hero = {};
for (const [name, o] of [["online", {}], ["offline", { online: false }], ["offline2g", { online: false, connection: { effectiveType: "slow-2g" } }], ["chosen", { online: false, prefs: { saver: "on" } }],
  ["browser", { online: false, connection: { saveData: true } }], ["never", { online: false, connection: { saveData: true }, prefs: { saver: "off" } }]]) {
  const p = boot(o); await p.tick(0);
  R.hero[name] = [p.root.getAttribute("data-saver") === "on", p.root.classList.contains("hero-kept")];
}
{
  const p = boot({}); await p.tick(0);
  const now = () => p.root.classList.contains("hero-kept"), seen = [now()];
  for (const on of [false, true]) { p.nav.onLine = on; for (const fn of p.winL[on ? "online" : "offline"]) fn({}); await p.tick(0); seen.push(now()); }
  R.hero.goes = seen;
}
// a first visit's worker comes after the hero's picture: the page asks for it once more, through the worker
R.heroFirst = {};
for (const [name, o] of [["first", { installing: true }], ["later", {}], ["saver", { installing: true, heroLinks: [] }],
  ["noSignal", { installing: true, heroLinks: [{ media: "this screen", href: "lost.avif" }] }],
  // an event's own page: the small picture on every screen; a computer's next page shows the wide one
  ["eventPhone", { installing: true, heroLinks: [{ media: "this screen", href: "vine-phone.avif" }, { media: "another screen", href: "vine-wide.avif" }] }],
  ["eventComputer", { installing: true, computer: true, heroLinks: [{ media: "this screen", href: "vine-phone.avif" }, { media: "another screen", href: "vine-wide.avif" }] }]]) {
  const p = boot({ heroLinks: [{ media: "another screen", href: "vine-phone.avif" }, { media: "this screen", href: "vine-wide.avif" }], ...o }); await p.tick(0);
  const before = p.fetched.length;
  for (let i = 0; i < 2; i++) { for (const fn of p.sw.controllerchange || []) fn(); await p.tick(0); }
  R.heroFirst[name] = [before, p.fetched, p.reloads.n];
}

/* ---------------- YouTube previews: the plain youtube-nocookie.com player on every page ---------------- */
{
  const p = boot();
  await p.tick(0);
  const preview = { needsYTApi: true };                                            // lite-youtube on a phone: true
  const inside = { closest: (s) => (s === "lite-youtube" ? preview : null), getAttribute: () => null, hasAttribute: () => false };
  for (const fn of p.docL.click || []) fn({ target: inside, preventDefault() {} });
  const keyed = { needsYTApi: true };
  const btn = { closest: (s) => (s === "lite-youtube" ? keyed : null) };
  for (const fn of p.docL.keydown || []) fn({ key: "Enter", target: btn, preventDefault() {} });
  const other = { needsYTApi: true };
  for (const fn of p.docL.keydown || []) fn({ key: "a", target: { closest: (s) => (s === "lite-youtube" ? other : null) }, preventDefault() {} });
  R.youtube = { click: preview.needsYTApi, enter: keyed.needsYTApi, otherKey: other.needsYTApi };
}

/* ---------------- the offline page: "Saved on this device" is drawn again once a save made there is done ---------------- */
for (const lang of ["en", "es"]) {
  const p = boot({ lang, offline: true });
  await p.tick(0);
  const look = () => ({ status: [p.saved.status.hidden, p.saved.status.textContent], empty: p.saved.empty.hidden, list: p.saved.list.innerHTML });
  const before = look();
  await p.click(p.button("save"));
  const port = p.saves()[0].port.peer;
  const at = "https://example.test/aagrapevine/" + (lang === "es" ? "es/" : "");
  p.cached.set("gvlv-saved-v1", [[at, "Home"], [at + "meetings/", "Meetings · NETA 65"]]);       // the worker saved two pages
  port.onmessage({ data: { type: "SAVE_DONE", saved: 2, total: 2, failed: [] } });
  await p.tick(0);
  const after = look();
  // the browser cleared the saved pages meanwhile, and a second save saves none: the list says nothing is saved again
  p.cached.delete("gvlv-saved-v1");
  await p.click(p.button("save"));
  p.saves()[1].port.peer.onmessage({ data: { type: "SAVE_DONE", saved: 0, total: 2, failed: [] } });
  await p.tick(0);
  R["offlineList_" + lang] = { before, after, cleared: look(), said: p.announced.slice() };
}
out(R);
"""

ORIGIN = "https://example.test"
B = "/aagrapevine/"


def shell_scripts(v: str) -> list[str]:
    """The app shell's scripts of version `v` (src/pages/sw.11ty.js `shell`), sorted."""
    return sorted([*(B + f"assets/js/{n}.js?v={v}" for n in ("app", "pwa", "central-time", "install-core")),
                   B + f"assets/vendor/alpine.min.js?v={v}"])


class Worker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if Worker.r is None:
            Worker.r = run_js(self, WORLD_JS, needs_modules=False, env={"PATH_PREFIX": B}, timeout=120)
        self.r = Worker.r

    def test_the_build_settings(self):
        c = self.r["config"]
        self.assertEqual(c["base"], B)
        self.assertEqual(c["offline"], {"en": B + "offline/", "es": B + "es/offline/"})
        for p in ("", "meetings/", "monthly/", "monthly/{month}/", "contribute/", "shop/", "published/", "accessibility/",
                  "orientation/", "orientation/magazines/"):
            self.assertIn(p, c["save"])
        self.assertEqual(len(c["save"]), len(set(c["save"])))
        self.assertTrue(all(u.startswith(B) for u in c["required"]))
        self.assertEqual(c["booth"], {"media": "about/booth/media/", "json": "about/booth.json"})   # the booth display

    def test_install(self):
        self.assertEqual(self.r["install"], ["fulfilled"])                   # an optional font missing is fine
        for u in self.r["config"]["required"]:
            self.assertIn(ORIGIN + u, self.r["shell"])
        self.assertTrue(self.r["offlineStamped"])
        self.assertFalse(self.r["skippedOnInstall"])                         # a new version waits for the visitor
        self.assertEqual(self.r["installBad"], ["rejected"])                 # the CSS missing: try again later

    def test_install_core_is_optional(self):
        # the install notice's rules (install-core.js) are kept for offline use, but a worker installs
        # without them: pwa.js then makes every install control a plain link to the steps (/offline/#steps)
        r = self.r
        self.assertEqual(r["coreUrl"], B + "assets/js/install-core.js?v=t1")
        self.assertIn(r["coreUrl"], r["config"]["shell"])
        self.assertNotIn(r["coreUrl"], r["config"]["required"])
        self.assertIn(ORIGIN + r["coreUrl"], r["shell"])
        self.assertEqual(r["installNoCore"], ["fulfilled"])
        self.assertNotIn(ORIGIN + r["coreUrl"], r["shellNoCore"])
        for u in r["config"]["required"]:
            self.assertIn(ORIGIN + u, r["shellNoCore"])

    def test_activate_keeps_what_visitors_saved(self):
        self.assertEqual(self.r["activate"], ["fulfilled"])
        after = self.r["cachesAfter"]
        for gone in ("gvlv-shell-t0", "gvlv-static-t0"):
            self.assertNotIn(gone, after)
        for kept in ("gvlv-shell-t1", "gvlv-pages-v1", "gvlv-saved-v1", "gvlv-img-v1", "gvlv-booth-v1", "someone-else"):
            self.assertIn(kept, after)

    def test_a_first_visit_works_offline(self):
        # the page open while the worker starts is kept, and so are the scripts and styles it asked for
        # (they loaded before the worker was in charge): offline, it opens whole, with its own scripts
        r = self.r
        self.assertEqual(r["firstActivate"], ["fulfilled"])
        self.assertIn("FIRST", r["firstVisit"]["page"]["body"])
        self.assertEqual(r["firstVisit"]["js"]["body"], "/* home */")
        self.assertEqual(r["firstVisit"]["css"]["body"], "/* lyt */")

    def test_pages_online_offline_and_slow(self):
        r = self.r
        self.assertEqual((r["online"]["status"], r["online"]["saved"]), (200, None))
        self.assertIn("ONLINE", r["online"]["body"])
        self.assertIn(ORIGIN + B + "meetings/", r["kept"])
        self.assertEqual(r["keptTitle"], "Meetings & more")
        self.assertFalse(r["howServedOnline"]["copy"])
        # offline: the kept copy, and the page is told so
        self.assertIn("ONLINE", r["offlineCopy"]["body"])
        self.assertTrue(r["offlineCopy"]["saved"])
        self.assertTrue(r["howServedCopy"]["copy"])
        self.assertTrue(r["howServedCopy"]["savedAt"])
        # never seen: the offline page in the address's language
        self.assertIn("OFFLINE-ES", r["offlineEs"]["body"])
        self.assertIn("OFFLINE-EN", r["offlineEn"]["body"])
        # a server error → the copy; GitHub Pages' 404 → as it is, never kept
        self.assertIn("ONLINE", r["serverError"]["body"])
        self.assertEqual(r["notFound"]["status"], 404)
        self.assertNotIn(ORIGIN + B + "nope/", r["keptAfter404"])
        # no answer in time → the copy
        self.assertIn("ONLINE", r["slow"]["body"])
        # no answer in time and no copy → the offline page once NAV_GIVEUP has passed (not a blank wait); the page,
        # when it does come, is kept for "Try again"
        self.assertIn("OFFLINE-ES", r["hangNew"]["body"])
        self.assertTrue(r["hangNewKept"])
        # …while a page that starts answering between the 4 s and NAV_GIVEUP is shown itself
        self.assertIn("LATER", r["lateNew"]["body"])

    def test_forwarding_pages_are_kept_and_marked(self):
        # an old address's forwarding page (its meta refresh sends the visitor on: /meeting/, the old install page …)
        # is kept like any page, so an old link still forwards offline; x-gvlv-moved tells the offline page not to
        # list it (pwa.js offlineList) — a page of its own has no such mark
        r = self.r
        self.assertEqual(r["moved"], {"forwarding": "1", "page": None})
        self.assertIn("MOVED", r["movedOffline"]["body"])
        self.assertTrue(r["movedOffline"]["saved"])

    def test_only_the_sites_own_get_requests(self):
        for name, res in self.r["untouched"].items():
            with self.subTest(request=name):
                self.assertIsNone(res)

    def test_files_work_offline_once_seen(self):
        r = self.r
        self.assertEqual(r["cssOffline"]["status"], 200)
        self.assertEqual(r["imgOnline"]["body"], "IMG")
        self.assertEqual(r["imgOffline"]["body"], "IMG")
        self.assertIn("error", r["imgNever"])                                 # offline and never seen: a network error
        self.assertEqual(r["jsonOnline"]["body"], '{"v":1}')
        self.assertEqual(r["jsonOffline"]["body"], '{"v":1}')                 # any ?query: the same index
        self.assertEqual((r["parts"], r["partsKept"]), (["PARTS", "PARTS"], [True, False]))
        self.assertEqual(r["partsOther"], [None, "OTHER"])

    def test_save_key_pages(self):
        r = self.r
        replies = r["saveReplies"]
        self.assertEqual(replies[0]["type"], "SAVE_PROGRESS")
        done = replies[-1]
        self.assertEqual(done["type"], "SAVE_DONE")
        self.assertEqual(done["failed"], [B + "es/contribute/"])            # the page that could not be reached
        self.assertEqual(done["saved"], len(r["savePages"]) - 1)
        self.assertEqual(done["total"], len(r["savePages"]))                 # no page for this month yet: not counted
        for p in r["savePages"]:
            if p != "contribute/":
                self.assertIn(ORIGIN + B + "es/" + p, r["saved"])
        self.assertFalse(r["saveFetchedEnglish"])                            # only the visitor's language

    def test_the_stand_in_follows_the_daily_content(self):
        # The offline pages are fetched on install, and a new version installs only when the CODE changes — the daily
        # sync changes their "Join by phone" IDs and footer (config/site.yml, the synced data) without one. So pages
        # opened online bring the stand-in in their language up to date once a day, and /offline/ opened online
        # replaces it at once (its own answer: fetched once, not twice); it is never listed among the pages kept.
        s = self.r["standIn"]
        self.assertEqual(s["sameDay"], {"fetched": 1, "shown": "OFFLINE-EN"})           # fetched on install only
        self.assertEqual(s["nextDay"], {"fetchedEn": 2, "fetchedEs": 1, "en": "EN-NEW-ID", "es": "OFFLINE-ES"})
        self.assertEqual(s["spanishPage"], {"fetchedEs": 2, "es": "ES-NEW-ID"})         # a Spanish page: the Spanish one
        self.assertEqual(s["twoPagesAtOnce"], 1)                                          # pages opened in a row: one check
        self.assertEqual(s["opened"], {"fetched": 1, "shown": "EN-OPENED"})
        self.assertEqual(s["openedAgain"], "EN-OPENED-AGAIN")                            # a fresh copy too; ?query or not
        self.assertTrue(s["stamped"])
        self.assertEqual(s["inPages"], [])

    def test_an_address_without_its_last_slash(self):
        # "…/aagrapevine/es" (the Spanish Monthly poster prints it) and "…/es/meetings" typed: online GitHub Pages sends
        # them on to the address with the slash; offline they are the same page — its kept copy, or the stand-in in
        # the address's language (the Spanish one for "…/es", not the English one); nothing is kept twice
        r = self.r["noSlash"]
        self.assertEqual(r, {"es": "OFFLINE-ES", "esMeetings": "ES-MEETINGS", "meetings": "EN-MEETINGS", "esShop": "OFFLINE-ES",
                             "shop": "OFFLINE-EN", "esKept": "ES-HOME",
                             "kept": [B + "es/", B + "es/meetings/", B + "meetings/"]})


class Updates(unittest.TestCase):
    """UPDATE_JS: a new version taking over; the saved pages kept fresh. CARRY_JS: what it carries on from the old
    versions' caches (carryFiles)."""

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if Updates.r is None:
            Updates.r = {**run_js(self, UPDATE_JS, needs_modules=False, env={"PATH_PREFIX": B}, timeout=120),
                         **run_js(self, CARRY_JS, needs_modules=False, env={"PATH_PREFIX": B}, timeout=120)}
        self.r = Updates.r

    def test_reload_never_waits_for_the_open_tabs(self):
        # P5-1: activation used to download every open tab (and its files) again before any page could load — a
        # "Reload" after an update hung 10 s and more on a weak signal. Now the tabs are kept afterwards.
        u = self.r["update"]
        self.assertEqual(u["activate"], ["fulfilled"])
        self.assertEqual(u["reload"], "RELOADED")
        self.assertFalse(u["keptMeanwhile"])
        self.assertTrue(u["keptAfter"])

    def test_a_tab_that_never_answers_is_given_up(self):
        self.assertEqual(self.r["hang"], {"activate": ["fulfilled"], "kept": False})

    def test_saved_pages_older_than_a_week_are_fetched_again(self):
        # F-7: a page opened online starts a round over the saved pages: those saved over a week ago are fetched
        # again, one at a time; the first that fails ends the round (the signal is weak again)
        r = self.r["refresh"]
        self.assertEqual(r["weak"]["copies"], {"home": "NEW-home", "meetings": "OLD-meetings", "monthly": "OLD-monthly",
                                               "contribute": "OLD-contribute", "shop": "OLD-shop"})
        self.assertEqual(r["weak"]["asked"], ["accessibility/", "home", "meetings/"])
        self.assertEqual(r["soon"], ["accessibility/"])                       # at most every 6 hours
        # 7 hours later: the rest that is over a week old; a page now gone (404) keeps its copy; a fresh one is left
        self.assertEqual(r["later"]["asked"], ["accessibility/", "meetings/", "monthly/", "shop/"])
        self.assertEqual(r["later"]["copies"], {"home": "NEW-home", "meetings": "NEW-meetings", "monthly": "OLD-monthly",
                                                "contribute": "OLD-contribute", "shop": "NEW-shop"})
        self.assertTrue(r["stamped"])

    def test_a_new_copy_whose_files_did_not_come_leaves_the_old_one(self):
        # the old copy opens whole offline; the new one, without its new script, would not: it waits for the next round
        r = self.r["partial"]
        self.assertEqual(r["shop"], "OLD-shop")
        self.assertEqual(r["meetings"], "NEW-meetings")
        self.assertTrue(r["later"].startswith("NEW-shop"), r["later"])
        self.assertTrue(r["script"])

    def test_no_round_with_data_saver_on(self):
        # Round-7 review: the weekly round downloaded every saved page a week old (both languages: 32) with Data saver
        # on. It now starts only once the page the site answered says Data saver is off (pwa.js HOW_SERVED); an older
        # page's script says nothing — then the browser's own word (Save-Data, 2G); no word, or a stand-in: no round
        r = self.r["saver"]
        for case in ("on", "browser", "slow", "offline", "unsaid"):
            with self.subTest(case=case):
                self.assertEqual(r[case], ["accessibility/"])
        self.assertEqual(r["off"], ["accessibility/", "home", "meetings/", "shop/"])   # the visitor's "off" (over 2G)
        self.assertEqual(r["copies"], ["NEW", "NEW", "NEW"])

    def test_a_save_stops_the_round_and_none_runs_beside_it(self):
        # Round-7 review: the round and "Save key pages" downloaded the same pages side by side. The save lets the
        # round's download go (the round ends), and a page opened while it saves starts no round
        r = self.r["lock"]
        self.assertEqual(r["fetched"], {"home": 2, "meetings": 1, "shop": 1})   # home: the round's (let go), the save's
        self.assertEqual(r["during"], ["accessibility/"])
        self.assertEqual(r["copies"], ["NEW", "NEW", "NEW"])
        self.assertEqual(r["done"], "SAVE_DONE")

    def test_a_round_stopped_by_a_save_leaves_the_pruning_to_it(self):
        # the round had refreshed a page when the save stopped it: it doesn't prune the saved pages' files then — the
        # save is keeping pages and their new files at that moment (a file kept for a page not yet put back would go);
        # the save prunes once, at its end
        r = self.r["stoppedPrune"]
        self.assertEqual(r["prunes"], 1)
        self.assertEqual(r["copies"], ["NEW", "NEW", "NEW"])
        self.assertEqual(r["done"], "SAVE_DONE")

    def test_a_page_removed_meanwhile_is_not_put_back(self):
        # Round-7 review: a page removed while the round ran (last month's, by "Save key pages") came back seconds later
        r = self.r["removed"]
        self.assertEqual(r["asked"], ["accessibility/", "home", "contribute/", "shop/"])   # meetings/: gone before its turn
        self.assertEqual(r["saved"], ["home", "contribute/"])                               # shop/: gone while it downloaded

    def test_a_kept_pages_own_stylesheet_works_offline_after_new_versions(self):
        # Round-7 review (P5-2): a page area's own stylesheet (monthly.css …) came with a page opened online into the
        # static cache, which each new version replaced — offline, the page kept from before (not saved) lost its look.
        # Its stylesheets now go on into each new version's static cache. Since November 2026 the old app shell's
        # stylesheets go on too: main.css of a newer version is no stand-in (Home, the Library and Published writers
        # have their rules in sheets of their own — the old Home came out unstyled offline). Since round 38b its scripts
        # go on too, while it is kept: its copy names its version (x-gvlv-version), so t1's app shell scripts and its
        # monthly.js are here two updates on — with t2's app shell scripts (the old cache's own version)
        r = self.r["carry"]
        self.assertEqual((r["t2"], r["t3"]), (["fulfilled"], ["fulfilled"]))
        self.assertTrue(r["page"].endswith("NOV"), r["page"])                             # the copy kept from t1
        self.assertEqual((r["css"]["status"], r["css"]["body"]), (200, "/* monthly t1 */"))
        self.assertEqual(r["main"], "/* " + B + "assets/css/main.css?v=t1 */")            # the page's own version
        self.assertEqual(r["home"], "/* " + B + "assets/css/home.css?v=t1 */")
        self.assertEqual(r["caches"], ["gvlv-shell-t3", "gvlv-static-t3"])                 # the old versions' caches: gone
        self.assertEqual(r["mark"], "t1")
        self.assertEqual(r["js"], "/* monthly */")
        self.assertEqual(r["app"], "/* " + B + "assets/js/app.js?v=t1 */")
        self.assertEqual(r["poster"], "/* html-to-image */")                             # CARRY_TOO, like a stylesheet
        css = B + "assets/css/"
        self.assertEqual(r["static"], sorted([css + "home.css?v=t1", css + "home.css?v=t2", css + "main.css?v=t1",
                                              css + "main.css?v=t2", css + "monthly.css?v=t1", *shell_scripts("t1"),
                                              *shell_scripts("t2"), B + "assets/js/monthly.js?v=t1",
                                              B + "assets/vendor/html-to-image.js"]))

    def test_a_kept_pages_own_scripts_work_offline_after_an_update(self):
        # Round 38: after an update, a page kept from before (not saved: Events, Meetings, Photos, the Library …) opened
        # offline with its look but without its own scripts — committee.js, monthly.js, booth.js, library.js were in
        # the old version's static cache only, and a newer app.js stood in for its own (the last resort: any version of
        # the same file). Now the scripts of the versions the kept copies name go on into the new static cache, and so
        # do the old cache's own version's (a copy kept before round 38b names none) and the new version's that the old
        # worker fetched while the new one waited (the site already sent the new pages — kept here, as by the worker
        # live before round 38b, with no version named: only the new version's own rule carries its monthly.js); only
        # the site's own — never another GitHub Pages project's file or another site's
        r = self.r["scripts"]
        self.assertEqual(r["activate"], ["fulfilled"])
        self.assertTrue(r["page"].endswith("EVENTS"), r["page"])                          # the copy kept from t1
        self.assertEqual(r["own"], "/* committee t1 */")
        self.assertEqual(r["app"], "/* " + B + "assets/js/app.js?v=t1 */")                # its own version's, not t2's
        self.assertEqual(r["alpine"], "/* " + B + "assets/vendor/alpine.min.js?v=t1 */")
        self.assertEqual(r["unmarked"], "/* library t1 */")
        self.assertTrue(r["waited"]["page"].endswith("DEC"), r["waited"])                  # kept while t2 waited
        self.assertEqual(r["waited"]["js"], "/* monthly t2 */")
        self.assertIn(B + "assets/js/committee.js?v=t1", r["static"])
        self.assertEqual([u for u in r["static"] if "another-project" in u or "elsewhere" in u], [])

    def test_old_scripts_never_pile_up(self):
        # Events opened again online (kept anew, as t2's page), then the next update: no copy kept names t1 any more (the
        # Library's names none: one update only) — t1's scripts go no further; t2's (its app shell's, the one a page
        # kept while t2 waited asks for, Events' new one) go on into t3's static cache
        r = self.r["scripts"]["next"]
        self.assertEqual(r["t1"], [])
        self.assertEqual(r["t2"], sorted([*shell_scripts("t2"), B + "assets/js/monthly.js?v=t2", B + "assets/js/committee.js?v=t2"]))

    def test_a_script_shared_with_a_saved_page_goes_on_too(self):
        # Round-38b review: Events kept (opened, not saved) beside Meetings saved — the browser's committee.js came from
        # the saved pages' copy (gvlv-saved-assets-v1), so no static cache held it and carryFiles had none to carry;
        # once the saved pages were saved again under the new version, the prune deleted it, and offline the old Events
        # ran the NEW committee.js (the last resort: any version of the same file). Now the prune moves a ?v= file whose
        # version a kept copy still names into the static cache instead; a file of a version no copy names, and another
        # GitHub Pages project's, still go; and once no kept copy names t1, the next update takes it no further
        r = self.r["shared"]
        self.assertFalse(r["t1static"])                                                   # (the case itself)
        self.assertTrue(r["page"].endswith("EVENTS"), r["page"])                          # the copy kept from t1 …
        self.assertEqual(r["own"], "/* committee t1 */")                                  # … with its own script
        self.assertTrue(r["saved"].endswith("MEETINGS-2"), r["saved"])
        self.assertEqual(r["saved2"], "/* committee t2 */")
        self.assertEqual(r["static"], [B + "assets/js/committee.js?v=t1"])
        self.assertNotIn(B + "assets/js/committee.js?v=t1", r["assets"])
        self.assertIn(B + "assets/js/committee.js?v=t2", r["assets"])
        self.assertEqual([u for u in r["assets"] if "old.js" in u or "another-project" in u], [])
        self.assertEqual(r["next"], [])

    def test_a_full_device_still_lets_the_unneeded_files_go(self):
        # Round-38b review (2nd): the same, but this version's static cache takes nothing more (QuotaExceededError).
        # The move to it used to stop the whole prune at the first file (committee.js?v=t1): that file and every one
        # after it (old.js?v=t0) stayed in the saved pages' cache. Before round 38b pruning only deleted, so it freed
        # room exactly when room was short; now the move is best effort, file by file, and they still go
        r = self.r["full"]
        self.assertEqual(r["reply"], "SAVE_DONE")
        self.assertEqual(r["static"], [])                                                 # (nothing could be moved)
        self.assertNotIn(B + "assets/js/committee.js?v=t1", r["assets"])
        self.assertNotIn(B + "assets/js/old.js?v=t0", r["assets"])
        self.assertIn(B + "assets/js/committee.js?v=t2", r["assets"])

    def test_the_static_cap_holds_when_many_files_go_on(self):
        # 150 scripts of the old version and its app shell's: the static cache keeps its 120 — the oldest go first (the
        # app shell's own files, carried last, stay)
        r = self.r["cap"]
        self.assertEqual(r["activate"], ["fulfilled"])
        self.assertEqual((r["n"], r["limit"]), (120, 120))
        # (p38 until round 56, when the hero's script left the app shell: one more of the others fits)
        self.assertEqual(r["first"], "assets/js/p37.js?v=t1")
        self.assertEqual(r["has"], ["assets/js/p149.js?v=t1", "assets/js/app.js?v=t1", "assets/css/main.css?v=t1"])

    def test_old_stylesheets_never_pile_up(self):
        # after five new versions: the copies of the last three older ones (t6's own are in its shell), oldest first —
        # the first to go at the static cache's cap; of the scripts only the last older version's (t5's app shell: no page
        # kept names an older one)
        r = self.r["copies"]
        self.assertEqual(r["main"], [B + f"assets/css/main.css?v={v}" for v in ("t3", "t4", "t5")])
        self.assertEqual(r["home"], [B + f"assets/css/home.css?v={v}" for v in ("t3", "t4", "t5")])
        self.assertEqual(r["t3"], "/* " + B + "assets/css/main.css?v=t3 */")
        self.assertEqual(r["scripts"], shell_scripts("t5"))

    def test_old_scripts_go_on_at_most_three_copies(self):
        # Round-38 review: pages kept under each of five versions (each copy naming its own) — every old version's
        # scripts are still asked for, yet at most CARRY_COPIES (3) copies of one script go on, the newest, oldest
        # first; the stylesheets as without those pages
        r = self.r["copiesKept"]
        self.assertEqual(r["marks"], ["t1", "t2", "t3", "t4", "t5"])
        self.assertEqual(r["app"], [B + f"assets/js/app.js?v={v}" for v in ("t3", "t4", "t5")])
        self.assertEqual(r["scripts"], sorted([*shell_scripts("t3"), *shell_scripts("t4"), *shell_scripts("t5")]))
        self.assertEqual(r["main"], [B + f"assets/css/main.css?v={v}" for v in ("t3", "t4", "t5")])
        self.assertEqual(r["home"], [B + f"assets/css/home.css?v={v}" for v in ("t3", "t4", "t5")])


# A month page's calendar file (class MonthCalendar): its own world, same harness.
CALENDAR_JS = HARNESS_JS + r"""
const parts = new Intl.DateTimeFormat("en-US", { timeZone: "America/Chicago", year: "numeric", month: "2-digit" }).formatToParts(new Date());
const MONTH = parts.find((x) => x.type === "year").value + "-" + parts.find((x) => x.type === "month").value;
const PAGE = B + "monthly/" + MONTH + "/", ICS = PAGE + "neta65-grapevine-" + MONTH + "-en.ics";
const OLD_PAGE = B + "monthly/2020-01/", OLD_ICS = OLD_PAGE + "neta65-grapevine-2020-01-en.ics";
const FEED = B + "events.ics", ELSEWHERE = B + "monthly/2020-02/neta65-grapevine-2020-02-en.ics";
const cal = (v) => ({ body: "BEGIN:VCALENDAR\r\nX-V:" + v + "\r\nEND:VCALENDAR\r\n", ct: "text/calendar; charset=utf-8" });
const w = world();
shellOnline(w);
await w.lifecycle("install");
for (const p of w.CONFIG.save.filter((p) => !p.includes("{month}"))) w.page(B + p, { body: html(p || "home") });
w.page(PAGE, { body: html("Month", `<a class="link" href="${ICS}" type="text/calendar">Add this month's dates</a> ` +
                                    `<a href="${FEED}">every event</a> <a href="${ELSEWHERE}">another month</a> MONTH`) });
w.page(ICS, cal(1));
w.page(FEED, cal("FEED"));
// last month's page, saved last month, with its calendar file: both go with this save (dropOldMonths, the prune)
await (await w.cache("gvlv-saved-v1")).put(ORIGIN + OLD_PAGE, new Response(html("Old", `<a href="${OLD_ICS}">Add</a>`), { headers: { "content-type": "text/html" } }));
await (await w.cache("gvlv-saved-assets-v1")).put(ORIGIN + OLD_ICS, new Response("OLD"));
R.reply = (await w.message({ type: "SAVE", lang: "en" })).at(-1);
R.assets = ((await w.keys("gvlv-saved-assets-v1")) || []).filter((u) => u.endsWith(".ics")).map((u) => u.slice(ORIGIN.length));
const asked = (u) => w.fetched.filter((x) => x === ORIGIN + u).length;
R.feedAsked = asked(FEED);
// online: the site's answer, which becomes the copy
w.page(ICS, cal(2));
R.online = (await w.request(ICS)).body;
// a tap on the page's link is a NAVIGATION to the file: the same route (never the page handler)
R.onlineTap = (await w.request(ICS, { navigate: true })).body;
// offline: the copy; the feed and a month not saved are not answered by the worker (straight to the network)
for (const u of [ICS, FEED, ELSEWHERE]) w.net.delete(ORIGIN + u);
R.offline = await w.request(ICS);
R.offlineTap = await w.request(ICS, { navigate: true });
// a month not saved, its link tapped offline: the offline page, as for any page not saved
R.elsewhereTap = await w.request(ELSEWHERE, { navigate: true });
R.feed = await w.request(FEED);
w.page(ELSEWHERE, cal("ELSEWHERE"));
R.elsewhere = (await w.request(ELSEWHERE)).body;
R.assetsAfter = ((await w.keys("gvlv-saved-assets-v1")) || []).filter((u) => u.endsWith(".ics")).map((u) => u.slice(ORIGIN.length));
// the month page opened online again: its calendar file is fetched again with it (a saved page stays fresh)
w.page(PAGE, { body: html("Month", `<a href="${ICS}">Add</a> MONTH-2`) });
w.page(ICS, cal(3));
await w.request(PAGE, { navigate: true });
w.net.delete(ORIGIN + ICS);
R.refreshed = (await w.request(ICS)).body;
R.month = MONTH;

/* ---------------- the site's zone (config/site.yml site.timezone): "this month" is the month there ---------------- */
R.zones = {};
for (const tz of [null, "America/Chicago", "Pacific/Kiritimati", "Pacific/Pago_Pago"]) {
  const code = SW.render({ build: { version: "t1" }, collections: { all: [] }, site: tz ? { timezone: tz } : {} });
  const ctx = vm.createContext({ self: { addEventListener() {}, location: { origin: ORIGIN } }, console, URL, Request, Response, Headers });
  vm.runInContext(code, ctx);
  // 2026-10-31 12:00 UTC: still October in Central time and in Samoa, already November on Kiritimati (UTC+14)
  vm.runInContext("{ const D = Date; Date = class extends D { constructor(...a) { if (a.length) super(...a); else super(D.UTC(2026, 9, 31, 12)); } }; }", ctx);
  R.zones[tz || "none"] = [vm.runInContext("CONFIG.tz", ctx), vm.runInContext("chicagoMonth()", ctx)];
}
out(R);
"""


# (round 39, N8-2) A month page's picture maker (class SavedPictureMaker): its own world, same harness.
PICTURE_JS = HARNESS_JS + r"""
const parts = new Intl.DateTimeFormat("en-US", { timeZone: "America/Chicago", year: "numeric", month: "2-digit" }).formatToParts(new Date());
const MONTH = parts.find((x) => x.type === "year").value + "-" + parts.find((x) => x.type === "month").value;
const PAGE = B + "monthly/" + MONTH + "/", LIB = B + "assets/vendor/html-to-image.js";
const button = `<button type="button" hidden data-mp-download data-sw-keep="${LIB}">Download image (PNG)</button>`;
const keptLib = async (w) => ((await w.keys("gvlv-saved-assets-v1")) || []).includes(ORIGIN + LIB);
const w = world();
shellOnline(w);
await w.lifecycle("install");
for (const p of w.CONFIG.save.filter((p) => !p.includes("{month}"))) w.page(B + p, { body: html(p || "home") });
w.page(PAGE, { body: html("Month", button + " MONTH") });
w.page(LIB, { body: "/* html-to-image */", ct: "text/javascript" });
R.reply = (await w.message({ type: "SAVE", lang: "en" })).at(-1).type;
R.kept = await keptLib(w);                               // saved with the page, never used online
R.asked = w.fetched.filter((x) => x === ORIGIN + LIB).length;
// offline: the button's first use loads it from the saved pages' files
w.net.delete(ORIGIN + LIB);
const off = await w.request(LIB);
R.offline = { status: off.status, body: off.body };
// saved again while the month page still names it: it stays (pruneSavedAssets)
w.page(LIB, { body: "/* html-to-image */", ct: "text/javascript" });
await w.message({ type: "SAVE", lang: "en" });
R.keptAgain = await keptLib(w);
// the page no longer names it (saved again): it goes with the next prune
w.page(PAGE, { body: html("Month", "no button MONTH") });
await w.message({ type: "SAVE", lang: "en" });
R.keptAfter = await keptLib(w);
out(R);
"""


class SavedPictureMaker(unittest.TestCase):
    """(round 39, N8-2) A month page saved for offline use ("Save key pages") but never used for its picture online:
    offline, "Download image (PNG)" failed — the picture maker (assets/vendor/html-to-image.js) is loaded on first
    use, and only the files a page's <script> and <link> name were kept with it. The page now names it on the button
    (data-sw-keep), so it is kept with the page (gvlv-saved-assets-v1) and answered offline, and pruned once no saved
    page names it."""

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if SavedPictureMaker.r is None:
            SavedPictureMaker.r = run_js(self, PICTURE_JS, needs_modules=False, env={"PATH_PREFIX": B}, timeout=120)
        self.r = SavedPictureMaker.r

    def test_kept_with_the_page_and_there_offline(self):
        r = self.r
        self.assertEqual(r["reply"], "SAVE_DONE")
        self.assertTrue(r["kept"], "saved with the month page")
        self.assertEqual(r["asked"], 1)
        self.assertEqual(r["offline"], {"status": 200, "body": "/* html-to-image */"})

    def test_pruned_with_its_page(self):
        self.assertTrue(self.r["keptAgain"], "kept while a saved page names it")
        self.assertFalse(self.r["keptAfter"], "gone once no saved page names it")


class MonthCalendar(unittest.TestCase):
    """A month page saved for offline use opens its own calendar file ("Add October's dates to my calendar") offline
    too: the file is kept with the page (in gvlv-saved-assets-v1, pruned with it); the big /events.ics feeds and a
    month not saved are never kept nor answered by the worker. And "this month" is the month in the site's zone."""

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if MonthCalendar.r is None:
            MonthCalendar.r = run_js(self, CALENDAR_JS, needs_modules=False, env={"PATH_PREFIX": B}, timeout=120)
        self.r = MonthCalendar.r

    def test_the_month_file_is_saved_with_its_page(self):
        r, m = self.r, self.r["month"]
        self.assertEqual(r["reply"]["type"], "SAVE_DONE")
        self.assertEqual(r["assets"], [f"{B}monthly/{m}/neta65-grapevine-{m}-en.ics"], "last month's went with its page")
        self.assertEqual(r["feedAsked"], 0, "the feed a saved page links is never fetched for it")

    def test_online_the_site_offline_the_copy(self):
        r = self.r
        self.assertIn("X-V:2", r["online"])
        self.assertEqual(r["offline"]["status"], 200)
        self.assertIn("X-V:2", r["offline"]["body"], "the copy the last online answer left")
        # the link tapped (a navigation): the file too — online the site's, offline the copy, never the offline page
        self.assertIn("X-V:2", r["onlineTap"])
        self.assertEqual(r["offlineTap"]["status"], 200)
        self.assertIn("X-V:2", r["offlineTap"]["body"])
        self.assertNotIn("OFFLINE-EN", r["offlineTap"]["body"])
        self.assertIn("X-V:3", r["refreshed"], "the page opened online again brings its file up to date")

    def test_feeds_and_months_not_saved_are_left_alone(self):
        r, m = self.r, self.r["month"]
        self.assertIsNone(r["feed"], "/events.ics: not answered by the worker")
        self.assertIn("X-V:ELSEWHERE", r["elsewhere"], "a month not saved: the network")
        self.assertIn("OFFLINE-EN", r["elsewhereTap"]["body"], "its link tapped offline: the offline page")
        self.assertEqual(r["assetsAfter"], [f"{B}monthly/{m}/neta65-grapevine-{m}-en.ics"], "and never kept")

    def test_this_month_is_the_month_in_the_sites_zone(self):
        self.assertEqual(self.r["zones"], {"none": ["America/Chicago", "2026-10"], "America/Chicago": ["America/Chicago", "2026-10"],
                                           "Pacific/Kiritimati": ["Pacific/Kiritimati", "2026-11"],
                                           "Pacific/Pago_Pago": ["Pacific/Pago_Pago", "2026-10"]})


# (round 41b, L1) Kept forwarding pages that lead to each other (class Circles): its own world, same harness.
CIRCLE_JS = HARNESS_JS + r"""
const DAY = 864e5, T0 = Date.now() - 30 * DAY;
const fwd = (to, words) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><script>location.replace("${to}" + location.search + location.hash);</script>` +
  `<meta http-equiv="refresh" content="0; url=${to}"><title>Moved</title></head><body>${words}</body></html>`;
// a copy as the worker keeps it (stamp), `days` after T0; moved: a forwarding page
async function keep(w, path, body, days, { name = "gvlv-pages-v1", moved = true } = {}) {
  await (await w.cache(name)).put(ORIGIN + path, new Response(body, { headers: { "content-type": "text/html; charset=utf-8",
    "x-gvlv-saved": new Date(T0 + days * DAY).toISOString(), ...(moved ? { "x-gvlv-moved": "1" } : {}) } }));
}
const DOCS = B + "documents/", PORT = B + "portfolio/", LIB = B + "library/";
async function fresh() { const w = world(); shellOnline(w); await w.lifecycle("install"); return w; }
const kept = async (w, name = "gvlv-pages-v1") => ((await w.keys(name)) || []).map((u) => u.slice((ORIGIN + B).length - 1));
const go = async (w, path, o = {}) => marker(await w.request(path, { navigate: true, ...o }));
// round 41: /documents/ (kept before) forwarded to /portfolio/, /portfolio/ (kept after) forwards to /documents/
const circle = async (w, o) => { await keep(w, DOCS, fwd(PORT, "OLD-DOCS-STUB"), 0, o); await keep(w, PORT, fwd(DOCS, "NEW-PORTFOLIO-STUB"), 20, o); };

// 1. offline, the old Portfolio address: its forwarding page (true) answers, the page it leads to has no copy
let w = await fresh();
await circle(w);
R.port = { port: await go(w, PORT), docs: await go(w, DOCS), again: await go(w, PORT), kept: await kept(w) };
// 2. offline, Documents itself: the offline page at once
w = await fresh();
await circle(w);
R.docs = { docs: await go(w, DOCS), kept: await kept(w) };
// 3. online, Documents hangs (signal bars, no data): the offline page — and a server error is not the old stub either
w = await fresh();
await circle(w);
w.page(DOCS, "hang");
w.fast = true;
R.hang = { docs: await go(w, DOCS, { settle: false }) };
w.fast = false;
w = await fresh();
await circle(w);
w.page(DOCS, { status: 503, body: html("Trouble", "TROUBLE") });
R.error = { docs: await go(w, DOCS) };
// 4. the visitor opens the old Portfolio address online while Documents is out of reach: the new forwarding page is kept
// over the old Portfolio page; then the old /documents/ copy never answers
w = await fresh();
await keep(w, DOCS, fwd(PORT, "OLD-DOCS-STUB"), 0);
await keep(w, PORT, html("Portfolio", "OLD-PORTFOLIO"), 1, { moved: false });
R.before = { docs: await go(w, DOCS), port: await go(w, PORT), kept: await kept(w) };   // offline: the old pages, as they were
w.page(PORT, { body: fwd(DOCS, "NEW-PORTFOLIO-STUB") });
R.online = { port: await go(w, PORT), docs: await go(w, DOCS), kept: await kept(w) };
// 5. the same, kept by the new version itself: the Portfolio tab open while it took over (keepOpenTabs)
w = await fresh();
await keep(w, DOCS, fwd(PORT, "OLD-DOCS-STUB"), 0);
w.page(PORT, { body: fwd(DOCS, "NEW-PORTFOLIO-STUB") });
w.wins.push({ url: ORIGIN + PORT });
await w.lifecycle("activate");
await w.settled();
w.net.delete(ORIGIN + PORT);
R.tab = { port: await go(w, PORT), docs: await go(w, DOCS) };
// 6. both among the pages saved for offline use
w = await fresh();
await circle(w, { name: "gvlv-saved-v1" });
R.saved = { docs: await go(w, DOCS), port: await go(w, PORT), kept: await kept(w, "gvlv-saved-v1") };
// 7. a third address leading into the circle: the newest of the circle stays true
w = await fresh();
await circle(w);
await keep(w, LIB, fwd(DOCS, "LIBRARY-STUB"), 21);
R.into = { lib: await go(w, LIB), kept: await kept(w) };
// 8. an old link still works offline: a forwarding page to a page kept, to one not kept, and one to another forwarding page
w = await fresh();
await keep(w, B + "meeting/", fwd(B + "meetings/", "MEETING-STUB"), 0);
await keep(w, B + "expenses/", fwd(B + "tracker/#summary", "EXPENSES-STUB"), 0);
await keep(w, B + "monthly/2025-01/", fwd(B + "monthly/", "MONTH-STUB"), 0);
await keep(w, B + "old/", fwd(B + "meeting/", "OLD-STUB"), 0);
await keep(w, B + "meetings/", html("Meetings", "MEETINGS"), 1, { moved: false });
R.normal = { meeting: await go(w, B + "meeting/"), expenses: await go(w, B + "expenses/"), month: await go(w, B + "monthly/2025-01/"),
             old: await go(w, B + "old/"), meetings: await go(w, B + "meetings/"), kept: await kept(w) };
// 9. a new version INSTALLS on a device whose older worker is still in charge: it takes the circle apart at once; what is
// no circle stays
w = world({ v: "t2" });
shellOnline(w);
await circle(w);
await keep(w, B + "meeting/", fwd(B + "meetings/", "MEETING-STUB"), 0);
await keep(w, LIB, fwd(DOCS, "LIBRARY-STUB"), 21);
R.install = { done: await w.lifecycle("install"), kept: await kept(w) };
// …first of all: also when a required file then fails, or never comes (a weak signal)
for (const how of ["offline", "hang"]) {
  w = world({ v: "t2" });
  shellOnline(w);
  w.net.set(ORIGIN + w.CONFIG.required[0], how);
  await circle(w);
  const done = w.lifecycle("install");
  const end = how === "hang" ? "waits" : await done;
  await new Promise((r) => setTimeout(r, 50));
  R["install_" + how] = { done: end, kept: await kept(w) };
}
out(R);
"""


class Circles(unittest.TestCase):
    """(round 41b, L1) Until round 41 /documents/ was a forwarding page to /portfolio/; since then /portfolio/ forwards to
    /documents/. A device that had kept the old /documents/ went back and forth between the two kept forwarding pages
    for good (hundreds of times a minute, nothing to read) when Documents could not answer — offline, or on a signal
    that hangs. Kept forwarding pages are followed first now (sw-core.js keptCopy): a circle loses its oldest copy and
    the page has no copy — the offline page answers. Every other forwarding page answers as before."""

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if Circles.r is None:
            Circles.r = run_js(self, CIRCLE_JS, needs_modules=False, env={"PATH_PREFIX": B}, timeout=120)
        self.r = Circles.r

    def test_offline_the_old_address_ends_on_a_readable_page(self):
        r = self.r
        self.assertEqual(r["port"], {"port": "NEW-PORTFOLIO-STUB", "docs": "OFFLINE-EN", "again": "NEW-PORTFOLIO-STUB",
                                     "kept": ["/portfolio/"]}, "the newer forwarding page stays, the older one goes")
        self.assertEqual(r["docs"], {"docs": "OFFLINE-EN", "kept": ["/portfolio/"]})

    def test_a_signal_that_hangs_or_a_server_error_gives_no_old_stub(self):
        self.assertEqual(self.r["hang"], {"docs": "OFFLINE-EN"})
        self.assertEqual(self.r["error"], {"docs": "TROUBLE"})

    def test_kept_while_documents_was_out_of_reach(self):
        r = self.r
        # (nothing new kept yet: the old forwarding page and the old Portfolio page, as before the change)
        self.assertEqual(r["before"], {"docs": "OLD-DOCS-STUB", "port": "OLD-PORTFOLIO", "kept": ["/documents/", "/portfolio/"]})
        self.assertEqual(r["online"], {"port": "NEW-PORTFOLIO-STUB", "docs": "OFFLINE-EN", "kept": ["/portfolio/"]})
        self.assertEqual(r["tab"], {"port": "NEW-PORTFOLIO-STUB", "docs": "OFFLINE-EN"}, "an open tab kept after an update")

    def test_saved_pages_and_a_third_address(self):
        r = self.r
        self.assertEqual(r["saved"], {"docs": "OFFLINE-EN", "port": "NEW-PORTFOLIO-STUB", "kept": ["/portfolio/"]})
        self.assertEqual(r["into"], {"lib": "LIBRARY-STUB", "kept": ["/portfolio/", "/library/"]})

    def test_an_old_link_still_works_offline(self):
        self.assertEqual(self.r["normal"], {"meeting": "MEETING-STUB", "expenses": "EXPENSES-STUB", "month": "MONTH-STUB", "old": "OLD-STUB",
                                            "meetings": "MEETINGS",
                                            "kept": ["/meeting/", "/expenses/", "/monthly/2025-01/", "/old/", "/meetings/"]})

    def test_a_new_version_takes_circles_apart_as_it_installs(self):
        self.assertEqual(self.r["install"], {"done": ["fulfilled"], "kept": ["/portfolio/", "/meeting/", "/library/"]})
        # (the device with the circle is the one with the weak signal: an install that fails, or hangs, has healed it too)
        self.assertEqual(self.r["install_offline"], {"done": ["rejected"], "kept": ["/portfolio/"]})
        self.assertEqual(self.r["install_hang"], {"done": "waits", "kept": ["/portfolio/"]})


# (round 41b, L2) An index asked for by its content version, ?v= (class VersionedIndex): its own world, same harness.
VERSIONED_JS = HARNESS_JS + r"""
const IX = B + "library-index.json", OTHER = B + "search-index.json";
const json = (v, o = {}) => ({ body: JSON.stringify({ list: v }), ct: "application/json", ...o });
const list = (r) => (r.error ? "error" : JSON.parse(r.body).list);
const kept = async (w) => ((await w.keys("gvlv-data-v1")) || []).map((u) => u.slice((ORIGIN + B).length));
const ask = async (w, path, o) => list(await w.request(path, o));
// a request that never answers: the worker's copy (w.fast: its 6 s are over at once), or "waits" where it has none to give
const hangs = (w, path) => Promise.race([ask(w, path, { settle: false }), new Promise((r) => setTimeout(r, 300, "waits"))]);
// 1. a list kept by a worker from before (under its plain address), then this one: the weak signal waits for the version
// asked for; offline the kept copy is better than nothing (library.js looks at which one it is)
let w = world();
await (await w.cache("gvlv-data-v1")).put(ORIGIN + IX, new Response(JSON.stringify({ list: "old" }), { headers: { "content-type": "application/json" } }));
let answer;
w.page(IX + "?v=aaa", json("aaa", { wait: new Promise((r) => { answer = r; }) }));
w.fast = true;                                            // (the 6 s are over at once)
setTimeout(() => answer(), 30);
R.slow = { got: await ask(w, IX + "?v=aaa"), kept: await kept(w) };
w.fast = false;
// 2. offline: that version, another one (the copy there is), no version
for (const k of [...w.net.keys()]) w.net.delete(k);
R.offline = { own: await ask(w, IX + "?v=aaa"), other: await ask(w, IX + "?v=bbb"), plain: await ask(w, IX) };
// 3. its own copy answers after 6 s, as any index; a server error gives it too
w.page(IX + "?v=aaa", "hang");
w.fast = true;
R.hangOwn = await ask(w, IX + "?v=aaa", { settle: false });
w.fast = false;
w.page(IX + "?v=aaa", { status: 503, body: "Trouble" });
w.page(IX + "?v=bbb", { status: 503, body: "Trouble" });
R.error = { own: await ask(w, IX + "?v=aaa"), other: await ask(w, IX + "?v=bbb") };
// 4. the next version kept: the old copy goes (never two); one asked for without a version (an older page) too
w.page(IX + "?v=bbb", json("bbb"));
R.next = { got: await ask(w, IX + "?v=bbb"), kept: await kept(w) };
w.page(IX, json("ccc"));
R.plain = { got: await ask(w, IX), kept: await kept(w) };
// 5. an index without a version: as before — its copy after 6 s, whatever the ?query
w.page(OTHER, json("s1"));
await ask(w, OTHER);
w.page(OTHER + "?x=2", "hang");
w.fast = true;
R.search = { got: await ask(w, OTHER + "?x=2", { settle: false }), kept: await kept(w) };
w.fast = false;
// 6. the Texas writers archive: its ?v= is for the browser's own HTTP cache — one copy under the address without it, which
// answers after 6 s whatever version is asked for: kept by an older worker (or saved with the key pages, 7), opened online
const ARCS = ["published/texas-archive.json", "es/published/texas-archive.json"];
R.archive = {};
for (const arc of ARCS) {
  w = world();
  await (await w.cache("gvlv-data-v1")).put(ORIGIN + B + arc, new Response(JSON.stringify({ list: "kept" }), { headers: { "content-type": "application/json" } }));
  w.page(B + arc + "?v=aaa", "hang");
  w.fast = true;
  const x = { hang: await hangs(w, B + arc + "?v=aaa") };
  w.fast = false;
  w.page(B + arc + "?v=aaa", { status: 503, body: "Trouble" });
  x.error = await ask(w, B + arc + "?v=aaa");
  w.page(B + arc + "?v=aaa", json("aaa"));
  x.online = { got: await ask(w, B + arc + "?v=aaa"), kept: await kept(w) };
  w.page(B + arc + "?v=bbb", "hang");
  w.fast = true;
  x.next = { got: await hangs(w, B + arc + "?v=bbb"), kept: await kept(w) };
  w.fast = false;
  R.archive[arc] = x;
}
// 7. "Save key pages for offline": one copy of each, the newest — on a new device, and over the one opened online before
w = world();
w.CONFIG.files = ARCS;                                    // (sw.11ty.js lists them with /published/: test_published_archive)
for (const arc of ARCS) w.page(B + arc, json("saved"));
await w.message({ type: "SAVE", lang: "en" });
R.save = { kept: await kept(w) };
w.page(B + ARCS[0] + "?v=aaa", "hang");
w.fast = true;
R.save.hang = await hangs(w, B + ARCS[0] + "?v=aaa");
w.fast = false;
w.page(B + ARCS[0] + "?v=aaa", json("opened"));
R.save.opened = { got: await ask(w, B + ARCS[0] + "?v=aaa"), kept: await kept(w) };
for (const arc of ARCS) w.page(B + arc, json("saved again"));           // (a new deploy, with other stories)
await w.message({ type: "SAVE", lang: "en" });
w.page(B + ARCS[0] + "?v=aaa", "offline");
R.save.again = { got: await ask(w, B + ARCS[0] + "?v=bbb"), kept: await kept(w) };
out(R);
"""


class VersionedIndex(unittest.TestCase):
    """(round 41b, L2) The round-41 Documents page was filled from the OLD Library's list on a weak signal: the same
    address, and the kept copy answers after 6 s. It asks for its own list by its version (?v=) now: the worker waits
    for it unless it kept that very one; one copy at a time; offline the kept copy still answers."""

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if VersionedIndex.r is None:
            VersionedIndex.r = run_js(self, VERSIONED_JS, needs_modules=False, env={"PATH_PREFIX": B}, timeout=120)
        self.r = VersionedIndex.r

    def test_a_weak_signal_waits_for_the_version_asked_for(self):
        self.assertEqual(self.r["slow"], {"got": "aaa", "kept": ["library-index.json?v=aaa"]}, "never the old copy after 6 s")

    def test_offline_the_kept_copy_answers(self):
        self.assertEqual(self.r["offline"], {"own": "aaa", "other": "aaa", "plain": "aaa"})
        self.assertEqual(self.r["hangOwn"], "aaa", "its own version's copy, after 6 s")
        self.assertEqual(self.r["error"], {"own": "aaa", "other": "aaa"})

    def test_versions_never_pile_up(self):
        self.assertEqual(self.r["next"], {"got": "bbb", "kept": ["library-index.json?v=bbb"]})
        self.assertEqual(self.r["plain"], {"got": "ccc", "kept": ["library-index.json"]})

    def test_an_index_without_a_version_is_as_before(self):
        self.assertEqual(self.r["search"], {"got": "s1", "kept": ["library-index.json", "search-index.json"]})

    def test_the_writers_archive_answers_on_a_signal_that_hangs(self):
        """/published/ asks for texas-archive.json?v=… too: the first form of the rule (every index with a ?v=) waited for
        that version while the copy of an older worker, or of "Save key pages for offline", lay under the plain address —
        "The stories from the rest of Texas didn't load" after 20 s, with the file on the device."""
        for arc in ("published/texas-archive.json", "es/published/texas-archive.json"):
            with self.subTest(arc=arc):
                self.assertEqual(self.r["archive"][arc], {
                    "hang": "kept", "error": "kept", "online": {"got": "aaa", "kept": [arc]}, "next": {"got": "aaa", "kept": [arc]}})

    def test_a_saved_archive_is_the_one_that_answers(self):
        arcs = ["es/published/texas-archive.json", "published/texas-archive.json"]
        r = self.r["save"]
        with self.subTest("saved, never opened: its copy after 6 s"):
            self.assertEqual((sorted(r["kept"]), r["hang"]), (arcs, "saved"))
        with self.subTest("opened online: in the same place"):
            self.assertEqual((r["opened"]["got"], sorted(r["opened"]["kept"])), ("opened", arcs))
        with self.subTest("saved again after a deploy: one copy, the newest answers offline"):
            self.assertEqual((r["again"]["got"], sorted(r["again"]["kept"])), ("saved again", arcs))


MEDIA = B + "about/booth/media/"
SHOW = B + "about/booth.json"
VIDEO = "0123456789" * 100                                   # the saved video in BOOTH_JS: byte i is the digit i % 10


def done(n_saved: int, total: int, failed: list[str], size: int, **why: bool) -> dict:
    return {"type": "BOOTH_DONE", "saved": n_saved, "total": total, "failed": failed, "bytes": size, **why}


class Booth(unittest.TestCase):
    """The booth display's offline copy (BOOTH_JS): gvlv-booth-v1, the messages BOOTH_SAVE / BOOTH_STATUS / BOOTH_CLEAR,
    the photos and videos answered from the copy (byte ranges too), the show (/about/booth.json) network first."""

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if Booth.r is None:
            Booth.r = run_js(self, BOOTH_JS, needs_modules=False, env={"PATH_PREFIX": B}, timeout=120)
        self.r = Booth.r
        self.b = self.r["booth"]

    def test_save_reports_progress_after_each_page_and_file(self):
        # 2 pages + 5 files of ours (other sites, another Pages project, a file listed twice — once by its address from
        # the base — are left out: never fetched, never counted); BOOTH_PROGRESS at once and after each; bytes = the
        # files kept so far (16 + 1000 + 300 + 50); the file the site doesn't have is the one failed
        self.assertEqual(self.b["save"], [[0, 7, 0], [1, 7, 0], [2, 7, 0], [3, 7, 16], [4, 7, 1016], [5, 7, 1316], [6, 7, 1366], [7, 7, 1366],
                                          done(6, 7, [ORIGIN + MEDIA + "a0a0a0-lost.mp4"], 1366)])
        self.assertEqual([u for u in self.b["asked"] if "/assets/js/" not in u],
                         [B + "about/", B + "es/about/", SHOW, MEDIA + "a1b2c3-welcome.mp4", MEDIA + "d4e5f6-table.jpg",
                          B + "assets/cache/pod/ep1.webp", MEDIA + "a0a0a0-lost.mp4"])
        self.assertEqual(self.b["kept"], sorted([SHOW, MEDIA + "a1b2c3-welcome.mp4", MEDIA + "d4e5f6-table.jpg", B + "assets/cache/pod/ep1.webp"]))

    def test_the_about_page_is_saved_like_a_key_page(self):
        # saved the way "Save key pages" saves one: in gvlv-saved-v1, its styles and scripts in gvlv-saved-assets-v1 —
        # so it opens offline, in both languages and at the kiosk address (?booth=start), with its own script
        b = self.b
        self.assertEqual(b["saved"], [B + "about/", B + "es/about/"])
        for a in ("assets/css/main.css?v=t1", "assets/js/app.js?v=t1", "assets/js/booth.js?v=t1"):
            self.assertIn(B + a, b["assets"])
        self.assertEqual(b["offline"]["about"], ["ABOUT-EN", True])            # the saved copy (stamped: pwa.js is told)
        self.assertEqual(b["offline"]["aboutEs"], "ABOUT-ES")
        self.assertEqual(b["offline"]["script"], "/* booth */")
        self.assertEqual(b["offline"]["show"], '{"version":"v1"}')            # any ?query: the one copy
        self.assertEqual(b["offline"]["thumb"], "t" * 50)
        self.assertEqual(b["offline"]["pic"], 300)

    def test_media_come_from_the_copy_in_the_parts_asked_for(self):
        rg = self.b["ranges"]
        self.assertEqual(self.b["rangesAskedSite"], 0)                         # cache first: the site is never asked
        self.assertEqual((rg["whole"]["status"], rg["whole"]["body"], rg["whole"]["type"]), (200, VIDEO, "video/mp4"))
        parts = {   # name: (body, Content-Range)
            "first100": (VIDEO[:100], "bytes 0-99/1000"), "tail": (VIDEO[990:], "bytes 990-999/1000"),
            "last10": (VIDEO[990:], "bytes 990-999/1000"), "clamped": (VIDEO[900:], "bytes 900-999/1000"),
            "bigSuffix": (VIDEO, "bytes 0-999/1000"), "spaced": (VIDEO[10:20], "bytes 10-19/1000"),
        }
        for name, (body, content_range) in parts.items():
            with self.subTest(range=name):
                self.assertEqual(rg[name], {"status": 206, "body": body, "range": content_range, "length": str(len(body)),
                                            "accept": "bytes", "type": "video/mp4"})
        for name in ("pastEnd", "farPast", "lastZero"):                        # not one byte of the file: 416
            with self.subTest(range=name):
                self.assertEqual((rg[name]["status"], rg[name]["body"], rg[name]["range"]), (416, "", "bytes */1000"))
        for name in ("backwards", "several", "otherUnit"):                     # not a range we read: the whole file
            with self.subTest(range=name):
                self.assertEqual((rg[name]["status"], rg[name]["body"]), (200, VIDEO))

    def test_a_file_not_saved_goes_to_the_network_and_is_not_kept(self):
        n = self.b["notSaved"]
        self.assertEqual(n["answer"], [206, "NEW-", "bytes 0-3/15"])           # the site's own part …
        self.assertEqual(n["asked"], [[MEDIA + "b7b7b7-new.mp4", "bytes=0-3"]])  # … the Range header passed on
        self.assertEqual(n["keptIn"], [])
        self.assertIn("error", self.b["notSavedOffline"])

    def test_saved_again_the_show_first_and_kept_media_not_fetched(self):
        a = self.b["again"]
        self.assertEqual(a["done"], done(6, 6, [], 1000 + 300 + 60 + 16))      # kept media count, with their size
        self.assertEqual(a["asked"], [[B + "about/", "no-cache"], [B + "es/about/", "no-cache"], [SHOW, "no-cache"],
                                      [B + "assets/cache/pod/ep1.webp", "no-cache"]])
        self.assertEqual(a["show"], '{"version":"v2"}')
        self.assertTrue(a["video"])
        self.assertEqual(a["thumb"], "T" * 60)
        self.assertIn("ABOUT-EN-2", a["about"])

    def test_prune(self):
        b = self.b
        # the files the list no longer names go — once the new show is saved, before the new file downloads
        self.assertEqual(b["prune"]["done"], done(3, 3, [], 16 + 1000 + 40))
        self.assertEqual(b["prune"]["kept"], sorted([SHOW, MEDIA + "a1b2c3-welcome.mp4", MEDIA + "c8c8c8-new.jpg"]))
        self.assertEqual(b["prune"]["whenAdded"], sorted([SHOW, MEDIA + "a1b2c3-welcome.mp4"]))
        # the show can't be fetched: nothing pruned (the copy keeps what its show still names), the old show kept
        self.assertEqual(b["noPrune"]["done"], done(1, 2, [ORIGIN + SHOW], 1000))
        self.assertEqual(b["noPrune"]["kept"], b["prune"]["kept"])
        self.assertEqual(b["noPrune"]["show"], '{"version":"v3"}')
        # a list without files prunes nothing (BOOTH_CLEAR removes the copy)
        self.assertEqual(b["emptyList"]["done"], done(1, 1, [], 0))
        self.assertEqual(b["emptyList"]["kept"], b["prune"]["kept"])

    def test_status(self):
        self.assertEqual(self.b["status"], {"type": "BOOTH_STATUS", "have": 3, "total": 28, "bytes": 16 + 1000 + 40,
                                            "missing": self.b["absent"][:20]})

    def test_failed_lists_at_most_20(self):
        c = self.b["capped"]
        self.assertEqual(c["done"], done(1, 31, self.b["broken"][:20], 16))
        self.assertEqual(c["progress"], 32)                                    # at once + after each of the 31

    def test_clear(self):
        b = self.b
        self.assertEqual(b["clear"], [{"type": "BOOTH_CLEARED"}])
        self.assertEqual(b["afterClear"]["status"], {"type": "BOOTH_STATUS", "have": 0, "total": 1, "bytes": 0, "missing": [ORIGIN + SHOW]})
        self.assertFalse(b["afterClear"]["cache"])                             # gone (a status doesn't make an empty one)
        self.assertEqual(b["afterClear"]["saved"], [B + "about/", B + "es/about/"])   # the saved pages stay
        self.assertIn("error", b["afterClear"]["video"])

    def test_the_show_is_network_first_with_the_booth_copy_then_the_data_copy(self):
        s = self.r["boothShow"]
        self.assertEqual(s["none"], "ERROR")                                   # offline, never seen
        self.assertEqual(s["online"], '{"version":"n1"}')
        self.assertEqual(s["dataKeys"], [SHOW])                                # kept like the JSON indexes, without ?t=1
        self.assertFalse(s["boothCache"])                                      # the booth saved nothing: no copy made
        self.assertEqual(s["offlineData"], '{"version":"n1"}')
        self.assertEqual(s["online2"], '{"version":"v2"}')
        self.assertEqual(s["copies"], {"booth": '{"version":"v2"}', "data": '{"version":"v2"}'})   # the booth's copy follows
        for when in ("offline", "slow", "serverError"):                        # the booth's copy before the data cache's
            with self.subTest(when=when):
                self.assertEqual(s[when], '{"version":"v2"}')
        self.assertEqual(s["afterClear"], "DATA-COPY")                         # no booth copy: the data cache's
        self.assertEqual(s["onlineAfterClear"], '{"version":"v3"}')
        self.assertFalse(s["boothAfterClear"])                                 # a removed copy isn't brought back
        self.assertEqual(s["dataAfterClear"], '{"version":"v3"}')

    def test_a_big_file_gives_news_while_it_downloads(self):
        L = self.r["boothLong"]
        news = L["news"]
        self.assertEqual(news[:2], [["BOOTH_PROGRESS", 0, 0], ["BOOTH_PROGRESS", 1, 16]])
        self.assertEqual(news[-2:], [["BOOTH_PROGRESS", 2, 416], ["BOOTH_DONE", None, 416]])
        during = news[2:-2]
        self.assertGreaterEqual(len(during), 2)                                # every 2 s of its download
        self.assertTrue(all(m[0] == "BOOTH_PROGRESS" and m[1] == 1 and 16 < m[2] < 416 for m in during), during)
        self.assertEqual([m[2] for m in during], sorted({m[2] for m in during}))   # growing
        self.assertEqual(L["big"], 400)                                        # kept whole

    def test_a_long_save_stops_in_time_and_goes_on_when_asked_again(self):
        m = self.r["boothLong"]["more"]
        rest = self.r["boothLong"]["list"][2:]
        self.assertEqual(m["first"], done(2, 4, rest, 26, more=True))          # 4 minutes passed: no new file started
        self.assertEqual(m["next"], done(4, 4, [], 46))
        self.assertEqual(m["nextAsked"], [SHOW, MEDIA + "e2.jpg", MEDIA + "e3.jpg"])   # the kept one not fetched again

    def test_a_full_device_stops_the_save(self):
        f = self.r["boothLong"]["full"]
        self.assertEqual(f["done"], done(2, 4, self.r["boothLong"]["list"][2:], 26, full=True))
        self.assertEqual(f["asked"], [SHOW, MEDIA + "e1.jpg", MEDIA + "e2.jpg"])   # not tried again, nothing more downloaded

    def test_a_broken_download_is_tried_once_more(self):
        f = self.r["boothLong"]["flaky"]
        self.assertEqual(f["done"], done(1, 1, [], 500))
        self.assertEqual(f["asked"], 2)
        self.assertEqual(f["kept"], "F" * 500)                                  # whole, not the 100 bytes of the first try

    def test_a_removal_stops_the_saves_asked_before_it(self):
        c = self.r["boothLong"]["clear"]
        e2 = ORIGIN + MEDIA + "e2.jpg"
        self.assertEqual(c["running"], done(1, 3, [c["slow"], e2], 16, stopped=True))   # its download let go
        self.assertEqual(c["waiting"], done(0, 2, [ORIGIN + SHOW, e2], 0, stopped=True))
        self.assertEqual(c["cleared"], [{"type": "BOOTH_CLEARED"}])
        self.assertEqual(c["after"], done(2, 2, [], 26))                      # a save asked after it runs
        self.assertEqual(c["order"], ["running:BOOTH_DONE", "waiting:BOOTH_DONE", "clear:BOOTH_CLEARED", "after:BOOTH_DONE"])
        self.assertEqual(c["m2Asked"], 1)
        self.assertEqual(c["kept"], sorted([SHOW, MEDIA + "e2.jpg"]))

    def test_one_save_at_a_time(self):
        t = self.r["boothLong"]["twice"]
        self.assertEqual(t["first"], [{"type": "BOOTH_PROGRESS", "done": 0, "total": 2, "bytes": 0}] * 2)   # both answered at once
        self.assertEqual(t["order"], ["one:BOOTH_PROGRESS", "two:BOOTH_PROGRESS", "one:BOOTH_PROGRESS", "one:BOOTH_PROGRESS", "one:BOOTH_DONE",
                                      "two:BOOTH_PROGRESS", "two:BOOTH_PROGRESS", "two:BOOTH_DONE"])
        self.assertEqual(t["m1Asked"], 1)                                      # the second found it kept
        self.assertEqual(t["done"], [done(2, 2, [], 26)] * 2)

    def test_a_waiting_save_keeps_giving_news(self):
        # a page that hears nothing for a while gives up (pwa.js: 45 s) — a save waiting behind another one says
        # "still here" every 10 s, and its timer is gone once its turn comes
        w = self.r["boothLong"]["waiting"]
        self.assertEqual(w["every"], [10000])
        self.assertEqual(w["meanwhile"], [["BOOTH_PROGRESS", 0]] * 3)          # at once, then each 10 s
        self.assertEqual(w["after"], [["BOOTH_PROGRESS", 0]] * 3 + [["BOOTH_PROGRESS", 1], ["BOOTH_DONE", None]])
        self.assertEqual(w["timersLeft"], 0)

    def test_answers_without_a_port_go_to_the_page(self):
        self.assertEqual(self.r["boothLong"]["noPort"], [{"type": "BOOTH_STATUS", "have": 1, "total": 1, "bytes": 16, "missing": []}])


class ThePage(unittest.TestCase):
    """pwa.js's side of the conversation with the worker (PAGE_JS)."""
    SAVING = "Guardando páginas para usar sin conexión…"
    FAILED = "No se pudieron guardar las páginas. Intenta de nuevo con mejor señal."
    UPDATED = ("A new version of the site is ready. Reload to use it.", "Hay una versión nueva del sitio. Recarga para usarla.")

    @classmethod
    def setUpClass(cls):
        cls.r = None

    def setUp(self):
        if ThePage.r is None:
            ThePage.r = run_js(self, PAGE_JS, needs_modules=False, timeout=120)
        self.r = ThePage.r

    def test_a_slow_save_is_not_a_failed_one(self):
        # 15 pages on a 2G-class signal take 90 s: the worker's news keeps the save going — never "couldn't save"
        # half-way through (it used to give up 60 s after the tap while the worker went on saving)
        r = self.r["slow"]
        self.assertEqual(r, {"saves": 1, "said": [self.SAVING, "Se guardaron 15 páginas. Se abren sin conexión."]})

    def test_a_save_without_news_is_given_up_and_can_start_again(self):
        # 45 s without a word from the worker: "couldn't save"; what that save says afterwards changes nothing, and
        # the button starts a new save (it was silently ignored, or its answer taken for the new one's)
        r = self.r["stalled"]
        self.assertEqual(r["quiet"], [])
        self.assertEqual(r["gaveUp"], [self.FAILED])
        self.assertEqual(r["saves"], 2)
        self.assertEqual(r["said"], [self.SAVING, self.FAILED, self.SAVING, "Se guardaron 14 de 15 páginas."])

    def test_the_offline_pages_list_is_drawn_again_after_a_save(self):
        # round 7 polish: on /offline/, "Save key pages for offline" done → "Saved on this device" lists them at once
        # (it said "Nothing is saved on this device yet" until a reload); English and Spanish
        for lang, n_open in (("en", "2 pages open without a connection."), ("es", "2 páginas se abren sin conexión.")):
            r = self.r["offlineList_" + lang]
            self.assertEqual(r["before"], {"status": [True, "Loading…"], "empty": False, "list": ""}, lang)   # nothing saved yet
            self.assertEqual(r["after"]["status"], [False, n_open], lang)
            self.assertTrue(r["after"]["empty"], lang)                                                       # "Nothing is saved…" hidden
            self.assertIn("Meetings", r["after"]["list"])
            self.assertIn("pwa-saved-link", r["after"]["list"])
            self.assertEqual(r["cleared"], {"status": [True, n_open], "empty": False, "list": ""}, lang)   # none left: empty again
            self.assertEqual(len(r["said"]), 4, r["said"])                                                    # (saving, saved — twice)

    def test_a_worker_ready_too_late_starts_no_save(self):
        # a first visit on a weak signal: the worker is still installing 45 s after the tap, so the page has said
        # "couldn't save" — once it is in charge it gets no SAVE the page no longer follows (a new tap starts one)
        self.assertEqual(self.r["late"], {"gaveUp": [self.FAILED], "behindTheBack": 0, "saves": 1})

    def test_reload_applies_the_new_version(self):
        r = self.r["update"]
        self.assertEqual(r["offered"], [self.UPDATED[0]])                                            # said once, as it shows
        self.assertEqual(r["pressed"], {"reloads": 0, "sent": ["SKIP_WAITING"], "disabled": True})   # it takes over …
        self.assertEqual(r["reloads"], 1)                                                             # … then the page reloads

    def test_reload_in_a_second_tab_after_the_first(self):
        # two tabs (or the app and a tab) both show "Updated — Reload"; one applies it — the other's Reload reloads
        # (it used to ask the worker already in charge to take over, and nothing happened)
        r = self.r["secondTab"]
        self.assertEqual(r["before"], 0)                                                              # not on its own
        self.assertEqual(r["pressed"], {"reloads": 1, "sent": [], "disabled": True})

    def test_a_new_version_waits_for_the_story_recorder_and_so_does_its_line(self):
        # r10 nav:F4: while a take is being made or isn't saved on the device yet (html.cm-rec-on / cm-rec-hold), the
        # "Updated — Reload" notice waits, and so does what a screen reader says with it: spoken mid-take it went into
        # the recording, and it said "Reload" just when a reload loses the take (an iPhone never asks). It was said
        # while held and not when the notice finally showed. Now: said when the notice shows, once per new version.
        for lang, line in (("en", self.UPDATED[0]), ("es", self.UPDATED[1])):
            h = self.r["held_" + lang]
            self.assertEqual(h["recording"], {"said": [], "toast": None}, lang)
            self.assertEqual(h["saving"], {"said": [], "toast": None}, lang)
            self.assertEqual(h["shown"], {"said": [line], "toast": "update"}, lang)
            self.assertEqual(h["again"], {"said": [line], "toast": None}, lang)            # the next save: it waits again
            self.assertEqual(h["back"], {"said": [line], "toast": "update"}, lang)         # back: not said a second time
            self.assertEqual(h["newer"], {"said": [line, line], "toast": "update"}, lang)  # a newer version is news
            self.assertEqual(h["closed"], {"said": [line, line], "toast": None}, lang)     # closed: stays closed, silent

    def test_a_first_visit_is_never_offered_its_own_worker_as_an_update(self):
        # round 50 (round 45 F3, x-iphone-1): Safari names the first visit's own worker the page's controller before it
        # reaches "installed", so a newcomer's first page said "Updated: a new version of the site is ready. Reload" —
        # over the meeting card's buttons and out loud to VoiceOver. A new version is one that installs while an older
        # one is in charge (reg.active as the install starts); a worker that is itself the controller is none either.
        # A later version in that same tab is still offered (the hourly check: the first worker is reg.active by then).
        r = self.r["firstInstall"]
        self.assertEqual(r["firstInstall"], {"said": [], "toast": None})
        self.assertEqual(r["itsOwnController"], {"said": [], "toast": None})
        self.assertEqual(r["laterVersion"], {"said": [self.UPDATED[0]], "toast": "update"})

    def test_reload_tapped_just_before_a_take(self):
        # "Reload", then a take starts before the new version has taken over: no reload under the take; the notice
        # comes back once the take is saved (not announced again — the visitor has heard it) and its Reload reloads
        r = self.r["reloadThenTake"]
        self.assertEqual(r["said"], [self.UPDATED[0]])
        self.assertEqual(r["sent"], ["SKIP_WAITING"])
        self.assertEqual(r["during"], {"reloads": 0, "toast": False})
        self.assertEqual(r["after"], {"said": [self.UPDATED[0]], "toast": "update"})
        self.assertEqual(r["reloads"], 1)

    def test_save_asks_the_browser_to_keep_the_pages(self):
        # F-7: a phone short of space may delete saved pages — the tap also asks the browser to keep them
        # (navigator.storage.persist) and the result line says what it answered, in the page's language
        p = self.r["persist"]
        self.assertEqual(p["yes"], {"asked": 1, "said": ["Saving pages for offline use…",
                                                         "Saved 9 pages. They open without a connection. This browser will keep them until you remove them."]})
        self.assertEqual(p["no"]["asked"], 1)
        self.assertEqual(p["no"]["said"][1], "Se guardaron 9 páginas. Se abren sin conexión. Este navegador aún puede borrarlas si al "
                                             "dispositivo le falta espacio. Instalar el sitio como app y volver a guardarlas desde la "
                                             "app ayuda a conservarlas.")
        self.assertEqual(p["none"], {"asked": 0, "said": ["Saving pages for offline use…", "Saved 9 pages. They open without a connection."]})
        # an answer that comes after the save is done (Firefox asks the visitor): said on its own, then
        self.assertEqual(p["late"]["said"], ["Saving pages for offline use…", "Saved 9 pages. They open without a connection.",
                                             "This browser will keep them until you remove them."])

    def test_what_helps_keep_them_on_this_device(self):
        # Round-7 review: "Installing the site as an app helps keep them" was wrong on iPhone and iPad — the app installed
        # from the Home Screen keeps a storage of its own (the pages saved in Safari are not in it): there they are saved
        # again from the app; on Android and computers the app asks again when they are saved from it; inside the app
        # itself, nothing to install
        may_en = "Saved 9 pages. They open without a connection. This browser may still remove them when the device is short of space."
        may_es = "Se guardaron 9 páginas. Se abren sin conexión. Este navegador aún puede borrarlas si al dispositivo le falta espacio."
        own_en = (" On this device an installed app keeps its own copy: install the site as an app, then open it and save the pages "
                  "there to keep them.")
        r = self.r["persistNo"]
        self.assertEqual(r["iphone"], may_en + own_en)
        self.assertEqual(r["ipad"], may_en + own_en)
        self.assertEqual(r["iphoneEs"], may_es + " En este dispositivo, una app instalada guarda su propia copia: instala el sitio como "
                                                 "app, ábrela y guarda las páginas allí para conservarlas.")
        self.assertEqual(r["android"], may_en + " Installing the site as an app and saving them again from the app helps keep them.")
        self.assertEqual(r["androidEs"], may_es + " Instalar el sitio como app y volver a guardarlas desde la app ayuda a conservarlas.")
        self.assertEqual(r["iphoneApp"], may_en)
        self.assertEqual(r["androidApp"], may_es)
        self.assertEqual(r["mac"], may_en + own_en)
        self.assertEqual(r["edge"], may_en + " Installing the site as an app and saving them again from the app helps keep them.")
        # a browser that can't install the site (install-core.js canInstall): no word about an app
        self.assertEqual(r["firefox"], may_en)
        self.assertEqual(r["facebookEs"], may_es)

    def test_each_page_tells_the_worker_whether_data_saver_is_on(self):
        # the worker's weekly round over the saved pages waits for this word (sw-core.js refreshSaved): with Data saver
        # on — the visitor's choice, else the browser's own data saver or a 2G connection — nothing is fetched ahead
        r = self.r["howServed"]
        for name, saver in (("plain", False), ("saveData", True), ("slow", True), ("fast", False)):
            with self.subTest(connection=name):
                self.assertEqual(r[name], [{"type": "HOW_SERVED", "saver": saver}])

    def test_the_hero_keeps_its_vine_offline(self):
        # offline pwa.js turns Data saver on for every visitor, and main.css then took the vine out of the hero: a visitor
        # saw it go when the signal went. Its files are on the device: only who asked for Data saver goes without
        r = self.r["hero"]
        self.assertEqual({k: r[k] for k in r if k != "goes"}, {
            "online": [False, False], "offline": [True, True], "offline2g": [True, True], "chosen": [True, False],
            "browser": [True, False], "never": [True, True]})
        self.assertEqual(r["goes"], [False, True, False])

    def test_a_first_visit_keeps_the_heros_picture(self):
        # it is loaded before the first visit's worker is in charge, which had none to keep: the next page, opened offline,
        # had a bare blue hero. Only the one of this screen, once, and none where the head asked for none (Data saver). And
        # read to its end: the worker is busy until then, and a new version of the site could not take over (at 1280 px it
        # still waited after 15 s: tests/browser/test_site_in_browser.py, OfflineUpdate)
        self.assertEqual(self.r["heroFirst"], {"first": [0, ["vine-wide.avif", "read"], 0], "later": [0, [], 0], "saver": [0, [], 0], "noSignal": [0, ["lost.avif"], 0],
                                              "eventPhone": [0, ["vine-phone.avif", "read"], 0], "eventComputer": [0, ["vine-phone.avif", "vine-wide.avif", "read", "read"], 0]})

    def test_youtube_previews_keep_privacy_mode(self):
        # P5-6: lite-youtube switches to YouTube's full player (youtube.com) on phones and in Safari; pwa.js (on every
        # page: Home and About too) tells it not to just before it starts — a click, or Enter / Space on its button
        self.assertEqual(self.r["youtube"], {"click": False, "enter": False, "otherKey": True})


class ShippedPlayer(unittest.TestCase):
    """The YouTube preview the build ships: eleventy.config.js copies node_modules/lite-youtube-embed/src/
    lite-yt-embed.js to /assets/vendor/lite-yt-embed.js. ThePage checks plainPlayer on a stand-in, which cannot see the
    library change (lite-youtube-embed 0.4.0 passed it, November 2026): the copy still has the switch plainPlayer sets
    (needsYTApi — set when a preview appears, read when it starts) and still builds the youtube-nocookie.com player
    with it off; 0.4's playbackMode, which no longer reads it, is not there. Held on 0.3.x: .github/dependabot.yml,
    docs/OPERATIONS.md → dependabot.yml; what a browser does with it: tests/browser/test_r12_u4_aa_browser.py
    PrivacyPlayer."""

    def test_the_switch_plain_player_sets_is_still_read(self):
        lib = ROOT / "node_modules" / "lite-youtube-embed"
        if not (lib / "src" / "lite-yt-embed.js").is_file():
            self.skipTest("the site's npm packages are not installed (npm ci)")
        # (each check says what it missed, never prints the whole file)
        self.assertTrue('[nm("lite-youtube-embed/src/lite-yt-embed.js")]: "assets/vendor/lite-yt-embed.js"'
                        in (ROOT / "eleventy.config.js").read_text(encoding="utf-8"), "the file the build ships")
        js = (lib / "src" / "lite-yt-embed.js").read_text(encoding="utf-8")
        version = json.loads((lib / "package.json").read_text(encoding="utf-8"))["version"]
        self.assertTrue(re.search(r"this\.needsYTApi\s*=", js), f"{version}: the switch is set when a preview appears")
        self.assertTrue(re.search(r"if\s*\(\s*this\.needsYTApi\s*\)", js), f"{version}: and read when it starts")
        self.assertFalse("playbackMode" in js, f"{version}: lite-youtube-embed 0.4's mode — needsYTApi no longer counts")
        self.assertTrue("iframeEl.src = `https://www.youtube-nocookie.com/embed/" in js, f"{version}: the plain player")
        pwa = (ROOT / "src" / "assets" / "js" / "pwa.js").read_text(encoding="utf-8")
        self.assertTrue("if (el) el.needsYTApi = false;" in pwa, "pwa.js plainPlayer sets the switch")


if __name__ == "__main__":
    unittest.main()
