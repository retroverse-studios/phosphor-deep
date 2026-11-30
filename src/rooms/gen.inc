; Phosphor Deep: the dungeon generator, in a slice of its own (the game
; calls it through GenCall, in the fixed slice).
;
; tools/gen.py is its model, draw for draw: read that first. The level is
; 24 by 11 tiles in a 3 by 2 grid of cells, one room a cell, corridors to
; the room on the right and (1-3 columns) to the room below; the player
; starts in one row of cells and the stairs are in the other.
;
; It runs in units, a few a frame: GenUnit does the next one. NewLevel
; starts it (GSTEP and GI 0); GSTEP 5 is a level made.
; GSTEP says which kind:
;   0  plan room GI (0-5); after the last, the rest of the plan
;   1  clear row GI (0-10) to rock
;   2  draw row GROW of room GI
;   3  corridor GI: 0-3 across (rooms 0-1, 1-2, 3-4, 4-5), 4-6 down
;   4  GI 0: the stairs and the start; 1-3: gold, gold, a potion
;
; Its scratch is lbuf's 12 bytes: nothing is drawn while a level is made.

gm      = lbuf                  ; RandN: the multiplier
gr      = lbuf+1                ; RandN: the random byte
cx      = lbuf+2                ; Walk: where the corridor is
cy      = lbuf+3
tx      = lbuf+4                ; Walk: where it goes
ty      = lbuf+5
gtile   = lbuf+6
gend    = lbuf+7
gn      = lbuf+8
gw      = lbuf+9
gh      = lbuf+10

ROCK    = T_ROCK | $70          ; a tile in no room
CORR    = T_CORR | $70

; GenUnit: the next unit.
        SUBROUTINE
GenUnit ldx GSTEP
        lda GenHi,x
        pha
        lda GenLo,x
        pha
        rts

GenLo   .byte <(PlanRoom-1), <(ClearRow-1), <(RoomRow-1), <(Link-1), <(Items-1)
GenHi   .byte >(PlanRoom-1), >(ClearRow-1), >(RoomRow-1), >(Link-1), >(Items-1)

; ---------------------------------------------------------------- 0: the plan
        SUBROUTINE
PlanRoom
        ldx GI
        lda #4                  ; 4-7 wide
        jsr RandN
        adc #4                  ; (RandN leaves carry clear)
        sta gw
        lda #3                  ; 3-5 tall
        jsr RandN
        adc #3
        sta gh
        lda #8                  ; left: 0 to 7-w into the cell
        sec
        sbc gw
        jsr RandN
        adc CellX,x
        sta RoomX0,x
        adc gw
        sbc #0                  ; carry clear: - 1
        sta RoomX1,x
        lda #6                  ; top: 0 to 5-h into the cell
        sec
        sbc gh
        jsr RandN
        adc CellY,x
        sta RoomY0,x
        adc gh
        sbc #0
        sta RoomY1,x
        inx
        stx GI
        cpx #6
        bne .x
        lda #7                  ; which columns join top to bottom: 1-7
        jsr RandN
        adc #1
        sta DOWNM
        lda #6                  ; the start's room
        jsr RandN
        sta SROOM
        lda #3                  ; the stairs': in the other row of cells
        jsr RandN
        ldx SROOM
        cpx #3
        bcs .s
        adc #3
.s      sta TROOM
        jmp NextStep
.x      clc
        rts

CellX   .byte 0, 8, 16, 0, 8, 16
CellY   .byte 0, 0, 0, 6, 6, 6

; ---------------------------------------------------------------- 1: rock
        SUBROUTINE
ClearRow
        ldx #LEVEL_W-1
.l      lda #ROCK
        ldy GI
        jsr MapPut
        dex
        bpl .l
        inc GI
        lda GI
        cmp #LEVEL_H
        bne .x
        jsr NextStep
        lda RoomY0              ; room 0's top row first
        sta GROW
.x      clc
        rts

; ---------------------------------------------------------------- 2: rooms
; A wall row is all '-'; any other is '|', floor, '|'.
        SUBROUTINE
RoomRow ldx GI
        txa
        asl
        asl
        asl
        asl
        sta gn                  ; the room's number, as the tile has it
        lda RoomX1,x
        sta gend
        lda RoomX0,x
        sta cx
        ldy #T_HWALL
        lda GROW
        cmp RoomY0,x
        beq .w
        cmp RoomY1,x
        beq .w
        ldy #T_VWALL
.w      sty gtile
.l      lda gtile
        ora gn
        ldx cx
        ldy GROW
        jsr MapPut
        lda gtile
        cmp #T_HWALL
        beq .n
        lda #T_FLOOR            ; inside: floor, and a wall at the end
        inx
        cpx gend
        bne .f
        lda #T_VWALL
.f      sta gtile
.n      inc cx
        lda gend
        cmp cx
        bcs .l
        ldx GI                  ; the next row, or the next room's first
        lda GROW
        inc GROW
        cmp RoomY1,x
        bne .x
        inx
        stx GI
        cpx #6
        beq NextStep
        lda RoomY0,x
        sta GROW
.x      clc
        rts

; NextStep: on to the next kind of unit, from its first. Carry clear.
NextStep
        inc GSTEP
        lda #0
        sta GI
        clc
        rts

; ---------------------------------------------------------------- 3: corridors
        SUBROUTINE
