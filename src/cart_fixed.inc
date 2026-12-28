; Phosphor Deep's routines in the fixed slice: everything that touches the level,
; which lives in cartridge RAM bank DEPTH (1-9: each level keeps its own, so
; it can be entered again). Row y (0-10) of the level is at $F000 + 32y to
; read, and $400 above that to write; row 11 (REC_ROW) is the level's record. A row never crosses a
; page, so indexed writes are safe (KIT.md, "Things that have bitten").
; Each routine puts the room's slice back before it returns.

; MapGet: A = the tile at column X, row Y. X is kept.
        SUBROUTINE
MapGet  lda MapRowLo,y
        sta wp
        lda MapRowHi,y
        sta wp+1
        stx gy
        ldy gy
        lda DEPTH               ; the level's bank
        sta $3E
        lda (wp),y
        ldy curslice
        sty $3F
        rts

; MapPut: the tile A to column X, row Y. X is kept.
        SUBROUTINE
MapPut  pha
        lda MapRowLo,y
        sta wp
        lda MapRowHi,y
        ora #$04                ; the write port
        sta wp+1
        stx gy
        ldy gy
        lda DEPTH               ; the level's bank
        sta $3E
        pla
        sta (wp),y
        ldy curslice
        sty $3F
        rts

; MapFetch: the 12 tiles of row Y from column X into lbuf.
        SUBROUTINE
MapFetch
        stx gy
        lda MapRowLo,y
        clc
        adc gy
        sta wp
        lda MapRowHi,y
        sta wp+1
        lda DEPTH               ; the level's bank
        sta $3E
        ldy #11
.f      lda (wp),y
        sta lbuf,y
        dey
        bpl .f
        lda curslice
        sta $3F
        rts

; SeenRun: mark A tiles (1 or more) of row Y, from column X, as seen.
        SUBROUTINE
SeenRun sta gy
        txa
        clc
        adc MapRowLo,y
        sta wp
        lda MapRowHi,y
        sta wp+1
        lda DEPTH               ; the level's bank
        sta $3E
        ldy gy
        dey
.s      lda (wp),y
        ora #$80
        tax
        lda wp+1
        ora #$04                ; the write port
        sta wp+1
        txa
        sta (wp),y
        lda wp+1
        and #$FB                ; back to the read port
        sta wp+1
        dey
        bpl .s
        lda curslice
        sta $3F
        rts

; FarCall: routine X of the level slice (FarGo, gen.inc), from the game's.
; FarSlice: routine X of slice A (its dispatcher at FarGo's address).
FarCall lda #SL_GEN
FarSlice
        sta curslice
        sta $3F
        jsr FarGo
        lda #SL_DEEP
        sta curslice
        sta $3F
        rts

; MonRow: the next monster in row A, from monster X down: carry clear, X
; the monster, A its column, gy its kind and wp its flags; carry set: none.
; Y is lost. (turn.inc says where the monsters are.)
        SUBROUTINE
MonRow  sta gy
        lda DEPTH               ; the level's bank
        sta $3E
.l      lda $F000+F_Y*32+MON_COL,x
        cmp gy
        beq .f
        dex
        bpl .l
.f      lda $F000+F_KIND*32+MON_COL,x
        sta gy
        lda $F000+F_FLAGS*32+MON_COL,x
        sta wp
        lda $F000+F_X*32+MON_COL,x
        ldy curslice
        sty $3F
        cpx #NMON
        rts

; PicRow: lbuf's 12 bytes, a byte a column of 8 dots, to the picture's row
; Y as the kernel counts (79 - row). The world map's chart, a row at a time.
        SUBROUTINE
PicRow  lda #RAM_PIC
        sta $3E
        ldx #11
.l      lda ColWLo,x
        sta wp
        lda ColWHi,x
        sta wp+1
        lda lbuf,x
        sta (wp),y
        dex
        bpl .l
        lda curslice
        sta $3F
        rts

; The log of the adventure (rooms/code_zp.inc). LogRd: A = byte X of it. LogWr: A to
; byte X. LogInc: byte X up by 1, but not past 255. A and X are kept, or as said; Y is lost.
        SUBROUTINE
LogRd   ldy #RAM_LOG
        sty $3E
        lda $F000,x
        ldy curslice
        sty $3F
        rts
LogInc  jsr LogRd
        clc
        adc #1
        beq .x
LogWr   ldy #RAM_LOG
        sty $3E
        sta $F400,x
        ldy curslice
        sty $3F
.x      rts

; RamRd: A = the byte at (wp),Y in RAM bank X. RamWr: A to (wp),Y there, wp
; in the write port. X is lost.
RamRd   stx $3E
        lda (wp),y
        ldx curslice
        stx $3F
        rts
RamWr   stx $3E
        sta (wp),y
        ldx curslice
        stx $3F
        rts

; FindTile: from column Y of the row at (wp) in RAM bank X, the next corridor or thing to
; pick up. A = the tile and Y its column, or Y = LEVEL_W if there is none. X is lost.
        SUBROUTINE
FindTile stx $3E
.n      cpy #LEVEL_W
        beq .end
        lda (wp),y
        and #$0F
        cmp #T_CORR
        beq .hit
        cmp #T_GOLD
        bcs .hit
        iny
        bne .n
.hit    lda (wp),y
.end    ldx curslice
        stx $3F
        rts

MapRowLo .byte <($F000+0*32),<($F000+1*32),<($F000+2*32),<($F000+3*32)
         .byte <($F000+4*32),<($F000+5*32),<($F000+6*32),<($F000+7*32)
         .byte <($F000+8*32),<($F000+9*32),<($F000+10*32),<($F000+11*32)
MapRowHi .byte >($F000+0*32),>($F000+1*32),>($F000+2*32),>($F000+3*32)
         .byte >($F000+4*32),>($F000+5*32),>($F000+6*32),>($F000+7*32)
         .byte >($F000+8*32),>($F000+9*32),>($F000+10*32),>($F000+11*32)
