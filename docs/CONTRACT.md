# Contract: models, moves, court, sounds

Exact names, sizes and times the game code expects. Read `DESIGN.md` first for the game itself.
Anything not fixed here is the maker's choice.

## 1. Space

- Metres, seconds. In the game Y is up. The court lies at `x -4.75 .. 4.75`, `z -10 .. 10`, the line across the
  middle at `z = 0`. You play at `z > 0` and look towards `-z`; the rival plays at `z < 0`.
- Side walls of ice at `x = ±4.75`, 1.6 m high. Snowbanks at `z = ±10`, 3 m high, drawn by the game itself.
- Blender: Z up, figures face `-Y`, feet at the origin. In the GLB that is `+Z`. Their left is `+X` in both.
- The low sun comes from the front left of your view, about 14 degrees high: long blue shadows across the court.

## 2. The look: a white court and two colours

Undyed wool, canvas, leather, timber, ice and snow. The **only** strong colours on the court are the two dyes.

- Rich up close, simple from afar. Clear big / medium / small shapes, slightly uneven by hand, every edge rounded so
  that it catches light. No noise, no flat single colours: soft painted gradients, baked soft shade in the folds.
- Cloth looks like cloth: knit with visible stitches on mitts, hats and scarves, felted wool, waxed canvas, worn
  leather. No plastic, no sci-fi, no logos, no letters.
- Nothing may look like a stock figure or a primitive. Nothing may clip through anything.
- Colours: snow `#f3f5fb`, snow in shade `#6f86bd`, undyed wool `#e6dcc8` to `#b9ab93`, dark canvas `#3b3f4a`,
  leather `#6a4a30`, timber `#7a5637`, weathered timber `#8f8578`, pine `#2c463f`, ice `#a9dcec`, sun `#ffd7a1`.
- Dyes: you woad blue `#2456c9`, Bruno onion orange `#e8741c`, Sanna spruce green `#1f8a5b`, Pim lichen violet
  `#7a45c8`, Magnus soot `#23262e`, Oda beet pink `#d42a78`. No red, no yellow anywhere near the snow.

## 3. `public/models/athlete.glb`

Skeleton: exactly `blender/skel.py`, same names. Skinned meshes as separate nodes, so that the game can dress people:

| Node | What |
|---|---|
| `Body` | Head with nose and cheeks, wool neck-warmer up over the mouth, quilted canvas jacket, belt, trousers, leather boots with laces and a turned-down wool sock |
| `Mitts` | Both mitts. Oversized, padded, knitted, with a wide turned cuff. The strongest shape on the figure: 0.24 m long, 0.19 m wide |
| `Scarf` | Loop round the neck and one long tail on the four `Scarf` bones |
| `Head_You` | Knitted cap with a turned brim, goggles over the eyes |
| `Head_Bruno` | Fur-lined cap with flaps, thick moustache, small round goggles pushed on tight |
| `Head_Sanna` | Broad knitted headband, hair in a braid on the three `Braid` bones, narrow goggles |
| `Head_Pim` | Tall pointed knit cap with a tassel, goggles far too big |
| `Head_Magnus` | Bald, full beard, flat snow goggles with a slit |
| `Head_Oda` | Headscarf tied under the chin, round spectacles, grey braid on the `Braid` bones |
| `Extra_Oda` | Fringed wool shawl over the shoulders |

- Shape keys on `Body` and `Scarf`: `stout` (barrel chest and belly, thick arms) and `slight` (narrow, lean). At rest
  the figure is an athletic adult. Mitts, heads and joints do not move.
- Materials: `cloth` (one 2048 atlas: colour, normal, roughness), `dye` (mitts, scarf, headscarf, cap bands: painted
  in light neutral tones, because the game multiplies the dye over it) and `glass` (goggles, spectacles).
- Goggles and spectacles cover the eyes, the neck-warmer covers the mouth. Nobody shows a stare.
- At most 45 000 triangles for one dressed person, four bones per vertex, JPEG inside the file, under 8 MB in all.
- **First:** `Body`, `Mitts`, `Scarf`, `Head_You`, `Head_Bruno`, `stout`. Then the others.

## 4. `public/models/moves.glb`

The skeleton with clips and no mesh. `Root` is never moved: the game places and turns it. Only `Hips` has shifts.
Fast clips are sampled at 60 per second. Names ending in `_l` / `_r` are mirror images and both are delivered.

**Common start and end:** the `ready` stance. Feet 0.46 m apart, knees bent (hips about 0.10 m lower), chest leaning
12 degrees forward, both mitts in front at chest height, palms forward and in, like a goalkeeper who enjoys it.

