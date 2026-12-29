"""Instagram → data/raw/instagram.json  (+ small WebP thumbnails in src/assets/cache/ig/)

Keeps the newest posts of the two official accounts listed in config/site.yml
(`sources.instagram.accounts`: @alcoholicsanonymous_gv = "gv", @alcoholicosanonimos_lv = "lv").

Run from the repo root:
    python -m scripts.sync.instagram                 # normal daily run
    python -m scripts.sync.instagram --dry-run -v    # fetch + print, write nothing
    python -m scripts.sync.instagram --strategies web_profile_info,profile_html   # test one path

-----------------------------------------------------------------------------
HOW IT FINDS POSTS  (per account, the first strategy that returns posts wins)
-----------------------------------------------------------------------------
  1. graph_api        Official Instagram Graph API "Business Discovery".
                      Only runs when the GitHub secrets IG_ACCESS_TOKEN and
                      IG_BUSINESS_ID exist (see "OPTIONAL: OFFICIAL API" below).
                      Most reliable; returns the newest 30 posts.
  2. profile_embed    The public profile *embed* page https://www.instagram.com/<user>/embed/
                      (the widget Instagram offers websites). No key needed.
                      Returns the newest ~6 posts with caption, date and image —
                      plenty for a daily run. (Verified working Sept 2026.)
  3. web_profile_info Instagram's anonymous web JSON endpoint (i.instagram.com and
                      www.instagram.com). Often answers HTTP 429 to data-center IPs;
                      tried once per host, never hammered.
  4. profile_html     The public profile page. Served to our honest bot User-Agent it
                      embeds the newest ~12 posts (incl. pinned) as JSON; browsers get a
                      login wall. Also used as a "gap fill" after profile_embed when those
                      6 posts don't reach back to the newest post we already had (first
                      run, or the daily job was down for a few days).
  5. rsshub           Optional RSSHub mirrors from config `sources.instagram.rsshub_instances`.
  6. embed_hovercard  Last resort: the embed of the newest post we already know lists
                      the account's 2 newest posts.
  +  manual           content/instagram.yml — always merged in (see that file). A YAML mistake in it
                      keeps the hand-listed posts of the last run, pictures and all, with a note
                      naming the file and the line (stats.warnings) — never drops them.

Then every known post that still lacks a caption / image / type is "enriched" from its
public post embed https://www.instagram.com/p/<code>/embed/captioned/ (capped per run,
2.5–4 s apart). The publish date never needs the network: Instagram shortcodes encode
the media id, whose top bits are the creation time in milliseconds.

The file is cumulative: known posts are never lost when Instagram blocks us for a day
(ok=false + error is written instead, so /status/ shows it). The newest
`keep_per_account` (default 256 — the owner's choice of November 28, 2026: "as long as we can, or at
least 256 of each") posts per account are kept; older posts and their thumbnails are pruned (manual
posts are never pruned — remove them from the YAML). Each thumbnail (≤ 480 px) has a 256 px list copy
"<name>.sm.webp" next to it (save_small_copy). 256 is about 3½ months of Grapevine's posts and 4½ of
La Viña's (~2.3 and ~1.9 a day, September–November 2026) — well over the 62 days the monthly digest
needs: a month's digest is on /digest/ all through the next one and counts that month's posts from
this file.

REMOVED POSTS (a deleted, archived or now-private post leaves the site — anonymity)
  Each run re-checks some complete posts that are no longer in the profile listing through their
  public post embed — a full (nightly) run up to `recheck_per_run` (default 30), a quick refresh
  (--quick-sweep: the midday and evening refreshes, run_all QUICK_ARGS / REFRESH_ALSO) up to
  `recheck_per_quick_run` (default 25), --no-enrich none: first a post already found missing once,
  then a post that vanished from the listing while older ones are still in it, then the one checked
  longest ago (never checked: the oldest post first). With 256 posts per account, ~500 posts are not
  listed; 30 + 25 + 25 = 80 a day look each of them up about every 6 days (config/site.yml says the
  arithmetic). Every look-up waits for the polite gap of the instagram.com session (2.5 s, plus
  0–1.5 s of jitter), and the re-check stops for the run when less than SWEEP_RESERVE_SECONDS of the
  module's time budget is left (--max-minutes; the quick refreshes give it 4), so a slow Instagram
  never makes a run late: the posts it did not get to are the first in line next time. A post counts as "not there" when its
  embed is unusable (the generic page) or answers 404/410 — but only if the embed of a post of
  the SAME account and the same kind (a post or a Reel) DID work after that answer in the same
  run (one we enriched or re-checked, else one control request for the newest listed post of
  that account and kind — or, when none of that kind is listed, the account's newest listed post
  of any kind: the listings do not say which posts are Reels, and every post's embed has the
  same address, so a deleted Reel still leaves the site — anonymity first): a login wall or a
  block — also one that begins during the run — makes every embed unusable, and an account
  that turned embedding off makes its own embeds unusable while the others work, so it proves
  nothing.
  429 / 401 / 403 / a redirect to the login page / no answer stop the re-check for the run
  and decide nothing (a network error is never a "not there" answer). A post found "not there" twice,
  at least GONE_CONFIRM_HOURS apart, is removed with its thumbnail (stats.removal): found missing once,
  it is the first asked in every later run until then — so a post Instagram no longer shows leaves the
  site within about a week (its turn, then a run 12 hours or more later). Posts listed by hand are not re-checked (the
  YAML decides). The marks live in the envelope's `removal` ({shortcode: {checked, missing}}).

A NOTE ON INSTAGRAM'S RULES
  instagram.com/robots.txt disallows generic crawlers and Meta's terms restrict automated
  collection. This module does not crawl: it requests two public embed pages a run (plus a
  few dozen post embeds, one every few seconds), identifies itself honestly with the committee bot User-Agent, and only
  shows short teasers that link back to Instagram. The fully sanctioned path is the official
  API (strategy 1). To use ONLY the official API + the manual list, set in config/site.yml:
      sources: { instagram: { anonymous: false } }        (or env IG_ANONYMOUS=0)

-----------------------------------------------------------------------------
OPTIONAL: OFFICIAL API  (IG_ACCESS_TOKEN + IG_BUSINESS_ID) — free, ~30 minutes, one time
-----------------------------------------------------------------------------
Business Discovery lets ANY Instagram *professional* account read the public posts of other
professional accounts (AA Grapevine's accounts are professional accounts).

  1. The committee needs its own Instagram account switched to "Professional"
     (Instagram app → Settings → Account type and tools → Switch to professional → Business;
     free) and linked to a Facebook Page the committee manages (Page → Settings →
     Linked accounts → Instagram).
  2. At https://developers.facebook.com → My Apps → Create app → type "Business".
     Add the product "Instagram" (Instagram API with Facebook Login).
  3. Get a token that does not expire (recommended):
       business.facebook.com → Settings → Users → System users → Add (Admin) →
       "Assign assets": the Facebook Page (+ the app) → "Generate new token" for your app,
       with permissions: instagram_basic, pages_show_list, pages_read_engagement,
       business_management.  Token expiry: "Never".
     (Alternative: Graph API Explorer → User token with the same permissions → exchange for a
      60-day long-lived token:  GET https://graph.facebook.com/v21.0/oauth/access_token?
      grant_type=fb_exchange_token&client_id=APP_ID&client_secret=APP_SECRET&fb_exchange_token=TOKEN
      — this one must be renewed every 60 days; /status/ shows an error when it expires.)
  4. Find IG_BUSINESS_ID (the committee's Instagram *business account id*, a long number):
       https://graph.facebook.com/v21.0/me/accounts?fields=name,instagram_business_account{id,username}&access_token=TOKEN
     → use instagram_business_account.id  (NOT the Page id).
  5. GitHub repo → Settings → Secrets and variables → Actions → "New repository secret":
       IG_ACCESS_TOKEN = the token,   IG_BUSINESS_ID = the id from step 4.
  Optional: env IG_GRAPH_VERSION (default v21.0; Meta forwards retired versions automatically).
  The token is sent only to graph.facebook.com and is never logged.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import random
import re
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import requests
import yaml

from .common import (
    CACHE_ASSETS,
    CONTENT_DIR,
    PoliteSession,
    body_capped,
    clean_text,
    close_quietly,
    detect_lang,
    get_logger,
    load_config,
    load_raw,
    make_item,
    merge_items,
    now_iso,
    parse_iso,
    run_module,
    save_raw,
    strip_html,
    to_iso,
    truncate,
)

SOURCE = "instagram"
log = get_logger(SOURCE)

THUMB_DIR = CACHE_ASSETS / "ig"
THUMB_URL = "/assets/cache/ig/"
MANUAL_FILE = CONTENT_DIR / "instagram.yml"
AVATAR_PREFIX = "_avatar_"

DEFAULT_KEEP_PER_ACCOUNT = 256          # about 3½–4½ months of posts (see the docstring)
DEFAULT_ENRICH_PER_RUN = 25
DEFAULT_RECHECK_PER_RUN = 30            # removal re-checks of a full run (docstring: REMOVED POSTS)
DEFAULT_RECHECK_PER_QUICK_RUN = 25      # … of a quick refresh (--quick-sweep)
SWEEP_RESERVE_SECONDS = 45              # the re-check stops with less than this left of the time budget
GONE_CONFIRM_HOURS = 12                 # the second "not there" answer must come this long after the first
LISTING_SPAN_DAYS = 14                  # listed posts older than the newest by more than this are pinned ones
DEFAULT_MAX_MINUTES = 8.0
ENRICH_RETRY_DAYS = 3          # re-try a post whose embed was unusable after N days
THUMB_MAX_W, THUMB_MAX_H, THUMB_QUALITY = 480, 720, 70
# The small list copy "<name>.sm.webp" next to each thumbnail (save_small_copy below): 256 px wide, at most 384 tall.
SMALL_MAX_W, SMALL_MAX_H = 256, 384
AVATAR_MAX, AVATAR_REFRESH_DAYS = 160, 7
IMAGE_MAX_BYTES = 12 * 1024 * 1024

ALL_STRATEGIES = ("graph_api", "profile_embed", "web_profile_info", "profile_html", "rsshub", "embed_hovercard")
ANONYMOUS_STRATEGIES = {"profile_embed", "web_profile_info", "profile_html", "embed_hovercard"}

# Instagram's public web app id (sent by instagram.com itself on every XHR).
IG_APP_ID = "936619743392459"
DESKTOP_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/128.0.0.0 Safari/537.36")
MOBILE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_6 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/17.6 Mobile/15E148 Safari/604.1")
# Headers a browser sends when it loads an embed inside an <iframe> on another site.
IFRAME_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,es;q=0.8",
    "Sec-Fetch-Dest": "iframe",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "cross-site",
}

MEDIA_TYPES = {  # every spelling Instagram uses → schema value
    "graphimage": "image", "image": "image", "xdtgraphimage": "image", "1": "image",
    "graphvideo": "video", "video": "video", "xdtgraphvideo": "video", "2": "video", "reels": "video",
    "graphsidecar": "carousel", "carousel_album": "carousel", "sidecar": "carousel",
    "xdtgraphsidecar": "carousel", "8": "carousel", "carousel": "carousel",
    # logged-out profile page ("Polaris" web app) type names
    "xigpolarisimagemedia": "image", "xigpolarisvideomedia": "video",
    "xigpolariscarouselmedia": "carousel", "xigpolarissidecarmedia": "carousel",
}

# --------------------------------------------------------------------------- shortcodes
_SC_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
_SC_INDEX = {c: i for i, c in enumerate(_SC_ALPHABET)}
_IG_EPOCH_MS = 1314220021721          # Instagram's id epoch (2011-08-24 21:07:01.721 UTC)
SHORTCODE_RE = re.compile(r"^[A-Za-z0-9_-]{8,40}$")
POST_URL_RE = re.compile(
    r"instagram\.com/(?:[A-Za-z0-9_.]+/)?(p|reel|reels|tv)/([A-Za-z0-9_-]{8,40})", re.I)


def shortcode_to_id(sc: str) -> int | None:
    """'DXEcB00AFOo' → 3874344850174268328 (public shortcodes are 11 chars; longer ones
    carry a private suffix, only the first 11 chars encode the id)."""
    sc = (sc or "")[:11]
    n = 0
    for ch in sc:
        if ch not in _SC_INDEX:
            return None
        n = n * 64 + _SC_INDEX[ch]
    return n or None


def id_to_shortcode(media_id: int | str) -> str | None:
    try:
        n = int(str(media_id).split("_")[0])   # "<media>_<owner>" ids exist too
    except (TypeError, ValueError):
        return None
    out = ""
    while n > 0:
        n, r = divmod(n, 64)
        out = _SC_ALPHABET[r] + out
    return out or None


def date_from_media_id(media_id: int | None) -> str | None:
    """Creation time is encoded in the top 41 bits of the media id (ms since IG epoch)."""
    if not media_id:
        return None
    try:
        ts = ((int(media_id) >> 23) + _IG_EPOCH_MS) / 1000.0
        dt = datetime.fromtimestamp(ts, timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None
    if dt.year < 2010 or dt > datetime.now(timezone.utc) + timedelta(days=2):
        return None
    return to_iso(dt)


def date_from_shortcode(sc: str) -> str | None:
    return date_from_media_id(shortcode_to_id(sc))


def parse_post_url(url: str) -> tuple[str | None, bool]:
    """Instagram post/reel URL → (shortcode, is_reel)."""
    m = POST_URL_RE.search(url or "")
    if not m:
        return None, False
    return m.group(2), m.group(1).lower() in ("reel", "reels")


def post_url(sc: str, is_reel: bool = False) -> str:
    return f"https://www.instagram.com/{'reel' if is_reel else 'p'}/{sc}/"


def embed_url(sc: str) -> str:
    return f"https://www.instagram.com/p/{sc}/embed/captioned/"


def ts_to_iso(value: Any) -> str | None:
    """Unix seconds / ISO string ('2026-09-23T12:00:14+0000') → UTC ISO 'Z'."""
    if value in (None, "", 0):
        return None
    try:
        if isinstance(value, (int, float)) or str(value).isdigit():
            return to_iso(datetime.fromtimestamp(float(value), timezone.utc))
        s = str(value).strip()
        s = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", s).replace("Z", "+00:00")
        return to_iso(datetime.fromisoformat(s))
    except (ValueError, OverflowError, OSError):
        return None


def norm_media_type(value: Any, is_video: bool | None = None) -> str | None:
    if value not in (None, ""):
        mt = MEDIA_TYPES.get(str(value).lower().replace(" ", ""))
        if mt:
            return mt
    if is_video is True:
        return "video"
    if is_video is False:
        return "image"
    return None


# --------------------------------------------------------------------------- captions
_HASHTAG_RE = re.compile(r"(?<![\w&])#([0-9A-Za-zÀ-ÖØ-öø-ÿ_]{2,40})")


def drop_broken(text: str | None) -> str:
    """`text` without U+FFFD, the "broken character" sign browsers draw as a black diamond with a question mark: some
    of AA Grapevine's captions have one where an emoji was cut in half ("… Service Office. \ufffdwww.aagrapevine.org")."""
    return re.sub("\ufffd+", "", text or "")


