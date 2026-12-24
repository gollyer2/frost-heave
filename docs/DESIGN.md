# FROST HEAVE: the design

## The game in short

> **Catch the snowball, swing it round, heave it back. Every catch makes it bigger.**

Two athletes, one ball, a white court. The ball never stops: you catch it, it swings round your body, and you let it go again, heavier and faster each time. It is worth one more point with every catch, so the longer you both keep it alive, the more it costs whoever fails. The loser of the rally is knocked into the snowbank and leaves a person-shaped hole that stays there for the whole match.

- **Genre:** one-on-one arcade sport, third person, mouse and keyboard, 15 to 20 minutes for the tournament.
- **Name:** "frost heave" is the real term for ground that swells as it freezes, and to heave is to throw something heavy. I found no game with that name on Steam or itch.io.
- **Ten-second clip:** two people swing a striped snowball that keeps growing, until one of them flies through the snowbank in a cloud of coloured powder.

## The signature mechanic: the heave

One mouse button. **Press** as the ball arrives to catch it. **Hold** and it swings round your body. **Let go** and it leaves the next time it comes round to the front.

One rule decides the throw: **the ball does what your body is doing when it leaves your mitts.**

| Your body | The throw | Beats | How to answer it |
|---|---|---|---|
| Standing | **Drive**: fast and straight | Slow readers | Good timing |
| Running sideways | **Curve**: bends out, then back to where you aimed | Someone already moving | Move late |
| Sliding | **Skimmer**: ankle height, under a standing catch | People who stand still | Slide into the catch, or jump it |
| Jumping, on the way up | **Lob**: high and deep | People near the line | Run back, or catch it in the air |
| Jumping, on the way down | **Smash**: hits the snow and kicks up | People who press early | Wait for the bounce |

What makes it deep:

- **Turns.** The first turn is the quickest. Each extra turn adds speed but gives your rival time. After three the ball crumbles. Nobody knows on which turn you will let go, so an extra turn is also the bluff.
- **The whoosh.** You hear the ball circle your head. Letting go exactly on the whoosh gives a clean, faster throw.
- **Weight.** An ordinary catch pushes you back, further for a heavier ball. If your back is at the snowbank, you are buried and lose the rally. So you can lob someone deep and then hit them with something heavy.
- **The slip catch.** Slide out of the way at the last moment and catch the ball behind your back as it passes. Hardest catch, fastest first turn. This is the move people will remember.

**Beginner:** a quick tap catches the ball and returns it on the first turn, so rallies work within half a minute. **Expert:** chooses the body, the turn, the depth and the bluff on every exchange.

## Rules

1. Nobody crosses the blue line. The side walls are ice, so balls bounce off them. The bank behind each player is soft snow and swallows the ball.
2. A new ball is worth 1. Every catch adds 1, up to 9. It also grows, speeds up and gets heavier.
3. Hit your rival: you score the ball's full value. Get it past them into the bank: half, rounded up. So a dodge is a way out, at a price.
4. Reaching counts as trying: whoever claps on nothing while the ball is within about 0.8 m is taken along by it, full value. Only hands that stay down make it a dodge.
5. Whoever lost the last rally serves, and may pack a heavier first ball (1 to 3). That is the comeback tool: no hidden help.
6. First to 15 wins. The final is best of three sets to 11. Under four seconds between rallies.

One exchange takes about three seconds, a rally 10 to 25: read the rival's body, get in line, catch, swing, let go, win back ground.

**The numbers, after tuning** (all of them live in `src/sim/tune.ts`)

| | |
|---|---|
| Court | 20 x 9.5 m |
| Run | 7 m/s forwards, 6.5 sideways, 5.5 backwards; full speed in 0.12 s; 60 % of it while the ball swings |
| Slide | 4 m in 0.45 s, again after 0.7 s |
| Jump | 0.8 s in the air |
| Catch | from 0.13 s before the ball arrives to 0.07 s after, perfect within 0.035 s either way; reach 1.15 m to the skin of the ball, 1.65 m in a slide |
| Slip catch | up to 0.12 s after the ball has passed, only while sliding; the first turn is a quarter faster |
| Missed catch | hands locked for 0.42 s, so clicking wildly loses |
| Ball | 13.5 m/s, +4.5 % per point of value, +10 % for a perfect catch, +12 % for a clean release, +10 % for every extra turn, never above 30 m/s; radius 0.16 to 0.55 m |
| One turn | 0.5 s for a light ball, 0.75 s for a heavy one |
| Push back | 0.25 m per point of value, none on a perfect catch |
| Elbow room | nobody swings a ball through the ice: beside the wall a heavy one takes you up to a metre towards the middle |

