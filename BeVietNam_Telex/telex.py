"""The reference for Telex conversion: what a text must look like in the font.

Written from SPEC.md, independently of the font rules. One limit of the font is not
mirrored here: it looks at most 10 glyphs (`GAP`) between two related glyphs, so for longer
runs `telex` gives the converted text and the font may not.
"""

from shared.reference import RUN, compose, interleave

TONES = {"s": "1", "f": "2", "r": "3", "x": "4", "j": "5"}
TONE_LETTERS = "sfrxjz"
VOWELS = "aeiouyw"


def _is_coda_of_oo(rest: str) -> bool:
    """Does "c" or "ng" follow, maybe after tone letters and "d"?"""
    letters = TONE_LETTERS + TONE_LETTERS.upper() + "dD"
    after = rest.lstrip(letters)
    if after[:1].lower() == "n":
        return after[1:].lstrip(letters)[:1].lower() == "g"
    return after[:1].lower() == "c"


def _classify(run: str) -> list[list[str]]:
    """[kind, character] for each character: "letter", "key" or "esc" (a literal key)."""
    tokens: list[list[str]] = []
    for i, char in enumerate(run):
        c = char.lower()
        kind, last = tokens[-1] if tokens else ("", "")
        last = last.lower()
        # "ooo", maybe with tone letters between the second and the third.
        before = tokens[:-1]
        while before and before[-1][0] == "key" and before[-1][1].lower() in TONE_LETTERS:
            before.pop()
        after_oo = (
            c in TONE_LETTERS
            and (kind, last) == ("esc", "o")
            and bool(before)
            and (before[-1][0], before[-1][1].lower()) == ("key", "o")
            and _is_coda_of_oo(run[i + 1 :])
        )
        # The last "d" so far, in a run that starts with "d".
        d = next((n for n in range(i - 1, -1, -1) if run[n] in "dD"), None) if run[0] in "dD" else None
        if after_oo:
            new = "key"
        elif kind == "esc" and c in TONE_LETTERS + "w" or kind in ("esc", "key") and c == last:
            new = "esc"
        elif c in TONE_LETTERS:
            new = "key" if any(t.lower() in VOWELS for _, t in tokens) else "letter"
        elif c in "aeo":  # the second is the key, the third its escape
            same = next((k for k, t in reversed(tokens) if t.lower() == c), None)
            letters = [t.lower() for k, t in tokens if k == "letter"]
            glide = c == "o" and letters[-2:] in (["o", "a"], ["o", "e"])  # "oao", "oeo"
            new = "esc" if same == "key" else "key" if same == "letter" and not glide else "letter"
        elif c == "d" and d is not None:  # the second is the key, the third its escape
            new = "key" if d == 0 else "esc" if tokens[d][0] == "key" else "letter"
        else:
            new = "key" if c == "w" else "letter"
        tokens.append([new, char])
    return tokens


def _double_o(tokens: list[list[str]]) -> bool:
    """In "ooo" + coda the second "o" is consumed and the third is a letter.

    Tone keys may stand between the second and the third.
    """
    found = False
    for i, (kind, char) in enumerate(tokens):
        if kind not in ("letter", "esc") or char.lower() != "o":
            continue
        second = i - 1
        while second >= 0 and tokens[second][0] == "key" and tokens[second][1].lower() in TONE_LETTERS:
            second -= 1
        if second < 0 or tokens[second][0] != "key" or tokens[second][1].lower() != "o":
            continue
        if _is_coda_of_oo("".join(c for _, c in tokens[i + 1 :])):
            tokens[second][0] = "used"
            tokens[i][0] = "letter"
            found = True
    return found


def _w_targets(slots: list[str | None], changed: dict[int, tuple[str, int]], position: int) -> dict[int, str]:
    """The vowels that a "w" at slot `position` marks, by slot."""
    places = [i for i, c in enumerate(slots) if c is not None]
    plain = [slots[i].lower() for i in places]
    targets = {}
    for i, place in enumerate(places):
        if place >= position:
            break
        before = plain[i - 1] if i else ""
        if place in changed:
            continue
        if plain[i] == "a":
            after_u = before == "u" and not (i > 1 and plain[i - 2] == "q")  # "ưa", but "quă"
            if not after_u:
                targets[place] = "ă"
        elif plain[i] == "o" and plain[i + 1 : i + 2] != ["a"]:
            targets[place] = "ơ"
        elif plain[i] == "u" and before not in ("q", "u", "o"):
            targets[place] = "ư"
    return targets


