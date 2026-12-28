# Phosphor Deep

A roguelike for the Atari 2600. One player.

This manual is for prototype 11, the first whose heroes can have a report.

## 1. The Phosphor

Long ago something fell out of the sky and buried itself under the Ember Waste. It is still down there. The people who live near the pit call it the Phosphor.

It is a stone, as far as anyone can tell, and it burns without burning out. Its light seeps up through the rock. Near the surface the walls glow a faint green, the colour of an old terminal. Further down the glow turns amber, and in the deepest places it is red. The light does something to whatever lives in it. Rats grow bold. The dead stop staying dead.

When it fell, splinters of it scattered across the land. Six of them lie at the bottom of six dungeons, each guarded by something that has slept in its light too long. A dragon sleeps on the Phosphor itself.

Bring back four shards and their light will show you the way into the Deep. Take the Phosphor, and every corpse between you and the daylight will get up and come for it.

## 2. What you need

- **An Atari 2600** and a cartridge that can load a ROM file, such as a Harmony. If it asks for the cartridge type, the answer is **3E**.
- **Or the Stella emulator**, on any computer. If the picture is wrong, set the type to 3E in Stella's game properties.
- **Or a web browser.** The game's page, <https://phosphor-deep.retroverse.studio>, plays it with nothing to install.

One joystick. The game also uses the console's switches, all of them optional (section 15).

The cartridge holds 32K of program and 12K of memory in 1K banks: one for the picture, one for each floor of a dungeon, one for the colours and one for what your hero has done, so a floor stays as you left it. There is no processor in the cartridge. The console's own 6507 does everything.

## 3. The title

Push the stick up and down to choose, and press the button.

| Entry | What it does |
|---|---|
| NEW ADVENTURE | A new hero on the world map, nothing conquered yet |
| CONTINUE | Type in a password and carry on where you left off (section 12) |
| OPTIONS | The settings (section 14) |

## 4. The world map

The map is a chart of the land, drawn in dots. From west to east: the sea, the Green Vale with its woods, the Amber Hills, the jagged Ember Waste with its fire mountain, and far beyond it a pit with light rising out of it. That pit is the Phosphor Deep.

Each dungeon has its own mark on the chart. The one you have chosen blinks. Push the stick right or down for the next dungeon along the road, left or up for the one before. Press the button to go in.

Four lines under the chart tell you about the dungeon you have chosen:

```
THE GREEN VALE
THE OLD BARROW
4 FLOORS. FIRE TO ENTER.
HP12/12 $0000 )3 [1  *0
```

The first is the region, the second the dungeon, both in the region's colour: green, amber or red, the redder the more dangerous. The third says how many floors it has, or CONQUERED. SHARD TAKEN. if you have been to the bottom already, or for the Deep, SEALED. BRING 4 SHARDS. until you have them. The last line is your hero: hit points now and at most, gold, attack `)`, defence `[`, and how many shards you carry `*`.

A conquered dungeon gets a small flag over its mark. You cannot go into it again, but pressing the button on it shows its password.

## 5. In a dungeon

The screen is 13 lines of 24 characters, like a small terminal.

```
YOU FIND 10 GOLD PIECES.       the message
 ------
 |....+###                     the map: 11 lines
 |.@..|  #
 --+---
   ...
HP12/12 $0010 )3 [1 DL 1       the status line
```

The status line is the same as the map's, except that the last part, `DL`, is the floor you are on.

Each floor is dark when you arrive. You see the room you are in and nothing else. Walk through a door and the next room appears whole. In a corridor you see only the eight squares around you, but everything you have seen stays on the map.

What lies in a room shows only while you are in there with it: gold, potions, swords, armour and monsters. Step out into a corridor and the room keeps its walls on your map, but not what was in it.

### The colours

| Colour | What it means |
|---|---|
| Green, amber or red | The map. It has the colour of the region you are in, and in the Phosphor Deep it changes as you go down |
| White | What happened: THE ORC HITS YOU. |
| Yellow | What you can do now: STAIRS. FIRE TO DESCEND. |
| The status line in red | You are near death: a third of your most hit points, or fewer. While you are well it is white |

If you would rather have the whole screen in one colour, see PHOSPHOR in section 14.

## 6. Moving

