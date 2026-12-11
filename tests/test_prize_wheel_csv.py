"""The Prize Wheel's ready-made prizes (content/games/prize-wheel.csv → the Prize Wheel under Committee › Games,
/games/prize-wheel/ and /es/games/prize-wheel/: the prizes a new wheel starts with, and the choices beside "Your own
words…"): every row stays complete, correct and in line with AA's principles.

This file is the CHECKER the committee's Code check runs, and the Python twin of the build's own checker
(eleventy/filters/prize-wheel.js checkWheelCsv, which leaves a row with a mistake out of the wheel): the same rules, the
same problem lines, the same items — the tests hold the two together. The rules (aagrapevine-ops/r40/SPEC.md §8; the
owner's guide is content/games/README.md, "Prize Wheel"):

  * the file: UTF-8 (a BOM is fine), commas, the first row the header; RFC 4180 quotes — read by the booth's reader
    (booth.js parseCsv, here test_booth_csv.parse_csv); a cell that opens a quote and never closes it is named;
  * the header: column names in any order and capitalization, unknown columns ignored, a known one twice named (the
    first one is used); `id`, `en` and `es` needed;
  * each row (a blank row and a row whose id starts with "#" are skipped; a row switched off with on = no is checked
    all the same; every cell read as one line: NFC, each run of white space one space): more cells than the header
    named (a comma outside quotes); a unique id (a-z, 0-9, dashes, 48 characters at most); on and default (yes / no
    and the spreadsheet's spellings); the prize's words in English and Spanish (a blank one = not offered in that
    language; at least one), 28 characters at most each (as a person counts them) — what a segment of an 8-prize
    wheel holds at 9 pt; no refused word — the booth's (test_booth_csv.refused_in: PDF, donations, sales and urgency
    words …) and the wheel's own: nothing that costs the visitor money (a price, dollars, cash, buying, paying, a gift
    card, tickets — nothing is sold at our table: AA's Seventh Tradition), no hugs, first names only; two rows that are
    on never with the same words in a language (capitals ignored; the first one keeps them, rows with other mistakes
    take no part).

The items are the build's: { id, en, es, default } — a language the row is not offered in is "".

  * Real — the real content/games/prize-wheel.csv (the committee's prizes): no problem at all, the first header the
    shipped one, at least 13 prizes, every one in both languages, 8 or more marked default (a new 8-prize wheel is all
    ready-made prizes), the owner's list of SPEC §8 among them — and every prize fits a segment of a wheel of 2, 4 or 8
    on the smallest wheel the site draws (9 px on a 320 px phone at 150 % text: the wheel 272 px wide, measured) and on
    paper (9 pt), through the wheel's own fitting (prize-wheel-core.js fitLabel, in Node): no red line under a
    ready-made prize on any phone the site is made for.
    A CONTENT test (scripts/ops/gate_tests.py): the Code check runs it, Website update leaves it out;
  * Fixtures — tests/fixtures/prize_wheel_csv/*.csv, one kind of mistake each, named line by line (good.csv has none:
    it is the pool tests/test_r40_prize_wheel.py builds its pages from);
  * Rules — the shape of an item, the spellings of yes and no, what a refused word catches and what it leaves;
  * Twin — the build's JavaScript checker gives the same lines, items and rows for every fixture, the inline cases and
    the real file, a Spanish line for every problem, and the same constants (through tests/nodejs.py; skipped without
    Node.js or node_modules).

    .venv\\Scripts\\python.exe tests\\test_prize_wheel_csv.py content\\games\\prize-wheel.csv     (one file: its problems)
    python -m unittest tests.test_prize_wheel_csv -v
"""
from __future__ import annotations

import re
import sys
import unicodedata
import unittest
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402
# the booth's reader and refused words — what prize-wheel.js imports from booth.js (parseCsv, refusedIn), each held to
# booth.js by test_booth_csv's own Twin
from test_booth_csv import parse_csv, read_csv_file, refused_in  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CSV_FILE = ROOT / "content" / "games" / "prize-wheel.csv"
FIXTURES = ROOT / "tests" / "fixtures" / "prize_wheel_csv"

