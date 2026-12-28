# The lab kit: manual

The framework under Hands-on AI Lab, lifted out so other cartridges can use it. A **lab cartridge** is a menu and a set of **rooms** for the Atari 2600. Each room is a small program of its own. The kit gives it a picture, text, a cursor, a clock, the joystick, and a way to be tested.

`example/` is a whole cartridge in about 300 lines, with a test. Read it beside this page.

## The cartridge

A 3E cartridge: ROM in **slices** of 2K and up to 32 **banks** of 1K RAM. No processor in it: the console's 6507 does every sum.

- `$F800-$FFFF` is always the last slice: the kit's **fixed slice**.
- Writing *n* to `$3F` puts ROM slice *n* at `$F000-$F7FF`.
- Writing *n* to `$3E` puts RAM bank *n* there instead, read at `$F000-$F3FF` and written at `$F400-$F7FF`.

So when RAM is in the window no room's code is, and only the fixed slice can touch RAM. Every kit routine that does puts the room's slice (`curslice`) back before it returns.

Sizes: `SLICES` × 2K. Use 16 or more: the kit's 6507 model takes anything over 16K as 3E. Emulators cannot tell 3E from its size, so tell them: `--cart 3E` to the atari-2600 checker, `cartridgeType: 'bankswitch_3E'` to Stellerator. Gopher2600 runs 3E up to 128K.

## Starting a cartridge

1. Copy `example/` to a new folder beside the kit.
2. Copy the kit in: `python3 ../atari-lab-kit/tools/vendor.py .` makes `kit/`. In the Makefile set `KIT := kit`.
3. Copy `templates/play/` in as `play/` for the browser player, if wanted, and change the lines in `play/index.html` marked CHANGE: its title, its ROM, and what the keys do.
4. `make` and `make test`.

The cartridge keeps its own copy of the kit, so its repository builds by itself. `kit/VERSION` says which kit it has. Never edit `kit/` in place: see "Changing the kit".

## Designing a lab

The rules every lab follows, from Hands-on AI Lab and Michael's AI Toys. They are about the player, not the code, so the kit cannot check them: check them in review.

For game design beyond labs (open worlds, genre cards, the playtest kit, the provenance card), read the book *Design the Game, Direct the AI* at `books/design-the-game-direct-ai/` (on this machine, `/Volumes/Crucial X9/Projects/books/design-the-game-direct-ai/`). Its notebook is `retroverse/atari-game-design/`. Start a game's brief from the matching genre card in the book's Appendix A.

- **One idea a room.** Written as one sentence at the top of the room's spec: the thing it teaches.
- **Playable in 90 seconds.** Fire from the help page and something happens at once.
- **A "wait, what?" moment**, named in the spec: the push or two after which the player sees the idea for themselves.
- **A spec for every room**, in `docs/rooms/`: the idea, the moment, the screen, the controls, the model, and what it must reproduce.
- **A model and a test.** The room's rule in Python, in whole numbers, and a test that drives the room by joystick and matches it dot for dot ("Testing", below).
- **Name a room for what the player sees.** "Ball on a slope", not "Gradient descent"; the term goes in its help page and its spec.
- **Open on a map, not a list.** A lab opens on a map of its themes: a boat sails between islands, each island a theme holding four to seven rooms, and fire on an island lists its rooms on one screen. A list shows its top and its bottom, and the rooms in its middle go unfound. The map also tells the player what kind of thing a room is before they open it. With it: rooms already visited are marked, a whirlpool goes to one not yet seen, a harbour lists every room A to Z for a teacher, and a lighthouse holds the settings. The islands are the lab's own: decide them with Michael and record them in its decision log.

- **The player's controls beside the picture.** In the browser player the keys, the console's switches and a line or two on the lab sit in a panel to the right of the picture, where a player looks for them; on a phone the panel goes under it. `templates/play/index.html` has this layout, from Wake Diver's player and Hands-on AI Lab's.

The kit has the map: "Opening on a map", below. Hands-on AI Lab built the first one (its decision 52, `docs/rooms/the-map.md`), and the kit's is that map with each lab's picture and regions given to it. A cartridge without it opens on the kit's menu (`kit_menu.inc`).

## What the cartridge provides

