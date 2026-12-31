import pytest

from BeVietNam_Telex.telex import telex
from BeVietNam_Telex.tests.cases import CONVERTED, ENGLISH, ESCAPED, LITERAL


@pytest.mark.parametrize("typed,rendered", CONVERTED + ESCAPED)
def test_converts(typed, rendered):
    assert telex(typed) == rendered


@pytest.mark.parametrize("text", LITERAL)
def test_leaves_literal(text):
    assert telex(text) == text


def test_english_words():
    assert {word: telex(word) for word in ENGLISH} == ENGLISH
