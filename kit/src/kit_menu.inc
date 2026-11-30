; kit_menu.inc: the menu, room 0 of every lab cartridge. Up and down choose
; a room, fire enters it. Every half line of text is one unit of work.
;
; It shows four rooms at a time, in pages: going down past the fourth turns
; the page. The cartridge's main file sets NITEMS (1 to 36) before this
; file. Its cart_menu.inc, included at the end of this one, gives the title
; MenuTitle (24 characters) and, for each item, a name of 22 characters and
; its room: ItemLo, ItemHi, MenuRoom.
; Its variables are in kit_menu_zp.inc.
;
; Eight lines: 0 the title, 1 the hint and the page, 2 to 5 the items,
; 6 and 7 the keys.

        IF NITEMS < 1 || NITEMS > 36
            ECHO "the menu holds 1 to 36 rooms"
            ERR
        ENDIF
ML_ITEM0 = 2                    ; the first item's line
ITEM_BITS = %00111100           ; all the item lines' bits
ALL_LINES = %11111111
MPAGES  = (NITEMS + 3) / 4

        SUBROUTINE
MenuInit
        lda #0
        sta msel
        sta mpage
        sta mhalf
        lda #ALL_LINES
        sta mdirty
        rts

        SUBROUTINE
MenuWork
        cmp #0
        bne .draw               ; only the first part of a frame reads the controls
        lda joyNew
        and #$10                ; up
        beq .nu
        ldx msel
        dex
        bpl .su
        ldx #NITEMS-1
.su     jsr MenuChose
.nu     lda joyNew
        and #$20                ; down
        beq .nd
        ldx msel
        inx
        cpx #NITEMS
        bne .sd
        ldx #0
.sd     jsr MenuChose
.nd     lda btnNew
        bpl .draw               ; fire enters the chosen room
        ldx msel
        lda MenuRoom,x
        sta nextroom
        rts
.draw   lda mdirty
        beq .out
        TIME_LEFT TEXT_TICKS
        bcc .out
        ldx #0                  ; the lowest line still to draw
        lda mdirty
.f      lsr
        bcs .got
        inx
        bne .f
.got    stx mline
        jsr MenuLine            ; half of it
        lda mhalf
        eor #1
        sta mhalf
        bne .draw               ; the right half next
        ldx mline
        lda Bits,x              ; both halves done
        eor #$FF
        and mdirty
        sta mdirty
        jmp .draw
.out    rts

; MenuChose: item X is chosen. Its page is shown, and the item lines drawn again.
        SUBROUTINE
MenuChose
        stx msel
        txa
        lsr
        lsr
        ldx #ITEM_BITS
        cmp mpage
        beq .same
        sta mpage
        ldx #ITEM_BITS | 2      ; a new page: its number too
.same   txa
        ora mdirty
        sta mdirty
        rts

; MenuLine: draw half mhalf of line mline: 12 characters.
        SUBROUTINE
MenuLine
        ldx mline
        lda MLRow,x
        sta trow
        lda #12
        sta tlen
        ldy mhalf
        lda MHalfCol,y
        sta tcol
        cpx #1
        bne .not1
        jmp .hint
.not1   cpx #ML_ITEM0
        bcc .static
        cpx #ML_ITEM0+4
        bcs .static
        txa                     ; an item: the page's first, plus the line
        sec
        sbc #ML_ITEM0
        sta t0
        lda mpage
        asl
        asl
        clc
        adc t0
        tax
        cpx #NITEMS
        bcc .item
        lda #<MBlank            ; past the last room: a blank line
        sta tptr
        lda #>MBlank
        sta tptr+1
        jmp DrawStr
.item   lda mhalf
        bne .right
        stx t0                  ; left half: a marker, then the name's first 10 characters
        lda #<Mark
        cpx msel
        beq .m
        lda #<NoMark
.m      sta tptr
        lda #>Mark
        sta tptr+1
        lda #2
        sta tlen
        jsr DrawStr
        ldx t0
        lda ItemLo,x
        sta tptr
        lda ItemHi,x
        sta tptr+1
        lda #10
        sta tlen
        jmp DrawStr
.right  lda ItemLo,x            ; right half: the name's last 12 characters
        clc
        adc #10
        sta tptr
        lda ItemHi,x
        adc #0
        sta tptr+1
        jmp DrawStr
.static lda MLLo,x
        ldy mhalf
        clc
        adc MHalfCol,y
        sta tptr
        lda MLHi,x
        adc #0
        sta tptr+1
        jmp DrawStr
; Line 1. With one page: the hint. With more: "UP OR DOWN   PAGE 1 OF 3".
.hint
    IF MPAGES = 1
        jmp .static
    ELSE
        lda mhalf
        bne .page
        lda #<MUpDown
        sta tptr
        lda #>MUpDown
        sta tptr+1
        jmp DrawStr
.page   STR MPage, 6
        lda mpage
        clc
        adc #"1"
        sta mnum
        lda #" "
        sta mnum+1
        jsr .num
        STR MOf, 2
        lda #" "
        sta mnum
        lda #"0"+MPAGES
        sta mnum+1
.num    lda #mnum
        sta tptr
        lda #0
        sta tptr+1
        lda #2
        sta tlen
        jmp DrawStr
    ENDIF

MHalfCol .byte 0, 12

Bits    .byte 1,2,4,8,16,32,64,128

; Picture row of each line. Lines sit on multiples of 8 so they never touch
; rows 6 and 7 of an 8-row band.
MLRow   .byte 0, 8, 24, 32, 40, 48, 64, 72
MLLo    .byte <MenuTitle, <M1, 0, 0, 0, 0, <M4, <M5
MLHi    .byte >MenuTitle, >M1, 0, 0, 0, 0, >M4, >M5

M1      .byte "  UP OR DOWN TO CHOOSE  "
MUpDown .byte "UP OR DOWN  "
MPage   .byte " PAGE "
MOf     .byte "OF"
MBlank  .byte "            "
M4      .byte "FIRE     ENTER          "
M5      .byte "SELECT   BACK TO MENU   "
Mark    .byte "> "
NoMark  .byte "  "
        IF >Mark != >NoMark
            ECHO "Mark and NoMark must share a page"
            ERR
        ENDIF

        include "cart_menu.inc"
