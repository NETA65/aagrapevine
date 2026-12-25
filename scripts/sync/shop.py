"""Book of the Month, subscription prices and specialty items from the official stores → data/raw/shop.json

Grapevine and La Viña are published by AA Grapevine, Inc.; this module only READS their public store
pages so our site can show the current offer and prices and link to the official store to buy.

Pages (config/site.yml → sources.grapevine / sources.lavina; defaults below):
  * Book of the Month  — aagrapevine.org/BOTM, aalavina.org/libro-del-mes
      "October 20% off:" / title / "Purchase here!" → product page / blurb /
      "Offer good for this title: SEPT. 15 thru OCt. 14 Only." (years inferred around today)
  * its product page    — JSON-LD Product (price, sku, image) + the bulk-book discount lines
      ("5 – 9 books: $0.50 discount per book." / "5 a 9 libros: $0.50 de descuento por libro.")
  * subscriptions       — the category page (grapevine-subscriptions / tienda/suscripciones) lists the
      region listings (US / Canada / International); each listing has product cards: title, price,
      SKU, optional "Volume Discount Pricing" table, link, image
  * types (monthly at most) — one product page per subscription type per publication, for a short
      official description of print / digital / complete
  * specialty items (weekly at most) — the greeting cards, the annual pocket planner, the annual
      wall calendar and the holiday cards (sources.<pub>.specialty: product pages — title, price, SKU,
      image, a short official description, the pack size, the "5+" volume price — or a category
      listing, which adds the first card of each of those four kinds that no product page gave:
      aalavina.org/tienda/articulos-especiales gives La Viña's cards, planner and calendar;
      aagrapevine.org/store/specialty-items is only a fallback; sources.<pub>.specialty_skip hides a
      kind). The holiday cards are SEASONAL: when a store stops showing them (their page gone, no
      listing showing them), the last good item is kept (no error) and build_data leaves it off the
      site after a two-week grace (collect_specialty)
  * books (daily)       — the books listing of each store (sources.<pub>.books: aagrapevine.org/store/books,
      aalavina.org/tienda/libros — one page each today; a pager is followed): every card's title, price, SKU,
      picture and place in the store's order. Each cover is cached ONCE (BookCovers: the whole cover without the
      empty canvas around it, and a square crop of its ARTWORK above the title band — for the Missing Titles game;
      none when the band is not clear). A book a store stops listing keeps its last good item, marked
      missing_since (build_data leaves it off the site after two weeks; this file forgets it after
      BOOK_FORGET_DAYS). The owner's fixes: sources.<pub>.book_titles (SKU → the short title) and book_art (SKU →
      {top, bottom} rows of the saved cover to crop, or "skip") — collect_books

Cost: ~14 page requests a day (+ robots.txt, + a product page per type once a month, + 7 specialty
pages once a week, + images only the first time they are seen — at most BOOK_IMAGES_PER_RUN new book covers a run),
all through the shared polite session (5 s between requests).

Output (docs/DATA_SCHEMA.md → "shop"): items
    botm:gv / botm:lv            kind "botm"          (extra: price, sale_price, discount_pct, sku, starts, ends,
                                                       read — the day the prices were read, blurb_from_product …)
    sub:<pub>:<region>:<sku>     kind "subscription"  (extra: type, term_months, price, sku, volume …)
    special:<pub>:<sku>          kind "specialty"     (extra: type cards|planner|calendar|holiday|other, price,
                                                       sku, volume, trilingual, pack, page_url, position,
                                                       missing_since …)
    book:<pub>:<sku>             kind "book"          (extra: type book|set|other, edition, short, title_clean,
                                                       price, sku, position, read, art, art_note, art_sig,
                                                       image_src, listing_url, missing_since …; image = the
                                                       whole cover)
  + envelope keys `bulk_discounts`, `types`, `listings`, `types_checked`, `specialty_checked`, `price_memory`
    (the 1-year and Book of the Month prices read before each announced price change took effect: price_memory
    below) and `botm_blurbs` (the book each Book of the Month blurb was first seen with: botm_blurbs below).
build_data.py turns it into data/site/shop.json (translations, expired offers left out, the announced price changes).

A Book of the Month page that names a new book but still shows the previous book's blurb (the stores update the
title, link and dates and sometimes forget the text — October 15, 2026, on both stores) never puts that blurb under
the new book: the summary is then whole sentences of the book's own product page (extra.blurb_from_product), until
the page shows a blurb of its own — as when the page has no blurb at all (the pages' standing close, "Collect them
all! …", is never one). A blurb is never moved to a later book: one the store puts up before the next book's link
stays that earlier book's, and the next offer shows its product page's text.

Each part (GV offer, LV offer, GV subscriptions, LV subscriptions, each specialty page, each books listing) is
independent (a books listing that answers but shows no book, or no book with a price, is an error, not "no books"):
when one cannot be fetched or parsed, its previous items are kept and the envelope is marked ok=false
(→ /status/ and the "not updating for 7 days" report). A region listing whose cards show no readable price
counts as not parsed: plans are never published without their prices. A Book of the Month page that is up but
shows no offer is not an error: the offer is simply gone. Neither is a seasonal specialty item (the holiday
cards) that a store no longer shows: it is out of season (its last good item is kept, marked missing_since) —
but a seasonal page that answers and is not understood, or is down while a listing still shows it, is an error.

Run:  python -m scripts.sync.shop [--dry-run] [--no-images] [--refresh-types] [--refresh-specialty]
                                  [--books-only] [--all-book-images] [--html-dir DIR] [--save-html DIR]
      --books-only       read only the two books listings (the rest of data/raw/shop.json stays as it is)
      --all-book-images  no cap on new book covers this run (the first fill; the polite delay stays)
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from . import price_changes as PC
from .common import (CACHE_ASSETS, MONTHS, body_capped, clean_text, close_quietly, get_logger, load_config, load_raw,
                     make_item, merge_items, now_iso, parse_iso, run_module, save_raw, shared_session, short_hash, slugify,
                     truncate)
from .instagram import ensure_small_copy, save_small_copy, small_copy_path

SOURCE = "shop"
log = get_logger(SOURCE)

CACHE_DIR = CACHE_ASSETS / "shop"
SITE_CACHE = "/assets/cache/shop"

# Defaults — config/site.yml sources.grapevine / sources.lavina override every one of them.
PUBS: dict[str, dict] = {
    "gv": {"cfg": "grapevine", "source": "grapevine", "lang": "en", "base": "https://www.aagrapevine.org",
           "botm": "/BOTM", "subscriptions": "/store/grapevine-subscriptions",
           "subscription_regions": {"us": "/store/us-subscriptions", "ca": "/store/canada-subscriptions",
                                    "intl": "/store/international-subscriptions"},
           "specialty": ["/store/greeting-cards", "/store/annual-pocket-planner", "/store/annual-wall-calendar",
                         "/store/holiday-greeting-cards-12-pack", "/store/specialty-items"],
           "books": "/store/books"},
    "lv": {"cfg": "lavina", "source": "lavina", "lang": "es", "base": "https://www.aalavina.org",
           "botm": "/libro-del-mes", "subscriptions": "/tienda/suscripciones",
           "subscription_regions": {"us": "/US-suscripciones", "ca": "/tienda/canada-suscripciones",
                                    "intl": "/tienda/internacional-suscripciones"},
           "specialty": ["/tienda/articulos-especiales", "/tienda/tarjetas-de-ocasion-para-las-fiestas-paquete-de-12"],
           "books": "/tienda/libros"},
}
REGIONS = ("us", "ca", "intl")
TYPES = ("print", "digital", "complete")
TYPES_REFRESH_DAYS = 30          # product pages for the type descriptions: at most once a month
MAX_NEW_IMAGES = 4               # new image downloads per run (each is a request to the same server)
MAX_LISTING_PAGES = 3            # a region listing with a pager: follow "next" at most twice
BOOK_LISTING_PAGES = 10          # a books listing with a pager (42 books at 10 a page is 5): more pages is an error
SPECIALTY_REFRESH_DAYS = 7       # the specialty pages (cards, planner, calendar, holiday cards): at most once a week
SPECIALTY_KINDS = ("cards", "planner", "calendar", "holiday")
# Sold only part of the year (the holiday cards, from about September): when a store stops showing one, its last
# good item is kept and marked `missing_since` — not an error (collect_specialty; build_data's grace period).
SEASONAL_KINDS = ("holiday",)
# The pack size in a product's name or text: "box of 24", "Holiday Greeting Cards - 12 pack", "(pack of 50)",
# "Paquete de 12", "caja de 24", "Cada caja contiene 12 tarjetas".
PACK_RE = re.compile(r"(?i)\b(?:box(?:es)?|packs?|paquetes?|cajas?)\s+(?:of|de)\s+(\d{1,3})\b"
                     r"|\b(\d{1,3})[\s-]*pack\b|\bcaja\s+contiene\s+(\d{1,3})\b")
# A line about the size or the price, never part of a short description ("(Dimensions are 5 by 7 inches)",
# "The open calendar …", "Tamaño: 5 × 7 pulgadas"; "… in a box of 12 for $22(USD).": prices come from the data).
SPEC_LINE_RE = re.compile(r"(?i)^\(?\s*(?:dimensions|the (?:open|closed)|tama[ñn]o|medidas|dimensiones)\b")
# Books (collect_books): new covers downloaded per run (the first fill lifts it: --all-book-images); how long a book
# the store no longer lists stays in data/raw (build_data shows it SHOP_SEASONAL_GRACE_DAYS, like the holiday cards)
BOOK_IMAGES_PER_RUN = 12
BOOK_FORGET_DAYS = 120
BOOK_TYPES = ("book", "set", "other")

MONTHS_EN = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
             "October", "November", "December")
MONTHS_ES = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre",
             "Octubre", "Noviembre", "Diciembre")
_MONTH_RE = "|".join(sorted(MONTHS, key=len, reverse=True))
# "SEPT. 15", "OCt. 14, 2026"  /  "15 de AGOSTO", "14 de octubre de 2026"
DATE_RE = re.compile(
    rf"(?i)\b(?:({_MONTH_RE})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(20\d\d))?"
    rf"|(\d{{1,2}})\s+(?:de\s+)?({_MONTH_RE})\.?(?:,?\s+(?:de\s+|del\s+)?(20\d\d))?)\b")
PCT_RE = re.compile(r"(\d{1,2}(?:[.,]\d+)?)\s*%")
OFFER_RE = re.compile(r"(?i)\b(?:offer|good|valid|v[áa]lid[oa]|oferta|thru|through|until|hasta)\b")
MONEY_RE = re.compile(r"(US|CA|C)?\$\s*(\d{1,4}(?:,\d{3})*(?:\.\d{1,2})?)")
# The Book of the Month page itself (its <title> / heading), so an unrelated 200 page (maintenance,
# a redirect to the home page) is never read as "no offer today".
BOTM_PAGE_RE = re.compile(r"(?i)book\s+of\s+the\s+month|libro\s+del\s+mes")
# The Book of the Month pages' standing close, under every book — never taken for the book's blurb.
STORE_CLOSE_RE = re.compile(r"(?i)collect\s+them\s+all|colecci[oó]nalos\s+todos|your\s+own\s+sober\s+library"
                            r"|tu\s+propia\s+biblioteca\s+de\s+recuperaci[oó]n")
TIER_RE = re.compile(r"(?i)(\d+)\s*(?:[–—-]|a|to)\s*(\d+)\s*(?:books?|libros?)\s*:?\s*(?:US)?\$\s*(\d+(?:\.\d+)?)")
TIER_OPEN_RE = re.compile(r"(?i)(\d+)\s*(?:\+|o\s+m[áa]s|or\s+more)\s*(?:books?|libros?)\s*:?\s*(?:US)?\$\s*(\d+(?:\.\d+)?)")
RANGE_RE = re.compile(r"(\d+)\s*(?:[–—-]|a|to)\s*(\d+)|(\d+)\s*(?:\+|o\s+m[áa]s|or\s+more)")
TERM_RE = re.compile(r"(?i)(\d+)\s*[- ]?\s*(months?|mes(?:es)?|years?|anos?)\b")
STORE_PATH_RE = re.compile(r"^/(?:store|tienda)/[^/?#]+")


class ShopParseError(ValueError):
    """The page was fetched but its layout was not understood."""


class PageNotFetched(ShopParseError):
    """The page was not fetched at all (an error answer such as 404, a timeout, robots.txt). Only the specialty
    read tells it apart from a page that answered but was not understood: a seasonal page that is not there any
    more is out of season, one that answers in a layout we no longer read is broken (collect_specialty)."""


# --------------------------------------------------------------------------- small helpers
def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def money(s: str | None) -> float | None:
    m = MONEY_RE.search(s or "")
    return float(m[2].replace(",", "")) if m else None


def money_currency(s: str | None) -> str:
    """"CA$ 30.00" / "C$30" → "CAD"; "$30" / "US$30" → "USD"."""
    m = MONEY_RE.search(s or "")
    return "CAD" if m and m[1] in ("CA", "C") else "USD"


def sale_price(price: float | None, pct: float | None) -> float | None:
    if price is None or pct is None:
        return None
    v = Decimal(str(price)) * (Decimal(1) - Decimal(str(pct)) / Decimal(100))
    return float(v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def month_label(month: int | None, lang: str) -> str | None:
    if not month or not 1 <= month <= 12:
        return None
    return (MONTHS_ES if lang == "es" else MONTHS_EN)[month - 1]


def settings(cfg: dict | None = None) -> dict[str, dict]:
    """Absolute URLs per publication (config/site.yml sources.<grapevine|lavina> over the defaults)."""
    cfg = cfg if cfg is not None else load_config()
    src = cfg.get("sources") or {}
    out: dict[str, dict] = {}
    for pub, d in PUBS.items():
        c = src.get(d["cfg"]) or {}
        base = str(c.get("base") or d["base"]).rstrip("/")

        def url(v, default):
            v = v or default
            return v if re.match(r"(?i)https?://", str(v)) else base + "/" + str(v).lstrip("/")
        regions_cfg = c.get("subscription_regions") if isinstance(c.get("subscription_regions"), dict) else {}
        special = c.get("specialty") if isinstance(c.get("specialty"), list) else d["specialty"]
        # Kinds this store's items are never shown for (`specialty_skip: [holiday]`): the off switch, since
        # deleting a product page's line only moves that item to the listing. A word that is not one of the
        # four kinds is left out with a warning (a typo never hides anything).
        skip_cfg = c.get("specialty_skip") if isinstance(c.get("specialty_skip"), list) else []
        skip = [str(k).strip().lower() for k in skip_cfg if str(k or "").strip()]
        for k in skip:
            if k not in SPECIALTY_KINDS:
                log.warning("sources.%s.specialty_skip: %r is not one of %s — ignored", d["cfg"], k,
                            ", ".join(SPECIALTY_KINDS))
        out[pub] = {
            "pub": pub, "lang": d["lang"], "source": d["source"], "base": base,
            "botm": url(c.get("botm"), d["botm"]),
            "subscriptions": url(c.get("subscriptions"), d["subscriptions"]),
            "regions": {r: url(regions_cfg.get(r), d["subscription_regions"][r]) for r in REGIONS},
            "specialty": [url(v, v) for v in special if v],
            "specialty_skip": [k for k in skip if k in SPECIALTY_KINDS],
            # the books listing (read daily) and the owner's two hand fixes for it (book_settings)
            "books": url(c.get("books"), d["books"]) if c.get("books") is not False else None,
            **book_settings(d["cfg"], c),
        }
    return out


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def _content(soup: BeautifulSoup):
    """The page's own content block (Drupal), without menus, footers or the cart widget."""
    main = soup.find("main") or soup.body or soup
    return main.select_one("#block-neatosub-content") or main


