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
; is how corridors appear. Seen tiles are remembered, but the things in a
; room (gold, potions, gear) are shown only while you are in it: elsewhere
; they show as floor. Rooms never touch, so stepping in or out of one is
; always from or to a corridor, and the room is redrawn (PENDLIGHT) then.
;
; A move, an attack or a wait starts a turn: the monsters' moves, a unit
; each, in the level slice (turn.inc), before anything more is drawn.
; Monsters are drawn over the level where the turn says the player sees
; them. The text lines are templates (tools/mkdata.py), expanded as drawn.

COMPOSE_TICKS   = 25              ; tests/monsters.py: 22.3 at worst
LIGHT_TICKS     = 14
TURN_TICKS      = 27
DEAD_WAIT       = 60            ; frames before fire starts a new game

FAR_GEN         = 0             ; FarCall's routine
TEXT_COMPOSE    = 0             ; the text slice's (FarSlice)

SND_BUMP        = 0
SND_GOLD        = 2
SND_DOWN        = 5
SND_HIT         = 10
SND_KILL        = 12
SND_HURT        = 15
SND_DIE         = 18
SND_UP          = 22
SND_WIN         = 27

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
        sta GOT
        lda #P_ATK
        sta ATK
        lda #P_DEF
        sta DEF
        lda #MSG_WELCOME
        sta MSG
; NewLevel: make a level and redraw everything. Also the descent.
; The frame it starts on is stirred into the random numbers, so the time
; the player takes changes the next level.
; Enter: go into level DEPTH: X the generator's first step (0 to make it,
; GEN_LOAD for one made before), Y its GI (for GEN_LOAD, 0 coming up the
; stairs, 1 coming down).
NewLevel
        lda RNG
        eor frame
        sta RNG
        ora RNG+1
        bne .seed
        inc RNG                 ; never all zero: it would stay zero
.seed   ldx #REC_SEED           ; the seed, in the level's record
        ldy #REC_ROW
        lda RNG
        jsr MapPut
        inx
        ldy #REC_ROW
        lda RNG+1
        jsr MapPut
        ldx #0
        ldy #0
Enter   stx GSTEP
        sty GI
        lda #0
        sta RST
        lda #$FF
        sta PROOM
        sta PENDLIGHT
        sta COMPOSED
        sta MTURN               ; (ATTN is GI while the level is made)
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
        ldx #0                  ; (TurnUnit)
        lda #SL_TURN
        jsr FarSlice
        jmp .units
.find   TIME_LEFT COMPOSE_TICKS
        bcc .out
        jsr TakeDirty
        bmi .out
        sta COMPOSED            ; composed in the text slice (text.inc)
        ldx #TEXT_COMPOSE
        lda #SL_TEXT
        jsr FarSlice
        jmp .units
.out    rts

; The ticks each kind of generator unit needs, by GSTEP: the longest
; tests/levels.py has seen, + 2 or more. A corridor is 10 tiles at most.
; The last is Reveal's, once the level is made (GSTEP = GEN_DONE).
GEN_LOAD = 6                    ; entering a level made before
GEN_STIR = 7                    ; and its monsters stirring
GEN_DONE = 8
GenTicks .byte 27, 30, 16, 32, 23, 35, 28, 24, 20

; ---------------------------------------------------------------- input
        SUBROUTINE
Input   lda btnNew
        and #$01                ; RESET: a new game
        beq .nr
        jmp DeepInit
.nr     lda RST                 ; dead or won: after a moment, fire starts
        cmp #2                  ; again
        bcc .live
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
        lda RST                 ; down, up or out: nothing more this frame
        cmp #1                  ; (the stick would clear REPEAT)
        bne .x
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
.nm     jmp Reveal              ; (what is here is taken in the turn)
Bump    ldx #SND_BUMP
        jmp SoundStart

; Fire: on the stairs down, go down: to a new level, or with the treasure
; to the one made before. On the stairs up with the treasure, climb: to the
; level above, as it was left, or out of the dungeon from level 1, which
; wins. Anywhere else (the stairs up too, without the treasure), wait a turn.
        SUBROUTINE
Fire    lda MTURN
        bpl .x                  ; a turn still going
        ldx PX
        ldy PY
        jsr MapGet
        and #$0F
        cmp #T_STAIRS
        beq .down
        cmp #T_UP
        bne .wait
        lda GOT
        bne .up
.wait   lda #$FF
        sta ATTN
        lda #0
        sta MTURN
.x      rts
.down   inc DEPTH               ; (1-9: BCD is binary)
        lda GOT
        bne .again
        jsr NewLevel
        lda #MSG_DOWN
        ldx #SND_DOWN
        bne .went
.again  ldx #GEN_LOAD           ; the treasure taken: every level below is
        ldy #1                  ; there already
        jsr Enter
        lda #MSG_DOWN
        ldx #SND_DOWN
        bne .went
.up     dec DEPTH
        beq .win
        ldx #GEN_LOAD
        ldy #0
        jsr Enter
        lda #MSG_CLIMB
        ldx #SND_UP
.went   sta MSG
        jsr SoundStart
        lda DEPTH               ; the jingle is a note lower for each level
        sta SNDOFF
        rts
.win    inc DEPTH               ; out: the win screen over the whole screen
        lda #3
        sta RST
        lda #DEAD_WAIT          ; and fire does nothing for a moment
        sta REPEAT
        lda #$FF
        sta DIRTY
        sta DIRTY+1
        sta DIRTY+2
        lda #$03
        sta DIRTY+3
        lda #MSG_WIN
        sta MSG
        ldx #SND_WIN
        jmp SoundStart

; ---------------------------------------------------------------- seeing
; Reveal: the tiles round the player are seen; stepping into or out of a
; room queues it to be lit (seen, and redrawn: its things come or go).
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
.room   ldx PX                  ; the room the player is in now
        ldy PY
        jsr MapGet
        and #$70
        cmp PROOM
        beq .x                  ; the same as before
        ldx PROOM
        sta PROOM
        cmp #$70
        bne .q                  ; into a room: that one
        txa                     ; out of one: that one
.q      lsr
        lsr
        lsr
        lsr
        tax
        stx PENDLIGHT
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

;              bump    gold          down the stairs     hit    kill       hurt       die               up the stairs       win
SndC    .byte  8, 0,   4, 4, 0,      12, 12, 12, 12, 0,  8, 0,  8, 4, 0,   6, 6, 0,   12, 12, 12, 0,    12, 12, 12, 12, 0,  4, 4, 4, 4, 4, 0
SndF    .byte  24, 0,  14, 11, 0,    9, 11, 14, 17, 0,   6, 0,  6, 20, 0,  12, 18, 0, 20, 24, 28, 0,    17, 14, 11, 9, 0,   17, 14, 11, 8, 11, 0
SndLen  .byte  3, 0,   4, 8, 0,      8, 8, 8, 16, 0,     3, 0,  3, 6, 0,   4, 4, 0,   12, 12, 30, 0,    8, 8, 8, 16, 0,     8, 8, 8, 16, 30, 0

; ---------------------------------------------------------------- data
        include "deep_data.inc"
