; The rooms, in room-number order: the menu is always room 0.
; The kit never starts ROOM_CODE: the game goes to it by itself (code.inc).
RoomSlice  .byte SL_MENU, SL_DEEP, SL_OPTS, SL_DEEP, SL_CODE
RoomInitLo .byte <(TitleInit-1), <(DeepInit-1), <(OptsInit-1), <(PassInit-1), <(DeepInit-1)
RoomInitHi .byte >(TitleInit-1), >(DeepInit-1), >(OptsInit-1), >(PassInit-1), >(DeepInit-1)
RoomWorkLo .byte <(MenuWork-1), <(DeepWork-1), <(OptsWork-1), <(DeepWork-1), <(CodeWork-1)
RoomWorkHi .byte >(MenuWork-1), >(DeepWork-1), >(OptsWork-1), >(DeepWork-1), >(CodeWork-1)
RoomKernLo .byte 0, 0, 0, 0, <(CodeKernel-1)
RoomKernHi .byte 0, 0, 0, 0, >(CodeKernel-1)

; TitleInit: the kit's menu, in one colour if the options say so.
        SUBROUTINE
TitleInit
        lda OPT_PHOS
        beq .menu               ; (the kit has put the title's own colours in)
        clc
        adc #$80+ROWS_ONE-1
        sta nextroom
.menu   jmp MenuInit
