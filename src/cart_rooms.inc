; The rooms, in room-number order: the menu is always room 0.
RoomSlice  .byte SL_MENU, SL_DEEP, SL_OPTS, SL_DEEP
RoomInitLo .byte <(MenuInit-1), <(DeepInit-1), <(OptsInit-1), <(PassInit-1)
RoomInitHi .byte >(MenuInit-1), >(DeepInit-1), >(OptsInit-1), >(PassInit-1)
RoomWorkLo .byte <(MenuWork-1), <(DeepWork-1), <(OptsWork-1), <(DeepWork-1)
RoomWorkHi .byte >(MenuWork-1), >(DeepWork-1), >(OptsWork-1), >(DeepWork-1)
RoomKernLo .byte 0, 0, 0, 0
RoomKernHi .byte 0, 0, 0, 0
