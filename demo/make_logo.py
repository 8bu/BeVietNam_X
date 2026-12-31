"""Draw the logo of the demo page, as paths, from Be Vietnam Pro Regular and Bold.

Four yellow and black treatments of "BeVietNam X", each with its favicon mark, side by side in
logo/logo.html. The one named by CHOSEN is the logo of the page: wordmark.svg, mark.svg and its PNGs.
Run `uv run python demo/make_logo.py`.
"""

from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
BOLD = TTFont(HERE / "vendor" / "logo-font" / "BeVietnamPro-Bold.ttf")
REGULAR = TTFont(HERE.parent / "shared" / "vendor" / "BeVietnamPro-Regular.ttf")
OUT = HERE / "logo"
NAME = "BeVietNam X"
CHOSEN = "D"
INK = "#17140d"  # a warm black
PAPER = "#fffcf2"  # white on the black
YELLOW = "#ffc72c"  # on black, and as a ground: warm, no green in it
GOLD = "#dc9a00"  # on white, where the yellow is too pale
SCALE = 0.04  # of the wordmarks: the capitals are about 29 units high


def number(n: float) -> str:
    return f"{round(n, 2):g}"


def draw(pen, font: TTFont, text: str, scale: float, x: float, baseline: float) -> float:
    """Draw the text into the pen from (x, baseline), and return where it ends."""
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    for char in text:
        glyph = glyphs[cmap[ord(char)]]
        glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        x += glyph.width * scale
    return x


def path(font: TTFont, text: str, fill: str, x: float = 0, scale: float = SCALE, baseline: float = 0):
    """The text as a path, and where it ends."""
    pen = SVGPathPen(font.getGlyphSet(), ntos=number)
    end = draw(pen, font, text, scale, x, baseline)
    return f'<path d="{pen.getCommands()}" fill="{fill}"/>', end


def ink(font: TTFont, char: str) -> tuple[float, float, float, float]:
    """The bounds of the glyph's outline, in font units."""
    glyphs = font.getGlyphSet()
    pen = BoundsPen(glyphs)
    glyphs[font.getBestCmap()[ord(char)]].draw(pen)
    return pen.bounds


def polygon(fill: str, *points: tuple[float, float]) -> str:
    return f'<path d="M{"L".join(f"{number(x)} {number(y)}" for x, y in points)}Z" fill="{fill}"/>'


def drawn_x(x: float, width: float, top: float, stem: float, falling: str, rising: str, rise: float) -> str:
    """An X of two straight strokes on the baseline 0. The rising stroke goes on past the capitals
    by `rise`, as the stroke of a sắc does."""
    slope = (width - stem) / -top  # sideways per unit up
    over = slope * rise
    return polygon(falling, (x, top), (x + stem, top), (x + width, 0), (x + width - stem, 0)) + polygon(
        rising, (x, 0), (x + stem, 0), (x + width + over, top - rise), (x + width - stem + over, top - rise))


def sac(centre: float, bottom: float, scale: float, fill: str) -> str:
    """The acute accent of the font, centred on `centre` with its foot at `bottom`."""
    x0, y0, x1, _ = ink(BOLD, "´")
    return path(BOLD, "´", fill, centre - scale * (x0 + x1) / 2, scale, bottom + scale * y0)[0]


def svg(box: tuple[float, float, float, float], body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(map(number, box))}" role="img" aria-label="{NAME}">'
        f"<title>{NAME}</title>{body}</svg>\n"
    )


CAP = ink(BOLD, "X")[3] * SCALE


def plate() -> str:
    """A: the whole name on black, the X yellow."""
    name, end = path(BOLD, "BeVietNam", PAPER)
    x, x_end = path(BOLD, "X", YELLOW, end + 8)
    width = x_end + 24
    return svg((-12, -CAP - 12, width, CAP + 24),
               f'<rect x="-12" y="{number(-CAP - 12)}" width="{number(width)}" height="{number(CAP + 24)}" rx="9" fill="{INK}"/>{name}{x}')


def black() -> str:
    """B: black type only; the yellow is the ground of the header."""
    name, end = path(BOLD, "BeVietNam", INK)
    x, x_end = path(BOLD, "X", INK, end + 8)
    return svg((0, -CAP - 2, x_end, CAP + 3), name + x)


def two_weights() -> str:
    """C: the name in Regular, a heavy X drawn with a gold rising stroke."""
    name, end = path(REGULAR, "BeVietNam", INK)
    left = end + 8
    body = name + drawn_x(left, 27, -CAP, 8.2, INK, GOLD, 7)
    return svg((0, -CAP - 8, left + 27 + 5, CAP + 9), body)


def accent() -> str:
    """D: black Bold, and one gold accent: a sắc on the X."""
    name, end = path(BOLD, "BeVietNam", INK)
    x, x_end = path(BOLD, "X", INK, end + 8)
    x0, _, x1, _ = ink(BOLD, "X")
    top = -CAP - 3
    mark = sac(end + 8 + SCALE * (x0 + x1) / 2 + 1, top, 0.062, GOLD)
    _, y0, _, y1 = ink(BOLD, "´")
    head = top - 0.062 * (y1 - y0) - 1
    return svg((0, head, x_end, 1 - head), name + x + mark)


