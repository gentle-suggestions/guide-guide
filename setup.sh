#!/usr/bin/env bash
# setup.sh [--check] -- what a machine needs for VMK to draw a board (kinds/board-drawing, explore/paper), then a test drawing
#
#   setup.sh          Ubuntu 24.04 (a cloud session): installs the packages, clones shieldyguy/VMK-26 beside this
#                     repo (../vmk-26) when it is not on the machine, builds vmk26, wiggle and vmk_repl into
#                     ~/.cache/vmk26/build, makes ~/.vmk-venv with numpy and Pillow, then draws the example board
#                     and prints the table. About two minutes the first time. Run it again any time: it does
#                     only what is missing, and rebuilds only what changed.
#                     The Mac: installs nothing and builds nothing (the build there is shared, VMK's
#                     scripts/build.sh makes it); it draws the example and prints the table.
#   setup.sh --check  changes nothing and draws nothing: the table only
#
# VMK-26 is private. In a cloud session whose clone is refused: add shieldyguy/VMK-26 to the session (the
# add_repo tool, read access), clone it where that tool says (beside this repo), and run setup.sh again.
# VMK's source is looked for beside this repo (vmk-26 or VMK-26) and at ~/VMK-26; VMK names another folder,
# and VMKBUILD another build folder, as for draw.py. The apt log is /tmp/guide-setup-apt.log.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
CHECK=0; [ "${1:-}" = "--check" ] && CHECK=1
MAC=0; [ "$(uname)" = "Darwin" ] && MAC=1
if [ -z "${VMK:-}" ]; then
  VMK="$(dirname "$HERE")/vmk-26"
  for d in "$(dirname "$HERE")/vmk-26" "$(dirname "$HERE")/VMK-26" "$HOME/VMK-26" "$HOME/vmk-26"; do
    [ -f "$d/CMakeLists.txt" ] && { VMK="$d"; break; }
  done
  [ $MAC = 1 ] && VMK="$HOME/Library/CloudStorage/GoogleDrive-declareupdate@gmail.com/My Drive/Lunch/VMK'26"
fi
export VMK
ROOT="$HOME/.cache/vmk26"
BUILD="${VMKBUILD:-$ROOT/build}"
PY="$HOME/.vmk-venv/bin/python"
PKGS="cmake g++ git ca-certificates libxrandr-dev libxinerama-dev libxcursor-dev libxi-dev libgl1-mesa-dev libgl1-mesa-dri xvfb xauth python3-venv"
bin() { if [ $MAC = 1 ] && [ "$1" != vmk_repl ]; then echo "$BUILD/$1.app/Contents/MacOS/$1"; else echo "$BUILD/$1"; fi; }
SUDO=""; [ "$(id -u)" != 0 ] && SUDO="sudo"

if [ $CHECK = 0 ] && [ $MAC = 0 ]; then
  miss=""
  for p in $PKGS; do dpkg -s "$p" >/dev/null 2>&1 || miss="$miss $p"; done
  if [ -n "$miss" ]; then
    echo "setup: installing$miss"
    $SUDO apt-get update -qq >/dev/null 2>&1
    DEBIAN_FRONTEND=noninteractive $SUDO apt-get install -y -qq $miss >/tmp/guide-setup-apt.log 2>&1 || echo "setup: apt-get failed; see /tmp/guide-setup-apt.log"
  fi
  if [ ! -f "$VMK/CMakeLists.txt" ]; then
    echo "setup: cloning VMK-26 to $VMK"
    git clone -q --depth 1 https://github.com/shieldyguy/VMK-26.git "$VMK" || echo "setup: the clone was refused. VMK-26 is private: add shieldyguy/VMK-26 to this session (add_repo, read), clone it to $VMK, and run setup.sh again"
  fi
  if [ -f "$VMK/CMakeLists.txt" ]; then
    echo "setup: building VMK (a few minutes the first time); log $ROOT/setup-build.log"
    mkdir -p "$ROOT"
    VMK_BUILD_ROOT="$ROOT" "$VMK/scripts/build.sh" vmk26 wiggle vmk_repl >"$ROOT/setup-build.log" 2>&1 || echo "setup: the build failed; see $ROOT/setup-build.log"
  fi
  [ -x "$PY" ] || python3 -m venv "$HOME/.vmk-venv"
  "$PY" -c "import numpy, PIL" 2>/dev/null || "$PY" -m pip -q install numpy pillow
