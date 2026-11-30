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
3. Copy `templates/play/` in for the browser player, if wanted.
4. `make` and `make test`.

The cartridge keeps its own copy of the kit, so its repository builds by itself. `kit/VERSION` says which kit it has. Never edit `kit/` in place: see "Changing the kit".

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

The lab's convention, which a room is free to break when it has a reason: fire runs and pauses; while paused, left and right choose a knob and up and down change it; while running, the stick moves the room's cursor; RESET starts the room's subject again.

## The picture

96 dots across and 80 down, one colour, from 1K of cartridge RAM. Each frame draws half the columns, so it flickers at 30 Hz, as B3/S23 does, unless the cartridge asks for scanlines (below). Rows 0 to 63 are the picture; the two lines under it are text: the status line at row `ST_ROW` (64) and the knob line at `KN_ROW` (72).

| Routine | What |
|---|---|
| `Plot` | Light the dot at column X, row Y |
| `Unplot` | Put it out |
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

**Both, chosen while it runs.** A cartridge that defines `KIT_DISPLAY_SWITCH` instead gets both kernels and a kit variable, `flicker`: 0 (at power on) draws scanlines, anything else flicker, from the next frame. A settings page can offer the choice; flicker gives solid letters two scanlines tall, which some prefer on a television or with an emulator's phosphor blending. It costs the fixed slice about 160 bytes more than flicker alone, some of it padding that keeps the scanline loop inside a page. `make -C example test-display-switch` checks it.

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
| A colour picture | One colour, unless a room brings a kernel of its own |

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
