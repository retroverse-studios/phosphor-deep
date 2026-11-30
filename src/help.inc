; Help pages, in the data slice. Not shown yet, but the kit needs the tables.
HelpLo  .byte <HelpDeep
HelpHi  .byte >HelpDeep

HelpDeep
        .byte 0, 12, 24, 36, 48, 60, 72
        .byte "     PHOSPHOR DEEP      "
        .byte "STICK: MOVE, BUMP       "
        .byte "FIRE: TAKE THE STAIRS   "
        .byte "RESET: START AGAIN      "
        .byte "SELECT: TITLE           "
        .byte "                        "
        .byte "                        "
