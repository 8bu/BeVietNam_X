"""Build BeVietNam_VNI: Be Vietnam Pro plus VNI conversion in its `ccmp` feature.

The output directory is also the demo site: the page and what it loads.

The GSUB stages, in order. Text is changed only when a whole run is a valid
syllable; until then every glyph is a stand-in that the last stage can undo.

1.  key      a digit after a letter becomes a `.key` mark
2.  escape   the second digit of a doubled key becomes a literal `.esc`
3.  fold     a modifier key marks its letters (`a.v6`) and becomes `.used`
4.  tone     a tone key and `0` become `.used`; keys without effect are digits again
5.  flags    a run with a used key gets a start flag (which names the tone) and an end flag
6.  onset    the onset letters become `.on` marks, with a flag that names their group
7.  rime     flags, rime, end: the rime letters become final `.ok` glyphs
8.  finish   left to right, keys, flags and onset of a converted run follow
9.  cleanup  every stand-in becomes a real glyph again, or a flag to remove
10. ligate   each flag and consumed key joins the letter next to it, leaving no glyph

A `.v6e` variant is a letter whose key is escaped: it counts as `â` for the
syllable check, but renders as `a`.
"""

import shutil
import unicodedata
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

from syllables import ONSETS, RIMES, SYLLABLES

ROOT = Path(__file__).parent
BASE = ROOT / "vendor" / "BeVietnamPro-Regular.ttf"
DIST = ROOT / "dist"
FAMILY = "BeVietNam VNI"
NAME = "BeVietNam_VNI-Regular"

GAP = 10  # most glyphs between two related glyphs of one run
TONE_MARKS = ("", "\u0301", "\u0300", "\u0309", "\u0303", "\u0323")  # by key
MODIFIERS = {"6": ("aeo", "âêô"), "7": ("ou", "ơư"), "8": ("a", "ă"), "9": ("d", "đ")}
MODIFIED = {after: (key, before) for key, (befores, afters) in MODIFIERS.items() for before, after in zip(befores, afters)}
VOWELS = "aeiouy"
STOPS = ("c", "ch", "k", "p", "t")


def tone_index(rime: str) -> int:
    """Traditional placement: index of the rime letter that carries the tone."""
    nucleus = rime.rstrip("cghkmnpt")
    for i in reversed(range(len(nucleus))):
        if nucleus[i] in "ăâêôơư":
            return i
    if nucleus != rime:
        return len(nucleus) - 1
    return 1 if len(nucleus) == 3 else 0


def cls(glyphs) -> str:
    return "[" + " ".join(glyphs) + "]"


