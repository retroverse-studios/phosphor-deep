# Phosphor Deep

*A roguelike for the Atari 2600.*

**Play it in the browser, and download the ROM: <https://phosphor-deep.retroverse.studio>**

A turn-based dungeon in green phosphor text, written in 6502 assembly with no processor in the cartridge. Each move is one press of the stick. A room appears whole when you step into it, corridors appear as you walk them, monsters come after you, and the screen turns from green to amber to red as you go deeper.

**Status, 2026-12-01: prototype 8 (M7).** The game can be won, and the way out is now a fight. The dragon sleeps on the stairs down of level 8; below it, on level 9, is the treasure. Take it and climb back up through every level as you left it, to the stairs up `<` where you came in, and out of level 1 for the win screen. But the dead rise: with the treasure, every level you climb into wakes, and wraiths `W` come for you. Each kill makes you tougher (more maximum HP, more for tougher monsters; nothing for a wraith). The options page has MONSTERS and HEALING settings that stand in for the console's difficulty switches. Next (M8): a world map, with six fixed dungeons in three regions and the Phosphor Deep opening last.

## Build and play

Needs dasm, Python 3 with Pillow, and Stella.

```
make            build/phosphor-deep.bin, 32K, cartridge type 3E
make run        play it in Stella
make test       the level, monster and options tests
```

| Control | What it does |
| --- | --- |
| Stick | Move one square, diagonals too. Held, it repeats. Into a monster: attack it |
| Fire | Go down the stairs on `>`; up the stairs on `<` once you have the treasure; anywhere else, wait a turn. After death or the win, a new game |
| RESET | A new game |
| SELECT | Back to the title |
| Colour switch at B/W | Pause |
| Left difficulty at A | Monsters hit 1 harder (or OPTIONS, MONSTERS) |
| Right difficulty at A | Healing every 16 turns, not 8 (or OPTIONS, HEALING) |

The title's second entry, OPTIONS, sets the display (scanlines or flicker), the sound (on or off), the phosphor (by depth, or always green, amber or white) and how fast a held stick walks (normal, fast, slow). Up and down choose, left and right change, fire goes back. The settings last until the power goes off.

In Stella: arrow keys, Space for fire, F2 for RESET, F1 for SELECT, F4 for the colour switch.

The picture does not flicker, unless you choose it. Each row of dots is two scanlines: the top one shows the even 8-dot strips and the bottom one the odd strips, on every frame. Each dot is one scanline tall with a dark line under it, like a terminal, and pairs of letters sit a scanline apart in turn. FLICKER in OPTIONS draws half the strips a frame instead, at 30 Hz, each dot two scanlines tall; turn on Stella's phosphor mode for it. Both come from the lab kit (`KIT_DISPLAY_SWITCH`). `m1/` is the test that compared the two.

## What is here

| Path | What |
| --- | --- |
| `MANUAL.md` | The player's manual: the story, the world map, every control, the dungeons, passwords and hints |
| `src/` | The game: `rooms/deep.inc` is the game itself, `cart_fixed.inc` the routines that reach the level in cartridge RAM |
| `kit/` | A copy of the lab kit (from `atari-lab-kit`), which gives the 96 by 80 picture, the text, the menu and the frame. Never edit it here |
| `src/rooms/gen.inc` | The level slice: the dungeon generator, and the stirring of a level climbed back into |
| `src/rooms/turn.inc` | The turn's slice: the monsters' turn after each of yours |
| `src/rooms/rand.inc` | The random numbers, one routine shared by the two slices that draw them |
| `src/rooms/text.inc` | The text slice: each line of the screen put together, and the messages, status line, tombstone and win screen |
| `tools/gen.py` | The generator in Python: the model the cartridge's follows draw for draw. `python3 tools/gen.py SEED [DEPTH]` prints a level |
| `tools/rules.py` | The rules in Python: moves, fights, picking things up, the monsters' turn. The cartridge follows it draw for draw |
| `tools/mkdata.py` | The terrain, monsters (and what each kill is worth), message, tombstone and win-screen templates, status line and font tables |
| `tools/screen_text.py` | Reads the screen back as text from screenshots |
| `tests/walk.py` | Plays a list of moves headless and prints the screen after each |
| `tests/levels.py` | Every seed's level can be walked to the stairs; the cartridge's levels, monsters and level records match the model tile for tile; the dragon and the treasure where they belong |
| `tests/monsters.py` | Plays hundreds of turns beside the rules model, comparing after every one; death and the tombstone; the whole ending (down to the treasure, up through every kept level, the win screen); gear; the slowest screen line; both difficulty settings |
| `tests/options.py` | The options page, and what each setting does in the game, pause included |
| `tools/shots.py` | Makes the landing page's screenshots (`docs/img/`) by playing the cartridge headless |
| `index.html`, `play/`, `downloads/` | The landing page, the web player (Stellerator, from 6502.ts) and the released ROM |
| `m0/` | The first display experiment: 12 columns, no flicker, 8K + SuperChip |
| `m1/` | The flicker test: the same screen with 30 Hz flicker and with scanlines, fire to switch (`make run-m1`) |
| `Phosphor Deep Spec.md` | The design, the decisions, and what is still open |

## Credits

The roguelike is Rogue's, by Michael Toy, Glenn Wichman and Ken Arnold (1980): the screen, the lit rooms and dark corridors, the doorway rule, the tombstone, and going down for a prize then carrying it back up. NetHack, by the NetHack DevTeam (1987), grown from Jay Fenlason's Hack (1982) and Andries Brouwer's work on it, gave two more ideas: monsters that share a letter with their kind, and a way home with the prize that is harder than the way down. Neither has any connection with this project; `MANUAL.md` section 20 says more. The 96 by 80 picture and the lab kit come from [B3/S23](https://github.com/retroverse-studios/b3s23) and [Hands-on AI Lab](https://github.com/retroverse-studios/hands-on-ai-lab), through [atari-lab-kit](https://github.com/retroverse-studios/atari-lab-kit).

The code, the tools that check it and the documents were written with generative AI under Michael Borck's direction.

## Licence

Code and ROM: MIT (`LICENSE`). Documents and the landing page: CC BY-NC-SA 4.0 (`LICENSE-DOCS`). The emulator in `play/` is Stellerator, under its own MIT licence (`play/LICENSE-stellerator.md`).