def _lines(el) -> list[tuple[str, object]]:
    """(text, element) of each text block in document order (innermost blocks only)."""
    out = []
    for b in el.find_all(["p", "h1", "h2", "h3", "h4", "h5", "li", "blockquote"]):
        if b.find(["p", "h1", "h2", "h3", "h4", "h5", "li"]):
            continue
        t = clean_text(b.get_text(" "))
        if t:
            out.append((t, b))
    return out


def _abs(page_url: str, href: str | None) -> str | None:
    if not href:
        return None
    return urljoin(page_url, href.strip())


def _no_query(url: str) -> str:
    p = urlsplit(url)
    return urlunsplit((p.scheme, p.netloc, p.path, "", ""))


def _same_store(url: str | None, page_url: str) -> bool:
    """An https address on the page's own host (www. or not): a book's link from the store's own listing."""
    p, page = urlsplit(url or ""), urlsplit(page_url)
    host = page.netloc.lower().removeprefix("www.")
    return p.scheme == "https" and bool(host) and p.netloc.lower().removeprefix("www.") == host


def _parse_dates(text: str) -> list[tuple[int, int, int | None]]:
    """[(month, day, year or None), …] in the order written."""
    out = []
    for m in DATE_RE.finditer(text):
        if m[1]:
            mo, d, y = MONTHS.get(m[1].lower()), int(m[2]), m[3]
        else:
            mo, d, y = MONTHS.get(m[5].lower()), int(m[4]), m[6]
        if mo and 1 <= d <= 31:
            out.append((mo, d, int(y) if y else None))
    return out


def _safe_date(y: int, mo: int, d: int) -> date | None:
    try:
        return date(y, mo, d)
    except ValueError:
        return None


def offer_dates(text: str, today: date) -> tuple[str | None, str | None]:
    """'SEPT. 15 thru OCt. 14 Only.' → ('2026-09-15', '2026-10-14') with years inferred around today:
    the latest window that has already started (or starts within a month), so an old offer left on
    the page is read as past, never as next year's; the start is the latest date on or before the end."""
    ds = _parse_dates(text)
    if not ds:
        return None, None
    (smo, sd, sy), (emo, ed, ey) = (ds[0], ds[1]) if len(ds) >= 2 else (ds[0], ds[0])
    if ey:
        end = _safe_date(ey, emo, ed)
    else:
        cands = [c for c in (_safe_date(today.year + k, emo, ed) for k in (-1, 0, 1)) if c]
        if len(ds) >= 2 and not sy:
            def start_of(e: date) -> date | None:
                s0 = _safe_date(e.year, smo, sd)
                return _safe_date(e.year - 1, smo, sd) if s0 and s0 > e else s0
            ok = [c for c in cands if (start_of(c) or c) <= today + timedelta(days=31)]
            end = max(ok) if ok else (min(cands) if cands else None)
        else:
            end = min(cands, key=lambda c: abs((c - today).days)) if cands else None
    if end is None:
        return None, None
    start = _safe_date(sy, smo, sd) if sy else _safe_date(end.year, smo, sd)
    if start and not sy and start > end:
        start = _safe_date(end.year - 1, smo, sd)
    if len(ds) < 2:
        return None, end.isoformat()
    return (start.isoformat() if start else None), end.isoformat()


# --------------------------------------------------------------------------- Book of the Month page
def parse_botm(html: str, page_url: str, lang: str, today: date) -> dict | None:
    """The offer on a Book of the Month page, or None when the page shows no offer.
    Raises ShopParseError when an offer is there but cannot be read (layout change)."""
    soup = _soup(html)
    block = _content(soup)
    for t in block.find_all(["script", "style", "noscript", "form", "nav"]):
        t.decompose()
    lines = _lines(block)
    host = urlsplit(page_url).netloc.lower()

    product_url = None
    for a in block.find_all("a", href=True):
        u = _abs(page_url, a["href"])
        p = urlsplit(u)
        if p.netloc.lower().removeprefix("www.") == host.removeprefix("www.") and STORE_PATH_RE.match(p.path):
            product_url = _no_query(u)
            break
    pct_i = next((i for i, (t, el) in enumerate(lines) if PCT_RE.search(t) and not el.find_parent("a")), None)
    if pct_i is None and not product_url:
        heads = [soup.title.get_text(" ") if soup.title else ""] + [h.get_text(" ") for h in soup.find_all(["h1", "h2"], limit=8)]
        if not soup.select_one("#block-neatosub-content") or not any(BOTM_PAGE_RE.search(h or "") for h in heads):
            raise ShopParseError("page does not look like the Book of the Month page (maintenance? redirect?)")
        return None                                   # no offer on the page today
    if pct_i is None:
        raise ShopParseError("Book of the Month: product link found but no discount percent")
    if not product_url:
        raise ShopParseError("Book of the Month: discount found but no link to the store")
    pct_line = lines[pct_i][0]
    pct = float(PCT_RE.search(pct_line)[1].replace(",", "."))
    if not 0 < pct < 100:
        raise ShopParseError(f"Book of the Month: odd discount {pct}%")

    def is_offer_line(t: str) -> bool:
        return bool(OFFER_RE.search(t)) and len(_parse_dates(t)) >= 1

    # Title: text after the colon of the discount line ("October 20% off: Title"), else the next
    # text block that is not a button, the dates or the blurb.
    title = ""
    after = re.split(r"[:!]\s*", pct_line.split("%", 1)[1], maxsplit=1)
    if len(after) == 2 and len(clean_text(after[1])) > 3:
        title = clean_text(after[1])
    if not title:
        for t, el in lines[pct_i + 1:]:
            if el.find_parent("a") or el.find("a") or is_offer_line(t) or PCT_RE.search(t):
                continue
            if 3 < len(t) <= 160:
                title = t
                break
    # The blurb: a text block, the first one BEFORE the offer line ("Offer good for this title: …") — else one after
    # it (a page that puts the dates first). Never the stores' standing close ("Collect them all! Build your own
    # sober library…", "¡Colecciónalos todos! …") nor an offer line.
    offer_i = next((i for i, (t, _) in enumerate(lines) if is_offer_line(t)), len(lines))

    def blurb_in(part: list) -> str:
        return next((t for t, el in part if len(t) >= 80 and t != title and not el.find("a")
                     and not is_offer_line(t) and not STORE_CLOSE_RE.search(t)), "")
    blurb = blurb_in(lines[:offer_i]) or blurb_in(lines[offer_i:])
    offer_line = lines[offer_i][0] if offer_i < len(lines) else ""
    starts, ends = offer_dates(offer_line, today) if offer_line else (None, None)

    month = None
    for w in re.findall(r"[^\W\d_]+", pct_line):
        if w.lower() in MONTHS and len(w) >= 3:
            month = MONTHS[w.lower()]
            break
    if month is None and ends:
        month = int(ends[5:7])
    img = block.find("img", src=True)
    return {
        "title": title, "url": product_url, "discount_pct": int(pct) if pct.is_integer() else pct,
        "month": month, "month_label": month_label(month, lang), "blurb": blurb,
        "starts": starts, "ends": ends, "offer_text": truncate(offer_line, 200),
        "page_image": _abs(page_url, img["src"]) if img else None,
    }


# --------------------------------------------------------------------------- product page
def _ld_product(soup: BeautifulSoup) -> dict:
    for sc in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(sc.string or sc.get_text() or "{}", strict=False)
        except ValueError:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data if isinstance(data, list) else []
        for n in nodes:
            if isinstance(n, dict) and "Product" in (n.get("@type") if isinstance(n.get("@type"), list) else [n.get("@type")]):
                return n
    return {}


def parse_tiers(text: str) -> list[dict]:
    """'5 – 9 books: $0.50 discount per book. … 30+ books: $3.00 …' → tiers incl. the implicit
    1–4 = 0 tier; [] when the page lists none."""
    tiers = [{"min": int(a), "max": int(b), "off": float(off)} for a, b, off in TIER_RE.findall(text)]
    tiers += [{"min": int(a), "max": None, "off": float(off)} for a, off in TIER_OPEN_RE.findall(text)]
    seen, out = set(), []
    for t in sorted(tiers, key=lambda t: t["min"]):
        if t["min"] not in seen:
            seen.add(t["min"])
            out.append(t)
    if out and out[0]["min"] > 1:
        out.insert(0, {"min": 1, "max": out[0]["min"] - 1, "off": 0.0})
    return out


def parse_product(html: str, page_url: str) -> dict:
    """Price, SKU, image, name, description and bulk discount tiers of a store product page."""
    soup = _soup(html)
    ld = _ld_product(soup)
    block = _content(soup)
    art = block.select_one("article.product") or block
    out: dict = {"url": _no_query(page_url)}
    out["name"] = clean_text(ld.get("name")) or clean_text((soup.find("h1") or soup.new_tag("x")).get_text(" "))
    offers = ld.get("offers")
    offers = offers[0] if isinstance(offers, list) and offers else offers if isinstance(offers, dict) else {}
    try:
        out["price"] = round(float(offers.get("price")), 2) if offers.get("price") not in (None, "") else None
    except (TypeError, ValueError):
        out["price"] = None
    if out["price"] is None:                     # both Drupal field templates (see parse_listing)
        el = art.select_one(".field--name-price .field__item, .field--name-price.field__item")
        out["price"] = money(el.get_text(" ") if el else "")
    out["currency"] = clean_text(offers.get("priceCurrency")) or "USD"
    sku_el = art.select_one(".field--name-sku .field__item, .field--name-sku.field__item")
    out["sku"] = clean_text(ld.get("sku")) or (clean_text(sku_el.get_text(" ")) if sku_el else None) or None
    img = ld.get("image")
    img = img.get("url") if isinstance(img, dict) else img[0] if isinstance(img, list) and img else img
    if not img:
        el = art.select_one("img.image-style-product-feature-image, img[src*='product_feature_image']")
        img = el.get("src") if el else None
    out["image"] = _abs(page_url, img) if isinstance(img, str) and img else None
    body = art.select_one(".field--name-body") or art
    body_text = clean_text(body.get_text(" "))
    out["tiers"] = parse_tiers(body_text)
    note = next((clean_text(t).lstrip("*").strip() for t in body.stripped_strings
                 if re.search(r"(?i)physical books|libros f[ií]sicos", t)), "")
    out["tiers_note"] = note or None
    paras = [clean_text(p.get_text(" ")) for p in body.find_all("p")]
    paras = [p for p in paras if len(p) >= 40 and p != out["name"] and not TIER_RE.search(p)
             and not re.search(r"(?i)the more books|cuantos m[áa]s libros|physical books|libros f[ií]sicos", p)]
    out["description"] = truncate(" ".join(paras[:2]), 320) if paras else ""
    out["paragraphs"] = paras                    # whole, for book_text (never saved as they are)
    # The product's feature list ("Combines the Grapevine print magazine, complete online access …").
    out["features"] = [t for t in (clean_text(li.get_text(" ")) for li in body.find_all("li")) if len(t) > 3][:8]
    return out


