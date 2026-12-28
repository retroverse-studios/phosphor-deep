; Phosphor Deep: the code's page, the adventure as a QR code for a phone to
; take to the report page. It comes from the tombstone, the win screen or the
; map with its password up, and goes back there. It is a room of the kit's
; (ROOM_CODE), so that it can have a kernel of its own, but the game goes to
; it and back without the kit starting a room: the hero's variables stay.
;
; tools/send.py makes the same code in Python. What it says is packed by
; pack.inc, in the next slice. Then the squares: the code of an empty message
; is copied to the picture's RAM, and every 1 in the message turns one square
; over. The code is on show while that is done, so it can be seen to settle.
;
; The kernel, from our Lot & Block: the two players, three copies of each side
; by side, with new shapes stored as the beam crosses. 48 dots, steady. A
; square is one dot wide and two TV lines high. The squares are the picture's
; first six strips, rows 19 to 63. The loop that shows them has to run with
; that RAM in the window, so it is copied to a strip that is not in use, at
; the same address as it has here: what comes before and after it runs from
; the ROM.
QR_LIGHT = $0E
QR_DARK  = 0
QR_ABOVE = 16                   ; light lines above and below the code
QR_BELOW = 15
QR_Y0    = 16                   ; the bottom row of squares, as the kit's strips count
Q_STEPS  = 4                    ; squares walked at a time
Q_PIECE  = 15                   ; bytes copied at a time
        IF QR_ABOVE + QR_BELOW + 2*QR_N + 7 != 128
            ECHO "the code's kernel has 128 lines"
            ERR
        ENDIF

        SUBROUTINE
CodeWork
        cmp #0
        bne .units
        jsr CdInput
.units  ldx QST
        lda INTIM
        bmi .out
        cmp CdNeed,x
        bcc .out
        cpx #QS_COPY
        bcc .words
        beq .copy
        cpx #QS_WALK
        bcc .pack
        beq .walk
        cpx #QS_LEAVE
        bcc .out                ; it is all there
        jsr CdLeave
        lda room
        cmp #ROOM_CODE
        beq .units
.out    rts
.words  jsr CdWords
        jmp .units
.copy   jsr CdCopy
        jmp .units
.walk   jsr CdWalk
        jmp .units
.pack   jmp HopTo               ; to the next slice
; The timer ticks a piece of each kind needs: tests/reports.py measures them.
CdNeed  .byte 29, 16, 0, 0, 0, 0, 0, 0, 0, 20, 0, 17

; ---------------------------------------------------------------- the controls
        SUBROUTINE
CdInput lda btnNew
        lsr
        bcc .on
        lda #ROOM_DEEP          ; RESET: a new game, as anywhere
        sta nextroom
        rts
.on     lda QST
        cmp #QS_LEAVE
        beq .ret
        bit btnNew              ; fire, or left: back
        bmi .go
        bit joyNew
        bvc .ret
.go     lda #QS_LEAVE
        sta QST
        lda #0
        sta QI
.ret    rts

; CdWords: piece 0, quiet, the page's colours, and the last of the old screen
; under the code cleared. Then the two lines of text, half a line a piece.
        SUBROUTINE
CdWords ldx QI
        bne .text
        stx SNDT
        stx AUDV0
        stx QK
        lda #$80+ROWS_CODE
        ldy OPT_PHOS
        beq .list
        tya                     ; one colour for everything
        clc
        adc #$80+ROWS_ONE-1
.list   sta nextroom
        ldx #11
        lda #0
.z      sta lbuf,x
        dex
        bpl .z
        ldy #15                 ; rows 64 and 65
        jsr PicRow
        ldy #14
        jsr PicRow
        inc QI
        rts
.text   lda CdCol-1,x
        sta tcol
        lda CdRow-1,x
        sta trow
        lda CdAt-1,x
        sta tptr
        lda #>CdText
        sta tptr+1
        lda #12
        sta tlen
        jsr DrawStr
        inc QI
        lda QI
        cmp #5
        bcc .out
        lda #0
        sta QI
        inc QST                 ; QS_COPY
.out    rts
CdCol   .byte 0, 12, 0, 12
CdRow   .byte 66, 66, 72, 72
CdAt    .byte <CdText, <(CdText+12), <(CdText+24), <(CdText+36)

; Away from here: the picture is cleared first, a strip a piece, so that the
; code's squares and the kernel are never seen as the game's. Then what the
; game's screen needs to draw itself again.
        SUBROUTINE
CdLeave ldx QI
        cpx #12
        bcs .go
        inc QI
        jmp ClearCol
.go     lda #$FF
        sta COMPOSED
        sta MTURN
        sta PENDLIGHT
        sta PAINTED
        sta PROOM
        ldx #$FF
        ldy #$FF
        lda #0
        sta REPEAT
        lda RST
        cmp #4
        bne .set
        lda #0                  ; the map, as MapEnter has it, the password still up
        sta MROW
        lda #<MapArt
        sta MPTR
        lda #>MapArt
        sta MPTR+1
        stx LITSITE
        lda #5
        sta BROW
        lda #1
        sta MPASS
        lda WORLD
        and #$3F
        ldx #0
