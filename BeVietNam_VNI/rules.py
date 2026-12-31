"""BeVietNam IM BeVNI: the digit keys.

A digit after a letter is a key, and a doubled digit is an escape.
"""

from pathlib import Path

from shared.fontbuild import GAP, MODIFIERS, Engine, build_font, cls

FAMILY = "BeVietNam IM BeVNI"
NAME = "BeVietNam_IM_BeVNI-Regular"
DIGITS = "0123456789"


class Vni(Engine):
    KEYS = DIGITS
    TONES = {t: t for t in "12345"}
    ZERO = "0"

    def front(self) -> str:
        digits = cls(self.typed.values())
        escapes = cls(self.esc.values())
        to_key = self.single("to_key", {self.typed[d]: self.key[d] for d in DIGITS})
        to_esc = self.single("to_esc", {self.key[d]: self.esc[d] for d in DIGITS})
        use = self.single("use", {self.key[d]: self.used[d] for d in DIGITS})

        self.stage("keys", [f"sub {cls([*self.text, *self.key.values()])} {digits}' lookup {to_key}"])
        self.stage("escape", [f"sub {self.key[d]} {self.key[d]}' by {self.esc[d]}" for d in "123456789"])
        self.stage("after_escape", [f"sub {escapes} {cls(self.key.values())}' lookup {to_esc}"])

        for key, (befores, _) in MODIFIERS.items():
            rules = []
            if key == "7":  # the "u" of "qu", "uu" and "ou" stays plain
                before = cls(self.variants("quo"))
                u = cls([self.glyph("u"), self.glyph("U")])
                pressed = cls([*self.key.values(), *self.used.values(), *self.esc.values()])
                rules += [f"ignore sub {before} {f'{pressed} ' * n}{u}'" for n in range(GAP)]
            self.stage(f"modify{key}", rules + self.fold_rules(key, befores + befores.upper(), [key]))
            self.use_stage(f"use{key}", use, [g for (_, k, _), g in self.fold.items() if k == key], [key])
        self.stage("unused_modifiers", [f"sub {self.key[d]} by {self.typed[d]}" for d in MODIFIERS])
        return use


def build(out: Path) -> Path:
    return build_font(Vni, FAMILY, NAME, out)
