#!/usr/bin/env bash
set -euo pipefail
ROOT="$(pwd)"
WORK="$ROOT/native-work"
PREFIX="$WORK/prefix"
mkdir -p "$WORK/sources" "$PREFIX" "$ROOT/native-out"
export PATH="$PREFIX/bin:$PATH"
export PKG_CONFIG_PATH="$PREFIX/lib/pkgconfig:/ucrt64/lib/pkgconfig"
export CPPFLAGS="-I$PREFIX/include"
export LDFLAGS="-L$PREFIX/lib"
python - <<'PY' > "$WORK/repos.txt"
import json
for repo,sha in json.load(open('packaging/native/pins.json')).items():print(repo,sha)
PY
while read -r repo sha; do
  sha="${sha%$'\r'}"
  [[ "$repo" =~ ^[a-z0-9-]+$ && "$sha" =~ ^[0-9a-f]{40}$ ]] || { echo "Invalid pinned source line"; exit 1; }
  curl --fail --location --proto '=https' --max-time 90 --max-filesize 33554432 "https://codeload.github.com/libimobiledevice/$repo/tar.gz/$sha" -o "$WORK/sources/$repo-$sha.tar.gz"
  tar -xzf "$WORK/sources/$repo-$sha.tar.gz" -C "$WORK"
  cd "$WORK/$repo-$sha"
  # Official git-version-gen fallback reads NEWS; source archives require this file.
  python - "$sha" <<'VERSION'
from pathlib import Path
import re,sys
text=Path('NEWS').read_text()
match=re.search(r'Version\s+([0-9]+(?:\.[0-9]+)+)',text)
if not match:raise SystemExit('Pinned NEWS has no version; cannot invent PACKAGE_VERSION')
Path('.tarball-version').write_text(match[1]+'-git-'+sys.argv[1][:8]+'-ofr\n')
VERSION
  if [ "$repo" = libideviceactivation ]; then
    python "$ROOT/packaging/native/secure_activation_patch.py" "$PWD"
  fi
  if [ "$repo" = libtatsu ]; then
    python "$ROOT/packaging/native/secure_tss_patch.py" "$PWD"
  fi
  ./autogen.sh --prefix="$PREFIX" --disable-static --enable-shared --without-cython --without-readline
  make -j2
  make install
  cd "$ROOT"
done < "$WORK/repos.txt"
python packaging/native/stage.py "$WORK" native-out