Push the stick and the `@` takes one step. Hold it and the `@` keeps walking (the speed is in OPTIONS). Push on a slant to step diagonally.

You cannot step diagonally into or out of a doorway. Neither can the monsters. Walking into a wall does nothing, costs no time, and makes a dull thud.

Phosphor Deep is turn by turn, as Rogue was. Nothing moves until you do. Each step, each blow and each wait is one turn, and after it every monster that is awake takes a turn of its own.

To wait a turn without moving, press the button anywhere except on stairs.

## 7. What you see

| Character | What it is |
|---|---|
| `@` | You |
| `.` | Floor |
| `#` | Corridor |
| `-` `\|` | Walls |
| `+` | A door |
| `>` | Stairs down |
| `<` | Stairs up, where you came in. On the first floor, the way out |
| `$` | Gold, ten pieces a pile |
| `!` | A potion |
| `)` | A sword |
| `[` | Armour |
| `*` | A shard, or the Phosphor itself |
| A capital letter | A monster (section 13) |

## 8. Fighting

Walk into a monster to hit it. There are no misses.

Damage is the attacker's attack less the defender's defence, plus nothing, one or two by luck, and never less than one. You start with attack 3 and defence 1. A rat has attack 1, so with defence 1 it hits you for 1 to 2. An orc has defence 1, so you hit it for 2 to 4.

A monster sleeps until it sees you: when you walk into its room, or come next to it. Then it wakes and comes for you, one step for each of yours, straight towards you. It steps on the slant if it can, else across, else up or down. It does not find its way round walls, so a monster can get stuck behind one. Next to you, it attacks. A monster you hit wakes at once.

Killing a dungeon's guardian makes you tougher. Your most hit points go up, and your hit points with them: by 3 for the vale's guardians, 4 for the hills', 5 for the Waste's. Ordinary monsters give you nothing but the way past them, and the risen dead (section 10) give you nothing at all.

You get a hit point back every 8 turns, up to your most. Resting is a fine idea, in an empty room with the door far off.

## 9. Things to pick up

Step on a thing to take it. It is used at once.

- **Gold** `$` is ten pieces, and the gold you carry is your score.
- **A potion** `!` puts your hit points back to their most.
- **A sword** `)` adds one to your attack.
- **Armour** `[` adds one to your defence.

Attack and defence go up to 9 each. Swords and armour are rare, so take every one you see. Most of your strength comes from the shards (section 10).

## 10. The bottom, and the way back

Stand on the `>` and press the button to go down a floor. You keep your wounds and your gold.

The last floor of a dungeon has no stairs down. Its prize lies there instead, a shard `*`, and on the shard sleeps the dungeon's guardian. Wake it and fight it, then step on the shard. It is worth a hundred gold, and its light gets into you: your attack and your defence each go up by one.

Now climb. Every floor has stairs up `<` where you first came onto it. With the shard in your hand, the button on `<` takes you up. Each floor is exactly as you left it, and you come in on its stairs down. Without the shard the stairs up do nothing but tell you it is still below.

The shard does not want to leave. As you climb into each floor, everything on it wakes, and the dead rise in its empty rooms to take the shard back. In the Green Vale they are ghosts, and weak. In the Amber Hills they are ghouls. In the Ember Waste the dead are zombies. They are worth no hit points, so there is nothing to gain from fighting them but your life.

On the first floor the `<` says DAYLIGHT! FIRE TO LEAVE.

## 11. Home again

Out of a dungeon with its shard, you are back on the map. The road home heals you to your most hit points. The dungeon gets its flag. Under the chart, where its floors were, you see its password.

```
PASSWORD: 93E5 ZSZR
```

Write it down. Section 19 has room for it.

The line above it says FIRE AGAIN FOR A REPORT. Press the button once more and the game draws a square code for your phone, with everything your hero has done so far. Section 17 says what is in it.

## 12. Passwords

A password is eight letters and digits. It holds the dungeons you have conquered, your most hit points, your attack and defence, and your gold. It never uses I, O, 0 or 1, so there is nothing to mix up.

To use one, choose CONTINUE on the title.

```
WHAT IS THE PASSWORD?

  PASSWORD: AAAA AAAA
            ^
```

Push the stick up or down to change the letter over the `^`. Hold it and the letters run. Push right or left for the next letter or the one before. When the password is right, press the button. You are on the map again with the hero it holds, full of hit points, and its dungeons conquered.

