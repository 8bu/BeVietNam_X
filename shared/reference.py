"""What the two reference functions share: runs, syllables and how a match renders.

A reference finds the keys of a run by its own rules, then hands the result to `compose`.
It shares only the syllable inventory with the font builder.
"""

import re
import unicodedata
from pathlib import Path

from fontTools.ttLib import TTFont

from shared.syllables import SYLLABLES

TONE_MARKS = {"1": "\u0301", "2": "\u0300", "3": "\u0309", "4": "\u0303", "5": "\u0323"}
STOPS = ("c", "ch", "k", "p", "t")
_PLAIN = str.maketrans("ăâđêôơư", "aadeoou")
# A run is bounded by any character that is not a digit, or a letter or combining mark of
# the base font. The font cannot tell apart the characters it has no glyph for.
_LETTERS = "".join(
    chr(code)
    for code in TTFont(Path(__file__).parent / "vendor" / "BeVietnamPro-Regular.ttf").getBestCmap()
    if unicodedata.category(chr(code))[0] in "LM"
)
RUN = re.compile(f"[0-9{re.escape(_LETTERS)}]+")

# Plain spelling -> syllables. A lone "đ" has no rime.
_BY_PLAIN: dict[str, list[tuple[str, str]]] = {"d": [("đ", "")]}
for _onset, _rime in SYLLABLES:
    _BY_PLAIN.setdefault((_onset + _rime).translate(_PLAIN), []).append((_onset, _rime))


def tone_index(rime: str) -> int:
    """Index in the rime of the letter that carries the tone (traditional placement)."""
    vowels = len(rime.rstrip("cghkmnpt"))
    marked = [i for i, c in enumerate(rime) if c in "ăâêôơư"]
    if marked:
        return marked[-1]
    if vowels < len(rime):  # closed syllable
        return vowels - 1
    return 1 if vowels == 3 else 0


def compose(
    typed: list[str],
    changed: dict[int, tuple[str, bool]],
    tone: str | None,
    tone_escaped: bool,
    horned: set[int] = frozenset(),
) -> list[str] | None:
    """The rendered letters if the run spells a syllable, or None.

    typed: the letters as typed. changed: index -> (marked letter, its key is escaped).
    tone: "1".."5". horned: letters that are a key standing for "ư"; they are not a "u".
    """
    letters = ["u" if i in horned else c.lower() for i, c in enumerate(typed)]
    seen = "".join(changed[i][0] if i in changed else c for i, c in enumerate(letters))
    for onset, rime in _BY_PLAIN.get("".join(letters), ()):
        word = onset + rime
        accepted = {word}
        if "ươ" in rime:  # the key of "ư" may come before the "o"
            accepted.add(word.replace("ươ", "ưo"))
        if rime == "uơ" and len(onset) not in horned:  # also typed as "ươ" or "ưo"
            accepted |= {onset + "ươ", onset + "ưo"}
        if seen not in accepted:
            continue
        if tone in ("2", "3", "4") and rime.endswith(STOPS) and not tone_escaped:
            return None
        out = list(word)
        for i, (_, escaped) in changed.items():
            if escaped:
                out[i] = letters[i]
                if seen[i : i + 2] == "ưo":  # the "o" had its horn from the same key
                    out[i + 1] = letters[i + 1]
        if tone and not tone_escaped:
            i = len(onset) + tone_index(rime)
            out[i] = unicodedata.normalize("NFC", out[i] + TONE_MARKS[tone])
        return [c.upper() if t.isupper() else c for c, t in zip(out, typed)]
    return None


def interleave(out: list[str], literal: dict[int, str]) -> str:
    """Put the literal keys back: they are placed by the number of letters before them."""
    return "".join(literal.get(i, "") + c for i, c in enumerate(out)) + literal.get(len(out), "")
