# Settings: `config/site.yml` and the other settings files

> Part of the [how-to guide](README.md). This page covers every settings file a person edits by hand:
> everything in the `config/` folder, plus `content/instagram.yml`. Uploading files to the committee's
> Drive is in [drive-panel-folder.md](drive-panel-folder.md); fixing a translation
> (`data/translations/overrides.yml`) or a button text (`src/_i18n/*.json`) is in
> [translations.md](translations.md).

## 1. What this is

The website updates itself every day, but some things only the committee can decide: when the committee
meets, its Google Meet link and guest speakers, the contact address, the official links, an announced price
change, which Drive panel folders to show. Those decisions live in a few plain-text settings files in the repository. You edit
them on github.com, and saving a file rebuilds the site by itself.

| File | What it holds | Read by |
|---|---|---|
| [`config/site.yml`](../config/site.yml) | The main settings: names and addresses, the committee meeting, monthly events, price changes, the Drive folder, the booth display, the content sources, La Viña's weekly open meeting, joining by phone, Grapevine meetings near us, published writers, the Texas writers archive's safety check, official links, the library, the monthly digest | The daily sync (Python) **and** the website build (`booth:` only the build) |
| [`config/carry.yml`](../config/carry.yml) | "Put this issue to work": the 10 ways to use an issue and the tips for each month | Website build only |
| [`config/expenses.yml`](../config/expenses.yml) | The service expense Tracker's starting lists (categories, funders, mileage rates …) | Website build only |
| [`config/history.yml`](../config/history.yml) | The Grapevine & La Viña timeline on the About page | Website build only |
| [`config/orientation.yml`](../config/orientation.yml) | "GVR / RLV 101", the six orientation sessions | Website build only |
| [`config/presentations/*.yml`](../config/presentations/README.md) | The web presentations (15 in December 2026) | Website build only (see [presentations.md](presentations.md)) |
| [`content/instagram.yml`](../content/instagram.yml) | Instagram posts to add by hand (usually empty) | The daily sync (Instagram) only |

Most changes are live within **about 3 minutes**: the push run of your save does not run the tests again (they test
the code, and your settings are not code), and since October 2026 its build also makes the monthly posters' share
pictures, about a minute. The file's own header says "about 10–20 minutes", a safe upper bound that includes up to
10 minutes before every visitor sees the change. A few wait for the next full daily update (section 4).
Section 5 lists, page by page, which settings show where.

**Page addresses in this guide** are relative to the site address, https://grapevine.neta65.org/ (since November
12, 2026; the old https://neta65.github.io/aagrapevine/ forwards there). `/meetings/` means
https://grapevine.neta65.org/meetings/, and its Spanish page is `/es/meetings/`.

---

## 2. Quick start: change a setting on GitHub

Example: there is no committee meeting in December 2026.

