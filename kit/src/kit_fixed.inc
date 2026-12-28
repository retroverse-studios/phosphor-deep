; kit_fixed.inc: the lab kit's fixed slice, the last 2K of the cartridge, always in reach.
; Included last by the cartridge's main file. KIT.md describes every routine.

; ---------------------------------------------------------------- the fixed slice
        org (SLICES - 1) * $800
        rorg $F800

    IFCONST KIT_ROW_COLOUR
Reset   sei
        cld
        ldx #$FF
        txs
        lda #0
.clr    sta 0,x                 ; the TIA and the RAM, $FF down to $01
        dex
        bne .clr
        lda #KIT_FAR            ; the rest is in kit_far.inc. (Not the loop: it writes $3F)
        sta $3F
        jmp FarReset
    ELSE
Reset   sei
        cld
        ldx #$FF
        txs
        lda #0
.clr    sta 0,x                 ; the TIA and the RAM, $FF down to $01
        dex
        bne .clr
    IFNCONST KIT_NO_MULTIPLY
        lda #>SqLo              ; MulQS's pointers: the high bytes never change
        sta pSL+1
        lda #>SqHi
        sta pSH+1
        lda #>NgLo
        sta pDL+1
        lda #>NgHi
        sta pDH+1
    ENDIF
        lda #6                  ; three copies of each sprite, 32 dots apart
        sta NUSIZ0
        sta NUSIZ1
        lda #CELL_COL
        sta COLUP0
        sta COLUP1
        lda #CURSOR_COL         ; the cursor is the ball, 2 colour clocks wide
        sta COLUPF
        lda #$10
        sta CTRLPF
        lda #ROOM_MENU          ; start in the menu
        sta nextroom
        lda #SL_MENU
        sta curslice
    ENDIF

; ---------------------------------------------------------------- the frame
; Lines 0-2 VSYNC. 3-55 picture off: input, then the room's work. 56-215 the
; picture, 80 rows of 2 lines. 216-261 picture off: the room's work again.
Frame   lda #2
        sta WSYNC
        sta VBLANK
        sta VSYNC
        sta WSYNC
        sta WSYNC
        sta WSYNC
        lda #0
        sta VSYNC
        lda #VB_TIM
        sta TIM64T
        inc frame

    IFCONST KIT_DISPLAY_SWITCH
        ldx #0                  ; scanlines: both sprites to the even place
        lda flicker
        beq .place
    ENDIF
    IF KIT_FLICK
        lda frame               ; both sprites to this frame's place, as B3/S23 does:
        and #1                  ; player 0 at 32 or 40, player 1 sixteen dots right of it
        tax
    ELSE
        ldx #0                  ; both sprites to the even place: the kernel moves them
    ENDIF
.place
        sta WSYNC
        lda PlaceP0,x           ; 4
        sta HMP0                ; 7
        lda PlaceP1,x           ; 11
        sta HMP1                ; 14
        jsr Return              ; 26
        nop                     ; 28
        nop                     ; 30
        sta RESP0               ; 33
        nop                     ; 35
        sta RESP1               ; 38
        sta WSYNC
        sta HMOVE
    IFCONST KIT_ROW_COLOUR
        lda #KIT_FAR
        sta $3F
        jsr FarFrame            ; the controls, and new colours for the rows if asked for
    ELSE
        jsr ReadInput           ; long after the HMOVE
    ENDIF
        sta HMCLR

        lda nextroom            ; a new room: clear the picture over the next few
        bmi .work               ; frames, with the picture off, then start it
        sta room
    IFCONST KIT_ROW_COLOUR
        lda #$FD                ; and its first list of colours
    ELSE
        lda #$FF
    ENDIF
        sta nextroom
        lda #CLEAR_UNITS+1
        sta clearing
        lda #0                  ; and quiet: a room's last note must not hang on
        sta AUDV0
        sta AUDV1
.work   lda #0                  ; the room's work, picture-off part 1
        jsr Work
        lda #RAM_PIC            ; the picture's RAM in the window for the kernel
        sta $3E
        WAIT_TIMER
        sta WSYNC
        lda clearing            ; picture on, unless a room is starting
        beq .on
        lda #2
