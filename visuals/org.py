"""The GrafeoDB organisation README: the ecosystem header, then per project a banner and a card per repo.

    uv run python -m visuals.org H:/GrafeoDB/.github

Writes header, banner-<project> and card-<repo>[-narrow]-{light,dark}.svg to .github/readme/ in that checkout, and
rewrites the block between the markers in its profile/README.md. Banners have the full sphere and no frame; cards
have the app icon and link to their repo.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from xml.sax.saxutils import escape

from visuals import THEMES, document, frame, mark, px, tokens, wordmark
from visuals.projects import GROUPS, Group, _body, _case, _wrap, eyebrow_style, family
from visuals.readme import DARK, NARROW, NARROW_DARK, _replace
from visuals.repo_headers import HEADERS, VARIANTS
from visuals.type import Typesetter

START = "<!-- org-repos:start (generated in StevenBtw/StevenBtw by: uv run python -m visuals.org) -->"
END = "<!-- org-repos:end -->"
RAW = "https://raw.githubusercontent.com/GrafeoDB/.github/main/.github/readme"

# On this page: taglines that fit one line, and the anywidgets in the family's typeface (their own READMEs and the
# profile keep the host's system font).
CHANGES = {
    "grafeo-ai": {"tagline": "Memory for AI agents, an MCP server, LangChain and LlamaIndex stores."},
    "kosmeo": {"tagline": "Graph layout for node-link views, in Rust, WebAssembly, Python and React."},
    "noeo": {"eyebrow": "Local second brain"},  # its card says that it is in development
    "anywidgets": {"body": "instrument"},
}
BY_KEY = {g.key: replace(g, **CHANGES.get(g.key, {})) for g in GROUPS}
HEADER = replace(
    BY_KEY["grafeo"],
    key="grafeo-ecosystem",
    eyebrow="GitHub organisation",
    name="Grafeo ecosystem",
    tagline="The embeddable graph database, and everything built around it.",
)
# A repo with its own README header uses that header's tagline, so the card and the repo agree.
TAGLINES = {repo: tagline for repo, _, _, _, tagline in HEADERS}

# Project group -> its repos as (name, owner/repo, description or None for the header's tagline, install or None).
ORG = {
    "grafeo": [
        ("grafeo", "GrafeoDB/grafeo", "The embeddable graph database, in Rust.", "uv add grafeo"),
        (
            "grafeo-web",
            "GrafeoDB/grafeo-web",
            None,
            "npm install @grafeo-db/web",
        ),
        (
            "grafeo-server",
            "GrafeoDB/grafeo-server",
            None,
            "docker pull grafeo/grafeo-server",
        ),
        (
            "grafeo-cuda",
            "GrafeoDB/grafeo-cuda",
            None,
            "uv add grafeo-cuda",
        ),
        (
            "grafeo-ui",
            "GrafeoDB/grafeo-ui",
            "React parts for the Grafeo apps: workbench, query editor, graph view in 2D and 3D.",
            "npm install @grafeo-db/ui",
        ),
        (
            "graph-bench",
            "GrafeoDB/graph-bench",
            None,
            None,
        ),
        (
            "boltr",
            "GrafeoDB/boltr",
            None,
            "cargo add boltr",
        ),
        (
            "gwp",
            "GrafeoDB/gwp",
            None,
            "cargo add gwp",
        ),
    ],
    "grafeo-ai": [
        ("grafeo-memory", "GrafeoDB/grafeo-memory", None, "uv add grafeo-memory"),
        ("grafeo-mcp", "GrafeoDB/grafeo-mcp", None, "uv add grafeo-mcp"),
        (
            "grafeo-langchain",
            "GrafeoDB/grafeo-langchain",
            None,
            "uv add grafeo-langchain",
        ),
        (
            "grafeo-llamaindex",
            "GrafeoDB/grafeo-llamaindex",
            None,
            "uv add grafeo-llamaindex",
        ),
    ],
    "kosmeo": [
        ("kosmeo", "GrafeoDB/kosmeo", None, "uv add kosmeo"),
        (
            "kosmeo-view",
            "GrafeoDB/kosmeo/tree/main/view",
            "React views for kosmeo's layouts: the 2D and 3D graph views, legend and controls.",
            "npm install kosmeo-view",
        ),
    ],
    "noeo": [("noeo", "GrafeoDB/noeo", "In private development at the moment.", None)],  # visitors get a 404 until it is public
    "anywidgets": [
        ("anywidget-graph", "GrafeoDB/anywidget-graph", None, "uv add anywidget-graph"),
        (
            "anywidget-vector",
            "GrafeoDB/anywidget-vector",
            None,
            "uv add anywidget-vector",
        ),
    ],
}

GAP = 6  # transparent margin right of and below a card, so cards keep apart
# Two cards fit GitHub's 846 px column; a phone gets a narrower drawing, so its text stays readable.
CARD, CARD_NARROW = 420, 320
PHONE = "(max-width: 500px)"
PHONE_DARK = f"{PHONE} and (prefers-color-scheme: dark)"


def rows():
    """(group, name, path, description, install) in README order."""
    for key, repos in ORG.items():
        for name, path, desc, install in repos:
            yield BY_KEY[key], name, path, desc or TAGLINES[name], install


def render_banner(group: Group, theme: str, width: int = 800) -> str:
    """The full sphere, then the project's kind, name and tagline: beside it, or below it on a narrow page."""
    t = tokens(group.project)[theme]
    ts = Typesetter()
    wide, header = width >= 600, group is HEADER
    top = 8 if header else 28  # room between a project and the cards above it
    sphere = (232 if wide else 148) if header else (144 if wide else 104)
    name_size = (46 if wide else 34) if header else (36 if wide else 28)
    body_size = 17 if wide else 15
    face, size, tracking = eyebrow_style(group)
    x = sphere + 32 if wide else 0
    lines = _wrap(group, body_size, width - x)
    if wide:
        block = 40 + name_size + len(lines) * body_size * 1.5
        eyebrow_y = top + (sphere - block) / 2 + 10
    else:
        eyebrow_y = top + sphere + 24
    name_y = eyebrow_y + 14 + name_size
    line_y = name_y + 14 + body_size
    height = top + sphere + 8 if wide else line_y + (len(lines) - 1) * body_size * 1.5 + 14
    muted = t["muted-foreground"]
    parts = [
        mark(f"{group.key}-logo-{theme}.svg", 0, top, sphere, sphere),
        ts.text(face, _case(group, group.eyebrow), x, eyebrow_y, size, muted, tracking=tracking, role="eyebrow"),
        wordmark(f"{group.key}-wordmark-{theme}.svg", x, name_y, name_size / 100),
        *(_body(group, ts, line, x, line_y + i * body_size * 1.5, body_size, muted) for i, line in enumerate(lines)),
    ]
    return document(width, round(height), f"{group.name}: {group.tagline}", "".join(parts), ts.defs())


