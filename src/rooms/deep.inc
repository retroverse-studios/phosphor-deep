; Phosphor Deep: the game, as one room of the lab kit.
;
; The screen is 13 lines of 24 characters: line 0 the message, lines 1-11
; the level (row = line - 1), line 12 the status. Nothing is drawn straight
; away: a change marks the half line (12 characters) it is in as dirty, and
; the work loop redraws dirty half lines while the frame has time, a unit at
; a time. Composing a half line (tiles to characters) and drawing it are
; separate units, so each fits a spell.
;
; Fog is Rogue's: a room is shown whole when you step into it (its tiles
; get the seen bit), and the 8 tiles round you are seen as you walk, which
; is how corridors appear.
;
; A move, an attack or a wait starts a turn: the monsters' moves, a unit
; each, in the level slice (turn.inc), before anything more is drawn.
; Monsters are drawn over the level where the turn says the player sees
; them. The text lines are templates (tools/mkdata.py), expanded as drawn.

COMPOSE_TICKS   = 18
LIGHT_TICKS     = 14
TURN_TICKS      = 27
DEAD_WAIT       = 60            ; frames before fire starts a new game

FAR_GEN         = 0             ; FarCall's routines
FAR_TURN        = 1

SND_BUMP        = 0
SND_GOLD        = 2
SND_DOWN        = 5
SND_HIT         = 10
SND_KILL        = 12
SND_HURT        = 15
SND_DIE         = 18

; ---------------------------------------------------------------- start
        SUBROUTINE
DeepInit
        lda #1
        sta DEPTH
        lda #$12
        sta HP
        sta HPMAX
        lda #0
        sta GOLD
        sta GOLD+1
        sta SNDT
        sta AUDV0
        sta PAUSED
        sta TURNS
        sta MNAME
        lda #MSG_WELCOME
        sta MSG
; NewLevel: make a level and redraw everything. Also the descent.
; The frame it starts on is stirred into the random numbers, so the time
; the player takes changes the next level.
NewLevel
        lda RNG
        eor frame
        sta RNG
        ora RNG+1
        bne .seed
        inc RNG                 ; never all zero: it would stay zero
.seed   lda RNG
        sta LSEED
        lda RNG+1
        sta LSEED+1
        lda #0
        sta GSTEP
        sta GI
        sta RST
        sta LIT
        lda #$FF
        sta PENDLIGHT
        sta COMPOSED
        sta MTURN
        sta ATTN
        sta DIRTY
        sta DIRTY+1
        sta DIRTY+2
        lda #$03                ; half lines 24 and 25: the status line
        sta DIRTY+3
        ldx DEPTH
        lda DepthCol,x          ; the phosphor changes as you go down,
        ldy OPT_PHOS            ; unless the options fix its colour
        beq .col
        lda FixedCol,y
.col    sta COLUP0
        sta COLUP1
        rts

; Index: depth 0-9. Green, then amber, then red.
DepthCol .byte $CA,$CA,$CA,$C8,$2A,$2A,$28,$46,$44,$42
; Index: OPT_PHOS 1-3, green, amber, white.
FixedCol = * - 1
        .byte $CA,$2A,$0E

; ---------------------------------------------------------------- the frame's work
; A = 0 in the first spell (input is fresh), 1 in the second.
        SUBROUTINE
DeepWork
        sta rt1
        lda RST
        bne .play
.make   ldx GSTEP             ; making the level, a unit at a time
        lda INTIM
        bpl .t
        lda #0
.t      cmp GenTicks,x
        bcs .go
        rts
.go     cpx #GEN_DONE
        beq .made
        ldx #FAR_GEN
        jsr FarCall
        jmp .make
.made   lda #1                  ; made: show the start, and play
        sta RST
        lda #$FF                ; the generator used lbuf: compose afresh
        sta COMPOSED
        jsr Reveal
        jmp .units
.play   lda rt1
        bne .units
        jsr Pause
        bcs .units              ; paused: no sound, no input, only drawing
        jsr SoundTick
        jsr Input
        lda RST                 ; down the stairs: nothing to draw until
        beq .out                ; the new level is made
.units  lda PENDLIGHT           ; lighting a room comes first, a row a unit
        bmi .draw
        TIME_LEFT LIGHT_TICKS
        bcc .out
        jsr LightRow
        jmp .units
.draw   lda COMPOSED            ; a composed half line waiting to be drawn
        bmi .turn
        TIME_LEFT TEXT_TICKS+2
        bcc .out
        jsr DrawComposed
        jmp .units