def _parse(run: str) -> str:
    """What the run renders as."""
    if not (run.isascii() and run.isalpha()):  # a digit, a Vietnamese letter or a mark
        return run
    tokens = _classify(run)
    consumed = _double_o(tokens)

    # A slot is a letter, or None: the place of a "w", which may turn out to be one.
    slots: list[str | None] = []
    keys: list[tuple[str, int]] = []  # (character, number of slots before it)
    escaped: set[int] = set()  # numbers of keys
    literal: dict[int, str] = {}  # by number of slots before
    previous = ""
    for kind, char in tokens:
        if kind == "letter":
            slots.append(char)
        elif kind == "key":
            keys.append((char, len(slots)))
            if char.lower() == "w":
                slots.append(None)
        elif kind == "esc":
            if char.lower() in "aeod":  # its key may be far back
                escaped.add(max(n for n, (k, _) in enumerate(keys) if k.lower() == char.lower()))
            elif previous == "key":
                escaped.add(len(keys) - 1)
            literal[len(slots)] = literal.get(len(slots), "") + char
        previous = kind

    # "aa ee oo" and "d", then each "w".
    changed: dict[int, tuple[str, int]] = {}
    for number, (char, position) in enumerate(keys):
        c = char.lower()
        if c in "aeod":
            # "d" marks the first letter, a vowel the same vowel before it.
            slot = 0 if c == "d" else max(i for i in range(position) if (slots[i] or "").lower() == c)
            changed[slot] = ({"a": "â", "e": "ê", "o": "ô", "d": "đ"}[c], number)
    lone = []
    for number, (char, position) in enumerate(keys):
        if char.lower() == "w":
            targets = _w_targets(slots, changed, position)
            changed |= {i: (letter, number) for i, letter in targets.items()}
            if not targets:
                lone.append(number)

    plain_ww = _plain_ww(run, tokens, keys, lone, escaped)
    if plain_ww is not None:
        return plain_ww
    if any(number in escaped for number in lone):
        return run

    tone, tone_escaped = None, False
    for number, (char, _) in enumerate(keys):
        c = char.lower()
        if c in TONES:
            if tone is not None:
                return run
            tone, tone_escaped = TONES[c], number in escaped
        elif c == "z" and number not in escaped:
            if tone is None or tone_escaped:
                return run
            tone = None

    # A lone "w" is the letter "ư"; the other places of a "w" hold nothing.
    horned_slots = set()
    for number in lone:
        char, position = keys[number]
        slots[position] = char
        changed[position] = ("ư", number)
        horned_slots.add(position)
    places = [i for i, c in enumerate(slots) if c is not None]
    letters = [slots[i] for i in places]
    horned = {i for i, place in enumerate(places) if place in horned_slots}
    marked = {
        i: (changed[place][0], place not in horned_slots and changed[place][1] in escaped)
        for i, place in enumerate(places)
        if place in changed
    }
    moved: dict[int, str] = {}
    for position, chars in sorted(literal.items()):
        i = sum(place < position for place in places)
        moved[i] = moved.get(i, "") + chars

    if not (keys or consumed):
        return run
    out = compose(letters, marked, tone, tone_escaped, horned)
    return run if out is None else interleave(out, moved)


def _plain_ww(run, tokens, keys, lone, escaped) -> str | None:
    """"ww" with nothing to fold is an ordinary "w"; the run then stays as typed."""
    presses = [i for i, (kind, _) in enumerate(tokens) if kind == "key"]
    drop = set()
    for number in lone:
        if number not in escaped:
            continue
        i = presses[number]
        if [(k, c.lower()) for k, c in tokens[i + 2 : i + 3]] != [("esc", "w")]:  # not "www"
            drop.add(i)
    return "".join(c for i, c in enumerate(run) if i not in drop) if drop else None


def telex(word: str) -> str:
    """The text that `word` must render as. Accepts any string."""
    return RUN.sub(lambda match: _parse(match[0]), word)
