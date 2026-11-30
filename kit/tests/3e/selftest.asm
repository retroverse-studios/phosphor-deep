; 3E self-test for the lab kit.
;
; Checks that a cartridge (or emulator) runs the 3E bank switching scheme
; at a given ROM size, with all 32 banks of 1K RAM.
;
; Build:  dasm selftest.asm -I<dasm>/machines/atari2600 -f3 -DROMK=64 -oselftest-64k.bin
;
; 3E, as the checker's emulator (6502.ts, Cartridge3E.js) implements it:
;   - the top 2K ($F800-$FFFF) is always the last 2K slice of the ROM;
;   - a write to $3F puts the 2K ROM slice it names in the bottom 2K ($F000-$F7FF);
;   - a write to $3E puts the 1K RAM bank it names there instead,
;     read at $F000-$F3FF and written at $F400-$F7FF.
;
; What the screen shows when the test is done:
;   - a band across the top and bottom: green if everything passed, red if not;
;   - left column, 32 bars: ROM. Each bar is 8 slices. Green, all 8 passed.
;     Red, at least one failed. Grey, the cartridge is too small to have them;
;   - right column, 32 bars: RAM banks 0 to 31, one each. Green or red.
;
; Each slice is checked three ways: code in it is run (it returns its own
; number), and bytes near its start, middle and end are read. Each RAM bank is
; filled with a pattern that depends on the bank's number, and all 32 are
; checked only after all 32 are written, so two banks that are really one
; show up as red.

        processor 6502
        include "vcs.h"

    IFNCONST ROMK
ROMK    = 64
    ENDIF
SLICES  = ROMK / 2
    IFNCONST BREAK
BREAK   = 0
    ENDIF

GREEN   = $C8
RED     = $46
GREY    = $06

; ---------------------------------------------------------------- RAM
        seg.u vars
        org $80
romcol  ds 32           ; colour of each ROM bar
ramcol  ds 32           ; colour of each RAM bar
cur     ds 1            ; slice or bank under test
page    ds 1
ptr     ds 2
status  ds 1            ; colour of the top and bottom bands

; ---------------------------------------------------------------- the switchable slices
        seg code
K       SET 0
        REPEAT SLICES - 1
        org K * $800
        rorg $F000
    IF K = 5 && BREAK
        lda #K + 1              ; BREAK: slice 5 answers wrongly
    ELSE
        lda #K                  ; code in the slice: return the slice's number
    ENDIF
        rts
        org K * $800 + $400
        rorg $F400
        .byte K ^ $55
        org K * $800 + $7F0
        rorg $F7F0
        .byte K, K ^ $FF
        org K * $800 + $7FF
        rorg $F7FF
        .byte $00
K       SET K + 1
        REPEND

; ---------------------------------------------------------------- the fixed slice
        org (SLICES - 1) * $800
        rorg $F800

Reset   sei
        cld
        ldx #$FF
        txs
        lda #0
.clr    sta 0,x                 ; clears TIA and RAM, $FF down to $01
        dex
        bne .clr
        lda #2
        sta VBLANK              ; picture off while the tests run, about 4 seconds

; The bars start green, or grey where the slices do not exist.
        ldx #31
.init   lda #GREEN
        sta ramcol,x
        txa
        asl
        asl
        asl                     ; first slice of this bar
        cmp #SLICES - 1
        lda #GREEN
        bcc .used
        lda #GREY
.used   sta romcol,x
        dex
        bpl .init

; ---------------------------------------------------------------- ROM
        lda #0
        sta cur
.rom    ldx cur
        stx $3F                 ; switch this slice in
        jsr $F000               ; run its code
        cmp cur
        bne .romBad
        lda $F400
        eor #$55
        cmp cur
        bne .romBad
        lda $F7F0
        cmp cur
        bne .romBad
        lda $F7F1
        eor #$FF
        cmp cur
        beq .romNext
.romBad lda cur
        lsr
        lsr
        lsr
        tax
        lda #RED
        sta romcol,x
