"""Round 39 · the committee's own videos and audio (config/site.yml site.media), STREAMED from its shared Drive folder
booth/Media/ — never in git, never in the published site, never saved for offline (the owner: "do not put the audio
file on github but rather play it directly from google share"). The offline checks (what a browser does with them is
tests/browser/test_r39_drive_media.py):

  * Helper      — eleventy/site-media.js: the registry as config/site.yml has it (three files, their Drive ids), the
                  Drive id → key map the booth and the downloader use, a site path under the base path.
  * AboutVideos — eleventy/filters/read.js aboutVideos with site.media: each About video's Drive copy (the page
                  language's words, its picture and captions), an unknown key or an audio entry → none (YouTube's
                  player then); the length from site.media when the channel's list has none.
  * Pages       — About and the GVR / RLV corner, built (Eleventy, both languages): since 2026-11-29 each video plays
                  in GOOGLE DRIVE'S OWN PLAYER (Drive refuses to stream into a <video> on another site): the page holds
                  no <video>, no <iframe> and no Drive or YouTube address that loads by itself — a click-to-load
                  facade: the site's poster (an <img>), the title (aria-hidden: the button says it), a real <button>
                  "Play" with the length, its name starting with those words, "Play 5:16 — the video “…”" in the page
                  language (round 50: WCAG 2.5.3), its Drive player address (…/preview?autoplay=1) and the frame's title
                  for app.js; under the box the site's own "Stop the video" (hidden until Play: app.js shows it and gives
                  it the focus — never Drive's frame, round 50), then the plain line "If the
                  player doesn't load, open it in Google Drive." (its Drive page), its size for Data saver, the credit
                  line — the Spanish words on /es/ —, About's two buttons and the corner's two small links ("Open in
                  Google Drive", "Watch on YouTube", with or without JavaScript), no lite-youtube on either page;
                  About says where the videos play from (under them, and in its privacy list: for the videos only). A video without a Drive copy
                  keeps lite-youtube, and the page then loads its script and stylesheet (media.ytAssets).
  * Captions    — the Spanish automatic captions, tidied: YouTube's 186 cues at their own times, names and capitals
                  right ("AA Grapevine", "La Viña", "Alcohólicos Anónimos"), at the top of the picture (English
                  subtitles are part of it); still labelled "Español (automáticos)" in config/site.yml. (Kept in the
                  repository for the owner to add to each file in Drive: Drive's player shows only the caption
                  tracks the file has there.)
  * BoothMedia  — the booth display with the booth folder's Media files as the daily sync will write them
                  (scripts/sync/drive.py over a pretend Drive with booth/Media/ — the three real names and ids — and
                  build_data.build_booth), and the site's own words for them:
                    (0) stream-only: every Media file plays in Google Drive's own player (media.embed, src null:
                        since 2026-11-29 the booth never asks for the file itself), never from a saved copy (an old
                        manifest naming one is ignored); offline the show leaves them out; the offline save never
                        lists them;
                    (a) an About video with a Drive copy plays it instead of YouTube (credit, picture, its length);
                        a CSV row playing the YouTube copy of one does too while the folder has no copy of it;
                    (b) one slide per file: the folder's slide wins over the CSV row and the About video of the same
                        video (taking the row's weight), with site.media's title and credit in both languages;
                    (c) a video or sound file of the folder without a saved copy plays in Drive's player (online
                        only) — never left out, never a problem line; such a slide shows for 15 s (its picture and
                        Play), and once a visitor taps Play it is held for the file's length (site.media's, else the
                        booth's longest-clip setting) plus 20 s;
                    (d) the audio story: the issue's cover as its picture, its title, issue line and credit;
                    (e) a video or sound file of the Media folder that site.media does not list is left out, named in
                        both languages (it would show its raw name and no credit line); a picture there, and a
                        video of the main folder, show as before.
  * Downloader  — scripts/build/booth-media.mjs never downloads a Media file or a site.media file: streamOnlyIds reads
                  the ids from config/site.yml's text, plan() lists them apart (and deletes a copy an earlier run
                  kept), and a whole run says so in one plain line (no warning), saves nothing and writes them in
                  the manifest as stream_only.
  * Screen      — the booth's Drive slide (booth.js, in the pretend page): the file's picture and a Play button
                  named "Play 5:16 — the video “…”" in the slide's language, no <video>, no <iframe> — nothing of
                  Drive's — until Play; without Play the slide keeps its own time and the show moves on; Play puts
                  Drive's player there (…/preview?autoplay=1, allow="autoplay; fullscreen", a title) and holds the
                  slide for the file's length; a tap inside the player (the window's blur with the frame focused)
                  holds it again; Skip ends it and takes the player out.
  * Rule        — no video or sound file in the repository, not even a test's; .cache/ (the build's media copies)
                  stays out of git.

    python -m unittest tests.test_r39_drive_media -v
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fakedom import PAGE_JS  # noqa: E402
from nodejs import ROOT, node_path, run_js  # noqa: E402

sys.path.insert(0, str(ROOT))
from scripts.sync import build_data as BD  # noqa: E402
from scripts.sync import common  # noqa: E402
from scripts.sync import drive as D  # noqa: E402
from scripts.sync.drive_listing import FOLDER_MIME, Entry, Listing  # noqa: E402

CONFIG = yaml.safe_load((ROOT / "config" / "site.yml").read_text(encoding="utf-8"))
SITE = CONFIG["site"]
MEDIA = SITE["media"]
GV, LV, AUDIO = "1Q-44DGXePyyKnfrmivYMWDA87VgvBY-g", "12fuPZ66YHsrRelLpDYyf_paYDMp8HJIe", "1I0pa8oucU7snsQoTgNCehJLFvfBIszlI"
STREAM = "https://drive.usercontent.google.com/download?id={}&export=download&confirm=t"
VIEW = "https://drive.google.com/file/d/{}/view"
EMBED = "https://drive.google.com/file/d/{}/preview"
NOW = "2026-11-28T15:00:00Z"
# each Drive file's length (config/site.yml site.media): the gated checks of what the pages and the booth do with it
# read it from there, so a committee's longer file put in its place keeps them green (tests/test_automation.py GateLists)
SECONDS = {m["drive"]: int(m["seconds"]) for m in MEDIA.values() if isinstance(m, dict) and m.get("drive") and m.get("seconds")}


def mmss(seconds: int) -> str:
    """"5:16" — the length as the Play button says it."""
    return f"{seconds // 60}:{seconds % 60:02d}"


# ================================================================================================ the helper
HELPER_JS = r"""
const M = await imp("eleventy/site-media.js");
const R = await imp("eleventy/filters/read.js");
const media = input.media;
const cfg = input.about;
out({
  all: M.allSiteMedia(media, "es").map((m) => [m.key, m.kind, m.drive, m.title]),
  gv: M.siteMedia(media, "gv-twelfth-step-tools", "en"),
  byDrive: [...M.siteMediaKeyByDrive(media)],
  sizes: M.allSiteMedia(media, "en").map((m) => ({ mb: m.mb })),
  base: [M.onBase("/assets/img/media/x.webp", "/aagrapevine/"), M.onBase("/assets/x.vtt", "/"), M.onBase("https://a.b/c", "/aagrapevine/"),
         M.onBase("//cdn/x", "/aagrapevine/")],
  aboutEn: R.aboutVideos(cfg, null, "en", media),
  aboutEs: R.aboutVideos(cfg, null, "es", media),
  odd: R.aboutVideos([{ id: "V3RzyHdgQCY", pub: "gv", title: "x", media: "no-such-key" },
                      { id: "aboutAudio1", pub: "lv", media: "lv-carrito-chocon" }], null, "en", media),
  noMedia: R.aboutVideos(cfg, null, "en", null),
});
"""


class Helper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = None

    def run_helper(self):
        if Helper.r is None:
            Helper.r = run_js(self, HELPER_JS, data={"media": MEDIA, "about": SITE["about_videos"]})
        return Helper.r

    def test_the_registry(self):
        r = self.run_helper()
        self.assertEqual([a[:3] for a in r["all"]], [["gv-twelfth-step-tools", "video", GV], ["lv-su-historia", "video", LV],
                                                    ["lv-carrito-chocon", "audio", AUDIO]])
        self.assertEqual(r["all"][2][3], "«Carrito chocón» — una historia de la edición en audio de La Viña", "the page language's title")
        gv = r["gv"]
        self.assertEqual((gv["src"], gv["view"], gv["embed"], gv["youtubeUrl"], gv["poster"]),
                         (STREAM.format(GV), VIEW.format(GV), EMBED.format(GV), "https://www.youtube.com/watch?v=V3RzyHdgQCY",
                          "/assets/img/media/gv-twelfth-step-tools.webp"))
        self.assertEqual(r["byDrive"], [[GV, "gv-twelfth-step-tools"], [LV, "lv-su-historia"], [AUDIO, "lv-carrito-chocon"]])
        self.assertEqual([m["mb"] for m in r["sizes"]], [108.7, 32.4, 3.9], "each file's size (the cards say it with Data saver on)")

    def test_the_sites_own_files_on_its_base(self):
        # (the code alone, whatever the committee's site.media says: test_the_registry above judges that file — it is in
        # scripts/ops/gate_tests.py CONTENT_TESTS —, this one stays in the gate)
        self.assertEqual(self.run_helper()["base"], ["/aagrapevine/assets/img/media/x.webp", "/assets/x.vtt", "https://a.b/c",
                                                     "//cdn/x"])

    def test_every_picture_and_caption_file_is_the_sites_own(self):
        for key, m in MEDIA.items():
            with self.subTest(key=key):
                self.assertTrue((ROOT / "src" / m["poster"].lstrip("/")).is_file(), m["poster"])
                for c in m.get("captions") or []:
                    self.assertTrue((ROOT / "src" / c["src"].lstrip("/")).is_file(), c["src"])

    def test_the_about_videos(self):
        r = self.run_helper()
        en, es = r["aboutEn"], r["aboutEs"]
        self.assertEqual([v["id"] for v in en], ["V3RzyHdgQCY", "Bqb1FP0lx1E"], "the page language's magazine first")
        self.assertEqual([v["id"] for v in es], ["Bqb1FP0lx1E", "V3RzyHdgQCY"])
        gv, lv = en
        self.assertEqual((gv["media"]["key"], gv["media"]["embed"], gv["media"]["credit"]), ("gv-twelfth-step-tools", EMBED.format(GV),
                                                                                              "Video © AA Grapevine, Inc."))
        self.assertEqual((lv["media"]["burnedIn"], lv["media"]["captions"]),
                         ("en", [{"lang": "es", "label": "Español (automáticos)", "src": "/assets/captions/lv-su-historia.es.vtt",
                                  "automatic": True}]))
        # no channel list here (db.videos null): the length from site.media, the title from the entry or site.media
        self.assertEqual((gv["seconds"], lv["seconds"]), (316, 488))
        self.assertEqual(lv["title"], "La Viña: su historia y el impacto en la comunidad hispana de AA")
        self.assertEqual(es[1]["media"]["title"], "Herramientas de AA para el Paso Doce: Grapevine y La Viña", "the page language's words")
        # a key that isn't there → no Drive copy (YouTube's player); an audio entry is no About video's copy
        self.assertEqual([v["media"] for v in r["odd"]], [None])
        # without site.media nor the channel's list, La Viña's entry has no title of its own: left out, as before
        self.assertEqual([(v["id"], v["media"]) for v in r["noMedia"]], [("V3RzyHdgQCY", None)])


# ================================================================================================ the pages
PAGES_JS = r"""
process.env.ONLY = "about.njk,gvr.njk";
process.env.PATH_PREFIX = "/";
const os = await import("node:os");
const { Eleventy } = await import("@11ty/eleventy");
const result = {};
for (const [name, about] of Object.entries(input.builds)) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gv-r39-"));
  try {
    const elev = new Eleventy("src", dir, {
      quietMode: true, configPath: "eleventy.config.js",
      config(cfg) {
        if (about) cfg.addGlobalData("eleventyComputed", { site: (data) => ({ ...data.site, about_videos: about }) });
      },
    });
    const pages = await elev.toJSON();
    const want = new Set(input.want);
    result[name] = Object.fromEntries(pages.filter((p) => want.has(p.url)).map((p) => [p.url, p.content]));
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}
out(result);
"""
URLS = ["/about/", "/es/about/", "/gvr/", "/es/gvr/"]


def videos(html: str) -> list[dict]:
    """Each [data-gv-media] player (macros/media.njk magVideo): its kind, its poster <img>, its title band, its Play
    <button>, its Stop line (round 50: hidden until Play), the line under it ("If the player doesn't load, …") and its
    size line (Data saver)."""
    out = []
    for m in re.finditer(r'<div class="media-native" data-gv-media data-gv-media-kind="(\w+)">\s*'
                         r'<div class="drive-box" data-gv-media-box>\s*<div class="drive-facade" data-gv-media-facade>(.*?)</button>\s*'
                         r'</div>\s*</div>\s*(<p class="drive-stop [^"]*" data-gv-media-stopline hidden>.*?</p>)\s*'
                         r'<p class="drive-help">(.*?)</p>\s*(?:<p class="pwa-saver-only media-size">(.*?)</p>\s*)?</div>',
                         html, re.S):
        facade = m.group(2)
        img = re.search(r"<img\b([^>]*)>", facade)
        btn = re.search(r"<button\b([^>]*)>(.*)", facade, re.S)
        band = re.search(r'<p class="drive-title" aria-hidden="true">(.*?)</p>', facade, re.S)
        battrs = dict(re.findall(r'([\w-]+)="([^"]*)"', btn.group(1)))
        battrs["data-js-only"] = bool(re.search(r"\bdata-js-only\b", btn.group(1)))
        battrs["data-gv-media-play"] = bool(re.search(r"\bdata-gv-media-play\b", btn.group(1)))
        out.append({"kind": m.group(1), "img": dict(re.findall(r'([\w-]+)="([^"]*)"', img.group(1))) if img else None,
                    "band": band.group(1).strip() if band else None, "button": battrs,
                    "pill": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", btn.group(2))).strip(),
                    "stop": m.group(3), "help": m.group(4), "size": m.group(5)})
    return out


TITLES = {  # each file's title in the page language (config/site.yml site.media), as the button and the band say it
    ("en", GV): "AA’s Twelfth Step Tools: Grapevine and La Viña", ("es", GV): "Herramientas de AA para el Paso Doce: Grapevine y La Viña",
    ("en", LV): "La Viña: its history and its impact on AA’s Hispanic community",
    ("es", LV): "La Viña: su historia y el impacto en la comunidad hispana de AA",
}


class Pages(unittest.TestCase):
    built: dict | None = None

    def pages(self, name: str = "real") -> dict:
        if Pages.built is None:
            yt_only = [{k: v for k, v in e.items() if k != "media"} for e in SITE["about_videos"]]
            Pages.built = run_js(self, PAGES_JS, data={"builds": {"real": None, "yt": yt_only}, "want": URLS}, timeout=900, now=NOW)
        return Pages.built[name]

    def test_the_players(self):
        for url in URLS:
            with self.subTest(url=url):
                html = self.pages()[url]
                vids = videos(html)
                self.assertEqual(len(vids), 2)
                es = url.startswith("/es/")
                lang = "es" if es else "en"
                order = [LV, GV] if es else [GV, LV]
                for v, fid in zip(vids, order):
                    key = "gv-twelfth-step-tools" if fid == GV else "lv-su-historia"
                    length = mmss(SECONDS[fid])
                    title = TITLES[(lang, fid)]
                    self.assertEqual(v["kind"], "video")
                    # the site's own poster, the file's shape, loaded as a picture of the page — nothing from Drive (its words,
                    # the title, are for image searches: the button says it)
                    self.assertEqual(v["img"], {"class": "drive-poster", "src": f"/assets/img/media/{key}.webp", "alt": title, "aria-hidden": "true",
                                                "width": "1920" if fid == GV else "1280", "height": "1080" if fid == GV else "720",
                                                "loading": "lazy", "decoding": "async", "onerror": "this.alt=''"})
                    self.assertEqual(v["band"], title)
                    # a real button, JavaScript only (data-js-only: hidden without it and on paper), named in the page's words
                    b = v["button"]
                    self.assertEqual((b["type"], b["class"], b["data-js-only"], b["data-gv-media-play"]), ("button", "drive-play", True, True))
                    self.assertEqual(b["data-gv-embed"], EMBED.format(fid) + "?autoplay=1", "Drive's player; the one click starts it")
                    # (its name starts with the words on it, "Play 5:16" — voice control: WCAG 2.5.3, since round 50)
                    self.assertEqual(b["aria-label"], (f"Reproducir {length} — el video «{title}»" if es
                                                       else f"Play {length} — the video “{title}”"))
                    self.assertEqual(b["data-gv-frame-title"], f"{title} — reproductor de Google Drive" if es else f"{title} — Google Drive’s player")
                    self.assertEqual(v["pill"], ("Reproducir " if es else "Play ") + length)
                    self.assertTrue(b["aria-label"].startswith(v["pill"]), "the name starts with what the button shows")
                    # the site's own Stop under the box, hidden until Play (app.js GV.siteMedia), never on paper
                    self.assertRegex(v["stop"], r'^<p class="drive-stop [^"]*print:hidden" data-gv-media-stopline hidden>'
                                                r'<button type="button" class="btn-secondary btn-sm" data-gv-media-stop>')
                    self.assertEqual(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", v["stop"])).strip(),
                                     "Detener el video" if es else "Stop the video")
                    # one plain line under the player: its Drive page, in a new tab (said so)
                    self.assertEqual(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", v["help"])).strip(),
                                     "Si el reproductor no carga, ábrelo en Google Drive (abre una pestaña nueva)." if es
                                     else "If the player doesn&#39;t load, open it in Google Drive (opens a new tab).")
                    self.assertIn(f'<a class="link" href="{VIEW.format(fid)}" target="_blank" rel="noopener">', v["help"])
                    # with Data saver on (pwa.css .pwa-saver-only), how much data it can use
                    mb = 109 if fid == GV else 32
                    self.assertEqual(v["size"], f"Se reproduce en el reproductor de Google Drive: hasta unos {mb} MB de datos en su mejor calidad." if es
                                     else f"It plays in Google Drive’s player: up to about {mb} MB of data at its best quality.")
                # nothing that loads by itself: no <video>, no <iframe>, no stream address, no YouTube player — and no
                # more notice for a failed stream
                for gone in ("<video", "<iframe", "drive.usercontent.google.com", "/preview\"", "<lite-youtube", "lite-yt-embed",
                             "data-gv-media-fail", "didn&#39;t load from our Google Drive", "no se cargó desde nuestro Google Drive"):
                    self.assertNotIn(gone, html)
                self.assertIn("Video © AA Grapevine, Inc.", html)
                self.assertIn("Video © AA Grapevine, Inc. (La Viña)", html)

    def test_about_says_where_they_play_from(self):
        for url, line, privacy in (("/about/", "These videos load nothing until you press Play. Then they play in Google Drive&#39;s own player, "
                                               "from our committee&#39;s Google Drive (drive.google.com).",
                                    "Videos load only when you press play: ours in Google Drive&#39;s own player, from our committee&#39;s "
                                    "Google Drive (drive.google.com)"),
                                   ("/es/about/", "Estos videos no cargan nada hasta que presionas Reproducir. Entonces se reproducen en el "
                                                  "reproductor de Google Drive, desde el Google Drive de nuestro comité (drive.google.com).",
                                    "Los videos se cargan solo cuando presionas reproducir: los nuestros en el reproductor de Google Drive, "
                                    "desde el Google Drive de nuestro comité (drive.google.com)")):
            with self.subTest(url=url):
                html = self.pages()[url]
                videos_sec = html[html.index('<section id="videos"'):]
                videos_sec = videos_sec[:videos_sec.index("</section>")]
                self.assertIn(line, videos_sec)
                self.assertIn(privacy, html[html.index('<section id="privacy"'):])
                privacy_sec = html[html.index('<section id="privacy"'):]
                privacy_sec = privacy_sec[:privacy_sec.index("</section>")]
                self.assertIn("youtube-nocookie.com", privacy_sec)
                # a promise for the videos only: the site's pictures do come from other sites (YouTube's previews on Home and
                # Watch, Google's copies of the Photos page's pictures), so the list never says "nothing loads from another site"
                for wrong in ("Nothing loads from another site", "Nada se carga desde otro sitio", "drive.usercontent"):
                    self.assertNotIn(wrong, privacy_sec)
                self.assertIn("preview picture, from YouTube" if url == "/about/" else "imagen de vista previa, desde YouTube", privacy_sec)
                # the full card's links: YouTube and Drive, each opening a new tab, said so
                for fid, yt in ((GV, "https://www.youtube.com/watch?v=V3RzyHdgQCY"), (LV, "https://www.youtube.com/watch?v=Bqb1FP0lx1E")):
                    self.assertRegex(videos_sec, r'<a class="btn-secondary btn-sm" href="' + re.escape(VIEW.format(fid)) + r'" target="_blank" rel="noopener">')
                    self.assertRegex(videos_sec, r'<a class="btn-secondary btn-sm" href="' + re.escape(yt) + r'" target="_blank" rel="noopener">'
                                     + r'.*?' + ("Ver en YouTube" if url.startswith("/es/") else "Watch on YouTube"))
        en = self.pages()["/about/"]
        self.assertIn("English subtitles", en, "La Viña's video: its English subtitles are part of the picture")
        self.assertIn("Subtítulos en inglés", self.pages()["/es/about/"])

    def test_the_corners_links(self):
        yt = {GV: "https://www.youtube.com/watch?v=V3RzyHdgQCY", LV: "https://www.youtube.com/watch?v=Bqb1FP0lx1E"}
        for url, words, on_yt, line in (("/gvr/", "Open in Google Drive", "Watch on YouTube", "open it in Google Drive"),
                                        ("/es/gvr/", "Abrir en Google Drive", "Ver en YouTube", "ábrelo en Google Drive")):
            with self.subTest(url=url):
                ideas = self.pages()[url]
                ideas = ideas[ideas.index('<section id="ideas"'):]
                # for each video, with or without JavaScript (no <noscript>: About's full card has the same two, as
                # buttons): its Drive page and the official channel's copy on YouTube, small, each in a new tab — each at
                # least 24px tall, with a row gap (round 50: WCAG 2.5.8 with a mouse)
                self.assertNotIn("<noscript><p", ideas)
                link = '<a class="link inline-flex min-h-6 items-center" href="'
                for fid in (GV, LV):
                    self.assertRegex(ideas, r'<p class="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-sm">' + re.escape(link) + re.escape(VIEW.format(fid))
                                     + r'" target="_blank" rel="noopener">' + re.escape(words) + r'<span class="sr-only">[^<]+</span></a>'
                                     + re.escape(link) + re.escape(yt[fid]) + r'" target="_blank" rel="noopener">' + re.escape(on_yt))
                self.assertEqual(ideas.count(words), 2)
                self.assertEqual(ideas.count(on_yt), 2)
                # and the line under the player (there with or without JavaScript)
                self.assertEqual(ideas.count(line), 2)

    def test_a_video_without_a_drive_copy_keeps_youtube(self):
        for url in URLS:
            with self.subTest(url=url):
                html = self.pages("yt")[url]
                self.assertEqual(videos(html), [])
                self.assertEqual(html.count("<lite-youtube "), 2)
                self.assertEqual(len(re.findall(r'<script src="/assets/vendor/lite-yt-embed\.js\?v=[^"]+" defer></script>', html)), 1)
                self.assertEqual(len(re.findall(r'<link rel="stylesheet" href="/assets/vendor/lite-yt-embed\.css\?v=[^"]+">', html)), 1)
                self.assertNotIn("drive.google.com/file/d/", html.split('<section id="privacy"')[0] if "about" in url else html)


# ================================================================================================ the captions
class Captions(unittest.TestCase):
    def setUp(self):
        self.vtt = (ROOT / "src" / "assets" / "captions" / "lv-su-historia.es.vtt").read_text(encoding="utf-8")
        self.cues = [b for b in re.split(r"\n\n+", self.vtt.strip()) if "-->" in b]

    def test_youtubes_cues_at_their_own_times(self):
        self.assertTrue(self.vtt.startswith("WEBVTT\n\nNOTE\n"))
        self.assertEqual(len(self.cues), 186)
        times = [c.split("\n")[0] for c in self.cues]
        self.assertEqual(times[0], "00:00:05.240 --> 00:00:07.389 line:0")
        self.assertTrue(times[-1].startswith("00:07:"), times[-1])
        for t in times:
            self.assertRegex(t, r"^\d\d:\d\d:\d\d\.\d{3} --> \d\d:\d\d:\d\d\.\d{3} line:0$", "every cue at the top of the picture")
        starts = [t.split(" --> ")[0] for t in times]
        self.assertEqual(starts, sorted(starts))
        for c in self.cues:
            self.assertEqual(len(c.split("\n")), 2, c)

    def test_the_words_tidied(self):
        text = " ".join(c.split("\n")[1] for c in self.cues)
        for wrong in ("aa grine", "gravine", " grv ", "grine", "Grey vine", "la viña", "alcohólicos anónimos", "alcólicos",
                      "a alvina", "Ah a", " than", "16601", "de del "):
            self.assertNotIn(wrong, text)
        self.assertNotRegex(text, r"\baal\b")
        for right in ("Bienvenidos a La Viña", "Alcohólicos Anónimos", "AA Grapevine", "Junta de Servicios Generales",
                      "aalavina.org", "Lleva el Mensaje de Grapevine y La Viña", "¿Sabías que", "12 Pasos", "(559)"):
            self.assertIn(right, text)
        self.assertTrue(text.endswith("Gracias por tu servicio."))

    def test_no_member_named_in_our_caption_files(self):
        # the anonymity rule for the site's own files: AA Grapevine's narration names two past editors (first name, last
        # initial, at about 1:28 and 2:16); our copy of its captions says "editor" there and keeps the cues' times
        # (how-to/booth.md 7.11)
        for f in sorted((ROOT / "src" / "assets" / "captions").glob("*.vtt")):
            with self.subTest(file=f.name):
                self.assertNotRegex(f.read_text(encoding="utf-8"), r"\bTom Y\b|\bJack M\b")
        gv = (ROOT / "src" / "assets" / "captions" / "gv-twelfth-step-tools.en.vtt").read_text(encoding="utf-8")
        self.assertIn("00:01:28.160 --> 00:01:34.240\nGrapevine editor, based on the forward to\n", gv)
        self.assertIn("00:02:13.440 --> 00:02:22.880\ninto inboxes each morning. AA Grapevine's Hallmark\n"
                      "cartoons make us laugh. An AA Grapevine editor\n", gv)

    def test_the_english_captions_spell_the_names(self):
        # AA Grapevine's own English captions of AA's Twelfth Step Tools, as YouTube has them, misspelled La Viña nine
        # times ("Levvenia", "Lvvenia") and heard "AA Grapevine" as "a grapevine"; our copy spells the names, and every
        # cue keeps its own time (46 cues, two lines each, from 0:00 to 5:11.520)
        gv = (ROOT / "src" / "assets" / "captions" / "gv-twelfth-step-tools.en.vtt").read_text(encoding="utf-8")
        cues = [b for b in re.split(r"\n\n+", gv.strip()) if "-->" in b]
        self.assertEqual(len(cues), 46)
        for c in cues:
            self.assertEqual(len(c.split("\n")), 3, c)
            self.assertRegex(c.split("\n")[0], r"^\d\d:\d\d:\d\d\.\d{3} --> \d\d:\d\d:\d\d\.\d{3}$")
        self.assertEqual((cues[0].split("\n")[0], cues[-1].split("\n")[0]),
                         ("00:00:00.000 --> 00:00:06.480", "00:05:02.000 --> 00:05:11.520"))
        text = " ".join(" ".join(c.split("\n")[1:]) for c in cues)
        self.assertNotRegex(text, r"(?i)l+e?v+enia|\bon a grapevine|\ba grapevine\.org|\bBill W\b(?!\.)|\bVictor E\b(?!\.)")
        self.assertEqual(text.count("La Viña"), 10)
        for right in ("Grapevine and La Viña's YouTube channel", "With the Grapevine and La Viña apps", "on aagrapevine.org",
                      "AA Grapevine's weekly podcast", "AA Grapevine and AA La Viña magazines", "the 12 Traditions",
                      "a General Service Conference", "The AA Preamble", "editions of the Big Book", "Victor E. in 1962",
                      "We of the Grapevine once more affirm"):
            self.assertIn(right, text)

    def test_the_registry_calls_them_automatic(self):
        # (config/site.yml site.media's words for this file: in CONTENT_TESTS, as the committee may edit them)
        label = MEDIA["lv-su-historia"]["captions"][0]
        self.assertEqual((label["label"], label["automatic"]), ("Español (automáticos)", True))


# ================================================================================================ the booth
def folder(fid: str, name: str) -> Entry:
    return Entry(fid, name, FOLDER_MIME, is_folder=True)


def file(fid: str, name: str, mime: str, day: str = "2026-11-28", **kw) -> Entry:
    return Entry(fid, name, mime, modified_text=kw.pop("modified_text", "Nov 28"), modified=day, **kw)


# The panel folder's booth folder as the owner has it: a poster and a long talk in booth/, and booth/Media/ with the
# committee's three files — their real names and Drive ids (the files are never fetched: only listed)
TREE = {
    "ROOT": [folder("P77", "2027-2028_Panel77_GVLV")],
    "P77": [folder("BOOTH", "booth")],
    "BOOTH": [
        file("fileWelcome0000001", "GV EN Welcome to our table (first) (15s).png", "image/png"),
        file("fileLongTalk000001", "GV EN Our committee at work.mp4", "video/mp4", size=150 * 1024 * 1024),
        folder("MEDIA", "Media"),
    ],
    "MEDIA": [
        file(GV, "AA’S TWELFTH STEP TOOLS GRAPEVINE AND LA VIÑA.mp4", "video/mp4"),
        file(LV, "La Viña Su historia y el impacto en la Comunidad Hispana de AA.mp4", "video/mp4"),
        file(AUDIO, "01_LAVINA_JANFEB20_Carrito chocon.mp3", "audio/mpeg"),
    ],
}


class _Http:
    def get(self, url, **kw):
        raise AssertionError(f"no download in this test: {url}")

    def head(self, url, **kw):
        class R:
            status_code, headers, content = 200, {}, b""
        return R()


def fake_lister():
    class FakeLister:
        mode, api_error, requests_made = "html", None, 0

        class html:
            shortcuts_resolved = 0

        def __init__(self, **kw):
            self.http = _Http()

        def list(self, fid):
            return Listing(True, [Entry(**vars(e)) for e in TREE[fid]])
    return FakeLister


def synced_booth() -> dict:
    """data/site/booth.json as the daily sync writes it for TREE: drive.main → data/raw/drive.json → build_booth."""
    tmp = Path(tempfile.mkdtemp(prefix="gv-r39-sync-"))
    try:
        raw = tmp / "raw"
        raw.mkdir()
        cfg = {"drive": {"root_folder_id": "ROOT", "min_panel": 77}}
        with mock.patch.object(common, "RAW_DIR", raw), mock.patch.object(BD, "RAW_DIR", raw), \
                mock.patch.object(D, "DriveLister", fake_lister()), mock.patch.object(D, "load_config", lambda: cfg):
            D.main([])
            ctx = BD.Ctx(offline=True)
            ctx.load_raw()
            return BD.build_booth(ctx)
    finally:
        shutil.rmtree(tmp, True)


CSV_HEAD = "id,on,type,pub,weight,title_en,text_en,credit_en,title_es,text_es,credit_es,media_url,end\n"
CSV_ROWS = (
    'video-gv-twelfth-step-tools,yes,video,gv,2,AA’s Twelfth Step Tools: Grapevine and La Viña,,AA Grapevine & La Viña on YouTube,'
    'Herramientas de AA para el Paso Doce: La Viña y Grapevine,,AA Grapevine & La Viña en YouTube,https://www.youtube.com/watch?v=V3RzyHdgQCY,\n'
    'video-lv-historia,yes,video,lv,2,La Viña: its history,,AA Grapevine & La Viña on YouTube,La Viña: su historia,,'
    'AA Grapevine & La Viña en YouTube,https://www.youtube.com/watch?v=Bqb1FP0lx1E,8:00\n'
    'prompt-free,yes,prompt,gv,1,,What brought you to our table today?,,,¿Qué te trajo hoy a nuestra mesa?,,,\n')

BOOTH_JS = r"""
const B = await imp("eleventy/filters/booth.js");
const vm = await import("node:vm");
vm.runInThisContext(fs.readFileSync("src/assets/js/booth-core.js", "utf8"));
const G = globalThis.GVB;
const base = "/aagrapevine/";
const site = { ...input.site, url: "https://neta65.github.io/aagrapevine", built: input.now };
const ctx = { db: { videos: { items: [] } }, site, now: new Date(input.now), base };
const show = (drive, csvText, manifest = null) => B.boothShow(B.loadBooth({ csvText, driveData: drive, manifestData: manifest,
  config: {}, site, base }), ctx);
