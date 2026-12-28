# The games' files — `content/games/`

This folder holds the committee's files for the **Games** (*Juegos*) under **Committee › Games** on the site:
`/games/` (Spanish: `/es/games/`). Each file is a list the committee edits — words to hide in a word search, clues
for a crossword, the prizes ready on a new Prize Wheel — and each game's builder reads it when the site is built.
Nothing here is a page: the games' pages make the sheets and the wheel from these lists, in both languages.

| File | Game | Its page | Its guide |
|---|---|---|---|
| [`word-search.csv`](#word-search--word-searchcsv) | Word Search (*Sopa de letras*) | `/games/word-search/` | [how-to/word-search.md](../../how-to/word-search.md) |
| [`crossword.csv`](#crossword--crosswordcsv) | Crossword (*Crucigrama*) | `/games/crossword/` | [how-to/crossword.md](../../how-to/crossword.md) |
| [`prize-wheel.csv`](#prize-wheel--prize-wheelcsv) | Prize Wheel (*Rueda de premios*) | `/games/prize-wheel/` | [how-to/prize-wheel.md](../../how-to/prize-wheel.md) |
| [`tic-tac-toe.csv`](#three-on-the-vine--tic-tac-toecsv) | Three on the Vine (*Tres en racimo*) — its question cards | `/games/tic-tac-toe/` | [how-to/tic-tac-toe.md](../../how-to/tic-tac-toe.md) |

Three games have no file here:

* **Bingo** keeps its squares where they always were: [`content/bingo/bingo.csv`](../bingo/README.md) (its page is
  `/games/bingo/` since round 40; it was `/gvr/bingo/`, which still forwards there).
* **Missing Titles** (*Títulos escondidos*) uses the book covers the site reads from the Grapevine and La Viña stores
  every day (the Shop page's books, `data/site/shop.json`): nothing to type — [its section](#missing-titles--no-file-the-stores-books)
  below says where they come from and how to fix a title or a cover. Its guide:
  [how-to/missing-titles.md](../../how-to/missing-titles.md).
* The **Raffle number picker** (*Sorteo de números*) keeps nothing on the site: the numbers and the prizes are typed
  on the page at the event and stay in that browser. Its guide: [how-to/raffle.md](../../how-to/raffle.md).

The whole Games section — what each game is for, how to print, how to use the wheel and the raffle at a table with no
Wi-Fi, how to add a game: [how-to/games.md](../../how-to/games.md).

## Editing a file, and when it shows

* **On github.com:** open the file, the pencil icon, edit, **Commit changes**. Or download it, edit it in **Excel**
  (or Google Sheets / LibreOffice) and save it as **CSV UTF-8** (Excel: *File → Save As → CSV UTF-8 (Comma
  delimited)*), then upload it in place of the old one. Plain "CSV" in Excel loses ñ and é.
* The first row is the header. **Blank rows are skipped, and so is a row whose `id` starts with `#`** (a draft or a
  note). Put a cell in double quotes when it holds a comma (Excel does it for you).
* Every row has an English and a Spanish column: a row with one language left blank is offered in the other language
  only. Write La Viña first in Spanish ("La Viña y Grapevine"), Grapevine first in English.
* After the commit, the site rebuilds itself in **about 3 minutes**. Somebody who has a game open gets the new list
  when they reload the page.
* **The check:** every commit runs the workflow *Code check (tests and test build)* (GitHub → Actions). A red ✗ names
  the file, the row and the mistake. A row with a mistake is left out of the game (the rest still works) and the
  build's log lists it. *Website update* still publishes the file: only the Code check goes red — fix a mistake soon.
* The AA way, in every file: first names only (never a last name), nothing sold and no money asked for, prizes are
  small things (literature, candy, a sticker), facts about Grapevine and La Viña only when they are true (say where
  you checked them).

## Word Search — `word-search.csv`

The words the Word Search (*Sopa de letras*, `/games/word-search/`) hides in its grids: one row a word, in English
and Spanish. Its guide: [how-to/word-search.md](../../how-to/word-search.md).

```
id,on,theme,level,en,es,hint_en,hint_es,notes
gv-grapevine,yes,grapevine,1,Grapevine,Grapevine,"AA's monthly magazine, founded in 1944","La revista mensual de AA, en inglés",owner's sample word
st-inventory,yes,steps,2,Inventory,Inventario,Steps Four and Ten ask us to take one,Pasos Cuatro y Diez: hacemos uno,Steps (SMF-121SP)
cm-workbook,yes,committee,2,Workbook,,Grapevine's guide for GVRs and committees,,GV Workbook 2026; LV's guide is the Manual del RLV
```

| Column | What to write |
|---|---|
| `id` | Needed. A short name for the row, unique: a–z, 0–9 and dashes (`gv-grapevine`, `st-inventory`), 48 characters at most. A theme's first letters as its start keep the file tidy. |
| `on` | `yes` (or blank) — in the puzzles; `no` — kept in the file but not used. |
| `theme` | Needed. One of `grapevine`, `lavina`, `books`, `steps`, `traditions`, `concepts`, `slogans`, `service`, `committee`, `events`, `fun` — the builder's theme chips. A new theme works too once `src/_i18n/word-search.json` has its name (`"wordsearch.theme.<theme>"`, English and Spanish). |
| `level` | Needed. `1` short and common · `2` medium · `3` long and rare. Easy uses level 1, Medium 1–2, Hard all three, Expert 2–3. The list counts each language's **letters** and takes the higher of the two: `1` up to 6 letters — and an everyday word of up to 10 (*Grapevine*, *sponsor*, *meeting*: Easy's grid is 10 × 10) —, `2` up to 10 letters (and a short word few people know: *GSR*, *NETA*), `3` 11 letters or more (phrases, book titles). |
| `en`, `es` | The word or short phrase as the list prints it — spaces, hyphens, apostrophes and accents are fine ("La Viña", "self-supporting", "recién llegado"). 30 characters at most. In the grid it is its **letters**: 3 to 20 of them (accents taken off; in a Spanish grid Ñ is its own letter). Leave one language **blank** when the word has no good match there: it is offered in the other language only. |
| `hint_en`, `hint_es` | Optional: a short clue (60 characters at most) for the sheets that list clues (Expert). Only with the word in that language. Keep it **true** — a fact about Grapevine, La Viña or AA that you checked (aagrapevine.org, aalavina.org, the Steps and Traditions as published), or a plain definition. |
| `notes` | Yours: where you checked a fact, why a word is there. Never shown. |

**The checks** (the Code check names the file, the row and the mistake; a row with a mistake is left out until it is
fixed): an `id` used twice or not written right; `on` that is not yes or no; an unknown theme; a level that is not
1, 2 or 3; a word with fewer than 3 or more than 20 letters, or longer than 30 characters; a clue longer than 60
characters, or a clue without its word; a row with no word at all; a word or a clue with the words the site never uses
(PDF, donations, sales words …); and two rows that spell the same letters in a language (the later one is named —
"Grapevine" and "grapevine" are the same word in a grid).

**Enough words:** each difficulty draws from the rows of its levels that fit its grid, with the themes the visitor
leaves on. Keep at least 22 rows of level 2 or 3 in **each** language (Expert, every theme on), and enough in every
theme that **each theme alone** fills an Easy sheet (8 words of level 1), a Medium one (12 of levels 1–2) and a Hard
one (16) in both languages — the Code check counts them, and draws real sheets from the file to make sure. Expert's
22 words need a few themes on: one small theme alone gives fewer, and the builder says so ("Only 14 words for 22 on a
sheet"). A word inside another word on the same sheet (ART in HEART) is never used with it, so a list of very short
words needs more of them.

**AA wording:** no last names, nothing for sale, no money asks (Tradition Six's "money" or Concept XII's "funds" as
a word is fine); words about drinking stay out of the list — and the grid's other letters never spell one of the
builder's short list of rude, drinking and drug words (`BLOCKED` in `src/assets/js/word-search-core.js`, English and
Spanish; everyday words that only sometimes mean a drink or a drug, like *pot* or *coke*, are not on it).

## Crossword — `crossword.csv`

The clues of the **Crossword** (*Crucigrama*, `/games/crossword/`). One row a clue, English and Spanish side by side;
each puzzle draws its words from the rows of the sheet's language, the themes switched on and the difficulty's
levels. The page's guide: [how-to/crossword.md](../../how-to/crossword.md).

| Column | What to write |
|---|---|
| `id` | A short name for the row: a–z, 0–9 and dashes (`preamble`, `story-archive`), unique, 48 characters at most. |
| `on` | `yes` (or blank) / `no` — `no` keeps the row but leaves it out of the puzzles. |
| `theme` | One of `grapevine`, `lavina`, `books`, `history`, `service`, `steps`, `traditions`, `concepts`, `fun` (the builder's chips). A new theme also needs its name in `src/_i18n/crossword.json` (`crossword.theme.<theme>`, English and Spanish). |
| `level` | `1` what most members know (Easy), `2` some know (Medium adds them), `3` hard (Hard adds them). |
| `answer_en` | The English answer as it is written: a word or a short phrase (`Preamble`, `Twelve Steps`). 3 to 15 letters in the grid (spaces, hyphens, apostrophes and accents take no square), 40 characters at most. |
| `clue_en` | The English clue, 160 characters at most. Use `____` for the blank; never the answer itself, nor its plural or possessive ("Steps", "Bob's") or its singular. |
| `answer_es`, `clue_es` | The same in Spanish (`Preámbulo`; **Ñ** is a square of its own in a Spanish grid). Natural Spanish, La Viña first ("La Viña y Grapevine"). |
| `source` | Where the fact was checked: a link (aagrapevine.org, aalavina.org, a Workbook PDF), `history.yml`, or a factbase id (`factbase f058`). Never shown. |
| `notes` | Anything for the committee. Never shown. |

* **A language is offered only with both its answer and its clue.** Leave both blank for a clue that only works in
  one language (a row with neither is a mistake).
* **True facts only** — a clue about Grapevine or La Viña must be true today; say where you checked it in `source`.
  The answer can differ between the languages when the facts call for it (the Spanish row for "Publisher" asks for
  *publicación*: the Spanish Service Manual names the job *responsable de publicación*).
* **Easy needs at least 10 clues of level 1, Medium 15 of levels 1–2, Hard 22** in each language (the Code check
  says so when a language has fewer: the puzzles would have fewer words). Give each theme some level-1 clues too:
  somebody may print an Easy puzzle of one theme only (each theme's chip shows how many it has).
* **A clue may name another row's answer** (the check only stops a clue that says its own): a puzzle never puts the
  two on the same sheet while it has other clues to use — the answer as it is, as a plural or possessive ("Dr.
  Bob's" for BOB, "RLVs" for RLV) or as its singular. The words most clues name — Grapevine, La Viña, Bill W. — are
  the subject, so they stay answers all the same. A clue that hints at another answer in other words ("faces" for
  PHOTO) is not seen: reword it when it gives too much away.
* **The checks** (the build leaves a row with a mistake out; the Code check names it): the id, `on`, the theme and
  the level; an answer without its clue (or the other way round); the letters (3–15) and the lengths; a clue that
  says its own answer (or its plural, possessive or singular); the same answer twice in a language (the later row is
  left out, both its languages); the words the site never
  uses (no donations, no contributions to Grapevine, no sales words, "document" rather than PDF).

## Missing Titles — no file: the stores' books

*Missing Titles* (*Títulos escondidos*, `/games/missing-titles/`) has **no CSV**: its covers and titles are the
books the official stores sell, which the site reads every day with the Shop page's prices (`scripts/sync/shop.py`:
Grapevine's `/store/books` and La Viña's `/tienda/libros`, `config/site.yml` `sources.grapevine.books` and
`sources.lavina.books`). For each book the sync saves its cover and a square crop of the cover's **artwork** — the
picture above the title band, so a cover never gives its title away — in `src/assets/cache/shop/books/`, and the
build hands the game the books (not the book sets, journals or agendas): each book's short title, its store, its
artwork and its `group` (the same artwork in another edition or the other store: one cover in the game). A box of
several books (its store title names its volumes: *The Next Frontier: Emotional Sobriety I & II*) is left out too:
its books are in the game on their own, and a box's title would match their covers as well. A new book
in a store joins the game by itself; a book the store drops leaves it two weeks later.

To change what the game shows, edit `config/site.yml` (by the book's **SKU**, on the store's product page) — never
`data/site/shop.json`, which the sync writes again every day:

| To … | Write, under `sources.grapevine:` or `sources.lavina:` | Example |
|---|---|---|
| change a book's title in the game (and on the Shop and in the site search) | `book_titles:` `{ SKU: "Short title" }` | `GV18: "The Language of the Heart"` |
| fix a cover's crop (it shows part of the title, or cuts the art) | `book_art:` `{ SKU: { top: px, bottom: px, cover: <picture name> } }` — the rows of the saved cover (400 px wide) that hold the artwork | `GV27: { top: 0, bottom: 350, cover: 4005e964c9338b3d }` |
| never show a book's cover in the game (its cover cannot be cropped without its title) — its title can still be one of Medium's extra titles | `book_art:` `{ SKU: skip }` | `GV35: skip` |
| make two covers count as one book (the same book with other art in the other store) | in `data/translations/overrides.yml`, the book's title in the other language: the other store's own title | `"Emotional Sobriety: The Next Frontier": { es: "Sobriedad Emocional: Más allá del horizonte" }` |

The change shows after the next shop sync and site build (the daily update). A sheet never shows one book twice:
the same artwork (`group`), the same title, or a title that is another book's translation or subtitle (*Sobriedad
Emocional* / *Emotional Sobriety*; *El Grupo Base* / *The Home Group*) make one book, and Medium's extra titles
never name a shown cover's book. The checks: the sync's own tests, and
`tests/test_r40_missing_titles.py` `RealPool` (enough covers of each store for the game; every preset laid out on the
day's books). The whole guide:
[how-to/missing-titles.md](../../how-to/missing-titles.md), section 6.

## Prize Wheel — `prize-wheel.csv`

The **ready-made prizes** of the Prize Wheel (`/games/prize-wheel/`): the ones a new wheel starts with, and the
choices beside "Your own words…" for each segment. Visitors can always type their own; this list is the committee's
suggestions. The page's guide: [how-to/prize-wheel.md](../../how-to/prize-wheel.md).

The file holds 25 prizes, in four groups (the order of the rows is the order of the choices on the page):

* **the new wheel** (`default` = yes, in this order — a wheel of 2 or 4 takes the first 2 or 4): Blind date with a
  Grapevine, Candy, Grapevine magazine, La Viña magazine, Bookmark, Sticker, Spin again, High five;
* **more to take home:** Pen, Daily Quote card, Magazine back issue, Small notebook, Crossword or word search, A poster
  for your group; and the Carry the Message gift (a Grapevine or La Viña gift subscription the committee would pay
  for), kept in the file with `on` = `no` — **off unless the committee decides to give one** (the owner's OK): then set
  `on` to `yes`, and back to `no` when there is none left to give;
* **another turn, or more:** Try again (left off the new wheel, so no first spin feels like a loss), Double prize!,
  Your choice of prize;
* **a little challenge** — Tell us your favorite story, Name a Grapevine book, Read the Preamble, Share a slogan, Read a
  Tradition aloud, Ask what a GVR does (*Pregunta qué hace un RLV*), Thank someone who serves: never a test; any answer
  counts, passing is fine, and a candy goes with it.

Each row's `notes` say what the prize is and, for a fact, where it was checked (the factbase's id).

| Column | What to write |
|---|---|
| `id` | A short name for the prize: a–z, 0–9 and dashes (`blind-date`, `candy`), 48 characters at most, each one once. A link a visitor copied names the prizes by their id, so **keep a prize's id** when you change its words (a new id is a new prize; a link with an id the file no longer has gets the ready-made prize in that place). |
| `on` | `yes` (or blank) to offer it, `no` to keep it in the file without offering it. |
| `default` | `yes`: on a new wheel. A new wheel takes the prizes marked `yes` first, in the file's order (the first 8; a wheel of 2 or 4 takes the first 2 or 4), then the others. Blank = no. |
| `en`, `es` | The prize's words on the wheel in English and Spanish: **28 characters at most** each (what a segment of an 8-prize wheel holds in readable letters; ñ and é count as one). A blank language = not offered in that language. |
| `notes` | For the committee only (what the prize is, where it comes from). Never shown. |

The checks (a row with a mistake is left out; the *Code check* names the row and the mistake):

* a missing, malformed or repeated `id`; `on` or `default` not yes / no; no words in either language; words longer
  than 28 characters;
* **the AA way:** a prize never costs the visitor anything — no prices, `$`, dollars, cash, *buy*, *pay*, gift cards or
  tickets (nothing is sold at our table: the Seventh Tradition); no hugs (a high five, with the person's OK, is the
  most); first names only (never a last or full name); and the booth's refused words (PDF, donations, sales and
  urgency words);
* two prizes that are on with the same words in a language (capitals ignored): the second one is left out.

On a computer, `python tests/test_prize_wheel_csv.py content/games/prize-wheel.csv` lists the file's problems (and
says "… prize(s), 0 problem(s)" when there are none).

## Three on the Vine — `tic-tac-toe.csv`

The **question cards** of Three on the Vine (*Tres en racimo*, `/games/tic-tac-toe/`, round 52): with *Questions* on,
every empty square of the board hides one of these cards, and a player answers it to grow a piece there; the printed
table set prints them as cards to cut apart (8 a page, the answer upside down at each card's foot, its "Did you know?"
line when it fits — [how-to/tic-tac-toe.md §6](../../how-to/tic-tac-toe.md#6-print-a-table-set)). One row a card, in
English and Spanish. The page's guide: [how-to/tic-tac-toe.md](../../how-to/tic-tac-toe.md).

| Column | What to write |
|---|---|
| `id` | A short name for the card: a–z, 0–9 and dashes, 48 characters at most, each one once; by custom its theme first (`gv-founded-1944`, `lv-first-issue`). |
| `on` | `yes` to use it, `no` to keep it in the file without using it. |
| `theme` | One of `grapevine`, `lavina`, `history`, `books`, `steps`, `traditions`, `concepts`, `service`, `fun` (the crossword's themes): the chip it belongs to and the small icon on its square. |
| `level` | `1` (most members know it), `2` or `3`. Easy questions use level 1; Medium levels 1–2; Hard levels 2–3. |
| `q_en` | The question, 140 characters at most. It must not give its own answer away. |
| `a_en` | The **right** answer, 48 characters at most. |
| `x1_en`, `x2_en`, `x3_en` | Three **wrong** answers, 48 characters at most each — clearly wrong to someone who knows, never a trick and never a second right answer. Easy and Medium show two of them, Hard all three. |
| `note_en` | Optional: a "Did you know?" line shown after the answer, 160 characters at most. |
| `q_es` … `note_es` | The same six in Spanish — written in natural Spanish for La Viña's readers, not word for word. Keep the slots together: `x1_es` says what `x1_en` says (and so on), because a card in **Both** — on the screen and on paper — shows each answer as "English / Spanish" on one line. |
| `source` | **Required, never shown:** where the fact was checked (a factbase id such as `factbase f058`, a page `aagrapevine.org/…`, `P-52 p. 17` …). |
| `notes` | For the committee only. Never shown. |

The rules (a row with a mistake is left out of the game; the build's log and the *Code check* name the file, the row and
the mistake):

* a language is **complete** (`q`, `a`, `x1`–`x3`) or **wholly blank** — the card is then offered only in the other
  language (and not under "Both");
* the four answers of a language all differ (capitals and accents ignored); the question never holds its answer;
* **the AA way and the site's words:** no prices or sales words, no money asks, no last names (Bill W., Dr. Bob and Lois W.
  as the decks name them), nothing about drinking itself; never *quiz*, *lesson*, *PDF* and the site's other refused
  words; a `source` on every row.

What no check can see is the committee's to keep: **true facts only** (from the verified fact base, the crossword's and
word search's rows, AA's and Grapevine's own documents); the Steps, Traditions and Concepts in our own words, never long
quotes; no Grapevine or La Viña story quoted; nothing that names a member.

**Enough cards:** the game needs 3 cards in reach to start a game (the page says so when the chips leave fewer). The
bank's targets — **60** complete cards a language, **4** level-1 cards of every theme a language, **30** cards of levels
2–3 a language (a 5 × 5 Hard game with every theme on) — are checked by `tests/test_tic_tac_toe_csv.py` (`Real`). Round
52's file is a fact-checked bank of **135** cards, every one in both languages, **134** of them on (levels 1 / 2 / 3:
56 / 52 / 26; 4 to 8 level-1 cards of every theme), so it meets all three; a row whose id starts with `#` is a comment,
skipped.

On a computer, `python -m unittest tests.test_tic_tac_toe_csv -v` checks the file and its fixtures.

## Raffle number picker — no file here

The **Raffle number picker** (*Sorteo de números*, `/games/raffle/`) has **no CSV**: it is a free door-prize drawing
from the numbers on the registration badges, and everything it needs is typed on the page at the event — the badges'
numbers (`1-150, 201-260, 300`), the numbers left out, the prizes and how many of each. All of it stays in that
browser (nothing is kept on the site or sent anywhere). The **Quick add** prizes (a Grapevine or La Viña book or
magazine, a bookmark, candy, a sticker) are words of the page, `raffle.preset.*` in `src/_i18n/raffle.json`, not a
list here. How to number the badges and run the drawing: [how-to/raffle.md](../../how-to/raffle.md).
