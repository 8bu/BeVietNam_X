import pytest

from BeVietNam_VNI import rules
from BeVietNam_VNI.vni import vni
from BeVietNam_VNI.tests import cases as expectations
from shared.testing import Shaper


@pytest.fixture(scope="session")
def font_path(tmp_path_factory):
    return rules.build(tmp_path_factory.mktemp("font"))


@pytest.fixture(scope="session")
def shaper(font_path):
    return Shaper(font_path)


@pytest.fixture(scope="session")
def reference():
    return vni


@pytest.fixture(scope="session")
def cases():
    return expectations


@pytest.fixture(scope="session")
def font_names():
    return rules.FAMILY, rules.NAME
