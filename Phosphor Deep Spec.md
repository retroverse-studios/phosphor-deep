# Phosphor Deep: Spec

*A roguelike for the Atari 2600.*

Nov 30, 2026 · @Michael Borck

This is the spec for Phosphor Deep, a turn-based, terminal-style roguelike written in 6502 assembly for the Atari 2600, drawing 12-column text cells with the 48-pixel sprite technique. It is feasible but tight, and the make-or-break risk is the display kernel, so the first milestone is a kernel proof before any game code.

## Decisions (Nov 30, 2026)

These override the sections below where they disagree.

**Reopened the same day.** M0 showed that 12 columns is about one room at a time, which plays like a flip-screen dungeon, not Rogue. M0c rebuilt the screen on the lab kit (from ai-on-the-2600): a 96x80 picture in cartridge RAM, 24 characters by 13 lines, any character anywhere, 30 Hz flicker, a 3E cartridge with no ARM. A whole level fits on one screen. The cartridge choice below (8K F8SC) stands only if 12 columns is chosen after all. M0c lives in src/ (build with `make`, play with `make run`); M0 stays in m0/.

**Flicker settled (2026-11-30).** M1 (`m1/`) drew the same screen two ways: the kit's 30 Hz flicker, and scanlines (each row's top scanline shows the even 8-dot strips, its bottom scanline the odd ones, every frame, the sprites moved 8 dots right by an ordinary HMOVE and back by a cycle-73 one). Scanlines won: no flicker, and the scanline texture adds to the terminal feel. The lab kit now has it as `KIT_SCANLINES` (kit 22e47a3), and the game uses it from prototype 2.

**Generator (prototype 4).** Each level is made by the cartridge, in a slice of its own (`src/rooms/gen.inc`, modelled draw for draw by `tools/gen.py`). The 24 x 11 level is a 3 x 2 grid of cells (columns of 8, rows 0-4 and 6-10, row 5 always free): one room a cell, 4-7 wide and 3-5 tall with walls; an L or Z corridor from each room to the one on its right, and from 1-3 columns' top rooms to the room below, so every room can be reached. The player starts in a random room, the stairs are in the other row of cells, and there are up to two gold and a potion. The random numbers are a 16-bit xorshift kept from game to game, with the frame count stirred in at each new level, so how long the player takes changes the next one. A level takes 5-12 frames, in units of at most 32 timer ticks. All 65,535 seeds are checked walkable from start to stairs.

