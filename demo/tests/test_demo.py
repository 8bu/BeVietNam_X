"""The demo page, served over HTTP as built: live typing, both texts on one screen, examples, downloads."""

import functools
import http.server
import subprocess
import threading

import pytest

from build import cdn
from shared.testing import ENGINES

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
    for family in ('"BeVietNam IM BeVNI"', '"BeVietNam IM BeTelex"', PLAIN):
        assert page.evaluate("f => document.fonts.load(`24px ${f}`).then(faces => faces.length)", family) == 1
    page.add_style_tag(content="textarea { caret-color: transparent } #type { border-color: var(--border) !important }")
    return page


@pytest.fixture
def page(browser, site):
    page = open_page(browser, site, viewport={"width": 1440, "height": 900})
    yield page
    page.context.close()


def picture_of_unicode(page, text):
    """The textarea holding real Vietnamese, drawn with the font that converts nothing."""
    area = page.locator("textarea")
    keys = area.input_value()
    area.evaluate("(e, [family, text]) => { e.style.fontFamily = family; e.value = text }", [PLAIN, text])
    picture = area.screenshot()
    area.evaluate("(e, keys) => { e.style.fontFamily = ''; e.value = keys }", keys)
    return picture


def assert_shows(page, expected, message=None):
    same = page.locator("textarea").screenshot() == expected
    assert same, message


def assert_both_visible(page, height=None):
    """The typed keys are directly under the rendered text, both whole on the screen.

    height: what a keyboard leaves of the screen; the layout viewport keeps its size.
    """
    width, full, scroll_width = page.evaluate("[innerWidth, innerHeight, document.documentElement.scrollWidth]")
    assert scroll_width <= width
    area, keys = page.locator("textarea").bounding_box(), page.locator("#typed").bounding_box()
    for box in (area, keys):
        assert box["width"] >= 300 and box["height"] >= 30
        assert box["x"] >= 0 and box["y"] >= 0
        assert box["x"] + box["width"] <= width and box["y"] + box["height"] <= (height or full)
    # Only the preview's label stands between them.
    assert area["y"] + area["height"] <= keys["y"] <= area["y"] + area["height"] + 40
    return area, keys


def test_one_centred_column(page):
    area, _ = assert_both_visible(page)
    assert area["width"] <= 720
    assert abs(area["x"] + area["width"] / 2 - 720) <= 8


def test_live_typing(page):
    area = page.locator("textarea")
    typed = "Xin cha2o ta5m bie65t, d9ang A110"
    expected = picture_of_unicode(page, "Xin chào tạm biệt, đang A10")
    area.fill("")
    area.press_sequentially(typed)
    assert area.input_value() == typed  # no script converts the text
    assert page.locator("#typed").text_content() == typed
    assert_shows(page, expected)


def test_preview_keeps_the_keys(page):
    preview = page.locator("#typed")
    assert "Plain" in preview.evaluate("e => getComputedStyle(e).fontFamily")
    assert preview.evaluate("e => !e.isContentEditable")
    plain = preview.screenshot()
    preview.evaluate("e => e.style.fontFamily = 'var(--im)'")
    differs = preview.screenshot() != plain
    assert differs


def test_editing_inside_the_rendered_text(page):
    area = page.locator("textarea")
    area.fill("chao ban")
    expected = picture_of_unicode(page, "chào ban")
    area.evaluate("e => e.setSelectionRange(4, 4)")  # after the picture: it sets the value
    area.press_sequentially("2")
    assert area.input_value() == "chao2 ban"
    assert_shows(page, expected)
    area.evaluate("e => e.setSelectionRange(6, 9)")
    area.press_sequentially("em")
    assert area.input_value() == "chao2 em"
    assert page.locator("#typed").text_content() == "chao2 em"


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
    assert page.locator("#typed").text_content() == ""


def test_example_fills_both(page):
    typed = "Truong72 D9ai5 ho5c"
    page.get_by_role("button", name="Truong72").click()
    assert page.locator("textarea").input_value() == typed
    assert page.locator("#typed").text_content() == typed


def test_downloads(page, font_path):
    for label, path in (("TTF", font_path), ("WOFF2", font_path.with_suffix(".woff2"))):
        href = page.get_by_role("link", name=label, exact=True).get_attribute("href")
        assert page.request.get(page.url + href).body() == path.read_bytes()


