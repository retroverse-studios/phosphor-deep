; A 4K ROM holding the kit's multiply, for tests/test_mul.py to call one
; routine at a time in the cycle-exact 6507 (tools/vcs.py).
        processor 6502
        include "vcs.h"

        seg.u vars
        org $80
mw      ds 2
mb      ds 1
r0      ds 1
r1      ds 1
r2      ds 1
t0      ds 1
pSL     ds 2
pSH     ds 2
pDL     ds 2
pDH     ds 2

        seg code
        org $F000
        include "squares.inc"   ; 2K, page-aligned, from tools/make_squares.py

; The pointers' high bytes never change: set them once.
Init    lda #>SqLo
        sta pSL+1
        lda #>SqHi
        sta pSH+1
        lda #>NgLo
        sta pDL+1
        lda #>NgHi
        sta pDH+1
        rts

        include "mul.inc"

Halt    jmp Halt                ; the test returns here

Reset   sei
        cld
        ldx #$FF
        txs
        jsr Init
.frame  lda #2                  ; a frame that does nothing, so the machine has a VSYNC
        sta VSYNC
        sta WSYNC
        sta WSYNC
        sta WSYNC
        lda #0
        sta VSYNC
        ldx #2                  ; 259 more lines: 2 x 128 + 3
.l      ldy #128
.l2     sta WSYNC
        dey
        bne .l2
        dex
        bne .l
        sta WSYNC
        sta WSYNC
        sta WSYNC
        jmp .frame

        org $FFFC
        .word Reset
        .word Reset
