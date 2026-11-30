# Testing 3E on a real console

Michael has an UnoCart, a PlusCart and a Harmony. These tests show which of them run 3E, and up to what size. Build the files first:

```
sh tests/3e/run.sh
```

The lab is settled at 128K (decision 15), so only three files matter: `selftest-128k.bin`, `gridtest.bin` and `broken-64k.bin`. The others show how far past 128K a cartridge goes, which is only of interest.

Then the lab itself: `downloads/hands-on-ai-lab.bin`. The menu should come up, fire enters Iced or hot, and with HIDDEN set to 2 and RATE 16 it should say SURE AFTER 197 EPOCHS in about half a minute, the same as in the browser.

The files to copy to each cartridge are in `tests/3e/build/`:

| File | What it tests |
|---|---|
| `selftest-32k.bin` | 3E at 32K: 16 ROM slices, 32 RAM banks |
| `selftest-64k.bin` | 64K: 32 slices |
| `selftest-128k.bin` | 128K: 64 slices. The size the lab is planned for |
| `selftest-256k.bin` | 256K: 128 slices |
| `selftest-480k.bin` | 480K: 240 slices, the largest 3E is said to allow |
| `gridtest.bin` | B3/S23's 96 by 80 picture, drawn from a 3E RAM bank |
| `broken-64k.bin` | Built wrong on purpose. Must show red. If it shows green, the test is not testing |

If a cartridge will not start a file, it may not have guessed the type. Rename the file to end in `.3e` and try again: some flash cartridges take the type from the extension. Note which name worked.

## What to look for

**A self-test** shows a black screen for about four seconds while it tests, then:

- a band across the top and bottom: **green if everything passed, red if anything failed**;
- a left column of 32 bars for ROM, each standing for 8 slices: green passed, red failed, grey not in a cartridge this size. At 32K only the first 2 bars are green. At 128K, 8. At 480K, 30;
- a right column of 32 bars, one for each RAM bank: all green on a pass.

A red bar says where it went wrong. Red ROM bars from some point down means the cartridge stops at that size. Red RAM bars from some point down means it has fewer RAM banks than 32. Red RAM bars everywhere usually means no RAM at all.

**The grid test** shows a picture in green on black, 96 by 80 dots, flickering a little: a box round the edge, a large X whose two lines cross in the middle, and a chequerboard of small squares behind the crossing. Every line should be straight and unbroken. A gap or a step every 8 dots means a column is in the wrong place.

The emulators' pictures of both are in `build/` after `run.sh`, as `check-*.png` and `gopher-*.png`, to compare.

## What the emulators did, 2026-11-29

| | 32K | 64K | 128K | 256K | 480K | Grid |
|---|---|---|---|---|---|---|
| The checker's emulator (6502.ts) | pass | pass | pass | pass | pass | pass |
| Gopher2600 0.57.2 | pass | pass | pass | fail | fail | pass |

Gopher2600 fails only the ROM slices from 64 up, so it appears to handle 64 slices at most. The 3E RAM passed in every case.

## Results on real hardware

To fill in.

| | 32K | 64K | 128K | 256K | 480K | Grid | Broken shows red | Needed `.3e`? |
|---|---|---|---|---|---|---|---|---|
| UnoCart | | | | | | | | |
| PlusCart | | | | | | | | |
| Harmony | | | | | | | | |
| Stella | | | | | | | | |

And the lab ROM: did the menu show, and did Iced or hot reach SURE AFTER 197 EPOCHS on each?

Note each cartridge's firmware version beside its row.