def switch(page, name):
    page.get_by_role("button", name=name, exact=True).click()
    page.evaluate("document.fonts.ready.then(() => 0)")


def test_switch_to_telex(page, font_path):
    area = page.locator("textarea")
    switch(page, "Telex")
    assert page.get_by_label("Type Telex here").count() == 1
    assert "nặng" in page.locator("#keys").inner_text() and "dd" in page.locator("#keys").inner_text()
    assert "keep the letter" in page.locator("#note").text_content()
    assert area.input_value() == "Xin chaof tamj bieetj"  # the untouched example follows
    for label in ("TTF", "WOFF2"):
        href = page.get_by_role("link", name=label, exact=True).get_attribute("href")
        built = font_path.parent / f"BeVietNam_IM_BeTelex-Regular.{label.lower()}"
        assert page.request.get(page.url + href).body() == built.read_bytes()
    expected = picture_of_unicode(page, "trường")
    area.fill("")
    area.press_sequentially("truowngf")
    assert_shows(page, expected)
    page.get_by_role("button", name="Truowngf").click()
    assert page.locator("#typed").text_content() == "Truowngf DDaij hojc"

    switch(page, "VNI")
    assert page.get_by_label("Type VNI here").count() == 1
    assert area.input_value() == "Truong72 D9ai5 ho5c"
    assert page.get_by_role("link", name="TTF").get_attribute("href") == "BeVietNam_IM_BeVNI-Regular.ttf"


def test_switch_keeps_own_text(page):
    area = page.locator("textarea")
    area.fill("chao2 ban")
    switch(page, "Telex")
    assert area.input_value() == "chao2 ban"
    assert page.locator("#typed").text_content() == "chao2 ban"


def test_switch_keeps_typed_text_that_reads_like_an_example(page):
    area = page.locator("textarea")
    switch(page, "Telex")
    area.fill("")
    area.press_sequentially("Tieengs Vieetj cos daaus")
    switch(page, "VNI")
    assert area.input_value() == "Tieengs Vieetj cos daaus"


def test_choice_is_remembered(page):
    switch(page, "Telex")
    page.reload()
    assert page.get_by_role("button", name="Telex", exact=True).get_attribute("aria-pressed") == "true"
    assert page.locator("textarea").input_value() == "Xin chaof tamj bieetj"
    assert "Telex" in page.locator("textarea").evaluate("e => getComputedStyle(e).fontFamily")
    switch(page, "VNI")
    page.reload()
    assert page.locator("textarea").input_value() == "Xin chao2 tam5 biet65"


@pytest.mark.parametrize("width", [320, 375, 390, 430])
def test_narrow_header_fits(browser, site, width):
    page = open_page(browser, site, viewport={"width": width, "height": 700})
    for name in ("Telex", "VNI"):
        switch(page, name)
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        # The logo is not squeezed by the controls.
        ratio = "e => e.width / e.height - e.naturalWidth / e.naturalHeight"
        assert abs(page.locator("h1 img").evaluate(ratio)) < 0.2
    page.context.close()


def test_logo_and_styles_load(page):
    assert page.locator("h1 img").evaluate("e => e.complete && e.naturalWidth > 0")
    icons = page.locator("link[rel$=icon]").evaluate_all("links => links.map(e => e.getAttribute('href'))")
    links = page.locator("footer a[href$='.txt'], footer a[href$='.md']")
    licences = links.evaluate_all("links => links.map(e => e.getAttribute('href'))")
    assert licences == ["MIT.txt", "OFL.txt", "LICENSE.md"]
    for name in (*icons, *licences, "wordmark.svg", "basecoat.css"):
        assert page.request.get(page.url + name).ok, name


