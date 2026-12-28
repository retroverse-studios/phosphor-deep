; Phosphor Deep: the report of the adventure, as the message of a QR code and
; its correction, for code.inc. tools/report.py says what each byte is, and
; tools/send.py makes the same message.
;
; First the report, in the log's RAM bank (code_zp.inc). The log has kept the
; bytes that count things as the adventure went; the rest is put round them
; here. Then the message: the page's address, the letters after it, six bits
; of the report each, and filler to 156 bytes. Then 20 bytes for each half of
; the message, from which a phone can mend squares it misreads.
Q_FOUND = 4                     ; tiles taken at a time
PK_MOST = 94                    ; bytes of the report there is room for, before its check

        SUBROUTINE
PackWork
        ldx QST
        lda INTIM
        bmi .out
        cpx #QS_WALK            ; the rest is code.inc's, in the next picture-off part
        bcs .out
        cmp PkNeed-QS_HEAD,x
        bcc .out
        jsr .do
        jmp PackWork
.out    rts
.do     lda PkHi-QS_HEAD,x
        pha
        lda PkLo-QS_HEAD,x
        pha
        rts
PkNeed  .byte 13, 6, 16, 19, 15, 9, 24             ; the timer ticks for a piece of each kind: tests/reports.py measures them
PkLo    .byte <(PkTop-1), <(PkSeeds-1), <(PkLit-1), <(PkScan-1), <(PkLast-1), <(PkText-1), <(PkFix-1)
PkHi    .byte >(PkTop-1), >(PkSeeds-1), >(PkLit-1), >(PkScan-1), >(PkLast-1), >(PkText-1), >(PkFix-1)

; ---------------------------------------------------------------- the report
; PkTop: the hero and the place, bytes 0 to 8.
        SUBROUTINE
PkTop   ldx #0
        lda #PK_EDITION
        jsr LogWr
        inx                     ; how it stands
        jsr LogRd
        and #$0A                ; (the log's: the guardian, and from a password)
        sta QT
        ldy RST
        cpy #4
        beq .map                ; the map 0, dead 1, won 2
        dey
        tya
        lsr
        ror
        ror
        ora QT
        sta QT
.map    ldx #OPT_MON            ; the settings, as turn.inc's Hard reads them
        lda #$40
        jsr PkHard
        bcc .easy
        lda QT
        ora #$20
        sta QT
.easy   ldx #OPT_HEAL
        lda #$80
        jsr PkHard
        bcc .quick
        lda QT
        ora #$10
        sta QT
.quick  bit WORLD
        bpl .bare
        lda QT
        ora #$04
        sta QT
.bare   ldx #L_STATE
        lda QT
        jsr LogWr
        inx                     ; 2: the dungeons conquered
        lda WORLD
        asl
        asl
        jsr LogWr
        inx
        lda DUNGEON
        jsr PkHigh
        ora DEPTH
        jsr LogWr
        inx
        lda HPMAX
        jsr LogWr
        inx
        lda ATK
        jsr PkHigh
        ora DEF
        jsr LogWr
        inx
        lda GOLD+1
        jsr LogWr
        inx
        lda GOLD
        jsr LogWr
        inx                     ; 8: only for the dead
        lda RST
        cmp #2
        beq .dead
        lda #0
.none   jsr LogWr
        inx
        cpx #L_KILLS
        bcc .none
        bcs .list
.dead   jsr LogRd               ; the killer's side, from the log
        and #7
        sta QT
        lda PX
        asl
        asl
        asl
        ora QT
        jsr LogWr
.list   ldx #L_LIST             ; after the list
        jsr LogRd
        pha
        and #$0F
        sta PKMANY
        pla
        lsr
        lsr
        lsr
        lsr
        sta QT
        asl
        adc QT
        adc #L_DONE
        sta PKJ
        lda #0
        sta QI
        sta PKLEFT
        sta PKARM
        lda #1
        sta PKACC
        sta PKF
        inc QST                 ; QS_SEEDS
        rts

PkHigh  asl
        asl
        asl
        asl
        rts

; PkHard: turn.inc's Hard.
PkHard  ldy 0,x
        beq .sw
        cpy #2
        rts
.sw     and SWCHB
        cmp #1
        rts

; PkPut: A is the report's next byte. (No adventure fills it: tools/report.py. If one did, the last floors would be dark.)
PkPut   ldx PKJ
        cpx #PK_MOST
        bcs .full
        inc PKJ
        jmp LogWr
.full   rts

; PkBit: the carry to the report.
PkBit   rol PKACC
        bcc .same
        lda PKACC
        ldy #1
        sty PKACC
        jmp PkPut
.same   rts

; PkSeeds: in the Deep, the seed of floor QI+1, from the floor's own bank.
        SUBROUTINE
