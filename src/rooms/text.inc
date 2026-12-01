; Phosphor Deep: the text slice. Composing a half line of the screen
; (tiles, the player and the monsters, or a line of text) into lbuf, and
; the text itself: messages, the status line, the tombstone. The game
; slice calls in through FarSlice (cart_fixed.inc), with X the routine;
; TextGo must be at the same address as the level slice's FarGo.
;
; Text lines are templates (tools/mkdata.py): bytes 1-11 are digits of the
; player's numbers (StatSrc), NAME_CH the name of monster MNAME, 0 the end.

        SUBROUTINE
TextGo  lda TGoHi,x
        pha
        lda TGoLo,x
        pha
        rts

TGoLo   .byte <(Compose-1)
TGoHi   .byte >(Compose-1)

; Compose: half line COMPOSED into lbuf as 12 characters.
        SUBROUTINE
Compose lda COMPOSED
        lsr
        sta rt1                 ; the line
        lda #0
        bcc .h
        lda #12
.h      sta rt0                 ; its first column
        ldx rt1
        txa
        beq .msg
        cpx #12
        beq .stat
        dex                     ; a level line: row = line - 1
        stx rt2
        lda RST
        cmp #2
        bcc .level
        beq .tomb               ; dead: the tombstone
        txa                     ; won: the win screen, the next 11 lines
        adc #10                 ; (carry set)
        tax
.tomb   lda TombLo,x
        sta rp
        lda TombHi,x
        sta rp+1
        jmp Expand
.msg    ldx MSG
        lda MsgLo,x
        sta rp
        lda MsgHi,x
        sta rp+1
        jmp Expand
.stat   lda #<StatusT
        sta rp
        lda #>StatusT
        sta rp+1
        jmp Expand
.level  ldy rt2
        ldx rt0
        jsr MapFetch
        ldy #11
.m      lda lbuf,y
        bmi .seen
        lda #" "
        bne .put
.seen   and #$0F
        tax
        cpx #T_GOLD             ; a thing: only in the player's room
        bcc .g
        lda lbuf,y
        and #$70
        cmp PROOM
        beq .g
        ldx #T_FLOOR
.g      lda Glyph,x
.put    sta lbuf,y
        dey
        bpl .m
        lda rt2                 ; the player on top
        cmp PY
        bne .mon
        lda PX
        sec
        sbc rt0
        cmp #12
        bcs .mon
        tay
        lda #"@"
        sta lbuf,y
.mon    ldx #NMON-1             ; and the monsters the player sees
.ml     lda rt2
        jsr MonRow
        bcs .x
        sec
        sbc rt0
        cmp #12
        bcs .nm
        tay                     ; where in lbuf
        lda wp
        and #SHOWN
        beq .nm
        stx rt1
        ldx gy
        lda MonGlyph,x
        sta lbuf,y
        ldx rt1
.nm     dex
        bpl .ml
.x      rts

; Expand: columns rt0 to rt0+11 of the template at rp into lbuf: a byte
; under 16 is a digit of a BCD number (StatSrc), NAME_CH monster MNAME's
; name, 0 the end, blanks after it.
        SUBROUTINE
Expand  lda #0
        sec
        sbc rt0
        tax                     ; the column, less rt0
        ldy #0
.next   lda (rp),y
        beq .pad
        iny
        cmp #NAME_CH
        beq .name
        cmp #16
        bcs .put
        sty rt1                 ; a digit
        tay
        lda StatHigh-1,y
        sta rt2
        lda StatSrc-1,y
        tay
        lda.w $0000,y
        ldy rt2
        beq .lo
        lsr
        lsr
        lsr
        lsr
.lo     and #$0F
        ora #"0"
        ldy rt1
.put    cpx #12
        bcs .skip
        sta lbuf,x
.skip   inx
        cpx #12
        bne .next
        rts
.pad    lda #" "
        bne .put
.name   sty rt1
        ldy MNAME
        lda NameAt,y
        tay
.nl     lda Names,y
        beq .nd
        cpx #12
        bcs .ns
        sta lbuf,x
.ns     inx
        cpx #12
        beq .x
        iny
        bne .nl
.nd     ldy rt1
        jmp .next
.x      rts

StatSrc  .byte HP, HP, HPMAX, HPMAX, GOLD+1, GOLD+1, GOLD, GOLD, DEPTH, ATK, DEF
StatHigh .byte 1, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0

        SUBROUTINE
        include "text_data.inc"
