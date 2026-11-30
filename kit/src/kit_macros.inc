; kit_macros.inc: macros for the kit's kernel and drawing routines, and for rooms.

; HLINE: one line of the 96 by 80 picture. From B3/S23
; (games/04-b3s23-hires/src/main.asm), with its cursor: the ball, switched
; on for the row whose index is in cur. {1}-{6}: the six
; column arrays, left to right. {7}: 0 on even frames, 1 on odd, when the
; sprites sit 8 dots further right and the last four writes land 3 cycles later.
        MAC HLINE
        lda {1},y               ; 4
        sta GRP0                ; 7
        lda {2},y               ; 11
        sta GRP1                ; 14
        ldx {5},y               ; 18
        cpy cur                 ; 21: is this the cursor's row?
        php                     ; 24: the stack pointer is on ENABL, and Z lands on its enable bit
        pla                     ; 28: and back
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

; PAIRROW: one row of two characters, g1 on the left, g2 on the right,
; from font table {1}, written at (wp),y; then up a row.
        MAC PAIRROW
        ldx g1
        lda {1},x
        asl
        asl
        asl
        asl
        ldx g2
        ora {1},x
        sta (wp),y
        dey
        ENDM

; CELLROW: row {1} of the 4-row dither pattern at Dither+X, written at (wp),y.
        MAC CELLROW
        lda Dither+{1},x
        sta (wp),y
        dey
        ENDM

; STR label, n: draw n characters (even) from label at tcol, trow.
        MAC STR
        lda #<{1}
        sta tptr
        lda #>{1}
        sta tptr+1
        lda #{2}
        sta tlen
        jsr DrawStr
        ENDM

; WAIT_TIMER: wait until the timer runs out.
; While INTIM is above 0, watch INTIM. In its last tick, when it reads 0,
; watch TIMINT, whose flag sets the moment it runs out: exact, as B3/S23's
; waits are. An INTIM read before the end never clears that flag; one after
; the end does, so if INTIM already shows the end (bit 7 set), return at once
; rather than wait for a flag that may have been cleared.
        MAC WAIT_TIMER
.w      lda INTIM
        bmi .x
        bne .w
.f      bit TIMINT
        bpl .f
.x
        ENDM

; TIME_LEFT n: carry set if at least n timer ticks (64 cycles each) are
; left, clear if not. A run-out timer counts as none left. Use: TIME_LEFT n / bcc out.
        MAC TIME_LEFT
        lda INTIM
        bpl .t
        lda #0
.t      cmp #{1}
        ENDM
