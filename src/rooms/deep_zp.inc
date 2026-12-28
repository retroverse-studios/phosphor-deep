; The game's variables (zero page, from ROOMZP).
RST     ds 1                    ; 0 = making the level, 1 = playing, 2 = dead, 3 = won, 4 = the map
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
WORLD   ds 1                    ; the dungeons conquered, bits 0-5; bit 7: the prize carried
DUNGEON ds 1                    ; the dungeon the player is in, 0-6 (DEEP: the Phosphor Deep)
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
PAINTED ds 1                    ; the list of colours on the screen (Paint)
lbuf    ds 12                   ; a half line: tiles, then characters

; Only while a level is made (RST 0), so they share bytes with ones only
; used in play.
GROW    = LROW                  ; the room row being drawn
GI      = ATTN                  ; which unit of its kind (GSTEP)
SROOM   = DX                    ; the start's room
; Only on the world map (RST 4), where no level's rooms are needed.
SITE    = RoomX0                ; the dungeon chosen
MFLOORS = RoomX0+1              ; its floors, for its line
MSHARDS = RoomX0+2              ; the shards the hero has
MROW    = RoomX0+3              ; the chart's next unit (world.inc)
MPTR    = RoomX0+4              ; and where its next row is (2 bytes)
MFI     = RoomX0+6              ; a flag's dot
LITSITE = RoomX0+7              ; the dungeon whose mark is drawn inverted ($FF: none)
BSITE   = RoomX0+8              ; the mark being redrawn,
BROW    = RoomX0+9              ; its next row (0-4; 5: none being redrawn)
BLIT    = RoomX0+10             ; and whether inverted
PWB     = RoomX0+11             ; a password's five bytes (world.inc)
PWBUF   = RoomX0+16             ; and its eight letters, 0-31
; Only on the map and the CONTINUE screen (RST 5), where no step is taken.
MPASS   = DX                    ; 1: the map shows the password; 2: it is still to be made
PWPOS   = DY                    ; the letter being changed
TROOM   = DY                    ; the stairs' room
