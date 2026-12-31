"""What both fonts share: the GSUB engine and the assembly of a font file.

A package's `rules.py` subclasses `Engine`. Its `front` stages turn the typed keys into
stand-ins; the stages here do the rest. Text is changed only when a whole run is a valid
syllable; until then every glyph is a stand-in that the last stage can undo.

1.  front    a key becomes a `.key` mark; the second of a doubled key, and the keys after
             it, become literal `.esc` marks; a modifier key folds its letters (`a.v6`)
             and becomes `.used`
2.  tone     a tone key becomes `.used`; a zero key turns it `.off`; keys without effect
             are what was typed again
3.  flags    a run with a used key gets a start flag (which names the tone) and an end flag
4.  onset    the onset letters become `.on` marks, with a flag that names their group
5.  rime     flags, rime, end: the rime letters become final `.ok` glyphs
6.  finish   left to right, keys, flags and onset of a converted run follow
7.  cleanup  every stand-in becomes a real glyph again, or a flag to remove
8.  ligate   each flag and consumed key joins the letter next to it, leaving no glyph

A `.v6e` variant is a letter whose key is escaped: it counts as `â` for the
syllable check, but renders as `a`.

Stages 3 to 5 ignore marks, which the key and `.esc` stand-ins are. The combining marks
of the base font are held as `.hold` letters, so that they stay part of their run. To
look for a tone key past any number of marks, it is a base `.live` glyph for a moment.
"""

import unicodedata
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

from shared.syllables import ONSETS, RIMES, SYLLABLES

BASE = Path(__file__).parent / "vendor" / "BeVietnamPro-Regular.ttf"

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


def one(glyphs) -> str:
    glyphs = list(glyphs)
    return glyphs[0] if len(glyphs) == 1 else cls(glyphs)


