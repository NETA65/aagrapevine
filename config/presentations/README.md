# Presentations

The presentations on the GVR / RLV 101 page (`/orientation/`, "Presentations": our workshops, our two monthly
meetings — the committee meeting and the Grapevine Meeting —, the welcome for new reps, a booth or group visit and
getting ready for the Conference, La Viña's two presentations in Spanish, the history of the two magazines, in
English and in Spanish, and the chairing workshop, in English and, written by hand for La Viña, in Spanish) are made
from the files in this folder: **one file per presentation**, written in plain text (YAML). The site turns each file
into a presentation that opens in a pop-up player, with speaker notes, a presenter view, versions, printing, and the
presenter's own changes kept on their own device.

| File | Presentation |
|---|---|
| `orientation-workshop.yml` | GVR and RLV Orientation Workshop |
| `information-workshop.yml` | Grapevine and La Viña Information Workshop |
| `writing-workshop.yml` | Grapevine and La Viña Writing Workshop |
| `committee-meeting.yml` | Grapevine and La Viña Monthly Committee Meeting |
| `grapevine-meeting.yml` | Grapevine Meeting (our online AA meeting on the first Wednesday; its PowerPoint copy, `Grapevine Meeting.pptx`, is being added to the Drive) |
| `welcome-panel-77.yml` | Welcome to Panel 77: New GVRs and RLVs (January 2027: 30 minutes, or 15) |
| `booth-visit.yml` | Grapevine and La Viña: Scan, Read, Give, Write (a booth or group visit built around QR codes: 10 minutes, or 5; a little history with the newest covers, and two optional history videos) |
| `conference-prep.yml` | Getting Ready for the Conference: Grapevine and La Viña (February–March: 45 minutes, or 30) |
| `recording-workshop.yml` | Grapevine and La Viña Recording Workshop (60 minutes) |
| `taller-de-escritura.yml` | Taller de escritura de La Viña — the writing workshop **in Spanish**, for La Viña |
| `orientacion-rlv.yml` | Orientación para nuevos RLV — the orientation **in Spanish**, for Representantes de La Viña |
| `history-grapevine-la-vina.yml` | The History of AA Grapevine and La Viña (1944 to today: 60 minutes, or 30; with two parts of AA Grapevine's video) |
| `historia-grapevine-la-vina.yml` | La historia de AA Grapevine y La Viña — the history **in Spanish**, written separately by hand, with La Viña at its heart (60 minutes, or 30; with two parts of La Viña's video) |
| `chairing-workshop.yml` | How to Chair a Grapevine or La Viña Meeting (round 52, December 2026: 75 minutes, one hour, 30 minutes, or a 15-minute visit to a home group's business meeting; its PowerPoint copy since December 17, 2026) |
| `taller-de-coordinacion.yml` | Cómo coordinar una reunión de La Viña — the chairing workshop **in Spanish**, written by hand for La Viña (round 52: the same four versions and timing; La Viña's own slide and handouts, a bilingual sample script among them; its PowerPoint copy since December 17, 2026) |

Eight were added in November 2026; since November 29, 2026 each of the thirteen decks of that day has its PowerPoint
copy in the committee's Drive `slides` folder (`drive_title`, all thirteen made from these files that day — a copy does
not follow later changes: it is made again when a deck changes). The chairing workshop and its Spanish twin (December
2026) have theirs since December 17, 2026 (`drive_title`, made the same way). The two
histories came in round 39, from the committee's verified fact base of November 28, 2026 (each slide's notes end
with their SOURCES / FUENTES line). The committee meeting's
deck also has a **2027 price follow-up**, "New prices since January 1, 2027" (`prices-since-january`, a block of its
own just before "Special offers"): the past tense of the heads-up, with the prices of the day, in the show from
January 1 through March 31, 2027 (`show_from` / `show_until`), in both versions. The heads-up leaves the show after
December 31, 2026 (`show_until: "2026-12-31"`), so the two are never in the show together: the January 20, 2027
meeting shows only the follow-up.

**Each presentation is written in one language**, its `lang`: English (`"en"`) for most of them, Spanish (`"es"`)
for La Viña's three (the writing workshop, the RLV orientation and the chairing workshop) and the Spanish history.
On the Spanish page the buttons and the cards are in Spanish, and each English presentation is marked "(en
inglés)" ("Presentación en inglés" on its card); on the English page each Spanish one is marked "(in Spanish)"
("Presentation in Spanish"). A Spanish presentation is Spanish all through: its slides, its notes, the
words the player writes on them ("Datos al …", "Parte 1 · …", the TIEMPO line) and the day's facts (see
[A presentation in Spanish](#a-presentation-in-spanish)).

**Each event's own page links its presentation** (since round 37, November 2026): in its *Get ready* part, "Start
the presentation" (`/orientation/?present=<id>`, the player opens at once) and "About this presentation" (its card,
`/orientation/#pres-<id>`). A writing workshop's page links `writing-workshop`; a recording workshop's
`recording-workshop` (since November 2026; before it, the writing workshop's, as "The closest presentation"); an
information workshop's `information-workshop`; a GVR/RLV orientation's `orientation-workshop`; the Grapevine
Meeting's pages `grapevine-meeting`. An event **held in Spanish** (La Viña's: tagged `la-vina`, or held by
La Viña) links the Spanish presentation of its kind instead: a writing workshop `taller-de-escritura`, an
orientation `orientacion-rlv` (`deckEs` in the same table) — the Fort Worth writing workshop of December 12, 2026,
for one. (The welcome, the booth visit and the Conference session are no kind's own: they
are opened from their cards.) The kind of event decides
(`eleventy/event-pages.js` `EVENT_KINDS`; a `content/events` file can set it with `type:`). A presentation is linked
only while its file is here: renaming or removing a file takes its link off those pages by itself (an event held in Spanish then links the English one). (The rows of
events inside the presentations are not changed: they still link the event's own page elsewhere, else its card on
the Events page.)

**The PowerPoint copies are separate.** The `.pptx` files in the committee's Drive folder (`slides`, listed on the
Documents page, `/documents/?cat=slides`) are snapshots: the first four made on October 1, 2026 and rebuilt with the Google Meet details on
November 11, 2026, and the Grapevine Meeting's copy being added in November 2026. Changing a file here does not
change them, and changing them does not change the presentations on the site.
The card's "PowerPoint copy" link opens the Drive file whose title is the presentation's `drive_title`.

## What stays current by itself

Every time the site is rebuilt (each daily update), the presentations get the day's facts from the site's own
data, the same facts the other pages show:

- the committee's next meeting dates, the rule ("every third Wednesday of the month"), the time and how to join it:
  the platform, the Google Meet link and its meeting code (from `config/site.yml`, `meeting:`; a Google Meet room
  has no passcode and no number to call); the meeting's own date and month (the committee meeting's title slide)
  and the meeting after it (a slide shown during the meeting). "The next meeting" (`meeting_next`) moves on as soon
  as a meeting ends: a workshop later that evening names next month's. The meeting's own date (`meeting_day`), its
  month and the meeting after it move on at midnight Central after the meeting day, so the committee meeting's
  slides read right during AND after the meeting;
