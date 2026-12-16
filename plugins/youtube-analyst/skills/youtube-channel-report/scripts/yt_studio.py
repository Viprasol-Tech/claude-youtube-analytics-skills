#!/usr/bin/env python3
"""Honest statistics from YouTube Studio exports (Advanced Mode > Export current view > CSV).

  yt_studio.py report "Table data.csv" [--top 10]
  yt_studio.py compare "Table data.csv" VIDEO_ID_A VIDEO_ID_B
  yt_studio.py mix traffic-before.csv traffic-after.csv
  yt_studio.py plan --ctr 5 --lift 20

report   which videos are unusual FOR THIS CHANNEL, Shorts-length and long videos apart
compare  is the click-through rate of two videos different beyond sampling noise?
mix      did CTR change because the thumbnails did better, or because the traffic came from elsewhere?
plan     impressions needed per option before a CTR difference can be seen

Reads old and new column names (Impressions / Thumbnail impressions), English, Portuguese, Spanish and Japanese
headers, and decimal commas. Files stay on this computer; no network calls.
Exit codes: 0 = printed, 2 = the file or arguments could not be used.
"""
from __future__ import annotations

import argparse
import csv
import io
import math
import random
import re
import statistics
import sys
from typing import NamedTuple

Z95 = 1.959963984540054
Z80 = 0.8416212335729143
SHORTS_MAX_SECONDS = 180          # a Short is vertical or square AND up to 3 minutes; the export shows only length
MIN_GROUP = 8                     # fewer videos than this give no useful "typical" range
THIN_IMPRESSIONS = 1000
# Robust standard deviations from the median before a video counts as unusual, by group size. Calibrated by simulation so
# that an ordinary group with nothing unusual in it gets a flag in 2.5% of cases per metric, under 5% for CTR and views.
CUTOFF = [(8, 6.0), (10, 5.5), (12, 5.2), (16, 4.7), (20, 4.5), (30, 4.25), (50, 4.1)]

COLUMNS = {
    "id": ["content", "video", "conteúdo", "contenido", "動画"],
    "title": ["video title", "título do vídeo", "título del vídeo", "título del video", "動画のタイトル"],
    "published": ["video publish time", "horário de publicação do vídeo", "hora de publicación del vídeo",
                  "hora de publicación del video", "動画公開時刻"],
    "duration": ["duration", "duração", "duración", "長さ"],
    "source": ["traffic source", "origem do tráfego", "fuente de tráfico", "トラフィック ソース"],
    "impressions": ["thumbnail impressions", "impressions", "impressões", "impresiones", "インプレッション数"],
    "ctr": ["thumbnail click-through rate (%)", "impressions click-through rate (%)", "taxa de cliques de impressões (%)",
            "porcentaje de clics de las impresiones (%)", "インプレッションのクリック率 (%)"],
    "engaged": ["engaged views"],
    "views": ["views", "visualizações", "visualizaciones", "視聴回数"],
    "avd": ["average view duration", "duração média da visualização", "duración media de las visualizaciones",
            "平均視聴時間"],
    "apv": ["average percentage viewed (%)"],
    "stayed": ["stayed to watch (%)"],
}
TOTAL_LABELS = {"total", "合計", "gesamt", "totale", "totaal"}


# ---------------------------------------------------------------- reading
def decode(raw: bytes) -> str:
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def seconds(text: str) -> float | None:
    """'0:06:21', '1:05' or '2296' to seconds."""
    if not text:
        return None
    parts = text.split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return None
    if len(nums) > 3 or any(n < 0 for n in nums):
        return None
    total = 0.0
    for n in nums:
        total = total * 60 + n
    return total


def sums_the_rest(rows: list[dict], decimal_comma: bool) -> bool:
    """True when the first traffic-source row holds as many impressions as all others together."""
    if "source" not in rows[0] or "impressions" not in rows[0] or len(rows) < 3:
        return False
    n = [number(r["impressions"], decimal_comma) or 0.0 for r in rows]
    return n[0] > 0 and abs(n[0] - sum(n[1:])) <= 0.005 * n[0]


class Table(NamedTuple):
    rows: list[dict]              # column key -> text
    total: dict | None
    columns: dict[str, str]       # column key -> header in the file
    decimal_comma: bool