.on     sta VBLANK

; A room with a kernel of its own draws the top 64 rows itself (128 lines),
; then hands back at HiTail for the two lines of text. It is entered here,
; early in the blank line before the picture, with its slice in the window.
; KIT.md, "A kernel of your own", has the rules.
        lda clearing
        bne .hires              ; not while the room is still starting
        ldx room
    IFCONST ROOMTAB_SLICE
        lda #ROOMTAB_SLICE      ; the table of rooms in the window (HiGo puts the picture's RAM back)
        sta $3F
    ENDIF
        lda RoomKernHi,x
        beq .hires
        pha
        lda RoomKernLo,x
        pha
        lda RoomSlice,x
        sta $3F
        rts                     ; to the room's kernel

; The kernel: B3/S23's 96 by 80 grid (games/04-b3s23-hires/src/main.asm,
; HLINE and FarGrid), less the walls, reading 3E's read port. Through it
; the stack pointer sits on ENABL, so each line's php writes "is this the
; cursor's row?" into the ball's enable bit. Nothing is called from here,
; and the stack is empty at this point of the frame, so $FF puts it back.
    IFCONST KIT_TEXT_COLOUR
HiTail  ldy #15                 ; rows 64 to 79 only, after a room's own kernel, which
        lda #8                  ; has set the first line's colour: the next change is after row 71
        bne .stop
.hires  ldy #79                 ; all 80 rows
HiGo    lda #16                 ; and the first change of colour after row 63
.stop   sta TEXTGAP
        ldx #ENABL
    ELSE
.hires  ldy #79                 ; all 80 rows
        bne HiGo
HiTail  ldy #15                 ; rows 64 to 79 only, after a room's own kernel
HiGo    ldx #ENABL
    ENDIF
        txs
    IFCONST KIT_ROW_COLOUR
        lda #KIT_ROW_RAM        ; each row's top line starts with its colour
    ELSE
        lda #RAM_PIC
    ENDIF
        sta $3E
HiOn
    IFCONST KIT_DISPLAY_SWITCH
        lda flicker             ; the cartridge's choice, this frame
        beq .scan
        jmp HiFlick
.scan
    ENDIF
    IF KIT_SCAN
; Scanlines (KIT.md, "Scanlines, not flicker"): the top line of each row
; shows the even strips and the bottom line the odd strips, on every frame.
; The players go 8 dots right with an ordinary HMOVE at the start of the
; bottom line, and 8 dots back with one at its very end, cycle 73, which
; moves every object 8 dots further left than an ordinary HMOVE would: so
; the ball's HMBL is 0 for the first and $80 for the second, and it stays
; put. The bottom line's last cycle is the top line's first: no WSYNC.
      IF (<*) > $98             ; the loop must not cross a page: a taken branch
        jmp .s                  ; across one costs a cycle, and every cycle counts
        IF (<*) <= $100 - 32    ; the gap holds the picture's tables, if they fit
KIT_GAP = 1
ColWLo  .byte <(COL0+WOFF),<(COL1+WOFF),<(COL2+WOFF),<(COL3+WOFF),<(COL4+WOFF),<(COL5+WOFF)
        .byte <(COL6+WOFF),<(COL7+WOFF),<(COL8+WOFF),<(COL9+WOFF),<(COL10+WOFF),<(COL11+WOFF)
ColWHi  .byte >(COL0+WOFF),>(COL1+WOFF),>(COL2+WOFF),>(COL3+WOFF),>(COL4+WOFF),>(COL5+WOFF)
        .byte >(COL6+WOFF),>(COL7+WOFF),>(COL8+WOFF),>(COL9+WOFF),>(COL10+WOFF),>(COL11+WOFF)
BitMask .byte $80,$40,$20,$10,$08,$04,$02,$01
        ENDIF
        ALIGN 256
      ENDIF
.s
    IFCONST KIT_ROW_COLOUR
        dex                     ; each row's top line starts by pulling
        txs
    ENDIF
        sta WSYNC
