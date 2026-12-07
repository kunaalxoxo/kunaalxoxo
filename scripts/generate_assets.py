"""Generate animated hardware-workstation SVGs for kunaalxoxo's GitHub profile."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = "kunaalxoxo"
ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace"

# Matte obsidian + Teenage Engineering / retro-CRT hardware palette.
C = {
    "bg": "#111113",
    "panel": "#18181B",
    "panel_in": "#131316",
    "border": "#27272A",
    "border_hi": "#3F3F46",
    "text": "#FAFAFA",
    "muted": "#A1A1AA",
    "dim": "#71717A",
    "amber": "#FFB000",
    "amber_dim": "#2B2108",
    "coral": "#FF5A36",
    "coral_dim": "#2E1510",
    "mint": "#4ADE80",
    "mint_dim": "#0F291A",
}

FALLBACK_PRS = [
    {"repo": "pgmoneta/pgmoneta", "num": 1776, "status": "merged", "title": "Fix partial_record leak and server handling in wal_summary.c"},
    {"repo": "pgmoneta/pgmoneta", "num": 1850, "status": "open", "title": "Complete Azure storage engine support"},
    {"repo": "pgmoneta/pgmoneta", "num": 1787, "status": "open", "title": "Fix chunked HTTP framing across prefetch/socket boundaries"},
    {"repo": "intelowlproject/IntelOwl", "num": 4227, "status": "open", "title": "Fix JobViewSet list N+1 queries and batch pivot resolution"},
    {"repo": "intelowlproject/IntelOwl", "num": 4214, "status": "open", "title": "Fix job aggregation 500 error for non-org users"},
    {"repo": "jenkinsci/jenkins", "num": 27911, "status": "merged", "title": "Replace misleading play icon in empty builds notice"},
    {"repo": "pvlib/pvlib-python", "num": 2964, "status": "merged", "title": "Standardize units in pvlib.temperature docstrings"},
    {"repo": "aboutcode-org/vulnerablecode", "num": 2537, "status": "open", "title": "Combine Ruby unaffected version ranges"},
]

IGNORED_REPOS = {
    "firstcontributions/first-contributions",
    "Coursera-Learning-Programs/meta-version-control-forking",
    "ibm-developer-skills-network/mcino-Introduction-to-Git-and-GitHub",
    "ibm-developer-skills-network/Centralized-repository-shipping_calculations",
    "NxtLabTech/DoubtQueue",
}


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def github_get(url: str) -> dict | list | None:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "kunaalxoxo-profile-svgs",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None


def fetch_upstream_prs() -> list[dict]:
    data = github_get(
        f"https://api.github.com/search/issues?q=author:{USERNAME}+type:pr+-user:{USERNAME}&sort=created&order=desc&per_page=30"
    )
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        return FALLBACK_PRS

    prs: list[dict] = []
    for item in data["items"]:
        repo = (item.get("repository_url") or "").replace("https://api.github.com/repos/", "")
        if not repo or repo in IGNORED_REPOS:
            continue
        pr_info = item.get("pull_request") or {}
        is_merged = bool(pr_info.get("merged_at"))
        is_open = item.get("state") == "open"
        if not is_merged and not is_open:
            continue

        title = (item.get("title") or "").strip()
        title = re.sub(r"^\[#\d+\]\s*", "", title)
        title = re.sub(r"\s*\(#\d+\)\s*$", "", title)
        title = re.sub(r"\.\s*Closes #\d+$", "", title)

        prs.append(
            {
                "repo": repo,
                "num": int(item.get("number") or 0),
                "status": "merged" if is_merged else "open",
                "title": title,
            }
        )

    return prs[:8] if prs else FALLBACK_PRS


def render_hero(prs: list[dict]) -> str:
    w, h = 900, 310
    merged_count = sum(1 for pr in prs if pr["status"] == "merged")
    open_count = sum(1 for pr in prs if pr["status"] == "open")
    org_count = len({pr["repo"] for pr in prs})

    # Continuous oscilloscope wave path (two cycles of 160px so translateX(-160px) loops seamlessly)
    wave_pts = []
    for cycle in range(3):
        ox = cycle * 160
        wave_pts.append(
            f"M {ox},42 C {ox+20},42 {ox+28},14 {ox+45},14 C {ox+62},14 {ox+70},68 {ox+88},68 "
            f"C {ox+106},68 {ox+116},24 {ox+134},24 C {ox+148},24 {ox+152},42 {ox+160},42"
        )
    wave_d = " ".join(wave_pts)

    # Equalizer / activity LED bars inside CRT
    led_bars = []
    bar_heights = [16, 28, 20, 34, 24, 30, 14, 26, 32, 18]
    for idx, bh in enumerate(bar_heights):
        bx = 20 + idx * 14
        delay = f"{idx * 0.14:.2f}s"
        led_bars.append(
            f'<rect x="{bx}" y="{152-bh}" width="8" height="{bh}" rx="1.5" fill="{C["amber"]}" '
            f'style="transform-box:fill-box;transform-origin:bottom;animation:eq 1.1s ease-in-out {delay} infinite"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Kunaal Lala">
<defs>
  <pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse">
    <circle cx="2" cy="2" r="1" fill="#27272A"/>
  </pattern>
  <pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">
    <rect width="4" height="1.5" fill="#FFFFFF" opacity="0.03"/>
  </pattern>
  <clipPath id="scope-clip">
    <rect x="16" y="34" width="320" height="82" rx="6"/>
  </clipPath>
</defs>
<style>
  .sans {{ font-family: {FONT_SANS}; }}
  .mono {{ font-family: {FONT_MONO}; }}
  .blink {{ animation: blink 1s steps(1) infinite; }}
  .pulse {{ animation: pulse 2s ease-in-out infinite; }}
  .wave {{ animation: wave 3.2s linear infinite; }}
  .packet {{ stroke-dasharray: 5 7; animation: packet 1.4s linear infinite; }}
  .spin {{ transform-box: fill-box; transform-origin: center; animation: spin 7s linear infinite; }}
  @keyframes blink {{ 50% {{ opacity: 0; }} }}
  @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
  @keyframes wave {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-160px); }} }}
  @keyframes packet {{ to {{ stroke-dashoffset: -24; }} }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
  @keyframes eq {{ 0%, 100% {{ transform: scaleY(0.4); opacity: 0.65; }} 50% {{ transform: scaleY(1); opacity: 1; }} }}
</style>

<!-- Outer hardware chassis -->
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="{C['bg']}" stroke="{C['border']}" stroke-width="1.5"/>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="url(#dots)" opacity="0.75"/>

<!-- Top strip -->
<rect x="1" y="1" width="{w-2}" height="34" rx="12" fill="{C['panel']}"/>
<rect x="1" y="22" width="{w-2}" height="13" fill="{C['panel']}"/>
<line x1="1" y1="35" x2="{w-1}" y2="35" stroke="{C['border']}"/>

<!-- Corner screws / hardware markers -->
<circle cx="18" cy="18" r="4" fill="{C['mint']}" class="pulse"/>
<text x="30" y="22" class="mono" font-size="11" font-weight="700" fill="{C['mint']}">ACTIVE</text>
<text x="86" y="22" class="mono" font-size="11" fill="{C['muted']}">kunaal@bits-pilani:~/github</text>
<text x="{w-18}" y="22" text-anchor="end" class="mono" font-size="11" fill="{C['dim']}">HYDERABAD · IN</text>

<!-- Left Editorial Column -->
<text x="30" y="72" class="mono" font-size="11.5" font-weight="600" fill="{C['amber']}">$ whoami</text>
<text x="30" y="114" class="sans" font-size="42" font-weight="800" letter-spacing="-1" fill="{C['text']}">Kunaal Lala</text>
<rect x="30" y="124" width="68" height="3" fill="{C['coral']}"/>

<text x="30" y="154" class="sans" font-size="15" font-weight="500" fill="{C['text']}">CS (Data Science &amp; ML) @ NIAT x BITS Pilani</text>
<text x="30" y="177" class="sans" font-size="13.5" fill="{C['muted']}">McKinsey Forward '26 · Ex-Intern @ OHO Solutions (Zoho / APIs)</text>
<text x="30" y="200" class="sans" font-size="13.5" fill="{C['dim']}">Building compiler tooling, AI agents, and upstream open source.</text>

<!-- Hardware pill stats -->
<g transform="translate(30, 224)">
  <rect x="0" y="0" width="142" height="32" rx="6" fill="{C['panel']}" stroke="{C['border']}"/>
  <circle cx="14" cy="16" r="3.5" fill="{C['mint']}" class="pulse"/>
  <text x="25" y="20" class="mono" font-size="11.5" font-weight="700" fill="{C['text']}">{merged_count} MERGED PRS</text>

  <rect x="150" y="0" width="132" height="32" rx="6" fill="{C['panel']}" stroke="{C['border']}"/>
  <circle cx="164" cy="16" r="3.5" fill="{C['amber']}" class="pulse"/>
  <text x="175" y="20" class="mono" font-size="11.5" font-weight="700" fill="{C['text']}">{open_count} OPEN PRS</text>

  <rect x="290" y="0" width="148" height="32" rx="6" fill="{C['panel']}" stroke="{C['border']}"/>
  <circle cx="304" cy="16" r="3.5" fill="{C['coral']}"/>
  <text x="315" y="20" class="mono" font-size="11.5" font-weight="700" fill="{C['text']}">{org_count} OSS REPOS</text>
</g>

<!-- Live terminal prompt -->
<text x="30" y="286" class="mono" font-size="12" fill="{C['amber']}">&gt;</text>
<text x="44" y="286" class="mono" font-size="12" fill="{C['muted']}">git status --upstream: clean &amp; shipping</text>
<rect x="332" y="274" width="8" height="15" fill="{C['amber']}" class="blink"/>

<!-- Right Column: Animated CRT Oscilloscope & Hardware Monitor -->
<g transform="translate(516, 52)">
  <rect x="0" y="0" width="354" height="236" rx="10" fill="{C['panel']}" stroke="{C['border_hi']}" stroke-width="1.3"/>
  <!-- CRT screen inset -->
  <rect x="14" y="32" width="326" height="140" rx="6" fill="#0A0A0C" stroke="{C['border']}"/>
  <rect x="14" y="32" width="326" height="140" rx="6" fill="url(#scan)"/>

  <!-- Top monitor label -->
  <text x="16" y="21" class="mono" font-size="10.5" font-weight="700" fill="{C['muted']}">OSC-01 // KERNEL &amp; OSS SIGNAL</text>
  <circle cx="332" cy="17" r="3.5" fill="{C['coral']}" class="pulse"/>

  <!-- Grid crosshairs inside CRT -->
  <line x1="16" y1="76" x2="338" y2="76" stroke="#1E1E24" stroke-dasharray="3 3"/>
  <line x1="177" y1="34" x2="177" y2="122" stroke="#1E1E24" stroke-dasharray="3 3"/>

  <!-- Scrolling oscilloscope waveform -->
  <g clip-path="url(#scope-clip)">
    <g class="wave" transform="translate(16, 36)">
      <path d="{wave_d}" fill="none" stroke="{C['mint']}" stroke-width="2" stroke-linecap="round"/>
      <path d="{wave_d}" fill="none" stroke="{C['mint']}" stroke-width="6" opacity="0.16" stroke-linecap="round"/>
    </g>
  </g>

  <!-- Equalizer bars + spinning rotor inside bottom half of CRT -->
  <g transform="translate(8, 0)">
    {''.join(led_bars)}
  </g>

  <!-- Animated rotor / compiler core icon -->
  <g transform="translate(226, 136)">
    <circle cx="0" cy="0" r="22" fill="none" stroke="{C['border_hi']}" stroke-width="1.5"/>
    <g class="spin">
      <line x1="-16" y1="0" x2="16" y2="0" stroke="{C['coral']}" stroke-width="2" stroke-linecap="round"/>
      <line x1="0" y1="-16" x2="0" y2="16" stroke="{C['coral']}" stroke-width="2" stroke-linecap="round"/>
      <circle cx="0" cy="0" r="5" fill="{C['amber']}"/>
    </g>
  </g>
  <text x="262" y="132" class="mono" font-size="10" fill="{C['mint']}">AST</text>
  <line x1="286" y1="129" x2="312" y2="129" stroke="{C['amber']}" stroke-width="1.8" class="packet"/>
  <text x="316" y="132" class="mono" font-size="10" fill="{C['amber']}">HIP</text>
  <text x="262" y="150" class="mono" font-size="10" fill="{C['muted']}">65 rules ok</text>

  <!-- Hardware control knobs & bus labels at bottom of monitor -->
  <rect x="14" y="184" width="102" height="36" rx="5" fill="{C['panel_in']}" stroke="{C['border']}"/>
  <text x="24" y="199" class="mono" font-size="9.5" fill="{C['dim']}">CH-1</text>
  <text x="24" y="213" class="mono" font-size="10.5" font-weight="700" fill="{C['amber']}">CUDA / HIP</text>

  <rect x="124" y="184" width="102" height="36" rx="5" fill="{C['panel_in']}" stroke="{C['border']}"/>
  <text x="134" y="199" class="mono" font-size="9.5" fill="{C['dim']}">CH-2</text>
  <text x="134" y="213" class="mono" font-size="10.5" font-weight="700" fill="{C['mint']}">C / PYTHON</text>

  <rect x="234" y="184" width="106" height="36" rx="5" fill="{C['panel_in']}" stroke="{C['border']}"/>
  <text x="244" y="199" class="mono" font-size="9.5" fill="{C['dim']}">CH-3</text>
  <text x="244" y="213" class="mono" font-size="10.5" font-weight="700" fill="{C['coral']}">AI AGENTS</text>
</g>
</svg>"""


