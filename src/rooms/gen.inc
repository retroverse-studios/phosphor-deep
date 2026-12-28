; Phosphor Deep: the dungeon generator, in the level slice. The game calls
; in through FarCall, in the fixed slice: X = 0 the generator's next unit.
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
;   4  GI 0: the stairs and the start; 1-5: gold, gold, a potion, a
;      sword, armour (each may not be there); 6-11: room GI-6's monster,
;      or none
;   5  the level's record (Keep), then GEN_DONE
;   6  (GEN_LOAD) a level made before, entered again (Load), then 7
;   7  (GEN_STIR) GI 0-5: monster GI wakes, or a wraith may rise in its
;      place (Stir: only ever with the treasure), then GEN_DONE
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
DOWNM   = lbuf+11               ; bit c: column c's rooms are joined top to bottom

ROCK    = T_ROCK | $70          ; a tile in no room
CORR    = T_CORR | $70

; FarGo: routine X of this slice, for FarCall.
        SUBROUTINE
FarGo   lda FarHi,x
        pha
        lda FarLo,x
        pha
        rts

FarLo   .byte <(GenUnit-1)
FarHi   .byte >(GenUnit-1)

; GenUnit: the next unit.
GenUnit ldx GSTEP
        lda GenHi,x
        pha
        lda GenLo,x
        pha
        rts

GenLo   .byte <(PlanRoom-1), <(ClearRow-1), <(RoomRow-1), <(Link-1), <(Items-1), <(Keep-1), <(Load-1), <(Stir-1)
GenHi   .byte >(PlanRoom-1), >(ClearRow-1), >(RoomRow-1), >(Link-1), >(Items-1), >(Keep-1), >(Load-1), >(Stir-1)

; ---------------------------------------------------------------- 0: the plan
        SUBROUTINE
PlanRoom
        ldx GI
        bne .room
        jsr LogFloor
        ldx #0
.room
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

; LogFloor: a new floor, for the report (code_zp.inc): the deepest now. The
; first of a dungeon starts its count of turns and its fewest HP.
        SUBROUTINE
LogFloor
        ldx #L_LIST
        jsr LogRd
        and #$F0
        ora DEPTH
        jsr LogWr
        ldx DEPTH
        dex
        bne .x
        ldx #L_STATE
        jsr LogRd
        and #$08                ; its guardian lives, and it is not in the list
        ora #$01
        jsr LogWr
        ldx #L_TURNS
        lda #0
        jsr LogWr
        inx
        jsr LogWr
        inx                     ; L_LOW
        lda HP
        jmp LogWr
.x      rts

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
        ldx TROOM               ; the stairs, or on the dungeon's last floor
        jsr Spot                ; its prize
        ldy DUNGEON
        lda DEPTH
        cmp DunLast,y
        lda #T_STAIRS
        bcc .st
        lda #T_TREASURE
.st     sta gtile
        lda TROOM
        asl
        asl
        asl
        asl
        ora gtile
        ldy cy
        jsr MapPut
        lda cx                  ; kept for the record (tx and ty are free
        sta tx                  ; once the corridors are drawn)
        lda cy
        sta ty
        ldx SROOM               ; the start
        jsr Spot
        stx PX
        sty PY
        inc GI
        clc
        rts
.thing  cpx #6
        bcs .mon
        lda ThingRooms-1,x      ; a random room: of 8 for the potion, 12
        jsr RandN               ; for gear, so they are not always there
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
        rts
.mon    txa                     ; room GI-6's monster: none in the start's
        sec                     ; room, else a chance by depth, of a kind
        sbc #6                  ; the depth allows
        sta gn
        adc #MON_COL-1          ; (carry set)
        sta gw                  ; its fields' column
        lda gn
        cmp SROOM
        beq .none
        cmp TROOM               ; the guard floor: the guardian, asleep on
        bne .rnd                ; the stairs or the prize (no random
        ldy DUNGEON             ; numbers for it)
        lda DunGFloor,y
        bne .gf
        lda DunLast,y           ; (0: the last floor)
.gf     cmp DEPTH
        bne .rnd
        lda DunGuard,y
        sta gh
        lda tx
        sta cx
        lda ty
        sta cy
        jmp .put
.rnd    lda #8
        jsr RandN
        jsr Row
        cmp MonChance,x
        bcs .none
        lda MonKinds,x
        jsr RandN               ; (X kept)
        adc MonFirst,x          ; (RandN leaves carry clear)
        sta gh
        ldx gn
        jsr Spot
.put    ldx gw
        lda cx
        ldy #F_X
        jsr MapPut
        lda cy
        ldy #F_Y
        jsr MapPut
        lda gh
        ldy #F_KIND
        jsr MapPut
        ldy gh
        lda MonHP,y
        ldy #F_HP
        jsr MapPut
        lda #0
        ldy #F_FLAGS
        jsr MapPut
        jmp .next