HiS
    IFCONST KIT_ROW_COLOUR
        HROW COL0,COL2,COL4,COL6,COL8,COL10,0       ; 57
        lda #$80                ; 59
        sta HMP0                ; 62
        sta HMP1                ; 65
        lda #0                  ; 67
        sta HMBL                ; 70
        pla                     ; 74: the stack pointer back on ENABL
        nop                     ; 76, the bottom line's 0
        sta HMOVE               ; 3
        lda COL1,y              ; 7
        sta GRP0                ; 10
        lda COL3,y              ; 14
        sta GRP1                ; 17
        ldx COL9,y              ; 21
        cpy cur                 ; 24: is this the cursor's row?
        php                     ; 27: the pull is in the next top line
        sta HMCLR               ; 30: the players' 0 for the late HMOVE
        lda #$80                ; 32: which moves the ball 8 left of this,
        sta.w HMBL              ; 36: so not at all
        lda COL5,y              ; 40
        sta GRP0                ; 43
        lda COL7,y              ; 47
        sta GRP1                ; 50
        stx GRP0                ; 53
        lda COL11,y             ; 57
        sta GRP1                ; 60
        lda #KIT_ROW_RAM        ; 62
        sta $3E                 ; 65
        bit frame               ; 68
    ELSE
        HLINE COL0,COL2,COL4,COL6,COL8,COL10,0      ; 57
        lda #$80                ; 59: right 8 at the next line's start
        sta HMP0                ; 62
        sta HMP1                ; 65
        lda #0                  ; 67
        sta HMBL                ; 70: the ball stays
        sta WSYNC
        sta HMOVE               ; 3: so every write is 3 cycles later, as HLINE's odd frame
        lda COL1,y              ; 7
        sta GRP0                ; 10
        lda COL3,y              ; 14
        sta GRP1                ; 17
        ldx COL9,y              ; 21
    IFCONST KIT_TEXT_COLOUR
        nop                     ; 23: the ball is as the top line left it
        nop                     ; 25
        sta HMCLR               ; 28: the players' 0 for the late HMOVE
        lda #$80                ; 30: which moves the ball 8 left of this,
        sta HMBL                ; 33: so not at all
        bit frame               ; 36
    ELSE
        cpy cur                 ; 24: is this the cursor's row?
        php                     ; 27
        pla                     ; 31
        lda #$80                ; 33: the late HMOVE moves the ball 8 left of this,
        sta HMBL                ; 36: so not at all
    ENDIF
        lda COL5,y              ; 40
        sta GRP0                ; 43
        lda COL7,y              ; 47
        sta GRP1                ; 50
        stx GRP0                ; 53
        lda COL11,y             ; 57
        sta GRP1                ; 60
    IFCONST KIT_TEXT_COLOUR
        cpy TEXTGAP             ; 63: the last row over a line of text?
        beq .gap                ; 65
        bit frame               ; 68
    ELSE
        lda #0                  ; 62
        sta HMP0                ; 65
        sta HMP1                ; 68
    ENDIF
    ENDIF
        dey                     ; 70
        sta HMOVE               ; 73: late, so 0 is 8 dots left
        bpl HiS                 ; 76, the next line's 0
      IF >HiS != >*
        ECHO "the scanline kernel's loop crosses a page"
        ERR
      ENDIF
        jmp HiOff               ; 2 of the line after the picture, as after HiEnd's WSYNC
      IFCONST KIT_TEXT_COLOUR
.gap    nop                     ; 68
        nop                     ; 70
        sta HMOVE               ; 73
        jmp HiGapIn             ; 76, the blank line's 0
      ENDIF
    ENDIF
    IF KIT_FLICK
HiFlick lda frame
        lsr
        bcs .odd
HiA     sta WSYNC
    IFCONST KIT_ROW_COLOUR
        HROW COL0,COL2,COL4,COL6,COL8,COL10,0
    ELSE
        HLINE COL0,COL2,COL4,COL6,COL8,COL10,0
    ENDIF
        sta WSYNC
        HLINE COL0,COL2,COL4,COL6,COL8,COL10,0
    IFCONST KIT_ROW_COLOUR
        lda #KIT_ROW_RAM
        sta $3E
    ENDIF
      IFCONST KIT_TEXT_COLOUR
        cpy TEXTGAP             ; the last row over a line of text?
        beq HiGap
      ENDIF
        dey
        bpl HiA
        bmi HiEnd
