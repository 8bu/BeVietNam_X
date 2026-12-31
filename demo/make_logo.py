"""Draw the logo of the demo page, as paths, from Be Vietnam Pro Bold.

The wordmark is "BeVietNam X" on one black block, the mark is its X on a black squircle.
Run `uv run python demo/make_logo.py`.
"""

from math import copysign, cos, sin, tau
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
BOLD = TTFont(HERE / "vendor" / "logo-font" / "BeVietnamPro-Bold.ttf")
OUT = HERE / "logo"
NAME = "BeVietNam X"
INK = "#17140d"  # a warm black
PAPER = "#fffcf2"  # white on the black
YELLOW = "#ffc72c"  # warm, no green in it
SCALE = 0.04  # of the wordmark: the capitals are about 29 units high
PADDING = 12  # from the letters to every edge of the block


def number(n: float) -> str:
    return f"{round(n, 2):g}"


def draw(pen, text: str, scale: float, x: float, baseline: float = 0) -> float:
    """Draw the text into the pen from (x, baseline), and return where it ends."""
    glyphs, cmap = BOLD.getGlyphSet(), BOLD.getBestCmap()
    for char in text:
        glyph = glyphs[cmap[ord(char)]]
        glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        x += glyph.width * scale
    return x


def path(text: str, fill: str, x: float = 0, scale: float = SCALE, baseline: float = 0):
    """The text as a path, the bounds of its outline, and where it ends."""
    glyphs = BOLD.getGlyphSet()
    pen, bounds = SVGPathPen(glyphs, ntos=number), BoundsPen(glyphs)
    end = draw(pen, text, scale, x, baseline)
    draw(bounds, text, scale, x, baseline)
    return f'<path d="{pen.getCommands()}" fill="{fill}"/>', bounds.bounds, end


def svg(box: tuple[float, float, float, float], body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(map(number, box))}" role="img" aria-label="{NAME}">'
        f"<title>{NAME}</title>{body}</svg>\n"
    )


def wordmark() -> str:
    name, (left, top, _, bottom), end = path("BeVietNam", YELLOW)
    x, (_, x_top, right, x_bottom), _ = path("X", PAPER, end + 8)
    top, bottom = min(top, x_top), max(bottom, x_bottom)
    box = (left - PADDING, top - PADDING, right - left + 2 * PADDING, bottom - top + 2 * PADDING)
    ground = " ".join(f'{key}="{number(value)}"' for key, value in zip(("x", "y", "width", "height"), box))
    return svg(box, f'<rect {ground} rx="10" fill="{INK}"/>{name}{x}')


def squircle(fill: str, power: int = 4, points: int = 128) -> str:
    """The superellipse |x|^power + |y|^power = 1, filling a square 64 units wide."""
    def coordinate(value: float) -> str:
        return number(32 + 32 * copysign(abs(value) ** (2 / power), value))

    turns = (tau * i / points for i in range(points))
    return f'<path d="M{"L".join(f"{coordinate(cos(t))} {coordinate(sin(t))}" for t in turns)}Z" fill="{fill}"/>'


def mark(ground: str) -> str:
    """The X, centred on its ground, 64 units wide."""
    scale = 0.06
    _, (x0, y0, x1, y1), _ = path("X", PAPER, scale=scale)
    x = path("X", PAPER, 32 - (x0 + x1) / 2, scale, 32 - (y0 + y1) / 2)[0]
    return svg((0, 0, 64, 64), ground + x)


def rasterise(icon: str, square: str) -> None:
    """The mark as the PNG icons; iOS cuts the corners of its own icon, so that one is square."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        for file, size, source in (
            ("favicon-32.png", 32, icon),
            ("apple-touch-icon.png", 180, square),
        ):
            page.set_viewport_size({"width": size, "height": size})
            page.set_content(f"<style>body {{ margin: 0 }} svg {{ display: block; width: {size}px }}</style>{source}")
            page.screenshot(path=OUT / file, omit_background=True)
        browser.close()


def main() -> None:
    OUT.mkdir(exist_ok=True)
    icon = mark(squircle(INK))
    for file, content in {"wordmark.svg": wordmark(), "mark.svg": icon}.items():
        (OUT / file).write_text(content, encoding="utf-8")
    rasterise(icon, mark(f'<rect width="64" height="64" fill="{INK}"/>'))


if __name__ == "__main__":
    main()
