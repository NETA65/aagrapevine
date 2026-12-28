# Manual events (optional)

Committee meetings are generated automatically from `config/site.yml`, and any
flyer in the Drive `flyers` folder whose file name starts with a date becomes an
event. Use this folder for the other events: one without a flyer, or one you write
yourself and link its flyer to (see [The flyer](#the-flyer-flyer) below — the
workshops here do). One Markdown file each:

```markdown
---
title: GV/LV booth — Fall Assembly
title_es: Mesa de GV/LV — Asamblea de Otoño      # optional — your own Spanish title
start: 2027-09-18T09:00:00-05:00
end: 2027-09-18T16:00:00-05:00
location: Tyler, TX
url: https://neta65.org
lang: en                                          # the language of the title and the text below
summary_es: "Visita nuestra mesa en la asamblea." # optional — your own Spanish description
---
Optional description (English or Spanish).
```

**Give the `end` whenever you know it.** Without an end time the site counts the event as one hour long:
an hour after it starts it leaves the upcoming lists (the Events page, the home page, the monthly
toolkit's dates) and calendars get a one-hour entry. The card then shows the start time only, and search
engines get its start alone (no end time is made up for them).

`end:` can also be just a time (`end: "21:00"` or `end: 9 PM`): that time on the start's day, or the next
morning when it is not after the start (a start at 8 PM with `end: "1:00"`). It needs a `start:` with a
time. An end before the start, or a time of day when `start:` has none, is listed on the Status page, and
the file's last good version stays on the site — so is (since round 39) an end with a time that is not after
the start (the same moment too), and an end on a day before the start's when only one of them has a time
(`start: 2027-03-14T19:00:00-05:00` with `end: 2027-03-13`). A start written in Spanish words keeps its time too:
`start: sábado 14 de marzo de 2027, 7:00 p. m.`

**A time range in `start:`** (since round 39): `start: March 14, 2027, 7-9 PM`, `start: 14 de marzo de 2027 de 7
a 9 p. m.`, `start: Saturday, March 14, 2027 from 7 to 9 PM` or `start: 2027-03-14 19:00-21:00` starts at 7 PM
Central, and ends at 9 PM when `end:` is not written (before, it became an all-day event — or, written with
colons, a wrong time, even the next day). A time zone written right after the range counts, as in a flyer's
name: `start: March 14, 2027, 7-9 PM ET` or `start: 14 de marzo de 2027 de 7 a 9 p. m. (hora del Este)` is 7 to 9
PM Eastern, so 6 to 8 PM Central. A range without AM or PM (`7-9`, `de 7 a 9`) is still all day, and
the Status page says so with a line to copy; the surest is still `start: 2027-03-14T19:00:00-05:00` with
`end: 2027-03-14T21:00:00-05:00`. A time after the dash that would end the range before it starts and is a UTC
offset of the Americas (`-03:00` to `-10:00`) is read as that offset, as before round 39: `start: "2027-03-14
19:00-07:00"` is 7 PM at UTC-07:00 (9 PM Central, and the Status page asks you to check it), not 7 PM to 7 AM. A
late range such as `start: "2027-03-14 22:00-01:00"` stays 10 PM to 1 AM.

**Always the whole date, with its year.** `start:` and `end:` must be whole dates (`2027-01-10`, `January 10,
2027`, `10 de enero de 2027`, with or without a time; a Spanish first as `1° de marzo de 2027` or `primero de
marzo de 2027` is a whole date too). A date without a year (`January 10`, `10 de enero`, a year in two digits
such as `"3/19/27"`), without a day (`March 2027`, `marzo de 2027`), or a time alone (`"19:00"`, or an unquoted
`19:00`, which YAML reads as the number 1140) leaves the event out — its last good version stays — and the run
summary (and the Status page's notes for "Events added by hand") give a line ready to copy:
`start: “January 10” has no year — the event is left out until it does: write the whole date (start: 2027-01-10)`.
A UTC offset that is not Central time's on that day (`-05:00` from the second Sunday of March to the first
Sunday of November, `-06:00` the rest of the year) still shows the event, at the moment it names, and is listed
too — or leave the offset out: a time without one is Central time. A date in numbers only follows the file's
`lang:` (Spanish: day first, `05-10-2026` is October 5); `2027-10-05` can only be read one way. The **Code check**
reads every file here the same way (`tests/test_content_events.py`) and goes red, naming the file and what to
change, so a slip shows on the push that made it. *Website update* still publishes: it leaves that test to the Code
check (it tests the code, not your files), and the site goes live without the event it could not read (its last
good version stays) — listed under **Event files to fix** in the run summary and on the Status page. Fix it soon.

**Your own translation (optional).** The site translates the title and the
description into the other language automatically, and marks them
"auto-translated". To write them yourself, add `title_es` and `summary_es` to a
file written in English (or `title_en` and `summary_en` to one written in
Spanish). The other-language page then shows your words exactly as written, and
without the "auto-translated" note. `summary_es` is shown **instead of** the
whole description below the header, so write the complete Spanish text there.
Anything you leave out is still translated automatically. Put a value in quotes
when it contains `: ` (for example `title_es: "Taller: Fort Worth"`).

## Its own page (automatic)

**Adding the file is enough.** About 3 minutes after you save, the event has a page of its own, in English and in
Spanish: `/events/<file name>/` and `/es/events/<file name>/` — for example
`https://grapevine.neta65.org/events/2026-12-12-lv-writing-workshop-fort-worth/`. Nothing else to write, and
nothing to keep up: when you change the file, the page changes with it. A dated flyer on the Drive and every date of
a monthly series (`config/site.yml` → `recurring_events:`) get a page the same way. (Since round 37, November 2026.)

Every link to the event goes there: its card's title on the Events page and its **Share** button, the home page, the
monthly toolkit, What's New, the site search, the RSS feed and the calendar entries ("Details: …"). The card's
**Organizer's page ↗** button (it said "Event details" before November 2026) still opens the event's page on another
site (`url:`), when it has one. A `url:` can also be one of this site's own pages (`/photos/`: the Spanish card
links to `/es/photos/`) or files (`/bulletin/files/flyer.pdf`, a file in `/assets/`: one address for both
languages — since round 39 the Spanish card no longer adds `/es/` to a file).

**The address of an event made from a dated flyer or an outside calendar** (since November 2026) is readable too: its
day and its title, `/events/2026-10-31-grapevine-committee-crash/` (it used to be `/events/ev-flyer-<the Drive file's
id>/`). It is made the first time the daily update sees the event and then **kept**: a title that changes later on the
Drive or on the calendar leaves the address as it is, so a link shared earlier keeps working. Only a new **day** makes
a new address (one that names the wrong day would mislead); the old one — and the old `ev-…` one — sends people on to
the new page. An event of Grapevine's or La Viña's calendar that the magazine moves to another day usually gets a new
page on their site too: it is still taken for the same event — and its old addresses still send people on — when it
keeps its name there and moves by two months at most; one renamed **and** moved is a new event, and links to its old
address no longer work. **An event of yours that moves to another day**: change `start:` and `end:`, give the file a
name with the new day, and add the old name as a line, `moved_from: 2027-01-30-grapevine-committee-crash-grand-prairie`
— the old address then sends people on too (since round 60). Moved a second time: keep the one line and write both
names, with a comma between them. Two events of the same day and title: the second ends in
`-2`. A long title is cut at a word, never on a little word such as "a" or "de". (`scripts/sync/build_data.py`
`pin_event_slugs`.)

What the page shows, from the top:

(Since round 54, December 2026, the page is organized around ONE block of details; until then the day, the place and
how to join were said four or five times.)

- the kind of event, the title with its day, the day of the week and the time, and at most three buttons: **Join on
  Zoom** (an online event: the platform's name — "Join online" when the event names none — or **Ask by e-mail for the
  Zoom link**), **Add to calendar** and **Directions** (a map of a real street address). Once the event is over there
  are none;
- one plain sentence that says what the event is, the language it is held in and who organizes it — for the event
  titled "La Viña Writing Workshop (in Spanish) — Fort Worth": "La Viña Writing Workshop — Fort Worth is an AA writing
  workshop. It is held in Spanish. It is organized by the District 90 La Viña Committee." (the sentence leaves the
  title's "(in Spanish)" / "(en inglés)" out and says the language itself; its day, time and place are in the title
  and in Details);