| File | What |
|---|---|
| `src/main.asm` | `processor 6502`; `SLICES`, `SL_SQUARES`, `SL_DATA` and its own slice numbers; `include "kit_defs.inc"`; `NITEMS`; each room's variables laid from `ROOMZP`; each slice's `org` and `rorg`; `include "kit_fixed.inc"` last |
| `src/cart_rooms.inc` | The table of rooms: `RoomSlice`, `RoomInitLo/Hi`, `RoomWorkLo/Hi`, `RoomKernLo/Hi`. Room 0 is the menu. In the fixed slice, or in a slice of the cartridge's choosing: "Room for more rooms" |
| `src/cart_menu.inc` | `MenuTitle` (24 characters), `ItemLo`, `ItemHi`, `MenuRoom`, and each room's name (22 characters). The menu shows four at a time, in pages, up to 36: `NITEMS` in the main file says how many. It always opens at the first |
| `src/cart_fixed.inc` | Its own routines for the fixed slice. Usually empty |
| `help.inc`, in slice `SL_DATA` | `HelpLo`, `HelpHi`, and a page for each room that has one |
| A slice `SL_SQUARES` | `include "squares.inc"`: the multiply's tables, 2K exactly |

Two slices are spoken for: the multiply's tables and the data slice. The menu takes a third.

**One name space.** Slices share addresses but dasm has one set of names, so two rooms cannot both have a `Restart`. Start every global label of a room with the room's name.

## A room

A room is two routines and some variables.

```
RoomInit    called once on entering, with the picture clear and the cursor hidden
RoomWork    called twice a frame while the picture is off. A = 0 the first
            time, when the controls are fresh, and 1 the second
```

**Work in units.** A frame gives a room two spells with the picture off: about 3,600 cycles before the picture and about 3,200 after. A room must never run past the end of a spell, or the picture rolls. So work is cut into **units**, each a subroutine that finishes, and each is started only if the timer has room for it:

```
        TIME_LEFT 20            ; carry set if 20 ticks (of 64 cycles) are left
        bcc .out
        jsr MyUnit              ; measured at 17 ticks at most
```

Measure every unit's longest time with `tools/run_rom.py --watch`, and ask for that plus 2 ticks. A unit over about 45 ticks will not fit a spell. Half a line of text is 32 ticks (`TEXT_TICKS`).

**Variables.** Each room has the zero page from `ROOMZP` to `$F3`: 86 bytes, laid over every other room's, since only one room runs at a time. Nothing in them survives leaving the room. The kit's own 30 bytes sit before `ROOMZP`. The stack has `$F4-$FF`.

Scratch a room may use when it is not in a multiply or drawing text: `t0`, `mb`, and the low bytes of `pSL`, `pSH`, `pDL`, `pDH`. Never their high bytes. Text and dots use `mw`, `r0`, `r1`, `r2`.

**Space.** A room's slice is 2K. Text is what fills it: keep help pages in the data slice.

## Room for more rooms

Every room's row in the table of rooms (`cart_rooms.inc`) is 7 bytes, and by default the table is in the fixed slice, which is 2K for everything. A cartridge with many rooms runs out of fixed slice long before it runs out of rooms.

So a cartridge may keep the table in a slice of its own choosing instead: define `ROOMTAB_SLICE` as that slice's number in its main file, before `kit_defs.inc`, and include `cart_rooms.inc` in that slice rather than leaving it to the kit. The menu's slice is a good place:

```
ROOMTAB_SLICE   = SL_MENU
        ...
        org SL_MENU * $800
        rorg $F000
        include "kit_menu.inc"
        include "cart_rooms.inc"
```

Then a room costs no fixed slice at all. The kit reads the table with that slice in the window, a few cycles more at a room's start, at each call of its work, and just before the picture. Anything of the cartridge's own that reads `RoomSlice` must put `ROOMTAB_SLICE` in the window first. `make -C example test-roomtab` builds the example this way and runs its test.

**Leaving out what a cartridge does not use.** Two parts of the fixed slice are there for Hands-on AI Lab and may be of no use to another cartridge: the multiply (`MulSA`, `MulQS`, `MulSSigned`, about 160 bytes) and `DrawCell` with its table of shades (about 150). Define `KIT_NO_MULTIPLY` and the multiply is left out, and the cartridge needs no `SL_SQUARES` slice and no `squares.inc`. Define `KIT_NO_CELLS` and `DrawCell` and its table are left out. Without them the kit builds byte for byte as before. `make -C example test-lean` builds the example with both and runs its test. A cartridge that uses the multiply but never `MulSA`, the slow one, may define `KIT_NO_MULSA` and save its 43 bytes; `MulQS` does not need it. A cartridge that never plots a dot may define `KIT_NO_DOTS`, and `Plot`, `Unplot`, `FlipDot` and `ClearCol` are left out, about 165 bytes (not with `KIT_MAP`, which plots). One with no help pages may define `KIT_NO_HELP`, and `HelpStep` is left out, about 57 bytes, with no `HelpLo` or `HelpHi` to give.

