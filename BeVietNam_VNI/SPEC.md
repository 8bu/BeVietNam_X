# BeVietNam IM BeVNI: spec

Source: [BRIEF.md](../BRIEF.md). Order of work: **VNI first**, Telex second. This document covers VNI.

## Decisions

- One font file per typing method: `BeVietNam_IM_BeVNI-Regular.ttf` and `.woff2`. Internal family name: `BeVietNam IM BeVNI`. The `.tff` ending is branding only.
- Convert a run only when the result is a valid Vietnamese syllable. All other text renders unchanged.
- A key typed twice stays literal, anywhere in the word: the first one hides, the second one shows (`a11` renders `a1`, `d99` renders `d9`, `cha22o` renders `cha2o`, `d99ang` renders `d9ang`). The digits right after it show too.
- Traditional tone placement (`hòa`, `thúy`, `khỏe`; but `hoàn`, `thuở`), as the Unikey default.
- Regular weight only.
- Conversion is in OpenType shaping only. No JavaScript converts text.

## VNI keys

| Key | Effect |
| :--- | :--- |
| 1 2 3 4 5 | sắc, huyền, hỏi, ngã, nặng |
| 6 | â ê ô |
| 7 | ơ ư (`uo7` gives ươ; with no coda, uơ) |
| 8 | ă |
| 9 | đ |
| 0 | removes the tone; a tone key after it applies (`ban102` renders `bàn`) |

- A key works directly after its letter and also later in the same syllable: `cha2o` = `chao2`, `bie65t` = `biet65` = `biet56`, `d9ang` = `dang9`.
- Upper and lower case, including all capitals (`VIE65T` renders `VIỆT`).
- A syllable is bounded by any character that is not a key digit, or a letter or combining mark of Be Vietnam Pro. So a character that the font does not have is a boundary too (`a1中` renders `á中`). Invisible characters (zero-width space and joiners, soft hyphen) are outside this rule: a shaper may skip them. A syllable inside a longer run does not convert.
- Only unaccented ASCII letters convert. A word that already has a Vietnamese letter or a combining mark stays as typed (`Viê5t`).
- With no coda, `uo7` is uơ and converts only in real words: `huơ`, `khuơ`, `thuơ`, `thuở` (also typed `thu7o3`), and `quơ`. Others stay as typed (`muo7`).
- A syllable with coda `c ch p t` takes only sắc or nặng; other tones stay literal (`biet2`).
- Accepted limit: some text is also valid input (`A4` renders `Ã`). Escape with the doubled key.

## Build

- Base: `BeVietnamPro-Regular.ttf` from `bettergui/BeVietnamPro`, vendored in `shared/vendor/` with the upstream commit recorded. Keep the copyright notice and OFL 1.1.
- Python with `uv`, `fontTools`, `uharfbuzz`, `pytest`, `pytest-xdist`.
- Put the rules in `ccmp` for `DFLT` and `latn`, so that they stay active with letter spacing and with `liga`/`calt` off.
- Keep the upstream GSUB and GPOS behaviour and kerning for text that does not convert.
- A consumed key leaves no glyph: ligate it into the glyph before it (GSUB ligature). CSS `letter-spacing` must not open a gap inside a converted word; test this.

## Test

- A reference function in Python, `vni(word) -> str`, defines the expected result. Write it from this spec, independently of the font rules.
- The font test shapes text with HarfBuzz, maps glyphs back to characters, drops the empty glyphs, and compares with `vni(word)`.
- Cover every valid syllable (onset × nucleus × coda × tone) in each supported key order, in lower case, capitalised and upper case.
- Cover literal text: numbers, years, `mp3`, `abc1`, English words, punctuation, URLs, invalid combinations, and doubled keys.
- The brief examples: `Xin chao2 tam5 biet65` and `Xin cha2o ta5m bie65t` both render `Xin chào tạm biệt`.
- Check Chromium, WebKit and Firefox with Playwright, including a `<textarea>` with live typing.

## Demo

A static page, local only: one column with font downloads, a large textarea in the VNI font that the user types into, directly under it a quiet read-only preview of the typed keys in the ordinary Be Vietnam Pro, and example phrases. It copies the typed text into the preview, unchanged. It must work on an iPhone, with both texts visible above the keyboard.

## Not in this stage

Telex, other weights, italic, publishing, a GitHub remote, a CDN.
