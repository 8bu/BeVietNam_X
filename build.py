"""Build both fonts and the demo site into dist/: `uv run python build.py`."""

import shutil
from pathlib import Path

from BeVietNam_Telex import rules as telex
from BeVietNam_VNI import rules as vni
from shared.fontbuild import BASE

ROOT = Path(__file__).parent
DIST = ROOT / "dist"


def build(out: Path = DIST) -> Path:
    for package in (vni, telex):
        package.build(out)
    demo = ROOT / "demo"
    site = [demo / "index.html", *(demo / "logo").glob("*.svg"), *(demo / "vendor" / "basecoat").iterdir()]
    for source in (*site, BASE, ROOT / "OFL.txt"):
        shutil.copy(source, out)
    return out


if __name__ == "__main__":
    for path in sorted(build().glob("BeVietNam_*")):
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size:,} bytes")