def render_divider(label: str, accent_key: str) -> str:
    w, h = 900, 42
    accent = C[accent_key]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{esc(label)}">
<style>
  .mono {{ font-family: {FONT_MONO}; }}
  .blink {{ animation: blink 1.1s steps(1) infinite; }}
  .sweep {{ stroke-dasharray: 10 14; animation: sweep 2.4s linear infinite; }}
  @keyframes blink {{ 50% {{ opacity: 0; }} }}
  @keyframes sweep {{ to {{ stroke-dashoffset: -48; }} }}
</style>
<rect x="1" y="4" width="{w-2}" height="34" rx="8" fill="{C['panel']}" stroke="{C['border']}"/>
<rect x="12" y="13" width="6" height="16" rx="2" fill="{accent}"/>
<text x="28" y="25" class="mono" font-size="13" font-weight="700" letter-spacing="0.5" fill="{C['text']}">{esc(label)}</text>
<rect x="{28 + len(label) * 8.6 + 6:.0f}" y="14" width="7" height="14" fill="{accent}" class="blink"/>
<line x1="360" y1="21" x2="{w-22}" y2="21" stroke="{C['border_hi']}" stroke-width="1.5" class="sweep"/>
</svg>"""


def render_project_card(kind: str) -> str:
    w, h = 288, 228
    if kind == "rocport":
        accent = C["amber"]
        badge_bg = C["amber_dim"]
        tag = "AMD SLINGSHOT 2026"
        title = "RocPort Labs"
        sub = "cuda-migrator"
        l1 = "CUDA-to-ROCm/HIP migration"
        l2 = "engine via tree-sitter AST"
        l3 = "and compile-checked LLM."
        stack = "Python · tree-sitter · HIP"
        anim = f"""
  <rect x="18" y="54" width="58" height="26" rx="4" fill="#0A0A0C" stroke="{accent}"/>
  <text x="47" y="71" text-anchor="middle" class="mono" font-size="10" fill="{accent}">CUDA</text>
  <line x1="78" y1="67" x2="114" y2="67" stroke="{accent}" stroke-width="1.8" class="flow"/>
  <rect x="116" y="54" width="54" height="26" rx="4" fill="#0A0A0C" stroke="{C['border_hi']}"/>
  <text x="143" y="71" text-anchor="middle" class="mono" font-size="10" fill="{C['text']}">AST</text>
  <line x1="172" y1="67" x2="206" y2="67" stroke="{C['mint']}" stroke-width="1.8" class="flow"/>
  <rect x="208" y="54" width="62" height="26" rx="4" fill="{C['mint_dim']}" stroke="{C['mint']}"/>
  <text x="239" y="71" text-anchor="middle" class="mono" font-size="10" fill="{C['mint']}">ROCm</text>"""
    elif kind == "rationsaathi":
        accent = C["coral"]
        badge_bg = C["coral_dim"]
        tag = "BITS APOGEE 2026"
        title = "Ration Saathi"
        sub = "voice pds platform"
        l1 = "Voice-first multilingual IVR"
        l2 = "for India's PDS with risk"
        l3 = "scoring and live tracking."
        stack = "FastAPI · React · Bhashini"
        bars = []
        heights = [10, 22, 14, 28, 18, 26, 12, 24, 16]
        for idx, bh in enumerate(heights):
            bx = 22 + idx * 11
            by = 67 - bh // 2
            delay = f"{idx * 0.12:.2f}s"
            bars.append(
                f'<rect x="{bx}" y="{by}" width="6" height="{bh}" rx="2" fill="{accent}" '
                f'style="transform-box:fill-box;transform-origin:center;animation:eq 1s ease-in-out {delay} infinite"/>'
            )
        anim = (
            "\n  "
            + "\n  ".join(bars)
            + f'\n  <rect x="132" y="54" width="138" height="26" rx="4" fill="#0A0A0C" stroke="{C["border_hi"]}"/>'
            + f'\n  <text x="201" y="71" text-anchor="middle" class="mono" font-size="10" fill="{C["text"]}">Multilingual IVR</text>'
        )
    else:
        accent = C["mint"]
        badge_bg = C["mint_dim"]
        tag = "SECURITY AGENT"
        title = "FixStack"
        sub = "cve auditor + pr bot"
        l1 = "Multi-agent CVE auditor that"
        l2 = "checks exploitability and"
        l3 = "opens semver-safe PRs."
        stack = "TypeScript · Node · OSV/NVD"
        anim = f"""
  <rect x="18" y="54" width="252" height="26" rx="4" fill="#0A0A0C" stroke="{C['border']}"/>
  <circle cx="34" cy="67" r="4" fill="{accent}" class="pulse"/>
  <text x="46" y="71" class="mono" font-size="10" fill="{C['muted']}">audit:</text>
  <text x="88" y="71" class="mono" font-size="10" font-weight="700" fill="{accent}">patch PR ready</text>
  <rect x="18" y="54" width="4" height="26" fill="{accent}" class="scan"/>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{esc(title)}">