**Controls:** WASD run, mouse aim, left button catch / swing / let go, Shift slide, Space jump, right button special snowball, Esc pause. The camera always faces the rival and you aim with a cursor, so there is no camera to fight with.

## Special snowballs

Three perfect catches earn one. You carry one kind into a match, the last one you won. Press the right button while the ball is in your mitts and it turns special. Each kind breaks one habit of the defender and all can be caught: **an ordinary catch lets the power out, a perfect one keeps it in the ball for you**.

| | What it does | Habit it breaks | How to beat it | Look |
|---|---|---|---|---|
| **Echo Snowball** | The same throw comes again 0.6 s later. The echo counts half, and only if it hits you | "One ball" | Catch both: they merge into one heavier ball | A pale double |
| **Time Snowball** | Stops in the air for 0.7 s just after it has crossed the line, then flies on at double speed | Rhythm | The beat is always the same length, and it ticks twice | Hangs still, snow frozen around it |
| **Crystal Snowball** | Clear ice that bounces off both banks and breaks at the third. Whoever it strikes loses the full value, also from behind, also the one who threw it | "Past me is over" | Its path is drawn faintly on the snow | Clear ice, dye bands inside |

Nothing may cover the ball, and every special is a snowball in name and behaviour.

## Rivals, tournament, ending

Your grandmother Oda taught you this game. The first picture shows the snowbank behind her house with a row of child-sized holes in it: you, every winter. She gives you the first lesson, and she is also the reigning champion.

| | Style | What you learn | Dye | Special you win |
|---|---|---|---|---|
| Lesson: **Oda** | Patient | Catch, swing, let go | Beet pink | |
| 1 **Bruno** | Heavy, always winds up two or three turns | Timing, losing ground | Onion orange | |
| 2 **Sanna** | Never stands still, curves everything | Reading a bend | Spruce green | Time |
| 3 **Pim** | Small, slides and slips | Low balls, sliding catch | Lichen violet | Echo |
| 4 **Magnus** | Stands deep, rarely misses | Lobs, smashes, burying | Soot black | Crystal |
| Final: **Oda** | Uses everything and waits for your favourite throw | | Beet pink | |

**Opening.** Eight holes in the bank behind the house, one for every winter, the last one with you still in it. "Every winter since you could walk, she has thrown you into this bank." Oda waves, and the lesson begins: run, catch, swing, let go, the five throws, a dodge and a full rally, each with a real ball in the air. In the first catch the world stands still until you press.

**Ending.** The cup is yours, but the game ends where it began. Oda asks for one last ball, as big as you can make it, opens her arms and leaves the first hole anyone has ever seen in her own bank. She climbs out laughing and gives you the old mitts. Until that moment nobody can knock her over behind her house: whatever would hit her, she catches. Afterwards her hole stays there, next to yours.

**After that:** a rally with Oda without points. You two against the count, a little faster every time you get past ten.

There are no strength upgrades. Everyone has the same body and the same numbers, and only what you can do changes.

**How rivals think:** they press the same buttons as you, see the ball with a delay, and make timing errors. Style is a set of preferences: throw, depth, number of turns, how often they slip. Oda counts your throws and leans towards your favourite. Every special snowball is shown and tried in a short warm-up before the match that needs it. If you lose, the result names the mistake that cost you most points. After two defeats in a row the game offers to run slower; it never does that without asking.

## Look and sound

**A white court and two colours.** Everyone's mitts are dyed. Each catch winds a band of that dye into the ball, so you can see what it is worth, and it never gets lost against the snow, which is the trap of this theme. When it bursts it paints the court. After the match you get a picture of the court from above, with every burst, trench and hole. No red or yellow dye: on snow they look like blood or worse.

- **Athletes:** about six heads tall, undyed wool and canvas, oversized mitts without fingers.
- **Animation:** ready stance, run in four directions, slide, jump, land, pack, high and low catch, swing, five releases, pushed back, missed catch, knocked into the bank, climb out, win, lose. Hands stay on the ball and feet stay planted.
- **Places:** Oda's yard, and a timber stadium by the lake.
- **Light:** the cup takes one day. Bruno in the clear morning, Sanna at noon, Pim in the golden afternoon, Magnus at sunset with the first lanterns lit, Oda at night under the northern lights. The lesson and the ending are at dawn behind the house.
- **Camera:** it flies in over the lake before the first match and comes down from the northern lights before the final. The last ball of every match is shown once more, slowly, from the side; a click skips it. That is not a film: the rules give the same for the same presses, so the match plays that exchange again.
- **Impacts:** a short freeze on a perfect catch, heels carving trenches, low powder that clears at once so the mark underneath shows.
- **Sound:** the ball circles you in stereo, and the thump in the mitts gets deeper as it grows. The crowd is cowbells and mittened clapping, joins in with every catch, and goes silent while a match ball is in the air.
- No image generators. Everything is modelled in Blender or drawn by code. Sounds are made by our own scripts, nothing downloaded.