.odd
HiB     sta WSYNC
    IFCONST KIT_ROW_COLOUR
        HROW COL1,COL3,COL5,COL7,COL9,COL11,1
    ELSE
        HLINE COL1,COL3,COL5,COL7,COL9,COL11,1
    ENDIF
        sta WSYNC
        HLINE COL1,COL3,COL5,COL7,COL9,COL11,1
    IFCONST KIT_ROW_COLOUR
        lda #KIT_ROW_RAM
        sta $3E
    ENDIF
      IFCONST KIT_TEXT_COLOUR
        cpy TEXTGAP
        beq HiGap
      ENDIF
        dey
        bpl HiB
    ENDIF
    IFCONST KIT_TEXT_COLOUR
      IF KIT_FLICK
        bmi HiEnd
      ENDIF
; Each of the two lines of text has a colour of its own (KIT.md): one blank
; line after row 63 and one after row 71, to change it in.
HiGap   sta WSYNC
HiGapIn lda #0
        sta GRP0
        sta GRP1
        sta ENABL               ; a cursor on row 63 ends there
        lda TEXTGAP             ; 14: on from the next row: 15, then 7
        tay                     ; 16
        dey                     ; 18
        eor #16^8               ; 20: and the next stop: 8, then 16, which does not come again
        sta TEXTGAP             ; 23
        TEXT_COLOUR             ; the cartridge's macro: A is 8 for the first line and 16 for the second. X = the colour
        stx COLUP0
        stx COLUP1
        jmp HiOn
    ENDIF
HiEnd   sta WSYNC
HiOff   lda #0
        sta GRP0
        sta GRP1
        sta ENABL
    IF KIT_SCAN
        sta HMCLR               ; HMBL is $80: the next HMOVE would move the ball
    ENDIF
        ldx #$FF
        txs
Overscan
        lda #2
        sta VBLANK
        lda #OS_TIM
        sta TIM64T
        lda #1                  ; the room's work, part 2
        jsr Work
        WAIT_TIMER
        jmp Frame

; Work: A = 0 for the first picture-off part (input is new), 1 for the second.
; While a room is starting, its pieces of clearing; otherwise the room's work.
        SUBROUTINE
Work    ldx clearing
        beq RoomWork
        dex
        stx clearing
        beq .init
        dex                     ; piece 0-7: 128 bytes of the write half
        txa
        lsr                     ; page 0-3
        ora #>$F400
        sta wp+1
        txa
        lsr                     ; the piece's low bit into carry
        lda #0
        ror                     ; 0, or $80 for the second half of the page
        sta wp
        lda #RAM_PIC
        sta $3E
        lda #0
        ldy #127
.c      sta (wp),y              ; never crosses a page: wp is $xx00 or $xx80
        dey
        bpl .c
        lda curslice
        sta $3F
        rts
.init   lda #$FF                ; no cursor until the room asks for one
        sta cur
        ldx room                ; the room's start routine
    IFCONST ROOMTAB_SLICE
        lda #ROOMTAB_SLICE
        sta $3F
    ENDIF
        lda RoomInitHi,x
        pha
        lda RoomInitLo,x
        pha
        lda RoomSlice,x
        sta curslice
        sta $3F
        rts

        SUBROUTINE
; RoomWork: A = 0 for the first picture-off part (input is new), 1 for the second.
RoomWork
        ldx room
        tay
    IFCONST ROOMTAB_SLICE
        lda #ROOMTAB_SLICE
        sta $3F
    ENDIF
        lda RoomWorkHi,x
        pha
        lda RoomWorkLo,x
        pha
        lda RoomSlice,x
        sta curslice
        sta $3F
        tya
        rts                     ; to the room's work routine, which returns to our caller

Return  rts                     ; jsr Return: 12 cycles of nothing

; ---------------------------------------------------------------- input
    IFNCONST KIT_ROW_COLOUR
ReadInput
        lda SWCHA
        eor #$FF
        and #$F0
        tay
        lda joy
        eor #$FF
        sty joy
        and joy
        sta joyNew
        lda SWCHB
        and #$03                ; reset, select: 0 = pressed
        eor #$03
        bit INPT4               ; fire: bit 7 0 = pressed
        bmi .nf
        ora #$80
