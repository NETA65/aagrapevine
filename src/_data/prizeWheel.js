// The Prize Wheel (Committee › Games › Prize Wheel: /games/prize-wheel/, /es/games/prize-wheel/) — its ready-made
// prizes, read and checked once per build, exposed as `prizeWheel` in every template:
//   prizeWheel.file      the CSV's path ("content/games/prize-wheel.csv")
//   prizeWheel.found     false when the file is missing (then no ready-made prizes — the visitor types them —, and a
//                        problem says so)
//   prizeWheel.rows      the rows after the header
//   prizeWheel.items     [{ id, en, es, default }] — the rows that are on and have no mistake, in file order (a
//                        language the row is not offered in is "")
//   prizeWheel.defaults  the ids of the prizes marked default (a new wheel takes them first)
//   prizeWheel.problems  [{ where, en, es }] — every row left out and why
// Reading and checking: eleventy/filters/prize-wheel.js loadWheel (content/games/README.md "Prize Wheel" is the
// owner's guide to the CSV; tests/test_prize_wheel_csv.py the Python twin of its checks).
// Problems never stop the build — they are written to the log ("[prize-wheel] 2 problem(s) — left out:"); the Code
// check stops on the real file's instead (tests/test_prize_wheel_csv.py Real: it must have none).
// For tests and previews, another file: WHEEL_CSV=…/x.csv.
// (Only the default export here: with a named one, Eleventy would hand the pages the module object instead.)
import { loadWheel, logWheelProblems } from "../../eleventy/filters/prize-wheel.js";

export default function () {
  const wheel = loadWheel({ csv: process.env.WHEEL_CSV || "content/games/prize-wheel.csv" });
  logWheelProblems(wheel.problems);
  return wheel;
}