## What changed while building

- **The court became narrower and the ball grows more gently** than first written down (11 m, 14 m/s, 6 %). When two computer players played each other for the first time, half of all points came from throws into a corner that nobody could have reached: the court's fault, not the players'. With 9.5 m, 13.5 m/s and 4.5 % rallies have 4 to 6 catches, now and then more than 20.
- **"Perfect" became stricter**, 0.035 s instead of 0.045 s either way.
- **Reaching and missing used to be a free dodge.** Now the ball takes you along.
- **The hole in the bank** first had straight arms and looked like a cross. It is a star now.
- **Our own ball instead of a physics engine:** bending, skimming and swinging follow the rules of the sport. The path between two steps is always checked, so nothing fast flies through anyone. A test does that at 40 m/s.
- **The whoosh came too early in the slower game.** It tells you when to let go, but it was started as if time ran at full speed: 0.13 s early at 70 %, and only there, where people need it most. Now a test measures it at every speed.
- **A ball swung beside the ice went through the ice.** Whoever swings one there now steps aside, as you would.
- **The replay of the last ball is no film.** The same presses give the same match, so the rules simply play that exchange again, on the snow as it was before, for two cameras that are not allowed to help you while you play.
- **The points covered the best moment.** “+5” stood in the middle of the picture, exactly where somebody was flying into the snowbank. It is splashed on the free side of that bank now, like the dye, and beside you when the camera turns round to show you in your own.
- **Lanterns are numbers in a list, not lights of the scene.** That way day, dawn and night share one set of shaders. Together with some smaller changes this shortened the first start in Firefox from 14.6 to 8.5 seconds.

**Balance, measured** with a test player of ordinary human limits (sees 0.25 s late, misses the moment by about 0.055 s), 1,000 matches to 15 each, always carrying the special snowball you would have by then:

| Rival | Test player wins | A match lasts |
|---|---|---|
| Bruno | 64 % | 69 s |
| Sanna | 50 % | 68 s |
| Pim | 42 % | 70 s |
| Magnus | 29 % | 74 s |
| Oda | 18 % | 67 s |

Nobody has to stop at a rival: after two defeats in a row the game offers to run slower. For a beginner (sees 0.30 s late, misses the moment by about 0.075 s) that raises the odds against Bruno from 33 % to 47 % at 85 % speed and 72 % at 70 %. Whoever has won the cup can also run it at 115 %.

## What the research changed

| Game | What it does well | What we take from it |
|---|---|---|
| Rematch | You aim every pass yourself, and holding the ball exposes you | No automatic aim. Holding the ball slows you down and shows your plan |
| Rocket League | A grappling hook was tested and cut because players repeated the same move; boost stayed because it grows with skill | No move that always works. One physical rule that keeps giving new results |
| Knockout City | Throwing and catching rest on position and timing; sound helps you time a catch; fake throws break your timing | Catching is the centre. Sound leads the timing. Holding on for an extra turn is the fake |
| Windjammers | Waiting weakens a throw, and an uncaught lob scores | Every throw trades time against strength. Getting past someone scores too |
| Sifu | Hand-made key poses, readable first; a well-timed parry opens a counter; a broken guard leaves you open | The body shows what is coming. A perfect catch opens the best throw. A miss leaves you open |

The closest existing game is Lethal League, where a ball speeds up with every hit. Ours differs in the catch and swing, the weight that pushes you back, and the points that grow with the ball.

