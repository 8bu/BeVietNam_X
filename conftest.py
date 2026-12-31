import pytest
from playwright.sync_api import sync_playwright

from shared.fontbuild import BASE
from shared.testing import Shaper


@pytest.fixture(scope="session")
def playwright():
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def upstream():
    return Shaper(BASE)