Link    ldx GI
        inc GI
        cpx #4
        bcs .down
        lda AcrossRoom,x        ; across: a door in A's right wall, one in
        tax                     ; B's left, and a corridor between with
        stx gn                  ; its bend at a random column
        jsr InRow
        sta cy                  ; ya
        inx
        jsr InRow
        sta ty                  ; yb
        ldx gn
        lda RoomX0+1,x
        sec
        sbc RoomX1,x
        sbc #1                  ; the free columns between
        jsr RandN
        sec
        adc RoomX1,x
        sta tx                  ; xm
        lda RoomX1,x
        tax
        ldy cy
        lda gn
        jsr PutDoor
        ldx gn
        lda RoomX0+1,x
        sta gend
        tax
        ldy ty
        lda gn
        clc
        adc #1
        jsr PutDoor
        ldx gn
        lda RoomX1,x
        sta cx
        inc cx
        jsr Walk                ; along to the bend, then to B's row
        ldx gend
        dex
        stx tx
        jsr Walk                ; then along to B's door
        clc
        rts
.down   txa                     ; down: column GI-4, if it was chosen
        sec
        sbc #4
        tax
        lda DownBit,x
        and DOWNM
        bne .d
.dx     lda GI
        cmp #7
        beq NextStep
        clc
        rts
.d      stx gn                  ; a door in T's bottom wall, one in U's top,
        jsr InCol               ; and a corridor between with its bend at a
        sta cx                  ; random row
        inx
        inx
        inx
        jsr InCol
        sta gend                ; xu
        ldx gn
        lda RoomY0+3,x
        sec
        sbc RoomY1,x
        sbc #1                  ; the free rows between
        jsr RandN
        sec
        adc RoomY1,x
        sta ty                  ; ym
        ldy RoomY1,x
        sty cy
        inc cy
        ldx cx
        lda gn
        jsr PutDoor
        ldx gn
        ldy RoomY0+3,x
        dey
        sty gw                  ; the row above U
        iny
        ldx gend
        lda gn
        clc
        adc #3
        jsr PutDoor
        lda cx
        sta tx
        jsr Walk                ; down to the bend
        lda gend
        sta tx
        lda gw
        sta ty
        jsr Walk                ; along it, then down to U's door
        jmp .dx

AcrossRoom .byte 0, 1, 3, 4
DownBit .byte 1, 2, 4

; Walk: corridor from cx, cy to tx, ty: along the row first, then the
; column. Both ends are corridor.
        SUBROUTINE
Walk
.h      jsr PutCorr
        lda cx
        cmp tx
        beq .v
        bcc .r
        dec cx
        bcs .h
.r      inc cx
        bcc .h
.v      lda cy
        cmp ty
        beq .x
        bcc .dn
        dec cy
        bcs .p
.dn     inc cy
.p      jsr PutCorr
        jmp .v
.x      rts

PutCorr ldx cx
        ldy cy
        lda #CORR
        jmp MapPut

; PutDoor: a door of room A at column X, row Y.
PutDoor asl
        asl
        asl
        asl
        ora #T_DOOR
        jmp MapPut

; ---------------------------------------------------------------- 4: things
        SUBROUTINE
Items   ldx GI
        bne .thing
        ldx TROOM               ; the stairs
        jsr Spot
        lda TROOM
        asl
        asl
        asl
        asl
        ora #T_STAIRS
        jsr MapPut
        ldx SROOM               ; the start
        jsr Spot
        stx PX
        sty PY
        inc GI
        clc
        rts
.thing  lda ThingRooms-1,x      ; a random room: of 8 for the potion, so
        jsr RandN               ; it is not always there
        cmp #6
        bcs .no
        tax
        stx gn
        jsr Spot
        lda gn                  ; never in the start's room
        cmp SROOM
        beq .no
        jsr MapGet
        and #$0F
        cmp #T_FLOOR
        bne .no
        lda gn
        asl
        asl
        asl
        asl
        ldx GI
        ora ThingTile-1,x
        ldx cx
        ldy cy
        jsr MapPut
.no     inc GI
        lda GI
        cmp #4
        bne .x
        inc GSTEP               ; the level is made (GEN_DONE)
.x      rts

ThingRooms .byte 6, 6, 8
ThingTile  .byte T_GOLD, T_GOLD, T_POTION

; Spot: a random tile inside room X: its column in cx and X, its row in
; cy and Y.
        SUBROUTINE
Spot    jsr InCol
        sta cx
        jsr InRow
        sta cy
        tay
        ldx cx
        rts

; InCol, InRow: a random column (row) inside room X, walls not included.
; X is kept.
InCol   lda RoomX1,x
        sec
        sbc RoomX0,x
        sbc #1
        jsr RandN
        sec
        adc RoomX0,x
        rts
InRow   lda RoomY1,x
        sec
        sbc RoomY0,x
        sbc #1
        jsr RandN
        sec
        adc RoomY0,x
        rts

; ---------------------------------------------------------------- random numbers
; Rnd: A = the next random byte, a 16-bit xorshift (7, 9, 8). X, Y kept.
Rnd     lda RNG+1
        lsr
        lda RNG
        ror
        eor RNG+1
        sta RNG+1
        ror
        eor RNG
        sta RNG
        eor RNG+1
        sta RNG+1
        rts

; RandN: A = n (1-255) in, a random number 0 to n-1 out: the random byte
; times n, the high byte. X kept, Y lost. Carry clear after.
        SUBROUTINE
RandN   sta gm
        jsr Rnd
        sta gr
        lda #0
        ldy #8
        lsr gm
.l      bcc .s
        clc
        adc gr
.s      ror
        ror gm
        dey
        bne .l
        clc
        rts
        SUBROUTINE              ; (the next file starts its own labels)
