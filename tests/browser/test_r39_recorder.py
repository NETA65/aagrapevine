"""Round 39 · the story recorder (/contribute/#record) in a real browser, with Chromium's own fake microphone (no sound
file: tests/browser/test_site_in_browser.py FAKE_MIC; how to run these: tests/browser/__init__.py):

  * Quiet — N2-7: the microphone never records the page's own sounds. A take playing and Read aloud reading (GV.tts,
            stood in for: speech needs a voice the test browser may not have) stop when Test the microphone opens it;
            a take's Play pressed while the microphone listens is paused at once, and the line under "Your takes" says
            why; once the microphone is off, Play plays.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from browser.test_site_in_browser import S, REC_APP, REC_STATE, RecorderPage, setUpModule, tearDownModule  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
WORDS = json.loads((ROOT / "src" / "_i18n" / "community.json").read_text(encoding="utf-8"))
AUDIO = "document.querySelector('#recorder li.cm-rec-take audio')"
# Read aloud, stood in for: "reading" until stopped; the stops are counted
TTS = ("() => { window.__ttsStops = 0; window.__ttsState = 'playing'; const real = GV.tts;"
       " GV.tts = Object.assign({}, real, { state: () => Object.assign({}, real.state(), { state: window.__ttsState }),"
       " stop() { window.__ttsStops++; window.__ttsState = 'idle'; } }); }")


class Quiet(RecorderPage, unittest.TestCase):
    def test_the_microphone_never_records_the_pages_own_sounds(self):
        errors, asked = [], []
        ctx = self.browser(S["tmp"] / "recorder-quiet", "en")
        try:
            page = self.visit(ctx, "contribute/", errors, asked)
            # a short take, to have a player
            page.click("#recorder .cm-rec-go")
            page.wait_for_function(f"() => {REC_STATE} === 'recording'", timeout=10_000)
            page.wait_for_timeout(1500)
            page.click("#recorder .cm-rec-go")
            page.wait_for_function(f"() => {REC_STATE} === 'idle' && {REC_APP}.takes.length === 1 && {REC_APP}.takes[0].saved", timeout=20_000)
            page.wait_for_function(f"() => {AUDIO} && {AUDIO}.src", timeout=10_000)
            # the take plays, Read aloud reads — then Test the microphone
            page.evaluate(TTS)
            page.evaluate(f"async () => {{ const a = {AUDIO}; a.muted = true; await a.play(); }}")
            self.assertFalse(page.evaluate(f"() => {AUDIO}.paused"))
            page.click("#recorder .cm-rec-deck [data-rec-test]")
            page.wait_for_function(f"() => {REC_STATE} === 'testing'", timeout=10_000)
            self.assertTrue(page.evaluate(f"() => {AUDIO}.paused"), "the take stopped")
            self.assertEqual(page.evaluate("() => window.__ttsStops"), 1, "Read aloud stopped")
            # Play while the microphone listens: paused at once, and said
            page.evaluate(f"() => {AUDIO}.play().catch(() => {{}})")
            page.wait_for_function(f"() => {AUDIO}.paused", timeout=3000)
            line = page.locator("#recorder p", has_text=WORDS["community.recorder.n_noplay"]["en"])
            line.wait_for(state="visible", timeout=3000)
            # the microphone off: Play plays
            page.click("#recorder .cm-rec-deck [data-rec-test]")
            page.wait_for_function(f"() => {REC_STATE} === 'idle'", timeout=10_000)
            page.evaluate(f"async () => {{ await {AUDIO}.play(); }}")
            page.wait_for_timeout(200)
            self.assertFalse(page.evaluate(f"() => {AUDIO}.paused"))
            self.assertEqual(errors, [])
        finally:
            ctx.close()
