"""Test tools that both packages use: HarfBuzz shaping and what it takes to cover a font."""

import itertools
import unicodedata

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ENGINES = ["chromium", "webkit", "firefox"]
STOPS = ("c", "ch", "k", "p", "t")
PLAIN = str.maketrans("ăâđêôơư", "aadeoou")
TONE_MARKS = "\u0300\u0301\u0303\u0309\u0323"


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


def toneless(text):
    return unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", text) if c not in TONE_MARKS))


def placements(plain, keys):
    """Every placement and order of `keys` in `plain`.

    keys: [(key, first position, last position or None for the end)]
    """
    spots = [range(first, (last or len(plain)) + 1) for _, first, last in keys]
    for positions in itertools.product(*spots):
        at = [[] for _ in range(len(plain) + 1)]
        for (key, *_), position in zip(keys, positions):
            at[position].append(key)
        orders = [sorted(set(itertools.permutations(here))) for here in at]
        for chosen in itertools.product(*orders):
            yield "".join(
                "".join(chosen[i]) + (plain[i] if i < len(plain) else "") for i in range(len(plain) + 1)
            )


def shape_all(shaper, words, batch=100):
    for start in range(0, len(words), batch):
        chunk = words[start : start + batch]
        shaped = shaper.text(" ".join(chunk)).split(" ")
        assert len(shaped) == len(chunk)
        yield from zip(chunk, shaped)


def assert_covers(shaper, reference, words, typings):
    """Every typing of every word, in every case, renders as the reference says."""
    inputs = {}
    for word in words:
        for typed in typings(word):
            for cased, result in ((typed, word), (typed.capitalize(), word.capitalize()), (typed.upper(), word.upper())):
                inputs[cased] = result
    wrong = []
    for typed, shaped in shape_all(shaper, list(inputs)):
        expected = reference(typed)
        assert toneless(expected) == inputs[typed], typed
        if shaped != expected:
            wrong.append((typed, shaped, expected))
    assert not wrong, f"{len(wrong)} of {len(inputs)}: {wrong[:10]}"


def assert_agrees(shaper, reference, words):
    wrong = [(t, s, reference(t)) for t, s in shape_all(shaper, words) if s != reference(t)]
    assert not wrong, f"{len(wrong)}: {wrong[:10]}"
