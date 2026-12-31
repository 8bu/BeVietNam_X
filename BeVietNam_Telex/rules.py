"""BeVietNam IM BeTelex: the letter keys.

A letter is a key only where it can have an effect: a tone letter after a vowel, a
second "a", "e" or "o" anywhere later in the run, a second "d" in a run that starts
with "d", and "w". A doubled key is an escape; so is a third "a", "e", "o" or "d".

- "w" folds the vowels before it (ă ơ ư). With none to fold, it is the letter "ư".
- The second "o" of "oao" and "oeo" is a letter.
- "ooo" before "c" or "ng" is the "oo" of "soóc" and "xoong".
- "ww" with nothing to fold is an ordinary "w".
"""

from pathlib import Path

from shared.fontbuild import GAP, Engine, build_font, cls, one

FAMILY = "BeVietNam IM BeTelex"
NAME = "BeVietNam_IM_BeTelex-Regular"

TONE_LETTERS = {"s": "1", "f": "2", "r": "3", "x": "4", "j": "5"}
DOUBLED = {"a": "6", "e": "6", "o": "6", "d": "9"}  # letter -> modifier it is, typed twice
LETTERS = "sfrxjzaeodw"


def both(chars: str) -> str:
    return chars + chars.upper()


class Telex(Engine):
    KEYS = both(LETTERS)
    TONES = {c: TONE_LETTERS[c.lower()] for c in both("sfrxj")}
    ZERO = both("z")

    def __init__(self, font):
        super().__init__(font)
        for w in "wW":
            self.horned[w] = self.new(f"{self.glyph(w)}.u", self.glyph(w))
        # "ww" with nothing to fold: a letter that no syllable holds.
        self.plain_w = {w: self.new(f"{self.glyph(w)}.lit", self.glyph(w)) for w in "wW"}
        self.text += [*self.horned.values(), *self.plain_w.values()]

    def of(self, stand_ins: dict[str, str], letters: str) -> list[str]:
        """The stand-ins of some keys, both cases."""
        return [stand_ins[c] for c in both(letters)]

    def front(self) -> str:
        to_key = self.single("to_key", {self.typed[c]: self.key[c] for c in self.KEYS})
        to_esc = self.single("to_esc", {self.typed[c]: self.esc[c] for c in self.KEYS})
        use = self.single("use", {self.key[c]: self.used[c] for c in self.KEYS})
        self.classify(to_key, to_esc)
        self.double_o()

        for letter, key in DOUBLED.items():
            self.double_stage(letter, key)
        doubled = "".join(both(c) for c in DOUBLED)
        self.stage("use_doubled", [f"sub {self.key[c]} by {self.used[c]}" for c in doubled])
        self.w_stages(use)
        # An escaped "z" hides even with no tone to remove.
        self.stage(
            "escaped_zero",
            [f"sub {self.key[z]}' {cls(self.of(self.esc, 'z'))} by {self.used[z]}" for z in self.ZERO],
        )
        return use

    def classify(self, to_key: str, to_esc: str) -> None:
        """One pass from left to right: each rule sees what the letters before it became."""
        run = [*self.text, *self.key.values(), *self.esc.values()]
        any_of = cls(run)
        tones = cls(self.of(self.typed, "sfrxjz"))
        tone_keys = cls(self.of(self.key, "sfrxjz"))
        vowels = cls(
            [*(self.glyph(c) for c in both("aeiouyw")), *self.of(self.key, "aeow"), *self.of(self.esc, "aeow")]
        )
        rules = []
        # A tone right after "ooo" still counts, if the "oo" rime goes on.
        o_key, o_esc = cls(self.of(self.key, "o")), cls(self.of(self.esc, "o"))
        for tail in self.oo_tails(cls(self.of(self.typed, "sfrxjzd"))):
            rules += [
                f"sub {o_key} {f'{tone_keys} ' * n}{o_esc} {tones}' lookup {to_key} {tail}" for n in range(GAP + 1)
            ]
        # Keys right after an escape are literal.
        rules.append(f"sub {cls(self.esc.values())} {cls(self.of(self.typed, 'sfrxjzw'))}' lookup {to_esc}")
        for c in LETTERS:
            typed, key, esc = (cls(self.of(stand_ins, c)) for stand_ins in (self.typed, self.key, self.esc))
            rules.append(f"sub {esc} {typed}' lookup {to_esc}")
            rules.append(f"sub {key} {typed}' lookup {to_esc}")
        rules += [f"sub {vowels} {f'{any_of} ' * n}{tones}' lookup {to_key}" for n in range(GAP + 1)]
        # A later "a", "e" or "o" is the key of the one before it, a third one its escape.
        # The second "o" of "oao" and "oeo" is a letter.
        o_forms = {g for stand_ins in (self.typed, self.key, self.esc) for g in self.of(stand_ins, "o")}
        unfolded = cls(g for g in [*self.key.values(), *self.esc.values()] if g not in o_forms)
        o, glide = cls(self.of(self.typed, "o")), cls(self.of(self.typed, "ae"))
        rules += [
            f"ignore sub {o} {f'{unfolded} ' * a}{glide} {f'{unfolded} ' * b}{o}'"
            for a in range(GAP + 1)
            for b in range(GAP + 1 - a)
        ]
        for c in "aeo":
            typed, key = cls(self.of(self.typed, c)), cls(self.of(self.key, c))
            forms = {g for stand_ins in (self.typed, self.key, self.esc) for g in self.of(stand_ins, c)}
            others = cls(g for g in run if g not in forms)
            for n in range(GAP + 1):
                gap = f"{others} " * n
                rules.append(f"sub {key} {gap}{typed}' lookup {to_esc}")
                rules.append(f"sub {typed} {gap}{typed}' lookup {to_key}")
        # A later "d" in a run that starts with "d" is the key, a third one its escape.
        d, d_key = cls(self.of(self.typed, "d")), cls(self.of(self.key, "d"))
        d_glyphs = {g for stand_ins in (self.typed, self.key, self.esc) for g in self.of(stand_ins, "d")}
        others = cls(g for g in run if g not in d_glyphs)
        inside = cls([*run, *self.digits])
        for n in range(GAP + 1):
            gap = f"{others} " * n
            rules.append(f"sub {d_key} {gap}{d}' lookup {to_esc}")
            rules.append(f"ignore sub {inside} {d} {gap}{d}'")
            rules.append(f"sub {d} {gap}{d}' lookup {to_key}")
        rules.append(f"sub {cls(self.of(self.typed, 'w'))}' lookup {to_key}")
        self.stage("classify", rules)

    def double_stage(self, letter: str, key: str) -> None:
        """Fold a letter by the same letter typed anywhere after it, with none between."""
        typed = self.of(self.typed, letter)
        sources = cls(typed)
        mark, esc = cls(self.of(self.key, letter)), cls(self.of(self.esc, letter))
        fold, fold_escaped = (
            self.single(
                f"fold{letter}{'e' if escaped else ''}",
                {self.typed[c]: self.fold[c, key, escaped] for c in both(letter)},
            )
            for escaped in (False, True)
        )
        between = cls(g for g in self.run_glyphs() if g not in typed)
        # The escape comes anywhere after the key.
        rules = [
            f"sub {sources}' lookup {fold_escaped} {before}{mark} {after}{esc}"
            for n, before in enumerate(self.gaps(0, between))
            for after in self.gaps(0, between)
            if after.count("[") + n <= GAP
        ]
        rules += [f"sub {sources}' lookup {fold} {gap}{mark}" for gap in self.gaps(0, between)]
        self.stage(f"double_{letter}", rules)

    def oo_tails(self, gap_key: str, room: int = GAP) -> list[str]:
        """What follows the "oo" of an "oo" rime: its coda, maybe after up to `room` tone or "d" keys."""
        c, n, g = (cls(self.glyph(x) for x in both(letter)) for letter in "cng")
        gap = lambda count: f"{gap_key} " * count
        return [f"{gap(a)}{c}" for a in range(room + 1)] + [
            f"{gap(a)}{n} {gap(b)}{g}" for a in range(room + 1) for b in range(room + 1 - a)
        ]

    def double_o(self) -> None:
        """In "ooo" + coda the second "o" is consumed and the third is a letter."""
        consume = self.single("oo_use", {self.key[o]: self.used[o] for o in "oO"})
        letter = self.single("oo_letter", {self.esc[o]: self.typed[o] for o in "oO"})
        o_key, o_esc = cls(self.of(self.key, "o")), cls(self.of(self.esc, "o"))
        tone_key = cls(self.of(self.key, "sfrxjz"))
        coda_gap = cls([*self.of(self.key, "sfrxjzd"), *self.of(self.esc, "sfrxjzd")])
        rules = [
            f"sub {o_key}' lookup {consume} {f"{tone_key}' " * between}{o_esc}' lookup {letter} {tail}"
            for between in range(GAP + 1)
            for tail in self.oo_tails(coda_gap, GAP - between)
        ]
        self.stage("double_oo_rime", rules)

    def w_stages(self, use: str) -> None:
        marks = ["w", "W"]
        pressed = cls([*self.key.values(), *self.used.values(), *self.esc.values()])
        presses = [f"{pressed} " * n for n in range(GAP + 1)]
        u = cls(self.variants("u"))
        q = cls(self.glyph(c) for c in both("q"))
        # "a" after "u" is left alone, as in "ưa"; not in "quă".
        breve = self.fold_rules("8", both("a"), marks)
        q_first = []
        for escaped in (False, True):
            name = f"fold8{'e' if escaped else ''}_a"
            after = f" {cls(self.of(self.esc, 'w'))}" if escaped else ""
            sources = cls(self.glyph(c) for c in both("a"))
            keys = cls([*self.of(self.key, "w"), *self.of(self.used, "w")])
            q_first += [
                f"sub {q} {a}{u} {b}{sources}' lookup {name} {gap}{keys}{after}"
                for a in presses[:3]
                for b in presses[:3]
                for gap in self.gaps()
            ]
        q_first.sort(key=lambda rule: not rule.endswith(cls(self.of(self.esc, "w"))))
        ignore_ua = [f"ignore sub {u} {p}{cls(self.glyph(c) for c in both('a'))}'" for p in presses]
        self.stage("breve", q_first + ignore_ua + breve)

        # "o" before "a" is left alone, as in "oă"; so is the "u" of "qu", "uu" and "ou".
        a_after = cls(self.variants("a"))
        o = cls(self.glyph(c) for c in both("o"))
        u_typed = cls(self.glyph(c) for c in both("u"))
        ignores = [f"ignore sub {o}' {p}{a_after}" for p in presses]
        ignores += [f"ignore sub {cls(self.variants('quo'))} {p}{u_typed}'" for p in presses]
        self.stage("horn", ignores + self.fold_rules("7", both("ou"), marks))

        folded = [g for (_, k, _), g in self.fold.items() if k in "78"]
        self.use_stage("use_w", use, folded, marks)

        # What is left of "w": "ww" is an ordinary "w", and a lone one is "ư".
        w_key, w_esc = cls(self.of(self.key, "w")), cls(self.of(self.esc, "w"))
        rules = [f"ignore sub {w_key}' {w_esc} {w_esc}"]
        # Not in a run with a digit, a Vietnamese letter or a mark: it stays as typed.
        ascii_letters = {self.glyph(c) for c in self.letters}
        foreign = cls([*(self.hold.get(g, g) for g in self.real if g not in ascii_letters), *self.digits])
        in_run = cls([*self.run_glyphs(), *self.digits])
        for gap in self.gaps(0, in_run):
            rules += [f"ignore sub {foreign} {gap}{w_key}' {w_esc}", f"ignore sub {w_key}' {w_esc} {gap}{foreign}"]
        rules += [f"sub {self.key[k]}' {self.esc[e]}' by {self.plain_w[e]}" for k in marks for e in marks]
        self.stage("plain_w", rules)
        lone = self.single("horned", {self.key[w]: self.horned[w] for w in marks})
        self.stage("lone_w", [f"ignore sub {w_key}' {w_esc}", f"sub {w_key}' lookup {lone}"])


def build(out: Path) -> Path:
    return build_font(Telex, FAMILY, NAME, out)
