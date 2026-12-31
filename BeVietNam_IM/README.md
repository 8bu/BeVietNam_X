# BeVietNam_IM.tff: VNI

Be Vietnam Pro that renders VNI typing as Vietnamese: `Xin chao2 tam5 biet65` shows as
`Xin chào tạm biệt`. The conversion is in OpenType shaping only. Only unaccented ASCII letters
convert: `Viê5t` stays as typed. See [SPEC.md](SPEC.md).

## Build

```sh
uv sync
uv run python build.py   # dist/BeVietNam_VNI-Regular.ttf and .woff2, plus the demo page
```

## Demo

`dist/` is a static site. To open it from an iPhone or another computer on the same network:

```sh
python3 -m http.server 8000 --bind 0.0.0.0 -d dist
ipconfig getifaddr en0   # macOS: the address; open http://<address>:8000/
```

It runs until you press Ctrl-C.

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
| `demo/index.html` | The demo page; the build copies it, the logos and the styles into `dist/` |
| `demo/logo/` | Wordmark and favicon, drawn by `demo/make_logo.py` from the Bold in `demo/vendor/logo-font/` |
| `demo/vendor/basecoat/` | Page styles, written by `scripts/vendor-ui.sh` (needs Node) |
| `tests/` | Reference, HarfBuzz, browser and demo tests |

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
