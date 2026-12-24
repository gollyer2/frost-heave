# Frost Heave

A one-on-one snowball sport for the browser. Catch the snowball, swing it round, heave it back. Every catch makes it bigger.

    npm install
    npm run dev      # play
    npm test         # the rules of the sport
    npm run build    # dist/ is the finished game

On Windows, `Play Frost Heave.cmd` serves the finished game from `dist/` and opens it in your browser.

- `src/sim` is the sport itself, without any drawing: 120 fixed steps a second, the same result every time.
- `src/ai` plays it with the same buttons as a person.
- `src/draw`, `src/sound`, `src/ui` show it.
- `blender` and `tools/audio` hold the scripts that make every model, move and sound.
- `docs/DESIGN.md` is the design, `docs/CONTRACT.md` says what models, moves and sounds have to be.

## What was made here and what was not

Everything you see and hear was made for this game: the sport, its code, all models, moves, textures, sounds, music and the lettering. No image generators, nothing downloaded except the libraries in `package.json`.

Some of the tools that make those models and sounds were not started from nothing. They come from an earlier project of the same author and were adapted: shapes, baking and pictures in `blender` (above all `court_lib.py`, `court_fast.py`, `court_treefield.py`, `athlete_look.py`, parts of `lib.py`, `skel.py` and `pose.py`), and signal processing in `tools/audio` (`dsp.py`, `kernels.py`, parts of `materials.py` and `book.py`).

## Checking it

    npm test                              # rules, catching, collisions, scoring, computer players
    node tools/people.ts 200 2 bruno      # how hard a rival is, for people who throw in different ways: matches, levels (0 to 4), rival
    node tools/whole.mjs                  # plays the whole game by itself, about twenty minutes, with pictures (or a part: 1280x720 pim magnus)
    node tools/ff.mjs NAME "steps"        # drives the Firefox that is installed
    node tools/pack.mjs                   # builds the game, packs it and checks the zip
    node tools/frame.mjs                  # plays that zip from an empty folder, inside a frame of another page
    node tools/page.mjs                   # takes the pictures in page/ out of the running game (page.mjs gif: the moving cover, needs ffmpeg)

`whole.mjs` and `page.mjs` need `npm run dev`, `ff.mjs` needs `npm run preview` or an address of its own.
