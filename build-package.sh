#!/bin/sh
set -eu

cd "$(dirname "$0")"
mkdir -p downloads
package=downloads/cosmic-glass-pop-os-amd64.tar.xz
temporary=$(mktemp "$package.XXXXXX")
trap 'rm -f "$temporary"' EXIT HUP INT TERM
tar --exclude=__pycache__ --exclude=cosmic-glass/state \
    --exclude=cosmic-glass/cosmic-glass.desktop \
    --exclude=cosmic-glass/cosmic-glass-login.desktop \
    -cJf "$temporary" cosmic-glass
xz -t "$temporary"
chmod 644 "$temporary"
mv "$temporary" "$package"
(cd downloads && sha256sum "${package##*/}" > SHA256SUMS)
