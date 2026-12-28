# Changes to the kit

Newest first. Each entry says what a cartridge must do when it copies this kit in.

## 2026-12-28: each line of text has its own colour (KIT_TEXT_COLOUR)

With `KIT_TEXT_COLOUR` the two lines of text shared one colour. Each now has its own, with a blank line over each. A cartridge that uses it must do three things: `TEXT_COLOUR` is told the line in A (8 or 16), the picture is one line longer, so run the tests again, and `r2` is the kit's while the picture is drawn. Asked for by Lot & Block, which shows what the stick and fire will do in blue and what to know in white.

A cartridge that does not define it has nothing to change: the kit builds byte for byte as before.

## 2026-12-28: the page check looks for colour, not green

`tools/check_page.py` failed a first screen of white and coloured lines. It now asks that a fifth of the lit dots have a colour, so a picture without any still fails. A cartridge has nothing to change.

## 2026-12-28: a colour for every row (KIT_ROW_COLOUR)

A cartridge may define `KIT_ROW_COLOUR`, and each of the picture's 80 rows has a colour of its own, with the cursor kept, with scanlines, flicker or both. No zero page. New files: `src/kit_far.inc`, which goes in a slice of the cartridge's choosing, and `tools/rows.py`, which writes the lists of colours. `kit_map.inc` colours its lists too. Asked for by Hands-on AI Lab. `KIT.md`, "A colour for every row"; `make -C example test-row-colour`.

A cartridge has nothing to change: without it the kit builds byte for byte as before. One that opts in must run its own tests again: the kit takes about 30 cycles more of each frame.

## 2026-12-28: the two lines of text may have their own colour (KIT_TEXT_COLOUR)

A cartridge may define `KIT_TEXT_COLOUR` and a macro `TEXT_COLOUR`, and rows 64 to 79 are drawn in the colour the macro gives, after one blank line. Asked for by Lot & Block, whose text ran into its map. `KIT.md`, "A colour for the text", has the rules: a room sets its own colour every frame, and a kernel of a room's own draws 129 lines.

A cartridge has nothing to change: without it the kit builds byte for byte as before.

## 2026-12-02: the dots and the help pages may be left out (KIT_NO_DOTS, KIT_NO_HELP)

A cartridge may define `KIT_NO_DOTS`, and `Plot`, `Unplot`, `FlipDot` and `ClearCol` are left out of the fixed slice: about 165 bytes. It may define `KIT_NO_HELP`, and `HelpStep` and its table are left out, about 57 bytes, and it needs no `HelpLo` or `HelpHi`. Asked for by Please Go On, which draws only text and whole pictures, and needed 160 bytes of the fixed slice for a font of 96 characters. `KIT.md`, "Room for more rooms". The map plots dots, so `KIT_MAP` with `KIT_NO_DOTS` stops the build. The example uses all of them, so no test of the example defines either; Please Go On builds with both and runs its tests.

A cartridge has nothing to change: without them the kit builds byte for byte as before.

## 2026-12-01: a cartridge may keep SELECT for its rooms (KIT_KEEP_SELECT)

SELECT from any room went back to the menu, always. A cartridge that defines `KIT_KEEP_SELECT` now keeps SELECT for its rooms: the kit leaves it in `btnNew` (bit 1) and does nothing else, and each room decides, going to the menu included. Collateral asked for it: its spec has SELECT step through the chart's colourings. Without the flag the kit builds byte for byte as before; with it the fixed slice is 12 bytes smaller. Nothing to change in a cartridge that does not define it.

## 2026-12-01: the browser player's page, controls beside the picture

`templates/play/` had the emulator and no page, so each lab wrote its own. It now has `index.html`: the picture with a panel to its right holding the keys, the console's switches (SELECT, RESET, FULL SCREEN) and a line or two on the lab, the panel going under the picture on a phone. It is Hands-on AI Lab's player, laid out as Wake Diver's is. `KIT.md` makes it a rule of design. A cartridge with its own player may keep it, or copy the page in and change the lines marked CHANGE: its title, its ROM, and what the keys do. Keep the page's background off pure black, so `check_page.py` finds the picture.

## 2026-12-01: check_page.py finds the picture wherever the player puts it