# ----------------------------------------------------------------------------------------- prize-wheel.js's constants
COLUMNS = ["id", "on", "default", "en", "es", "notes"]
NEEDED = ["id", "en", "es"]
LIMITS = {"id": 48, "label": 28}
LANGS = ["en", "es"]
LANG_NAME = {"en": "English", "es": "Spanish"}
ON_YES = ["yes", "y", "true", "1", "si", "sí"]
ON_NO = ["no", "n", "false", "0"]
# the prizes the owner asked for (SPEC §8), by their English words
SPEC_PRIZES = ["Blind date with a Grapevine", "Candy", "Grapevine magazine", "La Viña magazine", "Bookmark", "Sticker",
               "Spin again", "Pen", "Daily Quote card", "Tell us your favorite story", "Name a Grapevine book", "Try again",
               "High five"]

# White space, spelled out (booth.js WS_CHARS): Python's \s and JavaScript's \s disagree on a few characters.
WS_CHARS = " \\t\\n\\r\\f\\v\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff"
WS = f"[{WS_CHARS}]"
TRIM = re.compile(rf"\A{WS}+|{WS}+\Z")
SPACES = re.compile(rf"{WS}+")
ID = re.compile(r"\A[a-z0-9]+(?:-[a-z0-9]+)*\Z")

# ------------------------------------------------------------------------------- the words a prize never says
# (prize-wheel.js WHEEL_REFUSED — its W, [\p{L}\p{N}_], is Python's \w)
MONEY_WHY = "a prize never costs the visitor anything: nothing is sold at our table (AA's Seventh Tradition)"
HUG_WHY = "no hugs: a high five, only with the person's OK, is the most"
NAMES_WHY = "first names only, never a last name: anonymity"
WHEEL_REFUSED: list[tuple[re.Pattern, str]] = [
    (re.compile(rf"\$|(?<!\w)(?:dollars?|d[oó]lar(?:es)?|cash|money|dinero|efectivo|cents?|centavos?|pay|paid|pays|pagar|pago|"
                rf"pagas?|pague|buy|buys|bought|purchase|compra|comprar|compras|price|prices|precios?|gift{WS}+cards?|"
                rf"tarjetas?{WS}+de{WS}+regalo|raffle{WS}+tickets?|tickets?|boletos?)(?!\w)", re.I), MONEY_WHY),
    (re.compile(r"(?<!\w)(?:hugs?|hugging|abrazos?|abrazar|abr[aá]zame|abr[aá]zal[oa])(?!\w)", re.I), HUG_WHY),
    (re.compile(rf"(?<!\w)(?:(?:last|full|family){WS}*names?|surnames?|apellidos?|nombres?{WS}+completos?)(?!\w)", re.I),
     NAMES_WHY),
]


def wheel_refused_in(text: str) -> list[tuple[str, str]]:
    """Every refused word in a prize → [(word as written, why)]: the booth's, then the wheel's own."""
    out = list(refused_in(text))
    for rx, why in WHEEL_REFUSED:
        m = rx.search(text)
        if m:
            out.append((m[0], why))
    return out


def one_line(v) -> str:
    """A cell as the checks read it: NFC, every run of white space one space, nothing around it."""
    return TRIM.sub("", SPACES.sub(" ", unicodedata.normalize("NFC", "" if v is None else str(v))))


class Checked(NamedTuple):
    items: list[dict]
    problems: list[str]
    rows: int


