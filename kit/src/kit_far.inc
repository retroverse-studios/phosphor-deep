; kit_far.inc: what a cartridge with KIT_ROW_COLOUR moves out of the fixed
; slice, to make the space (KIT.md, "A colour for every row"). It goes in
; slice KIT_FAR, with the cartridge's lists of colours after it: RowsLo and
; RowsHi, a pointer to each list. A list is pairs of bytes, how many rows
; and their colour, from the top, 80 rows in all.

FarReset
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
        jmp Frame

; FarFrame: once a frame, long before the picture. The controls, then the
; table of rows, if it is to change. nextroom, when it is no room, says:
;   $FF     nothing to do
;   $FE     a help page is on show: fire ends it, and the room's list goes in
;   $FD     a room has just been started: its help page's list, HelpRows;
;           for room 0, list 0
;   $80+n   list n was asked for (ROWS n)
; A list takes about 20 ticks, in that frame only. curslice is free here:
; the kit sets it again before the room's work.
        SUBROUTINE
FarFrame
        jsr FarInput
        lda nextroom
        bpl .out                ; to another room
        ldx room
        cmp #$FD
        bcc .list
        beq .first
        cmp #$FF
        beq .out
        lda btnNew              ; a help page: fire?
        bpl .out
        lda clearing
        bne .out
        txa                     ; list n is room n's
        bpl .put
.first  txa
        beq .put
        lda HelpRows,x
        jsr .put
        lda #$FE
        sta nextroom
.out    rts
.list   and #$7F
.put    tax
        lda RowsLo,x
        sta wp
        lda RowsHi,x
        sta wp+1
        lda #79
        sta curslice
.n      ldy #0
        lda (wp),y
        tax
        iny
        lda (wp),y
        ldy curslice
        jsr FillRows
        sty curslice
        lda wp
        clc
        adc #2
        sta wp
        bcc .c
        inc wp+1
.c      tya
        bpl .n
        lda #$FF
        sta nextroom
        rts

        SUBROUTINE
FarInput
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

