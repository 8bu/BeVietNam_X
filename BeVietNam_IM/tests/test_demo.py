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
    page.add_style_tag(content="textarea { caret-color: transparent; outline: 0 }")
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


def assert_both_on_screen(page):
    """Typed and rendered text are whole on the screen, and the page does not scroll."""
    size = page.evaluate("[innerWidth, innerHeight, document.documentElement.scrollWidth, document.documentElement.scrollHeight]")
    width, height, scroll_width, scroll_height = size
    assert scroll_width <= width and scroll_height <= height
    typed, result = page.locator("textarea").bounding_box(), page.locator("#result").bounding_box()
    for box in (typed, result):
        assert box["width"] >= 300 and box["height"] >= 100
        assert box["x"] >= 0 and box["y"] >= 0
        assert box["x"] + box["width"] <= width and box["y"] + box["height"] <= height
    return typed, result


def test_side_by_side(page):
    typed, result = assert_both_on_screen(page)
    assert typed["x"] + typed["width"] <= result["x"]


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
    page.get_by_role("button", name="Examples").click()
    page.get_by_role("button", name="Truong72").click()
    assert not page.locator("dialog").is_visible()
    typed = "Truong72 D9ai5 ho5c"
    assert page.locator("textarea").input_value() == typed
    assert page.locator("#result").text_content() == typed


def test_downloads(page, font_path):
    for label, path in (("TTF", font_path), ("WOFF2", font_path.with_suffix(".woff2"))):
        href = page.get_by_role("link", name=label, exact=True).get_attribute("href")
        assert page.request.get(page.url + href).body() == path.read_bytes()


def test_logo_and_styles_load(page):
    assert page.locator("h1 img").evaluate("e => e.complete && e.naturalWidth > 0")
    icon = page.locator("link[rel=icon]").get_attribute("href")
    for name in (icon, "basecoat.css", "LICENSE.md", "OFL.txt"):
        assert page.request.get(page.url + name).ok, name


def test_iphone(browser, site, playwright):
    if browser.browser_type.name != "webkit":
        pytest.skip("Safari's engine only")
    page = open_page(browser, site, **playwright.devices["iPhone 13"])
    typed, result = assert_both_on_screen(page)
    assert typed["y"] + typed["height"] <= result["y"]  # stacked
    area = page.locator("textarea")
    # iOS zooms into a text box below 16px.
    assert area.evaluate("e => parseFloat(getComputedStyle(e).fontSize)") >= 16
    expected = picture_of_unicode(page, "trường")
    area.tap()
    area.fill("")
    area.press_sequentially("truong72")
    assert_shows(page, expected)
    # The height left above the keyboard: both texts stay on screen.
    page.set_viewport_size({"width": 390, "height": 340})
    page.wait_for_function("document.body.clientHeight <= 340")
    assert_both_on_screen(page)
    page.context.close()