def check_csv(text: str, file: str = "prize-wheel.csv") -> Checked:
    """The CSV's text → its items and its problem lines ("prize-wheel.csv row 4 (candy): …"), as prize-wheel.js
    checkWheelCsv gives them."""
    items: list[dict] = []
    problems: list[str] = []

    def add(where: str, msg: str) -> None:
        problems.append(f"{where}: {msg}")

    if "\ufffd" in text:
        add(file, "the file is not saved as UTF-8: letters like ñ and é may be wrong (Excel: Save As → CSV UTF-8)")
    rows, unclosed = parse_csv(text)
    if unclosed:
        add(f"{file} row {unclosed}", "a cell starts with a double quote (\") that is never closed: everything after it "
                                      "was read as that one cell")
    header = rows[0] if rows else []
    if not any(one_line(c) for c in header):
        add(file, "the file is empty: the first row must be the header (id,on,default,en,es,notes)")
        return Checked(items, problems, 0)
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
            add(f"{file} header", f"column {k} is in the header twice: the first one is used")
    for need in NEEDED:
        if need not in col:
            add(f"{file} header", f"the header (first row) has no {need} column")
    if any(k not in col for k in NEEDED):
        return Checked(items, problems, len(rows) - 1)

    seen: dict[str, int] = {}
    words: dict[str, dict[str, tuple[int, str]]] = {"en": {}, "es": {}}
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
            add(where, f"the row has {len(cells)} cells but the header has {len(header)}: a comma inside a text needs "
                       "the whole cell in double quotes")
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

        def yes_no(k: str):
            v = one_line(get(k))
            if not v:
                return None
            if v.lower() in ON_YES:
                return True
            if v.lower() in ON_NO:
                return False
            errs.append(f'{k} "{v}": write yes or no')
            return None

        on = yes_no("on")
        on = True if on is None else on
        dflt = yes_no("default")
        dflt = False if dflt is None else dflt
        L = {"en": one_line(get("en")), "es": one_line(get("es"))}
        langs = [lang for lang in LANGS if L[lang]]
        if not langs:
            errs.append("the row has no words in English or Spanish: fill in en, es or both")
        for lang in langs:
            n = len(L[lang])
            if n > LIMITS["label"]:
                errs.append(f"{lang}: {n} characters ({LIMITS['label']} at most: what a segment can hold) — shorten the "
                            f"{LANG_NAME[lang]} words")
            for word, why in wheel_refused_in(L[lang]):
                errs.append(f"{lang}: “{word}” is not used on the Prize Wheel — {why}")
        if not errs and on:
            for lang in langs:
                first = words[lang].get(L[lang].lower())
                if first:
                    errs.append(f"{lang} is the same as in row {first[0]} ({first[1]}): a wheel could show the same prize twice")
            if not errs:
                for lang in langs:
                    words[lang][L[lang].lower()] = (row_no, rid)
        if errs:
            for e in errs:
                add(where, e)
            continue
        if not on:
            continue
        items.append({"id": rid, "en": L["en"], "es": L["es"], "default": dflt})
    return Checked(items, problems, len(rows) - 1)


def check_file(path: Path) -> Checked:
    return check_csv(read_csv_file(path), file=path.name)


