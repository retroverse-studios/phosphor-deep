; ---------------------------------------------------------------------------
; M0 kernel proof: 12-column x 16-row glyph screen
; Atari 2600, 8K F8 cartridge + SuperChip (128 bytes extra RAM), NTSC.
;
; Screen: row 0 = message, rows 1-13 = map, rows 14-15 = status.
; Each text row = 2 blank "gap" lines (set up the next row) + 10 drawn lines
; (5 glyph rows, each shown on 2 scanlines). 16 x 12 = 192 lines.
;
; Drawing: the two player sprites, 3 copies each, 8 pixels apart, give 48
; pixels across = 6 bytes = 12 glyphs of 4 pixels. Each byte is a pre-drawn
; pair of glyphs, found through 6 pointers (the classic 6-digit score loop).
;
; Banks: bank 1 holds the map glyph pairs and the game code; bank 0 holds the
; status glyph pairs and the messages. The kernel is identical in both banks,
; at the same address, so switching bank between rows switches the glyph set.
;
; Build tables first: python3 ../tools/mkfont.py .
; ---------------------------------------------------------------------------

    processor 6502
    include "vcs.h"
    include "macro.h"

; ---- constants ------------------------------------------------------------
NROWS       = 15            ; buffered rows (13 map + 2 status)
SCR_W       = $F000         ; SuperChip write port
SCR_R       = $F080         ; SuperChip read port
HI_TAB      = $F100         ; code -> charset page (same in both banks)
CHARSET     = $F200         ; 5 pages of glyph pairs (differs per bank)
MESSAGES    = $F800         ; bank 0
BANK0       = $FFF8
BANK1       = $FFF9
SPRITE_X    = 55            ; block left edge at x 58: middle of the working range 55-61

; ---- zero page ------------------------------------------------------------
    SEG.U vars
    ORG $80
ptr         ds 12           ; p0..p5, 2 bytes each
tmp         ds 1
row         ds 1            ; glyph row counter 4..0
ofs         ds 1            ; next buffered row to draw
colors      ds 2            ; 0 = map colour, 1 = status colour
msgcol      ds 1            ; message row colour
frame       ds 1
msgid       ds 1
rtmp        ds 2

p0 = ptr
p1 = ptr+2
p2 = ptr+4
p3 = ptr+6
p4 = ptr+8
p5 = ptr+10

; ---------------------------------------------------------------------------
; The kernel. Expanded once per bank at $F700; must assemble to the same bytes.
; Cycle counts in the comments are the cycle within the scanline (0-75).
; ---------------------------------------------------------------------------
    MAC KERNEL
; Entry from the frame code, early in gap line 1 of row 0 (message row).
    lda BANK0               ; messages live in bank 0
    sta WSYNC               ; -> gap line 2 of row 0
    ldx #12                 ; 2
.d0 dex
    bne .d0                 ; 61
    nop                     ; 63
    nop                     ; 65
    jmp .draw               ; 68

; End of the picture (reached from work A after the last row).
.done
    lda BANK1               ; back to the game bank
    jmp Overscan

; Gap line 1 (work A). Arrives at cycle 70 of the last drawn line.
.next
    lda #0                  ; 72
    sta GRP0                ; 75
    sta GRP1                ; 2
    sta GRP0                ; 5   both sprites now blank
    ldx ofs                 ; 8
    cpx #NROWS              ; 10
    beq .done               ; 12
    ldy .rowbank,x          ; 16
    lda BANK0,y             ; 20  pick bank = pick glyph set
    ldy .rowcol,x           ; 24
    lda.w colors,y          ; 28
    sta COLUP0              ; 31
    sta COLUP1              ; 34
    ldy SCR_R+0*NROWS,x     ; 38
    sty p0                  ; 41
    lda HI_TAB,y            ; 45
    sta p0+1                ; 48
    ldy SCR_R+1*NROWS,x     ; 52
    sty p1                  ; 55
    lda HI_TAB,y            ; 59
    sta p1+1                ; 62
    sta WSYNC               ; 65