PAD = 16


def _card_text(group: Group, desc: str, install: str | None, width: int) -> tuple[int, list[str], int]:
    """(icon size, the description's lines, the card's own height) at this card width."""
    icon = 56 if width == CARD else 48
    box = width - GAP if width == CARD else width
    lines = _wrap(replace(group, tagline=desc), 14, box - icon - 16 - 2 * PAD)
    text = 14 + 24 + (len(lines) - 1) * 21 + (23 if install else 0) + 5  # name, description, install, descenders
    return icon, lines, max(text, icon) + 2 * PAD


def render_card(
    group: Group, repo: str, desc: str, install: str | None, theme: str, width: int = CARD, min_height: int = 0
) -> str:
    """The app icon, the repo's name, its description and the install command, in the project's faces.
    min_height keeps the two cards on one line of the page equally tall."""
    t = tokens(group.project)[theme]
    ts = Typesetter()
    icon, lines, height = _card_text(group, desc, install, width)
    height = max(height, min_height)
    box = width - GAP if width == CARD else width
    x, name_y = PAD + icon + 16, PAD + 14
    muted = t["muted-foreground"]
    parts = [ts.text(group.mono, repo, x, name_y, 15, t["foreground"], role="repo")]
    parts += [_body(group, ts, line, x, name_y + 24 + i * 21, 14, muted) for i, line in enumerate(lines)]
    if install:
        parts.append(ts.text(group.mono, install, x, name_y + 24 + (len(lines) - 1) * 21 + 23, 12, muted, role="install"))
    parts.append(mark(f"{family(group, repo)}-icon-tab.svg", PAD, (height - icon) / 2, icon, icon))
    parts.append(frame(box, height, t["border-strong"], px(t["radius-box"])))
    return document(width, height + GAP, f"{repo}: {desc}", "".join(parts), ts.defs())