const noMedia = { ...input.booth, items: input.booth.items.filter((it) => it.collection !== "media"),
  collections: input.booth.collections.filter((c) => c.id !== "media") };
const stale = { built: "2026-11-27T00:00:00Z", items: { [input.gv]: { file: "abc123-old-copy.mp4", bytes: 1000, type: "video/mp4" } }, skipped: [] };
const full = show(input.booth, input.csv, stale);
const json = JSON.parse(JSON.stringify(full));
const settings = G.withDefaults({ sound: true });
const pick = (j, on) => G.pool(j, settings, G.ctx({ now: Date.parse(input.now), online: on, page: "en" })).map((i) => i.id);
const durations = Object.fromEntries(json.items.filter((i) => i.type === "video" || i.type === "audio")
  .map((i) => [i.id, G.duration(i, G.withDefaults({}), "en")]));
const holds = (items) => Object.fromEntries(items.filter((i) => G.isPlayer(i)).map((i) => [i.id, G.playerHold(i, G.withDefaults({}))]));
const csvOnly = show(noMedia, input.csv);
const liveOnly = show(noMedia, "id,type,text_en\n");
out({ full: json, poolOnline: pick(json, true), poolOffline: pick(json, false), save: G.saveList(json, settings, base), durations,
      holds: holds(json.items), csvHolds: holds(JSON.parse(JSON.stringify(csvOnly.items))),
      csvOnly: csvOnly.items, liveOnly: liveOnly.items, liveDurations: Object.fromEntries(liveOnly.items.filter((i) => i.type === "video")
        .map((i) => [i.id, G.duration(i, G.withDefaults({}), "en")])) });