# ----------------------------------------------------------------------------------------------------------------
# What each fixture must give, line by line (tests/fixtures/prize_wheel_csv/*.csv — one kind of mistake per file)
# ----------------------------------------------------------------------------------------------------------------
EXPECTED: dict[str, list[str]] = {
    "good.csv": [],
    "comments.csv": [],
    "empty.csv": ["empty.csv: the file is empty: the first row must be the header (id,on,default,en,es,notes)"],
    "header.csv": [
        "header.csv header: column en is in the header twice: the first one is used",
        "header.csv header: the header (first row) has no es column",
    ],
    "ids.csv": [
        "ids.csv row 2: id is empty",
        'ids.csv row 3 (Candy Bar): id "Candy Bar": use only a–z, 0–9 and dashes (no spaces or capitals), at most 48 characters',
        'ids.csv row 4 (candy-): id "candy-": use only a–z, 0–9 and dashes (no spaces or capitals), at most 48 characters',
        'ids.csv row 6 (sticker): id "sticker" is already used in row 5',
        "ids.csv row 7 (abcdefghijklmnopqrstuvwxyz-abcdefghijklmnopqrstu): id "
        '"abcdefghijklmnopqrstuvwxyz-abcdefghijklmnopqrstuvwxyz": use only a–z, 0–9 and dashes (no spaces or capitals), at '
        "most 48 characters",
    ],
    "yesno.csv": [
        'yesno.csv row 2 (candy): on "maybe": write yes or no',
        'yesno.csv row 3 (sticker): default "sometimes": write yes or no',
    ],
    "lengths.csv": [
        "lengths.csv row 2 (long-en): en: 31 characters (28 at most: what a segment can hold) — shorten the English words",
        "lengths.csv row 3 (long-es): es: 31 characters (28 at most: what a segment can hold) — shorten the Spanish words",
        "lengths.csv row 5 (nothing): the row has no words in English or Spanish: fill in en, es or both",
    ],
    "refused.csv": [
        f"refused.csv row 2 (money): en: “$” is not used on the Prize Wheel — {MONEY_WHY}",
        f"refused.csv row 2 (money): es: “Tarjeta de regalo” is not used on the Prize Wheel — {MONEY_WHY}",
        f"refused.csv row 3 (cash): en: “Cash” is not used on the Prize Wheel — {MONEY_WHY}",
        f"refused.csv row 3 (cash): es: “Efectivo” is not used on the Prize Wheel — {MONEY_WHY}",
        f"refused.csv row 4 (buy): en: “Buy” is not used on the Prize Wheel — {MONEY_WHY}",
        f"refused.csv row 4 (buy): es: “Compra” is not used on the Prize Wheel — {MONEY_WHY}",
        f"refused.csv row 5 (ticket): en: “Raffle ticket” is not used on the Prize Wheel — {MONEY_WHY}",
        f"refused.csv row 5 (ticket): es: “Boleto” is not used on the Prize Wheel — {MONEY_WHY}",
        f"refused.csv row 6 (hug): en: “hug” is not used on the Prize Wheel — {HUG_WHY}",
        f"refused.csv row 6 (hug): es: “abrazo” is not used on the Prize Wheel — {HUG_WHY}",
        f"refused.csv row 7 (names): en: “last name” is not used on the Prize Wheel — {NAMES_WHY}",
        f"refused.csv row 7 (names): es: “apellido” is not used on the Prize Wheel — {NAMES_WHY}",
        "refused.csv row 8 (donate): en: “Donate” is not used on the Prize Wheel — Grapevine and La Viña take no "
        "donations (say “Carry the Message gift”)",
        "refused.csv row 8 (donate): es: “Donativo” is not used on the Prize Wheel — Grapevine and La Viña take no "
        "donations (say “Carry the Message gift”)",
        "refused.csv row 9 (pdf): en: “PDF” is not used on the Prize Wheel — say “document” instead",
        "refused.csv row 9 (pdf): es: “PDF” is not used on the Prize Wheel — say “document” instead",
    ],
    "duplicates.csv": [
        "duplicates.csv row 3 (candy-2): en is the same as in row 2 (candy): a wheel could show the same prize twice",
        "duplicates.csv row 4 (sweets): es is the same as in row 2 (candy): a wheel could show the same prize twice",
        "duplicates.csv row 6 (bad-candy): en is the same as in row 2 (candy): a wheel could show the same prize twice",
        "duplicates.csv row 6 (bad-candy): es is the same as in row 2 (candy): a wheel could show the same prize twice",
    ],
    "cells.csv": [
        "cells.csv row 4: a cell starts with a double quote (\") that is never closed: everything after it was read as "
        "that one cell",
        "cells.csv row 3 (sticker): the row has 7 cells but the header has 6: a comma inside a text needs the whole cell "
        "in double quotes",
        "cells.csv row 4 (pen): en: 48 characters (28 at most: what a segment can hold) — shorten the English words",
    ],
    "notutf8.csv": [
        "notutf8.csv: the file is not saved as UTF-8: letters like ñ and é may be wrong (Excel: Save As → CSV UTF-8)",
    ],
}
# a few rules, as CSV text (the Twin runs them through the build's checker too)
INLINE = {
    "crlf.csv": "id,en,es\r\ncandy,Candy,Dulces\r\nsticker,\"Sticker,\r\nround\",Calcomanía\r\n",
    "order.csv": "NOTES,es,Default,En,ID,On\nhi,Dulces,yes,Candy,candy,\n,Separador,,Bookmark,bookmark,no\n",
    "spellings.csv": "id,on,default,en,es\na,Sí,TRUE,A,A\nb,1,0,B,B\nc,y,n,C,C\nd,FALSE,yes,D,D\n",
    "emoji.csv": "id,en,es\nsmile,Candy 🍬 and a smile 🙂,Dulces 🍬\n",
}