; Gap line 2 (work B), must end exactly at cycle 68.
    ldy SCR_R+2*NROWS,x     ; 4
    sty p2                  ; 7
    lda HI_TAB,y            ; 11
    sta p2+1                ; 14
    ldy SCR_R+3*NROWS,x     ; 18
    sty p3                  ; 21
    lda HI_TAB,y            ; 25
    sta p3+1                ; 28
    ldy SCR_R+4*NROWS,x     ; 32
    sty p4                  ; 35
    lda HI_TAB,y            ; 39
    sta p4+1                ; 42
    ldy SCR_R+5*NROWS,x     ; 46
    sty p5                  ; 49
    lda HI_TAB,y            ; 53
    sta p5+1                ; 56
    inc ofs                 ; 61
    lda #4                  ; 63
    sta row                 ; 66
    nop                     ; 68

; Draw loop: 2 scanlines per glyph row, 152 cycles per pass, no WSYNC.
; The 4 stores at 45/48/51/54 land while the beam is inside the block.
.draw                       ; 68 of the line before
    ldy row                 ; 71
    lda (p0),y              ; 0
    sta GRP0                ; 3
    lda (p1),y              ; 8
    sta GRP1                ; 11
    lda (p2),y              ; 16
    sta GRP0                ; 19
    lda (p5),y              ; 24
    sta tmp                 ; 27
    lda (p4),y              ; 32
    tax                     ; 34
    lda (p3),y              ; 39
    ldy tmp                 ; 42
    sta GRP1                ; 45
    stx GRP0                ; 48
    sty GRP1                ; 51
    sta GRP0                ; 54
    nop                     ; 56
    nop                     ; 58
    nop                     ; 60
    nop                     ; 62
    nop                     ; 64
    nop                     ; 66
    nop                     ; 68
; second scanline of the same glyph row
    ldy row                 ; 71
    lda (p0),y              ; 0
    sta GRP0                ; 3
    lda (p1),y              ; 8
    sta GRP1                ; 11
    lda (p2),y              ; 16
    sta GRP0                ; 19
    lda (p5),y              ; 24
    sta tmp                 ; 27
    lda (p4),y              ; 32
    tax                     ; 34
    lda (p3),y              ; 39
    ldy tmp                 ; 42
    sta GRP1                ; 45
    stx GRP0                ; 48
    sty GRP1                ; 51
    sta GRP0                ; 54
    nop                     ; 56
    nop                     ; 58
    nop                     ; 60
    dec row                 ; 65
    bpl .draw               ; 68 taken, 67 not
    IF >.draw != >*
      ERR                   ; the branch must not cross a page
    ENDIF
    jmp .next               ; 70

; Per buffered row: which bank (0 = $FFF8, 1 = $FFF9) and which colour slot.
.rowbank
    .byte 1,1,1,1,1,1,1,1,1,1,1,1,1, 0,0
.rowcol
    .byte 0,0,0,0,0,0,0,0,0,0,0,0,0, 1,1
    ENDM

; Bank start-up stub, identical in both banks at $FFE0.
    MAC STARTSTUB
    sta $1FF9               ; switch to bank 1 (also the F8 signature)
    jmp Init
    ENDM

; ===========================================================================
; BANK 0: status glyphs, messages
; ===========================================================================
    SEG bank0
    ORG $0000
    RORG $F000
    ds 256, 0               ; SuperChip RAM window (must be identical halves)
    ; $F100
    include "hitable.inc"
    ; $F200
    include "charset_status.inc"
    ORG $0700
    RORG $F700
    KERNEL
    ORG $0800
    RORG $F800
Messages
    include "messages.inc"

    ORG $0FE0
    RORG $FFE0
    STARTSTUB
    ORG $0FFA
    RORG $FFFA
    .word $FFE0, $FFE0, $FFE0

; ===========================================================================
; BANK 1: map glyphs, game code
; ===========================================================================
    SEG bank1
    ORG $1000
    RORG $F000
    ds 256, 0
    include "hitable.inc"
    include "charset_map.inc"
    ORG $1700
    RORG $F700
