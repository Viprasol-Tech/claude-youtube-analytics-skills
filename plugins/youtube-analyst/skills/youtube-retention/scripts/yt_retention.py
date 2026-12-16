#!/usr/bin/env python3
"""Turn a YouTube retention curve into timestamps, and the words spoken there.

  yt_retention.py show All.csv --duration 8:32 [--views 5400] [--srt captions.srt]
  yt_retention.py compare new.csv 8:32 old.csv 9:10

Reads the CSV downloaded from a video's retention chart in Studio ("Video position (%)", "Absolute audience
retention (%)") or the JSON of the Analytics API report (elapsedVideoTimeRatio, audienceWatchRatio).
A drop is only reported when it is steeper than the curve around it and, with --views, too large to be a few
viewers leaving by chance. No network calls. Exit codes: 0 = printed, 2 = the input could not be used.
"""
from __future__ import annotations

import argparse
import csv
import io
import itertools
import json
import math
import random
import re
import statistics
import sys
from typing import NamedTuple

INTRO = 30.0                        # YouTube's "intro" is the share still watching after 30 seconds
STEEP = 4.0                         # robust standard deviations steeper than the curve around it
MIN_STEP = 0.5                      # points of retention per 1% of the video
NEAR = 6                            # steps on each side that make up "the curve around it"
CHANCE = 0.05                       # accepted chance of one false drop in the whole curve, with --views
POSITION = ("video position (%)", "posição do vídeo (%)", "posición del vídeo (%)", "posición del video (%)")
WATCHED = ("absolute audience retention (%)", "retenção absoluta do público (%)", "retención absoluta de público (%)",
           "retención de audiencia absoluta (%)")


class Curve(NamedTuple):
    at: list[float]                 # share of the video, 0 to 1
    kept: list[float]               # percent of viewers (can exceed 100 through rewatching)


class Change(NamedTuple):
    start: float
    end: float
    points: float                   # retention lost (negative) or gained
    extra: float                    # the part beyond the usual decline


def seconds(text: str) -> float:
    m = re.fullmatch(r"(?:(\d+):)?(\d{1,2}):(\d{1,2})(?:[.,]\d+)?|(\d+(?:\.\d+)?)", text.strip())
    if not m:
        raise ValueError(f"{text!r} is not a duration; use 8:32, 1:02:03 or seconds")
    if m.group(4):
        return float(m.group(4))
    return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))


def clock(s: float) -> str:
    s = round(s)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def checked(points: list[tuple[float, float]]) -> Curve:
    points = sorted(points)
    if len(points) < 20:
        raise ValueError(f"only {len(points)} points: a Studio or API retention report has 100")
    if len({a for a, _ in points}) != len(points):
        raise ValueError("the same position appears twice: export one audience segment at a time")
    if not all(math.isfinite(a) and math.isfinite(k) and 0 <= a <= 1 and k >= 0 for a, k in points):
        raise ValueError("positions must be 0-100% of the video and retention 0% or more")
    return Curve([a for a, _ in points], [k for _, k in points])


def parse(raw: bytes) -> Curve:
    text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig", errors="replace")
    if text.lstrip()[:1] == "{":
        data = json.loads(text)
        names = [c.get("name") for c in data.get("columnHeaders", []) if isinstance(c, dict)]
        if "elapsedVideoTimeRatio" not in names or "audienceWatchRatio" not in names:
            raise ValueError("the JSON has no elapsedVideoTimeRatio and audienceWatchRatio columns")
        i, j = names.index("elapsedVideoTimeRatio"), names.index("audienceWatchRatio")
        rows = [(float(r[i]), float(r[j]) * 100) for r in data.get("rows") or []]
        # the API labels each interval by its END (0.01 to 1.0), Studio by its start (0 to 99)
        step = 1 / len(rows) if rows else 0
        return checked([(max(0.0, round(a - step, 6)), k) for a, k in rows])
    grid = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    if not grid:
        raise ValueError("the file is empty")
    head = [h.strip().lower() for h in grid[0]]
    col = next((head.index(n) for n in WATCHED if n in head), None)
    pos = next((head.index(n) for n in POSITION if n in head), None)
    if col is None or pos is None:
        raise ValueError(f"need the columns 'Video position (%)' and 'Absolute audience retention (%)', found {grid[0][:6]}. "
                         "'Detailed activity.csv' and the subscriber files have other columns: use All.csv or Organic.csv")

    def num(c: str) -> float:
        c = c.strip().rstrip("%")
        return float(c.replace(",", ".") if "," in c and "." not in c else c)
    rows = []
    for n, r in enumerate(grid[1:], 2):
        if len(r) <= max(col, pos) or not r[col].strip():
            continue
        try:
            rows.append((num(r[pos]) / 100, num(r[col])))
        except ValueError:
            raise ValueError(f"line {n}: {r[:3]} is not a pair of numbers") from None
    return checked(rows)


