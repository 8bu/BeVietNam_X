"""The demo page, served over HTTP as built: live typing, both texts on one screen, examples, downloads."""

import functools
import http.server
import threading

import pytest
from conftest import ENGINES

PLAIN = '"Be Vietnam Pro Plain", sans-serif'


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def site(font_path):
    handler = functools.partial(Quiet, directory=font_path.parent)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{server.server_port}/"
        server.shutdown()


@pytest.fixture(scope="module", params=ENGINES)
def browser(request, playwright):
    browser = getattr(playwright, request.param).launch()
    yield browser
    browser.close()


def open_page(browser, site, **options):
    context = browser.new_context(**options)
    page = context.new_page()
    page.goto(site)
    for family in ('"BeVietNam VNI"', PLAIN):
        assert page.evaluate("f => document.fonts.load(`24px ${f}`).then(faces => faces.length)", family) == 1
    page.add_style_tag(content="textarea { caret-color: transparent } #type { border-color: var(--border) !important }")
    return page


@pytest.fixture
def page(browser, site):
    page = open_page(browser, site, viewport={"width": 1440, "height": 900})
    yield page
    page.context.close()


def picture_of_unicode(page, text):
    """The result pane holding real Vietnamese, drawn with the font that converts nothing."""
    result = page.locator("#result")
    result.evaluate("(e, [family, text]) => { e.style.fontFamily = family; e.textContent = text }", [PLAIN, text])
    picture = result.screenshot()
    result.evaluate("e => { e.style.fontFamily = ''; e.textContent = document.querySelector('textarea').value }")
    return picture


def assert_shows(page, expected, message=None):
    same = page.locator("#result").screenshot() == expected
    assert same, message


def assert_both_visible(page, height=None):
    """The rendered text is directly under the typed keys, both whole on the screen.

    height: what a keyboard leaves of the screen; the layout viewport keeps its size.
    """
    width, full, scroll_width = page.evaluate("[innerWidth, innerHeight, document.documentElement.scrollWidth]")
    assert scroll_width <= width
    typed, result = page.locator("textarea").bounding_box(), page.locator("#result").bounding_box()
    for box in (typed, result):
        assert box["width"] >= 300 and box["height"] >= 36
        assert box["x"] >= 0 and box["y"] >= 0
        assert box["x"] + box["width"] <= width and box["y"] + box["height"] <= (height or full)
    assert typed["y"] + typed["height"] <= result["y"] <= typed["y"] + typed["height"] + 2
    return typed, result


def test_one_centred_column(page):
    typed, result = assert_both_visible(page)
    assert typed["width"] <= 720
    assert abs(typed["x"] + typed["width"] / 2 - 720) <= 8


def test_live_typing(page):
    area = page.locator("textarea")
    typed = "Xin cha2o ta5m bie65t, d9ang A110"
    expected = picture_of_unicode(page, "Xin chào tạm biệt, đang A10")
    area.fill("")
    area.press_sequentially(typed)
    assert area.input_value() == typed  # no script converts the text
    assert page.locator("#result").text_content() == typed
    assert_shows(page, expected)


def test_typed_text_keeps_the_keys(page):
    area = page.locator("textarea")
    assert "Plain" in area.evaluate("e => getComputedStyle(e).fontFamily")
    converted = area.screenshot()
    area.evaluate("e => e.style.fontFamily = 'var(--vni)'")
    differs = area.screenshot() != converted
    assert differs


def test_every_keystroke_shows_at_once(page):
    area = page.locator("textarea")
    area.fill("")
    # "iê" needs a coda, so the keys show until the "t" completes the syllable.
    steps = [("v", "v"), ("i", "vi"), ("e", "vie"), ("6", "vie6"), ("5", "vie65"), ("t", "việt")]
    pictures = [picture_of_unicode(page, shown) for _, shown in steps]
    for (key, shown), expected in zip(steps, pictures):
        area.press_sequentially(key)
        assert_shows(page, expected, shown)


def test_backspace_takes_back_one_key(page):
    area = page.locator("textarea")
    expected = picture_of_unicode(page, "chao")
    area.fill("")
    area.press_sequentially("chao2")
    area.press("Backspace")
    assert area.input_value() == "chao"
    assert_shows(page, expected)


def test_clear_empties_both(page):
    page.get_by_role("button", name="Clear").click()
    assert page.locator("textarea").input_value() == ""
    assert page.locator("#result").text_content() == ""


def test_example_fills_both(page):
    typed = "Truong72 D9ai5 ho5c"
    page.get_by_role("button", name="Truong72").click()
    assert page.locator("textarea").input_value() == typed
    assert page.locator("#result").text_content() == typed


def test_downloads(page, font_path):
    for label, path in (("TTF", font_path), ("WOFF2", font_path.with_suffix(".woff2"))):
        href = page.get_by_role("link", name=label, exact=True).get_attribute("href")
        assert page.request.get(page.url + href).body() == path.read_bytes()


def test_logo_and_styles_load(page):
    assert page.locator("h1 img").evaluate("e => e.complete && e.naturalWidth > 0")
    icon = page.locator("link[rel=icon]").get_attribute("href")
    for name in (icon, "wordmark.svg", "basecoat.css", "LICENSE.md", "OFL.txt"):
        assert page.request.get(page.url + name).ok, name


def keyboard(page, visible):
    """What iOS does: the visual viewport shrinks, the layout viewport does not."""
    page.evaluate("""height => {
        Object.defineProperty(visualViewport, "height", { configurable: true, get: () => height });
        visualViewport.dispatchEvent(new Event("resize"));
    }""", visible)


def test_iphone(browser, site, playwright):
    if browser.browser_type.name != "webkit":
        pytest.skip("Safari's engine only")
    page = open_page(browser, site, **{**playwright.devices["iPhone 13"], "viewport": {"width": 390, "height": 844}})
    assert_both_visible(page)
    area = page.locator("textarea")
    # iOS zooms into a text box below 16px.
    assert area.evaluate("e => parseFloat(getComputedStyle(e).fontSize)") >= 16
    expected = picture_of_unicode(page, "trường")
    area.tap()
    area.fill("")
    area.press_sequentially("truong72")
    assert_shows(page, expected)
    keyboard(page, 424)
    assert_both_visible(page, 424)
    assert not page.locator("header").is_visible()
    # A long text scrolls inside the two boxes, which follow the caret.
    area.press_sequentially(" Tie61ng Vie65t co1 da61u" * 8)
    assert_both_visible(page, 424)
    for box in (area, page.locator("#result")):
        assert box.evaluate("e => e.scrollTop + e.clientHeight >= e.scrollHeight - 1 && e.clientHeight >= 60")
    area.blur()
    assert page.locator("header").is_visible()
    page.context.close()