1. Sign in to GitHub and open
   [config/site.yml on GitHub](https://github.com/NETA65/aagrapevine/blob/main/config/site.yml).
   The MKP715 login is enough: settings files only need write access.
2. Click the **pencil** (✎ "Edit this file"). Find the section with your browser's Find (Ctrl+F),
   here `meeting:`.
3. Change the value after the colon. Keep the spaces at the start of the line exactly as they are:
   ```yaml
     skip_dates: ["2026-12-16"]
   ```
4. Click **Commit changes…**, write a short message (for example
   `settings: no committee meeting in December 2026`), keep **Commit directly to the main branch**, and
   click **Commit changes**.
5. Open the **Actions** tab. Two runs start: **Website update** (rebuilds and publishes the site) and **Code
   check (tests and test build)** (tests your file; about 20–30 minutes). When Website update shows a green check, the
   new site is published. A browser may show the old page for up to about 10 more minutes; reload it.
6. Check the result: open `/meetings/` and `/es/meetings/`. December 16 is gone from "Upcoming dates"
   ("Próximas fechas"), and
   also from the home page, `/events/`, the calendar feeds, the monthly toolkit and the presentations.

If the run shows a yellow **Settings problem** or a red ✗, see [section 7](#7-troubleshooting).

### YAML in six rules

All settings files are YAML: `key: value`, with indentation showing what belongs to what.

| Rule | Right | Wrong (and what happens) |
|---|---|---|
| 1. Indent with **spaces**, exactly like the lines around it. Never tabs. | `  start: "19:00"` (two spaces, like its neighbours) | One space too many or too few usually makes the file unreadable: the site is not updated |
| 2. Put **quotes** around text, always when it contains `: ` or ` #`, or starts with `{ [ * & ! \| > @ %` | `title: "Grapevine: La Viña"` | `title: Grapevine: La Viña` → "bad indentation of a mapping entry" — the build stops |
| 3. Quote **codes**: meeting IDs, passcodes, phone numbers, times, dates, `"YYYY-MM"` keys | `passcode: "012345"` | `passcode: 012345` → the sync reads 5349, the website reads 12345: both wrong |
| 4. A **list** is `["a", "b"]` on one line, or one `- item` per line under the key | `skip_dates: ["2026-12-16", "2027-12-15"]` | `skip_dates: 2026-12-16, 2027-12-15` (one text, not two dates) |
| 5. `#` starts a **comment**: the rest of the line is ignored (unless it is inside quotes) | `months_ahead: 6   # how many dates` | `title: Booth #2` → the title is just "Booth" |
| 6. Use `true` / `false` for switches | `enabled: false` | `enabled: no` → the sync reads "false", the website reads the word "no" |

### Undo a change

1. Open the file on GitHub and click **History** (the clock icon above the file).
2. Click the commit **before** yours, find the file in it and open it (**View file**).
3. Copy the old lines, edit the current file, paste them back, and commit.

(github.com has no one-click "revert" for a commit made in the web editor.)

### Who can change what

| Task | Who |
|---|---|
| Edit any settings file and commit it to `main` | Write access (the **MKP715** login is enough) |
| Start a workflow by hand (Actions → the workflow → **Run workflow**) | Write access |
| Add or change a **secret**: the e-mail digest (`SMTP_SERVER`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `DIGEST_TO`, optional `SMTP_PORT`, `DIGEST_FROM`, `DIGEST_REPLY_TO`), `GOOGLE_API_KEY`, `IG_ACCESS_TOKEN`, `IG_BUSINESS_ID`, `TSML_KEY_AADALLAS`, `TSML_KEY_FORTWORTHAA` | **NETA65** (admin) only: Settings → Secrets and variables → Actions |
| A custom domain, the Pages or Actions settings | **NETA65** (admin) only: Settings → Pages / Actions |

> The repository is **public**. Never put a password, a key or a member's personal details in a settings
> file. Secrets go only in GitHub's Secrets page.

---

## 3. Full reference

`config/site.yml` has 18 sections today, in this order: `site`, `meeting`, `recurring_events`,
`price_changes`, `store_offers`, `drive`, `booth`, `games`, `sources`, `grapevine_weekly_open`, `lavina_weekly_open`,
`phone_access`, `meetings`, `spotlight`, `writers_archive`, `links`, `library`, `digest`. Each one is below
(`store_offers:` is 3.4b; `booth:`, the booth display, is 3.14; `games:` is 3.14b; `writers_archive:` is with `spotlight:` in 3.10;
`grapevine_weekly_open:` is with `lavina_weekly_open:` in 3.7), then the other files
(3.15–3.20). Every example says what
happens and where it shows. Examples marked "checked" were run through the site's own code on the real file
(October 2, 2026).

### 3.1 `site:` — names, addresses, contact

| Key | Today | What it does and where it shows |
|---|---|---|
| `title` / `title_es` | `"Grapevine / La Viña"` | The site name in the browser tabs: `Monthly digest · Grapevine / La Viña — NETA 65` on `/digest/`, `Resumen mensual · Grapevine / La Viña — NETA 65` on `/es/digest/` (since round 43 not after a page's name that already says both magazines: `AA Grapevine & La Viña events, Northeast Texas · NETA 65`); the home page tab `Grapevine / La Viña — AA committee, Northeast Texas Area 65`; link previews (`og:site_name`); the share buttons on `/share/` and `/monthly/YYYY-MM/`; Tracker printouts; the site's name (`title`) in the structured data for search engines on every page (schema.org `WebSite`). The monthly e-mail's subject and masthead always use `title` (subject: `Grapevine / La Viña — September 2026 digest · Resumen de septiembre de 2026`). |
| `committee` / `committee_es` | `"NETA 65 Grapevine & La Viña Committee"` / `"Comité de Grapevine y La Viña de NETA 65"` | The footer of every page (`© 2026 …`); the committee meeting's title: `<committee> Meeting` / `Reunión del <committee_es>` (on `/events/`, in the calendar feeds); the monthly poster; the orientation slides; the committee in the structured data for search engines on every page (schema.org `Organization`: `committee` as its name in both languages, `committee_es` as its other name) and the organizer search engines see for the committee's own events on `/events/`; the monthly e-mail's footer and **From name**. Write the Spanish so it reads well after "Reunión del". |
| `area` / `area_es` | `"Northeast Texas Area 65"` / `"Área 65 del Noreste de Texas"` | `/about/`: the small heading above "Our committee" (#committee) and the text of the Area website link (#contact); the committee's parent organization in the structured data for search engines (`area`, every page); the organizer search engines see for the Area's own events on `/events/` — an assembly, an ACM, its town hall, its GSR/DCM orientations (`area` / `area_es`). |
| `url` | `"https://grapevine.neta65.org"` | The site's full address for feeds, QR codes, share links, calendar files, presentations and e-mail links. **On GitHub the build uses the address GitHub Pages reports instead**, so a renamed repository or a custom domain is picked up by itself. This value is used by a build on a computer and in the Code check, by the sync scripts, and by the pages and the e-mail when that lookup fails. A custom domain is set by NETA65 (admin): see README §12. It is the committee's own address, **grapevine.neta65.org**, since December 29, 2026 (the owner: "lets not show github url"): the posters, the handouts and the QR codes print it, so **never put the github.io address here**. The weekly link check builds for, and reads the root robots.txt of, the address GitHub Pages reports (the robots.txt look is skipped for a custom domain; this value is used only when that lookup fails), and `docs/user-site/` must name this value's address (a test compares them: README → "Search engines"). |
| `repository` | `"https://github.com/NETA65/aagrapevine"` | `/status/`: the **Actions** button and the "how to add an event" link. On GitHub the repository the build runs in wins. |
| `timezone` | `"America/Chicago"` | **Keep it.** The sync scripts, the build (since October 2026: `TZ` in `eleventy.config.js`, used by the page templates and the shared time module `eleventy/central-time.js`), the pages' live scripts (`window.SITE.tz`: countdowns, "today" checks) and `/build.json` (what the Morning check reads) use it; a name that is not a time zone, or none, means America/Chicago everywhere. Since round 39 the monthly e-mail, the booth display's downloader, the posters' share pictures and the weekly open meetings' words follow it too (`tests/test_r39_site_zone.py` keeps any other code from naming the zone itself; a comment or a docstring may name it, and so may an ops tool's own browser on this computer, `timezone_id=` in `scripts/ops/`). But the workflows' schedules and their `TZ=America/Chicago` lines (`morning.yml`, `update.yml`, `monthly-digest.yml`: the morning goal, the data commits' dates, the digest's day), and the words the pages write by hand — hundreds of "Central" / "hora del Centro" in `src/_i18n` and the settings' own texts — still say Central time, so another value would make them disagree by hours and need all those words changed. |
| `morning_goal` | `"05:30"` | The time (Central, 24-hour) by which the Morning check wants the new day and both daily quotes on the site. `/status/` compares each morning with it. `"5:30"` and `"5:30 AM"` work too; an unreadable value means 05:30. It does **not** move any schedule or the morning alarm ([automation-and-troubleshooting.md](automation-and-troubleshooting.md)). The workflow's name in the Actions list, *Morning check (new day by 5:30 AM)*, says this time too: after a change, also change that `name:` in `.github/workflows/morning.yml` (and in `tests/test_run_names.py`, which pins it). |
| `contact_email` | `"grapevine@neta65.org"` | The footer's mail button on every page; the About page contact buttons; the Accessibility feedback button; the "ask for access" buttons on `/bulletin/`, `/events/`, `/photos/`, `/documents/`; "Questions? Write to the committee" under the Grapevine meetings list on `/meetings/`; "Email the committee" on `/published/`; the `/share/` poster; the 404 page; the RSS feed; the GV/LV report; `{live:email}` in the presentations; the monthly e-mail's footer and Reply-To; the committee's e-mail in the structured data for search engines (every page); since October 2026 the address of the story recorder's **Email it to the committee** (the device report under *Having trouble? Check this device*, `/contribute/#record`: it opens the member's own e-mail app; nothing goes until the member sends it). Also used when `meeting: chair_email` is empty. |
| `area_website` | `"https://neta65.org"` | The footer button (it shows the host name, "neta65.org") and the About page link; the Area's address in the structured data for search engines (the committee's parent organization, and the organizer's address for the Area's own events on `/events/`: an assembly, an ACM, its town hall, its GSR/DCM orientations). Checked by the weekly link check. |
| `committee_page` | `"https://neta65.org/trusted-servants/grapevine-la-vina/"` | `/about/#committee`: the "Our page on neta65.org" link; in the structured data for search engines (every page) the committee's `sameAs`, the page that says who we are — since round 51 one of two, with the committee's own e-mail group (`links: google_group`, while it is set; 3.11). Never the magazines' accounts nor La Viña's WhatsApp group: those are AA Grapevine's and La Viña's own. Checked by the weekly link check. |
| `search_engines:` `bing_verification` / `yandex_verification` | `""` / `""` | Optional (since October 2026). The code Bing Webmaster Tools or Yandex Webmaster gives for its "HTML Meta Tag" ownership check — only the `content="…"` part. While one is filled in, the home page (English and Spanish) carries `<meta name="msvalidate.01" content="…">` / `<meta name="yandex-verification" content="…">`. Not needed when Bing imports the site from Google Search Console (README → "Search engines", step B). Google's own check is a file, not a setting (`src/pages/google-site-verification.11ty.js`). |
| `search_engines:` `indexnow_key` | `"b815257cc8be9517930fd5dc42e22363"` | IndexNow (since October 2026): after each publish, Website update tells Bing, Yandex and the other IndexNow engines (not Google) which pages changed — only those. The build publishes the key as `/<key>.txt` (`src/pages/indexnow-key.11ty.js`), which is how the engines check that the list comes from this site, so it is **public on purpose** (not a GitHub secret). 8 to 128 letters, digits or dashes; a new one: `python -c "import secrets;print(secrets.token_hex(16))"`. Empty (`""`) or not a valid key: no key file, and IndexNow is off (the run summary says so). After a change of key the first send may answer HTTP 403 until the new file is live; the next publish sends its own list. |
| `search_engines:` `ai_training` | `"allow"` | Since round 35 (November 2026): may companies use the site's pages to **train** their AI models? The committee's choice (README → "Search engines", step D; the recommendation stays `"allow"`). `"allow"` (the default): the site's `robots.txt` (`src/robots.njk`) is its three lines, everything allowed. `"disallow"`: it adds one `Disallow: /` group for each AI-training crawler or token — OpenAI's GPTBot, Anthropic's ClaudeBot, Google-Extended and Applebot-Extended (Google's and Apple's training choices), Common Crawl's CCBot, Meta's meta-externalagent — and the shared "no AI training" line `__usage_ai-training`. It keeps the site in search results and AI answers either way: Google Search with its AI Overviews and AI Mode, Bing and Copilot, and ChatGPT's, Claude's and Perplexity's search tools still read every page (their crawlers follow the `User-agent: *` group); one side effect, Google-Extended also keeps the site out of the Gemini apps' answers that quote web pages. Read as written, trimmed, in any capitals; any other value builds as `"allow"` and gives an `[seo]` build warning (the Code check shows a red ✗). The old optional block in `docs/user-site/robots.txt` never reaches this site (it is read only for the sites under neta65.github.io). Check the result at `https://grapevine.neta65.org/robots.txt` after the next Website update. |

> **Removed in October 2026:** `default_lang` and `languages`. No code read them: the two languages are built into
> the site (`src/_data/languages.js` and the `/es/` addresses). A copy of the file that still has them works the
> same.

Examples:

```yaml
site:
  committee_es: "Comité de Grapevine y La Viña del Área 65"
```
→ After the push run, every Spanish page's footer reads `© 2026 Comité de Grapevine y La Viña del Área 65`,
and the meeting is titled `Reunión del Comité de Grapevine y La Viña del Área 65` on `/es/events/` and in
`/es/events.ics`.

```yaml
  contact_email: "new-address@example.org"
```
→ Every place in the table above uses the new address at the next build (the monthly e-mail at its next
send). The chair's buttons and links ("Email the chair" on `/meetings/`, the others listed under
`chair_email` in 3.2) do **not** change: they use `meeting: chair_email`, which today has its own value (the
same address). Change that line too, or empty it so it follows `contact_email`.

> **Not in this file:** the committee tagline used in link previews and the RSS feed (`site.tagline`), and
> the description search engines show (`site.description`, the default; most pages have their own, a
> `….meta_desc` key), are texts in `src/_i18n/` ([translations.md](translations.md)). The name of the
> installed app ("Grapevine / La Viña — NETA 65", short "GV/LV 65") is written in `src/pages/manifest.11ty.js`
> ([pages-and-code.md](pages-and-code.md)).

#### Featured videos: `listen:`, `watch:`, `about_videos:` and `media:`

These sit inside `site:`. Each takes a YouTube id: the last part of `youtube.com/watch?v=<id>` or
`youtube.com/shorts/<id>`.

```yaml
  listen:
    sidebar_short: "0uyVPlTcSeI"            # from youtube.com/shorts/0uyVPlTcSeI
    sidebar_short_title: "Grapevine Get The App!"
```
→ `/listen/` and `/es/listen/`: the card beside the top banner (below it on phones) shows this Short in an
upright player, with its caption (default "AA Grapevine") and the two app buttons (`links.gv_apps` and
`links.lv_apps`; La Viña's first on the Spanish page).

```yaml
  watch:
    hero_video: "_mjB6hXYHn4"
    hero_video_title: "Victor E. is back"
```
→ `/watch/` and `/es/watch/`: the card beside the top banner (below it on phones) shows this video, with its
title and summary from the channel's list (a Short plays upright and links "All Shorts"; a weekly open meeting's
recording or a podcast episode links to that kind alone, which the list hides by default). The card is **hidden
while this video is the page's "Latest video"** (the newest of the kind *video* — a story or an ASL share, since
round 41), because that one is already the first block of the page. There is no setting for which kinds the list
shows by default: videos and Shorts, the weekly open meetings and the podcast episodes a chip away (the owner's
choice of round 41 — [automatic-sources.md → YouTube](automatic-sources.md)).
`hero_video_title` is used only while the video is not in the channel's list yet; meanwhile the card links
to YouTube. Once the video is listed, the card takes the list's title and links to the videos below.

> **Note:** the file says "Delete these lines to hide it". The page does hide the card, but the tests
> `Listen.test_config_has_the_short` and `Watch.test_config_has_the_video` in `tests/test_read_media_asides.py`
> expect both ids (exactly 11 characters). Deleting them, or a 10- or 12-character id, turns **Code check**
> red. **Website update** still publishes the change: these tests judge your settings, not the code, so it leaves
> them to the Code check (`CONTENT_TESTS` in `scripts/ops/gate_tests.py`, since October 2026). If you really want the
> card gone, change the test too (in the same commit, or the next), so the Code check is green again.

```yaml
  about_videos:
    - id: "V3RzyHdgQCY"
      pub: gv
      media: "gv-twelfth-step-tools"
      title: "AA’s Twelfth Step Tools: Grapevine and La Viña"
      tr:
        title: "Herramientas de AA para el Paso Doce: Grapevine y La Viña"
        summary: "Una mirada a lo que son Grapevine y La Viña …"
```
→ `/about/#videos`: one card per entry, the page language's magazine first — and the same videos, compact (the
player, the magazine, the language and length, the title; no summary), on the GVR / RLV corner (`/gvr/`, under
*Ideas for your home group*, beside *Did you know?*). Per entry:

| Key | Meaning |
|---|---|
| `id` | The YouTube id (6–20 letters, digits, `-` or `_`; anything else: the entry is skipped). |
| `pub` | `gv` or `lv`. Left out: the magazine the channel's list gives. |
| `title` | Replaces the channel's title (for example one written in capitals). **Needed** while the video is not in the channel's list yet, or the entry is skipped. |
| `tr.title`, `tr.summary` | Our own translation, shown under the original on the other language's page. Without `tr`, the machine translation is shown and marked as such. |
| `media` | (Since November 2026.) The name of the committee's own copy of the video in `media:` below. The card then plays that file from the committee's Drive in **Google Drive's own player** (since November 29, 2026): until the visitor presses **Play** it shows the site's picture of the video, its title and length and a Play button — nothing loads from Drive or YouTube before —, then Drive's player in the same box (one click starts it); under it the line "If the player doesn't load, open it in Google Drive.", and under the card "Watch on YouTube", "Open in Google Drive" and its credit line. The booth display plays the same file. Without `media` (or with a name `media:` does not have) the card keeps YouTube's privacy-enhanced player. |

The summary and the length come from the channel; the channel's sign-off ("Thank you for watching… https://…")
is cut. To add a third video, copy an entry (from `- id:` down), change `id` and `pub`, give `title` if
the channel has not listed the video yet, and rewrite the copied `tr` lines for the new video (or delete
them: the marked machine translation is then shown). Delete an entry to hide it.

```yaml
  media:
    lv-su-historia:
      kind: video                      # video or audio
      drive: "12fuPZ66YHsrRelLpDYyf_paYDMp8HJIe"   # the long part of its Drive link
      youtube: "Bqb1FP0lx1E"           # the same video on YouTube ("Watch on YouTube"); optional
      lang: es                         # the language spoken in it
      pub: lv                          # gv or lv
      seconds: 488                     # its length
      mb: 32.4                         # its size in MB (said under the player while Data saver is on)
      width: 1280                      # its picture's size
      height: 720
      burned_in: en                    # subtitles that are part of the picture, if any
      title: { en: "…", es: "…" }
      credit: { en: "Video © AA Grapevine, Inc. (La Viña)", es: "…" }
      poster: "/assets/img/media/lv-su-historia.webp"   # its still picture, a file of the site
      captions:
        - { lang: es, label: "Español (automáticos)", src: "/assets/captions/lv-su-historia.es.vtt", automatic: true }
```
→ the committee's own videos and audio, kept in its shared Drive folder `booth/Media/` (the original files) and
**played by Google Drive's own player** (`https://drive.google.com/file/d/<drive>/preview`, inside the page). The
site never copies them: they are not in the repository, not in the published site and not in a booth's offline copy.
Used by `about_videos` (`media:` above), the booth display (the booth folder's **Media** folder: one slide per file,
with these words instead of the file's name — [Booth display §7.11](booth.md#711-the-media-folder-streamed-from-drive-never-copied))
and the presentations. Each entry's name (`lv-su-historia`) is yours to choose; it is what `about_videos` names.

**Why Drive's own player (since November 29, 2026 — the owner's choice).** Until then the pages and the booth asked
Drive for the file itself (`drive.usercontent.google.com/download?…`) to play it in the site's own player. Drive
refuses that from another site: it answers every such request with an error page (Chrome calls it
*ERR_BLOCKED_BY_ORB*), so those players never played. Drive's own player may be shown on any site, and it streams
the file from the committee's Drive, in a quality that suits the connection. What that means:

- **Nothing loads until Play.** The cards show the site's picture, the title and length and a **Play** button; one
  click puts Drive's player in its place and starts the video (Drive's audio player waits for its own ▶). The booth
  shows the picture and Play too — it never plays one by itself ([Booth display §7.11](booth.md#711-the-media-folder-streamed-from-drive-never-copied)).
- **Captions** show only if the file has them **in Drive** (below: add our `.vtt` there); the Aa panel's **Video
  captions** and the booth's **Captions** setting cannot reach Drive's player.
- **A presentation** can't start or stop the player at a chosen part — its notes say where to start (drag to it) and
  when to stop — and the presenter view's **K** key can't play or pause it.
- **Keep every file shared "Anyone with the link"** (as the folder): Drive's player then plays it for anyone. A file
  shared more narrowly shows Drive's "You need access" page in the box instead.

| Key | Meaning |
|---|---|
| `kind` | `video` or `audio`. Anything else, or no `drive`: the entry is not used. |
| `drive` | The file's Drive id: in its link `drive.google.com/file/d/<id>/view`. Share the file like the folder ("Anyone with the link"). |
| `youtube` | Optional: the same video's YouTube id — "Watch on YouTube" under the cards. |
| `lang`, `pub`, `seconds`, `width`, `height` | The language spoken in it (`en` / `es`), the magazine (`gv` / `lv`), its length in seconds (the cards' and the booth's "▶ Play · 5:16"; how long the booth holds a slide whose player a visitor started, plus 20 s), its picture's size in pixels. |
| `mb` | The file's size in MB, as Drive shows it. While the visitor's **Data saver** is On, a line under the card's player says it ("It plays in Google Drive's player: up to about 109 MB of data at its best quality"): Drive picks the quality by the connection, up to the file's own. Left out: no such line. |
| `burned_in` | The language of subtitles that are part of the picture (La Viña's video has English ones): the cards say "English subtitles", and the booth plays it in that language's mode too. |
| `title`, `credit`, `issue` | In both languages. The credit line shows under the cards and on the booth's slide; `issue` (an audio story's issue, "La Viña, January–February 2020") on the booth's slide. |
| `poster` | Its still picture, a file of the site (`src/assets/img/media/…`): the card's picture until Play (and on paper), the booth slide's (for the audio story, the issue's cover). |
| `captions` | Caption files of the site (`src/assets/captions/*.vtt`), each with its language and label (`automatic: true` for YouTube's automatic ones, tidied by hand). **Since November 29, 2026 Google Drive's player does not show them**: it shows only the caption tracks the file has in Drive. Kept here (and in the repository) as the files to add in Drive — see "Add the captions in Drive" below. |

**Replace a file:** put the new one in `booth/Media/`, share it ("Anyone with the link"), and write its new id in
`drive` (then add its captions in Drive again). **Add one:** a new entry, its picture in `src/assets/img/media/`.
**Drive's daily limit:** Google limits how often one file may be played or downloaded in a day; a video played very
often may be refused for the rest of that day — Drive's player then says so in the box, and the line under it ("open
it in Google Drive"), "Watch on YouTube" and the booth's **Skip** still help.

**Add the captions in Drive** (once per video, on a computer, signed in to Google as the file's owner or an editor):

1. Get the caption file: on GitHub open `src/assets/captions/` → the video's file (`gv-twelfth-step-tools.en.vtt`,
   `lv-su-historia.es.vtt`) → **Download raw file**.
2. Open the video in Google Drive (its `drive.google.com/file/d/<drive>/view` link — the cards' "Open in Google Drive").
3. Click **⋮** (More actions) at the top right → **Manage caption tracks** → **Add new captions tracks** → **Upload
   a file** → choose the `.vtt`.
4. Pick its language, give it the name people will see (the entry's `label`: "English", "Español (automáticos)") →
   **Upload**.

Drive's player then has a **CC** button with that track, on the pages and at the booth alike: visitors turn it on
there. Changing our `.vtt` later means uploading it again in Drive.

### 3.2 `meeting:` — the committee meeting

The next date, the countdown and every list of dates are worked out from this block when the site is
built, so they stay right even on a day the daily sync fails.

| Key | Today | Accepted values, and what happens if it is wrong |
|---|---|---|
| `week_of_month` | `3` | `1`–`5`, or `-1` for the last one (`"3"` in quotes works). `5` = only months that have a fifth one. **Words such as `"third"` or `"2nd"` are not read here**: the meeting silently stays on the 3rd. |
| `weekday` | `"wednesday"` | An English or Spanish day name, any capitals, with or without the accent: `Wednesday`, `miércoles`, `miercoles`, `jueves`, `sábado`. **Plurals (`"Wednesdays"`) and short forms (`"Wed"`) are not read here**: silently Wednesday. |
| `start` | `"19:00"` | Central time. `"19:00"`, `"7:00 PM"`, `"7pm"`, `"7 p.m."`, `19`, `"19h00"`, `"19.30"` all work. Unreadable (`"noon"`, `"25:00"`, `"13pm"`): 19:00. |
| `end` | `"20:00"` | Same forms. Missing or unreadable: one hour after the start. An end earlier on the clock than the start and at most 12 hours later, such as `"22:00"`–`"01:00"`, is the **next morning** everywhere since October 2026: the sync, every page ("10:00 PM – 1:00 AM CDT"), the calendar files, both countdowns (the home page's and the one on `/meetings/`) and the e-mail digest. An end further back (`"19:00"`–`"08:00"`), or the same as the start, still gives one hour. |
| `platform` | `"Google Meet"` | What the pages call the place, in every sentence about the committee meeting: "Join on Google Meet", "Monthly on Google Meet", "on Google Meet" in the calendar text, the meta description, how to join, the share kit's announcement, the presentations' closing slide, the home card, `/events/`, the `/share/` poster, `/gvr/`, the GV/LV report's committee-meeting lines. Left out (or empty): Zoom — so keep this line while the link is a Google Meet one. A meeting that is over says "online" instead, with no link or code, in the calendar files and on the monthly toolkit (the meetings up to November 2026 were on Zoom), as the monthly e-mail and the Area report do. The phone dial-in section and the two weekly open meetings always say Zoom: those are Zoom's own. |
| `online_url` | `"https://meet.google.com/rva-tmst-vdb"` | The link to join: every **Join** button (home, `/meetings/`, `/events/`), "Copy Google Meet link", the calendar description and its place, the presentations. The same room as our Grapevine Meeting ([3.3](#33-recurring_events--things-held-every-month)). An older file's `zoom_url:` line is still read when there is no `online_url:`. For a Zoom link, copy the whole link from Zoom: its `pwd=` part is a token, not the passcode. |
| `meeting_id` | `"rva-tmst-vdb"` | What people type into the app: `/meetings/` "How to join", the poster, the calendar text. With letters (a Google Meet **meeting code**) the pages say "Meeting code" and its Copy button copies it as written; with digits only (a Zoom ID, `"815 9593 1777"`) they say "Meeting ID", the Copy button copies the digits, and the meeting gets tap-to-call links on `/accessibility/#phone`. A test requires a Google Meet code (`abc-defg-hij`) or nothing, or 9–11 digits when the link is a Zoom one. |
| `oiaa_listing` | `"https://aa-intergroup.org/meetings/neta-65-grapevine-la-via-committee/"` | Our listing in the meeting directory of the Online Intergroup of Alcoholics Anonymous (OIAA, [aa-intergroup.org](https://aa-intergroup.org/meetings/)), the worldwide directory of online AA meetings (since December 2026). **One** listing covers both our meetings in this room: the committee meeting and the Grapevine Meeting ([3.3](#33-recurring_events--things-held-every-month)). `/meetings/` and `/es/meetings/` link it at the foot of **both** meetings' *How to join* card, each naming the meetings it is about: the committee meeting's "This meeting and our Grapevine Meeting are also listed in the meeting directory of the Online Intergroup of Alcoholics Anonymous (OIAA), with online AA meetings from around the world.", the Grapevine Meeting's "This meeting and our committee meeting are also listed …", then the link **See our listing on OIAA ↗** (in Spanish *Ver nuestra página en OIAA (en inglés)*: the listing is in English); on paper the address prints on its own line under it. While the Grapevine Meeting is not on `/meetings/` (its `recurring_events` entry gone, `enabled: false`, or no date to come) the committee meeting's card says "This meeting is also listed …" by itself. Copy the whole `https://` address of the listing from the browser. Empty (`""`) or left out: no line at all. Anything that is not one `https://` address (an `http://` one, words) shows no line either; `www.…` gets its `https://`. If the listing moves or OIAA gives the meeting a new address, change it here. The listing's own text is kept on OIAA's site: when a meeting ends, moves to another room or changes its day or time, ask OIAA to update it too. |
| `passcode` | (none) | Google Meet has no passcode, so the line is gone: no Passcode line anywhere. For a meeting on Zoom: `/meetings/`, the poster, the calendar text, the Area report's *Next committee meeting* (with `meeting_id`); a passcode with letters means phone callers need a numbers-only one ([3.8](#38-phone_access--joining-by-phone)). The reminder inside a downloaded calendar file never shows it: only the event's title ([Flyers and events §11.3](flyers-and-events.md#113-what-goes-into-the-calendar-files)). |
| `chair_title` / `chair_title_es` | `"Grapevine / La Viña Chair"` / `"Coordinador(a) de Grapevine / La Viña"` | The heading of the chair card on `/meetings/`; the chair's title in the Area report ("Prepared by: …", `/monthly/#report` → **For: Area**). |
| `chair_email` | `"grapevine@neta65.org"` | The "Email the chair" button and the address on the chair card of `/meetings/`; the chair's address on `/gvr/` (also in *Pass it on*: the welcome message and the handover sheet, `#pass-it-on`); "Write to the chair" on `/digest/` and `/whats-new/` (to ask for the monthly e-mail); the chair's address on `/accessibility/#phone` (for anyone who cannot join our meetings online: Google Meet has no number to call); the Area report's invitation to the districts. Empty: `site.contact_email`. |
| `note` / `note_es` | "All AA members are welcome to attend. No registration required." / "Todos los miembros de AA pueden asistir. No hace falta registrarse." | Who may come, in a line (since October 2026): the first sentence of the *Who can come* card on `/meetings/` (`note_es` on `/es/meetings/`), the end of the meeting's calendar descriptions (`/events.ics`, the Google and Outlook links, the home page's add-to-calendar) and the Area report's *Next committee meeting*. Write both: without `note_es` the Spanish pages show the English line (the entries in `data/site/events.json` get a machine translation). |
| `skip_dates` | `[]` | Meeting days that do not happen, `["YYYY-MM-DD", …]`. Only that month's real meeting day counts; any other date is ignored and reported. |
| `flyer_match` | `"committee meeting *[-–—] *(flyer\|guest speaker)"` | Finds the meeting's flyers on our Drive (the `flyers` folder only): "Committee Meeting - flyer" is every meeting's, "January 2027 Committee Meeting - guest speaker" is January's. The flyer shows on the meeting's `/events/` card ("View flyer") and goes into its calendar entry. See [The meeting's flyers](#the-meetings-flyers-flyer_match) below. |
| `speaker_until` | `"19:30"` | When the guest speaker's part ends (24-hour, Central) — on a night without one, when the topic sharing ends. The meeting's calendar text (also behind the Events page's add-to-calendar) then says "The guest speaker's part ends by 7:30 PM; then coming events, workshop requests, special offers, magazine topics and GVR and RLV sharing until 8:00 PM." It must be between `start` and `end`; anything else is left out, with a Settings problem. |
| `speakers` | 12 blocks, Jan 20 – Dec 15, 2027 | The guest speakers, one block per meeting: see [The guest speakers](#the-guest-speakers-speakers) below. |

Examples (checked; "today" = October 2, 2026):

| You write | Result |
|---|---|
| Today's block: `3`, `"wednesday"`, `"19:00"`–`"20:00"` | Next dates Oct 21, Nov 18, Dec 16, 2026, then Jan 20, 2027. Rule line "Every third Wednesday of the month" / "Cada tercer miércoles del mes"; time "7:00 – 8:00 PM" / "7:00–8:00 p. m." |
| `skip_dates: ["2026-12-16"]` | December's meeting disappears from the home page, `/meetings/`, `/events/`, the calendar feeds, the toolkit and the presentations. |
| `skip_dates: "2026-12-16"` | The same: one date without brackets works. |
| `skip_dates: ["2026-12-17"]` | Nothing is skipped. Run summary: *config/site.yml meeting: skip date “2026-12-17” is not the 3rd Wednesday of its month — ignored (that month's is 2026-12-16)* |
| No `skip_dates`, but a Drive flyer `2026-12-16 Committee Meeting - flyer - CANCELLED.png` | Nothing is skipped: a flyer never calls the committee meeting off (since round 39). Run summary: *config/site.yml meeting: the flyer “2026-12-16 Committee Meeting - flyer - CANCELLED.png” says CANCELLED, but a committee meeting is called off only with meeting.skip_dates — add "2026-12-16" there (the meeting of 2026-12-16 still shows)* |
| `weekday: "jueves"`, `week_of_month: 2`, `start: "18:00"`, no `end` | Every 2nd Thursday, 6:00–7:00 PM: Oct 8, Nov 12, Dec 10. |
| `week_of_month: -1`, `weekday: "monday"` | The last Monday: Oct 26, Nov 30, Dec 28. |
| `start: "7pm"`, `end: "6pm"` | 7:00–8:00 PM (the end is not after the start, and 23 hours later is no overnight end: one hour). |
| `weekday: "Thursdays"`, `week_of_month: "second"` | **Still the 3rd Wednesday**, with no Settings problem: neither value can be read here. |

Where the meeting shows:
- **Home** `/` and `/es/`: the "next committee meeting" card with the countdown, date, time, platform, rule
  line, **Join** button and add-to-calendar (and, from January 2027, that meeting's guest speaker).
- **`/meetings/#committee-meeting`**: the countdown with Join; "How to join" (the meeting code with its copy
  button and "Copy Google Meet link"; on Zoom it would be the Meeting ID and Passcode, and "Join by phone");
  "Upcoming dates"; the chair card; the guest speakers (below).
- **`/events/`** and the calendar feeds **`/events.ics`**, **`/es/events.ics`**: one card or calendar entry
  per month, through `events_until`'s month (December 2028; at least a year ahead —
  [3.3](#how-far-ahead-events_until)), each with that date's guest speaker and flyer.
- **`/share/`** (the poster), **`/accessibility/#phone`** (that it has no number to call while it is on Google
  Meet), **`/gvr/`** (also *Pass it on*: the welcome
  message names the next meeting and moves on by itself after each one; the handover sheet prints the rule and
  time), **`/orientation/`** (the
  `{rule_lc}` and `{time}` placeholders, [3.18](#318-configorientationyml--gvr--rlv-101)), **`/about/`**,
  **`/monthly/`** (toolkit, posters, messages), **`/digest/`** and the monthly e-mail, the GV/LV report (the
  district report, and the Area report's committee meetings, worked out from the rule with the skip dates), and
  the presentations (`{live:meeting_next}`, `meeting_rule`, `meeting_time`, the meeting's link and code, the next
  guest speaker; the committee meeting deck's *Agenda & notes* uses the same dates:
  [presentations.md](presentations.md#322-the-chairs-paperwork-agenda--notes)). (The search lists the Meetings
  page, not each meeting.)
- **`/games/bingo/`** (since November 2026): the bingo cards' committee-meeting square ("3rd Wednesday of the month,
  7 – 8 PM Central, Google Meet") and their *Meetings & contact* strip, with `chair_email` as the cards' e-mail address
  ([Bingo cards](bingo.md)).

> **Note — the rest of the words are the site's own.** After `note`, the *Who can come* card goes on with
> `committee.meeting.who_text` in `src/_i18n/committee.json`, and the calendar text starts with
> `committee.meeting.cal_desc` ("… committee meeting on {platform}."; once that meeting is over,
> `committee.meeting.cal_desc_online`: "… committee meeting, online."). To change those words, see
> [translations.md](translations.md).

> **The link and the code are public.** The meeting's link and meeting code are printed on `/meetings/`, in the
> calendar files, on the `/share/` poster and in the presentations, for anyone to read, and so are the weekly open
> meetings' Zoom IDs and passcodes. That is normal for an open AA meeting, which anyone may attend. Google Meet has no
> passcode, so the protection is the host's: in the meeting's **Host controls**, people who were not invited should
> have to **ask to join**, so that the host lets each one in (and can remove a participant or end the meeting for
> everyone). On Zoom it is the **waiting room** and the same host controls; changing a passcode is no protection, as
> the site publishes the new one at its next build.

> **Before you change the day or the time:** the presentations (`committee-meeting.yml`,
> `orientation-workshop.yml`, `information-workshop.yml`, and the Grapevine Meeting's `grapevine-meeting.yml`)
> also say "Every 3rd Wednesday", "first Wednesday" (the Grapevine Meeting), "second Saturday" with the CityWide
> booth's hours and "4th Thursday" (La Viña's workshop) in their own words, about 30 lines in
> `config/presentations/`. Search those files for the old words ("3rd Wednesday", "third Wednesday", "first
> Wednesday", "second Saturday", "4th Thursday", "fourth Thursday") and edit them too
> ([presentations.md](presentations.md)).

#### The guest speakers (`speakers:`)

From January 20, 2027, every committee meeting opens with a guest speaker. The committee meeting is **not a
business meeting** (no minutes, reports, treasurer or old and new business). The evening: at 7:00 a moment of
silence, the Serenity Prayer, the speaker's welcome and the topic's introduction; at about 7:02 the talk (about 20
minutes); at about 7:22 questions; the speaker is thanked and done **by 7:30** (`speaker_until`); from 7:30 to
8:00 coming events and workshop requests, special offers (the stores' current offers, both Books of the Month,
Carry the Message), magazine topics (this month's issues, the next themes and deadlines) and GVR and RLV sharing
(experience, not reports); at 8:00 the Responsibility Statement; then the parking lot, an open "meeting after the
meeting" for whatever is on your mind. November 18 and December 16, 2026 have no guest speaker: the chair
introduces a topic and members share on it until 7:30, then the same second half. One block per meeting, at the
end of `meeting:`:

```yaml
  speakers:
    - date: "2027-01-20"            # a meeting day: that month's 3rd Wednesday, not a skip date
      name: "Rick W."               # first name and last initial ONLY
      confirmed: true               # for the chair (the pages never say which are confirmed)
      position: "Past delegate, Area 65 Northeast Texas (Panel 73); past chair of the Conference Committee on Grapevine and La Viña"
      position_es: "Ex delegado del Área 65 Noreste de Texas (Panel 73); ex coordinador del Comité de la Conferencia sobre Grapevine y La Viña"
      topic: "Grapevine as a Twelfth Step tool: …"
      topic_es: "Grapevine como herramienta del Paso Doce: …"
```

| Key | What it does |
|---|---|
| `date` | The meeting, `"YYYY-MM-DD"`. It must be a meeting day by the rule (the 3rd Wednesday) and not one of the `skip_dates`. |
| `name` | A first name and a last initial: `"Rick W."`, `"Mary Jo K."`, `"José Luis M."`. Never a full last name, an e-mail address or a phone number (anonymity: the site is public, and so is this file on GitHub). |
| `position` / `position_es` | Their service position, in a line. Write both: the missing language shows the other one's words. |
| `topic` / `topic_es` | The talk's topic. The same: write both. |
| `confirmed` | `true` once the speaker said yes. For the chair only: every speaker in the list is on the site, confirmed or not, and the pages never say which. While a speaker of the next **45 days** is not `confirmed: true`, the Actions run summary lists, under *Reminders*: *config/site.yml meeting: the guest speaker for 2027-02-17 (Carlos D.) is not confirmed yet — once they say yes, set confirmed: true (or change the speaker).* |

Where the speakers show — the name, the position and the topic, never `confirmed`:
- `/meetings/`: the next meeting's speaker, "How the evening runs" (7:00 opening · 7:02 guest speaker · 7:22
  questions · 7:30 events, offers, topics and sharing · 8:00 close, then the parking lot) and the year's speaker
  schedule (date, name, position, topic); a date without a speaker shows "What happens at our committee meeting"
  instead (its second step, "Guest speaker": most months a speaker until 7:30, and without one, as that night, the
  chair's topic and the members' sharing; then the same second half, in six steps);
- the home page's next-meeting card and each committee card on `/events/` ("Guest speaker: Rick W.");
- each meeting's calendar entry (`/events.ics`, the Google and Outlook links, the downloaded `.ics` file): "Guest
  speaker: Rick W. — <position>", "Topic: “…”" and "The guest speaker's part ends by 7:30 PM; then coming events,
  workshop requests, special offers, magazine topics and GVR and RLV sharing until 8:00 PM.";
- the `/monthly/` toolkit, posters and messages, the GV/LV report, the booth display and the committee meeting's
  presentation (its speaker slides, agenda rows and paperwork).

Never in what search engines read (the committee meeting has no structured data at all) and never in a calendar
reminder (its words are the meeting's title only). A meeting with no block simply has no guest speaker; its title,
its times (7:00–8:00 PM) and its calendar entry's id stay the same either way.

A block with a mistake is left out (the rest still shows), and the run summary shows a **Settings problem**
(checked):
- `date: "2027-01-21"` → *speaker “Bad D.”: 2027-01-21 is not the 3rd Wednesday of its month — left out (that
  month's meeting is 2027-01-20)*
- `name: "Pat Example"` → *speaker “Pat Example” (2027-02-17): the name must be a first name and a last
  initial, like "Rick W." — left out*
- a second block for a date → *speaker “Dup D.”: 2027-01-20 has a speaker already (“Ann B.”) — left out*
- a skip date → *speaker “Greg G.”: 2027-03-17 is one of the skip_dates (no meeting that day) — left out*
- no `topic` → *speaker “Luke B.” (2027-07-21): no topic — shown without one*

The flyers and the presentation say the same words: when a speaker or a topic changes here, rebuild the speaker
flyers too, and upload the new one ([below](#the-meetings-flyers-flyer_match)).

#### The meeting's flyers (`flyer_match:`)

The meeting's flyers live in the `flyers` folder of our Drive, named so that `flyer_match` finds them:

| File on the Drive | Becomes |
|---|---|
| `Committee Meeting - flyer.png` | every meeting's flyer |
| `January 2027 Committee Meeting - guest speaker.png` … `December 2027 Committee Meeting - guest speaker.png` | that month's meeting's flyer (a month only: it makes **no** event of its own) |
| `Grapevine Meeting - flyer.png` | the Grapevine Meeting's flyer (its own `flyer_match`, [3.3](#33-recurring_events--things-held-every-month)) |
| `Our online meetings - flyer.png`, `2027 Guest Speaker Series - flyer.png` | neither meeting's: they match neither pattern, and have no date (no event) |

A name that starts with a day (`2027-01-20 Committee Meeting - guest speaker.png`) is that meeting's flyer too, but
on any other day it becomes an event of its own: name them with the month. The meeting's slides in `slides/` are
never its flyer (the `flyers` folder only). Upload PNG pictures, one file per flyer: of two files of the same
flyer, the newest wins.

### 3.3 `recurring_events:` — things held every month

Three entries today: `citywide-dallas` (our GV/LV booth at CityWide Dallas, every 2nd Saturday, 5:30–7:30 PM),
`lv-monthly-workshop` (La Viña's own monthly workshop on Zoom, every 4th Thursday, 2–3 PM Central,
`host: "lv"`) and `grapevine-meeting` (our own online Grapevine Meeting, every 1st Wednesday, 7–8 PM Central on
Google Meet, from January 6, 2027 — [below](#our-grapevine-meeting-grapevine-meeting)). The full guide — every key, a series' flyer, how La Viña's own calendar listings merge, every
problem message, and how to add a new detail to these events — is in
[flyers-and-events.md](flyers-and-events.md). The short version:

```yaml
recurring_events:
  - key: "citywide-dallas"          # keep it once published: calendars recognize the event by it
    title: "GV/LV booth at CityWide Dallas"
    title_es: "Mesa de GV/LV en CityWide Dallas"
    week_of_month: 2
    weekday: "saturday"
    start: "17:30"                  # Central time (the table's hours)
    end: "19:30"
    location: "Lovers Lane United Methodist Church, 9200 Inwood Road, Dallas, TX 75220"
    url: "https://citywidedallasaa.org"
    months_ahead: 6
    skip_dates: []
```
→ (checked; "today" = November 26, 2026) Dec 12, 2026, then every 2nd Saturday through Dec 9, 2028 — 25 dates,
through `events_until`'s month ([below](#how-far-ahead-events_until)); without that line the next `months_ahead`
dates: Jan 9, Feb 13, Mar 13, Apr 10, May 8, 2027 —, 5:30 – 7:30 PM Central ("5:30–7:30 p. m." on `/es/`). Each date
gets a card with an "Every month" badge on `/events/` and `/es/events/`, an entry in `/events.ics` and
`/es/events.ics`, a place in the `/monthly/` toolkit and its posters, the search, and — once it has taken
place — the monthly digest. The next date also keeps a place in the home page's "Upcoming events" row (each
series of ours does — but the Grapevine Meeting, below, which has its own card in the home page's hero). A monthly event is never "New" and never in What's New or the RSS feed.

| Key | In short |
|---|---|
| `key` | Short name: letters, numbers, dashes (cut to 32 characters). Missing: made from the title. The same key twice: the second entry is skipped. |
| `title` / `title_es` | At least one. The missing language is machine-translated and marked "auto-translated". |
| `summary` / `summary_es` | Optional. The card shows three lines: keep it to about 100 characters. |
| `week_of_month` | `1`–`5` or `-1`; here words work too: `"2nd"`, `"second"`, `"segundo"`, `"last"`, `"último"`. |
| `weekday` | English or Spanish; plurals work (`"Saturdays"`, `"sábados"`); short forms (`"Sat"`) do not. |
| `start` / `end` | Central time, the same forms as the meeting. An end that is missing or not after the start: one hour — except, as for the meeting, an end at most 12 hours later on the next morning (`"22:00"`–`"01:00"`), which every page, calendar file and the e-mail show as the next morning (since October 2026). |
| `location` | The address. No `location` but an `online_url`: an online-only event ("Online on Google Meet", "Online on Zoom" — the platform comes from the link —, no map). |
| `url` | The "Event details" link. Must start with `https://` or `http://` (a `www.` address gets `https://` added), or be a page of this site starting with `/` (`"/meetings/#grapevine-meeting"`: the pages add the site's address, and `/es/` on the Spanish pages); otherwise it is left out. |
| `online_url`, `meeting_id` | The "Join online" link, and what people type into the app: "Meeting code rva-tmst-vdb" (Google Meet) or "Meeting ID 815 9593 1777" (Zoom) on the card and in the calendars. |
| `contact` | One e-mail address: its own line on the card and in the calendars. |
| `host` | `neta` (us, the default), `lv` (La Viña) or `gv` (Grapevine). |
| `flyer_match` | A pattern that finds the series' flyer on the committee's Drive. |
| `months_ahead` | At least this many dates on `/events/` and in the calendar feeds: 1–24, default 6. With `events_until` ([below](#how-far-ahead-events_until)) every date through its month is listed — more, unless this asks for more still. |
| `starts` | The first date, `"YYYY-MM-DD"` (optional): no date before it anywhere, not even among the past 90 days the calendar files keep. A day that is not one of the rule's days still counts — the rule's next day is the first date, and the run summary says which. **Set it on every new series** (since round 37): without it the rule's dates are counted back before the series began too, so the calendar files' past months list dates that never happened and each gets a page saying it "took place", which search engines may list too (since round 43). |
| `skip_dates` | Months without it: that month's own rule day, `["2026-12-12"]`. |

Unlike `meeting:`, a mistake in one of these keys is always reported. A real mistake skips that one event;
a small slip is corrected. Either way the rest of the site still updates, and the Actions run summary shows
a yellow **Settings problem**, for example (checked; the entry's number and key will be yours):
- `weekday: "Sat"` → *recurring_events entry 3 (tyler-booth): weekday “Sat” is not a day of the week — skipped*
- `skip_dates: "2026-12-13"` on the 2nd-Saturday booth → *… skip date “2026-12-13” is not the 2nd Saturday
  of its month — ignored (that month's is 2026-12-12)*
- `url: "tylerbooth.org/info"` → *… url “tylerbooth.org/info” is not a web address (https://…) or a page of the
  site (/…) — left out*
- `starts: "2026-12-03"` on the 1st-Wednesday meeting → *… starts “2026-12-03” is not the 1st Wednesday of its
  month — the first date is 2027-01-06 (the rule's next day)*

> **Note:** there is no `enabled:` switch. The sync ignores `enabled: false` (only the `/monthly/` pages stop
> working out its months beyond the listed dates), so its next dates would still show on `/events/`, in the
> calendars and in the toolkit. Delete the block to stop an event.

#### How far ahead (`events_until:`)

A line of its own, at the top level just above `recurring_events:`, says until when the committee meeting and every
monthly event are listed on `/events/`, in the calendar files and as the events' own pages:

```yaml
events_until: "2028-12-31"          # every date through this day's MONTH — Panel 77 ends Dec 31, 2028
```

→ (checked; "today" = November 13, 2026) 26 committee meetings (Nov 18, 2026 … Dec 20, 2028), 26 CityWide booths
(Nov 14, 2026 … Dec 9, 2028), 24 Grapevine Meetings (Jan 6, 2027 … Dec 6, 2028) and 20 La Viña workshops (Jan 28,
2027 … Oct 26, 2028 — its six `skip_dates`, Thanksgiving and Christmas week of 2026, 2027 and 2028, left out).

| When | What is listed |
|---|---|
| The month counts | `"2028-12-31"` and `"2028-12-01"` both mean "through December 2028". An unquoted `2028-12-31` works too. |
| The floor | Never fewer than this month and the 12 after it (`MEETING_MONTHS_AHEAD`), so the lists keep rolling a year ahead when the day is near or past: on March 1, 2028, through March 2029. Each monthly event also lists at least its `months_ahead` dates. |
| The cap | Never more than 60 months ahead: `"2208-12-31"` lists through November 2031 (on Nov 13, 2026) and the run summary shows a **Settings problem**: *config/site.yml events_until “2208-12-31” is more than 60 months away — the dates are listed through 2031-11 only (is the year right?)* |
| Not a date | Ignored, as if the line were not there, with a **Settings problem**: *config/site.yml events_until “end of Panel 77” is not a date like "2028-12-31" — ignored (as if it were left out)* |
| Left out (or `""`) | As before round 30: the committee meeting this month and the 12 after it, each monthly event its `months_ahead` dates. |
| The reminder | From 90 days before the day (October 2, 2028), and after it, the run summary's **Reminders** say: *config/site.yml events_until is 2028-12-31 — the Events page and the calendar files list our monthly dates through that month, then only 12 months ahead: set the next panel's last day (events_until: "2030-12-31").* |

The sync (`scripts/sync/meeting.py` `window_months`) and the pages (`eleventy/filters/committee.js`
`meetingMonthsAhead`) work out the same months, so every committee meeting the pages list has its flyer. Add each
year's skip dates through that day — every date of the rule is listed (La Viña's Thanksgiving and Christmas week:
[flyers-and-events.md](flyers-and-events.md)).

#### Our Grapevine Meeting (`grapevine-meeting`)

The third block is our own monthly online meeting: an AA meeting in English where we listen to a story and its
discussion topic from AA Grapevine, then share on that topic, open to all AA members. Every 1st Wednesday, 7:00–8:00 PM Central, from
January 6, 2027 (there is no meeting on December 2, 2026), in the committee meeting's Google Meet room:

```yaml
  - key: "grapevine-meeting"
    title: "Grapevine Meeting"
    title_es: "Reunión de Grapevine (en inglés)"
    summary: "Online AA meeting in English: we listen to a story and its discussion topic from AA Grapevine, our meeting in print, then share on that topic. All AA members welcome."
    summary_es: "Reunión de AA en línea, en inglés: …"
    week_of_month: 1
    weekday: "wednesday"
    start: "19:00"
    end: "20:00"
    starts: "2027-01-06"            # the first meeting: no date before it
    online_url: "https://meet.google.com/rva-tmst-vdb"   # the committee meeting's room (no location)
    meeting_id: "rva-tmst-vdb"      # "Meeting code" on the card and in the calendars
    contact: "grapevine@neta65.org"
    url: "/meetings/#grapevine-meeting"   # its section on our Meetings page
    flyer_match: "grapevine meeting *[-–—] *flyer"   # "Grapevine Meeting - flyer" on our Drive
    months_ahead: 6
    skip_dates: []
```
→ (checked; "today" = November 26, 2026) Jan 6, 2027, then every 1st Wednesday through Dec 6, 2028 — 24 dates,
through `events_until`'s month ([above](#how-far-ahead-events_until)); without that line the next `months_ahead`
dates: Jan 6, Feb 3, Mar 3, Apr 7, May 5, Jun 2, 2027 —, 7:00 – 8:00 PM Central; no date before January 6, 2027 (none on December 2, 2026), not even in the calendar files' past months.

It is ours (no `host:`), so it shows like the CityWide booth: a card on `/events/` with "Every month", "Online on
Google Meet", **Join online** and "Meeting code rva-tmst-vdb"; its own card in the home page's hero, under the
committee meeting's (the next date and time, "First meeting" on January 6, 2027, "En inglés" on `/es/`, **Join on
Google Meet** and **Details** — so it takes no place in "Upcoming events"); the calendar feeds; the `/monthly/` toolkit, posters and messages; the search; the digest once a date has
taken place; the Area report; the booth display's "Meetings you can join"; the bingo cards' Grapevine Meeting square
and *Meetings & contact* strip (`/games/bingo/`, [Bingo cards](bingo.md)); the poster on `/share/` in English, in
Spanish and (since round 55) bilingual, beside the committee meeting, with "from January 6, 2027" until that day —
only while it meets in the committee meeting's room, whose code is on the poster once for both; and its own section,
`/meetings/#grapevine-meeting`. Search engines are not told about it (an online-only event). Its chair's script is
the presentation `config/presentations/grapevine-meeting.yml` ([presentations.md](presentations.md)): it opens
with a moment of silence, the Serenity Prayer and **the AA Grapevine Statement of Purpose** in place of the AA
Preamble, read aloud from the screen (its slides show it word for word since November 28, 2026, with AA
Grapevine's copyright line) or from the current issue; then a welcome to first-timers and members from across the
Area, a story and its discussion topic from AA Grapevine (Grapevine's own audio, or a member reading aloud from their
own copy: the chair chooses each month), sharing on that topic (3 to 5 minutes each), no basket (the meeting has no expenses):
instead, how we support AA Grapevine and Carry the Message, the announcements and the Responsibility
Statement at 8:00. Its section on `/meetings/` says so in five steps (`committee.gvmeeting.*` in
`src/_i18n/committee.json`).

The two meetings share one room on different Wednesdays (1st and 3rd), and the site keeps them apart: an outside
calendar that lists the committee meeting in that room is never taken for a moved Grapevine Meeting. **Never call
it "Grapevine meetings"**: that is the list of AA groups that read Grapevine (`/meetings/#grapevine-meetings`).

### 3.4 `price_changes:` — prices AA Grapevine has announced

Every price on the site is read from the official stores. A block here adds what the stores cannot say
yet: a notice from the day the change is announced, and the new 1-year prices from the day it takes effect.

| Key | Accepted values | If it is wrong |
|---|---|---|
| `key` | Short name (letters, numbers, dashes). Default: the effective month, `"2027-01"`. | Used twice: the second block is skipped. |
| `effective` | **Required.** `"YYYY-MM-DD"`: the new prices start at 00:00 Central that day. | Missing or not a date: skipped. |
| `announced` | The day the notice starts. Default: `effective` (no advance notice). | After `effective`: the notice starts on `effective` (noted). |
| `notice_until` | The last day of "New prices as of …". Default: `effective` + 30 days. | Before `effective`: the default (noted). |
| `source` / `source_es` | Where it was announced, shown in the notice. | — |
| `why` / `why_es` | AA Grapevine's reason, in one sentence, as its announcement gives it: the notice shows it after "Why:" / "Por qué:". Each announcement has its own — write the next block's from its letter. | Left out: no reason is shown. Only one language: the same text on both pages. Written as a list (`- printing` bullets) or as `key: value` lines: no reason is shown, and a Settings problem says *why is a list, not one text — no reason shown (write it in quotes, as sentences)*. |
| `doc_match` | A pattern that finds AA Grapevine's notice on the Drive → the "Read AA Grapevine's notice" link. Matched by the page itself: capitals ignored, accents **not** folded (write `[oó]`). | Not a valid pattern: no link (noted). |
| `yearly` | The new **1-year** prices in U.S. dollars: `gv` / `lv` → `print` / `digital` / `complete`. `39`, `"39.00"` and `"$39.00"` all work (more than 0, at most 1000). | A word or an absurd amount: that price is left out (noted). |
| `books_more` | How much more every Grapevine and La Viña book costs. | Not an amount: left out (noted). |

A block that changes nothing (no valid yearly price and no `books_more`) is skipped.

Today's block (checked: no problems):

```yaml
price_changes:
  - key: "2027-01"
    effective: "2027-01-01"
    announced: "2026-10-01"
    notice_until: "2027-01-31"
    source: "AA Grapevine's letter to Intergroups and Central Offices, October 1, 2026"
    source_es: "Carta de AA Grapevine a las oficinas intergrupales y centrales, 1 de octubre de 2026"
    why: "AA Grapevine says the costs of producing and distributing its publications and products keep rising, including printing, paper and materials, fulfillment, postage and shipping."
    why_es: "AA Grapevine explica que siguen subiendo los costos de producir y distribuir sus publicaciones y productos, entre ellos la impresión, el papel y los materiales, la preparación de pedidos, el correo y el envío."
    doc_match: "pricing update.*2027|actualizaci[oó]n de precios.*2027"
    yearly:
      gv: { print: 39.00, digital: 34.00 }
      lv: { print: 19.50, digital: 17.00 }
    books_more: 2.00
```
→ From October 1, 2026: "Prices change on January 1, 2027" on `/shop/#price-changes` and `/es/shop/`, with
each 1-year plan's price today and its new one ("From Jan 1, 2027: $39.00"), the books line, AA Grapevine's
letter linked (`doc_match` finds the Drive file `notes/2026-10-01 Grapevine & La Viña Pricing Update -
Effective January 1, 2027.pdf`). On January 1 at midnight Central the new prices show by themselves, then
"New prices as of …" until January 31. The 2- and 3-year, monthly and Complete plans keep the stores' prices.

To add the next announcement: copy the block (from `- key:` down), paste it under the last one, change the
values. Leave a block in place until the stores show the new prices and no order form or catalog on `/shop/` says
"Earlier prices" any more; after that it may be deleted (the run summary's reminder says when).

A block with slips (checked — the run summary's words; see [section 7](#7-troubleshooting) for how the
line starts):

```yaml
  - effective: "2028-07-01"
    yearly:
      gv: { print: "$41.00", digital: "thirty" }
      LV: { complete: 55 }
  - key: "early"
    effective: "2029-03-01"
    announced: "2029-04-01"
    notice_until: "2029-02-01"
    books_more: "two dollars"
    yearly:
      gv: { print: 45 }
    doc_match: "(bad"
```
→ Both still apply, with these notes:
- *price_changes entry 1 (2028-07): yearly gv digital: “thirty” is not a price like 39.00 — left out*
  (GV print $41.00 and LV Complete $55.00 apply)
- *price_changes entry 2 (early): announced 2029-04-01 is after effective 2029-03-01 — the notice starts on
  the effective day; notice_until 2029-02-01 is before effective 2029-03-01 — the notice ends 2029-03-31;
  books_more “two dollars” is not an amount like 2.00 — left out; doc_match “(bad” is not a valid pattern —
  no link to the notice*

And blocks that are skipped: a second `key: "2028-07"` → *… the key “2028-07” is used twice (each change
needs its own) — skipped*; `effective: "someday"` → *… effective “someday” is not a date like
"2027-01-01" — skipped*; `yearly: { xx: { print: 1 } }` with `books_more: 0` → *… it changes no price (no
valid yearly price and no books_more) — skipped*.

Where it shows (from `announced` to `notice_until`, in both languages): the `/shop/` notice and the plan
lines, the Book of the Month cards, the monthly toolkit (`/monthly/YYYY-MM/`), the GV/LV report, the
monthly e-mail, and the presentations (`{live:price_change_note}`, `{live:price_change_date}`, the price
facts, and slides marked `when: "price_notice"`). Since October 2026 also the Shop's **What it would cost** card
(`/shop/#group-cost`) and its printed information sheet: for a 1-year plan with a new price it adds, for 10 copies
of Grapevine Print, "From January 1, 2027, the regular price is $39.00 a copy: $390.00 for 10 copies. The store
will list the new volume prices."; for the other plans, "AA Grapevine announced new prices from January 1, 2027,
but none for this plan."; and from midnight Central on `effective` it counts with the new price by itself. A new
block needs no extra step for it. Put AA Grapevine's letter in the Panel's Drive `notes` folder with the letter's
date first in its name. Store prices themselves: [automatic-sources.md](automatic-sources.md).

> The test `test_the_settings_file_has_no_mistakes` in `tests/test_price_changes.py` requires the real
> file's blocks to have **no** problems (any number of blocks, or none, is fine).

### 3.4b `store_offers:` — offers the stores announce

An offer AA Grapevine and La Viña announce for their stores — free shipping, for one — cannot be read from the
stores' pages, so a block here says it (since November 2026). From 00:00 Central on `starts` to the end of `ends`
it shows:
- on `/shop/#offers` (and `/es/shop/#offers`), right under the page's menu and above the Book of the Month: the
  offer's title and days, then a card per store — the page language's magazine first — with the store's banner
  (a link to the store), its words and a button to the store (or to the store's own page for the offer, with a link
  to its page for Canadian addresses beside it), then "The store shows the final price at checkout." and the source.
  The menu has no chip for it (a chip cannot come and go by date);
- in the monthly toolkit, in each month the offer runs: a line in *Keep up all month* (this month's page) and in
  the month's message (WhatsApp and e-mail; in WhatsApp its heading starts with 📦, or 🎁 for an offer with
  `icon: gift`), both linking the offer's own section, `/shop/#offers-<key>`;
- in the committee meeting's presentation, the *Special offers* slide (`{live:store_offers}`): each offer's `title`
  and its days, joined with "; ", from its first day to the midnight after its last. The chair reads it aloud, so
  write the title so it reads well in a sentence.

The day after `ends` it is gone by itself — also on a page that is open, or saved for offline use — so there is
nothing to switch off; the block may then be deleted. The banners themselves stay: besides the offer's card, the
Documents page, What's New, the feeds and the digest list them like any file in `flyers`, so move them to
`private` once the offer is over. Two offers at once each get a section on `/shop/`, first day first (the first is
`#offers`); each one is also `#offers-<key>` (the first one too): the address a bulletin post links for its own
offer (`/shop/#offers-holiday-gifts-2026`), and the one each of the toolkit's lines links.

| Key | Accepted values | If it is wrong |
|---|---|---|
| `key` | Short name (letters, numbers, dashes). Default: the `starts` day. | Used twice: the second block is left out. |
| `title` / `title_es` | **Required** (one of the two): the heading on `/shop/` and the toolkit's line. | Neither: left out. |
| `starts`, `ends` | **Required.** `"YYYY-MM-DD"`: the first and the last day (Central time). | Not a real day, or `ends` before `starts`: left out. |
| `icon` | The section's icon (and the toolkit row's), one of the site's icons: `gift` for a gift offer (its line in the month's message then starts with 🎁, not 📦). Leave out: the truck. | Not one of the site's icons: the truck (noted). |
| `show_starts` | `false` when the stores give no first day: the days read "Through December 31, 2026" / "Hasta el 31 de diciembre de 2026" (on `/shop/` and in the toolkit), and `starts` is only the day the site shows it from — write the day you add the block. Leave out: the first day is said. | — |
| `source` / `source_es` | Where the stores announced it, shown under the cards. | — |
| `gv`, `lv` | Each store's part (Grapevine, La Viña). Leave one out for an offer of one store. | Neither has a `text`: left out. |
| `gv` / `lv` → `text` / `text_es` | What that store says about the offer, in your words. | — |
| `gv` / `lv` → `banner_match` | A pattern that finds the store's banner in the Panel's Drive `flyers` folder: capitals ignored, accents **not** folded (write `[ií]`). The newest **picture** it finds is shown (1200 px wide; the stores' banners are 1920 × 770). | No match: the card has no picture. Not a valid pattern: no picture (noted). |
| `gv` / `lv` → `banner_alt` / `banner_alt_es` | The banner's words, for people who cannot see it (say when they are in the other language). | — |
| `gv` / `lv` → `url` | The store's own page for the offer (`https://…`, exactly as the store writes it): the button goes there, as "Grapevine's offer page" / "Página de la oferta de Grapevine", instead of the store. Leave out: the button goes to the store (`links: gv_store` / `lv_store`). | Not a web address: the button goes to the store (noted). |
| `gv` / `lv` → `url_ca` | That page for Canadian addresses: a link beside the button, "Grapevine's page for Canadian addresses" / "Página de Grapevine para direcciones en Canadá". | Not a web address: no link (noted). |

A mistake never stops the site: the block is left out (a bad `banner_match` only loses its picture) and the build
names it — `[settings] store_offers entry 1 (free-shipping-2026): ends 2026-11-01 is before starts 2026-12-31 —
left out` —, which *Website update* lists in its run summary under "Check the build" (and still publishes), and
which turns the Code check red until it is fixed.

Today's blocks (checked):

```yaml
store_offers:
  - key: "free-shipping-2026"
    title: "Free shipping at the Grapevine and La Viña stores"
    title_es: "Envío gratis en las tiendas de La Viña y Grapevine"
    starts: "2026-11-01"
    ends: "2026-12-31"
    source: "AA Grapevine's and La Viña's e-mails (November 2, 2026) and their stores' banners"
    source_es: "Correos de La Viña y AA Grapevine (2 de noviembre de 2026) y los banners de sus tiendas"
    gv:
      text: "Free shipping on all Grapevine products to U.S. and Canadian addresses. Grapevine says …"
      text_es: "Envío gratis en todos los productos de Grapevine a direcciones en EE. UU. y Canadá. …"
      banner_match: "free shipping on all grapevine products"
      banner_alt: "AA Grapevine's banner: Free shipping on all Grapevine products. Available November 1 – December 31."
      banner_alt_es: "Banner de AA Grapevine (en inglés): envío gratis en todos los productos de Grapevine, …"
    lv:
      text: "Free shipping on all La Viña products to the U.S. and Canada."
      text_es: "Envío gratis en todos los productos de La Viña a EE. UU. y Canadá."
      banner_match: "env[ií]os? gratuitos? en todos los productos de la vi[nñ]a"
      banner_alt: "La Viña's banner (in Spanish): …"
      banner_alt_es: "Banner de La Viña: envíos gratuitos en todos los productos de La Viña, …"
  - key: "holiday-gifts-2026"
    title: "Holiday gift offers at the Grapevine and La Viña stores"
    title_es: "Ofertas de regalo para las fiestas en las tiendas de La Viña y Grapevine"
    starts: "2026-11-11"           # the day the site shows it from: the stores give no first day
    show_starts: false
    ends: "2026-12-31"
    icon: "gift"
    source: "AA Grapevine's and La Viña's holiday gift offer pages and their e-mails (October 2026)"
    source_es: "Páginas de las ofertas de regalo y correos de La Viña y AA Grapevine (octubre de 2026)"
    gv:
      text: "With a 1-year Grapevine print subscription ($36.00), for yourself or as a gift, a second … is $16.00. …"
      text_es: "Con una suscripción impresa de 1 año a Grapevine ($36.00), para ti o para regalar, una segunda … $16.00. …"
      url: "https://www.aagrapevine.org/2gifts"            # exactly so: with a "/" at the end it opens a dead page
      url_ca: "https://www.aagrapevine.org/canada-2gifts"
    lv:
      text: "With a 1-year La Viña print subscription ($18.00), for yourself or as a gift, a second … is $8.00. …"
      text_es: "Con una suscripción impresa de 1 año a La Viña ($18.00), para ti o para regalar, una segunda … $8.00. …"
      url: "https://www.aalavina.org/2regalos"
      url_ca: "https://www.aalavina.org/canada-2regalos"
```
→ From November 1, 2026 (it went up on November 2): "Free shipping at the Grapevine and La Viña stores", "November 1
– December 31, 2026" ("Del 1 de noviembre al 31 de diciembre de 2026" on `/es/shop/`, La Viña's card first), with
the two banners `flyers/Free shipping on all Grapevine products - banner.jpg` and `flyers/Envíos gratuitos en todos
los productos de La Viña - banner.jpg`; the November and December toolkits name it. From November 11, right under it
(`#offers-holiday-gifts-2026`): "Holiday gift offers at the Grapevine and La Viña stores" with a gift for its icon,
"Through December 31, 2026", no banner, each card's button "Grapevine's offer page" / "La Viña's offer page" and the
link "Grapevine's page for Canadian addresses" / "La Viña's page for Canadian addresses"; the November and December
toolkits name it too (🎁 in the month's message). At midnight Central on January 1, 2027 both are gone.

Write only what the stores themselves say (their e-mails and store pages): never a promo code or "no code needed", a
minimum order, an end hour, "hurry", or that the offer combines with the Book of the Month or the bulk discounts —
calm and informative, Tradition Eleven; nor the stores' sales words ("just $16", "Save 55%!"). Link the stores' own
addresses (`links: gv_store`, `lv_store`; an offer's own page in `url` / `url_ca`, exactly as the store writes it),
never an e-mail's `?trackingcode=` link. The banners go in the Panel's Drive `flyers` folder with a name **without a
date** (a date would make the flyer an event: [flyers-and-events.md](flyers-and-events.md) §4); after the offer,
move them to the `private` folder, or they stay among the Documents page's flyers (and in What's New, the feeds and
the digest). A bulletin post about the offer is written by hand (`content/bulletin`, with `expires:` its last day).
To add the next offer: copy the block (from `- key:` down), paste it under the last one, change the values.

> `tests/test_r21_offers.py` (class `RealSettings`, a Code check test) requires the real file's blocks to have
> **no** mistakes, and checks the words of the 2026 free shipping block; `tests/test_r25_holiday_offers.py`
> (`RealSettings`, `ShopPages`) those of the holiday gift offers, and the Shop built with both.

### 3.5 `drive:` — the committee's Google Drive

| Key | Today | What it does |
|---|---|---|
| `root_folder_id` | A65_GV's folder id (the last part of the folder's Drive address) | The shared Drive folder **A65_GV**, which must be shared "Anyone with the link: Viewer". It is never linked on the site (it can hold private files); pages link the current panel folder. Empty: the Drive source fails ("drive.root_folder_id is not set in config/site.yml") and the previous items are kept. |
| `panel_folder_pattern` | `"Panel\\s*(\\d+)"` | Folders in A65_GV whose name matches are **panel folders** (capitals ignored); the number is the panel number. |
| `min_panel` | `77` | Older panels are skipped; this panel and newer ones are picked up by themselves, so a future `2029-2030_Panel79_GVLV` folder needs no edit. Also the "Panel 77" label shown when no panel folder was found. |
| `include_loose_folders` | `false` | `true` = also read category folders and files that sit directly in A65_GV, outside any panel folder. |
| `exclude_mime_contains` | `["spreadsheet"]` | File types never published. They are **added to** a built-in list that is always left out (spreadsheets, Excel, CSV/TSV, Apps Script, Google Sites): removing `"spreadsheet"` here does not publish spreadsheets. |
| `exclude_name_contains` | `["(Responses)", "(Respuestas)", "PRIVATE", "PRIVADO", "wrong size"]` | A file or folder whose name contains one of these (capitals ignored) is skipped; for a folder, everything inside it too. |
| `pinned_flyers` | 4 patterns: `"guest speaker series *[-–—] *flyer"`, `"our online meetings *[-–—] *flyer"`, `"^grapevine meeting *[-–—] *flyer"`, `"^committee meeting *[-–—] *flyer"` | Since November 2026: the flyers shown **first**, in this order, in the Documents page's "Flyers to share" card (the right side of the `/documents/` header, from 1024 px wide: up to 4, as compact rows) and at the top of its list whenever it shows flyers only (`/documents/?cat=flyer` — the card's *All in Flyers* — or the *Flyers & postcards* collection, newest first with no search; each with a **Pinned** / **Fijado** badge); the newest others follow. Each line is a pattern (capitals ignored) for the newest file of the `flyers` folder whose title — as uploaded, or its English or Spanish title — or file name matches it: today `2027 Guest Speaker Series - flyer`, `Our online meetings - flyer`, `Grapevine Meeting - flyer` and `Committee Meeting - flyer` (the `^` means "at the start", so the monthly `August 2027 Committee Meeting - guest speaker` never counts). A pattern that finds nothing (the file renamed or deleted) leaves its place to the newest other flyer, and one the site cannot read is skipped — the build never fails over it. No lines → the two newest flyers, as before. Display only: the Drive sync reads nothing here. `tests/test_r30_portfolio.py` (`RealSettings`, a Code check test) checks that each line finds its file name. |

Examples:
- `2027-2028_Panel77_GVLV` → panel 77, label "Panel 77 (2027–2028)" (the years come from the name; without
  them, 1950 + N to 1951 + N). The "Open Drive folder" buttons and `{live:panel}` in the presentations use it.
- `Panel 76 archive` → skipped (76 is below 77). `panel79` → picked up. `Panelists` → not a panel (no
  number), so a loose folder, ignored while `include_loose_folders` is `false`.
- A Google Form's `Sign-up sheet (Responses)` spreadsheet → never published (both its type and its name).
- **Careful:** the name test is "contains": `PRIVATE` also hides `Privately printed flyer.pdf`.

Only the reason a file was left out is recorded, never its name (the data files are public). The optional
`GOOGLE_API_KEY` secret (added by NETA65, admin) gives exact dates and sizes. Folder names and file naming:
[drive-panel-folder.md](drive-panel-folder.md), [flyers-and-events.md](flyers-and-events.md),
[bulletin.md](bulletin.md), [photos-slides-reports.md](photos-slides-reports.md).

### 3.6 `sources:` — what the robot reads

Every page address under `grapevine:` and `lavina:` also has a default built into the code, so a deleted
line falls back to today's address. The lists (`youtube: channels`, `podcasts`, `instagram: accounts`,
`ics_feeds`) have no default: an entry you delete is no longer read. Most of these are read by the **full
daily run** only — but when you change one, the push run of your save also runs the source that reads it
(`SETTINGS` in [`scripts/ops/push_modules.py`](../scripts/ops/push_modules.py)), except the magazine stories, the
store and the document search. What each source fetches, and how to hide or pin an item:
[automatic-sources.md](automatic-sources.md).

| Part | Keys | What it feeds | An edit shows |
|---|---|---|---|
| `grapevine`, `lavina` | `base`, `magazine_hub`, `contribute`, `weekly_open` (GV), `botm`, `subscriptions`, `subscription_regions`, `specialty`, `specialty_skip`, `books`, `book_titles`, `book_art`, `audio_project` (GV), `record_story` … (LV), `themes_page` / `themes_link` (LV), `quote_page` | Magazine stories (`/read/`, home, toolkit, digest); story deadlines and La Viña's themes (`/contribute/#deadlines`, `/monthly/`); the Grapevine Weekly Open (`/meetings/#weekly-open`); the Book of the Month and subscription prices (`/shop/`); specialty items (`/shop/#specialty`); the books and their covers' art (`/shop/#books`, `/games/missing-titles/`); the story phone lines (`/contribute/#record`); the daily quotes (home) | Links on the pages: after the push run. The data: `quote_page` in every run (the push run too); `contribute`, `themes_page`, `themes_link`, `rlv_resources` (the themes), `weekly_open` (the Weekly Open), `audio_project` and `record_*` (the story lines) in the push run that changed them (a changed `base` reruns the themes, the story lines and the event calendars — Grapevine's `base` also the Weekly Open); `magazine_hub`, `botm`, `subscriptions`, `subscription_regions`, `specialty`, `books`, `book_titles`, `book_art` at the next full run — the Book of the Month and prices also in the morning refresh on the 1st and the 15th, the magazines' new issues on the 1st |
| `crawler` | `hosts`, `user_agent`, `minutes_per_run`, `recheck_days`, `pdf_details_per_run`, `pdf_max_mb` | The search for documents for `/documents/` (its official half) | The next full run |
| `youtube` | `channels`: `id`, `handle`, `name` | `/watch/`, home, the digest, the About videos | The push run (the channels' feeds; the complete listing of older videos: a full run, once a week) |
| `podcasts` | `key`, `feed`, `name`, `lang`, `weekly_open`, `web`, `apple`, `spotify`, `amazon` | `/listen/` episodes and app buttons; a weekly open meeting's show also its card's day and language, its episodes' titles and badge, and the "Listen to past meetings" link on `/meetings/#weekly-open` | The push run (looking for new feeds: full runs only) |
| `instagram` | `accounts`, `anonymous`, `keep_per_account`, `enrich_per_run`, `recheck_per_run`, `recheck_per_quick_run`, `graph_version`, `rsshub_instances` | `/instagram/`, the home card, What's New, the digest | The push run (without the look-ups that fill in a post's caption or picture, which wait for the next full run; with a small removal check, `recheck_per_quick_run`) |
| `ics_feeds` | `url`, `label` / `label_es`, `category`, `key` | Other websites' calendars on `/events/` | The push run, but each calendar is asked at most once in about 20 hours |

Worth knowing:
- `crawler.minutes_per_run: 0` pauses the document search; everything else keeps updating. A manual run can
  set its own minutes (up to 300). The run summary never calls the paused search "not checked", neither during
  the pause nor right after you set the minutes back (each full update during the pause counts as its try).
- **Note:** `crawler.hosts` does not change which sites the document search reads (that list is fixed in
  `scripts/sync/crawl_rules.py`); it is only used to look for new podcast feeds. Changing `user_agent` can
  break a rule at neta65.org that lets the robot's calendar requests through, if one is set up.
- `specialty_skip: [holiday]` hides one kind of specialty item (`cards`, `planner`, `calendar`, `holiday`).
  Deleting a product page's line only stops reading that page.
- `book_titles` / `book_art` (by a book's SKU): a better short title for the Missing Titles game and the search, and
  the rows of a saved cover that hold its artwork and that picture's name (`{ top: …, bottom: …, cover: … }`: the
  rows are used on that picture only) or `skip` — how-to/automatic-sources.md
  §3.7 "Books". An entry in another form is left out with a warning in the run's log. `books: false` shows no books
  for that store.
- `themes_page` / `themes_link`: if La Viña moves its yearly themes document, change these two lines. The
  test in `tests/test_editorial.py` expects the page to resolve to https://www.aalavina.org/recursos —
  update the test with it.
- `podcasts`: an entry without `key` or `feed` is ignored. `weekly_open: "grapevine"` / `"lavina"` marks the show
  that records that weekly open meeting (today `wo` and `lvo`; an older entry without it still counts `key: "wo"` as
  the Grapevine Weekly Open's). `lang` is the show's language and wins over what its feed says (La Viña's feed says
  "en"). Never give a new show the key `wo`, `gv` or `lv` (they mean other things on the site), and never change a
  key once its episodes are on the site. Feeds found on the magazine sites are only listed in the run summary
  ("New podcast feeds found"), never added by themselves. Details: [Automatic sources §3.4](automatic-sources.md#34-podcasts).
- `instagram.keep_per_account` (256 since November 28, 2026, the owner's choice) must stay at least 124 (a test:
  the digest needs about 62 days of posts).
  `anonymous: false` = only the official API (secrets `IG_ACCESS_TOKEN`, `IG_BUSINESS_ID`, added by NETA65)
  plus `content/instagram.yml`.
- `instagram.recheck_per_run` (30; 5 from October to November 2026) and `instagram.recheck_per_quick_run` (25, since
  November 2026): how many posts that left the accounts' listing the nightly full update, and each midday and
  evening refresh, look up again — together every kept post about once a week; a post Instagram no longer shows
  (deleted, archived, private) leaves the site after two such look-ups at least 12 hours apart, so within about a
  week. A test checks the three numbers still give a round of about 6 days. `0` switches it off in that kind of run.
  Details:
  [automatic-sources.md §3.6](automatic-sources.md#36-instagram-posts-and-posts-you-add-by-hand).
- `sources.grapevine.gvr_resources` is **not read** by any code (the pages use `links.gvr_resources`).

**Other calendars (`ics_feeds`).** Today there is one:

```yaml
  ics_feeds:
    - url: "https://neta65.org/events/category/workshop/list/?ical=1"
      label: "NETA 65 workshops"
      label_es: "Talleres de NETA 65"
      category: "neta65"
```
→ Its events would show on `/events/` with the NETA 65 events. Today neta65.org's bot protection turns the
robot away: the "Other calendars" box on `/status/` says so, and workshops must be added by hand in
`content/events/` ([flyers-and-events.md](flyers-and-events.md)).

| You write | Result (checked) |
|---|---|
| `- "webcal://example.org/cal.ics"` | Read as https://example.org/cal.ics, label "example.org", category `ics` (shown with the NETA 65 events). |
| `url: "example.org/x.ics"` | Skipped: *ics_feeds entry 2: “example.org/x.ics” is not a calendar address (https://…) — skipped* |
| `name: "La Viña calendar"`, `category: "LV-Calendar"` | Category `lv-calendar`: shown with the Grapevine / La Viña calendars. |
| `category: "workshops"` | *… category “workshops” is not one of gv-calendar, ics, lv-calendar, neta65 — “ics” used* |

An event that is already on `/events/` (a `content/events` file, a flyer, a monthly event, the meeting)
shows once: ours wins. A calendar's health is informational only (run summary "Other calendars (optional,
informational)" and the `/status/` box); it never opens the "stopped updating" issue.

**The Area's e-mails (`area_emails`, since December 2026).** NETA 65's own e-mails to its members (Notes and
Notables, agenda items, orientations …), sent with Mailchimp, listed on the Bulletin page under the committee's posts
— section **The Area's e-mails** (`/bulletin/#area-emails`), newest first, each a link that opens the e-mail on
Mailchimp — with a button to sign up for them (also on `/stay-updated/#email`). Since round 51 each e-mail is also on
**What's New** (`/whats-new/`, under the **Bulletin** chip, on the day it was sent) and in the RSS feeds.

```yaml
  area_emails:
    archive_url: "https://us20.campaign-archive.com/home/?u=1934c8a49913df6c549d88bf7&id=c7b789efa3"
    subscribe_url: "https://neta65.us20.list-manage.com/subscribe?u=1934c8a49913df6c549d88bf7&id=c7b789efa3"
    show: 10
```

| Key | What it does | An edit shows |
|---|---|---|
| `archive_url` | The list's public "Email Campaign Archive" page. The robot reads it in the nightly update and the midday and evening refreshes (one request each, [`scripts/sync/area_emails.py`](../scripts/sync/area_emails.py)) and **keeps every e-mail it has seen** (up to 300) — the page itself shows only the newest 20. Also the section's last link, "All e-mails in the Area's archive". `""` stops the reading: the e-mails found before stay, the link goes, `/status/` says it is switched off | The push run of your save (it reads the page) |
| `subscribe_url` | The list's sign-up form: the **Get the Area's e-mails** button (a new tab) on `/bulletin/#area-emails` and on `/stay-updated/` (whose *By e-mail* head then names both lists: the digest and the Area's e-mails). `""` = no button (and no card on Stay updated) | The push run (a rebuild) |
| `show` | How many e-mails the section lists before **Show all N** (the rest open under them, no script needed). With or without quotes (`5` or `"5"`); missing, or not a number of 1 or more: 10 | The push run (a rebuild) |

Worth knowing: an address pasted without `https://` gets it added (`neta65.us20.list-manage.com/subscribe?…` works);
anything that is not a web address is not shown. The subjects are the Area's own words,
in English — never translated (the Spanish page says so once, and marks each subject as English for screen
readers). An e-mail sent in the last 7 days (Central time) has a **New** badge. If the Area moves its list, paste the
new archive page's and sign-up form's addresses (Mailchimp: *Audience → Signup forms*, and the archive link a campaign
offers): the e-mails kept so far stay. What the robot keeps, and what `/status/` shows for it:
[automatic-sources.md](automatic-sources.md) ("The Area's e-mails").

**The committee's e-mails (`group_emails`, since round 64, December 2026).** What we send to our own Google Group — Along
the Vines every month, the monthly digest, news as it happens —, listed on the Bulletin page right above the Area's:
section **The committee's e-mails** (`/bulletin/#committee-emails`), newest first, each a link that opens the e-mail in the
group, with a button to get them (to `/stay-updated/#group-email`, the card that says how to join). Each e-mail is also on
**What's New** (under the **Bulletin** chip, at the time it was sent) and in the RSS feeds. It updates by itself.

```yaml
  group_emails:
    read: true
    show: 10
```

| Key | What it does | An edit shows |
|---|---|---|
| `read` | `true`: the robot reads the group's public page in the nightly update and the midday and evening refreshes (one request each, [`scripts/sync/group_emails.py`](../scripts/sync/group_emails.py)) and **keeps every e-mail it has seen** (up to 300); one deleted in the group leaves the site too. **`false` switches the reading off:** the e-mails found before stay on the page, nothing new comes, `/status/` says so in the source's notes | The push run of your save (with `true` it reads the page) |
| `show` | How many e-mails the section lists before **Show all N**. With or without quotes; missing, or not a number of 1 or more: 10 | The push run (a rebuild) |

Worth knowing:

- **The group's address is not here:** it is `links: google_group` ([3.11](#311-links--official-links-used-across-the-site)),
  the one address of the group for the whole site. A new one there makes the robot read the new group, and the old group's
  e-mails leave the site. `""` there also stops the reading (and takes the group off every page); the section then stays
  only while there are e-mails to list.
- **The group must be open to read:** in Google Groups, *Group settings → Who can view conversations* → **Anyone on the
  web**. Otherwise the source shows **Failed** on `/status/` and visitors would meet a sign-in page.
- **Take one e-mail off:** delete the conversation in the group; the next update takes it off the site.
- **An e-mail waiting under *Pending*** in the group is not public, so it is not listed until it is approved.
- **Only the subject, the day and time, and the link are kept:** never a name, an address or the text.

More, and what happens on a bad day: [automatic-sources.md](automatic-sources.md#315c-the-committees-e-mails-since-december-2026)
("The committee's e-mails").

### 3.7 `lavina_weekly_open:` — La Viña's weekly open meeting (and `grapevine_weekly_open:`)

Written from La Viña's official flyer (its page, www.aalavina.org/podcast, is linked, never read). It becomes the second weekly open
meeting, after the Grapevine Weekly Open that is read from aagrapevine.org.

| Key | Today | Accepted values |
|---|---|---|
| `enabled` | `true` | `false` (or deleting the block) takes it off the site. |
| `title_es` / `title_en` | "Reunión Abierta de La Viña" / "La Viña Open Meeting (in Spanish)" | Your own words. Missing `title_en`: machine translation; missing `title_es`: "Reunión Abierta de La Viña". |
| `day` | `"thursday"` | Read by its first three letters, English or Spanish: `"Thursday"`, `"Thursdays"`, `"jueves"` all work. |
| `time` | `"12:00"` | In the meeting's own time zone: `"12:00"`, `"12 p. m."`, `"noon"`. |
| `timezone` | `"America/New_York"` | The meeting's zone; the site also shows Central ("11 AM Central"). An unknown zone (`"Eastern"`) takes the meeting off the site. |
| `starts` | `"2026-11-05"` | The first meeting. Until then `/meetings/` says "Starts Thursday, November 5, 2026" (`/es/meetings/`: "Comienza el jueves 5 de noviembre de 2026") and the toolkit "starting …". It is also the first date of La Viña's weekly entry in the calendar feeds `/events.ics` and `/es/events.ics` (since round 36): changing it rewrites that entry in every subscriber's calendar. A date on another weekday is moved to the first real one. A day that does not exist (`"2026-11-31"`) is ignored: the card shows the next Thursday and `/status/` (box *Grapevine Weekly Open meeting*) says so; the rest of the update goes on (since round 39). |
| `zoom_id` / `passcode` | `"871 2036 8287"` / `"238047"` | 9–11 digits: the formatted ID (and, without `zoom_url`, a plain Join link `https://zoom.us/j/<digits>`). Otherwise no Zoom ID (and a test fails). |
| `zoom_url` | `"https://us02web.zoom.us/j/87120368287?pwd=VYskKcQbHB4KtZiTk0EmDcMuJO95kV.1"` | The meeting's **full** Zoom link, pasted as Zoom gives it, ending with its `?pwd=…` part (delete anything after it, such as `&omn=…` or `&from=addon`): the card's **Join on Zoom** (on `/meetings/` and `/events/`), its **Add to calendar** (Google's link and the `.ics` file) and its weekly entry in the calendar feeds `/events.ics` · `/es/events.ics` (its place and its Join on Zoom line, since round 36) open the meeting without asking for the passcode. Used only when it is `https://<server>.zoom.us/j/<digits>` (or `https://zoom.us/j/…`), optionally with `?pwd=…` and nothing after it, **and** its digits are `zoom_id`'s; otherwise the plain link, and `/status/` says why (the box *Grapevine Weekly Open meeting*, which holds both weekly meetings' notes). `""` = the plain link. |
| `summary_es` / `summary_en` | | Your own words; a missing one is machine-translated. At most 400 characters each, the sign-off included: a longer one is cut off on the site. |
| `url` | `"https://www.aalavina.org/podcast"` | La Viña's page for it: the card's **Details on aalavina.org** (`""` for none). Written exactly so, with no `/` at the end. |
| `source` | flyer note | Stored, **not shown** on any page. |
| `flyer_match` | `"reuni[oó]n abierta de la vi[nñ]a\|la vi[nñ]a open meeting"` | The newest file in the Drive's `flyers/` folder whose title or name matches → its picture and "View flyer" ("Ver volante") on the La Viña cards of `/meetings/` and `/events/` (since November 12, 2026: "Reunión abierta de La Viña - todos los jueves, 11 a. m. hora del Centro (mediodía del Este), por Zoom"). Matched by the page: capitals ignored, accents **not** folded (write `vi[nñ]a`). |

Examples (checked, "today" = October 2, 2026):
- Today's block → "Reunión Abierta de La Viña", Jueves, "12 p. m. (hora del Este)", "11 AM Central", first
  meeting Thursday, November 5, 2026, Join https://us02web.zoom.us/j/87120368287?pwd=VYskKcQbHB4KtZiTk0EmDcMuJO95kV.1
  (checked November 12, 2026).
- `zoom_url` of another room (`https://us06web.zoom.us/j/81595931777?pwd=…`) → Join https://zoom.us/j/87120368287,
  and `/status/` notes *lavina_weekly_open: zoom_url is for Zoom meeting 815 9593 1777, not this meeting's 871 2036
  8287 — the plain link is used …* (never the link's `pwd=` part).
- `time: 720` (what an unquoted 12:00 becomes), `starts: "2026-11-04"`, `zoom_id: "871-2036-8287"` → the
  same result (the first meeting moves to Thursday, November 5).
- `starts: "2026-11-31"` (November has 30 days) → no first meeting shown, the next Thursday instead, and `/status/`
  notes *lavina_weekly_open: starts "2026-11-31" is not a date — ignored …* (before round 39 it stopped the whole
  weekly-open update, Grapevine's meeting included).
- `day: "funday"` or `timezone: "Eastern"` → the meeting **silently disappears** from the site; the reason is
  only in the run's log, for example *lavina_weekly_open: unknown timezone 'Eastern' — item left out*.
- `zoom_id: "8712"` → no Zoom ID on the page, and Code check turns red.

> **Note — the push run reads it again.** The weekly open meetings are read by a module of the full daily run;
> when your save changes this block, the push run runs that module too (`scripts/ops/push_modules.py`), so the
> edit is on the site a few minutes later ([section 4](#4-what-happens-after-you-save)). `flyer_match` is read by
> the page itself. Mistakes here are never "Settings problems"; they appear only in the log of the step "Sync
> sources and translate" of the run — except a `zoom_url` that is not used and a `starts` that is not a day:
> `/status/` says why (the box *Grapevine Weekly Open meeting*, which holds both weekly meetings' notes).

**`grapevine_weekly_open:`** (since November 2026) holds the two things about the Grapevine Weekly Open that
aagrapevine.org's page does not give: `zoom_url`, its full Zoom link (the same rules as above; its digits must be the
meeting ID the page gives that day), and `flyer_match`, which finds AA Grapevine's flyer of the meeting in the
Drive's `flyers/` folder for the Grapevine cards of `/meetings/` and `/events/` (its picture and "View flyer"; today `"grapevine weekly open"`: the file
"Grapevine Weekly Open AA Meeting - every Wednesday, 11 AM Central (noon Eastern), on Zoom"). Everything else about
it — day, time, meeting ID, passcode — is still read from aagrapevine.org. Both meetings use the same room today,
but each has its own `zoom_url` line: if the room changes, paste the new full link in both, and in `lavina_weekly_open`
also change `zoom_id` and `passcode` to the new room's (Grapevine's come from aagrapevine.org). A renamed flyer needs
its `flyer_match` changed too, and its title in the other language in `data/translations/overrides.yml`
([Translations](translations.md)).

Where it shows: `/meetings/#weekly-open` (both weekly meetings; a shared Zoom room is shown once),
`/events/#ev-weekly` and, since round 36, the calendar feeds `/events.ics` · `/es/events.ics` (one weekly entry each),
`/accessibility/#phone`, the home page, `/monthly/` (from its first meeting), the presentations
(`{live:lv_open_meeting}`, `{live:open_meeting_zoom}`) and the bingo cards' weekly-meeting squares (`/games/bingo/`,
[Bingo cards](bingo.md)).

### 3.8 `phone_access:` — joining by phone

For the "Join by phone" part of `/accessibility/#phone` (tap-to-call buttons, no internet or app needed) and
the presentations (`{live:meeting_phone}`, `{live:meeting_phone_passcode}`). These are **the weekly open
meetings**, in their Zoom room: our own meetings (the committee meeting, the Grapevine Meeting) are on Google
Meet, which has no number to call for our room, so the page says so plainly and gives the chair's e-mail instead.
The meeting IDs are not repeated here: they come from the weekly open meetings (and from `meeting:`, should the
committee meeting ever be on Zoom again with a numeric meeting ID).

| Key | Today | What it does |
|---|---|---|
| `numbers` | Houston, Chicago, New York, Washington DC | Zoom's U.S. dial-in numbers, as printed in any Zoom invitation under "Dial by your location". Each needs `number` and `city`; `city_es` is the city on `/es/`. **U.S. numbers only**: anything that is not a U.S. number (10 digits, with or without the +1) is silently dropped from the page. Write each one as `+1` and 10 digits: the test wants that form. The **first** number is used for every tap-to-call button. |
| `weekly_open: phone_passcode` | `""` | Leave it empty: that passcode (`238047`) is numbers only, and callers type it as it is. |

There is no `committee:` block any more: the committee meeting is on Google Meet. It would only count again for a
committee meeting on Zoom with a numeric meeting ID: its `phone_passcode` is the numbers-only passcode Zoom gives
callers when the meeting's passcode has letters (the digits after `*` in the "One tap mobile" line of the host's
Zoom invitation). The rule: the digits you set here win; otherwise the meeting's passcode when it is all digits;
otherwise the page says "Ask the chair for the phone passcode".

Examples (checked):
- Today → the weekly open room dials `tel:+13462487799,,87120368287%23,,,,*238047%23`, and the committee meeting
  (meeting code `rva-tmst-vdb`) has no call button.
- `number: "+44 20 7946 0958"` → dropped from the page (not U.S.), and Code check turns red.
  `number: "346 248 7799"` (without +1) works on the page, but Code check turns red: write
  `"+1 346 248 7799"`.

Tests (`tests/test_accessibility.py`): at least 3 numbers, one of them with 346 (Houston), each a valid U.S.
number written with the 1 (`+1` and 10 digits) and with a city; each `phone_passcode` digits or empty; a
committee meeting with a Google Meet code has no call button. Joining by phone works only while the host's Zoom
settings allow it.

### 3.9 `meetings:` — Grapevine meetings near us

The "Grapevine meetings" list on `/meetings/#grapevine-meetings`: AA meetings with the Grapevine type
(`"GR"`), read once a day from the public meeting lists of eight offices — our Area's first, then the
nearby regions. Only public details are kept (name, day, time, place, meeting types, the office's own
link); never contacts, e-mails, phone numbers or online links. How the lists are read:
[automatic-sources.md](automatic-sources.md).

| Key | What it does | An edit shows |
|---|---|---|
| `enabled` | `false` = no Grapevine meetings list | After the push run |
| `type` | The meeting-type code to keep (`"GR"`) | After the push run (it reads the lists again) |
| `area_label` | The name of the first group, `{ en: "Our Area (NETA 65)", es: "Nuestra Área (NETA 65)" }` | After the push run |
| `key_source: url` | The Rowlett Group page, the last place the robot looks for a list's key | After the push run (it reads the lists again) |
| `key_source: page` | Not read (a note for people) | — |
| `feeds` | One entry per office; their order is the order on the page | See below |

Per office: `id` (required), `name`, `site`, `feed` (its JSON list), `page` (default `<site>/meetings/`),
`methods` (`feed`, `page`, tried in that order), `key_env` (the name of a GitHub secret holding the list's
key), `feed_obf` (the keyed address written backwards, then base64 — it only hides it from casual reading,
it is **not** encryption), `key_const`, `lang`, `in_area` (`true` = a Texas city that cannot be matched
counts as ours), `region_label` `{en, es}`, `add_types` (for example `["S"]` = in Spanish),
`region_types`, and `enabled: false` (accepted, not in the file today).

Removing an office, or `enabled: false` on it, takes its meetings off at the next build (push run); a
`region_label` shows after the push run; a new office, `feed`, `methods`, keys, types or `in_area` show after the
push run too, because any change in `meetings:` makes that run read the meeting lists again
(`scripts/ops/push_modules.py`). When an office gives out a new key, either ask NETA65 (admin) to store it as the
secret named in `key_env` (a new secret alone changes no file: the next full run uses it), or run
`python -m scripts.sync.meetings --obfuscate "<full address>"` on a computer and paste the result as `feed_obf`.
A key is never written in plain text in the repository. A test (`tests/test_meetings.py`) expects exactly
`aadallas` and `fortworthaa` to carry `feed_obf`. "Our Area" is decided by the counties in
`spotlight: neta65_counties` (next section).

**The *New to AA?* card** (since October 2026, at the top of `/meetings/#new-to-aa`) lists the AA offices in our
Area from this list too: each office with `in_area: true` and a `site`, by its own site (never the `feed` address,
which can hold a key), once each, in the order of the file; on `/es/` the `lang: es` offices come first (today
Alcohólicos Anónimos Dallas). An office whose site is in the other language gets a small "EN" or "ES" tag. Today
that is five offices: Dallas Intergroup; Fort Worth AA Central Office; AA Central Service Office, Tyler;
Alcohólicos Anónimos Dallas; District 71 AA. The three nearby ones (`in_area: false`) are not on the card.
Adding, removing or renaming an office here changes the card at the next build. The card's aa.org links are under
`links:` ([3.11](#311-links--official-links-used-across-the-site)); the Area's own site after the offices is
`site: area_website`, named with `site: area` / `area_es`. A test (`tests/test_r12_u6_newcomers.py`, class
`RealSettings`, run by the Code check only) expects Alcohólicos Anónimos Dallas first on `/es/`.

> **Owner OK needed:** District 71 AA (Abilene) is a district's site, not a central office or intergroup. Please
> say whether it should stay on the *New to AA?* card.

### 3.10 `spotlight:` — published writers

| Key | Today | What it does |
|---|---|---|
| `home_days` | `60` | Home page "published writers": stories of the last N days (1–366; anything else: 60). |
| `list_days` | `[60, 90]` | The choices on `/published/`; the first is the default (invalid or repeated values are dropped). |
| `default_scope` | `"neta65"` | What `/published/` shows first: `neta65`, `texas` or `all` (capitals ignored; anything else: `neta65`). |
| `neta65_counties` | 75 county names | Which Texas counties count as Area 65 (a writer's place is matched with `data/geo/texas_places.json`). Also the Texas writers archive on `/published/#archive` and the "Our Area" group of the Meetings page. The comment above the list names borderline counties left out. |

Examples:
- (checked) `home_days: 0`, `list_days: [30, "x", 30, 400, 90]`, `default_scope: "Texas"` → home 60 days;
  `/published/` offers 30 and 90 days (30 first) and starts with Texas.
- Add `- Brown` to `neta65_counties` → writers from Brown County count as Area 65 on the home page, on
  `/published/` and in its Texas writers archive after the push run; that run also reads the meeting lists again,
  so the Meetings page's "Our Area" group follows in the same run.

#### `writers_archive:` — the Texas writers archive

The section right after `spotlight:`. The archive itself comes from the two exports in the repository folder
`content/archive/`, not from settings ([writers-archive.md](writers-archive.md)); this section holds its one
safety setting:

```yaml
writers_archive:
  min_rows_ratio: 0.8   # a new file with fewer rows than 80 % of the file used before is not used (0 = always use the newest)
```

| Key | Today | What it does |
|---|---|---|
| `min_rows_ratio` | `0.8` | A new archive file with fewer rows than this share of the rows of the file used before for the same magazine is **not used**: the magazine keeps its older rows and the run summary shows **CSV file to fix** ("… it looks cut off …"). `0` turns the check off (the newest file is always used). Missing → 0.8; above 1 → 1; below 0 → 0; not a number → 0.8, with a warning. |
| `folder` | not set | Another folder of the repository to read the files from (default `content/archive`). Not needed. |

Examples (the messages as `writers_archive.py` writes them):
- The Grapevine file in use had 35,942 rows; a new one has 20,000 → not used ("aagrapevine_archive_2026-12-01.csv
  has 20,000 rows, the file used before had 35,942 — it looks cut off, so the older data stays. If the smaller file
  is right, set writers_archive.min_rows_ratio: 0 in config/site.yml for one run").
- `min_rows_ratio: 0`, pushed with that file (or after it) → the file is used; then set `0.8` again.
- `min_rows_ratio: "eighty"` → 0.8 is used, and the archive's lines in the run summary say so.

An edit here shows after the push run (the archive files are read in every run).

### 3.11 `links:` — official links used across the site

Each key is an address that pages use as `site.links.<key>`. Change one here and every page using it
changes after the push run. The **weekly link check** (Sundays) tests every value starting with `http`
(plus `site.area_website`, `site.committee_page` and each podcast's `web`) and lists broken ones under "Fix
these addresses in config/site.yml" in the issue "Broken links found by the weekly check".

| Key | Where it shows |
|---|---|
| `gv_home`, `lv_home` | The footer's "official sites" (La Viña first on `/es/`), About, `/read/`, the organizer search engines see for a Grapevine or La Viña event held at a place |
| `gv_subscribe`, `lv_subscribe`, `gv_store`, `lv_store` | `/shop/` |
| `carry_the_message` | AA Grapevine's Carry the Message page: one of the two Carry the Message buttons on every page that has them, in both languages (`/shop/#carry`, the *Want to help financially?* card on About and the 404 page — since October 2026 both programs, the page language's first); the GV/LV report on English pages; the orientation "subscriptions" session |
| `lleva_el_mensaje` | La Viña's Lleva el Mensaje page (in Spanish): the other of those two buttons; the Spanish GV/LV report (as `carry_the_message`'s Spanish twin); the orientation "subscriptions" session |
| `gv_share_story`, `gv_audio_project`, `gv_photo_contest`, `lv_share_story`, `gv_contribute`, `gv_guidelines`, `lv_guidelines` | `/contribute/` (the two guidelines also in the orientation "stories" session; `gv_guidelines`, `gv_share_story` and `lv_share_story` also in the folded note *Your meeting place in "If Walls Could Talk"* of the **Photos & art** card) |
| `gvr_register`, `rlv_register` | `/gvr/` (also the *Pass it on* welcome message, the e-mails to the offices and the handover sheet), the home page's service band, the GV/LV report, the orientation "role" session |
| `gvr_office_email`, `rlv_office_email` (since October 2026) | `/gvr/#pass-it-on`: the two **Tell the office** buttons (a ready-made e-mail the rep sends from their own mail app: "E-mail the Grapevine office" / "E-mail La Viña") and the handover sheet's "Tell them" line. Today both `gvrc@aagrapevine.org`: since round 50 (the owner's decision, 2026-12-14) La Viña's is the address its own *Manual del RLV* (2025) gives for an RLV's details ("especificando en el asunto: Registro de RLV"); before, a draft, `preguntas@aagrapevine.org` (the Spanish help address of AA Grapevine, Inc. that the committee's slides give for general questions). If La Viña names another (an aalavina.org address works), put it here. The e-mails' subjects are `read.gvr.pass_mail_gvr_subject` / `read.gvr.pass_mail_rlv_subject` in `src/_i18n/read.json`. Any valid e-mail address is accepted (`tests/test_r12_u5_gvr.py`, class `OfficeAddresses`, run by the Code check only); the weekly link check does not test e-mail addresses |
| `gvr_resources`, `rlv_resources` | The `/gvr/` kits, the `/monthly/` guides, `/shop/`; `gvr_resources` also on `/contribute/` |
| `gv_apps`, `lv_apps` | The `/listen/` top card, `/offline/`, `/shop/` |
| `app_help_iphone`, `app_help_iphone_es`, `app_help_android`, `app_help_android_es` | `/offline/#steps` (the `_es` ones on `/es/offline/`). A test requires support.apple.com / support.google.com, and `/es-mx/` and `hl=es-419` in the Spanish ones |
| `weekly_open` | The "Details on aagrapevine.org" button of the Grapevine Weekly Open on `/meetings/#weekly-open` |
| `podcasts_page` | `/listen/` |
| `youtube_channel` | `/watch/` (subscribe) and the home page |
| `google_group`, `lv_whatsapp` (since round 51, the owner's links) | The two groups to join. `google_group`: the committee's own e-mail group on Google Groups — announcements only: only the committee posts; anyone can ask to join with a Google account, and anyone can read the past posts — since round 64 also the page the robot reads for **The committee's e-mails** on the Bulletin (`/bulletin/#committee-emails`; [3.6](#36-sources--what-the-robot-reads), `group_emails`), and the group's card links that list (*Past e-mails*). `lv_whatsapp`: the invite link of "LA VIÑA", the WhatsApp group the La Viña office runs (in Spanish). Each shows in three places, in both languages: `/stay-updated/#groups` (a card each with its button — the e-mail group's card also says how to be added without a Google account: a ready-made e-mail to `contact_email`), the footer's **Stay updated** column on every page (right under "All the ways to stay updated") and the **Stay up to date** step of the GVR / RLV checklist (`/gvr/#steps`, before the digest and the RSS feed; the step's words name the groups while both are set). La Viña's comes first on the Spanish pages. `google_group` is also the committee's second `sameAs` in the structured data for search engines (every page, after `site: committee_page`) and a line of the summary in `/llms.txt` · `/es/llms.txt`; `lv_whatsapp` is in neither (the group is La Viña's, not the committee's). The site search finds the #groups section while one of the two is set. **To take one off every page, leave it empty (`""`)** — don't delete the line: the pages read it, and `tests/test_site_links.py` turns the Code check red. With both empty, Stay updated has no #groups section (nor its chip) and starts with *By e-mail* again. **If the La Viña office resets the WhatsApp invite link**, the old one stops working: put the new one here |
| `gv_read_aloud` (since round 51) | "Grapevine Read Aloud": the Chrome Web Store page of a free extension for Chrome on a computer that reads aloud the stories a member opens on aagrapevine.org (English only — never aalavina.org), made by the committee's volunteers, not by AA Grapevine, Inc. A note with one button to that page (a new tab), the same on three pages in both languages (`src/_includes/macros/connect.njk` `readAloud`): `/read/` (right under the *Many stories are for subscribers* note), `/listen/#read-aloud` (its own section after the episodes) and `/accessibility/#audio`. Its small print says who made it, that it works only on aagrapevine.org and that it collects nothing — check those words (`connect.ra_fine` in `src/_i18n/connect.json`) if the extension ever changes. `""` takes the note off all three pages (and its site-search entry) |
| `aa_org`, `aa_org_es` | About (the `_es` one on `/es/about/`), the orientation "traditions" session |
| `aa_find`, `aa_is_aa_for_you`, `aa_meeting_guide` (and their `_es` twins on `/es/`) (since October 2026) | The *New to AA?* card: "Find AA near you", "Is AA for you?" and "Meeting Guide app" at the top of `/meetings/` (`#new-to-aa`) and on the 404 page. Today `https://www.aa.org/find-aa`, `…/self-assessment`, `…/meeting-guide-app`, and the same pages under `https://www.aa.org/es/…`. A test (`tests/test_r12_u6_newcomers.py`, class `RealSettings`, run by the Code check only) requires aa.org pages, each `_es` one the same page under `/es/`. Delete a line and that one link leaves the card (without its `_es` twin, the Spanish card shows the English page), and the Code check goes red |
| `asl_playlist`, `aa_big_book`, `aa_twelve_and_twelve`, `aa_accessibility_resources`, `aa_access_email` | `/accessibility/`: the ASL, audio and large-print sections (both languages). Tests pin their form (a YouTube playlist; https://www.aa.org/…; an @aa.org address) |
| `aa_big_book_es`, `aa_twelve_and_twelve_es` | Their Spanish twins, aa.org's Spanish pages of the two books (they carry the same ASL videos): the ASL list on `/es/accessibility/`, and the Twelve and Twelve's also the audio card there (read aloud in Spanish). Without a twin, that row opens aa.org's English page and says "(en inglés)", as the accessibility-resources document does (it has no Spanish version). A test requires https://www.aa.org/es/… |
| `gv_email_editorial`, `lv_email_editorial`, `gv_mail`, `lv_mail` | `/contribute/` (how to send a story); the two e-mail addresses also on `/monthly/` |
| `support_phone_us`, `support_phone_es`, `support_phone_intl` (and `support_phone_intl_es` on `/es/`) | `/shop/#help` |

> **Spanish twins (since October 2026).** Where a template reads a link through the `langLink` filter
> (`eleventy.config.js`, `LINK_TWINS`), a Spanish page shows the link's twin when the file has one: a key named
> `<name>_es`, or `lleva_el_mensaje` for `carry_the_message`. Today: the Spanish GV/LV report, the help
> phones on `/es/shop/`, the ASL list and the audio card on `/es/accessibility/`, and the *New to AA?* card's
> three aa.org links (`/es/meetings/`, and the Spanish card of the 404 page). `about.njk` (`aa_org_es`) and
> `offline.njk` (`app_help_*_es`) pick their twins in the template itself. A test (`tests/test_site_links.py`)
> checks that every key under `links:` is used by some page and that every link a template reads exists.

> **Removed in October 2026:** `sobriety_calculator`, `instagram_gv` and `instagram_lv` (no page used them), and
> the `lv_record_story` the `/contribute/` template looked for: La Viña's *Graba tu historia* link there now comes
> from `sources.lavina.record_story` (3.6), the same page the sync reads.

Example (a page that moved):

```yaml
  gv_guidelines: "https://www.aagrapevine.org/<the page's new address>"
```
→ After the push run, `/contribute/`, `/es/contribute/` and the orientation "stories" session link the new
address, and the next weekly link check tests it. A `<key>_es` next to a key gives the Spanish page its own
address only where the template reads the link with `langLink` (or `pick`), as above. A brand-new key shows
nowhere until a template uses it, and `tests/test_site_links.py` turns the Code check red until one does.

### 3.12 `library:` — official documents only

`official_hosts`: `aagrapevine.org`, `aalavina.org`, `aa.org`, `aaws.widen.net`. A document is kept on the
Documents page (`/documents/`) only when its file is on one of these hosts, or a subdomain such as `www.`. Documents on other
sites are left out, and the document search stops recording them. Empty or missing: the built-in list.

Example: remove `aaws.widen.net` → AA World Services' asset-library documents leave `/documents/` and
`/es/documents/` after the push run. Add a host → its documents appear only after the search (full runs)
records them.

### 3.13 `digest:` — the monthly digest

| Key | Today | What it does |
|---|---|---|
| `highlights` | `3` | Stories shown for each magazine issue (the rest are one link away). |
| `per_section` | `5` | Episodes, videos, documents … listed per section before "and N more". |

Both the `/digest/` page (and `/es/digest/`) and the monthly e-mail read them. Use **whole numbers**:
with `4.5` the e-mail uses 4 and the page falls back to its default (3, or 5 for `per_section`), so they
would differ; zero, a negative number or a word means 3 / 5. The page changes after the push run; the
e-mail at its next send (on the 1st of the month, after the month's first full update, at the latest on the
3rd). A test (`tests/test_digest_parity.py`) checks that the page and the e-mail pick the same items.

The e-mail is sent by a plain **SMTP** sender (not a Gmail API), and only when NETA65 (admin) has added the
secrets `SMTP_SERVER`, `SMTP_USERNAME`, `SMTP_PASSWORD` and `DIGEST_TO`. It also uses `site.title` (the
subject), `site.committee` (the From name) and `site.contact_email` (the footer and Reply-To). Recipients,
the sender code and test sends: [email-and-alerts.md](email-and-alerts.md).

### 3.14 `booth:` — the booth display

The booth display is the show that plays by itself at the committee's table (About page, `/about/#booth`). Its
slides come from `content/booth/booth.csv`, the Drive booth folder and the site's own data — the Photos page's
pictures among them ([booth.md](booth.md)); this section holds the size of its offline copy, which of the Photos
page's albums play and how many of their pictures, and the player's starting settings. Every key is optional:

```yaml
booth:
  offline_media: false
  max_file_mb: 95
  max_total_mb: 400
  photos:
    per_day: 20                         # pictures of each group in a day's show (4–200)
    leave_out: ["To Organize"]          # albums (Drive folder names) never shown at the booth
    world: ["International-Equivalent"] # albums of other countries' AA magazines (shown whole, with their credit)
    archive: ["Historical Archive"]     # albums of old Grapevine pages (shown whole, with the publishers' credit)
  defaults:
    event_name: ""        # e.g. "NETA 65 Spring Assembly" (shown big at the top)
    event_name_es: ""     # e.g. "Asamblea de Primavera de NETA 65" (blank = the English one)
    language: "both"      # en | es | both | alternate
    sound: false          # start with the sound on? (true / false)
    photo_every: 8        # one Photos-page picture every … slides (4–30) on every device that has not set its own
```

| Key | Today | What it does |
|---|---|---|
| `offline_media` | `false` | Since round 39 no video or sound file is ever published with the site (the owner's rule: "do not put the audio file on github but rather play it directly from google share"): the booth plays each one in Google Drive's own player (once someone taps **Play**) while it is online, and skips it offline. `true` also saves the booth folder's own videos and sound files for offline play — never the Media folder's, nor `site.media`'s — and publishes them with the site at `/about/booth/media/`, within the two limits below. The next run deletes the saved copies again when it goes back to `false`. |
| `max_file_mb` | `95` | With `offline_media: true`: the biggest video or sound file (MB) the deploy saves for offline play. A bigger one is not saved: the booth plays it in Google Drive's own player while it is online (skipped offline); the run's page names it (⚠ "Booth display: a file was not saved for offline"). Pictures are not held to it: they are saved as Google's 1920-pixel copies. |
| `max_total_mb` | `400` | The most (MB) of the booth folder saved for offline. The files marked `(first)`, then the ones listed first, are kept first; past the limit a picture shows only while the booth is online and a video or sound file plays in Google Drive's own player once someone taps **Play** (online only, skipped offline). Never more than 800, whatever it says: the saved files are published with the site, and GitHub Pages takes sites up to 1 GB. |
| `photos: per_day` | `20` | How many pictures of each group of the Photos page a day's show holds (4–200). The pictures play in five groups: the committee's own albums, Grapevine's covers, La Viña's covers, other countries' AA magazines (`world`) and old Grapevine pages (`archive`). Each day takes another `per_day` of each group, so every picture comes round; a group with no more than `per_day` shows them all. On November 17, 2026: 20 of 67 committee photos, 20 of 969 Grapevine covers, 20 of 61 La Viña covers, 20 of 30 other countries' covers and all 12 archive pages — 92 of 1,139 pictures. A bigger number makes `/about/booth.json` bigger (about 1–1.5 KB a picture), not the pictures' share of the show: that is `photo_every`. |
| `photos: leave_out` | `["To Organize"]` | Albums never shown at the booth, by their Drive folder's name (capitals do not matter), with the folders inside them ("To Organize / 1950s"). They stay on `/photos/`. |
| `photos: world` | `["International-Equivalent"]` | The albums of other countries' AA magazines. Each cover is shown whole (never cropped), with a caption made from its file name (`Belgium_Partage_1992-08.jpg` → "Partage · Belgium · August 1992" / "Partage · Bélgica · agosto de 1992") and the line "Cover of an AA magazine from another country. © its publisher." |
| `photos: archive` | `["Historical Archive"]` | The albums of old Grapevine pages. Each page is shown whole, as "Grapevine · October 1951" when its name starts with the issue (`1951-10-…`), with the Photos page's copyright line. |
| `defaults: event_name` / `event_name_es` | `""` | The event's name, big at the top of the booth screen (at most 80 characters): the Spanish one on Spanish slides, the English one when it is blank. A booth can type its own in the player's Settings → Event. |
| `defaults: language` | `"both"` | `en` (English slides, and pictures without words), `es` (Spanish), `both` (every slide in both languages) or `alternate` (one language, then the other). |
| `defaults: sound` | `false` | `true` starts the booth with its sound on (videos, sound files, the podcast). |
| `defaults: photo_every` | `8` | One picture of the Photos page every … slides (4–30), the groups taking turns. A booth can set its own in Settings → Timing & sound ("A picture from the Photos page every … slides"). At 8 they are one slide in 8 and about 4 % of the screen time (at the normal pace a committee photo stays 8 seconds, a cover 12, a video a minute or more); at 4, one slide in 4 and about 10 %. |

The album names match the Drive folder (`photos/To Organize/` → "To Organize"), capitals ignored, and take the
folders inside it too: "Historical Archive" also covers "Historical Archive / 1960" (the sync joins the folders
below `photos/` with " / "), but not "Historical Archives", another album. A `world` or `archive` name that matches
no album (a renamed Drive folder, a typo) is a problem line in the player's Settings → Slides and in the build log
(`[booth] …`) — *config/site.yml booth.photos.archive: no album of the Photos page is called "Historical Archiv":
check the Drive folder's name* — and turns the Code check red at its next run (`test_booth_build.Gallery.test_todays_albums`); never a `leave_out`
name, since an emptied "To Organize" is its normal end. A cover of either magazine (the covers folders) and an
archive page carry the Photos page's copyright line, word for word (`committee.photos.hero_credit`); the
committee's own photos carry none. Every other album is the committee's own: its pictures fill the screen,
captioned with the album's name. As a safety net, a picture there whose own file name or title says GV, Grapevine,
LV, La Viña, cover(s) or portada(s) as a whole word (`1965-06-Gv-00-Cover.jpg`; never "Recovery Walk"), or holds,
anywhere in it, an issue written the archive's way, its year and month with a day of 00
(`1965-10-00-I-Am-Responsible.jpg`, `Scan of 1947-11-00.jpg`), keeps the copyright line —
never because of the album's name alone: a phone or camera picture (`IMG_1234.jpg`) is titled with the album's name
and a number, so only its file name counts; still, put magazine pages in a covers folder or an `archive` album,
where they are shown whole with their issue. These pictures are never saved for offline: they come from Google's
copy, so they show only while the booth has internet.

The `defaults:` are every device's **starting** settings: a booth keeps only what was changed on it and follows the
site for the rest, and its Settings → Share & reset → **Reset the settings** brings it back to them (on the Spanish
page a booth also puts Spanish first in "both"). `photos:` is the site's: a booth cannot change which albums play or
how many pictures, but it can switch each group off (Settings → Show → From the Photos page). Saved here, they reach
`/about/booth.json` with the push run; a booth that is playing picks them up within half an hour, at its next
slide. The two limits are read by the build job's download step in the same run. A value that cannot be read keeps
the player's own default and is named in the build log (`[booth] …`) and in the player's Settings → Slides (Spanish
page: Ajustes → Diapositivas) — for example *config/site.yml booth.defaults.language: "spanish" is not en, es, both
or alternate: both is used*, or *config/site.yml booth.photos.per_day: "x" is not a number from 4 to 200: 20 is
used*.

### 3.14b `games:` — the printable games

The games under Committee › Games (`/games/`: Bingo, Word Search, Crossword, Missing Titles, the Prize Wheel, the
Raffle's printed list and Three on the Vine's table set — [games.md](games.md)). One key today:

```yaml
games:
  contact_optional: false
```

| Key | Today | What it does |
|---|---|---|
| `contact_optional` | `false` | May a visitor print without the **Meetings & contact** strip (our meetings, how to write to us, the QR code to our site)? `false` — the owner's rule since December 4, 2026 ("USERS MUST print with meetings and contact info"): no. Every page any game prints carries it, the answer keys too (a key a little smaller for it, Missing Titles' full pages of memory cards with all the cards a little smaller; the raffle's printed list at the foot of each page — in Safari only at its end, [raffle.md](raffle.md)); each game's *Meetings & contact* switch stays where it was, greyed out and on, with *Always printed: every page carries it.*; a link with `info=0` (Bingo's `strip=0`) or a browser that kept the switch off prints it all the same. `true`: the switch works again, as in round 43 — on at first, a visitor may turn it off, and the answer keys (and a page of memory cards that is full) print without it. |

Leaving it out (or the whole `games:` section) is `false`. Any other value — `yes`, `"true"`, `1` — counts as `false`
too, and the build says so: *[config] config/site.yml games.contact_optional is "yes" — write true or false (every
printed page carries Meetings & contact until then)* (a warning in Website update's run summary; the Code check's strict
build fails on it). Read by the build alone (`src/_data/games.js`, never the sync); live with the push run.

### 3.15 `config/carry.yml` — "Put this issue to work"

Every text is a pair `{ en: "…", es: "…" }`, and both languages are required.

| Key | Format | Where it shows |
|---|---|---|
| `intro` | `{en, es}` | The lead of `/monthly/#ways` |
| `source` | `{en, es}` | The "Source:" line under the ways |
| `ways` | 10 entries: `id`, `icon` (a [Lucide](https://lucide.dev/icons) name), `title` and `text` `{en, es}` | The cards on `/monthly/#ways`; the "10 ways" link on each month's page |
| `story_note` | `{en, es}` | The note under the ways, with a link to `/contribute/` |
| `guides` | `{en, es}`, optional | "Serving as your group's GVR or RLV?", with links to the GVR Workbook and RLV manual among the official documents and to `links.gvr_resources` / `rlv_resources` |
| `tips` | `"YYYY-MM":` (the Grapevine **issue** month, in quotes) → a list of `{ way: <a ways id>, text: {en, es} }` | That month's toolkit, `/monthly/YYYY-MM/` ("Put it to work"); the GV/LV report; the presentations' monthly slide; the orientation "tip" example |

Theme names are not stored here: the pages show the issue's own theme, or the editorial calendar's. The
`# Theme` comment after each key is only a reminder. Today's tips run from `"2026-09"` to `"2027-12"`.

Example — the next editorial year, appended at the end of `tips`:

```yaml
  "2028-01":   # next January's theme (a reminder only)
    - way: group-topic
      text:
        en: "Read one short story aloud and ask the group how it fits their own experience."
        es: "Lean en voz alta una historia corta y pregunten al grupo cómo se relaciona con su propia experiencia."
```
→ `/monthly/2028-01/` and `/es/monthly/2028-01/` show this tip under the "Bring it to your group and talk
about the new issue" way (with its icon) once that toolkit page exists.

A mistake **stops the build** on GitHub (red ✗ on Website update and Code check; the site stays as it was
until it is fixed). For example `way: "newcomers"` (there is no such way) →
*[carry] config/carry.yml: tips 2028-01 #1: unknown way "newcomers"*; a missing Spanish text →
*… tips 2028-01 #1 text: missing "es"*. Also reported: a duplicate way id and a key that is not
`"YYYY-MM"`.

### 3.16 `config/expenses.yml` — the Tracker's starting lists

The Tracker (`/tracker/`, `/es/tracker/`) keeps each visitor's entries and settings in their own browser.
This file gives the lists everyone starts with. The names of the categories, the service activities and the payment
methods also print on each visitor's **service expense report** ([README, The Tracker](../README.md#print-the-service-expense-report-with-graphs)).

| Key | Rules |
|---|---|
| `tones` | Colours that exist: `gv`, `lv`, `grape`, `vine`, `rose`, `teal`, `gold`, `slate`. |
| `icons` | Lucide icon names (the icon picker). Every category's icon must be in this list. |
| `categories` | `id` (lower-case letters, digits and `_`, **no dashes**; never rename one: exported CSV files map by it), `type` (`expense`, `mileage`, `received`, `giveaway`, `stock` — each type needs at least one category), `template` (`general`, `books`, `subscription`, `lodging`, `meal`, `printing`, `travel`, `mileage`, `received`, `giveaway`, `stock`), `icon`, `color` (a tone), `label` `{en, es}`; optional `default_funder`, `default_claim` (`none` / `to_request`), `giveaway_default: true`. |
| `funders` | `id`, `kind` (`self`, `area`, `district`, `group`, `committee`, `person`, `other`), `name` `{en, es}`. `me` with kind `self` is required. |
| `methods` | `id`, `name` `{en, es}`. `direct` = paid by the funder directly (left out of "my spending"). |
| `activities` | `id`, `name` `{en, es}`: the service report's sections, in this order in its tables. Its graphs (since December 2026) put the largest amount first instead. The same goes for `categories`. |
| `rates`, `default_rate` | Each rate: `id`, `name` `{en, es}` and `rate` as text with up to 3 decimals (`"0.14"`), or `""` for the visitor to fill in. `default_rate` is a rate id (today `irs_charity`). |
| `defaults` | `funder`, `method`, `round_trip`. |
| `panels` | `{id, from, to}` dates, `from` not after `to`. Since October 2026 (Tracker 1.2.0) the Tracker works the panels out by itself: Area 65's terms start on January 1 of an odd year, and Panel N starts in 1950 + N (Panel 75: 2025–2026, Panel 77: 2027–2028, Panel 79: 2029–2030). The period filters and the report offer the current panel, the panel of every year that has an entry, and every panel listed here. An entry here only changes a panel's dates or adds one: **nothing needs adding every two years**. Today it lists Panel 75 and Panel 77. |
| `renewal_days`, `backup_reminder_days` | Whole days, 1–365 (today 60 and 30). |

Example — a new category:

```yaml
  - id: hospitality
    type: expense
    template: general
    icon: coffee
    color: gold
    label: { en: "Coffee & hospitality", es: "Café y hospitalidad" }
```
→ It appears at the end of every visitor's category list the next time they open `/tracker/`.
`id: "coffee-hospitality"` would stop the build: *[expenses] config/expenses.yml: categories
coffee-hospitality: ids are lower-case letters, digits and _*; so would an icon missing from `icons`
(*… icon "cup-soda" is not in the icons list*).

How a change reaches people who already use the Tracker (checked with the Tracker's own code):
- a **new** category, funder, method, activity or rate is added at the end of their lists;
- a **reworded** label reaches everyone who has not renamed it themselves;
- a built-in item a visitor deleted stays deleted;
- a **changed number does not**: someone who has used the Tracker keeps the rate stored in their browser
  (change `"0.14"` to `"0.15"` and they still have 0.14). New visitors get the new rate; tell the others to
  change it in the Tracker's Settings → Mileage.

Tests (`tests/test_expenses_page.py`): unique ids, known types, templates, tones and kinds, the 21 standard
category ids (`books` … `stock_in`) must exist, `default_rate` is `irs_charity`, and more.

### 3.17 `config/history.yml` — the timeline on the About page

| Key | Format |
|---|---|
| `official: grapevine`, `official: lavina` | Links to the official histories, under the timeline (a test requires https://www.aagrapevine.org/…). |
| `milestones` | **Oldest first.** `year`: `"June 1944"`, `"Summer 1996"` or `"1948"` (an English month or season, then the year); `type`: `grapevine`, `lavina` or `both`; `title` `{en, es}` (a short heading, no full stop); `desc` `{en, es}`. |

The Spanish label is made from `year`: "June 1944" → "Junio de 1944", "Summer 1996" → "Verano de 1996",
"1948" stays "1948". The timeline shows on `/about/#history` and `/es/about/#history`, grouped by decade,
with filters All / Grapevine / La Viña and "Show all".

Example — a new milestone, placed last:

```yaml
  - year: "October 2026"
    type: both
    title:
      en: "New prices announced for 2027"
      es: "Se anuncian nuevos precios para 2027"
    desc:
      en: "AA Grapevine announces new subscription and book prices, starting January 1, 2027."
      es: "AA Grapevine anuncia nuevos precios de suscripciones y libros a partir del 1 de enero de 2027."
```
→ A new card in the 2020s on both About pages ("October 2026" / "Octubre de 2026"), counted under both
filters. **But Code check turns red**: `tests/test_history.py` expects exactly 40 milestones — change the 40
(search for `len(self.ms), 40`) in the same commit. The test also checks the wording: curly quotes only
(“ ” ’ in English, « » in Spanish, never `"` or `'`), no words such as PDF, robot, bot, crawl or
automatically, and headings without a full stop.

These stop the build (the site stays as it was until fixed): an unreadable year (`"Octobre 2026"` →
*milestone 41 (Octobre 2026): year must look like "June 1944", "Summer 1996" or "1948"*), an unknown type,
a year out of order, a missing language, an official link that does not start with https://.

### 3.18 `config/orientation.yml` — "GVR / RLV 101"

The pages: `/orientation/` (the hub, slides and printable handout) and one page per session,
`/orientation/<id>/` and `/es/orientation/<id>/`. Every text is `{en, es}`. Wording (the file's header):
"sessions", "facilitator", "review questions", "position" — never lesson, course, class, training,
trainer, quiz or job.

| Key | Format |
|---|---|
| `panel: number`, `panel: starts` | `77`, `"2027-01"` → the placeholders `{panel}` and `{panel_start}` ("January 2027" / "enero de 2027"). The hub's welcome card and its title slide say "Panel 77 · starts January 2027" until that month, and "Panel 77 · since January 2027" from it (the build's day, Central time): nothing to change on January 1. |
| `lessons` | The six sessions: `magazines`, `role`, `literature-table`, `subscriptions`, `stories`, `traditions`. Each: `id` (the page address: lower-case letters, digits, dashes — keep it), `icon`, `minutes`, `example` (`issue`, `meeting`, `tip`, `botm`, `deadline`, `poster`: the live example the page shows), `title`, `summary`, `goal`, `points` (3–6, each `{title, text}`), `try`, `discuss`, `links`, `check` (3 questions × 3 `options`, `answer` 1–3, `why`). |
| `links` items | A `label` `{en, es}`, plus `href` (a page of this site, without `/es/`), **or** `link` (a key of `links:` in `config/site.yml`; `link_es` for the Spanish page), **or** `url` (https://; `url_es`). `pub: gv` / `lv` puts La Viña's link first on Spanish pages. |

Placeholders filled on the pages: `{rule_lc}` ("every third Wednesday of the month", from `meeting:`),
`{time}` ("7:00 – 8:00 PM"), `{panel}`, `{panel_start}`. Anything else in braces stays as typed.

Example — the next panel:

```yaml
panel:
  number: 79
  starts: "2029-01"
```
→ The "role" session reads "Panel 79 of our Area runs for two years from January 2029" / "El Panel 79 de
nuestra Área dura dos años a partir de enero de 2029". (The presentations' `{live:panel}` comes from the
Drive panel folder's name instead.)

Two kinds of checks:
- **The build stops** on a missing language, fewer than 3 or more than 6 points, a session without
  exactly 3 questions, a question without 3 options, an `answer` outside 1–3 (*lesson 1 question 1: answer
  must be 1–3*), a bad or repeated `id`, an unknown `example`, `minutes` outside 3–12, a link without
  `href`, `link` or `url` (or a `url` that does not start with https://), or a `panel: starts` that is not
  `"YYYY-MM"`.
- **The build works, but a test fails** (`tests/test_orientation.py`: Code check red; Website update still
  publishes, because it leaves the tests that judge this file to the Code check — fix the file soon): not exactly
  6 sessions; `minutes`
  outside 5–8 (so `minutes: 10` builds but fails the test); a summary over 110 characters (English) or 135
  (Spanish); a title over 32; a point over 240; the right answer always in the same place; an unknown
  placeholder; a banned word; a link that does not resolve (`link` must be a key in `links:`, `url` must
  be on aagrapevine.org or aalavina.org).

### 3.19 `config/presentations/` — the web presentations

One YAML file per deck — 15 in December 2026, in their `order`: `orientation-workshop`, `information-workshop`,
`writing-workshop`, `committee-meeting`, `grapevine-meeting` (the Grapevine Meeting's script), `welcome-panel-77`,
`booth-visit`, `conference-prep`, `recording-workshop`, `taller-de-escritura`, `orientacion-rlv`,
`history-grapevine-la-vina`, `historia-grapevine-la-vina` and, since round 52, `chairing-workshop` and
`taller-de-coordinacion` (what each one is: [presentations.md](presentations.md)) — shown on
`/orientation/#presentations`. Their `{live:…}` facts come from the settings above: `contact_email`, the site
address, `meeting:` (its Google Meet link and code, and each meeting's guest speaker), `phone_access:`,
`price_changes:`, the La Viña workshop and the Grapevine Meeting in `recurring_events:` and
`lavina_weekly_open:`. The committee meeting deck's `paperwork:` block (the
chair's agenda e-mail, reminder and draft notes) follows `meeting:` and `site: committee_es` too
([presentations.md §3.22](presentations.md#322-the-chairs-paperwork-agenda--notes)). One deck problem stops the
build. Everything else: [presentations.md](presentations.md) and
[config/presentations/README.md](../config/presentations/README.md) (editing that README does not start a
rebuild).

### 3.20 `content/instagram.yml` — Instagram posts added by hand

Usually `posts: []`: the site reads @alcoholicsanonymous_gv and @alcoholicosanonimos_lv by itself. Add a
post only when the automatic check missed it, or to feature an older one. The file is read by the **full daily
run**, and by the push run of the save that changes it: that run also reads Instagram
(`scripts/ops/push_modules.py`), without the look-ups of each post's own page.

```yaml
posts:
  - url: https://www.instagram.com/p/DAbcdEFgh12/
    account: gv
    caption: "Our booth at CityWide Dallas"
  - https://www.instagram.com/reel/C9xYz123AbC/
  - url: https://www.instagram.com/alcoholicosanonimos_lv/p/C8LvPost001/
    account: "@alcoholicosanonimos_lv"
```
→ (checked) Three posts on `/instagram/`, the home Instagram card, What's New and the digest, after the push run
(a picture or caption the accounts' pages did not give comes with the next full run): the first as Grapevine's
with our caption; the reel without `account`, shown as Grapevine's unless the look-up finds its account; the
third as La Viña's.

Per entry: `url` (or `link`) of a post or reel (`/p/`, `/reel/`, `/reels/`, `/tv/`, with or without the
account in the address) or a `shortcode`; optional `account` (`gv`, `lv`, or the username with or without
`@`), `caption` (shown instead of Instagram's) and `date` (otherwise worked out from the post's code). A
plain address on its own line works too. Posts listed here are never removed automatically; delete an
entry to remove the post (the push run of that save). Problems (*unknown account 'aa' (use gv or lv)*, *no Instagram
post link found in …*, *YAML error — …*) never stop anything: they appear under **Notes** in the run
summary (at most two per source), not on `/status/`. How Instagram is read:
[automatic-sources.md](automatic-sources.md).

---

## 4. What happens after you save

Every saved settings file starts two GitHub Actions runs (editing `config/presentations/README.md` starts
only Code check):

- **Website update, the push run** — a *quick* run: it reads the committee's Drive, the bulletin, the
  podcasts, the writers archive files and the two daily quotes, rebuilds the data, builds the whole site from the
  current files and publishes it. The tests before publishing do not run again for a settings file: they test the
  code, and since October 2026 the committee's files are not part of the code's fingerprint
  ([automation-and-troubleshooting.md §4.8](automation-and-troubleshooting.md#48-the-tests-before-publishing)).
  Usually **about 3 minutes** (the posters' share pictures take about one of them). When the save changed
  a setting that a source of the full daily run reads (YouTube, Instagram, the editorial themes, the weekly open
  meetings, the story lines, the meeting lists, the event calendars), that source runs in the same push run
  (`scripts/ops/push_modules.py` compares `config/site.yml` with its copy from before the save; the run summary
  says **Also run for this push**). It is listed in the Actions tab under your commit message.
- **Code check (tests and test build)** — every test, a strict test build and the browser checks (about 20–30
  minutes). It publishes nothing; a red ✗ there means a test disagrees with the change
  ([section 7](#7-troubleshooting)). The push run has published it all the same, leaving out what the build
  could not use: fix the file soon. (What the build itself refuses — a `config/site.yml` YAML cannot read, a
  mistake in `carry.yml`, `orientation.yml`, `history.yml`, `expenses.yml` or a deck that stops the build — is
  not published: the site stays as it was until it is fixed.)

Only one Website update run works at a time. If another one is still going when you save (for example the
full daily update, in the morning), the push run waits for it to finish, so the change shows that much
later.

The rest — the magazine stories, the store's pages and the document search — waits for the **full daily
update** ("Nightly full update" in the Actions tab). GitHub's schedule asks for it at 07:17 UTC (2:17 AM CDT,
1:17 AM CST) — deliberately 4 hours early, because GitHub starts timed runs hours late — so lately it starts
about 9:30 AM to 1:30 PM Central (November 2026). The
document search may use up to 40 minutes of it (`sources: crawler: minutes_per_run`), plus up to 40 for
translations; in November 2026, with every page already found, full updates took
12–25 minutes (once about 45). On the 1st of the month, and when no full update has run for 30 hours, the Morning check
starts one too.

**Don't want to wait?** Actions → **Website update** → **Run workflow**, leave "skip_crawl" and "morning"
unticked, and click **Run workflow**. Type `0` in "crawl_minutes" for a full update without the document
search (faster). Write access is enough (MKP715).

| You saved … | Live after the push run | Waits for the next full update |
|---|---|---|
| `site:` (all keys), `meeting:`, `recurring_events:`, `price_changes:`, `store_offers:`, `drive:`, `phone_access:`, `links:` | Yes | — |
| `sources: grapevine / lavina` | The links on the pages; `quote_page`; and what the push run reads again when its key changed: deadlines and themes, the Weekly Open, the story lines (a changed `base`: those and the event calendars) | The magazine stories (`magazine_hub`) and the shop (`botm`, `subscriptions`, `subscription_regions`, `specialty`) |
| `sources: crawler` | — | Yes |
| `sources: youtube` | Yes (the channels' feeds) | The full listing of older videos |
| `sources: instagram` | Yes | The look-ups of single posts |
| `sources: podcasts` | Yes | Looking for new feeds |
| `sources: ics_feeds` | Yes (each calendar is asked at most once in about 20 hours) | — |
| `sources: area_emails` | Yes (`archive_url`: the push run reads the Area's archive page again; `subscribe_url`, `show`: a rebuild) | — |
| `sources: group_emails` | Yes (`read` — and `links: google_group` —: the push run reads the group's page; `show`: a rebuild) | — |
| `grapevine_weekly_open:`, `lavina_weekly_open:` | Yes | — |
| `meetings:` | Yes (the push run reads the meeting lists again) | — |
| `spotlight:` | Yes (home, `/published/` and its Texas writers archive; `neta65_counties` also the Meetings page's "Our Area") | — |
| `writers_archive:` | Yes | — |
| `library:` | Removing a host | A new host's documents |
| `digest:` | The `/digest/` page | The e-mail: at its next monthly send |
| `booth:` | Yes (`/about/booth.json`, and the media limits in the same run's download step); a booth that is playing takes it within half an hour | — |
| `games:` | Yes (every game's page; a page already open takes it when it is opened again) | — |
| `config/carry.yml`, `expenses.yml`, `history.yml`, `orientation.yml`, `presentations/*.yml` | Yes — and a mistake **stops the deploy** | — |
| `content/instagram.yml` | Yes (the push run also reads Instagram) | The look-ups of single posts (their pictures and captions) |

---

## 5. Where each setting shows

| Page (English / Spanish) | Settings that feed it |
|---|---|
| Every page: browser tab, footer | `site: title`, `committee` (©), `area_website` and `contact_email` (footer buttons); `links: gv_home`, `lv_home`; since round 51 `links: google_group`, `lv_whatsapp` (the two groups to join, in the *Stay updated* column) |
| Home `/`, `/es/` | `meeting:` (next-meeting card, Join); `recurring_events:` (the hero's next Grapevine Meeting card; "Upcoming events"); `spotlight: home_days`; `links: gvr_register`, `rlv_register`, `youtube_channel`; `lavina_weekly_open:`; `sources: grapevine / lavina: quote_page` (the two daily quotes) |
| `/meetings/` | `meeting:` (#committee-meeting, with `platform` and `note` / `note_es` in *Who can come*); `grapevine_weekly_open:`, `lavina_weekly_open:` and `links: weekly_open` (#weekly-open); `meetings:` and `spotlight: neta65_counties` (#grapevine-meetings); `contact_email` (the question button under the Grapevine meetings); `links: aa_find`, `aa_is_aa_for_you`, `aa_meeting_guide` (`_es` on `/es/`), the `meetings: feeds` offices with `in_area: true`, `site: area_website` and `area` / `area_es` (#new-to-aa, the *New to AA?* card); `meeting: oiaa_listing` (our listing in OIAA's meeting directory, in both meetings' *How to join*) |
| `/404.html`, `/es/404.html` | `contact_email`; the short *New to AA?* card in both languages: `links: aa_find`, `aa_is_aa_for_you`, `aa_meeting_guide` and their `_es` twins; the Carry the Message card: `links: carry_the_message`, `lleva_el_mensaje` |
| `/events/`, `/events.ics`, `/es/events.ics` | `meeting:`, `recurring_events:`, `events_until` (how far ahead), `sources: ics_feeds`; `site: committee` (the meeting's title, and the organizer of our own events for search engines); `contact_email`; for search engines also `site: area` / `area_es`, `area_website` (the organizer of the Area's own events: an assembly, an ACM, its town hall, its GSR/DCM orientations) and `links: gv_home`, `lv_home` (La Viña's and Grapevine's events); `grapevine_weekly_open: zoom_url`, `lavina_weekly_open:` (#ev-weekly: the weekly open meetings' cards, their Join on Zoom; since round 36 also their weekly entries in `/events.ics` and `/es/events.ics`) |
| `/accessibility/` | `phone_access:` and the weekly open meetings' Zoom IDs (#phone); `meeting:` (our meetings on Google Meet: no number to call); `links: asl_playlist`, `aa_big_book`, `aa_twelve_and_twelve` (`aa_big_book_es` and `aa_twelve_and_twelve_es` on `/es/`), `aa_accessibility_resources`, `aa_access_email`; `links: gv_read_aloud` (#audio: the Grapevine Read Aloud note, since round 51); `contact_email` (#feedback); `meeting: chair_email` (for anyone who cannot join online) |
| `/listen/`, `/watch/` | `site: listen`, `watch`; `links: gv_apps`, `lv_apps`, `podcasts_page`, `youtube_channel`; `links: gv_read_aloud` (`/listen/#read-aloud`, since round 51); `sources: podcasts`, `youtube` |
| `/read/` | `links: gv_home`, `lv_home` and `sources: grapevine / lavina` (`base`, `magazine_hub`: the magazines' own pages, where the stories open); `links: gv_read_aloud` (the Grapevine Read Aloud note under *Many stories are for subscribers*, since round 51) |
| `/about/` | `site: area`, `committee_page`, `area_website`, `contact_email`, `about_videos` and `media` (#videos: the committee's videos in Google Drive's own player); `links: gv_home`, `lv_home`, `aa_org`, `carry_the_message`, `lleva_el_mensaje` (the Carry the Message card, `#ctm`); `config/history.yml` (#history); the next meeting date; `booth:` (#booth, the booth display's starting settings, the size of its offline copy and which of the Photos page's albums play; its live slides use `meeting:`, `recurring_events:`, `lavina_weekly_open:`, `price_changes:`, `site: committee` and `about_videos` too) |
| `/shop/` | `store_offers:` (#offers, with the stores' banners from Drive `flyers`; the month pages name the offer too, in *Keep up all month* and the month's message); `price_changes:` (#price-changes, and the *What it would cost* card, #group-cost); `links:` (stores, subscriptions, `carry_the_message` and `lleva_el_mensaje` — both, #carry —, support phones); `sources: grapevine / lavina` (Book of the Month, prices, specialty items, and since round 40 the books — #books: `books`, `book_titles`, `book_art`; an announced `price_changes:` → `books_more` shows its note there) |
| `/contribute/` | `links:` (share a story, guidelines, e-mails, mail; the "If Walls Could Talk" note); `sources: lavina` (themes, record your story: `record_story`), `sources: grapevine: audio_project`; `contact_email` (the story recorder's *Email it to the committee*) |
| `/gvr/` | `links: gvr_register`, `rlv_register`, `gvr_resources`, `rlv_resources`, `gvr_office_email`, `rlv_office_email` (#pass-it-on); `links: google_group`, `lv_whatsapp` (#steps, *Stay up to date*: the two groups to join, since round 51); `meeting:` (date, time, platform, chair e-mail); `site: committee` / `committee_es` (the announcement) and `area` / `area_es` (the e-mails to the offices); `site: about_videos` and `media` (the two videos beside *Did you know?*, in Google Drive's own player); the orientation's total minutes |
| `/games/bingo/` (and the small card of `/gvr/#bingo`) | `meeting:` (the committee meeting's square and the cards' *Meetings & contact* strip; `chair_email`, else `contact_email`: the cards' e-mail); `recurring_events:` → `grapevine-meeting` (our Grapevine Meeting); `lavina_weekly_open:` (La Viña's open meeting); `site: committee` / `committee_es`, `area` / `area_es`, `url` (the site's address and the QR code). The squares themselves: `content/bingo/bingo.csv` ([Bingo cards](bingo.md)) |
| `/games/` and the games under it (round 40) | `site: url` (the address every game's sheets print in their small print); `games: contact_optional` (round 44: whether a visitor may print without the Meetings & contact strip — every game's switch); `/games/missing-titles/`: `sources: grapevine / lavina` → `books`, `book_titles`, `book_art` (through the nightly shop sync: the covers and the titles the game prints) |
| `/monthly/`, `/monthly/YYYY-MM/` | `config/carry.yml`; `meeting:` (also the guest speakers; the Area report at #report: `chair_title` / `chair_title_es`, `chair_email`, `online_url`, `meeting_id`, `note` / `note_es`); `recurring_events:` (the Grapevine Meeting too); `price_changes:`; `links: gvr_resources`, `rlv_resources`, editorial e-mails |
| `/digest/` and the monthly e-mail | `digest:`; `site: title`, `committee`, `contact_email`; `meeting: chair_email` (the page's "Write to the chair") |
| `/orientation/` and its sessions | `config/orientation.yml`; `meeting:` (`{rule_lc}`, `{time}`); `links:` (`link:` keys); `config/presentations/` |
| `/tracker/` | `config/expenses.yml` |
| `/published/` | `spotlight:` (also the Texas writers archive's Area 65, `#archive`); `writers_archive:`; `contact_email` ("Email the committee") |
| `/documents/` (the old `/library/` and `/portfolio/` forward here) | `library:` (the official documents); `drive:` (the committee's files; `pinned_flyers`: the flyers shown first in "Flyers to share" and in the list filtered to flyers); `contact_email` ("Ask for upload access") |
| `/offline/` | `links: app_help_*`, `gv_apps`, `lv_apps` |
| `/share/` | `meeting:` and `recurring_events:` → `grapevine-meeting` (the poster's two meetings); `site: title`, `contact_email` (on the poster) |
| `/bulletin/` | `drive:` (the bulletin folder, *For committee members*); `contact_email` (ask for access); `sources: group_emails` and `links: google_group` (#committee-emails: the committee's own e-mails, the **Get the committee's e-mails** button, how many before *Show all*); `sources: area_emails` (#area-emails: the Area's e-mails, the **Get the Area's e-mails** button, how many before *Show all*) |
| `/stay-updated/` | `links: google_group`, `lv_whatsapp` (#groups, since round 51: a card for each group that is set; none set, no section — the e-mail group's with *Past e-mails*, since round 64, while the Bulletin lists one); `contact_email` (the digest by e-mail, and asking to be added to the e-mail group without a Google account); `sources: area_emails: subscribe_url` (the Area's e-mails card, #email) |
| `/instagram/` | `sources: instagram: accounts`; `content/instagram.yml` |
| `/status/` | `site: repository` (Actions button), `morning_goal` (the daily quote's mornings); `sources: ics_feeds` ("Other calendars") |
| RSS `/feed.xml`, `/es/feed.xml` | `site: url`, `contact_email` |
| Search engines: every page's structured data (README → "Search engines") | `site: committee`, `committee_es`, `area`, `area_website`, `committee_page`, `contact_email`, `title` (since round 35 the site's name is `title` + " — NETA 65"); `links: google_group` (since round 51 the committee's second `sameAs`, after `committee_page`; never `lv_whatsapp`); `site: search_engines` (`bing_verification` / `yandex_verification`: home page only; `indexnow_key`: the key file and Website update's IndexNow step; `ai_training`: `/robots.txt`, since round 35) |
| AI tools: `/llms.txt`, `/es/llms.txt` (since round 35) | `site: title`, `committee` / `committee_es`, `area` / `area_es`, `area_website`, `links: gv_home` / `lv_home`, `contact_email`, `links: google_group` (since round 51: the summary's line on the committee's announcements by e-mail); the committee meeting (`meeting:`) and our own online `recurring_events:` — as rules and times only, never their links, IDs or codes |
| The presentations | `{live:…}` facts from `contact_email`, the site address, `meeting:`, `phone_access:`, `price_changes:`, `store_offers:` (the committee meeting's *Special offers* slide, `{live:store_offers}`: each offer with its days, switching when an offer starts or ends), `recurring_events:`, `lavina_weekly_open:`; the committee meeting's *Agenda & notes* also `meeting:` (its dates) and `site: committee_es` (the reminder's Spanish paragraph, `{paper:committee_es}`) |

---

## 6. Going further: change the code

### How a setting reaches a page

- **The website build.** [`src/_data/site.js`](../src/_data/site.js) reads `config/site.yml` and hands the
  templates `site`: every key of `site:`, plus `meeting` (with `platform`, Zoom when left out, and `online_url`, an older `zoom_url` when there is none), `recurring_events`,
  `drive`, `sources`, `links`, `phone_access`, `digest`, `lavina_weekly_open` (and since November 2026
  `grapevine_weekly_open`), and since October 2026 `meetings`
  and `spotlight` (so `/meetings/` still lists each office's site when `data/site/meetings.json` is missing).
  **Not** handed over: `price_changes`, `library` — they reach the pages only through the synced data files. On
  GitHub, `url` and `repository` are replaced (search for `process.env.SITE_URL`), and `timezone` is always a
  real zone (`TZ` from `eleventy.config.js`: America/Chicago when the setting is not one).
  Since November 2026 also `store_offers` (read by `shopOffers()` in `eleventy/filters/shop.js`).
- **The `pick` filter** ([`eleventy.config.js`](../eleventy.config.js), search for `addFilter("pick"`):
  `site | pick(lang, "title")` gives `title_es` on Spanish pages when it exists, else `title`. So a
  `<key>_es` next to any key works wherever a template reads it with `pick`.
- **The meeting's dates**: [`src/_data/meeting.js`](../src/_data/meeting.js) and
  `eleventy/filters/committee.js` (`meetingDates`, `meetingTitle`, `meetingDescription`), both reading the
  block through `monthlyRule()` in `eleventy.config.js` — the same rules as `meeting_rule()` in
  [`scripts/sync/meeting.py`](../scripts/sync/meeting.py), so the pages and the data always agree.
- **The other files**: `src/_data/carry.js`, `expenses.js`, `history.js`, `orientation.js`,
  `presentations.js`. Each checks its file; with `I18N_STRICT` set (as on GitHub) a problem stops the build.
- **`booth:`** is read straight from `config/site.yml` (not through `site.js`, and never by the sync): by
  [`src/_data/booth.js`](../src/_data/booth.js) (`boothDefaults()` in
  [`eleventy/filters/booth.js`](../eleventy/filters/booth.js): a value it cannot read is a problem line, never a
  stopped build) and by [`scripts/build/booth-media.mjs`](../scripts/build/booth-media.mjs) (the two limits,
  through `parseBoothConfig()` in `booth-media-core.mjs`).
- **`games:`** is read straight from `config/site.yml` too (not through `site.js`, never by the sync): by
  [`src/_data/games.js`](../src/_data/games.js) → `games.contactOptional` (`contactOptional()` in
  [`eleventy/filters/games.js`](../eleventy/filters/games.js): a value it cannot read is `false` and a build warning
  `[config]`), which the games' pages hand their scripts (`#gm-info`'s `optional`, Bingo's `#bingo-data` `infoOptional`).
- **The daily sync**: `load_config()` in [`scripts/sync/common.py`](../scripts/sync/common.py) reads
  `config/site.yml` once per run, and each module reads its own section: in
  [`scripts/sync/build_data.py`](../scripts/sync/build_data.py) `committee_meetings()`,
  `recurring_specs()`, `price_change_specs()` (→ `specs()` in `scripts/sync/price_changes.py`),
  `feed_specs()`, `spotlight_settings()`, `quote_days()`; `lavina_item()` in `scripts/sync/weekly_open.py`;
  `main()` and `crawl()` in [`scripts/sync/drive.py`](../scripts/sync/drive.py); `settings()` in
  `scripts/sync/meetings.py`; `load_manual()` in `scripts/sync/instagram.py`; `min_rows_ratio()` and
  `archive_dir()` in [`scripts/sync/writers_archive.py`](../scripts/sync/writers_archive.py).
- **Which settings a push re-reads at once**: `SETTINGS` in
  [`scripts/ops/push_modules.py`](../scripts/ops/push_modules.py) lists, for each source only the full daily run
  reads, the parts of `config/site.yml` it reads while it syncs. A setting you add to such a source belongs there
  too (`tests/test_push_modules.py` checks that each one exists in `config/site.yml` and is named in its module).

### Example: a new detail on the committee meeting

Goal: a short "before you join" note in the "How to join" card on `/meetings/`.

1. In `config/site.yml`, under `meeting:`:
   ```yaml
     join_note: "The waiting room opens 10 minutes early."
     join_note_es: "La sala de espera se abre 10 minutos antes."
   ```
   Templates can already read it as `site.meeting.join_note`: no loader change is needed.
2. In [`src/pages/meetings.njk`](../src/pages/meetings.njk), find the "How to join" card (search for
   `committee.meeting.how_to_join_text`) and add, right after that paragraph:
   ```njk
   {%- set joinNote = m | pick(lang, "join_note") -%}
   {% if joinNote %}<p class="mt-2 max-w-[60ch] text-sm text-muted">{{ joinNote }}</p>{% endif %}
   ```
   (`m` is `site.meeting` in that template; `pick` gives `join_note_es` on `/es/meetings/`.)
3. Other places, if wanted: the home card in `src/pages/index.njk` (`mt` is `site.meeting`; search for
   `home-meet-join`), the poster in `src/pages/share.njk` (the `meetBlock` macro), the calendar text in
   `meetingDescription()` in `eleventy/filters/committee.js`, and — for `data/site/events.json` and the
   e-mail — the `extra` of each item in `committee_meetings()` in `scripts/sync/build_data.py`.
4. A fixed label (for example a heading) goes in `src/_i18n/committee.json` with both `en` and `es`. A key
   the template asks for that no file has stops the build on GitHub; a missing language shows the English
   text on the Spanish page and turns Code check red (`tests/test_i18n_keys.py`)
   ([translations.md](translations.md)).

### Example: a new top-level section

To add, say, `notice:` to `config/site.yml`, hand it to the templates in `src/_data/site.js`, next to
`digest: cfg.digest || {},`:

```js
    digest: cfg.digest || {},
    // a short site-wide notice (config/site.yml notice:) — templates read site.notice.<key>
    notice: cfg.notice || {},
```
The sync scripts read it with `load_config().get("notice") or {}`.

### Other changes, and where they are made

| You want … | Where |
|---|---|
| A new detail on a monthly event | [flyers-and-events.md](flyers-and-events.md) (`recurring_specs()` → `recurring_events()` → `shapeEvent` → `src/pages/events.njk`) |
| A new kind of plan in `price_changes` | `TYPES` in `scripts/sync/price_changes.py` (search for `TYPES = ("print"`), plus `eleventy/filters/shop.js` |
| A new `{live:…}` fact in the presentations | [presentations.md](presentations.md) (`liveFacts()` in `eleventy/filters/presentations.js`) |
| A 41st history milestone | Change the 40 in `tests/test_history.py` (search for `len(self.ms), 40`) |
| A 7th orientation session | Change the 6 in `tests/test_orientation.py` (search for `len(self.lessons), 6`) |
| Another presentation | the steps in [presentations.md](presentations.md) §6.4 (`DECKS` in `tests/test_presentations.py`, the deck names in `tests/test_presentations_core.py`: search for `"committee-meeting",`) |
| A Spanish twin for another link | Give the link a `<name>_es` in `links:` and read it in the template with `langLink` (for example `site.links \| langLink("aa_big_book", lang)`; see `src/pages/shop.njk`, search for `langLink`); a twin with another name goes in `LINK_TWINS` in `eleventy.config.js` |
| What the monthly e-mail says, or who gets it | [email-and-alerts.md](email-and-alerts.md) (`scripts/notify/send_digest.py`) |

### Tests

Run them on a computer that has the project set up, from the repository folder:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests            # everything
.venv\Scripts\python.exe -m unittest tests.test_accessibility -v  # one file
```
(With another Python that has `requirements.txt` installed: `python -m unittest discover -s tests`.) Or
simply commit and read **Code check** on GitHub, which runs the same command. To see the strict build on a
computer, set `$env:I18N_STRICT = "1"` (missing texts, and the mistakes above that stop the build) and
`$env:STRICT_BUILD = "1"` (a missing icon, a page missing from the sitemap, an `[seo]` problem in what search
engines read, a link in the data that had to be repaired or hidden — what fails the Code check's build since
October 2026) before `npx @11ty/eleventy`.

**Every setting must be read by some code** (since October 2026, `tests/test_settings_used.py`). Every key in
`config/site.yml`, `expenses.yml`, `carry.yml`, `history.yml` and `orientation.yml` must be read by the sync, the
build or a page, or the Code check goes red ("settings … that no code reads"): a key added by mistake, misspelled,
or one that no longer does anything. A Spanish twin `<name>_es` counts when `<name>` is read; the keys that are
names rather than settings (the region names under `meetings: feeds: region_types`, the months of `carry.yml`
`tips`) are listed in the test with their reasons. The other way round, every setting the pages, the build or the
sync read must be there, or be read with a default: deleting `meeting: platform` is fine (the pages then say Zoom), deleting a link a
page reads is not. These parts judge your files, so only the Code check runs them; *Website update* publishes.

Tests that pin values in the settings files. Since October 2026 they are all left to the Code check
(`CONTENT_TESTS` in `scripts/ops/gate_tests.py`): a change that breaks one turns **Code check** red, and *Website
update* still publishes it:

| Test file | What it expects |
|---|---|
| `tests/test_read_media_asides.py` | `site: listen: sidebar_short` and `watch: hero_video` exist and have 11 characters |
| `tests/test_accessibility.py` | `phone_access:` at least 3 U.S. numbers written `+1` and 10 digits, one with 346, each with a city; phone passcodes digits or empty; `meeting_id` a Google Meet code (or nothing), or 9–11 digits on a Zoom link; `lavina_weekly_open: zoom_id` 9–11 digits; the form of the accessibility links (`asl_playlist`, `aa_big_book`, `aa_big_book_es`, `aa_twelve_and_twelve`, `aa_twelve_and_twelve_es`, `aa_accessibility_resources`, `aa_access_email`) |
| `tests/test_pwa_install.py` | `links: app_help_*` on support.apple.com / support.google.com, the Spanish ones with `/es-mx/` and `hl=es-419` |
| `tests/test_site_links.py` | Every key under `links:` is used by some page (a `_es` twin counts with its link), every link a template reads exists, the removed settings stay removed, La Viña's monthly workshop is called by its one name. (`meeting: platform` may be left out or changed: since October 2026 no test pins "Zoom" or a `note`) |
| `tests/test_price_changes.py` | The real `price_changes:` blocks have no problems |
| `tests/test_r21_offers.py` (class `RealSettings`) | The real `store_offers:` blocks have no mistakes; the 2026 free shipping block's dates and words (U.S. and Canada, Grapevine's "can't be combined"; no promo code, minimum, subscriptions or "hurry"); its two `banner_match` patterns find the two banners and nothing else |
| `tests/test_r25_holiday_offers.py` (classes `RealSettings`, `ShopPages`) | The 2026 holiday gift offers block: `show_starts: false`, ends December 31, the prices and words of both stores (print, U.S. and Canada, Grapevine's "can't be combined"; no "just", "Save 55%", percentage, digital or shipping), its `url` / `url_ca` exactly; the Shop built with it: free shipping still `#offers`, the gift offers next, "Through December 31, 2026", the buttons to the offer pages |
| `tests/test_sync_pipeline.py` | `sources: instagram: keep_per_account` at least 124 |
| `tests/test_meetings.py` | Exactly `aadallas` and `fortworthaa` carry `feed_obf`; no key in plain text |
| `tests/test_editorial.py` | La Viña's themes page resolves to https://www.aalavina.org/recursos |
| `tests/test_push_modules.py` | Every setting `scripts/ops/push_modules.py` names (`sources.youtube`, `sources.lavina.themes_link`, `lavina_weekly_open`, `meetings`, `spotlight.neta65_counties` …) still exists in `config/site.yml` and is read by its module |
| `tests/test_orientation.py` | 6 sessions, 5–8 minutes, lengths, questions, placeholders, wording, links |
| `tests/test_history.py` | Exactly 40 milestones, oldest first, wording, official links |
| `tests/test_expenses_page.py` | Ids, types, the 21 standard categories, `irs_charity` |
| `tests/test_presentations.py`, `tests/test_presentations_core.py` | Exactly the decks of `config/presentations/` (English and La Viña's Spanish ones), each passing the checker |
| `tests/test_r12_u6_newcomers.py` (class `RealSettings`) | `links: aa_find`, `aa_is_aa_for_you`, `aa_meeting_guide` on www.aa.org, each `_es` twin the same page under `/es/`; the *New to AA?* offices are exactly the `meetings: feeds` offices with `in_area: true`, Alcohólicos Anónimos Dallas first on `/es/` |
| `tests/test_r12_u5_gvr.py` (class `OfficeAddresses`) | `links: gvr_office_email` and `rlv_office_email` are e-mail addresses (any domain) |
| `tests/test_r12_u9_meeting.py` (classes `RealDeck`, `Texts`, `NextMonth`) | The committee meeting deck's `paperwork:` block passes the checker, its texts word for word, and what *Start next month* clears and keeps ([presentations.md](presentations.md#322-the-chairs-paperwork-agenda--notes)) |
| `tests/test_r46_mail.py` (class `Docs`) | `sources: area_emails` has exactly `archive_url` (a Mailchimp page, or `""`), `subscribe_url` and `show` (a number of 1 or more, with or without quotes), and this guide, [automatic-sources.md](automatic-sources.md) and `docs/DATA_SCHEMA.md` describe them |
| `tests/test_r64_group_mail.py` (class `Docs`) | `sources: group_emails` has exactly `read` (`true` or `false`) and `show` (a number of 1 or more, with or without quotes), right after the Area's; `links: google_group` is a Google Group's address or `""`; the guides describe them, and give the number of sources and data files there are |
| `tests/test_r46_oiaa.py` (class `RealSettings`) | `meeting: oiaa_listing` is exactly `https://aa-intergroup.org/meetings/neta-65-grapevine-la-via-committee/`, and this guide's row for it names that address, `/meetings/` and OIAA (the pages' own tests use an address of their own: an empty setting only hides the line) |
| `tests/test_r20_meeting.py` (class `RealSettings`) | The committee meeting on Google Meet (a `meet.google.com` link, its code as `meeting_id`, no `zoom_url` or `passcode`, no `phone_access: committee:`); the Grapevine Meeting on the 1st Wednesday, 7–8 PM, from `2027-01-06`, in that room, linking `/meetings/#grapevine-meeting`; the CityWide booth 5:30–7:30 PM at "Lovers Lane" (no apostrophe); the 12 guest speakers of 2027 on the 3rd Wednesdays ("First L." names, a position and a topic in both languages, no e-mail or phone number, no "A.A."), `speaker_until` 19:30; the Drive flyer names ([3.2](#the-meetings-flyers-flyer_match)) each found by the right `flyer_match` |

Other tests read the real settings without a fixed value (`test_digest_parity.py`, `test_morning.py`,
`test_presentations_build.py`; since round 51 `test_r51_connect.py`: the two groups to join and the Read Aloud note
where `links: google_group`, `lv_whatsapp` and `gv_read_aloud` put them, and, with links emptied in a build of its
own, nothing of an empty one), or use their own copies (`test_recurring_events.py`,
`test_events_feeds.py`), so changing the real file does not break them.

---

## 7. Troubleshooting

Where problems show up:
- **The run summary** of Website update (Actions → the run → Summary): "**Settings problems** (the rest of
  the site still updated — fix the file and save it again)" lists what `meeting:` (skip dates only),
  `recurring_events:`, `sources: ics_feeds:` and `price_changes:` could not use, each also as a yellow
  "Settings problem (…)" annotation. Each of these settings gets one line that starts with
  `config/site.yml` (for example `config/site.yml price_changes entry 1 (2028-07): …`); several entries'
  notes on one line are separated by " / ". The same text is kept in `data/site/status.json` → `problems`
  in the repository; the public `/status/` page does **not** list them.
- **A red ✗ on Website update**: the build stopped and the site stays as it was. Open the run, then the
  failed step ("Build the website"; for a YAML slip in `config/site.yml` also "Sync sources and translate"): the
  error names the file and the problem.
- **A red ✗ on Code check alone**, after you saved a settings file: a test disagrees with the change. The site
  was still published (since October 2026 the tests that judge the settings files run only in the Code check:
  `CONTENT_TESTS`), without what the build could not use. Open the Code check's job "Python tests (offline)" and
  look for the `FAIL:` or `ERROR:` lines; fix the file (or the test, if the change was meant) soon.
- **A red ✗ on Website update with *Tests failed — not published***: a change of the **code** broke the tests;
  the site keeps the version before
  ([automation-and-troubleshooting.md §14.10](automation-and-troubleshooting.md#1410-tests-failed--not-published)).
  A settings file alone never causes it.
- **Notes** in the run summary: small problems of a source that still updated (for example
  `content/instagram.yml`).
- **The log** of the step "Sync sources and translate": the only place where mistakes in `lavina_weekly_open:` and
  most of `sources:` appear (a `zoom_url` that is not used is also on `/status/`, box *Grapevine Weekly Open
  meeting*). (A `drive:` mistake that stops the Drive source, such as an empty
  `root_folder_id`, shows as **PROBLEM** in the summary's "Content sources" table and on `/status/`.)

| Symptom | Cause | Fix |
|---|---|---|
| Red ✗ on both runs right after saving `config/site.yml`; "bad indentation of a mapping entry" or "mapping values are not allowed here" | A YAML slip: a space too many or too few, a `: ` in text without quotes, a quote not closed | Open the file's History, compare with the previous version, fix or undo ([section 2](#undo-a-change)). |
| Red ✗; the error starts with `[carry]`, `[expenses]`, `[history]`, `[orientation]` or `[presentations]` | A slip in one of the strict files (unknown way, missing language, bad id, year out of order …) | Fix what the message names and save again. |
| Yellow "Settings problem" | A skip date, a monthly event, a calendar or a price change could not be used as written | Do what the message says; the rest of the site updated. |
| The meeting stays on the 3rd Wednesday after changing the day | A plural (`"Thursdays"`), a short form or a word (`"second"`): not read for the committee meeting, and not reported | Write a day name and a number: `weekday: "thursday"`, `week_of_month: 2`. |
| A skip date changed nothing | It is not that month's meeting day | The run summary names the right date. |
| A monthly event vanished from `/events/` | A real mistake (no title, an unreadable day, week or start, a key used twice) | The run summary says which; fix it. |
| A monthly event still shows after `enabled: false` | There is no such switch | Delete the block. |
| La Viña's weekly open meeting disappeared | An unreadable `day`, `time` or `timezone` | Fix it; it returns after the push run of the fix. The reason is only in the log. |
| An edit to `sources: crawler`, `magazine_hub` or the shop's pages changed nothing | Read only by the full daily update | Wait for it, or start one ([section 4](#4-what-happens-after-you-save)). |
| An edit to `lavina_weekly_open:`, `sources: youtube / instagram`, `meetings:` or `content/instagram.yml` changed nothing | The push run could not tell which files the push changed, or could not compare `config/site.yml` with its earlier copy (a blue notice *Push run* says so), or the source failed in that run | Look at the run's summary (**Also run for this push**); otherwise the next full update reads it. |
| No flyer link on a weekly open card (Grapevine's or La Viña's), or no letter link in the price notice | The flyer is not in the Drive's `flyers/` folder, or the file's name does not match `flyer_match` (the notice's: `doc_match`); accents are not ignored | Put the flyer in `flyers/`; write both letters: `vi[nñ]a`, `actualizaci[oó]n`. |
| Join on Zoom asks for the passcode | `zoom_url` is empty, is another meeting's link (the meeting moved to a new Zoom room), or has more after its meeting ID or its `?pwd=…` part (`&omn=…`, `&from=addon`) | Paste the meeting's full link from Zoom, ending with its `?pwd=…` part (delete anything after it, such as `&omn=…` or `&from=addon`), into `grapevine_weekly_open` / `lavina_weekly_open` → `zoom_url` (for La Viña, also `zoom_id` and `passcode`); `/status/`, box *Grapevine Weekly Open meeting*, says which. |
| Code check red after deleting the `listen:` or `watch:` lines | A test expects both ids | Put them back, or change the test. |
| Code check red after adding a milestone or a session | The counts 40 and 6 are pinned | Change the test in the same commit. |
| Code check red with "settings … that no code reads" | `tests/test_settings_used.py`: a key no code reads (misspelled, or one that does nothing) | Fix its name, or delete it; Website update published the rest meanwhile. |
| Code check red at "Build the website (as for GitHub Pages)" with `STRICT_BUILD: N build warning(s)` | A build warning: often a link written in `content/events` or `content/bulletin` that had to be hidden, an icon name that does not exist, a page missing from the sitemap, or an `[seo]` line (a page without a title or description, two pages of one language with one title — [pages-and-code.md §17](pages-and-code.md#17-troubleshooting)) | Fix what the listed line names; Website update published the site (its summary lists the same line under **Build warnings**). |
| Tracker users still see the old mileage rate | Rates are kept in each browser | They change it in the Tracker's Settings → Mileage. |
| A dial-in number is missing on `/accessibility/#phone`, and Code check is red | Not a U.S. number | Only U.S. numbers are shown; write each one as `+1` and 10 digits. |
| "Ask the chair for the phone passcode" | (a committee meeting on Zoom only) `committee: phone_passcode` is empty and the passcode has letters | Paste the digits from the host's Zoom invitation. |
| The digest page and the e-mail list different numbers of items | A decimal in `digest:` | Use whole numbers. |
| A `booth:` setting changed nothing | A value the build cannot read (a language other than `en`, `es`, `both`, `alternate`; `sound` not true or false; an event name over 80 characters or not a text; a limit that is not a number; `per_day` or `photo_every` not a whole number in its range; an album list that is not a list of names), or a booth that keeps its own change of that setting | The build log's `[booth]` lines and the player's Settings → Slides name the value; on the booth, Settings → Share & reset → **Reset the settings**. |
| A page still shows the old link after changing it | That page does not use the key, or it is a Spanish page that shows the link's `_es` twin ([3.11](#311-links--official-links-used-across-the-site)) | Change the twin too; otherwise a template change is needed ([section 6](#6-going-further-change-the-code)). |
| Code check red after adding a key to `links:` | `tests/test_site_links.py`: no page uses the new key yet | Use it in a template in the same commit, or leave it out. |
| The run is green but the page looks old | The browser's or GitHub Pages' cache | Wait about 10 minutes and reload. |

---

## 8. Good practice and AA principles

- **Everything here is public**: the settings files, the data and their history. Never put a password, a
  key or private information in a file. The only e-mail addresses are service addresses
  (grapevine@neta65.org and the official @aagrapevine.org and @aa.org ones), never a member's personal
  address.
- **Anonymity**: no full names in captions (`content/instagram.yml`), the history or the summaries, and no
  photo where a member's face can be recognized. A trusted servant is a position ("Grapevine / La Viña
  Chair"), not a person.
- **Attraction rather than promotion**: say what an event or a price change is, calmly; never "buy now
  before prices go up".
- **Write both languages yourself** when you can (`title_es`, `summary_es`, `tr`, the `{en, es}` pairs).
  A machine translation is shown marked as such.
- **One change per commit**, with a clear message, then check the run: a small commit is easy to undo.
- **Keep ids once published**: a monthly event's `key`, an orientation session's `id`, a Tracker `id`, a
  presentation slide's `id`. Calendars, links and people's saved data depend on them.
- Do not change `site: timezone`, and never paste a Zoom link's `pwd=` token as a passcode.

---

## 9. See also

- [How-to guide index](README.md)
- [Drive panel folder](drive-panel-folder.md) · [File types](file-types.md) ·
  [Flyers and events](flyers-and-events.md) · [Bulletin](bulletin.md) ·
  [Photos, slides and reports](photos-slides-reports.md) · [Booth display](booth.md)
- [Presentations](presentations.md) · [Translations](translations.md) ·
  [E-mail and alerts](email-and-alerts.md) · [Automatic sources](automatic-sources.md)
- [Pages and code](pages-and-code.md) · [Automation and troubleshooting](automation-and-troubleshooting.md)
- The files: [config/site.yml](../config/site.yml) · [config/carry.yml](../config/carry.yml) ·
  [config/expenses.yml](../config/expenses.yml) · [config/history.yml](../config/history.yml) ·
  [config/orientation.yml](../config/orientation.yml) ·
  [config/presentations/README.md](../config/presentations/README.md) ·
  [content/instagram.yml](../content/instagram.yml)
- The code: [src/_data/site.js](../src/_data/site.js) · [src/_data/meeting.js](../src/_data/meeting.js) ·
  [scripts/sync/common.py](../scripts/sync/common.py) · [scripts/sync/meeting.py](../scripts/sync/meeting.py) ·
  [scripts/sync/build_data.py](../scripts/sync/build_data.py) ·
  [scripts/sync/price_changes.py](../scripts/sync/price_changes.py) ·
  [scripts/sync/weekly_open.py](../scripts/sync/weekly_open.py) ·
  [eleventy/filters/access.js](../eleventy/filters/access.js)
- [README §3, "Changing settings"](../README.md) · [docs/OPERATIONS.md](../docs/OPERATIONS.md)
