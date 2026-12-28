; Phosphor Deep: a roguelike for the Atari 2600, on the lab kit.
; The kit gives a 96 by 80 dot picture in cartridge RAM (24 characters by
; 13 lines of text), a menu, input and a frame clock. kit/KIT.md explains it.

        processor 6502

SLICES          = 16            ; 32K: 2K slices, the last is the kit's fixed slice. 1, 2, 13 and 14 are empty
SL_MENU         = 0
SL_DEEP         = 3             ; the game
SL_OPTS         = 4             ; the options page
SL_GEN          = 5             ; the level slice: the generator, the monsters' turn
SL_TEXT         = 6             ; the text slice: composing the screen's lines, and the text
SL_TURN         = 7             ; the turn's slice: the monsters' turn after the player's
SL_WORLD        = 8             ; the world slice: the world map's chart, and passwords
SL_SCREEN       = 9             ; the screens slice: the lines of the map and the CONTINUE screen
SL_CODE         = 11            ; the code's page: the adventure as a QR code
SL_PACK         = 12            ; and what the code says
KIT_NO_MULTIPLY = 1             ; parts of the kit the game does not use
KIT_NO_HELP     = 1
KIT_NO_CELLS    = 1
KIT_DISPLAY_SWITCH = 1          ; scanlines or flicker, the player chooses (KIT.md)
KIT_ROW_COLOUR  = 1             ; a colour for every row (KIT.md): tools/mkrows.py
KIT_ROW_RAM     = 10            ; its table's RAM bank: the levels have 1 to 9
KIT_FAR         = 10            ; and the slice of the kit's far part and the lists

ROOMTAB_SLICE   = SL_MENU       ; the table of rooms beside the menu, not in the fixed slice
        include "kit_defs.inc"

NITEMS          = 3
ROOM_DEEP       = 1
ROOM_OPTS       = 2
ROOM_PASS       = 3             ; the game's room, from its CONTINUE screen
ROOM_CODE       = 4             ; the code's page

; The settings, which every room keeps: the kit clears no room's variables,
; and these come before all of them. 0 at power on is the default. The
; display's setting is the kit's own variable, flicker.
        org ROOMZP
OPT_SOUND       ds 1            ; 0 on, 1 off
OPT_PHOS        ds 1            ; the phosphor: 0 by depth, 1 green, 2 amber, 3 white
OPT_WALK        ds 1            ; a held stick: 0 normal, 1 fast, 2 slow
OPT_MON         ds 1            ; monsters: 0 as the left difficulty switch, 1 normal, 2 hard
OPT_HEAL        ds 1            ; healing: 0 as the right difficulty switch, 1 normal, 2 slow
RNG             ds 2            ; the random numbers (gen.inc), kept from game to game
CARTZP                          ; the rooms' own variables, laid over one another

        org CARTZP
        include "kit_menu_zp.inc"
MENUZP_END
        org CARTZP
        include "rooms/deep_zp.inc"
DEEPZP_END
        org CARTZP
        include "rooms/opts_zp.inc"
OPTSZP_END
        IF MENUZP_END > $F4 || DEEPZP_END > $F4 || OPTSZP_END > $F4
            ECHO "a room's variables leave under 12 bytes for the stack"
            ERR
        ENDIF
ZPEND   = DEEPZP_END

        include "rooms/code_zp.inc"
        include "rooms/rand.inc"
        include "send.inc"

        seg code

        org SL_MENU * $800
        rorg $F000
        include "kit_menu.inc"
        include "cart_rooms.inc"

        org 1 * $800
        rorg $F000
        ds 2 * $800, $FF

        org SL_DEEP * $800
        rorg $F000
        include "rooms/deep.inc"
        ECHO "slice 3, game:", [$F800 - *]d, "bytes free"

        org SL_OPTS * $800
        rorg $F000
        include "rooms/opts.inc"
        ECHO "slice 4, options:", [$F800 - *]d, "bytes free"

        org SL_GEN * $800
        rorg $F000
        include "rooms/gen.inc"
        ECHO "slice 5, level:", [$F800 - *]d, "bytes free"

        org SL_TEXT * $800
        rorg $F000
        include "rooms/text.inc"
        ECHO "slice 6, text:", [$F800 - *]d, "bytes free"
        IF TextGo != FarGo
            ECHO "TextGo must be at FarGo's address"
            ERR
        ENDIF

        org SL_TURN * $800
        rorg $F000
        include "rooms/turn.inc"
        ECHO "slice 7, turn:", [$F800 - *]d, "bytes free"
        IF TurnGo != FarGo
            ECHO "TurnGo must be at FarGo's address"
            ERR
        ENDIF

        org SL_WORLD * $800
        rorg $F000
        include "rooms/world.inc"
        ECHO "slice 8, world:", [$F800 - *]d, "bytes free"
        IF WorldGo != FarGo
            ECHO "WorldGo must be at FarGo's address"
            ERR
        ENDIF

        org SL_SCREEN * $800
        rorg $F000
        include "rooms/screens.inc"
        ECHO "slice 9, screens:", [$F800 - *]d, "bytes free"
        IF ScreenGo != FarGo
            ECHO "ScreenGo must be at FarGo's address"
            ERR
        ENDIF

        org KIT_FAR * $800
        rorg $F000
        include "kit_far.inc"
        include "rows.inc"
        ECHO "slice 10, the rows' colours:", [$F800 - *]d, "bytes free"

        org SL_CODE * $800
        rorg $F000
        include "rooms/code.inc"

        org SL_PACK * $800
        rorg $F000
        include "rooms/pack.inc"

        org 13 * $800
        rorg $F000
        ds (SLICES - 14) * $800, $FF

        include "kit_fixed.inc"
