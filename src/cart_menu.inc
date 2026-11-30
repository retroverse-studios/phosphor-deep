; The title (24 characters) and the entries (22 characters each).
MenuTitle .byte "     PHOSPHOR DEEP      "
ItemLo  .byte <I0, <I1
ItemHi  .byte >I0, >I1
MenuRoom .byte ROOM_DEEP, ROOM_OPTS
I0      .byte "ENTER THE DUNGEON     "
I1      .byte "OPTIONS               "
