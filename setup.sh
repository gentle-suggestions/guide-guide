#!/usr/bin/env bash
# setup.sh [--check] -- what a machine needs for VMK to draw a board (kinds/board-drawing, explore/paper), then a test drawing
#
#   setup.sh          Ubuntu 24.04 (a cloud session): installs the packages, clones shieldyguy/VMK-26 beside this
#                     repo (../vmk-26) when it is not on the machine, builds vmk26, wiggle and vmk_repl into
#                     ~/.cache/vmk26/build, makes ~/.vmk-venv with numpy and Pillow, then draws the example board
#                     and prints the table. About two minutes the first time. Run it again any time: it does
#                     only what is missing, and rebuilds only what changed.
#                     On a machine that has KiCad (KICAD_CLI names its kicad-cli) it also installs what makes a
#                     board's mesh from its KiCad file: shieldyguy/stepclean, cloned beside this repo
#                     (../stepclean) when it is not on the machine, into its own environment
#                     (~/.cache/vmk26/stepclean-venv), and OCP 7.9 and trimesh into ~/.vmk-venv for VMK's STEP
#                     converter (the two need different OCP versions; 570 and 360 MB, a minute in all); then
#                     it makes the example board's mesh from its KiCad file and counts its OBJ groups.
#                     The Open Electronics environment's setup script runs this as a session starts, when
#                     guide-guide is among the session's repositories. The environment's variables are not
#                     set then; that script takes KICAD_CLI and GS_LIB from /opt/gs/env.sh, which the tools'
#                     bootstrap writes. Its output is at the end of /var/log/gs-setup.log.
#                     The Mac: installs nothing and builds nothing (the build there is shared, VMK's
#                     scripts/build.sh makes it); it draws the example and prints the table.
#   setup.sh --check  changes nothing and draws nothing: the table only
#
# VMK-26 and stepclean are private. In a cloud session whose clone is refused: add shieldyguy/VMK-26 (and
# shieldyguy/stepclean) to the session (the add_repo tool, read access), clone it where that tool says (beside
# this repo), and run setup.sh again.
# VMK's source is looked for beside this repo (vmk-26 or VMK-26) and at ~/VMK-26; VMK names another folder,
# and VMKBUILD another build folder, as for draw.py. stepclean's source is looked for beside this repo and at
# ~/stepclean; STEPCLEAN names another folder. The apt log is /tmp/guide-setup-apt.log.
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
KICAD="${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}"
SC="${STEPCLEAN:-$(dirname "$HERE")/stepclean}"
[ -f "$SC/pyproject.toml" ] || { [ -f "$HOME/stepclean/pyproject.toml" ] && SC="$HOME/stepclean"; }
clean() { command -v stepclean 2>/dev/null || { [ -x "$ROOT/stepclean-venv/bin/stepclean" ] && echo "$ROOT/stepclean-venv/bin/stepclean"; }; }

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
  if [ -x "$KICAD" ]; then
    if [ -z "$(clean)" ]; then
      if [ ! -f "$SC/pyproject.toml" ]; then
        echo "setup: cloning stepclean to $SC"
        git clone -q --depth 1 https://github.com/shieldyguy/stepclean.git "$SC" || echo "setup: the clone was refused. stepclean is private: add shieldyguy/stepclean to this session (add_repo, read), clone it to $SC, and run setup.sh again"
      fi
      if [ -f "$SC/pyproject.toml" ]; then
        echo "setup: installing stepclean into $ROOT/stepclean-venv (570 MB); log $ROOT/setup-mesh.log"
        python3 -m venv "$ROOT/stepclean-venv" && "$ROOT/stepclean-venv/bin/python" -m pip -q install "$SC" >"$ROOT/setup-mesh.log" 2>&1 \
          || echo "setup: stepclean did not install; see $ROOT/setup-mesh.log"
      fi
    fi
    if ! "$PY" -c "import OCP, trimesh" 2>/dev/null; then
      echo "setup: installing OCP and trimesh into ~/.vmk-venv (360 MB); log $ROOT/setup-mesh.log"
      "$PY" -m pip -q install cadquery-ocp-novtk==7.9.3.1.1 trimesh >>"$ROOT/setup-mesh.log" 2>&1 || echo "setup: OCP did not install; see $ROOT/setup-mesh.log"
    fi
  fi
fi

