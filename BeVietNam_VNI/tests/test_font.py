import random

import pytest

from BeVietNam_VNI.tests.cases import CONVERTED, ESCAPED, LITERAL
from BeVietNam_VNI.vni import vni
from shared.font_tests import (  # noqa: F401
    test_converted_text_is_spaced_like_typed_unicode,
    test_converts_whatever_the_css_features,
    test_keeps_upstream_shaping_and_kerning,
    test_names,
    test_word_boundaries,
)
from shared.syllables import ONSETS, SYLLABLES
from shared.testing import PLAIN, STOPS, assert_agrees, assert_covers, placements


@pytest.mark.parametrize("typed,rendered", CONVERTED + ESCAPED)
def test_converts(shaper, typed, rendered):
    assert shaper.text(typed) == rendered


@pytest.mark.parametrize("text", LITERAL)
def test_leaves_literal(shaper, text):
    assert shaper.text(text) == text


def modifier_choices(word):
    """Each way to type the marks of a toneless word: [(key, first position, last or None)]."""
    marks = {}
    for i, char in enumerate(word):
        for key, marked in (("6", "âêô"), ("7", "ơư"), ("8", "ă"), ("9", "đ")):
            if char in marked:
                marks[i] = (key, i + 1, None)
    horns = [i for i, c in enumerate(word) if c in "ơư" and marks[i]]
    choices = [list(marks.values())]
    pair = word.find("ươ")
    if pair >= 0:  # "uo7", "u7o7" and, with a coda, "u7o"
        rest = [m for i, m in marks.items() if i not in horns]
        # Of two keys the first one precedes the "o", or it would mark both letters.
        horn_u, horn_o = ("7", pair + 1, pair + 1), ("7", pair + 2, None)
        choices = [rest + [horn_o], rest + [horn_u, horn_o], rest + [("7", pair + 1, None)]]
    elif "uơ" in word and not word.startswith("qu"):  # "uo7", "u7o" and "u7o7"
        rest = [m for i, m in marks.items() if i not in horns]
        at = word.index("uơ")
        horn_u, horn_o = ("7", at + 1, at + 1), ("7", at + 2, None)
        choices = [rest + [horn_o], rest + [horn_u], rest + [horn_u, horn_o]]
    return choices


def typings(plain, keys):
    """Every way to type the keys that means these keys."""
    if not keys:
        yield plain
        return
    seen = set()
    for typed in placements(plain, keys):
        # "0" removes a tone, so it comes after one; a doubled key is an escape.
        if "0" in typed and typed.index("0") < min(typed.index(t) for t, *_ in keys if t in "12345"):
            continue
        if any(a == b and a in "6789" for a, b in zip(typed, typed[1:])):
            continue
        if typed not in seen:
            seen.add(typed)
            yield typed


def syllable_inputs(word):
    """(typed, toneless result) for every tone and key order of one syllable."""
    plain = word.translate(PLAIN)
    vowel = next((i for i, c in enumerate(plain) if c in "aeiouy"), None)
    tones = [""]
    if vowel is not None:
        tones += "15" if word.endswith(STOPS) else "12345"
    for modifiers in modifier_choices(word):
        for tone in tones:
            keys = modifiers + ([(tone, vowel + 1, None)] if tone else [])
            if keys:
                yield from typings(plain, keys)
        if tones[1:]:  # tone removed again
            yield from typings(plain, modifiers + [("5", vowel + 1, None), ("0", vowel + 1, None)])


@pytest.mark.parametrize("onset", ONSETS, ids=lambda o: o or "none")
def test_every_syllable(shaper, onset):
    words = [o + r for o, r in SYLLABLES if o == onset]
    if onset == "đ":
        words.append("đ")
    assert_covers(shaper, vni, words, syllable_inputs)


@pytest.mark.parametrize("seed", range(8))
def test_random_text_matches_reference(shaper, seed):
    """Valid and broken input alike: near-syllables with keys thrown in anywhere."""
    random.seed(seed)
    words = []
    for _ in range(25_000):
        onset, rime = random.choice(SYLLABLES)
        chars = list((onset + rime).translate(PLAIN))
        if random.random() < 0.3:
            chars.insert(random.randrange(len(chars) + 1), random.choice("abcdeghinouqy"))
        for _ in range(random.choice((1, 1, 2, 2, 3, 4))):
            key = random.choice("0123456789")
            at = random.randrange(len(chars) + 1) if random.random() < 0.7 else len(chars)
            chars[at:at] = key * (2 if random.random() < 0.15 else 1)
        word = "".join(chars)
        words.append(word.upper() if random.random() < 0.2 else word)
    assert_agrees(shaper, vni, words)