def short_description(prod: dict, minimum: int = 40) -> str:
    """One short official description: the first feature(s) of the list, else the description."""
    parts: list[str] = []
    for f in prod.get("features") or []:
        parts.append(f.rstrip(" .") + ".")
        if len(" ".join(parts)) >= minimum:
            break
    return truncate(" ".join(parts), 220) if parts else truncate(prod.get("description") or "", 220)


# The end of a sentence: . ! ? after a small letter, a digit, a closing mark or two capitals ("… of AA."), before
# the capital (or digit, ¿, ¡, opening quote) that starts the next one — never after a lone initial ("Bill W. fue …",
# "Bill W.’s") nor after one of SENTENCE_ABBREV ("Dr. Bob", "St. Louis", "EE. UU. y Canadá").
SENTENCE_END_RE = re.compile(r"(?:(?<=[a-zß-ÿ0-9)\]”’\"])|(?<=[A-Z]{2}))[.!?]+(?=\s+[\"“‘'(¿¡]*[A-ZÀ-Þ0-9])")
SENTENCE_ABBREV = {"dr", "dra", "sr", "sra", "srta", "st", "sta", "mr", "mrs", "ms", "jr", "vol", "no", "núm", "pp",
                   "inc", "co", "vs", "a.m", "p.m", "ee", "uu", "ee.uu", "approx", "aprox", "ca", "rev", "fr", "mt",
                   "prof", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec", "ene",
                   "abr", "ago", "dic"}


def sentences(p: str) -> list[str]:
    """The sentences of one paragraph (SENTENCE_END_RE, without the abbreviations' periods — also right after a
    dash or an opening mark: "cofounders—Dr. Bob", "¿Dr. Bob …?")."""
    out, start = [], 0
    for m in SENTENCE_END_RE.finditer(p):
        word = re.search(r"([^\s(\"“‘'«¿¡—–/]+)$", p[start:m.start()])
        if word and word[1].rstrip(".").lower() in SENTENCE_ABBREV:
            continue
        if p[start:m.end()].strip():
            out.append(p[start:m.end()].strip())
        start = m.end()
    if p[start:].strip():
        out.append(p[start:].strip())
    return out


def book_text(paras: list[str], name: str, maximum: int = 360, enough: int = 120) -> str:
    """A book's own description from its product page's paragraphs (parse_product `paragraphs`): whole sentences
    up to `maximum` characters, the next paragraph only while there is less than `enough`. Left out: the name line
    ("Language of the Heart (Softcover)", "El Lenguaje del Corazón (Cubierta blanda)") and a sentence with a price
    (prices come from the data). One first sentence longer than `maximum` is cut (truncate)."""
    out = ""
    base = fold(name).rstrip(" .!")
    for p in paras:
        p = clean_text(p)
        f = fold(p).rstrip(" .!")
        if len(p) < 40 or (base and f.startswith(base) and len(f) <= len(base) + 40):
            continue
        for sent in sentences(p):
            if MONEY_RE.search(sent):
                continue
            nxt = f"{out} {sent}".strip()
            if len(nxt) > maximum:
                return out or truncate(sent, maximum)
            out = nxt
        if len(out) >= enough:
            break
    return out


# --------------------------------------------------------------------------- Book of the Month blurbs
# The envelope's `botm_blurbs`: {pub: {blurb key: {"url", "sku"} of the book it was first seen with}}, the newest
# BLURB_MEMORY of each store. A blurb first seen with another book is a leftover on the page (collect_botm). Never
# moved to a later book: when a store puts the next book's text up before its link, that offer shows its product
# page's text — the right book's own words, where a moved leftover would be another book's.
BLURB_MEMORY = 24


def blurb_key(text: str) -> str:
    """The same blurb → the same key, as read from the page or as saved in an item's summary (make_item cuts the
    summary at 400 characters)."""
    return short_hash(fold(truncate(text or "", 400)), 16)


def botm_blurbs(prev: dict) -> dict[str, dict[str, dict]]:
    """The blurb memory from the previous envelope, plus the previous offers' own blurbs (an item whose summary
    came from its product page is left out) — so a memory that is new, or was lost, already knows the books the
    pages showed last."""
    mem: dict[str, dict[str, dict]] = {}
    for pub, d in (prev.get("botm_blurbs") or {}).items() if isinstance(prev.get("botm_blurbs"), dict) else ():
        if isinstance(d, dict):
            mem[str(pub)] = {str(k): {"url": v.get("url"), "sku": v.get("sku")} for k, v in d.items()
                             if isinstance(v, dict)}
    for it in prev.get("items") or []:
        if not isinstance(it, dict) or it.get("kind") != "botm" or not it.get("summary") or not it.get("url"):
            continue
        ex = it.get("extra") or {}
        if ex.get("blurb_from_product"):
            continue
        pub = ex.get("pub") or str(it.get("id") or "").split(":")[-1]
        mem.setdefault(pub, {}).setdefault(blurb_key(it["summary"]), {"url": it["url"], "sku": ex.get("sku")})
    return mem


def remember_blurb(seen: dict[str, dict], blurb: str, url: str, sku: str | None) -> bool:
    """True when `blurb` belongs to this book (or is new: then it is remembered with it); False when it was first
    seen with another book — a leftover from an earlier offer."""
    first = seen.get(blurb_key(blurb))
    if first is not None:
        return first.get("url") == url or bool(sku and first.get("sku") == sku)
    seen[blurb_key(blurb)] = {"url": url, "sku": sku}
    while len(seen) > BLURB_MEMORY:
        seen.pop(next(iter(seen)))
    return True


# --------------------------------------------------------------------------- subscriptions
def region_of(text: str) -> str | None:
    f = fold(text)
    if "canad" in f:
        return "ca"
    if "internac" in f or "international" in f:
        return "intl"
    if re.search(r"(?:^|[^a-z])(?:us|u\.s\.?|usa|ee\.?\s*uu\.?)(?:[^a-z]|$)|estados unidos|united states", f):
        return "us"
    return None


def parse_categories(html: str, page_url: str) -> dict[str, str]:
    """{region: listing URL} from a subscriptions category page."""
    block = _content(_soup(html))
    out: dict[str, str] = {}
    for a in block.find_all("a", href=True):
        u = _abs(page_url, a["href"])
        path = urlsplit(u).path
        if not re.search(r"(?i)subscri|suscrip", path) or _no_query(u).rstrip("/") == _no_query(page_url).rstrip("/"):
            continue
        reg = region_of(f"{clean_text(a.get_text(' '))} {path.replace('-', ' ').replace('/', ' ')}")
        if reg and reg not in out:
            out[reg] = _no_query(u)
    return out


def plan_type(title: str) -> str:
    f = fold(title)
    if "complet" in f:
        return "complete"
    if "digital" in f or "online" in f or "en linea" in f:
        return "digital"
    if "print" in f or "impres" in f or "papel" in f:
        return "print"
    return "other"


def term_months(title: str) -> int | None:
    f = fold(title)
    m = TERM_RE.search(f)
    if m:
        n = int(m[1])
        return n if m[2].startswith("mes") or m[2].startswith("month") else n * 12
    if re.search(r"\bmensual\b|\bmonthly\b", f):
        return 1
    if re.search(r"\banual\b|\bannual\b|\byearly\b", f):
        return 12
    return None


def parse_volume(card) -> list[dict]:
    table = card.select_one(".field--name-field-tiered-pricing table") or card.find("table")
    if not table:
        return []
    heads = [clean_text(th.get_text(" ")) for th in table.find_all("th")]
    row = table.find("tbody") or table
    prices = [money(td.get_text(" ")) for td in row.find_all("td")]
    out = []
    for h, p in zip(heads, prices):
        m = RANGE_RE.search(h)
        if not m or p is None:
            continue
        lo, hi = (int(m[1]), int(m[2])) if m[1] else (int(m[3]), None)
        out.append({"min": lo, "max": hi, "price": p})
    return out


def parse_listing(html: str, listing_url: str) -> tuple[list[dict], str | None]:
    """Product cards of a region listing → (plans, next page URL or None)."""
    block = _content(_soup(html))
    plans = []
    for card in block.select("article.product"):
        a = card.select_one("h3 a[href], h2 a[href]") or card.find("a", href=True)
        if not a:
            continue
        title = clean_text(a.get_text(" ")) or clean_text((card.find(["h3", "h2"]) or a).get_text(" "))
        # Drupal's field template: with the label shown ("Price" / "Precio", "SKU") the value is a child
        # .field__item; with the label hidden (one value) .field__item sits on the field's own div — as the
        # title and image fields of these cards already are. Both, so hiding a label never loses the prices.
        price_el = card.select_one(".field--name-price .field__item, .field--name-price.field__item")
        sku_el = card.select_one(".field--name-sku .field__item, .field--name-sku.field__item")
        img = card.select_one(".image-region img[src]") or card.find("img", src=True)
        if not title:
            continue
        plans.append({
            "type": plan_type(title), "term_months": term_months(title), "title": title,
            "price": money(price_el.get_text(" ") if price_el else ""),
            "currency": money_currency(price_el.get_text(" ") if price_el else ""),
            "sku": clean_text(sku_el.get_text(" ")) if sku_el else None,
            "url": _no_query(_abs(listing_url, a["href"])),
            "image_src": _abs(listing_url, img["src"]) if img else None,
            "volume": parse_volume(card),
        })
    nxt = block.select_one(".pager__item--next a[href], a[rel='next'][href]")
    return plans, (_abs(listing_url, nxt["href"]) if nxt else None)


# --------------------------------------------------------------------------- specialty items
def specialty_kind(title: str, url: str = "") -> str | None:
    """'Annual Wall Calendar' / 'Calendario Anual de Pared' → 'calendar'; 'Agenda de Bolsillo' → 'planner';
    'Greeting cards' / 'Tarjetas de Ocasión' → 'cards'; cards for the holidays ('Holiday Greeting Cards - 12 pack',
    '¡Tarjetas de ocasión para las fiestas! Paquete de 12') → 'holiday' (a kind of its own: sold in season, next to
    the year-round greeting cards); anything else (a group agenda, back issues) → None."""
    f = fold(f"{title} {urlsplit(url).path.replace('-', ' ')}")
    cards = re.search(r"greeting card|\bcards?\b|\btarjetas?\b", f)
    if cards and re.search(r"\bholidays?\b|\bchristmas\b|\bnavid\w*|\bfiestas?\b", f):
        return "holiday"
    if re.search(r"greeting card|\btarjetas?\b", f):
        return "cards"
    if re.search(r"planner|agenda de bolsillo|pocket", f):
        return "planner"
    if re.search(r"\bcalendar|\bcalendario", f):
        return "calendar"
    return None


def _tidy(text: str) -> str:
    """The store's own words with two typing slips evened out: 'month-at- a-glance' → 'month-at-a-glance',
    'English/ Spanish/French' → 'English/Spanish/French'."""
    return re.sub(r"(\w)/\s+(\w)", r"\1/\2", re.sub(r"(\w)-\s+(\w)", r"\1-\2", clean_text(text)))


def special_text(paras: list[str], name: str, minimum: int = 90, maximum: int = 230) -> str:
    """A short official description: whole sentences of the first real paragraphs until ≥ `minimum` characters
    (at most `maximum`). Left out: the name line, a short line under 40 characters (a call to action such as
    "¡Ordena en línea!"), a size line and a sentence with a price (prices come from the data, never from a
    description). A first paragraph shorter than `minimum` ("Two different cartoons illustrated by AA
    members!") goes on with the next one."""
    out = ""
    for p in paras:
        p = _tidy(p)
        if len(p) < 40 or fold(p).rstrip(" .!") == fold(name).rstrip(" .!") or SPEC_LINE_RE.match(p):
            continue
        for sent in re.split(r"(?<=[.!?])\s+", p):
            if MONEY_RE.search(sent):
                continue
            nxt = f"{out} {sent}".strip()
            if out and len(nxt) > maximum:
                return truncate(out, maximum)
            out = nxt
            if len(out) >= minimum:
                return truncate(out, maximum)
    return truncate(out, maximum)


def pack_size(*texts: str) -> int | None:
    """The first pack size written in the texts ("Holiday Greeting Cards - 12 pack" → 12, "a box of 24" → 24,
    "Paquete de 12" → 12), or None."""
    for text in texts:
        m = PACK_RE.search(text or "")
        if m:
            return int(next(g for g in m.groups() if g))
    return None