.turn   lda MTURN               ; the monsters' turn, before drawing more
        bmi .find               ; (it uses lbuf)
        TIME_LEFT TURN_TICKS
        bcc .out
        ldx #FAR_TURN
        jsr FarCall
        jmp .units
.find   TIME_LEFT COMPOSE_TICKS
        bcc .out
        jsr TakeDirty
        bmi .out
        jsr Compose
        jmp .units
.out    rts

; The ticks each kind of generator unit needs, by GSTEP: the longest
; tests/levels.py has seen, + 2 or more. A corridor is 10 tiles at most.
; The last is Reveal's, once the level is made (GSTEP = GEN_DONE).
GEN_DONE = 5
GenTicks .byte 27, 30, 16, 32, 23, 20

; ---------------------------------------------------------------- input
        SUBROUTINE
Input   lda btnNew
        and #$01                ; RESET: a new game
        beq .nr
        jmp DeepInit
.nr     lda RST                 ; dead: after a moment, fire starts again
        cmp #2
        bne .live
        lda REPEAT
        beq .df
        dec REPEAT
        rts
.df     lda btnNew
        bpl .x
        jmp DeepInit
.live   lda btnNew
        bpl .nf                 ; fire
        jsr Fire
.nf     lda joy
        and #$F0
        bne .held
        sta REPEAT
        rts
.held   lda joyNew
        and #$F0
        beq .rep
        ldx OPT_WALK            ; first step at once, then repeat after a wait
        lda WalkFirst,x
        sta REPEAT
        jmp Step
.rep    dec REPEAT
        bne .x
        ldx OPT_WALK            ; and every few frames after that
        lda WalkNext,x
        sta REPEAT
        jmp Step
.x      rts

; A held stick, by OPT_WALK (normal, fast, slow): frames to the first
; repeat, and between repeats.
WalkFirst .byte 14, 10, 20
WalkNext  .byte 6, 3, 10

; Pause: the colour switch at B/W pauses the game. Carry set while paused.
; The message line says so; going back to colour clears it.
        SUBROUTINE
Pause   lda SWCHB
        and #$08                ; 0: B/W
        bne .go
        lda PAUSED
        bne .still
        lda #1
        sta PAUSED
        lda #0                  ; stop any note
        sta SNDT
        sta AUDV0
        lda #MSG_PAUSED
        jsr SetMsg
.still  sec
        rts
.go     lda PAUSED
        beq .run
        lda #0
        sta PAUSED
        lda #MSG_NONE
        jsr SetMsg
.run    clc
        rts

; Step: one move in the direction held (diagonals too, as in Rogue), or an
; attack on the monster there. Not while a turn is still going: then the
; stick tries again next frame.
        SUBROUTINE
Step    lda MTURN
        bmi .go
        lda #1
        sta REPEAT
        rts
.go     lda #0
        sta DX
        sta DY
        lda joy
        asl                     ; right
        bcc .nr
        inc DX
.nr     asl                     ; left
        bcc .nl
        dec DX
.nl     asl                     ; down
        bcc .nd
        inc DY
.nd     asl                     ; up
        bcc .nu
        dec DY
.nu     lda PX
        clc
        adc DX
        cmp #LEVEL_W            ; off the map (-1 is $FF)
        bcs Bump
        sta rt0
        lda PY
        clc
        adc DY
        cmp #LEVEL_H
        bcs Bump
        sta rt1
        tay
        ldx rt0
        jsr MapGet
        and #$0F
        tax
        lda Passable,x
        beq Bump
        lda DX                  ; no diagonal step into or out of a doorway
        beq .ok
        lda DY
        beq .ok
        cpx #T_DOOR
        beq Bump
        ldx PX
        ldy PY
        jsr MapGet
        and #$0F
        cmp #T_DOOR
        beq Bump
.ok     lda rt0                 ; a monster there: attack it
        sta rp
        lda rt1
        sta rp+1
        jsr MonAt
        bcs .move
        stx ATTN
        lda #0
        sta MTURN
        rts
.move   lda #$FF                ; a move, then the monsters' turn
        sta ATTN
        lda #0
        sta MTURN
        jsr MarkPlayer          ; redraw where the player was
        lda rt0
        sta PX
        lda rt1
        sta PY
        jsr MarkPlayer          ; and where the player is
        lda MSG                 ; a move clears the last message
        cmp #MSG_NONE
        beq .nm
        lda #MSG_NONE
        jsr SetMsg
