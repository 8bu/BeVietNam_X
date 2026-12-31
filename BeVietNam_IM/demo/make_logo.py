"""Draw the logo set of the demo page, as paths, from the vendored Be Vietnam Pro.

The idea: the keys "a" and "6" become the letter "â". The key "6" and the mark it
turns into share the accent colour. Run `uv run python demo/make_logo.py`.
"""

from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
BASE = HERE.parent / "vendor" / "BeVietnamPro-Regular.ttf"
OUT = HERE / "logo"
INK, MUTED, LINE, ACCENT = "#18181b", "#71717a", "#d4d4d8", "#ea580c"

font = TTFont(BASE)
glyphs, cmap = font.getGlyphSet(), font.getBestCmap()


def contours(char: str) -> list[list]:
    pen = RecordingPen()
    glyphs[cmap[ord(char)]].draw(pen)
    found, contour = [], []
    for operation in pen.value:
        contour.append(operation)
        if operation[0] in ("closePath", "endPath"):
            found.append(contour)
            contour = []
    return found


def bounds(parts: list[list]) -> tuple[float, float, float, float]:
    pen = BoundsPen(None)
    for contour in parts:
        replay(contour, pen)
    return pen.bounds


def replay(contour: list, pen) -> None:
    for name, args in contour:
        getattr(pen, name)(*args)


def path(parts: list[list], scale: float, x: float, baseline: float) -> str:
    """Path data of some contours, with the font origin at (x, baseline)."""
    pen = SVGPathPen(None, ntos=lambda n: f"{round(n, 2):g}")
    flipped = TransformPen(pen, (scale, 0, 0, -scale, x, baseline))
    for contour in parts:
        replay(contour, flipped)
    return pen.getCommands()


def centred(parts: list[list], scale: float, cx: float, cy: float) -> tuple[float, float]:
    x0, y0, x1, y1 = bounds(parts)
    return cx - scale * (x0 + x1) / 2, cy + scale * (y0 + y1) / 2


def tile(x: float, ink: str = INK, mark: str = ACCENT) -> str:
    """The symbol, 64 units square: "â" with its circumflex picked out."""
    parts = contours("â")
    hat = max(parts, key=lambda c: bounds([c])[1])
    letter = [c for c in parts if c is not hat]
    scale = 0.058
    origin = centred(parts, scale, x + 32, 32)
    # A stroke in the fill colour thickens the Regular weight for small sizes.
    return (
        f'<rect x="{x:g}" width="64" height="64" rx="14" fill="{ink}"/>'
        f'<path d="{path(letter, scale, *origin)}" fill="#fff" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/>'
        f'<path d="{path([hat], scale, *origin)}" fill="{mark}" stroke="{mark}" stroke-width="2.4" stroke-linejoin="round"/>'
    )


def key(x: float, char: str, colour: str) -> str:
    """A keycap, 48 units wide, with what is typed on it."""
    parts = contours(char)
    scale = 0.044
    return (
        f'<rect x="{x + 1.5:g}" y="9.5" width="45" height="45" rx="9" fill="#fff" stroke="{LINE}" stroke-width="3"/>'
        f'<path d="{path(parts, scale, *centred(parts, scale, x + 24, 32))}" fill="{colour}"/>'
    )


def text(words: list[tuple[str, str]], x: float, scale: float, baseline: float) -> tuple[str, float]:
    """Shaped text in one colour per word; returns the paths and where they end."""
    shaper = hb.Font(hb.Face(hb.Blob.from_file_path(str(BASE))))
    buffer = hb.Buffer()
    buffer.add_str("".join(word for word, _ in words))
    buffer.guess_segment_properties()
    hb.shape(shaper, buffer, {"liga": False})
    colours = [colour for word, colour in words for _ in word]
    paths: dict[str, str] = {}
    order = font.getGlyphOrder()
    for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
        pen = SVGPathPen(glyphs, ntos=lambda n: f"{round(n, 2):g}")
        glyphs[order[info.codepoint]].draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        colour = colours[info.cluster]
        paths[colour] = paths.get(colour, "") + pen.getCommands()
        x += position.x_advance * scale
    return "".join(f'<path d="{d}" fill="{colour}"/>' for colour, d in paths.items() if d), x


def svg(width: float, label: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} 64" role="img" aria-label="{label}">'
        f"<title>{label}</title>{body}</svg>\n"
    )


def main() -> None:
    OUT.mkdir(exist_ok=True)
    arrow = f'<path d="M106 32h16m-7-7 7 7-7 7" fill="none" stroke="{MUTED}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
    idea = key(0, "a", INK) + key(52, "6", ACCENT) + arrow + tile(128)
    name, end = text([("BeVietNam ", INK), ("VNI", MUTED)], 208, 0.036, 45)
    words, width = text([("BeVietNam ", INK), ("VNI", MUTED)], 0, 0.036, 45)
    for file, markup in {
        "mark.svg": svg(64, "BeVietNam VNI", tile(0)),
        "mark-mono.svg": svg(64, "BeVietNam VNI", tile(0, "#000", "#fff")),
        "wordmark.svg": svg(round(width + 1), "BeVietNam VNI", words),
        "logo.svg": svg(round(end + 1), "BeVietNam VNI: the keys a and 6 become â", idea + name),
    }.items():
        (OUT / file).write_text(markup)


if __name__ == "__main__":
    main()