**Monsters and combat (prototype 5).** The rules are `tools/rules.py`, which the cartridge follows draw for draw (`src/rooms/turn.inc`, in the generator's slice). Each room but the start's may get a monster when the level is made: a chance in 8 by depth (4 at the top, 7 at the bottom) and a kind from a window that slides down the table with depth (rat and kobold first; orc and zombie last). Monster n belongs to room n, so there are six places; each is five bytes (x, y, kind, HP, flags) in the level's RAM, in the columns 24-31 the level doesn't use, so MapGet and MapPut reach them and one 26-byte routine in the fixed slice (MonRow) finds them by row. A move, an attack (walking into a monster) or a wait (fire off the stairs) is a turn; a bump into a wall isn't. The turn runs as units after the player's move: healing (1 HP every 8 turns), the player's attack, then each monster. A sleeping monster wakes when the player can see it (next to the player, or in the player's room); an awake one next to the player attacks, otherwise it steps towards the player, diagonally if it can, else across, else up or down, never through a wall, another monster or a doorway on the slant. Damage is attack less defence plus 0-2, at least 1; the player is attack 3, defence 1 for now (M5's gear will raise them). The left difficulty switch at A adds 1 to monster damage. A monster is drawn only while the player can see it. At 0 HP the map gives way to a tombstone (depth, gold, the killer); fire after a second starts a new game. Monster letters are capitals (R K S O Z), as the font has no lower case. Text lines are templates expanded as they are drawn, with the monster's name and the status digits filled in, which made room for the new messages. `tests/monsters.py` plays 600 presses beside the model and compares after every turn.

**Gear and things in view (prototype 6).** Each level may have a sword `)` and armour `[` (each a chance of 1 in 2, in a room that is not the start's), drawn after the gold and potion and before the monsters. Stepping on one adds 1 to attack or defence, up to 9; the player starts at 3 and 1, and damage uses them both ways. Picking things up is now part of the turn's first unit (in the level slice), after the healing, which freed room in the game slice. The status line is `HP12/12 $0000 )3 [1 DL 1`: the item glyphs label attack and defence. Seen tiles are remembered, but gold, potions and gear show as floor unless the player is in their room (PROOM, the player's room as a tile holds it); rooms never touch, so stepping into or out of one is always from or to a corridor, and that room is redrawn then. PROOM replaced the lit-rooms bits. Zero page was full: the generator's GROW, SROOM and TROOM now share bytes with LROW, DX and DY, used only in play, which made room for ATK, DEF and PROOM. MonRow now also returns the monster's kind and flags, so drawing a line with six monsters on it costs one bank switch each, not three; a worst-case line (all six monsters, the player and twelve things out of sight) is 22.3 ticks, and COMPOSE_TICKS is 25. The potion still restores full HP, not the table's 8. Balance for the dragon is M6's: a run to level 8 now ends with about attack 6-7 and defence 3-4.

**Options (prototype 3).** The title's second entry is an options page: display (scanlines or flicker, the kit's `KIT_DISPLAY_SWITCH`), sound on or off, the phosphor (by depth, or fixed green, amber or white) and walk speed (normal 14/6 frames, fast 10/3, slow 20/10). The colour switch at B/W pauses. Settings live in zero page ahead of the rooms' variables and last until power off; a SaveKey is not worth it yet.

**The ending and the difficulty switches (2026-12-01).** The dungeon is 9 levels. DLVL 1-7 are ordinary levels. DLVL 8 is the dragon's: its stairs down are guarded by the dragon. DLVL 9 is the treasure vault, a small level with the treasure and no stairs down. Taking the treasure turns the game round: each level now has up stairs (`<`) where the player came in, and the player climbs DLVL 9 to 1 and out. Every level is kept as it was left, each in its own cartridge RAM bank (bank = DEPTH, 1-9; about 30 banks are free), so dead monsters stay dead and taken gold stays taken. Climbing out with the treasure shows a win screen with the score; dying anywhere shows the tombstone with the score. The score is the gold, plus the treasure's worth if carried, plus a bonus for escaping. The console's two difficulty switches each also get a row on the options page, so they can be found and set without knowing the console (in an emulator they are just keys): SWITCH (the default: the console switch decides), NORMAL or HARD. Left at A or HARD: monsters hit 1 harder (prototype 5). Right at A or HARD: proposed, slow healing (1 HP every 16 turns, not 8). The options are in zero page, which is full, so they will be packed into one byte or moved to a cartridge RAM bank.

**The ending, as built (prototype 7, M6).** As decided above, with these changes. The stairs up `<` are on every level from the start, where the player came in (on level 1, the way out); without the treasure, fire on them is a wait and stepping on them says THE TREASURE IS BELOW. The dragon sleeps on level 8's stairs down, in their room's monster slot, with no random numbers drawn for it, so the rest of the level is as it would have been. Level 9 is an ordinary generated level with the treasure `*` where the stairs down would be. The treasure is worth 1,000 gold on pickup; the score is the gold, with no separate escape bonus. Each level lives in RAM bank DEPTH, with a record in row 11 of the bank: the six rooms (24 bytes), where the stairs down and up are, and the seed. Two generator units write and read it: Keep (when a level is made; 32.9 ticks, asks 35) and Load (when one is entered again; 25.7, asks 28). Entering a level made before puts the player on the stairs the way they came and redraws it as remembered; its monsters are where they were. The win screen is a second set of 11 template lines after the tombstone's (RST 3). The two difficulty settings are MONSTERS (LEFT SWITCH, NORMAL, HARD) and HEALING (RIGHT SWITCH, NORMAL, SLOW), each a byte beside the other settings; zero page paid for them by moving the level seed into the record and sharing GI with ATTN. Composing the screen's lines and all the text moved to a new slice 6, which left slice 3 with over 800 bytes free.

**Balance (prototype 7).** With a fixed 12 HP no simulated game reached the treasure: zombies on level 5 and the dragon killed every one. Whole games in `tools/rules.py` with a bot (fight what is in sight, take what is in the room, rest below 60% HP, rest to full before the dragon) chose the numbers: each kill adds to the most HP and to HP, 1 for a rat or kobold, 2 for a snake or orc, 3 for a zombie (`MON_GAIN`, 99 at most), and the dragon is 35 HP, attack 6, defence 2, down from 40/7/3. The bot then wins about 1 game in 5, and the dragon is what kills it most. A player who hunts for gear does better. Every bot that took the treasure got out: the climb is easy, which M7 may change.

**The dead rise (prototype 8, M7).** The climb back was too easy: every simulated bot that took the treasure got out, because the hero is strong by then and ordinary monsters only feed its HP. Now, with the treasure, every level entered again stirs (the generator's Stir unit, one monster place a unit, after Load): every monster on it wakes, and each empty place, except the room the player comes in to, has a chance of 4 in 8 of a wraith `W` (11 HP, attack 8, defence 2), awake, at a random tile of its room unless another monster stands there. Wraiths are worth no HP, so the climb can't be farmed, and they appear nowhere else. Climbing says YOU CLIMB. THE DEAD RISE. In simulation about 3 in 10 bots that took the treasure now die on the way up. To make room, the monsters' turn moved out of the level slice into a slice of its own (slice 7), with the random-number routine shared as a macro (`rand.inc`), so both slices have the very same one; the level slice went from 16 bytes free to over 850.

**The world (decided 2026-12-01, to build next).** Every floor is already new each game, but nothing is a *place*. The title becomes a world map, a 96 by 80 dot picture drawn like a Tolkien chart, with names in text: three regions, getting harder (a green vale, amber hills, a red dark realm), two dungeons in each, each with its own name, length (4 to 6 floors), mix of monsters and guardian at the bottom, and a fixed layout from its own seed, so each is the same place every visit (the fights still vary). One hero for the whole world: HP, sword and armour carry from dungeon to dungeon, and death ends the adventure; the map marks the dungeons conquered. Beyond them is the Phosphor Deep itself, the game as it is now (nine floors, new every time, the dragon, the treasure and the climb), which opens only once some of the others are done. Progress lasts until the power goes off. No bigger cartridge is needed: 32K with three slices still empty, and 21 RAM banks free. Still to settle: the names, the guardians, how many conquered dungeons open the Deep, and what happens to HP between dungeons.

**The world, as built (prototype 9, M8).** A new adventure opens on the world map (RST 4 of the game's room): a 96 by 54 dot chart (`tools/mkmap.py`) drawn a row a unit by the world slice (8), the chosen dungeon's mark blinking, a flag on each conquered one, four lines of text under it (the screens slice, 9). Six lesser dungeons, each the same place every visit (floors from fixed seeds, `mkdata.FLOOR_SEEDS`; the random numbers stirred again once a floor is made, so fights vary), 4-6 floors, a guardian asleep on the shard, its region's risen dead on the climb out. The Phosphor Deep opens at four shards. Conquering a dungeon heals the hero and shows a password (`tools/password.py`: 8 letters, 40 bits, keyed and chained), which CONTINUE, a new title entry and room 3, reads back. Passwords hold the conquests, most HP, attack, defence and gold, not the Deep.

**Balance (prototype 9).** Tuned by simulating whole campaigns (the six dungeons in the road's order, then the Deep; a death a retry from the last password; a bot that fights what it sees, takes what is in its room, rests below 60% and to full before a guardian). With prototype 7's rules every hero won: HP grew to 99 from ordinary kills, the fixed floors held 14 swords and 9 armour, and nothing past the zombie could hurt a hero with defence 5. Now growth is steady and does not depend on what a floor happens to hold: each shard adds 1 to attack and defence, guardians add HP (3, 3, 4, 4, 5, 5), ordinary kills add nothing, and swords and armour are 1 in 8 a floor. Two monsters join for the Ember Waste and the Deep, the bugbear (20/8/3) and the hellhound (18/9/3), and the guardians, the risen and the dragon (42/13/4) are matched to the hero expected at each. The bot's first try at a dungeon now succeeds 9 times in 10 in the vale and the Copper Mine, 3 in 4 at the Goblin Warren and the Black Keep, 6 in 10 at the Ash Crypt, and 3 in 10 in the Deep; heroes reach the Deep at about 36 HP, attack 9, defence 8.

**Colour (prototype 10, 2026-12-28).** The whole screen had one colour, by depth. Michael asked for the words to stand apart from the map, and chose the scheme: the map by depth and danger, white for what happened, yellow for what the stick and fire do. It is the scheme of the Hands-on labs, with the kit's `KIT_ROW_COLOUR`: a row of dots has one colour, all the way across, from a table of 80 in RAM bank 10. `tools/mkrows.py` lists the colours of every screen; `Paint` (`deep.inc`) works out which list is wanted once a frame and asks the kit for it when it changes, about 20 ticks in one frame. A message is yellow if it names fire or a switch (`mkdata.DOES`). The status line turns red when three times the HP is no more than the most HP. On the world map the chart is green, as its regions run across it, and the region's and dungeon's names have the region's colour. A monster can't have a colour of its own, as it shares its rows with the floor. PHOSPHOR in OPTIONS still gives one colour for everything, now on the title too, which used to keep the last floor's. It cost one byte of zero page, and slice 10. The new kit puts dots out more slowly, so a row of a blinking mark now asks for 18 ticks, not 17. `tests/colours.py` checks it all.

**A report for every hero (prototype 11, 2026-12-28).** Right at the tombstone or the win, or fire again on the map with a password up, opens a page (room 4, slices 11 and 12) that draws the report's link as a QR code: version 7, level L, 45 squares, in the kit's place, with the steady 48-dot sprite loop. `tools/report.py` says what each byte of the link is. RAM bank 11 holds a log, written as the game goes: turns, kills, potions, the lowest HP, the floors' seeds, each dungeon conquered, the last password. The rest is worked out when the code is asked for. The link carries seeds and not maps, since the page can make a floor from its seed as the cartridge does. Of every floor of the last dungeon it says which rooms and which corridor tiles were seen (Michael asked for the whole way, 2026-12-28). Nine floors of the Deep do not fit that way, so there it sends every other corridor tile and the page fills in the rest. The steps themselves would be 90 to 1,000 bytes, and there is room for 95. Making the code takes 90 to 120 frames, a piece a frame; `tests/reports.py` times each piece against what it asks for. The password is now made in a frame of its own, because with the log and the colours the frame of conquering a dungeon ran to 280 lines. The rules have an edition number (`report.EDITIONS`): change a rule, a monster or a fixed floor, and `make` stops until there is a new edition and the page has it.

- **Cartridge: 8K F8 with SuperChip** (8K ROM, 128 bytes extra RAM, no ARM). 16K F6SC is the fallback if ROM runs out. E7 and 3E+ are dropped.
- **Kernel: pair tables, no pixel buffer.** Every pair of glyphs is pre-drawn in ROM. Each text row is the classic 6-pointer score loop, with pointers set during the 2 blank lines between rows. The same kernel sits at the same address in both banks, so switching bank between rows switches glyph set: bank 1 = map glyphs, bank 0 = status digits and messages.
- **Screen: 16 rows x 12 columns.** 1 message row, 13 map rows, 2 status rows. 3x5 glyphs, each glyph row 2 scanlines tall. Colour per row, set at runtime.
- **Map storage: Rogue's own structure.** Room rectangles and corridors rebuilt from the level seed, no 32x24 tile array. Rooms are sized to fit the window.
- **Fog: lit rooms.** A room is revealed whole when entered (1 bit per room); a corridor is revealed as you walk it (1 bit per corridor).
- **Text: pre-drawn messages.** No letter font in ROM; tools/mkfont.py draws each 12-character message into a 30-byte bitmap.
- **Glyph limit: 16 per set, 252 pairs.** Four self-pairs are left out (@@, >>, DD, ++). Map set: blank . # - | + > @ $ ! ) [ r k o D.
- **Feedback for depth:** map colour shifts green to amber to red as you descend; a falling stairs jingle, one note lower per level; heartbeat tick at low HP. HP is your life: permadeath, no lives, tombstone screen with depth and gold.
- **M0 done:** m0/m0.asm builds to an 8K ROM that Stella detects as F8SC. It keeps exactly 262 lines and matches the expected picture pixel for pixel (tools/verify_m0.py).

## Overview and goals

- **Look:** monochrome phosphor green (or amber), tiny 3x5 glyphs, a message line and a status line, like a cheap terminal. Rough and functional, not polished.
- **Feel:** classic Rogue/NetHack loop. One move per press, bump to attack, unknown map revealed as you walk, one-way descent through the levels.
- **Scope:** a "microrogue": 8 to 10 levels, about 6 monster types, 4 item types, no item identification or hunger.
- **Tech:** hand-written 6502 assembly (DASM), no batari Basic. Developed and tested in Stella, then optionally run on real hardware through a flash cart.
- **Non-goals:** a faithful NetHack port, save games, multiplayer, sound beyond a few beeps.

The first question for each section below is whether the 2600 can do it, and where it can't, the spec says what it does instead.

## What the display can really do

A full 96-pixel-wide glyph grid (your 96x80 idea) is not reachable with real letters, but a 12-column grid of tiny 4-pixel cells is. The 2600 has no framebuffer, so every glyph has to be fed to the video chip scanline by scanline.

| Approach | Columns | Glyph size | Verdict |
| --- | --- | --- | --- |
| 8-pixel glyphs, 48-pixel sprite trick | 6 | 8x8 | Easy and readable, but a 6-wide map is too small to explore |
| 4-pixel cells (3x5 font), 48-pixel sprite trick | 12 | 3x5 | **Chosen.** Readable letters, 12-column map, fully custom glyphs |
| Asymmetric playfield only | 10 | 3x5, very chunky | Works for walls, too coarse for readable letters |
| Playfield for walls, sprites for monsters | 40 wall cells | Not ASCII | Fallback look if the glyph kernel fails |

The chosen mode uses the two player sprites repeated three times each (the "48-pixel" trick), which gives 48 individually controllable pixels per scanline. Split into 4-pixel cells, that is 12 glyphs per line. Each glyph uses 3 pixels plus 1 pixel of spacing.

The 48 pixels sit in the middle of a 160-pixel line. The unused left and right margins are free for playfield decoration such as a border, and are drawn with the playfield registers.

**Honest expectation:** the playfield and player registers cannot be driven to show a unique glyph in every 8-pixel slot across the full 160 pixels. 12 columns is the practical limit for readable letters. If more map width is needed, the dungeon scrolls under a 12-column window.

## Hardware budget

The CPU is a 6507 (a 6502 variant) at about 1.19 MHz. A stock cartridge adds nothing but ROM, so the real question is how much cartridge RAM the design needs.

| Resource | Stock | Notes |
| --- | --- | --- |
| CPU time per frame (NTSC) | 262 lines x 76 cycles, about 19,900 cycles | The 192-line display kernel uses nearly all of its own lines |
| Free CPU per frame | About 67 lines, roughly 5,000 cycles | Vertical blank plus overscan, where all game logic runs |
| Console RAM | 128 bytes | Shared with the stack and all variables |
| ROM | 4 KB unbanked | 8 KB, 16 KB and more via bank switching |

**Mapper options.** The choice sets how the kernel is built, so it is decided in milestone 0.

| Option | Cart RAM | Effect on the design |
| --- | --- | --- |
| F8SC or F6SC (SuperChip) | 128 bytes | Forces the "lookup kernel" below, where the map is read straight from a packed array during the scanline |
| E7 (M-Network) | About 2 KB | Allows a fully pre-rendered screen buffer; much simpler kernel |
| 3E+ | Large, flexible | Most freedom, but real-hardware support depends on the flash cart |

**Recommendation:** target a mapper with roughly 1 KB or more of cart RAM and the buffered kernel, because it moves the hard work out of the timing-critical scanline loop. I have not verified exact RAM addresses or emulator support for each mapper, so confirm them in the Stella cartridge documentation before committing.

## Screen layout and kernel

The screen is 16 text rows of 12 columns. Each glyph pixel row is drawn on 2 scanlines, so a 5-row glyph takes 10 scanlines plus 2 blank, which is 12 scanlines per text row and 192 lines in total.

```text
row  0  |MSG LINE 1   |   message (scrolls, 12 chars)
row  1  |MSG LINE 2   |
row  2  |#########....|
row  3  |#.....r...#..|
  ...      12 x 12 map window
row 13  |.>.....$...@.|
row 14  |HP 14/20 D3  |   status
row 15  |AT 4 DF 2 G12|
```

**Buffered kernel (recommended).**

1. During vertical blank and overscan, a render routine turns the map window (12 x 12 tile IDs) into pixel bytes in cart RAM: 6 bytes per scanline, 60 distinct glyph lines for the map.
2. The display kernel, one scanline at a time, reads 6 bytes from RAM through zero-page pointers and writes them to the two player graphics registers at fixed cycle counts (the standard 48-pixel loop).
3. Rendering only runs when something changed (a turn was taken), so most frames skip it.

**Lookup kernel (fallback for 128 bytes of RAM).** Pairs of 4-bit tile IDs are packed into one byte, and a 256-entry table per glyph row returns the combined 8 pixels of two adjacent glyphs. The kernel does 6 table lookups per scanline pair. This is the highest-risk code in the project because the cycle count per line is very tight.

**Text rows (message and status).** These use 6-bit character codes (letters, digits, punctuation), so the pair-table trick does not apply. Text rows are pre-rendered into the same RAM buffer during vertical blank, which is cheap because there are only 4 text rows.

**Colour.** Colour is per scanline, not per glyph, so each text row gets one colour: green for the map, amber for the status, white for the message. The B/W switch can drop to a single grey ramp.

## Glyphs and rendering

Map tiles fit in 4 bits, so there are exactly 16 map glyphs. Text uses a separate 3x5 font of about 45 characters (A-Z, 0-9, a few symbols).

| ID | Glyph | Meaning | ID | Glyph | Meaning |
| --- | --- | --- | --- | --- | --- |
| 0 | blank | Unknown / unseen | 8 | `)` | Weapon |
| 1 | `.` | Floor | 9 | `[` | Armour |
| 2 | `#` | Wall | 10 | `r` | Rat |
| 3 | `+` | Closed door | 11 | `k` | Kobold |
| 4 | `>` | Stairs down | 12 | `o` | Orc |
| 5 | `@` | Player | 13 | `S` | Snake |
| 6 | `$` | Gold | 14 | `Z` | Zombie |
| 7 | `!` | Potion | 15 | `D` | Dragon (final boss) |

Opening a door by bumping it turns it into floor (an open door needs no extra glyph). The stairs up `<` are where the player came in; they lead up only with the treasure.

**Pipeline each turn:**

1. Input handler moves the player or attacks.
2. Monsters move or attack.
3. Field-of-view update marks cells seen.
4. Render: crop the 12 x 12 window around the player, substitute entity glyphs over terrain, then expand tile IDs into pixel bytes in the screen buffer.
5. The next frames display the buffer unchanged until the next turn.

## Game design

The game is a descent through 8 levels to a dragon, past it to the treasure on level 9, and the climb back out, with permadeath and a fresh dungeon every run.

**Dungeon generation.** Each level is 32 x 24 tiles, stored at 4 bits per tile (384 bytes). The generator is seeded from a frame counter sampled when the player first presses fire, so no real random source is needed.

1. Divide the level into a 3 x 2 grid of cells.
2. Place one random-sized room in each cell.
3. Connect neighbouring rooms with L-shaped corridors, then add a door where a corridor meets a room.
4. Place the stairs in a random room away from the start, then scatter monsters, gold and items.

PRNG: an 8-bit linear feedback shift register (LFSR), about 10 bytes of code.

**Fog of war.** A tile within 3 cells of the player becomes "seen". Seen tiles are remembered as terrain only, and monsters and items are shown only while in view. This needs one extra bit per tile (96 bytes).

**Combat.** Bump to attack. Damage is attack minus defence plus a random 0 to 2, minimum 1. No misses, to keep the code small.

| Monster | HP | Attack | Defence | Appears |
| --- | --- | --- | --- | --- |
| Rat `r` | 3 | 1 | 0 | Levels 1-3 |
| Kobold `k` | 5 | 2 | 0 | Levels 1-4 |
| Snake `S` | 6 | 3 | 1 | Levels 3-6 |
| Orc `o` | 10 | 4 | 1 | Levels 4-7 |
| Zombie `Z` | 16 | 4 | 2 | Levels 5-8 |
| Dragon `D` | 42 | 13 | 4 | The Deep's floor 8 only, asleep on the stairs down |
| Wraith `W` | 12 | 11 | 3 | Only on the way back up out of the Deep |

These numbers are a starting point for playtesting, not tuned values.

**Items.** Gold `$` adds to the score. A potion `!` heals 8 HP. A weapon `)` raises attack by 1, and armour `[` raises defence by 1. Items are used on pickup, so there is no inventory screen.

**Win and lose.** Kill the dragon on level 8, take the treasure on level 9, and climb back out of level 1: the game shows a win screen with the gold. At 0 HP it shows the tombstone with depth and gold, and fire restarts. See the ending's decisions above.

## Controls

Everything works on a single joystick and the console switches, so no keyboard is needed.

| Input | Action |
| --- | --- |
| Joystick direction | Move one tile, or attack if a monster is there; auto-repeat after a short hold (about 10 frames) |
| Fire, no direction | Context action: take the stairs down, or up with the treasure; otherwise wait one turn |
| Fire + direction | Search the adjacent tile for hidden doors (stretch goal) |
| Game Reset | Start a new game |
| Game Select | Re-show the last 2 messages |
| B/W switch | Toggle green or amber phosphor |
| Left difficulty switch | A = monsters hit 1 harder, B = normal (or the MONSTERS option) |
| Right difficulty switch | A = healing every 16 turns, B = every 8 (or the HEALING option) |

## Data and memory map

The design needs about 1 KB of cart RAM, which rules out a 128-byte SuperChip for the buffered kernel and points to a roughly 2 KB mapper.

| Data | Where | Bytes | Notes |
| --- | --- | --- | --- |
| Level tiles, 32 x 24 | Cart RAM | 384 | 4 bits per tile |
| Seen flags | Cart RAM | 96 | 1 bit per tile |
| Screen buffer, map rows | Cart RAM | 360 | 12 rows x 5 lines x 6 bytes |
| Screen buffer, text rows | Cart RAM | 120 | 4 rows x 5 lines x 6 bytes |
| Monster table | Cart RAM | 40 | 8 monsters x (x, y, type, HP, flags) |
| Message buffer | Cart RAM | 24 | 2 lines x 12 characters |
| Player stats, PRNG, kernel pointers, temporaries | Console RAM | Under 80 | Leaves room for the stack |

**Total cart RAM: about 1,024 bytes.** If that is too much, storing terrain at 2 bits per tile (floor, wall, door, stairs) and keeping items in a short list saves about 190 bytes.

**ROM (estimate, 8 KB to 16 KB).**

- Glyph tables: 16 map glyphs and about 45 text glyphs at 5 bytes each, a few hundred bytes.
- Kernel and render code: about 1 KB.
- Generator, monster AI, combat and messages: 3 to 5 KB, with text strings the largest part.

## Frame timing (NTSC)

A turn-based game fits comfortably, because the heavy work runs only on frames where a turn was taken and the free budget is about 5,000 cycles per frame. These are my rough estimates, to be replaced by cycle counts from the Stella debugger.

| Task | Estimated cycles | Runs |
| --- | --- | --- |
| Read input, update PRNG | 150 | Every frame |
| Move player, bump checks | 300 | On a turn |
| Move up to 8 monsters (simple chase) | 1,500 | On a turn |
| Field of view (radius 3 square) | 800 | On a turn |
| Crop window and render map buffer (360 bytes) | 3,000 | On a turn |
| Render 4 text rows (120 bytes) | 1,000 | When text changes |
| Level generation | Roughly 50,000 to 100,000 | Once per level, spread over several frames behind a "descending" screen |

A full turn costs about 6,750 cycles, roughly a third over one frame's free budget, so the render step is allowed to spill into a second frame. Because the game is turn-based, nobody sees the extra frame.

PAL consoles have about 312 lines, so more free time per frame and a taller screen. Target NTSC first and add PAL by changing the line counts.

## Toolchain and testing

- **Assembler:** DASM, the standard 2600 assembler, with the usual `vcs.h` and `macro.h` headers.
- **Emulator and debugger:** Stella. Its debugger shows scanline, cycle count and TIA registers, which is essential for the kernel.
- **Glyph and map editing:** a small script (Python is fine) that turns a text file of 3x5 glyph drawings into assembly `.byte` tables, so the font stays readable.
- **Level generator prototype:** write the dungeon generator first in Python to tune room sizes, then port it to assembly with the same algorithm.
- **Build:** a Makefile running DASM to produce a `.bin` ROM for Stella.
- **Real hardware (optional):** a flash cartridge such as a Harmony or UnoCart. Check that your chosen mapper is supported before buying one.

**Testing checklist.** Check scanline count is exactly 262 on every frame, no flicker or rolling picture, the glyph edges are clean, and the game returns correctly after each turn type (move, bump, door, stairs, death).

## Milestones

Each milestone ends in something you can see running in Stella, and milestone 0 decides whether the rest is worth building.

1. **M0, kernel proof.** A static 12 x 16 grid of hard-coded glyphs, rock steady at 262 lines. Decide the mapper here. If this fails, fall back to the playfield-plus-sprites look.
2. **M1, text and status.** The 3x5 font, a status line and a message line, with colour per row.
3. **M2, map and movement.** A 32 x 24 test level, a scrolling 12 x 12 window, joystick movement, walls block, doors open.
4. **M3, generator.** Random rooms and corridors, stairs, and a new level on descent. *Done in prototype 4.*
5. **M4, monsters and combat.** The monster table, simple chase AI, bump combat, death screen. *Done in prototype 5.*
6. **M5, items and fog.** Gold, potions, gear, field of view and remembered tiles. *Done in prototype 6.*
7. **M6, the ending.** The dragon on level 8, the treasure vault on level 9, kept levels and up stairs for the climb out, the win screen and the score, and the difficulty switches on the options page. *Done in prototype 7.*
8. **M7, polish.** A harder climb back (the dead rise) and room to grow. *Done in prototype 8.* Then a few beeps and tuning of numbers.
9. **M8, the world.** The world map as the title, three regions of two fixed dungeons, one hero, and the Phosphor Deep opening last. Then the manuals.
10. **Stretch.** PAL build, hidden doors and searching, more monster types, a high-score screen.

## Risks and open questions

| Risk | Impact | Mitigation |
| --- | --- | --- |
| 12-column kernel timing does not fit in 76 cycles per line | Blocks the whole design | M0 proof first; fall back to the playfield-plus-sprites look |
| Cart RAM needs exceed the chosen mapper | Forces a smaller map | Pack terrain to 2 bits; cut the map to 24 x 16 |
| Glyphs unreadable at 3 x 5 on a real CRT | Looks bad | Test on a CRT or filter early; try a 3 x 6 font |
| Level generation takes too long | Visible stall | Spread over frames behind a "descending" screen |
| Flash cart does not support the chosen mapper | No real-hardware test | Check support before building around a mapper |

**Open questions for you:**

- Real hardware or emulator only? That decides whether the mapper must be one your flash cart supports.
- Green, amber, or both as the phosphor colour?
- Is a 12-column map window acceptable, or is the 6-column 8x8 glyph mode (bigger letters, smaller map) worth considering?

The figures in this spec (cycle counts, RAM sizes, mapper details) are my estimates from general 2600 knowledge. Check them against Stella's documentation and the AtariAge programming guides before treating them as fixed.
