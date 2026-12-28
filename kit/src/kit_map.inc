; kit_map.inc: the map, room 0 when the cartridge opens on a map (KIT_MAP).
; KIT.md, "Opening on a map", says what a cartridge gives it; tools/map_model.py
; is the reference model, and tools/maptest.py drives the two side by side.
; First built for Hands-on AI Lab as its islands (its decision 52).
;
; Two screens. The map: the cartridge's picture, copied from slice
; MAP_PIC_SLICE a row at a time, a hut filled for each room visited, and the
; walker, which the stick moves. Fire on a region asks for its list, by
; keeping the list's number and starting room 0 again. A list: seven rooms a
; page, the cursor beside the one chosen; fire goes in, left goes back to the
; map. SELECT, anywhere, comes back to the map, because a list's number is
; cleared as soon as its screen opens.
;
; Three places besides the regions: MP_ALL lists every room A to Z, MP_NEW
; goes to a room not yet visited, and MP_PIC switches the picture between
; scanlines and flicker (KIT_DISPLAY_SWITCH).
;
; The cartridge includes this file in room 0's slice. It includes the
; cartridge's map_tables.inc, written by tools/map_model.py, and the
; picture and the rooms' names, map_pic.inc from the same tool, go in slice
; MAP_PIC_SLICE.
; MapKeep, MapRow and FarRd are in the fixed slice.

MJ_PIC  = 0                     ; the picture, a row a unit
MJ_HUTS = 1                     ; the huts of the rooms visited, one a unit
MJ_WALK = 2                     ; the walker drawn, and where it is
MJ_IDLE = 3
MJ_MOVE = 4                     ; the walker taken off the picture and moved
MT_NEED = 30 + NROOMS_MAP / 2   ; a step of a text line, built or half drawn: counting every room seen
                                ; is the longest, 26.5 ticks with 2 rooms and 37.6 with 23, measured
MAP_MAGIC = $A7                 ; and MAP_MAGIC2: the kept bytes have been set
MAP_MAGIC2 = $5C

; Each job's ask in timer ticks. Measured in the kit's example: a row of the
; picture 14.0, a hut 2.8, a walker of six dots 22.9 (about 3 a dot), moving
; it 18.7. A walker of eight dots needs about 29.
MNeed   .byte 16, 5, 38, 0, 21

        SUBROUTINE
MapInit clc
        jsr MapKeep             ; the kept bytes, back from RAM bank MAP_RAM
        lda MMAGIC
        cmp #MAP_MAGIC
        bne .new
        lda MMAGIC+1
        cmp #MAP_MAGIC2
        beq .ok
.new    lda #MAP_MAGIC          ; power on: the walker at the start, nothing seen
        sta MMAGIC
        lda #MAP_MAGIC2
        sta MMAGIC+1
        jsr MFresh
.ok     lda MNEXT
        sta MSCREEN
        lda #0
        sta MNEXT               ; SELECT from here on comes back to the map
        sta MHOLD
        sta MDRAWN
        sta MHALF
        sta MSEL
        sta MPAGE
        sta MDIRTY
        sta MDIRTY+1
        sta MK
        sec
        jsr MapKeep
        lda #$FF
        sta MREG
        ldx MSCREEN
        beq .map
    IFCONST KIT_ROW_COLOUR
        txa                     ; a list's colours
        clc
        adc #$80 + MAP_ROWS - 1
        sta nextroom
    ENDIF
        lda ListStart,x         ; a list
        sta MLIST
        lda ListLen,x
        sta MLEN
        lda #$FF                ; every line
        sta MDIRTY
        lda #3
        sta MDIRTY+1
        lda #MJ_IDLE
        sta MJOB
        lda #0
        sta MTMP
        jmp MCursor
.map    lda #<MapPic
        sta MPTR
        lda #>MapPic
        sta MPTR+1
        lda #MJ_PIC
        sta MJOB
        rts

MFresh  lda #MAP_X0
        sta MAPX
        lda #MAP_Y0
        sta MAPY
        lda #0
        sta MSEEN
        sta MSEEN+1
        sta MSEEN+2
        sta MSEEN+3
        sta MNEXT
        rts

        SUBROUTINE
MapWork cmp #0
        bne .sched
        jsr MInput
.sched  lda MJOB                ; text once the picture and the walker are drawn
        cmp #MJ_WALK
        bcc .job
        lda MDIRTY
        ora MDIRTY+1
        beq .job
        TIME_LEFT MT_NEED
        bcc .out
        jsr MText
        jmp .sched
.job    ldx MJOB
        cpx #MJ_IDLE
        beq .out
        lda INTIM
        bmi .out
        cmp MNeed,x
        bcc .out
        jsr .call
        jmp .sched
.call   lda MJobHi,x
        pha
        lda MJobLo,x
        pha
