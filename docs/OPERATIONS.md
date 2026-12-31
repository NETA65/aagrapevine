# Operations runbook

Technical companion to the [README](../README.md). For the data contract between the sync
scripts and the templates see [DATA_SCHEMA.md](DATA_SCHEMA.md); for first-time setup see
[SETUP-GITHUB.md](SETUP-GITHUB.md).

- [Architecture](#architecture)
- [Repository layout](#repository-layout)
- [Workflows](#workflows)
- [Sync modules](#sync-modules)
- [Recurring events](#recurring-events)
- [Events: several days, "to be confirmed", places, outside calendars](#events-several-days-to-be-confirmed-places-outside-calendars)
- [Calendar files](#calendar-files)
- [When Grapevine announces new prices](#when-grapevine-announces-new-prices)
- [Crawl politeness](#crawl-politeness)
- [Failure handling (design guarantees)](#failure-handling-design-guarantees)
- [Repository size](#repository-size)
- [The site search's index](#the-site-searchs-index)
- [Running locally](#running-locally)
- [Resetting state](#resetting-state)
- [Adding a new source](#adding-a-new-source)
- [Environment variables and secrets](#environment-variables-and-secrets)

---

## Architecture

```
  the morning alarm (cron-job.org, 4:30 AM Central) ─────────────┐   POST …/actions/workflows/morning.yml/dispatches
  morning.yml's own schedule (hourly, 19–11 UTC) ────────────────┤
  Actions → Morning check (new day by 5:30 AM) → Run workflow ───┘
        │
        ▼  .github/workflows/morning.yml — Morning check (new day by 5:30 AM), one at a time
     look:   curl <site>/build.json → today's Central day + today's GV and LV quotes? → done (seconds)
             + its "full" too old (the 1st / 30 h)? → the full update is due (then update runs too)
     update: python -m scripts.ops.morning_check → workflow_dispatch update.yml {morning: "true"} ──┐
             follow the run → read the live build.json → (a late quote: quote.peek every 10 min)   │
             → on the 1st / after a skipped day: dispatch the full update (not followed)           │
     tidy:   delete this workflow's own no-op runs older than a day                                │
                                                                                                    │
                         ┌──────────────────── .github/workflows/update.yml ────────────────────┐  │
  triggers:              │                                                                       │  │
   • workflow_dispatch   │  JOB 1  sync  (ubuntu, Python 3.12)                                    │ ◄┘
     morning=true (the   │  ┌────────────────────────────────────────────────────────────────┐  │
     Morning check)      │  │ python -m scripts.sync.run_all                                  │  │
   • cron 07:17 UTC      │  │        [--crawl-minutes N | --quick [--also A,B] | --morning]  │  │
   • Run workflow        │  │                                                                │  │
   • push to main        │  │  articles.py ──┐  aagrapevine.org /magazine, aalavina.org      │  │
     (config/content/    │  │  crawl.py ─────┤  both sites, sitemap + pages → every PDF      │  │
      templates/code)    │  │  podcasts.py ──┤  feeds.captivate.fm RSS (shows: gv, wo, lvo)  │  │
   • cron 12:07 + 20:07  │  │  youtube.py ───┤  channel/playlist RSS + yt-dlp listing        │  │
     UTC (quick: the     │  │                │                                               │  │
      midday + evening   │  │                │                                               │  │
      refreshes)         │  │                │                                               │  │
                         │  │  instagram.py ─┤  Graph API w/ token, else public embed pages  │  │
                         │  │  drive.py ─────┤  public Drive folders (or Drive API w/ key)   │  │
                         │  │  editorial.py ─┤  /contribute, /temas-sugeridos, /recursos doc │  │
                         │  │  weekly_open.py┤  /grapevine-weekly-open                       │  │
                         │  │  announcements ┤  content/bulletin, content/events (repo)      │  │
                         │  │  writers_archive┘ content/archive (repo: the 2 archive CSVs)   │  │
                         │  │        │ each writes data/raw/<source>.json (cumulative)       │  │
                         │  │        ▼                                                       │  │
                         │  │  translate.py  EN⇄ES, offline CTranslate2 + Argos models      │  │
                         │  │        │       cache: data/translations/cache.json            │  │
                         │  │        ▼       (overrides.yml + glossary.yml win)             │  │
                         │  │  build_data.py → data/site/*.json (+ i18n, whatsnew, status)  │  │
                         │  └────────────────────────────────────────────────────────────────┘  │
                         │  git add -A data/{raw,site,state} cache.json src/assets/cache → push │
                         │                                                                       │
                         │  JOB 2  build-deploy "Build website" (runs even if JOB 1 failed)     │
                         │  checkout JOB 1's commit → npm ci → configure-pages → PATH_PREFIX/   │
                         │  SITE_URL → eleventy (src/ + data/site/*.json) → tailwind → _site/   │
                         │    (+ _site/build.json: this build's Central day and quote days)     │
                         │    (+ the sitemap dates, against the last publish's: Actions cache)  │
                         │  → the posters' share pictures (Chrome) → upload-pages-artifact      │
                         │  JOB 3  tests "Test the code before publishing" (beside JOB 2, same  │
                         │  commit; a few seconds when this code passed already)                │
                         │  JOB 4  publish → deploy-pages, only when JOB 2 and JOB 3 succeeded  │
                         │  on the very same commit → IndexNow (the pages that changed)         │
                         │  → the sitemap dates kept in the Actions cache for the next build    │
                         │                                                                      │
                         │  JOB 5  report → one issue while a source has not updated for 7+     │
                         │  days, one while unattended runs keep failing, one for missed        │
                         │  mornings (once the alarm is set up), one when a new magazine        │
                         │  cover is missing from Drive (round 49); each closes by itself       │
                         └───────────────────────────────────────────────────────────────────────┘

   monthly-digest.yml (1st–3rd, 08:07 · 11:07 · 14:07 · 17:07 · 20:07 UTC, until sent) → scripts/notify/send_digest.py → SMTP
   link-check.yml     (Sundays) → build → lychee on _site + polite check of config links → one GitHub issue
   check.yml          (every pull request + every code/settings/workflow push to main) → strict eleventy build
                      (STRICT_BUILD) + checks (build.json included) + the browser checks in Chrome; offline
                      Python tests (all of them); digest dry-run
```

The repository *is* the database: every run's results are committed, so the git history is also
the backup, and any past day can be inspected or restored.

## Repository layout

| Path | What | Written by |
|---|---|---|
| `config/site.yml` | All settings | people |
| `content/bulletin/*.md` (+ its pictures and documents), `content/events/*.md` | Hand-written content (optional) | people |
| `data/translations/overrides.yml`, `glossary.yml` | Translation fixes | people |
| `data/raw/<source>.json` | Cumulative per-source items (envelope + Items) | the matching sync module only |
| `data/state/*.json` | Resumable state (`crawl-state.json`; `ics_feeds.json` = the last good copy + last answer of each outside calendar; `sources-seen.json` = `{commit, by, recorded}`, the last commit the `FULL_ONLY` sources ran with — see *Push to `main`*) | sync modules, `build_data.py`, `update.yml` (*Remember the commit the full-update sources ran with*) |
| `data/translations/cache.json` | Translation memory (one entry per line) | `translate.py` |
| `data/site/*.json` | What templates read | `build_data.py` only |
| `src/assets/cache/{pdf,ig,articles,pod}/` | Small WebP thumbnails (≤ 480 px): PDF covers, Instagram posts, story images, podcast covers; plus a 128 px JPEG copy of each magazine cover (`articles/<key>.jpg`) for the monthly e-mail — classic Outlook for Windows shows no WebP | sync modules |
| `src/` | Eleventy templates, CSS, JS, images | people |
| `scripts/sync/` | The sync pipeline | — |
| `scripts/notify/send_digest.py` | Monthly e-mail | — |
| `scripts/ops/morning_check.py` | The Morning check's guard (`morning.yml`): reads the live `/build.json`, starts and follows the morning refresh, asks a late magazine, starts the full update on the 1st / after a skipped day | — |
| `scripts/ops/push_modules.py` | Which `FULL_ONLY` sources a push also runs (`update.yml` → *Decide what to sync* → `run_all --also`): the files and the parts of `config/site.yml` they read, and each one's own script; since round 39 also what a midday / evening / quick refresh owes (`--since-seen`: the files changed since `sources-seen.json`'s commit — a push whose own run that refresh replaced in the queue); `--record` writes `data/state/sources-seen.json` | — |
| `scripts/ops/gate_tests.py` | The tests *Website update* runs before it publishes (job `tests`): every offline test of `tests/` but `DATA_TESTS` (the day's synced data), `CONTENT_TESTS` (the committee's files and the documentation) and `LIST_CHECKS` (`test_automation.GateLists`, the guard that keeps these lists complete); writes the *Tests before publishing* section of the run summary, naming the committee's files each failing test read (a Python audit hook on `open`) | — |
| `scripts/ops/poster_share.py` (+ `site_browser.py`, `serve_site.mjs`, `requirements-browser.txt`) | The monthly posters' share pictures (build job, after a build with `POSTER_SHARE=1`): each month page's poster top as a 1200 × 630 `share.png`, taken with the runner's Chrome through Playwright; `site_browser.py` starts the site server (`serve_site.mjs`, which serves a built folder the way GitHub Pages does; `--stop-with-parent`) and the browser for these and for the browser checks (`tests/browser`) | — |
| `content/archive/*.csv` | The owner's exports of the magazines' online archives (the Texas writers archive) | people |
| `content/bingo/bingo.csv` (+ its guide `README.md`) | The squares of the bingo cards (Committee › Games, `/games/bingo/`; the GVR / RLV corner's `/gvr/bingo/` until round 40, which forwards there), one row per square in both languages; read and checked at build only (`eleventy/filters/bingo.js` `loadBingo` → the `bingo` global, `src/_data/bingo.js`), never by the sync | people |
| `content/games/*.csv` (+ its guide `README.md`) | Since round 40: the lists of the Games under Committee › Games (`/games/`: the word search's words, the crossword's clues, the Prize Wheel's ready-made prizes, Three on the Vine's question cards (round 52)), in both languages; read and checked at build only, never by the sync ([how-to/games.md](../how-to/games.md)) | people |
| `src/pages/games.njk`, `games-<slug>.njk`, `gvr-bingo-redirect.njk`; `src/_data/games.js`; `src/assets/js/games-core.js`, `games-ui.js`; `eleventy/game-cores.js` | Since round 40: the Games hub `/games/` (its list: a game shows once its page file exists), one page a game (Bingo's moved from `/gvr/bingo/`, whose stub forwards with a link's `?query` and `#hash`), and what every new game shares — `window.GVGames` (pure: seeded chance, the game code, `letters()`, the paper, the settings link, the fair draw for the wheel and the raffle; the build runs it for the no-JS sample sheets) and `window.GVGamesUI` (the browser: storage, copying a link, printing, the live region, reduced motion, wake lock, full screen); since round 43 the sheets' Meetings & contact strip (`eleventy/filters/games.js`, `src/_includes/macros/games.njk`: Bingo's facts and words), "© <year> …" and two-line instructions, and the two rows of tabs of a game's page (`gamesNav`, `eleventy/filters/committee.js`); since round 44 that strip on every printed page, answer keys too, each game's switch greyed out — `config/site.yml` `games: contact_optional` (`false`: required; `true`: a visitor may turn it off) | — |
| `src/pages/build-info.11ty.js` | `/build.json`: this build's Central day, the days of its two quotes and when the last full update ran (read by the Morning check) | — |
| `eleventy/seo-check.js`, `eleventy/lastmod.js` | After the pages are written (`eleventy.after`): the `[seo]` build check (the sitemap against the pages' heads — since round 43 a `noindex` on ANY page, two pages of a language with one description, and a redirect stub that does not name its target; since round 39 each tag's attributes in any order, a page outside the sitemap without a canonical, and the hreflang pairs of the sitemap's pages: each leads to a built page that links back; since round 35 also a sitemap page over 1.8 MB of HTML, structured data (`ld+json`) that ends past 1.5 MB — Googlebot reads only the first 2 MB —, and an `ai_training` setting that is neither `allow` nor `disallow`; since round 37 also the `[search]` check, `searchProblems`: a sitemap page no search entry links (a series' date by its series' page), a link to a page or `#anchor` the build lacks, a search index of 4,000,000 bytes or more — since round 39 also a plain `[search] note:` heads-up, never a warning, from 3,200,000 bytes: [The site search's index](#the-site-searchs-index)), and — Website update only, `LASTMOD=1` — the sitemap's `<lastmod>` per page from content fingerprints against the last publish's `lastmod.json` (`LASTMOD_STORE`, from the Actions cache; else the live `/lastmod.json` — the store: [DATA_SCHEMA.md](DATA_SCHEMA.md#lastmodjson--the-sitemaps-dates-a-site-output-not-a-data-file)) and the IndexNow list | — |
| `src/pages/indexnow-key.11ty.js`, `src/pages/opensearch.11ty.js` | `/<key>.txt` (IndexNow, `site.search_engines.indexnow_key`) and `/opensearch.xml` + `/es/opensearch.xml` (the site search as a browser search engine) | — |
| `src/pages/llms-txt.11ty.js` | Since round 35: `/llms.txt` + `/es/llms.txt`, a plain-text guide to the site for AI tools (llmstxt.org layout: the site's name, who runs it, the committee's monthly online meetings as rules only, since round 50 AA Grapevine's and La Viña's weekly open meetings — day, time in Central, language and platform, from `data/site/weekly_open.json` —, the menu pages with their meta descriptions, since round 37 the upcoming events — the series' pages (since round 38b the committee meeting's dates page first), then the indexable one-off events' pages, at most 20, never a cancelled one, from the event pages' plan; since round 50 each line its page's description UNCUT, ending at a whole sentence —, the sitemap and the other language's file; never a join link, ID, passcode or name), written at every build from `config/site.yml`, `src/_data/nav.js`, the events and the i18n strings — about 15 KB in English and 17 KB in Spanish on December 14, 2026 (never past 24 KB since round 50; 14 KB before). Out of the collections (not in the sitemap, IndexNow, the search index or the offline worker's list); no `[seo]` check (it reads `.html` pages only) | — |
| `src/robots.njk` | `/robots.txt`: everything allowed + the sitemap; since round 35 `site.search_engines.ai_training: "disallow"` adds the AI-training groups (README → "Search engines", step D) | — |
| `eleventy/event-pages.js`, `eleventy/event-page-model.js`; `src/pages/event-share-leaf.njk`, `event-share-series.njk`, `event-share-cancelled.njk` (+ `src/_includes/partials/event-page.njk`, `macros/event-page.njk`) | Since round 37 (the small share pages of `event-share.11ty.js` are gone): a full page for every event of `/events/` but the committee meeting, `/events/<card anchor>/` + `/es/…`, and for every monthly series, `/events/series/<key>/` — one plan (`eventPagePlan`, read at `site.built`, once per build) gives each its kind, address and tier — all of them indexable and in the sitemap since round 43 (until then a series' date, an outside calendar's event and one that is over were `noindex`) —: with its Event (a *leaf*: to come, at a real street address — `committee.js` `eventLeaf`) or without (online only, a place to be announced, over; a series' page); a cancelled event's notice until its day (`eleventy/cancelled-pages.js`). The next build after an event says "This event took place on <day>" on its page ("This event is over" until round 54) and takes its Event out (and IndexNow reports the change). Since round 54 (December 2026) the pages are organized around ONE block, *Details*, and each kind's links are ONE list — `EVENT_KINDS[…].resources` in `eleventy/event-pages.js`, the rows of the page's *Useful links* in order ("deck": its presentation, "booth": the booth display, "bingo": its Bingo cards — a kind has Bingo cards exactly when its list has it —, then its guides); `eleventy/event-page-model.js` reads that list (`useful`) and gives the other events (`more`: the next of its kind first, then the events nearest to its day) and a workshop's `similar` events and flyers. `src/_data/db.js` also prints the plain log line `[events] N cancelled event(s) left out of the lists — the next sync moves them…` on a build made before the sync has moved a newly cancelled event (`eleventy/cancelled-events.js`): normal, never a warning | — |
| `scripts/ops/run_summary.py`, `scripts/ops/sync_steps.py`, `scripts/ops/report_issues.py` | Since November 2026 the Python that used to be written inside `update.yml` (moved out line for line, each step's former script a function): *Write run summary* (`python -m scripts.ops.run_summary`), the translation models' cache key and the data commit's message words (`python -m scripts.ops.sync_steps model-key | archive-taken | quote-words`), and the report job's four issues (`python3 -m scripts.ops.report_issues sources | updates | mornings | covers` — `covers` since round 49; standard library only, after a sparse checkout of `scripts/`). `tests/workflow_steps.py` lets the tests run and read a step's script the same way whether it is inline or a module; `tests/test_ops_scripts.py` tests the modules themselves. (`monthly-digest.yml`'s first step keeps its short script: it runs before the checkout on purpose, so that the many tries that only find it is not time yet stay a few seconds.) | — |
| `scripts/ops/root_robots.py` | The Weekly link check's look at the root robots.txt of the address GitHub Pages serves (env `SITE_URL` from the job *Find the site's address*). A site at the root of its address (the custom domain grapevine.neta65.org) is skipped: its own robots.txt is that file. For a project site it reads https://neta65.github.io/robots.txt (the NETA65/neta65.github.io repository): 404 = not set up yet, 200 = Googlebot and Bingbot may fetch `PATHS` and `Sitemap: <site>/sitemap.xml` is named, anything else a problem; writes `lychee/robots.md` and the summary, output `problems`; always exit 0; `--site` | — |
| `docs/user-site/` | `robots.txt` (required), `index.html` (optional), `.nojekyll`: the files for the NETA65 account's user-site repository **NETA65/neta65.github.io**, copied there by hand (README → "Search engines"); not built; `tests/test_seo_robots.py` → `UserSite` compares them with `site.url` | people (the owner) |
| `.github/workflows/` | Automation | — |
| `.cache/models/` | Translation models (~175 MB; `en_es/`, `es_en/`) — **not committed**, cached by Actions | `translate.py` |
| `.cache/booth-media/` | The booth display's offline copies of the Drive booth folder's photos and posters (`files/`, published at `/about/booth/media/`; at most `booth.max_total_mb`; videos and sound files only with `booth.offline_media: true` — since round 39 they play from Drive (in Google Drive's own player since November 29, 2026), and the build's copy (`eleventy.config.js`, `publishedFile` in `scripts/build/booth-media-core.mjs`) leaves out any video or sound file a run left in `files/` unless that switch is on) + `manifest.json` — **not committed**, cached by Actions (build job) | `scripts/build/booth-media.mjs` |

## Workflows

### `update.yml` — Website update

| Aspect | Behaviour |
|---|---|
| Schedule | `17 7 * * *` (UTC) = 2:17 AM CDT / 1:17 AM CST on time: the **nightly full update** (it was `17 6 * * *` until October 2026: a run 4 hours late then started at 4:17 AM CST, on top of the 4:30 alarm; `test_the_nightly_full_update_keeps_clear_of_the_morning_alarm` checks that on time — a run of up to 2 hours — it ends before 4:30 AM Central and that 4, 5, 6 or 8 hours late it starts at least 30 minutes after it, on a CDT and a CST day). `7 12 * * *` = 7:07 AM CDT / 6:07 AM CST on time: the **midday refresh** (quick). `7 20 * * *` = 3:07 PM CDT / 2:07 PM CST on time: the **evening refresh** (quick). Minutes 17 and 7 avoid GitHub's top-of-hour congestion. **Observed (Sept 2026): GitHub starts these scheduled runs 4–8 hours late** (the old 10:17 cron started 14:33–18:11 UTC, the old 12:07 one 16:17–19:36; on 09-29 neither had started by 15:40 UTC), and a busy day can drop one — so each is set about 4 hours before the time it is meant for: with the usual delay the full update lands about 6–8 AM CDT (5–7 AM CST), the midday refresh about 11 AM–1 PM CDT (10 AM–noon CST), the evening refresh about 7–9 PM CDT (6–8 PM CST). **Observed (Nov 20–28, 2026): 4–12 hours late** — the nightly started 8–12 hours late (about 9:30 AM–1:30 PM CST), the midday refresh 7–12 hours (about 1–6 PM CST), the evening refresh 4–9 hours (about 6–11 PM CST); the new day and the daily quote come from the Morning check's `morning` dispatch anyway ([below](#morningyml--morning-check-new-day-by-530-am)). (The midday refresh used to be `7 8 * * *`; it landed in the morning and left the rest of the day without a timed run, hence the move and the evening refresh.) *Decide what to sync* compares `github.event.schedule` with `FULL_CRON="17 7 * * *"`: that one → full; **every other schedule** (the two refreshes, and any `cron:` line added later) → quick, so a new line can never start a long crawl by mistake. The full string is also tested by the run-name; the evening string by the run-name and the commit step; the midday string only sits on its `cron:` line (and in a comment) (`tests/test_run_wiring.py` → `Schedule.test_the_strings_agree`, `tests/test_morning.py`, `tests/test_run_names.py`). |
| Manual run | Inputs `crawl_minutes` (default empty = the config value `sources.crawler.minutes_per_run`; whole minutes, capped at 300), `skip_crawl` (= quick run) and `morning` (the **morning refresh** — what the Morning check dispatches, `{"morning": "true"}`; it wins over the other two). |
| Run name | A folded (`>-`) `run-name:` expression gives each kind of run its title: `inputs.morning` → "Morning refresh: new day and daily quote" (the first branch — `MORNING_TITLE` in `scripts/ops/morning_check.py`, which finds its dispatched run by it when GitHub does not return the run id; whoever ticked `morning`); schedule `17 7 * * *` → "Nightly full update (GitHub schedule)"; schedule `7 20 * * *` → "Evening refresh (GitHub schedule)"; any other schedule → "Midday refresh (GitHub schedule)"; `workflow_dispatch` with `skip_crawl` → "Quick refresh (started by hand)"; by `github-actions[bot]` (the Morning check's full update) → "Full update (started by the Morning check)"; `crawl_minutes` `0` → "Full update without the document search (started by hand)"; any other dispatch → "Full update (started by hand)"; a push → `''`, so GitHub's own title (the commit message). Every branch after the first tests `github.event_name` before an input (a schedule's or a push's inputs are null, and GitHub's `null == '0'` is true). `morning_check.is_full_title` counts a run as a full update by these titles ("Full update…", "Nightly full update…"). `tests/test_run_names.py` evaluates the expression for every kind of run (a small evaluator of GitHub's `&&` / `\|\|` rules). The other workflows: morning.yml "Morning check (GitHub schedule)" / "(look only)" / "Morning check (started by <triggering actor>)"; monthly-digest.yml "Monthly e-mail digest (GitHub schedule)" / ": preview only" / ": SEND AGAIN (forced, started by hand)" / ": SEND NOW (started by hand)"; link-check.yml "Weekly link check (GitHub schedule)" / "(started by hand)"; check.yml "Code check (started by hand)" (a push or a pull request keeps GitHub's title). |
| Push to `main` | Uses a `paths` filter: everything **except** `data/**` (but *including* `data/geo/**` without its `README.md`, and `data/translations/overrides.yml` and `glossary.yml`), `src/assets/cache/**`, Markdown docs (but *including* `content/**` and `src/**`, not `content/**/README.md`), `docs/**`, `LICENSE`, `NOTICE`, other workflows. Since October 2026 `tests/**` (its `.md` files aside) starts a run too: the tests decide whether a run publishes (job `tests`), so a fix made only in `tests/` is tested and published at once. A push runs a **quick** sync and redeploys — plus, through `--also`, the `FULL_ONLY` sources whose own input the push changed: *Decide what to sync* runs `python -m scripts.ops.push_modules --output "$RUNNER_TEMP/push-also.txt"` for push events only, which takes the push's files from git: since October 2026 from the last commit the `FULL_ONLY` sources ran with — `data/state/sources-seen.json` (`{commit, by, recorded}`; env `GV_SOURCES_SEEN` / `--seen FILE` names another file, which tests use) — to the push's last commit, so a push whose run GitHub replaced in the queue still gets its sources run by the next push's run; without that file, or when git cannot fetch its commit (a rewritten history), from the commit the push started from, as GitHub's own `paths:` filter sees the push (a `::notice title=Push run::` "Could not compare this push with the last commit the sources only the full update reads ran with (data/state/sources-seen.json) — … —, so only its own changes count."): `git diff --name-only --no-renames -z <from> <after>` (`before` and `after` from `$GITHUB_EVENT_PATH`; `after` falls back to `$GITHUB_SHA`), each commit the checkout lacks fetched first, one commit deep (`git cat-file -e`, else `git fetch --depth=1 origin <commit>`, once each, `GIT_TERMINAL_PROMPT=0`) — the event file of a workflow run has no per-commit added / modified / removed lists (a webhook-style payload's lists are added when present). When git cannot say (`before` is a new branch's `000…0`, a fetch fails, git errors), the payload's lists are used alone, else nothing, with a `::notice title=Push run::`; the log line `Files this push changed: N (git diff <from>..<after>[, from the last commit the full-update sources ran with (data/state/sources-seen.json)]).` says where they came from. When `config/site.yml` is among the files, it is compared with its copy at that same `<from>` commit (`git show <from>:config/site.yml`). Output also `processed=<the push's last commit>` when git said what changed (the plan step's output `processed`); after a sync step that ended well, the step *Remember the commit the full-update sources ran with* runs `push_modules --record <processed> --by "push"` (a push) or `--record $(git rev-parse HEAD) --by "full update"` (a full update), and the data commit carries the file; a midday, evening or quick refresh records its own commit (`--by "quick refresh"`) only when it ran sources it owed (`--since-seen`); the morning refresh, and the refreshes' Instagram re-check, record nothing. `--repo` names the checkout to read (default: this one). `FILES`: `content/instagram.yml` → instagram, `data/geo/texas_places.json` → meetings, and since October 2026 each `FULL_ONLY` source's own script `scripts/sync/<source>.py` → that source (`editorial.py` → editorial, `meetings.py` → meetings …: a push that changes how a source reads its pages shows the result at once; shared code — `common.py`, `build_data.py` — adds nothing). `SETTINGS` (as read in each module): youtube ← `sources.youtube`; instagram ← `sources.instagram`; editorial ← `sources.grapevine.base`, `.contribute`, `sources.lavina.base`, `.contribute`, `.themes_page`, `.rlv_resources`, `.themes_link`; weekly_open ← `sources.grapevine.base`, `.weekly_open`, `lavina_weekly_open`; audio_project ← `sources.grapevine.base`, `.audio_project`, `sources.lavina.base`, `.record_story`, `.record_instructions`, `.record_tips`, `.record_topics`, `.sample_audio`; meetings ← `meetings`, `spotlight.neta65_counties`; events_external ← `sources.grapevine.base`, `sources.lavina.base`. Never crawl, articles or shop. Output `also=` (run_all order) and `also_why=`; no earlier copy of `config/site.yml` (a new branch's `000…0`, a failed fetch) → nothing added for it and a `::notice title=Push run::`; any exception → nothing added; it never fails the step. `tests/test_push_modules.py` keeps `SETTINGS` equal to `run_all.FULL_ONLY` and checks every path exists in `config/site.yml` and in its module. |
| No loops | Bot commits (a) only touch excluded paths, (b) carry `[skip ci]`, and (c) are pushed with `GITHUB_TOKEN`, which never triggers workflows. |
| Concurrency | Group `update-deploy`, `cancel-in-progress: false`: a new run waits for the current one (GitHub keeps at most one pending run; a newer pending run replaces an older pending one). The sync job checks out `ref: ${{ github.ref }}` — the branch **tip** when the job starts, not the commit that queued the run (`github.sha`) — so a run that waited starts from the data the previous run just pushed instead of re-crawling from older state. |
| Sync command | Step *Sync sources and translate*. Schedule `17 7 * * *` (`FULL_CRON`): `python -m scripts.sync.run_all --crawl-minutes <sources.crawler.minutes_per_run>` (config; missing → 40; **`0` = no crawl**, the other sources still run; a full run that leaves the crawl out because the config says 0 — `run_all.crawl_paused`, read like the plan step — counts as the search's try: `_note_paused_crawl` writes a fresh `attempted` into `data/raw/pdfs.json`, and with it this run's own values — `changes` `{added: 0, removed: 0, held: <the kept count of a hold still in force>}` and `hub_problems: []` —, so the run summary, which takes a source's values as this run's when its `attempted` is not older than the run's start, shows no document counts, no magazine-page list and no *Document search* warning for a paused run; nothing else moves (not `updated`, items, stats or `held`; not when that file says `ok: false` or cannot be read; never in a quick or morning run, nor in a 0-minute run by hand while the config is not 0), and the crawl row says "paused (sources.crawler.minutes_per_run: 0)"). Manual: `--crawl-minutes <input>` (empty → config value). Push, `skip_crawl` or any other schedule (`7 12 * * *`, `7 20 * * *`): `--quick` = only `drive`, `announcements`, `podcasts`, `writers_archive`, `quote` (`QUICK_MODULES` in `run_all.py`, podcasts with `--no-discover`; `writers_archive` reads only `content/archive`; `quote` = 2 page requests to the magazine sites) + translation + `build_data`; the two schedules' runs also `--refresh` (since November 2026: `--quick` plus `REFRESH_ALSO` = `instagram` with its `QUICK_ARGS` `--quick-sweep --max-minutes 4` — its two profile pages and up to `recheck_per_quick_run` removal look-ups, no enrichment — so every kept post is looked up again about once a week —, and, one request each, `area_emails` (since round 46) and `group_emails` (since round 64); `EVENT` = `schedule` only, never a push's, a morning's or a quick run by hand; `--morning` wins over it; all three stay in `FULL_ONLY`, and `--keep-full-update` keeps their fresh `attempted` out of `full_update`); for a push also `--also <the plan's list>` (those `FULL_ONLY` modules run with their `QUICK_ARGS`, in `MODULES` order — Instagram's `--quick-sweep`, so a push that changes `content/instagram.yml` or `sources.instagram` also makes up to `recheck_per_quick_run` removal look-ups; `--also` is ignored without `--quick` and never runs the crawl); YouTube, Instagram (but for that), articles, editorial, Weekly Open, shop (Book of the Month and prices), audio_project (the story lines), meetings, external events and the crawl otherwise wait for the next nightly run. Every quick or morning run passes `build_data --keep-full-update` (`kept_full_update`: `status.json` `full_update` keeps the last build's value — an `--also` run's fresh `attempted` must not look like a full update to the Morning check; a first build or an unreadable file → the computed value). The run table is titled by mode: "Full update", "Quick refresh" or "Morning refresh" (`run_title`). `morning`: `--morning` = the `--quick` sources with their quick flags — the daily quote read right after the bulletin — plus, by the Central day of the month, `MORNING_EXTRA` (`{1: ("shop", "articles"), 15: ("shop",)}`: the Book of the Month changes on the 15th, the month and its issues on the 1st; articles = hub pages only, `--no-details --no-archive`) after the quote, and only when their raw file was not read (or tried) yet that day — the Morning check may start up to three refreshes a morning — and the time boxes `MORNING_ARGS` (`drive --max-minutes 5`); the run table is titled "Morning refresh". `run_source` drops a flag a module does not have, with its value. `run_all` exits non-zero only if `build_data` fails. |
| Sync env | Secrets `GOOGLE_API_KEY`, `IG_ACCESS_TOKEN`, `IG_BUSINESS_ID`, `TSML_KEY_AADALLAS`, `TSML_KEY_FORTWORTHAA` (empty when unset = harmless); `GV_MT_THREADS=4` (runner vCPUs); `GV_TRANSLATE_MINUTES` (see Timeouts); `GV_MODELS_DIR=$GITHUB_WORKSPACE/.cache/models`; `PYTHONIOENCODING=utf-8`. |
| Timeouts | Job 360 min (GitHub's maximum). The *Decide what to sync* step computes: translation budget `T = clamp(345 − crawl − 35, 10, 40)` min and sync-step timeout `min(crawl + 30 + T + 20, 345)` — e.g. 130 min for a 40-min crawl, 345 for 300 (then T = 10). **Morning mode: T = 5, step timeout 20** (the bulletin's texts are translated first; the rest waits for the daily run), so a morning refresh is published in a few minutes even on a busy day. Setup takes ~5 min, so the step limit leaves ~10 min for the data commit even when the sync overruns (a step timeout is a failure, not a cancellation, so the commit and deploy still run). Build job: 40 min since October 2026, 35 before (the booth display's media: at most 20 to download, 5 to save; the posters' share pictures at most 5 — the build, a second build when the pictures could not be made, and the upload still fit). |
| Model cache | `actions/cache/restore` + `actions/cache/save`, path `.cache/models` (= `GV_MODELS_DIR`), key `translation-models-v1-<OS>-urls-<sha256 of MODEL_URLS in translate.py>` — computed from the source with `ast`, so only a change of the model URLs forces a new ~175 MB download; any other edit of `translate.py` keeps the cache. Saved only after a fresh download and only when both `<pair>/model/model.bin` (> 1 MB) and `<pair>/sentencepiece.model` exist (same test as `model_ready()`), so a failed download is never cached. On a cache miss (a new or moved repository, a cleared cache) the step "Download the translation models" fetches both before the sync (`python -m scripts.sync.translate --download`), so any run saves them. If fewer than 2 models are present after a successful sync step, the check step raises a `::warning` "Translation models missing" (the only download source is argos-net.com; translation then keeps new titles in their original language). Daily restores keep it from being evicted (7-day rule). Also: pip cache (setup-python), npm cache (setup-node). |
| Booth media cache | Job `build-deploy`, path `.cache/booth-media` (the booth display's offline copies of the Drive booth folder's files, `scripts/build/booth-media.mjs`): first *Work out the booth display's settings fingerprint*: a sha256 (Node.js + `js-yaml`) of `data/site/booth.json` and of the `booth:` section of `config/site.yml` only (keys sorted) — an unrelated edit of the settings file no longer saves the whole folder again under a new key; a `config/site.yml` that is not readable YAML is fingerprinted whole, and both files whole (`sha256sum`) if Node.js fails, so the step never stops a deploy. Then `actions/cache/restore` with key `booth-media-v2-<fingerprint>` and restore-keys that key + `-`, then `booth-media-v2-` (the newest copy for this booth.json and booth settings, else the newest of any; `v2` since round 39, so the `booth-media-v1-…` copies, which still held the welcome video and message, are never restored) → the download step → *Work out the booth display's media cache key*: `booth-media-v2-<fingerprint>-<16 hex of the sha256 of the saved files' names and sizes>` (none for an empty folder) → `actions/cache/save` only when that key is not the one restored (`continue-on-error`, 5 min), before the build, so a failed build keeps the downloads. Not the all-in-one `actions/cache`, which saves only when its key was not an exact hit: with one key per booth.json, only the first run of each booth.json would ever be saved, and every later run would download again what that run could not save. |
| Commit | `git add -A -- data/raw data/site data/state data/translations/cache.json src/assets/cache` (added, changed **and deleted** files; human-edited files such as `overrides.yml`, `glossary.yml`, `content/`, `config/` are never committed by the bot; `*.tmp` / `*.part` leftovers of a stopped run are git-ignored). Commit only if something changed; message `chore(data): <what> YYYY-MM-DD [skip ci]` (Central date), `<what>` by the run: a push → `content sync after settings/content change`, the morning refresh (`MODE=morning`, whatever started it) → `morning refresh` followed by the quotes it brings, by the quotes' own day (each magazine whose quote in `data/site/quote.json` has another date than in `git show HEAD:data/site/quote.json`: ` with the daily quotes of Oct 6` when both are new and the same day, else ` with the Grapevine quote of Oct 6 and the La Viña quote of Oct 5`, nothing when no quote is new), the `7 20 * * *` schedule → `evening refresh`, any other quick schedule → `midday refresh`, a quick run by hand (`skip_crawl`) → `quick refresh`, anything else (the full update) → `daily content sync`; when `data/raw/writers_archive.json` has `stats.changed: true` and a file whose `imported_at` is not older than the plan step's `started` output (the time this run began to sync, `date -u`; i.e. THIS run took a new archive file in — whatever `ok` says, so one magazine's new file counts while the other's is turned down, and a crash of the source, which keeps the last run's stats, or a run stopped before it never repeats the last announcement), ` + writers archive` comes before the date (`… content sync after settings/content change + writers archive 2026-11-05 [skip ci]`). Push with up to 5 retries, `git pull --rebase --autostash -X theirs` between attempts (the bot's fresh generated files win a conflict; human edits to other files are kept). Runs even if the sync step failed, timed out **or the run was cancelled** (`always()`; GitHub gives `always()` steps about 5 minutes after a cancel, and the crawler saves its state on SIGTERM), so a cancelled 300-minute crawl keeps its progress. Deploy still skips cancelled runs. Simulated locally (shallow clone, concurrent human push, conflict in a generated file). **Token scope:** the sync job checks out with `persist-credentials: false`, so the write-access `GITHUB_TOKEN` is *not* in `.git/config` while `pip install` (floating versions) and the sync modules run; this step alone sets `http.https://github.com/.extraheader` from `GH_TOKEN` (covers `push` and `pull --rebase`) and unsets it on exit (`trap … EXIT`). |
| Summary | `run_all` writes a per-module table (titled "Full update", "Quick refresh" or "Morning refresh"); a second step (`always()`) writes a per-source table from `data/site/status.json` (skipped while it is fixture data), turns each failing source into a yellow `::warning` (with the days since its last success), marks a source that still works but that no run has **attempted** for `UNCHECKED_DAYS` = 3 days **NOT CHECKED** ("not checked for N days", a `::warning`; into `health` from `STALE_DAYS` = 7, with `unchecked` so the issue gives its own advice; never the PDF search while `sources.crawler.minutes_per_run` is 0 — the plan step's `daily_minutes` output —, nor right after the pause, since each full update during it moves the search's `attempted` (*Sync command*); never a source without an `attempted`), then (since October 2026) **Sync health** — a table *Source · Added · Removed · Held back* from `status.json` `sources[].changes` (counted only when the source's `attempted` is not older than the plan step's `started`; "—" otherwise) and `sources[].held` (shown while the hold lasts, whichever run made it: `drop: true` "**N held back** since … (found F of P): they stay on the site until a run at least 12 hours later finds the same — e.g. …", `drop: false` "**N kept** … removed only when a run at least 12 hours later confirms they are gone", `changes.confirmed` "removal confirmed (held back since …)"; each hold also a `::warning title=<source>: items held back::` whose title is escaped, as GitHub cuts a title at a comma or a colon; only rows with something to say) — and **Main pages of the magazine sites that did not load** (`data/raw/pdfs.json` `hub_problems`, only when that file's `attempted` is not older than `started` and `ok` is true — a crashed crawl keeps the last run's list —, plus a `::warning title=Document search::`; the same line is then left out of **Notes**), adds **Also run for this push** (the plan's `also_why`), the **Writers archive** block (`status.json` `writers_archive`: each magazine's file, rows, Texas rows, the stories on the site and the Area 65 ones; the source's `stats.notes` — "New archive file used: …", also a `::notice` — only when `stats.changed` and a file's `imported_at` is not older than the plan step's `started` (the same rule as the commit message: not `ok`); a **CSV file to fix** line "(the older rows stay on the site)" when the source failed; its `stats.warnings`, which are left out of **Notes**), **Reminders** (`status.json` `reminders`, one `::notice`), warns "Translation is not working" when texts are pending but none were translated, lists **Notes** (up to 2 `stats.warnings` per source that still updated, e.g. one YouTube feed answering 404; not the writers archive's, the bulletin's or the events' — `announcements` and `manual_events` repeat their `stats.errors` there, which come under *… files to fix*), **Settings problems** (`status.json` → `problems.meeting` / `problems.recurring_events` / `problems.ics_feeds` / `problems.price_changes` / `problems.content_events` / `problems.translations` / since round 39 `problems.timezone` — a glossary.yml / overrides.yml that could not be read: the cache is kept and nothing new is translated until it is fixed; each settings entry build_data skipped or corrected — e.g. a `meeting: skip_dates` value that is not a meeting day — also a yellow `::warning`), **Items left out** (since round 39: `status.json` `problems.items` — a raw item whose `extra` is not a mapping, or an event a build step failed on, left out alone instead of stopping the build; one `::warning title=Items left out::`), **Translation problems** (since October 2026 a heading of its own, cut out of `problems.translations`' line: `status.json` `translations.problems` — a translation memory that could not be read and was moved aside (`cache.json.bad-<UTC time>`), or a model that could not be installed: a failed download, which the next run simply tries again, or a checksum (`MODEL_SHA256`) that does not match, which needs a person; each a `::warning title=Translation problem::`), **Other calendars (optional, informational)** (`status.json` → `feeds`: each `sources.ics_feeds` entry's state, HTTP status, events and duplicates, and its `notes` as *Check:* lines — each also a `::notice`; a feed that a site's bot protection blocks is only a `::notice`, and feeds are **never** part of `health`, so they never open the "stopped updating" issue) and **New podcast feeds found** (`stats.discovered_feeds` of the podcasts source, plus a `::notice`); the **Daily quote** line (the day of each quote in `data/site/quote.json` after this run: "Grapevine Sep 29 · La Viña Sep 29"), **Bulletin files to fix** / **Event files to fix** (`stats.errors` of `announcements` / `manual_events`, at most 10 each, each also a `::warning`: a file that could not be read, or that links a file not saved next to it — the rest still updated) and **Scheduled bulletin posts** (`status.json` → `scheduled`: "2027-02-01 — Title (content/bulletin/x.md)" or "(Google Drive: name)", plus one `::notice`) and, since round 49, **Magazine covers** (`status.json` `covers_watch`, only when this run rebuilt `status.json` — its `generated` not older than the plan step's `started`: each recent issue whose cover is not in the committee's Drive covers archive, "save it as GV_2027-01_January.jpg in …/photos/AAGrapevine_covers/2027 (create the folder 2027 first) — full-size picture: …" — listed only when this run also read Drive in full, `drive_complete` with a `drive_attempted` not older than `started`; "just out" while it is not `ready` —, and the newest issue whose cover the site could not read (`site_gap`); "(Drive was not read in full by this run …)" after a partial read; one line "every recent issue's cover is in the committee's Drive (N checked)" when nothing is missing; one `::notice title=Magazine cover missing::` when something needs a person — never a warning); and passes the sources that are `ok: false` with no success for **7+ days** (or never) to the `report` job as the job output `health` (one line of JSON; since November 2026 also `quote_days`, `tz` = `site.timezone` and `alarm` = `site.morning_alarm`, for the missed-mornings issue; since round 49 also `covers`, for the missing-covers issue: null unless this run rebuilt `status.json` and it has a `covers_watch`, else `{checked, unrecognized, issues}` — `checked` true only when this run read Drive in full, `issues` the `covers_watch` rows as they are; it comes before `quote_days` in the line). |
| Report | Job `report` — "Report sources that stopped updating, and updates that keep failing" (needs `sync`, `tests`, `build-deploy` and `publish`, `!cancelled()`, only on `main`, `permissions: contents: read, issues: write, actions: read`; since November 2026 a sparse checkout of `scripts/` without credentials). Step 1 keeps **one** issue *"A content source has stopped updating"* — opened when the first source crosses 7 days (GitHub e-mails the repository's watchers), with advice per source (`HINTS`: `drive`, `instagram`, `writers_archive`; `UNCHECKED` for a source not checked; else the generic line), body silently edited after every run, a comment only when a *new* source joins (hidden marker `<!-- failing-sources: … -->`), closed automatically when all recover. Error texts are put in code spans so `@handles` in them never notify GitHub users. Step 2 (since October 2026) keeps **one** issue *"The website update keeps failing"*: it reads each job's result (`failure`, or `cancelled` — a job that hit its `timeout-minutes` is reported so here), and compares with the previous Website update run that completed (`gh api …/workflows/update.yml/runs?status=completed`, skipping this run and runs `cancelled` / `skipped` / `neutral`; `timed_out` and `startup_failure` count as failed): a run started by the schedule or by `github-actions[bot]` (the Morning check) that fails right after a failed run opens it (advice per job: `HINTS` `sync`, `tests`, `build`, `publish`); later failures edit its body silently (hidden markers `<!-- failing-jobs: … --> <!-- failures: N -->`) and comment only when a new job fails ("Now also failing: …"); a run where every job succeeded closes it ("The website update works again: this run published the site (…). Closing automatically."); a run a person started never opens it. Step 3 (since November 2026, only while `site.morning_alarm` is true — GitHub's schedule alone can run late; `python3 -m scripts.ops.report_issues mornings`, after a credential-less sparse checkout of `scripts/` — the job installs nothing; `permissions: contents: read` for it) keeps **one** issue *"The daily quote missed the morning goal"*: it reads `health.quote_days` (= `status.json` `quote_days`) and judges each morning like `/status/` (`freshness.js` `quoteMorning`): **met** when both quotes came in by `goal_at`, **missed** when `goal_at` has passed without both, **pending** before it (skipped). The missed mornings in a row up to the newest decided one: 2 (`MISSED_IN_A_ROW`) open it (a table of the mornings in Central time, and what to do: the morning alarm's history at cron-job.org — 401 expired key, 404 wrong address —, the Morning check's runs, a quote late at the source); a further missed morning edits it silently (marker `<!-- missed-mornings: … -->`; the same mornings again: no edit); the first morning that meets the goal closes it ("The daily quotes of … came in by the goal (…). Closing automatically"). Step 4 (since round 49, the last; `python3 -m scripts.ops.report_issues covers`, `if: needs.sync.outputs.health != ''`) keeps **one** issue *"A magazine cover is missing"*: it reads `health.covers` (above; none → nothing, not even a `gh` call) — the committee's Drive covers archive (`photos/AAGrapevine_covers/<year>/`, `photos/AALavina_covers/<year>/`) can only be filled by a person, since the update only reads Drive. Due: a row with `drive` "missing" and `ready` on a `checked` run (a cover the issue already lists stays due while it is still missing), and a row with `site_gap`, whatever `checked` says. A run that is not `checked` adds no Drive cover, keeps the listed ones unless their row says "found", and leaves the issue as it is when a listed one is no longer among the rows. Its text, for the owner of the Drive: per cover **Save it as** (`file`, in a code span), **In this Drive folder** (`folder`, linked by `folder_url`; with `year_folder` false "create a folder named just 2027 there first"), **The cover, full size** (`picture`, with `picture_size`; a cover the site shows without a `picture` — taken before round 49 —: "it is the picture on the editor's letter"; else "the magazine's website does not show it yet"), **Where the magazine shows it** (`letter`, online since `online`); a site gap gets its own part ("no-portrait": the site tries again once a day for about a week, so it often fixes itself; "no-letter": a developer should look at `articles.py`); then **What to do** and, when `unrecognized`, a note. Text from the data is escaped (links http(s) only and percent-encoded; `@` broken so nobody is mentioned). It is edited silently when the hidden markers change (`<!-- missing-covers: drive:gv:2027-01,site:… -->` and `<!-- covers-detail: drive:gv:2027-01:p -->` — `p` / `-`: the picture known or not; never a whole-body compare, the run's link changes every run), comments only when a new entry joins ("Now also: …"), and closes with "Every magazine cover listed here is in place: … Closing automatically (…)" when nothing is due. What counts as missing is decided in the build: `status.json` `covers_watch` ([DATA_SCHEMA.md](DATA_SCHEMA.md), `scripts/sync/cover_watch.py`). All steps `continue-on-error` (the checkout too): never fail the run (e.g. Issues disabled). Tested by `tests/test_automation.py` → `FailingUpdates` and `tests/test_report_issues.py` (the covers issue: `CoverIssue`, `CoverWiring`; with `tests/test_cover_watch.py` and `tests/test_sync_health.py` → `CoverWatch`). |
| Tests | Job `tests` — "Test the code before publishing" (since October 2026; needs `sync`, `!cancelled()`, only on `main`, `contents: read`, 45 min — 30 until December 2026; about 17 to 30 minutes on GitHub in December 2026, setup included): checks out `needs.sync.outputs.commit`, the very commit the build job builds; step *Fingerprint the code* fingerprints every file in git but the bot's, the committee's and the documentation (`git ls-files -s -z -- . ':!data/raw' ':!data/site' ':!data/state' ':!data/translations/cache.json' ':!src/assets/cache' ':!content' ':!config' ':!data/translations/glossary.yml' ':!data/translations/overrides.yml' ':(exclude,glob)*.md' ':!docs' ':!how-to' \| sha256sum`; the log line `Code fingerprint: …`; `data/geo`, `tests/` with its fixtures, the workflows, `NOTICE`, `LICENSE` and the Markdown pages in `src/` stay in); `actions/cache/restore` of `.cache/tests-passed` with key `tests-passed-v1-<fingerprint>` — a real restore of its one small file, not `lookup-only` (removed in October 2026: reading the pass back counts as using it, so the daily runs keep the entry alive and the tests do not run again unattended after GitHub's 7-day eviction on unchanged code): a hit → "The tests passed already for this code (content, settings and the bot's data may have changed since) — not run again." in seconds, and the log line `The pass: <UTC time> run <run id> commit <sha>` (the file's content); a miss → Python 3.12 + `requirements.txt`, Node 22 + `npm ci` (for the tests that run the site's JavaScript), `python -m scripts.ops.gate_tests` (every test of `tests/` but `DATA_TESTS`, `CONTENT_TESTS` and `LIST_CHECKS` — 80 of them on 6 October 2026; no translation models, so those tests skip), then `passed.txt` (`<UTC time> run <run id> commit <sha>`) is saved under that key (`continue-on-error`). `gate_tests` prints "Running N tests (M left to the Code check: they judge the day's data, the committee's own files or the documentation)." and writes "### Tests before publishing" to the run summary ("All N tests passed (M skipped) — the website may be published." and "Left to the Code check (they judge the day's synced data, the committee's own files or the documentation, not the code): N." / "**N of M tests failed — the website was NOT published** (the live site keeps the version before). The failing tests (the job's log says why):" with each failing test — " — it read the committee's files: …" when a Python audit hook (`sys.addaudithook`, events `open`, `os.listdir`, `os.scandir`) saw it, its class's set-up or its module read one of `COMMITTEE_FILES`; the site's JavaScript run in Node is not seen — and one of two lines of advice, "None of them was seen reading the committee's own files …" or "K of them read the committee's own files or the documentation …" / "**No tests were found — the website was NOT published** …") and `::error title=Tests failed — not published::` when it fails (exit 1; no test found is no pass). The daily data runs and every commit of content, settings, translation fixes or documentation leave the fingerprint as it is and skip the tests; a commit of code — scripts, templates, texts, tests, a workflow, `data/geo` — makes its run test. So no test the gate runs may judge the day's synced data (`DATA_TESTS`) or what the committee edits and the documentation (`CONTENT_TESTS`): such a test would fail only on the next unrelated change of the code and keep every run from publishing until that file was fixed; the Code check runs them and goes red on the push that made the slip. `test_automation.GateLists.test_no_gated_test_judges_the_committees_files` (a `LIST_CHECKS` entry: since November 2026 run only by its own workflow, `gate-lists.yml` — *Gate list check*, below; the Code check and every other run of the tests skip it; 4 to 10 minutes) keeps the lists complete: it copies the repository (the files git knows, `node_modules` linked) into min(6, CPUs) copies, makes `tests/committee_edits.py`'s committee-like edits and slips in each and deletes the documentation, runs every gated test again there, and re-checks a failure in the repository itself (a test that fails there too is not blamed on the edits). Tested by `tests/test_automation.py` (`Publishing`, `GateTests`, `GateLists`). |
| Build | Job `build-deploy` — "Build website" (named "Build & publish website" until October 2026, when publishing moved to its own job): needs `sync`; runs when sync succeeded, **failed or timed out** (`!cancelled()`: not when a person cancels the run) and only on `main`, so the site always rebuilds the last good committed data. Checks out the sync job's output `commit` (the data commit it pushed, or the commit it checked out — the very commit the tests job tests; `main` when it names none) → names it (output `commit`) → `npm ci` → `actions/configure-pages` → `PATH_PREFIX` = `base_path` with exactly one leading and trailing slash (`/aagrapevine/` for a project site, `/` for a custom domain or a `user.github.io` repo) and `SITE_URL` = `base_url` without trailing slash → `I18N_STRICT=1 POSTER_SHARE=1 BUILD_WARNINGS=$RUNNER_TEMP/build-warnings.txt LASTMOD=1 LASTMOD_STORE=.cache/lastmod/lastmod.json LASTMOD_CHANGED=$RUNNER_TEMP/lastmod-changed.json npx @11ty/eleventy` (Tailwind runs inside the build; a UI string missing from `src/_i18n/` fails the build, so Pages keeps the previous site instead of showing a raw key such as `home.spotlight.title`; `POSTER_SHARE` makes each `/monthly/YYYY-MM/` page name its own `share.png` as its preview picture; `BUILD_WARNINGS` collects the build's warnings, `eleventy/build-warnings.js` — no `STRICT_BUILD`, so a warning never stops publishing; since October 2026 `LASTMOD=1` makes `eleventy/lastmod.js` give each sitemap page its `<lastmod>` against the last publish's `lastmod.json` (`LASTMOD_STORE`, restored just before by *Bring back the sitemap dates of the last publish*: `actions/cache/restore`, path `.cache/lastmod`, key `lastmod-v1-<run_id>-<run_attempt>`, restore-keys `lastmod-v1-`, `continue-on-error`; no file there → the live `/lastmod.json`, which GitHub Pages' cache may serve stale for a while after a deploy — why the cache comes first), write `_site/lastmod.json` (not after an unreadable store: no page dated, nothing written) and the IndexNow list `LASTMOD_CHANGED` = `{site, changed: [absolute URLs], total, dated_now, previous: ok|missing|error, from: store|live, version_changed}` — never a failure; both builds set the three) → since October 2026 *Set up Python (for the posters' share pictures)* and *Make the monthly posters' share pictures* (both `continue-on-error`, the second 5 min: `pip install -r scripts/ops/requirements-browser.txt`, then `python -m scripts.ops.poster_share _site`, about a minute) → *Build the website again without the share pictures (only when they could not be made)* (`success() && steps.posters.outcome != 'success'`: deletes `*/monthly/*/share.png`, builds without `POSTER_SHARE`, `::warning title=Share pictures::`). A sanity step (*Check the build*) fails the deploy if `index.html`, `es/index.html` or any stylesheet at the top of `src/assets/css` (`main.css` and the area sheets bingo, booth, expenses, monthly, orientation, presentations, report) is missing from `_site/assets/css/` ("The stylesheet X was not built."), warns above 900 MB, warns (never blocks) when `build.json` is missing — the Morning check could not see that build (`check.yml` fails on it instead) —, and prints the build's warnings and adds **Build warnings (N)** (the first 50) to the run summary, still passing; since October 2026 it also adds **Sitemap dates:** ("N of T page(s) got this build's date (their content changed since the last publish)", the first-run line "all T pages got this build's date: no lastmod.json was published yet (the first time)" or the unreadable-store line "no page got a date this time: … — no IndexNow list either; the next run compares with the last good one") and a `::warning title=Sitemap dates::` when the previous store was read, `version_changed` is false and more than 30 pages got the date. Then *Work out which pages to tell search engines about (IndexNow)* (`id: indexnow`, `continue-on-error`): the key file `_site/<key>.txt` that holds its own name (`src/pages/indexnow-key.11ty.js`, from `site.search_engines.indexnow_key`) + `LASTMOD_CHANGED` → `{host, key, keyLocation: <site>/<key>.txt, urlList}` (only URLs under the site, unique, ≤ 2,000 — IndexNow takes 10,000, but the request reaches the publish job in an environment variable, which Linux caps at 128 KB, about 2,300 addresses; a longer list sends its first 2,000) as the job output `indexnow` ("" = nothing to send). Then *Hand the sitemap dates to the publish job* (`actions/upload-artifact`, `_site/lastmod.json` as `lastmod-store`, `retention-days: 1`, `if-no-files-found: ignore`, `continue-on-error`) and `upload-pages-artifact`; publishing is the next job. |
| Publish | Job `publish` — "Publish to GitHub Pages" (needs `build-deploy` and `tests`; only when both succeeded, `!cancelled()`, on `main`; `pages: write`, `id-token: write`, environment `github-pages`): first *The tests passed on the commit that was built* — `::error title=Not published::The website was built from <sha> but the tests ran on <sha> (a change arrived between the two) — nothing was published; the next run publishes.` when the two jobs' `commit` outputs differ —, then `actions/deploy-pages`. A failing test or build therefore never goes live: Pages keeps the previous deployment. Since October 2026, last: *Tell search engines which pages changed (IndexNow)* — `if: steps.deployment.outcome == 'success' && needs.build-deploy.outputs.indexnow != ''`, `continue-on-error`, 2 min: `curl -X POST https://api.indexnow.org/indexnow` (`Content-Type: application/json; charset=utf-8`, `--max-time 60`) with the build job's request; the summary line "**IndexNow:** N changed page(s) sent … — HTTP <code>: <meaning>" (200/202 received, 400 bad request, 403 key not found yet, 422 addresses not matching the host, 429 too many requests, other = no answer) ("could not be sent" for HTTP 000) and `::warning title=IndexNow::` for anything but 200/202, on a line of its own after the answer's text; always exit 0. Then the sitemap dates of the site just published: *Fetch the sitemap dates of this site* (`if: steps.deployment.outcome == 'success'`, `continue-on-error`: `actions/download-artifact` of `lastmod-store` into `.cache/lastmod` — it fails on purpose when the build handed none over) and *Keep the sitemap dates for the next run* (only when that download succeeded too, `continue-on-error`: `actions/cache/save`, key `lastmod-v1-<run_id>-<run_attempt>`), so only a site that went live becomes the one the next build compares with. |
| Permissions | Workflow default `contents: read`; `sync` gets `contents: write`; `build-deploy` gets `pages: read` (the Pages settings); `tests` `contents: read`; `publish` gets `pages: write` + `id-token: write`; `report` gets `issues: write` + `actions: read`. These job-level `permissions` work with the repository's default read-only *Workflow permissions* setting — it does not need to be changed. Every `actions/checkout` in every workflow uses `persist-credentials: false` (zizmor's `artipacked` audit is clean); only the data-commit step logs in, see *Commit*. |
| Pinned actions | Since November 2026 **every** action is pinned to a full commit SHA with its release as a `# vX.Y.Z` note (`uses: actions/checkout@<40-character commit> # v7.0.1`): `actions/checkout` v7, `setup-python` v7, `setup-node` v7, `cache` v6 (restore/save), `configure-pages` v6, `upload-pages-artifact` v5, `deploy-pages` v5, `upload-artifact` v7 / `download-artifact` v8 (the sitemap dates), and the one action from outside GitHub, lychee's (`link-check.yml`). A moved tag can never change what runs. Dependabot's monthly `chore(actions)` pull request moves each commit and its note together (it rewrites a `# vX.Y.Z` note that names the pinned commit's release — keep the note in that form). To pin a new action by hand: `git ls-remote https://github.com/<owner>/<action> 'refs/tags/v7*'` and use the commit of the newest `vX.Y.Z` tag. `tests/test_automation.py` → `Pinned` checks that every `uses:` is pinned this way and that one action is at one commit in every workflow. |
| Gate list check | Since November 2026 `gate-lists.yml` — "Gate list check": `tests/test_automation.py` → `GateLists` (every test the publish gate runs, again, in copies of the repository with committee-like edits and, since round 55, the data the sync makes of them — 4 to 10 minutes) with `GV_GATE_LISTS=1`; every other run of the tests skips it (the Code check's offline tests, a local run). Triggers: every pull request (no path filter: a change of the code alone can make a gated test read the committee's files), a push to `main` on the paths `check.yml` watches (kept equal by the test), `schedule: "43 9 * * *"` (nightly), and Run workflow. `contents: read`, 25 minutes. A red ✗ never touches the site: it names the gated test that judges the committee's files (give it data of its own, or list it in `CONTENT_TESTS`). Tested by `tests/test_automation.py` → `GateListsWorkflow`. |
| Linting | `actionlint` (with shellcheck) passes on all five workflows (six since `gate-lists.yml`, November 2026): `pip install actionlint-py shellcheck-py`, then `actionlint -shellcheck <path to shellcheck> .github/workflows/*.yml`. (On Windows, actionlint's own shellcheck call can hang on `update.yml`, also before these changes: there, lint with `-shellcheck=` and run shellcheck on each step's script — fed with LF line ends — instead.) |

> **60-day rule.** GitHub disables scheduled workflows in public repos after 60 days without
> repository activity. The daily data commits are activity (the envelope timestamps change every
> run; the morning refresh commits every day too, the quote changes), so this does not happen while
> the jobs work. If the job had been failing for two months, re-enable it under
> **Actions → Website update → Enable workflow**. (Never add an API "enable workflow" keepalive: GitHub
> then sends the failure e-mails to whoever re-enabled it — the bot.)

### `morning.yml` — Morning check (new day by 5:30 AM)

Puts the new day and both daily quotes on the site by the goal — `site.morning_goal` in
`config/site.yml`, default 05:30 Central — every day, although GitHub starts scheduled runs hours late
(see *Schedule* above): a run started through the API (`workflow_dispatch`) starts within seconds, and a
morning refresh is live about 3 minutes later.

| Aspect | Behaviour |
|---|---|
| Triggers | **GitHub's schedule** — the main way while no morning alarm is set up (November 2026; `site.morning_alarm: false`): `schedule: "25 0-11,19-23 * * *"` — plain UTC (no `timezone:` key), 25 past every hour from 19:25 to 11:25 UTC = 2:25 PM–6:25 AM CDT / 1:25 PM–5:25 AM CST, never on the hour. **GitHub's cron delay:** GitHub starts scheduled runs when it has room — in September–November 2026 4–12 hours late — and drops many altogether: in the week of November 20 it ran only 2–3 of these 15 hourly firings a day (the others never started), mostly late in the evening (9:38 PM, 10:19 PM CST) or after midnight. So a run of the schedule that comes **up to 5 h 45 min before the window** (`WAIT_MAX` = 20700 s before `WINDOW_OPENS` = 02:00 Central = goal − `WINDOW_BEFORE`) **waits** for it in job `wait` (a `sleep`, 355-minute job, no permissions; free on a public repository), and job `update` then does the morning's work with its own 240 minutes: the new day at once, then the magazines every 10 minutes from 2:00 AM. Any one firing GitHub delays into the evening is enough for the next morning; the line starts in the early afternoon so that firings 4–8 hours late reach every evening hour from 8:15 PM Central time (CDT in summer, CST in winter: `WAIT_MAX` is counted back from 2:00 AM local time), and every hour from 2 to 5 AM gets firings on time and late (`tests/test_morning.py` checks both). A firing on time in the afternoon finds today's build live and is a 5-second no-op (deleted the next day). One run sleeps at a time: a later scheduled run that finds another sleeping in job `wait` (job `look` lists the in-progress runs' jobs, `permissions: actions: read`) does not wait too (it goes on to job `update` at once, which puts the new day up when the live build is still yesterday's — but when today's build is already live before 2:00 AM, only a quote is missing and nothing else is due, job `look` says `skip=true` and job `update` is skipped: it would only say "too early to ask"; the sleeping run asks at 2:00 AM); one that comes in the evening when the full daily update is due does not wait either (the next job starts it now — by 2 AM the 1st of the month would be over), while one that comes after midnight, before 2:00 AM, waits for 2 AM that same day and its check then starts it (since November 2026; before, such a run on the 1st neither waited nor started it). On the day clocks spring forward there is no 2:00 AM: the window then opens at 08:00 UTC (the offset before the change), as `morning_check.py`'s does. Run workflow never sleeps. **The morning alarm** (to add later: see [Set up the cron-job.org alarm later](#set-up-the-cron-joborg-alarm-later)) presses Run workflow at 4:30 AM Central — the sure way while GitHub runs late; with it set up, `site.morning_alarm: true` turns on the issue *"The daily quote missed the morning goal"*. **By hand:** Actions → Morning check (new day by 5:30 AM) → Run workflow; input `check_only` (look and say, start nothing). |
| Concurrency | Since November 2026 on job `update` only (group `morning-check`, `cancel-in-progress: false`): one check at a time puts the day up — a second one's update job waits until the first has ended, then finds the work done (`morning_check.py` reads the live site first and does only what is still missing); a third replaces the waiting one (GitHub keeps one waiting job per group), which does the same work. Jobs `look`, `wait` and `tidy` take no turns, so a run sleeping in `wait` for hours holds up neither a person's Run workflow nor the morning alarm (with the group on the whole workflow they waited behind it, and a later firing cancelled them). |
| Job `look` | "Is today's update already on the site?" — 5 minutes, `permissions: pages: read, actions: read` (the second for the one-sleeper rule, *Triggers*), no checkout: the site's address from `gh api repos/:repo/pages` (a custom domain included), then `curl -fsS --max-time 20 --retry 2 <site>/build.json?check=<epoch>` (the query keeps GitHub Pages' 10-minute cache from answering with an older copy) and `jq`: **done** when `day`, `quotes.gv` and `quotes.lv` are all today in Central time — the same test as `is_done()` in `scripts/ops/morning_check.py` (a unit test runs both on the same files); **full** (the reason, or empty) when the full daily update is due — `build.json` `full` before midnight on the 1st of the month (Central) or more than 30 hours ago, the same rule as `full_run_reason()` (a unit test runs both at fixed moments, across daylight saving). Done and nothing due → one summary line ("Nothing to do: today's update (built 4:34 AM CDT, with today's Grapevine and La Viña quotes) is on the site."), and the next job is skipped. |
| Job `update` | "Put today's update on the site" (the name `UPDATE_JOB` and the tidy job rely on) — when `look` did not say done (also when `look` itself failed: the script reads the live site again), or said the full update is due; 240 minutes; `permissions: actions: write, contents: read`; checkout without credentials, Python 3.12 with a pip cache of its own (`cache-dependency-path` also names `morning.yml`, so it never stands in for the full cache the other workflows share), only the five packages it imports (`requests`, `beautifulsoup4`, `lxml`, `protego`, `PyYAML`, at the versions `requirements.txt` allows — a problem with the update's translation or PDF tools never stops the morning), then `python -m scripts.ops.morning_check [--check-only]` with `GH_TOKEN` (the built-in token), `SITE_URL` (from `look`), `CHECK_ONLY`, `SCHEDULE`. A check that started, followed and asked nothing writes `idle=true`: the step "Nothing to do (deleted a day later)" then runs, and `tidy` finds the run by it. |
| What the guard does | 1. Reads the live `build.json`; done → a summary, and step 5. 2. A Website update run **waiting** in the queue → it follows that one and never dispatches (in the `update-deploy` group a new run would replace the waiting one). A Website update run already **running** when the guard is about to dispatch (steps 3 and 4), or while a run waits behind it — the full daily update (on the 1st an earlier check's step 5 starts it), a push's, a person's long crawl — is followed first, for as long as the check may still act (up to 170 minutes, `GUARD_MAX`): the group runs one at a time and `cancel-in-progress` is off, so a refresh dispatched now would only wait behind it — for a full update or a crawl longer than the 45 minutes a followed run has — and every mode reads the daily quotes and builds the new day. Once it has ended the guard reads the site and the queue and decides again: a refresh only for what that run did not bring (a quote the magazine's page already showed is not asked again; its look at the pages counts from when it started); a run that failed is noted (*Waited for*) and the guard goes on with its own refresh. Still running at 170 minutes → a red ✗ when today's build is not on the site, a yellow note when only a quote is missing. 3. The live build is not today's (or cannot be read) → `workflow_dispatch` of `update.yml` with `{"morning": "true"}` and `return_run_details: true` (the 2026 API answers with the run id; a 204 or a refusal of that field — then sent again without it — is followed by a look at the newest `workflow_dispatch` runs named "Morning refresh: new day and daily quote"); it follows the run every 20 s for up to 45 minutes (a run that GitHub cancelled because a newer one took its place is followed to that one, up to 3 times), then reads `build.json` every 15 s for up to 5 minutes until it shows that run's build (its run id, or a build made after the run was created); a finished run the site does not show is "Cannot confirm" — never a reason for another run. 4. Today's build is up but a magazine's quote is not today's: from 3 h 30 min before the goal (`WINDOW_BEFORE`; the magazines usually publish the new quote about 2 AM Central) to 90 minutes after (2:00–7:00 AM; 4:00–7:00 until October 2026) it asks **only that magazine's** home page, every 10 minutes (`quote.peek`: the date read from the quote's heading; nothing is written), and starts the morning refresh again once the quote is out — never a question sooner than 10 minutes after a run it started or followed read the pages. Before the window it stops (a later check asks). A check that begins after the window (a late schedule, or Run workflow) asks once, and brings the quote if it is out; otherwise — and at the end of the window — a yellow note that says when the magazine was last asked. In steps 3 and 4 together a check starts at most 3 morning refreshes (`MAX_RUNS`; each reads both magazines' home pages), never two in a row without 10 minutes between them, and nothing — no refresh, no question — after 170 minutes (`GUARD_MAX`), so its last refresh still ends inside the job's 240 minutes; today's build still not there after that is a red ✗. "Today" is the Central day of each moment: a check still running at midnight (a late evening firing, a run that waited in the queue) works for the new day from then on — the new day's build is today's, and a late quote right after midnight is too early to ask (the morning's checks ask); its summary is about the new day, with a *Began* row. 5. Once today's update is on the site — also when it already was, or a waiting run or another update brought it — on the 1st of the month (Central) when no full update has run since midnight, and whenever no full update has run for 30 hours (GitHub skipped or failed one), it dispatches `update.yml` with no inputs — the full daily update — without following it; never while a Website update run waits in the queue or runs (any but a morning refresh: it may be a full one), and not again within 12 hours of a full update started by Run workflow after the last full update (`FULL_RETRY_AFTER`; "a full update" = a `workflow_dispatch` run whose title starts with "Full update" or "Nightly full update" — `is_full_title`, `FULL_TITLES`; a quick, midday, evening or morning refresh never counts: a full update that fails is tried again the next morning, not at every hourly check). "The last full update" is the live `build.json` `full` = `status.json` `full_update`: the newest `attempted` of the sources only the full run reads (`run_all.FULL_ONLY`: YouTube, Instagram, editorial, Weekly Open, audio_project, meetings, external events) — no state file of its own; this checkout's `status.json` only when the live site cannot say. |
| Run summary | "## Morning check — Tuesday, September 29 (Central time)", then "✅ Today's update is on the site since **4:34 AM CDT** — goal 5:30 AM." (a check that saw it arrive) or "✅ Today's update is on the site — the latest build is from **1:00 PM CDT**." (it was already there: that build may be a later one, so nothing is said about the goal) and a table: the new day (built at), each quote's day, the Website update run (link, duration), what started the check, the full daily update (started, why). Annotations: `::warning title=After the goal::` (a check saw it go live after the goal), `::warning title=A daily quote is late at the source::` (not out when last asked — the note gives that time; the site shows yesterday's quote labelled "Yesterday"), `::warning title=A daily quote could not be read::` (the page showed it, the refreshes did not bring it), `::warning title=Cannot confirm::` (the run finished but the site did not show it within 5 minutes — never a second dispatch for that), `::warning title=An update is still running::` (a run the check did not start was still running at 170 minutes, today's build on the site), `::warning title=A daily quote is waiting for an update::` (the page showed it; the run the check waited for did not bring it, and the 170 minutes were over), `::error title=Morning update failed::` with the run's link. A *Waited for* row names a running run the check followed that did not end well. |
| Exit codes | **0** — today's update is on the site, or only a quote is late at the source (also while a run the check did not start is still running), or a finished run is not shown yet ("Cannot confirm"), or `--check-only`; **1** — an update run the check started or found waiting failed, or did not start or finish within 45 minutes, or today's build was still not on the site after 3 morning refreshes or 170 minutes — a run the check did not start still running then included (a red ✗: GitHub e-mails whoever started the check — for the alarm, the owner of its key; the runs the guard starts are the bot's, and GitHub e-mails nobody about those, so the guard follows them and fails itself); **2** — no token, repository or site address. |
| Job `tidy` | "Tidy up old runs that had nothing to do" — after `look`, `if: always()`, `permissions: actions: write`, no checkout, bash + `gh api` + `jq`: lists this workflow's own runs of the week before yesterday (`status=success`, `created` up to 24 hours ago — checked again with `jq`) and deletes those whose "Put today's update on the site" job was **skipped** (pure no-ops) or ended at its step "Nothing to do (deleted a day later)" (`IDLE_STEP`: it started, followed and asked nothing — the update was already there, or it was too early to ask a magazine); never a failed run, never one that started or followed an update or asked a magazine, never another workflow's run; at most 50 a run; a problem — the runs or a run's jobs cannot be listed, a run cannot be deleted — is only a `::notice`. |
| `/build.json` | `src/pages/build-info.11ty.js`: `{v, built, day (the build's Central day), tz, quotes {gv, lv} (the days of the quotes on the home page), data (status.json generated), full (status.json full_update: when the last full update ran), run (GITHUB_RUN_ID), version, commit}` — not linked, not in the collections, sitemap or search; `update.yml` warns and `check.yml` fails when it is missing. |
| Failure modes | A magazine late → the new day goes up at once, bounded polling, a yellow note, the site labels the older quote "Yesterday", the later updates pick it up. No scheduled run comes between 8:15 PM and 4:50 AM (GitHub dropped them all) → the morning is late; with no alarm set up, nothing more happens (no issue). Once the alarm is set up: the alarm fails (401 expired key, 404, cron-job.org down) → cron-job.org e-mails its owner; the schedule still runs (late, or not at all); with `site.morning_alarm: true`, two missed mornings in a row open the issue *"The daily quote missed the morning goal"*. Website update fails or never starts → exit 1 (red). The site cannot be read → the refresh is started anyway, then "Cannot confirm". A Website update run already running (the full daily update, a long manual crawl) → the guard follows it instead of queuing a refresh behind it, then starts one only for what it did not bring; one still running after 170 minutes → red when today's build is not on the site (a 300-minute crawl started in the evening delays the morning: start those in the morning), a yellow note when only a quote is missing. Website update disabled → the dispatch is refused → exit 1 with "Enable workflow". If the guard itself crashes before following a run it started, a failed update shows only on `/status/`. |

### Set up the cron-job.org alarm later

**Not set up yet (November 2026).** GitHub's own schedule puts the morning up meanwhile (see *Triggers* above). The
alarm makes 5:30 AM sure: an outside alarm clock presses *Run workflow* on the Morning check at 4:30 AM Central, and
a run started that way begins within seconds. Steps for the chair (about 10 minutes):

1. **The key.** On GitHub (signed in as the repository's owner, **NETA65** — a fine-grained key only reaches its
   owner's repositories): profile picture → **Settings → Developer settings → Personal access tokens → Fine-grained
   tokens → Generate new token**. Name `Morning alarm (cron-job.org)`; expiration **1 year** (put a reminder in the
   calendar to renew it); **Repository access: Only select repositories → `NETA65/aagrapevine`**; **Permissions →
   Repository permissions → Actions: Read and write** — nothing else (Metadata: Read-only is added by itself).
   Generate, and copy the key (it starts with `github_pat_`). It is shown once.
2. **The alarm.** At [cron-job.org](https://cron-job.org) (free account) → **Create cronjob**:
   - **URL:** `https://api.github.com/repos/NETA65/aagrapevine/actions/workflows/morning.yml/dispatches`
   - **Schedule:** every day at **04:30**, time zone **America/Chicago**.
   - **Advanced → Request method:** `POST`; **Request body:** `{"ref":"main"}`
   - **Advanced → Headers:** `Authorization: Bearer <the key>` · `Accept: application/vnd.github+json` ·
     `X-GitHub-Api-Version: 2022-11-28` · `Content-Type: application/json`
   - **Notifications:** e-mail on failure.

   The key lives **only** in that `Authorization` header at cron-job.org — never in the repository, a workflow, a
   secret or an issue.
3. **Test it:** cron-job.org → the job → **Test run**: the answer must be **204**. Actions → *Morning check (new day by
   5:30 AM)* then shows a run "Morning check (started by NETA65)". (401 = the key is wrong or expired; 404 = the
   address is mistyped, or the key does not reach this repository; 422 = the body is not `{"ref":"main"}`.)
4. **Turn on the alert:** in `config/site.yml` set `morning_alarm: true` (under `morning_goal`). From then on two
   mornings in a row that miss the goal open the issue *"The daily quote missed the morning goal"* (usually: the key
   expired). The mornings before you switch it on never count: the first build that sees it notes the time
   (`data/site/status.json` `morning_alarm_since`), so a late week before the alarm opens no issue.

Nothing else changes: the schedule stays as the backstop, and a run that finds today's update already there does
nothing. If the key ever leaks: delete it on GitHub (same page), make a new one, paste it at cron-job.org. README →
10 d has the longer story.

### `monthly-digest.yml`

Sends **last month's** digest, once. Scheduled tries run five times a day on the 1st–3rd
(`7 8,11,14,17,20 1-3 * *` UTC = 3:07 AM – 3:07 PM CDT / 2:07 AM – 2:07 PM CST on time). GitHub starts them
4–6 hours late, sometimes more (4–12 in November 2026), so they are set 4 hours early; the 20:07 try comes after noon Central even
on time, so the 3rd's last try (send with the data there is) always happens.

Except for a preview, the first step (`check`) stops the run unless the four secrets `SMTP_SERVER`,
`SMTP_USERNAME`, `SMTP_PASSWORD` and `DIGEST_TO` exist. A scheduled try then goes on only on the 1st–3rd
**Central** day, from 7 AM Central (`TZ=America/Chicago date`). Then **every** send — a scheduled try or one by
hand, since October 2026 — reads the month's markers (artifacts, kept 40 days; `gh api
repos/:repo/actions/artifacts`, which needs `permissions: actions: read`), unless the `force` input is ticked:
- `digest-sent-YYYY-MM` → done ("The 2026-09 digest was already sent — nothing to do."; by hand also
  `::warning title=Already sent::… To send it a second time, run this workflow again with "force" ticked.`);
- a `digest-sending-YYYY-MM` whose run has no later `digest-unsent-YYYY-MM` of its own → the e-mail **may** have
  gone out (the run was cancelled, timed out or broke off between the two): nothing is sent by itself, every try
  shows `::warning title=Digest send not confirmed::` with the run links, and a person decides (send with `force`
  if it did not arrive). GitHub e-mails nobody about these green runs;
- the API does not answer: `::warning title=Digest not sent yet::`, nothing is sent, and the next try checks again.

Since round 39 only the markers this workflow made in this repository count: an artifact's run (`gh api
repos/:repo/actions/runs/<id>`, asked once per run) must be a `schedule` or `workflow_dispatch` run of
`.github/workflows/monthly-digest.yml` whose code came from this repository (`head_repository_id` =
`GITHUB_REPOSITORY_ID`), from any branch — so an artifact named `digest-sent-YYYY-MM` from a fork's pull request or a
test workflow never makes the real send skip, and a run deleted since (404) counts for nothing; any other trouble
asking is "the API does not answer" above. And since the markers are kept `MARKERS_KEPT` = 40 days (the
`retention-days` of the three uploads), a month with **no** marker that ended more than 39 days ago (midnight Central
on the 1st after it) cannot be checked: `::warning title=Cannot tell whether it was sent::`, nothing is sent, and only
`force` sends it. A scheduled try sends last month only, so this stops only a send by hand of an older month.

Sending is two halves since October 2026. *Build the digest (and decide whether to send it)* runs
`send_digest --prepare "$RUNNER_TEMP/digest-send"` (the same rules as a send: it waits for the data — exit 3, a
`::notice` "Digest waits", the run stays green — while a source it reads has not been tried since the month ended,
below; the tries from noon Central on the 3rd and a send by hand pass `--stale-ok`; it saves `message.eml` and
`envelope.json`, and nothing when the month had nothing new — that month is then marked `digest-sent` with no
e-mail). With a prepared e-mail, *Mark the month as being sent* uploads `digest-sending-<month>` **before** the
e-mail goes (a failed upload sends nothing), then *Send the digest* runs `send_digest --send-prepared …`, the only
step that sees `SMTP_PASSWORD`: exit 0 (sent) or 4 (the connection broke while the e-mail was handed over: it MAY
have been sent — `::error title=The digest MAY have been sent::…`) upload `digest-sent-<month>`, so no later try
sends it again, and 4 still fails the run (*Fail the run — the e-mail may not have gone out*): check the group, and
only if it did not arrive send it with **Run workflow** (*Preview only* unticked, `force` ticked). Any other exit
(1 the server took nothing, 2 settings missing) uploads `digest-unsent-<month>` and fails the run (`::error
title=The digest was not sent::The mail server took nothing … — the next try sends it.`, *Fail the run — the e-mail
was not sent*): nothing was handed over, so the next try sends. On the 1st the Morning check starts the full daily update
early ([`morning.yml`](#morningyml--morning-check-new-day-by-530-am), step 5), so the wait is usually over by the first try.

A manual run defaults to **preview** (`--dry-run`, uploaded as the `digest-preview` artifact). It takes an
optional *month*, the month the digest **covers** (`--month YYYY-MM`). Anything typed there is passed on
(spaces removed), so a mistyped month makes `send_digest` exit 2 instead of sending another month's edition.
Unticking *Preview only* sends at once — no day / hour guard, `--stale-ok` — but **with** the marker check, and
marks the month (a month with nothing new is marked without an e-mail, as on a scheduled try). Ticking `force` too
(run title "Monthly e-mail digest: SEND AGAIN (forced, started by hand)") skips the markers: it sends the month
again. *Preview only* and `force` both ticked is a preview.
The public address comes from the Pages API (`gh api repos/:repo/pages`), falling back to `site.url`.

`scripts/notify/send_digest.py` (standard library only; PyYAML for `config/site.yml`, with a small built-in
reader as the fallback) builds the same **edition** as the `/digest/` page (`eleventy/filters/community.js`
→ `buildMonthlyDigest`, `monthlyDigestText`). Keep their rules in step:

- **edition** = ONE Central-time calendar month P, named after it (*September 2026 digest* / *Resumen de
  septiembre de 2026*). By default it is the month before the run's Central month (`edition_of` /
  `digestEdition`); `--month` / `MONTHLY_NOW` choose another. It is on `/digest/` from the first build on the
  1st of K = P+1 all through K. A date counts on its Central calendar day (11:30 PM CDT on September 30 is
  September).
- Everything is read from the **full** data files, never `whatsnew.json` (it keeps only its newest
  `WHATSNEW_MAX` = 150 entries):
  - **bulletin** (`announcements.json`): counted on the day it was added to the site — `first_seen` (its
    `date` instead when that is the same Central day, or when there is no `first_seen`), never before its
    `extra.publish` day (a scheduled post). The `date` is only the post's label: a post dated in an earlier
    month but saved later (written on the 28th, saved on the 2nd, after that month's e-mail) is in the
    edition of the month it appeared, like a committee upload, and so is one dated ahead (a notice dated
    with its event's day, saved weeks before; by that month it has usually expired — What's New dates it on
    `first_seen` too); in P, not after now + 1 day, not expired. Pinned first, then newest.
  - **events that took place** (`events.json`, any category but `committee`): starting in P (an event over
    several days counts in the month it starts) and started by now. P's committee meeting is added once it
    has started: its record, else the `meeting:` rule (`skip_dates` honoured; `events.json` drops a meeting
    once it is over). Listed with their days only (no time, no "every month", no "to be confirmed"). Never
    counted as news, so events alone never send an e-mail. `events.json` keeps only the newest 12 past
    one-off events, so a very busy month loses its oldest.
  - **committee uploads** (`drive.json`): counted on the **later** of `date` (the date the file's name starts
    with, else when the photo was taken or the file created — drive.py) and `first_seen` (when the site first
    had it: `later_of` / `laterOf`). A report named "2026-08-11 …" but added on September 25 is in the
    September digest; a photo taken on the 30th but uploaded on the 2nd is in the next one — every upload is in
    exactly one edition. Each file's row shows its own `date`. Not bulletin documents, and not dated flyers
    (events). The photos and videos of an album (`isPhotoItem`) are ONE row per album for the month: "Photos:
    Booth — 5 new photos", linking `/photos/#<album>` on the page and `/photos/` in the e-mail. The magazine
    covers (`extra.cover`: `photos/AAGrapevine_covers/<year>/`, `photos/AALavina_covers/<year>/`) are never one
    row per album: ONE row per magazine for the month ("Grapevine covers: 3 added"), linking
    `/photos/?mag=gv#covers`.
  - **magazines** (`articles.json`): the issues with stories whose `extra.pub_date` is in P (so the September
    digest features the October Grapevine, online since September 23). A story without a `pub_date` counts on
    its issue's earliest `pub_date` (`story_day_of` / `storyDayOf`) — never on `first_seen`, so the stories
    the site found at its launch never all land in one edition. Per issue: the count, all its stories, the
    free-to-read count, and whether it is the newest issue on `/read/` (a removed story does not count, as on
    `/read/`; its link is then `/read/#gv-current` / `#lv-current`, else `/read/`). Also the theme
    (`issueTheme`: the issue's own, else its stories' `issue_theme`, else the magazine's call for stories —
    Grapevine's editorial calendar, La Viña's yearly themes) and
    `digest.highlights` stories (free to read first, then members' stories; never the writers' stories).
  - **writers**: `spotlight.json` stories by Area 65 / Texas writers whose `extra.pub_date` is in P. Every
    story is in exactly one edition.
  - **podcasts, videos, documents** (`episodes`, `videos`, `pdfs`): `date` in P and not after now + 1 day.
    A YouTube upload of a podcast episode (same Central day, same title or season/episode) is folded into
    the episode as "also on YouTube".
  - **Instagram** (`instagram.json`): the magazines' posts dated in P (not after now + 1 day), per account
    (`extra.account`, else `category`; Grapevine, La Viña, then any other; La Viña first in Spanish): how
    many, and the 3 newest (their title — the caption's first line — and day, linking to the post), plus ONE
    link to the site's `/instagram/` page. The WhatsApp / e-mail texts and the e-mail's text part give only
    each account's count and that link. The file keeps each account's newest `keep_per_account` (256 since
    November 28, 2026; 130 before) posts — about 3½ months of Grapevine's and 4½ of La Viña's at their ~2 posts
    a day — so P's count holds on the page all through K (the e-mail, sent early in K, is complete).
- ONE pointer at the end: "Coming up in K" → `/monthly/K/`; it names K's committee meeting and its guest speaker
  while that meeting is ahead (`coming_speaker` / community.js `digestSpeaker`: "Committee meeting on January 20,
  2027 — guest speaker: Rick W. — “…”"). These belong to the **toolkit** and are never in the digest: the
  committee meeting's Google Meet link (on `/meetings/`, which the toolkit links to), events not over yet, the
  weekly meetings, story deadlines, La Viña's topics, the phone lines, Book of the Month, subscriptions, the daily
  quote, the Instagram accounts to follow (the digest has last month's posts).
- The intro counts, in this order: magazine stories, podcast episodes, videos, Instagram posts, documents,
  committee files, photo albums, bulletin posts (`COUNT_ORDER`, both files).
- English half, then Spanish half (La Viña first there), from the `i18n` fields build_data produced.
  `digest.per_section` items per list, then "and N more". In the Spanish half, issue labels read as in a
  sentence ("septiembre–octubre de 2026": La Viña's issues are named from their key, `issue_name`, the one
  style of read.js `issueName`) and Grapevine's issues and writers say "(en inglés)"; La Viña's say
  "(in Spanish)" in the English half. Days are written like the website (Intl): "Sat, Sep 12" / "sáb, 12 de
  sept", with the year when it is another year (`tests/test_digest_parity.py` DaySpelling). Items with the
  same date are listed in the site's order (`js_order`).
- The HTML: every section title is an `h3` (the "Coming up" box too), sub-groups are `h4`, and every text is at
  least 4.5:1 against its background (the small print is "muted", never "faint"; a test checks it).
- Subject: `Grapevine / La Viña — September 2026 digest · Resumen de septiembre de 2026` (`site.title` first).
  Multipart HTML + plain text, RFC 2047 headers, `List-Unsubscribe`, several recipients → Bcc.
- **Waiting for the data**: before sending, `data/site/status.json` must show every source it reads
  (`FRESH_SOURCES`: announcements, manual_events, drive, articles, pdfs, youtube, podcasts, instagram) tried
  (`sources[].attempted`, else `updated`) since 00:00 Central on the 1st of K. A source last tried before
  that, but within `FRESH_IDLE_DAYS` = 3 days of it, gives exit 3 and nothing is sent. An older one has
  stopped running and is not waited for (`/status/` shows it). `--stale-ok` and `--force` send anyway;
  `--dry-run` never waits and says what a scheduled send would wait for. (The morning refresh reads only the
  quick sources — on the 1st also `articles` —, so in practice the e-mail waits for the month's first full
  update: `pdfs`, `youtube` and `instagram` are read only there.)
- Sending: port 465 = SSL; any other port must offer STARTTLS, or the run stops before the password is sent
  (`RuntimeError`, exit 1). Connecting and logging in are tried 3 times on network trouble. The message is
  handed over **once**: if the connection breaks at that point, it is reported as "It MAY have been sent —
  check the mailbox or the group before sending it again" (exit 4) and never retried, because a retry could
  e-mail every district twice; the workflow marks the month as done all the same, so its later tries do not
  send it either. A refusal at that point (the e-mail, its sender or every recipient refused) sends nothing:
  exit 1, and the next try tries again.
- Nothing new in P (no news — Instagram posts count —, no writers) → nothing sent (exit 0).
- Exit codes: 0 = sent / previewed / prepared / nothing new; 1 = SMTP failure (or the prepared e-mail could not
  be read); 2 = not configured, `--month` not YYYY-MM, or (sending) a month that is not over yet; 3 = waiting for
  the data; 4 = the connection broke while the e-mail was handed over: it MAY have been sent (the workflow marks the
  month as done and fails the run). `--prepare DIR` / `--send-prepared DIR` split a send in two (above).

`tests/test_digest_parity.py` builds the same editions with `buildMonthlyDigest` (Node.js) and
`send_digest.collect`, on a small data set with the edge cases and on the repository's own data. It fails on
any difference in what they pick (news, albums, twins, Instagram accounts, issues, writers, events — and, since round
50, the covers of older issues the intro leaves out and the count without them; the e-mail's intro sentence must be
the page's, word for word), so a rule changed on one side only is caught by the Code check.

```bash
python -m scripts.notify.send_digest --dry-run                                     # last month → .tmp/digest.html + .tmp/digest.txt
python -m scripts.notify.send_digest --dry-run --month 2026-09 --as-of 2026-10-01  # the September digest, as on October 1
MONTHLY_NOW=2026-10-01T15:05:00Z npx @11ty/eleventy                                # that /digest/ page (and October's toolkit)
```

### `link-check.yml`

Sundays. Since October 2026 two jobs: **Check links** (`contents: read` only — the workflow's default is
`contents: read` too) and **Report broken links (the issue)** (`issues: write`, no checkout, no outside code: it
downloads the first job's `link-check-report` artifact, kept 7 days, with `actions/download-artifact@v8`, and
`GH_REPO` names the repository). The first job builds the site with `PATH_PREFIX=/`, runs **lychee**
(`lycheeverse/lychee-action@e7477775783ea5526144ba13e8db5eec57747ce8 # v2.9.0`, pinned to the commit the `v2` and
`v2.9.0` tags pointed to on 6 October 2026; Dependabot's `chore(actions)` pull request moves the SHA and the note
together) over `_site/**/*.html` with
`--root-dir _site` (internal links are checked on disk), `--host-concurrency 2`,
`--host-request-interval 1s`, a 3-day response cache, and accepts 403/429 (bot walls). High-volume
or bot-hostile hosts are excluded (aagrapevine.org, aalavina.org, YouTube, Instagram, Google — our meetings'
Google Meet link, `meet.google.com`, falls under `google\.com`, so it is never fetched —, Zoom, podcast
platforms, social networks). Then it checks every URL under `links:` in the config (the meeting links are not
there)
with the project's `PoliteSession` (robots.txt + 5 s Crawl-delay). Since October 2026 it then runs
`python -m scripts.ops.root_robots` (step *Check the root robots.txt (politely)*, `continue-on-error`): one GET of
`<scheme>://<host>/robots.txt` worked out from `SITE_URL` / `site.url` (skipped when the address has no path — a
custom domain, whose own `robots.txt` is the root file), with the robot's User-Agent and no robots.txt fetch first
(RFC 9309 §2.2.2), retried politely on 429 / 5xx. 404 → "Not set up yet" (no problem); 200 → Protego: Googlebot and
Bingbot must `can_fetch` `<site>/`, `/es/`, `/assets/css/main.css`, `/assets/js/app.js`, `/search-index.json` and
`/sitemap.xml`, and `Sitemap: <site>/sitemap.xml` must be named (notes, never problems: the AI-training crawlers
kept out or not, an AI-search crawler kept out); anything else — another status, no answer, a redirect (a custom
domain set on the user site) — is a problem; so is a check that cannot run at all (a crash, its Python packages
missing): the step then writes `problems=1` itself and a `lychee/robots.md` line "The check itself could not run —
see the step …", so the issue opens or stays open instead of closing as all good. It writes `lychee/robots.md` and
the summary; its output `problems` → the job output `robots` → the report job's `ROBOTS_PROBLEMS` (non-zero opens
or updates the issue, whose text then includes `lychee/robots.md`). Results: run summary + a single
issue *"Broken links found by the weekly check"* that is commented on while problems persist and
closed automatically when clean. It never fails the workflow.

Checked locally (2026-09-23): lychee 0.24.2 — the version `lychee-action@v2` installed then — accepts every
flag used; `lychee --offline --root-dir <abs path>/_site '_site/**/*.html'` on a `PATH_PREFIX=/`
build resolved all internal links (0 errors), and a page with a deliberately broken link was flagged.
To reproduce on Windows, pass the root dir as `C:/…` (Git Bash: also `MSYS_NO_PATHCONV=1`).

### `check.yml` — Code check (tests and test build)

On every `pull_request`, on every **push to `main`** that touches `scripts/**`, `tests/**`, `src/**`
(not `src/assets/cache/**`), `eleventy/**`, `eleventy.config.js`, `config/**`, `content/**`, `data/geo/**`
(the place tests read the Texas places list), `data/translations/{overrides,glossary}.yml`, `package*.json`,
`requirements.txt` or any workflow in
`.github/workflows/` (the tests read the workflows: the schedules, the morning mode, the Morning check;
most work here is pushed straight to `main`, so without this the tests would never run), and
on `workflow_dispatch` (run name "Code check (started by hand)"; a push or a pull request keeps GitHub's title).
`permissions: contents: read`, nothing published; the bot's data commits never trigger it (pushed with
`GITHUB_TOKEN`). Job `build` (shown as **Test build of the website** — not "Build the website", the name of
Website update's own build step; 95 min since round 43, 60 from round 40, 50 from round 39, 45 from round 38b, 30 before): `npm ci` →
`PATH_PREFIX=/<repository name>/ I18N_STRICT=1 STRICT_BUILD=1 npx @11ty/eleventy` (since October 2026
`STRICT_BUILD` fails the build on any build warning — `[icon]`, `[community]` / `[media]` / `[read]` / `[published]`
sprite icons, `[sitemap]`, `[seo]` and since round 37 `[search]` (`eleventy/seo-check.js`), `[links]`, `eleventy/build-warnings.js`:
"STRICT_BUILD: N build warning(s) — fix them (or build without STRICT_BUILD):" and the list, each also a
`::error title=Build warning::`; the booth's `[booth]` notes (a file or row it cannot use), the `[css]` sizes and a missing
data file are not warnings) → the same sanity checks as *Website update* (`index.html`, `es/index.html`, every
stylesheet at the top of `src/assets/css` in `_site/assets/css/`), plus `build.json` — an error here, where
*Website update* only warns → since October 2026 the
**browser checks**: Python 3.12, `pip install -r scripts/ops/requirements-browser.txt` (Playwright, pinned, + Pillow, PyYAML and pypdfium2),
then `python -m unittest discover -s tests/browser -t tests -v` with `GV_BROWSER_SITE=_site`,
`GV_BROWSER_CHANNEL=chrome` (the runner's own Google Chrome, headless — nothing is downloaded) and
`GV_BROWSER_REQUIRED=1` (a browser that cannot start fails, never a silent skip); 85 min (50 from round 40 to round 43). The build is served the
way GitHub Pages serves it (`scripts/ops/serve_site.mjs`: no store cache, byte ranges, the 404 page, a 301 for a
folder without its `/`; started by `scripts/ops/site_browser.py` with `--stop-with-parent`), every host name but
127.0.0.1 fails to resolve, and the checks are: `HeaderFocusRing` (Search, ES / EN, Aa and theme at the top and
scrolled, in light, dark, high contrast and high contrast dark: the ring's band, focused against not focused, at
least 3 : 1, measured on the pixels, after confirming the saved theme and contrast took), `StickyBarFocus` (What's
New's sticky filter bar never hides the focused element, 1280 × 800 English and 390 × 844 Spanish, also once
relaxed spacing goes off), `LargeTextPhone` (no sideways scroll at 360 px with 150 % text, `LARGE_TEXT_PAGES`, both
languages, closed and — since round 39 — with every `<details>` open; Search with a podcast episode among its
results, whose "Episode page" link must wrap),
`OfflineUpdate` (a new `sw.js` takes over by itself, activating in under 6 s while an open tab's page is held 20 s),
`OfflineAreaStyles` (a page opened online, then a new version, then offline: it keeps its own area stylesheet — and,
since round 38b, its own scripts: Events' committee.js),
`ScriptErrors` (no `pageerror` on `MAIN_PAGES` and this month's poster page, in both languages, and the phone menu),
`PosterPicture` (one share picture at 1200 × 630), `TrackerPhotos` (two Tracker tabs: an entry deleted in one
while the other edits it is saved again with its receipt photo, byte for byte; closing a tab whose entries the
browser would not store asks first), `StoryRecorder` (Chromium's fake microphone, English and Spanish: a take
recorded, stored as bytes in IndexedDB `gvlv-recorder` v2, still there in a new browser on the same profile, its MP3
and WAV downloads — a topic typed after the download goes into the e-mail, never into the saved file's name —, the
magazine's address, Delete all), `RecorderKeepsTakes` (offline worker on: an added recording
still saved and playing after a link away, a link back and the ES switch, also where every Blob put in IndexedDB is
refused as in Safari's private windows; a full device — `QuotaExceededError` on the sound — shows the box, badge
and sizes, a link asks first and Cancel stays, Try again saves it once there is room), `RecorderTopicAndCheck`
(since October 2026, a 390 × 844 window in English and Spanish with no microphone granted: a La Viña topic's "Record a
story on this topic" picks La Viña and that topic, the address unchanged; "Having trouble? Check this device" makes
its report — IndexedDB written and read back, no take and no topic in it — without asking for the microphone, deletes
its `gvlv-rec-check` database and addresses its e-mail to `site.contact_email`), `WallsLinks` (the "If Walls Could
Talk" note's links at least 24 px tall with a mouse, 44 px on a phone, never overlapping),
`RecorderOutlastsUpdate` (a new `sw.js` while a take is recorded: no notice, nothing said, no reload, the take saved) and
— since December 28, 2026 — `UpdateByItself` (a new version asks nothing; a page opened before it stays as it is, on the
screen and out of sight, and the next page opened is the new version's). Each page must
answer 200 ("/<page> answered 404, not 200 — is it still part of the site?").

Then (since round 39) the **offline checks of the build** — the Python tests that read a built site, which the
`tests` job (it builds none) always skipped: `tests/test_shop.py` `BuiltSpecialtySection` and `BuiltHomeTeaser`,
`tests/test_booth_page.py` `Built`, `tests/test_presentations_spanish.py`
`SpanishEvents.test_the_built_pages` and, since round 43, `tests/test_r43_seo.py` `Built` (no page `noindex`, every page
the sitemap lists reached by plain links, no link to a forwarding page, each forwarding page's head its target's, sound
structured data) and, since round 50, `tests/test_r50_content.py` `Feeds`, `LlmsTxt` and `Pages` (the RSS feeds' event
items say when and where — on a day when none of a feed's 100 entries is an event that check is **skipped** and says
so, since December 2026; the feed's code is tested on events of the test's own by `FeedPlace`, which needs no
build —, `/llms.txt`'s weekly meetings and uncut event lines, the pages built from the committee's
settings) and, since round 50's second pass, `Pass2Built` (What's New asks for its Drive pictures at 256 px, and
`/read-archive.json` gives an older issue without a cover of its own the committee's Drive copy), and every other
round-50 class that reads a build: `tests/test_r50_chrome.py` `FirstVisitLight`, `Chrome`, `Styles`, `Arrival`,
`NotFound`, `FutureParts`, `PaperAddress`, `HeaderLine`, `ForcedColours`, `LanguageWords`, `DriveButtons`, `WorkerBuilt`
(first visit light on every stub, the site frame, the 404 page, printouts' page address, forced colours, language badges,
the Drive players' buttons, the offline worker's `sw.js` without its comments), `tests/test_r50_events.py` `Built` and `Pass2Built` (event dates, facts and structured data),
`tests/test_r50_pages.py` `Built` and `Pass2Built`, `tests/test_r50_print.py` `Built` and `tests/test_r50_search.py`
`Built`. Step *Install the Python packages the checks of the build read with* installs
only `requests`, `beautifulsoup4`, `lxml`, `protego` and `PyYAML` at the versions `requirements.txt` allows (the
Morning check's set), and *Offline checks of this build (Shop, booth display, a Spanish deck, what search engines read)* runs those 27 with
`GV_BUILT_SITE=_site` and `GV_BUILT_REQUIRED=1` (5 min; about 1–2 minutes since round 50 — 112 tests in 74 s on a loaded
PC —, half a minute before). They read the build through
`tests/built_site.py`: `GV_BUILT_SITE` is the folder (default `./_site`), and under `GV_BUILT_REQUIRED=1` a build that
is missing or older than its sources fails them instead of skipping them; a skip for the day's data (no Book of the
Month on Home) stays a skip. The Spanish-deck check reads every event page of the build that offers a Spanish deck
(the December 12, 2026 workshop's while the site lists it — since round 54 a workshop that is over keeps its
presentation); when the build has none — no workshop in Spanish on the site — it
builds the two pages of a workshop of its own (2099, a fictional place) from the real templates instead, so it never
goes quiet with the calendar. `tests/test_automation.py` → `BuiltChecks` checks the
step, its packages and that every offline test reading a build goes through `built_site.py`. On a computer:
`GV_BUILT_SITE=<a build folder> python -m unittest tests.test_shop tests.test_booth_page tests.test_presentations_spanish tests.test_r43_seo`.

**Fixture pages** (since round 39, `tests/browser/fixture_pages.py`): a check whose case the day's build may no
longer have gets pages built for it from the real templates — one Eleventy build of the files it needs (`ONLY`), in
memory, for the site server's path prefix, with settings or Drive files of the test's own merged over the real ones —
served in place of the built ones (the site server's overrides, `{"files": {address: file}}`) while it runs:
`OfferBannerGone` (`/shop/`, `/es/shop/` with two test offers and their banners, when the built Shop has no banner
or its offers end within three hours),
`MeetingPaperwork.test_a_meeting_with_no_guest_speaker` and `test_deck_default_version.py` `DefaultVersion` (the
committee meeting's deck JSON and `/orientation/`, English and Spanish, with a guest speaker list of the test's own —
one speaker, "Pat T.", at the second meeting ahead: the next meeting has none, the deck's card its two states —, when
the built deck lists no meeting ahead without a guest speaker, or none with one). Until then they use the day's
build, as before; `GV_BROWSER_FIXTURES=1` makes them use the fixture pages on any day (to try them). Before, these
checks skipped themselves once the calendar moved on, and a regression there would have passed the Code check unseen.

Since October 2026 each new feature brings its own browser-check file next to `test_site_in_browser.py`, and the same
`discover` command runs them (any `test*.py` in `tests/browser`, alphabetical): `test_r12_u1_listen_browser.py`
(`ListenSharedLink`: a shared `/listen/?ep=` episode beyond the newest 24 while the full list is slow or offline;
`HomeResumeFocus`), `test_r12_u3_calendar_browser.py` (`DeadlineCalendarMenu`: "Add to my calendar" under a story
deadline on a 360 px phone, its `.ics` with the 9 AM reminder and Escape, and one menu open at a time — these two
checks are skipped when no deadline is open, the second also with only one; `/deadlines.ics` and `/es/deadlines.ics`
served as a calendar (200, `text/calendar`, `BEGIN:VCALENDAR`) is checked every time), `test_r12_u4_aa_browser.py`
(`ReadAloudControls` with a stand-in voice: start on the screen, side columns, Previous / Next, speed;
`VideoCaptions`; `PrivacyPlayer`: Home's and /watch/'s YouTube previews on an emulated Android phone, iPhone and
Mac Safari ask nothing of YouTube or Google before Play, then open www.youtube-nocookie.com's player — see
[dependabot.yml](#dependabotyml)), `test_r12_u5_gvr.py` (`QuestionOfTheDay`, `PassItOn`
— the two printed sheets and the "Tell the office" e-mails —, `GvrPhone`), `test_r12_u7_shop.py`
(`ShopCostCalculator`, `ShopCostSheet`; the browser's clock stopped; `OfferBannerGone`: a store banner that fails
while a link to a section below it — `/shop/#offers-holiday-gifts-2026`, `#subscriptions` — still scrolls there
smoothly leaves that section where the link puts it, a reader who scrolled away is not pulled back; when the built
Shop shows no banner — the offers of `config/site.yml` end on December 31, 2026 — the Shop is built from the real
templates with two offers of the test's own and their banners and served in its place, see *Fixture pages* below;
it skipped itself before round 39), `test_r12_u8_whatsnew_browser.py`
(`WhatsNewSince`: a seeded `gv-wn-seen` record, the marks, no layout shift, "Mark all as read"),
`test_r12_u9_meeting_browser.py` (`MeetingPaperwork`: Customize → Agenda & notes, Start next month and its Undo,
the clock stopped at the built deck's meeting dates; a meeting ahead without a guest speaker — none in the built deck
from December 17, 2026 — from fixture pages) and `test_r12_u10_areareport.py` (`AreaReportInBrowser`: For:
Area, the Word file's dated name, dates typed one at a time, a 360 px phone seen as Safari on an iPhone, with the
line on Safari's 7-day rule under *Earlier reports* and in the note; `AreaDraftsInBrowser`, the clock stopped at the
build's own dates: the working report following today, a *To* picked by hand, *Next report* and the "Start from your
… report?" offer, no Safari line in Chrome and `navigator.storage.persist()` asked once after the first save, never
on opening the page; an earlier report's Word file, print and Delete; *Start this part over*),
`test_r13_u1_deadline_cards.py` (`TheCardsEndTogether`: Share your story's two deadline cards side by side at 1024 /
1280 / 1440 / 1920 px, English and Spanish, light and dark, 150 % text — one height, no blank band under the shorter
one's content, no topic tile stretched beyond 1.45 × its words (skipped on a build day without suggested topics in
both cards); one under the other on a 390 px phone; `EachItemOnce`: every deadline row and topic shown exactly once,
in the card's list or under its "Show all", at ten widths; `NoRowAlone`: where a card's deadline rows run in two
columns — 768 px, and side by side from about 1475 px — an even number of them, or all it has),
`test_r13_u2_gvr.py` (the GVR / RLV corner — `StartCards`: "Start with GVR / RLV 101" and the Tracker in one row,
the same top and height, each half of their list, at 1280 / 1440 / 1920 px and at 1440 px with 115 % text, so the
left column ends within 80 px of the six duty cards beside it, English and Spanish; one under the other at 1024 px,
on a phone and at 150 % text; `VideosBesideQuestion`: the About page's two videos beside "Did you know?" from about
1180 px — one row, one height, the question in the middle of its card, still one height once answered —, under it
at 1100 px and narrower with nothing scrolling sideways; with no question card they take the whole row; one video
fills the list; neither card is printed; Play loads YouTube's privacy-enhanced player in place),
`test_r13_u3_layout.py` (no box alone beside blank space: `DigestColumns` — /digest/'s two newspaper columns end
within one unbreakable piece of each other at 1280 / 1440 / 1920 px, 115 % text and "Both languages", English and
Spanish, no heading at the foot of a column — also with break-after / break-before ignored as in Firefox (Safari
ignores "avoid"), where the empty unbreakable box community.js `digestColumns` puts before each heading keeps it
with its first row (one before a list's last row keeps the "+ 3 more — See all 8" under the list with it; a
heading over a list of one keeps that line too — every such list cut to one row in the check, since the November
2026 digest's one writer from Texas left "Writers from Area 65 & Texas" at the foot of a column), and
those boxes move nothing of the columns in Chromium (since round 54 the rows under the columns may sit lower by what
a link at a column's foot sticks out of its line, 2 px — the box holds that link whole —, measured on the page: the
check had asked for the same pixel there too and failed on December 21, 2026 on the day's digest alone) —, one column
below 1280 px, and no such box on paper (the paper's own two
columns since round 47: `test_r47_digest.py`); these checks run in Chromium only,
Safari (Playwright's WebKit) and Firefox were checked by hand on October 16, 2026; `InstallGuides` — no install
guide alone on the last row of /offline/#steps, its steps side by side (1.5rem apart) in the wide card;
`FeaturedWriters` — Area 65's featured cards 2 per row on /published/, an odd number shown (after "Show all", a
magazine, the longer period, all of Texas) → the last one takes the row; `FourCards` — 4-card `grid-cards-4`
lists never 3 + 1, every 12 px from 600 to 2000 px at 100–150 % text), `test_r14_v1_read_cards.py`
(`IssueCards`: /read/'s Grapevine and La Viña cards side by side at 1440 / 1920 px, English and Spanish, 130 % text —
they end on one line and their "Show all N stories" rows sit level; with one list opened the other card's "Show
all" stays under its own list; one column at 1280 px and with one magazine chosen, each card its own length), `test_r14_v2_credits_browser.py` (the publishers' permission credits: `QuoteCredit` — Home's daily-quote card ends with one line of small print under both quotes, A.A.W.S.'s and AA Grapevine's credits in the page language, also on a phone where one quote waits behind its button, at least 12 px and 4.5:1 in light and dark; `FooterNotice` — the footer's notice in two runs, the whole width of the bar from 768 px; `OnPaper` — printed, Home keeps both and /digest/ prints its own copy of the notice), `test_r14_ctm_browser.py` (Carry the
Message: `NotFoundGrid` — the 404 page's 9 popular pages three even rows of 3 from 1024 px, also at 115 / 130 %
text, with the *Want to help financially?* card a row of its own under them, as wide as the grid, never a 10th card
in it; every 56 px from 360 to 2000 px at 100–150 % text, each row full or its one card the whole row (the 9th spans
both columns where only two fit), nothing scrolling sideways; `ProgramButtons` — the two programs' buttons on the
404 page, About and Shop at 390–1920 px and 150 % text: at least 44 px tall, one width, side by side or one under
the other, the page language's first; `MissingSpanishAddress` — a missing address answered with the root 404 page
(status 404, as on GitHub Pages): La Viña's button first under `/es/…`, Grapevine's elsewhere, and the card's words
in Spanish too, under the English ones at 390 / 1440 px and beside them at 1920 px), `test_r26_chat_message.py`
(`ChatMessageCopy`: Customize → Prepare of the Grapevine Meeting, the Copy button of "Chat message for Google Meet",
the only Copy in that tab, beside View and Print; the clipboard holds 7 plain lines with every address written out
in full, the day's facts filled in, and no `{live:`, `[ ]` or `**` marks; on `/es/` the button says "Copiar" and
copies the same English text), `test_r26b_posters.py` (`EveryDateFits`: every month's poster, English and Spanish,
once fitted (`data-mp-fit`) holds the page's dates and the offers and price change in the message's words, with
nothing overflowing and type of at least 15 px; `PrintOnePage`: the busiest month prints on one Letter page;
`MastheadClear`: the month's name never touches the year or tagline; `UnfittedClipped`: before the fit, or with
monthly.js blocked, no text sits on another block and every date is whole) and, since November 2026,
`test_r32_booth.py` (the booth display on `/about/#booth`: `OwnWindow` — with a mouse, English and Spanish, **Start
the booth** opens a window of its own named `gvlv-booth` at the page language's `…/about/?booth=start`, showing the
show with "Move this window where you want it, then tap for full screen & sound"; the About page plays nothing
itself and says the show is playing in its own window; Start again brings that window forward (never a second
one), Settings opens Settings in it, and Esc → **Leave** closes it and the page's note goes; `Reload` — the About
page reloaded while the window plays, then Settings at once: the window is never loaded again (no tap asked again)
and its Settings open; `SecondTab` — another About tab opened on its own hears the window over the channel of the
site's pages, at once (also with the window's next "alive" far off), its Start opens no second window and its Stop
stops the show; `TakenOver` — after a tab the first one opened takes the window by its name, the first tab's
Settings and Stop still reach it; `PinBeside` — with a PIN set, the page's Settings with no show playing opens a
new window with Settings and no PIN box (the way back in when the PIN is forgotten), a window caught loading again
gets no Settings without it, a window whose reload failed frees the About page within 12 s, and a PIN box already
up keeps the page's first ask; `Blocked` — a browser that blocks the window: the show plays on the page, with the
toast that says so; `Touch` — a phone: the show plays on the page, no window; `SectionHead` — Share, Copy link and
a "#" link of `…/about/#booth` beside the section's title, never in it, and Copy link copies that address; every
request to another host is answered 404, so no check waits on Google's pictures or YouTube). Each file takes
`setUpModule` / `tearDownModule` (and the helpers `new_context`, `open_page`, `url`, `S`) from
`test_site_in_browser.py`, so each file starts the site server and the browser once and stops them after its last
check; they are written not to depend on the day they run (a stopped clock, or what the built pages say). A new
file must be named `test*.py` (discover's pattern) and take the same set-up. All 105 checks (the 17 files, with
`test_site_in_browser.py`; none skipped on a build with both magazines' suggested topics) took about 11 minutes on a
Windows PC with Microsoft Edge (`GV_BROWSER_CHANNEL=msedge`, November 12, 2026, while another job ran; the poster
file alone about 1 minute; 96 checks took about 8 minutes on October 16, 2026); on GitHub's runner, 84 checks
(before the 105 above) took 6¾ minutes, and 165 checks (with Round 34's bingo cards) 15 minutes on a slow runner on
November 19, 2026 (900 s, all passing). Round 38b (November 2026) brings about 260 checks (234 before it): run side
by side on one busy Windows PC with Chrome, the 234 took 1,081 s and 260 of them 1,296 s — the 26 new ones then about 226 s,
the longest `EventPages.test_no_event_page_scrolls_sideways` (every event and series page, 44 s) —, so on GitHub's
runner they may take about 20–27 minutes (not yet timed there: read the step's time on the next Code check runs
and write it here). On November 29, 2026 the step took 1,468 s there. Round 40's games bring 384 checks (317 before):
on one quiet Windows PC with Chrome (December 1, 2026) all of them took 1,366 s, the 8 new files 133 s of it, so the
317 about 1,233 s — GitHub's runner took 1.19 times as long, so about 1,630 s (27 minutes) then. On December 3, 2026 the
446 checks of then took 2,442 s there (41 minutes); round 43 makes them 526, which took 2,069 s on one quiet Windows PC with
Chrome (the 80 new ones about 415 s of it, so the 446 about 1,650 s: GitHub's runner took 1.48 times as long) — about
3,060 s (51 minutes) there. Rounds 44–49 brought about 70 more checks (596) and round 50 84 (680): the whole set took
3,170 s on one Windows PC with Chrome on December 15, 2026 (the offline tests running beside it for its first half hour),
so at round 43's 1.48 about 4,700 s (78 minutes) on the runner. That was an estimate; the step has been timed since:
on December 19, 2026 the 703 checks of then took 3,695 s there (62 minutes — a run that ended with one error of
another kind, a page closed under a `test_r39_media_slides` check, and 7 skipped), about 1.27 times a quiet PC's
2,900 s for the same checks, not 1.48. Round 54 makes them 722 (18 of them `test_r54_event_pages.py`'s, about 50 s):
721 of them took 2,953 s on one quiet Windows PC with Chrome on December 21, 2026. Round 54's review adds 22 (744: 17
in `test_r54_event_pages.py`, 5 in `test_r38_large_text.py`), about 3 minutes more on that PC — from the timed run
about 3,950 s (66 minutes) on the runner. Its second review adds 20 (764: 18 in `test_r54_event_pages.py`, one in
`test_r38_large_text.py`, one in `test_r50_print.py`) and widens the small event cards' check, about 4¼ minutes more
on that PC — about 4,300 s (72 minutes) on the runner by that reckoning. The event files' `passcode:` line adds one more
(765: `test_r54_event_pages.py` Passcode, the Details' Join row on small phones, about 12 s on that PC). The round's
third review adds four (769, all in `test_r54_event_pages.py`: the magazines' tiles with their longest labels and where
their words stand, a past flyer's buttons at larger text, the join row's two codes on a phone) and widens five checks,
about 1½ minutes more on that PC — about 2 minutes on the runner. Timed there on December 24, 2026: the 769 took 3,321 s
(55 minutes). Round 55 makes them 781: twelve more, about 4½ minutes (below; the 779 of its first push took
3,533 s, 59 minutes). Round 56 makes them 828: 47 more, about 8 minutes on that PC (the last paragraph on rounds, below); the
poster check of December 27, 2026 one more, and the update that asks nothing one (December 28: `UpdateByItself`): 830.
The step's limit is 110 minutes and the job's
120 (`check.yml`;
the step's was 10 until October 16, 2026, 15 until November 19, 2026, 25 until round 38b, 40 until round 40, 50 until
round 43 and 85 until round 50; the job's 20, then 30, then 45 until round 39 added the offline checks of the build, then
50 until round 40, 60 until round 43 and 95 until round 50). Since November 17, 2026 `test_r32_booth.py` adds 12
checks: 18 files.
Round 39 (November 2026) adds `test_r39_a11y.py`, 12 checks (about 3 minutes on one busy Windows PC with Chrome,
the longest `ChipFocus`, a minute: Tab and Shift+Tab through the scrolling chip rows of four pages), and
`LargeTextPhone` opens 4 more pages, each a second time with every `<details>` open (about half a minute more).

Round 33 (November 17, 2026) adds 8 files, 30 checks — 149 checks in 26 files:
`test_r33_first_visit_light.py` (`FirstVisitLight`: a device set to dark still opens Home, Events and `/es/` light,
address bar too, from the first paint; a saved "dark" opens dark and the header's button switches back and saves),
`test_r33_search.py` (`SearchFirstPaint`: a search link with `?q=` is drawn in its results state from the first paint,
layout shift under 0.05 at 390 and 1280 px, Clear and Escape back to the start; `SearchTargets`: 44 px type chips on
a phone, nothing covering the "Episode page" and language links; `StalledIndex`: an index that never answers ends in
Retry after 20 s, a slow one still loads), `test_r33_committee.py` (`PhotoSlideshow`: focus into the photo lightbox
and back to the photo, Previous / Next on screen on a phone, swipe-close with reduced motion; `EventCards`: the Add
to calendar menu whole on every event card, `#ev-…` links land; `Rings` and `Calendar`: focus rings and past days'
contrast), `test_r33_pages.py` (focus rings on the dark panels and YouTube's play button, `/es/read/` at 320 px, the
offline card), `test_r33_misc.py` (the theme follows other open tabs and Back; the footer's grape icon (a 44 px square that never shrinks) and the Accessibility
page's meeting links), `test_r33_prefs.py` (the Aa panel's text size and spacing apply at once and after a reload —
the `gv-prefs` class), `test_r33c_slideshow.py` (`CoversSlideshow`: with any mix of the magazine covers' filters —
year and month, decade, magazine — the slideshow holds exactly the covers on screen, in order) and
`test_r33c_posterplaces.py` (`EstimateMatchesTheBrowser`: the build's estimate of each poster block's height, from
which it places the split layout's blocks before the fit, stays within 30 px of what the browser draws). The browser
check of the offline worker's update (`OfflineAreaStyles`) skips itself, saying why, on a computer whose network
filter rewrites service workers (AdGuard for Windows); GitHub's runner has none and runs it.

Round 34 (November 2026) adds 1 file, 16 checks — 165 checks in 27 files: `test_r34_bingo.py` (the GVR / RLV
corner's bingo cards on `/games/bingo/` and `/es/games/bingo/`: `Starts` — the builder draws card 1 of 10 with a game
code, card 2 differs, *Choose squares yourself* opens kind by kind and searches, no script or console error; with
`bingo.js` blocked the notice outside the builder says it could not start; `Grids` — every preset 3×3 … 10×10 and
4×6, 6×4, 10×3, 3×10: rows × columns squares, the FREE square only in the middle of odd × odd grids, never a square
twice, no square's words sticking out of their box; `Printing` — 10 cards on Letter and A4, 1, 2 and 4 on a sheet,
portrait and landscape: the browser's own PDF has exactly ceil(10 ÷ per sheet) pages of the paper's size the right
way round, the cards all different, nothing on paper under 6 pt, no word of the meetings strip broken in two, no time
("7 – 8 PM", "7 PM") on two lines, no side column running over, a wide card's grid beside its column, *All cards the same* the one
card 10 times; `TypedHead` — a long typed event or title on 4×4 and 4×3 cards four on a Letter sheet keeps every
square at 6 pt, its write-in lines and its labels whole, and the head gets smaller only when the meeting place needs
it (the note under the Event box then, and only then); a pasted meeting link or a 45-letter word as the event, four
on a Letter landscape sheet, never puts a square under 6 pt; a Spanish card of 17 hand-picked squares opened from its
link keeps every square at 6 pt; `Link` — the copied settings link gives the very
same cards after a reload, in a fresh profile and on the other language's page, a broken link is ignored;
`CardLanguage`; `MeetingsStrip` — the strip shows both meetings as `#bingo-data` has them (a whole card the long
lines; a small card, four on a Letter sheet, long or mid — with the meeting place —, the same for both) and the
committee's e-mail, the default card the three
"always" information squares; `Limits` — too few squares (the note, Print waiting, Ctrl+P one page), black and
white, the help lines, the remembered settings, *Start over* asking first, 60 cards of 10×10 in a few seconds;
`Phone` — 390 px, light and dark, nothing sideways, the card white paper in the dark theme too; `ReducedMotion`;
`NoScript` — the build's 5×5 sample card prints as one page; `Teaser` — `/gvr/#bingo` leads to the bingo page of
the same language). About a minute on a Windows PC with Edge (November 18, 2026).

Round 37 (November 2026) adds `test_r37_event_page.py` (the events' own pages on the built site at 390 px: an
indexable event's page with its Event, a series' date, a series' page and — when the build has one — a cancelled
event's notice: no sideways scroll, no script error, buttons at least 44 px tall, Details before the card (since
round 54: right under the lede and above everything else; until then the card before the quick facts), the flyer
large in a section of its own under the card (since round 54; a 120 px thumbnail in the card until then) and every
flyer shown whole, the way back at the page's foot landing on the event's card (the hero's "See all events" until
round 54), the bingo link opening the builder filled in) and `test_r37_search.py` (`NewKinds`: the presentations, flyers and
FAQ sections in the results, their labels and icons, "Start the presentation" beside its result, nothing sideways
on a 360 px phone at 150 % text).

The Games tab of the committee pages' sub-nav (round 40, the owner's choice of November 30, 2026) adds
`test_r40_subnav.py` (6 checks: the seven pages in both languages with the seven tabs and their own one current, none
on Bingo's page; `/games/` and `/es/games/` at 320–1280 px at 100 % and 150 % text — never sideways, the bar inside
the window, Games in view and clear of the fades at load, the fade classes right, the bar scrolled to Games by
`app.js` where it overflows, the seven tabs on one row at 1280 px at 100 % —, the same on `/tracker/`, `/es/photos/`
and `/events/`; every width from 320 to 1440 px at 100 % text — one row from 768 px in both languages, below that a
miss wider than the bar's fade, never a tab almost all there under the fade — and one row from 1280 px at 150 %;
High Contrast marking Games; the bar left off paper). About 20 s on a Windows PC with Chrome.

Round 40 (November 2026, Committee › Games) adds `test_r40_games_hub.py` (8 checks: the Games hub `/games/` in both
languages, light and dark — a card for each game the build has, the header's Committee menu marking Games, Bingo's
button opening its builder, no script or console error; a 320 px phone at 150 % text, with relaxed spacing too: never
sideways, no word broken in two —, an old `/gvr/bingo/#…` link landing on `/games/bingo/` with its `?query` and
making the very same cards, the corner's *More games*, and `GVGamesUI` loaded on the hub: storage that throws,
printing with its `@page` rule and the browser's own Print, copying a link and the box when nothing can copy, the fair
draw, the paper's scale). About 8–11 s on a Windows PC with Chrome (November 30, 2026). Each new game adds a module of
its own (at most 90 s each on that PC). `test_r40_late_frames.py` (9 checks, about 20 s) runs the games with every
animation frame 40 ms late, so Alpine's `$nextTick` timer always comes before the frame in which `x-show` shows or
hides (a phone's 60 Hz screen often does that; headless Chrome seldom): Enter on the Raffle's Claimed hands the focus
on to Draw (also in presentation mode, which opens with the focus on its Draw button), and Start over by keys in
every game (and the Prize Wheel's "Start the count over") puts the focus on the question's "Keep …" button, Escape
giving it back (`GVGamesUI.focusShown`). Since the Code check of December 1, 2026 (the Raffle's Drawing check failed on
the Linux runner: its first "Add a prize" focused the name box before the list showed, and the words typed went to
the button, whose Space added a second prize) it also checks that "Add a prize" by keys on an empty list takes the
words typed, that the Prize Wheel's "Spin again" and Bingo's Reset (under *Choose squares yourself*) hand the focus on
when they hide themselves, and the previews in the frame something above them or the stage itself shows: the Prize
Wheel's sheet with the pager of a 2-page format, the Crossword's sheet back from too few clues (fitted, not drawn into
the hidden stage), Missing Titles' "Getting the sheets ready…" before its first pages. A check that moves the focus or
shows something waits for it, as a person does, before it types, presses a key or reads it (`wait_for_function` on
`document.activeElement`, `wait_for(state=…)` — never `is_visible()` at once after the click that shows it).

Round 43 (December 2026) adds, for Home, `test_r43_home.py` (6 checks of "More on this site": eight tiles of one height
in full rows of one, two or four columns, two on a phone and four from 1024 px at 100 %; no word broken in two and
nothing past its tile from 315 to 2560 px, never sideways from 320 px, at every text size, with relaxed spacing too, in
both languages; the icons on 400 px phones; the page's line from 640 px; on paper no card cut in two by the end of a
sheet; and Presentations, clicked, landing on `/orientation/#presentations` just below the header, Games on `/games/`).
About a minute and a half on a Windows PC with Chrome. Its other browser modules: `test_r43_watch.py` (Watch's grid,
always full) and, for the games, `test_r43_games.py` (the rows of tabs, the shared strip, instructions, year and paper,
with Word Search), `test_r43_xword.py`, `test_r43_titles.py`, `test_r43_wheel.py` (the Raffle's printed list too) and
`test_r43_bingo.py`: what each checks is in its first lines and in the how-to of its page.

Round 46 (December 2026) adds five modules. `test_r46_digest.py`: the monthly digest printed by Chrome itself (its "Save as PDF",
which fires `beforeprint` and `afterprint` as the print dialog does), every page read back with pypdfium2 — Letter and
A4, English and Spanish, light and dark, one language and both: a sane number of pages, each but the last filled to
two thirds (since round 47 not the page before a last page that holds only the closing parts: its two columns,
balanced, may end higher), the masthead (the edition, the site's address) on page 1, the copyright notice once on the
last page, none of the screen's controls or "See all", every character on the sheet, no page ending with a section's
title (short ones too), its line, a sub-heading or an issue's head and none starting with "+ N more", white paper in
dark mode; the same with every "avoid" turned off (as Safari and Firefox print) at 100, 130 and 150 % text and relaxed
spacing; the covers in the PDF when the site server holds them back and the page is printed right after it loaded (or
while community.js is still fetching them), fetched once a second after the load, never with Data saver on; print
rules at a desktop window's width (two columns since round 47; community.js's copies of each title with its first row
put everything exactly where it was — compared in one column: two columns rebalance around the copies' unbreakable
boxes — and are gone after printing) and nothing sideways at the paper's width at 100 and 150 % text.
About 40 seconds. (Its offline twin, `tests/test_r46_digest.py`, checks the rules, the template, the scripts and a
build.) `test_r46_mail.py`: the Area's e-mails on `/bulletin/#area-emails` (built from e-mails of its own) — the
keyboard through the rows and "Show all N", a whole row opening its e-mail, the hero's jump button, 320 and 390 px at
150 % text, the Spanish page, contrast in both themes, paper (the committee's own list above it: Round 64, below).
`test_r46_gsc.py`: the General Service Conference's
files on `/documents/` (three made-up files on the Drive) — the "77th GSC" collection and the Type chip by mouse and
keyboard, the card's badge, the seven collections' rows from 1024 to 1920 px, the old addresses (`?cat=folder-77gsc`,
`?cat=77gsc`), phones at 150 %. `test_r46_events.py`: an online event whose link is shared on request (the day's
build, else a made-up one) — the "Ask by e-mail for the Zoom link" button on its page and its `/events/` card at 320 and 390
px, its words a part of its name. `test_r46_oiaa.py`: our listing in OIAA's directory on `/meetings/` — the keyboard,
the focus ring clear of the sentence, phones, the address on paper (it skips when `meeting.oiaa_listing` is empty).
Each takes seconds to a minute; what each checks is in its first lines.

Round 47 (December 2026) adds two modules. `test_r47_digest.py`: the monthly digest printed as a two-column newspaper
(the owner: "make it like newspaper; 2 columns dynamically so it adjusts automatically each month"), printed by Chrome
with the text of each part in a colour of its own, so each character of the PDF says where it belongs — Letter and A4,
English, Spanish and both languages, light and dark, a phone's and a wide window: the gutter between the columns empty,
both halves of every page with sections but the last carrying text and neither column ending more than 45 % short, the
last page's two columns level (within 2.5in, or its shorter column only the foot with the notice), the intro on page 1
above the columns, across the page, and the pointer rows, the QR code and the notice in the columns after every section
(since the integration of round 47: across the page they took a sheet of their own in most editions), the notice the
very last; the section titles read in the page's order down the first column, then the second; no title, line or
sub-heading at the foot of a column and no "+ N more" at the top of one, with every "avoid" turned off too (as Safari
and Firefox print); fewer pages than the same edition in one column; the two pointer rows' outlines apart where one is
over the other, also where they start a column (across the page, as they first printed, Chrome dropped the second one's
top margin at a page's top); the copies' icons drawn from the sprite, not a `<use>` (Firefox printed those blank); two
columns up to 130 % text and with relaxed spacing, one at 150 % — and "Both languages" with relaxed spacing, and with
130 % text too, where the pointer rows, the QR code and the notice go across the page under the columns (round 47's
review: in a column there each grew most of a page tall); the addresses to type in (the QR code's, the pointer rows')
never broken inside a name; the same checks on a quiet month's shape made from the day's edition (two sections, a
one-line intro, one sheet: a check that held only for a busy month once failed on April 2026's); the same pages from a
390px and a 1920px window; the screen as it was. About a minute and a half. (Its offline twin,
`tests/test_r47_digest.py`, checks the rules, the template, the comments and the guides, and the structure the columns
need in a build of a busy and a quiet month: `MONTHLY_NOW`, the digest alone.)
`test_r47_bulletin.py`: **Print / save** on each bulletin post, on `/bulletin/` and `/es/bulletin/` built from three
posts of its own (`tests/fixtures/bulletin_print`), printed by Chrome itself (page.pdf, which fires `beforeprint` and
`afterprint` as the print window does; `window.print()` a stand-in) and read back with pypdfium2 — that post alone (none
of the others, the hero, the e-mails under the posts or a button's words), its head (the committee's name, the site's address,
*Bulletin* and the post's own address) and its QR code (the very code `qrSvg` draws), 1–2 Letter or A4 pages, the text
across the sheet, the notice once, no heading at a page's foot, white paper in dark mode; the notice at the end of the
post's text, lined up with it and never alone on the last sheet (English and Spanish, Letter and A4, 100–150 % text; a
space above the text grown until the notice turns the page: the post's last lines go with it); then the page as it was,
its title back and the focus on the button (also where, as in Firefox, a focus inside `afterprint` does not take); a
title with "$&" in it; Ctrl+P after it, a browser that never says `afterprint` (the next key), a second print and
another post's button meanwhile; Ctrl+P alone (every post with its address, then the committee's e-mails (round 64)
and the Area's, their address to type in never on a sheet of its own); the links' short addresses (in square brackets inside parentheses), *Open the
document*'s, the *Auto-translated* note beside the date; the three buttons at 320 and 390 px with 150 % text, the
desktop's panel, the button's name, no button without JavaScript, and none of the paper's parts on a screen. About 45
seconds. (Its offline twin, `tests/test_r47_bulletin.py`: `paperUrl`, the `md` filter's `paper` option, `cmQrBits`
against `qrSvg` and `committee.js` `annQr`, the built page, the rules and the script.)

Round 50 (December 2026) also adds, in its second pass, `test_r50_content.py`: on `/read/` and `/es/read/`, **Load
older issues** draws an older issue's cover from the committee's Drive (an `https://` address in `/read-archive.json`)
from that address as it is — never with the site's folder before it — and sends no referrer, while a cover kept on the
site gets the site's folder; the file is the build's own, one of its issues given a Drive cover when it has none (a
route), so the check never goes quiet; a Drive cover that does not load hides itself, as on the rows the page holds
itself (a site cover that does not load only loses its words). A few seconds. (Its offline twin,
`tests/test_r50_content.py` `OlderIssueCovers` and `Pass2Built`.)

Round 50 (December 2026) adds `test_r50_chrome.py`, the site's chrome after the round-50 audit: on a DARK device with
nothing saved, the old Library and Portfolio addresses paint light from their first frame and the site's pages compute
"light only" (a saved dark still paints dark); with larger text on a wide screen the header's buttons stay at its right
edge, and the Menu button shows its word from 1024px; a phone held sideways (844 × 390, 667 × 375, 640 × 400) sees
/search/'s box on its first screen; with an iPhone's 47px side insets (Chrome's own safe-area emulation) the logo, the
heading, the Menu button and the drawer's Close button clear them; on a touch tablet the footer's links are 44px tall
(compact with a mouse) and Documents' and Listen's dropdowns are 16px; a modal dialog locks the page behind it; in a
Chrome that draws its classic scrollbar (started without `--hide-scrollbars`) the header's buttons stay put as a dialog, a
flyer's preview or the menu drawer locks the page; a `#part` opened from another page is reached at once (smooth
scrolling from the first tap); Back's close request (a CloseWatcher) closes the drawer, with no history entry; a chip
row that hides chips shows a mouse its thin scrollbar while the vertical wheel over it still scrolls the page; "Back to
top" goes to the top and focuses the page; a missing `/es/…` address gets the 404 page in Spanish first, its search going
to the site's own `/es/search/` (with the build's path prefix); a wrapped button label is centred. Since its second
pass (same files): with every animation frame held 30 ms behind a timer (Safari's order) a click on "Aa" still puts the
focus in the panel; About's and the corner's Drive players give the focus to the site's own "Stop the video", never to
Drive's frame (Tab ×15 / Shift+Tab ×15 never go in; Stop and Escape bring Play back); a device asking for more contrast
gets High contrast (still light), its change is followed, a "normal" saved before round 50 (no `v: 2`) does not stop it,
and the Accessibility page's "High contrast" button shows the contrast in effect; in forced colours the current page in
the drawer and a dropdown is outlined and the Watch dialog has an edge; on paper the header prints the page's own
address, the logo and name whole beside the build's longest addresses at A4's and Letter's width, and a browser without
`::details-content` opens /contribute/'s answers for the printout; the header's committee line is 12px — offline too,
in the built pages and in the pretend page (`SiteMediaScript`, `ContrastAuto`, `PrintFolds`, `AaPanelScript` need no
build). About a minute. (Its
offline twin, `tests/test_r50_chrome.py`: the built stubs, styles, header, footer and 404 page — every address against
the build's own prefix, read from its `window.SITE`, so it holds on a `/` and an `/aagrapevine/` build —, the swap
scripts in the pretend page, the worker's trim and lean install in Node; `test_pwa_worker.ThePage` checks
that an update says nothing and loads no page again.) And `test_r50_search.py`, the site search and the Documents page: `/search/`'s index built a chunk at a
time on a phone at 4× CPU (no task longer than 0.7 of building it in one go, measured in the same page), a word typed
while the index loads, the search's note without JavaScript, the Drive pictures' smaller files in a phone's list view;
since round 50's second pass a focused result's outline in forced colours (Windows High Contrast), the Documents
preview's Tab and Shift+Tab going round its own controls (never into Drive's frame, made up here with a keyboard trap of
its own) and Escape closing it, each quick collection's number what it shows under a search and then a filter too, and
two documents marked as old price sheets (`op`, as the next sync writes it) listed last with their *Earlier prices* /
*Precios anteriores* badge and never *New* (even with a list that says so). About a minute. (Its offline twin, `tests/test_r50_search.py`: the search kit on made-up
sites, the index, the templates, the Documents page built on made-up price sheets with its script in the pretend page,
and a build.)

Round 50 also adds `test_r50_events.py`, the events' pages, /events/, /meetings/' finder and /photos/ after the audit: an
event page's body starts where the hero's title does; Share stays in the card's text column; on a phone the hero's "Add
to calendar" fills its row; Back to /events/ without the back/forward cache puts the card back; (the second pass) the
flyer viewer keeps Tab on its own buttons — a page of the site stands in for Google Drive's frame, which kept the
keyboard — and Escape closes it; the photo slideshow's picture has its tile's words in every album (a later one and a
covers block too, and the next slide) and Back's close request (a CloseWatcher) closes it, with no history entry; no
album leaves one photo alone on its last row at 2, 3, 4 and 6 columns, folded and after "Show all"; /meetings/' box
matches word starts, shows the groups with any of two words when none has both (and says so) and keeps the filters in
the address through a reload (on a phone a link that sets them opens "Filters"); with motion reduced the countdowns have no seconds tile (three tiles on one
row from 320px), four otherwise; /events/' "Next up" titles are never cut (at 768px; since round 55 at every size, see
below). About 2 minutes. (Its offline twin,
`tests/test_r50_events.py`: the events' JavaScript on made-up events — the "Online" chip's cards, a content/events file
written for a magazine's calendar listing, the photos' words, the meeting finder's words —, the sync's merge of that file
with La Viña's listing, the rules, and the build: `Built` and `Pass2Built`.)

Round 50 also adds `test_r50_print.py`, the printouts after the round-50 audit (print media at a Letter sheet's width):
no printed word paler than 4.5:1 on white paper — the dark cards (the next committee meeting, Meetings' countdowns, the
magazines' cover panels) print ink on white in a thin frame, with no dark block even with background graphics on, and a
video's length and a story's "Area 65" keep their own small pill over the picture; an event's page prints the event
(title, lede, Details, the "About" card) without its breadcrumb, buttons, flyer — large or a thumbnail —, "Useful links",
"More events", "Similar events", magazines and calendar subscription ("Get ready" and "Coming up" until round 54), and
the committee meeting's dates page every date's card or row; /events/ and /meetings/ print no filters,
colour key, side calendar, closed "Past events" / "Add an event" folds, countdown tiles (nor their "this button turns
green" hint) or card and group buttons (every card and group still prints, and the office under each group), while
Read's previous issues still print their summaries; a template's print-only line (`hidden print:block` — how to join,
an event's flyer and outside pages, the Details' Join link) is never inside what the print rules hide; cards, Details
and Meetings' boxes are never cut, a month or year heading keeps with what follows; Contribute's closed questions print their
answers, not its "Show all" toggles; the footer's notice prints once, under the site's name above the page, and the
last section keeps no bottom padding. About 30 seconds. Round 54's second review (December 2026) adds one check (14,
about 45 seconds) and three things to its event page's: the "About this event" card is whole on one sheet and its
heading stays with its words (cut on two sheets in half the printouts since the card's rework); the Details' "Map" and
"All dates" — words without an address — are off paper; and on WIDE paper (A4 or Legal landscape: 64rem or more
inside the margins, where the site's rule for a side column held on paper too) the Details are a plain block, never
capped at the sheet's height with their last rows missing, in ONE column under the lede as on a Letter sheet
(`EventPage.test_the_details_print_whole_on_wide_paper`, print media at 1046 × 717). (Its offline twin,
`tests/test_r50_print.py`: the rules in `main.css` — and, for the Details on paper, in `areas/committee.css` —, the
footer's print rules, the Accessibility page's words, and the build's styles and event pages.)

Round 50 also adds `test_r50_pages.py`, the content pages after the audit: /tracker/ starts without a layout shift;
/published/'s "How we find writers" lands on its section; the Shop's books fold in whole rows and the live line follows the columns; no guest
speaker's line is cut; a phone's /listen/ asks only for the 256px covers; the Bulletin's "On this page". Its second
pass: /listen/'s "Close player" hands the keyboard to the episode's own play button (with a search hiding it, to the
episode list's heading; hiding itself, to the latest episode's card), never to `<body>`; `/listen/?q=season 2` lists Season 2 only and the search and the order survive a
reload; What's New's status for screen readers says "Showing N of M updates" with N what shows; without JavaScript
/listen/ shows no control that does nothing and says why (/read/'s chips are hidden too); with reduced motion — the
device's or the Aa panel's — Home's countdown has no seconds tile (three in a row; two to a row and the minutes a whole
row at 130/150 % text on a phone), and without it the seconds still tick; a /meetings/
search with no Grapevine group (a made-up word, so the day's lists never change the answer) points to the Area's AA
offices and, in Spanish, La Viña's weekly open meeting; the chair's address prints. About two minutes (85–105 s on this computer). (Its offline twin, `tests/test_r50_pages.py`: `Built` and
`Pass2Built` read the build — the RLV e-mail's subject, the tracker's `autocomplete="email"`, the language badges' words,
controls named by their item, the words still to come inside `<span data-nosnippet>`, 12px labels (the integration pass's too: /read/, /contribute/, the digest's month box, the Drive path, the tracker), the digest's archive
line that may go to the next sheet …; `Pass2Scripts`
runs `media.js`, `community.js` and `home.js` in the pretend page and the media filters in Node.)

Round 51 (December 2026) adds `test_r51_connect.py`: the two groups to join (`config/site.yml` `links.google_group`,
`lv_whatsapp`) in the footer's *Stay updated* column in a real browser — at larger text on phones and tablets the
small ↗ stays on the line of its label's last word, never alone at the column's edge. (Its offline twin,
`tests/test_r51_connect.py`, builds the pages itself and checks the footer column, the GVR / RLV checklist's *Stay up
to date*, the Grapevine Read Aloud note on /read/, /listen/ and /accessibility/, and the same pages with links
emptied. `tests/test_r51_whatsnew_mail.py` checks the Area's e-mails on What's New and in the RSS feeds, on data of
its own.)

Round 52 (December 2026) adds `test_r52_tic_tac_toe.py`: Three on the Vine (`/games/tic-tac-toe/`) in a real browser —
the board and its one Tab stop, the question dialog, the computer's turn, presentation mode, the printed table set,
offline. (Its offline twins: `tests/test_r52_tic_tac_toe_core.py`, the game's logic in Node;
`tests/test_tic_tac_toe_csv.py`, the question cards' CSV and its fixtures; `tests/test_presentations_chairing.py`, the
chairing workshop and its Spanish twin.)

Round 54 (December 2026: the event pages reworked — Details first, a compact hero, the flyer large while the event is
to come, compact rows) adds `test_r54_event_pages.py`, on the day's build: EVERY event page and series page, English and Spanish, on a
390 × 844 phone — the Details right under the lede, above everything else, and ending within the page's first 1,700 px;
three actions at most in the hero ("Join on Zoom" — its platform — or "Ask by e-mail for the link" first and the one solid button, "Add to
calendar", Directions, a series' "Subscribe to every date"), none once the event is over and no way back in it; the
Details saying the hero's way in (the same room, the same e-mail) and nothing to join once it is over; the hero ending
2.5rem under its last line —; an event to come, one that is over, a series' page, a date of it and the committee
meeting's dates page on a 320 px phone (nothing sideways, a series' "Add the next date to calendar" menu whole on the
screen); the Details' "Join on Zoom" (the hero's own words) opening the meeting in a new tab (a stand-in answers for the room); a tap on
the large flyer opening the site's viewer with that flyer, Close giving the keyboard back, Enter and Escape, a
"Similar events" tile opening its own flyer, a portrait flyer at 28rem and a landscape one the column's width; from
1024 px the Details in view beside the words (the site's rule for a side column, `sticky-aside`: never taller than the
window — not at 130–150 % text or with relaxed spacing); the first
date of each series at 130–150 % on 320–390 px phones — every step of the breadcrumb inside the screen and 44 px both
ways (the series' name takes a line of its own there), every chip of "Dates near this one" inside its card with whole
words —; a value of the Details that is a link starting on its label's line; and a cancelled event's notice (pages
built for a made-up one: `fixture_pages.py`). About a minute. The review of the reworked pages (the same month) added
17 checks to it (35; about 110 s on one Windows PC with Chrome): a long list of "Useful links" folded under "More
resources (N)" — a native `<details>`, opened and closed by a tap, Enter and the space bar, a 44 px summary, none for
six rows or fewer (`UsefulFold`); a row's button and the fold's summary with whole words on 320–390 px phones at
130–150 % text, the row's icon kept at 100 % (`Narrow`); the Details column on a 1366 × 650 laptop window — its end
inside the window, every row reachable, above the language banner, static in a window under 640 px high (`Laptop`);
the flyer of an event that is over SMALL, with "View flyer" beside it, each opening the viewer — the large flyer only
for an event still to come (`PastFlyer`); the hero's calendar menu closing when Tab leaves it, and the focus ring of
a row's title and of a link of the Details round its words, never through the line under it (`Keyboard`); without
JavaScript the opened menu inside the screen and a landscape flyer in its own shape (`NoScript`); at 150 % text on
640–1280 px screens the small cards' words right under the date tile, and 10rem for the words of a small card that
has a flyer's thumbnail (`Desktop`); and the hero and the Details naming
the way in with the same words. The checks pick their pages from the build by what the pages SAY (a hero's Join button, the flyer's printed
address — `test_r37_event_page.py` `HERO_JOIN`, `HERO_MAP`, `PAPER_FLYER`), not by the markup they check, so a page
that lost its Details' link or its large flyer fails: the rework had renamed the markup four older checks picked
their page by, and they skipped themselves (`test_r37_event_page.py` `PhoneFlyer`, `test_r50_events.py` `Share`,
`test_r50_print.py` `EventPage`, `test_r38_large_text.py`'s date pills) — each of them fails now, instead of
skipping, when the pages have what it looks for and its mark finds none. The
large-text checks of `test_r38_large_text.py` found three layouts of the reworked pages at 130–150 % text on a phone:
the breadcrumb's series step (every Spanish date of a series scrolled 15 px sideways), a date chip wider than its
card, and the committee meeting's dates in a card inside a card (words broken in two) — fixed in
`areas/committee.css`; and `test_r50_print.py` the one "View flyer" link of the committee meeting's later dates on
paper (`main.css`). The review added 5 checks to `test_r38_large_text.py` (33): whole words on 1024–1180 px laptop
screens at 130–150 % text on the event pages and on the committee meeting's dates page (a row of "Useful links" had
printed its words one letter per line beside its button), the breadcrumb on ONE line inside the screen at 640–834 px
at any text size (and no page scrolling sideways there), the two buttons of a committee date's card with whole words
("Calendario"), and a cancelled event's notice with its sentence whole at 150 % with relaxed spacing on a 320 px
phone; and `test_r50_print.py` now also asks that an event's sheet STARTS with the event — its Details right under
the lede, free to run on between two rows — and that a past event's small flyer and its banner's way on stay off
paper. The second review (December 22, 2026) added 18 more checks to `test_r54_event_pages.py` (53; about 4½
minutes on one Windows PC with Chrome): the calendar menus — an item acts when the focus goes to `<main>`, which
holds the menu, as Safari's engine sends it (acted out in Chrome: the Code check has no WebKit), and an item of the
hero's menu shows its focus ring on the white panel (`Keyboard`); the Details whole beside an "About" card alone, and
a focused link of the scrolling column clear of its fade (`Laptop`); a flyer tile's title never cut, and inside its
tile at larger text too (`FlyerTiles`); a series' intro with its next date's time on one line (`SeriesIntro`);
a past flyer's 320 px picture and landscape
shape, and — on EVERY past page with a small flyer — each button of its row beside the tile (`PastFlyer`); the past
banner's lines evenly spaced on every page that is over (`PastBanner`); a row's linked title underlined, a title that
is no link not, and a row's own links apart on a phone (`Rows`); with the fold open, a tap on its bar's lowest pixels
closing it (`UsefulFold`); the "About" card's link button and its "More information" heading in whole words on a
320 px phone at 150 % (`Narrow`); the Details with relaxed spacing in whole words (`LargeText`); the magazines' tiles
in whole words at larger text (`Magazines`); a small card's thumbnail under its date tile in a cell under 24.5rem,
at 115 % text and with relaxed spacing too, on the pages that together show every such card (`Desktop`); the large
flyer's empty box 8rem tall with Data saver on (`FlyerViewer`); and a cancelled notice's sentence in whole words on
its made-up page, on any day (`Notice`). It added one check to `test_r38_large_text.py` (34: a committee date's two
buttons side by side on 390–414 px phones at the default settings) and widened three: the small event cards with
relaxed spacing at 100 % text and at 768 and 1024 px, on pages read from the build (those that together show every
card with a thumbnail, and in each language the one whose cards hold the longest word — the check opened one page,
and would have turned red by itself on January 6, 2027); the breadcrumb's series step never cut by a fraction of a
pixel while the page's own step has room; the rows' shared "View flyer" asked for only when the meeting has a flyer;
and the "Map" page picked by its link, not by a class another link shares. Since then a check that finds no page of
its kind fails where the pages say they have one (`test_r37_event_page.py`: a series' page with a next date and no
date's page found). (Its offline twins: `tests/test_r37_event_pages.py`, `tests/test_r37_spine.py`,
`tests/test_r50_print.py`, and for the styles a browser of today cannot show `tests/test_r50_events.py` `Pass2Css`.)

Round 55 (December 2026) adds `test_r55_poster.py` (7 checks, about 75 s on one Windows PC with Chrome): the poster of
QR Post (`/share/`) in English, in Spanish and bilingual, on both pages — nothing off the sheet, cut or on top of
another line, a date or a clock time never broken, on a phone, on a computer, with larger text and as printed, and with
longer days and times than today's for both meetings (`Layout`: a failure there after a change of `meeting:` or
`grapevine-meeting` in `config/site.yml` means that the poster has no room left for it); one Letter page each for the
poster and the table tent (`Printed`); the pictures *Download PNG* saves
(`Picture`): 2550 × 3300 pixels at 300 dpi, drawn like the preview, the QR code module by module, the same whatever the
visitor's settings (Windows High Contrast too), the page still and the keyboard's place kept meanwhile; the message
without a connection (`Offline`). (The poster's words, on settings of its own: `tests/test_r20_pages.py`
`test_the_poster`.)

Round 55 also measures the events' layouts with the **longest titles**, on any day
(`tests/browser/long_titles.py`: the build's longest event titles in the page's language, plus a few kept there — the
Spanish Area Chairs meeting's, the XLII gathering's, one made up of longer words): the page shows an event in "Next
up" for a few days only, so a title too long for it would have turned the step red by itself on January 9–13 and 20–31,
2027. `test_r50_events.py` `NextUp` puts them into the strip (every title whole, a range of days on one line in its
tile, at 320–1023 px and every larger setting), `test_events_list_browser.py` `Large` into the strip and, in a check of
its own, into the list's cards — each title also beside a flyer, which that check puts on every dated card: the words are
narrow only there, and which events have a flyer changes with the day —, `test_r38_large_text.py` into the small event
cards and the strip. Three checks more, about 3 minutes. When one of them fails with a title the committee has just
used, the page is what to mend, not the title. (A word of 14 letters or more on a small event card, or of 16 on a
card of the list — "Recommendations", "responsabilidades" — still breaks at some widths with larger text or relaxed
spacing: a known limit, which the checks leave out — `SMALL_HOLDS`, `LIST_HOLDS` —, so no such title turns them red.
They count letters of ordinary writing: a long word in ALL CAPITALS is wider and still can; write titles as usual.) The
same round made three checks look only at what is still shown when an event, a post or an offer ends between the build
and the run (`test_r46_events.py`, `test_r50_pages.py` `BulletinList`, `test_r12_u7_shop.py` `OfferBannerGone`),
`test_r46_digest.py` read past the price changes' own "Ver los nuevos precios", which the newsletter prints all through
January 2027, and `test_r47_digest.py`'s quiet month leave out the guest speaker (the talk's title, printed until the
meeting of January 20, put that edition on two sheets). `Large` also makes a 390px window 320px wide: the list's cards
follow it.

Two checks more in `test_r39_media_slides.py` (about a quarter of a minute), after the round's first Code check failed
there as it had on December 19: the keyboard of a presentation's video slide. While Google Drive's player is loading,
Chrome sends the presenter's keys to the slides — a clicker's press turned the slide and took the video away —, and on a
busy computer it sometimes went on so for good (1 try in 10 with 18 browsers side by side). The slides now leave such a
key alone and give the player the keyboard again (`presentations.js` `focusPlayer`, `onKey`). One check presses real keys
while Drive's page (a stand-in) is loading, the other sends the stray keys themselves. A "Target page, context or browser
has been closed" in this module means that a key turned the slide: a fault of the page, not of the runner.

Round 56 (December 2026) adds two files for the grapevine at the top of every page. `test_r56_hero.py` (19 checks, about
4 minutes on one Windows PC with Chrome) looks at the still picture that every page starts with: one page asks for one
picture (`Requests`), no line of a hero's words ends on the grapes on any page of the menus and on the events' pages with
the day's longest titles, English and Spanish, from 360 to 2560 px, with larger text, relaxed spacing and in a short window
(`Clear`: a failure there after a new, long title means that the page needs a `--vine` of its own, `main.css` "The art"),
a phone's bunch is a third of the screen wide and beside the first words (`Large`), no word of a title is cut in two there,
of an event with a far longer name either (`Words`), an event's own page has the same vine as every other (`Alike`), Home's two cards leave the bunch free
(`Whole`), and the words against the very pixels behind them (`Readable`).
`test_r56_live.py` (28 checks, about 2½ minutes) looks at the
live vine that takes its place (`src/assets/js/hero-vine.js`): where it hangs, what it answers (pointer, finger and the
keyboard's focus), for whom it stops or never starts, that it rests when nobody sees it and goes on when the connection goes, and that a missing file or graphics card
leaves the still picture. (It asks the vine with `until()`, never with Playwright's `wait_for_function`: that one takes the
promise which `GVHero.state()` returns for a yes, and waits for nothing.) It starts a browser of its own that draws without
a graphics card (`--disable-gpu --enable-unsafe-swiftshader`), as the runner has none: on such a device the site itself shows
the still picture, so the pages of these checks carry `<html data-vine="always">`, which tells the script to go on all the
same. One page at a time: two that draw in software at once make each other wait. (Their offline twins, in the tests job:
`tests/test_r56_hero.py` — the files, their weight, the stylesheet's rules — and `tests/test_r56_live.py`, which runs the
script's worker half in Node against a pretend graphics card: that it starts as the still picture exactly, never moves a
part too far or in jumps whatever a reader does nor lets a bunch hit a stop, that no light, wire or firefly comes over a word,
nor a falling leaf (on a phone it goes on behind them, faint), that no wire hangs there without lights, that it rests, and gives up when it is too slow or the graphics card is only the processor.)

Round 62 (December 2026) adds two files. `test_r62_posters.py` (5 checks, about a minute on one Windows PC with Chrome): on
every month's poster in both languages each line of words in the masthead and the foot is readable on what is really
painted behind it — the month's sky, its scene, the ground (`Readable`) —; the pictures move for a moment, stand still
within 5 seconds, end exactly where they are drawn, and never move with *Reduce motion* (`Movement`). `test_r62_fixes.py`
(3 checks): from the first minute of a price change's day the order forms and catalogs from before it say "Earlier prices" on
`/shop/`, with a note beside them, and no form's name is cut on a phone; the card of a video that plays on YouTube only
opens YouTube. (Their offline twins: `tests/test_r62_posters.py`, `tests/test_r62_fixes.py` — which also keeps
`config/site.yml` → `site.url` on grapevine.neta65.org; `tests/test_r43_seo.py` does so for the pages and the posters.)

Round 64 (December 2026) adds `test_r64_group_mail.py` (9 checks): the committee's e-mails on
`/bulletin/#committee-emails`, right above the Area's, on pages built from e-mails and a Google Group of its own — the
order after the posts, the same card and columns as the Area's and the two told apart by the words and colour over their
headings, the keyboard through the rows and "Show all N", a whole row opening its e-mail, the button to the
e-mail group's own card, `/stay-updated/#group-email` (at the top of a phone's window in both languages), and that card's
*Past e-mails* back, the hero's jump, 320 and 390 px at 150 % text, the Spanish page, contrast in both themes, paper. (Its offline twins: `tests/test_r64_group_mail.py`, the robot's part — a made-up
group's page read, what is kept and what goes, what is never kept, What's New, the settings and the guides —, and `tests/test_r64_group_mail_pages.py`, the filter, the built pages, the feeds, the search and `/status/`.)

Round 65 (December 2026) adds `test_r65_report.py`: the Tracker's service expense report, with its graphs, on a made-up year
added up by hand. On the screen, in both languages: the numbers, the sentences and each bar's length, nothing
sideways from 320 px up nor at 150 % text, the marks in both themes and in high contrast. On paper, in Chrome's own PDF with
"Background graphics" off: the marks are really there and can be told apart without colour, the summary is whole on the first
page, the signatures stand on the page of the total, each page has its foot ("Page 1 of N"), no text is under 8 pt
(with a pasted link in an entry too), a category that runs over to another page has its name there again and its total only
once, no line is cut in two, no page ends with a title or a group's name, a long category leaves no last line alone on the
next page, no page in the middle stays a quarter blank, the scale of a long graph keeps its "$" from $10,000 up, and A4 loses
no word. Then the Summary's **Print this report**, the browser's own Print (Ctrl+P), and January 1. (Its offline twins:
`tests/test_expenses_core.py` `TheReportsFigures`, `tests/test_expenses_app.py` `TheReportsSheet` and
`tests/test_expenses_page.py` `ReportSheet`.)

Job `tests` (45 min since round 40 — about 4,400 tests, 32–33 minutes on a slow runner —, 35 from November 2026, 25 from October 2026, 15 before; about 6 minutes on a quiet runner, 25 on a slow one before round 40, since `GateLists` moved to its own workflow,
`gate-lists.yml`, in November 2026): Python 3.12,
`pip install -r requirements.txt`, Node.js 22 + `npm ci` (the tests that run the site's own JavaScript
through `tests/nodejs.py` — the district report, the offline worker, the digest parity, the one-tap
phone links — are skipped without them), `python -m unittest discover -s tests -v` (no translation models
are downloaded, so model tests are skipped; `tests/browser` skips itself without `GV_BROWSER_SITE`), then
`send_digest --dry-run` into the runner's temp folder (a smoke test of the optional e-mail). Dependabot
PRs therefore show a ✓/✗ before merging (the chair merges only on green), and a push that breaks the
tests shows a red ✗ on its commit. A push runs this alongside *Website update*, which since October 2026 runs the
same offline tests (all but `DATA_TESTS`, `CONTENT_TESTS` and `LIST_CHECKS`, `scripts/ops/gate_tests.py`) before it
publishes a change of the code, and publishes nothing when they fail: a red ✗ here means "fix or revert that
change"; the live site keeps the version before. A slip in the committee's files (`content/`, `config/`, the
glossary, the overrides) turns only this check red: *Website update* publishes, and the sync and the build leave out
what they cannot read.

Two tests guard the code itself (both since October 2026). `tests/test_settings_used.py`: every key of
`config/site.yml`, `expenses.yml`, `carry.yml`, `history.yml` and `orientation.yml` must be read by some code (a
Spanish twin `<name>_es` counts when `<name>` is read; the map-like keys — `meetings.feeds[].region_types`, the
months of `carry.yml` `tips` — are listed in the test with their reasons), and every setting the templates, the
build's JavaScript or the sync read must exist or be read with a default. `tests/test_unused_code.py`: a filter,
shortcode, shared macro (`src/_includes/macros`) or i18n key that nothing uses fails (an i18n key counts when it is
written out, built from a written prefix, or `<a read key>_one`), and every non-HTML page declares `layout: false`.
The parts that judge the committee's own settings (a key it added that no code reads yet, one it deleted that a
template reads) are `CONTENT_TESTS`: only this check runs them.

The mid-October 2026 features added these to the lists in `scripts/ops/gate_tests.py` (each judges what the committee
or the daily sync changes, so it must never stop a publish: this check runs it, and goes red instead):
`DATA_TESTS` `test_r12_u2_contribute.RealData.test_la_vinas_topics_and_their_links` (La Viña's suggested topics in the
day's `editorial.json`: the recorder's list and their "Record a story on this topic" links); `CONTENT_TESTS`
`test_r12_u5_gvr.DailyQuestionsRealCsv.` (`content/booth/booth.csv`: the question of the day on About and `/gvr/`),
`test_r12_u5_gvr.OfficeAddresses.` (`links.gvr_office_email` / `rlv_office_email`: each only a valid e-mail address,
any domain), `test_r12_u6_newcomers.RealSettings.` (the "New to AA?" card's `links.aa_find` / `aa_is_aa_for_you` /
`aa_meeting_guide`, each with its `_es` page, and our Area's `meetings.feeds` offices) and
`test_r12_u9_meeting.RealDeck.`, `.Texts.`, `.NextMonth.` (`config/presentations/committee-meeting.yml`: its
`paperwork:` passes the checker, its texts word for word, what "Start next month" clears and keeps — the gate tests
the code on `tests/fixtures/presentations` instead).

Round 34 (November 2026, the GVR / RLV corner's bingo cards) added `CONTENT_TESTS` `test_bingo_csv.Real.`
(`content/bingo/bingo.csv`: no problem line, enough squares in both languages for a 10×10 card with each magazine
choice and occasion, the three information squares pinned, the meeting lines in the words `config/site.yml` gives —
the gate tests the checker on `tests/fixtures/bingo_csv/` instead) and `test_r34_bingo.RealContent.` (a build of the
bingo pages of its own from that file and `config/site.yml`: at least 200 squares, the e-mail, both meetings' lines,
the three pinned squares on the default card in both languages, its words at 6 pt or more), and `DATA_TESTS`
`test_bingo_csv.Real.test_the_build_fills_every_square` (the meeting squares filled in from the day's
`weekly_open.json` and `config/site.yml`). The rest of `test_r34_bingo.py` — the classes the gate runs — builds the
pages from the fixture pool `tests/fixtures/bingo_csv/pool.csv` (`BINGO_CSV`: 48 squares copied from the real file
and three whose words are markup), never from the committee's file.

Round 37 (November 2026, every event's own page and the site search) added `DATA_TESTS`
`test_r37_search.RealIndex.test_the_size_budget` (each language's search index of the day's data under 4,000,000
bytes since round 39 — 1,600,000 before, 1,400,000 until the writers archive's stories joined it), `.test_the_query_table_on_the_days_data`,
`.test_every_new_kind_is_there` and `.test_nothing_says_how_to_join` (the search on the day's flyers, events, issues,
Book of the Month and weekly open meetings: no Zoom ID or meeting link in it), and, with the round's last fixes,
`test_r35_ev_weight.Budget.test_what_a_reader_without_a_browser_takes_from_the_page` (`/events/` built from the day's
`events.json`: under 170,000 characters of text and link addresses in each language — one more monthly series dated
through `events_until` adds about 27,000, so an event file or a series the committee adds could otherwise stop every
publish). The rest of `test_r37_search.py` and of `test_r35_ev_weight.py` (`ThePage`: the cards' own weight, on
events of its own) is code, and the gate runs it.

Round 41 (December 2026, the Documents page: the Library and the Portfolio in one) added `DATA_TESTS`
`test_r41_documents.Union.test_every_card_of_both_pages_once_and_nothing_else` (the page's list on the day's
`pdfs.json` and `drive.json`: every file either old page listed, each once) and
`test_r41_documents.NoOldLinks.test_the_built_site_links_neither_old_page` (the whole site built from the day's data
and the committee's files: no link to `/library/` or `/portfolio/` in any text file it writes), and `CONTENT_TESTS`
`test_r41_documents.CommitteeTitles.` (the committee files' titles written by hand in `overrides.yml` and
`config/presentations`: the Spanish ones, and the English ones of the Spanish decks) and
`test_r41_documents.Guides.` (the documentation: no guide sends the committee to Home for a Drive file; the README's
*More on this site* and every list of the committee tabs as the templates make them).
The rest of `test_r41_documents.py` — the list on made-up files, the page built from them and `library.js` run on
it — is code, and the gate runs it.

Round 46 (December 2026) added `CONTENT_TESTS` for what the committee writes: `test_r46_events.TheFiles.` and
`.TheirPages.` (the four Grapevine Area Chairs Service Meetings of 2027 in `content/events`: Wednesdays 3 to 4 PM
Central with the day's offset, AA Grapevine's, on Zoom with the link from grapevine@neta65.org, their text in both
languages, a service meeting — and their pages, cards, filters and calendar entries); `test_r46_oiaa.RealSettings.`
(`config/site.yml` `meeting.oiaa_listing`: our listing in OIAA's meeting directory, its address exactly, and
how-to/settings.md's row for it); `test_r46_mail.Docs.` (`sources.area_emails`: its three settings, `archive_url` a
Mailchimp page or `""`, and the guides that describe them); `test_r46_gsc.Docs.` (the Drive comment in
`config/site.yml` and the guides name the `77gsc` folder, its category `gsc` and its Documents type `?cat=gsc-77`;
`data/translations/overrides.yml` gives the 77th Conference's two files their Spanish titles).

Round 54 (December 2026) added `CONTENT_TESTS` `test_r54_passcode.TheFiles.` (the four events of January 2027 held on
Zoom give their passcode in a `passcode: "…"` line under `meeting_id:` — the passcode their text says, the sentence
still in the text for the calendars —, every file of `content/events` with the line says the line's passcode in each
text it writes (the description and its first 400 characters, in English and in Spanish) and no other passcode
anywhere in its text, the town hall that is over has none, and no file of `content/events` has a
`passcode:` the site cannot use: no quotes, a character or a length no Zoom passcode has, no link and no meeting ID)
and `test_r54_passcode.TheGuides.` (the guides say the line, its quotes and where it shows). The rest of
`test_r54_passcode.py` is code, and the gate runs it: the sync's reading of the line on made-up files, the Markdown
reader that takes the sentences about joining out of a text, the page model on made-up events, and the whole site
built twice from made-up data — with the events' passcode and without — and compared output by output (only the
events' own pages differ: the passcode is in no place where it was not before).
Round 47 adds two more for the guides: `test_r47_digest.Docs.` (how-to/email-and-alerts.md, how-to/pages-and-code.md,
this file and the README say the digest prints as a two-column newspaper and name its browser check) and
`test_r47_bulletin.Docs.` (`content/bulletin/README.md`, `how-to/bulletin.md` and the README say what *Print / save*
does).
The rest of these modules — and all of `test_r46_digest.py` — is code on files and settings of their own, and the
gate runs it; committee edits (`tests/committee_edits.py`) turn the OIAA setting off and write `show: "5"` and the
sign-up address without its `https://`, so the gate-list check proves none of it needs the committee's values.
Round 51 added no list entry: `test_r51_connect.py` and the round's changes to `test_stay_updated.py`,
`test_seo_head.py` and `test_r35_head.py` follow `config/site.yml`'s `links.google_group`, `lv_whatsapp` and
`gv_read_aloud` (an empty one: its part left out — `EmptySettings` builds the pages with links emptied), and
`test_r51_whatsnew_mail.py` checks the code on e-mails of its own (its `RealData` runs the day's
`data/raw/area_emails.json` through the same code, with no fixed expectation of it), so the gate runs them all.
Round 64 added `CONTENT_TESTS` `test_r64_group_mail.Docs.` (`sources.group_emails`: its two settings, right after the
Area's; `links.google_group` a Google Group's address or `""`; and the guides that describe them, with the number of
sources and data files they give). The rest of `test_r64_group_mail.py` and all of `test_r64_group_mail_pages.py` is
code on a made-up group's page and settings of their own, and the gate runs it.

### `dependabot.yml`

Monthly grouped PRs for GitHub Actions and npm (minor/patch only), checked by `check.yml`. Python packages in
`requirements.txt` float within their current **major** version (`>=x,<next-major`), so each daily run picks up
minor/patch releases automatically; since October 2026 a third entry (`package-ecosystem: pip`, group
`python-packages`, `update-types: [major]`, prefix `chore(deps)`) opens one monthly PR when a new **major** version
is out, which raises the cap (minor and patch updates are ignored there). `yt-dlp` is deliberately uncapped — it
must keep up with YouTube changes — and ignored by Dependabot. A fourth entry (since October 2026,
`package-ecosystem: pip`, `directory: /scripts/ops`, `allow: playwright`, monthly, prefix `chore(deps)`, at most one
open PR) moves the exact `playwright==…` pin of `scripts/ops/requirements-browser.txt` — the CI-only file of the
browser checks and the posters' share pictures; `requirements.txt` is unchanged — to each newer release, minor and
patch included, so it keeps up with the runners' Chrome; the Code check's browser checks run with it before it is
merged. `tests/test_automation.py` → `Dependabot` checks the entries and that every package but yt-dlp is capped
below its next major version.

**lite-youtube-embed stays on 0.3.x** (since November 2026). Dependabot's pull request #24 (0.4.0) was closed and
Dependabot was told `@dependabot ignore lite-youtube-embed minor version`; the npm entry's `ignore:` says the same
(`dependency-name: "lite-youtube-embed"`, `versions: [">=0.4.0"]`: every release from 0.4.0 on — for a 0.x package
Dependabot calls 0.4 and 0.5 minor updates, which is why PR #24 came at all, so `"0.4.x"` alone would let 0.5.0 into
the grouped `site-tools` pull request; 0.3.x patch releases still come), so the hold is visible in the file and lasts
even if Dependabot's own memory of that comment is lost. `package.json`'s `^0.3.5` keeps `npm` on 0.3.x as well (for a
0.x version a caret allows only patch releases). Why: 0.4 renamed the element's `needsYTApi` to `playbackMode`.
`src/assets/js/pwa.js` `plainPlayer` sets `needsYTApi = false` just before a preview starts, which 0.4 no longer
reads, so on phones and in Safari the videos would leave YouTube's privacy-enhanced mode (youtube-nocookie.com) for
its full player from youtube.com; and iPhone and iPad Safari would load YouTube's player (1–2 MB, with Google ad
requests) as soon as a page shows a preview, before any tap, whatever Data saver and the Video captions setting
say. The guards: `tests/test_pwa_worker.py` → `ShippedPlayer` (the copy the build ships,
`node_modules/lite-youtube-embed/src/lite-yt-embed.js`, still reads `needsYTApi` and still builds the
youtube-nocookie.com player) and, on the built site in a real browser, `tests/browser/test_r12_u4_aa_browser.py` →
`PrivacyPlayer` (an Android phone, an iPhone and a Mac's Safari, emulated: nothing from YouTube or Google before the
tap, then a youtube-nocookie.com player — it fails with 0.4.0). Taking 0.4 or later on purpose means, in one pull
request: raise `package.json` and `package-lock.json` (`npm install --save-dev lite-youtube-embed@^0.4.0`); change
`plainPlayer` (0.4 picks its mode when the preview appears, so a switch at the click is no longer enough), its test
in `tests/test_pwa_worker.py` and `ShippedPlayer`, the privacy note on /watch/ (`media.privacy_yt`: "Videos load
from YouTube's privacy-enhanced mode (youtube-nocookie.com) only when you press play."); remove the `ignore` entry,
and change `tests/test_automation.py` → `Dependabot.test_the_site_tools_without_lite_youtube_embed_0_4` with it (it
checks that entry and the `^0.3` in `package.json`) — and see `PrivacyPlayer` pass on the Code check.

## Sync modules

All modules follow the same conventions (see [DATA_SCHEMA.md](DATA_SCHEMA.md)): `main(argv)`,
`python -m scripts.sync.<name>`, output via `save_raw()`, cumulative `merge_items()` (preserves
`first_seen`, never drops items on a bad day), `ok=false` + error message on failure, time-boxed,
`--dry-run`. Each module's docstring is the detailed reference.

| Module | Source → output | Normal path | Fallbacks / safety | Useful flags |
|---|---|---|---|---|
| `articles.py` | aagrapevine.org `/magazine`, aalavina.org `/la-revista` → `articles.json` | Issue hub pages (titles, bylines, public teasers, card images); each article page fetched once for issue/topic/section/paywall flag; the editor's letter of an issue without a cover first, outside the caps — its picture is the portrait front cover (kept only when portrait, as a ≤ 480 px WebP; the hub's hero banner never) — since round 49 also for an issue NEWER than the hub's that only the archive shows yet (an `issues` entry with `source: "archive"`, `archive_issues`; its stories stay back catalogue until a hub lists it), and with the publisher's full-size picture kept as `cover_src` / `cover_size` (for the issue "A magazine cover is missing"); La Viña's glued addresses (`/revista/enerofebrero-2027/<slug>`, since January–February 2027) give their issue key too | Home page / `/revista-2` if a hub fails; an archive page whose stories' addresses name no readable issue says so ("… lists N stories but no issue can be read from their address (e.g. …) — the address format changed?", round 49) instead of "lists no stories"; missing fields retried ≤ 3× a week apart; a letter with no portrait picture yet asked again daily, ≤ 7× per issue. **Never stores article bodies.** | `--max-details 40`, `--max-seconds`, `--no-details`, `--only gv\|lv` |
| `crawl.py` (+ `crawl_rules.py`, `crawl_pdf.py`) | both sites → `pdfs.json` (+ `hub_problems`), `data/state/crawl-state.json`, `src/assets/cache/pdf/` | Sitemaps → priority queue (hubs daily **whatever they last answered** — `HUB_PATHS` / `KIT_PAGES`; a failing hub is retried after `HUB_RETRY_H` = 12 h, so at every run —, new pages, changed `<lastmod>`, events, re-checks every `recheck_days`); conditional GETs; ~30 % of time on PDF work (download ≤ `pdf_details_per_run` new PDFs ≤ `pdf_max_mb` for page count/title/thumbnail, each **read in a child process**, `python -m scripts.sync.crawl_pdf --analyze`, `PARSE_TIMEOUT_S` = 60 s and on Linux `PARSE_MEMORY_MB` = 2048 (`RLIMIT_DATA`); HEAD others) | Resumes daily from state; since October 2026: a page that answered 200 before keeps its PDF links through a first 404/410 (`gone_strike_at`, re-checked the next day) and drops them only on a second at least `GONE_CONFIRM_H` = 24 h later; another host is asked twice before it counts as down for the run, and its other PDFs are re-queued with no strike (`pdfs_requeued`); robots.txt refusals are `head.error = "robots"` with a 30-day `next_try`, never a strike; a robots.txt answering 5xx / 429 / nothing closes its host for `ROBOTS_RETRY_S` = 600 s, and on the magazine sites leaves their pages and PDFs untouched for the next run (a `stats.warnings` line); the parse attempt is recorded before reading (`details.error = "parse: interrupted"`), so a file that crashes or hangs the reader is retried after 2, 4, 8, 16, then 30 days; `prune()` forgets junk paths and pages gone (404/410/400) for `PRUNE_GONE_DAYS` = 90 that are not in the sitemap and no page linked meanwhile (hubs never); PDF dates are the Central day of `Last-Modified`; a PDF becomes `gone` only after **two** failing checks at least 24 h apart (404/410, or an HTML page where the file was — `gone_strike_at` marks the first; until then such an answer is only a strike: the error page's Last-Modified / Content-Length never replace the file's date and size, and a first download that got one is retried with the normal back-off, its details turning final only once the PDF is gone); a gone PDF that a page still links is re-checked after a week, later monthly, and comes back when it answers; a PDF on **another** site whose host has not answered at all for 30+ days (4+ tries, `head.unreachable_since`) is gone too — the magazine sites' own files are never retired that way; skip rules for login/cart/paywalled paths; PDF author metadata deliberately not read (anonymity) | `--minutes N` (0 = rebuild from state, no network), `--details`, `--url`, `--max-pages` |
| `podcasts.py` | shows in `sources.podcasts` (`gv` AA Grapevine's Podcast, `wo` Grapevine Weekly Open AA Meeting, `lvo` La Viña's Reunión abierta semanal; a show's `lang` wins over its feed's, `weekly_open` marks a meeting's recordings) → `podcasts.json` (category = show key) | RSS via requests + feedparser | Previous episodes kept on a bad feed; one show failing leaves the source ok (the other shows still update): it is named in `stats.warnings` (the run page, `/status/`) and in `stats.shows` (`error`, `failing_since`), and after 7 days in the *stopped updating* issue as "Podcasts — <show>"; only every show failing fails the source; an episode that leaves the feed is `gone` only when its audio 404/410s; weekly discovery of new show feeds, never auto-added: listed under *New podcast feeds found* in the *Website update* run summary (with a `::notice`), and in `stats.discovered_feeds` of `podcasts.json` / `status.json` (the `/status/` page does not show them) | `--limit`, `--discover`, `--no-discover` |
| `youtube.py` | channel `UCI9uFLJ__aXT3-At0PlPWUQ` → `youtube.json` | Channel + uploads + playlist RSS every run | yt-dlp full listing weekly and a few dozen per-video detail fetches per run; if yt-dlp is blocked on CI IPs, RSS alone keeps the site current; a bot check, captcha, rate limit or time-out stops that run's per-video details without counting against the video (`detail_fails` counts only per-video failures such as an age gate or an extractor error; after 3 a video is not asked again) — since October 2026 said in one plain `stats.warnings` line (`bot_check_note`: "details stopped: YouTube answered with a bot check (“confirm you’re not a bot”) — nothing is wrong on our side; videos keep their last known details", or "listing stopped: …"; warnings capped at 200 characters; since November 2026 Website update's run summary also shows that line as a yellow `::warning title=YouTube videos::` — only on a run that asked YouTube itself (the row's `attempted` not older than the run's `STARTED`: the nightly full update, a push that changed `sources.youtube`; a quick or morning run keeps the last full update's line under *Notes* only) — the source stays `ok` while the feeds work, so a bot-check day is a warning, never a failure, never in `health` (no issue), and the videos keep their last known details; there is deliberately no YouTube Data API key: occasional blocked days are accepted — `tests/test_youtube.py` → `BotCheckDays`); deletions confirmed via oEmbed only after a complete listing | `--backfill`, `--no-backfill`, `--details`, `--backfill-minutes` |
| `instagram.py` | two accounts → `instagram.json`, `src/assets/cache/ig/` | Graph API Business Discovery if `IG_ACCESS_TOKEN`+`IG_BUSINESS_ID`; else the public profile **embed** page (~60 instagram.com requests in the nightly run, ~30 in each midday and evening refresh — about 120 a day; see the politeness row) | web_profile_info JSON → profile HTML → optional RSSHub mirrors → post embeds; keeps last posts when all fail. Removal sweep (since October 2026, public pages only): up to `recheck_per_run` (30) posts no longer listed in a full run, and since November 2026 up to `recheck_per_quick_run` (25) in each midday and evening refresh (`--quick-sweep`: `run_all --refresh`, `REFRESH_ALSO`; no enrichment, `--max-minutes 4`), are looked up through their post embed, oldest-checked first (with 256 kept per account, every post about once a week; the arithmetic is in `config/site.yml`); the sweep stops with less than `SWEEP_RESERVE_SECONDS` (45) of the module's time left ("… the run's time budget is nearly used up (N of M looked up) — the rest comes first next run"), each embed waits the instagram.com session's 2.5 s + 0–1.5 s; two "not there" answers ≥ `GONE_CONFIRM_HOURS` = 12 h apart remove the post and its picture — an answer counts only when a post embed of the **same account and the same kind** (a post or a Reel: `embed_kind`, `Fetcher.last_ok`) worked after it in the same run, so one account's (or kind's) unusable embeds never remove the other's posts; with none yet, one control request per unproved account and kind goes to that account's newest listed post of that kind — or, with none of that kind listed (the listings never say which posts are Reels), to the account's newest listed post of any kind, since every post's embed has the same address and a deleted Reel must still leave the site; with nothing of that account listed today, nothing is decided, and `stats.warnings` says "removal re-check: N post(s) showed no usable embed, but no embed of a post of the same account worked after that (a login wall, a block, or embeds that do not work for that account?) — nothing was decided"; a 429/401/403/login redirect stops the sweep; marks in the envelope's `removal`, results in `stats.removal` `{checked, missing, removed}`; hand-listed posts are never swept. A YAML mistake in `content/instagram.yml` (since October 2026) keeps the last update's hand-listed posts as they were, pictures and all, with the `stats.warnings` line "content/instagram.yml line N: YAML error — … — the N hand-listed post(s) of the last update are kept, pictures and all, until the file is fixed". `sources.instagram.anonymous: false` (or env `IG_ANONYMOUS=0`) disables every non-API request: only the API + `content/instagram.yml` | `--strategies`, `--account`, `--keep`, `--quick-sweep` (no enrichment, `recheck_per_quick_run`), `--no-enrich` (also skips the removal sweep), `--recheck N`, `--max-minutes N`, `-v` |
| `drive.py` (+ `drive_listing.py`) | public Drive tree under `drive.root_folder_id` → `drive.json` (documents, photos, flyer events, bulletin posts — Drive folder `bulletin` / `boletín`, or the older `announcements` / `anuncios`; a post's name may carry `(pinned)` / `(fijado)`, `(until …)` / `(hasta …)` and `(from …)` / `(desde …)` — also `publish` / `publicar` — → `extra.publish`, taken out of the headline only when it holds a date; an undated scheduled post is dated its `(from …)` day) | Public "embedded folder view" HTML (no key) | Drive API v3 when `GOOGLE_API_KEY` is set (falls back per folder); a folder only counts as read when Drive returned a real folder page, so a network error never deletes items; since October 2026 a folder (or the root) that held files and lists empty is kept for one run (`empty_folders` `{id: since}`, its files `unconfirmed` → `held`) and removed when the next run sees it empty too; `stats` count what is not published (`loose_skipped`, `unreadable_folders`, `depth_limited`, `unconfirmed_folders`; `skipped_panels` = panel numbers) — and since October 2026 the run log counts them too, never naming a file or folder that is not published ("N entries outside the panel folders (not published)", "N folder(s) deeper than 6 levels (not read — move their files up)", 6 being `--max-depth`; an unreadable folder by the folder above it and its Drive address `…/drive/folders/<id>`, a file that fails by its folder and file id); text downloads stop at `MAX_TEXT_DOWNLOAD` (3 MB), a `.docx` over `MAX_DOCX_ENTRIES` (500) parts or `MAX_DOCX_UNZIPPED` (25 MB) unpacked is not read; a numbers-only date in a name that could be read two ways → a `stats.warnings` line naming the file; spreadsheets and `PRIVATE`/`(Responses)` names never published (the covers folders' `_index.csv` checklists included); since November 2026 the magazine covers in `photos/` (`GV_2026-11_November.jpg`, `LaVina_2026-06_Noviembre-Diciembre.jpg`, or any picture in a `…_covers` folder) carry `extra.cover` and are dated by their issue, never by the listing — `/photos/#covers` (docs/DATA_SCHEMA.md) | `--no-api`, `--max-depth`, `--max-minutes`, `--include-loose` |
| `editorial.py` | `/contribute`, `/temas-sugeridos`, La Viña's yearly themes document (the newest "Temas de LV <year>" linked from `/recursos`: `sources.lavina.themes_page` / `themes_link`) → `editorial.json` | Grapevine editorial calendar (themes + deadlines) and its suggested topics (the departments and the "always in need of" topics its introduction names — none found is a `stats.warnings` note, not a failure; topics without a calendar are "no themes found"); La Viña evergreen topics; La Viña's dated themes — every year in the document (pypdfium2 text, read in a child process with a 60 s / 2 GB limit: `crawl_pdf.page_texts_isolated`; the issues and themes paired in order and checked: as many themes as issues, deadlines readable and in order, each 1–15 months before its issue; ≤ 20 MB) and, since December 2026, the page of La Viña's questions for each theme of a year (the topic's `summary`; not read = a `stats.warnings` note, the questions read before stay). 4 requests a day | Three parts, each on its own: a parsed part replaces its topics (the themes document only for the years it covers); a part not fetched or not understood — no document linked, a document that cannot be downloaded or read (also a reader that crashes or hangs: "the document reader stopped: …"), a changed layout — keeps its previous topics (`ok: false`, "lv-themes: …") | `--only gv\|lv\|lv-themes`, `--gv-html FILE`, `--lv-html FILE`, `--lv-resources-html FILE`, `--lv-themes-doc FILE` (the document, or its text with pages split by form feeds), `--force`, `--dry-run` |
| `weekly_open.py` | `/grapevine-weekly-open` → `weekly_open.json` | Parses day/time/Zoom ID/passcode (`find_passcode`: Zoom's characters — letters, digits, `@ * _ - .`, at most 10 —, the first code after password / passcode / contraseña / código de acceso that holds a digit; one without a digit only at the end of its sentence ("Passcode: WORD", "is WORD", "with password WORD") and not a sentence word or stand-in such as TBA, `PASS_WORDS`, nor a run of x's), converts to Central | Previous item kept on failure; a passcode not read today → yesterday's kept and a note on `/status/` (`stats.passcode_kept_since`); a La Viña `starts` that is no day → ignored with a note | `--html FILE` |
| `audio_project.py` | aagrapevine.org `/audio-portal`, aalavina.org `/graba-tu-historia` + `/instrucciones-graba-tu-historia` (`sources.grapevine.audio_project`, `sources.lavina.record_*`) → `audio_project.json` | The story lines: phone number, keys to press, length, the e-mail address for recordings (Cloudflare-protected → decoded), the no-speaker-recordings note, Grapevine's playlists, La Viña's copyright sentence. 3 requests a day | A page not fetched or not understood keeps that part's previous data (`ok: false`); when only La Viña's instructions page fails, its steps come from the previous run and the rest is fresh (`ok: true`, a note in `stats.warnings`) | `--dry-run`, `--html-dir DIR`, `--save-html DIR` |
| `area_emails.py` | NETA 65's Mailchimp "Email Campaign Archive" page (`sources.area_emails.archive_url`) → `area_emails.json` | ONE request a run (no retry, 20 s, at most 2 MB, the committee bot's User-Agent), in the nightly full update and the midday and evening refreshes (`REFRESH_ALSO`) and a push that changed `archive_url`. Each row → date (MM/DD/YYYY), subject, link (https; only eepurl.com, campaign-archive.com, mailchi.mp, list-manage.com). Accumulates: every e-mail ever seen stays, up to 300 (the page lists 20) → `/bulletin/#area-emails` (`build_area_emails`, `cmAreaEmails`) | A failed request, a page that lists nothing or one that is not the archive deletes nothing (`ok: false`). Mailchimp's robots.txt disallows robots: this one public page of the Area's own list is read anyway, as the owner asked — `archive_url: ""` stops it | `--dry-run`, `--html FILE` |
| `group_emails.py` | the committee's own Google Group, its public page (`links.google_group`) → `group_emails.json` | ONE request a run (no retry, 20 s, at most 5 MB, the committee bot's User-Agent, robots.txt respected), in the nightly full update and the midday and evening refreshes (`REFRESH_ALSO`) and a push that changed `links.google_group`, `sources.group_emails.read` or the module. The page says each conversation twice — a data block (`AF_initDataCallback`, a JavaScript literal: `read_js` reads it, nothing is ever run) and its visible rows —, and both must name the same ones. Of each: the subject, the time and the link, **never** who sent it, its text or an address (PRIVACY in its docstring). Accumulates, up to 300 (the page lists about 30); one deleted in the group leaves the site when the page reaches back to it → `/bulletin/#committee-emails` (`build_group_emails`, `cmGroupEmails`) and What's New (`group_email_news`) | A failed request, a page that is not the group's or one in another form deletes nothing (`ok: false`, the reason in the site's own words, never the page's); a page that suddenly lists none waits for a second read at least 12 hours later (`empty_since`). `sources.group_emails.read: false` or an empty `links.google_group` stops it (`stats.disabled`; the e-mails kept stay). If Google changes the page, `parse_group` is the place: try a saved copy with `--dry-run --html` — and never commit that copy, it names people | `--dry-run`, `--html FILE` |
| `shop.py` | aagrapevine.org / aalavina.org store pages (`sources.<pub>.botm`, `subscriptions`, `subscription_regions`, `specialty`, `books`) → `shop.json`, `src/assets/cache/shop/` (book covers and their art crops: `books/`) | Daily: each Book of the Month page + its product page (price, bulk-book tiers), each subscriptions page + its region listings, and (since round 40) each books listing (~14 requests); monthly: one product page per subscription type (the short descriptions); weekly: the specialty pages — greeting cards, pocket planner, wall calendar and the holiday cards (7 pages: product pages, La Viña's `/tienda/articulos-especiales` listing, Grapevine's `/store/specialty-items` as a fallback); each product picture once (≤ 4 new a run; book covers ≤ 12 new a run, each saved whole and as a square of its art without the title — `book_art` rows by SKU fix one by hand) | Each part is independent: a page not fetched or not understood keeps that part's previous items (`ok: false`); a region listing without one readable price counts as not parsed; a Book of the Month page with no offer is not an error. The holiday cards are **seasonal**: a store that stops showing them (their page gone and no listing showing them) is not an error — the last good item is kept with `extra.missing_since` (+ `stats.specialty_out_of_season`), `build_data` shows it 14 more days (`SHOP_SEASONAL_GRACE_DAYS`), then leaves it out until the next season's read; a holiday page that answers but is not understood, or is down while a listing still shows it, is an error like any other; the other three kinds never depend on it. `sources.<pub>.specialty_skip` hides a kind (deleting a product page's line only moves the item to the listing). A books listing that answers without a book, a price or a SKU, or with more than 10 pages, is an error (that store's books kept); a book a listing drops is kept with `missing_since` (14 days on the site, 120 in the raw file); the store's order is kept steady (`store_order`: neighbours trading places never reorder `/shop/`, another order is taken when two reads agree) | `--dry-run`, `--refresh-specialty`, `--refresh-types`, `--no-images`, `--books-only`, `--all-book-images`, `--html-dir DIR`, `--save-html DIR` |
| `announcements.py` | `content/bulletin/*.md` → `announcements.json` (the `/bulletin/` page; a post needs no header: title from its first heading or file name, date from its file name, else its `publish:` day, else its first sighting; `publish: YYYY-MM-DD` schedules it — `extra.publish`; a bad value, or one after `expires:`, is a file problem; `stats.active` counts the posts shown today, in Central time; pasted HTML → Markdown; links to pictures / documents saved next to it → `/bulletin/files/`, which `eleventy.config.js` publishes); `content/events/*.md` → `manual_events.json` (hand-written `title_es` / `summary_es` — or `title_en` / `summary_en` — → `extra.own_i18n`, used by build_data instead of a machine translation) | Markdown + YAML front matter (no network) | The folder is the source of truth; a file with a formatting mistake is skipped and reported on `/status/` instead of breaking the run | `--dry-run` |
| `quote.py` | aagrapevine.org `/`, aalavina.org `/` (`sources.<pub>.quote_page`) → `data/raw/quote.json` (items + 14-day `history`, raw only; each day's entry has `seen` — the UTC time that day's quote was first read, kept on later reads; an entry written before these times were kept has none and never gets one — which `build_data` turns into `status.json` → `quote_days`) → `data/site/quote.json` (items) | The `#quote-of-the-day` teaser (`article.node--type-quote`): heading date (no year in the heading: the year is chosen inside `heading_window`, from `PAST_DAYS` = 365 days back to tomorrow, Central; a heading outside it is not used — the quote counts as today's, with a warning; a stored quote or history entry dated after tomorrow is dropped), quote text (outer quotation marks cleaned, never translated), attribution / source split at "From:" / "De", the publication's own e-mail sign-up link. One request per site (none when an earlier module of the run read that page), in every run (full, quick, morning). `peek()` is the Morning check's question "is today's quote out?": only a date read from the heading counts; nothing is written | Falls back to the view embed near the top of the page; a publication that fails keeps its previous quote (and last known sign-up link), `ok=false`; an older quote than the one known never replaces it | `--dry-run`, `--only gv\|lv`, `--html-dir DIR`, `--save-html DIR` |
| `writers_archive.py` | the owner's exports of the Grapevine and La Viña online archives, `content/archive/*.csv` (`writers_archive.folder` can move it) → `data/raw/writers_archive.json` (Texas rows only, a full replacement each run) | The newest file of each magazine by the date in its name (`parse_name`: `2026-10-04`, `20261004`, U.S. `10-04-2026`; `(1)` / `_v2` break a tie; undated loses), its magazine confirmed by the majority of its links; read as UTF-8 (the BOM dropped before either reading; a mostly-UTF-8 file with a few bytes that are not UTF-8 stays UTF-8 — they show as U+FFFD — with a warning naming the line of the first; else Windows-1252 + a warning); headers matched by prefix (`map_header`); every field cleaned (`clean_field`: entities before the `;` split, the export's `<lb` breaks, tags, mojibake, NFC, ligatures, soft hyphens); a row kept when "Texas Author?" says yes or `geo.classify_writer` (best of the printed place and City / State) reads Texas; issue from Month / Year only; writers split on `;` and paired by position; flags from Notes (online exclusive, column, signature / group byline) and the two audio columns; content duplicates (`-0` endings) kept once. No network, a few seconds; in every mode (`QUICK_MODULES`) | A file without a needed column (Link, Title, Month, Year, Written By, Location (as published), Texas Author?), with fewer rows than `writers_archive.min_rows_ratio` (0.8; 0 = off) × the rows of the file used before, or unreadable is **not used**: that magazine keeps its previous rows (a file is chosen only once it passes, newest first; a failed one settles its magazine on the rows it had — only a magazine with no rows and no file on record, a first run, goes on to its next older file), `ok: false` with the reason and what stays (", the older rows stay", the cut-off guard's "so the older data stays"; on a first run ", the older <file> is used instead" or ", and there are no older <magazine> rows to keep") (→ "CSV file to fix" in the run summary, the `writers_archive` hint of the report issue); the other magazine's new file is still taken in. A magazine with no file keeps its rows (a warning). Older / undated copies → "older archive file still in … (it is not used and may be deleted)", except the file on record while a newer one failed: "(it stays in use until <newer> is fixed)"; another magazine's export under this magazine's name while that magazine has its file → one warning, not used; unknown `.csv` names and archive-named files in another format (`.xlsx`, `.numbers` …: `candidates`) → warnings. Change detection by a sha256 of the text with LF line ends; `files.<pub>.imported_at` moves only when the name, the hash or `PARSER_VERSION` changed; each row keeps `first_seen` (by address from the last envelope; a new address: this run) → `status.json` `new_7d`; `stats.changed`, `notes` ("New archive file used: …"), `warnings` | `--dry-run` |
| `translate.py` | all raw titles/summaries/bodies → `data/translations/cache.json` | CTranslate2 + Argos 1.0 models (auto-downloaded to `GV_MODELS_DIR`), sentence splitting with per-sentence ¿…? / ¡…! pairing, protected spans (URLs, handles, times, codes, sizes like 8.5 x 11, "Firstname X." names, a Google Meet code that a "code" / "código" / "Google Meet" just before it names as one — "one-year-old" has the same shape), glossary (+ built-in Step/Tradition ordinals, "[Season N, Episode M]" → "[Temporada N, Episodio M]"), sentence case for Spanish titles / Title Case for English titles, an output guard (rejects repeated-word loops, changed numbers, entity leaks → keeps the original) and a vocabulary guard (never outputs "coger" — vulgar in Latin-American Spanish) | Cache hits never re-translate; `overrides.yml` always wins; glossary edits re-translate only affected texts; bump `ENGINE_VERSION` to re-translate all. An unreadable `cache.json` is moved aside as `cache.json.bad-<UTC time>` and reported (`Translator.problems` → `status.json` `translations.problems` and `problems.translations`); if it cannot be moved it is never overwritten (nothing is translated that run). A downloaded model whose SHA-256 is not `MODEL_SHA256` is not installed (`ModelMismatch`): that direction stays untranslated, with the reason | `"text" --to es`, `--download`, `--stats` |
| `build_data.py` | `data/raw/*` + content/ + config → `data/site/*.json` | Adds `i18n`, `machine`, `is_new`; builds events (the committee meetings of this month and the months after it through config/site.yml `events_until`'s month — at least the 12 after it, at most 60: `meeting.window_months`, worked out the same way as `committee.js` `meetingMonthsAhead`; on Nov 13, 2026 with `"2028-12-31"` 26 dates, Nov 18, 2026 … Dec 20, 2028 — every date the pages list, so each has its flyer — + `recurring_events:` from the config (every date of the same months, at least each one's `months_ahead`) + flyers + manual + external + the optional `sources.ics_feeds` calendars, each real event once — see [Events](#events-several-days-to-be-confirmed-places-outside-calendars)), `whatsnew.json` (newest 150), `status.json` (+ `feeds`: the health of each outside calendar; `scheduled`: the bulletin posts whose `publish` day is still to come — left out of every site file until that day, Central time — soonest first, at most 20; `quote_days`: when each of the last 7 mornings' quotes came in against `site.morning_goal`, for `/status/` — a day whose quote came in at a time not recorded is left out; `full_update`: when the last full update ran, for `/build.json` — kept from the last build with `--keep-full-update`, which run_all passes in quick and morning runs; `writers_archive`: the archive files in use and how the list was made; `reminders`: dated settings that run out soon; since round 49 `covers_watch`: each recent magazine issue against the committee's Drive covers archive and the site's own cover, from `cover_watch.py` — null when Drive's or the articles' raw file is missing or unreadable), `writers_archive.json` (the Texas writers archive: the archive files' rows + every captured Texas story of any age, `plan_writers_archive` / `build_writers_archive`; where each writer is from worked out again on every run; its titles and summaries translated last, tiers 5 and 6). A published scheduled post is news from the start of its day (`Ctx.effective_ts`: What's New, the feed, the "New" badge, the digest) | Only writer of `data/site/`; templates read nothing else. A raw file that exists but cannot be read (`Ctx.unreadable`) keeps what the last build made of it (`carry_unreadable`: the whole site file, or that source's items in `announcements.json` / `events.json` / `whatsnew.json`), its `status.json` row keeps the last values with `ok: false` and "data/raw/<source>.json cannot be read (<reason>) — restore it from git; the site keeps the last build's items" (`common.unreadable_message`), and the translation cache is not pruned meanwhile (`prune_blockers`: an unreadable or missing raw file, or glossary / overrides — never a settings note). Since October 2026 the same holds for a raw file that is **missing** although the last build's `status.json` (`Ctx.load_raw(previous)`; a fixture one is ignored) had items from that source (`Ctx.raw_missing`): "data/raw/<x>.json is missing — the site keeps the last build's items until an update of this source works (or restore the file from git)"; and for one that its next update, which failed, wrote again with `ok: false` and nothing in it (`Ctx.missing_failed`): "data/raw/<x>.json went missing and this source's update since did not work (<error>) — the site keeps the last build's items until one works (or restore the file from git)". The first update that works, even one that finds nothing, ends it; a source with nothing before starts empty, "not run yet". Files whose own time would be "now" keep the last build's `updated` when nothing else in them changed (`stamped`). A bad `meeting:` / `recurring_events:` / `ics_feeds:` / `price_changes:` entry (or a `skip_dates` value that is not one of the rule's days) is skipped and listed in `status.json` → `problems` (and as a **Settings problem** in the run summary). Its only network request: each `.ics` feed, at most once a day (`--offline`: none) | `--offline`, `--no-translate` |
| `run_all.py` | orchestrator | Runs every module in turn, isolating failures, then translation + `build_data` (`--keep-full-update` in quick and morning runs); the run table is titled "Full update", "Quick refresh" or "Morning refresh" | A crashing module is recorded as `ok=false` (see `run_module`) and the rest continue. A module whose own raw file cannot be read (`common.raw_unreadable`) is not run at all (since October 2026: it would only rebuild the source from scratch, and Instagram's clean-up would delete the pictures of every older post): its row is "failed" with `common.unreadable_message`, no failure mark is written over the file (`run_module` catches `UnreadableRaw` first; `save_raw` raises it too), and build_data keeps the last build's items until a person restores the file (`RAW_ALSO`: `announcements` also writes `manual_events.json`, so the bulletin still updates while an unreadable `manual_events.json` stays untouched and the row is failed). A full run with `--crawl-minutes 0` while `sources.crawler.minutes_per_run` is 0 (`crawl_paused`) refreshes `attempted` of `data/raw/pdfs.json` with this run's own `changes` (`{added: 0, removed: 0, held: …}`) and `hub_problems: []` (`_note_paused_crawl`; not for `ok: false`, a quick or morning run, or a 0-minute run by hand while the search is on) and names the crawl row "paused (sources.crawler.minutes_per_run: 0)", so the paused search is never "not checked", also after it is switched back on | `--crawl-minutes N`, `--quick`, `--also a,b` (with `--quick` only: also these modules, never the crawl), `--morning` |
| `meeting.py` | config `meeting:` (+ the rule engine for `recurring_events:`) | `upcoming_rule_dates(MonthlyRule, count, tz)`: the Nth weekday (1–5, or −1 = last) of every month, start–end on the local clock → UTC instants (right across DST changes and month/year ends), `skip_dates`, `starts` (a first date: `check_starts` notes one that is not a date or not a rule day). Used for the committee meeting (3rd Wednesday 7–8 PM Central by default) and every recurring event (the Grapevine Meeting, 1st Wednesday, is one of them). `window_meetings`: the committee meetings the pages list — every date from this month (the site's time zone) through `window_months` months after it, not a count of dates (one more before this month's meeting than after it); `window_months` (since round 30): through the month of config/site.yml `events_until` (`events_until()` reads it — an unquoted YAML date too; one that is not a date is ignored), never fewer than `MEETING_MONTHS_AHEAD` = 12, never more than `WINDOW_MONTHS_MAX` = 60 (on Nov 13, 2026 with `"2028-12-31"`: 25 months, 26 dates, Nov 18, 2026 … Dec 20, 2028; without the setting: 12 months, 13 dates before this month's meeting); `window_dates` is the same window for any rule (`build_data.recurring_events`); `window_notes`: a value that is not a date, or more than 60 months away, for `problems.recurring_events`. `build_data.committee_meetings` writes a record for each date (its flyer, its guest speaker), so no date the pages list goes without its flyer. The twin of `eleventy/filters/committee.js` `meetingMonthsAhead` (normalizeEvents' window, `/events.ics`; the month pages, 13, are inside it), kept in step by `tests/test_r24_meeting_window.py` and `tests/test_r30_horizon.py`. Also `meeting_speakers` (the committee meeting's guest speakers: a date that is a rule day and no skip date, a "First L." name — `SPEAKER_NAME` —, one a date; notes for `problems.meeting`), `speaker_until`, `SPEAKER_CONFIRM_DAYS` = 45 (build_data's reminder for a speaker not `confirmed` yet) | An end earlier than the start, at most 12 hours later (`overnight`, `OVERNIGHT_MAX_HOURS`), is the next morning (since October 2026; `22:00`–`01:00`); otherwise an end not after the start is one hour, capped at 23:59. Every copy of the rule follows the same overnight rule: `eleventy/central-time.js` `overnight()` / `ruleDate` (the build and, as `GVTime`, the browser's countdowns: `app.js` `GV.nextMeeting`, `committee.js`), `eleventy.config.js` `monthlyRule`, `committee.js` `meetingEnd` / `meetingTimeRange` ("10:00 PM – 1:00 AM"), `monthly.js` `meetingByRule`, `src/_data/meeting.js` and `send_digest.py` `meeting_by_rule` (its own copy of `overnight`). Since October 2026 the meeting dates of the chair's Area report (`eleventy/filters/report.js areaModel` → `#rp-area` `mt`) and of the committee meeting deck's paperwork (`eleventy/filters/presentations.js paperMeetings` → the deck JSON's `paperwork.meetings`, with `src/_data/meeting.js`'s upcoming ones) come from `committee.js` `meetingDates` too (`skip_dates` honoured): a change of `meeting:` reaches them with the next build, nothing else to do. `check_skip_dates()`, shared by the meeting and every recurring event: a skip date that is not a date, or not the rule's day of its month, is ignored and noted ("skip date “2026-12-17” is not the 3rd Wednesday of its month — ignored (that month's is 2026-12-16)") → `problems.meeting` / `problems.recurring_events` | — |
| `cover_watch.py` (round 49) | `data/raw/articles.json` + `data/raw/drive.json` (handed over by `build_data`) → `status.json` `covers_watch` | `watch(articles_env, drive_env, now, today)`: each Grapevine / La Viña issue the magazines have put online (the live stories' issue keys and the `issues` entries, La Viña keyed by its first month) from 12 months back to 4 ahead, against the live covers in the Drive covers archive (`drive.cover_of`), for a magazine with at least one there: found / missing, `ready` (letter online 24 h), the exact file name (`drive.cover_file_name`), the year folder and its link, the publisher's picture (`cover_src`), and `site_gap` (the newest issue with an `issues` entry but no site cover: its letter asked by an articles run more than 48 h after it appeared — the entry's `cover_checked` — without a portrait picture, or, once its month has begun, no letter 72 h after its first story) — [DATA_SCHEMA.md](DATA_SCHEMA.md) | No request, no file: pure. `build_data.covers_watch` gives null when either raw file is missing or unreadable (an empty Drive list would call every cover missing); odd data is skipped, never raised on; `drive_complete` false after a truncated Drive read or one with unreadable or unconfirmed folders, and the issue then trusts only what was found | — |

## Recurring events

`config/site.yml` → `recurring_events:` lists what the committee does every month (the GV/LV booth
at CityWide Dallas: 2nd Saturday, 17:30–19:30 Central; our online Grapevine Meeting, `grapevine-meeting`: 1st
Wednesday, 19:00–20:00 Central from `starts: "2027-01-06"`, in the committee meeting's Google Meet room, its `url`
the site's own `/meetings/#grapevine-meeting`) and what La Viña or Grapevine hold every month that
the committee shares (`host: lv` — La Viña's monthly workshop on Zoom, `lv-monthly-workshop`: 4th Thursday,
14:00–15:00 Central = 3 PM Eastern, online only, its flyer on our Drive). Chair-facing instructions are in
the [README](../README.md#add-a-recurring-event); the data fields in [DATA_SCHEMA.md](DATA_SCHEMA.md).

Why the 4th Thursday (researched October 1, 2026): the flyer and Instagram say "el último jueves de cada mes",
but La Viña's own calendar (aalavina.org, `events_external`) has listed every "Taller mensual" with the same Zoom
link (meeting 815 9593 1777) and no time; in the months with five Thursdays it was the 4th (Aug 22 2024, Jan 23
and Oct 23 2025, Jan 22 and Apr 23 2026 — May 29 2025 was the one exception; Sep 18 2025 and Mar 19 2026 were
3rd Thursdays, which neither rule fits), and in November and December the Thursday before Thanksgiving /
Christmas (Nov 21 and Dec 19 2024, Nov 20 and Dec 18 2025) — hence `skip_dates: ["2026-11-26", "2026-12-24",
"2027-11-25", "2027-12-23"]`. To follow the flyer's "last Thursday" instead, `week_of_month: -1` switches the rule
(its December skip dates are then Dec 31 2026 and Dec 30 2027). Thanksgiving is ALWAYS the 4th Thursday of
November, so each year's must be added ahead of time: `series_listing_notes` warns only once La Viña's calendar
lists the moved date (about 3 weeks ahead), while the `/monthly/` posters project the rule 13 months ahead
(`monthly.js`) and `/events/`, home, the feed and search list every date through `events_until`'s month (December
2028 since round 30; 2028's skip dates — Nov 23, Thanksgiving, and Dec 28, three days after Christmas, as Dec 26,
2024 was — are in; the December one is to be confirmed with La Viña). No end time
is published anywhere (its pages give the day, its Instagram posts the start): one hour.

| Where | What happens |
|---|---|
| `build_data.recurring_specs()` | Validates each entry. **Skipped** (reason in the log and in `status.json` → `problems.recurring_events`, shown as a *Settings problem* in the run summary): not a mapping, no title, a `week_of_month` other than 1–5 / −1 (also `"2nd"`, `"segundo"`, `"last"`, `"último"`), an unknown `weekday` (English or Spanish, plural and accents accepted), no readable `start` (`parse_hhmm`: `"17:00"`, `"5 PM"`, unquoted `17:00`), a duplicate `key`. **Noted, still shown**: an unreadable / not-later `end` (→ one hour), a `skip_dates` value that is not a date, or not one of the event's own days — e.g. the Sunday or the 1st Saturday for a 2nd-Saturday event — (ignored; the note names that month's real date), a `months_ahead` outside 1–24 (→ 6), a `url` that is neither http(s) nor a page of this site (`/…`: `_recurring_url(…, site_path=True)` keeps `"/meetings/#grapevine-meeting"`, the pages add the language and the calendars the site's address) or an `online_url` that is not http(s) (left out; the event links to `/events/`), a `starts` that is not a date (ignored) or not one of the rule's days (`meeting.check_starts`: the rule's next day is the first date, and the note names it), a `host` other than neta / lv / gv (also "La Viña", "Grapevine", "NETA 65": `common.event_host`; → `neta`), a `meeting_id` that is not one (letters, digits, spaces, dots, dashes; → left out) or that is not the Zoom meeting `online_url` opens (shown, the chair checks), a `contact` that is not a plain e-mail address (`common.EMAIL_ADDRESS`, the shape a content/events file's `contact:` is checked against too; a leading `mailto:` is dropped; → left out), a `flyer_match` Python cannot compile or that matches an empty name (`.*`) (→ no flyer). A missing `key` is made from the title; keys are slugified and cut to 32 characters so the card anchor keeps its date. An exception anywhere is caught in `build_events` (same as `meeting:`). The usable entries stay in `ctx.series` for `build_events`. |
| `build_data.series_flyers()` / `pick_flyer()` | (also the committee meeting's `meeting: flyer_match`, read by `committee_meetings` with `category="flyers"`, so the meeting's deck in `slides/` never matches: "Committee Meeting - flyer" for every date, "January 2027 Committee Meeting - guest speaker" — a month only, no event — for that month's; a dated name on a meeting's day is that date's flyer, not a second event) `flyer_match:` → the committee's Drive files (raw `drive.json`, never a bulletin post) whose title or file name matches the pattern (`re.IGNORECASE`, the name NFC-normalized and also tried without accents, so `vi[nñ]a` finds "Viña", "Vina" and a Mac's decomposed "Viña"), newest first (`date`, else `first_seen`). Found by pattern, never by the exact name: La Viña's flyer was renamed after upload and is still found. Each date takes a file dated that day (`extra.event_date`), else one of its month (`event_month`), else the newest undated one; none → no flyer, no problem. |
| `build_data.recurring_events()` | `meeting.upcoming_rule_dates()` → the next `months_ahead` dates — with config/site.yml `events_until` (since round 30) every date of `meeting.window_dates` over `meeting.window_months` (this month through that day's month, at least the 12 after it, at most 60) when that list is longer; an `events_until` that is not a date (ignored) or more than 60 months away is the first note in `problems.recurring_events` (`meeting.window_notes`) — **plus** the dates of the last 90 days. One event per date (none before the entry's `starts`, the past 90 days included): id `ev:recurring:<key>:<YYYY-MM-DD>`, source `committee`, category `recurring`, fixed i18n (the config's `title`/`title_es`, `summary`/`summary_es`; a missing language is machine-translated once and marked in `machine`) and a rule-written `recurrence_label` (the committee meeting's wording: "Every second Saturday of the month · 5:30 – 7:30 PM") plus `extra.rule`, from which the pages write the same line with the meeting's helpers, adding its time zone ("… Central time" / "…, hora del Centro"). Each date also carries `host`, `online_url` + `online` + `platform` (`events_external.platform_of`: "Zoom" …), `meeting_id`, `contact` and its flyer (`flyer_url`, `flyer_thumb`). `build_events` marks the past ones `past: true` without counting them in `PAST_EVENTS_KEEP`. Never `is_new`, never in `whatsnew.json` (`SCHEDULED_EVENT_CATEGORIES`). |
| `/events/` (`normalizeEvents` in `eleventy/filters/committee.js`) | Every upcoming date as its own card in the **NETA 65 events** group (`GROUP_OF.recurring = "neta"`) — or, with `host: lv` / `gv` (`eventHost`), in the **GV & LV calendars** group, in that magazine's colour (`event-tone.js`: the host comes right after the committee meeting) — with an "Every month" badge, the day rule, the place and the external "Event details" link; "add to calendar" per date. Online only (no `location`): "Online on Zoom" / "Online on Google Meet" (the platform from the link) with a **Join online** button and no map pin; `meeting_id` → a "Meeting ID" line (`ev.meetingId`; "Meeting code" for one with letters, a Google Meet code: `ev.meetingIdKey`, committee.js `meetingIdKey`) and a line in the calendars' description; `contact` → a mailto: line of its own (`ev.contact`, mail icon, `tap-link`; checked again to be a plain e-mail address — it never sits only in the 3-line summary) and "Contact: …" in the calendars' description; the **Join online** button says "(opens a new tab)" to screen readers; the flyer → its picture and "View flyer". Every date is a card (since round 30 there is no "Show every monthly date" switch; `cmCollapseRecurring` still marks a series' dates after its next one `later`, which the structured data and "Save the date" read); by whole years: the rest of the build's year is open and, from November on (`EVENTS_NEXT_YEAR_FROM` = 11), the next year too; the dates of a later year are folded behind "Show 2028 dates (n)" (`eventsFoldFrom`, `eventsFold`). Search engines (JSON-LD, `eventLd`) get La Viña / AA Grapevine as the organizer of a `host: lv` / `gv` event held at a place; an online-only date gets no JSON-LD. Past dates are left out of the *Past events* list (`whereNot("recurring", true)`). |
| Calendar feeds (`events-ics.11ty.js`) | One `VEVENT` per date — like the committee meetings — with a stable `UID` from the id (`ev-recurring-<key>-<date>@neta65-gvlv`, `-es` in the Spanish feed), UTC `DTSTART`/`DTEND`, `LOCATION` (the online link for an online-only event, while the date is still to come; once it is over, "Online on Zoom" / "Online on Google Meet"), `URL` (the entry's `url`; without one — the data's `/events/` — the date's card, `/events/#ev-recurring-<key>-<date>`, while the date is still to come, and `/events/` itself once it has passed: the page lists only a series' dates still to come. `normalizeEvents` `detailsUrl`: also the "Details:" line, the Google / Outlook links and the card's ".ics file"), `ATTACH` (the flyer), `CATEGORIES` (the group: "Grapevine / La Viña calendar" for `host: lv`), and the rule line with its time zone ("Every fourth Thursday of the month · 2:00 – 3:00 PM Central time" / "… 2:00–3:00 p. m., hora del Centro": a calendar shows `DTSTART` in its reader's own zone, so a bare "2:00 PM" beside it would read as theirs — `recurrenceText`, the words of `report.c_time`), the online link, the meeting ID and the flyer in `DESCRIPTION` — a date that is over keeps no link or ID (nor its summary's sentences that give one: `shapeEvent` `withoutJoinDetails`), only "Online on …". Chosen over one `RRULE` series because UTC instants need no `VTIMEZONE` (an `RRULE` on a UTC start would drift an hour at every DST change; with `TZID` it needs a `VTIMEZONE` that Outlook.com handles unevenly), a skipped month is simply absent (no `EXDATE` quirks), and each date can change on its own. The feed carries the 90 past days (subscribers keep them, as for the committee meetings) and `months_ahead` dates ahead; `REFRESH-INTERVAL` 12 h rolls new dates in. |
| Home, search, GV/LV report (`/monthly/#report`) | Only the **next** date of each series (`extra.series`): `homeEvents` (links to the series' own page, `/events/series/<key>/`, since round 37 — before, the card on `/events/`; the next date of every series **of ours always keeps a place** in the home row of 4 (except the series the Home hero already shows: `homeEvents`' 4th argument, the Grapevine Meeting, which has its own card under the committee meeting's since round 30, so none of its dates takes a place here) — the other places go to the soonest one-off events, at least one of them when there is any, then at most one more committee meeting; shown by date. A series a host holds — `host: lv` / `gv`, La Viña's workshop — keeps no place of its own: its next date competes by date with the one-off events, so it never pushes off one of our workshops that comes sooner), the search index (one `event` entry, found by "every month" / "cada mes" too; `src: "lv"` / `"gv"` for a host's event; its line is the repeat line, then the place — "Every fourth Thursday of the month · 2:00 – 3:00 PM Central time · Online on Zoom" — its next date being in the result's meta line, and in its keywords (`x`, searched, never shown), so "october" / "oct 22" / "22 octubre" find it as they find a one-off event), the report (`report.js` → `upcomingEvents`). Online only: home `homeEventInfo.online` ("Online on Zoom" / "Online on Google Meet" with the video icon), the search line ("Online on …"), the report `eventWhere` ("(Online)"). The exception, since October 2026: the chair's report to the Area (For: Area — `eleventy/filters/report.js` `areaModel` → `<script id="rp-area">`, joined for the chair's period by `src/assets/js/report.js` `areaSections`) takes **every** date of a series of ours (no `host`, or `host: neta`), the past ones too (`extra.past`, the last 90 days), each a row with its series key: *Recent activities* lists a series' dates of the period on one line ("GV/LV booth at CityWide Dallas — Aug 8 and Sep 12: about [N] visitors"), *Next activities* the series once ("every month"). A series a host holds (La Viña's workshop) is not ours there. Fields: [DATA_SCHEMA.md](DATA_SCHEMA.md), *The chair's report to the Area*. |
| Monthly toolkit, monthly digest, e-mail | The toolkit (`/monthly/YYYY-MM/`: its dates, poster and message — `monthModel` in `eleventy/filters/monthly.js`) lists every date of its month; on this month's page a date is marked "Over" once it ends (`overAt`, `src/assets/js/monthly.js`). A date row carries `host` (its colour) and `online`: without a city the row, the poster and the message say "Online" / "En línea". The monthly digest (`community.js` → `monthEventsHeld`) and the e-mail (`send_digest.month_events`) list last month's dates that took place — days only, no "every month", "Online" for an online-only one; a date without a page of its own links to its flyer (its card on `/events/` is gone) — and never count them as news (`total_count`), so a month with only the booth sends no e-mail. |
| Outside calendars listing a date (`same_event`, `merge_calendar_duplicates`, `series_listing_notes`) | La Viña's own calendar (`events_external`) lists every date of its workshop as an all-day "Taller Mensual" whose place is the Zoom link; an `.ics` feed may list it too. A listing on a date of the series is the same event (the **online room** route: the same Zoom meeting the same day — `online_room` / `event_rooms`) and is left out: ours wins (`extra.also_on_calendar` / `calendar_match`, or `also_in_feed` / `feed_match` = `online` for a feed). A listing in the same room on **another day** of a month whose rule date is still to come and not skipped stays on the page, and `series_listing_notes` adds a line to `problems.recurring_events` (→ a *Settings problem* in the run summary) naming the skip date to add — unless a calendar lists that month's rule date too (it did not move; the other listing is another session: no note). A skipped month is left to the host's calendar (no note), and its listing there is that month's date of the series: `series_moved_dates` keeps it as the calendar's event (its day, its link, "Time not listed") with the series' fixed title / summary i18n (`_fixed_i18n`, the series' `machine`), `host`, `online_url` / `platform` / `meeting_id` / `contact`, the date's flyer and `extra.series_of` = the series key — committee.js `seriesOf`: a card of its own among the series' dates (never `later`), its words count as the committee's own (`ownLangs`: no language pill). A listing over several days in that room (a convention) is left alone. **A room we share** (since November 2026 the committee meeting and the Grapevine Meeting meet in one Google Meet room, on the 3rd and the 1st Wednesday): a listing in that room is one of a series' only when its title names the series (`_names_series`: nearly the same words, "(online)" aside) on a day that is none of the other meeting's (`_lists_series`, the rooms of `_our_rooms`) — neta65.org's listing of the committee meeting, or a workshop in the room, is never a moved Grapevine Meeting; and no month before the series' `starts` gets a note. A dated Drive flyer matching `flyer_match` on a date of the series is that date's flyer (`series_dated_flyers` drops the one-off event); on another day it stays a one-off event (its id, day, time, `url` and flyer) and becomes that day's card of the series like a skipped month's listing: the series' fixed title / summary i18n (`_take_series_words`), `extra.series_of`, and its `host`, Zoom link, platform, meeting ID and contact. |

## Events: several days, "to be confirmed", places, outside calendars

Chair-facing instructions: [content/events/README.md](../content/events/README.md) and the
[README](../README.md#6-bulletin-posts-and-events-without-drive-optional); the data fields:
[DATA_SCHEMA.md](DATA_SCHEMA.md) (§3, events).

| Topic | How it works |
|---|---|
| Several days (the Area assemblies, Fri–Sun) | A content/events file with `start: 2027-03-19` and `end: 2027-03-21` (dates only) is an all-day event whose `end` is the **last** day. `build_data.event_end_ts` puts its end at 23:59 Central on that day (like every event it keeps `past: false` one more day: the `build_events` cutoff is now − 24 h); on the pages `normalizeEvents` (`eleventy/filters/committee.js`) sets `multiDay`, a range tile ("MAR · 19–21 · Fri–Sun"), `rangeLabel` ("Fri, Mar 19 – Sun, Mar 21, 2027" / "Vie, 19 de mar – dom, 21 de mar de 2027") and `timeLabel` "3 days"; the card's `data-cm-expire` is midnight after the last day. `/events.ics`, `/es/events.ics`, the per-event ".ics file" button (`CM.downloadIcs`) and the Google / Outlook links use DATE values with the **exclusive** end (`DTEND;VALUE=DATE:20270322`). Home (`homeEventInfo`, `homeEvents` via `chicagoDayEndMs`), the district report (`eventWhen`: "Fri, Mar 19 – Sun, Mar 21") and the monthly toolkit (`dateRow`, over at midnight after its last day) show the range; the monthly digest and its e-mail (`cmEventDays`, `event_row`) list it with its days only, in the digest of the month it **starts** in, once it has started. Since October 2026 a Drive flyer named with a range of days ("Assembly March 14 - 16, 2027.pdf", "2027-03-19 - 2027-03-21 Spring Assembly.pdf", "Asamblea del 14 al 16 de mayo de 2027.pdf") is one event over those days too: `drive.name_date_range` (`common.date_range_from_text`) → raw `extra.event_end_date` (the last day) → `build_data.flyer_events` makes it all day to the last day, or from the start time to the end time on the last day (with a start time and no end time, the end is the last day as a date, which `eventSpan` / `event_end_ts` treat as the end of that day); its title is the name without the dates. A timed event that only runs past midnight is not "several days" (it must last more than 18 hours: `central-time.js` `spansDays`, the one rule of `/events/`, the event pages, Home, What's New and — since round 39 — the monthly toolkit's page, poster and message, which showed an 8 PM – 1 AM dance as "Dec 11–12" before). From 12 to 18 hours it stays a one-day card, but its time line names the day and date at both ends (`central-time.js` `timeRange`, through `committee.js` `clockRange`: `/events/` `timeLabel` and the home card's `when`): "Fri, Oct 16, 7:00 PM – Sat, Oct 17, 12:00 PM CDT" / "Vie, 16 de oct, 7:00 p. m. – sáb, 17 de oct, 12:00 p. m. CDT"; up to 12 hours (`OVERNIGHT_MAX_HOURS`) it is a night, "8:00 PM – 1:00 AM CDT". `timeRange` says the zone once only when both ends have the same zone, so on the night the clocks change both ends carry theirs ("1:00 AM CST – 3:00 AM CDT"). |
| Outside calendars' event pages (`events_external.parse_event`) | A Grapevine or La Viña event page with structured data (JSON-LD) gives its dates. Without it, since October 2026 the written date is read whole, a range too ("October 2 - 4, 2026", "Oct. 30 – Nov. 1, 2026", "del 2 al 4 de octubre de 2026"; with a time or a weekday between the days, the last piece after a dash that holds a whole day is the end: "Thu, 10/01/2026 - 12:00 - Sun, 10/04/2026 - 12:00"), day first on aalavina.org. A numbers-only date that could be read two ways is read the way that gives the first day in the page's own address (`/get-involved/events/YYYY-MM-DD/…`, `EVENT_URL_RE`); when neither does (an event moved, its address kept), the site's own order stands (La Viña: day first) and a note goes to `stats.warnings` (at most 10, into the run summary's *Notes* and `/status/`): "<site> event <slug>: “10/05/2026” could be read two ways and neither gives the date in the page's address (2026-10-02) — read as 2026-05-10. Check the event's date". Since round 39 (`_run`): a page the calendar still lists that answers 404 / 410 is only missing at first (`missing_since`; its event stays, it is asked again after `MISSING_RECHECK_HOURS` = 20) and `gone` only after a second 404 / 410 at least `GONE_AFTER_DAYS` = 7 later; a gone page still listed is asked again every `GONE_RECHECK_DAYS` = 3; a known page whose event is still to come and started at most `LONG_EVENT_DAYS` ago — by its address's date or by its own start — stays in the discovery, the candidates and the cache (an event moved to a later day keeps its old address); a page without a charset is read as UTF-8 (`common.response_text`); and a summary keeps its days and spans of years ("2026-11-20", "Panel 77 (2027-2028)") while every phone number is still removed (`_without_phones`). |
| Details to be confirmed | content/events `tentative: true` (also `yes`, `sí`) → `extra.tentative: true` (announcements.py); an outside calendar's `STATUS:TENTATIVE` does the same. Shown as the badge "Details to be confirmed" / "Detalles por confirmar" (`ui.tentativeBadge`, class `badge-tbc`: dashed outline; the explanation is its tooltip and screen-reader text) on `/events/` cards, the home row, the "next event" card of `/announcements/` and search results (index flag `tb`); as " · Details to be confirmed" on the monthly toolkit's date rows, poster and message, and in the district report. The monthly digest lists only events that took place, so it never shows it. Calendar files: `STATUS:TENTATIVE` (every other event `STATUS:CONFIRMED`), and the first line of the description says it (Google / Outlook links cannot carry a status). Deleting the line makes the event confirmed on the next run. |
| The place in both languages | A place is **never** machine-translated. content/events `location_es` (in an English file) / `location_en` (in a Spanish one) → `extra.own_i18n.location` → build_data writes `i18n.location` (`location_pair`). A place that is not known yet ("Venue to be announced", "TBA", "Lugar por anunciarse", "Por confirmar" — `location_is_tba`) gets `extra.location_tba: true` and, when the other language was not written, the site's own words ("Lugar por anunciarse" / "Venue to be announced"). Such a place is shown as plain italic text with an hourglass (no map pin), is left out of `LOCATION` in the calendar files and of the Google / Outlook links (it goes into the description instead) and of the past-events list. Every page reads `i18n.location[lang]`, falling back to `extra.location`. |
| Outside calendars (`sources.ics_feeds`) | `build_data.ics_events()`: per feed ONE request (see [Crawl politeness](#crawl-politeness)); the answer is `ok` (a calendar file that parses), `blocked` (HTTP 401 / 403 / 429, Cloudflare's "Just a moment…" check: `cf-mitigated: challenge`, `challenges.cloudflare.com` — or, since round 39, any bot check the meeting lists know, `common.challenge_answer`: HTTP 202 (SiteGround's `sgcaptcha` page, Amazon's WAF), Amazon's `x-amzn-waf-action` header (its CAPTCHA answers 405) and the walls' own marks; before, those were an `error` "HTTP 202") or `error`. Since October 2026 `fetch_feed`'s message for a blocked feed is plain, without "robot" or "Cloudflare": "<host> answered with a bot check (HTTP 403) — nothing is wrong on our side", "<host> asked for fewer requests (HTTP 429) — …" or "<host> refused the request (HTTP 401/403), as its bot protection does — …", and `ics_events` adds "; the last good copy is kept" or "; there is no good copy of it yet". The last good copy of each feed is kept in `data/state/ics_feeds.json` (with `attempted`, `state`, `http_status`, `error`, and `fetched` = the last success) and used while the feed fails. `_parse_ics` reads The Events Calendar's export (VTIMEZONE + `DTSTART;TZID=America/Chicago`, `UID` `<post id>-<start>-<end>@neta65.org`, `URL` = the event page, `LOCATION` without ", United States", `ATTACH;FMTTYPE=image/…` = the flyer, `CATEGORIES` → tags; CANCELLED left out, RRULE expanded (EXDATE and RECURRENCE-ID overrides applied, UNTIL in any form), an all-day `DTEND` is exclusive → last day). `category:` `neta65` (or `ics`) puts the events with the NETA 65 events; `gv-calendar` / `lv-calendar` with the GV/LV calendars. Health → `status.json` `feeds` → the "Other calendars we read" card on `/status/` and the informational block of the run summary. Feeds are not content sources: a blocked feed never counts as failed, never becomes a warning and never opens the "stopped updating" issue. Since November 2026 a feed can be marked **`paused:`** in config (the reason, or `true` = "the site blocks automated readers"; `build_data.paused_reason`) — `neta-65-workshops` is, as neta65.org's Cloudflare check has never let the robot through: while it does not answer with a calendar its state is `paused` (with `paused`, the reason), it is asked once a week (`ICS_RETRY_HOURS_WHEN_PAUSED`) instead of once a day, its log line is info rather than a warning, the run summary says "paused on purpose (…; asked once a week)" with no `::notice`, and `/status/` shows it with the blocked state's words (`community.js` maps it; a "Paused" badge of its own needs a `status.njk` branch). Once it answers with a calendar it is `ok` again and the run summary's `::notice title=Calendar feed works again` says to delete the `paused:` line. |
| One event, several sources | `merge_feed_duplicates()` in `build_events`, against everything already on the calendar: content/events files, dated Drive flyers, the committee meeting and every `recurring_events:` date (so a feed that also lists the CityWide Dallas booth or the meeting never doubles them); the Grapevine / La Viña calendars (`events_external`) go through `merge_calendar_duplicates()` — the same test, ours wins, nothing copied from the listing (those pages give little more than the day). Two events are the same only when they **start the same local day** and either (1) link the same event page — `event_url_key()` ignores the scheme, `www.`, the trailing slash, `?query` and `#fragment` (`neta65.org/event/<slug>`) — or (1b) meet in the same **online room** (`online_room`: the Zoom meeting ID whatever the server, path form or passcode; a Google Meet code; else host + path — and a `meeting_id`; our two meetings in one Google Meet room never merge, being on different days), unless both give a time more than 2 hours apart or one runs over several days; a listing that gives only the day counts in this route only against a date of a monthly series or the host's own event (`_room_owner`: category `recurring`, or `extra.host` `lv` / `gv` — La Viña's "Taller Mensual" against its workshop), so our workshop at a one-day virtual assembly, in the assembly's own Zoom room, is still its own event (the title route decides, as for an assembly in a building), or (2) have the same shape (`_same_shape`: both all-day, or both timed and starting at most `TITLE_MATCH_MAX_GAP_H` = 2 hours apart; never one over several days against one on a single day), are not in two different cities, and have titles that name the same event (`similar_titles`: the telling words — the kind of event included: "workshop", "booth", "assembly" — shared / all ≥ 0.75, the shared city and the year ignored, `lv` / `gv` expanded, "grapevine", "la viña", "neta 65" ignored; word for word when a city is not known, e.g. a place "to be announced"). "LV Writing Workshop" ~ "La Viña Writing Workshop (in Spanish) — Fort Worth"; not ~ "LV Recording Workshop"; "Grapevine Workshop at the Spring Assembly" (7 PM on the assembly's Friday) is **not** the assembly. The same event page on another date is another date (a series, a page used again for a new workshop, or a date that changed): the feed event is kept. The hand-written event wins and keeps its own Spanish; the feed only fills what it leaves out — `flyer_url` / `flyer_thumb`, `online_url` and the event-page `url` only on a sure match (same page, same online room, or the same start); a missing place, or one "to be announced" (on a sure match: the feed's venue replaces it); a missing end of the same kind — recorded in `extra.also_in_feed` + `extra.feed_match` (`url` / `online` / `title`). Nothing is copied onto the meeting or a recurring date. What the feed says that a file does not (its event page on another date while the file is still upcoming, another start time, a venue the file calls "to be announced") → `feeds[].notes` → a *Check:* line and a `::notice` in the run summary, so the chair updates the file. The same event in two feeds is kept once. `feeds[].duplicates` counts them. Proven by `tests/test_events_feeds.py` with the six real workshop pages and the negative cases (a workshop / booth on an assembly's first day, with a known and with a TBA venue; a workshop in a one-day virtual assembly's Zoom room; the same page on another date; the booth and the meeting in a feed); the La Viña workshop and its listings by `tests/test_recurring_events.py`. |
| neta65.org is blocked | Since Sept 2026 every automated request to neta65.org (the iCal export, `webcal://…&ical=1`, `/wp-json/tribe/events/v1/events`) gets HTTP 403 "Just a moment…" from Cloudflare. The site does not try to get around it. The fix is on the Area's side: a Cloudflare WAF custom rule with the action **Skip** for requests whose query string contains `ical=1` (or whose User-Agent is the robot's); the next daily run then reads the feed by itself. Until then a NETA 65 workshop or assembly shows on the Events page only after the committee adds it to `content/events` by hand (the /status/ card says so and links content/events/README.md). |

## Calendar files

Every `.ics` the site writes or a page downloads (the Tracker's aside, which has its own writer), RFC 5545 as
`eleventy/filters/committee.js` `buildIcs` (or `weeklyIcs`, `app.js` `GV.icsText`) writes it: CRLF, lines folded at
75 octets, TEXT escaped, a stable `UID`, a `SEQUENCE` that is higher in every newer file (`central-time.js`
`icsSequence`: minutes since 2026). Nothing to run and no setting: the files are rebuilt with every build. None is a
page: out of the collections, so out of the sitemap, the feeds and the search index; the offline worker never keeps
one (`sw-core.js`: `.ics` requests go to the network, and a navigation to one is not HTML, so it is not kept) except a
month file saved with its month page.

| File | Written by | What it holds | Reminder (`VALARM`) |
|---|---|---|---|
| `/events.ics`, `/es/events.ics` (subscribed) | `src/pages/events-ics.11ty.js` | everything on `/events/`, the last 90 days' past events too — those with their place (or "Online on Zoom") but no longer how to join: no link, meeting ID or code, nor a sentence of their summary with one (`committee.js` `shapeEvent`, since November 2026); since round 36 (November 2026) also the two weekly open meetings, one `RRULE` entry each in its own zone (`VTIMEZONE` first) with the `UID` of its own file and a first date that never moves (`committee.js` `weeklyFeed`: `extra.starts`, else the first meeting day on or after `first_seen`) | **none**, on purpose: a subscriber would get over a hundred alarms |
| `/deadlines.ics`, `/es/deadlines.ics` (subscribed; since October 2026) | `src/pages/deadlines-ics.11ty.js` → `eleventy/filters/monthly.js` `deadlinesIcs` (`openDeadlines`) | every open story deadline of both magazines, one all-day entry each (`DTSTART;VALUE=DATE`), UID `deadline-<theme id>[-es]@neta65-gvlv` — the same as in the month files and the "Add to my calendar" download, so adding it twice keeps one copy; a dropped theme leaves; `REFRESH-INTERVAL` 12 h. The data: [DATA_SCHEMA.md](DATA_SCHEMA.md) → `editorial.json` | 9 AM the day before (`TRIGGER:-PT15H`, read in the subscriber's zone) |
| `/monthly/YYYY-MM/neta65-grapevine-YYYY-MM-en.ics`, `/es/monthly/YYYY-MM/…-es.ics` | `src/pages/monthly-ics.11ty.js` → `monthIcs` | the month's dates (as `/events.ics` writes them) and its story deadlines | 1 hour before (`-PT1H`); all-day entries 9 AM the day before |
| `/meetings/weekly-open-gv.ics`, `-lv.ics` (+ `/es/`) | `src/pages/meetings-weekly-ics.11ty.js` → `weeklyIcs` | the weekly open meeting, one `RRULE` event in its own zone (the same `UID`, words and Zoom details as its entry in `/events.ics`, since round 36; here it starts at the next meeting) | 1 hour before each meeting |
| "Add to calendar → Apple / Outlook (.ics file)" downloads (Events, Meetings, Home's next meeting, `/contribute/`'s menu under each deadline) | `app.js` `GV.ics` → `GV.icsText` (in the browser) | one event, with the UID its calendar file gives it | the same rule (`GVTime.icsAlarm`); none if `/assets/js/central-time.js` did not load |
| The Tracker's "End dates for my calendar (.ics)" | `expenses-core.js` | the subscriptions' renewal dates the member tracks | its own, with the lead the member chooses (unchanged) |

* **The one reminder** (since October 2026): `eleventy/central-time.js` `icsAlarm(title, allDay)` — `ACTION:DISPLAY`,
  `TRIGGER:-PT1H` for a timed event, `-PT15H` (9 AM the day before) for an all-day one — written by `buildIcs` when
  asked (`{ alarms: true }`: the month files, the deadlines calendar), by `weeklyIcs`, and in the browser by
  `GV.icsText` through the same code (`window.GVTime`). Its text is the event's **title only** (`alarmText`): never
  the description, where the online link, the meeting ID or code, a passcode and a committee meeting's guest
  speaker are; a title that carries a link, or a passcode or
  meeting-ID **value** with its keyword ("Contraseña de Zoom: 238047", "ID de Zoom: 871 2036 8287"), loses them —
  a passcode is 4 characters or more with a digit and not a year, an ID 8 digits or more —, while the same words
  without such a value stay ("Conceptos clave del servicio", "La clave de 1935"); "NETA 65" if nothing is left.
  Since round 39 also an English "code" / "Meet code" / "Zoom code" with its value ("Meet code rva-tmst-vdb",
  "código de Meet rva-tmst-vdb"), a meeting ID right after "Zoom" (the word stays: "Junta (Zoom: 87120368287)" →
  "Junta (Zoom)") and a Google Meet code on its own in a title that says "Meet" (lower-case 3-4-3 letters,
  "Junta por Meet rva-tmst-vdb" → "Junta por Meet"); "Code of Conduct", "Dress code: casual", a hyphenated word with
  a capital ("Fun-Fest-Day") and, in a title without "Meet", "one-year-old" or "one-time-use" stay (a bare code
  there stays too: the price of keeping those words), and no empty "()" is left
  (`tests/test_r12_u3_calendar.py` `Alarm`).
  The pages say Google Calendar ignores reminders inside files (`committee.cal.reminder_timed` / `reminder_day`;
  the deadlines card's Google and Apple notes, `read.dlcal.*`). The browser's copy of `central-time.js` is about
  8.6 KB since round 39 (the reminder's rules grew). What only the build uses stays out of it: a part of the module
  between a `// (build only: …)` line and a `// (build only: end)` line (`toDate`, `spansDays`: no page script reads
  the data's dates or decides an event's days) is not copied, and not in `window.GVTime`; the build stops when such
  a part is not closed or the browser's code uses what it defines (`src/pages/central-time.11ty.js`).
  `tests/test_central_time.py` `BrowserCopy` caps the copy below 9,000 characters, so more code there needs that cap
  raised.
* **An empty calendar** (no deadline open, a month with nothing in it, a build without data) still has one
  component, the site's zone as a `VTIMEZONE` (`buildIcs`), so it stays valid. A `READ_EMPTY=1` build writes an
  empty deadlines calendar, as its `/contribute/` shows no themes.
* Where people find the deadlines calendar: the card "Get the deadlines in your calendar" under the deadline cards
  on `/contribute/` (`#deadlines-calendar`, `{% cmSubscribe lang, site, "deadlines" %}`: Google, Apple, Outlook and
  the address with a copy button; shown while a deadline is open), a line on Home ("Write for the magazines") and on
  What's New ("Stay in the loop", `webcal://`). `tests/test_r12_u3_calendar.py`; in a browser
  `DeadlineCalendarMenu`.

## When Grapevine announces new prices

Every price on the site comes from the official stores (`scripts/sync/shop.py`: the subscription prices in every
full daily run, the Book of the Month too — and in the morning refresh on the 1st and the 15th). So the site follows
a price change at its next read — but nothing would announce it, and from the day it starts until a read after the
store's own update (and longer in pages the app saved for offline use) the old 1-year prices would still show. One
block in `config/site.yml` → `price_changes:` covers both (the README's [When Grapevine announces new
prices](../README.md#when-grapevine-announces-new-prices) is the chair's version; the data fields are in
[DATA_SCHEMA.md](DATA_SCHEMA.md) → shop.json; the first one, January 1, 2027, is the model).

**Checklist** (the day the letter arrives):

1. The letter in the Panel's Drive `notes` folder, its name **starting with the letter's own date** —
   `2026-10-01 Grapevine & La Viña Pricing Update - Effective January 1, 2027.pdf` — so the Documents page dates it by
   the letter, not by the effective date in its name (`drive.build_item`: the first date in the name wins). Its Spanish
   title on the Documents page: `data/translations/overrides.yml` (a "Committee files" block). A title with "La Viña" in an
   English name is English (`drive.py` detects the language with the magazine names left out: translate.py
   `detect_language`).
2. A block in `config/site.yml` → `price_changes:` — `effective`, `announced`, `notice_until`, `source` /
   `source_es`, `doc_match` (a pattern that finds the letter among the Drive files — make it match the old and the
   new file name), `yearly` (the new 1-YEAR prices by magazine and format, exactly as announced), `books_more`.
   Only what the announcement names: never add the 2- or 3-year, monthly or Complete plans by guesswork.
3. The bulletin posts, written by hand with their own Spanish (`content/bulletin/`, `title_es` and a several-line
   `summary_es: |`): the heads-up (dated the day it was announced, `pinned`, `expires` the day before it takes
   effect) and "now in effect" (`publish` and `date` on the day, `expires` with `notice_until`). Home's *Pinned
   on the Bulletin* card shows pinned posts only, and the heads-up's pin ends the day before, so Home has no
   Bulletin card on the day unless "now in effect" is `pinned` too — the owner's choice for January 1, 2027
   (2026-11-27): `2027-01-01-new-prices-in-effect.md` is pinned, and is Home's card from January 1 through 31,
   2027. Informative, never
   a sales push: what changes, AA Grapevine's own reason, what it means for groups (the treasurer's budget, a
   heads-up at the business meeting), the links to `/shop/#subscriptions` and to the letter — and no claim the
   letter does not make (renewals bought before the day, other plans, "literature" when only Grapevine and La
   Viña books change). The new 1-year prices apply in Canada and International too — the owner confirmed it on
   November 28, 2026 — so saying so is no guess. Open each language with one sentence that holds every new price: the
   places that show a post's start show it as plain text, where a list runs together into one line, and they show
   little — the feed its first 400 characters, What's New two lines (of at most 220 characters), Home's card two
   lines on a phone and one from 768 px wide (of at most 160: `src/pages/index.njk`, since round 38) — so the
   sooner the prices come in that sentence, the more of them Home and What's New show.
   `2027-01-01-new-prices-in-effect.md` has its sentence (261 characters in English, 242 in Spanish) whole in the
   feed; at 1280 px What's New shows its first two prices in English and three in Spanish, and Home's card the
   first two (Grapevine's in English, La Viña's in Spanish); on a phone both show only its opening words
   ("…announced are in effect: a yearly"); the rest is in the post. A heads-up that shares a pinned post with other
   notices gets a section of its own that opens with that sentence, after a short opening that names every section
   — and stays apart from any store offer, as facts side by side, never "before prices go up" (since November 11,
   2026 the heads-up of January 1, 2027 is the price section of
   `2026-11-11-holiday-gift-offers-free-shipping-and-new-prices.md`, with the holiday gift offers and free shipping).
   The heads-up is in the monthly e-mail of the month it was posted; the e-mails of the next months, through the day's month, carry one
   pointer row ("Grapevine and La Viña prices change on …" / "New … prices as of …") — so do the monthly toolkit's
   messages and the GV/LV report.
4. After the save: the Actions run summary has no *Settings problem (price_changes)*; `/shop/` shows the notice
   above the subscription prices and a line on each Book of the Month card. Preview the day itself before it comes
   (below).

**How it works**

| Where | What happens |
|---|---|
| `scripts/sync/price_changes.py` `specs` | Checks the block. **Skipped** (reason in the log and in `status.json` → `problems.price_changes`, a *Settings problem* in the run summary): not a mapping, no `effective` date, a `key` used twice, nothing to change (no valid `yearly` price and no `books_more`). **Noted, still applied**: an `announced` that is not a date or later than `effective` (→ no advance notice), a `notice_until` that is not a date or before `effective` (→ 30 days), a `yearly` publication other than gv / lv, a format other than print / digital / complete, a price that is not a price (0, a word, over $1,000), a `books_more` that is not an amount, a `doc_match` that is not a valid pattern (→ no link). Dates may be quoted or not. Never raises. |
| `scripts/sync/shop.py` `price_memory` | After each store read: the affected 1-year prices as read (`remember`) — and, for a change with `books_more`, each Book of the Month's regular price under `botm:<pub>:<sku>` (the offer and its book) — into the raw envelope's `price_memory`, keyed by the effective day. Every run until the day before updates the prices it read; a plan or book it did not read (one card missing from a listing that day, a listing that did not answer) keeps its last price, and changes that start on the same day share one memory. Frozen from the day on (the clock is read after the store reads). The Book of the Month items get `extra.read` (the day). |
| `build_data.build_shop` | Marks each affected plan `change {key, new, stale}` (`plan_change` → `price_changes.resolve`): stale = the store price predates the change — any build before the day; after it, while the stores have not been read since (`attempted` before the day) or the price read equals the remembered one. Marks each Book of the Month — and each listed book and book set (not a journal or agenda) — `price_stale` (`price_changes.book_stale`): read on or after the day of a book price change in effect, the same book still at the regular price remembered from before it, until the change's notice ends (`notice_until`; then the store's price is the price). Writes `price_changes[]` with the days, the switch moments `at` (00:00 Central: announced, effective, the day after notice_until) and the notice's rows. |
| `eleventy/filters/shop.js` | `shopPriceChanges` (the notices), `shopSubs` (each plan type: its terms now and — while a change is still ahead — `swap`, its terms from that day: the announced price where the store data is stale, no "save" sums against an announced price, the 1-year volume prices left out with a note that sends readers to the store — it claims nothing about them), `shopBotm` (the books line before the day; from it a Book of the Month price read before the day — or after it but still the old one, `price_stale` — is not shown: `botmPriceState`; a new book, or any other price, shows the store's), `shopWindow` (the window a part shows in), `shopPriceChangeIn` (the change to mention for a month or a day: the toolkit's message, the report, the digest). Clock: `monthly.js nowDate` (`MONTHLY_NOW`). |
| The pages | `/shop/` (`priceNotice` above the prices — its table turns into one small block per plan on a phone with larger text, so the new price is never cut off; `termList` / `volumeBox` in both states; the Book of the Month cards; the prices note), the monthly toolkit (`monthModel.price` → the month's message — the months from the announcement to the day, and the day's month; "Keep up all month" on the current month, with a link that says what it opens), the GV/LV report (`report.js shopSection`: AA Grapevine's list of new prices to pass on — "New prices from …" before the day, "New prices as of …" after it; the section's `after` text from the day — `src/assets/js/report.js swapTexts`), the monthly digest and its e-mail (one pointer row after the toolkit's: `community.js digestPrice` = `send_digest.py price_change`, compared by `tests/test_price_changes.py` → Digest), GVR / RLV 101 (the Book of the Month example). Since October 2026 also `/shop/#group-cost`, **"What it would cost"** (the group-subscription calculator and its printed information sheet: `eleventy/filters/shop.js shopCost` → `<script id="shop-cost-data">`, the U.S. listing only; the sums `GV.shopQuote` in `src/assets/js/shop.js`): while the notice is up, "From {date}, the regular price is {price} a copy: {total} for {copies}." (one copy: "From {date}: {price}"; several copies of a plan with volume prices add "The store will list the new volume prices.") or "AA Grapevine announced new prices from {date}, but none for this plan."; from 00:00 Central on the day, by the visitor's clock, the announced price ("New price as of {date}") until the stores' pages show it. It follows the block like the rest of the page: a future change needs no step of its own. |
| Between builds | A part written with `ui.when` (macros/ui.njk) carries `data-gv-when` + `data-gv-from` / `data-gv-expire`: `app.js GV.expire` shows or hides it at the moment, by the visitor's clock (instants, so a browser in any time zone switches at midnight Central), every minute and when the page is shown again; `base.njk`'s first head script does the same while the page is parsed (a MutationObserver until DOMContentLoaded), so the old state never paints first. A part's two states are written one right after the other and swap together (the new one waits while the old one holds keyboard focus). A page left open over the moment swaps while it is open: a one-time reflow where the two states differ in height (the "Save …" lines go, for one). Without JavaScript the build's state shows (the site is rebuilt every morning). |

**Preview a day before it comes** (scratch only — `data/**` is the bot's: restore it with `git checkout -- data/raw
data/site data/state data/translations/cache.json` afterwards, keeping any `overrides.yml` edit). Build the site data
as on that day — `build_data` reads the clock through `datetime`:

```python
from datetime import datetime, timezone
from unittest import mock
from scripts.sync import build_data as B, meeting as M
fake = datetime(2027, 1, 1, 14, tzinfo=timezone.utc)          # 8 AM Central on the day
class Clock(datetime):
    @classmethod
    def now(cls, tz=None): return fake.astimezone(tz) if tz else fake.replace(tzinfo=None)
with mock.patch.object(B, "datetime", Clock), mock.patch.object(M, "datetime", Clock):
    B.main(["--no-translate"])
```

then the pages as built that day (the shop's windows, the toolkit, the report and the digest read `MONTHLY_NOW`):
`MONTHLY_NOW=2027-01-01T14:00:00Z PATH_PREFIX=/aagrapevine/ npx @11ty/eleventy`. The browser's own clock decides
the switch: a page built on Dec 31 shows the new prices from 00:00 Central on Jan 1 (Playwright:
`page.clock.install(time="2027-01-01T00:30:00-06:00")`). Tests: `tests/test_price_changes.py`.

**After the day:** the stores update their pages; the next read shows their prices (equal to the announced ones,
or the store's if it differs — the store wins). The block can then be deleted (left in place it does nothing more
once its notice has ended and the stores' prices are new). Deleting it before the stores update would show their
old prices again until they do. The tests check the live settings only for mistakes (and skip that check when there
is no block), so adding the next block or deleting this one keeps the Code check green.

## Crawl politeness

| Host | Rule we follow | Numbers |
|---|---|---|
| www.aagrapevine.org + www.aalavina.org | robots.txt obeyed (a robots.txt that answers 5xx or 429, or nothing after two tries, closes its host for 10 minutes — `ROBOTS_RETRY_S`, RFC 9309 — and is asked again after; a 4xx allows everything; this holds for every `PoliteSession`, also the meeting lists' and Instagram's web pages); `Crawl-delay: 5` applied **across both hosts and all modules together** (one `shared_session()`); **each page at most once per run**: the session keeps every page it read for the rest of the run (`PoliteSession.get_text` / `remembered`), so what one module read — the home pages (quote, podcast discovery), `/BOTM` and `/libro-del-mes` (shop), `/grapevine-weekly-open`, the sitemap (external events) — is reused by the others and by the crawl; honest User-Agent with a contact URL; conditional GETs; skip login/cart/search/paywalled paths | 5 s between requests → 720 requests/hour max. Default 40 min/day ≈ 450 pages/day. **First coverage is complete** (Sept 2026): 3,445 pages known, 3,441 crawled, queue empty (the other 4 links return errors and are retried now and then), 130 PDFs. From now on the daily run only re-checks pages and picks up new ones — a 300-minute catch-up run is only needed after `crawl-state.json` is deleted. Pages are re-checked every `recheck_days` (21) unless the sitemap says they changed; hub pages daily. PDFs: ≤ `pdf_details_per_run` (40) downloads/run, ≤ `pdf_max_mb` (60 MB) each. |
| YouTube | Fixed set of feed URLs, ~1 s apart, short timeouts; yt-dlp time-boxed (6 min/run) | ~10–90 requests/day |
| Instagram | Public embed pages only (unless the official API token is set), two profile pages a run (the full update, the midday and the evening refresh, and a push whose plan adds `--also instagram`: one that changes `content/instagram.yml` or `sources.instagram`), post-embed look-ups capped by `enrich_per_run` (full runs), plus the removal sweep's ≤ `recheck_per_run` (30, full run) / `recheck_per_quick_run` (25, each midday and evening refresh, and such a push's run: `--also` gives it the same `QUICK_ARGS`, `--quick-sweep`) post embeds, one every 2.5–4 s, and at most one control request per account and kind (post or Reel) that still needs proof — 4 at most a run; no hammering on HTTP 429 (it stops the sweep). Instagram's terms discourage automated collection — `anonymous: false` turns all of it off | up to ~60 in the nightly run (2 profile pages + ≤ 25 look-ups + ≤ 30 re-checks + ≤ 4 controls), ~30 in each midday and evening refresh (2 + ≤ 25 + ≤ 4) — about 120 a day — plus ~30 for a push that changes Instagram's settings or list |
| Google Drive | One request per folder per run (≤ 800 folders, 15 min budget) | tens of requests/day |
| Podcast feeds | One RSS request per show (3 shows); a few audio HEADs for vanished episodes | ~3–15 requests/day |
| Outside calendars (`sources.ics_feeds`, e.g. neta65.org's workshop calendar) | One plain GET per feed per run with the robot's own User-Agent (`sources.crawler.user_agent`), no retries, no robots.txt fetch (a published calendar file is meant for calendar programs); a feed is asked again only 20 hours later, whether it worked or not (`ICS_RETRY_HOURS_*` in `build_data.py`; the last good copy is used in between), so push-triggered and manual runs add nothing. **Never** get around a bot wall (no browser automation, proxies or faked headers) | ≤ 1 request/day per feed |
| Mailchimp (us20.campaign-archive.com: the Area's e-mails, `area_emails.py`) | ONE plain GET of the Area's public "Email Campaign Archive" page a run — the nightly full update, the midday and evening refreshes, and a push that changed `sources.area_emails.archive_url` or the module — with no retry, a 20-second timeout, the answer read up to 2 MB, the robot's own User-Agent (`sources.crawler.user_agent`); never an e-mail itself (the site only links them). robots.txt is **not** read, on purpose: Mailchimp's says `Disallow: /` to every robot but the social networks' link previews (it keeps search engines out of the e-mails); this one public page of the Area's own list is read anyway, as the owner asked (round 46). `archive_url: ""` stops it | 3 requests a day (+1 for such a push) |
| Google Groups (groups.google.com: the committee's own e-mails, `group_emails.py`) | ONE plain GET of the committee's own public group page a run — the nightly full update, the midday and evening refreshes, and a push that changed `links.google_group`, `sources.group_emails.read` or the module — with no retry, a 20-second timeout, the answer read up to 5 MB, the robot's own User-Agent; robots.txt read first and respected (it allows `/g/`); never a conversation (the site only links them), never a sign-in. `sources.group_emails.read: false` stops it | 3 pages a day (+1 for such a push), each with its robots.txt |
| Link check (weekly) | lychee: 2 concurrent / 1 s apart per host; config links via `PoliteSession`; for a project site, one GET of https://neta65.github.io/robots.txt (the robot's User-Agent; retried with back-off on 429 / 5xx; none with the custom domain) | a few hundred requests/week, none to the two magazine sites except ~20 config links at 5 s |
| The Morning check (`scripts/ops/morning_check.py`) | Asks a magazine only while its quote on **our** site is late: from 3 h 30 min before the goal to 90 minutes after (2:00–7:00 AM) one fresh request of its home page (`get_text(reuse=False)`) per late magazine every 10 minutes, and once per check after that, through the same shared polite session (robots.txt first, 5 s apart). Its own site's `build.json` is read with plain requests | usually 0 a day; at worst 31 page requests per late magazine over a morning when the quote is very late (from 2:00 to 7:00 AM; 16 from the alarm at 4:30; one per late magazine for each later check), plus each site's robots.txt. Each morning refresh reads the two home pages itself — about 20 requests on the 1st and 15th, only in the first refresh of the day (shop, articles) |

## Failure handling (design guarantees)

1. **Nothing disappears on a bad day.** `merge_items()` keeps every known item; a module that fails
   writes `ok=false` + `error` and keeps its previous items. Items are only marked `gone` after an
   explicit confirmation (404/410, oEmbed, a successful folder listing without the file). A PDF needs
   **two** failing checks at least 24 hours apart (404/410, or an HTML page where the file was), so one
   bad answer during a site update never hides it; a gone PDF that a page still links is checked again
   after a week, then monthly, and returns when it answers. A PDF on another website whose server has
   not answered at all for 30+ days (after 4+ tries) is gone too; files on aagrapevine.org /
   aalavina.org are never retired just because the site is down. What is and is not guaranteed since
   October 2026 (a bad day can also look like success):
   - **A sudden drop is held for about half a day** (`common.save_raw`): a source that says ok but finds no live items
     where it had some, or fewer than half once it had `DROP_GUARD_MIN` = 10 or more, keeps the missing ones next
     to the new ones and is marked `held` (`/status/` **On hold**); the next run that still misses the same items
     removes them (`changes.confirmed`) — since round 39 only once the hold is `HOLD_CONFIRM_HOURS` = 12 hours old
     (`common.held_long_enough`; a run sooner than that, a push or *Run workflow* minutes later, keeps them held
     with the same `since`), so a real removal is about half a day late; items lost in another sudden drop while
     the hold is younger join it with their own time (`held.later`) and wait their own 12 hours. `held.ids` lists
     **every** held id (sorted), so a hold whose source keeps losing a few more items each run is still confirmed
     once it is old enough, the new losses judged on their own; a run that fails (`ok: false`) during a hold also puts back the held
     items its list misses or marks gone (crawl.py writes its list on a failed run too), so only a run that works
     confirms a removal. Not for the sources in
     `DROP_GUARD_EXEMPT` (announcements, manual_events, events_external, editorial, instagram, writers_archive —
     each with its reason in the code; most have a guard of their own) nor for a source switched off in the
     settings. A drop that stays under those thresholds (say 40 % of a list) is **not** held.
   - **Drive**: a folder (or the root) that held files and lists empty is believed only when it still lists empty
     at least `HOLD_CONFIRM_HOURS` = 12 hours after it first did (`empty_folders` keeps that first time; before
     round 39, the very next run). A file that left the site and comes back within `REMOVED_KEEP_DAYS` = 30 days
     keeps the `first_seen` and date the site had for it (`drive.json` `removed`: ids and dates only), so it is not
     "New" again.
   - **The document search**: a hub or kit page is retried at every run whatever it answered; one 404 keeps a
     page's PDF links (two, ≥ 24 h apart, drop them); another host is asked twice, and its other PDFs wait with no
     strike; a robots.txt that answers 5xx/429/nothing leaves the magazine sites' pages for the next run — and a
     run in which that kept the search from reading any page while pages were due is a **failed** run
     (`crawl.run_verdict`: "no page could be read: robots.txt of <host> (<problem>) did not answer properly — site
     down?"), so its last success stays and a week of it reaches the failing-sources issue, like the older "no page
     could be fetched (N errors) — site down?"; a PDF that crashes or hangs the reader is skipped with a back-off,
     in a child process, and the run goes on.
   - **An unreadable raw file** (a hand edit, a bad merge) does not empty its section and is never rebuilt from
     scratch: the file stays as it is, `run_all` does not run that source's module (`common.UnreadableRaw`; nothing
     is written over it), and `build_data` keeps the last build's data for it until a person restores the file from
     git. A raw file that went **missing** while the last build had items from it is kept the same way until an
     update of that source works.
   - **Instagram** removes a post only after two "not there" answers 12 h apart, and only when a post embed of
     the same account and kind (post or Reel) worked after them in the same run.
   What still removes items at once: a source that really lists fewer items within the thresholds, a file the
   committee deleted from `content/`, and an Instagram account's posts beyond `keep_per_account`.
2. **One broken source never stops the others** (`run_module()` catches everything and records it).
3. **Atomic writes**: `write_json()` writes a temp file then `os.replace()`, so a killed run never
   leaves half a JSON file (`*.tmp` and half-downloaded `*.part` thumbnails are git-ignored, so the
   data commit never picks them up).
4. **Partial progress is kept**: the commit step runs even when the sync step failed, hit its
   time budget or the run was cancelled, so e.g. 35 minutes of crawling are not lost.
5. **The site always deploys** the latest committed data, even if today's sync failed — as long as the build and
   the tests pass on that commit (`publish` needs both).
6. **A bad code edit cannot take the site down**: the build or the tests fail (job `tests`, since October 2026:
   the offline tests run before every publish of new code), nothing is published, and GitHub Pages keeps serving
   the previous deployment. The data commit is still made, so the next good run publishes everything at once. A
   slip in the committee's own files (`content/`, `config/`, the glossary, the overrides) never stops publishing
   through the tests (they test the code; `CONTENT_TESTS` are the Code check's): the sync and the build leave out
   what they cannot read and say so (the run summary's *Settings problems* and *files to fix*), and the Code check
   goes red on that push. What the build itself refuses still stops it: a `config/site.yml` YAML cannot read, and
   under `I18N_STRICT` a mistake in `config/carry.yml`, `orientation.yml`, `history.yml`, `expenses.yml` or a deck
   (since round 39 each said in one line with its file — and a YAML typo with its line, `[config] config/site.yml line
   26: …` — through `configProblem`, which `CONFIG_LENIENT=1` would turn into a build warning; not set).
7. **Health is visible**: `/status/` page, the run summary table, `::warning` annotations, the badge —
   and a source that has not updated for 7 days opens the issue *"A content source has stopped
   updating"* (the `report` job), because a run stays green while only one source fails.
   GitHub's failure e-mails for the *scheduled* runs (Website update, the hourly schedule of
   Morning check (new day by 5:30 AM), Monthly e-mail digest, Weekly link check, Gate list check) go to
   the user who last enabled each workflow (or last edited its `cron:` line): after a hand-over, or after
   someone else pushed a `cron:` change, the new chair disables and re-enables all five (four until the
   Gate list check came, in November 2026). The runs the morning alarm starts e-mail the owner of its key.
   The runs the Morning check starts (as `github-actions[bot]`) e-mail
   nobody, and a timed run only that one user, so since October 2026 two such runs failing in a row open the
   issue *"The website update keeps failing"* (the `report` job's second step), which closes itself after the
   next run that works. Since round 49 the job's last step also keeps *"A magazine cover is missing"*: what only a
   person can do — save a new issue's cover into the committee's Drive covers archive — is asked for by name, once
   a run that read Drive in full shows it missing a day after the issue went online, and the issue closes itself
   once the cover is there.
8. **The new day and the quote by the goal, or a red run**: the Morning check either sees today's
   update live on the site (its summary says since when), or ends with a yellow note (only a
   magazine's quote was late at the source — the note says when it was last asked — or the site had
   not shown a finished update yet), or goes red — so a morning that did not work never passes
   silently, even though the runs the bot starts e-mail nobody.
9. **Search engines never hold up a publish** (since October 2026): the sitemap's dates (`eleventy/lastmod.js`)
   catch every error — the sitemap is published without `<lastmod>` that once and the last publish's
   `lastmod.json` is published (and kept) again unchanged (or none, when there was none or it could not be read),
   so one bad run never looks like a first run that dates and sends every page; an unreadable store dates no page
   and writes none, so the next run compares with the last good one; the store is kept in the Actions cache only
   after a successful deploy; the IndexNow steps are `continue-on-error`, run only after a successful publish and
   always end green; the weekly root robots.txt check reports, never fails (a check that could not run is reported
   too).

## The committee's videos and audio: Google Drive's own player

`config/site.yml` → `site:` → `media:` lists the committee's own copies of AA Grapevine's videos and audio (today
three files in the panel folder's `booth/Media/`, shared "Anyone with the link"). They play on About (`#videos`), the
GVR / RLV corner (`/gvr/` `#ideas`), the booth display and the presentations' video and audio slides — never copied
into the repository, the build or a booth's offline copy (the owner's rule).

**How (since November 29, 2026 — the owner's choice, "Drive's own player").** `eleventy/site-media.js` gives each file
its `embed` address, `https://drive.google.com/file/d/<id>/preview`. The pages show a click-to-load facade (the
site's poster, the title, the length and a real Play button — `src/_includes/macros/media.njk` magVideo) and ask
nothing of Drive until it is pressed; Play puts `<iframe src="…/preview?autoplay=1" allow="autoplay; fullscreen">` in
the same box (`src/assets/js/app.js` `GV.siteMedia`). The booth shows the file's picture and Play on its slide for
15 s; a tap puts the same player there and holds the slide for the file's length plus 20 s (`booth-core.js`
`isPlayer` / `playerHold`, `booth.js` `drivePlayer`): `site.media`'s `seconds`, else the length Drive gave the sync
for a video (`data/site/booth.json` `duration_sec` — only when the sync has `GOOGLE_API_KEY`), else the booth's
longest-clip setting (3 minutes) — a file name's end mark, `(0-16)`, cuts it. The slide's caption stays above
Drive's own bottom row (⏸, ±10 s, the time: `booth.js` `captionRoom` keeps the player's box clear of it). Under each page player one line says what to do when it does not
load ("If the player doesn't load, open it in Google Drive.").

**Why.** Round 39 first played `drive.usercontent.google.com/download?id=<id>&export=download&confirm=t` in the site's
own `<video>` / `<audio>`. Drive answers every request carrying `Sec-Fetch-Site: cross-site` — which every browser
sends for media on our pages — with a 403 HTML page (Chrome: *ERR_BLOCKED_BY_ORB*), so those players only ever showed
their fallback; the tests had stubbed Drive and missed it. Drive's `/preview` page may be framed by any site.

**What Drive's player does (measured in Chrome 158, November 29, 2026, against the real Drive).** `?autoplay=1` with
`allow="autoplay"`: the visitor's one click on our Play starts Drive's **video** player with its sound; its **audio**
player ignores it (Drive's own ▶ is needed). `&t=<seconds>` starts a video there (the booth uses it for a CSV row's
start mark); `start=` and `mute=1` are ignored — the booth's sound setting cannot mute it.

**The frame Drive's player needs** (measured in Chrome against the real Drive; a fresh frame per size, its controls
brought up, each one's rectangle against the frame). Drive picks its layout by the device's **main pointer**:

- **A mouse or touchpad** (a computer — a laptop with a touch screen too, when its main pointer is the touchpad): never
  smaller than **320 × 300 px** — in a smaller frame its own bottom row (⏸, ±10 s, volume, settings, full screen) is
  cut off (316 × 280 cuts its ⏸, 316 × 300 shows everything; under 320 px wide volume and full screen go past the
  right edge).
- **A finger** (`(pointer: coarse)` / `(hover: none)`: a phone, a tablet, a booth screen used by touch): Drive's
  touch layout, its ⏸ and ±10 s in a pill under its row of buttons. Wider than tall, it needs **430 px of height**
  (649 × 400 cuts the pill, 649 × 430 shows it; the same at 800 and 1000 px wide); square or taller, **420 px of
  width** (its row of five buttons: 400 × 400 cuts full screen, 420 × 420 shows all).

So `read.css` makes a playing box 16:9 or 300 px tall (a touch device: 430 px), whichever is taller; a box narrower
than 320 px (touch: 430 px — every phone) lays the frame out 320 × 300 (touch: 430 × 430, the box square) and draws
it smaller to fit (`app.js` `GV.touchScreen` marks the card `.is-touch`); and a playing `/gvr/` tile takes the whole
list. `booth.css` does the same by height for the booth's player (a box under 300 px tall, or 430 px on a screen used
by touch, `booth.js` `touchScreen`). Taps go through the scaling (checked: Drive's own ⏸ pauses it), and Drive's
full screen undoes it. In Drive's frame Tab reaches its own controls (pop-out first); Space and K do not play or
pause it.

The stream comes from `*.c.drive.google.com/videoplayback` (200); Drive's frame may also ask `drive.usercontent.google.com` itself — our pages never do. Accepted trade-offs: our `.vtt`
captions show only once the owner adds them to each file in Drive (how-to/settings.md, "Add the captions in Drive");
a deck cannot start or stop at a chosen part (its notes say where); the presenter view's K key cannot reach the
player; the booth needs someone to tap Play.

**Tests.** No test needs the internet: the browser checks answer `drive.google.com/file/d/*/preview` with a small
local page (`tests/browser/test_r39_drive_media.py` FAKE_DRIVE) and check that nothing is asked before Play, that Play
inserts the iframe with the `embed` address, and that the booth holds a started player's slide (Playwright's clock).
The proof against the real Drive is done by hand: build, serve the build (`scripts/ops/site_browser.py` SiteServer),
open `/about/`, press Play — DevTools → Network shows `videoplayback` 200 from `*.c.drive.google.com` and Drive's
clock moves.

**The layout check by hand (the offline tests cannot see Drive's real layout).** After a change to `read.css`,
`booth.css` or the player boxes, and when Drive changes its player:

1. Build and serve the site as above; in Chrome's DevTools turn on the device toolbar (a phone, touch on).
2. At **390, 360 and 320 px** wide, open `/gvr/` and `/about/` (and `/es/gvr/`), press Play, then tap inside the
   player so its controls show. Drive's whole layout — ⏸, ±10 s, the time, volume, captions, speed, settings, full
   screen — must be inside the box, none cut at the bottom or the right; tap Drive's ⏸: the video pauses. Do the same
   with the device toolbar off (a mouse) in a narrow window, and at 768 and 1280 px both ways.
3. Open the booth (`/about/?booth=start`) at 1280 × 720 and 1920 × 1080 on a Drive video slide, press Play, and tap
   Drive's ⏸: the video must pause (the slide's caption sits below the player, never over Drive's row); and once on a
   small touch screen (1024 × 560, touch on).
4. A script does the same and saves the numbers: inside Drive's frame, each `[role=button]`'s rectangle against the
   frame's own `innerWidth` × `innerHeight` (the frame whose address is `drive.google.com/file/d/…`); at the booth,
   `document.elementFromPoint` at Drive's ⏸ must be the `<iframe>` (Playwright with `channel="chrome"`, a headed
   window, against the real Drive: never part of the test suite, which stays offline).

## Repository size

Measured per item (JSON, indented one field per line): ~1.1–1.8 KB in `data/raw`, a bit more in
`data/site` (translations added). Thumbnails: WebP ≤ 480 px, ~16–23 KB each. The first full PDF
crawl is done, so these are real numbers, not estimates:

| Part | Measured (Sept 2026) | Growth |
|---|---|---|
| `data/raw` + `data/site` (130 PDFs, 528 videos, 295 episodes, 224 magazine stories, Instagram, events) | ~5 MB (1.6 + 3.3 MB) | a few MB a year (mostly new stories, episodes and videos) |
| `data/state/crawl-state.json` (3,445 pages) | ~1.4 MB | only when the two sites add pages |
| `data/translations/cache.json` | ~0.7 MB | grows with new titles |
| `src/assets/cache/` thumbnails (`pdf` 129 · `ig` 26 · `articles` 22 · `pod` 3) | ~3.5 MB | ~20 KB per new thumbnail; Instagram's stay at most `keep_per_account` (256 since November 28, 2026; 130 before) per account — about 15 MB for the two with their small copies (~29 KB a post), older ones are deleted |
| Git history growth (daily commits are small line-level changes, delta-compressed) | — | roughly 50–150 MB per year |

**Measured again (November 26, 2026)** — the 28 data commits of November 19–25, each changed file's new version
packed against its old one (`git pack-objects`, as GitHub stores history):

| What the data commits add | Per day |
|---|---|
| Pictures (`src/assets/cache/`: Instagram `ig/` 516 files · 8.1 MB, `pdf/` 137 · 2.6 MB, `articles/` 119 · 1.6 MB, `shop/`, `pod/` — 819 files, 14 MB in all) | **~137 KB** — about 87 % of the growth; an Instagram picture deleted when its post leaves the list stays in history for good |
| JSON whose content changed (`crawl-state.json`'s page dates, What's New, new items, translations) | ~17 KB |
| JSON whose only change was a run time (`updated`, `attempted`, `generated`, a `stats` timing) | ~2 KB (201 of 512 changed file versions) |
| **All** | **~157 KB/day ≈ 57 MB a year** |

Since November 2026 `common.save_raw` no longer rewrites a `data/raw` file whose only change is its run times
(`only_stamps_differ`): the times go to `common.RUN_STAMPS`, and `build_data` writes them to
`data/site/status.json` — which keeps them for the next runs (a source's `updated` / `attempted` there is the
newest of its raw file's, this run's and the last status.json's). Over the week above that would have left out 107
file versions (15 a day: 7.7 MB a day of rewritten files in a working copy before `git gc`), but only ~1 KB a day of
packed history: the timestamps were never the size problem. The `data/site` files keep their fresh `updated` (the
site's "Updated …" lines read it — `src/pages/read.njk`, `documents.njk`, `shop.njk`, `meetings.njk`); what changes
nothing else there is already written byte for byte (`build_data.stamped`).

### Proposal: keep the cached pictures out of git's history (for the committee to decide)

Nothing is changed yet. The pictures are about 87 % of the growth (~50 MB a year, more if Instagram posts more), and
every one ever downloaded stays in every clone. Three ways out, each keeping the site exactly as it is:

| Option | How | For | Against |
|---|---|---|---|
| **A. An `assets` branch** | The sync commits `src/assets/cache/` to an orphan branch `assets` as ONE commit, force-pushed each run (no history); `main` no longer tracks the folder. The build job checks out `assets` into `src/assets/cache/` (a second `actions/checkout` with `ref: assets`). | No outside service; the pictures stay in the repository; old ones disappear from GitHub after its garbage collection; easy to see on GitHub | Two branches to understand; the Code check, the browser checks and a local build need the extra checkout; a mistaken force-push loses the pictures until the next run brings them back (Instagram's only while the posts are listed) |
| **B. A release asset** | The sync packs `src/assets/cache/` into `cache.tar` and replaces it on a release named `assets-cache` (`gh release upload --clobber`, the job's own token); the build downloads it, and builds without pictures (placeholders) if it cannot. | Nothing in git at all; one file to replace; simplest workflow change | A public file outside the code; a build depends on GitHub's release download; local builds need a download step; no history of the pictures (none is needed) |
| **C. Download at build time, with a fallback** | Keep no pictures: the build downloads each one from its source (PDF covers made again from the PDF, articles' and shop pictures from their pages) into GitHub's Actions cache, and shows a placeholder for any it cannot get. | Smallest repository; nothing extra to keep | Instagram picture addresses expire within days (its pictures would be lost: they cannot be fetched again); more requests to the magazines' sites at every build; slower, less predictable builds; PDF covers need the PDF tools in the build job |

A or B suits the Instagram pictures (which cannot be downloaded again); C fits only the PDF covers. Whichever is
chosen, the history that is already there stays until the history is squashed (above). Tell whoever looks after
the code which one the committee prefers.

GitHub recommends repositories stay under 1 GB (hard warnings start around 5 GB); GitHub Pages
sites must stay under 1 GB (the deploy step warns at 900 MB). CI clones are shallow (depth 1), so
history size does not slow the daily run.

**If the repository ever gets too big** (years from now), squash the history. This rewrites history —
do it only if you understand it, with the scheduled workflow disabled and all your own commits pushed:

```bash
git fetch origin                                  # GitHub's main has the bot's latest data commits
git log --oneline origin/main..main               # must print nothing; otherwise push your commits first
new=$(git commit-tree "origin/main^{tree}" -m "Fresh start: history squashed on $(date +%F)")  # GitHub's files, no history
git push --force-with-lease=main:"$(git rev-parse origin/main)" origin "$new":refs/heads/main   # refused if someone pushed meanwhile: start again at the first line
git checkout -B main origin/main                  # your copy on the new history
```

Then **Actions → Website update → Enable workflow**, and **Run workflow** once (and
**Code check (tests and test build) → Run workflow**): a force-pushed history with a new first commit starts
no push-triggered workflow by itself.

## The site search's index

The owner's choice (November 28, 2026): "let the search index grow for now", with the technical limit at **4 MB
for each file** before a test fails. Measured on November 27–28, 2026 (`r39` round; the build of that day's data).

**What it is.** One file per language — `/search-index.json` (English) and `/es/search-index.json` (Spanish), built by
`src/pages/search-index.11ty.js` from `eleventy/filters/library.js` `searchIndex` — with one entry for everything the
Search page can find. The page downloads the file once and searches on the visitor's own phone or computer
(MiniSearch, `src/assets/vendor/minisearch.js`): no search server, nothing about the searches leaves the device.

| What it holds (1 KB = 1,000 bytes and 1 MB = 1,000,000 bytes, the unit of the limit below) | Entries | Spanish | English |
|---|---:|---:|---:|
| Stories: the magazines' stories (329) and the Texas writers archive (1,245) | 1,574 | 509 KB | 487 KB |
| YouTube videos | 554 | 259 KB | 225 KB |
| Podcast episodes | 317 | 180 KB | 156 KB |
| Instagram posts (130 of each account today) | 260 | 116 KB | 114 KB |
| Photo albums (one per album, covers by year) | 97 | 62 KB | 61 KB |
| PDFs, other documents and slides | 112 | 40 KB | 38 KB |
| The site's own pages, their sections, the month toolkits, presentations, meetings, events, flyers, topics … | 228 | 136 KB | 132 KB |
| **In all** | **3,142** | **1.30 MB** (1,302,941 bytes) | **1.21 MB** (1,214,049 bytes) |

**What the visitor downloads.** GitHub Pages sends it compressed (gzip; asked for brotli too, it still sends gzip):
0.29 MB for the Spanish file (`Content-Length: 294095` for 1,302,609 bytes, November 28, 2026) and 0.27 MB for the
English one (270,827 for 1,213,687) — about the size of one photo. Its answer says `Cache-Control: max-age=600`: for
10 minutes the browser uses its copy without asking. After that it asks again with the `ETag` and `Last-Modified` it
has, but GitHub Pages makes both from the **deploy's** time and the file's size (`ETag: W/"6b0b0144-13e051"`; `/`,
`main.css` and both index files carry the same `Last-Modified`), not from the file's content: every deploy — several a
day — makes the browser download the index again, whether or not the index changed.

**Who downloads it, and when.** Only `/search/` (the header's search button just opens that page). It starts the
download once the page is idle (within 2.5 seconds of opening it), or at once when the search box gets the focus or
the address carries a search (`?q=`) — `src/assets/js/search.js` `load()`. Nobody else ever loads it. **Every
browser that has opened `/search/` online keeps a copy**, installed app or not: `src/assets/js/pwa.js` registers the
site's service worker in every browser that supports it, and `src/_includes/pwa/sw-core.js` treats the index like the
other JSON indexes — network first, a copy kept in the data cache (24 entries at most, shared with the site's other
JSON files: the media, documents (`/library-index.json`) and archive indexes, the presentations, the booth's show), the copy used offline or
when the network takes more than 6 seconds (on a weak signal a returning visitor gets last time's copy after 6 s
while the new one finishes in the background; the Documents page's list is the one exception since round 41b: asked for
by its content version, `?v=`, it waits for that version — `networkFirst`, `BY_VERSION`; the writers archive, asked for
with a `?v=` too, answers with its copy after 6 s like the others). "Save key pages for offline" does not fetch it
ahead.

**The limits.**
- **Ours:** 4,000,000 bytes per file (`SEARCH_LIMIT` in `eleventy/seo-check.js`; 1,600,000 until November 28, 2026).
  Below it nothing fails. At or over it the build's `[search]` check is a problem — the Code check (`STRICT_BUILD`)
  goes red — and so does `tests/test_r37_search.py` `RealIndex.test_the_size_budget` (a `DATA_TESTS` entry: the Code
  check runs it, the publish gate does not). The site still publishes: Website update never stops on a build
  warning.
- **The heads-up:** from 3,200,000 bytes (80 %, `SEARCH_NOTICE`) the build prints `[search] note: heads-up: …` with
  both files' sizes (a `::notice` on GitHub Actions) and Website update's *Check the build* puts the same line under
  the site's size in the run summary — it fails nothing. The run summary always shows both sizes ("**Search index:**
  1.21 MB (English) · 1.30 MB (Spanish) — the limit is 4.00 MB each, a heads-up from 3.20 MB").
- **GitHub's** ([GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)):
  a published site may be no larger than 1 GB (this one is about 75 MB built on a computer; the booth display's pictures add a little on GitHub), a soft bandwidth
  limit of 100 GB a month (about 340,000 downloads of today's Spanish file), no limit of its own on one file. A file
  kept in the repository can't exceed 100 MiB ([About large files on GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)) —
  the index is built, never committed, so that does not apply to it.

**What growth costs a phone.** Chrome 158 on this project's PC (an AMD Ryzen AI Max+ 395, a top-end chip) while it
was nearly idle (about 11 % load), with Chrome DevTools' network throttling (the download, compressed as GitHub Pages
sends it) and its CPU slowdown; synthetic files of 2, 4 and 8 times today's size made of today's entries with new
words. "Preparing" is reading the file and building MiniSearch's index (`kit.siteIndex`), the middle of 5–7 runs
taken in turns (single runs varied by about a quarter either way); a search after that takes a few hundredths of a
second. (A first set of figures, taken while the PC was busy with other work at about 93 % load, came out 2–4 times
slower; the scripts and every run are kept with the round's working notes, outside the repository.)

| File | Raw | Sent | Good 4G (DevTools Fast 4G: ~8 Mbit/s, 165 ms) | Slow 4G (Lighthouse's phone setting: ~1.5 Mbit/s, 150 ms) | Weak signal (DevTools 3G: 0.4 Mbit/s, 2 s) | Preparing: PC · Chrome 4x · 6x | Memory |
|---|---:|---:|---:|---:|---:|---:|---:|
| Spanish, today | 1.30 MB | 0.29 MB | 0.6 s | 1.7 s | 7.6 s | 0.11 · 0.75 · 1.3 s | 7 MB |
| English, today | 1.21 MB | 0.27 MB | 0.5 s | 1.6 s | 7.2 s | 0.10 · 0.62 · 1.2 s | 7 MB |
| Spanish, 256 posts per account | 1.42 MB | 0.31 MB | 0.6 s | 1.9 s | 8.1 s | 0.11 · 0.76 · 1.5 s | 8 MB |
| 2 × today | 2.67 MB | 0.61 MB | 0.9 s | 3.4 s | 13.8 s | 0.21 · 1.5 · 2.8 s | 13 MB |
| 4 × today | 5.40 MB | 1.24 MB | 1.9 s | 6.8 s | 26.0 s | 0.44 · 3.6 · 6.6 s | 24 MB |
| 8 × today | 10.86 MB | 2.50 MB | 2.9 s | 13.5 s | 50.6 s | 1.0 · 7.6 · 14 s | 46 MB |

**On real phones (an estimate).** Lighthouse's throttling guide ([docs/throttling.md](https://github.com/GoogleChrome/lighthouse/blob/main/docs/throttling.md))
puts a mid-tier phone at a 4x slowdown of a high-end desktop (2–10x) and a low-end phone at 10x (5–20x); this PC has
a top-end chip, so the upper part applies: a mid-range phone about 4–10 times this PC's time, an older
or budget one about 10–20 times. Chrome's own slowdown is uneven for this allocation-heavy work (its "4x" took about 7
times the PC's time, its "6x" about 13 times); its figures fall inside those ranges. Today's Spanish file: about
0.4–1.1 s to prepare on a mid-range phone, 1.1–2.2 s on an older one; at 2 × today about 0.9–2.1 s and 2.1–4.3 s.
With the download, the first results come (part of it while the visitor is still typing):

| First results | Good 4G | Slow 4G | Weak signal |
|---|---:|---:|---:|
| Today · mid-range / older phone | ~1–1.7 s / ~1.7–2.8 s | ~2–3 s / ~3–4 s | ~8–9 s / ~9–10 s |
| 2 × today · mid-range / older phone | ~2–3 s / ~3–5 s | ~4.3–5.5 s / ~5.5–8 s | ~15–16 s / ~16–18 s |

On a weak signal the download alone is 7–8 seconds already today (a returning visitor gets the kept copy after 6 s).
Download, preparing and memory all grow in step with the file.

**Growth.** The current code built from the data of November 19 and of the evening of November 27, 2026 (8.2 days;
no new magazine issue in between) gives +10.1 KB (Spanish) and +9.5 KB (English). About 6 KB of it was the Spanish
Instagram account filling up to its 130 posts (116 → 131; 245 → 260 posts in all) — a one-time step, not weekly
growth. The steady part, new videos and episodes, is about 4 KB in those 8 days (3.5 KB a week, about **15 KB a
month**; English 13 KB). Each month's new issues bring about 50 stories (Grapevine ~35 a month, La Viña ~30 every two
months) of about 0.55 KB each (Spanish; English 0.53 KB), about 28 KB (English 27 KB). Together: about **43 KB a
month** for the Spanish file and **40 KB** for the English one. On top of that, once: the Instagram posts until 256 of
each account are kept, +0.11 MB per file by about early February 2027, then flat (each new post replaces the oldest).
One new kind of content can add a step at once: the Texas writers archive added about 0.35 MB in November 2026.

| | Spanish | English |
|---|---:|---:|
| Today (November 28, 2026) | 1.30 MB | 1.21 MB |
| In 6 months (May 2027) | 1.68 MB (1.93 at twice the pace) | 1.57 MB (1.81) |
| In 12 months (November 2027) | 1.93 MB (2.45) | 1.81 MB (2.29) |
| In 24 months (November 2028) | 2.45 MB (3.48) | 2.29 MB (3.24) |
| Twice today's size (2.61 MB · 2.43 MB) | about March 2029 (January 2028) | about March 2029 (January 2028) |
| The 3.2 MB heads-up | about May 2030 (August 2028) | about October 2030 (November 2028) |
| The 4 MB limit | about November 2031 (May 2029) | about June 2032 (September 2029) |

**When to act, and how.** The 4 MB limit is a technical guard, not a comfort line: at **twice today's size
(about 2.6 MB Spanish / 2.4 MB English, around March 2029 at today's pace)** an older phone waits about 3–5 seconds for
the first results even on good 4G, and any phone on slow 4G about 4–8 seconds (a mid-range phone on good 4G still
about 2–3 s). From then on — or at the heads-up at the latest — choose one, in `searchIndex`
(`eleventy/filters/library.js`):
1. **Leave older things out of search only** — for example Instagram posts older than a few months and videos older
   than a few years; they stay on their own pages (`/instagram/`, `/watch/`). The quickest change, and the index stops
   growing with them.
2. **One file per kind** (stories, videos, episodes, posts …), loaded as the visitor picks a type or types a word:
   each download smaller, the page's filters already work by kind.
3. **Load it in pieces:** the site's pages, sections and newest items first (results at once), the rest after it.
Lowering `SEARCH_NOTICE` (an earlier heads-up) or `SEARCH_LIMIT` is one line in `eleventy/seo-check.js` (and the
numbers in `tests/test_r37_search.py`).

## Running locally

Requirements: **Python 3.12+**, **Node 22+**, Git.

**Windows (PowerShell):**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
npm ci
$env:PYTHONIOENCODING = "utf-8"          # Windows console + non-ASCII text
python -m scripts.sync.run_all --crawl-minutes 5
npm start                                 # http://localhost:8080 (live reload)
```

**macOS / Linux:**

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
npm ci
python -m scripts.sync.run_all --crawl-minutes 5
npm start
```

Single modules and tools:

```bash
python -m scripts.sync.youtube --dry-run           # any module: fetch + print, write nothing
python -m scripts.sync.crawl --minutes 0           # rebuild pdfs.json from state, no network
python -m scripts.sync.translate "Dear Grapevine" --to es
python -m scripts.sync.translate --download        # fetch the models (~175 MB) once
python -m scripts.notify.send_digest --dry-run     # preview the e-mail in .tmp/
python -m scripts.ops.morning_check --check-only --site https://grapevine.neta65.org
                                                   # the Morning check's view of the live site: what it would
                                                   # do (no token needed; asks a magazine — one request each,
                                                   # plus robots.txt — only from 2:00 AM Central, and only
                                                   # when today's build is up with a quote that is late)
python -m scripts.ops.gate_tests                   # the tests Website update runs before it publishes
ONLY=documents,search npx @11ty/eleventy           # build just some pages (fast)
```

The live site (grapevine.neta65.org, since November 12, 2026) is published with `PATH_PREFIX=/` and
`SITE_URL=https://grapevine.neta65.org`. To build it that way on a computer, with the Code check's strict switches
(PowerShell): `$env:SITE_URL = "https://grapevine.neta65.org"; $env:PATH_PREFIX = "/"; $env:I18N_STRICT = "1";
$env:STRICT_BUILD = "1"; npx @11ty/eleventy --output=<folder>`. The Code check itself builds the project-site
form, as GitHub Pages did before the custom domain:

```powershell
$env:PATH_PREFIX = "/aagrapevine/"; npx @11ty/eleventy      # PowerShell
```
```bash
PATH_PREFIX=/aagrapevine/ npx @11ty/eleventy                # macOS / Linux
MSYS_NO_PATHCONV=1 PATH_PREFIX=/aagrapevine/ npx @11ty/eleventy   # Git Bash on Windows
```

(Git Bash rewrites values that look like paths — `/aagrapevine/` becomes
`C:/Program Files/Git/aagrapevine/` — unless `MSYS_NO_PATHCONV=1` is set.)

**Service worker (offline use).** The built site registers `/sw.js` (README → "Install the app,
offline use and Data saver"). It works on `http://localhost` too, and pages you open while testing are
kept in the browser. Styles and scripts are linked as `…?v=<build.version>` — a fingerprint of the code
(`src/_data/build.js` → `ROOTS`: `src/_includes`, `src/pages`, `src/assets` without `src/assets/cache`, `eleventy/`,
`eleventy.config.js`, `package-lock.json`; not `data/`, `config/`, `src/_i18n` or `src/_data`, which only change the
HTML), which is also the worker's version. To start from a clean first visit: DevTools → Application → Storage →
**Clear site data**.

**Browser checks and share pictures** (`tests/browser`, `scripts/ops/poster_share.py`; Playwright from
`scripts/ops/requirements-browser.txt`, never `playwright install` — they drive the Chrome or Edge already there):

```bash
pip install -r scripts/ops/requirements-browser.txt
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' PATH_PREFIX=/aagrapevine/ npx @11ty/eleventy --output=_site
GV_BROWSER_SITE=_site python -m unittest discover -s tests/browser -t tests -v   # GV_BROWSER_CHANNEL=msedge on Windows
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' POSTER_SHARE=1 PATH_PREFIX=/aagrapevine/ npx @11ty/eleventy --output=_site && python -m scripts.ops.poster_share _site
node scripts/ops/serve_site.mjs _site --prefix /aagrapevine/       # serve a build the way GitHub Pages does
```

(`MSYS_NO_PATHCONV` and `MSYS2_ARG_CONV_EXCL` only in Git Bash.) A check of a page that is gone fails with "/<page>
answered 404, not 200 — is it still part of the site?": change `MAIN_PAGES` / `LARGE_TEXT_PAGES` in
`tests/browser/test_site_in_browser.py` together with such a change.

**Tests that depend on the date** must pin their clock: the gate runs them before every publish of new code, so a
real-clock expectation would stop publishing on a date nobody chose. `tests/nodejs.py` `run_js(…, now="2026-10-06T15:00:00Z")`
(`fixed_clock`: stops Node's `Date` before any of the site's code is imported), the Tracker harness's
`make(…, { now })`, the page harness's `at`, or patching `common.now_iso`.

Please keep local test runs short (`--crawl-minutes 5`, `--dry-run`): the magazine sites ask for
5 seconds between requests and the daily job already visits them.

## Resetting state

| Goal | Do this |
|---|---|
| Redeploy without syncing much | Run *Website update* with **skip_crawl** ticked |
| Re-crawl the two sites from scratch | Delete `data/state/crawl-state.json` (commit), then run with `crawl_minutes = 300` |
| Re-read one source completely | Delete `data/raw/<source>.json` (loses `first_seen` dates → everything looks "new" for 14 days), then *Run workflow* with every box empty (a full run, so the source is read again at once). Until an update of that source works, every build keeps the last build's items and `/status/` shows it failed ("data/raw/<source>.json is missing — …"; after a failed update "… went missing and this source's update since did not work (…) — …"), and the translation cache is not pruned (since October 2026) |
| Restore an unreadable raw file | `git checkout <last good sha> -- data/raw/<source>.json` (or GitHub → the file → *History*), commit, then run the workflow: until then the source is not run at all and the site keeps its last items |
| Re-translate one text | Add it to `data/translations/overrides.yml` (preferred) |
| Re-translate everything | Delete `data/translations/cache.json`, or bump `ENGINE_VERSION` in `translate.py` |
| Force a fresh model download | Delete the `translation-models-…` entry under **Actions → Caches** (the key changes by itself when `MODEL_URLS` in `translate.py` changes) |
| Undo a bad data commit | `git revert <sha>` (or GitHub → commit → *Revert*), then run the workflow |
| Roll the website back | Revert the commits, then run *Website update*. (*Re-run all jobs* of an older run re-deploys what `main` has *now*; *Re-run failed jobs* builds, tests and publishes the commit that run's sync job named — its old data — since the jobs check out that commit) |

## Adding a new source

1. **Module:** create `scripts/sync/<name>.py` following an existing one (e.g. `podcasts.py`):
   `main(argv)` with argparse (`--dry-run`), build Items with `make_item()`, merge with
   `merge_items()`, write with `save_raw("<name>", …, ok=…, error=…, stats=…)`, and end with
   `if __name__ == "__main__": raise SystemExit(run_module("<name>", main))`.
   Use `shared_session()` for aagrapevine.org / aalavina.org; `PoliteSession()` elsewhere.
   Put any settings in `config/site.yml` under `sources:`.
2. **Contract:** add the source/kind/`extra` fields to [DATA_SCHEMA.md](DATA_SCHEMA.md).
3. **Pipeline:** register the module in `MODULES` in `run_all.py` (before `quote`; `crawl` stays last) and
   decide whether it belongs in `QUICK_MODULES` (every run: cheap, or local files like `writers_archive`) or only
   in the full update. A full-update-only module becomes part of `FULL_ONLY` by itself — so its `attempted` counts
   for `status.json` `full_update` and the Morning check — and **must** get an entry in `SETTINGS` of
   `scripts/ops/push_modules.py` (the parts of `config/site.yml` it reads while it syncs; a local file it reads goes
   in `FILES`), so a push that changes them runs it with `--also` (`tests/test_push_modules.py` fails otherwise: it
   expects `SETTINGS` to list exactly `FULL_ONLY`, and never `crawl`, `articles` or `shop`, the modules with many
   requests to the magazine sites — none of them is in `FULL_ONLY`: the crawl is left out by name, the other two are
   morning extras). Then map its raw file to a site file in `build_data.py` (plus a label in `SOURCES`, which also
   gives it a row in the run summary, on `/status/` and in the "not checked" rule).
   Decide whether the mass-drop hold suits it: by default `save_raw` holds a sudden drop for one run; a source whose
   list shrinks a lot on purpose (past events leaving, hand-written files) goes in `DROP_GUARD_EXEMPT` in
   `scripts/sync/common.py` with its reason (or passes `drop_guard=False`). `tests/test_sync_safety.py` covers the
   guard.
4. **Templates:** add the site file name to `FILES` in `src/_data/db.js`, then use
   `db.<file>.items` in a page; add UI strings to `src/_i18n/`.
5. **Test:** `python -m scripts.sync.<name> --dry-run`, then a real run, `npm start`, check `/status/`.
6. **Digest (optional):** in `scripts/notify/send_digest.py`, add its data file to `NEWS_SOURCES`, its group to
   `NEWS_GROUPS` and `COUNT_ORDER`, a list of its own to `MEDIA_GROUPS` and its `status.json` source to
   `FRESH_SOURCES` (so the e-mail waits for it). In `eleventy/filters/community.js`, add the same to
   `MONTH_SOURCES`, `MONTH_NEWS` and `COUNT_ORDER`, and a section to `src/pages/digest.njk` (`dgList`), so the
   e-mail and the `/digest/` page stay the same; `tests/test_digest_parity.py` compares them.

## Environment variables and secrets

| Name | Where | Purpose |
|---|---|---|
| `GOOGLE_API_KEY` | secret → sync | Drive API (exact dates/sizes); optional |
| `IG_ACCESS_TOKEN`, `IG_BUSINESS_ID` | secret → sync | Instagram Graph API; optional |
| `TSML_KEY_AADALLAS`, `TSML_KEY_FORTWORTHAA` | secret → sync (`meetings`) | Meeting-list keys (Dallas, Fort Worth); optional — `feed_obf` in the config is tried next |
| `SMTP_SERVER`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `DIGEST_TO`, `DIGEST_FROM`, `DIGEST_REPLY_TO` | secrets → digest | Monthly e-mail; optional |
| `PATH_PREFIX` | build | URL folder of the site (`/aagrapevine/` or `/`); set automatically from Pages |
| `SITE_URL` | build, digest | Public address (from Pages); overrides `site.url` where supported |
| `GV_MODELS_DIR` | sync | Translation model folder (default `.cache/models`; the workflow sets it to the same folder it caches) |
| `GV_MT_THREADS` | sync | CPU threads for translation (workflow: 4) |
| `GV_TRANSLATE_MINUTES` | sync (`build_data`) | Time budget for new translations (default 40; the workflow lowers it on very long crawls) |
| `GV_CRAWL_MINUTES` | sync (`run_all`) | Crawl time box when `--crawl-minutes` is not given |
| `IG_ANONYMOUS` | sync | `0` = same as `sources.instagram.anonymous: false` |
| `IG_GRAPH_VERSION` | sync | Graph API version (default from config, `v21.0`) |
| `GV_LOG_LEVEL` | sync | `DEBUG` for verbose logs |
| `I18N_STRICT` | build | Any value: a missing UI string (and a problem in `config/carry.yml`, `orientation.yml`, `history.yml`, `expenses.yml` or a deck) fails the build; both workflows set it |
| `STRICT_BUILD` | build | Any value but empty, `0`, `false`, `no`, `off`: a build warning fails the build (`eleventy/build-warnings.js`); `check.yml` sets it |
| `CONFIG_LENIENT` | build | Since round 39 (`eleventy/build-warnings.js` `configProblem`): beside `I18N_STRICT`, a problem in `config/carry.yml`, `orientation.yml`, `history.yml`, `expenses.yml` or a deck (a YAML typo there included) is a `[config]` build warning instead of a stop — the build goes on as the file allows (a missing language filled from the other one, an entry or the file left out). **No workflow sets it** (whether Website update's live builds should is the owner's call: `update.yml` → *Build the website* says where); `check.yml` must never set it |
| `BUILD_WARNINGS` | build | A file to write the build's warnings to, one per line (empty: none); `update.yml` sets it for *Check the build* |
| `POSTER_SHARE` | build | `1` / `true`: each `/monthly/YYYY-MM/` page names its own `share.png` as its preview picture (`update.yml` only; the pictures come from `scripts/ops/poster_share.py`) |
| `LASTMOD`, `LASTMOD_STORE`, `LASTMOD_CHANGED` | build (`update.yml` only) | `LASTMOD=1`: the sitemap's `<lastmod>` per page against the last publish's `lastmod.json`, and `_site/lastmod.json` (`eleventy/lastmod.js`; never in the Code check, the tests, `npm start` or an `ONLY=` build); `LASTMOD_STORE=<file>`: that last publish's `lastmod.json` (`update.yml`: `.cache/lastmod/lastmod.json`, restored from the Actions cache) — no such file, or not a readable one, → a network fetch of the live `/lastmod.json`; `LASTMOD_CHANGED=<file>`: the list of changed pages for IndexNow and *Check the build* |
| `MONTHLY_NOW` | build | A day or an instant the monthly toolkit, the digest, the shop's windows, the report, the booth and the decks take as "now"; also the committee meeting dates of the month calendar files (`committee.js` `meetingDates`). Previews and tests only |
| `SITE_DATA`, `CONTENT_EVENTS`, `TRANSLATION_OVERRIDES`, `WRITERS_ARCHIVE`, `BOOTH_DRIVE`, `BINGO_CSV`, `BINGO_WEEKLY` | build | Tests and previews: read `data/site` from another folder (`src/_data/db.js`), the `content/events` files whose `cancelled:` the build reads itself from another folder (since round 37, `eleventy/cancelled-events.js`), the overrides the decks print beside La Viña's theme from another file (`eleventy/filters/presentations.js`), the writers archive from another file, the booth's Drive data from another file, the bingo squares and the weekly open meetings the bingo cards print from other files (`src/_data/bingo.js`; `tests/test_r34_bingo.py` builds from `tests/fixtures/bingo_csv/pool.csv`) |
| `GV_BROWSER_SITE`, `GV_BROWSER_CHANNEL`, `GV_BROWSER_REQUIRED`, `GV_BROWSER_VERBOSE` | `tests/browser` (`poster_share.py` and `site_browser.py` read `GV_BROWSER_CHANNEL` too) | The built site to check (without it the browser checks skip); `chrome`, `msedge` or `chromium`; `1` = a missing browser fails; `1` = print the focus rings' contrasts |
| `ONLY` | build (local) | Build only some `src/pages/*` files |
| `WRITERS_ARCHIVE` | build (local, tests) | Read the Texas writers archive from another file than `data/site/writers_archive.json` (`src/_data/db.js`; the sample `tests/fixtures/writers_archive/site_sample.json`) |
| `GV_SOURCES_SEEN` | Website update, push runs (`scripts/ops/push_modules.py`), tests | Another file than `data/state/sources-seen.json` for the last commit the `FULL_ONLY` sources ran with (same as `--seen FILE`) |
| `GITHUB_EVENT_PATH`, `GITHUB_SHA` | Website update, push runs (`scripts/ops/push_modules.py`) | GitHub's push payload: `before` (the commit the push started from) and `after` (its last commit; `GITHUB_SHA` when the payload names none) — the files come from `git diff` between the two; a payload that lists each commit's added / modified / removed files (a webhook's; a run's event file has none) adds those |
| `I18N_STRICT` | build | Fail on missing UI strings (always on in `update.yml` and `check.yml`; unset locally = the raw key is shown instead) |
| `GH_TOKEN`, `GITHUB_REPOSITORY`, `SITE_URL`, `CHECK_ONLY`, `SCHEDULE` | Morning check (`morning_check.py`) | The built-in token (`actions: write`: start and follow Website update), the repository, the site's address (from Pages; else `site.url`), `check_only`, the cron string that started it. No secret: the morning alarm's key lives at cron-job.org (its `Authorization` header), never in the repository |
| `GITHUB_RUN_ID` | build | Written into `/build.json` → `run` (the Morning check waits until the live one names the run it started) |
