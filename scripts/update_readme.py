"""Sync upstream PR stats, table, and recent log inside kunaalxoxo's README.md."""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

USERNAME = "kunaalxoxo"
README_PATH = Path(__file__).resolve().parent.parent / "README.md"
START_MARKER = "<!-- OSS:START -->"
END_MARKER = "<!-- OSS:END -->"

IGNORED_REPOS = {
    "firstcontributions/first-contributions",
    "Coursera-Learning-Programs/meta-version-control-forking",
    "ibm-developer-skills-network/mcino-Introduction-to-Git-and-GitHub",
    "ibm-developer-skills-network/Centralized-repository-shipping_calculations",
    "NxtLabTech/DoubtQueue",
}


def clean_title(title: str) -> str:
    title = title.strip()
    title = re.sub(r"^\[#\d+\]\s*", "", title)
    title = re.sub(r"\s*\(#\d+\)\s*$", "", title)
    title = re.sub(r"\.\s*Closes #\d+$", "", title)
    title = title.replace("|", "\\|").replace("\u2014", ",")
    return title


def fetch_prs() -> list[dict]:
    url = (
        f"https://api.github.com/search/issues"
        f"?q=author:{USERNAME}+type:pr+-user:{USERNAME}&sort=created&order=desc&per_page=100"
    )
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "kunaalxoxo-readme-sync"}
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
                "url": item.get("html_url") or f"https://github.com/{repo}/pull/{item.get('number')}",
                "title": clean_title(item.get("title") or ""),
                "status": "merged" if merged_at else "open",
                "event_date": (merged_at or item.get("updated_at") or item.get("created_at") or "")[:10],
            }
        )
    return prs


def render_block(prs: list[dict], today: dt.date) -> str:
    merged_total = sum(1 for p in prs if p["status"] == "merged")
    open_total = sum(1 for p in prs if p["status"] == "open")

    by_repo: dict[str, list[dict]] = defaultdict(list)
    for p in prs:
        by_repo[p["repo"]].append(p)

    ranked = sorted(
        by_repo.items(),
        key=lambda kv: (-len(kv[1]), -sum(1 for p in kv[1] if p["status"] == "merged"), kv[0]),
    )

    lines = [
        f"*{merged_total} merged · {open_total} open across {len(ranked)} upstream repositories · synced {today.isoformat()}*",
        "",
        "| Repository | Pull Requests | Status |",
        "| :--- | :--- | :--- |",
    ]
    for repo, rprs in ranked:
        m = sum(1 for p in rprs if p["status"] == "merged")
        o = sum(1 for p in rprs if p["status"] == "open")
        sorted_rprs = sorted(rprs, key=lambda p: (0 if p["status"] == "merged" else 1, -p["num"]))
        pr_links = ", ".join(f"[`#{p['num']}`]({p['url']})" for p in sorted_rprs)
        status = f"{m} merged · {o} open" if (m and o) else (f"{m} merged" if m else f"{o} open")
        lines.append(f"| [{repo}](https://github.com/{repo}) | {pr_links} | {status} |")

    recent = sorted(prs, key=lambda p: (p["event_date"], p["num"]), reverse=True)[:5]
    lines.extend(["", "**Recent activity**", ""])
    for p in recent:
        lines.append(f"- `{p['event_date']}` · `{p['status']}` · [`{p['repo']}#{p['num']}`]({p['url']}): {p['title']}")

    return "\n".join(lines)


def main() -> None:
    prs = fetch_prs()
    if not prs:
        raise SystemExit("No upstream PRs returned; refusing to modify README.md.")

    text = README_PATH.read_text(encoding="utf-8")
    if START_MARKER not in text or END_MARKER not in text:
        raise SystemExit(f"Missing {START_MARKER} / {END_MARKER} markers in {README_PATH}.")

    before, rest = text.split(START_MARKER, 1)
    _, after = rest.split(END_MARKER, 1)
    block = render_block(prs, dt.date.today())
    updated = f"{before}{START_MARKER}\n{block}\n{END_MARKER}{after}"

    if updated != text:
        README_PATH.write_text(updated, encoding="utf-8")
        print(f"Updated {README_PATH} ({len(prs)} PRs).")
    else:
        print("README.md already up to date.")


if __name__ == "__main__":
    main()