PkSeeds ldx #QS_LAST
        lda PKMANY
        beq .set                ; back with a password, and nowhere yet
        ldx DUNGEON
        cpx #DEEP
        bne .end
        cmp QI
        beq .end
        inc QI
        lda #<($F000+REC_ROW*32+REC_SEED)
        sta wp
        lda #>($F000+REC_ROW*32+REC_SEED)
        sta wp+1
        ldx QI
        ldy #1                  ; the high byte first
        jsr RamRd
        jsr PkPut
        ldx QI
        ldy #0
        jsr RamRd
        jmp PkPut
.end    ldx #QS_LIT
        lda #0
        sta QI
.set    stx QST
        rts

; PkAt: A = the tile at column X, row Y of floor PKF. PkRow: wp on row Y.
PkAt    jsr PkRow
        txa
        tay
        ldx PKF
        jmp RamRd
PkRow   lda MapRowLo,y
        sta wp
        lda MapRowHi,y
        sta wp+1
        rts

; PkLit: three rooms of floor PKF, a bit each, seen or not: whether the first
; tile inside the walls has been. That one is never next to a corridor.
        SUBROUTINE
PkLit   lda #3
        sta QCNT
.room   ldx QI                  ; its corner, in the level's record
        ldy #REC_ROW
        jsr PkAt
        sta PKX
        inc PKX
        lda QI
        clc
        adc #6
        tax
        ldy #REC_ROW
        jsr PkAt
        tay
        iny
        ldx PKX
        jsr PkAt
        asl                     ; carry: seen
        jsr PkBit
        inc QI
        dec QCNT
        bne .room
        lda QI
        cmp #6
        bcc .out
        lda #0
        sta PKX
        sta PKY
        inc QST                 ; QS_SCAN
.out    rts

; PkScan: the next few corridor tiles of floor PKF, a bit each, seen or not. In
; the Deep there is not room for them all, so of a floor the hero is not on,
; only every other one. Where a hero fell, what lies there is counted too.
        SUBROUTINE
PkScan  lda #Q_FOUND
        sta QCNT
        ldy PKY
        jsr PkRow
.more   ldy PKX
        ldx PKF
        jsr FindTile
        cpy #LEVEL_W
        beq .row
        sta PKTILE
        sty PKX
        inc PKX
        and #$0F
        ldx PKF
        cmp #T_CORR
        bne .thing
        cpx DEPTH
        beq .send
        lda DUNGEON
        cmp #DEEP
        bne .send
        tya
        eor PKY
        lsr
        bcs .next
.send   lda PKTILE
        asl                     ; carry: seen
        jsr PkBit
        jmp .next
.thing  cpx DEPTH
        bne .next
        cmp #T_ARMOUR
        bcc .left
        bne .next               ; (the shard)
        lda #4
        sta PKARM
        bne .next
.left   tax
        lda PkThing-T_GOLD,x
        clc
        adc PKLEFT
        sta PKLEFT
.next   dec QCNT
        bne .more
        rts
.row    lda #0
        sta PKX
        inc PKY
        lda PKY
        cmp #LEVEL_H
        bcc .out
        lda #0
        sta QI
        ldx #QS_LIT             ; the next floor
        lda PKF
        inc PKF
        cmp PKMANY
        bcc .set
        ldx #QS_LAST
.set    stx QST
.out    rts
PkThing .byte 4, 2, 1           ; gold (each), a potion, a sword

; PkLast: noughts to the end of a byte. For the dead, bytes 9 and 10: the row
; and what lies there, and what killed the hero. Then the letters are
; counted, and the message is begun.
        SUBROUTINE
PkLast  lda PKACC
        cmp #1
        beq .full
        clc
        jsr PkBit
        jmp PkLast
.full   lda RST
        cmp #2
        bne .count
        ldx #L_LEFT
        lda PY
        jsr PkHigh
        ora PKLEFT
        jsr LogWr
        inx                     ; L_WHO
        lda MNAME
        asl
        asl
        asl
        ora PKARM
        jsr LogWr
.count  lda PKJ                 ; the check goes here. So many bytes and it make
        sta PKEND               ; four letters for every three, and two or three for what is over
        clc
        adc #1
        ldx #2                  ; the # and the game's letter
        sec
.three  sbc #3
        bcc .over
        inx
        inx
        inx
        inx
        bcs .three
.over   adc #3                  ; (carry clear) 0, 1 or 2 over
        beq .len
        inx
        inx
        cmp #2
        bcc .len
        inx
.len    stx PKLEN
        lda #PK_CHECK
        sta PKSUM
        lda #0
        sta QI
        sta PKJ
        sta PKBITS
        lda #$40                ; the mark of a piece of any letters, before their count
        sta PKCAR
        inc QST                 ; QS_TEXT
        rts

; ---------------------------------------------------------------- the message
; PkText: the next byte. After the address, which is whole bytes, come four
; bits of a mark, so every letter has its halves in two bytes.
        SUBROUTINE
PkText  ldx QI
        cpx #PK_HEAD
        bcs .text
        lda PkHead,x
        jmp .put
