# Crossword: the Grapevine & La Viña Crossword

> Part of the [how-to guide](README.md) and of the [Games](games.md). This page is for committee members, GVRs and
> RLVs who want a crossword for a meeting or an event: the crossword builder under **Committee › Games**,
> **Grapevine & La Viña Crossword** (*Crucigrama de La Viña y Grapevine*). It covers what it is, how to make and print
> one step by step, tips, and how the committee changes the clues. The clues' file has its own short guide:
> [content/games/README.md](../content/games/README.md#crossword--crosswordcsv).

> **Addresses in this guide are written short.** `/games/crossword/` means
> `https://grapevine.neta65.org/games/crossword/`, and `/es/games/crossword/` is the same page in Spanish.

**Contents**

1. [What it is](#1-what-it-is)
2. [Quick start: a crossword for this weekend](#2-quick-start-a-crossword-for-this-weekend)
3. [Make your crossword, step by step](#3-make-your-crossword-step-by-step)
4. [What each difficulty means](#4-what-each-difficulty-means)
5. [Your own clues](#5-your-own-clues)
6. [Printing: one page a puzzle, the answer keys after them](#6-printing-one-page-a-puzzle-the-answer-keys-after-them)
7. [How the committee changes the clues](#7-how-the-committee-changes-the-clues)
8. [Troubleshooting](#8-troubleshooting)
9. [Going further: where the code is](#9-going-further-where-the-code-is)

---

## 1. What it is

A page of **Games** (the menu's **Committee → Games**), `/games/crossword/` (Spanish `/es/games/crossword/`), that
makes **crosswords to print or save as a PDF**: clues about Grapevine, La Viña, the books and our history. Easy has a
word bank (a newcomer can finish it); Hard has neither the bank nor the number of letters. Every sheet can be a
different puzzle, and the answer keys print after the puzzles.

The grid is a real crossword: one connected grid, words crossing only on the same letter, never two words side by
side. The empty squares are left blank (no black blocks: it saves ink). Everything — the grid, the clues, the word
bank, the Meetings & contact strip — fits on **one page**, in letters of 7 pt or more (in Large print, the clues in 11 pt
or more).

## 2. Quick start: a crossword for this weekend

1. Open `/games/crossword/` (or `/es/games/crossword/`).
2. **Difficulty:** Easy for a home group or a table, Medium for a district, Hard for a workshop.
3. **How many sheets:** one sheet and the copier, or 10 different ones (one for each table).
4. **Print or save as PDF.** In the print window choose your printer, or **Save as PDF** to keep a file.

The sheet you see in the preview is what prints.

## 3. Make your crossword, step by step

**1 · Your puzzle**

- **Language of the sheet:** English or Español — chosen apart from the page's language (a Spanish sheet from the
  English page is fine). The clues, the headings and the small print all follow it.
- **Title:** empty = "Grapevine & La Viña Crossword" / "Crucigrama de La Viña y Grapevine". 60 characters at most.
- **Instructions:** empty = "Write the answer to each clue in the squares, one letter a square." (with a word bank, also
  "Every answer is in the word bank."). Your own: as much as you like in the box, **two lines on the sheet** (a little
  smaller when that helps; what still does not fit is left out after a whole word, with "…", and the line under the box
  says which words). One line break of yours is kept.
- **A line for a name:** a "Name" line under the title.
- **Meetings & contact** (required since December 4, 2026: the switch is greyed out, on): the strip Bingo's cards have
  — our meetings, how to write to us, the QR code to our site; the site's own facts, nothing to type
  ([games.md](games.md#4-printing-and-saving-as-pdf)). Each sheet puts it where the grid and the clues stay biggest:
  across the page over the small print, in an empty corner of the grid (or beside a grid narrower than the page), under
  the grid, under the clues, or after the last clue. It is on every puzzle, once, and on its answer key in the same place;
  a link with `info=0` or a browser that kept it off prints it all the same. Easy, Medium and Hard keep all their words
  with it, Large print too; on a page that is full (a Hard puzzle now and then, Custom with many words, many long clues of
  your own) it takes a smaller size, and when that is not enough the sheet has a word or two fewer (the note under the
  buttons says so) — never a sheet without it. Where the owner lets visitors turn it off (`config/site.yml` → `games:
  contact_optional: true`), it is on at first, the note also offers switching it off for room, and the answer keys have
  none.

**2 · Difficulty** — Easy, Medium, Hard or Custom ([§4](#4-what-each-difficulty-means)). Custom opens its own
settings: how many words (5–30), which levels of clues, the word bank, the number of letters after each clue, the
first letter of every answer printed in its square, and up to 20 more letters printed at random (never every letter
of an answer).

**3 · Clues**

- **Themes:** Grapevine, La Viña, the books, our history, service and GVRs … Each chip shows how many clues it has
  in the sheet's language at this difficulty; switch off the ones you do not want.
- **Your own clues** and **Only my clues**: [§5](#5-your-own-clues).

**4 · Sheets and paper**

- **How many sheets** (1–100), **Every sheet different** or **All the same**.
- **Game code:** the same code and settings make the same sheets on any device. **New code** draws another. (A puzzle
  printed before round 43 (December 2026: smaller margins, the strip) comes back with its code as it was when it is
  Easy or Medium, or Custom with up to about 15 words, in normal print. A Hard one held upright is another one time in
  five, Custom with more words and a Large print one may be others: for those, use the answer key you printed with them.
  In Large print the Meetings & contact switch, where visitors may turn it off, may change a Hard puzzle too.)
- **Answer key:** none, or at the end (one key a different puzzle; one key for "All the same").
- **Paper** (Letter or A4), **Orientation** (portrait or landscape), **Large print** (fewer words, bigger squares
  and clues).

**The preview** (right of the settings on a computer, under them on a phone) shows sheet 1; the arrows go through the
sheets, and **Show the answers** shows that sheet's answer key. The lines under the buttons say when a sheet could
not have what you asked for (see [§8](#8-troubleshooting)).

**Copy a link to these settings** puts the settings in the page's address and copies it: send it to a GVR in another
district and they get the very same sheets. Your last settings also stay in your browser only — nothing you type is
sent anywhere.

## 4. What each difficulty means

| Difficulty | Words | Clues | Word bank | Letters after each clue |
|---|---|---|---|---|
| Easy | about 10 (8 at the least) | level 1: what most members know | yes | yes: (8), (4,2,3) |
| Medium | about 15 (12 at the least) | levels 1 and 2 | no | yes |
| Hard | about 22 (16 at the least) | every level | no | no |
| Custom | 5 to 30, your choice | the levels you choose | your choice | your choice |

Large print has fewer words: Easy 6, Medium 9, Hard 12 (what fits on one page in letters of 11 pt), Custom about
60 % of its words (5 at the least) — the line under the difficulty says how many. "(4,2,3)" means three words of 4,
2 and 3 letters;
"(6-4)" a hyphenated word. Spaces, hyphens, apostrophes and accents take no square; in a Spanish sheet **Ñ** is a
letter of its own (in an English one it is N).

## 5. Your own clues

Type them in **Your own clues**, one a line: the answer, a `|`, and the clue —

```
SPONSOR | Someone who helps a newcomer through the Steps
HOME GROUP | Where we belong
```

- Write them in the sheet's language: they go first on **every** sheet, as you typed them (they are not
  translated). Under the box: how many lines were read.
- A sheet holds as many words as its difficulty: with more clues of your own than that (12 on Easy's 10), each
  sheet takes 10 of them, a different 10 on each sheet, and the note under the buttons names the ones not on the
  sheet shown — Custom takes up to 30 words.
- An answer has 3 to 15 letters; a clue 160 characters at most. A line with a mistake is named under the box
  ("Line 3: put a | between the answer and the clue") and left out.
- An answer that finds no place to cross the other words (one that shares no letter with them) is named in the note
  under the buttons.
- **Only my clues** makes a puzzle of your clues alone (at least 3 of them); it waits until you type one.
- **First names only** — never a last name — and only with the person's OK.

## 6. Printing: one page a puzzle, the answer keys after them

- **Print or save as PDF** makes every sheet first ("Getting the sheets ready…"), then opens the print window: one
  page a puzzle, then the answer keys. The line above the preview says how many pages ("6 pages on Letter paper").
- The browser's own Print (Ctrl+P, the menu) prints the same sheets. It cannot wait while they are made, so the page
  makes them ahead, a moment after each change; with many big puzzles (Custom, 30 words, 100 sheets) use **Print or
  save as PDF**, which says when they are ready.
- Each sheet is measured once drawn: if a part sticks out of its page, that part is made a little smaller (the
  squares, or the clues — never under 7 pt, 11 pt in Large print); if it still does, the sheet is made again with a
  word fewer, and the note under the buttons says so.
- The margins are 0.4 in, as on every game's sheets; the small print says "Puzzle 1 of 10 · Code K7Q2" at the left and
  "© 2026 grapevine.neta65.org" at the right (the current year). An answer key has the Meetings & contact strip where
  its puzzle has it (none where the owner lets visitors turn it off: `games: contact_optional: true`).
- If the date or the page's address shows on the sheets, turn off **Headers and footers** in the print window.
  On an iPhone or iPad: the Share button in the print options, then **Save to Files**.
- Without JavaScript the page shows a sample sheet (Easy, code GV65) that prints as it is.

## 7. How the committee changes the clues

The clues are `content/games/crossword.csv`, one row a clue, English and Spanish side by side: its guide (every
column, the themes and levels, the checks) is [content/games/README.md](../content/games/README.md#crossword--crosswordcsv).
Every fact must be true: write where you checked it in `source` (a link, or a factbase id). After a commit the site
rebuilds in about 3 minutes; the Code check names any row with a mistake, and the build leaves that row out.

Since round 40 the file holds about 175 fact-checked clues (the owner's 25 first, then our history, La Viña, the
books, the Steps, Traditions and Concepts, service and a few for fun), every theme with words at each level. A sheet
never holds a clue that says another of its answers — as it is, as a plural or possessive, or as its singular (a
clue saying "Serenity Prayer" and the answer PRAYER; "Dr. Bob's" and BOB; "RLVs" and RLV) — while the pool has
other words: the puzzle takes another word instead. Grapevine, La Viña and Bill W. are the puzzles' subject — many
clues name them — so they stay answers all the same. (A clue that hints at an answer in other words — "faces" for
PHOTO — is the committee's to reword.)

## 8. Troubleshooting

| You see | Why, and what to do |
|---|---|
| "Not enough clues" and Print waits | Fewer than 3 answers match: turn on more themes or levels, or type your own clues (or turn "Only my clues" off). |
| "Only N clues match these settings…" | The pool has fewer clues than the difficulty's words: the puzzles have fewer words. Turn on more themes or levels. |
| "Sheet 2: 12 of the 15 words could join the grid" | Some words could not cross the others and no other clue could take their place. Another code (New code) or more themes usually fixes it. |
| "Sheet 1 has 18 words instead of 22, so that everything fits…" | With that many clues the page had no room at 7 pt (11 pt in Large print), even with shorter words in a smaller grid. The note lists what gives it room — fewer words, landscape (when the sheet is portrait), Large print off (when it is on), Meetings & contact off (when the sheet has it and visitors may turn it off). The difficulties fit as they are; Custom with many words can need it. |
| "Meetings & contact has no room on sheet 1…" | Only where visitors may turn the strip off: nothing fits that page as asked, not even with fewer words — shorten your clues, choose landscape, or turn Large print off. (While it is required the sheet keeps it, at the smallest sizes.) |
| "Only two lines fit: “…” is left out." | Under the Instructions box: the sheet prints two lines. Say it shorter, or choose landscape (its lines are longer). |
| "Left out of sheet 1 (no place to cross the other words): QQQ" | One of your own answers found no place to cross the others (QQQ shares no letter with them): change it, or add clues it can cross. |
| "Sheet 1 has room for 10 words, so these clues of yours are not on it: …" | You typed more clues than the difficulty's words: each sheet takes its own share of them. Custom takes up to 30 words. |
| A different puzzle on another computer | The code or a setting differs: send the link (**Copy a link to these settings**). |

## 9. Going further: where the code is

- The page: `src/pages/games-crossword.njk` (the builder's form, the no-JS sample sheet).
- The puzzles' logic: `src/assets/js/crossword-core.js` (`window.GVCrossword`: the settings, the pool, the seeded
  layout, the numbering, the one-page fit with the Meetings & contact strip's place, the link), on
  `src/assets/js/games-core.js` (what every game shares).
- The builder: `src/assets/js/crossword.js` (Alpine `crosswordBuilder`), with `src/assets/js/games-ui.js` (the strip, the
  two-line instructions, "© 2026 …").
- The clues at build: `eleventy/filters/crossword.js` (reading and checking the CSV, the sample) and
  `src/_data/crossword.js`.
- The words: `src/_i18n/crossword.json` (and `games.json` for the words every game shares); the look:
  `src/assets/css/areas/crossword.css` (classes `xw-`) through `src/assets/css/crossword.css`.
- The tests: `tests/test_r40_crossword.py`, `tests/test_r43_xword.py` (the strip's place, the instructions),
  `tests/test_crossword_csv.py`, `tests/browser/test_r40_crossword.py`, `tests/browser/test_r43_xword.py`.