A wrong password says THAT IS NO PASSWORD. Check it letter by letter. One wrong letter makes it a different password, and almost every different password is no password at all.

There is no password for the Phosphor Deep. Section 16 explains why.

## 13. The dungeons and what lives in them

| Region | Dungeon | Floors | At the bottom | On the way back |
|---|---|---|---|---|
| The Green Vale | The Old Barrow | 4 | The rat king | Ghosts |
| The Green Vale | The Sunken Well | 4 | The serpent | Ghosts |
| The Amber Hills | The Copper Mine | 5 | The chieftain | Ghouls |
| The Amber Hills | The Goblin Warren | 5 | The warlord | Ghouls |
| The Ember Waste | The Ash Crypt | 6 | The lich | Zombies |
| The Ember Waste | The Black Keep | 6 | The troll | Zombies |
| Far beyond the Waste | The Phosphor Deep | 9 | The dragon, and the Phosphor | Wraiths |

The six lesser dungeons are the same place every time you go in. The rooms, the corridors, where everything lies and where each monster sleeps are all fixed, so you can learn them. How a fight goes still depends on luck. The road on the chart runs through them in order of how hard they are, and the order is a good one to follow, though nothing makes you.

The monsters, in the order you will meet them:

| Letter | Monster | |
|---|---|---|
| `R` | Rat | The vale is full of them. Weak alone |
| `K` | Kobold | A little tougher than a rat, and as common |
| `S` | Snake | Hits harder than its size |
| `O` | Orc | Ten hit points of trouble |
| `Z` | Zombie | Slow to kill, and it hits back hard |
| `B` | Bugbear | The Waste's brute. Twenty hit points |
| `H` | Hellhound | Fast to bite and hard to hurt. The Waste and the Deep |
| `G` | Ghost | The vale's dead. Only on the way back |
| `U` | Ghoul | The hills' dead. Only on the way back |
| `W` | Wraith | The Deep's dead. Only on the way back, and they hit very hard |
| `D` | Dragon | Asleep on the stairs down of the Deep's eighth floor |

Each guardian has the letter of its kind, so the rat king is an `R` and the chieftain a `K`. The message line says which it is: THE RAT KING HITS YOU. The lich is an `L` and the troll a `T`.

## 14. Options

Choose OPTIONS on the title. Up and down choose a setting, left and right change it. Fire goes back to the title. The cartridge keeps your choices until the power goes off.

| Setting | Choices |
|---|---|
| DISPLAY | SCANLINES: the whole screen every frame, a terminal's scanlines across it. FLICKER: half the screen a frame, solid dots, best on a glowing tube |
| SOUND | ON or OFF |
| PHOSPHOR | BY DEPTH: the map in its region's colour, and the Deep's from green to amber to red as you go down, with the words in white and yellow. Or the whole screen always GREEN, AMBER or WHITE |
| WALK | How fast a held stick walks: NORMAL, FAST or SLOW |
| MONSTERS | LEFT SWITCH: the left difficulty switch decides. NORMAL, or HARD: every monster hits one point harder |
| HEALING | RIGHT SWITCH: the right difficulty switch decides. NORMAL, a hit point every 8 turns, or SLOW, every 16 |

## 15. The console

| Switch | What it does |
|---|---|
| RESET | A new adventure, from nothing. Everything not saved in a password is lost |
| SELECT | Back to the title. The adventure is lost the same way |
| Colour, B/W | B/W pauses the game. Back to colour and it goes on |
| Left difficulty | A: monsters hit one point harder (unless OPTIONS says otherwise) |
| Right difficulty | A: you heal half as fast (unless OPTIONS says otherwise) |

## 16. The Phosphor Deep

With four shards the Deep opens. Its mark on the chart is the pit.

The Deep is not like the others. It has nine floors, and they are new every time you go in, laid out afresh as you reach them. The deeper you go, the hotter the map glows: green on the first floors, amber in the middle, red near the bottom. The monsters get worse as the light does.

On the eighth floor the dragon sleeps on the stairs down. There is no way past it.

On the ninth lies the Phosphor. It is worth a thousand gold, and the moment you touch it the Deep knows. Every floor you climb into wakes, and wraiths rise in its empty rooms, and a wraith hits harder than anything but the dragon. This is where the extra shards earn their keep. Each shard you carry beyond the four that opened the Deep holds back the dead, and fewer wraiths rise.

