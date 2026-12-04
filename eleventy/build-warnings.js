// The build's warnings: what the log says when something in the code or the content is wrong, though the site
// still builds —
//   [icon] / [community] / [media] / [read] / [published]  an icon that does not exist (or is not in its page's sprite);
//   [sitemap]  a page the sitemap must list is missing (renamed, or left out by mistake);
//   [seo]      what search engines read is inconsistent (eleventy/seo-check.js, once the pages are written): a page
//              marked noindex (round 43: none may be); one the sitemap lists that is not built, is not its own
//              canonical, or has no title or description; two pages of one language that share a title or a
//              description; a page with its own canonical that is not in the sitemap; a redirect that does not name its
//              target; (round 35) a page over 1.8 MB of HTML or with structured data that ends past 1.5 MB (Googlebot reads
//              only the first 2 MB); config/site.yml search_engines.ai_training neither "allow" nor "disallow";
//   [search]   (round 37, eleventy/seo-check.js searchProblems) the site search misses a page the sitemap lists,
//              links a page or #anchor the build does not have, or its index is at or over its 4 MB limit (from
//              80 % of it, round 39, a plain "[search] note:" heads-up — not a warning);
//   [links]    a link value in data/site that had to be repaired or hidden (src/_data/db.js — mostly a link
//              written by hand in content/events or content/bulletin); a link that only lacked its "https://"
//              ("www.…", "zoom.us/j/…") works once repaired and is a plain "[links] note:" line, not a warning.
//   [config]   (round 44) config/site.yml games.contact_optional neither true nor false (src/_data/games.js: it counts
//              as false — every printed page of the games carries Meetings & contact); and, with CONFIG_LENIENT,
//              a problem in a committee file the build works around (configProblem below).
// buildWarning() prints each one, as before, and remembers it; at the end of the build eleventy.config.js
// ("eleventy.after") sums them up, each once (an icon missing from the page layout is printed for every page:
// "[icon] missing icon: x (×245)"):
//   STRICT_BUILD=1          the build fails, listing them — the Code check's test build (.github/workflows/check.yml);
//   BUILD_WARNINGS=<file>   they are written there, one per line (an empty file: none) — Website update's
//                           "Check the build" lists them in the run's summary; a warning never stops publishing;
//   on GitHub Actions       each one is also an annotation on the run (an error under STRICT_BUILD, else a warning).
// Notes that are expected are NOT build warnings and stay plain log lines: the booth display's [booth] notes (a Drive
// file it cannot show, or leaves out: eleventy/filters/booth.js), the [css] sizes, a data file that is missing,
// the sitemap's dates ([lastmod], eleventy/lastmod.js: Website update only — a live file it could not read is said
// there, never a warning that fails a build).
const seen = new Map(); // "[kind] text" → how many times

/** Print a build warning ("[kind] text") and remember it for the end of the build. */
export function buildWarning(kind, text) {
  const line = `[${kind}] ${text}`;
  console.warn(line);
  seen.set(line, (seen.get(line) || 0) + 1);
}

/** The warnings of this build so far, each once, in the order they first came (" (×n)": printed n times). */
export function buildWarnings() {
  return [...seen].map(([line, n]) => (n > 1 ? `${line} (×${n})` : line));
}

/** Start again (after a build has been summed up: `npm start` builds again on every change). */
export function clearBuildWarnings() {
  seen.clear();
}

// A GitHub Actions annotation's text: "%", CR and LF escaped as the runner expects.
const ghText = (s) => String(s).replace(/%/g, "%25").replace(/\r/g, "%0D").replace(/\n/g, "%0A");

/** STRICT_BUILD is on: any value but "", "0", "false", "no" or "off". */
export const isStrict = (env = process.env) => !/^\s*(?:0|false|no|off)?\s*$/i.test(String(env.STRICT_BUILD ?? ""));

/** A committee file the YAML reader cannot get past (js-yaml's YAMLException: a quote, a colon or an indent out of
    place) → its problem in words, with the line: "[carry] config/carry.yml line 14: bad indentation of a mapping
    entry — …" (for configProblem; the loader then goes on as without the file). Any other error is the code's: the
    loader throws it on. */
export function yamlProblem(e, label, file) {
  if (!e || e.name !== "YAMLException") throw e;
  const line = e.mark && Number.isInteger(e.mark.line) ? ` line ${e.mark.line + 1}` : "";
  return `[${label}] ${file}${line}: ${e.reason || e.message} — the file cannot be read (a quote, a colon or an indent out of place?)`;
}

/** (Since round 39) A problem in one of the committee's own files that the build can work around — config/carry.yml,
    orientation.yml, history.yml, expenses.yml, a presentation deck (src/_data/*.js: a missing translation filled from
    the other language, an entry it cannot use left out). Under I18N_STRICT — both workflows' builds, the tests, a
    strict build on a computer — it stops the build, as before. With CONFIG_LENIENT=1 beside it, it is a build warning
    instead, "[config] …" (Website update's run summary lists it, the site is published all the same, and a build
    under STRICT_BUILD — the Code check — still fails on it), so a half-done edit of a committee file would no longer
    keep the new day and the quotes off the site; I18N_STRICT still stops a build on a text missing from src/_i18n
    (code, not a committee file). No workflow sets CONFIG_LENIENT yet: whether the live builds should is the owner's
    call (.github/workflows/update.yml says where). Without I18N_STRICT (Link check's build, `npm start`): a plain log
    line — as before for a problem the loader works around; a YAML typo in carry.yml, orientation.yml, history.yml or
    expenses.yml, which before round 39 stopped every build, now also goes on there as without the file. */
export function configProblem(msg, env = process.env) {
  const on = (v) => !/^\s*(?:0|false|no|off)?\s*$/i.test(String(v ?? ""));
  if (!env.I18N_STRICT) { console.warn(msg); return; }
  if (!on(env.CONFIG_LENIENT)) throw new Error(msg);
  buildWarning("config", String(msg).replace(/^\[[a-z-]+\]\s*/i, ""));
}

/** The end of a build: write the list (BUILD_WARNINGS), annotate the run (GitHub Actions) and, under
    STRICT_BUILD, fail it. Then forget them. `env` = process.env (a test passes its own). */
export function finishBuild(env = process.env, write = null) {
  const list = buildWarnings();
  clearBuildWarnings();
  const strict = isStrict(env);
  if (env.BUILD_WARNINGS && write) write(env.BUILD_WARNINGS, list.length ? list.join("\n") + "\n" : "");
  if (env.GITHUB_ACTIONS === "true") {
    for (const w of list) console.log(`::${strict ? "error" : "warning"} title=Build warning::${ghText(w)}`);
  }
  if (strict && list.length) {
    throw new Error(`STRICT_BUILD: ${list.length} build warning(s) — fix them (or build without STRICT_BUILD):\n  ${list.join("\n  ")}`);
  }
  return list;
}
