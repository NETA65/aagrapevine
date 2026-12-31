# Data contract (sync pipeline ⇄ site templates)

```
 GitHub Action (daily)                                     Eleventy build
 ─────────────────────                                     ──────────────
 scripts/sync/<source>.py ──► data/raw/<source>.json ─┐
                                                      ├─► scripts/sync/build_data.py ──► data/site/<file>.json ──► src/_data/db.js
 scripts/sync/translate.py ◄── (all raw titles) ──────┘         (adds i18n, whatsnew, status)                  (templates: db.<file>)
        └──► data/translations/cache.json  (+ overrides.yml wins)
```

* `data/raw/*.json` — written ONLY by the matching sync module. Cumulative: a run that fails
  (`ok: false`) keeps every item; items get `last_seen` updates and may be marked `"status": "gone"` when
  confirmed deleted. A run that says ok decides what stays, with one safety net since October 2026: a sudden
  drop (no live items where there were some, or fewer than half once there were 10 or more) is held back for
  one run (`held`, §1) except for the sources in `common.DROP_GUARD_EXEMPT`. Smaller drops, and the modules
  that trim on purpose (Instagram's newest `keep_per_account` posts, the editorial window, past events of other sites),
  remove items at once.
* `data/site/*.json` — written ONLY by `build_data.py`. Templates read ONLY these.
* All timestamps are ISO-8601 strings. Dates without time: `YYYY-MM-DD`.
  Datetimes: UTC `YYYY-MM-DDTHH:MM:SSZ`.

## 1. Raw file envelope — `data/raw/<source>.json`

Since November 2026 a run that would change nothing in the file but its run times (`updated`, `attempted`, the
`…seconds` of `stats` — `common.only_stamps_differ`) does not write it again: those times go to
`common.RUN_STAMPS`, and `build_data` puts the newest of the file's, this run's and the last `status.json`'s into
`data/site/status.json` `sources[]` — the place to read when a source last ran or last worked (the run summary, the
"not checked" warning, the Morning check's `full_update`). Read a raw file through `common.load_raw` (or
`build_data`'s `Ctx.load_raw`) to get those times.

```json
{
  "source": "youtube",
  "updated": "2026-09-23T10:17:00Z",   // last successful run of this module that CHANGED the file (below)
  "attempted": "2026-09-23T10:17:00Z", // last run that changed the file, successful or not
  "first_harvest": "2026-09-01T10:17:00Z", // first successful read of this source; never moves
  "ok": true,                          // false if this run failed (items kept from before)
  "error": null,                       // short message when ok=false
  "held": { … },                       // only while a sudden drop is held back (below)
  "changes": { "added": 2, "removed": 0, "held": 0 },   // what this run changed (below)
  "stats": { "fetched": 15, "new": 2 },// free-form counters; stats.warnings is shown on /status/
  "items": [ Item, ... ]
}
```

**`changes`** (every envelope since October 2026, written by `common.save_raw`): this run's live items (status not
`gone`) `added` and `removed`, and `held` = items kept although this run did not find them; plus `confirmed` (an ISO
time, the `held.since` of the hold) only on the run that accepted a held drop — the same items missing again, or a
module removing items it had kept back (Drive: a folder found empty twice, at least 12 hours apart).

**`held`** — the mass-drop guard. When a source says ok but its live items fall to zero (from any size) or lose more
than half once the previous list held at least `DROP_GUARD_MIN` = 10, `save_raw` puts the missing items back next
to this run's (new items still come in) and writes `held` = `{since, kept, previous, found, drop, examples[, ids[, later]]}`:
since when, how many kept, the counts before and found, `drop: true` (the guard put them back; `ids` = **every** one
of theirs, sorted, in the raw file only) or `false` (the module kept them itself and named them `unconfirmed`:
Drive's empty folders), and up to 5 titles. The next ok run that still misses the held `ids` removes them
(`changes.confirmed`) — since round 39 only once the hold is `HOLD_CONFIRM_HOURS` = 12 hours old (`since`; an ok run
sooner than that keeps them held, the same `since`: two runs minutes apart may catch the same bad moment). Items
that go missing in another mass drop while the hold is still younger than that join it with their own time —
`later` = `{id: when first missed}`, written only while some do — and each waits its own 12 hours: the run 12 hours
after `since` removes the items first missed then and keeps the later ones held (`since` becomes the oldest time
left). Items that vanish only on the confirming run are judged on their own, as a new drop (so a source that
keeps losing a few more items each run is still confirmed once the hold is old enough); a run that finds them again ends the
hold; a failed run keeps it as it was — and, while a guard hold lasts, also puts back the held items its list
misses or marks `gone` (`crawl.py` writes its list on a failed run too), with `changes.removed` 0, so only a run that
works confirms the removal. (An envelope written before every id was stored, with `ids_total` larger than its `ids`
list, is read safely: its stored ids are accepted and the rest judged as a new drop; a failed run then puts back
every item it misses.) An item this run marked `gone` that the guard puts back is put back as it was before, not listed
twice. Not guarded: the sources in `common.DROP_GUARD_EXEMPT` (announcements, manual_events, events_external, editorial, instagram,
writers_archive — the reason for each is in the code) and a source switched off (`stats.disabled`, e.g.
`meetings.enabled: false`); a module may pass `save_raw(…, drop_guard=True|False)`. `status.json` `sources[]`
copies `changes` and `held` (without `ids` and `later`; `null` when none); `/status/` shows a held source as **On hold**.

**An unreadable raw file** (a hand edit or a bad merge) is never rebuilt from scratch and never written over: since
October 2026 `common.load_raw` raises `UnreadableRaw` and leaves the file exactly as it is (so `save_raw` refuses
too), `run_all` does not run that source's module at all (its row is "failed"), and `build_data` keeps what the last
build made of that source (`carry_unreadable`) until a person restores the file from git (or deletes it to read the
source again from scratch). Its `status.json` row keeps the last values with `ok: false` and "data/raw/<source>.json
cannot be read (<reason>) — restore it from git; the site keeps the last build's items" (`common.unreadable_message`;
the run summary's module row says the same), and the translation cache is not pruned meanwhile.

**A missing raw file** of a source the last build's `status.json` had items from (`count` > 0; a merge or a clean-up
deleted it, or a person did to read the source again): since October 2026 the site keeps the last build's items the
same way, the cache is not pruned ("data/raw/<x>.json is missing"), and the row keeps its count and dates with `ok:
false` and "data/raw/<x>.json is missing — the site keeps the last build's items until an update of this source works
(or restore the file from git)". If that source's next update fails, it writes the file again with `ok: false` and
no items; the last build's items still stay, and the row says "data/raw/<x>.json went missing and this source's
update since did not work (<error>) — the site keeps the last build's items until one works (or restore the file
from git)". The first update that works, even one that finds nothing, ends it. A source with nothing before starts
empty, "not run yet" (`ok: null`).

**A site file whose builder fails** (`shop.json`, `meetings.json`, `audio_project.json`, `quote.json`, `booth.json`,
`writers_archive.json`, `area_emails.json`, `group_emails.json` — a bug, or raw data in a form the builder does not expect): since round 39 the last build's
file is kept as it was (`build_data.kept_site_file`; an empty one only when there is no usable last file — none, a
fixture's, or one in another form), never an empty file under an "up to date" row. Its source's `status.json` row
(the booth display's: `drive`) gets `ok: false` and "data/site/<x>.json could not be built (<error>) — the last
build's is kept" (or "… — it is empty until a build works (there was no last build's file to keep)"), so `/status/`
shows it failed and the run summary a PROBLEM row with a yellow warning; `problems.site_files` lists them all. A kept
`quote.json` keeps its quotes' days, so the Morning check still sees that today's quote is missing. While the store's
or the writers archive's file cannot be built the translation cache is not pruned (their texts were not asked for).
The next build whose builder works ends it.

`attempted` also moves in `pdfs.json` on a full update that leaves the crawl out because
`sources.crawler.minutes_per_run` is 0 (`run_all._note_paused_crawl`; not when the file says `ok: false`): the paused
search counts as tried, so the run summary never calls it "not checked". With it go this run's own values, which the
run summary reads as this run's: `changes` = `{added: 0, removed: 0, held: <the kept count of a hold still in
force>}` and `hub_problems: []`; `updated`, `held`, the items and the stats stay as they were.

`first_harvest` is written by `common.save_raw()` (seeded from the oldest `first_seen` when an older
file has none). `build_data.py` uses it to tell the launch-day back catalog from real news (see
*is_new / What's New* in §3); the oldest `first_seen` cannot do that because it moves forward when a
source drops old items.

Source file names (and `manual_events.json`, the `content/events` files): `drive.json`, `youtube.json`, `podcasts.json`, `instagram.json`,
`articles.json`, `pdfs.json`, `events_external.json`, `editorial.json`,
`weekly_open.json`, `announcements.json`, `shop.json`, `meetings.json`, `quote.json`, `audio_project.json`,
`area_emails.json` (since December 2026: the Area's e-mails — §3, *area_emails.json*),
`group_emails.json` (since round 64, December 2026: the committee's own e-mails, its Google Group — §3, *group_emails.json*),
`writers_archive.json` (its items have their own shape — §2, *writers_archive.json*).

## 2. Item (common shape for every piece of content)

```json
{
  "id": "yt:dQw4w9WgXcQ",          // globally unique, prefixed: yt: pod: ig: gv: lv: pdf: drive: ann: ev:
  "source": "youtube",             // youtube | podcast | instagram | grapevine | lavina | crawl | drive | committee | calendar | neta65
  "kind": "video",                 // video | episode | post | article | pdf | photo | document | slides | form | announcement | event | video_file | email
  "url": "https://...",            // where the button/link goes (external canonical)
  "title": "Original title",
  "summary": "Plain-text teaser, ≤ 400 chars, may be empty",
  "lang": "en",                    // en | es | fr | und   (language of title/summary)
  "date": "2026-09-16T14:00:00Z",  // best-known PUBLISH date (or YYYY-MM-DD); null if unknown
  "first_seen": "2026-09-23T10:17:00Z",
  "last_seen": "2026-09-23T10:17:00Z",
  "image": "https://... or /assets/... or null",
  "tags": ["season-11"],
  "category": "gvr",               // optional grouping key (see per-source below)
  "status": "ok",                  // ok | gone
  "extra": { }                     // per-source fields below
}
```

A local `image` / `extra.thumb` ("/assets/cache/<dir>/<name>.webp") is a file the robot keeps in `src/assets/cache/<dir>/`
(committed with the data; never edited by hand): a WebP at most 480 px wide. In `ig/`, `articles/`, `shop/` and `pod/`
each such file also has its small list copy `<name>.sm.webp` next to it — 256 px wide, at most 384 tall, none when the
picture is already that small — made with it or later from it (scripts/sync/instagram.py `save_small_copy`) and deleted
with it. No data file names the copy: `eleventy/filters/community.js` `listThumb` uses it when it exists. (Since
round 50 `listThumb` also asks Google for a committee Drive picture — `https://lh3.googleusercontent.com/…=w600` — at
256 px, `=w256`, the same contract: What's New's flyers and albums.)

### Per-source `extra` and `category`

