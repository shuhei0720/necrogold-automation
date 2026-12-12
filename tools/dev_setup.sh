#!/bin/sh
# Prepare .dev/ for local work and for CI: the iSH target interpreter (CPython
# 3.9) with Pillow, and a compiler cache directory.  Nothing outside .dev/ is
# touched and .dev/ is not tracked.  Run it again at any time: finished parts
# are kept, and every download is checked against the digest pinned here.
#
#     sh tools/dev_setup.sh
#     python3 tools/regress.py            # uses .dev/ when it exists
#
# These two pins are the only place the versions are written; CI runs this file.
set -eu

PYTHON_URL='https://github.com/astral-sh/python-build-standalone/releases/download/20251031/cpython-3.9.25%2B20251031-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz'
PYTHON_SHA256='fe04e8b27bd69ca2144fc542428f8b9b5287b6a2e45516a4acfe2c2bc3102773'
PILLOW_URL='https://files.pythonhosted.org/packages/a5/a0/98a3630f0b57f77bae67716562513d3032ae70414fcaf02750279c389a9e/pillow-11.3.0-cp39-cp39-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl'
PILLOW_SHA256='cadc9e0ea0a2431124cde7e1697106471fc4c1da01530e679b2391c37d3fbb3a'

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
dev="$root/.dev"

case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) ;;
  *) echo "dev_setup: the pinned interpreter is for Linux x86_64; on $(uname -s) $(uname -m)" \
          "install CPython 3.9 and Pillow 11.3.0 yourself and pass --python/--deps to tools/regress.py" >&2
     exit 2 ;;
esac

fetch() {  # url sha256 destination
  if [ -f "$3" ] && echo "$2  $3" | sha256sum --check --status; then return 0; fi
  rm -f "$3.part"
  curl --fail --location --silent --show-error --retry 4 --retry-delay 2 \
       --connect-timeout 15 --max-time 300 --output "$3.part" "$1"
  echo "$2  $3.part" | sha256sum --check --status || { echo "dev_setup: digest mismatch for $1" >&2; exit 1; }
  mv "$3.part" "$3"
}

mkdir -p "$dev/cache" "$dev/ccache"

python="$dev/python/bin/python3.9"
if [ ! -x "$python" ] || [ "$(cat "$dev/python/.pin" 2>/dev/null)" != "$PYTHON_SHA256" ]; then
  fetch "$PYTHON_URL" "$PYTHON_SHA256" "$dev/cache/python39.tar.gz"
  rm -rf "$dev/python" "$dev/python.new"
  mkdir "$dev/python.new"
  tar -xzf "$dev/cache/python39.tar.gz" -C "$dev/python.new"
  mv "$dev/python.new/python" "$dev/python"
  rmdir "$dev/python.new"
  echo "$PYTHON_SHA256" > "$dev/python/.pin"
fi

if [ "$(cat "$dev/deps/.pin" 2>/dev/null)" != "$PILLOW_SHA256" ]; then
  wheel="$dev/cache/${PILLOW_URL##*/}"
  fetch "$PILLOW_URL" "$PILLOW_SHA256" "$wheel"
  rm -rf "$dev/deps"
  "$python" -m pip install --quiet --disable-pip-version-check --no-index --no-deps --target "$dev/deps" "$wheel"
  echo "$PILLOW_SHA256" > "$dev/deps/.pin"
fi

version=$("$python" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')
pillow=$(PYTHONPATH="$dev/deps" "$python" -c 'import PIL; print(PIL.__version__)')
echo "dev_setup: $python (CPython $version), Pillow $pillow in $dev/deps"
if command -v ccache >/dev/null 2>&1; then
  echo "dev_setup: ccache found; tools/regress.py keeps its cache in $dev/ccache"
else
  echo "dev_setup: ccache not found (optional; C-heavy test modules compile without a cache)"
fi
