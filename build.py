"""Build both fonts and the demo site into dist/: `uv run python build.py`."""

import json
import shutil
import subprocess
import tomllib
from pathlib import Path

from BeVietNam_Telex import rules as telex
from BeVietNam_VNI import rules as vni
from shared.fontbuild import BASE
from shared.reference import _PLAIN
from shared.syllables import SYLLABLES

ROOT = Path(__file__).parent
DIST = ROOT / "dist"


def cdn(root: Path = ROOT) -> str:
    """Where jsDelivr serves the fonts of this checkout, "" if they are not published: there is
    no `dist-v<version>` tag, or a font changed since the `v<version>` tag."""
    version = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    tag = f"dist-v{version}"
    ran = lambda *args: subprocess.run(["git", *args], cwd=root, capture_output=True).returncode == 0
    published = ran("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}") and ran(
        "diff", "--quiet", f"v{version}", "--", "BeVietNam_VNI", "BeVietNam_Telex", "shared")
    return f"https://cdn.jsdelivr.net/gh/8bu/BeVietNam_X@{tag}/dist/" if published else ""


def build(out: Path = DIST) -> Path:
    for package in (vni, telex):
        package.build(out)
    demo = ROOT / "demo"
    site = [*(demo / "logo").iterdir(), *(demo / "vendor" / "basecoat").iterdir()]
    for source in (*site, BASE, ROOT / "OFL.txt", ROOT / "bevietnam-x.css"):
        shutil.copy(source, out)
    shutil.copy(ROOT / "LICENSE", out / "MIT.txt")  # a .txt name, so a browser shows it
    page = (demo / "index.html").read_text(encoding="utf-8")
    plain = {(onset + rime).translate(_PLAIN) for onset, rime in SYLLABLES}
    english = (demo / "english.txt").read_text(encoding="utf-8").split()
    for mark, value in (("cdn", cdn()), ("syllables", " ".join(sorted(plain))), ("english", " ".join(english))):
        page = page.replace(f"/*{mark}*/", json.dumps(value))
    (out / "index.html").write_text(page, encoding="utf-8")
    return out


if __name__ == "__main__":
    for path in sorted(build().glob("BeVietNam_*")):
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size:,} bytes")
