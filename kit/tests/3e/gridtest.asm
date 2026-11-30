; 3E grid test for the lab kit.
;
; Shows that B3/S23's 96 by 80 picture can be drawn from a 3E RAM bank.
; The kernel below is B3/S23's (games/04-b3s23-hires/src/main.asm: HLINE,
; FarGrid and the sprite placing in MainLoop), with the cursor and walls left
; out and two changes for 3E:
;   - the 1K grid is read at $F000 and written at $F400 (E7: the other way round);
;   - the RAM is switched in by writing its bank number to $3E, not by reading $FFE7.
;
; The picture is grid_picture.py's: a border, both diagonals and a chequerboard.
; Even frames draw columns 0, 2, 4...; odd frames 1, 3, 5..., 8 pixels to the
; right. So it flickers at 30 Hz, as B3/S23 does.
;
; Build:  python3 grid_picture.py && dasm gridtest.asm -I<dasm>/machines/atari2600 -f3 -ogridtest.bin

        processor 6502
        include "vcs.h"

SLICES  = 32                    ; 64K
ROWS    = 80
CELL    = $CA                   ; B3/S23's cell colour
BANK    = 0                     ; the RAM bank that holds the grid

hrR     = $F000                 ; 3E: the 1K is read here
hrW     = $F400                 ; and written here

; Three columns of 80 bytes to a page of 256, so an index never crosses a page.
COL0    = hrR
COL1    = hrR+81
COL2    = hrR+162
COL3    = hrR+256
COL4    = hrR+256+81
COL5    = hrR+256+162
COL6    = hrR+512
COL7    = hrR+512+81
COL8    = hrR+512+162
COL9    = hrR+768
COL10   = hrR+768+81
COL11   = hrR+768+162

        seg.u vars
        org $80
frame   ds 1
src     ds 2
dst     ds 2
n       ds 1

; HLINE from B3/S23, without the cursor. {1}-{6}: the six arrays, left to
; right. {7}: 0 on even frames, 1 on odd.
        MAC HLINE
        lda {1},y               ; 4
        sta GRP0                ; 7
        lda {2},y               ; 11
        sta GRP1                ; 14
        ldx {5},y               ; 18
        nop
        nop
        nop
        nop
        nop                     ; 28
        IF {7}
        nop
        nop
        nop
        nop                     ; 36
        ELSE
        nop
        bit frame               ; 33
        ENDIF
        lda {3},y               ; 37 / 40
        sta GRP0                ; 40 / 43
        lda {4},y               ; 44 / 47
        sta GRP1                ; 47 / 50
        stx GRP0                ; 50 / 53
        lda {6},y               ; 54 / 57
        sta GRP1                ; 57 / 60
        ENDM

; ---------------------------------------------------------------- empty switchable slices
        seg code
        org 0
        rorg $F000
        ds (SLICES - 1) * $800, $FF

; ---------------------------------------------------------------- the fixed slice
        org (SLICES - 1) * $800
        rorg $F800

Reset   sei
        cld
        ldx #$FF
        txs
        lda #0
.clr    sta 0,x
        dex
        bne .clr

        lda #BANK
        sta $3E                 ; the grid's RAM in the window. STA $3E / LDA #0 also marks the ROM as 3E
        lda #0
        sta n
.col    ldx n                   ; copy column n from ROM to its place in RAM
        lda PicLo,x
        sta src
        lda PicHi,x
        sta src+1
        lda DstLo,x
        sta dst
        lda DstHi,x
        sta dst+1
        ldy #ROWS-1
.byte   lda (src),y
        sta (dst),y
        dey
        bpl .byte
        inc n
        lda n
        cmp #12
        bne .col

        lda #6                  ; three copies, 32 pixels apart
        sta NUSIZ0
        sta NUSIZ1
        lda #CELL
        sta COLUP0
        sta COLUP1

Frame   lda #2
        sta VBLANK
        sta VSYNC
        sta WSYNC
        sta WSYNC
        sta WSYNC
        lda #0
        sta VSYNC
        lda #45
        sta TIM64T
        inc frame

        lda frame               ; both sprites to this frame's place, as B3/S23 does
        and #1
        tax
        sta WSYNC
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
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        sta HMCLR               ; long after the HMOVE

.vb     lda INTIM
        bne .vb
        sta WSYNC
        sta VBLANK              ; A is 0: picture on

        ldx #15                 ; 16 blank lines, the last below
.top    sta WSYNC
        dex
        bne .top

        ldy #ROWS-1
        lda frame
        lsr
        bcs .odd
HiA     sta WSYNC
        HLINE COL0,COL2,COL4,COL6,COL8,COL10,0
        sta WSYNC
        HLINE COL0,COL2,COL4,COL6,COL8,COL10,0
        dey
        bpl HiA
        bmi HiEnd
.odd
HiB     sta WSYNC
        HLINE COL1,COL3,COL5,COL7,COL9,COL11,1
        sta WSYNC
        HLINE COL1,COL3,COL5,COL7,COL9,COL11,1
        dey
        bpl HiB
HiEnd   sta WSYNC
        lda #0
        sta GRP0
        sta GRP1
        ldx #15
.bot    sta WSYNC
        dex
        bne .bot

        lda #2
        sta VBLANK
        lda #37
        sta TIM64T
.os     lda INTIM
        bne .os
        jmp Frame

Return  rts

PlaceP0 .byte $40,$C0
PlaceP1 .byte $30,$B0

DstLo   .byte <(hrW+0),   <(hrW+81),     <(hrW+162)
        .byte <(hrW+256), <(hrW+256+81), <(hrW+256+162)
        .byte <(hrW+512), <(hrW+512+81), <(hrW+512+162)
        .byte <(hrW+768), <(hrW+768+81), <(hrW+768+162)
DstHi   .byte >(hrW+0),   >(hrW+81),     >(hrW+162)
        .byte >(hrW+256), >(hrW+256+81), >(hrW+256+162)
        .byte >(hrW+512), >(hrW+512+81), >(hrW+512+162)
        .byte >(hrW+768), >(hrW+768+81), >(hrW+768+162)
PicLo   .byte <PicCol0,<PicCol1,<PicCol2,<PicCol3,<PicCol4,<PicCol5
        .byte <PicCol6,<PicCol7,<PicCol8,<PicCol9,<PicCol10,<PicCol11
PicHi   .byte >PicCol0,>PicCol1,>PicCol2,>PicCol3,>PicCol4,>PicCol5
        .byte >PicCol6,>PicCol7,>PicCol8,>PicCol9,>PicCol10,>PicCol11

        include "grid.inc"         ; from grid_picture.py, in build/

        ECHO "fixed slice bytes free:", [$FFFC - *]d
        org (SLICES - 1) * $800 + $7FC
        rorg $FFFC
        .word Reset
        .word Reset