"""


class BoothMedia(unittest.TestCase):
    r: dict | None = None
    booth: dict | None = None

    def setUp(self):
        if BoothMedia.booth is None:
            BoothMedia.booth = synced_booth()
        if BoothMedia.r is None:
            site = {k: SITE[k] for k in ("committee", "committee_es", "about_videos", "media")}
            BoothMedia.r = run_js(self, BOOTH_JS, data={"booth": BoothMedia.booth, "csv": CSV_HEAD + CSV_ROWS, "site": site, "now": NOW,
                                                        "gv": GV}, now=NOW)
        self.items = {it["id"]: it for it in self.r["full"]["items"]}

    def test_the_synced_folder(self):
        # what the sync writes for booth/Media: a collection "media" of the three files, their names as Drive has them
        rows = {r["file_id"]: r for r in self.booth["items"]}
        self.assertEqual({r["collection"] for fid, r in rows.items() if fid in (GV, LV, AUDIO)}, {"media"})
        self.assertEqual((rows[GV]["kind"], rows[LV]["kind"], rows[AUDIO]["kind"]), ("video", "video", "audio"))
        self.assertEqual(rows[AUDIO]["title"], "LAVINA JANFEB20 Carrito chocon", "its raw name — the booth shows site.media's words instead")
        self.assertIn({"id": "media", "label": "Media", "count": 3}, self.booth["collections"])
        self.assertEqual(rows[GV]["download_url"], STREAM.format(GV))
        self.assertIn({"id": "media", "label": "Media", "count": 3}, self.r["full"]["collections"])

    def test_0_stream_only(self):
        for fid in (GV, LV, AUDIO):
            seconds = SECONDS[fid]
            m = self.items[f"drive:{fid}"]["media"]
            with self.subTest(file=fid):
                # Google Drive's own player, its length from site.media; never the file's own address
                self.assertEqual((m["src"], m["embed"], m["seconds"], m["local"], self.items[f"drive:{fid}"]["online"]),
                                 (None, EMBED.format(fid), seconds, False, True))
        self.assertNotIn("/about/booth/media/abc123-old-copy.mp4", json.dumps(self.r["full"]), "an old copy is never played")
        # offline the show leaves them out; the offline save never lists a Drive stream (nor any video or sound copy here)
        for fid in (GV, LV, AUDIO, "fileLongTalk000001"):
            self.assertIn(f"drive:{fid}", self.r["poolOnline"])
            self.assertNotIn(f"drive:{fid}", self.r["poolOffline"])
        self.assertFalse([u for u in self.r["save"] if "drive." in u or re.search(r"\.(mp4|mp3)$", u)], self.r["save"])
        self.assertNotIn("drive.usercontent.google.com", json.dumps(self.r["full"]), "the booth never asks for a file itself")
        self.assertIn("/aagrapevine/assets/img/media/lv-2020-01-cover.webp", self.r["save"], "the pictures are the site's own")

    def test_a_about_videos_play_the_drive_copy(self):
        # no folder copy, no CSV row: the About videos stream their Drive copy
        live = {i["id"]: i for i in self.r["liveOnly"] if i["channel"] == "live-video"}
        gv, lv = live["live:video:V3RzyHdgQCY"], live["live:video:Bqb1FP0lx1E"]
        self.assertEqual((gv["media"]["kind"], gv["media"]["src"], gv["media"]["embed"], gv["media"]["poster"], gv["online"], gv["url"]),
                         ("video", None, EMBED.format(GV), "/aagrapevine/assets/img/media/gv-twelfth-step-tools.webp", True,
                          "https://www.youtube.com/watch?v=V3RzyHdgQCY"))
        self.assertEqual(gv["media"]["captions"], [], "Drive's player shows the caption tracks the file has in Drive")
        self.assertEqual((gv["en"]["credit"], gv["langs"]), ("Video © AA Grapevine, Inc.", ["en"]))
        self.assertEqual((lv["langs"], lv["pub"], lv["es"]["title"]), (["en", "es"], "lv", "La Viña: su historia y el impacto en la comunidad hispana de AA"))
        self.assertEqual(self.r["liveDurations"]["live:video:V3RzyHdgQCY"], 15, "Drive's player: its picture and Play for 15 s")
        # a CSV row playing the YouTube copy, with no folder copy: the Drive file instead, the row's words, site.media's credit
        csv = {i["id"]: i for i in self.r["csvOnly"] if i["source"] == "csv"}
        row = csv["video-lv-historia"]
        self.assertEqual((row["media"]["kind"], row["media"]["src"], row["media"]["embed"], row["media"]["end"], row["media"]["seconds"], row["online"]),
                         ("video", None, EMBED.format(LV), 480, 488, True))
        # started, it is held to the row's end mark (8:00 of the 8:08), plus 20 s
        self.assertEqual(self.r["csvHolds"]["video-lv-historia"], 500)
        self.assertEqual((row["en"]["title"], row["en"]["credit"], row["es"]["credit"]),
                         ("La Viña: its history", "Video © AA Grapevine, Inc. (La Viña)", "Video © AA Grapevine, Inc. (La Viña)"))
        self.assertFalse([i for i in self.r["csvOnly"] if i["id"] in ("live:video:V3RzyHdgQCY", "live:video:Bqb1FP0lx1E")],
                         "left to the CSV rows, as before")
        self.assertFalse([i for i in self.r["csvOnly"] + self.r["liveOnly"] if (i.get("media") or {}).get("kind") == "youtube"
                          and i["media"]["id"] in ("V3RzyHdgQCY", "Bqb1FP0lx1E")], "never YouTube's player for these two")

    def test_b_one_slide_per_file_with_site_media_words(self):
        items = self.r["full"]["items"]
        for fid in (GV, LV, AUDIO):
            self.assertEqual(sum(1 for i in items if fid in ((i.get("media") or {}).get("embed") or "")), 1, fid)
        ids = [i["id"] for i in items]
        for gone in ("video-gv-twelfth-step-tools", "video-lv-historia", "live:video:V3RzyHdgQCY", "live:video:Bqb1FP0lx1E"):
            self.assertNotIn(gone, ids)
        self.assertIn("prompt-free", ids)
        gv, lv = self.items[f"drive:{GV}"], self.items[f"drive:{LV}"]
        self.assertEqual((gv["en"]["title"], gv["es"]["title"], gv["en"]["credit"], gv["es"]["credit"]),
                         ("AA’s Twelfth Step Tools: Grapevine and La Viña", "Herramientas de AA para el Paso Doce: Grapevine y La Viña",
                          "Video © AA Grapevine, Inc.", "Video © AA Grapevine, Inc."))
        self.assertEqual((gv["pub"], gv["langs"], gv["channel"], gv["collection"], gv["weight"]), ("gv", ["en"], "videos", "media", 2),
                         "the CSV row's weight carried over")
        self.assertEqual((lv["pub"], lv["langs"], lv["weight"]), ("lv", ["en", "es"], 2))
        self.assertEqual((lv["media"]["captions"], lv["media"]["seconds"]), ([], 488))
        self.assertEqual((gv["media"]["w"], gv["media"]["h"], gv["media"]["poster"]), (1920, 1080, "/aagrapevine/assets/img/media/gv-twelfth-step-tools.webp"))
        self.assertFalse([p for p in self.r["full"]["problems"] if p["where"].startswith("Drive")], "no problem line")

    def test_c_a_video_without_a_saved_copy_streams(self):
        talk = self.items["drive:fileLongTalk000001"]
        self.assertEqual((talk["media"]["src"], talk["media"]["embed"], talk["media"]["seconds"], talk["online"], talk["en"]["title"],
                          talk["collection"]), (None, EMBED.format("fileLongTalk000001"), None, True, "Our committee at work", "main"))
        self.assertEqual(talk["media"]["poster"], "https://lh3.googleusercontent.com/d/fileLongTalk000001=s1920", "Drive's still of it")
        # Drive's player never plays by itself: its picture and Play for 15 s …
        for fid in ("fileLongTalk000001", GV, LV, AUDIO):
            self.assertEqual(self.r["durations"][f"drive:{fid}"], 15)
        # … and once a visitor taps Play, its length plus 20 s: site.media's; a file of the booth folder itself, whose
        # length the site does not know, the booth's longest-clip setting (mediaMax: 180 s)
        self.assertEqual(self.r["holds"], {**{f"drive:{f}": SECONDS[f] + 20 for f in (GV, LV, AUDIO)}, "drive:fileLongTalk000001": 200})

    def test_d_the_audio_story(self):
        a = self.items[f"drive:{AUDIO}"]
        self.assertEqual((a["type"], a["channel"], a["pub"], a["langs"]), ("audio", "sounds", "lv", ["es"]))
        self.assertEqual((a["media"]["kind"], a["media"]["poster"], a["media"]["captions"], a["media"]["embed"], a["media"]["seconds"]),
                         ("audio", "/aagrapevine/assets/img/media/lv-2020-01-cover.webp", [], EMBED.format(AUDIO), 292))
        self.assertEqual((a["es"]["title"], a["es"]["text"], a["es"]["credit"]),
                         ("«Carrito chocón» — una historia de la edición en audio de La Viña", "La Viña, enero–febrero de 2020",
                          "Audio © AA Grapevine, Inc. (La Viña, enero–febrero de 2020)."))
        self.assertEqual((a["en"]["title"], a["en"]["text"]), ("“Carrito chocón” — a story from La Viña’s audio edition",
                                                               "La Viña, January–February 2020"))

    def test_e_a_media_file_without_its_entry_waits(self):
        # a video or sound file put in booth/Media/ before its config/site.yml site.media entry: left out and named (its
        # raw name, no credit line, is not how the booth shows AA Grapevine's material); a picture there, and a video of
        # the main folder, show as before
        r = run_js(self, UNLISTED_JS, data={"media": MEDIA, "gv": GV}, now=NOW)
        self.assertEqual(r["ids"], [f"drive:{GV}", "drive:MediaPhoto0000001", "drive:MainVideo00000001"])
        self.assertEqual([p["where"] for p in r["problems"]], ["Drive: booth/Media/Victor E cartoon.mp4", "Drive: booth/Media/A story.mp3"])
        for p in r["problems"]:
            self.assertIn("in the Media folder but not in config/site.yml site.media: add its entry there first", p["en"])
            self.assertIn("está en la carpeta Media pero no en config/site.yml site.media: agrega primero allí su entrada", p["es"])
        self.assertEqual(r["main"], [None, None, EMBED.format("MainVideo00000001")])


UNLISTED_JS = r"""
const B = await imp("eleventy/filters/booth.js");
const row = (id, name, kind, collection) => ({ id: "drive:" + id, file_id: id, name, title: name.replace(/\.\w+$/, ""), kind, collection,
  langs: ["en"], download_url: "https://drive.usercontent.google.com/download?id=" + id + "&export=download&confirm=t",
  image_url: "https://lh3.googleusercontent.com/d/" + id + "=s1920" });
