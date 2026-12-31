"""The Tracker page (/tracker/, the service expense tracker): src/pages/tracker.njk, src/assets/js/expenses.js,
src/_i18n/expenses.json, config/expenses.yml (src/_data/expenses.js). The tracker's logic has its own
tests (tests/test_expenses_core.py).

  * Strings — every expenses.* text in English AND Spanish, with the same {placeholders} in both; every
              key the page and the app use exists (literal keys, the keys built from a list — types,
              statuses, templates … — and every message key expenses-core.js can return); the words
              the core's claimText and claimLines ask for (claim.*, sub_kind.*, sub_product.*).
  * Config  — config/expenses.yml: unique ids, known types / templates / colours / funder kinds, both
              labels, icons in the picker list, the default rate and funder; src/_data/expenses.js
              builds it under I18N_STRICT=1 (Node.js).
  * Page    — the front matter (the core loads first), no x-html, every icon the app draws by name is
              drawn at build time (#xp-icons), the sheets fit their box (their tables fold by the
              sheet's own width; a report table's box is a Tab stop only while it scrolls), the page is
              in the service worker's "Save key pages" list (sw.11ty.js rendered with Node.js), its
              stylesheet (/assets/css/expenses.css) is linked by the page alone, the menu and the GVR corner
              link to it.
  * ReportSheet — (round 65) the printed service report: the order of its parts and what each box leaves out, its
              graphs' values in words (the marks hidden from screen readers), no word that speaks to the visitor on
              a sheet somebody else reads, the page foot's words, print sizes, nothing from another place.

    python -m unittest tests.test_expenses_page -v        (or: python -m unittest discover -s tests)
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

import yaml
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nodejs import run_js  # noqa: E402

STRINGS = ROOT / "src" / "_i18n" / "expenses.json"
PAGE = ROOT / "src" / "pages" / "tracker.njk"
APP = ROOT / "src" / "assets" / "js" / "expenses.js"
CORE = ROOT / "src" / "assets" / "js" / "expenses-core.js"
CONFIG = ROOT / "config" / "expenses.yml"
PLACEHOLDER = re.compile(r"\{(\w+)\}")

TYPES = ["expense", "mileage", "received", "giveaway", "stock"]
TEMPLATES = ["general", "books", "subscription", "lodging", "meal", "printing", "travel", "mileage", "received", "giveaway", "stock"]
FUNDER_KINDS = ["self", "area", "district", "group", "committee", "person", "other"]
TONES = ["gv", "lv", "grape", "vine", "rose", "teal", "gold", "slate"]
# the first part of every short key the app uses ("toast.saved" → expenses.toast.saved)
PREFIXES = ("aside", "ask", "bulk", "claim", "cf_type", "data", "device", "err", "f", "field", "form", "format", "give", "icon",
            "imp", "kind", "list", "period", "privacy", "prof", "receipt", "rep", "repaid", "req", "role", "set", "sort", "status",
            "sub", "sub_kind", "sub_kind_hint", "sub_product", "subs", "sum", "tab", "time", "toast", "tone", "tpl", "type", "type_add",
            "type_hint", "warn")


def strings() -> dict:
    return json.loads(STRINGS.read_text(encoding="utf-8"))


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def config() -> dict:
    return yaml.safe_load(read(CONFIG)) or {}


class Strings(unittest.TestCase):
    def setUp(self):
        self.s = strings()

    def test_both_languages_same_placeholders(self):
        for key, v in self.s.items():
            self.assertTrue(key.startswith("expenses."), key)
            for lang in ("en", "es"):
                self.assertIsInstance(v.get(lang), str, f"{key} [{lang}]")
                self.assertTrue(v[lang].strip(), f"{key} [{lang}] is empty")
            self.assertEqual(sorted(PLACEHOLDER.findall(v["en"])), sorted(PLACEHOLDER.findall(v["es"])), f"{key}: placeholders differ")

    def test_wording_rules(self):
        for key, v in self.s.items():
            for lang in ("en", "es"):
                text = v[lang].lower()
                self.assertNotRegex(text, r"\bjob\b|\btrabajo\b", f"{key} [{lang}]: a service position, never a job")
                self.assertNotIn("pdf", text, f"{key} [{lang}]: say documents")
                self.assertNotRegex(text, r"crawl|scrap|\bbot\b|robot", f"{key} [{lang}]")
        self.assertEqual(self.s["expenses.data.erase_word"]["en"], "ERASE")
        self.assertEqual(self.s["expenses.data.erase_word"]["es"], "BORRAR")

    def test_literal_keys_exist(self):
        page, app = read(PAGE), read(APP)
        used = set(re.findall(r"""["'](expenses\.[a-z0-9_.]+)["']\s*\|\s*t\(""", page))
        for src in (page, app):
            # t('x') / t("x"), plural(n, 'a', 'b') and every quoted "prefix.key" (ternaries: t(a ? "x.y" : "x.z"))
            used |= {"expenses." + k for k in re.findall(r"""\bt\(\s*["']([a-z0-9_]+\.[a-z0-9_.]+)["']""", src)}
            for a, b in re.findall(r"""plural\([^,]+,\s*["']([a-z0-9_.]+)["']\s*,\s*["']([a-z0-9_.]+)["']""", src):
                used |= {"expenses." + a, "expenses." + b}
        # the app's own quoted "prefix.key" strings (ternaries: t(a ? "x.y" : "x.z")); not the page's, where
        # "form.date" / "f.q" are Alpine expressions
        for k in re.findall(r"""["']([a-z_]+\.[a-z0-9_]+)["']""", app):
            if k.split(".")[0] in PREFIXES and not k.endswith("_"):
                used.add("expenses." + k)
        used = {k for k in used if not k.endswith(".") and not k.endswith("_")}
        self.assertGreater(len(used), 300)
        missing = sorted(k for k in used if k not in self.s)
        self.assertEqual(missing, [], "keys used but missing from src/_i18n/expenses.json")
        # the page's other strings (shared keys) exist too
        common = json.loads((ROOT / "src" / "_i18n" / "common.json").read_text(encoding="utf-8"))
        for k in set(re.findall(r"""["']((?:common|nav)\.[a-z0-9_.]+)["']\s*\|\s*t""", page)) | {"nav.expenses", "nav.expenses_desc"}:
            self.assertIn(k, common, k)

    def test_keys_built_from_lists_exist(self):
        # (the tones the page draws, areas/expenses.css; the settings' own tones and icons: the next test)
        need = []
        for t in TYPES:
            need += [f"type.{t}", f"type_add.{t}", f"type_hint.{t}", f"field.description_{t}", f"form.description_ph_{t}",
                     f"form.title_add_{t}", f"form.title_edit_{t}"]
        need += [f"status.{s}" for s in ["none", "to_request", "submitted", "paid", "denied"]]
        need += [f"period.{p}" for p in ["this_month", "last_month", "this_year", "last_year", "panel", "all", "custom"]]
        need += [f"sort.{s}" for s in ["date_desc", "date_asc", "amount_desc", "amount_asc", "category", "updated"]]
        need += [f"format.{f}" for f in ["gv", "lv", "other", "none"]]
        need += [f"receipt.{r}" for r in ["none", "paper", "photo", "file"]] + [f"req.receipt_{r}" for r in ["none", "paper", "photo", "file"]]
        need += [f"sub_product.{p}" for p in ["gv_print", "gv_online", "gv_complete", "lv_print", "lv_online", "lv_complete", "other"]]
        need += [f"sub_kind.{k}" for k in ["gift", "helped", "group", "self"]] + [f"sub_kind_hint.{k}" for k in ["gift", "helped", "group", "self"]]
        need += [f"repaid.{r}" for r in ["owed", "repaid", "forgiven"]]
        need += [f"kind.{k}" for k in FUNDER_KINDS] + [f"tpl.{t}" for t in TEMPLATES]
        need += [f"cf_type.{c}" for c in ["text", "number", "date", "yesno", "choice"]]
        need += [f"tone.{t}" for t in TONES]
        need += [f"tab.{v}" for v in ["entries", "summary", "giveaways", "requests", "settings"]]
        need += [f"set.{s}" for s in ["data", "profile", "categories", "funders", "methods", "activities", "mileage", "budgets", "fields", "reminders"]]
        # a settings tab with a shorter word of its own (setTabs `tab`), and the dialog's name for a trip with no miles
        need += ["set." + t for t in re.findall(r'\btab: "([a-z_]+)"', read(PAGE))] + ["form.title_add_ride", "form.title_edit_ride"]
        # a subscription's statuses (GVX.subscriptions) and the roles the trip form suggests (expenses.js ROLES)
        need += [f"subs.st_{s}" for s in ["ending", "ended", "active", "renewed", "no_end"]]
        roles = re.search(r"var ROLES = \[([^\]]+)\]", read(APP))
        self.assertTrue(roles, "expenses.js lists the roles")
        need += ["role." + r for r in re.findall(r'"([a-z_]+)"', roles.group(1))]
        need += [f"set.{k}{h}" for k in ["renewal_days", "backup_reminder_days"] for h in ("", "_hint")]
        need += [f"prof.{p}{h}" for p in ["name", "position", "district", "email"] for h in ("", "_hint")]
        need += [f"privacy.p{i}{h}" for i in range(1, 5) for h in ("", "_t")]
        need += [f"imp.map_{m}" for m in ["date", "description", "amount", "category", "miles", "notes"]]
        need += [f"field.quantity_{t}" for t in ["books", "printing", "giveaway", "stock"]]
        missing = sorted(k for k in need if "expenses." + k not in self.s)
        self.assertEqual(missing, [])

    def test_the_settings_tones_and_icons_have_their_words(self):
        # config/expenses.yml as the committee keeps it (an icon added to the picker's set needs its words in
        # src/_i18n/expenses.json) — left to the Code check (scripts/ops/gate_tests.py CONTENT_TESTS)
        cfg = config()
        need = [f"tone.{t}" for t in cfg.get("tones", TONES)] + ["icon." + i.replace("-", "_") for i in cfg.get("icons", [])]
        self.assertGreater(len(need), 20)
        self.assertEqual(sorted(k for k in need if "expenses." + k not in self.s), [])

    def test_every_core_message_exists(self):
        if not CORE.exists():
            self.skipTest("expenses-core.js is not there yet")
        core = read(CORE)
        keys = set(re.findall(r'"(expenses\.(?:err|warn)\.[a-z0-9_]+)"', core))
        self.assertTrue(keys, "the core returns message keys")
        missing = sorted(k for k in keys if k not in self.s)
        self.assertEqual(missing, [], "message keys the core can return")
        # the words claimText / claimLines ask for by name
        words = {w for w in re.findall(r'word\(strings,\s*"([a-z_.]+)"', core) if not w.endswith(".")}
        self.assertTrue(words)
        self.assertEqual(sorted(w for w in words if "expenses." + w not in self.s), [])
        # …and the ones claimLines builds ("sub_kind." + e.sub_kind, "sub_product." + …) are covered above


class Config(unittest.TestCase):
    def setUp(self):
        self.c = config()

    def pairs_ok(self, v, where):
        self.assertIsInstance(v, dict, where)
        for lang in ("en", "es"):
            self.assertTrue(str(v.get(lang, "")).strip(), f"{where}: missing {lang}")

    def test_lists(self):
        c = self.c
        icons = c.get("icons", [])
        self.assertEqual(len(icons), len(set(icons)))
        for key in ("categories", "funders", "methods", "rates", "activities"):
            ids = [str(x["id"]) for x in c[key]]
            self.assertEqual(len(ids), len(set(ids)), f"{key}: duplicate id")
            for i in ids:
                self.assertRegex(i, r"^[a-z0-9_]+$")
        for cat in c["categories"]:
            where = f"category {cat['id']}"
            self.assertIn(cat["type"], TYPES, where)
            self.assertIn(cat["template"], TEMPLATES, where)
            self.assertIn(cat["color"], c.get("tones", TONES), where)
            self.assertIn(cat["icon"], icons, where)
            self.pairs_ok(cat["label"], where)
        for t in TYPES:
            self.assertTrue(any(cat["type"] == t for cat in c["categories"]), f"no category for {t}")
        funders = {f["id"]: f for f in c["funders"]}
        self.assertEqual(funders["me"]["kind"], "self")
        for f in c["funders"]:
            self.assertIn(f["kind"], FUNDER_KINDS)
            self.pairs_ok(f["name"], f"funder {f['id']}")
        for m in c["methods"]:
            self.pairs_ok(m["name"], f"method {m['id']}")
        # the service activities: the report's sections, in the order a GVR's report sets out its trips
        for a in c["activities"]:
            self.pairs_ok(a["name"], f"activity {a['id']}")
        self.assertEqual([a["id"] for a in c["activities"]][:4], ["assembly", "district", "table", "workshop"])
        self.assertIn("other", [a["id"] for a in c["activities"]])
        self.assertIn("direct", [m["id"] for m in c["methods"]])
        for r in c["rates"]:
            self.pairs_ok(r["name"], f"rate {r['id']}")
            self.assertRegex(str(r.get("rate", "")), r"^(\d{1,2}(\.\d{1,3})?)?$")
        self.assertIn(c["default_rate"], [r["id"] for r in c["rates"]])
        self.assertIn(c["defaults"]["funder"], funders)
        self.assertIn(c["defaults"]["method"], [m["id"] for m in c["methods"]])
        for cat in c["categories"]:
            if "default_funder" in cat:
                self.assertIn(cat["default_funder"], funders)
        for p in c.get("panels", []):
            self.assertRegex(str(p["from"]), r"^\d{4}-\d{2}-\d{2}$")
            self.assertLessEqual(str(p["from"]), str(p["to"]))

    def test_the_spec_categories(self):
        ids = [cat["id"] for cat in self.c["categories"]]
        for i in ["books", "giveaways", "subscriptions", "lodging", "meals", "printing", "registration", "travel", "supplies", "postage",
                  "tech", "contributions", "other", "mileage", "reimbursement", "advance", "repayment", "sales", "received_other", "given", "stock_in"]:
            self.assertIn(i, ids)
        gift = next(cat for cat in self.c["categories"] if cat["id"] == "giveaways")
        self.assertTrue(gift.get("giveaway_default"))
        seventh = next(cat for cat in self.c["categories"] if cat["id"] == "contributions")
        self.assertEqual((seventh.get("default_funder"), seventh.get("default_claim")), ("me", "none"))

    def test_loader_builds_it_strictly(self):
        out = run_js(self, 'const m = await imp("src/_data/expenses.js"); out(m.default());')
        cfg = out["config"]
        self.assertTrue(all(cat["builtin"] and cat["label"]["en"] and cat["label"]["es"] for cat in cfg["categories"]))
        self.assertEqual([cat["order"] for cat in cfg["categories"]], list(range(len(cfg["categories"]))))
        self.assertEqual(cfg["default_rate"], "irs_charity")
        self.assertIn("book-open", out["icons"])
        self.assertEqual(out["ui"]["es"]["data.erase_word"], "BORRAR")
        self.assertNotIn("expenses.eyebrow", out["ui"]["en"])  # the prefix is taken off
        self.assertEqual(out["ui"]["en"]["eyebrow"], "Committee · Service expenses")


class Page(unittest.TestCase):
    def setUp(self):
        self.page, self.app = read(PAGE), read(APP)

    def test_front_matter(self):
        head = self.page.split("---", 2)[1]
        self.assertIn("pageKey: expenses", head)
        self.assertIn("titleKey: nav.expenses", head)
        self.assertIn("descKey: expenses.meta_desc", head)
        # the core first, then the files' helper (.zip, Excel); committee.js runs the committee sub-nav
        self.assertIn('pageScripts: ["/assets/js/expenses-core.js", "/assets/js/expenses-files.js", "/assets/js/expenses.js", "/assets/js/committee.js"]', head)

    def test_no_html_from_data(self):
        self.assertNotIn("x-html", self.page)
        self.assertEqual(len(re.findall(r"\.innerHTML\s*=[^=]", self.app)), 1)  # only x-xp-icon: the build's own icons
        self.assertIn('Alpine.data("xpApp"', self.app)
        self.assertIn('x-data="xpApp(', self.page)
        for i in ("xp-config", "xp-ui", "xp-events"):
            self.assertIn(f'id="{i}"', self.page)
            self.assertIn(f'"{i}"', self.app)

    def test_every_icon_the_app_names_is_drawn(self):
        # x-xp-icon draws an icon by name from #xp-icons (drawn at build time): the config's icons, then
        # the page's own list — a name the app uses that is in neither would show the fallback shape
        drawn = set(config().get("icons", []))
        block = re.search(r'<div id="xp-icons"[^>]*>(.*?)</div>', self.page, re.S)
        self.assertTrue(block)
        for lst in re.findall(r"for n in \[([^\]]+)\]", block.group(1)):
            drawn |= set(re.findall(r'"([a-z0-9-]+)"', lst))
        named = set(re.findall(r'\bicon: "([a-z0-9-]+)"', self.app))
        for m in re.findall(r"var (?:SUB_ICON|TYPE_ICON|STATUS_ICON) = \{([^}]+)\}", self.app):
            named |= set(re.findall(r':\s*"([a-z0-9-]+)"', m))
        self.assertGreater(len(named), 15)
        self.assertEqual(sorted(named - drawn), [])

    def test_the_sheets_fit_their_box(self):
        # The service report's table boxes are Tab stops only while they scroll (x-xp-scroll, ResizeObserver);
        # the sheets fold their tables by their own width (a container, screen only: paper gets every column)
        # and both carry the amount under the words for the narrowest (.xp-amt-line beside .xp-amt-col)
        rep = self.page[self.page.index('id="xp-report-doc"'):]
        rep = rep[:rep.index("</article>")]
        wraps = re.findall(r'<div class="xp-table-wrap"[^>]*>', rep)
        self.assertEqual(len(wraps), 3)                                      # the summary, the money, the miles
        for w in wraps:
            self.assertIn("x-xp-scroll", w)
            self.assertNotIn("tabindex", w)
        self.assertIn('Alpine.directive("xp-scroll"', self.app)
        req = self.page[self.page.index('id="xp-request"'):]
        req = req[:req.index("</article>")]
        self.assertEqual((req.count('class="xp-amt-line"'), req.count('xp-amt-col"')), (2, 4))   # 2 tables: a th and a td each
        css = read(ROOT / "src" / "assets" / "css" / "areas" / "expenses.css")
        self.assertRegex(css, r"@media screen \{\s*\.xp-doc \{ container: xp-doc / inline-size; \}")
        self.assertNotRegex(css, r"@media screen and \(width < (40|64)rem\) \{\s*(:root[^{]*)?\.xp-doc-table")   # no fold by the window

    def test_each_sheet_heads_with_its_own_words(self):
        # Spanish agrees with the sheet's name: the report ("Informe", masculine) heads PRESENTADO POR · PREPARADO
        # PARA · PREPARADO; the request ("Solicitud", feminine) keeps PREPARADA
        s = strings()
        rep = self.page[self.page.index('id="xp-report-doc"'):]
        rep = rep[:rep.index("</header>")]
        req = self.page[self.page.index('id="xp-request"'):]
        req = req[:req.index("</header>")]
        self.assertIn('{{ "expenses.rep.prepared" | t(lang) }}', rep)
        self.assertNotIn("expenses.req.prepared", rep)
        self.assertIn('{{ "expenses.req.prepared" | t(lang) }}', req)
        self.assertEqual(s["expenses.rep.prepared"], {"en": "Prepared", "es": "Preparado"})
        self.assertEqual(s["expenses.req.prepared"], {"en": "Prepared", "es": "Preparada"})
        for k in ("expenses.rep.submitted_by", "expenses.rep.prepared_for"):
            self.assertRegex(s[k]["es"], r"^\w+do\b", k)                             # Presentado / Preparado

    def test_privacy_promises_hold(self):
        self.assertIn('var KEY = "gv-expenses:v1";', self.app)
        self.assertIn('var DB_NAME = "gv-expenses";', self.app)
        self.assertIn("navigator.storage.persist()", self.app)
        self.assertNotRegex(self.app, r"\bfetch\(|XMLHttpRequest|sendBeacon")   # nothing is uploaded

    def test_in_the_save_key_pages_list(self):
        out = run_js(self, """
          const SW = await imp("src/pages/sw.11ty.js");
          const code = SW.render({ build: { version: "t" }, orientation: { lessons: [] },
            collections: { all: ["/", "/tracker/", "/es/tracker/"].map((url) => ({ url })) } });
          out(JSON.parse(code.slice(code.indexOf("{"), code.indexOf("};") + 1)).save);
        """)
        self.assertIn("tracker/", out)

    def test_wired_into_the_site(self):
        # its styles: a stylesheet of its own (/assets/css/expenses.css), linked by the page only — not in main.css
        self.assertNotIn('@import "./areas/expenses.css";', read(ROOT / "src" / "assets" / "css" / "main.css"))
        self.assertIn('@import "./areas/expenses.css";', read(ROOT / "src" / "assets" / "css" / "expenses.css"))
        self.assertIn('pageStyles: ["/assets/css/expenses.css"]', read(PAGE))
        nav = read(ROOT / "src" / "_data" / "nav.js")
        # under Committee, after the Bulletin (it was under Get involved at /expenses/)
        self.assertLess(nav.index('key: "nav.committee"'), nav.index('url: "/tracker/"'))
        self.assertLess(nav.index('url: "/bulletin/"'), nav.index('url: "/tracker/"'))
        self.assertNotIn('url: "/expenses/"', nav)
        self.assertIn('{ key: "tracker", url: "/tracker/"', read(ROOT / "eleventy" / "filters" / "committee.js"))
        self.assertIn('{% committeeNav lang, "tracker", db %}', read(PAGE))
        gvr = read(ROOT / "src" / "pages" / "gvr.njk")
        # one Tracker card in the GVR corner (its heading's link); "Pass it on" may link a part of it (#giveaways) and
        # print its address on the handover sheet, but never adds a second card
        to_tracker = re.findall(r"""<a [^>]*href="\{\{ '/tracker/' \| lurl\(lang\) \}\}(#[\w-]+)?">""", gvr)
        self.assertEqual(to_tracker.count(""), 1, "one Tracker card from the GVR corner")
        self.assertRegex(gvr, r"""<h3 class="h-card[^"]*"><a [^>]*href="\{\{ '/tracker/' \| lurl\(lang\) \}\}">""")
        # the old address still leads here
        stub = read(ROOT / "src" / "pages" / "expenses-redirect.njk")
        self.assertIn("expenses/index.html", stub)
        self.assertIn('"/tracker/" | lurl(lang)', stub)


class ReportSheet(unittest.TestCase):
    """Round 65: the printed service report's markup and print rules (its numbers and words: tests/test_expenses_core.py
    TheReportsFigures, tests/test_expenses_app.py TheReportsSheet; drawn and printed: tests/browser/test_r65_report.py)."""

    @classmethod
    def setUpClass(cls):
        page = read(PAGE)
        # the page as HTML: Nunjucks' comments and tags out, an {{ expression }} as a word (g[0] → g0: the ids a loop makes)
        plain = re.sub(r"\{%.*?%\}|\{#.*?#\}", "", page.split("---", 2)[2], flags=re.S)
        plain = re.sub(r"\{\{(.*?)\}\}", lambda m: re.sub(r"\W+", "", m.group(1)), plain, flags=re.S)
        cls.soup = BeautifulSoup(plain, "html.parser")
        cls.doc = cls.soup.find(id="xp-report-doc")
        cls.css = re.sub(r"/\*.*?\*/", "", read(ROOT / "src" / "assets" / "css" / "areas" / "expenses.css"), flags=re.S)
        cls.app = read(APP)

    def test_the_summary_first_then_the_figures_then_every_entry(self):
        marks = ["xp-doc-head", "xp-doc-note", "xp-none", "xp-tiles", "xp-glance", "xp-graphs", "xp-cover", "xp-rep-figs", "xp-doc-cols", "xp-doc-sign", "xp-rep-money", "xp-rep-miles"]
        order = [next(i for i, el in enumerate(self.doc.find_all(True)) if m in (el.get("class") or [])) for m in marks]
        self.assertEqual(order, sorted(order), marks)
        # the graphs and the sentences go with their box, the lists with theirs; the tiles, the figures and who covers it stay
        when = {m: [t.get("x-if") for t in self.doc.find(class_=m).find_parents("template")] for m in marks}
        self.assertIn("rp.graphs", when["xp-graphs"])
        self.assertIn("rp.graphs && rpView().facts.length", when["xp-glance"])
        self.assertIn("rp.detail && rpView().money.length", when["xp-rep-money"])
        self.assertIn("rp.detail && rpView().miles.length", when["xp-rep-miles"])
        for m in ("xp-tiles", "xp-rep-figs", "xp-doc-sign", "xp-cover"):
            self.assertFalse([w for w in when[m] if "rp." in w], f"{m}: never left out by a box")
        # one table for all the expenses and one mileage log: a group is a <tbody> with a heading row
        for m in ("xp-rep-money", "xp-rep-miles"):
            table = self.doc.find("table", class_=m)
            self.assertEqual((len(table.find_all("thead")), len(table.find_all("tr", class_="is-group"))), (1, 1), m)
            self.assertEqual(table.find("tr", class_="is-group").th.get("scope"), "rowgroup")
            self.assertEqual(int(table.find("tr", class_="is-group").th["colspan"]), len(table.thead.find_all("th")), m)

    def test_a_field_with_nothing_in_it_is_left_out(self):
        meta = self.doc.find("dl", class_="xp-doc-meta").find_all("div", recursive=False)
        self.assertEqual([d.get("x-show") for d in meta], ["profileLine()", "repField('prepared_for')", "!rpView().empty", None, "rpView().rates"])
        self.assertNotIn("—", "".join(d.get_text() for d in meta))

    def test_the_graphs_say_their_values_in_words(self):
        svgs = [s for s in self.doc.find_all("svg")]
        self.assertGreaterEqual(len(svgs), 11)
        for s in svgs:
            self.assertIn("xp-mk", s.get("class", []))
            self.assertEqual(s.get("focusable"), "false")
            self.assertTrue(any(el.get("aria-hidden") == "true" for el in [s, *s.parents]), f"a mark is hidden from screen readers: {s}")
            # (Alpine can't clone a <template> inside an <svg>, and words in one would shrink on a phone)
            self.assertFalse(s.find("template") or s.find("text") or s.get_text(strip=True), s)
        # each graph is named by its own heading, on the page once
        ids = [el["id"] for el in self.soup.find_all(id=True)]
        graphs = self.doc.find_all(class_="xp-graph")
        self.assertEqual(len(graphs), 3, "the bars' (drawn twice by a loop), the months', who covers it")
        for g in graphs:
            self.assertEqual(ids.count(g["aria-labelledby"]), 1)
            self.assertIn("xp-doc-h", self.doc.find(id=g["aria-labelledby"])["class"])
            self.assertTrue(g.name == "figure" or g.get("role") == "group")
        # a bar's label and its amount are text beside the mark; a month says itself in one line, the rest of it is hidden
        bar = self.doc.find("ul", class_="xp-gb").li
        self.assertEqual([s.get("x-text") for s in bar.find_all("span") if s.get("x-text")], ["b.label", "b.amount"])
        self.assertFalse([s for s in bar.find_all("span") if s.get("aria-hidden")])
        month = self.doc.find("li", class_="xp-mo").find_all(recursive=False)
        self.assertEqual((month[0].get("class"), month[0].get("x-text")), (["sr-only"], "m.say"))
        self.assertEqual([m.get("aria-hidden") for m in month[1:]], ["true"] * 3)
        # lists drawn without bullets keep their role (Safari drops it otherwise)
        for ul in self.doc.find_all(["ul", "ol"]):
            self.assertEqual(ul.get("role"), "list", ul.get("class"))

    def test_the_options_and_the_summarys_button(self):
        boxes = [i.get("x-model") for i in self.soup.find(id="xp-report").find_all("input", type="checkbox")]
        self.assertEqual(boxes, ["rp.graphs", "rp.detail", "rp.names", "rp.notes"])
        button = self.soup.find(id="xp-s-print")
        self.assertEqual((button.name, button.get("type"), button.get(":disabled"), button.get("@click")), ("button", "button", "!sumHasReport()", "sumPrint()"))
        self.assertIsNotNone(button.find_parent(id="xp-panel-summary"), "in the Summary")
        # grey, it says why, and which year has something to print (January 1)
        why = self.soup.find(id="xp-s-print-why")
        self.assertEqual((button.get("aria-describedby"), why.get("x-show"), why.button.get("x-show"), why.button.get("type")), ("xp-s-print-why", "!sumHasReport()", "sumOther()", "button"))
        self.assertIs(button.find_next_sibling(), why)
        # its whole name (for a screen reader) says which sheet, of what period; the words on it come first in the name
        self.assertIn("sum.print_what", button.find(class_="sr-only")["x-text"])
        s = strings()
        self.assertEqual(s["expenses.sum.print"], {"en": "Print this report", "es": "Imprimir este informe"})
        for lang in ("en", "es"):
            self.assertIn(s["expenses.rep.doc_title"][lang].lower(), s["expenses.sum.print_what"][lang].lower())

    def test_the_words_for_who_reads_it(self):
        # somebody else reads the sheet (a treasurer, the next GVR): "Still owed", never "Owed to you" or "your"
        s = strings()
        self.assertEqual(s["expenses.rep.owed"]["en"], "Still owed")
        used = set(re.findall(r'"(expenses\.[\w.]+)"\s*\|\s*t', read(PAGE)[read(PAGE).index('id="xp-report-doc"'):].split("</article>")[0]))
        views = self.app[self.app.index("rpGraphs: function"):self.app.index("// the period's name:")]
        used |= {"expenses." + k for k in re.findall(r'"((?:rep|sum|req|list|give|field)\.[a-z_]+)"', views)}
        self.assertGreater(len(used), 50)
        self.assertNotIn("expenses.sum.owed", used)
        for k in sorted(used):
            self.assertNotRegex(s[k]["en"], r"(?i)\byou(r|rs)?\b", k)
            self.assertNotRegex(s[k]["es"], r"(?i)\b(tu|tus|te|ti)\b", k)

    def test_the_page_foot(self):
        # the app cuts "Page {n} of {total}" at its two numbers, in that order: a translation keeps it
        for lang in ("en", "es"):
            self.assertEqual(PLACEHOLDER.findall(strings()["expenses.rep.page"][lang]), ["n", "total"], lang)
        rule = re.search(r"@page xp-report \{(.*?)\n\}", self.css, re.S).group(1)
        self.assertIn("size: letter; margin: 1.5cm 1.6cm;", rule)
        left, right = (re.search(rf"@bottom-{side} \{{ content: (.*?);", rule).group(1) for side in ("left", "right"))
        self.assertEqual(left, 'var(--xp-foot, "")')
        self.assertEqual(right, 'var(--xp-pg-a, "") counter(page) var(--xp-pg-b, "") counter(pages) var(--xp-pg-c, "")')
        # …and the words it reads are the ones the app sets while it prints
        self.assertEqual(set(re.findall(r"--xp-(?:foot|pg-\w)", rule)), set(re.findall(r'"(--xp-(?:foot|pg-\w))":', self.app)))
        # the report's pages only: the reimbursement request prints on a page without a foot
        self.assertEqual([x.strip() for x in re.findall(r"([^{}]+)\{ page: xp-report;", self.css)], ["html[data-xp-print=\"report\"] body", "html[data-xp-print] #xp-report-doc"],
                         "the page itself too: with another page name around the sheet, Firefox ends it with a blank page")
        # …and that page is not as high as a window at least (min-h-screen): a sheet of one page had a second, empty one in Firefox
        self.assertIn('html[data-xp-print="report"] body { page: xp-report; min-height: 0 !important; }', self.css)

    def test_on_paper(self):
        # no text under 8pt; the marks are drawings (a fill, a stroke), never a background, which paper leaves out
        rules = re.findall(r"html\[data-xp-print\] #xp-report-doc[^{]*\{([^}]*)\}", self.css)
        self.assertGreater(len(rules), 40)
        sizes = [float(n) for r in rules for n in re.findall(r"font-size: ([\d.]+)pt", r)]
        self.assertGreater(len(sizes), 15)
        self.assertGreaterEqual(min(sizes), 8)
        self.assertFalse([r for r in re.findall(r"\.xp-mk[^{},]*\{[^}]*\}", self.css) if "background" in r])
        for name in ("--xg-spent", "--xg-received", "--xg-asked"):
            self.assertRegex(" ".join(rules), rf"{name}: #[0-9a-f]{{6}}", "paper has fixed (light) colours, whatever the screen's theme")

    def test_a_column_stands_on_its_line(self):
        # on some sheets Chrome drew a month's column a hair above the base line: it reaches past the line, and is cut there
        paper = "html[data-xp-print] #xp-report-doc "
        self.assertIn(paper + ".xp-mo-plot { overflow-y: clip; border-bottom: 0.5pt solid #000; }", self.css)
        self.assertIn(paper + ".xp-mo-bar { margin-bottom: -0.75pt; }", self.css)

    def test_the_lists_on_paper(self):
        # a word longer than its column breaks in it: a pasted link once made the whole report shrink to 5 pt
        paper = "html[data-xp-print] #xp-report-doc "
        self.assertIn(paper + ".xp-table :is(td, th):not(.xp-num, .xp-rep-dates) { overflow-wrap: anywhere; }", self.css)
        # a group's name repeats on each page it runs over to, and stays with its first two lines — Alpine leaves the lines'
        # <template> between the heading and the first of them, so ".is-group + tr" would match nothing. Not after a line that is
        # the group's last: that would tie each group of one line to the next one (tests/browser/test_r65_report.py prints them)
        self.assertIn(paper + ".xp-rep-every .is-group { display: table-header-group; }", self.css)
        self.assertIn(paper + ":is(.is-group, .is-group + template + tr:not(:last-of-type)) { break-after: avoid; }", self.css)
        self.assertRegex(self.css, re.escape(paper) + r"\.xp-rep-start \{[^}]*break-inside: avoid; break-after: avoid; \}")
        # …and four lines or more never leave the last one alone on the next page
        self.assertIn(paper + ".xp-rep-every tbody > tr:nth-of-type(n + 5):last-of-type { break-before: avoid; }", self.css)
        # Chrome keeps no group of a few lines whole (half-blank pages); Firefox and Safari, which keep no line with the next one,
        # do. The query was tried in the three engines: "(orphans: 2) and (overflow-anchor: auto)" is true in WebKit 27 too
        self.assertIn(paper + ".is-few { break-inside: avoid; }", self.css)
        self.assertIn("@supports (app-region: drag) { " + paper + ".is-few { break-inside: auto; } }", self.css)
        # its total is printed once: not in the heading that repeats, but over the group's first line, from that line's data-sum; the
        # screen (and a screen reader) has it in the heading alone
        self.assertIn(paper + ".xp-rep-every .xp-grp-n { visibility: hidden; }", self.css)
        self.assertRegex(self.css, re.escape(paper) + r"\.xp-rep-every td\[data-sum\]::before \{ content: attr\(data-sum\); position: absolute;")
        self.assertEqual(len(re.findall(r"data-sum", self.css)), len(re.findall(r"html\[data-xp-print\] #xp-report-doc [^{},]*data-sum", self.css)) + 1, "on paper only")
        for m in ("xp-rep-money", "xp-rep-miles"):
            head = self.doc.find("table", class_=m).find("tr", class_="is-group")
            self.assertEqual(head.find_next_sibling().name, "template", m)
            self.assertEqual((head.find(class_="xp-grp-n").get("x-text"), head.find_next_sibling().get("x-for")), ("s.sum", "(l, i) in s.lines"), m)
            self.assertEqual([td.get(":data-sum") for td in head.find_next_sibling().find_all("td")][-1:], ["i ? null : s.sum"], m)
            self.assertEqual(sum(1 for td in head.find_next_sibling().find_all("td") if td.get(":data-sum")), 1, m)

    def test_nothing_comes_from_elsewhere(self):
        # the sheet is made on this device: no picture, script, frame or address of another place in it
        self.assertEqual(self.doc.find_all(["img", "canvas", "script", "iframe", "link", "object", "image", "use"]), [])
        self.assertNotRegex(str(self.doc), r"https?:|//[a-z]")
        self.assertNotIn("x-html", str(self.doc))
        # …nor from the page's own icon sheet, which is not shown while it prints: Safari would leave the grape out
        sheet = read(PAGE)[read(PAGE).index('id="xp-report-doc"'):].split("</article>")[0]
        self.assertNotIn("{% icon", sheet)
        self.assertEqual(re.findall(r'<span class="xp-rep-mark" aria-hidden="true">(.*?)</span>', sheet), ['{% include "icons/grapes.svg" %}'])


if __name__ == "__main__":
    unittest.main()