.out    rts

MJobLo  .byte <(MPic-1), <(MHuts-1), <(MWalk-1), 0, <(MMove-1)
MJobHi  .byte >(MPic-1), >(MHuts-1), >(MWalk-1), 0, >(MMove-1)

; ------------------------------------------------------------ the controls
        SUBROUTINE
MInput  lda joy                 ; how long the stick has been held, every frame
        and #$F0
        bne .held
        sta MHOLD
        beq .go
.held   inc MHOLD
        lda MHOLD
        cmp #16
        bcc .go
        lda #8                  ; held: a move every other frame from the eighth
        sta MHOLD
.go     lda MJOB                ; nothing else while the room is drawing
        cmp #MJ_IDLE
        bne .out
        lda MSCREEN
        beq MOnMap
        jmp MListIn
.out    rts

        SUBROUTINE
MOnMap  lda btnNew
        lsr                     ; RESET: start again
        bcc .nr
        jsr MFresh
        jmp MGo0
.nr     lda btnNew
        bpl .stick
        lda MREG                ; fire, by where the walker is
        beq .out
        cmp #MP_NEW
        beq MNew
        bcs MPicSw
        sta MNEXT               ; a region or every room: its list
MGo0    lda #0
MGoRoom sta nextroom            ; room A next frame, the kept bytes kept
        sec
        jmp MapKeep
.stick  lda joyNew
        and #$F0
        bne .move
        lda MHOLD
        cmp #8
        bcc .out
        lsr
        bcs .out
.move   ldx MAPX
        bit joy                 ; N right, V left
        bpl .r
        cpx #MAP_XMAX
        bcs .r
        inx
.r      bvc .l
        cpx #MAP_XMIN+1
        bcc .l
        dex
.l      stx MNX
        ldx MAPY
        lda joy
        and #$20                ; down
        beq .d
        cpx #MAP_YMAX
        bcs .d
        inx
.d      lda joy
        and #$10                ; up
        beq .u
        cpx #MAP_YMIN+1
        bcc .u
        dex
.u      stx MNY
        cpx MAPY
        bne .new
        lda MNX
        cmp MAPX
        beq .out
.new    lda #MJ_MOVE
        sta MJOB
.out    rts

; The picture's place: scanlines or flicker, from the next frame.
MPicSw
    IFCONST KIT_DISPLAY_SWITCH
        lda flicker
        eor #1
        sta flicker
    ENDIF
        lda #2                  ; the knob line
        ora MDIRTY+1
        sta MDIRTY+1
        lda #0
        sta MHALF
        rts

; Somewhere new: from frame & 31, less NROOMS_MAP until it is a room, the
; first room not yet seen, counting on and round; that room itself if every
; one has been.
        SUBROUTINE
MNew    lda frame
        and #31
.f      cmp #NROOMS_MAP
        bcc .g
        sbc #NROOMS_MAP
        bcs .f
.g      sta MTMP+2
        ldy #NROOMS_MAP
.l      ldx MTMP+2
        inx
        stx MTMP+1
        txa
        jsr MBit
        and MSEEN,x
        beq .got
        inc MTMP+2
        lda MTMP+2
        cmp #NROOMS_MAP
        bcc .n
        lda #0
        sta MTMP+2
.n      dey
        bne .l
        ldx MTMP+2
        inx
        stx MTMP+1
.got    lda MTMP+1
; MEnter: room A, marked as seen.
MEnter  sta MTMP+1
        jsr MBit
        ora MSEEN,x
        sta MSEEN,x
        lda MTMP+1
        jmp MGoRoom

        SUBROUTINE
MListIn lda btnNew
        and #$02                ; SELECT, which the kit leaves to room 0,
        bne .map
        lda joyNew
        and #$40                ; or left: back to the map
        beq .nl
.map    jmp MGo0
.nl     lda btnNew
        bpl .nf
        lda MLIST               ; fire: into the room chosen
        clc
        adc MSEL
        tax
        lda ListRooms,x
        jmp MEnter
.nf     lda joyNew
        and #$20                ; down
        beq .nd
        inc MSEL
        lda MSEL
        cmp MLEN
        bcc .set
        lda #0
        sta MSEL
        beq .set
.nd     lda joyNew
        and #$10                ; up
        beq .out
        dec MSEL
        bpl .set
        ldx MLEN
        dex
        stx MSEL
.set    lda MSEL                ; its page, and its line on the page
        ldx #0
.p      cmp #PER_PAGE
        bcc .pp
        sbc #PER_PAGE
        inx
        bne .p
.pp     sta MTMP
        cpx MPAGE
        beq MCursor
        stx MPAGE               ; a new page: its rooms and the status line
        lda #$FE
        ora MDIRTY
        sta MDIRTY
        lda #1
        ora MDIRTY+1
        sta MDIRTY+1
        lda #0
        sta MHALF
