# Photos, slides, reports, notes, workshops and sign-up forms

> Part of the [how-to guide](README.md). This page covers the "everyday" folders of the committee's Google Drive
> panel folder. The rules that every Drive file follows (the panel folder, sharing, dates in names, what is never
> published) are in [The Drive panel folder](drive-panel-folder.md); every file type is in [File types](file-types.md).

**Contents**

1. [What this is](#1-what-this-is)
2. [Quick start](#2-quick-start)
3. [The folders at a glance](#3-the-folders-at-a-glance)
4. [Full reference with examples](#4-full-reference-with-examples) —
   [names](#41-name-a-file-so-its-title-and-date-come-out-right) ·
   [reports](#42-reports--area-and-committee-reports) ·
   [notes](#43-notes--minutes-agendas-and-meeting-notes) ·
   [slides](#44-slides--presentations-and-the-deck-copies) ·
   [workshops](#45-workshops--workshop-materials) ·
   [forms](#46-forms--google-forms-for-sign-ups) ·
   [photos](#47-photos--photo-albums) ·
   [any other folder](#48-any-other-folder-name-other) ·
   [loose files](#49-files-sitting-directly-in-the-panel-folder) ·
   [file types](#410-what-each-file-type-becomes-in-these-folders) ·
   [a General Service Conference](#411-77gsc--one-general-service-conferences-documents)
5. [What happens next](#5-what-happens-next)
6. [Where it shows on the website](#6-where-it-shows-on-the-website)
7. [Going further: change the code](#7-going-further-change-the-code)
8. [Troubleshooting](#8-troubleshooting)
9. [Good practice and AA principles](#9-good-practice-and-aa-principles)
10. [See also](#10-see-also)

---

## 1. What this is

The committee shares its files in the public Google Drive folder **A65_GV**, inside the panel folder
**2027-2028_Panel77_GVLV**. Each kind of file goes in its own sub-folder: `reports`, `notes`, `slides`, `workshops`,
`forms` and `photos` (Spanish names work too), one folder per General Service Conference (`77gsc`), plus any folder
with a name of your own. You drop a file in; at the
next update the site lists it with a title in English and Spanish. Documents go to the **Documents** page (Committee →
Documents, beside the official Grapevine and La Viña documents — the Portfolio until round 41, whose address
`/portfolio/` forwards there), pictures and videos to **Photos**.

Where these files show up (site address `https://neta65.github.io/aagrapevine`; Spanish pages add `/es`):

| Page | English | Spanish |
|---|---|---|
| Documents (documents, slides, sign-up forms; one type per folder: `/documents/?cat=reports` …; all the committee's files: `/documents/?src=neta`) | `/documents/` | `/es/documents/` |
| Photos (albums, and the Grapevine and La Viña magazine covers) | `/photos/` | `/es/photos/` |
| What's new + RSS feed | `/whats-new/`, `/feed.xml` | `/es/whats-new/`, `/es/feed.xml` |
| Site search | `/search/` | `/es/search/` |
| Monthly digest (and the monthly e-mail, when it is switched on) | `/digest/` | `/es/digest/` |
| Booth display (the albums' pictures and the magazine covers, a day's share, as slides; About page) | `/about/#booth` | `/es/about/#booth` |
| A few pages that link one particular file (Meetings, Monthly toolkit, Shop, GVR / RLV 101) | see [§6](#6-where-it-shows-on-the-website) | |

None of these files becomes an event or goes into the calendar feed (`/events.ics`). Among Drive files only a dated
flyer does that — see [Flyers and events](flyers-and-events.md).

---

## 2. Quick start

### Add a document (report, minutes, slides, workshop handout, sign-up form)

1. Open Google Drive → **A65_GV** → **2027-2028_Panel77_GVLV**.
2. Open the folder for the kind of file: `reports`, `notes`, `slides`, `workshops` or `forms`. If it is missing,
   create it (today the panel folder has no `forms` folder yet).
3. Name the file **date first, then a clear title**, for example `2027-02-17 Committee report - February.pdf`.
   Keep the words PRIVATE, PRIVADO, (Responses) and (Respuestas) out of the name — files with them are never published.
4. Upload it (PDF is the safest; Word, PowerPoint, Google Docs, Google Slides and Google Forms work too).
5. Wait for the next update — the midday or evening refresh, else by the next morning — or start one now: GitHub →
   **Actions** → **Website update** → **Run workflow**, tick **skip_crawl**, click the green button. It takes a
   few minutes.
6. Check `/documents/?cat=reports` (type **Committee reports**). The card says "Committee report - February", February 17, 2027.

### Add photos (one album)

1. Open **2027-2028_Panel77_GVLV** → `photos`.
2. Make a sub-folder for the event and **put the year in its name**: `2027 Spring Assembly`. The folder name is the
   album name.
3. Upload pictures (and short videos) **in which no AA member can be recognized**.
4. Optional: rename pictures to say what they show — `Literature display.jpg`. A camera name such as `IMG_0142.jpg`
   becomes something like "2027 Spring Assembly #3" (the number is its place in the folder).
5. After the next update: the album is on `/photos/` (Home's *More on this site* row links it), and What's New
   says, for example, "4 new photos in 2027 Spring Assembly".

### Add a magazine cover

1. Open **2027-2028_Panel77_GVLV** → `photos` → `AAGrapevine_covers` (Grapevine) or `AALavina_covers` (La Viña).
2. Open the folder of the issue's year — make it (`2027`) when a new year starts.
3. Name the picture by its issue: Grapevine `GV_2027-01_January.jpg` (the month, 01–12); La Viña
   `LaVina_2027-01_Enero-Febrero.jpg` (the issue, 01 = January–February … 06 = November–December).
4. Upload it. That's all: at the next update it is on `/photos/#covers` (block "Grapevine · 2027", "January 2027"
   under it), in the site search, and on What's New as "1 Grapevine cover added (January 2027)"; on `/photos/`
   it gets the "New" badge when it is a new issue. Leave `_index.csv` (your checklist) where it is: the site never reads or shows it.
   Details: [§4.7](#47-photos--photo-albums), "Magazine covers".

**You do not have to watch for new issues.** Since round 49 (December 2026), when a new Grapevine or La Viña issue
has been online for a day and its cover is not in these folders yet, the website opens the GitHub issue **"A magazine
cover is missing"**. It gives the exact file name (`GV_2027-01_January.jpg`), a link to the Drive folder to save it
in (and says when to make the year's folder first) and a link to the publisher's full-size picture of the cover:
open the picture, save it under that name, upload it into that folder. The issue closes itself at the next update
that reads Drive ([Automation and troubleshooting §8.6](automation-and-troubleshooting.md#86-a-magazine-cover-is-missing)).

---

## 3. The folders at a glance

| Folder (any of these names) | Put here | Shows on |
|---|---|---|
| `reports` · report, informes, informe, reportes, reporte | Area and committee reports, treasurer reports | Documents type **Committee reports / Informes del comité** (`?cat=reports`) |
| `notes` · note, notas, nota, minutes, minutas, minuta, actas, acta | Minutes, agendas, meeting notes | Documents type **Meeting notes / Notas de reunión** (`?cat=notes`) |
| `slides` · slide, presentaciones, presentación, presentation(s), diapositivas, powerpoint, deck(s) | PowerPoint, Google Slides, Keynote | Documents type **Presentations / Presentaciones** (`?cat=slides`) |
| `workshops` · workshop, talleres, taller | Handouts, worksheets, the editorial calendar | Documents type **Workshops / Talleres** (`?cat=workshops`) |
| `forms` · form, formularios, formulario, sign up(s), signup(s), inscripciones, inscripción | Google Forms for sign-ups | Documents type **Forms & sign-ups / Formularios e inscripciones** (`?cat=forms`) |
| `77gsc` · `77 GSC`, `77th GSC`, `GSC 77`, `77th General Service Conference`, `77.ª Conferencia de Servicios Generales`, `CSG 77` (the Conference's number in the name) | One General Service Conference's documents: its preliminary agenda, the status grid of its proposed agenda items … (public GSO documents only) | Documents type **77th General Service Conference / 77.ª Conferencia de Servicios Generales** (`?cat=gsc-77`) and the quick collection **77th GSC** — [§4.11](#411-77gsc--one-general-service-conferences-documents) |
| `photos` · photo, fotos, foto, pictures, picture, pics, images, image, imágenes, imagen, gallery, galería | Pictures and short videos, one sub-folder per album; the magazine covers in `AAGrapevine_covers/<year>/` and `AALavina_covers/<year>/` | `/photos/` albums; the covers in its **Magazine covers** section (`#covers`); the pictures (not the videos) of every album but "To Organize" also play on the booth display ([§4.7, Elsewhere](#elsewhere)) |
| any other name, e.g. `Archive`, `Handouts` | Anything that fits nowhere else | a Documents type with the folder's own name (`?cat=folder-archive`); its pictures make a `/photos/` album |
| `flyers` · volantes, folletos … | Event flyers | see [Flyers and events](flyers-and-events.md) |
| `bulletin` · boletín, announcements, anuncios … | Bulletin posts | see [Bulletin](bulletin.md) |
| `booth` · booths, mesa, kiosk, kiosko, kiosco, display, pantalla, stand, exhibit, exhibición … | Photos, videos, sound files and short notes for the booth display | the booth display on `/about/#booth` only — see [The Drive panel folder §3.6](drive-panel-folder.md#36-the-booth-folder-new) and [Booth display](booth.md) |

How the folder name is read (code: `category_for()` in [drive.py](../scripts/sync/drive.py)):

- Only the **first folder below the panel folder** counts. `reports/2027/March.pdf` is a report;
  `reports/photos/x.jpg` is still a report (a picture card on the Documents page, not an album photo).
- Capitals, accents and punctuation do not matter, and the word can be anywhere in the name as a **whole word**:
  `Meeting Notes`, `Fotos 2027`, `Informes-Reports`, `Treasurer reports` all work.
- When two words match, **the one that comes first in the name wins**: `Fotos del taller` is photos,
  `Taller de fotos` is workshops.
- Two folders of the same kind are fine (`reports` and `Informes`): their files go to the same type.

Folder names that surprise people (checked with the real function):

| Folder name | Becomes | Why |
|---|---|---|
| `Agendas` | its own type "Agendas" | "agenda" is not a notes word — use `notes`, or `Meeting Notes and Agendas` |
| `Photography`, `Fotografías`, `Photobooth` | its own type / one album named after the folder | not photos words (only the words in the table above are) |
| `Booth photos`, `Display boards`, `Mesa de literatura` | the booth display only — no album, no card | a booth word comes first; pictures for `/photos/` go in `photos/`, e.g. `photos/2027 Booth at CityWide/` |
| `Slideshow`, `Keynote` | its own type | not slides words |
| `Training`, `Orientation`, `Capacitación` | its own type | not workshops words |
| `Surveys`, `Encuestas`, `Registration` | its own type (a Google Form there is still a Forms & sign-ups file) | not forms words |
| `Treasury`, `Financials` | its own type | `Treasurer reports` would be reports |
| `Gallery 2027`, `Pictures`, `Galería` | photos | photos words |
| `Slide deck`, `Decks`, `PowerPoint` | slides | slides words |

---

## 4. Full reference with examples

### 4.1 Name a file so its title and date come out right

These rules are the same in every folder of this page (the full list of date forms is in
[The Drive panel folder](drive-panel-folder.md)). Code: `build_item()` and `name_date()` in
[drive.py](../scripts/sync/drive.py), `date_from_text()` in [common.py](../scripts/sync/common.py).

- **A date anywhere in the name sets the file's date.** Put it first so everyone sees it. Forms that work:
  `2027-02-17` (also `2027.02.17`, `2027_02_17`, `2027 02 17`), `20270217`, US order `02-17-2027` or `2/17/2027`,
  `February 17, 2027`, `Feb 17 2027`, `17 de febrero de 2027`, and month + year (`February 2027` = February 1).
- **The date is taken out of the title** — except when the name only has a month and a year: then
  "February 2027" stays in the title (it is what tells the files apart), and a repeated year at the end is dropped.
- Also taken out: the extension, "Copy of " / "Copia de " at the start, " (1)", " copy", " copia" at the end,
  `(pinned)`-style markers, and any `(until …)` / `(hasta …)` part (only bulletin posts use those — see
  [Bulletin](bulletin.md)). Scheduling with `(from …)` works only in the bulletin.
- Underscores become spaces; `GV_LV`, `GV-LV` or `GV LV` becomes "GV/LV" (but not in `GV_LV_Report`: an underscore
  right after "LV" blocks it).
- **No date in the name** → the file gets the "last modified" date that the Drive folder shows (with the optional
  `GOOGLE_API_KEY` secret: the day the file was added to Drive), else the day the site first saw it. Without the key,
  editing an undated file re-dates it: it moves up on the Documents page and can show "New" again.
- **Not read as a date:** a year alone (`2027`), a range (`2026-2027`), year and month in digits (`2027-01`), day
  first (`17-02-2027` — month 17 does not exist), and years outside 2000–2099. Careful: a day-first date whose day
  is 12 or less is read the American way — `05-03-2027` is **May 3**, not March 5.
- Write the name **in the language of the document**. The site makes the other language automatically and marks it
  "Auto-translated" / "Traducción automática". To fix a wrong translation, see [§8](#8-troubleshooting) and
  [Translations](translations.md).

Checked examples (the file name → what the site uses):

| File | Title on the site | Date the site uses |
|---|---|---|
| `reports/2027-02-17 Committee report.docx` | Committee report | 2027-02-17 |
| `reports/2027-02-17 Committee report` (a Google Doc) | Committee report | 2027-02-17 |
| `reports/Treasurer report - March 14, 2027.pdf` | Treasurer report | 2027-03-14 |
| `reports/03-14-2027 Assembly report.pdf` | Assembly report | 2027-03-14 |
| `reports/14-03-2027 Assembly report.pdf` | 14-03-2027 Assembly report | not a date → the "last modified" date |
| `reports/GV-LV Report March 2027.pdf` | GV/LV Report March 2027 | 2027-03-01 |
| `reports/GV_LV_Report_2027-03-14.pdf` | GV LV Report | 2027-03-14 |
| `reports/Area 65 Assembly Report 2027.pdf` | Area 65 Assembly Report 2027 | the "last modified" date |
| `reports/Copy of 2027-02-17 Committee report (1).docx` | Committee report | 2027-02-17 |
| `notes/March 2027 Committee Meeting 2027.pdf` | March 2027 Committee Meeting | 2027-03-01 |
| `notes/Policy (until further notice).pdf` | Policy | the "last modified" date |
| `notes/A message (from the Chair).pdf` | A message (from the Chair) | the "last modified" date |
| `Informes/Informe del comité - 17 de febrero de 2027.pdf` | Informe del comité (Spanish) | 2027-02-17 |
| `Archive/2027-01 Newsletter.pdf` | 2027-01 Newsletter | the "last modified" date |

The Documents page prints the date as "February 17, 2027" on English pages and "17 de febrero de 2027" on Spanish pages.

**What the date changes besides the card** (code: `Ctx.effective_ts()` and `Ctx.is_new()` in
[build_data.py](../scripts/sync/build_data.py)):

| The date in the name is … | Documents page order | "New" badge (14 days) | What's New + RSS | Monthly digest |
|---|---|---|---|---|
| none (upload day) | at the upload day | yes | at the upload day | the month it was added |
| in the past (a meeting last month) | at that past day | only if that day is less than 14 days ago | at that past day — often too far down to be seen (the list keeps the newest 150 entries) | **the month it was added** |
| more than a day in the future (next month's agenda) | at the top | yes | at the day the site first saw it | the month of the date in its name (the digest takes the later of the two days) |

Real case: `2026-08-11 Grapevine Area Chair Meeting Report.pdf`, `2026-05-12 Grapevine Area Chair Meeting Report.pdf`
and `2026-08-11 Grapevine Area Chair Meeting Agenda.pdf` were uploaded on September 25, 2026. They are on the
Documents page, dated August 11 and May 12, without a "New" badge and not in What's New — and they
count in the September digest ("Committee uploads"), because they were added in September.

### 4.2 `reports/` — Area and committee reports

**Folder names:** `reports`, `report`, `informes`, `informe`, `reportes`, `reporte`, or any name with one of these
words (`Treasurer reports`, `Informes-Reports`).

**Put here:** GV/LV reports to the Area and the districts, the chair's report, treasurer reports, assembly reports.
PDF opens everywhere; Word (`.docx`) and Google Docs work too (a Google Doc's **Download** button gives a PDF).

| Example | Result |
|---|---|
| `2027-02-17 Committee report - February.pdf` | type Committee reports: "Committee report - February", February 17, 2027 |
| `February 2027 Committee report.pdf` | "February 2027 Committee report", dated February 1 (month + year stay in the title) |
| `2027-02-17 Committee report.docx` | "Committee report" — fine once, but every month's file would look the same: add a word |
| `Informes/Informe del comité - 17 de febrero de 2027.pdf` | "Informe del comité" in Spanish; the English page shows a translation marked "Auto-translated" |
| `2027 budget.xlsx`, a Google Sheet, a `.csv` | **never published** (spreadsheets can hold personal information) |
| `Literature table photo.jpg` in `reports/` | a card on the Documents page, type Committee reports, Format "Image" (not an album photo, not in the site search) |

Real files today: `2026-08-11 Grapevine Area Chair Meeting Report.pdf` and
`2026-05-12 Grapevine Area Chair Meeting Report.pdf`. Both are titled "Grapevine Area Chair Meeting Report"; the dates on the cards tell them apart.
Their Spanish title, "Informe de la reunión de coordinadores de Área de Grapevine", was written by hand in
[overrides.yml](../data/translations/overrides.yml).

**The chair's report to the Area** (since October 2026) can be made on the site: Monthly toolkit → *Your GV/LV
report* (`/monthly/#report`) → **For: Area** ([README, *For: Area*](../README.md#for-area--the-chairs-report-to-the-area)).
Its Word file, its text file and "Save as PDF" already have the dated name this folder wants: `2026-11-20 Grapevine
La Vina Area Assembly Report.docx` ("… Area Committee Meeting Report", or "… Area Report" when no Area meeting is
chosen; the date is the report's **To** day, the meeting's day). After the meeting, the page's **Next report**
button keeps the report under **Earlier reports** on the chair's device (the last 12), so its Word file can still
be downloaded or printed later under the same name. That copy lasts only as long as the browser keeps the site's
data: a private window forgets it when it is closed, clearing the site's data removes it, and Safari (a tab on an
iPhone, an iPad or a Mac, or any browser on an iPhone or iPad) may remove it after 7 days of using the browser
without a tap or click on the site — the page says so there. So each time you press **Next report**, download that
report's Word file and upload it here right away. It then shows on the Documents page (type Committee reports) as "Grapevine La Vina Area
Assembly Report" with that date. Its Spanish title is a machine translation until you give one in
[overrides.yml](../data/translations/overrides.yml), as for the older reports.

**Where reports show:** the Documents page, type **Committee reports / Informes del comité**
(`/documents/?cat=reports`), and its collection **Committee reports** (`/documents/?col=reports`, together with the
meeting notes); What's New (labelled "Document") and RSS; search; the digest
(the e-mail labels the row "Reports" / "Informes").

### 4.3 `notes/` — minutes, agendas and meeting notes

**Folder names:** `notes`, `note`, `notas`, `nota`, `minutes`, `minutas`, `minuta`, `actas`, `acta`, or a name
with one of them (`Meeting Notes`, `Meeting Notes and Agendas`). A folder called only `Agendas` is **not** notes —
it becomes its own type (see [§4.8](#48-any-other-folder-name-other)).

| Example | Result |
|---|---|
| `2027-01-20 Committee meeting minutes.pdf` | type Meeting notes: "Committee meeting minutes", January 20, 2027 |
| `2027-01-20 Agenda - January committee meeting.pdf` | "Agenda - January committee meeting" |
| an agenda for next month, uploaded early: `2027-02-17 Agenda - February committee meeting.pdf` | sorts at the top of the list and counts as new from the day it was uploaded |
| `March 2027 Committee Meeting.pdf` | "March 2027 Committee Meeting", dated March 1, 2027 |
| `Actas/Acta de la reunión - 20 de enero de 2027.docx` | "Acta de la reunión", January 20, 2027, Spanish |
| `Minutes/2027-02-17 Minutes.md` | "Minutes" — a document card that opens in Drive's viewer (a `.md` file is turned into a page only in the bulletin folder) |
| `Notas privadas.pdf` | **published** — "privadas" does not contain "PRIVADO" |
| `privately funded literature.pdf` | **not published** — "privately" contains "PRIVATE" (the check is a plain substring, capitals ignored) |

The committee meeting's agenda e-mail and draft notes can be drafted on the site, from the chair's own details:
GVR / RLV 101 → the committee meeting's presentation → Customize → **Agenda & notes**; its **Print** can save the
draft notes as a document ([Presentations §3.22](presentations.md#322-the-chairs-paperwork-agenda--notes)).

Real files today: `2026-08-11 Grapevine Area Chair Meeting Agenda.pdf`, and
`2026-10-01 Grapevine & La Viña Pricing Update - Effective January 1, 2027.pdf` →
"Grapevine & La Viña Pricing Update - Effective January 1, 2027" (the first date in the name is the file's date;
the second one stays in the title).

**Extra places notes show up:**

- **Meetings page** (`/meetings/`, `/es/meetings/`): the chair card's link "Agendas and past reports on the
  Documents page" goes to the collection *Committee reports* — the reports AND the meeting notes,
  `/documents/?col=reports` — when there are any, else to `/documents/?src=neta` (code: `reportsCol` in
  [meetings.njk](../src/pages/meetings.njk)).
- **Shop page** (`/shop/`): while a price change is announced, the notice's link "Read AA Grapevine's notice" opens
  the newest Drive file whose title or file name matches `price_changes[].doc_match` in
  [config/site.yml](../config/site.yml). Today that is the Pricing Update PDF above. Rename it so the pattern no
  longer matches, and the link quietly disappears — see [Settings](settings.md).
- The Documents page's collection **Committee reports** (`/documents/?col=reports`) holds them too, with the reports.

### 4.4 `slides/` — presentations and the deck copies

**Folder names:** `slides`, `slide`, `presentaciones`, `presentación`, `presentations`, `presentation`,
`diapositivas`, `diapositiva`, `powerpoint`, `decks`, `deck` (also `Slide deck`, `PowerPoint`).

**File types:** PowerPoint (`.ppt`, `.pptx`, `.pps`, `.ppsx`), Google Slides, Keynote (`.key`) and `.odp` become
**Slides** cards (the first slide is the card's picture, shown whole). A PDF handout in `slides/` is an ordinary
**Document** card of the same type; a picture is an "Image" card; a video a "Video" card.

| Example | Result |
|---|---|
| `2027-03-14 Spring Assembly GV report.pptx` | type Presentations: "Spring Assembly GV report", March 14, 2027 |
| `Grapevine 101` (a Google Slides file) | "Grapevine 101"; **Download** gives a PDF |
| `Presentaciones/Taller de escritura.pptx` | "Taller de escritura", Spanish; the English page shows a translation marked "Auto-translated" |
| `Information Workshop handout.pdf` | a Document card of the type Presentations |
| `Committee overview.ppsx` in a folder named `PowerPoint` | type Presentations: "Committee overview" |

#### The deck copies

The site has five **web presentations** on GVR / RLV 101 (`/orientation/#presentations`), written in
[config/presentations/](../config/presentations/README.md). The `.pptx` files in `slides/` are fixed PowerPoint
copies of them: the first four made on October 1, 2026 and rebuilt with the Google Meet details on November 11, 2026,
and the Grapevine Meeting's copy being added in November 2026. The site links each copy to its web presentation **by
the copy's title**: the title must be exactly the deck's `drive_title`.

| File in `slides/` today | `drive_title` is set in | The web presentation |
|---|---|---|
| `GVR and RLV Orientation Workshop.pptx` | `config/presentations/orientation-workshop.yml` | `/orientation/?present=orientation-workshop` |
| `Grapevine and La Viña Information Workshop.pptx` | `config/presentations/information-workshop.yml` | `/orientation/?present=information-workshop` |
| `Grapevine and La Viña Writing Workshop.pptx` | `config/presentations/writing-workshop.yml` | `/orientation/?present=writing-workshop` |
| `Grapevine and La Viña Monthly Committee Meeting.pptx` | `config/presentations/committee-meeting.yml` | `/orientation/?present=committee-meeting` |
| `Grapevine Meeting.pptx` (being added in November 2026; until then the card has no "PowerPoint copy" link). Any other Grapevine Meeting file in the Drive gets a suffix ("Grapevine Meeting - flyer", "Grapevine Meeting - notes"), never exactly "Grapevine Meeting": the match takes any file with that title, in any folder | `config/presentations/grapevine-meeting.yml` | `/orientation/?present=grapevine-meeting` |

What the match gives:

- **Documents page** (`/documents/?cat=slides`): the card shows "A fixed copy: the web version stays current and
  can be customized." and a **Present on the web** button → `/orientation/?present=<id>` (`/es/orientation/?present=<id>`
  on the Spanish page). Code: the card's `wd` field (`normalizeDoc()` in
  [library.js](../eleventy/filters/library.js): the deck whose `drive_title` equals the file's own title), drawn by
  [documents.njk](../src/pages/documents.njk) and `src/assets/js/library.js`.
- **GVR / RLV 101** (`/orientation/`): the deck's card has, in its **More** menu, **PowerPoint copy** with the line
  "Made in October 2026 · doesn't update" (the month of the file's date). Without JavaScript the card shows a
  PowerPoint copy button instead. Code: [orientation.njk](../src/pages/orientation.njk), search `set copies`.
- The deck's data file `/orientation/presentations/<id>.json` carries the same link (`drive`). Code: `driveCopy()` in
  [presentations.js](../eleventy/filters/presentations.js).

The comparison uses the file's title **as the site cleans it** (the extension, a full date anywhere in the
name, "Copy of", " (1)" / " copy" and underscores are removed; spaces are squeezed) and must then match **word for word, with the same capitals and
accents** (checked with the real functions):

| File name in `slides/` | Still linked? |
|---|---|
| `Grapevine and La Viña Information Workshop.pptx` | yes |
| `2026-10-01 Grapevine and La Viña Information Workshop.pptx` | yes — the date leaves the title |
| `Copy of Grapevine and La Viña Information Workshop (1).pptx` | yes |
| `Grapevine_and_La_Viña_Information_Workshop.pptx` | yes — underscores become spaces |
| `Grapevine and La Viña Information Workshop v2.pptx` | **no** — the title ends in "v2" |
| `grapevine and la viña information workshop.pptx` | **no** — the capitals differ |

> **Note:** the match looks at **every** committee Drive file, not only `slides/`. A PDF with exactly the same title
> (say in `workshops/`) also gets "Present on the web" on the Documents page, and when several files match, the
> "PowerPoint copy" link opens the one with the **newest date**. Keep one copy per deck.

To rename a deck, rename the Drive file **and** change `drive_title` in its YAML file (that is a push to `main`, so a
quick update follows). To refresh a copy, upload the new `.pptx` as a new version of the old file (Drive's
**Manage versions**, in the file's right-click menu — under **File information** in newer Drive menus): the file
keeps its id, so every link stays (without the `GOOGLE_API_KEY` secret, its date — and the "Made in …" month —
becomes the day of the new upload). Or upload it with the same title and delete the old file. The copies never update by themselves: changing a YAML file does not change the
`.pptx`, and changing the `.pptx` does not change the web presentation. Editing the web presentations:
[Presentations](presentations.md).

### 4.5 `workshops/` — workshop materials

**Folder names:** `workshops`, `workshop`, `talleres`, `taller` (also `Workshop materials`, `Writing Workshop`).

**Put here:** handouts, worksheets, writing prompts, facilitator notes, the magazines' editorial calendar. (Workshop
**flyers** go in `flyers/`; workshop **slides** in `slides/`, where a deck copy can get "Present on the web".)

| Example | Result |
|---|---|
| `2027-04-10 Writing workshop handout.pdf` | type Workshops: "Writing workshop handout", April 10, 2027 |
| `Writing prompts.docx` | "Writing prompts", dated by Drive's "last modified" date |
| `Talleres/Hoja de trabajo - Taller de escritura.docx` | "Hoja de trabajo - Taller de escritura", Spanish |
| `Writing workshop sign-in` (a Google Form) | type **Forms & sign-ups**, with a **Sign up** button (since round 41 every Google Form is that type, whatever its folder; the Portfolio kept it in Workshops) |

Real file today: `Grapevine as a Twelfth Step Tool - Put Them to Work (2026-2027 editorial calendar).pdf` → the title
stays as written (a year range is not a date), dated September 25, 2026 by Drive; its Spanish title is hand-written in
[overrides.yml](../data/translations/overrides.yml).

**The editorial-calendar link.** The Monthly toolkit (`/monthly/`, section "10 ways to put an issue to work") shows a
**Full editorial calendar** link to the newest committee Drive file whose title or file name contains
"editorial calendar" or "calendario editorial" (capitals ignored, any folder). Keep one of those phrases in next
year's file name, or the link disappears. Code: [monthly.njk](../src/pages/monthly.njk), search
`driveMatch("editorial calendar`.

**Where workshop files show:** the Documents page, type **Workshops / Talleres** (`/documents/?cat=workshops`);
What's New and RSS; search; digest (e-mail label "Workshops" / "Talleres").

### 4.6 `forms/` — Google Forms for sign-ups

**Folder names:** `forms`, `form`, `formularios`, `formulario`, `sign up`, `sign ups`, `signup`, `signups`,
`inscripciones`, `inscripción` (`Sign-ups` and `Sign Ups` work: a dash counts as a space).

**Make a sign-up the site shows:**

1. Create the Google Form **inside** 2027-2028_Panel77_GVLV › `forms` (create that folder first — it does not
   exist yet), or move an existing form there (right-click → **Organize** → **Move**).
2. Give it the name visitors should read: `Spring Assembly booth volunteers`. A date in front sets its date:
   `2027-03-01 Writing workshop sign-up` → "Writing workshop sign-up", March 1, 2027.
3. If you link the form to a spreadsheet, Google calls it "&lt;form name&gt; (Responses)". The site never publishes it —
   spreadsheets and names with "(Responses)" / "(Respuestas)" are excluded — but **keep it out of A65_GV**: anyone
   with the folder link can open what is inside.
4. After the next update the form is on the Documents page.

**What the site does with a form:**

- A card of the type **Forms & sign-ups / Formularios e inscripciones** (`/documents/?cat=forms`; Format "Form",
  `?fmt=form`) with one button, **Sign up** / **Inscribirse**, that opens the form (no Preview and no Download).
- What's New (labelled "Sign-up form") and the RSS feed (filed under "Committee
  uploads"); search; digest (e-mail label "Forms" / "Formularios").
- **Every update checks each form.** When it no longer accepts responses (Google sends visitors to its "closed"
  page), the form is left out of every page — Documents, search, What's New, digest — from that
  update on. Turn responses back on in Google Forms and it returns at the next update. When the check cannot decide
  (a network hiccup), yesterday's answer is kept. Code: `check_forms()` in [drive.py](../scripts/sync/drive.py),
  `closed_form()` in [build_data.py](../scripts/sync/build_data.py).
- A form that asks visitors to sign in to Google stays listed (the site only notes it).
- Where a form lands: in `forms/`, an unknown folder (`Archive`, `Surveys` …), `reports/`, `notes/`, `slides/`,
  `workshops/` or `flyers/` → the type Forms & sign-ups (since round 41: the Portfolio kept a form of a built-in
  folder in that folder's tab); in `photos/` → not on the Documents page at all (see
  [§4.10](#410-what-each-file-type-becomes-in-these-folders)).

| Example | Result |
|---|---|
| `forms/Spring Assembly booth volunteers` (Google Form) | type Forms & sign-ups, **Sign up** button |
| `forms/Spring Assembly booth volunteers (Responses)` (Google Sheet) | never published |
| `forms/Answers (Respuestas)` (a Google Form!) | never published — the name has "(Respuestas)" |
| `Inscripciones/Inscripción para la mesa de La Viña` (Google Form) | type Forms & sign-ups, Spanish title |
| `forms/Volunteer sign-up sheet.pdf` | a Document card of the type Forms & sign-ups (Preview / Open / Download) |

Real case: today a sign-up form and its "(Responses)" sheet sit in the **A65_GV root**, outside the panel folder.
The site shows neither (the form is a "loose" file, the sheet a spreadsheet). Since October 2026 the public file
`data/raw/drive.json` only **counts** such loose files (`stats.loose_skipped`); their names are written only in the
run's log (step *Sync sources and translate*), which is public too while GitHub keeps it. To publish such a form,
move it into the panel's `forms/`; move the responses sheet somewhere private.

### 4.7 `photos/` — photo albums

**Folder names:** `photos`, `photo`, `fotos`, `foto`, `pictures`, `picture`, `pics`, `images`, `image`, `imágenes`,
`imagen`, `gallery`, `galería` (also `Fotos 2027`, `Gallery 2027`). Not `Photography` or `Fotografías` — those are
unknown folders ([§4.8](#48-any-other-folder-name-other)).

**Put here:** pictures (`.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`, `.heic`, `.tif`, `.bmp`, `.svg`) and short videos
(`.mp4`, `.mov`, `.m4v`, `.avi`, `.wmv`, `.webm`, `.mkv`, `.3gp`) — **only where no AA member can be recognized**.
Only pictures and videos belong here: any other file in `photos/` is left off the Documents page and Photos
(it still shows in What's New, the RSS feed and the digest).

#### Which album a file goes to

Code: the `album` line in `build_item()` ([drive.py](../scripts/sync/drive.py)); `albumFolder`, `photoAlbumKey()`
and `photoAlbums()` in [committee.js](../eleventy/filters/committee.js).

| Where the file is | Album on `/photos/` |
|---|---|
| `photos/AAGrapevine_covers/2026/GV_2026-11_November.jpg` | not one of the committee's albums: the **Magazine covers** section, block "Grapevine · 2026" (see "Magazine covers" below) |
| `photos/2027 Spring Assembly/IMG_0142.jpg` | "2027 Spring Assembly" |
| `photos/2027/Spring Assembly/IMG_0001.jpg` | "2027 / Spring Assembly" — the folders below `photos/` are joined with " / " |
| `photos/Fall Assembly 2027/Video/intro.mov` | "Fall Assembly 2027 / Video" — a **separate** album from "Fall Assembly 2027" |
| `photos/IMG_0142.jpg` (no sub-folder) | the panel's own album, "Panel 77 (2027–2028) — photos" ("— fotos" in Spanish) |
| `Fotos 2027/IMG_1.jpg` (a photos-word folder, no sub-folder) | the panel's own album too |
| `Panel photo.jpg` sitting directly in 2027-2028_Panel77_GVLV | the panel's own album too |
| `Archive/IMG_0001.jpg`, `Archive/2025/IMG_0002.jpg` (an unknown folder) | one album "Archive" for the folder and all its sub-folders ([§4.8](#48-any-other-folder-name-other)) |
| `reports/IMG_0003.jpg`, `slides/Slide 1.png` | no album: an "Image" card on the Documents page |

- **Album title:** the folder name as written — on `/es/photos/` too: since round 39 (November 2026) an album's name
  and a photo's caption are the committee's own words and are never machine-translated (the machine had turned
  "International-Equivalent" into "International-Equivallent"). To give an album a Spanish name (or a Spanish
  folder an English one), write it by hand in [overrides.yml](../data/translations/overrides.yml):
  `"Historical Archive": { es: "Archivo histórico" }` — it shows after the next update on `/es/photos/`, in What's
  New, the feed, the digest and the search. A photo's own name works the same way (the exact file name without its
  ending). A folder's name shown on the other language's page keeps its language for screen readers: "2026
  Displays" on `/es/photos/` is marked English (`lang="en"` on the album's headings and its search entry —
  `photoAlbums` `titleLang`), so it is read with an English voice.
- **Put the year in album names.** Albums with the same sub-folder name **merge into one** — even across panels,
  and between `photos/` and `fotos/` (the album is known by its sub-folder name only).
- Avoid album names such as "Albums", "Share photos" or "Subscribe", and names that begin with the word "Docs",
  "Month" or "CM" followed by more words ("Docs 2027"): those albums get no short link, so What's New links them to
  the top of `/photos/` (they still have their `#album-…` link).

#### Captions and numbers

- **The file name is the caption** (Drive's own "description" field is not read), in both languages (an
  overrides.yml entry gives the other language's words):
  `Literature display at the Spring Assembly.jpg` → "Literature display at the Spring Assembly". Never put a
  person's name in it.
- **A date in the name** sets the photo's date and leaves the caption: `2027-03-14 Literature table.jpg` →
  "Literature table", March 14, 2027.
- **Camera and phone names get "&lt;album&gt; #n"**: `IMG_0142.jpg`, `DSC_0042.JPG`, `PXL_20270314_150102.jpg`, `MVIMG_…`,
  `VID_20270314_101010.mp4`, `20270314_101010.jpg`, `WhatsApp Image 2027-03-14 at 10.15.32 AM.jpeg`,
  `IMG-20270314-WA0003.jpg`, `Screenshot 2027-03-14 at 9.12.44 AM.png`, `Captura de pantalla …`, long random ids,
  `unnamed`, `download`, `Photo 3`, `Video 1`, `IMG_0142-edited`. Code: `is_generic_media_name()` and
  `_GENERIC_WORDS` in [drive.py](../scripts/sync/drive.py).
- **n** is the file's place among **all** the photos and videos of that same folder, A→Z by file name — named files
  count too. So numbers can skip, and a new file whose name sorts earlier renumbers the ones after it.
- Without an album the label is the folder's own name (`photos/IMG_0142.jpg` → "Photos #1"; `Fotos 2027/IMG_1.jpg`
  → "Fotos 2027 #1"), and "Photo #n" / "Video #n" for a file sitting directly in the panel folder.
- **Not recognized** as camera names (they keep the file name — rename them): GoPro `GOPR0042.JPG` → "GOPR0042";
  Pixel motion photos `PXL_20270314_150102123.MP.jpg` → "PXL 150102123.MP".

Checked example — the folder `photos/2027 Spring Assembly/` with ten files:

| File | Caption | Date |
|---|---|---|
| `2027-03-14 Literature table.jpg` | Literature table | 2027-03-14 (name) |
| `Copy of IMG_0142 (1).jpg` | 2027 Spring Assembly #2 | upload day |
| `IMG_0142.jpg` | 2027 Spring Assembly #3 | upload day |
| `IMG_0150.jpg` | 2027 Spring Assembly #4 | upload day |
| `Literature display at the Spring Assembly.jpg` | Literature display at the Spring Assembly | upload day |
| `PXL_20270314_150102.jpg` | 2027 Spring Assembly #6 | 2027-03-14 (name) |
| `setup.mp4` (video) | setup | upload day |
| `VID_20270314_101010.mp4` (video) | 2027 Spring Assembly #8 | 2027-03-14 (name) |
| `WhatsApp Image 2027-03-14 at 10.15.32 AM.jpeg` | 2027 Spring Assembly #9 | 2027-03-14 (name) |
| `PRIVATE members at the table.jpg` | **never published** | — |

("Upload day" = the "last modified" date the Drive folder shows. `Copy of IMG_0142 (1).jpg` is a second copy of
`IMG_0142.jpg`: the site shows both — delete duplicates in Drive.)

#### Dates and order

- A photo's date: the date in its name → (only with the `GOOGLE_API_KEY` secret) the moment the camera took it →
  the "last modified" date in the Drive folder (with the key: the day it was added to Drive) → the day the site first
  saw it. Camera names that contain a date (`PXL_20270314_…`, `WhatsApp Image 2027-03-14 …`, `20270314_101010`)
  use that date. A video skips the camera step (only pictures have one). (Flyers work differently: see
  [Flyers and events](flyers-and-events.md).)
- Albums are listed newest first (by their newest photo). Inside an album: newest first; photos of the same day in
  A→Z order of their original (untranslated) captions.
- Old pictures named with an old date (last year's assembly) get no "New" badge and usually do not reach What's New;
  the digest still counts them in the month they were added (see the table in [§4.1](#41-name-a-file-so-its-title-and-date-come-out-right)).

#### Videos

A video sits in its album with a play mark and is counted as a video ("12 photos · 2 videos"). Tapping it plays it
with Drive's own player inside the slideshow window. Short clips work best. Right after an upload Drive may need a
while before its player works. Videos are never grouped in What's New — each one is its own entry.

#### Magazine covers

The front covers of Grapevine and La Viña live in two folders of their own inside `photos/`, one folder per year:

| Magazine | Where | File name | The number is |
|---|---|---|---|
| Grapevine (monthly) | `photos/AAGrapevine_covers/2027/` | `GV_2027-01_January.jpg` | the month, 01–12 |
| La Viña (every two months) | `photos/AALavina_covers/2027/` | `LaVina_2027-01_Enero-Febrero.jpg` | the issue: 01 = January–February, 02 = March–April, 03 = May–June, 04 = July–August, 05 = September–October, 06 = November–December |

- **The name decides.** `GV`, `Grapevine`, `LaVina`, `La_Vina` or `LV`, then the year, then the number, separated by
  `_`, `-` or a space, any capitalization; the month words after it are optional (if they disagree with a valid
  number, the number wins; a La Viña number 07–12 is read by its two month words, else as a month:
  `LaVina_2027-11` = issue 06 — the update's log counts each such correction); `.jpg`, `.jpeg`, `.png`, `.webp`,
  `.gif` and `.heic` all work. In a covers folder any name works: one that does not match is still that magazine's
  cover of the year folder it sits in, captioned by its file name, and a year in the name that is not its year
  folder's wins (counted too). Elsewhere inside `photos/` a picture is a cover only when its name is a cover's name
  and nothing else — at most month words after the number (`GV_2027-01_January.jpg`, `GV 2027-01.jpg`); a day or
  other words after it (`GV_2026-11-28_workshop.jpg`, `LV 2026-12-12 Fort Worth taller.jpg`) keep it a photo of
  its album.
- **Its date is its issue** (`GV_2026-11` → November 1, 2026; La Viña's issue 06 → November 1), never the day it was
  uploaded — Drive's folder view shows "12/31/79" for these files, which the site ignores.
- **Picked up at the next update**, like every Drive file: a new cover, a new year folder, nothing else to do. Delete
  or rename one in Drive and the site follows at the next update.
- **New issues are noticed for you** (since round 49, December 2026). The update only reads Drive, so a new issue's
  cover gets here only when a person saves it. After every *Website update* run the site compares the issues the
  magazines have put online (their current-issue pages and archives, from 12 months back to 4 months ahead) with
  the covers in these folders — for a magazine that has at least one cover here. When an issue has been online for
  a day (its editor's letter, the page that shows the cover, first seen 24 hours ago) and its cover is not here,
  the GitHub issue **"A magazine cover is missing"** opens: **Save it as** the exact name (`GV_2027-01_January.jpg`,
  `LaVina_2027-01_Enero-Febrero.jpg` — the names `drive.py` reads back as that issue), **In this Drive folder** the
  year folder, linked ("create a folder named just 2027 there first" when that year has no cover yet), and **The
  cover, full size**, the publisher's own picture (from the editor's letter, e.g. 2000 × 2857 px). Only a run that
  read the whole Drive folder can say a cover is missing, so a Drive hiccup never opens it. Save the picture, and
  the next update that reads Drive finds it, shows it here and closes the issue by itself. The same issue says
  when the website could not read the newest cover for `/read/` itself — nothing to do in Drive then
  ([Automation and troubleshooting §8.6](automation-and-troubleshooting.md#86-a-magazine-cover-is-missing)). The
  run summary says the same under **Magazine covers**.
- **On `/photos/`**: the album index ends with two cards, "Grapevine covers · 131 covers · 2015–2026" and La Viña's,
  each with its 3 newest covers; then, after the committee's albums and "Protecting anonymity", the section
  **Magazine covers** (`#covers`): one block per magazine and year — newest year first, Grapevine before La Viña —
  with every cover of that year as a portrait tile, the newest issue first, its issue under it ("November 2026", La
  Viña "November–December 2026"; "Noviembre 2026" / "Noviembre–Diciembre 2026" in Spanish); a tap opens the
  slideshow ("Grapevine — November 2026", "Grapevine · 2026 · © The AA Grapevine, Inc."). At first only the two
  newest years show (both magazines' blocks), with **Show earlier years (2015–2024)** under them for the rest (the
  years come from the covers there are). The filter: **Magazine** chips (All · Grapevine · La Viña), **Decade** chips
  (All · 2020s … 1940s; Spanish "Años 2020"), and two lists, **Year** (All years · 2026 … 1949) and **Month** (All
  months · January … December) — a year straight away, a month alone (every April: the Serenity Prayer covers) or
  a year and a month. Each choice shows how many covers it would give with the others (a decade with none hides; a
  year or month with none is greyed out); choosing a year presses its decade, another decade lets the year go, All
  years keeps the decade; when another magazine leaves no covers, the year goes first, then the decade, then the
  month. A month hides the other months' covers and shows the rest as **one grid**, each with its issue under it
  ("April 1966", La Viña "March–April 2019" counts in both of its months). A filter shows every block it matches,
  and **Clear filters** goes back to the two newest years — or to all of them, once the visitor asked for them. The
  filter is in the address, so a filtered view can be shared: `/photos/?mag=lv&year=2019`,
  `/photos/?decade=1960&month=4` (a year says its decade). Links:
  `#covers` (the section), `#covers-gv` / `#covers-lv` (a magazine), `#covers-gv-2019` (one year of it); a link that
  sets the filter (and a search result) opens on the filter — the pressed chips and **Clear filters** in view, the
  block right under them. Each block's head has **Full screen**, **Share** and ↑ back to the filter. Without
  JavaScript the filter, Show earlier years and the Full screen / Share buttons are not there and every block shows.
- The hero counts them apart ("1 album · 2 photos · 192 magazine covers") and says, under those numbers, whose they
  are: "Grapevine and La Viña material, including magazine covers and other graphics: Copyright © The AA Grapevine,
  Inc. Reprinted with permission. All rights reserved. A.A.W.S. graphics are used with permission of A.A. World
  Services, Inc." (Spanish: "Material de Grapevine y La Viña, incluidas las portadas de revistas y otras imágenes:
  Copyright © The AA Grapevine, Inc. Reimpreso con permiso. …" — the footer's own wording, without the books and the
  excerpts), in both languages, on every build. The committee holds AA Grapevine's written permission for these
  covers and pictures (the owner confirmed it on November 28, 2026; it is on file with the committee).
- **Never listed one by one**: the back catalogue never gets a "New" badge; only a genuinely new issue (its issue
  within about two months of the day the site first saw it) does. What's New has one entry per magazine for each
  day covers are added, whatever their issues — "3 Grapevine covers added" (one cover: "1 Grapevine cover added
  (November 2026)", an old issue too: "1 Grapevine cover added (March 2019)") —, linking to `/photos/?mag=gv#covers`;
  the monthly digest has one row per magazine ("Grapevine covers: 3 added") and counts them in its opening line
  ("… 192 magazine covers …").
- **Search**: one entry per magazine and year ("Grapevine covers 2019" / "Portadas de Grapevine 2019"), found by any
  issue in English or Spanish ("March 2019", "Marzo 2019", "Mayo–Junio 2019"), opening that block with the filter set.
- **At the booth display** (`/about/#booth`): 20 covers of each magazine a day (another 20 the next day), shown
  whole, one picture of the Photos page every 8 slides, each with its issue ("Grapevine — March 2026") and the
  hero's copyright line quoted above, word for word; its QR code opens `/photos/#covers-gv` or `#covers-lv` (see
  "Elsewhere" below).
- **The `_index.csv` lists** in the two covers folders are your own checklists: the site never downloads, copies or
  shows them (spreadsheets are never published). The Drive folder itself is "Anyone with the link", so someone with
  that link can open them there.
- Titles and album names are written by rule in both languages ("Grapevine covers 2026" / "Portadas de Grapevine
  2026"), never machine-translated.

Code: the cover reader in [drive.py](../scripts/sync/drive.py) (`extra.cover`, [DATA_SCHEMA](../docs/DATA_SCHEMA.md));
"The magazine covers on /photos/" in [committee.js](../eleventy/filters/committee.js) (`coverOf()`,
`coverIssueLabel()`, `photoAlbums()`, `coverShelf()`); the `cmCovers` filter component in
[src/assets/js/committee.js](../src/assets/js/committee.js); [photos.njk](../src/pages/photos.njk); the cover
entries of the search index in [library.js](../eleventy/filters/library.js).

#### On the `/photos/` page

- An album index: a mosaic of up to three pictures per album, "N photos" (and "N videos"), the newest month, and a
  "New" badge when the album has a new photo; then the two magazine cover collections (above).
- Then each album: heading with "Panel 77 (2027–2028) · March 2027", buttons **Full screen** (slideshow),
  **Share** (the album's own link) — both only with JavaScript — and back to the albums. From 5 photos the first one
  is shown big and, when rows would be cut, a **Show all N** button appears. Tap a photo for the full-screen
  slideshow, with its caption and "album · date".
- Links: `/photos/#album-2027-spring-assembly` always works; the short `/photos/#2027-spring-assembly` is the one
  What's New uses. The panel's own album is `/photos/#album-panel-77-2027-2028`.
- After the albums, "Protecting anonymity" (what is fine to share, what never is), then the **Magazine covers**
  section (above), and last the closed box "For committee members · How to add photos" (`/photos/#share-photos`) —
  its fourth step says where the covers go and how to name them — with **Open Drive folder** (the current panel
  folder) and **Ask for upload access** (an e-mail to grapevine@neta65.org).
- No photos yet: the card "Our photo albums are ready for the new panel", and in the members' box the line "We
  checked the committee's Google Drive on &lt;date&gt; — nothing here yet."

#### Elsewhere

| Place | What a photo does there |
|---|---|
| What's New + RSS | **2 or more pictures of the same album with the same day** become ONE entry: "4 new photos in 2027 Spring Assembly" (Spanish: "4 fotos nuevas en …" with the album's Spanish name), type "Photo album", linking to `/photos/#2027-spring-assembly`. A single picture, and every video, is its own entry linking to the Drive file. The day is the photo's date, so pictures dated by their names group by that day: one upload can make two entries. |
| Search | one entry per album, type "Photo album", "N photos · Panel 77 (2027–2028)" → `/photos/#album-…`; single photos are not searchable |
| Digest (`/digest/` and the e-mail) | one row per album and month — "Photos: 2027 Spring Assembly", "5 new photos" (photos and videos counted together; the e-mail shows a "Photos" label and the album name) — in the month the photos were added; the page links to the album, the e-mail to `/photos/` |
| Committee sub-nav | never: the Photos tab is its name only (no counts on the tabs since November 2026) |
| Magazine covers | not grouped per album anywhere: What's New and the digest name them per magazine, search per magazine and year, the booth display a day's share — see "Magazine covers" above |
| Booth display (`/about/#booth`) | every picture of every album but "To Organize" (and the folders inside it) can play as a slide (never a video), in five groups that take turns: the committee's albums (filling the screen, the album's name as caption, no credit — but the copyright line on a picture whose own name says GV, Grapevine, LV, La Viña, cover(s) or portada(s) as a whole word, or holds, anywhere in it, an issue written the archive's way, `1965-10-00`; never for the album's name alone), Grapevine's covers, La Viña's covers, other countries' AA magazines ("International-Equivalent") and old Grapevine pages ("Historical Archive") — these four shown whole. A day's show holds 20 pictures of each group (a different 20 every day, so every picture comes round) and shows one every 8 slides. The covers and the archive's pages carry the hero's copyright line, word for word; the other countries' covers "Cover of an AA magazine from another country. © its publisher." The QR code opens the album (`/photos/#album-…`) or the magazine's covers. Online only: the pictures come from Google, the booth's offline copy never keeps them. Each booth can switch a group off (Settings → Show → From the Photos page) or change the 8 (Settings → Timing & sound); the albums and the numbers are under `booth:` → `photos:` and `defaults: photo_every` in [config/site.yml](../config/site.yml) ([Settings §3.14](settings.md#314-booth--the-booth-display), [Booth display](booth.md)) |
| Documents page | never (an album photo; a picture in a document folder is a card there instead) |

Code: `plan_whatsnew()`, `album_slug()` and `finish_group()` in [build_data.py](../scripts/sync/build_data.py);
the "albums" part of the search index in
[library.js](../eleventy/filters/library.js); `monthNews()` in [community.js](../eleventy/filters/community.js) and
its twin `album_key()` / `is_album_media()` in [send_digest.py](../scripts/notify/send_digest.py).

### 4.8 Any other folder name ("other")

A first folder whose name has none of the category words — the booth words (`booth`, `mesa`, `display`, `stand` …)
count as category words too, see the table in [§3](#3-the-folders-at-a-glance) — is filed as **other**. What
happens to its files:

- **Documents and slides** → a type of the Documents page **named exactly like the folder** (the same on the
  Spanish page), after the built-in types in the Type filter, A→Z, before "Other". Its address is
  `?cat=folder-<name>` with the name in lower case, accents dropped and spaces turned into dashes:
  `/documents/?cat=folder-archive`, `/documents/?cat=folder-la-vina`. Files in its sub-folders go in the same type.
- **Pictures and videos** → one `/photos/` album named after the folder, with all its sub-folders merged in; the
  name is not translated there.
- **Google Forms** → the type Forms & sign-ups.
- What's New, search: like any committee file; the digest e-mail labels the row "Files" / "Archivos".
- Spreadsheets and CSV files: never.

> **Note:** until round 41 the Portfolio gave such a folder a tab of its own and the Library filed its files as
> "Other"; on the Documents page the folder's name is the type, everywhere (code: `driveType()` in
> [library.js](../eleventy/filters/library.js)).

Checked examples:

| File | Documents page | Photos |
|---|---|---|
| `Archive/2025 Panel 75 summary.pdf` | type "Archive": "2025 Panel 75 summary" | — |
| `Archive/2025/Summary.docx` | type "Archive": "Summary" | — |
| `Archive/IMG_0001.jpg` (with `clip.mp4` and `Old flyer.png` beside it) | — | album "Archive": "Archive #2" |
| `Archive/2025/IMG_0002.jpg` | — | album "Archive": "2025 #1" (the caption uses its own folder) |
| `Archive/clip.mp4` | — | album "Archive" (a video) |
| `Archive/Volunteer form` (Google Form) | type Forms & sign-ups | — |
| `Archive/talk.mp3` | type "Archive" (a Document card; opens in Drive's viewer) | — |
| `Handouts/Ways to carry the message.pdf` | type "Handouts" | — |
| `La Viña/Recursos para RLV.pdf` | type "La Viña": "Recursos para RLV", Spanish | — |
| `Agendas/2027-02-17 Agenda.pdf` | type "Agendas": "Agenda", February 17, 2027 | — |

> **Note:** keep pictures one level deep in an unknown folder. What's New names a group after the sub-folder
> ("4 new photos in Archive / 2025", link `#archive-2025`), but `/photos/` has only one album "Archive", and only
> one short link per album — so one of the two links lands at the top of the page.

### 4.9 Files sitting directly in the panel folder

A file dropped straight into 2027-2028_Panel77_GVLV (not in a sub-folder) is filed by its type:

| File | Goes to |
|---|---|
| a picture or video (`Panel photo.jpg`, `IMG_9999.jpg`) | the panel's own album "Panel 77 (2027–2028) — photos"; camera names become "Photo #n" / "Video #n" |
| a Google Form (`Quick poll`) | the type Forms & sign-ups |
| slides (`Committee deck`, a Google Slides file) | the type Presentations |
| anything else (`2027-03-14 Spring Assembly.pdf`, a Google Doc …) | the type **"Other" / "Otros"** (`/documents/?cat=other`, the same on Spanish pages) |

It works, but a folder is clearer for everyone.

### 4.10 What each file type becomes in these folders

The full table for every folder is in [File types](file-types.md); this is the part that matters here (code:
`kind_for()` in [drive.py](../scripts/sync/drive.py); `isDocItem()` and `isPhotoItem()` in
[committee.js](../eleventy/filters/committee.js); `libraryDocs()`, `driveType()` and `fileFormat()` in
[library.js](../eleventy/filters/library.js)).

| File | In `reports`, `notes`, `slides`, `workshops`, `forms` | In an unknown folder | In `photos` |
|---|---|---|---|
| PDF, Word, Google Doc, `.txt`, `.md`, `.rtf`, `.odt`, `.zip`, audio (`.mp3`, `.m4a`, `.wav`), Google Drawing | "Document" card on the Documents page, of that folder's type; search | the type of the folder; search | not on the Documents page or Photos |
| PowerPoint, Google Slides, Keynote, `.odp` | "Slides" card, of that folder's type; search | the type of the folder; search | not on the Documents page or Photos |
| Picture | "Image" card on the Documents page; not in the search (a flyer: found as a flyer) | album named after the folder | album photo |
| Video | "Video" card on the Documents page; not in the search | album named after the folder | album video |
| Google Form | "Form" card with **Sign up**, type Forms & sign-ups; search; while open | type Forms & sign-ups; search; while open | not on the Documents page or Photos |
| Spreadsheets (`.xlsx`, `.xls`, `.ods`, `.csv`, `.tsv`, Google Sheets), Apps Script, Google Sites | never published | never published | never published |
| Any file or folder whose name contains PRIVATE, PRIVADO, (Responses), (Respuestas) or "wrong size" | never published | never published | never published |

"Not on the Documents page or Photos" still means: What's New, the RSS feed and the digest list it.

A Drive **shortcut** is filed under the folder the shortcut sits in and opens the file it points to (the original
must be shared publicly too).

> **Note:** without the optional `GOOGLE_API_KEY` secret (the case today), the public folder view only says
> "shortcut", so the site takes the file type from the **shortcut's name**: `Handout.pdf` → a document,
> `Deck.pptx` → slides. A shortcut to a Google Doc, Google Slides file or Google Form has no extension in its name
> and shows as a plain **Document** card — a form then gets no **Sign up** button and no open/closed check. Put
> Google Forms and Google Slides in the folder itself rather than as shortcuts. With the API key the site learns
> the real file type, so a shortcut works like the file it points to. (Code: `_resolve_shortcut()` and
> `ApiLister._entry()` in [drive_listing.py](../scripts/sync/drive_listing.py).)

### 4.11 `77gsc/` — one General Service Conference's documents

New in December 2026 (round 46). AA's General Service Conference meets once a year (the 1st in 1951, the 77th in
2027). Keep the public documents of one Conference — its preliminary agenda, the status grid of its proposed
agenda items (PAI), the final agenda — in a folder of its own **with the Conference's number in its name**:

| Folder name | Becomes |
|---|---|
| `77gsc`, `77 GSC`, `77th GSC`, `GSC 77`, `gsc77`, `77th General Service Conference` | the type **77th General Service Conference** / **77.ª Conferencia de Servicios Generales** (`/documents/?cat=gsc-77`) |
| `77.ª Conferencia de Servicios Generales`, `77csg`, `CSG 77` | the same (a Spanish folder word also tells the site that the titles inside are probably Spanish) |
| `GSC 2027`, `2027 GSC` | the same: the Conference that meets that year (2027 − 1950 = 77) |
| `78gsc` (next year) | a second type, **78th General Service Conference** (`?cat=gsc-78`), listed before the 77th |
| `GSC`, `General Service Conference`, `CSG`, `GSC 2027-2028` | the type **General Service Conference** (`?cat=gsc`): no number (two years are no one Conference) |
| `GSC reports`, `CSG fotos` | a Conference folder too: its word comes first ([§3](#3-the-folders-at-a-glance)) |
| `Reports from the GSC`, `Notas de la CSG` | reports, notes: their word comes first |

What the site does with its files (code: `CATEGORY_SYNONYMS["gsc"]`, `category_for()` and `gsc_number()` in
[drive.py](../scripts/sync/drive.py) — the number is the file's `extra.gsc`; the type's words in
[eleventy/conference.js](../eleventy/conference.js)):

- **Documents page:** the Type filter "77th General Service Conference (2)" — after the committee's own types, the
  newest Conference first; each card's type badge says **77th GSC** (screen readers hear the whole name); the quick
  collection **77th GSC** (a screen reader hears "77th GSC" and the whole name: a button keeps the words it shows in its
  name, for voice control) — "Agenda & documents of AA's yearly General Service Conference" — for
  the newest Conference that has files, one tap (`/documents/?col=gsc`), shown only while there are some. Older links
  work too: `?cat=77gsc` and `?cat=folder-77gsc` (what the site called such a folder before it knew the Conference)
  open `?cat=gsc-77`; `?cat=gsc` shows every Conference's files.
- **Search:** the site search and the Documents page's own find the files by "GSC", "CSG", "conference",
  "conferencia", "General Service Conference" (and their titles), on both language pages — among the first results:
  the site search's entry carries the Conference's names in both languages as search words.
- **What's New:** labelled "77th GSC" / "77.ª CSG" (screen readers hear the whole name). **Digest e-mail:** the row
  label "77th GSC" / "77.ª CSG".
- Pictures and videos in this folder are Documents-page cards (as in `reports`), never a `/photos/` album.

> **Note:** only documents the General Service Office publishes for everyone belong here. The Conference's
> background material is confidential to the delegates — never upload it: everything in the panel folder is public,
> on the site and through the Drive link.

---

## 5. What happens next

A Drive upload is not a change to the GitHub repository, so nothing starts by itself. The site reads the Drive
folder in **every** run of the GitHub workflow **Website update** — quick runs and the full daily run alike:

| Run | When | Your file is live |
|---|---|---|
| Morning refresh | every morning, started by the "Morning check", so the new day is on the site by 5:30 AM Central | about 3 minutes after it starts |
| Nightly full update | GitHub's schedule. It is set 4 hours early on purpose, because GitHub starts it hours late (lately about 9:30 AM–1:30 PM Central) | when the run ends — usually 12 to 25 minutes (it also searches the magazines' sites for PDFs; at the very most a little over 2 hours) |
| Midday refresh (quick) | GitHub's schedule, lately about 1–6 PM Central | a few minutes |
| Evening refresh (quick) | GitHub's schedule, lately about 6–11 PM Central | a few minutes |
| After any edit pushed to `main` (settings, content, code, tests, translation fixes — not documentation) | right away (a quick refresh; it tests a change of the code first) | about 3 minutes (about 5 for a change of the code) |
| By hand | GitHub → **Actions** → **Website update** → **Run workflow** → tick **skip_crawl** → green **Run workflow** | a few minutes |

So without doing anything, a file uploaded in the morning is normally on the site after the midday refresh, one
uploaded in the afternoon after the evening refresh, and one uploaded at night the next morning. The **MKP715** login
(write access) can start the run by hand. Repository settings and secrets — for example adding the optional
`GOOGLE_API_KEY` — need the **NETA65** (admin) account. More: [Automation and troubleshooting](automation-and-troubleshooting.md).

What the run does with your files:

1. `scripts/sync/drive.py` lists A65_GV and its panel folder(s) with every sub-folder, files every item, checks
   each Google Form, and writes `data/raw/drive.json`.
2. `scripts/sync/build_data.py` builds the site data: `data/site/drive.json` (Documents, Photos, search, digest),
   `whatsnew.json` (What's New, RSS) and `status.json`; it translates new titles (not the photos' and albums' own
   names: those stay as written, since round 39).
3. The data is committed ("chore(data): … content sync …"), the site is built and published on GitHub Pages.

Good to know:

- Pictures are **not** copied into the repository. Thumbnails and full-size pictures load straight from Google
  (`lh3.googleusercontent.com`) when someone opens the page, and videos play from Drive — so photos need an internet
  connection (the site's offline copy does not keep them).
- **Deleting** a file in Drive removes it from the site at the next run (as long as its folder could be read).
  **Renaming** or **moving** keeps the day it was added; the title and the type follow the new name and folder.
  Adding PRIVATE to the name takes it off at the next run.
- New titles that could not be translated in this run are counted in the run summary's **Translations** line as
  "… waiting for the next run" (when none at all could be translated, a "Translation is not working" warning
  appears too). They stay in their original language until a later run translates them.

---

## 6. Where it shows on the website

| Place | English · Spanish | Documents, slides and forms | Album photos and videos |
|---|---|---|---|
| Documents (the Portfolio until round 41) | `/documents/` · `/es/documents/` | a card of the folder's type (`?cat=reports`, `?cat=notes`, `?cat=slides`, `?cat=workshops`, `?cat=forms`, a General Service Conference's `?cat=gsc-77`, `?cat=folder-<name>`), source "NETA 65 committee" (`?src=neta`), beside the official documents: title in the page language, date ("Added …" when the name has none), a **New** badge on recent ones, **Preview** / **Open** / **Download** (a form: **Sign up**); reports and notes also in the collection **Committee reports** (`/documents/?col=reports`), the newest General Service Conference's files in the collection **77th GSC** (`/documents/?col=gsc`); the file size shows only with the `GOOGLE_API_KEY` secret | — |
| Photos | `/photos/` · `/es/photos/` | — | albums (`#album-<name>`), slideshow, Share; the magazine covers (`#covers`) |
| What's New | `/whats-new/` · `/es/whats-new/` | one entry per file at its date, badge "NETA 65", "Panel 77 (2027–2028)"; the link opens the Drive file; the list keeps the newest 150 entries | 2+ pictures of one album and day → one "Photo album" entry linking to the album; single pictures and videos one by one |
| RSS feed | `/feed.xml` · `/es/feed.xml` | the newest 100 entries of What's New | same |
| Search | `/search/` · `/es/search/` | the Documents page's documents, slides and open forms (not its pictures and videos, flyers excepted); they open the Drive file | one entry per album |
| Monthly digest | `/digest/` · `/es/digest/`, and the e-mail when it is switched on | "Committee uploads" / "Archivos del comité": files added last month, 5 rows, then "+ N more" → `/documents/?src=neta`. The page shows "NETA 65" and the file's date; the e-mail labels each row by folder: Reports, Notes, Slides, Workshops, Forms, "77th GSC" (a General Service Conference's), Files (unknown folders) | one row per album: "Photos: &lt;album&gt;", "N new photos" |
| Committee sub-nav (under the hero of Meetings, Events, Documents, Photos, Bulletin, Games, Tracker) | — | — (no counts on the tabs since November 2026) | — (no counts on the tabs since November 2026) |
| Booth display | `/about/#booth` · `/es/about/#booth` | — | the pictures of every album but "To Organize", and the covers: a day's share as slides, one every 8 slides, online only ([§4.7, Elsewhere](#elsewhere)) |
| Status | `/status/` · `/es/status/` | row "Google Drive (committee uploads)": state, number of items, last good check | same |

Magazine covers: see §4.7, "Magazine covers" (never on Home; What's New and the digest once per magazine; search per
magazine and year; the booth display a day's share, with the copyright line).

**Pages that link one particular file by its name.** They pick a committee Drive file (or a type of the Documents
page) by a rule. Rename the file so the rule no longer matches, and the link quietly disappears (most of them use `driveMatch()`
in [committee.js](../eleventy/filters/committee.js): the newest matching file wins):

| Page | Link | The rule | Set in |
|---|---|---|---|
| Meetings `/meetings/` | "Agendas and past reports on the Documents page" | the committee's reports and meeting notes (`/documents/?col=reports`) when there are any, else all the committee's files (`/documents/?src=neta`) | [meetings.njk](../src/pages/meetings.njk) |
| Monthly toolkit `/monthly/` | "Full editorial calendar" | title or file name contains "editorial calendar" or "calendario editorial" | [monthly.njk](../src/pages/monthly.njk) |
| Shop `/shop/` (price-change notice) | "Read AA Grapevine's notice" | matches `price_changes[].doc_match` | [config/site.yml](../config/site.yml) |
| GVR / RLV 101 `/orientation/` and the Documents page | "PowerPoint copy", "Present on the web" | the title equals a deck's `drive_title` | [config/presentations/](../config/presentations/README.md) |
| Meetings (La Viña's weekly meeting), Share your story, recurring events | flyers | see [Flyers and events](flyers-and-events.md) | |

The **Documents page itself** also has: a search box and filters — Source, Document type, Format, Language, Year,
Panel (with two panels or more) and **Only new** — each with its count, quick collections, and the choices kept in
the address (`/documents/?src=neta&cat=reports` …: a filtered list can be shared); a small card on the right of the
header on wide screens ("Flyers to share" — the committee's pinned flyers first, up to 4: `config/site.yml` `drive:
pinned_flyers`, since November 2026 the 2027 Guest Speaker Series, Our online meetings, Grapevine Meeting and
Committee Meeting flyers, in that order — or "Latest upload" when there are no flyers); the same pinned flyers come
first, with a **Pinned** badge, whenever the list shows flyers only (`/documents/?cat=flyer`, newest first, no
search); and, closed, "For committee members · How to add documents" (`/documents/#how-docs`) with the folder list,
**Open Drive folder** (the current panel folder, never the A65_GV root) and **Ask for upload access**
(grapevine@neta65.org). With two panel folders live (say Panel 77 and Panel 79), the Panel filter appears and each
card names its panel. The old addresses still work: `/portfolio/` and `/library/` (and `/es/…`) forward to the
Documents page with their `?…` and (with JavaScript on) `#…` parts, and the Portfolio's `#docs-reports`, `#docs-flyers`
… anchors land on that type (`?cat=reports`, `?cat=flyer` …).

---

## 7. Going further: change the code

Edit files on GitHub (or on your PC and push). The MKP715 login can commit to the repository; repository settings
and secrets need the NETA65 (admin) account. A push to `main` starts a quick update, so a change is live in a few
minutes — if the build fails, the old site stays up and the error is in the run log. Line numbers change all the
time, so this guide gives names to search for instead.

### 7.1 Accept another folder name for a category (e.g. "Agendas" → notes)

File: [scripts/sync/drive.py](../scripts/sync/drive.py), the dictionary `CATEGORY_SYNONYMS` (search
`"notes": ["note"`). Add the word in lower case, without accents (the matcher removes accents and capitals first):

```python
    "notes": ["note", "notes", "nota", "notas", "minutes", "minuta", "minutas", "acta", "actas",
              "agenda", "agendas"],
```

Check it on your PC (read-only):

```powershell
python -c "from scripts.sync.drive import category_for; print(category_for('Agendas'))"
```

Before the change this prints `None` (an unknown folder, its own type); after it, `notes`. At the next update the
files of an `Agendas` folder move into the type Meeting notes. If the new word is Spanish only, add it to
`_SPANISH_HINTS` too (titles in that folder are then read as Spanish first). Tell the members: the folder list text
is `committee.docs.folders_note` in [src/_i18n/committee.json](../src/_i18n/committee.json) (both `en` and `es`), and
README §2.

### 7.2 Never publish files with a certain word (no code)

File: [config/site.yml](../config/site.yml), `drive:` → `exclude_name_contains`:

```yaml
  exclude_name_contains: ["(Responses)", "(Respuestas)", "PRIVATE", "PRIVADO", "wrong size", "DRAFT", "BORRADOR"]
```

Checked: `2027-02-17 Committee report DRAFT.docx` and `Informe (borrador).pdf` are left out — and so is
`Drafting your GV report.pdf`, because the test is a plain substring with capitals ignored. A folder whose name
matches is skipped with everything in it. The files stay visible in Drive to anyone with the link. Built-in rules
that you cannot switch off live in `_ALWAYS_EXCLUDE_MIME` and `_ALWAYS_EXCLUDE_NAME` in drive.py. More:
[Settings](settings.md).

### 7.3 Change the order of the committee's types on the Documents page

File: [eleventy/filters/library.js](../eleventy/filters/library.js), `export const CATEGORIES`. The Type filter
lists the types in this order (the crawled documents' types first, then the committee's: reports, notes, slides,
workshops, forms); folders of your own follow, A→Z, and "Other" is always last. To show Meeting notes before the
reports, swap their two pairs:

```js
  ["notes", "notepad-text"], ["reports", "file-chart-column"], ["slides", "presentation"],
```

The list itself is never grouped by type: it is sorted by the visitor's choice (newest first by default).

The small card at the right of the Documents header shows "Flyers to share" while there are flyers, else "Latest
upload" (filter `cmDocTeaser` → `docTeaser` in [committee.js](../eleventy/filters/committee.js), which still reads
`DOC_TABS` there). "Flyers to share" shows the pinned flyers first (`drive: pinned_flyers` in `config/site.yml`, in
that order), then the newest others: as many files as there are patterns, 2 to 4 (1 file: a large picture; 2: two
tiles; 3 or 4: compact rows, so the header keeps its 30rem height); without patterns the 2 newest. The list filtered
to flyers (`?cat=flyer`) shows the same pinned flyers first, with the **Pinned** badge (the card's `pin` field).

### 7.4 Rename a type, the members' folder list or the hero card's words

The type names on the Documents page (its Type filter, the cards, the search) are `library.cat.<folder>` in
[src/_i18n/library.json](../src/_i18n/library.json), for example

```json
"library.cat.notes": { "en": "Meeting notes", "es": "Notas de reunión" },
```

In [src/_i18n/committee.json](../src/_i18n/committee.json): the hero card's names `committee.docs.cat.<folder>`,
the members' box list `committee.docs.goes_<folder>` and `committee.docs.folders_note`; the Photos page strings
start with `committee.photos.` (e.g. `committee.photos.panel_album` = "{panel} — photos"). The e-mail's row labels are
`DRIVE_CATEGORIES` in [send_digest.py](../scripts/notify/send_digest.py). Keep both languages filled and the same
`{placeholders}`: `tests/test_i18n_keys.py` checks it, and the build on GitHub stops on a missing key. Details:
[Translations](translations.md).

### 7.5 Number more camera names (e.g. Pixel motion photos)

File: [scripts/sync/drive.py](../scripts/sync/drive.py), the set `_GENERIC_WORDS` (used by
`is_generic_media_name()`). Add `"mp"` at the end of the set:

```python
                  "inbound", "unnamed", "download", "file", "mp"}
```

Check it:

```powershell
python -c "from scripts.sync import drive as D; print(D.is_generic_media_name(D.name_date('PXL_20270314_150102123.MP')[1]))"
```

`False` before, `True` after: `PXL_20270314_150102123.MP.jpg` is then captioned "&lt;album&gt; #n" (its date stays
2027-03-14). The same test decides whether a **flyer**'s name is a phone name (no event), so also run
`tests/test_events_feeds.py`. To change the caption pattern itself, edit the `if generic:` block in `build_item()`
(`title = f"{label} #{f.seq}"`).

### 7.6 The committee's files and the home page

Since November 2026 (a UX review) the home page has no tiles of the committee's files: its *More on this site* row
links Documents (the Portfolio until round 41) and Photos, where every file and album is. (Before, "Shared by the committee" showed the 6
newest; a store offer's banners are on `/shop/#offers`, next to the offer's conditions.)

### 7.7 Add a new category with its own type on the Documents page

Example: agendas get their own type instead of joining notes.

1. [drive.py](../scripts/sync/drive.py) `CATEGORY_SYNONYMS`: add `"agendas": ["agenda", "agendas"],`.
2. [library.js](../eleventy/filters/library.js): add `"agendas"` to `DRIVE_TYPES` and `["agendas", "list-checks"]`
   (any Lucide icon name, also in the icon list near the end of [documents.njk](../src/pages/documents.njk)) to
   `CATEGORIES` where the type should be; add the key to the list in `collectionsFor()` to put agendas in the
   "Committee reports" collection. Without `DRIVE_TYPES` an `Agendas` folder stays a type of its own named after the
   folder (`?cat=folder-agendas`).
3. [src/_i18n/library.json](../src/_i18n/library.json): add `library.cat.agendas` (English and Spanish; else the
   type reads "Agendas", made from the key).
4. [committee.js](../eleventy/filters/committee.js) `DOC_TABS`: add `{ key: "agendas", icon: "list-checks" },` and
   in [src/_i18n/committee.json](../src/_i18n/committee.json) `committee.docs.cat.agendas` and
   `committee.docs.cat.agendas_desc` — the hero card's words when an agenda is the latest upload. Without them the
   build on GitHub stops.
5. E-mail digest: add `"agendas": ("Agendas", "Agendas"),` to `DRIVE_CATEGORIES` in
   [send_digest.py](../scripts/notify/send_digest.py) (else the row says "Files" / "Archivos").
6. Members' box: add the folder to the list in [documents.njk](../src/pages/documents.njk) (search
   `["reports", "informes", "file-chart-column"]`) together with a `committee.docs.goes_agendas` string.
7. Run the tests ([§7.10](#710-tests-to-run)). At the next update the files of an `Agendas` folder move to the new
   type (`/documents/?cat=agendas`).

(A category that feeds a page of its own instead of the Documents page and `/photos/` — the booth display's — is the
model in [The Drive panel folder §6.5](drive-panel-folder.md#65-a-category-with-a-page-of-its-own-the-booth-as-the-model);
the display itself is in [Booth display](booth.md).)

### 7.8 Change how albums are formed

Albums are computed in four places that must agree, or links land on the wrong spot:

- the album name: the `album = …` line in `build_item()` in [drive.py](../scripts/sync/drive.py)
  (`" / ".join(path[1:])` for sub-folders of `photos`);
- the page: `albumFolder`, `photoAlbumKey()`, `albumAnchors()` and `photoAlbums()` in
  [committee.js](../eleventy/filters/committee.js);
- What's New: `plan_whatsnew()` and `album_slug()` in [build_data.py](../scripts/sync/build_data.py) (the short link
  must equal the alias `albumAnchors()` makes);
- the e-mail digest: `album_key()` and `is_album_media()` in [send_digest.py](../scripts/notify/send_digest.py)
  (copies of `photoAlbumKey()` and `isPhotoItem()`).

Tests: `tests/test_translate.py` (`test_photo_group_links_to_its_album`) and `tests/test_digest_parity.py` (the page
and the e-mail must pick the same albums; it needs Node.js and the site's npm packages, else it is skipped).

### 7.9 Use Drive's own file description as a caption

Not possible without the `GOOGLE_API_KEY` secret: the public folder view has no descriptions. With the key, add
`description` to `API_FIELDS`, a field to `Entry` and to `ApiLister._entry()` in
[drive_listing.py](../scripts/sync/drive_listing.py), then use it in `build_item()` (for example as the item's
`summary`). Today only What's New and the RSS feed print a Drive file's summary; the Documents page's card and the
photo caption would need changes in `normalizeDoc()` ([library.js](../eleventy/filters/library.js)), the card of
[documents.njk](../src/pages/documents.njk) and `src/assets/js/library.js` (they draw it alike), and `photoAlbums()` /
[photos.njk](../src/pages/photos.njk). Adding the secret needs the NETA65 admin account.

### 7.10 Tests to run

From the repository folder, with the project's Python ([docs/OPERATIONS.md](../docs/OPERATIONS.md)):

```powershell
python -m unittest discover -s tests
```

The ones closest to this page: `tests/test_sync_pipeline.py` (Drive: private names never stored, form check,
shortcuts), `tests/test_translate.py` (photo groups, closed forms), `tests/test_events_feeds.py` (camera names),
`tests/test_portfolio.py` and `tests/test_orientation.py` (deck copies), `tests/test_r41_documents.py` (the Documents
page: which files it lists, their types and formats, the old addresses), `tests/test_i18n_keys.py` (UI words),
`tests/test_send_digest.py` and `tests/test_digest_parity.py` (the digest). To see what the sync would do with the
real Drive: `python -m scripts.sync.drive --dry-run` (prints the stats and three items instead of saving them).

---

## 8. Troubleshooting

**Where to look first**

1. The Actions run summary (GitHub → **Actions** → the newest **Website update** run): the "Content sources" table,
   row "Google Drive (committee uploads)" — OK, or **PROBLEM** with the message; "Notes" for smaller problems (for
   example "1 folder(s) could not be read — check their sharing settings"); the module table (drive: items, new).
2. `/status/` (`/es/status/`): the row "Google Drive (committee uploads)".
3. The public file `data/raw/drive.json` on GitHub: search it for your file name. Its `stats` part near the top
   (before the list of items) shows `by_category`, `albums`, `excluded_by_reason` (only reasons — never the names
   of excluded files), the counts `loose_skipped`, `unreadable_folders`, `depth_limited` and `unconfirmed_folders`
   (counts only: since October 2026 the run's log names no file or folder that is not published either — an
   unreadable folder appears by the folder above it and its Drive address), and `warnings`. `data/site/drive.json` shows the title, translations and
   `is_new` the site uses.
4. On a Documents page with no committee files, or an empty Photos page, the members' box says "We checked the committee's Google Drive on &lt;date&gt; —
   nothing here yet." or "The last check of the committee's Google Drive had a problem — the last good check was on
   &lt;date&gt;."
5. After 7 days of failures the workflow opens the issue "A content source has stopped updating".

| Symptom | Cause | Fix |
|---|---|---|
| My file is not on the site | no update has run since the upload | run Website update by hand (§5) |
| … still not there after a run | the file is outside the panel folder (A65_GV root, or an older panel) | move it into 2027-2028_Panel77_GVLV; `stats.loose_skipped` counts the loose files and `skipped_panels` lists the older panels (the names: the run's log, "outside the panel folders (not published): …") |
| … still not there | the name contains PRIVATE, PRIVADO, (Responses), (Respuestas) or "wrong size", or it is a spreadsheet / CSV | rename it, or save it as PDF; `stats.excluded_by_reason` counts it |
| … still not there | its folder could not be read | run summary Notes; the run's log ("folder … unreadable: …"); share the folder "Anyone with the link — Viewer" |
| … still not there | more than 6 folder levels below the panel folder | move it up; the run's log ("folders deeper than 6 levels (not read): …") |
| A file you deleted is still there, and `/status/` says the Drive is **On hold** | the update found far fewer files than before (or a folder looked empty) and keeps them, in case it was a Google hiccup | nothing: the first update at least 12 hours later removes it ([Automatic sources §3.17](automatic-sources.md#317-safety-nets-a-bad-day-at-a-source)) |
| It is a type named after the folder on the Documents page, not Committee reports / Meeting notes … | the folder name has no category word (`Agendas`, `Training`, `Slideshow` …) | rename the folder (`Meeting Notes and Agendas`) or add the word (§7.1) |
| The date is wrong, or the file jumped to the top | no date in the name: the "last modified" date is used, and editing changes it; or the date was not read (`17-02-2027`, `2027-01`, a year alone), or read the American way (`05-03-2027` = May 3) | start the name with `YYYY-MM-DD` |
| No "New" badge, not in What's New | the name dates it more than 14 days back | expected; the digest still counts it. Leave the date out if it should show as new |
| Two cards look exactly alike | the date was taken out of both titles | add a word (`- February`) or use `February 2027 …` |
| Photos are in "Panel 77 (2027–2028) — photos" | they sit directly in `photos/` (or in `Fotos 2027` without a sub-folder, or loose in the panel folder) | make one sub-folder per album |
| Captions read "2027 Spring Assembly #7" | camera names | rename the files to say what they show (no people's names) |
| The numbers in captions changed | a new file sorts earlier in the folder | expected; rename the files if the caption matters |
| Two albums merged | the same sub-folder name in two panels, or in `photos/` and `fotos/` | put the year in album names |
| A What's New photo entry opens the top of `/photos/` | an album name without a short link ("Albums", "Docs 2027" …), or pictures in sub-folders of an unknown folder | rename the album; keep pictures one level deep |
| A grey tile or an icon instead of the picture | the file is not public (sharing changed), Drive has not made its preview yet, or an unusual format | check the sharing; wait a day; save the picture as JPG |
| A video does not play | Drive is still processing it, or it is not public | wait; check the sharing |
| A sign-up form disappeared | it stopped accepting responses | turn "Accepting responses" back on; it returns at the next update |
| "Present on the web" or "PowerPoint copy" is gone | the deck's `drive_title:` line is missing or a comment ([4.4](#44-slides--presentations-and-the-deck-copies)), or the deck file was renamed ("v2", other capitals) | put the line back; rename the file back to the exact `drive_title`, or change `drive_title` in `config/presentations/<id>.yml` |
| "Full editorial calendar" is gone from `/monthly/` | the file name lost "editorial calendar" / "calendario editorial" | rename the file |
| A PDF in `photos/` is not on the Documents page | `photos/` is for pictures and videos only | move it to the right folder |
| A magazine cover shows its file name instead of "November 2026", or sits in the wrong year | its name does not follow the pattern (`GV_2027-01_January.jpg`, `LaVina_2027-01_Enero-Febrero.jpg`), so the site takes its magazine from the covers folder and its year from the year folder — or the year in its name is not its year folder's (the name's year wins) | rename it ("Magazine covers" in [4.7](#47-photos--photo-albums)); it moves at the next update |
| A La Viña cover is in the wrong two months | the number is the issue (01 = January–February … 06 = November–December), not the month: `LaVina_2027-03_Marzo-Abril.jpg` is read as issue 03 = May–June | rename it `LaVina_2027-02_Marzo-Abril.jpg` |
| A cover is missing from `/photos/#covers` | it is not a picture, or it sits outside `photos/AAGrapevine_covers` / `AALavina_covers` with a name that is not just a cover's (a day or other words after the number) | move it into the magazine's year folder |
| The issue **"A magazine cover is missing"** is open | a new issue has been online for a day and its cover is not in the covers folders (or the website could not read the newest cover itself) | save the picture it links under the exact name it gives, in the folder it gives (make the year's folder first when it says so); it closes itself at the next update that reads Drive ([Automation and troubleshooting §8.6](automation-and-troubleshooting.md#86-a-magazine-cover-is-missing)) |
| That issue stays open although the cover is in Drive | the file's name is not the one it gives (the issue's note counts the covers whose name cannot be read), the update that ran since did not get to that folder, or the issue also lists *The website's cover of …* (the site's own copy, which it reads from the magazine) | rename it exactly as the issue says; otherwise wait for the next update |
| An event photo shows among the magazine covers | outside the covers folders a name that is only a magazine, a year and a month (`GV_2026-11.jpg`, `GV 2026-11 November.jpg`) is read as a cover | add the day or a word after it (`GV_2026-11-28 booth.jpg`); it moves back to its album at the next update |
| Run summary note "&lt;path&gt; has N entries — add a GOOGLE_API_KEY secret (or split the folder) so none are missed" | 500+ files in one folder; the public folder view may not list them all | split the album, or ask the NETA65 admin to add the `GOOGLE_API_KEY` secret (README §10a) |
| PROBLEM "root folder unreadable … is it shared as 'Anyone with the link'?" | the sharing of A65_GV changed | share it "Anyone with the link — Viewer"; meanwhile the site keeps the last good list |
| The Spanish (or English) title is wrong | machine translation | add a line to [overrides.yml](../data/translations/overrides.yml) (below) |

**Fix a translation.** In [data/translations/overrides.yml](../data/translations/overrides.yml) the key is the
title **exactly as the site shows it** (no date, no extension):

```yaml
"Committee report - February": { es: "Informe del comité - febrero" }
"Acta de la reunión": { en: "Meeting minutes" }
"2027 Spring Assembly": { es: "Asamblea de primavera 2027" }   # an album name
```

The album line fixes `/es/photos/`, the What's New group title and the digest row (for a nested album use the full
name, e.g. `"2027 / Spring Assembly"`). Names that must never be translated (a group's name) go in
`data/translations/glossary.yml`. An override is a push, so it is applied at the quick update that follows.
More: [Translations](translations.md).

> **Note:** README §10a says that without the API key "Drive file dates come from the file name or the day the site
> first saw the file". The code uses the "last modified" date of the Drive folder view before the first-seen day.

---

## 9. Good practice and AA principles

- **Anonymity first.** Upload only pictures in which no AA member can be recognized — booths, literature, venues,
  signs (the rule printed on `/photos/`). The pictures of every album but "To Organize" also play on the booth
  display's screen at events. No full names anywhere: not on signs or name tags in a picture, not in file
  names or captions, not in minutes, reports or sign-in sheets. Use a first name and last initial, or the service
  position ("the district's GVR").
- **A file name is public.** It becomes the title on the site and is stored in the public repository
  (`data/raw/drive.json`) — even some names the site does not show are listed there (loose files and folders in
  the A65_GV root, older panel folders, and the paths of folders that could not be read or were too deep).
  Excluded files (PRIVATE, spreadsheets …) are the exception: only the reason is stored, never the name.
- **Everything in A65_GV can be opened by anyone with the link**, including the files the site hides (PRIVATE, the
  "(Responses)" sheets). Keep private drafts, contact lists and form responses out of A65_GV altogether.
- **Whose account owns the files.** Preview and Open use Drive's own viewer, and its page data can carry the
  e-mail address of the Google account that owns the file (not on screen, but readable). Upload with the
  committee's Google account, or transfer ownership of the files to it — the file ids, and so every link on the
  site, stay the same.
- **Location data.** A phone picture can carry the place it was taken inside the file, and anyone with the folder
  link can download the original. Remove the location before uploading when it matters.
- **Attraction rather than promotion.** Plain, factual titles and captions ("Literature display at the Spring
  Assembly"); no sales talk.
- **Sign-up forms:** ask only what you need; the answers are personal information.
- **Old panels can stay.** The site reads every panel folder whose number is `min_panel` (today 77) or higher
  ([Settings](settings.md)) — with two live panels, the Documents page gets a Panel filter and each card names its panel. Older panel
  folders can stay in Drive: the site skips them (only their folder names are listed in `data/raw/drive.json`).

---

## 10. See also

- [How-to guide index](README.md) · [The Drive panel folder](drive-panel-folder.md) · [File types](file-types.md)
- [Flyers and events](flyers-and-events.md) · [Bulletin](bulletin.md) · [Booth display](booth.md)
- [Presentations](presentations.md) · [Settings](settings.md) · [Translations](translations.md)
- [E-mail and alerts](email-and-alerts.md) (the monthly digest e-mail) ·
  [Automation and troubleshooting](automation-and-troubleshooting.md) · [Pages and code](pages-and-code.md)
- Code: [drive.py](../scripts/sync/drive.py) · [drive_listing.py](../scripts/sync/drive_listing.py) ·
  [build_data.py](../scripts/sync/build_data.py) · [committee.js](../eleventy/filters/committee.js) ·
  [library.js](../eleventy/filters/library.js) · [home.js](../eleventy/filters/home.js) ·
  [community.js](../eleventy/filters/community.js) · [send_digest.py](../scripts/notify/send_digest.py) ·
  [presentations.js](../eleventy/filters/presentations.js)
- Pages: [documents.njk](../src/pages/documents.njk) (and `src/assets/js/library.js`) ·
  [photos.njk](../src/pages/photos.njk) · [orientation.njk](../src/pages/orientation.njk) ·
  [index.njk](../src/pages/index.njk)
- Settings and words: [config/site.yml](../config/site.yml) (`drive:`) ·
  [config/presentations/README.md](../config/presentations/README.md) ·
  [src/_i18n/committee.json](../src/_i18n/committee.json) ·
  [data/translations/overrides.yml](../data/translations/overrides.yml) · [README.md](../README.md) §2