.nf     tay
        lda btn
        eor #$FF
        sty btn
        and btn
        sta btnNew
    IFNCONST KIT_KEEP_SELECT
        and #$02                ; SELECT from any room goes back to the menu
        beq .done
        lda room
        beq .done
        lda #ROOM_MENU
        sta nextroom
.done
    ENDIF
        rts
    ELSE
; FillRows: X rows of the table of rows from index Y down, colour A. Leaves
; Y at the next. For FarFrame, which cannot reach the RAM from its slice.
        SUBROUTINE
FillRows
        pha
        lda #KIT_ROW_RAM
        sta $3E
        pla
.l      sta ROWCOL+$400,y
        dey
        dex
        bne .l
        lda #KIT_FAR
        sta $3F
        rts
    ENDIF

; ---------------------------------------------------------------- the picture
; Twelve column arrays of 80 bytes, three to a page, so an index never
; crosses a page. Index y is picture row 79 - y: the kernel counts down.
COL0    = $F000
COL1    = $F000+81
COL2    = $F000+162
COL3    = $F100
COL4    = $F100+81
COL5    = $F100+162
COL6    = $F200
COL7    = $F200+81
COL8    = $F200+162
COL9    = $F300
COL10   = $F300+81
COL11   = $F300+162
WOFF    = $400                  ; add to write

    IFNCONST KIT_GAP
ColWLo  .byte <(COL0+WOFF),<(COL1+WOFF),<(COL2+WOFF),<(COL3+WOFF),<(COL4+WOFF),<(COL5+WOFF)
        .byte <(COL6+WOFF),<(COL7+WOFF),<(COL8+WOFF),<(COL9+WOFF),<(COL10+WOFF),<(COL11+WOFF)
ColWHi  .byte >(COL0+WOFF),>(COL1+WOFF),>(COL2+WOFF),>(COL3+WOFF),>(COL4+WOFF),>(COL5+WOFF)
        .byte >(COL6+WOFF),>(COL7+WOFF),>(COL8+WOFF),>(COL9+WOFF),>(COL10+WOFF),>(COL11+WOFF)
    ENDIF

; The dots: Plot, Unplot, FlipDot and ClearCol, about 165 bytes. Left out
; with KIT_NO_DOTS, by a cartridge that draws its picture some other way.
    IFCONST KIT_NO_DOTS
      IFCONST KIT_MAP
        ECHO "the map plots dots: KIT_MAP needs the dots, so not KIT_NO_DOTS"
        ERR
      ENDIF
    ENDIF
    IFNCONST KIT_NO_DOTS
; Plot: light the dot at column X (0-95), row Y (0-79).
        SUBROUTINE
Plot    txa
        and #7
        sta g1                  ; the bit, 0 leftmost
        txa
        lsr
        lsr
        lsr
        tax
        lda ColWLo,x
        sta wp
        lda ColWHi,x
        and #$FB                ; the read port: $F0-$F3
        sta wp+1
        tya
        eor #$FF
        sec
        adc #79                 ; 79 - row
        tay
        lda #RAM_PIC
        sta $3E
        ldx g1
        lda (wp),y
        ora BitMask,x
        tax
        lda wp+1
        ora #$04                ; the write port: $F4-$F7
        sta wp+1
        txa
        sta (wp),y
        lda curslice
        sta $3F
        rts
    ENDIF

    IFNCONST KIT_GAP
BitMask .byte $80,$40,$20,$10,$08,$04,$02,$01
    ENDIF

    IFNCONST KIT_NO_DOTS
; Unplot: put out the dot at column X (0-95), row Y (0-79).
; FlipDot: turn it over. A = what it was, 0 off and not 0 on, with Z set
; if it was off. Both use g1 and wp, as Plot does, and FlipDot three bytes
; of stack. Plot keeps a copy of their first part, for speed.
        SUBROUTINE
Unplot  lda #0
        beq .go