def read_table(raw: bytes) -> Table:
    text = decode(raw)
    grid = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    if not grid:
        raise ValueError("the file is empty")
    header = [h.strip() for h in grid[0]]
    lower = [h.lower() for h in header]
    where: dict[str, int] = {}
    for key, names in COLUMNS.items():
        for name in names:
            if name in lower:
                where[key] = lower.index(name)
                break
    if "id" in where and {"date", "data", "fecha", "日付"} & set(lower):
        raise ValueError("this is 'Chart data.csv' (one row per video and day). Use 'Table data.csv' from the same zip")
    if "id" not in where and "source" not in where:
        raise ValueError(f"not a Studio 'Table data.csv' by Content or Traffic source; columns found: {header[:8]}. "
                         "Switch Studio to English and export again if the headers are in another language")
    body = [[c.strip() for c in r] + [""] * (len(header) - len(r)) for r in grid[1:]]
    cells = [r[i] for r in body for k, i in where.items() if k in {"ctr", "apv", "stayed", "impressions", "views"}]
    comma = any(re.fullmatch(r"-?\d+,(?:\d{1,2}|\d{4,})", c) for c in cells)
    rows = [{k: r[i] for k, i in where.items()} for r in body]
    first = "id" if "id" in where else "source"
    total = None
    keep = []
    for i, r in enumerate(rows):
        blank = first == "id" and {"title", "published"} <= where.keys() and not (r["title"] or r["published"])
        if total is None and (r[first].lower() in TOTAL_LABELS or (i == 0 and (blank or sums_the_rest(rows, comma)))):
            total = r                                        # the second test finds a Total row in any language
        else:
            keep.append(r)
    if not keep:
        raise ValueError("the table has no rows besides the total")
    if first == "id" and len({r["id"] for r in keep}) != len(keep):
        raise ValueError("the same video appears in several rows: use 'Table data.csv' of the Content view, not a daily or "
                         "combined table")
    return Table(keep, total, {k: header[i] for k, i in where.items()}, comma)


def number(text: str | None, decimal_comma: bool = False) -> float | None:
    """A cell as a number; blank means 'no data', never zero."""
    t = (text or "").strip().rstrip("%").replace("\u00a0", "").replace("\u202f", "")
    if not t:
        return None
    if decimal_comma:
        if "," in t or re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", t):        # 1.863,33 and 9.000 use dots for thousands
            t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", "")
    try:
        v = float(t)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


# ---------------------------------------------------------------- statistics
def wilson(x: float, n: float) -> tuple[float, float]:
    """95% Wilson score interval for x successes in n trials (NIST e-Handbook 7.2.4.1)."""
    p, z2 = x / n, Z95 * Z95
    mid = p + z2 / (2 * n)
    half = Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
    lo, hi = (mid - half) / (1 + z2 / n), (mid + half) / (1 + z2 / n)
    return (0.0 if x <= 0 else max(0.0, lo)), (1.0 if x >= n else min(1.0, hi))


def two_proportions(x1: int, n1: int, x2: int, n2: int) -> tuple[str, float]:
    """(test name, two-sided p). Fisher's exact test when an expected count is under 5, otherwise the z test."""
    k, n = x1 + x2, n1 + n2
    if k in (0, n):
        return "z test", 1.0
    if min(k, n - k) * min(n1, n2) / n >= 5:
        p = k / n
        z = (x1 / n1 - x2 / n2) / math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
        return "z test", math.erfc(abs(z) / math.sqrt(2))

    def logc(a: int, b: int) -> float:
        return math.lgamma(a + 1) - math.lgamma(b + 1) - math.lgamma(a - b + 1)
    lo, hi = max(0, k - n2), min(k, n1)
    logs = {i: logc(n1, i) + logc(n2, k - i) - logc(n, k) for i in range(lo, hi + 1)}
    cut = logs[x1] + 1e-9
    return "Fisher's exact test", min(1.0, math.fsum(math.exp(v) for v in logs.values() if v <= cut))


def needed(p1: float, p2: float) -> int:
    """Impressions per option for 80% power at 5% two-sided (normal approximation)."""
    mean = (p1 + p2) / 2
    top = Z95 * math.sqrt(2 * mean * (1 - mean)) + Z80 * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))
    return math.ceil(top * top / (p1 - p2) ** 2)


def cutoff(n: int) -> float:
    return [c for size, c in CUTOFF if size <= n][-1]


def robust(values: list[float]) -> tuple[float, float]:
    """(median, robust standard deviation) from the median absolute deviation."""
    med = statistics.median(values)
    return med, 1.4826 * statistics.median(abs(v - med) for v in values)


