import itertools
import random
import unicodedata

import pytest
from cases import CONVERTED, ESCAPED, LITERAL
from fontTools.ttLib import TTFont

from syllables import ONSETS, SYLLABLES
from vni import vni

STOPS = ("c", "ch", "k", "p", "t")
PLAIN = str.maketrans("ăâđêôơư", "aadeoou")
TONE_MARKS = "\u0300\u0301\u0303\u0309\u0323"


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
    """Every placement and order of the keys, each at or after its first position."""
    if not keys:
        yield plain
        return
    spots = [range(first, (last or len(plain)) + 1) for _, first, last in keys]
    seen = set()
    for positions in itertools.product(*spots):
        at = [[] for _ in range(len(plain) + 1)]
        for (key, *_), position in zip(keys, positions):
            at[position].append(key)
        orders = [sorted(set(itertools.permutations(here))) for here in at]
        for chosen in itertools.product(*orders):
            typed = "".join(
                ("".join(chosen[i])) + (plain[i] if i < len(plain) else "") for i in range(len(plain) + 1)
            )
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


def toneless(text):
    return unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", text) if c not in TONE_MARKS))


def shape_all(shaper, words, batch=100):
    for start in range(0, len(words), batch):
        chunk = words[start : start + batch]
        shaped = shaper.text(" ".join(chunk)).split(" ")
        assert len(shaped) == len(chunk)
        yield from zip(chunk, shaped)


@pytest.mark.parametrize("onset", ONSETS, ids=lambda o: o or "none")
def test_every_syllable(shaper, onset):
    words = [o + r for o, r in SYLLABLES if o == onset]
    if onset == "đ":
        words.append("đ")
    inputs = {}
    for word in words:
        for typed in syllable_inputs(word):
            for cased, result in ((typed, word), (typed.capitalize(), word.capitalize()), (typed.upper(), word.upper())):
                inputs[cased] = result
    wrong = []
    for typed, shaped in shape_all(shaper, list(inputs)):
        expected = vni(typed)
        assert toneless(expected) == inputs[typed], typed
        if shaped != expected:
            wrong.append((typed, shaped, expected))
    assert not wrong, f"{len(wrong)} of {len(inputs)}: {wrong[:10]}"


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
    wrong = [(t, s, vni(t)) for t, s in shape_all(shaper, words) if s != vni(t)]
    assert not wrong, f"{len(wrong)}: {wrong[:10]}"


@pytest.mark.parametrize(
    "features",
    [None, {"liga": False, "calt": False}, {"kern": False}],
    ids=["default", "no-liga-calt", "no-kern"],
)
def test_converts_whatever_the_css_features(shaper, features):
    for typed, rendered in CONVERTED:
        assert shaper.text(typed, features) == rendered


UNCONVERTED = [
    "AVATAR Toyota WAVE To. Yo, fi fl ff ffi 1/2 2024 11:00 (A) -> <=",
    "Tiếng Việt đã có dấu sẵn: phở, bún chả, Đà Nẵng.",
    "To1y AV9 Ta0o a1122b mp3 T0 V8 P2P biet2 A11000000000B",  # runs with keys that stay literal
    "b\u0301a1 x\u0302 To\u03231",  # combining marks
]


@pytest.mark.parametrize(
    "typed,rendered",
    [
        ("a1中", "á中"),
        ("a1²b", "á²b"),
        ("中a1_b", "中á_b"),
        ("cafe\u0301a1", "cafe\u0301a1"),
        ("a1\u0301", "a1\u0301"),
        ("b\u0301a1", "b\u0301a1"),
    ],
)
def test_word_boundaries(shaper, upstream, typed, rendered):
    """Font and reference agree on where a word ends."""
    assert vni(typed) == rendered
    assert shaper.glyphs(typed) == upstream.glyphs(rendered, {"liga": False})


@pytest.mark.parametrize("text", UNCONVERTED)
def test_keeps_upstream_shaping_and_kerning(shaper, upstream, text):
    assert shaper.glyphs(text) == upstream.glyphs(text)


def test_converted_text_is_spaced_like_typed_unicode(shaper, upstream):
    """No glyph is left of a consumed key, so letter-spacing opens no gap."""
    for typed, rendered in CONVERTED + ESCAPED:
        assert shaper.glyphs(typed) == upstream.glyphs(rendered, {"liga": False}), typed


def test_names(font_path):
    names = TTFont(font_path)["name"]
    assert names.getDebugName(1) == "BeVietNam VNI"
    assert names.getDebugName(6) == "BeVietNam_VNI-Regular"
    assert "Be Vietnam Pro Project Authors" in names.getDebugName(0)
    assert "SIL Open Font License" in names.getDebugName(13)
    assert font_path.with_suffix(".woff2").exists()