## Opening on a map

A cartridge may open on a map instead of the menu (`src/kit_map.inc`). Room 0 is then a picture of the lab's regions, 96 dots by 64, with a walker the stick moves. Fire on a region lists its rooms, seven to a page; fire on a room goes in, and SELECT or left comes back. Three places besides the regions: every room A to Z, for a teacher; somewhere new, a room not yet visited; and the picture's switch, scanlines or flicker (`KIT_DISPLAY_SWITCH`). Each room has a hut on the map, filled once it has been visited. The rooms visited and where the walker is outlast the rooms, in a RAM bank of the cartridge's (`MAP_RAM`, 2 unless the cartridge says), until the console is switched off or RESET is pressed on the map.

**The map is described once, in Python.** The cartridge writes a `Spec` for the kit's model, `tools/map_model.py`: the picture (as a set of lit dots, a ring round each hut, which `ring()` draws), the regions with their names and rooms, each room's name and hut, a box round each region and place, where the walker starts, its dots, where it may go, and the lines each place shows. `map_model.write(spec, tables, pic)` writes `map_tables.inc` and `map_pic.inc` from it, and checks it first: every room on one region, a list on a page, no boxes overlapping, every line 24 characters. The kit's example has a small one, `example/src/map_spec.py`.

In the main file, before `kit_defs.inc`:

```
KIT_MAP         = 1
MAP_PIC_SLICE   = 1             ; where map_pic.inc goes: 768 bytes
```

The map's variables are `kit_map_zp.inc`, 70 bytes, laid from `ROOMZP` as room 0's. The map is room 0's code: `include "kit_map.inc"` in room 0's slice, which the kit still calls `SL_MENU`, and `MapInit` and `MapWork` are room 0's in the table of rooms. Its code is about 1,260 bytes of that slice, and its tables about 400 bytes, 24 more a region and 6 more a room: with 4 regions and 10 rooms, about 1,820 bytes in all. `include "map_pic.inc"` in slice `MAP_PIC_SLICE`: the picture, 768 bytes, and the rooms' names, 20 bytes each. What is left of that slice is a good place for the table of rooms (`ROOMTAB_SLICE = MAP_PIC_SLICE`). The fixed slice gets `MapKeep`, `MapRow` and `FarRd`, 69 bytes.

The rooms on the map are rooms 1 to N, 32 at most: the map knows a room by its number. A cartridge's menu entries and `cart_menu.inc` are not needed.

**Testing it.** `tools/maptest.py` walks the map beside the model: every region and its list both ways round, into a room from each and back with SELECT, somewhere new, the picture's switch, every room from the A to Z list, the corners and RESET, and after every push compares every dot, both text lines, the cursor and the rooms visited. A cartridge's test is a few lines: `example/tests/test_map.py`. Its other tests go into a room as a teacher would, `MapTest.enter(room)`, or by firing on every room's place, going down the list and firing. `make -C example test-map` builds the example with a map and runs that test.

## The controls

Set by the kit each frame before the first call to a room's work:

| Variable | What |
|---|---|
| `joy` | The stick now. Bit 7 right, 6 left, 5 down, 4 up; 1 is pushed |
| `joyNew` | Pushed this frame and not last |
| `btn` | Bit 7 fire, bit 1 SELECT, bit 0 RESET; 1 is pressed |
| `btnNew` | Pressed this frame and not last |
| `frame` | Counts frames |

SELECT always goes back to the menu: the kit does that. A room moves to another room by storing its number in `nextroom`.

A cartridge that defines `KIT_KEEP_SELECT` keeps SELECT for its rooms instead: the kit no longer goes back to the menu, and each room reads SELECT in `btnNew` (bit 1) and does what it likes with it, going to the menu included. Collateral asked for it, for a chart whose SELECT steps through its colourings, as its spec has it. Without the flag the kit builds byte for byte as before.

The lab's convention, which a room is free to break when it has a reason: fire runs and pauses; while paused, left and right choose a knob and up and down change it; while running, the stick moves the room's cursor; RESET starts the room's subject again.

## The picture