fi

row() { printf '  %-12s %-8s %s\n' "$1" "$2" "$3"; }
ok=1
echo "guide-guide: drawing boards with VMK"
if [ -f "$VMK/CMakeLists.txt" ]; then row "VMK source" yes "$VMK"; else row "VMK source" MISSING "$VMK (needed to build, and for draw.py mesh)"; [ $MAC = 1 ] || ok=0; fi
have=""; lack=""
for a in vmk26 wiggle vmk_repl; do if [ -x "$(bin $a)" ]; then have="$have $a"; else lack="$lack $a"; fi; done
if [ -z "$lack" ]; then row "VMK build" yes "$BUILD:$have"; else row "VMK build" MISSING "$BUILD has no$lack"; ok=0; fi
if [ -x "$BUILD/vmk_repl" ] && printf 'help\nquit\n' | "$BUILD/vmk_repl" 2>/dev/null | grep -q mat_pulp; then
  row "pulp" yes "this VMK has a pulp amount on a material"
else
  row "pulp" no "this VMK draws flat colour; build VMK's main of 12 December 2026 or later"
fi
if "$PY" -c "import numpy, PIL" 2>/dev/null; then row "Python" yes "$PY (numpy, Pillow)"; else row "Python" MISSING "$PY with numpy and Pillow"; ok=0; fi
if [ $MAC = 1 ]; then row "screen" yes "the Mac's own; it must be awake and unlocked"
elif command -v xvfb-run >/dev/null 2>&1; then row "screen" yes "a virtual one (xvfb-run)"
else row "screen" MISSING "xvfb-run"; ok=0; fi
V="$HERE/kinds/board-drawing/viewer"
if [ -f "$V/vmk_viewer.wasm" ]; then row "web viewer" yes "$V ($(cut -d, -f1 "$V/VERSION"))"; else row "web viewer" MISSING "$V"; fi
K="${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}"
if [ -x "$K" ] && command -v stepclean >/dev/null 2>&1; then row "mesh tools" yes "kicad-cli and stepclean: draw.py mesh makes a board's mesh here"
else row "mesh tools" no "no kicad-cli or no stepclean: draw.py mesh cannot run here; bring NAME.obj from a machine that has them"; fi

if [ $CHECK = 0 ] && [ $ok = 1 ]; then
  T="$(mktemp -d)"; SECONDS=0
  cp "$HERE/explore/paper/example/dock-mini.obj" "$T/"
  if (cd "$T" && "$PY" "$HERE/explore/paper/board_vmk.py" still dock-mini try --palette "$HERE/explore/paper/paper.palette.json" \
        --board "$HERE/explore/paper/example/dock-mini.kicad_pcb" --paint J2=salmon --size 500x350 --dist 0.9 >try.out 2>&1) \
     && "$PY" -c "
import sys
from PIL import Image
im = Image.open('$T/try.png'); n = len(im.convert('RGB').getcolors(1 << 24) or [])
sys.exit(0 if im.size == (1000, 700) and n > 200 else 1)"; then
    row "test drawing" yes "the example board, drawn in $SECONDS s"
    rm -rf "${T:?}"
  else
    row "test drawing" FAILED "see $T/try.out and $T/try.log"; ok=0
  fi
fi
[ $ok = 1 ] || { echo "not ready: see the rows marked MISSING or FAILED"; exit 1; }
[ $CHECK = 1 ] || echo "ready"