<style>
  .mono {{ font-family: {FONT_MONO}; }}
  .sans {{ font-family: {FONT_SANS}; }}
  .flow {{ stroke-dasharray: 4 4; animation: flow 1.2s linear infinite; }}
  .pulse {{ animation: pulse 1.8s ease-in-out infinite; }}
  .scan {{ animation: scan 2.6s ease-in-out infinite alternate; }}
  @keyframes flow {{ to {{ stroke-dashoffset: -16; }} }}
  @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.25; }} }}
  @keyframes eq {{ 0%, 100% {{ transform: scaleY(0.45); }} 50% {{ transform: scaleY(1.1); }} }}
  @keyframes scan {{ from {{ transform: translateX(0); opacity: 0.85; }} to {{ transform: translateX(248px); opacity: 0.25; }} }}
</style>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="10" fill="{C['panel']}" stroke="{C['border']}" stroke-width="1.3"/>
<rect x="16" y="14" width="136" height="20" rx="4" fill="{badge_bg}"/>
<text x="24" y="28" class="mono" font-size="9.5" font-weight="700" fill="{accent}">{esc(tag)}</text>
<text x="{w-16}" y="28" text-anchor="end" class="mono" font-size="10" fill="{C['dim']}">OPEN -&gt;</text>

{anim}

