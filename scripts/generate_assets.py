"""Generate a single minimal, live OSS PR timeline SVG for kunaalxoxo's profile README."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

USERNAME = "kunaalxoxo"
OUT_PATH = Path(__file__).resolve().parent.parent / "assets" / "oss-timeline.svg"
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"

IGNORED_REPOS = {
    "firstcontributions/first-contributions",
    "Coursera-Learning-Programs/meta-version-control-forking",
    "ibm-developer-skills-network/mcino-Introduction-to-Git-and-GitHub",
    "ibm-developer-skills-network/Centralized-repository-shipping_calculations",
    "NxtLabTech/DoubtQueue",
}


def fetch_prs() -> list[dict]:
    url = (
        f"https://api.github.com/search/issues"
        f"?q=author:{USERNAME}+type:pr+-user:{USERNAME}&sort=created&order=asc&per_page=100"
    )
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "kunaalxoxo-profile"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            items = json.loads(resp.read().decode("utf-8")).get("items", [])
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Failed to fetch GitHub PRs: {exc}")

    prs: list[dict] = []
    for item in items:
        repo = (item.get("repository_url") or "").removeprefix("https://api.github.com/repos/")
        if not repo or repo in IGNORED_REPOS:
            continue
        pr_info = item.get("pull_request") or {}
        merged_at = pr_info.get("merged_at")
        is_open = item.get("state") == "open"
        if not merged_at and not is_open:
            continue
        prs.append(
            {
                "repo": repo,
                "num": int(item.get("number") or 0),
                "status": "merged" if merged_at else "open",
                "created": dt.date.fromisoformat(item["created_at"][:10]),
                "merged": dt.date.fromisoformat(merged_at[:10]) if merged_at else None,
            }
        )
    return prs


def render_svg(prs: list[dict], today: dt.date) -> str:
    merged_prs = [p for p in prs if p["status"] == "merged"]
    open_prs = [p for p in prs if p["status"] == "open"]

    start = min((p["created"] for p in prs), default=today - dt.timedelta(days=30))
    span_days = max((today - start).days, 1)

    # Chart geometry
    W, H = 820, 292
    x0, x1 = 44, 790
    y0, y1 = 62, 174
    cw, ch = x1 - x0, y1 - y0
    max_y = max(len(prs), 1)
    y_ceil = max_y + (1 if max_y % 2 else 2)

    def px(d: dt.date) -> float:
        return x0 + ((d - start).days / span_days) * cw

    def py(val: int) -> float:
        return y1 - (val / y_ceil) * ch

    # Daily cumulative series
    days = [start + dt.timedelta(days=i) for i in range(span_days + 1)]
    total_pts = []
    merged_pts = []
    for d in days:
        tot = sum(1 for p in prs if p["created"] <= d)
        mrg = sum(1 for p in merged_prs if p["merged"] and p["merged"] <= d)
        total_pts.append((px(d), py(tot)))
        merged_pts.append((px(d), py(mrg)))

    def polyline(pts: list[tuple[float, float]]) -> str:
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)

    area_merged = f"M {x0:.1f},{y1:.1f} L " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in merged_pts) + f" L {x1:.1f},{y1:.1f} Z"
    area_total = f"M {x0:.1f},{y1:.1f} L " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in total_pts) + f" L {x1:.1f},{y1:.1f} Z"

    # Gridlines (0, mid, ceil)
    grid = []
    for val in sorted({0, y_ceil // 2, y_ceil}):
        yy = py(val)
        grid.append(f'<line x1="{x0}" y1="{yy:.1f}" x2="{x1}" y2="{yy:.1f}" stroke="#21262d" stroke-width="1"/>')
        grid.append(f'<text x="{x0 - 10}" y="{yy + 3.5:.1f}" text-anchor="end" fill="#7d8590" font-family="{MONO}" font-size="10">{val}</text>')

    # Date ticks (4 evenly spaced)
    tick_idxs = sorted({0, span_days // 3, (2 * span_days) // 3, span_days})
    ticks = []
    for i in tick_idxs:
        d = start + dt.timedelta(days=i)
        anchor = "start" if i == 0 else ("end" if i == span_days else "middle")
        ticks.append(
            f'<text x="{px(d):.1f}" y="{y1 + 17}" text-anchor="{anchor}" fill="#7d8590" font-family="{MONO}" font-size="10">{d.strftime("%b %d")}</text>'
        )

    # Event markers on cumulative lines
    dots = []
    for p in merged_prs:
        md = p["merged"]
        cnt = sum(1 for q in merged_prs if q["merged"] and q["merged"] <= md)
        dots.append(f'<circle cx="{px(md):.1f}" cy="{py(cnt):.1f}" r="3" fill="#3fb950" stroke="#0d1117" stroke-width="1.2"/>')
    for p in open_prs:
        cd = p["created"]
        cnt = sum(1 for q in prs if q["created"] <= cd)
        dots.append(f'<circle cx="{px(cd):.1f}" cy="{py(cnt):.1f}" r="3" fill="#0d1117" stroke="#d29922" stroke-width="1.6"/>')

    # Repo breakdown bars
    counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for p in prs:
        counts[p["repo"]][0 if p["status"] == "merged" else 1] += 1
    ranked = sorted(counts.items(), key=lambda kv: (-(kv[1][0] + kv[1][1]), -kv[1][0], kv[0]))[:5]
    max_repo = max((m + o for _, (m, o) in ranked), default=1)

    bars = []
    bar_x, bar_w = 218, 496
    row_y = 218
    for i, (repo, (m, o)) in enumerate(ranked):
        ry = row_y + i * 18
        mw = (m / max_repo) * bar_w
        ow = (o / max_repo) * bar_w
        short_repo = html.escape(repo)
        label = f"{m}m · {o}o" if (m and o) else (f"{m} merged" if m else f"{o} open")
        bars.append(
            f'<text x="{bar_x - 12}" y="{ry + 7.5}" text-anchor="end" fill="#c9d1d9" font-family="{MONO}" font-size="10.5">{short_repo}</text>'
            f'<rect x="{bar_x}" y="{ry}" width="{bar_w}" height="7" rx="3.5" fill="#161b22"/>'
            + (f'<rect x="{bar_x}" y="{ry}" width="{max(mw, 4):.1f}" height="7" rx="3.5" fill="#3fb950"/>' if m else "")
            + (f'<rect x="{bar_x + mw:.1f}" y="{ry}" width="{max(ow, 4):.1f}" height="7" rx="3.5" fill="#d29922"/>' if o else "")
            + f'<text x="{bar_x + bar_w + 10}" y="{ry + 7.5}" fill="#7d8590" font-family="{MONO}" font-size="10">{label}</text>'
        )

    # Adjust height cleanly for fewer/more repos
    H = max(230, row_y + len(ranked) * 18 + 18)
    last_mx, last_my = merged_pts[-1]

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Upstream PR timeline">
<style>
  @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
  @keyframes draw {{ from {{ stroke-dashoffset: 900; }} to {{ stroke-dashoffset: 0; }} }}
  .live {{ animation: pulse 3s ease-in-out infinite; }}
  .line-in {{ stroke-dasharray: 900; stroke-dashoffset: 0; animation: draw 1.2s ease-out; }}
</style>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="8" fill="#0d1117" stroke="#30363d"/>
<text x="20" y="30" fill="#e6edf3" font-family="{FONT}" font-size="14" font-weight="600">Upstream PR Timeline</text>
<circle cx="{W - 266}" cy="25.5" r="3.5" fill="#3fb950" class="live"/>
<text x="{W - 256}" y="29" fill="#8b949e" font-family="{MONO}" font-size="11">{len(merged_prs)} merged</text>
<circle cx="{W - 170}" cy="25.5" r="3.5" fill="#0d1117" stroke="#d29922" stroke-width="1.6"/>
<text x="{W - 160}" y="29" fill="#8b949e" font-family="{MONO}" font-size="11">{len(open_prs)} open</text>
<text x="{W - 20}" y="29" text-anchor="end" fill="#6e7681" font-family="{MONO}" font-size="10">{today.isoformat()}</text>
<line x1="20" y1="43" x2="{W - 20}" y2="43" stroke="#21262d"/>
{"".join(grid)}
{"".join(ticks)}
<path d="{area_total}" fill="#d29922" fill-opacity="0.06"/>
<path d="{area_merged}" fill="#3fb950" fill-opacity="0.14"/>
<polyline points="{polyline(total_pts)}" pathLength="900" fill="none" stroke="#d29922" stroke-width="1.5" stroke-opacity="0.85" class="line-in"/>
<polyline points="{polyline(merged_pts)}" pathLength="900" fill="none" stroke="#3fb950" stroke-width="2" class="line-in"/>
{"".join(dots)}
<circle cx="{last_mx:.1f}" cy="{last_my:.1f}" r="5.5" fill="#3fb950" fill-opacity="0.22" class="live"/>
<line x1="20" y1="202" x2="{W - 20}" y2="202" stroke="#21262d"/>
{"".join(bars)}
</svg>
"""


def main() -> None:
    prs = fetch_prs()
    if not prs:
        raise SystemExit("No upstream PRs returned; refusing to overwrite SVG.")
    today = dt.date.today()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(render_svg(prs, today), encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(prs)} PRs: {sum(p['status']=='merged' for p in prs)} merged, {sum(p['status']=='open' for p in prs)} open)")


if __name__ == "__main__":
    main()
