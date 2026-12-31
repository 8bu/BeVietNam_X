import random
import re

import pytest

from BeVietNam_Telex.telex import telex
from BeVietNam_Telex.tests.cases import CONVERTED, ENGLISH, ESCAPED, LITERAL
from shared.font_tests import (  # noqa: F401
    test_converted_text_is_spaced_like_typed_unicode,
    test_converts_whatever_the_css_features,
    test_keeps_upstream_shaping_and_kerning,
    test_names,
    test_word_boundaries,
)
from shared.syllables import ONSETS, SYLLABLES
from shared.testing import PLAIN, STOPS, assert_agrees, assert_covers, placements

TONES = {"s": "1", "f": "2", "r": "3", "x": "4", "j": "5"}


@pytest.mark.parametrize("typed,rendered", CONVERTED + ESCAPED)
def test_converts(shaper, typed, rendered):
    assert shaper.text(typed) == rendered


@pytest.mark.parametrize("text", LITERAL)
def test_leaves_literal(shaper, text):
    assert shaper.text(text) == text


def test_english_words(shaper):
    assert {word: shaper.text(word) for word in ENGLISH} == ENGLISH


def modifier_choices(word):
    """Each way to type the letters of a toneless word: [(letters, [(key, first, last or None)])]."""
    plain = word.translate(PLAIN)
    doubled = [(plain[i], i + 1, None) for i, c in enumerate(word) if c in "âêô"]
    if word.startswith("đ"):  # the second "d" may stand anywhere later
        doubled.append(("d", 1, None))
    oo = word.find("oo")
    if oo >= 0:  # "ooo"
        doubled.append(("o", oo + 1, oo + 1))
    horned = [i for i, c in enumerate(word) if c in "ơư"]
    breve = [("w", i + 1, None) for i, c in enumerate(word) if c == "ă"]
    pair = word.find("ươ")
    uo = word.find("uơ")
    if pair >= 0:  # "uow", "uwow" and, with a coda, "uwo"
        horns = [[("w", pair + 2, None)], [("w", pair + 1, pair + 1), ("w", pair + 2, None)]]
        if not word.endswith("ươ"):
            horns.append([("w", pair + 1, pair + 1)])
    elif uo >= 0 and not word.startswith("qu"):  # "uow", "uwo" and "uwow"
        horns = [[("w", uo + 2, None)], [("w", uo + 1, uo + 1)], [("w", uo + 1, uo + 1), ("w", uo + 2, None)]]
    else:
        horns = [[("w", i + 1, None) for i in horned]]
    for keys in horns:
        yield plain, doubled + breve + keys
    # "w" alone for "ư", where no vowel before it could take the "w"
    u = word.find("ư")
    if u >= 0 and not set(plain[:u]) & set("aou"):
        letters = plain[:u] + "w" + plain[u + 1 :]
        if pair == u:  # "wow" and, with a coda, "wo"
            yield letters, doubled + breve + [("w", u + 2, None)]
            if not word.endswith("ươ"):
                yield letters, doubled + breve
        else:
            yield letters, doubled + breve


def typings(plain, keys):
    """Every way to type the keys that means these keys."""
    if not keys:
        yield plain
        return
    seen = set()
    for typed in placements(plain, keys):
        tone = [typed.find(k, 1) for k, *_ in keys if k in TONES]
        # "z" removes a tone, so it comes after one; "ww" is an escape.
        if "z" in typed and typed.index("z") < min(i for i in tone):
            continue
        if "ww" in typed:
            continue
        # The "o"s of "ooo" stay together: a "d" between them leaves the third one an escape.
        ooo = any(k == "o" and last is not None for k, _, last in keys)
        if ooo and re.search(r"o[sfrxjz]*d[sfrxjz]*o", typed):
            continue
        if typed not in seen:
            seen.add(typed)
            yield typed


def syllable_inputs(word):
    """Every tone and key order of one syllable."""
    for letters, modifiers in modifier_choices(word):
        vowel = next((i for i, c in enumerate(letters) if c in "aeiouyw"), None)
        tones = []
        if vowel is not None:
            tones = "sj" if word.endswith(STOPS) else "sfrxj"
        yield from typings(letters, modifiers) if modifiers else [letters]
        for tone in tones:
            yield from typings(letters, modifiers + [(tone, vowel + 1, None)])
        if tones:  # tone removed again
            yield from typings(letters, modifiers + [("j", vowel + 1, None), ("z", vowel + 1, None)])


@pytest.mark.parametrize("onset", ONSETS, ids=lambda o: o or "none")
def test_every_syllable(shaper, onset):
    words = [o + r for o, r in SYLLABLES if o == onset]
    if onset == "đ":
        words.append("đ")
    assert_covers(shaper, telex, words, syllable_inputs)


@pytest.mark.parametrize("seed", range(8))
def test_random_text_matches_reference(shaper, seed):
    """Valid and broken input alike: near-syllables with keys thrown in anywhere."""
    random.seed(seed)
    words = []
    for _ in range(25_000):
        onset, rime = random.choice(SYLLABLES)
        chars = list((onset + rime).translate(PLAIN))
        if random.random() < 0.3:
            chars.insert(random.randrange(len(chars) + 1), random.choice("abcdeghinoquwy"))
        for _ in range(random.choice((1, 1, 2, 2, 3, 4))):
            key = random.choice("sfrxjzwwwaaeeoodd")
            at = random.randrange(len(chars) + 1) if random.random() < 0.7 else len(chars)
            chars[at:at] = key * random.choice((1,) * 10 + (2, 2, 3))
        word = "".join(chars)
        words.append(word.upper() if random.random() < 0.2 else word)
    assert_agrees(shaper, telex, words)
