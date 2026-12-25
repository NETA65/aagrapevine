"""The app's install screenshots — the pictures Chrome's richer install sheet shows (the web manifest's `screenshots`,
src/pages/manifest.11ty.js: app-screenshot-<lang>-narrow.webp, a phone's, 1080 × 1920, and app-screenshot-<lang>-wide.webp,
a computer's, 1920 × 1080). Made from a built site on this computer, never by a workflow:

    PATH_PREFIX=/ npx @11ty/eleventy --output=_site            (a build of today's site)
    python -m scripts.ops.app_screenshots _site                (→ src/assets/img/app-screenshot-{en,es}-narrow.webp)
    python -m scripts.ops.app_screenshots _site --wide         (→ …-wide.webp: GVR / RLV 101, /orientation/)

Each language's Home page opens in the browser that is there (Google Chrome, else Microsoft Edge: scripts/ops/
site_browser.py — it reaches no other site, so no outside picture or player shows) as a phone does: 360 × 640 CSS
pixels at 3 device pixels each (the manifest's 1080 × 1920), the light theme, reduced motion (the hero's art is one
still picture), Central time, the page language's locale. Its clock is stopped at a set moment (Playwright's
page.clock): 13 days and 6 hours before the next committee meeting the page names (its card's data-start), so the
card shows that meeting — where it meets (config/site.yml meeting.platform, "Google Meet") — and a tidy countdown;
--at sets another moment. It is the top of Home as a visitor sees it, but for one line: no member's name or face is on it,
so the guest speaker's line of the meeting's card (home.js names the speaker) is hidden — since round 56: every meeting
of 2027 has one — and the script stops (exit 1) should a name show all the same. The pictures are WebP (quality 82).

The wide screenshots (since round 56 made here too) show GVR / RLV 101 on a 1920 × 1080 screen, in the same way; no
meeting is on them. tests/test_pwa_install.py checks every screenshot the manifest names is there at the size it declares.
Needs Playwright and Pillow (scripts/ops/requirements-browser.txt) and Node.js (the site server).
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import io
import re
import sys
from pathlib import Path

from scripts.ops.site_browser import SiteServer, launch

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "src" / "assets" / "img"
WIDTH, HEIGHT, SCALE = 360, 640, 3            # → 1080 × 1920, the manifest's "narrow" size
BEFORE = dt.timedelta(days=13, hours=6)        # the clock: this long before the next committee meeting
WIDE = (1920, 1080)                            # the manifest's "wide" size, 1 device pixel each
QUALITY = 82
CARD_START = re.compile(r'x-data="homeMeeting" data-rule="[^"]*" data-start="([^"]+)"')


def meeting_start(site: Path) -> dt.datetime | None:
    """The next committee meeting the built Home names (its card's data-start), or None."""
    try:
        page = (site / "index.html").read_text(encoding="utf-8")
    except OSError:
        return None
    m = CARD_START.search(page)
    if not m:
        return None
    try:
        return dt.datetime.fromisoformat(html.unescape(m.group(1)).replace("Z", "+00:00"))
    except ValueError:
        return None


def shoot(site: Path, at: dt.datetime, out: Path, langs=("en", "es")) -> list[Path]:
    """Home in each language at `at` → out/app-screenshot-<lang>-narrow.webp (1080 × 1920)."""
    from PIL import Image
    from playwright.sync_api import sync_playwright

    made: list[Path] = []
    with SiteServer(site) as server, sync_playwright() as pw:
        browser, _channel = launch(pw)
        try:
            for lang in langs:
                ctx = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=SCALE,
                                          is_mobile=True, has_touch=True, color_scheme="light", reduced_motion="reduce",
                                          timezone_id="America/Chicago", locale="es-US" if lang == "es" else "en-US",
                                          service_workers="block")
                try:
                    # a first visit in the light theme, the site's own default settings
                    ctx.add_init_script("try { localStorage.setItem('gvlv-theme', 'light'); } catch (e) {}")
                    page = ctx.new_page()
                    page.clock.install(time=at - dt.timedelta(seconds=5))
                    page.goto(server.address("es/" if lang == "es" else ""), wait_until="load", timeout=60_000)
                    page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
                    page.clock.pause_at(at)
                    page.wait_for_timeout(1200)
                    # no member's name: a guest speaker's line in the meeting card (home.js) must not be in the picture
                    page.add_style_tag(content='.home-meet p:has([x-text="speakerLine"]) { display: none !important; }')
                    named = page.evaluate("""() => [...document.querySelectorAll('.home-meet [x-text="speakerLine"]')]
                      .some((el) => { const r = el.getBoundingClientRect(); return r.height > 0 && r.top < innerHeight && el.textContent.trim(); })""")
                    if named:
                        raise SystemExit(f"{lang}: the meeting card names a guest speaker at {at.isoformat()} — its "
                                         "line is no longer where this script hides it")
                    png = page.screenshot(type="png")
                finally:
                    ctx.close()
                img = Image.open(io.BytesIO(png)).convert("RGB")
                if img.size != (WIDTH * SCALE, HEIGHT * SCALE):
                    raise SystemExit(f"{lang}: the picture is {img.size[0]} × {img.size[1]}, not {WIDTH * SCALE} × {HEIGHT * SCALE}")
                path = out / f"app-screenshot-{lang}-narrow.webp"
                img.save(path, "WEBP", quality=QUALITY, method=6)
                made.append(path)
        finally:
            browser.close()
    return made