Read in full: Sifu ([Digital Trends](https://www.digitaltrends.com/gaming/sloclap-sifu-animation-interview/), [PlayStation Blog](https://blog.playstation.com/2021/11/18/how-sifus-kung-fu-combat-works/)), Windjammers ([basics](https://sites.google.com/view/windjammersfrance/wiki/wiki-en/the-basics), [strategy](https://sites.google.com/view/windjammersfrance/wiki/wj2-strategy-tips)), Rocket League ([Game Developer](https://gamedeveloper.com/design/game-design-deep-dive-rocket-jumping-in-i-rocket-league-i-)). Search excerpts only, because the developer articles blocked automated reading: Rematch ([ESPN](https://global.espn.com/gaming/story/_/id/45283692/rematch-soccer-sloclap-preview), [PlayStation Blog](https://blog.playstation.com/2025/06/04/rematch-hands-on-report/)), Knockout City ([PlayStation Blog](https://blog.playstation.com/?p=346625), [PC Gamer](https://pcgamer.com/knockout-city-review)), [Lethal League](https://en.wikipedia.org/wiki/Lethal_League).

## The three concepts this was chosen from

| | A. FROST HEAVE | B. CARVE | C. UNDERFOOT |
|---|---|---|---|
| Built around | Handling and counterattacks | Speed and momentum | An experiment: the floor is the ammunition |
| Signature | A caught ball swings round you and leaves the way your body moves | Your ski edge scoops the snow, and your speed becomes the throw's speed | Every snowball is cut out of your own floor |
| Loop | Read, catch, swing, let go, win back ground | Drop in, carve, scoop, throw at the top of the wall | Dig, throw, repair, trap |
| Movement | Run, slide, jump | Skiing in an ice halfpipe | Walking and climbing on changing ground |
| Catch and throw | One button, five throws | Catches only at matching speed | Catches refill your floor |
| Rules | 1v1, one ball, points grow with each catch | 2v2, three balls, timed rounds | 1v1, lose when you run out of floor |
| Powers | Three snowballs, each breaking one habit | Boosts and magnet balls | Ice floor, snow walls |
| Skill ceiling | Two timings, body, depth, bluffing | Very high, like skating games | Planning more than hands |
| Look | White court, two colours | Night halfpipe with floodlights | A board of snow blocks |
| Feasible in time? | Yes | No: ski animation, curved ground, four players | Partly |
| Main risk | The swing must be easy to read | Hard to learn, easy to look clumsy | Slow, and catching hardly matters |

Scores, 1 to 5:

| | Instant fun | Skill | Original | Theme | Spectacle | Easy to start | Depth | Feasible in time | Sum |
|---|---|---|---|---|---|---|---|---|---|
| **A** | 5 | 5 | 4 | 5 | 5 | 4 | 4 | 4 | **36** |
| B | 3 | 5 | 3 | 3 | 5 | 2 | 5 | 1 | 27 |
| C | 3 | 3 | 5 | 5 | 3 | 4 | 4 | 3 | 30 |

**A wins** because catching, dodging and throwing are one movement, it works with one button, and "snowballing" is the rule of the sport itself. It borrows one idea from each of the others: your movement shapes the throw (B), and the court keeps every mark (C).

## Design questions, answered briefly

**A. Fantasy.** 1 You build the danger together and one of you pays. 2 A catch that is already the throw. 3 The swing. 4 Snowballs grow, get heavy, take colour, burst and leave marks. 5 Two timings, body, depth, reading people. 6 A slip catch behind the back, smashed on the way down. 7 Yes, a tap returns the ball. 8 Slip catch, bluff turn, lob and bury, merging an echo. 9 The slip catch on an 8 with the bank at your back. 10 The growing striped ball and the hole.

**B. Movement.** 1 Run, slide, jump; no rolls or wall-running. 2 Full speed in 0.12 s, and presses count at the moment they happen. 3 Through slides, jumps and the push of heavy balls. 4 It leaves tracks and trenches, for show only, so the court stays fair. 5 That is the main rule. 6 Steps match speed, planted feet stay put. 7 Three moves, five results. 8 It always faces the rival, pulls back as the ball grows.

**C. Handling.** Kept: timed catch, catch and counter, curve, air catch, wall bounces, growing ball, charge through movement. Dropped: sculpting while running, knocking balls out with a second ball, steering in flight, tricks for show.

**D. Rules.** 1 1v1. 2 First to 15. 3 Points. 4 Timing and reach; each adds value. 5 The loser serves, with a heavier ball if they dare. 6 One ball, and a miss locks your hands. 7 A short window, less time to read, and the push back. 8 One ball, two people, two colours. 9 Every catch raises the stakes. 10 One heavy ball can decide everything, in silence.

**E. Powers.** 1 Earned in play, won from rivals. 2 Little: rhythm, not strength. 3 All can be caught. 4 Yes, and stolen. 5 Echoes merge, crystals use the walls. 6 A double, clear ice, a frozen stop. 7 One per three perfect catches.

**F. Progression.** 1 Yes, techniques only. 2 It changes what the rival must watch. 3 Yes, three. 4 Your special and your dye. 5 Yes, five matches. 6 Same body and numbers for all. 7 Styles, clean wins, match pictures. 8 One new idea per match.

**G. Art.** 1 Two colours on white. 2 Low sun, blue shade, marks that stay. 3 Plain wool, big mitts, hand-made poses. 4 Light and surroundings. 5 Weight, a short freeze, the hole. 6 Circling ball, deep thump, cowbells. 7 Models and light from Blender, few effects, done well.