.nm     jsr Arrive
        jmp Reveal
Bump    ldx #SND_BUMP
        jmp SoundStart

; Arrive: whatever is on the new tile.
        SUBROUTINE
Arrive  ldx PX
        ldy PY
        jsr MapGet
        sta rt0
        and #$0F
        cmp #T_GOLD
        bne .ng
        sed                     ; 10 gold pieces, in BCD
        lda GOLD
        clc
        adc #$10
        sta GOLD
        lda GOLD+1
        adc #0
        sta GOLD+1
        cld
        lda #MSG_GOLD
        bne .take
.ng     cmp #T_POTION
        bne .np
        lda HPMAX
        sta HP
        lda #MSG_HEAL
.take   jsr SetMsg
        jsr MarkStatus
        ldx #SND_GOLD
        jsr SoundStart
        lda rt0                 ; picked up: the tile becomes floor
        and #$F0
        ora #T_FLOOR
        ldx PX
        ldy PY
        jmp MapPut
.np     cmp #T_STAIRS
        bne .x
        lda #MSG_STAIRS
        jmp SetMsg
.x      rts

; Fire: on the stairs, go down to a new level (the depth stops at 9);
; anywhere else, wait a turn.
        SUBROUTINE
Fire    lda MTURN
        bpl .x                  ; a turn still going
        ldx PX
        ldy PY
        jsr MapGet
        and #$0F
        cmp #T_STAIRS
        beq .down
        lda #$FF
        sta ATTN
        lda #0
        sta MTURN
        rts
.down
        sed
        lda DEPTH
        clc
        adc #1
        cld
        cmp #$10
        bcc .ok
        lda #9
.ok     sta DEPTH
        jsr NewLevel
        lda #MSG_DOWN
        sta MSG
        ldx #SND_DOWN
        jsr SoundStart
        lda DEPTH               ; the jingle is a note lower for each level
        sta SNDOFF
.x      rts

; ---------------------------------------------------------------- seeing
; Reveal: the tiles round the player are seen; a room not yet lit is queued.
        SUBROUTINE
Reveal  ldx PX                  ; first column: PX-1, or 0
        beq .c0
        dex
.c0     stx rt0
        lda PX                  ; last column: PX+1, or 23
        cmp #LEVEL_W-1
        bcs .c1
        adc #1
.c1     sec
        sbc rt0
        clc
        adc #1
        sta rt1                 ; how many columns
        ldy PY                  ; first row: PY-1, or 0
        beq .r0
        dey
.r0     sty rt2
.row    ldy rt2
        ldx rt0
        lda rt1
        jsr SeenRun
        ldy rt2
        iny
        ldx rt0
        jsr MarkCell
        lda rt0
        clc
        adc rt1
        tax
        dex
        ldy rt2
        iny
        jsr MarkCell
        inc rt2
        lda rt2
        cmp #LEVEL_H
        beq .room
        sec
        sbc PY
        cmp #2
        bne .row
.room   ldx PX                  ; the room the player is in, if any
        ldy PY
        jsr MapGet
        lsr
        lsr
        lsr
        lsr
        and #7
        cmp #7
        beq .x
        tax
        lda BitTab,x
        and LIT
        bne .x
        stx PENDLIGHT
        lda BitTab,x
        ora LIT
        sta LIT
        lda RoomY0,x
        sta LROW
.x      rts

; LightRow: one row of the room PENDLIGHT becomes seen.
        SUBROUTINE
LightRow
        ldx PENDLIGHT
        lda RoomX1,x
        sec
        sbc RoomX0,x
        clc
        adc #1
        pha
        lda RoomX0,x
        tax
        ldy LROW
        pla
        jsr SeenRun
        ldx PENDLIGHT
        lda RoomX0,x
        tax
        ldy LROW
        iny
        jsr MarkCell
        ldx PENDLIGHT
        lda RoomX1,x
        tax
        ldy LROW
        iny
        jsr MarkCell
        ldx PENDLIGHT
        lda LROW
        inc LROW
        cmp RoomY1,x
        bne .x
        lda #$FF
        sta PENDLIGHT
.x      rts

; ---------------------------------------------------------------- dirty half lines
MarkPlayer
        ldx PX
        ldy PY
        iny
; MarkCell: X = column, Y = screen line.
MarkCell
        tya
        asl
        cpx #12                 ; carry: the right half
        adc #0
