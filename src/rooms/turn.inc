; Phosphor Deep: the turn after the player's, in a slice of its own (SL_TURN:
; FarSlice routine 0). tools/rules.py is its model, draw for draw: read that
; first.
;
; The player's move (deep.inc) starts a turn: MTURN 0, and ATTN the monster
; attacked, or $FF. Each unit is one step of it:
;   MTURN 0     the slow healing, and the player's attack, or what the
;               player has stepped onto
;   MTURN 1-6   monster MTURN-1
; then MTURN is $FF. A death ends the turn at once (RST 2).
;
; A monster is five bytes in the level's RAM, field f of monster n at
; column MON_COL+n of row f (MapGet and MapPut reach them): F_X, F_Y ($FF:
; no monster), F_KIND, F_HP, F_FLAGS (AWAKE, SHOWN). Its scratch is lbuf
; (no half line waits there while the turn runs: DeepWork sees to it), rt0-2,
; DX and DY.

mc      = lbuf+2                ; the monster's fields' column, MON_COL + n
mx      = lbuf+3                ; where it is
my      = lbuf+4
mk      = lbuf+5                ; its kind
mh      = lbuf+6                ; its HP
mf      = lbuf+7                ; its flags
nx      = lbuf+8                ; where it goes
ny      = lbuf+9
tdx     = lbuf+10               ; Try: the step
tdy     = lbuf+11

