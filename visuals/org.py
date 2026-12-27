"""The GrafeoDB organisation README: the ecosystem header, a grid of projects, tiles to try it and a card per repo.

    uv run python -m visuals.org H:/GrafeoDB/.github

Writes header, project-<key>, tile-<name> and card-<repo>[-narrow]-{light,dark}.svg to .github/readme/ in that
checkout, and rewrites the blocks between the markers in its profile/README.md. The text around them is written there.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from xml.sax.saxutils import escape

from visuals import THEMES, document, frame, mark, px, tokens, wordmark
from visuals.projects import GROUPS, Group, _body, _wrap, family
from visuals.readme import DARK, NARROW, NARROW_DARK, _replace
from visuals.repo_headers import HEADERS, VARIANTS
from visuals.type import Typesetter, wrap

RAW = "https://raw.githubusercontent.com/GrafeoDB/.github/main/.github/readme"

# On this page: taglines of two lines in the grid, and the anywidgets in the family's typeface (their own READMEs and the profile keep
# the host's system font).
CHANGES = {
    "grafeo-ai": {"tagline": "Memory for AI agents, with MCP, LangChain and LlamaIndex."},
    "kosmeo": {"tagline": "Graph layout in 2D and 3D, in Rust, WebAssembly, Python and React."},
    "noeo": {"tagline": "One local graph of documents, mail, calendar and agent sessions."},
    "anywidgets": {"body": "instrument", "tagline": "Interactive graph and 3D vector viewers for Python notebooks."},  # ArchiMate is StevenBtw's
}
BY_KEY = {g.key: replace(g, **CHANGES.get(g.key, {})) for g in GROUPS}
HEADER = replace(
    BY_KEY["grafeo"],
    key="grafeo-ecosystem",
    name="Grafeo ecosystem",
    tagline="The embeddable graph database, and everything built around it.",
)
TOOLS = replace(
    HEADER,
    name="Tools and protocols",
    tagline="React parts, a benchmark and two wire protocols around the database.",
    url=None,
)
# Where a project without a website leads: its cards further down. An organisation page only jumps to the real id.
CARDS_ANCHOR = "#user-content-repositories"
# The grid, in reading order: (project, its link).
PROJECTS = [
    (BY_KEY["grafeo"], "https://grafeo.dev"),
    (BY_KEY["kosmeo"], "https://kosmeo.dev"),
    (BY_KEY["noeo"], "https://github.com/GrafeoDB/noeo"),  # visitors get a 404 until it is public
    (BY_KEY["grafeo-ai"], "https://grafeo.ai"),
    (BY_KEY["anywidgets"], CARDS_ANCHOR),
    (TOOLS, CARDS_ANCHOR),
]
TILES = [
    ("Playground", "Query a graph in the browser, nothing to install.", "https://grafeo.dev/playground/"),
    ("Learn", "Seven steps, from a first query to vectors and 3D.", "https://grafeo.dev/playground/learn"),
    ("Documentation", "Guides and reference for every language.", "https://docs.grafeo.dev"),
    ("IDE", "Query tabs, transactions and 3D, without a server.", "https://ide.grafeo.dev"),
]
# A repo with its own README header uses that header's tagline, so the card and the repo agree.
TAGLINES = {repo: tagline for repo, _, _, _, tagline in HEADERS}

# The cards, in blocks of whole lines: (project, repo, owner/repo, description or None for the header's tagline,
# install or None).
REPOS = [
    [
        ("grafeo", "grafeo", "GrafeoDB/grafeo", "The embeddable graph database, in Rust.", "uv add grafeo"),
        ("grafeo", "grafeo-web", "GrafeoDB/grafeo-web", None, "npm install @grafeo-db/web"),
        ("grafeo", "grafeo-server", "GrafeoDB/grafeo-server", None, "docker pull grafeo/grafeo-server"),
        ("grafeo", "grafeo-cuda", "GrafeoDB/grafeo-cuda", None, "uv add grafeo-cuda"),
    ],
    [
        ("kosmeo", "kosmeo", "GrafeoDB/kosmeo", None, "uv add kosmeo"),
        ("noeo", "noeo", "GrafeoDB/noeo", "A local second brain, in private development at the moment.", None),
    ],
    [
        ("grafeo-ai", "grafeo-memory", "GrafeoDB/grafeo-memory", None, "uv add grafeo-memory"),
        ("grafeo-ai", "grafeo-mcp", "GrafeoDB/grafeo-mcp", None, "uv add grafeo-mcp"),
        ("grafeo-ai", "grafeo-langchain", "GrafeoDB/grafeo-langchain", None, "uv add grafeo-langchain"),
        ("grafeo-ai", "grafeo-llamaindex", "GrafeoDB/grafeo-llamaindex", None, "uv add grafeo-llamaindex"),
    ],
    [
        ("anywidgets", "anywidget-graph", "GrafeoDB/anywidget-graph", None, "uv add anywidget-graph"),
        ("anywidgets", "anywidget-vector", "GrafeoDB/anywidget-vector", None, "uv add anywidget-vector"),
    ],
    [
        (
            "grafeo", "grafeo-ui", "GrafeoDB/grafeo-ui",
            "React parts for the Grafeo apps: workbench, query editor, graph view in 2D and 3D.",
            "npm install @grafeo-db/ui",
        ),
        ("grafeo", "graph-bench", "GrafeoDB/graph-bench", None, None),
        ("grafeo", "boltr", "GrafeoDB/boltr", None, "cargo add boltr"),
        ("grafeo", "gwp", "GrafeoDB/gwp", None, "cargo add gwp"),
    ],
]

GAP = 6  # transparent margin right of and below a box, so boxes keep apart
# GitHub's column is 846 px, and 833 px in a 1280 px window with a scrollbar: two cards, three projects or four tiles
# fit both. A phone gets a drawing of its own, 320 px wide, shown at the column's full width.
CARD, PROJECT, TILE, NARROW_BOX = 416, 277, 208, 320
PHONE = "(max-width: 500px)"
PHONE_DARK = f"{PHONE} and (prefers-color-scheme: dark)"


def rows():
    """(group, name, path, description, install) in README order."""
    for block in REPOS:
        for key, name, path, desc, install in block:
            yield BY_KEY[key], name, path, desc or TAGLINES[name], install


def render_header(theme: str, width: int = 800) -> str:
    """The full sphere, then the name and tagline: beside it, or below it on a narrow page."""
    t = tokens("grafeo")[theme]
    ts = Typesetter()
    wide = width >= 600
    sphere, name_size, size = (232, 46, 17) if wide else (148, 34, 15)
    x = sphere + 32 if wide else 0
    lines = _wrap(HEADER, size, width - x)
    text = name_size * 0.72 + 14 + size * 1.5 * len(lines)  # from the capitals' top to the last descender
    name_y = 8 + (sphere - text) / 2 + name_size * 0.72 if wide else 8 + sphere + 16 + name_size
    line_y = name_y + 14 + size
    height = sphere + 16 if wide else line_y + (len(lines) - 1) * size * 1.5 + 14
    parts = [
        mark(f"{HEADER.key}-logo-{theme}.svg", 0, 8, sphere, sphere),
        wordmark(f"{HEADER.key}-wordmark-{theme}.svg", x, name_y, name_size / 100),
        *(_body(HEADER, ts, ln, x, line_y + i * size * 1.5, size, t["muted-foreground"]) for i, ln in enumerate(lines)),
    ]
    return document(width, round(height), f"{HEADER.name}: {HEADER.tagline}", "".join(parts), ts.defs())


def _box(t: dict[str, str], width: int, height: int, title: str, parts: list[str], ts: Typesetter) -> str:
    """A framed box with its margin. The phone's drawing fills the column, so it has no margin on the right."""
    box = width if width == NARROW_BOX else width - GAP
    parts.append(frame(box, height, t["border-strong"], px(t["radius-box"])))
    svg = document(width, height + GAP, title, "".join(parts), ts.defs())
    if width == NARROW_BOX:  # drawn at twice its size, which the page shrinks to its column
        svg = svg.replace(f'width="{width}" height="{height + GAP:g}"', f'width="{2 * width}" height="{2 * (height + GAP):g}"', 1)
    return svg


