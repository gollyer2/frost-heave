# Frost Heave

A one-on-one snowball sport for the browser. Catch the snowball, swing it round, heave it back. Every catch makes it bigger.

    npm install
    npm run dev      # play
    npm test         # the rules of the sport
    npm run build    # dist/ is the finished game

- `src/sim` is the sport itself, without any drawing: 120 fixed steps a second, the same result every time.
- `src/ai` plays it with the same buttons as a person.
- `src/draw`, `src/sound`, `src/ui` show it.
- `blender` and `tools/audio` hold the scripts that make every model, move and sound.
- `docs/DESIGN.md` is the design, `docs/CONTRACT.md` says what models, moves and sounds have to be.
