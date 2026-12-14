"""PDF inspection for the crawler (scripts/sync/crawl.py).

  * head_from_response()   – status / size / type / Last-Modified from any HTTP response
  * download_pdf()         – streaming GET with a size cap and a time cap (checked after every small read:
                             read_chunks)
  * analyze_pdf()          – pypdfium2: metadata title, page count, text of pages 1-2 (also page by
                             page, so a bilingual sheet can be told from a one-language document),
                             and a small WebP thumbnail of page 1 (Pillow)
  * analyze_pdf_isolated() – analyze_pdf() in a separate process with a time limit and, on Linux, a
                             memory limit: a file that crashes or hangs the PDF reader costs that one
                             document, never the crawl (the crawler uses this one)
  * page_texts()           – every page's text of a short document (editorial.py: La Viña's yearly themes)
  * page_texts_isolated()  – page_texts() in a separate process, with the same limits

Nothing here raises for a bad file: every function returns an error string instead.
Personal metadata (Author, Creator…) is deliberately NOT read — AA anonymity.

The separate process is the practical sandbox here, on GitHub's Linux runners and on Windows alike: the reader
(PDFium, native code) can crash, hang or run out of memory without taking the nightly run with it. It is not a
security sandbox (no seccomp, no separate user, the network is not cut off) — the documents come only from the
magazines' own sites, downloaded with a size and a time cap.

    python -m scripts.sync.crawl_pdf --analyze [--thumb FILE] [--memory-mb N] < file.pdf
        (the child process: prints analyze_pdf()'s result as one line of JSON)
    python -m scripts.sync.crawl_pdf --pages N [--memory-mb N] < file.pdf
        (the child process: prints page_texts()'s result as one line of JSON)
"""
from __future__ import annotations

import argparse
import io
import json
import subprocess
import sys
import time
from email.utils import parsedate_to_datetime
from pathlib import Path

from .common import ROOT, clean_text, now_iso, to_iso

THUMB_WIDTH = 360          # px — cards show ~180-240 px, so this is sharp on retina screens
THUMB_QUALITY = 65         # WebP quality → ~8-25 KB per thumbnail
THUMB_MAX_RATIO = 1.6      # very tall first pages are cropped to the top (height ≤ 1.6 × width)
TEXT_PAGES = 2             # pages of text sampled for language / title detection
TEXT_MAX_CHARS = 4000
PARSE_TIMEOUT_S = 60       # one document's analysis (a separate process; usually 1-3 s) …
PARSE_MEMORY_MB = 2048     # … and the memory it may use (Linux only: RLIMIT_DATA, see limit_memory)
READ_SIZE = 8 * 1024       # at most this many bytes per read of a streamed body (read_chunks)
PAGE_TEXT_MAX_CHARS = 50_000   # one page's text from page_texts() (a page of La Viña's themes: ~1,500 characters)


def http_date_iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return to_iso(parsedate_to_datetime(value))
    except (TypeError, ValueError, IndexError, OverflowError):
        return None


def head_from_response(r) -> dict:
    """Compact record of an HTTP response for a PDF (works for HEAD and streamed GET)."""
    h = r.headers
    size = h.get("Content-Length")
    try:
        size = int(size) if size is not None else None
    except ValueError:
        size = None
    # Content-Length of a compressed response is not the file size
    if h.get("Content-Encoding", "").lower() not in ("", "identity"):
        size = None
    return {
        "status": r.status_code,
        "size": size,
        "type": (h.get("Content-Type") or "").split(";")[0].strip().lower() or None,
        "last_modified": http_date_iso(h.get("Last-Modified")),
        "final_url": r.url if getattr(r, "url", None) else None,
        "checked_at": now_iso(),
    }


def read_chunks(r, size: int = READ_SIZE):
    """The body of a response asked for with stream=True, in small reads: each gives what has arrived (at most
    `size` bytes — urllib3's read1, decoded as requests would), so a caller's time limit is checked after every
    read. requests' iter_content(64 KB) waits until 64 KB are in, so a server that sends a byte now and then held
    the crawl far past its limit (each read still waits at most the request's read timeout). A response without
    urllib3's read1 (an older urllib3, a test's stand-in) is read with iter_content(size)."""
    read1 = getattr(getattr(r, "raw", None), "read1", None)
    if not callable(read1):
        yield from r.iter_content(chunk_size=size)
        return
    while True:
        chunk = read1(size, decode_content=True)
        if not chunk:
            return
        yield chunk