| Clip | Length | Loop | What happens |
|---|---|---|---|
| `ready` | 2.40 | yes | Weight goes from foot to foot, mitts alive |
| `stand` | 4.00 | yes | At ease, for menus: mitts hang, looks around, breathes |
| `run_f` | 0.50 | yes | 7.0 m/s forwards, real sprint |
| `run_b` | 0.50 | yes | 5.5 m/s backwards, eyes to the front |
| `run_l`, `run_r` | 0.46 | yes | 6.5 m/s to the athlete's left / right: hips half turned into it, chest and eyes to the front, crossing steps |
| `slide_l`, `slide_r` | 0.55 | no | 0 to 0.08 drops low, to 0.42 slides sideways on hip and shin with one leg long (hips 0.40 m high), then up into `ready` |
| `slide_f`, `slide_b` | 0.55 | no | The same forwards on one shin; backwards sitting low on the heels |
| `jump` | 0.40 | no | Feet leave the snow at 0. Full stretch, then knees come up |
| `fall` | 0.60 | yes | In the air on the way down, feet reach for the ground |
| `land` | 0.28 | no | Takes the weight, back to `ready` |
| `pack_in` | 0.30 | no | Down on one knee, both mitts scoop snow |
| `pack` | 0.60 | yes | Presses and turns the snow between the mitts |
| `reach` | 0.20 | no | Sees it coming: both mitts out in front at chest height, weight on the back foot |
| `reach_low` | 0.20 | no | The same from a slide, mitts at shin height |
| `reach_air` | 0.20 | no | The same in the air, mitts above the head |
| `reach_slip_l`, `_r` | 0.20 | no | Sliding to that side, the other arm sweeps behind the back to catch what flies past |
| `swing_l`, `swing_r` | 1.00 | yes | One full turn to that side, like a hammer thrower, see below |
| `swing_low_l`, `_r` | 1.00 | yes | The same down in a slide: a sit spin, one leg long |
| `swing_air_l`, `_r` | 1.00 | yes | The same in the air, legs wide, then gathered |
| `throw_drive_l`, `_r` | 0.50 | no | Ball leaves at 0, straight out of `swing`. Long follow-through, body turns on, front foot catches the weight |
| `throw_skim_l`, `_r` | 0.50 | no | Out of `swing_low`: a bowler's release just above the snow, then up |
| `throw_lob` | 0.45 | no | In the air, rising: heaved up from below, arms end high. Ends in `fall` |
| `throw_smash` | 0.45 | no | In the air, falling: both arms whip down from above. Ends in `fall` |
| `pushed` | 0.50 | yes | Heels dug in, shoved backwards, leaning into the ball at the chest, shaking |
| `miss` | 0.42 | no | Mitts clap on nothing, half a stumble, head turns after the ball |
| `hit` | 0.40 | no | Ball strikes the chest at 0: folds round it, feet leave the snow, ends in `buried` |
| `buried` | 1.00 | yes | Pressed flat into a wall of snow behind: arms and legs spread like a star, a small helpless wriggle |
| `climb` | 1.10 | no | Pulls free, shakes the snow off, `ready` |
| `win_a`, `lose` | 1.80 | no | Both mitts up and a hop; hands on knees, out of breath |
| `win_b` | 1.40 | no | Mitts clapped above the head and a turn |
| `laugh` | 1.60 | yes | For Oda: hands on hips, whole body laughs |
| `wave`, `beckon` | 1.80, 1.40 | no | A wave; "come on, then" |
| `give` | 2.40 | from 0.60 | Holds out the old mitts with both hands |

**How the swing is built.** The game turns `Root` by exactly 360 degrees per clip at a steady rate (to the athlete's left
for `_l`), and the clip is made in that turning frame. At 0 the athlete faces the rival. The footwork is a hammer
thrower's: the pivot foot stays within 5 cm of the origin and drills round on the spot, the other foot is lifted once
per turn, comes round and is set down again; while it stands it must stay still on the ground, which means it moves
backwards in the turning frame. Arms long, both mitts on the ball, hips low, the whole body leaning back against the
weight, head leading the turn. It has to look heavy.

**Where the ball is** (its centre, Blender axes, for a ball of 0.30 m radius; the game bends the arms for other sizes):
`swing` and start of `throw_drive` (0, -0.66, 1.00); `swing_low` and `throw_skim` (0, -0.68, 0.42); `swing_air`
(0, -0.60, 1.15); `pushed` (0, -0.52, 1.10); `pack` (0, -0.42, 0.62) with radius 0.16.
The centre of the palm is 0.10 m along the hand and 0.05 m to its palm side, see `PALM_AT`.

**Checks for every clip:** standing feet do not slide (at the speed given), knees and elbows never flip, no limb goes
through the body with a jacket on, start and end meet their neighbours, the weight is believable.

## 5. Court: `court.glb`, `crowd.glb`, `yard.glb` in `public/models/`

Every piece is a node with its origin on the ground at its middle, unless it says otherwise. The game places them.

