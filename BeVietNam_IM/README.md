# BeVietNam_IM.tff: VNI

Be Vietnam Pro that renders VNI typing as Vietnamese: `Xin chao2 tam5 biet65` shows as
`Xin chào tạm biệt`. The conversion is in OpenType shaping only. See [SPEC.md](SPEC.md).

## Build

```sh
uv sync
uv run python build.py   # dist/BeVietNam_VNI-Regular.ttf and .woff2
```

## Test

```sh
uv run playwright install chromium webkit firefox   # once
uv run pytest -n 4
```

## Files

| File | Content |
| :--- | :--- |
| `syllables.py` | Valid onset and rime pairs, used by the two files below |
| `vni.py` | Reference `vni(text)`: what a text must render as |
| `build.py` | Adds the GSUB rules to the vendored base font |
| `tests/` | Reference, HarfBuzz and browser tests |

## Rules beyond the spec

- A tone key may stand anywhere after the first vowel letter (`qu1a` is `quá`, `gi2a` is `già`).
- `0` removes the tone: `toa1n0` is `toan`.
- A stop coda without a tone converts (`bie6t` shows `biêt` on the way to `biệt`).
- `Đắk`, `Lắk` and `Kạn` convert, though the spelling is irregular.
- A doubled `1`–`9` is an escape when only digits follow it in the word (`A110` is `A10`).

## Limits

- Copy, search and form submission give the typed text, not what you see.
- Some codes are also valid input: `A4` shows `Ã`, `A10` shows `A`.
- A hidden key ligates into its letter, so a browser places the caret inside that letter's width.
