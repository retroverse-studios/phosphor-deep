# Changes to the kit

Newest first. Each entry says what a cartridge must do when it copies this kit in.

## 2026-11-30: scanlines or flicker, chosen while it runs

A cartridge may define `KIT_DISPLAY_SWITCH`: the kit then has both kernels, and a zero-page variable `flicker` chooses between them each frame, 0 (power on) for scanlines. Asked for by Phosphor Deep, for an options page. `KIT.md`, "Scanlines, not flicker". About 160 bytes of the fixed slice. Tested by `make -C example test-display-switch`.

A cartridge has nothing to change: without `KIT_DISPLAY_SWITCH` the kit builds byte for byte as before, with or without `KIT_SCANLINES`. One that opts in gets one more kit variable, so its rooms' variables start a byte later.

## 2026-11-30: scanlines, not flicker

A cartridge may define `KIT_SCANLINES`, and its picture is drawn on every frame, the even strips on each row's top scanline and the odd strips on its bottom one, instead of half the strips a frame at 30 Hz. Asked for by Phosphor Deep, whose text screen flickered. `KIT.md`, "Scanlines, not flicker". Tested by `make -C example test-scanlines`: the example's test on a scanline build, and its screens against the flicker build's, dot for dot.

A cartridge has nothing to change: without `KIT_SCANLINES` the kit builds byte for byte as before. A cartridge that opts in must not rely on the missiles keeping their place through the kit's picture.

## 2026-11-30: the table of rooms may leave the fixed slice

A cartridge may define `ROOMTAB_SLICE` and include `cart_rooms.inc` in that slice itself, and then its rooms cost no fixed slice: each was 7 bytes there. Asked for by Hands-on AI Lab, which had 16 bytes left and about 20 rooms still to build. `KIT.md`, "Room for more rooms". The example is tested both ways (`make -C example test-roomtab`).

A cartridge has nothing to change: without `ROOMTAB_SLICE` the kit is as it was, the same size, the table read in a new order. A cartridge that opts in must also put `ROOMTAB_SLICE` in the window before any read of its own of `RoomSlice`.

## 2026-11-29: quiet when a room starts

The kit sets `AUDV0` and `AUDV1` to 0 whenever a room starts, the menu included. A room may now make sound by writing the sound registers from its work, and SELECT in the middle of a note leaves no drone behind. `KIT.md`, "Sound". Six bytes of the fixed slice.

A cartridge has nothing to change.

## 2026-11-29: the menu has pages

Four rooms to a page, up to 36 rooms. Going down past the fourth turns the page, and line 1 shows `PAGE 1 OF 3` when there is more than one. `NITEMS` may now be 1 to 36.

A cartridge has nothing to change. The menu's variables grew from 4 bytes to 7, which matters to nobody: they are the menu's own.

## 2026-11-29: lifted out of Hands-on AI Lab

The framework as it stood in Hands-on AI Lab's build 0.4, split from that cartridge. Its ROM, rebuilt on the split source, was byte for byte the same in 63 of its 64 slices; the menu's slice differs because the menu's tables were put in a new order.

New in the lift:

- **A kernel of your own.** `RoomKernLo/Hi` in `cart_rooms.inc`, and `HiTail`. A cartridge **must add these two tables**, with 0 for every room that uses the kit's picture.
- **The menu takes 1 to 4 rooms**, from `NITEMS` in the cartridge's main file and `cart_menu.inc`.
- `tools/labtest.py`, `tools/run_rom.py`, `tools/harness.py`, `tools/vendor.py`, and the example cartridge.