row() { printf '  %-12s %-8s %s\n' "$1" "$2" "$3"; }
ok=1
echo "guide-guide: drawing boards with VMK"
if [ -f "$VMK/CMakeLists.txt" ]; then row "VMK source" yes "$VMK"; else row "VMK source" MISSING "$VMK (needed to build, and for draw.py mesh)"; [ $MAC = 1 ] || ok=0; fi
have=""; lack=""
for a in vmk26 wiggle vmk_repl; do if [ -x "$(bin $a)" ]; then have="$have $a"; else lack="$lack $a"; fi; done
if [ -z "$lack" ]; then row "VMK build" yes "$BUILD:$have"; else row "VMK build" MISSING "$BUILD has no$lack"; ok=0; fi
if [ -x "$BUILD/vmk_repl" ]; then
  if printf 'help\nquit\n' | "$BUILD/vmk_repl" 2>/dev/null | grep -q mat_pulp; then
    row "pulp" yes "this VMK has a pulp amount on a material"
  else
    row "pulp" no "this VMK draws flat colour; build VMK's main of 12 December 2026 or later"
  fi
fi
if "$PY" -c "import numpy, PIL" 2>/dev/null; then row "Python" yes "$PY (numpy, Pillow)"; else row "Python" MISSING "$PY with numpy and Pillow"; ok=0; fi
if [ $MAC = 1 ]; then row "screen" yes "the Mac's own; it must be awake and unlocked"
elif command -v xvfb-run >/dev/null 2>&1; then row "screen" yes "a virtual one (xvfb-run)"
else row "screen" MISSING "xvfb-run"; ok=0; fi
V="$HERE/kinds/board-drawing/viewer"
if [ -f "$V/vmk_viewer.wasm" ]; then row "web viewer" yes "$V ($(cut -d, -f1 "$V/VERSION"))"; else row "web viewer" MISSING "$V"; fi
lack=""
if [ ! -x "$KICAD" ]; then
  if [ -n "${KICAD_CLI:-}" ]; then lack="$lack, no KiCad (KICAD_CLI names $KICAD, which is not on this machine)"
  else lack="$lack, no KiCad (KICAD_CLI is not set)"; fi
fi
[ -n "$(clean)" ] || lack="$lack, no stepclean"
"$PY" -c "import OCP, trimesh" 2>/dev/null || lack="$lack, no OCP and trimesh in ~/.vmk-venv"
[ -f "$VMK/scripts/vmk_stepconv.py" ] || lack="$lack, no VMK source"
mesh=0
if [ -z "$lack" ]; then mesh=1; row "mesh tools" yes "kicad-cli, stepclean, OCP: draw.py mesh makes a board's mesh from its KiCad file"
else row "mesh tools" no "${lack#, }. draw.py mesh cannot run here: bring NAME.obj from a machine that has them, or see explore/paper/README.md, A mesh from a KiCad file"; fi

if [ $CHECK = 0 ] && [ $ok = 1 ]; then
  T="$(mktemp -d)"; SECONDS=0
  cp "$HERE/explore/paper/example/dock-mini.obj" "$HERE/explore/paper/example/dock-mini.silk.obj" "$T/"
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
if [ $CHECK = 0 ] && [ $mesh = 1 ]; then
  T="$(mktemp -d)"; SECONDS=0
  want=$(grep -c '^g ' "$HERE/explore/paper/example/dock-mini.obj")
  cp "$HERE/explore/paper/example/dock-mini.kicad_pcb" "$T/"
  (cd "$T" && "$PY" "$HERE/kinds/board-drawing/draw.py" mesh dock-mini.kicad_pcb try >mesh.out 2>&1)
  got=$(grep -c '^g ' "$T/try.obj" 2>/dev/null); got=${got:-0}
  if [ "$got" = "$want" ]; then
    row "test mesh" yes "the example board's mesh from its KiCad file, $got OBJ groups as in the shipped mesh, in $SECONDS s"
    rm -rf "${T:?}"
  elif grep -q "parts have a model named in the board file" "$T/mesh.out"; then
    row "test mesh" no "the example's part models are not all in this machine's parts library (GS_LIB); $T/mesh.out names them. A board whose models are there will do"
  else
    row "test mesh" FAILED "$got OBJ groups of $want; see $T/mesh.out"; ok=0
  fi
fi
[ $ok = 1 ] || { echo "not ready: see the rows marked MISSING or FAILED"; exit 1; }
if [ $CHECK = 0 ]; then
  if [ $mesh = 1 ]; then echo "ready"; else echo "ready to draw a mesh that is here; not to make one from a KiCad file (the mesh tools row)"; fi
fi