<text x="18" y="112" class="sans" font-size="18.5" font-weight="800" fill="{C['text']}">{esc(title)}</text>
<text x="18" y="129" class="mono" font-size="10.5" fill="{accent}">{esc(sub)}</text>

<text x="18" y="154" class="sans" font-size="12" fill="{C['muted']}">{l1}</text>
<text x="18" y="171" class="sans" font-size="12" fill="{C['muted']}">{l2}</text>
<text x="18" y="188" class="sans" font-size="12" fill="{C['muted']}">{l3}</text>

<line x1="18" y1="201" x2="{w-18}" y2="201" stroke="{C['border']}"/>
<text x="18" y="216" class="mono" font-size="10" fill="{C['dim']}">{esc(stack)}</text>
</svg>"""


def render_oss_log(prs: list[dict]) -> str:
    w = 900
    top_h = 50
    row_h = 34
    bot_h = 16
    h = top_h + len(prs) * row_h + bot_h
    updated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    trunk_y1 = top_h + 14
    trunk_y2 = top_h + (len(prs) - 1) * row_h + 14

    rows_svg = [
        f'<line x1="28" y1="{trunk_y1}" x2="28" y2="{trunk_y2}" stroke="{C["border_hi"]}" stroke-width="2"/>',
        f'<line x1="28" y1="{trunk_y1}" x2="28" y2="{trunk_y2}" stroke="{C["mint"]}" stroke-width="2" class="rail"/>',
    ]

    for i, pr in enumerate(prs):
        cy = top_h + i * row_h + 14
        is_merged = pr["status"] == "merged"
        dot_color = C["mint"] if is_merged else C["amber"]
        tag_text = "(merged)" if is_merged else "(open)  "
        repo_short = pr["repo"].split("/")[-1]
        pr_id = f"#{pr['num']}"
        summary = truncate(pr["title"], 72)

        cx = 28 if is_merged else 44
        branch_svg = ""
        pulse_cls = ' class="pulse"' if not is_merged else ""
        if not is_merged:
            branch_svg = (
                f'<path d="M 28 {cy-10} C 36 {cy-10}, 36 {cy}, 44 {cy}" '
                f'fill="none" stroke="{C["amber"]}" stroke-width="1.5" opacity="0.85"/>'
            )

        rows_svg.append(
            f"""{branch_svg}
