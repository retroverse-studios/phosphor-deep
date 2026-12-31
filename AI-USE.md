# How AI was used to make Phosphor Deep

Some people in the Atari 2600 scene would rather not play or support games made with AI. This page is here so they can decide with the facts in front of them. The game is a prototype, and this page will be updated as it grows.

## What generative AI models did

- Wrote the 6502 assembly in [`src/`](src/): the game, the dungeon generator, the monsters' turn, the world map and passwords, the text screens, their colours, the options page and the sounds.
- Wrote the two early display experiments in [`m0/`](m0/) and [`m1/`](m1/).
- Wrote the Python models in [`tools/`](tools/) that the cartridge follows: the generator, the rules and the passwords. Also the tools there that make the cartridge's tables, draw the world map a dot at a time, and take the screenshots.
- Wrote the tests in [`tests/`](tests/).
- Worked out how to send a hero to a phone in one QR code, and wrote the part of the cartridge that makes it. The idea of reports from the games is mine, and so is the gravestone. The "Open my report" button in the browser player, which takes the same letters from the cartridge's memory, was written with generative AI models too. Its code is in the [reports](https://github.com/retroverse-studios/reports/tree/main/button) repo.
- Drafted the documents: the spec, the manual and the README.
- Built the landing page ([`index.html`](index.html)) and the page round the web player in [`play/`](play/).

The pictures in `docs/img/` are screenshots made by `tools/shots.py` playing the cartridge. There is no drawn artwork apart from the world map, which a tool draws.

The cartridge is built on the lab kit, copied into [`kit/`](kit/) from [atari-lab-kit](https://github.com/retroverse-studios/atari-lab-kit). The kit is also my project and was also made with generative AI models.

## What I did

I directed the work. I am a long-time watcher of the scene, not a 2600 expert. I check the work by playing it. I do not review the code line by line; the automated checks below do that job.

## The song

*Nothing Moves Until You Do*, the song on the game's page, is not in the cartridge. Generative AI models wrote its words, from the manual, and made its music and singing. Michael Borck picked it by ear from three takes. [How the song was made](https://third-voice.retroverse.studio/making-of.html) is told in the Third Voice project, which keeps a song for each game.

## The trailer

The trailer at the top of the game's page was made with [Trailerwright](https://github.com/retroverse-studios/trailerwright). The gameplay in it is recorded from the cartridge, played by a program. Generative AI models wrote the narration and made the paintings, the music and the voice. Michael Borck chose the style, watched the first versions of the studio's trailers and asked for changes. [How the trailers are made](https://trailerwright.retroverse.studio/making-trailers.html).

## What AI did not make

The tools the cartridge is built and run with were written by people: the [dasm](https://dasm-assembler.github.io/) assembler and the [Stella](https://stella-emu.github.io/) emulator. The web player in `play/` is Stellerator, from the [6502.ts](https://github.com/6502ts/6502.ts) project by Christian Speckner and contributors, release 1.1.2, used unchanged. The QR code is an open standard, by Denso Wave, and [zbar](https://github.com/mchehab/zbar) reads the cartridge's code in a check.

The roguelike is Rogue's, by Michael Toy, Glenn Wichman and Ken Arnold (1980). Two more ideas come from NetHack, by the NetHack DevTeam (1987), grown from Jay Fenlason's Hack (1982) and Andries Brouwer's work on it. The README and section 20 of the [manual](MANUAL.md) say which ideas. Neither game has any connection with this project.

## How the work is checked

- I have played Phosphor Deep in Stella, in the browser, and from a Harmony cartridge on a real Atari 2600, at each stage as it was built. I also have an UnoCart and a Wi-Fi cartridge, and will test on those next.
- The Python models are the rule book. The tests play the cartridge in the kit's model of the console's 6507 and compare it with them.
- `tests/levels.py` checks in the model that each of the 65,535 seeds makes a level that can be walked from the start to the stairs. It then compares the cartridge's levels with the model's, tile for tile, with the rooms, the start and the monsters.
- `tests/monsters.py` plays hundreds of turns beside the rules model and compares after every one. It also checks death and the tombstone, the ending, the gear and both difficulty settings.
- `tests/options.py` checks the options page and what each setting does in the game.
- `tests/colours.py` reads the colour of every row off the model's television chip, on each kind of screen, and checks that no frame runs long when the colours change.
- `tests/reports.py` plays whole adventures on the cartridge beside the rules model, and compares each report's code with the one `tools/report.py` makes, square for square. The page that opens has [checks of its own](https://github.com/retroverse-studios/reports).
- Some checks read the screen back from screenshots taken in an emulator built on 6502.ts. That emulator is not in this repo.
- The balance of the fights comes from simulated campaigns played by a bot in the rules model.
- The book *Eight Heroes* was written by a generative AI model from the same bot's adventures. Its numbers are filled in from the study's own files when the book is made, and `tests/reports.py` plays heroes with the habits it recommends on the cartridge too.
- The model of the console the tests run in is part of the kit, so it too was made with generative AI models.

Mistakes may remain. If you find one, please [open an issue](https://github.com/retroverse-studios/phosphor-deep/issues) or send a pull request.

## The project history

Every commit so far carries a co-author line that names the model which helped. Treat the whole of Phosphor Deep as made with AI help.