const drive = { collections: [{ id: "media", label: "Media", count: 4 }], items: [
  row(input.gv, "AA’S TWELFTH STEP TOOLS GRAPEVINE AND LA VIÑA.mp4", "video", "media"),
  row("MediaUnlisted00001", "Victor E cartoon.mp4", "video", "media"), row("MediaUnlistedSnd01", "A story.mp3", "audio", "media"),
  row("MediaPhoto0000001", "Our table.jpg", "photo", "media"), row("MainVideo00000001", "GV EN Our table.mp4", "video", "main")] };
const r = B.driveItems(drive, null, "/aagrapevine/", input.media);
const main = r.items.find((i) => i.id === "drive:MainVideo00000001");
out({ ids: r.items.map((i) => i.id), problems: r.problems, main: [main.en.credit, main.media.src, main.media.embed] });
"""


# ================================================================================================ the downloader
CORE_JS = r"""
const C = await imp("scripts/build/booth-media-core.mjs");
const real = fs.readFileSync("config/site.yml", "utf8");
const text = [
  "site:", "  title: x", "  about_videos:", "    - id: \"abc\"", "      media: \"one\"   # not the block", "  media:   # the committee's files",
  "    one:", "      kind: video", "      drive: \"1AAAAAAAAAAAAAAAAAAAAAAAAAAA\"   # a comment", "    two: { kind: audio, drive: 1BBBBBBBBBBBBBBBBBBBBBBBBBBB }",
  "    short: { drive: \"tooShort\" }", "  watch:", "    drive: \"1CCCCCCCCCCCCCCCCCCCCCCCCCCC\"", "booth:", "  media:", "    drive: \"1DDDDDDDDDDDDDDDDDDDDDDDDDDD\"",
].join("\n");
const row = (n, kind, collection, extra = {}) => ({ id: "drive:" + n, file_id: n, name: n + (kind === "audio" ? ".mp3" : ".mp4"), kind,
  collection, size_bytes: 1000, stamp: n.slice(-6).toLowerCase(), ...extra });
