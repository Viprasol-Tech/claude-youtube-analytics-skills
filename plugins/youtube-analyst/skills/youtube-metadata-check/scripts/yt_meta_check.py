#!/usr/bin/env python3
"""Check a YouTube title, description, tags and chapters against the documented limits before upload.

  yt_meta_check.py --title "..." --description description.txt --tags "a, b, c" --duration 8:32
  yt_meta_check.py --json video.json            (a Data API video resource, or just its snippet)

Rules come from YouTube Help and the Data API reference (December 2026). Offline; nothing is uploaded or changed.
Exit codes: 0 = no errors, 1 = errors found, 2 = the input could not be read.
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from pathlib import Path

TITLE_MAX, DESCRIPTION_MAX, TAGS_MAX, ONE_TAG_MAX = 100, 5000, 500, 100
HASHTAGS_MAX, CHAPTERS_MIN, CHAPTER_SECONDS = 60, 3, 10
STAMP = re.compile(r"(?<![\d:])(?:(\d{1,2}):)?(\d{1,3}):(\d{2})(?![\d:])")
Result = list[tuple[str, str]]


def seconds(text: str) -> int:
    m = re.fullmatch(r"(?:(\d+):)?(\d{1,2}):(\d{2})|(\d+)", text.strip())
    if not m:
        raise ValueError(f"{text!r} is not a duration; use 8:32, 1:02:03 or seconds")
    return int(m.group(4)) if m.group(4) else int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))


def clock(s: int) -> str:
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def check_text(name: str, text: str, limit: int) -> Result:
    out: Result = []
    n, units = len(text), len(text.encode("utf-16-le", errors="surrogatepass")) // 2
    if n > limit:
        out.append(("error", f"{name}: {n} characters, the limit is {limit}"))
    elif units > limit:
        out.append(("warning", f"{name}: {n} characters, but {units} if emoji count double; YouTube does not say how it counts them"))
    else:
        out.append(("ok", f"{name}: {n} of {limit} characters"))
    if re.search(r"[<>]", text):
        out.append(("error", f"{name}: contains < or >, which YouTube rejects"))
    return out


def check_title(title: str) -> Result:
    if not title.strip():
        return [("error", "title: empty")]
    out = check_text("title", title, TITLE_MAX)
    if "\n" in title:
        out.append(("error", "title: contains a line break"))
    letters = [c for c in title if c.isalpha() and c.upper() != c.lower()]
    if len(letters) >= 12 and sum(c.isupper() for c in letters) > 0.8 * len(letters):
        out.append(("warning", "title: almost all capitals; YouTube advises against it"))
    if re.search(r"!{2,}", title):
        out.append(("warning", "title: repeated !!; YouTube advises against it"))
    return out


def hashtags(text: str) -> list[str]:
    no_urls = re.sub(r"https?://\S+", " ", text)
    return re.findall(r"(?<![\w&#/])#(\w*[^\W\d_]\w*)", no_urls)


def check_hashtags(title: str, description: str) -> Result:
    tags = hashtags(title) + hashtags(description)
    if len(tags) > HASHTAGS_MAX:
        return [("error", f"hashtags: {len(tags)}; above {HASHTAGS_MAX} YouTube ignores every one of them")]
    if not tags:
        return []
    return [("ok", f"hashtags: {len(tags)} (YouTube shows up to three, the ones it finds most engaging)")]


def chapter_lines(description: str) -> list[tuple[int, str]]:
    """Lines that start with a timestamp, as (seconds, title). A 'Correction:' block after the chapters is not part of them."""
    out = []
    for line in description.splitlines():
        if re.match(r"\s*corrections?\s*:", line, re.IGNORECASE):
            break
        bare = re.sub(r"^[\s\-–—*•·▶►(\[]+", "", line)
        m = STAMP.match(bare)
        if m and int(m.group(3)) < 60 and (m.group(1) is None or int(m.group(2)) < 60):
            at = int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
            out.append((at, bare[m.end():].strip(" -–—:|)]")))
    return out


def check_chapters(description: str, duration: int | None) -> Result:
    rows = chapter_lines(description)
    if not rows or (len(rows) < CHAPTERS_MIN and all(at for at, _ in rows)):       # "7:30 PM on this channel" is not a chapter
        zero = re.search(r"(?<![\d:])0?0:00(?![\d:])", description)
        return [("warning", "chapters: there is a 0:00, but not at the start of its line; put each timestamp first") if zero
                else ("info", "chapters: none in the description (YouTube may add automatic ones)")]
    out: Result = []
    if len(rows) < CHAPTERS_MIN:
        out.append(("error", f"chapters: {len(rows)} timestamps; YouTube needs at least {CHAPTERS_MIN}"))
    if rows[0][0] != 0:
        out.append(("error", f"chapters: the first one is {clock(rows[0][0])}; it must be 00:00"))
    for (a, name), (b, _) in itertools.pairwise(rows):
        if b <= a:
            out.append(("error", f"chapters: {clock(b)} comes after {clock(a)}; they must be in rising order"))
        elif b - a < CHAPTER_SECONDS:
            out.append(("error", f"chapters: '{name or clock(a)}' lasts {b - a} s; the minimum is {CHAPTER_SECONDS} s"))
    if duration is not None:
        last = rows[-1][0]
        if last >= duration:
            out.append(("error", f"chapters: {clock(last)} is past the end of the video ({clock(duration)})"))
        elif duration - last < CHAPTER_SECONDS:
            out.append(("error", f"chapters: the last one lasts {duration - last} s; the minimum is {CHAPTER_SECONDS} s"))
    unnamed = [clock(a) for a, name in rows if not name]
    if unnamed:
        out.append(("warning", f"chapters: no title at {', '.join(unnamed[:5])}"))
    return out or [("ok", f"chapters: {len(rows)}, starting at 00:00")]


def tags_length(tags: list[str]) -> int:
    """As the Data API documents it: separators count, and a tag with a space counts as if it were quoted."""
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(0, len(tags) - 1)


def check_tags(tags: list[str]) -> Result:
    if not tags:
        return [("info", "tags: none; that is fine, YouTube says they play a minimal role (mainly for common misspellings)")]
    n = tags_length(tags)
    out: Result = [("error", f"tags: {n} characters, the limit is {TAGS_MAX} (a tag with a space counts 2 extra)")
                   if n > TAGS_MAX else ("ok", f"tags: {n} of {TAGS_MAX} characters")]
    seen: set[str] = set()
    for t in tags:
        why = ("over 100 characters" if len(t) > ONE_TAG_MAX else "a single Latin character" if len(t) == 1 and ord(t) < 256
               else "a duplicate" if t.casefold() in seen else "")
        seen.add(t.casefold())
        if why:
            out.append(("warning", f"tags: '{t[:40]}' is {why}; YouTube drops it without telling you"))
        if re.search(r"[<>]", t):
            out.append(("error", f"tags: '{t[:40]}' contains < or >"))
    return out


def check_all(title: str | None, description: str | None, tags: list[str] | None, duration: int | None) -> Result:
    out: Result = []
    if title is not None:
        out += check_title(title)
    if description is not None:
        out += check_text("description", description, DESCRIPTION_MAX)
        out += check_chapters(description, duration)
    if title is not None or description is not None:
        out += check_hashtags(title or "", description or "")
    if tags is not None:
        out += check_tags(tags)
    return out


def from_json(text: str) -> tuple[str | None, str | None, list[str] | None]:
    data = json.loads(text)
    if isinstance(data, dict) and isinstance(data.get("items"), list) and data["items"]:
        if len(data["items"]) > 1:
            raise ValueError("the JSON holds several videos; pass one")
        data = data["items"][0]
    snip = data.get("snippet", data) if isinstance(data, dict) else None
    if not isinstance(snip, dict) or not {"title", "description", "tags"} & snip.keys():
        raise ValueError("the JSON needs a snippet with title, description or tags")
    title, description, tags = snip.get("title"), snip.get("description"), snip.get("tags")
    if not all(v is None or isinstance(v, str) for v in (title, description)):
        raise ValueError("title and description must be text")
    if tags is not None and not (isinstance(tags, list) and all(isinstance(t, str) for t in tags)):
        raise ValueError("tags must be a list of text")
    return title, description, tags


def self_test() -> None:
    def levels(result: Result, word: str) -> list[str]:
        return [lv for lv, text in result if word in text and lv in ("error", "warning")]
    good = "Intro line\n\n0:00 Intro\n0:45 The test\n12:10 Result\nhttps://x.com/#frag\n#basil #garden"
    assert not [r for r in check_all("How I grew basil", good, ["basil", "grow basil"], 900) if r[0] in ("error", "warning")]
    assert tags_length(["ab", "c d"]) == 2 + 5 + 1 and hashtags(good) == ["basil", "garden"]
    assert levels(check_title("x" * 101), "limit") == ["error"] and levels(check_title("a < b"), "rejects") == ["error"]
    assert levels(check_title("\U0001f331" * 60), "emoji") == ["warning"]
    assert levels(check_title("THIS IS ALL CAPITALS!!"), "YouTube advises") == ["warning", "warning"]
    assert levels(check_chapters("0:05 a\n1:00 b\n2:00 c", None), "00:00") == ["error"]
    assert levels(check_chapters("0:00 a\n1:00 b", None), "at least 3") == ["error"]
    assert levels(check_chapters("0:00 a\n0:05 b\n2:00 c", None), "lasts 5 s") == ["error"]
    assert levels(check_chapters("0:00 a\n2:00 b\n1:00 c", None), "rising") == ["error"]
    assert levels(check_chapters("0:00 a\n1:00 b\n2:00 c", 125), "last one lasts 5") == ["error"]
    assert levels(check_chapters("0:00 a\n1:00 b\n2:00 c", 100), "past the end") == ["error"]
    assert chapter_lines("- 1:02:03 - Deep part") == [(3723, "Deep part")] and chapter_lines("Meet at 10:30 today") == []
    fixed = "0:00 a\n1:00 b\n100:00 c\n\nCorrection:\n0:35 The pot is 12 cm"
    assert not levels(check_chapters(fixed, 7000), "") and chapter_lines(fixed)[2] == (6000, "c")
    assert not levels(check_chapters("Live at\n7:30 PM IST on this channel", None), "")
    assert levels(check_chapters("Intro 0:00\nEnd 2:00", None), "start of its line") == ["warning"]
    assert levels(check_hashtags("", " ".join(f"#t{i}" for i in range(61))), "ignores") == ["error"]
    assert check_hashtags("", " ".join(f"#t{i}" for i in range(60)))[0][0] == "ok" and hashtags("issue #12 &#39; a#b") == []
    assert levels(check_tags(["x" * 101, "a", "Basil", "basil"]), "drops") == ["warning"] * 3
    assert levels(check_tags([f"tag number {i}" for i in range(40)]), "limit") == ["error"]
    assert from_json('{"items":[{"snippet":{"title":"T","tags":["a"]}}]}') == ("T", None, ["a"])
    for bad in ("[]", "{}", '{"title": 5}', '{"tags": "a,b"}'):
        try:
            from_json(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    print("yt_meta_check self-test passed")


def main() -> int:
    ap = argparse.ArgumentParser(description="Check YouTube metadata against the documented limits")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--title")
    ap.add_argument("--description", metavar="FILE", help="text file with the description")
    ap.add_argument("--tags", help="comma-separated tags")
    ap.add_argument("--duration", help="length of the video, e.g. 8:32, to check the last chapter")
    ap.add_argument("--json", metavar="FILE", help="a Data API video resource or snippet")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        duration = seconds(a.duration) if a.duration else None
        if a.json:
            if not (a.title is None and a.description is None and a.tags is None):
                raise ValueError("use --json or the separate options, not both")
            title, description, tags = from_json(Path(a.json).read_text(encoding="utf-8-sig"))
        else:
            title = a.title
            description = Path(a.description).read_text(encoding="utf-8-sig") if a.description else None
            tags = [t.strip() for t in a.tags.split(",") if t.strip()] if a.tags is not None else None
        result = check_all(title, description, tags, duration)
        if not result:
            ap.print_help()
            return 2
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for level, text in result:
        print(f"{level:<8} {text}")
    errors = sum(level == "error" for level, _ in result)
    print(f"{errors} errors, {sum(level == 'warning' for level, _ in result)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