.romNext inc cur
        lda cur
        cmp #SLICES - 1
        bne .rom

; ---------------------------------------------------------------- RAM: write all 32 banks
        lda #0
        sta cur
.wBank  lda cur
    IF BREAK
        and #15                 ; BREAK: banks 16-31 written over 0-15
    ENDIF
        sta $3E                 ; the STA $3E / LDA #0 pair below also lets emulators recognise 3E
        lda #0
        sta page
.wPage  lda page
        clc
        adc #$F4                ; write port
        sta ptr+1
        lda #0
        sta ptr
        ldy #0
.wByte  jsr Pattern
        sta (ptr),y
        iny
        bne .wByte
        inc page
        lda page
        cmp #4
        bne .wPage
        inc cur
        lda cur
        cmp #32
        bne .wBank

; ---------------------------------------------------------------- RAM: read all 32 banks back
        lda #0
        sta cur
.rBank  lda cur
        sta $3E
        lda #0
        sta page
.rPage  lda page
        clc
        adc #$F0                ; read port
        sta ptr+1
        lda #0
        sta ptr
        ldy #0
.rByte  jsr Pattern
        cmp (ptr),y
        bne .ramBad
        iny
        bne .rByte
        inc page
        lda page
        cmp #4
        bne .rPage
        beq .rNext
.ramBad ldx cur
        lda #RED
        sta ramcol,x
.rNext  inc cur
        lda cur
        cmp #32
        bne .rBank

        lda #0
        sta $3F                 ; back to ROM in the window

; ---------------------------------------------------------------- the verdict
        lda #GREEN
        sta status
        ldx #31
.verd   lda romcol,x
        cmp #RED
        beq .fail
        lda ramcol,x
        cmp #RED
        beq .fail
        dex
        bpl .verd
        bmi Frame
.fail   lda #RED
        sta status

; ---------------------------------------------------------------- the picture
Frame   lda #2
        sta VSYNC
        sta WSYNC
        sta WSYNC
        sta WSYNC
        lda #0
        sta VSYNC
        lda #44
        sta TIM64T

        lda #7                  ; quad-width players
        sta NUSIZ0
        sta NUSIZ1
        sta WSYNC
        ldx #5
.d1     dex
        bne .d1
        sta RESP0
        ldx #5
.d2     dex
        bne .d2
        sta RESP1

.vb     lda INTIM
        bne .vb
        sta WSYNC
        sta VBLANK              ; A is 0: picture on

        lda status              ; 16 lines of band
        sta COLUBK
        ldx #16
.top    sta WSYNC
        dex
        bne .top
        lda #0
        sta COLUBK

        ldx #0                  ; 32 rows of 5 lines: 160 lines
.row    sta WSYNC
        lda #0
        sta GRP0
        sta GRP1
        lda romcol,x
        sta COLUP0
        lda ramcol,x
        sta COLUP1
        sta WSYNC
        lda #$FF
        sta GRP0
        sta GRP1
        sta WSYNC
        sta WSYNC
        sta WSYNC
        inx
        cpx #32
        bne .row

        sta WSYNC
        lda #0
        sta GRP0
        sta GRP1
        lda status              ; 15 more lines of band, so 192 in all
        sta COLUBK
        ldx #15
.bot    sta WSYNC
        dex
        bne .bot

        lda #2
        sta VBLANK
        lda #0
        sta COLUBK
        lda #37
        sta TIM64T
.os     lda INTIM
        bne .os
        jmp Frame

; The byte expected at offset Y of page `page` of bank `cur`.
Pattern tya
        clc
        adc cur
        adc cur
        adc cur
        adc cur
        adc cur
        adc cur
        adc cur                 ; + 7 x bank
        sta ptr                 ; borrow ptr's low byte, which is 0 in use
        lda page
        asl
        asl
        asl
        asl                     ; 16 x page
        clc
        adc ptr
        pha
        lda #0
        sta ptr
        pla
        rts

        org (SLICES - 1) * $800 + $7FC
        rorg $FFFC
        .word Reset
        .word Reset
