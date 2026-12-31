# BeVietNam_X

Monorepo for the BeVietNam font family: Vietnamese input methods as fonts. You type VNI or
Telex keys, the font shows Vietnamese. The conversion is in OpenType shaping only, and the text
stays as typed. The fonts are derived from [Be Vietnam Pro](https://github.com/bettergui/BeVietnamPro)
(SIL OFL 1.1, see [OFL.txt](OFL.txt)). See the [brief](BRIEF.md).

**Playground: <https://8bu.dev/bvnx/>**

| Package | Font | Example |
| :--- | :--- | :--- |
| [BeVietNam_VNI](BeVietNam_VNI/README.md) | BeVietNam IM BeVNI | `Xin chao2 tam5 biet65` |
| [BeVietNam_Telex](BeVietNam_Telex/README.md) | BeVietNam IM BeTelex | `Xin chaof tamj bieetj` |

Planned, not built yet:

| Font | What it does |
| :--- | :--- |
| BeVietNam Chat | Turns chat slang into standard Vietnamese |
| BeVietNam Yahoo | Decodes the Y2K Yahoo teencode of the 8x/9x generation into standard Vietnamese |

## Use the fonts

### CDN

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/8bu/BeVietNam_X@dist-v0.1.0/dist/bevietnam-x.css">
<p style="font-family: 'BeVietNam IM BeVNI'">Xin chao2 tam5 biet65</p>
```

A `dist-vX.Y.Z` tag never changes. It exists once that version is published. The stylesheet holds the
`@font-face` rules of both fonts.

### Download

The [latest release](https://github.com/8bu/BeVietNam_X/releases/latest) has the TTF and WOFF2 files,
the CSS and the licences. The [playground](https://8bu.dev/bvnx/) offers the selected font too.

## Build

```sh
uv sync
uv run python build.py   # both fonts (.ttf, .woff2), the CSS and the demo site into dist/
```

## Demo

`dist/` is a static site, deployed at <https://8bu.dev/bvnx/>; its URLs are relative, so it works under any path. Its page shows either font, with a VNI / Telex switch in the typing box.
The page also detects the method from the typed words: it switches by itself only on two clear words and
nothing else, and hints otherwise. It only picks the font and never changes the text. The English words
that are also Telex are in `demo/english.txt`, written by `uv run python -m scripts.english-words`. To serve it on the LAN and open it from an iPhone or another
computer on the same network:

```sh
python3 -m http.server 8000 --bind 0.0.0.0 -d dist
ipconfig getifaddr en0   # macOS: the address; open http://<address>:8000/
```

It runs until you press Ctrl-C.

The page offers the selected font as TTF and WOFF2, and the CSS that uses it. That CSS points at
jsDelivr when the repository has a `dist-v<version>` tag, and at the file beside it otherwise.
PostHog counts use on `8bu.dev` only, and never gets the typed text.

## Test

```sh
uv run playwright install chromium webkit firefox   # once
uv run pytest -n 4
```

## Layout

| Path | Content |
| :--- | :--- |
| `BeVietNam_VNI/`, `BeVietNam_Telex/` | One package each: spec, font rules, reference function, tests |
| `shared/syllables.py` | Valid onset and rime pairs |
| `shared/fontbuild.py` | The GSUB engine that both fonts use, and the assembly of a font file |
| `shared/reference.py` | What the two reference functions share |
| `shared/testing.py`, `shared/*_tests.py` | Test tools and the tests that every font passes |
| `shared/vendor/` | The vendored base font |
| `demo/` | The demo page and its test. The build copies the page, the logos and the styles into `dist/` |
| `demo/logo/` | Wordmark and favicon, drawn by `demo/make_logo.py` |
| `demo/vendor/basecoat/` | Page styles, written by `scripts/vendor-ui.sh` (needs Node) |
| `bevietnam-x.css` | The `@font-face` rules that are published with the fonts |
| `scripts/publish.sh` | Publishes a release: files and CDN ref |

## Releases

CI runs [release-please](https://github.com/googleapis/release-please) on every push to `main`, and
builds nothing. The build stays on the maintainer's machine, with `gh` logged in.

1. CI opens or updates the release pull request with the next version and the changelog.
2. Merge that pull request. CI creates the tag `vX.Y.Z` and the GitHub Release.
3. `scripts/publish.sh` builds and tests the tag, uploads the fonts, the CSS and licences to the
   release, and pushes the tag `dist-vX.Y.Z` with `dist/` for jsDelivr. Without `--yes` it is a
   dry run that publishes nothing.

After step 3, run `uv run python build.py` and deploy `dist/` again: **CSS** on the page then points
at `https://cdn.jsdelivr.net/gh/8bu/BeVietNam_X@dist-vX.Y.Z/dist/`, for as long as the fonts are
those of that release.

## Licence

Code: [MIT](LICENSE). Fonts: [SIL OFL 1.1](OFL.txt).
