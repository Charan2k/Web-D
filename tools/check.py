#!/usr/bin/env python3
"""Check index.html for broken references.

Fails on:
  - root-absolute paths ("/x"), which break when the site is served from /Web-D/
  - local files that don't exist under exactly that name (GitHub Pages is case-sensitive, macOS isn't)
  - in-page "#fragment" links with no matching id
  - a YouTube thumbnail that isn't inside a link to the same video
  - with --online: YouTube videos or GitHub pages that answer with a client error (4xx)

Online answers that are neither alive nor gone (rate limits, 5xx, timeouts) print as warnings
without failing. Other external links (LinkedIn, LeetCode, fonts, thumbnails) are not fetched:
LinkedIn refuses automated requests, and a removed video's thumbnail still returns 200.
assets/site.css is not scanned: its only url() is an inline data: image.

Usage: python3 tools/check.py [--online]
"""
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
REF_ATTRS = {"href", "src", "poster"}
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
THUMBNAIL_ID = re.compile(r"^https://i\.ytimg\.com/vi/([\w-]{11})/")


def youtube_id(href):
    url = urlparse(href or "")
    if url.netloc == "youtu.be":
        return url.path.lstrip("/")
    return parse_qs(url.query).get("v", [""])[0]


class PageScanner(HTMLParser):
    """Collects references and ids, and flags thumbnails that sit outside a link to their own video."""

    def __init__(self):
        super().__init__()
        self.refs, self.ids, self.mismatches = [], set(), []
        self.link = None  # href of the <a> we are inside, if any

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        self.refs += [value for name, value in attrs.items() if name in REF_ATTRS and value]
        if tag == "a":
            self.link = attrs.get("href") or ""
        thumbnail = THUMBNAIL_ID.match(attrs.get("src") or "") if tag == "img" else None
        if thumbnail and youtube_id(self.link) != thumbnail[1]:
            self.mismatches.append(f"thumbnail {attrs['src']} is not inside a link to video {thumbnail[1]}")

    def handle_endtag(self, tag):
        if tag == "a":
            self.link = None


def kind(url):
    if url.scheme in ("mailto", "data"):
        return "skipped"
    return "external" if url.scheme or url.netloc else "local"


def check_local(ref, url, ids):
    """Return an error string, or None if the reference resolves."""
    if ref.startswith("/"):
        return "root-absolute path (breaks under /Web-D/)"
    if not url.path:
        return None if not url.fragment or url.fragment in ids else "no element with this id"
    folder = ROOT
    for part in filter(None, unquote(url.path).split("/")):
        if part not in os.listdir(folder):  # exact, case-sensitive match
            return "file not found (names are case-sensitive on GitHub Pages)"
        folder = folder / part
    return None


def probe_url(url):
    """The URL whose HTTP status tells whether `url` is alive, or None for hosts we don't fetch."""
    if url.netloc in YOUTUBE_HOSTS:
        # Watch pages answer 200 even for removed videos; oEmbed answers 4xx for them.
        watch = "https://www.youtube.com/watch?v=" + youtube_id(url.geturl())
        return "https://www.youtube.com/oembed?format=json&url=" + quote(watch, safe="")
    if url.netloc == "github.com":
        return url.geturl()
    return None


def verdict(probe):
    """('alive' | 'gone' | 'unknown', detail) for a HEAD request to `probe`."""
    request = urllib.request.Request(probe, method="HEAD", headers={"User-Agent": "web-d-check"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            code = response.status
    except urllib.error.HTTPError as error:
        code = error.code
    except OSError as failure:  # timeouts, DNS and TLS errors say nothing about the link itself
        return "unknown", str(failure)
    if 200 <= code < 300:
        return "alive", code
    if 400 <= code < 500 and code not in (408, 429):
        return "gone", code
    return "unknown", code


def main():
    online = "--online" in sys.argv[1:]
    page = PageScanner()
    page.feed((ROOT / "index.html").read_text())
    problems, warnings = list(page.mismatches), []
    counts = Counter()

    for ref in page.refs:
        url = urlparse(ref)
        ref_kind = kind(url)
        counts[ref_kind] += 1
        if ref_kind == "local":
            error = check_local(ref, url, page.ids)
            if error:
                problems.append(f"{ref} → {error}")
        elif ref_kind == "external" and online and (probe := probe_url(url)):
            counts["fetched"] += 1
            state, detail = verdict(probe)
            if state == "gone":
                problems.append(f"{ref} → gone (HTTP {detail})")
            elif state == "unknown":
                warnings.append(f"{ref} → could not tell ({detail})")

    for line in problems:
        print("FAIL", line)
    for line in warnings:
        print("WARN", line)
    fetched = f"{counts['fetched']} fetched" if online else "none fetched; add --online to check YouTube and GitHub"
    print(f"{counts['local']} local and {counts['external']} external references ({fetched}): "
          f"{len(problems)} problems, {len(warnings)} warnings")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
