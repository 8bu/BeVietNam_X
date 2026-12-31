"""The demo page, served over HTTP as built: live typing, the switch, examples, downloads."""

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
    # No caret, and no rounded border: its antialiasing differs between screenshots.
    page.add_style_tag(content="textarea { caret-color: transparent; outline: 0; border: 0; border-radius: 0 }")
    return page


@pytest.fixture
def page(browser, site):
    page = open_page(browser, site)
    yield page
    page.context.close()


def picture_of_unicode(page, text):
    """The text box holding real Vietnamese, drawn with the font that converts nothing."""
    area = page.locator("textarea")
    area.evaluate("(e, family) => e.style.fontFamily = family", PLAIN)
    area.fill(text)
    picture = area.screenshot()
    area.fill("")
    area.evaluate("e => e.style.fontFamily = ''")
    return picture


def test_live_typing(page):
    area = page.locator("textarea")
    expected = picture_of_unicode(page, "Xin chào tạm biệt, đang A10")
    typed = "Xin cha2o ta5m bie65t, d9ang A110"
    area.press_sequentially(typed)
    assert area.input_value() == typed  # no script converts the text
    same = area.screenshot() == expected
    assert same


def test_every_keystroke_shows_at_once(page):
    area = page.locator("textarea")
    # "iê" needs a coda, so the keys show until the "t" completes the syllable.
    steps = [("v", "v"), ("i", "vi"), ("e", "vie"), ("6", "vie6"), ("5", "vie65"), ("t", "việt")]
    pictures = [picture_of_unicode(page, shown) for _, shown in steps]
    for (key, shown), expected in zip(steps, pictures):
        area.press_sequentially(key)
        same = area.screenshot() == expected
        assert same, shown


def test_backspace_takes_back_one_key(page):
    area = page.locator("textarea")
    expected = picture_of_unicode(page, "chao")
    area.press_sequentially("chao2")
    area.press("Backspace")
    assert area.input_value() == "chao"
    same = area.screenshot() == expected
    assert same


def test_switch_reveals_the_typed_keys(page):
    area = page.locator("textarea")
    converted = area.screenshot()
    page.get_by_text("What you typed").click()
    assert "Plain" in area.evaluate("e => getComputedStyle(e).fontFamily")
    assert area.input_value() == "Xin chao2 tam5 biet65"
    differs = area.screenshot() != converted
    assert differs
    page.get_by_text("BeVietNam VNI", exact=True).click()
    same = area.screenshot() == converted
    assert same


def test_example_fills_the_text_box(page):
    page.get_by_role("button", name="Xin cha2o").click()
    assert page.locator("textarea").input_value() == "Xin cha2o ta5m bie65t"


def test_downloads(page, font_path):
    for label, path in (("TTF", font_path), ("WOFF2", font_path.with_suffix(".woff2"))):
        href = page.get_by_role("link", name=label, exact=True).get_attribute("href")
        assert page.request.get(page.url + href).body() == path.read_bytes()


def test_iphone(browser, site, playwright):
    if browser.browser_type.name != "webkit":
        pytest.skip("Safari's engine only")
    page = open_page(browser, site, **playwright.devices["iPhone 13"])
    # Nothing is wider than the screen, and iOS zooms into a text box below 16px.
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    area = page.locator("textarea")
    assert area.evaluate("e => parseFloat(getComputedStyle(e).fontSize)") >= 16
    expected = picture_of_unicode(page, "trường")
    area.tap()
    area.press_sequentially("truong72")
    same = area.screenshot() == expected
    assert same
    page.get_by_text("What you typed").tap()
    assert page.locator("#raw").is_checked()
    page.context.close()
