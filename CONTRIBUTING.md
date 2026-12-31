# Contributing

## Development

You need [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/8bu/BeVietNam_X.git
cd BeVietNam_X
uv sync
uv run playwright install chromium webkit firefox   # once, for the tests
uv run python build.py   # both fonts (.ttf, .woff2), the CSS and the playground, in dist/
uv run pytest -n 4
```

Run the tests before you send a change.

## Playground

`dist/` is a static site, deployed at <https://8bu.dev/bvnx/>; its URLs are relative, so it works under any path. To open it from an iPhone or another computer on the same network:

```sh
python3 -m http.server 8000 --bind 0.0.0.0 -d dist
ipconfig getifaddr en0   # macOS: the address; open http://<address>:8000/
```

The page shows either font, with a VNI / Telex switch in the typing box. It also detects the method from the typed words: it switches by itself only on two clear words and nothing else, and hints otherwise. It only picks the font and never changes the text. The English words that are also Telex are in `demo/english.txt`, written by `uv run python -m scripts.english-words`.

The page offers the selected font as TTF and WOFF2, and the CSS that uses it. That CSS points at jsDelivr when the repository has a `dist-v<version>` tag, and at the file beside it otherwise. PostHog counts use on `8bu.dev` only, and never gets the typed text.

## Where things are

| Path | Content |
| :--- | :--- |
| `BeVietNam_VNI/`, `BeVietNam_Telex/` | One package each: spec, font rules, reference function, tests |
| `shared/syllables.py` | Valid onset and rime pairs |
| `shared/fontbuild.py` | The GSUB engine that both fonts use, and the assembly of a font file |
| `shared/reference.py` | What the two reference functions share |
| `shared/testing.py`, `shared/*_tests.py` | Test tools and the tests that every font passes |
| `shared/vendor/` | The vendored base font |
| `demo/` | The playground page and its test. The build copies the page, the logos and the styles into `dist/` |
| `demo/logo/` | Wordmark and favicon, drawn by `demo/make_logo.py` |
| `demo/vendor/basecoat/` | Page styles, written by `scripts/vendor-ui.sh` (needs Node) |
| `assets/` | Pictures in the README |
| `bevietnam-x.css` | The `@font-face` rules that are published with the fonts |
| `scripts/publish.sh` | Publishes a release: files and CDN ref |

## Rules

- The fonts do all the conversion. No script changes the typed text.
- Write the reference function from the spec, not from the font rules.
- Commit subjects are `<type>: <lowercase imperative>` (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`). Use `feat` and `fix` only for changes that users see.
- Do not edit `CHANGELOG.md`: release-please writes it from `feat` and `fix` subjects.
- Version numbers in `README.md` stand between `x-release-please` comments, and release-please bumps them. Keep a new one inside such a block.
- Releases: see [README.md](README.md#releases).
