"""The Word Search's CSV (content/games/word-search.csv → the Word Search under Committee › Games, /games/word-search/
and /es/games/word-search/, src/pages/games-word-search.njk): every row stays complete, correct and in line with AA's
principles.

This file is the CHECKER the committee's Code check runs, and the Python twin of the build's own checker
(eleventy/filters/word-search.js checkWordSearchCsv, which leaves a row with a mistake out of the puzzles): the same
rules, the same problem lines, the same items — the tests hold the two together. The rules (aagrapevine-ops/r40/SPEC.md
§4; the owner's guide is content/games/README.md "Word Search"):

  * the file: UTF-8 (a BOM is fine), commas, the first row the header; RFC 4180 quotes — read by the booth's reader
    (booth.js parseCsv, here test_booth_csv.parse_csv: word-search.js reuses it, so this file does too); a cell that
    opens a quote and never closes it is named;
  * the header: column names in any order and capitalization, unknown columns ignored, a known one twice named (the
    first one is used); `id`, `theme` and `level` needed;
  * each row (a blank row and a row whose id starts with "#" are skipped; a row switched off with on = no is checked
    all the same; every cell read as one line: NFC, each run of white space one space): a unique id (a-z, 0-9,
    dashes, 48 characters at most), on, theme (grapevine … fun, or a new theme src/_i18n/word-search.json names:
    "wordsearch.theme.<theme>" in English and Spanish), level (1, 2 or 3); each language's word (30 characters at most;
    3 to 20 LETTERS in a grid — GVGames.letters: A–Z, accents off, Ñ its own letter in Spanish) and its hint (60
    characters at most, only with the word); a row with no word at all is a mistake; no refused word in a word or a
    hint (the booth's: test_booth_csv.refused_in, the twin of booth.js refusedIn — PDF, donations, sales and urgency
    words …); two rows that are on never spell the same letters in a language (the first one keeps them; rows with
    other mistakes take no part).

The items are the build's: { id, theme, level, en, es, hint: {en, es} } — a language the row is not offered in is "".

  * Real — the real content/games/word-search.csv (the committee's list): no problem at all, the owner's 15 words in
    both languages, enough words for every difficulty in both languages with every theme on (Easy 8 of level 1 that
    fit 10 letters … Expert 22 of levels 2–3) and with each theme alone (Easy, Medium and Hard), the puzzles the core
    draws from it full (every difficulty, Large print, each theme alone — through tests/nodejs.py), every theme used.
    A CONTENT test (scripts/ops/gate_tests.py): the Code check runs it, Website update leaves it out;
  * Fixtures — tests/fixtures/word_search_csv/*.csv, line by line (good.csv and pool.csv have no mistake: pool.csv is
    the list tests/test_r40_word_search.py builds its pages from);
  * Twin — the build's JavaScript checker gives the same lines, items, rows and row numbers for every fixture, the
    inline cases and the real file, a Spanish line for every problem, the same constants, the same grid letters
    (GVGames.letters) and the same themes (through tests/nodejs.py; skipped without Node.js or node_modules).

    .venv\\Scripts\\python.exe tests\\test_word_search_csv.py content\\games\\word-search.csv     (one file: its problems)
    python -m unittest tests.test_word_search_csv -v
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
import unittest
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402
from test_booth_csv import parse_csv, read_csv_file, refused_in  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CSV_FILE = ROOT / "content" / "games" / "word-search.csv"
I18N_FILE = ROOT / "src" / "_i18n" / "word-search.json"
FIXTURES = ROOT / "tests" / "fixtures" / "word_search_csv"

# ------------------------------------------------------------------------------------------- word-search.js's constants
COLUMNS = ["id", "on", "theme", "level", "en", "es", "hint_en", "hint_es", "notes"]
THEMES = ["grapevine", "lavina", "books", "steps", "traditions", "concepts", "slogans", "service", "committee", "events", "fun"]
LEVELS = [1, 2, 3]
LIMITS = {"id": 48, "word": 30, "letters": [3, 20], "hint": 60}
LANGS = ("en", "es")
LANG_NAME = {"en": {"en": "English", "es": "inglés"}, "es": {"en": "Spanish", "es": "español"}}
ON_YES = ["yes", "y", "true", "1", "si", "sí"]
ON_NO = ["no", "n", "false", "0"]
ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
THEME_KEY = re.compile(r"^wordsearch\.theme\.([a-z0-9]+(?:-[a-z0-9]+)*)$")
# white space, spelled out as word-search.js (and booth.js) spell it
WS_CHARS = " \t\n\r\f\v   -     　﻿"
SPACES = re.compile(f"[{WS_CHARS}]+")
TRIM = re.compile(f"^[{WS_CHARS}]+|[{WS_CHARS}]+$")
# GVGames.letters (games-core.js): the letters with no accent to take off
FOLD = {"Æ": "AE", "Œ": "OE", "Ø": "O", "Đ": "D", "Ł": "L", "Þ": "TH", "Ð": "D", "ẞ": "SS"}


def one_line(v) -> str:
    """A cell as the checks read it: Unicode NFC, every run of white space one space, nothing around it."""
    s = unicodedata.normalize("NFC", "" if v is None else str(v))
    return TRIM.sub("", SPACES.sub(" ", s))


def letters(v, lang: str) -> str:
    """games-core.js GVGames.letters: the letters a puzzle grid gets — A–Z uppercase, accents off, every non-letter
    dropped; Ñ kept as its own letter in Spanish."""
    s = unicodedata.normalize("NFC", "" if v is None else str(v)).upper()
    s = "".join(FOLD.get(c, c) for c in s)

    def strip(t: str) -> str:
        t = re.sub("[̀-ͯ]", "", unicodedata.normalize("NFD", t))
        return re.sub("[^A-Z]+", "", t)
    if lang == "es":
        return "Ñ".join(strip(p) for p in s.split("Ñ"))
    return strip(s)


def theme_names_of(data) -> list[str]:
    """src/_i18n/word-search.json (its data) → the themes it names (word-search.js themeNamesOf)."""
    if not isinstance(data, dict):
        return []
    out: list[str] = []
    for k, v in data.items():
        m = THEME_KEY.match(k)
        if m and isinstance(v, dict) and one_line(v.get("en")) and one_line(v.get("es")) and m[1] not in out:
            out.append(m[1])
    return out


def i18n_theme_names(path: Path = I18N_FILE) -> list[str]:
    try:
        return theme_names_of(json.loads(path.read_bytes().decode("utf-8", errors="replace")))
    except (OSError, ValueError):
        return []


# ----------------------------------------------------------------------------------------------------------------
# The checker (the build's checkWordSearchCsv, line for line)
# ----------------------------------------------------------------------------------------------------------------
class Checked(NamedTuple):
    items: list[dict]       # the words the puzzles can use, in file order
    problems: list[str]     # one line per mistake: "word-search.csv row 14 (gv-art): …" (the build's where: en)
    rows: int               # the rows after the header
    row_of: dict[str, int]  # each item's row


def check_word_search_csv(text: str, file: str = "word-search.csv", theme_names=()) -> Checked:
    """A CSV text → Checked(items, problems, rows, row_of). theme_names: the themes src/_i18n/word-search.json names."""
    theme_names = list(theme_names or [])
    items: list[dict] = []
    problems: list[str] = []
    row_of: dict[str, int] = {}
    if "�" in text:
        problems.append(f"{file}: the file is not saved as UTF-8: letters like ñ and é may be wrong (Excel: Save As → CSV UTF-8)")
    rows, unclosed = parse_csv(text)
    if unclosed:
        problems.append(f'{file} row {unclosed}: a cell starts with a double quote (") that is never closed: everything after '
                        "it was read as that one cell")
    header = rows[0] if rows else []
    if not any(one_line(c) for c in header):
        problems.append(f"{file}: the file is empty: the first row must be the header (id,on,theme,…)")
        return Checked(items, problems, 0, row_of)
    col: dict[str, int] = {}
    twice: set[str] = set()
    for i, h in enumerate(header):
        k = one_line(h).lower()
        if not k:
            continue
        if k not in col:
            col[k] = i
        elif k in COLUMNS and k not in twice:
            twice.add(k)
            problems.append(f"{file} header: column {k} is in the header twice: the first one is used")
    for need in ("id", "theme", "level"):
        if need not in col:
            problems.append(f"{file} header: the header (first row) has no {need} column")
    if any(k not in col for k in ("id", "theme", "level")):
        return Checked(items, problems, len(rows) - 1, row_of)

    seen: dict[str, int] = {}
    spelled: dict[str, dict[str, tuple[int, str]]] = {"en": {}, "es": {}}
    themes = ", ".join(THEMES)
    for r in range(1, len(rows)):
        cells = rows[r]
        row_no = r + 1
        if not any(one_line(c) for c in cells):
            continue

        def get(k: str) -> str:
            return cells[col[k]] if k in col and col[k] < len(cells) else ""
        id_raw = one_line(get("id"))
        if id_raw.startswith("#"):
            continue
        where = f"{file} row {row_no}" + (f" ({id_raw[:LIMITS['id']]})" if id_raw else "")
        errs: list[str] = []
        if len(cells) > len(header) and any(one_line(c) for c in cells[len(header):]):
            problems.append(f"{where}: the row has {len(cells)} cells but the header has {len(header)}: a comma inside a word "
                            "or a hint needs the whole cell in double quotes")
            continue
        rid = ""
        if not id_raw:
            errs.append("id is empty")
        elif not ID.match(id_raw) or len(id_raw) > LIMITS["id"]:
            errs.append(f'id "{id_raw}": use only a–z, 0–9 and dashes (no spaces or capitals), at most {LIMITS["id"]} characters')
        elif id_raw in seen:
            errs.append(f'id "{id_raw}" is already used in row {seen[id_raw]}')
        else:
            rid = id_raw
            seen[rid] = row_no
        on_raw = one_line(get("on"))
        on = True
        if on_raw:
            if on_raw.lower() in ON_NO:
                on = False
            elif on_raw.lower() not in ON_YES:
                errs.append(f'on "{on_raw}": write yes or no')
        theme_raw = one_line(get("theme"))
        theme = theme_raw.lower()
        if not theme_raw:
            errs.append(f"theme is empty ({themes})")
        elif theme not in THEMES and theme not in theme_names:
            errs.append(f'theme "{theme_raw}" is not one of: {themes} — a new theme also needs its name in '
                        f'src/_i18n/word-search.json ("wordsearch.theme.{theme}", in English and Spanish)')
        level_raw = one_line(get("level"))
        level = int(level_raw) if re.fullmatch(r"[123]", level_raw) else 0
        if not level_raw:
            errs.append("level is empty: write 1, 2 or 3")
        elif not level:
            errs.append(f'level "{level_raw}": write 1 (short and common), 2 or 3 (long and rare)')

        lang_of: dict[str, dict] = {}
        langs: list[str] = []
        for lang in LANGS:
            word = one_line(get(lang))
            hint = one_line(get(f"hint_{lang}"))
            lang_of[lang] = {"word": word, "hint": hint, "letters": ""}
            if not word:
                if hint:
                    errs.append(f"hint_{lang} is filled but {lang} is empty: write the {LANG_NAME[lang]['en']} word, or empty the hint")
                continue
            langs.append(lang)
            if len(word) > LIMITS["word"]:
                errs.append(f"{lang}: {len(word)} characters ({LIMITS['word']} at most)")
            lt = letters(word, lang)
            lang_of[lang]["letters"] = lt
            lo, hi = LIMITS["letters"]
            if len(lt) < lo or len(lt) > hi:
                errs.append(f'{lang} "{word}": {len(lt)} letters in a grid ({lo} to {hi})')
            if hint and len(hint) > LIMITS["hint"]:
                errs.append(f"hint_{lang}: {len(hint)} characters ({LIMITS['hint']} at most)")
            for name, v in ((lang, word), (f"hint_{lang}", hint)):
                if not v:
                    continue
                for hit, why in refused_in(v):
                    errs.append(f"{name}: “{hit}” is not used in the word search — {why}")
        if not langs:
            errs.append("the row has no word in English or Spanish: fill in en, es or both")
        if not errs and on:
            for lang in langs:
                first = spelled[lang].get(lang_of[lang]["letters"])
                if first:
                    errs.append(f"{lang} spells {lang_of[lang]['letters']}, as row {first[0]} ({first[1]}) does: a sheet could "
                                "list the same word twice")
            if not errs:
                for lang in langs:
                    spelled[lang][lang_of[lang]["letters"]] = (row_no, rid)
        if errs:
            problems.extend(f"{where}: {e}" for e in errs)
            continue
        if not on:
            continue
        items.append({
            "id": rid, "theme": theme, "level": level,
            "en": lang_of["en"]["word"] if "en" in langs else "", "es": lang_of["es"]["word"] if "es" in langs else "",
            "hint": {"en": lang_of["en"]["hint"] if "en" in langs else "", "es": lang_of["es"]["hint"] if "es" in langs else ""},
        })
        row_of[rid] = row_no
    return Checked(items, problems, len(rows) - 1, row_of)


def check_file(path: Path, theme_names=None) -> Checked:
    """A CSV file checked as the build checks it (the themes of src/_i18n/word-search.json unless given)."""
    return check_word_search_csv(read_csv_file(path), file=path.name,
                                 theme_names=i18n_theme_names() if theme_names is None else theme_names)


# ----------------------------------------------------------------------------------------------------------------
# What each fixture must give, line by line
# ----------------------------------------------------------------------------------------------------------------
ID_RULE = "use only a–z, 0–9 and dashes (no spaces or capitals), at most 48 characters"
NOT_USED = "is not used in the word search —"
EXPECTED: dict[str, tuple[list[str], list[str]]] = {
    "good.csv": (["gv-grapevine", "lv-lavina", "bk-heart", "st-inventory", "tr-self", "co-trustees", "sl-one-day",
                  "sv-newcomer", "cm-gvr", "ev-taller", "fn-coffee", "fn-spaces", "fn-nino"], []),
    "pool.csv": (None, []),
    "mistakes.csv": (["fn-ok"], [
        "mistakes.csv row 2: id is empty",
        f'mistakes.csv row 3 (Fun-Caps): id "Fun-Caps": {ID_RULE}',
        'mistakes.csv row 5 (fn-ok): id "fn-ok" is already used in row 4',
        'mistakes.csv row 6 (fn-on): on "maybe": write yes or no',
        f'mistakes.csv row 7 (fn-theme): theme "games" is not one of: {", ".join(THEMES)} — a new theme also needs its '
        'name in src/_i18n/word-search.json ("wordsearch.theme.games", in English and Spanish)',
        f"mistakes.csv row 8 (fn-notheme): theme is empty ({', '.join(THEMES)})",
        'mistakes.csv row 9 (fn-level): level "4": write 1 (short and common), 2 or 3 (long and rare)',
        "mistakes.csv row 10 (fn-nolevel): level is empty: write 1, 2 or 3",
        'mistakes.csv row 11 (fn-short): en "AA": 2 letters in a grid (3 to 20)',
        'mistakes.csv row 11 (fn-short): es "AA": 2 letters in a grid (3 to 20)',
        "mistakes.csv row 12 (fn-long): en: 38 characters (30 at most)",
        'mistakes.csv row 12 (fn-long): en "the twelve steps and twelve traditions": 33 letters in a grid (3 to 20)',
        "mistakes.csv row 13 (fn-hint-long): hint_en: 66 characters (60 at most)",
        "mistakes.csv row 14 (fn-hint-alone): hint_es is filled but es is empty: write the Spanish word, or empty the hint",
        "mistakes.csv row 15 (fn-none): the row has no word in English or Spanish: fill in en, es or both",
        f"mistakes.csv row 16 (fn-pdf): en: “PDF” {NOT_USED} say “document” instead",
        f"mistakes.csv row 17 (fn-donate): en: “donations” {NOT_USED} Grapevine and La Viña take no donations (say “Carry the "
        "Message gift”)",
        f"mistakes.csv row 17 (fn-donate): es: “donativos” {NOT_USED} Grapevine and La Viña take no donations (say “Carry the "
        "Message gift”)",
        "mistakes.csv row 18 (fn-again): en spells SMILE, as row 4 (fn-ok) does: a sheet could list the same word twice",
        "mistakes.csv row 18 (fn-again): es spells SONRISA, as row 4 (fn-ok) does: a sheet could list the same word twice",
        "mistakes.csv row 20 (fn-extra): the row has 10 cells but the header has 9: a comma inside a word or a hint needs the "
        "whole cell in double quotes",
        'mistakes.csv row 21 (fn-letters): en "¡¿!!": 0 letters in a grid (3 to 20)',
    ]),
    "header-missing.csv": ([], [
        "header-missing.csv header: the header (first row) has no theme column",
        "header-missing.csv header: the header (first row) has no level column",
    ]),
    "header-twice.csv": (["fn-first"], [
        "header-twice.csv header: column en is in the header twice: the first one is used",
        "header-twice.csv header: column level is in the header twice: the first one is used",
    ]),
    "empty.csv": ([], ["empty.csv: the file is empty: the first row must be the header (id,on,theme,…)"]),
    "not-utf8.csv": (["fn-nino"], [
        "not-utf8.csv: the file is not saved as UTF-8: letters like ñ and é may be wrong (Excel: Save As → CSV UTF-8)",
    ]),
    "structure.csv": (["fn-comma", "fn-quote", "fn-lines"], [
        'structure.csv row 5: a cell starts with a double quote (") that is never closed: everything after it was read as '
        "that one cell",
        "structure.csv row 5 (fn-unclosed): en: 46 characters (30 at most)",
        'structure.csv row 5 (fn-unclosed): en "never closed,hola fn-after,fun,1,after,después": 37 letters in a grid (3 to 20)',
    ]),
}

# Cases held in the test itself: what a repository's line ends cannot keep (CRLF, a BOM before the header, a lone CR)
INLINE: dict[str, str] = {
    "crlf-bom.csv": "﻿id,on,theme,level,en,es\r\n"
                    'fn-hello,yes,fun,1,"Easy\r\nDoes It","Poco\r\na poco"\r\n'
                    "#note,,,,,\r\n\r\n",
    "cr-only.csv": "id,theme,level,en\rfn-cr,fun,2,crossword\r",
    "themes.csv": "id,theme,level,en,es\nfn-new,games,1,puzzle,acertijo\nfn-two,Two-Words,1,riddle,adivinanza\n",
}


def _main(argv: list[str]) -> int:
    """`python tests/test_word_search_csv.py file.csv …` — each file's words and its problems (exit 1 with any)."""
    bad = 0
    for path in (Path(a) for a in argv):
        checked = check_file(path)
        print(f"{path}: {len(checked.items)} word(s) for the puzzles, {len(checked.problems)} problem(s)")
        for p in checked.problems:
            print(f"  {p}")
        bad += len(checked.problems)
    return 1 if bad else 0