const ids = C.streamOnlyIds(real);
const rows = { items: [row("MediaFolderFile01", "video", "media"), row(ids[2], "audio", "main"), row("OrdinaryVideo001", "video", "main"),
  row("PosterInMedia0001", "poster", "media")] };
const kept = [{ name: "file01-old.mp4", bytes: 1000 }, { name: "deo001-ordinary.mp4", bytes: 1000 }];
// booth.offline_media on (the folder's own videos saved) — the Media folder and site.media still never are
const plan = C.plan(rows, { max_file_mb: 95, max_total_mb: 400, stream_only: ids, offline_media: true }, kept);
// …and as config/site.yml has it (off): every video and sound file streams
const planOff = C.plan(rows, { max_file_mb: 95, max_total_mb: 400, stream_only: ids, offline_media: C.offlineMedia(real) }, kept);
out({ real: ids, text: C.streamOnlyIds(text), none: C.streamOnlyIds("booth:\n  max_file_mb: 5\n"),
      is: [C.isStreamOnly({ collection: "media" }, []), C.isStreamOnly({ collection: "MEDIA" }, []), C.isStreamOnly({ collection: "media-2027" }, []),
           C.isStreamOnly({ file_id: ids[0], collection: "main" }, new Set(ids)), C.isStreamOnly({ id: "drive:" + ids[1] }, ids),
           C.isStreamOnly({ file_id: "Other0000000", collection: "main" }, ids)],
      plan, planOff, reason: C.reasonText("stream_only") });
