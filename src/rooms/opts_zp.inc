; The options page's variables (zero page, from CARTZP).
OSEL    ds 1                    ; the chosen setting, 0-3
ODIRTY  ds 2                    ; lines still to draw: bit n of the pair is line n (0-12)
oline   ds 1                    ; the line being drawn
OHALF   ds 1                    ; the next half of the line being drawn: 0 left, 1 right
ospell  ds 1                    ; 0 in the frame's first spell
obuf    ds 12                   ; a half line put together