.none   lda #$FF                ; no monster: row $FF
        ldx gw
        ldy #F_Y
        jsr MapPut
.next   inc GI
        lda GI
        cmp #6+NMON
        bne .x
        inc GSTEP               ; then the record
.x      rts

; ---------------------------------------------------------------- 5, 6: the record
; Keep: the stairs up where the player starts; and the level's record, row
; REC_ROW of its bank: the rooms (as RoomX0 to RoomY1 lie in zero page), and
; where its stairs down and up are, so it can be entered again. (NewLevel
; put the seed there.)
        SUBROUTINE
Keep    lda SROOM
        asl
        asl
        asl
        asl
        ora #T_UP
        ldx PX
        ldy PY
        jsr MapPut
        ldx #23
.r      lda RoomX0,x
        ldy #REC_ROW
        jsr MapPut
        dex
        bpl .r
        ldx #REC_DOWN
        ldy #REC_ROW
        lda tx
        jsr MapPut
        inx
        ldy #REC_ROW
        lda ty
        jsr MapPut
        ldx #REC_UP
        ldy #REC_ROW
        lda PX
        jsr MapPut
        inx
        ldy #REC_ROW
        lda PY
        jsr MapPut
        lda #GEN_DONE
        sta GSTEP
        rts

; Load: a level entered again: its rooms back from the record, and the
; player on its stairs down (GI 0: coming up) or up (GI 1: coming down).
Load    ldx #23
.l      ldy #REC_ROW
        jsr MapGet
        sta RoomX0,x
        dex
        bpl .l
        ldx #REC_DOWN
        lda GI
        beq .at
        ldx #REC_UP
.at     ldy #REC_ROW
        jsr MapGet
        sta PX
        inx
        ldy #REC_ROW
        jsr MapGet
        sta PY
        lda #GEN_STIR           ; (a level is only entered again with the
        sta GSTEP               ; treasure: it stirs)
        lda #0
        sta GI
        rts

; Stir: place GI of a level entered again with the prize. A monster there
; wakes. An empty one, not the player's room, may get one of the dungeon's
; risen dead, awake (its chance in 8; in the Deep one less for each shard
; beyond SHARDS_NEEDED), at a random tile of its room unless another
; monster is on it. tools/rules.py (stir) is its model.
        SUBROUTINE
Stir    lda GI
        clc
        adc #MON_COL
        sta gw                  ; its fields' column
        tax
        ldy #F_Y
        jsr MapGet
        cmp #$FF
        beq .empty
        ldy #F_FLAGS            ; a monster: awake
        jsr MapGet
        ora #AWAKE
        ldy #F_FLAGS
        jsr MapPut
        jmp .next
.empty  ldx PX                  ; the player's room: none
        ldy PY
        jsr MapGet
        lsr
        lsr
        lsr
        lsr
        and #7
        cmp GI
        beq .next
        ldy DUNGEON             ; the chance
        lda DunRChance,y
        cpy #DEEP
        bne .c
        sta gh                  ; the Deep: less the shards beyond the
        lda WORLD               ; needed
        and #$3F
        ldx #256-SHARDS_NEEDED
.b      lsr
        bcc .z
        inx
.z      bne .b                  ; (A: the bits left)
        txa
        bmi .n                  ; none beyond
        eor #$FF                ; - extra
        sec
        adc gh
        jmp .c
.n      lda gh
.c      sta gh
        lda #8
        jsr RandN
        cmp gh
        bcs .next
        ldx GI
        jsr Spot
        lda cx                  ; another monster there: none
        sta rp
        lda cy
        sta rp+1
        ldx #NMON-1
.at     lda rp+1
        jsr MonRow
        bcs .free
        cmp rp
        beq .next
        dex
        bpl .at
.free   ldx gw
        lda cx
        ldy #F_X
        jsr MapPut
        lda cy
        ldy #F_Y
        jsr MapPut
        ldy DUNGEON
        lda DunRisen,y
        sta gh
        ldy #F_KIND
        jsr MapPut
        ldy gh
        lda MonHP,y
        ldy #F_HP
        jsr MapPut
        lda #AWAKE
        ldy #F_FLAGS
        jsr MapPut
.next   inc GI
        lda GI
        cmp #NMON
        bne .x
        lda #GEN_DONE
        sta GSTEP
.x      rts

; Row: X = the row of the monster tables for floor DEPTH of DUNGEON: the
; floor plus the dungeon's DunRow, ROW_MAX at most. A kept.
Row     pha
        ldy DUNGEON
        lda DEPTH
        clc
        adc DunRow,y
        cmp #ROW_MAX+1
        bcc .r
        lda #ROW_MAX
.r      tax
        pla
        rts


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
; RandN: A = n (1-255) in, a random number 0 to n-1 out (rand.inc). The
; turn's slice has the same routine (TRandN).
        SUBROUTINE
RandN   RANDN_BODY

        SUBROUTINE              ; (the next file starts its own labels)
        include "gen_data.inc"