; TurnGo: routine X of this slice, for FarSlice (at FarGo's address).
        SUBROUTINE
TurnGo  lda TrnHi,x
        pha
        lda TrnLo,x
        pha
        rts

TrnLo   .byte <(TurnUnit-1)
TrnHi   .byte >(TurnUnit-1)

        SUBROUTINE
TurnUnit
        ldx MTURN
        bne .mon
        jsr LogTurn
        inc TURNS               ; every 8th turn, 1 HP back (16th: slow)
        ldx #OPT_HEAL
        lda #$80                ; (the right difficulty switch)
        jsr Hard
        lda #7
        bcc .hm
        lda #15
.hm     and TURNS
        bne .nh
        lda HP
        cmp HPMAX
        bcs .nh
        sed
        adc #1                  ; (carry clear)
        cld
        sta HP
        jsr TMarkStatus
.nh     ldx ATTN
        bmi .arr
        jsr PlayerHits
        jmp .next
.arr    jsr Arrive
        jmp .next
.mon    dex
        jsr MonTurn
        lda RST                 ; the player died: the turn is over
        cmp #2
        beq .x
.next   inc MTURN
        lda MTURN
        cmp #NMON+1
        bne .x
        lda #$FF
        sta MTURN
.x      rts

; MLoad: monster X's fields into mc, mx (and nx), my (and ny), mk, mh, mf.
        SUBROUTINE
MLoad   txa
        clc
        adc #MON_COL
        sta mc
        tax
        ldy #F_X
        jsr MapGet
        sta mx
        sta nx
        ldy #F_Y
        jsr MapGet
        sta my
        sta ny
        ldy #F_KIND
        jsr MapGet
        sta mk
        ldy #F_HP
        jsr MapGet
        sta mh
        ldy #F_FLAGS
        jsr MapGet
        sta mf
        rts

; MSave: nx, ny, mh, mf back to the monster's fields.
MSave   ldx mc
        lda nx
        ldy #F_X
        jsr MapPut
        lda ny
        ldy #F_Y
        jsr MapPut
        lda mh
        ldy #F_HP
        jsr MapPut
        lda mf
        ldy #F_FLAGS
        jmp MapPut

; ---------------------------------------------------------------- the player's attack
; PlayerHits: on monster X.
        SUBROUTINE
PlayerHits
        jsr MLoad
        ldx mk
        lda ATK
        sec
        sbc MonDef,x
        jsr Damage
        sta rt0
        lda mh
        sec
        sbc rt0
        beq .kill
        bcc .kill
        sta mh
        lda mf                  ; hit: it wakes
        ora #AWAKE
        sta mf
        jsr MSave
        lda #SND_HIT
        sta rt1
        lda #MSG_HIT
        jmp Say
.kill   jsr LogKill
        ldx mk                  ; killed: the most HP grows by the kind's
        lda MonGain,x           ; gain, and HP with it (99 at most)
        pha
        sed
        clc
        adc HPMAX
        bcc .m
        lda #$99
.m      sta HPMAX
        pla
        clc
        adc HP
        bcc .h
        lda #$99
.h      sta HP
        cld
        jsr TMarkStatus
        lda #$FF                ; and it is gone from the table and the screen
        ldx mc
        ldy #F_Y
        jsr MapPut
        ldx mx
        ldy my
        iny
        jsr TMarkCell
        lda #SND_KILL
        sta rt1
        lda #MSG_KILL
; Say: message A about monster kind mk, and sound rt1.
Say     ldy mk
        sty MNAME
        jsr TSetMsg
        ldx rt1
        jmp TSound

; Damage: A = attack less defence in; A + 0-2, at least 1, out.
Damage  sta rt0
        lda #3
        jsr TRandN
        adc rt0                 ; (TRandN leaves carry clear)
        bmi .one
        bne .x
.one    lda #1
.x      rts

; ---------------------------------------------------------------- the player's tile
; Arrive: what is on the player's tile: gold, a potion, a sword, armour or
; the prize (a shard also adds 1 to attack and defence) is taken (the tile becomes floor), and stairs say what they
; are for. A wait arrives too, on floor: nothing.
        SUBROUTINE
Arrive  ldx PX
        ldy PY
        jsr MapGet
        sta rt0
        and #$0F
        cmp #T_STAIRS
        bne .nst
        jmp .down
.nst    cmp #T_UP
        bcs .thing
        rts                     ; floor, a door, a corridor
.thing  bne .nup
        jmp .up
.nup    cmp #T_TREASURE
        beq .trs
        cmp #T_GOLD
        bne .ng
        sed                     ; 10 gold pieces, in BCD
        lda GOLD                ; (carry set: + 9 + 1)
        adc #$09
        sta GOLD
        lda GOLD+1
        adc #0
        sta GOLD+1
        cld
        lda #MSG_GOLD
        bne .take
.trs    lda WORLD               ; the prize: carried, its gold, and now
        ora #$80                ; the way is up
        sta WORLD
        ldx DUNGEON
        lda DunPrize,x
        sed
        clc
        adc GOLD+1
        sta GOLD+1
        cld
        lda #MSG_TREASURE
        cpx #DEEP
        beq .take
        ldx #ATK                ; a shard's light: attack and defence + 1
        jsr .grow               ; (SHARD_GAIN; 9 at most)
        ldx #DEF
        jsr .grow
        lda #MSG_SHARD
        bne .take
.grow   lda 0,x
        cmp #GEAR_MAX
        bcs .g9
        inc 0,x
.g9     rts
.ng     cmp #T_POTION
        bne .gear
        ldx #L_POTIONS
        jsr LogInc
        lda HPMAX
        sta HP
        lda #MSG_HEAL
        bne .take
.gear   ldx #ATK                ; a sword: attack + 1; armour: defence
        ldy #MSG_SWORD
        cmp #T_SWORD
        beq .more
        inx
        ldy #MSG_ARMOUR
.more   lda 0,x
        cmp #GEAR_MAX
        bcs .most
        inc 0,x
.most   tya
.take   jsr TSetMsg
        jsr TMarkStatus
        ldx #SND_GOLD
        jsr TSound
        lda rt0                 ; taken: the tile becomes floor
        and #$F0
        ora #T_FLOOR
        ldx PX
        ldy PY
        jmp MapPut
.down   lda #MSG_STAIRS
        jmp TSetMsg
.up     bit WORLD               ; the stairs up: not without the prize;
        bmi .have               ; with it, up, or out from level 1
        lda #MSG_BELOW
        ldx DUNGEON
        cpx #DEEP
        bne .say
        lda #MSG_BELOWP
        bne .say
.have
        lda #MSG_UPSTAIRS
        ldx DEPTH
        dex
        bne .say
        lda #MSG_OUT
.say    jmp TSetMsg
.x      rts

; ---------------------------------------------------------------- a monster's turn
; MonTurn: monster X.
        SUBROUTINE
MonTurn jsr MLoad
        lda my
        cmp #$FF
        bne .here
        rts                     ; none
.here   lda PX
        sec
        sbc mx
        sta DX
        lda PY
        sec
        sbc my
        sta DY
        lda mf
        and #AWAKE
        bne .awake
        ldx mx                  ; asleep: it wakes if the player can see it
        ldy my
        jsr Visible
        bcc .sh
        lda mf
        ora #AWAKE
        sta mf
.sh     jmp .show
.awake  lda DX                  ; next to the player?
        jsr Abs
        cmp #2
        bcs .far
        lda DY
        jsr Abs
        cmp #2
        bcs .far
        lda DX                  ; yes: it attacks, unless that is
        beq .hit                ; diagonally into or out of a doorway
        lda DY
        beq .hit
        ldx mx
        ldy my
        jsr MapGet
        and #$0F
        cmp #T_DOOR
        beq .show
        ldx PX
        ldy PY
        jsr MapGet
        and #$0F
        cmp #T_DOOR
        beq .show
.hit    jsr MonHits
        lda RST
        cmp #2
        bne .show
        rts
.far    lda DX                  ; no: a step towards the player
        jsr Sign
        sta DX
        lda DY
        jsr Sign
        sta DY
        beq .across             ; diagonally, if both
        lda DX
        beq .down
        sta tdx
        lda DY
        sta tdy
        jsr Try
        bcc .show
.across lda DX                  ; across
        beq .down
        sta tdx
        lda #0
        sta tdy
        jsr Try
        bcc .show
.down   lda DY                  ; up or down
        beq .show
        sta tdy
        lda #0
        sta tdx
        jsr Try
.show   ldx nx                  ; shown if the player can see it: redraw
        ldy ny                  ; where it was and is if it is or was
        jsr Visible
        lda #0
        rol
        asl                     ; SHOWN, or 0
        sta rt2
        lda mf
        and #SHOWN
        ora rt2
        beq .save
        ldx mx
        ldy my
        iny
        jsr TMarkCell
        ldx nx
        ldy ny
        iny
        jsr TMarkCell
.save   lda mf
        and #$FF-SHOWN
        ora rt2
        sta mf
        jmp MSave

; Try: the step tdx, tdy from mx, my. Carry clear: taken (nx, ny).
        SUBROUTINE
Try     lda mx
        clc
        adc tdx
        sta nx
        lda my
        clc
        adc tdy
        sta ny
        tay
        ldx nx
        jsr MapGet
        and #$0F
        sta rt2
        tax
        lda Walkable,x
        beq .no
        lda tdx                 ; diagonal: not into or out of a doorway
        beq .ok
        lda tdy
        beq .ok
        lda rt2
        cmp #T_DOOR
        beq .no
        ldx mx
        ldy my
        jsr MapGet
        and #$0F
        cmp #T_DOOR
        beq .no
.ok     lda nx                  ; nor onto another monster
        sta rp
        lda ny
        sta rp+1
        jsr TMonAt
        bcc .no
        clc
        rts
.no     lda mx
        sta nx
        lda my
        sta ny
        sec
        rts

; MonHits: monster kind mk attacks the player.
        SUBROUTINE
MonHits ldx #OPT_MON            ; hard: 1 more
        lda #$40                ; (the left difficulty switch)
        jsr Hard
        ldx mk
        lda MonAtk,x
        adc #0
        sec
        sbc DEF
        jsr Damage
        sta rt0
        sed
        lda HP
        sec
        sbc rt0
        cld
        beq .dead
        bcc .dead
        sta HP
        jsr LogLow
        jsr TMarkStatus
        lda #SND_HURT
        sta rt1
        lda #MSG_HURT
        jmp Say
.dead   lda #0                  ; dead: the tombstone, over the whole screen
        sta HP
        jsr LogLow
        jsr LogSide
        lda #2
        sta RST
        lda #DEAD_WAIT          ; and fire does nothing for a moment
        sta REPEAT
        lda #$FF
        sta MTURN
        sta DIRTY
        sta DIRTY+1
        sta DIRTY+2
        lda #$03
        sta DIRTY+3
        lda #SND_DIE
        sta rt1
        lda #MSG_DIE
        jmp Say

; ---------------------------------------------------------------- helpers
; Visible: carry set if the player can see column X, row Y: next to the
; player, or in the room the player is in.
        SUBROUTINE
Visible stx rt0
        sty rt1
        txa
        sec
        sbc PX
        clc
        adc #1
        cmp #3
        bcs .room
        tya
        sec
        sbc PY
        clc
        adc #1
        cmp #3
        bcc .x                  ; (carry clear: next to the player)
.room   ldx PX
        ldy PY
        jsr MapGet
        and #$70
        cmp #$70
        beq .no                 ; the player is in a corridor
        sta rt2
        ldx rt0
        ldy rt1
        jsr MapGet
        and #$70
        cmp rt2
        beq .yes
.no     clc
        rts
.x
.yes    sec
        rts

; Hard: carry set if the setting at X says hard (2), or says as the
; switch (0) and the difficulty switch, bit A of SWCHB, is at A.
Hard    ldy 0,x
        beq .sw
        cpy #2
        rts
.sw     and SWCHB
        cmp #1
        rts

; Abs: A = |A|. Sign: A = -1, 0 or 1.
Abs     bpl .p
        eor #$FF
        clc
        adc #1
.p      rts
Sign    beq .s
        bmi .m
        lda #1
.s      rts
.m      lda #$FF
        rts

; TMonAt: the monster at column rp, row rp+1: carry clear and X, or carry set.
        SUBROUTINE
TMonAt  ldx #NMON-1
.l      lda rp+1
        jsr MonRow
        bcs .x
        cmp rp
        beq .f
        dex
        bpl .l
        sec
.x      rts
.f      clc
        rts

; For the report (code_zp.inc, tools/report.py): the turns, what is killed,
; the fewest HP, and which side the killer stood on.
        SUBROUTINE
LogTurn ldx #L_TURNS+1
        jsr LogRd
        clc
        adc #1
        jsr LogWr
        cmp #0
        bne .x
        dex
        jmp LogInc
.x      rts

LogKill ldy mk
        ldx KillAt,y
        beq .guard
        jmp LogInc
.guard  ldx #L_STATE            ; a guardian
        jsr LogRd
        ora #2
        jmp LogWr

LogLow  ldx #L_LOW
        jsr LogRd
        cmp HP
        bcc .low
        lda HP
        jmp LogWr
.low    rts

LogSide lda #1                  ; three rows of three, less the hero's own place
        sec
        sbc DY                  ; (DX and DY are from the killer to the hero)
        sta rt0
        asl
        adc rt0
        sec
        adc #0
        sec
        sbc DX
        cmp #4
        bcc .s
        sbc #1
.s      ldx #L_AT
        jmp LogWr

; The game slice's MarkCell, MarkStatus, SetMsg and SoundStart, for this one.
        SUBROUTINE
TMarkCell
        tya
        asl
        cpx #12
        adc #0
TMarkHalf
        tay
        lsr
        lsr
        lsr
        tax
        tya
        and #7
        tay
        lda TBit,y
        ora DIRTY,x
        sta DIRTY,x
        rts
TMarkStatus
        lda #24
        jsr TMarkHalf
        lda #25
        jmp TMarkHalf
TSetMsg sta MSG
        lda #0
        jsr TMarkHalf
        lda #1
        jmp TMarkHalf
TSound  lda OPT_SOUND
        bne .x
        stx SNDI
        lda #1
        sta SNDT
        lda #0
        sta SNDOFF
.x      rts

TBit    .byte 1, 2, 4, 8, 16, 32, 64, 128
        SUBROUTINE

; TRandN: the level slice's RandN, the same routine (rand.inc).
        SUBROUTINE
TRandN  RANDN_BODY

        SUBROUTINE
        include "turn_data.inc"
