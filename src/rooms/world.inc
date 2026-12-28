; Phosphor Deep: the world slice. The world map's chart (tools/mkmap.py),
; drawn into the top of the picture (rows 0-53) a unit at a time while the
; map is up (RST 4), and the chosen dungeon's mark blinking. The game slice
; calls in through FarSlice; WorldGo must be at FarGo's address.
;
; MROW counts the units: 0 to MAP_ROWS-1 a row of the chart each, then
; MAP_ROWS to MAP_ROWS+5 dungeon n's flag, if it is conquered.

PASS_TICKS      = 40            ; making a password, and the report's log of it: tests/reports.py measures it

        SUBROUTINE
WorldGo cpx #2                  ; before any more of the map, a password to be made
        bcs .go
        lda MPASS
        cmp #2
        bne .go
        TIME_LEFT PASS_TICKS
        bcc .later
        dec MPASS
        jsr MakePass
.later  sec                     ; (the map asks again while there is time)
        rts
.go     lda WGoHi,x
        pha
        lda WGoLo,x
        pha
        rts

WGoLo   .byte <(MapUnit-1), <(Blink-1), <(MakePass-1), <(TryPass-1), <(LogNew-1)
WGoHi   .byte >(MapUnit-1), >(Blink-1), >(MakePass-1), >(TryPass-1), >(LogNew-1)

; MapUnit: the map's next unit (MROW).
        SUBROUTINE
MapUnit lda MROW
        cmp #MAP_ROWS
        bcs .flag
        ldy #11                 ; a row of the chart, through lbuf
.c      lda (MPTR),y
        sta lbuf,y
        dey
        bpl .c
        lda MPTR
        clc
        adc #12
        sta MPTR
        bcc .p
        inc MPTR+1
.p      lda #79
        sec
        sbc MROW
        tay
        jsr PicRow
        inc MROW
        rts
.flag   sec                     ; dungeon MROW - MAP_ROWS's flag, if it is
        sbc #MAP_ROWS           ; conquered
        tax
        inc MROW
        lda WORLD
        and FBit,x
        beq .x
        lda #FLAG_DOTS-1
        sta MFI
.d      ldy MFI                 ; each dot of it
        lda SiteX,x
        clc
        adc FlagDX,y
        sta rt0
        lda SiteY,x
        clc
        adc FlagDY,y
        tay
        stx rt1
        ldx rt0
        jsr Plot
        ldx rt1
        dec MFI
        bpl .d
.x      rts

; Blink: the chosen dungeon's mark blinks, its 5 by 5 square drawn
; inverted for 16 frames, then plain for 16. A redraw is a row a unit, a
; dot at a time from the chart (Plot, Unplot), so nothing else is touched.
; Carry set if it drew a row, clear if there was nothing to do.
        SUBROUTINE
Blink   lda BROW
        cmp #5
        bcc .row                ; a redraw under way
        ldx SITE                ; what should be inverted now
        lda frame
        and #16
        beq .want
        ldx #$FF
.want   cpx LITSITE
        bne .start
        clc                     ; as it should be: nothing to do
        rts
.start  lda #0
        sta BROW
        lda LITSITE
        cmp #$FF
        beq .lit
        sta BSITE               ; first the inverted one put back
        lda #0
        sta BLIT
        lda #$FF
        sta LITSITE
        bne .row
.lit    stx BSITE               ; then the chosen one inverted
        stx LITSITE
        lda #1
        sta BLIT
.row    ldx BSITE               ; row BROW of the square: chart row
        lda SiteY,x             ; SiteY - 2 + BROW
        sec
        sbc #2
        clc
        adc BROW
        sta rt2
        tay
        lda ArtLo,y
        sta MPTR
        lda ArtHi,y
        sta MPTR+1
        lda SiteX,x
        sec
        sbc #2
        sta rt0                 ; its first column
        clc
        adc #5
        sta rt1                 ; one past its last
.dot    lda rt0                 ; each dot: the chart's, inverted or not
        lsr
        lsr
        lsr
        tay
        lda rt0
        and #7
        tax
        lda (MPTR),y
        and DotBit,x
        beq .z
        lda #1
.z      eor BLIT
        ldx rt0
        ldy rt2
        cmp #0
        beq .off
        jsr Plot
        jmp .n
.off    jsr Unplot
.n      inc rt0
        lda rt0
        cmp rt1
        bne .dot
        inc BROW
        sec
        rts

