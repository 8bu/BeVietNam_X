# <img src="demo/logo/wordmark.svg" alt="BeVietNam X" width="320">

[![Release](https://img.shields.io/github/v/release/8bu/BeVietNam_X)](https://github.com/8bu/BeVietNam_X/releases/latest)
[![GitHub repository](https://img.shields.io/badge/GitHub-8bu%2FBeVietNam__X-181717?logo=github)](https://github.com/8bu/BeVietNam_X)
[![GitHub stars](https://img.shields.io/github/stars/8bu/BeVietNam_X)](https://github.com/8bu/BeVietNam_X/stargazers)
[![Code: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE)
[![Fonts: OFL 1.1](https://img.shields.io/badge/fonts-OFL%201.1-blue)](OFL.txt)
[![By 8bu.dev](https://img.shields.io/badge/by-8bu.dev-18181b)](https://8bu.dev)

Vietnamese font experiments.

The first one is a Vietnamese input method inside a typeface: you type VNI or Telex keys and the font shows Vietnamese. No input method or script converts the text, and the characters stay as you typed them.

**[Try it in the playground: 8bu.dev/bvnx](https://8bu.dev/bvnx/)**

<img src="assets/before-after.png" alt="VNI and Telex keys next to the Vietnamese that the fonts show for them, for example Xin chao2 tam5 biet65 shown as Xin chào tạm biệt" width="739">

## Quick start

### CDN

Link the stylesheet and set the font family:

<!-- x-release-please-start-version -->

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/8bu/BeVietNam_X@dist-v0.1.0/dist/bevietnam-x.css">
<p style="font-family: 'BeVietNam IM BeVNI'">Xin chao2 tam5 biet65</p>
<p style="font-family: 'BeVietNam IM BeTelex'">Xin chaof tamj bieetj</p>
```

<!-- x-release-please-end -->

The stylesheet holds the `@font-face` rules of both fonts. A `dist-vX.Y.Z` tag never changes.

### Download

<!-- x-release-please-start-version -->

From the [v0.1.0 release](https://github.com/8bu/BeVietNam_X/releases/tag/v0.1.0):

| Font | Desktop | Web |
| :--- | :--- | :--- |
| BeVietNam IM BeVNI | [TTF](https://github.com/8bu/BeVietNam_X/releases/download/v0.1.0/BeVietNam_IM_BeVNI-Regular.ttf) | [WOFF2](https://github.com/8bu/BeVietNam_X/releases/download/v0.1.0/BeVietNam_IM_BeVNI-Regular.woff2) |
| BeVietNam IM BeTelex | [TTF](https://github.com/8bu/BeVietNam_X/releases/download/v0.1.0/BeVietNam_IM_BeTelex-Regular.ttf) | [WOFF2](https://github.com/8bu/BeVietNam_X/releases/download/v0.1.0/BeVietNam_IM_BeTelex-Regular.woff2) |

The CSS for both is [bevietnam-x.css](https://github.com/8bu/BeVietNam_X/releases/download/v0.1.0/bevietnam-x.css); keep it beside the font files. Keep [OFL.txt](https://github.com/8bu/BeVietNam_X/releases/download/v0.1.0/OFL.txt) with the fonts when you share them.

<!-- x-release-please-end -->

## How it works

Each font is [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro) with more OpenType substitution (GSUB) rules, in the `ccmp` feature, so they stay active with letter spacing and with ligatures turned off. The rules:

1. Read the keys of a run of letters.
2. Change it only if the result is a valid Vietnamese syllable. If not, every glyph goes back to what was typed.
3. Put the marks on the letters, with traditional tone placement (`hòa`, `thúy`, `khỏe`), and join each used key to a letter, so that it takes no space.

[`shared/fontbuild.py`](shared/fontbuild.py) describes the stages. For each method, a Python reference function written from its spec says what a word must render as, and the tests compare the fonts with it: shaped with HarfBuzz, and drawn by Chromium, Firefox and WebKit.

## What converts

| To get | VNI | Telex |
| :--- | :--- | :--- |
| sắc, huyền, hỏi, ngã, nặng | `1` `2` `3` `4` `5` | `s` `f` `r` `x` `j` |
| remove the tone | `0` | `z` |
| â ê ô | `6` | `aa` `ee` `oo` |
| ơ ư | `7` | `ow` `uw`, or `w` alone for ư |
| ă | `8` | `aw` |
| đ | `9` | `dd` |

A key may follow its letter directly or come later in the syllable: `cha2o` and `chao2` are `chào`, `bieetj` and `bieejt` are `biệt`. Upper case works, also in all capitals. A doubled key is an escape: `a11` shows `a1`, `ass` shows `as`.

The full rules are in the [VNI spec](BeVietNam_VNI/SPEC.md) and the [Telex spec](BeVietNam_Telex/SPEC.md), with more cases in the [VNI](BeVietNam_VNI/README.md) and [Telex](BeVietNam_Telex/README.md) READMEs.

### Limits

- The font changes only how text looks. Copy, search and form submission give the typed keys.
- Some codes are also ordinary text: in VNI, `A4` shows `Ã`. In Telex many English words are valid input: `is` shows `í`, `data` shows `dât`, `pass` shows `pas`. Set such text in an ordinary font; the [Telex README](BeVietNam_Telex/README.md#english-words-that-are-also-telex) lists the common ones.
- A word that already has a Vietnamese letter or a combining mark stays as typed.
- A key more than 10 glyphs after its letter has no effect.
- A used key joins its letter, so a browser places the caret inside that letter's width.
- Regular weight only.

## Fonts

| Font | What it does | Example | Status |
| :--- | :--- | :--- | :--- |
| [BeVietNam IM BeVNI](BeVietNam_VNI/README.md) | VNI keys show as Vietnamese | `Xin chao2 tam5 biet65` | Released |
| [BeVietNam IM BeTelex](BeVietNam_Telex/README.md) | Telex keys show as Vietnamese | `Xin chaof tamj bieetj` | Released |
| BeVietNam Chat | Turns chat slang into standard Vietnamese | | Coming soon |
| BeVietNam Yahoo | Decodes the Y2K Yahoo teencode of the 8x/9x generation into standard Vietnamese | | Coming soon |

## Roadmap

- **BeVietNam IM** (VNI and Telex): done.
- **BeVietNam Chat**: coming soon.
- **BeVietNam Yahoo**: coming soon.

## Development

You need [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/8bu/BeVietNam_X.git
cd BeVietNam_X
uv sync
uv run python build.py   # both fonts, the CSS and the playground, in dist/
python3 -m http.server -d dist 8000   # the playground, at http://localhost:8000/
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) to run the tests and send a change. Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Releases

CI runs [release-please](https://github.com/googleapis/release-please) on every push to `main`, and builds nothing. The build stays on the maintainer's machine, with `gh` logged in.

1. CI opens or updates the release pull request with the next version and the changelog.
2. Merge that pull request. CI creates the tag `vX.Y.Z` and the GitHub Release.
3. `scripts/publish.sh` builds and tests the tag, uploads the fonts, the CSS and licences to the release, and pushes the tag `dist-vX.Y.Z` with `dist/` for jsDelivr. It only says what it would do; `--yes` does it.

After step 3, run `uv run python build.py` and deploy `dist/` again: **CSS** in the playground then points at the new `dist-vX.Y.Z` on jsDelivr, for as long as the fonts are those of that release.

## Licences

The source code is under the MIT License, Copyright (c) 2026 8bu.dev ([LICENSE](LICENSE)). That licence does not cover the fonts or the third-party files below.

The built fonts are modified versions of [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro), Copyright 2021 The Be Vietnam Pro Project Authors, and are under the SIL Open Font License 1.1 only ([OFL.txt](OFL.txt)). Thank you to its authors: these experiments are built on their typeface.

The playground's controls are Basecoat UI ([demo/vendor/basecoat/LICENSE.md](demo/vendor/basecoat/LICENSE.md)).

Made by [8bu.dev](https://8bu.dev).