def render_project(group: Group, theme: str, width: int = PROJECT) -> str:
    """The full sphere, name and tagline of a project: stacked in the grid, side by side on a phone."""
    t = tokens(group.project)[theme]
    ts = Typesetter()
    if width == PROJECT:
        sphere, x, name_y, name_size, height = 116, 20, 178, 27, 248
        lines = _wrap(group, 14, width - GAP - 2 * x)
    else:
        sphere, x, name_y, name_size = 72, 108, 40, 23
        lines = _wrap(group, 14, width - x - 14)
        height = max(name_y + 26 + (len(lines) - 1) * 20 + 20, sphere + 32)
    if group is TOOLS:  # no wordmark of its own
        name = ts.text("instrument-500", group.name, x, name_y, name_size * 0.89, t["foreground"], role="name")
    else:
        name = wordmark(f"{group.key}-wordmark-{theme}.svg", x, name_y, name_size / 100)
    step, first = (21, 28) if width == PROJECT else (20, 26)
    parts = [
        mark(f"{group.key}-logo-{theme}.svg", 20 if width == PROJECT else 18, 20 if width == PROJECT else (height - sphere) / 2, sphere, sphere),
        name,
        *(_body(group, ts, ln, x, name_y + first + i * step, 14, t["muted-foreground"]) for i, ln in enumerate(lines)),
    ]
    return _box(t, width, height, f"{group.name}: {group.tagline}", parts, ts)


