"""The org README's per-repo rows."""

from __future__ import annotations

import re

from visuals import THEMES, mark
from visuals.projects import NEUTRAL
from visuals.org import ORG, END, START, render_row, rows, section
from visuals.readme import _replace


def test_every_row_renders_wide_and_narrow_in_both_themes():
    for group, name, _, desc, install in rows():
        assert desc, name
        for theme in THEMES:
            for width in (800, 400):
                svg = render_row(group, name, desc, install, theme, width)
                assert re.search(rf'<svg[^>]*\bwidth="{width}"', svg), name
                assert f"{name}: {desc}" in svg, name  # the title, for screen readers


def test_the_section_links_every_repo_once():
    text = section()
    for repos in ORG.values():
        for name, path, _, _ in repos:
            assert text.count(f'href="https://github.com/{path}"') == 1, name
            assert f"row-{name}-light.svg" in text
    assert "###" not in text


def test_the_block_is_replaced_between_its_markers():
    readme = f"intro\n{START}\nold\n{END}\nafter"
    out = _replace(readme, START, END, section())
    assert "old" not in out and out.startswith("intro") and out.endswith("after")


def test_rows_wear_their_projects_small_mark():
    for group, name, _, desc, install in rows():
        if group.key == "anywidgets":  # each widget keeps its own mark
            continue
        owner = "grafeo-ecosystem" if name in NEUTRAL else group.key
        for theme in THEMES:
            small = mark(f"{owner}-mark-64-solid-{theme}.svg", 0, 0, 1, 1).split(">", 1)[1]
            assert small in render_row(group, name, desc, install, theme), name
