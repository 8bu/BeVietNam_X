# BeVietNam IM BeVNI

Be Vietnam Pro that renders VNI typing as Vietnamese: `Xin chao2 tam5 biet65` shows as
`Xin chào tạm biệt`. The conversion is in OpenType shaping only. Only unaccented ASCII letters
convert: `Viê5t` stays as typed. See [SPEC.md](SPEC.md).

Build, demo and tests are at the [root](../README.md). Font: `dist/BeVietNam_IM_BeVNI-Regular.ttf`
and `.woff2`.

| File | Content |
| :--- | :--- |
| `rules.py` | The VNI keys, on top of `shared/fontbuild.py` |
| `vni.py` | Reference `vni(text)`: what a text must render as |
| `tests/` | Reference, HarfBuzz and browser tests |

## Rules beyond the spec

- A tone key may stand anywhere after the first vowel letter (`qu1a` is `quá`, `gi2a` is `già`).
- `0` removes the tone: `toa1n0` is `toan`. A new tone key then applies: `toa1n02` is `toàn`.
- A stop coda without a tone converts (`bie6t` shows `biêt` on the way to `biệt`).
- `Đắk`, `Lắk` and `Kạn` convert, though the spelling is irregular.
- A doubled `1`–`9` is an escape anywhere in the word (`A110` is `A10`, `cha22o` is `cha2o`).

## Limits

- Copy, search and form submission give the typed text, not what you see.
- Some codes are also valid input: `A4` shows `Ã`, `A10` shows `A`.
- A key more than 10 glyphs after its letter, past a long stretch of literal digits, has no
  effect: the word stays as typed.
- Invisible characters inside a word (zero-width space or joiner, soft hyphen) have no defined
  result: the shaper skips them in its own way.
- A hidden key ligates into its letter, so a browser places the caret inside that letter's width.
