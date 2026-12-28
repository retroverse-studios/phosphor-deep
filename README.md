# Phosphor Deep

*A roguelike for the Atari 2600.*

**Play it in the browser, and download the ROM: <https://phosphor-deep.retroverse.studio>**

A turn-based dungeon in glowing text, written in 6502 assembly with no processor in the cartridge. Each move is one press of the stick. A room appears whole when you step into it, corridors appear as you walk them, monsters come after you, and the map turns from green to amber to red as you go deeper. White says what happened, yellow what you can do, and your own line turns red when you are near death.

**Status, 2026-12-28: prototype 11, a report for every hero.** New in this build: at the tombstone or the win, push right and the cartridge draws a QR code. Point a phone at it, and [your hero's gravestone opens](https://reports.retroverse.studio/phosphor-deep/samples.html), with every floor of the dungeon as they had seen it. The rules are the same as in prototype 10, which brought the colours. A new adventure opens on a map of the land, drawn in dots: three regions, two dungeons in each, and the Phosphor Deep. Each lesser dungeon is the same place every visit, with its guardian asleep on a shard at the bottom; take the shard (a point of attack and one of defence) and fight your way back up past its risen dead. Home again, the map gives you a password, and CONTINUE on the title takes it back. Four shards open the Deep: nine floors, new every time, the dragon, the Phosphor, and the wraiths on the climb. The balance comes from simulating whole campaigns. `MANUAL.md` is the player's manual.

## Build and play

Needs dasm, Python 3 with Pillow, and Stella.

```
make            build/phosphor-deep.bin, 32K, cartridge type 3E
make run        play it in Stella
make test       the level, monster, options, colour and report tests
```

| Control | What it does |
| --- | --- |
| Stick | On the map, choose a dungeon. In a dungeon, move one square, diagonals too. Held, it repeats. Into a monster: attack it |
| Fire | On the map, go into the dungeon chosen. In a dungeon: down the stairs on `>`; up the stairs on `<` once you have its prize; anywhere else, wait a turn. After death or the win, a new adventure |
| Right, after death or the win | The report's code. On the map, fire on a conquered dungeon shows its password, and fire again the code |
| RESET | A new game |
| SELECT | Back to the title |
| Colour switch at B/W | Pause |
| Left difficulty at A | Monsters hit 1 harder (or OPTIONS, MONSTERS) |
| Right difficulty at A | Healing every 16 turns, not 8 (or OPTIONS, HEALING) |

The title's second entry, OPTIONS, sets the display (scanlines or flicker), the sound (on or off), the phosphor (colours by depth, or the whole screen always green, amber or white) and how fast a held stick walks (normal, fast, slow). Up and down choose, left and right change, fire goes back. The settings last until the power goes off.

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
| `src/rooms/world.inc`, `src/rooms/screens.inc` | The world map's chart and passwords; the map's and the CONTINUE screen's lines |
| `tools/mkmap.py`, `tools/password.py` | The chart, drawn a dot at a time; passwords, the model the cartridge follows |
| `src/rooms/code.inc`, `src/rooms/pack.inc` | The report's code: the page that draws it, and what goes into it |
| `tools/report.py`, `tools/qr.py`, `tools/send.py` | What the link of a report holds, for its [report page](https://reports.retroverse.studio/phosphor-deep/samples.html), and the edition of the rules; the QR code, the model the cartridge follows |
| `tools/campaign.py` | Plays whole adventures by the rules, for the reports, their test and the book |
| `heroes.html`, `heroes.css`, `print/` | [*Eight Heroes*](https://phosphor-deep.retroverse.studio/heroes.html), a book of simulated adventures to learn from. Made by `tools/study.py` and `tools/eight.py` in the [reports](https://github.com/retroverse-studios/reports) repo; do not edit it here |
| `src/rooms/text.inc` | The text slice: each line of the screen put together, and the messages, status line, tombstone and win screen |
| `tools/gen.py` | The generator in Python: the model the cartridge's follows draw for draw. `python3 tools/gen.py SEED [DEPTH]` prints a level |
| `tools/rules.py` | The rules in Python: moves, fights, picking things up, the monsters' turn. The cartridge follows it draw for draw |
| `tools/mkdata.py` | The terrain, monsters (and what each kill is worth), message, tombstone and win-screen templates, status line and font tables |
| `tools/mkrows.py` | The colour of every row of every screen, and the rules for them |
| `tools/screen_text.py` | Reads the screen back as text from screenshots |
| `tests/walk.py` | Plays a list of moves headless and prints the screen after each |
| `tests/levels.py` | Every seed's level can be walked to the stairs; the cartridge's levels, monsters and level records match the model tile for tile; the dragon and the treasure where they belong |
| `tests/monsters.py` | Plays hundreds of turns beside the rules model, comparing after every one; death and the tombstone; the whole ending (down to the treasure, up through every kept level, the win screen); gear; the slowest screen line; both difficulty settings |
| `tests/options.py` | The options page, and what each setting does in the game, pause included |
| `tests/colours.py` | The colour of every row of each kind of screen, read off the television chip, and no frame running long when the colours change |
| `tests/reports.py` | Plays whole adventures on the cartridge beside the model and compares each code square for square; the ways into the code's page and out again; how long each piece of the work takes |
| `tools/shots.py` | Makes the landing page's screenshots (`docs/img/`) by playing the cartridge headless |
| `index.html`, `play/`, `downloads/` | The landing page, the web player (Stellerator, from 6502.ts) and the released ROMs. Prototype 9 is the last in one colour |
| `m0/` | The first display experiment: 12 columns, no flicker, 8K + SuperChip |
| `m1/` | The flicker test: the same screen with 30 Hz flicker and with scanlines, fire to switch (`make run-m1`) |
| `Phosphor Deep Spec.md` | The design, the decisions, and what is still open |

## Credits

The roguelike is Rogue's, by Michael Toy, Glenn Wichman and Ken Arnold (1980): the screen, the lit rooms and dark corridors, the doorway rule, the tombstone, and going down for a prize then carrying it back up. NetHack, by the NetHack DevTeam (1987), grown from Jay Fenlason's Hack (1982) and Andries Brouwer's work on it, gave two more ideas: monsters that share a letter with their kind, and a way home with the prize that is harder than the way down. Neither has any connection with this project; `MANUAL.md` section 20 says more. The 96 by 80 picture and the lab kit come from [B3/S23](https://github.com/retroverse-studios/b3s23) and [Hands-on AI Lab](https://github.com/retroverse-studios/hands-on-ai-lab), through [atari-lab-kit](https://github.com/retroverse-studios/atari-lab-kit).

## Who made this, and how

Phosphor Deep is a RetroVerse Studios project by Michael Borck. The code, the tools that check it and the documents were written with generative AI models under his direction. [`AI-USE.md`](AI-USE.md) has the full account.

## Licence

Code and ROM: MIT (`LICENSE`). Documents and the landing page: CC BY-NC-SA 4.0 (`LICENSE-DOCS`). The emulator in `play/` is Stellerator, under its own MIT licence (`play/LICENSE-stellerator.md`).