"""


class Downloader(unittest.TestCase):
    def test_the_rule_in_the_plan(self):
        r = run_js(self, CORE_JS, needs_modules=False)
        self.assertEqual(r["real"], [GV, LV, AUDIO], "config/site.yml site.media's Drive ids, in its order")
        self.assertEqual(r["text"], ["1AAAAAAAAAAAAAAAAAAAAAAAAAAA", "1BBBBBBBBBBBBBBBBBBBBBBBBBBB"],
                         "only site: → media:, never another section's `drive:` nor an about video's `media:`")
        self.assertEqual(r["none"], [])
        self.assertEqual(r["is"], [True, True, False, True, True, False])
        p = r["plan"]
        self.assertEqual([s["file_id"] for s in p["stream"]], ["MediaFolderFile01", AUDIO, "PosterInMedia0001"])
        self.assertEqual([d["file_id"] for d in p["downloads"]], [])
        self.assertEqual([x["file_id"] for x in p["reuse"]], ["OrdinaryVideo001"])
        self.assertIn("file01-old.mp4", p["delete"], "a copy an earlier run kept of a stream-only file is deleted")
        self.assertIn("never downloaded, saved or published", r["reason"])
        off = r["planOff"]
        self.assertEqual([s["file_id"] for s in off["stream"]], ["MediaFolderFile01", AUDIO, "OrdinaryVideo001", "PosterInMedia0001"],
                         "booth.offline_media off (config/site.yml): every video and sound file streams")
        self.assertEqual((off["downloads"], off["reuse"]), ([], []))
        self.assertEqual(sorted(off["delete"]), ["deo001-ordinary.mp4", "file01-old.mp4"])

    def test_a_whole_run_saves_nothing_of_them(self):
        if not node_path():
            self.skipTest("Node.js is not installed")
        root = Path(tempfile.mkdtemp(prefix="gv-r39-media-"))
        self.addCleanup(shutil.rmtree, root, True)
        (root / "data" / "site").mkdir(parents=True)
        (root / "config").mkdir()
        shutil.copy(ROOT / "config" / "site.yml", root / "config" / "site.yml")
        booth = synced_booth()
        booth["items"] = [r for r in booth["items"] if r["collection"] == "media"]
        (root / "data" / "site" / "booth.json").write_text(json.dumps(booth, ensure_ascii=False), encoding="utf-8")
        files = root / ".cache" / "booth-media" / "files"
        files.mkdir(parents=True)
        old = next(r for r in booth["items"] if r["file_id"] == GV)
        (files / f"{old['stamp']}-aa-s-twelfth-step-tools.mp4").write_bytes(b"\0" * 100)     # an earlier run's copy
        env = {k: v for k, v in os.environ.items() if not k.startswith("BOOTH_MEDIA") and k != "GITHUB_STEP_SUMMARY"}
        env.update({"GITHUB_ACTIONS": "true", "NODE_NO_WARNINGS": "1", "GITHUB_STEP_SUMMARY": str(root / "summary.md")})
        out = subprocess.run([node_path(), str(ROOT / "scripts" / "build" / "booth-media.mjs"), "--root", str(root)], cwd=root, env=env,
                             capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(sorted(p.name for p in files.iterdir()), [], "nothing saved, the old copy deleted")
        m = json.loads((root / ".cache" / "booth-media" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(m["items"], {})
        self.assertEqual(sorted((s["file_id"], s["code"]) for s in m["skipped"]), sorted((f, "stream_only") for f in (GV, LV, AUDIO)))
        lines = [ln for ln in out.stdout.splitlines() if "Stream-only" in ln]
        self.assertEqual(len(lines), 1, out.stdout)
        self.assertIn("3 file(s)", lines[0])
        self.assertIn("01_LAVINA_JANFEB20_Carrito chocon.mp3", lines[0])
        self.assertNotIn("::warning", out.stdout, "the rule, not a problem")
        self.assertNotIn("Not saved", out.stdout)
        self.assertIn("Stream-only", (root / "summary.md").read_text(encoding="utf-8"))
        # --dry-run lists them apart too
        dry = subprocess.run([node_path(), str(ROOT / "scripts" / "build" / "booth-media.mjs"), "--root", str(root), "--dry-run"], cwd=root,
                             env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertIn("stream from the Drive share (stream-only: never downloaded): 3", dry.stdout)
        self.assertIn("download: 0", dry.stdout)


# ================================================================================================ the booth's screen
SCREEN_JS = PAGE_JS + r"""
const cfg = { lang: "en", base: "/aagrapevine/", json: "/aagrapevine/about/booth.json", build: "/aagrapevine/build.json", t: {},
              screen: input.screen };
