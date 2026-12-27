"""The org README's header, project grid, tiles and cards."""

from __future__ import annotations

import re
from xml.sax.saxutils import escape

from visuals import THEMES, mark
from visuals.org import CARD, GAP, HEADER, NARROW_BOX, PROJECT, PROJECTS, REPOS, TILE, TILES, files, fill, render_card, render_header, render_project, rows, sections
from visuals.projects import NEUTRAL, _wrap

COLUMN = 833  # GitHub's README column in a 1280 px window with a scrollbar


def _inner(file: str) -> str:
    return mark(file, 0, 0, 1, 1).split(">", 1)[1]


def test_the_header_and_every_project_have_the_full_sphere():
    for theme in THEMES:
        for width in (800, 400):
            svg = render_header(theme, width)
            assert _inner(f"{HEADER.key}-logo-{theme}.svg") in svg and "<rect" not in svg
        for group, _ in PROJECTS:
            for width in (PROJECT, NARROW_BOX):
                svg = render_project(group, theme, width)
                assert _inner(f"{group.key}-logo-{theme}.svg") in svg, group.name
                assert escape(f"{group.name}: {group.tagline}") in svg, group.name  # the title, for screen readers


def test_every_card_has_its_app_icon():
    for group, name, _, desc, install in rows():
        icon = _inner(f"{'grafeo-ecosystem' if name in NEUTRAL else group.key}-icon-tab.svg")
        for theme in THEMES:
            for width in (CARD, NARROW_BOX):
                svg = render_card(group, name, desc, install, theme, width)
                assert f"{name}: {desc}" in svg and icon in svg, name


def test_text_stays_inside_its_frame():
    for name, render in files():
        if not name.startswith("header"):
            svg = render("dark")
            bottom = float(re.search(r'<rect x="0.5" y="0.5" width="[\d.]+" height="([\d.]+)"', svg).group(1))
            lines = [float(y) for y in re.findall(r'data-y="([\d.]+)"', svg)]
            assert lines and max(lines) + 5 < bottom, name


def test_whole_lines_fit_the_column_and_are_equally_tall():
    assert max(2 * CARD, 3 * PROJECT, 4 * TILE) <= COLUMN
    assert len(PROJECTS) % 3 == 0 and len(TILES) % 4 == 0
    size = {name: re.search(r'height="(\d+)"', render("dark")).group(1) for name, render in files()}
    assert len({size[n] for n in size if n.startswith("project") and "narrow" not in n}) == 1
    assert all(len(_wrap(g, 14, PROJECT - GAP - 40)) <= 2 for g, _ in PROJECTS)
    for block in REPOS:
        assert len(block) % 2 == 0
        for left, right in zip(block[::2], block[1::2]):
            assert size[f"card-{left[1]}"] == size[f"card-{right[1]}"], left[1]


def test_the_page_shows_every_image_and_links_every_repo():
    text = "\n".join(sections().values())
    for name, _ in files():
        assert f"/{name}-dark.svg" in text, name
    for _, name, path, _, _ in rows():
        assert f'href="https://github.com/{path}"' in text, name
    assert "archimate" not in text.lower()  # that widget is on the StevenBtw profile, not in this organisation
    assert not re.search(r">\s+<(?!p>)", text)  # a space between two boxes would push the last to the next line


def test_the_blocks_are_replaced_between_their_markers():
    start = "<!-- {0}:start (generated in StevenBtw/StevenBtw by: uv run python -m visuals.org) -->"
    readme = "\n".join(f"text {n}\n{start.format(n)}\nold\n<!-- {n}:end -->" for n in sections())
    out = fill(readme)
    assert "old" not in out and all(f"text {n}\n" in out and body in out for n, body in sections().items())
