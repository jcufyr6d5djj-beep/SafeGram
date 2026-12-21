#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
kit="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
dest="${1:-SafeGram-src}"
[[ ! -e "$dest" && ! -L "$dest" ]] || { echo 'Choose a new directory for the checkout.' >&2; exit 2; }
IFS= read -r commit < "$kit/upstream.lock"
[[ "$commit" =~ ^[a-f0-9]{40}$ ]] || exit 2
git init -- "$dest"
git -C "$dest" remote add origin https://github.com/exteraSquad/exteraGram.git
git -C "$dest" fetch --depth=1 origin "$commit"
git -C "$dest" checkout --detach FETCH_HEAD
[[ "$(git -C "$dest" rev-parse HEAD)" == "$commit" ]] || exit 2
git -C "$dest" apply --check "$kit/patches/safegram-full.patch"
git -C "$dest" apply "$kit/patches/safegram-full.patch"
rm -f -- "$dest/TMessagesProj/google-services.json"
if [[ "${SAFEGRAM_SKIP_SUBMODULES:-0}" != 1 ]]; then
    git -C "$dest" -c protocol.file.allow=never submodule update --init --recursive --depth 1 --jobs 4
fi
