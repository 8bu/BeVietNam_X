#!/usr/bin/env bash
# Build a released tag here and publish it: the fonts, the CSS and licences on its GitHub Release,
# and on a `dist-TAG` git tag that jsDelivr serves. Without --yes it is a dry run: it builds and
# tests, and uploads and pushes nothing.
set -euo pipefail

usage() {
    echo "usage: scripts/publish.sh [--yes] [TAG]    TAG is vX.Y.Z, by default the latest GitHub Release" >&2
    exit 2
}
fail() {
    echo "publish: $*" >&2
    exit 1
}

yes= tag=
for arg; do
    case $arg in
        --yes) yes=1 ;;
        -*) usage ;;
        *) [[ -z $tag ]] || usage; tag=$arg ;;
    esac
done
cd "$(dirname "$0")/.."

if [[ -z $tag ]] && ! tag=$(gh release view --json tagName --jq .tagName 2> /dev/null); then
    [[ -z $yes ]] || fail "no GitHub Release found"
    tag=v$(sed -n 's/.*"version": "\(.*\)".*/\1/p' package.json)
fi
[[ $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "'$tag' is not a vX.Y.Z tag"
git fetch --quiet --tags origin
if ! commit=$(git rev-parse --verify --quiet "refs/tags/$tag^{commit}"); then
    [[ -z $yes ]] || fail "there is no tag $tag"
    commit=$(git rev-parse HEAD)
    echo "There is no tag $tag yet: this dry run uses HEAD."
fi
dist=dist-$tag
# A published ref never moves: jsDelivr and the pages that use it have cached it.
published=$(git ls-remote --tags origin "refs/tags/$dist")
fonts=()
for font in BeVietNam_IM_BeVNI-Regular BeVietNam_IM_BeTelex-Regular; do
    fonts+=("dist/$font.ttf" "dist/$font.woff2")
done
files=("${fonts[@]}" dist/bevietnam-x.css LICENSE OFL.txt)

echo "Release $tag (commit ${commit:0:12}):"
echo "  1. build and test the files of $tag in a temporary directory"
echo "  2. upload to the GitHub Release $tag: ${files[*]##*/}"
if [[ -n $published ]]; then
    echo "  3. leave the CDN ref $dist as it is: it is published already"
else
    echo "  3. push the tag $dist, which holds these files in dist/"
fi
if [[ -n $yes ]]; then
    gh release view "$tag" --json tagName > /dev/null || fail "there is no GitHub Release $tag"
    repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/tree"
git archive "$commit" | tar -x -C "$work/tree"
(cd "$work/tree" && uv run python build.py && uv run pytest -q -n 4)
for file in "${files[@]}"; do
    [[ -s $work/tree/$file ]] || fail "the build of $tag has no $file"
done

if [[ -z $yes ]]; then
    echo "Dry run: nothing was uploaded or pushed. Run it with --yes to do that."
    exit
fi

(cd "$work/tree" && gh release upload "$tag" "${files[@]}" --clobber --repo "$repo")

if [[ -z $published ]]; then
    # A commit on top of the release that holds only dist/, made in an index of its own:
    # no branch, and no built file in the working tree.
    export GIT_INDEX_FILE=$work/index
    for file in "${files[@]}"; do
        blob=$(git hash-object -w "$work/tree/$file")
        git update-index --add --cacheinfo "100644,$blob,dist/${file##*/}"
    done
    made=$(git commit-tree "$(git write-tree)" -p "$commit" -m "chore: dist files of $tag")
    unset GIT_INDEX_FILE
    git push --quiet origin "$made:refs/tags/$dist"
    git tag --force "$dist" "$made"
fi
echo "Published $tag: https://cdn.jsdelivr.net/gh/8bu/BeVietNam_X@$dist/dist/"