<circle cx="{cx}" cy="{cy}" r="4" fill="{dot_color}"{pulse_cls}/>
<text x="60" y="{cy+4}" class="mono" font-size="11.5" fill="{C['amber']}">{esc(pr_id):<7}</text>
<text x="118" y="{cy+4}" class="mono" font-size="11.5" font-weight="700" fill="{dot_color}">{esc(tag_text)}</text>
<text x="188" y="{cy+4}" class="mono" font-size="11.5" font-weight="600" fill="{C['text']}">{esc(truncate(repo_short, 15))}</text>
<text x="312" y="{cy+4}" class="mono" font-size="11.5" fill="{C['muted']}">{esc(summary)}</text>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Upstream Open Source Git Log">
<style>
  .mono {{ font-family: {FONT_MONO}; }}
  .pulse {{ animation: pulse 2s ease-in-out infinite; }}
  .rail {{ stroke-dasharray: 12 40; animation: rail 3.2s linear infinite; }}
  @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
  @keyframes rail {{ to {{ stroke-dashoffset: -104; }} }}
</style>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="10" fill="{C['bg']}" stroke="{C['border']}" stroke-width="1.3"/>
<rect x="1" y="1" width="{w-2}" height="36" rx="10" fill="{C['panel']}"/>
<rect x="1" y="24" width="{w-2}" height="13" fill="{C['panel']}"/>
<line x1="1" y1="37" x2="{w-1}" y2="37" stroke="{C['border']}"/>