# ---------------------------------------------------------------- videos
class Video(NamedTuple):
    vid: str
    title: str
    length: float | None
    views: float | None           # engaged views when the file has them
    impressions: int | None
    ctr: float | None             # fraction
    avd: float | None
    apv: float | None
    stayed: float | None

    @property
    def clicks(self) -> int:
        """Estimated: the export has no clicks column and Views is not it (CTR uses only counted impressions)."""
        return round(self.impressions * self.ctr)


def videos(t: Table) -> list[Video]:
    if "id" not in t.columns:
        raise ValueError("this is a traffic-source table; use the 'mix' command, or export the Content view")
    out = []
    for r in t.rows:
        def num(key: str, row: dict = r) -> float | None:
            return number(row.get(key), t.decimal_comma)
        n, ctr = num("impressions"), num("ctr")
        has = n is not None and n >= 1 and ctr is not None and 0 <= ctr <= 100
        views = num("engaged") if "engaged" in t.columns else num("views")
        out.append(Video(r["id"], r.get("title") or r["id"], seconds(r.get("duration", "")), views,
                         int(n) if has else None, ctr / 100 if has else None, seconds(r.get("avd", "")),
                         num("apv"), num("stayed")))
    return out


def unusual_ctr(group: list[Video]) -> dict[str, float]:
    """Video id -> distance from the channel's typical CTR; 1 or more (either side) means unusual.

    Works on the log-odds scale and adds each video's own sampling error to the normal spread between videos, so a high
    CTR on 60 impressions is not called a hit and a tiny gap on a million impressions is not called a problem."""
    pool = [v for v in group if v.ctr is not None and v.impressions >= THIN_IMPRESSIONS]
    if len(pool) < MIN_GROUP:
        return {}
    odds = {v.vid: (v.clicks + 0.5, v.impressions - v.clicks + 0.5) for v in pool}         # 0.5 keeps 0 clicks usable
    logit = {k: math.log(x / y) for k, (x, y) in odds.items()}
    med, spread = robust(list(logit.values()))
    limit = cutoff(len(pool))
    return {k: (logit[k] - med) / math.hypot(spread, math.sqrt(1 / x + 1 / y)) / limit for k, (x, y) in odds.items()}


def unusual_views(group: list[Video]) -> dict[str, float]:
    """Video id -> distance from the typical number of views on a log scale; 1 or more means unusual."""
    pool = [v for v in group if v.views and v.views > 0]
    if len(pool) < MIN_GROUP:
        return {}
    logs = {v.vid: math.log(v.views) for v in pool}
    med, spread = robust(list(logs.values()))
    return {k: (x - med) / spread / cutoff(len(pool)) for k, x in logs.items()} if spread > 0 else {}


