/* The service expense tracker's logic (/tracker/, src/pages/tracker.njk + expenses.js).
   Pure functions, no DOM: this file only knows about entries, settings and text. The page's app
   (expenses.js) owns storage, IndexedDB receipts, the forms and the words on screen. Tested in Node
   by tests/test_expenses_core.py (the file runs in a vm context, as sw-core.js does).
   A plain script (no imports, ES2019): it defines window.GVX (globalThis.GVX in Node).

   DATA MODEL (schema 1) — localStorage["gv-expenses:v1"] = {v: 1, entries, settings, meta}
   * An entry is FLAT, so a CSV row maps to it one column to one field (CSV_COLUMNS below).
     type: expense · mileage · received · giveaway (items given out, no money) · stock (items received
     at no cost). Money is always INTEGER CENTS (amount_cents ≥ 0); the sign comes from the type
     (signed: received +, expense and mileage −, giveaway and stock 0) and is never stored.
   * Mileage: miles (1 decimal, the whole distance: already doubled for a round trip and multiplied by
     the trips; odometer end − start when both are set — the odometer is the whole trip) × rate (a
     string, dollars per mile, up to 3 decimals, kept on the entry so changing a rate never changes
     old entries):
       amount_cents = round(miles × 1000 × round(rate × 1000) / 10000)
     done in whole numbers (milli-miles × mills), rounding half up — never a float in between.
     trips: how many times the trip was made ("" = once; 3 days at a convention = 3) — the form shows
     the one-way miles back (oneWayMiles). no_miles: "I didn't drive" (rode with someone): a trip on
     record (the event, the role, whom you rode with in person) with no miles, $0, nothing to ask.
   * activity: the kind of service an entry is for (an id of settings.activities, "" = none): the
     service report's sections. role: what you did at the event (free text). ref: the store's or the
     hotel's own number for it (an order, a confirmation, the check you wrote).
   * Subscriptions (an expense of the "subscription" template): sub_kind, sub_product, sub_term months
     from sub_start, quantity (several at once; blank = 1). subscriptions() gives each one's status on
     a day: renewed (a later one for the same person and magazine follows it; one with no name: the
     next unnamed one that starts once it ends) · ended · ending (within the reminder days) · active ·
     no_end; subscriptionsICS() the visitor's calendar file of the ends.
   * funder = who pays for it in the end ("me" = self-supported; for received: who the money came
     from). claim_status: none · to_request · submitted · paid · denied. Paid by the funder directly
     (method "direct") is kept for the record and is never part of "my spending".
   * Derived, never stored: signed cents, sub_end (sub_start + sub_term months), renewals, balances.
   * Settings are the visitor's own copy of config/expenses.yml (mergeDefaults), plus everything
     they add. settings.builtins_seen remembers which built-in ids this browser has already been
     given, so a built-in the visitor deleted is not brought back, while a new one is added.

   MONEY OWED — one rule for the Area, a district, a group and a person you helped:
     claimed  = expenses + mileage charged to that funder with status to_request / submitted / paid
                (not "direct", not repaid "forgiven")
     settled  = the part marked paid (or, for a person, marked repaid)
     received = money recorded as received FROM that funder
     balance  = max(received, settled) − claimed      (< 0: they owe you; > 0: you hold their money)
   So marking a request "paid" settles it even when the check itself was not recorded, and a
   recorded check is never counted twice. A balance on a day (a period's end: range.to) takes each claim as
   it stood that day (statusOn, settledOn): one marked paid — or repaid — whose paid_date is after that day
   was still open then, "submitted"; one asked for after that day (claim_date), paid or not, was still
   "to_request" then; with no paid_date it counts as settled, as before. A booking dated after that day (the
   stay) but paid back by then is in the balance with its money (countsBy).

   CSV CONTRACT (toCSV / parseCSV / planImport) — the file is the visitor's own, so it has everything
   we wrote (less any column deleted in a spreadsheet):
   * Written: UTF-8 with a BOM, CRLF, commas, RFC 4180 quotes. Header = the English ids in
     CSV_COLUMNS, whatever the page language, then "custom:<label>" per custom field. Amounts are
     plain "1234.50" (signed_amount is negative for spending), yes/no is "yes" / "", tags are joined
     with "; ". category_label, funder_name and activity_label are in the page language, for people.
   * The columns are a promise: never renamed or reordered. A new one goes at the END of CSV_COLUMNS
     (1.1.0 added activity, activity_label, role, trips, no_miles, ref after "updated"), so a file
     written before reads exactly as it did (tests/fixtures/expenses/ holds such files; a column a
     file doesn't have changes nothing). A service activity is read by its id, else by its name in
     either language (activity_label); a name the visitor doesn't have becomes a new activity.
   * Formula guard: a TEXT cell that starts with = + - @ TAB or CR (after any ') gets one leading ';
     the reader takes exactly one ' off such a cell. Number and date cells are never touched.
   * Read: a BOM, CRLF / LF / CR, "," ";" or TAB (from the header, outside quotes; an Excel "sep=;"
     line too), quoted fields with line breaks, blank lines skipped, ragged rows padded.
     Money "$1,234.50", "1.234,50", "12,50", "(12.00)", "-12.00"; dates ISO, M/D/YYYY or D/M/YYYY
     (opts.dateOrder — unless the file's own dates show the order: dateOrderOf), YYYY/MM/DD,
     "27 Sep 2026", Excel serial numbers in date columns.
   * Our own file (a header with type + date + amount — or miles — and type cells that are ours:
     expense, mileage …): columns by name, any order. Anything else (a bank's "Type: Debit", a sheet
     with only an "ID" column in common): needsMapping → the page asks which column is the date,
     description, amount … and calls planImport again with opts.mapping (opts.forceMapping asks even
     for a file that looks like ours).
   * Rows with an id: update when newer, skip when the same or older; a row whose words were changed
     in a spreadsheet (same stamp, or none) is an update too. A column the file no longer has changes
     nothing: the entry keeps what it says there (only the columns that are in the file change it).
     Without an id: a fingerprint (type | date | cents | description) already in the ledger is a
     duplicate (skipped unless asked).
   * Round-trip law (tested): planImport(parseCSV(toCSV(E))) into an empty ledger gives back E.
   * planImport never throws: problems come back as message keys ("expenses.err.*" stop a row or the
     file; "expenses.warn.*" are shown and the row is still imported).

   BACKUP: {format: "gv-expenses-backup", v, app, exported, entries, settings, meta, receipts}, in one of two files:
   * the full backup, a .zip (1.2.0; expenses-files.js writes and reads it): backup.json, its receipts [{id, type,
     file, name, added, w, h}] — `file` names the receipt photo kept beside it in the .zip, as itself;
   * a .json: the ledger alone (receipts: [] — "Back up without photos"), or, as every full backup was before
     1.2.0, with the photos inside as data: URLs (receipts: [{id, type, dataUrl}]). Those keep restoring, at any size.
   readBackup also takes the stored state itself and an older plain list of entries.

   THE SERVICE REPORT — two functions over the same entries (reportEntries: the period's spending of the visitor's own,
   isSpent), so every total on the sheet agrees with every other:
   * serviceReport: the lines (money by category, trips by service activity), the summary table, the totals.
   * reportFigures: what its graphs, number tiles and sentences need, as numbers and names (the page draws and words
     them). With T = the total cost: the categories add up to T (every trip together is one of them, "miles"), the
     activities add up to T, the months' spent add up to T, self_cents + claimable_cents = T.
       - bars, largest first: BARS (8) by name, the rest summed as "Other (3)" — never "Other (1)": a ninth alone keeps
         its name, and the lists' own "Other" is one of the rest when there is a rest —, "no activity chosen" always
         last; a category or activity with no money has no bar.
       - months: the months of the PERIOD, from its first one (none: the first with an entry) to its last — but no month
         after today's, unless it has an entry; with no end, to the last with an entry. Over 24 months: by year (over 24
         years: only the years with an entry). Money with no date (only "All dates" has it) is a last one, key "".
         Over 12 of them: ticks, two to four round amounts for the gridlines (one when the highest column is $1.00 or
         less; the last one ≥ the highest column).
       - over: the period ended before today. What is still owed is a balance on its last day (summary's owed_cents);
         settled_since: all of it was paid back after that day (a report of 2026 made in February), said by the marks
         alone (settledSince): whom a check of January was for, nobody can tell from the check.
       - facts: only what is true and worth a sentence — nothing on a tie, on one category, activity or month alone,
         nor that "Other" was the largest.

   SERVICE PANELS (servicePanels): Area 65's two-year terms, worked out by a rule — a term starts on January 1 of
   an odd year, and Panel N starts in 1950 + N (Panel 75: 2025–2026, Panel 77: 2027–2028). config/expenses.yml
   `panels` only override a panel's dates or add one. */