def kept_at(c: Curve, share: float) -> float:
    """Retention at a share of the video, by linear interpolation."""
    if share <= c.at[0]:
        return c.kept[0]
    for i in range(1, len(c.at)):
        if share <= c.at[i]:
            w = (share - c.at[i - 1]) / (c.at[i] - c.at[i - 1])
            return c.kept[i - 1] + w * (c.kept[i] - c.kept[i - 1])
    return c.kept[-1]


def poisson_tail(k: int, rate: float) -> float:
    """P(X >= k) for a Poisson count."""
    if k <= 0:
        return 1.0
    if rate > 500:
        return 0.5 * math.erfc((k - 0.5 - rate) / math.sqrt(2 * rate))
    term = total = math.exp(-rate)
    for i in range(1, k):
        term *= rate / i
        total += term
    return max(0.0, 1.0 - total)


def changes(c: Curve, skip: float, views: int | None) -> tuple[list[Change], list[Change], float]:
    """(drops, rises, usual step). The first `skip` share of the video is not judged: every opening is steep.

    Each step is compared with the median of its neighbours, so a smooth curve has no drops however steep it is. With
    `views`, a drop must also be more viewers than chance explains at the local rate, over all steps together."""
    d = [b - a for a, b in itertools.pairwise(c.kept)]
    judged = [i for i in range(len(d)) if c.at[i] >= skip]
    if len(judged) < 10:
        raise ValueError("the video is too short to look for drops")
    local = [statistics.median(d[max(0, i - NEAR):i] + d[i + 1:i + 1 + NEAR]) for i in range(len(d))]
    spread = 1.4826 * statistics.median(abs(d[i] - local[i]) for i in judged)
    mean_loss = max(0.0, -statistics.fmean(d[i] for i in judged))

    def real(i: int) -> bool:
        if abs(d[i] - local[i]) <= max(STEEP * spread, MIN_STEP):
            return False
        if not views:
            return True
        rate = max(-local[i], mean_loss) * views / 100
        return poisson_tail(round(abs(d[i]) * views / 100), rate) < CHANCE / len(judged)

    def merge(sign: int) -> list[Change]:
        found: list[Change] = []
        last = None
        for i in judged:
            extra = d[i] - local[i]
            if sign * extra <= 0 or sign * d[i] <= 0 or not real(i):
                continue
            end = c.at[i + 1]
            if found and last == i - 1:
                f = found[-1]
                found[-1] = Change(f.start, end, f.points + d[i], f.extra + extra)
            else:
                found.append(Change(c.at[i], end, d[i], extra))
            last = i
        return sorted(found, key=lambda f: -abs(f.extra))
    return merge(-1), merge(1), statistics.median(d[i] for i in judged)


# ---------------------------------------------------------------- captions
CUE = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})\s*-->\s*(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})")


def captions(text: str) -> list[tuple[float, float, str]]:
    """Cues of an SRT or VTT file as (start, end, words)."""
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("\r", "\n")):
        lines = block.strip().split("\n")
        for i, line in enumerate(lines):
            m = CUE.search(line)
            if m:
                g = [int(x or 0) for x in m.groups()]
                start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                words = " ".join(re.sub(r"<[^>]+>", "", x).strip() for x in lines[i + 1:] if x.strip())
                if words:
                    out.append((start, end, words))
                break
    if not out:
        raise ValueError("no timed captions found; use the .srt or .vtt of this video")
    return out


def said(cues: list[tuple[float, float, str]], start: float, end: float) -> str:
    """What was said in the window; when it is long, the END is kept, because that is next to the drop."""
    words = " ".join(w for a, b, w in cues if b > start and a < end)
    return words if len(words) <= 220 else "…" + words[-219:]