def render_tile(title: str, desc: str, theme: str, width: int = TILE) -> str:
    """One way to try Grafeo: its name and a line on what it is."""
    t = tokens("grafeo")[theme]
    ts = Typesetter()
    lines = wrap("instrument", desc, 13, width - GAP - 2 * PAD)
    parts = [ts.text("instrument-500", title, PAD, 32, 16, t["foreground"], role="name")]
    parts += [ts.text("instrument", ln, PAD, 54 + i * 19, 13, t["muted-foreground"], role="tagline") for i, ln in enumerate(lines)]
    return _box(t, width, 92 if width == TILE else 72 + (len(lines) - 1) * 19, f"{title}: {desc}", parts, ts)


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
    x, name_y = PAD + icon + 16, PAD + 14
    muted = t["muted-foreground"]
    parts = [ts.text(group.mono, repo, x, name_y, 15, t["foreground"], role="repo")]
    parts += [_body(group, ts, line, x, name_y + 24 + i * 21, 14, muted) for i, line in enumerate(lines)]
    if install:
        parts.append(ts.text(group.mono, install, x, name_y + 24 + (len(lines) - 1) * 21 + 23, 12, muted, role="install"))
    parts.append(mark(f"{family(group, repo)}-icon-tab.svg", PAD, (height - icon) / 2, icon, icon))
    return _box(t, width, height, f"{repo}: {desc}", parts, ts)


def picture(file: str, alt: str, url: str | None, narrow: str, narrow_dark: str, width: str = "") -> str:
    """One image that follows the page's width and theme, at its own size or the given width. Line breaks sit inside the tags: between them they would
    show as a space, and two cards would no longer fit on a line."""
    base = f"{RAW}/{file}"
    size = f' width="{width}"' if width else ""
    html = (
        "<picture\n"
        f'><source media="{narrow_dark}" srcset="{base}-narrow-dark.svg"\n'
        f'><source media="{narrow}" srcset="{base}-narrow-light.svg"\n'
        f'><source media="{DARK}" srcset="{base}-dark.svg"\n'
        f'><img alt="{escape(alt)}" src="{base}-light.svg"{size}\n'
        "></picture>"
    )
    return f'<a href="{url}">{html}</a\n>' if url else html


def _boxes(images) -> str:
    """One run of framed boxes: (file, title, link)."""
    return "<p>" + "".join(picture(file, alt, url, PHONE, PHONE_DARK) for file, alt, url in images) + "</p>"


def sections() -> dict[str, str]:
    """The README's generated blocks by marker name."""
    cards = [
        _boxes((f"card-{name}", f"{name}: {desc or TAGLINES[name]}", f"https://github.com/{path}") for _, name, path, desc, _ in block)
        for block in REPOS
    ]
    return {
        "org-header": f'<p>{picture("header", f"{HEADER.name}: {HEADER.tagline}", None, NARROW, NARROW_DARK, "100%")}</p>',
        "org-projects": _boxes((_file(g), f"{g.name}: {g.tagline}", url) for g, url in PROJECTS),
        "org-tiles": _boxes((f"tile-{title.lower()}", f"{title}: {desc}", url) for title, desc, url in TILES),
        "org-repos": "\n".join(cards),
    }


def _file(group: Group) -> str:
    return "project-tools" if group is TOOLS else f"project-{group.key}"


def files():
    """(file name without theme, function of the theme) for every image on the page."""
    for suffix, width in VARIANTS.items():
        yield "header" + suffix, lambda theme, w=width: render_header(theme, w)
    for group, _ in PROJECTS:
        for suffix, width in (("", PROJECT), ("-narrow", NARROW_BOX)):
            yield _file(group) + suffix, lambda theme, g=group, w=width: render_project(g, theme, w)
    for title, desc, _ in TILES:
        for suffix, width in (("", TILE), ("-narrow", NARROW_BOX)):
            yield f"tile-{title.lower()}{suffix}", lambda theme, a=(title, desc), w=width: render_tile(*a, theme, w)
    cards = list(rows())  # every block has whole lines, so the pairs run through
    for i, (group, name, _, desc, install) in enumerate(cards):
        pair = cards[i // 2 * 2 : i // 2 * 2 + 2]
        tallest = max(_card_text(g, d, cmd, CARD)[2] for g, _, _, d, cmd in pair)
        for suffix, width, least in (("", CARD, tallest), ("-narrow", NARROW_BOX, 0)):
            yield (
                f"card-{name}{suffix}",
                lambda theme, a=(group, name, desc, install), w=width, n=least: render_card(*a, theme, w, n),
            )


def fill(text: str) -> str:
    """The README with its generated blocks rewritten."""
    for name, body in sections().items():
        text = _replace(text, f"<!-- {name}:start (generated in StevenBtw/StevenBtw by: uv run python -m visuals.org) -->", f"<!-- {name}:end -->", body)
    return text


def main(org: Path) -> None:
    assets = org / ".github" / "readme"
    assets.mkdir(parents=True, exist_ok=True)
    for name, render in files():
        for theme in THEMES:
            (assets / f"{name}-{theme}.svg").write_text(render(theme), encoding="utf-8", newline="\n")
    readme = org / "profile" / "README.md"
    readme.write_text(fill(readme.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    print("updated", readme)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
