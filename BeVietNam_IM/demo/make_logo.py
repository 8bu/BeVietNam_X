"""Draw the logo of the demo page, as paths, from the vendored Be Vietnam Pro.

A plain wordmark for the header and the letter "â" on a square for the favicon.
Run `uv run python demo/make_logo.py`.
"""

from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
BASE = HERE.parent / "vendor" / "BeVietnamPro-Regular.ttf"
OUT = HERE / "logo"
INK = "#18181b"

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
    return svg(round(end + 1), 42, "BeVietNam", f'<path d="{name}" fill="{INK}"/>')


def mark() -> str:
    """64 units square. The stroke thickens the Regular weight so that it reads at 16px."""
    bounds = BoundsPen(glyphs)
    glyph = glyphs[cmap[ord("â")]]
    glyph.draw(bounds)
    x0, y0, x1, y1 = bounds.bounds
    scale = 0.063
    letter, _ = path("â", scale, 32 - scale * (x0 + x1) / 2, 32 + scale * (y0 + y1) / 2)
    return svg(
        64, 64, "BeVietNam",
        f'<rect width="64" height="64" rx="12" fill="{INK}"/>'
        f'<path d="{letter}" fill="#fff" stroke="#fff" stroke-width="2" stroke-linejoin="round"/>',
    )


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for file, markup in {"wordmark.svg": wordmark(), "mark.svg": mark()}.items():
        (OUT / file).write_text(markup)


if __name__ == "__main__":
    main()