- each meeting's guest speaker (`config/site.yml`, `meeting: speakers:`, as the Meetings page lists them): a first
  name and last initial, the service position and the topic — tonight's, moving on with the meeting's own date, and
  next month's, with the meeting after it. A meeting the list gives no speaker says so ("none tonight", "none this
  time", "no guest speaker this month"; the version to choose in the chair's notes): a month up to the list's last one with no entry (the meetings before
  January 20, 2027, when the guest speakers start), or every meeting when the list is empty. "To be announced" is
  only for a speaker the list doesn't name yet: a month after its last one, or a month whose entry the site leaves
  out (a full last name, a date that is not the meeting's day: the run summary says why). Whether a speaker
  shares slides (`slides: true`) is only for the chair's notes; whether they have confirmed never reaches a deck
  (the notes are public): the run summary reminds the chair;
- our Grapevine Meeting on the first Wednesday (`config/site.yml`, `recurring_events:`, `grapevine-meeting`, as the
  Events page lists it): its next dates, its own date for its slides, its time and its link;
- La Viña's monthly virtual workshop: its next dates, time and Zoom ID;
- the weekly open meetings of the Meetings page — the Grapevine Weekly Open and the Reunión Abierta de La Viña: their
  day, time and Zoom room (`data/site/weekly_open.json`, `config/site.yml` `lavina_weekly_open:`);
- the events on the Events page (workshops, assemblies, the CityWide booth …), and the next NETA 65 assembly;
- the story deadlines and themes of the editorial calendar (the Share your story page);
- this month's Grapevine and La Viña issues and the next ones, with their themes, and this month's toolkit ideas
  (the Monthly page). The month's facts change together at midnight Central on the 1st, so "this issue" and "next
  issue" never skip a month, even on a copy opened after the month changed;
- the 1-year subscription prices and an announced price change (`config/site.yml`, `price_changes:`): before the
  day, the slides show today's price and switch to the new one at midnight Central on the day itself;
- Grapevine's Book of the Month and La Viña's Libro del mes, and the stores' offers of the day (`config/site.yml`,
  `store_offers:`, as the Shop page lists them, each with its days);
- the story lines for recording a story by phone (the Share your story page), the committee bulletin's newest posts,
  and QR codes;
- the newest issue's cover of each magazine, the one the home page shows (a slide's `cover:`), and each issue's own
  cover beside it on the slide of this month's issues.

**A copy opened later stays right.** A presenter may open a presentation that was saved days earlier (offline, or on a
slow connection at the venue). So each fact comes with what it will say next — the next four meetings, workshops,
deadlines and assemblies, the issues of the next months — and switches by the viewer's own clock. A live slide's list
carries every date known for about a year; the player leaves out the dates already past and then shows the slide's
`limit`.