# ---------------------------------------------------------------- output
def show(c: Curve, length: float, views: int | None, cues: list | None, top: int) -> None:
    step = length / len(c.at)
    print(f"{clock(length)} video, {len(c.at)} points, one every {step:.1f} s")
    if views:
        print(f"{views:,} views: 1 point of retention = {views / 100:,.0f} views")
        if views < 100:
            print("under 100 views: YouTube itself shows no key moments here, and neither should you trust these")
    print(f"start {c.kept[0]:.0f}%", end="")
    if length > INTRO:
        intro = f"{kept_at(c, INTRO / length):.0f}%" if 2 * step <= INTRO else "not measurable (too few points)"
        print(f" | after 0:30 (the intro) {intro}", end="")
    print(f" | halfway {kept_at(c, 0.5):.0f}% | end {c.kept[-1]:.0f}% | average {statistics.fmean(c.kept):.0f}%")
    skip = max(INTRO if length >= 4 * INTRO else 0.1 * length, NEAR * step)
    drops, rises, usual = changes(c, skip / length, views)
    print(f"the first {clock(skip)} is not judged (every video loses viewers there); after it the usual loss is {abs(usual):.2f} points "
          f"per {step:.1f} s")
    if length < 60:
        print("note: YouTube shows key moments only from 60 seconds. For a Short, 'Stayed to watch' and average percentage viewed say more")
    if not views:
        print("note: without --views, chance losses of a few viewers can show up as drops")
    if cues and cues[-1][1] > length + 5:
        print(f"warning: the captions run to {clock(cues[-1][1])}, past the end of the video. Wrong --duration or wrong captions?")
    for name, found, hint in (("drops", drops, "viewers left or skipped ahead"),
                              ("rises", rises, "a part many rewatched or jumped to; it can also mean unclear")):
        if not found:
            print(f"\nno {name} that stand out from the curve around them")
            continue
        print(f"\n{name} that stand out from the curve around them ({hint}):")
        for f in sorted(found[:top], key=lambda f: f.start):
            a, b = f.start * length, f.end * length
            when = f"{a:.1f}-{b:.1f} s" if length < 60 else f"{clock(a)}-{clock(b)}"
            print(f"  {when}  {f.points:+.1f} points ({f.extra:+.1f} beyond the curve around it)")
            if cues:
                print(f"      said from {clock(max(0, a - 8))}: {said(cues, a - 8, b) or '(no speech)'}")
    print("\nnote: the curve says WHERE viewers left, not why. Watch those seconds, and compare with your own videos of the same "
          "length;\nYouTube publishes no number for a 'good' retention")


def show_compare(a: Curve, la: float, b: Curve, lb: float) -> None:
    print(f"{'moment':<14} {'A':>7} {'B':>7} {'A - B':>8}")
    shortest = min(la, lb)
    coarse = max(la / len(a.at), lb / len(b.at))                       # seconds per point: earlier moments are not measurable
    marks = [(clock(s), s / la, s / lb) for s in (5, 15, 30, 60, 120, 300) if 2 * coarse <= s < shortest]
    marks += [(f"{p:.0%} of video", p, p) for p in (0.25, 0.5, 0.75, 0.95)]
    for name, pa, pb in marks:
        ka, kb = kept_at(a, pa), kept_at(b, pb)
        print(f"{name:<14} {ka:>6.1f}% {kb:>6.1f}% {ka - kb:>+7.1f}")
    ma, mb = statistics.fmean(a.kept), statistics.fmean(b.kept)
    print(f"{'average':<14} {ma:>6.1f}% {mb:>6.1f}% {ma - mb:>+7.1f}")
    if max(la, lb) > 1.5 * shortest:
        print("note: the lengths differ a lot. Shorter videos keep a larger share, so compare the first minute, not the percentages")


# ---------------------------------------------------------------- self-test
def csv_of(values: list[float]) -> bytes:
    return ("Video position (%),Absolute audience retention (%)\n" +
            "".join(f"{i},{v:.2f}\n" for i, v in enumerate(values))).encode()


