; The game's variables (zero page, from ROOMZP).
RST     ds 1                    ; 0 = making the level, 1 = playing, 2 = dead, 3 = won
GSTEP   ds 1                    ; making the level: the kind of unit (gen.inc)
RoomX0  ds 6                    ; the rooms, walls included
RoomY0  ds 6
RoomX1  ds 6
RoomY1  ds 6
PX      ds 1                    ; the player, column 0-23
PY      ds 1                    ; and row 0-10
HP      ds 1                    ; BCD
HPMAX   ds 1                    ; BCD
GOLD    ds 2                    ; BCD, low byte first
DEPTH   ds 1                    ; BCD
ATK     ds 1                    ; the player's attack, 0-9
DEF     ds 1                    ; and defence
GOT     ds 1                    ; 1 once the treasure is taken
MSG     ds 1                    ; the message on line 0
MNAME   ds 1                    ; the monster kind it names
MTURN   ds 1                    ; the turn's next unit (turn.inc); $FF: none
ATTN    ds 1                    ; the monster the player attacks; $FF: none
TURNS   ds 1                    ; turns taken, for healing
PROOM   ds 1                    ; the player's room, as a tile has it ($n0; $70: none)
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

; Only while a level is made (RST 0), so they share bytes with ones only
; used in play.
GROW    = LROW                  ; the room row being drawn
GI      = ATTN                  ; which unit of its kind (GSTEP)
SROOM   = DX                    ; the start's room
TROOM   = DY                    ; the stairs' room