class Vni:
    """Glyph names and the feature code."""

    def __init__(self, font: TTFont):
        self.cmap = font.getBestCmap()
        self.marks: list[str] = []  # new glyphs of GDEF class 3
        self.bases: list[str] = []  # new glyphs of GDEF class 1
        self.cleanup: dict[str, str] = {}
        self.lookups: list[str] = []
        self.stages: list[str] = []
        # What a converted run leaves behind, until the last stages ligate it away.
        self.lead = self.new("flag.lead")  # joins the letter after it
        self.gone = self.new("flag.gone")  # joins the letter before it

        self.letters = [c for c in "abcdefghijklmnopqrstuvwxyz"]
        self.letters += [c.upper() for c in self.letters]
        self.fold: dict[tuple[str, str, bool], str] = {}  # (letter, key, escaped)
        for key, (befores, _) in MODIFIERS.items():
            for letter in befores + befores.upper():
                for escaped in (False, True):
                    name = f"{self.glyph(letter)}.v{key}{'e' if escaped else ''}"
                    self.fold[letter, key, escaped] = self.new(name, self.glyph(letter))

        digits = "0123456789"
        self.digit = {d: self.glyph(d) for d in digits}
        self.key = {d: self.new(f"{self.digit[d]}.key", self.digit[d], mark=True) for d in digits}
        self.used = {d: self.new(f"{self.digit[d]}.used", self.digit[d], mark=True) for d in digits}
        self.esc = {d: self.new(f"{self.digit[d]}.esc", self.digit[d]) for d in digits[1:]}

        # Start flags: "" no tone, "1".."5" tone, "x" tone removed, "e1".."e5" tone escaped.
        states = ["", *"12345x", *(f"e{t}" for t in "12345")]
        self.start = {s: self.new(f"flag.S{s}", self.lead) for s in states}
        self.start_ok = self.new("flag.Sok", self.lead)
        self.end = self.new("flag.E", self.gone)
        self.gone_ok = self.new("gone.ok", self.gone, mark=True)
        self.lead_ok = self.new("lead.ok", self.lead)
        self.ok: dict[str, str] = {}
        self.group_flags: list[str] = []

        self.real = [g for c, g in sorted(self.cmap.items()) if unicodedata.category(chr(c))[0] in "LM"]
        self.text = self.real + list(self.fold.values())

    def glyph(self, char: str) -> str:
        return self.cmap[ord(char)]

    def new(self, name: str, becomes: str | None = None, mark: bool = False) -> str:
        (self.marks if mark else self.bases).append(name)
        if becomes:
            self.cleanup[name] = becomes
        return name

    def done(self, char: str) -> str:
        """The `.ok` stand-in for a character of the result."""
        if char not in self.ok:
            glyph = self.glyph(char)
            self.ok[char] = self.new(f"{glyph}.ok", glyph)
        return self.ok[char]

    def variants(self, chars: str) -> list[str]:
        """Both cases of some letters, with their folded variants."""
        chars += chars.upper()
        return [self.glyph(c) for c in chars] + [g for (c, _, _), g in self.fold.items() if c in chars]

    def single(self, name: str, mapping: dict[str, str]) -> str:
        body = "".join(f"  sub {a} by {b};\n" for a, b in mapping.items())
        self.lookups.append(f"lookup {name} {{\n{body}}} {name};\n")
        return name

    def insert(self, name: str, flag: str, mapping: dict[str, str]) -> str:
        """Put `flag` before a glyph, and replace that glyph."""
        body = "".join(f"  sub {a} by {flag} {b};\n" for a, b in mapping.items())
        self.lookups.append(f"lookup {name} {{\n{body}}} {name};\n")
        return name

    def append(self, name: str, flag: str, glyphs: list[str]) -> str:
        body = "".join(f"  sub {g} by {g} {flag};\n" for g in glyphs)
        self.lookups.append(f"lookup {name} {{\n{body}}} {name};\n")
        return name

    def stage(self, name: str, rules: list[str], skip_marks: bool = False) -> None:
        flag = "  lookupflag IgnoreMarks;\n" if skip_marks else ""
        body = "".join(f"  {r};\n" for r in rules)
        self.stages.append(f"lookup {name} {{\n{flag}{body}}} {name};\n")

    def features(self) -> str:
        letters = cls(self.text)
        digits = cls(self.digit.values())
        used = cls(self.used.values())
        escapes = cls(self.esc.values())
        run = cls([*self.text, *self.key.values(), *self.used.values()])

        def gaps(start: int = 0):
            return (f"{run} " * n for n in range(start, GAP + 1))

        to_key = self.single("to_key", {self.digit[d]: self.key[d] for d in self.digit})
        unkey = self.single(
            "unkey", {**{self.key[d]: self.digit[d] for d in self.digit}, **{self.esc[d]: self.digit[d] for d in self.esc}}
        )
        use = self.single("use", {self.key[d]: self.used[d] for d in self.digit})

        # 1, 2
        self.stage("keys", [f"sub {cls([*self.text, *self.key.values()])} {digits}' lookup {to_key}"])
        self.stage("escape", [f"sub {self.key[d]} {self.key[d]}' by {self.esc[d]}" for d in self.esc])
        self.stage("after_escape", [f"sub {cls([*self.esc.values(), *self.digit.values()])} {cls([*self.key.values(), *self.esc.values()])}' lookup {unkey}"])

        # 3
        for key, (befores, _) in MODIFIERS.items():
            sources = [self.glyph(c) for c in befores + befores.upper()]
            fold, fold_escaped = (
                self.single(
                    f"fold{key}{'e' if escaped else ''}",
                    {self.glyph(c): self.fold[c, key, escaped] for c in befores + befores.upper()},
                )
                for escaped in (False, True)
            )
            rules = []
            if key == "7":  # the "u" of "qu", "uu" and "ou" stays plain
                before = cls(self.variants("quo"))
                u = cls([self.glyph("u"), self.glyph("U")])
                pressed = cls([*self.key.values(), *self.used.values()])
                rules += [f"ignore sub {before} {f'{pressed} ' * n}{u}'" for n in range(GAP)]
            # The key stays outside the input, so that "uo7" can fold both letters.
            mark = cls([self.key[key], self.used[key]])
            for gap in gaps():
                for source in sources:
                    rules.append(f"sub {source}' lookup {fold_escaped} {gap}{mark} {self.esc[key]}")
                    rules.append(f"sub {source}' lookup {fold} {gap}{mark}")
            self.stage(f"modify{key}", rules)
            # A key is used if it follows a letter it folded, with no other such key between.
            folded = cls(g for (_, k, _), g in self.fold.items() if k == key)
            others = cls(g for g in [*self.text, *self.key.values(), *self.used.values()] if g not in (self.key[key], self.used[key]))
            self.stage(
                f"use{key}",
                [f"sub {folded} {f'{others} ' * n}{self.key[key]}' lookup {use}" for n in range(GAP + 1)],
            )
        self.stage("unused_modifiers", [f"sub {self.key[d]} by {self.digit[d]}" for d in MODIFIERS])

        # 4
        tone_keys = cls(self.key[t] for t in "12345")
        tone_used = cls(self.used[t] for t in "12345")
        vowels = cls(self.variants(VOWELS))
        self.stage("second_tone", [f"sub {tone_keys} {gap}{tone_keys}' lookup {unkey}" for gap in gaps()])
        self.stage("use_tone", [f"sub {vowels} {gap}{tone_keys}' lookup {use}" for gap in gaps()])
        zero = self.key["0"]
        self.stage("second_zero", [f"sub {zero} {gap}{zero}' lookup {unkey}" for gap in gaps()])
        self.stage("use_zero", [f"sub {tone_used} {gap}{zero}' lookup {use}" for gap in gaps()])
        self.stage("unused_keys", [f"sub {self.key[d]} by {self.digit[d]}" for d in self.digit])

        # 5
        flag = self.insert("add_start", self.start[""], {g: g for g in self.text})
        inside = cls([*self.text, *self.digit.values(), *self.key.values(), *self.used.values(), *self.esc.values()])
        self.stage(
            "start",
            [f"ignore sub {inside} {letters}'"] + [f"sub {letters}' lookup {flag} {gap}{used}" for gap in gaps()],
        )
        for name, source, target, after in [
            *((f"tone{t}", "", t, self.used[t]) for t in "12345"),
            *((f"tone_escaped{t}", t, f"e{t}", f"{self.used[t]} {self.esc[t]}") for t in "12345"),
            *((f"tone_removed{t}", t, "x", self.used["0"]) for t in "12345"),
        ]:
            switch = self.single(f"set_{name}", {self.start[source]: self.start[target]})
            self.stage(name, [f"sub {self.start[source]}' lookup {switch} {gap}{after}" for gap in gaps(1)])
        starts = cls(self.start.values())
        end = self.append("add_end", self.end, self.text)
        rules = [f"ignore sub {letters}' {letters}", f"ignore sub {letters}' {digits}"]
        rules += [f"ignore sub {letters}' {escapes} {f'{digits} ' * n}{letters}" for n in range(GAP - 1)]
        rules += [f"sub {starts} {f'{letters} ' * n}{letters}' lookup {end}" for n in range(GAP)]
        self.stage("end", rules, skip_marks=True)

        groups = self.onset_stage(starts)
        self.rime_stage(groups)
        self.finish_stages()
        calls = "".join(f"  lookup {s.split()[1]};\n" for s in self.stages)
        return "".join(self.lookups + self.stages) + f"feature ccmp {{\n{calls}}} ccmp;\n"

    def onset_stage(self, starts: str) -> dict[str, list[str]]:
        """Stage 6. Returns rime -> group flags of the onsets that accept it."""
        accepted: dict[frozenset[str], list[str]] = {}
        for onset in ONSETS:
            rimes = frozenset(r for o, r in SYLLABLES if o == onset)
            accepted.setdefault(rimes, []).append(onset)

        def forms(char: str) -> list[str]:
            if char == "đ":
                return [g for (_, key, _), g in self.fold.items() if key == "9"]
            return [self.glyph(char), self.glyph(char.upper())]

        on_names: dict[str, str] = {}

        def on(glyph: str) -> str:
            if glyph not in on_names:
                real = self.cleanup.get(glyph, glyph)
                on_names[glyph] = self.new(f"{glyph}.on", real, mark=True)
            return on_names[glyph]

        for onset in ONSETS:
            for char in onset:
                for glyph in forms(char):
                    on(glyph)
        self.on = on_names
        to_on = self.single("to_on", on_names)
        vowels = cls(self.variants(VOWELS))
        after_gi = cls(self.variants("aeou"))

        groups: dict[str, list[str]] = {rime: [] for rime in RIMES}
        rules: dict[int, list[str]] = {}
        for number, (rimes, onsets) in enumerate(accepted.items()):
            flag = self.new(f"flag.G{number}", self.lead)
            self.group_flags.append(flag)
            for rime in rimes:
                groups[rime].append(flag)
            for onset in onsets:
                if not onset:
                    empty_onset = self.insert(f"group{number}", flag, {g: g for g in self.variants(VOWELS)})
                    rules.setdefault(0, []).append(f"sub {starts} {vowels}' lookup {empty_onset}")
                    continue
                # The flag goes in last: an insertion shifts the positions after it.
                *head, last = onset
                flagged = self.insert(f"group{number}_{ONSETS.index(onset)}", flag, {g: on_names[g] for g in forms(last)})
                body = " ".join([f"{cls(forms(c))}' lookup {to_on}" for c in head] + [f"{cls(forms(last))}' lookup {flagged}"])
                follow = after_gi if onset == "gi" else vowels
                rules.setdefault(len(onset), []).append(f"sub {starts} {body} {follow}")
        self.stage("onset", [r for length in sorted(rules, reverse=True) for r in rules[length]], skip_marks=True)
        return groups

    def rime_stage(self, groups: dict[str, list[str]]) -> None:
        """Stage 7."""
        lookups: dict[tuple[str, int], str] = {}

        def toned(char: str, tone: int) -> str:
            return unicodedata.normalize("NFC", char + TONE_MARKS[tone])

        def lookup(kind: str, tone: int) -> str:
            """How a rime position renders: as typed, "plain", or with a forced "horn"."""
            if (kind, tone) not in lookups:
                mapping = {}
                if kind == "apply":
                    for char in self.letters:
                        if tone and char.lower() not in VOWELS:
                            continue
                        mapping[self.glyph(char)] = self.done(toned(char, tone))
                    for (char, key, escaped), glyph in self.fold.items():
                        if tone and char.lower() not in VOWELS:
                            continue
                        befores, afters = MODIFIERS[key]
                        after = afters[befores.index(char.lower())]
                        after = after.upper() if char.isupper() else after
                        mapping[glyph] = self.done(toned(char if escaped else after, tone))
                elif kind == "plain":
                    for (char, key, _), glyph in self.fold.items():
                        if char in "uU" and key == "7":
                            mapping[glyph] = self.done(char)
                else:
                    for char, horned in (("o", "ơ"), ("O", "Ơ")):
                        mapping[self.glyph(char)] = self.done(toned(horned, tone))
                lookups[kind, tone] = self.single(f"{kind}{tone}", mapping)
            return lookups[kind, tone]

        def matches(char: str) -> list[str]:
            """The glyphs that count as `char` of a rime."""
            if char in MODIFIED:
                key, before = MODIFIED[char]
                return [self.fold[c, key, e] for c in (before, before.upper()) for e in (False, True)]
            return [self.glyph(char), self.glyph(char.upper())]

        accept = self.single("accept", {g: self.start_ok for g in self.start.values()})
        states = {0: ["", "x", "e1", "e2", "e3", "e4", "e5"], **{t: [str(t)] for t in range(1, 6)}}
        rules = []
        for rime in RIMES:
            # (typed letters, how each renders); "" keeps what the letter says.
            patterns = [(rime, [""] * len(rime))]
            if "ươ" in rime:  # u7o + coda
                kinds = [""] * len(rime)
                kinds[rime.index("ơ")] = "horn"
                patterns.append((rime.replace("ơ", "o"), kinds))
            if rime == "uơ":  # uo7 with no coda
                patterns.append(("ươ", ["plain", ""]))
            for typed, kinds in patterns:
                for tone, names in states.items():
                    if rime.endswith(STOPS):
                        if tone in (2, 3, 4):
                            continue
                        names = [n for n in names if n not in ("e2", "e3", "e4")]
                    body = [f"{cls(self.start[n] for n in names)}' lookup {accept}", f"{cls(groups[rime])}'"]
                    for i, (char, kind) in enumerate(zip(typed, kinds)):
                        applied = tone if i == tone_index(rime) else 0
                        if kind == "plain":
                            name = lookup("plain", 0)
                        else:
                            name = lookup(kind or "apply", applied)
                        body.append(f"{cls(matches(char))}' lookup {name}")
                    rules.append(f"sub {' '.join(body)} {self.end}'")
        d = cls(matches("đ"))
        rules.append(f"sub {self.start['']}' lookup {accept} {d}' lookup {lookup('apply', 0)} {self.end}'")
        self.stage("rime", rules, skip_marks=True)

    def finish_stages(self) -> None:
        """Stages 8 to 10."""
        pending = {flag: self.gone_ok for flag in [self.end, *self.used.values()]}
        pending |= {flag: self.lead_ok for flag in self.group_flags}
        for source, name in self.on.items():
            real = self.cleanup[name]
            fold = next((k for k, g in self.fold.items() if g == source), None)
            if fold:  # "d9" is "đ"; an escaped one stays "d"
                char, _, escaped = fold
                real_char = char if escaped else {"d": "đ", "D": "Đ"}[char]
            else:
                real_char = next(c for c in self.letters if self.glyph(c) == real)
            pending[name] = self.done(real_char)
        finish = self.single("finish", pending)
        done = [self.start_ok, self.lead_ok, self.gone_ok, *self.ok.values()]
        self.stage("propagate", [f"sub {cls(done)} {cls(pending)}' lookup {finish}"])
        self.stage("cleanup", [f"sub {a} by {b}" for a, b in self.cleanup.items()])
        self.ligate_stages()

    def ligate_stages(self) -> None:
        """Stage 10. A flag or a consumed key leaves no glyph, so it gets no letter-spacing."""
        lead, gone = self.lead, self.gone
        self.stage("join_lead", [f"sub {lead} {g} by {g}" for g in self.real] + [f"sub {lead} {lead} {g} by {g}" for g in self.real])
        # At most five keys and the end flag stand together.
        self.stage("collapse", [f"sub {' '.join([gone] * n)} by {gone}" for n in range(2, 9)])
        self.stage("join_gone", [f"sub {g} {gone} by {g}" for g in self.real])



