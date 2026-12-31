# Pages and code: a map of the website's code

This guide is for whoever wants to change how the website looks or works. It lists every page, the
file behind it, the data it reads and its script and style. Then it shows exactly where to change a
word, a colour, a menu or a whole page. You can do most of it on github.com. A few recipes are easier
on your own computer (section 3).

> **Before you start.** The repository is public. Everything you commit can be read by anyone. Never
> commit passwords, private e-mail addresses, phone numbers or the names of members.

**Contents**

1. [What this is](#1-what-this-is)
2. [Quick start: change something you see on a page](#2-quick-start-change-something-you-see-on-a-page)
3. [Run the site on your own computer](#3-run-the-site-on-your-own-computer)
4. [How the site is put together](#4-how-the-site-is-put-together)
5. [Every page: address, template, data, script, style](#5-every-page-address-template-data-script-style)
6. [The layout, partials and macros](#6-the-layout-partials-and-macros)
7. [eleventy.config.js and the filters](#7-eleventyconfigjs-and-the-filters)
8. [Global data (src/_data)](#8-global-data-src_data)
9. [The two languages and the /aagrapevine/ path prefix](#9-the-two-languages-and-the-aagrapevine-path-prefix)
10. [Styles: main.css, area files and theme tokens](#10-styles-maincss-area-files-and-theme-tokens)
11. [Scripts (src/assets/js)](#11-scripts-srcassetsjs)
12. [Recipes](#12-recipes)
13. [The installable app and offline use, in short](#13-the-installable-app-and-offline-use-in-short)
14. [What happens after you push](#14-what-happens-after-you-push)
15. [Check your change on the live site](#15-check-your-change-on-the-live-site)
16. [Going further: filters, data files and tests](#16-going-further-filters-data-files-and-tests)
17. [Troubleshooting](#17-troubleshooting)
18. [Good practice and AA principles](#18-good-practice-and-aa-principles)
19. [See also](#19-see-also)

---

## 1. What this is

The website is a static site. A tool called **Eleventy** builds it from three kinds of input: page
templates in `src/`, settings in `config/`, and content files in `data/site/` that the daily sync
writes. Every page template is built twice: English at `/x/` and Spanish at `/es/x/`. GitHub Actions
builds the site and publishes it to GitHub Pages at <https://grapevine.neta65.org/> (the committee's own address
since November 12, 2026; the old one, <https://neta65.github.io/aagrapevine/>, forwards there).

**Where it shows:** everywhere. Every page in both languages, and the files the build writes next to
them: `/feed.xml` (RSS), `/events.ics` (calendar feed), `/sitemap.xml`, `/search-index.json` (site
search), `/manifest.webmanifest` and `/sw.js` (the installable app), `/build.json` (read by the
Morning check) and `/about/booth.json` (the booth display's show).

> **Who can do what.** The GitHub login on the owner's PC (MKP715) has **write** access. It can
> edit any file, commit to `main` and start a workflow by hand (Actions → Run workflow). Repository
> **settings** (GitHub Pages, a custom domain, secrets and variables, Actions permissions) need the **NETA65**
> (admin) account. Nothing in this guide needs the admin account, except moving the site to a custom
> domain.

---

## 2. Quick start: change something you see on a page

Most changes are a word or a sentence. Example: change the button "Subscribe to calendar" on the
Events page.

1. Open <https://grapevine.neta65.org/events/> and copy the exact words:
   `Subscribe to calendar`.
2. On github.com, open the repository **NETA65/aagrapevine**. In the search box type
   `"Subscribe to calendar" path:src/_i18n` and press Enter. It finds `src/_i18n/committee.json`:
   ```json
   "committee.events.subscribe_btn": {
     "en": "Subscribe to calendar",
     "es": "Suscribirse al calendario"
   },
   ```
3. Open the file, click the pencil (**Edit**) and change **both** texts. Keep the quotes and the
   comma:
   ```json
   "committee.events.subscribe_btn": {
     "en": "Add our calendar",
     "es": "Agrega nuestro calendario"
   },
   ```
4. Click **Commit changes** (to the `main` branch).
5. Open the **Actions** tab. **Website update** starts by itself (and **Code check (tests and test build)** next to
   it). About 5 minutes later (Website update runs the tests first, then publishes) the new words are on
   `/events/` and `/es/events/`. A page may take up to about 10 more minutes to show the change everywhere.

The words are not in `src/_i18n`? Then they come from somewhere else:

| The words are… | They live in | Guide |
|---|---|---|
| A button, heading, label or sentence of the site itself | `src/_i18n/<area>.json` | [12.1](#121-change-a-text-ui-words) and [Translations](translations.md) |
| The committee name, contact e-mail, meeting day and time, its Google Meet link and guest speakers, official links | `config/site.yml` | [Settings](settings.md) |
| A GVR / RLV 101 session, a milestone of the timeline on `/about/`, a "Put this issue to work" idea, a Tracker category | `config/orientation.yml`, `config/history.yml`, `config/carry.yml`, `config/expenses.yml` (each with `en` and `es`) | [Settings](settings.md) |
| An event, a flyer, a bulletin post | the Drive panel folder, `content/events/`, `content/bulletin/` | [Flyers and events](flyers-and-events.md), [Bulletin](bulletin.md) |
| A story, video, episode or PDF title, or its machine translation | the outside sources; fix a translation in `data/translations/overrides.yml` | [Automatic sources](automatic-sources.md), [Translations](translations.md) |
| "Grapevine / La Viña" next to the logo (header) or the grape icon (footer) | written into `src/_includes/partials/header.njk` and `footer.njk` | [6.3](#63-partials-on-every-page) |
| What an event's own page shows, by kind (its presentation, bingo card, links) | made from the event's data: `eleventy/event-pages.js` (`EVENT_KINDS`) and `eleventy/event-page-model.js`; the words in `src/_i18n/evkind.json` and `evpage.json` | [5.4](#54-files-that-are-not-pages), [6.6](#66-what-search-engines-read) |
| A slide of a web presentation | `config/presentations/<id>.yml` | [Presentations](presentations.md) |
| A slide of the booth display (a quiz, fact, quote, message …) or a booth photo's caption | `content/booth/booth.csv`; the file names in the Drive booth folder | [Booth display](booth.md) |
| A square of the bingo cards (`/games/bingo/`), or the meeting times they print | `content/bingo/bingo.csv` (its guide: `content/bingo/README.md`); the meetings come from `config/site.yml` | [Bingo cards](bingo.md) |

---

## 3. Run the site on your own computer

You need **Node.js 22 or newer** (22 LTS is what GitHub uses) and **Git**. Python is only needed for
the tests (section 16). You do not need the content sync: the build reads the content that is already
committed in `data/site/`.

**First time** (PowerShell, in the folder where you keep your projects):

```powershell
git clone https://github.com/NETA65/aagrapevine.git
cd aagrapevine
npm ci            # installs Eleventy, Tailwind and the other site tools into node_modules/
```

**Every time:**

```powershell
git pull                      # the newest code and content
npx @11ty/eleventy --serve    # the same as: npm start
```

Open <http://localhost:8080/> (Spanish: <http://localhost:8080/es/>). The page reloads by itself when
you save a template, a string file (`src/_i18n/`), a setting (`config/`) or a content file
(`data/site/`). Stop the server with **Ctrl+C**. If port 8080 is busy, the server takes the next one:
use the address it prints. Run `npm ci` again after `package-lock.json` changes (for example after a
"chore(deps)" update).

**Useful switches** (in PowerShell `$env:NAME = "value"` stays set for that window;
`Remove-Item Env:NAME` clears it):

| Command | What it does | Use it when |
|---|---|---|
| `$env:I18N_STRICT = "1"; npx @11ty/eleventy` | Stops the build on a missing string, or on a problem in `config/carry.yml`, `orientation.yml`, `history.yml`, `expenses.yml` or a presentation deck. This is how GitHub builds. Without it a missing string shows its raw key (for example `nav.faq`) on the page. | Before you push a template or string change |
| `$env:ONLY = "events"; npx @11ty/eleventy --serve` | Builds only the `src/pages/` files whose **name starts with** one of the words. `events` builds `events.njk` and `events-ics.11ty.js`; `"documents,search"` builds both pages. Much faster, but links to the other pages say "not found". (`events` does not build the events' own pages: write `event` for those too. `event-share` builds the templates of those pages — `event-share-leaf.njk`, `event-share-series.njk`, `event-share-cancelled.njk` and, for their old addresses, `event-share-redirect.njk`, 5.4.) | You work on one page |
| `$env:PATH_PREFIX = "/aagrapevine/"; npx @11ty/eleventy` | Builds with the GitHub Pages folder in every link, like the live site. With `--serve` the site then opens at <http://localhost:8080/aagrapevine/>. | You changed how links are written |
| `$env:COMMITTEE_EMPTY = "1"` (also `HOME_EMPTY`, `LIB_EMPTY`, `READ_EMPTY`, `MEDIA_EMPTY`, `PW_EMPTY`) | Shows the committee pages (or the home page, the Documents page, Read pages, media pages, Published writers) as if there were no content: the "nothing here yet" cards. | You change an empty state |
| `$env:MONTHLY_NOW = "2026-11-01"` | Pretends today is that day for the monthly toolkit and the digest (since October 2026 also for the committee meeting dates in the month calendar files, `/monthly/YYYY-MM/…ics`; since round 39 also for the bingo cards' first-date words, "…, Google Meet, from Jan 6", while our Grapevine Meeting's first date is ahead: `eleventy/filters/bingo.js` firstDate). The weekly open meetings' cards and calendar files, the decks' meeting rows, and the first date in the `/meetings/` share text and on the `/share/` poster (`committee.js` seriesFrom) keep the real clock. | You preview next month |
| `$env:WRITERS_ARCHIVE = "tests/fixtures/writers_archive/site_sample.json"` | Builds the Texas writers archive on `/published/` from that file instead of `data/site/writers_archive.json` (the small test sample: about 20 stories of every kind; `src/_data/db.js`). | You work on the archive's look |
| `$env:STRICT_BUILD = "1"` | Fails the build on any **build warning** (since October 2026, `eleventy/build-warnings.js`): a missing icon (`[icon]`, or `[community]` / `[media]` / `[read]` / `[published]` for a page's own icon set), a page missing from the sitemap (`[sitemap]`), a problem in what search engines read (`[seo]`, 7.4), a link in the data that had to be repaired or hidden (`[links]`). The end of the build lists them, each once with its count (`[icon] missing icon: x (×245)`). Off when empty or `0`, `false`, `no`, `off`. This is how the **Code check** builds. | Before you push a template, icon or page change |
| `$env:BUILD_WARNINGS = ".tmp\warnings.txt"` | Writes the build's warnings to that file, one per line (empty: none). *Website update* uses it for its run summary. | You want the list without failing the build |
| `$env:POSTER_SHARE = "1"` | The month pages (`/monthly/YYYY-MM/`) name `share.png` beside them as their link-preview picture; then `python -m scripts.ops.poster_share _site` makes those pictures (Playwright, [Automation and troubleshooting §4.2](automation-and-troubleshooting.md#42-website-update-and-its-three-modes)). Without it the pages keep the committee's card. | You work on the posters' share pictures |
| `$env:SITE_DATA = "tests/fixtures/…"`, `$env:TRANSLATION_OVERRIDES = "…"` (since round 37 also `$env:CONTENT_EVENTS`: the `content/events` folder whose `cancelled:` lines the build reads itself) | Test switches: read every `data/site` file from that folder (`src/_data/db.js`), or the overrides the decks print beside La Viña's theme from that file (`eleventy/filters/presentations.js`), so a test never depends on the day's data or the committee's own words. | Tests only |

> **Note:** `I18N_STRICT` (and the `…_EMPTY` switches) are on for **any** value, even `"0"`. To turn
> one off, remove it: `Remove-Item Env:I18N_STRICT`.

> **Note:** in **Git Bash** write `MSYS_NO_PATHCONV=1 PATH_PREFIX=/aagrapevine/ npx @11ty/eleventy`.
> Without `MSYS_NO_PATHCONV=1`, Git Bash turns `/aagrapevine/` into a Windows folder path.

> **Note:** saving only a `.css` file does not start a rebuild while the server runs. Eleventy watches
> templates, `src/_includes`, `src/_data`, `src/_i18n`, `config/`, `data/site/` and the copied files,
> not the stylesheets. Save any template, or stop and start the server, to see a style change. After a
> change to `eleventy.config.js` or a file in `eleventy/filters/`, always stop (Ctrl+C) and start the
> server again, so the new code is loaded.

> **Note:** the built site installs a service worker on `localhost` too, so your browser keeps copies
> of the pages you opened. For a clean first visit: browser DevTools → Application → Storage →
> **Clear site data**.

The build writes everything into the folder `_site/`. Git ignores it. Never edit it: it is rebuilt
every time.

---

## 4. How the site is put together

```text
 INPUTS                              THE BUILD  (npx @11ty/eleventy)              OUTPUT  _site/  →  GitHub Pages
 config/*.yml       settings         src/_data/*.js      global data              /  and  /es/   (every page twice)
 data/site/*.json   the daily sync   src/pages/          one template per page    /feed.xml  /events.ics  /sitemap.xml
 src/_i18n/*.json   all UI words     src/_includes/      layout, partials, macros /search-index.json  /sw.js  /build.json
 content/bulletin/  attachments      eleventy/filters/   view models              /bulletin/files/…
                                     Tailwind, after the build → main.css and      /assets/css/main.css, booth.css …, js, img, fonts
                                     the seven area stylesheets                    /monthly/YYYY-MM/…ics  /events/<card>/
```

- **The build never fetches anything.** All content comes from the committed JSON in `data/site/`
  (the daily sync writes it) and the YAML in `config/`. A source that is down never breaks the build.
  The build stops only on a code error, a missing UI string or a bad config file (on GitHub, where
  `I18N_STRICT=1` is always on).
- **One template, two pages.** Every page template "paginates" over the list `languages`
  (`["en", "es"]`, in `src/_data/languages.js`). The variable `lang` is `"en"` on the first page and
  `"es"` on the second. (The month and session pages paginate over their own lists, which hold both
  languages: `monthlyPages`, `orientation.pages`.) The `permalink` line decides the two addresses:

  ```yaml
  ---
  pagination: { data: languages, size: 1, alias: lang }
  permalink: "{{ '/' if lang == 'en' else '/es/' }}events/index.html"
  layout: layouts/base.njk
  pageKey: events
  titleKey: nav.events
  descKey: committee.events.meta_desc
  pageScripts: ["/assets/js/committee.js"]
  ---
  ```

  This is the real front matter of `src/pages/events.njk`. It writes `/events/` and `/es/events/`.
  Spanish addresses keep the English word (`/es/events/`, never `/es/eventos/`).

**Folder map**

| Folder or file | What is in it | Edit it? |
|---|---|---|
| `src/pages/` | One template per page (`*.njk`) and the generators of non-HTML files (`*.11ty.js`) | Yes |
| `src/_includes/layouts/base.njk` | The frame of every page: `<head>`, header, footer, scripts | Carefully |
| `src/_includes/partials/` | `header.njk`, `footer.njk`, `comfort-panel.njk` (the "Aa" panel), `lang-banner.njk`, `icon-links.njk` (since round 37: the six favicon and app-icon links of every `<head>`), `event-page.njk` (since round 37: the body of every event's own page) | Yes |
| `src/_includes/macros/` | Reusable building blocks: `ui.njk` (hero, section heads, cards…), `media.njk`, `monthly.njk`, `orientation.njk`, `presentations.njk`, `booth.njk`, `question.njk`, `ctm.njk`, `events.njk` (since round 35), `event-page.njk` (since round 37: the event pages' blocks) | Yes |
| `src/_includes/icons/` | Our own SVG icons (grapes, instagram, safari-menu, spotify, youtube) | Add new ones here |
| `src/_includes/pwa/sw-core.js` | The service worker's logic | Rarely |
| `src/_data/` | Global data every template can read (`site`, `nav`, `db`, `meeting`, …) | Yes |
| `src/_i18n/` | Every button, heading and sentence, in English and Spanish (one JSON file per area) | Yes, often |
| `src/assets/css/` | `main.css` (design system), small entry files of the page areas that have a stylesheet of their own (`bingo.css`, `booth.css`, `expenses.css`, `games.css`, `home.css`, `library.css`, `monthly.css`, `orientation.css`, `presentations.css`, `published.css`, `report.css` — and, since round 40, one a game under Games), and `areas/*.css` (one file per page area) | Yes |
| `src/assets/js/` | The browser scripts | Yes |
| `src/assets/img/` | Logo (`logo-wide.png`: the header's wordmark), app icons and favicons (`favicon.ico`, `favicon.svg`, `favicon-*.png`: the grape icon, since round 37), share pictures, `hero/` (since round 56: the grapevine at the top of every page, the still pictures and the parts of the live one, 12.9), app screenshots (the install sheet's: `app-screenshot-<lang>-narrow.webp` is Home on a phone, 1080 × 1920 — retake them from a fresh build when Home or the meeting changes: `python -m scripts.ops.app_screenshots _site`, a frozen clock before the next committee meeting, no member's name or face; `-wide` is GVR / RLV 101 on a computer, 1920 × 1080: the same command with `--wide`, since round 56) | Yes |
| `src/assets/cache/` | Thumbnails the daily sync downloads | No (the bot writes it) |
| `eleventy.config.js` | Eleventy's settings, the shared filters, the Markdown rules, Tailwind | Carefully |
| `eleventy/filters/*.js` | One file of filters per page area (the "view models") | Yes |
| `eleventy/script-json.js` | The safe way to put JSON inside a `<script>` | Rarely |
| `eleventy/central-time.js` | The site's one time-zone module (since October 2026): the zone's offset, wall-clock times, the monthly rule's dates, time ranges, calendar `SEQUENCE` numbers; since round 39 also how a date from the data is read (`toDate`: "2026-10" is October 1, a time without a zone is Central wall-clock time on any computer), an instant's Central day (`ymdOf` — every page and script, never an `"en-CA"` Intl date: `tests/test_central_time.py` `OneHelper`) and when an event spans several days (`spansDays`). The build imports it, and `src/pages/central-time.11ty.js` copies it for the browser as `/assets/js/central-time.js` (`window.GVTime`) | Carefully: it must end with **one** plain `export { … };` list, or the build stops; what only the build uses goes between a `// (build only: …)` line and a `// (build only: end)` line, so the browser's copy (it comes with every page) leaves it out |
| `eleventy/icons.js` | The icons (since October 2026): `iconSvg` (the `{% icon %}` shortcode), `iconSprite` (one sprite per page) | Rarely |
| `eleventy/event-pages.js`, `eleventy/event-page-model.js`, `eleventy/cancelled-events.js`, `eleventy/cancelled-pages.js`, `eleventy/search-sections.js` | Since round 37: the events' own pages — which page each event gets, its kind, its address (`event-pages.js`, its INTERFACE comment at the top is the reference) and what it says (`event-page-model.js`); the cancelled events (the build's cut, the notices); the sections of the long pages the site search lists. Plain modules, **not** in `eleventy/filters/` on purpose: every file there is loaded as a plugin, and `tests/test_unused_code.py` wants every filter it registers used | Carefully |
| `config/` | Settings: `site.yml`, `carry.yml`, `orientation.yml`, `history.yml`, `expenses.yml`, `presentations/` | Yes ([Settings](settings.md)) |
| `content/` | Hand-written events and bulletin posts, `instagram.yml`, the booth display's slides (`booth/booth.csv`), the bingo cards' squares (`bingo/bingo.csv`), the two archive files behind the Texas writers archive (`archive/`) | Yes ([Flyers and events](flyers-and-events.md), [Bulletin](bulletin.md), [Booth display](booth.md), [Bingo cards](bingo.md), [Writers archive](writers-archive.md)) |
| `data/site/*.json` | The content the sync writes (events, articles, videos, Drive files, status…) | No (the bot writes it) |
| `data/translations/` | Translation fixes (`overrides.yml`, `glossary.yml`) | Yes ([Translations](translations.md)) |
| `tests/` | Python tests (some run the site's JavaScript with Node) | When you change code |
| `_site/`, `node_modules/`, `.cache/` | Built site, installed tools, downloads (the booth display's saved photos and videos, the translation models) | No (generated, not in Git) |

---

## 5. Every page: address, template, data, script, style

Every page below exists in English and Spanish: the Spanish address is `/es/` plus the same path
(`/meetings/` → `/es/meetings/`). The live address is `https://grapevine.neta65.org` plus the
path. Every page also loads the shared scripts (`central-time.js`, `app.js`, `hero-vine.js`, `install-core.js`,
`pwa.js`, Alpine) and the stylesheet `main.css`. `main.css` holds most area files; since October 2026 six
areas have a stylesheet of their own, which only their pages link with `pageStyles` (marked **own sheet** below,
section 10.4). "CSS area" says which file holds the page's own styles.

### 5.1 The pages

| Page (English address) | Template in `src/pages/` | `pageKey` | Main data | Own scripts (`pageScripts`) | CSS area |
|---|---|---|---|---|---|
| Home `/` | `index.njk` | `home` | everything, through `db \| homeData`; `meeting`; `site` | `lite-yt-embed.js`, `home.js`, `shop.js` (style `lite-yt-embed.css`) | `home.css` (own sheet since November 2026) |
| What's new `/whats-new/` | `whats-new.njk` | `whats-new` | `db.whatsnew` (each entry's `data-seen` and the page's `#wn-seen` list for *New since your last visit*: filters `cmWnSeen`, `cmWnSeenList`) | `community.js` (plus a small script in the page itself, right after that line) | `community.css` |
| Read `/read/` | `read.njk` | `read` | `db.articles`, `db.spotlight`; `site.links.gv_read_aloud` (since round 51: the Grapevine Read Aloud note under *Many stories are for subscribers*, `macros/connect.njk`) | `read.js` | `read.css` |
| Listen `/listen/` | `listen.njk` | `listen` | `db.episodes`, `db.weekly_open`, `site.listen`, `db.videos` (La Viña's spoken stories, `#la-vina-audio`: filter `mediaSpanishStories`, macro `lvCard`), `site.links.gv_read_aloud` (since round 51 `#read-aloud`, the Grapevine Read Aloud note: `macros/connect.njk`) | `lite-yt-embed.js`, `media.js` (style `lite-yt-embed.css`) | `media.css` |
| Watch `/watch/` (since round 41: videos and Shorts by default, the weekly open meetings and the podcast episodes a chip away; since round 43 its grid is always full) | `watch.njk` | `watch` | `db.videos`, `site.watch` | `lite-yt-embed.js`, `media.js` (style `lite-yt-embed.css`) | `media.css` |
| Shop `/shop/` | `shop.njk` | `shop` | `db.shop` (also `shop \| shopCost(lang)` → `#shop-cost-data`, the *What it would cost* card `#group-cost`), `site.store_offers` (`site \| shopOffers(lang, db.drive.items)`: an offer of the stores, `#offers`, with their banners from Drive `flyers`), `db.pdfs`, `db.articles`, `db.drive` | `shop.js` | `read.css` + `shop.css` |
| GVR / RLV corner `/gvr/` | `gvr.njk` | `gvr` | `db.pdfs`, the Documents page's collections (the two kits: `libDocs` → `libCollections`), this month (`mpMonths`), `meeting`, `orientation`, `booth` (the question of the day: `macros/question.njk`, filter `boothDaily`), `site.about_videos` + `site.media` + `db.videos` (About's two videos, compact, beside the question: filter `readAboutVideos`, macro `media.magVideo` with `compact` — the committee's own copy in Google Drive's own player once Play is pressed), `site.links` (*Pass it on*, `#pass-it-on`: the registration links and `gvr_office_email` / `rlv_office_email`; since round 51 `google_group` / `lv_whatsapp`, the two groups to join in `#steps` *Stay up to date*), `bingo` (the `#bingo` teaser's small sample card: filter `bingoSample`) | `read.js` (`lite-yt-embed.js` and its style only for a video without a Drive copy: `media.ytAssets`) | `read.css` |
| Games `/games/` (Committee › Games, since round 40) | `games.njk` | `games` | `games` (`src/_data/games.js`: the seven games, each shown only when its page file `games-<slug>.njk` exists — [Games](games.md)) | none | `games.css` (own sheet since round 40: `areas/games.css`, `gm-`) |
| Bingo `/games/bingo/` (the GVR / RLV corner's `/gvr/bingo/` until round 40) | `games-bingo.njk` | `games` | `bingo` (content/bingo/bingo.csv: `src/_data/bingo.js`; the no-JS sample card: filter `bingoSample`; `#bingo-data`: the squares, `bingo.info` and the card words of both languages, filter `tGroup`) | `bingo-core.js`, `bingo.js` | `bingo.css` (own sheet) |
| Word Search `/games/word-search/` (round 40) | `games-word-search.njk` | `games` | `games`, `wordsearch` (content/games/word-search.csv: `src/_data/wordsearch.js`, `loadWordSearch`; the no-JS sample sheet: filter `wordSearchSample`; `#wds-data`: the words, the themes, the builder's and both languages' sheet words) | `games-core.js`, `games-ui.js`, `word-search-core.js`, `word-search.js` | `word-search.css` (own sheet: `areas/games.css` + `areas/word-search.css`, `wds-`) |
| Crossword `/games/crossword/` (round 40) | `games-crossword.njk` | `games` | `games`, `crossword` (content/games/crossword.csv: `src/_data/crossword.js`, `loadCrossword`; the no-JS sample: filter `crosswordSample`; `#xw-data`) | `games-core.js`, `games-ui.js`, `crossword-core.js`, `crossword.js` | `crossword.css` (own sheet: `areas/games.css` + `areas/crossword.css`, `xw-`) |
| Missing Titles `/games/missing-titles/` (round 40) | `games-missing-titles.njk` | `games` | `games`, `db.shop` (the Shop's books, `books` of data/site/shop.json, through filter `titlesBooks`; the no-JS sample: filter `titlesSample`) | `games-core.js`, `games-ui.js`, `missing-titles-core.js`, `missing-titles.js` | `missing-titles.css` (own sheet: `areas/games.css` + `areas/missing-titles.css`, `mtl-`) |
| Prize Wheel `/games/prize-wheel/` (round 40) | `games-prize-wheel.njk` | `games` | `games`, `prizeWheel` (content/games/prize-wheel.csv: `src/_data/prizeWheel.js`, `loadWheel`; the no-JS sample: filter `wheelSample`) | `games-core.js`, `games-ui.js`, `prize-wheel-core.js`, `prize-wheel.js` | `prize-wheel.css` (own sheet: `areas/games.css` + `areas/prize-wheel.css`, `whl-`) |
| Raffle number picker `/games/raffle/` (round 40) | `games-raffle.njk` | `games` | `games` (no data of its own: the organizer types the ranges and the prizes) | `games-core.js`, `games-ui.js`, `raffle-core.js`, `raffle.js` | `raffle.css` (own sheet: `areas/games.css` + `areas/raffle.css`, `rfl-`) |
| Three on the Vine `/games/tic-tac-toe/` (round 52) | `games-tic-tac-toe.njk` | `games` | `games`, `ticTacToe` (the question cards) | `games-core.js`, `games-ui.js`, `tic-tac-toe-core.js`, `tic-tac-toe.js` | `tic-tac-toe.css` (own sheet: `areas/games.css` + `areas/tic-tac-toe.css`, `ttt-`) |
| GVR / RLV 101 `/orientation/` | `orientation.njk` | `orientation` | `orientation` (config/orientation.yml), `presentations` (config/presentations/), `db.drive` | `orientation.js`, `presentations-core.js`, `presentations.js` | `orientation.css` + `presentations.css` (own sheets) |
| One session `/orientation/<id>/` (6 today) | `orientation-lesson.njk` | `orientation` | one lesson of `orientation` | `orientation.js` | `orientation.css` (own sheet) |
| Monthly toolkit `/monthly/` | `monthly.njk` | `monthly` | `db \| mpMonths`, `carry`, `db \| rpModel` (the district report at `#report`), `db \| rpArea(site)` (the Area report's pieces, `#rp-area`) | `monthly.js`, `report.js` | `monthly.css` + `report.css` (own sheets) |
| One month `/monthly/2026-10/` (13 months) | `monthly-month.njk` | `monthly` | `monthlyPages`, `mpMonth` | `monthly.js` | `monthly.css` (own sheet) |
| Monthly digest `/digest/` | `digest.njk` | `digest` | `db \| cmMonthlyDigest` (last month) | `community.js` | `community.css` |
| Share your story `/contribute/` | `contribute.njk` (the story recorder: `partials/story-recorder.njk`) | `contribute` | `db.editorial` (also the recorder's topic list, filter `readRecTopics`, and each deadline's *Add to my calendar*, filter `mpDeadlineCals`; the card `#deadlines-calendar`: `{% cmSubscribe lang, site, "deadlines" %}`), `site.contact_email` (the recorder's device report), `db.audio_project` (also the recorder's lengths, address and La Viña's sentence), `site.links`, `db.events` (workshops), `db.drive`, `db.pdfs` | `read.js`, `recorder-core.js`, `recorder.js` (the recorder fetches its MP3 encoder from `/assets/vendor/` on first use) | `read.css` + `community.css` (`cm-rec-*`: the story lines and the recorder) |
| Published writers `/published/` | `published.njk` | `published` | `db.spotlight` (filter `pwView`), `db.writers_archive` (filter `pwArchive`: the Texas writers archive, `#archive`, section 5.5), `db.editorial` | `published.js`, `published-archive.js` | `published.css` (own sheet since November 2026) |
| Meetings `/meetings/` | `meetings.njk` | `meetings` | `site.meeting` (since round 46 its `oiaa_listing`, filter `cmOiaa`: our listing in OIAA's meeting directory, the `oiaaLine` at the foot of both meetings' *How to join*), `db.meetings`, `db.weekly_open`, `db.drive`; `site.links` and `site.meetings.feeds` (the *New to AA?* card `#new-to-aa`: `ui.newcomerCard`, filter `ncOffices`) | `committee.js` | `committee.css` |
| Events `/events/` | `events.njk` | `events` | `db.events` (filter `cmEvents`; `cmEventsFold`: by whole years — the rest of the build's year open and, from November on, the next year too; a later year folded behind "Show 2028 dates", since round 30) + the meeting rule; `site \| cmSeriesNext("grapevine-meeting")` (the pinned *Our monthly meetings* block `#ev-pinned`: the next committee meeting and the next Grapevine Meeting, since round 30); `db.weekly_open` (filters `cmWeeklyAll`, `cmWeeklyCal`: the *Weekly open meetings* block `#ev-weekly`, since November 2026); the sidebar's *Next 5 weeks* calendar `#ev-cal` (filter `cmCalWeeks`: the list's upcoming events + the weekly open meetings, since November 2026) | `committee.js` (`cmEvents`: the chips, the fold, a link's way to its card — also the window event `cm:reveal`; the calendar's days, "today" and its day list) | `committee.css` |
| An event's own page `/events/<card anchor>/` (since round 35 for a few events, since round 37 for every event of `/events/` but the committee meeting; section 5.4) | `event-share-leaf.njk` (every event's; indexable all of them since round 43), `event-share-cancelled.njk` (a cancelled event's notice) — all with JavaScript front matter whose imports are read from the repository's top folder | `events` | `db.events` through `eventPageData(full)` (`eleventy/event-page-model.js`, on the plan of `eleventy/event-pages.js`); `committee.js` `eventPageMeta`, `cmEventPageLd`; `src/_includes/partials/event-page.njk`, `macros/event-page.njk`; the notice alone: macro `evm.kindBadge` | `committee.js` | `committee.css` (`.evp-*`; the Details column stays in view by `main.css`'s `sticky-aside`) |
| A series' own page `/events/series/<key>/` (since round 37) | `event-share-series.njk` | `events` | the plan's `hubs` (`eventPageData(full).hubs`): each enabled `recurring_events:` series with a date to come | `committee.js` | `committee.css` (`.evp-*`) |
| The committee meeting's dates `/events/series/committee-meeting/` (since round 38) | `events-committee.njk` (JavaScript front matter) | `events` | `committee.js` `committeeDatesPage` (every committee meeting still to come, from `normalizeEvents`; none: no page); since round 54 `eleventy/event-page-model.js` `committeePageModel` (which dates get a full card — a guest speaker or a flyer of their own —, the next date's flyer, the row of the meeting's presentation, the other events) and `macros/event-page.njk` (`crumbs`, `facts`, `flyerBig`, `useful`, `minis`); `macros/events.njk` `calMenu` | `committee.js` (`datesSettle`: every card drawn for a link's landing — `cm-cv-all` in the HTML, so without JavaScript too —, then, 2 s after load, only those near the screen, as on `/events/`) | `committee.css` (`.cm-event`, `.evp-*`) |
| Documents `/documents/` (since round 41 the Library, `/library/`, and the Portfolio, `/portfolio/`, in one page) | `documents.njk` | `documents` | `db.pdfs` + `db.drive` (filter `libDocs(lang, site, presentations)`: the official documents and the committee files `committee.js` `isDocItem` picks; `cmDocTabs` + `cmDocTeaser` for the hero's "Flyers to share"), `site.drive.pinned_flyers`, `presentations.decks` ("Present on the web") | `minisearch.js`, `search.js`, `library.js` (no `committee.js`) | `library.css` (own sheet, with Search) |
| Photos `/photos/` | `photos.njk` | `photos` | `db.drive` (filters `cmAlbums`, `cmCovers`: the magazine covers), `db.events` | `glightbox.min.js`, `committee.js` (style `glightbox.min.css`) | `committee.css` |
| Bulletin `/bulletin/` | `bulletin.njk` | `bulletin` | `db.announcements` (filter `cmAnnouncements`); since round 46 `db.area_emails` with `site.sources.area_emails` (filter `cmAreaEmails`: the Area's e-mails, `#area-emails`); since round 64, right above them, `db.group_emails` with `site.sources.group_emails` and `site.links.google_group` (filter `cmGroupEmails`: the committee's own, `#committee-emails` — one macro, `mailSection`, draws both); since round 47 each post's head for paper (`cmQrBits`: its QR code as a few bytes, drawn by `committee.js` `annQr` when *Print / save* — `annPrint` — prints it; `md`'s `paper` option: the links' addresses) | `committee.js` | `committee.css` ("the bulletin on paper") |
| Tracker `/tracker/` | `tracker.njk` | **`expenses`** | `expenses` (config/expenses.yml) | `expenses-core.js`, `expenses-files.js`, `expenses.js`, `committee.js` | `expenses.css` (own sheet) |
| Instagram `/instagram/` | `instagram.njk` | `instagram` | `db.instagram` | `media.js` | `media.css` |
| QR Post `/share/` | `share.njk` | `share` | `site.url` (QR codes), `site.meeting` and `recurring_events` → `grapevine-meeting` (the poster's two meetings) | `community.js` | `community.css` |
| About us `/about/` | `about.njk` | `about` | `history` (config/history.yml), `site.about_videos`, `site.media`, `db.videos` (`#videos`: filter `readAboutVideos`, one `media.magVideo` card each — the committee's own copy in Google Drive's own player once Play is pressed, `eleventy/site-media.js` `embed`), `booth` (the question of the day under the timeline: filter `boothDaily`); `site.links` (the Carry the Message card closing `#committee`, `#ctm`: `ctm.card`); the booth display reads `/about/booth.json` in the browser | `booth-core.js`, `booth.js`, `read.js` (the question card); `lite-yt-embed.js` and its style only for a video without a Drive copy (`media.ytAssets`) | `read.css` + `booth.css` (own sheet) |
| Accessibility `/accessibility/` | `accessibility.njk` | `accessibility` | `site.phone_access`, `site.meeting`, `db.weekly_open`, `db.shop`, `db.videos`, `site.links` (since round 51 also `gv_read_aloud`: the Grapevine Read Aloud note in `#audio`, `macros/connect.njk`) | none | `access.css` |
| Saved pages & app `/offline/` | `offline.njk` | `offline` | `site.links`, `site.phone_access`, `db.weekly_open` | none (`pwa.js` is on every page) | `pwa.css` |
| Search `/search/` | `search.njk` | `search` | `/search-index.json` (loaded in the browser) | `minisearch.js`, `search.js` | `library.css` (own sheet) |
| Stay updated `/stay-updated/` (since November 2026) | `stay-updated.njk` | `stay-updated` | `site` (the contact address, the links — since round 51 the two groups to join, `#groups`: `links.google_group` and `links.lv_whatsapp`, a card for each one that is set, the e-mail group's (`#group-email`, where the Bulletin's button leads) with *Past e-mails* while `cmGroupEmails` has one, since round 64; the Area's e-mails' sign-up card: `cmAreaEmails`), `db \| mpMonths` (this month's calendar file), `db.weekly_open` (`cmWeeklyAll`, `cmWeeklyCal`; a card's title is marked with the language its words are in, `titleLang`: La Viña's English title on `/stay-updated/` carries no `lang="es"`, Grapevine's English one on `/es/` is `lang="en"`, since round 41) | none | none (shared components) |
| Update status `/status/` (a page to find since round 43; what moves with each update is `data-lastmod="skip"`, 6.6) | `status.njk` | `status` | `db.status` | `community.js` | `community.css` |
| Page not found `/404.html` | `404.njk` | `404` | `site.contact_email`; `site.links` (the short *New to AA?* card, in both languages: `ui.newcomerCard` with `compact`; the root page also answers a missing `/es/…` address, where a small inline script after the cards puts the Spanish one first; the Carry the Message card under the 9 popular pages, `#nf-ctm`: `ctm.card` with `both`, its words in the other language too, and on a missing `/es/…` address a small inline script after it puts La Viña's button first) | `community.js` | `community.css` |

`lite-yt-embed.js`, `minisearch.js` and `glightbox.min.js` are open-source libraries the build copies
to `/assets/vendor/`; so is the story recorder's MP3 encoder (`wasm-media-encoder.min.js` + `lame-mp3.wasm`),
which `recorder.js` fetches the first time the microphone is turned on instead of listing it in `pageScripts`.
All other scripts are in `src/assets/js/` (published at `/assets/js/`).

> **Note:** the Tracker's `pageKey` is `expenses` (its old name), while its address is `/tracker/`
> and its committee tab is called `tracker`. Menu highlighting uses the `pageKey`.

The **booth display** is a section of its own on `/about/` (`#booth`, after `#committee`; "Booth display" /
"Pantalla para la mesa" in the page's "On this page" bar). `src/_includes/macros/booth.njk` prints the section and,
at the end of the page, the player's dialog shell and its words (`#gvb-config`); `src/assets/js/booth-core.js` (the
logic, `window.GVB`) and `booth.js` (the screen) run the show; `src/assets/css/areas/booth.css` is its look; its
words are the `booth.*` keys of `src/_i18n/booth.json`. The show itself is the file `/about/booth.json` (section
5.4). The address `/about/?booth=start` opens it at once. Everything else about it — the CSV, the Drive folder, the
settings, the player — is in [Booth display](booth.md).

### 5.2 The home page, section by section

`src/pages/index.njk` is the biggest template. Every section is left out when it has no data, so the
home page never shows an empty section. All data goes through `D = db | homeData` (the `HOME_EMPTY`
switch blanks it). The filters are in `eleventy/filters/home.js`. To find a section in the template,
search for its heading id.

| Section (heading id) | English heading | What it shows | Filter |
|---|---|---|---|
| Hero (`homeHero`, `home-title`) | key `home.hero_title` | The welcome; `*words*` in that string show in gold italics; the line under it marks *Area 65* for the glossary (`\| gloss(L)`). Buttons: **Find an AA meeting near you** (AA's own finder: `links.aa_find` / `aa_find_es`, a new tab) and **See what's new**. From 1024 px our two monthly meetings on the right: the next committee meeting card with a live countdown (`src/assets/js/home.js`), and under it (since November 2026) a compact card for the next **Grapevine Meeting** — its date and time, "First meeting" on its first date (January 6, 2027), "En inglés" on `/es/`, **Join on Google Meet** and **Details** (→ `/meetings/#grapevine-meeting`); no countdown and no Add to calendar (its section on Meetings has both). With both cards the Home hero is taller than the other pages' 30rem: about 590–640 px from 1280 px wide, 640–685 at 1024 (the guest speaker's line adds about 45). Below 1024 px both cards are the first block under the hero, in the same order (their titles are an `<h2>` there only: in the hero they are a `<p>`, so the page's outline names each card once). Once a built meeting is over, the browser rolls each card on to the next date and writes its time line with the site's own helper (`GVTime.timeRange`, since October 2026), the same words as the build: an overnight meeting reads "10:00 PM – 1:00 AM CDT", never two numeric dates. | `meeting.next`; `site \| cmSeriesNext("grapevine-meeting", …)` (`config/site.yml` `recurring_events:`) |
| `choose-title` | Where would you like to start? | Four big buttons (since November 2026), each to the page that does it best: *I'm new to AA* (`/meetings/#new-to-aa`, with the line `newcomer.line` — Home's one way to the *New to AA?* card), *I'm a group rep (GVR / RLV)* (`/gvr/`), *I want to write my story* (`/contribute/`, with the next story deadline while there is one: `homeThemes`' first dated theme, hidden once its day is over), *I want to subscribe* (`/shop/#subscriptions`, "Subscriptions from $… a month": `shopFromMonthly`). One column on a phone, two in a row from 640 px (since round 38b a flex row, two to a line: *I want to write my story* the wider one on its line, about 63 % (about 70 % from 896 px at 100 % text with normal spacing, *I want to subscribe* kept to 29 %), while its deadline line shows — `:has()` on `.home-choose-due`, `home.css` 1d —, halves when there is no deadline), four from 1280 px (the third, *I want to write my story*, the wordiest, in a wider column: `home.css` 1d — add, take out or reorder a button and change that line too); at 115 % text with relaxed spacing two from 672 px and four from 1440 px, at 130–150 % one column (no word broken in two) | the list `choices` in `index.njk`; `homeThemes` |
| `pins-title` | Pinned on the Bulletin | Only while a pinned bulletin post is on (since November 2026): one quiet card between the four buttons and the daily quote — each pinned post (two at most, newest first) as its title, one line of it and **Read** (to the post on `/bulletin/`); each goes at the end of its `until` day (`data-gv-expire`), the card with the last one. No pinned post: no card | `cmAnnouncements` (the Bulletin's own list), `selectattr("_pinned")` |
| `quote-title` | Daily quote | Today's Grapevine and La Viña quotes (at most 2 days old) | `homeDailyQuotes` |
| `mag-title` | The latest from Grapevine & La Viña | The latest issue of each magazine with its 3 newest stories (the summaries from 640 px), the Book of the Month while the stores' offer is on, and one line to the themes and deadlines (`/contribute/#deadlines`) and *Story deadlines in my calendar* (`/contribute/#deadlines-calendar`) | `homeLatestIssue`, `shopBotm` |
| `lw-title` | Stories you can hear and see | The featured podcast episode (it plays here) beside **More episodes**: the next three (two on a phone), every show represented, each with a play button that loads it into the episode card's player, and under them the weekly open meetings' line. Under the two cards the newest video as one compact strip (since November 2026, the owner's choice — no video rail): a small video that plays right there (privacy-enhanced), its badges, title, date and length, and *Subscribe on YouTube* from 640 px (on a phone *All videos* in the section's head is the way on); never the YouTube copy of an episode shown above it, and (round 41) of a kind Watch lists by default — a story or an ASL share, a weekly open meeting's recording or a podcast episode only when there is no other — so *All videos* opens a list that has it. The player (`home.js` `homePlayer`, shared by the two cards) keeps Listen's saved places on the device (`gv:audio:pos`, `gv:audio:last`): "Played" on finished episodes, and *Continue listening: &lt;title&gt; — 23 min left* with **Resume** for one left part-way (more than 30 seconds in, in the last 60 days) | `homeEpisodes`, `homeVideos` |
| `events-title` | Upcoming events | Up to 3 coming events: the next date of each monthly series the committee holds, then the soonest one-off events (the very next committee meeting and our Grapevine Meeting are left out: the hero shows them); fewer than 3: the *Never miss a meeting* calendar card | `homeEvents`, `homeEventInfo`, `homeEventEnd` |
| `more-title` | More on this site | One link card each (since November 2026): Bulletin, Documents, Presentations, Games, Published writers, Photos, Instagram, Stay updated — the sections Home had for the Bulletin, the documents, the writers, Instagram, the committee's uploads and Photos moved to their pages (since round 41 the Library's and the Portfolio's two cards are the one Documents card); Presentations (`/orientation/#presentations`: every ready-made deck) and Games (`/games/`) joined in round 43. Eight cards of one height, always in full rows: two columns on a phone (the names only; a small phone's cards leave the icons out), four from 1024 px; at larger text or with relaxed spacing the four start later and a small phone gets one column — the room each card has decides, so no name breaks in two (`areas/home.css` section 8: a longer name means new limits there). Another card means another number: look at the columns again | the list `moreLinks` in `index.njk` |

### 5.3 Old addresses that still work (redirect stubs)

These tiny pages send visitors to the new address. They keep the `#anchor` and `?query`, work
without JavaScript (a "meta refresh") and are left out of the sitemap, the site search and the page lists. Their head is
one shared partial since round 43, `partials/redirect-head.njk`: an instant refresh and a canonical to the new page —
which search engines read as a permanent redirect ("Page with redirect" in Search Console: right, and it never reaches
zero) —, and the title, description, Open Graph and X tags of the page they lead to, so an old link shared in WhatsApp
still shows its card. (Until then they were marked `noindex`.)

| Old address (and its `/es/` twin) | Goes to | Template |
|---|---|---|
| `/announcements/` | `/bulletin/` | `announcements-redirect.njk` |
| `/app/` | `/offline/#steps` | `app-redirect.njk` |
| `/districts/` | `/monthly/#report` | `districts-redirect.njk` |
| `/expenses/` | `/tracker/` | `expenses-redirect.njk` |
| `/gvr/bingo/` (since round 40) | `/games/bingo/` — a bingo link's whole setup is in its `#hash` (`#grid=5x5&code=…`), so an old link or QR code still makes the very same cards | `gvr-bingo-redirect.njk` |
| `/library/` (since round 41) | `/documents/` — the Documents page reads the Library's words, so `?col=gvr-kit`, `?cat=…`, `?q=…` land filtered | `library-redirect.njk` |
| `/meeting/` | `/meetings/#committee-meeting` (a link with its own `#anchor` keeps it) | `meeting.njk` (not the Meetings page: that is `meetings.njk`) |
| `/portfolio/` (since round 41) | `/documents/` — the Portfolio's `#docs-<type>` anchors become the Type filter (`?cat=<type>`: `#docs-flyers` → `?cat=flyer`), `#doc-list` brings the list into view, `#how-docs` opens the members' how-to; since round 41b an old anchor typed or followed in the tab that already shows `/documents/` does the same, and Back is the state before | `portfolio-redirect.njk` |
| `/subscribe/` | `/shop/` | `subscribe-redirect.njk` |
| `/monthly/<one of the 12 months before this one>/` (since October 2026; before, 3: printed posters' QR codes keep working for a year) | `/monthly/` | `monthly-past.njk` |

To keep an address alive after renaming a page, copy one of these (recipe [12.5](#125-rename-a-page-and-keep-the-old-address-working)).

**An address that turned around** (since round 41b): until round 41 `/documents/` itself was a stub, to `/portfolio/`;
now `/portfolio/` and `/library/` forward to `/documents/`. A device can still hold the old `/documents/` stub in the
offline worker's copies, and the two stubs then sent the visitor back and forth for good whenever the page could not
answer (offline, or a signal that hangs). Two things prevent that: these two stubs use
`partials/forward-fresh.njk` instead of the plain script — it takes a kept copy of the target that is itself a
forwarding page out of the caches before it goes on (a few milliseconds, 1.5 s at most; the meta refresh is inside
`<noscript>`, so it never goes on first) —, and the worker never answers with kept stubs that lead round in a circle
(`keptCopy` in `sw-core.js`, section 13). Those milliseconds are enough for a browser to paint the page, so its script
hides its words (`data-forwarding` on `<html>`; never without JavaScript) until it has to stay, 1.5 s have passed or the
page comes back from the back-forward cache: a normal forward shows the bare paper, in the visitor's colors — the choice
made on the site (`gvlv-theme`), else light — a first visit is always light, whatever the device's setting (the
stub's `<style>`, `color-scheme: only light`; since round 50).

### 5.4 Files that are not pages

These generators live in `src/pages/` too (`robots.njk` sits in `src/`). None of them is in the
sitemap. Eleventy's HTML base plugin (section 9) rewrites links in HTML only, so each of these files
writes its addresses its own way: the feeds, the calendar, the sitemap and the OpenSearch files use full
addresses, the manifest and `sw.js` add the `/aagrapevine/` folder themselves, and the JSON indexes keep plain
site paths that the page scripts complete (section 9, rule 5). (`docs/user-site/` holds the files for the NETA65
account's root address, https://neta65.github.io/ — its `robots.txt`: they are not built, the owner copies them
into the NETA65/neta65.github.io repository; README → "Search engines".)

| Address | Generator | What it is | Who reads it |
|---|---|---|---|
| `/sitemap.xml` | `sitemap.11ty.js` | Every page meant to be found, in both languages, paired with `hreflang`: 104 fixed pages (the Update status page too since round 43), and the pages of the events: since round 43 every event's page — each date of a monthly series, the magazines' calendars' events and those that are over too —, each cancelled event's notice until its day, and each series' page, `/events/series/<key>/` (below): 210 on December 3, 2026 (105 in each language), so 314 in all — the count moves with the events; a page with `sitemap: false` (the 404 page, the redirect stubs) is left out. In Website update's builds each `<url>` also gets its `<lastmod>` right after its `<loc>`: the time the page's content last changed (`eleventy/lastmod.js`, section 6.6), never the build's | Search engines: submitted once in Google Search Console and Bing Webmaster Tools (README → Search engines), and named by the site's own `/robots.txt` (on a project-site address, by `https://neta65.github.io/robots.txt` once the NETA65/neta65.github.io repository exists) |
| `/robots.txt` | `src/robots.njk` | "Allow all" + the sitemap address (`User-agent: *`, `Allow: /`, `Sitemap: <site.url>/sitemap.xml`; `tests/test_seo_robots.py` checks the three lines). Since round 35 `config/site.yml` → `search_engines.ai_training: "disallow"` adds one `Disallow: /` group per AI-training token (`__usage_ai-training`, GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, CCBot, meta-externalagent); `"allow"` (the default) keeps the three lines; any other value builds as `"allow"` with an `[seo]` warning (`aiTrainingProblem` in `eleventy/seo-check.js`). Never a `Disallow` for anything else: search and AI-search crawlers follow the `*` group | Every crawler, with the custom domain (grapevine.neta65.org): it is the root file of the address. On a project-site address nobody reads it: crawlers read only `https://neta65.github.io/robots.txt`, which comes from the NETA65/neta65.github.io repository (master copy `docs/user-site/robots.txt`, README → Search engines, step C) |
| `/llms.txt`, `/es/llms.txt` | `llms-txt.11ty.js` (since round 35) | A short plain-text guide to the site for AI tools, in the llms.txt layout (llmstxt.org): `# Grapevine / La Viña — NETA 65`, a `> ` summary (who runs the site, that it is not AA Grapevine, Inc.'s or A.A.W.S.'s, links to neta65.org, aagrapevine.org and aalavina.org, the contact address, and since round 51 the committee's e-mail group for its announcements, `links.google_group`, while it is set), the committee's monthly online meetings as rules only, since round 50 AA Grapevine's and La Viña's weekly open meetings (their name, day, time in Central — the host's beside it in English —, language and platform, from `data/site/weekly_open.json` as `/meetings/#weekly-open` shows them: `committee.js` `weeklyOpenAll`; never their ID, passcode or link), `## ` lists of the `nav.js` pages with each page's own meta description, since round 37 `## Upcoming events` (`## Próximos eventos`): the series' pages first (since round 38b the committee meeting's dates page, `/events/series/committee-meeting/`, before them), then the one-off events still to come whose page may be indexed, soonest first, each "- [its title](its address): its meta description" from the same plan as the pages — since round 50 UNCUT: a description its head cut at 160 characters is made again from its day, time and place and the whole summary (`fullText`, `summaryText`: plainLine's words in plainLine's order), then cut after a whole sentence (440 characters), never ending in "…" or in a sentence that is only a link's words ("Agenda (a Word document).") — (a series' line always gives its next date, "Next: Wednesday, January 6, 2027." — `seriesPageMeta`'s `nextText`, put first when the description was cut before it; at most 20, never a cancelled one, and none that would take the file past 24 KB — 14 KB before round 50), and an *Optional* part (the sitemap, the other language's file). Never a join link, a meeting ID or code, a passcode or a person's name. About 15 KB in English and 17 KB in Spanish on December 14, 2026; `tests/test_r35_head.py` and `tests/test_r37_links.py` check it | AI tools that look for one (Google says Search does not use it; no major AI platform has said it reads one). Out of the collections: not in the sitemap, IndexNow, the site search or the offline worker's list |
| `/lastmod.json` | `eleventy/lastmod.js`, after the build (Website update only, since October 2026) | The store of the sitemap's dates: `{v: 1, version, built, pages: {"/about/": {h, d}}}`, each sitemap page's fingerprint and date, one page per line ([docs/DATA_SCHEMA.md](../docs/DATA_SCHEMA.md#lastmodjson--the-sitemaps-dates-a-site-output-not-a-data-file)) | The next Website update — from GitHub's Actions cache, where the publish job keeps the copy of each site it published; the live file only when the cache has none (GitHub Pages' cache can serve an old copy for a while after a deploy). Not linked, not in the collections, the sitemap or the service worker |
| `/<key>.txt` (`/b815257cc8be9517930fd5dc42e22363.txt`) | `indexnow-key.11ty.js` (since October 2026) | The IndexNow key file: exactly the key in `config/site.yml` → `site.search_engines.indexnow_key`, nothing else. No file when the setting is empty or not 8–128 letters, digits or dashes (IndexNow is then off) | Bing, Yandex and the other IndexNow engines, to check that Website update's list of changed pages comes from this site |
| `/opensearch.xml`, `/es/opensearch.xml` | `opensearch.11ty.js` (since October 2026) | OpenSearch description: the site search of that language as a browser search engine (name `site.search_engine_name`, `<site.url>[/es]/search/?q={searchTerms}`, the 32 px grape favicon `favicon-32.png`, since round 37) | Browsers ("Add search engine"); every page names its language's file in `<link rel="search">` |
| `/feed.xml`, `/es/feed.xml` | `feed.11ty.js` | RSS of What's New, newest 100 items; an event's item links its own page (since round 37); the channel's `<image>` is the grape `favicon-96.png`, 96 × 96. Since round 37's fixes each item's summary leaves out the sentences that say how to join (`committee.js` `withoutJoinDetails`: a meeting ID or code, a passcode, a meeting app's link, a dial-in line) — AA Grapevine's and La Viña's own podcast captions too; the item's page still gives them to people. To publish the feed's text word for word again, take that call out of `feed.11ty.js` (an owner's choice: the feed is a copy made for machines) | Feed readers; linked in the footer |
| `/events.ics`, `/es/events.ics` | `events-ics.11ty.js` | The calendar feed: the events of `/events/`, except those that ended more than 90 days ago, and (since round 36, November 2026) the two weekly open meetings, one entry each that repeats every week in its own zone with a `VTIMEZONE` — the `UID`, words and Zoom details of the meeting's own file, a first date that never moves (`committee.js` `weeklyFeed`); since round 37 also each cancelled event (`db.events.cancelled`) for 90 days, `STATUS:CANCELLED`, "Cancelled: " before its title, `TRANSP:TRANSPARENT`. Each entry's `URL` is the event's own page (since round 37). Each entry keeps its `UID`; its `SEQUENCE` is the minutes since 2026-01-01 UTC when the file was made, so calendar apps take a changed time. No reminders, on purpose (a subscriber would get over a hundred alarms) | Google / Apple / Outlook calendars; the `#subscribe` card on `/events/`; `/events/` names it in a `<link rel="alternate" type="text/calendar">` (front matter `calendarFeed`) |
| `/monthly/YYYY-MM/neta65-grapevine-YYYY-MM-en.ics`, `/es/monthly/YYYY-MM/neta65-grapevine-YYYY-MM-es.ics` | `monthly-ics.11ty.js` (since October 2026) | One month's dates: the committee meeting, the events and series dates (the same `UID`s as `/events.ics`; for the current month only what is not over at build time) and the Grapevine and La Viña story deadlines as all-day entries (the same `UID`s as `/deadlines.ics`); since October 2026 each entry has one reminder (`VALARM`: an hour before; 9 AM the day before an all-day entry) | The month page's Dates card, "Add &lt;Month&gt;'s dates to my calendar" |
| `/meetings/weekly-open-gv.ics`, `/meetings/weekly-open-lv.ics` (+ `/es/`) | `meetings-weekly-ics.11ty.js` (since October 2026) | A weekly repeating entry (`RRULE`) for each weekly open meeting, in its own zone with a `VTIMEZONE`, with the Zoom link (the full one, with its `?pwd=…`, from the settings' `zoom_url`), meeting ID and passcode. Each file is written at one moment of the build: its first date is the next meeting not over yet (as on the `/meetings/` cards, which roll on 75 minutes after a meeting starts), and `DTSTAMP` / `SEQUENCE` come from that same moment (the real build clock, not `MONTHLY_NOW`). One reminder an hour before each meeting, with the title only (the passcode stays in the description). The same `UID` as the meeting's entry in `/events.ics` (since round 36), so a calendar that has both keeps one copy | The "Add to calendar" menu on `/meetings/#weekly-open` and on `/events/#ev-weekly` (the Google link repeats weekly too; Outlook.com's add link cannot repeat, so Outlook uses the file) |
| `/events/<card anchor>/` and `/events/series/<key>/` (+ `/es/`) | since round 37: `event-share-leaf.njk`, `event-share-series.njk`, `event-share-cancelled.njk` (`event-share-date.njk`, the `noindex` pages, until round 43; the small share pages of `event-share.11ty.js`, October 2026 to round 37, are gone) | A full page (`layouts/base.njk`, `pageKey: events`) for every event of `data/site/events.json` (not the committee meeting), past ones too while they are in the file, for each series and for each cancelled event until its day. **One plan decides everything:** `eventPagePlan(items, site, langs, {cancelled})` in `eleventy/event-pages.js` (memoized: once per build, shared by the templates, the links, `/llms.txt` and the search — templates pass `full.db.events.items`, never their pagination's `before` copy) gives each page its address, its kind (`eventKind`: the 15 rules, `type:` first), its tier and its head (`eventPageHead`: the title with its day, " — <city>" / " — <time>" when two would be the same; the description ≤ 160 characters, never how to join). The tiers (every page is indexable and in the sitemap since round 43): **leaf** (to come, at a place with a real street address in both languages — `committee.js` `eventLeaf`; a series' date too): with its Event; **page** (any other event to come; a tentative event follows the rule it fits): no Event; **past** (over): no Event; **cancelled**: the notice, with "EventCancelled" until its day; **none**: the committee meeting, an anchor unfit for an address or used twice, an event one language's list lacks. Its Event only when so in **every** language. Titles and descriptions are unique in each language (`uniqueHeads`, whatever the data says; the cancelled events' notices too, `eleventy/cancelled-pages.js`), and the h1 is the title with its day (a notice's: "Cancelled: …, <day>"). The series' pages (`hubs`): an enabled `recurring_events:` key fit for an address with a date to come — 6 dates in date order, the host's moved dates included, never a cancelled one, then every date to come and (since round 43) the past ones that still have a page; a date's page lists the dates around its own (`datesAround`), what else is within a month of it (`comingNear`) and that month's committee meeting; a series without a page has its past dates in the *Past events* of `/events/` (`evPastRows`); their title "<title> — <every Nth weekday>", no date. What each page says: `eleventy/event-page-model.js` `eventPageData(full)` → `{pages, hubs}`, translation keys plus values (no cycles); the templates translate them. A link's `file: true` (the deadlines `.ics`) gets its language in the template. The blocks that change with other events are `data-lastmod="skip"` (6.6) | The card titles and **Share** buttons of `/events/` and every other link to an event (`evHref`, 7.3), search engines and AI tools, WhatsApp / Facebook previews (the flyer — never an online meeting's, which prints how to join: `eventSharePicture`, round 43). An address whose event has left the data: the 404 page sends it on — `/events/series/<key>/` → `/events/`, `/events/ev-recurring-<key>-YYYY-MM-DD/` → `/events/series/<key>/`, any other `/events/<anchor>/` → `/events/#<anchor>` (the `?query` kept; `src/assets/js/community.js`) |
| `/deadlines.ics`, `/es/deadlines.ics` | `deadlines-ics.11ty.js` (since October 2026; `deadlinesIcs` in `eleventy/filters/monthly.js`) | Every open story deadline of AA Grapevine and La Viña (`db.editorial`'s dated themes; a theme with `status: "gone"` is left out): an all-day entry on its day, its issue and how to send a story, one reminder at 9 AM the day before. `UID` `deadline-<theme id>@neta65-gvlv` (`…-es@…`), the same as in the month files and the *Add to my calendar* download; with no deadline open, a calendar with only its `VTIMEZONE` (also in `READ_EMPTY=1` builds). Network only for the offline worker, like `/events.ics` | Members' calendars: the card *Get the deadlines in your calendar* (`/contribute/#deadlines-calendar`) and What's New's "Stay in the loop" |
| `/assets/js/central-time.js` | `central-time.11ty.js` (since October 2026) | The browser's copy of `eleventy/central-time.js` (`window.GVTime`), made at build time | `app.js`, `committee.js`; loaded on every page before `app.js` |
| `/search-index.json` (+ `/es/`) | `search-index.11ty.js` | Everything the site search can find. Since October 2026 an episode's `u` is the site's own player, `/listen/?ep=<id>`, and its optional `u2` the podcast host's page ("Episode page ↗"). Since round 37 also: each event's own page, a series' page (once the build writes it — `eleventy.contentMap` says; else its next date's page), an upcoming cancelled event's notice ("Cancelled: …", ranked low), the long pages' sections (`eleventy/search-sections.js`, recipe 12.11), the 13 month toolkits, the presentations (with "Start the presentation" as `u2`), the 2 current issues, the Drive flyers (each to the event it is for, ranked below it), the shop's Books of the Month, specialty items, offers and price notice, and the next committee meeting (date, time, platform — never the speaker, link or code). Five new kinds: `section` and `month` (filter *Pages*), `presentation` and `flyer` (*Documents*), `issue` (*Stories*). Since round 37's fixes also: every story of the Texas writers archive (`published.js` `pwArchiveItems`, the stories `/published/#archive` lists — 1,245 on November 22, 2026), one lean `article` entry each (its title, `a` its writers as the byline shows them — never an anonymous one — and their hometowns, its issue and magazine, its theme; no summary, no date, `lw`; a story the index already has from the magazines' stories, `db.articles`, keeps that entry), linking its page on the magazine's site; every event entry carries "event" / "evento", an upcoming one also "upcoming" / "próximos", and a multi-day one its first and last day in both languages ("march 19", "21 de marzo"); the weekly open meetings' sections carry `pr` (how the entries rank: 12.11); the shop's entries "shop store tienda", its subscription sections "subscribe" / "suscribirse" / "suscríbete". No meeting ID, code, passcode, meeting link (of any app) or dial-in line anywhere in it. About 1.20 MB in English and 1.29 MB in Spanish on November 22, 2026 (1,200,340 and 1,288,752 bytes, 3,121 entries; about 265 KB and 287 KB gzipped, as a browser downloads it); 4,000,000 B or more (`SEARCH_LIMIT`, `eleventy/seo-check.js`, since November 28, 2026; 1,600,000 before, 1,400,000 until the archive joined) is a `[search]` warning (7.4), from 3,200,000 B a heads-up that fails nothing | `search.js` on `/search/` (since November 2026 `kit.fetchJson`: a server that hasn't answered — the response's headers — within 20 s counts as failed, so the page shows its error and *Retry*; the download itself is never timed) |
| `/library-index.json` (+ `/es/`) | `library-index.11ty.js` | Every document of the Documents page (the name stayed in round 41): the official ones and the committee's files, with `pin` (a pinned flyer's place), `wd` (its web presentation), `pn` (panel), `ad` ("Added" date) and the top-level `panels`; `h` is the list's content version (since round 41b), `updated` its data's time | `library.js` on `/documents/` (the same 20 s limit on the answer, `kit.fetchJson`). Since round 41b the page says which list it was built with (`lib-config` `list`: `libIndexStamp`) and asks for it by its version (`?v=<h>`): an older one (an older worker's kept copy, the browser's HTTP cache) is asked for again instead of drawn, and only when the page's own cannot be had is another list of this kind drawn, with a line that says so (`library.older_list`) — a list without `h` (from before) never. After 6 s without an answer it looks in the caches itself (the right list may be on the device under another address; every second for 20 s, then every 5 s for 2 minutes), and it goes on looking for 2 minutes after it gave up: the good answer that came meanwhile is drawn with the visitor's filters, place and focus kept, never under a finger or a button held down (`lookOn`, `keepPlace`, `quiet`). Nothing is looked for in a hidden tab, and its time does not count |
| `/episodes-index.json`, `/videos-index.json` (+ `/es/`) | `media-index.11ty.js` | All episodes and videos (a video's `o`: its title as YouTube shows it, when the card shows our translation — what its **Share** sends; since round 41 its `y`: the year in the site's time zone, only where it is not the year its date starts with; since round 50 an episode's `o` too — the title its show published, where the row shows a translation, so Listen's search finds it — and the videos' file's `pa`: each playlist's title in the other language, so Watch's search finds "ASL" or "Mujeres" on either page). The videos' file holds every kind — the weekly open meetings' recordings and the podcast episodes that `/watch/` hides by default too | `media.js` ("Load more"; on Watch, any filter that is not the default) |
| `/read-archive.json` (+ `/es/`) | `read-archive.11ty.js` | Older magazine issues (an issue's `ls`: its name inside a sentence, for a story's **Share** line: "— La Viña, septiembre–octubre de 2026") | `read.js` ("Load older issues") |
| `/published/texas-archive.json` (+ `/es/`) | `published-archive-json.11ty.js` | The Texas writers archive's stories by writers from outside Area 65, in short keys (section 5.5) | `published-archive.js`, when a visitor chooses "All of Texas" or "Everyone" |
| `/orientation/presentations/<id>.json` | `presentations-json.11ty.js` | One web presentation each | The player on `/orientation/` |
| `/about/booth.json` | `booth-json.11ty.js` (from the `booth` global, section 8, and `eleventy/filters/booth.js`) | The booth display's show, one file for both languages: the CSV's rows, the Drive booth folder's files, the day's live items (events, daily quotes, videos, podcast, story themes, prices, Books of the Month, meetings, bulletin posts, and the day's share of the Photos page's pictures: every album but "To Organize" and the magazine covers, from Google, never saved for offline), the QR codes and the problems | The booth player on `/about/` (again every 30 minutes while it plays online) |
| `/about/booth/media/<file>` | none: `eleventy.config.js` copies `.cache/booth-media/files/` when the folder exists | The booth display's saved photos, videos and sound files (downloaded just before the build by `scripts/build/booth-media.mjs`; never in Git) | The booth player, and its offline copy |
| `/manifest.webmanifest` (+ `/es/`) | `manifest.11ty.js` | App name, icons, shortcuts | Phones, when the site is installed as an app |
| `/sw.js` | `sw.11ty.js` + `src/_includes/pwa/sw-core.js` | The service worker | Browsers (offline use) |
| `/build.json` | `build-info.11ty.js` | When this build ran, which code and data | The Morning check |

### 5.5 The Texas writers archive on `/published/` (`#archive`)

The second list of *Published writers*, "Texas writers through the years": every story by a Texas writer in the
magazines' online archives plus every captured Texas story. Where its data comes from (the archive files in
`content/archive/`, `build_data`): [Writers archive](writers-archive.md) and
[docs/DATA_SCHEMA.md](../docs/DATA_SCHEMA.md) → *writers_archive.json*. The page side, piece by piece:

| Piece | File | What to know |
|---|---|---|
| The data | `src/_data/db.js` | `"writers_archive"` in `FILES` → `db.writers_archive` (links cleaned like every file). `WRITERS_ARCHIVE=<file>` reads another file (the sample `tests/fixtures/writers_archive/site_sample.json`). No file → no section |
| The view model | `eleventy/filters/published.js` | `db \| pwArchive(lang)` → `{ total, area, since {gv, lv, all}, counts[scope][pub][decade], decades [{key, label, rows, n, all, over}], areaRows, restRows, json, version, mt, top [{label, n}], page, updated }`, built once per language and build. `version` = a fingerprint of the JSON (the first 10 hex digits of a sha1 of `json`): the page asks for `texas-archive.json?v=<version>`, a new address whenever the rows change (not `build.version`, which stays the same when only the stories change); `mt` = an Area 65 row has a machine translation (the note over the list then shows without JavaScript). Each row: `title` / `titleLang`, `origTitle` / `origLang` / `machine` (a translated title; `machine` = translated, and the item's `machine` list holds the page language), `by` (the byline's items) / `multi` / `county`, `issue` (read.js `issueName`: "October 1991", "July–August 2026"), `year`, `dec` ("1990" … or "undated"), `theme`, `brief` / `briefLang` / `briefMachine` (a machine-translated subtitle under a title without the `machine` mark: the subtitle carries it), `audio`, `exclusive`, `column`, `search`, `o` (its place in the whole list), `over` (past the first 40). Constants: `PW_ARC_PAGE` (40 rows before "Show more"), `ARC_TOP` (8 hometown chips), `ARC_URL` (only `https://www.aagrapevine.org/…` and `https://www.aalavina.org/…` links, `www.` optional), `ARC_JS_KEYS` (the strings the script gets). filters `pwArcStrings` and `pwNum` (1261 → "1,261") (the home page's line with the archive's numbers, `homeArchive`, went with its Published writers section in November 2026) |
| The words to search | `eleventy/filters/published.js` → `pwNorm`, `pwWords` | lower case, accents removed but ñ kept (since November 2026, the site search's rule: "año" finds "año" and "años", never "anónimo"), apostrophes dropped (`'`, `‘`, `’`, `ʼ`: "Beginner's" → "beginners"), initials kept together ("H. T. B." → "htb"). The `INITIALS` pattern takes the edge before the initials as a group, not a lookbehind (Safari before 16.4 has none). The same rule is in `norm()` of `published.js` and `published-archive.js` (`tests/test_published_scripts.py` checks that all three give the same words, also without lookbehind). A story's search words (`pwWords`: a card's or a row's `data-s`, each word once) hold a word with ñ under both spellings ("año ano": typed without the tilde, "ano" and "vina" still find "año" and "Viña") and initials both together and one by one ("M.B." → "mb m b"); a search keeps initials together only when every letter has its period, so "M.B.", "MB", "M.B" and "M B" all find the writer and "H.T.B." stays precise. Every search word must start a word of `data-s` ("dal" finds Dallas); in the archive a 4-digit search word must be a whole word ("1990" is not the decade "1990s": `arcMatches` in the view model, `match` in the script). A row's search words: the writers' names, places, cities, counties, both place labels, the title in every language, the theme, the year, the decade ("1990s"), the magazine — not the subtitle |
| The template | `src/pages/published.njk` | `A = db \| pwArchive(lang)`; the hero button `published.cta_archive` ("Texas writers since 1944") and, in the recent stories' empty state `#pw-empty`, the button `published.btn.archive` → `#archive`; the section `<section id="archive" … aria-labelledby="pw-arc-title">` after the results and before `#pw-how` (`ui.sectionHead`, icon `library-big`); inside `#pw-arc` (`data-scope` = the page's scope): the hometown chips (`data-arc-place`), the decade radios (macro `arcChip`, `name="pw-dec"`), the status line `#pw-arc-status` (`role="status"`), *Try again* (`data-arc-retry`), the "Texas only" note `#pw-arc-note`, a `<noscript>` note; under the panel the note `#pw-arc-mt` (`auto-note`, the languages icon and `read.mt_note_es` on the English page, `read.mt_note_en` on the Spanish one; `hidden` unless `A.mt`); the list `#pw-arc-list`: one `.pw-arc-dec` per decade with an `<h3>` and an `<ol class="pw-arc-rows card" role="list">` of rows (macro `arcRow`: `li.pw-arc-row` with `data-scope`, `data-pub`, `data-dec`, `data-y`, `data-o`, `data-s`, `data-mt` when the title or the subtitle is a machine translation, and `data-pw-over` past the first 40; a machine-translated title says so inside its link, sr-only " (Auto-translated)"; the original's line always starts with the sr-only "Original title:", after the languages icon when `machine`; a subtitle with `briefMachine` carries the icon and the sr-only "Auto-translated:" itself — no tooltips); the empty state `#pw-arc-empty` (the help line `data-arc-empty-text`, empty and hidden until the script fills it; the buttons `data-arc-clear`, `data-arc-alldec`, `data-arc-allpub` — "Show both magazines" —, `data-arc-texas`); "Show 40 more" / "Show all" `#pw-arc-more` (`data-arc-more="page"` / `"all"`, note `#pw-arc-shown`); the line `published.how.archive` under "How we find these writers" (`#pw-how`); at the end `<script type="application/json" id="pw-arc-config">` (lang, the JSON's address — `("/published/texas-archive.json" \| lurl(lang)) + "?v=" + A.version` —, the counts, the page size, the first years, the strings). The rows' icons come from the page's sprite (`CARD_ICONS`, with `headphones` and `mail`) |
| The script | `src/assets/js/published-archive.js` (in `pageScripts` after `published.js`) | It follows the page's filter card: `window.GVPW.state` and the `pw:state` event that `published.js` sends at the start and after every change (`{scope, days, pub, q}`); the filter card's Reset also sends `pw:reset` (the decade goes back to "All years"). It adds the decade to the address (`?dec=1990s` or `undated`, with `history.replaceState`, keeping the other keys and the `#hash`; `published.js` keeps `dec` too); after Back / Forward over the page's own `#links` (`popstate`) both scripts write their choices into the address again, since a change replaces the address and adds no history step. It fetches the rest of Texas once (`C.json`, which ends in `?v=<the file's fingerprint>`), when the scope becomes All of Texas or Everyone (`GV.url()`, 20-second time-out, "Loading…", an error with *Try again*; while it loads, with no search typed, the decade chips show the build's `counts`; after a failed download they count the rows on the page), builds those rows with `textContent` only and only magazine links (`buildRow`, `SAFE_URL`; `data-mt` for `m` or `rm`), slots them in by `o`, then filters (a 4-digit search word as a whole word), recounts the chips, writes the status line, shows the note `#pw-arc-mt` while a `data-mt` row is shown, shows the empty state — its help line by the cause: `archive.empty_text` after a search, else `archive.empty_filters` when a decade or a magazine is chosen; the ways out that apply, *Show both magazines* when one magazine is chosen — and pages by 40 (focus moves to the first new row). *Try again*, *Clear search* and the empty state's other buttons keep keyboard focus in the archive (on the decade chosen), never on `<body>` or up at the search box. A hometown chip fills the page's search box `#pw-q` and submits the form; scrolling respects reduced motion |
| The rest of Texas | `src/pages/published-archive-json.11ty.js` | `/published/texas-archive.json` and `/es/…`: `{v: 1, lang, count, items}`, one item per story outside Area 65 in short keys, listed at the top of the file: `o` place in the list, `u` link, `p` magazine, `t` title (`tl` its language), `g` / `gl` / `m` original title, its language, `t` is a machine translation, `b` byline items (`w` several writers), `c` county, `i` issue, `y` year, `d` decade, `h` theme (`hl`), `r` subtitle (`rl`; `rm` = a machine translation under a title without `m`), `a` audio, `x` online exclusive, `k` letter or short piece, `s` search words (normalized like the page's `data-s`: initials together and one by one). The page asks for it as `texas-archive.json?v=<pwArchive's version>`, so its rows always slot into a page built from the same stories. Text only, no HTML |
| The look | `src/assets/css/areas/published.css` | the `pw-arc-*` classes (`pw-arc-row`, `pw-arc-tile`, `pw-arc-link` — stretched over the whole row —, `pw-arc-by`, `pw-arc-meta`, `pw-arc-brief` — two lines —, `pw-arc-a65` …). Area 65 rows get a green edge and their "Area 65" badge only when other rows are listed with them (`#pw-arc[data-scope="texas"]` or `"all"`); `:root.js … [data-pw-over]` hides the rows past the first 40 from the first paint; printing hides the controls. `.pw-arc-panel` is a grid of one `minmax(0, 1fr)` column: a grid item is at least as wide as its content, so without it the hometown chips in one line would widen `/published/` on phones instead of scrolling inside the card. `.pw-arc-mt` is the note over the list; in forced colours (Windows High Contrast) the chosen chip gets a `Highlight` outline; `.pw-reset` (*Reset filters*, the archive's *Try again*) is 44px tall on phones and touch screens |
| The words | `src/_i18n/published.json` | `published.archive.*` (eyebrow, title, sub, places, decades, status lines with `.one` / `.other`, loading, load error, *Try again*, the no-JavaScript note, the empty state with its two help lines `empty_text` and `empty_filters`, "Show both magazines" `btn_all_pub`, "Audio version", "Letter or short piece"), `published.cta_archive`, `published.btn.archive`, `published.how.archive`; the note over the list `read.mt_note_en` / `read.mt_note_es` in `read.json`; the site search's archive keywords `search.kw.published_archive` in `library.json`; `community.status.src.writers_archive` (the `/status/` row, icon `library-big` in `srcIcons` of `status.njk`) |
| Offline | `src/pages/sw.11ty.js`, `src/_includes/pwa/sw-core.js` | `published/` is in `save`, and both `texas-archive.json` files are in `files`, so "Save key pages for offline" keeps the page and the whole archive (`saveFiles` puts the JSON where the network-first rule looks: the one copy, under the address without its `?v=`, which answers offline and after 6 seconds on a signal that hangs, whatever version the page asks for); the "Save key pages" text `pwa.offline.how2_t` names Published writers |
| Site search | `eleventy/filters/library.js` → `searchIndex` | the Published writers page's entry carries, as hidden words (`x`), each once and split the way MiniSearch splits them: the hometowns of the Texas writers of the recent stories and of the archive — only the towns geo knows (it found their counties): city, county and both labels, in geo's spelling ("Fort Worth", not a printed "Forth Worth") — and, with the archive, its keywords `search.kw.published_archive` ("archive decades" / "archivo décadas"). No names, initials or bylines as printed in that page's entry: "Bill W." or "Panel 31 delegate" would make the page a hit for everyday AA searches. Since round 37's fixes each story has a search entry of its own as well (`pwArchiveItems` → `searchIndex`'s "archive stories": its title, its writers as the byline shows them — never an anonymous one —, their hometowns, its issue, its theme; ranked ×0.7, `lw`, below the newer stories, as a magazine story's entry shows its byline), so "Back from the Darkness" or "Glimpses of Truth" finds that story first, opening it on the magazine's site; a story the Library already lists keeps the Library's entry (5.4) |

Tests: `tests/test_published_archive.py` (the rows and words, the JSON file, the offline lists, the site search's
words, a build of `/published/` and `/es/published/` from the sample, the script's own rules, the styles) and
`tests/test_published_scripts.py` (both page scripts run in a Node.js `vm` on a small stand-in for the page: the
search rules, the address and `#hash`, the rest of Texas and a failed download, focus, the empty state, the note over
the list) — run them with `python -m unittest tests.test_published_archive tests.test_published_scripts -v`.

---

## 6. The layout, partials and macros

### 6.1 The page frame: `src/_includes/layouts/base.njk`

Every page uses this layout. The page's front matter tells it what to do:

| Front matter key | Needed? | What it does | Example |
|---|---|---|---|
| `pagination: { data: languages, size: 1, alias: lang }` + `permalink` | Yes | Makes the English and the Spanish page | see section 4 |
| `layout: layouts/base.njk` | Yes | Uses this frame (the redirect stubs use `layout: false`) | |
| `pageKey` | Yes | Marks the current page in the header, the phone menu and the footer. Must equal the `page` of its menu entry in `src/_data/nav.js` (the breadcrumb search engines read takes the menu page above it from there, section 6.6). `home` changes the tab title and carries the search engines' verification metas when they are set (`config/site.yml` → `site.search_engines`); `404` has no canonical, no `hreflang`, no structured data, and its language switch goes to the other language's home page. | `pageKey: events` |
| `titleKey` (a string key) or `title` | Yes | The page's short name: the last step of its breadcrumb, the menus' word for most pages — and, in the browser tab and in search results, its name when it has none in full (the next row) | `titleKey: nav.status` → the tab "Update status · Grapevine / La Viña — NETA 65" |
| the name in full: the string `headtitle.<its titleKey>` in `src/_i18n/headtitle.json`, or `headTitle` (words) | Optional, since round 43 | The page's name in its tab title, in search results, on its share card (`og:title`, `twitter:title`: the name alone, without what follows the " · ") and as the structured data's page `name`: "Watch" alone says nothing in a list of results. The layout finds the string by itself (`headTitleOf` in `eleventy.config.js`); `tabTitle` puts " · Grapevine / La Viña — NETA 65" after it, and only " · NETA 65" after a name that says both magazines. 12 to 56 characters, no "·", each language its own (`tests/test_r43_seo.py` `HeadTitles`). A redirect stub takes its target's: `"nav.bulletin" \| headTitleOf(lang)`. The menu, the heading and the breadcrumb keep the short name | `"headtitle.nav.watch"` → "Watch AA Grapevine & La Viña videos · NETA 65", "Videos de La Viña y AA Grapevine · NETA 65"; a session's `headTitle`: "GVR / RLV 101: <session>"; an event with a long title: its month in short (6.6) |
| `titleTail` | Optional | Replaces what follows the " · " in the tab title (since October 2026), so a long page name still fits in a search result. Keep the " · ": the offline page's stand-in (`offline.njk`) keeps what follows it, and the list of saved pages (`pwa.js`) shows what comes before it | `orientation-lesson.njk`: "NETA 65"; an event's page: "AA events — NETA 65" |
| `descKey` or `description` | Recommended | The search-engine and share description — `description`, `og:description`, `twitter:description` and the structured data's page description (default: the string `site.description` in `src/_i18n/common.json`, not a setting in `config/site.yml`). Keep it between 70 and 160 characters in each language (160: what Google and Bing show whole), facts first, never promotional words: `tests/test_seo_descriptions.py` checks every `descKey` string (`{platform}` filled with "Zoom") | `descKey: committee.events.meta_desc` |
| `pageScripts: [...]` | Optional | Extra scripts, loaded after the shared ones and before Alpine | `pageScripts: ["/assets/js/committee.js"]` |
| `pageStyles: [...]` | Optional | Extra stylesheets after `main.css`: first the page's **area stylesheets** (section 10.4), then vendor ones. A page that uses an area's classes (`gvb-`, `gvp-`, `xp-`, `o101-`, `mp-`, `rp-`, `bgo-`) must list that area's stylesheet: `tests/test_page_weight.py` fails otherwise | `pageStyles: ["/assets/css/booth.css", "/assets/vendor/lite-yt-embed.css"]` (`about.njk`) |
| `bodyClass` | Optional | Classes on `<body>` (print layouts and page-wide styles) | `bodyClass: "cm-page-digest cm-print-light"` |
| `ogImage` | Optional | The page's own share picture (since October 2026): a site path starting with `/`, without the `/aagrapevine/` folder (for example `"/assets/img/og-default.png"`), or an absolute `https://` address, or `{ src, width, height, alt }`. Only PNG, JPEG, GIF or WebP (or Google's and YouTube's picture addresses) are used; anything else, or a path without its leading `/`, gives the committee's default card. The layout writes `og:image` (absolute), `og:image:type` when the address says it (a file name's PNG, JPEG, GIF, WebP; a Google picture asked for as a JPEG, "…=w1200-rj": an event's flyer), `og:image:width` / `height` when both are given, `og:image:alt`, and `twitter:image` / `twitter:image:alt` (on every page; without `ogImage` they show the default card, `image/png`, 1200 × 630). The same picture is the structured data's `primaryImageOfPage` | `monthly-month.njk` (the month's `share.png`, only in a build with `POSTER_SHARE=1`; its `?v=` reaches the structured data too); an event's own page (since round 35; every event's since round 37) gets its flyer, `{ src, alt: "Flyer: <title>" }`, from `committee.js` `eventPageMeta` — Google's picture of the Drive file, 1200 px wide, as a JPEG since round 43 (`eventSharePicture`: WhatsApp shows a picture only under 600 KB, and a PNG flyer was up to 1.4 MB; no `og:image:width` / `height`: the Drive listing gives no size without an API key, and a wrong one is worse than none) (without a flyer — or for an online meeting's, which prints how to join, since round 43 — the default card, `shareCard` in `eleventy.config.js`); a series' page its next date's flyer, by the same rule |
| `lcpImage` | Optional (since round 35) | The address of the page's largest picture on a phone when it is a **YouTube poster** that the browser would find late (lite-youtube draws it as an inline CSS background, so it is only looked for once `main.css` is in). `base.njk`'s first head script then asks for it early (`<link rel="preload" as="image">`, `fetchPriority = "high"`) — only while Data saver is off (under Data saver the poster is never loaded) and only for an `https://i.ytimg.com/…` address (anything else is ignored, so no other address or quote can reach the script). Set it through `eleventyComputed` when it comes from data: a `{% set %}` in the page never reaches the layout. Measured in round 35: about 0.5–0.7 s sooner on a phone (lab) | `listen.njk`: `site.listen.sidebar_short \| ytThumb` (the hero's Short); `watch.njk`: the featured (latest) video's `hqdefault` poster (`mediaFeaturedVideo`) |
| `calendarFeed` | Optional | A calendar file the page offers, named in `<link rel="alternate" type="text/calendar">` so calendar apps find it (since October 2026) | `calendarFeed: "/events.ics"` (`events.njk`) |
| `sitemap: false`, `eleventyExcludeFromCollections: true` | Optional | Leaves the page out of the sitemap and the page lists. A page built with the layout (its own canonical) that is not in the sitemap gives an `[seo]` build warning (section 7.4): list it, or make it a redirect | the 404 page, the redirect stubs |
| `noInstall: true` | Optional | Since round 43: the "Install this site as an app" notice never shows on this page, and it is no page view for it (`data-no-install` on `<html>`, read by `pwa.js`; until then a robots `noindex` said it — no page of the site is `noindex` any more, and the `[seo]` check says so) | `status.njk`, `404.njk` |
| `ldTrail` | Optional | Since round 43: the steps between Home and the page for the structured data's breadcrumb, `[{ key or label, href }]`, Home first (unset: the menu's) — the list the visible breadcrumb shows | `event-share-leaf.njk`, `event-share-series.njk` |
| `ldEvent` | Optional | Since round 43: the page is about the Event in its body (`mainEntity` → `<page>#event`) | `event-share-leaf.njk` (a leaf), `event-share-cancelled.njk` |
| `ldType` | Optional | The page's kind in the structured data (section 6.6): `AboutPage`, `CollectionPage` (or one of its kinds, since round 43: `ImageGallery` on `/photos/`, `VideoGallery` on `/watch/`) or `SearchResultsPage`; `WebPage` when unset. An `AboutPage` names the committee as its main subject | `about.njk` (`AboutPage`), `events.njk` and the other list pages (`CollectionPage`), `search.njk` (`SearchResultsPage`) |
| `ldFaq: { prefix, count }` | Optional | A `FAQPage` in the structured data from the i18n strings `<prefix><n>_q` / `<prefix><n>_a`, n = 1 … count. Only on a page that SHOWS that list of questions and answers, in both languages | `contribute.njk`: `{ prefix: "read.contrib.faq", count: 6 }` |
| `eleventyComputed: { lang, title, description }` | For pages made per item | Title and description per lesson or month | `orientation-lesson.njk`, `monthly-month.njk` |

> **Note:** the comment at the top of `base.njk` also lists `noHero`. Nothing uses it: every page
> starts with the shared hero (`ui.pageHero`).

What the layout writes, in order: a small script that applies the visitor's reading settings before
the page appears; the tab title, description, canonical address and the `hreflang` links to the
other language; the robots meta (`max-image-preview:large, max-snippet:-1, max-video-preview:-1`), and on the home page the
optional Bing / Yandex verification metas; the RSS link; the OpenSearch link (`<link rel="search">`, the page
language's `/opensearch.xml`); the manifest of the page language; theme colours, app and share
(Open Graph: `og:image:type` too; `twitter:title` / `twitter:description` — `partials/share-tags.njk`, shared with the
redirect stubs since round 43) tags, the icons (since round 37 the six
links of `partials/icon-links.njk`, the grape icon; the stand-alone pages — the redirect stubs, `meeting.njk`,
`monthly-past.njk` — have the same ones, through `partials/redirect-head.njk`); the theme script (saved
choice `gvlv-theme`, else light — never the phone's own light/dark setting) and `window.SITE = { lang, base, tz }`; the
stylesheet with `?v=<build.version>`, then the `pageStyles`, and last in the `<head>` (since round 35; before, it came
after the footer) the site-wide structured data (one schema.org graph — section 6.6; not on the 404 page). Then the body: the page's icon sprite (added after
`<body>` by the build, section 6.5), a "Skip to content" link, the header, the language banner, `<main id="main">`
with the page, the footer, and the scripts (`central-time.js`, `app.js`, `hero-vine.js` where the page has a hero,
`install-core.js`, `pwa.js`, the `pageScripts`, and Alpine last).

### 6.2 The menus are data: `src/_data/nav.js`

The header menu, the phone menu, the footer and the site search are all built from one list. Each
entry has:

| Field | Meaning | Example |
|---|---|---|
| `key` | The page's name: a string key in `src/_i18n/common.json` (its breadcrumb, its site-search entry, and the menus' label unless `menuKey` says otherwise) | `"nav.events"` → Events / Eventos |
| `menuKey` | Optional: the menus' words when the page's own name is committee shorthand (header dropdown, phone menu, footer) | `"nav.gvr_menu"` → Group reps (GVR/RLV) / Representantes de grupo (RLV/GVR) |
| `url` | The English address; templates add `/es` with `lurl` | `"/events/"` |
| `icon` | A Lucide icon name, or one of our own in `src/_includes/icons/` | `"calendar-days"` |
| `page` | Must equal the page's `pageKey` (for the "you are here" mark) | `"events"` |
| `descKey` | One line under the label in a dropdown; also the page's description in the site search | `"nav.events_desc"` → "Workshops, booths, assemblies & calendar" |
| `group` | Footer entries only: `hub` (the Stay updated page: the first link of the "Stay updated" column), `stay` (that column's other links) or `site` (the bottom bar) | `"stay"` |
| `children` | A dropdown | "Get involved", "Committee" |

Where each list shows:

| List in `nav.js` | Header (from 1280 px) | Phone menu | Footer |
|---|---|---|---|
| `primary`, no `children`: What's new, Meetings, Read, Listen, Watch, Shop | Top links | Top links | "Explore" column |
| `primary` → "Get involved" (`nav.get_involved`): Share your story, Group reps (GVR/RLV) — the GVR / RLV corner —, New rep orientation — GVR / RLV 101 —, Monthly toolkit, Monthly digest, Published writers | Dropdown | A folded group | Its own column |
| `primary` → "Committee" (`nav.committee`): Events, Documents (round 41: the Library and the Portfolio in one), Photos, Bulletin, Games (round 40), Tracker | Dropdown | A folded group | Its own column |
| `footer`, `group: "hub"`: Stay updated | | "More" (a folded group) | "Stay updated", first: "All the ways to stay updated" — then (since round 51) the two groups to join, which are not in `nav.js`: `footer.njk` reads `config/site.yml` `links.google_group` and `links.lv_whatsapp` |
| `footer`, `group: "stay"`: Instagram, QR Post | | "More" | "Stay updated" (after aagrapevine.org / aalavina.org, before the RSS and calendar feeds) |
| `footer`, `group: "site"`: About us, Accessibility, Saved pages & app, Search, Update status | | "More" (Search has its own button) | Bottom bar (About us is a button under the footer's blurb) |

Since November 2026 (a UX review) the phone menu is short: Home and the top links, then the three groups folded
(`<details>`: they open without JavaScript too; the group that holds the current page starts open). Meetings is a top
link (it is still the first tab of the committee pages' pill bar), and from 1280 px the header's eight entries (nine until the Library joined Committee › Documents, round 41) keep
8 px each side (12 px from 1536 px) so they stay on one line.

> **Note:** a dropdown child **must** have a `descKey`. The dropdown prints `c.descKey | t(L)`; without
> one, the GitHub build stops with `Missing i18n key: undefined`.

> **Note:** entries without a `descKey` (most top links and all footer entries) take their site-search
> description from a key `search.page_desc.<page>` (most are in `src/_i18n/library.json`). `/instagram/`
> has none today, so its search result shows no description line.

Some lists are **not** built from `nav.js` and must be kept in step by hand:

| List | Where | When to update it |
|---|---|---|
| The committee pill bar under the hero of Meetings, Events, Documents, Photos, Bulletin, Games (since round 40: the hub `/games/`) and Tracker, in the menu's order — and, since round 43, of every game's own page with a second row, the games (`gamesNav`: *All games* and `games.shown`, names `games.list.<key>.name` or the game's `tab` words) | the `pages` array of `committeeTabs` beside the shortcode `committeeNav` in `eleventy/filters/committee.js` (search for `addShortcode("committeeNav"`), labels `committee.subnav.<key>`; a game's tab comes from `src/_data/games.js`. Its look: `.cm-subnav*` in `areas/committee.css`, which `main.css` imports, so every page has it (since round 39 the page you are on keeps a frame and an underline in Windows High Contrast, and on paper the whole bar, `.cm-subnav-bar`, is left out); its script is `app.js`'s, on every page (since round 40: the Games hub loads no `committee.js`): the current tab brought to the bar's middle at load and the fades on the side with more tabs (`centerSubnavs`, `subnavEdges`: each row of a game's page by itself; since round 43 a fade is at most a tenth of the row, and never wider than what it hides), and a tab reached with Tab brought to the middle too (only with the keyboard: a tap or a click leaves the bar where it is, so the tap reaches the tab) | You add or rename a Committee page |
| The 404 page's popular pages | the list `popular` at the top of `src/pages/404.njk` | You want a page suggested there |
| The home page's start buttons and "More on this site" | the lists `choices` and `moreLinks` in `src/pages/index.njk` | You want another way in from Home |
| App shortcuts (long-press on the app icon) | `shortcuts:` in `src/pages/manifest.11ty.js` | Rarely |
| Pages that must be in the sitemap | `REQUIRED` in `src/pages/sitemap.11ty.js` | Rarely |
| "Save key pages for offline" | `save` in `src/pages/sw.11ty.js` | recipe [12.8](#128-save-a-page-for-offline-use-or-add-an-app-shortcut) |

### 6.3 Partials on every page

| File | What it is | Notes |
|---|---|---|
| `partials/header.njk` | Logo, desktop menu (from 1280 px), search icon, the ES/EN pill, the "Aa" button, the light/dark button (from 640 px), the Menu button and the phone drawer | "Grapevine / La Viña" next to the logo is written right here. The language pill links to `page.url \| altLangUrl(L)`; `app.js` keeps the `#anchor` and `?query` when you switch. The phone drawer is a modal dialog (the header's Alpine component in `app.js`): since round 35 it locks the page behind it (no scroll, `inert`) one frame after it opens (`requestAnimationFrame` → `setTimeout 0`), so the tap itself only draws the drawer; a close before then cancels the lock, and closing unlocks at once, before focus goes back to Menu. Measured at 390 px with 4× CPU: the tap went from 224–344 ms to 48–80 ms on the home page. The two hidden words after the "Aa" button's name, "(your settings are on)" / "(reading aloud)", wait in `data-gv-say` (6.6) |
| `partials/footer.njk` | The about blurb (About us, neta65.org, e-mail), "Explore", one column per dropdown, "Stay updated" (the Stay updated page, since round 51 the two groups to join — the committee's e-mail group and La Viña's WhatsApp group, `links.google_group` / `lv_whatsapp`, La Viña's first on `/es/`, each left out while its setting is empty —, the official sites, Instagram, QR Post, RSS, calendar feed), the bottom bar ("Last updated", ©, the disclaimer and the copyright / permission notice: the publishers' credits for their text and graphics, `footer.reprints`, then what that permission does not mean, `footer.reprints_note` — the notice is all that prints of the footer, and since round 39 the page's last section ends 1rem above it on paper, not the 4rem of white a band keeps on the screen; the RSS feeds' `<copyright>` and the printed `/digest/` use the same words) | The e-mail and neta65.org come from `site.contact_email` and `site.area_website` in `config/site.yml`; the texts from `footer.*` keys in `src/_i18n/common.json`. Since round 37 the about column's picture is the grape app icon, no longer the NETA 65 logo: the logo is the header's wordmark only (commit 9fcabaa can be reverted on its own); since round 50 from `favicon-96.png` (44 px; 9.6 KB instead of the 23 KB `app-icon-192.png` — the favicons' drawing of the cluster, a little simpler: no stem; to go back to the app icon's drawing, put `app-icon-192.png` (192 × 192) back in `footer.njk`). Since round 50 the footer starts with a plain "Back to top" link (`footer.back_to_top`, to `#main`), and its links stay 44px tall on any touch screen (compact only with a mouse, from 640px). |
| `partials/icon-links.njk` (since round 37) | The grape icon's links in every `<head>`: `/favicon.ico` (16, 32 and 48 px), `/favicon.svg`, `favicon-48.png`, `favicon-96.png`, `app-icon-192.png`, and the apple-touch icon | Included by `base.njk` and by the stand-alone pages (the six `*-redirect.njk`, `meeting.njk`, `monthly-past.njk`). No `?v=` (Google wants a favicon at a stable address). Tested by `tests/test_r37_icons.py` |
| `partials/comfort-panel.njk` | The "Aa" panel: text size, spacing, contrast, motion, read aloud (with its reading speed and Previous / Next paragraph, since October 2026), video captions (since October 2026), data saver, install / save pages; the small read-aloud bar at the bottom of the screen | Saved in the visitor's browser only (`gvlv-prefs`; since October 2026 also `rate`: `slower` / `normal` / `faster`, 0.8 / 1 / 1.2 × the voice's speed, and `captions`: `off` / `on`, default off). Logic in `app.js`, look in `areas/access.css`. |
| `partials/lang-banner.njk` | "¿Prefieres español?" / "Prefer English?" | Shown after about a second, only when the browser's first language is the other one; a dismissal is remembered (`gv-lang-banner`), and so is a language switch — but not one the story recorder's leave question stopped ("Cancel": the click's `defaultPrevented`). Left alone, it steps aside after showing on 3 pages (the count is `gv-lang-banner-n`), because the install notice waits while it is up. Look in `areas/community.css`. |

### 6.4 The building blocks: `src/_includes/macros/ui.njk`

Import it at the top of a page with `{% import "macros/ui.njk" as ui with context %}`. The long
comment at the top of `ui.njk` is the full manual, with rules and examples. The macros:

| Macro | What it makes | Example |
|---|---|---|
| `pageHero(lang, title, subtitle, icon, eyebrow, opts)` | The grapevine hero every page starts with (same height everywhere; its picture: 12.9). Rules: eyebrow a short label, title at most 2 lines on a phone, subtitle at most 110 characters in English and 135 in Spanish (from 1024 px a title longer than about 46rem would run onto the grapes: give that page a `--vine` of its own, 12.9), one `btn-light` button and at most 2 `btn-on-dark`. | `{{ ui.pageHero(lang, "nav.events" \| t(lang), "committee.events.hero_sub" \| t(lang), "calendar-days", "committee.events.eyebrow" \| t(lang)) }}` |
| `heroAside`, `heroAsideStat`, `heroAsideLinks`, `heroAsideLink`, `heroAsideMedia`, `heroAsideVideo` | One small card on the right of the hero (from 1024 px), else the first card under it or hidden (`opts.side: "below"` / `"hide"`) | Worked example: `src/pages/status.njk` |
| `heroStats(stats)` | Up to 4 small numbers in the hero (hidden below 768 px) | `{{ ui.heroStats([{ value: 56, label: "stories" }]) }}` |
| `sectionHead(title, subtitle, href, linkLabel, icon, opts)` | Every section's heading: eyebrow, h2, one-line intro, a "see all" button. Always pass `lang` in `opts`. | see recipe 12.4 |
| `pageNav(items, lang, opts)` | "On this page" chips for long pages | `{{ ui.pageNav([{ href: "#botm", label: "Book of the Month" }], lang) }}` |
| `freshness(date, lang, opts)` | "Updated 2 hours ago" (at most once per page) | `{{ ui.freshness(site.built, lang) }}` |
| `when(w)` | Attributes for something that appears or disappears at a set moment | used for price changes |
| `nextSteps(items, lang)` | Up to 4 closing link cards | |
| `memberHelp(lang, summary, opts)` | A closed "For committee members" how-to box | `{% call ui.memberHelp(lang, "How to add documents") %}…{% endcall %}` |
| `pageEmpty(icon, title, text, opts)` | A page-level "nothing here yet" card. `opts.later: true` (since round 35) for a card a script shows later: its title and text wait in `data-gv-say` (6.6) and `GV.expire` writes them in as it shows the card (`/bulletin/`) | |
| `emptyState(icon, title, text, ctaHref, ctaLabel)` | A small "no results" box inside a list | |
| `autoNote`, `tentativeBadge`, `langPill` | The "Auto-translated" note, "Details to be confirmed", the original-language pill (`itemCard`, the old generic content card, was removed in October 2026: nothing used it) | |
| `newcomerCard(L, opts)` (since October 2026) | The *New to AA?* / *¿Eres nuevo en AA?* card: aa.org's three links (`links: aa_find`, `aa_is_aa_for_you`, `aa_meeting_guide`, their `_es` twins through `langLink`), the AA offices in our Area (filter `ncOffices`, `eleventy/filters/newcomer.js`) and the Area's site; `opts`: `id`, `level`, `note`, `compact` (aa.org's links and one link to the full card instead of the offices), `class`. `L` is the card's language (the 404 page shows both). Its words are `newcomer.*` in `common.json`, written by hand; no phone numbers. Home's way to it: the *I'm new to AA* button (since November 2026) | `{{ ui.newcomerCard(lang, { id: "new-to-aa", note: "newcomer.meetings_note" \| t(lang) }) }}` (Meetings) |

> **Rule (checked by `tests/test_hero_aside.py`):** a page that puts a card on the hero's right must
> use `{% call(slot) ui.pageHero(…, { side: "below" }) %}` and test `slot == "side"`. A page without
> that card can use a plain `{% call ui.pageHero(…) %}`.

Other macro files:

| File | Macros | Used by |
|---|---|---|
| `macros/media.njk` | `shareBlock(…)`: the closing "Tell your group" block | Listen, Watch, Instagram |
| `macros/events.njk` (since round 35) | `kindBadge(ev, kind)`: an event's kind in words and its colour's icon ("Area event", "La Viña calendar" …; `eventTone`). Import it **with context** — `{% import "macros/events.njk" as evm with context %}`, then `evm.kindBadge(…)` — because it reads the page's `lang`. (The "Add to calendar" menu, `calMenu`, stays in `events.njk`: a test counts its note there; the event page has its own copy of the markup) | Events, the event pages |
| `macros/event-page.njk` (since round 37) | The blocks of every event's own page and series' page (since round 54: `crumbs`, `lede`, `facts` — Details, with how to join —, `banners`, `minis` — the small cards of *More events* and *Similar events* —, `useful` — the rows of *Useful links*, drawn by `usefulRows`: five rows and the rest folded under "More resources (N)" when there are more than six —, `flyerBig` (the flyer of an event still to come, large) and `flyerSmall` (once it is over: a small tile with "View flyer"), `flyerShare` (the Share button of a page that has no "About" card), `flyerTiles`, `chips` — a series' date among its neighbours —, `issue` — a magazine's tile), called by `partials/event-page.njk` with the model of `eleventy/event-page-model.js` (keys plus values: the macros translate them) | `event-share-leaf.njk`, `event-share-series.njk`; `event-share-cancelled.njk` uses its pieces |
| `macros/monthly.njk` | `head`, `story`, `issue`, `botm`, `dates`, `weekly`, `foot`, `calendar`, `deco`, `poster`: the 1080 × 1350 monthly poster | Monthly toolkit, month pages |
| `macros/poster-art.njk` (since round 62) | `headArt(design)`, `footArt(design)`: each month's scene in the poster's masthead (and the hub's miniature) and along its foot, in plain SVG shapes. The rules that keep the poster, its print and its PNG working are at the top of the file: `aria-hidden`, no ids, no gradients, nothing behind the month's name; the short movement is in `areas/monthly.css` ("Movement") | `macros/monthly.njk` |
| `macros/orientation.njk` | `live(kind, lang, variant)` (a live example from the site's data), `linkList(lesson, lang)` | GVR / RLV 101 |
| `macros/presentations.njk` | `player(lang)`: the presentation player | GVR / RLV 101 |
| `macros/question.njk` (since October 2026) | `daily(lang, opts)`: the booth's question of the day, "Did you know?" (the next 7 days' questions, filter `boothDaily`; the script is `dailyQuestion` in `read.js`; [Booth display](booth.md)) | About us, GVR / RLV corner |
| `macros/ctm.njk` (since October 2026) | Carry the Message · Lleva el Mensaje, for anyone who wants to help financially: `links(lang, opts)` — both programs' buttons (`links: carry_the_message` and `lleva_el_mensaje`, read straight from the settings, never one by language; the page language's first; the other-language one with `lang`, `hreflang` and a small "In English" / "En español" tag; CSS `.ctm-*` in `areas/shop.css`); `card(lang, opts)` — the card around them (`opts`: `id`, `level`, `class`, `both` — the words in the other language too, under a line: the 404 page, which GitHub Pages shows for Spanish addresses too): "Want to help financially?", a gift is a purchase, not a donation, and cash handed to us at our table buys Carry the Message gift subscriptions. Words: `ctm.*` in `common.json` | Shop (`#carry`, `links`), About us and the 404 page (`card`) |
| `macros/connect.njk` (since round 51) | Ways to stay connected that more than one page shows: `readAloud(lang, opts)` — the note on "Grapevine Read Aloud", the committee volunteers' extension for Chrome that reads aagrapevine.org's stories aloud (`links: gv_read_aloud`; nothing while it is empty): its icon, words, small print and one button to its Chrome Web Store page (a new tab; on `/es/` the name is marked `lang="en"`). `opts.tag` its title's element (`"p"`, the default; `"h2"` with `opts.hid`, the id its section is labelled by; `"h3"`), `opts.class` the box's spacing. Import it **with context** (it reads `site`): `{% import "macros/connect.njk" as connect with context %}`. Words: `connect.*` in `src/_i18n/connect.json` | Read (under *Many stories are for subscribers*), Listen (`#read-aloud`), Accessibility (`#audio`) |
| `macros/booth.njk` | `section(lang)`: the `#booth` section (preview card, quick controls, Start / Settings / Preview here, status chips, "How to use it at a booth"); `player(lang)`: the booth player's dialog shell, its icons and `#gvb-config`. Import it under another name than `booth` (`boothUi` in `about.njk`): `booth` is the global data | About us |

### 6.5 Shortcodes

| Shortcode | Output | Defined in |
|---|---|---|
| `{% icon "name", "classes", "label" %}` | A small SVG that points at the page's icon sprite (since October 2026): `<svg class="icon …" aria-hidden="true" focusable="false" viewBox=… fill=… stroke=…><use href="#i-NAME"/></svg>`. The `iconSprite` transform then puts **one** hidden `<svg data-icon-sprite>` right after `<body>`, holding a `<symbol id="i-NAME">` for exactly the icons that page uses (also those inside templates, inline JSON and escaped attributes). Our own SVG in `src/_includes/icons/` wins over the Lucide icon of the same name. Without a label it is hidden from screen readers; a label is escaped and makes it `role="img"` with that `aria-label`. A name must be lower-case letters, digits and dashes; an unknown or unsafe one prints nothing and logs `[icon] missing icon: name`. The ids `i-…` are reserved for the sprite | `eleventy.config.js` → `eleventy/icons.js` (`iconSvg`, `iconSprite`) |
| `{% committeeNav lang, "events", db %}` | The committee pill bar: Meetings · Events · Documents · Photos · Bulletin · Games · Tracker (Games since round 40, Documents — the Portfolio's tab before — since round 41; no counts since November 2026; the `db` argument is not read, and each language's bar for each tab is made once per build). On a phone `app.js` brings the current tab to the middle of the bar (`committee.js` did until round 40) | `eleventy/filters/committee.js` |
| `{% gamesNav lang, "word-search", games.shown %}` | The two rows of tabs of a game's own page (since round 43), in one frame: the committee's, with Games marked as the section (`aria-current="true"`), and the games' — *All games*, then every game the hub shows, the page's own with `aria-current="page"`. Right after the hero of every `games-<slug>.njk` | `eleventy/filters/committee.js` |
| `{% cmSubscribe lang, site %}` | The calendar subscription card (Google, Apple, Outlook); `{% cmSubscribe lang, site, "deadlines" %}` (since October 2026) the same card for the story deadlines calendar, `/deadlines.ics`, on `/contribute/#deadlines-calendar` | `committee.js` |
| `{% cmPreviewDialog lang %}` | The flyer / document preview window | `committee.js` |
| `{% cmDrivePath … %}`, `{% cmDriveChecked lang, di %}` | The "Drive › Panel folder › flyers" picture and the "last checked" line in the member how-tos (marked `data-lastmod="skip"`: a new day is not new content, section 6.6) | `committee.js` |
| `{% mediaSprite %}`, `{% micon … %}`, `{% readSprite %}`, `{% ricon … %}` | Icon sprites of the media and Read pages | `media.js`, `read.js` |

Example: `{% icon "calendar-days", "size-4" %}` prints `<svg class="icon size-4" aria-hidden="true" focusable="false" …><use href="#i-calendar-days"/></svg>`
(recipe [12.10](#1210-add-an-icon)). Icon markup copied **out** of the page (into a downloaded picture or another
document) needs its drawings put back inline first: `inlineIcons()` in `monthly.js` does that for the poster's
download and share. Copies inside the same page (Alpine templates, the booth's and the presentations' icon
templates) work as they are.

### 6.6 What search engines read

Since October 2026; since round 35 (November 2026) also with AI tools in mind — most AI crawlers and fetchers
(GPTBot, ClaudeBot, PerplexityBot, ChatGPT-User …) read a page's HTML as it comes, without running a script or
applying any CSS. The build writes all of it; README → "Search engines" explains it for the committee and holds
the owner's once-only steps (Google Search Console, Bing Webmaster Tools, the root robots.txt, the AI-training
choice).

| What | Where | What to know |
|---|---|---|
| The head tags | `base.njk` (section 6.1) | Title, description, canonical, `hreflang`, the robots meta `max-image-preview:large, max-snippet:-1, max-video-preview:-1` (indexing is the default: no "index, follow"), Open Graph and X tags (`og:image:type`, `twitter:title`, `twitter:description`), the OpenSearch link; on the home page the Bing / Yandex verification metas while `config/site.yml` → `site.search_engines.bing_verification` / `yandex_verification` are filled in. No page has robots `noindex` (since round 43); the 404 page has no canonical, no `hreflang` and no structured data, its `og:url` is the home page. The home page's title is `site.home_title_tail` (`src/_i18n/common.json`; since round 35 "Grapevine / La Viña — AA committee, Northeast Texas Area 65": it says AA and where, because Grapevine is also a city here and "La Viña" means "the vineyard"); its description `home.meta_desc`, About's `read.about.meta_desc` and `footer.about` say "of Alcoholics Anonymous" too. Every event's own page (below) has the whole head; a redirect stub has the Open Graph and X tags of its target (`partials/redirect-head.njk`, 5.3) |
| The site-wide structured data | `base.njk`, at the end of the `<head>` (since round 35; until then at the end of `<body>`, after the footer) | ONE schema.org `@graph` on every page (never on the 404 page; the redirect stubs have no layout). At the end of the `<head>` it starts about 6 KB into every page (between 6,099 and 6,678 bytes on the 102 sitemap pages of November 19, 2026): Googlebot reads only the first 2 MB of a page, and at the end of `<body>` it had come at byte 1.5 M on `/photos/`, which grows with every cover album. Everything it needs is page data or set above it in `base.njk`, nothing from the page's content. `Organization` `<site>/#committee`, the same on every page and in both languages (`site.committee` as its name, `alternateName` `[committee_es, "<site.title> — NETA 65"]` since round 35, the 512 px app icon as logo, the footer's English words `footer.about`, `contact_email`, `sameAs` = `[site.committee_page, site.links.google_group]` (each only while it is set; the e-mail group since round 51 — the committee's own; never the magazines' accounts nor La Viña's WhatsApp group), `parentOrganization` = the Area: `site.area`, "NETA 65", `area_website`); `WebSite` `<site>/#website` (since round 35 `name` = `site.title + " — NETA 65"` — "Grapevine / La Viña — NETA 65", the English home page's `og:site_name` and the app's name: Google reads the WebSite's name first for the site name it shows —, `alternateName` `[site.committee, "GV/LV 65"]`, publisher → the committee; no `SearchAction`); `WebPage` `<page>#webpage` of the page's `ldType`, with its title, description, language and share picture (`primaryImageOfPage`); a `BreadcrumbList` (not on the home page: Home → the `nav.js` menu page above it when that is another page — a session → GVR / RLV 101, a month → Monthly toolkit — → the page, in the page language; since round 43 an event's page gives its own steps, `ldTrail`: Home → Events → [its series →] the event, as its visible breadcrumb); a `FAQPage` with `ldFaq` (`/contribute/`). No dates (the sitemap carries each page's own date, `eleventy/lastmod.js`, and the pages show the build's time), no people's names. The tests find the graph by its `#website` node |
| The events | `partials/event-page.njk` → filter `cmEventPageLd` (`eventLd` and `eventPlace` in `eleventy/filters/committee.js`); `events.njk` → filter `evListLd` (`eventListLd` in `eleventy/filters/event-links.js`) | The FIRST `<script type="application/ld+json">` in the `<body>` of an event's own page (the site-wide graph comes before it, in the `<head>`; the tests read the first block in `<body>`), at the start of the page's content, before the hero. `/events/` has an `ItemList` there since round 43: the address and name of every event's and series' page, soonest first — until then every event's Event ("The event experience on Google only supports pages that focus on a single event"). An Event only for an event still to come **held at a place** with a real street address (`heldAt`): not one online only, not a place "to be announced", not an outside calendar's online event (`extra.scope: "online"`), not one whose place has no street, or no city, state or ZIP code (a venue's name or a city alone — Google wants "the venue's detailed street address" — or "Sala virtual" beside an online link); since round 43 each date of a monthly series on its own page. Each: `location` = a `Place` with a `PostalAddress` read from `location` ("Venue, street, city, TX ZIP" gives every part; `extra.city` / `extra.state` come first; a text that cannot be split is the `streetAddress` only when it starts with a house number — a venue's name alone is the `Place`'s `name`, never its street; `addressCountry` "US", left out when the data names another country); `startDate` / `endDate` (since round 35) = the Central wall time with that day's offset, "2027-01-17T13:00:00-06:00" (-05:00 in daylight time; `localIso`, right on the nights the clocks change — before, the UTC time, whose date is the next day's for an evening event), an all-day event its days ("2027-03-19"); `ev.startIso` (UTC) stays for the calendar files and the pages' scripts; `url` = the event's own page (`eventPagePath`; its card only for an anchor unfit for an address), `@id` = that address and `#event`, `mainEntityOfPage` the page's own node (since round 43); `eventAttendanceMode` Offline, or Mixed for a hybrid event (never a `VirtualLocation`); `organizer`, in this order: La Viña / AA Grapevine for `host: lv` / `gv`; none for an event from the magazines' calendars; since round 35 the committee or group a `content/events` file names (`organizer:` / `organizer_url:` → `extra.organizer` / `extra.organizer_url`, read for category `manual` only — the calendars' scraped `extra.organizer` may name a person and is never used; the URL re-checked as https); the Area (`site.area` / `area_es`, `area_website`) for the Area's own events (`eventTone` "assembly": an assembly, an ACM, its town hall, its GSR/DCM orientations); else the committee by the `#committee` @id with the same English name as the site-wide node; `description` = the summary as one plain line of at most 300 characters, without its sentences that say how to join online (a meeting ID or meeting code, a passcode or password, a `zoom.us` or `meet.google.com` link, "ID de reunión", "código de la reunión", "código de acceso", "contraseña": the page shows them to people, but a copy made for machines only helps those who look for meetings to disrupt) (none for the magazines' calendars); `image` = the flyer (`eventSharePicture`, also the event pages' share picture), else the committee's card (`?v=3`) **only** for the committee's own events (an event with an `organizer:` is not); `isAccessibleForFree` only for the committee's own; `inLanguage` "es" only for an event held in Spanish; `sameAs` = the event's own page on another site (never a Drive flyer, a site's home page or our own, nor — since round 37's fixes — a meeting room: a `url:` that is a Zoom, Meet, Teams … join link, `platformOf`, is no page about the event, so it is never `sameAs` or the page's "Official page", and the event stays a leaf: `ownPageOf`). Its `description` leaves out every sentence on how to join (`plainLine`: since round 37's fixes also any meeting app's link — `JOIN_HOSTS`, from `PLATFORM_HOSTS` plus gotomeet.me and meet.jit.si — and a dial-in line: "dial", "join by phone", "unirse por teléfono", "marque …", Zoom's one-tap numbers); so do every page's meta, `og:` and `twitter:` descriptions, `/llms.txt` and the RSS feeds. Never `offers`, `performer` or a person. Since round 37 `eventStatus` is "EventCancelled" for a cancelled event (on its notice only: it is on no list), "EventScheduled" otherwise; who organizes it and whether it is held in Spanish come from `eventOrganizer` and `heldInSpanish` (the same rules, shared with the event pages). On the page itself every card's title links to the event's own page (since round 37: `evHref`, `eleventy/filters/event-links.js` — a series' date → its series' page, the committee meeting → `/meetings/#committee-meeting`) |
| An event's own page (since round 35; every event's since round 37) | `event-share-leaf.njk` → filter `cmEventPageLd` (`eventLd` with `opt.url` = the page itself); the plan `eleventy/event-pages.js` (5.4) | Only a **leaf** (still to come, at a real street address in both languages: `eventLeaf` — since round 43 a series' date, an event with a page elsewhere and one from the magazines' calendars too) carries ONE top-level `Event` with its `@context` (`eventLd`) as the first block in `<body>`, before the hero; a cancelled event's notice its Event with "EventCancelled" and no `image` (when it was to be held at a place). The other pages (an event that is not a leaf, one that is over, a series' page) carry none: Google wants Event markup only on a page about one event at a place. The site-wide graph in the `<head>` adds its `WebPage` (its `mainEntity` the Event) and the breadcrumb Home → Events → [its series →] "<title>, <day>"; a page also shows that breadcrumb (`<nav aria-label="Breadcrumb">`) and has those words as its h1 (round 43). Every page has the whole head; its `<title>` names its day, so two events of one name never share a title (the plan adds " — <city>" or " — <time>" when they would); since round 37's fixes the year only once (`eventDay` leaves it out when the title has it: "Winter ACM 2027, February 21") and a shorter tail (`eventsTitleTail`: since round 43 "AA events — NETA 65", "AA events" when the title names NETA 65 or is over 60 characters, "Events" for "AA events" when the title itself says A.A. — the same for a series' page and a cancelled notice); since round 43 the tab, the share card and a search result have a title over 60 characters with its month in short ("La Viña Writing Workshop (in Spanish) — Fort Worth, Dec 12, 2026": `headTitle`, `tabName` — the h1 and the breadcrumb keep the whole word); its description ≤ 160 characters (a series' page's names its next date: `seriesNextText`, `evkind.series_next`). For people and AI answers each page starts with one plain sentence (the lede: what, when, where — the platform's name only —, held in Spanish when the data says so, who organizes it) and a *Quick facts* `<dl>`, both in the HTML (no script needed); the flyer viewer is under `data-nosnippet`; never a join link, meeting ID or code in a head or a block of structured data. Every page is in the sitemap since round 43 (5.4). Why: Google's Event rules — "Each event MUST have a unique URL (a leaf page) and markup on that URL", "The event experience on Google only supports pages that focus on a single event", "Virtual experiences that have no real-world component aren't supported" (its page of 2026-09-08) |
| The sitemap and its dates | `sitemap.11ty.js`; `eleventy/lastmod.js` (`eleventy.after`, Website update only: `LASTMOD=1`) | Every page meant to be found (`sitemap: false` pages left out), `hreflang` pairs, `<priority>`; no `<changefreq>`. `<lastmod>` = when the page's content last changed: each page's fingerprint is compared with the `lastmod.json` of the last publish (`LASTMOD_STORE`: Website update keeps it in GitHub's Actions cache, since GitHub Pages' cache can serve an old live copy — or a 404 — for a while after a deploy; the live `/lastmod.json` only when the cache has none) (same → its old date; changed or new → the build's time; none published yet → every page this once; one that cannot be read → no page gets a date and no new store is written, so the next run compares with the last good one). Any failure leaves the sitemap without dates this once and publishes the last publish's `lastmod.json` again unchanged — never a build warning, never a failed build. The file's format: [docs/DATA_SCHEMA.md](../docs/DATA_SCHEMA.md#lastmodjson--the-sitemaps-dates-a-site-output-not-a-data-file) |
| The `[seo]` check | `eleventy/seo-check.js` (`eleventy.after`) | Build warnings (section 7.4) when the sitemap and the pages disagree; since round 35 also the size guards — a sitemap page over 1.8 MB of HTML (`PAGE_LIMIT`, 1,887,437 bytes, UTF-8 as sent, before compression) or whose structured data ends past 1.5 MB (`LD_LIMIT`, 1,572,864 bytes: where its last `<script type="application/ld+json">` ends — the head's graph or a page's own block in its `<body>`): Googlebot reads only the first 2 MB of a page and ignores the rest (Google Search Central, March 2026), so the check speaks well before anything is lost (on November 19, 2026 the largest pages were `/es/photos/` 1,522,036 bytes, `/photos/` 1,507,782, `/es/events/` 1,231,312 and `/events/` 1,207,078; `/photos/` grows with every cover album, `/events/` with every event) — and `config/site.yml` `search_engines.ai_training` neither `"allow"` nor `"disallow"` (`aiTrainingProblem`, once per build). Not in `ONLY=` builds, `npm start` rebuilds or the tests' toJSON builds |
| IndexNow | `indexnow-key.11ty.js` (`/<key>.txt`), `.github/workflows/update.yml` | After each publish, the pages whose fingerprint changed (also new ones and ones that left the sitemap; every page on the first run; none after a `/lastmod.json` that could not be read) go to `https://api.indexnow.org/indexnow` for Bing, Yandex and the other IndexNow engines (not Google), at most 2,000 a publish (the request reaches the publish job in an environment variable, which Linux caps at 128 KB). Key: `config/site.yml` → `site.search_engines.indexnow_key` |
| robots.txt | `src/robots.njk`; `docs/user-site/` | Crawlers read only the root of an address. With the custom domain (grapevine.neta65.org, now live) `src/robots.njk` IS that root file. As a project site (`/aagrapevine/robots.txt`) it is never read, and the file that counts is `https://neta65.github.io/robots.txt`, from the NETA65/neta65.github.io repository (master copy `docs/user-site/robots.txt`), checked every Sunday by the Weekly link check (`scripts/ops/root_robots.py`; skipped with the custom domain). Since round 35 the one choice in `src/robots.njk` is `config/site.yml` `search_engines.ai_training` (5.4; README → "Search engines", step D): `"disallow"` adds a `Disallow: /` group per AI-training token, and since named groups replace `*` only for those names, the search crawlers and the AI search ones (Googlebot, Bingbot, OAI-SearchBot, ChatGPT-User, Claude-SearchBot, Claude-User, PerplexityBot, Applebot, DuckAssistBot …) stay allowed either way — `tests/test_seo_robots.py` checks both settings with Python's own robots.txt reader. The optional block at the end of `docs/user-site/robots.txt` reaches only the sites under neta65.github.io, never this one |
| `/llms.txt`, `/es/llms.txt` (since round 35) | `src/pages/llms-txt.11ty.js` (5.4) | Made from `collections.all`: a page built in both languages is one item there (its English page), so the template maps its `pagination.hrefs` and translates its `descKey` for each language; only pages that are built. The meetings: the committee meeting and our own enabled, online `recurring_events:`, read with `monthlyRule` and written with `committee.js` `recurrenceText` plus the platform's name from the link's host — never the link. Its few words of its own are the `WORDS` map at the top. Since round 37 its `## Upcoming events` part comes from the event pages' plan (`eventPagePlan`: the series' pages — since round 38b after the committee meeting's dates page, `committeeDatesPage` —, then the one-off events to come — short on purpose: never a series' date or an event from the magazines' calendars, though their pages are in the sitemap since round 43 —; at most 20 lines, never past 24 KB (14 KB before round 50); each its page's own title and description — since round 50 uncut (`fullText`) —, a series' with its next date). Since round 50 the weekly open meetings come after the monthly ones (`weeklyOpenAll`, the `WORDS.weekly` line first). The description is already without a sentence on how to join (`plainLine`: since round 37's fixes any meeting app's link and a dial-in line too), and each line is checked once more against its event's own ID, code and link (`withoutJoinValues`). Not named `sitemap…` (an `ONLY=sitemap` test build picks files by the start of their names) |
| Words the page keeps hidden until they are true (since round 35) | `src/assets/js/app.js` `GV.say`; `data-gv-say` in the templates | A crawler that runs no script reads a hidden element's words as the page's text: "Happening now" a month before the meeting, "Nothing on the bulletin right now" next to two posts. **Rule for new code:** a state statement inside a `hidden` or `x-cloak` element is not written as text. Leave the element empty with `data-gv-say="<words>"`; a plain script calls `GV.say(el)` just before it shows `el` (it writes `el`'s words and those of the `[data-gv-say]` inside it, but skips a part that stays hidden); an Alpine part writes them with `x-text="<condition> ? $el.dataset.gvSay : ''"`. A `data-gv-say` element holds its words only — no icon, no link: they would be replaced. Words that are already true when the site is built are written as text with `{% if %}` as before (the bulletin's empty card with no posts at all, "First meeting" on its first date). `ui.pageEmpty` takes `opts.later` (6.4). Used on Home (the four "Happening now" pills, "First meeting", the quote's Today / Yesterday, the player's Now playing / Played / Continue listening, Published writers' two notes), `/meetings/` (Starting soon, Live now, First / Next meeting, Meets today, "No meetings match these filters"), `/bulletin/`, `/published/` (both empty boxes) and the header ((your settings are on) / (reading aloud)). `/events/`' live labels ("Live now", "First meeting:" / "Next meeting:") keep their words in `data-label` the same way (`x-text="$el.dataset.label"`). **Not done yet:** every `/meetings/` date row still prints its hidden "Next" badge (`cm-next-badge`, 11 times; only the `.is-next` row's shows): the fix needs both `committee.js` (call `GV.say` on the row that becomes next) and `meetings.njk` (`data-gv-say` on every badge, its text on the first row only). Tests: `tests/test_r35_raw.py`, `tests/browser/test_r35_raw.py` |
| Join values search engines never quote (since round 35) | `data-nosnippet` on `<span>`s; filter `cmNoSnippet` (`noSnippetJoin` in `committee.js`) | The values people need to join an online meeting stay on the page, but each one is inside `<span data-nosnippet>`, so Google (results, AI Overviews, AI Mode) and Bing (Copilot) never quote them: on `/meetings/` the Zoom ID and passcode, the committee's Meet code and the Grapevine Meeting's code; on `/share/` the posters' codes and passcodes; on `/events/` and an event's own page the card's meeting-ID / Meet-code value — on the event's own page also the Details' Join link and, since round 54, the passcode of its file's `passcode:` line (`macros/event-page.njk` `facts`: printed there and nowhere else on the site) — and, inside descriptions (`md \| cmNoSnippet \| safe`; a plain summary `excerpt \| escape \| cmNoSnippet \| safe`), a meeting ID after its words, a Meet code (`xxx-xxxx-xxx` in lowercase, a word of its own, a few words after "Meet", "code" or "código" — never a phrase such as "two-week-old"), a passcode after its word (one with a digit, or after a `:` / `#` — "The password is required" holds none) and a written `zoom.us` / `meet.google.com` address — since round 37's fixes any meeting app's (`JOIN_HOSTS`: Teams, Webex, GoToMeeting, Jitsi …) — (the span closes before an entity of the escaped text, `&quot;` / `&#39;`); a value's words may sit in an inline tag just before it (`**Meeting code:** abc-defg-hij`); on `/accessibility/` the phone-in meeting ID and passcode, on `/offline/` the ID in its call line. Only on spans that hold the value — never on a card, a `<dd>` or an `<li>` (Google honours it on span / div / section; Bing says nosnippet may limit how a page is cited). GPTBot, ClaudeBot and PerplexityBot ignore the mark; those values are never in the structured data or `/llms.txt` anyway. An event's **title** never holds one at all (since round 43: `tidyBrackets` → `withoutJoinInTitle` in `committee.js`, the reminders' own rule, `central-time.js` `alarmText`): not in its `<title>`, h1, share card, search entry, notice, list or feed, nor in the address made from it (`scripts/sync/build_data.py` `readable_slug`); a title that was nothing else reads "Online on Zoom". A place that only says how to join is no place there either (`placeWords`). Tests: `tests/test_r35_raw.py`, `tests/test_r35_ev_weight.py`, `tests/test_r43_seo.py` (`TitlesWithoutJoin`), `tests/test_r54_passcode.py` (the passcode line) |
| `/events/`' calendar links for readers without a browser (since round 35) | `committee.js` `calendarLinks(ev, { brief: true })` → `ev.gcalBrief` / `ev.outlookBrief` (set in `shapeEvent` beside `ev.gcal` / `ev.outlook`); `events.njk` `calMenu`; `src/assets/js/committee.js` `fillMenu` | Each card's (and the two pinned cards') Google / Outlook links are written into the page **brief**: the same link without its description (title, times, place, zone; Outlook its all-day flag). As a menu opens (the capture `toggle` handler, before the panel is placed), `fillMenu` writes the full links from the card's `data-cm-ics` (`CM.calLinks` gives exactly the build's `ev.gcal` / `ev.outlook`, a test checks every event) and the reminder note's words, kept once on the agenda `<section>` (`data-cm-note-timed` / `data-cm-note-day`; each card's `<p class="cm-menu-note" data-cm-note="timed\|day">` is empty). Without JavaScript the brief links still add the event. Why: an AI fetch tool read `/events/` only to its 100,000th character, and most of what it read was calendar-link addresses. On November 19, 2026 text plus link addresses in `<main>` went from 291,568 / 319,788 characters (English / Spanish) to 144,604 / 154,947, and the HTML from 1,352,139 / 1,394,152 bytes to 1,207,078 / 1,231,312. `tests/test_r35_ev_weight.py` keeps it under 170,000 in each language (`Budget`, on the day's events: since round 37 in `scripts/ops/gate_tests.py` `DATA_TESTS`, so it turns the Code check red but never stops a publish — one more monthly series dated through `events_until` adds about 27,000 characters; `ThePage` tests the cards' own weight on events of its own). The weekly open meetings' "every week" Google link (`cmWeeklyCal`, shared with `/meetings/`) keeps its description; an event's own page keeps the full links (one card) |
| Smaller fixes for what AI tools and image searches read (since round 35) | `index.njk`, `photos.njk` + `eleventy/filters/photo-alt.js` | Home's "Read more" / "Leer más" links end in a visually hidden `<span class="sr-only">: <post title></span>`, so their text names the post. `/photos/`' alt text and the photo link's "Open photo: …" come from the filter `photoAlts(items, album, lang)` (each photo's `photoAlt(title, album, lang)`; when several photos of one album have the same words, each gets its place among them, "Panel 75 Displays (12 of 66)" / "(12 de 66)", `committee.photos.alt_nth`, so no two links of an album share a name): a title that is a file name (`YYYY-MM` or `YYYY-MM-DD`, then dash-separated words, no spaces: "1951-10-Gv-Report-00") becomes "Grapevine" (a `Gv` word), "La Viña" (an `Lv` word) or else the album's title, plus month and year in the page language — "Grapevine, October 1951" / "Grapevine, octubre de 1951"; never another word of the file name (it could be a person's name), never the day; any other title stays as typed. The visible caption and the slideshow title still show the Drive file name: renaming the file on Drive fixes all of them. Since round 43 a flyer's tile (`ui.flyerThumb`) says "Flyer: <the event>" (the link's own name stays its `aria-label`) and a picture of `/instagram/` whose post it is and its day ("A post from @alcoholicsanonymous_gv, December 1, 2026" — never the caption, which is printed under it), so its link is no longer one of 256 called "View on Instagram". A picture beside its own title (a book or another product of `/shop/`, a video of `/watch/` and the committee's own, a story of `/published/`, a document, a thing of `/whats-new/`, a flyer or an issue on an event's page, a past issue's cover on `/read/`, the covers and stories of `/digest/`, a show of `/listen/`, the pictures of the hero's right-hand card — `ui.heroAsideMedia` —, the albums' and the Book of the Month's little covers) has that title as its alt — a book "Cover of …" (`shop.cover_alt`) — and `aria-hidden="true"` (or is in an element that has it): image searches read its words, a screen reader hears the title once (Data saver's text for hidden pictures leaves them out too: `pwa.js` `markFrames`). Give such a picture an `onerror` that removes it, hides it or empties its alt (`this.alt=''`): one that does not load would show its title a second time. Empty alts are for decoration only: the footer's logo, an app icon, a blurred backdrop, an avatar beside its name, a show's picture repeated on each of its episodes. Never `loading="eager"` for a picture of the page's content: Data saver hides pictures, and a browser fetches a hidden one unless it is lazy (`areas/pwa.css`) — for a poster worth asking for early there is `lcpImage` (6.1) |

**The sitemap's dates follow what a page SAYS, so mark a text that changes by itself.** A page's fingerprint is its
`<title>`, its meta description and what its `<main>` says: its text, the addresses it links to or shows (`href`,
`src`, `poster`), the words of its pictures and labels (`alt`, `title`, `aria-label`), its dates (`datetime`) and
the data of its scripts. Tags, classes, styles, ids, `data-*` attributes, icons (`<svg>`) and comments do not count
(restyling a shared macro dates no page), nor the code fingerprint `?v=<10 hex>` (a YouTube `?v=<id>` does count).
The head, the header, the footer and the site-wide structured data are outside `<main>`. A text inside `<main>`
that changes **by itself with the day** — a countdown ("due in 18 days", "Last day!"), "today", "N days ago", a
build time — would date the page again on every build and teach search engines to distrust the dates. Mark it:

- `data-lastmod="skip"` on an element leaves out the element and everything in it (a void element: its tag);
- `data-lastmod="skip:a,b"` keeps the element but leaves out its attributes `a` and `b` and, on a `<script>` that
  holds JSON, its top-level members `a` and `b`.

Marked today: `ui.freshness` ("Updated …"), `cmDriveChecked` ("We checked the committee's Google Drive on …"), the
digest's "Prepared on …", `/published/`'s `#pw-config` (`skip:today`), the Book-of-the-Month countdown on `/shop/`
and the home page (`data-shop-days`), `/shop/`'s "Prices … as of <day>" note (the day the stores were read moves
with every content sync even when no price changed; the prices in the cards still count), `/contribute/`'s
deadline countdowns (`data-days-label`, `data-days-num`, `data-days-unit`); since October 2026 also the story
recorder's `#rec-config` (`skip:diag`: the code version in it changes with every deploy; the topics carry no day
count), `/monthly/`'s `#rp-area` (`skip:today,min,max`: the Area report's dates move with the clock), the question
of the day's card on About and `/gvr/` (`macros/question.njk`, `skip`: its questions move with the clock) and the
"Prices as of …" lines (`shop.cost_asof`) of `/shop/`'s *What it would cost* card and of its printed sheet
(`skip`); since round 35 the Bingo page's sample card date (`games-bingo.njk`, `<p class="bgo-sub" data-lastmod="skip">`:
before, `/games/bingo/` and `/es/games/bingo/` got a new `<lastmod>` and an IndexNow ping every day); since round 37 the
event pages' blocks that change with OTHER events and with the months — since round 54 *More events* (the next
event of its kind first), a workshop's *Similar events*, the month's magazines and a series' date's chips (a series'
page's own list of dates and its flyer are its content and count) — and a cancelled notice's *Coming up instead*. **Not marked
yet:** What's New's "new this week" count in its hero (`whats-new.njk`, `cmWnCountRecent(7)`), which moves as items
age out of the seven days, so `/whats-new/` and `/es/whats-new/` get a new date on most days. Website update's
*Check the build* warns ("N of T pages changed although the code did not", T = the sitemap's pages) when more
than 30 pages got a new date on a run whose code did not change — usually a new unmarked text.

---

## 7. `eleventy.config.js` and the filters

### 7.1 A tour of `eleventy.config.js`

Line numbers change, so search for the words in the middle column.

| Part | Search for | What it does |
|---|---|---|
| Markdown for committee text | `markdownIt({ html: false, linkify: true, breaks: true })` | The `md` filter. HTML in a post is shown as text (a `<script>` can never run). A single line break becomes a line break. Tables get a sideways-scrolling box, pictures load lazily, links to site pages get `/es` on Spanish pages (`md.renderer.rules.link_open`). Since round 47 its `paper: { site, page }` option (the bulletin's posts) gives each link whose words are not its address `data-paper="<the address, short>"` (`paperUrl`), printed after the words on paper only — in square brackets for a link inside parentheses (`data-paper-in`). |
| Time zone | `export const TZ = setZone(siteTimezone());` | Every date on the site is in `site.timezone` of `config/site.yml` (America/Chicago; a name that is not a time zone, or no settings file, keeps that). Since October 2026 the zone math is one shared module, `eleventy/central-time.js` (`zoneInstant`, `ruleDate`, `overnight`, `timeRange` …): the build, `src/_data/meeting.js`, the area filters (`import { TZ }`) and the browser's copy all use it. `timeRange` (behind `committee.js` `clockRange`, the cards' time lines and the browser's `GVTime.timeRange`) says the zone once only when both ends have the same one ("7:00 – 8:00 PM CDT"; on the night the clocks change "1:00 AM CST – 3:00 AM CDT", also on one day); an end on the next day up to 12 hours later (`OVERNIGHT_MAX_HOURS`) is a night ("8:00 PM – 1:00 AM CDT"), and a longer one names the day and date at both ends ("Fri, Oct 16, 7:00 PM – Sat, Oct 17, 12:00 PM CDT"), unless the caller passes its own `day`. |
| Strings | `function loadI18n()`, `export function translateKey` | Merges every `src/_i18n/*.json` (alphabetical order) into one table. `{name}` placeholders. A missing key: the raw key, or a build error with `I18N_STRICT`. A missing language falls back to English. The `tGroup` filter (since round 34) hands a script a whole group of strings: `{{ "bingo.card." \| tGroup("es") }}` → `{ title: …, free: … }` (the prefix taken off) — the bingo page's card words in both languages and its builder's words. |
| Synced text in the page language | `export function pickLang` | The `tx` filter: `item.i18n[field][lang]`, then `item[field + "_" + lang]`, then the translation into the item's own language, then the item's own words (`item.extra[field]`, else `item[field]`), and English only last (since October 2026; before, English came before the item's own words). |
| Dates | `function toDate`, `function fmtDate` | The `fmtDate` styles (table in 7.2). `toDate` reads a bare `YYYY-MM-DD` at noon UTC so it never moves a day; `"2026-10"` and `"2026"` mean the 1st of that month / January 1 (they used to print as the month before); a date and time without a zone (`"2026-10-21T19:00"`) is read as Central time, whatever zone the computer that builds is in. |
| Spanish times | `export function esMeridiem` | "7:00 p.m." → "7:00 p. m." (twin in `app.js`: `GV.esMeridiem`) |
| Safe links | `export function safeUrl` | The `extUrl` filter; `src/_data/db.js` runs it on every link in the data. Keeps `http://…` and `https://…`, `mailto:`, `tel:`, `#…`, `/path`; repairs `www.x.org`, `zoom.us/j/1` and `//host/x` to `https://…`; anything else becomes `""` and the page hides the link. In `db.js` a repair that only added the scheme is a plain `[links] note: …` log line; a value that had to be hidden, an item left out, or a repair that changed more is a `[links]` **build warning** (7.4). |
| Our own links in a language, absolute links | `export function langPath`, `export function siteUrl`, `export function langLink` | The `lurl`, `siteUrl` and `langLink` filters (7.2, 9). `langPath` (`lurl`) gives a **file** (anything with an extension, or under `/assets/`) the `/es` prefix only when the build writes that file for Spanish (it learns the written addresses from Eleventy's `eleventy.contentMap` event): `/es/feed.xml`, `/es/events.ics`, the Spanish manifest and JSON indexes yes; a document or picture never. It and `siteUrl` leave `http(s):`, `mailto:`, `tel:`, `webcal:`, `//host` and `#…` alone; any other `scheme:` text stays an address on the site, so a stray `javascript:` never becomes a live link. `langLink` picks a `links:` entry's Spanish twin (`LINK_TWINS`) |
| Share pictures | `export function shareImage` | The `shareImage` filter behind `ogImage` (6.1): `{ url, width, height, alt, type }` — `type` (`image/png` …, for `og:image:type`) from the file name or a Google picture's "-rj" (a JPEG), else `""` |
| Meeting rules | `export function hhmm`, `export function monthlyRule` | Read `meeting:` and `recurring_events:` of `config/site.yml` exactly like the Python sync ("7:00 PM", "7pm", "19h00", "sábado", "2nd", "último"…). |
| Path prefix | `const pathPrefix = process.env.PATH_PREFIX \|\| "/";` and `addPlugin(EleventyHtmlBasePlugin)` | Section 9 |
| Fast builds | `if (process.env.ONLY)` | The `ONLY` switch (section 3) |
| Safety | `setNunjucksEnvironmentOptions` | `autoescape: true` must stay on: titles come from outside sources. |
| Live reload | `addWatchTarget` | `npm start` also rebuilds when `src/_i18n/`, `data/site/`, `config/`, `content/booth/` or `content/bingo/` change. |
| Copied files | `/* ---------- passthrough ---------- */` | `src/assets/img`, `src/assets/js`, `src/assets/cache`, the site-root icons (since round 37, copied from `src/assets/img/`: `/favicon.ico`, `/favicon.svg`, `/apple-touch-icon.png` and `/apple-touch-icon-precomposed.png`, two copies of `apple-touch-icon-180.png`; `src/favicon.ico` no longer exists — an `--incremental` preview refreshes only `/assets/img/`, so run a whole build after drawing new icons), `.nojekyll`; bulletin attachments (`content/bulletin/*.jpg`, `.png`, `.pdf`… in any letter case) to `/bulletin/files/`; the booth display's saved media (`.cache/booth-media/files` → `/about/booth/media/`, only when that folder exists); vendor libraries and fonts from `node_modules`. CSS is **not** copied: Tailwind writes it. The copied scripts are then minified in the output folder (the JS row). |
| Filters | `/* ---------- i18n filters ---------- */`, `/* ---------- dates ---------- */`, `/* ---------- collections helpers ---------- */`, `/* ---------- text ---------- */` | The shared filters (7.2) |
| Icons | `addShortcode("icon"`, `addTransform("iconSprite"` | 6.5 |
| Search engines | `/* ---------- search engines: the [seo] check and the sitemap's dates ---------- */` | Two `eleventy.after` listeners, registered before the build warnings are summed up: `seoCheck` (`eleventy/seo-check.js`, the `[seo]` warnings, 7.4) and `updateLastmod` (`eleventy/lastmod.js`, the sitemap's dates, Website update only) — section 6.6 |
| CSS | `/* ---------- Tailwind CSS (compiled after each build) ---------- */` | After every build, **every `.css` file at the top of `src/assets/css/`** becomes `/assets/css/<same name>` (minified), one Tailwind process each, side by side: `main.css` and the seven area stylesheets (10.4). The log prints one line with their sizes, for example `[css] booth.css 50 KB · expenses.css 45 KB · main.css 362 KB · …`; a failure prints `[css] <file>:` with Tailwind's words and stops the build. A build that writes no files (the tests' `toJSON()`) skips this step. |
| JS | `/* ---------- JavaScript minified (after each build) ---------- */`, `minifyScripts`, `JS_MINIFY` | Since November 2026 the **built** scripts are minified with esbuild (a devDependency, exact version), in place in the output folder: every `/assets/js/*.js` and the two vendor files that come unminified (`minisearch.js`, `lite-yt-embed.js`) — about 1.9 MB → 0.9 MB, gzipped 580 → 300 KB. `src/assets/js/` stays as written (comments and all): read and edit it there, never in `_site`. Target `es2017` with `??`, `?.`, `catch {` and `\|\|=` / `&&=` / `??=` turned off, so minifying never writes syntax old Safari (booth tablets, the recorder's older phones) cannot read; each file stays a plain script (its top-level names and every property name kept). Before minifying, `VENDOR_PATCHES` rewrites vendor code an older browser cannot even read: minisearch's tokenizer, a Unicode property pattern written out (`/[\n\r\p{Z}\p{P}]+/u` — Chrome before 64 and Firefox before 78 rejected the whole file and the search never started), becomes the same pattern built at run time, with the plainer stand-in `search.js` uses where the browser can't; a minisearch update without that pattern stops the build, naming the file (update `VENDOR_PATCHES`). The site's own scripts write such patterns the same way (`new RegExp(…)` inside `try`, never a `/\p{…}/u` literal), and use no `Element.replaceChildren` (Chrome before 86). The log prints one line, for example `[js] 29 scripts minified: 1937 KB → 870 KB`; a file esbuild cannot read stops the build; `/sw.js` is not touched; a build that writes no files skips it. `tests/test_page_weight.py` and `tests/test_r33_minify.py` check the result. |
| Area filters | `/* ---------- area-specific filters (auto-loaded) ---------- */` | Loads every `.js` file in `eleventy/filters/` by itself (alphabetical). A new file there needs no other change. |
| Folders | `dir: { input: "src"` | Input `src`, includes `src/_includes`, data `src/_data`, output `_site`. |

### 7.2 The filters you will use most

Every result below was produced by the repo's own code.

| You write | You get |
|---|---|
| `"nav.events" \| t("es")` | `Eventos` |
| `"committee.events.online_on" \| t("es", { platform: "Zoom" })` | `En línea por Zoom` |
| `"nav.does_not_exist" \| t("es")` | `nav.does_not_exist` on your computer; on GitHub the build stops with `Missing i18n key: nav.does_not_exist` |
| `item \| tx("title", lang)` | The item's title in the page language (its Spanish translation on `/es/`) |
| `site \| pick("es", "committee")` | `Comité de Grapevine y La Viña de NETA 65` (from `committee_es` in `config/site.yml`) |
| `"/events/" \| lurl("es")` | `/es/events/` (and `"/events/" \| lurl("en")` → `/events/`); `"/bulletin/files/flyer.pdf" \| lurl("es")` → `/bulletin/files/flyer.pdf` (a file the build writes once); `"/feed.xml" \| lurl("es")` → `/es/feed.xml` (written for Spanish too) |
| `site.links \| langLink("carry_the_message", "es")` | `https://www.aalavina.org/lleva-el-mensaje` (its Spanish twin; on English pages the link itself) |
| `page.url \| altLangUrl("en")` on `/events/` | `/es/events/` (on `/es/events/` with `"es"` → `/events/`) |
| `"/es/documents/" \| siteUrl(site)` | `https://grapevine.neta65.org/es/documents/` |
| `"2026-10-21" \| fmtDate("en", "long")` | `Wednesday, October 21, 2026` (Spanish: `Miércoles, 21 de octubre de 2026`) |
| `"2026-10-21" \| fmtDate("en", "short")` | `Oct 21, 2026` (Spanish: `21 oct 2026`) |
| `"2026-10-21" \| fmtDate("es", "month")` | `octubre de 2026` |
| `"2026-10-22T00:00:00Z" \| fmtDate("en", "time")` | `7:00 PM CDT` (Spanish: `7:00 p. m. CDT`) |
| `"2026-10" \| fmtDate("es", "month")` | `octubre de 2026` (before October 2026 it printed September) |
| Other `fmtDate` styles | `medium`, `monthShort`, `day`, `weekday`, `datetime`, `iso`, `ymd`, `relative` |
| `"zoom.us/j/123" \| extUrl` | `https://zoom.us/j/123` (`"www.district5.org"` → `https://www.district5.org`) |
| `"javascript:alert(1)" \| extUrl`, `"flyer.pdf" \| extUrl` | `""`: the template hides the link |
| `text \| md({ h: 3, lang: lang })` | Committee Markdown as HTML; its `#` headings start at h3. `"<script>…"` comes out as plain text. |
| `md("# Why it matters\n# Parking", { h: 3, ids: "ann-x" })` | `<h3 id="ann-x--why-it-matters">` and `<h3 id="ann-x--parking">` (`mdToc` with the same options gives the list for "In this post") |
| `"https://www.aagrapevine.org/2gifts?utm_source=x" \| paperUrl(site)` (round 47) | `aagrapevine.org/2gifts` — an address as a reader types it from paper: no `https://` or `www.`, no tracking, a Drive file without `/view`; `"/es/shop/" \| paperUrl(site)` → `grapevine.neta65.org/es/shop/`; `mailto:` → the e-mail address |
| `"Grapevine and La Viña prices change on January 1, 2027." \| excerpt(40)` | `Grapevine and La Viña prices change on…` (cut at a whole word; the default is 160 characters) |
| `"https://www.neta65.org/x/" \| hostname` | `neta65.org` |
| `1536000 \| fileSize` / `3725 \| duration` | `1.5 MB` / `1:02:05` |
| List helpers | `where`, `whereNot` (dotted keys like `"extra.past"`), `limit`, `offset`, `groupBy`, `pluck`, `uniq`, `keys`, `length`. (`whereIncludes`, `countBy`, `sortByDate`, `upcoming`, `past`, `withinDays` and `isRecent` were removed in October 2026: no page used them. Dates and "upcoming" are each area's own filter's work.) |

### 7.3 The area filter files: `eleventy/filters/*.js`

Each file serves one area of the site and is loaded by itself. Each exports
`export default function (eleventyConfig, helpers)`; the helpers are `translateKey`, `pickLang`,
`fmtDate`, `toDate`, `esMeridiem`, `langLink` and `langPath` from `eleventy.config.js`. A filter that needs the
site's zone imports `TZ` from `eleventy.config.js` (and the zone math from `eleventy/central-time.js`: a date from the data
through its `toDate(v, TZ)`, an instant's day through `ymdOf(ms, TZ)` — never a reader of its own).

| File | Pages it serves | Main filters and functions |
|---|---|---|
| `access.js` | `/accessibility/` | `axPhone`, `axAudioTypes`, `axAslPlaylist` |
| `bingo-sample.js` | `/games/bingo/` (the no-JavaScript sample card), `/gvr/#bingo` (its small card) | `bingoSample` (`bingoCore()`: `src/assets/js/bingo-core.js` run once at build, the same draw the browser's builder makes) |
| `bingo.js` | `/games/bingo/`, `/gvr/` (the bingo cards' squares) | no filter of its own: `loadBingo` (used by `src/_data/bingo.js`), `checkBingoCsv` (the CSV's rules — `tests/test_bingo_csv.py` is their Python twin), `bingoInfo` and `fillItems` (the meetings, the e-mail and the site's address the cards print, from `config/site.yml` and `data/site/weekly_open.json`), `logBingoProblems` (the log's `[bingo]` lines) |
| `booth.js` | `/about/booth.json` (the booth display's show) | `boothJson`; `loadBooth` (used by `src/_data/booth.js`), `checkCsv` (the CSV's rules — `tests/test_booth_csv.py` is their Python twin), `driveItems`, `liveItems` (since November 2026 with `liveGallery`: the Photos page's pictures, `config/site.yml` → `booth:` → `photos:`), `boothShow`, `refusedIn` (the words the booth never shows); since October 2026 also `/about/` and `/gvr/`: `boothDaily` (`dailyQuestions`: the question of the day, the next 7 days in the page's language, without the rows that are the booth's alone — `boothOnly`, `BOOTH_VOICE`, the CSV's `web` column; `csvSources`: the `source_url`s it may link, AA's own sites only) |
| `committee.js` | `/meetings/`, `/events/`, `/documents/` (the hero's "Flyers to share", `isDocItem`), `/photos/`, `/bulletin/`, `/events.ics`, the event pages, parts of home, monthly, report | `cmEvents` (functions `normalizeEvents` + `shapeEvent`: one event card), `cmCollapseRecurring`, `cmEventEnds` (`upcomingEventEnds`: the `/search/` tile's Events count — the committee sub-nav has no counts since November 2026), `cmAnnouncements` (`announcementList`), `cmDocTabs`, `cmAlbums`, `cmCovers` (`coverShelf`: `/photos/`' magazine covers), `cmCalWeeks` (`calendarWeeks`: `/events/`' *Next 5 weeks* calendar), `cmDriveInfo` (`driveInfo`), `cmWorkshops`, `buildIcs`, `eventLd` + `eventPlace` (the Events' structured data, 6.6); `eventSharePicture` (an event's flyer picture, the event pages' share picture); since round 35 the events' own pages — `cmEventPageLd` (the one Event of a leaf's page) and the exports `eventLeaf` (does a page carry its Event), `eventPagePath` (an event's address in a language, `/events/<anchor>/`), `EVENT_PAGE_ANCHOR` (an anchor fit for an address), `eventPageMeta` (its title, `titleTail`, description and share picture) and `localIso` (a time as Central wall time with its offset, for `startDate` / `endDate`); since round 37 `eventPageHref` (where a link to an event goes: its page; the committee meeting `/meetings/#committee-meeting`; a cancelled one over → `/events/`), `seriesPagePath` (`/[es/]events/series/<key>/`), `seriesPageMeta`, `eventOrganizer`, `isCommitteeOrganizer` and `heldInSpanish` (taken out of `eventLd`, shared with the pages), `eventCancelled`, `cancelledPageMeta` (a notice's words), `withoutJoinDetails` and `withoutJoinValues` (a copy for machines without the sentences that say how to join, or that give the event's own meeting ID, code or link even bare), `withoutJoinDetailsMd` (since round 54: the same sentences out of an event's text as Markdown, line by line — lists, links and line breaks kept —, for "About this event" on a page whose Details give the passcode with the link or the meeting ID: an event file's `passcode:` line), `ownPageOf` (an event's page on another site); `shapeEvent` sets `detailsUrl` (the calendar's "Details:" and `URL`: the event's page) and `cardUrl` (the event's own link, else its card — kept by the booth's countdown QR and the presentations' event rows), `cancelled`, `cancelledNote`, `cancelledNoteLang`, `calTitle`; `cmNoSnippet` (`noSnippetJoin`: join values inside a description wrapped in `data-nosnippet`, 6.6); `cmGlueTimes` (`glueTimes`, since round 46: a time or a range of times in an event's description — "4–5 PM", "3:00 – 4:00 PM", "1–2 p. m." — never split across two lines: no-break spaces and word joiners around the dash; after `cmNoSnippet` on the `/events/` cards, the event pages and a cancelled event's notice); `calendarLinks(ev, { brief })` (the brief links, `ev.gcalBrief` / `ev.outlookBrief`); shortcodes `committeeNav`, `cmSubscribe`, `cmPreviewDialog`, `cmDrivePath`, `cmDriveChecked` |
| `crossword.js` (round 40) | `/games/crossword/` | `crosswordSample` (the no-JavaScript sample: `src/assets/js/crossword-core.js` run once at build); `loadCrossword` (used by `src/_data/crossword.js`), `checkCrosswordCsv` (the CSV's rules — `tests/test_crossword_csv.py`), `logCrosswordProblems` (the log's `[crossword]` lines) |
| `community.js` | `/whats-new/`, `/digest/`, `/share/`, `/status/`, 404, `/feed.xml` | `cmWnPrepare`, `cmWnSeen` / `cmWnSeenList` (`wnSeenOf`: when What's New first had each entry, for *New since your last visit*), `cmMonthlyDigest`, `cmDigestText`, `cmStatus` (`statusView`), `qrSvg`, `cmQrBits` (round 47: the same code as `"<side>:<base64>"` for the browser to draw — `/bulletin/`'s printed posts), `cmTOr` (a string with a fallback that never stops the build) |
| `event-links.js` (since round 37) | every page that links an event | `evHref` — `{{ ev \| evHref(lang, db, site) }}`: the address of the event's own page (a series' date → its series' page, the committee meeting → `/meetings/#committee-meeting`), already in the page's language (never put it through `lurl`); a 4th argument `"page"` gives `""` for an event with no page. JS exports `eventLink(x, lang, plan, {page})` and `eventLinkPlan(db, site, langs)`, read by `community.js` (`hrefOf(item, lang, plan)`), `monthly.js` (`dateRow`, `monthIcs`), `report.js`, `feed.11ty.js` and `llms-txt.11ty.js`. `cmHref` takes `(lang, db, site)`. (The filters `cmEventLeaf` and `homeEventAnchor` are gone.) |
| `event-tone.js` | everywhere events are listed | `eventTone`: committee · gv · lv · booth · assembly · other (the card colour); exports `titlesOf`, `areaOrientation` (since round 37, for `eleventy/event-pages.js`) |
| `freshness.js` | `/status/`, `/bulletin/`, home | `fsQuoteMornings`, `fsDayEnd`, `fsShortDay`, `fsClock` |
| `home.js` | home page | `homeData`, `homeEvents`, `homeEventInfo`, `homeLatestIssue`, `homeThemes`, `homeEpisodes`, `homeVideos`, `homeDailyQuotes`… (the bulletin's, the writers', the documents', Instagram's and the uploads' filters went with their sections in November 2026); `glossary.js`: `gloss`, `glossary` (the service words: README → *The home page, the menus and Stay updated*) |
| `library.js` | `/documents/` (the name stayed in round 41), `/search/`, the two JSON indexes | `libDocs`, `libFacets`, `libCollections`, `libIndexJson`, `libIndexStamp`, `searchIndexJson` and `searchKindCounts` (function `searchIndex`; since round 37 with 5 arguments, `(db, nav, lang, site, presentations)` — `search.njk` and `search-index.11ty.js` pass the `presentations` global; an episode's `u` is `/listen/?ep=<id>`, its `u2` the podcast host's page; 5.4) |
| `media.js` | `/listen/`, `/watch/`, `/instagram/` | `mediaItems`, `mediaTitle`, `mediaShowList`, `mediaIndexJson`, `mediaSpanishStories` (La Viña's spoken-story playlists on `/listen/`: Spanish playlists with at least 3 videos that are not Shorts, `SPOKEN_MIN`), `mediaEpisodePage` (an episode's page at its podcast host); since round 41 Watch's default view: `mediaFeaturedVideo` (the "Latest video": the newest of the kind *video*, in the page and its `lcpImage` alike), `mediaWatchDefault` (the kinds of `WATCH_DEFAULT_KINDS`, videos and Shorts), `mediaWatchCounts` (the chips' and the menus' counts before the full list is in, and which years, kinds, languages and lengths they offer: the featured video's too) |
| `missing-titles.js` (round 40) | `/games/missing-titles/` | `titlesBooks` (the Shop's books → only what the game needs: the books with art, their short titles), `titlesSample` (the no-JavaScript sample sheet: `src/assets/js/missing-titles-core.js` run once at build) |
| `monthly.js` | `/monthly/`, month pages, the month calendar files, `/deadlines.ics`, `/contribute/` (the deadlines' *Add to my calendar*), digest, gvr, orientation | `mpMonths`, `mpMonth`, `mpNow`, `mpIssues`, `mpMessage`, `mpQr`, `mpIcs` (`monthIcs`, `icsPath`), `mpDeadlineCals` (`deadlineCals`); `deadlineEntry`, `openDeadlines`, `deadlinesIcs` (the story deadlines calendar: `src/pages/deadlines-ics.11ty.js` imports them); global data `monthlyKeys`, `monthlyPages`, `monthlyPastPages`. One "now" per build (`nowDate`, taken at its first call and cleared after each build, so a build across midnight never mixes two months; `MONTHLY_NOW` still wins) |
| `newcomer.js` (since October 2026) | `/meetings/`, the 404 page (the *New to AA?* card) | `ncOffices` (`newcomerOffices`: the `meetings: feeds` offices with `in_area: true` and an https `site`, each once, in the settings' order; the `lang: es` ones first on `/es/`) |
| `orientation.js` | `/orientation/` and its sessions | `o101Text`, `o101Lesson`, `o101Links`, `o101Deck` |
| `photo-alt.js` (since round 35) | `/photos/` | `photoAlts` (an album's photos → each one's alt text and its link's "Open photo: …" name: a file-name title → "Grapevine, October 1951", a name several photos of the album share with its place, "(2 of 4)", 6.6); the functions `photoAlt`, `fileNameParts` |
| `presentations.js` | the presentation JSON files | `presDeckJson`; `loadDecks` (used by `src/_data/presentations.js`); the committee meeting's paperwork: `paperworkProblems`, `paperMeetings`, `shapePaper` ([Presentations §3.22](presentations.md#322-the-chairs-paperwork-agenda--notes)) |
| `prize-wheel.js` (round 40) | `/games/prize-wheel/` | `wheelSample` (the no-JavaScript sample wheel: `src/assets/js/prize-wheel-core.js` run once at build); `loadWheel` (used by `src/_data/prizeWheel.js`), `checkWheelCsv` (the CSV's rules — `tests/test_prize_wheel_csv.py`), `logWheelProblems` |
| `published.js` | `/published/` (the recent stories and the Texas writers archive), `/published/texas-archive.json`, a search tile | `pwView`, `pwArchive`, `pwStrings`, `pwArcStrings`, `pwNorm`, `pwJson`, `pwNum` |
| `read.js` | `/read/`, `/contribute/`, `/shop/`, `/gvr/`, `/about/` | `readIssues`, `readArchive`, `readEditorial`, `readCatalogs`, `readForms`, `readPdfsMatching`, `readRecTopics` (`recorderTopics`: the story recorder's "What will you talk about?" list, items `{i, t, l, g, m, d, dated}`) |
| `report.js` | `/monthly/#report` | `rpModel`, `rpJson`, `rpUi`, `rpArea` (`areaModel`: the Area report's dated pieces → `#rp-area`; `areaOurs`: which events are "ours") |
| `shop.js` | `/shop/`, home, `/tracker/`, month pages, GVR / RLV 101 examples | `shopBotm`, `shopSubs`, `shopBulk`, `shopSpecialty`, `shopPriceChanges`, `shopMoney`, `shopCost` (*What it would cost*: the U.S. plans, their volume tiers and an announced price change → `#shop-cost-data`), `shopOffers` (since November 2026: the offers of `config/site.yml` `store_offers` not over yet, each in its window — `/shop/#offers` and the month pages' *Keep up all month*); since round 40 `shopBooks` (`/shop/#books`: the two stores' books, their prices, the Book of the Month's sale price, a book price change's note) |
| `word-search.js` (round 40) | `/games/word-search/` | `wordSearchSample` (the no-JavaScript sample: `src/assets/js/word-search-core.js` run once at build); `loadWordSearch` (used by `src/_data/wordsearch.js`), `checkWordSearchCsv` (the CSV's rules — `tests/test_word_search_csv.py`) |

`eleventy/script-json.js` (`scriptJson`) is the one safe way to put data inside a `<script>` tag: it
escapes `<`, `>` and `&` so no text can end the script early. In a template it is the filter
`jsonScript` (registered in `library.js`): `{{ data | jsonScript | safe }}`.

### 7.4 Unused code, settings nobody reads, and the build's warnings

Four checks keep the code tidy (since October 2026; the Code check runs them):

- **Nothing unused** (`tests/test_unused_code.py`): a filter or shortcode that no template or `.11ty.js` page
  uses and no code looks up by name (`getFilter("…")`; a test does not count), a shared macro (`src/_includes/macros`) nobody calls, or an i18n key nothing reads fails the Code
  check. An i18n key counts as read when it is written out, built from a written prefix
  (`"shop.f_" + name`), or is `<a read key>_one`. When you stop using something, remove it **with** what only it
  used (its helpers, its strings, its CSS). Every page that is not HTML (a `.json`, `.xml` or `.ics` page)
  declares `layout: false`. One number with one home: how many magazine issues `/read/` writes into the page is
  `SSR_ARCHIVE` in `eleventy/filters/read.js` (8); `/read-archive.json` starts right after them.
- **Every setting read** (`tests/test_settings_used.py`, [Settings §6](settings.md#6-going-further-change-the-code)): every key
  of `config/site.yml`, `expenses.yml`, `carry.yml`, `history.yml` and `orientation.yml` must be read by some
  code, and every `site.…` a template, the build's JavaScript or the sync reads must exist or be read with a
  default (`| default`, `||`, `??`, `.get(k, d)` …). A misspelled read (`site.meeting.platfrom`) fails it.
- **The build's warnings** (`eleventy/build-warnings.js`): `buildWarning(kind, text)` prints a line such as
  `[icon] missing icon: x` and remembers it. The `{% icon %}` shortcode and `committee.js`'s own icons (`[icon]`),
  the area sprites (`[community]`, `[media]`, `[read]`, `[published]`), `sitemap.11ty.js` (`[sitemap] missing
  page(s): …`), `eleventy/seo-check.js` (`[seo]`, below, and since round 37 `[search]`) and `src/_data/db.js` (`[links]`: a link value in the data
  repaired beyond its scheme or hidden, an item left out) use it. At the end of the build (`eleventy.after`,
  `finishBuild`) the list is summed up, each warning once with its count: `STRICT_BUILD=1` fails the build (the
  Code check), `BUILD_WARNINGS=<file>` writes the list (Website update's run summary), and on GitHub each is an
  annotation. A `[links] note:` (a link that only
  lacked `https://`), the booth's `[booth]` notes (a file or row it cannot use), the `[css]` sizes,
  `[search-index]` and `[content]` lines, the sitemap's dates (`[lastmod]`, Website update only) and (since round 37)
  `[events] N cancelled event(s) left out of the lists — the next sync moves them…` (normal on a build made before
  the sync has run) are not build warnings. To add a warning of your own: `import { buildWarning } from "../build-warnings.js"` and call it where
  the problem is found.
- **What search engines read** (`eleventy/seo-check.js`, since October 2026; `[seo]` build warnings, once the pages
  are written): since round 43 **no page of the build is marked `noindex`**, in the sitemap or not (`… marked noindex — no page of
  the site may be …`; the owner: "remove all noindex"); every page the sitemap lists is built (`… in the sitemap but not
  built`), is its own canonical (`its canonical is … — the sitemap lists …`) and has a `<title>` and a meta description
  (`no <title>`, `no meta description`); no two pages of one language share a `<title>` (`the same <title> as …`; an
  English page and its Spanish twin may) or, since round 43, a description (`the same meta description as …`); every
  built page that names itself as its canonical is in the sitemap (`its own canonical, but not in the sitemap — list
  it, or make it a redirect`); every `<loc>` is under the site's address. Since round 35 also: no
  sitemap page over 1.8 MB of HTML (`… is 1.9 MB of HTML (… bytes), over the 1.8 MB limit — Googlebot reads only
  the first 2 MB of a page`), no page whose structured data ends past 1.5 MB (any block of it — `: its structured
  data (ld+json) ends at …`), and `config/site.yml` `search_engines.ai_training` is `"allow"` or `"disallow"`
  (`config/site.yml search_engines.ai_training is "…" — write "allow" or "disallow"`, 6.6). Since round 39 the
  check reads each `<meta>` and `<link>` whole, its attributes in any order (`<link href="…" rel="canonical">` is a
  canonical too); a built page outside the sitemap without a canonical is a problem (`has no canonical, and is not in the
  sitemap — give it one and list it, or make it a redirect`: a stand-alone page, `layout: false`, that forgot it — the
  404 page and Google's verification file `/google<hex>.html` are fine); a redirect stub (a meta refresh) names a page the
  sitemap lists as its canonical and has that page's card (since round 43: `a redirect whose canonical is …`, `a redirect
  without Open Graph tags …`); and the hreflang links of every sitemap page lead to a page of the build (`its hreflang
  "es" links …, a page the build has not written`), under the site's address, that links back (`…, which does not link back to … (no hreflang to it)`;
  `x-default` needs no link back). Never the lengths of
  titles and descriptions (`tests/test_seo_descriptions.py` keeps the descriptions' lengths instead). Not in
  `ONLY=` builds, `npm start` rebuilds or the tests' toJSON builds. Fixes: troubleshooting (section 17).
- **What the site search finds** (since round 37: `searchProblems` in `eleventy/seo-check.js`, called by `seoCheck`;
  `[search]` build warnings): every page of the sitemap has a search entry that links it (its address without
  `?…` and `#…`; a date of a monthly series by its series' page, and one that is over not at all — round 43); every internal `#anchor` an entry links exists on its page (a series' page too — no exception);
  each language's index is under 4,000,000 bytes (`SEARCH_LIMIT`, since November 28, 2026 — the owner: "let the
  search index grow for now"; 1,600,000 from round 37's fixes, 1,400,000 before — about 1.21 MB in English and
  1.30 MB in Spanish on November 27, 2026; on the day's data `test_r37_search.RealIndex.test_the_size_budget`, a
  `DATA_TESTS` entry, checks the same). Under `STRICT_BUILD` (the Code check) a problem fails the build;
  Website update only lists it. From 80 % of the limit (3,200,000 bytes, `SEARCH_NOTICE`) the build prints a plain
  `[search] note: heads-up: …` naming both indexes' sizes (`searchSizeNotes`; a `::notice` on GitHub Actions) —
  never a warning, so nothing fails — and Website update's *Check the build* writes both sizes into the run summary
  (`searchSizeSummary`) with the same heads-up. Fixes: section 17; what to leave out when it gets big:
  [docs/OPERATIONS.md → The site search's index](../docs/OPERATIONS.md#the-site-searchs-index).

---

## 8. Global data (`src/_data`)

Each file's name is a variable in every template. Eleventy runs each file once per build.

| Variable | File | Reads | What it holds |
|---|---|---|---|
| `site` | `site.js` | `config/site.yml` | Everything under `site:` (`title`, `title_es`, `committee`, `contact_email`, `area_website`, `listen`, `watch`, `about_videos`, …) plus the top-level sections `meeting` (with `platform`, Zoom when left out, and `online_url`: the setting, else an older `zoom_url`), `recurring_events`, `drive`, `sources`, `links`, `phone_access`, `digest`, `lavina_weekly_open`, and since October 2026 `meetings` and `spotlight` (since November 2026 also `grapevine_weekly_open`: its `flyer_match`). `url` is the public address (`SITE_URL` on GitHub, else `site.url`), `timezone` always a real zone (`TZ`), `built` the build time. |
| `languages` | `languages.js` | | `["en", "es"]` |
| `build` | `build.js` | the code files | `version` (a fingerprint of the code, the `?v=` on CSS and JS and the service-worker version), `commit`, `time` |
| `db` | `db.js` | `data/site/<name>.json` for every name in its `FILES` list | `db.events`, `db.announcements`, `db.drive`, `db.articles`, `db.videos`, `db.status`, `db.writers_archive`, … A missing or broken file becomes `{ updated: null, items: [] }`. Every link is cleaned with `safeUrl` (a repair or a hidden link is a `[links]` line, 7.4). `WRITERS_ARCHIVE=<file>` makes `db.writers_archive` read another file (section 5.5); `SITE_DATA=<folder>` reads every file from that folder instead of `data/site` (tests). |
| `nav` | `nav.js` | | The menus (6.2) |
| `meeting` | `meeting.js` | `config/site.yml` `meeting:` | The rule (with its first date, `starts`, when it has one), the next meeting and the next 12 dates (default: third Wednesday, 7 PM, one hour; an end earlier on the clock and at most 12 hours later is the next morning, `central-time.js` `ruleDate`); a date with a guest speaker has `speaker` (`upcoming[i].speaker`: name, position, topic — committee.js `meetingSpeaker`) |
| `carry` | `carry.js` | `config/carry.yml` | "Put this issue to work" ideas for the monthly toolkit |
| `orientation` | `orientation.js` | `config/orientation.yml` | The GVR / RLV 101 sessions |
| `history` | `history.js` | `config/history.yml` | The timeline on `/about/#history` |
| `expenses` | `expenses.js` | `config/expenses.yml` | The Tracker's defaults and words |
| `presentations` | `presentations.js` | `config/presentations/*.yml` | The web presentations |
| `booth` | `booth.js` | `content/booth/booth.csv`, `data/site/booth.json`, `.cache/booth-media/manifest.json`, `config/site.yml` `booth:` | The booth display's own parts, read and checked once per build (`loadBooth` in `eleventy/filters/booth.js`): the CSV's rows, the Drive booth folder's files with their saved copies, the starting settings, and every problem (written to the build log as `[booth] …`). `src/pages/booth-json.11ty.js` adds the day's live items |
| `games` | `games.js` | `src/pages/games-<slug>.njk` (does each game's page exist?), `config/site.yml` `site.url` | The Games hub's list (round 40): `games.all` (the seven games — Three on the Vine since round 52: slug, icon, words' key, kinds, group), `games.shown` / `.print` / `.event` (the ones whose page is built), `games.site` (the site's address for a sheet's small print), `games.copyright` ("© <the build's year> …", the no-JS samples' only). [Games](games.md) |
| `bingo` | `bingo.js` | `content/bingo/bingo.csv`, `config/site.yml` (`meeting:`, `recurring_events:`, `site:`), `data/site/weekly_open.json` | The bingo cards' squares, read, checked and filled in once per build (`loadBingo` in `eleventy/filters/bingo.js`): `items`, `problems` (written to the build log as `[bingo] …`), `cats`, `wheres` and `info` (what the cards print about us). `BINGO_CSV=<file>` and `BINGO_WEEKLY=<file>` read other files, for a preview or a test (`tests/test_r34_bingo.py`: `tests/fixtures/bingo_csv/pool.csv`; [DATA_SCHEMA](../docs/DATA_SCHEMA.md)) |
| `wordsearch` | `wordsearch.js` | `content/games/word-search.csv` | The Word Search's words and themes (round 40), read and checked once per build (`loadWordSearch` in `eleventy/filters/word-search.js`; problems in the build log). [Word Search](word-search.md) |
| `crossword` | `crossword.js` | `content/games/crossword.csv` | The Crossword's clues and themes (round 40), read and checked once per build (`loadCrossword` in `eleventy/filters/crossword.js`; problems in the log as `[crossword] …`). [Crossword](crossword.md) |
| `prizeWheel` | `prizeWheel.js` | `content/games/prize-wheel.csv` | The Prize Wheel's ready-made prizes (round 40), read and checked once per build (`loadWheel` in `eleventy/filters/prize-wheel.js`). [Prize Wheel](prize-wheel.md) |
| `ticTacToe` | `ticTacToe.js` | `content/games/tic-tac-toe.csv` | Three on the Vine's question cards (round 52), read and checked once per build (`loadTicTacToe` in `eleventy/filters/tic-tac-toe.js`; `TTT_CSV=` reads another file). [Three on the Vine](tic-tac-toe.md) |
| `monthlyKeys`, `monthlyPages`, `monthlyPastPages` | added by `eleventy/filters/monthly.js` | the build's clock | The 13 month pages and the 12 redirect months (`PAST_MONTHS`) |

> **Note (a real gotcha):** a new top-level section in `config/site.yml` is **not** visible as
> `site.<name>` until you add it to the object returned by `src/_data/site.js`. Today `price_changes` and
> `library` are not passed (the sync reads them instead), nor `booth` (`src/_data/booth.js` reads it from the
> file itself). `meetings` and `spotlight` were missing too until October 2026: `/meetings/` then showed an empty
> list of offices when `data/site/meetings.json` was missing, and the home page's `site.spotlight.home_days` was
> always empty. `store_offers` is passed too, since November 2026 (`/shop/#offers` and the month pages read it:
> `shopOffers` and `shopOfferIn` in `eleventy/filters/shop.js`). Recipe [12.6](#126-read-a-new-setting-from-configsiteyml).

> **Note:** `src/_data/db.js` writes the links it had to repair or hide to the build log
> (`[links] …`, at most 25 lines) and every one of them to `db.status.link_problems`. No page shows
> that list.

---

## 9. The two languages and the `/aagrapevine/` path prefix

Since November 12, 2026 the live site is at the root of its own address, `https://grapevine.neta65.org/`: the
publish gets `PATH_PREFIX=/` from the Pages settings. Before that it lived in a folder,
neta65.github.io/aagrapevine (now a forward), and the **Code check** still builds and tests it in that folder,
with `PATH_PREFIX=/aagrapevine/` (the full addresses it writes are the live ones, `site.url`). So every link must
work with and without that folder. On your computer `PATH_PREFIX` is not set, so the site lives at `/`. The rules
below make all of them work; "in a project-site build" below means the `/aagrapevine/` one.

### 9.1 The five rules

1. **In HTML attributes, write the plain site path.** Write `href="/events/"` or
   `href="{{ '/events/' | lurl(lang) }}"`. At build time Eleventy's HTML base plugin adds the folder
   to every root path in `href`, `src`, `srcset`, `action` and similar attributes. Result in a project-site build:
   `href="/aagrapevine/es/meetings/"`, `href="/aagrapevine/assets/css/main.css?v=ab2671a92b"` (live, at the root:
   `href="/es/meetings/"`).
2. **Never put `| url` in an HTML attribute.** The plugin adds the folder again:
   `/aagrapevine/aagrapevine/events/`. Use `| url` only where the plugin does not look, inside
   `<script>` text and JSON. Real examples: `window.SITE = { lang: "{{ L }}", base: "{{ '/' | url }}", … }`
   in `base.njk` (in a project-site build: `base: "/aagrapevine/"`; live: `base: "/"`), and the redirect stubs'
   `location.replace(…)`.
3. **`data-*` attributes, inline `style`, JSON and plain text are not rewritten.** There, make the
   address absolute with `| siteUrl(site)`, or add the folder in the browser with `GV.url()`.
4. **Full public addresses** (canonical, `hreflang`, share buttons, QR codes, feeds, calendar links, the
   structured data in `<script type="application/ld+json">`, the OpenSearch files)
   use `"/path/" | siteUrl(site)`: `"/events.ics" | siteUrl(site)` →
   `https://grapevine.neta65.org/events.ics`, in every build.
5. **Non-HTML files** (the manifest, `sw.js`, the feeds, the calendar, the sitemap, the OpenSearch files, the
   IndexNow key file) are not touched by the plugin. They read `PATH_PREFIX` or `site.url` themselves. The JSON
   indexes store plain site paths (`/events/#…`) and the page scripts add the folder with `GV.url(u)`.

| Write this | Not this | Why |
|---|---|---|
| `<a href="{{ '/documents/' \| lurl(lang) }}">` | `<a href="{{ '/documents/' \| url }}">` | `\| url` + the plugin = the folder twice |
| `<a href="/bulletin/files/flyer.pdf">` (a file that exists once) | — | Since October 2026 `lurl` leaves such a file alone (it adds `/es` to a file only when the build writes a Spanish copy: the feed, the calendar, the manifest, the JSON indexes, `/published/texas-archive.json`), so `\| lurl(lang)` does no harm there either; before, it made `/es/bulletin/files/flyer.pdf`, which does not exist. |
| `data-share="{{ ('/events/' + ev.anchor + '/') \| lurl(lang) \| siteUrl(site) }}"` (as in `events.njk`: an event's own page) | `data-share="/events/{{ ev.anchor }}/"` | `data-*` is not rewritten: the link would miss `/aagrapevine/` |
| `fetch(GV.url("/search-index.json"))` in a script | `fetch("/search-index.json")` | Scripts are not rewritten |
| `{{ item.url \| extUrl }}` for a link from data | `{{ item.url }}` | `extUrl` hides unsafe or broken links |

### 9.2 Spanish pages in practice

- The permalink makes `/es/…` (section 4). Links inside templates go through `| lurl(lang)`.
  `"/events/#subscribe" | lurl("es")` → `/es/events/#subscribe`; `"/" | lurl("es")` → `/es/`;
  `https://…`, `mailto:` and `#anchor` links stay as they are.
- Links inside committee Markdown go through `md({ lang })`: on a Spanish page
  `[Events](/events/)` becomes `/es/events/`, while `/bulletin/files/f.pdf` and `/feed.xml` stay as
  written (files never get `/es`).
- The language switch is `page.url | altLangUrl(lang)`: `/events/` ⇄ `/es/events/`, `/es/` → `/`.
- `<html lang>`, the `hreflang` links and the sitemap pairs come from the layout and
  `sitemap.11ty.js` by themselves (the 404 page has none, and its language switch goes to the other language's home page).
- The structured data (section 6.6) is in the page language — the page's name, description, breadcrumb and FAQ —
  except the committee and the site, which are the same two nodes on every page: their English names, with the
  Spanish ones as `alternateName` (one `@id` never says two different things).

### 9.3 In the browser

`base.njk` writes `window.SITE = { lang, base, tz }`. `app.js` turns it into `GV.lang`, `GV.base` and
`GV.url(p)`: `GV.url("/library-index.json")` → `/aagrapevine/library-index.json` on the live site,
`/library-index.json` on your computer. A few short messages are written in the scripts themselves
with `GV.t("English", "Español")` (for example "Copied!" / "¡Copiado!" in `app.js`); everything else a
script shows comes from the page (`data-*` attributes or a JSON block made from `src/_i18n`).

---

## 10. Styles: `main.css`, area files and theme tokens

### 10.1 How the CSS is made

The site uses **Tailwind CSS 4**. Templates mostly use utility classes (`mt-4`, `text-muted`,
`rounded-full`…). After every build Tailwind reads the templates, finds the classes they use and writes
`/assets/css/main.css` from `src/assets/css/main.css`, and each area stylesheet from its entry file next to it
(10.4): every `.css` file at the top of `src/assets/css/` becomes a stylesheet of its own.

- Tailwind reads **only** these folders for class names (the `@source` lines at the top of
  `main.css`): `src/_includes`, `src/pages`, `src/assets/js` and `eleventy`. A class written only in
  `src/_data/`, `config/`, `content/` or `data/` is never generated.
- Tailwind finds a class only when the **whole name** is written somewhere. `{{ 'text-gv' if gv else 'text-lv' }}`
  works (both names are written out); `"text-" + tone` does not.
- Dark mode follows the site's own switch: `dark:` utilities apply under `<html data-theme="dark">`
  (set from the visitor's choice, else the phone's setting).

### 10.2 Theme tokens (colours)

Colours are **tokens** in `main.css`. Use them as utilities (`bg-paper`, `bg-surface`, `text-ink`,
`text-muted`, `border-line`, `bg-gv`, `text-gv`, `bg-gv-soft`, `text-lv`, `bg-grape-soft`,
`text-vine`…) or in CSS as `var(--c-ink)`. Each one has a light and a dark value, so dark mode works
by itself.

| Token | Used for | Light (`:root`) | Dark (`:root[data-theme="dark"]`) |
|---|---|---|---|
| `--c-paper` | Page background | `#fbf8f2` | `#121019` |
| `--c-surface` / `--c-surface-2` | Cards / tinted panels | `#ffffff` / `#f4efe6` | `#1b1825` / `#231f30` |
| `--c-ink` | Main text | `#1d1a26` | `#eeeaf6` |
| `--c-muted` / `--c-faint` | Secondary / small text | `#57526a` / `#6e6980` | `#b3adc4` / `#948ea6` |
| `--c-line` | Soft dividers between cards and rows (about 1.3 : 1: never the only edge of a control) | `#e6dfd2` | `#312c40` |
| `--c-field` | The edge of text boxes and dropdowns, at least 3 : 1 (WCAG 1.4.11; since October 2026). Utility `border-field`; the `.input` class, the Documents and search boxes and the booth's and presenter's Settings fields use it. Focused, `.input` and the Documents and search boxes turn their edge blue and draw the site's 3px focus ring (since round 39; a faint halo before). High contrast: `#5f596d` light, `#9b95ae` dark | `#857f95` | `#77728c` |
| `--c-gv`, `--c-gv-strong`, `--c-gv-soft` | Grapevine / NETA blue (main colour, links, buttons) | `#0a5fa8`, `#07457c`, `#e5f0fa` | `#6cb0ef`, `#9ccbf5`, `#16283d` |
| `--c-lv`, `--c-lv-strong`, `--c-lv-soft` | La Viña amber | `#b8430b`, `#8f3207`, `#fdeee3` | `#f59a5b`, `#f8b88a`, `#33200f` |
| `--c-grape`, `--c-grape-soft` | Accent | `#5b2a86`, `#f1e8f8` | `#c29ae8`, `#2a1f3a` |
| `--c-vine`, `--c-vine-soft` | "Fresh" / success green | `#2f6e2c`, `#e7f3e3` | `#8fd08a`, `#16281a` |
| `--c-danger` | Errors | `#b42318` | `#f97066` |

The **high contrast** setting of the "Aa" panel has its own values under `:root[data-contrast="high"]`
(light) and `:root[data-contrast="high"][data-theme="dark"]` (dark). The fonts are tokens too:
`--font-sans` (Inter) and `--font-display` (Fraunces, the headings).

The "Aa" panel's other settings are attributes on `<html>` that `main.css` reacts to: `data-text`
(100, 115, 130 or 150 % text size), `data-spacing` (relaxed text spacing), `data-motion` (reduced
motion) and `data-saver` (Data saver). A rule for a larger text size or relaxed spacing starts with
`:root:where(.gv-prefs)` — `:root:where(.gv-prefs)[data-text="150"] .x { … }` or
`:root:where(.gv-prefs):is([data-text="130"], [data-spacing="relaxed"]) .x { … }`: the class
`gv-prefs` is on `<html>` only while one of those two settings is changed, so at the defaults the
browser skips these rules at once (a rule without it still works, but slows every page down).
Relaxed spacing leaves the printable posters and share frames as designed, and adds no paragraph gaps
inside the booth display's screen (its slides space their lines themselves). A decorative icon inside
the page's main content that squeezes the words beside it on a small phone can carry the class
`lt-fold`: it steps aside at 150 % below 384 px — and, since round 54, at 130 % with relaxed spacing
(`areas/access.css`; the section titles of `ui.sectionHead` — the form without an eyebrow — get it with
`foldIcon: true`, as an event's own page does). At 130 % and up (or with relaxed spacing) a text column in the main content — a `min-w-0` or
`flex-1` child of a flex row — moves under its neighbours when it would get less than 7em beside them
(`main.css`); a column that needs more sets `--text-col-min` (a Status source's row on a phone: 9em;
the small event cards, `.cm-mini-card`: 9em, and 12em with relaxed spacing; the Events list's own cards,
`.cm-event`: 11.5em, and 14em with relaxed spacing — under it the flyer goes under the words —, both in
`areas/access.css`). A row that must not send its words under their neighbour
before a word would really break can ask for its own longest word instead of a fixed width
(`flex-basis: min-content`, with hyphenation off in it: the magazines' tiles of an event's page,
`.evp-issue` in `areas/committee.css`; or `min-width: auto` with `max-width: 100%`, since round 55: the
lines of the Events page's *Next up*, `.ev-nextup-b`, and the small event cards at 115 %). An event's
title has no limit of lines on any of them: the committee can name an event anything, and any limit
cuts some later title.

### 10.3 Shared classes

`main.css` defines the shared components. The full list is in its first comment; the ones you will
use most:

| Kind | Classes |
|---|---|
| Layout | `container-page` (page width and side margins), `page-overlap` / `page-start` (exactly one, right after the hero), `section`, `layout-aside`, `sticky-aside`, `measure` |
| Cards | `card`, `card-pad`, `card-link`, `card-media`, `card-h`, `panel-muted`, `section-band` |
| Buttons | `btn-primary` (one per section), `btn-secondary`, `btn-ghost`, `btn-lv`, `btn-light` / `btn-on-dark` (in the hero), `btn-sm` |
| Badges and chips | `badge-gv`, `badge-lv`, `badge-grape`, `badge-vine`, `badge-muted`, `badge-new`, `badge-tbc`; `chip`, `chip-row` |
| Grids | `grid-cards`, `grid-cards-4`, `grid-cards-fit`, `rail` |
| Text | `eyebrow`, `h-section`, `h-card`, `lead`, `meta-row`, `link`, `tap-link` |

### 10.4 The area files: `src/assets/css/areas/*.css`

Each area of the site has one file. Put there only what utility classes cannot do (pseudo-elements,
animations, complex grids, print layouts). Each file uses its own class prefix.

**Two kinds of area files** (since October 2026). Most are imported at the bottom of `main.css`, so every page
has them. Seven big ones that only a few pages use have a **stylesheet of their own** instead, so the other pages
load less (`main.css` went from about 597 KB to 370 KB, 104 KB to 61 KB compressed): the booth display, the
presentation player, the Tracker, GVR / RLV 101, the monthly posters, the district report and (since round 34) the
bingo cards. Each has a small
entry file at the top of `src/assets/css/` (for example `src/assets/css/booth.css`) holding two lines,
`@reference "./main.css";` and `@import "./areas/booth.css";`, which the build turns into `/assets/css/booth.css`.
The pages that use it list it first in `pageStyles` (6.1):

| Page | `pageStyles` |
|---|---|
| About us (the booth display) | `/assets/css/booth.css` |
| GVR / RLV 101 hub | `/assets/css/orientation.css`, `/assets/css/presentations.css` |
| A GVR / RLV 101 session | `/assets/css/orientation.css` |
| Tracker | `/assets/css/expenses.css` |
| Monthly toolkit hub | `/assets/css/monthly.css`, `/assets/css/report.css` |
| One month | `/assets/css/monthly.css` |
| Bingo (`/games/bingo/`) | `/assets/css/bingo.css` |
| The Games hub (`/games/`, round 40) | `/assets/css/games.css` |
| A new game's page (`/games/<slug>/`, round 40) | its own `/assets/css/<game>.css` only — that entry imports `areas/games.css` (the shared builder frame, `gm-`) and then the game's own area, so the page links one stylesheet (`tests/test_page_weight.py` `AREA_INCLUDES`) |

The rule `tests/test_page_weight.py` checks: a page that uses an area's classes (`gvb-`, `gvp-`, `xp-`, `o101-`,
`mp-`, `rp-`, `bgo-`, `gm-` …) links that area's stylesheet (or an entry that carries it: `AREA_INCLUDES`), area sheets come before vendor ones, every `<use>` finds its icon. To
give another area a stylesheet of its own: create the entry file, take its `@import` out of `main.css`, and list it
in its pages' `pageStyles`. A page saved for offline use keeps the stylesheets it links (the service worker's
`keepAssets`); they are not in the app's install shell.

The files (in `src/assets/css/areas/`):

| File | Pages | Class prefix |
|---|---|---|
| `home.css` | Home | `home-` |
| `library.css` | Documents (the name stayed in round 41), Search | `lib-`, `ss-` |
| `media.css` | Listen, Watch, Instagram | `media-`, `ep-`, `ig-`, `listen-` |
| `committee.css` | Meetings, Events (and an event's own page), Documents (the hero's "Flyers to share" rows, `.cm-ha-doc`), Photos, Bulletin | `cm-`, `ev-` (`ev-tone-*` = the event colours). Since round 35 `/photos/`' cover year blocks (`.cm-cover-album`) are drawn only near the screen (`content-visibility: auto`, with `overflow-clip-margin: 1rem` so a focus ring or shadow is never cut, and a placeholder height per column count), all inside `@supports (overflow-clip-margin: 1rem)` — a browser without it (Safari) draws every block as before —, plus a print rule; the month view (`.is-flat`) skips nothing. At 390 px with 4× CPU the Grapevine chip went from 624–768 ms to 112–120 ms. Something placed outside a block's edge (a pop-up, a badge) would need an exception, as an open `.cm-event` menu has |
| `read.css` | Read, Share your story, Shop, GVR / RLV corner, About us | `read-` |
| `community.css` | What's new, Digest (and the printed digest: the named page `cm-digest` gives its margins, "Digest print"), QR Post (the named page `cm-letter`), Status, 404, the language banner; on Share your story the story lines and the story recorder (`cm-rec-*`, at the end of the file) | `cm-`, `nf-` |
| `published.css` | Published writers (and its home section) | `pw-` (the Texas writers archive: `pw-arc-`) |
| `shop.css` | Shop (and the home teaser) | `shop-` |
| `monthly.css` (own sheet) | Monthly toolkit, month pages, the poster (its print rule is the named page `mp-letter`: no stylesheet may set an unnamed `@page`, a test checks it) | `mp-` |
| `report.css` (own sheet) | The district report on `/monthly/#report` | `rp-` |
| `expenses.css` (own sheet) | Tracker, print included: the reimbursement request on the named page `xp-letter`, the service expense report on `xp-report` (round 65: with a page foot in its `@page` margin boxes, which Chrome and Edge print) | `xp-` |
| `orientation.css` (own sheet) | GVR / RLV 101 | `o101-` |
| `presentations.css` (own sheet) | The presentation player | `gvp-` |
| `booth.css` (own sheet) | The booth display (About us) | `gvb-` |
| `bingo.css` (own sheet) | GVR / RLV Bingo: the builder and the printable cards (`/games/bingo/`; it prints through an `@page` rule the page adds only while printing — no unnamed `@page` in the file). The `/gvr/` teaser's small card uses utilities only | `bgo-` |
| `games.css` (own sheet, round 40) | The Games hub (`/games/`: the game cards, the tips) and the builder frame every new game shares — the settings column and the sticky preview, chips and segmented controls, the action bar, the white paper sheet (`.gm-sheet`, in inches, white with dark ink in both themes) and the print container (`html[data-print]` shows only `.gm-print`). A game's own entry imports it first ([Games](games.md)) | `gm-` |
| `word-search.css` (own sheet, round 40) | Word Search: the grid, the word list, the answer key (its entry imports `areas/games.css` first) | `wds-` |
| `crossword.css` (own sheet, round 40) | Crossword: the grid, the clues, the word bank, the answer key | `xw-` |
| `missing-titles.css` (own sheet, round 40) | Missing Titles: the covers sheet, the memory cards, the show cards | `mtl-` |
| `prize-wheel.css` (own sheet, round 40) | Prize Wheel: the wheel on screen and in presentation mode, the wheel, pointer and sign on paper | `whl-` |
| `raffle.css` (own sheet, round 40) | Raffle number picker: the setup, the drawing, presentation mode, the results | `rfl-` |
| `access.css` | The "Aa" panel, read aloud, Accessibility | `gvlv-`, `tts-`, `ax-` |
| `pwa.css` | Saved pages & app, Data saver, offline notices | `pwa-` |

---

## 11. Scripts (`src/assets/js`)

Every page loads, in this order (all `defer`): `central-time.js`, `app.js`, `hero-vine.js`, `install-core.js`,
`pwa.js`, then the page's `pageScripts`, then **Alpine** last. So a page script registers its
Alpine components on `alpine:init` and they are ready when Alpine starts. Every script is an extra:
the pages can be read without JavaScript. What the browser gets is a minified copy, made at build time
(7.1, the *JS* row); the files here stay readable, and they are the ones to edit.

| File | Loaded on | What it does |
|---|---|---|
| `central-time.js` | every page | `window.GVTime`: the build's own time-zone module (`eleventy/central-time.js`), copied at build time. Since October 2026 the committee meeting shows at the right time all year on old iPhones too (iOS 15.3 and older used to get a fixed −6 hours, an hour late in summer), and a time on the night the clocks change is right |
| `app.js` | every page | `window.GV` helpers: `GV.url`, `GV.t`, `GV.copy`, `GV.share`, `GV.fmtDate` (its date formats are made once and kept), `GV.relative` (a plain date in browsers without relative dates, iOS 13), `GV.ics`, `GV.nextMeeting`, `GV.meetingLines` (the "Next committee meeting" lines of `/gvr/`, `/about/` and — since round 39 — `/bulletin/` and every event and series page roll on to the next date after a meeting, in the build's own words, offline copies too: `data-date` long / medium / short / weekday, `{date}`, `{time}`, `{timerange}`), `GV.expire` (hides things whose time has passed between builds), `GV.say` (since round 35: writes in the words an element kept in `data-gv-say` just before it shows, 6.6), `GV.prefs` and `GV.tts` (the "Aa" panel and read aloud); the committee pill bar (since round 40, from `committee.js`: the current tab in the bar's middle and its fades — on the Games hub too); the header, menus, theme (a switch reaches the site's other open tabs, and a page brought back with Back, through the `storage` / `pageshow` events — read only, never saved there), language switch. Since October 2026: `GV.ytCaptions()` (while the panel's *Video captions* is On, the captions part of a YouTube address in the page's language, `cc_load_policy=1&cc_lang_pref=…`; a lite-youtube preview gets it just before it plays, the Watch dialog through `media.js`), `GV.siteMedia` (since November 29, 2026: the committee's own videos on About and `/gvr/`, `[data-gv-media]` — the facade's **Play** `[data-gv-media-play]` puts Google Drive's own player in the box, `<iframe src="…/preview?autoplay=1" allow="autoplay; fullscreen" allowfullscreen loading="eager">`, and gives it the focus (its window, once loaded: Tab reaches Drive's controls); one player at a time — another card's goes back to its poster; `.play(button)` / `.stop(box)`); `GV.tts` reads from the first paragraph on the screen (from the top when the page is scrolled less than 48 px; a side column that stays on the screen does not count), at the panel's speed (`RATES`: 0.8 / 1 / 1.2), with `.prev()` / `.next()` (the panel and the bottom bar); it skips chips, except in a list marked `data-tts-read` (the AA offices of the *New to AA?* card); `GV.icsText` adds the one reminder (`GVTime.icsAlarm`) to an "Add to calendar" download; any `[data-share]` button (a story's or a video's **Share** on Read, Published and Watch: `data-share`, `data-share-title`, `data-share-text`) goes through `GV.share`: the phone's share sheet (the title also at the start of its text: apps such as Messages and WhatsApp drop the separate title), else the title, the text and the link copied and "Copied!" |
| `hero-vine.js` | every page with a hero | The live grapevine in the hero (since round 56, December 2026; `hero-canvas.js` before it drew the committee's first animated vines). `main.css` shows the vine as a still picture at once; after the page has loaded this script draws the same vine in its place, moving in the breeze and answering the pointer, a finger, a click, scrolling and the keyboard; now and then a golden leaf falls (12.9 says how to change it). It draws with the graphics card, in a worker of its own (the same file again), so the page stays as quick as without it. The still picture stays, and nothing more is loaded, with less motion, Data saver, high contrast or forced colours, without a graphics card, and on a device that turns out too slow |
| `install-core.js` | every page | Which phone and browser this is, and which install guide fits it |
| `pwa.js` | every page | Registers the service worker, "Save key pages" (it also asks the browser to keep them: persistent storage, 13), the offline notices, updates of the site that ask nothing (13), Data saver; YouTube's privacy-enhanced mode (youtube-nocookie.com) for every video preview, phones included |
| `home.js` | Home | The meeting countdown and the podcast player (`homePlayer`; since October 2026 it shares Listen's saved places on the device, `gv:audio:pos` and `gv:audio:last`: "Played" marks and *Continue listening* with *Resume*) |
| `committee.js` | Meetings, Events (and an event's own page), Photos, Bulletin, Tracker (not Documents since round 41: `library.js` does its filters, preview and `#how-docs`) | Event filters and calendar buttons (an event that ends while the page is open leaves the counts and chips too; since round 35 `fillMenu` writes a menu's full Google / Outlook links and its note as it opens, 6.6), the Drive preview window, photo albums (GLightbox), the meeting countdown on `/meetings/`, the weekly open meetings' next dates |
| `community.js` | What's new, Digest, QR Post, Status, 404 | The What's New timeline ("Today" / "Yesterday") and the room it keeps for its sticky filter bar so keyboard focus never hides under it (`--wn-bar-h`, measured again when the bar, the window or — since October 2026 — a reading setting changes: text size, relaxed spacing, the `gvlv:prefs` event, also from another tab), the digest's ready-to-copy texts, the QR Post kit (since round 55 its *Download PNG* too: the poster of the language picked as a Letter sheet at 300 dpi, 2550 × 3300, drawn from a copy of its preview beside the window), the 404 search box; since October 2026 What's New's *Mark all as read* and *Forget my last visit*, and the time of the visit (`sinceDone`, `watchVisit`: the device keeps one entry, `gv-wn-seen` = `{ upto, last, base }`; a gap of 30 minutes starts a new visit). The line itself is filled in by a small script in `whats-new.njk`, before the feed is drawn |
| `read.js` | Read, Share your story, GVR / RLV corner, About us | Older issues, "days left" countdowns, workshops that hide when over, the GVR first-steps checklist. Since October 2026: the deadlines' *Add to my calendar* menu (one open at a time, Escape closes it, the `.ics` download), the question of the day (`dailyQuestion`, `dailyList`: today's questions by the Central-time day) and *Pass it on* on `/gvr/` (`gvrPass`: copy, share, and print the half-sheet or the handover sheet while `<html>` has `data-print`) |
| `recorder-core.js`, `recorder.js` | Share your story | The story recorder (`#recorder`, at the top of `#record`): the logic (`window.GVRec`: the WAV file, the meter and waveform, the magazines' length rules, `LIMITS` — 8 takes, the stop at 10:00, the sound written every 3 seconds, MP3 at 128 kbps; no time limit on the device —, file names, the e-mail and its links, what a storage error means, which clicks leave the page) / the screen and the sound (the Alpine component `storyRecorder`: the microphone through an AudioWorklet, the MP3 made while recording, the takes in IndexedDB `gvlv-recorder` version 2 — the sound as bytes in `sound`, never Blobs, written while recording, tried again when a write fails, never deleted but by the visitor —, the question before a link leaves a take that isn't saved (also on an iPhone), trims, added files, Share / Download / e-mail). Nothing is uploaded; its words come from the page's `#rec-config` JSON (README → *The story recorder*). Since October 2026: the list *What will you talk about? (optional)* (`#rec-config` → `topics`, from `readRecTopics`; `topicPick`, `pickTopic`, `topicText`, and `go(pub, topic)` for a link with `data-rec-topic`, *Record a story on this topic*; in the core `daysLeft()` counts the days on the device and `fileName(take, ext, topic)` puts the topic in the file's name, kept as it was at the first download), and *Having trouble? Check this device* (`diagnose`, `micState` — it reads the permission, never asks for the microphone —, `storageCheck`, which writes and reads back a few bytes in a database of its own, `gvlv-rec-check`, then deletes it; in the core `REPORT`, the only facts a report may hold, and `report(facts, words)`; its words are `#rec-config` → `"d"`, its address `diag.to` = `site.contact_email`) |
| `shop.js` | Shop, Home | Offer countdowns, the subscription price table; since October 2026 *What it would cost* (the Alpine component `shopCost`; the sums `GV.shopQuote` and `GV.shopQuoteWords`, by the visitor's clock, so the announced price takes over at midnight Central; the information sheet prints while `<html>` has `data-shop-print`) |
| `media.js` | Listen, Watch, Instagram | The audio player, the video window, "Load more". Since October 2026: the 0.75× speed (`RATES`), an episode opened by a shared `?ep=` link (`openLinked`; `held`: nothing is saved until the visitor plays, skips or seeks), the Share buttons (an episode's own `?ep=` address, a video's official YouTube link), and Watch's filters kept in its address (`?lang=es\|en`, `?type=short\|weekly\|podcast`, `?pl=<playlist id>`). Since round 41 Watch (`videoPage`) shows videos and Shorts by default (`DEFAULT_KINDS`): the "Show" chips (`types`, `toggleKind`), Language, Year, Length, Sort, Playlist (on a phone behind *More filters*: `moreOpen`, folded on arrival too; each one that is set a pill beside it, taken off with a tap: `applied`, `drop`) and the search (a kind's own words, `KIND_WORDS`, from a word's start only — "dios" is not found inside "episodios": `found`; the words of its official names, `KIND_NAMES`, only beside one of its chip's — "aa" alone finds no more: `named`; a date written out in either language, its month short too (its everyday words beside it, `DATE_NAMES`), and a season and an episode as whole words, `dated`, `titleDates`, `queryTerms`; "A.A." as "aa": `norm`, Listen's search too); the "Latest video" (`skipId`) is in no list and no count until there is a search (`searching`), which lists it like any other (a full list older than the page gets it: `complete`; a list empty only because it leaves it out says so: `onlyLatest`); `filtering` means "differs from the default" and **Reset filters** (`reset`) goes back to it; every count is of the videos that pass every other filter (`compute`, once per state), the server's until the full list is in; the server's cards stay while it loads only where they already are in the final list (an unbroken run from the first card: `keep`), the grid keeping the room the list will take meanwhile (`holdGrid`, `holdRange`: exactly its cards where the build's counts give them, else the cards it surely has and down to the foot of the screen at most — an empty list's message then keeps that room; *Load more* unseen: `held`), and the browser's grid takes its place in one frame with the scroll anchoring off (no jump; *Load more* hands the keyboard to the first new card: `more`); since round 43 the grid is always full: the columns are counted on an empty grid like the list's (`data-watch-ruler`: `cols`, `fitGrid`, again whenever its one cell's width changes), a page is the most full rows 24 cards fill (`page`, `fullRows`: 24, or 20 in five columns; until *Load more* a resize shows the new columns' page: `fitGrid`), what shows is `shown` with its last row filled up (`limit`; a list of 24 or fewer whole; the card the keyboard is on, or whose video is playing, stays: `cardAt`, for the last four of the 24 `fillRow` fetches the full list for a 25th card), the player's close gives the keyboard back in the grid then shown (`handOver`), *Load more* whose list cannot load leaves the grid as it is and stays to try again (`more`), and until the script runs `areas/media.css` does it for five columns (`data-watch-fill`, `.watch-n`); the address: `?type=` (a comma list, only when not the default), `lang`, `pl` (a link's playlist shows every kind; *All playlists* then goes back to the default kinds: `implied`; kinds chosen beside a playlist are written), `year`, `len`, `sort`, `q` |
| `library.js` | Documents | Search, filters (source, type, format, language, year, panel, Only new, collections) and paging over `/library-index.json` ("Load more" moves keyboard focus to the first new card), the address (`?q`, `src`, `cat`, `fmt`, `lang`, `year`, `panel`, `col`, `new`, `sort`, `view`; the Portfolio's old `#docs-<type>` → `?cat=<type>`), which list is shown (never one older than the page while its own can be had: `load`), the one preview dialog and `#how-docs` |
| `search.js` | Search, Documents | The site search over `/search-index.json` (with the MiniSearch library). Since October 2026: **ñ is its own letter** ("año" no longer finds "anónimo"; "ano" and "vina" still find "año" and "Viña"; since November 2026 the same rule on Published writers, Listen and Watch: `published.js`, `published-archive.js`, `media.js`), and AA's words are matched in the other language too (the `BILINGUAL` list: 57 English–Spanish pairs such as sobriety / sobriedad, meeting / reunión / junta, sponsor / padrino / madrina; edit that list to add terms; matches found only that way are listed after the direct ones). The other language's words are matched **exactly** or in the plural (`-s`, `-es`, `-y` → `-ies`), never by prefix or near spelling (since October 2026: "prison" no longer brought up "Cartel" pages); the words typed keep prefix and light fuzzy matching. To make another form of a word findable across languages, add it to its line (forms added in October 2026: drink, recovered / recover, recuperado / recuperada, testimony, honest / honesto / honesta, enmienda, spiritual / espiritual / spiritually, woman / mujer, joven, anónima, sponsored / sponsorship, bebía / bebido, relapsed / recaía). An episode result opens the site's own player (`/listen/?ep=…`), with a second link, *Episode page*, to the podcast host (`u2`). The *All* view shows the site's pages as four *Jump to a page* links above the list; when more match, *See all N pages* (since November 2026; N is the *Pages* filter's count, sections and month toolkits included) opens that filter |
| `published.js` | Published writers | Filters (who, when, which magazine, search) for the whole page; tells the archive script each choice (`pw:state`, `pw:reset`) |
| `published-archive.js` | Published writers | The Texas writers archive: decades, hometown chips, the rest of Texas from `/published/texas-archive.json`, "Show 40 more" (section 5.5) |
| `monthly.js` | Monthly toolkit, month pages | The poster (download PNG, share, print), "over" dates |
| `report.js` | Monthly toolkit (`#report`) | The district report editor and, since October 2026, the chair's Area report (**For: Area**; `areaSections` joins `#rp-area`'s pieces for the dates; one working report `gv-report:area:work`, the earlier reports *Next report* filed `gv-report:area:done`, the switch `gv-report:mode` — the design: the comment at the top of the Area code; `sevenKind` picks the line on Safari's 7-day rule, the recorder's checks, and `askPersist` asks `navigator.storage.persist()` once the Area report is saved or filed) |
| `orientation.js` | GVR / RLV 101 | Progress, the review questions, printing; since October 2026 the meeting card of the sessions and the slide show's closing slide roll on to the next committee meeting once one is over (`GV.meetingLines`, as `/gvr/` and `/about/` do) |
| `presentations-core.js`, `presentations.js` | GVR / RLV 101 | The presentation player (logic / screen), with the committee meeting's *Agenda & notes* ([Presentations §3.22](presentations.md#322-the-chairs-paperwork-agenda--notes)) |
| `booth-core.js`, `booth.js` | About us | The booth display: the logic (`window.GVB`: which slides may show now, which comes next, in which language and for how long) / the screen (the full-screen show — since November 2026 in a window of its own on a laptop or desktop —, the visitors' bar, Settings, the offline copy) |
| `bingo-core.js`, `bingo.js` | Bingo (`/games/bingo/`) | The bingo cards (logic: `window.GVBingo`, the pool, the seeded draw, the link, the sheet plan / screen: the builder `bingoBuilder`, fitting, printing) — [Bingo cards](bingo.md) |
| `games-core.js`, `games-ui.js` | Every new game's page (round 40: Word Search, Crossword, Missing Titles, Prize Wheel, Raffle) | What the games share: `window.GVGames` (pure: seeded chance, the game code, `letters()`, the paper, the settings link, the fair draw `unbiasedIndex` for the wheel and the raffle — the build runs it too, `eleventy/game-cores.js`) and `window.GVGamesUI` (the browser: storage, *Copy a link*, printing, the live region, reduced motion, the screen wake lock, full screen; since round 43 what every game's sheet shares: the Meetings & contact strip `contactStrip` / `fitInfo` in the box `GVGames.infoBox` reserves — since round 44 on every printed page while `infoAlways()` says the owner requires it (`config/site.yml` `games: contact_optional`; `GVGames.infoAlways` in each game's settings) —, "© 2026 …", the two-line instructions `twoLines`) — [Games](games.md) |
| `word-search-core.js`, `word-search.js` | Word Search | The puzzles' logic (`window.GVWordSearch`: the pool, the seeded grid, the answer key, the room on a sheet; the build runs it too) and the builder (the Alpine component `wordSearchBuilder`: settings, preview, printing) — [Word Search](word-search.md) |
| `crossword-core.js`, `crossword.js` | Crossword | The grids' logic (`window.GVCrossword`: the clue pool, the seeded layout, numbering, the fit on one page — since round 43 with the Meetings & contact strip's place) and the builder (`crosswordBuilder`) — [Crossword](crossword.md) |
| `missing-titles-core.js`, `missing-titles.js` | Missing Titles | The sheets' logic (`window.GVTitles`: which covers, the decoy titles, the pages of each format) and the builder (`titlesBuilder`) — [Missing Titles](missing-titles.md) |
| `prize-wheel-core.js`, `prize-wheel.js` | Prize Wheel | The wheel's logic (`window.GVWheel`: the segments, the labels' fit, the fair spin) and the screen (`prizeWheel`: spinning, presentation mode, the printable wheel, pointer and sign) — [Prize Wheel](prize-wheel.md) |
| `raffle-core.js`, `raffle.js` | Raffle number picker | The drawing's logic (`window.GVRaffle`: the badge ranges, numbers left out, the fair draw without repeats, the results as text or CSV) and the screen (`raffleApp`: the drawing, presentation mode, the history kept in this browser) — [Raffle](raffle.md) |
| `tic-tac-toe-core.js`, `tic-tac-toe.js` | Three on the Vine | The game's logic (`window.GVTicTacToe`: the settings and the link, the boards, moves, Harvest, the question cards and their deck, the computer within a node budget, a series) and the screen (`ticTacToe`: the board with one Tab stop, the question dialog, the computer's turn, the growing vine, presentation mode, the settings) — [Three on the Vine](tic-tac-toe.md) |
| `expenses-core.js`, `expenses-files.js`, `expenses.js` | Tracker | The Tracker (logic / backup files / screen); everything stays in the visitor's browser. `expenses-files.js` (`window.GVF`, since Tracker 1.2.0) writes and reads the `.zip` backups and reads Excel `.xlsx` sheets. The printed service expense report and its graphs (round 65) are made there too: the numbers in `expenses-core.js` (`serviceReport`, `reportFigures`), the sheet in `expenses.js` (`rpView`) and `tracker.njk` (README → *The Tracker*) |

Open-source libraries are copied from `node_modules` to `/assets/vendor/` by `eleventy.config.js`:
Alpine, MiniSearch, GLightbox (Photos), lite-youtube-embed (videos that load nothing until Play),
html-to-image (the Monthly posters and the QR Post poster as a PNG) and wasm-media-encoders (the story recorder's MP3 files: LAME in
WebAssembly, `wasm-media-encoder.min.js` + `lame-mp3.wasm`; MIT, with LAME under the LGPL). The fonts (Inter
and Fraunces) are copied the same way, so no script or font is loaded from another site's servers.

---

## 12. Recipes

Each recipe says which files to edit, what happens, where it shows and what to test. Push and timing
are in section 14.

### 12.1 Change a text (UI words)

All the site's own words are in `src/_i18n/*.json`, one file per area (`common.json` holds the menu,
footer and shared words: `nav.*`, `footer.*`, `site.*`, `comfort.*`…). Every key has an English and a
Spanish text:

```json
"nav.events": { "en": "Events", "es": "Eventos" },
"committee.events.online_on": { "en": "Online on {platform}", "es": "En línea por {platform}" }
```

**Find the key.** On github.com search `"the words" path:src/_i18n`. On your computer:
`git grep -n "Subscribe to calendar" -- src/_i18n`. The first word of a key usually names its file
(`committee.*` → `committee.json`), but not always (`search.page_desc.accessibility` is in
`access.json`): searching is the sure way. To see every place a key is used:
`git grep -n "committee.events.subscribe_btn" -- src eleventy`.

**Examples:**

1. *Change the line under the Events title.* Key `committee.events.hero_sub` in
   `src/_i18n/committee.json`. Keep it under 110 characters in English and 135 in Spanish (the hero
   rule). Shows under the title of `/events/` and `/es/events/`.
2. *Change a text with a placeholder.* `"Online on {platform}"` → `"Join on {platform}"`. Keep
   `{platform}` in **both** languages, spelled the same: the event card fills it in ("Join on Zoom").
   A language whose text has no `{platform}` just leaves the name out; a misspelled one
   (`{platfrom}`) is printed as it is. The same key is used on the home page's event cards,
   `/contribute/` and in the "Add to calendar" text; the QR Post poster has words of its own for our two meetings
   ("Both online on {platform}", `community.share.p_both_online`) and this key when only the committee's is on it.
   > **Note:** this sentence is pinned by tests: `tests/test_events_feeds.py` and
   > `tests/test_recurring_events.py` expect "Online on Zoom" / "En línea por Zoom". Change those
   > words in the tests in the same commit: otherwise **Code check** shows a red ✗, and since October 2026
   > Website update does not publish the change either (it runs the same tests first).
3. *Gold italics in the home title.* `home.hero_title` in `src/_i18n/home.json` is
   `"AA's *meeting in print*, here in Northeast Texas"`. The words between `*stars*` show in gold
   italics on the home page hero (`/` and `/es/`).
4. *Add a new key* (for a new label in a template). Add it once, in the file of its area, with both
   languages, and mind the commas:
   ```json
   "committee.events.cost": { "en": "Cost", "es": "Costo" },
   ```
   and use it in the template: `{{ "committee.events.cost" | t(lang) }}`. A key may exist in only
   **one** file: the files are merged, and a duplicate would silently win.

**What happens:** Website update tests and rebuilds the site in about 5 minutes. A missing key stops the GitHub
build (`Missing i18n key: …`) and the live site keeps the old version.

**Test:** `python -m unittest tests.test_i18n_keys` (no key in two files, both languages present,
the same `{placeholders}` in both). If you edit the "Aa" panel words (`comfort.*`) or the
Accessibility page (`access.*`), also run `tests.test_accessibility`: it checks length limits. A few
tests check exact words (for example `tests/test_bulletin.py` expects the menu names "Bulletin" /
"Boletín" and "QR Post" / "Cartel QR"), so after a word change run them all
(`python -m unittest discover -s tests`) or watch the **Code check**: a failing test names the words it
expected.

> Text that is **not** UI words (a story title, an event, the committee name) lives elsewhere: see
> the table in section 2 and [Translations](translations.md).

### 12.2 Change a colour

**The whole site's colour** (for example La Viña's amber): search `src/assets/css/main.css` for
`--c-lv:`. The token is set in six rules (each rule holds all the tokens together):

| Rule in `main.css` | `--c-lv` today | Used for |
|---|---|---|
| `:root` | `#b8430b` | Light theme |
| `:root[data-theme="dark"]` | `#f59a5b` | Dark theme |
| `:root[data-contrast="high"]` | `#7a2b05` | High contrast, light |
| `:root[data-contrast="high"][data-theme="dark"]` | `#ffb47f` | High contrast, dark |
| `@media print` → `:root[data-theme="dark"]` | `#b8430b` | Printing from dark mode (paper always gets the light value) |
| `@media print` → `:root[data-theme="dark"][data-contrast="high"]` | `#7a2b05` | Printing from dark high contrast |

Change the light value in `:root` **and** in the first print rule, and the others to match. Every
`text-lv`, `bg-lv`, `border-lv`, `btn-lv`, `badge-lv` and `var(--c-lv)` follows. Text must stay
readable: at least 4.5 : 1 against its background (check with any online contrast checker), in light
**and** dark.

**One element's colour:** use another token class in the template (`text-gv` → `text-grape`), or a
rule in the area file with `var(--c-…)`. Never a fixed `#hex` in a template: it would not follow dark
mode.

**Colours that do not follow the tokens** (change them by hand if you change the main blue):

| Where | What |
|---|---|
| `main.css`, "The art" (`--dusk`, `--shade`, `--floor`) | The hero's evening sky, navy → NETA blue, and the darker parts behind the menu and the words |
| `src/assets/img/hero/` | The hero's grapevine has its colours in its pictures: make them again (12.9). The colours of the live one's small lights: `HUES` in `hero-vine.js` |
| `main.css`, `@utility btn-light` | The hero button's text colour `#07457c` |
| `base.njk` (`<meta name="theme-color">`) and `pwa.js` | The phone's address-bar colour (`#07457c` / `#121019`) |
| `manifest.11ty.js` (`theme_color`, `background_color`) | The installed app's colours |
| The redirect stubs (`*-redirect.njk`, `meeting.njk`, `monthly-past.njk`) | Their own small inline style |
| `areas/monthly.css`, `areas/presentations.css` | The poster and the slides use fixed, print- and projector-safe colours on purpose |
| `areas/bingo.css` (the card), `gvr.njk` (`#bingo`'s small card) | A bingo card is paper: white with dark ink in both themes, fixed colours on purpose |
| `areas/home.css` | The meeting card and the service band are always dark (fixed white on navy) |
| `areas/community.css` (`@media print`) | The digest and the QR Post print with their own colours (since round 47 the digest prints as a two-column newspaper on Letter or A4, its pointer rows, QR code and notice the columns' last pieces — one column at 150 % text — "Digest print" in the file says what prints and how its columns and pages break) |

### 12.3 Add, move or rename a menu item

All menus come from `src/_data/nav.js` (section 6.2).

- **Rename** a menu item: change its text, not its key. "Events" is `nav.events` in
  `src/_i18n/common.json`.
- **Reorder:** move the line inside its list. The header, the phone menu and the footer follow.
- **Move Instagram into the top menu** (example): cut its line from `footer`, paste it into
  `primary` after Watch, and drop `group`:
  ```js
  { key: "nav.watch", url: "/watch/", icon: "circle-play", page: "watch" },
  { key: "nav.instagram", url: "/instagram/", page: "instagram", icon: "instagram" },
  ```
  Result: Instagram appears in the header (from 1280 px), the phone menu's top list and the footer's
  "Explore" column, and leaves "Stay updated" and "More".
  > **Note:** two tests pin today's footer: `tests/test_bulletin.py` and `tests/test_pwa_install.py`
  > expect "Stay updated" to hold exactly Instagram, then QR Post (search both files for
  > `group: "stay"`). Change that list in both tests in the same commit, or **Code check** shows a red
  > ✗ and Website update does not publish the change.
- **Add a page to a dropdown:** give it a `descKey` (required, see 6.2), and add both strings to
  `common.json`.

Other menu facts the tests check: the names "Bulletin" / "Boletín" and "QR Post" / "Cartel QR"
(`tests/test_bulletin.py`), and the Tracker staying under Committee, after the Bulletin
(`tests/test_expenses_page.py`).

**Test:** `python -m unittest tests.test_header_footer tests.test_i18n_keys tests.test_bulletin tests.test_pwa_install tests.test_expenses_page`
(or simply `python -m unittest discover -s tests`), then look at a phone width and at 1280 px.

### 12.4 Add a new page, end to end

Worked example: a "Questions" page at `/faq/` (Spanish `/es/faq/`).

1. **The template.** Create `src/pages/faq.njk` (the file name is free; the address comes from
   `permalink`):
   ```njk
   ---
   pagination: { data: languages, size: 1, alias: lang }
   permalink: "{{ '/' if lang == 'en' else '/es/' }}faq/index.html"
   layout: layouts/base.njk
   pageKey: faq
   titleKey: nav.faq
   descKey: faq.meta_desc
   pageScripts: ["/assets/js/faq.js"]
   ---
   {% import "macros/ui.njk" as ui with context %}
   {% call ui.pageHero(lang, "nav.faq" | t(lang), "faq.hero_sub" | t(lang), "circle-help", "faq.eyebrow" | t(lang)) %}
     <div class="hero-actions">
       <a class="btn-light" href="#questions">{% icon "list", "size-4" %} {{ "faq.jump" | t(lang) }}</a>
     </div>
   {% endcall %}

   <section id="questions" class="container-page page-start" aria-labelledby="faq-title">
     {{ ui.sectionHead("faq.title" | t(lang), "faq.sub" | t(lang), "", "", "circle-help", { eyebrow: "faq.eyebrow" | t(lang), id: "faq-title", lang: lang }) }}
     <div class="card card-pad faq-list" x-data="faqList">
       <details class="faq-item">
         <summary>{{ "faq.q_meeting" | t(lang) }}</summary>
         <p>{{ "faq.a_meeting" | t(lang) }} <a class="link" href="{{ '/meetings/' | lurl(lang) }}">{{ "nav.meetings" | t(lang) }}</a></p>
       </details>
     </div>
   </section>
   ```
   Rules: start with `ui.pageHero`, then exactly one `page-start` or `page-overlap` block; every
   section opens with `ui.sectionHead` (always pass `lang`); site links with `| lurl(lang)`, never
   `| url`; text from data with `| tx("title", lang)`; links from data with `| extUrl`.
2. **The menu.** In `src/_data/nav.js`, under "Get involved" (a dropdown child needs `descKey`):
   ```js
   { key: "nav.faq", url: "/faq/", icon: "circle-help", page: "faq", descKey: "nav.faq_desc" },
   ```
   This one line puts the page in the header, the phone menu, the footer **and** the site search.
   `page` must equal `pageKey`. (A Committee page also needs an entry in the `pages` list of the
   `committeeNav` shortcode in `eleventy/filters/committee.js`, a `committee.subnav.faq` string and
   `{% committeeNav lang, "faq", db %}` under its hero.)
3. **The words, in both languages.** In `src/_i18n/common.json`:
   ```json
   "nav.faq": { "en": "Questions", "es": "Preguntas" },
   "nav.faq_desc": { "en": "Short answers about our service", "es": "Respuestas breves sobre nuestro servicio" },
   ```
   and a new file `src/_i18n/faq.json` (any new `.json` file there is read by itself):
   ```json
   {
     "faq.meta_desc": { "en": "Short answers to common questions about the NETA 65 Grapevine / La Viña committee.", "es": "Respuestas breves a preguntas frecuentes sobre el comité de Grapevine / La Viña de NETA 65." },
     "faq.eyebrow": { "en": "Get involved · Questions", "es": "Participa · Preguntas" },
     "faq.hero_sub": { "en": "Short answers about meetings, magazines and service.", "es": "Respuestas breves sobre reuniones, revistas y servicio." },
     "faq.jump": { "en": "See the questions", "es": "Ver las preguntas" },
     "faq.title": { "en": "Frequent questions", "es": "Preguntas frecuentes" },
     "faq.sub": { "en": "Tap a question to open it.", "es": "Toca una pregunta para abrirla." },
     "faq.q_meeting": { "en": "When does the committee meet?", "es": "¿Cuándo se reúne el comité?" },
     "faq.a_meeting": { "en": "Once a month on Google Meet. Everyone is welcome.", "es": "Una vez al mes por Google Meet. Todos son bienvenidos." }
   }
   ```
   Optional extra search words: `"search.kw.faq": { "en": "faq questions help", "es": "preguntas ayuda" }`
   next to the other `search.kw.*` keys in `src/_i18n/library.json`. And the page's name in full for the browser tab, search
   results and link previews, in `src/_i18n/headtitle.json` (6.1):
   `"headtitle.nav.faq": { "en": "Questions about our committee", "es": "Preguntas sobre nuestro comité" }`.
4. **Styles, only for what utilities cannot do.** Create `src/assets/css/areas/faq.css` with the
   prefix `faq-` and tokens only:
   ```css
   /* Area styles: FAQ (/faq/). Prefix "faq-". Tokens only, so dark mode works. */
   .faq-item { border-bottom: 1px solid var(--c-line); padding-block: 0.75rem; }
   .faq-item > summary { cursor: pointer; font-weight: 600; color: var(--c-ink); min-height: 2.75rem; }
   ```
   and add one line at the end of `src/assets/css/main.css`, after the other area imports:
   `@import "./areas/faq.css";` (A big area only one page uses can have a stylesheet of its own instead:
   section 10.4.)
5. **A script (optional).** Create `src/assets/js/faq.js` (copied by itself) and list it in
   `pageScripts` (done in step 1). Register Alpine components on `alpine:init`, as the other page
   scripts do:
   ```js
   /* /faq/ — open one question at a time. Loaded before Alpine (defer). */
   (function () {
     "use strict";
     document.addEventListener("alpine:init", function () {
       window.Alpine.data("faqList", function () {
         return {
           init: function () {
             var items = this.$el.querySelectorAll("details");
             items.forEach(function (d) {
               d.addEventListener("toggle", function () {
                 if (d.open) items.forEach(function (o) { if (o !== d) o.open = false; });
               });
             });
           },
         };
       });
     });
   })();
   ```
   Use `GV.url("/path")` for any site address in a script.
6. **Sitemap: nothing to do.** Every page is added by itself, in both languages. Add `"/faq/"` to
   `REQUIRED` in `src/pages/sitemap.11ty.js` only if you want a warning when it goes missing. The `[seo]` check
   (7.4) then wants it to have a title and a description (`titleKey`, `descKey`: 70–160 characters in each
   language), a title and a description no other page of its language has, and a link from some other page. No page is
   kept out of search results (since round 43 a `noindex` anywhere is an `[seo]` warning): `sitemap: false` on an
   ordinary page gives "[seo] /faq/: its own canonical, but not in the sitemap". A text in it that changes by itself every day needs `data-lastmod="skip"` (6.6).
7. **Search: nothing to do** (step 2 did it). A page that is **not** in `nav.js` is not found by the
   site search unless you add it in `searchIndex` in `eleventy/filters/library.js` (search for
   `site pages (always present`).
8. **Offline and app (optional):** recipe [12.8](#128-save-a-page-for-offline-use-or-add-an-app-shortcut).
9. **Check on your computer:** `npx @11ty/eleventy --serve`, open <http://localhost:8080/faq/> and
   <http://localhost:8080/es/faq/>, try dark mode, a phone width and larger text (the "Aa" panel).
   Then `$env:I18N_STRICT = "1"; npx @11ty/eleventy` (no missing keys) and
   `python -m unittest discover -s tests`.
10. **Publish:** commit and push to `main`. About 5 minutes later (the tests run first) the page is live at
    <https://grapevine.neta65.org/faq/> and <https://grapevine.neta65.org/es/faq/>.

### 12.5 Rename a page and keep the old address working

Example: you move `/faq/` to `/questions/`.

1. In `src/pages/faq.njk` change `permalink` to `…questions/index.html`. In `nav.js` change
   `url: "/questions/"`. If you added `"faq/"` to the offline save list or an app shortcut
   (recipe 12.8), change it there too.
2. Copy `src/pages/announcements-redirect.njk` to `src/pages/faq-redirect.njk` and change four things:
   the `permalink` (the **old** address, `…faq/index.html`), the `target`
   (`{%- set target = "/questions/" | lurl(lang) -%}`), `headTitle` and `headDesc` (the NEW page's own `titleKey` and
   `descKey`: what a shared old link shows) and the texts ("moved" keys).
3. Result: `/faq/#anything` and `/es/faq/` send visitors to `/questions/#anything` and
   `/es/questions/`, keeping the `#anchor` and `?query`. The stub names the new page as its canonical, and is out of the
   sitemap and of the search. QR codes and links printed with the old address keep working.
4. Only when the **new** address was a stub before — to this very page (you move a page back): copy
   `portfolio-redirect.njk` instead, whose `partials/forward-fresh.njk` drops the old stub a visitor's device may still
   hold (section 5.3).

### 12.6 Read a new setting from `config/site.yml`

- **Under `site:`** a new key is available at once. Add `faq_intro: "…"` under `site:` and write
  `{{ site.faq_intro }}` in a template (for two languages add `faq_intro_es` and use
  `{{ site | pick(lang, "faq_intro") }}`).
- **A new top-level section** needs one line in `src/_data/site.js`. Example, a section
  `faq:` in `config/site.yml`:
  ```yaml
  faq:
    show_zoom_help: true
  ```
  In `src/_data/site.js`, inside the returned object, next to `digest: cfg.digest || {},` add:
  ```js
      faq: cfg.faq || {},
  ```
  Now `{% if site.faq.show_zoom_help %}…{% endif %}` works. Without that line `site.faq` is empty and
  nothing shows (no error).

A settings change rebuilds the site like a template change. See [Settings](settings.md) for every
section that exists today.

### 12.7 Change a number or a rule on a page

Example: the home page shows the three newest stories of each magazine. To show four:

1. Open `src/pages/index.njk` and search for the section's heading id `mag-title`.
2. Just above it, find `homeLatestIssue("gv", 3, …)` and `homeLatestIssue("lv", 3, …)` and change both `3`s to `4`.

**Where it shows:** the "The latest from Grapevine & La Viña" section of `/` and `/es/`. The same approach works for
every home section (section 5.2): find the heading id, then the filter call and its number, for example
`homeEvents(meeting.next, 3, …)` (upcoming events). Since November 2026 (a UX review) the home page is kept short on
purpose — check a phone width and a wide screen after the change: the grids are designed for these counts.

### 12.8 Save a page for offline use, or add an app shortcut

- **"Save key pages for offline"** (the button on `/offline/` and in the "Aa" panel) keeps the pages
  listed in `const save = [` in `src/pages/sw.11ty.js`: today the home page, `meetings/`, `monthly/`, this month's page,
  `contribute/`, `shop/`, `published/`, then `accessibility/`, `orientation/` (with every session), `tracker/` and
  (since round 40) the games played at a table, `games/prize-wheel/` and `games/raffle/` (and, since round 52,
  `games/tic-tac-toe/`).
  The data files in `files` are kept too: every presentation and, with `published/`, both
  `published/texas-archive.json` files.
  To add `/faq/`, add `"faq/"` to that list. Write the English path only: the worker adds `es/` for
  Spanish visitors. Keep the existing entries (`tests/test_pwa.py` checks some of them).
- **An app shortcut** (long-press on the installed app's icon): add one line to the `shortcuts:`
  list in `src/pages/manifest.11ty.js`, after the three that are there:
  ```js
  { name: t("nav.faq"), url: `${home}faq/` },
  ```
  Shortcuts should also be in the save list, so they open without a signal.
  > **Note:** the install steps on `/offline/` name the three shortcuts in one sentence ("On Android,
  > touch and hold the icon to go straight to {a}, {b} or {c}.": the key `pwa.app.more_shortcuts` in
  > `src/_i18n/pwa.json`, filled in `src/pages/offline.njk`), and `tests/test_pwa_install.py` checks
  > that this sentence and the manifest name exactly the same three pages (search it for
  > `more_shortcuts` and for `"orientation/")`). A fourth shortcut therefore also needs that sentence
  > (both languages), its line in `offline.njk` and those two checks updated in the same commit, or
  > **Code check** shows a red ✗. Swapping one of the three for another page needs the same edits.

**Test:** `python -m unittest tests.test_pwa tests.test_pwa_worker tests.test_pwa_install`.

### 12.9 Change the share picture, the hero picture, the app icons or the favicon

- **Share picture** (what WhatsApp or Facebook show for a link): `src/assets/img/og-default.png`
  (English) and `og-default-es.png` (Spanish), 1200 × 630 pixels. After replacing them, raise the `?v` number
  (now 3: since round 35 the cards show grapevine.neta65.org) in the one place it is written since round 43,
  `shareCard` in `eleventy.config.js` (the pages' share picture, the redirect stubs' and the picture search engines get
  for the committee's own events without a flyer) — then the tests that pin it (search `tests/` for `og-default`: `test_seo_head`, `test_site_links`,
  `test_seo_events`, `test_poster_share`; `test_r35_head` also checks 1200 × 630, at most 300 KB and 8-bit RGB).
  Apps keep old previews until the address changes. A JPEG instead of a PNG:
  also change `type: "image/png"` (on the same line in `base.njk`) and the `<meta property="og:image:type"
  content="image/png">` line under it. Use no faces and no full names (section 18).
  The brand kit (on the owner's computer only, never in the repository) has no maker for these two cards (its
  `build_social.py` makes only the events' link previews): in
  round 35 only their address line was redrawn (Inter 22 px, weight 600, white at about 78% opacity) and they were
  saved as truecolor PNGs, compressed without loss (zopfli) to 261,441 and 262,831 bytes. Don't save them with a
  256-colour palette: it speckles the glow next to the grapes.
- **One page's own share picture:** give the page `ogImage` in its front matter (6.1), for example
  `ogImage: { src: "/assets/img/my-picture.png", width: 1200, height: 630, alt: "…" }`. Write the path with its
  leading `/` and without `/aagrapevine/`. Each event already has its own: its
  own page (`/events/<card>/`, section 5.4) shows its flyer. Never a magazine cover or other material the committee does not
  own ([NOTICE](../NOTICE)).
- **The hero picture** (since round 56, December 2026: a grapevine at dusk): two vines, `wide` (from 1024 px) and `phone`
  (narrower), each twice in `src/assets/img/hero/`: as a still picture (`vine-wide`, `vine-phone`) and in parts for the live
  one (`live-wide`, `live-phone`, with a `.json` that says where each part and every grape goes). All are `.avif` with a
  `.webp` for older browsers. The page shows the still picture at once (19 to 80 KB) and then, once it has loaded, the live
  one in its place (35 to 120 KB more, not for visitors who asked for less motion, 11). None is loaded with Data saver on,
  on paper or with forced colours. Offline the picture stays: it is on the device from the first visit on (`register()` in
  `pwa.js`), and the live one's parts from the page after it.
  - **The picture itself** is made from scratch — no photo, nothing to license — by `scripts/dev/hero_art/`: its
    [README](../scripts/dev/hero_art/README.md) says how to change it and make all the files again with one command
    (Blender 4.5, free). The two of a vine must come from the same build, or it jumps when the live one takes over.
  - **Where the grapes hang** on a phone is `--corner-w` in `main.css` ("The art"), the width of the picture: 133 % of the
    screen's, so the bunch is a third of the screen wide, but never wider than `--corner-most` (there too: smaller on an
    event's own page, and between a phone's width and a tablet's, where the buttons would stand far below the words). The
    hero's words flow round it, the buttons stand under it.
    From 1024 px on it is `--vine`: right after the words at every width. A page whose title is longer than the others'
    needs a `--vine` of its own there, as the crossword has. Home has one because its two cards are taller than other
    pages': up to 1920 px its title and lead take two lines each, so the bunch hangs free between the words and the cards.
    An event's own page has the same vine, smaller: its hero is as low as its words, and these end 40rem after the margin
    (`.evp-hero`, there and in `areas/committee.css`).
    `base.njk` asks for the still picture early (the first script in the `<head>`): keep the names and the steps — 64rem;
    with 130 or 150 % text 90rem, on Home 120rem — the same in both. The live vine reads its place from the CSS (`--scene`, `--art-at`): nothing to change for it.
  - **How it moves** is `SCENES` at the top of `src/assets/js/hero-vine.js`: how far each part follows the pointer, how the
    bunches swing, how many fireflies there are, where the small coloured lights in the leaves hang, and `string`: the garlands of
    coloured lights that go on to the left edge (on a phone one under the menu and one over the panel); a page without
    room for a whole garland under its words, such as Watch on a computer, has none. `falls` lists the places where a golden
    leaf comes loose, `leaf` how often: one every 16 to 30 seconds, on a phone every 8 to 15, and one with a click or a tap
    (a `1` after a place: it falls in front of the big bunch). Without open sky it falls behind the card, and where it could
    hardly be seen at all, none does. On a phone it sinks on behind the words, faint (`dim`).
    Lights, their wire and the fireflies (on the wide vine the leaf too) find the words by themselves and stay away from them. To have no live vine at all, take
    its one line out of `base.njk`: the still picture then stays on every page.
  - **Another picture instead:** replace the four `vine-*` files under the same names and sizes, and take that line out.
    Keep the left side dark and quiet: words stand there. Then give the pictures new addresses, or visitors who had the old
    ones keep them: a new `?v=…` after their names in `main.css`, and the same in `base.njk` (the test below names it).
  - **Tests:** `tests/test_r56_hero.py` (the files, their weight, the rules) and, in a real browser,
    `tests/browser/test_r56_hero.py` (one picture per page, no word on the grapes, contrast on the real pixels) and
    `tests/browser/test_r56_live.py` (it moves, it answers, and it stays still for whoever asked for that).
- **App icons and favicons** (since round 37 the grape icon everywhere but the header): made by
  `scripts/dev/make_app_icons.py` — `python -m scripts.dev.make_app_icons` draws both sets, `… favicons` the favicons
  only, `… app` the app icons only (`app-icon-*.png`, `apple-touch-icon-180.png`). The favicons are
  `src/assets/img/favicon.ico` (16, 32 and 48 px), `favicon.svg` and `favicon-32/48/96.png`; at 16 px (the ICO's
  smallest picture, and the SVG) they use a bolder six-grape mark. `partials/icon-links.njk` names them in every
  head, with no `?v=`. They live under `src/assets/`, so a new drawing changes `build.version` and the service
  worker's shell picks it up. After drawing, run a whole build (or restart `npm start`), not an `--incremental`
  preview: only a whole build refreshes the root copies (`/favicon.ico`, `/favicon.svg`, `/apple-touch-icon*.png`;
  the same note is in `eleventy.config.js`). Tests: `tests/test_pwa.py` (the app icons' sizes and safe areas) and
  `tests/test_r37_icons.py` (16 tests: the favicons, the links, the root copies, OpenSearch, RSS, the digest tile,
  the version). The NETA 65 logo (`logo-wide.png`) is for the header bar and the print wordmarks only (the digest,
  the share posters, the monthly poster); `logo-180x180.png` stays for e-mails already sent. Google shows a site's
  favicon from its home page's `rel=icon` (a multiple of 48 px at a stable address, never the SVG), and takes days
  to weeks to show a new one (README → "Search engines", step F).

### 12.10 Add an icon

Use any icon name from lucide.dev: `{% icon "calendar-days", "size-5" %}`. For your own drawing, save
it as `src/_includes/icons/<name>.svg` in the same style as `grapes.svg` (a 24 × 24 `viewBox`,
`fill="none"`, `stroke="currentColor"`). Your file wins over a Lucide icon of the same name. A name is
lower-case letters, digits and dashes. A misspelled name prints nothing and the build log says
`[icon] missing icon: <name>`. The same happens with an icon that is newer than the copy of Lucide the site
installs: the names that work are the file names in `node_modules/lucide-static/icons/` after `npm ci`.
Nothing else to do: the page's sprite (6.5) picks the icon up by itself. Never give an element of your own an id
that starts with `i-`: those are the sprite's.

### 12.11 Make the site search find a section of a page

Since round 37 the search lists the main sections of the long pages (the booth display, the committee's history,
the kits, the FAQ …). To add one:

1. Add a line to `eleventy/search-sections.js`: its `id`, the `page`, the heading's `anchor` (its `id` on the page),
   the key of its title (`title`), an optional key of a line under it (`sub`), the key of its extra search words
   (`x`) and its `icon`. A section the page shows only with data gets `shown(ctx)` (ctx is `{orientation,
   history, mail, groupMail, links}`, made in `eleventy/filters/library.js`: today the history, which needs
   `config/history.yml` milestones; the Bulletin's *The Area's e-mails*, which needs an e-mail, its sign-up button or
   its archive link, and *The committee's e-mails* (round 64), which needs an e-mail or the group's address; and since round 51 Stay updated's groups to join and Listen's Grapevine Read Aloud note, which
   need their `config/site.yml` links — `links.google_group` or `lv_whatsapp`, `links.gv_read_aloud`).
2. Add the `search.sec.<id>.x` key, in both languages, to `src/_i18n/library.json`: the words people may type.
3. A new icon: add it to `search.njk`'s `ss-icons`.
4. Run `python -m unittest tests.test_r37_search`: `TheSectionsOnThePages` checks every line against the built
   heading. A renamed heading becomes a `[search]` build warning (7.4).

Other things the search finds, and how it ranks them, are in `searchIndex` (`eleventy/filters/library.js`) and
`kit.siteIndex` (`src/assets/js/search.js`: the fields, their weights, `numberForms` — "assemblies" finds
"assembly", -ies ↔ -y and -ces ↔ -z —, the words of both languages, `BILINGUAL`, and the ranking: a past or
cancelled event, or a past event's flyer, ×0.6; a year of covers and (since round 37's fixes) a story of the
writers archive ×0.7 (`lw`); a flyer ×0.5 on any word but "flyer(s)", "volante(s)", "folleto(s)"; since round 37's
fixes an event still to come ×10 when the word is a month or a day of the month (`DATE_TERM`, `DATE_RANK`:
"december", "dic", "19" — "march" lists the Spring Assembly first, "dec 12" both December 12 events) and an entry
that is the place to go itself ×1.8 (`pr`, `PRIME_RANK`: the weekly open meetings' section of `/meetings/`, above
the many recordings that share its words). An entry the search should find on a word it does not show goes in its
`x` (every event carries "event" / "evento", an upcoming one "upcoming" / "próximos"; the shop "shop store
tienda").

---

## 13. The installable app and offline use, in short

The site can be installed on a phone like an app, and it keeps working with a weak signal.

- **The manifest** (`/manifest.webmanifest`, `/es/manifest.webmanifest`, made by
  `src/pages/manifest.11ty.js`): name "Grapevine / La Viña — NETA 65", short name "GV/LV 65", icons,
  colours, three shortcuts (Meetings, Monthly toolkit, GVR / RLV 101).
- **The service worker** (`/sw.js`): `src/pages/sw.11ty.js` writes `const CONFIG = { version, base,
  shell, required, offline, save, files, … }` above the logic in `src/_includes/pwa/sw-core.js`.
  `pwa.js` registers it for the whole site.
- **What it does:** pages come from the network first (a saved copy only when offline, on a server
  error or after 4 seconds; the last 80 pages are kept). A kept redirect stub answers like any page, so an old link
  works offline — but never when the kept stubs lead round in a circle (an address that turned around, section 5.3): the
  circle's oldest copy goes and the page, or the offline page, answers (`keptCopy`; a new version takes such circles
  apart as the first thing it does when it installs, `dropCircles`, because an older worker may still be answering). The
  JSON indexes come from the network first too, their kept copy after 6 seconds or offline (`networkFirst`): one copy of
  each address, kept without its `?query` — the writers archive's too, although its page asks for it with a `?v=`. The
  one exception (`BY_VERSION`) is the Documents page's list, asked for by its version (`?v=`): after 6 seconds only a
  copy of that very version answers; another version's only when the network fails, and it goes when the new one is
  kept, so versions never pile up. CSS, scripts, fonts and pictures come from
  the browser's copy and refresh in the background (since October 2026 also `.wasm`: the story recorder's MP3
  encoder, so it works offline once it has been fetched); files with `?v=` never change under the same
  address. It never stores other sites, feeds or any `.ics` calendar file — except, since October 2026, a month
  page's own calendar file (`/monthly/YYYY-MM/….ics`), which is kept with that page when the page is saved for
  offline use (`keepCalendars`; network first, that copy offline: `calendarFile`), so "Add <month>'s dates to my
  calendar" works offline; a month not saved, the weekly files, `/events.ics` and (since October 2026) the story
  deadlines calendar `/deadlines.ics` stay network only. The worker's
  "this month" is the month in `site.timezone` (`CONFIG.tz`). On activation a new version copies the old app shell's
  and static cache's stylesheets into its own static cache (`carryFiles`, nothing downloaded, within the 120-file
  static limit, at most 3 copies of one file: `CARRY_COPIES`), so a page opened online but not saved keeps its own
  version's `main.css` and area stylesheet (`home.css`, `monthly.css`, `booth.css` …) offline after an update —
  since November 2026 a newer `main.css` is no stand-in, as Home, the Documents page (with Search) and Published writers have sheets of
  their own (`home.css` is in the app shell too, optional: Home is the app's start page). Since round 38b its scripts
  go along too (`app.js`, `committee.js`, `monthly.js`, `library.js` …: before, Events, Meetings and Photos kept from
  before an update opened offline without their filters and lightbox): a script goes on when its version (`?v=`) is
  one a page kept still asks for — each kept copy names it in a header, `x-gvlv-version` (`stamp`), so only the
  copies' headers are read and activation stays quick —, or the old cache's own version (also for pages kept before
  round 38b, whose copies name none: one update), or the new version's (fetched while it waited). A version's scripts
  stop going on once no page kept asks for them, so they never pile up. A kept page can also get a file from the saved
  pages' copies (Events kept beside Meetings saved share `committee.js`): when the saved pages are saved again under a
  new version, `pruneSavedAssets` moves such an old `?v=` file into the static cache instead of deleting it, as long
  as a kept copy names its version, so the old Events still runs its own `committee.js` offline. Also carried: the
  story recorder's MP3 encoder and the Monthly poster's picture maker (`CARRY_TOO`: vendor files a script fetches on
  first use, named in no `<script>` or `<link>` of a page), so takes still become MP3s and posters still download
  offline after an update. The encoder's two files carry the page's `?v=` (the recorder settings in `story-recorder.njk`), so a carried
  copy only answers its own version's page — an old /contribute/ opened offline. The picture maker has no `?v=`
  (`monthly.js` loads `assets/vendor/html-to-image.js` as it is), so a new version's month pages get the carried copy
  online too until the worker's background refresh replaces it (once the copy is 6 hours old, so usually from its
  first use on): after an update of `html-to-image`, the first poster may still use the old copy of the library.
  Since round 39 a month page also **names** its picture maker on the Download button (`data-sw-keep`): "Save key
  pages" keeps it with the page (`laterUrls`, in `gvlv-saved-assets-v1`, pruned with the page), so a month page saved
  but never used for a picture online still downloads its poster offline. The poster's *Download PNG* on `/share/`
  does the same (round 55, `community.js`, same library, same messages in its own words: `community.share.png_*`).
  When the picture maker can't be fetched,
  or the device is offline, the button's message says the image needs an internet connection the first time
  (`monthly.failed_offline`), not that the browser can't make it.
- **Saved pages stay fresh and kept** (since October 2026). "Save key pages" asks the browser to keep the site's
  storage (`navigator.storage.persist()`); the result line then adds "This browser will keep them until you remove
  them." or "This browser may still remove them when the device is short of space.", followed by what helps on that
  device (`pwa.js` `keepNote`, with `install-core.js`): on iPhone, iPad and Safari on a Mac "On this device an
  installed app keeps its own copy: install the site as an app, then open it and save the pages there to keep
  them."; elsewhere "Installing the site as an app and saving them again from the app helps keep them."; inside the
  installed app, and where the site cannot be installed (`canInstall` false), nothing more (nothing at all in
  browsers without that question). And when a page opens online, saved pages not opened for 7 days are fetched
  again in the background (`refreshSaved` in `sw-core.js`): one at a time, each with its styles and scripts within
  8 seconds (`SETTLE_TIMEOUT`), at most every 6 hours; the first failure ends the round, and a page that is gone
  (404) keeps its saved copy. The round starts only once the opened page tells the worker that Data saver is off
  (`pwa.js` sends it with `HOW_SERVED`: the visitor's Aa choice, else the browser's Save-Data or a 2G connection; a
  page that cannot say leaves it to the worker's own `dataSaver()` check), never while "Save key pages" or the
  booth's `BOOTH_SAVE` runs (`holdRounds`: a save stops a running round, and none starts during it), and it never
  puts back a page that was removed meanwhile.
- **Updates:** the worker's version is `build.version`, a fingerprint of the code. A code change makes
  a new version: it installs in the background and takes over by itself (`self.skipWaiting()` in `sw-core.js`'s
  `install`); nobody is asked or told. (Until December 28, 2026 an "Updated — Reload" notice asked for a tap after every
  code change.) The browser lets the old worker finish what it is doing first ("Save key pages", the booth's save). An open
  tab whose page is not kept yet (a first visit's) is downloaded for offline use after the change-over, in the
  background, within 8 seconds (`keepOpenTabs`). No open page is ever loaded again because of an update, not even out of
  sight (it would stop a podcast, lose the place on a long page, or end a story-recorder take): the next page opened is
  the new version's. With two updates close together, the one that takes over leaves the files of the newer one, still
  installing, alone. A content, settings or string change makes no new version (pages are fetched fresh anyway).
- **The booth display's own offline copy:** started with internet, the booth asks the worker (`BOOTH_SAVE`) to
  save both About pages, `/about/booth.json` and the files its slides use (the photos and videos under
  `/about/booth/media/`) in the cache `gvlv-booth-v1`. A new worker version keeps that cache and never trims it:
  only the booth's own list removes files (a new show, or "Remove the offline copy" in the player's Settings →
  Offline). The worker answers `/about/booth.json` network first (after 6 seconds, the saved copy) and the media
  from the saved copy first, byte ranges too, so a video plays and seeks offline (`CONFIG.booth` in `sw.11ty.js`;
  `boothMedia`, `boothJson` and the `BOOTH_SAVE` / `BOOTH_STATUS` / `BOOTH_CLEAR` messages in `sw-core.js`).
  "Save key pages for offline" does not make this copy. More: [Booth display](booth.md).
- **Where visitors control it:** the "Aa" panel (install, save pages, Data saver) and
  `/offline/` ("Saved pages & app", with install steps for iPhone, Android and computers).

---

## 14. What happens after you push

A commit to `main` (on github.com or `git push`) starts the workflows by itself:

| You changed | Workflows that start | What they do |
|---|---|---|
| Templates, CSS, JS, strings or data files in `src/`, `eleventy/`, `eleventy.config.js`, `package.json` / `package-lock.json`, `data/geo/texas_places.json` | **Code check (tests and test build)** and **Website update** | Code check: a test build exactly like GitHub Pages (`I18N_STRICT=1`) but stricter (`STRICT_BUILD=1`: a build warning fails it, 7.4), the browser checks on that build, and every Python test; nothing is published. Website update: a quick content sync (Google Drive, the bulletin, podcasts, the writers archive files, the daily quote — plus any source only the full update reads whose own setting the push changed), then the build and, at the same time, the tests of the code (all but those that judge the day's data, the committee's files or the documentation); it publishes only when both worked ([Automation and troubleshooting §4.8](automation-and-troubleshooting.md#48-the-tests-before-publishing)). |
| `config/`, `content/`, `data/translations/overrides.yml` or `glossary.yml` (the committee's files) | both | the same, but Website update does not run the tests again (the committee's files are not part of the code's fingerprint): a slip there turns only the Code check red, and the site is published without what it could not read |
| Only `tests/` | both (since October 2026) | Website update tests the code and publishes: a fix made only in a test goes live at once |
| Only Markdown documentation outside `src/` and `content/` (including this `how-to/` folder), or `docs/` | none | |

- **How long:** the site is live **about 5 minutes** after a push of code (about 3 for the committee's files;
  watch the run in the **Actions** tab). A page may take up to about 10 more minutes to show the change
  everywhere. The Code check takes about 45–60 minutes.
- **If the build or a test of the code fails,** GitHub Pages keeps the previous site. Nothing half-built or
  untested goes live.
- **The daily runs** (the nightly full update, the midday and evening refreshes and the Morning check's morning
  refresh) also rebuild the site with the newest code. GitHub's schedules are set 4 hours early on
  purpose, because GitHub starts them late; see
  [Automation and troubleshooting](automation-and-troubleshooting.md).
- **Visitors' copies:** a code change (templates, `src/assets`, `eleventy/`, `eleventy.config.js`,
  `package-lock.json`) gives the CSS and JS a new `?v=` and the service worker a new version, so
  returning visitors get the new files, by themselves (13, Updates). A change to strings,
  settings or content does not change the version; pages are fetched fresh anyway. (The list is `ROOTS` in
  `src/_data/build.js`: `src/_includes`, `src/pages`, `src/assets` without `src/assets/cache`, `eleventy/`,
  `eleventy.config.js` and `package-lock.json`; settings, strings in `src/_i18n` and global data in `src/_data` do
  not change the version.)

**Where errors are reported:**

- A red ✗ next to the commit on github.com (and, when GitHub notifications are on, an e-mail to the
  person who pushed).
- **Website update** → the run → job **Build website** → step **Build the website** (the tests: job **Test the
  code before publishing**, its run summary section *Tests before publishing*; a deploy problem: job **Publish to
  GitHub Pages**). Before October 2026 the build job was called *Build & publish website*.
- **Code check (tests and test build)** → the run → job **Test build of the website** → step **Build the website
  (as for GitHub Pages)** (then *Check the build* and the browser checks, step *Browser checks (focus ring, sticky
  bar, large text, offline update, script errors)*); the tests are in the job **Python tests (offline)**.
- The run summary: "**Website:** N pages, M MB" (Code check adds "— builds fine with this change"); Website update
  adds **Build warnings (N)** when there are some.
- In the same log, the line `[css] booth.css 50 KB · expenses.css 45 KB · main.css 362 KB · …` (the stylesheets
  and their sizes; `[css] <file>:` with Tailwind's words when one failed, which stops the build).
- **Build warnings** (7.4): `[links] …` (a link in the data had to be hidden, an item was left out, or a repair
  changed more than the scheme), `[icon] missing icon: …`, the page sprites' `[community]`, `[media]`, `[read]`,
  `[published]`, `[sitemap] missing page(s): …` and `[seo] …` (what search engines read: 7.4). In the **Code
  check** they **fail** the test build
  (`STRICT_BUILD`): the step ends with `STRICT_BUILD: N build warning(s) — fix them (or build without
  STRICT_BUILD):` and lists each, and each is a red annotation *Build warning*. In **Website update** they never
  stop publishing: *Check the build* lists them under **Build warnings (N)** in the run summary (yellow
  annotations).
- Log lines that are not build warnings and never stop a build: `[links] note: …` (a link that only lacked
  `https://`, repaired), `[search-index] …`, `[content] could not read data/site/…`, `[booth] N problem(s) — left
  out of the booth display: …` (a row of `content/booth/booth.csv`, a Drive booth file or a live item the booth
  display could not use), and the sitemap's dates
  (`[lastmod] …`, Website update only: a `lastmod.json` of the last publish that could not be read is a yellow
  *Sitemap dates* annotation — that run dates no page —, never a failed build).
- Website update's run summary also says **Sitemap dates:** (how many pages got this build's date, section 6.6;
  a yellow warning when more than 30 did on a run whose code did not change) and, after publishing, **IndexNow:**
  (how many changed pages went to Bing and the other IndexNow engines, with the answer's HTTP code —
  [Automation and troubleshooting §14](automation-and-troubleshooting.md#14-troubleshooting)).
- `/status/` shows the **content sources**, not code problems.

---

## 15. Check your change on the live site

1. Open the page in **both** languages, for example
   <https://grapevine.neta65.org/events/> and <https://grapevine.neta65.org/es/events/>.
   Reload once (or use a private window) so the browser does not show its older copy.
2. Open <https://grapevine.neta65.org/build.json>. It looks like this (values change with
   every build):
   ```json
   {"v":1,"built":"2026-10-02T23:40:50.636Z","day":"2026-10-02","tz":"America/Chicago","quotes":{"gv":"2026-10-02","lv":"2026-10-02"},"data":"2026-10-02T23:40:30Z","full":"2026-10-02T22:31:32Z","run":"37078627589","version":"ab2671a92b","commit":"c62f8ea"}
   ```
   `commit` is the first 7 characters of the commit that was built: it should match yours (or a
   later one). `version` changes only when code changed.
3. The footer's "Last updated" is the build time, shown in the visitor's own time zone.
4. Check a phone width, dark mode and larger text ("Aa" panel). Shared pieces (menus, footer, hero)
   show on every page, so look at two or three other pages too.
5. Changed the menus or added a page? Try the site search (`/search/?q=faq`).

---

## 16. Going further: filters, data files and tests

### 16.1 Add your own filter (a "view model")

When a template needs data prepared (sorted, merged, translated), write a filter instead of long
template logic. Create a file in `eleventy/filters/`; it is loaded by itself:

```js
// eleventy/filters/faq.js — the FAQ page's filters (loaded by eleventy.config.js, like every file here)
export default function (eleventyConfig) {
  // {{ faq.items | faqItems(lang) }} → [{ q, a }] in the page language, empty questions left out
  eleventyConfig.addFilter("faqItems", (items, lang) =>
    (Array.isArray(items) ? items : [])
      .map((it) => ({ q: (lang === "es" && it.q_es) || it.q || "", a: (lang === "es" && it.a_es) || it.a || "" }))
      .filter((it) => it.q));
}
```

The second argument holds `translateKey`, `pickLang`, `fmtDate`, `toDate` and `esMeridiem` if you
need them (`export default function (eleventyConfig, { translateKey }) { … }`).

### 16.2 Add a global data file

A file in `src/_data/` becomes a variable in every template. For example, questions kept in a new
settings file `config/faq.yml`:

```js
// src/_data/faq.js — `faq` in every template, from config/faq.yml (empty when the file is missing)
import fs from "node:fs";
import * as yaml from "js-yaml";

export default function () {
  if (!fs.existsSync("config/faq.yml")) return { items: [] };
  const cfg = yaml.load(fs.readFileSync("config/faq.yml", "utf8")) || {};
  return { items: Array.isArray(cfg.items) ? cfg.items : [] };
}
```

```yaml
# config/faq.yml
items:
  - q: "When does the committee meet?"
    q_es: "¿Cuándo se reúne el comité?"
    a: "Once a month on Google Meet. Everyone is welcome."
    a_es: "Una vez al mes por Google Meet. Todos son bienvenidos."
```

In the template: `{% for it in faq.items | faqItems(lang) %}<details><summary>{{ it.q }}</summary><p>{{ it.a }}</p></details>{% endfor %}`.
Keep only the default export in a data file: with another (named) export, Eleventy hands the
templates the module instead of calling the function (the comment at the top of
`src/_data/meeting.js` says so). Paths like `config/faq.yml` are relative to the repository folder,
where the build runs.

**New synced content** (a new `data/site/<name>.json` written by the sync) also needs its name added
to the `FILES` list in `src/_data/db.js`; then it is `db.<name>` everywhere, with its links cleaned.
The sync side is in [Automatic sources](automatic-sources.md) and `docs/DATA_SCHEMA.md`.

### 16.3 Tests

Set up Python once (Windows PowerShell, in the repository folder):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Then run all the tests:

```powershell
python -m unittest discover -s tests
```

Some tests run the site's JavaScript with Node; without Node or without `npm ci` they are
**skipped**, not failed. Code check runs them all on GitHub (only the few that need the translation
models are skipped there). To run just the ones for your change:

| You changed | Run (`python -m unittest …`) |
|---|---|
| Strings in `src/_i18n` | `tests.test_i18n_keys` (+ `tests.test_accessibility` for `comfort.*` or `access.*`); some tests check exact words, so run them all once |
| Header, footer, menus | `tests.test_header_footer tests.test_bulletin tests.test_pwa_install tests.test_expenses_page` |
| A card on the right of a hero | `tests.test_hero_aside` |
| The service worker, the manifest, icons, the save list | `tests.test_pwa tests.test_pwa_worker tests.test_pwa_install tests.test_r37_icons` (`test_r37_icons`: the favicons, their links in every head, the root copies, OpenSearch, RSS, the digest tile; `test_pwa_worker` also covers the Data saver gate of the weekly refresh, the save lock, the month calendar files and the stylesheets and scripts carried over an update) |
| Events, the calendar feed, meeting times | `tests.test_events_feeds tests.test_recurring_events tests.test_build_times` (+ `tests.test_seo_events` for what search engines are told about the events) |
| Home page filters · its blocks, start buttons and the tiles of *More on this site* | `tests.test_home` · `tests.test_home_start`; in a real browser `tests/browser/test_r38_home_layout.py` and, since round 43, `test_r43_home.py` (the tiles at every width and text size, and where Presentations and Games land) |
| Published writers and its Texas writers archive | `tests.test_published_archive tests.test_published_scripts tests.test_event_tone tests.test_spotlight` (the data side: `tests.test_writers_archive`) |
| The digest page (it must match the monthly e-mail) | `tests.test_digest_parity tests.test_send_digest` |
| Things that hide themselves when their time is over | `tests.test_app_expire tests.test_client_dates` |
| Times, time zones, calendar files (`eleventy/central-time.js`, its browser copy) | `tests.test_central_time tests.test_build_times tests.test_events_feeds` |
| The area stylesheets, `pageStyles`, the icon sprite | `tests.test_page_weight` (it does a full CI-style build: about 15 seconds) |
| Contrast, focus rings, landmarks, print rules, layouts at large text | `tests.test_a11y_layout tests.test_header_footer`; in a real browser since round 38 `tests/browser/test_r38_large_text.py` (Home's start buttons at 130–150 % on 320–390 px phones, the rest of Home on 320–414 px phones, the phone menu's folding groups and Share your story's "Next story deadlines" at 150 % on 320 px — no word broken in two, no sideways scroll —, the committee meeting's dates page at 150 % on 640–800 px tablets, the footer's link groups at every larger setting from 480 to 1440 px — since round 38b the official sites' names too, broken only before ".org" —, the Documents card's wide main button at 130 %; since round 38b also Home's countdown, "Also on" buttons (one line each, in the row that scrolls sideways below 1024 px), "More episodes" heading and video strip on 320–414 px phones, and the "Next story deadlines" title with relaxed spacing; and every event's own page and series' page at 150 % with relaxed spacing on a 320 px phone — no sideways scroll —, the quick facts' whole words at 115–150 % on 320–390 px phones, the booth preview's welcome slide inside its card and the recorder's "Reduce background noise" inside its card with relaxed spacing, GVR / RLV's tool cards, "Your first steps", the Bingo list, the panel titles of Status, GVR / RLV and Stay updated and the events' "Organizer ↗" — no word broken in two —, Status' three numbers on 640–880 px tablets and its maintainer toggles on phones, the small event cards at 115–150 % on 320–640 px (since round 54's second review with relaxed spacing at 100 % too and up to 1024 px, on pages read from the build: those that together show every card with a flyer's thumbnail, and the one whose cards hold the longest word), and at 100 % those icons still there; the event pages these use are chosen from the build, and a check whose kind of page the bots' data lacks today is skipped; and a presentation's "details still blank" notice on 320–430 px phones at 100–150 %, with relaxed spacing too: "Fill them in" and "Present anyway" whole and in sight, also when its words scroll; and /read/'s "Ways to subscribe" note at 130–150 % (relaxed spacing too) on 640–800 px tablets: its button under the words and inside the note, no word broken in two, no sideways scroll) and `tests/browser/test_r38_home_layout.py` (Home's start buttons four in a row from 1280 px with little empty room, two in a row at 640–1279 px with the write button the wider one on its line (round 38b: at most 4.5rem of empty room under a button's words — at 100 % text with normal spacing from 896 px at most 2rem —, never taller than two halves), one under the other at 130–150 %; no word broken in two at 115 % and relaxed spacing from 640 to 1440 px, nor in "Write for the magazines"; the two meeting cards under the hero at 130–150 %: whole words, nothing of the Grapevine Meeting's date or time cut off; the video strip's size at larger text, its 16:9 at every text size from 640 px, and at 115 % below 360 px — below 400 px with relaxed spacing — the video over its words, each badge on one line); since round 39 `tests.test_r39_a11y` (app.js's rule for keyboard focus in rows that scroll sideways — a chip focused by a click or a tap leaves its row where it is —, run on a pretend page; the focus rings of text boxes and of buttons that are aria-disabled; Windows High Contrast; the print rules; a build of `/meetings/`: the chair's Copy button and the preview dialog's names) and `tests/browser/test_r39_a11y.py` (`ChipFocus` — Tab and Shift+Tab through the chip rows and the committee sub-nav on 390 px phones, English and Spanish, at 320 px with 150 % text and at 853 px: each focused chip at least 90 % clear of the faded edges, the rows still starting flush left —, `ChipClick` — a tap on a 390 px phone and a click at 853 px on a chip at a row's faded edge work the first time: the row does not move under them (a filter chip toggles, a month link opens) —, `PreviewName`, `FieldRing`, `DisabledRing` — 3 : 1 rings measured on the pixels, light and dark —, `HighContrast`, `OnPaper` — no sub-nav, no month jumps, no chip cut at the sheet's edge, nothing wider than the paper — and `SmallPhone` — the Bingo stepper and the search results at 150 % on a 320 px phone, the search box keeping 120 px for the words typed, and at 100–150 % the Bingo builder's "Choose squares yourself" in whole words, also with squares chosen by hand: their count goes under the title) |
| `links:` in `config/site.yml`, `langLink`, `lurl`, `siteUrl`, the event pages' links, `shareImage` (it also returns the picture's `type`) | `tests.test_site_links` |
| Head tags (robots — never `noindex` —, the whole Open Graph / X set, `og:image:type`), the Update status and 404 pages, `titleTail`, the site-wide structured data, OpenSearch, the verification metas (6.6) | `tests.test_seo_head` (a toJSON build of 13 templates, about 4 seconds) |
| The Events' structured data (`eventLd`, `eventPlace`), `/events/`' list of their pages | `tests.test_seo_events` |
| The redirect stubs' heads, every page reachable by plain links, no `noindex` in a whole build, the dates around a date's page (round 43) | `tests.test_r43_seo` (its `Built` class reads a build: `GV_BUILT_SITE`) |
| The sitemap, the `[seo]` check, the IndexNow key file and update.yml's IndexNow steps | `tests.test_seo_sitemap` (one full build written to disk, about 15–20 seconds; the workflow scripts run in bash) |
| The sitemap's dates (`eleventy/lastmod.js`, the `data-lastmod` marks) | `tests.test_lastmod` (it starts a small local web server for the real download) |
| `robots.txt`, `docs/user-site/`, the weekly root robots.txt check | `tests.test_seo_robots tests.test_automation` (its `LinkCheck`) |
| A page's description (`descKey`: 70–160 characters in each language) | `tests.test_seo_descriptions` |
| The site search and the Documents page's search (ñ, the other language) | `tests.test_search_kit` (fixtures in `tests/fixtures/search/`); since round 37 `tests.test_r37_search` (`QueryTable`, `TheEntries`, `TheKit`, `TheCheck` — the `[search]` check —, `TheSectionsOnThePages`; `RealIndex`, on the day's data, is in `DATA_TESTS`) and the browser check `tests/browser/test_r37_search.py` |
| `app.js` formats and dates, the slides' focus, the booth screen | `tests.test_app_formats tests.test_orientation_deck tests.test_booth_screen` |
| The monthly toolkit, its calendar files and the district report | `tests.test_monthly tests.test_report` (`test_monthly.PosterNote`: where the Spanish poster's machine-translation note sits) |
| The posters' share pictures (`POSTER_SHARE`, `mpShareImage`, `?v=`) | `tests.test_poster_share` |
| The poster of QR Post (`/share/`): its words, and since round 55 its picture (*Download PNG*) | `tests.test_r20_pages` (`test_the_poster`: our two meetings in the three variants, before and after the Grapevine Meeting's first date; `test_the_poster_with_other_settings`: without that meeting, in another room, on Zoom); in a real browser `tests/browser/test_r55_poster.py` (nothing cut or on top of another line, one printed page, the pictures: size, drawing, QR code) |
| The build's warnings (`STRICT_BUILD`, `BUILD_WARNINGS`) | `tests.test_build_warnings` (it runs a real Eleventy build) |
| A filter, shortcode, macro or i18n key you stopped using; a new setting | `tests.test_unused_code tests.test_settings_used` (7.4) |
| What a page looks like in a real browser (focus ring, sticky bar, large text, offline update, script errors, the Tracker's photos across tabs, the story recorder with Chromium's fake microphone: `StoryRecorder`; its takes kept across pages, where Blobs are refused and on a full device: `RecorderKeepsTakes`; a take that goes on through an update: `RecorderOutlastsUpdate`; an update that asks nothing: `UpdateByItself`) | the browser checks, `tests/browser` ([Automation and troubleshooting §11.5](automation-and-troubleshooting.md#115-look-at-pages-in-a-real-browser-playwright-with-edge)) |
| The Documents page (`/documents/`: the Library and the Portfolio in one since round 41 — `/library/` and `/portfolio/` forward there) | `tests.test_r41_documents` (the list = both old pages' on the day's data, each file once; the types, formats, panels, pins and web decks on made-up files; one search entry per file, a document's format in both languages among its search words ("slides" and "diapositivas" find a deck on both search pages, never "PDF" on a PDF); the committee files' titles written by hand in `overrides.yml` — the Spanish ones, the Spanish decks' English ones, a group's own name kept (`CommitteeTitles`, in `CONTENT_TESTS`) and the bot's data commit never naming that file; the menus and the sub-nav; the two forwarding pages, and their script on a pretend Cache Storage (nothing of them shown on a normal forward, their colors in light and dark); which list the page shows — its own, asked for by its version, never an older one while its own can be had, and the good answer that comes after the page gave up (`WhichList`) —; the page built on made-up files and `library.js` run on it — its cards the page's own, the filters and their counts, the pinned flyers first, the address, the old words and anchors, a value with no word dropped and a known type with nothing in it named, a filter group with nothing to show hidden, the phones' *Show N documents*, `#lib-all` bringing the list into view, an old anchor while the page is open —; the hero's *Committee files* (`?src=neta`, only beside other documents); no Type chip reading as a Format chip (the decks: *Presentations* and *Slides*); a deck's column in the list view (`is-deck`: what the card can spare beside the text); the controls that need JavaScript `data-js-only` and every committee file in the `<noscript>` list; the Meetings page's agendas link `?col=reports`; no link to the old pages in any text file of the build — pages, feeds, `llms.txt`, the sitemap, the search indexes, `sw.js`, the manifest, the calendars: the built-site scan is in `DATA_TESTS`; no guide — `README.md`, `how-to/`, `docs/` — sending the committee to Home for a Drive file, and the README's *More on this site* and every list of the committee tabs as the templates make them: `Guides`, in `CONTENT_TESTS`) `tests.test_portfolio` (a committee file's card: a deck shown whole, the New badge, phones, Present on the web) `tests.test_r30_portfolio` (the pinned flyers; the committee's files all of one panel, as today: no Panel filter and no panel line on a card, the page's or `library.js`'s); in a real browser `tests/browser/test_r41_documents.py` (a new report of the test's own on the next panel, so *Only new* and the Panel filter have their case on any day; also: Back after *Browse documents* leaves the page, a Ctrl-click on a hero flyer opens a tab, `?cat=notes#how-docs` ends on the how-to, the page without JavaScript, *Committee files* in one tap on a phone, a deck's slide in the list view measured from 320 to 768px, and with the offline worker in charge: the old `/documents/` stub a device still holds never sends a visitor round (`KeptOldStub`), a normal forward paints nothing of the old address's page (`QuickForward`), the old Library's kept list is never shown, and a page drawn again with a late list keeps the visitor's place, and never under a finger or a button held down (`FreshList`)) `tests.test_pwa_worker` (`Circles`, `VersionedIndex`) |
| Watch (`/watch/`): its filters (round 41) and its grid, always full (round 43) | `tests.test_r41_watch tests.test_r43_watch` (the list, the counts and the address on videos of their own; how many cards show for every number of columns, after *Load more*, a resize or a filter; the built page; the style rule's numbers are the grid's); in a real browser `tests/browser/test_r41_watch.py` and `tests/browser/test_r43_watch.py` (320 to 3840 px, text sizes, both languages: no empty place in the last row, without JavaScript too, nothing moving as the script starts) |
| The committee pill bar (`committeeNav`; the Games tab since round 40) | `tests.test_r40_subnav` (the seven tabs in the menu's order in both languages, one current, the seven pages calling it (a game page has `gamesNav`: `tests.test_r43_games`), its script in `app.js` and named so in `committee.css`, no how-to giving a tab a count, the built Games hub); in a real browser `tests/browser/test_r40_subnav.py` (the built pages, `/games/` at 320–1280 px at 100 % and 150 % text, one row from 768 px at 100 % text and never a near miss under the fade, High Contrast, print) |
| Tracker | `tests.test_expenses_core tests.test_expenses_app tests.test_expenses_files tests.test_expenses_page`; in a real browser `tests/browser/test_r39_tracker.py` (many entries, a slow phone) and `tests/browser/test_r65_report.py` (round 65: the printed service expense report and its graphs, on the screen and on paper) |
| The story recorder (`recorder-core.js`, `recorder.js`, `partials/story-recorder.njk`, `community.recorder.*`) | `tests.test_recorder_core tests.test_recorder_page tests.test_recorder_store` (the storage over a pretend IndexedDB that fails the way phones fail, `tests/fakeidb.js`; `test_recorder_page`'s `Rendered` builds Share your story in memory to read the "This device" box as it is served), then the browser checks `StoryRecorder`, `RecorderKeepsTakes` and `RecorderOutlastsUpdate` (`tests/browser`); for updates during a take `tests.test_pwa_worker`, for the language suggestion `tests.test_lang_banner` |
| Presentations | `tests.test_presentations tests.test_presentations_core tests.test_presentations_build` |
| The booth display | `tests.test_booth_csv tests.test_booth_build tests.test_booth_core tests.test_booth_page tests.test_booth_screen tests.test_booth_media tests.test_booth_names tests.test_booth_sync tests.test_pwa_worker` (its own window — also from a reloaded About page and another About tab —, the blocked window and the section's Share / Copy link / # in a real browser: `tests/browser/test_r32_booth.py`) |
| Games (round 40: `/games/`, the shared core and helpers, the Bingo move) | `tests.test_r40_games_core` (`GVGames` in Node: chance, codes, `letters()`, the link, the fair draw) `tests.test_r40_games_hub` (the hub, `src/_data/games.js`, the old `/gvr/bingo/` address, the search, the words) `tests.test_r43_games` (round 43: the rows of tabs on a game's page, the Meetings & contact strip, "© <year>", the two-line instructions) `tests.test_r44_games` (round 44: the strip required — `games: contact_optional`, the greyed-out switch, every page of every game with it, answer keys too); in a browser `tests/browser/test_r40_games_hub.py`, `tests/browser/test_r43_games.py`, `tests/browser/test_r44_games.py`. Each game adds its own ([Games](games.md)) |
| Bingo (`/games/bingo/`, `content/bingo/bingo.csv`) | `tests.test_bingo_csv tests.test_r34_bingo tests.test_r43_bingo` (the CSV's checker and its JavaScript twin, the meeting lines; the built pages — from the fixture pool `tests/fixtures/bingo_csv/pool.csv`, but `RealContent` from the real file — and the cards' core in Node; `python tests/test_bingo_csv.py content/bingo/bingo.csv` checks the file alone), and in a real browser `tests/browser/test_r34_bingo.py` (every grid, the printed PDFs portrait and landscape, nothing under 6 points, the link, the meetings strip, the limits — too few squares, black and white, the help lines, the remembered settings, Start over, 60 cards —, the phone) and `tests/browser/test_r43_bingo.py` (round 43: "© <year> …" on the cards, "How to play" in your own words on two lines, the strip's addresses) — [Bingo cards §9](bingo.md#9-going-further-where-the-code-is) |
| Round 12 (October 2026), one file per feature | `tests.test_r12_u1_listen` (La Viña's spoken stories, Watch's address, `?ep=` links, Home's *Continue listening*, Share), `tests.test_r12_u2_contribute` (the recorder's topic list, *Check this device*, the "If Walls Could Talk" note), `tests.test_r12_u3_calendar` (the one reminder, `/deadlines.ics`, *Add to my calendar*), `tests.test_r12_u4_aa` (video captions, read aloud's speed and Previous / Next), `tests.test_r12_u5_gvr` (*Pass it on*, the question of the day), `tests.test_r12_u6_newcomers` (*New to AA?*), `tests.test_r12_u7_shop` (*What it would cost*), `tests.test_r12_u8_whatsnew` (*New since your last visit*), `tests.test_r12_u9_meeting` (the chair's paperwork), `tests.test_r12_u10_areareport` (the Area report). Each file's first lines say what it checks; the classes that read the committee's own files or the day's data are left to the Code check (`scripts/ops/gate_tests.py`). Their browser checks are in `tests/browser/` (`test_r12_*.py`, and `RecorderTopicAndCheck` and `WallsLinks` in `test_site_in_browser.py`) |
| Round 14 (October 2026): Carry the Message | `tests.test_r14_ctm` (the *Want to help financially?* card and the Shop's `#carry` buttons: both programs on About, the 404 page and Shop in both languages, the page language's first, `lang` / `hreflang` and the "In English" / "En español" tag, the new-tab note; the 404 card in both languages, and on a missing `/es/…` address La Viña's button first (the small script after the card); the words: a purchase, not a donation, cash only at our table for Carry the Message gift subscriptions, no amount, no appeal). Its browser check: `tests/browser/test_r14_ctm_browser.py` |
| Round 35 (November 2026): search engines and AI tools (6.6) | Offline: `tests.test_r35_head` (`SaysAA` — the home title and the descriptions say AA; `SiteName`; `ShareCard` — the two cards 1200 × 630, ≤ 300 KB, truecolor, `?v=3`; `PageWeight` — the `[seo]` size guards and the `ai_training` value; `LcpImage`; `LlmsTxt` — one toJSON build of the menu pages, `/llms.txt` and the sitemap, about 17 s), `tests.test_r35_raw` (`PhotoAlt`, `Say` — `GV.say`, `GV.expire`, `home.js`' notes —, `Built` — Home, `/meetings/`, `/share/`, `/bulletin/`, `/published/`, `/photos/` as a crawler without scripts reads them: no hidden state words, join values in `data-nosnippet`, "Read more" with its title), `tests.test_r35_ev_pages` (a leaf's own page and its Event; since round 37 also the other events' full pages: a build of the event templates and the sitemap, `ONLY=event-share,sitemap`, from fixed `SITE_DATA`), `tests.test_r35_ev_organizer` (`organizer:` / `organizer_url:` read and checked, the two workshops' files), `tests.test_r35_ev_weight` (`/events/`' brief calendar links and the browser's full ones, `cmNoSnippet`, the live labels, the 170,000-character `Budget` on the shipped data — since round 37 a `DATA_TESTS` entry, so the Code check runs it and Website update's tests do not —, the covers' CSS). `tests.test_seo_head` finds the site graph by its `#website` node, `tests.test_seo_events` reads the events' block as the first one in `<body>`. Browser (`tests/browser`): `test_r35_head.py` (`EarlyPoster`: the preload only with Data saver off), `test_r35_raw.py` (`LiveLabels`, `EmptyStates`, `Menu` — the phone menu's lock), `test_r35_ev_page.py` (the event pages at 320 px and 150 % text in light, dark and high contrast, no script error, card → page → card), `test_r35_ev_events.py` (`Menus` — the full links as a menu opens —, `Live`), `test_r35_ev_covers.py` (the covers drawn near the screen, anchors, the month view, focus rings) |
| Round 37 (November 2026): a page for every event, cancelled events, the grape icon, the search | `tests.test_r37_spine` (the kinds, the tiers, the page plan, the addresses, the bingo link, the heads without join details), `tests.test_r37_event_pages` (`Tiers`, the head, structured data, each kind's links, a past event, the lastmod blocks, `EveryKind` — since round 54 the model alone: each kind's rows, Details, outside pages, More events and Similar events —, `Automation` — a new file and a new dated flyer get their pages with no other change —, `Magazines` — Grapevine's issue on every Grapevine Meeting date, following the series' rule in `config/site.yml` —, `LoneWorkshop` — a past workshop with none of its kind to come says so on its built page —, `CommitteeDates`, `Parity` — Python `EVENT_TYPES` = JS `EVENT_KINDS` —, `Templates`; it reads `config/site.yml`, `config/presentations` and `config/orientation.yml` as they are, so it needs no `CONTENT_TESTS` entry), `tests.test_r37_cancelled` (`TheLines`, `TheSync`, `TheBuildsCut`, `Calendars`, `TheNoticePage`), `tests.test_r37_links` (`TheLinks`, `TheForwarder`, `LlmsTxt`), `tests.test_r37_icons`, `tests.test_r37_search`; `tests.test_digest_parity` (`CancelledParity`). Browser: `test_r37_event_page.py` (a leaf, a series' date, a series' page and a notice at 390 px: no sideways scroll, no script error, buttons at least 44 px, Details before the card (since round 54), the flyer large and every flyer whole, the way back at the page's foot, the bingo link opens filled in), `test_r37_search.py`; since round 54 `test_r54_event_pages.py` (every event and series page on a phone: Details first and within 1,700 px, three hero actions at most, the Details' way in the hero's own; nothing sideways at 320 px; the Details' Join link opens the meeting; the flyer opens the viewer; the Details in view on a desktop; the breadcrumb and the date chips at 130–150 % text; since its two reviews also the fold of a long list, the rows' links, the calendar menus' items in Safari's way of pressing, a past event's banner and small flyer, the small cards with a flyer's thumbnail at every setting, the magazines' tiles and Data saver's flyer box: `docs/OPERATIONS.md` lists them) |
| Round 51 (December 2026): ways to stay connected (`links: google_group`, `lv_whatsapp`, `gv_read_aloud`) and the Area's e-mails on What's New | `tests.test_r51_connect` (the two groups to join in the footer's *Stay updated* column — La Viña's first on `/es/`, never counted among the official sites — and in the GVR / RLV checklist's *Stay up to date*; the Grapevine Read Aloud note, `macros/connect.njk` `readAloud`, on Read, Listen `#read-aloud` and Accessibility `#audio`; `connect.json`'s words; `EmptySettings` builds the pages again with links emptied: nothing of an empty one shows), `tests.test_stay_updated` (`#groups`: a card for each group that is set, the e-mail group's ready-made e-mail for a visitor without a Google account), `tests.test_seo_head` and `tests.test_r35_head` (the committee's `sameAs` and `/llms.txt`: the e-mail group while it is set), `tests.test_r37_search` (the search's entries for `#groups` and `#read-aloud`, only while their links are set); `tests.test_r51_whatsnew_mail` (each of the Area's e-mails as a What's New entry, `build_data.email_news` and `plan_whatsnew`: its news date, its "New" badge as on `/bulletin/`, never translated, the Bulletin chip, the RSS feeds, the built pages; `RealData` runs the day's e-mails through the same code). Browser: `tests/browser/test_r51_connect.py` |
| Round 64 (December 2026): the committee's own e-mails (its Google Group) on `/bulletin/#committee-emails` | `tests.test_r64_group_mail` (the robot's part, `scripts/sync/group_emails.py`: a made-up group's page read, what is kept and what goes, a page not believed, never a name, an address or a snippet; the site file, What's New, the settings and the guides), `tests.test_r64_group_mail_pages` (`cmGroupEmails`, the Bulletin and Stay updated built in both languages, "Committee e-mail" on What's New and in the feeds — `community.js` `kindKey` —, the search's entry, `/status/`), `tests.test_push_modules` (a changed `links.google_group` or `read` runs the source). Browser: `tests/browser/test_r64_group_mail.py` |
| Round 62 (December 2026): the monthly posters' pictures; the "Earlier prices" marks on `/shop/`, videos that play on YouTube only, a full What's New list | `tests.test_r62_posters` (a scene and a sky for each design, the colours' contrast, the movement's rules, La Viña's deadline on the English poster), `tests.test_r62_fixes`; in a browser `test_r62_posters.py` and `test_r62_fixes.py` ([OPERATIONS.md](../docs/OPERATIONS.md)) |
| Round 56 (December 2026): the hero's grapevine | `tests.test_r56_hero` (the files and their weight, `main.css` and the early request in the `<head>` name the same ones, never with Data saver on, on paper or in forced colours, the live one's parts and rules, the old script is gone, the art's own scripts), and in a real browser `tests/browser/test_r56_hero.py` (one picture per page, no word on the grapes at ten widths in English and Spanish, Home's cards leave the bunch free, contrast on the real pixels) and `tests/browser/test_r56_live.py` (the live vine: it takes the picture's place without a jump, moves, answers the pointer, a tap and scrolling, rests out of sight and under a presentation or the booth's display, stops for less motion, Data saver, high contrast and forced colours, and leaves the still picture when a file or the graphics card is missing) |

Each test file starts with a short description of what it checks. Read it when a test fails: it
usually names the rule you broke. To run a page script without a browser, the tests use a small pretend page:
`tests/fakedom.js` and `tests/fakedom.py`. A test whose expected dates depend on "today" pins its clock
(`run_js(…, now="2026-10-06T15:00:00Z")` in `tests/nodejs.py`): *Website update* runs the tests of the code before
it publishes, so a test that fails on a date nobody chose would stop publishing. A test that judges the
committee's own files (`content/`, `config/`) or a guide belongs in `CONTENT_TESTS` of `scripts/ops/gate_tests.py`
(the Code check alone runs it), or gets data of its own ([Automation and troubleshooting
§4.8](automation-and-troubleshooting.md#48-the-tests-before-publishing)).

---

## 17. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| The GitHub build failed with `Missing i18n key: faq.title` | A template uses a key that no `src/_i18n/*.json` file has | Add the key with `en` and `es`. Check on your computer with `$env:I18N_STRICT = "1"; npx @11ty/eleventy`. |
| The build failed with `Missing i18n key: undefined` | A dropdown entry in `nav.js` has no `descKey` | Add `descKey` and its string (section 6.2) |
| The build failed with `[carry] config/carry.yml: …` (or `[orientation]`, `[history]`, `[expenses]`, `[presentations]`) | A problem in that settings file (a missing `en` / `es` text, an unknown id, a date it cannot read …; `… line 14: …` since round 39 — a YAML typo there, with its line); on GitHub it stops the build of Website update and of the Code check (Link check's build and `npm start`, without `I18N_STRICT`, only log it and go on as the file allows) (`eleventy/build-warnings.js` `configProblem`; `CONFIG_LENIENT=1` beside `I18N_STRICT` would make it a `[config]` build warning instead — no workflow sets it) | The message names the problem. Fix the file ([Settings](settings.md), [Presentations](presentations.md)); check on your computer with `$env:I18N_STRICT = "1"; npx @11ty/eleventy` |
| **Code check** is red after you only changed some words | A test checks those exact words (for example "Online on Zoom", the menu names "Bulletin" and "QR Post") | The failing test names the words it expected: change them in the test too, in the same commit (section 12.1) |
| A page shows a raw key such as `nav.faq` (on your computer) | The same missing key; locally the build does not stop | Add the key |
| Links go to `/aagrapevine/aagrapevine/…` | `\| url` used inside an HTML attribute | Remove `\| url` (section 9.1, rule 2) |
| A link works on your computer but is "not found" on the live site | The address is in a `data-*` attribute, an inline `style`, JSON or a script, which the build does not rewrite | Use `\| siteUrl(site)`, or `GV.url()` in a script (rule 3) |
| A link on a Spanish page opens the English page | The template wrote the path without `\| lurl(lang)` | Add `\| lurl(lang)` |
| A PDF or picture link is "not found" on Spanish pages only | The address was written as `/es/…` by hand (before October 2026, `\| lurl(lang)` did that to files too) | Write the file's own address; `lurl` now leaves files alone (9.1) |
| A new utility class does nothing | The class is built from pieces, or written only in `src/_data`, `config/` or content, which Tailwind does not read | Write the whole class name in a template, or use the area CSS file |
| A style change does not show on your computer | Saving only a `.css` file does not start a rebuild | Save any template, or stop and start the server |
| A style change does not show on the live site | The browser kept the old copy | Reload; after a code change the CSS address gets a new `?v=` by itself |
| Something looks wrong in dark mode | A fixed colour (`#hex`, `text-white`) where a token belongs | Use `var(--c-…)` or a token class (section 10.2) |
| The new page is not in the menu, or the menu does not underline it | No entry in `nav.js`, or its `page` is not the template's `pageKey` | Add or fix the entry (section 6.2) |
| The new page is not found by the site search | It is not in `nav.js` | Add it to `nav.js`, or to the site pages in `searchIndex` (`eleventy/filters/library.js`) |
| **Code check** red with `[search] …` lines (since round 37) | A sitemap page that no search entry links, an entry that links a page or `#anchor` the build lacks (a renamed heading id, a section removed), or an index of 4,000,000 bytes or more (7.4) | Give the page an entry (`nav.js`, `searchIndex`), fix the anchor in `eleventy/search-sections.js` (recipe 12.11), or make the index smaller (the archive's ~1,245 story entries are about a third of it: `searchIndex`'s "archive stories" part; the other choices — older Instagram posts and videos out of search only, an index per kind, loading it in pieces: [docs/OPERATIONS.md → The site search's index](../docs/OPERATIONS.md#the-site-searchs-index)) |
| The build log says `[icon] missing icon: …` | A misspelled icon name, or one with capitals or other signs | Use a lower-case name from lucide.dev, or add an SVG to `src/_includes/icons/`. Since October 2026 it is a build warning: the **Code check** fails on it (7.4) |
| **Code check** red at *Build the website (as for GitHub Pages)*: `STRICT_BUILD: N build warning(s)` | A build warning: a missing icon, a page missing from the sitemap, an `[seo]` line (the row below), or a `[links]` line (a link in the data that had to be hidden or repaired beyond its `https://`) | Fix what each listed line names; for `[links]`, the link is in committed data (`content/events`, `content/bulletin`, a Drive name) — not necessarily in your push. Check on your computer with `$env:STRICT_BUILD = "1"; npx @11ty/eleventy` |
| **Code check** red with `[seo] …` lines | What search engines read disagrees (7.4) | `… marked noindex`: take the robots `noindex` out (round 43: no page of the site may carry one). `… its own canonical, but not in the sitemap`: let the sitemap list it (remove its `sitemap: false`), or make it a redirect (5.3). `… a redirect whose canonical is …`, `… a redirect without Open Graph tags`: include `partials/redirect-head.njk`, with its `target`. `… its canonical is …`: the page's address and its canonical differ (a permalink without its last `/`?). `… the same <title> as …`, `… the same meta description as …`: give one of the two pages of that language another `titleKey` (or a `titleTail`), another `descKey`. `no meta description`: add its `descKey` string in both languages. `… in the sitemap but not built`: a page whose permalink changed — fix the permalink or the sitemap. Since round 35: `… is 1.9 MB of HTML …`: the page has grown too big for Googlebot's 2 MB — move part of it behind "Load more" (a JSON file, as `/read/` and the media pages do) or onto a page of its own; `… its structured data (ld+json) ends at …`: a block moved down the page, or grew past the limit — write a page's own block at the start of its content, as `events.njk` and the event pages do (the site's graph stays in the `<head>`, `base.njk`); `config/site.yml search_engines.ai_training is "…"`: write `"allow"` or `"disallow"` |
| **Code check** red: `tests.test_unused_code` | A filter, shortcode, macro or i18n key nothing uses any more | Remove it, with what only it used (7.4) |
| **Code check** red: `tests.test_settings_used` | A setting no code reads, or a template reading a setting that is not there (a typo such as `site.meeting.platfrom`) | Fix the name, read it with a default, or remove the setting (7.4) |
| **Code check** red at *Browser checks …* | A browser check found a problem (a script error on a page, a focus ring too faint, a page scrolling sideways at large text …) or a page it opens is gone ("/<page> answered 404, not 200 — is it still part of the site?") | The step's log names the check and the page; for a renamed page change `MAIN_PAGES` / `LARGE_TEXT_PAGES` in `tests/browser/test_site_in_browser.py` |
| The build stops with `[css] <file>: Tailwind failed …` | A mistake in that stylesheet or its area file | The lines above it are Tailwind's message; fix the file |
| `tests.test_page_weight` fails: a page uses `gvb-` (or `xp-`, `mp-` …) classes without the area stylesheet | A page uses an area's classes but does not list `/assets/css/<area>.css` in `pageStyles` | Add it to the page's `pageStyles`, before any vendor stylesheet (10.4) |
| Icons are missing in a downloaded poster or another copy made from the page | The copy took the small `<use>` icons without the page's sprite | Put the drawings back inline before copying, as `inlineIcons()` in `monthly.js` does (6.5) |
| `ONLY=events` builds no `/events/<card>/` or `/events/series/<key>/` pages | They come from `event-share-leaf.njk`, `event-share-series.njk` and `event-share-cancelled.njk`, whose names do not start with "events" | Use `ONLY=event` (or `ONLY=event-share` for those alone) |
| `tests.test_i18n_keys` fails with "a key in two files" | The same key in two JSON files | Keep one |
| `tests.test_hero_aside` fails | A hero card without the `{% call(slot) … %}` form or without `opts.side`, or a video card (`ui.heroAsideVideo`) on a page that does not load lite-youtube | Follow the rule in section 6.4; a video card needs `/assets/vendor/lite-yt-embed.js` in `pageScripts` and `/assets/vendor/lite-yt-embed.css` in `pageStyles` |
| A new `site.<name>` setting is always empty | A new top-level section of `config/site.yml` is not passed by `src/_data/site.js` | Add it there (recipe 12.6) |
| A page you edited shows old content after the push | The run is still going, or the page comes from the daily data | Wait for the Website update run; content like articles updates in the daily full run |
| The local site has no content | `data/site/*.json` is missing or old | `git pull` |
| `npm ci` fails or `npx` is not found | Node is missing or older than 20 | Install Node 22 LTS, open a new PowerShell window |
| Git Bash builds links that point into Git's own program folder (`…/Program Files/Git/aagrapevine/`) | Git Bash rewrote `PATH_PREFIX` | Add `MSYS_NO_PATHCONV=1` (section 3) |
| The browser on your computer shows pages from an older build | The service worker on `localhost` kept them | DevTools → Application → Storage → Clear site data |
| A row or a Drive file is missing from the booth display | It has a mistake, or says a word the booth never shows: the build left it out | The build log's `[booth]` lines and the player's Settings → Slides name it ([Booth display](booth.md)) |

---

## 18. Good practice and AA principles

- **Anonymity.** Never put full names or faces in templates, pictures (the share picture, app
  screenshots), alt texts, examples or test files. Writers' names show exactly as the magazines
  printed them (first name and initial). Everything in the Drive panel folder is public too.
- **Attraction, not promotion.** No ads, trackers or analytics. Outside media load only when
  the visitor asks: videos through lite-youtube (only a thumbnail until Play), the committee's own videos
  (About, `/gvr/`, the booth: `config/site.yml` `site.media`) as the site's own picture and a Play button that asks
  Google Drive for nothing until it is pressed — then Drive's own player (`drive.google.com/file/d/<id>/preview` in an
  `<iframe>`), Instagram posts only after "Show post here". Keep the words informative and welcoming, never pushy.
- **The committee's recordings are streamed, never copied.** The videos and audio of the Drive folder
  `booth/Media/` and of `site.media` are never committed, never downloaded by the build
  (`scripts/build/booth-media.mjs`: stream-only) and never in the published site or a booth's offline copy — they
  play in **Google Drive's own player** (the owner's rule, and his choice of November 29, 2026). Never point a
  `<video>` / `<audio>` at `drive.usercontent.google.com`: Drive answers every request from another site with a 403
  error page (Chrome: *ERR_BLOCKED_BY_ORB*), so such a player never plays — use `siteMedia(...).embed` in an
  `<iframe allow="autoplay; fullscreen">` (`…/preview?autoplay=1`: the visitor's one click starts a video; `&t=<s>`
  starts it there; Drive's audio player waits for its own ▶; Drive's video player needs at least 320 × 300 px, and
  430 × 430 px on a device used by touch (Drive's touch layout) — a playing box is 16:9 or that tall, and a narrower
  one draws such a frame smaller: read.css, app.js `GV.touchScreen`; booth.css by height; at the booth the
  slide's caption must stay clear of Drive's bottom-left ⏸ — booth.js `captionRoom`; docs/OPERATIONS.md has the
  check by hand against the real Drive, which no offline test can do).
  A browser test answers `drive.google.com/file/d/*/preview` with a small local page of its own
  (`tests/browser/test_r39_drive_media.py` FAKE_DRIVE) — never the internet; `tests/test_r39_drive_media.py` checks
  that no video or sound file is in Git, not even a test's.
- **Search engines get facts, not promotion** (6.6). Titles and descriptions say what a page holds; nothing
  "for SEO" — no keywords tag, no trackers, no member's or speaker's name. The structured data names no person and
  links only the committee's own pages (`sameAs`): its page on neta65.org and, since round 51, its own e-mail group
  (`links.google_group`) — never the magazines' accounts (their Instagram or YouTube are AA Grapevine's and La
  Viña's, not ours) nor La Viña's WhatsApp group.
- **The repository is public.** No passwords, secrets or private e-mail addresses in code or settings.
  Use the committee's address (grapevine@neta65.org, `site.contact_email` in `config/site.yml`) or an
  official `@aagrapevine.org` address. The Drive **root** folder is never linked (it can hold private
  files): pages link the current panel folder only.
- **Both languages, always.** Every new string gets `en` **and** `es`. Test every change on `/x/` and
  `/es/x/`. On Spanish pages La Viña usually comes first.
- **Safety.** Keep `autoescape` on. Never use `| safe` on text that comes from outside (titles,
  captions); use it only on our own strings and on `md` output. Links from data go through `| extUrl`.
  JSON inside a `<script>` goes through `scriptJson` (in a template: `| jsonScript | safe`).
- **Accessibility.** Buttons at least 44 px on phones, a label for every icon-only button, colour
  never the only signal. Check larger text, high contrast and dark mode in the "Aa" panel.
- **Visitors' privacy.** What a visitor types or records (Tracker, checklists, settings, the story
  recorder's takes) stays in their own browser. Do not add code that sends it anywhere.
- **Small steps.** Change one thing, check it on your computer, push, and watch the run. A red ✗ is
  easy to fix when the change was small.

---

## 19. See also

- [How-to index](README.md): the big picture and "I want to… go here"
- [Settings](settings.md): `config/site.yml` and the other settings files
- [Translations](translations.md): `src/_i18n`, `overrides.yml`, `glossary.yml`, strict mode
- [Flyers and events](flyers-and-events.md): how events reach `/events/`, and adding a field to every event card
- [Bulletin](bulletin.md): bulletin posts on `/bulletin/` and the home page
- [Presentations](presentations.md): the web presentations on `/orientation/`
- [Booth display](booth.md): the booth display on `/about/`
- [Automatic sources](automatic-sources.md): where `data/site/*.json` comes from
- [Email and alerts](email-and-alerts.md): the monthly digest e-mail (the twin of `/digest/`)
- [Automation and troubleshooting](automation-and-troubleshooting.md): the workflows, runs and schedules
- [Drive panel folder](drive-panel-folder.md), [File types](file-types.md), [Photos, slides and reports](photos-slides-reports.md)
- Code: [eleventy.config.js](../eleventy.config.js), [src/_data/nav.js](../src/_data/nav.js),
  [src/_data/site.js](../src/_data/site.js), [src/_data/db.js](../src/_data/db.js),
  [src/_includes/layouts/base.njk](../src/_includes/layouts/base.njk),
  [src/_includes/macros/ui.njk](../src/_includes/macros/ui.njk),
  [src/assets/css/main.css](../src/assets/css/main.css), [src/pages/sw.11ty.js](../src/pages/sw.11ty.js),
  [src/pages/sitemap.11ty.js](../src/pages/sitemap.11ty.js)
- Background: [docs/OPERATIONS.md](../docs/OPERATIONS.md) ("Running locally") and the
  repository [README](../README.md)
