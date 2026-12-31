"""The reference for VNI conversion: what a text must look like in the font.

Written from SPEC.md. It shares only the syllable inventory with the font builder.
"""

import re
import unicodedata
from pathlib import Path

from fontTools.ttLib import TTFont

from syllables import SYLLABLES

TONES = {"1": "\u0301", "2": "\u0300", "3": "\u0309", "4": "\u0303", "5": "\u0323"}
STOPS = ("c", "ch", "k", "p", "t")
MODIFIED = {  # key -> letter -> result
    "6": {"a": "â", "e": "ê", "o": "ô"},
    "7": {"o": "ơ", "u": "ư"},
    "8": {"a": "ă"},
    "9": {"d": "đ"},
}
_PLAIN = str.maketrans("ăâđêôơư", "aadeoou")
# A run is bounded by any character that is not a key digit, or a letter or combining
# mark of the base font. The font cannot tell apart the characters it has no glyph for.
_LETTERS = "".join(
    chr(code)
    for code in TTFont(Path(__file__).parent / "vendor" / "BeVietnamPro-Regular.ttf").getBestCmap()
    if unicodedata.category(chr(code))[0] in "LM"
)
_RUN = re.compile(f"[0-9{re.escape(_LETTERS)}]+")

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


def _modify(letters: str, keys: list[tuple[str, int]]) -> dict[int, tuple[str, int]] | None:
    """Apply each modifier key to the letters before it: index -> (letter, key number)."""
    changed: dict[int, tuple[str, int]] = {}
    for number, (key, position) in enumerate(keys):
        if key not in MODIFIED:
            continue
        used = False
        for i in range(position):
            letter = letters[i]
            if i in changed or letter not in MODIFIED[key]:
                continue
            if key == "7" and letter == "u" and i and letters[i - 1] in "quo":
                continue
            changed[i] = (MODIFIED[key][letter], number)
            used = True
        if not used:
            return None
    return changed


def _scan(run: str) -> tuple[list[str], list[tuple[str, int]], set[int], dict[int, str]]:
    """Split a run into letters, keys, the numbers of the escaped keys and the literal digits.

    A doubled key is an escape: the first one is a key without effect, the second one
    and the digits right after it are literal. Keys and literal digits are placed by
    the number of letters before them.
    """
    typed, keys, escaped, literal = [], [], set(), {}
    previous = None  # the digit just before
    for c in run:
        if c not in "0123456789":
            typed.append(c)
            previous = None
            continue
        if len(typed) in literal:
            literal[len(typed)] += c
        elif c == previous and c != "0":
            escaped.add(len(keys) - 1)
            literal[len(typed)] = c
        else:
            keys.append((c, len(typed)))
        previous = c
    return typed, keys, escaped, literal


def _parse(run: str) -> str | None:
    """What the run renders as if it spells a syllable, or None."""
    typed, keys, escaped, literal = _scan(run)
    letters = "".join(typed).lower()
    if not keys or not letters.isascii():
        return None

    tone = None  # number of the tone key in force
    first_vowel = next((i for i, c in enumerate(letters) if c in "aeiouy"), None)
    for number, (key, position) in enumerate(keys):
        if key in TONES:
            if tone is not None or first_vowel is None or position <= first_vowel:
                return None
            tone = number
        elif key == "0":
            if tone is None or tone in escaped:
                return None
            tone = None
    changed = _modify(letters, keys)
    if changed is None:
        return None

    seen = "".join(changed[i][0] if i in changed else c for i, c in enumerate(letters))
    mark = None if tone is None else keys[tone][0]
    for onset, rime in _BY_PLAIN.get(letters, ()):
        word = onset + rime
        accepted = {word}
        if "ươ" in rime:  # u7o + coda
            accepted.add(word.replace("ươ", "ưo"))
        if rime == "uơ":  # uo7 or u7o with no coda
            accepted |= {onset + "ươ", onset + "ưo"}
        if seen not in accepted:
            continue
        if mark in ("2", "3", "4") and rime.endswith(STOPS):
            return None
        out = list(word)
        for i, (_, number) in changed.items():
            if number in escaped:
                out[i] = letters[i]
                if seen[i : i + 2] == "ưo":  # the "o" had its horn from the same key
                    out[i + 1] = letters[i + 1]
        if mark and tone not in escaped:
            i = len(onset) + tone_index(rime)
            out[i] = unicodedata.normalize("NFC", out[i] + TONES[mark])
        out = [c.upper() if t.isupper() else c for c, t in zip(out, typed)]
        return "".join(literal.get(i, "") + c for i, c in enumerate(out)) + literal.get(len(out), "")
    return None


def vni(word: str) -> str:
    """The text that `word` must render as. Accepts any string."""
    return _RUN.sub(lambda match: _parse(match[0]) or match[0], word)
