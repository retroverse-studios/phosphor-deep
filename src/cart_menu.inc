; The title (24 characters) and the entries (22 characters each).
MenuTitle .byte "     PHOSPHOR DEEP      "
ItemLo  .byte <I0, <I1, <I2
ItemHi  .byte >I0, >I1, >I2
MenuRoom .byte ROOM_DEEP, ROOM_PASS, ROOM_OPTS
I0      .byte "NEW ADVENTURE         "
I1      .byte "CONTINUE              "
I2      .byte "OPTIONS               "