# ----------------------------------------------------------------------------------------------------------------
# The tests
# ----------------------------------------------------------------------------------------------------------------
OWNER_15 = ["art", "books", "epub", "grapevine", "inspiration", "instagram", "jokes", "lavina", "literature", "magazine",
            "message", "photos", "podcast", "quote", "stories"]
# each difficulty's need with every theme on: (levels, the longest word its grid takes, words a sheet) —
# word-search-core.js PRESETS (and Large print's 15 × 15 for Hard and Expert)
NEEDS = {"easy": ([1], 10, 8), "medium": ([1, 2], 13, 12), "hard": ([1, 2, 3], 16, 16), "expert": ([2, 3], 20, 22),
         "hard-large": ([1, 2, 3], 15, 14), "expert-large": ([2, 3], 15, 12)}


class Real(unittest.TestCase):
    """content/games/word-search.csv, the file the committee edits (a CONTENT test: scripts/ops/gate_tests.py)."""

    @classmethod
    def setUpClass(cls):
        cls.text = read_csv_file(CSV_FILE)
        cls.checked = check_word_search_csv(cls.text, theme_names=i18n_theme_names())
        cls.items = cls.checked.items
        cls.rows, _ = parse_csv(cls.text)

    def test_no_problem_at_all(self):
        self.assertEqual(self.checked.problems, [],
                         "fix these rows in content/games/word-search.csv (content/games/README.md says how)")

    def test_utf8_with_the_header_first(self):
        CSV_FILE.read_bytes().decode("utf-8")   # strict: never a byte that is not UTF-8
        header = [one_line(h).lower() for h in self.rows[0]]
        self.assertEqual([c for c in COLUMNS if c not in header], [], "columns missing from the header")

    def test_the_owners_fifteen_words_in_both_languages(self):
        en = {letters(i["en"], "en") for i in self.items if i["en"]}
        for w in OWNER_15:
            with self.subTest(word=w):
                self.assertIn(letters(w, "en"), en)
                row = next(i for i in self.items if i["en"] and letters(i["en"], "en") == letters(w, "en"))
                self.assertTrue(row["es"], f"{w}: its Spanish word")

    def test_enough_words_for_every_difficulty_in_both_languages(self):
        for lang in LANGS:
            for name, (levels, longest, need) in NEEDS.items():
                with self.subTest(lang=lang, difficulty=name):
                    have = {letters(i[lang], lang) for i in self.items
                            if i[lang] and i["level"] in levels and 3 <= len(letters(i[lang], lang)) <= longest}
                    self.assertGreaterEqual(len(have), need + 4, "a few to spare: a word inside another is skipped")

    def test_each_theme_alone_fills_easy_medium_and_hard(self):
        # a visitor may switch every theme chip off but one: each theme alone still fills an Easy, a Medium and a Hard
        # sheet in both languages (Expert's 22 words need several themes on — the builder says "Only 14 words for 22")
        for lang in LANGS:
            for theme in THEMES:
                for name in ("easy", "medium", "hard"):
                    levels, longest, need = NEEDS[name]
                    with self.subTest(lang=lang, theme=theme, difficulty=name):
                        have = {letters(i[lang], lang) for i in self.items if i[lang] and i["theme"] == theme
                                and i["level"] in levels and 3 <= len(letters(i[lang], lang)) <= longest}
                        self.assertGreaterEqual(len(have), need)

    def test_the_core_draws_full_sheets_from_the_list(self):
        # the puzzles themselves (word-search-core.js on this file, in Node): every difficulty in both languages, Large
        # print too, and each theme alone for Easy, Medium and Hard — every sheet hides the plan's number of words
        # (none short, none left out for room or because it did not fit)
        res = run_js(self, """
            const S = await imp("eleventy/filters/word-search.js");
            const W = S.wordSearchCore();
            const items = S.loadWordSearch().items;
            const found = [];
            const codes = ["GV65", "K7Q2", "RLV2", "ZX9P", "M4TA", "H3BQ"];
            const look = (raw, label) => {
              for (const code of codes) {
                const s = W.normalize({ ...raw, code });
                const sh = W.sheet(items, s, 0);
                const want = W.plan(s).words;
                if (sh.words.length !== want || sh.dropped.length || sh.short) {
                  found.push(`${label} ${code}: ${sh.words.length} of ${want} words, short ${sh.short}, dropped ` +
                    sh.dropped.map((d) => `${d.word} (${d.why})`).join(", "));
                }
              }
            };
            for (const lang of ["en", "es"]) {
              for (const large of [false, true]) {
                for (const level of ["easy", "medium", "hard", "expert"]) {
                  look({ level, lang, large }, `${level} ${lang}${large ? " large" : ""}`);
                }
                look({ level: "expert", list: "lengths", lang, large }, `expert lengths ${lang}${large ? " large" : ""}`);
              }
              for (const theme of W.THEMES) {
                for (const level of ["easy", "medium", "hard"]) {
                  look({ level, lang, off: W.THEMES.filter((t) => t !== theme) }, `${level} ${lang} ${theme} alone`);
                }
              }
            }
            out(found);
        """)
        self.assertEqual(res, [], "sheets the real list cannot fill (content/games/README.md \"Enough words\")")

    def test_every_theme_and_level_is_used_with_hints(self):
        self.assertEqual(sorted({i["theme"] for i in self.items}), sorted(THEMES))
        self.assertEqual(sorted({i["level"] for i in self.items}), LEVELS)
        for lang in LANGS:
            with self.subTest(lang=lang):
                words = [i for i in self.items if i[lang]]
                self.assertGreaterEqual(len(words), 50)
                # Expert lists clues: most of its words have one
                hinted = [i for i in words if i["hint"][lang]]
                self.assertGreaterEqual(len(hinted), len(words) * 0.8)

    def test_aa_wording(self):
        for i in self.items:
            for lang in LANGS:
                text = f"{i[lang]} {i['hint'][lang]}".lower()
                with self.subTest(id=i["id"], lang=lang):
                    for bad in ("beer", "wine", "drunk", "cerveza", "vino ", "borracho", "buy ", "compra", "$"):
                        self.assertNotIn(bad, text)