; MarkHalf: A = half line 0-25.
MarkHalf
        tay
        lsr
        lsr
        lsr
        tax
        tya
        and #7
        tay
        lda BitTab,y
        ora DIRTY,x
        sta DIRTY,x
        rts

MarkStatus
        lda #24
        jsr MarkHalf
        lda #25
        jmp MarkHalf

; SetMsg: A = message number, shown on line 0.
SetMsg  sta MSG
        lda #0
        jsr MarkHalf
        lda #1
        jmp MarkHalf

; TakeDirty: A = the first dirty half line, now marked clean, or $FF.
        SUBROUTINE
TakeDirty
        ldx #0
.b      lda DIRTY,x
        bne .f
        inx
        cpx #4
        bne .b
        lda #$FF
        rts
.f      ldy #0
.s      lsr
        bcs .g
        iny
        bne .s
.g      lda BitTab,y
        eor #$FF
        and DIRTY,x
        sta DIRTY,x
        txa
        asl
        asl
        asl
        sta rt0
        tya
        ora rt0
        rts

; Compose: half line A into lbuf as 12 characters.
        SUBROUTINE
Compose sta COMPOSED
        lsr
        sta rt1                 ; the line
        lda #0
        bcc .h
        lda #12
.h      sta rt0                 ; its first column
        ldx rt1
        beq .msg
        cpx #12
        beq .stat
        dex                     ; a level line: row = line - 1
        stx rt2
        lda RST
        cmp #2
        bne .level
        lda TombLo,x            ; dead: the tombstone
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
        lda Glyph,x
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
        sta rt1                 ; where in lbuf
        txa
        clc
        adc #MON_COL
        tax
        ldy #F_FLAGS
        jsr MapGet
        and #SHOWN
        beq .ns
        ldy #F_KIND
        jsr MapGet
        tay
        lda MonGlyph,y
        ldy rt1
        sta lbuf,y
.ns     txa
        sec
        sbc #MON_COL
        tax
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

StatSrc  .byte HP, HP, HPMAX, HPMAX, GOLD+1, GOLD+1, GOLD, GOLD, DEPTH
StatHigh .byte 1, 0, 1, 0, 1, 0, 1, 0, 0

; MonAt: the monster at column rp, row rp+1: carry clear and X, or carry set.
        SUBROUTINE
MonAt   ldx #NMON-1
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

; DrawComposed: draw lbuf at its half line.
        SUBROUTINE
DrawComposed
        lda COMPOSED
        lsr
        tax
        lda #0
        bcc .l
        lda #12
.l      sta tcol
        lda LineRow,x
        sta trow
        lda #<lbuf
        sta tptr
        lda #0
        sta tptr+1
        lda #12
        sta tlen
        jsr DrawStr
        lda #$FF
        sta COMPOSED
        rts

LineRow .byte 0, 6, 12, 18, 24, 30, 36, 42, 48, 54, 60, 66, 72
BitTab  .byte 1, 2, 4, 8, 16, 32, 64, 128

; ---------------------------------------------------------------- sound
; A note: AUDC, AUDF (plus SNDOFF), frames. A length of 0 ends the sound.
        SUBROUTINE
SoundStart
        lda OPT_SOUND           ; sound off: no note starts
        bne .x
        stx SNDI
        lda #1
        sta SNDT
        lda #0
        sta SNDOFF
        rts

SoundTick
        lda SNDT
        beq .x
        dec SNDT
        bne .x
        ldx SNDI
        lda SndLen,x
        beq .stop
        sta SNDT
        lda SndC,x
        sta AUDC0
        lda SndF,x
        clc
        adc SNDOFF
        sta AUDF0
        lda #6
        sta AUDV0
        inc SNDI
.x      rts
.stop   lda #0
        sta AUDV0
        rts

;              bump    gold          down the stairs     hit    kill       hurt       die
SndC    .byte  8, 0,   4, 4, 0,      12, 12, 12, 12, 0,  8, 0,  8, 4, 0,   6, 6, 0,   12, 12, 12, 0
SndF    .byte  24, 0,  14, 11, 0,    9, 11, 14, 17, 0,   6, 0,  6, 20, 0,  12, 18, 0, 20, 24, 28, 0
SndLen  .byte  3, 0,   4, 8, 0,      8, 8, 8, 16, 0,     3, 0,  3, 6, 0,   4, 4, 0,   12, 12, 30, 0

; ---------------------------------------------------------------- data
        include "deep_data.inc"