class Engine:
    """Glyph names and the feature code.

    A key is named by the character that types it. Subclasses set the keys and
    write `front`.
    """

    KEYS: str  # every character that can be a key
    TONES: dict[str, str]  # tone key -> "1".."5"
    ZERO: str  # the keys that remove the tone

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
        self.hold = {
            self.glyph(chr(code)): None for code in sorted(self.cmap) if unicodedata.category(chr(code))[0] == "M"
        }
        for glyph in self.hold:
            self.hold[glyph] = self.new(f"{glyph}.hold", glyph)
        for key, (befores, _) in MODIFIERS.items():
            for letter in befores + befores.upper():
                for escaped in (False, True):
                    name = f"{self.glyph(letter)}.v{key}{'e' if escaped else ''}"
                    self.fold[letter, key, escaped] = self.new(name, self.glyph(letter))

        self.typed = {c: self.glyph(c) for c in self.KEYS}
        self.key = {c: self.new(f"{g}.key", g, mark=True) for c, g in self.typed.items()}
        self.used = {c: self.new(f"{g}.used", g, mark=True) for c, g in self.typed.items()}
        self.off = {c: self.new(f"{self.typed[c]}.off", self.typed[c], mark=True) for c in self.TONES}
        self.esc = {c: self.new(f"{g}.esc", g, mark=True) for c, g in self.typed.items()}
        # Digits are part of their run, so a syllable next to one does not convert.
        self.digits = [self.glyph(d) for d in "0123456789"]

        # A live tone key is a base while its start flag looks for it past any number of marks.
        self.live = {(c, e): self.new(f"{self.typed[c]}.live{e}", self.typed[c]) for c in self.TONES for e in ("", "e")}
        self.zero = {c: self.new(f"{self.typed[c]}.live", self.typed[c]) for c in self.ZERO}
        # Start flags: "" no tone, "1".."5" tone, "e1".."e5" tone escaped.
        states = ["", *"12345", *(f"e{t}" for t in "12345")]
        self.start = {s: self.new(f"flag.S{s}", self.lead) for s in states}
        self.start_ok = self.new("flag.Sok", self.lead)
        self.end = self.new("flag.E", self.gone)
        self.gone_ok = self.new("gone.ok", self.gone, mark=True)
        self.lead_ok = self.new("lead.ok", self.lead)
        self.ok: dict[str, str] = {}
        self.group_flags: list[str] = []

        self.real = [g for c, g in sorted(self.cmap.items()) if unicodedata.category(chr(c))[0] in "LM"]
        self.text = [self.hold.get(g, g) for g in self.real] + list(self.fold.values())
        self.horned: dict[str, str] = {}  # a key that stands for "ư" -> its glyph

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
        letter_keys = list(self.horned.values()) if "u" in chars else []
        return [self.glyph(c) for c in chars] + [g for (c, _, _), g in self.fold.items() if c in chars] + letter_keys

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

    def front(self) -> None:
        """The stages that find the keys and apply the modifiers."""
        raise NotImplementedError

    def run_glyphs(self) -> list[str]:
        """Every glyph a run can hold while its keys are stand-ins."""
        return [*self.text, *self.key.values(), *self.used.values(), *self.off.values(), *self.esc.values()]

    def gaps(self, start: int = 0, glyphs: str | None = None):
        glyphs = glyphs or cls(self.run_glyphs())
        return (f"{glyphs} " * n for n in range(start, GAP + 1))

    def fold_rules(self, key: str, sources: str, marks: list[str]) -> list[str]:
        """Rules that fold `sources` by the modifier `key`, typed as one of `marks`, later in the run.

        The key stays outside the input, so that it can fold more than one letter.
        """
        befores, _ = MODIFIERS[key]
        glyphs = [self.glyph(c) for c in sources]
        names = []
        for escaped in (False, True):
            name = f"fold{key}{'e' if escaped else ''}_{''.join(dict.fromkeys(sources.lower()))}"
            names.append(self.single(name, {self.glyph(c): self.fold[c, key, escaped] for c in sources}))
        fold, fold_escaped = names
        assert all(c.lower() in befores for c in sources)
        mark = cls([*(self.key[m] for m in marks), *(self.used[m] for m in marks)])
        esc = cls(self.esc[m] for m in marks)
        rules = []
        for gap in self.gaps():
            for source in glyphs:
                rules.append(f"sub {source}' lookup {fold_escaped} {gap}{mark} {esc}")
                rules.append(f"sub {source}' lookup {fold} {gap}{mark}")
        return rules

    def use_stage(self, name: str, lookup: str, folded: list[str], marks: list[str]) -> None:
        """A key is used if it follows a letter it folded, with no other such key between."""
        keys = [self.key[m] for m in marks]
        same = {*keys, *(self.used[m] for m in marks)}
        others = cls(g for g in self.run_glyphs() if g not in same)
        self.stage(name, [f"sub {cls(folded)} {f'{others} ' * n}{one(keys)}' lookup {lookup}" for n in range(GAP + 1)])

    def features(self) -> str:
        letters = cls(self.text)
        digits = cls(self.digits)
        used = cls([*self.used.values(), *self.horned.values()])
        between = self.run_glyphs()
        run = cls(between)
        gaps = self.gaps

        if self.hold:
            self.stage("hold_marks", [f"sub {mark} by {held}" for mark, held in self.hold.items()])
        use = self.front()

        # 4
        tone_keys = cls(self.key[t] for t in self.TONES)
        after_vowel = cls([*self.variants(VOWELS), *(self.used[t] for t in self.TONES)])  # or after an earlier tone
        self.stage("use_tone", [f"sub {after_vowel} {gap}{tone_keys}' lookup {use}" for gap in gaps()])
        # A "0" takes the live tone before it; a second live tone does not count.
        def raise_tones(suffix: str) -> None:
            """Live tone keys become bases: IgnoreMarks then leaves only them and the letters."""
            escaped = [
                f"sub {self.used[t]}' {one(self.esc[e] for e in self.TONES if self.TONES[e] == n)} by {self.live[t, 'e']}"
                for t, n in self.TONES.items()
            ]
            self.stage(f"raise_escaped{suffix}", escaped)
            self.stage(f"raise{suffix}", [f"sub {self.used[t]} by {self.live[t, '']}" for t in self.TONES])

        def lower_tones(suffix: str) -> None:
            self.stage(f"lower{suffix}", [f"sub {glyph} by {self.used[t]}" for (t, _), glyph in self.live.items()])

        live = cls(self.live.values())
        removable = cls(self.live[t, ""] for t in self.TONES)  # not an escaped one
        raise_tones("_keys")
        self.stage("raise_zero", [f"sub {self.key[z]} by {self.zero[z]}" for z in self.ZERO])
        switch_off = self.single("switch_off", {self.live[t, ""]: self.off[t] for t in self.TONES})
        use_zero = self.single("use_zero", {self.zero[z]: self.used[z] for z in self.ZERO})
        zero = one(self.zero.values())
        marked = f"{letters}' "
        self.stage(
            "remove_tone",
            [f"ignore sub {live} {gap}{removable}'" for gap in gaps(0, letters)]
            + [
                f"sub {removable}' lookup {switch_off} {marked * n}{zero}' lookup {use_zero}"
                for n in range(GAP + 1)
            ],
            skip_marks=True,
        )
        unuse = self.single("unuse", {glyph: self.typed[t] for (t, _), glyph in self.live.items()})
        self.stage("second_tone", [f"sub {live} {gap}{live}' lookup {unuse}" for gap in gaps(0, letters)], skip_marks=True)
        lower_tones("_keys")
        self.stage("lower_zero", [f"sub {self.zero[z]} by {self.key[z]}" for z in self.ZERO])
        self.stage("unused_keys", [f"sub {self.key[c]} by {self.typed[c]}" for c in self.typed])

        # 5
        flag = self.insert("add_start", self.start[""], {g: g for g in self.text})
        inside = cls([*between, *self.digits])
        self.stage(
            "start",
            [f"ignore sub {inside} {letters}'"]
            + [f"sub {letters}' lookup {flag} {gap}{used}" for gap in gaps()]
            + [f"sub {glyph}' lookup {flag}" for glyph in self.horned.values()],
        )
        # Only letters separate the flag from the live tone key, however many digits there are.
        raise_tones("_state")
        for t in "12345":
            for escaped in ("", "e"):
                switch = self.single(f"set_tone{escaped}{t}", {self.start[""]: self.start[escaped + t]})
                tone = one(self.live[c, escaped] for c in self.TONES if self.TONES[c] == t)
                self.stage(
                    f"tone{escaped}{t}",
                    [f"sub {self.start['']}' lookup {switch} {gap}{tone}" for gap in gaps(1, letters)],
                    skip_marks=True,
                )
        lower_tones("_state")
        starts = cls(self.start.values())
        end = self.append("add_end", self.end, self.text)
        rules = [f"ignore sub {letters}' {letters}", f"ignore sub {letters}' {digits}"]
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
                    for char, glyph in self.horned.items():
                        mapping[glyph] = self.done(toned("Ư" if char.isupper() else "ư", tone))
                elif kind == "plain":
                    for (char, key, _), glyph in self.fold.items():
                        if char in "uU" and key == "7":
                            mapping[glyph] = self.done(char)
                else:
                    for char, horned in (("o", "ơ"), ("O", "Ơ")):
                        mapping[self.glyph(char)] = self.done(toned(horned, tone))
                lookups[kind, tone] = self.single(f"{kind}{tone}", mapping)
            return lookups[kind, tone]

        def matches(char: str, escapes=(False, True)) -> list[str]:
            """The glyphs that count as `char` of a rime."""
            if char in MODIFIED:
                key, before = MODIFIED[char]
                letter_keys = self.horned.values() if char == "ư" and False in escapes else ()
                return [*(self.fold[c, key, e] for c in (before, before.upper()) for e in escapes), *letter_keys]
            return [self.glyph(char), self.glyph(char.upper())]

        accept = self.single("accept", {g: self.start_ok for g in self.start.values()})
        states = {0: ["", "e1", "e2", "e3", "e4", "e5"], **{t: [str(t)] for t in range(1, 6)}}
        rules = []
        for rime in RIMES:
            # (typed letters, how each renders, whether the key of "ư" is escaped)
            # "" keeps what the letter says.
            patterns = [(rime, [""] * len(rime), (False, True))]
            early = []  # "u7o": the key of "ư" horns the "o" too, unless escaped
            if "ươ" in rime:  # u7o + coda
                early.append((rime.replace("ơ", "o"), [""] * len(rime)))
            if rime == "uơ":  # uo7 or u7o with no coda
                patterns.append(("ươ", ["plain", ""], (False, True)))
                early.append(("ưo", ["plain", ""]))
            for typed, kinds in early:
                horned = list(kinds)
                horned[rime.index("ơ")] = "horn"
                patterns += [(typed, horned, (False,)), (typed, kinds, (True,))]
            for typed, kinds, u_escapes in patterns:
                for tone, names in states.items():
                    if rime.endswith(STOPS) and tone in (2, 3, 4):
                        continue
                    body = [f"{cls(self.start[n] for n in names)}' lookup {accept}", f"{cls(groups[rime])}'"]
                    for i, (char, kind) in enumerate(zip(typed, kinds)):
                        applied = tone if i == tone_index(rime) else 0
                        if kind == "plain":
                            name = lookup("plain", 0)
                        else:
                            name = lookup(kind or "apply", applied)
                        glyphs = matches(char, u_escapes if char == "ư" else (False, True))
                        if kind == "plain":  # only a typed "u" shows as "u"
                            glyphs = [g for g in glyphs if g not in self.horned.values()]
                        body.append(f"{cls(glyphs)}' lookup {name}")
                    rules.append(f"sub {' '.join(body)} {self.end}'")
        d = cls(matches("đ"))
        rules.append(f"sub {self.start['']}' lookup {accept} {d}' lookup {lookup('apply', 0)} {self.end}'")
        self.stage("rime", rules, skip_marks=True)

    def finish_stages(self) -> None:
        """Stages 8 to 10."""
        pending = {flag: self.gone_ok for flag in [self.end, *self.used.values(), *self.off.values()]}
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
        # A key may follow literal ones: Telex "d" reaches back past them.
        literal = cls(self.esc.values())
        self.stage(
            "propagate",
            [f"sub {cls(done)} {f'{literal} ' * n}{cls(pending)}' lookup {finish}" for n in range(GAP + 1)],
        )
        self.stage("cleanup", [f"sub {a} by {b}" for a, b in self.cleanup.items()])
        self.ligate_stages()

    def ligate_stages(self) -> None:
        """Stage 10. A flag or a consumed key leaves no glyph, so it gets no letter-spacing."""
        lead, gone = self.lead, self.gone
        self.stage("join_lead", [f"sub {lead} {g} by {g}" for g in self.real] + [f"sub {lead} {lead} {g} by {g}" for g in self.real])
        # Keys removed with "0" add up, so two passes: up to 64 stand together.
        for pass_ in (1, 2):
            self.stage(f"collapse{pass_}", [f"sub {' '.join([gone] * n)} by {gone}" for n in range(2, 9)])
        self.stage("join_gone", [f"sub {g} {gone} by {g}" for g in self.real])