`tools/check_page.py` cut the emulator's picture out of its screenshot where the first players drew it, centred with the switches under it. Hands-on AI Lab's player now has its controls in a panel beside the picture, as Wake Diver's does, and the cut took in the panel's grey text, so the green check failed with the cartridge working. The picture is now found as the box of black pixels: the page round it is dark blue, never black. It passes with either layout. Nothing to change in a cartridge.

## 2026-12-01: a cartridge may open on a map (KIT_MAP)

Hands-on AI Lab's map of islands, made the kit's: `src/kit_map.inc` and `kit_map_zp.inc`, its model `tools/map_model.py`, which also writes a cartridge's tables and picture, and `tools/maptest.py`, which walks it beside the model. A cartridge describes its map as a `Spec` in Python: its picture, its regions and rooms, a box round each place. Asked for by Hands-on Algorithms Lab, which opens on it. `KIT.md`, "Opening on a map". The example opens on a map of two regions with `make -C example test-map`.

A cartridge without `KIT_MAP` has nothing to change, and builds byte for byte as before. To open on the map: the steps in `KIT.md`. Hands-on AI Lab's own map has its own `MapKeep` and `FarRd` in its fixed slice, which must come out when it moves to the kit's; the kit's keeps two bytes of mark, not one, and nine bytes in all where it kept eight. Its walker is its boat.

## 2026-12-01: the scanline loop's gap holds the picture's tables

With scanlines, the scanline kernel's loop must start a fresh page when it would otherwise cross one, and the bytes before it were padding. If 32 bytes or more are free there, `ColWLo`, `ColWHi` and `BitMask` now go in the gap instead of later in the fixed slice. Asked for by Hands-on AI Lab, 18 bytes short for its display switch. `KIT.md`, "Scanlines, not flicker".

A cartridge has nothing to change. Without scanlines, or when the gap is too small, the kit builds byte for byte as before. The tables keep their names, so code that reads them is unchanged.

## 2026-12-01: FlipDot, beside Plot and Unplot

The kit has `FlipDot`: turn the dot at column X, row Y over, and say what it was (A, and Z set if it was off). `Unplot` now shares its code, so the two cost 9 bytes more than `Unplot` did alone, and `Unplot` takes about 15 cycles more. Asked for by Hands-on AI Lab, which had its own `FlipDot` in its fixed slice and needed the room for a display switch. `KIT.md`, "The picture". The example does not use either; Hands-on AI Lab's tests drive both through eight rooms.

A cartridge with its own `FlipDot` must take it out, or rename it, before copying this kit in. A unit of work that calls `Unplot` many times should be measured again.

## 2026-12-01: MulSA may be left out

A cartridge may define `KIT_NO_MULSA`, and `MulSA`, the slow multiply without tables, is left out of the fixed slice: 43 bytes. Asked for by Hands-on AI Lab, which never calls it and needed the fixed slice for both kernels and a display switch. `KIT.md`, "Room for more rooms". Tested by `make -C example test-roomtab`, which now defines it too, and `tests/test_mul.py` still checks `MulSA` itself.

A cartridge has nothing to change: without it the kit builds byte for byte as before.

## 2026-12-01: designing a lab, and a lab opens on a map

`KIT.md` has a new section, "Designing a lab": the rules every lab follows (one idea a room, 90 seconds, a "wait, what?" moment, a spec, a model and a test, rooms named for what the player sees), and a new one from Michael: a lab opens on a map of its themes, islands of rooms, not on a list. Hands-on AI Lab is building the first map; the kit will have it after that.

A cartridge has nothing to change yet. Each lab should choose its islands with Michael.

## 2026-11-30: the multiply and the shaded squares may be left out

A cartridge may define `KIT_NO_MULTIPLY`, and the multiply is left out of the fixed slice and needs no `SL_SQUARES` slice, or `KIT_NO_CELLS`, and `DrawCell` and its table of shades are left out. Asked for by Hands-on Algorithms Lab, which uses neither and needed the fixed slice for both kernels and a display switch. `KIT.md`, "Room for more rooms". Tested by `make -C example test-lean`.

A cartridge has nothing to change: without them the kit builds byte for byte as before.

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
