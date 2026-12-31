"""The HarfBuzz tests that every font passes. A package's conftest gives the fixtures:
`font_path`, `shaper`, `reference`, `cases` (its expectations) and `font_names`.
"""

import pytest
from fontTools.ttLib import TTFont


@pytest.mark.parametrize(
    "features",
    [None, {"liga": False, "calt": False}, {"kern": False}],
    ids=["default", "no-liga-calt", "no-kern"],
)
def test_converts_whatever_the_css_features(shaper, cases, features):
    for typed, rendered in cases.CONVERTED:
        assert shaper.text(typed, features) == rendered


def test_word_boundaries(shaper, upstream, reference, cases):
    """Font and reference agree on where a word ends."""
    for typed, rendered in cases.BOUNDARIES:
        assert reference(typed) == rendered
        assert shaper.glyphs(typed, {"liga": False}) == upstream.glyphs(rendered, {"liga": False}), typed


def test_keeps_upstream_shaping_and_kerning(shaper, upstream, cases):
    for text in cases.UNCONVERTED:
        assert shaper.glyphs(text) == upstream.glyphs(text), text


def test_converted_text_is_spaced_like_typed_unicode(shaper, upstream, cases):
    """No glyph is left of a consumed key, so letter-spacing opens no gap."""
    for typed, rendered in cases.CONVERTED + cases.ESCAPED:
        assert shaper.glyphs(typed, {"liga": False}) == upstream.glyphs(rendered, {"liga": False}), typed


def test_names(font_path, font_names):
    family, postscript = font_names
    names = TTFont(font_path)["name"]
    assert names.getDebugName(1) == family
    assert names.getDebugName(6) == postscript
    assert "Be Vietnam Pro Project Authors" in names.getDebugName(0)
    assert "SIL Open Font License" in names.getDebugName(13)
    assert font_path.with_suffix(".woff2").exists()
