; kit_map_zp.inc: the map's variables, room 0 when the cartridge opens on a
; map (KIT_MAP). Laid from ROOMZP like any room's: 70 bytes.
MROW    ds 12                   ; a row of the picture on its way to the screen
; Kept in RAM bank MAP_RAM from room to room (MapKeep), MKEEPN bytes:
MKEEP
MMAGIC  ds 2                    ; MAP_MAGIC once they have been set
MAPX    ds 1                    ; the walker: its column,
MAPY    ds 1                    ; and its row
MSEEN   ds 4                    ; the rooms visited: room r is bit (r-1) & 7 of byte (r-1) >> 3, as BitMask has it
MNEXT   ds 1                    ; the screen to open next: 0 the map, 1 to MP_ALL a list
MKEEPN  = * - MKEEP
MSCREEN ds 1                    ; this screen: the same
MJOB    ds 1                    ; what the work is doing: MJ_
MK      ds 1                    ; a counter within it
MPTR    ds 2                    ; the picture's next row, in slice MAP_PIC_SLICE
MDIRTY  ds 2                    ; a bit for each text line still to draw: line n at row 8 n
MHALF   ds 1                    ; the line in hand: 0 to build, 1 its left half next, 2 its right
MLN     ds 1                    ; which line that is
MLINE   ds 24                   ; the line
MREG    ds 1                    ; where the walker is: 0 nowhere, 1 to MAP_NREG a region, then MP_ALL, MP_NEW, MP_PIC
MHOLD   ds 1                    ; frames the stick has been held, 8 to 15 once it repeats
MNX     ds 1                    ; where the walker is going
MNY     ds 1
MMASK   ds 1                    ; which of its dots the walker lit
MDRAWN  ds 1                    ; 1 while it is on the picture
MOX     ds 1                    ; where it was drawn
MOY     ds 1
MLIST   ds 1                    ; a list: its first room in ListRooms,
MLEN    ds 1                    ; how many,
MSEL    ds 1                    ; the one chosen,
MPAGE   ds 1                    ; and the page it is on
MTMP    ds 3
MCNT    ds 1                    ; MCount's count