def picture(file: str, alt: str, url: str | None, narrow: str, narrow_dark: str, width: str) -> str:
    """One image that follows the page's width and theme. Line breaks sit inside the tags: between them they would
    show as a space, and two cards would no longer fit on a line."""
    base = f"{RAW}/{file}"
    html = (
        "<picture\n"
        f'><source media="{narrow_dark}" srcset="{base}-narrow-dark.svg"\n'
        f'><source media="{narrow}" srcset="{base}-narrow-light.svg"\n'
        f'><source media="{DARK}" srcset="{base}-dark.svg"\n'
        f'><img alt="{escape(alt)}" src="{base}-light.svg" width="{width}"\n'
        "></picture>"
    )
    return f'<a href="{url}">{html}</a\n>' if url else html


def section() -> str:
    parts = []
    for key, repos in ORG.items():
        group = BY_KEY[key]
        banner = picture(f"banner-{key}", f"{group.name}: {group.tagline}", group.url, NARROW, NARROW_DARK, "100%")
        cards = "".join(
            picture(
                f"card-{name}", f"{name}: {desc or TAGLINES[name]}",
                f"https://github.com/{path}", PHONE, PHONE_DARK, str(CARD),
            )
            for name, path, desc, _ in repos
        )
        parts.append(f"<p>{banner}</p>\n<p>{cards}</p>")
    return "\n".join(parts)


def files():
    """(file name without theme, function of the theme) for every image on the page."""
    for group, name in [(HEADER, "header"), *((BY_KEY[key], f"banner-{key}") for key in ORG)]:
        for suffix, width in VARIANTS.items():
            yield name + suffix, lambda theme, g=group, w=width: render_banner(g, theme, w)
    for key, repos in ORG.items():
        cards = [row for row in rows() if row[0].key == key]
        for i, (group, name, _, desc, install) in enumerate(cards):
            pair = cards[i // 2 * 2 : i // 2 * 2 + 2]
            tallest = max(_card_text(g, d, cmd, CARD)[2] for g, _, _, d, cmd in pair)
            for suffix, width, least in (("", CARD, tallest), ("-narrow", CARD_NARROW, 0)):
                yield (
                    f"card-{name}{suffix}",
                    lambda theme, a=(group, name, desc, install), w=width, n=least: render_card(*a, theme, w, n),
                )


def main(org: Path) -> None:
    assets = org / ".github" / "readme"
    assets.mkdir(parents=True, exist_ok=True)
    for name, render in files():
        for theme in THEMES:
            path = assets / f"{name}-{theme}.svg"
            path.write_text(render(theme), encoding="utf-8", newline="\n")
            print("wrote", path)
    readme = org / "profile" / "README.md"
    readme.write_text(
        _replace(readme.read_text(encoding="utf-8"), START, END, section()),
        encoding="utf-8",
        newline="\n",
    )
    print("updated", readme)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
