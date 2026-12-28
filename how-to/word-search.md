# Word Search (Sopa de letras)

> Part of the [how-to guide](README.md) and of [Games](games.md). This page is for committee members, GVRs and RLVs
> who print a word search for a home group, a district meeting, an assembly, a workshop or our table — and for
> whoever looks after its list of words or its code.

> **Addresses in this guide are written short.** `/games/word-search/` means
> `https://grapevine.neta65.org/games/word-search/`, and `/es/games/word-search/` is the same page in Spanish.

**Contents**

1. [What it is](#1-what-it-is)
2. [Quick start: puzzles for this weekend](#2-quick-start-puzzles-for-this-weekend)
3. [Make your puzzles, step by step](#3-make-your-puzzles-step-by-step)
4. [The difficulties](#4-the-difficulties)
5. [Printing, the answer key and Large print](#5-printing-the-answer-key-and-large-print)
6. [The game code and the link](#6-the-game-code-and-the-link)
7. [How the committee changes the words](#7-how-the-committee-changes-the-words)
8. [Troubleshooting](#8-troubleshooting)
9. [Going further: where the code is](#9-going-further-where-the-code-is)

---

## 1. What it is

`/games/word-search/` (Spanish `/es/games/word-search/`, **Sopa de letras**) makes word search puzzles: Grapevine and
La Viña words hidden in a grid of letters, with the list of words (or clues) under it. It is under **Committee →
Games**, with a card on the hub `/games/`.

- **Every sheet different** — or all the same, for a race to the last word.
- **Easy to Expert**, or **Custom** (any grid from 6 × 6 to 25 × 25, 4 to 40 words, the directions you choose).
- **Both languages**: the sheet's language is chosen apart from the page's (an English page can print Spanish
  sheets). In a Spanish grid **Ñ** is its own letter; accents are taken off in the grid (the list keeps them).
- **Your own words** on every sheet, with a clue if you like.
- **An answer key** after the puzzles: up to 4 small ones a page, or one a page to post on a wall.
- Nothing to sign up for and nothing sent anywhere: the page remembers your last settings in your own browser only.

Without JavaScript the page shows a **sample sheet** (Medium, the page's language, code GV65) that prints as it is.

---

## 2. Quick start: puzzles for this weekend

1. Open `/games/word-search/` (**Committee → Games → Word Search**).
2. **Words**: pick the sheet's language. Leave every theme on, or keep only the ones for your meeting (a Traditions
   meeting: *The Traditions*).
3. **Puzzle**: pick a difficulty — *Medium* is a good start (13 × 13, 12 words).
4. **Sheets and paper**: how many sheets, Letter or A4, the answer key (*At the end* is the default).
5. Look at the preview (**Show the answers** shows the key on it), then **Print or save as PDF**.

---

## 3. Make your puzzles, step by step

**1 · Words**
- **Language of the sheet** — English or Español: the title, the instructions, the list and the words.
- **Themes** — Grapevine, La Viña, Books, The Steps, The Traditions, The Concepts, Slogans, Service, Our committee,
  Events, Just for fun. Each chip says how many words it has for this language and difficulty; the line under them
  says how many words there are to choose from (in red when there are fewer than a sheet needs).
- **Your own words** — one a line, at least 3 letters; for a clue write `WORD | clue` (the clue shows when the list
  shows clues). They go on **every** sheet (40 at most): they go into the grid before the list's words, so a crowded
  grid leaves out a word of the list first. A word too long for the grid, too short, or typed twice is named under the
  box and left out. A word inside another one (ART in HEART) is left out too: it would be found twice. The line under
  the box counts the words of yours that go on the sheets.
- **Only my words** — no words from the list: only yours. With none typed yet, the preview says so and there is
  nothing to print.

**2 · Puzzle**
- **Difficulty** — Easy, Medium, Hard, Expert or Custom (next section). The line under it says the grid, the words and
  the directions.
- **Large print** — bigger letters on paper; the grid is 15 × 15 at most, with fewer words (the note above the
  preview's sheet says how many).

**3 · On each sheet**
- **Title** — empty: "Grapevine Word Search" / "Sopa de letras de La Viña".
- **Instructions** — empty: the ones that go with the difficulty ("Words can go in any direction, even backwards, and
  can share letters as they cross over each other."). Your own: as much as you like in the box, **two lines on the
  sheet** (a little smaller when that helps; what still does not fit is left out after a whole word, with "…", and the
  line under the box says which words). One line break of yours is kept.
- **A line for a name** and **the grapes drawing** — each on or off — and **Meetings & contact**. Meetings & contact is
  the strip Bingo's cards have (our meetings, how to write to us, the QR code to our site; the site's own facts, nothing
  to type — [games.md](games.md#4-printing-and-saving-as-pdf)): across the page over the small print; on a landscape page
  with the list beside the grid it goes under the grid or under the list, whichever leaves the grid bigger (under the
  list, in a column as wide as the grid leaves it, in bigger letters where there is room). On a page
  too full for it, it takes a smaller size before any word is left out. It is **required** (since December 4, 2026):
  its switch is greyed out, on, and every page carries it — the answer keys too, across the page under them —, whatever
  a link (`info=0`) or this browser kept says. The owner's `config/site.yml` → `games: contact_optional: true` makes it a
  switch again (keys then without it).
- Every sheet says "Puzzle 1 of 10 · Code K7Q2" at the bottom left and "© 2026 grapevine.neta65.org" at the right (the
  current year). (Until round 43 there was a line "Find more at …", with a switch; an old link that has it still works.)

**4 · Sheets and paper**
- **How many sheets** (1–100), **Every sheet different** or **All the same**.
- **Game code** and **New code** (section 6).
- **Answer key** — *No answer key*, *At the end* (up to 4 small keys a page; 2 or 1 when the grid is too big for
  4 to print readably) or *One a page*. With *All the same*, one key for all.
- **Paper** (Letter or A4), **Orientation**, **Ink** (*Color*, or *Black & white* to save ink).

---

## 4. The difficulties

| Difficulty | Grid | Words | Directions | The list | Letters around the words |
|---|---|---|---|---|---|
| **Easy** | 10 × 10 | 8, short and common | → ↓ | the words | any letters |
| **Medium** | 13 × 13 | 12 | → ↓ ↘ ↗ | the words | any letters |
| **Hard** | 16 × 16 | 16, all levels | all 8, backwards too | the words | the words' own letters (harder) |
| **Expert** | 20 × 20 | 22, medium to long | all 8 | **clues**, or **only the lengths** (_ _ _ _) | the words' own letters |
| **Custom** | 6–25 × 6–25 | 4–40 | the ones you choose | words, clues, only the lengths, or no list ("Find the 12 words") | any, or the words' own |

Custom also chooses **which words** (short and common, medium, long and rare) and **words crossing** (*When they
meet*, or *As many as possible*). Choosing Custom starts from the difficulty you were on.

How a puzzle is made (the same everywhere): your own words go in first, then the list's, the longest first, each
where it fits; a word that cannot fit is left out (the list's before yours) and the note above the preview's sheet
says so ("2 words did not fit on this sheet — make the grid larger or choose fewer words"). A puzzle is always ONE
page: when the list under the grid (long clues, mostly) would leave the grid too little room, the last words are left
out before the grid is made, and the note says that too ("3 words left out on this sheet: no room for their lines in
the list"). The ready-made difficulties never need it. The notes speak of the sheet shown — and once the builder has
made the other sheets (a moment after each change), of the others too ("Puzzles 3, 7 of 10 have fewer words"). Then
every listed word is checked to be in the grid **exactly once** — never a second time by chance, never in a direction
the sheet does not use — and the letters around the words never spell a word of a short list of rude, drinking and
drug words, in English or Spanish, in any direction (the letters are drawn again when they do; everyday words that
only sometimes mean a drink or a drug, like *pot* or *coke*, are not on the list).

---

## 5. Printing, the answer key and Large print

- **Print or save as PDF** opens the print window with only the sheets, one a page, then the answer keys. "Getting
  the sheets ready… 20 of 100" shows while a big run is made. The browser's own Print (Ctrl+P) gives the same pages.
- The line above the preview says how many pages ("13 pages on Letter paper": 10 puzzles and 3 pages of keys).
- **Every sheet fits its page**: the builder puts the list under the grid in columns, or beside it on a wide page,
  in the biggest size that still leaves the grid big — or a size or two smaller, when that lets the list go beside the
  grid (or Meetings & contact under the list) and the grid comes out a fifth bigger or more. Nothing on paper is
  smaller than 7 points. When a page would be too full (40 long clues on a 25 × 25 landscape grid), its last words are
  left out, and the note says so.
- The answer key draws a rounded outline around each word (it reads in black and white too). A page of keys has the
  Meetings & contact strip across its foot while the owner requires it (the keys a little smaller for it; where the
  strip would leave four keys a page under 7 points — Hard in landscape — its compact form with shorter lines, so the
  keys stay four a page. Only where even that is too tall do they take more pages: two a page instead of four for Hard
  on A4 landscape paper in normal print and for custom grids 16–18 squares tall in landscape, one a page for a custom
  grid 25 squares tall on Letter portrait paper).
- More on printing and PDFs: [games.md](games.md#4-printing-and-saving-as-pdf).

---

## 6. The game code and the link

- The **game code** (4 to 6 letters and numbers, never I, L, O, 0 or 1) decides the puzzles: the same code and
  settings make the same sheets on any device. **New code** makes new puzzles.
- **Copy a link to these settings** copies the page's address with everything in it (after `#`): whoever opens it
  gets the very same sheets — your own words included.
- **Start over** asks first, then gives the starting settings and a new code.

---

## 7. How the committee changes the words

The words are in **`content/games/word-search.csv`**; its guide (every column, the themes and levels, the checks) is
in [content/games/README.md](../content/games/README.md#word-search--word-searchcsv). In short:

- one row a word: `id,on,theme,level,en,es,hint_en,hint_es,notes`;
- `level` 1 (short and common: up to 6 letters, or an everyday word of up to 10) to 3 (long and rare: 11 letters
  or more): Easy uses level 1, Medium 1–2, Hard all, Expert 2–3;
- a word has 3 to 20 letters in the grid; a blank `en` or `es` means the word is not offered in that language;
- `hint_en` / `hint_es` are the clues Expert lists — keep them short (60 characters) and **true** (say in `notes`
  where you checked a fact);
- after the commit the site rebuilds in about 3 minutes; the **Code check** names any row with a mistake (that row is
  left out of the puzzles until it is fixed).

Keep the list growing in both languages: Expert needs at least 22 medium or long words in each language with every
theme on, and each theme alone fills an Easy, a Medium and a Hard sheet today (the Code check keeps it so). Expert
with a single small theme comes out with fewer words — the builder says how many.

---

## 8. Troubleshooting

| What you see | Why, and what to do |
|---|---|
| "Only 9 words for 12 on a sheet" under the themes | Too few words in these themes for this difficulty: turn on more themes, choose fewer words (Custom), or add your own. |
| "2 words did not fit on this sheet" above the preview's sheet | The grid is too small for the words (often your own long words on a small Custom grid): make the grid larger, choose fewer words, or allow more directions. |
| "Puzzles 3, 7 of 10 have fewer words" | Other sheets of the run lost a word or two (did not fit, no room, or too few words): go to them with the arrows to see why, then choose fewer words or a larger grid. |
| "Only 21 words for 22 on this sheet" | Two words of the list are one inside the other (VID and VIDAS): a sheet never hides both. Turn on more themes or choose fewer words. |
| "No words for a puzzle yet" instead of the sheet | Every theme is off, no word fits these settings, or "Only my words" is on with none typed: turn on themes or type your words. Nothing prints until there are words. |
| A word of yours is missing | The note under "Your own words" says why: too short (under 3 letters), too long for the grid, or typed twice. A word inside another one (ART in HEART) is named above the preview's sheet. |
| "3 words left out on this sheet: no room for their lines in the list" | Many long clues for one page (often your own): choose fewer words, shorter clues, a smaller grid, or the words instead of clues (where the owner lets visitors leave it off, the note also offers switching off **Meetings & contact**). Landscape does not help: its page is shorter. |
| "A lot for one page: the grid prints small" | Close to the limit: choose fewer words, a shorter list or a smaller grid. |
| The sheets differ from a colleague's | Not the same code or settings: send them **Copy a link to these settings** instead. |
| "The game couldn't start" | Part of the page did not load: reload it with a better connection. |

---

## 9. Going further: where the code is

| What | Where |
|---|---|
| The page | `src/pages/games-word-search.njk` (`/games/word-search/`, `/es/games/word-search/`) |
| The puzzles' logic (settings, pool, layout, filler, checks, link, pages) | `src/assets/js/word-search-core.js` (`window.GVWordSearch`), on `src/assets/js/games-core.js` |
| The builder (form, preview, fitting, printing) | `src/assets/js/word-search.js` (Alpine `wordSearchBuilder`), with `src/assets/js/games-ui.js` |
| The look | `src/assets/css/areas/word-search.css` (`wds-*`) on `areas/games.css` (`gm-*`), through `/assets/css/word-search.css` |
| The words of the page and the sheets | `src/_i18n/word-search.json` (`wordsearch.*`), `src/_i18n/games.json` |
| The CSV's reader and checker, the no-JS sample | `eleventy/filters/word-search.js`, `src/_data/wordsearch.js` |
| Tests | `tests/test_r40_word_search.py` (the core in Node, the built page), `tests/test_word_search_csv.py` (the CSV's checker and the real file), `tests/browser/test_r40_word_search.py` (the builder in a browser); the strip, "© …" and the two-line instructions: `tests/test_r43_games.py`, `tests/browser/test_r43_games.py` (Word Search is their game) |
