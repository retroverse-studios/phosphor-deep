; The game's variables (zero page, from ROOMZP).
RST     ds 1                    ; 0 = loading the level, 1 = playing
RLOAD   ds 1                    ; the next level row to load
PX      ds 1                    ; the player, column 0-23
PY      ds 1                    ; and row 0-10
HP      ds 1                    ; BCD
HPMAX   ds 1                    ; BCD
GOLD    ds 2                    ; BCD, low byte first
DEPTH   ds 1                    ; BCD
MSG     ds 1                    ; the message on line 0
LIT     ds 1                    ; rooms lit, one bit each
PENDLIGHT ds 1                  ; a room to light ($FF: none)
DIRTY   ds 4                    ; half lines to redraw: half line n = line*2 + half
COMPOSED ds 1                   ; the half line waiting in lbuf ($FF: none)
PAUSED  ds 1                    ; 1 while the colour switch is at B/W
REPEAT  ds 1                    ; frames until a held stick moves again
SNDT    ds 1                    ; frames left of the note playing (0: quiet)
SNDI    ds 1                    ; the next note
SNDOFF  ds 1                    ; added to each note's pitch
DX      ds 1
DY      ds 1
rp      ds 2                    ; scratch pointer
rt0     ds 1                    ; scratch
rt1     ds 1
rt2     ds 1
LROW    ds 1                    ; the room row PENDLIGHT lights next
lbuf    ds 12                   ; a half line: tiles, then characters
