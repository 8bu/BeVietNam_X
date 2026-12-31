# Contributing

## Development

You need [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/8bu/BeVietNam_X.git
cd BeVietNam_X
uv sync
uv run playwright install chromium webkit firefox   # once, for the tests
uv run python build.py   # both fonts, the CSS and the demo site, in dist/
uv run pytest -n 4
```

[README.md](README.md#layout) says where things are.

## Rules

- The fonts do all the conversion. No script changes the typed text.
- Commit subjects are `<type>: <lowercase imperative>` (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`). Use `feat` and `fix` only for changes that users see.
- Do not edit `CHANGELOG.md`: release-please writes it from `feat` and `fix` subjects.
- Releases: see [README.md](README.md#releases).