.text   txa
        sbc #PK_HEAD            ; carry is set
        bne .notlen
        lda PKLEN
        bne .letter
.notlen cmp #2
        bcc .hash
        beq .game
        cmp PKLEN
        beq .bits
        bcc .bits
        sbc #1                  ; carry is set
        cmp PKLEN
        beq .last
        sbc PKLEN               ; filler, two bytes by turns: carry is set, and this is 1 for the first
        lsr
        lda #$EC
        bcs .put
        lda #$11
        bne .put
.last   lda #0                  ; four noughts end it
        beq .letter
.hash   lda #"#"
        bne .letter
.game   lda #PK_GAME
        bne .letter
.bits   lda #6                  ; six bits of the report
        sta QCNT
        lda #0
        sta QT
.bit    dec PKBITS
        bpl .have
        jsr PkNext
        sta PKBUF
        lda #7
        sta PKBITS
.have   asl PKBUF
        rol QT
        dec QCNT
        bne .bit
        ldx QT
        lda PkSafe,x
.letter tax
        lsr
        lsr
        lsr
        lsr
        ora PKCAR
        sta QT
        txa
        asl
        asl
        asl
        asl
        sta PKCAR
        lda QT
.put    pha
        lda QI
        jsr PkMsg
        pla
        jsr MsgWr
        inc QI
        lda QI
        cmp #2*QR_BLOCK
        bcc .out
        lda #0
        sta QI
        sta QK
        inc QST                 ; QS_FIX
.out    rts

; PkNext: the report's next byte, then the check, then noughts.
PkNext  ldx PKJ
        inc PKJ
        cpx PKEND
        beq .check
        bcs .nought
        jsr LogRd
        tax
        clc
        adc PKSUM
        sta PKSUM
        txa
        rts
.check  lda PKSUM
        rts
.nought lda #0
        rts

; PkMsg: wp on byte A of the message, to read. MsgRd: A = it. MsgWr: A to it.
PkMsg   sta wp
        lda #MSG_PAGE
        sta wp+1
        rts
MsgRd   ldx #RAM_LOG
        ldy #0
        jmp RamRd
MsgWr   ldx #RAM_LOG
        ldy #>WOFF              ; the write port
        sty QT
        pha
        lda wp+1
        ora QT
        sta wp+1
        pla
        ldy #0
        jmp RamWr

; ---------------------------------------------------------------- the correction
; PkFix: one byte of the message into QEC, or, after a block's last, QEC to
; the RAM. Reed and Solomon's sum: what falls off the top, with the byte,
; times each number of QGen, is added in, all in the field of 256 numbers
; where adding is eor and multiplying is adding logarithms.
        SUBROUTINE
PkFix   ldx QI
        bne .on
        lda #0
        ldx #QR_EC-1
.c      sta QEC,x
        dex
        bpl .c
        ldx QI
.on     cpx #QR_BLOCK
        bcs .keep
        txa
        ldx QK
        beq .a
        adc #QR_BLOCK           ; carry is clear
.a      jsr PkMsg
        jsr MsgRd
        inc QI
        eor QEC
        beq .shift
        tax
        lda QLog,x
        sta QT
        ldx #0
.r      lda QT
        clc
        adc QGen,x
        adc #0                  ; less 255, if it is over
        tay
        lda QExp,y
        cpx #QR_EC-1
        beq .top
        eor QEC+1,x
        sta QEC,x
        inx
        bne .r
.shift  ldx #0
.s      lda QEC+1,x
        sta QEC,x
        inx
        cpx #QR_EC-1
        bne .s
        lda #0
.top    sta QEC,x
        rts
.keep   lda QI                  ; QEC to the RAM, half of it a piece
        inc QI
        sec
        sbc #QR_BLOCK
        tax
        lda QEC,x
        pha
        txa
        ldx QK
        beq .b
        clc
        adc #QR_EC
.b      clc
        adc #2*QR_BLOCK
        jsr PkMsg
        pla
        jsr MsgWr
        lda QI
        cmp #QR_BLOCK+QR_EC/2
        beq .out
        cmp #QR_BLOCK+QR_EC
        bne .keep
        lda #0
        sta QI
        inc QK
        lda QK
        cmp #2
        bcc .out
        lda #0                  ; the walk starts at the bottom right, going up
        sta QK
        sta QCNT
        sta QROW
        sta QS
        sta QDIR
        lda #QR_N-1
        sta QC
        inc QST                 ; QS_WALK
.out    rts

        PK_TABLE
        ALIGN 256
        QR_SUMS_TABLE

        ECHO "slice 12, the report:", [$F7F7 - *]d, "bytes free"
        ds [$F7F7 - *], $FF
        lda #SL_PACK            ; code.inc's HopTo comes in here, at the jmp
        sta curslice
        sta $3F
        jmp PackWork
        SUBROUTINE              ; (the next file starts its own labels)
