; Phosphor Deep: the random numbers, as a macro, so the level slice (RandN)
; and the turn's slice (TRandN) have the very same routine.
;
; RandN: A = n (1-255) in, a random number 0 to n-1 out: the next random
; byte (a 16-bit xorshift, 7, 9, 8) times n, the high byte. X kept, Y lost.
; Carry clear after.

        MAC RANDN_BODY
        sta gm
        lda RNG+1
        lsr
        lda RNG
        ror
        eor RNG+1
        sta RNG+1
        ror
        eor RNG
        sta RNG
        eor RNG+1
        sta RNG+1
        sta gr
        lda #0
        ldy #8
        lsr gm
.l      bcc .s
        clc
        adc gr
.s      ror
        ror gm
        dey
        bne .l
        clc
        rts
        ENDM