const fetch = (u) => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(JSON.parse(JSON.stringify(input.show))), body: null });
const p = page({ html: input.html.replace("__CFG__", JSON.stringify(cfg)), url: "https://example.test/aagrapevine/about/?booth=start",
                 globals: { fetch, SITE: { lang: "en", base: "/aagrapevine/" } },
                 scripts: ["src/assets/js/booth-core.js", "src/assets/js/booth.js"] });
await p.ready();
const ID = input.show.items[0].id;
const onStage = () => { const s = p.$(".gvb-stage [data-item]"); return s ? s.getAttribute("data-item") : null; };
const frame = () => p.$(".gvb-stage iframe");
let btn = null, t = 0;
for (let i = 0; i < 40 && !btn; i++) { await p.tick(250); t += 250; btn = p.$(".gvb-stage [data-gvb-drive-play]"); }
const res = { first: onStage(), label: btn && btn.getAttribute("aria-label"), lang: btn && btn.getAttribute("lang"),
              words: btn && [...btn.querySelectorAll(".gvb-drive-pill > span")].map((x) => x.textContent).join(" "), poster: (p.$(".gvb-stage .gvb-drive-poster") || { getAttribute: () => null }).getAttribute("src"),
              video: !!p.$(".gvb-stage video"), iframe: !!frame() };
