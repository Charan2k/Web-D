#!/usr/bin/env python3
"""Check index.html and assets/*.css for broken references.

Fails on:
  - root-absolute paths ("/x"), which break when the site is served from /Web-D/
  - local files that don't exist, and in-page "#fragment" links with no matching id
  - with --online: YouTube videos or GitHub repos that are gone

Usage: python3 tools/check.py [--online]
"""
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

ROOT = Path(__file__).resolve().parent.parent
REF_ATTRS = {"href", "src", "poster"}
CSS_URL = re.compile(r"url\(\s*['\"]?([^'\")]+)")
CSS_DATA_URI = re.compile(r"url\(\s*(['\"])data:.*?\1\s*\)")  # may contain url(#id) of its own
YOUTUBE_ID = re.compile(r"^[\w-]{11}$")


class RefCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "id":
                self.ids.add(value)
            elif name in REF_ATTRS and value:
                self.refs.append(value)


def collect():
    """Yield (source file, reference) pairs, plus the set of ids in the page."""
    page = RefCollector()
    page.feed((ROOT / "index.html").read_text())
    refs = [(ROOT / "index.html", r) for r in page.refs]
    for css in (ROOT / "assets").glob("*.css"):
        text = CSS_DATA_URI.sub("", css.read_text())
        refs += [(css, r) for r in CSS_URL.findall(text)]
    return refs, page.ids


def check_local(source, ref, ids):
    if ref.startswith("/") and not ref.startswith("//"):
        return "root-absolute path (breaks under /Web-D/)"
    if ref.startswith("#"):
        return None if ref == "#" or ref[1:] in ids else "no element with this id"
    if not (source.parent / urlparse(ref).path).exists():
        return "file not found"
    return None


def status(url):
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "web-d-check"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def check_online(ref):
    """Return an error string for a dead YouTube/GitHub link, or None. Other hosts are skipped."""
    url = urlparse(ref)
    if url.netloc == "www.youtube.com":
        video = parse_qs(url.query).get("v", [""])[0]
        if not YOUTUBE_ID.match(video):
            return "not a YouTube watch link"
        oembed = "https://www.youtube.com/oembed?format=json&url=" + quote(ref, safe="")
        return None if status(oembed) == 200 else "video unavailable"
    if url.netloc == "github.com":
        return None if status(ref) == 200 else "GitHub page not found"
    return None


def main():
    online = "--online" in sys.argv[1:]
    refs, ids = collect()
    failures = []
    for source, ref in refs:
        scheme = urlparse(ref).scheme
        if scheme in ("mailto", "data"):
            continue
        error = check_online(ref) if scheme in ("http", "https") and online else (
            None if scheme in ("http", "https") else check_local(source, ref, ids))
        if error:
            failures.append(f"{source.relative_to(ROOT)}: {ref} → {error}")
    for line in failures:
        print(line)
    print(f"{len(refs)} references checked{' (with online checks)' if online else ''}, {len(failures)} broken")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
