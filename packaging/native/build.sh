#!/usr/bin/env bash
set -euo pipefail
ROOT="$(pwd)"
WORK="$ROOT/native-work"
PREFIX="$WORK/prefix"
mkdir -p "$WORK/sources" "$PREFIX" "$ROOT/native-out"
export PATH="$PREFIX/bin:$PATH"
export PKG_CONFIG_PATH="$PREFIX/lib/pkgconfig:/mingw64/lib/pkgconfig"
export CPPFLAGS="-I$PREFIX/include"
export LDFLAGS="-L$PREFIX/lib"
python - <<'PY' > "$WORK/repos.txt"
import json
for repo,sha in json.load(open('packaging/native/pins.json')).items():print(repo,sha)
PY
while read -r repo sha; do
  curl --fail --location --proto '=https' --max-time 90 --max-filesize 33554432 "https://codeload.github.com/libimobiledevice/$repo/tar.gz/$sha" -o "$WORK/sources/$repo-$sha.tar.gz"
  tar -xzf "$WORK/sources/$repo-$sha.tar.gz" -C "$WORK"
  cd "$WORK/$repo-$sha"
  if [ "$repo" = libideviceactivation ]; then
    python "$ROOT/packaging/native/secure_activation_patch.py" "$PWD"
  fi
  ./autogen.sh --prefix="$PREFIX" --disable-static --enable-shared --without-cython --without-readline
  make -j2
  make install
  cd "$ROOT"
done < "$WORK/repos.txt"
python packaging/native/stage.py "$WORK" native-out