; MCursor: the cursor beside line MTMP of the page.
MCursor lda MTMP
        asl
        asl
        asl
        clc
        adc #10
        tay
        lda #1
        jmp SetCursor
.out    rts

; ------------------------------------------------------------ the jobs
; MPic: a row of the map's picture, from slice MAP_PIC_SLICE.
        SUBROUTINE
MPic    lda MPTR
        sta mw
        lda MPTR+1
        sta mw+1
        ldy #11
.c      ldx #MAP_PIC_SLICE
        jsr FarRd
        sta MROW,y
        dey
        bpl .c
        lda #79
        sec
        sbc MK
        tay
        jsr MapRow
        lda MPTR
        clc
        adc #12
        sta MPTR
        bcc .h
        inc MPTR+1
.h      inc MK
        lda MK
        cmp #64
        bne .out
        lda #1
        sta MK
        lda #MJ_HUTS
        sta MJOB
.out    rts

; MHuts: room MK's hut filled, if it has been visited.
        SUBROUTINE
MHuts   lda MK
        jsr MBit
        and MSEEN,x
        beq .n
        ldx MK
        lda HutY,x
        tay
        lda HutX,x
        tax
        jsr Plot
.n      inc MK
        lda MK
        cmp #NROOMS_MAP+1
        bne .out
        lda #MJ_WALK
        sta MJOB
.out    rts

; MWalk: the walker's dots, each lit only if it was not, and which it lit;
; its head, the cursor, above; and where it is now.
        SUBROUTINE
MWalk   lda #0
        sta MMASK
        lda #MAP_HULLN-1
        sta MK
.k      ldx MK
        lda HullDX,x
        clc
        adc MAPX
        sta MTMP+1
        lda HullDY,x
        clc
        adc MAPY
        sta MTMP+2
        tay
        ldx MTMP+1
        jsr FlipDot
        beq .lit
        ldx MTMP+1              ; on already: back as it was
        ldy MTMP+2
        jsr FlipDot
        clc
        bcc .bit
.lit    sec
.bit    rol MMASK               ; dot k ends at bit k
        dec MK
        bpl .k
        lda MAPX
        sta MOX
        lda MAPY
        sta MOY
        lda #1
        sta MDRAWN
        ldy MAPY
        dey
        lda MAPX
        jsr SetCursor
        jsr MWhere
        cmp MREG
        beq .same
        sta MREG                ; somewhere new: the two lines
        lda #3
        ora MDIRTY+1
        sta MDIRTY+1
        lda #0
        sta MHALF
.same   lda #MJ_IDLE
        sta MJOB
        rts

; MMove: the walker's dots put out, the walker moved, and kept.
        SUBROUTINE
MMove   lda MDRAWN
        beq .new
        lda #0
        sta MK
.k      lsr MMASK
        bcc .n
        ldx MK
        lda HullDY,x
        clc
        adc MOY
        tay
        lda HullDX,x
        clc
        adc MOX
        tax
        jsr Unplot
.n      inc MK
        lda MK
        cmp #MAP_HULLN
        bne .k
.new    lda MNX
        sta MAPX
        lda MNY
        sta MAPY
        lda #0
        sta MDRAWN
        sec
        jsr MapKeep
        lda #MJ_WALK
        sta MJOB
        rts

; ------------------------------------------------------------ helpers
; MWhere: A = where the walker is: the first box holding it, or 0 nowhere.
        SUBROUTINE
MWhere  ldx #0
.l      lda MAPX
        cmp RegX0,x
        bcc .n
        lda RegX1,x
        cmp MAPX
        bcc .n
        lda MAPY
        cmp RegY0,x
        bcc .n
        lda RegY1,x
        cmp MAPY
        bcc .n
        inx
        txa
        rts
.n      inx
        cpx #NBOXES
        bne .l
        lda #0
        rts

; MBit: room A (1-32): X = its byte of MSEEN, A = its bit. Uses MTMP.
        SUBROUTINE
MBit    sec
        sbc #1
        pha
        lsr
        lsr
        lsr
        sta MTMP
        pla
        and #7
        tax
        lda BitMask,x
        ldx MTMP
        rts

; MCount: A = how many of list X's rooms have been seen.
        SUBROUTINE
MCount  lda ListStart,x
        sta MTMP+1
        lda ListLen,x
        sta MTMP+2
        lda #0
        sta MCNT
.l      ldy MTMP+1
        lda ListRooms,y
        jsr MBit
        and MSEEN,x
        beq .n
        inc MCNT
.n      inc MTMP+1
        dec MTMP+2
        bne .l
        lda MCNT
        rts

