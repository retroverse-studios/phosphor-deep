# Stellerator embedded

`stellerator-embedded.js` and `worker/stellerator.js` in this folder are the Atari 2600 emulator from the 6502.ts project, by Christian Speckner and contributors. They are release 1.1.2, unchanged, from <https://github.com/6502ts/6502.ts/releases>, copied from B3/S23's player. They are not part of Still Life and are not covered by its licences.

6502.ts says its code for recognising cartridge types, and some of its cartridge types, were modelled after the Stella emulator. Its README has its full credits: <https://github.com/6502ts/6502.ts#license-and-credits>.

`report-worker.js` is the same emulator's worker, from release 1.1.4 of the `6502.ts` package, with our own part added that finds a finished game's report. `report-button.js` is ours, with the `worker-rpc` package (MIT) in it. Both are built in the [reports](https://github.com/retroverse-studios/reports/tree/main/button) repo.