class Fixtures(unittest.TestCase):
    def test_every_fixture_is_listed(self):
        self.assertEqual(sorted(p.name for p in FIXTURES.glob("*.csv")), sorted(EXPECTED))

    def test_each_fixture_line_by_line(self):
        for name, lines in EXPECTED.items():
            with self.subTest(file=name):
                self.assertEqual(check_file(FIXTURES / name).problems, lines)

    def test_what_the_good_rows_become(self):
        good = check_file(FIXTURES / "good.csv")
        self.assertEqual(good.rows, 10)
        items = {i["id"]: i for i in good.items}
        self.assertEqual(list(items), ["blind-date", "candy", "bookmark", "sticker", "markup", "only-en", "only-es",
                                       "spin-again", "try-again"], "file order; the row switched off is not offered")
        self.assertEqual(items["blind-date"], {"id": "blind-date", "en": "Blind date with a Grapevine",
                                               "es": "Cita a ciegas con La Viña", "default": True})
        self.assertEqual((items["only-en"]["es"], items["only-es"]["en"]), ("", ""))
        # (the markup row: its words as written — the page must print them as words, never as markup)
        self.assertEqual((items["markup"]["en"], items["markup"]["es"]), ("<b>Pen</b> & 'q'", "</script><i>x</i>"))
        self.assertEqual([i for i, v in items.items() if v["default"]], ["blind-date", "candy", "bookmark", "sticker",
                                                                         "markup", "spin-again"])

    def test_comments_blank_rows_a_bom_and_quotes(self):
        c = check_file(FIXTURES / "comments.csv")
        self.assertEqual([i["id"] for i in c.items], ["candy"])
        self.assertEqual(c.rows, 5)


class Rules(unittest.TestCase):
    def test_the_item_shape_and_the_spellings(self):
        c = check_csv(INLINE["spellings.csv"], "spellings.csv")
        self.assertEqual(c.problems, [])
        self.assertEqual([(i["id"], i["default"]) for i in c.items], [("a", True), ("b", False), ("c", False)],
                         "on: Sí, 1, y are yes; FALSE is no (row d off)")
        self.assertEqual(list(c.items[0]), ["id", "en", "es", "default"])

    def test_columns_in_any_order_and_capitalization(self):
        c = check_csv(INLINE["order.csv"], "order.csv")
        self.assertEqual(c.problems, [])
        self.assertEqual(c.items, [{"id": "candy", "en": "Candy", "es": "Dulces", "default": True}])

    def test_a_line_break_in_quotes_is_one_space(self):
        c = check_csv(INLINE["crlf.csv"], "crlf.csv")
        self.assertEqual(c.problems, [])
        self.assertEqual(c.items[1]["en"], "Sticker, round")

    def test_the_lengths_count_like_a_person(self):
        c = check_file(FIXTURES / "lengths.csv")
        exact = {i["id"]: i for i in c.items}["exact"]
        self.assertEqual((len(exact["en"]), len(exact["es"])), (28, 28))
        self.assertEqual({i["id"]: i for i in c.items}["spaces"], {"id": "spaces", "en": "Candy bar", "es": "", "default": False})
        emoji = check_csv(INLINE["emoji.csv"], "emoji.csv")
        self.assertEqual(emoji.problems, [], "an emoji is one character")

    def test_a_dollar_sign_is_money(self):
        self.assertEqual([w for w, _ in wheel_refused_in("<b>Pen</b> & 'q' $&")], ["$"])
        self.assertEqual([w for w, _ in wheel_refused_in("US$5 candy")], ["$"])

    def test_the_refused_words_catch_words_not_parts(self):
        fine = check_file(FIXTURES / "refused.csv")
        self.assertIn("fine", [i["id"] for i in fine.items], "Hugo, Paypal-free: no refused word in them")
        for ok in ("High five", "¡Choca esos cinco!", "Name a Grapevine book", "Tell us your favorite story", "Daily Quote card",
                   "Bookmark", "Payday candy", "Thugs"):
            with self.subTest(words=ok):
                self.assertEqual(wheel_refused_in(ok), [])
        for bad in ("A hug", "Abrázame", "$1", "1 dólar", "Gift card", "Tarjetas de regalo", "Full name", "Nombre completo",
                    "Pay it forward", "Buy one"):
            with self.subTest(words=bad):
                self.assertTrue(wheel_refused_in(bad))


