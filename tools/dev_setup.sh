#!/bin/sh
# Prepare .dev/ for local work and for CI.  Nothing outside .dev/ is touched
# and .dev/ is not tracked.  Run it again at any time: finished parts are
# kept, and every download is checked against the digest pinned here.
#
#   target side  the iSH interpreter (CPython 3.9) with Pillow: runs tests/
#   tool side    the interpreter of the build tooling with Pillow: runs the
#                tests in patches/loopctrl/ (they need 3.10 or newer)
#
#     sh tools/dev_setup.sh
#     python3 tools/regress.py            # uses .dev/ when it exists
#
# These pins are the only place the versions are written; CI runs this file.
# tests/baseline.json names the interpreters it was recorded with, and a
# strict comparison (CI) fails on any other: after changing a pin, record the
# whole side again (tools/regress.py --update-baseline --accept-interpreter).
set -eu

PYTHON_URL='https://github.com/astral-sh/python-build-standalone/releases/download/20251031/cpython-3.9.25%2B20251031-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz'
PYTHON_SHA256='fe04e8b27bd69ca2144fc542428f8b9b5287b6a2e45516a4acfe2c2bc3102773'
PILLOW_URL='https://files.pythonhosted.org/packages/a5/a0/98a3630f0b57f77bae67716562513d3032ae70414fcaf02750279c389a9e/pillow-11.3.0-cp39-cp39-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl'
PILLOW_SHA256='cadc9e0ea0a2431124cde7e1697106471fc4c1da01530e679b2391c37d3fbb3a'
TOOL_PYTHON_URL='https://github.com/astral-sh/python-build-standalone/releases/download/20251031/cpython-3.13.9%2B20251031-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz'
TOOL_PYTHON_SHA256='a35c4aea02b5caae0c1fc767c8117db515cd5abdbcd7b0b417e3f815190a04a8'
TOOL_PILLOW_URL='https://files.pythonhosted.org/packages/d5/1c/a2a29649c0b1983d3ef57ee87a66487fdeb45132df66ab30dd37f7dbe162/pillow-11.3.0-cp313-cp313-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl'
TOOL_PILLOW_SHA256='13f87d581e71d9189ab21fe0efb5a23e9f28552d5be6979e84001d3b8505abe8'

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
dev="$root/.dev"

case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) ;;
  *) echo "dev_setup: the pinned interpreters are for Linux x86_64; on $(uname -s) $(uname -m) install" \
          "them yourself and pass --python/--deps and --tool-python/--tool-deps to tools/regress.py" >&2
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

interpreter() {  # directory url sha256 binary
  if [ ! -x "$dev/$1/bin/$4" ] || [ "$(cat "$dev/$1/.pin" 2>/dev/null)" != "$3" ]; then
    fetch "$2" "$3" "$dev/cache/$1.tar.gz"
    rm -rf "$dev/$1" "$dev/$1.new"
    mkdir "$dev/$1.new"
    tar -xzf "$dev/cache/$1.tar.gz" -C "$dev/$1.new"
    mv "$dev/$1.new/python" "$dev/$1"
    rmdir "$dev/$1.new"
    echo "$3" > "$dev/$1/.pin"
  fi
}

packages() {  # directory url sha256 interpreter
  if [ "$(cat "$dev/$1/.pin" 2>/dev/null)" != "$3" ]; then
    wheel="$dev/cache/${2##*/}"
    fetch "$2" "$3" "$wheel"
    rm -rf "$dev/$1"
    "$4" -m pip install --quiet --disable-pip-version-check --root-user-action ignore --no-index --no-deps --target "$dev/$1" "$wheel"
    echo "$3" > "$dev/$1/.pin"
  fi
}

describe() {  # interpreter packages
  PYTHONPATH="$2" "$1" -c 'import platform, sys, PIL
print("%s %d.%d.%d, Pillow %s" % ((platform.python_implementation(),) + tuple(sys.version_info[:3]) + (PIL.__version__,)))'
}

interpreter python "$PYTHON_URL" "$PYTHON_SHA256" python3.9
packages deps "$PILLOW_URL" "$PILLOW_SHA256" "$dev/python/bin/python3.9"
interpreter tool-python "$TOOL_PYTHON_URL" "$TOOL_PYTHON_SHA256" python3.13
packages tool-deps "$TOOL_PILLOW_URL" "$TOOL_PILLOW_SHA256" "$dev/tool-python/bin/python3.13"

echo "dev_setup: target side $dev/python/bin/python3.9: $(describe "$dev/python/bin/python3.9" "$dev/deps")"
echo "dev_setup: tool side   $dev/tool-python/bin/python3.13: $(describe "$dev/tool-python/bin/python3.13" "$dev/tool-deps")"
if command -v ccache >/dev/null 2>&1; then
  echo "dev_setup: ccache found; tools/regress.py keeps its cache in $dev/ccache"
else
  echo "dev_setup: ccache not found (optional; C-heavy test modules compile without a cache)"
fi