**A fact with nothing to say says where to look.** When the data has nothing (no deadline known yet, a Book of the
Month whose offer is over) or a copy is older than the last date the build knew, the slide never shows a label with
nothing after it: each fact has a short phrase of its own instead (the last column of the table of facts below), and
a list with nothing in it points to the page. Write your sentences so that phrase reads well in them too ("Next
meeting: see the Meetings page"). You never need to update a date, a price or a phone number in these files.

## Check your changes

Before saving a change to the site, run the checker on the file you changed:

    .venv\Scripts\python.exe tests\test_presentations.py config\presentations\writing-workshop.yml

It prints `OK`, or each problem with the slide's number and id. All of them at once:

    .venv\Scripts\python.exe -m unittest tests.test_presentations -v

The site's build checks the same things (`src/_data/presentations.js`): on GitHub a file with a problem stops the
build, and the site stays as it was until the file is fixed. To look at the result on your computer, build the site
(see the main README) and open `/orientation/`.

To try the player without the real presentations, build with the two sample decks of
`tests/fixtures/presentations/` instead: set `PRESENTATIONS_DIR=tests/fixtures/presentations` and
`PRESENTATIONS_MEDIA=tests/fixtures/presentations-media.yml` (the videos and recordings they play) before the build.
They use every kind of slide and every field below, so they are also good examples to copy from.

## The parts of a file

Write every text in double quotes (`"…"`), or as a block that starts with `|` on its own line (for notes and long
texts). A value that starts with `{` must be in quotes, or the file cannot be read.

```yaml
id: "information-workshop"          # the file's name, without .yml
order: 2                            # its place among the cards on /orientation/ (1, 2 …; each its own)
lang: "en"                          # "en", or "es" for a presentation written in Spanish (La Viña's)
title: "Grapevine and La Viña Information Workshop"
short: "Information Workshop"       # the short name in the player's header
eyebrow: "Information Workshop"     # the small line above the titles before the first part
footer: "NETA 65 Grapevine & La Viña Committee · {live:panel}"
minutes: 60                         # the length of the full version
icon: "book-open"                   # the card's icon (a Lucide icon name)
tone: "gv"                          # the card's colour: gv · lv · vine · grape
drive_title: "Grapevine and La Viña Information Workshop"   # the PowerPoint copy's title in the Drive
card:                               # the card on /orientation/, in English AND Spanish
  title:    { en: "…", es: "…" }
  summary:  { en: "…", es: "…" }    # one or two sentences: what it is for
  audience: { en: "…", es: "…" }    # who it is for, where it is used
presets: [ … ]                      # the versions (below)
fillins: [ … ]                      # the presenter's blanks (below)
slides: [ … ]                       # the slides (below)
```

The Spanish texts are written by hand (Latin-American Spanish, "tú"; "ustedes" to a room).

### Versions (`presets`)

A presentation can have several versions — the full one, a shorter one, a 20-minute visit. The presenter picks
one in Customize → Version. **The first one is the full version**, with every slide that is not switched off.

```yaml
presets:
  - id: "full"
    label: { en: "Full workshop (about 60 minutes)", es: "Taller completo (unos 60 minutos)" }
    minutes: 60
  - id: "late"
    label: { en: "Running late (about 48 minutes)", es: "Si vas con retraso (unos 48 minutos)" }
    minutes: 48
    hide: ["history-1", "history-2"]          # these slides are left out
    note: { en: "Leaves out the slides marked optional.", es: "Deja fuera las diapositivas opcionales." }
  - id: "visit"
    label: { en: "20-minute group visit", es: "Visita de 20 minutos a un grupo" }
    minutes: 20
    only: ["title", "about", "closing"]       # ONLY these slides, in the presentation's order
```

A version has `hide` or `only`, never both. `only` shows the slides it names even when they start switched off
(`starts_off`). The checker compares each version's `minutes` with the minutes of its slides — a slide's
`version_minutes` for that version when it has them, else its `minutes`.

### The presenter's blanks (`fillins`)

Blanks like the date and the place are filled in by each presenter in Customize → Your details. Their answers stay
on their own device. A blank left empty shows on the slide as an orange `[hint]`.

```yaml
fillins:
  - key: "date"
    label: { en: "Date", es: "Fecha" }
    hint: "Month DD, YYYY"
  - key: "presenter"
    label: { en: "Presenter's service position", es: "Puesto de servicio de quien presenta" }
    hint: "Service position"
    default: "Area 65 Grapevine / La Viña Chair"
    shared: true                    # one answer for every presentation
  - key: "first_name"
    label: { en: "Your first name (only in your notes)", es: "Tu nombre (solo en tus notas)" }
    hint: "first name"
    shared: true
    notes_only: true                # may appear ONLY in the notes, never on a slide
```

A slide uses a blank as `{fill:date}`.

### Slides

Each slide has an `id`, a `layout`, a `title` and its `notes`. **Keep an `id` once the presentation is on the
site**: presenters' own changes (a slide they hid, edited or moved) are kept by it. A slide whose id changes is a
new slide for them.

| Field | |
|---|---|
| `id` | lowercase letters, digits and dashes, unique in the file (`history-1`) |
| `layout` | the kind of slide (the list below) |
| `title` | the slide's title |
| `eyebrow` | the small line above the title. Left out: the current part ("Part 3 · Inside an issue …"), or the file's `eyebrow` before the first part — except on a `qa` or `credits` slide, which then has none (as the PowerPoint drew them; write one to show one, like "Closing"). Write it in normal letters; the player shows it in capitals |
| `notes` | the speaker notes: one paragraph per line, each starting with its label — `SAY:` `DO:` `ASK:` `IF TIME, ASK:` `TIP:` `FACILITATOR TIP:` `SOURCES:` `TRANSITION:` `WATCH FOR:` … (in a Spanish presentation `DI:` `HAZ:` `PREGUNTA:` `CONSEJO:` `PARA QUIEN FACILITA:` `FUENTE:` `TRANSICIÓN:` …). At least 25 words. No `TIME:` (or `TIEMPO:`) line: give `minutes` instead |
| `minutes` | how long the slide takes (0.25 to 30; a minute and a quarter is `1.25`). The player writes the timing line of the notes ("about 2 minutes; you should be at about 0:08") for the version being shown |
| `version_minutes` | how long the slide takes in one version, when that differs: `{ short: 7 }` (0.25 to 30, a version's `id`). That version's schedule, timing lines and the checker's sums use it |
| `version_fields` | the slide's own text in one version: `{ short: { title: "Today's plan (about 60 minutes)" } }` — any field of its layout (below), its `title`, `eyebrow`, `source` or `takeaway` (an activity's `duration`, a break's `body` …). Not `kind`, `options` or `qr`, which are the same in every version. The checker holds the slide as each version shows it to the same rules. A presenter's own change (Customize → Edit) of a field that has words of its own in any version stays in the version they changed it in: it is stored for that version alone, so the other versions keep their words (typing the version's own words back removes the change; "Reset this slide to the original" removes the changes of every version). A change of any other field, and of `minutes`, applies to every version |
| `optional` | `true`: a slide that can go when running late |
| `starts_off` | `true`: an optional slide that starts switched off (the presenter turns it on in Customize → Slides) |
| `facilitator` | `true`: never shown to the room; it is in Customize → Prepare (checklists, timing plans, pages for the chair). No `minutes`. A `text` page there also has a **Copy** button: it copies the page's `body` as plain text, line by line, with the facts of the moment and the presenter's blanks filled in (a `notes_only` blank, like the first name, never: it copies as `[hint]`), for a message to paste somewhere (the Grapevine Meeting's `chat-message`, for the Google Meet chat). A copy keeps only the words of a `[label](url)` link, so write the web addresses of such a page out in full (`https://www.aagrapevine.org/carry-the-message`, `{live:site_url}`) |
| `handout` | `true`: a page printed for the participants — a `facilitator` page (Prepare → Print), or a slide that is shown AND printed |
| `print` | on a `handout` page: `"portrait"` to print it upright. Left out: it prints `"landscape"` (sideways) |
| `accent` | a colour: `gv` `lv` `vine` `grape` `navy`. On a `section` slide, the colour of its part: the slides after it take it. On any other slide, the colour of that slide only |
| `lang` | `"es"`: a slide written in Spanish in an English presentation (a handout, an announcement to read aloud); the player marks it as Spanish. Left out: the presentation's own `lang` |
| `source` | the small "Sources: …" line at the bottom |
| `takeaway` | the highlighted box at the bottom |
| `version_notes` | notes shown (highlighted) only in one version: `{ late: "RUNNING LATE: …" }`. For a line of the notes that only some versions need, or that some leave out, see `{only:…}` below |
| `show_from` / `show_until` | `"YYYY-MM-DD"`: the slide is only in the presentation on those days (Central time, both days included). In a deck whose agenda works out its times (`from`), put such a slide after the agenda's last row's slide, or leave the agenda out (the welcome for Panel 77 does): a slide that comes and goes would move the times |
| `when` | `"price_notice"`: only while a price-change notice is current (from `announced` through `notice_until` in `config/site.yml`) |
| `allow_words` | rare: a word of the wording rules a slide may use because it quotes a source word for word (`["teach"]`); say why in a comment |

### Kinds of slides (`layout`)

| Layout | Its fields |
|---|---|
| `title` | `subtitle`, `lines` (a list). The player adds "Current as of <date>" by itself |
| `section` | `number` (1, 2 … or "A"), `subtitle` — starts a part |
| `bullets` | `items` (a list; an item can have sub-items: `{ text: "…", items: ["…", "…"] }`), `numbered: true`, `checklist: true` |
| `columns` | `columns` (2 to 4, each `{ heading, gloss, text or items, accent }`), `style: "panels"`, `"cards"` or `"plain"`, `checklist: true` (tick boxes in place of the bullets: a checklist printed in two languages …). Four columns are drawn two by two |
| `table` | `header` (a list), `rows` (a list of lists), `widths` (`[2, 3, 3]`), `first_col_bold: true` |
| `agenda` | `items`: `{ time: "0:08", title, detail, from: "<slide id>" }` — with `from`, the player works out the time for the version being shown, and leaves out a row whose slides are all left out |
| `quote` | `quote` (word for word) and `credit` (the credit line exactly as on the slide). A short quote sits in the middle of the slide; a long one (the Preamble) is set large enough to read from the back of a room |
| `activity` | `steps` (a list), `duration` (the time card's minutes), `materials` (a list) |
| `qa` | `prompts` (a list), `note` |
| `resources` | `links`: `{ label, url, note }` |
| `credits` | `sources` (a list), `note`, `disclaimer: true` |
| `closing` | `message`, `lines` (a list), `qr: "/"` (a QR code for a page of the site or an https address) |
| `text` | `body`: paragraphs separated by an empty line; a line starting with "- " is a list item. `style: "script"`: an announcement to read aloud, on a tinted card (parts the reader fills in written ‹like this›); `style: "break"`: a pause, centred on the slide. A line starting with "• " is a list item too. On a `facilitator` page: a **Copy** button in Customize → Prepare (see `facilitator`) |
| `flow` | `steps`: 2 to 6 boxes `{ title, text }` with arrows between them |
| `live` | `kind` (below), `intro` (a sentence above it), `options` |
| `video` | `media` (one of the committee's videos), `intro`, `start` / `end` (a part of it), `cut`, `caption` — see [Videos and recordings](#videos-and-recordings-layout-video-and-audio) |
| `audio` | the same, for one of the committee's recordings |

On a `bullets`, `columns`, `table`, `text`, `quote` or `live` slide, `cover: "gv"`, `"lv"` or `"both"` puts the newest
issue's cover beside the slide's content: see [The newest issue's cover](#the-newest-issues-cover-cover).

### Slides that show the site's facts (`layout: "live"`)

| `kind` | What it shows | `options` |
|---|---|---|
| `meeting` | the committee's next meeting dates, the rule, the time, and how to join: the Google Meet link and meeting code (or a Zoom ID and passcode) | `limit` (3; 12 = the year) |
| `lv-workshop` | La Viña's next monthly virtual workshops, the time, the Zoom ID, the contact | `limit` (3) |
| `events` | the next events of the Events page (never the committee meetings). A monthly event, like the CityWide booth, takes one row: its next date — or, with `series: "all"`, a row for each of its dates (a list of the year ahead). Each row says what the Events page says: a hybrid event shows its place AND "Online on Zoom", and an event whose details are not final says "Details to be confirmed" | `limit` (5), `filter`: `all`, `workshops`, `neta` (NETA 65's own events), `calendar` (Grapevine's and La Viña's calendars) or `assemblies` (NETA 65's assemblies), `series: "all"` (every date of a monthly event; left out: its next date only) |
| `deadlines` | the next story deadlines: date, issue, theme (La Viña's themes in Spanish, with the English; a machine translation is marked as one). An issue with two themes is never cut in half | `pub`: `gv`, `lv` or `both`; `limit` (6); `limit_each`: with `both`, this many of EACH magazine (`limit: 6, limit_each: 3` = the next three of each) |
| `issues` | this month's Grapevine and La Viña issues and their themes (La Viña's with the English, marked when a machine translated it) | — |
| `monthly` | this month's toolkit ideas (the Monthly page) | `limit` (3) |
| `prices` | the 1-year print and online prices of both magazines; during a price notice, the new prices and their date | `pub` |
| `botm` | the Book of the Month of Grapevine and of La Viña | — |
| `bulletin` | the committee bulletin's newest posts | `limit` (3) |
| `qr` | a QR code | `url` (a page of the site like `"/contribute/"`, or an https address), `caption` |

The dated lists (meetings, La Viña's workshops, events, deadlines) carry every date known for about a year; the
player leaves out the ones already past when the slide is shown (and keeps a monthly event's next date only, unless
`series: "all"`) and then shows `limit` of them, so a copy opened weeks later still fills the slide.

```yaml
  - id: "next-meetings"
    layout: "live"
    kind: "meeting"
    title: "The committee's next meetings"
    intro: "We meet {live:meeting_rule}, {live:meeting_time}, on {live:meeting_platform}."
    options: { limit: 3 }
    minutes: 1.5
    notes: |
      SAY: …
```

### Videos and recordings (`layout: "video"` and `"audio"`)

The committee keeps its own copies of AA Grapevine's videos and audio stories in its shared Drive folder
`booth/Media/` (2027-2028_Panel77_GVLV › booth › Media, shared "Anyone with the link"), and lists them in
`config/site.yml` under `site.media`. A `video` or `audio` slide plays one of them **straight from the Drive, in
Google Drive's own player** (the owner's choice, November 29, 2026: Drive refuses its files to a player on another
website, while its own player may be shown on any page): the original file, never a copy on the website — no video or
sound file is ever put in this repository or in the site.

| Field | |
|---|---|
| `media` | its key in `config/site.yml` `site.media`: `gv-twelfth-step-tools` (AA's Twelfth Step Tools, English, 5:16), `lv-su-historia` (La Viña: su historia, Spanish with English subtitles in the picture, 8:08) — videos —, `lv-carrito-chocon` ("Carrito chocón", a story from La Viña's audio edition, 4:52) — a recording. A `video` slide plays a video, an `audio` slide a recording |
| `intro` | a sentence above it |
| `start` / `end` | the part it plays, in seconds from the beginning: `start: 30` and `end: 150` play from 0:30 to 2:30. Left out: from the beginning, to the end. Drive's video player starts at `start` by itself; Drive's audio player always starts at 0:00, and **neither stops at `end`**: the notes must say where to pause it (see below) |
| `cut` | only for a part whose next words must not reach the room (a member's name: the anonymity rule): the second, after `end`, by which the room screen takes Drive's player away **by itself**. It counts `cut − start` seconds from when Drive's page has loaded in the slide (at the latest 15 seconds after Play): Drive's video player starts the part a moment after that (0.2–0.4 s, measured in Chrome on November 29, 2026 — its page took 7 to 9 seconds, so a count from Play cut the part before its pause), so whatever comes after `cut` doesn't play, even if the presenter misses the pause. Put it a second or so after `end` and two or more before those words (the part's captions say when they start); a pause in the middle doesn't stop the count, and a recording's part that starts later can't have one (it is dragged there by hand). The notes say it: "If you miss it, the slide takes Drive's player away by itself at about 1:26, before the name" |
| `caption` | a line under it (before the credit line, which the player writes) |
| `minutes` | at least the part it plays, less half a minute (the words around it are on the slides before and after): a whole 5:16 video takes at least `5`; 0:30 to 2:30 at least `1.5`. A version's `version_minutes` too |

The usual `title`, `eyebrow`, `notes`, `takeaway` and `source` work as on any slide. A version can give it its own
`intro` or `caption` (`version_fields`), never another video or another part.

```yaml
  - id: "watch-twelfth-step-tools"
    layout: "video"
    media: "gv-twelfth-step-tools"
    title: "AA's Twelfth Step Tools"
    intro: "Five minutes from AA Grapevine about the two magazines."
    caption: "From AA Grapevine's own video"
    minutes: 6
    notes: |
      SAY: AA Grapevine made a short video about Grapevine and La Viña. Let's watch it together.
      DO: Click Play on the slide, or press K (in the {ui:presenter_view}, K or its button shows the player on the room screen). Google Drive's own player opens on the slide and starts by itself; if it doesn't, press its Play. It plays from the committee's Google Drive, so it needs internet.
      STOP: It plays to its end (5:16); then go to the next slide (first click outside the player: while it has the focus, your keys and clicker work Drive's player, not the slides).

  - id: "listen-carrito-chocon"
    layout: "audio"
    media: "lv-carrito-chocon"
    title: "A story from La Viña's audio edition"
    intro: "La Viña also comes as audio: members' stories, read aloud in Spanish."
    minutes: 5.5
    notes: |
      SAY: La Viña has an audio edition too. This story is from the January–February 2020 issue, in Spanish.
      DO: Click Play on the slide, or press K, then press Play in Google Drive's audio player. It plays from the committee's Google Drive, so it needs internet.
```

**What the room sees.** Before Play: the video's poster, as large as the slide allows, with its title, the part it
plays ("From 0:30 to 2:30", or its length) and a big **Play** button in the deck's language; under it the caption,
the part, the credit ("Video © AA Grapevine, Inc.") and, for La Viña's video, "English subtitles are part of the
picture". A recording shows the cover of its issue beside its title, its issue and a dark strip with the Play
button. **Nothing is fetched from Google until someone presses Play.** Play (the button, a click on the poster, or
K) puts Google Drive's own player in the poster's place — an `<iframe>` of
`https://drive.google.com/file/d/<id>/preview` — and, once Drive's page has loaded, gives it the keyboard: Space,
the arrows and a clicker then go to Drive's page, never to the slides (they don't pause it: Drive's own pause button
does; Tab moves among its controls). Drive's video player starts by itself, at the part's
start (`#t=` in its address); Drive's audio player waits for its own Play.

**Playing it — what the presenter does.** Nothing on our page can pause, stop or move Drive's player (it is another
site's page), so:

- **Start:** click Play on the room screen (or press K). If Drive's player doesn't start by itself, press its own
  Play. A recording's part that starts later than 0:00 must be dragged there in Drive's player first (no deck does
  that today); a video's part starts at its `start` by itself.
- **Stop:** Drive's player never stops at `end`. The notes say where to pause it ("Pause it at 3:10, right after
  '…and lots more'"), and the presenter view shows the start and stop in large type.
- **Cut:** a part with a `cut` (today: Grapevine's history part in the booth visit and Part 1 of the history deck,
  which stop just before the video names the Preamble's writer) is taken away by the room screen by itself
  `cut − start` seconds after Drive's page has loaded, if it is still there; the poster comes back with "This part is
  over." (Play plays the part again), and the presenter view says so. Its times end with "· Gone by itself at about
  1:26".
- **Go on:** while Drive's player has the keyboard, the arrow keys and a clicker work Drive's player, not the slides:
  click outside the player first (the presenter view, or the bar under the slide). Changing slide takes Drive's
  player away, and its sound with it; so do the black screen (B) and closing the player.

**The presenter view (P)** never shows Drive's player: its stage shows the poster card, and the row under the timer
says "Play and stop it on the room screen", the part's times ("Starts at 2:30 · Stop at 4:39", "From the start ·
Stop at 3:10"), and once the room screen shows Drive's player, "Google Drive's player is on the room screen: press
its Play there if it hasn't started, and stop it there". Its one button — "Show the player on the room screen" — and
K there show Drive's player on the room screen; that is all they can do (the keyboard stays in the presenter view's
window: the room screen gives it to Drive's player only within its own window). With one window only (presenter mode in
this window), the slide is the room screen: its poster and Play button are on the slide.

**Captions.** Drive's player has its own CC button: for our two videos Drive makes its own captions (English for AA's
Twelfth Step Tools, Spanish for La Viña's, whose English subtitles are part of the picture). Our own captions files
stay in the repository (`src/assets/captions/*.vtt`: AA Grapevine's own English captions, and YouTube's Spanish ones
tidied by hand) and the pages that play the videos may use them; Drive's player shows them only once they are added to
the file in Drive: open the file in Drive → **⋮ → Manage caption tracks** → add the `.vtt` file, with its language.

**Without internet** the slide says "This video plays from the committee's Google Drive and needs internet", with a
QR code and links to its Drive page and its YouTube copy, at once. When Drive itself refuses (its daily limit, a file
moved), Drive's own player says so: use the YouTube link on the printed copy.

**On paper and in the overview** a video or a recording is its poster card: its picture, title, length and credit — and
on paper where it plays from, with a QR code of its Drive page. Never Drive's player.

**In the workshops** (since November 2026): the information workshop plays the first three minutes of AA's Twelfth
Step Tools right after Part 1's section slide (its questions take five minutes instead of eight, so it stays an hour),
and three minutes of La Viña's video after "Two magazines, one message", which starts switched off: turn it on for a
room with Spanish speakers. The writing workshop plays the same three minutes of AA Grapevine's video after "Our
meeting in print", and the Taller de escritura three minutes of La Viña's in the same place (both plans three minutes
longer: 118 and 87).
Each part ends where the video's captions end a sentence and the next one starts — a quarter of a second or more
before it — and its notes say where to pause it, with the words just before ("Pause it at 3:10, right after '…and
lots more'"). Change a part's `end` only to another such place, and its notes with it
(`tests/test_presentations_workshops.py` and `tests/test_presentations_media.py` check them).

**To add a video or a recording:**

1. Put the file in the committee's Drive folder `booth/Media/`, shared like the folder ("Anyone with the link").
2. Copy its id: the long part of its Drive link, `drive.google.com/file/d/<id>/view`.
3. Add it to `config/site.yml` under `site.media`, with a new key: `kind` (`video` or `audio`), `drive` (the id),
   `lang`, `pub`, `seconds` (its length), a video's `width` and `height`, `title` and `credit` (`{ en: …, es: … }`), a
   recording's `issue`, `poster` (a picture in `src/assets/img/media/`), `captions` (a `.vtt` file in
   `src/assets/captions/` — and add the same file to the Drive file: ⋮ → Manage caption tracks, so Drive's player
   shows it too), and `youtube` when it has a YouTube copy. The comments there say more.
4. Use its key in a slide's `media:`, write in its notes where to pause it (and, for a recording's part that starts
   later, where to drag it), and run the checker. Never put the file itself in the repository.

`booth/Media/` is the booth folder's one stream-only folder: the booth display plays its files from the Drive share
too, and the website update never downloads, saves or publishes them (its run log names them "stream-only"). Keep the
committee's videos and recordings in that folder only — a copy in another booth folder would be saved with the site.

### The newest issue's cover (`cover:`)

`cover: "gv"`, `"lv"` or `"both"` on a `bullets`, `columns`, `table`, `text`, `quote` or `live` slide puts the newest
issue's cover beside the slide's content: **the cover the home page shows** (the newest issue the site knows, with the
cover the daily sync keeps of it), with its issue under it ("December 2026") and the credit "Cover © AA Grapevine,
Inc." ("Portada © AA Grapevine, Inc." in a Spanish deck). It changes by itself when a new issue is out. When the newest
issue has no cover in the data yet, the slide shows the other magazine's, or none — never an older issue's cover, and
never an empty frame.

```yaml
  - id: "newest-issues"
    layout: "bullets"
    cover: "both"
    title: "The newest issues"
    items:
      - "Grapevine comes out every month, La Viña every two months"
      - "In print, online, in the app — and La Viña in audio too"
    minutes: 1
    notes: |
      SAY: Here are the newest covers, the same ones the committee website's home page shows. If you have a printed copy of either magazine, pass it around now so people can hold it.
```

The slide of this month's issues (`kind: "issues"`) shows each issue's own cover beside it — this month's, switching
on the 1st with the month, as `{live:gv_issue}` does; an issue without a cover of its own shows none. La Viña's issue
comes first in a Spanish presentation, Grapevine's first in an English one (the site's rule for the two magazines).

## Inside any text

- `**bold**`, `_italic_` and links: `[the guidelines](https://www.aagrapevine.org/guidelines-contributing-grapevine)`.
  A link (and a `url`) is an `https://` address, a page of the site written from its first slash
  (`/contribute/#deadlines` — no `/es/` and no `/aagrapevine/`: the site adds them; in a Spanish presentation the
  link shows and opens the Spanish page, on the English page too), a file of the site written the same way
  (anything under `/assets/`, or an address that ends in a file name: `/events.ics`, `/feed.xml` — opened as
  written, never with an `/es/` added; the Spanish calendar is `/es/events.ics`), or an e-mail address.
- `{fill:date}` — one of the presenter's blanks.
- `{slide:history-1}` — "slide 12": that slide's number in the version being shown ("not in this version" when it is
  left out). Use it instead of writing slide numbers.
- `{lang:es}…{/lang}` — words in Spanish inside an English text: a few words, a paragraph, or a whole line of the
  notes (`{lang:es}EN ESPAÑOL: …{/lang}`). The player marks them as Spanish, so a screen reader reads them in Spanish.
  Open and close it on the same line, one at a time (`{lang:en}…{/lang}` marks English words in a Spanish text). A
  slide written all in Spanish takes `lang: "es"` instead.
- `{ui:customize}` — a button of the player, by its name in the language of the page ("Customize" on the English page,
  "Personalizar" on the Spanish one). Write "{ui:customize} → {ui:your_details}" instead of the English names. The
  buttons: `customize`, `version`, `slides`, `edit`, `add`, `your_details`, `prepare`, `save_share`, `notes`,
  `overview`, `presenter_view`, `print`, `full_screen`, `black_screen`.
- `{only:short}` or `{not:short,visit}` at the START of a line of the notes: that line is only in those versions, or in
  every version but those (their `id`s, separated by commas) — a TRANSITION to a slide another version leaves out, a
  paragraph for running late.
- `{live:…}` — a fact of the day, filled in when the slide is shown. The last column is what it says when it has
  nothing to say (no data, an offer that is over, a copy opened after the last date the build knew); "—": always
  known, or empty by design — write it where an empty value reads well:

| Key | Example | When there is nothing to say |
|---|---|---|
| `site`, `site_url` | neta65.github.io/aagrapevine · https://neta65.github.io/aagrapevine/ | — |
| `email` | grapevine@neta65.org | — |
| `panel` | Panel 77 (2027–2028) | — |
| `as_of` | October 2, 2026 — the day the facts were read | — |
| `month`, `year` | October 2026 · 2026 (they switch on the 1st, for a year ahead) | — |
| `meeting_next` | Wednesday, October 21, 2026 — the next meeting, until it ends: from 8 PM on a meeting night it is next month's ("the next meeting" in a workshop) | "see the Meetings page" |
| `meeting_day` | Wednesday, October 21, 2026 — the meeting's own date, until midnight Central after its day: during AND after tonight's meeting it is still tonight's (the committee meeting's title slide) | "see the Meetings page" |
| `meeting_after` | Wednesday, November 18, 2026 — the meeting after `meeting_day`: for a "Next meeting" slide shown DURING a meeting. It moves on with `meeting_day`, at midnight | "see the Meetings page" |
| `meeting_month` | October 2026 — the month of `meeting_day`, switching with it (the title slide's "October 2026 meeting") | "Monthly" |
| `meeting_rule` | every third Wednesday of the month | — |
| `meeting_time` | 7:00 – 8:00 PM Central time | — |
| `meeting_platform` | Google Meet — where the committee meeting is held (`meeting: platform:`) | — |
| `meeting_link` | meet.google.com/rva-tmst-vdb — its link as a slide writes it | "see the Meetings page" |
| `meeting_url` | https://meet.google.com/rva-tmst-vdb — the same link in full, for an e-mail | "see the Meetings page" |
| `meeting_code` | rva-tmst-vdb — what the Google Meet app asks for (a Zoom meeting's ID, kept on one line) | — |
| `meeting_zoom_id`, `meeting_passcode` | the older names: the meeting code (or Zoom ID), and a passcode (empty on Google Meet) | — |
| `meeting_phone` | empty on Google Meet: a Google Meet room has no number to call, so a slide says "see the Accessibility page". A Zoom meeting's is Zoom's dial-in number for joining by phone, with its city (the first of `phone_access:`) | "see the Accessibility page" |
| `meeting_phone_passcode` | what a caller types as the passcode: the chair's numbers-only phone passcode in `phone_access:` (or the meeting's passcode, when it is numbers only). Empty until it is set there, and for a Google Meet room | — |
| `speaker_name` | Rick W. — the guest speaker of `meeting_day`'s meeting, moving on with it at midnight; "none tonight" for a meeting with no guest speaker (November 18, 2026) | "to be announced" |
| `speaker_position` | Past delegate, Area 65 Northeast Texas (Panel 73); … — their service position ("the Meetings page lists no guest speaker for this meeting" without a speaker) | "to be announced" |
| `speaker_topic` | Grapevine as a Twelfth Step tool: … — the topic ("none" without a speaker) | "to be announced" |
| `speaker_line` | Rick W. — Past delegate, Area 65 Northeast Texas (Panel 73); … — the name and the position ("none tonight" without a speaker) | "to be announced" |
| `speaker_note` | guest speaker: Rick W. — or "no guest speaker this month" for a meeting with no guest speaker (December 16, 2026): for another meeting's slides (the Grapevine Meeting's announcements), with `meeting_day` | "guest speaker: to be announced" |
| `speaker_after` | Jeannie M. — “Grapevine and La Viña as Public Information tools” — the guest speaker of `meeting_after`'s meeting (next month's, on a slide shown during the meeting); "none this time" for a meeting with no guest speaker (December 16, 2026, on November 18's slides) | "to be announced" |
| `speaker_slides` | for the chair's notes: "Tonight's guest speaker shares slides: …" (the speaker's `slides: true`); on a night with no guest speaker, "No guest speaker is listed for tonight: choose the version 'No guest speaker', with a topic to share on until 7:30." | "No slides are listed for tonight's guest speaker; if they bring some, check their screen sharing at the sound check too." |
| `grapevine_meeting_next` | Wednesday, January 6, 2027 — our Grapevine Meeting, the next one until it ends | "see the Events page" |
| `grapevine_meeting_day` | Wednesday, January 6, 2027 — its own date until midnight Central after it (its title slide) | "see the Events page" |
| `grapevine_meeting_after` | Wednesday, February 3, 2027 — the one after `grapevine_meeting_day`, moving on with it | "see the Events page" |
| `grapevine_meeting_time` | 7:00 – 8:00 PM Central time | — |
| `grapevine_meeting_link` | meet.google.com/rva-tmst-vdb — its link as a slide writes it | "see the Events page" |
| `lv_workshop_next` | Thursday, October 22, 2026 — the next one, until it ends | "see La Viña's events calendar at aalavina.org" |
| `lv_workshop_time`, `lv_workshop_zoom_id` | 2:00 – 3:00 PM Central time (3:00 PM Eastern) · its Zoom ID | — |
| `price_gv_print`, `price_gv_digital`, `price_lv_print`, `price_lv_digital` | $36.00 … — the 1-year price in effect on the day the slide is shown | "see the Shop page" |
| `price_change_note` | "Prices change on January 1, 2027: …", then "New prices as of January 1, 2027." — empty when no notice is current | — |
| `price_change_date` | January 1, 2027 (while a notice is current; empty otherwise) | — |
| `gv_issue` | October 2026 · Loneliness — this month's issue | "see aagrapevine.org" |
| `gv_next_issue` | November 2026 · Classic Grapevine — the next issue | "see aagrapevine.org" |
| `gv_theme` | Loneliness — this month's theme alone, without the month | "see aagrapevine.org" |
| `lv_issue` | September–October 2026 · Servicio en AA — the issue of these months. A La Viña theme has its English words in brackets when they are written by hand ("La alegría de vivir (The Joy of Living)"); a machine's are left out | "see aalavina.org" |
| `lv_next_issue` | November–December 2026 · La alegría de vivir (The Joy of Living) — the next issue | "see aalavina.org" |
| `lv_theme` | Servicio en AA — the theme alone | "see aalavina.org" |
| `next_deadline_gv` | November 1, 2026 — June 2027: Emotional Sobriety — until that day is over, then the next one | "see aagrapevine.org for Grapevine's themes" |
| `next_deadline_lv` | October 17, 2026 — May–June 2027: Recaídas (Relapses) — the English as in `lv_issue` | "see aalavina.org for La Viña's themes" |
| `botm` | the title of Grapevine's Book of the Month, until its offer ends | "see aagrapevine.org's Book of the Month" |
| `botm_lv` | the title of La Viña's Libro del mes, until its offer ends | "see aalavina.org's Libro del mes" |
| `store_offers` | Free shipping at the Grapevine and La Viña stores (November 1 – December 31, 2026); Holiday gift offers at the Grapevine and La Viña stores (through December 31, 2026) — the stores' offers on the day (`config/site.yml`, `store_offers:`, as the Shop page lists them, first day first), each with its days; it switches when an offer starts or ends (the committee meeting's "Special offers") | "see the Shop page" |
| `gv_audio_phone`, `lv_audio_phone` | (559) 726-1216 · (559) 670-1601 — the story lines for recording a story by phone | "see the Share your story page" |
| `assembly_next` | NETA 65 Spring Assembly 2027 · Fri, Mar 19 – Sun, Mar 21, 2027 — the next NETA 65 assembly until it is over, then the one after it ("(details to be confirmed)" while the Events page says so) | "see the Events page" |
| `gv_open_meeting` | Wednesdays, 11:00 AM Central (noon Eastern) — the Grapevine Weekly Open | "see the Meetings page" |
| `lv_open_meeting` | Thursdays, 11:00 AM Central (noon Eastern), starting Nov. 5, 2026 — the Reunión Abierta de La Viña ("since Nov. 5, 2026" from that day) | "see the Meetings page" |
| `open_meeting_zoom` | Zoom 871 2036 8287, passcode 238047 — the weekly open meetings' Zoom room | "see the Meetings page" |

