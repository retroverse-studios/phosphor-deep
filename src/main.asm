; Phosphor Deep: a roguelike for the Atari 2600, on the lab kit.
; The kit gives a 96 by 80 dot picture in cartridge RAM (24 characters by
; 13 lines of text), a menu, input and a frame clock. kit/KIT.md explains it.

        processor 6502

SLICES          = 16            ; 32K: 2K slices, the last is the kit's fixed slice
SL_MENU         = 0
SL_SQUARES      = 1             ; the kit's multiply tables (the kit needs them)
SL_DATA         = 2             ; help pages
SL_DEEP         = 3             ; the game
KIT_SCANLINES   = 1             ; the whole picture every frame, no flicker (KIT.md)

        include "kit_defs.inc"

NITEMS          = 1
ROOM_DEEP       = 1
HELP_DEEP       = 0
RAM_MAP         = 1             ; cartridge RAM bank holding the level

        org ROOMZP
        include "kit_menu_zp.inc"
MENUZP_END
        org ROOMZP
        include "rooms/deep_zp.inc"
DEEPZP_END
        IF MENUZP_END > $F4 || DEEPZP_END > $F4
            ECHO "a room's variables leave under 12 bytes for the stack"
            ERR
        ENDIF
ZPEND   = DEEPZP_END

        seg code

        org SL_MENU * $800
        rorg $F000
        include "kit_menu.inc"

        org SL_SQUARES * $800
        rorg $F000
        include "squares.inc"

        org SL_DATA * $800
        rorg $F000
        include "help.inc"

        org SL_DEEP * $800
        rorg $F000
        include "rooms/deep.inc"
        ECHO "slice 3, game:", [$F800 - *]d, "bytes free"

        org 4 * $800
        rorg $F000
        ds (SLICES - 5) * $800, $FF

        include "kit_fixed.inc"
