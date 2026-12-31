import pytest

from BeVietNam_VNI import rules
from build import build


@pytest.fixture(scope="session")
def font_path(tmp_path_factory):
    """The VNI font in a built site; the page is beside it."""
    return build(tmp_path_factory.mktemp("site")) / f"{rules.NAME}.ttf"
