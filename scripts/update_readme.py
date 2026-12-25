"""Sync a ranked list of upstream orgs into kunaalxoxo's README.md."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections import Counter, defaultdict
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


def fetch_orgs() -> list[tuple[str, str]]:
    url = (
        f"https://api.github.com/search/issues"
        f"?q=author:{USERNAME}+type:pr+-user:{USERNAME}&per_page=100"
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

    totals: Counter[str] = Counter()
    merged: Counter[str] = Counter()
    repos_by_org: dict[str, Counter[str]] = defaultdict(Counter)

    for item in items:
        repo = (item.get("repository_url") or "").removeprefix("https://api.github.com/repos/")
        if not repo or repo in IGNORED_REPOS:
            continue
        is_merged = bool((item.get("pull_request") or {}).get("merged_at"))
        is_open = item.get("state") == "open"
        if not is_merged and not is_open:
            continue
        org = repo.split("/", 1)[0]
        totals[org] += 1
        if is_merged:
            merged[org] += 1
        repos_by_org[org][repo] += 1

    ranked = sorted(totals, key=lambda o: (-totals[o], -merged[o], o.lower()))
    result = []
    for org in ranked:
        url = (
            f"https://github.com/{org}"
            if len(repos_by_org[org]) > 1
            else f"https://github.com/{next(iter(repos_by_org[org]))}"
        )
        result.append((org, url))
    return result


def main() -> None:
    orgs = fetch_orgs()
    if not orgs:
        raise SystemExit("No upstream orgs returned; refusing to modify README.md.")

    text = README_PATH.read_text(encoding="utf-8")
    if START_MARKER not in text or END_MARKER not in text:
        raise SystemExit(f"Missing {START_MARKER} / {END_MARKER} markers in {README_PATH}.")

    before, rest = text.split(START_MARKER, 1)
    _, after = rest.split(END_MARKER, 1)
    block = "\n".join(f"{i}. [{org}]({url})" for i, (org, url) in enumerate(orgs, 1))
    updated = f"{before}{START_MARKER}\n{block}\n{END_MARKER}{after}"

    if updated != text:
        README_PATH.write_text(updated, encoding="utf-8")
        print(f"Updated {README_PATH} ({len(orgs)} orgs).")
    else:
        print("README.md already up to date.")


if __name__ == "__main__":
    main()
