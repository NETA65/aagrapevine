# Automatic sources: what the site reads by itself

Part of the [how-to guide](README.md). This page covers everything the site reads **without anyone
uploading it**: the magazines' stories and documents, podcasts, YouTube, Instagram, the stores, the
daily quotes, the editorial themes, the weekly open meetings, the record-your-story phone lines and the
intergroups' meeting lists. It also covers three things the site works out from your settings: the
committee meeting, announced price changes, and where a magazine writer is from — and, briefly, the Texas
writers archive, which joins two exports of the magazines' online archives with the stories the site captures
([3.16](#316-the-texas-writers-archive-contentarchive)).

Files you put on Google Drive are a different subject: see [The Drive panel folder](drive-panel-folder.md).

**Contents**

1. [What this is](#1-what-this-is)
2. [Quick start](#2-quick-start)
3. [Full reference, source by source](#3-full-reference-source-by-source)
   - [3.0 All sources at a glance](#30-all-sources-at-a-glance)
   - [3.1 Magazine stories and issues](#31-magazine-stories-and-issues)
   - [3.2 Where a writer is from (the spotlight)](#32-where-a-writer-is-from-the-spotlight)
   - [3.3 The Document Library (the crawler)](#33-the-document-library-the-crawler)
   - [3.4 Podcasts](#34-podcasts)
   - [3.5 YouTube videos](#35-youtube-videos)
   - [3.6 Instagram posts, and posts you add by hand](#36-instagram-posts-and-posts-you-add-by-hand)
   - [3.7 Shop: Book of the Month, prices, specialty items, books](#37-shop-book-of-the-month-prices-specialty-items-books)
   - [3.8 Announce new prices](#38-announce-new-prices)
   - [3.9 Daily quotes](#39-daily-quotes)
   - [3.10 Editorial themes and deadlines](#310-editorial-themes-and-deadlines)
   - [3.11 Weekly open meetings](#311-weekly-open-meetings)
   - [3.12 Record your story by phone](#312-record-your-story-by-phone)
   - [3.13 Grapevine meetings from the intergroup lists](#313-grapevine-meetings-from-the-intergroup-lists)
   - [3.14 The committee meeting](#314-the-committee-meeting)
   - [3.15 GV/LV event calendars](#315-gvlv-event-calendars)
   - [3.15b The Area's e-mails](#315b-the-areas-e-mails-since-december-2026)
   - [3.15c The committee's e-mails](#315c-the-committees-e-mails-since-december-2026)
   - [3.16 The Texas writers archive (content/archive)](#316-the-texas-writers-archive-contentarchive)
   - [3.17 Safety nets: a bad day at a source](#317-safety-nets-a-bad-day-at-a-source)
4. [What happens next (which run, how long)](#4-what-happens-next-which-run-how-long)
5. [Where it shows on the website](#5-where-it-shows-on-the-website)
6. [Going further: change the code](#6-going-further-change-the-code)
7. [Troubleshooting](#7-troubleshooting)
8. [Good practice and AA principles](#8-good-practice-and-aa-principles)
9. [See also](#9-see-also)

> **Addresses in this guide are written short.** `/read/` means
> `https://grapevine.neta65.org/read/`, and `/es/read/` is the same page in Spanish.

---

## 1. What this is

Every day a robot — the **Website update** workflow on GitHub Actions — reads the official
Grapevine and La Viña websites, their stores, the podcast feeds, YouTube, Instagram and eight
intergroup meeting lists. It saves what it found in the repository and rebuilds the website. Nobody
uploads anything for these sources.

Your part is small and optional: a few settings in [`config/site.yml`](../config/site.yml), a list of
extra Instagram posts in [`content/instagram.yml`](../content/instagram.yml), and fixes for machine
translations in [`data/translations/overrides.yml`](../data/translations/overrides.yml).

**Where it shows:** almost everywhere — Read, Documents, Listen, Watch, Instagram, Shop, Share your story
(`/contribute/`), Meetings, Events, the home page, What's New and the RSS feed, the monthly toolkit, the
monthly digest e-mail, search, the booth display on the About page, and the health page `/status/`. Section
[5](#5-where-it-shows-on-the-website) has the full page-by-page list.

---

## 2. Quick start

Most days there is **nothing to do**. When you want to check or change something:

1. **Check that it works.** Open `/status/`. Each source has a row with a badge: **OK**, **On hold** (it
   suddenly found far fewer items; the missing ones stay until an update at least 12 hours later confirms it,
   [3.17](#317-safety-nets-a-bad-day-at-a-source)), **Delayed** (it worked, but not in the last 3 days),
   **Failed** (the last try failed; everything found before stays on the site) or **Not run yet**. The card at the
   top counts only the sources that are **OK** as up to date: with one Delayed or On hold (and none Failed) it shows
   a clock and "N/18 sources delayed or on hold" instead. The page checks again in your browser, so a copy opened days
   later (the updates stopped, or a saved or offline copy) shows **Delayed** and the clock by itself.
2. **Find the source** in the table in [3.0](#30-all-sources-at-a-glance). It names the setting that
   controls it.
3. **Edit on GitHub.** Open the file on github.com, click the pencil, change the value, click
   **Commit changes**. The MKP715 GitHub login on the owner's PC can do this (it has write access).
   Only *secrets* and repository *settings* need the **NETA65** admin account.
4. **Wait for the right run.** Most changes are on the site about 3 minutes after you save (the quick run your
   save starts publishes without testing again — your settings are not code — and the *Code check* tests your file
   meanwhile; allow up to 10 more minutes before every visitor sees it): that run also runs the sources whose own
   settings you changed. Changes to the magazine stories, the shop and
   the document search wait for the next **full update** (lately it starts about 9:30 AM–1:30 PM Central).
   The table in [4](#4-what-happens-next-which-run-how-long) says which. Don't want to wait? **Actions → Website
   update → Run workflow**, leave every box empty, click the green **Run workflow** (usually 12 to 25 minutes; at
   the very most a little over 2 hours, when the document search and translation use their whole time).
5. **A title is translated badly?** Add the exact original text and your translation to
   `data/translations/overrides.yml` (see [Translations](translations.md)). It shows after the quick
   rebuild that saving the file starts.

**Example — add an Instagram post the robot missed.** In `content/instagram.yml`, replace `posts: []` with:

```yaml
posts:
  - url: https://www.instagram.com/p/ABCdef12345/
    account: lv          # gv = AA Grapevine, lv = La Viña
```

What happens: saving the file starts a quick run that also reads Instagram, so a few minutes later the post is
on `/instagram/` and `/es/instagram/` (La Viña column). Its picture and caption come from the accounts' pages
when the post is among their newest; otherwise the next **full** update looks the post up and fills them in.
Details in [3.6](#36-instagram-posts-and-posts-you-add-by-hand).

---

## 3. Full reference, source by source

### 3.0 All sources at a glance

"Full" = only the full update reads it (every night) — and, for the sources marked "+ push", also the quick
run of a save that changed what that source reads (its settings, or `content/instagram.yml`). "Every run" =
also the quick rebuild after you save a file, the midday and evening refreshes and the morning refresh. Section
[4](#4-what-happens-next-which-run-how-long) explains the runs.

| Source (code) | What the robot reads | Your settings | Read in | Main pages | Row on `/status/` |
|---|---|---|---|---|---|
| Magazine stories (`articles.py`) | Each magazine's current-issue page, its archive, each story page once | `sources.grapevine.magazine_hub`, `sources.lavina.magazine_hub` | Full; morning of the 1st (current-issue pages only) | `/read/`, home, `/published/` | Grapevine & La Viña articles |
| Writer's place (`geo.py`) | Nothing online: the place in each byline | `spotlight:` | Every build | `/published/`, `/read/`, `/contribute/` | — |
| Document Library (`crawl.py`) | Both magazine sites page by page; every official document | `sources.crawler`, `library.official_hosts` | Full only, up to 40 minutes a day | `/documents/`, `/shop/`, `/gvr/` | Document library |
| Podcasts (`podcasts.py`) | Each show's RSS feed | `sources.podcasts` | Every run | `/listen/`, home | Podcasts |
| YouTube (`youtube.py`) | The channel's feeds (no key) | `sources.youtube.channels`; `site.watch`, `site.listen`, `site.about_videos` | Full + push | `/watch/`, home, `/about/#videos`, `/gvr/#ideas` | YouTube |
| Instagram (`instagram.py`) | The two accounts' public embed pages (or the official API) + your list | `sources.instagram`, `content/instagram.yml` | Full + push | `/instagram/` | Instagram |
| Shop (`shop.py`) | Book of the Month pages, subscription listings, specialty items, the books listings | `sources.<pub>.botm`, `subscriptions`, `subscription_regions`, `specialty`, `specialty_skip`, `books`, `book_titles`, `book_art` | Full; morning of the 1st and 15th; specialty items weekly | `/shop/`, home teaser, `/games/missing-titles/` | Book of the Month, prices, books & specialty items |
| Price changes (`price_changes.py`) | Nothing online: your `price_changes:` block | `price_changes:` | Every build | `/shop/#price-changes` | — (mistakes show as a *Settings problem* in the run summary) |
| Daily quote (`quote.py`) | The two magazines' home pages | `sources.<pub>.quote_page`, `site.morning_goal` | Every run (in the morning refresh, right after Drive and the bulletin) | home quote card | Daily quote |
| Editorial themes (`editorial.py`) | Grapevine's editorial calendar and suggested topics, La Viña's suggested topics and yearly themes document | `sources.grapevine.contribute`, `sources.lavina.contribute`, `themes_page`, `themes_link` | Full + push | `/contribute/#deadlines`, home | Editorial themes & deadlines |
| Weekly open meetings (`weekly_open.py`) | Grapevine's Weekly Open page; La Viña's from your settings | `sources.grapevine.weekly_open`, `grapevine_weekly_open:`, `lavina_weekly_open:` | Full + push | `/meetings/#weekly-open`, `/events/#ev-weekly` | Grapevine Weekly Open meeting |
| Record your story (`audio_project.py`) | Grapevine's audio portal, La Viña's *Graba tu historia* pages | `sources.grapevine.audio_project`, `sources.lavina.record_*` | Full + push | `/contribute/#record` | Record your story by phone (Grapevine & La Viña) |
| Grapevine meetings (`meetings.py`) | 8 intergroup / central office meeting lists | `meetings:` (and `spotlight.neta65_counties`, `data/geo/texas_places.json` for "our Area") | Full + push | `/meetings/#grapevine-meetings` | Grapevine meetings (our Area and nearby) |
| Committee meeting (`meeting.py`) | Nothing online: your `meeting:` block | `meeting:` | Every build | `/meetings/#committee-meeting`, home, `/events/` | — (a wrong skip date shows as a *Settings problem* in the run summary) |
| GV/LV event calendars (`events_external.py`) | The magazines' shared event calendar | — (only the sites' `base` addresses) | Full + push | `/events/` | GV/LV event calendars |
| The Area's e-mails (`area_emails.py`) | NETA 65's Mailchimp archive page (one request) | `sources.area_emails` | Full, midday and evening refreshes; push | `/bulletin/#area-emails`, `/whats-new/` and the RSS feeds (since round 51) | The Area's e-mails (NETA 65's Mailchimp archive) |
| The committee's e-mails (`group_emails.py`) | The public page of our own Google Group (one request) | `links.google_group`, `sources.group_emails` | Full, midday and evening refreshes; push | `/bulletin/#committee-emails`, `/whats-new/` and the RSS feeds | The committee's e-mails (Google Group) |
| Texas writers archive (`writers_archive.py`) | Nothing online: the two archive files in `content/archive/` | the files; `writers_archive.min_rows_ratio`; `spotlight.neta65_counties` | Every run | `/published/#archive`, search | Texas writers archive (content/archive) |

All code is in [`scripts/sync/`](../scripts/sync/). Each module's opening comment (its *docstring*) is
the detailed technical reference, and every module can be tried without writing its data file
(`data/raw/<source>.json`): `python -m scripts.sync.<name> --dry-run`. (A few modules, such as the shop
and the magazine stories, may still save new pictures under `src/assets/cache/` during a dry run.)

The pictures the robot keeps in `src/assets/cache/ig/`, `articles/`, `shop/` and `pod/` are at most
480 px wide. Next to each one it also keeps a small copy, `<name>.sm.webp` (256 px wide), which the pages
use wherever they show that picture 128 px wide or less: What's New's list, and on the home page, /read/ and
/shop/ the small magazine, book and podcast pictures (the `cmListThumb` filter). The copy is made with the picture, or later from the saved file (no download), and
it is deleted along with its picture.

---

### 3.1 Magazine stories and issues

**What it reads** (politely: both sites ask for 5 seconds between requests).

- **The current-issue page** of each magazine: Grapevine `https://www.aagrapevine.org/magazine`
  (monthly) and La Viña `https://www.aalavina.org/la-revista` (every two months). From it: each
  story's title, byline ("By: Jake B. | Cheyenne, Wyoming"), the publisher's public teaser and card
  picture, and the issue's label, theme, blurb and cover. If that page shows no stories, the robot
  tries the home page (and `/revista-2` for La Viña).
- **The archive lists** (`/archive?page=N`, `/archivo?page=N`), back about 120 days, so the
  published-writers spotlight also has the issues before the current one. The archive also shows the **next**
  issue's stories days before the current-issue page lists that issue (Grapevine's January 2027 from December 7–8,
  2026, while the current-issue page still showed December). Since round 49 such an issue — at most two issues past
  the current one — gets a record of its own, only so that its cover is read at once (below); its stories are not
  "news" until the current-issue page lists the issue, and that day the record becomes an ordinary one, cover kept.
- **Each story page once** (up to 40 a run): the issue / topic / section line, author, subtitle,
  whether the story is free to read or for subscribers, and an "Online Exclusive" mark. A missing
  detail is asked again at most 3 times, a week apart.
- **The front cover**, from the editor's letter ("Letter from the Editor" / "Carta de Bienvenida"):
  it is the only page either magazine shows the portrait cover on (the current-issue page has only a
  wide banner picture, and the issue's own page needs a log-in). So when an issue has no cover yet —
  the current one, or (since round 49) a newer one the archive already shows —, its letter is read first,
  before the 40 story pages — the cover is on the site the same night the new issue goes up. (Until round 49
  only the current-issue page's issue was read, so in December 2026 `/read/` showed "Current issue January
  2027" over the drawn cover for days.) Since round 49 the address of the publisher's full-size picture is
  kept too, for the GitHub issue *"A magazine cover is missing"*
  ([Automation and troubleshooting §8.6](automation-and-troubleshooting.md#86-a-magazine-cover-is-missing)).
  A copy at most 480 px wide is kept in `src/assets/cache/articles/` (with its
  256 px `.sm.webp` copy, as described above), and only a
  picture taller than wide counts: the banner is never shown as a cover. A letter that shows no such
  picture yet (or only a banner) is asked again the next day, at most 7 times, and its picture is
  downloaded afresh each time. Until there is a cover, `/read/` shows
  a drawn one (the magazine's name over grapes) and the home page its grapes.
- It **never stores the story's text** (copyright): only the title, the publisher's teaser, the byline
  and the link back to the official page.

**Settings** in `config/site.yml`. No key or secret is needed.

```yaml
sources:
  grapevine:
    base: "https://www.aagrapevine.org"
    magazine_hub: "/magazine"        # the current-issue page
  lavina:
    base: "https://www.aalavina.org"
    magazine_hub: "/la-revista"
```

**How often.** The full daily update. On the 1st of the month the morning refresh also reads the two
current-issue pages (not the story pages, not the archive), so the new issue is on the site early; the
full run fills in the details later that day.

**A real story** (from `data/raw/articles.json`, October 2026):

| Field | Value |
|---|---|
| id | `gv:2026-10:standing-sunlight` (magazine : issue : the address's last part) |
| title | Standing in the Sunlight |
| summary (the editor's subtitle) | For everything—the good, the bad, the ugly—she is grateful |
| author · place | Meghan R. · Glenmont, N.Y. |
| issue | October 2026, theme "Loneliness" |
| free to read / online exclusive | no (a subscriber story) / yes |
| date | 2026-10-01 |

**How a byline is read** (checked with the module's own `parse_byline`):

| Byline on the magazine's page | Author | Place |
|---|---|---|
| `By: Jake B. \| Cheyenne, Wyoming` | Jake B. | Cheyenne, Wyoming |
| `Por: Victor R. \| Grand Prairie, Texas` | Victor R. | Grand Prairie, Texas |
| `By: Anonymous` | Anonymous | (none) |
| `By: Ann K. \| Tyler \| Texas` | Ann K. | Tyler, Texas |

**How a story's issue is found** from its address (`issue_from_url`):
`…/magazine/2026/oct/hand-hand` → Grapevine, October 2026;
`…/revista/septiembre-octubre-2026/la-llamada` → La Viña, issue key `2026-09`, shown as
"Septiembre / Octubre 2026"; since January–February 2027 La Viña glues the two months together,
`…/revista/enerofebrero-2027/carta-de-bienvenida` → La Viña, issue key `2027-01` (read only when the word is two
full month names, the second the month after the first; round 49); a store address → no issue (not a story).
The address is often the only clue: an issue that is not out yet prints no issue name at all, neither in the
archive (" |  Nuevos") nor on its pages (" | Nuevos | En cada edición"). If the archive lists stories but no
address names an issue the robot can read, the run says so instead of "lists no stories": *"lv: the archive page
lists 10 stories but no issue can be read from their address (e.g. /revista/…) — the address format changed?"*
(La Viña's glued addresses showed as "page 0: no stories found" from December 9, 2026 until round 49).

**Dates.** A story is dated the 1st of its issue month. Magazines go online *before* the cover month
(October is online in mid-September); while the issue date is still in the future, the story is dated
the day the robot first saw it, as a Central-time day (since October 2026; before, a story first seen after
about 7 PM Central got the next day).

**Where it shows**

- `/read/` · `/es/read/` — the current issue of each magazine and the archive (older issues load from
  `/read-archive.json`). La Viña comes first on the Spanish page.
- Home page — *From the magazines*: the latest issue of each, three stories each (since November 2026; five
  before), plus "this month in the Shop". While a brand-new issue has fewer than two stories (its record came
  before its stories), its column keeps the new issue's name, theme, cover and link and fills its rows with the
  newest stories of earlier issues, each saying which one ("From the November–December 2026 issue").
- The front covers: `/read/`, the home page, `/shop/`, the month's toolkit pages (`/monthly/2026-11/`) and
  the monthly e-mail. Not the Photos page: its **Magazine covers** come from the committee's own Drive folders,
  which the robot only reads. Since round 49 a new issue whose cover is not there yet (or whose cover the site
  could not read) opens the GitHub issue *"A magazine cover is missing"*, naming the exact file and folder; it
  closes by itself ([Automation and troubleshooting §8.6](automation-and-troubleshooting.md#86-a-magazine-cover-is-missing)).
- *Published writers*, `/published/` · `/es/published/` (see [3.2](#32-where-a-writer-is-from-the-spotlight)); since November 2026
  the home page only links it, from *More on this site*.
- The Texas writers archive, `/published/#archive`: every captured story by a writer from Texas, **of any age**.
  `data/raw/articles.json` keeps every story it ever found — nothing is removed by age; a story the magazine took
  down is only marked "gone" and left out of the pages — so each new Texas story joins the archive by itself,
  after the archive files' date ([3.16](#316-the-texas-writers-archive-contentarchive)).
- `/monthly/` (themes and story counts), the GV/LV report `/monthly/#report`, `/digest/` and the
  monthly e-mail.
- What's New `/whats-new/` and the RSS feeds `/feed.xml` · `/es/feed.xml` — new issues only. Older
  issues found only in the archive ("back catalog") are real stories on `/read/` but never "news". So are the
  next issue's stories while only the archive shows them: they become news the day the current-issue page lists
  the issue.
- Search `/search/`: a story also matches its writer and hometown.
- A **New** badge for 14 days.

#### Change it, hide it

- **The magazine moved its current-issue page:** change `magazine_hub`. Write only the path, starting
  with `/` (for example `/magazine`): the code and the `/read/` page add it to `base`, so a full address
  here would make a broken link. If the magazine moves to another web address altogether, change `base`.
  It takes effect at the next full run.
- **A title or subtitle is badly translated:** add it to `data/translations/overrides.yml`, for example
  `"Standing in the Sunlight": { es: "De pie bajo la luz del sol" }`.
- **Hide one story:** there is no setting. It takes a small code change, see
  [6.2](#62-hide-one-item-everywhere).
- **Add a story by hand:** not possible; the list is exactly what the magazines publish.

**Code pointers.** [`scripts/sync/articles.py`](../scripts/sync/articles.py): `parse_hub` (the
current-issue cards), `parse_archive`, `parse_article` (a story page), `build_item` (the saved item and
its `extra` fields). Display: [`eleventy/filters/read.js`](../eleventy/filters/read.js) → `articleView`,
and [`src/pages/read.njk`](../src/pages/read.njk) → macro `articleRow`. Home:
`eleventy/filters/home.js` → `homeLatestIssue`. Tests: `tests/test_spotlight.py`,
`tests/test_sync_pipeline.py`.

---

### 3.2 Where a writer is from (the spotlight)

**What it does.** No internet. [`scripts/sync/geo.py`](../scripts/sync/geo.py) → `classify_location`
reads the place in each byline and decides its **scope**: `neta65` (in an Area 65 county), `texas`
(elsewhere in Texas), `other`, or `unknown` (no place given). Cities are matched to their counties with
`data/geo/texas_places.json` (the U.S. Census place-by-county table) and your county list. A city that
spans several counties counts as Area 65 when **any** of them is on the list.

**Settings:**

```yaml
spotlight:
  home_days: 60              # home page: stories of the last 60 days
  list_days: [60, 90]        # the choices on /published/ (the first is the default)
  default_scope: "neta65"    # /published/ opens on: neta65 | texas | all
  neta65_counties:           # the Area 65 counties (from the official NETA 65 district map)
    - Dallas
    - Tarrant
    - Smith
    # … the whole list is in config/site.yml
```

Odd values fall back quietly: a number of days outside 1–366 is ignored (60, and 60 / 90), and a
`default_scope` other than `neta65`, `texas` or `all` becomes `neta65`.

**Examples** (checked with `classify_location`):

| Place in the byline | Scope | Why |
|---|---|---|
| `Grand Prairie, Texas` | neta65 | Dallas, Ellis and Tarrant counties |
| `Rowlett, TX 75088` | neta65 | Dallas / Rockwall; the ZIP code is ignored |
| `Tyler area, Texas` | neta65 | "area" is dropped → Tyler, Smith County |
| `Oak Cliff, Texas` | neta65 | a known Dallas neighborhood |
| `West, TX` | neta65 | the town of West, McLennan County |
| `Houston County, Texas` | neta65 | read as the county, which is in Area 65 |
| `Houston, Texas` | texas | Harris County, not Area 65 |
| `Austin, Texas` | texas | Travis County |
| `West Texas` | texas | a region, not a town |
| `Southeastern Texas` | texas | the region Southeast Texas, also when written as an adjective (never a town "Southeastern"); other compass words in a town's place ("Deep East Texas") stay as printed, with no town |
| `Dallas` (no state) | neta65 | on the short list of unmistakable bare city names |
| `Paris` (no state) | other | a bare "Paris" is too likely to mean France — on purpose |
| `Cheyenne, Wyoming` / `Glenmont, N.Y.` | other | another state |
| `Monterrey, N.L.` (a La Viña byline) | other | Nuevo León, Mexico |
| (no place) | unknown | |

**Where it shows.** `/published/` · `/es/published/` (Area 65 writers first, then the rest of Texas; 60 or 90
days, opening on the last 60 — `home_days`, the window of the home page's *Published writers* section until
November 2026; Area 65 / Texas / everywhere), `/read/`, `/contribute/`, `/digest/` and the monthly e-mail. The Texas writers archive below the recent stories reads the
same counties, for the places of its old bylines too (with a few extra rules for typos and small places,
`geo.classify_writer`: [Writers archive §7](writers-archive.md#7-how-area-65-is-decided)). The Meetings page uses
the same county list for its "Our Area" group ([3.13](#313-grapevine-meetings-from-the-intergroup-lists)).

#### Change it

- **Add or remove an Area 65 county:** edit `spotlight.neta65_counties`. The spotlight and the Texas writers
  archive follow at the quick rebuild after you save; that run also reads the meeting lists again, so the
  Meetings page's "Our Area" follows too.
- **A writer's city without a state is not recognized** (for example "Paris" or "Arlington"): that is
  deliberate. To add a bare city, edit `NETA65_BARE` (or `TEXAS_BARE`) in `geo.py` — read the module's
  opening comment first, it explains why each name was kept out.
- **A Dallas or Fort Worth neighborhood is not recognized:** add it to `NEIGHBORHOODS` in `geo.py`.

> Note: "In Every Issue" departments (Letter from the Editor, Dear Grapevine, Cartas del lector …) are
> never spotlight writers: they have no single writer.

**Code pointers.** `geo.py` → `classify_location`, `NETA65_BARE`, `TEXAS_BARE`, `NEIGHBORHOODS`;
`scripts/sync/build_data.py` → `enrich_articles`, `spotlight_settings`, `plan_spotlight`. Test:
`tests/test_spotlight.py`.

---

### 3.3 The Document Library (the crawler)

**What it reads.** [`scripts/sync/crawl.py`](../scripts/sync/crawl.py) walks www.aagrapevine.org and
www.aalavina.org page by page: 5 seconds between pages, robots.txt obeyed, in a 40-minute box each
day, and it carries on the next day where it stopped (`data/state/crawl-state.json`). Pages are taken
in this order: the daily "hub" pages (resource pages, home pages, news: `HUB_PATHS` and `KIT_PAGES` in
`crawl_rules.py`), pages never visited (and pages waiting for a second 404, below), pages the sitemap says
changed, new event pages, then pages not visited for `recheck_days`.

About 30 % of the time goes to documents: each new one is downloaded once for its page count, title,
language and a small picture of page 1. Since October 2026 each document is read in a separate process
(`python -m scripts.sync.crawl_pdf --analyze`) with a time limit of 60 seconds (`PARSE_TIMEOUT_S`) and, on
GitHub's Linux computers, 2 GB of memory (`PARSE_MEMORY_MB`): a file that crashes or hangs the reader is skipped
for 2, 4, 8, 16, then 30 days, and the run goes on. Since round 39 the download itself is on record first too, and
its time limit (up to 2 minutes) is checked after every small read (8 KB, `read_chunks` in `crawl_pdf.py`), so a
server that sends a byte now and then cannot hold the run past it; a page's own text must come in within 60
seconds (`PAGE_MAX_SECONDS`), else the page is tried again later. The robot never visits login, cart, search, paywalled story or
podcast pages, never reads a document's author metadata (anonymity), and records a document **only when
the file itself is on an official host**.

**A document's date** is the day of its file's `Last-Modified` (or, for a new file, the day it was first seen), as
a Central-time day: a file uploaded on the evening of the 31st into that month's folder is dated the 31st, not
the 1st of the next month. A file in a month folder of the site (`/files/2026-10/…`) takes that day when it belongs
to the folder: a day of that month, or the 1st or 2nd of the next (a server whose clock is west of Central files a
late-evening upload under the earlier month; `MONTH_FOLDER_SPILL_DAYS`). Since round 39 this also holds for a new
file without a `Last-Modified` (the day it was first seen) and for a `Last-Modified` on the 1st of the next month.
A later day is a later change of the file, and a file seen only in the site's first crawl tells nothing about its
age: both are dated the folder's first day (the 2020-01 files changed in March 2020 stay "January 1, 2020").

**Settings:**

```yaml
sources:
  crawler:
    hosts: ["www.aagrapevine.org", "www.aalavina.org"]    # see the note below
    user_agent: "NETA65-GrapevineCommitteeBot/2.0 (+https://github.com/NETA65/aagrapevine)"
    minutes_per_run: 40      # 0 = pause the document search (everything else keeps updating)
    recheck_days: 21         # look at a known page again after this many days
    pdf_details_per_run: 40  # new documents downloaded per run
    pdf_max_mb: 60           # bigger files are not downloaded (the monthly GV News is ~43 MB)
library:
  official_hosts:            # a document is kept only when its FILE is on one of these
    - aagrapevine.org
    - aalavina.org
    - aa.org
    - aaws.widen.net         # AA World Services' asset library
```

> Note: `sources.crawler.hosts` is **not** the list of sites the crawler visits — that list is in the
> code (`DRUPAL_HOSTS` in [`crawl_rules.py`](../scripts/sync/crawl_rules.py)). `hosts` is only used by
> the weekly podcast feed discovery. If the other keys are missing, the code uses 40 minutes,
> 25 documents, 21 days and 20 MB.

**Each document once.** Before the site files are written,
[`pdf_curate.py`](../scripts/sync/pdf_curate.py) keeps official hosts only, merges copies of one file,
drops older versions of the same document, and joins English / Spanish / French editions into one card
with language links. On October 2, 2026: 142 documents recorded → 92 entries on the Documents page, 20 of them with language
versions.

**How a document's title is chosen** (the first that works): an event link with a role ("Registration
form") → the link text (but never "Download", "Aquí", "1.2 MB" …) → the picture's alt text → the
document's own title (unless the file name is more specific) → the event's name → the linking page's
title → the heading on page 1 (only when the file name says little) → the tidied file name. An entry in
`TITLE_OVERRIDES` beats all of them.

| What the crawler sees (checked with `crawl_rules.py`) | Title |
|---|---|
| file `revSubscription-Order-Form_v52424.pdf`, nothing better | Subscription Order Form (upload month 2026-02, from the address) |
| file `GV_Catalog_2026-final%20(1).pdf` | GV Catalog 2026 final |
| link text `Download` / `Descargar aquí` / `1.2 MB` | rejected, the next rule is tried |
| link text `Download App Poster` | App Poster |
| link text `Learn How It Works Here` | How It Works |

**How its type is chosen.** A document on a kit page wins (`/gvr-resources` → GVR kit, La Viña's
`/recursos` → RLV kit). A document linked only from event pages is a **flyer**. Otherwise the first
matching row of the keyword table `DOC_TYPE_RULES` decides (postcard, order form, news, catalog,
workbook, guidelines, service, flyer, literature), else **other**.

| Found on / link text | Type |
|---|---|
| `/gvr-resources`, "GVR Handbook" | gvr (tag: service) |
| only `/get-involved/events/2026-10-03/roundup` | flyer (tag: event) |
| `/news-release` | news |
| `/catalog`, "2026 Catalog" | catalog |
| "Subscription Order Form" | order-form |
| nothing matching | other |
| a file on `www.aawv.org` (not an official host) | never recorded |

A real entry: **GV News October 2026** — 4 pages, 43 MB, found on the GVR Resources page, so it is in
the GVR kit, tagged *news*, with a page-1 picture in `src/assets/cache/pdf/`.

**How often.** Full daily update only (time-boxed). The first full pass finished in September 2026
(3,434 pages). Progress is on the **PDF crawl** line of each run summary, never on the public pages.

**On a bad day at the magazine sites** (since October 2026; details in
[3.17](#317-safety-nets-a-bad-day-at-a-source)):

- A hub or kit page is due **every day, whatever it last answered**; one that fails is tried again at every run
  (after 12 hours, `HUB_RETRY_H`), never pushed days away. While one fails, the run summary's *Notes* say "N main
  page(s) of the magazine sites did not load: aagrapevine.org/gvr-resources (404 since 2026-10-06) — checked again
  every day" (`data/raw/pdfs.json` → `hub_problems`).
- **One 404 no longer re-files a kit.** A page that answered before keeps its document links through a first
  404/410; they are dropped only after a second one at least 24 hours later (`GONE_CONFIRM_H`). (Tried on the real
  state: one 404 from `/gvr-resources` used to re-file all 49 GVR kit documents and orphan 46 of them.)
- **One page without its document list does not re-file a kit either** (since round 39). A hub or kit page that
  linked 5 or more documents (`SHRINK_MIN_PDFS`) and suddenly answers with fewer than half of them — a page
  served half-built during a site deploy, or such a copy another module read earlier in the run — keeps its list
  until a second such answer at least 24 hours later; a normal answer in between ends it. New documents on the
  short page are still recorded. The run's *Notes* say "1 main page(s) of the magazine sites answered with far
  fewer documents than before: aagrapevine.org/gvr-resources (0 of 49) — their documents stay filed until a second
  check a day later". A real redesign that drops most documents shows one day later.
- **Another site that does not answer** (aa.org, aaws.widen.net) is asked a second time; only a second miss counts
  as down for the run, and its other documents simply wait for the next run, with no strike. A document whose
  host has not answered for 4+ tries over 30+ days is still retired, as before.
- **robots.txt** that answers with an error (5xx, 429) or not at all closes that site for 10 minutes, as the
  robots.txt standard (RFC 9309) asks; the magazine sites' pages and documents are then left untouched for the
  next run (*Notes*: "robots.txt of www.aagrapevine.org did not answer properly (HTTP 503): its pages were left
  for the next run"). A document robots.txt forbids is never "unreachable": it keeps its last known size and date
  and is asked again after 30 days.
- **Housekeeping:** each run forgets junk addresses and pages gone (404/410/400) for 90 days (`PRUNE_GONE_DAYS`)
  that are not in the sitemap and that no page linked meanwhile. Hubs are never forgotten. (On the state of
  6 October 2026 the first such run forgets 18 pages, all junk addresses such as `/site-search`.)
- **New pages found through links** stop at 4,000 pages known only through a link (`MAX_LINK_PAGES`; the
  sitemap's own ~3,100 pages never count, since round 39) or 20,000 pages in all (`MAX_KNOWN_PAGES`), so a site
  that suddenly links thousands of addresses cannot fill the state file. Today (November 2026): 350 such pages,
  3,448 in all. If a cap is ever reached, the run's *Notes* say "link discovery stopped at its cap …"; the
  sitemap's pages are still crawled.

The run's log (step *Sync sources and translate*) sums this up in the crawl's lines `pages pruned`, `first 404s
(links kept)`, `PDF checks left for the next run` and `PDF reader failures`.

**Where it shows.** The Documents page, `/documents/` · `/es/documents/` (the official half of it: the committee's
own Drive files are listed beside them — 30 cards, the rest load from `/library-index.json`, whose name stayed (asked
for by its content version, `?v=`, since round 41b: a list older than the page is shown only when the page's own cannot
be had, with a line that says so; one from before lists had a version, never);
filters by source, type, format, language, year, panel and "Only new"; collections: GVR kit, RLV kit, catalogs,
flyers, news, committee reports; the old `/library/` address forwards there), `/shop/#catalogs` and the order forms,
`/gvr/`, the writer kit on `/contribute/`, `/monthly/`, the GV/LV report, What's New and the RSS feed
(dated documents only), `/digest/`, search. Visitors always read "document", never "PDF".

#### Change it, hide it

| You want to … | Do this | Takes effect |
|---|---|---|
| Pause the document search | `minutes_per_run: 0` | next full run |
| Catch up after a long pause | **Actions → Website update → Run workflow**, `crawl_minutes` = `300` — start it in the morning, it runs up to 6 hours | that run |
| Allow bigger files | raise `pdf_max_mb`; files skipped as "too large" are retried by themselves | next full run |
| Fix a document's Spanish (or English) title | `data/translations/overrides.yml`, e.g. `"GV News October 2026": { es: "GV News, octubre de 2026" }` (in October 2026 the machine gave "Noticias GV octubre de 2026") | quick rebuild after saving |
| Fix a wrong title in both languages | add `"<exact file name>": "<title>"` to `TITLE_OVERRIDES` in `crawl_rules.py` (code) | next full run |
| Hide every document of one site | remove that host from `library.official_hosts` | quick rebuild after saving |
| Hide one document | code change, see [6.2](#62-hide-one-item-everywhere) | next build |
| Check a page every day | add its path to `HUB_PATHS` in `crawl_rules.py` | next full run |
| A hub or kit page moved (*Notes*: "… main page(s) of the magazine sites did not load …" for days) | put the new path in `HUB_PATHS` / `KIT_PAGES` in `crawl_rules.py` (code) | next full run |
| Never visit a part of a site | add a pattern to `SKIP_PATH_PATTERNS` in `crawl_rules.py` | next full run |

A real `TITLE_OVERRIDES` line (the file name exactly as in the address, decoded):

```python
TITLE_OVERRIDES: dict[str, str] = {
    "GV__Survey_Letter.pdf": "Letter about the Grapevine and La Viña Apps Survey",
    # … add yours here
}
```

> Good to know: a document is called "gone" only after two failed checks at least 24 hours apart; a
> document no page links any more is kept but sorted last on `/documents/`.

**Code pointers.** The tables at the top of `crawl_rules.py` (`HUB_PATHS`, `TITLE_OVERRIDES`,
`KIT_PAGES`, `SKIP_PATH_PATTERNS`, `GENERIC_LINK_TEXT`, `DOC_TYPE_RULES`) and its functions
`choose_title`, `classify`; `crawl.py` → `build_item`; `pdf_curate.py` → `official_only`, `curate`;
display `eleventy/filters/library.js` → `libraryDocs`. Tests: `tests/test_library_curation.py`,
`tests/test_crawl_media.py`, `tests/test_sync_pipeline.py`.

---

### 3.4 Podcasts

**What it reads.** Each show's public RSS feed — today three shows: **AA Grapevine's Podcast** (`gv`), the
**Grapevine Weekly Open AA Meeting** (`wo`: the recordings of AA Grapevine's weekly open meeting, Wednesdays, in
English) and La Viña's **Reunión abierta semanal de Alcohólicos Anónimos de La Viña** (`lvo`: the recordings of
La Viña's weekly open meeting, Thursdays, in Spanish — from November 2026, by La Viña Magazine; its YouTube copies
are on the same channel, see [3.5](#35-youtube-videos)). Once a week (in a full run) it also looks at
aagrapevine.org/podcasts and the La Viña home page for podcast feeds that are **not** in your settings.
It never adds them by itself: they are listed in the run summary under **New podcast feeds found**, with
the address ready to paste.

**Settings** — one block per show (the three of today; the order is the order on `/listen/`, and the first is Home's
featured show):

```yaml
sources:
  podcasts:
    - key: "gv"                      # short id: becomes the episode id (pod:gv:…) and its group
      name: "AA Grapevine's Podcast"
      feed: "https://feeds.captivate.fm/aa-grapevine/"
      apple: "https://podcasts.apple.com/us/podcast/aa-grapevines-podcast/id1591924167"
      spotify: "https://open.spotify.com/show/714djcL57SFf0Nzf40CL8Q"
      amazon: "https://music.amazon.com/podcasts/de231bfa-837b-4a27-a331-a927019cb5d7"
      web: "https://www.aagrapevine.org/podcasts"
    - key: "wo"
      name: "Grapevine Weekly Open AA Meeting"
      feed: "https://feeds.captivate.fm/grapevine-weekly-open/"
      weekly_open: "grapevine"         # it records the Grapevine Weekly Open (/meetings/#weekly-open)
      web: "https://www.aagrapevine.org/grapevine-weekly-open"
      # apple, spotify, amazon as above
    - key: "lvo"
      name: "Reunión abierta semanal de Alcohólicos Anónimos de La Viña"
      feed: "https://feeds.captivate.fm/reunin-abierta-semanal/"   # "reunin", as Captivate spells it
      lang: "es"                       # its feed says "en": this setting wins
      weekly_open: "lavina"            # it records La Viña's open meeting
      web: "https://www.aalavina.org/podcast"
      apple: "https://podcasts.apple.com/us/podcast/…/id6832543655"
      spotify: "https://open.spotify.com/show/5LFFf4NfjdZni1TJcG4jZC"
      # no amazon: not on Amazon Music (checked 2026-11-11)
```

| Key | Needed? | What it does |
|---|---|---|
| `key` | yes | a short id (letters); an entry without it is ignored. Never change it once episodes are on the site (each episode's address is `/listen/?ep=pod:<key>:…`). Don't use `wo`, `gv` or `lv` for a new show: `wo` is the Grapevine Weekly Open's, and `gv` / `lv` mean the two magazines elsewhere on the site |
| `feed` | yes | the show's RSS address; an entry without it is ignored |
| `name` | recommended | the show's name on the site (else the feed's own title) |
| `apple`, `spotify`, `amazon`, `web` | no | the show's links on `/listen/` (the weekly link check also tests `web`) |
| `lang` | no | the show's language, `"en"` or `"es"`: it wins over the feed's own `<language>` (La Viña's feed says `en`), so the show's description is translated from the right language, its name is marked as Spanish on the English pages, and it is the hint for each episode's language guess |
| `weekly_open` | no | `"grapevine"` or `"lavina"`: the show records that weekly open meeting (the `source` of its item in `data/site/weekly_open.json`). Its card on `/listen/` then says the meeting's own day ("Live on Zoom: Thursdays") and has **How to join** (→ `/meetings/#weekly-open`); its rows get the meeting's badge ("Grapevine Weekly Open" / "La Viña Open Meeting", also in the monthly e-mail); the meeting's card on `/meetings/` gets **Listen to past meetings** (→ `/listen/?show=<key>#episodes`); and an episode whose title is only the show's name is called by its meeting's date (below) |

**How often.** **Every run** — the full daily update, the midday and evening refreshes, the quick rebuild after you
save a file, and the morning refresh. A new show appears within minutes of saving.

**A real episode:** `pod:wo:7574d90d16ee` — "Grapevine Weekly Open AA Meeting, September 30, 2026
[Season 2, Episode 14]", 50 minutes, played from the show's own audio file, linked to its Captivate
page. Lengths are read in any common form: `1938`, `32:18` and `PT32M18S` are all 32 min 18 s;
`1:02:03` is 1 h 2 min 3 s. The site shows it as **Meeting of September 30, 2026** (/es/: *Reunión del 30 de
septiembre de 2026*), with the show's badge beside it.

**A weekly open meeting's titles.** La Viña's feed gives every episode the same title, the show's name and its
number ("Reunión abierta semanal de Alcohólicos Anónimos de La Viña [Temporada 1, episodio 1]"); the date is only in
the description ("…nuestra reunión abierta de AA en español del 5 de noviembre de 2026…"). For a `weekly_open` show
the sync stores each episode's meeting date (`extra.meeting_date`: the date in its title, else the date in its
description that says it is the meeting's — "del …", "held on …" —, never a later one such as the next meeting's)
and whether the title is only the show's name (`extra.generic_title` — also when its numbering is written without
brackets, "… - Temporada 1, episodio 2", or when several of the show's episodes share one title that is not quite
the show's name). The site then calls that episode **Meeting of
November 5, 2026** / *Reunión del 5 de noviembre de 2026* — on `/listen/`, Home, What's New, `/digest/` and in the
monthly e-mail; *La Viña Open Meeting, November 5, 2026* in the RSS feed and the search —; with no date found, the
title and its number ("…, episodio 2", in the e-mail too). A title of its own (a special) stays as it is. Home leaves
the date out of a row whose title already names it ("Meeting of …"), never out of one whose title does not.

**When one show's feed fails.** The other shows still update and the source stays **OK** on `/status/`, which names
the show that could not be read and when it was last read ("Not read in the last update: …"); the run summary lists
it under **Notes**, and the run page shows a warning. Its episodes stay on the site. A show never read yet (its
first read failed, so nothing of it is on the site) is "Not read yet: …" instead. If it keeps failing for 7 days
it is reported like a source that stopped updating, as "Podcasts — <show>", in the issue *A content source has
stopped updating* (which closes by itself once it answers again — not on a day when every show fails). Only every
show failing makes the source fail.

**Where it shows.** `/listen/` · `/es/listen/` (one group per show, in your settings' order; the newest
24 episodes are on the page, the rest load from `/episodes-index.json`; one shared player). Its **Latest episode** is
the newest one; among one day's episodes the one in the page's language comes first, then your settings' order —
so far AA Grapevine's Podcast and La Viña's open meeting both came out on Mondays (La Viña's first episode, at the
same time as AA Grapevine's; holiday weeks may differ), and on such a day `/listen/` features AA Grapevine's and
`/es/listen/` La Viña's (and the episode list is in that order too). Home
*Listen & Watch*: the **featured** episode is the newest episode of the **first** show in your list if
it is no more than 30 days older than the newest episode overall, otherwise the newest episode; then 3
more, with every show represented. What's New and the RSS feed (with the audio attached), `/digest/` and
the monthly e-mail (each weekly open meeting's episodes get their meeting's label), search. `/meetings/#weekly-open`:
each meeting's card links its show's episodes (**Listen to past meetings**). With shows in both languages, `/listen/`
gets language chips, a language label on every row in the other language and on every show card, and the note
"Each show is in its own language"; on Home an episode in the other language has the same label ("ES" / "EN"). The booth display (`/about/#booth`): the 6 newest episodes of AA Grapevine's podcast (never the weekly
open meetings' recordings), played from the podcast's host only while the booth's sound is on.

Since October 2026 **every episode has its own address**, `/listen/?ep=<id>` (for example
`/listen/?ep=pod:gv:c8fe55f36619`): it loads that episode into the player without playing it (one tap plays it),
scrolls to its row and marks it "From your link". Each row's **Share** button sends that address. In the search
and on What's New an episode opens the site's own player; the podcast host's page stays as a second, smaller link
("Episode page ↗"). The search engines still see one address, `/listen/`. Home's player and Listen share the
places saved on the device: an episode started on one goes on from the same point on the other, and Home offers
"Continue listening: &lt;title&gt; — 23 min left" with **Resume**.

#### Add a show, feature a show, remove a show

**Add a show.** Copy a block, paste it under the last one and change the values. A made-up example:

```yaml
    - key: "lvp"
      name: "Podcast de La Viña"
      feed: "https://feeds.example.org/podcast-de-la-vina/"   # the show's real RSS address
      lang: "es"
```

What happens: at the quick rebuild after saving, `/listen/` gets a new group, the newest episode can
appear on the home page, and new episodes go to What's New and the feed — and from then on every run reads it, so
each new episode is on the site at the next update (the quick refreshes run several times a day).
`/listen/` lays out its show cards by itself: two per row from 1024px, and with an odd number of shows the
first one across the whole first row.

**Feature a show on the home page:** put its block **first**. The order is also the order of the groups
on `/listen/`. It takes effect at the next run (any kind).

**Remove a show:** delete its block. No new episodes are read, and since round 39 the episodes already collected
leave the site at the next update too (`/listen/`, Home, What's New, search; they are marked `gone` in
`data/raw/podcasts.json`, and the run's `stats.retired_shows` counts them once). Put the block back and they return,
with their first day. A bad day of a feed still takes nothing away: only the settings decide.

> Note: **change a show's `key` only if you must** — it is in every episode's address (`/listen/?ep=pod:<key>:…`),
> so links shared before stop opening that episode. When the `feed` stays the same, the episodes move to the new
> key by themselves (`stats.renamed_shows`) and keep their first day, so nothing shows as new again.

**Translations.** Episode titles and summaries are machine-translated. A tail like
"[Season 2, Episode 14]" is translated on its own (by rule), so an override for the title *without* its
tail still works — and it fixes that same title wherever it appears, for example on the episode's
YouTube copy too. A show's description that carries its own translation in parentheses at its end (La Viña's:
"Cada semana grabamos … pódcast. (Each week we record … podcast.)") is shown in each language as its writer gave
it, without the other language's sentence, and needs no override.

**Code pointers.** [`scripts/sync/podcasts.py`](../scripts/sync/podcasts.py) → `build_items` (each
episode and its `extra`), `meeting_date`, `is_generic_title` / `shared_titles`, `show_meta` / `show_lang`,
`failed_show` (one show's health), `discover`; display [`eleventy/filters/media.js`](../eleventy/filters/media.js) → `showList`, `showMeeting`,
`titleOf`, `epCompact`, and `src/pages/listen.njk` → macro `epRow`; home `eleventy/filters/home.js` →
`homeEpisodes`; the e-mail `scripts/notify/send_digest.py` → `item_label`, `media_title`. Tests:
`tests/test_sync_pipeline.py`, `tests/test_r25_lavina_podcast.py` (on a saved copy of La Viña's real feed,
`tests/fixtures/podcasts/`).

---

### 3.5 YouTube videos

**What it reads** — no API key:

- Every full run: the channel's RSS feed, its automatic upload lists (long videos, Shorts, past live
  streams) and the feed of each public playlist — plus up to 60 single-video look-ups (exact date,
  length) with the free tool *yt-dlp*, in a 6-minute budget.
- Once a week: the complete video list with *yt-dlp*.
- A deleted or private video is confirmed only after a complete listing.
- YouTube often blocks *yt-dlp* from GitHub's computers. Then only the RSS feeds are read. That is a
  **Note** in the run summary (and on `/status/`), never a failure. Since October 2026 it is said plainly, once:
  "details stopped: YouTube answered with a bot check (“confirm you’re not a bot”) — nothing is wrong on our side;
  videos keep their last known details" (a rate limit: "… with a rate limit (too many requests) …"; the weekly full
  listing: "listing stopped: … the last good list is kept").

**Settings:**

```yaml
sources:
  youtube:
    channels:
      - id: "UCI9uFLJ__aXT3-At0PlPWUQ"
        handle: "@AAGrapevine"
        name: "AA Grapevine & La Viña"
links:
  youtube_channel: "https://www.youtube.com/@AAGrapevine"   # the home page's "Subscribe on YouTube" button and "Watch on YouTube" on /watch/
```

> Note: the **Subscribe on YouTube** button in the `/watch/` header does not use `links.youtube_channel`:
> it is built from the first channel's `id` (`…/channel/<id>?sub_confirmation=1`).

An entry with only a `handle` is looked up once and remembered. If no channel can be used, the source
fails with "no YouTube channel configured/resolved".

**A video that says "Video unavailable" in our player.** Its owner lets it play on YouTube only. Add its id (the last
part of `youtube.com/watch?v=<id>`) to the `no_embed:` list right under `channels:`. Its card on Watch then opens YouTube, and the site takes the next
video where one plays in the page itself (the newest video on Watch and on Home, the booth's):

```yaml
  youtube:
    channels:
      - id: "UCI9uFLJ__aXT3-At0PlPWUQ"
    no_embed:
      - "tLWOddnv4GY"      # one id per line
```

**Language.** YouTube's own audio-language tag wins; else the playlists a video is in (Spanish
playlists, any title with "Viña"); else English — then the title and description are checked. A Spanish
video counts as La Viña's (`lv`), every other video as Grapevine's (`gv`). On October 2, 2026: 531 videos, 95 of them
Spanish, 18 Shorts, 31 playlists.

**How often.** The full daily update — and the quick run of a save that changed `sources.youtube` (it reads the
channels' feeds; the full listing of older videos waits for a full update).

**Where it shows.** `/watch/` · `/es/watch/` (since round 41, December 2026): the **featured** "Latest video" at
the top is the newest video of the kind *video* — a story or an ASL share; never a Short, a weekly open meeting's
recording or a podcast episode. Then the grid. Its **Show** row has one toggle chip per kind, each with its count:
**Videos** and **Shorts** are on by default, **Weekly open meetings** and **Podcast episodes** are off (they have
their own homes, `/meetings/` and `/listen/`), and a line under the chips says what is hidden and how many
("Weekly open meeting recordings (47) and podcast episodes (271) are hidden — turn them on above"). Tap a chip to
show or hide that kind; with none on the list is empty (and that line goes: the empty list says what to do). Then **Language** (All / English / Español), **Year**,
**Length** (under 5 minutes, 5–20, over 20 — a video whose length the sync could not read is only under "Any
length"), **Sort** (newest, oldest, title A–Z, longest, shortest), **Playlist** (the channel's own playlists, page
language first — not the Weekly Open and Podcast ones, which are the chips); on a phone (below 640 px) those four
menus fold behind **More filters** (its number says how many are set) and stay folded when a link chose one of them,
so a link to a playlist has its first video on the screen; while they are folded each one that is set is a pill
beside the button — *Playlist: Love and Service ×*, *Year: 2025 ×* — and a tap on it takes that filter off (the
language shows on its own buttons; beside other pills a long playlist name has a row of its own). The rest says it
in fewer words: the label *Show* is for screen readers only, the two chips read *Open meetings* and *Podcast*, the
line *Hidden: open meetings (47) and podcast episodes (271).*, and the line under the list's heading leaves out its
sentence on the filters. A chosen menu shows its choice without its count
(the status line, "Showing 24 of 92", says how many), so it fits a narrow phone at large text. Then the search:
titles, YouTube's own title, playlist names, a kind's own words in both languages (its chip's and its badge's:
`weekly`, `reunión abierta`, `podcast` — a word or its beginning, `episod`, `reunion`; never a piece from inside one:
`dios` finds the titles that hold it, not every episode because of "episodios"), the official names of the two weekly
open meetings and of the podcast in both languages (`Grapevine Weekly Open AA Meeting`, `weekly open meeting`,
`Reunión abierta semanal de Alcohólicos Anónimos de La Viña`, `Reunión virtual abierta de La Viña`, `podcast de La Viña`
(YouTube's name for that meeting's recordings), `AA Grapevine's Podcast`, `el podcast de AA Grapevine`
— their everyday words count only beside one of the chip's own: `aa` alone finds the titles that hold it, `aa meeting`
the recordings too; also as `A.A.`, `podcasts`, `in English` / `en inglés`, with a full stop after a word, quotes round
it, an accent key's `´` for the apostrophe or the ` - YouTube` of a browser tab at the end), a recording by its whole YouTube title with its date in either language
(`Grapevine Weekly Open AA Meeting, November 25, 2026`, `25 de noviembre`, `Nov. 25`: a whole date, so `November 2` is
never November 25; a title's month and number that are no date, `May-Jun '17`, by `may 17` too; a month of the other
language counts from its fourth letter, so `set` finds no September through "setiembre"; beside a month or a date the
small words count in both languages, `noviembre de 2026`, `el 6 de mayo`, `in November`), and the season and episode as the cards write them — `season 2`, `s2`,
`temporada 2`, `t2`, `episode 4`, `e4`, `temporada 1 episodio 4`, `s1e4`, `S11 · E22`; a season or an episode
is a whole word (`s1` is season 1 only, never season 11), and `season`, `temporada`, `episode` or `episodio` alone
lists every video with a season or an episode number. The featured *Latest video* is not in the list below it, nor in
its counts, until something is searched: a search finds, lists and counts it like any other (also while the browser
still holds an older full list without it). Its year, language, kind and length are offered all the same: in the first
days of January it can be its year's only video — that year then says *(0)*, disabled, without a search and *(1)* with
one that finds it —, and a list that is empty only because it leaves it out (a link with `?year=`, a search emptied)
says *Only the latest video matches these filters.* with a button up to it. Every count in the
chips and the menus is of the videos that pass every *other* filter, so it says what a tap would show (until the
full list has loaded, the counts are the default view's, written by the build; meanwhile the grid keeps the room
the list will take — the build writes each kind's counts by language, year, length (and the three together) and
playlist, so a kind, a year, a language and a year, or a playlist's link holds exactly its own; a search, whose
count is not known until the list is in, holds the cards it surely has and at most down to the foot of the
screen, and if it finds nothing the "no video matches" message keeps that room — so nothing jumps when the cards
come in). The search box's hint is short (*Title or season…*, so it fits a 320 px phone); its label for screen
readers says it all (*Search videos by title, playlist or season*). **Reset filters** (shown whenever
the filters are not the default) goes back to videos and Shorts, newest first. The server writes the default view:
its first 24 cards, "Showing 24 of N" and the counts; every other choice loads the full list (`/videos-index.json`,
every video) in the browser. Without JavaScript the page shows those cards and a line saying the filters need
JavaScript, with the channel's link. **The grid is always full** (since round 43, December 2026): how many videos show
is worked out from the columns the screen has — the most full rows that 24 cards fill, so 24 in one, two, three or
four columns and 20 in five (from a window 1800 px wide; fewer columns with larger text) —, **Load more** adds as many,
and the last row is never short while there are more videos, also after the window is resized, a phone or tablet turned, or
the text size changed (before **Load more** the new columns' own first page: 24 in four columns, 20 in five, 24 again;
after it the last row is filled with the next videos). Only one thing goes over 24 without **Load more**: a card that the
keyboard is on, or whose video is playing, never goes away, so its row is filled up instead (25 in five columns). Only the
end of the list can be a short row, and a list of 24 or fewer is shown whole. If the full list cannot load, **Load more**
leaves the grid as it is, says so and stays, to try again. The same holds before the page's script has
started and without JavaScript. The hero's numbers: the videos shown by default, the weekly open meeting
recordings and the podcast episodes. Home *Listen & Watch*: the
newest non-Short as one compact strip under the episodes (since November 2026), skipping YouTube copies of
the episodes shown above it — since round 41 of a kind Watch lists by default (a story or an ASL share; a weekly open
meeting's recording or a podcast episode only when there is no other), so its *All videos* link opens a list that
has it. Also `/about/#videos`, `/accessibility/` (ASL videos), What's New and the RSS
feed, `/digest/`, search, and the booth display (`/about/#booth`: the `about_videos` first, then the newest 30
Shorts and videos of 8 minutes or less — never a Weekly Open meeting or a live recording; they need internet).

Since October 2026 La Viña's own Spanish playlists also show on **Listen**, in the card *Historias habladas de La
Viña* / *Spoken stories from La Viña* (`/listen/#la-vina-audio`: first on `/es/listen/`, last on `/listen/`). It
builds itself from this sync: a Spanish playlist is listed when it has at least 3 videos that are not Shorts (so
the apps' how-to Shorts are left out, and so are the "Weekly Open" and "Podcast" playlists, which have their own
chips on Watch), each with its number of videos and their length (Shorts included, as Watch counts them; only the
counts when the bot check left the lengths unknown). Each playlist opens Watch filtered to it. **Watch keeps its
filters in its address**, so a filtered list can be shared: `?type=` the kinds shown, as a comma list, written
only when it is not the default (`?type=short` = the Shorts alone — the header card's "All Shorts";
`?type=weekly` = the weekly open meetings' recordings alone; `?type=video,short,weekly,podcast` = everything),
`?lang=es` or `?lang=en`, `?pl=<playlist id>` (for example `/es/watch/?pl=<id>#videos`: every kind in that
playlist unless `?type` says otherwise — choosing *All playlists* then goes back to videos and Shorts, unless a
chip was changed meanwhile; kinds a visitor chose beside a playlist are written, every kind too:
`?type=video,short,weekly,podcast&pl=<id>`; the Weekly Open or the Podcast playlist's id shows that kind's chip alone),
`?year=2026`, `?len=short|medium|long`, `?sort=old|az|long|short` and `?q=<search>`; values the page does not know
are dropped. Nothing to set.

**The weekly open meetings' copies.** Both meetings' recordings come to the channel too: the Grapevine Weekly
Open's (playlist "Grapevine Weekly Open AA Meeting") and, since November 2026, La Viña's (playlist
`PLGD7-MIA-fHs`, "Reunión abierta semanal de Alcohólicos Anónimos de La Viña"). Nothing to set for them: a video
whose title names a weekly open meeting goes under the **Weekly open meetings** chip (off by default) with its own
meeting's badge ("Grapevine Weekly Open" / "La Viña Open Meeting", by its language), and a playlist named like one
counts as that kind — it is neither in the playlist menu nor among the Spoken stories. A new playlist is picked up by the weekly
complete listing. La Viña's copies keep YouTube's own title, which is the show's name each week ("Reunión abierta
semanal … [Temporada 1, Episodio 1]"): on `/watch/` they are told apart by their number badge ("T1 · E1") and their
date, not by a "Meeting of …" title as the podcast's episodes on `/listen/` are.

#### Pick the videos in the three hand-picked spots

These settings are read by the page templates, so they show at the **quick rebuild after you save**
(no daily run needed). The id is the last part of `youtube.com/watch?v=<id>` or `youtube.com/shorts/<id>`.

```yaml
site:
  watch:
    hero_video: "_mjB6hXYHn4"            # the card on the right of the /watch/ header
    hero_video_title: "Victor E. is back"
  listen:
    sidebar_short: "0uyVPlTcSeI"         # the card on the right of the /listen/ header
    sidebar_short_title: "Grapevine Get The App!"
  about_videos:                          # the cards on /about/#videos
    - id: "V3RzyHdgQCY"
      pub: gv
      title: "AA’s Twelfth Step Tools: Grapevine and La Viña"
      tr:
        title: "Herramientas de AA para el Paso Doce: Grapevine y La Viña"
        summary: "Una mirada a lo que son Grapevine y La Viña …"
    - id: "Bqb1FP0lx1E"
      pub: lv
```

| Spot | What it does |
|---|---|
| `site.watch.hero_video` (+ `hero_video_title`) | The video on the right of the `/watch/` header. Its title and summary come from the channel's list; a Short plays in a tall player with an "All Shorts" link (`?type=short`), a weekly open meeting's recording or a podcast episode links to that kind alone (`?type=weekly` / `?type=podcast`, which the list hides by default), other videos get "All videos". Not in the list yet → `hero_video_title` and a "Watch on YouTube" link. **Hidden when it is the same video as the featured one (the newest of the kind *video*).** Delete both lines to hide the card. In October 2026 `_mjB6hXYHn4` is a Short. |
| `site.listen.sidebar_short` (+ `sidebar_short_title`) | Always shown as a tall player beside the two app links (La Viña's link first on `/es/listen/`). The title is shown as written (default "AA Grapevine"). Delete the lines to hide it. |
| `site.about_videos` | One card each on `/about/#videos` (and, compact, on `/gvr/` beside *Did you know?*). `id` (6–20 letters, digits, `-`, `_`) and `pub: gv` or `lv`. `media` (since November 2026) names the committee's own copy in `site.media`: the card then plays that file from the committee's Drive, not YouTube's player ([Settings](settings.md#featured-videos-listen-watch-about_videos-and-media)); the channel's list still gives the summary and length. `title` replaces the channel's title (used for a title written in capitals). `tr` is **your own** translation for the other-language page; without it the machine translation is used and marked. An entry with no title from you or from the channel is skipped. The page language's magazine comes first. |

#### Change it, hide it, pin it

- **Pin a video at the top of the `/watch/` grid:** not possible. The featured video is always the
  newest of the kind *video* — not a Short, a weekly open meeting's recording or a podcast episode
  (`mediaFeaturedVideo` in `eleventy/filters/media.js`). Use the hero spot instead.
- **Show the weekly open meetings or the podcast episodes by default on `/watch/`:** no setting (the owner's
  choice of round 41: they are a chip away). Link to `/watch/?type=weekly#videos` (or `podcast`, or a comma list)
  where a page should open with them; the defaults are `WATCH_DEFAULT_KINDS` in `eleventy/filters/media.js` and
  `DEFAULT_KINDS` in `src/assets/js/media.js` (a code change, both at once).
- **Hide one video:** no setting; a code change, see [6.2](#62-hide-one-item-everywhere).
- **Add a second channel:** add another `- id:` / `handle:` / `name:` block under `channels`. The quick run of
  your save reads the channels' feeds (their newest videos); the full listing of its older videos comes with a
  full update.
- **Remove a channel:** delete its block. No new videos are read, and since round 39 its videos already collected
  leave the site at the next update that reads YouTube (`stats.retired_channel_videos`) — except a video of it that
  one of the remaining channels' playlists holds. Nothing is taken off while a listed channel has no id yet (a
  `handle:` the run could not look up), and a bad day of YouTube still takes nothing away.
- **Fix a translated title or playlist name:** `overrides.yml` — a real line: `"Coming in": { es: "Llegando a AA" }   # YouTube playlist`.

**Code pointers.** [`scripts/sync/youtube.py`](../scripts/sync/youtube.py) → `build_item` (each video
and its `extra`; note that playlists and approximate dates are re-applied after the merge, see
[6.5](#65-add-a-brand-new-field-from-the-source)); display `eleventy/filters/media.js` (`videoKind`,
`videoCompact`, filter `mediaFeaturedVideo`), `src/pages/watch.njk`; `/about/` cards (and `/gvr/`'s compact ones)
`eleventy/filters/read.js` → `aboutVideos`, drawn by `src/_includes/macros/media.njk` → `magVideo`. Tests: `tests/test_crawl_media.py`,
`tests/test_sync_pipeline.py`.

---

### 3.6 Instagram posts, and posts you add by hand

**What it reads.** For each account, the first way that returns posts wins:

1. Instagram's **official API** ("Business Discovery") — only when the two secrets below exist; the
   30 newest posts.
2. The account's **public embed page** (the small widget Instagram offers to websites) — about the 6
   newest posts. This is what works for both accounts (October 2026).
3. Instagram's web data address.
4. The public profile page — about 12 posts; also used to fill a gap when the 6 embed posts do not
   reach back to the newest post already known.
5. RSSHub mirrors, only if you list some.
6. A last-resort embed.

**Plus your list** in `content/instagram.yml`, always.

Posts that still lack a caption, a picture or a type are completed from their own public embed (up to
25 a run). The date comes from the post's code itself, with no request (the code `DXEcB00AFOo`, for
example, was made on 13 April 2026). The picture is saved at once as a small WebP in
`src/assets/cache/ig/`, because Instagram's own picture links expire.

A post's title is its caption's first line and its summary the caption's first 400 characters; its language is that
of those words (`instagram.py` `shown_lang`), else the account's (Grapevine English, La Viña Spanish). Since round 50
a caption written in several languages — AA Grapevine's "Important Update: 2027 Price Increase … /// Aviso
importante … /// Avis important …" — is the language it starts in, the words the site shows: judged on the whole
caption, the Spanish part's accents made that English post "Spanish". Every run judges again, on their saved
words, the posts it keeps from earlier runs too (`rejudge_langs`) — also the ones it did not fetch today, which are
most of them: words that tell nothing keep the language the post had.

**Settings:**

```yaml
sources:
  instagram:
    accounts:
      - key: "gv"
        username: "alcoholicsanonymous_gv"
        name: "AA Grapevine"
      - key: "lv"
        username: "alcoholicosanonimos_lv"
        name: "La Viña"
    anonymous: true          # false = only the official API + content/instagram.yml
    keep_per_account: 256    # newest posts kept per account (about 3½–4½ months)
    enrich_per_run: 25       # post look-ups per full (nightly) run
    recheck_per_run: 30      # posts no longer listed, looked up again per full run (removal check)
    recheck_per_quick_run: 25  # … per midday and evening refresh
    graph_version: "v21.0"   # version of the official API
    rsshub_instances: []     # optional RSSHub mirrors to try
```

| Key | What it does |
|---|---|
| `accounts` | The two accounts. Their order is the column order on `/instagram/` (reversed on `/es/instagram/`, so La Viña comes first there). An account taken out of the list takes its posts and their pictures off the site at the next full update (since round 39, `stats.retired_accounts`; the posts you listed in `content/instagram.yml` stay until you take them out of that file); an account whose `key` changed but whose `username` did not keeps its posts. |
| `anonymous` | `true`: the robot may read Instagram's public pages. `false`: no visit to Instagram at all except the official API — with no token, only your list appears. (Setting `IG_ANONYMOUS=0` in the workflow does the same.) |
| `keep_per_account` | Older posts and their pictures are deleted. Since November 28, 2026, **256** — the owner's choice ("keep as long as we can, or at least 256 of each"): about 3½ months of Grapevine's posts and 4½ of La Viña's. Keep at least ~62 days' worth (124, a test checks it): the monthly digest of a month stays on `/digest/` all through the next one. What 256 costs, and what more would cost: the comment above it in `config/site.yml`. |
| `enrich_per_run` | How many single posts may be looked up per full run (the quick refreshes look up none). |
| `recheck_per_run` | How many posts that dropped out of the accounts' listing the nightly full update looks up again, to see whether Instagram still shows them (below). Default 30; `0` switches it off in the full runs. |
| `recheck_per_quick_run` | The same for each midday and evening refresh (since November 2026). Default 25; `0` switches it off there. With 256 posts per account the three runs together look up every kept post about once a week (the arithmetic is in `config/site.yml`). |
| `graph_version` | The official API's version (`IG_GRAPH_VERSION` in the workflow wins). |
| `rsshub_instances` | Public RSSHub mirrors to try; empty = skipped. |

**Secrets (optional): `IG_ACCESS_TOKEN` and `IG_BUSINESS_ID`.** They turn on the official API — the
most reliable way, and the one Instagram's terms allow. Adding a secret needs the **NETA65** admin
account (*Settings → Secrets and variables → Actions → New repository secret*). The one-time setup
(about 30 minutes, for someone comfortable with Meta's settings) is in README
[section 10 b](../README.md#b-instagram-token-the-official-way) and at the top of
[`scripts/sync/instagram.py`](../scripts/sync/instagram.py). The token is only ever sent to
graph.facebook.com and never written in the logs. An expired token shows as a Note even on a day the
embed page still worked.

**A post Instagram no longer shows leaves the site** (since October 2026; anonymity: a member may have taken
it down). Each run looks up again, through the post's public embed, automatic posts that are no longer in the
accounts' listing — the nightly full update up to `recheck_per_run` (30), the midday and the evening refresh up to
`recheck_per_quick_run` (25 each): first a post already found missing once, then a post that vanished while older
ones are still listed, then the post checked longest ago. Since November 28, 2026 (the owner: "make the instagram
re-check faster") every kept post gets its turn **about once a week** (about 500 posts not listed ÷ 80 look-ups a
day ≈ 6 days), so a post Instagram removed — deleted, archived or made private — is gone from the site **within
about a week** (before: up to about 7 weeks). Each look-up waits 2.5–4 seconds after the one before. A post that answers "not there"
(an empty embed, or 404/410) **twice, at least 12 hours apart** (`GONE_CONFIRM_HOURS`), is removed with its
picture. An answer only counts when an embed of a post of the **same account and the same kind** (a post or a
Reel) worked after it in the same run, so one account's unusable embeds (a login wall, embedding turned off for
that account) never remove the other account's posts. Without such proof yet, one control request per account and
kind goes to that account's newest listed post of that kind — or, when none of that kind is listed (the listings
never say which posts are Reels), to its newest listed post of any kind, so a deleted Reel still leaves the site —
at most 4 a run (the nightly run and each midday and evening refresh). With nothing of that account listed today, nothing is decided, and a warning says so
("removal re-check: N post(s) showed no usable embed, but no embed of a post of the same account worked after that
(a login wall, a block, or embeds that do not work for that account?) — nothing was decided"). A refusal (429, 401, 403, a login redirect), a network error or the time budget stops the
check for that run ("removal re-check stopped: …"; with less than 45 seconds of the module's time left it stops
before it runs late: "… the run's time budget is nearly used up (N of M looked up) — the rest comes first next
run"). More look-ups raise the small chance that Instagram turns the robot away for a day: then nothing is
removed, the posts stay, and the next run simply tries again. Posts you list by hand in `content/instagram.yml` are never
re-checked (the file decides), and with `anonymous: false` there is no check. What it did is in
`data/raw/instagram.json` → `stats.removal` (`checked`, `missing`, `removed`), the marks in `removal`.

**How often.** The full daily update (an 8-minute budget), your list included; the midday and evening refreshes
(`run_all --refresh`, since November 2026: the two profile pages and `recheck_per_quick_run` look-ups, in at most
4 minutes, without the look-ups that fill in a post's caption or picture: `--quick-sweep`) — and the quick run of a
save that changed `content/instagram.yml` or `sources.instagram` in `config/site.yml` (the same `--quick-sweep`).

> Note: saving `content/instagram.yml` starts a quick rebuild that **also reads Instagram and your list**
> (`scripts/ops/push_modules.py`), so a post you add appears a few minutes later. That run skips the look-ups of
> each post's own page that fill in what a post lacks (`--quick-sweep`): a post the accounts' pages do not show
> among their newest gets its picture and caption at the next **full** update (or write a `caption:`).

#### Add an Instagram post by hand

Use it for an older post you want to feature, or a post that went up on a day Instagram turned the
robot away. Only list posts of the two official accounts.

1. On Instagram, open the post → **…** → **Copy link**.
2. In `content/instagram.yml`, replace `posts: []` with a list. Keep two spaces before each dash:

   ```yaml
   posts:
     - url: https://www.instagram.com/p/ABCdef12345/
       account: gv                                   # gv, lv, or the username (with or without @) — optional
       caption: "Our table at the Spring Assembly"   # optional — read the note below
   ```

3. Click **Commit changes**. The quick run that starts also reads Instagram: the post is on the site a few
   minutes later (its picture and caption, if the accounts' pages did not have them, after the next full run).

Every form the file accepts (checked with the module's `load_manual` on a test copy):

| Entry | Result |
|---|---|
| `- url: https://www.instagram.com/p/ABCdef12345/` with `account: gv` | added under AA Grapevine, id `ig:ABCdef12345`, marked as yours (`extra.manual`) |
| `- https://www.instagram.com/reel/ABCdef12345/` (just the link) | accepted and marked as a Reel; no account → taken from the post's embed, else AA Grapevine |
| `- link: https://www.instagram.com/alcoholicsanonymous_gv/p/ABCdef12345/` | `link:` works like `url:`; links with the username in them work; `/p/`, `/reel/`, `/reels/`, `/tv/` all work |
| `- shortcode: ABCdef12345` with `date: "2026-09-30"` | the post code alone works; `date:` (a date or Unix seconds) replaces the date read from the code |
| `account: "@alcoholicosanonimos_lv"` | read as `lv` |
| `account: xyz` | Note "unknown account 'xyz' (use gv or lv)" — the post is still added |
| `- url: https://www.instagram.com/p/ABC/` | skipped, Note "instagram.yml entry 3: no Instagram post link found …" (a post code has 8–40 characters) |
| a YAML mistake (wrong indent, missing quote) | Note "content/instagram.yml line 5: YAML error — … — the 2 hand-listed post(s) of the last update are kept, pictures and all, until the file is fixed": since October 2026 the posts you listed before **stay** as they were (before, they left the site and lost their pictures); a post added in the broken save waits for the fix |

The Notes appear in the run summary under **Notes**, next to "Instagram posts" — on days the Instagram
source itself updated (on a day it failed, the summary shows only its **PROBLEM** row).

> Note: `caption:` only **fills in**. The file's own header calls it text "to show instead of
> Instagram's caption", but the code works like this: on a day the automatic check reads that post
> (it reads only each account's ~6 newest), Instagram's own caption wins; on any other day your caption
> is used. So for an older post your caption shows at once; for a brand-new post it takes over only
> after the post drops out of the newest few. With `anonymous: false` and no token the robot never
> visits Instagram: then write a caption, because it is the only text the post will have (it shows as a
> text tile without a picture).

**Remove a hand-added post:** delete its entry. It leaves the site in the quick run of that save — unless the
automatic check still reads it that day; then it stays like any other post (and leaves once it is no
longer among the newest 256). Hand-added posts are never pruned by age.

> Note: a hand-added post takes its place **by its own date** (newest first). `/instagram/` shows 12
> posts per account (up to 144 with "show more"), so an
> **older** post you add is visible on `/instagram/` only while its account has fewer than 144 newer
> posts on the site. Each account posts about 2 a day and the site keeps 256, so after about ten weeks an
> old post drops out of view there (it stays in the data and in the search).

**A post's title** is the first meaningful line of its caption, up to 90 characters (checked with
`title_from_caption`): `October 20% off:` + a new line + `The Best of …` → "October 20% off";
`#aa #sober` + a blank line + `One day at a time, together.` → "One day at a time, together."; no
caption → "AA Grapevine on Instagram" / "La Viña en Instagram". A real one (October 2026): `ig:Dd_kdS2Ri0d`
"This week Jeff welcomes Eileen and Marcheta. Season 2, Episode 14."

**Where it shows.** `/instagram/` · `/es/instagram/`: one column per account, 12 posts shown and up to
144 with "show more", the saved picture in a 4:5 frame; nothing loads from instagram.com until a visitor
presses "Show post here". What's New and
the RSS feed, `/monthly/`, `/digest/` and the monthly e-mail (how many posts each account shared, and
the newest), search.

#### Change it, hide it

- **Use only the official way:** `anonymous: false`, plus the two secrets. Without the secrets only
  your list appears — and the Instagram row on `/status/` shows **Failed** every day ("No posts fetched …
  the automatic check is switched off …"), so after 7 days the "A content source has stopped updating"
  issue opens.
- **Keep more or fewer posts:** `keep_per_account` (256 since November 2026; with more, raise the two
  `recheck_…` numbers too, or the removal check takes longer than a week).
- **Hide one post:** no setting; a code change, see [6.2](#62-hide-one-item-everywhere).
- **A caption is badly translated:** `overrides.yml` with the exact original text.

**Code pointers.** `instagram.py` → `load_manual` (your list), `merge_post` (who wins), `build_item`
(title, summary, `extra`), `prune`, class `Fetcher` (one method per way of reading). Display:
`eleventy/filters/media.js` (filters `mediaIgFor`, `mediaIgCaption`, `mediaIgImage`),
`src/pages/instagram.njk` (the home page links it from *More on this site* since November 2026). Test:
`tests/test_sync_pipeline.py`.

---

### 3.7 Shop: Book of the Month, prices, specialty items, books

**What it reads** — about 14 page requests a day, 5 seconds apart. For each magazine:

1. The **Book of the Month** page (discount, title, blurb, offer dates, link to the product), then the
   product page (price, SKU, picture, and the bulk-book discount tiers).
2. The **subscriptions** page → the region listings (U.S., Canada, International): each plan's
   title, price, SKU and volume prices.
3. Once a month: one product page per subscription type (print, digital, complete) for a short
   description.
4. Once a week: the **specialty items** — greeting cards, pocket planner, wall calendar and, in season,
   the holiday cards (a pack of 12).
5. Every day (since round 40): the **books listing** — `aagrapevine.org/store/books` (42 products on November 30,
   2026) and `aalavina.org/tienda/libros` (17): each book's title, price, SKU, cover and place in the store's order.

Product pictures are saved once (up to 4 new a run) in `src/assets/cache/shop/`; book covers (up to 12 new a run)
in `src/assets/cache/shop/books/` — each cover twice: the whole cover, and a square of its **artwork** without the
title (for the Missing Titles game).

**Settings** (a path on the magazine's site, or a full address):

```yaml
sources:
  grapevine:
    botm: "/BOTM"
    subscriptions: "/store/grapevine-subscriptions"
    subscription_regions:              # used only when the subscriptions page lists no region links
      us: "/store/us-subscriptions"
      ca: "/store/canada-subscriptions"
      intl: "/store/international-subscriptions"
    specialty:                         # product pages, then a listing as a fallback
      - "/store/greeting-cards"
      - "/store/annual-pocket-planner"
      - "/store/annual-wall-calendar"
      - "/store/holiday-greeting-cards-12-pack"
      - "/store/specialty-items"
    specialty_skip: []                 # kinds never shown: cards, planner, calendar, holiday
    books: "/store/books"              # the books listing (false: no books for this store)
    book_titles: {}                    # SKU: "short title" — see "Books" below
    book_art:                          # SKU: { top: …, bottom: … } or "skip" — see "Books" below
      GV27: { top: 0, bottom: 350 }
  lavina:
    botm: "/libro-del-mes"
    subscriptions: "/tienda/suscripciones"
    # subscription_regions: us / ca / intl, like Grapevine's
    specialty:
      - "/tienda/articulos-especiales"
      - "/tienda/tarjetas-de-ocasion-para-las-fiestas-paquete-de-12"
    specialty_skip: []
    books: "/tienda/libros"
    book_titles: {}
    book_art: {}
```

**How often.** The Book of the Month, the subscription prices and the books: the full daily update, plus the
morning refresh on the **1st** and the **15th** (the first morning refresh that day that has not read
them yet) — the offer changes on the 15th, the issue month on the 1st. Specialty items: at most once a
week. Type descriptions: at most once a month.

**Real data (October 2, 2026):**

| Item | What the site shows |
|---|---|
| Grapevine Book of the Month | *No Matter What: Dealing With Adversity in Sobriety* — $14.99, 20 % off → $11.99, SKU GV31, Sept 15 – Oct 14, 2026 |
| La Viña *Libro del mes* | *Frente a Frente: El apadrinamiento en acción* — $14.99 → $11.99, until Oct 14, 2026 |
| A subscription plan | Grapevine Print Subscriptions: 1-Year — $36.00; 2–19: $35.50, 20–39: $35.00, 40+: $34.00 |
| A specialty item | Holiday Greeting Cards – 12 pack — $22.00; 5+: $20.00 |

**How the store pages are read** (checked with `shop.py`, as of Oct 2, 2026):

| Text on the store page | Read as |
|---|---|
| `Offer good for this title: SEPT. 15 thru OCt. 14 Only.` | Sept 15 – Oct 14, 2026 |
| `15 de septiembre al 14 de octubre` | the same |
| `Offer good thru Oct. 14` | no start, ends Oct 14, 2026 |
| `Dec. 15 thru Jan. 14` | Dec 15, 2025 – Jan 14, 2026 (the latest window that has started) |
| 20 % off $18.00 | sale price $14.40 |
| `1-Year Print Subscription` · `Digital Subscription 2 years` · `Complete Subscription (Print + Digital) 3 Years` | print / 12 months · digital / 24 · complete / 36 |
| `Suscripción impresa 1 año` · `Gift card` | print / 12 months · other |
| `2027 Annual Pocket Planner` · `Agenda de Bolsillo 2027` | planner |
| `Holiday Greeting Cards - 12 pack` · `¡Tarjetas de ocasión para las fiestas! Paquete de 12` | holiday, pack of 12 |
| `The Next Frontier: Emotional Sobriety I & II` (books listing) | short title *The Next Frontier* |
| `Language of the Heart (Large Print)` · `The Language of the Heart (Hard cover)` | *Language of the Heart*, large print · hardcover (one group) |
| `The Language of the Heart - International Convention Commemorative Edition` | *The Language of the Heart*, convention edition |
| `Free On The Inside` · `Un Día A La Vez` | *Free on the Inside* · *Un Día a la Vez* (little words in small letters) |
| `The Heartbeat of AA Book Set` · `Agenda de grupo La Viña` (type "default") | a book set · other |

**Where it shows.** `/shop/` · `/es/shop/`: `#botm` (both books of the month, with a live "N days
left" — "Ends tomorrow", "Last day!" — that switches by itself to "Offer ended — see this month's book"
the day after the last day; the next update then takes the card off), `#bulk`, `#subscriptions` (a magazine ×
region switch; `/shop/?pub=lv#subscriptions` opens La Viña's prices), `#price-changes`, `#specialty`,
`#catalogs`, and since round 40 `#books` (right after the Book of the Month and the bulk discounts; see "Books"
below). The home page's "this month in the Shop" teaser (both covers; its "N days left" counts to the
offer that ends first — the two stores' offers can end on different days — then to the other one). `/monthly/` pages and posters, the GV/LV
report, `/accessibility/`, `/tracker/`, the GVR / RLV orientation lessons, the workshop presentations. The booth
display (`/about/#booth`): both Books of the Month (no covers) and the U.S. 1-year print and digital prices of
both magazines, "as of" the day the stores were read, with an announced price change beside them. Since October
2026 also the **What it would cost** card in "Subscribe your home group" (`/shop/#group-cost`): a GVR or RLV picks
the magazine, format, term and number of copies (1–999) and sees the total, about how much a month (and a year),
and the price per copy, with the store's volume price when it lists one for that many copies; **Print an
information sheet** (English, Español or Bilingual) prints one page for the group conscience. Every number is the
U.S. store's, from this read (and `price_changes:`); the line "Prices as of &lt;the day of the store read&gt;; the store's
price is the one that counts." says from when. Each "Group & volume pricing" box links to it ("What it would cost
your group"). Nothing is saved or sent.

**Translations.** The Book of the Month's title and blurb, the type descriptions and the bulk note are
machine-translated; specialty descriptions are never machine-translated. Real fixes in
`overrides.yml`:

```yaml
"No Matter What: Dealing With Adversity in Sobriety": { es: "Pase lo que pase: cómo enfrentar la adversidad en la sobriedad" }
"Frente a Frente: El apadrinamiento en acción": { en: "One on One: AA Sponsorship in Action" }
```

#### Change it, hide it

- **The store moved a page:** change its path. Next run that reads the shop.
- **Stop showing one kind of specialty item:** name the kind under that magazine, e.g.
  `specialty_skip: [holiday]`. Only `cards`, `planner`, `calendar`, `holiday` count; any other word is
  ignored, with a warning in the run's log ("sources.grapevine.specialty_skip: 'holidays' is not one of
  cards, planner, calendar, holiday — ignored") — a typo never hides anything. The other store's item of
  that kind still shows.
  > Note: specialty pages are read at most once a week, and `specialty_skip` is applied at that weekly
  > read — so the item can stay up to about 7 more days. `data/raw/shop.json` → `specialty_checked`
  > shows the last read. (A maintainer can force a read from a computer:
  > `python -m scripts.sync.shop --refresh-specialty`, see README *Troubleshooting*.)
- **Deleting a product page's line does not hide its item:** the listing page adds it back, without
  its description. Use `specialty_skip`.
- **The holiday cards disappeared:** out of season is not an error. The card stays about 14 days after
  the stores take them down, then comes back by itself next season.
- **Hide the Book of the Month:** no setting. An offer leaves the site by itself after its end date
  (even if the store's page still shows it).
- **The store's page shows the new book with last month's description:** nothing to do. A text first seen
  with another book is never put under the new one: the card shows whole sentences of the book's own
  product page instead (`data/raw/shop.json` → the item's `blurb_from_product`; the run's log says
  "shows the blurb of an earlier book"), until the store writes a text for the new book. This happened on
  October 15, 2026, on both stores. The same when the page has no description at all (the stores' closing
  line, "Collect them all! …" / "¡Colecciónalos todos! …", is never taken for one). If a store puts the
  next book's text up before switching the link, that text stays with the earlier book, and the next offer
  shows the product page's text until the store changes its text again: the card may miss the store's own
  words, but it never shows another book's.
- **A price looks wrong:** prices are never typed by hand; they are what the stores show. The one
  exception is an announced change ([3.8](#38-announce-new-prices)).

#### Books (since round 40)

**On the page.** `/shop/#books` ("Books" in the page's menu of sections): the two stores' books, the page language's
store first (La Viña on `/es/shop/`), each in the store's own order — cover, title (on the other language's page its
title in the page's language under it), a chip for a large print, hardcover, convention or trilingual edition, the
price and **Buy at the store** (the store's own page for that book). This month's Book of the Month shows its sale
price and the struck regular price, with a chip to `#botm`, until its offer's last day. Chips above the books show
one store or one kind (books, book sets, journals & agendas). The line under them: the day the prices were read, and
a link to the bulk discounts (5 or more physical books). Around an announced book price change (`price_changes:`
`books_more`, [3.8](#38-announce-new-prices)) the section says "From January 1, 2027, Grapevine and La Viña books
cost $2.00 more", and from that day it shows no book price read before it ("the store shows each book's current
price") until the stores' new prices are read — at the latest until the notice ends (`notice_until`): then the
store's price shows, whatever it is. Journals and agendas keep their prices (the change names books). The site search
finds every book by its title in both languages. With JavaScript each store shows its first 8 titles and a **Show all
42 Grapevine titles** button (so the subscription prices further down stay near); a kind chip shows every title of
that kind, and a link to one book (the search's) opens its store. A store and kind with nothing in it (La Viña's book
sets) says so, with a button back to every kind.

**Automatic.** A new book appears the next day (its cover within a day or two: 12 new covers a run at most); a
book the store stops listing stays two weeks, then leaves the page. A store whose listing does not answer, or
answers without books, prices or SKUs, or with more than 10 pages, keeps its books as they were, and `/status/` shows
the row "Book of the Month, prices, books & specialty items" as failing. The order is the store's, kept steady: the
store sometimes shows two books the other way round from one read to the next, which never reorders the page; a new
order is taken once two days' reads agree.

**The artwork (Missing Titles).** These covers are artwork on top and a plain-colour title band below. The robot
finds the band's top edge and keeps the square of art above it (`src/assets/cache/shop/books/<name>.art2.webp`, at
most 360 px — a smaller art is never enlarged).
When it is not sure — no plain band, a title over the art, a picture that is not one cover — that book has no art:
its cover is never in the game (its title can still be one of Medium's extra titles; `data/raw/shop.json` → the
item's `art_note` says why). On November 30, 2026: 48 of the 53 books have art (43 found by themselves, 5 from the
rows below); every crop was checked by eye — no title shows (again after the review's fixes: three covers the robot
had trimmed into, and no crop enlarged).

Two fixes, by the book's SKU (shown on the store's page for the book):

```yaml
# (the two book_titles rows and the five book_art rows are in config/site.yml today; the "skip" line is an example
# of the form)
sources:
  grapevine:
    book_titles:                         # the title the game and the search use
      GV18: "The Language of the Heart"  # the store writes "Language of the Heart (Large Print)"
      GV11: "The Language of the Heart"  # the store writes "Language of the Heart (Softcover)"
    book_art:
      GV27: { top: 0, bottom: 350, cover: 4005e964c9338b3d }     # Young & Sober: its title banner is tilted
      GV13: { top: 215, bottom: 470, cover: 801765121011b27b }   # Thank You for Sharing: title boxes above and below
      GV42: { top: 262, bottom: 587, cover: 46e99a193a57c2e1 }   # The Grapevine Daily Quote Book: its label mid-cover
      GV46: { top: 90, bottom: 390, cover: 1d7967e2dddfba90 }    # The Home Group: a corner banner above the art
      GV35: skip         # its cover never in the game (its title can still be one of Medium's extra titles)
  lavina:
    book_art:
      SGV32: { top: 262, bottom: 594, cover: 1f97b758c367dfc9 }  # Libro de Cita Diaria
```

`top` and `bottom` are rows (pixels from the top) of the saved whole cover, `src/assets/cache/shop/books/<name>.webp`
(400 px wide): open it in any picture viewer, note where the artwork starts and ends, write the two numbers and the
picture's `<name>` as `cover` (the book's `image` in `data/site/shop.json` names it). The next run cuts the square
from those rows by itself (the saved cover is reused: no request to the store). The game never shows a title, so
check the crop (`<name>.art2-<top>-<bottom>.webp`) when you set one. If the store replaces the cover (a new
`<name>`), the rows are not used on the new picture — the book has no art and the run's log says "book_art rows …
were measured on cover …" — until you measure them again on it.

**The same artwork in both stores.** La Viña sells several Grapevine books in Spanish with the same art (*One Big
Tent* / *Bajo el mismo techo*, *Prayer and Meditation* / *Oración y meditación* …). The robot notices (their art's
colours match) and puts them in one `group`: the game shows that picture once, and `/shop/` shows each edition's own
title as the other's translation (not a machine translation).

> Good to know: each part (GV offer, LV offer, GV plans, LV plans, each specialty page) stands alone. A
> part that fails keeps its previous items and marks the source failed. A region listing without one
> readable price counts as failed (plans are never published without prices). A Book of the Month page
> that shows no offer is fine; a page that is not the Book of the Month page at all (maintenance) is an
> error.

**Code pointers.** [`scripts/sync/shop.py`](../scripts/sync/shop.py) → `settings`, `parse_botm`,
`parse_product`, `parse_listing`, `parse_specialty`, `collect_botm` (`remember_blurb`, `book_text`), `collect_subscriptions`,
`collect_specialty`, `collect_books` (`parse_books`, `book_title_parts`, `BookCovers`, `band_top`, `art_box`);
`scripts/sync/build_data.py` → `build_shop`, `build_books` (which copy only listed fields, see
[6.4](#64-show-a-field-the-site-file-leaves-out)); display `eleventy/filters/shop.js` → `shopBotm`
(`botmView`), `shopSubs`, `shopSpecialty`, `shopBooks`, and `src/pages/shop.njk`. Tests: `tests/test_shop.py`,
`tests/test_price_changes.py`, `tests/test_r40_books.py`, `tests/browser/test_r40_books.py`. A first fill of every
cover at once (from a computer, the polite delay kept): `python -m scripts.sync.shop --books-only --all-book-images`.

---

### 3.8 Announce new prices

**What it is.** Not a fetcher. When AA Grapevine announces new prices, you add one block to
`config/site.yml`. The site then shows a calm notice ahead of time and switches the 1-year prices by
itself on the day, comparing with what the stores show. The real block (October 2026):

```yaml
price_changes:
  - key: "2027-01"                 # short name: letters, numbers and dashes
    effective: "2027-01-01"        # the day the new prices start (Central time)
    announced: "2026-10-01"        # the notice shows from this day
    notice_until: "2027-01-31"     # the last day of the "New prices as of …" notice
    source: "AA Grapevine's letter to Intergroups and Central Offices, October 1, 2026"
    source_es: "Carta de AA Grapevine a las oficinas intergrupales y centrales, 1 de octubre de 2026"
    why: "AA Grapevine says the costs of producing and distributing its publications and products keep rising, including printing, paper and materials, fulfillment, postage and shipping."
    why_es: "AA Grapevine explica que siguen subiendo los costos de producir y distribuir sus publicaciones y productos, entre ellos la impresión, el papel y los materiales, la preparación de pedidos, el correo y el envío."
    doc_match: "pricing update.*2027|actualizaci[oó]n de precios.*2027"
    yearly:                        # new 1-YEAR prices, U.S. dollars
      gv: { print: 39.00, digital: 34.00 }
      lv: { print: 19.50, digital: 17.00 }
    books_more: 2.00               # every Grapevine and La Viña book costs this much more
```

| Key | What it accepts | If missing or odd |
|---|---|---|
| `key` | letters, numbers, dashes (up to 32) | the effective month, e.g. `2027-07`; the same key twice → the second block is skipped |
| `effective` | a date `"2027-01-01"` (quotes optional) | required; not a date → the block is skipped |
| `announced` | a date on or before `effective` | missing: the notice starts on the effective day (no advance notice, no message); not a date, or after `effective`: the same, and a Settings problem says so |
| `notice_until` | a date on or after `effective` | 30 days after `effective` (a value that is not a date, or is before `effective`, also gets 30 days, with a Settings problem) |
| `source`, `source_es` | text | shown as written; only one language → the same text on both pages |
| `why`, `why_es` | AA Grapevine's reason, one sentence, as its announcement gives it | shown after "Why:" / "Por qué:", as written; only one language → the same text on both pages; left out → no reason is shown (since round 39: before, every notice gave the October 2026 letter's reason); written as a list (bullets) or `key: value` lines → no reason is shown and a Settings problem says to write it in quotes |
| `doc_match` | a regular expression, capitals ignored | finds AA Grapevine's letter among the committee's Drive files → a "Read AA Grapevine's notice" link; no match → no link; not a valid pattern → no link, with a Settings problem |
| `yearly` | `{gv or lv: {print, digital or complete: 39.00}}` | an unknown magazine, type or price is left out (noted); `"$39.00"` and `39` are fine; a price must be above 0 and at most 1000 |
| `books_more` | an amount, e.g. `2.00` | left out; with no valid `yearly` price either, the block changes nothing and is skipped |

**What visitors see, with the block above:**

- **Until Sept 30, 2026:** nothing.
- **From Oct 1, 2026** (`announced`): `/shop/#price-changes` shows "Prices change on January 1, 2027"
  with what changes, the source and the notice link; each affected 1-year plan says "From Jan 1, 2027:
  $39.00"; the Book of the Month cards say "From January 1, 2027, Grapevine and La Viña books cost
  $2.00 more."
- **Jan 1, 2027 at midnight Central** (`effective`): the new 1-year prices show. The page switches by
  itself in the visitor's browser, even between updates. 2- and 3-year, monthly and other plans keep
  the stores' prices.
- **Until Jan 31, 2027** (`notice_until`): the notice reads "New prices as of January 1, 2027".
- **The order forms and catalogs** (since round 62): from January 1 at midnight each official subscription form and
  catalog on `/shop/` from before the announcement says "Earlier prices", with a note beside them on which price to
  use — until the magazines post a new one in its place.
- **Afterwards:** delete the block once the stores show the new prices and no form or catalog on `/shop/` says
  "Earlier prices" any more (the run summary's reminder waits for that). A bulletin post about the
  change is written by hand ([Bulletin](bulletin.md)).

Also on: each 1-year plan in `#subscriptions`, the Book of the Month cards, the monthly toolkit, the
GV/LV report and the monthly e-mail; since October 2026 the **What it would cost** card (`#group-cost`) and its
information sheet ("From January 1, 2027, the regular price is …", or "… but none for this plan" for the plans the
notice names no price for, then the new price from midnight Central on the day). No extra step.

**When.** The quick rebuild after you save (the site data is rebuilt in every run). The stores' "price
before the change" memory is updated by the shop runs.

**Mistakes are reported, never fatal** (checked with `price_changes.specs`) — as **Settings problems**
in the run summary:

| You wrote | What happens |
|---|---|
| `effective: "2027-13-01"` | price_changes entry 1 (…): effective "2027-13-01" is not a date like "2027-01-01" — skipped |
| `announced: later` | applied, but "announced "later" is not a date … — no notice before the effective day" |
| `yearly: { gv: { print: abc, digital: 30 } }` | digital applied; "yearly gv print: "abc" is not a price like 39.00 — left out" |
| a block with only `effective` | "it changes no price (no valid yearly price and no books_more) — skipped" |
| two blocks with the same effective month and no `key` | the second: "the key "2027-07" is used twice (each change needs its own) — skipped" |

**Code pointers.** [`scripts/sync/price_changes.py`](../scripts/sync/price_changes.py) → `specs`,
`resolve`, `book_stale`, `remember`; `build_data.py` → `plan_change`, `price_changes_doc`; display
`eleventy/filters/shop.js` → `shopPriceChanges`. Test: `tests/test_price_changes.py`. More: README
[When Grapevine announces new prices](../README.md#when-grapevine-announces-new-prices) and the same
section in [`docs/OPERATIONS.md`](../docs/OPERATIONS.md).

---

### 3.9 Daily quotes

**What it reads.** The two magazines' home pages, one request each (none if an earlier part of the
same run already read them). On each page, the block `#quote-of-the-day`: its heading ("Grapevine Daily
Quote October 2" / "Cita Diaria con La Viña Octubre 2"), the quote, who said it and where it comes
from, and the magazine's own e-mail sign-up link. A heading has no year, so the year is chosen inside a window
from 365 days ago (`PAST_DAYS`) up to tomorrow (Central time): "January 2" read on 5 October 2026 is
2026-01-02 (a past day, never next year's), and "January 1" read on 31 December is tomorrow. A heading without a
date counts as today — unless the quote under it is the newest one already known, word for word: then it is still
that day's quote (since round 39), with a warning ("gv: the heading “Grapevine Daily Quote” gives no date and the
quote is the one of 2026-09-25 — kept as that day's"), so yesterday's quote is never shown as today's. A heading
whose date is outside that window is not used: the quote counts as today's, with
a warning ("gv: the heading “…” gives no day from … to … — the quote was taken as today's (…)").

**Settings:**

```yaml
site:
  morning_goal: "05:30"     # /status/ measures each morning's quotes against this time (Central)
sources:
  grapevine:
    quote_page: "/"         # the page with the "Grapevine Daily Quote"
  lavina:
    quote_page: "/"         # the page with the "Cita Diaria con La Viña"
```

**How often.** **Every run**. The morning refresh reads it right after the bulletin, so with the
morning alarm set up both quotes are usually on the site by 5:30 AM Central. If a magazine is late, the
Morning check asks again every 10 minutes from 2:00 to 7:00 AM (the magazines usually publish the new quote
about 2 AM Central; see [Automation and troubleshooting §4.4](automation-and-troubleshooting.md#44-morning-check-new-day-by-530-am)).

**The quotes of October 2, 2026** (`data/site/quote.json`):

| | Grapevine | La Viña |
|---|---|---|
| heading | Grapevine Daily Quote October 2 | Cita Diaria con La Viña Octubre 2 |
| quote | "In the life of each AA member, there still lurks a tyrant. His name is alcohol." | "Mi recuperación depende de que muchas personas me extiendan una mano. …" |
| who / source | AA Co-Founder, Bill W., July 1946, "The Individual in Relation to AA as a Group", The Language of the Heart | "¿A qué reunión irás mañana?" SANTA ROSA, CALIFORNIA, NOVIEMBRE DE 1999 · source: *I Am Responsible* |

The attribution is split from the source book only at a capitalized "From", "Tomado de", "Fuente" or
"De" (checked with `split_attribution`): `AA Co-Founder, Bill W., September 1945, From: "Title", The
Language of the Heart` → who "AA Co-Founder, Bill W., September 1945", source ""Title", The Language of
the Heart". That day's Grapevine attribution has no "From:", so its source stays empty.

**Where it shows.** The home page quote card (`/` · `/es/`): the page language's magazine first; a
quote older than 2 days is hidden; "Today" / "Yesterday" is added in the visitor's browser. `/monthly/`
("Keep up all month"). `/status/`: when today's quotes came in, and the last 7 mornings under
*Technical details*. The run summary's **Daily quote:** line. The booth display (`/about/#booth`): both quotes
as the home page shows them, with their attribution and a QR code to the official page. It is not in What's New
or search.

**Change it.** Nothing to override: each quote is shown exactly as published, in its own language,
never translated. If a magazine moves its quote to another page, change `quote_page`. A page that
falls back to an older quote never replaces a newer one already on the site.

**A stuck quote can no longer happen** (since October 2026). Before, a stale or mistyped heading could be read
as a day months ahead and stay "the newest quote" until the calendar caught up. Now a stored quote dated after
tomorrow is dropped and the newest one left is shown. The source's warnings (in the run summary's *Notes* and on
`/status/`, and inside the error when the run failed) say what happened, for example:

| Warning | Meaning |
|---|---|
| `gv: dropped the stored quote of 2027-01-02 — a day after tomorrow (2026-10-07, Central time)` | a quote kept from an earlier run was dated in the future: removed |
| `gv: the page shows the quote of 2026-10-01 (“Grapevine Daily Quote October 1”) but the one of 2026-10-05 is already known — kept the newer` | the page went back to an older quote |
| `gv: the page shows the quote of … (“…”) — over 14 days old: a stale page or a mistyped heading? It shows until a newer one comes` | nothing newer is known (a first run): it shows |

**Code pointers.** [`scripts/sync/quote.py`](../scripts/sync/quote.py) → `parse_quote`, `entry`,
`collect`, `build_site` (copies only the fields in `SITE_KEYS`); display `eleventy/filters/home.js` →
`homeDailyQuotes`, and `src/pages/index.njk`. Tests: `tests/test_quote.py`, `tests/test_morning.py`,
`tests/test_run_wiring.py`.

---

### 3.10 Editorial themes and deadlines

**What it reads** — three parts, each kept and reported on its own:

| Part | Page | What it gives |
|---|---|---|
| `gv` | `https://www.aagrapevine.org/contribute` ("Editorial Calendar") | each monthly issue's theme(s), the "stories due …" deadline and the editors' prompt; the calendar's own document and the submit and guidelines links; and Grapevine's **suggested topics** (no issue, no deadline): the departments its introduction names ("departments such as Emotional Sobriety, Sponsorship, …") and what its note says it is "always in need of" (Steps 4–12, every Tradition) |
| `lv` | `https://www.aalavina.org/temas-sugeridos` | La Viña's evergreen story suggestions (no issue, no deadline) |
| `lv-themes` | La Viña's **yearly themes document**, linked from `https://www.aalavina.org/recursos` | each two-month issue's theme, its deadline and the address to send stories to — for every year in the document |

**Settings:**

```yaml
sources:
  grapevine:
    contribute: "/contribute"
  lavina:
    contribute: "/temas-sugeridos"
    themes_page: "/recursos"           # the page that links the yearly themes document
    themes_link: "\\btemas\\b"         # how to recognize it (a regular expression)
```

#### Keep La Viña's yearly themes coming

La Viña puts no issue-by-issue calendar on a web page. Once a year it posts a document (January 2026:
"Temas de LV 2026 y 2027", file `Temas_de_LV_2027_2026.pdf`; December 2026: "Temas de LV 2027 y 2028", file
`Temas_de_LV_2027_2028.pdf`). The robot:

1. opens `themes_page` and looks at every link to a document (`.pdf`) outside menus, headers and
   footers;
2. keeps the links whose file name, link text or picture text matches `themes_link` **and** names a
   year ("_" in a file name counts as a space);
3. takes the newest: the highest year named, then the newest upload folder (`/files/2026-01/`);
4. downloads it (up to 20 MB), reads every page and checks it: as many themes as issues, every
   deadline readable and in order, each deadline 1–15 months before its issue. Since round 39 the pages are read
   in a separate process (`python -m scripts.sync.crawl_pdf --pages 12`, as the Document Library reads its
   documents) with a time limit of 60 seconds and, on GitHub's Linux computers, 2 GB of memory: a document that
   crashes or hangs the reader only keeps last time's themes ("lv-themes: the document reader stopped: …" on
   `/status/`), never stops the nightly update. It is a safety net for the reader, not a security sandbox (the
   document comes only from aalavina.org);
5. reads the page of **questions** a year may have since the 2028 themes ("¿Cómo era AA cuando llegaste? …", one text
   for each theme, no deadlines): they are the theme's description, as Grapevine's prompts are, and show on
   `/contribute/` while that theme's deadline is the next one. If that page alone cannot be read, the themes and
   deadlines are updated all the same, the questions read before stay and `/status/` says "La Viña's questions for its
   themes not read". They stay too when a newer document has no questions for a year already read.

When a new year's document comes out, write the English of its new themes and questions in
`data/translations/overrides.yml` ([Translations](translations.md)); until then the English pages show a machine
translation, marked as one. Compare each theme's questions with the document's page as you do: the robot pairs them by
their order alone.

Examples (checked with `find_themes_link`) for a resources page with these links:

| Links on the page | `themes_link` | Document chosen |
|---|---|---|
| "Temas de LV 2026 y 2027" (`2026-01/Temas_de_LV_2027_2026.pdf`), "Temas de LV 2025", "Guia del RLV 2026" | `"\\btemas\\b"` (the default) | `Temas_de_LV_2027_2026.pdf` — 2027 is the highest year |
| the same, plus "Calendario editorial 2028" | `"\\btemas\\b"` | still `Temas_de_LV_2027_2026.pdf` — "Calendario" does not match |
| the same | `"\\btemas\\b\|calendario editorial"` | `Calendario_editorial_2028.pdf` — it matches now, and 2028 is higher |

> If La Viña moves or renames the document, change `themes_page` and/or `themes_link`. Until then
> `/status/` and the run summary say "lv-themes: no yearly themes document linked from … — moved or
> renamed?" and the themes read last time stay on the site. In YAML, write each backslash twice
> (`"\\b"`), as above. (Reading this guide as plain text? The `\|` in the table is only how a `|` is
> written inside a Markdown table; in `config/site.yml` you write a plain `|`.)

**Grapevine's suggested topics** (checked with `gv_suggested_topics`, since October 2026): from the page's
introduction — "… as well as for departments such as Emotional Sobriety, Sponsorship, Newcomers, Youth Enjoying
Sobriety, Old-Timers and Home Group." and "NOTE: We are always in need of stories of your experience on Steps 4—12
and on every Tradition." → eight topics in Grapevine's own words: the six departments (shown "In every issue") and
"Steps 4–12" and "Every Tradition" ("Always needed"), ids like `ed:gv:any:steps-4-12`. Only the introduction is
read (what comes before the first "Editorial Calendar <year>"), so a theme's prompt is never taken for a topic.
Only what the page names becomes a topic: a list ends at its sentence; commas (and semicolons) separate names, and
so does the **first** "and" / "&" in the last part ("Old-Timers and Home Group" → two names; a comma before the "and"
is fine) — an "and" earlier in the list, or one inside brackets, does not; quotes, a leading "on" and a remark in
brackets after a name are dropped; words that name nothing ("etc.", "and more", "to name a few") are left out; a
range of Steps is written with an en dash. **All or nothing:** every name must look like a title — at most five
words, brackets closed, each word of four letters or more starting with a capital or a digit — or that whole list
is not read: a reworded sentence ("…, Old-Timers and Home Group, which appear in most issues", "… about your
experience, strength and hope") never puts part of itself on the site. Its previous topics then stay, and
`/status/` quotes the sentence: "gv: suggested topics not read — the departments sentence (…) changed: “…” — its 6
earlier topic(s) stay". If Grapevine drops one of those sentences, its topics leave the site with it (the page is
the authority); with both gone, its card simply shows no suggested topics: not a failure — `/status/` shows a note,
"gv: no suggested topics — …"; the themes still come in. Either way, update
`gv_suggested_topics` / `_gv_list` in `scripts/sync/editorial.py` (and a case in `tests/test_r13_u1_gvtopics.py`)
if the new wording should be read. Their Spanish words are written by hand in `data/translations/overrides.yml` (a
new topic needs its line there, or it is machine-translated and marked so).

**Deadlines** (checked with `parse_gv` and `parse_deadline`): "Spiritual Awakenings (stories due June
1, 2026) Share your personal journey…" → theme "Spiritual Awakenings", deadline June 1, 2026, prompt
"Share your personal journey…". A deadline written without a year is the latest such day before the
issue month: "June 1" for January 2027 → June 1, 2026; "Sept. 1" for March 2027 → Sept 1, 2026. La Viña
issues are named the way the magazine does: May 2027 → "Mayo / Junio 2027".

**What is kept.** The issue on sale, the one before it, and every later one. A part that suddenly finds
fewer than 40 % of yesterday's themes (when it had 6 or more) is not believed: the previous themes stay
and the source is marked failed ("only N themes found (had M) — kept the previous …"). A part that was read
well is taken field by field as the page gives it now: since October 2026 a deadline, a deadline text or a
prompt the page no longer gives disappears from the site too (it used to stay); only the day the theme was first
seen is kept.

**Real data (October 2, 2026):** 44 themes — 17 Grapevine, 8 dated La Viña themes, 19 La Viña suggestions (since
October 16, 2026 also Grapevine's 8 suggested topics). For
example `ed:gv:2027-12:remote-communities` "Remote Communities" (December 2027, stories due May 1, 2027)
and `ed:lv:2027-07:prisiones` "Prisiones" (Julio / Agosto 2027, due Dec 15, 2026, sent to
lveditorial@aagrapevine.org).

**How often.** The full daily update — and the quick run of a save that changed one of its settings
(`sources.<pub>.contribute`, `themes_page`, `themes_link`, `rlv_resources`, a site's `base`).

**Where it shows.** `/contribute/#deadlines` · `/es/contribute/#deadlines`; the home page (the next story
deadline on its *I want to write my story* button, and the *Write for the magazines* line under the magazines,
to the themes and deadlines); `/published/`; `/monthly/`; the GV/LV report; the workshop presentations;
the GVR / RLV orientation; search; the booth display (the next 3 themes of each magazine whose deadline is still
ahead). Themes are never "new" (their date is a deadline). Since October 2026 also:

- the **story deadlines calendar**, `/deadlines.ics` · `/es/deadlines.ics`: every dated theme still open, as an
  all-day entry on its deadline with a reminder at 9 AM the day before, and each deadline's **Add to my calendar**
  on `/contribute/` ([Flyers and events §11.3](flyers-and-events.md#113-what-goes-into-the-calendar-files)). A
  theme the magazine drops (`status: "gone"`) leaves it; the suggested topics have no date and are never in it;
- the story recorder's list **What will you talk about? (optional)** on `/contribute/#record`: each magazine's
  coming themes (soonest first, at most 8, with the days left counted on the member's own device), then its
  suggested topics (up to 30: La Viña's *temas sugeridos*, in La Viña's own words; Grapevine's departments and
  what it always needs); Grapevine's are headed "Ideas: …", as ideas to get started. A theme listed twice comes once
  (`recorderTopics` in `eleventy/filters/read.js`). Each of La Viña's suggested topics in its deadline card also gets
  a link **Record a story on this topic** (*Graba sobre este tema*) that opens the recorder with La Viña and that
  topic chosen; Grapevine's tiles say instead why they are there (**In every issue** / **Always needed**);
- the two deadline cards side by side: each shows as many deadline rows and topics before its **Show all** as make
  the two cards end together at that width (3 rows and 8 topics one under the other — 4 rows on a tablet, where
  they run in two columns; where the rows run in two columns, always an even number of them unless all are shown,
  so the last one is never alone; `deadlineLayout` in `eleventy/filters/read.js`, worked out on every build from
  the day's themes — nothing to set);
- the Monthly toolkit, its message and the district report: 3 suggested topics of each magazine a month (a machine
  translation of one of Grapevine's on /es/monthly/ is marked, Grapevine's words after it). The printable poster:
  La Viña's on the Spanish one; Grapevine's on the English one in a month with fewer than two Grapevine deadlines
  where the poster stays roomy with them (`posterGvTopics` in `eleventy/filters/monthly.js` — three more lines on a
  fuller poster would make all of its type smaller, and a "snug" poster drops La Viña's invitation and a tip: both
  magazines are always invited).

**Change it.** Themes and prompts are machine-translated → fix them in `overrides.yml`. There is no
switch to hide one theme.

**Code pointers.** [`scripts/sync/editorial.py`](../scripts/sync/editorial.py) → `parse_gv`,
`parse_lv`, `find_themes_link`, `parse_lv_themes`, `rows_to_items`, `keep_window`, `settings`; display
`eleventy/filters/read.js` → `editorialFor`, home `homeThemes`. Test: `tests/test_editorial.py`.

---

### 3.11 Weekly open meetings

There are two public weekly meetings on Zoom: AA Grapevine's **Weekly Open** (Wednesdays, English),
read from its web page, and La Viña's **Reunión Abierta** (Thursdays, Spanish), written from your
settings: its page, La Viña's podcast page www.aalavina.org/podcast, is linked from its card but not read.
Both are recorded, and each meeting's recordings are a podcast on the site: the shows `wo` and `lvo` under
`sources.podcasts` ([3.4](#34-podcasts)) — each card on `/meetings/#weekly-open` links its own
(**Listen to past meetings**, `/listen/?show=wo#episodes` · `/listen/?show=lvo#episodes`).

**Grapevine's meeting.** The robot reads `https://www.aagrapevine.org/grapevine-weekly-open`
(setting `sources.grapevine.weekly_open: "/grapevine-weekly-open"`). The page says, in one sentence:

> To join the meeting live on Wednesdays at Noon Eastern, use Zoom code 871 2036 8287 with password 238047

Read as (checked with `parse_page`): Zoom ID "871 2036 8287", passcode "238047", day "Wednesdays",
time "Noon Eastern" → **11 AM Central**, plus the next meeting date. If one detail is missing one day,
yesterday's is kept. If the page cannot be read at all, the previous details stay and the source is
marked failed.

**The full join link** (since November 12, 2026). The page gives the meeting ID and passcode but no link, so the
committee's settings give each meeting its full Zoom link, with its `?pwd=…` part: `grapevine_weekly_open: zoom_url`
and `lavina_weekly_open: zoom_url` (today both
`https://us02web.zoom.us/j/87120368287?pwd=VYskKcQbHB4KtZiTk0EmDcMuJO95kV.1`, the link the QR code on La Viña's
newest flyer opens). The **Join on Zoom** buttons (the cards on `/meetings/` and on `/events/`), the Google Calendar
link and the `.ics` file then open the meeting without asking for the passcode. `join_link` uses a link only when it
is a Zoom join link (`https://<server>.zoom.us/j/<digits>`, optionally `?pwd=…`, nothing after it) whose digits are
the meeting's ID —
Grapevine's as the page gives it that day, La Viña's `zoom_id`; otherwise the plain `https://zoom.us/j/<ID>`, and
the source's notes on `/status/` say why (the link cut at its first `?`, `#` or `&`, so never its `pwd=` part; a
link with more after its meeting ID or its `?pwd=…`, such as Zoom's `&omn=…` or Google Calendar's `&from=addon`,
gets its own note: keep only `https://….zoom.us/j/<ID>?pwd=…` and delete the rest). So if the meeting moves to another Zoom room,
Join still opens the right room (people type the passcode) until the new full link is pasted in the settings (for
La Viña, together with the new room's `zoom_id` and `passcode`).
`grapevine_weekly_open: flyer_match` finds AA Grapevine's flyer on the Drive for the Grapevine cards of `/meetings/`
and `/events/` (its picture and "View flyer", as on every event card), as La Viña's `flyer_match` does for its cards ([Settings §3.7](settings.md#37-lavina_weekly_open--la-viñas-weekly-open-meeting-and-grapevine_weekly_open)).

**The passcode** (`find_passcode`, since October 2026) is the first code after "password", "passcode",
"contraseña" or "código de acceso" that holds a digit, so "This meeting is password protected; the passcode is
238047" gives 238047, not "protected". It is read with Zoom's own characters (since round 39: letters, digits and
`@ * _ - .`, at most 10 of them; a full stop after it is not part of it), so "Gv@2026", "open-24" and "1A2b.3" come
out whole. A passcode without a digit ("Serenity") still works when nothing comes after it in its sentence —
"Passcode: Serenity", "the passcode is Serenity", or the page's own way, "…use Zoom code 871 2036 8287 with password
Serenity" — and it is not an ordinary word of a sentence or a stand-in (`PASS_WORDS`: protected, required, provided,
available, see, ask, request, reset, TBA, TBD, pending, disponible, ver, solicitud, pedido, correo, pendiente,
pronto …) or a run of x's ("XXXXXX"). So "Passcode provided on request", "Contraseña disponible a pedido", a menu's
"password reset" or "Passcode: TBA" never puts "provided", "disponible", "reset" or "TBA" on the site as the
passcode.
When no passcode can be read from the page (the page words it in a new way, or shows none), the site keeps
showing the passcode read on an earlier day, and the source's notes on `/status/` say so — quoting the page's
words about the passcode, and the day since when the older one is shown (`stats.passcode_kept_since`). If you
see that note, open the page: if the passcode really changed, the reader needs a look.

> **The Zoom passcodes are public.** The passcodes of the weekly open meetings are printed on the site
> (`/meetings/`), in its calendar files and in the presentations (our own meetings are on Google Meet, which has
> none: [3.14](#314-the-committee-meeting)). That is normal for open AA meetings, which anyone may attend. It
> means the hosts should keep Zoom's own protection on: the **waiting room**, or host controls such as removing a
> participant and locking the meeting ([Settings §3.2](settings.md#32-meeting--the-committee-meeting)).

#### Change La Viña's weekly open meeting

Edit the `lavina_weekly_open:` block (the real one):

```yaml
lavina_weekly_open:
  enabled: true
  title_es: "Reunión Abierta de La Viña"
  title_en: "La Viña Open Meeting (in Spanish)"
  day: "thursday"               # every week
  time: "12:00"                 # in `timezone` (12 p. m. Eastern = 11 a. m. Central)
  timezone: "America/New_York"
  starts: "2026-11-05"          # the first meeting (a Thursday)
  zoom_id: "871 2036 8287"
  passcode: "238047"
  zoom_url: "https://us02web.zoom.us/j/87120368287?pwd=VYskKcQbHB4KtZiTk0EmDcMuJO95kV.1"   # the full link (Join, calendars)
  summary_es: "Una reunión abierta virtual de AA en español. Cada semana la guía un coordinador, con dos oradores que son miembros de AA; … ¡Sigamos extendiendo juntos esta poderosa cuerda salvavidas!"
  summary_en: "A virtual open AA meeting in Spanish. Each week a chairperson leads it, with two speakers who are AA members; … Let's keep extending this powerful lifeline together!"
  url: "https://www.aalavina.org/podcast"   # La Viña's page for it: the card's "Details on aalavina.org" — exactly so, no "/" at the end
  source: "Official La Viña flyers shared with the committee: November 2026's, and the newest one, …"
  flyer_match: "reuni[oó]n abierta de la vi[nñ]a|la vi[nñ]a open meeting"
```

| Key | What it accepts |
|---|---|
| `enabled` | `false` (or deleting the block) takes the card off the site |
| `title_es`, `title_en`, `summary_es`, `summary_en` | shown exactly as written — never machine-translated. The summaries' last sentence ("¡Sigamos extendiendo juntos esta poderosa cuerda salvavidas!" / "Let's keep extending this powerful lifeline together!") is the sign-off under both cards on `/meetings/`, so the La Viña card leaves it out (`committee.weekly.closing`): keep it last, word for word |
| `day` | English or Spanish; the first three letters count (`thursday`, `Jueves`, `jue`) |
| `time` | `"12:00"`, `"12 p. m."`, `"Noon"`, `"mediodía"`, `"11 a. m."`, even an unquoted `12:00` |
| `timezone` | a time-zone name such as `America/New_York` (the default) or `America/Chicago` — **not** `Eastern` |
| `starts` | the first meeting, `"YYYY-MM-DD"`; until then the card says "Starts …". Also the first date of its weekly entry in `/events.ics` and `/es/events.ics` (since round 36). A date that is not on `day` → the first real meeting day is used. A day that does not exist (`"2026-11-31"`) or other text → ignored (the card shows the next meeting day) and a note on `/status/`; the rest of the update goes on as usual (since round 39) |
| `zoom_id` | 9–11 digits, shown grouped ("871 2036 8287") |
| `zoom_url` | the full Zoom link of that meeting ID, as Zoom gives it, ending with its `?pwd=…` part (delete anything after it, such as `&omn=…` or `&from=addon`); another room's link, more after the `?pwd=…` or anything else → the plain link and a note on `/status/`; `""` → the plain link |
| `passcode`, `url`, `source` | shown or linked as written |
| `flyer_match` | a regular expression (capitals ignored) that finds the flyer in the committee's Drive folder `flyers/` → its picture and a "View flyer" button on the cards of `/meetings/` and `/events/`. Several files match → the newest one (since Nov 12, 2026: the flyer without a month, "Reunión abierta de La Viña - todos los jueves, 11 a. m. hora del Centro (mediodía del Este), por Zoom"; its older edition is in the Drive's private folder) |

Checked with `lavina_item` (as of Oct 2, 2026): the real block gives "Jueves, 12 p. m. (hora del
Este)", **11 AM Central**, next meeting Nov 5, 2026. `time: "11 a. m."` → 10 AM Central.

> Note: if `day` or `time` is not understood (for example `"25:00"`), or `timezone` is not a real
> time-zone name (for example `"Eastern"`), the La Viña card **silently leaves the site** in the quick
> run of that save (which reads this block again). The only trace is a warning line in the run's log
> ("lavina_weekly_open: … — item left out") — nothing on `/status/` and nothing in the run summary. After
> editing this block, look at `/meetings/#weekly-open` a few minutes later.

**How often.** Both meetings: the full daily update — and the quick run of a save that changed
`lavina_weekly_open`, `grapevine_weekly_open` or `sources.grapevine.weekly_open` (or `sources.grapevine.base`), so an edit to the La Viña
block (time, Zoom, `enabled: false` …) shows a few minutes after you save. `flyer_match` is read by the page
itself and follows at the quick rebuild in any case.

**Where it shows.** `/meetings/#weekly-open` · `/es/meetings/#weekly-open` — the one place with the
Zoom details, the page language's meeting first, at the top of the page (right under *New to AA?*). A card
each on `/events/#ev-weekly` (every week: the next date, **Join on Zoom** — the same full link —, Meeting details →
`/meetings/#weekly-open`, Add to calendar — no Zoom ID or passcode written out). Since round 36 (November 2026) also the
calendar feeds `/events.ics` · `/es/events.ics`: one entry per meeting that repeats every week at Noon Eastern, with
the words, Zoom details and `UID` of the meeting's own calendar file (`/meetings/weekly-open-gv.ics`, `-lv.ics`) and no
reminder ([Flyers and events §11.3](flyers-and-events.md#113-what-goes-into-the-calendar-files)); not in the month
files or Home's "Upcoming events". One line on the home page, on `/listen/` and on
`/watch/`; on `/listen/` also the show card of each meeting's recordings, with its own day ("Live on Zoom:
Thursdays") and language; `/accessibility/#phone` and `/offline/` (joining by phone with these IDs); `/monthly/`
posters; the GV/LV report; the presentations; search; the booth display ("Meetings you can join", with the Zoom
meeting ID). Never "new".

**Code pointers.** [`scripts/sync/weekly_open.py`](../scripts/sync/weekly_open.py) → `parse_page`,
`build_item`, `lavina_item`, `with_lavina`, `carry_join_details`, `join_link` / `with_join_link` (the full
links); `build_data.py` →
`weekly_open_items` (Grapevine always first); display `eleventy/filters/committee.js` → `cmWeeklyAll`,
and `src/pages/meetings.njk`. Tests: `tests/test_sync_pipeline.py`, `tests/test_weekly_open.py`,
`tests/test_r26c_weekly_link.py` (the full links and the two flyers).

---

### 3.12 Record your story by phone

**What it reads** — 3 pages a day: Grapevine's Audio Project `https://www.aagrapevine.org/audio-portal`,
and La Viña's `https://www.aalavina.org/graba-tu-historia` with its instructions page. From them: the
phone number, the keys to press, the length, the e-mail address for recordings (protected addresses
are decoded), the accepted formats, the "no speaker recordings" note and Grapevine's story playlists.
Only North American numbers are read (`Call 559-726-1216 or (559) 670-1601` → +15597261216,
+15596701601).

**Settings:**

```yaml
sources:
  grapevine:
    audio_project: "/audio-portal"
  lavina:
    record_story: "/graba-tu-historia"                        # read
    record_instructions: "/instrucciones-graba-tu-historia"   # read
    record_tips: "/consejos-de-grabacion"                     # only linked
    record_topics: "/temas-sugeridos"                         # only linked
    sample_audio: "/audio-de-muestra"                         # only linked
links:
  gv_audio_project: "https://www.aagrapevine.org/audio-portal"   # links on /contribute/
```

**Real data (October 2026):**

| | Grapevine | La Viña |
|---|---|---|
| phone | (559) 726-1216 | (559) 670-1601 |
| keys | record 1 · finish # · save 1 · permission 2 | record 1 |
| length | 6–8 minutes | up to 7 minutes |
| recordings by e-mail | webcoord@aagrapevine.org (WAV, MP3) | lveditorial@aagrapevine.org (WAV, MP3) |

**How often.** The full daily update — and the quick run of a save that changed `sources.grapevine.audio_project`,
a `sources.lavina.record_*` page or a site's `base`. Each magazine stands alone: a page that cannot be read, or
is missing a number, key or e-mail, keeps that magazine's previous data and marks the source failed —
the site never shows half-read steps. If only La Viña's instructions page fails, the source still
counts as updated and the run summary shows a Note.

**Where it shows.** `/contribute/#record` · `/es/contribute/#record` — the two story-line cards, and above them
the story recorder (`#recorder`, `src/_includes/partials/story-recorder.njk`), which reads the same data: each
magazine's length (`minutes_min` / `minutes_max`: the live bar, the warnings, a take's "too short" / "too long"),
Grapevine's address (`gv.email`) and La Viña's permission sentence (`lv.permission_text`, in "What to say first"
and in the e-mail). La Viña's address is `links.lv_email_editorial` in `config/site.yml` (else `lv.email`), the
same rule as the cards. Without a magazine's data the recorder still records (every take stops at 10 minutes) and
points to the official page for the address. Also `/monthly/`; the GV/LV report; the presentations. `/listen/`,
`/watch/` and `/accessibility/` link to it. Since October 2026 the recorder also takes its optional topic list from
the editorial calendar ([3.10](#310-editorial-themes-and-deadlines)), and its folded panel *Having trouble? Check
this device* writes a short report of what the phone and its browser can do (never a recording, a topic, a name or
what was typed) that the member can copy or e-mail to `site.contact_email`; nothing goes until the member sends it.

**Change it.** The numbers and addresses are never typed by hand: a new length or address on the official
page reaches the cards and the recorder with the next update. The **wording** of the steps is the site's own, in
both languages: `src/_i18n/community.json`, keys `community.rec.*`, and `community.recorder.*` for the recorder
(see [Translations](translations.md)); La Viña's address for recordings is `links.lv_email_editorial`. The
recorder's own numbers — 8 takes, the stop at 10 minutes, MP3 at 128 kbps — are `LIMITS` in
`src/assets/js/recorder-core.js`; there is no time limit on the device: takes stay until the visitor deletes them
(README → *The story recorder*).

**Code pointers.** [`scripts/sync/audio_project.py`](../scripts/sync/audio_project.py) → `parse_gv`,
`parse_lv`, `parse_lv_instructions`, `phones`; `build_data.py` → `AUDIO_FIELDS` and
`build_audio_project` (only the listed fields, each re-checked: a dialable +1 number, keys 0–9 # *, a
real e-mail address). Test: `tests/test_audio_project.py` (the recorder: `tests/test_recorder_core.py`,
`tests/test_recorder_page.py`, `tests/test_recorder_store.py`).

---

### 3.13 Grapevine meetings from the intergroup lists

**What it reads.** Once a day, the public "12 Step Meeting List" of 8 intergroups and central offices —
the same eight lists the Rowlett Group's meetings page combines: in or at our Area the Dallas
Intergroup, the Fort Worth Central Office, the Tyler Central Service Office, the Spanish-speaking Dallas
office and District 71 (Abilene); nearby the Arkansas Central Office, OKC Intergroup and Northwest Texas
Area 66. It keeps every active meeting whose types include **GR** (Grapevine), shows a meeting listed
by two offices **once**, and decides "our Area" or "nearby" from the meeting's city and your county
list.

**Only public details are copied:** name, day, time, place, address, map position, region, meeting
types, in person / online / hybrid, and the link to the meeting's page on the office's site. Never
phones, e-mails, contact names, Zoom links or passwords, notes, payment or edit links. A place name
that contains a phone number or an e-mail address is dropped.

**Settings** (one office shown; all eight are in `config/site.yml`):

```yaml
meetings:
  enabled: true
  type: "GR"                                   # the meeting-list code for Grapevine meetings
  area_label: { en: "Our Area (NETA 65)", es: "Nuestra Área (NETA 65)" }
  feeds:                                       # order = order on the page
    - id: tyleraa
      name: "AA Central Service Office, Tyler"
      site: "https://www.tyler-aa.org"
      page: "https://www.tyler-aa.org/meetings/"
      methods: ["page"]                        # its robots.txt does not allow the JSON list
      lang: en
      in_area: true
      region_label: { en: "East Texas (Tyler)", es: "Este de Texas (Tyler)" }
```

| Key (per office) | What it does |
|---|---|
| `id`, `name`, `site` | who the office is |
| `feed` | the office's JSON meeting list (`…/wp-admin/admin-ajax.php?action=meetings`) |
| `page` | its public meetings page (default `<site>/meetings/`), read when the list cannot be |
| `methods` | the order to try: `["feed", "page"]` by default |
| `key_env` | the name of an optional GitHub secret with the office's key (`TSML_KEY_AADALLAS`, `TSML_KEY_FORTWORTHAA`) |
| `feed_obf`, `key_const` | the keyed list address, hidden the Rowlett way (see below) |
| `lang`, `in_area` | the office's language; `in_area: true` = a Texas city that cannot be matched still counts as our Area |
| `region_label` | the group name for this office's meetings outside our Area |
| `add_types` | types added to every meeting (`["S"]` = in Spanish) |
| `region_types` | types added to one region's meetings, e.g. `{ "NWA Spanish Speaking GRPS": ["S"] }` |
| `enabled: false` | switches this office off |

**Keys.** Dallas and Fort Worth answer their full list only with a key. Each run tries: (1) the GitHub
secret named in `key_env`; (2) `feed_obf` in the settings — the full address with its key, written
backwards and then base64, exactly as the Rowlett Group's page stores it (this only keeps it from
casual reading; it is **not** encryption); (3) the Rowlett Group's page itself. A refused key is skipped
with a Note. Without any key, the office's public page is read instead. No key is ever written anywhere
in plain text — data, logs and messages show `key=[redacted]`.

- **An office gave out a new key:** either add it as the secret (needs the **NETA65** admin account),
  or, on a computer with the repository, run
  `python -m scripts.sync.meetings --obfuscate "<the full list address with the new key>"` and paste
  the printed value into that office's `feed_obf`.

**Real data (October 2, 2026):** 23 meetings — 13 in our Area, 10 nearby (2 Arkansas, 8 Oklahoma City). Two offices
gave Notes ("Alcohólicos Anónimos Dallas: feed: … did not answer"; "OKC Intergroup: feed: the answer is
not a meeting list (not JSON)"); their earlier meetings were kept.

**How often.** The full daily update — and the quick run of a save that changed the `meetings:` block,
`spotlight.neta65_counties` or `data/geo/texas_places.json`. An office that fails keeps its previous meetings (a Note);
the source is marked failed only when no office at all could be read.

**An office whose list cannot be read** (the owner's rule, November 28, 2026: "we keep looking at the feed even if
they can't be read and we keep the last good list as well"). Every run that reads meetings asks **every** office
again — one that failed yesterday too — and an office that cannot be read keeps its **last good list**, however old
it is: there is no time limit. Its last good read (`updated` of its row in `data/raw/meetings.json` → `feeds`, and in
`data/site/meetings.json` → `sources`) stays as it was, so the pages can say since when: `/meetings/` (under *Where
this list comes from*) and the meetings row on `/status/` (also when no office at all could be read and the row
says *Failed*, on a wide screen and on a phone) show, for each such office, "We haven't been able to
update {office} since {date} — showing its last good list." / "No hemos podido actualizar {office} desde el {date};
mostramos la última lista que pudimos leer." (the day in Central time). With no good read on record: while the office
still has meetings from an earlier read, the same line without the date ("We haven't been able to update {office} —
showing its last good list." / "No hemos podido actualizar {office}; mostramos la última lista que pudimos leer.");
with no list at all, only "We haven't been able to read {office}'s list yet." / "Todavía no hemos podido leer la
lista de {office}." (`committee.gvm.failed_since` / `failed_nodate` / `failed_never` in `src/_i18n/committee.json`,
`officesDown` in `eleventy/filters/committee.js`).

**Bot checks** (since October 2026). Some offices' sites answer robots with a challenge page meant for browsers
(HTTP 202 from SiteGround or Amazon's bot protection, Cloudflare's "Just a moment…"). That is said plainly, once:
"Northwest Texas Area 66: nwta66.org answered with a bot check (HTTP 202) — nothing is wrong on our side; the last
good list is kept" (in the run summary's *Notes* and on `/status/`). Nothing to do; the site never tries to get
around it. (nwta66.org has answered this way since early October 2026; its last good list is from 3 October.) A
challenge is no longer mistaken for a refused key either.

**Meetings past midnight.** A meeting whose end is earlier than its start (`23:00`–`00:30`) ends the next morning
when it lasts at most 3 hours; an end that would make it longer is dropped, as before.

**Where it shows.** `/meetings/#grapevine-meetings` · `/es/meetings/#grapevine-meetings` — their one
home: our Area first, then each nearby region in your order, with filters for place, day, in person /
online and "include nearby areas". A *Grapevine meetings near you* button in the home page's *Upcoming events*
(while our Area has one), `/monthly/`, the GV/LV report, the
orientation, and the search (one result per group and place: a group that meets several times a week
is one result). The offices themselves (not their meetings) are also the "AA offices in our Area" buttons of the
*New to AA?* card at the top of `/meetings/` (each office with `in_area: true`, by its own `site`):
[Settings §3.9](settings.md#39-meetings--grapevine-meetings-near-us).

#### Switch an office off, add one, change the groups

| You want to … | Do this | Takes effect |
|---|---|---|
| Hide every meeting of one office | `enabled: false` in its block (or delete the block) | quick rebuild after saving |
| Hide the whole Grapevine meetings list | `meetings.enabled: false` — the Meetings page then leaves the whole section out, with its "Find a Grapevine meeting" button, and the district report on `/monthly/` leaves out its "Grapevine meetings near us" part (since round 39; before, the page said the list "isn't available right now" and the report linked to it) | quick rebuild after saving |
| Rename a group or reorder the nearby groups | `region_label`, `area_label`, the order of `feeds` | quick rebuild after saving |
| Add an office | add a block with `id`, `name`, `site`, `feed` (or `page` + `methods: ["page"]`) … | the quick run of that save (it reads the lists again because `meetings:` changed) |
| Change which counties are "our Area" | `spotlight.neta65_counties` ([3.2](#32-where-a-writer-is-from-the-spotlight)) | the quick run of that save (worked out when the lists are read, and that run reads them) |

**Code pointers.** [`scripts/sync/meetings.py`](../scripts/sync/meetings.py) → `settings`,
`read_office`, `to_record`, `dedupe`, `area_of`, `build_site` (copies only the fields in `EXTRA_KEYS`
and `SITE_KEYS`), `redact`, `obfuscate`; display `eleventy/filters/committee.js` → `cmGvMeetings`, and
`src/pages/meetings.njk`. Test: `tests/test_meetings.py`. More: README
[section 10](../README.md#10-optional-upgrades) ("Meeting-list keys").

---

### 3.14 The committee meeting

**What it is.** Not a fetcher: the dates come from the `meeting:` block — "the Nth weekday of every
month, from–to, Central time", daylight saving included.

```yaml
meeting:
  week_of_month: 3          # 1–5, or -1 for "the last one"
  weekday: "wednesday"
  start: "19:00"            # 24 h, Central time
  end: "20:00"
  platform: "Google Meet"   # the pages' words: "Join on Google Meet", "Monthly on Google Meet" (left out: Zoom)
  online_url: "https://meet.google.com/rva-tmst-vdb"   # the link to join (an older zoom_url: line still counts)
  meeting_id: "rva-tmst-vdb"   # the meeting code (letters: "Meeting code"; a Zoom ID's digits: "Meeting ID")
  oiaa_listing: "https://aa-intergroup.org/meetings/neta-65-grapevine-la-via-committee/"   # our listing in OIAA's
                            # meeting directory: linked on /meetings/ (empty: no link) — nothing is read from it
  chair_title: "Grapevine / La Viña Chair"
  chair_email: "grapevine@neta65.org"
  note: "All AA members are welcome to attend. No registration required."      # who may come
  note_es: "Todos los miembros de AA pueden asistir. No hace falta registrarse."
  skip_dates: []            # e.g. ["2026-12-16"] — dates that do not happen
  flyer_match: "committee meeting *[-–—] *(flyer|guest speaker)"   # its flyers (the Drive's flyers/ folder)
  speaker_until: "19:30"    # the guest speaker's part ends by then (then events, offers, topics and sharing)
  speakers:                 # one block per meeting, from January 2027
    - date: "2027-01-20"
      name: "Rick W."       # first name and last initial only
      confirmed: true       # for the chair only
      position: "…"
      position_es: "…"
      topic: "…"
      topic_es: "…"
```

No `passcode:` (Google Meet has none) and no phone dial-in: `phone_access:` holds the weekly open meetings' Zoom
numbers only ([Settings §3.8](settings.md#38-phone_access--joining-by-phone)).

**What the site understands** (checked with `meeting_rule` and `check_skip_dates`):

| You write | The site uses |
|---|---|
| `weekday: "wednesday"`, `"Wednesday"`, `"miércoles"` | Wednesday |
| `weekday: "saturday"` or `"sábado"` | Saturday |
| `weekday: "Saturdays"` (plural) or `"sat"` | **Wednesday** — not understood, and no warning |
| `week_of_month: 3` / `-1` | the 3rd / the last one of the month |
| `week_of_month: "second"` or `6` | **the 3rd** — not understood, and no warning |
| `start: "19:00"`, `"7:00 PM"`, `"7pm"`, `19`, or an unquoted `19:00` | 7:00 PM |
| `start: "19.30"` | 7:30 PM |
| `start: "noon"` or `"25:00"` | 7:00 PM (the default) |
| `end` missing, or not after `start` (e.g. `"18:00"`) | one hour after the start |
| `end` earlier than `start`, at most 12 hours later (`start: "22:00"`, `end: "01:00"`) | the next morning, 1:00 AM, everywhere since October 2026: the sync's `data/site/events.json`, every page (`/events/`, `/meetings/`, the home page, the monthly toolkit: "10:00 PM – 1:00 AM CDT"), the calendar files, both countdowns and the e-mail digest (every copy of the rule uses the same `overnight` test, `eleventy/central-time.js` for the pages) |
| `skip_dates: ["2026-12-16"]` | the December meeting is left out |
| `skip_dates: ["2026-12-17"]` | ignored + Settings problem: skip date "2026-12-17" is not the 3rd Wednesday of its month — ignored (that month's is 2026-12-16) |
| `skip_dates: ["Dec 16"]` | ignored + Settings problem: skip date "Dec 16" is not a date like "2027-01-09" — ignored |

> Note: the committee meeting is strict on purpose — the pages also compute the dates in the visitor's
> browser, and both must agree. Monthly events under `recurring_events:` are forgiving ("Saturdays",
> "2nd", "second", "last" all work there): see [Flyers and events](flyers-and-events.md).

With the settings of November 2026 the next meetings are **Nov 18 and Dec 16, 2026, then Jan 20 and Feb 17, 2027,
7–8 PM Central**; the first guest speaker is on January 20, 2027 (November 18 and December 16 have none).

**The guest speakers** (`speakers:`, since November 2026): each block is checked as the skip dates are — its date
must be a meeting day by the rule and not a skip date, its name a first name and a last initial ("Rick W.", no
second speaker for a date); a block that fails is left out and named under *Settings problems* (`status.json` →
`problems.meeting`); one without a topic is shown without it, and noted. The sync (`meeting.meeting_speakers`) and
the pages (`committee.js` `meetingSpeakers`) read the list with the same rules and the same notes. A speaker of the
next 45 days (`SPEAKER_CONFIRM_DAYS`) without `confirmed: true` is a reminder for the chair (*Reminders* in the run
summary, `status.json` → `reminders`, `build_data._speaker_reminders`). Each committee meeting in `events.json` then
carries its speaker (`extra.speaker`: name, position and topic in both languages — never `confirmed`) and two more
sentences in its summary ("Guest speaker: Rick W. — “…”. The guest speaker's part ends by 7:30 PM; then coming
events, workshop requests, special offers, magazine topics and GVR and RLV sharing until 8:00 PM." — the words of
`committee.meeting.speaker_until`, `build_data._SPEAKER_UNTIL`); its title, its times (7:00–8:00 PM) and its id
(`ev:committee:<date>`) stay as they are. Never in what search engines read, never in a calendar reminder. Every key:
[Settings §3.2](settings.md#the-guest-speakers-speakers).

**The meeting's flyers** (`flyer_match:`): the newest file of the Drive's `flyers/` folder whose name matches —
one named with the meeting's month ("January 2027 Committee Meeting - guest speaker") for that month, else the
undated "Committee Meeting - flyer" — is each date's flyer (`build_data.series_flyers` with `category="flyers"` +
`pick_flyer`, as for a monthly series); a month-only name makes no event of its own
([Settings §3.2](settings.md#the-meetings-flyers-flyer_match)).

**`platform` and `note`** (since October 2026 both are used): `platform` is the name the pages give the meeting place
("Join on Google Meet", "Monthly on Google Meet", "on Google Meet" in the calendar entries, the share kit, the
presentations' closing slide), Zoom when left out; the dial-in section and the weekly open meetings always say Zoom (Zoom's own). `note` /
`note_es` is who may come: the first sentence of *Who can come* on `/meetings/` and the end of the meeting's calendar
descriptions (`/events.ics`, the Google and Outlook links, the home page's "add to calendar"). Change both together:
without `note_es`, the Spanish pages show the English note (only the meeting's entries in `data/site/events.json` get a
machine translation).

**The reminder in a downloaded calendar file** (since October 2026). The meeting's "Add to calendar → Apple /
Outlook (.ics file)" (in the menus on `/meetings/` and `/events/`), the home page's **Add to calendar** button (its
next-meeting card has no menu: the button downloads the `.ics` file at once) and the month files carry one
reminder, 1 hour before. Its words are the meeting's title only: the Google Meet link, the meeting code and the
guest speaker stay in the description and never appear in the reminder. The subscribed feeds `/events.ics` · `/es/events.ics` have no reminder
([Flyers and events §11.3](flyers-and-events.md#113-what-goes-into-the-calendar-files)).

**When.** The quick rebuild after you save: the dates are rebuilt in every run, and the pages compute
them too.

**Where it shows.** `/meetings/#committee-meeting` · `/es/meetings/#committee-meeting` (countdown,
"add to calendar"), the home page's next-meeting card, `/events/` and the calendar feeds `/events.ics`
· `/es/events.ics`, `/monthly/` and its posters, the QR posters, `/accessibility/#phone` (that our meetings on
Google Meet have no number to call), and the booth display ("Meetings you can join": its monthly rule, Google Meet
and the meeting code). Since October 2026 also: the *Pass it on* welcome message on `/gvr/#pass-it-on` (the next date, moving on by
itself after each meeting), the Area report's committee meetings (`/monthly/#report` → For: Area) and the committee
meeting deck's *Agenda & notes* ([Presentations §3.22](presentations.md#322-the-chairs-paperwork-agenda--notes)).

**Code pointers.** [`scripts/sync/meeting.py`](../scripts/sync/meeting.py) → `meeting_rule`,
`parse_hhmm`, `check_skip_dates`, `check_starts`, `upcoming_rule_dates`, `window_meetings`, `window_months`,
`meeting_speakers`, `speaker_until`; `build_data.py` → `committee_meetings` (into `events.json`, with
`speaker_sentences` and the flyers: every date the pages list — this month and the months after it through
config/site.yml `events_until`'s month, at least the `MEETING_MONTHS_AHEAD` (12) after it and at most
`WINDOW_MONTHS_MAX` (60): on November 13, 2026 with `"2028-12-31"`, 26 dates, Nov 18, 2026 … Dec 20, 2028 —,
worked out the same way as `committee.js` `meetingMonthsAhead`, so the last date listed has its flyer too),
`meeting_notes` (`problems.meeting`), `_speaker_reminders`; `src/_data/meeting.js` (each upcoming date's
`speaker`); `eleventy/filters/committee.js` → `meetingDates`, `meetingJoin` (the filter `cmJoin`: platform, link,
the code or ID with its label, a passcode, dial-in), `meetingSpeakers`, `meetingSpeaker`, `meetingSpeakerUntil`,
`meetingSpeakerNotes`, `meetingMonthsAhead`. Tests: `tests/test_build_times.py`, `tests/test_recurring_events.py`,
`tests/test_events_feeds.py`, `tests/test_r20_meeting.py`, `tests/test_r24_meeting_window.py`,
`tests/test_r30_horizon.py`.

---

### 3.15 GV/LV event calendars

AA Grapevine runs one event calendar for both magazines. In the full daily update,
[`scripts/sync/events_external.py`](../scripts/sync/events_external.py) reads it (through the sites'
sitemap) and keeps Texas events and Spanish-language online events for `/events/`. It is covered with
the other events in [Flyers and events](flyers-and-events.md). Its row on `/status/` is "GV/LV event
calendars".

Since October 2026:

- **"In Texas"** uses the curated lists of `scripts/sync/geo.py`: a state written in the address wins; then Texas,
  Tejas or TX in the place or the title; then any other state, province or country named there (Florida, Georgia,
  Chile …) means not Texas (street names such as "Florida Ave" do not count); a city alone counts only when it is on
  geo.py's short lists of unmistakable Texas cities (`NETA65_BARE`, `TEXAS_BARE`: Dallas, Fort Worth, Houston,
  Plano …), never a name other states share (Gainesville, Greenville, Midland, Odessa, Denton, San Antonio). So
  "Hilton University of Florida Conference Center, Gainesville" is no longer a Texas event.
  Since round 39 a state whose name is also an everyday word or a Texas place (Montana, Nevada, Colorado, Virginia,
  Washington; Mexico's Hidalgo, Durango, Sonora …) counts where it can only be the state — "Colorado State
  Convention", "Colorado Area 10 Fall Assembly", "Convención Hispana de Colorado", "estado de Hidalgo" — so such an
  event in Frisco, Colorado or Plano, Montana is not listed as a Texas one; "Sierra Nevada Night", "Colorado City"
  and "Washington Ave" still say nothing. "Texas" or "Tejas" as the name of a street or a group ("1234 Texas Ave,
  Shreveport", "Calle Texas", "Grupo Tejas, Oklahoma City") says nothing either: the city decides ("1234 Texas Ave,
  Houston" is still Houston). And a Mexican state or a country in a group's or a venue's own name ("Grupo
  Chihuahua, Fort Worth", "Salón Jalisco, Dallas", "Aniversario del Grupo Nuevo León") is the group's name, not where
  the event is; a title about another place ("Arkansas State Convention" in Texarkana) still means not Texas.
- **A date without a clock time is an all-day event** (it used to show as starting at midnight), and an end at
  midnight makes the day before its last day.
- **A long event stays listed until its last day**: an event that started up to 31 days ago (`LONG_EVENT_DAYS`)
  is kept while it runs (events longer than two days used to vanish while still running). Since round 39 an event
  moved to a later day, whose page keeps its old address and date ("/get-involved/events/2026-09-12/…" now says
  February 12, 2027), stays listed until it is over (it used to drop out a month after the old date).
- **One "page not found" is not the end** (since round 39): an event page the calendar still lists that answers 404
  (being edited, a deploy in progress) keeps its event on `/events/` and is asked again the next night; only a second
  404 at least a week after the first removes it (`GONE_AFTER_DAYS`), and even then the page is asked again every 3
  days while the calendar lists it, so it comes back if it answers. Before, one 404 removed the event until it was
  over. An event taken off the calendar (no longer in the sitemap) still leaves at once. `stats.missing` counts the
  pages waiting for their second check.
- **The written date of a page without structured data is read whole**, a range of days too ("October 2 - 4,
  2026", "Oct. 30 – Nov. 1, 2026", "del 2 al 4 de octubre de 2026"), day first on aalavina.org. A date in numbers
  only that could be read two ways is read the way that gives the first day in the page's own address
  (`/get-involved/events/2026-10-02/…`); when neither reading does, the site's own order stands (La Viña: day first) and the run
  summary's *Notes* (and `/status/`) say so: "lavina event <slug>: “10/05/2026” could be read two ways and neither
  gives the date in the page's address (2026-10-02) — read as 2026-05-10. Check the event's date".

---

### 3.15b The Area's e-mails (since December 2026)

**What it reads.** One page: NETA 65's Mailchimp "Email Campaign Archive" (`sources.area_emails.archive_url`), which
lists the Area's newest 20 e-mails — the day each was sent and its subject, linking the e-mail itself on Mailchimp.
[`scripts/sync/area_emails.py`](../scripts/sync/area_emails.py) asks for it ONCE a run (no retry, the committee
bot's User-Agent) and never opens an e-mail. It **keeps every e-mail it has seen**, up to 300, so the site's list
grows past the page's 20: an e-mail that falls off the Area's page stays on ours (it still opens at its link).
(Mailchimp's robots.txt asks robots to stay away from its archive pages — it keeps search engines out. The site reads
only this one public page of the Area's own list, as the owner asked; an empty `archive_url` stops it.)

**Settings:** `sources.area_emails` — `archive_url`, `subscribe_url` (the **Get the Area's e-mails** button), `show`
(how many before **Show all N**) — [Settings §3.6](settings.md#36-sources--what-the-robot-reads).

**How often.** The nightly full update and the midday and evening refreshes (`REFRESH_ALSO` in
`scripts/sync/run_all.py`): an e-mail the Area sends in the morning is on `/bulletin/` the same day. Not the morning
refresh (it stays lean for its 5:30 AM goal) and not a plain save — except a save that changed `archive_url` or the
module itself (`scripts/ops/push_modules.py`).

**Where it shows.** `/bulletin/#area-emails` · `/es/bulletin/#area-emails` (**The Area's e-mails** / **Correos del
Área**, after the committee's posts), newest first, "New" for 7 days; the subjects stay in English (the Spanish page
says so once). Stay updated (`/stay-updated/#email`) has the sign-up button and a link to the list. Since round 51
each e-mail is also on **What's New** (`/whats-new/`, under the **Bulletin** chip: "Area e-mail" / "Correo del Área",
on the day it was sent, its subject opening the e-mail on Mailchimp — in English on `/es/whats-new/` too, marked so)
and in the RSS feeds (`/feed.xml`, `/es/feed.xml`). Not in the monthly digest's lists. The row **The Area's e-mails
(NETA 65's Mailchimp archive)** on `/status/`.

**A bad day.** A page that does not answer, lists nothing or is not the archive page deletes nothing: the e-mails
kept stay on the site, and the row says *failed* with the reason (`stats.warnings` also names rows that link
somewhere that is not Mailchimp — left out — and rows without a day the site can read). A row whose link leaves
Mailchimp's addresses (eepurl.com, campaign-archive.com, mailchi.mp, list-manage.com) is never shown.

**Hide one e-mail.** Delete its item from `data/raw/area_emails.json` — but the next run adds it again while the
Area's page lists it; to keep one off for good, ask the Area to remove it from the archive (Mailchimp: the campaign's
*Show in archive*), then delete it here.

---

### 3.15c The committee's e-mails (since December 2026)

**What it reads.** One page: our own Google Group's (`links.google_group`, the very address the pages link). Anyone can
read it without signing in, and only the committee posts there. It lists about 30 conversations, the newest first (pinned
ones on top). [`scripts/sync/group_emails.py`](../scripts/sync/group_emails.py) asks for it ONCE a run (no retry, the
committee bot's User-Agent, robots.txt respected) and never opens an e-mail. It **keeps every e-mail it has seen**, up to
300, so one that falls off the group's page stays on ours.

**What it keeps.** The subject, the day and time, and the link — nothing else, because the site's data is public: never who
sent it, a picture, an e-mail address or a line of the text. (An address written in a subject shows as "…".)

**Settings:** `links.google_group` (the group) and `sources.group_emails` — `read` (`false` stops the reading), `show` (how
many before **Show all N**) — [Settings §3.6](settings.md#36-sources--what-the-robot-reads). The group itself must let
**Anyone on the web** view its conversations (Google Groups: *Group settings → Who can view conversations*).

**How often.** Like the Area's: the nightly full update and the midday and evening refreshes, so an e-mail sent in the
morning is on `/bulletin/` the same day. Not the morning refresh, and not a plain save — except a save that changed
`links.google_group`, `read` or the module itself.

**An e-mail waiting under Pending is not listed.** When the group holds an e-mail for approval, it is not public yet, and
the group's page does not show it. Approve it in the group; the next update lists it, with the day and time the group
gives it. (The monthly digest too, when it goes to this group and the group holds it for approval.)

**Where it shows.** `/bulletin/#committee-emails` · `/es/bulletin/#committee-emails` (**The committee's e-mails** /
**Correos del comité**), after the posts and right above the Area's, newest first, "New" for 7 days; the subjects stay as
written (the Spanish page says once that the e-mails are in English, most of them with a part in Spanish). Stay updated
(`/stay-updated/#groups`) links the list from the e-mail group's card (**Past e-mails**). Each e-mail is also on **What's
New** (under the **Bulletin** chip: "Committee e-mail" / "Correo del comité", at the time it was sent) and in the RSS
feeds. Not in the monthly digest's lists. The row **The committee's e-mails (Google Group)** on `/status/`.

**Take one e-mail off.** Delete the conversation in the Google Group (as an owner or manager of it). The next update that
reads the group takes it off the site too — the Bulletin, What's New and the RSS feeds. Three cases to know:

- **It was the only one:** a page that suddenly lists nothing may also be a bad moment at Google, so the e-mail stays
  until a read at least 12 hours later says the same (the row on `/status/` shows *Failed* with that reason meanwhile).
- **You deleted most of a long list at once** (more than half of 10 or more): the site holds them back for 12 hours too
  ([3.17](#317-safety-nets-a-bad-day-at-a-source)).
- **It is older than every e-mail the group's page still lists:** the page no longer tells whether it is there. Delete it
  in the group, then also delete its item from `data/raw/group_emails.json`; it does not come back.

**Another group.** Put the new group's address in `links.google_group`. With the first good read of the new group the old
one's e-mails leave the site (their links lead to the old group).

**A bad day.** A group that does not answer, asks for a sign-in, or a page in a form the robot does not know deletes
nothing: the e-mails kept stay on the site, and the row says *failed* with the reason. When it stays so, open the group in
a private browser window: if it asks you to sign in, its *Who can view conversations* setting was changed. If it opens,
either Google changed the page, and `parse_group` in the module needs a new look, or Google refuses the site's robot (the
reason then says HTTP 403 or 429); both are for whoever helps with the website.

---

### 3.16 The Texas writers archive (content/archive)

**What it reads.** Nothing online. [`scripts/sync/writers_archive.py`](../scripts/sync/writers_archive.py) reads
the two exports of the magazines' online archives that the owner keeps in the repository folder
`content/archive/` (`aagrapevine_archive_2026-10-04.csv`, 35,942 rows; `aalavina_archive_2026-10-04.csv`, 3,607
rows), keeps the rows by writers from Texas (1,263 on 4 October 2026: 1,261 stories, as two were listed twice) and
saves them in `data/raw/writers_archive.json`. `build_data` joins them with every Texas story of the magazine stories source
(3.1, any age) into `data/site/writers_archive.json`.

**Settings:** the files themselves (the newest of each magazine, by the date in its name), `writers_archive:
min_rows_ratio` (0.8: a new file much smaller than the last one is not used) and `spotlight.neta65_counties`
(which writers count as Area 65, worked out again on every run).

**How often.** **Every run** (a few seconds, no request): the morning refresh, the midday and evening refreshes,
the nightly full update and every push. A push of a new file shows it about 3 minutes later.

**Where it shows.** `/published/#archive` · `/es/published/#archive` ("Texas writers through the years"), the
JSON file of the rest of Texas (`/published/texas-archive.json`), the site search
(the writers' towns and counties, never their names), and the row **Texas writers archive** on `/status/`. Its
stories never go into the 60/90-day lists, the digest or the district report.

Everything else — the names, the columns, replacing a file, the safety checks, troubleshooting — is in its own
guide: [Writers archive](writers-archive.md).

---

### 3.17 Safety nets: a bad day at a source

A source that fails keeps everything it found before ([6.1](#61-how-the-pieces-fit)). Some bad days look like
success, though: a Google Drive folder view that comes back empty, a page that answers with nothing, a data file
damaged by a hand edit. Since October 2026 these safety nets keep such a day from wiping or hiding content:

| Safety net | What sets it off | What the site does | Where you see it |
|---|---|---|---|
| **The mass-drop hold** (every source but the six below) | a source that worked suddenly finds **no items** where it had some, or **less than half** of them once it had 10 or more (`DROP_GUARD_MIN`) | keeps the missing items, while new items still come in. The next run that still misses the same items removes them — once the hold is at least 12 hours old: a run sooner than that (a push, *Run workflow* minutes later) keeps them held (since round 39), and items lost in another sudden drop while the hold is younger wait their own 12 hours — (every held item is remembered, so items lost only on that run are judged on their own); a run that finds them again ends the hold; a run that **fails** meanwhile changes nothing (since October 2026 it also puts back held items its own list misses) — only a run that works confirms. So a real removal is about half a day late | **On hold** on `/status/`: "The last update did not find {n} items that were here before. To be safe, they stay on the site until a later update confirms they are gone.", with *On hold since*; `held` in `data/raw/<source>.json` and `status.json` |
| **Drive: a folder that suddenly looks empty** | a folder (or the whole A65_GV) that held files lists none | keeps its files and waits: the next update that finds it empty again at least 12 hours after it first did removes them (its id waits in `data/raw/drive.json` → `empty_folders`). A file that comes back within 30 days is not "New" again (`removed`) | On hold; *Notes*: "1 folder(s) looked empty although they held files on the last update — their 12 file(s) stay on the site until an update at least 12 hours later confirms it", then "1 folder(s) looked empty again — their 12 file(s) were removed" |
| **A damaged data file** | `data/raw/<source>.json` cannot be read (a hand edit, a bad merge) | the file stays exactly as it is and that source **stops updating**: its module is not run, nothing is rebuilt or written over it, and every build keeps what the last build made of that source until a person restores the file from git (since October 2026; before, the source started afresh and lost its older items) | **Failed** on `/status/`: "data/raw/<source>.json cannot be read (…) — restore it from git; the site keeps the last build's items" ([Automation §9.2](automation-and-troubleshooting.md#92-resetting-something-on-purpose)) |
| **A missing data file** | `data/raw/<source>.json` was deleted (a merge, or on purpose to read the source again) while the site had items from it | every build keeps the last build's items until an update of that source works (since October 2026) | **Failed**: "data/raw/<source>.json is missing — the site keeps the last build's items until an update of this source works (or restore the file from git)" |
| **The document search** | a hub or kit page that does not answer properly; one 404; a kit page served without most of its documents; another site that does not answer; a robots.txt that answers with an error; a document that crashes the reader | hubs are checked again at every run; one 404 — or one answer without most of its documents (since round 39) — keeps a page's documents; another site is asked twice; robots.txt trouble leaves the pages for the next run — and when it kept the search from reading any page, the run counts as failed ("no page could be read: robots.txt of … did not answer properly — site down?"), so its last success stays and a week of it opens the issue; the reader runs apart, with time and memory limits ([3.3](#33-the-document-library-the-crawler)) | the run summary's *Main pages of the magazine sites that did not load*; *Notes*; the crawl's lines in the run's log |
| **A download far too big** (since round 39) | a meeting list over 25 MB, an Instagram picture over 12 MB, a podcast's artwork over 15 MB, a store picture over 10 MB, an article's picture over 15 MB (`MAX_BYTES`, `IMAGE_MAX_BYTES`, `ART_MAX_BYTES`, `ImageCache.MAX_BYTES`, `THUMB_MAX_BYTES`) | reads it no further than that size — not at all when the server already says it is bigger — and skips it (a list: that office keeps its last good list; a picture: no local copy) (`common.body_capped`; before, the whole file was downloaded first) | the meeting list: *Notes* "… sent more than 25 MB"; a picture: the run's log |
| **Instagram: a post taken down** | a post that left the listing answers "not there" twice, 12 hours apart | removes it with its picture; a login wall, a block, or embeds that do not work for one account or kind decide nothing — an answer needs a working embed of the same account and kind after it ([3.6](#36-instagram-posts-and-posts-you-add-by-hand)) | `data/raw/instagram.json` → `stats.removal` |
| **Instagram: a mistake in your list** | `content/instagram.yml` cannot be read (a YAML mistake) | keeps the posts you listed before, pictures and all, until the file is fixed (since October 2026) | *Notes*: "content/instagram.yml line N: YAML error — …" |
| **The daily quote: a strange heading** | a heading whose date is more than a year back or after tomorrow; a stored quote dated after tomorrow | the heading's date is not used (the quote counts as today's); the future quote is dropped ([3.9](#39-daily-quotes)) | *Notes* and `/status/` |
| **A bot check instead of the page** | a meeting list (HTTP 202, "Just a moment…"), YouTube ("confirm you're not a bot"), an outside calendar (HTTP 403); a meeting list whose robots.txt answers with an error or nothing | says so plainly and keeps the last good list ([3.5](#35-youtube-videos), [3.13](#313-grapevine-meetings-from-the-intergroup-lists)); for robots.txt trouble nothing is asked at all | *Notes*: "… answered with a bot check … — nothing is wrong on our side …", "…'s robots.txt could not be checked (HTTP 503) — nothing was read; the last good list is kept" |
| **The translation memory** | `data/translations/cache.json` cannot be read; a downloaded model with the wrong checksum, or one that could not be downloaded | the file is set aside as `cache.json.bad-<UTC time>` (git still has the old one); the model is not installed ([Translations](translations.md)) | *Translation problems* in the run summary (since October 2026 a heading of its own); the *Machine translation* card on `/status/` |

**The six sources the hold leaves alone** (`DROP_GUARD_EXEMPT` in [`scripts/sync/common.py`](../scripts/sync/common.py),
each with its reason): the bulletin and the events files (`announcements`, `manual_events`: a removal is the
committee's own edit), the GV/LV event calendars (`events_external`: past events leave the list, often several at
once), the editorial themes (`editorial`: their own guard, 40 % above), Instagram (`instagram`: a bad listing never
drops posts; they leave only on purpose) and the writers archive (`writers_archive`: its own guard,
`min_rows_ratio`). A source switched off in the settings (`meetings.enabled: false`) is never held either.

> **Good to know:** a big removal of your own is held too. Delete 20 of the 35 files of the Drive panel folder at
> once and the next update finds less than half: the 20 stay on the site, marked **On hold**, and leave with the
> first update at least 12 hours later (since round 39 a second *Run workflow* minutes later no longer confirms it:
> two looks minutes apart could both catch the same bad moment). Nothing to do.

**Where in the code:** `save_raw` and `is_mass_drop` in `scripts/sync/common.py` (with `DROP_GUARD_MIN` and
`DROP_GUARD_EXEMPT`); `scripts/sync/drive.py` and `drive_listing.py` (a folder that looks empty: `empty_folders`);
`UnreadableRaw` / `load_raw` in `common.py`, `run_source` in `run_all.py` and `carry_unreadable` / `Ctx.load_raw` in
`scripts/sync/build_data.py`; the crawler's `page_priority`, `_page_gone`, `prune`, `hub_report` and `run_verdict`
in `crawl.py` and `analyze_pdf_isolated` in `crawl_pdf.py`; `PoliteSession` (robots.txt) in
`common.py`; `removal_sweep` in `instagram.py`; `heading_window` in `quote.py`; `BotCheck` in `meetings.py` and
`bot_check_note` in `youtube.py`; `TranslationCache` in `translate.py`. Tests: `tests/test_sync_safety.py`,
`tests/test_crawl_safety.py`, `tests/test_instagram.py`, `tests/test_quote.py`, `tests/test_meetings.py`,
`tests/test_youtube.py`.

---

## 4. What happens next (which run, how long)

Nothing "watches" the magazine sites: the robot reads them when a run starts. A run of the **Website update**
workflow (*Actions* tab on GitHub) can start in five ways:

| Run | Started by | Usually | Reads | Until it is live |
|---|---|---|---|---|
| **Nightly full update** | GitHub's schedule, set for 07:17 UTC: 2:17 AM Central (1:17 AM in winter). It is set **4 hours early on purpose**: GitHub starts this repository's timed runs hours late. | lately starts about 9:30 AM–1:30 PM Central (4 to 12 hours late in November 2026) | every source, plus up to 40 minutes of document search | usually 12 to 25 minutes, now and then about 45 (the document search, with little left to do, takes about 3); at the very most a little over 2 hours |
| **Midday refresh** (quick) | GitHub's schedule, set for 7:07 AM Central (6:07 AM in winter), also 4 hours early | lately about 1–6 PM Central | Google Drive, the bulletin and event files, podcasts, the writers archive files, the daily quote; Instagram's removal re-check (its two profile pages and up to `recheck_per_quick_run` look-ups); the Area's e-mails and the committee's (one page each) | a few minutes |
| **Evening refresh** (quick) | GitHub's schedule, set for 3:07 PM Central (2:07 PM in winter), also 4 hours early | lately about 6–11 PM Central | the same as the midday refresh | a few minutes |
| **Quick rebuild after you save** | saving a file in `config/`, `content/`, `src/`, the code, `data/geo/`, `overrides.yml` or `glossary.yml` | right away | the same as the midday refresh but without Instagram's removal re-check and without the Area's and the committee's e-mails (each unless the save changed that source's own input: for the Area's `sources.area_emails.archive_url` or `area_emails.py`; for the committee's `links.google_group`, `sources.group_emails.read` or `group_emails.py`), **plus** the sources only the full update reads whose own input you changed (YouTube, Instagram, editorial themes, weekly open meetings, record your story, Grapevine meetings, GV/LV event calendars, the Area's e-mails, the committee's e-mails — never the magazine stories, the shop or the document search) | about 3 minutes for settings and content; about 5 when the save changed the code, which the run tests before it publishes ([Automation §4.8](automation-and-troubleshooting.md#48-the-tests-before-publishing)); allow up to 10 more minutes before every copy of the page shows it |
| **Morning refresh** | the Morning check (GitHub's hourly schedule, the main way until the 4:30 AM alarm is set up — a run that comes from 8:15 PM waits until 2 AM —; then the alarm) | before 5:30 AM Central (without the alarm, on some mornings later) | Drive (5 minutes at most), the bulletin, then the daily quote, then podcasts and the writers archive files; on the **1st** also the magazines' current-issue pages and the shop; on the **15th** the shop | about 3 minutes |
| **By hand** | *Actions → Website update → Run workflow* (your MKP715 login can do this) | when you click | all boxes empty = a full run; **skip_crawl** = quick; **morning** = morning | full: usually 12 to 25 minutes; quick: about 3 minutes |

On the 1st of the month — and after a day GitHub skipped — the Morning check also starts the full update.

**Which run reads which source:**

| Source | Full | Quick (save, midday, evening) | Morning |
|---|---|---|---|
| Podcasts | yes (+ weekly feed discovery) | yes | yes |
| Daily quote | yes | yes | yes (right after Drive and the bulletin) |
| Texas writers archive files | yes | yes | yes |
| Magazine stories | yes | – | on the 1st (current-issue pages only) |
| Shop | yes (specialty items weekly) | – | on the 1st and the 15th |
| Instagram | yes | the midday and evening refresh: its two profile pages and a part of the removal re-check (up to `recheck_per_quick_run` look-ups, no other post look-ups); a save: only when it changed Instagram's own input | – |
| YouTube, editorial themes, weekly open meetings, record your story, Grapevine meetings, GV/LV event calendars | yes | only in the quick run of a save that changed that source's own input | – |
| The Area's e-mails | yes | the midday and evening refresh (one request); a save: only when it changed `sources.area_emails.archive_url` | – |
| The committee's e-mails | yes | the midday and evening refresh (one request); a save: only when it changed `links.google_group` or `sources.group_emails.read` | – |
| Document search | yes (up to 40 minutes) | – | – |
| Committee meeting, price changes, writer's place, translations (the site data rebuild) | yes | yes | yes |

**When does my change show?**

| You change … | It shows after |
|---|---|
| `site.watch`, `site.listen`, `site.about_videos` | the quick rebuild |
| `price_changes:`, `meeting:` | the quick rebuild |
| `spotlight:` (days, scope, counties) — for the spotlight and the Texas writers archive | the quick rebuild |
| `spotlight.neta65_counties` — for the Meetings page's "Our Area" | the quick rebuild (it also reads the meeting lists) |
| a new file in `content/archive/` | the quick rebuild ([Writers archive](writers-archive.md)) |
| `sources.podcasts` (add, remove, reorder a show) | the quick rebuild |
| `sources.<pub>.quote_page` | the quick rebuild |
| `library.official_hosts` (hiding a host) | the quick rebuild (documents of a newly added host: the next document search) |
| `meetings.enabled`, an office's `enabled: false` or deleted block, `area_label`, `region_label`, office order | the quick rebuild |
| adding or changing an office (`feed`, `page`, `methods`, keys) | the quick rebuild (it reads the meeting lists again) |
| `lavina_weekly_open.flyer_match`, `grapevine_weekly_open.flyer_match` | the quick rebuild |
| the rest of `lavina_weekly_open`, `grapevine_weekly_open.zoom_url`, `sources.grapevine.weekly_open` | the quick rebuild (it reads the weekly open meetings again) |
| `content/instagram.yml`, `sources.instagram` | the quick rebuild (it reads Instagram again; pictures and captions it could not get: the next full run) |
| `links.google_group`, `sources.group_emails.read` | the quick rebuild (it reads the group's page) |
| `sources.youtube` | the quick rebuild (the channels' feeds; the complete listing of older videos: a full run, once a week) |
| `sources.<pub>.contribute`, `themes_page`, `themes_link` | the quick rebuild (it reads the editorial themes again) |
| `sources.grapevine.audio_project`, `sources.lavina.record_*` | the quick rebuild (it reads the story lines again) |
| `data/geo/texas_places.json` | the quick rebuild (the meeting lists are read again; the writers' places are worked out again anyway) |
| code in a full-update source's own script (`scripts/sync/editorial.py`, `meetings.py`, `youtube.py` …) | the quick rebuild (it runs that source again) |
| `sources.crawler`, `TITLE_OVERRIDES` and the other `crawl_rules.py` tables | the next full run |
| `sources.<pub>.magazine_hub` | the next full run (or the morning refresh of the 1st) |
| `sources.<pub>.botm`, `subscriptions`, `subscription_regions` | the next full run (or the morning refresh of the 1st / 15th) |
| `sources.<pub>.specialty`, `specialty_skip` | the next weekly read of the specialty items (up to about 7 days) |
| `data/translations/overrides.yml` | the quick rebuild |
| code in `scripts/sync/build_data.py` or `eleventy/` (e.g. [6.2](#62-hide-one-item-everywhere)) | the quick rebuild |

> Good to know: "the quick rebuild" in this table reads a full-update source again only when the save changed
> that source's own setting or its own script (`scripts/ops/push_modules.py` compares `config/site.yml` with its
> copy from before the save). A commit message that contains `[skip ci]` starts nothing. Files under `data/` (except
> `overrides.yml`, `glossary.yml` and `data/geo/`), `docs/` and Markdown guides such as this one start no
> rebuild either. Only one update runs at a time: a run started while another is going waits for it
> (it then starts from the newest data). After a run, a page can take up to about 10 more minutes to
> show the change everywhere (browser and GitHub Pages copies).

More on runs, the Morning check and the run summary: [Automation and troubleshooting](automation-and-troubleshooting.md).

---

## 5. Where it shows on the website

| Page (English · Spanish) | What the automatic sources put there |
|---|---|
| Home `/` · `/es/` | (a short page since November 2026) the next committee meeting's and the next Grapevine Meeting's cards; *Where would you like to start?* (four buttons: the writing one with the next story deadline, the subscribing one "from $… a month" once the stores' prices are known); *Pinned on the Bulletin* (only the pinned posts, two at most, and only while one is on); the daily quote card; *From the magazines* (each magazine's current cover and 3 stories from its latest issue, the featured ones first), "this month in the Shop" (while the Book of the Month offer is on) and the *Write for the magazines* line (the themes and deadlines; the deadlines calendar while a deadline is open); *Listen & watch* (the newest episode, which plays there, beside *More episodes* — the next 3, 2 on phones — with the weekly open meetings' line under them, then the newest video as one compact strip); *Upcoming events* (the next 3 — our two monthly meetings are in the cards at the top — and a *Grapevine meetings near you* button while our Area has one); *More on this site*: links, no sections, to the Bulletin, Documents, the Presentations on GVR / RLV 101, Games, Published writers, Photos, Instagram and Stay updated |
| `/read/` · `/es/read/` | magazine stories: the current issues and the archive |
| `/published/` · `/es/published/` | stories by writers from Area 65 and Texas; editorial themes; the Texas writers archive (`#archive`: the archive files + every captured Texas story) |
| `/documents/` · `/es/documents/` | official documents (next to the committee's own files from Drive) |
| `/listen/` · `/es/listen/` | podcast episodes; the Short in the header; the weekly open line; the record-your-story link; La Viña's Spanish playlists (*Spoken stories from La Viña* / *Historias habladas de La Viña*, `#la-vina-audio`) |
| `/watch/` · `/es/watch/` | videos; the hero video; the weekly open line; the record-your-story link |
| `/instagram/` · `/es/instagram/` | Instagram posts, one column per account |
| `/shop/` · `/es/shop/` | `#botm`, `#bulk`, `#subscriptions`, `#price-changes`, `#specialty`, `#catalogs` (catalogs and order forms are documents of the Documents page too), `#group-cost` (*What it would cost*: the U.S. plans and volume prices) |
| `/contribute/` · `/es/contribute/` | `#deadlines` (editorial themes; `#deadlines-calendar`, the story deadlines calendar's card), `#record` (record your story: the story lines, and the story recorder's lengths, Grapevine's address, La Viña's permission sentence and its topic list), the writer kit (documents), published writers |
| `/deadlines.ics` · `/es/deadlines.ics` | every open story deadline (editorial themes with a date), one reminder each |
| `/meetings/` · `/es/meetings/` | `#weekly-open`, `#committee-meeting`, `#grapevine-meetings` (in the page's order) |
| `/events/` · `/es/events/`, `/events.ics` · `/es/events.ics` | the committee meeting dates; the weekly open meetings (`/events/#ev-weekly`, and since round 36 one entry each in `/events.ics` · `/es/events.ics` that repeats every week); the GV/LV event calendars (see [Flyers and events](flyers-and-events.md)) |
| `/about/#videos` | the `about_videos` cards (the same videos, compact, on `/gvr/#ideas`) |
| `/about/#booth` (the booth display; its show is `/about/booth.json`, rebuilt with every deploy) | the next events and assembly, both daily quotes, the official channel's Shorts and short videos, the 6 newest Grapevine podcast episodes, the next story themes, the 1-year subscription prices, both Books of the Month, the meetings anyone can join (the committee meeting, the weekly open meetings, La Viña's workshop), and since November 2026 a day's share of the Photos page's pictures (every album but "To Organize", and the magazine covers, with the publishers' copyright line; online only) — beside the committee's own slides. An item that says a word the booth never shows is left out (a list loses only that row) ([Booth display](booth.md)) |
| `/accessibility/` | ASL videos, audio formats (shop), joining by phone (committee meeting and weekly open IDs), a link to record your story |
| `/offline/` | joining by phone (weekly open IDs) |
| `/gvr/` | document collections (GVR kit, RLV kit, catalogs …) |
| `/monthly/` and `/monthly/YYYY-MM/`, the report `/monthly/#report` | issue themes, story counts, deadlines, the Book of the Month, the daily quote, dates, posters |
| `/digest/` · `/es/digest/` and the monthly e-mail | last month's stories, writers, podcasts, videos, Instagram posts, documents; price-change notices |
| `/whats-new/` · `/es/whats-new/`, `/feed.xml` · `/es/feed.xml` | new stories (not back-catalog issues), dated documents, videos, episodes (with audio), Instagram posts — with the bulletin, the Area's e-mails (since round 51), the committee's (since round 64) and Drive files; the newest 150 |
| `/search/` · `/es/search/` | stories, themes, episodes, videos, Instagram posts, documents, the weekly open meetings and the Grapevine meetings (one result per group and place) — not the shop items or the quotes |
| `/bulletin/` · `/es/bulletin/` | `#committee-emails`: the committee's own e-mails (our Google Group, every one seen), with the button to get them (`/stay-updated/#group-email`); `#area-emails`: the Area's e-mails (NETA 65's Mailchimp archive, every one seen), with the sign-up button (`/stay-updated/` has the button too) |
| `/status/` · `/es/status/` | one row per source: badge, last update, items, new this week |

---

## 6. Going further: change the code

Read this when a setting is not enough. Every change below is a normal edit on GitHub; run the tests
first if you can ([6.7](#67-test-your-change)).

### 6.1 How the pieces fit

```text
scripts/sync/<module>.py  →  data/raw/<source>.json  →  scripts/sync/build_data.py  →  data/site/<file>.json  →  eleventy/filters/*.js + src/pages/*.njk  →  the page
 (reads the source)           (everything ever found)     (translates, "New", What's     (what the pages read,       (data → HTML)
                                                           New, status, hiding)          via src/_data/db.js)
```

Rules worth knowing:

- **Nothing is lost on a bad day.** `merge_items` in `scripts/sync/common.py` keeps every item ever
  found and its first-seen date, and a field that is empty today keeps yesterday's value. (A few
  modules trim on purpose: Instagram keeps the newest 256 posts per account and removes a post Instagram
  no longer shows, the editorial themes keep their window of issues, and the shop's list is replaced by each
  good read.) A run that says "ok" but suddenly finds far fewer items is not believed the first time
  (`save_raw`'s mass-drop hold), and an unreadable raw file keeps the last build's data
  ([3.17](#317-safety-nets-a-bad-day-at-a-source)).
- **A broken source never stops the others.** `run_module` marks its raw file `ok: false` with the
  error; the old items stay.
- **The robot owns `data/raw`, `data/site`, `data/state`, `data/translations/cache.json` and
  `src/assets/cache`.** Never edit those by hand; change the code or the settings instead.

| Raw file (module) | Site file | Built in `build_data.py` by | New `extra` fields copied by themselves? |
|---|---|---|---|
| `youtube.json` | `videos.json` | `simple(ctx, "youtube", ("video",))` | yes |
| `podcasts.json` | `episodes.json` | `simple(ctx, "podcasts", ("episode",))` | yes |
| `instagram.json` | `instagram.json` | `simple(ctx, "instagram", ("post",))` | yes |
| `articles.json` | `articles.json`, `spotlight.json` (and the captured Texas stories of `writers_archive.json`) | `simple(ctx, "articles", ("article",))`, `enrich_articles`, `plan_spotlight` | yes |
| `writers_archive.json` (the archive files) | `writers_archive.json` | `plan_writers_archive` (joins the captured Texas stories), `build_writers_archive` | **no** — its own item shape ([docs/DATA_SCHEMA.md](../docs/DATA_SCHEMA.md)) |
| `pdfs.json` (the crawler) | `pdfs.json` | `PDF.official_only(simple(ctx, "pdfs", ("pdf",)), …)`, then `pdf_curate.curate` | yes |
| `editorial.json` | `editorial.json` | `simple(ctx, "editorial")` | yes |
| `weekly_open.json` | `weekly_open.json` | `weekly_open_items` | yes |
| `shop.json` | `shop.json` | `build_shop` | **no** — only the fields in its row dictionaries |
| `meetings.json` | `meetings.json` | `meetings.build_site` | **no** — `EXTRA_KEYS` / `SITE_KEYS` in `meetings.py` |
| `audio_project.json` | `audio_project.json` | `build_audio_project` | **no** — `AUDIO_FIELDS` |
| `area_emails.json` | `area_emails.json` | `build_area_emails` | **no** — its row: `id`, `date`, `title`, `url`, `first_seen`, `is_new` |
| `group_emails.json` | `group_emails.json` | `build_group_emails` | **no** — its row: `id`, `date`, `sent`, `title`, `url`, `first_seen`, `is_new` (never add the sender or the text: the data is public) |
| `quote.json` | `quote.json` | `quote.build_site` | **no** — its row and `SITE_KEYS` in `quote.py` |

### 6.2 Hide one item everywhere

There is no setting to hide one story, document, video, episode or Instagram post. But `simple()` in
`scripts/sync/build_data.py` already has a hook, `skip=` — the same one that keeps closed Google
Forms off the site (`skip=closed_form`). An item left out there disappears from its page, the home page, What's New
and the feed, search, the monthly digest and the booth display. The robot still collects it, so removing your line
brings it back.

1. In `scripts/sync/build_data.py`, near the top (search for `NEVER_NEW_KINDS =`), add:

   ```python
   # Items the committee asked to leave off the site (ids as in data/raw/*.json).
   HIDDEN_IDS = {
       "yt:AbCdEfGhIjK",              # a video: "yt:" + the part after watch?v=
       "ig:ABCdef12345",              # an Instagram post: "ig:" + the code after /p/
       "gv:2026-10:some-story",       # a magazine story
   }


   def hidden(it: dict) -> bool:
       return it.get("id") in HIDDEN_IDS
   ```

2. In `main`, find the block that starts `cols: dict[str, list[dict]] = {` (search for
   `"videos": simple(ctx`) and add `skip=hidden` where you need it:

   ```python
               "videos": simple(ctx, "youtube", ("video",), skip=hidden),
               "episodes": simple(ctx, "podcasts", ("episode",), skip=hidden),
               "instagram": simple(ctx, "instagram", ("post",), skip=hidden),
               "articles": simple(ctx, "articles", ("article",), skip=hidden),
               "pdfs": PDF.official_only(simple(ctx, "pdfs", ("pdf",), skip=hidden), PDF.official_hosts(ctx.cfg)),
               "editorial": simple(ctx, "editorial", skip=hidden),
   ```

Variations: hide every episode of a show you removed from the settings with
`skip=lambda it: it.get("category") == "lvp"` on the episodes line (the show's `key`); hide a document
by its file name with `skip=lambda it: (it.get("extra") or {}).get("filename") == "Old_Flyer.pdf"`.

**Find an item's id** in `data/raw/<source>.json` (search for its title on github.com).

**What happens:** the quick rebuild after you save runs `build_data`, and its log says, for example,
`youtube: 1 item(s) left out on purpose` (checked by running `simple()` on the October 2 videos with one id
hidden: 531 → 530).

### 6.3 Show a field that is already in the data

Example: the **Online exclusive** mark. `articles.py` already saves `extra.online_exclusive`, and the
home page spotlight and `/published/` show it — the story lists on `/read/` do not. Two edits:

1. `eleventy/filters/read.js` → function `articleView`: in the object it returns, add

   ```js
       exclusive: e.online_exclusive === true,
   ```

2. `src/pages/read.njk` → macro `articleRow`: add `or a.exclusive` to the line
   `{% if a.author or (a.isNew and showNew) or a.free != null or mtInMeta %}`, and next to the "Free to
   read" / "Subscriber story" badges add

   ```njk
         {% if a.exclusive %}<span class="badge-vine">{{ "published.online_exclusive" | t(lang) }}</span>{% endif %}
   ```

The label already exists in both languages (`src/_i18n/published.json` → `published.online_exclusive`:
"Online exclusive" / "Exclusiva en línea"). A brand-new label goes into a `src/_i18n/*.json` file with
both languages: a key that is missing altogether stops the build (the live site keeps its last
version), and a key with only one language turns the Code check red (see [Translations](translations.md)).
Shows on `/read/` and `/es/read/` after the quick rebuild — on the rows the page draws itself (the
current issues and the first 8 archive issues). The older issues behind "Load older issues" come from
`/read-archive.json` ([`src/pages/read-archive.11ty.js`](../src/pages/read-archive.11ty.js), drawn by
`src/assets/js/read.js`) and would need the same mark added there.

### 6.4 Show a field the site file leaves out

Example: the store's own offer sentence ("Offer good for this title: SEPT. 15 thru OCt. 14 Only.").
`shop.py` already saves it as `extra.offer_text`, but `build_shop` copies only the fields it lists.

1. `scripts/sync/build_data.py` → `build_shop`: in the Book of the Month `row = {…}` (search for
   `"month_label": ex.get("month_label"), "blurb": blurb,`) add

   ```python
                  "offer_text": ex.get("offer_text"),
   ```

2. `eleventy/filters/shop.js` → function `botmView`: add to the object it returns

   ```js
       offerText: b.offer_text || "",
   ```

3. `src/pages/shop.njk` → macro `botmCard`, for example under the blurb (search for `{% if b.blurb %}`):

   ```njk
   {% if b.offerText %}<p class="mt-2 text-xs text-muted" lang="{{ b.itemLang }}">{{ b.offerText }}</p>{% endif %}
   ```

The sentence stays in the store's language (it is not registered for translation). The same pattern
applies to the other "listed fields only" files: meetings (`EXTRA_KEYS` + `SITE_KEYS` in
`meetings.py`), record your story (`AUDIO_FIELDS` in `build_data.py`) and the quote (the row in
`quote.build_site` + `SITE_KEYS`; `tests/test_quote.py` checks that the two match).

### 6.5 Add a brand-new field from the source

Example: keep each podcast episode's one-line subtitle (`<itunes:subtitle>` in the feed — the feed
reader gives it as `e.get("subtitle")`; checked).

1. `scripts/sync/podcasts.py` → `build_items`: in `extra = {` add

   ```python
                   "subtitle": clean_text(e.get("subtitle") or "") or None,
   ```

   (The `make_item(…)` call right after the dictionary leaves out `None` values, so an episode
   without one stays clean.)
2. Nothing to do in `build_data.py`: `prep()` copies every `extra` field into
   `data/site/episodes.json`. To have it machine-translated too, add it to `LABEL_FIELDS` (search for
   `LABEL_FIELDS = {`):

   ```python
   LABEL_FIELDS = {"article": ("section", "topic", "issue_theme", "department"), "episode": ("subtitle",)}
   ```

   The translation then lands in `i18n.subtitle` on each episode.
3. Display. `/listen/` draws its first 24 rows on the server and the rest in the browser from
   `/episodes-index.json`, so both need it:
   - `eleventy/filters/media.js` → `epCompact`: add `st: tx(item, "subtitle", lang),` (it picks the
     page-language translation, else the original);
   - `src/pages/listen.njk` → macro `epRow`: add `{%- set st = e | tx("subtitle", lang) -%}` to the
     `set` lines at its top, then under the title
     `<p class="text-sm text-muted"{% if not srv %} x-show="ep.st" x-text="ep.st"{% endif %}>{% if srv %}{{ st }}{% endif %}</p>`.
4. Try it without saving anything: `python -m scripts.sync.podcasts --dry-run`. Add a test in
   `tests/test_sync_pipeline.py` and describe the field in [`docs/DATA_SCHEMA.md`](../docs/DATA_SCHEMA.md).

> The merge rule matters for new fields: a value that is empty today keeps yesterday's value. If
> "empty" must win (the source really removed it), re-apply the fresh value after the merge, as
> `crawl.py` → `reapply_fresh_fields` and the playlists in `youtube.py` do.

**Where each module builds its items** (add your field to the item's `extra` there):

| Source | Build the field in | Show it in |
|---|---|---|
| Magazine stories | `articles.py` → `parse_hub` / `parse_archive` / `parse_article`, then `build_item` | `read.js` → `articleView`; `read.njk`; `home.js` |
| Documents | `crawl.py` → `build_item` (and `reapply_fresh_fields`) | `library.js` → `libraryDocs`; `documents.njk` |
| Podcasts | `podcasts.py` → `build_items` (show-level: `show_meta`) | `media.js` → `epCompact`; `listen.njk` |
| YouTube | `youtube.py` → `build_item` | `media.js` → `videoCompact`; `watch.njk` |
| Instagram | `instagram.py` → `build_item` | `media.js` (`mediaIg*` filters); `instagram.njk` |
| Shop | `shop.py` → `parse_botm` / `parse_product` / `parse_listing` / `parse_specialty`, then `collect_*` | `build_shop` row → `shop.js`; `shop.njk` |
| Daily quote | `quote.py` → `parse_quote`, `entry`, the item in `collect` | `quote.build_site` row + `SITE_KEYS` → `home.js` → `homeDailyQuotes` |
| Editorial themes | `editorial.py` → `parse_gv` / `parse_lv` / `parse_lv_themes`, then `rows_to_items` | `read.js` → `editorialFor` |
| Weekly open meetings | `weekly_open.py` → `parse_page` + `build_item`; `lavina_item` | `committee.js` → `cmWeeklyAll`; `meetings.njk` |
| Record your story | `audio_project.py` → `parse_gv` / `parse_lv` | `AUDIO_FIELDS` → `contribute.njk`, `partials/story-recorder.njk` (the recorder) |
| The Area's e-mails | `area_emails.py` → `parse_archive`, `to_item` | `build_area_emails` row → `committee.js` → `cmAreaEmails`; `bulletin.njk` — and `email_news` → `whatsnew.json` → `whats-new.njk`, `feed.11ty.js` (round 51) |
| The committee's e-mails | `group_emails.py` → `parse_group` (`read_row`), `to_item` | `build_group_emails` row → `committee.js` → `cmGroupEmails`; `bulletin.njk` — and `group_email_news` → `whatsnew.json` → `whats-new.njk`, `feed.11ty.js` |
| Grapevine meetings | `meetings.py` → `to_record` + `EXTRA_KEYS` | `SITE_KEYS` → `committee.js` → `cmGvMeetings`; `meetings.njk` |

### 6.6 Add a whole new source

Follow the checklist in [`docs/OPERATIONS.md`](../docs/OPERATIONS.md), section *Adding a new source*: a
module in `scripts/sync/` (with `--dry-run`, `make_item`, `merge_items`, `save_raw`, `run_module`), its
name in `MODULES` in `scripts/sync/run_all.py` (and whether quick runs read it — a source only the full update
reads also needs its settings in `SETTINGS` of `scripts/ops/push_modules.py`, so a push that changes them runs it;
`tests/test_push_modules.py` checks that the two lists agree), a status label in
`SOURCES` and a site file in `build_data.py`, the file name in `FILES` in `src/_data/db.js`, and the
fields in `docs/DATA_SCHEMA.md`. Optional: an icon in `srcIcons` on `src/pages/status.njk` and a
`community.status.src.<name>` label in `src/_i18n/community.json` (both languages) — without them the
Status page uses a plain icon and the `SOURCES` label; and step 6 of that checklist if the monthly digest
should list the new source.

### 6.7 Test your change

- The whole suite, as the Code check runs it: `python -m unittest discover -s tests`. One file:
  `python -m unittest tests.test_shop -v`.
- Try one source without writing its data file: `python -m scripts.sync.<name> --dry-run` (a few
  modules may still save new pictures under `src/assets/cache/`). Keep local runs short — the magazine
  sites ask for 5 seconds between requests and the daily run already visits them.
- A local full sync rewrites the robot's files: put them back before you commit
  (`git checkout -- data/raw data/site data/state data/translations/cache.json src/assets/cache`, and
  delete any new files it left in `src/assets/cache/`). Setting up a computer:
  [Automation and troubleshooting](automation-and-troubleshooting.md).
- After you save on GitHub, watch the **Code check** (✓ or ✗) and the **Website update** run.

| Source | Tests |
|---|---|
| Magazine stories, writer's place | `test_spotlight.py`, `test_sync_pipeline.py`, `test_articles_pages.py` (saved pages) |
| Document Library | `test_library_curation.py`, `test_crawl_media.py`, `test_crawl_safety.py`, `test_sync_pipeline.py` |
| Podcasts | `test_sync_pipeline.py` |
| Instagram | `test_instagram.py` (saved pages, the removal check), `test_sync_pipeline.py` |
| Weekly open meetings | `test_weekly_open.py` (saved pages), `test_sync_pipeline.py` |
| YouTube | `test_youtube.py`, `test_crawl_media.py`, `test_sync_pipeline.py` |
| GV/LV event calendars | `test_events_external.py` (saved pages) |
| The safety nets (mass-drop hold, unreadable files, Drive) | `test_sync_safety.py` |
| Dates read from names and texts | `test_source_dates.py` |
| Shop, price changes | `test_shop.py`, `test_price_changes.py` |
| Daily quote | `test_quote.py`, `test_morning.py`, `test_run_wiring.py` |
| Editorial themes | `test_editorial.py` |
| Record your story | `test_audio_project.py` |
| The Area's e-mails | `test_r46_mail.py` (a saved archive page), `tests/browser/test_r46_mail.py`; since round 51 `test_r51_whatsnew_mail.py` (each e-mail on What's New and in the RSS feeds) |
| The committee's e-mails | `test_r64_group_mail.py` (a made-up group's page), `test_r64_group_mail_pages.py` (the pages), `tests/browser/test_r64_group_mail.py` |
| Grapevine meetings | `test_meetings.py` |
| Committee meeting | `test_build_times.py`, `test_meeting_rule.py`, `test_recurring_events.py`, `test_events_feeds.py`, `test_central_time.py` |
| Texas writers archive | `test_writers_archive.py`, `test_published_archive.py` |
| What a push also runs | `test_push_modules.py` |

---

## 7. Troubleshooting

**Where problems are reported**

1. **`/status/`** — a badge per source; a failed source shows a calm note for visitors and, folded
   away, *Technical details* with the real error.
2. **The run summary** (*Actions → Website update →* a run): the *Content sources* table (a
   **PROBLEM** row per failing source), the **Daily quote** line, the **PDF crawl** line, **Notes**
   (small problems of sources that still updated — only worth a look if the same note repeats for a
   week), **Writers archive**, **Settings problems**, **New podcast feeds found**, **Reminders**, and "Not
   updating for 7+ days". A source no run has even tried for 3 days shows **NOT CHECKED**.
3. **Yellow ⚠ marks** on the run page — the site was still published, with that source's old items.
4. **The GitHub issue "A content source has stopped updating"** — opened when a source has failed for
   7 days in a row; it closes itself when the source works again. (Its neighbour *"A magazine cover is missing"*,
   since round 49, is no source failure: a new issue's cover is not in the committee's Drive yet —
   [Automation and troubleshooting §8.6](automation-and-troubleshooting.md#86-a-magazine-cover-is-missing).)
5. **The run's log** (step *Sync sources and translate*) — for quiet things that appear nowhere else: the La
   Viña weekly open card being left out, a `specialty_skip` typo, "item(s) left out on purpose".

| What you see | Likely cause | What to do |
|---|---|---|
| An e-mail sent to our Google Group is not under **The committee's e-mails** | it waits under *Pending* in the group (not public yet); or no update has read the group since; or the row on `/status/` shows *Failed* (the group is closed to visitors, or Google changed its page) | approve it in the group and wait for the next midday, evening or nightly update; else see [3.15c](#315c-the-committees-e-mails-since-december-2026) |
| A source shows **Failed** for a day | the site was down, slow, or turned the robot away | Nothing: its old items stay and the next run tries again. After 7 days the issue opens. |
| A source shows **On hold** | it suddenly found far fewer items (or a Drive folder looked empty) | Nothing: the first update at least 12 hours later removes the missing items if they are really gone, or an update that finds them again ends the hold ([3.17](#317-safety-nets-a-bad-day-at-a-source)). Since round 39 running the update again minutes later does not confirm a removal of your own: it leaves about half a day later. |
| A source shows **Delayed** | it has not succeeded for 3+ days — often only quick runs happened | *Actions*: check that the full daily run ran; run it by hand (all boxes empty). |
| My settings change did not show | that source is read only by the full run (the magazine stories, the shop, the document search); or the save's run could not compare `config/site.yml` with its earlier copy (a blue notice *Push run* says so) | See the table in [4](#4-what-happens-next-which-run-how-long); wait, or run the workflow by hand. |
| Nothing ran after I saved | the commit message contained `[skip ci]`, or the file is under `data/` or `docs/` | Save a small change again with a plain message. |
| Red ✗ right after editing `config/site.yml` | a YAML typo (indentation, a missing quote) | The red step shows the line. Fix it, or undo the edit from the file's *History*. The live site keeps its last version meanwhile. |
| YouTube Note "details stopped: YouTube answered with a bot check …" (before October 2026: "… Sign in to confirm you're not a bot") | YouTube blocks the detail tool on GitHub's computers | Nothing: the feeds keep the list current. |
| Instagram: "removal re-check: N post(s) showed no usable embed, but no embed of a post of the same account worked after that (a login wall, a block, or embeds that do not work for that account?) — nothing was decided" or "removal re-check stopped: …" | Instagram turned the robot away during the removal check, or that account's embeds did not work, or nothing of that account was listed that day | Nothing: no post is removed on such a day; the next run checks again — the midday and evening refreshes too ([3.6](#36-instagram-posts-and-posts-you-add-by-hand)). |
| Instagram Note "content/instagram.yml line N: YAML error — … — the N hand-listed post(s) of the last update are kept …" | a mistake in your list (a wrong indent, a missing quote) | Fix the line it names and save; the posts you listed before stay meanwhile. |
| An Instagram post left the site | Instagram no longer shows it (deleted, archived or private): two "not there" answers 12 hours apart | Expected, and wanted: the site follows the accounts (a post may have been taken down for someone's anonymity). `data/raw/instagram.json` → `stats.removal.removed` names it. |
| Instagram failed: "No new posts for @… (…). Posts already on the site are kept." | Instagram refused the public pages that day | Usually temporary. For good: the official API secrets ([3.6](#36-instagram-posts-and-posts-you-add-by-hand)). |
| "No posts fetched … the automatic check is switched off (sources.instagram.anonymous: false) and IG_ACCESS_TOKEN / IG_BUSINESS_ID are not set." | `anonymous: false` without the secrets | Add the secrets (NETA65 account) or set `anonymous: true`; list posts by hand meanwhile. |
| A post added to `content/instagram.yml` is missing | the save's run is still going, Instagram turned the robot away in that run, or the entry has a mistake | Look at the run; check **Notes** for "no Instagram post link found" or "YAML error"; otherwise the next full run reads the list again. |
| A writers archive file was not used | see the run summary's **Writers archive** lines (**CSV file to fix**) | [Writers archive §13](writers-archive.md#13-troubleshooting) |
| My Instagram caption is not shown | Instagram's own caption wins while the robot still reads that post | Expected — see the note in [3.6](#36-instagram-posts-and-posts-you-add-by-hand). |
| On the 1st, the new issue has titles but few details | the morning refresh reads only the current-issue pages | The full run that day fills in the rest. |
| Stories: "no articles found on the magazine hub (site down or layout changed)" | the current-issue page is down or moved | Wait a day; if it lasts, check `magazine_hub`. |
| Stories: "archive page … repeats earlier pages" | the archive's page links are broken on the magazine's site | Nothing; the robot stops safely and keeps what it has. |
| Stories: "the archive page lists no stories (layout changed?)" | the archive page shows no story at all: down, or a new page layout | Wait a day; if it lasts, a developer looks at `parse_archive` in `scripts/sync/articles.py`. |
| Stories: "the archive page lists N stories but no issue can be read from their address (e.g. /revista/…) — the address format changed?" (since round 49) | the magazine writes its story addresses in a new way (La Viña glued "enerofebrero-2027" in December 2026); an issue that is not out yet has no printed issue name, so the address is all there is | Send it to whoever helps with the website: a developer teaches `issue_key_from_label` / `issue_from_url` in `scripts/sync/articles.py` the new form (the example in the message shows it). The stories already on the site stay. |
| "lv-themes: no yearly themes document linked from … — moved or renamed?" | La Viña moved or renamed its themes document | Adjust `themes_page` / `themes_link` ([3.10](#310-editorial-themes-and-deadlines)). |
| "… only N themes found (had M) — kept the previous …" | a page suddenly shows far fewer themes | Usually a hiccup. If the page really changed, a maintainer can accept it once with `python -m scripts.sync.editorial --force`. |
| Shop: "page does not look like the Book of the Month page (maintenance? redirect?)" | the store is under maintenance, or the page moved | Wait a day; if it lasts, check `botm`. |
| The holiday cards are gone from `/shop/` | out of season | Nothing; they come back by themselves. |
| An item still shows after `specialty_skip` | specialty items are read weekly | Wait up to about 7 days ([3.7](#37-shop-book-of-the-month-prices-specialty-items-books)). |
| ⚠ "Settings problem (price_changes)" | a mistake in a `price_changes:` block | The message says which key; fix it and save ([3.8](#38-announce-new-prices)). |
| The committee meeting shows on the wrong day | `weekday` or `week_of_month` was not understood → silently Wednesday / 3rd | Use a plain day name and a number ([3.14](#314-the-committee-meeting)). |
| ⚠ "Settings problem (meeting)": skip date … | a skip date that is not a meeting day or not a date | Fix the date as the message says. |
| La Viña's weekly open card disappeared | `day`, `time` or `timezone` not understood, or `enabled: false` | Fix the block ([3.11](#311-weekly-open-meetings)); the run's log names the problem. |
| Weekly open: "fetch failed: https://www.aagrapevine.org/grapevine-weekly-open" | the page is down or moved | Wait a day; if it lasts, change `sources.grapevine.weekly_open`. |
| Grapevine meetings Note "… did not answer" or "not JSON" | one office's list could not be read | Nothing; its meetings stay. A Note "the key from … was not accepted" (or "no key was accepted for its meeting list …") → the office has a new key ([3.13](#313-grapevine-meetings-from-the-intergroup-lists)). |
| Grapevine meetings Note "… answered with a bot check (HTTP 202) — nothing is wrong on our side; the last good list is kept" | that office's site shows browsers a challenge page | Nothing; its meetings stay ([3.13](#313-grapevine-meetings-from-the-intergroup-lists)). |
| Document Library Note "N main page(s) of the magazine sites did not load: … (404 since …) — checked again every day" | a hub or kit page of the document search did not answer properly | Nothing for a few days (its documents stay). If it lasts, open the page: if it moved, update `HUB_PATHS` / `KIT_PAGES` in `crawl_rules.py` ([3.3](#33-the-document-library-the-crawler)). |
| Document Library Note "robots.txt of www.aagrapevine.org did not answer properly (…): its pages were left for the next run" | the magazine site's robots.txt answered with an error | Nothing, unless it repeats for days. |
| Today's quote is missing at 5:30 AM | the magazine published late, or the morning alarm did not ring | The Morning check asks until 7 AM; the card shows "Yesterday" meanwhile. See [Automation and troubleshooting](automation-and-troubleshooting.md). |
| Quote: "gv: no quote of the day on https://…" | the home page changed | Check `quote_page`; tell whoever helps with the code if it lasts. |
| Quote Note "gv: dropped the stored quote of … — a day after tomorrow …", "… is already known — kept the newer" or "… over 14 days old …" | a stale or mistyped heading on the magazine's page | Nothing: the site shows the newest believable quote ([3.9](#39-daily-quotes)). |
| A note "<show> (<key>): HTTP …" under Podcasts | one show's feed did not answer (the others still updated) | Nothing, unless it repeats for a week (then the "stopped updating" issue names "Podcasts — <show>"): check that show's `feed`. |
| Podcasts failed | no show's feed answered | Usually a passing network problem; if it lasts, check each `feed`. |
| **New podcast feeds found** in the summary | a magazine site links a show that is not in your settings | Add a block if you want it ([3.4](#34-podcasts)); otherwise ignore it. |
| The Documents page looks small | normal: each official document once | Check the **PDF crawl** line; if every known page is crawled, it is complete. |
| A document has a poor title | its link text and file name say little | `TITLE_OVERRIDES`, or `overrides.yml` for one language ([3.3](#33-the-document-library-the-crawler)). |
| `/status/` says `data/raw/<x>.json` "cannot be read (…) — restore it from git; the site keeps the last build's items" (before October 2026: "could not be read" or "was unreadable") | someone edited a robot file by hand (or a merge broke it) | Restore the file from its history on GitHub: since October 2026 that source **stops updating** until you do (nothing rebuilds or writes over the file); the site keeps that source's last good data meanwhile ([3.17](#317-safety-nets-a-bad-day-at-a-source)). |
| `/status/` says `data/raw/<x>.json` "is missing — the site keeps the last build's items until an update of this source works …" | the file was deleted (on purpose, to read the source again, or by a merge) | Nothing, if you deleted it: start *Run workflow* with every box empty, and the first update of that source that works ends it. Otherwise restore the file from its history ([Automation and troubleshooting §9.2](automation-and-troubleshooting.md#92-resetting-something-on-purpose)). |

---

## 8. Good practice and AA principles

- **Respect AA Grapevine, Inc.'s work.** The site shows titles, the publishers' own public teasers and
  links back — never a story's text. Prices come only from the stores, or from AA Grapevine's own
  announcement. Every purchase links to the official stores.
- **Anonymity.** The site shows only what the official sources publish (first name and last initial).
  Never add a full name or anything that identifies a member — not in a hand-written caption, a
  translation fix or a title. The robot never reads a document's author details, and never copies a
  local meeting's contacts, phone numbers, e-mails or Zoom links.
- **Attraction rather than promotion.** Keep hand-written captions, titles and translations plain and
  factual, in the magazines' own words — no "best", no hype.
- **Official sources only.** Documents only from `library.official_hosts`; hand-added Instagram posts
  only from the two official accounts; shows and channels only the official ones.
- **Everything here is public.** The repository is public: `config/site.yml`, `content/instagram.yml`
  and `overrides.yml` can be read by anyone. `feed_obf` only hides a key from casual reading. Real
  secrets go in GitHub secrets (the NETA65 account).
- **Be a polite guest.** The robot waits 5 seconds between requests to the magazine sites and obeys
  their robots.txt. Keep your own test runs short (`--dry-run`), and never try to get around a site's
  bot protection.
- **Visitor wording.** Pages say "document", never "PDF", and do not describe how the sites are read.

---

## 9. See also

- [How-to guide index](README.md)
- [The Drive panel folder](drive-panel-folder.md) · [File types](file-types.md)
- [Flyers and events](flyers-and-events.md) — monthly events, outside calendars, the GV/LV event calendars
- [Bulletin](bulletin.md) — e.g. the post that goes with a price change
- [Writers archive](writers-archive.md) — the archive files in `content/archive/` and the Texas writers archive
- [Photos, slides and reports](photos-slides-reports.md)
- [Booth display](booth.md) — the display for the committee's table at assemblies; it shows some of these sources'
  items of the day (section 5)
- [Presentations](presentations.md) — they show live themes, prices and meetings from these sources
- [Settings](settings.md) — `config/site.yml` section by section
- [Translations](translations.md) — `overrides.yml`, `glossary.yml`, button texts in `src/_i18n/`
- [E-mail and alerts](email-and-alerts.md) — the monthly digest, the morning alarm, the stale-source issue
- [Pages and code](pages-and-code.md) — every page and its template
- [Automation and troubleshooting](automation-and-troubleshooting.md) — runs, the run summary, `/status/`, working on a computer
- In the repository: [`config/site.yml`](../config/site.yml), [`content/instagram.yml`](../content/instagram.yml),
  [`data/translations/overrides.yml`](../data/translations/overrides.yml), the modules in
  [`scripts/sync/`](../scripts/sync/) (each one's opening comment is its full reference),
  [`docs/OPERATIONS.md`](../docs/OPERATIONS.md) (*Sync modules*, *Adding a new source*),
  [`docs/DATA_SCHEMA.md`](../docs/DATA_SCHEMA.md), and the [README](../README.md) sections 1, 7, 8, 9, 10 and 15.
