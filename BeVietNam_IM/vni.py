"""The reference for VNI conversion: what a text must look like in the font.

Written from SPEC.md. It shares only the syllable inventory with the font builder.
"""

import re
import unicodedata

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
# A run is bounded by any character that is not a letter or a key digit.
_RUN = re.compile(r"(?:[0-9]|[^\W\d_])+")
_ESCAPE = re.compile(r"([1-9])\1(?=[0-9]*$)")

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


def _parse(run: str, escaped: bool = False) -> str | None:
    """The syllable that the whole run spells, or None.

    With `escaped`, the last key of the run must be valid but has no effect.
    """
    typed, keys = [], []
    for c in run:
        if c in "0123456789":
            keys.append((c, len(typed)))
        else:
            typed.append(c)
    letters = "".join(typed).lower()
    if not keys or not letters.isascii():
        return None

    tone, tone_number, cancelled = None, None, False
    first_vowel = next((i for i, c in enumerate(letters) if c in "aeiouy"), None)
    for number, (key, position) in enumerate(keys):
        if key in TONES:
            if tone or first_vowel is None or position <= first_vowel:
                return None
            tone, tone_number = key, number
        elif key == "0":
            if not tone or cancelled:
                return None
            cancelled = True
    changed = _modify(letters, keys)
    if changed is None:
        return None

    seen = "".join(changed[i][0] if i in changed else c for i, c in enumerate(letters))
    for onset, rime in _BY_PLAIN.get(letters, ()):
        word = onset + rime
        accepted = {word}
        if "ươ" in rime:  # u7o + coda
            accepted.add(word.replace("ươ", "ưo"))
        if rime == "uơ":  # uo7 with no coda
            accepted.add(onset + "ươ")
        if seen not in accepted:
            continue
        if tone in ("2", "3", "4") and not cancelled and rime.endswith(STOPS):
            return None
        out = list(word)
        if escaped:
            for i, (_, number) in changed.items():
                if number == len(keys) - 1:
                    out[i] = letters[i]
        if tone and not cancelled and not (escaped and tone_number == len(keys) - 1):
            i = len(onset) + tone_index(rime)
            out[i] = unicodedata.normalize("NFC", out[i] + TONES[tone])
        return "".join(c.upper() if t.isupper() else c for c, t in zip(out, typed))
    return None


def _convert(match: re.Match[str]) -> str:
    run = match[0]
    pair = _ESCAPE.search(run)
    if pair:
        # A doubled key: the first one hides, the second one shows.
        head = _parse(run[: pair.start() + 1], escaped=True)
        return run if head is None else head + run[pair.start() + 1 :]
    return _parse(run) or run


def vni(word: str) -> str:
    """The text that `word` must render as. Accepts any string."""
    return _RUN.sub(_convert, word)