FlipDot lda #1
.go     pha                     ; which
        txa
        and #7
        sta g1
        txa
        lsr
        lsr
        lsr
        tax
        lda ColWLo,x
        sta wp
        lda ColWHi,x
        and #$FB                ; the read port
        sta wp+1
        tya
        eor #$FF
        sec
        adc #79
        tay
        lda #RAM_PIC
        sta $3E
        ldx g1
        pla
        bne .flip
        lda BitMask,x
        eor #$FF
        and (wp),y
        jmp .put
.flip   lda (wp),y
        pha                     ; as it was
        eor BitMask,x
        jsr .put
        ldx g1
        pla
        and BitMask,x
        rts
.put    tax
        lda wp+1
        ora #$04                ; the write port
        sta wp+1
        txa
        sta (wp),y
        lda curslice
        sta $3F
        rts

; ClearCol: clear picture rows 0-63 of column X (0-11), 8 dots wide.
; The two lines of text under them are left alone.
        SUBROUTINE
ClearCol
        lda ColWLo,x
        sta wp
        lda ColWHi,x
        sta wp+1
        lda #RAM_PIC
        sta $3E
        lda #0
        ldy #79
.c      sta (wp),y
        dey
        cpy #15
        bne .c
        lda curslice
        sta $3F
        rts
    ENDIF

; SetCursor: the cursor to column A (0-94), row Y (0-79). Takes three
; scanlines, and must be called with the picture off: any room's work is.
; To hide it, or blink it, a room stores $FF in cur, or 79 - row to show it.
        SUBROUTINE
SetCursor
        pha
        tya
        eor #$FF
        sec
        adc #79
        sta cur
        pla
        clc
        adc #X0+1               ; the ball is drawn a clock left of where a player would be
        ldx #4
        jsr PosObject
        sta WSYNC
        sta HMOVE
        jsr Return              ; the HM registers are left alone for 24 cycles
        jsr Return
        sta HMCLR
        rts

; PosObject: A = x, 0 to 159. X = object: 4 is the ball. From B3/S23's
; shared/pos.inc. One scanline; the caller strobes HMOVE after the next WSYNC.
; The loop takes 5 cycles a turn, the time the beam takes over 15 clocks,
; so it must not cross a page.
        SUBROUTINE
PosObject
        sec
        sta WSYNC
.div    sbc #15
        bcs .div
        IF ((.div) / 256) != ((.div+4) / 256)
            ECHO "PosObject's loop crosses a page"
            ERR
        ENDIF
        eor #7
        asl
        asl
        asl
        asl
        sta.wx HMP0,x
        sta RESP0,x
        rts

; The cartridge's own routines for the fixed slice, if it has any.
        include "cart_fixed.inc"

; HelpStep: draw half line A (0-13) of help page X: line A / 2, its left
; half first. A page is seven rows, then seven lines of 24 characters, in
; the data slice. The room counts the half lines and stops at 14. Left out
; with KIT_NO_HELP, and then a cartridge needs no HelpLo or HelpHi.
    IFNCONST KIT_NO_HELP
        SUBROUTINE
HelpStep
        lsr                     ; the line. Carry: the right half
        tay
        lda curslice
        pha
        lda #SL_DATA            ; the text is read from the data slice, and PutPair
        sta curslice            ; puts the slice back after each pair of characters
        sta $3F
        lda HelpLo,x
        sta tptr
        lda HelpHi,x
        sta tptr+1
        lda #0
        bcc .l
        lda #12
.l      sta tcol
        lda (tptr),y            ; the line's row
        sta trow
        lda tcol
        clc
        adc HelpOff,y           ; where the line's characters are in the page
        adc tptr
        sta tptr
        bcc .n
        inc tptr+1
.n      lda #12
        sta tlen
        jsr DrawStr
        pla
        sta curslice
        sta $3F
        rts

HelpOff .byte 7, 31, 55, 79, 103, 127, 151
    ENDIF

; DrawStr: tlen characters (even) from tptr, at column tcol (even) and
; picture row trow. Each line of characters is 5 rows and a blank row under
; them. tptr may point into the room's slice or into zero page.
        SUBROUTINE
DrawStr ldy #0
.p      lda (tptr),y
        sec
        sbc #32
        sta g1
        iny
        lda (tptr),y
        sec
        sbc #32
        sta g2
        iny
        sty gy
        jsr PutPair
        ldy gy
        cpy tlen
        bne .p
        rts