def clean_caption(caption: str | None) -> str:
    """Normalize a caption: unify newlines, drop '.'/'-' spacer lines, drop trailing
    hashtag-only lines (they are kept separately as tags)."""
    if not caption:
        return ""
    text = drop_broken(str(caption)).replace("\r\n", "\n").replace("\r", "\n").replace("\u2028", "\n")
    lines = [ln.strip() for ln in text.split("\n")]
    lines = [ln for ln in lines if not re.fullmatch(r"[.\-_•·⠀\s]*", ln) or ln == ""]
    while lines and (not lines[-1] or re.fullmatch(r"(?:[#@][\w.À-ÿ]+[\s,.]*)+", lines[-1])):
        lines.pop()
    out = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", out).strip()


def hashtags(caption: str | None, limit: int = 8) -> list[str]:
    seen: list[str] = []
    for tag in _HASHTAG_RE.findall(caption or ""):
        t = tag.lower()
        if t not in seen:
            seen.append(t)
        if len(seen) >= limit:
            break
    return seen


def title_from_caption(caption: str, fallback: str, limit: int = 90) -> str:
    """First meaningful line of the caption, ≤ ~90 chars, cut at a word boundary."""
    for raw in (caption or "").split("\n"):
        line = clean_text(raw)
        line = re.sub(r"^(?:[#@][\w.À-ÿ]+\s*)+$", "", line)       # hashtag/mention-only lines
        line = line.rstrip(":;,-–— ")                             # "October 20% off:" → "… off"
        if len(re.sub(r"[\W_]+", "", line)) >= 3:
            if len(line) <= limit:
                return line
            cut = line[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:.-–— ")
            return (cut or line[: limit - 1]) + "…"
    return fallback


def summary_from_caption(caption: str) -> str:
    return truncate(re.sub(r"\s*\n\s*", " ", caption or ""), 400)


def shown_lang(title: str | None, summary: str | None, prior: str) -> str:
    """The language of a post as the site shows it: of its summary — the caption's first 400 characters
    (summary_from_caption), which start with its title —, else of its title; `prior` (the account's: La Viña's
    "es", Grapevine's "en") when the words don't tell. (Since round 50, audit content-4: AA Grapevine writes some
    captions in three languages, "Important Update: 2027 Price Increase … /// Aviso importante: incremento de
    precios en 2027 … /// Avis important : …"; judged on the WHOLE caption, the Spanish part's accents outweighed
    the English the post shows, so ig:DgnkHohDdux was stored as Spanish and /es/whats-new/ showed its English
    words as if they were Spanish.)"""
    return detect_lang(clean_text(summary) or clean_text(title), prior)


def rejudge_langs(items: list[dict]) -> list[str]:
    """Every kept post's language judged again on the words the site shows of it (shown_lang), in place → the ids
    that changed. build_item judges only this run's posts (each account's newest few, and the ones that still miss
    something); merge_items carries every other post over as an earlier run stored it — so a post stored with the
    language of its WHOLE caption (ig:DgnkHohDdux, "es", before round 50) would have kept it until it was pruned.
    Only a post whose caption is known and gave words (a summary: an empty caption's post keeps its account's
    language, as build_item gives it); the stored language is the prior, so words that tell nothing never change
    it, and a post already judged this way stays as it is."""
    changed = []
    for it in items:
        for k in ("title", "summary"):          # (a post an earlier run stored with a broken character: drop_broken)
            if "\ufffd" in str(it.get(k) or ""):
                it[k] = clean_text(drop_broken(it[k]))
        ex = it.get("extra") or {}
        if not ex.get("caption_known") or not clean_text(it.get("summary")):
            continue
        key = str(it.get("category") or ex.get("account") or "gv")
        stored = it.get("lang") or ("es" if key == "lv" else "en")
        lang = shown_lang(it.get("title"), it.get("summary"), stored)
        if lang != it.get("lang"):
            it["lang"] = lang
            changed.append(it["id"])
    return changed


# --------------------------------------------------------------------------- post records
def new_post(shortcode: str, account: str | None, strategy: str, **kw) -> dict:
    """Normalized in-memory record, independent of where it came from."""
    rec = {
        "shortcode": shortcode, "account": account, "strategy": strategy,
        "username": None, "caption": None,          # None = unknown, "" = known to be empty
        "date": None, "media_type": None, "image_url": None, "is_reel": False,
        "manual": False, "verify": False,           # verify=True → keep only if its embed confirms it
        "media_id": None,
    }
    rec.update({k: v for k, v in kw.items() if v is not None})
    return rec


def merge_post(a: dict, b: dict) -> dict:
    """Combine two records of the same shortcode; known values win over unknown ones."""
    out = dict(a)
    for k, v in b.items():
        if k in ("manual", "is_reel"):
            out[k] = bool(out.get(k)) or bool(v)
        elif k == "verify":
            out[k] = bool(out.get(k)) and bool(v)
        elif out.get(k) in (None, "") and v not in (None, ""):
            out[k] = v
    return out


def _caption_of(node: dict) -> str | None:
    edges = ((node.get("edge_media_to_caption") or {}).get("edges")) or []
    if edges:
        return ((edges[0] or {}).get("node") or {}).get("text") or ""
    cap = node.get("caption")
    if isinstance(cap, dict):
        return cap.get("text") or ""
    if isinstance(cap, str):
        return cap
    return "" if "edge_media_to_caption" in node else None


def _best_image(node: dict) -> str | None:
    """Smallest rendition that is still ≥ our thumbnail width (saves bandwidth)."""
    cands = []
    for r in node.get("display_resources") or []:
        if isinstance(r, dict) and r.get("src"):
            cands.append((int(r.get("config_width") or 0), r["src"]))
    for r in ((node.get("image_versions2") or {}).get("candidates")) or []:
        if isinstance(r, dict) and r.get("url"):
            cands.append((int(r.get("width") or 0), r["url"]))
    big = sorted(c for c in cands if c[0] >= THUMB_MAX_W)
    if big:
        return big[0][1]
    return node.get("display_url") or node.get("thumbnail_src") or (max(cands)[1] if cands else None)


def post_from_graphql(node: dict, account: str, strategy: str, username: str | None = None) -> dict | None:
    """Node from the profile embed (`shortcode_media`) or web_profile_info (`edges[].node`)."""
    if not isinstance(node, dict):
        return None
    sc = node.get("shortcode") or node.get("code") or id_to_shortcode(node.get("id") or node.get("pk") or 0)
    if not sc or not SHORTCODE_RE.match(sc):
        return None
    owner = node.get("owner") or node.get("user") or {}
    media_type = (norm_media_type(node.get("__typename")) or norm_media_type(node.get("media_type"))
                  or norm_media_type(None, node.get("is_video")))
    return new_post(
        sc, account, strategy,
        username=(owner.get("username") if isinstance(owner, dict) else None) or username,
        caption=_caption_of(node),
        date=ts_to_iso(node.get("taken_at_timestamp") or node.get("taken_at")) or date_from_shortcode(sc),
        media_type=media_type,
        image_url=_best_image(node) or node.get("display_uri"),
        is_reel=(node.get("product_type") == "clips"),
        media_id=str(node.get("pk") or node.get("id") or "") or None,
    )


_CONTEXT_JSON_RE = re.compile(r'"contextJSON"\s*:\s*"((?:[^"\\]|\\.)*)"')


def parse_context_json(page: str) -> dict | None:
    """The embed pages carry their data as a JSON *string* inside a JS array:
    ... "contextJSON":"{\\"context\\":{...}}" ...  → decode twice."""
    for m in _CONTEXT_JSON_RE.finditer(page or ""):
        try:
            data = json.loads(json.loads('"' + m.group(1) + '"'))
        except (ValueError, TypeError):
            continue
        if isinstance(data, dict) and isinstance(data.get("context"), dict):
            return data["context"]
    return None


def parse_post_embed(page: str) -> dict | None:
    """Public post embed (/p/<code>/embed/captioned/) → fields, or None when the page is the
    generic app shell (post deleted/private, or we were served a login wall)."""
    from bs4 import BeautifulSoup   # local import: only needed when enriching

    if not page or 'class="Embed' not in page:
        return None
    soup = BeautifulSoup(page, "lxml")
    emb = soup.select_one(".Embed[data-media-id], .Embed")
    if emb is None:
        return None
    out: dict[str, Any] = {
        "media_id": emb.get("data-media-id") or None,
        "owner_id": emb.get("data-owner-id") or None,
        "media_type": norm_media_type(emb.get("data-media-type")),
        "permalink": (emb.get("data-permalink") or "").split("?")[0] or None,
    }
    user = soup.select_one(".UsernameText") or soup.select_one(".CaptionUsername")
    out["username"] = clean_text(user.get_text()) if user else None

    cap = soup.select_one(".Caption")
    if cap is not None:
        for junk in cap.select(".CaptionUsername, .CaptionComments"):
            junk.decompose()
        for br in cap.find_all("br"):
            br.replace_with("\n")
        out["caption"] = cap.get_text().strip()
    else:
        out["caption"] = ""      # captionless post: the embed has no .Caption block

    img = soup.select_one("img.EmbeddedMediaImage") or soup.select_one(".EmbeddedMedia img")
    poster = soup.select_one("video[poster]")
    out["image_url"] = (img.get("src") if img else None) or (poster.get("poster") if poster else None)

    # The hover card shows the owner's newest posts; their CDN URLs carry
    # ig_cache_key=<base64(media id)>.
    hover: list[str] = []
    for im in soup.select(".HoverCardPhotos img"):
        for key in re.findall(r"ig_cache_key=([A-Za-z0-9%=+/_-]+)", (im.get("src") or "") + " " + (im.get("srcset") or "")):
            try:
                raw = unquote(key).split(".")[0]
                mid = base64.b64decode(raw + "=" * (-len(raw) % 4)).decode("ascii")
            except (ValueError, UnicodeDecodeError):
                continue
            sc = id_to_shortcode(mid) if mid.isdigit() else None
            if sc and sc not in hover:
                hover.append(sc)
    out["hover"] = hover
    return out


def _walk_dicts(obj: Any):
    """Yield every dict inside a JSON structure (iteratively deep, bounded)."""
    stack = [(obj, 0)]
    while stack:
        cur, d = stack.pop()
        if d > 60:
            continue
        if isinstance(cur, dict):
            yield cur
            stack.extend((v, d + 1) for v in cur.values() if isinstance(v, (dict, list)))
        elif isinstance(cur, list):
            stack.extend((v, d + 1) for v in cur if isinstance(v, (dict, list)))


_JSON_SCRIPT_RE = re.compile(r'<script type="application/json"[^>]*>(.*?)</script>', re.S)


def parse_profile_html(page: str, account: str, username: str) -> list[dict]:
    """Posts from the Relay JSON blocks of a profile page. Only media whose owner is the
    account itself are kept (the page can also mention other users' posts)."""
    found: dict[str, dict] = {}
    for m in _JSON_SCRIPT_RE.finditer(page or ""):
        body = m.group(1)
        if '"code"' not in body:
            continue
        try:
            data = json.loads(body)
        except ValueError:
            continue
        for d in _walk_dicts(data):
            code = d.get("code")
            if not (isinstance(code, str) and SHORTCODE_RE.match(code) and ("pk" in d or "id" in d)
                    and any(k in d for k in ("caption", "display_uri", "media_type", "image_versions2"))):
                continue
            owner = d.get("user") or d.get("owner") or {}
            owner_name = (owner.get("username") if isinstance(owner, dict) else "") or ""
            if owner_name.lower() != username.lower() or code in found:
                continue
            p = post_from_graphql(d, account, "profile_html", username)
            if p:
                found[code] = p
    return sorted(found.values(), key=lambda p: p.get("date") or "", reverse=True)


def post_from_graph_api(m: dict, account: str, username: str) -> dict | None:
    """One `business_discovery.media.data[]` entry → record."""
    sc, is_reel = parse_post_url(m.get("permalink") or "")
    if not sc:
        return None
    mt = norm_media_type(m.get("media_type"))
    image = m.get("thumbnail_url") or (m.get("media_url") if mt == "image" else None)
    if not image:
        for ch in ((m.get("children") or {}).get("data")) or []:
            if str(ch.get("media_type", "")).upper() == "IMAGE" and ch.get("media_url"):
                image = ch["media_url"]
                break
    return new_post(sc, account, "graph_api", username=username, caption=m.get("caption") or "",
                    date=ts_to_iso(m.get("timestamp")) or date_from_shortcode(sc), media_type=mt,
                    image_url=image, is_reel=is_reel or "/reel/" in (m.get("permalink") or ""),
                    media_id=str(m.get("id") or "") or None)


# --------------------------------------------------------------------------- HTTP / strategies
class StrategyError(Exception):
    """A strategy could not produce posts (message is shown in stats / on /status/). `status`: the HTTP
    status Instagram answered with, when that was the reason."""

    def __init__(self, msg: str = "", status: int | None = None):
        super().__init__(msg)
        self.status = status


class Skip(StrategyError):
    """Strategy not applicable (not configured / disabled) — not an error."""


class Fetcher:
    """All network access for this module: one polite session for instagram.com (never
    faster than one request per ~2.5–4 s), one for the image CDN, a run deadline, and
    'circuit breakers' so a 429 on one endpoint family stops further calls to it."""

    def __init__(self, cfg: dict, deadline: float, dry_run: bool = False):
        self.cfg = cfg
        self.deadline = deadline
        self.dry_run = dry_run
        crawler = (load_config().get("sources", {}) or {}).get("crawler", {}) or {}
        self.bot_ua = crawler.get("user_agent") or "NETA65-GrapevineCommitteeBot/2.0"
        # robots.txt of instagram.com disallows every generic agent, so PoliteSession's robots
        # check would refuse everything; we deliberately limit ourselves to a handful of
        # public embed URLs instead (see module docstring). retries=1: never retry a 429.
        self.ig = PoliteSession(user_agent=self.bot_ua, min_delay=2.5, respect_robots=False,
                                timeout=20, retries=1)
        self.cdn = PoliteSession(user_agent=self.bot_ua, min_delay=0.3, respect_robots=False,
                                 timeout=25, retries=2)
        self.web = PoliteSession(user_agent=self.bot_ua, min_delay=1.0, respect_robots=True,
                                 timeout=25, retries=2)
        self.blocked: dict[str, str] = {}      # family → reason ("embed", "api", "html")
        self.requests = 0
        # post embeds asked this run, and the number of the last one that was usable (0: none) — overall and per
        # (account, "post" | "reel") of the post asked for: removal_sweep's proof that a "not there" answer was not
        # a login wall, a block that began during the run, or embeds that do not work for that account or that kind
        # of post (embedding turned off, a Reel's embed page another shape)
        self.embed_calls = 0
        self.last_ok_call = 0
        self.last_ok: dict[tuple[str | None, str], int] = {}

    def time_left(self) -> float:
        return self.deadline - time.monotonic()

    def ig_get(self, url: str, family: str, headers: dict | None = None) -> requests.Response:
        """GET an instagram.com URL or raise StrategyError. `family` groups endpoints that
        share a rate limit; after a 429 the whole family is skipped for the rest of the run."""
        if family in self.blocked:
            raise StrategyError(f"skipped ({family} {self.blocked[family]} earlier this run)")
        if self.time_left() < 15:
            raise StrategyError("run time budget used up")
        time.sleep(random.uniform(0.0, 1.5))          # jitter on top of the 2.5 s minimum gap
        h = {"User-Agent": self.bot_ua, **IFRAME_HEADERS}
        h.update(headers or {})
        self.requests += 1
        r = self.ig.get(url, headers=h)
        if r is None:
            raise StrategyError("network error")
        if r.status_code == 429:
            self.blocked[family] = "HTTP 429 (rate-limited)"
            raise StrategyError("HTTP 429 (rate-limited)", 429)
        if r.status_code in (401, 403):
            raise StrategyError(f"HTTP {r.status_code} (login required / blocked)", r.status_code)
        if r.status_code != 200:
            raise StrategyError(f"HTTP {r.status_code}", r.status_code)
        if "/accounts/login" in (r.url or ""):
            raise StrategyError("redirected to login")
        return r

    # ------------------------------------------------------------------ 1. Graph API
    def graph_api(self, acct: dict, profile: dict) -> list[dict]:
        token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
        bid = os.environ.get("IG_BUSINESS_ID", "").strip()
        if not token or not bid:
            raise Skip("not configured (optional GitHub secrets IG_ACCESS_TOKEN + IG_BUSINESS_ID)")
        ver = (os.environ.get("IG_GRAPH_VERSION") or self.cfg.get("graph_version") or "v21.0").strip()
        user = acct["username"]
        fields = (f"business_discovery.username({user}){{username,name,followers_count,media_count,"
                  f"profile_picture_url,media.limit(30){{id,caption,media_type,media_url,thumbnail_url,"
                  f"permalink,timestamp,children{{media_url,media_type}}}}}}")
        self.requests += 1
        try:
            r = requests.get(f"https://graph.facebook.com/{ver}/{bid}",
                             params={"fields": fields, "access_token": token},
                             headers={"User-Agent": self.bot_ua}, timeout=30)
        except requests.RequestException as e:   # message may contain the URL → scrub token
            raise StrategyError(_scrub(f"network error: {type(e).__name__}", token))
        try:
            data = r.json()
        except ValueError:
            raise StrategyError(f"HTTP {r.status_code} (not JSON)")
        if "error" in data:
            err = data.get("error") or {}
            code = err.get("code")
            hint = {190: "IG_ACCESS_TOKEN expired or invalid — create a new token (see scripts/sync/instagram.py)",
                    10: "token lacks permission (instagram_basic, pages_read_engagement)",
                    200: "token lacks permission (instagram_basic, pages_read_engagement)",
                    100: "bad IG_BUSINESS_ID or the account is not a professional account",
                    4: "API rate limit", 17: "API rate limit", 32: "API rate limit", 613: "API rate limit",
                    110: "user not visible"}.get(code, "")
            msg = _scrub(str(err.get("message") or "")[:160], token)
            raise StrategyError(f"Graph API error {code}: {hint or msg}")
        bd = data.get("business_discovery") or {}
        profile.update({k: v for k, v in {
            "full_name": bd.get("name"), "followers": bd.get("followers_count"),
            "posts": bd.get("media_count"), "avatar_url": bd.get("profile_picture_url"),
        }.items() if v not in (None, "")})
        media = ((bd.get("media") or {}).get("data")) or []
        posts = [p for p in (post_from_graph_api(m, acct["key"], user) for m in media) if p]
        if not posts:
            raise StrategyError("no media returned")
        return posts

    # ------------------------------------------------------------------ 2. profile embed
    def profile_embed(self, acct: dict, profile: dict) -> list[dict]:
        user = acct["username"]
        r = self.ig_get(f"https://www.instagram.com/{user}/embed/", "embed",
                        {"Referer": _referer()})
        ctx = parse_context_json(r.text)
        if not ctx:
            raise StrategyError("no data in embed page (login wall?)")
        if str(ctx.get("username") or "").lower() != user.lower():
            raise StrategyError(f"embed returned another profile ({ctx.get('username')!r})")
        _profile_from(profile, ctx.get("full_name"), ctx.get("followers_count"), ctx.get("posts_count"),
                      ctx.get("profile_pic_url"), ctx.get("owner_id"))
        posts = []
        for g in ctx.get("graphql_media") or []:
            node = (g or {}).get("shortcode_media") or g
            p = post_from_graphql(node, acct["key"], "profile_embed", user)
            if p:
                posts.append(p)
        if not posts:
            raise StrategyError("embed page lists no posts")
        return posts

    # ------------------------------------------------------------------ 3. web_profile_info
    def web_profile_info(self, acct: dict, profile: dict) -> list[dict]:
        user = acct["username"]
        notes = []
        # This endpoint only answers requests that look like instagram.com's own web app
        # (mobile Safari for i.instagram.com, desktop Chrome for www), so these headers mimic it.
        for host, ua, site in (("i.instagram.com", MOBILE_UA, "same-site"),
                               ("www.instagram.com", DESKTOP_UA, "same-origin")):
            headers = {"User-Agent": ua, "x-ig-app-id": IG_APP_ID, "Accept": "*/*",
                       "Referer": f"https://www.instagram.com/{user}/", "X-Requested-With": "XMLHttpRequest",
                       "Sec-Fetch-Dest": "empty", "Sec-Fetch-Mode": "cors", "Sec-Fetch-Site": site}
            try:
                r = self.ig_get(f"https://{host}/api/v1/users/web_profile_info/?username={user}",
                                "api:" + host, headers)
                data = r.json()
            except StrategyError as e:
                notes.append(f"{host}: {e}")
                continue
            except ValueError:
                notes.append(f"{host}: not JSON (login wall?)")
                continue
            u = ((data or {}).get("data") or {}).get("user") or {}
            if not u:
                notes.append(f"{host}: no user in response")
                continue
            _profile_from(profile, u.get("full_name"), (u.get("edge_followed_by") or {}).get("count"),
                          (u.get("edge_owner_to_timeline_media") or {}).get("count"),
                          u.get("profile_pic_url_hd") or u.get("profile_pic_url"), u.get("id"))
            edges = ((u.get("edge_owner_to_timeline_media") or {}).get("edges")) or []
            posts = [p for p in (post_from_graphql((e or {}).get("node") or {}, acct["key"],
                                                   "web_profile_info", user) for e in edges) if p]
            if posts:
                return posts
            notes.append(f"{host}: no posts (private or empty?)")
        raise StrategyError("; ".join(notes) or "no response")

    # ------------------------------------------------------------------ 4. profile HTML
    def profile_html(self, acct: dict, profile: dict) -> list[dict]:
        """The public profile page. Served to our (non-browser) bot User-Agent it embeds the
        newest ~12 posts (incl. pinned ones) as JSON — verified Sept 2026. Served to a browser
        it is an empty login-wall shell."""
        user = acct["username"]
        r = self.ig_get(f"https://www.instagram.com/{user}/", "html",
                        {"Accept": "text/html,application/xhtml+xml", "Sec-Fetch-Dest": "document",
                         "Sec-Fetch-Site": "none"})
        posts = parse_profile_html(r.text, acct["key"], user)
        if not posts:
            raise StrategyError("no posts in page (login wall)")
        return posts[:30]

    # ------------------------------------------------------------------ 5. RSSHub
    def rsshub(self, acct: dict, profile: dict) -> list[dict]:
        import feedparser

        instances = [str(i).strip() for i in (self.cfg.get("rsshub_instances") or []) if str(i).strip()]
        if not instances:
            raise Skip("no rsshub_instances configured")
        user = acct["username"]
        notes = []
        for inst in instances:
            url = inst.replace("{username}", user) if "{username}" in inst \
                else inst.rstrip("/") + f"/instagram/user/{user}"
            if self.time_left() < 15:
                notes.append("time budget used up")
                break
            self.requests += 1
            r = self.web.get(url)
            if r is None or r.status_code != 200:
                notes.append(f"{urlparse(url).netloc}: {'error' if r is None else 'HTTP %s' % r.status_code}")
                continue
            feed = feedparser.parse(r.content)
            posts = []
            for e in feed.entries or []:
                sc, is_reel = parse_post_url(e.get("link") or e.get("id") or "")
                if not sc:
                    continue
                desc = e.get("summary") or e.get("description") or ""
                img = re.search(r'<img[^>]+src="([^"]+)"', desc)
                media = (e.get("media_content") or [{}])[0].get("url") if e.get("media_content") else None
                enc = next((x.get("href") for x in e.get("enclosures") or []
                            if str(x.get("type", "")).startswith("image")), None)
                published = e.get("published_parsed") or e.get("updated_parsed")
                posts.append(new_post(
                    sc, acct["key"], "rsshub", username=user,
                    caption=strip_html(desc) or clean_text(e.get("title")) or None,
                    date=(to_iso(datetime(*published[:6], tzinfo=timezone.utc)) if published else None)
                    or date_from_shortcode(sc),
                    image_url=(img.group(1).replace("&amp;", "&") if img else None) or media or enc,
                    is_reel=is_reel))
            if posts:
                return posts
            notes.append(f"{urlparse(url).netloc}: feed has no posts")
        raise StrategyError("; ".join(notes))

    # ------------------------------------------------------------------ 6. hover card
    def embed_hovercard(self, acct: dict, profile: dict, seed: str | None = None) -> list[dict]:
        if not seed:
            raise Skip("no known post to start from")
        data = self.post_embed(seed)
        if not data:
            raise StrategyError("seed post embed unusable")
        if data.get("username") and data["username"].lower() != acct["username"].lower():
            raise StrategyError("seed post belongs to another account")
        posts = [new_post(sc, acct["key"], "embed_hovercard", username=acct["username"],
                          date=date_from_shortcode(sc), verify=True)
                 for sc in data.get("hover") or [] if date_from_shortcode(sc)]
        if not posts:
            raise StrategyError("hover card lists no posts")
        return posts

    # ------------------------------------------------------------------ post embed (enrichment)
    def post_embed(self, sc: str, kind: tuple[str | None, str] | None = None) -> dict | None:
        """Returns parsed embed fields, None if the post has no usable embed, raises
        StrategyError on network trouble / rate limit. Counts the request (embed_calls / last_ok_call, and
        last_ok[kind] — `kind` = embed_kind() of the post asked for)."""
        self.embed_calls += 1
        r = self.ig_get(embed_url(sc), "embed", {"Referer": _referer()})
        data = parse_post_embed(r.text)
        if data:
            self.last_ok_call = self.embed_calls
            if kind is not None:
                self.last_ok[kind] = self.embed_calls
        return data


def embed_kind(rec: dict) -> tuple[str | None, str]:
    """(account, "reel" | "post") of a record or a saved item: whose embed, and which kind of embed page, a
    "not there" answer about it must be checked against (removal_sweep)."""
    ex = rec.get("extra") if isinstance(rec.get("extra"), dict) else {}
    account = rec.get("account") or ex.get("account") or rec.get("category")
    return account, "reel" if (rec.get("is_reel") or ex.get("is_reel")) else "post"


def _scrub(msg: str, secret: str) -> str:
    return msg.replace(secret, "***") if secret else msg


def _referer() -> str:
    url = (load_config().get("site", {}) or {}).get("url") or "https://github.com/"
    return url.rstrip("/") + "/"


def _profile_from(profile: dict, full_name, followers, posts, avatar_url, owner_id) -> None:
    for k, v in (("full_name", full_name), ("followers", followers), ("posts", posts),
                 ("avatar_url", avatar_url), ("owner_id", owner_id)):
        if v not in (None, ""):
            profile[k] = str(v) if k == "owner_id" else v


# --------------------------------------------------------------------------- thumbnails
def thumb_rel(sc: str) -> str:
    return f"{THUMB_URL}{sc}.webp"


def thumb_file(rel: str | None) -> Path | None:
    """'/assets/cache/ig/X.webp' → absolute path (only for files inside our cache folder)."""
    if not rel or not str(rel).startswith(THUMB_URL):
        return None
    name = str(rel)[len(THUMB_URL):]
    if "/" in name or "\\" in name or not name.endswith(".webp"):
        return None
    return THUMB_DIR / name


def thumb_exists(rel: str | None) -> bool:
    p = thumb_file(rel)
    return bool(p and p.exists() and p.stat().st_size > 0)


# ---- small list copies ("<name>.sm.webp") — shared with articles.py, shop.py and podcasts.py, which import them
# The thumbnails are ≤ 480 px wide, but most places show them much smaller: What's New's list boxes are 48–128 px
# wide (eleventy/filters/community.js listThumb), the home page's shop and podcast pictures 50–56 px. So next to every
# list thumbnail "<name>.webp" the sync keeps "<name>.sm.webp", made from the same picture: 256 px wide (the widest
# box, 128 px, on a 2x screen) and at most 384 px tall. Not "256 px on the long side": the boxes crop (object-fit:
# cover), and a portrait picture — a magazine cover as an editor's letter's card, a 4:5 Instagram post — in a
# 128 px wide box needs its 256 px of width, which a 179 × 256 copy would only reach by being blown up. Measured on
# the November 2026 cache, the copies average 6–9 KB against 13–22 KB for the 480 px files (Instagram: 239 files,
# 1.8 MB instead of 4.7 MB). A picture already that small gets no copy: listThumb then keeps the original.
# The copy is an extra: making it never fails the thumbnail, a broken file is skipped (and tried again next run), and
# a folder sweep that deletes a thumbnail deletes its copy too — but never the copy of one it keeps.
def small_copy_path(p: Path) -> Path:
    """'…/X.webp' → '…/X.sm.webp' (the small list copy that belongs to the thumbnail X.webp)."""
    stem = p.name[: -len(".webp")] if p.name.endswith(".webp") else p.name
    return p.with_name(f"{stem}.sm.webp")


def is_small_copy(name: str) -> bool:
    return str(name).endswith(".sm.webp")


def save_small_copy(im, dest: Path, quality: int) -> bool:
    """Write the small list copy of `dest` from `im`, the picture just saved as `dest` (still in memory, no second
    decode). → True when a copy was written. Never raises."""
    small = small_copy_path(dest)
    tmp = small.with_name(small.name + ".part")
    try:
        from PIL import Image

        if im.width <= SMALL_MAX_W and im.height <= SMALL_MAX_H:
            small.unlink(missing_ok=True)       # (a copy of an earlier, bigger picture of the same name)
            return False
        sm = im.copy() if im.mode in ("RGB", "RGBA") else im.convert("RGBA" if "A" in im.getbands() else "RGB")
        sm.thumbnail((SMALL_MAX_W, SMALL_MAX_H), Image.Resampling.LANCZOS)
        sm.save(tmp, "WEBP", quality=quality, method=6)
        os.replace(tmp, small)
        return True
    except Exception as e:   # no Pillow, a full disk, an odd picture…: the page keeps the 480 px file
        log.debug("no small copy of %s: %s", dest.name, e)
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def ensure_small_copy(dest: Path, quality: int) -> bool:
    """Backfill: make the small list copy of the thumbnail `dest` from the file itself when it has none (no
    network — thumbnails made before the copies existed, or whose copy failed). → True when one was made."""
    small = small_copy_path(dest)
    try:
        if (small.is_file() and small.stat().st_size > 0) or not dest.is_file() or is_small_copy(dest.name):
            return False
        from PIL import Image

        with Image.open(dest) as im:
            im.load()
            return save_small_copy(im, dest, quality)
    except Exception as e:   # a broken or unreadable thumbnail: no copy, the sync goes on
        log.debug("no small copy of %s: %s", dest.name, e)
        return False


def download_image(fx: Fetcher, url: str, dest: Path, max_w: int, max_h: int,
                   quality: int = THUMB_QUALITY, small: bool = False) -> bool:
    """Download an (expiring) CDN image right away and store a small WebP copy (`small`: and its small list copy,
    save_small_copy — the post thumbnails, not the avatars)."""
    from PIL import Image, ImageOps

    if fx.dry_run or not url or not url.startswith(("http://", "https://")):
        return False
    if fx.time_left() < 10:
        return False
    r = fx.cdn.get(url, headers={"Accept": "image/avif,image/webp,image/*,*/*;q=0.8",
                                 "Referer": "https://www.instagram.com/"}, stream=True)
    if r is None or r.status_code != 200:
        log.info("image download failed (%s) for %s", "error" if r is None else r.status_code, dest.name)
        close_quietly(r)
        return False
    ctype = r.headers.get("Content-Type", "")
    if not ctype.startswith("image/"):
        log.info("not an image (%s) for %s", ctype, dest.name)
        close_quietly(r)
        return False
    data = body_capped(r, IMAGE_MAX_BYTES)          # read no further than IMAGE_MAX_BYTES
    if data is None:
        log.info("too big (over %d bytes) for %s", IMAGE_MAX_BYTES, dest.name)
        return False
    try:
        with Image.open(io.BytesIO(data)) as im:
            im = ImageOps.exif_transpose(im)
            im = im.convert("RGB")
            im.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_name(dest.name + ".part")
            im.save(tmp, "WEBP", quality=quality, method=6)
        os.replace(tmp, dest)
    except Exception as e:   # corrupt image, unsupported format…
        log.warning("could not convert image for %s: %s", dest.name, e)
        return False
    if small:
        save_small_copy(im, dest, quality)      # from the same picture in memory; never fails the thumbnail
    return True


def ensure_thumb(fx: Fetcher, sc: str, image_url: str | None, stats: dict) -> str | None:
    """Local thumbnail path if we have (or can now make) one. (A thumbnail kept from an earlier run gets its small
    list copy in small_thumbs, after the sweep — no request.)"""
    rel = thumb_rel(sc)
    if thumb_exists(rel):
        return rel
    if image_url and download_image(fx, image_url, THUMB_DIR / f"{sc}.webp", THUMB_MAX_W, THUMB_MAX_H, small=True):
        stats["thumbs_downloaded"] = stats.get("thumbs_downloaded", 0) + 1
        return rel
    return None


def ensure_avatar(fx: Fetcher, key: str, profile: dict) -> None:
    """Small profile picture for the follow cards (refreshed weekly).

    Freshness comes from the download time saved in the envelope (profile["_avatar_checked"]), not
    from the file's modification time: a fresh git checkout (every CI run) resets file times."""
    rel = f"{THUMB_URL}{AVATAR_PREFIX}{key}.webp"
    dest = THUMB_DIR / f"{AVATAR_PREFIX}{key}.webp"
    checked = parse_iso(profile.get("_avatar_checked"))
    fresh = (dest.exists() and checked is not None
             and (datetime.now(timezone.utc) - checked).total_seconds() < AVATAR_REFRESH_DAYS * 86400)
    if not fresh and profile.get("avatar_url"):
        if download_image(fx, profile["avatar_url"], dest, AVATAR_MAX, AVATAR_MAX, quality=80):
            profile["_avatar_checked"] = now_iso()
    if dest.exists():
        profile["avatar"] = rel


# --------------------------------------------------------------------------- manual list
def _file_name(path: Path) -> str:
    """content/instagram.yml as the repository names it (just its name when it is elsewhere, e.g. a test's)."""
    try:
        return path.resolve().relative_to(CONTENT_DIR.parent.resolve()).as_posix()
    except ValueError:
        return path.name


def load_manual(accounts: list[dict], path: Path = MANUAL_FILE) -> tuple[list[dict] | None, list[str]]:
    """content/instagram.yml → records (+ list of problems to report, never fatal). Records = None when the
    file itself cannot be read (a YAML mistake): the caller then keeps the hand-listed posts it already has —
    an empty list would drop them all and delete their pictures. The problem names the file and the line."""
    problems: list[str] = []
    if not path.exists():
        return [], problems
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as e:  # noqa: BLE001 — a YAML mistake, or the file cannot be read as text
        mark = getattr(e, "problem_mark", None) or getattr(e, "context_mark", None)
        where = f" line {mark.line + 1}" if mark is not None and getattr(mark, "line", None) is not None else ""
        what = clean_text(getattr(e, "problem", None) or (str(e).splitlines() or [type(e).__name__])[0])
        return None, [f"{_file_name(path)}{where}: YAML error — {what[:120]}"]
    entries = data.get("posts") if isinstance(data, dict) else data
    keys = {a["key"] for a in accounts}
    by_user = {a["username"].lower(): a["key"] for a in accounts}
    out: list[dict] = []
    for n, e in enumerate(entries or [], 1):
        if isinstance(e, str):
            e = {"url": e}
        if not isinstance(e, dict):
            problems.append(f"{path.name} entry {n}: not understood")
            continue
        url = str(e.get("url") or e.get("link") or "").strip()
        sc, is_reel = parse_post_url(url)
        sc = sc or (str(e.get("shortcode") or "").strip() or None)
        if not sc or not SHORTCODE_RE.match(sc):
            problems.append(f"{path.name} entry {n}: no Instagram post link found in {url[:60]!r}")
            continue
        acct = str(e.get("account") or "").strip().lower().lstrip("@") or None
        acct = by_user.get(acct or "", acct)
        if acct and acct not in keys:
            problems.append(f"{path.name} entry {n}: unknown account {acct!r} (use gv or lv)")
            acct = None
        cap = e.get("caption")
        out.append(new_post(sc, acct, "manual", caption=(str(cap).strip() if cap else None),
                            date=ts_to_iso(e.get("date")) or date_from_shortcode(sc),
                            is_reel=is_reel, manual=True))
    return out, problems


# --------------------------------------------------------------------------- items
def build_item(rec: dict, accounts_by_key: dict, prev: dict | None) -> dict:
    """Record (+ previously saved item) → schema Item."""
    key = rec.get("account") or ((prev or {}).get("extra") or {}).get("account") or "gv"
    acct = accounts_by_key.get(key) or {}
    prior = "es" if key == "lv" else "en"
    name = acct.get("name") or "Instagram"
    fallback = f"{name} en Instagram" if prior == "es" else f"{name} on Instagram"

    caption = rec.get("caption")               # None = this record doesn't know the caption
    pe = (prev or {}).get("extra") or {}
    cap_clean = clean_caption(caption)
    sc = rec["shortcode"]
    is_reel = bool(rec.get("is_reel") or pe.get("is_reel"))
    thumb = rec.get("thumb") or (pe.get("thumb") if thumb_exists(pe.get("thumb")) else None)
    username = rec.get("username") or pe.get("username") or acct.get("username")
    permalink = post_url(sc, is_reel)

    if caption is None and prev and pe.get("caption_known"):
        # keep what an earlier run learned instead of falling back to a generic title — the language judged again
        # on those words (shown_lang), so an item an older run judged on its whole caption is put right
        title, summary, tags = prev.get("title"), prev.get("summary"), prev.get("tags")
        lang = shown_lang(title, summary, prev.get("lang") or prior) if clean_text(summary) else prev.get("lang")
    else:
        title = title_from_caption(cap_clean, fallback)
        summary = summary_from_caption(cap_clean)
        lang = shown_lang(title, summary, prior) if cap_clean else prior
        tags = hashtags(caption)

    item = make_item(
        id=f"ig:{sc}", source=SOURCE, kind="post", url=permalink,
        title=title or fallback, summary=summary or "", lang=lang or prior,
        date=rec.get("date") or (prev or {}).get("date") or date_from_shortcode(sc),
        image=thumb, tags=tags or [], category=key,
        extra={
            "shortcode": sc, "account": key, "username": username,
            "media_type": rec.get("media_type") or pe.get("media_type"),
            "thumb": thumb, "embed_url": embed_url(sc), "permalink": permalink,
            "is_reel": is_reel, "manual": bool(rec.get("manual")),
            "strategy": rec.get("strategy") or pe.get("strategy"),
            "caption_known": caption is not None or bool(pe.get("caption_known")),
            "embed_checked": rec.get("embed_checked") or pe.get("embed_checked"),
        },
    )
    return item


def fix_missing_thumbs(items: list[dict]) -> None:
    """merge_items() restores an old image path when the new record has none — drop paths
    whose file no longer exists so the site never shows a broken image."""
    for it in items:
        ex = it.setdefault("extra", {})
        if it.get("image") and not thumb_exists(it["image"]):
            it["image"] = None
        if ex.get("thumb") and not thumb_exists(ex["thumb"]):
            ex["thumb"] = None
        if not it.get("image") and ex.get("thumb"):
            it["image"] = ex["thumb"]


# --------------------------------------------------------------------------- enrichment
def _days_since(iso: str | None) -> float:
    dt = parse_iso(iso) if iso else None
    if not dt:
        return 1e9
    return (datetime.now(timezone.utc) - dt).total_seconds() / 86400


def needs_enrichment(rec: dict, prev: dict | None) -> bool:
    if rec.get("verify"):
        return True
    pe = (prev or {}).get("extra") or {}
    missing = (
        (rec.get("caption") is None and not pe.get("caption_known"))
        or (not rec.get("image_url") and not thumb_exists(thumb_rel(rec["shortcode"])))
        or not (rec.get("media_type") or pe.get("media_type"))
    )
    if not missing:
        return False
    return _days_since(rec.get("embed_checked") or pe.get("embed_checked")) >= ENRICH_RETRY_DAYS


def enrich(fx: Fetcher, records: dict[str, dict], prev_by_sc: dict[str, dict], cap: int,
           accounts: list[dict], stats: dict) -> None:
    """Fill caption / image URL / type from each post's public embed page (in place).
    Records flagged verify=True are removed unless their embed confirms them."""
    key_by_user = {a["username"].lower(): a["key"] for a in accounts}
    todo = [r for r in records.values() if needs_enrichment(r, prev_by_sc.get(r["shortcode"]))]
    todo.sort(key=lambda r: (not r.get("verify"), not r.get("manual"), _neg_date(r.get("date"))))
    done = 0
    for rec in todo:
        sc = rec["shortcode"]
        if done >= cap:
            break
        try:
            data = fx.post_embed(sc, embed_kind(rec))
        except StrategyError as e:
            stats["enrich_failed"] = stats.get("enrich_failed", 0) + 1
            log.info("embed %s: %s", sc, e)
            if e.status in (404, 410):
                rec["embed_unusable"] = fx.embed_calls     # a "not there" answer for removal_sweep (its number)
            if "embed" in fx.blocked or fx.time_left() < 15:
                stats.setdefault("warnings", []).append(f"post embeds: {e}")
                break
            continue
        done += 1
        rec["embed_checked"] = now_iso()
        rec["checked_now"] = True
        if not data:
            stats["enrich_failed"] = stats.get("enrich_failed", 0) + 1
            log.info("embed %s: no usable embed (deleted, private or login wall)", sc)
            rec["embed_unusable"] = fx.embed_calls     # a "not there" answer for removal_sweep (its number)
            if rec.get("verify"):
                records.pop(sc, None)
            continue
        user = (data.get("username") or "").lower()
        if rec.get("verify") and user and user not in key_by_user and not rec.get("manual"):
            log.info("embed %s: belongs to @%s, not one of our accounts — skipped", sc, user)
            records.pop(sc, None)
            continue
        if not rec.get("account") and user in key_by_user:
            rec["account"] = key_by_user[user]
        if rec.get("caption") is None or (rec.get("manual") and not rec.get("caption")):
            rec["caption"] = data.get("caption", "")
        for k in ("username", "media_type", "image_url", "media_id"):
            if not rec.get(k) and data.get(k):
                rec[k] = data[k]
        if not rec.get("date"):
            rec["date"] = date_from_media_id(data.get("media_id")) or date_from_shortcode(sc)
        rec["verify"] = False
        stats["enriched"] = stats.get("enriched", 0) + 1
    # anything still unverified (cap / time budget reached) waits for the next run
    for sc in [s for s, r in records.items() if r.get("verify")]:
        records.pop(sc, None)


def _neg_date(d: str | None) -> float:
    dt = parse_iso(d) if d else None
    return -(dt.timestamp()) if dt else 0.0


# --------------------------------------------------------------------------- removed posts
def _listing_floor(dates: list[str | None]) -> str | None:
    """The oldest post date of an account's listing today, its pinned posts left out (listed posts older
    than the newest one by more than LISTING_SPAN_DAYS). A known post newer than this that is not in the
    listing has vanished from the profile — deleted, archived or made private."""
    ds = sorted((d, parse_iso(d)) for d in dates if d and parse_iso(d))
    if not ds:
        return None
    newest = ds[-1][1]
    return next(d for d, dt in ds if (newest - dt).total_seconds() <= LISTING_SPAN_DAYS * 86400)


def removal_sweep(fx: Fetcher, prev_items: list[dict], records: dict[str, dict], listed: dict[str, dict[str, str]],
                  state: dict[str, dict], cap: int, stats: dict) -> set[str]:
    """Re-check up to `cap` complete automatic posts that are not in today's listing (module docstring:
    REMOVED POSTS); `listed` = {account: {shortcode: date}} of today's listings. enrich()'s answers about
    known posts count too. Updates `state` ({shortcode: {checked, missing}}) in place and returns the
    shortcodes found "not there" a second time, at least GONE_CONFIRM_HOURS after the first — to remove."""
    now = datetime.now(timezone.utc)
    stamp = now_iso()
    floors = {k: _listing_floor(list(v.values())) for k, v in listed.items()}
    listed_scs = {sc for v in listed.values() for sc in v}
    for sc in listed_scs:                    # back in the listing: whatever an embed said before is over
        if (state.get(sc) or {}).get("missing"):
            state[sc] = {"checked": stamp}

    def sc_of(it: dict) -> str:
        return (it.get("extra") or {}).get("shortcode") or it["id"][3:]

    cands = [it for it in prev_items
             if not (it.get("extra") or {}).get("manual") and sc_of(it) not in listed_scs and sc_of(it) not in records
             and (it.get("extra") or {}).get("caption_known") and (it.get("extra") or {}).get("media_type")]

    def order(it: dict) -> tuple:
        st = state.get(sc_of(it)) or {}
        if st.get("missing"):
            return 0, st["missing"]                              # found missing once: confirm it first
        floor = floors.get(it.get("category") or (it.get("extra") or {}).get("account"))
        if floor and str(it.get("date") or "") > floor and not st.get("checked"):
            return 1, ""                                         # vanished while older posts are still listed
        return 2, st.get("checked") or str(it.get("date") or "")  # then: checked longest ago (never: its date)

    # {shortcode: 0 = the post is there, else the number of the post-embed request (Fetcher.embed_calls) that
    # found it not there}. enrich() asked the embeds of some known (incomplete) posts already: their answers count.
    answers: dict[str, int] = {sc: int(rec.get("embed_unusable") or 0) for sc, rec in records.items()
                               if rec.get("stub") and (rec.get("checked_now") or rec.get("embed_unusable"))}
    # each answer's (account, "post" | "reel"): a "not there" answer is proved only by a later embed of the same pair
    kinds: dict[str, tuple[str | None, str]] = {sc: embed_kind(records[sc]) for sc in answers}
    stopped = None
    timed_out = False
    checked = 0
    todo = sorted(cands, key=order)[:max(0, cap)]               # never more than the run's number
    for n, it in enumerate(todo):
        if fx.time_left() < SWEEP_RESERVE_SECONDS:              # a slow Instagram never makes the run late
            stopped = (f"the run's time budget is nearly used up ({n} of {len(todo)} looked up) — the rest "
                       "comes first next run")                  # (the thumbnails and the save still need time)
            timed_out = True
            break
        sc = sc_of(it)
        kinds[sc] = embed_kind(it)
        try:
            data = fx.post_embed(sc, kinds[sc])
        except StrategyError as e:
            if e.status not in (404, 410):
                stopped = str(e)                                 # rate limit, login, block, no answer, time
                break
            data = None
        checked += 1
        answers[sc] = 0 if data else fx.embed_calls
    # A "not there" answer counts only when a post embed of the SAME account and the same kind (a post or a Reel)
    # worked AFTER it: a login wall, or a block that began during the run, makes every embed unusable — and so
    # would an account that turned embedding off, or a kind of post whose embed page Instagram serves in another
    # shape, while the other account's posts work. Nothing proved that yet: ask the newest listed post of that
    # account and kind — or, with none of that kind listed (the listings never say which posts are Reels), the
    # account's newest listed post of any kind: every post's embed has the same address, and a deleted Reel must
    # still leave the site (anonymity). With nothing of that account listed today, nothing is decided.
    unproved = {kinds[sc] for sc, miss in answers.items() if miss and miss > fx.last_ok.get(kinds[sc], 0)}
    # (Out of time before the end of the list: the controls may still prove what was asked — a few at most, and
    # ig_get refuses any request with less than 15 s left.)
    for kind in sorted(unproved, key=lambda k: (str(k[0]), k[1])):
        if stopped is not None and not timed_out:
            break
        account, reel = kind
        mine = [(d or "", sc) for sc, d in (listed.get(account) or {}).items()]
        control = max((x for x in mine if embed_kind(records.get(x[1]) or {"account": account})[1] == reel),
                      default=None) or max(mine, default=None)
        if control:
            try:
                fx.post_embed(control[1], kind)
            except StrategyError as e:
                stopped, timed_out = str(e), False
    gone: set[str] = set()
    undecided = 0
    for sc, miss in answers.items():
        st = state.get(sc) or {}
        if not miss:
            state[sc] = {"checked": stamp}
        elif miss > fx.last_ok.get(kinds[sc], 0):
            undecided += 1                                       # a login wall looks the same: decide nothing
        elif (first := parse_iso(st.get("missing"))) and (now - first).total_seconds() >= GONE_CONFIRM_HOURS * 3600:
            gone.add(sc)
            state.pop(sc, None)
        else:
            state[sc] = {"checked": stamp, "missing": st.get("missing") or stamp}
    stats["removal"] = {"checked": checked, "missing": sorted(s for s, v in state.items() if v.get("missing")),
                        "removed": sorted(gone)}
    if stopped and "earlier this run" not in stopped:           # (enrich() already named a rate limit)
        stats.setdefault("warnings", []).append(f"removal re-check stopped: {stopped}")
    if undecided:
        stats.setdefault("warnings", []).append(
            f"removal re-check: {undecided} post(s) showed no usable embed, but no embed of a post of the same "
            "account worked after that (a login wall, a block, or embeds that do not work for that account?) — "
            "nothing was decided")
    if gone:
        log.info("removed %d post(s) Instagram no longer shows: %s", len(gone), ", ".join(sorted(gone)))
    return gone


# --------------------------------------------------------------------------- pruning
def retire_removed_accounts(items: list[dict], accounts: list[dict]) -> tuple[list[dict], list[dict]]:
    """The posts of accounts no longer in sources.instagram.accounts (N2-13) → (kept, removed). A post whose account
    key is gone but whose username is still configured under another key moves to that key (category and
    extra.account); any other one is removed, its thumbnail with it (cleanup_thumbs). Hand-listed posts
    (content/instagram.yml) are that file's to keep or drop. Nothing happens without an account configured."""
    if not accounts:
        return items, []
    keys = {str(a["key"]) for a in accounts}
    by_user = {str(a["username"]).lower(): str(a["key"]) for a in accounts}
    kept, removed = [], []
    for it in items:
        ex = it.get("extra") or {}
        key = str(it.get("category") or ex.get("account") or "")
        if key in keys or ex.get("manual"):
            kept.append(it)
        elif str(ex.get("username") or "").lower() in by_user:
            new = by_user[str(ex["username"]).lower()]
            kept.append({**it, "category": new, "extra": {**ex, "account": new}})
        else:
            removed.append(it)
    return kept, removed


def prune(items: list[dict], keep: int) -> tuple[list[dict], list[dict]]:
    """Keep the newest `keep` automatic posts per account (+ every manual post)."""
    groups: dict[str, list[dict]] = {}
    for it in items:
        groups.setdefault(it.get("category") or "?", []).append(it)
    kept, removed = [], []
    for lst in groups.values():
        auto = sorted((i for i in lst if not (i.get("extra") or {}).get("manual")),
                      key=lambda i: str(i.get("date") or i.get("first_seen") or ""), reverse=True)
        kept += auto[:keep] + [i for i in lst if (i.get("extra") or {}).get("manual")]
        removed += auto[keep:]
    return kept, removed


def cleanup_thumbs(kept: list[dict], removed: list[dict], dry_run: bool) -> int:
    """Delete thumbnails of pruned posts, plus orphans no kept post uses (never avatars). → how many thumbnails.

    Orphans are found by comparing with the kept posts only — not by file age, because a fresh git
    checkout (every CI run) gives every file the same new modification time. A thumbnail's small list copy
    ("<name>.sm.webp", save_small_copy) stays while its thumbnail stays and goes with it (it is not counted)."""
    if dry_run or not THUMB_DIR.exists():
        return 0
    used: set[str] = set()
    for i in kept:
        ex = i.get("extra") or {}
        for ref in (ex.get("thumb"), i.get("image")):
            p = thumb_file(ref)
            if p:
                used.add(p.name)
        if ex.get("shortcode"):
            used.add(f"{ex['shortcode']}.webp")     # the post's own thumbnail, even if unlinked today
    used |= {small_copy_path(THUMB_DIR / name).name for name in used}
    n = 0
    for it in removed:
        p = thumb_file((it.get("extra") or {}).get("thumb") or it.get("image"))
        if p and p.name not in used:
            small_copy_path(p).unlink(missing_ok=True)
            if p.exists():
                p.unlink()
                n += 1
    if kept:   # safety: never sweep the folder when we somehow have no items at all
        for p in THUMB_DIR.glob("*.webp"):
            if p.name.startswith(AVATAR_PREFIX) or p.name in used:
                continue
            p.unlink()
            n += 0 if is_small_copy(p.name) else 1
    for p in THUMB_DIR.glob("*.part"):
        p.unlink(missing_ok=True)
    return n


def small_thumbs(kept: list[dict], dry_run: bool) -> int:
    """The small list copy of every kept post's thumbnail that has none yet, made from the local file (no request):
    the posts kept from earlier runs never pass through download_image again. → how many were made."""
    if dry_run or not THUMB_DIR.exists():
        return 0
    seen: set[Path] = set()
    for i in kept:
        for ref in ((i.get("extra") or {}).get("thumb"), i.get("image")):
            p = thumb_file(ref)
            if p and not p.name.startswith(AVATAR_PREFIX):
                seen.add(p)
    return sum(1 for p in sorted(seen) if ensure_small_copy(p, THUMB_QUALITY))


# --------------------------------------------------------------------------- per-account fetch
def fetch_account(fx: Fetcher, acct: dict, profile: dict, order: list[str], anonymous: bool,
                  prev_items: list[dict], records: dict[str, dict]) -> tuple[list[dict], list[str]]:
    """Try the strategies in order; the first that returns posts wins.
    Returns (posts, human-readable log of every attempt for /status/)."""
    key, user = acct["key"], acct["username"]
    attempts: list[str] = []
    got: list[dict] = []
    for strat in order:
        if strat in ANONYMOUS_STRATEGIES and not anonymous:
            attempts.append(f"{strat}: off (anonymous: false)")
            continue
        try:
            if strat == "embed_hovercard":
                got = fx.embed_hovercard(acct, profile, _newest_known(prev_items, records, key))
            else:
                got = getattr(fx, strat)(acct, profile)
        except Skip as e:
            attempts.append(f"{strat}: skipped — {e}")
            continue
        except StrategyError as e:
            attempts.append(f"{strat}: {e}")
            log.info("@%s %s: %s", user, strat, e)
            continue
        except Exception as e:   # a parsing bug in one strategy must not stop the others
            attempts.append(f"{strat}: crashed ({type(e).__name__}: {str(e)[:80]})")
            log.exception("@%s %s crashed", user, strat)
            continue
        attempts.append(f"{strat}: {len(got)} posts")
        log.info("@%s: %d posts via %s", user, len(got), strat)
        break

    # Gap fill: the embed only lists ~6 posts. If they don't reach back to the newest post we
    # already had (first run, or the job didn't run for a few days), also read the profile
    # page, which lists ~12.
    if (got and len(got) < 12 and anonymous and "profile_html" in order
            and got[0]["strategy"] != "profile_html" and _has_gap(prev_items, key, got)):
        try:
            more = fx.profile_html(acct, profile)
            have = {g["shortcode"] for g in got}
            got += [p for p in more if p["shortcode"] not in have]
            attempts.append(f"profile_html (gap fill): {len(more)} posts")
        except StrategyError as e:
            attempts.append(f"profile_html (gap fill): {e}")
        except Exception as e:
            attempts.append(f"profile_html (gap fill): crashed ({type(e).__name__})")
            log.exception("@%s gap fill crashed", user)
    return got, attempts


# --------------------------------------------------------------------------- main
def _anonymous_allowed(cfg: dict) -> bool:
    env = os.environ.get("IG_ANONYMOUS", "").strip().lower()
    if env in ("0", "false", "no", "off"):
        return False
    if env in ("1", "true", "yes", "on"):
        return True
    return cfg.get("anonymous", True) is not False


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="python -m scripts.sync.instagram", description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="fetch and print, write nothing")
    ap.add_argument("--account", action="append", help="only check this account key/username (repeatable)")
    ap.add_argument("--strategies", help=f"comma list overriding the order ({','.join(ALL_STRATEGIES)})")
    ap.add_argument("--enrich-cap", type=int, default=None, help="max post embeds to fetch (default 25)")
    ap.add_argument("--recheck", type=int, default=None,
                    help=f"max removal re-checks (default: config recheck_per_run, else {DEFAULT_RECHECK_PER_RUN}; "
                         f"with --quick-sweep recheck_per_quick_run, else {DEFAULT_RECHECK_PER_QUICK_RUN})")
    ap.add_argument("--quick-sweep", action="store_true",
                    help="a quick refresh's run (run_all QUICK_ARGS): no enrichment, and a smaller removal re-check "
                         "(config recheck_per_quick_run)")
    ap.add_argument("--no-enrich", action="store_true",
                    help="skip the post-embed requests: enrichment and the removal re-check")
    ap.add_argument("--keep", type=int, default=None,
                    help=f"posts kept per account (default: config keep_per_account, else {DEFAULT_KEEP_PER_ACCOUNT})")
    ap.add_argument("--max-minutes", type=float, default=DEFAULT_MAX_MINUTES, help="time budget")
    ap.add_argument("--manual-file", type=Path, default=MANUAL_FILE, help=argparse.SUPPRESS)
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)
    if args.verbose:
        log.setLevel("DEBUG")

    cfg = ((load_config().get("sources") or {}).get("instagram")) or {}
    accounts = [a for a in (cfg.get("accounts") or []) if isinstance(a, dict) and a.get("username") and a.get("key")]
    accounts_by_key = {a["key"]: a for a in accounts}
    keep = args.keep or int(cfg.get("keep_per_account") or DEFAULT_KEEP_PER_ACCOUNT)
    # --no-enrich: no post embed at all; --quick-sweep (the quick refreshes): no enrichment, a smaller removal
    # re-check (docstring: REMOVED POSTS); a full run: both, each up to its own number
    enrich_cap = 0 if args.no_enrich or args.quick_sweep else (
        args.enrich_cap if args.enrich_cap is not None else int(cfg.get("enrich_per_run") or DEFAULT_ENRICH_PER_RUN))
    if args.no_enrich:
        recheck = 0
    elif args.recheck is not None:
        recheck = args.recheck
    elif args.quick_sweep:
        recheck = int(cfg.get("recheck_per_quick_run", DEFAULT_RECHECK_PER_QUICK_RUN) or 0)
    else:
        recheck = int(cfg.get("recheck_per_run", DEFAULT_RECHECK_PER_RUN) or 0)
    order = [s.strip() for s in (args.strategies or ",".join(ALL_STRATEGIES)).split(",") if s.strip()]
    bad = [s for s in order if s not in ALL_STRATEGIES]
    if bad:
        ap.error(f"unknown strategies: {bad}")
    anonymous = _anonymous_allowed(cfg)
    selected = [a for a in accounts if not args.account
                or a["key"] in args.account or a["username"] in args.account]

    prev_env = load_raw(SOURCE)
    prev_items = [i for i in prev_env.get("items", []) if i.get("id", "").startswith("ig:")]
    prev_by_sc = {(i.get("extra") or {}).get("shortcode") or i["id"][3:]: i for i in prev_items}
    profiles: dict[str, dict] = {k: dict(v) for k, v in (prev_env.get("profiles") or {}).items()
                                 if isinstance(v, dict)}
    removal: dict[str, dict] = {k: dict(v) for k, v in (prev_env.get("removal") or {}).items() if isinstance(v, dict)}
    stats: dict[str, Any] = {"strategy": {}, "attempts": {}, "warnings": []}
    fx = Fetcher(cfg, deadline=time.monotonic() + args.max_minutes * 60, dry_run=args.dry_run)
    THUMB_DIR.mkdir(parents=True, exist_ok=True)

    # ---- 1. automatic strategies, per account -----------------------------------------
    records: dict[str, dict] = {}
    listed: dict[str, dict[str, str]] = {}        # account → {shortcode: date} of today's listing
    failures: list[tuple[str, list[str]]] = []
    for acct in selected:
        key, user = acct["key"], acct["username"]
        profile = profiles.setdefault(key, {})
        profile.update({"username": user, "name": acct.get("name") or user,
                        "url": f"https://www.instagram.com/{user}/"})
        got, attempts = fetch_account(fx, acct, profile, order, anonymous, prev_items, records)
        stats["attempts"][key] = attempts
        # a configured-but-broken API token (e.g. expired) must be visible on /status/ even
        # when an anonymous fallback saved the day
        stats["warnings"] += [f"@{user} {a}" for a in attempts
                              if a.startswith("graph_api:") and "skipped" not in a and not a.endswith(" posts")]
        if got:
            stats["strategy"][key] = got[0]["strategy"]
            profile["checked"] = now_iso()
            for rec in got:
                sc = rec["shortcode"]
                records[sc] = merge_post(records[sc], rec) if sc in records else rec
                listed.setdefault(key, {})[sc] = rec.get("date") or ""
        else:
            stats["strategy"][key] = None
            failures.append((user, attempts))
    stats["fetched"] = len(records)

    # ---- 2. manual list (always) ------------------------------------------------------
    manual, problems = load_manual(accounts, args.manual_file)
    held_manual: set[str] = set()     # the file has a mistake: the hand-listed posts of the last run, kept as they are
    if manual is None:
        held_manual = {(i.get("extra") or {}).get("shortcode") or i["id"][3:] for i in prev_items
                       if (i.get("extra") or {}).get("manual")}
        problems = [f"{problems[0]} — the {len(held_manual)} hand-listed post(s) of the last update are kept, "
                    "pictures and all, until the file is fixed"]
        log.warning("%s", problems[0])
        manual = []
        for sc in held_manual & set(records):  # also in today's listing: it stays a hand-listed post
            records[sc]["manual"] = True
    stats["warnings"] += problems
    manual_scs = {m["shortcode"] for m in manual} | held_manual
    for rec in manual:
        sc = rec["shortcode"]
        records[sc] = merge_post(records[sc], rec) if sc in records else rec
    stats["manual"] = len(manual_scs)
    # posts that were only on the manual list and have been removed from it disappear
    dropped_manual = [i for i in prev_items if (i.get("extra") or {}).get("manual")
                      and (i.get("extra") or {}).get("shortcode") not in manual_scs
                      and (i.get("extra") or {}).get("shortcode") not in records]
    drop_ids = {i["id"] for i in dropped_manual}

    # ---- 3. known posts that still miss something get a chance at enrichment ----------
    for sc, it in prev_by_sc.items():
        if sc in records or it["id"] in drop_ids or sc in held_manual:
            continue
        ex = it.get("extra") or {}
        stub = new_post(sc, ex.get("account") or it.get("category"), ex.get("strategy") or "known",
                        username=ex.get("username"), date=it.get("date"),
                        media_type=ex.get("media_type"), is_reel=ex.get("is_reel"),
                        embed_checked=ex.get("embed_checked"), stub=True)
        if needs_enrichment(stub, it):
            records[sc] = stub
    if enrich_cap > 0 and anonymous:      # post embeds are an anonymous request too
        enrich(fx, records, prev_by_sc, enrich_cap, accounts, stats)
    # ---- 3b. posts Instagram no longer shows (deleted, archived, private) leave the site --
    gone: set[str] = set()
    if recheck > 0 and anonymous:
        gone = removal_sweep(fx, prev_items, records, listed, removal, recheck, stats)
    for sc in [s for s, r in records.items()
               if r.get("verify") or (r.get("stub") and not r.get("checked_now")) or s in gone]:
        records.pop(sc, None)             # unconfirmed / untouched → nothing to update; gone → removed
    gone_items = [i for i in prev_items if ((i.get("extra") or {}).get("shortcode") or i["id"][3:]) in gone]
    drop_ids |= {i["id"] for i in gone_items}

    # ---- 4. thumbnails (CDN links expire — download now) + items ----------------------
    new_items = []
    for sc, rec in sorted(records.items(), key=lambda kv: _neg_date(kv[1].get("date"))):
        if not rec.get("account"):
            rec["account"] = "gv"
        rec["thumb"] = ensure_thumb(fx, sc, rec.get("image_url"), stats)
        new_items.append(build_item(rec, accounts_by_key, prev_by_sc.get(sc)))

    base = [i for i in prev_items if i["id"] not in drop_ids]
    merged, added = merge_items(base, new_items)
    fix_missing_thumbs(merged)
    merged, retired = retire_removed_accounts(merged, accounts)     # an account taken out of the settings
    if retired:
        stats["retired_accounts"] = dict(Counter(str(i.get("category") or "?") for i in retired))
        log.info("%d post(s) of accounts no longer in sources.instagram.accounts leave the site", len(retired))
    kept, removed = prune(merged, keep)
    relanged = rejudge_langs(kept)                 # the posts this run did not rebuild too (merge_items kept them)
    if relanged:
        log.info("%d post(s) now carry the language of the words the site shows: %s", len(relanged), ", ".join(relanged))
    stats["pruned"] = len(removed) + len(dropped_manual)
    stats["thumbs_deleted"] = cleanup_thumbs(kept, removed + dropped_manual + gone_items + retired, args.dry_run)
    made = small_thumbs(kept, args.dry_run)        # after the sweep: no copy of a thumbnail that is going
    if made:
        log.info("made %d small list copies of earlier thumbnails", made)
    kept_scs = {(i.get("extra") or {}).get("shortcode") for i in kept}
    removal = {sc: v for sc, v in removal.items() if sc in kept_scs}      # marks of posts still on the site

    for key, profile in profiles.items():
        if key in accounts_by_key:
            ensure_avatar(fx, key, profile)
        profile.pop("avatar_url", None)     # CDN avatar URLs expire; never store them

    stats.update({
        "new": added, "total": len(kept),
        "per_account": {k: sum(1 for i in kept if i.get("category") == k) for k in accounts_by_key},
        "requests": fx.requests, "anonymous": anonymous,
        "graph_api": bool(os.environ.get("IG_ACCESS_TOKEN") and os.environ.get("IG_BUSINESS_ID")),
    })
    if not stats["warnings"]:
        stats.pop("warnings")
    ok = not failures
    error = None if ok else _failure_message(failures, anonymous, stats["graph_api"])

    if args.dry_run:
        _print_dry_run(kept, stats, error, profiles)
        return
    save_raw(SOURCE, kept, ok=ok, error=error, stats=stats, extra={"profiles": profiles, "removal": removal})
    log.info("saved %d posts (%d new) — %s", len(kept), added,
             ", ".join(f"{k}: {v or 'FAILED'}" for k, v in stats["strategy"].items()))
    if error:
        log.warning(error)


