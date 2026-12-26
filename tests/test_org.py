"""The org README's banners and cards."""

from __future__ import annotations

import re
from xml.sax.saxutils import escape

from visuals import THEMES, mark
from visuals.org import BY_KEY, CARD, CARD_NARROW, END, HEADER, ORG, START, files, render_banner, render_card, rows, section
from visuals.projects import NEUTRAL
from visuals.readme import _replace


def test_every_banner_has_the_full_sphere_and_no_frame():
    for group in (HEADER, *(BY_KEY[key] for key in ORG)):
        for theme in THEMES:
            sphere = mark(f"{group.key}-logo-{theme}.svg", 0, 0, 1, 1).split(">", 1)[1]
            for width in (800, 400):
                svg = render_banner(group, theme, width)
                assert sphere in svg and "<rect" not in svg, group.key
                assert escape(f"{group.name}: {group.tagline}") in svg, group.key  # the title, for screen readers


def test_every_card_renders_wide_and_narrow_with_its_app_icon():
    for group, name, _, desc, install in rows():
        icon = mark(f"{'grafeo-ecosystem' if name in NEUTRAL else group.key}-icon-tab.svg", 0, 0, 1, 1).split(">", 1)[1]
        for theme in THEMES:
            for width in (CARD, CARD_NARROW):
                svg = render_card(group, name, desc, install, theme, width)
                assert re.search(rf'<svg[^>]*\bwidth="{width}"', svg), name
                assert f"{name}: {desc}" in svg and icon in svg, name


def test_a_cards_text_stays_inside_its_frame():
    for name, render in files():
        if name.startswith("card"):
            svg = render("dark")
            bottom = float(re.search(r'<rect x="0.5" y="0.5" width="[\d.]+" height="([\d.]+)"', svg).group(1))
            lines = [float(y) for y in re.findall(r'data-y="([\d.]+)"', svg)]
            assert lines and max(lines) + 5 < bottom, name


def test_two_cards_on_one_line_are_equally_tall():
    heights = {name: re.search(r'height="(\d+)"', render("dark")).group(1) for name, render in files()}
    for repos in ORG.values():
        for left, right in zip(repos[::2], repos[1::2]):
            assert heights[f"card-{left[0]}"] == heights[f"card-{right[0]}"], left[0]


def test_the_section_shows_every_image_and_links_every_repo_once():
    text = section()
    for name, _ in files():
        if name.startswith(("banner", "card")):
            assert f"/{name}-dark.svg" in text
    for repos in ORG.values():
        for name, path, _, _ in repos:
            assert text.count(f'href="https://github.com/{path}"') == 1, name
    assert not re.search(r">\s+<(?!p>)", text)  # a space between two cards would push the second to the next line


def test_the_block_is_replaced_between_its_markers():
    readme = f"intro\n{START}\nold\n{END}\nafter"
    out = _replace(readme, START, END, section())
    assert "old" not in out and out.startswith("intro") and out.endswith("after")
