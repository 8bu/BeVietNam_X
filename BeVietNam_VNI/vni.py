"""The reference for VNI conversion: what a text must look like in the font.

Written from SPEC.md, independently of the font rules.
"""

from shared.reference import RUN, compose, interleave

TONES = "12345"
MODIFIED = {  # key -> letter -> result
    "6": {"a": "â", "e": "ê", "o": "ô"},
    "7": {"o": "ơ", "u": "ư"},
    "8": {"a": "ă"},
    "9": {"d": "đ"},
}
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

    marked = {i: (letter, number in escaped) for i, (letter, number) in changed.items()}
    mark = None if tone is None else keys[tone][0]
    out = compose(typed, marked, mark, tone in escaped)
    return None if out is None else interleave(out, literal)


def vni(word: str) -> str:
    """The text that `word` must render as. Accepts any string."""
    return RUN.sub(lambda match: _parse(match[0]) or match[0], word)
