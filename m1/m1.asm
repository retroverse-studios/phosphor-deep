; ---------------------------------------------------------------------------
; M1: a flicker test for Phosphor Deep. 4K, NTSC.
;
; The game's screen, 96 by 80 dots (24 characters by 13 lines), drawn two
; ways. Fire switches between them.
;
; FLICKER, as the game is now (the lab kit's kernel): every row is two
; scanlines, both showing the even 8-dot strips on one frame and the odd
; strips on the next. Every dot is lit 30 times a second.
;
; SCANLINES: the top scanline of each row shows the even strips and the
; bottom one the odd strips, on every frame. Nothing flickers; each dot is
; one scanline tall instead of two. Between the two lines the sprites move
; 8 dots right with an ordinary HMOVE at the start of the odd line, and
; 8 dots back left with an HMOVE at the very end of it (cycle 73), which
; moves objects 8 dots further left than an ordinary one.
;
; Build: python3 m1/mkpic.py build/m1/pic.inc, then dasm (see the Makefile).
; ---------------------------------------------------------------------------

        processor 6502
        include "vcs.h"
        include "macro.h"

COL     = $CA                   ; the game's first-floor green

        SEG.U vars
        ORG $80
frame   ds 1
mode    ds 1                    ; 0 scanlines, 1 flicker
fire    ds 1                    ; last frame's fire button, for the edge

        SEG code
        ORG $F000
        include "pic.inc"       ; 8 pages: $F000-$F7FF

; One scanline of six strips, from cycle 0 (kit's HLINE timing, even frame,
; without the cursor). {1}-{6} are the column arrays, left to right.
        MAC STRIPS
        lda {1},y               ; 4
        sta GRP0                ; 7
        lda {2},y               ; 11
        sta GRP1                ; 14
        ldx {5},y               ; 18
        SLEEP 15                ; 33
        lda {3},y               ; 37
        sta GRP0                ; 40
        lda {4},y               ; 44
        sta GRP1                ; 47
        stx GRP0                ; 50
        lda {6},y               ; 54
        sta GRP1                ; 57
        ENDM

; ---------------------------------------------------------------- scanlines
        ALIGN 256
KernS   sta WSYNC
.lineA  STRIPS P0C0,P0C2,P0C4,P0C6,P0C8,P0C10   ; 57
        lda #$80                ; 59: right 8 at the start of the next line
        sta HMP0                ; 62
        sta HMP1                ; 65
        sta WSYNC
        sta HMOVE               ; 3: so every write lands 3 cycles later
        STRIPS P0C1,P0C3,P0C5,P0C7,P0C9,P0C11   ; 60
        lda #0                  ; 62
        sta HMP0                ; 65
        sta HMP1                ; 68
        dey                     ; 70
        sta HMOVE               ; 73: late, so 0 moves 8 left
        bpl .lineA              ; 76 = 0 of the next line
        jmp KernEnd

; ---------------------------------------------------------------- flicker
        ALIGN 256
KernF   lda frame
        lsr
        bcs .odd
.even   sta WSYNC
        STRIPS P1C0,P1C2,P1C4,P1C6,P1C8,P1C10
        sta WSYNC
        STRIPS P1C0,P1C2,P1C4,P1C6,P1C8,P1C10
        dey
        bpl .even
        jmp KernEnd
.odd    sta WSYNC
        SLEEP 3                 ; the sprites are 8 dots right
        STRIPS P1C1,P1C3,P1C5,P1C7,P1C9,P1C11
        sta WSYNC
        SLEEP 3
        STRIPS P1C1,P1C3,P1C5,P1C7,P1C9,P1C11
        dey
        bpl .odd
        jmp KernEnd

; ---------------------------------------------------------------- the frame
Start   CLEAN_START
        lda #6                  ; three copies of each sprite, 32 dots apart
        sta NUSIZ0
        sta NUSIZ1
        lda #COL
        sta COLUP0
        sta COLUP1

Frame   lda #2
        sta WSYNC
        sta VBLANK
        sta VSYNC
        sta WSYNC
        sta WSYNC
        sta WSYNC
        lda #0
        sta VSYNC
        lda #43
        sta TIM64T
        inc frame

        lda INPT4               ; fire, pressed = bit 7 clear
        eor #$FF
        and #$80
        tax
        eor fire
        and #$80
        beq .same
        txa
        beq .same               ; only on the press, not the release
        lda mode
        eor #1
        sta mode
.same   stx fire

        ldx #0                  ; where the sprites go: the even place, or in
        lda mode                ; flicker mode the odd place on odd frames
        beq .place
        lda frame
        and #1
        tax
.place  sta WSYNC
        lda PlaceP0,x           ; 4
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
        sta HMOVE
        SLEEP 30                ; no HMxx writes too soon after HMOVE
        sta HMCLR

.wait   lda INTIM
        bne .wait
        sta WSYNC
        sta VBLANK              ; A = 0: picture on
        ldy #15                 ; 16 blank lines above
.top    sta WSYNC
        dey
        bpl .top
        ldy #79
        lda mode
        bne .f
        jmp KernS
.f      jmp KernF

KernEnd lda #0
        sta GRP0
        sta GRP1
        sta HMCLR
        ldy #15                 ; 16 blank lines below
.bot    sta WSYNC
        dey
        bpl .bot
        lda #2
        sta VBLANK
        lda #35
        sta TIM64T
.os     lda INTIM
        bne .os
        jmp Frame

Return  rts

PlaceP0 .byte $40,$C0           ; the kit's fine shift: even, odd
PlaceP1 .byte $30,$B0

        ORG $FFFA
        .word Start, Start, Start