def add_glyphs(font: TTFont, rules: Engine) -> None:
    order = font.getGlyphOrder()
    classes = font["GDEF"].table.GlyphClassDef.classDefs
    for name, glyph_class in [(n, 3) for n in rules.marks] + [(n, 1) for n in rules.bases]:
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


def rename(font: TTFont, family: str, name: str) -> None:
    names = font["name"]
    version = names.getDebugName(5).split(";")[0].removeprefix("Version ")
    for name_id, value in {1: family, 3: f"{version};{name}", 4: f"{family} Regular", 6: name}.items():
        names.removeNames(nameID=name_id)
        names.setName(value, name_id, 3, 1, 0x409)


def build_font(engine: type[Engine], family: str, name: str, out: Path) -> Path:
    """Write `name`.ttf and .woff2 into `out`; return the TTF."""
    font = TTFont(BASE, recalcTimestamp=False)
    font.ensureDecompiled()
    rules = engine(font)
    fea = rules.features()
    add_glyphs(font, rules)
    prepend_ccmp(font, fea)
    rename(font, family, name)
    del font["DSIG"]
    font["OS/2"].usMaxContext = maxCtxFont(font)

    out.mkdir(exist_ok=True)
    path = out / f"{name}.ttf"
    font.save(path)
    font.flavor = "woff2"
    font.save(out / f"{name}.woff2")
    return path