def parse_specialty(html: str, page_url: str) -> list[dict]:
    """A specialty page → [{title, kind, price, currency, sku, url, image_src, text, volume, trilingual,
    pack, listed}]: ONE product (a product page, listed=False) or the first card of each of the four kinds
    (a category listing, listed=True, in the listing's order). Raises ShopParseError when neither is there."""
    soup = _soup(html)
    block = _content(soup)
    full = block.select_one("article.product.view-mode-full")
    if full is not None:
        prod = parse_product(html, page_url)
        name = clean_text(prod.get("name"))
        if not name and soup.title:                       # the <title> without " | AA Grapevine"
            name = clean_text(soup.title.get_text(" ").split("|")[0])
        if not name or prod.get("price") is None:
            raise ShopParseError(f"specialty product without a name or price on {page_url}")
        body = full.select_one(".field--name-body") or full
        paras = [clean_text(p.get_text(" ")) for p in body.find_all("p")]
        words = " ".join(paras)
        price_el = full.select_one(".field--name-price .field__item, .field--name-price.field__item")
        return [{
            "title": name, "kind": specialty_kind(name, page_url) or "other",
            "price": prod["price"], "currency": money_currency(price_el.get_text(" ")) if price_el else (prod.get("currency") or "USD"),
            "sku": prod.get("sku"), "url": _no_query(page_url), "image_src": prod.get("image"),
            "text": special_text(paras, name), "volume": parse_volume(full),
            "trilingual": bool(re.search(r"(?i)triling|english\s*/\s*spanish\s*/\s*french|ingl[ée]s\s*/\s*espa[ñn]ol\s*/\s*franc[ée]s", words)),
            "pack": pack_size(name, words), "listed": False,
        }]
    cards, _ = parse_listing(html, page_url)
    if not cards:
        raise ShopParseError(f"no product on the specialty page {page_url}")
    out, kinds = [], set()
    for c in cards:
        kind = specialty_kind(c["title"], c["url"])
        if kind and kind not in kinds and c.get("price") is not None:
            kinds.add(kind)
            out.append({"title": c["title"], "kind": kind, "price": c["price"], "currency": c.get("currency") or "USD",
                        "sku": c.get("sku"), "url": c["url"], "image_src": c.get("image_src"), "text": "",
                        "volume": c.get("volume") or [], "trilingual": False, "pack": pack_size(c["title"]),
                        "listed": True})
    if not out:
        raise ShopParseError(f"no greeting cards, planner, calendar or holiday cards listed on {page_url}")
    return out


# --------------------------------------------------------------------------- books (the books listings)
# The two stores' "Books" / "Libros" listings (Drupal Commerce, one .views-row per product: an article.product of
# type "book" — or "default" for a journal or an agenda — with its title link, price, SKU and picture). Every card
# becomes one item, in the store's own order; build_data → data/site/shop.json `books` (/shop/#books and the
# Missing Titles game, which shows each cover's ARTWORK — BookCovers — and asks for its title).

# An edition named in a store title — in parentheses ("(Softcover)", "(Large Print)", "(Hard cover)", "(Trilingual)")
# or after a spaced dash ("The Language of the Heart - International Convention Commemorative Edition").
EDITION_RES: tuple[tuple[str, re.Pattern], ...] = (
    ("large-print", re.compile(r"(?i)\blarge[\s-]*print\b|\bletra\s+grande\b")),
    ("hardcover", re.compile(r"(?i)\bhard[\s-]*(?:cover|back)\b|\b(?:tapa|pasta|cubierta)\s+dura\b")),
    ("softcover", re.compile(r"(?i)\bsoft[\s-]*(?:cover|back)\b|\bpaperback\b|\b(?:tapa|cubierta)\s+blanda\b|\br[úu]stica\b")),
    ("convention", re.compile(r"(?i)\bconvention\b|\bconvenci[óo]n\b")),
    ("trilingual", re.compile(r"(?i)\btriling(?:ual|[üu]e)\b")),
)
# Words in parentheses that are no edition and say nothing about the book ("(New Cover)"): left out of its titles.
NOISE_PAREN_RE = re.compile(r"(?i)^\s*(?:new\s+cover|nueva\s+(?:portada|cubierta)|new\s+edition|nueva\s+edici[óo]n)\s*$")
PAREN_RE = re.compile(r"\s*\(([^()]*)\)")
DASH_TAIL_RE = re.compile(r"\s+[-–—]\s+(.+)$")
# Little words a title writes in small letters after its first word (the stores write "Free On The Inside", "Un Día
# A La Vez", "Oración Y Meditación"; the covers and the books' own pages "Free on the Inside", "Un día a la vez").
SMALL_WORDS = {
    "en": {"a", "an", "the", "and", "or", "nor", "but", "of", "on", "in", "into", "to", "for", "at", "by", "with",
           "from", "as", "per"},
    "es": {"a", "al", "de", "del", "el", "la", "las", "los", "lo", "y", "e", "o", "u", "en", "con", "por", "para",
           "sin", "un", "una", "unos", "unas"},
}
PROPER_AFTER = re.compile(r"^(?:Viña|Vina|Grapevine)\b")       # "La Viña", "El Grapevine": names keep their capital


COVER_NAME_RE = re.compile(r"^[0-9a-f]{16}$")


def book_settings(cfg_name: str, c: dict) -> dict:
    """sources.<pub>.book_titles ({SKU: "short title"}: the title the Missing Titles game and the search show, when
    the rule below cuts one wrongly) and book_art ({SKU: {top: px, bottom: px, cover: name}} — the rows of the saved
    cover picture that hold the artwork, src/assets/cache/shop/books/<name>.webp, and that picture's <name> (the 16
    letters and digits before .webp: the rows are used on that picture only — a cover the store replaces is a new
    picture, and rows measured on the old one could show its title) —, or {SKU: "skip"}: no art for that book) → the
    checked settings {"book_titles": {SKU: text}, "book_art": {SKU: (top, bottom, name or "") | "skip"}}, SKUs in
    capitals. An entry in another form is left out with a warning (never fatal: the rule and the detector decide for
    that book)."""
    titles: dict[str, str] = {}
    art: dict[str, tuple[int, int, str] | str] = {}
    raw_t, raw_a = c.get("book_titles"), c.get("book_art")
    if isinstance(raw_t, dict):
        for k, v in raw_t.items():
            sku = clean_text(str(k or "")).upper()
            val = clean_text(v) if isinstance(v, str) else ""
            if sku and val:
                titles[sku] = val
            else:
                log.warning("sources.%s.book_titles: %r: %r is not a title — left out", cfg_name, k, v)
    elif raw_t not in (None, "", {}):
        log.warning("sources.%s.book_titles is not a list of SKU: title lines — left out", cfg_name)
    if isinstance(raw_a, dict):
        for k, v in raw_a.items():
            sku = clean_text(str(k or "")).upper()
            if sku and isinstance(v, str) and v.strip().lower() == "skip":
                art[sku] = "skip"
                continue
            try:
                top, bottom = int((v or {}).get("top", 0)), int((v or {})["bottom"])
                cover = clean_text(str((v or {}).get("cover") or "")).lower().removesuffix(".webp")
            except (AttributeError, KeyError, TypeError, ValueError):
                top = bottom = -1
                cover = ""
            if cover and not COVER_NAME_RE.match(cover):
                log.warning("sources.%s.book_art: %r: cover %r is not a saved cover's name (16 letters and digits, "
                            "as in src/assets/cache/shop/books/<name>.webp) — left out", cfg_name, k, cover)
            elif sku and 0 <= top < bottom:
                art[sku] = (top, bottom, cover)
            else:
                log.warning("sources.%s.book_art: %r: %r is not {top: …, bottom: …, cover: …} (rows of the saved "
                            "cover) or \"skip\" — left out", cfg_name, k, v)
    elif raw_a not in (None, "", {}):
        log.warning("sources.%s.book_art is not a list of SKU: {top, bottom} lines — left out", cfg_name)
    return {"book_titles": titles, "book_art": art}


def tidy_caps(title: str, lang: str) -> str:
    """The little words of a title (SMALL_WORDS) in small letters after its first word and never right after a ":"
    — "Free On The Inside" → "Free on the Inside", "Un Día A La Vez" → "Un Día a la Vez" —; "La Viña" and the like
    keep their capital. Only the case of whole little words changes: never a letter or another word."""
    small = SMALL_WORDS.get(lang, SMALL_WORDS["en"])
    words = title.split(" ")
    out: list[str] = []
    for i, w in enumerate(words):
        core = w.strip("¿¡\"“”'’(),.;!?")
        after_colon = i > 0 and out[-1].endswith((":", "—", "–", "-"))
        nxt = words[i + 1] if i + 1 < len(words) else ""
        if (i > 0 and not after_colon and core.lower() in small and core[:1].isupper() and core[1:] == core[1:].lower()
                and not PROPER_AFTER.match(nxt)):
            w = w.replace(core, core.lower(), 1)
        out.append(w)
    return " ".join(out)


def book_title_parts(title: str, lang: str = "en") -> tuple[str, str, str]:
    """A store title → (clean, short, edition).
      clean    the title without its edition words and noise ("(Softcover)", "(New Cover)", " - International
               Convention Commemorative Edition"), little words in small letters (tidy_caps) — the card's title;
      short    clean before its ":" — "The Next Frontier: Emotional Sobriety I & II" → "The Next Frontier",
               "Language of the Heart (Large Print)" → "Language of the Heart" (the game's and the search's title);
      edition  "" | "large-print" | "hardcover" | "softcover" | "convention" | "trilingual" (the first one named)."""
    t = clean_text(title)
    edition = ""

    def paren(m: re.Match) -> str:
        nonlocal edition
        ed = next((e for e, rx in EDITION_RES if rx.search(m[1])), "")
        if ed:
            edition = edition or ed
            return ""
        return "" if NOISE_PAREN_RE.match(m[1]) else m[0]
    clean = PAREN_RE.sub(paren, t).strip()
    m = DASH_TAIL_RE.search(clean)
    if m:
        ed = next((e for e, rx in EDITION_RES if rx.search(m[1])), "")
        if ed:
            edition = edition or ed
            clean = clean[:m.start()].strip()
    clean = tidy_caps(clean.rstrip(" ,;-–—"), lang) or t
    short = PAREN_RE.sub("", clean).strip()
    short = re.split(r"\s*:\s+", short, maxsplit=1)[0].strip(" ,;-–—") or clean
    return clean, short, edition


def book_type(title: str, product_type: str = "book") -> str:
    """"book" — or "set" (a "Book Set": several books in one product) or "other" (a journal, an agenda: the store's
    products of type "default" in the books listing)."""
    f = fold(title)
    if re.search(r"\bbook\s+set\b|\b(?:set|juego|paquete|coleccion)\s+de\s+libros\b", f):
        return "set"
    if (product_type and product_type != "book") or re.search(r"\bjournal\b|\bagenda\b|\bdiario\b|\bplanner\b|\bcalendar", f):
        return "other"
    return "book"


def parse_books(html: str, listing_url: str) -> tuple[list[dict], str | None]:
    """A books listing → ([{title, product_type, price, currency, sku, url, image_src}] in the store's order, the
    next page's URL or None). The picture keeps its full address (Drupal's ?itok= token: an image style may refuse
    the file without it); BookCovers names the saved file after the address WITHOUT it, so a new token never
    downloads the same cover again."""
    block = _content(_soup(html))
    cards: list[dict] = []
    for art in block.select("article.product"):
        a = art.select_one(".field--name-title a[href]") or art.select_one("h3 a[href], h2 a[href]")
        title = clean_text(a.get_text(" ")) if a else ""
        if not a or not title:
            continue
        # the book's own page: an https address on the listing's own store (www. or not), as parse_botm accepts a
        # product link — a scraped javascript: or off-site link never becomes a Buy button (/shop/#books)
        url = _no_query(_abs(listing_url, a["href"]) or "")
        if not _same_store(url, listing_url):
            continue
        ptype = next((c.split("--type-", 1)[1] for c in (art.get("class") or []) if c.startswith("product--type-")), "")
        price_el = art.select_one(".field--name-price .field__item, .field--name-price.field__item")
        sku_el = art.select_one(".field--name-sku .field__item, .field--name-sku.field__item")
        img = art.select_one(".image-region img[src]") or art.find("img", src=True)
        price_txt = price_el.get_text(" ") if price_el else ""
        cards.append({
            "title": title, "product_type": ptype or "book",
            "price": money(price_txt), "currency": money_currency(price_txt),
            "sku": clean_text(sku_el.get_text(" ")) if sku_el else None,
            "url": url,
            "image_src": _abs(listing_url, img["src"]) if img else None,
        })
    nxt = block.select_one(".pager__item--next a[href], a[rel='next'][href]")
    return cards, (_abs(listing_url, nxt["href"]) if nxt else None)