def clock(s: float | None) -> str:
    if s is None:
        return "-"
    s = round(s)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def short(text: str, width: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= width else text[:width - 1] + "…"


def show_group(name: str, group: list[Video], top: int, word: str) -> None:
    def med(get) -> float | None:
        vals = [x for v in group if (x := get(v)) is not None]
        return statistics.median(vals) if vals else None
    n = sum(v.impressions or 0 for v in group)
    ctr = sum(v.clicks for v in group if v.ctr is not None) / n if n else None
    parts = [f"median {word} {m:,.0f}" if (m := med(lambda v: v.views)) is not None else "",
             f"CTR {ctr:.2%} over {n:,} impressions" if ctr is not None else "",
             f"median view duration {clock(m)}" if (m := med(lambda v: v.avd)) is not None else "",
             f"median watched {m:.0f}%" if (m := med(lambda v: v.apv)) is not None else "",
             f"median stayed to watch {m:.0f}%" if (m := med(lambda v: v.stayed)) is not None else ""]
    print(f"\n{name}: {len(group)} videos; " + ", ".join(p for p in parts if p))
    if len(group) < MIN_GROUP:
        print(f"  fewer than {MIN_GROUP} videos: too few to say what is typical")
        return
    typical = med(lambda v: v.views)
    if typical:
        best = sorted((v for v in group if v.views), key=lambda v: -v.views)[:3]
        print(f"  most {word} (a ranking, not a finding): " +
              "; ".join(f"{short(v.title, 34)} {v.views:,.0f} ({v.views / typical:.1f}x the median)" for v in best))
    zc, zv = unusual_ctr(group), unusual_views(group)
    flagged = [v for v in group if abs(zc.get(v.vid, 0)) >= 1 or abs(zv.get(v.vid, 0)) >= 1]
    if not zv and sum(1 for v in group if v.views) >= MIN_GROUP:
        print(f"  {word} not judged: at least half of the videos have the same number, so there is no normal spread")
    if not zc and any(v.ctr is not None for v in group):
        print(f"  CTR not judged: fewer than {MIN_GROUP} videos have {THIN_IMPRESSIONS:,} impressions")
    if not flagged:
        print("  no video stands out from this channel's normal spread" if zc or zv else "  nothing could be judged")
        return
    def strength(v: Video) -> float:
        return max((zc.get(v.vid, 0.0), zv.get(v.vid, 0.0)), key=abs)
    for label, part in (("ABOVE this channel's normal range", [v for v in flagged if strength(v) > 0]),
                        ("BELOW it", [v for v in flagged if strength(v) < 0])):
        if not part:
            continue
        part.sort(key=lambda v: abs(strength(v)), reverse=True)
        print(f"  {label}: {len(part)} of {len(group)}")
        print(f"  {'video':<42} {word:>13} {'CTR (95% range)':>22}  why")
        for v in part[:top]:
            why = [f"{word} {'high' if zv[v.vid] > 0 else 'low'}"] if abs(zv.get(v.vid, 0)) >= 1 else []
            if abs(zc.get(v.vid, 0)) >= 1:
                why.append(f"CTR {'high' if zc[v.vid] > 0 else 'low'}")
            rng = "-"
            if v.ctr is not None:
                lo, hi = wilson(v.clicks, v.impressions)
                rng = f"{v.ctr:.1%} ({lo:.1%}-{hi:.1%})"
            views = "-" if v.views is None else f"{v.views:,.0f}"
            print(f"  {short(v.title, 42):<42} {views:>13} {rng:>22}  {', '.join(why)}")


def show_report(t: Table, top: int) -> None:
    vids = videos(t)
    word = "engaged views" if "engaged" in t.columns else "views"
    print(f"{len(vids)} videos; columns used: {', '.join(t.columns.values())}")
    if word == "views":
        print("note: no 'Engaged views' column. Since August 2026 'Views' counts from the first frame and since 16 November "
              "2026 includes TV co-viewers, so do not compare Views across those dates")
    if len(vids) >= 500:
        print("note: Studio exports stop at 500 rows; older or smaller videos may be missing")
    brief = [v for v in vids if v.length is not None and v.length <= SHORTS_MAX_SECONDS]
    long = [v for v in vids if v.length is not None and v.length > SHORTS_MAX_SECONDS]
    rest = [v for v in vids if v.length is None]
    for name, group in (("Up to 3 minutes (most are Shorts)", brief), ("Longer than 3 minutes", long),
                        ("Length unknown", rest)):
        if group:
            show_group(name, group, top, word)
    thin = sum(1 for v in vids if v.ctr is not None and v.impressions < THIN_IMPRESSIONS)
    if thin:
        print(f"\n{thin} videos have under {THIN_IMPRESSIONS:,} impressions: their CTR is mostly noise and is not judged")
    print("\nnote: the cut-off is strict on purpose: a channel where nothing is unusual gets a flag here less than 1 time in 20")
    print("note: newer videos have had less time to collect views. 'Unusual' is a reason to look, not a cause")


def show_compare(t: Table, a: str, b: str) -> None:
    by_id = {v.vid: v for v in videos(t)}
    pair = []
    for want in (a, b):
        v = by_id.get(want.strip())
        if v is None:
            raise ValueError(f"video {want!r} is not in the file (use the ID from the Content column)")
        if v.ctr is None:
            raise ValueError(f"video {want!r} has no impressions or CTR in this export")
        pair.append(v)
    if pair[0].vid == pair[1].vid:
        raise ValueError("give two different videos")
    for label, v in zip("AB", pair, strict=True):
        lo, hi = wilson(v.clicks, v.impressions)
        print(f"{label}  {v.ctr:.2%}  95% range {lo:.2%} to {hi:.2%}  about {v.clicks:,} clicks of {v.impressions:,}  "
              f"{short(v.title, 60)}")
    va, vb = pair
    name, p = two_proportions(va.clicks, va.impressions, vb.clicks, vb.impressions)
    print(f"{name}: p = {p:.4f}" if p >= 0.0001 else f"{name}: p < 0.0001")
    if p < 0.05:
        print("the rates differ by more than sampling noise")
    else:
        print("the difference could easily be sampling noise")
        if va.ctr != vb.ctr and 0 < va.ctr < 1 and 0 < vb.ctr < 1:
            print(f"if the true rates were these, you would need about {needed(va.ctr, vb.ctr):,} impressions each to see it")
    print("this is NOT proof that a thumbnail or title caused it: the two videos had different topics, ages and traffic "
          "sources,\nand one viewer can be shown a thumbnail several times. Use YouTube's own A/B test for that")


# ---------------------------------------------------------------- traffic mix
def sources(t: Table) -> dict[str, tuple[float, float]]:
    """Source -> (impressions, clicks), for sources that have thumbnails."""
    if "source" not in t.columns or "ctr" not in t.columns or "impressions" not in t.columns:
        raise ValueError("need a 'Traffic source' table with impressions and click-through rate columns")
    out: dict[str, tuple[float, float]] = {}
    for r in t.rows:
        n, ctr = number(r["impressions"], t.decimal_comma), number(r["ctr"], t.decimal_comma)
        if n and ctr is not None and n > 0:
            if r["source"] in out:
                raise ValueError(f"'{r['source']}' appears twice: export the top-level traffic source view, not a drill-down")
            out[r["source"]] = (n, n * ctr / 100)
    if not out:
        raise ValueError("no traffic source has impressions and a click-through rate")
    return out


def decompose(before: dict, after: dict) -> tuple[float, float, list[tuple]]:
    """Kitagawa split of the CTR change into (traffic mix, rate within sources, rows)."""
    n0, n1 = sum(n for n, _ in before.values()), sum(n for n, _ in after.values())
    c0 = sum(x for _, x in before.values()) / n0
    c1 = sum(x for _, x in after.values()) / n1
    mix = rate = 0.0
    rows = []
    for s in sorted(before.keys() | after.keys(), key=lambda k: -(after.get(k, (0, 0))[0] + before.get(k, (0, 0))[0])):
        a, b = before.get(s), after.get(s)
        w0, w1 = (a[0] / n0 if a else 0.0), (b[0] / n1 if b else 0.0)
        r0 = a[1] / a[0] if a else b[1] / b[0]               # a source seen in one period only: all of it is mix
        r1 = b[1] / b[0] if b else r0
        mix += (w1 - w0) * ((r0 + r1) / 2 - (c0 + c1) / 2)
        rate += (r1 - r0) * (w0 + w1) / 2
        rows.append((s, w0, w1, r0 if a else None, r1 if b else None))
    return mix, rate, rows


def show_mix(t0: Table, t1: Table) -> None:
    before, after = sources(t0), sources(t1)
    common = before.keys() & after.keys()
    if not common:
        raise ValueError("the two files share no traffic source: export both with Studio in the same language")
    mix, rate, rows = decompose(before, after)

    def overall(d: dict) -> float:
        return sum(x for _, x in d.values()) / sum(n for n, _ in d.values())
    c0, c1 = overall(before), overall(after)
    print(f"overall CTR {c0:.2%} -> {c1:.2%} ({(c1 - c0) * 100:+.2f} points)")
    print(f"  from a different traffic mix:      {mix * 100:+.2f} points")
    print(f"  from better or worse click rates:  {rate * 100:+.2f} points")

    def pct(v: float | None) -> str:
        return "-" if v is None else f"{v:.2%}"
    print(f"\n{'source':<26} {'share before':>12} {'after':>7} {'CTR before':>11} {'after':>7}")
    for s, w0, w1, r0, r1 in rows:
        print(f"{short(s, 26):<26} {w0:>12.0%} {w1:>7.0%} {pct(r0):>11} {pct(r1):>7}")
    n0, n1 = sum(n for n, _ in before.values()), sum(n for n, _ in after.values())
    matched = min(sum(before[s][0] for s in common) / n0, sum(after[s][0] for s in common) / n1)
    if matched < 0.8:
        print(f"\nwarning: only {matched:.0%} of the impressions come from sources present in both files; a source that appears "
              "or disappears\nis counted as traffic mix. Check that both exports use the same view and language")
    # sampling error of the click-rate part (the weights are treated as known)
    var = sum(((before[s][0] / n0 + after[s][0] / n1) / 2) ** 2 *
              sum(max(x, 0.5) / n * (1 - min(x / n, 0.999)) / n for n, x in (before[s], after[s])) for s in common)
    noise = Z95 * math.sqrt(var)
    print(f"\nclick-rate part with its 95% range: {(rate - noise) * 100:+.2f} to {(rate + noise) * 100:+.2f} points")
    if abs(c1 - c0) < 0.00005:
        print("the overall CTR did not change")
    elif abs(rate) <= noise and abs(mix) <= abs(rate):
        print("the change is within sampling noise: there is nothing to explain yet")
    elif abs(rate) <= noise:
        print("the click rates did not measurably change; what moved the total is where the impressions came from")
    elif (c1 - c0) * rate < 0:
        print("the overall CTR and the click rates inside the sources moved in OPPOSITE directions: judge the thumbnails by the "
              "rows, not by the total")
    elif abs(mix) > abs(rate):
        print("most of the change is where the impressions came from, not how well the thumbnails did")
    else:
        print("most of the change is in the click rates themselves")
    print("note: CTR usually falls when YouTube shows a video more widely, for example on Home. That is normal")


def show_plan(ctr: float, lift: float) -> None:
    if not 0 < ctr < 100 or lift == 0 or not 0 < ctr * (1 + lift / 100) < 100:
        raise ValueError("--ctr must be a percentage such as 5, and --lift a non-zero relative change such as 20")
    p1, p2 = ctr / 100, ctr * (1 + lift / 100) / 100
    n = needed(p1, p2)
    print(f"to see a change from {p1:.2%} to {p2:.2%} ({lift:+g}%): about {n:,} impressions per option")
    print("(80% chance of seeing it, 5% false-alarm rate; real tests need more, because impressions are not independent)")


# ---------------------------------------------------------------- self-test
def self_test() -> None:
    lo, hi = wilson(50, 1000)
    assert (round(lo * 100, 2), round(hi * 100, 2)) == (3.81, 6.53)
    assert wilson(0, 50)[0] == 0 and abs(wilson(0, 50)[1] - 0.071348) < 1e-6 and wilson(50, 50)[1] == 1
    assert round(two_proportions(50, 1000, 70, 1000)[1], 4) == 0.0597
    assert two_proportions(500, 10000, 700, 10000)[1] < 1e-4
    name, p = two_proportions(0, 5, 5, 5)                     # by hand: 2 / C(10, 5)
    assert name.startswith("Fisher") and abs(p - 2 / 252) < 1e-9, p
    assert two_proportions(0, 10, 0, 10)[1] == 1.0
    assert abs(needed(0.05, 0.07) - 2210) < 10 and abs(needed(0.05, 0.055) - 31234) < 60

    head = "Content,Video title,Video publish time,Duration,Engaged views,Views,Thumbnail impressions,Thumbnail click-through rate (%)\n"
    rows = ["Total,,,,1,1,1,5"]
    for i in range(12):
        rows.append(f'v{i:02d},"Talk, part {i}","Aug {i + 1}, 2026",{600 + i},{1000 + 10 * i},2000,20000,{5 + (i % 3) * 0.2:.2f}')
    rows += [' -hit,Hit,"Aug 20, 2026",700,30000,40000,400000,9.50', 'tiny,Tiny,"Aug 21, 2026",700,1020,1100,60,15.00',
             'shorty,S,"Aug 21, 2026",40,900,1500,,']
    t = read_table((head + "\n".join(rows) + "\n").encode())
    assert t.total and len(t.rows) == 15 and t.columns["impressions"] == "Thumbnail impressions"
    vids = videos(t)
    assert vids[12].vid == "-hit" and vids[0].title == "Talk, part 0" and vids[14].ctr is None
    long = [v for v in vids if v.length > SHORTS_MAX_SECONDS]
    z = unusual_ctr(long)
    assert z["-hit"] > 1 and "tiny" not in z and all(abs(z[f"v{i:02d}"]) < 1 for i in range(12)), z
    assert unusual_views(long)["-hit"] > 1 and cutoff(8) == 6.0 and cutoff(17) == 4.7 and cutoff(900) == 4.1

    def vid(i: int, views: float, n: int, ctr: float) -> Video:
        return Video(f"v{i}", "t", 600, views, n, ctr, None, None, None)
    dead = [vid(i, 100 + i, 5000, 0.05 + 0.001 * i) for i in range(10)] + [vid(99, 105, 500000, 0.0)]
    assert unusual_ctr(dead)["v99"] < -1                                                   # 0 clicks is not skipped
    assert unusual_views([vid(i, 10, 5000, 0.05) for i in range(9)]) == {}                 # no spread: not judged
    rng = random.Random(3)                                                                 # ordinary channels stay quiet
    quiet = [[vid(i, math.exp(rng.gauss(7, 1)), 20000, 1 / (1 + math.exp(rng.gauss(3, 0.3)))) for i in range(16)]
             for _ in range(400)]
    alarms = sum(any(abs(s) >= 1 for s in [*unusual_ctr(g).values(), *unusual_views(g).values()]) for g in quiet)
    assert alarms <= 32, alarms                                                            # 8%, the target is under 5%

    old = read_table(b"Content,Video title,Impressions,Impressions click-through rate (%)\na,A,\"18,412\",2.8\n")
    assert videos(old)[0].impressions == 18412 and videos(old)[0].clicks == 516
    pt = read_table('Conteúdo,Título do vídeo,Impressões,Taxa de cliques de impressões (%)\nTotal,,"9.000","4,39"\na,A,9000,"4,39"\n'
                    .encode())
    assert number(pt.total["impressions"], True) == 9000 and number("1.863,33", True) == 1863.33
    assert pt.decimal_comma and abs(videos(pt)[0].ctr - 0.0439) < 1e-12
    assert seconds("0:06:21") == 381 and seconds("2296") == 2296 and seconds("") is None and seconds("x") is None

    # Simpson: every source improves, the total falls because Home grew
    before = {"Search": (9000.0, 900.0), "Home": (1000.0, 20.0)}
    after = {"Search": (2000.0, 220.0), "Home": (18000.0, 540.0)}
    mix, rate, _ = decompose(before, after)
    c0, c1 = 920 / 10000, 760 / 20000
    assert abs(mix + rate - (c1 - c0)) < 1e-12 and rate > 0 > mix
    m2, r2, _ = decompose({"A": (10.0, 1.0)}, {"A": (10.0, 1.0), "B": (10.0, 5.0)})      # new source
    assert abs(m2 + r2 - 0.2) < 1e-12 and r2 == 0
    ru = read_table("Traffic source,Impressions,Impressions click-through rate (%)\nИтого,300,4\nA,100,4\nB,200,4\n".encode())
    assert ru.total and len(ru.rows) == 2
    for bad in (b"", b"a,b\n1,2\n", b"Content,Views\nTotal,5\n", b"Date,Content,Video title,Views\n2026-01-01,a,A,5\n",
                b"Content,Video title,Views\na,A,5\na,A,6\n"):
        try:
            read_table(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    print("yt_studio self-test passed")


def main() -> int:
    ap = argparse.ArgumentParser(description="Statistics from YouTube Studio CSV exports")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    r = sub.add_parser("report", help="videos that are unusual for this channel")
    r.add_argument("file")
    r.add_argument("--top", type=int, default=10)
    c = sub.add_parser("compare", help="compare the click-through rate of two videos")
    c.add_argument("file")
    c.add_argument("a")
    c.add_argument("b")
    m = sub.add_parser("mix", help="split a CTR change into traffic mix and click rate")
    m.add_argument("before")
    m.add_argument("after")
    p = sub.add_parser("plan", help="impressions needed to see a CTR change")
    p.add_argument("--ctr", type=float, required=True, help="current CTR in percent, e.g. 5")
    p.add_argument("--lift", type=float, required=True, help="relative change in percent, e.g. 20")
    argv = sys.argv[1:]
    if argv[:1] == ["compare"] and "--" not in argv:            # video IDs may start with a dash
        argv = ["compare", "--", *argv[1:]] if not {"-h", "--help"} & set(argv) else argv
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")

    def load(path: str) -> Table:
        with open(path, "rb") as fh:
            return read_table(fh.read())
    try:
        if a.cmd == "report":
            if a.top < 1:
                raise ValueError("--top must be at least 1")
            show_report(load(a.file), a.top)
        elif a.cmd == "compare":
            show_compare(load(a.file), a.a, a.b)
        elif a.cmd == "mix":
            show_mix(load(a.before), load(a.after))
        elif a.cmd == "plan":
            show_plan(a.ctr, a.lift)
        else:
            ap.print_help()
            return 2
        return 0
    except (OSError, ValueError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