; PutPair: the characters g1 and g2 (codes less 32) at tcol, trow; tcol += 2.
        SUBROUTINE
PutPair lda tcol
        lsr
        tax
        lda ColWLo,x
        sta wp
        lda ColWHi,x
        sta wp+1
        lda #79
        sec
        sbc trow
        tay
        lda #RAM_PIC
        sta $3E
        PAIRROW FontR0
        PAIRROW FontR1
        PAIRROW FontR2
        PAIRROW FontR3
        PAIRROW FontR4
        lda #0                  ; the blank row under the characters
        sta (wp),y
        lda curslice
        sta $3F
        inc tcol
        inc tcol
        rts

; The map's three routines in the fixed slice (kit_map.inc): 69 bytes.
    IFCONST KIT_MAP
      IFNCONST MAP_RAM
MAP_RAM = 2                     ; the RAM bank the map keeps its bytes in
      ENDIF
; MapKeep: the map's kept bytes, MKEEP on, to RAM bank MAP_RAM (carry set)
; or back from it (carry clear), so the walker and the rooms visited outlast
; the rooms. The kit clears only bank 0, the picture. Changes A and X.
        SUBROUTINE
MapKeep ldx #MAP_RAM
        stx $3E
        ldx #MKEEPN-1
.l      bcc .ld
        lda MKEEP,x
        sta $F400,x
        bcs .n
.ld     lda $F000,x
        sta MKEEP,x
.n      dex
        bpl .l
        lda curslice
        sta $3F
        rts

; MapRow: the twelve bytes at MROW to a row of the picture. Y = 79 - the
; row. Uses wp. About 360 cycles.
        SUBROUTINE
MapRow  lda #RAM_PIC
        sta $3E
        ldx #11
.l      lda ColWLo,x
        sta wp
        lda ColWHi,x
        sta wp+1
        lda MROW,x
        sta (wp),y
        dex
        bpl .l
        lda curslice
        sta $3F
        rts

; FarRd: A = the byte at (mw),Y in slice X: a room's data that will not fit
; in its own slice. Changes X.
        SUBROUTINE
FarRd   stx $3F
        lda (mw),y
        ldx curslice
        stx $3F
        rts
    ENDIF

; DrawCell: A = shade 0-16, X = column 0-11, Y = row 0-7 of the 12 by 8
; map of 8 by 8 squares in picture rows 0-63. Left out with KIT_NO_CELLS.
    IFNCONST KIT_NO_CELLS
        SUBROUTINE
DrawCell
        asl
        asl
        sta g1                  ; shade x 4: its four rows of dither
        lda ColWLo,x
        sta wp
        lda ColWHi,x
        sta wp+1
        tya
        asl
        asl
        asl
        eor #$FF
        sec
        adc #79                 ; 79 - row x 8
        tay
        lda #RAM_PIC
        sta $3E
        ldx g1
        CELLROW 0
        CELLROW 1
        CELLROW 2
        CELLROW 3
        CELLROW 0
        CELLROW 1
        CELLROW 2
        CELLROW 3
        lda curslice
        sta $3F
        rts
    ENDIF

; The multiply, left out with KIT_NO_MULTIPLY; then the cartridge needs no
; SL_SQUARES slice either.
    IFNCONST KIT_NO_MULTIPLY
        include "mul.inc"
    ENDIF
        include "font.inc"
    IFNCONST KIT_NO_CELLS
        include "dither.inc"
    ENDIF

PlaceP0 .byte $40,$C0           ; the fine shift for each frame: even, odd
PlaceP1 .byte $30,$B0

; The cartridge's table of rooms: RoomSlice, RoomInitLo/Hi, RoomWorkLo/Hi,
; RoomKernLo/Hi. Here, unless the cartridge keeps it in slice ROOMTAB_SLICE.
    IFNCONST ROOMTAB_SLICE
        include "cart_rooms.inc"
    ENDIF

        ECHO "fixed slice:", [$FFFC - *]d, "bytes free"
        org (SLICES - 1) * $800 + $7FC
        rorg $FFFC
        .word Reset
        .word Reset