def add_glyphs(font: TTFont, vni: Vni) -> None:
    order = font.getGlyphOrder()
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    for name, glyph_class in [(n, 3) for n in vni.marks] + [(n, 1) for n in vni.bases]:
        order.append(name)
        font["glyf"].glyphs[name] = Glyph()
        font["hmtx"].metrics[name] = (0, 0)
        classes[name] = glyph_class
    font["glyf"].glyphOrder = order
    font.setGlyphOrder(order)


def walk(node, seen: set[int]):
    """Every object inside an OpenType table."""
    if id(node) in seen:
        return
    seen.add(id(node))
    if isinstance(node, list):
        for item in node:
            yield from walk(item, seen)
    elif hasattr(node, "__dict__"):
        yield node
        for value in list(vars(node).values()):
            yield from walk(value, seen)


def prepend_ccmp(font: TTFont, fea: str) -> None:
    """Compile `fea` and put its lookups ahead of the upstream ones, in `ccmp`."""
    scratch = TTFont(BASE)
    scratch.setGlyphOrder(list(font.getGlyphOrder()))
    del scratch["GSUB"]
    addOpenTypeFeaturesFromString(scratch, fea, tables=["GSUB"])
    new = scratch["GSUB"].table
    ours = sorted({i for r in new.FeatureList.FeatureRecord for i in r.Feature.LookupListIndex})

    old = font["GSUB"].table
    shift = len(new.LookupList.Lookup)
    for node in walk(old.LookupList, set()):
        if type(node).__name__ == "SubstLookupRecord":
            node.LookupListIndex += shift
    old.LookupList.Lookup[:0] = new.LookupList.Lookup
    old.LookupList.LookupCount = len(old.LookupList.Lookup)
    for record in old.FeatureList.FeatureRecord:
        indices = [i + shift for i in record.Feature.LookupListIndex]
        if record.FeatureTag == "ccmp":
            indices = ours + indices
        record.Feature.LookupListIndex = indices
        record.Feature.LookupCount = len(indices)


def rename(font: TTFont) -> None:
    names = font["name"]
    version = names.getDebugName(5).split(";")[0].removeprefix("Version ")
    for name_id, value in {1: FAMILY, 3: f"{version};{NAME}", 4: f"{FAMILY} Regular", 6: NAME}.items():
        names.removeNames(nameID=name_id)
        names.setName(value, name_id, 3, 1, 0x409)


def build(out: Path = DIST) -> Path:
    font = TTFont(BASE, recalcTimestamp=False)
    font.ensureDecompiled()
    vni = Vni(font)
    fea = vni.features()
    add_glyphs(font, vni)
    prepend_ccmp(font, fea)
    rename(font)
    del font["DSIG"]
    font["OS/2"].usMaxContext = maxCtxFont(font)

    out.mkdir(exist_ok=True)
    path = out / f"{NAME}.ttf"
    font.save(path)
    font.flavor = "woff2"
    font.save(out / f"{NAME}.woff2")
    for source in (ROOT / "demo" / "index.html", BASE, ROOT.parent / "OFL.txt"):
        shutil.copy(source, out)
    return path


if __name__ == "__main__":
    for path in sorted(build().parent.glob(f"{NAME}.*")):
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size:,} bytes")