class Fixtures(unittest.TestCase):
    """tests/fixtures/word_search_csv: each file's words and its problems, line by line."""

    def test_every_fixture_is_listed(self):
        self.assertEqual(sorted(f.name for f in FIXTURES.glob("*.csv")), sorted(EXPECTED))

    def test_each_fixture_line_by_line(self):
        for name, (ids, lines) in EXPECTED.items():
            with self.subTest(fixture=name):
                checked = check_file(FIXTURES / name, theme_names=[])
                self.assertEqual(checked.problems, lines)
                if ids is not None:
                    self.assertEqual([i["id"] for i in checked.items], ids)

    def test_what_the_good_rows_become(self):
        good = check_file(FIXTURES / "good.csv", theme_names=[])
        items = {i["id"]: i for i in good.items}
        self.assertEqual(good.rows, 16)
        self.assertEqual(good.row_of["gv-grapevine"], 2)
        self.assertEqual(items["bk-heart"], {"id": "bk-heart", "theme": "books", "level": 3, "en": "Language of the Heart",
                                             "es": "El Lenguaje del Corazón",
                                             "hint": {"en": "Bill W.'s Grapevine writings in one book",
                                                      "es": "Los escritos de Bill W. en un libro"}})
        self.assertEqual((items["cm-gvr"]["es"], items["cm-gvr"]["hint"]), ("", {"en": "A Grapevine representative", "es": ""}))
        self.assertEqual((items["ev-taller"]["en"], items["ev-taller"]["es"]), ("", "taller"))
        self.assertEqual(items["fn-spaces"]["en"], "Easy Does It", "one line: each run of spaces one space")
        self.assertNotIn("fn-off", items)
        self.assertEqual(sorted({i["theme"] for i in good.items}), sorted(THEMES))
        self.assertEqual(letters(items["lv-lavina"]["es"], "es"), "LAVIÑA")
        self.assertEqual(letters(items["lv-lavina"]["en"], "en"), "LAVINA")
        self.assertEqual(letters(items["tr-self"]["en"], "en"), "SELFSUPPORTING")
        # the pool the page tests build from: no mistake, enough words for Medium in both languages
        pool = check_file(FIXTURES / "pool.csv", theme_names=[])
        self.assertEqual(pool.problems, [])
        for lang in LANGS:
            self.assertGreaterEqual(len([i for i in pool.items if i[lang] and i["level"] in (1, 2)]), 30)
        self.assertIn("fn-markup", [i["id"] for i in pool.items])

    def test_a_new_theme_needs_its_words(self):
        r = check_word_search_csv(INLINE["themes.csv"], file="themes.csv", theme_names=["games"])
        self.assertEqual([i["id"] for i in r.items], ["fn-new"])
        self.assertEqual(len(r.problems), 1)
        self.assertIn('theme "Two-Words" is not one of', r.problems[0])
        self.assertEqual(theme_names_of({"wordsearch.theme.games": {"en": "Games", "es": "Juegos"},
                                         "wordsearch.theme.half": {"en": "Half", "es": ""}, "other.theme.x": {"en": "x", "es": "x"}}),
                         ["games"])
        self.assertEqual(i18n_theme_names(), THEMES, "src/_i18n/word-search.json names the eleven themes, in order")