if (!input.play) {
  // nobody taps Play: the slide keeps its own time (15 s), then the show moves on — the slide on stage each second
  res.seq = [];
  for (let i = 0; i < 20; i++) { await p.tick(1000); res.seq.push(onStage()); }
} else {
  p.click(btn);
  await p.tick(100);
  const f = frame();
  res.frame = f && { src: f.getAttribute("src"), allow: f.getAttribute("allow"), fs: f.hasAttribute("allowfullscreen"), title: f.getAttribute("title"),
                     loading: f.getAttribute("loading") };
  // a minute later, and after the slide's own 15 s plus the watchdog's 20: still there
  await p.tick(60000);
  res.after60 = [onStage(), !!frame()];
  // near the end of its hold (336 s), a tap inside Drive's player: the window loses the focus to its frame
  await p.tick(260000);
  frame().focus();
  p.fire(p.win, "blur", { bubbles: false });
  await p.tick(100000);
  res.afterTap = [onStage(), !!frame()];
  // Skip: the next slide, the player taken out
  const skip = [...p.$$(".gvb-stage .gvb-mediabtn")].pop();
  res.sound = p.$$(".gvb-stage .gvb-mediabtn").length;
  p.click(skip);
  await p.tick(1500);
  res.skipped = [onStage(), !!frame(), p.$$("iframe").length];
}
res.errors = p.errors.map(String);
out(res);
"""
SCREEN_HTML = """
<section data-gvb-section><div data-gvb-pv-frame><div data-gvb-still>Welcome</div></div>
<button type="button" data-gvb-preview>Preview here</button><div data-gvb-pv-ctl hidden></div></section>
<script type="application/json" id="gvb-config">__CFG__</script>
<template id="gvb-icons"><span data-gvb-icon="play"><svg class="gvb-ic"></svg></span></template>
<template id="gvb-tpl"><div class="gvb" role="dialog" aria-modal="true" tabindex="-1" data-gvb><div class="gvb-host" data-gvb-host></div></div></template>
"""
BOOTH_WORDS = json.loads((ROOT / "src" / "_i18n" / "booth.json").read_text(encoding="utf-8"))
SCREEN_WORDS = {lang: {k: v[lang] for k, v in BOOTH_WORDS.items() if k.startswith("booth.screen.")} for lang in ("en", "es")}


class Screen(unittest.TestCase):
    def item(self) -> dict:
        words = {"title": "AA’s Twelfth Step Tools: Grapevine and La Viña", "text": "", "choices": [], "answer": "", "explain": "",
                 "credit": "Video © AA Grapevine, Inc.", "rows": []}
        media = {"kind": "video", "src": None, "id": None, "short": False, "local": False, "poster": "/aagrapevine/assets/img/media/gv-twelfth-step-tools.webp",
                 "start": 0, "end": None, "muted": False, "fit": "contain", "w": 1920, "h": 1080, "bytes": None, "captions": [],
                 "embed": EMBED.format(GV), "seconds": 316}
        return {"id": f"drive:{GV}", "source": "drive", "type": "video", "channel": "videos", "pub": "gv", "langs": ["en"], "en": words,
                "es": None, "correct": None, "seconds": None, "reveal": None, "weight": 1, "from": None, "until": None, "tags": [],
                "collection": "media", "first": True, "order": None, "media": media, "online": True, "qr": None, "qr_es": None, "url": None,
                "until_ts": None}

    def note(self) -> dict:
        """Another slide for the show to move on to: a note of the booth folder."""
        words = {"title": "Welcome", "text": "Ask us about the magazines.", "choices": [], "answer": None, "explain": None, "credit": None, "rows": []}
        return {**self.item(), "id": "drive:noteWelcome001", "type": "message", "channel": "notes", "pub": "both", "en": words,
                "collection": "main", "first": False, "media": None, "online": False}

    def run_screen(self, play: bool) -> dict:
        show = {"app": "gv-booth", "version": "t1", "built": "2026-11-28T12:00:00Z", "as_of": "2026-11-28", "items": [self.item(), self.note()],
                "defaults": {"lang": "en"}}
        return run_js(self, SCREEN_JS, data={"html": SCREEN_HTML, "show": show, "play": play, "screen": SCREEN_WORDS}, needs_modules=False,
                      timeout=300)

    def test_the_drive_slide_until_play(self):
        r = self.run_screen(False)
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["first"], f"drive:{GV}")
        # the file's picture and Play — nothing of Drive's before a visitor asks
        self.assertEqual((r["poster"], r["video"], r["iframe"]), ("/aagrapevine/assets/img/media/gv-twelfth-step-tools.webp", False, False))
        self.assertEqual((r["label"], r["lang"], r["words"]),
                         ("Play 5:16 — the video “AA’s Twelfth Step Tools: Grapevine and La Viña”", "en", "Play 5:16"))
        # nobody taps it: its own time (15 s), then the show goes on
        left = next(i for i, x in enumerate(r["seq"]) if x != f"drive:{GV}") + 1
        self.assertTrue(14 <= left <= 17, r["seq"])

    def test_play_holds_the_slide(self):
        r = self.run_screen(True)
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["frame"], {"src": EMBED.format(GV) + "?autoplay=1", "allow": "autoplay; fullscreen", "fs": True, "loading": "eager",
                                      "title": "AA’s Twelfth Step Tools: Grapevine and La Viña — Google Drive’s player"})
        self.assertEqual(r["after60"], [f"drive:{GV}", True], "held for the file's length (5:16 + 20 s)")
        self.assertEqual(r["afterTap"], [f"drive:{GV}", True], "a tap inside Drive's player holds it again")
        self.assertEqual(r["sound"], 1, "Skip only: Drive's player has its own sound button")
        self.assertNotEqual(r["skipped"][0], f"drive:{GV}")
        self.assertEqual(r["skipped"][1:], [False, 0], "Skip takes the player out")


# ================================================================================================ the rule
class Rule(unittest.TestCase):
    def test_no_recording_in_the_repository(self):
        try:
            tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                                     check=True).stdout.split("\n")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("not a git checkout")  # (as its twin in tests/test_presentations_media.py: a copy git doesn't know)
        media = [f for f in tracked if re.search(r"\.(mp4|m4v|mov|webm|mp3|m4a|aac|wav|ogg|oga|opus|flac)$", f, re.I)]
        # none at all: with Google Drive's own player, no browser check plays a clip of its own
        self.assertEqual(media, [], "no video or sound file in Git")
        ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertRegex(ignore, r"(?m)^\.cache/$", "the build's media copies (.cache/booth-media) never go to git")


if __name__ == "__main__":
    unittest.main()