@pytest.mark.parametrize("clipboard", [True, False], ids=["clipboard", "lan"])
def test_copy_css(page, clipboard):
    """`lan`: a plain HTTP address has no navigator.clipboard."""
    page.evaluate("""clipboard => {
        const value = clipboard ? { writeText: async (text) => { window.copied = text; } } : undefined;
        Object.defineProperty(navigator, "clipboard", { configurable: true, get: () => value });
        document.addEventListener("copy", () => { window.copied = document.activeElement.value; });
    }""", clipboard)
    for name, method in (("VNI", "vni"), ("Telex", "telex")):
        switch(page, name)
        page.get_by_role("button", name="Copy CSS").click()
        css = page.evaluate("window.copied")
        # The CDN URL once these fonts are published, the file beside the style until then.
        assert f'src: url("{cdn()}BeVietNam_IM_Be{name}-Regular.woff2")' in css
        assert f'@font-face {{ font-family: "BeVietNam IM Be{name}"' in css and f".bevietnam-im-be{method} {{" in css


def test_analytics_on_the_deployed_host_only(page, browser, font_path):
    assert page.evaluate("window.posthog") is None
    context = browser.new_context()
    home = "https://8bu.dev/bvnx/"  # where it is deployed: under a path
    sent = []

    def serve(route):
        url = route.request.url
        if url.startswith(home):
            name = url.removeprefix(home) or "index.html"
            path = font_path.parent / name
            if path.is_file():
                kind = "text/html" if name.endswith(".html") else None
                return route.fulfill(path=path, content_type=kind)
        sent.append(url)
        route.abort()  # PostHog's library: its stub keeps what would be sent

    context.route("**/*", serve)
    live = context.new_page()
    live.goto(home)
    for family in ('"BeVietNam IM BeVNI"', '"BeVietNam IM BeTelex"', PLAIN):
        assert live.evaluate("f => document.fonts.load(`24px ${f}`).then(faces => faces.length)", family) == 1
    assert live.locator("h1 img").evaluate("e => e.decode().then(() => e.naturalWidth > 0)")
    live.locator("textarea").fill("bi mat cua toi")
    live.locator("#phrases button").first.click()
    live.locator("textarea").fill("bi mat cua toi")
    with live.expect_download():
        live.get_by_role("link", name="TTF").click()
    init, events = live.evaluate("""() => [posthog._i[0].slice(0, 2),
        [...posthog].map(([name, event, properties]) => [name, event, properties])]""")
    token, options = init
    assert token.startswith("phc_")
    assert live.evaluate("posthog._i[0][1].before_send({ properties: {} }).properties.site") == "BeVietNam_X"
    assert options["autocapture"] is False and options["disable_session_recording"] is True
    assert events == [["capture", name, {"method": "vni"}] for name in ("$pageview", "pick_example", "download_font")]
    assert all("posthog" in url or url.endswith("favicon.ico") for url in sent), sent  # no asset outside the path
    context.close()


def test_cdn_only_for_published_fonts(tmp_path):
    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                        "-c", "tag.gpgsign=false", *args], cwd=tmp_path, check=True, capture_output=True)

    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.2.0"\n')
    font = tmp_path / "shared" / "font"
    font.parent.mkdir()
    font.write_text("a")
    git("init")
    git("add", ".")
    git("commit", "-m", "a")
    git("tag", "v1.2.0")
    assert cdn(tmp_path) == ""  # not published
    git("tag", "dist-v1.2.0")
    assert cdn(tmp_path) == "https://cdn.jsdelivr.net/gh/8bu/BeVietNam_X@dist-v1.2.0/dist/"
    font.write_text("b")
    assert cdn(tmp_path) == ""  # changed since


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
    assert area.evaluate("e => document.activeElement === e && e.selectionStart === e.value.length")
    keyboard(page, 424)
    assert_both_visible(page, 424)
    assert not page.locator("header").is_visible()
    # A long text scrolls inside both boxes, which follow the caret.
    area.press_sequentially(" Tie61ng Vie65t co1 da61u" * 8)
    assert_both_visible(page, 424)
    for box, least in ((area, 60), (page.locator("#typed"), 30)):
        assert box.evaluate("(e, n) => e.scrollTop + e.clientHeight >= e.scrollHeight - 1 && e.clientHeight >= n", least)
    area.blur()
    assert page.locator("header").is_visible()
    page.context.close()


def notice(page):
    page.evaluate("document.fonts.ready.then(() => 0)")
    return page.locator("#message").text_content()


def method_of(page):
    return page.locator("#method [aria-pressed=true]").get_attribute("value")


def enter(page, keys):
    area = page.locator("textarea")
    area.fill("")
    area.press_sequentially(keys)
    assert area.input_value() == keys  # detection never alters the text


