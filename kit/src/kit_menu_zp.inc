; The menu's variables.
msel    ds 1                    ; the chosen item
mdirty  ds 1                    ; lines still to draw: bit n is line n
mline   ds 1
mhalf   ds 1                    ; which half of the line is next: 0 left, 1 right
mpage   ds 1                    ; the page on show: the chosen item / 4
mnum    ds 2                    ; the page numbers as characters