96 dots across and 80 down, one colour (or one a row: "A colour for every row"), from 1K of cartridge RAM. Each frame draws half the columns, so it flickers at 30 Hz, as B3/S23 does, unless the cartridge asks for scanlines (below). Rows 0 to 63 are the picture; the two lines under it are text: the status line at row `ST_ROW` (64) and the knob line at `KN_ROW` (72).

| Routine | What |
|---|---|
| `Plot` | Light the dot at column X, row Y |
| `Unplot` | Put it out |
| `FlipDot` | Turn it over. A = what it was: 0 off, not 0 on, and Z set if it was off |
| `ClearCol` | Clear rows 0 to 63 of column X (0 to 11, 8 dots each). 14 ticks |
| `DrawCell` | Shade the 8 by 8 square at column X (0 to 11), row Y (0 to 7) to level A, 0 to 16 |
| `SetCursor` | Put the cursor (white, 2 dots wide) at column A, row Y. Takes 3 scanlines |
| `cur` | The cursor's row as the kernel counts, 79 − row. Store `$FF` to hide it, or blink it by switching between the two |

All of them use X, Y and A. None checks its arguments: a column past 95 or a row past 79 writes somewhere else.

## Text

24 characters a line: capitals, digits and punctuation (ASCII 32 to 95), 3 dots wide and 5 tall. Characters are drawn **in pairs**, so every string has an even length and starts at an even column.

```
        lda #ST_ROW
        sta trow                ; the picture row of the characters' tops
        lda #0
        sta tcol                ; the column, 0 to 22, even
        STR MyText, 12          ; 12 characters from MyText
```

`DrawStr` is what `STR` calls: `tptr` the characters, `tlen` how many. The characters may be in the room's slice or in zero page (for numbers).

**Help pages** live in the data slice and are drawn by `HelpStep`: A = the half line (0 to 13), X = the page. A room counts the half lines itself, one a unit; `example/src/rooms/hello.inc` shows the loop. A page is seven rows, then seven lines of 24 characters.

## Arithmetic

The 6507 cannot multiply. The kit's multiply is `MulQS`: `mw` (signed 16-bit) times `mb` (0 to 255), the exact 24-bit product in `r0 r1 r2`, about 119 cycles, from 2K of tables. `MulSSigned` takes a signed `mb`. `MulSA` is the slow one without tables. `mw` and `mb` are left as they were.

## Sound

The kit makes none, and leaves the six sound registers to the room: `AUDC0`, `AUDF0`, `AUDV0` and the same for channel 1. A room writes them from its work. A sound lasts until its volume is set to 0, so every sound needs a count of its own.

The kit sets both volumes to 0 whenever a room starts, so a note cannot hang on into the menu when SELECT is pressed in the middle of one.

## Scanlines, not flicker