(function (root) {
  "use strict";

  var VERSION = "1.2.0";
  // 1.1.0 added fields to an entry (activity, role, trips, no_miles, ref) without changing what the old
  // ones mean: an entry stored or exported by 1.0.0 reads as it did, the new fields at their defaults
  // (normalizeEntry fills them in), so the schema stays 1 and an older page still reads a newer file.
  // 1.2.0 changed the files, not the entries: the full backup is a .zip (each receipt photo a file of its
  // own), a .json backup of any size restores, and an import also reads Excel (.xlsx) and UTF-16 text.
  var SCHEMA = 1;
  var STORAGE_KEY = "gv-expenses:v1";
  var BACKUP_FORMAT = "gv-expenses-backup";
  // bytes: a CSV (or text) file · backup: a backup file — no real limit: it is the visitor's own, read in
  // slices (the most a .zip without ZIP64 can hold) · json: a .json backup not laid out as toBackup writes
  // it, which has to be read whole
  var LIMITS = { bytes: 10 * 1024 * 1024, backup: 4 * 1024 * 1024 * 1024, json: 400 * 1024 * 1024, rows: 20000, cents: 99999999999, number: 1e9, text: 5000 };

  var TYPES = ["expense", "mileage", "received", "giveaway", "stock"];
  var TEMPLATES = ["general", "books", "subscription", "lodging", "meal", "printing", "travel", "mileage", "received", "giveaway", "stock"];
  var FUNDER_KINDS = ["self", "area", "district", "group", "committee", "person", "other"];
  var CLAIM = ["none", "to_request", "submitted", "paid", "denied"];
  var CLAIMED = ["to_request", "submitted", "paid"];
  var FORMATS = ["gv", "lv", "other"];
  var SUB_PRODUCTS = ["gv_print", "gv_online", "gv_complete", "lv_print", "lv_online", "lv_complete", "other"];
  var SUB_KINDS = ["gift", "helped", "group", "self"];
  var REPAID = ["owed", "repaid", "forgiven"];
  var RECEIPT = ["none", "paper", "photo", "file"];
  var CUSTOM_TYPES = ["text", "number", "date", "yesno", "choice"];
  var SELF = "me";          // the self-supported funder
  var DIRECT = "direct";    // payment method: paid by the funder directly, no money of mine
  // the template a new category gets when an import brings one we don't know
  var TYPE_TEMPLATE = { expense: "general", mileage: "mileage", received: "received", giveaway: "giveaway", stock: "stock" };

  /* The entry's fields and how each one is kept. str: one line of text · text: may have line
     breaks · date: "YYYY-MM-DD" or "" · cents: integer cents or "" · num: a number or "" ·
     int: a whole number or "" · bool · enum (list) · tags · custom. */
  var FIELDS = {
    id: "str", type: "enum", date: "date", end_date: "date", category: "str", description: "text",
    amount_cents: "cents", funder: "str", claim_status: "enum", claim_date: "date", claim_ref: "str",
    paid_date: "date", method: "str", ref: "str", vendor: "str", event: "str", activity: "str", role: "str",
    place: "str", person: "str", item: "str",
    format: "enum", quantity: "num", unit_cost_cents: "cents", giveaway: "bool", miles: "num", rate: "rate",
    from: "str", to: "str", round_trip: "bool", trips: "int", no_miles: "bool", odometer_start: "num", odometer_end: "num", nights: "int",
    attendees: "int", sub_product: "enum", sub_term: "int", sub_start: "date", sub_kind: "enum",
    repaid: "enum", receipt: "enum", receipt_ref: "str", tags: "tags", notes: "text", custom: "custom",
    created: "stamp", updated: "stamp", example: "bool",
  };
  var ENUMS = { type: TYPES, claim_status: CLAIM, format: FORMATS, sub_product: SUB_PRODUCTS, sub_kind: SUB_KINDS, repaid: REPAID, receipt: RECEIPT };

  // The CSV header, in order. Never rename a column: other devices' files are read by these names.
  // A new column goes at the END (after "updated": the columns of 1.1.0 start at "activity"), so a
  // file written before it reads as it always did (planImport: a column the file doesn't have
  // changes nothing).
  var CSV_COLUMNS = ["id", "date", "end_date", "type", "category", "category_label", "description", "amount", "signed_amount",
    "funder", "funder_name", "claim_status", "claim_date", "claim_ref", "paid_date", "method", "vendor", "event", "place",
    "person", "item", "format", "quantity", "unit_cost", "giveaway", "miles", "rate", "from", "to", "round_trip",
    "odometer_start", "odometer_end", "nights", "attendees", "sub_product", "sub_term", "sub_start", "sub_end", "sub_kind",
    "repaid", "receipt", "receipt_ref", "tags", "notes", "created", "updated",
    "activity", "activity_label", "role", "trips", "no_miles", "ref"];
  // columns that are numbers or dates (never guarded against formulas); everything else is text
  var CSV_NUMERIC = { amount: 1, signed_amount: 1, quantity: 1, unit_cost: 1, miles: 1, rate: 1, odometer_start: 1, odometer_end: 1,
    nights: 1, attendees: 1, sub_term: 1, trips: 1, date: 1, end_date: 1, claim_date: 1, paid_date: 1, sub_start: 1, sub_end: 1, created: 1, updated: 1 };

  /* Every message key the core can hand back (the page has each one in src/_i18n/expenses.json).
     err: the entry / row / file can't be used as it is; warn: shown, and the row is still kept. */
  var MESSAGE_KEYS = [
    "expenses.err.activity_unknown", "expenses.err.amount", "expenses.err.amount_too_large", "expenses.err.backup_foreign", "expenses.err.backup_invalid",
    "expenses.err.backup_newer", "expenses.err.category_required", "expenses.err.category_unknown", "expenses.err.custom_choice",
    "expenses.err.custom_date", "expenses.err.custom_number", "expenses.err.date", "expenses.err.date_required",
    "expenses.err.description_required", "expenses.err.empty", "expenses.err.end_before_start", "expenses.err.funder_required",
    "expenses.err.funder_unknown", "expenses.err.looks_like_backup", "expenses.err.mapping_required", "expenses.err.miles_required",
    "expenses.err.no_rows", "expenses.err.not_csv", "expenses.err.odometer", "expenses.err.paid_before_claim",
    "expenses.err.quantity_required", "expenses.err.too_big", "expenses.err.too_many_rows", "expenses.err.type", "expenses.err.unreadable",
    "expenses.warn.amount_negative", "expenses.warn.category_type", "expenses.warn.category_unknown", "expenses.warn.date_ignored",
    "expenses.warn.format_unknown", "expenses.warn.funder_unknown", "expenses.warn.id_invalid", "expenses.warn.miles_negative",
    "expenses.warn.no_rate", "expenses.warn.number_ignored", "expenses.warn.quantity_negative", "expenses.warn.rate",
    "expenses.warn.skip_duplicate", "expenses.warn.skip_duplicate_id", "expenses.warn.skip_error", "expenses.warn.skip_older",
    "expenses.warn.skip_same", "expenses.warn.status_unknown",
  ];
  /* The page's strings that claimLines / claimText read (from the `strings` they are given; the
     "expenses." prefix is optional). sub_kind.<id> and sub_product.<id> are used when present. */
  var STRING_KEYS = ["expenses.claim.title", "expenses.claim.from", "expenses.claim.period", "expenses.claim.none", "expenses.claim.miles_at",
    "expenses.claim.receipt", "expenses.claim.total_miles", "expenses.claim.by_category", "expenses.claim.total", "expenses.claim.receipts",
    "expenses.claim.term", "expenses.claim.trips", "expenses.claim.trips_round"];

  /* ------------------------------------------------------------------ small helpers */
  var hasOwn = Object.prototype.hasOwnProperty;
  function has(o, k) { return !!o && typeof o === "object" && hasOwn.call(o, k); }
  function isObj(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function arr(v) { return Array.isArray(v) ? v : []; }
  function str(v) { return v === null || v === undefined ? "" : typeof v === "string" ? v : typeof v === "number" || typeof v === "boolean" ? String(v) : ""; }
  function oneLine(v) { return str(v).replace(/[\r\n\t]+/g, " ").replace(/\s+/g, " ").trim().slice(0, LIMITS.text); }
  function multiLine(v) { return str(v).replace(/\r\n?/g, "\n").replace(/^\s+|\s+$/g, "").slice(0, LIMITS.text * 4); }
  function pad2(n) { return (n < 10 ? "0" : "") + n; }
  function clone(v) { return v === undefined ? undefined : JSON.parse(JSON.stringify(v)); }
  function fmt(tpl, vars) {
    return String(tpl || "").replace(/\{(\w+)\}/g, function (m, k) { return vars && vars[k] !== undefined && vars[k] !== null ? String(vars[k]) : m; });
  }
  // for matching and searching: lower case, no accents, single spaces
  function norm(s) {
    var t = str(s).toLowerCase();
    if (t.normalize) t = t.normalize("NFD").replace(/[̀-ͯ]/g, "");
    return t.replace(/\s+/g, " ").trim();
  }
  // item keys: case- and space-insensitive (accents are part of a title)
  function itemKey(s) { return str(s).toLowerCase().replace(/\s+/g, " ").trim(); }
  function slug(s) { return norm(s).replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 32); }
  function langOf(lang) { return lang === "es" ? "es" : "en"; }
  // a label that is {en, es} or a plain string (a visitor's own)
  function label(v, lang) {
    if (isObj(v)) return str(v[langOf(lang)] || v.en || v.es);
    return str(v);
  }
  function itemLabel(item, lang) { return item ? label(has(item, "label") ? item.label : item.name, lang) : ""; }
  function byOrder(a, b) { return (Number(a.order) || 0) - (Number(b.order) || 0); }
  function findById(list, id) { list = arr(list); for (var i = 0; i < list.length; i++) if (list[i] && list[i].id === id) return list[i]; return null; }

  var idSeq = 0;
  function newId() {
    idSeq = (idSeq + 1) % 1296;
    return "x" + Date.now().toString(36) + idSeq.toString(36).padStart(2, "0") + Math.floor(Math.random() * 1679616).toString(36).padStart(4, "0");
  }
  function validId(v) { return typeof v === "string" && /^[A-Za-z0-9_-]{1,64}$/.test(v); }
  function nowISO() { return new Date().toISOString(); }
  function validStamp(v) { return typeof v === "string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?(Z|[+-]\d{2}:\d{2})?$/.test(v) && !isNaN(Date.parse(v)); }

  /* ------------------------------------------------------------------ dates */
  var MONTH_NAMES = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december",
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre", "setiembre"];
  function daysInMonth(y, m) { return new Date(Date.UTC(y, m, 0)).getUTCDate(); }
  function ymd(y, m, d) {
    if (!(y >= 1900 && y <= 2200 && m >= 1 && m <= 12 && d >= 1 && d <= daysInMonth(y, m))) return null;
    return y + "-" + pad2(m) + "-" + pad2(d);
  }
  function isISO(v) { return typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v) && ymd(+v.slice(0, 4), +v.slice(5, 7), +v.slice(8, 10)) === v; }
  function dayNum(iso) { return Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10)) / 864e5; }
  function fromDayNum(n) { var d = new Date(n * 864e5); return d.getUTCFullYear() + "-" + pad2(d.getUTCMonth() + 1) + "-" + pad2(d.getUTCDate()); }
  function daysBetween(a, b) { return isISO(a) && isISO(b) ? dayNum(b) - dayNum(a) : null; }
  function addDays(iso, n) { return isISO(iso) ? fromDayNum(dayNum(iso) + Math.round(Number(n) || 0)) : ""; }
  // "YYYY-MM-DD" + n months; the day is kept, or the month's last day (Jan 31 + 1 month = Feb 28/29)
  function addMonths(iso, n) {
    if (!isISO(iso)) return "";
    n = Math.round(Number(n) || 0);
    var t = (+iso.slice(0, 4)) * 12 + (+iso.slice(5, 7) - 1) + n;
    var y = Math.floor(t / 12), m = t - y * 12 + 1;
    return ymd(y, m, Math.min(+iso.slice(8, 10), daysInMonth(y, m))) || "";
  }
  // the visitor's own calendar day (not UTC: at 8 pm in Texas it is still today)
  function todayISO(d) { d = d || new Date(); return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate()); }
  function monthOf(word) {
    var w = word.replace(/\.$/, "");
    if (w.length < 3 || !/^[a-z]+$/.test(w)) return 0;
    for (var i = 0; i < MONTH_NAMES.length; i++) if (MONTH_NAMES[i].indexOf(w) === 0) return i === 24 ? 9 : (i % 12) + 1;
    return 0;
  }
  function excelSerial(n) {
    n = Math.floor(Number(n));
    return n >= 20000 && n <= 80000 ? fromDayNum(dayNum("1899-12-30") + n) : null;
  }
  /* A date as the visitor or a spreadsheet wrote it → "YYYY-MM-DD", or null.
     opts.dateOrder "mdy" (default) or "dmy" decides 3/4/2026; 13/4/2026 and 4/13/2026 decide
     themselves. opts.serial: the column is a date, so Excel's serial numbers (20000–80000) count. */
  function parseDate(v, opts) {
    opts = opts || {};
    if (typeof v === "number") return opts.serial ? excelSerial(v) : null;
    var s = str(v).trim().replace(/^'/, "");
    if (!s) return null;
    var m = /^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[T\s].*)?$/.exec(s);
    if (m) return ymd(+m[1], +m[2], +m[3]);
    m = /^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})(?:\s.*)?$/.exec(s);
    if (m) {
      var a = +m[1], b = +m[2], y = m[3].length === 2 ? (+m[3] < 70 ? 2000 : 1900) + +m[3] : +m[3];
      var dmy = opts.dateOrder === "dmy";
      if (a > 12 && b <= 12) dmy = true; else if (b > 12 && a <= 12) dmy = false;
      return dmy ? ymd(y, b, a) : ymd(y, a, b);
    }
    if (/^\d{5}(\.\d+)?$/.test(s)) return opts.serial ? excelSerial(s) : null;
    // "27 Sep 2026", "Sep 27, 2026", "27-sep-26", "27 de septiembre de 2026", "Sunday, September 27, 2026"
    var words = norm(s).replace(/[,/]|\bde\b|\bdel\b/g, " ").split(/[\s-]+/);
    var month = 0, nums = [];
    for (var i = 0; i < words.length; i++) {
      var w = words[i];
      if (!w) continue;
      if (/^\d{1,4}(st|nd|rd|th|o)?$/.test(w)) nums.push(w.replace(/\D+$/, ""));
      else if (!month && monthOf(w)) month = monthOf(w);
      else if (/\d/.test(w)) return null;
    }
    if (!month || nums.length !== 2) return null;
    var day = nums[0].length === 4 ? nums[1] : nums[0], yr = nums[0].length === 4 ? nums[0] : nums[1];
    if (day.length > 2 || (yr.length !== 2 && yr.length !== 4)) return null;
    return ymd(yr.length === 2 ? (+yr < 70 ? 2000 : 1900) + +yr : +yr, month, +day);
  }

  /* ------------------------------------------------------------------ money and numbers */
  /* A decimal number as people type it: "1,234.50", "1.234,50", "12,50", "1 234,5", "(12.00)", "-12",
     "$12", "12 US$" → {neg, int: "1234", frac: "50"} (digits as text, so nothing is rounded yet), or null.
     One kind of separator used once decides itself when 1–2 digits follow it ("12,50" = 12.50);
     with exactly 3 digits after it ("1,234" / "1.234") opts.decimal ("." by default) decides. */
  function decParts(v, opts) {
    opts = opts || {};
    var s;
    if (typeof v === "number") { if (!isFinite(v)) return null; s = String(v); if (/e/i.test(s)) return null; }
    else s = str(v);
    s = s.trim().replace(/^'/, "").replace(/[−‒–—﹣－]/g, "-");
    var neg = false;
    if (/^\(.*\)$/.test(s)) { neg = true; s = s.slice(1, -1); }
    s = s.replace(/US\$|USD|\$|€|£/gi, "").replace(/[\s    '’]/g, "");
    if (/^[-+]/.test(s)) { if (s.charAt(0) === "-") neg = !neg; s = s.slice(1); }
    else if (/-$/.test(s)) { neg = !neg; s = s.slice(0, -1); }
    if (!/^[0-9.,]*[0-9][0-9.,]*$/.test(s)) return null;
    var dots = s.split(".").length - 1, commas = s.split(",").length - 1;
    var dflt = opts.decimal === "," ? "," : ".";
    var dec;
    if (!dots && !commas) dec = "";
    else if (dots && commas) dec = s.lastIndexOf(".") > s.lastIndexOf(",") ? "." : ",";
    else {
      var sep = dots ? "." : ",";
      if (dots + commas > 1) dec = "";
      else {
        var after = s.length - s.indexOf(sep) - 1;
        if (after <= 2) dec = sep;
        // "0,655" / ",655" are never thousands
        else if (after === 3) dec = sep === dflt || /^0?$/.test(s.slice(0, s.indexOf(sep))) ? sep : "";
        else if (sep === dflt || /^0?$/.test(s.slice(0, s.indexOf(sep)))) dec = sep;
        else return null;
      }
    }
    var intStr = s, frac = "";
    if (dec) { var at = s.lastIndexOf(dec); intStr = s.slice(0, at); frac = s.slice(at + 1); }
    if (!/^\d*$/.test(frac)) return null;
    if (/[.,]/.test(intStr)) {
      var thou = dec === "." ? "," : dec === "," ? "." : (dots ? "." : ",");
      var parts = intStr.split(thou);
      if (/[.,]/.test(parts.join("")) || !/^\d{1,3}$/.test(parts[0])) return null;
      for (var i = 1; i < parts.length; i++) if (!/^\d{3}$/.test(parts[i])) return null;
      intStr = parts.join("");
    }
    intStr = intStr.replace(/^0+(?=\d)/, "");
    if (intStr.length > 12) return null;
    return { neg: neg, int: intStr || "0", frac: frac };
  }
  // the parts as a whole number of 1/10^places, rounded half away from zero
  function scaled(p, places) {
    var f = (p.frac + "000000").slice(0, places);
    var n = Number(p.int) * Math.pow(10, places) + (places ? Number(f) : 0);
    if ((p.frac.charAt(places) || "0") >= "5") n += 1;
    return p.neg && n ? -n : n;
  }
  // "$1,234.50" → 123450 (integer cents; negative for "(12.00)" / "-12"), or null
  function parseMoney(v, opts) { var p = decParts(v, opts); return p ? scaled(p, 2) : null; }
  function parseNumber(v, opts) { var p = decParts(v, opts); return p ? (p.neg ? -1 : 1) * Number(p.int + "." + (p.frac || "0")) : null; }
  // integer cents → "1234.50" / "-12.00" (exact: no float is formatted)
  function centsText(c) {
    c = Math.round(Number(c) || 0);
    var a = Math.abs(c);
    return (c < 0 ? "-" : "") + Math.floor(a / 100) + "." + pad2(a % 100);
  }
  var moneyFmt = {};
  function fmtMoney(cents, lang) {
    var l = langOf(lang);
    if (!has(moneyFmt, l)) {
      try { moneyFmt[l] = new Intl.NumberFormat(l === "es" ? "es-US" : "en-US", { style: "currency", currency: "USD" }); }
      catch (e) { moneyFmt[l] = null; }
    }
    var c = Math.round(Number(cents) || 0);
    return moneyFmt[l] ? moneyFmt[l].format(c / 100) : (c < 0 ? "-$" : "$") + centsText(Math.abs(c));
  }
  var dateFmt = {};
  // "Sep 27, 2026" / "27 sept 2026", as on the rest of the site (es-US)
  function fmtDate(iso, lang) {
    if (!isISO(iso)) return str(iso);
    var l = langOf(lang);
    if (!has(dateFmt, l)) {
      try { dateFmt[l] = new Intl.DateTimeFormat(l === "es" ? "es-US" : "en-US", { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" }); }
      catch (e) { dateFmt[l] = null; }
    }
    return dateFmt[l] ? dateFmt[l].format(new Date(dayNum(iso) * 864e5)) : iso;
  }

  /* Mileage. rate: dollars per mile, up to 3 decimals ("0.14", "0.655"; "0,14" is read too) → mills
     (thousandths of a dollar), or null. The canonical text keeps 2 or 3 places ("0.14", "0.655"). */
  function rateMills(rate) {
    var p = decParts(typeof rate === "number" ? rate : str(rate), { decimal: "." });
    if (!p || p.neg) return null;
    var m = scaled(p, 3);
    return m <= 99999 ? m : null;
  }
  function rateText(rate) {
    var m = rateMills(rate);
    if (m === null) return "";
    var t = Math.floor(m / 1000) + "." + ("00" + (m % 1000)).slice(-3);
    return t.slice(-1) === "0" ? t.slice(0, -1) : t;
  }
  /* amount_cents = round(miles × 1000 × round(rate × 1000) / 10000), in whole numbers:
     milli-miles × mills is exact (1/10000 of a cent); then half up to the cent. */
  function mileageCents(miles, rate) {
    var mi = typeof miles === "number" ? miles : parseNumber(miles, { decimal: "." });
    var mm = Math.round((mi || 0) * 1000);
    var r = rateMills(rate);
    if (!(mm > 0) || !r) return 0;
    var p = mm * r;
    if (p > 9007199254740991) return Math.round(p / 10000);
    var rem = p % 10000;
    return (p - rem) / 10000 + (rem >= 5000 ? 1 : 0);
  }
  /* The miles an entry keeps: the odometer (the whole trip: the number of trips doesn't multiply it)
     when both readings are there, else the miles typed, doubled for a round trip, times the number
     of trips (blank: one); 1 decimal. 58.7 mi one way, there and back on 3 days = 352.2 mi. */
  function tripMiles(oneWay, roundTrip, odoStart, odoEnd, trips) {
    var a = numOrBlank(odoStart), b = numOrBlank(odoEnd);
    if (a !== "" && b !== "" && b >= a) return Math.round((b - a) * 10) / 10;
    var m = numOrBlank(oneWay);
    if (!(m > 0)) return 0;
    return Math.round(m * (roundTrip ? 2 : 1) * tripCount(trips) * 10) / 10;
  }
  // how many trips an entry stands for: a whole number from 1 to 999 (blank, 0 or unreadable: one)
  function tripCount(v) { var n = Math.round(Number(v)); return isFinite(n) && n >= 1 ? Math.min(n, 999) : 1; }
  /* The one-way miles that give an entry's total back (an edit shows them in the form): the total ÷ 2
     for a round trip ÷ the trips, with as few decimals as still multiply back to the same total —
     25.3 mi there and back is 12.65 one way (12.7 would save 25.4), 10 mi over 3 round trips 1.67.
     "" when there are no miles. */
  function oneWayMiles(miles, roundTrip, trips) {
    var total = numOrBlank(miles);
    if (!(total > 0)) return "";
    var k = (roundTrip ? 2 : 1) * tripCount(trips), want = Math.round(total * 10) / 10;
    if (k === 1) return want;
    for (var d = 1; d <= 6; d++) {
      var p = Math.pow(10, d), v = Math.round(total / k * p) / p;
      if (Math.round(v * k * 10) / 10 === want) return v;
    }
    return total / k;
  }
  // a number field: a finite number, or "" (blank / unreadable)
  function numOrBlank(v, opts) {
    if (typeof v === "number") return isFinite(v) ? v : "";
    if (str(v).trim() === "") return "";
    var n = parseNumber(v, opts || { decimal: "." });
    return n === null ? "" : n;
  }

  /* ------------------------------------------------------------------ settings */
  // the editable lists with built-in ids (config/expenses.yml); activities: the kinds of service an
  // entry is for (assemblies, district meetings, tables …), the report's sections
  var LISTS = ["categories", "funders", "methods", "rates", "activities"];
  function dayCount(v, dflt) { var n = Number(v); return Number.isInteger(n) && n >= 1 && n <= 365 ? n : dflt; }

  /* The visitor's settings = their stored copy + the site's defaults (config/expenses.yml, handed over
     by the page as <script id="xp-config">).
     * Everything the visitor changed stays: renames (a label that is a plain string is theirs), hidden,
       order, colours, icons, rates, their own categories / funders / methods / rates / activities.
     * A list the stored copy doesn't have yet (activities, before 1.1.0) arrives whole, from the site.
     * A built-in label still in its {en, es} form follows the site (so a corrected wording arrives).
     * A built-in that is new since last time is added at the end; one the visitor deleted is not
       brought back (settings.builtins_seen), and a deleted custom one never comes back (only the
       stored copy knows it). */
  function mergeDefaults(configDefaults, storedSettings) {
    var cfg = isObj(configDefaults) ? configDefaults : {};
    var st = isObj(storedSettings) ? clone(storedSettings) : null;
    var out = st ? st : {};
    var seenBefore = st && isObj(st.builtins_seen) ? st.builtins_seen : null;
    var seen = {};
    LISTS.forEach(function (key) {
      var defs = arr(cfg[key]).filter(function (x) { return isObj(x) && validId(str(x.id)); });
      var mine = st && Array.isArray(st[key]) ? st[key].filter(function (x) { return isObj(x) && validId(str(x.id)); }) : null;
      var known = seenBefore && Array.isArray(seenBefore[key]) ? seenBefore[key].map(str) : (mine ? mine.map(function (x) { return str(x.id); }) : []);
      var list = [], ids = {};
      (mine || []).forEach(function (item) {
        if (ids[item.id]) return;
        ids[item.id] = 1;
        var def = findById(defs, item.id);
        var merged;
        if (def) {
          merged = Object.assign(clone(def), item, { builtin: true });
          ["label", "name", "note"].forEach(function (k) { if (isObj(item[k]) && isObj(def[k])) merged[k] = clone(def[k]); });
        } else merged = Object.assign({}, item, defs.length ? { builtin: false } : {}); // no site defaults given: flags as stored
        list.push(merged);
      });
      var top = list.reduce(function (m, x) { return Math.max(m, Number(x.order) || 0); }, -1);
      defs.forEach(function (def, i) {
        if (ids[def.id]) return;
        if (mine && known.indexOf(def.id) >= 0) return; // the visitor deleted it
        var add = clone(def);
        add.builtin = true;
        add.hidden = !!add.hidden;
        add.order = mine ? ++top : (has(def, "order") ? def.order : i);
        ids[def.id] = 1;
        list.push(add);
      });
      seen[key] = known.concat(defs.map(function (d) { return d.id; }).filter(function (id) { return known.indexOf(id) < 0; }));
      out[key] = list;
    });
    // the self-supported funder is part of the model: it is always there
    if (!findById(out.funders, SELF)) {
      var me = findById(cfg.funders, SELF);
      out.funders.unshift(me ? Object.assign(clone(me), { builtin: true, hidden: false, order: -1 }) : { id: SELF, kind: "self", name: { en: "Me (self-supported)", es: "Yo (autofinanciado)" }, builtin: true, hidden: false, order: -1 });
    }
    findById(out.funders, SELF).kind = "self";
    out.funders.forEach(function (f) { if (FUNDER_KINDS.indexOf(f.kind) < 0) f.kind = "other"; });
    out.builtins_seen = seen;

    var rateIds = out.rates.map(function (r) { return r.id; });
    out.default_rate = st && rateIds.indexOf(st.default_rate) >= 0 ? st.default_rate
      : rateIds.indexOf(cfg.default_rate) >= 0 ? cfg.default_rate : (rateIds[0] || "");
    var d = Object.assign({ funder: SELF, method: "", rate: "", round_trip: false, claim_status: "to_request" },
      isObj(cfg.defaults) ? cfg.defaults : {}, st && isObj(st.defaults) ? st.defaults : {});
    if (!findById(out.funders, d.funder)) d.funder = SELF;
    if (!findById(out.methods, d.method)) d.method = out.methods.length ? out.methods[0].id : "";
    if (rateIds.indexOf(d.rate) < 0) d.rate = out.default_rate;
    d.round_trip = !!d.round_trip;
    if (["none", "to_request"].indexOf(d.claim_status) < 0) d.claim_status = "to_request";
    out.defaults = d;
    out.renewal_days = dayCount(st && st.renewal_days, dayCount(cfg.renewal_days, 60));
    out.backup_reminder_days = dayCount(st && st.backup_reminder_days, dayCount(cfg.backup_reminder_days, 30));
    ["budgets", "custom_fields"].forEach(function (k) { out[k] = arr(st && st[k]).filter(isObj); });
    out.places = arr(st && st.places).map(oneLine).filter(Boolean);
    out.profile = Object.assign({ name: "", position: "", district: "", email: "" }, st && isObj(st.profile) ? st.profile : {});
    // the service report's own words: who it is for and a note at its top (both the visitor's)
    out.report = Object.assign({ prepared_for: "", note: "" }, st && isObj(st.report) ? st.report : {});
    out.ui = st && isObj(st.ui) ? st.ui : {};
    out.panels = (Array.isArray(cfg.panels) ? cfg.panels : arr(st && st.panels)).filter(function (p) { return isObj(p) && isISO(p.from) && isISO(p.to); }).map(clone);
    return out;
  }

  function emptyState(defaultsFromConfig) {
    return { v: SCHEMA, entries: [], settings: mergeDefaults(defaultsFromConfig, null), meta: { lastBackup: null, lastExport: null, created: nowISO() } };
  }

  // lookups
  function catOf(S, id) { return isObj(S) ? findById(S.categories, id) : null; }
  function funderOf(S, id) { return isObj(S) ? findById(S.funders, id) : null; }
  function isSelf(S, id) { if (!id || id === SELF) return !!id; var f = funderOf(S, id); return !!f && f.kind === "self"; }
  function isPerson(S, id) { var f = funderOf(S, id); return !!f && f.kind === "person"; }
  function defaultCategory(S, type) {
    var list = arr(isObj(S) ? S.categories : null).filter(function (c) { return c && c.type === type; }).slice().sort(byOrder);
    var shown = list.filter(function (c) { return !c.hidden; });
    return (shown[0] || list[0] || { id: "" }).id;
  }
  function templateOf(S, entry) { var c = catOf(S, entry.category); return c && TEMPLATES.indexOf(c.template) >= 0 ? c.template : TYPE_TEMPLATE[entry.type] || "general"; }
  function categoryLabel(S, id, lang) { var c = catOf(S, id); return c ? label(c.label, lang) : str(id); }
  function funderName(S, id, lang) { var f = funderOf(S, id); return f ? label(f.name, lang) : str(id); }
  function activityOf(S, id) { return isObj(S) ? findById(S.activities, id) : null; }
  function activityName(S, id, lang) { var a = activityOf(S, id); return a ? label(a.name, lang) : str(id); }
  function methodName(S, id, lang) { var m = isObj(S) ? findById(S.methods, id) : null; return m ? label(m.name, lang) : str(id); }

  /* ------------------------------------------------------------------ one entry */
  function centsOrBlank(v) {
    if (typeof v === "number") return isFinite(v) ? Math.round(v) : "";
    var s = str(v).trim();
    return /^-?\d{1,15}$/.test(s) ? Number(s) : "";
  }
  function intOrBlank(v) { var n = numOrBlank(v); return n === "" ? "" : Math.round(n); }
  function yes(v) {
    if (typeof v === "boolean") return v;
    if (typeof v === "number") return v === 1;
    return ["yes", "y", "true", "1", "si", "x", "on"].indexOf(norm(v)) >= 0;
  }
  function enumOr(v, list, aliases) {
    var s = str(v).trim();
    if (list.indexOf(s) >= 0) return s;
    var n = norm(s).replace(/[\s-]+/g, "_");
    if (list.indexOf(n) >= 0) return n;
    return aliases && has(aliases, n) ? aliases[n] : null;
  }
  var FORMAT_ALIAS = { grapevine: "gv", aa_grapevine: "gv", la_vina: "lv", lavina: "lv", vina: "lv" };
  function cleanTags(v) {
    var list = Array.isArray(v) ? v : str(v).split(/[;\n]/);
    var out = [], seen = {};
    list.forEach(function (t) {
      t = oneLine(t).replace(/;/g, ",").slice(0, 60);
      if (t && !seen[norm(t)]) { seen[norm(t)] = 1; out.push(t); }
    });
    return out.slice(0, 30);
  }
  function customValue(v, field) {
    var type = field && CUSTOM_TYPES.indexOf(field.type) >= 0 ? field.type : "";
    if (type === "yesno") return typeof v === "boolean" ? v : str(v).trim() === "" ? "" : yes(v);
    if (type === "number") { var n = numOrBlank(v); return n === "" ? oneLine(v) : n; }
    if (type === "date") { var d = typeof v === "string" && isISO(v) ? v : parseDate(v, { serial: true }); return d || oneLine(v); }
    if (typeof v === "boolean" || (typeof v === "number" && isFinite(v))) return v;
    return type === "text" || !type ? multiLine(v) : oneLine(v);
  }

  /* raw (the form, an import row, an old backup) → {entry, problems}. Every field is coerced to its
     kind, defaults are filled in, and what follows from other fields is worked out (mileage amount,
     miles from the odometer, nights, the mileage description, books qty × price). Never throws;
     problems are message keys. Normalizing a normalized entry changes nothing. */
  function normalizeEntry(raw, settings) {
    var problems = [];
    try { return { entry: normalizeInner(isObj(raw) ? raw : {}, isObj(settings) ? settings : {}, problems), problems: problems }; }
    catch (err) {
      var e = normalizeInner({}, {}, []);
      return { entry: e, problems: ["expenses.err.unreadable"] };
    }
  }
  function normalizeInner(r, S, problems) {
    var e = {};
    var warn = function (k) { if (problems.indexOf(k) < 0) problems.push(k); };
    e.id = validId(r.id) ? r.id : newId();
    var type = enumOr(r.type, TYPES);
    if (!type) {
      if (str(r.type).trim()) warn("expenses.err.type");
      var c0 = catOf(S, str(r.category));
      type = c0 && TYPES.indexOf(c0.type) >= 0 ? c0.type : "expense";
    }
    e.type = type;
    var money = type === "expense" || type === "mileage";
    var mil = type === "mileage";
    // "I didn't drive" (rode with someone): a trip on record with no miles, no money, nothing to ask
    var noMiles = mil && yes(r.no_miles);
    var date = isISO(r.date) ? r.date : parseDate(r.date);
    if (!date) warn(str(r.date).trim() ? "expenses.err.date" : "expenses.err.date_required");
    e.date = date || "";
    var end = isISO(r.end_date) ? r.end_date : parseDate(r.end_date);
    if (!end && str(r.end_date).trim()) warn("expenses.warn.date_ignored");
    e.end_date = end || "";

    var catId = oneLine(r.category);
    var cat = catOf(S, catId);
    if (cat && cat.type !== type) { warn("expenses.warn.category_type"); cat = null; catId = ""; }
    if (!cat && catId && isObj(S) && arr(S.categories).length) warn("expenses.warn.category_unknown");
    if (!catId) { catId = defaultCategory(S, type); cat = catOf(S, catId); }
    e.category = validId(catId) ? catId : "";
    var tpl = cat && TEMPLATES.indexOf(cat.template) >= 0 ? cat.template : TYPE_TEMPLATE[type];

    e.description = multiLine(r.description);
    var amt = centsOrBlank(r.amount_cents);
    if (amt === "" && str(r.amount).trim() !== "") { var pm = parseMoney(r.amount); if (pm === null) warn("expenses.err.amount"); else amt = pm; }
    if (amt === "" && str(r.amount_cents).trim() !== "") warn("expenses.err.amount");
    if (amt !== "" && amt < 0) { warn("expenses.warn.amount_negative"); amt = -amt; }
    if (amt !== "" && amt > LIMITS.cents) warn("expenses.err.amount_too_large");
    e.amount_cents = amt === "" ? 0 : amt;

    // who pays in the end, and whether anything is asked back
    var funder = oneLine(r.funder);
    if (!funder && money) funder = (cat && cat.default_funder) || (S.defaults && S.defaults.funder) || SELF;
    if (funder && isObj(S) && arr(S.funders).length && !funderOf(S, funder)) warn("expenses.warn.funder_unknown");
    e.funder = validId(funder) ? funder : (money ? SELF : "");
    e.method = oneLine(r.method);
    if (!has(r, "method") && type === "expense") e.method = (S.defaults && S.defaults.method) || "";
    // the store's or the hotel's own number for it: an order, a confirmation, the check you wrote
    e.ref = oneLine(r.ref);
    var cs = enumOr(r.claim_status, CLAIM);
    if (!cs && str(r.claim_status).trim()) warn("expenses.warn.status_unknown");
    if (!money || isSelf(S, e.funder) || noMiles) cs = "none";
    else if (!cs) cs = e.method === DIRECT ? "none" : (cat && cat.default_claim) || (S.defaults && S.defaults.claim_status) || "to_request";
    e.claim_status = cs;
    e.claim_date = money && isISO(r.claim_date) ? r.claim_date : money ? parseDate(r.claim_date) || "" : "";
    e.claim_ref = oneLine(r.claim_ref);
    e.paid_date = money && isISO(r.paid_date) ? r.paid_date : money ? parseDate(r.paid_date) || "" : "";

    ["vendor", "event", "place", "person", "item"].forEach(function (k) { e[k] = oneLine(r[k]); });
    // the kind of service it was for (an id of settings.activities: assemblies, a district meeting, an
    // information table …) and what you did there ("Tech setup", "Attended": the visitor's words)
    var act = oneLine(r.activity);
    e.activity = validId(act) ? act : "";
    e.role = oneLine(r.role);
    var fm = enumOr(r.format, FORMATS, FORMAT_ALIAS);
    if (!fm && str(r.format).trim()) warn("expenses.warn.format_unknown");
    e.format = fm || "";
    var q = numOrBlank(r.quantity);
    if (q !== "" && q < 0) { warn("expenses.warn.quantity_negative"); q = -q; }
    e.quantity = q === "" ? "" : Math.round(Math.min(q, LIMITS.number) * 1000) / 1000;
    var uc = centsOrBlank(r.unit_cost_cents);
    if (uc === "" && str(r.unit_cost).trim() !== "") { var pu = parseMoney(r.unit_cost); if (pu !== null) uc = pu; }
    e.unit_cost_cents = uc === "" ? "" : Math.min(Math.abs(uc), LIMITS.cents);
    e.giveaway = type === "expense" ? (has(r, "giveaway") && r.giveaway !== "" && r.giveaway !== null && r.giveaway !== undefined ? yes(r.giveaway) : !!(cat && cat.giveaway_default)) : false;
    if (type === "giveaway" || type === "stock") e.amount_cents = 0;
    if (type === "expense" && !e.amount_cents && e.quantity !== "" && e.unit_cost_cents !== "" && (tpl === "books" || tpl === "printing" || e.giveaway)) {
      e.amount_cents = Math.round(e.quantity * e.unit_cost_cents);
    }

    // mileage (a trip with no miles keeps none of the numbers: no odometer, no rate, $0)
    var driven = mil && !noMiles;
    e.odometer_start = driven ? numOrBlank(r.odometer_start) : "";
    e.odometer_end = driven ? numOrBlank(r.odometer_end) : "";
    if (driven && e.odometer_start !== "" && e.odometer_end !== "" && e.odometer_end < e.odometer_start) warn("expenses.err.odometer");
    var odo = driven && e.odometer_start !== "" && e.odometer_end !== "" && e.odometer_end >= e.odometer_start;
    e.round_trip = driven ? yes(r.round_trip) : false;
    // how many times the trip was made (3 round trips to a three-day convention): the miles are
    // already the total (the form multiplies; the CSV holds the total); one, blank — or the odometer,
    // which is the whole trip — is kept as ""
    var tr = driven && !odo ? tripCount(r.trips) : 1;
    e.trips = tr > 1 ? tr : "";
    e.no_miles = noMiles;
    var miles = driven ? numOrBlank(r.miles) : "";
    if (odo) miles = tripMiles(0, false, e.odometer_start, e.odometer_end);
    if (miles !== "") { if (miles < 0) { warn("expenses.warn.miles_negative"); miles = -miles; } miles = Math.round(Math.min(miles, 1e6) * 10) / 10; }
    e.miles = miles;
    e.rate = driven ? rateText(r.rate) : "";
    if (driven && str(r.rate).trim() && !e.rate) warn("expenses.warn.rate");
    if (driven && e.rate) e.amount_cents = mileageCents(e.miles || 0, e.rate);
    else if (driven && !e.amount_cents && e.miles) warn("expenses.warn.no_rate");
    if (noMiles) e.amount_cents = 0;
    e.from = oneLine(r.from);
    e.to = oneLine(r.to);
    if (mil && !e.description) e.description = [e.from, e.to].filter(Boolean).join(" → ") || e.event;

    var nights = intOrBlank(r.nights);
    if (tpl === "lodging" && e.date && e.end_date && e.end_date >= e.date) nights = daysBetween(e.date, e.end_date);
    e.nights = nights === "" ? "" : Math.max(0, nights);
    var att = intOrBlank(r.attendees);
    e.attendees = att === "" ? "" : Math.max(0, att);

    // subscriptions
    e.sub_product = enumOr(r.sub_product, SUB_PRODUCTS) || "";
    var term = intOrBlank(r.sub_term);
    e.sub_term = term === "" ? "" : Math.max(0, Math.min(term, 1200));
    e.sub_start = isISO(r.sub_start) ? r.sub_start : parseDate(r.sub_start) || "";
    e.sub_kind = enumOr(r.sub_kind, SUB_KINDS) || "";
    var rp = enumOr(r.repaid, REPAID) || "";
    if (!rp && money && (e.sub_kind === "helped" || isPerson(S, e.funder))) rp = "owed";
    e.repaid = rp;

    e.receipt = enumOr(r.receipt, RECEIPT) || "none";
    e.receipt_ref = oneLine(r.receipt_ref);
    e.tags = cleanTags(r.tags);
    e.notes = multiLine(r.notes);
    var custom = {};
    if (isObj(r.custom)) {
      Object.keys(r.custom).forEach(function (k) {
        if (!validId(k)) return;
        var v = r.custom[k];
        if (v === null || v === undefined || (typeof v === "string" && v.trim() === "")) return;
        var val = customValue(v, findById(S.custom_fields, k));
        if (val !== "") custom[k] = val;
      });
    }
    e.custom = custom;
    var now = nowISO();
    e.created = validStamp(r.created) ? r.created : now;
    e.updated = validStamp(r.updated) ? r.updated : e.created;
    e.example = r.example === true;
    // one key order for every entry (so two copies of an entry compare equal as JSON)
    var out = {};
    Object.keys(FIELDS).forEach(function (k) { out[k] = e[k]; });
    return out;
  }

  /* The form's check before saving → [{field, key}] (an empty list: fine to save). */
  function validateEntry(entry, settings) {
    var e = isObj(entry) ? entry : {}, S = isObj(settings) ? settings : {}, out = [];
    var add = function (field, key) { out.push({ field: field, key: key }); };
    if (TYPES.indexOf(e.type) < 0) add("type", "expenses.err.type");
    if (!e.date) add("date", "expenses.err.date_required");
    else if (!isISO(e.date)) add("date", "expenses.err.date");
    if (e.end_date && (!isISO(e.end_date) || (isISO(e.date) && e.end_date < e.date))) add("end_date", "expenses.err.end_before_start");
    if (!e.category) add("category", "expenses.err.category_required");
    else if (!catOf(S, e.category)) add("category", "expenses.err.category_unknown");
    if ((e.type === "expense" || e.type === "received") && !str(e.description).trim()) add("description", "expenses.err.description_required");
    var a = e.amount_cents;
    if (typeof a !== "number" || !Number.isInteger(a) || a < 0) add("amount_cents", "expenses.err.amount");
    else if (a > LIMITS.cents) add("amount_cents", "expenses.err.amount_too_large");
    if (e.type === "mileage" && !e.no_miles) {
      if (e.odometer_start !== "" && e.odometer_end !== "" && e.odometer_end !== undefined && Number(e.odometer_end) < Number(e.odometer_start)) add("odometer_end", "expenses.err.odometer");
      else if (!(Number(e.miles) > 0)) add("miles", "expenses.err.miles_required");
    }
    if (e.activity && arr(S.activities).length && !activityOf(S, e.activity)) add("activity", "expenses.err.activity_unknown");
    if ((e.type === "giveaway" || e.type === "stock") && !(Number(e.quantity) > 0)) add("quantity", "expenses.err.quantity_required");
    if (e.type === "expense" || e.type === "mileage") {
      if (!e.funder) add("funder", "expenses.err.funder_required");
      else if (!funderOf(S, e.funder)) add("funder", "expenses.err.funder_unknown");
    } else if (e.funder && !funderOf(S, e.funder)) add("funder", "expenses.err.funder_unknown");
    if (e.claim_date && e.paid_date && isISO(e.claim_date) && isISO(e.paid_date) && e.paid_date < e.claim_date) add("paid_date", "expenses.err.paid_before_claim");
    arr(S.custom_fields).forEach(function (f) {
      if (!isObj(f) || !isObj(e.custom) || !has(e.custom, f.id)) return;
      var v = e.custom[f.id];
      if (f.type === "number" && typeof v !== "number") add("custom:" + f.id, "expenses.err.custom_number");
      if (f.type === "date" && !isISO(v)) add("custom:" + f.id, "expenses.err.custom_date");
      if (f.type === "choice" && arr(f.options).length && arr(f.options).indexOf(v) < 0) add("custom:" + f.id, "expenses.err.custom_choice");
    });
    return out;
  }

  /* ------------------------------------------------------------------ what follows from an entry */
  function isMoney(e) { return e.type === "expense" || e.type === "mileage"; }
  // received > 0; expense and mileage < 0; giveaway and stock 0
  function signedCents(e) { var a = Number(e && e.amount_cents) || 0; return e.type === "received" ? a : isMoney(e) ? -a : 0; }
  // money that left my pocket (paid by the funder directly is not)
  function isSpent(e) { return isMoney(e) && e.method !== DIRECT; }
  // …and nobody pays it back: self-supported, not asked, denied, or forgiven (a purchase made for a
  // person who pays it back is theirs, even when it was left on "me")
  function isSelfFunded(S, e) {
    if (e.repaid === "forgiven") return true;
    if (e.sub_kind === "helped" && e.person && isSelf(S, e.funder)) return false;
    return isSelf(S, e.funder) || e.claim_status === "none" || e.claim_status === "denied";
  }
  function isClaimed(e) { return isMoney(e) && e.method !== DIRECT && CLAIMED.indexOf(e.claim_status) >= 0 && e.repaid !== "forgiven"; }
  // A claim as it stood at the end of the day `to` ("" or left out: as it is now — see MONEY OWED): settled when
  // marked paid or repaid on or before that day (a blank paid_date can't say: settled); one paid later was still
  // asked for then ("submitted") — and one asked for later (its claim_date after that day, paid or still
  // submitted) was not yet asked for ("to_request"), so marking it paid never moves it between the two.
  function settledOn(e, to) {
    return (e.claim_status === "paid" || e.repaid === "repaid") && (!to || !isISO(e.paid_date) || e.paid_date <= to);
  }
  function statusOn(e, to) {
    var s = e.claim_status;
    if (!to || settledOn(e, to)) return s;
    if (s === "paid") s = "submitted";
    return s === "submitted" && isISO(e.claim_date) && e.claim_date > to ? "to_request" : s;
  }
  function subEnd(e) { return e && isISO(e.sub_start) && Number(e.sub_term) > 0 ? addMonths(e.sub_start, e.sub_term) : ""; }
  function inRange(e, o) {
    o = o || {};
    if (!o.from && !o.to) return true;
    if (!isISO(e.date)) return false;
    return (!o.from || e.date >= o.from) && (!o.to || e.date <= o.to);
  }
  // What a balance on the day o.to counts: everything dated by then, and what was paid back by then though it is dated
  // later (a booking has the date of the stay) or not at all: its check is in the money received, and must not look
  // like money for another request.
  function countsBy(e, o) {
    return inRange(e, o) || (!!o && !o.from && isISO(o.to) && isMoney(e) && isISO(e.paid_date) && settledOn(e, o.to));
  }
  function list(entries) { return arr(entries).filter(isObj); }
  function qty(e) { var q = Number(e.quantity); return isFinite(q) && q > 0 ? q : 0; }
  // a magazine subscription: an expense in a category of the "subscription" template, or one that has
  // a subscription's own fields (an import into some other category)
  function isSub(S, e) {
    return !!e && e.type === "expense" && (templateOf(S, e) === "subscription" || !!e.sub_kind || !!e.sub_product || !!subEnd(e));
  }
  // how many things an entry stands for: its quantity (books, copies, 10 gift subscriptions at once);
  // a subscription without one is one
  function itemsOf(S, e) { return qty(e) || (isSub(S, e) ? 1 : 0); }
  // the order of a settings list (ids), for totals shown in the visitor's own order
  function orderOf(S, key) { return arr(isObj(S) ? S[key] : null).filter(isObj).slice().sort(byOrder).map(function (x) { return x.id; }); }
  function byListOrder(order) {
    return function (a, b) {
      var ia = a.id === "" ? 2e9 : order.indexOf(a.id), ib = b.id === "" ? 2e9 : order.indexOf(b.id);
      if (ia < 0) ia = 1e9; if (ib < 0) ib = 1e9;
      return ia - ib || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
    };
  }

  /* ------------------------------------------------------------------ the summary */
  /* Totals for a period (opts.from / opts.to, inclusive; either may be left out):
     spent = expenses + mileage I paid (not "direct") = self (nobody pays it back) + claimable (asked
     back: to_request / submitted / paid); owed = what funders still owe at the period's END — a balance,
     so everything up to opts.to counts (funderBalances, peopleOwed): a hotel claimed in December and paid
     back in January is settled in January's view, not money "you hold" — and still owed in December's, even once
     it is marked paid (its paid_date is after December: statusOn).
     by_category: [{id, cents, count, items (books, copies, subscriptions bought: itemsOf),
     giveaway_cents (the part bought to give away)}], the largest first. by_activity: per service
     activity, in the settings' order ("" = none, last): {id, count, cents (spent), miles,
     mileage_cents, trips (times driven, or ridden along), no_miles (trips with no miles)}.
     trips: every trip of the period (a "rode with someone" one included). */
  function summary(entries, settings, opts) {
    var S = isObj(settings) ? settings : {};
    opts = opts || {};
    var r = { count: 0, spent_cents: 0, self_cents: 0, claimable_cents: 0, direct_cents: 0, received_cents: 0, owed_cents: 0,
      miles: 0, mileage_cents: 0, trips: 0, items_given: 0, items_bought: 0, items_received: 0, items_on_hand: 0, by_category: [], by_month: [],
      by_activity: [] };
    var cats = {}, months = {}, acts = {};
    var month = function (ym) { return months[ym] || (months[ym] = { ym: ym, spent: 0, received: 0 }); };
    var activity = function (id) { return acts[id] || (acts[id] = { id: id, count: 0, cents: 0, miles: 0, mileage_cents: 0, trips: 0, no_miles: 0 }); };
    list(entries).forEach(function (e) {
      if (!inRange(e, opts)) return;
      r.count += 1;
      var a = Number(e.amount_cents) || 0;
      var ym = isISO(e.date) ? e.date.slice(0, 7) : "";
      var ac = isMoney(e) ? activity(e.activity || "") : null;
      if (ac) ac.count += 1;
      if (e.type === "mileage") {
        r.miles += Number(e.miles) || 0; r.mileage_cents += a; r.trips += tripCount(e.trips);
        ac.miles += Number(e.miles) || 0; ac.mileage_cents += a; ac.trips += tripCount(e.trips);
        if (e.no_miles) ac.no_miles += 1;
      }
      if (isMoney(e) && e.method === DIRECT) r.direct_cents += a;
      if (isSpent(e)) {
        r.spent_cents += a;
        ac.cents += a;
        if (isSelfFunded(S, e)) r.self_cents += a; else r.claimable_cents += a;
        var c = cats[e.category] || (cats[e.category] = { id: e.category, cents: 0, count: 0, items: 0, giveaway_cents: 0 });
        c.cents += a; c.count += 1; c.items += itemsOf(S, e);
        if (e.type === "expense" && e.giveaway) c.giveaway_cents += a;
        if (ym) month(ym).spent += a;
      } else if (e.type === "received") {
        r.received_cents += a;
        if (ym) month(ym).received += a;
      } else if (e.type === "giveaway") r.items_given += qty(e);
      else if (e.type === "stock") r.items_received += qty(e);
      if (e.type === "expense" && e.giveaway) r.items_bought += qty(e);
    });
    r.miles = Math.round(r.miles * 10) / 10;
    r.owed_cents = owedOn(entries, S, opts.to);
    inventory(entries, { to: opts.to }).forEach(function (it) { if (it.on_hand > 0) r.items_on_hand += it.on_hand; });
    r.items_on_hand = Math.round(r.items_on_hand * 1000) / 1000;
    r.by_category = Object.keys(cats).map(function (k) { var c = cats[k]; c.items = Math.round(c.items * 1000) / 1000; return c; })
      .sort(function (a, b) { return b.cents - a.cents || b.count - a.count || (a.id < b.id ? -1 : 1); });
    // the activities with a trip or money in the period ("" — none chosen — only when it has some)
    r.by_activity = Object.keys(acts).map(function (k) { var x = acts[k]; x.miles = Math.round(x.miles * 10) / 10; return x; })
      .filter(function (x) { return x.id !== "" || x.cents || x.miles || x.trips; })
      .sort(byListOrder(orderOf(S, "activities")));
    // every month from the first to the last one with money (gaps shown as 0), at most 20 years
    var keys = Object.keys(months).sort();
    if (keys.length) {
      var y = +keys[0].slice(0, 4), m = +keys[0].slice(5, 7), last = keys[keys.length - 1];
      for (var n = 0; n < 240; n++) {
        var k = y + "-" + pad2(m);
        r.by_month.push(month(k));
        if (k >= last) break;
        m += 1; if (m > 12) { m = 1; y += 1; }
      }
    }
    return r;
  }

  // what is still owed at the end of the day `to` ("" or left out: as it is now): each funder's open balance, and each person's
  function owedOn(entries, S, to) {
    var c = 0, upTo = { to: to };
    funderBalances(entries, S, upTo).forEach(function (b) { if (b.balance_cents < 0) c -= b.balance_cents; });
    peopleOwed(entries, S, upTo).forEach(function (p) { if (!p.funder) c += p.owed_cents; }); // helped purchases left on "me"
    return c;
  }

  /* Is every request dated up to the day `to` marked paid (or repaid) by `today`? Then what was still owed that day (owedOn)
     was paid back since. Only the visitor's own marks say so, whoever pays: money received can't tell which request it was
     for — one of January's can be for January's own, and one of December's for a hotel still ahead. */
  function settledSince(entries, S, to, today) {
    return list(entries).every(function (e) {
      if (!inRange(e, { to: to })) return true;
      if (e.funder && !isSelf(S, e.funder)) return !isClaimed(e) || settledOn(e, today);
      return !(isMoney(e) && e.sub_kind === "helped" && e.person && e.repaid !== "forgiven") || (e.repaid === "repaid" && settledOn(e, today)); // (a helped purchase left on "me")
    });
  }

  /* Per funder (not "me"), in the settings' order: what was asked of them, by status, what they sent,
     and the balance (see "MONEY OWED" at the top): < 0 they owe you, > 0 you hold their money. With range.to,
     each claim counts as it stood at the end of that day (statusOn: paid after it = still submitted then). */
  function funderBalances(entries, settings, range) {
    var S = isObj(settings) ? settings : {};
    var rows = {}, to = range && isISO(range.to) ? range.to : "";
    var row = function (id) {
      if (!rows[id]) {
        var f = funderOf(S, id);
        rows[id] = { funder: id, kind: f ? f.kind : "other", claimed_cents: 0, to_request_cents: 0, submitted_cents: 0, paid_cents: 0,
          denied_cents: 0, received_cents: 0, settled_cents: 0, balance_cents: 0, count: 0 };
      }
      return rows[id];
    };
    list(entries).forEach(function (e) {
      if (!e.funder || isSelf(S, e.funder) || !countsBy(e, range)) return;
      var a = Number(e.amount_cents) || 0;
      if (e.type === "received") { var x = row(e.funder); x.received_cents += a; x.count += 1; return; }
      if (!isMoney(e) || e.method === DIRECT) return;
      var y = row(e.funder);
      y.count += 1;
      if (e.claim_status === "denied") y.denied_cents += a;
      if (!isClaimed(e)) return;
      y.claimed_cents += a;
      y[statusOn(e, to) + "_cents"] += a;
      if (settledOn(e, to)) y.settled_cents += a;
    });
    var order = arr(S.funders).slice().sort(byOrder).map(function (f) { return f.id; });
    return Object.keys(rows).sort(function (a, b) {
      var ia = order.indexOf(a), ib = order.indexOf(b);
      if (ia < 0) ia = 1e9; if (ib < 0) ib = 1e9;
      return ia - ib || (a < b ? -1 : a > b ? 1 : 0);
    }).map(function (id) {
      var r = rows[id];
      r.balance_cents = Math.max(r.received_cents, r.settled_cents) - r.claimed_cents;
      return r;
    });
  }

  /* People who owe you: helped purchases (a subscription bought for someone who pays you back) and
     anything charged to a funder of kind "person", minus what they paid back. The same rule as
     funderBalances. [{funder, owed_cents, claimed_cents, received_cents, settled_cents, entries}] —
     entries = the ones still open (not repaid / forgiven), oldest first. */
  function peopleOwed(entries, settings, range) {
    var S = isObj(settings) ? settings : {};
    var all = list(entries), to = range && isISO(range.to) ? range.to : "";
    var people = {};
    all.forEach(function (e) {
      if (!e.funder || isSelf(S, e.funder)) return;
      if (isPerson(S, e.funder) || (isMoney(e) && e.sub_kind === "helped")) people[e.funder] = 1;
    });
    // a helped purchase left on "me" with a person's name: grouped by the name
    var byName = {};
    all.forEach(function (e) {
      if (isMoney(e) && e.sub_kind === "helped" && isSelf(S, e.funder) && e.person && e.repaid !== "forgiven" && countsBy(e, range)) {
        var k = norm(e.person), g = byName[k] || (byName[k] = { funder: "", person: e.person, claimed_cents: 0, received_cents: 0, settled_cents: 0, open: [] });
        g.claimed_cents += e.amount_cents;
        if (e.repaid === "repaid" && settledOn(e, to)) g.settled_cents += e.amount_cents; else g.open.push(e);
      }
    });
    all.forEach(function (e) {
      if (e.type === "received" && (!e.funder || isSelf(S, e.funder)) && e.person && byName[norm(e.person)] && inRange(e, range)) byName[norm(e.person)].received_cents += e.amount_cents;
    });
    var out = [];
    funderBalances(all, S, range).forEach(function (b) {
      if (!people[b.funder] || b.balance_cents >= 0) return;
      var f = funderOf(S, b.funder);
      out.push({ funder: b.funder, person: f ? label(f.name) : b.funder, owed_cents: -b.balance_cents, claimed_cents: b.claimed_cents,
        received_cents: b.received_cents, settled_cents: b.settled_cents,
        entries: all.filter(function (e) { return e.funder === b.funder && isClaimed(e) && !settledOn(e, to) && inRange(e, range); }).sort(byDate) });
    });
    Object.keys(byName).forEach(function (k) {
      var g = byName[k], owed = g.claimed_cents - Math.max(g.received_cents, g.settled_cents);
      if (owed > 0) out.push({ funder: "", person: g.person, owed_cents: owed, claimed_cents: g.claimed_cents, received_cents: g.received_cents, settled_cents: g.settled_cents, entries: g.open.sort(byDate) });
    });
    return out.sort(function (a, b) { return b.owed_cents - a.owed_cents; });
  }
  function byDate(a, b) { return a.date < b.date ? -1 : a.date > b.date ? 1 : (a.created < b.created ? -1 : a.created > b.created ? 1 : 0); }

  /* Money a person paid back (a "received" entry from a funder of kind person) settles what you bought
     for them: the ids of their open purchases (not yet repaid or paid) that the money not matched yet
     covers, oldest first — stopping at the first one it does not cover. The page marks those repaid,
     so a helped subscription stops saying "To request" once the repayment is recorded. */
  function settleRepayments(entries, settings, funder) {
    var S = isObj(settings) ? settings : {};
    if (!funder || !isPerson(S, funder)) return [];
    var all = list(entries).filter(function (e) { return e.funder === funder; });
    var credit = 0;
    all.forEach(function (e) {
      var a = Number(e.amount_cents) || 0;
      if (e.type === "received") credit += a;
      else if (isClaimed(e) && (e.claim_status === "paid" || e.repaid === "repaid")) credit -= a;
    });
    var out = [];
    all.filter(function (e) { return isClaimed(e) && e.repaid !== "repaid" && e.claim_status !== "paid"; }).sort(byDate).some(function (e) {
      var a = Number(e.amount_cents) || 0;
      if (a > credit) return true;
      credit -= a;
      out.push(e.id);
      return false;
    });
    return out;
  }

  /* Literature to carry the message: per item (title + format; case and spaces don't matter)
     bought (purchases marked "to give away"), received at no cost (stock), given away, on hand
     (can go below 0: flagged `negative`), what the purchases cost, and where it was given.
     opts.to: stock as of that day. */
  function inventory(entries, opts) {
    opts = opts || {};
    var items = {};
    list(entries).forEach(function (e) {
      var buy = e.type === "expense" && e.giveaway;
      if (!buy && e.type !== "stock" && e.type !== "giveaway") return;
      if (opts.to && isISO(e.date) && e.date > opts.to) return;
      if (opts.from && (!isISO(e.date) || e.date < opts.from)) return;
      var key = itemKey(e.item) + "|" + (e.format || "");
      var it = items[key] || (items[key] = { key: key, item: oneLine(e.item), format: e.format || "", bought_qty: 0, received_qty: 0, given_qty: 0,
        on_hand: 0, cost_cents: 0, avg_unit_cents: 0, events: [], negative: false, first_date: e.date, last_date: e.date, _ev: {} });
      var q = qty(e);
      if (buy) { it.bought_qty += q; it.cost_cents += Number(e.amount_cents) || 0; }
      else if (e.type === "stock") it.received_qty += q;
      else {
        it.given_qty += q;
        var ek = norm(e.event);
        var ev = it._ev[ek] || (it._ev[ek] = { event: oneLine(e.event), qty: 0 });
        ev.qty += q;
      }
      if (e.date && (!it.first_date || e.date < it.first_date)) it.first_date = e.date;
      if (e.date && e.date > it.last_date) it.last_date = e.date;
    });
    var coll = collator();
    return Object.keys(items).map(function (k) {
      var it = items[k];
      var r3 = function (n) { return Math.round(n * 1000) / 1000; };
      it.bought_qty = r3(it.bought_qty); it.received_qty = r3(it.received_qty); it.given_qty = r3(it.given_qty);
      it.on_hand = r3(it.bought_qty + it.received_qty - it.given_qty);
      it.negative = it.on_hand < 0;
      it.avg_unit_cents = it.bought_qty > 0 ? Math.round(it.cost_cents / it.bought_qty) : 0;
      it.events = Object.keys(it._ev).map(function (x) { return it._ev[x]; }).sort(function (a, b) { return b.qty - a.qty || coll(a.event, b.event); });
      delete it._ev;
      return it;
    }).sort(function (a, b) { return coll(a.item, b.item) || (a.format < b.format ? -1 : a.format > b.format ? 1 : 0); });
  }

  /* The giveaways of a period (range.from / range.to; either may be left out) — the Giveaways view.
     Per item (title + format, as inventory): what was on hand at the start (everything before
     `from`), bought / received / given in the period, and on hand at its end = start + bought +
     received − given (so the columns add up), what the period's purchases cost (avg_unit_cents: the
     period's, else the earlier one), where it was given. An item with nothing on hand at the start
     and nothing in the period is left out.
     → {items: [{key, item, format, start, bought_qty, received_qty, given_qty, on_hand, negative,
        cost_cents, avg_unit_cents, events}], totals: {start, bought, received, given, on_hand,
        cost_cents, by_format: {gv | lv | other | none: {start, bought, received, given, on_hand}}}} */
  function giveawayLedger(entries, range) {
    range = range || {};
    var before = {}, during = {};
    if (isISO(range.from)) inventory(entries, { to: addDays(range.from, -1) }).forEach(function (it) { before[it.key] = it; });
    inventory(entries, { from: range.from, to: range.to }).forEach(function (it) { during[it.key] = it; });
    var r3 = function (n) { return Math.round(n * 1000) / 1000; };
    var keys = Object.keys(before).concat(Object.keys(during).filter(function (k) { return !has(before, k); }));
    var items = [];
    keys.forEach(function (k) {
      var b = before[k], p = during[k], start = b ? b.on_hand : 0;
      if (!p && !start) return;
      // (the item's name as first written: "Grapevine" stays "Grapevine" when "GRAPEVINE" is given later)
      var it = { key: k, item: (b || p).item, format: (b || p).format, start: start, bought_qty: p ? p.bought_qty : 0,
        received_qty: p ? p.received_qty : 0, given_qty: p ? p.given_qty : 0, on_hand: 0, negative: false, cost_cents: p ? p.cost_cents : 0,
        avg_unit_cents: p && p.avg_unit_cents ? p.avg_unit_cents : b ? b.avg_unit_cents : 0, events: p ? p.events : [] };
      it.on_hand = r3(start + it.bought_qty + it.received_qty - it.given_qty);
      it.negative = it.on_hand < 0;
      items.push(it);
    });
    var coll = collator();
    items.sort(function (a, b) { return coll(a.item, b.item) || (a.format < b.format ? -1 : a.format > b.format ? 1 : 0); });
    var sums = function () { return { start: 0, bought: 0, received: 0, given: 0, on_hand: 0 }; };
    var totals = Object.assign(sums(), { cost_cents: 0, by_format: {} });
    items.forEach(function (it) {
      var f = it.format || "none", t = totals.by_format[f] || (totals.by_format[f] = sums());
      [totals, t].forEach(function (x) {
        x.start += it.start; x.bought += it.bought_qty; x.received += it.received_qty; x.given += it.given_qty; x.on_hand += it.on_hand;
      });
      totals.cost_cents += it.cost_cents;
    });
    [totals].concat(Object.keys(totals.by_format).map(function (f) { return totals.by_format[f]; })).forEach(function (x) {
      ["start", "bought", "received", "given", "on_hand"].forEach(function (k) { x[k] = r3(x[k]); });
    });
    return { items: items, totals: totals };
  }

  /* What was given at each event (the Giveaways view, the service report), newest first:
     [{event, first_date, last_date, total_qty, count, items: [{item, format, qty}]}] */
  function eventGiveaways(entries, range) {
    var evs = {};
    list(entries).forEach(function (e) {
      if (e.type !== "giveaway" || !inRange(e, range)) return;
      var k = norm(e.event);
      var ev = evs[k] || (evs[k] = { event: oneLine(e.event), first_date: e.date, last_date: e.date, total_qty: 0, count: 0, items: [], _it: {} });
      var q = qty(e);
      ev.total_qty += q; ev.count += 1;
      if (e.date < ev.first_date) ev.first_date = e.date;
      if (e.date > ev.last_date) ev.last_date = e.date;
      var ik = itemKey(e.item) + "|" + (e.format || "");
      var it = ev._it[ik] || (ev._it[ik] = { item: oneLine(e.item), format: e.format || "", qty: 0 });
      it.qty += q;
    });
    return Object.keys(evs).map(function (k) {
      var ev = evs[k];
      ev.items = Object.keys(ev._it).map(function (x) { return ev._it[x]; }).sort(function (a, b) { return b.qty - a.qty; });
      delete ev._it;
      return ev;
    }).sort(function (a, b) { return a.last_date < b.last_date ? 1 : a.last_date > b.last_date ? -1 : 0; });
  }

  /* ------------------------------------------------------------------ subscriptions */
  // the magazine of a subscription product: gv_print / gv_online / gv_complete → "gv", lv_* → "lv",
  // "other" → "other", none → ""
  function magazineOf(product) { var p = str(product); return /^gv_/.test(p) ? "gv" : /^lv_/.test(p) ? "lv" : p ? "other" : ""; }
  // Subscriptions that follow one another: the same person (case, accents and spaces aside) and the same
  // magazine — Grapevine print renewed as print + online is still the Grapevine subscription; with no
  // person, the same kind too (your own, the group's).
  function subKey(e) { return norm(e.person) + "|" + magazineOf(e.sub_product) + "|" + (e.person ? "" : e.sub_kind); }
  // …but a gift with no name (anonymity: the name is optional) is not one of a line by its name: ten
  // unnamed gifts over a year are ten gifts, not renewals of one another (your own and the group's
  // subscription need no name to be the same one). It is renewed by a continuation: see subscriptions().
  function subChains(e) { return !!norm(e.person) || e.sub_kind === "self" || e.sub_kind === "group"; }
  function subStart(e) { return isISO(e.sub_start) ? e.sub_start : isISO(e.date) ? e.date : ""; }
  // the earlier of two subscriptions: by start, then by id (so a choice between equals is always the same)
  function subBefore(a, b) { var x = subStart(a), y = subStart(b); return x < y || (x === y && a.id < b.id); }

  /* Every subscription (isSub) and where it stands on `today` — the Subscriptions list, its counts, the
     renewal reminders and the calendar file. status:
       renewed  a later one follows it — taken care of, whatever its end. One with a name (or your own,
                or the group's): the next one for the same person and magazine, started after it
                ("Record the renewal", or a new gift); two that start on the same day (two gifts to
                "Carry the Message") don't renew each other. One with no name: another with no name, of
                the same magazine and kind, that starts the day it ends (what "Record the renewal"
                writes) — or, failing that, the earliest that starts after it ended (a renewal recorded
                late starts on the day it is recorded). Each of those renews only one, so unnamed gifts
                that overlap (ten given over a year) never renew one another.
       no_end   no start or no term to work the end out from
       ended    it ended before today and nothing followed it
       ending   it ends within `days` (the reminder setting; 60 by default)
       active   it ends later than that
     → [{entry, id, person, kind, product, magazine, qty (≥ 1: itemsOf), start, term, end, days_left (null
        without an end), upcoming (it starts after today), status, renewed_by (the id that follows)}],
     what to act on first: ending (soonest first), ended (latest first), active (soonest first), no_end,
     renewed (latest first). */
  function subscriptions(entries, settings, today, days) {
    var S = isObj(settings) ? settings : {};
    days = Number(days) >= 0 ? Number(days) : 60;
    var day = isISO(today) ? today : todayISO();
    var subs = list(entries).filter(function (e) { return isSub(S, e); });
    // after[i]: the subscription that renews subs[i] (null: none)
    var groups = {}, after = subs.map(function () { return null; });
    subs.forEach(function (e) { if (subChains(e)) { var k = subKey(e); (groups[k] = groups[k] || []).push(e); } });
    subs.forEach(function (e, i) {
      if (!subChains(e)) return;
      var start = subStart(e);
      groups[subKey(e)].forEach(function (x) {
        if (x !== e && subStart(x) > start && (!after[i] || subBefore(x, after[i]))) after[i] = x;
      });
    });
    // The ones with no name (and an end), the soonest end first: every exact continuation is matched
    // before any late one, and a subscription that renews one is not offered to the next.
    var loose = subs.map(function (e, i) { return i; }).filter(function (i) { return !subChains(subs[i]) && !!subEnd(subs[i]); })
      .sort(function (i, j) {
        var a = subEnd(subs[i]), b = subEnd(subs[j]);
        return a < b ? -1 : a > b ? 1 : subBefore(subs[i], subs[j]) ? -1 : subBefore(subs[j], subs[i]) ? 1 : 0;
      });
    var taken = subs.map(function () { return false; });
    var looseKey = function (e) { return magazineOf(e.sub_product) + "|" + e.sub_kind; };
    [true, false].forEach(function (exact) {
      loose.forEach(function (i) {
        if (after[i]) return;
        var e = subs[i], end = subEnd(e), hit = -1;
        subs.forEach(function (x, j) {
          var s = subStart(x);
          if (j === i || taken[j] || subChains(x) || looseKey(x) !== looseKey(e) || !s || (exact ? s !== end : s <= end)) return;
          if (hit < 0 || subBefore(x, subs[hit])) hit = j;
        });
        if (hit >= 0) { after[i] = subs[hit]; taken[hit] = true; }
      });
    });
    var RANK = { ending: 0, ended: 1, active: 2, no_end: 3, renewed: 4 };
    return subs.map(function (e, i) {
      var start = subStart(e), end = subEnd(e), next = after[i];
      var left = end ? daysBetween(day, end) : null;
      var status = next ? "renewed" : !end ? "no_end" : left < 0 ? "ended" : left <= days ? "ending" : "active";
      return { entry: e, id: e.id, person: e.person, kind: e.sub_kind || "", product: e.sub_product || "", magazine: magazineOf(e.sub_product),
        qty: itemsOf(S, e), start: start, term: e.sub_term, end: end, days_left: left, upcoming: !!start && start > day, status: status,
        renewed_by: next ? next.id : "" };
    }).sort(function (a, b) {
      var r = RANK[a.status] - RANK[b.status];
      if (r) return r;
      var dir = a.status === "ended" || a.status === "renewed" ? -1 : 1, x = a.end || a.start, y = b.end || b.start;
      return (x < y ? -1 : x > y ? 1 : 0) * dir || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
    });
  }

  /* The renewal reminders (Summary): the subscriptions nothing has renewed that end between 30 days ago
     and `days` from today, soonest first. [{entry, sub_end, days_left}] */
  function renewals(entries, today, days) {
    days = Number(days) >= 0 ? Number(days) : 60;
    return subscriptions(entries, null, today, days).filter(function (s) {
      return s.status !== "renewed" && s.days_left !== null && s.days_left >= -30 && s.days_left <= days;
    }).map(function (s) { return { entry: s.entry, sub_end: s.end, days_left: s.days_left }; }).sort(function (a, b) { return a.days_left - b.days_left; });
  }

  /* The counts of the Subscriptions view and the report. In the period (`range`, by the date it was
     bought; qty counts — 10 gifts at once are 10): bought (every kind), gifted (kind "gift"), by_kind
     {gift, helped, group, self, "" (not said)}, by_magazine and gifted_by_magazine {gv, lv, other, ""}.
     On today, whatever the period: running (started and not ended — a renewed one still running too),
     ending (soon, not renewed), ended (not renewed), renewed. subs: subscriptions(…). */
  function subscriptionCounts(subs, range) {
    var r = { bought: 0, gifted: 0, by_kind: {}, by_magazine: {}, gifted_by_magazine: {}, running: 0, ending: 0, ended: 0, renewed: 0 };
    var add = function (o, k, n) { o[k] = (o[k] || 0) + n; };
    arr(subs).forEach(function (s) {
      if (!isObj(s) || !isObj(s.entry)) return;
      var n = Number(s.qty) > 0 ? Number(s.qty) : 1;
      if (inRange(s.entry, range)) {
        r.bought += n;
        add(r.by_kind, s.kind || "", n);
        add(r.by_magazine, s.magazine || "", n);
        if (s.kind === "gift") { r.gifted += n; add(r.gifted_by_magazine, s.magazine || "", n); }
      }
      if (s.status === "ending") r.ending += n;
      else if (s.status === "ended") r.ended += n;
      else if (s.status === "renewed") r.renewed += n;
      if (!s.upcoming && s.end && s.days_left !== null && s.days_left >= 0) r.running += n;
    });
    return r;
  }

  /* The renewal reminders as a calendar file (iCalendar, RFC 5545) for the visitor's own calendar
     app: one all-day event on the end date of each subscription still to renew (ending or active, not
     ended yet), with an alarm at 9 AM `opts.days` days before (the reminder setting) — or, for one that
     ends sooner than that ("Ending soon" already), at 9 AM tomorrow (on its last day when that is
     tomorrow), and none for one that ends today: never an alarm already past (a calendar skips it, or
     rings it the moment the file is opened).
     One UID per line of renewals: the first subscription's id (renewed_by walked back), so a newer file
     moves that event to the renewal's end date instead of adding a second one (SEQUENCE: how many
     renewals came since the first), and a changed date moves it too. Made in the browser and saved
     where the visitor saves it; the names are the ones typed (first name, last initial). opts: {days,
     lang, strings (the page's: subs.ics_*, sub_product.*, sub_kind.*), url (the Tracker, named in each
     event), now (a Date: DTSTAMP)}. subs: subscriptions(…) — all of them (the renewed ones carry the
     line back to its first; only the ones to renew become events). → the file's text: CRLF, lines
     folded at 75 octets. */
  function subscriptionsICS(subs, opts) {
    opts = opts || {};
    var strings = opts.strings, lang = langOf(opts.lang), days = dayCount(opts.days, 60);
    // (a Date from another window or vm context is not `instanceof` this one's: its methods tell)
    var now = opts.now && typeof opts.now.getTime === "function" && !isNaN(opts.now.getTime()) ? opts.now : new Date();
    var stamp = now.toISOString().replace(/[-:]/g, "").replace(/\.\d+Z$/, "Z");
    // 9 AM, `lead` days before the (all-day) end date: (lead − 1) days and 15 hours before its midnight;
    // 9 AM on the day itself for a lead of 0
    var trigger = function (lead) { return lead >= 1 ? "-P" + (lead > 1 ? (lead - 1) + "D" : "") + "T15H" : "PT9H"; };
    // who renews whom (renewed_by, read backwards): the line of renewals each one closes
    var all = arr(subs).filter(function (s) { return isObj(s) && validId(str(s.id)); }), byId = {}, before = {};
    all.forEach(function (s) { byId[s.id] = s; });
    all.forEach(function (s) {
      var n = str(s.renewed_by);
      if (n && byId[n] && n !== s.id) (before[n] = before[n] || []).push(s);
    });
    var earliest = function (a, b) { var x = str(a.start), y = str(b.start); return x < y ? -1 : x > y ? 1 : a.id < b.id ? -1 : a.id > b.id ? 1 : 0; };
    // → {id: the first one's id, seq: how many renewals since}; when two were renewed by one (two gifts
    // to the same place, renewed as one), the earlier one's line
    var lineOf = function (s) {
      var cur = s, seq = 0, seen = {};
      while (before[cur.id] && !seen[cur.id] && seq < 1200) { seen[cur.id] = 1; cur = before[cur.id].slice().sort(earliest)[0]; seq += 1; }
      return { id: cur.id, seq: seq };
    };
    var lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//NETA 65 Grapevine La Vina//Tracker " + VERSION + "//" + lang.toUpperCase(),
      "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:" + icsText(word(strings, "subs.ics_calendar", "Subscription renewals"))];
    all.forEach(function (s) {
      if (!isISO(s.end) || (s.status !== "ending" && s.status !== "active")) return;
      var left = typeof s.days_left === "number" && isFinite(s.days_left) ? s.days_left : null;
      // the reminder's days before the end — fewer when that day has gone by: 9 AM tomorrow at the latest
      // (its last day, when that is tomorrow); one that ends today has no alarm (its day is here already)
      var lead = left === null ? days : Math.min(days, left - 1);
      var line = lineOf(s);
      var product = s.product ? word(strings, "sub_product." + s.product, s.product) : word(strings, "subs.ics_subscription", "Magazine subscription");
      var who = oneLine(s.person);
      var summary = fmt(word(strings, "subs.ics_summary", "Renew: {product}"), { product: product }) + (who ? " · " + who : "");
      var desc = [
        [product, s.kind ? word(strings, "sub_kind." + s.kind, "") : "", s.qty > 1 ? fmt(word(strings, "subs.ics_qty", "× {n}"), { n: s.qty }) : ""].filter(Boolean).join(" · "),
        who ? fmt(word(strings, "subs.ics_for", "For {name}"), { name: who }) : "",
        fmt(word(strings, "subs.ics_dates", "{start} – {end}"), { start: s.start ? fmtDate(s.start, lang) : "…", end: fmtDate(s.end, lang) }),
        opts.url ? fmt(word(strings, "subs.ics_open", "Record the renewal in the Tracker: {url}"), { url: str(opts.url) }) : "",
      ].filter(Boolean).join("\n");
      lines.push("BEGIN:VEVENT", "UID:gvlv-sub-" + line.id + "@neta65-tracker", "SEQUENCE:" + line.seq, "DTSTAMP:" + stamp,
        "DTSTART;VALUE=DATE:" + s.end.replace(/-/g, ""), "DTEND;VALUE=DATE:" + addDays(s.end, 1).replace(/-/g, ""),
        "SUMMARY:" + icsText(summary), "DESCRIPTION:" + icsText(desc), "TRANSP:TRANSPARENT");
      if (opts.url) lines.push("URL:" + str(opts.url).replace(/[\r\n]/g, ""));
      if (lead >= 0) lines.push("BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + icsText(summary), "TRIGGER:" + trigger(lead), "END:VALARM");
      lines.push("END:VEVENT");
    });
    lines.push("END:VCALENDAR");
    return lines.map(icsFold).join("\r\n") + "\r\n";
  }
  // an iCalendar TEXT value: \ ; , and line breaks escaped
  function icsText(v) { return str(v).replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r\n?|\n/g, "\\n"); }
  // A line longer than 75 octets goes on in lines that start with a space (RFC 5545 3.1), never in the
  // middle of a character (an accent is 2 octets in UTF-8, an emoji 4).
  function icsFold(line) {
    var out = [], cur = "", n = 0;
    for (var i = 0; i < line.length; i++) {
      var c = line.charCodeAt(i), ch = line.charAt(i);
      if (c >= 0xd800 && c <= 0xdbff && i + 1 < line.length) { ch = line.slice(i, i + 2); i++; }
      var b = c < 0x80 ? 1 : c < 0x800 ? 2 : ch.length > 1 ? 4 : 3;
      if (n + b > (out.length ? 74 : 75)) { out.push(cur); cur = ""; n = 0; }
      cur += ch; n += b;
    }
    out.push(cur);
    return out.join("\r\n ");
  }

  /* Budgets: [{budget, from, to, used_cents, left_cents, pct, over}]. A budget has a funder (none:
     all my spending; "me": what I fund myself; another: what is charged to them, paid directly
     included), a year or from / to (none: this year) and optionally a category. */
  function budgets(entries, settings, today) {
    var S = isObj(settings) ? settings : {};
    var year = isISO(today) ? today.slice(0, 4) : todayISO().slice(0, 4);
    return arr(S.budgets).filter(isObj).map(function (b) {
      var from = isISO(b.from) ? b.from : "", to = isISO(b.to) ? b.to : "";
      if (!from && !to) { var y = /^\d{4}$/.test(str(b.year)) ? str(b.year) : year; from = y + "-01-01"; to = y + "-12-31"; }
      var used = 0;
      list(entries).forEach(function (e) {
        if (!isMoney(e) || !inRange(e, { from: from, to: to })) return;
        if (b.category && e.category !== b.category) return;
        var hit;
        if (!b.funder) hit = isSpent(e);
        else if (isSelf(S, b.funder)) hit = isSpent(e) && isSelfFunded(S, e);
        else hit = e.funder === b.funder && e.claim_status !== "denied" && e.repaid !== "forgiven";
        if (hit) used += Number(e.amount_cents) || 0;
      });
      var amount = Math.max(0, Math.round(Number(b.amount_cents) || 0));
      return { budget: b, from: from, to: to, used_cents: used, left_cents: amount - used, pct: amount > 0 ? Math.round(used * 100 / amount) : null, over: used > amount };
    });
  }

  /* Requests sent more than `days` (30) days ago and still not paid, oldest first: [{entry, days}] */
  function staleClaims(entries, today, days) {
    days = Number(days) >= 0 ? Number(days) : 30;
    var out = [];
    list(entries).forEach(function (e) {
      if (!isMoney(e) || e.claim_status !== "submitted") return;
      var age = daysBetween(isISO(e.claim_date) ? e.claim_date : e.date, today);
      if (age !== null && age > days) out.push({ entry: e, days: age });
    });
    return out.sort(function (a, b) { return b.days - a.days; });
  }

  /* ------------------------------------------------------------------ service panels */
  // Area 65's terms: two years from January 1 of an odd year; Panel N starts in 1950 + N.
  var PANEL_EPOCH = 1950;
  // the panel a year falls in (2026 → Panel 75, 2025-01-01 – 2026-12-31), or null
  function panelOf(year) {
    var y = Math.floor(Number(year));
    if (!(y >= PANEL_EPOCH + 1 && y <= 2200)) return null;
    if (y % 2 === 0) y -= 1;
    return { id: String(y - PANEL_EPOCH), from: y + "-01-01", to: (y + 1) + "-12-31" };
  }
  // a panel by its number, by the rule ("77" → 2027-01-01 – 2028-12-31); null for a number no term has
  function panelById(id) {
    var s = str(id).trim();
    return /^\d{1,3}$/.test(s) && Number(s) % 2 === 1 ? panelOf(PANEL_EPOCH + Number(s)) : null;
  }
  /* The panels the period filters offer, newest first: today's (the current term, always), the one of
     every year with an entry, and every panel `configured` (config/expenses.yml, settings.panels) — a
     configured one with a rule panel's id replaces its dates. [{id, from, to}] */
  function servicePanels(configured, today, entries) {
    var day = isISO(today) ? today : todayISO(), byId = {}, years = {};
    years[day.slice(0, 4)] = 1;
    list(entries).forEach(function (e) { if (isISO(e.date)) years[e.date.slice(0, 4)] = 1; });
    Object.keys(years).forEach(function (y) { var p = panelOf(y); if (p) byId[p.id] = p; });
    arr(configured).forEach(function (p) {
      if (isObj(p) && validId(str(p.id)) && isISO(p.from) && isISO(p.to) && p.from <= p.to) byId[str(p.id)] = { id: str(p.id), from: p.from, to: p.to };
    });
    return Object.keys(byId).map(function (k) { return byId[k]; })
      .sort(function (a, b) { return a.from < b.from ? 1 : a.from > b.from ? -1 : a.id < b.id ? -1 : a.id > b.id ? 1 : 0; });
  }

  /* ------------------------------------------------------------------ the list */
  function collator() {
    try { var c = new Intl.Collator(undefined, { sensitivity: "base", numeric: true }); return function (a, b) { return c.compare(str(a), str(b)); }; }
    catch (e) { return function (a, b) { a = norm(a); b = norm(b); return a < b ? -1 : a > b ? 1 : 0; }; }
  }
  function haystack(e, S) {
    var parts = [e.description, e.vendor, e.event, e.place, e.person, e.item, e.notes, e.claim_ref, e.receipt_ref, e.ref, e.role, e.from, e.to, arr(e.tags).join(" ")];
    var c = catOf(S, e.category);
    if (c) parts.push(label(c.label, "en"), label(c.label, "es"));
    var f = funderOf(S, e.funder);
    if (f) parts.push(label(f.name, "en"), label(f.name, "es"));
    var a = e.activity ? activityOf(S, e.activity) : null;
    if (a) parts.push(label(a.name, "en"), label(a.name, "es"));
    if (isObj(e.custom)) Object.keys(e.custom).forEach(function (k) { parts.push(str(e.custom[k])); });
    return norm(parts.join(" \u0001 "));
  }
  /* f: {q, types, categories, funders, statuses, activities, event, tag, from, to, hasReceipt, format,
     example, ids} (a missing or empty filter lets everything through; q: every word must appear,
     accents and case ignored). settings is optional (with it, q also finds category, funder and
     activity names). */
  function filterEntries(entries, f, settings) {
    f = isObj(f) ? f : {};
    var S = isObj(settings) ? settings : {};
    var words = norm(f.q).split(" ").filter(Boolean);
    var inList = function (v, l) { return !Array.isArray(l) || !l.length || l.indexOf(v) >= 0; };
    var ev = norm(f.event), tag = norm(f.tag);
    return list(entries).filter(function (e) {
      if (!inList(e.type, f.types) || !inList(e.category, f.categories) || !inList(e.funder, f.funders) || !inList(e.claim_status, f.statuses)) return false;
      if (!inList(e.activity || "", f.activities)) return false;
      if (!inList(e.id, f.ids) || (f.format && e.format !== f.format)) return false;
      if (!inRange(e, f)) return false;
      if (ev && norm(e.event) !== ev) return false;
      if (tag && !arr(e.tags).some(function (t) { return norm(t) === tag; })) return false;
      if (f.hasReceipt === true && (!e.receipt || e.receipt === "none")) return false;
      if (f.hasReceipt === false && e.receipt && e.receipt !== "none") return false;
      if (typeof f.example === "boolean" && !!e.example !== f.example) return false;
      if (words.length) {
        var hay = haystack(e, S);
        for (var i = 0; i < words.length; i++) if (hay.indexOf(words[i]) < 0) return false;
      }
      return true;
    });
  }
  /* A sorted copy. key: date (default) · amount · signed · description · category · funder · status ·
     type · miles · vendor · event · created · updated; dir: "desc" (default) or "asc". Ties: newest first.
     lang: the language of the category and funder names it sorts by — the ones on the visitor's
     screen ("Comidas" before "Libros" on the Spanish page); English when left out. */
  function sortEntries(entries, key, dir, settings, lang) {
    var S = isObj(settings) ? settings : {};
    var coll = collator(), sign = dir === "asc" ? 1 : -1, l = langOf(lang);
    var val = {
      amount: function (e) { return Number(e.amount_cents) || 0; },
      signed: function (e) { return signedCents(e); },
      miles: function (e) { return Number(e.miles) || 0; },
      category: function (e) { return categoryLabel(S, e.category, l); },
      funder: function (e) { return funderName(S, e.funder, l); },
      status: function (e) { return CLAIM.indexOf(e.claim_status); },
    }[key] || function (e) { return e[key === "status" ? "claim_status" : ["description", "vendor", "event", "type", "created", "updated"].indexOf(key) >= 0 ? key : "date"]; };
    var tie = function (a, b) { return (a.date < b.date ? 1 : a.date > b.date ? -1 : 0) || (a.created < b.created ? 1 : a.created > b.created ? -1 : 0) || (a.id < b.id ? 1 : a.id > b.id ? -1 : 0); };
    return list(entries).slice().sort(function (a, b) {
      var x = val(a), y = val(b), c;
      if (typeof x === "number" && typeof y === "number") c = x - y;
      else if (key === "date" || key === "created" || key === "updated" || !key) c = str(x) < str(y) ? -1 : str(x) > str(y) ? 1 : 0;
      else c = coll(x, y);
      return c * sign || tie(a, b);
    });
  }

  /* ------------------------------------------------------------------ reimbursement requests */
  // the page's strings, with or without the "expenses." prefix (src/_data/expenses.js drops it)
  function word(strings, key, fallback) {
    if (isObj(strings)) {
      if (typeof strings["expenses." + key] === "string") return strings["expenses." + key];
      if (typeof strings[key] === "string") return strings[key];
    }
    return fallback;
  }
  /* The words of an entry's line on paper (a request, the service report): its description — or, when
     it names someone (whom a subscription was for, whom you rode with) and names stay out, what it is
     instead ("Magazine subscriptions · A gift · Grapevine — print · 12 months"). */
  function lineWords(S, e, lang, strings, includeNames) {
    var catLabel = categoryLabel(S, e.category, lang);
    if (includeNames || !e.person) return e.description || e.item || catLabel;
    var term = Number(e.sub_term) > 0 ? fmt(word(strings, "claim.term", "{n} months"), { n: e.sub_term }) : "";
    return [catLabel, e.sub_kind ? word(strings, "sub_kind." + e.sub_kind, "") : "", e.sub_product ? word(strings, "sub_product." + e.sub_product, "") : "",
      term, e.sub_product ? "" : e.item].filter(Boolean).join(" · ");
  }

  /* The entries a request to one funder lists (claimLines' own choice), oldest first: money of the visitor's own (not
     paid by the funder directly), of the statuses asked for (to_request by default), not forgiven, in the dates (none:
     every date). opts: {funder, from, to, statuses, ids (only these entries)}. The Requests view also asks it without
     the dates, to say what the dates leave out. */
  function claimStatuses(opts) { return opts && Array.isArray(opts.statuses) && opts.statuses.length ? opts.statuses : ["to_request"]; }
  function claimEntries(entries, opts) {
    opts = opts || {};
    var statuses = claimStatuses(opts), only = Array.isArray(opts.ids) ? opts.ids : null;
    return list(entries).filter(function (e) {
      return isMoney(e) && e.method !== DIRECT && e.funder === opts.funder && statuses.indexOf(e.claim_status) >= 0 &&
        e.repaid !== "forgiven" && inRange(e, opts) && (!only || only.indexOf(e.id) >= 0);
    }).sort(byDate);
  }

  /* The lines to ask one funder for. opts: {funder, from, to, statuses (default ["to_request"]),
     includeNames (default false), lang, strings (the page's, for the words of a line without a
     name), ids (only these entries)}. People's names stay out unless includeNames: a line that
     names someone is described by what it is ("Magazine subscriptions · Gift · 12 months").
     → {header, lines, mileage, totals, ids} */
  function claimLines(entries, settings, opts) {
    var S = isObj(settings) ? settings : {};
    opts = opts || {};
    var lang = langOf(opts.lang), strings = opts.strings;
    var statuses = claimStatuses(opts);
    var sel = claimEntries(entries, opts);
    var cats = {}, totals = { cents: 0, miles: 0, mileage_cents: 0, count: 0, receipts: 0, by_category: [] };
    var lines = [], mileage = [];
    sel.forEach(function (e) {
      var catLabel = categoryLabel(S, e.category, lang);
      var desc = lineWords(S, e, lang, strings, !!opts.includeNames);
      var a = Number(e.amount_cents) || 0;
      var mil = e.type === "mileage", trips = mil ? tripCount(e.trips) : 1;
      // 352.2 mi on one line: "3 round trips" says why
      if (trips > 1) desc += " · " + fmt(word(strings, e.round_trip ? "claim.trips_round" : "claim.trips", e.round_trip ? "{n} round trips" : "{n} trips"), { n: trips });
      lines.push({ id: e.id, date: e.date, description: desc, category: catLabel, category_id: e.category, miles: mil ? e.miles : "", rate: mil ? e.rate : "",
        amount_cents: a, receipt: !!e.receipt && e.receipt !== "none", receipt_kind: e.receipt || "none", vendor: e.vendor, event: e.event, status: e.claim_status });
      if (mil) {
        mileage.push({ id: e.id, date: e.date, from: e.from, to: e.to, round_trip: e.round_trip, trips: trips, purpose: e.event || desc, miles: e.miles, rate: e.rate, amount_cents: a });
        totals.miles += Number(e.miles) || 0;
        totals.mileage_cents += a;
      }
      totals.cents += a;
      totals.count += 1;
      if (e.receipt && e.receipt !== "none") totals.receipts += 1;
      var c = cats[e.category] || (cats[e.category] = { id: e.category, label: catLabel, cents: 0, count: 0 });
      c.cents += a; c.count += 1;
    });
    totals.miles = Math.round(totals.miles * 10) / 10;
    totals.by_category = Object.keys(cats).map(function (k) { return cats[k]; }).sort(function (a, b) { return b.cents - a.cents; });
    var p = isObj(S.profile) ? S.profile : {};
    return {
      header: { funder: opts.funder || "", funder_name: funderName(S, opts.funder, lang), from: opts.from || "", to: opts.to || "", statuses: statuses,
        name: oneLine(p.name), position: oneLine(p.position), district: oneLine(p.district), email: oneLine(p.email), lang: lang, includeNames: !!opts.includeNames },
      lines: lines, mileage: mileage, totals: totals, ids: sel.map(function (e) { return e.id; }),
    };
  }

  /* A request as plain text (WhatsApp, e-mail). strings: the page's (keys in the notes of
     the core's report: claim.*); an English wording is used for any that is missing. */
  function claimText(claim, strings, lang) {
    if (!isObj(claim) || !isObj(claim.header)) return "";
    lang = langOf(lang || claim.header.lang);
    var h = claim.header, t = claim.totals || {}, out = [];
    var money = function (c) { return fmtMoney(c, lang); };
    out.push(word(strings, "claim.title", "Reimbursement request") + (h.funder_name ? " — " + h.funder_name : ""));
    var who = [h.name, h.position, h.district].filter(Boolean).join(" · ");
    if (who) out.push(fmt(word(strings, "claim.from", "From: {name}"), { name: who }));
    if (h.from || h.to) out.push(fmt(word(strings, "claim.period", "Period: {from} – {to}"), { from: h.from ? fmtDate(h.from, lang) : "…", to: h.to ? fmtDate(h.to, lang) : "…" }));
    out.push("");
    if (!arr(claim.lines).length) out.push(word(strings, "claim.none", "Nothing to ask for in this period."));
    arr(claim.lines).forEach(function (l) {
      var bits = [fmtDate(l.date, lang), l.description];
      if (l.miles !== "" && l.miles !== undefined && l.rate) bits.push(fmt(word(strings, "claim.miles_at", "{miles} mi × ${rate}"), { miles: l.miles, rate: l.rate }));
      bits.push(money(l.amount_cents));
      if (l.receipt) bits.push(word(strings, "claim.receipt", "receipt ✓"));
      out.push("• " + bits.filter(Boolean).join(" · "));
    });
    if (arr(claim.lines).length) {
      out.push("");
      if (t.miles) out.push(fmt(word(strings, "claim.total_miles", "Mileage: {miles} miles · {amount}"), { miles: t.miles, amount: money(t.mileage_cents) }));
      if (arr(t.by_category).length > 1) {
        out.push(word(strings, "claim.by_category", "By category:"));
        arr(t.by_category).forEach(function (c) { out.push("  " + c.label + ": " + money(c.cents)); });
      }
      out.push(fmt(word(strings, "claim.total", "Total: {amount} ({count} items)"), { amount: money(t.cents), count: t.count }));
      if (t.receipts) out.push(fmt(word(strings, "claim.receipts", "Receipts kept: {n} of {count}"), { n: t.receipts, count: t.count }));
    }
    return out.join("\n");
  }

  /* A request's lines as a CSV for the treasurer: what the printed request shows, one row per line
     (the miles with their from / to and rate), headers in the page's language. People's names are out
     unless the request includes them (claimLines already chose each line's words) — never the ids,
     notes or the other columns of the full export. */
  function claimCSV(claim, strings, lang) {
    if (!isObj(claim)) return "";
    var w = function (k, f) { return word(strings, k, f); };
    var head = [w("field.date", "Date"), w("field.description", "Description"), w("field.category", "Category"), w("field.from", "From"),
      w("field.to", "To"), w("field.miles", "Miles"), w("field.rate", "Rate"), w("field.amount", "Amount"), w("field.receipt", "Receipt")];
    var miles = {};
    arr(claim.mileage).forEach(function (m) { if (isObj(m)) miles[m.id] = m; });
    var lines = [head.map(function (h) { return cell(guard(h)); }).join(",")];
    arr(claim.lines).forEach(function (l) {
      if (!isObj(l)) return;
      var m = miles[l.id] || {}, k = RECEIPT.indexOf(l.receipt_kind) > 0 ? l.receipt_kind : "none";
      var rc = k === "none" ? "" : w("req.receipt_" + k, k);
      var text = [oneLine(l.description), oneLine(l.category), oneLine(m.from), oneLine(m.to)].map(function (v) { return cell(guard(v)); });
      lines.push([cell(str(l.date))].concat(text, [numText(l.miles), cell(str(l.rate)), centsText(Number(l.amount_cents) || 0), cell(guard(rc))]).join(","));
    });
    return "﻿" + lines.join("\r\n") + "\r\n";
  }

  /* ------------------------------------------------------------------ the service report */
  // The entries a report of a period counts: your own spending (isSpent: not what a funder paid directly) in its dates
  function reportEntries(entries, range) { return list(entries).filter(function (e) { return isSpent(e) && inRange(e, range); }); }
  /* Where most trips start: the place (as first written) that more than half of the drives with a place on record
     start at, two at least — the mileage log says it once, and those lines say only where they went. "" when there is none. */
  function commonStart(groups) {
    var n = 0, by = {}, best = null;
    groups.forEach(function (g) {
      g.lines.forEach(function (l) {
        if (l.no_miles || !(l.from || l.to)) return;
        n += 1;
        var k = norm(l.from);
        if (!k || !l.to) return;
        var x = by[k] || (by[k] = { place: l.from, n: 0 });
        x.n += 1;
        if (!best || x.n > best.n) best = x;
      });
    });
    return best && best.n > 1 && best.n * 2 > n ? best.place : "";
  }
  /* How a line was paid, as the sheet says it: the method and the reference — but not the method twice when the
     reference begins with it ("Check #101"), in either language. A whole word: "Cardinal Printing 12" keeps its "Card". */
  function paidWords(S, e, lang) {
    var method = e.method ? methodName(S, e.method, lang) : "", ref = norm(e.ref);
    var said = ["en", "es"].some(function (l) {
      var m = e.method ? norm(methodName(S, e.method, l)) : "";
      return !!m && ref.indexOf(m) === 0 && !/^-?[a-z]/.test(ref.slice(m.length));
    });
    return [said ? "" : method, str(e.ref)].filter(Boolean).join(" · ");
  }
  /* What a period of service cost, set out as a GVR's own expense report does it (the Requests view
     prints it): the money spent by category, the miles by service activity, the totals.
     opts: {from, to (inclusive; either may be left out), lang, strings (the page's: rep.*, claim.term,
     sub_kind.*, sub_product.*), includeNames (default false: a line that names someone — whom a
     subscription was for, whom you rode with — says what it is instead, as requests do), includeNotes
     (default false), today (for the subscriptions)}.
     Only your own spending counts (isSpent: what a funder paid directly is left out, as in the Summary).
     → {header: {from, to, first, last (the first and last day with a line), name, position, district,
          email, prepared_for, note (settings.report), rates (the mileage rates used), lang, includeNames,
          includeNotes},
        rows: the summary table, in order: {kind: "money", id, label, cents, count, items} per category,
          {kind: "miles", id, label, miles, cents, trips, count} per activity, {kind: "miles_total", …},
          {kind: "total", label, cents} — the total cost of service,
        money: [{id, label, cents, count, items, lines: [{id, date, end_date, nights, description, event,
          activity, vendor, place, method, ref, paid (both in one, as the sheet says it), quantity, amount_cents, notes}]}] in
          the categories' order,
        miles: [{id, label, miles, cents, trips, count, lines: [{id, date, end_date, description, event,
          from, to, role, round_trip, trips ("" for a ride), times (driven, or ridden along: they add up to the
          group's trips), one_way, odometer, miles, rate, amount_cents, no_miles, ride, notes}]}] in the
          activities' order (none last),
        start: the place most trips start at (commonStart; "" for none),
        totals: {spent_cents, money_cents, mileage_cents, miles, trips, self_cents, claimable_cents,
          received_cents, owed_cents},
        giveaways: {given, bought, received, cost_cents, by_format, events: [{event, total_qty}]},
        subscriptions: subscriptionCounts(…) for the period} */
  function serviceReport(entries, settings, opts) {
    var S = isObj(settings) ? settings : {};
    opts = opts || {};
    var lang = langOf(opts.lang), strings = opts.strings, names = !!opts.includeNames, notes = !!opts.includeNotes;
    var range = { from: isISO(opts.from) ? opts.from : "", to: isISO(opts.to) ? opts.to : "" };
    var r1 = function (n) { return Math.round(n * 10) / 10; };
    var money = {}, miles = {}, rates = {}, first = "", last = "";
    reportEntries(entries, range).sort(byDate).forEach(function (e) {
      var a = Number(e.amount_cents) || 0;
      if (isISO(e.date)) {
        var end = isISO(e.end_date) && e.end_date > e.date ? e.end_date : e.date;
        if (!first || e.date < first) first = e.date;
        if (!last || end > last) last = end;
      }
      if (e.type === "mileage") {
        var k = e.activity || "", tr = tripCount(e.trips);
        var g = miles[k] || (miles[k] = { id: k, label: k ? activityName(S, k, lang) : word(strings, "rep.no_activity", "Other trips"),
          miles: 0, cents: 0, trips: 0, count: 0, lines: [] });
        var odo = e.odometer_start !== "" && e.odometer_end !== "" && e.odometer_start !== undefined && e.odometer_end !== undefined;
        g.miles += Number(e.miles) || 0; g.cents += a; g.trips += tr; g.count += 1;
        if (e.rate) rates[e.rate] = 1;
        // the person you rode with is a name: out unless names are in (the description may say it too)
        var hide = !names && !!e.person;
        g.lines.push({ id: e.id, date: e.date, end_date: e.end_date, description: hide ? "" : e.description, event: e.event, from: e.from, to: e.to,
          role: e.role, round_trip: !!e.round_trip, trips: e.no_miles ? "" : tr, times: tr, one_way: odo || e.no_miles ? "" : oneWayMiles(e.miles, e.round_trip, e.trips),
          odometer: odo, miles: Number(e.miles) || 0, rate: e.rate, amount_cents: a, no_miles: !!e.no_miles,
          ride: !e.no_miles ? "" : names && e.person ? fmt(word(strings, "rep.rode_with", "Rode with {name}"), { name: e.person }) : word(strings, "rep.no_miles", "Rode with someone: no miles"),
          notes: notes ? e.notes : "" });
      } else {
        var c = money[e.category] || (money[e.category] = { id: e.category, label: categoryLabel(S, e.category, lang), cents: 0, count: 0, items: 0, lines: [] });
        c.cents += a; c.count += 1; c.items += itemsOf(S, e);
        c.lines.push({ id: e.id, date: e.date, end_date: e.end_date, nights: e.nights, description: lineWords(S, e, lang, strings, names), event: e.event,
          activity: e.activity ? activityName(S, e.activity, lang) : "", vendor: e.vendor, place: e.place, method: e.method ? methodName(S, e.method, lang) : "",
          ref: e.ref, paid: paidWords(S, e, lang), quantity: e.quantity, amount_cents: a, notes: notes ? e.notes : "" });
      }
    });
    var moneyList = Object.keys(money).map(function (k) { var c = money[k]; c.items = Math.round(c.items * 1000) / 1000; return c; }).sort(byListOrder(orderOf(S, "categories")));
    var milesList = Object.keys(miles).map(function (k) { var g = miles[k]; g.miles = r1(g.miles); return g; }).sort(byListOrder(orderOf(S, "activities")));
    var sum = summary(entries, S, range);
    var totals = { spent_cents: sum.spent_cents, money_cents: 0, mileage_cents: 0, miles: 0, trips: 0, self_cents: sum.self_cents,
      claimable_cents: sum.claimable_cents, received_cents: sum.received_cents, owed_cents: sum.owed_cents };
    moneyList.forEach(function (c) { totals.money_cents += c.cents; });
    milesList.forEach(function (g) { totals.mileage_cents += g.cents; totals.miles += g.miles; totals.trips += g.trips; });
    totals.miles = r1(totals.miles);
    var rows = moneyList.map(function (c) { return { kind: "money", id: c.id, label: c.label, cents: c.cents, count: c.count, items: c.items }; })
      .concat(milesList.map(function (g) { return { kind: "miles", id: g.id, label: g.label, miles: g.miles, cents: g.cents, trips: g.trips, count: g.count }; }));
    if (milesList.length) rows.push({ kind: "miles_total", id: "", label: word(strings, "rep.miles_total", "Mileage total"), miles: totals.miles, cents: totals.mileage_cents, trips: totals.trips });
    rows.push({ kind: "total", id: "", label: word(strings, "rep.total", "Total cost of service"), cents: totals.spent_cents });
    var gl = giveawayLedger(entries, range).totals;
    var p = isObj(S.profile) ? S.profile : {}, rp = isObj(S.report) ? S.report : {};
    return {
      header: { from: range.from, to: range.to, first: first, last: last, name: oneLine(p.name), position: oneLine(p.position), district: oneLine(p.district),
        email: oneLine(p.email), prepared_for: oneLine(rp.prepared_for), note: multiLine(rp.note), rates: Object.keys(rates).sort(), lang: lang,
        includeNames: names, includeNotes: notes },
      rows: rows, money: moneyList, miles: milesList, start: commonStart(milesList), totals: totals,
      giveaways: { given: gl.given, bought: gl.bought, received: gl.received, cost_cents: gl.cost_cents, by_format: gl.by_format,
        events: eventGiveaways(entries, range).map(function (x) { return { event: x.event, total_qty: x.total_qty }; }) },
      subscriptions: subscriptionCounts(subscriptions(entries, S, opts.today, S.renewal_days), range),
    };
  }

  var BARS = 8, MONTHS = 24, LABELLED = 12;
  // groups → a graph's bars: the largest first, at most BARS by name and the rest summed ("" and "other"), then "none"
  function barsOf(groups) {
    var named = groups.filter(function (g) { return g.kind !== "none" && g.cents > 0; })
      .sort(function (a, b) { return b.cents - a.cents || b.count - a.count || (a.id < b.id ? -1 : 1); });
    if (named.length > BARS + 1) {
      // (the lists' own catch-all goes with the rest: never an "Other" beside an "Other (3)")
      var own = named.filter(isOther), rest;
      named = named.filter(function (g) { return !isOther(g); });
      rest = named.splice(BARS).concat(own);
      var o = { id: "", kind: "other", label: "", cents: 0, count: 0, n: rest.length };
      rest.forEach(function (g) { o.cents += g.cents; o.count += g.count; });
      named.push(o);
    }
    return named.concat(groups.filter(function (g) { return g.kind === "none" && g.cents > 0; }));
  }
  // the default lists' "Other" (config/expenses.yml), whatever the visitor calls it: it says nothing by its name
  function isOther(g) { return g.id === "other"; }
  // the largest of a list by its cents — null on a tie, when it is the only one, or when it is "Other"
  function largest(rows) {
    var l = rows.filter(function (x) { return x.cents > 0; }).sort(function (a, b) { return b.cents - a.cents; });
    return l.length > 1 && l[0].cents > l[1].cents && !isOther(l[0]) ? l[0] : null;
  }
  // two to four round amounts for a graph's gridlines, in cents: whole dollars, evenly spaced, the last one ≥ max (one
  // alone, $1, when max is no more than that)
  function gridTicks(max) {
    var raw = max / 100 / 4, mag = Math.pow(10, Math.max(0, Math.floor(Math.log(raw > 0 ? raw : 1) / Math.LN10 + 1e-9)));
    var step = [1, 2, 2.5, 5, 10].filter(function (k) { return k * mag >= raw && (k * mag) % 1 === 0; })[0] * mag * 100, out = [];
    for (var t = step; ; t += step) { out.push(t); if (t >= max) break; }
    return out;
  }
  function ymNumber(ym) { return Number(ym.slice(0, 4)) * 12 + Number(ym.slice(5, 7)) - 1; }
  function ymText(n) { return String(Math.floor(n / 12)).padStart(4, "0") + "-" + pad2(n % 12 + 1); }

  /* What the service report's tiles, sentences and graphs say, in numbers (THE SERVICE REPORT, at the top). opts as
     serviceReport's {from, to, lang, strings, today}.
     → {counts: {entries, expenses, trips, miles, months (with an entry)},
        totals: {spent_cents, money_cents, mileage_cents, self_cents, claimable_cents, received_cents, owed_cents},
        over: the period ended before today,
        settled_since: all of owed_cents was paid back after the period, by the marks (false while it is not over),
        categories: [{id, kind: "money" | "miles" (every trip) | "other" (n: how many it sums), label, cents, count}],
        activities: [{id, kind: "activity" | "other" | "none" (none chosen), label, cents, count}] — label "" for
          miles, other and none: the page's words,
        months: {unit: "month" | "year", list: [{key: "2026-03" | "2026" | "" (no date), spent_cents, received_cents}],
          max_cents, ticks (cents; [] up to 12 columns)},
        facts: [{id: "service", trips, expenses, miles, months} | {id: "cost", kind, label, cents} |
          {id: "activity", label, cents} | {id: "month", ym, cents}]} */
  function reportFigures(entries, settings, opts) {
    var S = isObj(settings) ? settings : {};
    opts = opts || {};
    var lang = langOf(opts.lang), range = { from: isISO(opts.from) ? opts.from : "", to: isISO(opts.to) ? opts.to : "" };
    var today = isISO(opts.today) ? opts.today : todayISO(), now = today.slice(0, 7), over = !!range.to && range.to < today;
    var sum = summary(entries, S, range);
    var counts = { entries: 0, expenses: 0, trips: 0, miles: 0, months: 0 }, cats = {}, acts = {}, cols = {}, served = {};
    var totals = { spent_cents: sum.spent_cents, money_cents: 0, mileage_cents: 0, self_cents: sum.self_cents, claimable_cents: sum.claimable_cents,
      received_cents: sum.received_cents, owed_cents: sum.owed_cents };
    var since = over && sum.owed_cents > 0 && settledSince(entries, S, range.to, today);
    var group = function (by, key, id, kind, name) { return by[key] || (by[key] = { id: id, kind: kind, label: name, cents: 0, count: 0 }); };
    var col = function (e) { var k = isISO(e.date) ? e.date.slice(0, 7) : ""; return cols[k] || (cols[k] = { key: k, spent_cents: 0, received_cents: 0 }); };
    reportEntries(entries, range).forEach(function (e) {
      var a = Number(e.amount_cents) || 0, mil = e.type === "mileage", act = e.activity || "", c = col(e);
      var g = mil ? group(cats, "miles", "mileage", "miles", "") : group(cats, "c:" + e.category, e.category, "money", categoryLabel(S, e.category, lang));
      var s = act ? group(acts, "a:" + act, act, "activity", activityName(S, act, lang)) : group(acts, "none", "", "none", "");
      g.cents += a; g.count += 1; s.cents += a; s.count += 1; c.spent_cents += a;
      counts.entries += 1;
      if (c.key) served[c.key] = 1;
      if (mil) { counts.trips += tripCount(e.trips); counts.miles += Number(e.miles) || 0; totals.mileage_cents += a; }
      else { counts.expenses += 1; totals.money_cents += a; }
    });
    counts.miles = Math.round(counts.miles * 10) / 10;
    counts.months = Object.keys(served).length;
    list(entries).forEach(function (e) { if (e.type === "received" && inRange(e, range)) col(e).received_cents += Number(e.amount_cents) || 0; });

    // the columns: the period's months, or its years
    var keys = Object.keys(cols).filter(Boolean).sort(), months = { unit: "month", list: [], max_cents: 0, ticks: [] };
    if (keys.length) {
      var last = keys[keys.length - 1], a = ymNumber(range.from ? range.from.slice(0, 7) : keys[0]), b = ymNumber(last);
      if (range.to) b = Math.min(ymNumber(range.to.slice(0, 7)), Math.max(b, ymNumber(now)));
      if (b - a < MONTHS) for (; a <= b; a++) months.list.push(cols[ymText(a)] || { key: ymText(a), spent_cents: 0, received_cents: 0 });
      else {
        var ys = {}, y0 = Math.floor(a / 12), y1 = Math.floor(b / 12);
        months.unit = "year";
        keys.forEach(function (k) {
          var y = k.slice(0, 4), t = ys[y] || (ys[y] = { key: y, spent_cents: 0, received_cents: 0 });
          t.spent_cents += cols[k].spent_cents; t.received_cents += cols[k].received_cents;
        });
        if (y1 - y0 < MONTHS) for (; y0 <= y1; y0++) { var y = ymText(y0 * 12).slice(0, 4); ys[y] = ys[y] || { key: y, spent_cents: 0, received_cents: 0 }; }
        Object.keys(ys).sort().forEach(function (y) { months.list.push(ys[y]); });
      }
    }
    if (cols[""] && (cols[""].spent_cents || cols[""].received_cents)) months.list.push(cols[""]);
    months.list.forEach(function (m) { months.max_cents = Math.max(months.max_cents, m.spent_cents, m.received_cents); });
    if (months.list.length > LABELLED && months.max_cents > 0) months.ticks = gridTicks(months.max_cents);

    var values = function (o) { return Object.keys(o).map(function (k) { return o[k]; }); };
    // the sentences: the service itself, then what cost the most
    var facts = [], c1 = largest(values(cats)), a1 = largest(values(acts).filter(function (x) { return x.kind !== "none"; }));
    var m1 = largest(keys.map(function (k) { return { ym: k, cents: cols[k].spent_cents }; }));
    if (counts.months > 1) facts.push({ id: "service", trips: counts.trips, expenses: counts.expenses, miles: counts.miles, months: counts.months });
    if (c1) facts.push({ id: "cost", kind: c1.kind, label: c1.label, cents: c1.cents });
    if (a1 && !(acts.none && acts.none.cents >= a1.cents)) facts.push({ id: "activity", label: a1.label, cents: a1.cents });
    if (m1) facts.push({ id: "month", ym: m1.ym, cents: m1.cents });
    return { counts: counts, totals: totals, over: over, settled_since: since, categories: barsOf(values(cats)), activities: barsOf(values(acts)), months: months, facts: facts };
  }

  /* The report's lines as a CSV, for a treasurer's spreadsheet: one row per line (the money, then the
     miles), the headers in the page's language, what the printed report shows — no ids or stamps;
     names and notes only when the report includes them; the formula guard on text. */
  function reportCSV(rep, strings, lang) {
    if (!isObj(rep)) return "";
    var w = function (k, f) { return word(strings, k, f); };
    var notes = isObj(rep.header) && !!rep.header.includeNotes;
    var head = [w("rep.col_section", "Section"), w("field.date", "Date"), w("field.end_date", "End date"), w("field.description", "Description"),
      w("field.event", "Event"), w("field.role", "Role"), w("field.from", "From"), w("field.to", "To"), w("field.trips", "Trips"),
      w("rep.col_one_way", "One way (mi)"), w("field.miles", "Miles"), w("field.rate", "Rate"), w("field.vendor", "Store or vendor"),
      w("field.place", "Place"), w("field.method", "Paid with"), w("field.ref", "Reference"), w("field.amount", "Amount")]
      .concat(notes ? [w("field.notes", "Notes")] : []);
    var text = function (v) { return cell(guard(oneLine(v))); };
    var out = [head.map(function (h) { return cell(guard(h)); }).join(",")];
    arr(rep.money).forEach(function (g) {
      arr(g && g.lines).forEach(function (l) {
        out.push([text(g.label), cell(str(l.date)), cell(str(l.end_date)), text(l.description), text(l.event), "", "", "", "", "", "", "",
          text(l.vendor), text(l.place), text(l.method), text(l.ref), centsText(Number(l.amount_cents) || 0)]
          .concat(notes ? [cell(guard(str(l.notes)))] : []).join(","));
      });
    });
    arr(rep.miles).forEach(function (g) {
      arr(g && g.lines).forEach(function (l) {
        out.push([text(g.label), cell(str(l.date)), cell(str(l.end_date)), text([l.description, l.ride].filter(Boolean).join(" · ")), text(l.event),
          text(l.role), text(l.from), text(l.to), numText(l.trips), numText(l.one_way), numText(l.miles), cell(str(l.rate)), "", "", "", "",
          centsText(Number(l.amount_cents) || 0)].concat(notes ? [cell(guard(str(l.notes)))] : []).join(","));
      });
    });
    return "﻿" + out.join("\r\n") + "\r\n";
  }

  /* ------------------------------------------------------------------ CSV: writing */
  // a text cell that a spreadsheet would run as a formula gets a leading ' (see the top of the file)
  function guard(v) { return /^'*[=+\-@\t\r]/.test(v) ? "'" + v : v; }
  function unguard(v) { return /^'+[=+\-@\t\r]/.test(v) ? v.slice(1) : v; }
  function cell(v) { return /[",;\r\n\t]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }
  function numText(n) { return n === "" || n === null || n === undefined || !isFinite(Number(n)) ? "" : String(Number(n)); }
  // "custom:<label>" per custom field (a label used twice: the later ones by id)
  function customColumns(S, lang) {
    var used = {};
    return arr(isObj(S) ? S.custom_fields : null).filter(function (f) { return isObj(f) && validId(str(f.id)); }).map(function (f) {
      var name = oneLine(label(f.label, lang)) || f.id;
      if (used[norm(name)]) name = f.id;
      used[norm(name)] = 1;
      return { field: f, header: "custom:" + name };
    });
  }
  /* entries → the CSV text (see "CSV CONTRACT" at the top). opts.lang: the language of
     category_label and funder_name ("en" by default). */
  function toCSV(entries, settings, opts) {
    var S = isObj(settings) ? settings : {};
    var lang = langOf(opts && opts.lang);
    var customs = customColumns(S, lang);
    var head = CSV_COLUMNS.concat(customs.map(function (c) { return c.header; }));
    var lines = [head.map(function (h) { return cell(guard(h)); }).join(",")];
    var catName = {}, funName = {}, actName = {};
    list(entries).forEach(function (e) {
      if (!has(catName, e.category)) catName[e.category] = e.category ? categoryLabel(S, e.category, lang) : "";
      if (!has(funName, e.funder)) funName[e.funder] = e.funder ? funderName(S, e.funder, lang) : "";
      var act = e.activity || "";
      if (!has(actName, act)) actName[act] = act ? activityName(S, act, lang) : "";
      var v = {
        id: e.id, date: e.date, end_date: e.end_date, type: e.type, category: e.category, category_label: catName[e.category],
        description: e.description, amount: centsText(e.amount_cents), signed_amount: centsText(signedCents(e)),
        funder: e.funder, funder_name: funName[e.funder], claim_status: e.claim_status, claim_date: e.claim_date, claim_ref: e.claim_ref,
        paid_date: e.paid_date, method: e.method, vendor: e.vendor, event: e.event, place: e.place, person: e.person, item: e.item,
        format: e.format, quantity: numText(e.quantity), unit_cost: e.unit_cost_cents === "" || e.unit_cost_cents === undefined ? "" : centsText(e.unit_cost_cents),
        giveaway: e.giveaway ? "yes" : "", miles: numText(e.miles), rate: str(e.rate), from: e.from, to: e.to, round_trip: e.round_trip ? "yes" : "",
        odometer_start: numText(e.odometer_start), odometer_end: numText(e.odometer_end), nights: numText(e.nights), attendees: numText(e.attendees),
        sub_product: e.sub_product, sub_term: numText(e.sub_term), sub_start: e.sub_start, sub_end: subEnd(e), sub_kind: e.sub_kind,
        repaid: e.repaid, receipt: e.receipt, receipt_ref: e.receipt_ref, tags: arr(e.tags).join("; "), notes: e.notes, created: e.created, updated: e.updated,
        activity: act, activity_label: actName[act], role: e.role, trips: numText(e.trips), no_miles: e.no_miles ? "yes" : "", ref: e.ref,
      };
      var row = CSV_COLUMNS.map(function (k) {
        var s = str(v[k]);
        return cell(CSV_NUMERIC[k] ? s : guard(s));
      });
      customs.forEach(function (c) {
        var x = isObj(e.custom) && has(e.custom, c.field.id) ? e.custom[c.field.id] : "";
        if (typeof x === "boolean") row.push(x ? "yes" : "no");
        else if (typeof x === "number") row.push(cell(numText(x)));
        else row.push(cell(guard(str(x))));
      });
      lines.push(row.join(","));
    });
    return "﻿" + lines.join("\r\n") + "\r\n";
  }

  /* ------------------------------------------------------------------ CSV: reading */
  // bytes: an ArrayBuffer or a typed array (from this window or another: no `instanceof`)
  function isBytes(v) { return !!v && (ArrayBuffer.isView(v) || Object.prototype.toString.call(v) === "[object ArrayBuffer]"); }
  // A file's bytes → text: UTF-16 (Excel's "Unicode text", some banks' exports: utf16Of), UTF-8, or
  // Windows-1252 when it is neither (Excel's "CSV" on Windows).
  function decodeText(bytes) {
    // (bytes from another window or vm context are not `instanceof` this one's: isView and byteLength tell)
    var b = null;
    try { b = ArrayBuffer.isView(bytes) ? new Uint8Array(bytes.buffer, bytes.byteOffset, bytes.byteLength) : bytes && typeof bytes.byteLength === "number" ? new Uint8Array(bytes) : null; }
    catch (e1) { b = null; }
    var u16 = b ? utf16Of(b) : "";
    if (u16) { try { return new TextDecoder(u16).decode(b); } catch (e0) { /* no UTF-16 decoder: as bytes */ } }
    try { return new TextDecoder("utf-8", { fatal: true }).decode(bytes); } catch (e) { /* not UTF-8 */ }
    try { return new TextDecoder("windows-1252").decode(bytes); } catch (e2) { return ""; }
  }
  /* UTF-16 text by its byte-order mark (FF FE little-endian, FE FF big-endian) — or, without one, by its
     zero bytes: text in Latin letters has a 0 in every other byte (the high half of each character), in
     the odd places little-endian and the even ones big-endian. UTF-8 and Windows-1252 text has no 0 at
     all. → "utf-16le" / "utf-16be" / "". */
  function utf16Of(b) {
    if (b.length >= 2 && b[0] === 0xff && b[1] === 0xfe) return b.length >= 4 && b[2] === 0 && b[3] === 0 ? "" : "utf-16le";  // (FF FE 00 00: UTF-32)
    if (b.length >= 2 && b[0] === 0xfe && b[1] === 0xff) return "utf-16be";
    var pairs = Math.floor(Math.min(b.length, 1024) / 2), even = 0, odd = 0;
    for (var i = 0; i < pairs * 2; i += 2) { if (b[i] === 0) even++; if (b[i + 1] === 0) odd++; }
    if (pairs < 2) return "";
    if (odd >= pairs * 0.6 && even <= pairs * 0.05) return "utf-16le";
    if (even >= pairs * 0.6 && odd <= pairs * 0.05) return "utf-16be";
    return "";
  }
  // the delimiter of the header line: the most used of , ; TAB outside quotes (a tie: the comma)
  function detectDelimiter(text) {
    var count = { ",": 0, ";": 0, "\t": 0 }, q = false;
    for (var i = 0; i < text.length && i < 65536; i++) {
      var c = text.charAt(i);
      if (c === '"') q = !q;
      else if (!q && (c === "\n" || c === "\r")) break;
      else if (!q && has(count, c)) count[c] += 1;
    }
    return count[";"] > count[","] && count[";"] >= count["\t"] ? ";" : count["\t"] > count[","] ? "\t" : ",";
  }
  /* text → rows (arrays of strings). The array also carries .delimiter, and .error (a message key:
     too big / too many rows) or .unterminated (a quote never closed: read to the end). */
  function parseCSV(text, opts) {
    opts = opts || {};
    var rows = [];
    if (typeof text !== "string") {
      if (isBytes(text)) text = decodeText(text);
      else { rows.error = "expenses.err.empty"; return rows; }
    }
    if (text.length > LIMITS.bytes) { rows.error = "expenses.err.too_big"; return rows; }
    if (text.charCodeAt(0) === 0xfeff) text = text.slice(1);
    var delim = opts.delimiter;
    var sep = /^"?sep=([,;\t|])"?[ \t]*(\r\n|\n|\r|$)/i.exec(text);
    if (sep) { delim = delim || sep[1]; text = text.slice(sep[0].length); }
    if ([",", ";", "\t", "|"].indexOf(delim) < 0) delim = detectDelimiter(text);
    rows.delimiter = delim;
    var D = delim.charCodeAt(0), n = text.length, i = 0, row = [], max = LIMITS.rows + 1;
    var end = function () {
      for (var k = 0; k < row.length; k++) if (row[k] !== "" && row[k].trim() !== "") { rows.push(row); break; }
      row = [];
    };
    while (i < n) {
      var val, k;
      // a quote after spaces still opens a quoted field (hand-made files: "Date, Description")
      var sp = i;
      while (sp < n && (text.charCodeAt(sp) === 32 || (D !== 9 && text.charCodeAt(sp) === 9))) sp++;
      if (sp > i && text.charCodeAt(sp) === 34) i = sp;
      if (text.charCodeAt(i) === 34) {
        var j = i + 1, buf = "";
        for (;;) {
          var q = text.indexOf('"', j);
          if (q < 0) { buf += text.slice(j); i = n; rows.unterminated = true; break; }
          buf += text.slice(j, q);
          if (text.charCodeAt(q + 1) === 34) { buf += '"'; j = q + 2; continue; }
          i = q + 1;
          break;
        }
        // anything between the closing quote and the delimiter is kept (lenient, as spreadsheets are)
        k = i;
        while (k < n) { var ck = text.charCodeAt(k); if (ck === D || ck === 10 || ck === 13) break; k++; }
        val = k > i ? buf + text.slice(i, k) : buf;
        i = k;
      } else {
        k = i;
        while (k < n) { var c2 = text.charCodeAt(k); if (c2 === D || c2 === 10 || c2 === 13) break; k++; }
        val = text.slice(i, k);
        i = k;
      }
      row.push(val);
      if (i >= n) break;
      var c = text.charCodeAt(i);
      if (c === D) { i++; if (i >= n) row.push(""); continue; }
      i += c === 13 && text.charCodeAt(i + 1) === 10 ? 2 : 1;
      end();
      if (rows.length > max) { rows.error = "expenses.err.too_many_rows"; return rows; }
    }
    if (row.length) end();
    if (rows.length > max) rows.error = "expenses.err.too_many_rows";
    return rows;
  }

  /* ------------------------------------------------------------------ CSV: the import plan */
  function fingerprint(e) { return [e.type, e.date, e.amount_cents, norm(e.description)].join("|"); }
  // an entry as comparable text: every field in one order (custom keys sorted); `example` and the
  // created / updated stamps left out (what the entry says, not when it was written)
  function canon(e) {
    var o = [];
    Object.keys(FIELDS).forEach(function (k) {
      if (k === "example" || k === "created" || k === "updated") return;
      var v = e[k];
      if (k === "custom" && isObj(v)) { var c = {}; Object.keys(v).sort().forEach(function (x) { c[x] = v[x]; }); v = c; }
      o.push(v === undefined ? null : v);
    });
    return JSON.stringify(o);
  }
  function uniqueId(base, taken) {
    base = base && validId(base) ? base.slice(0, 40) : "x";
    var id = base, n = 2;
    while (taken(id)) id = base + "_" + n++;
    return id;
  }
  function labelMatch(item, text) {
    var t = norm(text);
    if (!t) return false;
    var l = has(item, "label") ? item.label : item.name;
    if (isObj(l)) return norm(l.en) === t || norm(l.es) === t;
    return norm(l) === t || norm(item.id) === t;
  }
  function problem(plan, rowNo, field, key, fatal) {
    (fatal ? plan.errors : plan.warnings).push({ row: rowNo, field: field, message_key: key });
  }
  // the CSV columns an entry field is read from (any other field: the column of its own name;
  // example: none, it is never in a file)
  var COLUMNS_OF = { amount_cents: ["amount", "signed_amount"], unit_cost_cents: ["unit_cost"], category: ["category", "category_label"],
    funder: ["funder", "funder_name"], activity: ["activity", "activity_label"], example: [] };
  /* Somebody else's sheet with no type column: is a positive amount money spent or money received?
     The signs run both ways out there. A card statement lists charges as positive and a refund with a
     minus; a bank account lists spending with a minus and a deposit as positive. When the amount
     column has both signs, its header decides if it says (Debit, Charge, Withdrawal … → positive is
     spending; Credit, Deposit … → positive is money received); otherwise the sign most rows carry is
     spending (an expense sheet is mostly spending), and a tie keeps the minus as spending. With one
     sign only, every row is spending. The import preview shows the answer and lets the visitor flip it. */
  var SPENT_HEAD = /debit|debito|charge|cargo|withdraw|retiro|spent|gasto|expense|egreso|purchase|compra|paid|pagado/;
  var RECEIVED_HEAD = /credit|credito|deposit|abono|received|recibido|income|ingreso/;
  function positiveMeans(header, pos, neg) {
    if (!pos || !neg) return pos ? "spent" : "received";
    // ("Credit card amount" says nothing; "Debit/Credit" says both, so nothing either)
    var h = norm(header), spent = SPENT_HEAD.test(h), got = RECEIVED_HEAD.test(h) && !/card|tarjeta/.test(h);
    if (spent !== got) return spent ? "spent" : "received";
    return pos > neg ? "spent" : "received";
  }
  /* The date order a file shows by itself, in its date column: a first number above 12 (and never a
     second one) is day-first, the other way round month-first → "dmy" / "mdy"; "" when no date
     decides, or some decide each way (then the visitor's choice stands). The file is read in that
     order throughout: 09/15/2026 decides itself, so 09/03/2026 in the same US card statement is
     September 3 too, not March 9 because the Spanish page reads day-first. */
  function dateOrderOf(data, idx) {
    var dmy = 0, mdy = 0;
    for (var r = 1; r < data.length; r++) {
      var m = /^\s*'?(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})\b/.exec(str(data[r][idx]));
      if (!m) continue;
      if (+m[1] > 12 && +m[2] <= 12) dmy++;
      else if (+m[2] > 12 && +m[1] <= 12) mdy++;
    }
    return dmy && !mdy ? "dmy" : mdy && !dmy ? "mdy" : "";
  }

  /* rows (parseCSV) + the ledger → what an import would do; nothing is changed yet.
     opts: {decimal: "." | ",", dateOrder: "mdy" | "dmy" (for dates that could be either; a date column
     that shows its own order wins: dateOrderOf), mapping (the answer to needsMapping:
     {date, description, amount, category, miles, notes, type, funder, vendor, event, activity, role,
     place, person, item, tags, end_date, quantity, trips} → a column number or header), allowDuplicates,
     positive: "spent" | "received" (a mapped sheet with no type column: what a positive amount is;
     guessed by positiveMeans when left out)}.
     → {add, update, skip: [{row, reason, message_key, entry}], errors / warnings: [{row, field,
       message_key}], newCategories, newFunders, newActivities, newCustomFields, needsMapping, headers, sample,
       all (every good row: what "replace" keeps), duplicates, format ("ours" | "mapped"),
       delimiter, decimal, dateOrder (the one used), rows, signs ({positive, negative}: how many
       amounts of each sign a mapped sheet with no type column has; null otherwise), positive (what
       was used then)}.
       `row` is the spreadsheet's row number (the header is 1).
     It never throws: an unreadable file is an error with a message key. */
  function planImport(rows, existing, settings, opts) {
    var plan = { add: [], update: [], skip: [], errors: [], warnings: [], newCategories: [], newFunders: [], newActivities: [], newCustomFields: [],
      needsMapping: false, headers: [], sample: [], all: [], duplicates: [], format: "", delimiter: "", decimal: "", dateOrder: "", rows: 0,
      signs: null, positive: "" };
    try { planInner(plan, rows, existing, settings, opts || {}); }
    catch (err) {
      plan.add = []; plan.update = []; plan.all = []; plan.duplicates = [];
      plan.errors.push({ row: 0, field: "", message_key: "expenses.err.unreadable" });
    }
    return plan;
  }
  function planInner(plan, rows, existing, settings, opts) {
    var fail = function (key) { plan.errors.push({ row: 0, field: "", message_key: key }); };
    if (typeof rows === "string" || (rows && !Array.isArray(rows) && isBytes(rows))) rows = parseCSV(rows);
    if (!Array.isArray(rows)) return fail("expenses.err.unreadable");
    if (rows.error) return fail(rows.error);
    plan.delimiter = rows.delimiter || ",";
    var data = rows.filter(Array.isArray).map(function (r) { return r.map(str); });
    if (!data.length) return fail("expenses.err.empty");
    var header = data[0].map(function (h, i) { return (i ? h : h.replace(/^﻿/, "")).trim(); });
    var first = header.join(",");
    // a backup, a web page, a spreadsheet file or random bytes read as text
    if (/^[{[<]/.test(first) || /PK\u0003\u0004|[\u0000-\u0008\u000e-\u001f�]/.test(data.slice(0, 5).map(function (r) { return r.join(","); }).join("\n"))) {
      return fail(/gv-expenses-backup/.test(first) ? "expenses.err.looks_like_backup" : "expenses.err.not_csv");
    }
    if (data.length === 1) return fail("expenses.err.no_rows");
    if (data.length - 1 > LIMITS.rows) return fail("expenses.err.too_many_rows");
    plan.rows = data.length - 1;
    plan.headers = header;
    plan.decimal = opts.decimal === "," || opts.decimal === "." ? opts.decimal : plan.delimiter === ";" ? "," : ".";
    plan.dateOrder = opts.dateOrder === "dmy" ? "dmy" : "mdy";
    var hk = header.map(function (h) { return norm(h); });
    var hasCol = function (h) { return hk.indexOf(h) >= 0; };
    // our own file: type + date + amount (or miles), and type cells that are ours. A bank's
    // "Type" (Debit / Credit) or a sheet that only shares an "ID" column goes to the mapping step.
    var ours = !opts.forceMapping && hasCol("date") && hasCol("type") && (hasCol("amount") || hasCol("signed_amount") || hasCol("miles"));
    if (ours) {
      var ti = hk.indexOf("type"), typed = 0, foreign = 0;
      for (var tr = 1; tr < data.length; tr++) {
        var tc = unguard(str(data[tr][ti])).trim();
        if (!tc) continue;
        typed += 1;
        if (!enumOr(tc, TYPES)) foreign += 1;
      }
      if (foreign * 2 > typed) ours = false;
    }
    if (!ours && !isObj(opts.mapping)) { plan.needsMapping = true; plan.sample = data.slice(1, 6); return; }

    // a copy of the settings: the plan adds its new categories / funders / activities / fields here only
    var S = clone(isObj(settings) ? settings : {});
    ["categories", "funders", "methods", "rates", "activities", "custom_fields"].forEach(function (k) { S[k] = arr(S[k]).filter(isObj); });
    var old = list(existing);
    var byId = {};
    old.forEach(function (e) { if (e.id) byId[e.id] = e; });
    var fps = null;
    var num = { decimal: plan.decimal };
    var dateOpts = { dateOrder: plan.dateOrder, serial: true };

    var memo = {};
    var resolveCategory = function (idCell, labelCell, type, rowNo) {
      var mk = "c\u0001" + type + "\u0001" + idCell + "\u0001" + labelCell;
      if (has(memo, mk) && memo[mk].ok) return memo[mk].id;
      var id = unguard(idCell || "").trim(), lab = unguard(labelCell || "").trim();
      var c = id ? catOf(S, id) : null;
      if (c && c.type === type) return id;
      var mine = arr(S.categories).filter(function (x) { return x.type === type; });
      var hit = null;
      for (var i = 0; i < mine.length && !hit; i++) if (labelMatch(mine[i], lab) || (!lab && labelMatch(mine[i], id))) hit = mine[i];
      if (hit) { memo[mk] = { ok: true, id: hit.id }; return hit.id; }
      if (c) { problem(plan, rowNo, "category", "expenses.warn.category_type"); memo[mk] = { ok: false }; return ""; }
      if (!id && !lab) return "";
      var base = defaultCategory(S, type), like = catOf(S, base) || {};
      var nc = { id: validId(id) && id !== lab && !catOf(S, id) ? id : uniqueId("c_" + slug(lab || id), function (x) { return !!catOf(S, x); }), type: type,
        template: TYPE_TEMPLATE[type], label: lab || id, color: like.color || "slate", icon: like.icon || "", hidden: false,
        order: arr(S.categories).length, builtin: false };
      S.categories.push(nc);
      plan.newCategories.push(nc);
      memo[mk] = { ok: true, id: nc.id };
      return nc.id;
    };
    var resolveFunder = function (idCell, nameCell, kind) {
      var mk = "f\u0001" + idCell + "\u0001" + nameCell;
      if (has(memo, mk)) return memo[mk];
      var id = unguard(idCell || "").trim(), name = unguard(nameCell || "").trim();
      if (id && funderOf(S, id)) return (memo[mk] = id);
      var hit = null;
      arr(S.funders).forEach(function (f) { if (!hit && (labelMatch(f, name) || (!name && labelMatch(f, id)))) hit = f; });
      if (hit) return (memo[mk] = hit.id);
      if (!id && !name) return (memo[mk] = "");
      var nf = { id: validId(id) && id !== name ? id : uniqueId("f_" + slug(name || id), function (x) { return !!funderOf(S, x); }), kind: kind,
        name: name || id, hidden: false, order: arr(S.funders).length, builtin: false };
      S.funders.push(nf);
      plan.newFunders.push(nf);
      return (memo[mk] = nf.id);
    };
    // the service activity: its id, else its name in either language ("Assemblies & Area committee
    // meetings", "Reuniones del distrito"); a name the visitor doesn't have yet becomes a new activity
    var resolveActivity = function (idCell, nameCell) {
      var mk = "a\u0001" + idCell + "\u0001" + nameCell;
      if (has(memo, mk)) return memo[mk];
      var id = unguard(idCell || "").trim(), name = unguard(nameCell || "").trim();
      if (id && activityOf(S, id)) return (memo[mk] = id);
      var hit = null;
      arr(S.activities).forEach(function (a) { if (!hit && (labelMatch(a, name) || (!name && labelMatch(a, id)))) hit = a; });
      if (hit) return (memo[mk] = hit.id);
      if (!id && !name) return (memo[mk] = "");
      var na = { id: validId(id) && id !== name ? id : uniqueId("a_" + slug(name || id), function (x) { return !!activityOf(S, x); }),
        name: name || id, hidden: false, order: arr(S.activities).length, builtin: false };
      S.activities.push(na);
      plan.newActivities.push(na);
      return (memo[mk] = na.id);
    };

    // the custom:<label> columns
    var customCols = [];
    header.forEach(function (h, i) {
      var m = /^custom:(.*)$/i.exec(h);
      if (!m) return;
      var name = m[1].trim(), f = null;
      arr(S.custom_fields).forEach(function (x) { if (!f && isObj(x) && x.id === name) f = x; });
      arr(S.custom_fields).forEach(function (x) { if (!f && isObj(x) && (norm(label(x.label, "en")) === norm(name) || norm(label(x.label, "es")) === norm(name))) f = x; });
      if (!f && name) {
        f = { id: uniqueId("cf_" + slug(name), function (x) { return !!findById(S.custom_fields, x); }), label: name, type: "text", options: [], types: [] };
        S.custom_fields.push(f);
        plan.newCustomFields.push(f);
      }
      if (f) customCols.push({ index: i, field: f });
    });

    var col = {};
    hk.forEach(function (h, i) { if (!has(col, h)) col[h] = i; });
    var mapping = null;
    if (!ours) {
      // the visitor's answer: which column is what (a number, or a header's text)
      mapping = {};
      Object.keys(opts.mapping).forEach(function (k) {
        var v = opts.mapping[k], idx = typeof v === "number" ? v : /^\d+$/.test(str(v)) ? Number(v) : hk.indexOf(norm(v));
        if (idx >= 0 && idx < header.length) mapping[k] = idx;
      });
      if (!has(mapping, "date") || (!has(mapping, "amount") && !has(mapping, "miles"))) return fail("expenses.err.mapping_required");
      col = mapping;
    }
    plan.format = ours ? "ours" : "mapped";
    // a mapped sheet with no type column: the signs of its amounts, and what a positive one means
    var positive = "";
    var moneyCol = has(col, "amount") ? col.amount : has(col, "signed_amount") ? col.signed_amount : -1;
    if (!ours && !has(col, "type") && moneyCol >= 0) {
      var signs = { positive: 0, negative: 0 };
      for (var t = 1; t < data.length; t++) {
        var pm = parseMoney(data[t][moneyCol], num);
        if (pm > 0) signs.positive += 1; else if (pm < 0) signs.negative += 1;
      }
      plan.signs = signs;
      positive = opts.positive === "spent" || opts.positive === "received" ? opts.positive : positiveMeans(header[moneyCol], signs.positive, signs.negative);
      plan.positive = positive;
    }
    // the order the file's own dates show wins over the visitor's (dateOrderOf); plan.dateOrder says
    // which one was used (the preview's select shows it)
    var shownOrder = has(col, "date") ? dateOrderOf(data, col.date) : "";
    if (shownOrder) { plan.dateOrder = shownOrder; dateOpts.dateOrder = shownOrder; }
    var rateOf = function (id) { var r = findById(S.rates, id); return r ? str(r.rate) : ""; };
    var seenIds = {};
    // Our own file with columns deleted in a spreadsheet: a row for an entry we have keeps what the
    // entry says in every column the file no longer has (a column that is gone is not a cell that was
    // cleared). Otherwise each such row would come back with the defaults — funder "me", no request,
    // no notes, no receipt (its photo deleted as unused), today's mileage rate — and, its stamp being
    // the exported one, replace the entry as "changed in a spreadsheet", untouched rows included.
    var absent = [], customIn = {};
    if (ours) {
      absent = Object.keys(FIELDS).filter(function (k) {
        return k !== "id" && k !== "custom" && !(COLUMNS_OF[k] || [k]).some(function (c) { return has(col, c); });
      });
      customCols.forEach(function (c) { customIn[c.field.id] = 1; });
    }

    for (var r = 1; r < data.length; r++) {
      var cells = data[r], rowNo = r + 1;
      if (!cells.some(function (x) { return x.trim() !== ""; })) continue;
      var get = function (name) { return has(col, name) && col[name] < cells.length ? cells[col[name]] : undefined; };
      var text = function (name) { var v = get(name); return v === undefined ? undefined : unguard(v); };
      var raw = {}, fatal = false;
      var bad = function (field, key) { problem(plan, rowNo, field, key, true); fatal = true; };
      var soft = function (field, key) { problem(plan, rowNo, field, key, false); };

      // money first: without a type column the sign decides
      var amtCell = get("amount"), amount = null, signedCell = get("signed_amount");
      if (amtCell !== undefined && amtCell.trim() !== "") { amount = parseMoney(amtCell, num); if (amount === null) bad("amount", "expenses.err.amount"); }
      var signed = signedCell !== undefined && signedCell.trim() !== "" ? parseMoney(signedCell, num) : null;
      if (amount === null && signed !== null) amount = signed;
      if (amount !== null && Math.abs(amount) > LIMITS.cents) bad("amount", "expenses.err.amount_too_large");
      var milesCell = get("miles"), miles = milesCell !== undefined ? parseNumber(milesCell, num) : null;
      if (milesCell !== undefined && milesCell.trim() !== "" && miles === null) soft("miles", "expenses.warn.number_ignored");
      // a row of somebody else's sheet needs an amount (or miles)
      if (!ours && amount === null && !fatal && !(miles > 0)) bad("amount", "expenses.err.amount");

      var typeCell = get("type"), type = "";
      if (typeCell !== undefined && typeCell.trim() !== "") {
        type = enumOr(unguard(typeCell), TYPES) || "";
        if (!type) bad("type", "expenses.err.type");
      }
      if (!type) {
        // our file: signed_amount above zero is money received. Somebody else's: `positive` says which
        // sign is money back (see positiveMeans). No sign (or zero) is spending.
        var sign = signed !== null ? signed : amount;
        if (miles > 0 && (amount === null || amount === 0 || !has(col, "amount"))) type = "mileage";
        else if (ours) type = signed > 0 ? "received" : "expense";
        else if (sign > 0) type = positive === "received" ? "received" : "expense";
        else if (sign < 0) type = positive === "spent" ? "received" : "expense";
        else type = "expense";
      }
      raw.type = type;

      var dcell = get("date");
      var date = dcell === undefined ? null : parseDate(dcell, dateOpts);
      if (!date) bad("date", dcell === undefined || !dcell.trim() ? "expenses.err.date_required" : "expenses.err.date");
      raw.date = date || "";
      if (fatal) { plan.skip.push({ row: rowNo, reason: "error", message_key: "expenses.warn.skip_error", entry: null }); continue; }

      raw.amount_cents = amount === null ? 0 : Math.abs(amount);
      if (miles !== null) raw.miles = Math.abs(miles);
      ["end_date", "claim_date", "paid_date", "sub_start"].forEach(function (k) {
        var v = get(k);
        if (v === undefined || !v.trim()) return;
        var d = parseDate(v, dateOpts);
        if (d) raw[k] = d; else soft(k, "expenses.warn.date_ignored");
      });
      ["quantity", "odometer_start", "odometer_end", "nights", "attendees", "sub_term", "trips"].forEach(function (k) {
        var v = get(k);
        if (v === undefined || !v.trim()) return;
        var n = parseNumber(v, num);
        if (n === null) soft(k, "expenses.warn.number_ignored"); else raw[k] = n;
      });
      var uc = get("unit_cost");
      if (uc !== undefined && uc.trim()) { var ucc = parseMoney(uc, num); if (ucc === null) soft("unit_cost", "expenses.warn.number_ignored"); else raw.unit_cost_cents = Math.abs(ucc); }
      var rt = get("rate");
      if (rt !== undefined && rt.trim()) {
        var rp = decParts(rt, num), mills = rp && !rp.neg ? scaled(rp, 3) : null;
        if (mills === null || mills > 99999) soft("rate", "expenses.warn.rate"); else raw.rate = String(mills / 1000);
      } else if (type === "mileage" && (!ours || !has(col, "rate"))) raw.rate = rateOf(S.defaults && S.defaults.rate) || rateOf(S.default_rate);
      ["giveaway", "round_trip", "no_miles"].forEach(function (k) { var v = get(k); if (v !== undefined) raw[k] = yes(v); });
      ["description", "claim_ref", "method", "ref", "vendor", "event", "role", "place", "person", "item", "from", "to", "receipt_ref", "notes",
        "claim_status", "format", "sub_product", "sub_kind", "repaid", "receipt"].forEach(function (k) { var v = text(k); if (v !== undefined) raw[k] = v; });
      var tags = text("tags");
      if (tags !== undefined) raw.tags = tags;
      ["created", "updated"].forEach(function (k) { var v = get(k); if (v !== undefined && validStamp(v.trim())) raw[k] = v.trim(); });
      var stamped = has(raw, "updated");

      var idCell = get("id");
      var hadId = false;
      if (idCell !== undefined && idCell.trim()) {
        var idv = unguard(idCell).trim();
        if (validId(idv)) { raw.id = idv; hadId = true; } else soft("id", "expenses.warn.id_invalid");
      }
      raw.category = resolveCategory(get("category"), ours ? get("category_label") : get("category"), type, rowNo);
      var sk = enumOr(raw.sub_kind, SUB_KINDS);
      var fid = resolveFunder(get("funder"), ours ? get("funder_name") : get("funder"), sk === "helped" ? "person" : "other");
      if (fid) raw.funder = fid;
      var aid = get("activity"), alab = ours ? get("activity_label") : aid;
      if (aid !== undefined || alab !== undefined) raw.activity = resolveActivity(aid, alab);
      if (!ours) {
        // the columns nobody mapped go into the notes ("Column: value")
        var used = {};
        Object.keys(col).forEach(function (k) { used[col[k]] = 1; });
        var extra = [];
        header.forEach(function (h, i) { if (!used[i] && str(cells[i]).trim()) extra.push((h || "#" + (i + 1)) + ": " + unguard(cells[i]).trim()); });
        if (extra.length) raw.notes = [raw.notes || ""].concat(extra).filter(Boolean).join("\n");
      }
      if (customCols.length) {
        raw.custom = {};
        customCols.forEach(function (c) {
          var v = cells[c.index];
          if (v === undefined || v === "") return;
          raw.custom[c.field.id] = c.field.type === "text" || !c.field.type ? unguard(v) : c.field.type === "yesno" ? yes(v) : c.field.type === "number" ? (parseNumber(v, num) === null ? unguard(v) : parseNumber(v, num)) : unguard(v);
        });
      }
      var kept = ours && hadId ? byId[raw.id] : null;
      if (kept) {
        absent.forEach(function (k) { if (has(kept, k)) raw[k] = clone(kept[k]); });
        if (isObj(kept.custom)) {
          raw.custom = raw.custom || {};
          Object.keys(kept.custom).forEach(function (k) { if (!customIn[k]) raw.custom[k] = kept.custom[k]; });
        }
      }

      var res = normalizeEntry(raw, S);
      var entry = res.entry;
      res.problems.forEach(function (k) { soft("", k); });
      if (seenIds[entry.id]) { plan.skip.push({ row: rowNo, reason: "duplicate_id", message_key: "expenses.warn.skip_duplicate_id", entry: entry }); continue; }
      seenIds[entry.id] = 1;
      plan.all.push(entry);
      var prev = hadId ? byId[entry.id] : null;
      if (prev) {
        var p = normalizeEntry(prev, S).entry;
        var tNew = Date.parse(entry.updated) || 0, tOld = Date.parse(prev.updated) || 0;
        if (canon(p) === canon(entry)) plan.skip.push({ row: rowNo, reason: "same", message_key: "expenses.warn.skip_same", entry: entry });
        else if (stamped && tNew > tOld) plan.update.push(entry);
        else if (!stamped || tNew === tOld) {
          // changed in a spreadsheet (the stamp is the exported one, or gone): the file's words win,
          // stamped now — so the older copy of the file is "older" next time
          if (!has(raw, "created") && validStamp(prev.created)) entry.created = prev.created;
          entry.updated = nowISO();
          plan.update.push(entry);
        } else plan.skip.push({ row: rowNo, reason: "older", message_key: "expenses.warn.skip_older", entry: entry });
      } else if (!hadId) {
        if (!fps) { fps = {}; old.forEach(function (e) { fps[fingerprint(e)] = 1; }); }
        if (fps[fingerprint(entry)] && !opts.allowDuplicates) {
          plan.skip.push({ row: rowNo, reason: "duplicate", message_key: "expenses.warn.skip_duplicate", entry: entry });
          plan.duplicates.push(entry);
        } else plan.add.push(entry);
      } else plan.add.push(entry);
    }
  }

  /* The plan carried out → a new state (the old one is not changed). mode "merge" (default): new
     entries added, newer ones replaced, the rest kept; includeDuplicates also adds the rows that
     looked like duplicates. mode "replace": the ledger becomes the file's rows. New categories,
     funders, activities and custom fields are added to the settings either way. */
  function applyImport(state, plan, opts) {
    opts = opts || {};
    var st = isObj(state) ? state : {};
    var p = isObj(plan) ? plan : {};
    var settings = clone(isObj(st.settings) ? st.settings : {});
    [["categories", "newCategories"], ["funders", "newFunders"], ["activities", "newActivities"], ["custom_fields", "newCustomFields"]].forEach(function (pair) {
      settings[pair[0]] = arr(settings[pair[0]]);
      arr(p[pair[1]]).forEach(function (x) { if (isObj(x) && !findById(settings[pair[0]], x.id)) settings[pair[0]].push(clone(x)); });
    });
    var entries;
    if (opts.mode === "replace") entries = arr(p.all).map(clone);
    else {
      var upd = {};
      arr(p.update).forEach(function (e) { upd[e.id] = e; });
      entries = list(st.entries).map(function (e) { return upd[e.id] ? clone(upd[e.id]) : e; });
      var ids = {};
      entries.forEach(function (e) { ids[e.id] = 1; });
      arr(p.add).concat(opts.includeDuplicates ? arr(p.duplicates) : []).forEach(function (e) {
        var c = clone(e);
        if (ids[c.id]) c.id = newId();
        ids[c.id] = 1;
        entries.push(c);
      });
    }
    return { v: SCHEMA, entries: entries, settings: settings, meta: Object.assign({ lastBackup: null, lastExport: null, created: nowISO() }, isObj(st.meta) ? st.meta : {}, { lastImport: nowISO() }) };
  }

  /* ------------------------------------------------------------------ what a picked file is */
  /* A file the visitor picked to import → what it is: "zip" (a full backup or an Excel workbook: what is
     inside decides — expenses-files.js), "xls" (Excel's older format: the page asks for .xlsx or CSV),
     "backup" (a .json, or text that starts with { or [) or "csv"; and the most it may weigh — a backup is
     the visitor's own and is read in slices, so its limit is only the one a .zip has. head: the file's
     first characters; bytes (optional): its first bytes. */
  function importKind(name, head, bytes) {
    var b = bytes && typeof bytes.length === "number" ? bytes : null;
    if (b && b.length >= 4 && b[0] === 0x50 && b[1] === 0x4b && b[2] === 3 && b[3] === 4) return "zip";
    if (b && b.length >= 4 && b[0] === 0xd0 && b[1] === 0xcf && b[2] === 0x11 && b[3] === 0xe0) return "xls";
    return /\.json$/i.test(str(name)) || /^﻿?\s*[{[]/.test(str(head)) ? "backup" : "csv";
  }
  function importLimit(kind) { return kind === "backup" || kind === "zip" ? LIMITS.backup : LIMITS.bytes; }

  /* ------------------------------------------------------------------ full backup */
  // a receipt photo's name in the .zip: a plain file name (no folder), an image's extension
  var RECEIPT_FILE = /^[^\\/:*?"<>|\u0000-\u001f]{1,160}\.(jpe?g|png|webp|gif)$/i;
  function cleanReceipts(list) {
    return arr(list).filter(function (r) {
      return isObj(r) && validId(str(r.id)) && (/^data:image\/(jpeg|png|webp|gif)[;,]/i.test(str(r.dataUrl)) || RECEIPT_FILE.test(str(r.file)));
    }).map(function (r) {
      var url = /^data:/i.test(str(r.dataUrl));
      var o = { id: r.id, type: /^image\/(jpeg|png|webp|gif)$/i.test(str(r.type)) ? str(r.type) : url ? str(r.dataUrl).slice(5).split(/[;,]/)[0] : "image/jpeg" };
      if (url) o.dataUrl = r.dataUrl; else o.file = r.file;
      ["name", "added"].forEach(function (k) { if (typeof r[k] === "string") o[k] = r[k]; });
      ["w", "h"].forEach(function (k) { if (typeof r[k] === "number" && isFinite(r[k])) o[k] = r[k]; });
      return o;
    });
  }
  /* state + receipt photos → the backup's JSON text. Each photo is a data: URL (the photos inside the
     .json) or a `file`: its name in the .zip that holds the photo itself beside this text. */
  function toBackup(state, receipts) {
    var st = isObj(state) ? state : {};
    return JSON.stringify({ format: BACKUP_FORMAT, v: SCHEMA, app: VERSION, exported: nowISO(), entries: list(st.entries),
      settings: isObj(st.settings) ? st.settings : {}, meta: isObj(st.meta) ? st.meta : {}, receipts: cleanReceipts(receipts) });
  }
  /* A receipt photo's name in the full backup's .zip: its date, a few words of what it was and the
     entry's id (which makes it unique, and is how the backup finds it again) — "2026-09-27-hotel-for-the-
     fall-assembly-x1abc2.jpg", so the photos read in order outside the tracker too. */
  function receiptFile(entry, type) {
    var e = isObj(entry) ? entry : {}, ext = /png/i.test(str(type)) ? "png" : /webp/i.test(str(type)) ? "webp" : /gif/i.test(str(type)) ? "gif" : "jpg";
    var words = slug(e.description || e.vendor || e.event || "").replace(/_/g, "-").slice(0, 40).replace(/-+$/, "");
    return [isISO(e.date) ? e.date : "", words, validId(str(e.id)) ? e.id : newId()].filter(Boolean).join("-") + "." + ext;
  }
  /* A backup file's text (or the parsed object) → {ok: true, state, receipts, problems} or
     {ok: false, error: message key}. Also takes the stored state itself ({v, entries, settings}) and
     a plain list of entries (the first test version kept only that). Anything else is refused.
     Any size is read (the photos of a .json backup are in it): it is the visitor's own file.
     configDefaults (optional): the site's defaults, merged into the backup's settings. */
  function readBackup(json, configDefaults) {
    var o = json;
    if (typeof json === "string") {
      try { o = JSON.parse(json.replace(/^﻿/, "")); } catch (e) { return { ok: false, error: "expenses.err.backup_invalid" }; }
    }
    var looksLikeEntries = function (a) { return a.length > 0 && a.every(function (x) { return isObj(x) && has(x, "date") && (has(x, "type") || has(x, "amount_cents") || has(x, "amount")); }); };
    if (Array.isArray(o)) {
      if (!looksLikeEntries(o)) return { ok: false, error: "expenses.err.backup_foreign" };
      o = { v: 0, entries: o };
    }
    if (!isObj(o)) return { ok: false, error: "expenses.err.backup_foreign" };
    if (has(o, "format")) { if (o.format !== BACKUP_FORMAT) return { ok: false, error: "expenses.err.backup_foreign" }; }
    else if (!(Array.isArray(o.entries) && (isObj(o.settings) || (has(o, "v") && (o.entries.length === 0 || looksLikeEntries(o.entries)))))) return { ok: false, error: "expenses.err.backup_foreign" };
    var v = has(o, "v") ? Number(o.v) : 0;
    if (!(v >= 0)) return { ok: false, error: "expenses.err.backup_invalid" };
    if (v > SCHEMA) return { ok: false, error: "expenses.err.backup_newer" };
    if (!Array.isArray(o.entries)) return { ok: false, error: "expenses.err.backup_invalid" };
    var problems = [];
    var state = migrate(o, configDefaults, problems);
    return { ok: true, state: state, receipts: cleanReceipts(o.receipts), problems: problems.length, exported: validStamp(o.exported) ? o.exported : null };
  }
  /* Any stored or backed-up state (an older version, a partial one) → the current shape. Entries
     are normalized (older field names: kind → type, amount in dollars → amount_cents, cat → category),
     ids made unique. configDefaults (optional) are merged into the settings. */
  function migrate(state, configDefaults, problems) {
    var o = Array.isArray(state) ? { entries: state } : isObj(state) ? state : {};
    problems = Array.isArray(problems) ? problems : [];
    var settings = configDefaults || !isObj(o.settings) ? mergeDefaults(configDefaults, isObj(o.settings) ? o.settings : null) : mergeDefaults(null, o.settings);
    var ids = {};
    var entries = list(o.entries).map(function (raw, i) {
      var r = Object.assign({}, raw);
      if (!has(r, "type") && has(r, "kind")) r.type = r.kind;
      if (!has(r, "category") && has(r, "cat")) r.category = r.cat;
      var res = normalizeEntry(r, settings);
      res.problems.forEach(function (k) { problems.push({ index: i, message_key: k }); });
      if (ids[res.entry.id]) res.entry.id = newId();
      ids[res.entry.id] = 1;
      return res.entry;
    });
    var m = isObj(o.meta) ? o.meta : {};
    return { v: SCHEMA, entries: entries, settings: settings,
      meta: Object.assign({}, m, { lastBackup: validStamp(m.lastBackup) ? m.lastBackup : null, lastExport: validStamp(m.lastExport) ? m.lastExport : null, created: validStamp(m.created) ? m.created : nowISO() }) };
  }

  /* ------------------------------------------------------------------ example entries */
  /* "Try with example entries": a small, realistic season of a GVR's service, dated back from today
     (first names only). One of each kind of entry: literature bought for the district table and to
     give away, a gift subscription (due for renewal soon) and one bought for someone who will pay it
     back, a hotel for the Assembly (request sent over a month ago), a meal, printing, parking,
     registration, a Seventh Tradition contribution, miles (typed, round trip, by odometer, and three
     round trips to a convention's literature table), a workshop reached riding with someone (no
     miles), a reimbursement received, an advance from the group, back issues received from the Area
     and issues given away at two events — each with its service activity and, for the trips, the
     role. All marked example: true (one click removes them). */
  var EX = {
    books: ["Grapevine books for the district literature table", "Libros de Grapevine para la mesa de literatura del distrito"],
    best: ["The Best of Grapevine", "The Best of Grapevine"],
    bulk_gv: ["Grapevine issues to carry the message", "Revistas Grapevine para llevar el mensaje"],
    bulk_lv: ["La Viña issues to carry the message", "Revistas La Viña para llevar el mensaje"],
    issue_gv: ["Grapevine (this month's issue)", "Grapevine (edición del mes)"],
    issue_lv: ["La Viña (this issue)", "La Viña (edición actual)"],
    back_gv: ["Grapevine (back issues)", "Grapevine (ediciones anteriores)"],
    back_desc: ["Back issues from the Area literature table", "Ediciones anteriores de la mesa de literatura del Área"],
    gift: ["Gift subscription", "Suscripción de regalo"],
    helped: ["Subscription bought for a sponsee (paying me back)", "Suscripción comprada para un ahijado (me la va a pagar)"],
    hotel: ["Hotel for the Fall Assembly", "Hotel para la Asamblea de otoño"],
    meal: ["Pizza for the Grapevine workshop volunteers", "Pizza para los voluntarios del taller de Grapevine"],
    printing: ["GVR report copies for the district meeting", "Copias del informe del RLV para la reunión del distrito"],
    report: ["GVR report", "Informe del RLV"],
    parking: ["Parking at the Assembly", "Estacionamiento en la Asamblea"],
    registration: ["Fall Assembly registration", "Inscripción a la Asamblea de otoño"],
    seventh: ["Seventh Tradition at the district meeting", "Séptima Tradición en la reunión del distrito"],
    reimb: ["Area reimbursement for the Grapevine issues", "Reembolso del Área por las revistas Grapevine"],
    advance: ["Group advance for the workshop", "Adelanto del grupo para el taller"],
    home: ["Home", "Casa"],
    assembly: ["Fall Assembly, Tyler", "Asamblea de otoño, Tyler"],
    ev_assembly: ["Fall Assembly", "Asamblea de otoño"],
    ev_district: ["District 22 business meeting", "Reunión de servicio del Distrito 22"],
    ev_workshop: ["Grapevine & La Viña workshop", "Taller de Grapevine y La Viña"],
    store: ["aagrapevine.org store", "tienda de aagrapevine.org"],
    shop: ["Print shop", "Imprenta"],
    pizza: ["Pizza place", "Pizzería"],
    email: ["Hotel e-mail", "Correo del hotel"],
    ev_table: ["State Convention, GV/LV literature table", "Convención estatal, mesa de literatura de GV/LV"],
    convention: ["Convention center", "Centro de convenciones"],
    ev_writing: ["Grapevine writing workshop", "Taller de escritura de La Viña"],
    role_attended: ["Attended", "Asistí"],
    role_report: ["Gave the GVR report", "Di el informe del RLV"],
    role_table: ["Table support", "Apoyo en la mesa"],
    role_tech: ["Tech setup", "Montaje técnico"],
  };
  function exampleEntries(today, settings, lang) {
    var S = isObj(settings) ? settings : {};
    var li = langOf(lang) === "es" ? 1 : 0;
    var t = function (k) { return EX[k][li]; };
    var day = isISO(today) ? today : todayISO();
    var d = function (n) { return addDays(day, -n); };
    var cat = function (id, type) { var c = catOf(S, id); return c && c.type === type ? id : defaultCategory(S, type); };
    var fund = function (id) { return funderOf(S, id) ? id : SELF; };
    var act = function (id) { return activityOf(S, id) ? id : ""; };
    var person = arr(S.funders).filter(function (f) { return f && f.kind === "person" && !f.hidden; })[0];
    var rate = (function () {
      var ids = [S.defaults && S.defaults.rate, S.default_rate].concat(arr(S.rates).map(function (r) { return r.id; }));
      for (var i = 0; i < ids.length; i++) { var r = findById(S.rates, ids[i]); if (r && rateText(r.rate)) return rateText(r.rate); }
      return "0.14";
    })();
    var rows = [
      { type: "expense", date: d(12), category: cat("books", "expense"), description: t("books"), item: t("best"), format: "gv", quantity: 2, unit_cost_cents: 1200,
        amount_cents: 2400, funder: fund("district"), claim_status: "to_request", method: "card", vendor: t("store"), receipt: "paper" },
      { type: "expense", date: d(48), category: cat("giveaways", "expense"), description: t("bulk_gv"), item: t("issue_gv"), format: "gv", quantity: 20, unit_cost_cents: 250,
        amount_cents: 5000, giveaway: true, funder: fund("area"), claim_status: "paid", claim_date: d(45), claim_ref: "A65-14", paid_date: d(20), method: "card", vendor: t("store"), receipt: "paper" },
      { type: "expense", date: d(40), category: cat("giveaways", "expense"), description: t("bulk_lv"), item: t("issue_lv"), format: "lv", quantity: 10, unit_cost_cents: 250,
        amount_cents: 2500, giveaway: true, funder: SELF, method: "card", vendor: t("store"), receipt: "none" },
      { type: "expense", date: d(330), category: cat("subscriptions", "expense"), description: t("gift"), person: "Maria G.", sub_product: "gv_print", sub_term: 12,
        sub_start: d(328), sub_kind: "gift", amount_cents: 3600, funder: SELF, method: "card", vendor: t("store"), receipt: "file", receipt_ref: "aagrapevine.org" },
      { type: "expense", date: d(18), category: cat("subscriptions", "expense"), description: t("helped"), person: "José R.", sub_product: "lv_online", sub_term: 12,
        sub_start: d(18), sub_kind: "helped", repaid: "owed", amount_cents: 1500, funder: person ? person.id : SELF, method: "card", vendor: t("store"), receipt: "none" },
      { type: "expense", date: d(75), end_date: d(73), category: cat("lodging", "expense"), description: t("hotel"), vendor: "Hampton Inn", place: "Tyler", event: t("ev_assembly"),
        activity: act("assembly"), ref: "Conf. 52817", amount_cents: 23800, funder: fund("district"), claim_status: "submitted", claim_date: d(70), claim_ref: "D22-07",
        method: "card", receipt: "file", receipt_ref: t("email"), tags: ["assembly"] },
      { type: "expense", date: d(33), category: cat("meals", "expense"), description: t("meal"), attendees: 6, event: t("ev_workshop"), activity: act("workshop"), amount_cents: 4200,
        funder: fund("group"), claim_status: "to_request", method: "cash", vendor: t("pizza"), receipt: "paper" },
      { type: "expense", date: d(9), category: cat("printing", "expense"), description: t("printing"), item: t("report"), quantity: 30, amount_cents: 450,
        funder: fund("district"), claim_status: "to_request", method: "cash", vendor: t("shop"), receipt: "paper", event: t("ev_district"), activity: act("district") },
      { type: "expense", date: d(74), category: cat("travel", "expense"), description: t("parking"), event: t("ev_assembly"), activity: act("assembly"), amount_cents: 800, funder: SELF,
        method: "cash", receipt: "none", tags: ["assembly"] },
      { type: "expense", date: d(90), category: cat("registration", "expense"), description: t("registration"), event: t("ev_assembly"), activity: act("assembly"), amount_cents: 1500,
        funder: fund("district"), claim_status: "paid", claim_date: d(70), claim_ref: "D22-07", paid_date: d(50), method: "card", receipt: "file", receipt_ref: t("email"), tags: ["assembly"] },
      { type: "expense", date: d(9), category: cat("contributions", "expense"), description: t("seventh"), event: t("ev_district"), activity: act("district"), amount_cents: 500, funder: SELF,
        claim_status: "none", method: "cash", receipt: "none" },
      { type: "mileage", date: d(75), category: cat("mileage", "mileage"), from: t("home"), to: t("assembly"), round_trip: true, miles: 184.6, rate: rate,
        event: t("ev_assembly"), activity: act("assembly"), role: t("role_attended"), funder: fund("district"), claim_status: "submitted", claim_date: d(70), claim_ref: "D22-07",
        receipt: "none", tags: ["assembly"] },
      { type: "mileage", date: d(9), category: cat("mileage", "mileage"), from: t("home"), to: t("ev_district"), odometer_start: 42150, odometer_end: 42188, rate: rate,
        event: t("ev_district"), activity: act("district"), role: t("role_report"), funder: SELF, receipt: "none" },
      { type: "received", date: d(20), category: cat("reimbursement", "received"), description: t("reimb"), amount_cents: 5000, funder: fund("area"), method: "check", claim_ref: "Check 1042" },
      { type: "received", date: d(35), category: cat("advance", "received"), description: t("advance"), amount_cents: 5000, funder: fund("group"), method: "cash", event: t("ev_workshop") },
      { type: "stock", date: d(60), category: cat("stock_in", "stock"), description: t("back_desc"), item: t("back_gv"), format: "gv", quantity: 15, funder: fund("area") },
      { type: "giveaway", date: d(74), category: cat("given", "giveaway"), description: t("ev_assembly"), item: t("issue_gv"), format: "gv", quantity: 12, event: t("ev_assembly"),
        activity: act("assembly") },
      { type: "giveaway", date: d(33), category: cat("given", "giveaway"), description: t("ev_workshop"), item: t("issue_lv"), format: "lv", quantity: 6, event: t("ev_workshop"),
        activity: act("workshop") },
      { type: "giveaway", date: d(33), category: cat("given", "giveaway"), description: t("ev_workshop"), item: t("back_gv"), format: "gv", quantity: 10, event: t("ev_workshop"),
        activity: act("workshop") },
      // three days at a convention's literature table, there and back each day: 27.3 mi × 2 × 3 = 163.8 mi
      { type: "mileage", date: d(28), end_date: d(26), category: cat("mileage", "mileage"), from: t("home"), to: t("convention"), round_trip: true, trips: 3,
        miles: tripMiles(27.3, true, "", "", 3), rate: rate, event: t("ev_table"), activity: act("table"), role: t("role_table"), funder: SELF, receipt: "none" },
      // a workshop reached riding with someone: on record (the event, the role), no miles
      { type: "mileage", date: d(5), category: cat("mileage", "mileage"), no_miles: true, person: "Rosa T.", event: t("ev_writing"), activity: act("workshop"),
        role: t("role_tech"), funder: SELF, receipt: "none" },
    ];
    return rows.map(function (raw, i) {
      raw.example = true;
      raw.created = raw.updated = raw.date + "T18:00:" + pad2(i) + ".000Z";
      return normalizeEntry(raw, S).entry;
    });
  }

  /* ------------------------------------------------------------------ the module */
  root.GVX = {
    VERSION: VERSION, SCHEMA: SCHEMA, STORAGE_KEY: STORAGE_KEY, BACKUP_FORMAT: BACKUP_FORMAT, LIMITS: LIMITS,
    TYPES: TYPES, TEMPLATES: TEMPLATES, FUNDER_KINDS: FUNDER_KINDS, CLAIM: CLAIM, FORMATS: FORMATS, SUB_PRODUCTS: SUB_PRODUCTS,
    SUB_KINDS: SUB_KINDS, REPAID: REPAID, RECEIPT: RECEIPT, CUSTOM_TYPES: CUSTOM_TYPES, FIELDS: FIELDS, CSV_COLUMNS: CSV_COLUMNS,
    MESSAGE_KEYS: MESSAGE_KEYS, STRING_KEYS: STRING_KEYS,
    // model
    newId: newId, emptyState: emptyState, normalizeEntry: normalizeEntry, validateEntry: validateEntry,
    // money, dates, mileage
    mileageCents: mileageCents, tripMiles: tripMiles, tripCount: tripCount, oneWayMiles: oneWayMiles, rateText: rateText, parseMoney: parseMoney,
    parseNumber: parseNumber, fmtMoney: fmtMoney, centsText: centsText, parseDate: parseDate, fmtDate: fmtDate, addMonths: addMonths, addDays: addDays,
    daysBetween: daysBetween, todayISO: todayISO, isISO: isISO,
    // derived values and lookups
    signedCents: signedCents, subEnd: subEnd, isSub: isSub, itemsOf: itemsOf, magazineOf: magazineOf, isSpent: isSpent, isSelf: isSelf, label: label,
    itemLabel: itemLabel, categoryLabel: categoryLabel, funderName: funderName, activityName: activityName, methodName: methodName,
    defaultCategory: defaultCategory, templateOf: templateOf, norm: norm, fmt: fmt,
    // computations
    summary: summary, funderBalances: funderBalances, peopleOwed: peopleOwed, inventory: inventory, giveawayLedger: giveawayLedger,
    eventGiveaways: eventGiveaways, subscriptions: subscriptions, subscriptionCounts: subscriptionCounts, subscriptionsICS: subscriptionsICS,
    renewals: renewals, budgets: budgets, staleClaims: staleClaims, filterEntries: filterEntries, sortEntries: sortEntries,
    claimLines: claimLines, claimEntries: claimEntries, claimText: claimText, claimCSV: claimCSV, settleRepayments: settleRepayments,
    serviceReport: serviceReport, reportFigures: reportFigures, reportCSV: reportCSV, servicePanels: servicePanels, panelById: panelById,
    // CSV
    toCSV: toCSV, parseCSV: parseCSV, planImport: planImport, applyImport: applyImport, decodeText: decodeText, fingerprint: fingerprint,
    // backup and settings
    toBackup: toBackup, readBackup: readBackup, migrate: migrate, mergeDefaults: mergeDefaults, importKind: importKind, importLimit: importLimit,
    receiptFile: receiptFile,
    // examples
    exampleEntries: exampleEntries,
  };
})(typeof window !== "undefined" ? window : globalThis);
