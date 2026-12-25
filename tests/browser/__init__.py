"""Browser checks: a BUILT website, served the way GitHub Pages serves it, in a real browser — what the offline tests
(tests/*.py, the site's scripts in Node) cannot see: what the browser draws and how the offline worker behaves.

The Code check runs them on its test build (.github/workflows/check.yml, the runner's Google Chrome). On a computer:

    PATH_PREFIX=/aagrapevine/ npx @11ty/eleventy --output=_site          (a build as GitHub Pages gets it)
    GV_BROWSER_SITE=_site python -m unittest discover -s tests/browser -t tests -v

They need Playwright (pip install -r scripts/ops/requirements-browser.txt), Node.js (the site server,
scripts/ops/serve_site.mjs) and Google Chrome or Microsoft Edge (GV_BROWSER_CHANNEL picks one). Without
GV_BROWSER_SITE, Playwright or a browser they are skipped — so the normal test run (python -m unittest discover -s
tests) is unchanged; GV_BROWSER_REQUIRED=1 (the Code check) makes a missing browser a failure instead, and
GV_BROWSER_VERBOSE=1 prints the focus rings' measured contrasts. The browser never reaches another site
(scripts/ops/site_browser.py). A few checks whose case the day's build may no longer have (a store offer with its
banners, a committee meeting ahead without a guest speaker, a cancelled event's notice) get pages built for them from
the real templates with data of their own (fixture_pages.py); GV_BROWSER_FIXTURES=1 makes them use those pages on any
day.

A phone's 2× or 3× screen (a context's device_scale_factor) with ANOTHER SITE's page in a frame (Drive's player):
since Chrome 159 DevTools' emulation of it on the browser's 1× screen lays that frame's page out at half (a third)
of the frame, and the mouse or a finger may never reach it (on About's and the corner's players they did not) — no
real screen does that. Such a check gets a browser of its own whose screen is at the same scale
(site_browser.launch(..., args=["--force-device-scale-factor=2"]): test_r39_drive_media.py TouchScreen).
"""