Climb out of the first floor with the Phosphor and the game is won. There is no password after that, because there is nothing left to do but tell someone. Push the stick right and the game helps you do that too (section 17).

## 17. Death

At 0 hit points you die, wherever you are, and there is no saving it. A tombstone shows how deep you got, how much gold you died with, and what killed you. Press the button and a new adventure begins, with nothing conquered. That is what the passwords are for.

### A report of your hero

At the tombstone, or when you are home with the Phosphor, push the stick right. The game draws a square code, which takes about two seconds. Point your phone's camera at it and a page opens:

- a gravestone with who killed you and where, or the way out into the daylight;
- the floor you fell on, as far as you had seen it. A button shows the rest: the potion in the next room, and what was asleep there;
- every floor of that dungeon, as you had seen it on the way, with how many of its rooms you went into;
- the password you last had, to go back with;
- the road you took, how long each dungeon was, and how close it came;
- what you killed;

The floors of the Phosphor Deep are new every time, so nobody else will ever walk yours.

You can name the hero, print the page, and save it. Saved heroes stay in your own browser. The code holds the game and nothing about you.

Press the button, or push the stick left, to go back to the tombstone. A hero still on the road can have a report too: on the map, press the button on a conquered dungeon for its password, and again for the code.

A password holds the hero, but not the adventure. After CONTINUE, a report counts from that password on.

To see one without playing, open <https://reports.retroverse.studio/phosphor-deep/samples.html>. A program played those heroes.

The same heroes are in a book, *Eight Heroes*: <https://phosphor-deep.retroverse.studio/heroes.html>. It shows where each of them was won or lost, and what would have saved them. It has maps of the six dungeons at the back, so leave those pages if you would rather find your own way.

## 18. Hints

- Rest before you go down. A floor's first room can hold anything.
- Let a monster come to you. One that steps up beside you cannot hit you in the same turn, so the first blow is yours. Press the button to wait for it.
- If it stops on the slant by a doorway, where neither of you can hit, step back into the corridor and wait. It has to come straight on.
- Fight in doorways. Nothing can reach you on the slant there, so two monsters at most can hit you, one from each side.
- A monster that has not seen you is asleep. You do not have to wake everything on a floor.
- Take the shards in the order the road goes. Each one makes you stronger, and the vale's two make you strong enough for the hills.
- Before you take a shard, think about the way back. Every floor above you will be awake.
- Two more shards make the Deep's climb gentler. The two hardest dungeons are worth it.

## 19. Passwords

| Date | Dungeons conquered | Password |
|---|---|---|
| | | |
| | | |
| | | |
| | | |
| | | |
| | | |

## 20. Acknowledgements

Phosphor Deep owes nearly everything to two older games.

**Rogue**, by Michael Toy and Glenn Wichman, with Ken Arnold, written around 1980 on Unix terminals. The screen is Rogue's: rooms of dots walled in dashes and bars, corridors of hashes, a `>` to go further down. So are the lit rooms and the dark corridors, the rule about doorways, one life and the tombstone at the end of it. So is the shape of the whole game. In Rogue you go down for the Amulet of Yendor and then carry it back up through every floor you came down.

**NetHack**, by the NetHack DevTeam, first released in 1987 and still played today. It grew out of Hack, which Jay Fenlason wrote in 1982 with Kenny Woodland, Mike Thome and Jon Payne, and which Andries Brouwer took much further. Two ideas here come from NetHack. A monster shares a letter with its kind, so a rat king is still an `R`. And the way home with the prize is harder than the way down: once you hold NetHack's Amulet, the Wizard of Yendor will not stay dead. Here it is the dead of every floor who will not.

The world map is drawn the way maps were drawn in the front of fantasy novels, Tolkien's above all.

Phosphor Deep is a tribute. Neither Rogue's authors nor the NetHack DevTeam have any connection with it.

The picture, the font and the cartridge's frame come from RetroVerse Studios' Atari lab kit, the same base as Still Life. The code is under the MIT licence; this manual is under CC BY-NC-SA 4.0.

A Retroverse Studios project by Michael Borck. The code, the tools that check it and the documents, this manual among them, were written with generative AI under his direction.
