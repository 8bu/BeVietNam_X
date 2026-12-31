#!/usr/bin/env bash
# Write demo/vendor/basecoat/: Basecoat UI (shadcn design without React), cut down to what
# demo/index.html uses, with the version and style of the diagram.tff playground. A new
# component or class on the page goes in the lists below.
# Needs Node and npm; building and serving the page need neither.
set -euo pipefail

cd "$(dirname "$0")/.."
out=$PWD/demo/vendor/basecoat
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

npm install --silent --no-audit --no-fund --prefix "$work" \
    basecoat-css@1.5.2 tailwindcss@4.3.5 @tailwindcss/cli@4.3.5 purgecss@9.1.0

{
    echo '@import "tailwindcss" source(none);'
    echo '@import "basecoat-css/base/base.css";'
    for name in button dialog card badge; do
        echo "@import \"basecoat-css/components/$name.css\";"
    done
    echo '@import "basecoat-css/styles/nova.css";'
} > "$work/input.css"

mkdir -p "$out"
"$work/node_modules/.bin/tailwindcss" -i "$work/input.css" -o "$work/full.css" --minify
# The elements, classes, attributes and attribute values on the page. Rules that need any
# other are dropped.
cat > "$work/purge.config.cjs" <<'CONFIG'
module.exports = { content: [{ extension: "html", raw: `
    btn badge dialog card
    html body section main div nav header footer p h1 h2 span small strong button a img code textarea svg path
    dialog open type text hidden disabled
    aria-haspopup aria-controls
    data-side data-align data-variant outline ghost data-size sm icon
` }] };
CONFIG
rm -f "$out"/*
"$work/node_modules/.bin/purgecss" --config "$work/purge.config.cjs" --css "$work/full.css" --output "$out/basecoat.css"
{
    echo "Basecoat UI 1.5.2 (basecoat.css), https://basecoatui.com"
    echo
    cat "$work/node_modules/basecoat-css/LICENSE.md"
    echo
    echo "Tailwind CSS 4.3.5 (base styles in basecoat.css), https://tailwindcss.com"
    echo
    cat "$work/node_modules/tailwindcss/LICENSE"
} > "$out/LICENSE.md"
wc -c "$out"/*
