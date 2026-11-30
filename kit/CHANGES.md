# Changes to the kit

Newest first. Each entry says what a cartridge must do when it copies this kit in.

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