def download_pdf(session, url: str, *, max_bytes: int, max_seconds: float = 90.0,
                 timeout=(10, 30)) -> tuple[dict, bytes | None, str | None, bool]:
    """GET a PDF with caps. Returns (head, data, error, final).

    `final` = True when retrying later is pointless (404/410, too large, not a PDF). The time cap (`max_seconds`,
    "slow-download") is checked after every small read (read_chunks), so a slow server costs at most about
    max_seconds, plus one read's wait (the read timeout)."""
    r = session.get(url, stream=True, timeout=timeout,
                    headers={"Accept": "application/pdf,application/octet-stream;q=0.9,*/*;q=0.5"})
    if r is None:
        return {"status": None, "checked_at": now_iso()}, None, "unreachable", False
    head = head_from_response(r)
    try:
        if r.status_code in (404, 410):
            return head, None, f"http {r.status_code}", True
        if r.status_code != 200:
            return head, None, f"http {r.status_code}", False
        if head.get("type") and "html" in head["type"]:
            return head, None, "not-pdf", True
        if head.get("size") and head["size"] > max_bytes:
            return head, None, "too-large", True
        buf = io.BytesIO()
        deadline = time.monotonic() + max_seconds
        for chunk in read_chunks(r):
            if not chunk:
                continue
            buf.write(chunk)
            if buf.tell() > max_bytes:
                return head, None, "too-large", True
            if time.monotonic() > deadline:
                return head, None, "slow-download", False
        data = buf.getvalue()
    except Exception as e:  # connection reset mid-stream, decode errors…
        return head, None, f"download: {type(e).__name__}", False
    finally:
        try:
            r.close()
        except Exception:
            pass
    if b"%PDF" not in data[:1024]:
        return head, None, "not-pdf", True
    if not head.get("size"):
        head["size"] = len(data)
    return head, data, None, False


def analyze_pdf(data: bytes, thumb_file: Path | None) -> dict:
    """Read a PDF in memory. Returns details dict:
        {title, pages, text, page_texts, error, final, thumb_written}
    `text` / `page_texts` are the (not stored) text sample of the first pages, joined / one per page;
    callers keep only derived values."""
    out: dict = {"title": None, "pages": None, "text": "", "page_texts": [], "error": None, "final": False,
                 "thumb_written": False}
    try:
        import pypdfium2 as pdfium
    except Exception as e:  # pragma: no cover - dependency missing
        out.update(error=f"pypdfium2 missing: {e}", final=False)
        return out
    pdf = None
    try:
        try:
            pdf = pdfium.PdfDocument(data)
        except pdfium.PdfiumError as e:
            msg = str(e).lower()
            out.update(error="encrypted" if "password" in msg else "invalid-pdf", final=True)
            return out
        try:
            meta = pdf.get_metadata_dict(skip_empty=True)
        except Exception:
            meta = {}
        out["title"] = clean_text(meta.get("Title") or "") or None
        out["pages"] = len(pdf)
        if not out["pages"]:
            out.update(error="no-pages", final=True)
            return out
        # --- text sample (first pages) ---------------------------------------------------
        parts = []
        for i in range(min(TEXT_PAGES, out["pages"])):
            page = textpage = None
            try:
                page = pdf[i]
                textpage = page.get_textpage()
                parts.append(textpage.get_text_range() or "")
            except Exception:
                pass
            finally:
                for obj in (textpage, page):
                    try:
                        obj and obj.close()
                    except Exception:
                        pass
        out["text"] = "\n".join(parts).replace("\r\n", "\n").replace("\r", "\n")[:TEXT_MAX_CHARS]
        out["page_texts"] = [p[:TEXT_MAX_CHARS] for p in parts]
        # --- thumbnail of page 1 ---------------------------------------------------------
        if thumb_file is not None:
            page = bitmap = None
            try:
                page = pdf[0]
                w, h = page.get_size()
                scale = max(0.05, min(4.0, THUMB_WIDTH / max(w, 1)))
                bitmap = page.render(scale=scale)
                img = bitmap.to_pil()
                if img.mode != "RGB":
                    img = img.convert("RGB")
                if img.height > img.width * THUMB_MAX_RATIO:
                    img = img.crop((0, 0, img.width, int(img.width * THUMB_MAX_RATIO)))
                thumb_file.parent.mkdir(parents=True, exist_ok=True)
                tmp = thumb_file.with_name(thumb_file.name + ".tmp")   # *.tmp is git-ignored
                img.save(tmp, "WEBP", quality=THUMB_QUALITY, method=6)
                tmp.replace(thumb_file)
                out["thumb_written"] = True
            except Exception as e:
                out["error"] = f"thumb: {type(e).__name__}"
            finally:
                for obj in (bitmap, page):
                    try:
                        obj and obj.close()
                    except Exception:
                        pass
    except Exception as e:  # anything unexpected inside pdfium
        out.update(error=f"analyze: {type(e).__name__}: {e}"[:120], final=False)
    finally:
        try:
            pdf and pdf.close()
        except Exception:
            pass
    return out