.b      lsr
        bcc .z
        inx
.z      bne .b
        stx MSHARDS
        ldx #0                  ; (lines 0-8 are the chart)
        ldy #$FC
.set    stx DIRTY
        stx DIRTY+1
        sty DIRTY+2
        lda #$03
        sta DIRTY+3
        lda #ROOM_DEEP
        sta room
        rts

; ---------------------------------------------------------------- the squares
; CdCopy: Q_PIECE bytes of the empty code, a strip after another, and then
; of the kernel. QK is the strip and QI how far down it.
        SUBROUTINE
CdCopy  ldx QK
        lda CdFromLo,x
        sta QF0
        lda CdFromHi,x
        sta QF0+1
        lda CdToLo,x
        sta wp
        lda CdToHi,x
        sta wp+1
        lda #Q_PIECE
        sta QCNT
.b      ldy QI
        inc QI
        lda (QF0),y
        ldx #RAM_PIC
        jsr RamWr
        dec QCNT
        bne .b
        lda QI
        ldx QK
        cmp CdLong,x
        bcc .out
        lda #0
        sta QI
        inc QK
        cpx #6
        bcc .out
        inc QST                 ; QS_HEAD
.out    rts
CdFromLo .byte <QBase0, <QBase1, <QBase2, <QBase3, <QBase4, <QBase5, <CdLoop
CdFromHi .byte >QBase0, >QBase1, >QBase2, >QBase3, >QBase4, >QBase5, >CdLoop
CdToLo  .byte <(COL0+QR_Y0), <(COL1+QR_Y0), <(COL2+QR_Y0), <(COL3+QR_Y0), <(COL4+QR_Y0), <(COL5+QR_Y0), <CdLoop
CdToHi  .byte >(COL0+WOFF+QR_Y0), >(COL1+WOFF+QR_Y0), >(COL2+WOFF+QR_Y0), >(COL3+WOFF+QR_Y0), >(COL4+WOFF+QR_Y0), >(COL5+WOFF+QR_Y0), >(CdLoop+WOFF)
CdLong  .byte QR_N, QR_N, QR_N, QR_N, QR_N, QR_N, 60
        IF (QR_N % Q_PIECE) || (60 % Q_PIECE)
            ECHO "a strip is a whole number of pieces"
            ERR
        ENDIF

; ---------------------------------------------------------------- the picture
        SUBROUTINE
CodeKernel
        lda QST
        cmp #QS_HEAD
        bcc .dark               ; nothing to show yet
        cmp #QS_LEAVE
        bne .show
.dark   ldx #128
.d      sta WSYNC
        dex
        bne .d
        jmp HiTail
.show   sta WSYNC               ; three dark lines, to put the players side by side
        lda #3                  ; three copies of each, close together
        sta NUSIZ0
        sta NUSIZ1
        sta VDELP0
        sta VDELP1
        lda #QR_DARK
        sta COLUP0
        sta COLUP1
        lda #$10
        sta HMP0
        lda #$20
        sta HMP1
        sta WSYNC
        ldx #6                  ; 2
.wait   dex                     ; 5 a turn, less 1: 29
        bne .wait               ; 31
        IF (>.wait) != (>*)
            ECHO "the code's players are placed by a loop that crosses a page"
            ERR
        ENDIF
        nop                     ; 33
        nop                     ; 35
        nop                     ; 37
        sta RESP0               ; 40
        sta RESP1               ; 43: 48 dots from dot 56
        sta WSYNC
        sta HMOVE
        ldx #QR_ABOVE
        lda #QR_LIGHT
.above  sta WSYNC
        sta COLUBK
        dex
        bne .above
        jmp CdIn

        ECHO "slice 11, the code's page:", [$F310 - 8 - *]d, "bytes free before the kernel's loop"
        ds [$F310 - 8 - *], $FF       ; the loop is where a strip of the picture is, clear of the text's rows
CdIn    ldy #QR_N-1             ; 2 bytes
        lda #2*QR_N-1           ; 2
        sta QLINE               ; 2
        stx $3E                 ; 2: X is 0, the picture's bank
CdLoop  sta WSYNC               ; from here to the sta $3F it runs in the RAM
        lda COL0+QR_Y0,y        ; 4
        sta GRP0                ; 7, waits: VDELP0
        lda COL1+QR_Y0,y        ; 11
        sta GRP1                ; 14, and the first strip shows
        lda COL2+QR_Y0,y        ; 18
        sta GRP0                ; 21, and the second
        lda COL3+QR_Y0,y        ; 25
        sta QHOLD               ; 28
        ldx COL4+QR_Y0,y        ; 32
        lda COL5+QR_Y0,y        ; 36
        tay                     ; 38
        lda QHOLD               ; 41
        sta GRP1                ; 44, the third
        stx GRP0                ; 47, the fourth
        sty GRP1                ; 50, the fifth
        sta GRP0                ; 53, the sixth
        dec QLINE               ; 58
        bmi .out                ; 60
        lda QLINE               ; 63
        lsr                     ; 65: two lines to a square
        tay                     ; 67
        bpl CdLoop              ; 70