# --------------------------------------------------------------------------- images
class ImageCache:
    """Product images → ≤480 px WebP in src/assets/cache/shop/<hash>.webp (hash of the address
    without its query, so Drupal's changing ?itok= token does not download it again), each with its 256 px list
    copy <hash>.sm.webp next to it (instagram.save_small_copy: the home page shows them at 50 px; small_copies
    makes the copy of a picture saved before the copies existed, from the file — no request)."""

    QUALITY = 76
    MAX_BYTES = 10 * 1024 * 1024      # a picture bigger than this is not cached (read no further: body_capped)

    def __init__(self, http, budget: int = MAX_NEW_IMAGES, enabled: bool = True, folder: Path = CACHE_DIR):
        self.http, self.budget, self.enabled, self.folder = http, budget, enabled, folder
        self.downloaded = 0

    def path_for(self, url: str) -> tuple[Path, str]:
        name = f"{short_hash(_no_query(url), 16)}.webp"
        return self.folder / name, f"{SITE_CACHE}/{name}"

    def __call__(self, url: str | None) -> str | None:
        if not url:
            return None
        dest, site_path = self.path_for(url)
        if dest.exists():
            return site_path
        if not self.enabled or self.downloaded >= self.budget:
            return None
        try:
            from PIL import Image
        except Exception:
            return None
        self.downloaded += 1
        r = self.http.get(url, stream=True)
        data = None
        if r is not None and r.status_code == 200 and r.headers.get("Content-Type", "").startswith("image/"):
            data = body_capped(r, self.MAX_BYTES)           # read no further than the cap
        else:
            close_quietly(r)
        if data is None:
            log.info("image not cached: %s", url)
            return None
        try:
            im = Image.open(BytesIO(data))
            im = im.convert("RGBA" if (im.mode in ("RGBA", "LA", "P") and "transparency" in im.info) or im.mode in ("RGBA", "LA")
                            else "RGB")
            im.thumbnail((480, 720))
            self.folder.mkdir(parents=True, exist_ok=True)
            im.save(dest, "WEBP", quality=self.QUALITY, method=6)
        except Exception as e:
            log.info("image %s could not be converted: %s", url, e)
            dest.unlink(missing_ok=True)
            small_copy_path(dest).unlink(missing_ok=True)
            return None
        save_small_copy(im, dest, self.QUALITY)        # never fails the picture
        return site_path

    def small_copies(self, items: list[dict]) -> int:
        """The list copy of every cached picture these items show that has none yet, made from the file (no request;
        not with --no-images or --html-dir, which write no pictures). → how many were made."""
        if not self.enabled:
            return 0
        names = {img.rsplit("/", 1)[-1] for img in (it.get("image") for it in items)
                 if isinstance(img, str) and img.startswith(SITE_CACHE + "/") and img.endswith(".webp")
                 and "/" not in img[len(SITE_CACHE) + 1:]}
        return sum(1 for n in sorted(names) if ensure_small_copy(self.folder / n, self.QUALITY))


# --------------------------------------------------------------------------- book covers and their artwork
# The stores' covers are pictures of the whole cover — often a 600 × 600 "icon" whose transparent (or white) canvas
# holds the cover in the middle. Every one of these covers is artwork on top and a solid-colour band at the bottom
# with the title and subtitle in it. BookCovers keeps two files per cover in src/assets/cache/shop/books/ (committed,
# like the other shop pictures): <name>.webp, the whole cover without the canvas, at most COVER_WIDTH wide (/shop/),
# and <name>.art<ART_VERSION>.webp, a square crop of the ARTWORK alone, at most ART_SIZE px — never enlarged: a
# cover whose art is smaller keeps its own pixels (the page and the printed sheet scale it) — (the Missing Titles
# game: the title must never show in it). The art is made from the saved cover file — no request —, so a better
# detector (a new ART_VERSION) or the owner's book_art rows make every crop again by themselves on the next run;
# files no book points at any more are deleted (prune).
BOOKS_DIR = CACHE_DIR / "books"
SITE_BOOKS = f"{SITE_CACHE}/books"
ART_VERSION = 2          # bump when art_box changes: every crop is made again from the saved covers
#                          (2: review of round 40 — a crop is never enlarged to ART_SIZE)
COVER_WIDTH = 400
ART_SIZE = 360
# The title band (band_top). Each row's share of the band's colour (its middle 90 %; each channel within BAND_TOL
# of the bottom corners' colour) says what it is: a plain band row is nearly all of it; a row through the title or
# the subtitle is less (the letters: down to about a quarter for a line of small text); the art is almost none of
# it — unless its own colours come near the band's (pink flowers over a red band). Scanning up from the bottom, the
# band goes on through rows of text; it ends at BAND_RUN rows in a row with less than BAND_CLEAR of the colour (the
# art, or the light line that often parts the two), or at BAND_TEXT rows in a row under BAND_LOW (more than any
# line of text). Its top is the last row with at least BAND_LOW. It is trusted only when its first BAND_RUN rows are
# plain (≥ BAND_EDGE on average: a straight edge — not a tilted banner, not a cut through a title), the rows above
# it hold little of the colour (under BAND_ABOVE: the art, not more text), it is between BAND_MIN and BAND_MAX of
# the cover's height, and BAND_SOLID of its rows are plain (≥ 75 %).
BAND_TOL = 36
BAND_LOW = 0.45
BAND_CLEAR = 0.12
BAND_RUN = 0.012         # × the cover's height (at least 4 rows)
BAND_TEXT = 0.06         # × the cover's height
BAND_EDGE = 0.8
BAND_ABOVE = 0.2
BAND_MIN, BAND_MAX = 0.15, 0.60
BAND_SOLID = 0.25
ART_MARGIN = 0.012       # × the height left out between the art and the band (a light line often parts them)
ART_MIN = 0.35           # the art must be at least this share of the cover's height …
ART_MIN_PX = 160         # … and this many pixels


CANVAS_SLACK = 2          # px: a store "icon" canvas is square (600 × 600); a picture this close to square counts


def cover_image(im):
    """A store picture → the cover alone (RGB): the transparent canvas around it cut away (its alpha), else — on a
    square picture without transparency, the stores' 600 × 600 white "icon" canvas — the rows and columns at the
    edges that are all near-white; then at most COVER_WIDTH wide.

    The white canvas is cut ONLY when there is one (review of round 40): a picture whose transparent canvas was cut
    already, or a bare cover (not square: In Our Own Words at 376 × 576, A Rabbit Walks Into a Bar at 504 × 399), is
    the cover itself — its own white or pale art at an edge (a light sky, a white border) is part of it and stays."""
    from PIL import Image
    im.load()
    if im.mode == "P" or im.mode == "LA" or (im.mode != "RGBA" and "transparency" in im.info):
        im = im.convert("RGBA")
    cut = False
    if im.mode == "RGBA":
        alpha = im.getchannel("A")
        rgb = Image.new("RGB", im.size, (255, 255, 255))
        rgb.paste(im.convert("RGB"), mask=alpha)
        box = alpha.point(lambda v: 255 if v > 24 else 0).getbbox()
        if box:
            cut = box != (0, 0, im.width, im.height)
            rgb = rgb.crop(box)
    else:
        rgb = im.convert("RGB")
    if not cut and abs(rgb.width - rgb.height) <= CANVAS_SLACK:
        rgb = rgb.crop(_white_margins(rgb))
    if rgb.width > COVER_WIDTH:
        rgb = rgb.resize((COVER_WIDTH, max(1, round(rgb.height * COVER_WIDTH / rgb.width))), Image.Resampling.LANCZOS)
    return rgb


def _white_margins(rgb) -> tuple[int, int, int, int]:
    """The box inside the rows and columns at the picture's edges that are (almost) all near-white."""
    from PIL import Image
    w, h = rgb.size
    white = rgb.convert("L").point(lambda v: 255 if v >= 244 else 0)
    rows = list(white.resize((1, h), Image.Resampling.BOX).tobytes())
    cols = list(white.resize((w, 1), Image.Resampling.BOX).tobytes())
    full = 252
    top = next((y for y in range(h) if rows[y] < full), 0)
    bottom = next((y for y in range(h - 1, -1, -1) if rows[y] < full), h - 1) + 1
    left = next((x for x in range(w) if cols[x] < full), 0)
    right = next((x for x in range(w - 1, -1, -1) if cols[x] < full), w - 1) + 1
    if right - left < w * 0.4 or bottom - top < h * 0.4:      # nearly all white: leave the picture as it is
        return 0, 0, w, h
    return left, top, right, bottom


def _band_rows(rgb, colour: tuple[int, int, int]) -> list[float]:
    """For each row of the picture: the share (0–1) of its middle 90 % that is within BAND_TOL of `colour`."""
    from PIL import Image, ImageChops
    w, h = rgb.size
    strip = rgb.crop((int(w * 0.05), 0, max(int(w * 0.95), int(w * 0.05) + 1), h))
    r, g, b = ImageChops.difference(strip, Image.new("RGB", strip.size, colour)).split()
    near = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v <= BAND_TOL else 0)
    return [v / 255 for v in near.resize((1, h), Image.Resampling.BOX).tobytes()]


