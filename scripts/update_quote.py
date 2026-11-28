"""Rotate the live philosophical decree in README.md and regenerate SVG quote cards."""

from __future__ import annotations

import html
import json
import os
import random
import re
import textwrap
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUOTES_PATH = ROOT / "quotes.json"
README_PATH = ROOT / "README.md"
CARD_DARK_PATH = ROOT / "assets" / "quote-card-dark.svg"
CARD_LIGHT_PATH = ROOT / "assets" / "quote-card-light.svg"

START_MARKER = "<!--QUOTE:START-->"
END_MARKER = "<!--QUOTE:END-->"

COMMIT_TEMPLATES = [
    'chore(oracle): "{snippet}" — {philosopher}',
    "doctrine({slug}): new decree from {philosopher}",
    "codex(oracle): inscribed wisdom of {philosopher}",
    'ritual({slug}): "{snippet}"',
]


def load_quotes() -> list[dict[str, str]]:
    """Load and validate quote entries from quotes.json."""
    data = json.loads(QUOTES_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError("quotes.json must contain a non-empty list of quote objects.")
    return data


def extract_previous_quote(readme_text: str) -> str | None:
    """Return the previously displayed quote text between markers, if present."""
    pattern = re.compile(
        re.escape(START_MARKER) + r"(.*?)" + re.escape(END_MARKER),
        re.DOTALL,
    )
    match = pattern.search(readme_text)
    if not match:
        return None
    block = match.group(1)
    marker_match = re.search(r"<!--\s*LAST_QUOTE:(.*?)\s*-->", block, re.DOTALL)
    if marker_match:
        return marker_match.group(1).strip()
    return None


def pick_next_quote(
    quotes: list[dict[str, str]], previous_quote: str | None
) -> dict[str, str]:
    """Select a random quote, avoiding immediate repetition of the previous one."""
    candidates = [q for q in quotes if q["quote"].strip() != (previous_quote or "").strip()]
    if not candidates:
        candidates = quotes
    return random.choice(candidates)


def build_svg_card(entry: dict[str, str], theme: str, timestamp: str) -> str:
    """Render an ornate blood-red parchment SVG quote card for dark or light mode."""
    is_dark = theme == "dark"
    bg_start = "#260b0f" if is_dark else "#fbf0dc"
    bg_mid = "#170608" if is_dark else "#efe0c2"
    bg_end = "#2c0d11" if is_dark else "#e2caa3"
    border_outer = "#9e242a" if is_dark else "#8c1414"
    border_inner = "#d4a84f" if is_dark else "#8f651d"
    eyebrow_color = "#d4a84f" if is_dark else "#8c1414"
    rule_color = "#66161b" if is_dark else "#c3a47d"
    quote_color = "#f6e7cd" if is_dark else "#211111"
    author_color = "#e65050" if is_dark else "#8c1414"
    context_color = "#cbb394" if is_dark else "#573831"
    seal_bg = "#7a1115" if is_dark else "#8c1414"
    seal_ring = "#d4a84f" if is_dark else "#f5e6cc"
    pulse_color = "#e03131" if is_dark else "#a61b1b"

    wrapped_lines = textwrap.wrap(f"“{entry['quote']}”", width=56)[:3]
    line_count = len(wrapped_lines)
    start_y = 98 if line_count == 2 else (112 if line_count == 1 else 88)

    tspans = "\n".join(
        f'    <tspan x="420" dy="{0 if idx == 0 else 28}">{html.escape(line)}</tspan>'
        for idx, line in enumerate(wrapped_lines)
    )

    philosopher_text = html.escape(f"— {entry['philosopher'].upper()}")
    context_text = html.escape(f"{entry['context']}  •  INSCRIBED {timestamp}")
    aria = html.escape(f"{entry['philosopher']}: {entry['quote']} ({entry['context']})")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 220" role="img" aria-label="{aria}">
  <defs>
    <linearGradient id="cardBg_{theme}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg_start}"/>
      <stop offset="50%" stop-color="{bg_mid}"/>
      <stop offset="100%" stop-color="{bg_end}"/>
    </linearGradient>
  </defs>

  <rect width="840" height="220" rx="8" fill="url(#cardBg_{theme})"/>
  <rect x="10" y="10" width="820" height="200" rx="5" fill="none" stroke="{border_outer}" stroke-width="1.5"/>
  <rect x="17" y="17" width="806" height="186" rx="3" fill="none" stroke="{border_inner}" stroke-width="0.85" stroke-opacity="0.7"/>

  <text x="36" y="42" font-family="'Courier New', Courier, monospace" font-size="11" font-weight="bold" letter-spacing="2" fill="{eyebrow_color}">
    LAYER I // SCHEDULED ORACLE DECREE (6H CRON)
  </text>
  <circle cx="800" cy="38" r="4" fill="{pulse_color}">
    <animate attributeName="opacity" values="1;0.25;1" dur="2.2s" repeatCount="indefinite"/>
  </circle>
  <line x1="36" y1="53" x2="804" y2="53" stroke="{rule_color}" stroke-width="1"/>

  <text y="{start_y}" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-size="19" font-style="italic" fill="{quote_color}">
{tspans}
  </text>

  <text x="420" y="170" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-size="13.5" font-weight="bold" letter-spacing="1.4" fill="{author_color}">
    {philosopher_text}
  </text>
  <text x="420" y="190" text-anchor="middle" font-family="'Courier New', Courier, monospace" font-size="10.5" fill="{context_color}">
    {context_text}
  </text>

  <g transform="translate(788 176)" opacity="0.9">
    <circle r="14" fill="{seal_bg}" stroke="{border_outer}" stroke-width="1.1"/>
    <circle r="10" fill="none" stroke="{seal_ring}" stroke-width="0.8"/>
    <text x="0" y="3.5" text-anchor="middle" font-family="Georgia, serif" font-size="8.5" font-weight="bold" fill="{seal_ring}">Ω</text>
  </g>
</svg>
"""


def build_readme_block(entry: dict[str, str]) -> str:
    """Build the Markdown/HTML block written between QUOTE markers in README.md."""
    safe_quote = html.escape(entry["quote"])
    safe_philosopher = html.escape(entry["philosopher"])
    safe_context = html.escape(entry["context"])
    alt_text = f"{safe_philosopher}: {safe_quote} ({safe_context})"
    comment_safe_quote = entry["quote"].replace("--", "-")

    return (
        f"{START_MARKER}\n"
        f"<!-- LAST_QUOTE:{comment_safe_quote} -->\n"
        f'<div align="center">\n'
        f"  <picture>\n"
        f'    <source media="(prefers-color-scheme: dark)" srcset="./assets/quote-card-dark.svg">\n'
        f'    <source media="(prefers-color-scheme: light)" srcset="./assets/quote-card-light.svg">\n'
        f'    <img src="./assets/quote-card-dark.svg" width="840" alt="{alt_text}">\n'
        f"  </picture>\n"
        f"  <br/>\n"
        f"  <sub><em>“{safe_quote}”</em> — <strong>{safe_philosopher}</strong>, {safe_context}</sub>\n"
        f"</div>\n"
        f"{END_MARKER}"
    )


def format_commit_message(entry: dict[str, str]) -> str:
    """Generate a deadpan philosophical commit message under 72 characters."""
    normalized = (
        unicodedata.normalize("NFKD", entry["philosopher"])
        .replace("ø", "o")
        .replace("Ø", "O")
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    slug = re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-") or "oracle"
    words = entry["quote"].split()
    template = random.choice(COMMIT_TEMPLATES)

    # Shrink snippet word-by-word if needed so quotes stay balanced within 72 chars.
    for count in range(min(7, len(words)), 1, -1):
        snippet = " ".join(words[:count])
        if count < len(words):
            snippet = snippet.rstrip(",.;:") + "..."
        msg = template.format(
            philosopher=entry["philosopher"],
            slug=slug,
            snippet=snippet,
        )
        if len(msg) <= 72:
            return msg.replace("\n", " ").replace("\r", " ")

    fallback = f"codex({slug}): new decree from {entry['philosopher']}"
    return fallback[:72].replace("\n", " ").replace("\r", " ")


def update_readme(readme_text: str, new_block: str) -> str:
    """Replace the delimited QUOTE section inside README.md."""
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    if not pattern.search(readme_text):
        raise ValueError(f"Markers {START_MARKER} and {END_MARKER} not found in README.md")
    return pattern.sub(lambda _: new_block, readme_text, count=1)


def main() -> None:
    """Select a fresh quote, regenerate quote SVGs, and update README.md."""
    quotes = load_quotes()
    readme_text = README_PATH.read_text(encoding="utf-8")
    previous_quote = extract_previous_quote(readme_text)
    selected = pick_next_quote(quotes, previous_quote)

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    CARD_DARK_PATH.parent.mkdir(parents=True, exist_ok=True)
    CARD_DARK_PATH.write_text(build_svg_card(selected, "dark", timestamp), encoding="utf-8")
    CARD_LIGHT_PATH.write_text(build_svg_card(selected, "light", timestamp), encoding="utf-8")

    updated_readme = update_readme(readme_text, build_readme_block(selected))
    README_PATH.write_text(updated_readme, encoding="utf-8")

    commit_message = format_commit_message(selected)
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with Path(github_output).open("a", encoding="utf-8") as fh:
            fh.write(f"commit_message={commit_message}\n")

    print(f"Updated decree: {selected['philosopher']} — {selected['quote']}")
    print(f"Commit message: {commit_message}")


if __name__ == "__main__":
    main()