<circle cx="18" cy="19" r="3.5" fill="{C['mint']}" class="pulse"/>
<text x="30" y="23" class="mono" font-size="11.5" fill="{C['text']}">$ git log --graph --author=&quot;kunaalxoxo&quot; --upstream</text>
<text x="{w-18}" y="23" text-anchor="end" class="mono" font-size="10.5" fill="{C['dim']}">synced {updated}</text>

{''.join(rows_svg)}
</svg>"""


def render_stack() -> str:
    w, h = 900, 198
    groups = [
        (
            "DAILY DRIVERS",
            C["amber"],
            [
                ("Python", "ML & tooling"),
                ("NumPy / pandas", "data pipelines"),
                ("HTML5 / CSS3", "interfaces"),
                ("Zoho & Deluge", "CRM / Books API"),
                ("Git", "rebasing & PRs"),
            ],
        ),
        (
            "BUILDING WITH",
            C["coral"],
            [
                ("TypeScript", "typed agents"),
                ("React", "web apps"),
                ("Node.js", "backend & bots"),
                ("FastAPI", "async APIs"),
                ("Supabase / SQL", "Postgres & auth"),
            ],
        ),
        (
            "SYSTEMS & OSS",
            C["mint"],
            [
                ("C / pgmoneta", "WAL & HTTP"),
                ("CUDA / ROCm HIP", "GPU kernels"),
                ("tree-sitter", "AST transforms"),
                ("Docker / Linux", "containers"),
                ("Java / Jenkins", "CI/CD plugins"),
            ],
        ),
    ]

    cols = []
    for i, (heading, accent, items) in enumerate(groups):
        x = 1 + i * 302
        rows = []
        for r, (name, role) in enumerate(items):
            ry = 52 + r * 28
            rows.append(
                f'<rect x="{x+16}" y="{ry}" width="7" height="7" rx="1.5" fill="{accent}"/>'
                f'<text x="{x+30}" y="{ry+7}" class="mono" font-size="11.5" font-weight="700" fill="{C["text"]}">{esc(name)}</text>'
                f'<text x="{x+278}" y="{ry+7}" text-anchor="end" class="mono" font-size="10.5" fill="{C["dim"]}">{esc(role)}</text>'
            )
        cols.append(
            f'<rect x="{x}" y="1" width="294" height="{h-2}" rx="10" fill="{C["panel"]}" stroke="{C["border"]}" stroke-width="1.3"/>'
            f'<text x="{x+16}" y="27" class="mono" font-size="11" font-weight="700" fill="{accent}">{esc(heading)}</text>'
            f'<circle cx="{x+274}" cy="23" r="3" fill="{accent}" class="pulse"/>'
            f'<line x1="{x+16}" y1="37" x2="{x+278}" y2="37" stroke="{C["border"]}"/>'
            + "".join(rows)
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Toolchain">
<style>
  .mono {{ font-family: {FONT_MONO}; }}
  .pulse {{ animation: pulse 2.2s ease-in-out infinite; }}
  @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.25; }} }}
</style>
{''.join(cols)}
</svg>"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for old in ASSETS_DIR.glob("*.svg"):
        old.unlink()

    prs = fetch_upstream_prs()

    files = {
        "hero.svg": render_hero(prs),
        "oss-log.svg": render_oss_log(prs),
        "stack.svg": render_stack(),
        "t_oss.svg": render_divider("open source contributions", "mint"),
        "t_projects.svg": render_divider("shipped projects", "amber"),
        "t_stack.svg": render_divider("toolchain", "coral"),
        "proj_rocport.svg": render_project_card("rocport"),
        "proj_rationsaathi.svg": render_project_card("rationsaathi"),
        "proj_fixstack.svg": render_project_card("fixstack"),
    }

    for name, content in files.items():
        if "\u2014" in content:
            raise ValueError(f"Unexpected em-dash in {name}")
        (ASSETS_DIR / name).write_text(content.strip() + "\n", encoding="utf-8")

    print(f"Generated {len(files)} kinetic SVGs ({len(prs)} upstream PRs)")


if __name__ == "__main__":
    main()