def band_top(rgb) -> tuple[int | None, str]:
    """The first row (from the top) of the cover's title band, or (None, why) when there is no clear one (see
    BAND_TOL …: the band's colour is the bottom corners' — they must agree —, the scan goes up through the title and
    subtitle and stops at the art; then the checks that keep the title out of the art)."""
    from PIL import ImageStat
    w, h = rgb.size
    if w < 120 or h < 160:
        return None, "the picture is too small"
    if h < w * 1.15:
        return None, "the picture is not a cover's shape (wider than a book)"

    def median(box) -> tuple[int, int, int]:
        return tuple(int(v) for v in ImageStat.Stat(rgb.crop(box)).median)    # type: ignore[return-value]
    y0, y1 = int(h * 0.90), int(h * 0.975)
    left = median((int(w * 0.03), y0, int(w * 0.12), y1))
    right = median((int(w * 0.88), y0, int(w * 0.97), y1))
    if max(abs(a - b) for a, b in zip(left, right)) > 24:
        return None, "the bottom corners are not one colour (no title band)"
    colour = tuple((a + b) // 2 for a, b in zip(left, right))
    rows = _band_rows(rgb, colour)                                              # type: ignore[arg-type]
    run = max(4, round(h * BAND_RUN))
    text = max(run + 1, round(h * BAND_TEXT))
    start = h - 1 - round(h * 0.01)
    top, clear, low, line = None, 0, 0, False
    for y in range(start, -1, -1):
        # A thin line of another colour (1–6 rows: the light line most of these covers draw between the art and the
        # band) right above a plain stretch of band, with no plain band right above it (a rule INSIDE the band has
        # some): the band's top edge, whatever colours the art above it has.
        if rows[y] <= 0.03 and y + 1 + run <= h and min(rows[y + 1:y + 1 + run]) >= BAND_EDGE:
            k = y
            while k > 0 and y - k < 5 and rows[k - 1] <= 0.03:
                k -= 1
            above = rows[max(0, k - 2 - run):max(0, k - 2)]
            if above and max(above) < 0.9:
                top, line = y + 1, True
                break
        if rows[y] >= BAND_LOW:
            top, clear, low = y, 0, 0
            continue
        low += 1
        clear = clear + 1 if rows[y] < BAND_CLEAR else 0
        if clear >= run or low >= text:
            break
    if top is None:
        return None, "no title band at the bottom"
    if not line:
        # (a one-row edge of the band's colour above a thin line: the band starts below the line)
        for _ in range(2 * run):
            if top + run >= h or min(rows[top:top + run]) >= BAND_LOW:
                break
            top += 1
    band = h - top
    if band < h * BAND_MIN:
        return None, f"the title band is too short ({band * 100 // h}% of the cover)"
    if band > h * BAND_MAX:
        return None, f"the title band is too tall ({band * 100 // h}% of the cover: the art may be the band's colour)"
    if not line:
        if sum(rows[top:top + run]) / run < BAND_EDGE:
            return None, "the title band's top edge is not straight and plain (a tilted banner? a title over the art?)"
        above = rows[max(0, top - run):top]
        if above and sum(above) / len(above) >= BAND_ABOVE:
            return None, "the rows above the title band are not clearly art (more text, or art of the band's colour)"
    solid = sum(1 for v in rows[top:] if v >= 0.75) / band
    if solid < BAND_SOLID:
        return None, "the title band is not one plain colour"
    return top, ""


def _square(w: int, top: int, bottom: int) -> tuple[int, int, int, int]:
    """The largest square in the full-width rows top–bottom, centred."""
    side = min(w, bottom - top)
    x0 = (w - side) // 2
    y0 = top + (bottom - top - side) // 2
    return x0, y0, x0 + side, y0 + side


def art_box(rgb, override: tuple | None = None) -> tuple[tuple[int, int, int, int] | None, str]:
    """The square of the cover (a cover_image) that holds its artwork alone → (box, note) or (None, why). `override`:
    the owner's rows (book_art {top, bottom}) — the square is centred in them."""
    w, h = rgb.size
    if override:
        top, bottom = max(0, override[0]), min(h, override[1])
        if bottom - top < 60 or w < 60:
            return None, "the rows book_art gives hold too little of the cover"
        return _square(w, top, bottom), "book_art"
    top, why = band_top(rgb)
    if top is None:
        return None, why
    bottom = top - max(3, round(h * ART_MARGIN))
    if bottom < h * ART_MIN or bottom < ART_MIN_PX:
        return None, "the art above the title band is too small"
    return _square(w, 0, bottom), ""


ART_SIG = 8               # the art's signature: its colours on an 8 × 8 grid


def art_signature(im) -> str:
    """A picture's colours on an ART_SIG × ART_SIG grid (each cell the mean of its pixels; RGB; hex, 384 characters).
    build_data compares two of them (the mean difference of the 192 values): the same artwork — the La Viña edition
    of a Grapevine book, cut to a slightly different square — stays within about 10 of 255; two different covers were
    never closer than 28 (the 48 art crops of November 30, 2026). A gradient hash (dHash) told them apart less well:
    the editions are scaled a little differently, which moves every edge."""
    from PIL import Image
    return im.convert("RGB").resize((ART_SIG, ART_SIG), Image.Resampling.BOX).tobytes().hex()


class BookCovers:
    """The books' pictures in src/assets/cache/shop/books/ (see above). cover(url) → the whole cover's site path (a
    new one is downloaded while the run's budget lasts; None until then — the next run tries again); art(cover,
    override) → {art, art_note, art_sig} from the saved cover file. `enabled=False` (--no-images, --html-dir, the
    tests): nothing is downloaded — covers already saved are used, and their art is still made (no request)."""

    QUALITY = 82
    MAX_BYTES = 10 * 1024 * 1024

    def __init__(self, http=None, budget: int = BOOK_IMAGES_PER_RUN, enabled: bool = True, folder: Path = BOOKS_DIR):
        self.http, self.budget, self.enabled, self.folder = http, budget, enabled, folder
        self.downloaded = 0
        self.wanted = 0                 # covers this run could not download (the budget): the next runs bring them

    def _name(self, url: str) -> str:
        return short_hash(_no_query(url), 16)

    def cover(self, url: str | None) -> str | None:
        if not url:
            return None
        name = f"{self._name(url)}.webp"
        dest = self.folder / name
        if dest.exists():
            return f"{SITE_BOOKS}/{name}"
        if not self.enabled or self.http is None:
            return None
        if self.downloaded >= self.budget:
            self.wanted += 1
            return None
        try:
            from PIL import Image
        except Exception:  # noqa: BLE001 — no Pillow: no pictures, the rest works
            return None
        self.downloaded += 1
        r = self.http.get(url, stream=True)
        data = None
        if r is not None and r.status_code == 200 and r.headers.get("Content-Type", "").startswith("image/"):
            data = body_capped(r, self.MAX_BYTES)
        else:
            close_quietly(r)
        if data is None:
            log.info("book cover not cached: %s", url)
            return None
        try:
            im = cover_image(Image.open(BytesIO(data)))
            self.folder.mkdir(parents=True, exist_ok=True)
            im.save(dest, "WEBP", quality=self.QUALITY, method=6)
        except Exception as e:  # noqa: BLE001 — one bad picture never stops the run
            log.info("book cover %s could not be converted: %s", url, e)
            dest.unlink(missing_ok=True)
            return None
        return f"{SITE_BOOKS}/{name}"

    def art(self, cover: str | None, override: tuple[int, int] | str | None = None) -> dict:
        """{"art": the art crop's site path or None, "art_note": why there is none (or "book_art": the owner's
        rows), "art_sig": art_signature of the crop or None}."""
        none = {"art": None, "art_sig": None}
        if override == "skip":
            return {**none, "art_note": "skip (book_art)"}
        if not cover or not cover.startswith(SITE_BOOKS + "/"):
            return {**none, "art_note": "no cover picture yet"}
        src = self.folder / cover.rsplit("/", 1)[-1]
        if not src.exists():
            return {**none, "art_note": "no cover picture yet"}
        stem = src.name.removesuffix(".webp")
        rows = override if isinstance(override, tuple) else None
        if rows and len(rows) > 2 and rows[2] and rows[2] != stem:
            # (review of round 40) the owner's rows were measured on another picture — the store replaced the cover:
            # used on this one they could cut through its title. No art until they are measured again.
            log.warning("book_art rows %s–%s were measured on cover %s, but this book's cover is now %s — not used: "
                        "measure the rows on the new picture (src/assets/cache/shop/books/%s.webp) and write its "
                        "name as cover", rows[0], rows[1], rows[2], stem, stem)
            return {**none, "art_note": f"book_art rows were made for another cover picture ({rows[2]}, now {stem})"}
        rows = rows[:2] if rows else None
        name = f"{stem}.art{ART_VERSION}" + (f"-{rows[0]}-{rows[1]}" if rows else "") + ".webp"
        dest = self.folder / name
        try:
            from PIL import Image
            if not dest.exists():
                with Image.open(src) as im:
                    rgb = im.convert("RGB")
                box, why = art_box(rgb, rows)
                if box is None:
                    return {**none, "art_note": why}
                crop = rgb.crop(box)
                if crop.width > ART_SIZE:       # (never enlarged: a smaller art keeps its own pixels)
                    crop = crop.resize((ART_SIZE, ART_SIZE), Image.Resampling.LANCZOS)
                crop.save(dest, "WEBP", quality=self.QUALITY, method=6)
            with Image.open(dest) as crop:
                sig = art_signature(crop)
        except Exception as e:  # noqa: BLE001 — a crop that cannot be made: no art for that book
            dest.unlink(missing_ok=True)
            return {**none, "art_note": f"the art could not be cut ({type(e).__name__})"}
        return {"art": f"{SITE_BOOKS}/{name}", "art_sig": sig, "art_note": "book_art" if rows else ""}

    def prune(self, items: list[dict]) -> int:
        """Delete the files in the books folder that no book item points at (its cover or its art: an old ART_VERSION's
        crop, a cover the store replaced, a book forgotten) → how many."""
        keep = set()
        for it in items:
            if not str(it.get("id") or "").startswith("book:"):
                continue
            for p in (it.get("image"), (it.get("extra") or {}).get("art")):
                if isinstance(p, str) and p.startswith(SITE_BOOKS + "/"):
                    keep.add(p.rsplit("/", 1)[-1])
        gone = 0
        for f in sorted(self.folder.glob("*.webp")) if self.folder.is_dir() else []:
            if f.name not in keep:
                f.unlink(missing_ok=True)
                gone += 1
        return gone


# --------------------------------------------------------------------------- collection
Fetch = Callable[[str], "str | None"]


def collect_botm(pub: str, s: dict, fetch: Fetch, images: Callable, today: date,
                 seen: dict[str, dict] | None = None) -> tuple[list[dict], dict | None]:
    """→ ([botm item] or [], product details for the bulk tiers or None). Raises on failure.
    `seen`: this store's blurb memory (botm_blurbs) — a blurb first seen with another book is not used."""
    html = fetch(s["botm"])
    if not html:
        raise ShopParseError(f"could not fetch {s['botm']}")
    offer = parse_botm(html, s["botm"], s["lang"], today)
    if offer is None:
        log.info("%s: no Book of the Month offer on %s", pub, s["botm"])
        return [], None
    phtml = fetch(offer["url"])
    if not phtml:
        raise ShopParseError(f"could not fetch the offer's product page {offer['url']}")
    prod = parse_product(phtml, offer["url"])
    if prod.get("price") is None:
        raise ShopParseError(f"no price on {offer['url']}")
    image_src = prod.get("image") or offer.get("page_image")
    blurb, from_product = offer.get("blurb") or "", False
    if blurb and seen is not None and not remember_blurb(seen, blurb, offer["url"], prod.get("sku")):
        log.warning("%s: the Book of the Month page shows the blurb of an earlier book (%s) — the product page's "
                    "own description is used", pub, seen[blurb_key(blurb)].get("url"))
        blurb = ""
    if not offer.get("blurb"):
        log.info("%s: the Book of the Month page has no text of its own — the product page's is used", pub)
    if not blurb:   # a leftover, or no text of its own on the page: whole sentences of the book's product page
        blurb = book_text(prod.get("paragraphs") or [], prod.get("name") or offer.get("title") or "") \
            or prod.get("description") or ""
        from_product = bool(blurb)
    extra = {
        "pub": pub, "page_url": s["botm"], "price": prod["price"],
        "sale_price": sale_price(prod["price"], offer["discount_pct"]), "discount_pct": offer["discount_pct"],
        "currency": prod.get("currency") or "USD", "sku": prod.get("sku"),
        "starts": offer.get("starts"), "ends": offer.get("ends"), "month": offer.get("month"),
        "month_label": offer.get("month_label"), "offer_text": offer.get("offer_text"),
        "product_name": prod.get("name"), "image_src": image_src,
        # the day these prices were read (Central): on and after an announced book price change
        # (config/site.yml price_changes) a price read before that day is not shown (build_data → shop.json)
        "read": today.isoformat(),
        # the summary is the product page's text: the page has no blurb, or its blurb belongs to an earlier book
        # (botm_blurbs)
        "blurb_from_product": from_product or None,
    }
    item = make_item(
        id=f"botm:{pub}", source=s["source"], kind="botm", url=offer["url"],
        title=offer.get("title") or prod.get("name") or "", summary=blurb,
        lang=s["lang"], date=offer.get("starts"), image=images(image_src), category="botm",
        extra={k: v for k, v in extra.items() if v not in (None, "")},
    )
    if not item["title"]:
        raise ShopParseError(f"Book of the Month on {s['botm']}: no title")
    return [item], prod


def collect_subscriptions(pub: str, s: dict, fetch: Fetch, images: Callable) -> tuple[list[dict], list[dict]]:
    """→ (plan items, listings [{pub, region, url}]). Raises when nothing could be read."""
    regions = dict(s["regions"])
    html = fetch(s["subscriptions"])
    if html:
        found = parse_categories(html, s["subscriptions"])
        if found:
            regions.update(found)
        else:
            log.warning("%s: no region links on %s — using config/site.yml", pub, s["subscriptions"])
    else:
        log.warning("%s: could not fetch %s — using config/site.yml", pub, s["subscriptions"])
    items, listings, failed = [], [], []
    for region in REGIONS:
        url = regions.get(region)
        if not url:
            continue
        listings.append({"pub": pub, "region": region, "url": url})
        plans, page, pages = [], url, 0
        while page and pages < MAX_LISTING_PAGES:
            h = fetch(page)
            pages += 1
            if not h:
                break
            got, page = parse_listing(h, page)
            plans += got
        if not plans or not any(p.get("price") is not None for p in plans):
            # no cards, or cards without one readable price (the store's markup changed): never publish
            # plans without prices — /shop/ would silently drop them all — keep this region's previous
            # plans (PartialFailure below) and report it
            failed.append(region)
            continue
        for pos, p in enumerate(plans):
            key = p.get("sku") or slugify(p["title"], 40)
            extra = {"pub": pub, "region": region, "listing_url": url, "type": p["type"],
                     "term_months": p["term_months"], "price": p["price"], "currency": p.get("currency") or "USD", "sku": p.get("sku"),
                     "volume": p["volume"], "position": pos, "image_src": p.get("image_src")}
            items.append(make_item(
                id=f"sub:{pub}:{region}:{key}", source=s["source"], kind="subscription", url=p["url"],
                title=p["title"], lang=s["lang"], image=images(p.get("image_src")), category="subscription",
                extra={k: v for k, v in extra.items() if v is not None},
            ))
    if failed:
        raise PartialFailure(items, listings, f"no plans with a price read for region(s) {', '.join(failed)}")
    return items, listings


class PartialFailure(ShopParseError):
    def __init__(self, items, listings, msg):
        super().__init__(msg)
        self.items, self.listings = items, listings


def collect_types(pub: str, plans: list[dict], fetch: Fetch) -> dict[str, dict]:
    """One product page per subscription type (US 1-year plan preferred) → {type: {text, lang, url}}."""
    out = {}
    for typ in TYPES:
        cands = [p for p in plans if (p.get("extra") or {}).get("type") == typ]
        cands.sort(key=lambda p: ((p["extra"].get("region") != "us"), p["extra"].get("term_months") != 12,
                                  p["extra"].get("position", 99)))
        if not cands:
            continue
        html = fetch(cands[0]["url"])
        if not html:
            continue
        try:
            d = parse_product(html, cands[0]["url"])
        except Exception as e:  # noqa: BLE001 — a description is optional
            log.info("%s %s: product page not understood: %s", pub, typ, e)
            continue
        text = short_description(d)
        if text:
            out[typ] = {"text": text, "lang": cands[0].get("lang"), "url": cands[0]["url"]}
    return out


def _page_key(url: str) -> str:
    """One spelling per store page, to tell whether a listing's card is a configured page: the host without
    "www.", the path without a trailing slash, no query."""
    p = urlsplit(url or "")
    return f"{p.netloc.lower().removeprefix('www.')}{p.path.rstrip('/').lower()}"


def collect_specialty(pub: str, s: dict, fetch: Fetch, images: Callable, prev_items: list[dict],
                      today: date | None = None) -> tuple[list[dict], list[str]]:
    """Every configured specialty page of one store → (items, errors).

    One item per kind (cards · planner · calendar · holiday). A product page gives its product with the details
    (description, pack size); a category listing then adds the first card of each kind that no product page gave
    — La Viña's greeting cards, planner and calendar, or this season's holiday cards if their product page has
    moved — and never a product whose own page is in the list (so it is never there twice). A kind named in
    `specialty_skip` is never added (and its previous item is dropped).
    A page that cannot be fetched or read keeps its previous items (matched by the page they were read from), as
    before; it is an error (ok=false, read again the next day) — unless it is a SEASONAL page (all its previous
    items are holiday cards, or its address says so) that is really GONE: not fetched at all (404 …) and not
    shown by any listing read in this run. A store that takes its holiday cards down after the season is not
    failing; one whose holiday page answers in a layout we no longer read, or is down while its listing still
    sells the cards at that address, is. A seasonal item that this run did not find anywhere (its page is gone,
    or the listing it came from no longer shows it) is kept as last read, marked `missing_since` (the first day
    it was missed); build_data leaves it off the site once that is SEASONAL_GRACE_DAYS old, and the next read
    that finds it again clears the mark."""
    pages = [p for p in (s.get("specialty") or []) if p]
    configured = {_page_key(p) for p in pages}
    skip = set(s.get("specialty_skip") or [])
    prev_mine = sorted((i for i in prev_items if i["id"].startswith(f"special:{pub}:")
                        and (i.get("extra") or {}).get("page_url") in pages),
                       key=lambda i: (i["extra"].get("position") if isinstance(i["extra"].get("position"), int) else 99))
    found: dict[str, list[dict]] = {}
    failed: dict[str, Exception] = {}
    for page in pages:
        try:
            html = fetch(page)
            if not html:
                raise PageNotFetched(f"could not fetch {page}")
            found[page] = parse_specialty(html, page)
        except Exception as e:  # noqa: BLE001 — one page never stops the others
            failed[page] = e

    items: list[dict] = []
    covered: set[str] = set()           # the four kinds this store already has in this run ("other" never counts)
    pos = 0

    def add(p: dict, page: str) -> None:
        nonlocal pos
        if p["kind"] in skip:           # the owner's off switch (sources.<pub>.specialty_skip)
            return
        key = p.get("sku") or slugify(p["title"], 40)
        extra = {"pub": pub, "type": p["kind"], "price": p["price"], "currency": p.get("currency") or "USD",
                 "sku": p.get("sku"), "volume": p.get("volume") or [], "trilingual": bool(p.get("trilingual")),
                 "pack": p.get("pack"), "page_url": page, "position": pos, "image_src": p.get("image_src")}
        pos += 1
        if p["kind"] in SPECIALTY_KINDS:
            covered.add(p["kind"])
        items.append(make_item(
            id=f"special:{pub}:{key}", source=s["source"], kind="specialty", url=p["url"], title=p["title"],
            summary=p.get("text") or "", lang=s["lang"], image=images(p.get("image_src")), category="specialty",
            extra={k: v for k, v in extra.items() if v not in (None, "")},
        ))

    for page in pages:                  # 1. products read on their own page
        for p in found.get(page, []):
            if not p.get("listed") and p["kind"] not in covered:
                add(p, page)
    for page in pages:                  # 2. a listing fills in the kinds still missing
        for p in found.get(page, []):
            if p.get("listed") and p["kind"] not in covered and _page_key(p["url"]) not in configured:
                add(p, page)

    # Which failed pages are seasonal ones that are really gone (out of season). A listing that still shows a
    # card at the page's address proves the product is on sale, so that page failing is a real failure — the
    # listing's card does not stand in for it (step 2 never adds a configured address), and nobody would hear
    # of it before build_data dropped the card mid-season.
    def page_kinds(page: str) -> set:
        return {(i.get("extra") or {}).get("type") for i in prev_mine if i["extra"].get("page_url") == page} \
            or {specialty_kind("", page)}
    listed_at = {_page_key(p["url"]) for ps in found.values() for p in ps if p.get("listed")}
    gone = {page for page, e in failed.items() if isinstance(e, PageNotFetched)
            and page_kinds(page) <= set(SEASONAL_KINDS) and _page_key(page) not in listed_at}

    # 3. previous items: a page that failed keeps its items (as before); a seasonal item nobody showed is kept
    #    as out of season. A kind read fresh from another page in this run wins over an old item.
    errors: list[str] = []
    for page, e in failed.items():
        if page in gone:
            log.info("%s specialty %s: %s — out of season (a seasonal page that is gone and that no listing "
                     "shows: not an error; its last good item, if any, is kept)", pub, page, e)
        elif page_kinds(page) <= skip:
            log.info("%s specialty %s: %s — not shown anyway (specialty_skip)", pub, page, e)
        else:
            errors.append(f"{pub} specialty: {e}")
            log.warning("%s specialty %s: %s — keeping the previous items", pub, page, e)
    for it in prev_mine:
        ex = it.get("extra") or {}
        kind, page = ex.get("type"), ex.get("page_url")
        if kind in covered or kind in skip:
            continue
        if kind in SEASONAL_KINDS and (page in gone or page not in failed):
            # out of season: its own page is gone, or the listing it came from was read and no longer shows it
            since = ex.get("missing_since") or (today or date.today()).isoformat()
            items.append({**it, "extra": {**ex, "missing_since": since}})
            log.info("%s specialty: %s not shown by the store — kept as last read, missing since %s",
                     pub, it["id"], since)
        elif page in failed:            # its page failed (an error above): kept as it was, never marked
            items.append(it)
        else:
            continue
        if kind in SPECIALTY_KINDS:
            covered.add(kind)
    return items, errors


class NoBookCovers:
    """BookCovers that has no pictures (collect's default — the tests, a run without a cover cache)."""
    downloaded = wanted = 0

    def cover(self, url: str | None) -> str | None:
        return None

    def art(self, cover: str | None, override=None) -> dict:
        return {"art": None, "art_sig": None, "art_note": "skip (book_art)" if override == "skip" else "no cover picture yet"}


def store_order(listed: list[str], prev_mine: list[dict]) -> list[str]:
    """The order the site shows one store's books in (extra.position), from this read's order (`listed`, the ids in
    the store's order) and the previous run's items. The store's own order is not stable from one read to the next
    (two books of the same weight trade places: GV45 and GV49 on November 30, 2026), and every change of order is a
    new /shop/ page (its lastmod, an IndexNow ping, a books[] diff). So the previous order is kept unless:
      * there is none (the first read) or this read has it already;
      * this read's order is the one the previous read found too (extra.store_position: two reads in a row agree)
        AND it is more than neighbours trading places (the same books, each at most one place away: a tie the store
        breaks either way, never adopted).
    A book the previous order does not have goes right after the book before it in this read (the first: on top)."""
    def ordered(key: str, listed_only: bool) -> list[str]:
        rows = []
        for it in prev_mine:
            ex = it.get("extra") or {}
            if listed_only and ex.get("missing_since"):
                continue
            p = ex.get(key, ex.get("position"))
            if isinstance(p, int) and not isinstance(p, bool):
                rows.append((p, it["id"]))
        return [i for _p, i in sorted(rows)]
    here = set(listed)
    adopted = [i for i in ordered("position", False) if i in here]
    if not adopted or adopted == listed:
        return list(listed)
    at = {iid: n for n, iid in enumerate(adopted)}
    swaps = len(adopted) == len(listed) and all(abs(at[iid] - n) <= 1 for n, iid in enumerate(listed))
    if listed == ordered("store_position", True) and not swaps:
        return list(listed)
    out = list(adopted)
    for n, iid in enumerate(listed):
        if iid in at:
            continue
        before = next((listed[k] for k in range(n - 1, -1, -1) if listed[k] in out), None)
        out.insert(out.index(before) + 1 if before else 0, iid)
    return out


def collect_books(pub: str, s: dict, fetch: Fetch, covers, prev_items: list[dict],
                  today: date) -> tuple[list[dict], list[str]]:
    """One store's books listing (sources.<pub>.books; its pager followed, at most BOOK_LISTING_PAGES) → (items,
    errors). Every card → book:<pub>:<SKU> with its place (extra.position: store_order — the store's order, kept
    steady; extra.store_position: its place on this read), its type (book_type), edition and titles
    (book_title_parts; sources.<pub>.book_titles gives a short title by SKU), price, the day it was read (extra.read —
    an announced book price change: build_data), its cover (covers.cover) and its art crop (covers.art;
    sources.<pub>.book_art: rows by SKU, or "skip").

    A listing that cannot be fetched — or answers without one book, without one book with a price or without one
    book with a SKU (the store's layout changed: the ids, the Book of the Month's chip and the price memory are by
    SKU), or with more pages than BOOK_LISTING_PAGES (the rest would look dropped) — is an error: this store's
    previous books are kept as they were (ok=false → /status/). One card without its SKU takes the SKU of the
    previous item with its product address (one book, never twice), else an id from its title. A book the listing
    no longer shows keeps its last good item, marked `missing_since` (the first day it was missed); build_data
    leaves it off the site after SHOP_SEASONAL_GRACE_DAYS, this file forgets it after BOOK_FORGET_DAYS; the next
    read that finds it again clears the mark. `books: false` in the settings: no books for that store."""
    prev_mine = [i for i in prev_items if str(i.get("id") or "").startswith(f"book:{pub}:")]
    url = s.get("books")
    if not url:
        return [], []
    cards: list[dict] = []
    try:
        page, pages = url, 0
        while page and pages < BOOK_LISTING_PAGES:
            html = fetch(page)
            pages += 1
            if not html:
                raise PageNotFetched(f"could not fetch {page}")
            got, page = parse_books(html, page)
            cards += got
        if page:
            raise ShopParseError(f"the books listing {url} has more than {BOOK_LISTING_PAGES} pages (the rest would "
                                 f"look dropped)")
        if not cards:
            raise ShopParseError(f"no book on {url} (the page answered: its layout may have changed)")
        if not any(c.get("price") is not None for c in cards):
            raise ShopParseError(f"no book with a readable price on {url}")
        if not any(c.get("sku") for c in cards):
            raise ShopParseError(f"no book with a SKU on {url} (the page answered: its layout may have changed)")
    except Exception as e:  # noqa: BLE001 — one store never stops the other
        log.warning("%s books: %s — keeping the previous books", pub, e)
        return prev_mine, [f"{pub} books: {e}"]
    titles, arts = s.get("book_titles") or {}, s.get("book_art") or {}
    # a card without its SKU: the previous item with the same product address gives it (the same book, never twice)
    by_url: dict[str, str] = {}
    for it in prev_mine:
        if it.get("url") and (it.get("extra") or {}).get("sku"):
            by_url.setdefault(it["url"], str(it["extra"]["sku"]))
    rows: list[tuple[str, dict]] = []
    seen: set[str] = set()
    for c in cards:
        if not c.get("sku") and by_url.get(c["url"]):
            log.info("%s books: %s has no SKU on the listing — the one it had (%s) is kept", pub, c["title"],
                     by_url[c["url"]])
            c = {**c, "sku": by_url[c["url"]]}
        iid = f"book:{pub}:{c.get('sku') or slugify(c['title'], 40)}"
        if iid in seen:                 # the same product twice on one listing: its first place counts
            continue
        seen.add(iid)
        rows.append((iid, c))
    place = {iid: n for n, iid in enumerate(store_order([iid for iid, _c in rows], prev_mine))}
    items: list[dict] = []
    for read_at, (iid, c) in enumerate(rows):
        clean, short, edition = book_title_parts(c["title"], s["lang"])
        sku = (c.get("sku") or "").upper()
        cover = covers.cover(c.get("image_src"))
        art = covers.art(cover, arts.get(sku))
        if not art["art"] and art["art_note"] not in ("no cover picture yet", "skip (book_art)") \
                and book_type(c["title"], c["product_type"]) == "book":
            log.info("%s book %s (%s): no art crop — %s; left out of the Missing Titles game (sources.%s.book_art "
                     "can give its rows)", pub, sku or iid, c["title"], art["art_note"], PUBS[pub]["cfg"])
        extra = {"pub": pub, "type": book_type(c["title"], c["product_type"]), "edition": edition,
                 "short": titles.get(sku) or short, "title_clean": clean, "price": c.get("price"),
                 "currency": c.get("currency") or "USD", "sku": c.get("sku"), "position": place[iid],
                 "store_position": read_at, "listing_url": url, "image_src": c.get("image_src"),
                 "read": today.isoformat(), **art}
        items.append(make_item(
            id=iid, source=s["source"], kind="book", url=c["url"], title=c["title"], lang=s["lang"], image=cover,
            category="book", extra={k: v for k, v in extra.items() if v not in (None, "")}))
    items.sort(key=lambda i: i["extra"]["position"])
    for it in prev_mine:                # 3. a book the store no longer lists: kept as last read, for a while
        if it["id"] in seen:
            continue
        ex = it.get("extra") or {}
        since = ex.get("missing_since") or today.isoformat()
        try:
            age = (today - date.fromisoformat(str(since)[:10])).days
        except ValueError:
            since, age = today.isoformat(), 0
        if age > BOOK_FORGET_DAYS:
            log.info("%s books: %s has not been listed since %s — forgotten", pub, it["id"], since)
            continue
        items.append({**it, "extra": {**ex, "missing_since": since}})
        log.info("%s books: %s is not on the listing — kept as last read, missing since %s", pub, it["id"], since)
    return items, []


def collect_all_books(st: dict[str, dict], fetch: Fetch, covers, prev_items: list[dict],
                      today: date) -> tuple[list[dict], list[str], dict]:
    """Both stores' books (collect_books) → (items, errors, stats: books — listed today —, books_missing,
    books_without_art — books (type "book") with no art crop —, book_covers_waiting — covers the budget left for the
    next runs)."""
    items: list[dict] = []
    errors: list[str] = []
    for pub, s in st.items():
        got, errs = collect_books(pub, s, fetch, covers, prev_items, today)
        items += got
        errors += errs
    stats: dict = {"books": sum(1 for i in items if not (i.get("extra") or {}).get("missing_since"))}
    missing = [i["id"] for i in items if (i.get("extra") or {}).get("missing_since")]
    no_art = [i["id"] for i in items if (i.get("extra") or {}).get("type") == "book" and not i["extra"].get("art")]
    if missing:
        stats["books_missing"] = missing
    if no_art:
        stats["books_without_art"] = no_art
    if getattr(covers, "wanted", 0):
        stats["book_covers_waiting"] = covers.wanted
    return items, errors, stats


def collect(fetch: Fetch, images: Callable, prev: dict, today: date, cfg: dict | None = None,
            refresh_types: bool = False, refresh_specialty: bool = False, covers=None) -> dict:
    """Everything one run finds → {"items", "errors", "bulk_discounts", "types", "listings", "types_checked",
    "specialty_checked", "stats"}. Parts that failed keep their previous items (prev = the previous raw envelope).
    `covers`: the book pictures (BookCovers; NoBookCovers by default)."""
    st = settings(cfg)
    prev_items = [i for i in prev.get("items", []) if isinstance(i, dict) and i.get("id")]
    items: list[dict] = []
    errors: list[str] = []
    products: dict[str, dict] = {}
    listings: list[dict] = []
    stats: dict = {}

    def keep_prev(prefix: str) -> None:
        items.extend(i for i in prev_items if i["id"].startswith(prefix))

    blurbs = botm_blurbs(prev)
    for pub, s in st.items():
        try:
            got, prod = collect_botm(pub, s, fetch, images, today, blurbs.setdefault(pub, {}))
            items += got
            if prod:
                products[pub] = prod
        except Exception as e:  # noqa: BLE001 — one part never stops the others
            errors.append(f"{pub} book of the month: {e}")
            log.warning("%s book of the month: %s — keeping the previous offer", pub, e)
            keep_prev(f"botm:{pub}")
    for pub, s in st.items():
        try:
            got, ls = collect_subscriptions(pub, s, fetch, images)
            items += got
            listings += ls
        except PartialFailure as e:
            errors.append(f"{pub} subscriptions: {e}")
            items += e.items
            listings += e.listings
            done = {(i["extra"]["region"]) for i in e.items}
            items.extend(i for i in prev_items if i["id"].startswith(f"sub:{pub}:")
                         and (i.get("extra") or {}).get("region") not in done)
        except Exception as e:  # noqa: BLE001
            errors.append(f"{pub} subscriptions: {e}")
            log.warning("%s subscriptions: %s — keeping the previous plans", pub, e)
            keep_prev(f"sub:{pub}:")
            listings += [x for x in (prev.get("listings") or []) if isinstance(x, dict) and x.get("pub") == pub]

    # Bulk-book discounts: printed on every book's product page (GV first, LV as a fallback).
    bulk = dict(prev.get("bulk_discounts") or {})
    for pub in ("gv", "lv"):
        prod = products.get(pub)
        if prod and prod.get("tiers") and not bulk.get("_fresh"):
            bulk.update({"source_url": prod["url"], "tiers": prod["tiers"], "_fresh": True})
    notes = dict(bulk.get("note") or {})
    for pub, lang in (("gv", "en"), ("lv", "es")):
        if (products.get(pub) or {}).get("tiers_note"):
            notes[lang] = products[pub]["tiers_note"]
    if notes:
        bulk["note"] = notes
    bulk.pop("_fresh", None)

    # Type descriptions: monthly (or --refresh-types), from one product page per type.
    types = {k: v for k, v in (prev.get("types") or {}).items() if isinstance(v, dict)}
    checked = parse_iso(prev.get("types_checked"))
    due = refresh_types or checked is None or datetime.now(timezone.utc) - checked > timedelta(days=TYPES_REFRESH_DAYS)
    types_checked = prev.get("types_checked")
    if due:
        all_ok = True
        for pub in st:
            plans = [i for i in items if i.get("kind") == "subscription" and i["id"].startswith(f"sub:{pub}:")]
            if plans:
                got = collect_types(pub, plans, fetch)
                if got:
                    types[pub] = {**(types.get(pub) or {}), **got}
                else:
                    all_ok = False
        # Stamped only when every publication's descriptions were read; else tomorrow's run tries again.
        if all_ok:
            types_checked = now_iso()

    # Specialty items (cards, planner, calendar, holiday cards): weekly (or --refresh-specialty). In between, the
    # previous items are kept as they are — an image the download budget skipped is tried again on those days.
    prev_special = [i for i in prev_items if i["id"].startswith("special:")]
    s_checked = parse_iso(prev.get("specialty_checked"))
    s_due = refresh_specialty or s_checked is None or \
        datetime.now(timezone.utc) - s_checked > timedelta(days=SPECIALTY_REFRESH_DAYS)
    specialty_checked = prev.get("specialty_checked")
    if s_due:
        s_errors: list[str] = []
        for pub, s in st.items():
            got, errs = collect_specialty(pub, s, fetch, images, prev_special, today)
            items += got
            s_errors += errs
        errors += s_errors
        # stamped only when every page was read (a seasonal page out of season counts as read); else the
        # next run tries again
        if not s_errors:
            specialty_checked = now_iso()
    else:
        for it in prev_special:
            src = (it.get("extra") or {}).get("image_src")
            items.append({**it, "image": it.get("image") or images(src)} if src and not it.get("image") else it)

    # Books: daily, each store's listing on its own (collect_books)
    b_items, b_errors, b_stats = collect_all_books(st, fetch, covers or NoBookCovers(), prev_items, today)
    items += b_items
    errors += b_errors

    stats.update({"botm": sum(1 for i in items if i.get("kind") == "botm"),
                  "plans": sum(1 for i in items if i.get("kind") == "subscription"),
                  "specialty": sum(1 for i in items if i.get("kind") == "specialty"),
                  "types_refreshed": bool(due), "specialty_refreshed": bool(s_due), **b_stats})
    # The seasonal items kept as last read (out of season), on EVERY run: save_raw rewrites the stats each day, and
    # the items keep their mark between the weekly reads (→ status.json sources[].stats; not shown on /status/).
    out_of_season = [i["id"] for i in items
                     if i.get("kind") == "specialty" and (i.get("extra") or {}).get("missing_since")]
    if out_of_season:
        stats["specialty_out_of_season"] = out_of_season
    return {"items": items, "errors": errors, "bulk_discounts": bulk, "types": types,
            "listings": listings, "types_checked": types_checked, "specialty_checked": specialty_checked,
            "botm_blurbs": {pub: d for pub, d in blurbs.items() if d}, "stats": stats}


def keep_known_images(items: list[dict], prev_items: list[dict]) -> None:
    """An item whose image was not cached this run (download budget, a failed download) keeps its
    previous cached image when the source image is the same."""
    by_id = {i.get("id"): i for i in prev_items}
    for it in items:
        p = by_id.get(it["id"])
        if not it.get("image") and p and p.get("image") and \
                (p.get("extra") or {}).get("image_src") == (it.get("extra") or {}).get("image_src"):
            it["image"] = p["image"]


def price_memory(items: list[dict], prev: dict, cfg: dict | None, today: date) -> dict:
    """The envelope's `price_memory` (scripts/sync/price_changes.py remember): for each price change AA Grapevine
    announced (config/site.yml price_changes), the 1-year prices it affects — and, when it changes the book prices,
    the Book of the Month's — as this read found them, until the day before it takes effect (every price read in
    its last 45 days, a short sale's too; a plan or book this read did not find keeps what it had); from that day on
    the prices read before it are kept as they were. build_data compares a later read with them: one of those
    prices = the store's page is not updated yet (the announced price is shown; a book's prices are not); anything
    else = the store wins. A mistake in the settings
    only leaves the memory as it was."""
    try:
        changes, _ = PC.specs(cfg if cfg is not None else load_config())
        priced = [i for i in items if i.get("kind") in ("subscription", "botm", "book")]
        return PC.remember(priced, prev.get("price_memory"), changes, today)
    except Exception as e:  # noqa: BLE001 — the memory never stops the store read
        log.warning("price memory not updated (%s: %s) — kept as it was", type(e).__name__, e)
        return prev.get("price_memory") if isinstance(prev.get("price_memory"), dict) else {}


# --------------------------------------------------------------------------- main
def _file_key(url: str) -> str:
    p = urlsplit(url)
    return slugify(f"{p.netloc}{p.path}", 120) + ".html"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="print a summary, do not write data/raw")
    ap.add_argument("--no-images", action="store_true", help="do not download product images")
    ap.add_argument("--refresh-types", action="store_true", help="re-read the subscription type descriptions now")
    ap.add_argument("--refresh-specialty", action="store_true",
                    help="re-read the specialty items (cards, planner, calendar, holiday cards) now")
    ap.add_argument("--books-only", action="store_true",
                    help="read only the two books listings (the rest of data/raw/shop.json stays as it is)")
    ap.add_argument("--all-book-images", action="store_true",
                    help=f"no cap on new book covers this run (default {BOOK_IMAGES_PER_RUN}; the polite delay stays)")
    ap.add_argument("--html-dir", help="read saved pages from this folder instead of fetching (testing)")
    ap.add_argument("--save-html", help="also save every fetched page into this folder (fixtures)")
    args = ap.parse_args(argv)

    prev = load_raw(SOURCE)
    http = shared_session()
    before = http.requests_made

    def fetch(url: str) -> str | None:
        if args.html_dir:
            p = Path(args.html_dir) / _file_key(url)
            return p.read_text(encoding="utf-8") if p.exists() else None
        html = http.get_text(url)
        if html and args.save_html:
            Path(args.save_html).mkdir(parents=True, exist_ok=True)
            (Path(args.save_html) / _file_key(url)).write_text(html, encoding="utf-8")
        return html

    images = ImageCache(http, enabled=not (args.no_images or args.html_dir))
    # book covers: downloaded only in a real read; saved ones (and their art) are used with --html-dir too
    covers = BookCovers(http, budget=10 ** 6 if args.all_book_images else BOOK_IMAGES_PER_RUN,
                        enabled=not (args.no_images or args.html_dir))
    try:
        tz = ZoneInfo((load_config().get("site") or {}).get("timezone") or "America/Chicago")
    except Exception:  # noqa: BLE001
        tz = ZoneInfo("America/Chicago")
    today = datetime.now(tz).date()
    if args.books_only:
        res = books_only(prev, fetch, covers, today)
    else:
        res = collect(fetch, images, prev, today, refresh_types=args.refresh_types,
                      refresh_specialty=args.refresh_specialty, covers=covers)
    keep_known_images(res["items"], prev.get("items") or [])
    # the clock AFTER the reads: a run that started before midnight never files a price read after it as "before"
    memory = price_memory(res["items"], prev, load_config(), datetime.now(tz).date())
    stats = {**res["stats"], "requests": http.requests_made - before,
             "images_downloaded": images.downloaded + covers.downloaded}
    if res["errors"]:
        stats["problems"] = res["errors"]
    if args.dry_run:
        print(json.dumps({**res, "stats": stats, "price_memory": memory}, ensure_ascii=False, indent=1))
        return
    merged, _ = merge_items(prev.get("items") or [], res["items"], drop_missing=True, authoritative=True)
    made = images.small_copies(merged)     # pictures kept from earlier runs never pass through the download again
    if made:
        log.info("made %d small list copies of earlier pictures", made)
    if not args.no_images:                  # the book pictures no book points at any more (BookCovers.prune)
        gone = covers.prune(merged)
        if gone:
            log.info("deleted %d book picture(s) no book uses any more", gone)
    ok = not res["errors"]
    error = "; ".join(res["errors"])[:300] if not ok else None
    if args.books_only and prev.get("ok") is False:
        # (only the books were read: the other parts' last result stands — a failed one is not made good by this)
        ok, error = False, "; ".join(e for e in (prev.get("error"), error) if e)[:300] or None
    save_raw(SOURCE, merged, ok=ok, error=error, stats=stats,
             extra={"bulk_discounts": res["bulk_discounts"], "types": res["types"], "listings": res["listings"],
                    "types_checked": res["types_checked"], "specialty_checked": res["specialty_checked"],
                    "price_memory": memory, "botm_blurbs": res["botm_blurbs"]})
    log.info("shop: %d offer(s), %d subscription plan(s), %d specialty item(s), %d book(s), %d request(s), %d image(s)%s",
             stats.get("botm", 0), stats.get("plans", 0), stats.get("specialty", 0), stats.get("books", 0),
             stats["requests"], images.downloaded + covers.downloaded,
             f" — problems: {res['errors']}" if res["errors"] else "")


def books_only(prev: dict, fetch: Fetch, covers, today: date, cfg: dict | None = None) -> dict:
    """--books-only: the two books listings read, every other item and envelope key kept as the last run left them
    (collect's result, for main)."""
    prev_items = [i for i in prev.get("items", []) if isinstance(i, dict) and i.get("id")]
    b_items, errors, b_stats = collect_all_books(settings(cfg), fetch, covers, prev_items, today)
    old = prev.get("stats") if isinstance(prev.get("stats"), dict) else {}
    stats = {k: v for k, v in old.items() if k in ("botm", "plans", "specialty", "types_refreshed",
                                                    "specialty_refreshed", "specialty_out_of_season")}
    return {"items": [i for i in prev_items if not i["id"].startswith("book:")] + b_items, "errors": errors,
            "bulk_discounts": prev.get("bulk_discounts") or {}, "types": prev.get("types") or {},
            "listings": prev.get("listings") or [], "types_checked": prev.get("types_checked"),
            "specialty_checked": prev.get("specialty_checked"), "botm_blurbs": prev.get("botm_blurbs") or {},
            "stats": {**stats, **b_stats}}


if __name__ == "__main__":
    raise SystemExit(run_module(SOURCE, main))
