# Raffle number picker: a free door-prize drawing from the badge numbers

> Part of the [how-to guide](README.md). This page is for committee members and event organizers who want to give
> away door prizes at an assembly, a workshop or our table: the **Raffle number picker** (*Sorteo de números*) under
> **Committee › Games**. It covers what it is, how to number the badges, how to set up and run the drawing, presentation
> mode on a TV, the results, using it without Wi-Fi, and where the code is. The other games: [Games](games.md).

> **Addresses in this guide are written short.** `/games/raffle/` means `https://grapevine.neta65.org/games/raffle/`,
> and `/es/games/raffle/` is the same page in Spanish.

**Contents**

1. [What it is](#1-what-it-is)
2. [Quick start: door prizes this Saturday](#2-quick-start-door-prizes-this-saturday)
3. [Numbering the badges](#3-numbering-the-badges)
4. [Set up the drawing, step by step](#4-set-up-the-drawing-step-by-step) —
   [the numbers on the badges](#41-the-numbers-on-the-badges) · [how the numbers look](#42-how-the-numbers-look) ·
   [the prizes](#43-the-prizes)
5. [Drawing the numbers](#5-drawing-the-numbers)
6. [Presentation mode (a TV or a projector)](#6-presentation-mode-a-tv-or-a-projector)
7. [The results: copy them, or download a CSV file](#7-the-results-copy-them-or-download-a-csv-file)
8. [Without Wi-Fi, and what the browser keeps](#8-without-wi-fi-and-what-the-browser-keeps)
9. [The AA way](#9-the-aa-way)
10. [Troubleshooting](#10-troubleshooting)
11. [Going further: where the code is](#11-going-further-where-the-code-is)

---

## 1. What it is

A page of **Games** (the menu's **Committee → Games**), `/games/raffle/` (Spanish `/es/games/raffle/`), that draws
numbers for **door prizes** from the numbers already written on the **registration badges**. Nothing is sold and no
ticket is bought or printed: everyone with a badge is in. You type the badges' numbers and the prizes, then press
**Draw a number** at the event; the page shows the number big, with the prize it is for, and keeps the list of every
number drawn.

It is **for the screen only** — a phone, a tablet, a laptop, or a TV through presentation mode. There is no Print
button (the browser's own Print gives a plain list of the numbers drawn, when you need one on paper: section
[7](#7-the-results-copy-them-or-download-a-csv-file)).

Every number is drawn **fairly**: each number still in the drawing is exactly as likely as any other, drawn with the
browser's secure random numbers (never a "pretend" random), and a number never comes up twice.

---

## 2. Quick start: door prizes this Saturday

1. **At home, with a connection,** open `/games/raffle/` on the device you will take (Committee → Games → *Raffle
   number picker*).
2. In **Numbers on the badges**, type the badges' numbers: `1-150` (or `1-150, 201-260, 300`).
3. In **Prizes**, press **Add a prize** (or a **Quick add** chip) for each prize, and set **How many**.
4. Close the page. At the event, open it again — it works **without Wi-Fi**, and your setup is still there.
5. Press **Draw a number**. Call the number out. If the person comes up, press **Claimed**; if nobody does, press
   **Not here — draw again**. Repeat until the prizes are gone.
6. Afterwards: **Copy the results** or **Download the results (CSV)** if the organizers want a record, then **Start
   over**.

---

## 3. Numbering the badges

The picker draws **badge numbers**, so the badges need numbers — that is all the "tickets" there are:

- Write or stamp a number on each **registration badge** as people sign in: 1, 2, 3, … The page only needs to know
  which numbers were handed out.
- **A range per table or per day** works too: Saturday's badges `1-300`, Sunday's `301-500`; the English table's
  `1-200` and the Spanish table's `201-400`. Type all the ranges, or only today's.
- **Pre-numbered badges** that were not all handed out: type the whole range, and the unused numbers in **Leave out**.
- **People still registering while you draw** (an assembly that signs people in all day): the setup is locked once
  the first number is drawn, so type **the whole stack of badges you may hand out** up front (`1-500`, even if 320
  are out so far). A number nobody has is simply called, nobody comes up, and **Not here — draw again** draws another
  for the same prize. A badge found not handed out works the same way. A prize you forgot can be given at the end as
  an **extra** draw.
- **Letters on the badges** (`A-001`, `GV12`)? Type only the numbers in the box, and set the letters under **How the
  numbers look → With a prefix** so the screen shows them as on the badges.
- **First names only** on badges, as always. The drawing calls a **number**, never a name, and keeps no names.

---

## 4. Set up the drawing, step by step

The setup is on the left (on a phone: first, with **Go to the drawing** links down to the drawing). Everything is
checked as you type, and the count of numbers in the drawing shows under the boxes. **Once the first number is drawn,
the setup is locked** (so the drawing stays fair and its record stays true): to change it, **Undo last** until no
number is drawn, or **Start over**.

### 4.1 The numbers on the badges

**The badges' numbers** — ranges and single numbers, in any mix:

| You type | It means |
|---|---|
| `1-150, 201-260, 300` | 1 to 150, 201 to 260, and 300 (211 numbers) |
| `1 – 150` or `1—150` | a range with an en or em dash, spaces or not |
| `1 to 150`, `1 a 150`, `1 al 150`, `1 hasta 150` | a range in words (with spaces around the word) |
| one per line, or `;` between them | the same: commas, semicolons, spaces and new lines all separate |
| `007` | 7 (leading zeros are fine) |
| `150-1` | 1 to 150 (read the right way round; the page says so) |
| `1-150, 100-200` | 1 to 200: overlapping pieces are merged and the page says so; the numbers in both count once |

**Leave out (optional)** — numbers that were not handed out (`13, 40-45`): they are never drawn. A number there that is
not on the badges is said and changes nothing.

**Mistakes** are listed under the boxes in the order they are in the box, each with the piece and its line —
*“1.000” (line 2): numbers only* — and a **Show** button that selects that piece in its box. The drawing waits until
they are fixed:

- a sign that has no place in a list (`1.000`, `#5`), letters (`A-5`: see the prefix above), a range missing its first
  or last number (`-5`, `5-`), two dashes (`1-5-9`);
- a **thousands comma**: `1,000` reads as two numbers, 1 and 0, so the page asks you to write `1000` — or, for two
  numbers, to put a space after the comma (`100, 200`). Right after a range the comma is a list's when another range
  follows, with or without spaces around the dash (`1-150,201-260` and `1 - 150,201 - 260` are the same two ranges),
  or when one range would be too big for a drawing (`1-150,300` is 1 to 150 and 300). The page asks when it could be
  either: `1-2,500` is 1 to 2 and 500 — or 1 to 2,500? Write `1-2500` for 2,500 badges, or `1-2, 500` for the three
  numbers. It asks too when the range would read backwards or as one number (`1-1,500`);
- a **space inside a number** — thousands written with a space, as Spanish pages often do (`10 000`, `1-10 000`):
  read as two numbers that would be 10 and 0, so the page asks you to write `10000` (or, for two numbers, to put a
  comma between them). A space is also the list's own separator, so the page asks only where the list cannot be what
  you meant: 3 digits starting with 0 after a number that does not (`1 000`, `25 075`). `1-150 300`, `001 050` (badges
  printed with zeros) and `1-2 500` (1 to 2, and 500) are read as lists;
- numbers go up to **9,999,999**, and a drawing takes up to **100,000** numbers (after the left-out ones); the box
  holds 20,000 characters (a longer paste is said: nothing past that is read).

### 4.2 How the numbers look

How the big number and the list show each number: **Plain** (`7`), **Zero-padded** to 2–7 digits (`007`, as printed on
many badges), or **With a prefix** (`A-7`; up to 8 characters). The line under it shows an example from your numbers.

### 4.3 The prizes

- **Add a prize** adds a row: type its **name**, set **How many** (1–999). **Quick add** adds a ready one (Grapevine or
  La Viña book, magazine, bookmark, candy, sticker); you can rename it.
- The arrows move a prize **up** or **down**; the bin removes it.
- **Draw order**: **Top to bottom** (the list's order), or **Bottom to top (grand prize last)** — put the grand prize
  first in the list and it is drawn for last, after the small ones. The line under it says the order: *Drawn in this
  order: Candy ×5 → Bookmark ×3 → Big Book*.
- **No prizes at all** is fine too: the page just draws numbers.
- Prizes are **small things**: literature, a magazine, a bookmark, candy, a sticker.

---

## 5. Drawing the numbers

On the right (on a phone or a tablet, first once a number is drawn: the page moves it above the setup with the first
number and brings the number into sight — and puts it back under the setup, with the **Draw a number** button in
sight, when that number is undone or after **Start over**):

- **Draw a number** — the number is chosen at once (and kept), the digits roll for two seconds and stop on it, and the
  prize shows under it: *For: Candy (2 of 5)*. Screen readers hear the number and the prize. With **less motion** (the
  device's setting, or the site's **Aa** panel) the digits don't roll: the number fades in.
- **Claimed** — the person came up and took the prize; the next draw is for the next prize. (The button goes away once
  pressed; with the keyboard, the focus moves on to **Draw a number**.)
- **Not here — draw again** — nobody came: that number is **out for good**, and a new number is drawn **for the same
  prize**.
- **Draw a number** while a number is still waiting counts the waiting one as **claimed** (the usual case: the person
  came up while you were calling the next).
- **Undo last** — takes back the last step: a claim or a "not here" goes back to waiting; a draw goes away and its number
  goes back into the drawing. Press it again to go further back.
- **When every prize is given**, the page says so; you can keep drawing — those numbers are marked *Extra draw*.
- **A double click (or a double tap) draws one number.** While a number is being shown — its two-second roll, or a
  moment with less motion — **Draw a number**, **Claimed**, **Not here — draw again** and **Undo last** wait: a second
  press does nothing, so no number is drawn, or counted as claimed, before anyone saw it.
- The counts under the buttons: *12 drawn · 198 left · 3 of 9 prizes given*. When every number is drawn, it says so.
- **Numbers drawn** — the list, newest first: #, number, prize, time, status (*Claimed*, *Not here*, *Waiting*). The
  screen shows the last 200; the copied results, the CSV file and the printed list have every one.

---

## 6. Presentation mode (a TV or a projector)

**Presentation mode** (above the big number) shows only the number, its prize and the buttons, very big, on a deep
purple screen — full screen where the browser allows it, else the page's own full view.

- **Space** draws a number; **Enter** presses the button that has the focus (or draws); **Esc** leaves, and the
  keyboard focus goes back to the **Presentation mode** button.
- Screen readers hear the number, its prize, *claimed* and *undone* in presentation mode too.
- The screen **stays on** while it is open (where the browser allows it).
- Its last line says "© 2026 grapevine.neta65.org", small, with the current year (on the page, under the drawing, too).
- Connect the laptop to the TV or projector first, then open presentation mode on that screen.

---

## 7. The results: copy them, or download a CSV file

- **Copy the results** copies a short list to paste in an e-mail or a message — the drawing's date (the day of its
  first number), then one line a number:
  *1. 042 · Big Book · Claimed · 7:42 PM*. If the browser cannot copy, the list shows in a box, selected, to copy by
  hand.
- **Download the results (CSV)** saves a file (`raffle-results-2026-11-30-1942.csv`; in Spanish
  `sorteo-resultados-…`) with the columns **#, Number, Prize, Status, Time** in the page's language. It opens in Excel,
  Google Sheets or LibreOffice with accents and ñ intact (UTF-8 with a BOM). A prize named like a formula
  (`=…`, `+…`, `-…`, `@…`) gets a `'` in front so a spreadsheet never runs it. (Excel shows `007` as `7`; the badge
  number is the same.)
- The browser's **Print** (Ctrl+P, or the menu) prints the list of numbers drawn, plainly, under the title and the
  drawing's date, with 0.4-inch margins. At the foot of each page (since round 43): the games' **Meetings & contact** strip
  — our meetings, how to write to us and the QR code to our site ([games.md](games.md)) — and "© 2026
  grapevine.neta65.org" with the year it is printed. Nothing prints after the list (since round 44 the site footer's
  reprint notice is left off, as on every game's sheets), so a list that ends at the very foot of a page never leaves a
  last sheet without the strip. **Safari** (iPhone, iPad, Mac) is the exception: it prints the list's foot — the strip
  and the © line — only once, at the end of the list, so a list longer than one page has the strip on its last sheet
  only. To have it on every sheet of a long list, print it from Chrome, Edge or Firefox (the other games' sheets carry
  it on every page in Safari too). The switch **Meetings & contact** under the list is greyed out, on, with the line *Always printed with
  the list.* (the raffle's own words, never "every page", because of Safari): since December 4, 2026 the strip is
  required on every printed page (a browser that kept it off prints it all the
  same). Where the owner lets visitors leave it off (`config/site.yml` → `games: contact_optional: true`), the switch takes
  the strip off; that browser remembers it (**Clear everything** puts it back on). It is no part of the setup: it can
  change at any time, also while the setup is locked.

---

## 8. Without Wi-Fi, and what the browser keeps

- **Open the page once with a connection** on the device you will use: the site keeps it, and it works at the table
  **without Wi-Fi** (the site's **Saved pages & app**, `/offline/`, says more about offline use).
- **The setup and the drawing stay in that browser** (`localStorage` under `gv-games:raffle`): a reload, a closed tab,
  even a restart lose nothing — open the page again and *Your drawing is back*. Nothing you type is sent anywhere. (The
  printed list's switch, when it is off: `gv-games:raffle:print`.)
- **Two tabs** of the page in the same browser follow each other. If both draw at the very same moment, the last
  change wins (a change made during the other tab's roll is taken up when the roll ends) — draw from one tab.
- In a **private window** (or with storage blocked) the page works but keeps nothing: it says so — keep that tab open
  until the end, and copy or download the results.
- **Storage full** (the site's other pages, such as the expenses ledger, share the browser's room): the page says it
  is not keeping the drawing, and it never leaves an older copy behind that a reload would bring back as if it were
  whole. On the next visit it says the last drawing could not be kept (when even a few bytes still fit there): use
  the results you copied or downloaded.
- **Start over** asks first: **Clear the numbers drawn** (the badges' numbers and the prizes stay, for the next
  drawing) or **Clear everything**.

---

## 9. The AA way

- **Free, never sold.** Everyone with a badge is in; nobody pays to play. In keeping with the **Seventh Tradition** —
  our groups pay their own way — we never sell chances or raffle tickets. The badges' numbers are the only "tickets".
- **Small prizes:** literature, a magazine, a bookmark, candy, a sticker.
- **Ask first:** check with the event's organizers before a drawing, and keep it short — the meeting comes first.
- **Numbers, not names:** the drawing calls a badge number, so nobody's name is said aloud or kept.

---

## 10. Troubleshooting

| What you see | What to do |
|---|---|
| *Fix the mistakes below to start.* | Read the list under the boxes; **Show** selects the piece to fix. |
| A thousands comma message for `100,200` | A comma right between digits reads as a thousands separator: type `100, 200` (a space after the comma) for two numbers, or `100200` for one. |
| A thousands comma message for `1-2,500` | It could be 1 to 2 and 500, or 1 to 2,500: write `1-2500` for one range, or `1-2, 500` for the three numbers. |
| A space message for `10 000` or `1 050` | A space inside a number splits it in two (10 and 0): write `10000` for one number — or, for two, put a comma between them (`1, 050`). |
| The boxes are grey and can't be changed | A drawing is under way. **Undo last** until no number is drawn, or **Start over**. |
| *This browser is not keeping the drawing* | A private window, or storage blocked or full: keep the tab open until the end and copy or download the results, or use a normal window. |
| *This browser’s storage was full, so the last drawing could not be kept* | The drawing was not kept after a point (the number of draws is said): use the results you copied or downloaded. |
| *This browser cannot draw fairly* | A very old browser without secure random numbers: open the page in a current Chrome, Edge, Safari or Firefox. |
| The page does not open at the event | It was never opened on that device with a connection: open it once at home first. |
| Space does nothing | Space draws in **presentation mode**; on the page, press the **Draw a number** button (Space or Enter on it works too). |
| *The drawing kept in this browser could not be read* | The kept drawing was damaged (or from a much older version of the page): the page started fresh. |

---

## 11. Going further: where the code is

| What | Where |
|---|---|
| The page (EN + ES) | `src/pages/games-raffle.njk` → `/games/raffle/`, `/es/games/raffle/` (pageKey `games`: the menu marks Committee › Games; the breadcrumb is Home › Games › Raffle number picker) |
| The logic (pure, also run in Node by the tests) | `src/assets/js/raffle-core.js` → `window.GVRaffle`: reading the badges' numbers (`parse`), the pool and its index → number mapping (no array of 100,000 numbers is ever built), the fair draw (`GVGames.unbiasedIndex` with `crypto.getRandomValues`), Claimed / Not here / Undo, the prizes and their order, keeping it (`serialize` / `deserialize`, with a version), the results as text and CSV |
| The screen | `src/assets/js/raffle.js` (Alpine `raffleApp`): the form, the live check, the digit roll, presentation mode, the history, copying and the CSV download, storage |
| Shared with the other games | `src/assets/js/games-core.js` (`GVGames`), `src/assets/js/games-ui.js` (`GVGamesUI`: storage, the live region, reduced motion, wake lock, full screen, the crypto source) |
| The words | `src/_i18n/raffle.json` (`raffle.*`; `raffle.ui.*` are the script's) — both languages, always ([Translations](translations.md)) |
| The look | `src/assets/css/areas/raffle.css` (classes `rfl-`), linked through `src/assets/css/raffle.css` with the games' shared frame `areas/games.css` |
| The site search entry | `eleventy/filters/library.js` (`page:games-raffle`, words `search.kw.raffle`) |
| Tests | `tests/test_r40_raffle.py` (the core in Node: the parser, hostile input, the mapping against a brute-force set, no repeats, uniformity, the steps, keeping it, the CSV, speed with a 100,000-number pool; the built pages), `tests/browser/test_r40_raffle.py` (in a real browser: setup → draw → claimed / not here / undo, a reload, Start over, a double click drawing one number, presentation mode and Space — the focus coming back, screen readers hearing it, relaxed spacing on a phone and a TV —, the CSV download and the printed list, a full storage, two tabs, offline after one visit, a 320px phone at 150 % text), `tests/browser/test_r40_late_frames.py` (the focus moves with every animation frame late, as on a phone: Claimed → Draw, Start over → Keep it, presentation mode's Draw); the printed list's strip, its switch, "© …" and presentation mode's: `tests/test_r43_wheel.py`, `tests/browser/test_r43_wheel.py` |

The raffle has **no file in `content/`**: everything is typed on the page at the event
([content/games/README.md](../content/games/README.md)).
