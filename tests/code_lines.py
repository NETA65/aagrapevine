"""The site's code without its comments, for the tests that look for a pattern in the code (tests/test_r39_site_zone.py
OneSetting: no code names "America/Chicago" as its zone; tests/test_central_time.py OneHelper: no "en-CA" day):
a comment, a docstring or a page comment that only *names* the pattern is words, not code, and must not fail them.

    code_lines(path)          (its lines, the same lines with the comments blanked out as spaces): the same count,
                              a line being what a newline ends
                                .py          comments (# ...) and docstrings: a string that is a statement of its own
                                             (Python's tokenize and ast, so a "#" or quotes inside a string stay code)
                                .js .mjs     // ... and /* ... */ outside a string
                                .njk .html   the same, and {# ... #} and <!-- ... -->
    mask(text, suffix)        the second list's text for a text

A string the code uses stays: "America/Chicago" in a call, an error message or a table is code.
"""
from __future__ import annotations

import ast
import io
import tokenize
from pathlib import Path

NL = "\n"


def _lines(text: str, keep: bool = False) -> list[str]:
    # (split at the newline only, as tokenize counts its rows: str.splitlines also splits at U+2028, a form feed ...)
    parts = text.split(NL)
    return [p + NL for p in parts[:-1]] + [parts[-1]] if keep else parts


def _blank(chars: list[str], a: int, b: int) -> None:
    for i in range(a, min(b, len(chars))):
        if chars[i] != NL:
            chars[i] = " "


def mask_python(text: str) -> str:
    out = [list(line) for line in _lines(text, keep=True)]
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT:
                row, col = tok.start
                _blank(out[row - 1], col, len(out[row - 1]))
        tree = ast.parse(text)
    except (SyntaxError, tokenize.TokenError, ValueError):
        return text
    for node in ast.walk(tree):
        # a docstring, or any string that is a statement of its own: words, not code
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            for row in range(node.lineno, (node.end_lineno or node.lineno) + 1):
                _blank(out[row - 1], 0, len(out[row - 1]))
    return "".join("".join(line) for line in out)


def mask_js(text: str, markup: bool = False) -> str:
    chars = list(text)
    n, i, quote = len(text), 0, ""
    ends = {"//": NL, "/*": "*/"}
    if markup:
        ends.update({"{#": "#}", "<!--": "-->"})
    while i < n:
        c = text[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote or (c == NL and quote != "`"):   # (a quote left open: the line's end closes it)
                quote = ""
            i += 1
            continue
        if c == "\\":                                   # (in a regular expression: /\/*$/ opens no comment)
            i += 2
            continue
        opener = next((o for o in ends if text.startswith(o, i)), None)
        if opener:
            close = ends[opener]
            j = text.find(close, i + len(opener))
            j = n if j == -1 else (j if close == NL else j + len(close))
            _blank(chars, i, j)
            i = j
            continue
        if c in "'\"`":
            quote = c
        i += 1
    return "".join(chars)


def mask(text: str, suffix: str) -> str:
    if suffix == ".py":
        return mask_python(text)
    return mask_js(text, markup=suffix in (".njk", ".html"))


def code_lines(path: Path) -> tuple[list[str], list[str]]:
    text = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", NL)
    return _lines(text), _lines(mask(text, path.suffix))
