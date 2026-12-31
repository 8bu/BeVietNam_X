import pytest
from cases import CONVERTED, ESCAPED, LITERAL

from syllables import SYLLABLES
from vni import vni


def test_each_spelling_is_one_syllable():
    """Two splits of one spelling could put the tone in two places."""
    words = [onset + rime for onset, rime in SYLLABLES]
    assert len(words) == len(set(words))


@pytest.mark.parametrize("typed,rendered", CONVERTED + ESCAPED)
def test_converts(typed, rendered):
    assert vni(typed) == rendered


@pytest.mark.parametrize("text", LITERAL)
def test_leaves_literal(text):
    assert vni(text) == text
