#!/bin/sh
set -eu
umask 022
unset XZ_OPT XZ_DEFAULTS

if [ "$#" -ne 1 ]; then
    printf 'Usage: %s OUTPUT_DIRECTORY\n' "$0" >&2
    exit 2
fi
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
mkdir -p "$1"
output=$(CDPATH='' cd -- "$1" && pwd)
base="$root/downloads/cosmic-glass-pop-os-amd64.tar.xz"
expected=68a86fbfe6a77db84f8a83f02ad9e07efa5b2b94ec2fcb425ca61fb4d76b291f
printf '%s  %s\n' "$expected" "$base" | sha256sum --check --status
version=1.0.0-rc.1
name=cosmic-glass-dock-"$version"-pop-os-amd64.tar.xz
stage=$(mktemp -d "$output/.glass-dock-build.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT HUP INT TERM
tar -xJf "$base" -C "$stage"
patch --batch --forward -d "$stage/cosmic-glass" -p1 <"$root/release/candidate.patch"
printf '%s\n' "$version" >"$stage/cosmic-glass/VERSION"
mkdir "$stage/cosmic-glass/runtime/third-party-notices"
cp "$root/release/notices/"* "$stage/cosmic-glass/runtime/third-party-notices/"
cp "$root/docs/NATIVE-DEPENDENCIES.md" "$stage/cosmic-glass/runtime/third-party-notices/INVENTORY.md"
cp "$root/release/INSTALL.md" "$stage/cosmic-glass/README.md"
LC_ALL=C tar --sort=name --format=gnu --mtime='@0' --owner=0 --group=0 --numeric-owner \
    -cJf "$stage/$name" -C "$stage" cosmic-glass
xz -t "$stage/$name"
mv "$stage/$name" "$output/$name"
(cd "$output" && sha256sum "$name" > SHA256SUMS)
