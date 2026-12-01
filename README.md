# Phosphor Deep

*A roguelike for the Atari 2600.*

**Play it in the browser, and download the ROM: <https://phosphor-deep.retroverse.studio>**

A turn-based dungeon in green phosphor text, written in 6502 assembly with no processor in the cartridge. Each move is one press of the stick. A room appears whole when you step into it, corridors appear as you walk them, monsters come after you, and the screen turns from green to amber to red as you go deeper.

**Status, 2026-12-01: prototype 6 (M5).** Swords `)` and armour `[` to find: each adds 1 to attack or defence, up to 9, and the status line shows both. Gold, potions and gear show only while you are in their room. Under that, prototype 5's monsters and combat (rats, kobolds, snakes, orcs and zombies that wake when they see you, chase you and hit back, and a tombstone at 0 HP), a new random level on every floor, lit rooms, messages and an options page. Still to come (M6): the dragon on level 8, the treasure under it and the climb back out, and the difficulty switches on the options page.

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
| Fire | Go down the stairs, when standing on `>`; anywhere else, wait a turn. After death, a new game |
| RESET | A new game |
| SELECT | Back to the title |
| Colour switch at B/W | Pause |
| Left difficulty at A | Monsters hit 1 harder |

The title's second entry, OPTIONS, sets the display (scanlines or flicker), the sound (on or off), the phosphor (by depth, or always green, amber or white) and how fast a held stick walks (normal, fast, slow). Up and down choose, left and right change, fire goes back. The settings last until the power goes off.

In Stella: arrow keys, Space for fire, F2 for RESET, F1 for SELECT, F4 for the colour switch.

The picture does not flicker, unless you choose it. Each row of dots is two scanlines: the top one shows the even 8-dot strips and the bottom one the odd strips, on every frame. Each dot is one scanline tall with a dark line under it, like a terminal, and pairs of letters sit a scanline apart in turn. FLICKER in OPTIONS draws half the strips a frame instead, at 30 Hz, each dot two scanlines tall; turn on Stella's phosphor mode for it. Both come from the lab kit (`KIT_DISPLAY_SWITCH`). `m1/` is the test that compared the two.

## What is here

| Path | What |
| --- | --- |
| `src/` | The game: `rooms/deep.inc` is the game itself, `cart_fixed.inc` the routines that reach the level in cartridge RAM |
| `kit/` | A copy of the lab kit (from `atari-lab-kit`), which gives the 96 by 80 picture, the text, the menu and the frame. Never edit it here |
| `src/rooms/gen.inc`, `src/rooms/turn.inc` | The level slice: the dungeon generator, and the monsters' turn after each of yours |
| `tools/gen.py` | The generator in Python: the model the cartridge's follows draw for draw. `python3 tools/gen.py SEED [DEPTH]` prints a level |
| `tools/rules.py` | The rules in Python: moves, fights, picking things up, the monsters' turn. The cartridge follows it draw for draw |
| `tools/mkdata.py` | The terrain, monsters, message and tombstone templates, status line and font tables |
| `tools/screen_text.py` | Reads the screen back as text from screenshots |
| `tests/walk.py` | Plays a list of moves headless and prints the screen after each |
| `tests/levels.py` | Every seed's level can be walked to the stairs; the cartridge's levels and monsters match the model tile for tile |
| `tests/monsters.py` | Plays hundreds of turns beside the rules model, comparing after every one; death and the tombstone; gear; the slowest screen line; the difficulty switch |
| `tests/options.py` | The options page, and what each setting does in the game, pause included |
| `tools/shots.py` | Makes the landing page's screenshots (`docs/img/`) by playing the cartridge headless |
| `index.html`, `play/`, `downloads/` | The landing page, the web player (Stellerator, from 6502.ts) and the released ROM |
| `m0/` | The first display experiment: 12 columns, no flicker, 8K + SuperChip |
| `m1/` | The flicker test: the same screen with 30 Hz flicker and with scanlines, fire to switch (`make run-m1`) |
| `Phosphor Deep Spec.md` | The design, the decisions, and what is still open |

## Credits

The roguelike is Rogue's, by Michael Toy, Glenn Wichman and Ken Arnold (1980). The 96 by 80 picture and the lab kit come from [B3/S23](https://github.com/retroverse-studios/b3s23) and [Hands-on AI Lab](https://github.com/retroverse-studios/hands-on-ai-lab), through [atari-lab-kit](https://github.com/retroverse-studios/atari-lab-kit).

The code, the tools that check it and the documents were written with generative AI under Michael Borck's direction.

## Licence

Code and ROM: MIT (`LICENSE`). Documents and the landing page: CC BY-NC-SA 4.0 (`LICENSE-DOCS`). The emulator in `play/` is Stellerator, under its own MIT licence (`play/LICENSE-stellerator.md`).
