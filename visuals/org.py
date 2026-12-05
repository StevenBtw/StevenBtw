"""The GrafeoDB organisation README's Ecosystem: a heading per project, then one slim banner per repo.

    uv run python -m visuals.org H:/GrafeoDB/.github

Writes .github/readme/row-<repo>[-narrow]-{light,dark}.svg in that checkout and rewrites the block between the
markers in its profile/README.md. Each row is in its project's identity (faces, tokens, mark) and links to its repo.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from xml.sax.saxutils import escape

from visuals import THEMES, document, frame, px, tokens
from visuals.projects import GROUPS, Group, _body, _mark, _wrap
from visuals.readme import DARK, NARROW, NARROW_DARK, _replace
from visuals.repo_headers import HEADERS, VARIANTS, WIDGET_MARKS
from visuals.type import Typesetter

START = "<!-- org-repos:start (generated in StevenBtw/StevenBtw by: uv run python -m visuals.org) -->"
END = "<!-- org-repos:end -->"
RAW = "https://raw.githubusercontent.com/GrafeoDB/.github/main/.github/readme"

BY_KEY = {g.key: g for g in GROUPS}
# A repo with its own README header uses that header's tagline, so the org row and the repo agree.
TAGLINES = {repo: tagline for repo, _, _, _, tagline in HEADERS}

# Project group -> its repos as (name, owner/repo, description or None for the header's tagline, install or None).
ORG = {
    "grafeo": [
        ("grafeo", "GrafeoDB/grafeo", None, "uv add grafeo"),
        (
            "grafeo-web",
            "GrafeoDB/grafeo-web",
            "Grafeo in the browser through WebAssembly, with IndexedDB persistence. No backend.",
            "npm install @grafeo-db/web",
        ),
        (
            "grafeo-server",
            "GrafeoDB/grafeo-server",
            "Grafeo as a server: REST, GQL Wire Protocol and Bolt in one Rust binary.",
            "docker pull grafeo/grafeo-server",
        ),
        (
            "grafeo-cuda",
            "GrafeoDB/grafeo-cuda",
            "Graph algorithms on the GPU: triangle counting, BFS, PageRank and k-truss.",
            None,
        ),
        (
            "graph-ui",
            "GrafeoDB/graph-ui",
            "React parts for the Grafeo apps: workbench, query editor, graph view in 2D and 3D.",
            "npm install @grafeo-db/ui",
        ),
        (
            "graph-bench",
            "GrafeoDB/graph-bench",
            "Embedded graph databases head to head; every answer is checked before it is timed.",
            None,
        ),
        (
            "boltr",
            "GrafeoDB/boltr",
            "The Bolt v5 wire protocol in pure Rust, so Neo4j drivers can connect.",
            "cargo add boltr",
        ),
        (
            "gwp",
            "GrafeoDB/gql-wire-protocol",
            "A gRPC wire protocol for GQL (ISO/IEC 39075), with clients in 5 languages.",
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
    "anywidgets": [
        ("anywidget-graph", "GrafeoDB/anywidget-graph", None, "uv add anywidget-graph"),
        (
            "anywidget-vector",
            "GrafeoDB/anywidget-vector",
            None,
            "uv add anywidget-vector",
        ),
    ],
    "kosmeo": [
        ("kosmeo", "GrafeoDB/kosmeo", None, "uv add kosmeo"),
    ],
}

GAP = 6  # transparent margin below, so stacked rows keep apart


def rows():
    """(group, name, path, description, install) in README order."""
    for key, repos in ORG.items():
        for name, path, desc, install in repos:
            yield BY_KEY[key], name, path, desc or TAGLINES[name], install


def render_row(
    group: Group,
    repo: str,
    desc: str,
    install: str | None,
    theme: str,
    width: int = 800,
) -> str:
    """Mark, repo name in the project's mono, the description in its body face; the install command on the
    right (wide) or as a last line (narrow)."""
    t = tokens(group.project)[theme]
    ts = Typesetter()
    wide = width >= 600
    pad, mark_size, body_size = 16, (36 if wide else 32), 14
    text_x = pad + mark_size + 16
    name_y = pad + 14
    lines = _wrap(
        replace(group, tagline=desc), body_size, width - text_x - pad
    )  # the install sits on the name line
    parts = [
        ts.text(group.mono, repo, text_x, name_y, 15, t["foreground"], role="repo")
    ]
    y = name_y + 24
    for i, line in enumerate(lines):
        parts.append(
            _body(group, ts, line, text_x, y + i * 21, body_size, t["muted-foreground"])
        )
    last = y + (len(lines) - 1) * 21
    if install and wide:
        parts.append(
            ts.text(
                group.mono,
                install,
                width - pad,
                name_y,
                12,
                t["muted-foreground"],
                anchor="end",
                role="install",
            )
        )
    elif install:
        last += 21
        parts.append(
            ts.text(
                group.mono,
                install,
                text_x,
                last,
                12,
                t["muted-foreground"],
                role="install",
            )
        )
    height = round(last + pad + 5)
    draw = WIDGET_MARKS.get(repo)
    mark_y = (height - mark_size) / 2
    parts.insert(
        0,
        draw(t, pad, mark_y, mark_size)
        if draw
        else _mark(group, theme, t, pad, mark_y, mark_size),
    )
    parts.insert(0, frame(width, height, t["border-strong"], px(t["radius-box"])))
    return document(width, height + GAP, f"{repo}: {desc}", "".join(parts), ts.defs())


def picture(name: str, path: str, desc: str) -> str:
    base = f"{RAW}/row-{name}"
    return (
        f'<a href="https://github.com/{path}">\n<picture>\n'
        f'  <source media="{NARROW_DARK}" srcset="{base}-narrow-dark.svg">\n'
        f'  <source media="{NARROW}" srcset="{base}-narrow-light.svg">\n'
        f'  <source media="{DARK}" srcset="{base}-dark.svg">\n'
        f'  <img alt="{escape(f"{name}: {desc}")}" src="{base}-light.svg" width="100%">\n'
        "</picture>\n</a>"
    )


def section() -> str:
    out = []
    for key, repos in ORG.items():
        group = BY_KEY[key]
        out.append(
            f"### [{group.name}]({group.url})" if group.url else f"### {group.name}"
        )
        # One paragraph per project, so GitHub's paragraph margin falls between projects, not between rows.
        out.append(
            "<p>\n"
            + "\n".join(
                picture(name, path, desc or TAGLINES[name])
                for name, path, desc, _ in repos
            )
            + "\n</p>"
        )
    return "\n\n".join(out)


def main(org: Path) -> None:
    assets = org / ".github" / "readme"
    assets.mkdir(parents=True, exist_ok=True)
    for group, name, _, desc, install in rows():
        for theme in THEMES:
            for suffix, width in VARIANTS.items():
                path = assets / f"row-{name}{suffix}-{theme}.svg"
                path.write_text(
                    render_row(group, name, desc, install, theme, width),
                    encoding="utf-8",
                    newline="\n",
                )
                print("wrote", path)
    readme = org / "profile" / "README.md"
    readme.write_text(
        _replace(readme.read_text(encoding="utf-8"), START, END, section()),
        encoding="utf-8",
    )
    print("updated", readme)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