| source | kind | category values | extra |
|---|---|---|---|
| podcast | episode | show key (`gv` AA Grapevine's Podcast, `wo` Grapevine Weekly Open AA Meeting, `lvo` La Viña's Reunión abierta semanal — `sources.podcasts[].key`) | `audio_url`, `duration_sec`, `season`, `episode`, `show`, `show_name`, `link`; a weekly open meeting's show also `weekly_open`, `meeting_date`, `generic_title` |
| youtube | video | `gv` / `lv` (by language) | `video_id`, `channel_id`, `duration_sec`, `playlists` [names] , `is_short` |
| grapevine / lavina | audio_project | `audio_project` | items `audio:gv` / `audio:lv` (scripts/sync/audio_project.py): see *audio_project.json* in §3 |
| quote | quote | — | `pub` (gv/lv), `text`, `attribution`, `source`, `source_lang`, `signup_url`, `date_label`, `date_from_heading`, `block` (teaser/embed/anchor), `node` — items `quote:<pub>:<date>` (scripts/sync/quote.py): see *quote.json* in §3 |
| instagram | post | account key `gv` / `lv` | `shortcode`, `account`, `username`, `media_type` (image/video/carousel), `thumb` (local path or null), `embed_url` |
| grapevine / lavina | article | publication `gv` / `lv` | `publication`, `issue_label` ("October 2026" / "Septiembre / Octubre 2026"), `issue_key` ("2026-10" / "2026-09"), `topic`, `section`, `author`, `free` (bool\|null) |
| crawl | pdf | `gvr` `rlv` `catalog` `flyer` `postcard` `news` `guidelines` `order-form` `workbook` `service` `literature` `other` | `host`, `file_url`, `size_bytes`, `pages`, `thumb` (site-relative path or null), `referrers` [{`url`,`title`}], `upload_month` ("2026-02"), `link_texts` [..] |
| drive | document / slides / photo / video_file / form | `reports` `notes` `slides` `flyers` `photos` `workshops` `announcements` `forms` `booth` `gsc` `other` | `file_id`, `mime`, `panel` (77), `panel_label`, `path` ["photos","WhatsApp"], `album` (sub-folder name or null), `view_url`, `preview_url`, `download_url`, `thumb_url`, `image_url`, `is_image`, `is_video`, `is_pdf`; `doc_lang` "es" on a file named with A.A.W.S.'s number of a Spanish pamphlet ("SP-52 …", round 62: `lang` stays the title's); booth folder files (category `booth`) also `booth` (the file's name read by scripts/sync/booth_names.py), `modified` and, for a message, `body_md` — see *booth.json* in §3 (they are in no other site file); a magazine's front cover also `cover` — see *Magazine covers* below; a General Service Conference folder's file (category `gsc`, round 46: "77gsc", "77th GSC", "GSC 77", "77.ª Conferencia de Servicios Generales" — scripts/sync/drive.py `gsc_number`) also `gsc`, the Conference's number (77; none when the folder name has none): the Documents page's type `gsc-77` (eleventy/conference.js) |
| committee / drive / calendar | event | `committee` `recurring` `flyer` `gv-calendar` `lv-calendar` `manual` `ics` `neta65` | `start` (ISO datetime or date), `end` (for an all-day event: the LAST day, inclusive), `all_day`, `location`, `online_url`, `flyer_url`, `flyer_thumb`, `city`, `state`, `tentative` (present, `true`, only on an event whose details are not final), `cancelled` (present, `true`, only on a cancelled content/events event — since round 37), `cancelled_note`, `type` (+ `recurring`, `series`, `rule`, `recurrence_label` — see §5; manual: `own_i18n`; .ics feeds: `feed`, `uid`) |
| neta65 | email (the Area's e-mails, `area_emails.json`: scripts/sync/area_emails.py — and, since round 51, `whatsnew.json`: `email_news`) | — | `position` (the row's place on the archive page when first seen, 0 = the top: orders one day's e-mails as the archive does) — see *area_emails.json* in §3 |
| committee | email (since round 64 the committee's own e-mails, `group_emails.json`: scripts/sync/group_emails.py — and `whatsnew.json`: `group_email_news`) | — | `sent` (the time it was sent, ISO, UTC — the item's `date` is its Central day) and nothing else, on purpose — see *group_emails.json* in §3 |
| committee / drive | announcement (a post on `/bulletin/`) | `manual` / `drive` | `body_md` (original-language Markdown), `expires` (date|null), `pinned` (bool), `publish` (date|null — content/bulletin `publish:` or a Drive name's "(from 2027-02-01)" / "(desde …)" / "(publish …)" / "(publicar …)": the post is left out of every site file until that day, Central time; a post without its own date is dated its publish day); content/bulletin: `own_i18n` (below), `link` (the header's `url:`; a file saved next to the post is `/bulletin/files/<name>`); `url` = `/bulletin/#<slug>` unless `url:` names a web page |

**Magazine covers (since November 2026).** The owner keeps the magazines' front covers in two folders of the panel's
photos/ — `photos/AAGrapevine_covers/<YYYY>/GV_<YYYY>-<MM>_<EnglishMonth>.jpg` (Grapevine, monthly: MM = the month)
and `photos/AALavina_covers/<YYYY>/LaVina_<YYYY>-<NN>_<Mes>-<Mes>.jpg` (La Viña, bimonthly: NN = the ISSUE 01–06 —
01 Enero-Febrero … 06 Noviembre-Diciembre) — plus one `_index.csv` in each, the owner's own checklist: never
published, downloaded or named (a .csv never is; only counted in `stats.excluded_by_reason`). A Drive photo of photos/
is a COVER (scripts/sync/drive.py `cover_of`) when one of its folders is a covers folder (a word "cover(s)" /
"portada(s)", alone or glued to the magazine's name: "AAGrapevine_covers"; the magazine from that folder — "grapevine"
in it or starting "gv" → gv, "vina"/"viña" or "lv" → lv) or when its NAME follows the pattern
`(GV|Grapevine|LaVina|La_Vina|LV)[_ -]YYYY[-_ ]NN[[_ -]month words].(jpg|jpeg|png|webp|gif|heic)` (any case) with
nothing but month words after NN — no further digit, no other word — then wherever it sits under photos/
(`GV_2026-11_November.jpg` is a cover anywhere; `GV_2026-11-28_workshop.jpg`, `LV 2026-12-12 Fort Worth taller.jpg`,
`Grapevine 2026 10 booth table.jpg` in an event album are that album's photos). Inside a covers folder any words may
follow. Every sync reads the whole Drive tree, so a new cover or year folder is on the site at the next update. Such an
item:

| field | value |
|---|---|
| `extra.cover` | `{ "pub": "gv" \| "lv", "year": 2026 (int; null when unknown), "month": 11 (Grapevine; null for La Viña), "issue": 6 (La Viña 1–6; null for Grapevine), "months": [11] \| [11, 12] ([] when unknown), "key": "2026-11" (YYYY-MM of the issue's FIRST month; "" when unknown) }` — La Viña's issue NN covers months 2·NN−1 and 2·NN |
| `date` | `key` + "-01" ("2026-11-01" — La Viña's issue 06 too); month unknown: January 1 of its year; no year: the listing's rules. Never the listing date (when the scan was uploaded) |
| `lang` | "en" for Grapevine, "es" for La Viña |
| `title` + `i18n.title` | written by rule, never machine-translated (`machine` []): "Grapevine — November 2026" / "Grapevine — Noviembre 2026", "La Viña — November–December 2026" / "La Viña — Noviembre–Diciembre 2026" (`title` in the item's `lang`); a cover whose month is unknown: its file name tidied, in both |
| `extra.album` + `i18n.album` | one album per magazine and year, whatever the Drive folders are called: "Grapevine covers 2026" (`extra.album`) / i18n "Grapevine covers 2026" · "Portadas de Grapevine 2026"; "La Viña covers 2026" · "Portadas de La Viña 2026" (no year: "Grapevine covers" / "Portadas de Grapevine") |
| everything else | as any Drive photo (`thumb_url` =w600, `image_url` =w1600, `view_url`, `path`, `folder_chain` …) |

Reading is tolerant and never fails a file: Grapevine's month word is checked against MM (they disagree → MM wins);
La Viña's month words decide the issue when NN is not 1–6, and without them an NN of 07–12 is read as a month (issue =
NN / 2, rounded up); a file in a covers folder whose name cannot be read stays a cover of that folder's magazine, its
year from the nearest year folder (else a year in its name), with no month; a name whose year is not its year
folder's is filed under the name's year (a correction). data/raw/drive.json `stats` counts `covers` (on the site),
`covers_unrecognized` and `covers_fixed` (this run's names that could not be read / were read with a correction) and
`covers_duplicate` (issues — a magazine and its `key` — that more than one file on the site is of: both show) and
`stats.warnings` says how many — never which file (the run log is public). The other way round (round 49):
drive.py `cover_ref(pub, key)` gives the `extra.cover` a cover of an issue would have, and `cover_file_name(pub, key)`
the owner's name for it — `GV_2027-01_January.jpg`, `LaVina_2027-01_Enero-Febrero.jpg` (a La Viña key of either month
of the issue: `"2026-11"` → `LaVina_2026-06_Noviembre-Diciembre.jpg`) —, which `cover_of` reads back as that very
issue; status.json `covers_watch` (§3) names it for an issue that has no cover here yet. Only a person can add one:
the update reads Drive and never writes to it. The news rules for
covers are under *is_new / What's New* in §3 and in the monthly digest's table; the booth folder's `booth.json`,
the Documents page never shows one
(category `photos`). Since November 2026 the booth display's show, `/about/booth.json`, plays a day's share of them
from data/site/drive.json, each with the publishers' copyright line (*/about/booth.json* in §3).

**A Drive listing's day** (any file) is believed only between 2000-01-01 and a day after today, Central time
(drive.py `plausible_day`): the folder view's "12/31/79" — the zip / FAT "no date" stamp every cover was uploaded with
— is 1979 (drive_listing.parse_modified_text reads a two-digit year in the century that makes it no later than next
year), so no date at all; such a file is dated by its name, else by its last plausible date, else the day the site
first had it (a 2079-12-31 an earlier run stored is replaced — also on a row kept unread because its folder could not
be listed, drive.py `kept_date`, unless the year is written in its file name). `extra.modified_text` keeps the listing's own text.

`editorial.json` items (kind `topic`, scripts/sync/editorial.py): `extra` = `publication`, `issue_label`, `deadline`
(date\|null), `theme` — three parts, each read and kept on its own: **Grapevine's** editorial calendar
(aagrapevine.org/contribute: an issue a month, `ed:gv:<YYYY-MM>:<slug>`) **and its suggested topics** (since October
2026: what the same page's introduction names — its departments, "departments such as Emotional Sobriety,
Sponsorship, Newcomers, Youth Enjoying Sobriety, Old-Timers and Home Group", and what it is "always in need of",
"Steps 4–12 and every Tradition" —: `evergreen: true`, no issue, no deadline, `ed:gv:any:<slug>` (a dash counts as a
hyphen: `ed:gv:any:steps-4-12`), `extra.topic_type` `department` / `always_needed`, `lang` "en", Grapevine's own
words tidied; their Spanish is hand-written in data/translations/overrides.yml; only the introduction is read (before
the first "Editorial Calendar <year>"); a page without those sentences gives no topics — not an error, a line in
`stats.warnings` —; a list not all names written as titles (a reworded sentence) is not read at all: that list's
previous topics are kept and `stats.warnings` quotes the sentence; topics without a calendar are "no themes found"),
**La Viña's suggested topics**
(aalavina.org/temas-sugeridos: `evergreen: true`, no issue, `ed:lv:any:<slug>`) and **La Viña's yearly themes**
(`ed:lv:<YYYY-MM>:<slug>`, `evergreen: false`): the newest document linked from aalavina.org/recursos whose name
matches `sources.lavina.themes_link` and names a year ("Temas de LV 2026 y 2027" → Temas_de_LV_2027_2026.pdf, one
page per year: each bimonthly issue's theme and "Fecha límite para enviar tu historial: …"; since December 2026,
"Temas de LV 2027 y 2028", also a page of the editors' questions for each 2028 theme). Such a topic: `title` /
`theme` La Viña's Spanish words (`lang` "es"), `summary` La Viña's questions for the theme ("" for a year without
them, as 2027; their English is hand-written in data/translations/overrides.yml), `issue_key` the issue's first month ("2027-05"), `issue_label` as for
La Viña's issues ("Mayo / Junio 2027"; `i18n.issue_label` "May / June 2027" / "Mayo / Junio 2027"; the pages, the
report, the digest and the slides name it from `issue_key` in one style — read.js `issueName`: "May–June 2027" /
"Mayo–Junio 2027", in a sentence "mayo–junio de 2027"), `deadline` + `due_text` ("17 de octubre del 2026"), `url` and `pdf_url`
the document (a "document" to visitors), `submit_email` the address that year's page gives. Every year in the
document is read; it replaces the dated La Viña topics of the years it covers (a year it no longer lists stays until
it leaves the window). Kept: the issue on sale (the latest `issue_key` ≤ next month), the one before and all later
ones — the same window for both magazines. A part that cannot be read (a page down, no themes document linked, a
document that cannot be downloaded or read, a changed layout) keeps its previous topics and the envelope says why
(`ok: false`, `error`: "lv-themes: …" → /status/). Grapevine's topics are part of its part: a good read of its page
replaces them too (a topic the page no longer names leaves the site). `stats`: `gv`, `lv`, `lv_themes` (`parsed`,
`kept`, `with_deadline`, `open`; `gv` also `topics` — how many suggested topics its page names; `lv_themes` also
`years`, `document`, `label` — the link's text — and `prompts`, how many themes have their questions), `new`, and
`warnings` (plain English, on /status/) when there is something to say (a page of questions that could not be read is
one: the themes and deadlines are updated all the same; the questions read before stay, as they do for a year the
newest document has no questions for).
Two more readers of these items since October 2026 (no new field): the **story deadlines calendar** `/deadlines.ics`
· `/es/deadlines.ics` (eleventy/filters/monthly.js `openDeadlines` → `deadlinesIcs`: every item not `gone` whose
`extra.deadline` is today or later, Central time — `extra.publication` `gv`, or `lv` with an `extra.issue_key` —, one
all-day entry each, UID `deadline-<the item's id, slugged>[-es]@neta65-gvlv`, the same as in the month files; the
magazines' suggested topics have no date and are never in it — docs/OPERATIONS.md [Calendar files](OPERATIONS.md#calendar-files))
and the **story recorder's topic list** on /contribute/#record (`#rec-config` → `topics`, eleventy/filters/read.js
`recorderTopics`, from the same `readEditorial` rows as the deadline cards: per magazine the coming issues' themes,
soonest first, at most 8, then the suggested topics — `extra.evergreen`: La Viña's, and Grapevine's under "Ideas:
Grapevine's suggested topics" — at most 30; a theme listed twice comes once (the dated "Emotional Sobriety" before
the department of that name);
each `{i, t, l, g, m, d, dated}`: `t` the magazine's own words, `l` their language, `g` the page language's words when
they differ, `m` a machine translation, `d` the deadline — the days left are counted by the visitor's device, never
written into the page). On the page itself (contribute.njk `themeList`) both magazines' topics are tiles under
"Suggested topics — send any time" (read.js `editorialFor`: what Grapevine "always needs" first, then alphabetical in
the page's language); Grapevine's say why they are there ("In every issue" / "Always needed", from `topic_type`),
La Viña's have "Record a story on this topic". How many rows and tiles each card shows before "Show all" at each width
is worked out from these items (read.js `deadlineLayout`), so the two cards side by side end together.
`extra.own_i18n` (content/events and content/bulletin files only, when the header has them):
the author's own words in the other language — `title_es` / `summary_es` (or `title_en` / `summary_en`
for a file written in Spanish) → `{"title": {"es": …}, "summary": {"es": …}, "body_md": {"es": …}}`
(the summary is also that language's `body_md`, the text the pages show). build_data puts them in
`i18n` instead of a machine translation; only a language or field left out is machine-translated
(→ `machine`). Events may also have `{"location": {"es": …}}` from `location_es` (`location_en` in a
Spanish file): the place in the other language — a place is never machine-translated.
`extra.tentative` (content/events `tentative: true` / `yes` / `sí`; an .ics feed's `STATUS:TENTATIVE`):
the details are not final — the pages show "Details to be confirmed" / "Detalles por confirmar" and the
calendar feeds write `STATUS:TENTATIVE` (every other event `STATUS:CONFIRMED`). Absent otherwise.
`extra.cancelled` (since round 37; content/events `cancelled:` / `canceled:` / `cancelado:` / `cancelada:` with true,
yes or sí, or `status: cancelled` / `canceled` / `cancelado` / `cancelada` — scripts/sync/announcements.py
`event_cancelled`): `true` only, absent otherwise. Such an event is written to `events.json` `cancelled`, never to
`items` (§3); the pages give it a notice page until its day and the calendar feeds `STATUS:CANCELLED`.
`extra.cancelled_note` (content/events `cancelled_note:` in the file's language, `cancelled_note_es:` /
`cancelled_note_en:` for the other one; at most 300 characters each, never machine-translated): `{"en"?: …, "es"?: …}`,
absent when none. `extra.type` (content/events `type:` / `tipo:` / `kind:`, slugified — "Writing workshop" →
`writing-workshop`): one of the 16 kinds of `EVENT_TYPES` (announcements.py; the same list as `EVENT_KINDS` in
`eleventy/event-pages.js`: `writing-workshop`, `recording-workshop`, `information-workshop`, `gvr-orientation`,
`gsr-dcm-orientation`, `assembly`, `acm`, `town-hall`, `intergroup`, `booth`, `online-meeting`,
`magazine-workshop`, `service-meeting` (since round 46: only a file's `type:` gives it), `calendar`,
`committee-meeting`, `other`); another value is left out and listed under the run's
*Event files to fix* (and on `/status/`), the event kept. It only overrides the kind the pages work out themselves
(the event's own page: its presentation, bingo occasion and links).
`weekly_open.json`: items of kind `meeting` with `extra` = `zoom_id`, `passcode`, `day`, `time`, `url`
(+ structured `weekday`, `start_local`, `timezone`, `next_start` — see §5) and `zoom_url`, the join link: since
November 2026 the settings' full link (`grapevine_weekly_open.zoom_url` / `lavina_weekly_open.zoom_url`, with its
`?pwd=…`, as written) when it is a Zoom join link of the item's own `zoom_id`, else `https://zoom.us/j/<digits>`
(scripts/sync/weekly_open.py `join_link`; a link not used is in the envelope's `stats.warnings`). A join detail the
page did not give today is yesterday's (`stats.kept_from_previous`); for the passcode `stats.warnings` says so too and
`stats.passcode_kept_since` is the day since when the older one is shown (since round 39):
1. id `weekly_open` — the **Grapevine Weekly Open** (Wednesdays), read from aagrapevine.org/grapevine-weekly-open.
   Always the FIRST item of `data/site/weekly_open.json`: templates read `db.weekly_open.items[0]`.
2. id `weekly_open_lv` — **La Viña's weekly open meeting** in Spanish (Thursdays, from Nov 5, 2026), written
   from `config/site.yml` → `lavina_weekly_open` (an official La Viña flyer; its page is linked, never read), on
   every run — also when the Grapevine page cannot be read. `lang` "es", `source` "lavina", `url` the config's
   `url` ("https://www.aalavina.org/podcast"; "" when none). Same `extra` fields as the Grapevine item (no `player_url`,
   `sentence`) plus `starts` (first meeting, "2026-11-05") and `source_note`; `next_start` is never before
   `starts`. Title and summary are the config's own words in both languages (`extra.own_i18n` → `i18n.title`,
   `i18n.summary`, never machine-translated); `i18n.day/time/time_central/when/sentence` are written by rules as
   for the Grapevine item ("Thursdays at 11:00 AM Central" / "Los jueves a las 11:00 a. m. (hora del Centro)").
   Delete the config block or set `enabled: false` to take it off the site. A `starts` date that is not on
   the configured weekday is replaced by the first real meeting (with a warning in the log). The title has no
   "New": the /monthly/ poster adds a "New" badge in the first month only.
The raw file may list them in another order (save_raw sorts by date); build_data puts Grapevine first.
Since round 36 (November 2026) the calendar feeds `/events.ics` · `/es/events.ics` hold each meeting as one entry
that repeats every week (eleventy/filters/committee.js `weeklyFeed`), starting at `extra.starts` when it is a date,
else at the first meeting day on or after `first_seen` (read in `extra.timezone`), else at the next date — so a
subscribed calendar sees the same series from build to build; the sync keeps `first_seen` (common.py).
Every module adds more `extra` fields than listed here; §5 lists all of them as built.

`writers_archive.json` (scripts/sync/writers_archive.py — the owner's exports of the Grapevine and La Viña online
archives, `content/archive/*.csv`, Texas writers only; read in every mode, no request): items of kind
`archive_story` in a shape of their own (no `summary`, `extra` …), a full replacement on every run, sorted newest
issue first (undated last), then by `key`. Nothing in an item changes from run to run unless the file does
(`first_seen` is kept by address):
```json
{"id": "wa:3f1c0b6e9a2d",              // "wa:" + the first 12 hex digits of sha1(key)
 "source": "writers_archive", "kind": "archive_story",
 "url": "https://www.aagrapevine.org/magazine/1991/oct/what-and-who-we-really-are",   // as in the file (http → https)
 "key": "https://www.aagrapevine.org/magazine/1991/oct/what-and-who-we-really-are",   // canonical URL, lower case:
                                       // what the daily capture is matched by
 "pub": "gv", "lang": "en",            // gv → en, lv → es (the magazine's language)
 "title": "What and Who We Really Are",
 "date": "1991-10-01",                 // the issue's first day; null when the file gives no Month / Year
 "issue_key": "1991-10", "issue_label": "October 1991",   // from the file's Month / Year, NEVER from the URL;
                                       // La Viña "Septiembre / Octubre 2016" (key = the first month)
 "year": 1991, "month": 10, "undated": false,
 "theme": null,                        // the archive listing's theme (display only), when it has one
 "subtitle": "…",                      // the publisher's own subtitle ("Brief"), ≤ 300 characters, cut on a word
 "writers": [{"name": "John W.",       // the byline as printed (only title-cased initials "H.t.b." → "H.T.B.")
              "place": "Denton, Texas",                // the printed place (typos kept: "Forth Worth, Texas")
              "city": "Denton", "state": "Texas",      // the file's own City / State columns
              "anonymous": false}],    // a letters column: one entry per Texas writer, paired by position
 "audio": false, "audio_only": false,  // the two Yes/No columns
 "online_exclusive": false,            // Notes "Web exclusive…" or theme "Grapevine Online Exclusives"
 "column": false,                      // a letters / humor column (several writers, or "Dear Grapevine",
                                       // "PO Box 1980", "At Wit's End" … — writers_archive.COLUMN_TITLE_RE)
 "signature_byline": false,            // Notes: the name was taken from the signature (no byline field)
 "group_byline": false,                // Notes: the byline names a group / institution / area
 "texas_csv": true,                    // the file's "Texas Author?": true / false / null ("Unknown …")
 "first_seen": "2026-10-05T01:02:11Z"} // the run its address first came in: from the last envelope, by address
                                       // (a row saved before rows carried it: its file's imported_at); a new
                                       // address → this run. status.json sources[].new_7d counts from it
```
A row is kept when "Texas Author?" says Yes or the writer's place is in Texas — the better reading of the printed
place and the file's City / State (`geo.classify_writer`). Where a writer is from is NOT stored: build_data works
it out on every run. Text is cleaned (HTML entities before the ";" that separates writers, tags, text saved twice
as UTF-8, NFC, ligatures, soft hyphens). A story listed twice (same magazine, issue, title and writers; the
address differs only by a "-0" ending) is kept once, by the address without the ending.
Envelope extras: `parser_version` (1) and `files` — per magazine the file in use:
`{"gv": {"name": "aagrapevine_archive_2026-10-04.csv", "name_date": "2026-10-04", "sha256": "<of the text with LF
line ends, no BOM>", "rows": 35942, "texas_rows": 819, "first_year": 1944, "imported_at": "…"}, "lv": {…}}`.
`imported_at` moves only when that magazine's file (name or contents) or `parser_version` changed. `stats`:
`files` (the names, comma-separated), `rows` (all rows of the files in use), `texas`, `neta65` (Area 65, as read
this run), `new` (addresses not in the last run), `changed` (a file was imported this run), `notes` ("New archive
file used: … (N rows, M Texas writers)"), `warnings` (an older copy still in the folder "may be deleted" — or, the
file on record while a newer one failed a check, "it stays in use until <newer> is fixed" —, a name that says the
other magazine — used as that magazine's file, or, when that magazine has its file, one line saying it is not used
—, a name without a date, an unknown `.csv` name, a file named like an archive file in another format (`.xlsx`,
`.numbers` …: not read), a missing file — its magazine keeps the last rows —, a file not saved as UTF-8, characters
that are not UTF-8 in a UTF-8 file). `ok: false` only when a file was not used: a needed column is missing (Link,
Title, Month, Year, Written By, Location (as published), Texas Author? — headers matched by how they start, any
case), it cannot be read, or it has fewer rows than `writers_archive.min_rows_ratio` (config, 0.8; 0 = off) × the
rows of the file used before; that magazine then keeps its last rows (`files.<pub>` stays the file on record) and
`error` names the file and the reason and says what stays (", the older rows stay"; the cut-off guard: "so the older
data stays"). Only a magazine with no rows and no file on record yet (a first run) goes on to its newest older file
that passes (the error then ends ", the older <file> is used instead"; with none, ", and there are no older
<magazine> rows to keep"). The other magazine's new file is taken in either way. The newest file of each magazine
is chosen by the date in its name (`2026-10-04`, `20261004`, `10-04-2026`; "(1)" and "_v2" break a tie; no date =
oldest) and its magazine confirmed by the links inside.

## 3. Site files — `data/site/*.json` (what templates read)

Every item in a site file = raw Item (**minus** `last_seen`, which only the sync modules use;
items with `status: "gone"` are left out) **plus**:

```json
"i18n": {
  "title":   { "en": "…", "es": "…" },
  "summary": { "en": "…", "es": "…" },
  "body_md": { "en": "…", "es": "…" },         // bulletin posts + manual events (render with | md; md({ h: 3 }) under an h2;
                                               // /bulletin/: md({ h: 3, ids: <post anchor> }) gives each heading an id
                                               // "<anchor>--<words>", and | mdToc with the same options lists them)
  "location": { "en": "…", "es": "…" }         // events only, and only when the place differs by language:
                                               // content/events location_es / location_en, or a place not known
                                               // yet ("Venue to be announced" → "Lugar por anunciarse")
  // more per kind — see §5 (section, topic, issue_label, album, day, time, when …)
},
"machine": ["es"],     // which languages were machine-translated (show a small "auto-translated" note)
"is_new": true         // see "is_new / What's New" below
```

`i18n.<field>.<original lang>` is always the original text; the other language is the
translation, or the original again when no translation exists (yet). Fields written by rules
(issue labels, Weekly Open day/time, committee meetings) never mark `machine`. Since round 39 a committee photo's
`title` and `album` (a Drive photo or video of `photos/` or `other/`, not a magazine cover: `build_data.py`
`committee_photo`) are never machine-translated either: both languages carry the name as written, or the other
language overrides.yml's hand-written words (`name_fields`, `I18n.name_pair`); a What's New photo group's title the
same (`finish_group`, `machine` []). The pages never show an older machine translation of them (a language in the
item's `machine`): `/photos/` (committee.js `photoAlbums`: the album's folder name and the photo's own title, each
with its `titleLang` — the language it is written in, for `lang=""` when it is not the page's), the search, and the digest's album rows on the page and in the e-mail (community.js `monthNews`,
send_digest.py `month_news`).

**is_new / What's New.** The "news date" of an item is its publish `date`; for a future-dated item
(next month's magazine issue) or an undated one it is the day the item was first found — but
only if that was more than 2 days after the source's *first* harvest (so launch day is not a
flood of the back catalog). Undated PDFs are never news by themselves (the crawler already dates
PDFs that appear on a page it knew). `is_new` = news date within 14 days. Never new: kind
`topic` (editorial themes; their date is a deadline), kind `meeting` (Weekly Open), committee
meetings, recurring events (category `recurring`, from `recurring_events:` in the config) and **back-catalog magazine stories** (articles of an issue that was never the current
issue on a magazine hub while we watched — the archive backfill found them; their issue has no entry with `hub` in
the raw `issues` map: since round 49 the next issue the archive shows before the hub does has an archive-only entry,
for its cover, and its stories are back catalog too until a hub lists the issue). Back-catalog stories are real and appear on /read/ and in the spotlight, but
never in What's New. `whatsnew.json` = the newest 150 by news date (`wn_date`), same exclusions; events
appear there for 30 days after they were first announced; several Drive photos of one album on
one day become one group item (`extra.is_group`, `count`, `thumbs`). Committee meetings and recurring
events never appear in What's New (they come round every month; `SCHEDULED_EVENT_CATEGORIES`).
**Magazine covers** (Drive photos with `extra.cover`, §2 *Magazine covers*): `is_new` only while the site has had the
cover for less than 14 days (its first_seen, never on the source's first harvest) AND its issue began at most 62 days
before that day, or later (`COVER_ISSUE_DAYS`: the issue that just came out — the back catalogue, and a cover whose
month is unknown, are never new). What's New never lists a cover on its own nor per album: the covers of one magazine
the site first had on one Central day are ONE entry (build_data `cover_news`) — `id` "drive:covers:<gv|lv>:<day>",
`kind` "photo", `source` "drive", `category` "photos", `url` "/photos/?mag=<gv|lv>#covers" (the pages add /es/),
`date` that day, `image` the newest issue's cover, `lang` the magazine's, `i18n.title` written by rule — "131
Grapevine covers added" / "Se agregaron 131 portadas de Grapevine", one cover "1 Grapevine cover added (November
2026)" / "Se agregó 1 portada de Grapevine (Noviembre 2026)", La Viña's alike ("(November–December 2026)") —,
`machine` [], `extra` { `covers` (the magazine), `count`, `cover_ids` (the first 24, newest issue first), `cover_key`
(the newest issue) }, news date = the newest first_seen. The owner's first upload (192 covers, 23 year folders, one
day) is exactly 2 entries. What's New shows such an entry as "Magazine covers" (`community.wn.covers_kind`) with no
"Originally in …" language pill (its words are the site's own in both languages), and the RSS feed files it under
that label, not "Committee uploads".
**The Area's e-mails** (since round 51 — the owner: "the mailchimp new email didnt show up on whats new"): each row of
`area_emails.json` (§3, *area_emails.json*) is ONE entry (build_data `email_news`, planned by `plan_whatsnew` from the
rows `build_area_emails` made — the same e-mails /bulletin/ lists, a link that is not Mailchimp's or a subject left
empty out of both) — `id` the row's ("mail:eepurl.com/…"), `source` "neta65", `kind` "email", `url` the e-mail on
Mailchimp, `title` the subject, `summary` "", `lang` "en", `date` the day sent (or null), `first_seen`, `image` null,
`tags` [], `category` null, `status` "ok", `extra` {}, `i18n.title` the subject as written in BOTH languages (`machine`
[]: never translated, no translation job), `is_new` /bulletin/'s rule (sent today or in the 6 days before, Central —
`Ctx.is_new` asks `area_email_new` for every item of kind "email", so the two files never disagree). Its news date
(`wn_date`, build_data `email_news_ts`): the DAY is `effective_ts`'s with the source's own first harvest — the day it
was sent (Central), whenever the site found it (the first harvest's dated e-mails too: they were sent then); an undated
one the moment the site first had it, never one of the first harvest; a day more than one day ahead: when it was
found. The TIME within the day sent (the archive gives the day only): the moment the site found it (`first_seen`; now
when there is none), at the latest that day's last second (11:59:59 PM Central) and never after now, at the earliest
noon UTC (6 AM CST, 7 AM CDT) — found the same day, its real time ("Notes and Notables 75-45", sent December 15:
03:08 UTC on the 16th, 9:08 PM Central on the 15th); found on a later day (the first harvest's December 3 e-mails), the
top of its day: `2026-12-04T05:59:59Z`. So an e-mail the site found on a later day is the first entry of its day, and
one found the same day ranks by when it was found: only what appeared after that sits above it (at noon UTC it sat
below every entry of the day that has a time: the owner missed one that way) — on a day with 6 or more entries newer
than the find (the page shows 6 a day, then "Show N more"; update.yml's midday run finds a morning e-mail) it is still
folded. Its Central day never moves — the day headings, the RSS `pubDate` (within that day) and the "N updates since
…" counts; the page prints no time for it (its `date` has none). Only noon itself can lie ahead of now, as before (an
e-mail of today read before noon UTC). It competes for the newest 150 like any entry (on December 16, 2026 they
reached back to the morning of December 1: the e-mails of December 1 and later were in, the older ones not).
`raw_source` of an e-mail is `area_emails`: while that raw file cannot be read, the last
whatsnew.json's e-mail entries are kept (`carry_unreadable`). What's New files it under the **Bulletin** chip (the
announcement group — community.js `groupOf`; send_digest.py `group_of` the twin) with an envelope icon, the NETA 65
badge and the kind "Area e-mail" / "Correo del Área" (`kind.email`), its subject linking the e-mail (a new tab); on
/es/ the subject is marked `lang="en"` (community.js prep `_titleLang`) with an "EN" pill "Correo en inglés"
(`community.wn.mail_en`), as is the search page's "Just added" row (`heroAsideLink` `labelLang`). The RSS feeds give
it NETA 65 · "Area e-mail" (its `<category>`), and the Spanish feed "Correo en inglés" and `<dc:language>en</dc:language>`.
**The committee's e-mails** (since round 64): each row of `group_emails.json` (§3, *group_emails.json*) is ONE entry the
same way (build_data `group_email_news`, from the rows `build_group_emails` made), with these differences: `id`
"gmail-group:<group>/<conversation>", `source` "committee", `url` the conversation in the Google Group, `raw_source`
`group_emails`. Its news date (`group_email_news_ts`) is the very time it was sent — Google gives it, to the second —,
never after now, whenever the site found it; its `date` stays the bare Central day, so the page prints no time. (A row a
hand edit left without its time: the Area's rule on its day.) The same chip, envelope, badge and language marks, but the
kind says whose it is: "Committee e-mail" / "Correo del comité" (`kind.email_committee`; community.js `kindKey`), on
What's New, in the search page's "Just added" and in the RSS feeds.
Since October 2026 each timeline entry on the What's New page carries `data-seen`: the second (Unix time) it first
appeared on What's New (eleventy/filters/community.js `wnSeenOf`) — its `first_seen`, not its news date; a scheduled
bulletin post its `wn_date` when that is later; a folded issue, or an episode with its YouTube upload, the first of
its parts. The page's `<script id="wn-seen">` lists `[second, items]` per entry (`cmWnSeenList`; a folded issue counts
its stories), and its inline script compares them with this device's record, `localStorage["gv-wn-seen"]` ([On the
visitor's device](#on-the-visitors-device--browser-storage-never-sent-anywhere), below), for "New since your last
visit". Nothing about a visit is ever sent anywhere.

Files: `episodes.json`, `videos.json`, `instagram.json`, `articles.json`, `pdfs.json`,
`drive.json`, `events.json` (committee meetings auto-generated for this month and the months after it through config/site.yml `events_until`'s month — at least the 12 after it (`MEETING_MONTHS_AHEAD`), at most 60 (`WINDOW_MONTHS_MAX`); every date the pages list, `meeting.window_months` = `committee.js` `meetingMonthsAhead`: on Nov 13, 2026 with `"2028-12-31"`, 26 dates, Nov 18, 2026 … Dec 20, 2028 — + recurring events from
`recurring_events:` in the config + Drive flyers + TX calendar events + manual + the optional
`sources.ics_feeds` calendars — each real event ONCE, see *Events from several places* in §5), `announcements.json`, `editorial.json`, `weekly_open.json`,
`whatsnew.json` (newest 150 across all sources — since round 51 the Area's e-mails too, since round 64 the committee's —, sorted by date desc),
`spotlight.json` (published-writers spotlight, below), `writers_archive.json` (the Texas writers archive, below —
its own item shape), `status.json` (below),
`shop.json` (official store data, below — no `items`), `meetings.json` (Grapevine meetings, below),
`quote.json` (the Grapevine / La Viña daily quote, below), `audio_project.json` (the magazines' story lines, below),
`booth.json` (the booth display's Drive files, below — their own shape; nothing translated),
`area_emails.json` and `group_emails.json` (the Bulletin page's two lists of e-mails, below — nothing translated).

Each site file is `{ "updated": "...", "fixture": false, <extra top-level keys>, "items": [...] }`,
items sorted newest first (events: soonest first; episodes out at the same moment — so far AA Grapevine's Podcast
and La Viña's open meeting, on Mondays — in config order, the first show first). Extra top-level keys: `instagram.profiles`,
`videos.playlists`, `episodes.shows`, `articles.issues`, `events.cancelled` (§5). `drive.json` never contains a Google
Form whose `extra.form_closed` is `true`, nor a file of the booth folder (category `booth`: those are
in `booth.json` only). Output is deterministic: a re-run with the same raw data
changes only `status.json` (and `updated` stamps).

### pdfs.json — the official documents (each once; the crawled half of the Documents page, /documents/)

`build_data.py` passes the crawler's documents through `scripts/sync/pdf_curate.py`, so every consumer
(/documents/, search, What's New, the digest, the home counters, /gvr/ and /shop/) sees the same list:

1. **Official sources only.** A document is kept only when its *file* is on a host listed in
   `config/site.yml` → `library.official_hosts` (default `aagrapevine.org`, `aalavina.org`, `aa.org`,
   `aaws.widen.net`; subdomains such as `www.` included). Local event flyers that a Grapevine event page
   links on other sites are left out (logged with their hosts), and the crawler no longer records them
   (`crawl_rules.pdf_url_from_href`, `OFFICIAL_DOC_HOSTS`).
2. **The same file twice** — the same address (the two magazine sites share one files directory; case and
   %-encoding ignored), or the same `size_bytes` + `pages` and the same title / the same file name apart
   from Drupal's `_0` suffix / an identical first-page thumbnail. Copies in the same document language:
   one stays (a live one; the magazine whose language is the document's; a real title over a file name;
   the newest upload; a rep-kit copy) and takes over the others' `referrers` (max 5) and kits;
   `extra.duplicates` lists the other addresses. Copies filed under different languages by the two sites
   (a bilingual file, e.g. the joint catalog) become one entry with `extra.same_file: true` (rule 4).
3. **Superseded versions** — the same original title, document language, category and type (e.g. a 2019
   "YouTube Channel" postcard and its 2026 replacement): only the newest stays. The title is compared without
   a leading publication name ("Grapevine", "AA Grapevine", "AAGV" — not "La Viña"), a trailing edition code
   ("EE", "Rev 2", "v2") and language markers: the 2013 "Copyright and Reprints Policy" gives way to the 2024
   "Grapevine Copyright and Reprints Policy", the 2023 price-increase release "(English)" to its "EE"
   re-issue. The publication does not count (the two sites share one files directory).
4. **Language editions** — an English and a Spanish (French…) edition of one document (a compatible type
   and a different `doc_lang`, plus one of: the same English title once "(English)" / "(Spa.)" markers and
   edition codes are removed — word order and small words ignored — and dates within 45 days, file names
   that differ only by the language word, or the GVR-kit / RLV-kit counterparts with the same type and page
   count; or, when the titles differ, file names that differ only by the language word AND dates within 45
   days — a French flyer whose French title was never translated —, or dates within 45 days + the same page
   count + a "found on" page in common + one title's words inside the other's once publication names are
   dropped, the title and every link text tried — "Privacy Policy" ⊆ "Privacy and Security Policy") become
   ONE item (chains join: FR ↔ ES ↔ EN): the English edition (else the Spanish one) is the item and
   `extra.versions` lists every edition. A French title the language detector took for English
   (`lang: "en"`, `doc_lang: "fr"`) is not used as the English title:

```json
"extra": { "versions": [
  { "lang": "en", "id": "pdf:98c45b8072b5", "url": "https://www.aagrapevine.org/…/Audio_download_GV_2026.pdf.pdf",
    "title": "Audio Downloads", "title_lang": "en", "i18n_title": { "en": "…", "es": "…" }, "machine": ["es"],
    "source": "gv", "date": "2026-01-08", "first_seen": "…", "category": "gvr", "tags": ["postcard"], "is_new": false,
    "host": "…", "file_url": "…", "filename": "…", "size_bytes": 97595, "pages": 1, "thumb": "…",
    "upload_month": "2026-01", "referrers": [ … ] },
  { "lang": "es", "id": "pdf:12db76ab9b4b", "url": "https://www.aalavina.org/…/Descarga_de_audios_2026.pdf", … }
], "kits": ["gvr", "rlv"] }
```

   `lang` = the edition's document language; order en, es, fr. The item's `i18n.title.<lang>` is the
   title of that language's edition (its original title when written in that language), language markers
   and edition codes removed; `machine` / `is_new` follow. `extra.kits` = every rep kit the document is in when that is more
   than its own `category` says. The Documents page shows one card per item: the edition in the page language
   (else the item's own), with links to every edition ("English · Español"; none for `same_file`), and the
   language filter counts every edition's language. /gvr/ and /shop/ (eleventy/filters/read.js
   `pdfEditions`) list each edition in its own kit. Every collapse is logged by the build.
5. **Earlier prices** (since round 50) — a document about prices (one of its titles, any language's or edition's, says
   "price(s)", "pricing" or "precio(s)": "2023 AAGV Price Increase Release", "LV Aumento-Precios enero2025") dated
   before AA Grapevine announced its newest price change (`config/site.yml` → `price_changes:`, the newest
   `announced` day that has come, as `scripts/sync/price_changes.py` `specs` reads it) gets
   `extra.old_prices`: that change's `effective` day, `"2027-01-01"`. It stays on the list (an old price sheet can
   still be looked up); the Documents page marks it "Earlier prices" / "Precios anteriores" (its help: "AA Grapevine's newest prices apply
   from <day>" — words that stay true before that day too, while a sheet such as La Viña's 2025 one still holds the
   prices in force) and lists it after the current
   ones in every order but A–Z and in a search (since round 50's second pass: `op` in `/library-index.json`; never in the
   list without JavaScript; never "New", even first found this month — no `n`; the site search ranks it as something
   over, "z"). A title naming the
   effective year or a later one ("2027 Price List") is never marked; each run decides afresh (an older mark is
   cleared). `build_data.py` passes the settings and its day to `pdf_curate.curate` (`price_changes=`, `today=`).
   Since round 62 an official subscription form or catalog of before the announcement ("Multiple Subscription Form",
   "Regala una suscripción", "Catalog 2026") gets `extra.old_prices_on` instead, the same day: the prices printed in
   it are old from then on, but it is still the form to use, so it is not marked on the Documents page and keeps its
   place. On `/shop/` each such form or catalog says "Earlier prices" from that change's moment, with one note beside
   the order forms and one beside the catalogs, for as long as one of them is listed and the `price_changes` block is
   in the settings (its reminder in `status.json` waits for the last of them) (`shop.js` `shopOldForms`; `shop.old_forms`, `shop.old_catalogs`).

### spotlight.json — published writers (home page + /published/)
Grapevine and La Viña stories published in the last 60/90 days, with where each writer is from.
Settings: `config/site.yml` → `spotlight:` (`home_days`, `list_days`, `default_scope`,
`neta65_counties`).
```json
{
  "updated": "2026-09-23T23:40:00Z", "fixture": false,
  "today": "2026-09-23",              // build day (America/Chicago) the windows were counted from
  "home_days": 60,                     // home page window
  "list_days": [60, 90],               // windows offered on the list page (first = default)
  "default_scope": "neta65",           // list page default: neta65 | texas | all
  "counts": {                          // stories per window and scope; "texas" INCLUDES neta65
    "60": { "neta65": 2, "texas": 8, "all": 100 },
    "90": { "neta65": 4, "texas": 15, "all": 156 }
  },
  "items": [ Article, … ]
}
```
* `items` = every **story with a byline** (`extra.author` or `extra.author_location`; "In Every Issue"
  departments such as Letter from the Editor / Dear Grapevine / Cartas del lector are left out) whose
  `extra.pub_date` lies within the longest window (`today − max(list_days)` … `today`, inclusive),
  from **any** place — so the page can offer an "everyone" view.
* Sorted: scope (`neta65`, `texas`, `other`, `unknown`), then `extra.pub_date` newest first, then title.
* Each item is the complete article item of `articles.json` (same fields, `i18n`, `machine`, `is_new`)
  — including `extra.geo` and `extra.pub_date`. To show a window of N days:
  `extra.pub_date >= today − N days`; for "Texas": scope `neta65` or `texas`.
* With no Area 65 writer in the window, `counts[..].neta65` is 0 and the page must say so gracefully.

### writers_archive.json — the Texas writers archive (/published/#archive)
Every Grapevine (since 1944) and La Viña (since 1996) story by a writer from Texas: the rows of the owner's archive
files (raw `writers_archive.json`, §2) joined with every Texas story the daily capture holds (raw `articles.json`
— never pruned, so stories that come out after the files' date join the list; any age). Built on every run by
`build_data.plan_writers_archive` / `build_writers_archive`. Its stories are never put into `spotlight.json` or
`articles.json` (the 60/90-day lists, /read/, the digest, the report and the search keep theirs).
```json
{
  "updated": "2026-10-04T20:00:00Z", "fixture": false,
  "files": { "gv": { "name": "aagrapevine_archive_2026-10-04.csv", "name_date": "2026-10-04", "rows": 35942,
                     "texas_rows": 819, "imported_at": "2026-10-04T19:56:19Z" }, "lv": { … } },   // raw `files` without sha256, first_year
  "since": { "gv": 1944, "lv": 1996 },   // the first year of each file (all rows); without a file the oldest story
                                         // of that magazine listed, else null
  "counts": { "neta65": { "all": 376, "gv": 271, "lv": 105 },
              "texas":  { "all": 1261, "gv": 818, "lv": 443 } },   // "texas" INCLUDES neta65
  "items": [ ArchiveStory, … ]
}
```
ArchiveStory (key order as written; `i18n` / `machine` only when a field has a translation):
```json
{"id": "wa:3f1c0b6e9a2d", "key": "https://www.aagrapevine.org/magazine/1991/oct/…", "url": "https://…",
 "pub": "gv", "lang": "en", "title": "What and Who We Really Are",
 "summary": "…",                        // the publisher's subtitle (≤ 300 characters), or null
 "i18n": {"title": {"en": "…", "es": "…"}, "summary": {"en": "…", "es": "…"}}, "machine": ["es"],
 "issue_key": "1991-10", "issue_label": "October 1991",   // null for an undated story
 "year": 1991, "decade": 1990,          // decade = year // 10 * 10; null when undated
 "theme": "…",                          // or null (display only, in the story's language)
 "writers": [{"name": "John W.", "anonymous": false, "place": "Denton, Texas",       // place: as printed
              "geo": {"scope": "neta65", "city": "Denton", "county": "Denton", "counties": ["Denton"],
                      "state": "TX", "label_en": "Denton, Texas", "label_es": "Denton, Texas"}}],   // geo.py result
 "scope": "neta65",                     // neta65 | texas — the best writer's (geo.best_of)
 "county": "Denton",                    // that writer's principal county, or null
 "audio": false, "online_exclusive": false, "column": false,
 "from": "csv"}                         // csv (the files only) | capture (the daily capture only) | both
```
* **Sorted** newest `issue_key` first (undated stories last), then by title (accents and case ignored), then `key`.
* **Where each writer is from** is worked out on every run — the best reading (lowest scope in `neta65`, `texas`,
  `other`, `unknown`; then the one with counties, then with a principal county) of the printed place, the file's
  City / State and, for a captured story, its byline — so a change of `spotlight.neta65_counties` shows at once.
  `geo.label_en` / `label_es` show a misspelt place spelt right ("Forth Worth, Texas" → "Fort Worth, Texas"); `place`
  keeps the print. A row the file's "Texas Author?" kept without a Texas place is `scope: "texas"`, `county: null`.
* **A story in both** (`from: "both"`, matched by `key`): the capture's title (and so its translation), byline and
  subtitle (when it has one); the file's theme (when the capture has none — `extra.topic`, then `issue_theme`),
  `audio`, `column` and issue (when the capture has no `issue_key`). A letters column keeps the file's writers.
  A story only in the capture (`from: "capture"`): a byline story (`spotlight_candidate`) of Texas scope, not `gone`;
  `issue_key` / `issue_label` (tidied) and `theme` from its `extra`, `summary` = `extra.subtitle`, `audio: false`.
* **Translations**: title and summary like every site item (`I18n`), asked for on every run AFTER every other text
  (tiers 5 and 6, newest issue first) — so a few runs may pass before all are done; until then a story shows its
  original (`lang`). A captured story's title reuses the capture's translation.
* Output is deterministic (no run time inside items).

### shop.json — Book of the Month, bulk discounts, subscription prices, specialty items, books
Read daily from the official stores by `scripts/sync/shop.py` (URLs: `config/site.yml` → `sources.grapevine` /
`sources.lavina` → `botm`, `subscriptions`, `subscription_regions`, `specialty`, `books`; ~14 page requests a day
through the shared polite session, + a product page per subscription type once a month, + the 7 specialty pages once
a week, + each product image once — at most 12 new book covers a run), then
`build_data.py`. Grapevine and La Viña are published by AA Grapevine, Inc.: every `url` is an official store
page — purchases always happen there. **ONE canonical home** for these prices and dates: templates never
hard-code a price, percent or date; other pages show at most a compact teaser that links to the shop page.
```json
{
  "updated": "2026-09-24T15:43:29Z", "fixture": false,
  "botm": [                                   // 0–2 entries, Grapevine first
    { "id": "botm:gv", "pub": "gv", "lang": "en",
      "title": "No Matter What: Dealing With Adversity in Sobriety",
      "url": "https://www.aagrapevine.org/store/no-matter-what-dealing-adversity-sobriety",   // buy here
      "page_url": "https://www.aagrapevine.org/BOTM",                                         // the offer page
      "image": "/assets/cache/shop/657477448ef71903.webp",    // ≤480 px WebP (cover), or null
      "price": 14.99, "sale_price": 11.99, "discount_pct": 20, "currency": "USD", "sku": "GV31",
      "starts": "2026-09-15", "ends": "2026-10-14",           // either may be null (dates not readable)
      "month_label": "October",                               // in the item's language ("Octubre" for LV)
      "blurb": "All recovering alcoholics have had to deal with adversity …",
      "read": "2026-10-01",                                   // the day these prices were read (Central), or null
      "price_stale": false,                                   // read on/after a book price change but still the old price
      "i18n": { "title": {"en","es"}, "blurb": {"en","es"}, "month_label": {"en","es"} },
      "machine": ["es"] } ],                                  // languages machine-translated (title/blurb)
  "bulk_discounts": {                         // physical books only (see note); per-book discount in USD
    "source_url": "https://www.aagrapevine.org/store/no-matter-what-dealing-adversity-sobriety",
    "tiers": [ {"min":1,"max":4,"off":0}, {"min":5,"max":9,"off":0.5}, {"min":10,"max":19,"off":1.0},
               {"min":20,"max":29,"off":2.0}, {"min":30,"max":null,"off":3.0} ],
    "note": { "en": "These discounts apply exclusively to physical books. …", "es": "Esta oferta se aplica …" } },
  "subscriptions": [                          // one entry per publication × region that has plans; gv first, us/ca/intl
    { "pub": "gv", "region": "us", "url": "https://www.aagrapevine.org/store/us-subscriptions",
      "plans": [                              // the store's own order
        { "type": "print", "term_months": 12, "title": "Grapevine Print Subscriptions: 1-Year",
          "price": 36.0, "currency": "USD", "sku": "GVUS1",
          "url": "https://www.aagrapevine.org/store/grapevine-print-subscriptions-1-year",
          "image": "/assets/cache/shop/b863047b363d0518.webp",
          "volume": [ {"min":2,"max":19,"price":35.5}, {"min":20,"max":39,"price":35.0}, {"min":40,"max":null,"price":34.0} ],
          "change": { "key": "2027-01", "new": 39.0, "stale": true } } ] } ],   // only on a plan a price change affects
  "types": {                                  // short official descriptions (first feature of a product page); may be {}
    "gv": { "print": {"en","es"}, "digital": {"en","es"}, "complete": {"en","es"} }, "lv": { … } },
  "specialty": [                              // /shop/#specialty — Grapevine's first, each store's own order; may be []
    { "id": "special:gv:MS08", "pub": "gv", "lang": "en", "type": "calendar",   // cards | planner | calendar | holiday | other
      "title": "Annual Wall Calendar", "url": "https://www.aagrapevine.org/store/annual-wall-calendar",   // buy here
      "image": "/assets/cache/shop/3f0c….webp",                // ≤480 px WebP, or null
      "price": 10.5, "currency": "USD", "sku": "MS08",
      "volume": [ {"min":5,"max":null,"price":10.0} ],         // the store's "Volume Discount Pricing" (price each), or []
      "trilingual": true,                                      // the store says English / Spanish / French
      "pack": null,                                            // "box of 24" → 24 (cards), "12 pack" → 12 (holiday), else null
      "text": "Full of beautiful color photographs shot by AA members, …",   // short official description in `lang`, or ""
      "page_url": "https://www.aagrapevine.org/store/annual-wall-calendar" },  // the page it was read from
    { "id": "special:lv:LVGCH1", "pub": "lv", "lang": "es", "type": "holiday",   // in season only (see below)
      "title": "¡Tarjetas de ocasión para las fiestas! Paquete de 12",
      "url": "https://www.aalavina.org/tienda/tarjetas-de-ocasion-para-las-fiestas-paquete-de-12",
      "image": "/assets/cache/shop/b3aee4f8e7e6f7da.webp", "price": 22.0, "currency": "USD", "sku": "LVGCH1",
      "volume": [ {"min":5,"max":null,"price":20.0} ], "trilingual": false, "pack": 12,
      "text": "¡Dos diseños diferentes, ilustrados por miembros de AA! Cada tarjeta está ilustrada con …",
      "page_url": "https://www.aalavina.org/tienda/tarjetas-de-ocasion-para-las-fiestas-paquete-de-12" } ],
  "books": [                                  // /shop/#books + the Missing Titles game — Grapevine's first, each store's
                                              // own order (since round 40); may be []
    { "id": "book:gv:GV50", "pub": "gv", "lang": "en",        // pub "gv" | "lv"; lang = the store's language
      "title": "Gratitude",                                    // as the store writes it ("Language of the Heart (Large Print)")
      "short": "Gratitude",                                    // before its ": ", without edition words, little words in
                                                               // small letters ("Free on the Inside"); book_titles wins
      "title_tr": { "en": "Gratitude", "es": "Gratitud" },     // its title without edition words, in both languages: the
                                                               // other language's edition of the same art (its own
                                                               // title), else the translator's (`machine` says so) —
                                                               // nothing translated yet: the same title twice
      "machine": ["es"],                                       // the languages of title_tr that are machine translations
      "url": "https://www.aagrapevine.org/store/gratitude",    // buy here (the store's product page)
      "image": "/assets/cache/shop/books/6d2c….webp",          // the whole cover, ≤400 px wide WebP, or null
      "art": "/assets/cache/shop/books/6d2c….art2.webp",       // the cover's ARTWORK alone (no title), square ≤ 360 px, or null
      "price": 14.99, "currency": "USD", "sku": "GV50",        // price null: none readable ("Price at the store")
      "kind": "book",                                          // "book" | "set" (a Book Set) | "other" (journal, agenda)
      "edition": "",                                           // "" | large-print | hardcover | softcover | convention | trilingual
      "group": "gratitude",                                    // the same artwork → the same group (see below)
      "position": 0,                                           // its place in this list
      "botm": false,                                           // this month's Book of the Month (its offer still on)
      "read": "2026-11-30",                                    // the day the price was read (Central), or null
      "price_stale": false } ],                                // read on/after a book price change but still the old price
  "price_changes": [                          // config/site.yml price_changes, checked; soonest effective day first; may be []
    { "key": "2027-01", "announced": "2026-10-01", "effective": "2027-01-01", "notice_until": "2027-01-31",
      "at": { "announced": "2026-10-01T05:00:00Z",           // 00:00 Central on those days: the moments the pages switch
              "effective": "2027-01-01T06:00:00Z",
              "notice_end": "2027-02-01T06:00:00Z" },          // the day after notice_until
      "source": { "en": "AA Grapevine's letter to Intergroups and Central Offices, October 1, 2026", "es": "Carta de AA Grapevine …" },
      "source_lang": { "en": "en", "es": "es" },              // the language each one is written in (one given: both the same)
      "why": { "en": "AA Grapevine says the costs …", "es": "AA Grapevine explica que …" },   // since round 39: the block's
                                                              // why / why_es (one given: both the same), or null — then
                                                              // the notice gives no reason. A file an older build_data
                                                              // wrote has no "why" at all: the build then takes it from
                                                              // the block of the same effective day the same way
                                                              // (src/_data/db.js, shop.js fillPriceChangeWhy)
      "why_lang": { "en": "en", "es": "es" },                 // as source_lang; null without a reason
      "doc_match": "pricing update.*2027|actualizaci[oó]n de precios.*2027",   // finds AA Grapevine's notice on Drive, or ""
      "books_more": 2.0,                                      // every book costs this much more (0: books not affected)
      "yearly": [                                             // the 1-year plans it changes, gv first, print · digital · complete
        { "pub": "gv", "type": "print", "new": 39.0,
          "now": 36.0,                                        // the store's price today (the U.S. listing first), or null
          "after": 39.0 } ] } ]                               // what the plan shows from the effective day
}
```
* `type` is `print` | `digital` | `complete` | `other`, from the title (English or Spanish: "Print",
  "impresa", "Digital", "Complete"/"completa"); `term_months` 1 / 12 / 24 / 36 (or null) from "1-Month",
  "2-Years", "1 año", "3 años". `volume` is [] when the store shows no volume pricing (digital/complete).
  Plan titles are the store's own (Spanish for La Viña) — label plans from `type` + `term_months` in the page's
  language. Prices are in USD as the stores list them ("subject to Canadian or International conversion rates").
* `sale_price` = round(`price` × (1 − `discount_pct`/100), 2); the percent is read from the offer page.
* An offer whose `ends` is before today (site time zone) is left out even if the official page still shows it;
  a page with no offer gives no entry. Years are inferred around the sync date ("SEPT. 15 thru OCt. 14"): the
  latest window that has already started (or starts within 31 days), so an old offer left on the page reads as
  past, never as next year's. An offer line with one date ("through October 14") gives `starts: null`.
* The Book of the Month page must look like one (the content block + "Book of the Month" / "Libro del mes" in
  its title or heading): an unrelated 200 page (maintenance, a redirect home) is an error (previous offer kept,
  `ok: false`), never "no offer today".
* `blurb` is the offer page's text (the first text block before the offer line, else after it; the pages' standing
  close, "Collect them all! …" / "¡Colecciónalos todos! …", never counts) — unless that text was first seen with
  another book (the raw envelope's `botm_blurbs`): the stores sometimes change the book, link and dates and leave the
  previous book's text (both stores, October 15, 2026). Then — and when the offer page has no text at all — `blurb`
  is whole sentences of the book's own product page (up to 360 characters, without its name line; a period after
  "Dr.", "St.", "EE. UU.", "Jan." … never ends a sentence), until the offer page shows a text of its own. A text is
  never moved to a later book: one a store puts up before the next book's link stays the earlier book's, and the
  next offer shows its product page's text (the right book's own words, never another book's).
* `currency` is read from the price ("CA$ 30" → "CAD", else "USD"); `types_checked` is stamped only when every
  publication's type descriptions were read (else the next run tries again). The print plans' card text is always
  the site's own (`shop.desc_print_*`): the store's sentence counts one year's copies.
* A book is always shown under the title it is sold under (`title`, in `lang`) — on /shop/, the home teaser,
  the posters and the monthly toolkit (page and message); `i18n.title` of the other language is only a small subtitle.
* `month_label` i18n is written by rule (never machine-translated); `title`/`blurb`/`types` texts are
  machine-translated into the other language (cached, like every other text).
* A part that cannot be fetched or parsed (GV offer, LV offer, GV subscriptions, LV subscriptions — or one
  region) keeps its previous data; the raw envelope gets `ok: false` with the reason, so /status/ shows
  "Book of the Month & subscription prices" as failing and the 7-day "not updating" report catches it. A
  region listing whose cards show no readable price counts as not parsed (plans are never published without
  prices; the price and SKU are read with Drupal's field label shown or hidden).
* Specialty items (`sources.<pub>.specialty`, a list): ONE item per kind and store. `type` comes from the title
  (or the page address): cards for the holidays — "Holiday Greeting Cards - 12 pack", "¡Tarjetas de ocasión para
  las fiestas! Paquete de 12", "Christmas"/"Navidad" — → holiday; other "Greeting cards"/"Tarjetas" → cards;
  "Planner"/"Agenda de Bolsillo" → planner (never "Agenda de grupo"); "Calendar"/"Calendario" → calendar. A
  product page gives its product (title, price, SKU, picture, `text` = whole sentences of its first real
  paragraphs, 90–230 characters — a short first line such as "Two different cartoons illustrated by AA members!"
  goes on with the next paragraph; a call to action under 40 characters, a size line and a sentence with a price
  are left out —, the "5+" volume price, `trilingual`, `pack` from the name or the text: "box of 24", "12 pack",
  "Paquete de 12", "Cada caja contiene 12"). A category listing then adds the first card of each kind that no
  product page gave, without a `text`, and never a product whose own page is in the list (so an item is never
  there twice): La Viña's `/tienda/articulos-especiales` gives its greeting cards, planner and calendar;
  Grapevine's `/store/specialty-items` is only a fallback (next season's holiday cards at a new address). So
  deleting a product page's line only moves that item to the listing; `sources.<pub>.specialty_skip` (a list of
  kinds, e.g. `[holiday]`; a word that is not a kind is ignored with a warning) is the off switch: that store's
  item of that kind is never added, from any page, its previous item is dropped and its page failing is no
  error (the other store's item of the kind still shows). The pages are read at most once a week
  (`specialty_checked` in the raw envelope, stamped only when every page was read; `--refresh-specialty` forces
  it); in between, and for a page that cannot be read, the previous items are kept (`ok: false`, read again the
  next day). /shop/ shows ONE card per type, in the order cards · planner · calendar · holiday — the page
  language's store first, with a link to the other store's item of the same type.
  `text` is never machine-translated (the store's words, in its language): a card without its own text in the
  page language shows the site's own line (`shop.special_desc_*`). The same product sold by both stores (the
  SKU without its "LV" suffix: MS08LV = MS08) shares its picture and `trilingual` when one store lacks them;
  the holiday cards are two products (GVGCH1 / LVGCH1), so the other store's is linked as its edition.
* The holiday cards are SEASONAL (sold from about September through the holidays). A store that stops showing
  them — their page GONE (not fetched at all: 404 … — and no listing read in that run showing a card at that
  address), or the listing they came from without them — is not an error: shop.py keeps the last good item,
  adds `extra.missing_since` (the first day it was missed; raw file only) and lists it in the raw envelope's
  `stats.specialty_out_of_season` (on every run, the days between the weekly reads too; also in `status.json`
  `sources[].stats`, not shown on /status/); the week's read still counts as done. A holiday page that
  answers but is not understood (a new layout), or is down while a listing still shows the cards at its
  address, is an ordinary failure (`ok: false`, read again the next day; its item kept, never marked), so a
  layout change mid-season is reported instead of quietly dropping the card. build_data keeps a marked item
  on the site for `SHOP_SEASONAL_GRACE_DAYS` (14) days after `missing_since` — a store page down for a few days
  never removes it — and then leaves it out, so /shop/ shows the other three until the next season's read
  finds the cards again (that read is a fresh item: the mark is gone). One missing kind never affects the
  others.
* **Books** (`sources.<pub>.books`: aagrapevine.org/store/books, aalavina.org/tienda/libros — read DAILY, one page
  each; a pager is followed, at most `BOOK_LISTING_PAGES` (10) pages — a longer one is an error, never a silent
  cut): every card of the listing (Drupal Commerce: `.views-row` →
  `article.product`, type `book` or `default`; title link, price "$14.99" / "US$14.99", SKU, picture) → raw item
  `book:<pub>:<SKU>` (kind `book`). `kind`: "Book Set" → `set`; a product of type `default` or a journal / agenda /
  diario → `other`; else `book`. `edition` and `short` come from the title (scripts/sync/shop.py `book_title_parts`):
  parentheses with "Softcover", "Large Print", "Hard cover", "Trilingual" (and the Spanish words) and a spaced-dash
  tail with "International Convention …" give the edition and are left out; "(New Cover)" is left out; `short` is the
  rest before its ": " — "The Next Frontier: Emotional Sobriety I & II" → "The Next Frontier". `config/site.yml`
  `sources.<pub>.book_titles` ({SKU: short title}) overrides `short`. A listing that cannot be fetched, or answers
  without one book, without one readable price or without one SKU (the ids, the Book of the Month mark and the price
  memory are by SKU), is an error (`ok: false`, that store's previous books kept as they were); one card without its
  SKU keeps the SKU of the previous item with its product address (never a second item). `position` (raw
  `extra.position`, the site's order) is the store's order kept steady (`shop.py store_order`): the store breaks ties
  differently from one read to the next, so neighbours that trade places never move it, and another order is taken
  once two reads in a row agree (`extra.store_position`: the place on the last read); a new book goes after the book
  before it at once. A book a listing stops showing keeps its last good item with `extra.missing_since` (raw only; the raw
  envelope's `stats.books_missing`), stays on the site for `SHOP_SEASONAL_GRACE_DAYS` (14) days, then is left out;
  the raw file forgets it after 120 days.
* **Covers and art** (`src/assets/cache/shop/books/`, committed like the other shop pictures; each cover downloaded
  once — at most 12 new ones a run; `--all-book-images` lifts the cap for a first fill —; files no book points at are
  deleted): `image` is the whole cover — the store's picture without its transparent or white canvas (many are a
  600 × 600 "icon" with the cover in the middle — only a canvas is cut: a picture whose transparent canvas was cut,
  or a bare cover that is not square, keeps its own white or pale edges), ≤400 px wide. `art` is a square of the
  cover's ARTWORK, at most 360 px (`ART_SIZE`; never enlarged: a smaller art keeps its own pixels), cut
  by `art_box` from the saved cover: these covers are artwork on top and a plain-colour title band at the bottom; the
  band's colour is the bottom corners', its top the first row (scanning up) above which several rows are less than
  45 % that colour; the art is everything above it (minus a margin), centred to a square. No clear band (corners that
  differ, a band under 15 % or over 60 % of the height, too little art above it, a picture wider than a book) → `art`
  null (the raw item's `extra.art_note` says why; `stats.books_without_art`) — its cover is never in the Missing
  Titles game (its `short` can still be one of Medium's extra titles). The
  owner's fix, by SKU: `sources.<pub>.book_art` → `{top: px, bottom: px, cover: name}` (rows of the saved cover
  `<name>.webp`; with `cover`, the rows are used on that picture only — a cover the store replaces gets no art,
  with a warning, until they are measured again) or `"skip"`. The
  art is made from the saved cover file (no request), so a new detector (`ART_VERSION`, in the file name) or a
  book_art line makes it again on the next run. `extra.art_sig` (the art's colours on an 8 × 8 grid, hex) groups the
  books: **`group`** joins the books with the same picture file, the same short title in one store (a large print, a
  hardcover, a convention edition) or art signatures at most `SHOP_ART_SAME_DIFF` (16 of 255) apart on average (a La
  Viña edition of a
  Grapevine book); it is named after its first book's short title. The Missing Titles game shows each group's art
  once (the books with an `art`, kind `book`) and asks for `short`, in the book's own language (`lang`).
* `title_tr`: a book whose group has an edition in the other language takes that edition's own title (not a machine
  translation: `machine` []); any other is translated like the Book of the Month's title (cached; the English of a
  Spanish title in Title Case). `botm` is true for the Book of the Month's SKU while its offer is on; /shop/#books
  then shows its sale price, struck regular price and a chip to #botm until the offer's last day. `read` /
  `price_stale` work as the Book of the Month's (shop.js `botmPriceState`): around an announced book price change
  (`books_more`) a price read before its day — or after it, but still the one read before it (the raw `price_memory`
  remembers every listed book's and book set's price: `book:<pub>:<SKU>:<SKU>`) — is not shown; /shop/#books says
  the store has the current price. Until the change's notice ends (`notice_until`): after it the store's price is the
  price, whatever it is (a book the store never repriced would otherwise never show one). A journal or an agenda
  (`kind` `other`) is no book: `price_stale` is always false for it and its price is not remembered.
* **Announced price changes** (`config/site.yml` → `price_changes`, checked by `scripts/sync/price_changes.py`
  `specs`; a block with a mistake is skipped or corrected and reported in `status.json` `problems.price_changes` →
  a *Settings problem* in the Actions run summary). Only what an announcement names changes: a **1-year** plan of a
  publication and format in its `yearly` list, in every region the stores list it for — U.S., Canada and International
  alike (the owner confirmed it for the January 2027 prices, 2026-11-28) — (`plans[].change`); the 2- and
  3-year, monthly and other plans keep the stores' prices. `change.new` is the announced price; `change.stale` says
  the plan's store `price` is still the one from before the change: read before the effective day (any build before
  it; after it, while the stores have not been read since — the raw envelope's `attempted`), or read after it but
  equal to a price read before it (the raw envelope's `price_memory`, below: the store's own page not
  updated yet — any price of its last 45 days, a short sale's or the regular one). From the effective day a stale plan shows `new`; once the store shows anything else, the store's
  price wins (`stale: false`). A plan the memory does not know (a new product) follows the store. With two changes
  for one plan, the next one still to come is given (else the latest one in effect).
  Books have no announced price of their own: before the day the pages say "`books_more` more"; from it, a Book of
  the Month whose prices were `read` before the day — or read on or after it but still at the regular price read
  before it, the same book (`price_stale`: the store's page not updated yet; `price_memory` below) — shows no amounts
  (no "you save" sums on an old price — its percent stays, with a note that the store has the current price); once
  its regular price is anything else, or a new book starts (another `sku`, on the 15th), the store's prices show.
  `price_changes[].yearly` is the notice's table (the U.S. listing first). The pages show both states
  around the effective day — `at` holds the moments — and switch in the browser (eleventy/filters/shop.js
  `shopWindow` → `data-gv-from` / `data-gv-expire`, app.js `GV.expire`, base.njk before the first paint), so a page
  built — or saved for offline use — the day before is right on the day; without JavaScript the build's state shows.
  The notice ("Prices change on …") shows from `announced` to the day before `effective`, "New prices as of …" from
  `effective` through `notice_until`; `/shop/`, the Book of the Month cards, the monthly toolkit (its message and
  "Keep up all month"), the GV/LV report, the monthly digest and its e-mail (one pointer row) and GVR / RLV 101
  (the Book of the Month example) all follow them. So, since October 2026, does `/shop/`'s **"What it would cost"**
  card (`#group-cost`, the group-subscription calculator and its printed information sheet): no field of its own —
  eleventy/filters/shop.js `shopCost` writes `<script id="shop-cost-data">` from the **U.S.** listing only
  (`subscriptions[]` with `region: "us"`, both magazines): each plan of type print / digital / complete with a
  `price`, a `url` and a `term_months` — its price per copy now (`price`; from the `effective` day, the announced
  price while the store's is still the old one, `change.stale`), its `volume` tiers (none for such a stand-in), the
  same from the `effective` moment of a change still ahead (`after`), the announced price while the notice is up
  (`next`, `change.new`) or "no new price named" for a plan the notice leaves out (`none`) —, and
  `src/assets/js/shop.js` (`GV.shopQuote`) does the sums by the visitor's clock, so the card switches at 00:00
  Central on the day like the rest of the page. Nothing the visitor picks is stored.
* Without data (never synced) the file is `{updated: null, botm: [], bulk_discounts: {source_url: null,
  tiers: []}, subscriptions: [], types: {}, specialty: [], price_changes: []}` — pages must show a graceful "see the
  official store" state (the specialty section and its hero teaser are simply left out). `price_changes` comes from
  the settings, so it is there even without store data (the notice then lists the new prices only).

### meetings.json — Grapevine meetings in our Area and nearby (the Meetings page)
Read once a day by `scripts/sync/meetings.py` from the public "12 Step Meeting List" lists of the offices in
`config/site.yml` → `meetings.feeds` (the same eight lists the Rowlett Group's meetings.html combines: Dallas,
Fort Worth, Tyler, the Spanish-speaking Dallas office, District 71 — and next to our Area the Arkansas Central
Office, OKC Intergroup and NWTA 66), then `build_data.py` (`meetings.build_site`). Only meetings whose types
include `meetings.type` ("GR") and that are not inactive. **ONE canonical home**: other pages link to the
Meetings page (at most a compact teaser); each meeting links to its page on the office's own site, which has
the joining details (Zoom links, phones and contacts are never copied).
```json
{
  "updated": "2026-09-24T22:38:35Z", "fixture": false, "type": "GR",
  "sources": [                                   // every office in config order (no keys, no feed addresses)
    { "id": "aadallas", "name": "Dallas Intergroup", "url": "https://www.aadallas.org", "in_area": true,
      "area_label": { "en": "Dallas area", "es": "Zona de Dallas" },   // config region_label
      "ok": true, "updated": "2026-09-24T22:37:36Z", "count": 5, "error": null } ],   // ok null = never read
  "groups": [                                    // our Area first, then nearby regions (config order); only groups with meetings
    { "id": "neta65", "in_area": true, "label": { "en": "Our Area (NETA 65)", "es": "Nuestra Área (NETA 65)" }, "count": 13 },
    { "id": "okcintergroup", "in_area": false, "label": { "en": "Oklahoma City area", "es": "Zona de Oklahoma City" }, "count": 8 } ],
  "items": [                                     // sorted by day, then time, then name
    { "id": "mtg:24f82f418540", "kind": "meeting", "name": "Richardson Group",
      "day": 3,                                  // 0 = Sunday … 6 = Saturday
      "time": "20:00", "end_time": null,         // local (Central) time as the office gives it; end may be null
      "location": "1144 N Plano Road, Suite 246 (Bus Route Access)",   // the place's own name; null when it only repeats the name/address
      "address": "1144 N Plano Rd, Richardson, TX 75081", "city": "Richardson", "county": "Dallas", "state": "TX",
      "lat": 32.961562, "lng": -96.699295, "approximate": false,       // approximate = the office only gives a city
      "region": "Richardson", "district": null,  // the office's own region / district names (may be null)
      "types": ["C", "D", "GR"],                 // codes → type_labels
      "attendance": "in_person",                 // in_person | online | hybrid
      "lang": "en",                              // "es" for type S or a Spanish-speaking office
      "url": "https://www.aadallas.org/meetings/richardson-group-15/", // the meeting's page on the office's site
      "sources": ["aadallas"],                   // every office that lists it (config order) — shown ONCE
      "directions_url": "https://www.google.com/maps/dir/?api=1&destination=32.961562,-96.699295",   // null: online / approximate
      "in_area": true,                           // city in an Area 65 county (spotlight.neta65_counties)
      "nearby": null,                            // out of our Area: { "id": office id, "label": {en, es} } = its group
      "i18n": {} } ],                            // meeting names are proper names: never translated
  "type_labels": { "C": { "en": "Closed", "es": "Cerrada" }, "GR": { "en": "Grapevine", "es": "Grapevine" } },  // codes in use only
  "disabled": true                               // only with config meetings.enabled: false (since round 39): no sources,
                                                 // groups or items; /meetings/ leaves the section out (committee.js gvMeetings),
                                                 // and the district report its "Grapevine meetings" part (report.js)
}
```
* `in_area`: the city of the address is matched to its county with `scripts/sync/geo.py`
  (`data/geo/texas_places.json`; the office's region name when the city is not in the gazetteer — "Brazos Bend",
  region "Granbury" → Hood). A Texas city that cannot be matched counts as ours only when its office says
  `in_area: true`. Everything else is "nearby", grouped under its office's `region_label`.
* The same meeting in two lists (same day + time + street address — "Road"/"Rd", suite numbers ignored — or
  ≤ 60 m apart) is ONE item; `sources` names both offices and the id does not depend on which one answered.
  Two records of ONE office with their own meeting pages are never merged (two groups in two rooms of one
  club). `id` = hash of day | time | street address — else the meeting's own page (online meetings), else the
  name; two meetings of one office at one address and time also add their page, so ids are unique.
* `location` = the place's own name ("Serenity Club"); none when it only repeats the meeting's name or the
  address, and a place written as the street again plus a detail keeps only the detail
  ("1144 N Plano Road, Suite 246 (Bus Route Access)" → "Suite 246 (Bus Route Access)" — build_site applies
  this again, so older raw data is fixed without a new sync). A place name with a phone number or an e-mail
  address is dropped, and such a part of a meeting name is cut off.
* How each office is read (`methods`, in order): `feed` = the JSON list (`…/admin-ajax.php?action=meetings`);
  `page` = its public meeting-list page filtered to GR (classic page: `var locations` + table; "TSML UI" page:
  its public `tsml-cache-….json`). robots.txt is obeyed (tyler-aa.org: page only).
* Keys (Dallas, Fort Worth), tried in this order (`key_candidates`): env `TSML_KEY_AADALLAS` /
  `TSML_KEY_FORTWORTHAA` (GitHub secrets, optional) → `feed_obf` in config/site.yml (the full address with
  its key, reversed + base64 exactly like RowlettAA's meetings.html — obfuscation, not encryption;
  regenerate with `python -m scripts.sync.meetings --obfuscate "<address>"`) → RowlettAA's meetings.html
  (`key_source`, constant `key_const`, read only when needed). A key the office refuses (HTTP 401 / 403 →
  `KeyRejected`) moves on to the next source; `feeds[].key_from` names the one that worked and
  `stats.warnings` the refused one. A key is only sent to its own office's host: the keyed request follows
  redirects by hand, on that host only and when robots.txt allows (otherwise the list is not read), and
  robots.txt is checked against the full address with its query. A key is never written in plain text: not
  in data/raw, data/site, status.json or the logs (`redact()` on every address and message).
* An office that cannot be read keeps its previous meetings (`sources[].ok: false`, a note in the run
  summary); the source fails on /status/ only when no list at all could be read. An empty full list (feed or
  TSML UI cache) and a classic page with a meeting table but no `var locations` count as "cannot be read".
* `build_site` follows the settings at once (no new sync needed): `meetings.enabled: false` → the empty file;
  meetings of an office that is switched off (`enabled: false`) or removed are left out.
* Without data the file is `{updated: null, fixture: false, type: "GR", sources: [], groups: [], items: [],
  type_labels: {}}` — the page must show a graceful "see the intergroup websites" state.
* Where it shows: `/meetings/#grapevine-meetings` (`cmGvMeetings` → `gvMeetings()` in
  `eleventy/filters/committee.js`; each meeting's anchor is `#mtg-<hash>`). Elsewhere only pointers: one line
  on the home page (counts) and the site search — one `meeting` entry per group and place (`meeting:<id>`,
  a group that meets several times a week is one result), linking to its row.

### quote.json — the daily quote (home page)
Grapevine's "Daily Quote" and La Viña's "Cita Diaria", read by `scripts/sync/quote.py` from the block
`#quote-of-the-day` of each magazine's home page (`sources.<grapevine|lavina>.quote_page`, default `/`): one
request per site, in every update — the morning refresh the Morning check starts (by 5:30 AM Central; it
reads the quote right after the bulletin), the midday and evening refreshes (the 12:07 and 20:07 UTC schedules),
every push and the nightly full update —
none when an earlier module of the same run already read that home page
(the shared session's page memo). `build_data.py` → `quote.build_site()`; nothing is translated.
```json
{ "updated": "2026-09-25T12:09:40Z", "fixture": false,
  "items": [                                   // the newest quote of each publication: Grapevine, then La Viña
    { "id": "quote:gv:2026-09-25", "pub": "gv", "lang": "en",
      "date": "2026-09-25",                    // the quote's day (Central): from the heading, else the day it was read
      "date_label": "September 25",            // the same day in the quote's language ("25 de septiembre")
      "heading": "Grapevine Daily Quote September 25",
      "text": "During his first AA years …",   // as published: whitespace and the outer quotation marks cleaned
      "attribution": "AA Co-Founder, Bill W., September 1945",
      "source": "“’Rules’ Dangerous but Unity Vital”, The Language of the Heart",   // after "From:" / "De"
      "source_lang": "en",                     // a Spanish quote can come from an English book
      "url": "https://www.aagrapevine.org/#quote-of-the-day",
      "signup_url": "https://visitor.r20.constantcontact.com/…" } ] }  // the publication's own e-mail sign-up
```
* The raw file also keeps `history` (the last 14 days per publication — see *Raw envelope extras*): the guard
  that keeps a newer quote when a page shows an older one and, through each entry's `seen`, the source of
  `status.json` → `quote_days`; it is not copied into the site file.
* A page that cannot be fetched or read keeps that publication's previous quote (item + history); the raw
  envelope gets `ok: false` with the reason ("Daily quote" on /status/). The sign-up link is the teaser's
  own link field; the embed near the top of both pages links Grapevine's list, so a fallback only takes a
  link whose text names the publication's quote ("Sign up … Daily Quote" / "Regístrate … Cita").
* Where it shows: the home page only (`homeDailyQuotes` in `eleventy/filters/home.js` — the page language's
  magazine first, a quote older than 2 days left out; `home.js` adds "Today" / "Yesterday" in Central time
  and names the link "Today's quote on …" when the quote shown is not today's; on phones only the page
  language's quote shows, the other behind a button). Under the quotes, once for the card, the publishers'
  permission credits (`home.quote_credit_aaws`, `home.quote_credit_gv`). No other page repeats it; the booth
  display's live-quote slide shows the same quotes, its credit line ending with the same credits.
* Without data the file is `{updated: null, items: []}` and the home page leaves the card out.

### audio_project.json — record your story by phone (/contribute/#record)
Read daily by `scripts/sync/audio_project.py` from the official pages (`config/site.yml` → `sources.grapevine.audio_project`
= aagrapevine.org/audio-portal; `sources.lavina.record_story` + `record_instructions` = aalavina.org/graba-tu-historia and
its instructions page; `record_tips`, `record_topics`, `sample_audio` are only linked) — 3 requests a day through the
shared polite session, then `build_data.py` (nothing is translated). **ONE canonical home**: /contribute/#record;
Listen and Watch only link to it. The steps on the page are the site's own words (`community.rec.*`, hand-written EN/ES)
around the values below — never the official sentences machine-translated. The **story recorder** above the steps
(`src/_includes/partials/story-recorder.njk` → its `#rec-config` JSON → `src/assets/js/recorder.js`) reads the same
file: `minutes_min` / `minutes_max` (the live length bar, the warnings, a take's verdict), `gv.email` (where a
Grapevine take is sent) and `lv.permission_text` (said at the start, and in the e-mail). La Viña's address for
recordings, there and on the cards, is `links.lv_email_editorial` from `config/site.yml` (`lv.email` only without
it). A part that is null leaves the recorder working without a length rule (every take still stops at 10 minutes)
and sends people to the official page for the address.
```json
{
  "updated": "2026-09-25T14:09:42Z", "fixture": false,
  "checked": "2026-09-25T14:09:27Z",          // the older of the two parts' last good reading
  "gv": {                                     // null when unknown (first run, or never read)
    "page_url": "https://www.aagrapevine.org/audio-portal",
    "phone": "(559) 726-1216", "tel": "+15597261216",     // shown (one style for both lines) / for the tel: link
    "minutes_min": 6, "minutes_max": 8,
    "keys": { "record": "1", "finish": "#", "save": "1", "permission": "2" },   // one of 0-9 # *
    "email": "webcoord@aagrapevine.org",      // Cloudflare-protected on the page: decoded (first byte = XOR key)
    "formats": ["WAV", "MP3"], "no_speakers": true,        // "does not collect recordings from speakers"
    "channel_url": "https://www.youtube.com/@AAGRAPEVINE",
    "playlists": [ { "title": "Sponsorship", "url": "https://www.youtube.com/watch?v=…&list=…" } ],
    "checked": "2026-09-25T14:09:27Z" },
  "lv": {
    "page_url": "https://www.aalavina.org/graba-tu-historia",
    "instructions_url": "…/instrucciones-graba-tu-historia", "tips_url": "…/consejos-de-grabacion",
    "topics_url": "…/temas-sugeridos", "sample_url": "…/audio-de-muestra",
    "phone": "(559) 670-1601", "tel": "+15596701601", "minutes_max": 7,
    "keys": { "record": "1" },
    "permission_text": "Otorgo a La Viña los derechos de autor de la grabación …",   // said on the call, quoted as is (es)
    "long_distance": true, "email": "lveditorial@aagrapevine.org", "formats": ["WAV", "MP3"],
    "no_speakers": true, "checked": "2026-09-25T14:09:42Z" }
}
```
* Raw items `audio:gv` / `audio:lv` (kind `audio_project`) carry the same fields in `extra`, plus `steps_text`
  (the official steps as written, for checking only).
* Each part is independent. A page that cannot be fetched, or on which a number, a key, the length or the
  e-mail address is not found (a layout or process change), keeps the previous data of that part and the raw
  envelope gets `ok: false` with the reason ("Record your story by phone" on /status/). When only La Viña's
  instructions page fails, the keys and the sentence come from the previous run and the source still counts as
  updated (`ok: true`; the problem is a note in `stats.warnings`, shown under "Notes" in the run summary).
* `phone` in the site file is written from `tel` in one style, "(559) 726-1216", whatever way each official
  page writes it (the raw `extra.phone` keeps the page's own spelling).
* `build_data` checks every value again: a part without a dialable `tel` (`+1` and 10 digits) is null; keys
  that are not one digit / `#` / `*` and an address that is not an e-mail address are dropped. The page shows a
  part's steps only when all its keys are there, and "see the official page" when the part is null.

### area_emails.json — the Area's e-mails (/bulletin/#area-emails)
NETA 65's e-mails to its members (Notes and Notables, agenda items, orientations …), as the Area's Mailchimp "Email
Campaign Archive" page lists them (`config/site.yml` → `sources.area_emails.archive_url`), read by
`scripts/sync/area_emails.py` — ONE request a run (no retry, 20 s, at most 2 MB, the committee bot's User-Agent), in
the nightly full update and the midday and evening refreshes (`run_all.REFRESH_ALSO`) and in the push run of a save
that changed `archive_url` — then `build_data.py` (`build_area_emails`; nothing is translated). The page lists the
newest 20, one row each — `<li class="campaign">12/03/2026 - <a href="http://eepurl.com/…" …>Subject</a></li>` — and
no more: older ones fall off it. The raw file **accumulates**: every e-mail ever seen stays (keyed by its link), up to
300 (`area_emails.KEEP_MAX`, the oldest dropped first and said in `stats.warnings`).
```json
{ "updated": "2026-12-10T14:51:33Z", "fixture": false,
  "items": [                                  // newest first: the day sent, then first_seen, then the archive's order
    { "id": "mail:eepurl.com/MR2TxRrJNu",     // "mail:" + the link without its scheme
      "date": "2026-12-03",                   // the day it was sent (MM/DD/YYYY on the page, the US order); null when
                                              // the row's day cannot be read (never a date in the subject)
      "title": "(Corrected times) 2027 Winter Orientations for new GSRs, DCMs, and Trusted Servants",
                                              // the subject as written (entities read, spaces tidied), in English
      "url": "https://eepurl.com/MR2TxRrJNu", // https; a trailing "/" left out (both open the same e-mail)
      "first_seen": "2026-12-10T14:51:33Z",
      "is_new": false } ] }                   // sent today or in the 6 days before (Central): "New" on the page
```
* Raw items (kind `email`, source `neta65`, lang `en`) carry `extra.position`; `stats`: `listed` (rows on the page
  this run), `new`, `kept`, `warnings` (rows linking somewhere that is not Mailchimp — left out, their hosts named —,
  rows without a readable day, the e-mails the cap left out); `disabled: true` while `archive_url` is `""` (nothing
  is read; the e-mails kept stay on the page).
* Only Mailchimp's addresses are links of an e-mail: eepurl.com, `<server>.campaign-archive.com` (and the older
  campaign-archive1/2.com), mailchi.mp, `<list>.list-manage.com` — the sync and `build_data` both check (a hand-edited
  raw file's other link is left out, and the build says so on `/status/`).
* A failed request, a page that lists nothing, an answer that is not the archive page: nothing is deleted, the
  envelope says `ok: false` with the reason ("The Area's e-mails" on `/status/`) and keeps the last run's `stats` —
  without a switched-off run's `disabled` and its "archive_url is empty" note (`area_emails.carried_stats`). The mass-drop guard applies (the
  list only grows, so a drop is never expected).
* Where it shows: `/bulletin/#area-emails` (`eleventy/filters/committee.js` `cmAreaEmails` with
  `sources.area_emails`: `show` before "Show all N", the Subscribe button `subscribe_url`, the archive link
  `archive_url`); Stay updated has the sign-up card (`subscribe_url`), never the list. Since round 51 each e-mail is
  also a **What's New** entry (`whatsnew.json`, made from these rows: `email_news` — §3, *is_new / What's New*), so
  it is in the RSS feeds and can be among the search page's "Just added" (which reads What's New), and What's New's
  counts (the hero's, the digest page's and the monthly toolkit's "N updates since …") count it. Not in the monthly
  digest's lists (they read the full files, never this one or whatsnew.json — nothing is listed twice) nor in the site
  search's index (the search has the section itself: `eleventy/search-sections.js`). Without the file the section
  still shows the button and the archive link, with one line: none listed yet (and What's New has no e-mail).

### group_emails.json — the committee's e-mails (/bulletin/#committee-emails)
Since round 64 (December 31, 2026; the owner: "similar to areas email on bulletin page, can you do commitee mails from
google groups?"): what the committee sends to its own Google Group — Along the Vines every month, the monthly digest,
news —, as the group's public page lists it. The group is `config/site.yml` → `links.google_group`, the one address the
pages link too; `sources.group_emails` has `read` (`false` stops the reading) and `show`. Read by
`scripts/sync/group_emails.py` — ONE request a run (no retry, 20 s, at most 5 MB, the committee bot's User-Agent,
robots.txt respected: it allows `/g/`), never a conversation itself, in the nightly full update and the midday and
evening refreshes (`run_all.REFRESH_ALSO`) and in the push run of a save that changed `links.google_group`,
`sources.group_emails.read` or the module — then `build_data.py` (`build_group_emails`; nothing is translated). The page
lists about 30 conversations, the newest activity first, the pinned ones above them. The raw file **accumulates**: an
e-mail older than the page's oldest one stays, up to 300 (`group_emails.KEEP_MAX`, the oldest dropped first and said in
`stats.warnings`).
```json
{ "updated": "2026-12-31T09:09:07Z", "fixture": false,
  "items": [                                  // newest first, by `sent`
    { "id": "gmail-group:grapevine_neta65/Xo3zhf5uirU",   // "gmail-group:" + the group + "/" + the conversation's id
                                              // (a Google Workspace group: "gmail-group:<domain>/<group>/…")
      "date": "2026-12-30",                   // the day it was sent, Central time
      "sent": "2026-12-30T19:59:20Z",         // the time, as the group's page gives it (UTC); null only after a hand edit
      "title": "Along the Vines: January 2027 Dates & Updates",   // the subject as written, spaces tidied
      "url": "https://groups.google.com/g/grapevine_neta65/c/Xo3zhf5uirU",
      "first_seen": "2026-12-31T09:09:07Z",
      "is_new": true } ] }                    // the Area's rule: sent today or in the 6 days before (Central)
```
* **Privacy** (the site's data is public): of a conversation only its id, subject and time are kept, and whether it is
  pinned is looked at — never the sender's name, picture or account, never the snippet, in no file, log line or error. An
  e-mail address written in a subject becomes "…".
* Raw items (kind `email`, source `committee`, lang `en`) carry `extra.sent` alone; `stats`: `listed` (conversations on
  the page this run), `new`, `deleted` (kept before, deleted in the group since), `kept`, `other_group` (only when there
  are any: e-mails of the group the settings named before), `warnings` (e-mails without a subject — left out —, the ones
  the cap left out, a page that was not newest first); `disabled: true` while `links.google_group` is `""` or `read` is
  `false` (nothing is read; the e-mails kept stay on the page).
* An e-mail already kept keeps its `date`, `sent` and `first_seen`: a reply moves the conversation's time in Google's list,
  never ours.
* **Deleted in the group = gone from the site**: a kept e-mail that a good page does not list although it reaches back to
  it — the page lists every conversation the group has, or its oldest ordinary row is not newer than the e-mail (a pinned
  post never counts for that; a page that is not newest first deletes nothing). One older than the page's oldest row
  stays, deleted in the group or not: the page no longer tells. When the group's address changed, the old group's e-mails
  go with the first good read of the new one.
* **Nothing is deleted** by a failed request, an answer that is not this group's page (a sign-in or consent page, a group
  closed to visitors, another group's list), a row in a form the module does not know, or a page whose data and whose
  visible rows do not name the same conversations (it says each twice, and both are read): the envelope says `ok: false`
  with the reason ("The committee's e-mails (Google Group)" on `/status/`) and keeps the last run's `stats`
  (`area_emails.carried_stats`). Nor by a good page that lists none while the site has some: `ok: false`, and the
  envelope's own field **`empty_since`** (when a read first said so) — a good read at least 12 hours later
  (`HOLD_CONFIRM_HOURS`) that still lists none removes them, one that lists some forgets it. A sudden drop from a list of
  10 or more is the mass-drop guard's (`held`, §1).
* Only a conversation of a Google Group is a link of an e-mail (`group_emails.email_url`) — the sync and `build_data` both
  check (a hand-edited raw file's other link is left out, and the build says so on `/status/`).
* Where it shows: `/bulletin/#committee-emails`, right above the Area's (`eleventy/filters/committee.js`
  `cmGroupEmails`: `show` before "Show all N"; the button to `/stay-updated/#group-email`, the card that says how to join;
  the link to the group); that card's *Past e-mails*, while there is one; one **What's New** entry each (§3, *is_new /
  What's New*), so the RSS feeds and the search page's "Just added" too. Not in the monthly digest's lists nor in the
  site search's index (the search has the section itself). Without the file the section still shows the button and the
  link, with one line: none listed yet. With no group address it shows only while e-mails are kept.

### booth.json — the booth display's Drive files (About page)
The files of the Drive panel folder's **booth** folder (any of these names: booth, mesa, kiosk / kiosko / kiosco,
display / pantalla, stand, exhibit / exhibición — `drive.CATEGORY_SYNONYMS`; "Booth photos" is the booth folder,
"photos/Booth at CityWide" an album) for the booth display that plays at the committee's table (/about/#booth).
Each sub-folder is a COLLECTION the player can switch off; a deeper sub-folder belongs to its top one.
`scripts/sync/drive.py` gives each file `category: "booth"` and reads its NAME into `extra.booth` with
`scripts/sync/booth_names.py` — `[order] [GV|LV|GVLV] [EN|ES|BI] Title (option) (option).ext`, e.g.
`GV EN Welcome to our table (first) (15s).png`; the convention and every option are in that module's header.
`build_data.py` (`build_booth`) writes this file and leaves the booth files out of **every other site file**:
`Ctx.items("drive")` skips them, so they are never in `drive.json` (the Documents page, the search, the digest), never a
bulletin post, a flyer's event or a series' flyer, never a photo album or a What's New entry. Only /status/
counts them, with the Drive source's other files (`sources[drive].count`; `counts.booth` = the files shown).
Nothing is translated: a title is the caption the committee wrote.

Raw item (`data/raw/drive.json`): the usual Drive `extra`, plus
```json
"booth": { "kind": "poster",              // photo | poster | video | audio | message | unsupported
           "pub": "gv",                   // gv | lv | both (the default)
           "langs": ["en"],               // [] = shown in every language mode · ["en", "es"] = bilingual
           "title": "Welcome to our table",   // "" for a camera name (IMG_1234, WhatsApp Image …, a bare number)
           "caption": true,               // false: "(no caption)", or no title
           "order": 2,                    // the leading "02 " (null without one)
           "seconds": 15,                 // photo / poster / message only, 3–120 (null: the player's default)
           "start": 5, "end": 105,        // a video / sound file's part to play, in seconds (null: its start / end)
           "muted": false,                // video / sound only
           "weight": 1,                   // 0.5 ("(rare)") or 1–5 ("(x3)")
           "first": false,
           "from": "2027-03-01", "until": null,   // days, inclusive, Central time
           "off": false,                  // "(off)" / "(draft)" or a name starting with "_" / "~": never shown
           "fit": "contain",              // cover (photo; a video asked "(photo)") · contain (poster, video) · null
           "collection": "main",          // a sub-folder: "spring-assembly-2027"
           "collection_label": "Booth folder",    // a sub-folder: its name, "Spring Assembly 2027"
           "text": null,                  // a message's text: ≤ 1200 characters, Markdown-light (**bold**, line
                                          // breaks, "- " bullets — every other mark taken out)
           "problem": null },             // why it can never be shown (English words; booth_names.PROBLEMS)
"modified": "2026-10-02"                  // when Drive last saw it changed: an exact time with GOOGLE_API_KEY,
                                          // else the day (null when the listing gave none)
```
A message (a .txt, .md, Google Doc or .docx) also has `body_md`: its text fetched and tidied exactly like a
bulletin post's (`drive.fill_booth_texts`: the same download, the same reuse while the file's `modified_text` is
unchanged, and the same per-run budget — `MAX_ANNOUNCEMENT_FETCHES`, shared with the bulletin, whose posts go
first). `text` is made from it (`booth_names.message_text`); a message whose name gives no language gets the
language(s) of its paragraphs (`drive.text_langs`). The envelope's `stats.booth_texts` (only when the folder holds
messages): `fetched`, `reused`, `failed`, `deferred`.

Site file:
```json
{ "updated": "2026-10-02T15:25:08Z",     // when the booth folder last changed — the newest first_seen / modified of
                                         // the files listed (not the run's time: the file, and the build's media
                                         // cache key, change only when the booth content does); null without files
  "fixture": false,
  "collections": [ { "id": "main", "label": "Booth folder", "count": 7 },          // the booth folder itself first,
                   { "id": "spring-assembly-2027", "label": "Spring Assembly 2027", "count": 3 } ],   // then by name
  "items": [ { "id": "drive:<fileId>", "file_id": "<fileId>", "name": "GV EN Welcome (first).png",
               "mime": "image/png", "size_bytes": 123456,          // null without GOOGLE_API_KEY
               "duration_sec": null,                               // a video's length in seconds, as Drive gives it
                                                                   // (GOOGLE_API_KEY runs only; else null)
               "modified": "2026-10-02", "title": "Welcome", "kind": "poster", "pub": "gv", "langs": ["en"],
               "caption": true, "order": null, "seconds": null, "start": null, "end": null, "muted": false,
               "weight": 1, "first": true, "from": null, "until": null, "fit": "contain", "collection": "main",
               "text": null,                                       // a message's text (above)
               "image_url": "https://lh3.googleusercontent.com/d/<id>=s1920",   // photo, poster (a document's first
               "thumb_url": "https://lh3.googleusercontent.com/d/<id>=w600",    // page), video (a frame); else null
               "download_url": "https://drive.usercontent.google.com/download?id=<id>&export=download&confirm=t",
                                                                   // null for a native Google file (Doc, Slides, Drawing)
               "view_url": "https://drive.google.com/file/d/<id>/view",
               "stamp": "3f9c1a0b2d" } ],        // short hash of id + modified + size (+ Drive's clock time while the
                                                 // change is under 24 hours old): changes with every new version,
                                                 // and only then — the next day (only the day listed, no clock
                                                 // time) the file keeps the stamp of its row in the last booth.json
                                                 // (same size, that row's day = the listed day or the day after;
                                                 // never an exact API time): the build names the media copy after
                                                 // it, and a new name means every booth device downloads it again
  "problems": [ { "file": "booth/notes.zip", "problem": "not a type the booth can show",
                  "problem_es": "no es un tipo de archivo que la pantalla de la mesa pueda mostrar",
                  "code": "unsupported" } ] }    // unsupported · video-type · audio-type · no-text · dates
```
* `items` order = the player's "In order" mode: the `first` files, then by `order` (files without one after them),
  then by name (numbers as numbers: "IMG_2" before "IMG_10").
* Left out: `off` files (not even as a problem), and a file whose `until` day has passed (Central time) — it can
  never show again, so the build does not copy it for offline use either.
* `problems`: the files that can never be shown — a type the booth cannot show (`unsupported`; a video or sound
  type browsers do not play: `video-type` / `audio-type`, saying what to do), a message without text (`no-text`:
  an empty file, or one whose text could not be read yet), a `from` day after its `until` day (`dates`) — sorted by
  `file` (the folders under the panel folder + the name); the same rule is `booth_names.problem_of`. The player's
  Items list shows them; drive.py names the files in one note of its `stats.warnings` ("booth folder: 3 file(s)
  the booth display cannot show — …"), which the Actions run summary lists under "Notes".
* Read by `src/_data/booth.js` (→ /about/booth.json) and `scripts/build/booth-media.mjs` (the offline copies of
  the pictures, videos and sound files, named after `stamp`), with `config/site.yml` → `booth:`.
* **The `media` collection** (the sub-folder `booth/Media/`, any capitals) and every row whose `file_id` is a
  `drive:` id of `config/site.yml` → `site:` → `media:` are **stream-only** (since November 2026): booth-media.mjs
  never downloads them (`.cache/booth-media/manifest.json` → `skipped[]` lists them with `code: "stream_only"`), and
  the show plays them in Google Drive's own player (`drive.google.com/file/d/<file_id>/preview`, once a visitor
  taps Play) while online, with site.media's words instead of `title` — never from `download_url`: Drive refuses
  to stream into another site's player. A video or sound row with no saved copy for another reason (too big, over
  the folder's limit, a failed download, `booth.offline_media` off) plays the same way — no longer left out —, a
  started player holding its slide for the file's length (site.media's `seconds`, else `duration_sec`, else the
  booth's longest-clip setting; the file name's end mark, "(0-16)", cuts it).
* Without data the file is `{ "updated": null, "fixture": false, "collections": [], "items": [], "problems": [] }`.
* The Photos page's pictures reach the booth display from `drive.json`, never from this file (next section).

### /about/booth.json — the booth display's show (a site output, not a data file)
Built with every deploy by `src/pages/booth-json.11ty.js` (`eleventy/filters/booth.js` `boothShow`) from the `booth`
global (`content/booth/booth.csv`, the booth folder's `booth.json` above, `config/site.yml` → `booth:`) and the site
files; the player on `/about/` fetches it, again every 30 minutes while it plays online. Its top level and every
item field are listed at the top of `src/assets/js/booth-core.js` ("THE SHOW"). Not linked, not in the collections,
the sitemap or the search. Since November 2026:

* Every item's `media` block has `captions` (`[]` but for a video with caption files of the site:
  `[{ "lang", "label", "src" }]` under the base path — the screen shows the slide language's while its Captions
  setting is on). Since November 29, 2026 a Drive video or sound file the booth has no copy of — the booth folder's
  Media files, its own videos and sound files while `booth.offline_media` is off, the About videos with a Drive copy
  and a CSV row playing the YouTube copy of one of them — plays in **Google Drive's own player**: `media.kind`
  `"video"` / `"audio"`, `src` null (Drive refuses to stream into another site's player), two keys of its own —
  `embed` (`https://drive.google.com/file/d/<id>/preview`) and `seconds` (its length from `config/site.yml` →
  `site:` → `media:`, else the booth folder row's `duration_sec`, else null) —, `captions` `[]`, `local` false, `online` true, the site's own picture (`poster`;
  Google's still of a folder video) and `w` / `h` from `site.media`. The screen shows the picture and Play and puts
  the player in only at a tap (booth-core.js `isPlayer`, `playerHold`). One item per file (the folder's wins over the
  CSV row and the About video; eleventy/filters/booth.js `boothShow`). A saved copy (`booth.offline_media: true`)
  keeps `src` `/…/about/booth/media/<file>` and `local` true, without `embed`.

* `defaults` is `{ "event": { "en", "es" }, "lang", "sound", "galleryEvery" }`. `galleryEvery` is a whole number
  from 4 to 30, from `booth.defaults.photo_every` (8 when it is missing; a value that cannot be read gives 8 and a
  line in `problems`): the player's "A picture from the Photos page every … slides". The player gives these
  pictures a turn of their own every `galleryEvery` slides (booth-core.js, "THE ORDER").
* The Photos page's pictures are live items in five channels, after the other live channels in `channels`. They
  are the albums `/photos/` shows (committee.js `photoAlbums` on `drive.json`, category `photos`), pictures only
  (never a video), never an album that `booth.photos.leave_out` names ("To Organize"; Drive folder names, capitals
  ignored). A name in `booth.photos` takes the folders inside that album too (`inAlbums`: "Historical Archive" also
  covers "Historical Archive / 1960", the folders below `photos/` joined with " / " as the sync names them; not
  "Historical Archives"):

| `channel` | album | `type` · `media.fit` · picture | `pub` | caption (`en.title` / `es.title`) | `en.credit` / `es.credit` |
|---|---|---|---|---|---|
| `gallery-ours` | every album not named below (the committee's own) | `photo` · `cover` · `=s1920` | both | the album's name ("2026 Displays"); its Drive folder's name in a language where one of its pictures was machine-translated | null — but `committee.photos.hero_credit` for a picture whose own file name or Drive title says GV, Grapevine, LV, La Viña, cover(s) or portada(s) as a whole word (`MAG_WORDS`: `1965-06-Gv-00-Cover.jpg`; never "Recovery Walk", never the album's name alone), or whose name holds, anywhere in it between non-digits, an issue written the archive's way, its year and month with a day of 00 (`1965-10-00-I-Am-Responsible.jpg`, `Scan of 1947-11-00.jpg`; never a real day, "2026-11-08 Service Day.jpg", nor a longer number, `IMG_20261000_183316.jpg`); for a phone or camera name (`extra.generic_name`: the sync's title is then the album's name and a number, "Grapevine History #1") the file name only |
| `gallery-gv` | a Grapevine covers album (`extra.cover.pub` "gv") | `poster` · `contain` · `=s1600` | gv | the cover's title by rule: "Grapevine — March 2026" / "Grapevine — Marzo 2026" | `committee.photos.hero_credit`, word for word |
| `gallery-lv` | a La Viña covers album | `poster` · `contain` · `=s1600` | lv | "La Viña — November–December 2025" / "La Viña — Noviembre–Diciembre 2025" | `committee.photos.hero_credit` |
| `gallery-world` | `booth.photos.world` ("International-Equivalent") | `poster` · `contain` · `=s1600` | both | from the file name, `Country_Magazine_Date`: "Partage · Belgium · August 1992" / "Partage · Bélgica · agosto de 1992" | "Cover of an AA magazine from another country. © its publisher." / "Portada de una revista de AA de otro país. © de su editor." |
| `gallery-archive` | `booth.photos.archive` ("Historical Archive") | `poster` · `contain` · `=s1600` | gv | from a name that starts with its issue (`1948-04-…`): "Grapevine · April 1948" / "Grapevine · Abril 1948" | `committee.photos.hero_credit` |

* Every one has `id` `"live:gallery:<file_id>"`, `source` and `collection` `"live"`, `langs` `[]` (shown in every
  language mode), `tags` `[]`, `weight` 1, `seconds` null, `first` false, `media` `{ "kind": "image", "src":
  "https://lh3.googleusercontent.com/d/<file_id>=s1920" (=s1600 for a poster), "fit", "local": false, … }` and
  `online: true`: Google's copy, never saved for offline. `qr` and `url` are the group's place on `/photos/`, `qr_es`
  on `/es/photos/`: `#album-2026-displays` (the album's anchor), `#covers-gv`, `#covers-lv`,
  `#album-international-equivalent`, `#album-historical-archive` — ten codes in `qr` for them all. A caption the name
  cannot give is the picture's Drive title, in both languages (never a machine-made Spanish title). A picture whose
  caption, Drive title or file name says a word the booth never shows is left out, with a line in `problems`
  ("Photos page: <album>/<file name>: left out of the booth: it says “…”"). A `booth.photos.world` or `archive`
  name that no album has gives a line too (`where` "config/site.yml booth.photos.archive": "no album of the Photos
  page is called "…": check the Drive folder's name"); never a `leave_out` name, nor when `drive.json` has no folder
  album at all (a failed sync, a preview). The build's log names them too, with the other live items' lines
  (`[booth] N problem(s) of the day's live items — …`, `logProblems`).
* **A day's share.** Each group holds `booth.photos.per_day` (20) of its pictures: its pictures are put in a stable
  order (the sha1 of their ids) and day n (Central time, counted from 1970-01-01) takes the n-th block of 20,
  wrapping, so every picture comes round; a group with no more than 20 holds them all. The day's pictures keep the
  `/photos/` order. So `version` changes every day, and a running booth takes the new show at its next refresh.
* **Today** (November 17, 2026, a build under `/aagrapevine/` as the Code check makes it): 399 items, 92 of them
  these pictures (`gallery-ours` 20 of 67, `gallery-gv` 20 of 969, `gallery-lv` 20 of 61, `gallery-world` 20 of 30,
  `gallery-archive` all 12), 65 QR codes, 726,698 bytes (about 102 KB compressed) — without them 307 items and
  558,489 bytes.

### status.json
```json
{
  "generated": "2026-09-23T10:40:00Z", "updated": "…", "fixture": false,
  "sources": [
    { "source": "youtube", "label": "YouTube videos", "label_es": "Videos de YouTube",
      "ok": true,            // true = last run fine · false = last run failed (older data kept) · null = never ran
      "updated": "…",        // last SUCCESSFUL run
      "attempted": "…",      // last run, successful or not
      "count": 528, "new_7d": 3, "error": null, "stats": { /* the module's own counters */ },
      "changes": { "added": 3, "removed": 0, "held": 0 },   // the raw envelope's (§1); null when none
      "held": null }       // the raw envelope's hold without its ids (§1): /status/ "On hold"; null when none
  ],
  "scheduled": [            // bulletin posts whose `publish` day is still to come (build_announcements): soonest
                            // first, at most 20 — not on the site yet; listed in the Actions run summary
    { "publish": "2027-02-01", "title": "Spring Assembly sign-ups", "source": "committee",   // or "drive"
      "file": "content/bulletin/spring.md" } ],            // a Drive post: its file name
  "quote_days": {           // when each of the last 7 mornings' daily quotes came in (quote.py history `seen`)
    "goal": "05:30",        // config site.morning_goal (missing / unreadable → "05:30"), Central time
    "days": [ { "day": "2026-09-29",                  // newest first
                "goal_at": "2026-09-29T10:30:00Z",    // that day's goal as an instant (10:30Z on a CDT day, 11:30Z on CST)
                "gv": "2026-09-29T09:31:00Z",         // when Grapevine's quote of that day was first read (null: not in)
                "lv": null } ] },
  "full_update": "2026-09-28T18:17:20Z",   // when the last FULL daily update ran: the newest `attempted` of the
                                           // sources only it reads (run_all.FULL_ONLY); null when none ran.
                                           // A quick or morning run keeps the last build's value (below)
  "morning_alarm_since": null,             // since November 2026: when a build first saw config
                                           // site.morning_alarm on (kept while it stays on; null while it is
                                           // off) — the issue about missed mornings counts only the mornings
                                           // after it (scripts/ops/report_issues.py mornings)
  "covers_watch": {         // since round 49: each recent magazine issue against the committee's Drive covers
                            // archive and the site's own cover (scripts/sync/cover_watch.py; null when it cannot be
                            // judged — below). Read by scripts/ops/run_summary.py → the issue "A magazine cover is missing"
    "drive_complete": true,                       // this Drive read saw the whole tree (below)
    "drive_attempted": "2026-12-13T08:30:07Z",    // data/raw/drive.json `attempted` (else `updated`), with this run's
    "articles_attempted": "2026-12-12T23:17:14Z", //   times (= sources[].attempted); data/raw/articles.json's likewise
    "unrecognized": 0,                            // drive stats.covers_unrecognized: cover files whose name cannot be read
    "issues": [ {
      "id": "gv:2027-01", "pub": "gv", "key": "2027-01",   // La Viña: the issue's FIRST (odd) month
      "magazine": "Grapevine",                            // or "La Viña"
      "label": "January 2027", "label_es": "Enero 2027",  // La Viña "January–February 2027" / "Enero–Febrero 2027"
      "drive": "missing",            // "found": a live Drive cover item of this magazine and key exists
      "ready": true,                 // missing long enough to tell a person (below); always false when found
      "file": "GV_2027-01_January.jpg",                          // drive.cover_file_name: the exact name to save
      "folder": "2027-2028_Panel77_GVLV/photos/AAGrapevine_covers/2027",   // the year folder, as Drive shows it
      "folder_url": "https://drive.google.com/drive/folders/<id>",       // that year folder when a cover already sits
                                     // in it, else the magazine's covers folder; "" when neither is known
      "year_folder": false,          // false: no cover sits in a folder of that year yet — make one named just "2027"
      "picture": "",                 // `issues` cover_src: the publisher's full-size picture, once the cover step has
                                     // read it from the letter ("https://www.aagrapevine.org/sites/default/files/
                                     // 2026-12/GV%20JANUARY%2027.jpg"); "" until then
      "picture_size": null,          // `issues` cover_size ([2000, 2857]), or null
      "letter": "https://www.aagrapevine.org/magazine/2027/jan/letter-editor",   // the editor's letter record ("" none)
      "online": "2026-12-07T20:57:39Z",        // the earliest first_seen of the issue's live stories
      "letter_seen": "2026-12-08T19:43:29Z",   // the letter record's first_seen (null: no letter known)
      "site_cover": false,           // an `issues` entry of it has a cover: the site shows the real cover
      "site_gap": true,              // the site could not read the newest issue's cover for a while (below)
      "site_reason": "no-portrait" } ] },      // why: "no-portrait" (a letter, no cover from it) · "no-letter" · ""
  "crawl": { "known_pages": 3162, "crawled_pages": 52, "never_crawled": 3110, "never_crawled_events": 2939,
             "queue_remaining": 3110, "est_days_to_full": 9.6, "last_run_pages": 0, "page_errors": 0, "new": 0,
             "pdfs": 92,               // the official documents' entries (curated: official, each once) — as sources[pdfs].count (its new_7d counts the same entries)
             "pdfs_gone": 0, "pdfs_with_details": 14,
             "pdfs_with_thumbs": 92,   // official document entries with a first-page preview
             "updated": "…", "attempted": "…" },   // the crawler's page counters: for the run summary / maintainers
  "translations": { "cached": 1620, "engine": "argos1.0-ct2/v6", "model_enabled": true,
                    "translated_this_run": 0, "from_cache": 1620, "pending": 0, "rejected_by_guard": 0,
                    "seconds": 0.1, "model_seconds": 0.0, "texts_per_second": null, "glossary_entries": 162,
                    "problems": [] },   // since October 2026: an unreadable cache.json moved aside
                                        // (cache.json.bad-<UTC time>), a model that could not be installed (a
                                        // failed download, a SHA-256 that does not match) — also added to
                                        // problems.translations; /status/ shows a calm line + the text; the
                                        // run summary lists them under "Translation problems"
                    // "file_notes": [] — since round 39: lines of glossary.yml / overrides.yml left out, in the
                    // wrong form (the rest of the file still works): "data/translations/glossary.yml: terms:
                    // entry “sponsor” has no es text — left out"; also in problems.translations (a Settings
                    // problem); /status/ shows a calm line + the text
                    // "kept_original": [{"text", "from", "to", "since", "line"}] — since round 39: up to 20 texts
                    // this build used whose translation kept their original words (cache.json "k": the guard
                    // refused the model's version, or the model gave the text back unchanged — tried again after 7
                    // days, at most 20 a run); `line` is ready for overrides.yml ("<text>": { en: "" }); /status/
                    // lists them; "kept_retried" in the translator's stats counts this run's tries
  "counts": { "videos": 528, "episodes": 295, "…": 0, "whatsnew": 150 },
  "spotlight": { "today": "2026-09-23", "home_days": 60, "list_days": [60, 90],
                 "counts": { "60": { "neta65": 2, "texas": 8, "all": 100 }, "90": { … } }, "items": 156 },
  "writers_archive": {      // the Texas writers archive (writers_archive.json): the files in use (as there) and how
                            // the list was made
    "files": { "gv": { "name": "aagrapevine_archive_2026-10-04.csv", "name_date": "2026-10-04", "rows": 35942,
                       "texas_rows": 819, "imported_at": "…" }, "lv": { … } },
    "items": 1261, "neta65": 376, "texas": 1261,          // texas includes neta65
    "csv_only": 1245, "capture_only": 0, "both": 16 },
  "reminders": [            // dated settings that run out soon (or did) — for the Actions run summary; [] when none
    { "id": "carry-tips", "file": "config/carry.yml", "due": "2028-01",
      "message": "config/carry.yml has monthly tips only through 2027-12; the /monthly/ pages look 12 months ahead — add tips for the next months." } ],
  "problems": { },         // raw files that were missing/unreadable ("missing" = module never ran; "missing:
                           // data/raw/x.json (the last build had N item(s))" = gone while the site keeps its items, §1;
                           // "unreadable: <reason>"), and settings
                           // build_data could not use: "meeting" (also a skip_dates value that is not a meeting
                           // day, a guest speaker left out or without a topic, a speaker_until or flyer_match
                           // that cannot be used: build_data.meeting_notes), "recurring_events", "ics_feeds",
                           // "price_changes" (text says what); and
                           // "content_events": slips in content/events files that were worked around (a
                           // `location_es` still saying "Lugar por anunciarse" next to a real `location` …);
                           // "translations": data/translations/glossary.yml or overrides.yml could not be read
                           // (a YAML typo — since round 39 also a whole file or section in the wrong form, such
                           // as `keep: Grapevine`) — the cache is used as it is, and new texts stay in their
                           // original language until the file is fixed; one line in the wrong form left out
                           // (also translations.file_notes, shown on /status/); also the translation memory or a model (above);
                           // "site_files" (since round 39): the site files whose builder failed — the last
                           // build's file is kept and its source's row is failed (§1 "A site file whose builder
                           // fails")
                           // "items" (since round 39): raw items and events build_data left out because they are
                           // not in a form it can read — a data/raw item whose `extra` is not a mapping, an event
                           // a step failed on (Ctx.note_item; each source's are also its row's stats.warnings, the
                           // notes /status/ shows) — the run summary's "Items left out"; "timezone": config
                           // site.timezone is not a time zone — Central time is used (a Settings problem)
  "feeds": [               // the optional outside calendars (config sources.ics_feeds) — NOT content sources:
    { "key": "neta-65-workshops", "url": "https://neta65.org/events/category/workshop/list/?ical=1",
      "label": "NETA 65 workshops", "label_es": "Talleres de NETA 65",
      "category": "neta65", "group": "neta",       // where its events show on /events/ (neta | calendar)
      "state": "paused",       // ok · blocked (the site's bot protection: HTTP 401/403/429, Cloudflare check, HTTP 202 / Amazon WAF) ·
                               // error (no answer, 404/500, not a calendar file) · never (not asked yet) ·
                               // paused (since November 2026: config marks the feed `paused:` and it did not
                               // answer with a calendar — known, on purpose; asked once a week; /status/ shows
                               // it with the blocked state's words, eleventy/filters/community.js)
      "paused": "the site blocks automated readers (Cloudflare's bot check)",
                               // config `paused:` (the reason; true = "the site blocks automated readers"),
                               // null when not paused — kept with state "ok" too (it works again: the run
                               // summary then says to delete the paused: line)
      "http_status": 403,      // since October 2026 the message is plain ("asked for fewer requests (HTTP 429)",
                               // "refused the request (HTTP 401/403), as its bot protection does" are the others):
      "error": "neta65.org answered with a bot check (HTTP 403) — nothing is wrong on our side; the last good copy is kept",
                               // (… "; there is no good copy of it yet" when none was ever read)
      "last_success": null,    // when a calendar file was last read (its copy is used while the feed fails)
      "last_attempt": "…",     // the last request (at most once a day, whether it worked or not; once a
                               // week for a paused feed that does not answer with a calendar)
      "checked_this_run": true, "from_copy": false,
      "events_count": 0,       // events the feed gave this run (from the copy when it failed)
      "duplicates": 0,         // of those, already on the calendar (content/events, a flyer, the committee
                               // meeting, a recurring_events date) — shown once
      "notes": [] }            // for the chair: what the feed says that a content/events file does not
                               // (its event page on another date, another start time, a venue the file
                               // still calls "to be announced") — listed in the Actions run summary
  ]
}
```
`reminders` (build_data `reminders`, checked against the site's calendar day, Central; English, for whoever keeps
the settings; each check reads its own file and a file that cannot be read is skipped, never a failed build):
`carry-tips` — config/carry.yml has monthly `tips` only through a month before this month + 12 (the /monthly/ pages
look that far ahead; `due` = the first month without tips); `orientation-panel` — the panel of
config/orientation.yml (`starts` + 24 months, or its `ends`) has ended; `skip-dates:<key>` — the last `skip_dates`
day of a config/site.yml `recurring_events` entry is within 90 days or past; `events-until` — config/site.yml
`events_until` (the last day the monthly dates are listed) is within 90 days or past ("config/site.yml events_until
is 2028-12-31 — the Events page and the calendar files list our monthly dates through that month, then only 12
months ahead: set the next panel's last day (events_until: \"2030-12-31\")."; the suggested day is 24 months later,
`PANEL_MONTHS`); `neta65-assemblies` — the last
content/events file whose title, `title_es`, `kind` or `tags` say "assembly" / "asamblea" starts within 60 days or
is past; `price-change:<key>` — a config/site.yml `price_changes` block whose `notice_until` has passed may be
removed (once the stores show the new prices; since round 62 not while a form or catalog from before it is still
listed); `speaker:<YYYY-MM-DD>` — a guest speaker of config/site.yml
`meeting: speakers:` within the next 45 days (`meeting.SPEAKER_CONFIRM_DAYS`) who is not `confirmed: true` yet
("config/site.yml meeting: the guest speaker for 2027-02-17 (…) is not confirmed yet — once they say yes, set
confirmed: true (or change the speaker)."; the site shows every speaker and never says which are confirmed).
`due` = the date the reminder is about ("YYYY-MM-DD", or "YYYY-MM").
`counts` also has `writers_archive` (the stories of writers_archive.json).
Since October 2026 `/status/` also shows each source's `stats.warnings` (any state) in a folded *Notes from the last
update (n) — for the site maintainer* box, as raw English text (on `/es/status/` its caption says so). Drive's
`stats` there count what is not published instead of naming it: `loose_skipped`, `unreadable_folders`,
`depth_limited`, `unconfirmed_folders` are numbers, `skipped_panels` a list of panel numbers; since October 2026 the
run's log counts them too and names no file or folder that is not published (an unreadable folder by the folder
above it and its Drive address, a failed file by its folder and file id). There is no reminder for the Tracker's
service panels (the `expenses-panel` one is gone since October 2026): the Tracker works them out itself
(`servicePanels` in `src/assets/js/expenses-core.js`), and `panels:` in `config/expenses.yml` only overrides one.
`updated` of `announcements.json`, `events.json`, `whatsnew.json`, `spotlight.json` and `writers_archive.json` (and
of `shop`, `meetings`, `audio_project`, `quote` before their source first worked) means "when this file's content
last changed" since October 2026 (`build_data.stamped`): a build that changes nothing else in it keeps the last
build's value. `status.json` `generated` / `updated` still mark every build, so a data commit still happens every
run.
`feeds` is kept apart from `sources` on purpose: the /status/ page explains each feed in plain words
("Other calendars we read"), and the Actions run summary lists them as information only, so a feed that
a site's bot protection blocks never counts as failed and never opens the "A content source has stopped
updating" issue.
`pending` > 0 means the translation time budget ran out; the rest is translated on the next run.
`rejected_by_guard` counts sentences whose machine translation was refused (repeated words,
more than 2.5× longer, changed numbers, HTML entities) — those keep their original text.

`quote_days` is shown on /status/ (eleventy/filters/freshness.js `fsQuoteMornings`: the line under "Daily
quote" — naming the magazine whose quote has not come in yet, when only one has — and the last 7 mornings in
the technical details). "Came in" is when the update first READ the quote, not the deploy time; the Morning
check's run summary has that. Days before the first recorded `seen` are left out (the list fills up over its
first week), and so is a day whose quote is in the history without a time (an entry written before the times
were kept): /status/ never shows an invented time. `full_update` goes into /build.json `full` (below). Only a
full update moves it: in quick and morning runs `run_all` calls `build_data --keep-full-update`, which keeps the
value of the `status.json` it replaces (`kept_full_update`; a first build or an unreadable file → the computed
value). A push may also run a source only the full update reads (`run_all --quick --also …`: its own input
changed), and that source's fresh `attempted` must not make the Morning check believe the full update ran.

`covers_watch` (round 49; build_data `covers_watch` → `scripts/sync/cover_watch.py` `watch`, which makes no request
and reads no file). Why: the committee's Drive covers archive (*Magazine covers* in §2) can only be filled by a
person, and a new issue whose cover the site could not read showed the drawn placeholder on /read/ with nobody told
(Grapevine's January 2027, December 2026). No page shows it: the run summary and the GitHub issue "A magazine cover
is missing" do.
- **null** when it cannot be judged: data/raw/drive.json or data/raw/articles.json is missing, unreadable or was
  never written (an empty Drive list would call every cover missing, an empty articles list would close a true
  issue), no magazine has a live cover in Drive, or the watch itself failed (a warning in the build's log). An
  articles update that failed (`ok: false`) still counts: its items are kept, and a La Viña archive error must not
  hide a Grapevine cover.
- **Watched magazines:** only one with at least one live cover in Drive (a magazine with none is not being
  collected). **Expected issues:** the issue keys of the live magazine stories (kind `article`, `extra.publication`
  gv / lv, `extra.issue_key`) and of the articles envelope's `issues` entries (hub and archive-only), La Viña's taken
  to the issue's first month. **Window:** from `WINDOW_MONTHS` = 12 months before this month (Central) to
  `AHEAD_MONTHS` = 4 months after it — the back catalogue's known gaps (Grapevine September 1948, La Viña's 2016,
  2017 and 2023 issues) are never expected. One row per issue in the window, newest key first, Grapevine before La
  Viña on the same key, at most `MAX_ROWS` = 16.
- `drive_complete`: the Drive envelope's `ok` is true, `stats.truncated` is not set and `stats.unreadable_folders`
  and `stats.unconfirmed_folders` are 0 — only a read that saw the whole tree can say a cover is NOT there (one saved
  into a folder it did not reach would look missing). The issue trusts a "missing" only from such a read made by
  the same run (run_summary's `checked`, below).
- `ready`: missing long enough to tell a person — the editor's letter (the page that shows the cover) first seen
  `SETTLE_HOURS` = 24 hours ago or more, or, with no letter known, the issue's month has begun and its first story
  was first seen 24 hours ago or more (Grapevine put January 2027's letter up about 23 hours after its first
  stories). When several letter records exist, the first one seen counts.
- `folder` / `folder_url` / `year_folder`: from the magazine's newest cover that sits in a covers folder — the panel
  folder's Drive name (left out when unknown), its path down to the covers folder, then the key's year; with no
  cover in a covers folder, `photos/AAGrapevine_covers/<year>` or `photos/AALavina_covers/<year>` (after the panel
  folder's name when known) and no link.
  `year_folder` is true only when a cover already sits in a folder named that year.
- `site_gap`: only the magazine's NEWEST issue (the highest key among its stories and `issues` entries — the one
  /read/ and Home show as current) with no cover on the site, only one that HAS an `issues` entry (a hub's, or
  an archive-only one: the issues the articles update reads letters for — an issue the update never tried is no gap),
  and only on proof. `site_reason` "no-portrait": its letter is known, and the articles update ASKED it after
  `SITE_GRACE_HOURS` = 48 hours since the letter was first seen (the entry's `cover_checked` — stamped at every try,
  the last one kept when the seven tries run out) and got no portrait picture; "no-letter": no editor's letter is
  known although the issue's month has begun, `NO_LETTER_HOURS` = 72 hours have passed since its first story and
  the update has run since (`articles_attempted` later than that: the magazine may have renamed the letter).
- Who reads it: `scripts/ops/run_summary.py` (the run summary's **Magazine covers** block and the job output
  `health` → `covers`: `{checked, unrecognized, issues}` — the rows as they are —, only when THIS run rebuilt
  status.json, its `generated` not older than the run's start; `checked` = `drive_complete` and a `drive_attempted`
  not older than the run's start: this run read Drive in full), then `scripts/ops/report_issues.py covers` (the
  issue; docs/OPERATIONS.md → *Report*).

### /build.json — a note about the build (a site output, not a data file)
Written by `src/pages/build-info.11ty.js` with every build; read only by the Morning check
(`.github/workflows/morning.yml` first job, and `scripts/ops/morning_check.py`):
```json
{ "v": 1, "built": "2026-09-29T09:33:41Z",   // the build's time (UTC; the footer's "Last updated")
  "day": "2026-09-29",                       // that time's day in site.timezone (Central)
  "tz": "America/Chicago",
  "quotes": { "gv": "2026-09-29", "lv": "2026-09-29" },   // the day of each quote in data/site/quote.json
  "data": "2026-09-29T09:33:10Z",            // status.json `generated` (when build_data last ran), or null
  "full": "2026-09-28T18:17:20Z",            // status.json `full_update` (when the last full update ran), or null
  "run": "36480000000",                      // GITHUB_RUN_ID of the run that built it ("" locally)
  "version": "c3f09a1b2d", "commit": "9b44e62" }          // src/_data/build.js
```
"Today's update is on the site" = `day` and both `quotes` are today (Central). The full daily update is due
when `full` is before midnight on the 1st of the month (Central) or more than 30 hours old; the Morning check
then starts one. Not linked, and not in the collections, sitemap or search. Nothing in it is new (/status/
shows the same facts). update.yml warns and check.yml fails when it is missing.

### /lastmod.json — the sitemap's dates (a site output, not a data file)
Written by `eleventy/lastmod.js` after the pages, **only in Website update's builds** (`LASTMOD=1`; the Code
check, the tests, `npm start` and `ONLY=` builds never write it). The next Website update reads the copy of the
last site published from GitHub's Actions cache: the build job hands `_site/lastmod.json` to the publish job (the
artifact `lastmod-store`, 1 day), which keeps it in the cache (key `lastmod-v1-<run id>-<attempt>`) only after a
successful deploy; the next build restores the newest one into `.cache/lastmod/` and reads it as `LASTMOD_STORE`.
So a build that is never published moves nothing on, and nothing is committed. It is not read back from the live
site first: GitHub Pages' cache serves a file — and a 404 — for a while after a deploy whatever the `?t=` query,
so a build could compare with an old copy. The live file (`<site>/lastmod.json?t=…`, 10 s per try, 2 more tries)
is still published, and is read only when the cache has none (the first time, or after 7 days without a run, when
GitHub drops an unused cache). One page per line (since October 2026):
```json
{"v":1,"version":"c3f09a1b2d","built":"2026-10-14T08:33:05Z","pages":{
"/":{"h":"3f1c0a9d2b7e4c51","d":"2026-10-14T08:33:05Z"},
"/about/":{"h":"9a0e…","d":"2026-10-02T11:05:40Z"}
}}
```
`v` 1 (another value, bad JSON or no `pages` = unreadable); `version` = `build.version` (the code fingerprint: a
change of it allows many new dates without the "more than 30" warning); `built` = this build's time; `pages` =
every page the sitemap lists, by its path under the site: `h` its fingerprint (sha256 of its `<title>`, its meta
description and what its `<main>` says — text, link and picture addresses, alt / title / aria-label / datetime
values, script data — without the `data-lastmod="skip"` parts and the `?v=` code fingerprints; 16 hex characters),
`d` the time its content last changed (W3C, UTC, to the second) = its `<lastmod>` in `/sitemap.xml`. Same `h` as
the last publish's file → the old `d`; changed or new → `built`. None published yet (404) → every page gets
`built` once (that first publish also brought every page its structured data). An unreadable one (no answer, an
error, not this format) → **no** page gets a date, no page goes to IndexNow and no new file is written (nothing
is handed over or kept), so the next run compares with the last good one again. When something fails after the
last publish's file was read, the build publishes it again unchanged (and the sitemap has no `<lastmod>` that
time); it is written last. Not linked, not in the collections, the sitemap, the search or the service worker.
The run's list for IndexNow (`LASTMOD_CHANGED`, never published; its `"from"` says where the last publish's file
came from: `"store"`, the Actions cache, or `"live"`) is described at the top of `eleventy/lastmod.js`.
The marks: `data-lastmod="skip"` leaves an element out with everything in it; `data-lastmod="skip:a,b"` keeps the
element but leaves out its attributes `a`, `b` — on a `<script>` that holds JSON, its top-level members `a`, `b`
(how-to/pages-and-code.md lists every mark). Added in October 2026 with the features that carry a day of their own:
the Area report's `<script id="rp-area">` on `/monthly/` (`skip:today,min,max` — the build's day and the first and
last day it covers move daily; its events, meetings and writers still count), the story recorder's
`<script id="rec-config">` on `/contribute/` (`skip:diag` — the code version the device check reports changes with
every deploy; the topic list carries no day count), the question-of-the-day card on About and `/gvr/` (`skip`: its
questions move with the clock) and the "Prices as of <day>" lines of `/shop/`'s "What it would cost" card and its
sheet (`skip`).

### The monthly toolkit (`/monthly/`) — no data file of its own
`eleventy/filters/monthly.js` builds one model per month at build time (America/Chicago): this month + the
next 12 (`monthlyPages` → `/monthly/YYYY-MM/` × en/es; `mpMonths` / `mpMonth` filters) from `db.editorial`
(themes, both magazines' story deadlines, both magazines' suggested topics — 3 of each a month), `db.articles` (`issues` and the stories themselves),
`config/carry.yml` (the 10 ways, the "put it to work" tips), `db.events` (+ the committee meeting from
`site.meeting` and recurring dates from `site.recurring_events` for months past `events.json`), `db.weekly_open`
and `db.shop.botm`. The hub (`/monthly/`) is the canonical home of the 10 ways; each month page of that month's
toolkit and poster (PNG 1080 × 1350, share, print on one Letter page). The 12 months before this one
(`PAST_MONTHS`) keep small redirect pages to `/monthly/` (`monthlyPastPages`, `src/pages/monthly-past.njk`), so a
printed poster's QR code never lands on a 404. `MONTHLY_NOW=2026-12-15` (or an instant, `2026-10-22T06:00:00Z`)
fixes "now" for testing; since October 2026 it also moves the committee meeting dates in the month calendar files
(`/monthly/YYYY-MM/…ics`: `committee.js` `meetingDates(cfg, back, ahead, now)`, the months counted in Central time,
as `meeting.py` `upcoming_rule_dates` does — before, a preview far from today dropped the meeting from those files).
The presentation decks' meeting rows (`presentations.js` `meetingInfo`) still use the real clock. A month page built
with `POSTER_SHARE=1` (Website update) names `share.png?v=<8 hex>` beside it as its `og:image` / `twitter:image`
(1200 × 630, alt "The {month} poster of the Grapevine & La Viña committee, NETA 65 — Carry the message", i18n
`monthly.share_alt`); the version is a hash of the poster's HTML and the code version (`shareVersioned`), and
`scripts/ops/poster_share.py` makes the picture. Without the flag the page keeps the committee's card.

* **The plan and what is live now.** Every month page shows that month's plan (the poster, the issues' themes,
  the tips, deadlines, dates, weekly open meetings, Book of the Month) and the same month as a message for a group
  chat or an e-mail; the current month's page and the hub's "This month" card also show what is live now. The
  Monthly digest (below) recaps LAST month; everything current lives here — as a link when another page is its one
  home (the Google Meet link on `/meetings/#committee-meeting`, prices on `/shop/`, how to send a story on
  `/contribute/`, the quote on the home page). An issue's highlight stories are the digest's; the toolkit shows
  the themes and the story counts and links to `/read/`.
* **Every week** (`mpMonth(...).weekly`, the weekly open meetings — La Viña's from its first date): each row says
  when the meeting is in the other language — `langNote` "(en inglés)" after Grapevine's on `/es/`, "(in Spanish)"
  after La Viña's in English unless its title already says so (`committee.js` `SAYS_LANG`) — and keeps an English
  title's `lang` on `/es/` (`titleLang`). The page's card, the poster (and its height estimate), the message and the
  district report's weekly section print it.
* **Dates** (`mpMonth(...).dates`): every event in `events.json` that is not `gone` and overlaps the month —
  content/events, dated Drive flyers and the outside calendars (the NETA 65 workshop feed: source `calendar`) —,
  the month's committee meeting (its record, else the `site.meeting` rule) and the recurring series. Each row has
  `overAt` (an ISO instant: a timed event's end — without one, one hour after it starts —, an all-day or date-only
  event's midnight Central after its last day), `past` (`overAt` ≤ now), `href` (`/meetings/#committee-meeting` for
  the committee, else the event's own page or `/events/`), `external` and `category`. Deadlines and Book of the
  Month offers have an `overAt` too (midnight Central after their day). The browser marks a date "Over" when its
  `overAt` passes (`src/assets/js/monthly.js`, `data-mp-over`).
* **The issues' names** (`issueTheme(db, pub, key, lang)`): the theme the issue itself carries (`issues[]`:
  `i18n.theme`, else `theme`); else the theme its stories carry (the first story's `i18n.issue_theme` /
  `extra.issue_theme` — so a month keeps its theme after `issues[]` has moved on to the next issue); else the
  magazine's own call for stories in `db.editorial` for that `issue_key` (Grapevine's editorial calendar, La Viña's
  yearly themes). La Viña's bimonthly issue of a month (`lv`: `{ key, theme, themeLang, label, url, cover }`) is the
  `issues[]` entry whose key is the month or the one before, else — once `issues[]` has moved on — the issue its
  stories belong to (official page from `extra.issue_url`, no cover), else — an issue not out yet — the one La Viña's
  yearly themes name for those keys (no page, no cover); its `label` is the site's one name for a La Viña issue, from
  its key (read.js `issueName`: "September–October 2026" / "Septiembre–Octubre 2026", as /contribute/, Home, the
  report, the digest and the slides write it). `themeLang`: the language its theme is in ("es" on an English page
  while a theme has no English words).
* **Story deadlines**: `deadlines` (Grapevine's, from the 1st of the month through the 1st of the next, not past) and
  `lvDeadlines` (La Viña's dated themes in the same days: `{ id, pub, theme` — its own Spanish words —, `themeLang`
  "es", `gloss` (its English words on an English page, when they differ), `glossMachine`, `issueKey`, `issueLabel`
  ("May–June 2027" / "mayo–junio de 2027", as /contribute/ writes the same deadline), `due`, `dueLabel`, `dueLong`,
  `overAt }`): the month page's two "Share your story" cards, the hub's chips (the page language's magazine first), the
  poster (La Viña's on the Spanish one), the calendar's marks and the message ("Oct 17 — “Recaídas” (La Viña, in
  Spanish, May–June 2027 issue)").
* `mpNow(db, site, lang)` → the current month's live extras (`monthNow`): `nextCommittee` (this month's meeting,
  then next month's once it is over: `{ ymd, day, dayLabel, time, zone, platform, overAt, thisMonth }`), `outNext`
  (an issue already online before its month: `articles.issues` newer than this month's Grapevine key / than the La
  Viña issue covering the month, with the link to that month's toolkit when it is in the window), `quote` (the home
  page shows a quote: one of the last 2 days with its text and link), `instagram` (the handles), `news` (What's New
  entries since the 1st), `bulletin` (`{ n, top }`: the posts not over yet, and the newest of them by its day — its
  date, or its `publish` day when later; never simply the first on /bulletin/, where pinned posts come first),
  `subsFrom` (the lowest subscription price), `gvm` (`{ inArea, nearby }` Grapevine meetings) and `audio` (the
  phone story lines).
* `mpIssues(key, db, carry, site, lang)` → the month's issues with stories on the site (`monthIssueLinks`):
  `{ pub, name, label, theme, url, count, free, readHref }` — `readHref` is `/read/#<pub>-current` while it is the
  newest issue of its magazine on /read/ (`read.js` `groupIssues`), else `/read/#archive-title`.
* `mpMessage(key, db, carry, site, langs, style)` → the month as a text (`monthMessage`): `langs` `[lang]` or
  `[lang, other]`, `style` `whatsapp` (`*bold*` headings with an emoji, "•") or `email` (UPPERCASE headings, "-",
  no emoji). The current month leaves out what is over and adds the next committee meeting, the Grapevine
  meetings count and the subscription price. The month page writes all four texts into the page (the previews,
  the Copy buttons); the language choice is kept in the browser as `localStorage["gv-digest-bi"]` — the digest's.

### The monthly digest (`/digest/` + the monthly e-mail) — no data file of its own
`eleventy/filters/community.js` (`buildMonthlyDigest`, the page and its WhatsApp / e-mail texts) and
`scripts/notify/send_digest.py` (the e-mail; the same rules, compared by `tests/test_digest_parity.py`) recap ONE
calendar month P (America/Chicago) — the edition is named after it ("September 2026 digest" / "Resumen de
septiembre de 2026"), is on `/digest/` from the first build on the 1st of the next month K all through K, and the
e-mail goes out once, early in K. Everything is read from the FULL files (never `whatsnew.json`, which keeps only
its newest 150 entries), a day being its Central calendar day:

| file | in the digest | which items |
|---|---|---|
| `announcements.json` | the bulletin's posts | not `gone`; counted on the day it was added to the site: `first_seen` (its `date` instead when that is the same Central day, for its time, or when there is no `first_seen`), never before its `extra.publish` day — the `date` is only the post's label: a post dated in an earlier month but added later (written on the 28th, saved on the 2nd, after that month's e-mail) is in the edition of the month it appeared, as a committee upload is (below), and so is one dated AHEAD (a notice dated with its event's day, saved weeks before — by that month it has usually expired; What's New dates it on `first_seen` too, `build_data.effective_ts`): every post is in exactly one edition. That day in P and not after now + 1 day; not expired (`extra.expires` before today). Pinned first, then newest; the page's row shows that day |
| `articles.json` | "New in the magazines" (grouped by issue) and the story count | `kind` article, not `gone`, with a `url` and `extra.issue_key`; counted in the month it came out online: `extra.pub_date` in P (so the September digest features the October Grapevine, online since September 23). A story without a `pub_date` (build_data could not work it out) counts on its issue's earliest `pub_date` — never on `first_seen`, so the stories the site found at its launch never all land in one edition. Per issue: the stories of P, all its stories (`total`), the free ones, `current` (the newest issue of its magazine on /read/ — a `gone` story does not count, as on /read/), the theme (`issueTheme`, above) and a few highlights (free to read first, then members' stories — never the writers' stories below) |
| `spotlight.json` | writers from Area 65 & Texas | `extra.pub_date` in P, `extra.geo.scope` `neta65` / `texas` |
| `episodes.json`, `videos.json`, `pdfs.json` | podcasts, videos, documents | `date` in P and not after now + 1 day (undated: never); a podcast episode's YouTube upload is folded into it |
| `instagram.json` | Instagram (the magazines' accounts) and the post count | not `gone`, `date` in P and not after now + 1 day. Per account (`extra.account`, else `category`; Grapevine, La Viña, then any other; the page language's magazine first): how many posts, and the 3 newest (their title — the caption's first line — and day, linking to the post). ONE link to the site's `/instagram/` page, their home; the WhatsApp / e-mail texts and the e-mail's text part give only each account's count and that link. The file keeps the newest `sources.instagram.keep_per_account` (256 since November 28, 2026; 130 before) posts of each account — about 3½ months of Grapevine's and 4½ of La Viña's at their ~2 posts a day, so P's count holds all through K |
| `drive.json` | the committee's uploads | counted on the LATER of `date` (the date the file's name starts with, else when the photo was taken or the file created — drive.py) and `first_seen` (the day the site first had it): a report named "2026-08-11 …" but added on September 25 is in the September digest, a photo taken on the 30th but uploaded on the 2nd in the next month's — every upload is in exactly one edition, the one of the month it was added. That day in P and not after now + 1 day; not a bulletin document and not a dated flyer (`extra.event_date`: an event). A file's row shows its own `date` (the one in its name). Photos and videos of an album (committee.js `isPhotoItem`) are ONE entry per album for the month: `{ id: "album:<key>", _count, _when: the newest photo's day, url: "/photos/#<album>" }` (the e-mail links `/photos/`). The magazine covers (`extra.cover`, §2 — community.js `isCover` = send_digest.py `is_cover`) are never an album row: ONE entry per magazine for the month, counted on the day the site first had each cover (`first_seen` — not its issue date: the back catalogue added in November is November's) — `{ id: "covers:<gv\|lv>", _album: true, _covers: "gv" \| "lv", _count, _when: the newest first_seen, url: "/photos/?mag=<gv\|lv>#covers" }`, read "Grapevine covers: 131 added" / "Portadas de Grapevine: 131 agregadas" (page, texts and e-mail alike) |
| `events.json` | the events that took place | not `gone`, any category but `committee`, starting in P (an event over several days: the month it starts in) and started by now; plus P's committee meeting — its record (`ev:committee:<P>-…`), else the `site.meeting` rule (`skip_dates` honoured) — once it has started. Listed with their days only; never counted as news (events alone never send an e-mail). `events.json` keeps the newest 12 past one-off events, so a very busy month loses its oldest |
| `whatsnew.json` | the page's "N more updates since the 1st" pointer only | `wn_date` from the 1st of K |
| `status.json` | the e-mail's wait | `sources[].attempted` of `announcements`, `manual_events`, `drive`, `articles`, `pdfs`, `youtube`, `podcasts`, `instagram`: the e-mail waits (exit 3) while one was last tried before P ended but within the 3 days before — later ones are there, older ones have stopped |

Not in the digest (current or upcoming — the toolkit's): the next committee meeting's Google Meet link (on
`/meetings/#committee-meeting`, which the toolkit links to; the "Coming up in K" pointer names K's meeting and its
guest speaker while it is ahead), events not over yet, the weekly open meetings, story deadlines, La Viña's
topics, the phone lines, Book of the Month, the subscription price, the daily quote, the Instagram accounts to
follow (the digest has P's posts). The page and the texts end with ONE pointer: "Coming up in K" → `/monthly/K/`.
Counts (the intro, `COUNT_ORDER`): magazine stories, podcast episodes, videos, Instagram posts, documents,
committee files, photo albums, magazine covers (each cover once: "131 magazine covers"; since November 2026),
bulletin posts.
`MONTHLY_NOW=2026-10-01T15:05:00Z` builds the September digest; `send_digest --month 2026-09` is the same
edition.

### The district report (`/monthly/#report`) — no data file of its own
`eleventy/filters/report.js` (`rpModel`) writes the current month's report in English AND Spanish as 12 sections
`{id, title, text}` (plain text; a line starting with "•" is a list item): `header` (blanks `[##]`, name, role,
home group), `committee` (`meeting.next`, `site.meeting`), `issues` (the month model: GV theme, LV issue, the
`config/carry.yml` tips, a newer issue already out), `deadlines` (next 3 Grapevine deadlines in `db.editorial`, the
next 2 of La Viña's yearly themes — its Spanish words, the English ones after them —, La Viña's rotating topics,
`db.audio_project` phone lines), `shop` (`db.shop` Book of the Month and the lowest U.S.
subscription prices, Carry the Message), `events` (`upcomingEvents`: the next 45 days, a monthly series once),
`writers` (`db.spotlight`, Area 65, 60 days), `meetings` (`gvMeetings`; plus `meetings.options`: one option per
county of our Area and per nearby region, with its lines, for the county picker), `weekly` (`db.weekly_open`),
`resources` (`db.pdfs` of the last 45 days, `site.links` GVR/RLV sign-up, contact), `asks`, `notes` (empty). The page
embeds it as JSON (`rpJson`); `src/assets/js/report.js` is the editor; without JavaScript `rpText` shows it as text.
Kept per visitor only (optional): `localStorage["gv-report:YYYY-MM:en|es"]` = the changes to that month's report
`{ order, off, text, titles, custom, meet }` (only what differs from the data; drafts older than 3 months are
removed), `["gv-report:profile"]` = `{ district, name, role, group }`, `["gv-report:lang"]` = the report language.

### The chair's report to the Area (`/monthly/#report` → For: Area) — no data file of its own
Since October 2026 the same editor has a switch, **For: District meeting | Area**. The build cannot know the period
the chair will pick, so `eleventy/filters/report.js` `areaModel(db, site, now)` (filter `rpArea`) writes dated pieces
into `<script id="rp-area">` on `/monthly/` and `/es/monthly/` (`data-lastmod="skip:today,min,max"`), each in
English AND Spanish, and `src/assets/js/report.js` `areaSections` keeps the ones of the period:
```json
{ "v": 1, "today": "2026-10-15",          // the build's Central day
  "min": "2025-09-10", "max": "2027-11-19",  // the days a period may use: AREA_BACK_DAYS (400) back and ahead
  "hz": "2026-07-12",                     // the first day our past events are complete from ("" = all there)
  "ev": [ { "id": "ev:recurring:citywide-dallas:2026-09-12", "y": "2026-09-12",   // its first day (Central)
            "o": 1,                       // ours; "a": 1 an Area assembly; "z": its last day (several days only)
            "s": "citywide-dallas",       // the series key (a date of a monthly series); "tb": 1 extra.tentative
            "k": "b",                     // the blanks: "w" writing workshop, "r" recording, "b" booth / table, "" other
            "t": { "en": ["Sep 12", "GV/LV booth at CityWide Dallas"],
                   "es": ["12 de septiembre", "Mesa de GV/LV en CityWide Dallas"] } } ],
  "mt": [ { "y": "2026-10-21", "t": { "en": ["Oct 21", "Next NETA 65 Grapevine / La Viña committee meeting: …"], "es": ["…", "…"] } } ],
  "wr": [ { "y": "2026-09-01",
            "t": { "en": "Victor R., Grand Prairie — “El despertar del espíritu” (La Viña, September–October 2026)",
                   "es": "… (La Viña, septiembre–octubre de 2026)" } } ],
  "langs": { "en": { "titles": {}, "s": {}, "tokens": {}, "kinds": {}, "custom": "…", "paste": "…" }, "es": {} } }
```
* `ev` — what `events.json` holds, not `gone`, not the committee meeting: **ours** (`areaOurs`: `source` `committee` or
  `drive` — a content/events file, a dated Drive flyer, each date of a `recurring_events:` series — with no
  `extra.host` or `host: neta`; La Viña's or Grapevine's own series and the other calendars are not ours) and the
  Area's **assemblies** (a title with "assembly" / "asamblea", from any calendar, one per day — ours first). An
  assembly counts as one of our activities (`o`) only as our booth or table there (`k` "b"). Read: `source`,
  `category`, `extra.start` / `end`, `extra.host`, `extra.series`, `extra.tentative`, `extra.location_tba`, the
  titles and places in both languages. *Recent activities* lists the `o` rows of the period (a series once, with its
  dates); *Next activities* the `o` and `a` rows after it, up to the next assembly when one is within 200 days
  (`ASSEMBLY_DAYS`), else 120 days (`NEXT_DAYS`), a series once.
* How far back: `events.json` keeps the newest 12 past one-off events and 90 days of a series' dates (*What stays of
  the past*, §5). `hz` is the oldest of those 12 when 12 were kept — or, for a series of ours whose oldest kept date
  is within a month of the 90 days' start, 27 days before that date —, and the page says "check for any before
  {date}" when the period starts earlier. The report keeps its own copies of the two numbers (`KEEP_PAST_EVENTS`,
  `KEEP_RECURRING_DAYS`); `tests/test_r12_u10_areareport.py` `KeptAsTheSync` holds them equal to build_data's.
* `mt` — the committee meetings by the `meeting:` rule (`committee.js meetingDates`: `skip_dates` honoured), from
  `min` to 12 months ahead, with the district report's "next meeting" words (`report.c_next`).
* `wr` — Area 65 writers, by the first day of the story's issue (an issue counts in the period its first day is in):
  `writers_archive.json` items with `scope: "neta65"` and an `issue_key` (named by their `writers[].geo.scope`
  `neta65` writers, as printed), then the `spotlight.json` stories with `extra.geo.scope` `neta65` the archive does
  not have yet (by `extra.pub_date`); each story once.
* `langs` — each language's words (`report.ar_*` in `src/_i18n/report.json`) with the settings filled in: `config/site.yml`
  `meeting:` (`platform`, `online_url`, `meeting_id`, `passcode` — none on Google Meet —, `chair_title` / `chair_title_es`, `chair_email` — else
  `site.contact_email` —, `note` / `note_es`) and `site.url`.

Kept per visitor only (optional), beside the district report's keys: `localStorage["gv-report:mode"]` = `"district"` |
`"area"`; `["gv-report:area:work"]` = the ONE working report, `{ from, to, toFollowsToday, parts: { en, es } }` (each
part the changes, the shape of a month's draft; changing the dates changes only `from` / `to`; while
`toFollowsToday`, `to` becomes today on each load; a To picked by hand sets it to `false`);
`["gv-report:area:done"]` = the earlier reports "Next report" filed, newest first, 12 at most, never edited:
`[{ from, to, parts: { en, es }, site: { en: { <section id>: text }, es: {…} }, prof: { name, ameet } }]` (`site`:
the site's text for its dates on the day it was filed; Word and print use it, so an earlier report stays as it was
when `events.json` no longer keeps its events); `["gv-report:profile"]` also holds `ameet` (`"assembly"` | `"acm"` —
the Area meeting chosen). How they go together: the comment at the top of the Area report's code in
`src/assets/js/report.js`. They last as long as the browser keeps the site's data: a private window keeps them until
it is closed (it saves and files as usual, with no warning); a Safari tab, and any browser on an iPhone or iPad, may
remove them after 7 days of using the browser without a tap or click on the site (the page says so there:
`report.ar_keep_safari` / `_browser` / `_mac`, chosen by `sevenKind`; not in a Home Screen app); once the report is
saved or filed the page asks `navigator.storage.persist()`, once a page. The lasting copy is the Word file in the
Drive `reports` folder. Nothing is sent anywhere; the Word / text / PDF file is named
`<To> Grapevine La Vina Area Assembly Report` (or `… Area Committee Meeting Report`, `… Area Report`).

### GVR / RLV 101 (`/orientation/`) — `config/orientation.yml`
Hand-written lessons for new GVRs / RLVs, loaded by `src/_data/orientation.js` as `orientation`
(`panel`, `lessons[]`, `pages` → `/orientation/<id>/` × en/es, `totalMinutes`, `totalChecks`). Each lesson:
`id` (the page address — keep it), `icon`, `minutes`, `example` (`issue` · `meeting` · `tip` · `botm` ·
`deadline` · `poster`: which live example `src/_includes/macros/orientation.njk` builds from `db.*`, `carry` and
`meeting` — nothing in the file itself goes stale), `title` / `summary` / `goal` / `try` / `discuss` `{en, es}`,
`points[]` `{title, text}`, `links[]` (`href` a page of this site · `link` a `site.links` key · `url`, with
`pub: gv|lv` for the La Viña-first order on `/es/`) and `check[]` (3 questions × 3 options, `answer` 1–3, `why`).
Placeholders `{rule_lc}` `{time}` `{panel}` `{panel_start}` are filled from `site.meeting` and `panel`; the hub's
eyebrow says "starts {panel_start}" before the panel's first month and "since {panel_start}" from it (`o101Vars`
`panel_started`, the build's day — `MONTHLY_NOW` moves it). In the live examples a magazine theme that is a machine
translation is marked as one, with the magazine's own words after "Auto-translated:" (the slides and the page with the
icon, the handout with the words alone), and the `deadline` example is the page language's magazine's next story
deadline (La Viña's on `/es/`), else the other magazine's, its label naming the magazine. The build
fails on a missing language or a malformed question (`I18N_STRICT=1`); `tests/test_orientation.py` checks the
same plus lengths and wording. Filters: `eleventy/filters/orientation.js` (`o101Text`, `o101Vars`, `o101Links`,
`o101Deck` — the slide plan). The search index lists each lesson (`eleventy/filters/library.js`). The only thing
kept per visitor is `localStorage["gv-orientation-v1"]` = `{ v: 1, done: [lesson ids] }` (optional).

### The presentations' files (`/orientation/presentations/<id>.json`) — `config/presentations/*.yml`
One file per deck of `presentations.decks`, fetched by the player on `/orientation/` (`src/pages/presentations-json.11ty.js`,
whose header lists the fields every deck has — `app` … `slides`, not `paperwork`, which `eleventy/filters/presentations.js`
describes at `shapePaper` and `paperMeetings`; `deckJson` makes them all). Since October 2026 a deck with a
`paperwork:` block — today only `committee-meeting.yml`: the chair's Customize → Agenda & notes; the checker,
`paperworkProblems`, names any mistake in it — also has a top-level `paperwork` (`shapePaper` + `paperMeetings`):
```json
"paperwork": { "agenda_slide": "agenda",              // the agenda slide whose rows the agenda e-mail lists
  "speaker_slide": "speaker-intro",                   // a version that leaves it out names no guest speaker
  "agenda": { "subject": "…", "body": "…" },          // also "reminder" and "minutes"; null when the checker refused one
  "next_month": { "actions": [], "old_business": [], "minutes_month": "",
                                                        // only a deck with action items and old business rows (the
                                                        // sample in tests/fixtures/presentations) fills these three
                  "clear": ["topic", "topic_why", "…", "gv_story", "lv_story"],
                                                        // every blank "Start next month" clears ("topic_*",
                                                        // "volunteer_*" written out; never a blank shared by every deck)
                  "untick": ["week-before"] },          // the checklist pages it unticks
  "meetings": [ { "ymd": "2026-08-19", "start": "2026-08-20T00:00:00.000Z", "end": "2026-08-20T01:00:00.000Z",
                  "label": "Wednesday, August 19, 2026", "label_es": "miércoles, 19 de agosto de 2026",
                  "month": "August 2026",
                  "speaker": { "name": "Rick W.", "position": "…", "topic": "…", "position_es": "…", "topic_es": "…" } } ],
                                                        // speaker: that date's guest speaker (the Spanish ones fall
                                                        // back to the English; left out on a date with none);
                                                        // "no_speaker": true instead for a date the list gives
                                                        // none (Nov 18, Dec 16, 2026: before the list's first;
                                                        // a month up to its last one with no entry; an empty
                                                        // list); neither: not listed yet ("to be announced");
                                                        // every meeting from the month two calendar months back
                                                        // (two already held, three once this month's has been:
                                                        // built Oct 25 → Aug 19, Sep 16, Oct 21) to 366 days ahead,
                                                        // at most 24 (committee.js meetingDates(meeting, 2, 13):
                                                        // `meeting:`, skip_dates; plus src/_data/meeting.js upcoming)
  "time_es": "7:00 – 8:00 p. m., hora del Centro",     // (with the site's no-break spaces)
  "committee_es": "Comité de Grapevine y La Viña de NETA 65" }   // config/site.yml site.committee_es
```
The texts keep their tokens (`{fill:…}`, `{live:…}`, `{paper:…}`, `{lang:es}`): the player fills them by the viewer's
clock (`presentations-core.js` `paperText`: the agenda and the reminder for the next meeting, the minutes for the last
one held), so a copy saved for offline use still picks the right meeting. A change of `meeting:` in config/site.yml
reaches them with the next build. On the device, the player's `localStorage["gv-presentations-v1"]` has per deck
`prev`: `null` or `{ at, held, fill, checks }` — what "Start next month" replaced, for its Undo, offered until the
next meeting begins; it never goes into a saved "my version" file. Nothing is sent from the page and no e-mail
address is stored.

### The question of the day (About, `/gvr/`) — `content/booth/booth.csv`, no data file of its own
Since October 2026 a "Did you know? / ¿Sabías que…?" card (`src/_includes/macros/question.njk`, on `/about/` under
the history timeline and on `/gvr/` at the end of "Ideas for your home group") carries its own small copy of the booth
display's questions: `eleventy/filters/booth.js` `dailyQuestions` (filter `boothDaily`) writes
`<script type="application/json" data-dyk>` into the page, in the page's language:
```json
{ "from": "2026-10-15",                               // the build's Central day
  "days": [["<row id>", "…"], "…"],                   // DAILY_DAYS (7) days × DAILY_PER (4) row ids; the first is the
                                                      // day's own (on /es/ a La Viña one when there is one)
  "items": { "<row id>": { "type": "quiz", "pub": "lv", "text": "…", "choices": ["…"], "correct": 1, "answer": "",
                           "explain": "…", "credit": "…", "source": "https://www.aa.org/…", "from": null, "until": null } } }
```
* Rows used: the CSV's `quiz`, `truefalse` and `fill` rows that are switched on (a row with `on: no` is never an
  item) and that the booth could play in that language (`GVB.playable`, read from `src/assets/js/booth-core.js`: the
  question, its choices and answer complete), on each day inside their `from` / `until` (Central days). The booth's
  alone (`boothOnly`): a row whose words in the page language name `{event}`; a row whose words in either language
  speak as the table (`BOOTH_VOICE`: "this table", "our table", "Like this one!", "Ask us", "esta mesa", "nuestra
  mesa", "¡Como esta!", "Pregúntanos"); a row whose `web` column says `no` (read from the CSV text by `csvColumn`,
  checked by `checkCsv` — never part of an item). A stable shuffle by row id
  (sha1), so a new row slips in without moving the others, and day *n* takes the *n*-th block of 4: tomorrow's
  build shows what today's page says for tomorrow. Only the items those 7 days use go into the page (about 14 KB),
  never the whole file.
* `source`: the row's `source_url` only when it is an https:// address on aa.org, aagrapevine.org, aalavina.org (with
  or without `www.`), neta65.org or this site's own host (`SOURCE_HOSTS`, `csvSources`); else `null` and the card
  shows the source line as plain text. The booth itself still never shows `source_url`.
* `src/assets/js/read.js` `dailyQuestion` picks today's (Central) from `days`; a page older than 7 days (saved for
  offline use) goes round its week again, leaving out the rows whose `until` has passed or whose `from` has not
  come. Nothing is stored on the device (no score), the card needs JavaScript, is not printed and is
  `data-lastmod="skip"`.
* `tests/test_r12_u5_gvr.py` `DailyQuestionsRealCsv` judges the real CSV (a `CONTENT_TESTS` entry: the Code check
  only).

### GVR / RLV Bingo (`/games/bingo/`, `/gvr/#bingo`) — `content/bingo/bingo.csv`, no data file of its own
Since November 2026 (round 34) the bingo cards' squares are the committee's CSV `content/bingo/bingo.csv` (one row
per square, both languages; its columns, types and placeholders: [content/bingo/README.md](../content/bingo/README.md)).
It is read only at build — never by the sync — by `eleventy/filters/bingo.js` `loadBingo` (checked by `checkBingoCsv`,
placeholders filled by `fillItems` from `bingoInfo`), exposed as the global `bingo` (`src/_data/bingo.js`; `BINGO_CSV`
and `BINGO_WEEKLY` read other files, for tests and previews — `tests/test_r34_bingo.py` builds its pages from the
fixture pool `tests/fixtures/bingo_csv/pool.csv`, all but its `RealContent` class):
```json
{ "file": "content/bingo/bingo.csv", "found": true, "rows": 295,
  "items": [ { "id": "people-gvr-today", "type": "name",       // check | name | phone | write | sign | info
               "pub": "gv", "cat": "people",                   // gv | lv | both; the category (people … fun, or a new one)
               "where": [],                                    // [] = everywhere; else ["assembly", "workshop" …]
               "pin": false, "weight": 2, "from": null, "until": null,   // YYYY-MM-DD or null (Central days)
               "text":  { "en": "Did you meet a GVR today? Write their first name and group", "es": "…" },
                                                               // "" for a language the row is not offered in
               "short": { "en": "Meet a GVR today", "es": "…" },   // the big grids' words: short_*, else the text itself
               "label": { "en": "", "es": "" } } ],            // "" = the type's own ("Name & group" …)
                                                               // the rows that are on and have no mistake, in file
                                                               // order; every placeholder filled but {event}
  "problems": [ { "where": "bingo.csv row 14 (people-gvr-today)", "en": "text_en: 95 characters (90 at most)", "es": "…" } ],
  "cats": ["people", "read", "write", "listen", "service", "meetings", "history", "fun"],
  "wheres": ["group", "district", "assembly", "acm", "workshop", "booth", "committee", "online"],
  "info": { "committee": { "en", "es" }, "area": { "en", "es" }, "email": "grapevine@neta65.org",
            "site": "grapevine.neta65.org",                    // site.url without https:// (a local build: its own)
            "home": { "en", "es" }, "gvr": { "en", "es" },     // absolute addresses (the cards' QR code: home)
            "gvMeeting", "gvMeetingMid", "gvMeetingShort",              // long, mid, short (below)
            "committeeMeeting", "committeeMeetingMid", "committeeMeetingShort",
            "gvWeekly", "gvWeeklyShort", "lvWeekly", "lvWeeklyShort" } }   // each { en, es } or null
```
* `problems` never stop the build: the log lists them (`[bingo] N problem(s) — left out:`) and the row is left out;
  a placeholder with no value in this build (a meeting the settings no longer have) leaves its square out too.
  `tests/test_bingo_csv.py` is the checker's Python twin; its `Real` class judges the real file (`CONTENT_TESTS`;
  the filled-in meetings test is also a `DATA_TESTS` entry: it reads the day's `data/site/weekly_open.json`).
* The meeting lines come from `config/site.yml` (`meeting:`; `recurring_events:` key `grapevine-meeting`;
  `lavina_weekly_open`) and `data/site/weekly_open.json`, worked out with the site's own rule and time helpers — never
  typed by hand. Each monthly meeting has three: the long line with the time zone as the site writes it ("1st
  Wednesday of the month, 7 – 8 PM Central, Google Meet" / "cada primer miércoles del mes, 7–8 p. m. (hora del
  Centro), por Google Meet"), the mid line, the short one and the place ("1st Wed · 7 PM · Google Meet" / "1.er mié. ·
  7 p. m. · Google Meet"), and the short line ("1st Wed · 7 PM"); the mid and short ones have no zone. `null` when
  the settings have no such meeting. The squares' placeholders use the long and short lines; the card's Meetings &
  contact strip takes the longest that fits (bingo.js measures it). `email` is `meeting.chair_email`, else
  `site.contact_email`.
* `/games/bingo/` puts `<script type="application/json" id="bingo-data">` into the page: `{ items, info, cats, wheres,
  catNames, card: { en, es }, ui, intro, infoOptional }` — `bingo.items` and `bingo.info` as above, the categories'
  names in the page's language, the CARD words of both languages (`src/_i18n/bingo.json` `bingo.card.*`: a card's
  language is chosen apart from the page's), the builder's words (`bingo.ui.*`), `intro` (`{ fits, cut }`: the two
  lines every game says under its instructions, `games.ui.intro_fits` / `intro_cut`) and `infoOptional` (since round
  44: `config/site.yml` `games: contact_optional` — `false`, today, prints the Meetings & contact strip on every card
  whatever the switch, a link or the browser says). `src/assets/js/bingo-core.js` (`window.GVBingo`) draws the
  cards from it in the browser; at build, `eleventy/filters/bingo-sample.js` `bingoSample` runs the same core for the
  no-JavaScript sample card (5×5, game code GV65) and the `/gvr/#bingo` section's small card.
* A card is never stored: the same settings and game code draw it again (the link, `#grid=5x5&code=K7Q2&…`:
  `GVBingo.encode` / `fromHash`). The builder keeps only its last settings on the device (`gv-bingo:v1`, below).

### Files the pages fetch: `/search-index.json`, `/videos-index.json`, `/read-archive.json` (site outputs)
Built from the site files, never committed, one per language (`/es/…` for Spanish); not in the sitemap. Changes
since October 2026:
* **`/search-index.json`** (`src/pages/search-index.11ty.js` — its header lists the entry fields, but not `u2`, and
  its `u` is a plain URL there: the two changes below are described only in `eleventy/filters/library.js`
  `searchIndex`, at its podcast episodes —, built by that `searchIndex`): a podcast episode's `u` is the site's own
  player, `/listen/?ep=<episode id>` (`/es/listen/?ep=…` in Spanish: it opens loaded but not playing — media.js
  `openLinked`), and the new optional `u2` is its page at the podcast host (an `http(s)` address), shown under the
  result as "Episode page · player.captivate.fm ↗" (its host's name; search.js `altLink`). An id the address cannot
  carry (not `[\w:.-]{1,80}`) keeps the host's page as `u`.
  Example: `{"id": "pod:gv:c8fe55f36619", "k": "episode", "u": "/es/listen/?ep=pod:gv:c8fe55f36619", "u2":
  "https://player.captivate.fm/episode/…", …}`.
* **`/search-index.json`, since round 37** (`eleventy/filters/library.js` `searchIndex`; `src/assets/js/search.js`):
  * `k` gains `section` (a section of a long page, `eleventy/search-sections.js`), `month` (a month toolkit),
    `presentation`, `issue` (a current magazine issue) and `flyer` (a Drive flyer).
  * An event's `u` is its own page (`/[es/]events/<anchor>/`, `committee.js` `eventPageHref`); a series'
    `/[es/]events/series/<key>/` once the build writes that page (read from Eleventy's `eleventy.contentMap`), else
    its next date's page; an upcoming cancelled event's its notice. Its `x` (search words) gains the day of the week
    in both languages, the city, the organizer (never the committee itself), "flyer volante" when it has a flyer and
    its kind in both languages.
  * `u2`: an episode's host page (above), or a presentation's player path (`/orientation/?present=<id>`, "Start the
    presentation").
  * `lw`: `1` on a year of magazine covers and (since round 37's fixes) on a story of the Texas writers archive
    (ranked ×0.7). `z`: `1` on an event that is over, a cancelled event (its entry is titled "Cancelled: …") and a
    past event's flyer (ranked ×0.6). A flyer's `d` is its event's date (the Drive date only for a flyer of nothing
    listed); it ranks ×0.5 on any word but "flyer(s)", "volante(s)", "folleto(s)". `pr` (since round 37's fixes):
    `1` on the weekly open meetings' section of `/meetings/` (ranked ×1.8, above the recordings that share its
    words). An event still to come ranks ×10 when the search word is a month or a day of the month (search.js
    `DATE_TERM`, `DATE_RANK`); every event's `x` carries "event" / "evento", an upcoming one's also "upcoming" /
    "próximos", a multi-day one's its first and last day in both languages.
  * The writers archive (since round 37's fixes, `published.js` `pwArchiveItems`): one `k: "article"` entry per story
    `/published/#archive` lists and the magazines' stories (`db.articles`, the entries above) do not already have — `id` the story's, `t` its title (`o` the
    original, `ol` its language), `s` its issue and magazine, `a` its writers as the byline shows them (never an
    anonymous one) with their hometowns, `x` its theme, `u` its page on the magazine's site, `lw: 1`; no summary, no
    `d`. 1,245 on November 22, 2026.
  * New ids: `section:<id>`, `month:<YYYY-MM>`, `presentation:<id>`, `issue:<gv|lv>`, `flyer:<drive id>`,
    `botm:<pub>`, `shop:special-<type>`, `offer:<key>`, `price:<key>`, `cancelled:<event id>`, `series:<key>`,
    `meeting:next-committee` (the next committee meeting's date, time and platform — never its speaker, link or
    code).
  * No entry carries a meeting link (of any meeting app), ID, code, passcode or dial-in line (a weekly open meeting
    says "Online on Zoom"; an Instagram caption loses its join sentences). Each language's file stays under
    4,000,000 bytes (`SEARCH_LIMIT`, since November 28, 2026; 1,600,000 before, 1,400,000 until the archive's
    stories joined: 1,200,340 and 1,288,752 bytes, 3,121 entries, on November 22, 2026 — about 265 KB and 287 KB
    gzipped; 1,214,049 and 1,302,941 bytes, 3,142 entries, on November 27), else a `[search]` build warning
    (`eleventy/seo-check.js`); from 3,200,000 bytes a heads-up that fails nothing (`searchSizeNotes`).
* **`/search-index.json`, since round 41's review** (`eleventy/filters/library.js` `searchIndex`, its documents): the
  `x` of a document that is not a PDF (a deck, a Doc, a form, any other file) gains its format in both languages, the
  Documents page's Format chip (`library.ft.<ft>`: "Slides Diapositivas", "Form Formulario", "Doc", "File Archivo").
  The decks' type (`s`) reads "Presentations" / "Presentaciones" since round 41, so this is what lets "slides" and
  "diapositivas" find the committee's decks on both language pages; the card (`t`, `s`) is unchanged, and a PDF gets
  no "PDF" (it would find every document). About 20 bytes per entry (a few dozen entries).
* **Since round 46 (December 2026), a General Service Conference's file** (Drive category `gsc`, the Documents page's
  type `gsc-77`): its `x` in `/search-index.json` gains the Conference's whole and short names in both languages
  ("77th General Service Conference 77.ª Conferencia de Servicios Generales 77th GSC 77.ª CSG") — its title says
  "77th GSC", and with the whole name only in its light `s` it came 24th for "conference" (behind every podcast, post
  and article with the word in its title, past the 20 rows `/search/` draws first); about 90 bytes per such file. Its
  `x` in `/library-index.json` gains the short names only ("77th GSC 77.ª CSG": the Documents page's own search also
  reads the type's whole name in the page's language).
* **Watch's page JSON** (`<script id="media-initial">` on `/watch/`, `eleventy/filters/media.js` `mediaInitialJson`)
  gains `plIds`: the YouTube playlist ids, in the order of its `playlists` names (`videos.json` `playlists[].id`, §5).
  A Watch address names a playlist by that id (`/watch/?pl=PL32…#videos`); with `?lang=es|en` and
  `?type=short|weekly|podcast` (since round 41 a comma list of kinds, with `?year`, `?len`, `?sort` and `?q` too —
  below) the filters live in the address (media.js `videoPage`), and Listen's "Spoken stories
  from La Viña" / "Historias habladas de La Viña" card (`media.lv_title`) links them (`mediaSpanishStories`: the
  `lang: "es"` playlists that are not the Weekly Open / Podcast ones, with 3 or more videos that are not Shorts —
  `SPOKEN_MIN`). Nothing new is stored.
* **Every compact video** (that page JSON and `/videos-index.json`) gains `o`: the title as YouTube shows it, only
  when the card shows our translation — what a card's Share button sends (`mediaOrigTitle`; `o || t`). Since round 62
  `x: 1` on a video YouTube plays on its own site only (`config/site.yml` `sources.youtube.no_embed`): its card opens
  YouTube, not the page's player.
* **Since round 50 (December 2026)** Watch's page JSON and `/videos-index.json` may carry `pa`, beside `playlists`
  and in its order: each playlist's title in the other language (`videos.json` `playlists[].i18n.title`), `""` where it
  is the same — never shown, only searched (media.js `videoPage` prep), so "ASL" finds the American Sign Language
  playlist's videos on `/watch/` and "women" "Mujeres en AA" on `/es/watch/`. Left out when no title differs. And every
  compact **episode** (`/listen/`'s page JSON, `/episodes-index.json`) gains `o` the same way as a video's: the title
  its show published, only where the row shows a translation (`mediaOrigTitle`) — Listen's search reads it (podcast
  apps show that title). Nothing new is stored.
* **Since round 41 (December 2026), Watch's filters** (`/watch/` shows videos and Shorts by default; the weekly open
  meetings' recordings and the podcast episodes are a chip away — how-to/automatic-sources.md, YouTube):
  * the page JSON's `items` are the default view's newest 24 (kinds `video` and `short` — `WATCH_DEFAULT_KINDS` —,
    the featured "Latest video" left out: it is the newest of the kind `video`, `mediaFeaturedVideo`), the same as
    the 24 server cards (a wide screen's five columns show 20 of them, "Showing 20 of N": round 43, the data is the
    same); the root's `data-total` and "Showing 24 of N" count that view. It gains `plKinds` (the
    Weekly Open / Podcast playlists' ids → `"weekly"` / `"podcast"`: `/watch/?pl=<one of them>` shows that kind's
    chip alone), `counts` (`{k, c, y, len, p}`: by kind over the whole grid; by language bucket, year, length
    bucket — `short` < 5 min, `medium` 5–20 min, `long` > 20 min — and playlist index over the default view; what
    the chips and menus show until the full list is in, `mediaWatchCounts`), `years` (the grid's years and the featured video's,
    newest first: the Year menu), `dur` (whether any length is known: the Length menu and the length sorts) and `byKind`
    (each kind's own `{c, y, len, p}` over the grid, and `j`: its count by language, year and length together,
    `{"lv|2019|medium": 3, …}` with `""` for an unknown year or length — round 41 review: how many cards a filtered
    list can have, the room media.js `holdRange` keeps while the full list loads); and `featured`, the "Latest
    video" in the same compact form as `items` (since December 2, 2026): the list and its counts leave it out — it is
    at the top of the page — until there is a search (`q`), which finds, lists and counts it like any other, also
    when the full list could not load or is an older one without it (media.js `complete`);
  * every compact video may carry `y`: its year in the site's time zone, only where that is not the year its `d`
    starts with (a video put out on New Year's Eve evening, Central time) — media.js `yearOf`;
  * `/videos-index.json` still lists every video of every kind (the browser filters it). Nothing new is stored.
* **`/read-archive.json`** (`src/pages/read-archive.11ty.js`, the issues older than those `/read/` renders) gains
  `ls` per issue: its name inside a sentence ("septiembre–octubre de 2026", `readInSentence`), which a story's Share
  line uses ("— La Viña, septiembre–octubre de 2026"); none for an undated issue, whose line then names no issue.
  Since round 50 an issue's `c` (its cover) may also be an `https://lh3.googleusercontent.com/…=w120` address: an
  issue whose page at the magazine gave no cover takes the committee's Drive copy of it (`drive.json`, a picture
  whose `extra.cover` is that issue, not gone — `committee.js` `driveCovers`, the filter `cmDriveCovers`), the rule
  `/read/` uses for the issues it lists itself;
  `read.js` `assetUrl` puts the site's folder before a site file only.

### On the visitor's device — browser storage (never sent anywhere)
Every key the site's own scripts use, for privacy questions. All of it stays in that browser on that device (one
origin for every NETA65 Pages project, hence the `gv` / `gvlv` prefixes of most keys — three older ones have none:
`read-pub`, `gvr-checklist-v1`, `lib-view`); nothing is sent to the site or anyone
else, every access is wrapped (blocked site data only means nothing is remembered; a private window remembers
until it is closed, then forgets it all), and clearing the site's data in the browser removes it all. Added in
mid-October 2026: `gv-wn-seen`, the
`gv-report:mode` / `area:work` / `area:done` keys and the profile's `ameet`, the `rate` and `captions` preferences,
the presentations' `prev`, Home's use of `gv:audio:pos` / `gv:audio:last`, and the device check's short-lived
`gvlv-rec-check` database.

| Where | Key | What it holds |
|---|---|---|
| every page (`base.njk`, `app.js`) | `gvlv-theme` | `"dark"` \| `"light"` |
| every page, the Aa panel | `gvlv-prefs` | `{ text: 100\|115\|130\|150, spacing, contrast: "auto"\|"normal"\|"high", motion, saver, rate: "slower"\|"normal"\|"faster" (read aloud: 0.8 / 1 / 1.2 × the voice's speed), captions: "off"\|"on" (YouTube players start with captions in the page language: `GV.ytCaptions()`) }` — only `text` … `saver` are applied before the first paint; contrast "auto" ("Follow my device", the default since round 50's second pass: `app.js` PREF_DEFAULTS) makes `<html data-contrast>` "high" while the device asks for more contrast (`prefers-contrast: more`), else "normal" |
| every page with a hero (`hero-vine.js`) | sessionStorage `gvlv-hero` | what the live grapevine has learnt about this device, until the tab is closed: `"0.75"` or `"0.5"` (it is drawn with fewer pixels) or `"still"` (too slow: the still picture stays); absent on most devices |
| every page (`partials/lang-banner.njk`) | `gv-lang-banner`, `gv-lang-banner-n` | `"dismissed"` or `"switched"`: the language suggestion is not shown again; how many pages it was shown on (a number) — left alone, it steps aside after 3, so the install notice, which waits while it is up, gets its turn |
| every page (`pwa.js`, `install-core.js`) | `gvlv-app`; sessionStorage `gvlv-pwa-hide` | the install notice's record `{ v, views, shown, no, quiet, app, done }` (numbers and times only); notices closed in this tab |
| Home, Listen (`home.js`, `media.js`) | `gv:audio:pos`, `gv:audio:last`, `gv:audio:rate` | `{ <episode id>: [seconds (-1 = finished), saved at] }` (150 at most); the last episode played (for "Continue listening"); the speed (0.75 – 2) |
| What's New (`whats-new.njk`, `community.js`) | `gv-wn-seen` | `{ upto: the newest entry's data-seen second shown here, last: when What's New was last open (ms), base: the visit before, { upto, at }, or null }` — a gap of 30 minutes starts a new visit; "Forget my last visit" deletes it |
| Read (`read.js`) | `read-pub` | the magazine filter, `"gv"` \| `"lv"` |
| GVR / RLV corner (`read.js`) | `gvr-checklist-v1` | `{ <step id>: true }` — the first-steps checklist |
| Documents (`library.js`) | `lib-view` | `"grid"` \| `"list"` |
| Monthly toolkit, Digest | `gv-digest-bi` | `"1"` \| `"0"`: messages in both languages |
| Monthly → GV/LV report (`report.js`) | `gv-report:YYYY-MM:en\|es`, `gv-report:profile`, `gv-report:lang`, `gv-report:mode`, `gv-report:area:work`, `gv-report:area:done` | the district drafts (only the changes), "Your details" `{ district, name, role, group, ameet }`, the report language, District / Area, the Area report's one working report `{ from, to, toFollowsToday, parts: { en, es } }` and its earlier reports (newest first, 12 at most, never edited) — see the two report sections above |
| GVR / RLV 101 (`orientation.js`) | `gv-orientation-v1` | `{ v: 1, done: [lesson ids] }` |
| GVR / RLV 101 presentations (`presentations.js`) | `gv-presentations-v1`, `gv-presentations-view`, `gv-presentations-sync` | the presenter's version of each deck (`presentations-core.js` header; per deck `prev`, above); notes open and their size; a message to the presenter window where there is no BroadcastChannel |
| About → booth display (`booth.js`) | `gv-booth-v1`, `gv-booth-polls-v1`, `gv-booth-state-v1` | its settings; this device's poll votes `{ <id>: [counts] }`; the scheduler's memory |
| GVR / RLV Bingo (`bingo.js`) | `gv-bingo:v1` | `{ v, page, s }`: the builder's last settings (`s`, `GVBingo.normalize`d: the grid, the game code, the occasion, the squares picked by hand …) and the page language they were chosen on (`page`: the card language comes back only there); a remembered date in the past comes back as today. a first visit's game code is kept at once; **Start over** (after its question) puts the starting settings and a new code in its place |
| Tracker (`expenses.js`) | `gv-expenses:v1`, `…:v1:ui`, `…:v1:undo`, `…:v1:unreadable-YYYY-MM-DD` (and `…:v1:probe`, written and removed at once: a storage test); IndexedDB `gv-expenses` (store `receipts`) | the expenses ledger and its screen choices, receipt photos a pending Undo still needs, a stored ledger that could not be read; the receipt photos |
| Share your story → story recorder (`recorder.js`) | `gvlv-rec-keep`; IndexedDB `gvlv-recorder`; IndexedDB `gvlv-rec-check` | `"0"`: takes are not kept on this device; the takes and their sound; "Check this device" writes 64 bytes there, reads them back and deletes the database at once. The topic, the e-mail details and the device report are never stored |
| the offline worker (`sw-core.js`) | Cache Storage `gvlv-shell-<version>`, `gvlv-static-<version>`, `gvlv-pages-v1`, `gvlv-saved-v1`, `gvlv-saved-assets-v1`, `gvlv-img-v1`, `gvlv-data-v1`, `gvlv-booth-v1` | copies of the site's own pages and files ([README → Install the app, offline use and Data saver](../README.md#install-the-app-offline-use-and-data-saver)) |

Not stored anywhere: the Shop cost calculator's choices, the bingo cards themselves (the settings and the game code
draw them again), the question of the day's answers, a shared episode
(`/listen/?ep=`: media.js `held`) until the visitor plays, skips or seeks it, "Pass it on"'s e-mails and sheets,
and the Watch filters (they live in the address).

## 4. Template helpers (Eleventy filters)

* `{{ "nav.home" | t(lang) }}` — UI string from `src/_i18n/*.json`
* `{{ item | tx("title", lang) }}` — item field in the page language (falls back to original)
* `{{ item.date | fmtDate(lang, "long") }}` — `short` / `long` / `month` / `iso` / `relative` / `time`
* `{{ "/documents/" | lurl(lang) }}` — language-prefixed URL (`/es/documents/` for Spanish; a `?query` or `#anchor` is kept: `"/documents/?cat=flyer"` → `/es/documents/?cat=flyer`)
* `{{ page.url | altLangUrl(lang) }}` — the same page in the other language
* `{{ items | where("kind", "pdf") }}`, `| whereNot("status", "gone")`, `| limit(6)`, `| groupBy("category")` (the
  list helpers left since October 2026: `where`, `whereNot`, `limit`, `offset`, `groupBy`, `pluck`, `uniq`, `keys`,
  `length` — dates and "upcoming" are each area's own filter's work, `eleventy/filters/*.js`)
* `{% icon "calendar", "size-5" %}` — inline Lucide SVG icon

## 5. Extended fields (as built)

Scanned from the real `data/raw/*.json` and `data/site/*.json` (2026-09-23). "→ i18n" = the
field also gets `i18n.<name> = {en, es}` in the site file.

### Raw envelope extras (besides `source updated attempted ok error held changes stats items first_harvest`)

| raw file | extra top-level keys |
|---|---|
| `articles.json` | `issues` {"gv:2026-10": {`publication`, `key`, `label`, `theme`, `description`, `url`, `image` (the hub's wide 3:2 hero banner — never shown as a cover), `cover` (the portrait front cover, from the editor's letter's page picture, as a ≤ 480 px local WebP — only when it is taller than 1.2 × its width; `articles.py` also writes a 128 px JPEG copy next to it for the monthly e-mail, and the 256 px `.sm.webp` list copy of §2), `cover_tries` / `cover_checked` (bookkeeping while an issue has no cover: how often, and when last, its letter was read for one — once a day, at most 7 times; dropped once the cover is found), `cover_src` / `cover_size` (since round 49, below), `hub`, `seen`}} — the issues seen as the CURRENT issue on a magazine hub, and (since round 49) the newer issues known only from the archive (below); `detail_state` (module bookkeeping: retry state; `byline_at` = the article page was read and has no author/place, do not ask again); `archive_state` (below) |
| `writers_archive.json` | `parser_version`, `files` {gv/lv: {`name`, `name_date`, `sha256` (of the text with LF line ends, no BOM — the same on the owner's PC and in git), `rows`, `texas_rows`, `first_year`, `imported_at`}} — §2 *writers_archive.json* |
| `podcasts.json` | `shows` [{`key`, `name`, `title`, `feed`, `description`, `image`, `language` (the config's `lang`, else the feed's), `feed_language` (the feed's own), `weekly_open`, `web`, `apple`, `spotify`, `amazon`, `episodes`}], `discovery` (weekly feed discovery); `stats.shows` {key: {`ok`, `name`, `episodes`, `latest`, `updated` (its last good read), and while its feed fails `error`, `failing_since`}} — one show failing leaves the source ok and is named in `stats.warnings`; on the run a show leaves `sources.podcasts` `stats.retired_shows` {key: episodes marked `gone`}, and on the run a show's key changes (same feed) `stats.renamed_shows` {old: new} |
| `youtube.json` | `playlists` [{`id`, `title`, `lang` (en/es/und), `count`, `channel_id`, `url`}], `backfilled_at`, `detail_fails` {video id: per-video detail failures — 3 → not asked again; a bot check, captcha, rate limit or time-out is not counted}, `channel_ids`; `stats.retired_channel_videos` (the run a channel leaves `sources.youtube.channels`: its videos marked `gone`) |
| `instagram.json` | `profiles` {gv/lv: {`username`, `name`, `full_name`, `url`, `followers`, `posts`, `owner_id`, `checked`, `avatar`}}; `removal` {shortcode: {`checked`, `missing`}} — the removal sweep's marks (since October 2026: a post no longer listed is looked up again — since November 2026 in the full update and the midday and evening refreshes, every kept post about once a week; two "not there" answers ≥ 12 h apart remove it with its picture — an answer counts only when an embed of a post of the same account and kind, post or Reel, worked after it in that run); `stats.removal` {`checked`, `missing` [ ], `removed` [ ]}; `stats.retired_accounts` {key: posts removed} (the run an account leaves `sources.instagram.accounts`) |
| `pdfs.json` | `crawl` {`known_pages`, `crawled_pages`, `pdfs`, `last_run_pages`}; `hub_problems` [{`url`, `status`, `since`}] (since October 2026; always written, `[]` when all is well) — the hub / kit pages (`HUB_PATHS` order) asked for this run that gave no readable page: `status` an HTTP code (404, 410, 503 …) or a word (`"no-response"`, `"login"`, `"offsite"`, `"not-html"`, `"robots"`, `"too many redirects"`, `"read: too slow"` — since round 39, a page whose body did not come in within `PAGE_MAX_SECONDS` (60 s) —, `"read: <ExceptionName>"` — an error while the body came in; since round 39 the body is read with urllib3's own reads (`crawl_pdf.read_chunks`), so the name is urllib3's, such as `ProtocolError` or `ReadTimeoutError`, where it used to be requests' `ChunkedEncodingError` or `ConnectionError`), `since` the UTC start of the failing streak (a 304 or a page reused from the run's memo counts as fine); crawler counters are in `stats`, with `stats.pruned_pages` (pages forgotten this run) and, when there are problems, `stats.warnings` ("N main page(s) of the magazine sites did not load: aagrapevine.org/gvr-resources (404 since 2026-10-06) — checked again every day"; "robots.txt of www.aagrapevine.org did not answer properly (HTTP 503): its pages were left for the next run"); a run in which that kept every due page unread is not ok (`crawl.run_verdict`, since October 2026): `ok: false` with "no page could be read: robots.txt of www.aagrapevine.org (HTTP 503) did not answer properly — site down?" (or the older "no page could be fetched (N errors) — site down?"), so `updated` keeps the last success; a paused search (`minutes_per_run: 0`) writes `hub_problems: []` with its fresh `attempted` (§1) |
| `drive.json` | `empty_folders` {folder id: since} (since October 2026): folders (or the root) that listed empty although they held files — their files are kept (`held`, `drop: false`) until a run at least `HOLD_CONFIRM_HOURS` = 12 hours after `since` finds the folder empty again (then they go: `changes.confirmed`; a run sooner than that keeps them, since round 39) or lists them again · `removed` {file id: {`first_seen`, `date`, `removed` (the day it left)}} (since round 39): the files that left the site in the last `REMOVED_KEEP_DAYS` = 30 days — ids and dates only, never a name; one that comes back keeps them (`stats.returned`, not `stats.new`) |
| `events_external.json` | `cache`, `sitemap` (module bookkeeping — not used by the site; a cache entry is per event page: `at` the last time it was asked for, `ev` the parsed event, `http`, `fails`; since round 39 `missing_since` — the first 404 / 410 of a page still listed, its event kept until a second one at least 7 days later makes it `gone`) |
| `meetings.json` | `feeds` [{`id`, `name`, `url`, `lang`, `ok`, `count`, `method` (feed/page), `key_from` (secret/config/key_source — never the key), `error` (a bot check since October 2026: "<host> answered with a bot check (HTTP 202) — nothing is wrong on our side; the last good list is kept", the office's previous meetings kept; a robots.txt that answered 5xx / 429 or nothing: "<host>'s robots.txt could not be checked (HTTP 503) — nothing was read; the last good list is kept" (or "(no answer)"; `RobotsUnavailable`), while "… robots.txt does not allow reading <path>" means only that its rules really refuse the page; `stats.warnings` prefixes the office's name), `note`, `updated`, `attempted`}], `type_labels` {code: {en, es}}. `extra.end_time` may be earlier than `time` when the meeting runs past midnight and lasts at most 3 h (`MEETING_OVERNIGHT_HOURS`; `23:00`–`00:30`); a longer one is dropped as before. Items: `mtg:<hash>` (kind `meeting`, `title` = name, `url` = the meeting's page; `extra` = `day`, `time`, `end_time`, `location`, `address`, `street`, `zip`, `city`, `county`, `state`, `lat`, `lng`, `approximate`, `region`, `district`, `types`, `attendance`, `in_area`, `sources`) |
| `quote.json` | `history` {gv/lv: [{`pub`, `lang`, `date`, `heading`, `text`, `attribution`, `source`, `source_lang`, `url`, `signup_url`, `seen` (the UTC time that day's quote was first read; kept on later reads; null in an entry written before these times were kept — it never gets one)}]} — the last 14 days, newest first, one per day (raw only: the guard against a page going back to an older quote, and the times behind `status.json` → `quote_days`; never shown as such). Since October 2026 a heading's date is taken only inside `heading_window` (365 days back to tomorrow, Central); an entry or item dated after tomorrow is dropped, and `stats.warnings` says what happened ("gv: dropped the stored quote of …", "… is already known — kept the newer", "… — over 14 days old …"). Items: `quote:<pub>:<date>` (kind `quote`, `title` = the official heading, `url` = the page anchor; `extra` = `pub`, `text`, `attribution`, `source`, `source_lang`, `signup_url`, `date_label`, `date_from_heading`, `block` (teaser/embed/anchor), `node`) |
| `shop.json` | `bulk_discounts` {`source_url`, `tiers`, `note` {en?, es?}}, `types` {gv/lv: {print/digital/complete: {`text`, `lang`, `url`}}}, `listings` [{`pub`, `region`, `url`}], `types_checked` (ISO; type descriptions are re-read every 30 days), `specialty_checked` (ISO; specialty pages are re-read every 7 days), `price_memory` {effective day: {`sub:…` item id: [prices], `botm:<pub>:<sku>`: [regular prices]}} (since round 39 a list: every distinct price read in the last `MEMORY_WINDOW_DAYS` = 45 days before the day, at most 6, so a short store sale on the last read is not taken for the old price; an older file's single prices are still read, `known_prices`) — for each announced price change (`config/site.yml` price_changes), the 1-year prices it affects (and, when it changes the book prices, each Book of the Month's regular price, by its book) as the reads BEFORE its day found them: a read more than 45 days before the day replaces the prices it found, one in the last 45 days adds a price not seen yet — a plan or book it did not find keeps what it had, and changes on the same day share one memory —, frozen from the day on (with the clock after the reads, so a run that started before midnight never files a later price as "before"); build_data compares later reads with it (`scripts/sync/price_changes.py` `remember` / `resolve` / `book_stale`); the memory of a change no longer in the settings is kept 400 days after its day (a typo that makes the block unreadable never loses it), then dropped. `botm_blurbs` {pub: {blurb key: {`url`, `sku`}}} — the book each Book of the Month page text was first seen with (the newest 24 per store; a text first seen with another book is a leftover, `shop.py` `remember_blurb`). Items: `botm:gv` / `botm:lv` (kind `botm`; `extra` = `pub`, `page_url`, `price`, `sale_price`, `discount_pct`, `currency`, `sku`, `starts`, `ends`, `month`, `month_label`, `offer_text`, `product_name`, `image_src`, `read` (the day these prices were read, Central; an offer kept from an earlier read keeps its day), `blurb_from_product` (true: `summary` is the product page's text — the offer page has none, or its text belongs to an earlier book)), `sub:<pub>:<region>:<sku>` (kind `subscription`; `extra` = `pub`, `region`, `listing_url`, `type`, `term_months`, `price`, `currency`, `sku`, `volume`, `position`, `image_src`) and `special:<pub>:<sku>` (kind `specialty`, `summary` = the short description; `extra` = `pub`, `type` (cards / planner / calendar / holiday / other), `price`, `currency`, `sku`, `volume`, `trilingual`, `pack`, `page_url`, `position`, `image_src`, `missing_since` (a seasonal item the stores no longer show, YYYY-MM-DD)). `stats.specialty_out_of_season` lists those ids on every run |

`articles.json` → `archive_state` — the archive listings (aagrapevine.org/archive, aalavina.org/archivo):
```json
{ "gv": { "backfilled": "2026-09-23T23:31:00Z",   // first full walk back finished (absent until then)
          "backfill_days": 120,                    // how far back it went (--backfill-days)
          "resume_page": 14,                        // only while an interrupted backfill is pending
          "backfill_stopped_at": 40,                // only when the backfill was given up (see below)
          "last_run": "…", "pages_last_run": 1, "new_last_run": 0,
          "oldest_seen": "2026-05",                 // oldest issue on the pages read last run
          "error": "page 0: no answer" },           // only when the last run had a problem
  "lv": { … } }
```
A daily run after the backfill reads page 0 and stops at the first page whose stories are all known.
Delete `archive_state` (or raise `--backfill-days`) to walk back again.
Safety stops for a site whose page links break: a page that still offers "Next" but lists only stories
already read earlier in the same run ends the walk (`error` "page N repeats stories of earlier pages
(pager broken?)", and the source shows as failing on /status/); an unfinished backfill that would have to
resume deeper than 6 pages per month of `--backfill-days` (at least 2 × `--archive-pages`; 40 for 120
days) is given up: it is marked `backfilled`, with `backfill_stopped_at` and an `error`, so it stops
costing requests.

`detail_state` holds only records whose article page still has something to tell. A Grapevine
"Online Exclusive" page prints no section, so for it title + paywall flag (`free`) count as complete and
it is read once.

A story's issue comes from its address — La Viña's in both forms, `/revista/septiembre-octubre-2026/<slug>` and,
since January–February 2027, glued `/revista/enerofebrero-2027/<slug>` (key `2027-01`: two FULL month names, the
second the month after the first; `articles._glued_pair`) — else from the printed issue label. An issue that is not
out yet prints no label at all (the archive's line is " |  Nuevos", its pages' " | Nuevos | En cada edición"), so
for it the address is the only source. Page 0 with no story gives `error` "page 0: no stories found" (the
envelope's error: "<pub>: the archive page lists no stories (layout changed?)"); since round 49, page 0 whose
stories are listed but none of whose addresses names an issue that can be read gives "page 0: N stories but no
issue readable from their address (e.g. /revista/…)" (the envelope's: "lv: the archive page lists N stories but no
issue can be read from their address (e.g. …) — the address format changed?"), and any page with such stories is
also a warning in the run's log. La Viña's glued addresses read as "no stories found" from December 9, 2026 until
round 49.

`articles.json` → `issues`, the archive-only entries (round 49, `articles.archive_issues`): the next issue's stories
go online in the archive days before the hub lists the issue (Grapevine's January 2027 from December 7–8, 2026,
while the hub still showed December), and the site reads an issue's cover only for issues in `issues`. So each issue
NEWER than its magazine's newest hub entry — at most `ARCHIVE_ISSUES_AHEAD` = 2 issues ahead (Grapevine 2 months,
La Viña 4) and never more than `ARCHIVE_ISSUES_MONTHS` = 3 months past the current month (Central) — that has live
stories (status not `gone`) gets an entry of its own, made or refreshed on every run after the archive step (also
under `--no-archive`, from the stories earlier runs kept; only for a magazine with at least one hub entry):
```json
"gv:2027-01": { "key": "2027-01", "publication": "gv", "label": "January 2027", "source": "archive",
                "cover": "/assets/cache/articles/<hash>.webp",
                "cover_src": "https://www.aagrapevine.org/sites/default/files/2026-12/GV%20JANUARY%2027.jpg",
                "cover_size": [2000, 2857] }      // the cover fields only once the cover step has found it
```
`label` is the stories' most common printed issue label (tidied: a glued "enerofebrero 2027" → "Enero / Febrero
2027"), else one made from the key. No `hub`, `seen`, `url`, `image`, `description` or `theme`. build_data counts
only entries with `hub` as hub issues (`Ctx.hub_issues`), so the stories of an archive-only issue stay back catalogue
— not in What's New, no "New" badge, no local thumbnails except Texas writers' — until a hub lists the issue; its
editor's letter is still read for the cover (`cover_tries` / `cover_checked` as for any entry). The day a hub lists
the issue the entry becomes a hub entry: `source` is dropped and the cover fields kept; one that has no cover yet
starts its tries afresh (they may have run out before the issue was out). An archive-only entry whose issue has no
live story left is removed; an entry with `hub` is never touched by this step.

`cover_src` / `cover_size` (since round 49, any entry): when the cover step takes the cover from the letter page, it
also keeps the publisher's full-size picture — `cover_src`, its absolute https address (an http one is upgraded;
anything else is not kept) — and `cover_size`, [width, height] as the page declares it (absent when it declares
none). When the page now declares a landscape picture (the cover is then the letter's older thumbnail) neither is
kept. A cover adopted from the letter's own thumbnail (`adopt_covers`), and every cover found before round 49, has
neither: the letter is not read again once an issue has its cover. They exist for status.json
`covers_watch` (`picture`, `picture_size`) and the "A magazine cover is missing" issue. Neither `source` nor
`cover_src` / `cover_size` reaches data/site/articles.json (build_data copies a fixed list of fields).

### Site file top-level keys

| site file | key | shape |
|---|---|---|
| `instagram.json` | `profiles` | {gv: {username, name, full_name, url, followers, posts, owner_id, checked, avatar}, lv: {…}} — config order; names are brands (no i18n) |
| `videos.json` | `playlists` | [{id, title, lang (en/es — `und` is detected), count, channel_id, url, `i18n.title`, `machine`}] in the channel's order. Since October 2026 `id` (the YouTube playlist id) is also what a Watch address names (`/watch/?pl=<id>`, Watch's page JSON `plIds`) and what Listen's "Spoken stories from La Viña" / "Historias habladas de La Viña" card links (§3, *Files the pages fetch*) |
| `episodes.json` | `shows` | [{key, name, title, feed, description (plain text), image, language, web, apple, spotify, amazon, episodes, lang, `i18n.title`, `i18n.description`, `machine`}] in config order; a description that ends with its own translation in parentheses (La Viña's) is split into its two languages — `description` is the show's own half, never machine-made |
| `articles.json` | `issues` | [{id "gv:2026-10", publication, key, label, theme, description, url, image, cover, hub, lang, `i18n.theme`, `i18n.description`, `i18n.label`, `machine`}] newest `key` first. An issue known only from the archive (round 49, §5 *Raw envelope extras*) is here too, with its label and cover but no `hub`, theme, description, url or image (never `source`, `cover_src` or `cover_size`: build_data copies these fields only). `i18n.label` is written by rules: GV monthly "October 2026" / "Octubre 2026"; LV bimonthly (odd key month) "September / October 2026" / "Septiembre / Octubre 2026" |
| `events.json` | `cancelled` | since round 37, always written (`[]` when none): the cancelled events (`extra.cancelled: true`), the same item shape as `items`, split out at write time — after translation and the keep rules — by build_data `split_cancelled`; a cancelled event that is over is kept `CANCELLED_KEEP_PAST_DAYS` = 90 days (outside the 12 places of past events), for the calendar feeds. A cancelled event stays among the events through the merges, so its copy on an .ics feed or La Viña's calendar is still recognised and never shown as an event of its own; What's New leaves it out, and a Drive flyer only it uses (`cancelled_flyer_ids`); `carry_unreadable` keeps it cancelled. The build makes the same cut itself (`src/_data/db.js` → `eleventy/cancelled-events.js`: `db.events.cancelled` is always an array, and an item of `items` that is marked cancelled, or whose own content/events file says so now, moves there; flyers only cancelled events use leave `db.drive.items` and `db.whatsnew.items`; env `CONTENT_EVENTS` names another folder for the files, for tests) |
| `whatsnew.json` | (per item) `wn_date` | the news date used for sorting (ISO UTC) |
| `booth.json` | `collections`, `problems` | [{id, label, count}] · [{file, problem, problem_es, code}] — its own item shape, §3 *booth.json* |
| `writers_archive.json` | `files`, `since`, `counts` | the archive files in use · each file's first year · stories per scope (neta65 / texas) and magazine — its own item shape, §3 *writers_archive.json* |

### Item `extra` fields per kind (site files carry the same `extra` as raw)

| kind (file) | extra fields | extra i18n |
|---|---|---|
| episode (`episodes`) | `audio_url`, `audio_type`, `audio_bytes`, `duration_sec`, `season`, `episode`, `episode_type`, `show`, `show_name`, `show_web`, `link`, `player_url`, `apple`, `spotify`, `amazon`; for a show with `weekly_open` in config: `weekly_open` ("grapevine" / "lavina": the meeting it records), `meeting_date` (YYYY-MM-DD: the date in its title, else the meeting's date in its description — `podcasts.meeting_date`; absent when none is found), `generic_title` (true when its title, its numbering aside, is only the show's name, or is the same for several of the show's episodes: the site then calls it "Meeting of <meeting_date>") | — |
| video (`videos`) | `video_id`, `channel_id`, `duration_sec`, `playlists` [names], `is_short`, `views`, `is_live_recording`, `date_approx`, `season`, `episode` (podcast videos only) | — |
| post (`instagram`) | `shortcode`, `account`, `username`, `media_type`, `thumb`, `embed_url`, `permalink`, `is_reel`, `manual`, `strategy`, `caption_known`, `embed_checked` | — |
| article (`articles`, `spotlight`) | `publication`, `issue_key`, `issue_label`, `issue_date` (cover date), `issue_theme`, `issue_url`, `topic`, `section`, `author`, `author_location`, `subtitle`, `teaser`, `free`, `online_exclusive`, `department` (bool); written by build_data: `geo`, `pub_date` (below) | `section`, `topic`, `issue_theme` (machine); `issue_label`, `author_location` (rules — from `geo.label_en/label_es`, only when a place is known) |
| pdf (`pdfs`) | `host`, `file_url`, `filename`, `size_bytes`, `pages`, `thumb`, `referrers` [{url, title}], `upload_month`, `link_texts`, `event_date`, `doc_lang`, `multilingual` (`true` when one file holds several languages — two or more page languages, language-only links for 2+ languages, or a heading such as "Catalog • Catálogo • Catalogue"; otherwise `null`: such a file takes the host site's language and gets no "(Spanish)" title suffix), `section` (heading on the referring page), `external`, `orphan`; after the curation rules (§3 *pdfs.json*): `duplicates` (other addresses of the same file), `kits` (every rep kit it is in), `versions` (language editions), `same_file` | `versions[].i18n_title` |
| topic (`editorial`) | `publication`, `theme`, `evergreen`, and for dated themes `issue_key`, `issue_label`, `deadline`, `due_text`, `pdf_url`; Grapevine's also `submit_url`, `guidelines_url` (and its suggested topics `topic_type`: `department` / `always_needed`); La Viña's (its yearly themes document — `pdf_url` and the item's `url`) also `submit_email`, and the item's `summary` for a year whose document gives questions for its themes | `issue_label` (rules: La Viña's bimonthly from its two months); `theme` when it differs from the title |
| meeting (`weekly_open`) | `zoom_id`, `zoom_url`, `passcode`, `day`, `time`, `time_central`, `sentence`, `weekday`, `start_local`, `timezone`, `next_start`, `url`, `player_url`; La Viña item (`weekly_open_lv`, §2): no `sentence`/`player_url`, plus `starts`, `source_note`, `own_i18n` | written by rules from weekday/start_local/timezone: `day` ("Wednesdays"/"Miércoles"), `time` ("Noon Eastern"/"mediodía (hora del Este)"), `time_central` ("11:00 AM Central"/"11:00 a. m. (hora del Centro)"), `when` ("Wednesdays at 11:00 AM Central"/"Los miércoles a las 11:00 a. m. (hora del Centro)" — capitalized for a line of its own; a sentence lower-cases the first letter), `sentence` (join line with Zoom ID + passcode). Machine-translated only if those fields are missing |
| event (`events`) | common: `start`, `end`, `all_day`, `location`, `online_url`, `flyer_url`, `flyer_thumb`, `city`, `state`, `past`; `tentative` (`true` only: details to be confirmed), `location_tba` (`true` only: the place is not known yet — "Venue to be announced"; decided by the item's own `location`, by `location_es` / `location_en` only when there is no `location`). Committee: `location` (the platform, "Google Meet"), `online_url` (`meeting:` `online_url`, else an older `zoom_url`), `meeting_id` (a Google Meet code or a Zoom ID), `passcode` (`null` on Google Meet), `recurring`, `flyer_url` / `flyer_thumb` (`meeting: flyer_match`, the `flyers` folder only), `speaker` (only on a date with a guest speaker: `{name, position: {en, es}, topic: {en, es}}` — never `confirmed`). Recurring (category `recurring`, below): `recurring` (`true`), `series`, `rule`, `recurrence_label`, `host` (`neta` / `lv` / `gv`), `online` (it has an `online_url`), `platform` ("Zoom" …, else `null`), `meeting_id` (else `null`), `contact` (an e-mail address, else `null`). External calendar: `platform`, `online`, `scope`, `site`, `country`, `website`, `organizer`, `date_text` (its `lang` is its words' — title and summary, its own city's name aside: "65th El Paso Jamboree" is English —, else its magazine's: events_external `event_lang`); a listing of a month a series skips also `series_of` (the series key), `host`, `online_url`, `meeting_id`, `contact`, `flyer_url`, `flyer_thumb` (from the series — build_data.series_moved_dates). Drive flyer: `drive_id`, `is_pdf`, `is_image`; since November 2026 a Drive flyer's, an External calendar's and an .ics feed's event also `slug` (its readable address, "2026-10-31-grapevine-committee-crash": its day and its first title, pinned from the last events.json by its id — build_data `pin_event_slugs`) and `slug_aliases` (the readable addresses it had before its day changed, at most 5; absent otherwise); a dated flyer of a recurring series on another day also `series_of` (the series key), `host`, `online_url`, `online`, `platform`, `meeting_id`, `contact` (from the series — build_data.series_dated_flyers; the series' `title` / `summary` too, see the i18n column). Manual: `body_md`, `slug`, `file`, `own_i18n`; `flyer_url` = the file's `flyer:` (a Drive copy, `https://drive.google.com/file/d/<id>/view`: the pages take its picture from the Drive by its id — committee.js `normalizeEvents` — so `flyer_thumb` stays null unless the file gives `image:`); `host` (`lv` / `gv` only: a file's `host:`), `meeting_id` (a file's `meeting_id:`), since round 54 `passcode` (a file's `passcode: "…"` — a Zoom meeting's passcode, text only: kept when it is written in quotes, has Zoom's alphabet and length — letters, digits and `@ * _ - .`, at most 10 characters: scripts/sync/weekly_open.py `PASS_CHARS`, `PASS_MAX` — and the file gives an `online_url` or a `meeting_id`; else left out and listed on /status/, in words that never repeat the value — scripts/sync/announcements.py `event_passcode`. ONE place of the site reads it: the "Join online" row of the event's own page's Details, while the event is to come, in `data-nosnippet` — eleventy/event-page-model.js `facts`; beside it the page prints the text without its sentences that say how to join, the model's `about`. The calendars, the cards and the search never read it: they keep the text's own sentence), since round 46 `online` (`true` only: a file's `online:` — held online; without an `online_url` its link is not published), `platform` ("Zoom", "Google Meet" …: the platform an `online:` line names, only without an `online_url` — else build_data takes it from the link, `platform_of`) and `contact` (a file's `contact:`, one e-mail address — scripts/sync/announcements.py `event_online` / `event_contact`; an online event with a `contact` and no `online_url` gets the pages' "Ask by e-mail for the Zoom link", committee.js `shapeEvent` askLink), each only when the file gives one, `organizer` (since round 35: a file's `organizer:` — the name of the committee or group that organizes it when it is not us, "District 87 La Viña Committee", never a person's; plain text of at most 100 characters with no web or e-mail address in it, else left out and listed on /status/ — scripts/sync/announcements.py `event_organizer`; the Event's `organizer` in the pages' structured data, eleventy/filters/committee.js `eventLd`), `organizer_url` (a file's `organizer_url:`, an `https://` address, only with an `organizer`; absent otherwise — an External calendar's `organizer`, words read from its page, is never used); since round 37 `cancelled` (`true` only), `cancelled_note` (`{en?, es?}`) and `type` (one of the 16 kinds); since November 2026 `district` (a district's number as text, "87": a file's `district:` — announcements.py `event_district`) and `language` (`en` / `es` / `both`: a file's `language:` — `event_language`), each only when the file gives one — §2, *Per-source `extra`*; `also_in_feed` (the key of an .ics feed that lists the same event — also on a flyer, committee or recurring event) + `feed_match` (`url` / `online` / `title`); `also_on_calendar` (`lv-calendar` / `gv-calendar`: Grapevine's or La Viña's own calendar lists the same event — also on a flyer, committee or recurring event) + `calendar_match` (`url` / `online` / `title`); since round 50 on a Manual event also `calendar_ids` (the ids of those listings, `["ev:lvcal:38bd9dd925aa"]`: their old addresses on the site, `/events/ev-lvcal-…/`, send people on to the file's page — eleventy/event-redirects.js `oldAnchors`) and `slug_aliases` (a listing's readable addresses of the last events.json that differ from the file's name, and since round 60 the names in `moved_from`, the file's `moved_from:` line: a list of the names the file had before — build_data `pin_event_slugs`; both carried over from the event's own record in the last events.json, the last 5 of each, so they outlive the listing); a Manual event with `type` `calendar` (a file written for such a listing) is shown as that calendar's event — committee.js `calendarOf`. `host` on any event: `lv` / `gv` = La Viña's or Grapevine's own event that the committee shares — the pages show it with the Grapevine / La Viña calendars, in that magazine's colour (not to be confused with a document's `host`, a website). .ics feed (category `neta65` / `ics` / `gv-calendar` / `lv-calendar`, source `calendar`): `feed` (the feed's key), `uid` | committee meetings and recurring events (and a listing or dated flyer taken into a series: `series_of`): fixed human `title`/`summary` in both languages; recurring: `recurrence_label` (rules); manual: `body_md` (+ the file's own `title_es` / `summary_es`, never machine-translated); `location` (the file's `location_es` / `location_en`, or the site's own words for a place not known yet — never machine-translated) |
| document / slides / photo / video_file / form (`drive`) | `file_id`, `mime`, `name`, `panel`, `panel_label`, `path`, `album`, `view_url`, `preview_url`, `download_url`, `thumb_url`, `image_url`, `is_image`, `is_video`, `is_pdf`, `file_type`, `folder_id`, `folder_url`, `folder_chain`, `modified_text`, `size_bytes`, `duration_sec`, `shortcut_id`, `generic_name`, a magazine's front cover: `cover` (§2 *Magazine covers*: {pub, year, month, issue, months, key}), flyers: `event_date`, `event_end_date` (since October 2026: the last day when the name gives a range of days — "Assembly March 14 - 16, 2027", "2027-03-19 - 2027-03-21 …", "Asamblea del 14 al 16 de mayo de 2027"; `events.json` `extra.end` is then that day, or that day's end time when the name gives one), `event_title`, `event_time`, `event_end_time`, `event_location`, `event_tz` (the IANA zone when the name gives one — "12 p. m. (hora del Este)"; else the time is Central) / `event_month` (camera / WhatsApp / screenshot names are no event; a month and year with no day — "March 2027", "marzo de 2027" — gives only `event_month`, while a Spanish first written "1° / 1º / 1.º / 1ro / primero de marzo de 2027" is a whole date), forms: `form_closed`, `form_signin_required`; raw only — the booth folder's files (category `booth`, never in a site item list): `booth`, `modified`, a message's `body_md` (§3 *booth.json*) | `album` (photos in a sub-folder) |
| announcement (`announcements`: the bulletin's posts) | `body_md`, `expires`, `publish`, `pinned`, `slug`, `file` (`content/bulletin/<name>.md`), `link`, `own_i18n` | `body_md` (+ the file's own `title_es` / `summary_es`) |

#### Recurring events (category `recurring`; build_data.recurring_events)
One item per date of each `recurring_events:` entry in `config/site.yml` — with the top-level `events_until`
(since round 30: `"2028-12-31"`) every date from this month through that day's month, at least this month and the
12 after it, at most 60 months (`meeting.window_dates` over `meeting.window_months`; on Nov 13, 2026: the booth's
26 dates, Nov 14, 2026 … Dec 9, 2028, the Grapevine Meeting's 24 from its first date, Jan 6, 2027, La Viña's workshop's 20), or the next
`months_ahead` (default 6) when that list is longer; without it (or with one that is not a date — ignored, and
named in `problems.recurring_events`) the next `months_ahead` dates — plus the dates of the last 90 days (those
have `extra.past: true`; the pages never list them, the calendar feed keeps them for subscribers). A date in the
entry's `cancelled_dates` (since round 39: dates of the rule, each a date or `{date, note, note_es}` —
`meeting.check_cancelled_dates`; one that is not a rule day is ignored and named, one also in `skip_dates` counts as
cancelled) is made as usual with `extra.cancelled: true` (and `extra.cancelled_note` {lang: text}), so events.json
lists it under `cancelled` — its notice page, "Cancelled" in the calendar files —, and the rule-based lists of the
pages (`monthlyRule`, which also puts it in `skip_dates`; `seriesNext`'s `rule.cancelled`) leave it out; a dated
Drive flyer of a series' date whose name says CANCELLED / CANCELADO (`extra.event_cancelled`, drive.py) cancels that
date the same way. /events/ and the calendar feed list only these; the /monthly/ posters work out later months from
the same rule, `site.recurring_events`:
```json
{ "id": "ev:recurring:citywide-dallas:2026-10-10",      // key + local date: stable (calendar UID, card anchor)
  "source": "committee", "kind": "event", "category": "recurring",
  "url": "https://citywidedallasaa.org",                // the entry's `url`, or "/events/" without one
  "title": "GV/LV booth at CityWide Dallas", "lang": "en", "date": "2026-10-10T22:30:00Z",
  "first_seen": null, "tags": ["recurring"],
  "extra": { "start": "2026-10-10T22:30:00Z",           // 17:30 CDT; "2026-11-14T23:30:00Z" = 17:30 CST
             "end": "2026-10-11T00:30:00Z", "all_day": false,
             "location": "Lovers Lane United Methodist Church, 9200 Inwood Road, Dallas, TX 75220",
             "city": "Dallas", "state": "TX",              // read from the location (or the entry's city/state):
                                                          // its last "City, ST" (geo.city_state — since round 39 a
                                                          // street's "NE Loop 820" is never the state)
             "online_url": null, "flyer_url": null, "flyer_thumb": null,
             "recurring": true, "series": "citywide-dallas",
             "rule": {"week_of_month": 2, "weekday": "saturday", "start": "17:30", "end": "19:30"},
             "recurrence_label": "Every second Saturday of the month · 5:30 – 7:30 PM",
             "host": "neta", "online": false, "platform": null, "meeting_id": null, "contact": null, "past": false },
  "i18n": { "title": {"en": "GV/LV booth at CityWide Dallas", "es": "Mesa de GV/LV en CityWide Dallas"},
            "summary": {"en": "…", "es": "…"},
            "recurrence_label": {"en": "Every second Saturday of the month · 5:30 – 7:30 PM",
                                 "es": "Cada segundo sábado del mes · 5:30–7:30 p. m."} },   // thin spaces around " – ", no-break in "p. m."
  "machine": [], "is_new": false }
```
* `title`/`summary` are the committee's own words (`title_es`, `summary_es`); a language left out is
  machine-translated and listed in `machine`. `recurrence_label` is written by rule, never translated,
  with the committee meeting's words (src/_i18n/committee.json `committee.rule` / `committee.ord.*`: "Every
  third Wednesday of the month"). `rule` is the entry's rule in the shape of `meeting:` (the end as used:
  a missing one is start + 1 hour); the web pages build the line from it with the meeting's own helpers
  (committee.js `recurrenceText`: same words, the browser's clock format) and fall back to `recurrence_label`
  — either way with the time zone added ("… 5:30 – 7:30 PM Central time" / "… 5:30–7:30 p. m., hora del
  Centro"): the line goes into the calendars' description, beside a start a calendar shows in its reader's zone.
  An entry's `starts` (the Grapevine Meeting's `"2027-01-06"`) leaves out every date before it, the past 90 days
  included. The build leaves out such a date too while this file still has it (a `starts` moved later, before the
  next sync: src/_data/db.js → eleventy.config.js `beforeFirstDate`, a `[events]` log line; since round 36).
* Never `is_new`, never in `whatsnew.json`, never in the /events/ "Past events" list while its series has a page (since
  round 43 the last dates of a series without one are there). The calendar files, which keep a past date 90 days, link
  its own page (or the page of ours its `url` names). Home and search show only the next date of each `series`; the
  monthly digest lists the date that took place.
* La Viña's monthly workshop (`lv-monthly-workshop`) — an event La Viña holds, online only — differs only in:
  ```json
  "url": "/events/",                                     // no page of its own on aalavina.org
  "extra": { "location": null, "city": null, "state": null,
             "online_url": "https://us06web.zoom.us/j/81595931777", "online": true, "platform": "Zoom",
             "meeting_id": "815 9593 1777", "contact": "lveditorial@aagrapevine.org", "host": "lv",
             "flyer_url": "https://drive.google.com/file/d/<id>/view",              // flyer_match: the newest
             "flyer_thumb": "https://lh3.googleusercontent.com/d/<id>=w600", … }   //   matching Drive file
  ```
  `flyer_url` / `flyer_thumb`: the date's own Drive flyer (a name starting with that date), else its month's,
  else the newest undated one matching the entry's `flyer_match` (build_data.series_flyers / pick_flyer);
  `null` when none matches.
* Our Grapevine Meeting (`grapevine-meeting`) — ours (`host: neta`), online only, in the committee meeting's Google
  Meet room — differs from the booth in:
  ```json
  "id": "ev:recurring:grapevine-meeting:2027-01-06",     // its first date (`starts`): none before it
  "url": "/meetings/#grapevine-meeting",                 // a page of this site: the pages add /es/ and the address
  "title": "Grapevine Meeting",                 // es: "Reunión de Grapevine (en inglés)"
  "extra": { "start": "2027-01-07T01:00:00Z", "end": "2027-01-07T02:00:00Z",   // 7:00–8:00 PM CST
             "location": null, "city": null, "state": null,
             "online_url": "https://meet.google.com/rva-tmst-vdb", "online": true, "platform": "Google Meet",
             "meeting_id": "rva-tmst-vdb", "contact": "grapevine@neta65.org", "host": "neta",
             "rule": {"week_of_month": 1, "weekday": "wednesday", "start": "19:00", "end": "20:00"},
             "recurrence_label": "Every first Wednesday of the month · 7:00 – 8:00 PM", … }
  ```
  The pages label its `meeting_id` "Meeting code" (letters: a Google Meet code; digits are a Zoom "Meeting ID").
* Entries with a mistake are skipped; `status.json` → `problems.recurring_events` says which and why — and also
  which date to add to `skip_dates` when an outside calendar lists the series (the same online room) on
  another day of a month whose rule date is still to come and is not listed itself (build_data.series_listing_notes).
* A month the rule skips is left to the host's calendar: its listing there (the same online room, one day) is
  that month's date of the series (build_data.series_moved_dates) — still the calendar's event (its id, `url`,
  category `lv-calendar`, `all_day`), with the series' `title` / `summary` / `lang` / `machine` and fixed
  `i18n.title` / `i18n.summary`, and `extra.series_of` (the series key), `host`, `online`, `online_url`,
  `platform`, `meeting_id`, `contact`, `flyer_url` / `flyer_thumb` (the date's flyer) filled from the series.
  The date's flyer is one named for that day or month; the series' undated flyer only when the listing keeps the
  series' weekday and start time (a day-only listing on that weekday counts: since round 50, build_data.pick_flyer
  `regular`, `_keeps_rule_time` — one on another weekday or at another time gets none: the regular flyer's
  "jueves, 3 p. m." would be wrong for it). The pages are stricter than the data: `eleventy/filters/committee.js`
  normalizeEvents' `ruleFlyers` hides a series' undated flyer on every date with `extra.series_of`, so the flyer such
  a day-only Thursday keeps in `events.json` is shown by no event page (nor, until round 54, by "Flyers of similar
  events": since then a monthly series' pages have no "Similar events" at all — a series' other flyers are its own
  dates' —, and a workshop's "Similar events" never shows a flyer of its own series).
* A dated Drive flyer of the series (its name matches `flyer_match`) on a day that is none of the series' dates
  is a date the host moved (build_data.series_dated_flyers): still the flyer's event (its id `ev:flyer:…`,
  category `flyer`, its day, time, `url` and flyer), with the same series' `title` / `summary` / `lang` /
  `machine`, fixed `i18n.title` / `i18n.summary` and `extra.series_of`, and `host`, `online_url`, `online`,
  `platform`, `meeting_id`, `contact` filled from the series. (On one of the series' dates it is that date's
  flyer, not an event.)

#### Events from several places; several days (`events.json`)
* **What stays of the past** (`build_data.order_events`): the upcoming events (soonest first, `extra.past: false` —
  an event counts as upcoming until 24 hours after its end: cutoff = the run's time − 86,400 s), then the newest
  `PAST_EVENTS_KEEP` = 12 past one-off events and every date of a `recurring_events:` series from the last
  `RECURRING_KEEP_PAST_DAYS` = 90 days, which do not use up those 12 places (`extra.past: true`, newest first). A
  committee meeting is never kept as a past event: it leaves the file with the first run more than 24 hours after
  its end. That is all the pages can know of past events: the *Past events*
  list on `/events/`, the calendar feeds, the monthly digest's month and, since October 2026, the chair's Area
  report (*Recent activities*: §3, *The chair's report to the Area*), which says from which day its list is complete.
* **Several days.** An all-day event's `extra.start` / `extra.end` are dates and `end` is the LAST day
  (content/events `start: 2027-03-19`, `end: 2027-03-21`; an .ics feed's exclusive `DTEND;VALUE=DATE:20270322`
  is turned into `2027-03-21`). Its end counts from 23:59 Central on its last day (`event_end_ts`), and like
  every event it keeps `past: false` for one more day after that (`build_events` cutoff = now − 24 h: an
  assembly ending Sunday Mar 21 is `past: true` from 23:59 on Monday Mar 22). The pages do not wait for
  that: they hide it at midnight after its last day (`chicagoDayEndMs`). The pages show a date range; the
  calendar feeds write `DTSTART;VALUE=DATE:20270319` + `DTEND;VALUE=DATE:20270322`.
* **When an event is over** — the same instant on every page, so none disagrees between builds
  (`eleventy/filters/committee.js` `eventSpan` / `eventEndMs`): `/events/` and `/meetings/` (the card's
  `past` and `data-cm-expire`, the calendars' end), the home page (`homeEventEnd` → `data-gv-expire`), the
  monthly toolkit (`overAt` → `data-mp-over`) and the district report (`upcomingEvents`). An all-day or
  date-only event: midnight Central after its last day (an `end` given as an instant: its Central day, or the
  day before when it is exactly midnight). A timed event: its `end` (a date as its end: midnight after that
  day). A timed event without an end — or with one that cannot be read or is not after its start — lasts one
  hour (`EVENT_NO_END_MS`: the hour the calendars give it, and what `meeting:` and `recurring_events:`
  assume — except, since October 2026, an end earlier than the start and at most 12 hours later, which the
  sync reads as the next morning, `meeting.overnight`); its card shows the start time alone.
* **Outside calendars** (`sources.ics_feeds`): one item per VEVENT (RRULE expanded without the dates EXDATE deletes or a RECURRENCE-ID VEVENT moves or cancels; UNTIL in any form; CANCELLED left out), id
  `ev:ics:<hash of UID + start>`, `source: "calendar"`, `category` = the feed's `category:` (`neta65` or `ics`
  → shown with the NETA 65 events; `gv-calendar` / `lv-calendar` → with the GV/LV calendars), `url` = the
  VEVENT's `URL`, `extra.flyer_url` / `flyer_thumb` = its `ATTACH` (an image), `tags` = its `CATEGORIES`,
  `extra.tentative` = `STATUS:TENTATIVE`, `extra.location` without ", United States". The last good copy of
  each feed and its last answer are in `data/state/ics_feeds.json`
  (`{url: {"fetched": last success, "ics": text, "attempted", "state", "http_status", "error"}}`).
* **One real event, one item.** A feed event — or an event of Grapevine's / La Viña's own calendar
  (`events_external`: build_data.merge_calendar_duplicates; nothing is copied from it, the kept event gets
  `extra.also_on_calendar` / `calendar_match`) — that is the same event as one already on the calendar — a
  content/events file, a dated Drive flyer, the committee meeting or a `recurring_events:` date — is left
  out. Both must **start the same local day**, and then either link the same event page (URL compared
  without scheme, `www.`, trailing slash, `?query`, `#fragment` — `neta65.org/event/<slug>`), or meet in the
  same **online room** (build_data.online_room: the Zoom meeting ID whatever the server, path form or
  passcode — `zoom:81595931777` —, a Google Meet code, else the link's host + path; an `extra.meeting_id` of
  9–12 digits counts as a Zoom room) — unless both give a time more than 2 hours apart, or one runs over several
  days and the other does not; a listing that gives only the day counts only against a date of a monthly series
  or the host's own event (`host` `lv` / `gv`: La Viña's all-day "Taller Mensual" is the workshop's date of that
  day, but our workshop at a one-day virtual assembly, in the assembly's Zoom room, is not the assembly) —, or have
  the same shape (both all-day, or both timed and starting at most 2 hours apart; never one over several days
  against one on a single day — a file without `end` may take the feed's), not two different cities, and
  titles that name the same event (`similar_titles`: the words that tell events apart — the kind of event
  included, "workshop", "booth", "assembly" — shared at least 75 %, the shared city and the year ignored;
  word for word when a city is not known). So a workshop or a booth *at* an assembly, on its first day, is
  a separate event. The same event page on another date is another date (a series, a page used again,
  or a date that changed): the feed event is kept. The hand-written item wins and keeps its `own_i18n`;
  the feed only fills what it leaves out — `flyer_url`, `flyer_thumb`, `online_url` and the event-page
  `url` (when the file has none) only on a sure match (the same page, the same online room, or the same start;
  `flyer_thumb` only together with the feed's `flyer_url`: a file's own `flyer:` — a Drive copy, its picture
  taken from the Drive by committee.js `normalizeEvents` — never gets the feed's picture of another copy); a missing
  `location`; a `location` that is "to be announced" (on a sure match: the feed's venue replaces it and
  a TBA `location_es` is dropped); a missing `end` of the same kind — and the item is named in
  `extra.also_in_feed` / `extra.feed_match` (`url` / `online` / `title`). Nothing is copied onto the committee meeting
  or a recurring date. Where the feed says something the file does not — its event page on another date
  (for an upcoming file), another start time, a venue the file still calls "to be announced" —
  `status.json` `feeds[].notes` says so, for the chair to update the file. The same event in two feeds is
  kept once.

#### Articles: `extra.geo` and `extra.pub_date` (site files only; build_data.py)
`extra.geo` = where the writer is from, read from `extra.author_location` by `scripts/sync/geo.py`:
```json
"geo": { "scope": "neta65",                         // neta65 | texas | other | unknown
         "city": "Grand Prairie",                   // as the writer gave it (tidied), or null
         "county": "Dallas",                        // principal county, or null (unknown / not Texas)
         "counties": ["Dallas", "Ellis", "Tarrant"],// every Texas county the place lies in ([] outside Texas)
         "state": "TX",                             // US/Canada postal code, Mexican state name, or null
         "country": "US",                           // ISO code, or null when unknown
         "label_en": "Grand Prairie, Texas",        // display label (null when no place)
         "label_es": "Grand Prairie, Texas" }       // ("Nueva Jersey" / "New Jersey", "Condado de Houston, Texas" …)
```
* `neta65` — the place lies in an Area 65 county (`config/site.yml` `spotlight.neta65_counties`); a place
  in several counties counts if ANY of them is in Area 65. Cities are matched to counties with
  `data/geo/texas_places.json` (U.S. Census 2020 place-by-county table; see `data/geo/README.md`).
* `texas` — elsewhere in Texas, or "Texas" with no usable city. `other` — anywhere else, including a bare
  city name without a state that is not on geo.py's short list of unambiguous Texas cities ("Paris"
  alone is Paris, France; "Dallas" alone is Dallas, Texas). `unknown` — no place given (or a note printed
  where the place goes, e.g. a reprint's "Excerpt. Original title: …, August 1948").
* "Houston, Texas" is Harris County (`texas`); only "Houston County, Texas" is Area 65.
* A region counts only when it stands alone: "West Texas" / "West TX" is the region (`texas`), "West,
  Texas" is the town of West (McLennan County, `neta65`); "Panhandle, Texas" is the town of Panhandle.
  The compass regions (North, Northeast, East, West, South, Central, Southeast, Southwest, Northwest Texas —
  `geo.TEXAS_REGIONS`; North and Northeast Texas are `neta65`) are also read as adjectives: "Southeastern Texas"
  (also "Southeastern, Texas") is Southeast Texas, label "Southeast Texas" / "Sureste de Texas", no city — never a
  town "Southeastern". Any other "city" made only of compass words ("Deep East", "Far West") is shown as printed —
  "Deep East Texas", `texas`, no city or county.
* Also read as Texas: "Denton (Texas)", "Dallas, Texas USA", "Fort Worth, TX, 76102", "Tyler, Texas,
  District 42", "Texarkana, TX-AR"; words around the place are left out ("near Tyler", "Tyler area",
  "cerca de Tyler", "somewhere in East Texas" → East Texas); "N. Richland Hills", "De Soto", "Mc Kinney",
  "North Dallas", "Hurst-Euless-Bedford", Dallas / Fort Worth neighborhoods ("Oak Cliff" → Dallas County)
  and Spanish town names ("Palestina" → Palestine, English label "Palestine, Texas") are matched to
  their county. The list of rules is in the docstring of `scripts/sync/geo.py`.
* Mexican state abbreviations are written out ("Guadalajara, Jal." → Jalisco). "N.L.", "B.C.", "Mich."
  and "Col." are Mexican states in La Viña bylines (Nuevo León, Baja California, Michoacán, Colima)
  unless the country or a well-known city says otherwise ("Vancouver, B.C."); in Grapevine bylines they
  are Newfoundland and Labrador, British Columbia, Michigan, Colorado unless the country or city says
  otherwise ("Tijuana, B.C."). `label_en` is written in English only for a Spanish town name; otherwise
  both labels keep the writer's spelling of the city.

`extra.pub_date` (`YYYY-MM-DD`) = the day the story counts as published for the 60/90-day windows and the
monthly digest (the issues and writers of the month it covers): the EARLIER of the first day of its issue (La Viña's bimonthly issues: the first month) and
the day the story was first seen online (`first_seen`, in America/Chicago) — never later than today. It
does not move: an October issue seen online on September 16 counts from September 16, also after
October 1 (so the digest lists it once); a back-catalog story found by the archive backfill counts
from its issue's first day (its `first_seen` is the later backfill day).

### Crawler state — `data/state/crawl-state.json`
Written only by `scripts/sync/crawl.py` (never edit it by hand; deleting it starts the crawl over).
Top level: `version`, `updated`, `sitemaps` {url: {`fetched`, `status`}}, `runs` (last runs' counters),
`pages` {url: page record}, `pdfs` {normalized url: PDF record}. `data/raw/pdfs.json` is rebuilt from it
on every run. A PDF record:

| field | meaning |
|---|---|
| `url`, `first_seen`, `last_seen_on_page`, `refs` [{`url`, `title`, `section`, `texts`, `alts`, `seen`}], `external` | where the file is and which pages link it |
| `status` | `ok` · `gone` (left out of the site files) · `not-pdf` (the link turned out to be a web page) |
| `gone_strike_at` | the FIRST failing check (404/410, or an HTML page where the file was). The PDF only becomes `gone` when a second check at least 24 h later fails too (`GONE_CONFIRM_H`); a good answer clears it |
| `gone_since` | when it became `gone`. A gone PDF that a page still links is checked again every 7 days during its first 60 days as gone, then every 30 days (`GONE_RECHECK_DAYS`); a good answer brings it back (`status: ok`, both fields removed) |
| `vanished_at` / `recheck` | no page links it any more (→ one check: deleted?) / a gone PDF is linked again (→ check: back?) |
| `hint`, `fresh` | the link is not a `*.pdf` address (the check must confirm it is a PDF) / it appeared on a page crawled before, so `first_seen` ≈ its publish date |
| `head` | last check: `status`, `size`, `type`, `last_modified`, `final_url`, `checked_at`; `error: "robots"` + `next_try` (30 days) when robots.txt forbids the file (since October 2026: the last known size and date kept, never a strike, never gone); after an error or HTML answer (404/410, 5xx, a web page where the file was) `size` and `last_modified` stay the file's last known ones, so an error page never re-dates the PDF; after no answer at all also `error: "unreachable"`, `fails`, `next_try` (2, 4, 8 … ≤ 60 days) and `unreachable_since` (first of those failures) — since October 2026 only after the host was asked twice; while a host is down for the run its other PDFs are re-queued with no record (`pdfs_requeued`). A PDF on another site (`external`) whose host has not answered for 30+ days after 4+ tries becomes `gone` (`UNREACHABLE_GONE`); files on the two magazine sites never do |
| `details` | from the one-time download: `checked_at`, `title` (PDF metadata; the author is never read), `pages`, `chars`, `text_lang`, `page_langs` (language of each of the first 2 pages: `en`/`es`/`fr`, or `null` when a page has < 200 characters of text or no clear language — two different languages make the file `multilingual`), `heading` (a title-like line from the top of page 1), `thumb`; on failure `error`, `final` (do not retry), `attempts`, `next_try`. Since October 2026 the file is read in a child process (`crawl_pdf.analyze_pdf_isolated`, 60 s, 2 GB on Linux) and the attempt is written first (`error: "parse: interrupted"`, kept only if the run died while reading); other errors: `"robots"`, `"parse: no result after N s"`, `"parse: crashed (out of memory)"`, `"parse: crashed (exit code N)"`, `"parse: no result"` — each retried after 2, 4, 8, 16, then 30 days |

A page record (`pages` {url: …}) — since October 2026 also: `gone_strike_at` (the first 404/410 of a page that
answered 200 before: its PDF links are kept until a second 404/410 at least 24 h later, `GONE_CONFIRM_H`, and the
page is checked again the next day), `error_since` (UTC start of the current streak of answers that were not a
readable page — 5xx, no answer, a 404 strike or a confirmed 404/410/400, login, offsite, not-html, robots),
`last_error` (now for all of those, not only 5xx), `linked_at` (gone pages only: when a crawled page last linked it,
refreshed at most weekly); a 200 or 304 clears them. A hub or kit page is due every day whatever it answered (a
failing one after `HUB_RETRY_H` = 12 h). `prune()` forgets, at the start of every crawl run, pages the crawl rules
reject (junk addresses) and pages gone (404/410/400) for `PRUNE_GONE_DAYS` = 90 (counted from `error_since`, else
`crawled_at`) that are not in the sitemap and have no newer `linked_at`; hubs, sitemap pages and working pages
never. `runs[]` entries may carry `pruned_junk`, `pruned_gone`, `parse_failed`, `pdfs_requeued` and
`robots_unavailable`. A PDF's site date is the Central-time day of its `Last-Modified` (or, for a fresh file, of
`first_seen`) — a file uploaded on the evening of the 31st into that month's folder is dated the 31st.

### Push bookkeeping — `data/state/sources-seen.json`
Since October 2026: `{"commit": "<sha>", "by": "push" | "full update" | "quick refresh", "recorded": "<UTC time>"}` — the last
commit the sources that only the full update reads (`FULL_ONLY`) ran with. Written only by *Website update*
(`python -m scripts.ops.push_modules --record <sha> --by …`, after a sync step that ended well) and carried by the
data commit; a push run compares its files from that commit (`push_modules`, see docs/OPERATIONS.md *Push to
`main`*), so a push whose own run GitHub replaced in the queue is not forgotten — and since round 39 so does a
midday, evening or quick refresh (`--since-seen`: what changed since that commit; `"by": "quick refresh"` when it ran
an owed source). Never edit it by hand; a missing or unknown commit only means a push counts its own changes (and a
refresh owes nothing).

### Translation rules that affect what you see
* Brand names are never translated (glossary `keep`: Grapevine, La Viña, Dear Grapevine, AA Grapevine,
  GVR, RLV, NETA 65, Grapevine Weekly Open …).
* Written by rules, not by the model: "[Season 11, Episode 12]" ⇄ "[Temporada 11, Episodio 12]"
  (typos such as "[Seaon 3. Episdode 1]" are normalized in the original title too), dates
  ("July 22, 2026" ⇄ "22 de julio de 2026"), prices, ordinals ("13th" → "13.º", "9th Step" → "Noveno Paso"),
  clock times ("7 PM" → "7 p. m."). Hashtag walls (3+ hashtags) are removed from teasers.
* A machine translation that repeats words, grows > 2.5×, changes/loses a number or contains an
  HTML entity is rejected; that sentence keeps its original text (counted in `status.translations.rejected_by_guard`).
