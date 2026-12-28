; Phosphor Deep: the options page, room 2, from the title's second entry.
;
; Six settings, one a line. Up and down choose one, left and right change
; it, fire goes back to the title (SELECT does too: the kit's). A change
; takes effect at once: the display from the next frame (the kit's
; variable flicker), the phosphor's colour on this page as well.
;
; Thirteen lines, as the game's: 0 the title, 2-7 the settings, 9-11 the
; keys, 12 the pause switch. A changed line is marked dirty and redrawn a
; half line a unit, while the frame has time.

NOPTS           = 6
OPT_LINE0       = 2             ; the first setting's line
NLINES          = 13

        SUBROUTINE
OptsInit
        lda #0
        sta OSEL
        sta OHALF
        lda #$FF                ; every line
        sta ODIRTY
        lda #$1F
        sta ODIRTY+1
        jmp OptsColour

; A = 0 in the frame's first spell (input is fresh), 1 in the second.
        SUBROUTINE
OptsWork
        sta ospell
        lda ospell
        bne .units
        jsr OptsInput
.units  TIME_LEFT TEXT_TICKS+4
        bcc .out
        jsr OptsUnit
        bcs .units
.out    rts

; ---------------------------------------------------------------- input
        SUBROUTINE
OptsInput
        lda btnNew
        bpl .nf
        lda #ROOM_MENU          ; fire: back to the title
        sta nextroom
        rts
.nf     lda joyNew
        asl                     ; right
        bcs .right
        asl                     ; left
        bcs .left
        asl                     ; down
        bcs .down
        asl                     ; up
        bcs .up
        rts
.down   ldx OSEL
        jsr MarkOpt             ; its line loses the mark
        inx
        cpx #NOPTS
        bne .sel
        ldx #0
        beq .sel
.up     ldx OSEL
        jsr MarkOpt
        dex
        bpl .sel
        ldx #NOPTS-1
.sel    stx OSEL
        jmp MarkOpt
.right  ldx OSEL
        jsr GetOpt
        clc
        adc #1
        cmp OptCount,x
        bcc .set
        lda #0                  ; round to the first
        beq .set
.left   ldx OSEL
        jsr GetOpt
        sec
        sbc #1
        bpl .set
        lda OptCount,x          ; round to the last
        sec
        sbc #1
.set    ldy OptAddr,x
        sta $0000,y
        jsr MarkOpt
        cpx #2                  ; the phosphor: show it now
        beq OptsColour
        rts

; MarkOpt: setting X's line to be drawn again. Keeps X.
MarkOpt lda OptBit+OPT_LINE0,x
        ora ODIRTY
        sta ODIRTY
        rts

; GetOpt: setting X's value in A. Keeps X.
GetOpt  ldy OptAddr,x
        lda $0000,y
        rts

; OptsColour: this page in the chosen phosphor, or, by depth, its own colours.
OptsColour
        ldx OPT_PHOS
        lda PhosRows,x
        sta nextroom            ; (as the kit's ROWS)
        rts

; ---------------------------------------------------------------- drawing
; OptsUnit: draw one half line. Carry clear if nothing is left to draw.
; A line's dirty bit is cleared as its left half is drawn, so a change in
; the middle of a line marks it again and it is drawn whole once more.
        SUBROUTINE
OptsUnit
        lda OHALF
        bne .right
        ldx #0                  ; the first dirty line
.f      txa
        and #7
        tay
        lda OptBit,y
        cpx #8
        bcs .hi
        and ODIRTY
        bne .got
        beq .next
.hi     and ODIRTY+1
        bne .got
.next   inx
        cpx #NLINES
        bne .f
        clc
        rts
.got    eor #$FF                ; clear its bit
        cpx #8
        bcs .chi
        and ODIRTY
        sta ODIRTY
        bcc .left
.chi    and ODIRTY+1
        sta ODIRTY+1
.left   stx oline
        lda #1
        sta OHALF
        lda #0
        jsr DrawHalf
        sec
        rts
.right  lda #0
        sta OHALF
        ldx oline
        lda #12
        jsr DrawHalf
        sec
        rts

; DrawHalf: line X, the half starting at column A (0 or 12).
        SUBROUTINE
DrawHalf
        sta tcol
        lda OptRow,x
        sta trow
        lda #12
        sta tlen
        txa
        sec
        sbc #OPT_LINE0
        cmp #NOPTS
        bcs .text               ; not a setting: a line of fixed text
        tax                     ; X = the setting
        lda tcol
        bne .value
        lda #" "                ; left half: the mark, then the name
        cpx OSEL
        bne .m
        lda #">"
.m      sta obuf
        lda #" "
        sta obuf+1
        ldy OptNameOff,x
        ldx #2
.c      lda OptNames,y
        sta obuf,x
        iny
        inx
        cpx #12
        bne .c
        lda #<obuf
        sta tptr
        lda #>obuf
        sta tptr+1
        jmp DrawStr
.value  jsr GetOpt              ; right half: the value's name
        clc
        adc OptFirst,x
        tay
        lda ValLo,y
        sta tptr
        lda ValHi,y
        sta tptr+1
        jmp DrawStr
.text   lda TextLo,x
        clc
        adc tcol
        sta tptr
        lda TextHi,x
        adc #0
        sta tptr+1
        jmp DrawStr

; ---------------------------------------------------------------- tables
OptBit    .byte 1, 2, 4, 8, 16, 32, 64, 128
OptRow .byte 0, 6, 12, 18, 24, 30, 36, 42, 48, 54, 60, 66, 72

; The settings: where each is kept, how many values, its first value's name.
OptAddr .byte flicker, OPT_SOUND, OPT_PHOS, OPT_WALK, OPT_MON, OPT_HEAL
OptCount .byte 2, 2, 4, 3, 3, 3
OptFirst .byte 0, 2, 4, 8, 11, 14
OptNameOff .byte 0, 10, 20, 30, 40, 50
OptNames
        .byte "DISPLAY   "
        .byte "SOUND     "
        .byte "PHOSPHOR  "
        .byte "WALK      "
        .byte "MONSTERS  "
        .byte "HEALING   "

; The phosphor's list of colours, for the kit (tools/mkrows.py).
PhosRows .byte $80+ROOM_OPTS, $80+ROWS_ONE, $80+ROWS_ONE+1, $80+ROWS_ONE+2

ValLo   .byte <V0, <V1, <V2, <V3, <V4, <V5, <V6, <V7, <V8, <V9, <V10, <V11, <V8, <V13, <V14, <V8, <V10
ValHi   .byte >V0, >V1, >V2, >V3, >V4, >V5, >V6, >V7, >V8, >V9, >V10, >V11, >V8, >V13, >V14, >V8, >V10
V0      .byte "SCANLINES   "
V1      .byte "FLICKER     "
V2      .byte "ON          "
V3      .byte "OFF         "
V4      .byte "BY DEPTH    "
V5      .byte "GREEN       "
V6      .byte "AMBER       "
V7      .byte "WHITE       "
V8      .byte "NORMAL      "
V9      .byte "FAST        "
V10     .byte "SLOW        "
V11     .byte "LEFT SWITCH "        ; (as the console's difficulty switches)
V13     .byte "HARD        "
V14     .byte "RIGHT SWITCH"

; The lines of fixed text (the settings' lines are put together above).
TextLo  .byte <TTitle, <TBlank, <TBlank, <TBlank, <TBlank, <TBlank, <TBlank
        .byte <TBlank, <TBlank, <TUpDown, <TLeftRight, <TFire, <TPause
TextHi  .byte >TTitle, >TBlank, >TBlank, >TBlank, >TBlank, >TBlank, >TBlank
        .byte >TBlank, >TBlank, >TUpDown, >TLeftRight, >TFire, >TPause
TTitle  .byte "        OPTIONS         "
TBlank  .byte "                        "
TUpDown .byte "UP OR DOWN TO CHOOSE    "
TLeftRight .byte "LEFT OR RIGHT TO CHANGE "
TFire   .byte "FIRE: BACK TO THE TITLE "
TPause  .byte "COLOUR SWITCH B/W: PAUSE"
