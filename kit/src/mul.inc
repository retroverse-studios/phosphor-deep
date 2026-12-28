; The network's one multiply, two ways. docs/04-maths-spec.md defines it:
; a signed 16-bit w times b, giving the exact signed 24-bit product. Both
; routines give the same bytes; they differ in speed and size.
;
; In:  mw, mw+1   w, signed 16-bit, low byte first
;      mb         b: 0 to 255 for MulSA and MulQS; -128 to 127 for MulSSigned
; Out: r0 r1 r2   the product, signed 24-bit, low byte first. r1 r2 alone is
;                 the product divided by 256, rounded down: the spec's mul()
; Uses A, X, Y, and t0. mw and mb are left as they were.
;
; Zero-page names the includer must define: mw (2), mb, r0, r1, r2, t0,
; and for MulQS: pSL pSH pDL pDH (2 each).

; ---------------------------------------------------------------- shift and add
; Eight steps, one per bit of b, lowest first. Each step adds w into the top
; of the product if the bit is 1, then shifts the product right by one.
; Afterwards the product is w as an unsigned number times b. A negative w
; was read as w + 65536, so b x 65536 too many: take b off the top byte.
; A cartridge that never calls it defines KIT_NO_MULSA, and it is left out.
    IFNCONST KIT_NO_MULSA
        SUBROUTINE
MulSA   lda mb
        sta t0
        lda #0                  ; A is r2 through the loop
        sta r1
        ldx #8
.step   lsr t0
        bcc .shift              ; bit 0: shift only, and C is 0
        tay
        lda r1
        clc
        adc mw
        sta r1
        tya
        adc mw+1                ; C is the product's 17th bit
.shift  ror
        ror r1
        ror r0
        dex
        bne .step
        bit mw+1
        bpl .done
        sec
        sbc mb                  ; w was negative
.done   sta r2
        rts
    ENDIF

; ---------------------------------------------------------------- quarter squares
; a x b = floor((a+b)^2 / 4) - floor((a-b)^2 / 4), for whole numbers a, b.
; SqLo/SqHi hold floor(n^2/4) for n = 0 to 511, so a pointer to Sq + b,
; indexed by a, reads it for a + b. NgLo/NgHi hold floor((n-255)^2/4), so
; a pointer to Ng + (255 - b), indexed by a, reads it for a - b without a
; test for which is bigger. w x b is then (w_lo x b) + (w_hi x b) x 256,
; with the same fix as above for a negative w.
; On the 3E cartridge the tables fill a 2K slice of their own, so MulQS
; sits in the fixed top 2K, switches the tables in, and switches the
; caller's slice (curslice) back before it returns. In the test harness
; everything is in one 4K ROM and SQ_SLICE is not defined.
        SUBROUTINE
MulQS
    IFCONST SQ_SLICE
        lda #SQ_SLICE
        sta $3F
    ENDIF
        lda mb
        sta pSL
        sta pSH
        eor #$FF
        sta pDL
        sta pDH
        ldy mw                  ; low byte of w times b
        lda (pSL),y
        sec
        sbc (pDL),y
        sta r0
        lda (pSH),y
        sbc (pDH),y
        sta r1
        ldy mw+1                ; high byte of w times b, 256 times bigger
        lda (pSL),y
        sec
        sbc (pDL),y
        tax
        lda (pSH),y
        sbc (pDH),y
        sta t0
        txa                     ; add it in, one byte up
        clc
        adc r1
        sta r1
        lda t0
        adc #0
        cpy #$80                ; Y is still w's high byte
        bcc .done
        sec
        sbc mb                  ; w was negative
.done   sta r2
    IFCONST SQ_SLICE
        lda curslice
        sta $3F
    ENDIF
        rts

; ---------------------------------------------------------------- a signed b
; For the one multiply in the spec whose b is a delta and can be negative:
; multiply by -b and negate the whole 24-bit product, so it is still exact.
        SUBROUTINE
MulSSigned
        lda mb
        bpl .pos
        eor #$FF
        clc
        adc #1
        sta mb
        jsr MulQS
        lda mb                  ; put mb back
        eor #$FF
        clc
        adc #1
        sta mb
        lda #0                  ; product = 0 - product
        sec
        sbc r0
        sta r0
        lda #0
        sbc r1
        sta r1
        lda #0
        sbc r2
        sta r2
        rts
.pos    jmp MulQS
