// /assets/js/central-time.js — the browser's copy of the site's Central-time helper, eleventy/central-time.js
// (the build imports that file itself): the same code as a plain script that defines window.GVTime, with the
// site's zone from window.SITE.tz (base.njk: config/site.yml site.timezone). base.njk loads it right before
// app.js (GV.nextMeeting, the calendar files, the meeting lines on /gvr/ and /about/) and committee.js (the
// countdown, the weekly open meetings); the service worker keeps it for offline use (sw.11ty.js shell).
// The module must end with ONE `export { name, … };` list (no `export` anywhere else, no "as"): the build
// stops otherwise, rather than ship a script that would not run. Whole-line comments are left out (the file
// comes with every page), and so is each part between a "// (build only: …)" line and a "// (build only: end)"
// line: what only the build uses (toDate, spansDays) is not in window.GVTime. The build stops when such a part is
// not closed, or when the code the browser gets uses a name defined in one.
import fs from "node:fs";
import path from "node:path";

export const data = {
  permalink: "/assets/js/central-time.js",
  eleventyExcludeFromCollections: true,
  layout: false,
};

const SOURCE = path.join("eleventy", "central-time.js");

export function browserScript(file = SOURCE) {
  const src = fs.readFileSync(file, "utf8").replace(/\r\n?/g, "\n");
  const list = /^export\s*\{([^}]*)\};?[ \t]*$/m.exec(src);
  const rest = list ? src.slice(0, list.index) + src.slice(list.index + list[0].length) : src;
  if (!list || /^\s*export\b/m.test(rest) || /\bas\b/.test(list[1])) {
    throw new Error(`${file}: end it with one plain \`export { name, … };\` list — the browser copy is made from it`);
  }
  // the build's own parts out: "// (build only: …)" … "// (build only: end)", whole lines
  let cut = "";
  const kept = rest.replace(/^[ \t]*\/\/ \(build only:(?! end\))[^\n]*\n([\s\S]*?)^[ \t]*\/\/ \(build only: end\)[^\n]*\n/gm,
    (m, part) => { cut += part; return ""; });
  if (/^[ \t]*\/\/ \(build only:/m.test(kept)) {
    throw new Error(`${file}: a "// (build only: …)" part without its "// (build only: end)" line`);
  }
  // (the names it defines at the top level: not the variables inside its functions)
  const buildOnly = [...cut.matchAll(/^(?:function|var|let|const)\s+([A-Za-z_$][\w$]*)/gm)].map((m) => m[1]);
  const names = list[1].split(",").map((s) => s.trim()).filter((n) => n && !buildOnly.includes(n));
  // block comments on lines of their own (one with code after its end stays, code and all), whole-line // ones
  const body = kept
    .replace(/^[ \t]*\/\*(?:(?!\*\/)[\s\S])*\*\/[ \t]*\n/gm, "")
    .replace(/^[ \t]*\/\/.*\n/gm, "")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
  const used = buildOnly.filter((n) => new RegExp(`(?<![\\w$.])${n.replace(/\$/g, "\\$")}(?![\\w$])`).test(body));
  if (used.length) {
    throw new Error(`${file}: ${used.join(", ")} is build only, but the browser's code uses it — move it out of its "// (build only: …)" part`);
  }
  return "/* NETA 65 Grapevine / La Viña — Central time (window.GVTime). Generated from eleventy/central-time.js by src/pages/central-time.11ty.js. */\n" +
    "(function (root) {\n\"use strict\";\n" + body + "\n\n" +
    "setZone(root.SITE && root.SITE.tz);\n" +
    "root.GVTime = { " + names.map((n) => `${n}: ${n}`).join(", ") + " };\n" +
    "})(typeof window !== \"undefined\" ? window : this);\n";
}

export function render() {
  return browserScript();
}
