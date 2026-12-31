"""Write demo/english.txt: the English words that the Telex font converts ("car" shows "cả").

The demo's method detection takes no evidence from them. Needs a system word list:
`uv run python -m scripts.english-words`.
"""

from pathlib import Path

from BeVietNam_Telex.telex import telex

words = {w for w in Path("/usr/share/dict/words").read_text().split() if w.isalpha() and w.islower() and len(w) <= 8}
words |= {w + "s" for w in words}
found = sorted(w for w in words if len(w) > 1 and telex(w) != w)
(Path(__file__).parent.parent / "demo" / "english.txt").write_text("\n".join(found) + "\n")
print(len(found))
