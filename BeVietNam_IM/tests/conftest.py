import pytest
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

from build import BASE, build


class Shaper:
    def __init__(self, path):
        font = TTFont(path)
        self.order = font.getGlyphOrder()
        self.chars = {glyph: chr(code) for code, glyph in font.getBestCmap().items()}
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))

    def glyphs(self, text, features=None):
        """(glyph name, advance, x offset, y offset) for each glyph."""
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.font, buffer, features)
        return [
            (self.order[info.codepoint], pos.x_advance, pos.x_offset, pos.y_offset)
            for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions)
        ]

    def text(self, text, features=None):
        """What the reader sees: glyphs mapped back to characters.

        Without the upstream ligatures, which have no character of their own.
        """
        features = {"liga": False, **(features or {})}
        return "".join(self.chars.get(g, f"<{g}>") for g, *_ in self.glyphs(text, features))


ENGINES = ["chromium", "webkit", "firefox"]


@pytest.fixture(scope="session")
def playwright():
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def font_path(tmp_path_factory):
    return build(tmp_path_factory.mktemp("font"))


@pytest.fixture(scope="session")
def shaper(font_path):
    return Shaper(font_path)


@pytest.fixture(scope="session")
def upstream():
    return Shaper(BASE)