# --------------------------------------------------------------------------- the reader in a child process
def limit_memory(mb: int) -> bool:
    """Cap this process's memory at `mb` MB. Linux: RLIMIT_DATA — the heap and every private writable
    mapping, i.e. memory really in use; address space that is only reserved (as some allocators do up
    front) does not count, so a limit on it (RLIMIT_AS) could break the reader for every file.
    An allocation beyond the cap fails (Python: MemoryError) instead of the machine running out of
    memory. Elsewhere (Windows) nothing happens → False."""
    if not sys.platform.startswith("linux") or not mb or mb <= 0:
        return False
    try:
        import resource
        _soft, hard = resource.getrlimit(resource.RLIMIT_DATA)
        want = int(mb) * 1024 * 1024
        if hard != resource.RLIM_INFINITY:
            want = min(want, hard)
        resource.setrlimit(resource.RLIMIT_DATA, (want, hard))
        return True
    except (ImportError, ValueError, OSError):
        return False


def _child_argv(thumb_file: Path | None, memory_mb: int | None) -> list[str]:
    argv = [sys.executable, "-m", "scripts.sync.crawl_pdf", "--analyze"]
    if thumb_file is not None:
        argv += ["--thumb", str(thumb_file)]
    if memory_mb:
        argv += ["--memory-mb", str(int(memory_mb))]
    return argv


def _pages_argv(max_pages: int, memory_mb: int | None) -> list[str]:
    argv = [sys.executable, "-m", "scripts.sync.crawl_pdf", "--pages", str(int(max_pages))]
    if memory_mb:
        argv += ["--memory-mb", str(int(memory_mb))]
    return argv


def _child_result(argv: list[str], data: bytes, timeout: float) -> tuple[dict | None, str | None]:
    """Run a reader child (`argv`, the file on stdin) → (its JSON result, None), or (None, why it gave none): "no
    result after 60 s" (killed at `timeout` — also when the caller itself is stopped meanwhile: subprocess.run kills
    it on any exception), "crashed (out of memory)", "crashed (exit code -11)", "no result", "OSError" (it could not
    be started)."""
    try:
        p = subprocess.run(argv, input=data, capture_output=True, timeout=max(1.0, timeout), cwd=str(ROOT))
    except subprocess.TimeoutExpired:
        return None, f"no result after {timeout:.0f} s"
    except OSError as e:          # could not start the child at all
        return None, type(e).__name__
    if p.returncode != 0:
        tail = (p.stderr or b"")[-2000:].decode("utf-8", "replace")
        return None, f"crashed ({'out of memory' if 'MemoryError' in tail else f'exit code {p.returncode}'})"
    try:
        res = json.loads((p.stdout or b"").decode("utf-8", "replace").strip().splitlines()[-1])
        if not isinstance(res, dict):
            raise ValueError("not an object")
    except (ValueError, IndexError):
        return None, "no result"
    return res, None