; MStrCopy: string A of map_tables.inc into MLINE.
        SUBROUTINE
MStrCopy tax
        lda MStrLo,x
        sta mw
        lda MStrHi,x
        sta mw+1
        ldy #23
.c      lda (mw),y
        sta MLINE,y
        dey
        bpl .c
        rts

; ------------------------------------------------------------ text
; MText: a step of the lowest text line still to draw: built, then its
; left half drawn, then its right.
        SUBROUTINE
MText   lda MHALF
        bne .draw
        ldx #0
        lda MDIRTY
        bne .lo
        lda MDIRTY+1
        ldx #8
.lo     lsr
        bcs .got
        inx
        bne .lo
.got    stx MLN
        jsr MBuild
        lda #1
        sta MHALF
        rts
.draw   lda MLN
        asl
        asl
        asl
        sta trow                ; line n is at row 8 n
        lda #0
        ldx MHALF
        cpx #1
        beq .l
        lda #12
.l      sta tcol
        clc
        adc #MLINE
        sta tptr
        lda #0
        sta tptr+1
        lda #12
        sta tlen
        jsr DrawStr
        inc MHALF
        lda MHALF
        cmp #3
        bne .out
        lda #0                  ; both halves: the line is done
        sta MHALF
        lda MLN
        and #7
        eor #7
        tax
        lda BitMask,x           ; 1 << (n & 7)
        eor #$FF
        ldx MLN
        cpx #8
        bcs .hi
        and MDIRTY
        sta MDIRTY
        rts
.hi     and MDIRTY+1
        sta MDIRTY+1
.out    rts

; MBuild: text line X into MLINE.
        SUBROUTINE
MBuild  lda MSCREEN
        bne .list
        cpx #8                  ; the map: the status line says where,
        bne .knob
        lda MREG
        jmp MStrCopy
.knob   ldx MREG                ; and the knob line what fire does there
        lda KnobS,x
    IFCONST KIT_DISPLAY_SWITCH
        cpx #MP_PIC
        bne .k
        clc
        adc flicker
    ENDIF
.k      jsr MStrCopy
        lda MREG
        beq .all
        cmp #MP_ALL
        bcs .out
        tax                     ; a region: how many of its rooms seen
        jsr MCount
        ora #'0
        sta MLINE+18
        ldx MREG
        lda ListLen,x
        ora #'0
        sta MLINE+23
.out    rts
.all    ldx #MP_ALL             ; nowhere: how many rooms of all
        jsr MCount
        ldx #0
.t      cmp #10
        bcc .u
        sbc #10
        inx
        bne .t
.u      ora #'0
        sta MLINE+6
        txa
        beq .sp
        ora #'0
        bne .w
.sp     lda #'
.w      sta MLINE+5
        rts
.list   cpx #0
        bne .items
        lda MSCREEN             ; the title: the region's name
        cmp #MP_ALL
        bne .t0
        lda #S_AZ
.t0     jmp MStrCopy
.items  cpx #8
        bcs .st
        dex                     ; a room's line: k = 0-6 on the page
        stx MTMP+1
        lda MPAGE
        asl
        asl
        asl
        sec
        sbc MPAGE
        clc
        adc MTMP+1              ; i = 7 page + k
        cmp MLEN
        bcc .room
        lda #S_BLANK
        jmp MStrCopy
.room   clc
        adc MLIST
        tax
        lda ListRooms,x
        sta MTMP+2
        lda #S_BLANK
        jsr MStrCopy
        lda MTMP+2
        jsr MBit
        and MSEEN,x
        beq .nm
        lda #'*
        sta MLINE+2
.nm     ldx MTMP+2
        lda MNameLo-1,x
        sta mw
        lda MNameHi-1,x
        sta mw+1
        ldy #19
.c      ldx #MAP_PIC_SLICE      ; its name, beside the picture
        jsr FarRd
        sta MLINE+4,y
        dey
        bpl .c
        rts
.st     bne .kn
        lda MSCREEN
        cmp #MP_ALL
        beq .pg
        lda #S_SEEN             ; a region's: how many seen
        jsr MStrCopy
        ldx MSCREEN
        jsr MCount
        ora #'0
        sta MLINE+5
        ldx MSCREEN
        lda ListLen,x
        ora #'0
        sta MLINE+10
        rts
.pg     lda #S_PAGE             ; every room's: the page
        jsr MStrCopy
        lda MPAGE
        clc
        adc #'1
        sta MLINE+5
        ldx MSCREEN
        lda ListPages,x
        ora #'0
        sta MLINE+10
        rts
.kn     lda #S_LISTKNOB
        jmp MStrCopy

        include "map_tables.inc"
        IF NROOMS_MAP > 32
            ECHO "the map holds 32 rooms at most"
            ERR
        ENDIF
        SUBROUTINE