- **Details**, the one complete block (first on a phone, the right column on a computer — where it stays in view while
  the rest scrolls, on a page that has more than its *About* card: a flyer, a series' dates, useful links): what,
  when, where (with a **Map** link for an event at a real address), the district (`district:`), how to join online (a
  **Join on Zoom** button, the meeting ID and — when the file has a `passcode:` line, see
  [Online events](#online-events-online_url-meeting_id-and-passcode) — the passcode: never quoted by search engines,
  gone once the event is over; an event whose link is shared on request has **Ask by e-mail for the Zoom link** with
  the address under it, and then no "Questions" row repeating that
  address), the language, "Free" for the committee's own events, who can come (workshops and orientations — never on
  a bare listing from a magazine's calendar: that is someone else's event, whatever its title), who
  organizes it, whom to ask, and — a date of a monthly series — **Part of**: the series, how often it repeats (or
  "Moved from <day>" for a date the host moved) and **All dates**;
- **About this event**: the whole description (when Details shows the passcode with the link or the meeting ID,
  without its sentences that say how to join: Details says it, once), the outside page named for what it is ("Event
  page on neta65.org ↗", "Grapevine's calendar listing ↗", "Website: citywidedallasaa.org ↗" — never "Organizer's
  page") and **Share**;
- **The flyer**, large enough to read while the event is to come (it opens the viewer) — and small again, with a
  **View flyer** button, once the event is over (see below);
- a date of a monthly series: the dates around it as chips, and **All dates**;
- **Useful links**: the links that fit its kind, as rows in the order of the table below — a presentation has a
  **Start the presentation** button, the booth display **Start the display**, and **Make Grapevine & La Viña Bingo
  cards for this event** opens the bingo builder with the event's name, day, magazine and kind already filled in. A
  long list shows its first five rows; when a page has more than six, the rest are folded under **More resources
  (N)** — one tap (or Enter) opens them, nothing is removed and no script is needed;
- **More events**: the next event of the same kind first, then the events nearest to this one's day, and our
  committee meeting of that month — with **See all events**;
- a workshop: **Similar events** — past workshops of its kind with their flyers (a kind with fewer than three of its
  own — a recording workshop, an information workshop — is filled up with the committee's other past workshops, those
  of its magazine first), then the flyers of other similar events (never its own, never one twice);
- the Grapevine and La Viña issues of the event's month with that month's toolkit, only when an issue of that month is
  out (every date of the Grapevine Meeting shows Grapevine's issue: its month's, else the newest one);
- one line, **Subscribe to the calendar** — on an assembly's or an ACM's page with **Make Grapevine & La Viña Bingo
  cards for this event** beside it (the Bingo cards are all its kind lists: a line, not a card of their own) —, and
  **Back to the events list**.

| Kind of event | Its *Useful links*, in this order (an event's own agenda — a link named "Agenda…" in its text — always comes first) |
|---|---|
| Writing workshop | the Writing Workshop presentation, the booth display, the Bingo cards, Share your story, the workshop guides (PDF; the Spanish one first for an event held in Spanish), writing tips, how to send a story, the story deadlines (and their calendar), recording your story (and the phone line), members of our Area in print, GVR / RLV 101's *Stories, audio and workshops* |
| Recording workshop | the Recording Workshop presentation, the booth display, the Bingo cards, recording your story, the workshop guides, the podcasts, members of our Area in print, writing tips |
| Information workshop | the Information Workshop presentation, the booth display, the Bingo cards, GVR / RLV 101's *What Grapevine and La Viña are* and *Subscriptions and gifts*, magazine prices, the podcasts, the videos, *Your literature table* |
| GVR/RLV orientation | the Orientation Workshop presentation, the booth display, the Bingo cards, GVR / RLV 101, the GVR / RLV corner (the job, first steps, kits), signing up as a GVR or an RLV, GVR / RLV 101's *The GVR / RLV service position* |
| GSR/DCM orientation | the Bingo cards, our Area's website, GVR / RLV 101's *The GVR / RLV service position*, the GVR / RLV corner |
| Assembly, ACM | the Bingo cards — as one line at the foot of the page, beside *Subscribe to the calendar*, since they are the only link left: its official page (its `url:`) is the **About** card's button, our Area's website the **Organized by** link in Details |
| Town hall | its official page (its `url:` — else our Area's website) |
| Literature booth (CityWide) | the booth display, the Bingo cards, *Your literature table*, photos of our displays, current offers, magazine prices, our bulletin |
| Online AA meeting (our Grapevine Meeting) | the Grapevine Meeting presentation, what happens at the meeting, the weekly open meetings |
| Monthly online workshop (La Viña's) | sending your story to La Viña, recording your story, the podcasts |
| Intergroup meeting, service meeting, an event from Grapevine's or La Viña's own calendar, anything else | none of their own (the event's agenda, when its text links one) |

A link the site cannot make is left out: a presentation whose file is not in `config/presentations/`, the displays'
photos when there is no such album. So is a link the page already gives (the outside page's button, the organizer's
own website). The Bingo cards, the booth display and the booth's other tools are left off an event held online only
and a bare listing from a magazine's calendar; once an event is over its agenda and its Bingo cards are left off, and
its presentation, the booth display and its guides stay. (The one list of each kind's links is `EVENT_KINDS` →
`resources` in `eleventy/event-pages.js`; whether a kind has Bingo cards is whether that list has `"bingo"`. How many
rows show before the fold — five, when there are more than six — is in the `useful` macro of
`src/_includes/macros/event-page.njk`.)

**Which pages search engines get.** All of them (since round 43; until then the page of one date of a monthly series,
of an event from Grapevine's or La Viña's own calendar and of an event that is over was `noindex`): they are in the
sitemap, in both languages. An event still to come that is held at a real street address (a street, and a city, a state
or a ZIP code) also carries the machine-readable Event Google's event results read — an online-only event cannot (Google's
rule). Once an event is over, its page says **This event took place on <day>** and shows the way on: for a date of a
monthly series the series' next date ("The next one: Saturday, January 9, 2027"), else the next event of its kind,
else what is coming up — for a workshop after "No other workshop of this kind is on the calendar yet." It keeps its
summary (without how to join) and the links of its kind, but no Join, no Add to calendar, no cost, no "who can come"
and no contact. Two more things change with the day:

- **its flyer is shown small**, with a **View flyer** button (a tap on either opens it). A flyer often prints what
  the page's own words never give — a Zoom meeting ID with its passcode, a member's first name and phone number —, so
  the page of a day that is over does not set it out large;
- **its outside page** (the **About** card's button) stays only for an event our committee does not organize — an
  assembly, an ACM, a town hall, a GSR/DCM orientation, the CityWide gathering, a listing from Grapevine's or La
  Viña's calendar (also one titled as a workshop: it is not ours), an intergroup's meeting —, named as before the
  day; a workshop of ours drops it (its page on neta65.org is its calendar entry there), and so does a `url:` that is
  a Google Drive file or form.

The page stays while the site still lists the event (the 12 newest past events, a series' dates for 90 days). After
that the address sends people to the Events page (a series' date: to its series' page).

**The committee meeting's dates** (since round 38): `/events/series/committee-meeting/` lists every committee meeting
still to come — 2028's too —, each with its own Add to calendar and Share; a date with a guest speaker or a flyer of
its own is a full card (the speaker, their service position and topic, **View flyer**), the others are short rows
(since round 54). The page starts like a series' page: Details with how to join, what the meeting is, the next
date's flyer; the next date is marked **Next date**, and under the dates *Useful links* offers the meeting's
presentation with **Start the presentation**. It is made by itself from `config/site.yml` → `meeting:` (nothing to
write).

**A monthly series' own page:** `/events/series/<key>/` (for example `/events/series/citywide-dallas/`), with its
Details (how to join an online one included), its flyer, one **Dates** section — its next date as a card, then every
date still to come as a chip linked to that date's page, a date the host moved included, a cancelled one never, and
its past dates — and the same *Useful links*. A new block under `recurring_events:` gets
one as soon as one of its dates is in the site's data; a block with `enabled: false`, or with no date still to come,
gets none. Its title has no date ("GV/LV booth at CityWide Dallas — Every second Saturday of the month"), so it is
the one address search engines keep for the series.

## The kind of event: `type:` (optional)

The site works out the kind of each event by itself, from its title (in English or Spanish), its tags and where it
comes from: "Taller de Escritura" is a writing workshop, "Spring Assembly" an assembly, a date of the CityWide series
a literature booth. The kind decides the page's presentation, whether it has Bingo cards and for what occasion, and
its *Useful links* (above). Write `type:` only when the site guesses wrong:

```markdown
type: information-workshop     # also works: tipo:, kind:
```

The 16 kinds: `writing-workshop`, `recording-workshop`, `information-workshop`, `gvr-orientation`,
`gsr-dcm-orientation`, `assembly`, `acm`, `town-hall`, `intergroup`, `booth`, `online-meeting`, `magazine-workshop`,
`service-meeting`, `calendar`, `committee-meeting`, `other`. (`service-meeting`, since round 46: a service meeting
for the people who serve, such as AA Grapevine's meetings for Area Grapevine chairs — "Service meeting" on its page,
no presentation and no Bingo card. The site never guesses it: only `type: service-meeting` gives it.) Spaces and capitals are fine here (`type: Writing workshop`). Any other
value is ignored (the site guesses, as without the line) and listed under **Event files to fix** in the run summary
and on the Status page, so you can fix it; the event still shows. A monthly series can take a `type:` too, in its `config/site.yml` block, written exactly as above
(`type: "booth"`); a file's own `type:` comes first. (Don't name a file `series.md`: `/events/series/` belongs to
the series' pages, so such a file gets the address `/events/ev-manual-series/` instead.)

## The place in Spanish: `location_es`

A place is never machine-translated (addresses and group names must stay exactly
as they are). When the place itself needs words in the other language, write them
with `location_es` (or `location_en` in a file written in Spanish):

```markdown
location: "Venue to be announced"
location_es: "Lugar por anunciarse"
```

A place that is not known yet ("Venue to be announced", "TBA", "Lugar por
anunciarse") is shown as plain text, without a map pin, and is left out of the
address field of the calendar files. Without `location_es`, the Spanish page says
"Lugar por anunciarse" by itself. A real address needs no `location_es`.

**The best way to write a place:** `Venue, street, city, TX ZIP` — for example
`location: "Grupo Libro Grande, 623 West Bow, Tyler, TX 75702"`. Search engines then
get the street, city, state and ZIP code of the event
([README → Search engines](../../README.md#12b-search-engines-google-bing)).
A place still to be announced is not given to them until it is known, and
neither is a venue's name alone (`location: "Hilton Tyler"`): they need at
least its city, state or ZIP code.

## Events over several days (assemblies)

Give only dates — no times — and `end` is the **last** day:

```markdown
start: 2027-03-19
end: 2027-03-21
```

The Events page shows the range ("Fri, Mar 19 – Sun, Mar 21, 2027"), the event
stays listed until the end of its last day, and calendars show it on all three days.
A range in one line works too: `start: March 19 - 21, 2027` (or `del 19 al 21 de marzo de 2027`,
`2027-03-19 - 2027-03-21`; since round 39 also days one after the other, `19 y 20 de marzo de 2027` or
`March 19 & 20, 2027`, and numbers, `3/19-3/21/2027`) is all day from the first day, and its last day is the
end unless `end:` says otherwise. A file with no `start:` whose name holds a range (`Assembly March 19 - 21, 2027.md`) gets that
range.

## Details not final yet: `tentative: true`

When the date is set but the venue, the host districts or the times are not
confirmed, add:

```markdown
tentative: true            # also works: yes, sí
```

The event then shows a **"Details to be confirmed" / "Detalles por confirmar"**
badge on the Events page, the home page and the search, the same words on the
monthly toolkit's dates, poster and message, and people's calendar apps mark it
as *tentative*.

**When the details are final**, edit the file: put the real place in `location`
(and delete `location_es`, unless the Spanish needs other words), fix the dates
or times if they changed, update the description (and `summary_es`), and
**delete the `tentative: true` line**. The next update (about 3 minutes after you
save) shows it as confirmed on the site; subscribed calendars follow the next
time they refresh.

## Cancelled: `cancelled: true`

When an event is called off, **keep its file** and add one line:

```markdown
cancelled: true            # also works: yes, sí; canceled:, cancelado:, cancelada:; or status: cancelled
```

Optional: a short word to people, in the file's language (`cancelled_note_es:` / `cancelled_note_en:` for the
other one) — one or two sentences, at most 300 characters, shown exactly as written (never machine-translated):

```markdown
cancelled_note: "The host group could not hold it this month. See you at the next workshop!"
```

**What happens at the next update** (about 3 minutes after you save):

- The event leaves the home page, the monthly toolkit (its dates, poster and message), the booth display, What's
  New, the presentations, `/llms.txt` and the monthly e-mail. The Events page keeps it in its month as a
  **struck-through "Cancelled" card** (your note, or "This event has been cancelled. It will not take place.", and
  **See the notice**), and the site search keeps one result for it, **"Cancelled: …"** (listed after the others) —
  both open the notice below, until its day is over. (A cancelled date of a monthly series — `cancelled_dates:`,
  below — is a line on the series' card instead: "Dec 12: cancelled", which opens its notice.)
- A flyer that only this event uses leaves the Documents page and What's New by itself. (Moving it on the Drive into the
  Panel's `private` folder is tidy-up only.)
- Its own page (`/events/<file name>/`, the link people may have shared) becomes a notice: **"This event has been
  cancelled. It will not take place."**, when and where it was planned, your note, a **Share** button and the next
  events like it — until its day is over. No flyer, no **Add to calendar**, no way to join. After that the address
  no longer exists and sends people to the Events page. Search engines are told the event is cancelled (Google
  shows "Cancelled" on it), and the notice stays in the sitemap until then.
- People who subscribed to the site's calendar see the entry turn into **"Cancelled: …"** (no reminder, shown as
  free time) for 90 days after its day.

**Don't delete the file right away.** Deleting it removes the entry from subscribed calendars without a word,
turns the shared link into a plain "page not found", and lets the NETA 65 calendar bring the event back. The file
can go 90 days after the event's day. To undo a cancellation, delete the `cancelled:` line.

This works for an event that has a file here. Since round 39 the two other kinds of event get the same notice,
the same "Cancelled" entry in subscribed calendars and the same 90 days:

- An event the site makes from a **dated flyer** on the Drive (its name starts with a date): add the word
  **CANCELLED** (or **CANCELADO** / **CANCELADA**) to the flyer's name — `2026-12-12 Fall Workshop - CANCELLED.pdf`
  or `2026-12-12 Taller (cancelado).jpg`. The word is not shown in the event's title. If the flyer is the flyer of a
  date of a monthly series, that date of the series is cancelled. **One exception: the committee meeting.** A
  flyer of a committee meeting day that says CANCELLED does not call that meeting off — the meeting still shows,
  and the Actions run summary lists a Settings problem with the date to add. A committee meeting is called off only
  with `config/site.yml` → `meeting:` → `skip_dates: ["2026-12-16"]`. *Moving the flyer into the Panel's `private`
  folder (or taking the date out of its name) still works, but the event then just disappears: the link people
  saved finds nothing and subscribed calendars lose it without a word.*
- One date of a **monthly series** (`config/site.yml` → `recurring_events:`): add it to that series'
  `cancelled_dates:` — `cancelled_dates: ["2026-12-24"]`, or with a short note in both languages:

  ```yaml
      cancelled_dates:
        - { date: "2026-12-24", note: "No workshop this month. See you in January!", note_es: "Este mes no hay taller. ¡Nos vemos en enero!" }
  ```

  The date must be one of the series' own days (the 4th Thursday, say); another date cancels nothing and the
  Actions run summary says which date to use. **`skip_dates:` is for the months a series is never held**
  (Thanksgiving week, say): those dates are simply not listed — the series' card says "Not held on Nov 26" — with
  no notice page and nothing in subscribed calendars. A date in both lists counts as cancelled (the run summary
  says to take it out of `skip_dates`).

  When the date is the series' very first one (`starts:`), leave `starts:` as it is: since round 55 the pages that
  announce the first meeting ("from January 6, 2027") name the next date that is held.

**What you wrote yourself stays as you wrote it.** A date in a slide of `config/presentations/`, in a row of
`content/booth/booth.csv` or in a bulletin post does not change when that event is cancelled: correct it there too.

When a file here and a dated flyer both list the same event, add `cancelled: true` to the file and CANCELLED to
the flyer's name.

Example: the La Viña writing workshop in Garland on November 28, 2026 was cancelled this way on November 22, 2026
(`2026-11-28-lv-writing-workshop-garland.md`).

## Online events: `online_url`, `meeting_id` and `passcode`

An event held on Zoom (or another online platform) gives its link instead of — or as well as — a place:

```markdown
online_url: "https://us06web.zoom.us/j/81595931777"
meeting_id: "815 9593 1777"        # optional: shown on the card and in the calendars
passcode: "012345"                 # optional, ALWAYS in quotes: shown in the Details of the event's own page
```

A Zoom ID (digits) shows as "Meeting ID 815 9593 1777"; a Google Meet code (letters, `abc-defg-hij`) as
"Meeting code abc-defg-hij".

**The passcode: `passcode:`** (since round 54, December 2026). When people need a passcode to get in, add the line
under `meeting_id:` — **always in quotes**: `passcode: "012345"`. The event's own page then shows it in **Details**,
in the *Join online* row, under the **Join on Zoom** button and the meeting ID: one place that says everything about
joining. With the passcode there, the page prints the description (*About this event*) without its sentences that
say how to join — the meeting ID was said twice before —; a sentence with no ID, code or link in it stays ("…or join
on Zoom, which opens at 12:45 PM for fellowship."), and so do the lists and links of the text. Nothing else reads the
line: the card on the Events page, the calendars and the site search go by the text itself, as before. Search engines
never quote the passcode (the page keeps it out of their snippets), and it goes with the rest of how to join once the
event is over.

**Keep the sentence in the text** all the same — "Meeting ID 858 8611 9524, passcode 748714.", in a paragraph of its
own, not a list, as below: **Add to calendar** and the calendar feeds take the passcode from there, as before. (The
page takes that paragraph out whole. Written as a list under a line of its own — "To join on Zoom:" —, the list goes
and its label is left standing alone.) If the passcode changes, change it in the line and in the sentence, in both
languages: the **Code check** compares each file's line with its own text.

Why the quotes: without them a code made of digits is read as a number — `passcode: 012345` would arrive as 5349, and
nobody could tell afterwards — so a line written without quotes is left out. So is a passcode with a character Zoom's
passcodes never have (they are letters, digits and `@ * _ - .` only, no spaces) or longer than 10 characters, and one
in a file that has no `online_url:` and no `meeting_id:` (a passcode alone opens nothing). A line that is left out is
listed under **Event files to fix** (the run summary and the Status page) with what to write — never with the
passcode itself: those pages are public —, and the **Code check** turns red on the push that made the slip
(`tests/test_r54_passcode.py`); the event still shows, as without the line. The four events of January 2027 held on
Zoom have the line: Technology & Grapevine in PI/CPC (`2027-01-09-…`) and the three GSR/DCM orientations.

Without `location:` the card says **Online on Zoom**, with a **Join online** button and no map. With a
`location:` too (a hybrid event: come in person or join online), the card shows both — the place and
**Online on Zoom**. Search engines are told only about events held at a place: a hybrid event as one you can
come to in person (never its online link), an online-only one not at all. The description they get also leaves
out every sentence with a meeting ID or meeting code, a passcode, or a Zoom or Google Meet link (the page still
shows them to people), so put those in a sentence of their own — and never in the **title**: since December 2026
a link, a meeting ID, a code or a passcode in a title is left out wherever the title shows, for an event from
Grapevine's or La Viña's calendar too (a title that was nothing else reads "Online on Zoom"), and out of the
address made from it. The platform's name comes from the link (Zoom,
Google Meet, Microsoft Teams, Webex …); a link from anywhere else says just **Online**.

Once the event is over, the calendar files keep it for 90 days with its place (or **Online on Zoom**), but no
longer how to join: no link, no meeting ID or code, and none of the description's sentences that give one.

The calendars' description (**Add to calendar** and the calendar feeds) is the text as plain words, cut after its
first 400 characters; the event's own page always shows the whole text, with its links. In a long text, put how to
join before what matters less. Plain words keep a link's words but not its address, so while the event is still to
come the description also gives each link of the text on a line of its own, its words then its address
(`[Agenda](https://docs.google.com/…)` → "Agenda: https://docs.google.com/…"): web links written as
`[words](https://…)`, the first three, each once — never the flyer or the event's page again (they have their own
lines), nor a meeting link beside the event's own `online_url`. Once the event is over, or cancelled, they go with
the ways to join. The card on `/events/` shows the text's first 280 characters (three lines; a monthly series'
card: 200, two lines); a sentence with a meeting ID, a code, a passcode or a meeting link that does not fit there
whole is left out of the card, never cut in half (the card's own line still shows the meeting ID). The Area's three
GSR/DCM orientations of January 2027 (`2027-01-*-neta65-gsr-dcm-orientation-*.md`: a place and the same Zoom
meeting for the three) do: what they are and how to come, then the meeting ID and the passcode in a paragraph of
their own, then the language, who is welcome and a link to the agenda (`[Agenda](https://docs.google.com/…) (a Word
document).` — in Spanish `[Agenda (programa)](https://docs.google.com/…), en un documento de Word.`). With their
`passcode:` line (above) their pages show the passcode in Details and leave that paragraph out of *About this
event*; the calendars still get it.

## Online, its link on request: `online:` and `contact:`

Some online events have a link that is **not** to be published: people who want to come write and ask for it. Give
no `online_url:`; say where it is held, and whom to write to (since round 46, December 2026):

```markdown
online: zoom                     # held online, on Zoom — or google meet, teams, webex …; `online: yes` says just "Online"
contact: grapevine@neta65.org    # the e-mail address people write to (also works: contacto:)
```

The card and the event's page then say **Online on Zoom** — never "place to be announced", no map —, give the
address as a mail link, and show an **Ask by e-mail for the Zoom link** button (*Pedir por correo el enlace de Zoom*)
where **Join online** would be (on a phone's card, the short **Ask by e-mail** / *Pedir por correo*): it opens an
e-mail to that address whose
subject asks for the link and names the event and its day — "Zoom link request: Grapevine Area Chairs Service
Meeting — Wednesday, January 13, 2027". The calendars (**Add to
calendar**, the calendar feeds) get "Online on Zoom" as the place and the line "Ask by e-mail for the Zoom link:
grapevine@neta65.org"; search engines are told nothing about it (online only, as above). Say it in the text too —
"write to grapevine@neta65.org for the Zoom link" —: the page shows the address as a link by itself. Once the day is
over the button goes; the address stays as a plain "Contact" line.

`contact:` works on any event (a workshop's organizer, say): a mail link on its card and page and a "Contact" line in
the calendars — and the Status page's **Events to check** no longer lists the file under "No link": an address to
write to is a way to ask, as a page is. Write an address people may write to — the committee's, or the organizer's
office —, never a person's private one. An `online:` or `contact:` the site cannot read (`online: carrier pigeon`,
`contact: Mary`, a link in `online:` — a link people may join with goes in `online_url:`) is listed under **Event
files to fix**; the event still shows (`online:` as plain "Online"). With an `online_url:` the link decides the
platform and the **Join online** button, as before: `online:` changes nothing there.

The four **Grapevine Area Chairs Service Meetings** of 2027 (`2027-*-gv-area-chairs-service-meeting.md`, `host: gv`:
AA Grapevine holds them, for Area Grapevine chairs) are written this way: on Zoom, the link from grapevine@neta65.org,
their time in the four US time zones in one line of the text, and "(en inglés)" in their Spanish title — held in
English, as the site takes a Grapevine event to be, said where a Spanish reader sees the title (the card, the calendars,
the monthly toolkit's texts), as the Grapevine Meeting's "Reunión de Grapevine (en inglés)" does. Their
`type: service-meeting` makes their pages say "Service meeting" and leaves out the Bingo cards (nothing to print and
bring to a Zoom call).

## The flyer: `flyer:`

An event's flyer shows on its card: a **View flyer** button, and beside the card (on a computer or a
tablet) a small picture of the flyer. Both open the flyer in a preview on the page. The site can show
the flyer like that only when it is on the committee's Google Drive:

1. Put a copy of the flyer in the current Panel's **flyers** folder on the Drive
   (`2027-2028_Panel77_GVLV/flyers/`) with a name **without a date**, for example
   `Taller de Escritura de La Viña - Grupo Libro Grande, Tyler.jpg`. A name that starts with a date
   (`2026-10-26 Taller de Escritura ….jpg`) makes the site create an event from the flyer itself, and the
   event would be listed twice: a dated flyer and a file here are never taken for the same event. (The
   members' help on the Events page, "Add an event", says the same.)

   The name, without its ending (`.jpg`), is also the flyer's title on the site (the Documents page's flyers,
   for one), and the site translates titles by machine — a group's name too ("Grupo Solo por Hoy" came out as
   "Group Only for Today"). When the name contains a group's name, also add a line for it to
   `data/translations/overrides.yml`, with the group's name exactly as written in both languages — in its
   "Spanish → English" part:
   `"Taller de Escritura de La Viña - Grupo Libro Grande, Tyler": { en: "La Viña Writing Workshop - Grupo Libro Grande, Tyler" }`
   (a name in English goes in the "English → Spanish" part, with `es:`).
2. On the Drive, right-click the file → **Share** → **Copy link**, and paste the link in the file as it is
   (the committee's Drive folders are already open to anyone with the link):

```markdown
flyer: "https://drive.google.com/file/d/1gghtYzCE6Dl_IQ5_7yLueZviIK_nZqwN/view"
```

**Flyers on neta65.org can't be shown by other sites.** The Area website's bot check (Cloudflare)
turns away visitors who come from another site, so a `flyer:` that links there gets no picture on the
card (only a flyer sign) and may not open in the preview. Copy the flyer into the Drive as above. To
remember where it came from, keep the old address on the line above as a note — a line that starts with
`#` is not read:

```markdown
# flyer: a copy of https://neta65.org/wp-content/uploads/2026/09/TALLER-DE-ESCRITURA-LIBRO-GRANDE.jpeg, made 2026-10-02
flyer: "https://drive.google.com/file/d/1gghtYzCE6Dl_IQ5_7yLueZviIK_nZqwN/view"
```

If the NETA 65 calendar also lists the event with its flyer (see below), the file's own flyer is the
one shown.

## An event La Viña or Grapevine holds: `host:`

Events here are ours (NETA 65) unless the file says otherwise. For an event that **La Viña** or
**Grapevine** holds themselves, add `host: lv` (or `host: gv`): it shows with the Grapevine / La Viña
calendars on the Events page, in that magazine's colour. Its usual use: a month when La Viña holds its
monthly workshop (`lv-monthly-workshop` in `config/site.yml`) on another day — put the rule's date in
that event's `skip_dates:` and add the new day here, with the same Zoom link:

```markdown
---
title: "La Viña Monthly Virtual Workshop (in Spanish)"
title_es: "Taller Mensual y Virtual de La Viña"
start: 2026-11-18T14:00:00-06:00
end: 2026-11-18T15:00:00-06:00
online_url: "https://us06web.zoom.us/j/81595931777"
meeting_id: "815 9593 1777"
host: lv
lang: en
---
The week before Thanksgiving.
```

La Viña's own calendar lists the same day too: with the same Zoom link the two are recognized as one
event and shown once (this file wins). (Without a file, La Viña's listing of a skipped month still
shows by itself, as that month's date of the workshop — with its title, Zoom ID and flyer, but the day
only, as La Viña's calendar gives no time; a file adds the time.) `host:` takes `neta`, `lv` or `gv`
(also "La Viña", "Grapevine"); anything else — the group or district that hosts a workshop, say — is a
slip: the event still shows, as ours, and the Status page lists the line to fix (the hosting group goes
in the description).

## Someone else organizes it: `organizer:`

The site says who organizes each event: under "Organized by" on the event's own page, and to search
engines (in the page's hidden data). It says our committee, the Area for the Area's own events (assemblies, ACMs, the GSR/DCM
orientations), or La Viña / AA Grapevine for an event with `host: lv` / `gv` (then `organizer:` is not
used). When **another committee or group** organizes the event — a district's La Viña workshop, say —
write its name:

```markdown
organizer: "District 87 La Viña Committee"
organizer_url: "https://example.org/district-87/"   # optional — its web page, starting with https://
```

Write the name of a **committee or group only, never a person's name** (search engines show it). Use the
committee's own name, as its flyer or its text writes it; the same words are used on the English and the
Spanish page. `organizer_url:` is optional; leave it out when the committee has no page of its own. A name
with a web or e-mail address in it, a name longer than 100 characters, or a page that does not start with
`https://` is left out (search engines are then told what they were before) and the Status page lists the
line to fix; the event still shows. Nothing else changes: the card, the calendars and the colour stay the
same, and the group that hosts the event still goes in `location:` and the description.

## The district and the language: `district:`, `language:` (optional)

The Events page has filters (since November 2026): the kind of event, the language it is held in, in person or
online, the city — and the district, once an event names one. Two optional lines feed them:

```markdown
district: 87            # the number of the district that holds it (also "District 87", "Distrito 87")
language: es            # the language it is held in: en, es or both (also English, Spanish, bilingual, español …)
```

`language:` is not `lang:`: `lang:` says the language the file is **written** in (and how a date in numbers only
is read), `language:` the language the event is **held** in — an English file about a Spanish-language workshop
has `lang: en` and `language: es`. `district:` shows on the event's card ("District 87" / "Distrito 87") and in its
page's Details. Write it only
when you know it — never guess a district for an event. `language:` is needed only when the site's own guess is
wrong: without it an event is "Spanish" when La Viña holds it, it comes from La Viña's calendar, its file is tagged
`la-vina` or its title or summary says "(in Spanish)"; "Bilingual" when its title or summary says so ("bilingual",
"in English and Spanish"); otherwise "English". The event's own page says the language in its Details only when
one of these says it (or it is a Grapevine event whose own words are not Spanish: English) — since round 39 an event that says nothing (an Area
assembly, which may be interpreted; the GV/LV booth, held in both languages) has no "Language" line there rather
than a guessed "English": `language: both` (or `en`, `es`) gives it one. A value the site cannot read (`district: north`, `language:
french`) is left out and the Status page lists the line to fix; the event still shows. (The city comes from
`location:` — "…, Garland, TX 75041" — by itself.)

## The same event on the NETA 65 calendar

The site can also read the NETA 65 workshop calendar (`config/site.yml` →
`sources:` → `ics_feeds:`). An event that is both there and in this folder is shown
**once**: this file wins (with your own Spanish), and the calendar only fills in
what the file leaves out (the flyer, the event page link, a venue your file still
gives as "Venue to be announced"). Both must start **the same day**; then they are
matched by their neta65.org event page (`url:`), or by a similar title at about the
same time — so keep `url:` pointing to the event's page on neta65.org when there is
one. A workshop or a booth *at* an assembly is never mixed up with the assembly.

When the calendar says something this file does not — its event page on another
date, another start time, or a real venue while the file says "Venue to be
announced" — the run summary (GitHub → **Actions** → the latest run) shows a
**Check:** line with the file's name. Update the file; nothing else is needed.

## An event of the magazines' calendars, written up: `type: calendar`

(Since round 50, December 2026.) An event that only Grapevine's or La Viña's own calendar lists — the Longview
"XLII Reunión de A.A. Zona Norte de Texas", say — shows with what the listing gives (the day, a place as typed there,
no time, no Spanish of its own). To give it a full page, write a file for it **named as its page is now**
(`/events/2027-01-29-xlii-reunion-de-a-a-zona-norte-de-texas-a-a-un-camino/` →
`2027-01-29-xlii-reunion-de-a-a-zona-norte-de-texas-a-a-un-camino.md`, so its address stays the same), with:

- `url:` the listing's own page on aalavina.org or aagrapevine.org, and the **same start day**: the sync then takes
  the two for one event and shows yours alone (as for the NETA 65 calendar above); the listing's old addresses on
  this site (`/events/ev-lvcal-…/`, and its readable one if your file's name is another) send people on to your page —
  for good: they stay with your file after every later update, even once the magazine takes its listing down;
- `type: calendar` and the magazine's tag (`tags: [la-vina]` or `[grapevine]`): it is still shown as the calendar's
  event — with the GV & LV calendars on the Events page, "La Viña calendar", in its colour —, never as one of ours;
- `organizer:` who holds it, as the listing names them (a group, never a person) — the page says it under "Organized
  by", and search engines are told;
- the place as `location:` (with its street: a map link, and search engines get the event), the days as `start:` /
  `end:` (only the days when no time is announced — never a guessed hour), your Spanish (`title_es:`, `summary_es:`).

Example: `content/events/2027-01-29-xlii-reunion-de-a-a-zona-norte-de-texas-a-a-un-camino.md`. The page changes at the
next update (about 3 minutes after you save).

## Our dates win for good: `confirmed: true`

When the committee has checked an event's date, time and place itself (and the
NETA 65 calendar still shows something else), add:

```markdown
confirmed: true            # also works: yes, sí
```

From then on the file always wins: its date, time and place are never changed by
the calendar, the calendar's copy of the same event page (`url:`) is never shown as
a second event or on another date, and there is no **Check:** line for it any more
(only a quiet note in the run's log). Keep `url:` pointing to the event's page. If
neta65.org later uses that same page for a *new* workshop, add a file for the new
date (or delete the `confirmed: true` line once the event is over).
`confirmed` is only about the calendar: an event whose details are still open keeps
`tentative: true` as well.

While neta65.org blocks our robot (the **Status** page says so), the calendar is
not read at all: a workshop or assembly shows on the Events page only when it has a
file here.
