# Games: Bingo, Word Search, Crossword, Missing Titles, the Prize Wheel, the raffle and Three on the Vine

> Part of the [how-to guide](README.md). This page is for committee members, GVRs and RLVs who take a game to a home
> group, a district meeting, an assembly, a workshop or our table — and for whoever looks after the site's code. It
> covers the **Games** section (*Juegos*) under **Committee → Games**: what each game is for, printing and saving as
> PDF, the game code and the link, using the wheel, the raffle and Three on the Vine at a table without Wi-Fi, the AA way, where the
> words live, and how to add a game. Each game has its own guide too (below).

> **Addresses in this guide are written short.** `/games/` means `https://grapevine.neta65.org/games/`, and
> `/es/games/` is the same page in Spanish.

**Contents**

1. [What it is](#1-what-it-is)
2. [The games at a glance](#2-the-games-at-a-glance)
3. [Quick start](#3-quick-start)
4. [Printing and saving as PDF](#4-printing-and-saving-as-pdf)
5. [The game code and the link](#5-the-game-code-and-the-link)
6. [At the table: the Prize Wheel, the raffle and Three on the Vine](#6-at-the-table-the-prize-wheel-the-raffle-and-three-on-the-vine)
7. [Games the AA way](#7-games-the-aa-way)
8. [Where the words live](#8-where-the-words-live)
9. [Each game](#9-each-game)
10. [Adding a game](#10-adding-a-game)
11. [Where the code is](#11-where-the-code-is)
12. [Troubleshooting](#12-troubleshooting)
13. [See also](#13-see-also)

---

## 1. What it is

`/games/` (Spanish `/es/games/`) is the hub of the committee's games, in the menu under **Committee → Games**
(*Comité → Juegos*), between *Bulletin* and *Tracker*; the phone menu has it in the same place, and so does the
footer; since round 43 Home's *More on this site* has a **Games** card too. It is
also a tab, **Games** (*Juegos*), in the row of tabs under the title of every Committee page
(Meetings · Events · Documents · Photos · Bulletin · Games · Tracker — the owner's choice of November 30, 2026;
Documents since round 41, the Portfolio's tab before), and
the hub shows that row too, with Games marked. Since round 43 (December 2026, the owner's request) **each game's own
page has that row under its title too, with a second row under it, the games**: *All games* (*Todos*, the hub) · Bingo
· Word Search · Crossword · Missing Titles · Prize Wheel · Raffle — so from any game one tap goes to another one, to
the hub or to any other Committee page (since round 52 also · Three on the Vine — its tab says *Racimo* in Spanish,
the whole name does not fit on a tablet). *Games* is tinted in the first row (you are in that section), the game you are
on is the filled tab of the second. On a phone each row scrolls sideways by itself, with your tab in view; on paper, in
full screen and in presentation mode there are no rows. The hub has four parts:

- **Printable games** — games you make on the page, then print or save as a PDF: **Bingo**, **Word Search**
  (*Sopa de letras*), **Crossword** (*Crucigrama*) and **Missing Titles** (*Títulos escondidos*).
- **At the event** — games played on a phone, a tablet or a laptop at the table: the **Prize Wheel** (*Rueda de
  premios*; it prints too), the **Raffle number picker** (*Sorteo de números*; its list of the numbers drawn prints
  with the browser's own Print) and, since round 52, **Three on the Vine** (*Tres en racimo*: tic-tac-toe with question
  cards about Grapevine, La Viña and AA, for 1 player against the computer or 2 players / 2 teams; it prints a table
  set too — the board, its pieces and the question cards).
- **Tips for games at AA events** — first names only, small prizes, nothing sold, ask the organizers first, how to
  save a PDF, how to use the wheel, the raffle and Three on the Vine without Wi-Fi.
- **Questions?** — the committee's e-mail (`config/site.yml` `contact_email`, today grapevine@neta65.org).

Each game has a card: its icon, its name, one or two lines on what it is, a **Print** and / or **On screen** label,
and one button. A game shows on the hub **only once its page exists** (section [10](#10-adding-a-game)), so the hub
never links to a page that is not there. The words follow: the line under the title says "play them on a screen" only
when an *At the event* game is there, the raffle's tip (*A free drawing*) shows with the raffle page, the *No Wi-Fi*
tip with the Prize Wheel, the raffle and Three on the Vine (it names all three), and Bingo's **More games** card names
the other games that are there.

Everything works in both languages: every page is at `/games/…` and `/es/games/…`, and a printed sheet's language is
chosen apart from the page's (an English page can print Spanish sheets, and the other way round). Nothing to sign up
for, nothing sent anywhere: the pages remember your last settings in your own browser only.

**Bingo moved here in round 40 (November 2026).** It was the GVR / RLV corner's page `/gvr/bingo/`; that address still
works and forwards to `/games/bingo/` with any settings in its link, so a link or a QR code made before keeps making
the very same cards. The corner keeps its **Bingo** section (GVRs and RLVs are the cards' first audience), with a
**More games** link to this hub.

---

## 2. The games at a glance

| Game | Address | For | Print / screen | Its words and lists | Its guide |
|---|---|---|---|---|---|
| **Bingo** (*Bingo de La Viña y Grapevine*) | `/games/bingo/` | Cards that get people meeting, reading and talking — grids 3×3 to 10×10, every card different | Print | `content/bingo/bingo.csv` (the squares), `src/_i18n/bingo.json` | [bingo.md](bingo.md) |
| **Word Search** (*Sopa de letras*) | `/games/word-search/` | Grapevine and La Viña words hidden in a grid — easy to expert, with an answer key | Print | `content/games/word-search.csv`, its own `src/_i18n/` file | [word-search.md](word-search.md) |
| **Crossword** (*Crucigrama*) | `/games/crossword/` | Clues about Grapevine, La Viña, the books and our history — easy with a word bank, or hard | Print | `content/games/crossword.csv`, its own `src/_i18n/` file | [crossword.md](crossword.md) |
| **Missing Titles** (*Títulos escondidos*) | `/games/missing-titles/` | Match Grapevine and La Viña book covers with their titles — a sheet, memory cards or cards to show a group | Print | the store's books the site reads every day (the Shop's `#books`), its own `src/_i18n/` file | [missing-titles.md](missing-titles.md) |
| **Prize Wheel** (*Rueda de premios*) | `/games/prize-wheel/` | Spin for a small prize at our table — 2, 4 or 8 prizes, ready-made or your own | Screen and print | `content/games/prize-wheel.csv` (the ready-made prizes), its own `src/_i18n/` file | [prize-wheel.md](prize-wheel.md) |
| **Raffle number picker** (*Sorteo de números*) | `/games/raffle/` | A free door-prize drawing from the numbers on the registration badges — no tickets to buy or print | Screen (its list prints with the browser's own Print) | nothing on the site: the numbers and prizes are typed at the event | [raffle.md](raffle.md) |
| **Three on the Vine** (*Tres en racimo*) | `/games/tic-tac-toe/` | Tic-tac-toe on a vine — grapes against leaves, every square a question card; 1 player against the computer or 2 players / 2 teams, 3 × 3 to 5 × 5, the Harvest twist, a series; a table set to print (the board & pieces, question cards 8 a page with the answer upside down) | Screen and print | `content/games/tic-tac-toe.csv` (the question cards), its own `src/_i18n/` file | [tic-tac-toe.md](tic-tac-toe.md) |

The words every game shares — the hub's, the builder's buttons and labels, the words printed on every sheet — are in
`src/_i18n/games.json` (section [8](#8-where-the-words-live)).

---

## 3. Quick start

**A printable game for this weekend** (Bingo, Word Search, Crossword, Missing Titles):

1. Open `/games/` (**Committee → Games**) and press the game's button.
2. Pick the **language of the sheet**, the **difficulty** (or the grid, for Bingo) and anything else you like —
   everything has a sensible starting value.
3. Choose **how many sheets** (every sheet different, or all the same), the **paper** (Letter or A4) and its
   **orientation**.
4. Look at the **preview** (on the right; under the settings on a phone — **See the sheet and print it** takes you
   there): the arrows beside "Sheet 1 of 10" show each one.
5. Press **Print or save as PDF**. In the print window, choose your printer, or **Save as PDF** to keep the file or
   send it to someone.

**At the table** (the Prize Wheel, the raffle, Three on the Vine): open the page once at home with a connection, set it
up (the prizes, the badge numbers, the players and the cards), then use it at the event — it keeps working without Wi-Fi (section [6](#6-at-the-table-the-prize-wheel-the-raffle-and-three-on-the-vine)).

---

## 4. Printing and saving as PDF

Every printable game works the same way:

- **Print or save as PDF** opens the browser's print window with **only the sheets**, one a page, at the paper's
  size (the builder adds the page size while printing). The browser's own **Print** (Ctrl+P, or the menu) gives the
  same sheets.
- **A PDF:** choose **Save as PDF** as the printer. On an iPhone or iPad: tap the Share button in the print options,
  then **Save to Files**. **More help with printing** under the button says the same.
- **Paper:** set the builder's **Paper** to the paper in the printer (Letter 8.5 × 11 in, or A4 210 × 297 mm). In
  the print window keep the scale at 100 % ("Default" / "Actual size"), and untick **Headers and footers** if the
  date or the page's address shows on the sheets.
- **The margins are 0.4 in** on every game's sheets (as on Bingo's cards, since round 43; the raffle's printed list too).
- **The settings of a sheet come in one order** in every game that has them: its title, its instructions, the name
  line, *Meetings & contact*, then the paper, the orientation and the ink (the Prize Wheel's title and ink are its look on
  the screen too: under *Look*, before *Print*; Three on the Vine's table set has the switch and the paper: always upright,
  thin lines of ink).
- **Meetings & contact** — the strip Bingo's cards have, on every game's sheets since round 43, and at the foot of the
  raffle's printed list (each page of it; in Safari only at the end of the list — [raffle.md](raffle.md)): our Grapevine
  Meeting and the committee meeting, how to write to us, and the QR code to our site
  (the sheet language's home page). Each game puts it where its puzzle, covers or wheel stay biggest (its guide says
  where). **Since December 4, 2026 it is required** (the owner: "USERS MUST print with meetings and contact info"):
  **every page a game prints carries it, answer keys too**, and each game's *Meetings & contact* switch stays where it
  was, greyed out and on, with the line *Always printed: every page carries it.* (the Raffle's: *Always printed with
  the list.*, as Safari prints a long list's foot only once — [raffle.md](raffle.md)). A link or a browser that kept it off
  prints it all the same (`info=0` in a Word Search, Crossword, Missing Titles or Prize Wheel link, `strip=0` in a Bingo
  link, the raffle's kept choice). Where a page had no room for it, the page gives way: a key a little smaller, Missing
  Titles' full pages of memory cards with all the cards a little smaller, a Crossword with very many clues of your own
  with a word or two fewer. One setting decides it for all seven games that print: `config/site.yml` → `games: contact_optional`
  ([settings.md 3.14b](settings.md#314b-games--the-printable-games)). `false` (today): required. `true` lets a visitor
  turn it off again, as before: then it is **on at first**, the switch takes it off, a link to the settings remembers
  it (the raffle, which has no such link: that browser does), and an answer key — and a page of memory cards that is
  full — has none. Nobody types it: the
  days, times, place and addresses are the site's own (`config/site.yml`, the same facts as Bingo's: `bingo.info`), so a
  change there changes every game's sheets with the next build — "from Jan 6" goes away by itself once that day is past.
  It never sticks out of its box (a fixed size for its width; Bingo's takes what its card can spare), and the box has
  room for the whole lines in both languages (*1st Wednesday of the month, 7 – 8 PM Central, Google Meet*); only a sheet
  that is full (a Hard crossword, forty words, very many covers) takes a smaller box, with shorter lines where these do
  not fit (*1st Wed · 7 PM · Google Meet* → *1st Wed · 7 PM*). 7 points or more (Large print: 9 or more; Bingo's small
  cards: 6).
- **Instructions** (Word Search, Crossword, Missing Titles) — the line under the title, in your own words: as much as you
  like in the box, **two lines on the sheet**. The sheet makes them a little smaller when that helps (8 points at least;
  11 on a Large print sheet), and leaves out what still does not fit, after a whole word, with "…" — the line under the
  box says what is left out. One line break of your own is kept. Bingo's *How to play* in your own words follows the same
  rule ([bingo.md](bingo.md)).
- **The small print** says which sheet it is at the left ("Puzzle 1 of 10 · Code K7Q2", the Prize Wheel's page, the
  raffle's title and day; Bingo's "First names only …") and **"© 2026 grapevine.neta65.org"** at the right, with the year
  it is drawn or printed (Central time; nobody has to change it in January). AA Grapevine's own copyright line (Missing
  Titles' covers) stays as it is, under it.
- **Nothing on paper is smaller than 7 points** (Bingo's cards: 6), and no sheet runs onto a second page: each game makes
  its words, grids and covers fit the page (a game that cannot, with your settings, says so and what to change).
- **An answer key** (Word Search, Crossword, Missing Titles) prints after the sheets, or not at all — your choice.
- **Large print** (Word Search, Crossword) makes everything bigger, with fewer or smaller grids.
- **Black & white (ink saver)**: white paper and black ink, no colour fills (the Crossword has no such setting: its grid
  is lines alone).
- **Without JavaScript** a printable game's page shows a **sample sheet** the site made when it was built (the
  same sheet the builder makes with code GV65), which prints as it is.

---

## 5. The game code and the link

- **The game code** (4 to 6 letters and numbers, never I, L, O, 0 or 1, so it reads aloud and types back without a
  mix-up) decides the sheets: **the same code and settings make the same sheets, on any device**. **New code**
  draws a new set. Two people can print the same game from two computers by using the same code. (Bingo, the
  oldest game, keeps its own rule: its codes may have an L.)
- **Copy a link to these settings** puts the settings in the page's address (after `#`) and copies it: whoever opens
  it gets the very same sheets. When the browser cannot copy (an old browser), the link shows in a box to copy by
  hand.
- **What the browser keeps:** your last settings, in that browser only (nothing is sent anywhere; a private window
  keeps nothing, and the games still work). **Start over** asks first, then forgets them.
- **The fair draw** (the Prize Wheel and the raffle) is different: it is never seeded and never repeats on purpose —
  every spin and every number is drawn fresh with the browser's cryptographic random numbers, each one exactly as
  likely as the others.

---

## 6. At the table: the Prize Wheel, the raffle and Three on the Vine

- **No Wi-Fi?** Open the page once before you go, with a connection: the site keeps it on the device, and it keeps
  working at the table without one. (The site's **Saved pages & app**, `/offline/`, says more about using the site
  offline.)
- **Presentation mode** shows the wheel (or the drawn number and its prize) big, on its own; **Esc** leaves it. While
  it is on, the screen stays on (where the browser allows it). Where a browser has no full screen for a page (an
  iPhone), the page shows its own big view instead. Its last line is "© 2026 grapevine.neta65.org", small, with the
  current year (since round 43); on the page itself the line is under the wheel, and under the drawn number.
- **The keyboard:** Space or Enter spins the wheel or draws a number. On Three on the Vine's board the arrow keys move
  between the squares and Enter chooses one; in a question 1–4 answer, H asks for help, Esc goes back to the board.
- **Three on the Vine** on a projector: its presentation mode shows the scoreboard, the turn and the board big; the
  room splits into two teams (grapes and leaves) and each team agrees on its answer ([tic-tac-toe.md](tic-tac-toe.md)).
  **No screen at all?** Its *Print a table set* prints the board, the pieces to cut out and the question cards (the
  answer upside down at each card's foot): a neighbour reads the card, a right answer places the piece
  ([tic-tac-toe.md §6](tic-tac-toe.md#6-print-a-table-set)).
- **Less motion:** with the device's (or the site's "Aa" panel's) *reduce motion*, the wheel does not spin and the
  digits do not roll — the result shows at once, with a short fade.
- **The raffle** keeps its drawing (the numbers drawn, the prizes given) in that browser, so a closed tab or a
  reload loses nothing; **Start over** clears it. It is for the screen (no Print button; the browser's own Print gives
  the list of the numbers drawn).

---

## 7. Games the AA way

The hub's tips say it in short; in full:

- **First names only**, and only with the person's OK. No last names, no photos of people on a game.
- **Small prizes:** literature, a magazine, a bookmark, candy, a sticker. **Nobody pays to play, and nothing is
  sold.** The raffle picker draws from the numbers already on the registration badges: a **free door-prize
  drawing, never a ticket sale** (in the spirit of the Seventh Tradition: our groups are supported by their own
  members' contributions, not by selling chances).
- **Ask first:** check with the event's organizers before you bring a game, and keep it short — the meeting comes
  first.
- **True facts only:** a clue or a word about Grapevine or La Viña must be true (the crossword's file says where each
  fact was checked). No promises on AA's behalf.
- **La Viña first in Spanish** ("La Viña y Grapevine"), Grapevine first in English — on the pages and on the sheets.

---

## 8. Where the words live

| Words | File |
|---|---|
| The hub (`games.*`: its title, sections, cards — `games.list.<game>.name / .text / .cta` —, the chips, the tips, *Questions?*), the menu entry (`nav.games`, `nav.games_desc` in `src/_i18n/common.json`) and the site search's words for it (`search.kw.games`) | `src/_i18n/games.json`, `src/_i18n/common.json` |
| The builder's buttons and labels every game shares (`games.ui.*`: *Print or save as PDF*, *Copy a link to these settings*, *Game code*, *Paper*, *Letter*, *A4*, *Portrait*, *Landscape*, *Language of the sheet*, *Answer key*, *Large print*, *Easy* … *Expert*, *Instructions*, *Meetings & contact*, *Start over* …) and the games' row of tabs (`games.subnav.*`: *All games*, and *Raffle* and *Three on the Vine* / *Racimo*, the games whose card name is too long for a tab) | `src/_i18n/games.json` |
| The Meetings & contact strip's words (`bingo.card.info_h`, `.gv_meeting` …: Bingo's, the same words on every game) | `src/_i18n/bingo.json`; its facts: `config/site.yml` |
| The words printed on every game's sheets, in both languages (`games.sheet.*`: *Name*, *Puzzle {n} of {total} · Code {code}*, *Answer key* …) | `src/_i18n/games.json` |
| A game's own page and builder | its own file in `src/_i18n/` (Bingo: `bingo.json`) |
| A game's lists (the words to hide, the clues, the ready-made prizes) | `content/games/*.csv` — the guide: [content/games/README.md](../content/games/README.md); Bingo's squares: `content/bingo/bingo.csv` |

To change a word: [Translations](translations.md) (both languages, always).

---

## 9. Each game

### Bingo

Printable bingo cards for GVRs and RLVs to take anywhere — see [bingo.md](bingo.md).

### Word Search

See [word-search.md](word-search.md): the levels (Easy 10×10 to Expert 20×20, or Custom), themes and your own words,
the list of words or clues, the answer key, Large print; the word list `content/games/word-search.csv`.

### Crossword

See [crossword.md](crossword.md): Easy (with a word bank) to Hard, themes and your own clues, the answer key; the
clues `content/games/crossword.csv` (each fact with where it was checked).

### Missing Titles

See [missing-titles.md](missing-titles.md): the Grapevine and La Viña book covers (the site reads them from the
stores every day — the same books as the Shop's **Books**), the sheet, memory cards or show cards, Easy to Hard.

### Prize Wheel

See [prize-wheel.md](prize-wheel.md): 2, 4 or 8 prizes, the ready-made ones (`content/games/prize-wheel.csv`: *Blind
date with a Grapevine*, *Candy* …) or your own, colours or ink saver, the printed wheel (its Meetings & contact strip:
[§5](prize-wheel.md#5-a-wheel-on-paper)), presentation mode.

### Three on the Vine

See [tic-tac-toe.md](tic-tac-toe.md): 1 player against the computer (Easy, Medium, Hard) or 2 players / 2 teams, the
twists (Questions — the question cards `content/games/tic-tac-toe.csv`, *Ask for help* once a game for each side —, Harvest, a 3 × 3,
4 × 4 or 5 × 5 vineyard), a series of 1, 3 or 5 games, the cards' language (English, Español or both), level and themes,
presentation mode, and **Print a table set** ([§6](tic-tac-toe.md#6-print-a-table-set)) for a table with no screen: the
board & pieces page (a big board of 3 × 3 to 5 × 5, the rules beside it, the pieces to cut out — a full board of each
side and spares, each side its own shape) and the question cards, 8 a page (2 × 4), each with its theme, the question,
its answers and — at its foot, upside down — the answer and its *Did you know?* line; English, Spanish or both on each
card; 9, 18, 27, 36 or all the cards in reach, dealt by a game code; Letter or A4, always upright. Its settings are the
switch (greyed out and on: every page carries the Meetings & contact strip) and the paper; the button says *Print, or
save it as a document*. Without JavaScript the page shows a sample board page that prints as it is.

### Raffle number picker

See [raffle.md](raffle.md): the ranges of badge numbers (`1-150, 201-260`), the numbers left out, the prizes and
their order, drawing, "not here — draw again", undo, the results as text or a CSV file — or on paper with the browser's
own Print (the list, with the Meetings & contact strip at the foot of each page).

---

## 10. Adding a game

For whoever writes the code. A game is one page plus the shared pieces; the hub lists it by itself once its page
exists.

1. **The list:** its entry in `src/_data/games.js` (`GAMES`: `slug` — its address `/games/<slug>/` —, `key` — its
   words —, `icon`, `kinds`, `group`, and `tab`, a shorter name for its tab in the games' row when its card's name is too
   long), and its words `games.list.<key>.name`, `.text`, `.cta` in
   `src/_i18n/games.json`, both languages. Its icon goes in `src/pages/search.njk`'s `ss-icons` too (the site search
   draws it).
2. **The page:** `src/pages/games-<slug>.njk` — front matter like `games-bingo.njk`: `pagination` over the languages,
   `permalink` `/games/<slug>/` (and `/es/…`), `pageKey: games` (so the menu marks *Committee → Games* and the
   breadcrumb reads Home › Games › the game), `titleKey`, `descKey`, `bodyClass: gm-page …`, `pageScripts`
   (`/assets/js/games-core.js`, `/assets/js/games-ui.js`, then the game's own core and builder), `pageStyles` (its
   own entry only) and `gamesWords: true` (the layout then hands `games-ui.js` the shared builder and sheet words:
   `#gm-ui`, `#gm-sheet`, and the Meetings & contact strip's facts and QR codes: `#gm-info`, `#gm-qr-en`, `#gm-qr-es`).
   Right after its hero: `{% gamesNav lang, "<slug>", games.shown %}` (the two rows of tabs), and its first section starts
   as the Committee pages' do (`section container-page pt-10 sm:pt-12`). The moment this file exists, the hub — and
   every game's row of tabs — shows the game.
3. **The look:** an entry stylesheet `src/assets/css/<game>.css` with `@reference "./main.css";`
   `@import "./areas/games.css";` `@import "./areas/<game>.css";`, its own class prefix (registered in
   `tests/test_page_weight.py` `AREAS`, plus `AREA_INCLUDES = {"<game>": {"games"}}`: its entry carries the shared
   frame).
4. **The logic:** the game's core, a plain script on `window` built on `window.GVGames` (`games-core.js`: seeded
   chance with `rng(subSeed(code, sheet))`, the code, `letters()`, `sheetBox()`, `encodeHash` / `decodeHash`, the fair
   draw `unbiasedIndex`), run by the build too for the no-JS sample (`eleventy/game-cores.js` `gameCore()`).
   The browser side uses `window.GVGamesUI` (`games-ui.js`: storage under `gv-games:<game>`, `copyLink`, `print` /
   `watchPrint`, `announce`, `reducedMotion`, `wakeLock`, `fullscreen`, `randomIndex`, `fitPaper`).
   A printed sheet has, since round 43: the Meetings & contact strip (the core reserves `GVGames.infoBox(w, opts).room`
   for it — `opts.lang`, the sheet's language: English needs less in a narrow column —; the builder adds
   `GVGamesUI.contactStrip(lang, box)` and calls `fitInfo(sheet)` once it is laid out; the no-JS sample:
   `gm.contactStrip` of `src/_includes/macros/games.njk`), the setting `info` with its switch
   (`gm.infoSwitch`: greyed out, on, while the owner requires the strip) — and since round 44 the rule
   `GVGamesUI.infoAlways()` handed to the core in its base (`{ lang, infoAlways }`), whose `normalize` keeps `info` on
   and `infoAlways` in the settings (`GVGames.infoAlways`: never from a link), so that its layout puts the strip on
   EVERY page it prints then, answer keys too —, "© 2026 …" (`GVGamesUI.copyright()`; the sample: `games.copyright`, its line marked
   `data-lastmod="skip"`) and, where the visitor may type the instructions, the box of `gm.instructions` with
   `GVGamesUI.twoLines` on the sheet — all of it in Word Search, the game to copy.
5. **The builder's markup:** the shared classes of `areas/games.css` (its header lists them: `.gm-layout`,
   `.gm-settings`, `.gm-group` / `.gm-legend`, `.gm-chips`, `.gm-seg`, `.gm-stepper`, `.gm-code-row`, `.gm-aside` /
   `.gm-preview` (id `gm-preview`, where `.gm-jump` links go), `.gm-actions`, `.gm-confirm`, `.gm-pdf`, `.gm-stage`
   with a `.gm-sheet` in it, the print container `.gm-print` as a child of `<main>`, the builder's section
   `.gm-builder` with `.gm-nojs` / `.gm-sample` for the no-JS sample) and the shared words `games.ui.*` — so every
   game's builder looks and reads the same.
6. **Found:** a search entry in `eleventy/filters/library.js` (one block a game, like Bingo's `page:games-bingo`)
   with `search.kw.<x>` words in both languages. The sitemap lists the page by itself.
7. **Offline** (a game for the table): nothing to add for a visit — the service worker keeps every page opened
   online (`src/_includes/pwa/sw-core.js`, the last 80 pages); prove it with an `Offline` browser test like
   `tests/browser/test_r40_prize_wheel.py` (open once, go offline, reload, play). To have *Save key pages for offline*
   (`/offline/`) keep it for good, as the Prize Wheel, the Raffle and Three on the Vine are, add its path to `OPTIONAL`
   in `src/pages/sw.11ty.js` (its pages join `save`), and its name to `pwa.offline.how2_t` in `src/_i18n/pwa.json`
   (the /offline/ page's list), in both languages.
8. **Tests and docs:** its tests (offline, and a browser module that runs in 90 seconds or less), its guide
   `how-to/<slug>.md`, its section in [content/games/README.md](../content/games/README.md) for a CSV, a line in
   section [9](#9-each-game) here.

---

## 11. Where the code is

```text
src/_data/games.js (the seven games; shown when src/pages/games-<slug>.njk exists) ──► src/pages/games.njk (the hub)
src/pages/games-<slug>.njk (one a game: Bingo's is games-bingo.njk)
   ├─ src/assets/js/games-core.js (window.GVGames: chance, code, letters, paper, link, fair draw) ◄── eleventy/game-cores.js (the build's no-JS samples)
   ├─ src/assets/js/games-ui.js   (window.GVGamesUI: storage, copy a link, print, live region, motion, wake lock, full screen, the sheets' strip, © and two-line instructions)
   ├─ eleventy/filters/games.js + src/_includes/macros/games.njk (the strip's facts and words; the form's shared pieces, the strip on the no-JS samples)
   ├─ the game's own core and builder
   └─ src/assets/css/<game>.css ── areas/games.css (gm-: the builder frame, the paper, printing) + areas/<game>.css
src/pages/gvr-bingo-redirect.njk  /gvr/bingo/ → /games/bingo/ (keeps ?query and #hash)
```

| File | What it does |
|---|---|
| [src/pages/games.njk](../src/pages/games.njk) | the hub: the cards of the games whose page exists, the tips, *Questions?* |
| [src/_data/games.js](../src/_data/games.js) | the `games` global: the list, which are shown, the site's address for a sheet's small print, "© <the build's year> …" for the no-JS samples, `contactOptional` (round 44: `config/site.yml` → `games: contact_optional`) |
| [eleventy/filters/games.js](../eleventy/filters/games.js) | filters `gamesInfo` (the strip's facts and words for `#gm-info`: `bingo.info`, `bingo.card.*`; and `optional`) and `gamesStrip` (the strip on a no-JS sample); `contactOptional()` reads the setting |
| [src/_includes/macros/games.njk](../src/_includes/macros/games.njk) | `gm.instructions`, `gm.infoSwitch` (the builder's form: greyed out, on, while the strip is required), `gm.contactStrip` (a no-JS sample) |
| [eleventy/filters/committee.js](../eleventy/filters/committee.js) | the shortcode `gamesNav`: the two rows of tabs of a game's page (the look: `.cm-subnav*` in `areas/committee.css`; the script: `app.js`) |
| [src/assets/js/games-core.js](../src/assets/js/games-core.js) | `window.GVGames` — every function and rule is documented in its header comment |
| [src/assets/js/games-ui.js](../src/assets/js/games-ui.js) | `window.GVGamesUI` — the same |
| [eleventy/game-cores.js](../eleventy/game-cores.js) | `gamesCore()`, `gameCore(file, name)`, `SAMPLE_CODE` ("GV65"): the cores run once by the build |
| [src/_includes/layouts/base.njk](../src/_includes/layouts/base.njk) | on a page with `gamesWords: true`: the shared words as JSON (`#gm-ui`, `#gm-sheet`) and the strip's facts (`#gm-info`) and QR codes for `games-ui.js` |
| [src/assets/css/areas/games.css](../src/assets/css/areas/games.css) (entry `src/assets/css/games.css`) | the hub and the builder frame: classes `gm-` |
| [src/_i18n/games.json](../src/_i18n/games.json) | the hub's words, `games.ui.*`, `games.sheet.*` |
| [src/pages/gvr-bingo-redirect.njk](../src/pages/gvr-bingo-redirect.njk) | the old Bingo address |
| [src/_data/nav.js](../src/_data/nav.js) | the menu entry (*Committee → Games*) |

**Tests to run** after a change:

```text
python -m unittest tests.test_r40_games_core tests.test_r40_games_hub tests.test_r43_games tests.test_r44_games -v
# in a real browser, on a build as GitHub Pages gets it (tests/browser/__init__.py says how):
GV_BROWSER_SITE=_site python -m unittest discover -s tests/browser -t tests -p "test_r40_games_hub.py" -v
GV_BROWSER_SITE=_site python -m unittest discover -s tests/browser -t tests -p "test_r43_games.py" -v
GV_BROWSER_SITE=_site python -m unittest discover -s tests/browser -t tests -p "test_r44_games.py" -v
```

- `tests/test_r44_games.py` and `tests/browser/test_r44_games.py` (round 44): the strip required — `games:
  contact_optional` read and checked (a value it cannot read: `false` and a build warning), the seven games' switches
  greyed out (checked, disabled, "Always printed") in pages built each way, every way to turn it off ignored (a link, what
  a browser kept, the switch), and every printed page of every game with it: the answer keys of Word Search, Crossword and
  Missing Titles, Missing Titles' full pages of memory cards, a Crossword of very many clues, Three on the Vine's board
  and its pages of question cards; with `true` the switch works
  as in round 43 (the round-43 tests that switch it off run on pages built that way: `tests/browser/fixture_pages.py`).

- `tests/test_r43_games.py` and `tests/browser/test_r43_games.py`: the two rows of tabs on every game's page (and the
  current ones; one line from 768 px, never a near miss; 320 px at 150 %, the longest names between the fades), the
  Meetings & contact strip (its words from the settings, its box and its fitting at every width, both languages, Large
  print), "© <year> …" (the year by Central time), the two-line instructions and the line under their box, no "Find more at …"
  anywhere, and the paper: a sheet drawn on a phone prints the same (no automatic hyphens), no blank page.

- `tests/test_r40_games_core.py`: `GVGames` in Node — the same numbers from the same seed (and as Bingo's), shuffle,
  sample, the code's characters, `letters()` in English and Spanish (Ñ, accents; also on an older browser without
  `normalize()`), the link's round trip and hostile
  links (never an error, never `__proto__`), the fair draw (uniform; the biased tail thrown away).
- `tests/test_r40_games_hub.py`: the hub as built (its cards follow `src/_data/games.js`, the menu, the breadcrumb,
  the tips, the e-mail) and once more as if every game's page were there (the tips and words that name a game follow
  what is built), the Bingo move (the menu and breadcrumb on `/games/bingo/`, the corner's *More games*), the
  old address keeping its `?query` and `#hash`, the site search and the sitemap, the words (both languages, the AA
  way).
- `tests/browser/test_r40_games_hub.py`: the hub in a browser (no sideways scroll at 320 px and 150 % text, light
  and dark), an old Bingo link opening the very same cards at the new address, `GVGamesUI` (storage that throws,
  printing, copying a link, the fair draw).

---

## 12. Troubleshooting

| What you see | What to do |
|---|---|
| A game is missing from `/games/` | Its page is not there yet (the hub shows a game only once `src/pages/games-<slug>.njk` exists), or the build failed — *Code check* in GitHub → Actions |
| An old Bingo link opens `/games/bingo/` | That is right: the page moved in round 40, and the link's settings came along |
| The printed sheet is cut off, or one sheet runs onto two pages | The builder's **Paper** must be the paper in the printer. In the print window: scale 100 %, margins "Default", no "Fit to page" |
| The page's address or the date prints at the top or bottom | Untick **Headers and footers** in the print window |
| A link from somebody else makes other sheets | The game's list changed since the link was made (a word or a clue added). One of you prints all the sheets, or sends the PDF |
| The wheel or the raffle does not open at the table | It was never opened on that device with a connection: open it once at home first (section [6](#6-at-the-table-the-prize-wheel-the-raffle-and-three-on-the-vine)) |
| **The game couldn't start** | Part of the page did not load: **Reload the page** with a better connection |
| The settings you do not want come back | **Start over**, then **Yes, start over** |
| The *Meetings & contact* switch is greyed out and will not turn off | That is right: the owner requires the strip on every printed page (`config/site.yml` → `games: contact_optional: false`, [§4](#4-printing-and-saving-as-pdf)). `true` lets visitors turn it off again |

---

## 13. See also

- [Bingo cards](bingo.md) — the first game, step by step.
- [content/games/README.md](../content/games/README.md) — the games' lists, file by file.
- [Booth display](booth.md) — the show for our table at events.
- [Pages and code](pages-and-code.md) — every page, its files, and how to change them.
- [How-to guide](README.md) — the big picture, and the AA principles that apply everywhere.
