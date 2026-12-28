# Presentations: the web slide decks on /orientation/

This guide is about the presentations on the GVR / RLV 101 page: the files in
[`config/presentations/`](../config/presentations/), how to edit them, and what each change does on the website.
The committee's own deck-writing guide is [`config/presentations/README.md`](../config/presentations/README.md).
Read it too. This guide repeats its rules where you need them, adds what the code really does, and shows where to
change the code.

**Contents**

1. [What this is](#1-what-this-is)
2. [Quick start: change the words on a slide](#2-quick-start-change-the-words-on-a-slide)
3. [Full reference with examples](#3-full-reference-with-examples) — the files, versions, blanks, slides, layouts,
   notes, live facts, tokens, dates, handouts, the checker, common edits, presenting, printing, presenters' own
   versions and Reset, offline use, the JSON file, the chair's paperwork
   ([Agenda & notes](#322-the-chairs-paperwork-agenda--notes))
4. [What happens after you save](#4-what-happens-after-you-save)
5. [Where it shows on the website](#5-where-it-shows-on-the-website)
6. [Going further: change the code](#6-going-further-change-the-code)
7. [Troubleshooting](#7-troubleshooting)
8. [Good practice and AA principles](#8-good-practice-and-aa-principles)
9. [See also](#9-see-also)

---

## 1. What this is

The GVR / RLV 101 page has a "Presentations" section with a card per deck: four workshops (orientation, information,
writing and recording), our two monthly meetings, the committee meeting (third Wednesday) and the Grapevine Meeting
(first Wednesday), both on Google Meet, and three shorter sessions: the welcome for Panel 77's new GVRs and RLVs, a
booth or group visit built around QR codes, and getting ready for the General Service Conference; La Viña's two
presentations in Spanish (its writing workshop and the orientation for new RLVs); the history of the two magazines;
and the chairing workshop (round 52), in English and in Spanish for La Viña. Each card is made from **one YAML text file** in `config/presentations/`. Every build turns each file into
a slide show that opens in a pop-up player, with speaker notes, a presenter view, shorter versions, four ways to
print, and facts that stay current by themselves (meeting dates, story deadlines, prices, events). Presenters can
make their own version of a deck; it stays on their own device. The committee meeting's deck also makes the
chair's monthly paperwork: the agenda e-mail, a reminder and the draft notes, from the chair's own details
(Customize → **Agenda & notes**, [3.22](#322-the-chairs-paperwork-agenda--notes)).

**Where it shows** (full addresses start with `https://neta65.github.io/aagrapevine`):

| What | English | Spanish |
|---|---|---|
| The cards | `/orientation/#presentations` | `/es/orientation/#presentations` |
| One card | `/orientation/#pres-information-workshop` | `/es/orientation/#pres-information-workshop` |
| Open a deck straight away | `/orientation/?present=information-workshop` | `/es/orientation/?present=information-workshop` |
| The file the player reads | `/orientation/presentations/information-workshop.json` (one file per deck, the same for both languages) | — |
| "Present on the web" on each PowerPoint copy | `/documents/?cat=slides` | `/es/documents/?cat=slides` |

More detail in [section 5](#5-where-it-shows-on-the-website).

**What this is not**

- The six short GVR / RLV 101 sessions on the same page (`/orientation/magazines/` …) come from
  `config/orientation.yml`. See [Settings](settings.md).
- The PowerPoint copies (`.pptx`) in the Drive folder `2027-2028_Panel77_GVLV/slides` are separate, fixed
  snapshots: the first four made on October 1, 2026 and rebuilt with the Google Meet details on November 11, 2026,
  and the Grapevine Meeting's copy being added in November 2026. Changing a YAML file never
  changes them, and changing them never changes the web decks. A card links its copy as "PowerPoint copy" through
  its `drive_title`.
- The booth display on `/about/#booth` is a different thing: a show that plays by itself at the committee's table,
  made from `content/booth/booth.csv`, the Drive booth folder and the site's live data (some of the same live facts:
  events, themes, prices, meetings). See [Booth display](booth.md).

**Language.** Each presentation is written in one language, its file's `lang`: English (`"en"`) for the committee's
workshops and meetings, Spanish (`"es"`) for La Viña's three (`taller-de-escritura`, `orientacion-rlv`,
`taller-de-coordinacion`) and the Spanish history (`historia-grapevine-la-vina`). The cards,
buttons and menus are in the page's language. A presentation in another language than the page's says so: on the
Spanish page an English one's card shows "Presentación en inglés" and the player adds "(en inglés)"; on the English
page a Spanish one's card shows "Presentation in Spanish" and the player adds "(in Spanish)". A Spanish
presentation's slides, notes, the player's own words on them and the day's facts are all Spanish
([3.23](#323-a-presentation-in-spanish)).

**Who can do it.** Editing these files needs only write access to the repository (the MKP715 login is enough).
Nothing in this guide needs the NETA65 admin account.

---

## 2. Quick start: change the words on a slide

This is the most common edit: fix a word, a sentence or a title.

1. On GitHub, open the folder `config/presentations/` and click the file of the presentation
   (the files are listed in [3.1](#31-the-files)).
2. Click the pencil icon (**Edit this file**).
3. Click inside the text and press **Ctrl+F**. Type a few words you see on the slide; the title is easiest.
4. Change the text **between the double quotes**. Do not change the slide's `id:` line, and keep the spaces at the
   start of every line exactly as they are.
5. Click **Commit changes…** → **Commit changes**. (For a bigger change, choose "Create a new branch for this commit
   and start a pull request" instead: see [4](#4-what-happens-after-you-save).)
6. Wait a few minutes. In the **Actions** tab, the run "Website update" should get a green ✓. Then open the deck,
   type the slide's number and press Enter.

**Example.** In `orientation-workshop.yml`, find `Why we are here`:

```yaml
  - id: "why-we-are-here"
    layout: "columns"
    style: "cards"
    eyebrow: "Welcome"
    title: "Why we are here"
```

Change only the title:

```yaml
    title: "Why we are here today"
```

What happens: a few minutes later, slide 5 of the GVR and RLV Orientation Workshop reads "Why we are here today",
on `/orientation/?present=orientation-workshop` and on `/es/orientation/?present=orientation-workshop` (the slide is
English on both), in every printout, and in `orientation-workshop.json`. A presenter who had edited this slide on
their own device sees "Changed since you edited it" and chooses the new version or theirs
([3.19](#319-what-presenters-can-change-on-their-own-device)). Everyone else simply sees the new title.

**Check before you save (optional, on the PC).** From the repository folder, in PowerShell:

```powershell
.venv\Scripts\python.exe tests\test_presentations.py config\presentations\orientation-workshop.yml
```

It prints `config\presentations\orientation-workshop.yml: OK`, or the number of problems and one line per problem
with the slide's number and id. If you edit on GitHub only, the same check runs by itself after you commit
([4](#4-what-happens-after-you-save)).

---

## 3. Full reference with examples

### 3.1 The files

| File | Card title (English / Spanish) | `order` | `minutes` | `tone` (card colour) | `icon` | Slides in the file / on the card | Versions |
|---|---|---|---|---|---|---|---|
| `orientation-workshop.yml` | GVR and RLV Orientation Workshop / Taller de orientación para RLV y GVR | 1 | 90 | `vine` (green) | `compass` | 61 / 59 | `full` (90), `short` (60) |
| `information-workshop.yml` | Grapevine and La Viña Information Workshop / Taller informativo de Grapevine y La Viña | 2 | 60 | `gv` (blue) | `book-open` | 55 / 50 | `full` (60), `late` (48), `visit` (20) |
| `writing-workshop.yml` | Grapevine and La Viña Writing Workshop / Taller de escritura de Grapevine y La Viña | 3 | 118 | `lv` (orange) | `pen-line` | 60 / 49 | `full` (118), `short` (87) |
| `committee-meeting.yml` | Grapevine and La Viña Monthly Committee Meeting / Reunión mensual del Comité de Grapevine y La Viña | 4 | 60 | `grape` (purple) | `users` | 41 / 21 (23 from December 17, 2026) | `full` (60: with a guest speaker), `no-speaker` (60) |
| `grapevine-meeting.yml` | Grapevine Meeting / Reunión de Grapevine | 5 | 60 | `gv` (blue) | `book-heart` | 22 / 18 | `full` (60) |
| `welcome-panel-77.yml` | Welcome to Panel 77: New GVRs and RLVs / Bienvenida al Panel 77: nuevos RLV y GVR | 6 | 30 | `vine` (green) | `hand-heart` | 25 / 22 | `full` (30), `short` (15) |
| `booth-visit.yml` | Booth or Group Visit: Scan, Read, Give, Write / Visita a la mesa o a un grupo: escanea, lee, regala, escribe | 7 | 10 | `lv` (orange) | `qr-code` | 16 / 11 | `full` (10), `short` (5) |
| `conference-prep.yml` | Getting Ready for the Conference: Grapevine and La Viña / Preparándonos para la Conferencia: La Viña y Grapevine | 8 | 45 | `grape` (purple) | `landmark` | 23 / 20 | `full` (45), `short` (30) |
| `recording-workshop.yml` | Grapevine and La Viña Recording Workshop / Taller de grabación de Grapevine y La Viña | 9 | 60 | `gv` (blue) | `mic` | 31 / 28 | `full` (60) |
| `taller-de-escritura.yml` (**Spanish**) | La Viña Writing Workshop / Taller de escritura de La Viña | 10 | 118 | `lv` (orange) | `pen-line` | 56 / 48 | `full` (118), `short` (87) |
| `orientacion-rlv.yml` (**Spanish**) | Orientation for New RLVs / Orientación para nuevos RLV | 11 | 90 | `lv` (orange) | `compass` | 61 / 59 | `full` (90), `short` (60) |
| `history-grapevine-la-vina.yml` | The History of AA Grapevine and La Viña / La historia de AA Grapevine y La Viña (en inglés) | 12 | 60 | `grape` (purple) | `history` | 53 / 50 | `full` (60), `short` (30) |
| `historia-grapevine-la-vina.yml` (**Spanish**) | The History of AA Grapevine and La Viña (in Spanish) / La historia de AA Grapevine y La Viña | 13 | 60 | `lv` (orange) | `history` | 54 / 51 | `full` (60), `short` (30) |
| `chairing-workshop.yml` | How to Chair a Grapevine or La Viña Meeting / Cómo coordinar una reunión con La Viña o Grapevine (en inglés) | 14 | 75 | `grape` (purple) | `armchair` | 72 / 56 | `full` (75), `hour` (60), `short` (30), `visit` (15) |
| `taller-de-coordinacion.yml` (**Spanish**) | How to Chair a La Viña Meeting (in Spanish) / Cómo coordinar una reunión de La Viña | 15 | 75 | `lv` (orange) | `armchair` | 73 / 57 | `full` (75), `hour` (60), `short` (30), `visit` (15) |

The number on the card ("About 90 minutes · 59 slides") counts the slides of the version the deck opens on when
nobody has chosen one — the full version for every deck but the committee meeting (below) — **on the day of the
build**: facilitator pages, slides that start switched off and slides outside their dates are not counted. That is
why the committee meeting's full version shows 23 of its 41 slides (14 pages for the chair, the AA Preamble and the
two "Tonight's topic" slides, which start off, and the 2027 price follow-up, which is in the show from January 1,
2027 only). Until midnight Central after December 16, 2026 its card says 21 instead: the deck opens on "No guest
speaker" until then (round 38: the card said 23 while the deck opened at "1 / 21"), and at that moment the page
swaps in "23 slides" by itself.

**The committee meeting (November 2026).** It is not a business meeting (the committee's decision): no minutes to
approve, no reports, no old or new business. Its first version, "With a guest speaker", is the hour from January
2027: the opening (a moment of silence, the Serenity Prayer), four "Guest speaker" slides (the welcome and the
topic's introduction, the talk of about 20 minutes from about 7:02, questions from about 7:22, the thanks: done by
7:30), then the second half until 8:00 — coming up (events) and workshop requests, special offers (the stores'
offers, both Books of the Month, the 2027 prices until December 31, 2026, Carry the Message described; from January 1
through March 31, 2027, in their place, "New prices since January 1, 2027", just before them), magazine
topics (the issues, the next ones, the deadlines), and GVR and RLV sharing (experience, not reports) — then the
Responsibility Statement at 8:00 and, after the close, "The parking lot: what's on your mind?" (informal, at the
least time a slide can have). The speaker's name, service position and topic come from `config/site.yml` →
`meeting: speakers:` (the same list as `/meetings/`) and switch at midnight after each meeting. A meeting the list
gives no speaker (November 18 and December 16, 2026: the guest speakers start on January 20, 2027) says so: "none
tonight" on the speaker's slides, "Guest speaker: none this time" on "Next meeting"; "to be announced" is only for a
speaker the list doesn't name yet (a month after its last one, or an entry the site leaves out). "No guest speaker"
is the version for those nights (on a device where no version was ever chosen, the deck opens on it by itself for
a meeting the list gives no speaker, never for one "to be announced" — until midnight Central after the meeting's
day, as the speaker's facts, so a reload after the meeting shows the same slides — and Customize → Version says it
was chosen for you; another version picked there, the first one too, stays the presenter's, and picking the one the
deck opened on by itself is "none chosen" again. A "With a guest speaker" picked on the site before this version went
live (round 38) was stored exactly like no choice at all, so on December 16, 2026 that device opens on "No
guest speaker" too: a chair who still wants the guest speaker's slides picks "With a guest speaker" once more, and
it is kept from then on): the chair introduces a topic and the members share on it until
7:30 (the slides
`topic-of-the-month` and `topic-sharing`, which start off and are in its `only` list), then the same second half;
its welcome and prayer get a minute each (`version_minutes`), its welcome and agenda their own words
(`version_fields`). The AA Preamble's slide stays, switched off and in no version (`starts_off`, `optional`), for a
night the committee asks for it. The Google Meet chat message is a page for the chair (`chat-message`, in Customize →
Prepare). The ids of the slides that kept their role stayed the same; the business slides and their blanks were
deleted (a chair's device that still keeps those blanks never shows them).

**The Grapevine Meeting** (first Wednesday, 7–8 PM Central, from January 6, 2027) is an English-language AA meeting,
in the order of the committee's draft script (November 2026), about 58 minutes: the welcome and housekeeping (muted,
Raise hand, mind what's behind your camera, no photos or recordings), a moment of silence and the Serenity Prayer, the
AA Grapevine Statement of Purpose in place of the Preamble, a welcome from across Area 65 (a first name and the city,
district or home group), a story and its discussion topic from AA Grapevine, which the meeting listens to (Grapevine's
own audio, or a member reading aloud from their own copy: the chair chooses each month, and the notes cover both),
a member who starts the sharing, open sharing on that topic (3 to 5 minutes each) until about 7:50, "Instead of a
basket: supporting AA Grapevine" (the meeting has no expenses; AA Grapevine, Inc. takes no contributions: members support it by subscribing, giving gift
subscriptions, buying its books and writing for it; Carry the Message described, never sold, and cash handed to us
at our table goes to Carry the Message gift subscriptions), the announcements (and any from the floor), "Before we
close" ("Have a story? Send it to AA Grapevine or La Viña", with the committee's /contribute/ page; Tradition Twelve
said word for word from its short form with the A.A.W.S. credit, "who you see here…"), the Responsibility Statement
and "Keep coming back!". The Statement of Purpose is on the screen word for word since November 28, 2026 (the
owner's decision: "so anyone can read directly from the slide"): four `quote` slides (`statement-of-purpose`, then
`-2`, `-3`, `-4`), one paragraph each, exactly as [aagrapevine.org/about-us](https://www.aagrapevine.org/about-us)
gives it (checked character by character that day; `tests/test_presentations.py` keeps it so), each with the credit
line "AA Grapevine Statement of Purpose · aagrapevine.org/about-us · © AA Grapevine, Inc.; reprinted with
permission" (the committee holds AA Grapevine's written permission — the owner confirmed it on November 28,
2026), in the 2½ minutes the one slide had; the reader reads it from the screen or from their own copy. It is the only AA Grapevine text on the
slides: the story and its discussion topic are heard, in Grapevine's own audio (played live from the official website
or app, never recorded or copied) or read aloud from a member's own copy, and their text is never put on a slide, shown
on the shared screen or pasted in the chat. For the chair, Customize → Prepare
has the checklist "Before the meeting", the credits, and "Chat message for Google Meet": the links and dates to paste
in the Google Meet chat during the announcements, with its **Copy** button
([3.14](#314-facilitator-pages-and-handouts)). Its dates come from `recurring_events:` → `grapevine-meeting`, as
`/events/` lists them. Its PowerPoint copy, the Drive file `Grapevine Meeting.pptx` (`drive_title: "Grapevine
Meeting"`), is being added to `slides` in November 2026: the card links it once it is there.

**Each deck has its PowerPoint copy**: the files in the Drive `slides` folder (each deck's `drive_title`) — the
thirteen of November 29, 2026, and the chairing workshop's and its Spanish twin's of December 17, 2026 — were made
on those days from these decks — what the room sees by default, the optional
and presenter-only slides as hidden slides, every slide's notes, the newest covers of that day, and each video or
audio slide as its picture with a link and a QR code to the file in Drive. A copy does not follow later changes to
a deck: it is made again. **The four decks of November 2026**: each file's top comment explains its choices.

- **Welcome to Panel 77** (`welcome-panel-77.yml`, for January 2027; 30 minutes, or 15 in `short`): what a GVR or RLV
  does and how to register (the kits), what the committee is and does, the committee meeting (its next date, time,
  Google Meet link and code) and its guest speakers from January 20, 2027 (`{live:meeting_day}` with
  `{live:speaker_note}`, then `{live:meeting_after}` with `{live:speaker_after}`: the Meetings page's list), our
  Grapevine Meeting from January 6, 2027, the weekly open meetings, the Area's three GSR/DCM orientations (January 17,
  24 and 31, 2027, from `content/events`; their slide has `show_until: "2027-01-31"`), the Area's coming events (a
  live list), the yearly prices of the day, the website's tools, a first-month checklist (beside it the newest issue's
  cover of both magazines, `cover: "both"`) and how to reach us. No
  agenda with times: the orientations' slide leaves the show by date ([3.13](#313-slides-that-come-and-go-by-date)).
- **Booth or group visit** (`booth-visit.yml`; 10 minutes, or 5 in `short`): one QR code per slide (`live` slides of
  kind `qr`): Grapevine's and La Viña's subscriptions, Carry the Message and Lleva el Mensaje (the addresses of
  `config/site.yml` `links:`), Share your story (`/contribute/`) and the Events page with its calendar (`/events/`),
  and the website on the closing slide (`qr: "/"`). No prices on a slide. Since round 39 the full version opens with a
  little history, "From June 1944 to the newest issues" (the first Grapevine, the Traditions and the Preamble in its
  pages, La Viña's first issue and its 30 years, from the committee's verified fact base), with the newest covers
  beside it (`cover: "both"`), and two optional videos switched off to start with (Customize → Slides): the history
  part of AA Grapevine's own videos, AA's Twelfth Step Tools (0:00–1:24: it stops before the video names the
  Preamble's writer, a member) and La Viña: su historia (0:00–1:53), played from the committee's Google Drive in
  Drive's own player, which never stops by itself: the notes say where to pause each one. Each
  part ends in a pause of the narration (measured on the sound, not yet listened to by the committee); the Grapevine
  slide's notes say which of the video's words differ from ours (a "free copy … in the country", "June 1944 to
  December 1970").
- **Getting ready for the Conference** (`conference-prep.yml`, for February–March; 45 minutes, or 30 in `short`):
  the General Service Conference, how a group's voice reaches it (GSR, DCM, the assembly, the delegate), the
  Conference Committee on Grapevine and La Viña, the Advisory Actions that shaped our service, the Fellowship survey
  the 75th Conference asked for (its final report expected on the 2027 agenda), the year's agenda items and a time to
  talk them over, the Area's dates (a live list) and inviting the delegate (delegate@neta65.org, the Area's address).
  The agenda items, the Conference's dates, the date the delegate needs the groups' input and the delegate's visit
  are the presenter's blanks: nothing guesses at them.
- **Recording Workshop** (`recording-workshop.yml`, 60 minutes): Grapevine's Audio Project and La Viña's Graba tu
  historia (the story lines are `{live:gv_audio_phone}` and `{live:lv_audio_phone}`), a whole story to hear from La
  Viña's audio edition ("Carrito chocón", January–February 2020, in Spanish, 4:52: an `audio` slide that plays
  `site.media` `lv-carrito-chocon` from the committee's Drive in Drive's own audio player, since November 28, 2026), one topic, what to say first,
  anonymity on a recording, a quiet room, planning a share (an activity), the three ways to record — by phone, in the
  browser with the committee's story recorder (a QR code to `/contribute/#record`), a file already made —, where to
  send it, and the themes coming up. A recording workshop's own page links it (it used to link the writing workshop,
  as "The closest presentation": [5](#5-where-it-shows-on-the-website)).

**The two histories of round 39** (`history-grapevine-la-vina.yml` and its Spanish twin
`historia-grapevine-la-vina.yml`, written separately by hand; 60 minutes, or 30 in `short`) tell the story of both
magazines, from 1944 to today, from the committee's verified fact base of November 28, 2026; each file's top comment
explains its choices. **They are the exception to "never quoted"**: at the owner's request of November 28, 2026, both
show the AA Grapevine Statement of Purpose (over two slides) and La Viña's word for word, on `quote` slides — in
English from aagrapevine.org/about-us and P-52, p. 4; in Spanish from SP-52, pp. 3–4 — each with AA Grapevine's
credit line (`credit:`, today "© AA Grapevine, Inc.; reprinted with permission" in English, "© AA Grapevine, Inc.;
reimpreso con permiso" in Spanish). The committee holds AA Grapevine's written permission (the owner confirmed it the
same day). `tests/test_presentations_history.py` keeps every word; never retype or shorten
them. Besides the Preamble (as in every deck), everything else from the magazines (stories, Daily Quotes, the
editorial policy) is still told in our own words, and a Spanish quotation is only an official Spanish text (SM-39,
SP-52, the Libro de trabajo de La Viña, the Manual del RLV).

**The chairing workshop of round 52** (`chairing-workshop.yml`, December 2026; 75 minutes, or `hour` 60, `short` 30
for a district or Area session, `visit` 15 for a home group's business meeting): how to chair a meeting with
Grapevine or La Viña at its heart, from the committee's round-52 fact base (every slide's notes end with their
SOURCES). Eight parts: why (AA's pamphlet *The A.A. Group*, P-16, p. 15, names "AA Grapevine/La Viña" meetings,
quoted with the A.A.W.S. credit), the chair as a trusted servant (Tradition Two's short form, quoted; roles; the
Traditions in the room), ten formats (the Grapevine Workbook's two popular ones and four more, a story read aloud —
pointing to `grapevine-meeting`, where we listen to a story and its discussion topic, rather than repeating it —, a speaker meeting, La Viña or bilingual, a book study),
a meeting from opening to closing (the Preamble word for word as `committee-meeting.yml` has it, optional; the
Statement of Purpose only named and linked), making it your group's own (length, online and hybrid, accessibility,
theme nights), the chair's toolbox for hard moments (MG-25, the Safety Card F-211), an activity with a worksheet (and
a role-play that starts switched off) and next steps. Its facilitator pages hold the timing of the four versions, a
one-page summary to leave with a group, the two-page worksheet, three sample scripts (one in Spanish for La Viña,
`lang: "es"`), the chair's quick card, the online and hybrid checklist, the tough-moment cards and the credits. Every
idea is a suggestion (Tradition Four); what no source says ("no cross-talk", a fixed time per share, "the chair shares
first") is called a custom or a tip, and the committee's own copyright practice is marked "our practice". It answers
"Is Grapevine Conference-approved?" (P-52, pp. 6–7) in every version. Its 30-minute version numbers its parts 1 to 6
(`version_fields` give Parts 6 and 8 the numbers 5 and 6, and their slides the matching eyebrow); the visit gives its
slides one eyebrow of their own, and its questions and "next steps" their own words. Its PowerPoint copy (`drive_title`) is
in the Drive `slides` folder since December 17, 2026, as its Spanish twin's. `tests/test_presentations_chairing.py` keeps its quotations, its versions' exact minutes, its
timing page and the round-52 review's fixes.

**Its Spanish twin** (`taller-de-coordinacion.yml`, "Cómo coordinar una reunión de La Viña", round 52) was written by
hand for La Viña, not translated: the same eight parts, four versions, agenda times and minutes part by part (its
timing page is the English one's), the same slide ids where a slide matches, La Viña first everywhere (its Tema de
discusión, its two-month rhythm, its Thursday Reunión abierta with a chair and two speakers, its RLVs and the Manual
del RLV, La Viña's money — not yet self-supporting, the General Service Board covers the difference —, Lleva el
Mensaje, Graba tu historia). Its own slide "La Viña, desde la silla de quien coordina" (`la-vina-cada-edicion`, in
Part 1, which keeps its minutes); "fmt-la-vina-bilingual" is the bilingual meeting, or Grapevine for a member who
reads English. Its handouts are its own, in Spanish: the worksheet, three sample scripts (a Tema de discusión
meeting, a speaker meeting and a bilingual one, `script-bilingual`, in place of the English deck's Spanish sample),
the quick card, the online checklist, the tough-moment cards and a one-page summary. Quotations as every Spanish
deck: only the Spanish Preamble and the Declaración de la Responsabilidad, as `orientacion-rlv.yml` has them; the
English deck's two A.A.W.S. quotations are said in our own words, with their source. The English deck's notes link
it (`/orientation/?present=taller-de-coordinacion`); `tests/test_presentations_chairing.py` `SpanishTwin` and
`tests/test_presentations_spanish.py` check it.

Also in the folder: `README.md`, the committee's writing guide (saving it does not rebuild the site). Two sample
decks are in [`tests/fixtures/presentations/`](../tests/fixtures/presentations/): `sample-workshop.yml` uses every
kind of slide, every kind of live slide and every `{live:…}` key (a test makes sure of it), and `sample-meeting.yml`
is a small one. Both are good examples to copy from.

Each file starts with a long `#` comment that explains the choices made in that deck (where the times come from,
why a slide is left out of a version …). Keep those comments up to date when you change what they describe.

### 3.2 YAML rules that matter in these files

| Rule | Right | Wrong (and what happens) |
|---|---|---|
| Put every text in double quotes | `title: "Coming up"` | `title: Coming up: assemblies` → the file cannot be read |
| A value that starts with `{` must be quoted | `title: "{live:month} at a glance"` | `title: {live:month} at a glance` → `not valid YAML` |
| Long texts and notes: write `notes: \|`, then the text on the lines below it, every line indented the same (6 spaces in these files) | see the notes in any slide | a line indented less ends the block early |
| A double quote inside a quoted text | `“curly quotes”` or `\"` | a plain `"` ends the text |
| Dates in quotes | `show_until: "2027-01-31"` | `show_until: 2027-01-31` → `show_until must be a quoted "YYYY-MM-DD"` |
| Numbers without quotes | `minutes: 1.25` | `minutes: "1.25"` → `minutes (0.25–30) required` |
| Spaces, never tabs | each slide starts with `  - id:` (2 spaces, a dash); its fields have 4 spaces | a tab → the file cannot be read |

> **Note:** the files are read the way the Python checker reads them (YAML 1.1). So `yes`, `on`, `True` also mean
> `true`, and `no`, `off` mean `false`. Write `true` and `false` anyway: it is clearer.

### 3.3 The top of a file

The lines before `presets:` describe the deck and its card. Real example (`information-workshop.yml`):

```yaml
id: "information-workshop"
order: 2
lang: "en"
title: "Grapevine and La Viña Information Workshop"
short: "Information Workshop"
eyebrow: "Information workshop"
footer: "NETA 65 Grapevine & La Viña Committee · {live:panel}"
minutes: 60
icon: "book-open"
tone: "gv"
drive_title: "Grapevine and La Viña Information Workshop"

card:
  title:
    en: "Grapevine and La Viña Information Workshop"
    es: "Taller informativo de Grapevine y La Viña"
  summary:
    en: "Our meeting in print: what Grapevine and La Viña are, where they came from, what's free, and how members, groups and districts use them."
    es: "Nuestra reunión impresa: qué son La Viña y Grapevine, de dónde vienen, qué es gratis y cómo las usan los miembros, los grupos y los distritos."
  audience:
    en: "For any AA members, groups or districts, including those who have never opened an issue."
    es: "Para cualquier miembro, grupo o distrito de AA, incluso para quienes nunca han abierto una revista."
```

| Field | Rule (the checker) | What it does and where it shows |
|---|---|---|
| `id` | the file name without `.yml` | The card's anchor `#pres-<id>`, the address `?present=<id>`, the JSON file name, and the key under which presenters' own versions are kept. **Never rename a deck that is on the site**: presenters would lose their versions of it. |
| `order` | a whole number 1–99, different in each deck | The order of the cards (then by id). La Viña's Spanish decks come last (10, 11). |
| `lang` | `"en"`, or `"es"` for a presentation written in Spanish | The language of its slides, notes, the player's words on them and its facts; the card's and the player's "(in Spanish)" / "(en inglés)"; its event pages' badge ([3.23](#323-a-presentation-in-spanish)). Anything else stops the build: `lang: "en" or "es" (the language the presentation is written in)`. |
| `title` | text | The player's title, the print headings and the speaker script's heading. |
| `short` | text | The player's header; the name in the "Print or save a copy" list on the English page; the start of the name of a saved printout ("Information Workshop – Handout for participants – 2026-10-02"). |
| `eyebrow` | text | The small line above the titles before the first `section` slide. |
| `footer` | text | The line at the bottom of every slide (not on the title, section and closing slides), next to its number. May use `{live:…}` keys. |
| `minutes` | a whole number 5–240 | The card's length: "About 60 minutes"; a deck of 100 minutes or more that is close to a whole hour shows hours (115 → "About 2 hours"). The full version's slides must add up to 75–125 % of it. |
| `icon` | a [Lucide](https://lucide.dev/icons/) icon name | The card's icon. Checked wherever the site's tools are installed (always on GitHub; on the PC after `npm ci`): `icon 'x': no such lucide icon`. |
| `tone` | `gv`, `lv`, `vine` or `grape` | The colour of the card's icon tile: blue, orange, green, purple. |
| `drive_title` | text (optional) | The exact title of the deck's PowerPoint copy in the Drive (see below). |
| `card` | `title`, `summary`, `audience`, each with `en` AND `es` | The card on `/orientation/` (English) and `/es/orientation/` (Spanish): title, one or two sentences, and "Who it's for" / "Para quién es". |
| `presets` | at least one | The versions: [3.4](#34-versions-presets). |
| `fillins` | optional | The presenter's blanks: [3.5](#35-the-presenters-blanks-fillins). |
| `paperwork` | optional (today only in `committee-meeting.yml`, between `fillins:` and `slides:`) | The chair's agenda e-mail, reminder and draft notes, and what "Start next month" does: [3.22](#322-the-chairs-paperwork-agenda--notes). A deck without it has no **Agenda & notes** tab. |
| `slides` | at least 5 | [3.6](#36-slides-the-fields-every-slide-can-have). |

> **Note:** The checker accepts 1–99; the test `tests/test_presentations.py` only asks that each deck has its own
> number.

**Example: change the card's summary.** Change both languages, in the same commit:

```yaml
  summary:
    en: "Our meeting in print: what Grapevine and La Viña are, what's free, and how groups and districts use them."
    es: "Nuestra reunión impresa: qué son La Viña y Grapevine, qué es gratis y cómo las usan los grupos y los distritos."
```

What happens: the card text changes on `/orientation/#pres-information-workshop` and on
`/es/orientation/#pres-information-workshop`. The slides do not change. Leave out the `es:` line and the checker
says `card.summary: needs an English AND a Spanish text {en: …, es: …}`, and the build stops
([4](#4-what-happens-after-you-save)).

**`drive_title` and the PowerPoint copy.** The build looks for the newest Drive file whose title is exactly the
`drive_title`. A Drive file's title is its name without the extension, without a date and without "Copy of" (see
[The Drive panel folder](drive-panel-folder.md)). So all of these Drive files match
`drive_title: "Grapevine and La Viña Information Workshop"`:

| File in `2027-2028_Panel77_GVLV/slides` | Title | Date |
|---|---|---|
| `Grapevine and La Viña Information Workshop.pptx` | Grapevine and La Viña Information Workshop | the upload day |
| `2027-01-05 Grapevine and La Viña Information Workshop.pptx` | the same | 2027-01-05 (it wins: newest) |
| `Copy of Grapevine and La Viña Information Workshop.pptx` | the same | the upload day |

What the match gives: the card's **More → PowerPoint copy** link with "Made in October 2026 · doesn't update", the
copy offered on the card when JavaScript is off, the list in "Print or save a copy" when JavaScript is off, the
`drive` field of the JSON, and the **Present on the web** button on that file's card on the Documents page (`/documents/?cat=slides`). No match: no
link and no button, and nothing else breaks.

> **Note:** only a date with a day is taken out of the title. A month and a year stay in it:
> `January 2027 Grapevine and La Viña Information Workshop.pptx` has the title "January 2027 Grapevine and La Viña
> Information Workshop" and does **not** match. And the match is not limited to the `slides` folder or to `.pptx`
> files: any file in the committee's Drive with exactly that title counts, so a newer document with the same name in
> another folder would become the "PowerPoint copy". Give that title to the PowerPoint file only.

### 3.4 Versions (`presets`)

A version is a length or a special form of the deck. The presenter picks one in **Customize → Version**. The real
versions of the orientation workshop:

```yaml
presets:
  - id: "full"
    label: { en: "Full workshop (about 90 minutes)", es: "Taller completo (unos 90 minutos)" }
    minutes: 90
  - id: "short"
    label: { en: "60-minute version", es: "Versión de 60 minutos" }
    minutes: 60
    hide: ["milestones", "is-and-isnt", "practice", "helping-subscribe", "break", "record", "where-to-send", "tracker",
           "coming-up", "words", "scenarios-d-f"]
    note:
      en: "For example, at a district meeting: no break, introductions in the chat, …"
      es: "Por ejemplo, en una reunión de distrito: sin descanso, presentaciones en el chat, …"
```

| Field | Rule | What it does |
|---|---|---|
| `id` | lowercase letters, digits, dashes; unique | Used by `hide`/`only`, `version_minutes`, `version_fields`, `version_notes` and `{only:…}` / `{not:…}`. |
| `label` | `en` and `es` | The name in Customize → Version, and on the card's "Also:" line. |
| `minutes` | a whole number 1–240 | The version's length. Its slides must add up to 70–130 % of it. |
| `hide` | a list of slide ids | Every slide of the full version **except** these. |
| `only` | a list of slide ids | **Only** these slides, in the deck's order (not the list's), even slides that start switched off. |
| `note` | `en` and `es` (optional) | A line under the version's name in Customize → Version. |

Rules: **the first version is the full one** (no `hide`, no `only`); a version has `hide` OR `only`, never both;
a facilitator page can be in neither list (it is never in the show).

**On the card**, the length and the slide count are those of the version the deck opens on when nobody has chosen
one. For every deck but one that is the first version. The committee meeting opens on "No guest speaker" for a
meeting the site lists no guest speaker for, until midnight Central after it, and the page then swaps the card's
line by itself. The other versions are named on the "Also:" line, starting in lower case (unless it starts with a
name such as Grapevine, La Viña, AA, Zoom or NETA, or an abbreviation such as GVR). A label ending in "(about …
minutes)" loses that part, and gets the version's own minutes instead when they differ from those of the version
the card names:

| Labels | The card says |
|---|---|
| "60-minute version" | `Also: 60-minute version` |
| "Running late (about 48 minutes)", "20-minute version (a district or group visit)" | `Also: running late (48 min) · 20-minute version (a district or group visit)` |
| "With a guest speaker (about 60 minutes)", "No guest speaker (about 60 minutes)" (the same length), the deck opening on "No guest speaker" (until midnight after December 16, 2026) | `About 60 minutes · 21 slides`, then `Also: with a guest speaker` |
| the same, the deck opening on its first version (from then on) | `About 60 minutes · 23 slides`, then `Also: no guest speaker` |

**Example: add a 20-minute visit to the orientation workshop.** Put this after the `short` version. It passes the
checker: its twelve slides add up to 14¼ minutes, and a 20-minute version may add up to anything from 14 to 26.

```yaml
  - id: "visit"
    label: { en: "20-minute visit to a group", es: "Visita de 20 minutos a un grupo" }
    minutes: 20
    only: ["title", "welcome", "why-we-are-here", "two-magazines", "pay-their-way", "what-a-rep-does", "this-month",
           "announcement", "deadlines", "resources", "responsibility", "thank-you"]
    note: { en: "Twelve slides, then questions.", es: "Doce diapositivas y luego las preguntas." }
```

What happens: Customize → Version offers "20-minute visit to a group — 12 slides · about 14 minutes" with its note,
and the card reads `Also: 60-minute version · 20-minute visit to a group` (Spanish: `También: versión de 60 minutos
· visita de 20 minutos a un grupo`). Take `"resources"` and `"responsibility"` out of the list and the checker
complains: `version 'visit': its slides add up to 12 minutes, it says 20` (add slides back, or lower `minutes`).

> **Note:** a slide you add later shows up in every version that uses `hide` (add its id to `hide` to keep it out),
> but in a version that uses `only` it shows up only when you add its id to the list.

**A slide's own values in one version.** Four tools, all written on the slide:

| Tool | Example | What it does |
|---|---|---|
| `version_minutes` | `version_minutes: { short: 1.5 }` | The slide's length in that version: the schedule, the TIME line of the notes, the agenda's times and the checker's sums use it. |
| `version_fields` | see below | The slide's own words in that version (any field of its layout, its `title`, `eyebrow`, `source` or `takeaway`; never `kind`, `options` or `qr`, and never `minutes` or `notes`). |
| `version_notes` | `version_notes: { short: "CUT TO 60: keep." }` | A highlighted line in the notes, only in that version. |
| `{only:…}` / `{not:…}` at the start of a notes line | `{not:short} SAY: We have about ninety minutes together …` | That line of the notes only in those versions, or in every version but those (several: `{only:short,visit}`). |

Real `version_fields` (`orientation-workshop.yml`, slide `welcome`): the 60-minute version has no break, so its
last point is different. When you change a point that both lists have, change it in both.

```yaml
    items:
      - "**Anonymity:** who you see here and what you hear here, let it stay here"
      - "A 10-minute break about halfway; the slides are shared afterward"
    version_fields:
      short:
        items:
          - "**Anonymity:** who you see here and what you hear here, let it stay here"
          - "The slides are shared afterward"
```

(The real lists have six points each; two are shown here.)

### 3.5 The presenter's blanks (`fillins`)

Blanks are what each presenter fills in for their own event: the date, the place, their service position. They type
them in **Customize → Your details**; the answers stay on their device. A slide uses a blank as `{fill:key}`.

```yaml
fillins:
  - key: "date"
    label: { en: "Date", es: "Fecha" }
    hint: "Month DD, YYYY"
  - key: "presenter"
    label: { en: "Presenter's service position", es: "Puesto de servicio de quien presenta" }
    hint: "Service position"
    default: "Area 65 Grapevine / La Viña Chair"
    shared: true
  - key: "first_name"
    label: { en: "Your first name (only in your notes)", es: "Tu nombre de pila (solo en tus notas)" }
    hint: "first name"
    shared: true
    notes_only: true
```

| Field | Rule | What it does |
|---|---|---|
| `key` | lowercase letters, digits and `_`, starting with a letter; unique | The name used in `{fill:key}`. |
| `label` | `en` and `es` | The field's name in Customize → Your details (in the page's language). |
| `hint` | required | What an empty blank shows on the slide, in orange brackets: `[Month DD, YYYY]`. |
| `default` | text (optional) | What the slide says while the blank is empty, instead of the orange hint. |
| `shared` | `true` / `false` | One answer for every deck whose blank has the same key and is shared (today `first_name` in every deck, `presenter` in the English ones and `puesto`, the service position in Spanish, in the Spanish ones). |
| `notes_only` | `true` / `false` | The answer may appear only in the speaker notes, never on a slide. On a slide the checker refuses it: `{fill:first_name} is notes_only (never on a slide)`. |

Before the show starts, the player warns "3 of your details are still blank" and offers **Fill them in** or
**Present anyway**.

**Example: a new blank for the host group, used on a slide.**

```yaml
  - key: "host_group"
    label: { en: "Host group or district", es: "Grupo o distrito anfitrión" }
    hint: "host group or district"
```

and on a slide:

```yaml
    eyebrow: "Hosted by {fill:host_group}"
```

What happens: Customize → Your details gets a field "Host group or district" ("Grupo o distrito anfitrión" on
`/es/`), listed under the slide that uses it. Until the presenter fills it in, the slide shows
"Hosted by [host group or district]" in orange. A typo such as `{fill:host-group}` is refused by the checker:
`{fill:host-group} is not in fillins`. (The writing workshop already has exactly this blank: add it to the other
decks only. A second `host_group` in the same file gives `duplicate key 'host_group'`.)

### 3.6 Slides: the fields every slide can have

A slide is a block that starts with `  - id:` under `slides:`. It ends where the next `  - id:` starts.

| Field | Rule (the checker) | What it does |
|---|---|---|
| `id` | lowercase letters, digits and dashes; unique in the file | Presenters' own changes are kept by it. `{slide:…}`, `hide`/`only` and an agenda row's `from` point to it. **Keep it once the deck is on the site**: a slide whose id changes is a new slide for presenters. |
| `layout` | one of the 17 kinds | [3.7](#37-the-17-kinds-of-slides-layout) |
| `title` | required | The slide's title. |
| `eyebrow` | text | The small line above the title (the player writes it in capitals). Left out: "Part 3 · <the part's title>" from the last `section` slide, or the deck's `eyebrow` before the first part; a `qa` or `credits` slide then has none. |
| `notes` | required; at least 25 words (facilitator pages: any length); no `TIME:` line | The speaker notes: [3.8](#38-speaker-notes). |
| `minutes` | 0.25 to 30 (none on a facilitator page) | The slide's length: the schedule, the TIME line of the notes, the agenda's times and the checker's sums use it. |
| `optional` | `true` / `false` | The badge "Optional" in Customize → Slides, and "(optional: it can go when you're running late)" in the TIME line. |
| `starts_off` | `true` / `false` | Not in the show until the presenter turns it on (Customize → Slides) or a version's `only` lists it. Not counted on the card or in the deck's minutes. |
| `facilitator` | `true` / `false`; then no `minutes`, `optional` or `starts_off` | Never projected: a page in Customize → Prepare. [3.14](#314-facilitator-pages-and-handouts) |
| `handout` | `true` / `false` | Printed for the participants. On a slide of the show: shown AND printed. |
| `print` | `"portrait"` or `"landscape"`, only with `handout: true` | How a handout page prints. Left out: landscape. |
| `accent` | `gv` `lv` `vine` `grape` `navy` | On a `section` slide: the colour of its part (the slides after it take it). On any other slide: that slide's colour only. Before the first section, and on a section without one: `gv`. |
| `lang` | `"es"` or `"en"` | `"es"`: a slide written in Spanish in an English presentation (a handout, an announcement to read aloud). The player marks it as Spanish for screen readers. Left out: the presentation's own `lang`. |
| `source` | text | The small line in italics at the bottom, exactly as written: the player adds no "Sources:" of its own, so write it yourself (most slides start it with "Sources:" or "Source:"). |
| `takeaway` | text | The highlighted box at the bottom. |
| `version_minutes`, `version_fields`, `version_notes` | version ids of this deck | [3.4](#34-versions-presets) |
| `show_from`, `show_until` | `"YYYY-MM-DD"` in quotes | Only in the show on those days: [3.13](#313-slides-that-come-and-go-by-date). |
| `when` | only `"price_notice"` | Only while a price-change notice is current: [3.13](#313-slides-that-come-and-go-by-date). |
| `allow_words` | a list of words | A word of the wording rules that this slide may use because it quotes a source word for word: [3.15](#315-the-checkers-rules). |

> **Note:** `optional: true` hides nothing by itself. To leave a slide out of the running-late version, put its id in
> that version's `hide` list. `information-workshop.yml` has thirteen optional slides: its "Running late" version
> hides the ten that are in the show, and the other three (the review questions) start switched off.

> **Note:** the checker's message says "0.25–30", but it accepts any number of minutes above 0 up to 30 (0.1
> passes). Keep 0.25 (15 seconds) as the smallest, as the decks do.

Any other field is refused: `unknown field 'subtitle' for layout 'closing'`.

### 3.7 The 17 kinds of slides (`layout`)

| `layout` | Needs | May have | Notes |
|---|---|---|---|
| `title` | — | `subtitle`, `lines` (a list) | The player adds "Current as of <the build's date>". |
| `section` | `number` (1, 2 … or `"A"`) | `subtitle` | Starts a part: the next slides' eyebrow is "Part N · <title>". Its `accent` colours the part. |
| `bullets` | `items` | `numbered`, `checklist`, `cover` | An item can have one level of sub-items: `{ text: "…", items: ["…"] }`. |
| `columns` | `columns`: 2 to 4, each `heading`, `gloss`, `text` OR `items`, `accent` | `style` (`panels`, `cards`, `plain`), `checklist`, `cover` | Four columns are drawn two by two. `checklist: true` puts tick boxes in place of bullets. |
| `table` | `rows` (a list of lists) | `header`, `widths`, `first_col_bold`, `cover` | Every row has as many cells as the header (or the first row). `widths`: one positive number per column. |
| `agenda` | `items`: `{ time, title, detail, from }` | — | With `from: "<slide id>"`, the player works out the row's time for the version shown, and drops a row whose slides are all left out. |
| `quote` | `quote`, `credit` | `cover` | Word for word, with its credit line. The quote is exempt from the wording rules. |
| `activity` | `steps`, `duration` | `materials`, `numbered` | A time card shows `duration` minutes and, when there are `materials`, "You will need" with the list. |
| `qa` | — | `prompts`, `note` | Questions for the room. |
| `resources` | `links`: `{ label, url, note }` | — | `url`: an `https://` address, a page of the site (`/events/`), or an e-mail address. The slide writes the address out. |
| `credits` | `sources` (a list) | `note`, `disclaimer` | `disclaimer: true` adds the two standard lines ("Not an official AA Grapevine, Inc. presentation." …) unless the slide already says them. The sources are exempt from the wording rules. |
| `closing` | — | `message`, `lines`, `qr` | `qr: "/"`: a QR code for a page of the site, or an `https://` address. |
| `text` | `body` | `style` (`script`, `break`), `cover` | Paragraphs separated by an empty line; a line starting with "- " is a list item. `script`: a tinted card to read aloud (blanks written ‹like this›). `break`: a pause, centred. |
| `flow` | `steps`: 2 to 6 `{ title, text }` | — | Boxes with arrows between them. |
| `live` | `kind` | `intro`, `options`, `cover` | Facts from the site's data: [3.10](#310-live-slides-layout-live). |
| `video` | `media`: a key of `config/site.yml` `site.media` of kind `video` | `intro`, `start`, `end`, `cut`, `caption` | One of the committee's own videos, **played from its Drive folder `booth/Media/` in Google Drive's own player** (never a file of the site): the whole of it, or from `start` (Drive starts there by itself) to `end` (Drive never stops there: the notes say where to pause it), in seconds. `cut` (after `end`): the room screen takes Drive's player away by itself `cut − start` seconds after Drive's page has loaded — for a part whose next words name a member (config/presentations/README.md "Videos and recordings"). `minutes`: at least the part it plays, less half a minute. |
| `audio` | `media`: a key of `site.media` of kind `audio` | `intro`, `start`, `end`, `cut`, `caption` | The same for a recording (a story from La Viña's audio edition), beside its issue's cover — in Drive's audio player, which always starts at 0:00 (a later `start`: the notes say where to drag it). |

**`cover: "gv"`, `"lv"` or `"both"`** (on `bullets`, `columns`, `table`, `text`, `quote` and `live` slides) puts the
newest issue's cover beside the slide's content — the cover the home page shows (`eleventy/latest-issue.js` chooses it
for both), with the issue under it and "Cover © AA Grapevine, Inc.". No cover in the data: the slide as without one.
The deck writers' guide has the fields, examples and how to add a video:
[Videos and recordings](../config/presentations/README.md#videos-and-recordings-layout-video-and-audio) and
[The newest issue's cover](../config/presentations/README.md#the-newest-issues-cover-cover).

> **Note:** the checker also accepts `link:` inside a column, but the player does not show it. Put a link in the
> column's text instead: `[the guidelines](https://www.aagrapevine.org/guidelines-contributing-grapevine)`.

**Examples.** Every example below passes the checker when pasted into a deck (before the `credits` slide).

A list with sub-points (`bullets`):

```yaml
  - id: "group-ideas"
    layout: "bullets"
    title: "Three ideas for your group this month"
    items:
      - "Read one story aloud at a meeting, then share on it"
      - text: "Keep the magazines where people can see them"
        items:
          - "On the literature table"
          - "On the shelf where the group keeps its books"
      - "Give one date: Grapevine's next story deadline, {live:next_deadline_gv}"
    takeaway: "Ideas to choose from: your group conscience decides."
    minutes: 1.5
    notes: |
      SAY: Here are three simple ideas to take back to your group this month. Reading one story aloud and sharing on it makes a fine meeting topic. Keep the magazines where people can see them. And give one date, like Grapevine's next story deadline.
      ASK: Which of these has your group tried already?
      TRANSITION: Here's how one district put it into words.
```

What happens: a new slide with three points, the second with two sub-points; the third point ends with the date and
theme of Grapevine's next deadline, such as "November 1, 2026 — June 2027: Emotional Sobriety", and moves on by itself
once that day is over. The slide is in every version that uses `hide`, and the deck's card gets one more slide.

A table:

```yaml
  - id: "contacts-table"
    layout: "table"
    title: "Who to ask"
    header: ["Question", "Ask"]
    rows:
      - ["Registering as a GVR or RLV", "The magazines' rep pages, or {live:email}"]
      - ["A missing issue or a renewal", "Customer service: (800) 631-6025"]
      - ["Our next committee meeting", "{live:meeting_next}, {live:meeting_time}"]
    widths: [4, 7]
    first_col_bold: true
    minutes: 1
    notes: |
      SAY: Here's who to ask. For registering, the magazines' rep pages, or our committee's e-mail. For a missing issue or a renewal, customer service. And our next committee meeting is on the slide; every AA member is welcome.
```

What happens: a two-column table with the first column in bold; the last row always names the next committee
meeting, and the e-mail address follows `config/site.yml`. (A toll-free number such as (800) 631-6025 passes the
checker; a personal number does not: [3.15](#315-the-checkers-rules).)

An agenda that follows the version (real, `information-workshop.yml`, shortened):

```yaml
    items:
      - { time: "0:00", title: "Welcome and opening", from: "title" }
      - { time: "0:08", title: "Parts 1–2 · What Grapevine and La Viña are · A short history", from: "part-1" }
      - { time: "0:17", title: "Part 3 · Inside an issue, and the ways to read", from: "part-3" }
      - { time: "0:50", title: "Questions, and closing", from: "questions" }
```

What happens: the player shows each row at the time its `from` slide starts in the version being shown. In the full
version the rows read 0:00, 0:08, 0:17 … 0:50, as written. In "Running late", which leaves out the optional slides,
they read 0:00, 0:08, 0:14 … 0:38. A row whose slides are all left out disappears. (The orientation
workshop's agenda has a second list of rows for its 60-minute version, in `version_fields`.)

> **Note:** the times you write are a record of the plan; the player shows the times it works out. The test
> `tests/test_presentations_core.py` checks that, in the **full** version, the two agree. So when you change a
> slide's `minutes`, also change the written `time` of the agenda rows after it (see [3.16 F](#f-change-a-slides-length)).

A read-aloud card (`text`, `style: "script"`):

```yaml
  - id: "district-announcement"
    layout: "text"
    style: "script"
    accent: "lv"
    title: "A sample announcement for a district meeting"
    body: |
      **Read it in your own words:**

      “Hi, I'm ‹first name›, the GVR for ‹group›. The committee meets {live:meeting_rule}, {live:meeting_time}, on {live:meeting_platform}, and every AA member is welcome. Next meeting: {live:meeting_next}.”
    minutes: 1
    notes: |
      SAY: Here's a short announcement you can give at a district meeting. Fill in your first name and your group, and say it in your own words. The meeting's date fills in by itself, so it is always the next one.
      TIP: Keep it under a minute, and never read out anyone's full name.
```

What happens: a tinted card in La Viña's orange (`accent: "lv"`), in serif type; the ‹first name› and ‹group› are
drawn in orange and stay blank for the reader to fill in aloud (they are not `{fill:…}` blanks), and the meeting's
rule, time and next date fill in by themselves.

A pause (`text`, `style: "break"`), real, `orientation-workshop.yml`, slide `break`:

```yaml
    layout: "text"
    style: "break"
    accent: "grape"
    title: "Break: 10 minutes"
    body: "We start again at **{fill:break_end}**. Stretch, refill, and please keep the room free of photos."
    minutes: 10
```

What happens: the title and the sentence centred on a purple slide, with the clock time the presenter typed in
Customize → Your details (or an orange `[time]` until they do). The 60-minute version leaves this slide out.

Boxes with arrows (`flow`):

```yaml
  - id: "how-a-story-travels"
    layout: "flow"
    title: "How a story reaches the page"
    steps:
      - { title: "A member writes", text: "One experience, in their own words" }
      - { title: "The editors read", text: "They choose stories for each issue and its theme" }
      - { title: "The issue comes out", text: "In print, online and in the app" }
      - { title: "A group shares it", text: "A member reads it at a meeting" }
    minutes: 1
    notes: |
      SAY: Every story in these magazines started with a member like you, sitting down to write about one moment of their sobriety. The editors choose some for each issue. Months later the story is in print, and somewhere a group reads it aloud.
```

What happens: four boxes in a row, with arrows between them (two to six boxes are allowed).

A new part (`section`): its number and colour carry over to the slides after it.

```yaml
  - id: "part-8"
    layout: "section"
    number: 8
    accent: "grape"
    title: "Your district's own news"
    subtitle: "A few minutes for the districts in the room"
    minutes: 0.25
    notes: |
      SAY: Before we close, a few minutes for the districts in the room. If your district has a workshop, a table or a GV/LV report coming up, tell us in one or two sentences.
      DO: Keep each district to about a minute, and write the dates in the chat.
```

What happens: the slides after it show the eyebrow "Part 8 · Your district's own news" (unless they have their own)
and take the purple colour, up to the next `section` slide. It fits the orientation workshop, whose parts go up to 7.
The information workshop already has a `part-8` (Part 8): there, give the new part its own id and number (`part-9`,
`number: 9`), or the checker says `duplicate id 'part-8'`.

A closing slide with a QR code (real, `information-workshop.yml`, slide `thank-you`):

```yaml
    layout: "closing"
    title: "Thank you"
    message: "For carrying the message: in print, online, and one member to another."
    lines: ["NETA 65 Grapevine & La Viña Committee", "{live:email}", "{live:site}"]
    qr: "/"
```

What happens: the QR code opens the committee website's home page. `qr: "/events/"` would open the Events page.

### 3.8 Speaker notes

Notes are what the presenter reads in the notes panel and the presenter view. Anyone can open them (they are in the
public JSON file), so they follow the same rules as the slides.

- One paragraph per line, each starting with its label in capitals and a colon: `SAY:` `DO:` `ASK:` `IF TIME, ASK:`
  `TIP:` `FACILITATOR TIP:` `SOURCES:` `TRANSITION:` `WATCH FOR:` `UPDATE:` … The player shows the label in bold.
- At least 25 words (a facilitator page may be shorter): `notes look thin (< 25 words): say what to SAY, DO and ASK`.
- No `TIME:` line. The player writes it from `minutes`, for the version being shown: a slide of 1.5 minutes that ends
  8 minutes in gets "TIME: about 1½ minutes. You should be at about 0:08 when you move on." A slide under a minute
  gets seconds ("about 45 seconds").
- Do not talk about PowerPoint in the notes of a slide that is shown ("right-click", "hide slide", "this file",
  "PowerPoint", ".pptx"): `notes still talk about PowerPoint (hidden slides, this file …) — say what to do in the
  web player (Customize → …)`. Name the player's buttons with `{ui:…}` instead ([3.11](#311-the-other-tokens)).
- A line only for some versions starts with `{only:…}` or `{not:…}` ([3.4](#34-versions-presets)).

Real example (`orientation-workshop.yml`, slide `title`):

```yaml
    notes: |
      SAY: Welcome, everyone, and thank you for being here. My name is {fill:first_name}, I'm an alcoholic, and I serve as {fill:presenter}. …
      {not:short} SAY: We have about ninety minutes together, with a ten-minute break in the middle, …
      {only:short} SAY: We have about an hour together, without a break, …
      FOR FACILITATORS: {ui:customize} → {ui:prepare} holds the 'before you present' checklist and the 60-minute plan. …
    version_notes:
      short: "CUT TO 60: keep this slide."
```

What happens: in the full version the presenter reads "about ninety minutes"; in the 60-minute version "about an
hour" plus the highlighted "CUT TO 60" line. On the Spanish page the last line reads "Personalizar → Preparar".
The first name appears only here, never on a slide.

### 3.9 Facts that stay current (`{live:…}`)

Write `{live:key}` in any text (a slide or its notes). The player fills it in **when the slide is shown**, from the
JSON file, by the viewer's own clock. Each fact carries what it will say next, so a copy opened later moves on by
itself (the next meeting after tonight's, the new price on its day). When there is nothing to say, the fact says
where to look instead (last column). Examples are from the build of October 2, 2026.

Tokens (`{live:…}`, `{fill:…}` and the others in [3.11](#311-the-other-tokens)) work in the slides, their notes and
the deck's `footer`. They do **not** work in the `card` texts, the versions' labels and notes, or the blanks' labels:
those show exactly what you type.

| Key | What it says (example) | Comes from | Nothing to say → |
|---|---|---|---|
| `site` / `site_url` | neta65.github.io/aagrapevine / https://neta65.github.io/aagrapevine/ | the site's address (on GitHub: the Pages address) | — |
| `email` | grapevine@neta65.org | `config/site.yml` → `site: contact_email` | — |
| `panel` | Panel 77 (2027–2028) | the newest Panel folder in the Drive (`2027-2028_Panel77_GVLV`) | — |
| `as_of` | October 2, 2026 | the day of the build | — |
| `month` / `year` | October 2026 / 2026 | the viewer's month (switches on the 1st, Central time) | — |
| `meeting_next` | Wednesday, October 21, 2026 | `config/site.yml` → `meeting:` | "see the Meetings page" |
| `meeting_day` | Wednesday, October 21, 2026 | same | "see the Meetings page" |
| `meeting_after` | Wednesday, November 18, 2026 | same | "see the Meetings page" |
| `meeting_month` | October 2026 | same | "Monthly" |
| `meeting_rule` | every third Wednesday of the month | same | — |
| `meeting_time` | 7:00 – 8:00 PM Central time | same | — |
| `meeting_platform` | Google Meet | same (`platform`; Zoom when left out) | — |
| `meeting_link` / `meeting_url` | meet.google.com/rva-tmst-vdb / https://meet.google.com/rva-tmst-vdb (for an e-mail) | same (`online_url`; an older `zoom_url`) | "see the Meetings page" |
| `meeting_code` | rva-tmst-vdb (a Zoom ID, kept on one line, for a Zoom meeting) | same (`meeting_id`) | — |
| `meeting_zoom_id`, `meeting_passcode` | the older names: the meeting code, and a passcode (empty on Google Meet) | same (`meeting_id`, `passcode`) | — |
| `meeting_phone` | (empty: a Google Meet room has no number to call) | `config/site.yml` → `phone_access: numbers` (the first one), for a Zoom meeting | "see the Accessibility page" |
| `meeting_phone_passcode` | (empty) | `phone_access: committee: phone_passcode` (or the meeting's passcode when it is numbers only) | — (empty) |
| `speaker_name`, `speaker_position`, `speaker_topic` | Rick W. / Past delegate, Area 65 Northeast Texas (Panel 73); … / Grapevine as a Twelfth Step tool: … — `meeting_day`'s guest speaker; a meeting with none (November 18, 2026): "none tonight" / "the Meetings page lists no guest speaker for this meeting" / "none" | `meeting: speakers:` (as `/meetings/` lists them) | "to be announced" (a speaker not listed yet) |
| `speaker_line` | Rick W. — Past delegate, Area 65 Northeast Texas (Panel 73); … ("none tonight" without a speaker) | same | "to be announced" |
| `speaker_note` | guest speaker: Rick W. — or "no guest speaker this month" for a meeting with none (December 16, 2026): the Grapevine Meeting's announcements, with `meeting_day` | same | "guest speaker: to be announced" |
| `speaker_after` | Jeannie M. — “Grapevine and La Viña as Public Information tools” — `meeting_after`'s speaker ("none this time" for a meeting with none: December 16, 2026, on November 18's "Next meeting") | same | "to be announced" |
| `speaker_slides` | the chair's notes only: "Tonight's guest speaker shares slides: …" (`slides: true`). Whether a speaker has confirmed (`confirmed:`) never reaches a deck: the notes are public; the run summary reminds the chair | same | a sentence of their own (the README's table) |
| `grapevine_meeting_next`, `grapevine_meeting_day`, `grapevine_meeting_after` | Wednesday, January 6, 2027 / the same / Wednesday, February 3, 2027 | `recurring_events:` → `grapevine-meeting`, as `/events/` lists it | "see the Events page" |
| `grapevine_meeting_time`, `grapevine_meeting_link` | 7:00 – 8:00 PM Central time · meet.google.com/rva-tmst-vdb | same | — · "see the Events page" |
| `lv_workshop_next` | Thursday, October 22, 2026 | the `recurring_events:` entry with `host: lv` | "see La Viña's events calendar at aalavina.org" |
| `lv_workshop_time`, `lv_workshop_zoom_id` | 2:00 – 3:00 PM Central time (3:00 PM Eastern) · its Zoom ID | same | — |
| `price_gv_print`, `price_gv_digital`, `price_lv_print`, `price_lv_digital` | $36.00, $29.99, $18.00, $14.99, then $39.00, $34.00, $19.50, $17.00 from January 1, 2027 | the Shop's data, and `config/site.yml` → `price_changes:` | "see the Shop page" |
| `price_change_note` | "Prices change on January 1, 2027: Grapevine, 1 year: print $39.00, digital $34.00; …", from that day "New prices as of January 1, 2027." | `price_changes:` (from `announced` through `notice_until`) | empty outside a notice |
| `price_change_date` | January 1, 2027 | same | empty outside a notice |
| `gv_issue`, `gv_next_issue`, `gv_theme` | October 2026 · Loneliness / November 2026 · Classic Grapevine / Loneliness | the magazines' data (as on `/monthly/`) | "see aagrapevine.org" |
| `lv_issue`, `lv_next_issue`, `lv_theme` | September–October 2026 · Servicio en AA / November–December 2026 · La alegría de vivir (The Joy of Living) / Servicio en AA | same | "see aalavina.org" |
| `next_deadline_gv` | November 1, 2026 — June 2027: Emotional Sobriety | the editorial calendar (as on `/contribute/#deadlines`) | "see aagrapevine.org for Grapevine's themes" |
| `next_deadline_lv` | October 17, 2026 — May–June 2027: Recaídas (Relapses) | same | "see aalavina.org for La Viña's themes" |
| `botm`, `botm_lv` | No Matter What: Dealing With Adversity in Sobriety / Frente a Frente: El apadrinamiento en acción (each until its offer ends) | the Shop's data | "see aagrapevine.org's Book of the Month" / "see aalavina.org's Libro del mes" |
| `store_offers` | Free shipping at the Grapevine and La Viña stores (November 1 – December 31, 2026); Holiday gift offers at the Grapevine and La Viña stores (through December 31, 2026) — the offers on at the moment, first day first, switching at each offer's first day and at the midnight after its last | `config/site.yml` `store_offers:` (as on `/shop/#offers`) | "see the Shop page" |
| `gv_audio_phone`, `lv_audio_phone` | (559) 726-1216 / (559) 670-1601 | the magazines' story-line pages (as on `/contribute/#record`) | "see the Share your story page" |
| `assembly_next` | NETA 65 Spring Assembly 2027 · Fri, Mar 19 – Sun, Mar 21, 2027 (an assembly whose details are not final adds "(details to be confirmed)") | NETA 65's assemblies on `/events/` | "see the Events page" |
| `gv_open_meeting` | Wednesdays, 11:00 AM Central (noon Eastern) | the weekly open meetings (as on `/meetings/#weekly-open`) | "see the Meetings page" |
| `lv_open_meeting` | Thursdays, 11:00 AM Central (noon Eastern), starting Nov. 5, 2026 ("since Nov. 5, 2026" from that day) | same, and `config/site.yml` → `lavina_weekly_open:` | "see the Meetings page" |
| `open_meeting_zoom` | the weekly open meetings' Zoom ID and passcode | same | "see the Meetings page" |

When each one moves on: `meeting_next` when the meeting **ends** (8 PM Central on a meeting night it already names
next month's); `meeting_day`, `meeting_month` and `meeting_after` together at **midnight** Central after the meeting
day, and the guest speaker keys with them (`speaker_after` with `meeting_after`); the Grapevine Meeting's like the
committee meeting's (`grapevine_meeting_next` when it ends, `grapevine_meeting_day` and `grapevine_meeting_after` at
midnight); the month, the year and the issues at midnight Central on the 1st; a price at midnight Central on its day; a
deadline once its day is over; a Book of the Month when its offer ends (it then says where to look, until a build has
the next book); an assembly once it is over.

**Pair the meeting keys that move together.** In one sentence or on one slide, use `meeting_day` with
`meeting_month` and `meeting_after` (the committee meeting's own slides: "{live:meeting_month} meeting" over
"{live:meeting_day} · {live:meeting_time}"), and `meeting_next` alone ("Next meeting: {live:meeting_next}" in a
workshop). Never "the {live:meeting_month} meeting on {live:meeting_next}": between 8 PM and midnight on a meeting
night that names two different meetings.

**Write your sentence so the "nothing to say" words fit too.** "Next meeting: {live:meeting_next}" reads well both
as "Next meeting: Wednesday, October 21, 2026" and as "Next meeting: see the Meetings page".

**Meeting links, codes and phone numbers.** Write `{live:meeting_link}`, `{live:meeting_code}`,
`{live:gv_audio_phone}` … rather than typing them, so a change in `config/site.yml` (or on the magazines' pages)
reaches every deck by itself.

> **Note:** `README.md` says the checker "takes digits for a phone number". It does, but every number written
> anywhere in `config/site.yml` counts as one the site publishes, so a Zoom ID written there, typed as digits,
> passes (a Google Meet code has letters: the checker never takes it for a number). Another meeting's ten-digit ID
> does not: `a personal-looking phone number '883 555 0199' (a Zoom meeting
> ID? write {live:meeting_zoom_id} / {live:lv_workshop_zoom_id}; …)`.

> **Note:** `panel` comes from the Drive's Panel folder names, not from `config/orientation.yml`. When the committee
> makes the folder for the next panel (for example `2029-2030_Panel79_GVLV`), every deck's footer changes to
> "Panel 79 (2029–2030)" at the next run (see [The Drive panel folder](drive-panel-folder.md)).

> **Note:** La Viña's themes show their English in brackets only when the English is written by hand in
> `data/translations/overrides.yml` (for example `"Recaídas": { en: "Relapses" }`). A machine translation is left out
> of a fact's text, and marked "auto-translated" in a live slide's list. See [Translations](translations.md).

### 3.10 Live slides (`layout: "live"`)

A live slide shows a list or a box of facts from the site's data. `intro` is a sentence above it.

| `kind` | What it shows | `options` (default) |
|---|---|---|
| `meeting` | the committee's next meeting dates, the rule, the time, and how to join: the Google Meet link and its meeting code (a Zoom meeting: its ID and passcode) | `limit` (3; 12 = a year) |
| `lv-workshop` | La Viña's next monthly virtual workshops, the time, the Zoom ID, the contact | `limit` (3) |
| `events` | the next events of `/events/`, never the committee meetings. A monthly event (the CityWide booth) takes one row, its next date. A hybrid event shows its place AND "Online on Zoom"; an event whose details are not final says "Details to be confirmed" | `limit` (5); `filter`: `all`, `workshops` (a title with workshop / taller), `neta` (NETA 65's own events: the committee's flyers and events, the booth, the Area's calendar, and any other calendar feed in `sources: ics_feeds:` that has no category), `calendar` (Grapevine's and La Viña's calendars, and the events they host), `assemblies` (NETA 65's assemblies); `series: "all"` (every date of a monthly event) |
| `deadlines` | the next story deadlines: date, issue, theme | `pub`: `gv`, `lv` or `both` (both); `limit` (6); `limit_each` (with `both`: this many of each magazine) |
| `issues` | this month's Grapevine and La Viña issues and themes | — |
| `monthly` | this month's ideas from the Monthly toolkit | `limit` (3) |
| `prices` | the 1-year print and online prices of both magazines; during a price notice, the new prices and their date | `pub` |
| `botm` | Grapevine's Book of the Month and La Viña's Libro del mes | — |
| `bulletin` | the committee bulletin's newest posts | `limit` (3) |
| `qr` | a QR code | `url` (required: a page of the site like `"/contribute/"`, or an `https://` address), `caption` |

`limit` is 1–24; `limit_each` 1–12. An option the kind does not use is refused:
`option 'limit_each' is not used by 'events' (['filter', 'limit', 'series'])`.

The dated lists carry every date known for about a year (at most 24 rows). The player leaves out what is already
past, then shows `limit` rows, so a copy opened weeks later still fills the slide. An empty list says
"Nothing is listed right now. See <the page's address>".

Real examples (`orientation-workshop.yml`):

```yaml
  - id: "deadlines"
    layout: "live"
    kind: "deadlines"
    options: { pub: "both", limit: 6, limit_each: 3 }
    title: "Themes and deadlines"
    intro: "Grapevine and La Viña: stories due ({lang:es}fecha límite{/lang})."
```

What happens: the next three deadlines of **each** magazine (so Grapevine's monthly deadlines never push La Viña's
off the slide). An issue with two themes is never cut in half.

```yaml
  - id: "coming-up"
    layout: "live"
    kind: "events"
    options: { filter: "assemblies", limit: 3 }
    title: "Coming up"
```

What happens: the next three NETA 65 assemblies, with "Details to be confirmed" while the Events page says so.

New examples (they pass the checker):

```yaml
  - id: "booth-dates"
    layout: "live"
    kind: "events"
    options: { filter: "neta", limit: 6, series: "all" }
    title: "Coming up, date by date"
    intro: "NETA 65's events in the months ahead, with every date of a monthly event."
    minutes: 1
    notes: |
      SAY: These are NETA 65's events in the months ahead, our committee's own included. A monthly event, like the booth, shows each of its dates here, so you can pick one and offer to help. The list fills in from the committee website's Events page every day.
      TIP: If the list is empty, the slide sends people to the Events page instead.

  - id: "scan-events"
    layout: "live"
    kind: "qr"
    title: "Scan for every event"
    intro: "The committee website's Events page, with the calendar to add."
    options: { url: "/events/", caption: "Events on the committee website" }
    minutes: 0.5
    notes: |
      SAY: Scan this code with your phone's camera to open the committee website's Events page. It has every workshop, assembly and booth date, and a calendar you can add to your own phone.
      TRANSITION: Now, your questions.
```

What happens: the first shows the next six NETA 65 events, each booth Saturday on a row of its own (without
`series: "all"` the booth would take one row, its next date). The committee meeting's page for the chair,
`events-ahead`, is a live slide too, with the same options and `limit: 12`: a facilitator page can hold live facts.
The second shows a QR code for the Events page, with the caption under it.

Other kinds work the same way: `kind: "meeting"` with `options: { limit: 12 }` lists a year of committee meetings;
`kind: "monthly"` shows this month's toolkit ideas; `kind: "bulletin"` the newest bulletin posts.

**The card's "Stays current" chips** come from what a deck uses: its live slides' kinds and its `{live:…}` keys
(any `meeting_…` key → "Committee meeting dates", `lv_workshop_…` → "La Viña's monthly workshop", `price_…` →
"Subscription prices", `…_issue` / `…_theme` → "This month's issues", `next_deadline_…` → "Story deadlines",
`botm…` → "Book of the Month", `assembly_next` → "Upcoming events"; a `monthly` slide → "Ideas for this month",
a `bulletin` slide → "Bulletin posts"). Add a `bulletin` slide to a deck and its card gets a "Bulletin posts" chip
(Spanish: "Avisos del boletín"). A QR code is never a chip.

### 3.11 The other tokens

| Token | Where | What it becomes | Example |
|---|---|---|---|
| `{fill:key}` | any text | the presenter's answer, or the blank's `default`, or an orange `[hint]` | `"{fill:date} · {fill:place}"` |
| `{slide:id}` | any text | that slide's **number** in the version being shown, or "(not in this version)" | `"Look over “This month” ({slide:this-month})"` → "Look over “This month” (23)" |
| `{ui:key}` | any text | the name of a player button in the page's language | `{ui:customize} → {ui:your_details}` → "Customize → Your details" / "Personalizar → Tus datos" |
| `{lang:es}…{/lang}` | any text | marks Spanish words inside English text (screen readers read them in Spanish) | `"{lang:es}Reunión Abierta de La Viña{/lang}"` |
| `{lang:en}…{/lang}` | a Spanish slide | marks English words inside Spanish text | — |
| `{only:a,b}` / `{not:a,b}` | the start of a line of `notes` | that line only in those versions / in every version but those | `{only:short} SAY: …` |

> **Note:** `README.md` describes `{slide:history-1}` as giving "slide 12". The code gives only the number, so
> write the word yourself: `"see slide {slide:ways-to-read}"` → "see slide 18". When the slide is left out, the
> player turns "slide (not in this version)" into just "(not in this version)".

The `{ui:…}` names:

| Key | English page | Spanish page |
|---|---|---|
| `customize` | Customize | Personalizar |
| `version` | Version | Versión |
| `slides` | Slides | Diapositivas |
| `edit` | Edit | Editar |
| `add` | Add | Agregar |
| `your_details` | Your details | Tus datos |
| `prepare` | Prepare | Preparar |
| `save_share` | Save & share | Guardar y compartir |
| `notes` | Notes | Notas |
| `overview` | Overview | Vista general |
| `presenter_view` | Presenter view | Vista de quien presenta |
| `print` | Print | Imprimir |
| `full_screen` | Full screen | Pantalla completa |
| `black_screen` | Black screen | Pantalla en negro |
| `paperwork` | Agenda & notes | Agenda y notas |

`{lang:…}` rules: open and close it on the same line, one at a time, with `es` or `en` only. A slide written all in
Spanish takes `lang: "es"` instead. Mistakes: `{lang:es} without its {/lang} on the same line`,
`{lang:fr} — the language is "en" or "es"`, `a {lang:…} inside another one (close the first with {/lang})`.

### 3.12 Formatting inside any text

| You write | You get |
|---|---|
| `**bold**` | **bold** |
| `_italic_` | _italic_ (an underscore inside a word, as in `@alcoholicsanonymous_gv`, stays as written) |
| `[label](https://www.aagrapevine.org/contribute)` | a link to another site |
| `[the deadlines](/contribute/#deadlines)` | a link to a page of this site: write it from its first slash, with no `/es/` and no `/aagrapevine/` (the player adds them; on the Spanish page, and in a Spanish presentation on either page, it opens the Spanish page) |
| `grapevine@neta65.org` as a link address | an e-mail link |
| `<b>bold</b>` | refused: `no HTML in the text (use **bold**, _italic_, [label](url))` |
| `[site](www.aagrapevine.org)` | refused: `link 'www.aagrapevine.org' — https://…, a site path or an e-mail` |

### 3.13 Slides that come and go by date

| Field | Example | The slide is in the show … |
|---|---|---|
| `show_from` | `show_from: "2026-11-15"` | from that day on (Central time) |
| `show_until` | `show_until: "2026-12-31"` | up to and including that day |
| `when` | `when: "price_notice"` | only while a price-change notice is current: from `announced` through `notice_until` of a block in `config/site.yml` → `price_changes:` |

The player decides by the viewer's clock, so a copy opened later is still right. Outside its days the slide is
marked "Not today" in Customize → Slides; a presenter cannot switch it on.

A seasonal slide (passes the checker):

```yaml
  - id: "holiday-gifts"
    layout: "bullets"
    title: "Gift subscriptions for the holidays"
    show_from: "2026-11-15"
    show_until: "2026-12-31"
    optional: true
    items:
      - "A gift subscription carries the message to a sponsee, a newcomer or a family member"
      - "A group can send one to a treatment center, a jail or a public library"
      - "The official stores have gift subscriptions in print and online"
    minutes: 1
    notes: |
      SAY: Around the holidays, many members give a Grapevine or a La Viña subscription as a gift: to a sponsee, to a newcomer, or to a family member who wants to understand AA. Some groups send one to a treatment center or a jail.
      FACILITATOR TIP: This slide is in the show only from November 15 to December 31; the player leaves it out at other times.
```

The real price heads-up of `committee-meeting.yml` uses both conditions: it shows while AA Grapevine's notice is
current, and never after December 31, 2026, even if a later notice starts:

```yaml
  - id: "price-heads-up"
    layout: "table"
    title: "Heads-up: new prices from January 1, 2027"
    when: "price_notice"
    show_until: "2026-12-31"
```

Its past-tense follow-up, "New prices since January 1, 2027" (`prices-since-january`, a block of its own just
before "Special offers"), uses dates only, and the prices of the day ({live:price_gv_print} …, the new ones from
January 1, 2027): it shows from January 1 through March 31, 2027, after the notice too. The no-speaker version names
it in its `only` list, so it is in both versions. The two slides are never in the show together: the heads-up
ends on December 31, 2026, and the follow-up starts the next day.

```yaml
  - id: "prices-since-january"
    layout: "table"
    title: "New prices since January 1, 2027"
    optional: true
    show_from: "2027-01-01"
    show_until: "2027-03-31"
```

A slide that comes and goes by date moves the start of every slide after it, so the times an agenda works out
(`from`) move too. In a deck with such an agenda, keep a dated slide after the slide of the agenda's last row, or
write the agenda without `from` — the welcome for Panel 77 has no agenda for that reason (its GSR/DCM orientations'
slide leaves the show after January 31, 2027). `tests/test_presentations_core.py` checks the full version's agenda
times on the day it runs.

Mistakes: `show_until must be a quoted "YYYY-MM-DD"`, `show_from is after show_until`,
`when: "price_notice" is the only condition`.

### 3.14 Facilitator pages and handouts

- `facilitator: true`: a page for the presenter, never projected. It is listed in **Customize → Prepare** with the
  handouts, and can be viewed and printed there. No `minutes`. A `checklist: true` page has tick boxes whose ticks
  stay on the device. The orientation workshop has two: `before-you-present` and `sixty-minute-plan`.
- A facilitator page with `layout: "text"` also has a **Copy** button there: it puts the page's `body` on the
  clipboard as plain text, line by line (an empty line between paragraphs), with its `{live:…}` facts as they are
  when Copy is pressed and the presenter's blanks filled in (an empty one as `[hint]`; a `notes_only` blank, like the
  first name, never: it copies as `[hint]`); bold and italic marks go, and
  a link keeps only its words, so a page made to be pasted writes its web addresses out in full
  (`https://www.aagrapevine.org/carry-the-message`, `{live:site_url}`). The Grapevine Meeting's `chat-message` is
  one: the links and dates its chair pastes into the Google Meet chat. A browser that doesn't let the page copy
  says so ("Press View, select the message and copy it"): then **View** the page, select its text and copy it.
- `handout: true`: a page printed for the participants (**Prepare → Print**). On a facilitator page it is printed
  only; on a slide of the show it is shown AND printed (the writing workshop's `checklist` slide).
- `print: "portrait"`: on a handout, prints the page upright (otherwise sideways).
- `lang: "es"`: a handout written in Spanish (the writing workshop has four: `planificador-1`, `planificador-2`,
  `lista-de-revision`, `enviar-a-la-vina`).

Printed facilitator pages keep their notes (the instructions); printed handouts never do.

Real example (`orientation-workshop.yml`, start of `before-you-present`):

```yaml
  - id: "before-you-present"
    layout: "bullets"
    checklist: true
    facilitator: true
    eyebrow: "Facilitator"
    accent: "navy"
    title: "For facilitators: before you present"
    items:
      - "Fill every item in square brackets, on the slides and in the notes: {ui:customize} → {ui:your_details}"
      - "Look over “This month” ({slide:this-month}), “Themes and deadlines” ({slide:deadlines}) and “Coming up” ({slide:coming-up}): they stay current by themselves"
```

In the 60-minute version, `coming-up` is left out, so that last point reads "… and “Coming up” (not in this
version): they stay current by themselves".

### 3.15 The checker's rules

The checker is `check_deck` in [`tests/test_presentations.py`](../tests/test_presentations.py). The build runs its
twin, `checkDeck` in [`eleventy/filters/presentations.js`](../eleventy/filters/presentations.js), so both stop on
exactly the same things. The messages below are real.

| Rule | Fails | Message | Fix |
|---|---|---|---|
| Wording: no classroom or robot words | `"Why we are here: a short training"` | `the word 'training' breaks the site's wording rules (…)` | "workshop", "session", "shared with me" |
| Attraction, not promotion | `"Subscribe now: last chance before prices go up"` | `sounds like selling ('Subscribe now') — describe, never sell` | describe: "The official stores have gift subscriptions" |
| Only service e-mail addresses | `someone@example.com` | `e-mail 'someone@example.com' — only service addresses (aagrapevine.org, aalavina.org, aa.org, neta65.org)` | `{live:email}` or an official address |
| Only toll-free or published phone numbers | `214-555-0142` | `a personal-looking phone number '214-555-0142' (…)` | a `{live:…}` key, or leave it out |
| Known tokens only | `{live:gv_issue_theme}` | `unknown {live:gv_issue_theme}` | a key from [3.9](#39-facts-that-stay-current-live) |
| Blanks must exist | `{fill:venue}` | `{fill:venue} is not in fillins` | add the blank, or fix the key |
| A first name only in the notes | `{fill:first_name}` on a slide | `{fill:first_name} is notes_only (never on a slide)` | move it to `notes` |
| Slides named by `{slide:…}` must exist | `{slide:this-months}` | `{slide:this-months} — no such slide` | fix the id |
| A version's slides must exist | a renamed slide still in `hide` | `presets[1].hide: no slide 'milestones'` | update the list |
| Facilitator pages are never in a version | `before-you-present` in `hide` | `presets[1].hide: 'before-you-present' is a facilitator slide (never in the show)` | take it out |
| Unique ids | a copy of `pay-their-way` (slide 12) pasted right after it | `slide 13: duplicate id 'pay-their-way'` | rename one |
| Lengths | a slide of 45 minutes | `slide 33 (break): minutes (0.25–30) required` | 30 at most; split the slide |
| The deck adds up | deck `minutes: 45`, slides 88 | `the slides' minutes add up to 88, the deck says 45` | the full version must be 75–125 % of `minutes` |
| Each version adds up | `visit` too short | `version 'visit': its slides add up to 12 minutes, it says 20` | 70–130 % of the version's `minutes` |
| The disclaimer stays | no text says it | `no slide says "Not an official AA Grapevine, Inc. presentation" (keep it, as in the deck)` | keep the line somewhere in the deck's text |
| Live options | `filter: "assembly"` | `options.filter all \| workshops \| neta \| calendar \| assemblies` | `"assemblies"` |
| Live limits | `limit: 30` | `options.limit 1–24` | 24 at most |
| Colours | `accent: "blue"` | `accent one of ['grape', 'gv', 'lv', 'navy', 'vine']` | `gv` is the blue |
| Deck colour | `tone: "green"` | `tone: one of ['grape', 'gv', 'lv', 'vine']` | `vine` is the green |
| The file name | `id: "orientation"` in `orientation-workshop.yml` | `id 'orientation' must be the file name 'orientation-workshop'` | make them match |
| A version that does not exist | `version_notes: { sixty: … }` | `version_notes for an unknown version 'sixty'` | use a preset id |
| Fields a version may change | `version_fields: { short: { minutes: 1 } }` | `version_fields.short: 'minutes' is not a field a version can change on a 'agenda' slide` | use `version_minutes` |
| `print` needs a handout | `print: "portrait"` alone | `print is for a handout page (handout: true)` | add `handout: true` |
| No minutes on a facilitator page | `minutes: 2` | `a facilitator slide has no minutes` | remove it |
| An unused allowance | `allow_words: ["teach"]` with no "teach" | `allow_words 'teach' is not used on this slide (remove it)` | remove it |

The banned words (in slides and notes, any capitals): PDF(s), crawl…, scrape…, robot(s), bot(s), automatically,
automáticamente, lesson(s), lección/lecciones, trainer(s), training, quiz…, course(s), curso, curriculum,
class(es), clase(s), teach…, taught, enseñ…, capacitación, job(s). Pushy phrases: "before prices go up / rise /
increase / change", "subscribe now / today", "hurry", "last chance", "don't miss out", "limited time",
"act now". A quotation (`quote` of a `quote` slide) and the `sources` of a `credits` slide are exempt. Elsewhere, a
slide that quotes a source word for word may list the word in `allow_words` (say why in a `#` comment):

```yaml
    allow_words: ["taught"]   # the Big Book's own words, quoted word for word
```

### 3.16 Common edits, step by step

#### A. Change a slide's words

See the [quick start](#2-quick-start-change-the-words-on-a-slide). Two things to watch:

- If the slide has `version_fields`, the same words may also be in a version's own copy: change both
  (the comments above such slides say so).
- If you change a fact by hand ("Every 3rd Wednesday"), see G below: most facts should be `{live:…}` keys.

#### B. Leave a slide out

| You want | Do this | What happens |
|---|---|---|
| Gone for good | Delete its block, then see D | It disappears for everyone; presenters' own edits of it are dropped. |
| Out of one version only | Add its id to that version's `hide` (or take it out of an `only` list) | The other versions keep it. |
| Off unless a presenter wants it | `starts_off: true` (and `optional: true`) | Not in the show and not counted; a presenter turns it on in Customize → Slides; a version with `only` can list it. |
| Off after a date | `show_until: "2027-01-31"` | It leaves the show by itself after that day. |
| For the presenter, never projected | `facilitator: true`, delete its `minutes:` line (and any `optional` / `starts_off`), and take its id out of every version's `hide` and `only` | It moves to Customize → Prepare. |

Real example of the third row (`committee-meeting.yml`): the slides `topic-of-the-month` and `topic-sharing` have
`starts_off: true`, and the version `no-speaker` ("No guest speaker") lists them in its `only` list, so choosing
that version shows them; the AA Preamble (`preamble`) starts off too, and no version lists it.

> **Note:** a presenter's own switch wins over the version. If a presenter had turned a slide on in
> Customize → Slides, it stays on for them even after you give it `starts_off: true`. The date rules
> (`show_from`, `show_until`, `when`) and `facilitator` always win.

#### C. Add a slide

1. Find a slide of the same `layout` and copy its whole block (from its `  - id:` line to the line before the next
   one).
2. Paste it where the new slide belongs.
3. Give it a **new** id: lowercase letters, digits and dashes, not used in the file (`group-ideas`).
4. Write its title, its fields, its `minutes` and notes of at least 25 words.
5. Versions: a version with `hide` shows it at once (add the id to `hide` if it should not); a version with `only`
   shows it only if you add the id.
6. Run the checker, or commit and watch Code check.

What happens: it appears in its place for everyone, also for presenters who changed the order of the slides on their
device. The card's slide count goes up by one, and the numbers of the slides after it go up by one (every
`{slide:…}` follows by itself).

#### D. Remove a slide

1. Delete its block.
2. Take its id out of every version's `hide` and `only`.
3. Search the file for the id: every `{slide:<id>}` and every agenda row with `from: "<id>"` must go or change.
4. Run the checker: it names anything left behind (`presets[1].hide: no slide '…'`,
   `{slide:…} — no such slide`, `from — no slide '…'`).

#### E. Move a slide

Move its whole block. `{slide:…}` numbers and agenda rows with `from` follow by themselves. Two side effects: a slide
moved into another part takes that part's eyebrow ("Part 4 · …") and colour, unless it has its own; and if it moves
past an agenda row's `from` slide, update that row's written `time` (see F).

#### F. Change a slide's length

1. Change `minutes:` (and `version_minutes:` if a version has its own length).
2. Check the sums: the full version must stay within 75–125 % of the deck's `minutes`, each version within 70–130 %
   of its own.
3. Update the written `time` of the agenda rows that come after the slide, so they match what the player now shows.

Example: in `orientation-workshop.yml`, change `two-magazines` (in Part 1) from `minutes: 1.5` to `minutes: 2.5`.
The checker still says OK and the site still builds, but the agenda rows that come after it move one minute later
in the player (0:24 → 0:25, 0:36 → 0:37 … 1:08 → 1:09), and Code check turns red: the test
`tests/test_presentations_core.py` ("the full version's computed agenda times are the ones the deck's author
wrote") fails until you change those `time:` values in the slide `plan`. The slide has no `version_minutes.short`,
so the 60-minute rows (in the `plan` slide's `version_fields`) move too (0:18 → 0:19 …); the test does not check
them, but update them as well so the record stays true.

#### G. A meeting day or time changed

The `{live:…}` facts follow `config/site.yml` by themselves (`meeting:` for the committee, `recurring_events:` for
the booth and La Viña's workshop; see [Settings](settings.md)). But some sentences in the decks were typed by hand.
After such a change, search each deck file for `Wednesday`, `Saturday`, `Thursday`, `5:30`, `five`, `seven` and
`p.m.` (and `PM`, `7:`, `eight`), and fix what you find, in the slides and in the notes. Real examples:

| File, slide | Typed by hand |
|---|---|
| `orientation-workshop.yml`, `coming-up` (its `intro`) | "Every 1st Wednesday: our Grapevine Meeting · Every 3rd Wednesday: Area GV/LV committee, both on Google Meet, {live:meeting_time} · Every 2nd Saturday: GV/LV booth at CityWide Dallas, 5:30 – 7:30 PM" |
| `orientation-workshop.yml`, `month-at-a-glance` | the rows "1st Wednesday", "3rd Wednesday" and "Usually the 4th Thursday" |
| `orientation-workshop.yml`, `district-and-area` | "3rd Wednesday, {live:meeting_time}", "1st Wednesday: our Grapevine Meeting, online" |
| `orientation-workshop.yml`, `thank-you` | "Our committee meets every 3rd Wednesday, {live:meeting_time}, on Google Meet." |
| `committee-meeting.yml`, `next-meeting`, `open-meetings`, `coming-up` | "Every 3rd Wednesday · …" and "Usually the 4th Thursday, …"; in the notes "third Wednesday", "at seven", "second Saturday … from 5:30 to 7:30 p.m.", "first Wednesday" |
| `committee-meeting.yml`, the guest speaker's and the topic's slides, `welcome`, `part-1`, `agenda`, `sharing`, `responsibility`, `parking-lot`, and the paperwork | the evening's plan: 7:02, 7:22, "done by 7:30", 7:30 to 8:00, "After 8:00: the parking lot" (and the agenda's typed times) |
| `grapevine-meeting.yml`, `card`, `welcome`, `seventh-tradition`, `announcements`, `before-we-close`, `chat-message` | "the first Wednesday of each month at 7:00 PM Central" (and the card's "first Wednesday of the month", in English and Spanish); "every 2nd Saturday, 5:30 to 7:30 PM"; "every 3rd Wednesday"; "on the 2nd Saturday, … the 3rd Wednesday, and back here on the 1st Wednesday of next month"; the chat message's "every 2nd Saturday, 5:30–7:30 PM, Lovers Lane United Methodist Church", "every 1st Wednesday", "every 3rd Wednesday"; in the notes "first / second / third" Wednesday or Saturday, "from 5:30 to 7:30 PM", "Lovers Lane United Methodist Church", "at seven", "7:00 PM" |
| `grapevine-meeting.yml`, `title`, `how-it-works`, `last-shares`, `before-the-meeting`, and each TIP (timekeeping) line | the hour's plan: "by 6:50 PM Central", "at 7:00", "at about 7:50", "by 8:00" ("by eight"), and the TIP lines' times (7:05 to 7:08 … 7:55 to 7:57) |
| `information-workshop.yml`, `lv-workshop` | "Usually the **4th Thursday**", and "fourth Thursday" in its notes |

Where the sentence allows it, use the fact instead: "Our committee meets {live:meeting_rule}, {live:meeting_time},
on {live:meeting_platform}." reads "Our committee meets every third Wednesday of the month, 7:00 – 8:00 PM Central
time, on Google Meet."

> **Note:** the booth's hours in the `coming-up` intro contain invisible characters (no-break spaces and a word
> joiner after the dash) that keep "5:30 – 7:30 PM" on one line. If you retype them, the line may break after the
> dash on a narrow screen; that is all.

#### H. A new PowerPoint copy, a new panel

- A new `.pptx` in `2027-2028_Panel77_GVLV/slides` whose title is the deck's `drive_title` becomes the card's
  "PowerPoint copy" at the next run (the newest one wins). Renamed the file? Change `drive_title` to the new title.
- A new Panel folder in the Drive changes `{live:panel}` in every footer at the next run. Nothing to edit here.

#### I. Spanish words in an English slide

Mark them, so screen readers read them in Spanish:

```yaml
      - heading: "{lang:es}Reunión Abierta de La Viña{/lang}"
```

A slide written entirely in Spanish (a handout for Spanish speakers) takes `lang: "es"` instead. The notes stay in
English; a Spanish sentence in them is marked the same way:
`{lang:es}EN ESPAÑOL: Escribe tu historia con tus propias palabras.{/lang}`.

#### J. Point people to a page with a QR code

On the closing slide: `qr: "/contribute/"`. As a slide of its own: a `live` slide of kind `qr`
([3.10](#310-live-slides-layout-live)). Write the page from its first slash; the code holds the full address with
`/aagrapevine/`.

### 3.17 Presenting: the player, keys and presenter view

Each card has **Present** and **Customize**, a **More** menu (Presenter view · PowerPoint copy · Reset to the
original, which appears once there is something to reset) and four **Print** buttons. Present opens the player over
the page.

| Key | Does |
|---|---|
| → ↓ Space Page Down | next slide (a clicker works too) |
| ← ↑ Shift+Space Page Up | previous slide |
| Home / End | first / last slide |
| a number, then Enter | go to that slide |
| N | speaker notes |
| O | overview (all the slides) |
| C | Customize |
| P | presenter view |
| B (or .) | black screen (press again to show the slide); it takes Google Drive's player away (its sound too: the poster and Play come back) |
| K | on a video or audio slide: show Google Drive's player, as the slide's Play button does (from the presenter view: on the room screen), and give it the keyboard (on the room screen). Nothing more: Drive's player is another site's page, which no key of ours reaches |
| F | full screen |
| Esc | closes a menu, the overview or Customize first, then the player |

On a touch screen: swipe, or tap the slide (its left third goes back, the rest goes on). The page's "How presenting works" box
(`/orientation/#presenting`) lists the same.

**Presenter view** opens a second window for the presenter's own screen: this slide and the next, the notes in
large type, a timer, the clock, and a pace line ("On time", "About 2 min behind"). Either window moves both. If the
browser blocks the second window, the player offers "Presenter mode in this window".

**Videos and recordings** (since November 29, 2026: **Google Drive's own player**, the owner's choice — Drive
refuses its files to a `<video>` or `<audio>` on another site, which is what the slides used before). On the room
screen a `video` or `audio` slide shows the poster, its title, the part's times ("From 2:30 to 4:39") and a big
**Play** button in the deck's language; nothing is fetched from Google until Play. Play (the button, a click on the
poster, or K) puts Drive's player — an `<iframe>` of `https://drive.google.com/file/d/<id>/preview?autoplay=1`, with
`#t=<start>` for a video's later part — in the poster's place and, once Drive's page has loaded, gives it the
keyboard (`focusPlayer`: focused before Drive's page is there, the iframe would be our page's active element while
Drive's page hears no key; tested in Chrome on November 29, 2026). A key that still comes to the slides — while Drive's
page is loading, for example — never turns the slide nor takes the player away (`onKey`, since December 24, 2026): it
is lost, and the next one is Drive's. To get the keyboard back, click beside the slide or on an empty part of the bar
under it (Tab and Shift+Tab stay among Drive's own controls once its page has loaded). Drive's video player starts by
itself at the part's start (tested in Chrome on November 29, 2026); Drive's audio player waits for its own Play. Nothing
on our page can pause, move or caption Drive's player, so:

- **the presenter stops it**: each media slide's notes say where ("Pause it at 3:10, right after '…and lots more'"),
  and the presenter view shows the part's start and stop in large type ("Starts at 2:30 · Stop at 4:39");
- **a slide's `cut`** is the safety net for a part whose next words must not reach the room (the booth visit's and
  the history deck's Part 1 of AA's Twelfth Step Tools: the next sentence names the Preamble's writer): the room
  screen takes Drive's player away by itself `cut − start` seconds after Drive's page has loaded in the slide
  (`cutCount`, `cutPlayer`; at the latest 15 seconds after Play) — Drive's video starts the part a moment after that
  (0.2–0.4 s, measured in Chrome on November 29, 2026; its page took 7 to 9 seconds, so a count from Play cut the part
  before its pause) —, the poster says "This part is over.", the presenter view's times end with "· Gone by itself at
  about 1:26" and it says the room screen took the player away;
- **the presenter view** never shows Drive's player: its row says "Play and stop it on the room screen", the times,
  and "Google Drive's player is on the room screen: press its Play there if it hasn't started, and stop it there"
  once it is there; its one button, "Show the player on the room screen" (and K), shows it there — that is all it
  can do. With one window only, the slide is the room screen (its row says "on the slide");
- **while Drive's player has the keyboard**, the arrow keys, Space and a clicker go to Drive's page, not the slides
  (they don't pause it — Drive's own pause button does; tested in Chrome: Space reaches Drive's page, the video plays
  on, the slide stays): click outside it first — the presenter view, or the bar under the slide;
- **captions**: Drive's own, with the CC button in its player (Drive makes them for our two videos); our `.vtt`
  files show there only once added to the Drive file (⋮ → Manage caption tracks);
- a slide change, the black screen (B) and closing take Drive's player away, its sound with it (the poster and Play
  come back). With no internet the slide shows its fallback at once — why, a QR code and links to its Drive page and
  its YouTube copy — and the presenter view says it can't play; when Drive itself refuses, its own player says so.

**Link options** (handy in an e-mail or a calendar invitation):

| Address | Opens |
|---|---|
| `/orientation/?present=committee-meeting` | the deck, at its first slide |
| `/orientation/?present=committee-meeting#slide-12` | the deck at slide 12 (while a deck is open, the address keeps its slide, so a reload resumes there) |
| `/orientation/?present=committee-meeting&mode=customize` | the deck with Customize open (the card's Customize button) |
| `/orientation/?present=committee-meeting&mode=presenter` | the presenter view |
| `/orientation/?present=committee-meeting&mode=overview` | the overview |

The same work under `/es/orientation/`.

### 3.18 Printing

Every print is the presenter's **current version**: their version, their switches, edits, added slides and details.

| Mode | Button on the card | What prints |
|---|---|---|
| Slides | Slides / Diapositivas | one slide per page, landscape |
| Slides with notes | With notes / Con notas | each slide with its speaker notes and TIME line |
| Handout for participants | Handout / Hoja | three slides per page, each beside lines for notes |
| Speaker script | Script / Guion | the notes only, under each slide's number and title; the heading gives the version and the slide count ("Speaker script · Full workshop (about 90 minutes) · 59 slides"), and the length too when the version's name does not say it ("Speaker script · 60-minute version · 48 slides, about 60 minutes") |

Where: the four buttons on each card, the player's **Print** menu, and the "Print or save a copy" box under the
cards (pick the presentation and the mode). The facilitator pages and handouts print from **Customize → Prepare**:
one page at a time, or all at once (in the writing workshop: "Print the 8 handouts" and "Print all 13 pages").
The browser's print window can also save it as a
document; its name is then "<short name> – <what> – <date>", such as
"Information Workshop – Handout for participants – 2026-10-02". On paper nothing scrolls, so an over-long slide is
printed smaller. A video or a recording prints as its poster card (its picture, title, length and credit, where it
plays from and a QR code of its Drive page), never as a player; the newest issues' covers print beside their slide.

Without JavaScript the page cannot print a deck; it offers the PowerPoint copies instead (while the decks' `drive_title:` lines are comments, it only says that printing needs JavaScript).

### 3.19 What presenters can change on their own device

Everything below is kept in the presenter's browser (localStorage) and is **never sent anywhere**. Another
computer, another browser or a private window does not have it.

| Customize tab (Spanish) | What the presenter can do |
|---|---|
| Version (Versión) | Pick a version. Their own changes stay on top of any version. |
| Slides (Diapositivas) | Turn slides on or off, drag them into another order (or Move up / Move down), Show all, Original order. Badges say why a slide is special: Optional, Yours, Edited, Updated, Facilitator, Not today, Handout (Prepare also marks a Checklist). |
| Edit (Editar) | Change the words of the slide on the screen: its title, small line, the layout's fields, highlighted box, sources line, minutes and notes. `{fill:…}`, `{live:…}`, bold, italic and links work. "Reset this slide to the original" undoes it. |
| Add (Agregar) | Add their own slide after the current one: Title and points, Text, Section break, or Discussion question (up to 60 per deck). Marked "Yours". |
| Your details (Tus datos) | Fill in the blanks, grouped by slide. |
| Prepare (Preparar) | The facilitator pages and handouts: view, tick, print; a page of text for the presenter also has Copy (the Grapevine Meeting's chat message, [3.14](#314-facilitator-pages-and-handouts)). |
| Agenda & notes (Agenda y notas) — the committee meeting only | The chair's agenda e-mail, reminder and draft notes, made from Your details; Start next month ([3.22](#322-the-chairs-paperwork-agenda--notes)). |
| Save & share (Guardar y compartir) | Save my version (.json), open a saved version, print, Reset to the original. |

Under each card, a status line sums it up: "Changed on this device: version “60-minute version”, 3 slides hidden,
2 edited. · Last shown: slide 12 of 48 · Resume" (Resume opens the deck at that slide).

**When the committee changes the deck.** Presenters' changes are kept **by slide id**:

| Committee change | What a presenter who changed that deck sees |
|---|---|
| Edits a slide the presenter had **edited** | A notice ("The committee updated a slide you had changed"), the badge "Updated", and on the slide "Changed since you edited it": **Use the new version** or **Keep mine**. (Any change to that slide's block in the file counts: its words, minutes or notes, even its colour or dates.) |
| Edits a slide the presenter only switched on or off | Nothing special: the switch stays, the new words show. |
| Adds a slide | It appears in its place, also inside the presenter's own order. |
| Deletes a slide | It disappears; the presenter's edits of it are dropped. |
| Changes a slide's `id` | For the presenter it is a new slide: their edits of the old id are dropped. |
| Renames the deck file | Their whole version of that deck is no longer found. |

**Save my version.** Customize → Save & share → **Save my version (.json)** downloads a small file named like
`orientation-workshop-my-version-2026-10-03.json` (the day it is saved, on the computer's own clock): the version,
switches, order, edits, added slides, details and
ticks. **Open a file…** on another computer puts it in place (it can be undone). The file is checked strictly: a file
from another deck, a broken or very large file, or one with web code in it is refused with a reason ("It belongs to
another presentation", "It contains web code, which these presentations never take" …). It is also the way to hand
a prepared version to the next presenter.

**Reset.**

| Reset | Where | Removes |
|---|---|---|
| One slide | Customize → Edit → Reset this slide to the original | that slide's edits (in every version) |
| One deck | the card's **More → Reset to the original**, or Customize → Save & share | that deck's version, switches, order, edits, added slides, its own details and ticks (the shared details, like the service position, stay) |
| All of them | **Reset all 5 to the original**, under the cards (it appears only once something was changed on this device) | everything, the shared details too |

Resetting a deck or all of them asks first. Every reset then offers **Undo** for 10 seconds.

If the browser cannot store anything (some private windows), the player says once: "This browser isn't keeping your
changes … To keep them, save your version (Save & share)."

### 3.20 Offline

- A deck opened once online also opens offline: the browser keeps a copy of its JSON file (the site's offline
  helper fetches it "network first", and uses the copy without a connection or after 6 seconds).
- **Save key pages for offline** (in the Aa menu) keeps `/orientation/` and every deck, even ones never opened.
- The facts in a kept copy still move on by the viewer's clock (the next meeting after tonight's, the new prices on
  their day), for as far ahead as the build knew. Past that, a fact says where to look ("see the Meetings page").
- A copy built more than 14 days earlier gets a notice once per visit: "The dates in this copy are from
  October 2, 2026. Open this page online to bring them up to date."
- Videos and recordings always need internet: they play from the committee's Google Drive, in Drive's own player,
  and are never kept by the site's offline helper (it leaves every other site alone). Offline, their slide shows the
  fallback with a QR code. Their posters are files of the site, kept like its other pictures.
- Without JavaScript nothing plays; the cards offer the PowerPoint copies (none while the decks' `drive_title:` lines are comments).

### 3.21 The JSON file

Each build writes one file per deck: `/orientation/presentations/<id>.json`, for example
`https://neta65.github.io/aagrapevine/orientation/presentations/orientation-workshop.json`. The player fetches it
when someone opens or prints the deck. It is the deck as written in the YAML file, plus what the build adds. It is
the same file for both languages, it is not a page (not in the sitemap, the search, the feeds or the digest), and it
is public: anyone can read the notes in it.

Trimmed real example (build of October 2, 2026):

```json
{
  "app": "gv-presentation", "schema": 1, "id": "orientation-workshop", "lang": "en",
  "title": "GVR and RLV Orientation Workshop", "short": "Orientation Workshop", "eyebrow": "Welcome",
  "footer": "NETA 65 Grapevine & La Viña Committee · {live:panel}", "minutes": 90,
  "built": "2026-10-02T23:40:50.636Z", "as_of": "October 2, 2026", "version": "3757da8073",
  "site": { "url": "https://neta65.github.io/aagrapevine/", "host": "neta65.github.io/aagrapevine" },
  "drive": { "view": "https://drive.google.com/file/d/…/view", "date": "2026-10-01" },
  "presets": [ { "id": "full", "label": { "en": "Full workshop (about 90 minutes)", "es": "…" }, "minutes": 90,
                 "hide": [], "only": null, "note": null }, … ],
  "fillins": [ { "key": "date", "label": { "en": "Date", "es": "Fecha" }, "hint": "Month DD, YYYY",
                 "default": "", "shared": false, "notes_only": false }, … ],
  "live": {
    "panel": "Panel 77 (2027–2028)",
    "meeting_next": { "value": "Wednesday, October 21, 2026",
                      "steps": [ { "from": "2026-10-22T01:00:00.000Z", "value": "Wednesday, November 18, 2026" }, … ],
                      "until": "2027-01-21T02:00:00.000Z", "fallback": "see the Meetings page" },
    "price_gv_print": { "value": "$36.00", "steps": [ { "from": "2027-01-01T06:00:00.000Z", "value": "$39.00" } ] },
    …
  },
  "slides": [
    { "id": "part-1", "layout": "section", "h": "8da8496f9a", "n_default": 7,
      "part": { "n": 1, "title": "Grapevine and La Viña basics" }, "accent": "gv",
      "eyebrow": "Part 1 · Grapevine and La Viña basics", "title": "Grapevine and La Viña basics",
      "number": 1, "subtitle": "AA's meeting in print, in English and in Spanish", "minutes": 0.25, …, "data": null },
    …
  ]
}
```

| Part | Meaning |
|---|---|
| `built`, `as_of` | When the build ran, and the day its facts were read (the title slide's "Current as of …"). |
| `version` | A fingerprint of all the slides: it changes whenever any slide changes. |
| `drive` | The PowerPoint copy found by `drive_title` (or `null`). |
| `live` | Every `{live:…}` key: a plain text, or `value` + `steps` (what it says from each moment `from`) + `until` (after which it says `fallback`). Times are UTC: `2026-10-22T01:00:00.000Z` is 8 PM Central on October 21. |
| `slides[].h` | The slide's fingerprint, from its YAML. When it changes, presenters who edited the slide see "Changed since you edited it". |
| `slides[].n_default` | Its number in the full version on the build day (`null`: not in that show, such as a facilitator page). |
| `slides[].part`, `accent`, `eyebrow` | Its part, the colour and the small line it shows, worked out from the `section` slides. |
| `slides[].data` | For a `live` slide: its rows (about a year of them) and its `limit` (the issues slide: this month's issues and, in `steps`, the next three months' from their 1st, each issue with its own `cover` or `null`); for a closing slide with `qr`: the QR code; for a `video` or `audio` slide: its media from `site.media` in the deck's language — `embed` (Google Drive's own player for it, `…/preview`), `view` (its Drive page), `youtubeUrl`, `poster`, `title`, `credit`, `issue`, `seconds`, `width` / `height`, `burnedIn`, the part it plays (`start`, `end`), its `cut` (or `null`) and a QR code of its Drive page (never the Drive's download address, nor the captions files: Drive's player shows the file's own). |
| `slides[].covers` | Only on a slide with `cover:`: the newest issue's cover of each magazine, as Home shows it — `src` (480 px), `src_sm` (256 px), `label`, `alt`, `credit`. |
| `paperwork` | Only in a deck with a `paperwork:` block (the committee meeting): the block's texts as written, plus `meetings` (the meetings the texts can be for: the last two held and the year ahead, each with its date in English and Spanish and its month), `time_es` and `committee_es` ([3.22](#322-the-chairs-paperwork-agenda--notes)). |

Tokens such as `{fill:…}` and `{live:…}` stay in the slides' texts: the player fills them in when it shows them.

**Use it to check a change:** after the run, open the file in the browser, press Ctrl+F and search for your slide's
id. If your words are there, the build has them.

### 3.22 The chair's paperwork (Agenda & notes)

Since October 2026 the **Grapevine and La Viña Monthly Committee Meeting** deck has one more tab in Customize:
**Agenda & notes** (Spanish page: **Agenda y notas**). The three workshops and the Grapevine Meeting do not have
it. It makes the chair's monthly texts from what is already typed in **Customize → Your details** (tonight's topic
on a night without a guest speaker, the volunteers wanted, the stories to mention) and from the site's own facts
(the meeting's date and time, its guest speaker, the Google Meet link and its code, the committee's e-mail). Since
November 2026 the committee meeting is not a business meeting, so there are no minutes to approve and no old
business: the third text (`minutes:` in the file) is short draft notes.

| Text | For which meeting | What is in it |
|---|---|---|
| **Agenda e-mail** (*Correo con la agenda*) | the **next** meeting, until it is over | a greeting; date and time; that meeting's guest speaker and topic (or the topic for sharing, when one is filled in); the Google Meet link and its code; the agenda's times, from the agenda slide in the version you chose (none chosen: the version the deck opens on for that meeting — on a meeting night after 8 PM that is already next month's, while tonight's slides stay on screen until midnight; its speaker row names that meeting's speaker); the second half (7:30–8:00) and what to bring; "Volunteers wanted" (the volunteer lines); the parking lot after the close; the "your name in the chat" / no-photos reminder; a signature with the committee's e-mail and the Meetings page |
| **Reminder** (*Recordatorio*) | the next meeting | a short note for an e-mail or a group chat: date, time, the Google Meet link and code, the guest speaker and topic (or the topic for sharing, when one is filled in), the second half and the parking lot in English, then a paragraph in Spanish (the date and time in Spanish, the Meet link and code, the guest speaker and topic in Spanish or the topic for sharing, the same line about the second half and "la reunión después de la reunión", "La reunión es en inglés", all AA members welcome) |
| **Draft notes** (*Borrador de las notas*) | the **last meeting held**, from the moment it starts | "DRAFT NOTES of the meeting, for the committee's records (this is not a business meeting: nothing to approve). Service positions and counts only: no names, phone numbers or email addresses, and no attendance list."; the chair by service position; "Attended: about ___ members (by district: ___)"; the opening, the guest speaker by service position and topic (never by name) or the topic shared on; the events and workshop requests, the volunteers, the stories mentioned, the sharing's highlights and the follow-ups (what · who · by when) as blanks (___) to finish by hand; the next meeting; "Closed with the Responsibility Statement; the parking lot followed." |

Each text has **Copy**, **Copy the subject** and **Open in my e-mail**. Open in my e-mail opens your own e-mail app
with the subject and the text and **no address**: put every address in BCC. A long text (the agenda, the notes)
is too long for some e-mail apps, so it is copied first and the e-mail opens with "(Paste the text here: it's on
your clipboard.)". If the browser does not let the page copy, no e-mail opens: a message says to select the text,
copy it and paste it into a new e-mail. The notes also have **Print**; the print window can save them as a
document, named with the meeting's date ("Monthly Committee Meeting – Draft notes – 2026-10-21").

A line whose details are all blank is left out, and so is a heading left with nothing under it ("Volunteers"
with no events), so a text never shows empty orange blanks. The guest speaker's lines are left out for a meeting with
no speaker listed (November 18 and December 16, 2026), and in the version "No guest speaker" (a speaker who can't
come: the texts then agree with that version's agenda, even before the website's list is changed). When the website lists a speaker
for that meeting but the version leaves them out (a "No guest speaker" kept from December), the panel says so above
the text, and "Start next month" goes back to "With a guest speaker" when the next meeting has one (its Undo too).
The other way round, when the website lists NO speaker for that meeting (November 18 and December 16, 2026) but the
version chosen is the first one, the panel warns too (the agenda's row then reads "Guest speaker: none at this
meeting") and names the version to choose, and "Start next month" switches to "No guest speaker" by itself when the
website lists no speaker for the next meeting (never for one only not listed yet; its Undo too). Either switch goes
back to no version chosen, so the deck follows the website's list from then on: "No guest speaker" for a meeting
with none, the first version again once a speaker is listed. A detail left empty beside a
filled one shows in [brackets], so you notice it.

**Start next month**, at the bottom of the tab, is pressed after the meeting, once the notes are drafted. The
committee meeting has nothing to carry over (no old business, no action items), so the tab shows no "Carry to next
month" box. It asks first. Then:

- the details that were for that one meeting are **cleared**: tonight's topic and its three lines, the volunteers,
  the stories mentioned;
- the **presenter** (shared by every presentation) is kept;
- the **week-before checklist** (Customize → Prepare) is unticked;
- the agenda and the reminder move on to the **next meeting date** at once, even if pressed before 8 PM on the
  meeting night; and the version follows the next meeting ("With a guest speaker" when it has one, "No guest
  speaker" when the website lists none). Pressed on December 16, 2026, tonight's "No guest speaker" stays on
  screen until midnight Central (the notice says so), and the agenda and the reminder already name January 20's
  guest speaker.

A deck whose `next_month` has `actions` and `old_business` rows (the sample deck in `tests/fixtures/presentations/`)
still shows tick boxes: the ticked items become next month's old business, and its `minutes_month` blank takes the
month of the meeting just held.

It can be undone: right away (the notice's **Undo**), and later with the button **Undo "Start next month"**, which
stays in the tab until the next meeting begins, also after the page is closed. After that the details are that
meeting's own, so the Undo is gone. It can be pressed once per meeting.

**The chair's month, in short.**

1. Right after the meeting: Customize → Agenda & notes → **Draft notes** → Copy or Print, finish the ___
   lines in your own document, then **Start next month**. Started too soon? Undo it before the next meeting
   begins.
2. About a week before the next meeting: **Agenda e-mail** and **Reminder** → Copy, or Open in my e-mail, every
   address in BCC.

Everything stays on the chair's device, in the same storage as Your details. Nothing is sent from the site, and no
e-mail address is ever stored. The texts are in English like the slides (the reminder adds its Spanish paragraph);
the buttons and explanations are in the page's language. The deck's own notes point to the tab (the title,
"Next meeting" and "Thank you" slides, and Customize → Prepare: "The week before each meeting", STEP 5).

**Where the words are.** In `committee-meeting.yml`, the block `paperwork:` between `fillins:` and `slides:`. Edit
it like a slide's words (keep the spaces at the start of each line), then run the checker
(`.venv\Scripts\python.exe tests\test_presentations.py config\presentations\committee-meeting.yml`). The comment
above `paperwork:` in the file sums up the rules below:

| Field | What it is |
|---|---|
| `agenda_slide` | the id of the `agenda` slide whose rows `{paper:agenda}` lists (`"agenda"`) |
| `speaker_slide` | the id of the guest speaker's first slide (`"speaker-intro"`): in a version that leaves it out ("No guest speaker", for a speaker who can't come) the texts name no speaker, whatever `meeting: speakers:` still says (the panel warns when the site lists one; "Start next month" goes back to the first version when the next meeting has a speaker) |
| `agenda`, `reminder`, `minutes` | each `{ subject: "…", body: \| … }`: plain text, in English like the slides; the subject on one line |
| `next_month` | what Start next month does: `clear` (the blanks it clears; `topic_*` = every blank whose name starts with `topic_`; never a blank shared by every deck), `untick` (checklist pages it unticks); optional, and not in the committee meeting since November 2026: `actions` (rows of blanks named `<row>_what`, `_who`, `_when`) and `old_business` (rows `<row>_item`, `_status`), both or neither, and `minutes_month` (the blank set to the month of the meeting held) |

Inside the texts: `{fill:…}` (never a `notes_only` blank), `{live:…}`, `{lang:es}…{/lang}` (a paragraph in
Spanish), and the paperwork's own facts: `{paper:meeting}` (the date of the meeting the text is for), `{paper:month}`,
`{paper:after}` (the meeting after it), `{paper:agenda}` (the agenda's rows, on a line of its own),
`{paper:meeting_es}` and `{paper:time_es}` (that date and the time in Spanish), `{paper:committee_es}` (the
committee's name as the Spanish pages give it: `site: committee_es` in `config/site.yml`), and that meeting's guest
speaker: `{paper:speaker}` (name and service position), `{paper:speaker_position}` (the notes: never a name),
`{paper:speaker_topic}`, and for a Spanish paragraph `{paper:speaker_es}` and `{paper:speaker_topic_es}` (the
position and topic in Spanish, `position_es` / `topic_es`, as `/es/meetings/` gives them) — empty for a meeting
with none, and a line whose `{paper:…}` facts are all empty is left out. In the paperwork the speaker keys
`{live:speaker_…}` (the agenda's rows) are that meeting's too. No `**bold**` and no `[label](link)`: an e-mail is
plain text, so write an address as it is (better: `{live:email}`). The slides' rules apply too (anonymity, wording,
no personal phone numbers or e-mail addresses). Real messages:

```text
committee-meeting.yml: paperwork.reminder.body: {fill:first_name} is notes_only (never in the paperwork)
committee-meeting.yml: paperwork.agenda.body: {paper:agenda} goes on a line of its own (in a body)
committee-meeting.yml: paperwork.next_month.clear: 'presenter' is shared by every presentation (never cleared)
```

A paperwork problem is a deck problem: it stops the build like any other ([4](#4-what-happens-after-you-save)). The
dates follow `meeting:` in `config/site.yml` (the rule and the skip dates) by themselves, like the slides. Rewording
a text is fine, but `tests/test_r12_u9_meeting.py` (classes `Texts`, `RealDeck`, `NextMonth`) checks the committee's
own block word for word: the Code check goes red until its expected words are changed too, and *Website update*
still publishes your words (those tests are in `CONTENT_TESTS`).

**Owner OK needed.** The texts were written by hand. Please:

1. Read the reminder's Spanish paragraph. Is "La reunión es en inglés" right to say? Should it also offer
   interpretation (for example "si necesitas interpretación, escríbenos a grapevine@neta65.org")? Nothing was
   added without your OK.
2. Check what Start next month clears and what it keeps (lists above). To change them, edit `clear:` in the YAML.
3. Read the agenda e-mail and the notes (November 2026: not a business meeting), especially "All AA members are
   welcome: GVRs, RLVs, GSRs, DCMs and anyone interested in the magazines", "From 7:30 to 8:00: coming events,
   workshop requests, special offers, magazine topics and GVR and RLV sharing", "After we close at 8:00, the
   parking lot: stay on for whatever is on your mind", "Opened with a moment of silence and the Serenity Prayer",
   "Closed with the Responsibility Statement; the parking lot followed." and "DRAFT NOTES of the meeting, for the
   committee's records". Say if the committee opens or closes differently.
4. Confirm that the notes go with the last meeting that has started (drafted before the meeting starts on the
   meeting day, they are for last month's meeting).
5. Glance at the Spanish names of the controls: "Agenda y notas", "Correo con la agenda", "Recordatorio", "Borrador
   de las notas", "Empezar el mes siguiente", "Abrir en mi correo", "Copiar el asunto" (CCO for BCC).

### 3.23 A presentation in Spanish

`taller-de-escritura.yml` (the writing workshop for La Viña), `orientacion-rlv.yml` (the orientation for new RLVs) and
`historia-grapevine-la-vina.yml` (the history of the two magazines, round 39) say `lang: "es"`, and so does
`taller-de-coordinacion.yml` (the chairing workshop for La Viña, round 52: written by hand beside
`chairing-workshop.yml` the same way, with the same four versions and minutes part by part). The history was written
by hand beside `history-grapevine-la-vina.yml` (the same seven parts and two versions, its own slides and times: La
Viña's video, La Viña today, its audio story); La Viña's two as follows. They were written by hand from `writing-workshop.yml` and `orientation-workshop.yml`: the same parts,
the same versions and timing (their `version_minutes` add up to the same plans: 118 and 87 minutes, 90 and 60), the
same slide ids where a slide matches one there, and La Viña first everywhere (its two-month rhythm, its themes, its
suggested topics, aalavina.org/comparte and manuscritoslv@aagrapevine.org, Graba tu historia, the Manual del RLV,
preguntas@aagrapevine.org). The deck-writing rules are in
[`config/presentations/README.md`](../config/presentations/README.md#a-presentation-in-spanish). What the code does
with `lang: "es"`:

| Where | What changes | The code |
|---|---|---|
| The checker | `lang` is `"en"` or `"es"`; a Spanish deck's line "No es una presentación oficial de AA Grapevine, Inc." counts as the disclaimer; a `TIEMPO:` line is refused like a `TIME:` one | `eleventy/filters/presentations.js` `checkDeck`, `DISCLAIMER`, `TIME_LINE`; `tests/test_presentations.py` (the same) |
| The deck's shape | `lang: "es"` on the deck and on every slide without its own; a part's eyebrow "Parte 3 · …" | `shapeDeck` (`PART_WORD`) |
| The facts | every `{live:…}` and every live slide in Spanish: dates (`H.fmtDate`, `dayLabel`), the meeting's rule and time (`recurrenceText(…, "es")`), issues (`issueLabel`), events (`normalizeEvents(…, "es")`), the weekly open meetings, the stores' offers, the Books of the Month, a price notice; La Viña's themes without their English gloss; the fallbacks in `FALLBACKS_ES` (and `NO_SPEAKER_ES`); links to the Spanish pages | `context(ctx, deck.lang)` → `c.lang`, read by `liveFacts` and `liveData` (an English deck's facts are exactly as before) |
| The player's words | "Datos al …", the TIEMPO line, "(no está en esta versión)", the live lists' heads, "Detalles por confirmar", "Código de acceso", the time card's "minutos", the printed pages' "Diapositiva 3 de 47" | `presentations-core.js` `ES` and `words(lang)`; `presentations.js` `W(deck)`, `deckLang(deck)`, `PRINT_WORDS` |
| Links to the site | a link or a resources card to a page of the site (`/contribute/`) shows and opens the Spanish page (`grapevine.neta65.org/es/contribute/`), on the English page too; an English deck's follow the page, as before | `presentations-core.js` `linkLang`, `linkOpts` (inside `inline`), `showUrl(url, host, lang)`; `presentations.js` `resources()`; `tests/test_presentations_spanish.py` `SpanishPlayer` |
| Language marks | every slide `lang="es"`, the notes `lang="es"`; "(in Spanish)" after the deck's name on the English page, "(en inglés)" only for an English deck on `/es/` | `presentations.js` `start()` (`[data-gvp-in]`); `macros/presentations.njk` |
| La Viña first | the slide of this month's issues shows La Viña's issue first, then Grapevine's (an English deck: Grapevine's first) | `presentations.js` `liveBlock`, `case "issues"` (`deckLang`) |
| The card | "Presentation in Spanish" on the English page (`orientation.pres_spanish`), no badge on `/es/` | `src/pages/orientation.njk` |
| Event pages | an event held in Spanish (`heldInSpanish`: tagged `la-vina`, or La Viña's own) links the Spanish deck of its kind — writing workshops `taller-de-escritura` (a recording workshop has its own deck, `recording-workshop`, in English), orientations `orientacion-rlv` — while it is in `presentations.decks`, else the English one; its card says "Presentation in Spanish" on the English page | `eleventy/event-pages.js` `deckEs` (`EVENT_KINDS`); `eleventy/event-page-model.js` `deckOf`; `macros/event-page.njk` |

Not in Spanish (on purpose): the chair's paperwork (only the committee meeting has it), Grapevine's themes and book
titles (as Grapevine writes them), and the names of the player's buttons in the notes, `{ui:…}`, which follow the
page's language as in every deck. A third Spanish deck needs no code: give it `lang: "es"`; to link it from an
event kind, give that kind a `deckEs`.

---

## 4. What happens after you save

1. **You commit a deck file to `main`** (on GitHub, or by pushing from the PC).
2. **"Website update" starts at once** (a push run). It is a quick run: it refreshes Google Drive, the bulletin,
   podcasts, the writers archive files and the daily quote, rebuilds the site's data, then builds the website
   **strictly** (`I18N_STRICT=1`)
   and publishes it. The deck files are read only by this build.
3. **A few minutes later the change is live.** A page may take up to about 10 more minutes to show it everywhere.
   Only one run goes at a time: if another run is going (the daily full run can take a while), yours waits for it.
   Two quick commits in a row are fine: the waiting run is replaced by the newest one, which has both.
4. **"Code check (tests and test build)" runs too** (for every change under `config/`): the offline tests,
   including the deck checker (`tests/test_presentations.py`), and a strict test build. It never publishes
   anything. A red ✗ there means the change broke a test; the live site is not affected by it.
5. **The presenters** get the new deck the next time they open it online (the file is always asked for fresh).
   A page that is already open keeps the old one until it is reloaded (closing and opening the player again is not
   enough).

**If a deck has a problem, the build stops.** Nothing is published, and the whole site stays as it was, with every
other update of that run held back too: new Drive files, bulletin posts, the day's facts. Every later run stops the
same way until the file is fixed. So fix it, or undo it (the file's **History** on GitHub → the commit before →
copy the old version back), soon.

Where to read the problem: **Actions** → the failed "Website update" run → the job "Build website" (called "Build &
publish website" before October 2026) → the step "Build the website". Look for a line like

```text
[presentations] config/presentations: 1 problem(s):
  orientation-workshop.yml: slide 5 (why-we-are-here) title: the word 'training' breaks the site's wording rules (…)
```

The same lines appear in Code check (job "Test build of the website", and the test `test_every_deck` in the job
"Python tests (offline)"). These problems are **not** shown on `/status/` or in the run summary.

**Safer for big changes: a pull request.** When you commit on GitHub, choose "Create a new branch for this commit and
start a pull request". Code check runs on the pull request and shows a green ✓ or a red ✗; the live site is not
touched until you merge. Merge only on a green ✓.

**Saving `config/presentations/README.md`** (or any other `.md` file) does not start "Website update": Markdown
files are documentation.

**The facts are refreshed by every build**: each push, the nightly full update (scheduled 4 hours early on purpose,
because GitHub starts timed runs late; lately it starts around 9:30 AM to 1:30 PM Central), the midday and evening
refreshes, and the Morning check's refresh. Between builds the player still moves each fact on by the viewer's
clock, from the `steps` in the JSON file. Where a fact's data comes from a source that only the full daily run reads (prices, the editorial
calendar, the weekly open meetings, the story lines), a change there shows up after that run
(see [Automatic sources](automatic-sources.md)).

---

## 5. Where it shows on the website

| Where | English | Spanish | What |
|---|---|---|---|
| GVR / RLV 101, "Presentations" | `/orientation/#presentations` | `/es/orientation/#presentations` | a card per deck, by `order` (a deck in another language than the page's says so: "Presentación en inglés", "Presentation in Spanish"): icon in the deck's `tone`, "About 60 minutes · 49 slides", the "Also:" line, title, summary, "Who it's for", the "Stays current" chips, the device's status line, the buttons |
| One card | `/orientation/#pres-<id>` | `/es/orientation/#pres-<id>` | — |
| The player | `/orientation/?present=<id>` (+ `&mode=…`, `#slide-N`) | `/es/orientation/?present=<id>` | the slides and notes (in the deck's language), Customize, presenter view; the controls in the page's language |
| "Print or save a copy" | under the cards | same | the four print modes for any deck |
| "Reset all N to the original" (N: the number of decks) | under the cards, only after a change on that device | same | — |
| "How presenting works" | `/orientation/#presenting` | `/es/orientation/#presenting` | keys, presenter view, versions, details, privacy, saving, offline, reset |
| The hero | the "Committee presentations" button and the "N presentations" figure | "Presentaciones del comité" | — |
| Home (`/`), "More on this site" | the **Presentations** card, since round 43 (its words: the key `orientation.nav_pres` — the same as this page's own button — and `home.pres_sub`) | `/es/`, **Presentaciones** | a link to `/orientation/#presentations` (a build without any deck file: a **GVR / RLV 101** card, to that page) |
| "A longer workshop?" | `/orientation/#facilitators` | `/es/orientation/#facilitators` | a card that names the orientation workshop's length (90 minutes, or 60) and links to its card |
| Documents | `/documents/?cat=slides`, the PowerPoint copy's card (none while the decks' `drive_title:` lines are comments) | `/es/documents/?cat=slides` | "Present on the web" → `/orientation/?present=<id>`, with "A fixed copy: the web version stays current and can be customized." |
| The data file | `/orientation/presentations/<id>.json` | the same file | [3.21](#321-the-json-file) |
| Offline | kept by "Save key pages for offline" | same | every deck's JSON file |
| An event's own page | `/events/<event>/`, *Useful links* (*Get ready* until round 54) | `/es/events/<event>/` | its first row (after the event's own agenda): the deck's name — a link to its card on this page, `/orientation/#pres-<id>` — and the button "Start the presentation" (`/orientation/?present=<id>`; "(in Spanish)" / "(en inglés)" beside it when the deck is not in the page's language) for the deck of its kind (`eleventy/event-pages.js` `KINDS`, `deck:`): a writing workshop `writing-workshop`, a recording workshop `recording-workshop` (before November 2026 the writing one, as "The closest presentation"), an information workshop `information-workshop`, a GVR/RLV orientation `orientation-workshop`, the Grapevine Meeting `grapevine-meeting`; an event held in Spanish, La Viña's Spanish deck of its kind instead (`deckEs`: a writing workshop `taller-de-escritura`, an orientation `orientacion-rlv`); only while that file is here; since round 54 on the page of an event that is over too, on a monthly series' own page, and on the committee meeting's dates page (`/events/series/committee-meeting/`: the `committee-meeting` deck, under its dates) |

**Not shown in**: the site search (it finds the GVR / RLV 101 page, never a deck or its slides), What's New, the RSS feed, the calendar feed (`/events.ics`), the monthly digest
e-mail, `/status/` and the Actions run summary. (The PowerPoint copies are Drive files: they appear on
the Documents page and in the search like any other file of the `slides` folder; see
[Photos, slides and reports](photos-slides-reports.md).)

> **Note:** the "A longer workshop?" card looks for the deck with the id `orientation-workshop`. Rename that file
> and the card disappears.

---

## 6. Going further: change the code

### 6.1 How a deck file becomes a presentation

```text
config/presentations/<id>.yml
  │
  ├─ src/_data/presentations.js ............ the `presentations` list every page can use; on GitHub (I18N_STRICT=1)
  │    └─ eleventy/filters/presentations.js    a problem stops the build, on a PC it is only a warning
  │         loadDecks  → reads every *.yml (as the Python checker reads YAML)
  │         checkDeck  → the rules (the twin of check_deck in tests/test_presentations.py)
  │         shapeDeck  → the card's fields, the slide count, the chips, and per slide: h, n_default, part, accent, eyebrow
  │
  ├─ src/pages/orientation.njk ............. the cards, "Print or save a copy", "How presenting works"
  │    └─ src/_includes/macros/presentations.njk   player(lang): the player's shell, its icons and its words (#gvp-config)
  ├─ src/pages/presentations-json.11ty.js .. one JSON file per deck: filter presDeckJson → deckJson
  │                                            (liveFacts, liveData, driveCopy) → /orientation/presentations/<id>.json
  ├─ src/pages/documents.njk ............... "Present on the web" on the PowerPoint copy (matched by drive_title:
  │                                            eleventy/filters/library.js `wd`; src/assets/js/library.js draws it too)
  └─ src/pages/sw.11ty.js .................. the JSON files in "Save key pages for offline"

In the browser:
  src/assets/js/presentations-core.js ...... window.GVP, the logic: versions, the clock, tokens, the presenter's
                                              version, "my version" files, reconciling an updated deck
  src/assets/js/presentations.js ........... the screen: the player, Customize, presenter view, printing
  src/assets/css/areas/presentations.css ... the look (class names start with gvp-)
```

### 6.2 Where things are (search for these names)

| File | Search for | What it holds |
|---|---|---|
| [`eleventy/filters/presentations.js`](../eleventy/filters/presentations.js) | `export const LIVE_KEYS`, `LIVE_KINDS`, `EVENT_FILTER_NAMES`, `LAYOUTS`, `STYLES`, `UI_KEYS`, `const BANNED`, `const PUSHY`, `PHONE_OK`, `EMAIL_OK` | the rules' lists |
| same | `export function checkDeck`, `function fieldProblems` | the checks, with their messages |
| same | `function shapeDeck`, `KIND_OF_KEY`, `KIND_ORDER` | the card's count and "Stays current" chips; parts, colours, eyebrows |
| same | `export const FALLBACKS`, `export function liveFacts` | every `{live:…}` value, and what it says when empty |
| same | `export function liveData`, `const EVENT_FILTERS` | the rows of each live slide |
| same | `function driveCopy`, `export function deckJson` | the PowerPoint copy; the whole JSON file |
| same | `function mediaProblems`, `function mediaData`, `function coverItem`, `function slideCovers`, `case "issues"` | videos and recordings (the checker's rules, their data from `site.media`), the covers (round 39) |
| [`eleventy/site-media.js`](../eleventy/site-media.js), [`eleventy/latest-issue.js`](../eleventy/latest-issue.js) | `siteMedia`, `latestCover` | a `site.media` entry as the pages play it (Google Drive's own player: `embed`); the newest issue and its cover, shared with Home |
| same | `PAPER_KEYS`, `function paperworkProblems`, `const paperMeetings`, `function shapePaper` | the chair's paperwork: the `{paper:…}` facts, the block's rules, the meetings the JSON carries ([3.22](#322-the-chairs-paperwork-agenda--notes)) |
| [`tests/test_presentations.py`](../tests/test_presentations.py) | `DECKS = (`, `LIVE_KEYS = {`, `LIVE_KINDS = {`, `EVENT_FILTERS = (`, `BANNED = re.compile(`, `def check_deck` | the Python checker: the same lists, kept in step |
| [`src/_data/presentations.js`](../src/_data/presentations.js) | `PRESENTATIONS_DIR`, `I18N_STRICT` | which folder is read; stop or warn (`PRESENTATIONS_MEDIA`: another media registry, `eleventy/filters/presentations.js` `mediaRegistry`) |
| [`src/pages/presentations-json.11ty.js`](../src/pages/presentations-json.11ty.js) | `permalink` | the JSON's address |
| [`src/pages/orientation.njk`](../src/pages/orientation.njk) | `id="presentations"`, `o101-pres-card`, `set modes`, `data-pres-reset="all"`, `"orientation-workshop"` | the cards, the print buttons, Reset all, the "A longer workshop?" card |
| [`src/assets/js/presentations-core.js`](../src/assets/js/presentations-core.js) | `var EN = {`, `var ES = {` | the words the player writes on slides and in the notes, in the deck's language (`words(lang)`): "Current as of {date}" / "Datos al {date}", "Details to be confirmed" / "Detalles por confirmar", "Online on {platform}", the TIME / TIEMPO line |
| same | `var LIMIT =`, `var LIMITS =`, `ADD_LAYOUTS`, `LAYOUT_FIELDS` | default list lengths; size limits; what Customize → Add and → Edit offer |
| same | `function current`, `function schedule`, `function agendaRows`, `function subst`, `function reconcile`, `function validateImport` | what is in the show; times; tokens; updated decks; imported files |
| same | `function paperMeetings`, `function paperText`, `function nextMonthPlan`, `function startNextMonth`, `function undoNextMonth`, `function lastStart` | Agenda & notes: which meeting a text is for, the texts, Start next month and its Undo (kept in the deck's stored state as `prev`) |
| [`src/assets/js/presentations.js`](../src/assets/js/presentations.js) | `function renderSlide`, `function buildPrint`, `OLD_COPY_DAYS`, `var UI =` | how each layout is drawn; the four print modes; the "old copy" notice (14 days); the `{ui:…}` names |
| same | `function mediaBlock`, `function mediaFacade`, `function loadPlayer`, `function focusPlayer`, `function cutCount`, `function cutPlayer`, `function dropMedia`, `function mediaCommand`, `function renderMediaBar`, `function coverFigure` | a video or recording on the stage: its poster and Play button, Google Drive's player in its place on Play (the keyboard in it once its page has loaded; taken away on a slide change, and at the slide's `cut`), its poster card and fallback; the presenter view's row (when to start and stop, whether the room screen shows Drive's player) and its messages to the room's window (`media` load, `media-state`); the covers |
| [`src/assets/js/presentations-core.js`](../src/assets/js/presentations-core.js) | `function mediaOf`, `function mediaTimes`, `function coversOf`, `function issuesAt` | what the player takes of a video's data (only Google Drive's own player, and the address it opens: `?autoplay=1#t=<start>`), what the presenter is told of the part it plays (start, stop, cut, drag), the covers, the issues slide by the viewer's clock |
| same | `function panelPaper`, `MAIL_MAX`, `function mailOut`, `function printPaper` | the Agenda & notes tab; the longest e-mail link it opens (1,800 characters for the whole `mailto:` link, subject and text once encoded — a space or an accented letter takes 3 or more, so the text that fits is well under 1,800); Open in my e-mail; Print |
| `src/_i18n/presentations.json` | `pres.` | every word of the player, English and Spanish |
| `src/_i18n/orientation.json` | `orientation.pres_` | the cards, the print box, "How presenting works" |
| `src/_i18n/committee.json` | `committee.docs.present_web` | the Documents page's button and its note |
| [`config/presentations/README.md`](../config/presentations/README.md) | `\| Key \| Example \|` | the table of `{live:…}` keys: a test reads it |
| [`tests/fixtures/presentations/sample-workshop.yml`](../tests/fixtures/presentations/sample-workshop.yml) | — | the main sample deck: a test wants it to use every layout, every live kind and every `{live:…}` key |

### 6.3 Example: add a new fact, `{live:meeting_note}`

Goal: a deck can write "{live:meeting_note}" and get "All AA members are welcome to attend. No registration
required.", from `note:` under `meeting:` in `config/site.yml`, so a change there reaches every deck. (The keys of
November 2026, `meeting_platform`, `meeting_link` and the guest speakers', were added the same way.) Six places, in
one commit:

1. **`eleventy/filters/presentations.js`**, search `export const LIVE_KEYS`, add the key after `"meeting_time"`:

   ```js
     "meeting_next", "meeting_day", "meeting_after", "meeting_month", "meeting_rule", "meeting_time", "meeting_note",
   ```

2. **Same file, function `liveFacts`**, search `out.meeting_time = mt.time;` and add a line under it:

   ```js
     out.meeting_note = clean(c.site.meeting && c.site.meeting.note);   // config/site.yml meeting: note
   ```

   (`clean` is the file's own helper: it gives "" when the setting is missing.) If the fact needs words for an empty
   value, add them to `FALLBACKS` (search `export const FALLBACKS`); this one does not.

3. **`tests/test_presentations.py`**, search `LIVE_KEYS = {`, add `"meeting_note"` to the set.
4. **`config/presentations/README.md`**, the table of keys: add a row. The last column is "—" (no fallback), or the
   fallback in quotes; the test `test_the_readme_lists_every_fallback` compares it with `FALLBACKS`.

   ```text
   | `meeting_note` | All AA members are welcome to attend. No registration required. (`config/site.yml`, `meeting: note:`) | — |
   ```

5. **`tests/fixtures/presentations/sample-workshop.yml`**: use `{live:meeting_note}` in one text (for example
   in the notes of its meeting slide). The test `test_the_main_sample_uses_everything` wants every key used there.
6. **Use it in a deck**: `takeaway: "{live:meeting_note}"`.

Nothing changes in the player: it fills in any key it finds in the JSON's `live` map. Because the key starts with
`meeting_`, a deck that uses it gets the "Committee meeting dates" chip (`KIND_OF_KEY`). Then run the tests
([6.8](#68-tests)).

A real one, added this way in November 2026: `store_offers` (the committee meeting's "Special offers"). Its value
changes with the days of the offers, so `liveFacts` gives it as a fact with steps (`storeOffers`, next to
`botmList`: one step at each offer's first day and at the midnight after its last), its fallback is in `FALLBACKS`
("see the Shop page"), and `tests/test_presentations_build.py` (`Facts.test_the_stores_offers`) checks the steps
on made-up offers. It has no chip.

### 6.4 Example: another presentation

The fifth, the Grapevine Meeting (`grapevine-meeting.yml`, November 2026), was added this way, and so were the four
after it, later in November 2026 (`welcome-panel-77.yml`, `booth-visit.yml`, `conference-prep.yml`,
`recording-workshop.yml`), and so were La Viña's first two Spanish decks (`taller-de-escritura.yml`,
`orientacion-rlv.yml`, with `lang: "es"`: [3.23](#323-a-presentation-in-spanish)), and in round 39 the two histories
(`history-grapevine-la-vina.yml` and its Spanish twin `historia-grapevine-la-vina.yml`, tested by
`tests/test_presentations_history.py`), and in round 52 the chairing workshop (`chairing-workshop.yml`, tested by
`tests/test_presentations_chairing.py`) and its Spanish twin for La Viña (`taller-de-coordinacion.yml`, tested there
too, `SpanishTwin`, and listed in `SPANISH` in `tests/test_presentations_spanish.py`).

1. Copy a deck (the small sample `tests/fixtures/presentations/sample-meeting.yml` is a good start) to
   `config/presentations/<new-id>.yml`. Set `id: "<new-id>"`, a new `order` (the next free one: with fifteen decks in
   December 2026, 1–15 are taken, so the next is 16; both checkers allow 1–99 — `order: a whole number 1–99` in
   `tests/test_presentations.py` and `eleventy/filters/presentations.js`), the titles, the card in both
   languages, the versions and the slides. Keep the line "Not an official AA Grapevine, Inc. presentation".
2. Run the checker on it.
3. **`tests/test_presentations.py`**: add the id to `DECKS = (` (`test_the_decks` wants exactly these files, each
   with its own `order`).
4. **`tests/test_presentations_core.py`**: search `{"orientation-workshop", "information-workshop",
   "writing-workshop", "committee-meeting",` and add the id (its real-deck test also takes every file of the folder).
5. **`config/presentations/README.md`**: add the file to the table at the top, and to [3.1](#31-the-files) here.
   A test of its own that reads the deck (as `tests/test_presentations_welcome_visit_prep_recording.py` does) judges
   the committee's files: list it in `scripts/ops/gate_tests.py` `CONTENT_TESTS`.
6. If events of a kind should link it ("Start the presentation" on their own page), set that kind's `deck:` in
   `eleventy/event-pages.js` `KINDS` (the recording workshop's is `recording-workshop` since November 2026), and
   update the kind's row in `tests/test_r37_spine.py` and `tests/test_r37_event_pages.py` (`EveryKind`).

What follows by itself: the new card, its JSON file, the number of presentations in the hero and in "Reset all N to
the original" (the player counts the decks: `pres.reset_all_note`, `_confirm` and `_done` take `{n}`), the shared
details ("Shared by every presentation"), the offline copy, and (with a `drive_title`) the PowerPoint link and the
Documents page's button. Check the cards' layout at a few widths: the grid of `src/assets/css/areas/orientation.css`
(`.o101-pres-grid`) draws them one per row, then two in a row from 1024px (an odd last card takes the whole row),
and three in a row on the widest screens (from 1800px at 100 % text).

### 6.5 Example: change what a fact says when it has nothing to say

In `eleventy/filters/presentations.js`, `FALLBACKS`:

```js
  meeting_next: "see the Meetings page on our website",
```

Then change the same key's last column in the README's table of keys (`"see the Meetings page on our website"`), or
`test_the_readme_lists_every_fallback` fails. Re-read the decks' sentences that use the key: the new words must read
well in them.

### 6.6 Example: the wording rules

The banned words and pushy phrases are written twice: `BANNED` and `PUSHY` in `eleventy/filters/presentations.js`,
and `BANNED` and `PUSHY` in `tests/test_presentations.py`. Change both the same way;
`tests/test_presentations_build.py` checks that the two checkers report exactly the same lines. For one slide that
quotes a source word for word, use `allow_words` instead ([3.15](#315-the-checkers-rules)).

### 6.7 Change the words of the buttons and cards

The player's words are `pres.…` keys in `src/_i18n/presentations.json`, the cards' words `orientation.pres_…` keys
in `src/_i18n/orientation.json`, each with `en` and `es`:

```json
  "orientation.pres_present": { "en": "Present", "es": "Presentar" },
```

A key missing altogether stops the strict build. A key that has its English but not its Spanish text does not stop it:
the Spanish page shows the English, and `tests/test_i18n_keys.py` turns Code check red. A button named in the notes
with `{ui:…}` follows by itself.
Some words are pinned by tests (for example `pres.reset_deck` must stay "Reset to the original" / "Volver al
original", and the player's words follow the same wording rules as the decks); a test that fails names the key.
See [Pages and code](pages-and-code.md) for the i18n files in general.

### 6.8 Tests

| Command (from the repository folder) | What it checks |
|---|---|
| `.venv\Scripts\python.exe tests\test_presentations.py config\presentations\writing-workshop.yml` | one deck, with readable messages |
| `.venv\Scripts\python.exe -m unittest tests.test_presentations -v` | the decks (exactly the files `DECKS` names, each with its own `order`), and the checker itself |
| `.venv\Scripts\python.exe -m unittest tests.test_presentations_welcome_visit_prep_recording -v` | the four decks of November 2026: the checker, their versions' minutes add up exactly, notes on every slide each version shows, their sizes, cards and agenda times; their facts (the guest speakers' keys, the Area's GSR/DCM orientations, the booth's codes against `config/site.yml` `links:`, the Conference's blanks, the story lines); the build's loader and their JSON; and a recording workshop's page linking `recording-workshop` (the Code check only: it reads the committee's files) |
| `.venv\Scripts\python.exe -m unittest tests.test_presentations_price_follow_up -v` | the committee meeting's 2027 price follow-up: in the show from January 1 through March 31, 2027 (the build's numbering and the player, by the viewer's clock), in both versions, with the prices of the day (the Code check only) |
| `.venv\Scripts\python.exe -m unittest tests.test_presentations_history -v` | round 39: the history of the two magazines, in English and in Spanish — the checker, both versions' minutes add up exactly (60 and 30), every slide shown has notes with a SAY / DI line and a SOURCES / FUENTES line, the agenda's times, the same seven parts and slide ids; the Statements of Purpose word for word with "© AA Grapevine, Inc.; reprinted with permission" ("reimpreso con permiso" in Spanish), the Preamble and the Responsibility Statement as the other decks give them; the fact base's resolutions, no member named, no restricted figure, no dropped claim on a slide; the committee's videos (their parts) and the newest covers as built (the Code check only: it reads the committee's files) |
| `.venv\Scripts\python.exe -m unittest tests.test_presentations_chairing -v` | round 52: the chairing workshop — the checker, its four versions add up exactly (75, 60, 30, 15) and so does its timing page, part by part; every slide shown has a SAY and a SOURCES line, and one TRANSITION in each version; its handouts; its four quotations word for word with their credit lines (P-16, Tradition Two, the Preamble as the committee meeting has it, the Responsibility Statement); the Statement of Purpose only named and linked; no unsupported claim; the review's fixes (the Conference question in every version, the safety rows, the licensing address, the run of show against the sample scripts, worksheet prompts that fit one printed line, the short version's part numbers, the visit's own questions); and its Spanish twin `taller-de-coordinacion` (`SpanishTwin`: the same versions, agenda times and minutes part by part, the same slide ids, a DI and a FUENTE line on every slide shown, only La Viña's Spanish readings quoted, La Viña first, the Conference question in every version, the English deck's notes linking it) (the Code check only: it reads the committee's files) |
| `.venv\Scripts\python.exe -m unittest tests.test_presentations_spanish -v` | the Spanish decks (La Viña's three and the Spanish history): their language, Spanish notes, versions (the same as their English sources'), register and quotations; the checker's language rules; the build's Spanish facts and the player's Spanish words; the event pages held in Spanish linking them (the Fort Worth workshop of December 12, 2026). In a real browser: `tests/browser/test_spanish_decks.py` |
| `.venv\Scripts\python.exe -m unittest tests.test_presentations_build -v` | the build side: the JavaScript checker gives the same lines as the Python one; the sample decks use everything; the JSON's shape; the facts at fixed dates; the README lists every fallback (builds the sample decks in a temporary folder) |
| `.venv\Scripts\python.exe -m unittest tests.test_presentations_core -v` | the player's logic: facts switching on time, versions, the clock and the agenda, tokens, presenters' versions, "my version" files, Reset; videos, recordings and covers (`MediaAndCovers`); and the real decks (every text shows, the numbering, the full version's agenda times, each version's length) |
| `.venv\Scripts\python.exe -m unittest tests.test_presentations_media -v` | round 39: the committee's videos and recordings are only played from its Drive, in Drive's own player (no video or sound file in the repository, not even a test's, nothing copied into the site, every `site.media` entry a Drive file with the site's own poster and captions), every media slide's notes say how to play it and where to pause it (and, with a `cut`, when the slide takes the player away by itself), and a slide's cover is the one Home shows. In a real browser: `tests/browser/test_r39_media_slides.py` (Drive's player answered with a small page of the test's own, which notes the keys it hears: the keyboard is Drive's after Play; the cut, with the browser's clock run forward; every media slide at 1280×720, also those that start switched off; nothing reaches Google) |
| `.venv\Scripts\python.exe -m unittest tests.test_r12_u9_meeting -v` | the chair's paperwork: the two checkers on a `paperwork:` block, the meetings in the JSON, the texts and Start next month on the sample deck, its Undo; and the committee's own block (`RealDeck`, `Texts`, `NextMonth`: the Code check only). In a real browser: `MeetingPaperwork` (`tests/browser/test_r12_u9_meeting_browser.py`) |
| `.venv\Scripts\python.exe -m unittest tests.test_presentations_core.Text -v` | `test_plain_lines_to_copy`: what Prepare's **Copy** puts on the clipboard (a page's text, line by line). In a real browser (a built site: `tests/browser/__init__.py`): `ChatMessageCopy` (`tests/browser/test_r26_chat_message.py`), the Grapevine Meeting's chat message copied with its addresses in full and its facts filled in, English and Spanish pages |
| `python -m unittest discover -s tests` | everything (what Code check runs) |

The `_core` tests need Node.js; the `_build` tests and the real-decks test of `_core` also need the site's tools
(`npm ci`). Without them those tests are skipped, not failed.

### 6.9 Look at the result on the PC

```powershell
npm ci                                                   # once
npm start                                                # http://localhost:8080/orientation/ — saving a deck rebuilds
$env:ONLY = "orientation,presentations"; npm start       # faster: only /orientation/ and the decks' JSON
$env:PRESENTATIONS_DIR = "tests/fixtures/presentations"; $env:PRESENTATIONS_MEDIA = "tests/fixtures/presentations-media.yml"; npm start   # the two sample decks instead of the real ones, with the tests' own videos
$env:MONTHLY_NOW = "2026-12-15"; npm start               # the facts as the build would read them on that day (the meeting rows keep the real clock)
$env:I18N_STRICT = "1"; npx @11ty/eleventy               # stop on a deck problem, as on GitHub
```

A `$env:` value stays set until you close PowerShell (or `Remove-Item Env:PRESENTATIONS_DIR`). The sample decks' video
and audio slides play the tests' own entries (`tests/fixtures/presentations-media.yml`: the shape of `site.media`, with
made-up Drive ids: Play opens Drive's player on a file that doesn't exist), never the committee's keys: without `PRESENTATIONS_MEDIA` the checker
names them as unknown. Without
`I18N_STRICT`, a deck problem is only a warning in the console: `[presentations] config/presentations: 1 problem(s): …`.
See [Automation and troubleshooting](automation-and-troubleshooting.md) for setting up the PC.

---

## 7. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| "Website update" fails at "Build website"; the site did not change at all | a deck problem stops the strict build | Open the step "Build the website", read the `[presentations] …` lines, fix the file (or undo it from its History). GitHub also e-mails a "run failed" notice to whoever pushed the change. |
| `not valid YAML: …` with a line and a column | a missing quote, a tab, a line indented wrongly, an unquoted text that starts with `{` or holds `: ` | Look at that line and the one above it ([3.2](#32-yaml-rules-that-matter-in-these-files)). |
| `… left out — the player cannot use it (an id, its slides and a first version are needed)` | the file name is not a valid id (capitals, spaces), or `slides:` / `presets:` is empty. On GitHub the build stops, as for any problem; in a PC build without `I18N_STRICT` the card is simply missing | Rename the file in lowercase with dashes, or restore the lists. |
| Code check is red after a change of a deck (`config/presentations/`) | a test failed; the build is fine. Often: the agenda's written times ([3.16 F](#f-change-a-slides-length)), a card that repeats its length in its texts, a classroom word, La Viña's workshop under another name, a new deck not yet in `DECKS` (`tests/test_presentations.py`), a new `{live:…}` key missing from the README. Since October 2026 the tests that judge the decks run only in the Code check (`CONTENT_TESTS`), so "Website update" stays green and **publishes the deck as it is** | Open the job "Python tests (offline)"; the failing test says what is wrong. Fix it soon (a deck problem the build itself refuses is another matter: then the build stops, below) |
| Code check is red, and "Website update" is red with *Tests failed — not published* (the site keeps the version before) | a change of the **code** (the player, `presentations-core.js`, `eleventy/filters/presentations.js`) broke a test | Fix it or undo the change: no run publishes until the tests pass ([Automation and troubleshooting §14.10](automation-and-troubleshooting.md#1410-tests-failed--not-published)). |
| The change is not on the site after 20 minutes | the run is still waiting or failed, or the browser shows an old page | Check Actions; reload the page; open the deck's JSON and look at `built`. |
| A slide shows `{live:something}` or `{fill:something}` as typed | a misspelled key in a presenter's own edit (in the files, the checker refuses it) | Fix the spelling in Customize → Edit. |
| An orange `[hint]` on a slide | an empty blank | The presenter fills it in (Customize → Your details), or the committee gives the blank a `default`. |
| A fact says "see the Meetings page" (or similar) | no data for it, or a kept copy older than the dates the build knew | Check the setting it comes from ([3.9](#39-facts-that-stay-current-live)); open the page online. |
| "The dates in this copy are from …" | the deck file kept for offline use is more than 14 days old | Open `/orientation/` online once. |
| No "PowerPoint copy" link, no "Present on the web" button | the deck has no `drive_title:` line (or it is a comment), `drive_title` is not exactly the Drive file's title (a month and year in the file name stay in its title), or the file is not in the panel folder or not shared | Put the line back; compare the title shown on the Documents page (`/documents/?cat=slides`) with `drive_title`. |
| A slide is missing from the show | the version's `hide`, `starts_off`, its dates, `when: "price_notice"`, a facilitator page, or the presenter turned it off | Customize → Slides shows its badge ("Not today", "Facilitator" …); **Show all** turns the switches back on. |
| "This version has no slides. Turn some on in Customize → Slides." | the presenter turned every slide off | Customize → Slides → Show all, or Reset to the original. |
| On `/es/`, the notes say "Customize" instead of "Personalizar" | the notes typed the button's name | Write `{ui:customize}`. |
| A presenter's changes are not on their other computer | changes stay in one browser | Save my version → Open a file… on the other computer. |
| "This browser isn't keeping your changes …" | a private window, or storage blocked | Save the version file before closing the page. |
| The presenter view did not open | the browser blocked the second window | Allow pop-ups for the site, or use "Presenter mode in this window". |
| "Changed since you edited it" on a slide | the committee changed a slide the presenter had edited | Use the new version, or Keep mine. |
| The card shows fewer slides than the file has | facilitator pages, slides that start off and slides outside their dates are not counted | Nothing to fix. |
| "Reset all 5 to the original" is not there | nothing was changed on this device yet | Expected: it appears after the first change. |
| No **Agenda & notes** tab in Customize | only a deck with a `paperwork:` block has it: today the committee meeting | Expected for the three workshops and the Grapevine Meeting ([3.22](#322-the-chairs-paperwork-agenda--notes)). |
| **Open in my e-mail** opened an e-mail that says "(Paste the text here: it's on your clipboard.)" | the text is too long for an e-mail link, so it was copied instead | Click in the e-mail, paste (Ctrl+V, or a long press on a phone), put every address in BCC. |
| The draft notes say "You started next month on …" and show next month's details | Start next month was pressed before the notes were drafted | Undo "Start next month" (in the tab, until the next meeting begins), draft the notes, then start next month again. |

**Where problems are reported:** the "Website update" run (step "Build the website"), the two Code check jobs,
the checker on the PC, and a local build's console. Deck problems never appear on `/status/` or in the run summary.
See [Automation and troubleshooting](automation-and-troubleshooting.md).

---

## 8. Good practice and AA principles

- **Anonymity.** No names, no faces, no personal phone numbers or e-mail addresses, on slides **or in notes**: the
  notes are in the public JSON file. A presenter is a service position (`{fill:presenter}`). A first name appears
  only in the presenter's own notes, through a `notes_only` blank (`{fill:first_name}`).
- **Service contacts only.** E-mail addresses on aagrapevine.org, aalavina.org, aa.org or neta65.org (better:
  `{live:email}` for grapevine@neta65.org). Phone numbers that are toll-free or that the site itself publishes
  (better: their `{live:…}` keys).
- **Attraction rather than promotion.** Describe, never sell: no "subscribe now", "hurry", "last chance",
  "before prices go up". A price change is plain information.
- **Credit and the disclaimer.** Keep "Not an official AA Grapevine, Inc. presentation" and the credit line under
  every quotation and the Preamble, word for word, as in the decks. No logos, covers or artwork of NETA 65, AA,
  Grapevine or La Viña — except exactly two, each with its credit: the newest issue's cover (`cover:`, and each
  issue's own on the slide of this month's issues) and a video's or recording's own poster. These two exceptions
  are **the owner's decision of November 28, 2026**: the owner asked for exactly these covers ("take the cover that
  you display on homepage and not the cover from my photos library") and for the committee's videos and recording
  on the slides; until then this line ended at "La Viña". The decks that use them: the committee meeting's
  "Magazine topics: this month", the one-minute announcement of both orientations, the welcome's "Your first
  month", the information workshop's two issue tours and "This month", both writing workshops' "Two magazines, one
  message", the booth visit's history slide and both histories' newest covers (`cover:`), and the chairing
  workshop's "This month's issues" (a `live` issues slide, each issue beside its own cover); the committee's videos in
  the information and writing workshops, the booth visit and both histories (`video` slides); and the story from La
  Viña's audio edition in the recording workshop and the Spanish history (`audio` slides).
- **The AA Grapevine Statement of Purpose** is on the Grapevine Meeting's slides word for word since the same day
  (the owner's decision: "so anyone can read directly from the slide"), exactly as aagrapevine.org/about-us gives
  it, with the credit line "AA Grapevine Statement of Purpose · aagrapevine.org/about-us · © AA Grapevine, Inc.;
  reprinted with permission" — never retyped or shortened (a test keeps it word for word). The two histories are the
  other exception: both show the AA Grapevine Statement of Purpose and La Viña's word for word, with the credit
  "© AA Grapevine, Inc.; reprinted with permission" ("© AA Grapevine, Inc.; reimpreso con permiso" in the Spanish one)
  ([3.1](#31-the-files); `tests/test_presentations_history.py` keeps every word). No other AA Grapevine text (a
  story, a Daily Quote) is quoted on a slide: it is named or linked. The only artwork is the covers above, and the
  only story a deck plays is La Viña's audio edition's "Carrito chocón" — in the recording workshop, and switched off
  to start with in the Spanish history (an `audio` slide, played from the Drive, never written out).
- **The committee's videos and recordings stay in its Drive.** A `video` or `audio` slide plays the original file
  from the Drive folder `booth/Media/` in Google Drive's own player; never put a video or sound file in the
  repository or in the site.
- **The site's words.** "Document", never "PDF" (the print window "can also save it as a document"); "stays current",
  never "automatically"; session, workshop, facilitator, presenter, review questions, never lesson, course, class,
  training, trainer, quiz, teach or taught; GVR / RLV service is a "position", never a "job". A word-for-word
  quotation keeps its own words.
- **Public by default.** Everything in the Drive folder is public, the PowerPoint copies in
  `2027-2028_Panel77_GVLV/slides` included, and so are the decks and their notes on the site.
- **Keep slide ids** once a deck is on the site; presenters' own versions depend on them.
- **Let facts be facts.** Use `{live:…}` keys for dates, times, prices, phone numbers, meeting links and codes, and write the
  sentence so the "nothing to say" words fit too.
- **Check before you publish.** Run the checker, or use a pull request and merge on a green ✓. A deck mistake on
  `main` holds back every update of the site until it is fixed.

---

## 9. See also

- [How-to guides: index](README.md)
- [The Drive panel folder](drive-panel-folder.md) — the `slides` folder, file titles, the Panel folders (`{live:panel}`)
- [File types](file-types.md) — what a `.pptx` becomes
- [Flyers and events](flyers-and-events.md) — the events behind `{live:assembly_next}` and the `events` live slides
- [Bulletin](bulletin.md) — the posts behind the `bulletin` live slide
- [Photos, slides and reports](photos-slides-reports.md) — the PowerPoint copies on the Documents page
- [Booth display](booth.md)
- [Settings](settings.md) — `meeting:`, `recurring_events:`, `phone_access:`, `price_changes:`, `lavina_weekly_open:`,
  and the six sessions of `config/orientation.yml`
- [Translations](translations.md) — `data/translations/overrides.yml` (La Viña's themes in English) and the i18n files
- [E-mail and alerts](email-and-alerts.md) — "run failed" e-mails and the Morning check
- [Automatic sources](automatic-sources.md) — the shop prices, the editorial calendar, the weekly open meetings,
  the story lines
- [Pages and code](pages-and-code.md) — `/orientation/` and the other pages, the i18n files, the offline list
- [Automation and troubleshooting](automation-and-troubleshooting.md) — the workflows, manual runs, the PC setup
- Repository files: [`config/presentations/README.md`](../config/presentations/README.md),
  [`orientation-workshop.yml`](../config/presentations/orientation-workshop.yml),
  [`information-workshop.yml`](../config/presentations/information-workshop.yml),
  [`writing-workshop.yml`](../config/presentations/writing-workshop.yml),
  [`committee-meeting.yml`](../config/presentations/committee-meeting.yml),
  [`grapevine-meeting.yml`](../config/presentations/grapevine-meeting.yml),
  [`tests/fixtures/presentations/`](../tests/fixtures/presentations/),
  [`tests/test_presentations.py`](../tests/test_presentations.py),
  [`src/_data/presentations.js`](../src/_data/presentations.js),
  [`eleventy/filters/presentations.js`](../eleventy/filters/presentations.js),
  [`src/pages/presentations-json.11ty.js`](../src/pages/presentations-json.11ty.js),
  [`src/assets/js/presentations-core.js`](../src/assets/js/presentations-core.js),
  [`src/assets/js/presentations.js`](../src/assets/js/presentations.js)