def analyze_pdf_isolated(data: bytes, thumb_file: Path | None, *, timeout: float = PARSE_TIMEOUT_S,
                         memory_mb: int | None = PARSE_MEMORY_MB) -> dict:
    """analyze_pdf() in a child process (the file goes in on stdin, the result comes back as JSON), so
    a document that crashes the PDF reader, hangs it or eats all memory never takes the crawl with it.
    Same result as analyze_pdf(); when the child gives none, `error` is "parse: no result after 60 s",
    "parse: crashed (out of memory)", "parse: crashed (exit code -11)"… and `final` False (tried again
    after the crawler's back-off). The child is killed at `timeout` — also when the crawl itself is
    stopped meanwhile (subprocess.run kills it on any exception)."""
    out: dict = {"title": None, "pages": None, "text": "", "page_texts": [], "error": None, "final": False,
                 "thumb_written": False}
    res, why = _child_result(_child_argv(thumb_file, memory_mb), data, timeout)
    if why:
        out["error"] = f"parse: {why}"
        return out
    return {**out, **res}


def page_texts(data: bytes, max_pages: int) -> dict:
    """Every page's text of a short document (pypdfium2) → {"pages": [text, …]} (at most PAGE_TEXT_MAX_CHARS
    each), or {"error": kind, "detail": …}: "missing" (pypdfium2 is not installed), "open" (not a readable
    document: not a PDF, damaged, password-protected), "no-pages", "too-many" (more than `max_pages`; detail = how
    many) or "read" (the text could not be read). Never raises. Only the text is read — never the author metadata."""
    try:
        import pypdfium2 as pdfium
    except Exception as e:  # pragma: no cover - dependency missing
        return {"error": "missing", "detail": str(e)[:120]}
    try:
        pdf = pdfium.PdfDocument(data)
    except Exception as e:  # pdfium.PdfiumError: not a PDF, damaged, password-protected …
        return {"error": "open", "detail": f"{type(e).__name__}: {str(e)[:80]}"}
    try:
        n = len(pdf)
        if not n:
            return {"error": "no-pages", "detail": ""}
        if n > max_pages:
            return {"error": "too-many", "detail": n}
        pages = []
        for i in range(n):
            page = textpage = None
            try:
                page = pdf[i]
                textpage = page.get_textpage()
                pages.append((textpage.get_text_range() or "")[:PAGE_TEXT_MAX_CHARS])
            finally:
                for obj in (textpage, page):
                    try:
                        obj and obj.close()
                    except Exception:  # noqa: BLE001 — closing never matters
                        pass
        return {"pages": pages}
    except Exception as e:  # anything unexpected inside pdfium
        return {"error": "read", "detail": f"{type(e).__name__}: {str(e)[:80]}"}
    finally:
        try:
            pdf.close()
        except Exception:  # noqa: BLE001
            pass


def page_texts_isolated(data: bytes, max_pages: int, *, timeout: float = PARSE_TIMEOUT_S,
                        memory_mb: int | None = PARSE_MEMORY_MB) -> dict:
    """page_texts() in a child process, as analyze_pdf_isolated() runs analyze_pdf(): the same result, or, when
    the child gives none, {"error": "reader", "detail": "no result after 60 s" / "crashed (exit code -11)" /
    "crashed (out of memory)" / "no result"}."""
    res, why = _child_result(_pages_argv(max_pages, memory_mb), data, timeout)
    if why:
        return {"error": "reader", "detail": why}
    if not isinstance(res.get("pages"), list) and not res.get("error"):
        return {"error": "reader", "detail": "no result"}
    return res


def _child_main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m scripts.sync.crawl_pdf",
                                 description="Read one PDF from stdin; print analyze_pdf()'s (--analyze) or "
                                             "page_texts()'s (--pages N) result as JSON.")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--analyze", action="store_true")
    mode.add_argument("--pages", type=int, metavar="N", help="every page's text, at most N pages")
    ap.add_argument("--thumb", default=None, help="write the page-1 thumbnail here (WebP)")
    ap.add_argument("--memory-mb", type=int, default=None, help="memory cap (Linux)")
    args = ap.parse_args(argv)
    if args.memory_mb:
        limit_memory(args.memory_mb)      # before the file is read: it counts too
    data = sys.stdin.buffer.read()
    if args.pages is not None:
        res = page_texts(data, args.pages)
    else:
        res = analyze_pdf(data, Path(args.thumb) if args.thumb else None)
    # one ASCII line, last on stdout (anything printed before it is ignored)
    sys.stdout.buffer.write(b"\n" + json.dumps(res, ensure_ascii=True).encode("ascii") + b"\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(_child_main())