.out    lda #SL_CODE
        sta $3F                 ; and from here in the ROM again
CdOut   sta WSYNC
        lda #0
        sta GRP0
        sta GRP1
        sta GRP0
        sta VDELP0
        sta VDELP1
        ldx #QR_BELOW
.below  sta WSYNC
        dex
        bne .below
        ldx #0                  ; three dark lines, to put them back where the kit has them
        ldy flicker
        beq .even
        lda frame
        and #1
        tax
.even   sta WSYNC
        lda #0
        sta COLUBK
        lda #6
        sta NUSIZ0
        sta NUSIZ1
        sta WSYNC
        lda PlaceP0,x           ; 4: to the cycle as the kit's Frame has it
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
        sta HMOVE               ; 3
        jsr Return              ; 15: the HM registers are left alone for 24 cycles
        jsr Return              ; 27
        sta HMCLR               ; 30
        jmp HiTail
        IF (CdLoop != $F310) || ((CdOut - CdLoop) > 60)
            ECHO "the code's loop is not where its copy goes"
            ERR
        ENDIF

; CdWalk: Q_STEPS squares further. Byte QK of the code goes to eight squares:
; QB has its bits and QCNT is how many are left. The bytes of the message's
; two blocks take turns, and then those of their correction. The walk goes up
; the right two columns and down the next two, right square and then left, and
; steps over the squares that are fixed.
        SUBROUTINE
CdWalk  lda #Q_STEPS
        sta QT
        lda QK
        ora QCNT
        bne .step
        jsr CdPair              ; the first: pack.inc has set where the walk starts
.step   lda QCNT
        bne .square
        lda QK                  ; the next byte
        cmp #2*QR_BLOCK
        bcs .fix
        lsr                     ; carry: the second block
        bcc .at
        adc #QR_BLOCK-1
        bne .at
.fix    sbc #2*QR_BLOCK
        lsr
        bcc .f1
        adc #QR_EC-1
.f1     clc
        adc #2*QR_BLOCK
.at     sta wp
        lda #MSG_PAGE
        sta wp+1
        ldx #RAM_LOG
        ldy #0
        jsr RamRd
        sta QB
        lda #8
        sta QCNT
.square ldy QROW
        lda QS
        bne .left
        inc QS
        lda (QF0),y
        and QM0
        bne .more
        ldx QC
        jsr CdPut
        jmp .more
.left   lda (QF1),y
        and QM1
        bne .fixed
        ldx QC
        dex
        jsr CdPut
.fixed  dec QS
        lda QDIR                ; on a row
        bne .down
        inc QROW
        lda QROW
        cmp #QR_N
        bcc .more
        dec QROW
        bcs .pair
.down   dec QROW
        bpl .more
        inc QROW
.pair   lda QDIR
        eor #1
        sta QDIR
        dec QC
        dec QC
        lda QC
        cmp #6                  ; the column of the dotted line is no pair's
        bne .p
        dec QC
.p      jsr CdPair
.more   lda QCNT
        bne .on
        inc QK
        lda QK
        cmp #2*(QR_BLOCK+QR_EC)
        bcs .end
.on     dec QT
        beq .out
        jmp .step
.end    inc QST                 ; QS_DONE
.out    rts

; The next bit of the byte: a 1 turns over the square in column X of row QROW.
CdPut   dec QCNT
        asl QB
        bcc .same
        inx                     ; the code starts at dot QR_DOT
        lda #79-QR_Y0
        sec
        sbc QROW
        tay
        jmp FlipDot
.same   rts

; CdPair: where the fixed squares of columns QC and QC-1 are listed.
        SUBROUTINE
CdPair  ldx #0
        ldy QC
        iny                     ; the code starts at dot QR_DOT
        tya
        jsr .one
        ldx #2
        lda QC
.one    pha
        lsr
        lsr
        lsr
        tay
        lda CdFixLo,y
        sta QF0,x
        lda CdFixHi,y
        sta QF0+1,x
        txa
        lsr
        tax
        pla
        and #7
        tay
        lda BitMask,y
        sta QM0,x
        rts
        IF QR_DOT != 1
            ECHO "CdPair and CdPut have the code at dot 1"
            ERR
        ENDIF
CdFixLo .byte <QFix0, <QFix1, <QFix2, <QFix3, <QFix4, <QFix5
CdFixHi .byte >QFix0, >QFix1, >QFix2, >QFix3, >QFix4, >QFix5

        QR_BASE_TABLE
        QR_FIXED_TABLE
        ALIGN 64
        QR_WORDS_TABLE

; HopTo: to the next slice. PackWork's end has the same bytes at this address:
; the write changes the slice, and the jmp is read from the other.
        ECHO "slice 11, the code's page:", [$F7F7 - *]d, "bytes free"
        ds [$F7F7 - *], $FF
HopTo   lda #SL_PACK
        sta curslice
        sta $3F
        jmp CodeWork
