"""A WOFF2 in real browsers: converted input must look like the expected Unicode text.

The expected text is drawn with the upstream font, which converts nothing. A package's
conftest gives `font_path` and `cases`.
"""

import base64

import pytest

from shared.fontbuild import BASE
from shared.testing import ENGINES

PAGE = """<!doctype html><meta charset="utf-8"><style>
@font-face {{ font-family: input; src: url(data:font/woff2;base64,{font}) format("woff2"); }}
@font-face {{ font-family: upstream; src: url(data:font/ttf;base64,{upstream}) format("truetype"); }}
body {{ margin: 0 }}
div, textarea {{ font: 24px/36px input; width: 1200px; white-space: pre; overflow: hidden; }}
textarea {{ border: 0; padding: 0; height: 72px; resize: none; caret-color: transparent; outline: 0; display: block; }}
</style><div></div><textarea spellcheck="false" autocapitalize="off" autocorrect="off"></textarea>"""


@pytest.fixture(scope="module", params=ENGINES)
def page(request, playwright, font_path):
    encode = lambda path: base64.b64encode(path.read_bytes()).decode()
    browser = getattr(playwright, request.param).launch()
    page = browser.new_page(viewport={"width": 1200, "height": 200})
    page.set_content(PAGE.format(font=encode(font_path.with_suffix(".woff2")), upstream=encode(BASE)))
    for family in ("input", "upstream"):
        assert page.evaluate(f"document.fonts.load('24px {family}').then(f => f.length)") == 1
    yield page
    browser.close()


PLAIN = "font-family: upstream; font-kerning: normal"


def picture(page, text, style=""):
    div = page.locator("div")
    div.evaluate("(e, [text, style]) => { e.textContent = text; e.style.cssText = style }", [text, style])
    return div.screenshot()


@pytest.mark.parametrize(
    "style", ["", "letter-spacing: 3px", "font-variant-ligatures: none"], ids=["default", "spaced", "no-ligatures"]
)
def test_renders(page, cases, style):
    for typed, rendered in cases.CONVERTED + cases.ESCAPED:
        same = picture(page, typed, style) == picture(page, rendered, f"{PLAIN}; {style}")
        assert same, typed


def test_the_comparison_sees_a_difference(page, cases):
    typed, _ = cases.BRIEF[0]
    differ = picture(page, typed) != picture(page, "Xin chao")
    assert differ


def test_literal_text(page, cases):
    # The reference font has no conversion: literal text must look the same in both.
    for text in cases.LITERAL:
        same = picture(page, text, PLAIN) == picture(page, text, "font-kerning: normal")
        assert same, text


def test_textarea_live_typing(page, cases):
    area = page.locator("textarea")
    for typed, rendered in cases.LIVE:
        area.fill("")
        area.evaluate("(e, style) => { e.style.cssText = style }", PLAIN)
        area.fill(rendered)
        expected = area.screenshot()
        area.fill("")
        area.evaluate("e => { e.style.cssText = '' }")
        area.press_sequentially(typed)
        assert area.input_value() == typed  # the font changes the look, not the text
        same = area.screenshot() == expected
        assert same, typed
