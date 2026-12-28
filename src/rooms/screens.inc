; Phosphor Deep: the screens slice. The lines of the world map (RST 4) and
; of the CONTINUE screen (RST 5), composed into lbuf as the text slice
; composes the game's (text.inc), and their text. The game slice calls in
; through FarSlice; ScreenGo must be at FarGo's address.

        SUBROUTINE
ScreenGo
        lda SGoHi,x
        pha
        lda SGoLo,x
        pha
        rts

SGoLo   .byte <(ScreenLine-1)
SGoHi   .byte >(ScreenLine-1)

; ScreenLine: half line COMPOSED of the map or the CONTINUE screen.
        SUBROUTINE
ScreenLine
        lda COMPOSED
        lsr
        tax                     ; the line
        lda #0
        bcc .h
        lda #12
.h      sta rt0                 ; its first column
        lda RST
        cmp #5
        bne MapLine
        jmp PassLine

; MapLine: line X of the world map: 0-8 the chart (world.inc draws it), 9
; the region, 10 the dungeon, 11 what it is (open, conquered or sealed; or
; the password), 12 the hero.
        SUBROUTINE
MapLine cpx #9
        bcc .none
        beq .reg
        cpx #11
        bcc .name
        beq .what
        lda #<MapStatT
        ldy #>MapStatT
        bne .go
.none   lda #$FF                ; the chart's: nothing to draw
        sta COMPOSED
        rts
.reg    lda MPASS               ; with the password up, how to get the code
        beq .region
        lda #<MapCodeT
        ldy #>MapCodeT
        bne .go
.region ldy SITE
        ldx DunRegion,y
        lda RegLo,x
        ldy RegHi,x
        jmp .go
.name   ldx SITE
        lda DunLo,x
        ldy DunHi,x
        jmp .go
.what   lda MPASS               ; the password, just won or asked for
        beq .state
        lda #<MapPassT
        ldy #>MapPassT
        bne .go
.state  ldx SITE
        lda WORLD
        and SBit,x
        beq .open
        lda #<MapDoneT
        ldy #>MapDoneT
        bne .go
.open   cpx #DEEP
        bne .enter
        lda MSHARDS
        cmp #SHARDS_NEEDED
        bcs .enter
        lda #<MapSealT
        ldy #>MapSealT
        bne .go
.enter  lda #<MapOpenT
        ldy #>MapOpenT
.go     sta rp
        sty rp+1
        jmp SExpand

; PassLine: line X of the CONTINUE screen: the question (or the answer) on
; line 0, the password on line 5, a ^ under the letter being changed on
; line 6, the keys under them.
        SUBROUTINE
PassLine
        txa
        bne .not0
        lda #<PassAskT
        ldy #>PassAskT
        ldx MSG
        cpx #MSG_NOPASS
        bne .go
        lda #<PassNoT
        ldy #>PassNoT
        bne .go
.not0   cpx #6
        beq .mark
        lda PassLo,x
        ldy PassHi,x
        bne .go
        lda #<SBlank            ; (no line here)
        ldy #>SBlank
.go     sta rp
        sty rp+1
        jmp SExpand
.mark   lda #<SBlank            ; blank, and a ^ under the letter
        sta rp
        lda #>SBlank
        sta rp+1
        jsr SExpand
        lda PWPOS               ; its column: PASS_COL + the letter, a space
        cmp #4                  ; after the fourth
        adc #PASS_COL
        sec
        sbc rt0
        cmp #12
        bcs .x
        tax
        lda #"^"
        sta lbuf,x
.x      rts

; SExpand: as text.inc's Expand, columns rt0 to rt0+11 of the template at rp
; into lbuf: a byte under 16 a digit of a number (SSrc), 16-23 a letter of
; the password (PWBUF), 0 the end, blanks after it.
        SUBROUTINE
SExpand lda #0
        sec
        sbc rt0
        tax                     ; the column, less rt0
        ldy #0
.next   lda (rp),y
        beq .pad
        iny
        cmp #32
        bcs .put
        sty rt1
        cmp #16
        bcc .digit
        tay                     ; a letter of the password
        lda PWBUF-16,y
        tay
        lda PwAlpha,y
        ldy rt1
        jmp .put
.digit  tay
        lda SHigh-1,y
        sta rt2
        lda SSrc-1,y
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

SSrc    .byte HP, HP, HPMAX, HPMAX, GOLD+1, GOLD+1, GOLD, GOLD, DEPTH, ATK, DEF, MFLOORS, MSHARDS
SHigh   .byte 1, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0
SBit    .byte 1, 2, 4, 8, 16, 32, 64, 128
SBlank  .byte 0

        include "screen_data.inc"
        SUBROUTINE              ; (the next file starts its own labels)