def tile(ground: str, body: str) -> str:
    """A favicon mark, 64 units square."""
    return svg((0, 0, 64, 64), f'<rect width="64" height="64" rx="12" fill="{ground}"/>{body}')


def centred_x(fill: str, scale: float, centre_y: float = 32) -> str:
    x0, y0, x1, y1 = ink(BOLD, "X")
    return path(BOLD, "X", fill, 32 - scale * (x0 + x1) / 2, scale, centre_y + scale * (y0 + y1) / 2)[0]


def accent_tile() -> str:
    # The X and its accent together are centred, and both are heavy enough for 16px.
    return tile(INK, centred_x(PAPER, 0.052, 39) + sac(34, 19, 0.085, YELLOW))


def two_weights_tile() -> str:
    x = drawn_x(14, 34, -38, 11, PAPER, YELLOW, 6)
    return tile(INK, f'<g transform="translate(0 53)">{x}</g>')


VARIANTS = {
    "A": ("Black plate, yellow X", plate(), tile(INK, centred_x(YELLOW, 0.06)), 34, ""),
    "B": ("Black type on a yellow ground", black(), tile(YELLOW, centred_x(INK, 0.06)), 20, "yellow"),
    "C": ("Two weights, drawn X", two_weights(), two_weights_tile(), 25, ""),
    "D": ("Black with a gold sắc", accent(), accent_tile(), 30, ""),
}

SHEET = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BeVietNam X: logo variants</title>
<style>
@font-face { font-family: "Be Vietnam Pro Plain"; src: url(BeVietnamPro-Regular.ttf) format("truetype"); }
body { margin: 0; padding: 24px 0; background: #e9e7e2; color: __INK__; font: 14px/1.4 system-ui, sans-serif; }
main { display: flex; flex-wrap: wrap; justify-content: center; gap: 24px; }
section { width: 390px; }
h2 { margin: 0 0 8px; padding: 0 16px; font-size: 14px; }
.screen { background: #fff; padding-bottom: 16px; }
header { display: flex; align-items: center; gap: 6px; padding: 16px; }
.brand { margin-right: auto; }
.brand svg { display: block; }
.brand p { margin: 4px 0 0; color: #66625a; font: 11px/1.3 "Be Vietnam Pro Plain", sans-serif; letter-spacing: .02em; }
.yellow header { background: __YELLOW__; }
.yellow .brand p { color: __INK__; }
.yellow .button { border-color: rgb(23 20 13 / .28); }
.button { display: grid; place-items: center; height: 30px; min-width: 30px; padding: 0 8px; border: 1px solid #e4e4e7;
  border-radius: 8px; font-size: 12px; }
.button svg { width: 16px; height: 16px; fill: currentColor; }
.plain { border: 0; padding: 0; }
.box { margin: 0 16px; padding: 12px 16px; border: 1px solid #e4e4e7; border-radius: 16px;
  font: 32px/1.5 "Be Vietnam Pro Plain", sans-serif; }
.marks { display: flex; align-items: flex-end; gap: 16px; padding: 12px 16px; }
.marks svg { display: block; }
</style>
<main>
__CARDS__</main>
</html>
"""
GITHUB = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0a8 8 0 0 0-2.53 15.59c.4.07.55-.17.55-.38v-1.49'
          'c-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 '
          '1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 '
          '0 0 .67-.21 2.2.82a7.4 7.4 0 0 1 4 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 '
          '3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48v2.2c0 .21.15.46.55.38A8 8 0 0 0 8 0z"/></svg>')


def sized(markup: str, height: int) -> str:
    return markup.replace("<svg ", f'<svg height="{height}" ', 1)


def sheet() -> str:
    cards = "".join(
        f'<section><h2>{letter}. {title}{" (on the page)" if letter == CHOSEN else ""}</h2><div class="screen {ground}">'
        f'<header><div class="brand">{sized(wordmark, height)}<p>Vietnamese font experiments</p></div>'
        f'<span class="button">{GITHUB}</span><span class="button plain">by 8bu.dev</span></header>'
        f'<div class="box">Xin chào tạm biệt</div>'
        f'<div class="marks">{"".join(sized(mark, size) for size in (64, 32, 16))}</div></div></section>\n'
        for letter, (title, wordmark, mark, height, ground) in VARIANTS.items())
    return SHEET.replace("__INK__", INK).replace("__YELLOW__", YELLOW).replace("__CARDS__", cards)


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
    _, wordmark, mark, _, _ = VARIANTS[CHOSEN]
    for file, content in {"wordmark.svg": wordmark, "mark.svg": mark, "logo.html": sheet()}.items():
        (OUT / file).write_text(content, encoding="utf-8")
    rasterise(mark)


if __name__ == "__main__":
    main()