class Twin(unittest.TestCase):
    def test_the_same_lines_and_items(self):
        cases = [{"name": f.name, "text": read_csv_file(f)} for f in sorted(FIXTURES.glob("*.csv"))]
        cases += [{"name": n, "text": t} for n, t in INLINE.items()]
        cases.append({"name": CSV_FILE.name, "text": read_csv_file(CSV_FILE)})
        res = run_js(self, """
            const P = await imp("eleventy/filters/prize-wheel.js");
            out({ consts: { columns: P.COLUMNS, limits: P.LIMITS }, cases: input.cases.map((c) => {
              const r = P.checkWheelCsv(c.text, { file: c.name });
              return { items: r.items, rows: r.rows, lines: r.problems.map((p) => `${p.where}: ${p.en}`), es: r.problems.map((p) => p.es) };
            }) });
        """, data={"cases": cases})
        self.assertEqual(res["consts"], {"columns": COLUMNS, "limits": LIMITS})
        for c, js in zip(cases, res["cases"]):
            with self.subTest(file=c["name"]):
                py = check_csv(c["text"], file=c["name"])
                self.assertEqual(js["lines"], py.problems)
                self.assertEqual(js["items"], py.items)
                self.assertEqual([list(i) for i in js["items"]], [list(i) for i in py.items], "the keys in the same order")
                self.assertEqual(js["rows"], py.rows)
                for en_line, es in zip(js["lines"], js["es"]):
                    self.assertTrue(es.strip(), en_line)
                    self.assertNotEqual(es, en_line.split(": ", 1)[1], "the Spanish line is a translation")

    def test_the_loader_and_its_log(self):
        res = run_js(self, """
            const P = await imp("eleventy/filters/prize-wheel.js");
            const warned = []; const warn = console.warn; console.warn = (...a) => warned.push(a.join(" "));
            try {
              const ok = P.loadWheel({ csv: input.good });
              const gone = P.loadWheel({ csv: "content/games/no-such-file.csv" });
              P.logWheelProblems(P.loadWheel({ csv: input.bad }).problems);
              P.logWheelProblems([]);
              out({ ok: { found: ok.found, rows: ok.rows, n: ok.items.length, defaults: ok.defaults, problems: ok.problems.length },
                    gone: { found: gone.found, items: gone.items, problems: gone.problems.map((p) => p.where) }, warned });
            } finally { console.warn = warn; }
        """, data={"good": str(FIXTURES / "good.csv"), "bad": str(FIXTURES / "refused.csv")})
        self.assertEqual(res["ok"], {"found": True, "rows": 10, "n": 9, "defaults": ["blind-date", "candy", "bookmark", "sticker",
                                                                                     "markup", "spin-again"], "problems": 0})
        self.assertEqual(res["gone"], {"found": False, "items": [], "problems": ["no-such-file.csv"]})
        self.assertEqual(len(res["warned"]), 1, "one log entry for a file with problems, none without")
        self.assertTrue(res["warned"][0].startswith("[prize-wheel] 16 problem(s) — left out:"), res["warned"][0])