def shoot_wide(site: Path, at: dt.datetime, out: Path, langs=("en", "es")) -> list[Path]:
    """GVR / RLV 101 in each language on a computer → out/app-screenshot-<lang>-wide.webp (1920 × 1080)."""
    from PIL import Image
    from playwright.sync_api import sync_playwright

    made: list[Path] = []
    with SiteServer(site) as server, sync_playwright() as pw:
        browser, _channel = launch(pw)
        try:
            for lang in langs:
                ctx = browser.new_context(viewport={"width": WIDE[0], "height": WIDE[1]}, color_scheme="light",
                                          reduced_motion="reduce", timezone_id="America/Chicago",
                                          locale="es-US" if lang == "es" else "en-US", service_workers="block")
                try:
                    ctx.add_init_script("try { localStorage.setItem('gvlv-theme', 'light'); } catch (e) {}")
                    page = ctx.new_page()
                    page.clock.install(time=at)
                    page.goto(server.address(("es/" if lang == "es" else "") + "orientation/"), wait_until="load", timeout=60_000)
                    page.evaluate("async () => { if (document.fonts && document.fonts.ready) await document.fonts.ready; }")
                    page.wait_for_timeout(800)
                    img = Image.open(io.BytesIO(page.screenshot(type="png"))).convert("RGB")
                finally:
                    ctx.close()
                path = out / f"app-screenshot-{lang}-wide.webp"
                img.save(path, "WEBP", quality=QUALITY, method=6)
                made.append(path)
        finally:
            browser.close()
    return made


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Retake the app's install screenshots from a built site.")
    ap.add_argument("site", help="the built site (an Eleventy --output folder)")
    ap.add_argument("--at", help="the moment the page's clock shows (ISO, e.g. 2026-12-03T19:00:00Z); default: "
                                 "13 days and 6 hours before the next committee meeting the built Home names")
    ap.add_argument("--wide", action="store_true", help="the computer's pictures (GVR / RLV 101), not the phone's")
    ap.add_argument("--out", default=str(OUT), help="where the pictures go (default: src/assets/img)")
    a = ap.parse_args(argv)
    site = Path(a.site).resolve()
    if a.wide and not a.at:
        at = dt.datetime.now(dt.timezone.utc)
    elif a.at:
        at = dt.datetime.fromisoformat(a.at.replace("Z", "+00:00"))
    else:
        start = meeting_start(site)
        if not start:
            print(f"{site}: no committee meeting card on Home — give the moment with --at", file=sys.stderr)
            return 1
        at = start - BEFORE
    if at.tzinfo is None:
        at = at.replace(tzinfo=dt.timezone.utc)
    for p in (shoot_wide if a.wide else shoot)(site, at, Path(a.out)):
        print(f"{p} ({p.stat().st_size // 1024} KB) at {at.isoformat()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
