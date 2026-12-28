; Phosphor Deep: the log of an adventure, kept in a RAM bank of its own as the
; report's bytes (tools/report.py says what each is), and the variables of the
; page that shows it as a QR code (code.inc, pack.inc).
RAM_LOG = 11                    ; the bank: the report from byte 0, and
MSG_PAGE = $F1                  ; from $100 the code's message, 156 bytes, and its correction, 40
L_STATE = 1                     ; bit 0, the log's own: in a dungeon, not yet in the list. 1 the guardian dead, 3 from a password
L_AT    = 8                     ; bits 0-2: which side the killer stood
L_LEFT  = 9
L_WHO   = 10
L_KILLS = 11
L_POTIONS = 21
L_TURNS = 22                    ; high byte first
L_LOW   = 24
L_PASS  = 25                    ; the hero of the last password
L_LIST  = 29                    ; how many dungeons are in the list, and the deepest floor
L_DONE  = 30                    ; the list, three bytes a dungeon

; The page comes from the tombstone, the win screen or the map, and goes back
; there, so what those need stays as it is: SITE and PWBUF on the map, and
; the hero's numbers, MSG and MNAME. These are bytes nobody needs meanwhile.
QST     = mb                    ; what is being done: QS_WORDS on
QI      = t0                    ; how far it has got
QK      = pSL                   ; the byte of the code, 0 to 195, or the block of the message
QB      = pSL+1                 ; its bits, as they go
QROW    = pSH                   ; the walk: the row of squares, from the bottom,
QS      = pSH+1                 ; 0 the right of its two columns, 1 the left,
QDIR    = pDL                   ; 0 up, 1 down,
QC      = pDL+1                 ; and which the right one is
QLINE   = pDH                   ; the kernel's
QHOLD   = pDH+1
QF0     = RoomX0+1              ; 2 bytes: where the right column's fixed squares are listed,
QF1     = RoomX0+3              ; and the left one's,
QM0     = RoomX0+5              ; and the dot of each in its strip
QM1     = RoomX0+6
QCNT    = RoomX0+7
QT      = RoomX0+8              ; short-lived
QT2     = RoomX0+9
QEC     = DX                    ; the 20 bytes that correct a block, while they are worked out: to the end of lbuf
        IF QEC + 21 != lbuf + 12
            ECHO "QEC takes the bytes from DX to lbuf"
            ERR
        ENDIF
; pack.inc's own, over QEC's: it is done with them before that begins
PKJ     = QEC                   ; the next byte of the report
PKX     = QEC+1                 ; the scan's tile
PKY     = QEC+2
PKACC   = QEC+3                 ; bits on their way to a byte. The 1 put in first comes out when it is full
PKLEFT  = QEC+4                 ; what lies on the floor,
PKARM   = QEC+5                 ; armour too
PKTILE  = QEC+6
PKSUM   = QEC+7                 ; the check, as the bytes go by,
PKEND   = QEC+8                 ; and where it goes
PKBUF   = QEC+9                 ; the report's byte being read, a bit at a time,
PKBITS  = QEC+10                ; and the bits left in it
PKCAR   = QEC+11                ; the low half of the last letter, at the top of the byte
PKLEN   = QEC+12                ; letters after the address, with the #
PKF     = QEC+13                ; the floor being read, 1 on,
PKMANY  = QEC+14                ; and how many were made

QS_WORDS = 0                    ; the two lines of text
QS_COPY = 1                     ; the kernel and the empty code to the RAM (code.inc)
QS_HEAD = 2                     ; the report's first bytes (pack.inc, to QS_FIX),
QS_SEEDS = 3                    ; the Deep's floors,
QS_LIT  = 4                     ; then of each floor the rooms seen
QS_SCAN = 5                     ; and the corridors,
QS_LAST = 6                     ; and what lies where a hero fell
QS_TEXT = 7                     ; the message
QS_FIX  = 8                     ; its correction
QS_WALK = 9                     ; the message's squares, a byte at a time (code.inc)
QS_DONE = 10
QS_LEAVE = 11