A cartridge that defines `KIT_SCANLINES` (in its main file, before the kit's includes, or `-DKIT_SCANLINES` to dasm) gets a picture that does not flicker. Each row of the picture is two scanlines; the top one shows the even 8-dot strips and the bottom one the odd strips, on every frame. Every dot is lit 60 times a second, and is one scanline tall with a dark line under it, which looks like a terminal's scanlines. Pairs of characters sit a scanline apart in turn: in a sharp emulator the text has a slight wave, on a television it hardly shows. Phosphor Deep asked for it; nothing else changes, and without `KIT_SCANLINES` the kit builds byte for byte as before.

How: the players sit in the even place on every frame. An ordinary `HMOVE` at the start of each bottom line moves them 8 dots right, and one at the very end of it (cycle 73) moves them 8 back, because an `HMOVE` that late moves every object 8 dots further left than its `HMxx` says. There is no `WSYNC` between a bottom line and the next top line. The kernel is 11 bytes smaller than the flicker one.

What a cartridge with scanlines must know:

- The bottom line starts with an `HMOVE`, so it has the 8-dot black comb at the left edge. The picture starts at dot 32, well clear of it.
- The ball (the cursor) stays put: the kernel sets `HMBL` to 0 and `$80` around the two `HMOVE`s, and clears it after the picture.
- The missiles move 8 dots left for every row the kit draws, because their `HMxx` are 0. Nothing in the kit uses them; a room's kernel that does must place them every frame.
- A room's own kernel works as before (below), and must leave the players where it found them, in the even place.

**Both, chosen while it runs.** A cartridge that defines `KIT_DISPLAY_SWITCH` instead gets both kernels and a kit variable, `flicker`: 0 (at power on) draws scanlines, anything else flicker, from the next frame. A settings page can offer the choice; flicker gives solid letters two scanlines tall, which some prefer on a television or with an emulator's phosphor blending. It costs the fixed slice about 160 bytes more than flicker alone, less when the scanline loop's page has to start fresh: the gap before it then holds `ColWLo`, `ColWHi` and `BitMask`, 32 bytes, if they fit. `make -C example test-display-switch` checks it.

`make -C example test-scanlines` runs the example's test on a scanline build, then plays both builds in the checker and compares the screens dot for dot: one scanline frame against two flicker frames.

## A kernel of your own

A room that needs colour, or blocks, or sprites, can draw the top 64 rows itself and leave the two lines of text to the kit. Give it a kernel in `RoomKernLo/Hi` (`<(MyKernel-1)`, `>(MyKernel-1)`; 0 and 0 for the kit's picture).

The rules, which `example/src/rooms/bars.inc` follows:

- It is entered early in the blank line before the picture, with the room's slice in the window and the stack empty.
- It must `sta WSYNC` to end that line, then draw exactly **128 lines**, and `jmp HiTail` early in its 128th (within the first 40 cycles or so). The kit then draws rows 64 to 79.
- No `jsr`, nothing on the stack: there is no time, and the kit parks the stack pointer on a TIA register for its own lines.
- It cannot read cartridge RAM, because its own slice is in the window. Its picture has to come from zero page or ROM.
- Leave as found: `NUSIZ0` and `NUSIZ1` (6), `GRP0` and `GRP1` (0), `COLUP0`, `COLUP1`, the players' positions, `COLUPF`, `CTRLPF`, and the playfield registers and `COLUBK` back to 0 before `HiTail`. The kit's text is drawn with both players.
- The ball is the kit's cursor. A kernel may use it, the missiles, the playfield and the background.

## A colour for each line of text

A cartridge that defines `KIT_TEXT_COLOUR` and a macro `TEXT_COLOUR` gives each of the two lines of text, rows 64 to 71 and rows 72 to 79, a colour of its own. The kit draws one blank line between rows 63 and 64 and one between rows 71 and 72, and changes the colour in them.

- The macro starts with A = 8 for the first line and 16 for the second, and leaves the colour in X. It has 24 cycles at most, and changes nothing but A, X and the flags. The picture's RAM bank is in the window, and bytes 243 to 254 of its pages are not shown, so the colours can be kept there: `tax`, `lda TEXTCOL-8,x`, `tax`. Starting a room clears them.
- The room sets `COLUP0` and `COLUP1` for the rows above in the first part of its work, every frame, since the text has changed them.
- The picture is 162 lines and the second picture-off part two shorter (`OS_TIM` is 50).
- A kernel of a room's own draws **129 lines** before `HiTail`, not 128, and leaves the first line's colour in `COLUP0` and `COLUP1`. The kit sees to the second's.
- A kernel that draws fewer rows can hand back at `HiGo` with Y = 79 less the next row, early in its last line. For Y over 15 the kit draws both blank lines itself.
- `r2` (`TEXTGAP`) is the kit's while the picture is drawn: a room may not keep anything in it from the first part of its work to the second.

It takes about 60 bytes of the fixed slice. Lot & Block uses it.

## A colour for every row

A cartridge that defines `KIT_ROW_COLOUR` gives each of the picture's 80 rows a colour of its own, text and all, with either kernel or both, and keeps the cursor. The picture stays 96 by 80: one row has one colour, all the way across. Many Worlds did it first, without a cursor. Hands-on AI Lab asked for it.

The colours are a table of 80 bytes in cartridge RAM. A room fills it from a **list**: pairs of bytes, how many rows and their colour, from the top. The cartridge numbers its lists: list *n* is room *n*'s own, 0 is the menu's, and the rest are help pages and anything else.

- **When a room starts**, its help page's list goes in (`HelpRows`). **Fire on the help page** puts in the room's own. A room does nothing for either. A room without a help page gives its own number in `HelpRows`.
- **`ROWS n`** in a room's work puts in list *n* from the next frame: a warning in red, a new level's colours. It stores `$80 + n` in `nextroom`, so do not use it after choosing another room in the same frame.
- With `KIT_MAP`, the map's list *n* has the colours of list `MAP_ROWS + n - 1`.

To use it:

1. In the main file, before `kit_defs.inc`: `KIT_ROW_COLOUR = 1`; `KIT_ROW_RAM`, a RAM bank whose bytes `$300` to `$34F` nothing else uses, never bank 0; and `KIT_FAR`, a slice.
2. In slice `KIT_FAR`: `include "kit_far.inc"`, then the lists. `tools/rows.py` writes them: describe each screen with `bands((0, 0xCA), (64, 0x0E), (72, 0x1C))` and call `write()`. `example/src/rows_spec.py` is a small one.

What it costs and changes:

- **No zero page.** The fixed slice is about the same size as before: the start-up code and the reading of the controls move to `kit_far.inc` to pay for it.
- About 30 cycles of the first picture-off part, every frame, and about 20 ticks in a frame that puts a list in. **Run the cartridge's tests again**: a unit that asks for less time than it takes may have been lucky until now. Two of Hands-on AI Lab's had been.
- The cursor is drawn one scanline lower.
- `nextroom` is `$FE` while a help page is on show, and `$FF` otherwise. A room may only write a room's number there, or use `ROWS`.
- A kernel of a room's own draws its 128 lines as before; rows 64 to 79 then take their colours from the table, and `COLUP0` and `COLUP1` need not be put back.
- Not with `KIT_TEXT_COLOUR`, which it replaces.

`make -C example test-row-colour` reads the colours off the television chip, with each kernel.

## Testing

The pattern every room in Hands-on AI Lab follows:

1. Write the room's rule as a **Python model** in whole numbers the 6507 can match.
2. Drive the room with the joystick in the kit's cycle-exact 6507 and compare its variables and its picture with the model's, exactly.
3. Check that every frame is 262 lines, no read or write strays, and the stack stays clear.

```python
from labtest import Lab, report
lab = Lab("build/my.bin", "build/my.sym")
lab.press("D"); lab.press(fire=True)      # a push: 3 frames held, 3 let go
lab.z("room")                             # a zero-page variable by name
lab.picture()                             # {(column, row)} of lit dots
lab.text(64, G)                           # a line of text read off the screen
lab.finish(results); report(results)
```

`tools/run_rom.py` runs a ROM frame by frame, prints frames that are not 262 lines, the longest each watched routine took, and the last 40 instructions if the 6507 crashes. `tools/look.py` lays two frames over each other, which is what the eye sees of the 96 by 80 picture.

The 6507 model (`tools/vcs.py`) draws nothing and does not model paddles. For pictures use the atari-2600 checker with `--cart 3E`, or Gopher2600 (`tests/3e/gopher_run.py`).

## What the kit does not have yet

| Missing | So |
|---|---|
| Room data in cartridge RAM | A room has 86 bytes of its own and no more. 31 RAM banks sit unused |
| A sound driver | A room writes the sound registers itself: "Sound", above |
| Paddles, SaveKey, AtariVox | Joystick only |
| A colour picture | One colour a row at most ("A colour for every row"), unless a room brings a kernel of its own |

## Changing the kit

The kit has its own repository. Two cartridges, perhaps two people or two sessions, depend on it.

1. Change it **in the kit's repository**, never in a cartridge's `kit/`.
2. Before: `git pull`, and look at `git status`. If somebody else's change is half done there, wait.
3. One change at a time. Run `make test` in the kit. Commit at once.
4. Add a line to `CHANGES.md`: what changed, and what a cartridge must do when it copies the new kit in.
5. In the cartridge: `python3 ../atari-lab-kit/tools/vendor.py .`, then the cartridge's own tests.

A change must not move or rename what cartridges already use without saying so in `CHANGES.md`. The fixed slice is 2K for everything: spend it slowly.

## Things that have bitten already

- **Reading `INTIM` after the timer runs out clears `TIMINT`'s flag.** Use `TIME_LEFT` to check the time and `WAIT_TIMER` to wait. Never write a bare `bit TIMINT / bpl` wait.
- **A `sta (zp),y` to RAM's write half must not cross a page**: the 6507's first, uncorrected access reads the write half and stores rubbish there.
- **Pushing an address for `rts`: high byte first.**
- **`lda #0 / bne` is not a branch.**
- **A byte used as a counter and then as flags keeps stray bits.** Store the new value; do not `ora` into the old.
- **`lda TABLE,y` on a zero-page table** is assembled as absolute,Y: 3 bytes, 4 cycles.
- **The checker's `--tap` holds for 10 frames**: two taps 10 frames apart are one press.
- **The checker's emulator shows one 260-line frame, number 51**, on these ROMs whatever they do. The 6507 model and Gopher2600 show 262 there.