def _failure_message(failures: list[tuple[str, list[str]]], anonymous: bool, graph: bool) -> str:
    """Short, actionable text for /status/ (full details stay in stats.attempts)."""
    users = ", ".join("@" + u for u, _ in failures)
    if not anonymous and not graph:
        return (f"No posts fetched for {users}: the automatic check is switched off "
                "(sources.instagram.anonymous: false) and IG_ACCESS_TOKEN / IG_BUSINESS_ID are not set.")
    reasons: list[str] = []
    for _, attempts in failures:
        for a in attempts:
            if "skipped" in a or "off (" in a or "earlier this run" in a:
                continue
            r = a.rsplit(": ", 1)[-1]
            if r not in reasons:
                reasons.append(r)
    why = "; ".join(reasons)[:140] or "no method available"
    return (f"No new posts for {users} ({why}). Posts already on the site are kept. Usually temporary; "
            "if it lasts, see the optional API setup in scripts/sync/instagram.py.")[:300]


def _has_gap(prev_items: list[dict], key: str, got: list[dict]) -> bool:
    """True when the oldest freshly fetched post is newer than every post we already had."""
    known = [parse_iso(i.get("date")) for i in prev_items
             if i.get("category") == key and not (i.get("extra") or {}).get("manual")]
    known = [d for d in known if d]
    fresh = [d for d in (parse_iso(p.get("date")) for p in got) if d]
    if not known:
        return True
    return bool(fresh) and min(fresh) > max(known)


def _newest_known(prev_items: list[dict], records: dict[str, dict], key: str) -> str | None:
    cands = [(i.get("date") or "", (i.get("extra") or {}).get("shortcode")) for i in prev_items
             if i.get("category") == key and i.get("status", "ok") == "ok"]
    cands += [(r.get("date") or "", r["shortcode"]) for r in records.values() if r.get("account") == key]
    cands = [c for c in cands if c[1]]
    return max(cands)[1] if cands else None


def _print_dry_run(items: list[dict], stats: dict, error: str | None, profiles: dict) -> None:
    print(json.dumps({"ok": not error, "error": error, "stats": stats, "profiles": profiles},
                     ensure_ascii=False, indent=1))
    for it in items[:12]:
        ex = it.get("extra") or {}
        print(f"- {it['date']} [{it['category']}/{ex.get('media_type')}/{it['lang']}] {it['id']} "
              f"via {ex.get('strategy')}: {it['title'][:70]!r} img={bool(it.get('image'))}")


if __name__ == "__main__":
    raise SystemExit(run_module(SOURCE, main))