**Pair the meeting keys that move on together.** `meeting_day`, `meeting_month` and `meeting_after` move on together,
at midnight Central after the meeting day; `meeting_next` moves on earlier, when the meeting ends (8 PM Central). From
the end of a meeting until midnight, `meeting_next` already names next month's meeting while the other three still go
by tonight's. So in one sentence, and on one slide, use `meeting_day` with `meeting_month` and `meeting_after` (the
committee meeting's title slide: "{live:meeting_month} meeting" over "{live:meeting_day} · {live:meeting_time}";
"Next meeting: {live:meeting_after}" on a slide shown during the meeting), and `meeting_next` on its own, for "the next
meeting" in a workshop ("Next meeting: {live:meeting_next}"). Never mix them: "the {live:meeting_month} meeting on
{live:meeting_next}" names two different meetings between 8 PM and midnight. The guest speaker keys go the same way:
`speaker_name`, `speaker_position`, `speaker_topic`, `speaker_line`, `speaker_note` with `meeting_day` (tonight's
speaker), `speaker_after` with `meeting_after` (next month's); and `grapevine_meeting_day` with
`grapevine_meeting_after` on the Grapevine Meeting's own slides.

In the chair's paperwork (the committee meeting's `paperwork:` block: the agenda e-mail, the reminder, the short
draft notes of the meeting — its `minutes` text), `{paper:speaker}` (the name and position),
`{paper:speaker_position}` and `{paper:speaker_topic}` — and for a Spanish paragraph `{paper:speaker_es}` and
`{paper:speaker_topic_es}` (the position and topic in Spanish, as the Spanish Meetings page gives them) — are the guest speaker of the meeting the text is for, and so are the speaker
keys in the agenda's rows there ("none at this meeting" for a meeting with no guest speaker, "to be announced" for
one whose speaker isn't listed yet). A line whose `{paper:…}` facts are all empty (a meeting with no guest speaker)
is left out. So is every speaker line in a version that leaves out the slide `paperwork: speaker_slide:` names (the
committee meeting's "No guest speaker", for a speaker who can't come). The panel warns when the version leaves out a
listed speaker, or keeps the speaker's part for a meeting with none, and "Start next month" picks the version for
the next meeting: the first one when it has a speaker, "No guest speaker" when the list gives it none. The notes
name the speaker by service position only. The committee meeting is not a business meeting: its block has no
minutes to approve, no old business and no action items, so its "Start next month" carries nothing over (it clears
the blanks of one night: tonight's topic, the volunteers, the stories mentioned). A deck may still have `actions`
and `old_business` rows (the sample deck in `tests/fixtures/presentations/` does).

Write a meeting code or a Zoom meeting ID as `{live:meeting_code}` (or its older name `{live:meeting_zoom_id}`),
never as digits: the checker takes digits for a phone number.
The phone numbers the site itself publishes (anywhere in `config/site.yml`, and the two story lines) pass the
checker, but write them with their keys too: `{live:meeting_phone}`, `{live:gv_audio_phone}`,
`{live:lv_audio_phone}` follow the site when a number changes. (The Zoom IDs and the time ranges the facts give never
break across two lines on a slide.)

## The rules every slide and every note follows

Anyone can open the notes, so they follow the same rules as the slides.

- **Anonymity**: no names, faces, personal phone numbers or personal e-mail addresses. A presenter is a service
  position. A first name only in the presenter's own notes (`{fill:first_name}`). Only service e-mail addresses
  (aagrapevine.org, aalavina.org, aa.org, neta65.org), and only phone numbers that are toll-free or that the site
  itself publishes (better: their `{live:…}` keys).
- **Attraction rather than promotion**: describe, never sell — no "subscribe now", "hurry", "last chance", "before
  prices go up".
- Keep the line **"Not an official AA Grapevine, Inc. presentation"** (in a Spanish presentation **"No es una
  presentación oficial de AA Grapevine, Inc."**) and the credit line under every quotation and the Preamble, exactly
  as in the decks. No logos, covers or artwork of NETA 65, AA, Grapevine or La Viña — except exactly these two, each
  with its credit (the player writes it): the newest issue's cover (`cover:`, and each issue's own on the slide of this
  month's issues) and a video's or recording's own poster (a `video` or `audio` slide). Nothing else. (The owner
  decided this on November 28, 2026, asking for exactly these: the covers the home page shows, never the photos
  library's, and the committee's videos and recording, streamed from its Drive.)
- **Quoting AA Grapevine** on a slide: only the Preamble with its credit line, and the AA Grapevine Statement of
  Purpose on the Grapevine Meeting's slides, word for word as aagrapevine.org/about-us gives it, with its credit line
  "AA Grapevine Statement of Purpose · aagrapevine.org/about-us · © AA Grapevine, Inc.; reprinted with permission"
  (the owner's decision of November 28, 2026). The two histories (`history-grapevine-la-vina.yml`,
  `historia-grapevine-la-vina.yml`) show both Statements of Purpose word for word too, at the owner's request of the
  same day, both with the credit "© AA Grapevine, Inc.; reprinted with permission" ("© AA Grapevine, Inc.; reimpreso
  con permiso" in the Spanish one): the committee holds AA Grapevine's written permission. No other Grapevine or La Viña text (a story, a Daily Quote) is quoted on a slide: it is named or linked. The
  only artwork is the covers above, and the only story a deck plays is "Carrito chocón", from La Viña's audio edition
  — in the recording workshop, and switched off to start with in the Spanish history (an `audio` slide, streamed
  from the Drive, never written out).
- The site's words: "document", never "PDF" — not even "Save as PDF": the print window can "save it as a
  document"; "stays current", never "automatically"; a session, workshop, facilitator, presenter or review
  questions — AA shares experience, so never lesson, course, class, training, trainer, quiz, teach or taught ("what
  my sponsor shared with me", "showed me"); GVR and RLV service is a "position", never a "job". A word-for-word
  quotation may keep its own words.

## A presentation in Spanish

`taller-de-escritura.yml` and `orientacion-rlv.yml` are La Viña's: written by hand in Spanish for a Spanish-speaking
room, from the English writing workshop and orientation (the same parts, versions, timing and slide ids where a
slide matches), not translated line by line. So is `taller-de-coordinacion.yml` (round 52), from the chairing
workshop: the same eight parts, four versions and minutes part by part, with La Viña's own slide ("La Viña, desde la
silla de quien coordina"), the bilingual meeting in place of "La Viña in Spanish", and its own handouts (a bilingual
sample script among them; `tests/test_presentations_chairing.py` `SpanishTwin`). `historia-grapevine-la-vina.yml`,
the history, was written by hand beside the English one (the same seven parts and two versions, the same slide ids
where a slide matches, its own slides and times: La Viña's video, La Viña today, its audio story). What is different
in a file with `lang: "es"`:

- **Everything is in Spanish**: titles, slides, notes (with Spanish labels: `DI:`, `HAZ:`, `PREGUNTA:`, `CONSEJO:`,
  `TRANSICIÓN:` …), and the line "No es una presentación oficial de AA Grapevine, Inc.". A few English words inside
  Spanish text are marked `{lang:en}…{/lang}` (a Grapevine section's name, an exercise's English prompt for a
  bilingual room). `card`, `presets` and `fillins` keep their `en` and `es` texts, as in every file. The register is
  the Spanish site's: "tú" to one person (the slides' instructions, the presenter in the notes), "ustedes" to the
  room — never "usted" or "vosotros".
- **The player writes its own words in Spanish**: "Datos al 26 de noviembre de 2026" on the title slide, "Parte 1 ·
  …" over a part's slides, the notes' TIEMPO line, "(no está en esta versión)" for `{slide:…}`, a live list's heads
  ("Edición", "Tema", "Fecha límite") and the time card's "minutos".
- **The day's facts are in Spanish**: every `{live:…}` key and every `live` slide gives its dates, times, issues and
  offers as the Spanish pages do — "cada tercer miércoles del mes", "7:00–8:00 p. m., hora del Centro", "miércoles,
  16 de diciembre de 2026", "Noviembre–Diciembre 2026 · La alegría de vivir" — and La Viña's themes come without their
  English gloss. Grapevine's themes and book titles stay as Grapevine writes them. A fact with nothing to say says
  where to look in Spanish: "consulta la página de Reuniones", "consulta los temas de La Viña en aalavina.org", "por
  anunciar" … (`FALLBACKS_ES` in `eleventy/filters/presentations.js`, the twin of the table's last column). Its
  links go to the Spanish pages (`/es/contribute/#deadlines`).
- **Links to the site's pages open the Spanish pages**: write them as in any deck, `[aquí](/contribute/)` or a
  card's `url: "/contribute/"` (without `/es/`: the player adds it — an address written with it keeps that one,
  never `/es/es/…`). The player shows and opens `grapevine.neta65.org/es/contribute/`, on the Spanish page and on
  the English one alike. A file of the site (`/assets/…`, `/events.ics`) opens as written, as in any deck. The
  same goes for a QR code (`qr: "/contribute/"`, a `qr` slide's `url`): a page's code opens the Spanish page, a
  file's opens it as written.
- **Quotations**: only a Spanish text the committee has word for word (the Preamble from the Libro de trabajo de La
  Viña, the Responsibility Statement from the Manual del RLV; in the history, the two Enunciados de Propósito from
  SP-52, pp. 3–4), with its credit line. An English deck's A.A.W.S.
  quotation with no Spanish text here becomes a slide that says the same in our own words, with its source named
  ("en nuestras palabras").
- **Facts the English decks do not give for La Viña are not guessed**: how La Viña prints a writer's name or edits a
  story — the notes say to check aalavina.org. A phone number or an e-mail address is one the site or the other
  decks already give (`preguntas@aagrapevine.org`, `manuscritoslv@aagrapevine.org`, (800) 640-8781 …).
- The presenter's service position in Spanish is the blank `puesto`, shared by the Spanish presentations (the
  English ones have `presenter`); the first name is shared by all.
- Check them like the others: `tests\test_presentations.py config\presentations\taller-de-escritura.yml`; and
  `python -m unittest tests.test_presentations_spanish -v` (the Spanish decks, their language, notes, versions and
  facts, and the event pages that link La Viña's two); the two histories also
  `python -m unittest tests.test_presentations_history -v` (their exact minutes, SOURCES lines, quotations, facts and
  videos).

## Changing a presentation

- **Change a slide**: edit its text and save; keep its `id`. Presenters who had changed that slide on their device
  see "Changed since you edited it" and choose the new version or theirs.
- **Add a slide**: copy a slide of the same layout, give it a new `id`, and put it where it belongs. It appears in
  its place for everyone, also for presenters who changed the presentation on their device.
- **Remove a slide**: delete it, and take its id out of every version's `hide` / `only` and every `{slide:…}`
  (the checker names any left behind).
- **Move a slide**: move its whole block. Its `{slide:…}` numbers follow by themselves.
- Then run the checker, and have a look at `/orientation/` once the site is rebuilt.

How it is built (for whoever maintains the site): `src/_data/presentations.js` reads and checks these files (the
`presentations` list the page uses), `eleventy/filters/presentations.js` adds the day's facts (in the deck's `lang`) —
a video's or recording's details from `config/site.yml` `site.media` (`eleventy/site-media.js`), the newest issue's
cover as the home page chooses it (`eleventy/latest-issue.js`) —, and `src/pages/presentations-json.11ty.js` writes one
file per presentation, `/orientation/presentations/<id>.json`, which the player opens.