class Real(unittest.TestCase):
    """The committee's file (CONTENT_TESTS: the gate leaves it to the Code check)."""

    @classmethod
    def setUpClass(cls):
        cls.text = read_csv_file(CSV_FILE)
        cls.checked = check_csv(cls.text, CSV_FILE.name)

    def test_no_problem_at_all(self):
        self.assertEqual(self.checked.problems, [])

    def test_utf8_with_the_header_first(self):
        self.assertNotIn("\ufffd", self.text)
        self.assertEqual(self.text.lstrip("\ufeff").splitlines()[0].strip(), ",".join(COLUMNS))

    def test_prizes_in_both_languages(self):
        items = self.checked.items
        self.assertGreaterEqual(len(items), 13)
        for it in items:
            with self.subTest(id=it["id"]):
                self.assertTrue(it["en"] and it["es"], "both languages: the wheel's language is chosen apart from the page's")
                self.assertNotRegex(it["es"], r"(?i)grapevine y la vi[ñn]a", "La Viña first in Spanish")

    def test_a_new_wheel_is_all_ready_made_prizes(self):
        defaults = [i for i in self.checked.items if i["default"]]
        self.assertGreaterEqual(len(defaults), 8, "a new 8-prize wheel is all ready-made prizes")
        self.assertEqual((defaults[0]["en"], defaults[0]["es"]), ("Blind date with a Grapevine", "Cita a ciegas con La Viña"),
                         "the owner's own idea first: on a wheel of 2, 4 or 8")
        # SPEC §8's list is offered (by its words: the committee may give a prize another id)
        words = {i["en"].lower() for i in self.checked.items}
        for want in SPEC_PRIZES:
            self.assertIn(want.lower(), words, "SPEC §8's list")

    def test_every_prize_fits_a_segment(self):
        labels = [w for i in self.checked.items for w in (i["en"], i["es"]) if w]
        res = run_js(self, """
            import vm from "node:vm";
            const ctx = vm.createContext({ console });
            vm.runInContext(fs.readFileSync("src/assets/js/games-core.js", "utf8"), ctx);
            vm.runInContext(fs.readFileSync("src/assets/js/prize-wheel-core.js", "utf8"), ctx);
            const W = ctx.GVWheel;
            // 9 px on the smallest wheel the site draws — a 320 px phone at 150 % text draws it 272 px wide (measured in
            // Chrome, round 40; 270 here) — and 9 pt on the smallest printed wheel (A4 landscape)
            const s = W.normalize({ n: 8, paper: "a4", orient: "landscape" }, {});
            const page = W.plan(s, ["x"]).pages[0];
            const floors = { phone: W.MIN_PX * W.UNITS / 270, paper: page.minFont };
            // (on a wheel of 2, 4 or 8: a segment's room is not only narrower with more of them — its words may also be
            // bigger with fewer, GEOMETRY.maxFont — so each count is checked)
            out(input.labels.flatMap((t) => [2, 4, 8].flatMap((n) => Object.entries(floors).map(([k, f]) => ({ t, n, k, fits: W.fitLabel(t, { n, minFont: f }).fits })))));
        """, data={"labels": labels}, needs_modules=False)
        self.assertEqual(len(res), len(labels) * 3 * 2)
        self.assertEqual([f"{r['t']} (n={r['n']}, {r['k']})" for r in res if not r["fits"]], [])


def _main(paths: list[str]) -> int:
    bad = 0
    for p in paths:
        c = check_file(Path(p))
        for line in c.problems:
            print(line)
        bad += len(c.problems)
        print(f"{p}: {len(c.items)} prize(s), {len(c.problems)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].lower().endswith(".csv"):
        sys.exit(_main(sys.argv[1:]))
    unittest.main()
