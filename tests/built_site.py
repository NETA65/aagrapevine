"""The offline checks that read a built website (tests/ is on sys.path under "unittest discover -s tests"):

    from built_site import SITE, REQUIRED, needs_build
    @needs_build(fresh_build(), "no fresh build (npx @11ty/eleventy) to check")
    class Built(unittest.TestCase): ...

SITE is the folder of the build to read: GV_BUILT_SITE (a path, relative to the repository's root or absolute), else
./_site, where `npx @11ty/eleventy` writes it. The Python tests job in CI builds no site, so these checks are skipped
there and after a computer's test run without a build — except under GV_BUILT_REQUIRED=1, which the Code check's build
job sets right after its own build (.github/workflows/check.yml, "Offline checks of this build"): a build that is
missing or older than the files it is built from is then a FAILURE, never a quiet skip. A skip for the day's data (no
Book of the Month on the page) stays a skip; a check whose case the calendar takes away builds it from the real
templates instead (test_presentations_spanish: a workshop in Spanish of the test's own when the build has none ahead).
"""
from __future__ import annotations

import os
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_given = os.environ.get("GV_BUILT_SITE", "").strip()
SITE = ((ROOT / _given) if not Path(_given).is_absolute() else Path(_given)) if _given else ROOT / "_site"
REQUIRED = os.environ.get("GV_BUILT_REQUIRED", "").strip() == "1"


def needs_build(ok: bool, why: str):
    """A class decorator: skip the class (`why`) when `ok` is false — or, under GV_BUILT_REQUIRED=1, fail it."""
    def deco(cls):
        if ok:
            return cls
        if not REQUIRED:
            return unittest.skip(why)(cls)

        @classmethod
        def setUpClass(c):  # noqa: N802 — unittest's name
            raise AssertionError(f"{why} in {SITE} — GV_BUILT_REQUIRED=1: these checks must run on this build")

        cls.setUpClass = setUpClass
        return cls
    return deco


def skip_or_fail(case: unittest.TestCase, why: str) -> None:
    """In a test: no build to read → skip (`why`), or fail under GV_BUILT_REQUIRED=1."""
    if REQUIRED:
        case.fail(f"{why} in {SITE} — GV_BUILT_REQUIRED=1: this check must run on this build")
    case.skipTest(why)