class Twin(unittest.TestCase):
    """The build's checker (eleventy/filters/word-search.js checkWordSearchCsv) gives the same lines, items, rows and row
    numbers as this one — for every fixture, the inline cases and the real file — and a Spanish line for every problem;
    the constants, the grid letters and the themes are the same too."""

    def test_the_same_lines_and_items(self):
        cases = [{"name": f.name, "text": read_csv_file(f), "themes": []} for f in sorted(FIXTURES.glob("*.csv"))]
        cases += [{"name": n, "text": t, "themes": []} for n, t in INLINE.items()]
        cases.append({"name": "themes.csv", "text": INLINE["themes.csv"], "themes": ["games"]})
        cases.append({"name": CSV_FILE.name, "text": read_csv_file(CSV_FILE), "themes": i18n_theme_names()})
        res = run_js(self, """
            const S = await imp("eleventy/filters/word-search.js");
            out(input.cases.map((c) => {
              const r = S.checkWordSearchCsv(c.text, { file: c.name, themeNames: c.themes });
              return { items: r.items, rows: r.rows, rowOf: r.rowOf,
                       lines: r.problems.map((p) => `${p.where}: ${p.en}`), es: r.problems.map((p) => p.es) };
            }));
        """, data={"cases": cases})
        self.assertEqual(len(res), len(cases))
        for c, js in zip(cases, res):
            with self.subTest(file=c["name"], themes=c["themes"]):
                py = check_word_search_csv(c["text"], file=c["name"], theme_names=c["themes"])
                self.assertEqual(js["lines"], py.problems)
                self.assertEqual(js["items"], py.items)
                self.assertEqual([list(i) for i in js["items"]], [list(i) for i in py.items], "the keys in the same order")
                self.assertEqual((js["rows"], js["rowOf"]), (py.rows, py.row_of))
                for en_line, es in zip(js["lines"], js["es"]):
                    self.assertTrue(es.strip(), en_line)
                    self.assertNotEqual(es, en_line.split(": ", 1)[1], "the Spanish line is a translation")

    def test_the_same_rules_and_letters(self):
        words = ["La Viña", "self-supporting", "recién llegado", "Ñandú", "ño", "Æsop's Œuvre", "Straße", "¡¿!!",
                 "One Day at a Time", "  spaced   out ", "Ünïcödé", "Ø Đ Ł Þ Ð ẞ", "123 go", "COÑO", "café", "ÁÉÍÓÚ"]
        i18n = [None, [], {"wordsearch.theme.games": {"en": "Games", "es": "Juegos"}},
                {"wordsearch.theme.half": {"en": "Half", "es": ""}}, json.loads(I18N_FILE.read_text(encoding="utf-8"))]
        res = run_js(self, """
            const S = await imp("eleventy/filters/word-search.js");
            const W = S.wordSearchCore();
            out({ COLUMNS: S.COLUMNS, THEMES: S.THEMES, LEVELS: S.LEVELS, LIMITS: S.LIMITS, coreThemes: W.THEMES,
                  coreMin: W.MIN_LEN, coreMax: W.MAX_LEN,
                  letters: input.words.map((w) => [S.gridLetters(w, "en"), S.gridLetters(w, "es")]),
                  themes: input.i18n.map((j) => S.themeNamesOf(j)) });
        """, data={"words": words, "i18n": i18n})
        self.assertEqual({k: res[k] for k in ("COLUMNS", "THEMES", "LEVELS", "LIMITS")},
                         {"COLUMNS": COLUMNS, "THEMES": THEMES, "LEVELS": LEVELS, "LIMITS": LIMITS})
        self.assertEqual(res["coreThemes"], THEMES, "word-search-core.js THEMES: the same list, in the same order")
        self.assertEqual((res["coreMin"], res["coreMax"]), tuple(LIMITS["letters"]))
        self.assertEqual(res["letters"], [[letters(w, "en"), letters(w, "es")] for w in words])
        self.assertEqual(res["letters"][0], ["LAVINA", "LAVIÑA"])
        self.assertEqual(res["letters"][4], ["NO", "ÑO"], "n + a combining tilde is Ñ in Spanish")
        self.assertEqual(res["themes"], [theme_names_of(j) for j in i18n])


if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        sys.exit(_main(sys.argv[1:]))
    unittest.main()
