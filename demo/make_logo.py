"""Draw the logo of the demo page, as paths, from Be Vietnam Pro Bold.

The wordmark for the header, "BeVietNam X" with the X on a yellow block, and a yellow "â" on a black
square for the favicon, also as PNG.
Run `uv run python demo/make_logo.py`.
"""

from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
BASE = HERE / "vendor" / "logo-font" / "BeVietnamPro-Bold.ttf"
OUT = HERE / "logo"
INK = "#18181b"
YELLOW = "#facc15"

font = TTFont(BASE)
glyphs, cmap = font.getGlyphSet(), font.getBestCmap()


def path(text: str, scale: float, x: float, baseline: float) -> tuple[str, float]:
    """Path data of the text from (x, baseline), and where it ends."""
    pen = SVGPathPen(glyphs, ntos=lambda n: f"{round(n, 2):g}")
    for char in text:
        glyph = glyphs[cmap[ord(char)]]
        glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        x += glyph.width * scale
    return pen.getCommands(), x


def svg(width: float, height: float, label: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" role="img" aria-label="{label}">'
        f"<title>{label}</title>{body}</svg>\n"
    )


def wordmark() -> str:
    # The box runs from the ascenders to the descenders, so the word needs no padding.
    name, end = path("BeVietNam", 0.04, 0, 34)
    block = round(end) + 8  # the space
    x, x_end = path("X", 0.04, block + 6, 34)
    width = round(x_end + 6)
    return svg(
        width, 42, "BeVietNam X",
        f'<path d="{name}" fill="{INK}"/>'
        f'<rect x="{block}" width="{width - block}" height="42" rx="6" fill="{YELLOW}"/>'
        f'<path d="{x}" fill="{INK}"/>',
    )


def mark() -> str:
    """64 units square."""
    bounds = BoundsPen(glyphs)
    glyph = glyphs[cmap[ord("â")]]
    glyph.draw(bounds)
    x0, y0, x1, y1 = bounds.bounds
    scale = 0.063
    letter, _ = path("â", scale, 32 - scale * (x0 + x1) / 2, 32 + scale * (y0 + y1) / 2)
    return svg(
        64, 64, "BeVietNam X",
        f'<rect width="64" height="64" rx="12" fill="{INK}"/>'
        f'<path d="{letter}" fill="{YELLOW}"/>',
    )


def rasterise(markup: str) -> None:
    """The mark as the PNG icons; iOS rounds the corners of its own icon, so that one is square."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        for file, size, source in (
            ("favicon-32.png", 32, markup),
            ("apple-touch-icon.png", 180, markup.replace(' rx="12"', "")),
        ):
            page.set_viewport_size({"width": size, "height": size})
            page.set_content(f"<style>body {{ margin: 0 }} svg {{ display: block; width: {size}px }}</style>{source}")
            page.screenshot(path=OUT / file, omit_background=True)
        browser.close()


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for file, markup in {"wordmark.svg": wordmark(), "mark.svg": mark()}.items():
        (OUT / file).write_text(markup)
    rasterise(mark())


if __name__ == "__main__":
    main()
