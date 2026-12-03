// The games' cores, run by the BUILD (Committee › Games: /games/…). Each printable game draws a SAMPLE sheet at build
// time for its page without JavaScript — the very sheet the browser builder would draw with the same settings and
// code, never a copy of its rules (as eleventy/filters/bingo-sample.js runs src/assets/js/bingo-core.js for Bingo).
// So the build runs the browser's own plain scripts here, once, in a vm context of their own:
//
//   gamesCore()                 → GVGames, src/assets/js/games-core.js (the shared logic: seeded chance, the game
//                                 code, letters(), the paper, the link) — read once per build
//   gameCore(file, name)        → the game's own core, run in a context where games-core.js ran first (a game core
//                                 builds on window.GVGames): gameCore("src/assets/js/word-search-core.js",
//                                 "GVWordSearch") → its module (null when the file is missing or defines no `name`:
//                                 the page then says the sample is not available, the build goes on). Each file once
//                                 per build (kept by its path and name).
//   SAMPLE_CODE                 "GV65" — the game code of every game's no-JS sample (a code of GVGames.ALPHABET; the
//                                 Bingo sample's code too)
//
// Not an Eleventy filter file (eleventy/filters/*.js are auto-loaded and register filters): a game's filter file
// imports these (import { gameCore, SAMPLE_CODE } from "../game-cores.js") and registers its own sample filter.
// The sample's day, when a sheet prints one, comes from the build's clock: mark that line data-lastmod="skip"
// (eleventy/lastmod.js) so the sitemap's date of the page does not move every day. Tests: tests/test_r40_games_core.py
// (the module in Node, and that this loader runs the very file).

import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const ROOT = process.cwd();
const CORE = "src/assets/js/games-core.js";

/** The game code of every no-JS sample sheet. */
export const SAMPLE_CODE = "GV65";

const cache = new Map();

/** A fresh context with games-core.js run in it (its own `window`: a game core may read window.GVGames). */
function contextWithCore() {
  const win = {};
  const ctx = vm.createContext({ console, window: win });
  vm.runInContext(fs.readFileSync(path.resolve(ROOT, CORE), "utf8"), ctx, { filename: "games-core.js" });
  return ctx;
}

/** src/assets/js/games-core.js's GVGames, run once for the build. */
export function gamesCore() {
  if (!cache.has(CORE)) cache.set(CORE, contextWithCore().window.GVGames);
  return cache.get(CORE);
}

/** A game's own core (a plain script that defines window[name]) run after games-core.js — or null. */
export function gameCore(file, name) {
  const key = file + "#" + name;
  if (cache.has(key)) return cache.get(key);
  let mod = null;
  try {
    const ctx = contextWithCore();
    vm.runInContext(fs.readFileSync(path.resolve(ROOT, file), "utf8"), ctx, { filename: path.basename(file) });
    mod = ctx.window[name] || ctx[name] || null;
  } catch (e) {
    console.warn(`[games] ${file}: ${e.message}`);
    mod = null;
  }
  cache.set(key, mod);
  return mod;
}