DotBit  .byte $80, $40, $20, $10, $08, $04, $02, $01
; ---------------------------------------------------------------- passwords
; tools/password.py is the model, bit for bit: read it first. PWB is the
; five bytes, PWBUF the eight letters (0-31, ALPHABET's).

; For the report (code_zp.inc, tools/report.py). LogNew: a new adventure.
        SUBROUTINE
LogNew  ldx #L_LIST
        lda #0
.l      jsr LogWr
        dex
        bne .l
        rts

; LogHero: the hero of the last password.
LogHero ldx #L_PASS
        lda HPMAX
        jsr LogWr
        inx
        lda ATK
        asl
        asl
        asl
        asl
        ora DEF
        jsr LogWr
        inx
        lda GOLD+1
        jsr LogWr
        inx
        lda GOLD
        jmp LogWr

; LogDone: the dungeon just conquered joins the list, if it has not yet.
        SUBROUTINE
LogDone ldx #L_STATE
        jsr LogRd
        lsr
        bcc .x
        asl
        jsr LogWr
        ldx #L_TURNS            ; its turns, 8191 at most
        jsr LogRd
        sta rt0
        inx
        jsr LogRd
        sta rt1
        lda rt0
        cmp #32
        bcc .few
        lda #31
        sta rt0
        lda #$FF
        sta rt1
.few    ldx #L_LIST
        jsr LogRd
        sta rt2
        clc
        adc #$10
        jsr LogWr
        lda rt2
        lsr
        lsr
        lsr
        lsr
        sta rt2
        asl
        adc rt2
        adc #L_DONE
        tax
        lda DUNGEON
        asl
        asl
        asl
        asl
        asl
        ora rt0
        jsr LogWr
        inx
        lda rt1
        jsr LogWr
        stx rt2
        ldx #L_LOW
        jsr LogRd
        ldx rt2
        inx
        jmp LogWr
.x      rts

; MakePass: the hero's password into PWBUF.
        SUBROUTINE
MakePass
        jsr LogDone
        jsr LogHero
        lda HPMAX
        sta PWB
        lda ATK
        asl
        asl
        asl
        asl
        ora DEF
        sta PWB+1
        lda GOLD+1
        sta PWB+2
        lda GOLD
        and #$F0
        sta rt0
        lda WORLD
        and #$0F
        ora rt0
        sta PWB+3
        lda WORLD
        and #$30
        asl
        asl
        sta PWB+4
        jsr PwCheck
        ora PWB+4
        sta PWB+4
        ldx #4                  ; the key
.k      lda PWB,x
        eor PwKey,x
        sta PWB,x
        dex
        bpl .k
        ldx #3                  ; chained, from the end: b[i] ^= swap(b[i+1])
.c      lda PWB+1,x
        jsr PwSwap
        eor PWB,x
        sta PWB,x
        dex
        bpl .c
        ldy #0                  ; five bits at a time, from the top
.s      lda #0
        ldx #5
.b      asl PWB+4
        rol PWB+3
        rol PWB+2
        rol PWB+1
        rol PWB
        rol
        dex
        bne .b
        sta PWBUF,y
        iny
        cpy #PW_LEN
        bne .s
        rts

; TryPass: the password in PWBUF read back. Carry clear: it is one, and the
; hero and the dungeons conquered are now its. Carry set: it is not.
        SUBROUTINE
TryPass ldy #0                  ; the 40 bits back, five a letter
.s      lda PWBUF,y
        asl
        asl
        asl
        ldx #5
.b      asl
        rol PWB+4
        rol PWB+3
        rol PWB+2
        rol PWB+1
        rol PWB
        dex
        bne .b
        iny
        cpy #PW_LEN
        bne .s
        ldx #0                  ; unchained: b[i] ^= swap(b[i+1]), from the
.c      lda PWB+1,x             ; start
        jsr PwSwap
        eor PWB,x
        sta PWB,x
        inx
        cpx #4
        bne .c
        ldx #4                  ; the key
.k      lda PWB,x
        eor PwKey,x
        sta PWB,x
        dex
        bpl .k
        jsr PwCheck
        sta rt0
        lda PWB+4
        and #63
        cmp rt0
        bne .no
        lda PWB                 ; the most HP: BCD, 12 or more
        jsr PwBCD
        bcs .no
        cmp #$12
        bcc .no
        lda PWB+2               ; gold: BCD
        jsr PwBCD
        bcs .no
        lda PWB+3
        cmp #$A0
        bcs .no
        lda PWB+1               ; attack and defence: 1-9
        lsr
        lsr
        lsr
        lsr
        jsr PwGear
        bcs .no
        sta ATK
        lda PWB+1
        and #$0F
        jsr PwGear
        bcs .no
        sta DEF
        lda PWB+4               ; the dungeons conquered: one or more
        and #$C0
        lsr
        lsr
        sta rt0
        lda PWB+3
        and #$0F
        ora rt0
        beq .no
        sta WORLD
        lda PWB
        sta HPMAX
        sta HP
        lda PWB+2
        sta GOLD+1
        lda PWB+3
        and #$F0
        sta GOLD
        ldx #L_STATE            ; the report's log: from a password
        lda #$08
        jsr LogWr
        jsr LogHero
        clc
        rts
.no     sec
        rts

; PwCheck: A = the low six bits of b0+b1+b2+b3+(b4's top two), eor PW_CHECK.
PwCheck lda PWB+4
        and #$C0
        clc
        adc PWB
        clc
        adc PWB+1
        clc
        adc PWB+2
        clc
        adc PWB+3
        and #63
        eor #PW_CHECK
        rts

; PwSwap: A's nibbles swapped.
PwSwap  asl
        adc #$80
        rol
        asl
        adc #$80
        rol
        rts

; PwBCD: carry set unless A is two BCD digits. A kept.
PwBCD   pha
        and #$0F
        cmp #10
        pla
        bcs .x
        cmp #$A0
.x      rts

; PwGear: carry set unless A is 1-9. A kept.
PwGear  cmp #1
        bcc .bad
        cmp #10
        rts
.bad    sec
        rts

PwKey   .byte PW_KEY0, PW_KEY1, PW_KEY2, PW_KEY3, PW_KEY4
FBit    .byte 1, 2, 4, 8, 16, 32

        include "map_data.inc"
        SUBROUTINE              ; (the next file starts its own labels)