| File | Nodes |
|---|---|
| `court.glb` | `IceWall` (one 2.5 m length: big hand-cut blocks of clear ice, 0.35 m thick, 1.6 m high, timber rail on top, court side at `x = 0`), `IceEnd`; `Stand` (5 m of timber stand with three rows, 3.2 m deep, front edge at `z = 0`, snow on what faces up); `Mast` (6 m pole with a hanging lantern); `Rope` of small lanterns between two masts 10 m apart; `Pennant` (cloth on its own, material `dye`); `Board` (wooden scoreboard, 4 m wide, with empty plates `Plate_L10`, `Plate_L1`, `Plate_R10`, `Plate_R1`, `Plate_Value`: flat, 0.7 x 0.95 m, unwrapped 0..1 so that the game can paint the numbers); `Pine_1` to `Pine_3`, `Rock_1`, `Rock_2`; `Peaks` (a ring of mountains, radius about 400 m, light enough to be far away) |
| `crowd.glb` | `Fan_1` to `Fan_8`: seated or standing people in undyed wool, at most 900 triangles each, one shared 1024 atlas, colour attribute `COLOR_0` with red = how far this point swings when they cheer (0 at the seat, 1 at raised arms), green = mitts, scarf and cowbell strap that take a dye. Two of them hold cowbells |
| `yard.glb` | `House` (old timber farmhouse under thick snow, lit windows), `Barn`, `Woodpile`, `Fence` (2.5 m), `Line` (washing line with many small mitts), `Bench` |

- Real light in the game comes from the sun and the sky. Bake only soft shade into the colour.
- At most 60 000 triangles for `court.glb` without `Peaks`, 30 000 for `yard.glb`; textures at most 2048; each file
  under 6 MB.
- **First:** `IceWall`, `IceEnd`, `Stand`, `Mast`, `Board`, the fans, pines and `Peaks`. Then the yard.

## 6. Sounds: `public/audio/`

MP3, 44.1 kHz, about 160 kbit/s, peaks at -1 dBFS, one-shots start within 3 ms, no clicks at the ends. All made by our
own scripts, nothing recorded, nothing downloaded. Physical and rich: a sharp start, a body, a tail. Never a bare beep.
Letters are variants, so that repeats differ. Loops are seamless and listed with exact length in `loops.json`.

| Group | Names |
|---|---|
| Feet | `step_a..f` (crisp cold snow), `slide_a..c`, `jump_a..b`, `land_a..b`, `skid_loop` (heels ploughing backwards) |
| Hands | `pack_a..d` (squeaky pressing), `catch_s_a..c`, `catch_m_a..c`, `catch_l_a..c` (snow into a padded mitt; from a dry smack to a thump you feel in the stomach), `perfect_a..c` (a catch with the air sucked out before it and a clear cold ring after it: the best sound in the game), `miss_a..b` (two mitts clap on nothing) |
| Ball | `swing_loop` (air round a heavy ball, steady, 2 s), `whoosh_s_a..b`, `whoosh_m_a..b`, `whoosh_l_a..b` (it comes past the front), `throw_s_a..b`, `throw_m_a..b`, `throw_l_a..b`, `fly_loop` (a ball rushing through cold air, 2 s), `skim_loop` (hissing over snow), `bounce_a..c`, `ice_a..d` (a knock on a wall of thick ice, it sings), `crumble`, `burst_s_a..b`, `burst_m_a..b`, `burst_l_a..b`, `bank_a..b` (a person thrown into deep snow, then small falls of snow) |
| Crowd | `bell_a..f` (single cowbells), `bells_1_loop`, `bells_2_loop`, `bells_3_loop` (a few, many, a frenzy), `claps_1_loop`, `claps_2_loop`, `claps_3_loop` (mittened hands and boots on timber), `cheer_a..b` (bells, boots, horns all at once, 4 s), `hush` (a crowd holding its breath: everything drops away), `horn` (a long birch horn: a match begins), `horn_end` |
| Specials | `echo` , `time_stop`, `time_tick`, `time_go`, `crystal`, `crystal_bounce_a..c`, `ready` (a special snowball has been earned) |
| Place | `wind_loop` (16 s, a mountain valley), `night_loop` (16 s) |
| Menu | `ui_move`, `ui_ok`, `ui_back`, `plate` (a wooden number is hung on its hook), `unlock`, `match_won`, `match_lost` |
| Music | `music_title` (quiet, hopeful, winter morning), `music_match_1`, `_2`, `_3` (one piece in three layers, bar for bar in step, 104 bpm: boots and claps, then low strings and drum, then horns; each layer is added as a rally grows), `music_final_1`, `_2`, `_3` (the same idea, darker, 116 bpm), `music_end` |

**First:** feet, hands, ball, crowd, `wind_loop`, menu. Then specials and music.
