; kit_defs.inc: the lab kit's constants, macros and shared variables.
;
; A lab cartridge is a 3E cartridge for the Atari 2600: slices of 2K ROM and
; up to 32 banks of 1K RAM. The 6507 does every sum; the cartridge only
; switches memory.
;   - $F800-$FFFF is always the last slice: the kit's fixed part, kit_fixed.inc;
;   - writing n to $3F puts ROM slice n at $F000-$F7FF;
;   - writing n to $3E puts RAM bank n there instead, read at $F000-$F3FF,
;     written at $F400-$F7FF.
; Code that touches RAM therefore runs from the fixed slice, and puts the
; caller's slice (curslice) back before it returns.
;
; Waiting for the timer watches INTIM, never TIMINT alone. Reading INTIM after
; the timer has run out clears TIMINT's flag, so a room that checks the time a
; moment too late would leave a TIMINT wait waiting for ever. Rooms check the
; time with TIME_LEFT, which treats a run-out timer as no time.
;
; Never write to the RAM through an indexed address that crosses a page:
; the 6507 first reads the uncorrected address, and a read of the write
; half stores whatever is on the bus there.
;
; The cartridge's main file sets `processor 6502` and SLICES, SL_SQUARES and
; SL_DATA, includes this file, lays its rooms' variables from ROOMZP, places
; its slices, and includes kit_fixed.inc last. KIT.md has the whole contract.
; NTSC, documented opcodes only.

        include "vcs.h"
        include "kit_macros.inc"

    IFNCONST KIT_NO_MULTIPLY
SQ_SLICE        = SL_SQUARES    ; tells mul.inc to switch the tables in
    ENDIF

; The picture's kernels (KIT.md, "Scanlines, not flicker"): flicker by
; default, scanlines with KIT_SCANLINES, both with KIT_DISPLAY_SWITCH, when
; the variable flicker chooses each frame.
    IFCONST KIT_DISPLAY_SWITCH
KIT_SCAN        = 1
KIT_FLICK       = 1
    ELSE
      IFCONST KIT_SCANLINES
KIT_SCAN        = 1
KIT_FLICK       = 0
      ELSE
KIT_SCAN        = 0
KIT_FLICK       = 1
      ENDIF
    ENDIF
    IFCONST KIT_ROW_COLOUR
      IFCONST KIT_TEXT_COLOUR
        ECHO "KIT_ROW_COLOUR colours the text too: not with KIT_TEXT_COLOUR"
        ERR
      ENDIF
ROWCOL          = $F300         ; the table of rows: 80 colours in RAM bank KIT_ROW_RAM, by 79 - row
    ENDIF
RAM_PIC         = 0             ; the RAM bank that holds the picture
ROOM_MENU       = 0             ; room 0 is always the menu

VB_TIM          = 62            ; picture off from line 3 to line 55
    IFCONST KIT_TEXT_COLOUR
OS_TIM          = 50            ; and from line 219: the blank lines over each line of text (KIT.md) are two more
    ELSE
OS_TIM          = 52            ; and from line 217 to line 261
    ENDIF
CLEAR_UNITS     = 8             ; clearing the picture: 8 units of 128 bytes
CELL_COL        = $CA           ; the picture's colour, B3/S23's green
CURSOR_COL      = $0E           ; the cursor's: white
X0              = 32            ; the picture's left edge on the screen, in colour clocks
TEXT_TICKS      = 32            ; timer ticks a half line of text needs: 2,048 cycles
ST_ROW          = 64            ; every room's status line
KN_ROW          = 72            ; and its knob line

; ---------------------------------------------------------------- zero page
        seg.u vars
        org $80
; the framework
frame   ds 1
curslice ds 1                   ; the ROM slice to put back after touching RAM
room    ds 1
nextroom ds 1                   ; $FF: stay. Otherwise the room to start next frame
clearing ds 1                   ; starting a room: 2-9 clear a piece of the picture, 1 the room's start
joy     ds 1                    ; joystick, 1 = pushed: bit 7 right, 6 left, 5 down, 4 up
joyNew  ds 1                    ; pushed this frame and not last
btn     ds 1                    ; 1 = pressed: bit 7 fire, 1 select, 0 reset
btnNew  ds 1
tcol    ds 1                    ; text: column 0-23, even
trow    ds 1                    ; text: picture row 0-74 of the characters' top
tptr    ds 2                    ; text: the characters
tlen    ds 1                    ; text: how many, even
cur     ds 1                    ; the cursor's row, as the kernel counts: 79 - row. $FF: none
    IFCONST KIT_DISPLAY_SWITCH
flicker ds 1                    ; the picture: 0 scanlines (at power on), else flicker
    ENDIF
; the multiply (src/maths/mul.inc)
mw      ds 2
mb      ds 1
r0      ds 1
r1      ds 1
r2      ds 1
t0      ds 1
pSL     ds 2
pSH     ds 2
pDL     ds 2
pDH     ds 2
; Text and drawing use the multiply's result bytes as scratch: no room
; draws in the middle of a multiply.
g1      = r0
g2      = r1
gy      = r2
TEXTGAP = r2                    ; while the picture is drawn, with KIT_TEXT_COLOUR: the row to stop after, as the kernel counts
wp      = mw                    ; and mw+1

; Each room's own variables start here, laid over one another: only one
; room runs at a time, and starting a room starts its variables afresh.
; Every block must end by $F4, which leaves 12 bytes for the stack.
ROOMZP