@pytest.mark.parametrize("start, keys, other, name", [
    ("vni", "Xin chaof tamj bieetj ", "telex", "Telex"),
    ("vni", "DDaij hocj Truowngf ", "telex", "Telex"),
    ("telex", "Xin chao2 tam5 biet65 ", "vni", "VNI"),
    ("telex", "Truong72 D9ai5 ho5c ", "vni", "VNI"),
])
def test_detects_the_method(page, start, keys, other, name):
    if start == "telex":
        switch(page, "Telex")
        page.evaluate("sessionStorage.clear()")
        page.reload()
    enter(page, keys)
    page.locator("#message", has_text=f"Switched to {name}.").wait_for()
    assert method_of(page) == other
    assert page.locator("textarea").input_value() == keys
    assert page.locator("#typed").text_content() == keys
    page.get_by_role("button", name="Undo").click()
    assert method_of(page) == start and notice(page) == ""
    page.locator("textarea").press_sequentially("x ")
    assert method_of(page) == start and notice(page) == ""


@pytest.mark.parametrize("method, keys", [
    ("VNI", "The car has six new boxes, now I know how to add this to a bus. "),
    ("VNI", "I saw her as far as the law was low; see you too soon, off for tax "),
    ("VNI", "file mp3, paper A4 and A10, year 2026, U23, B52, covid19, h264 "),
    ("Telex", "file mp3, paper A4 and A10, year 2026, U23, B52, covid19, h264 "),
    ("Telex", "The car has six new boxes, now I know how to add this to a bus. "),
    ("Telex", "Xin chaof tamj bieetj tam5 biet65 "),
    ("VNI", "Xin chao2 tam5 chaof tamj "),
])
def test_no_switch_without_clear_evidence(page, method, keys):
    switch(page, method)
    page.evaluate("sessionStorage.clear()")
    page.reload()
    enter(page, keys)
    assert method_of(page) == method.lower()
    assert notice(page) == ""


def test_hint(page):
    enter(page, "toi noi chaof ")  # one clear word
    assert notice(page) == "Looks like Telex." and method_of(page) == "vni"
    page.get_by_role("button", name="Switch", exact=True).click()
    assert method_of(page) == "telex" and notice(page) == ""
    assert page.locator("textarea").input_value() == "toi noi chaof "

    enter(page, "chao2 ")
    assert notice(page) == "Looks like VNI."
    page.get_by_role("button", name="Dismiss").click()
    page.locator("textarea").press_sequentially("tam5 biet65 ")
    assert notice(page) == "" and method_of(page) == "telex"


def test_mixed_text_only_hints(page):
    enter(page, "please chaof tamj ")
    assert notice(page) == "Looks like Telex." and method_of(page) == "vni"


def test_hand_choice_only_hints(page):
    switch(page, "VNI")
    enter(page, "Xin chaof tamj bieetj ")
    assert notice(page) == "Looks like Telex." and method_of(page) == "vni"
    page.reload()  # the same session
    enter(page, "Xin chaof tamj bieetj ")
    assert notice(page) == "Looks like Telex." and method_of(page) == "vni"


def test_paste_and_caret(page):
    area = page.locator("textarea")
    area.fill("")
    area.press_sequentially("chaof tamj")  # the second word is not finished
    assert notice(page) == "Looks like Telex." and method_of(page) == "vni"
    area.evaluate("e => e.setSelectionRange(0, 0)")
    area.press_sequentially("Xin ")
    assert method_of(page) == "telex"
    assert area.input_value() == "Xin chaof tamj"
    assert area.evaluate("e => e.selectionStart") == 4  # the switch leaves the caret


@pytest.mark.parametrize("width", [320, 390])
def test_box_top_row_fits(browser, site, width):
    page = open_page(browser, site, viewport={"width": width, "height": 700})
    heights = lambda: page.locator("#bar").bounding_box()["height"]
    empty = heights()
    enter(page, "chaof ")
    assert notice(page) == "Looks like Telex."
    one_row = heights()
    enter(page, "chaof tamj ")
    assert notice(page) == "Switched to Telex."
    if width == 390:
        assert empty == one_row == heights()
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    page.context.close()