def self_test() -> None:
    vals, v = [], 100.0
    for i in range(100):
        vals.append(v)
        v -= 6 if i < 5 else 0.3
        v += {39: -5, 40: -4, 69: 4}.get(i, 0)                    # a cliff at 39-41% and a rewatched moment at 69%
    c = parse(csv_of(vals))
    assert len(c.at) == 100 and c.kept[0] == 100 and c.at[40] == 0.40
    drops, rises, usual = changes(c, 0.06, 10000)
    assert len(drops) == 1 and len(rises) == 1 and abs(usual + 0.3) < 1e-6, (drops, rises)
    assert abs(drops[0].start - 0.39) < 1e-9 and abs(drops[0].end - 0.41) < 1e-9 and abs(drops[0].extra + 9) < 0.02
    assert abs(rises[0].start - 0.69) < 1e-9 and rises[0].points > 3
    for curve in ([100 - 0.4 * i for i in range(100)], [30 + 70 / (1 + i / 10) for i in range(100)],
                  [100 * math.exp(-0.02 * i) for i in range(100)]):
        assert changes(parse(csv_of(curve)), 0.06, None)[:2] == ([], [])           # smooth curves have no drops
    assert abs(poisson_tail(3, 1.0) - (1 - 2.5 * math.exp(-1))) < 1e-12 and poisson_tail(0, 5) == 1
    rng, false = random.Random(5), 0                                               # constant loss of viewers: no drops
    for n in [100, 300, 1000] * 40:
        left, people = [], n
        for i in range(100):
            left.append(100 * people / n)
            people -= sum(rng.random() < (0.15 if i < 5 else 0.008) for _ in range(people))
        false += bool(changes(parse(csv_of(left)), 0.06, n)[0])
    assert false <= 12, false                                                      # 10% of 120 curves; the target is 5%
    cliff = parse(csv_of([90.0] * 20 + [60.0] * 80))                               # 0:08 of a 40-second Short
    assert [round(f.start, 2) for f in changes(cliff, 0.1, 500)[0]] == [0.19]
    assert said([(0, 9, "x" * 300 + " the end")], 0, 9).endswith("the end")
    assert abs(kept_at(c, 0.005) - 97) < 1e-6 and kept_at(c, 0) == 100
    api = {"columnHeaders": [{"name": "elapsedVideoTimeRatio"}, {"name": "audienceWatchRatio"}],
           "rows": [[(i + 1) / 100, x / 100] for i, x in enumerate(vals)]}
    d = parse(json.dumps(api).encode())
    assert max(abs(x - y) for x, y in zip(c.at + c.kept, d.at + d.kept, strict=True)) < 0.006      # same curve as Studio
    cues = captions("1\n00:00:01,000 --> 00:00:03,000\nHello <i>there</i>\n\n2\n00:00:09,500 --> 00:00:12,000\nBuy my course\n")
    assert cues[0][2] == "Hello there" and said(cues, 9, 10) == "Buy my course" and said(cues, 4, 8) == ""
    assert seconds("8:32") == 512 and seconds("1:02:03") == 3723 and seconds("95") == 95
    for bad in (b"", b"a,b\n1,2\n", csv_of([1, 2, 3]), b'{"rows": []}', b"Video position (%),Absolute audience retention (%)\nx,y\n"):
        try:
            parse(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    print("yt_retention self-test passed")


def read(path: str) -> bytes:
    with open(path, "rb") as fh:
        return fh.read()


def main() -> int:
    ap = argparse.ArgumentParser(description="YouTube audience retention to timestamps")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("show", help="where viewers leave or rewatch")
    s.add_argument("file")
    s.add_argument("--duration", required=True, help="length of the video, e.g. 8:32")
    s.add_argument("--views", type=int, help="views behind the curve, to hide noise")
    s.add_argument("--srt", help="captions of this video (.srt or .vtt)")
    s.add_argument("--top", type=int, default=5)
    c = sub.add_parser("compare", help="two videos at the same moments")
    for name in ("a", "duration_a", "b", "duration_b"):
        c.add_argument(name)
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        if a.cmd == "show":
            length = seconds(a.duration)
            if length < 10 or a.top < 1 or (a.views is not None and a.views < 1):
                raise ValueError("--duration must be at least 10 seconds, --views and --top at least 1")
            cues = captions(read(a.srt).decode("utf-8-sig", errors="replace")) if a.srt else None
            show(parse(read(a.file)), length, a.views, cues, a.top)
        elif a.cmd == "compare":
            la, lb = seconds(a.duration_a), seconds(a.duration_b)
            if min(la, lb) < 10:
                raise ValueError("durations must be at least 10 seconds")
            show_compare(parse(read(a.a)), la, parse(read(a.b)), lb)
        else:
            ap.print_help()
            return 2
        return 0
    except (OSError, ValueError, TypeError, IndexError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
