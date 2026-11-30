#!/bin/sh
# Build the 3E tests and run them in both emulators. Run from anywhere:
#   sh tests/3e/run.sh
# Writes everything to tests/3e/build/. The .bin files there are the ones to
# put on a flash cartridge; HARDWARE.md says what to look for.
#
# Needs dasm, node with the atari-2600 skill's checker, python3 with Pillow,
# and Gopher2600 (see gopher_run.py for where it is looked for).
set -e
cd "$(dirname "$0")"
mkdir -p build
CHECK="node $HOME/.claude/skills/atari-2600/scripts/check.mjs"
INC="$(dirname "$(dirname "$(readlink -f "$(which dasm)")")")/machines/atari2600"
SHOTS=$(mktemp -d)          # Gopher2600 cannot save to a path with a space in it
fail=0

python3 grid_picture.py >/dev/null && mv grid.inc build/
for k in 32 64 128 256 480; do
  dasm selftest.asm -I"$INC" -f3 -v0 -DROMK=$k -obuild/selftest-${k}k.bin >/dev/null
done
dasm selftest.asm -I"$INC" -f3 -v0 -DROMK=64 -DBREAK=1 -obuild/broken-64k.bin >/dev/null
dasm gridtest.asm -I"$INC" -Ibuild -f3 -v0 -obuild/gridtest.bin >/dev/null

# Colour counts in a picture: green means passed, red failed.
verdict() {
  python3 -c "
import sys
from PIL import Image
px = list(Image.open(sys.argv[1]).convert('RGB').getdata())
red = sum(1 for r, g, b in px if r > g + 50)
green = sum(1 for r, g, b in px if g > r + 50)
print('red' if red else 'green' if green else 'nothing')" "$1"
}

expect() {   # expect NAME WANT GOT
  if [ "$2" = "$3" ]; then echo "  ok    $1: $3"; else echo "  FAIL  $1: $3, wanted $2"; fail=1; fi
}

echo "Self-test, checker (6502.ts):"
for k in 32 64 128 256 480; do
  $CHECK build/selftest-${k}k.bin --cart 3E --frames 420 --png build/check-selftest-${k}k.png >/dev/null 2>&1 || true
  expect "${k}K" green "$(verdict build/check-selftest-${k}k.png)"
done
$CHECK build/broken-64k.bin --cart 3E --frames 420 --png build/check-broken.png >/dev/null 2>&1 || true
expect "broken 64K, must fail" red "$(verdict build/check-broken.png)"

echo "Self-test, Gopher2600:"
for k in 32 64 128 256 480; do
  python3 gopher_run.py build/selftest-${k}k.bin "$SHOTS/g-${k}k.png" 400 >/dev/null
  cp "$SHOTS/g-${k}k.png" build/gopher-selftest-${k}k.png
  want=green; [ $k -gt 128 ] && want=red   # Gopher2600 0.57.2 stops at 64 slices
  expect "${k}K" $want "$(verdict build/gopher-selftest-${k}k.png)"
done

echo "Grid, 96 by 80 from a 3E RAM bank:"
$CHECK build/gridtest.bin --cart 3E --frames 120 --shots 100,101 --png build/check-grid.png 2>&1 | grep -q "TIMING OK" \
  && echo "  ok    checker: every frame 262 lines" || { echo "  FAIL  checker: timing"; fail=1; }
python3 check_grid.py build/check-grid-f100.png build/check-grid-f101.png | sed 's/^/        checker: /' || fail=1
python3 gopher_run.py build/gridtest.bin "$SHOTS/a.png" 100 "$SHOTS/b.png" | grep -q "total: 262" \
  && echo "  ok    Gopher2600: 262 lines" || { echo "  FAIL  Gopher2600: timing"; fail=1; }
python3 check_grid.py "$SHOTS/a.png" "$SHOTS/b.png" | sed 's/^/        Gopher2600: /' || fail=1
if python3 check_grid.py build/check-grid-f100.png build/check-grid-f100.png >/dev/null; then
  echo "  FAIL  control: one frame alone passed, so the comparison proves nothing"; fail=1
else
  echo "  ok    control: one frame alone fails, as it should"
fi

rm -rf "$SHOTS"
[ $fail = 0 ] && echo "ALL PASS" || { echo "SOMETHING FAILED"; exit 1; }