KernelStart
    KERNEL

    ORG $1800
    RORG $F800
PairCode
    include "paircode.inc"
TestScreen
    include "testscreen.inc"

Init
    CLEAN_START
    ; clear SuperChip RAM
    lda #0
    ldx #127
.clr sta SCR_W,x
    dex
    bpl .clr

    ; sprites: 3 close copies each, delayed graphics, P1 8 pixels right of P0
    lda #3
    sta NUSIZ0
    sta NUSIZ1
    lda #1
    sta VDELP0
    sta VDELP1
    lda #SPRITE_X
    ldx #0
    jsr PosObject
    lda #SPRITE_X+8
    ldx #1
    jsr PosObject
    sta WSYNC
    sta HMOVE

    lda #$C8                ; phosphor green
    sta colors
    lda #$2A                ; amber
    sta colors+1
    lda #$0E                ; white
    sta msgcol

    jsr RenderTest

; ---------------------------------------------------------------------------
MainLoop
    sta WSYNC
    lda #2
    sta VSYNC
    sta WSYNC
    sta WSYNC
    sta WSYNC
    lda #0
    sta VSYNC
    lda #43
    sta TIM64T

    inc frame
    ; cycle the message every 2 seconds to show the message row works
    lda frame
    and #$7F
    bne .samemsg
    inc msgid
    lda msgid
    cmp #6
    bcc .samemsg
    lda #0
    sta msgid
.samemsg
    jsr SetMessagePtrs
    lda #0
    sta ofs
    lda #4
    sta row
    lda msgcol
    sta COLUP0
    sta COLUP1

.vbwait
    lda INTIM
    bne .vbwait
    sta WSYNC
    sta VBLANK              ; A = 0: picture on
    jmp KernelStart

Overscan
    lda #2
    sta VBLANK
    lda #36
    sta TIM64T
.oswait
    lda INTIM
    bne .oswait
    jmp MainLoop

; ---------------------------------------------------------------------------
; Point p0..p5 at the 6 columns of message msgid (30 bytes each, 8 per page).
SetMessagePtrs
    lda msgid
    lsr
    lsr
    lsr
    clc
    adc #>MESSAGES
    sta tmp                 ; page of this message
    lda msgid
    and #7
    tax
    lda MsgOffset,x         ; low byte of column 0
    ldx #0
.mp sta ptr,x
    pha
    lda tmp
    sta ptr+1,x
    pla
    clc
    adc #5                  ; next column
    inx
    inx
    cpx #12
    bne .mp
    rts
MsgOffset
    .byte 0,30,60,90,120,150,180,210

; Turn the test screen (glyph slots) into pair codes in SuperChip RAM.
RenderTest
    lda #<TestScreen
    sta rtmp
    lda #>TestScreen
    sta rtmp+1
    ldx #0                  ; buffered row
.row
    ldy #0                  ; cell within the row
.pair
    lda (rtmp),y            ; left slot
    asl
    asl
    asl
    asl
    iny
    ora (rtmp),y            ; right slot
    iny
    sty tmp
    tay
    lda PairCode,y
    sta SCR_W,x             ; column 0 lands at x, column c at x + c*NROWS
    txa
    clc
    adc #NROWS
    tax
    ldy tmp
    cpy #12
    bne .pair
    ; back to column 0 of the next row
    txa
    sec
    sbc #6*NROWS-1
    tax
    lda rtmp
    clc
    adc #12
    sta rtmp
    bcc .nc
    inc rtmp+1
.nc cpx #NROWS
    bne .row
    rts

; A = x position, X = 0 for P0, 1 for P1.
PosObject
    sta WSYNC
    sec
.div sbc #15
    bcs .div
    eor #7
    asl
    asl
    asl
    asl
    sta HMP0,x
    sta RESP0,x
    rts

    ORG $1FE0
    RORG $FFE0
    STARTSTUB
    ORG $1FFA
    RORG $FFFA
    .word $FFE0, $FFE0, $FFE0
