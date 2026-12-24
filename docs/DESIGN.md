# FROST HEAVE: the design

## The game in short

> **Catch the snowball, swing it round, heave it back. Every catch makes it bigger.**

Two athletes, one ball, a white court. The ball never stops: you catch it, it swings round your body, and you let it go again, heavier and faster each time. It is worth one more point with every catch, so the longer you both keep it alive, the more it costs whoever fails. The loser of the rally is knocked into the snowbank and leaves a person-shaped hole that stays there for the whole match.

- **Genre:** one-on-one arcade sport, third person, mouse and keyboard, 15 to 20 minutes for the tournament.
- **Name:** "frost heave" is the real term for ground that swells as it freezes, and to heave is to throw something heavy. I found no game with that name on Steam or itch.io.
- **Ten-second clip:** two people swing a striped snowball that keeps growing, until one of them flies through the snowbank in a cloud of coloured powder.

## The signature mechanic: the heave

One mouse button. **Hold** it and your mitts are open: whatever comes within reach sticks. **Keep holding** and the ball swings round your body. **Let go** and it leaves at once, straight to where you point.

One rule decides the throw: **the ball does what your body is doing when you let go.**

| Your body | The throw | Beats | How to answer it |
|---|---|---|---|
| Standing or running | **Drive**: fast and straight | Slow readers | Good timing |
| Leaning to one side | **Curve**: bends out to that side, then back to where you aimed | Someone already moving | Go to the circle, not to the ball |
| Sliding | **Skimmer**: ankle height, only caught standing right behind it | People who stand still | Slide into the catch, or jump it |
| Jumping, on the way up | **Lob**: high and deep | People near the line | Run back, or catch it in the air |
| Jumping, on the way down | **Smash**: hits the snow in front of the rival and kicks up | People who stand deep | Step forward |

What makes it deep:

- **Turns.** The further the ball goes round, the faster it leaves, but every turn gives your rival time. After three it crumbles. Nobody knows when you will let go, so waiting is also the bluff.
- **The whoosh.** You hear the ball circle your head. Letting go exactly on the whoosh gives a clean, faster throw.
- **The perfect catch.** Whoever presses in the very moment the ball arrives is not pushed, throws faster and fills a third of the special snowball. Whoever simply holds the button catches it as well, only not perfectly.
- **Weight.** An ordinary catch pushes you back, further for a heavier ball. If your back is at the snowbank, you are buried and lose the rally. So you can lob someone deep and then hit them with something heavy.
- **The slip catch.** Slide out of the way at the last moment and catch the ball behind your back as it passes. Hardest catch, fastest first turn. This is the move people will remember.

**Beginner:** runs into the circle with the button down and lets go. That is a rally, within half a minute. **Expert:** chooses the body, the turn, the place and the bluff on every exchange, and catches perfectly.

**What you see on the snow, and only you:** a lane in your dye, the exact way your ball will take, ending in the marker. A lane in the rival's dye, the way theirs comes. A circle: stand anywhere in it with open mitts and the ball is yours; it lights up when you do. A ring that closes on the circle as the ball arrives. Three arcs round your feet, one for each turn. Stripes where a ball this heavy would push you into the bank. None of it guesses: a test puts somebody in every corner of the circle, for all five throws, and the ball has to stick at the moment the ring says.

## Rules

1. Nobody crosses the blue line. The side walls are ice, so balls bounce off them. The bank behind each player is soft snow and swallows the ball.
2. A new ball is worth 1. Every catch adds 1, up to 9. It also grows, speeds up and gets heavier.
3. Hit your rival: you score the ball's full value. Get it past them into the bank: half, rounded up. So a dodge is a way out, at a price.
4. Nothing you do after letting go changes your throw, and running never does.
5. Whoever lost the last rally serves, and may pack a heavier first ball (1 to 3). That is the comeback tool. Your athlete, the ball and the throws never change with the score. The rivals do react to it, as people do: behind they pull themselves together, in front they get careless (at eight points a tenth quicker or slower to see, a third fewer or more dropped balls).
6. First to 15 wins. The final is best of three sets to 11. Under four seconds between rallies.

One exchange takes about three seconds, a rally 10 to 25: read the rival's body, get in line, catch, swing, let go, win back ground.

**The numbers, after tuning** (all of them live in `src/sim/tune.ts`)

| | |
|---|---|
| Court | 20 x 9.5 m |
| Run | 7 m/s forwards, 6.5 sideways, 5.5 backwards; full speed in 0.12 s; 70 % of it while the ball swings |
| Slide | 4 m in 0.45 s, again after 0.7 s |
| Jump | 0.8 s in the air |
| Catch | as long as the button is down, at least 0.25 s, and up to 0.12 s late; perfect within 0.045 s either way; reach 1.3 m to the skin of the ball, 0.5 m for one along the snow, 1.9 m in a slide |
| Slip catch | up to 0.12 s after the ball has passed, only while sliding; the first turn is a quarter faster |
| Throw | leaves 0.05 to 0.14 s after you let go, along the lane you saw in that moment |
| Ball | 12 m/s, +4.2 % per point of value, +10 % for a perfect catch, +12 % for a clean release, +12 % for every turn, never above 28 m/s; radius 0.16 to 0.55 m |
| One turn | 0.5 s for a light ball, 0.75 s for a heavy one |
| Push back | 0.13 m per point of value, none on a perfect catch |
| Elbow room | nobody swings a ball through the ice: beside the wall a heavy one takes you up to a metre towards the middle |

**Controls:** WASD run, mouse aim left and right, left button catch / swing / let go, Q and E lean, Shift slide, Space jump, right button or F special snowball, Esc pause. The camera always faces the rival, and the marker only ever moves sideways along one line across their half, so there is neither a camera nor a depth to fight with.

## Special snowballs

Three perfect catches earn one. You carry one kind into a match, the last one you won. Press the right button while the ball is in your mitts and it turns special. Each kind breaks one habit of the defender and all can be caught: **an ordinary catch lets the power out, a perfect one keeps it in the ball for you**.

| | What it does | Habit it breaks | How to beat it | Look |
|---|---|---|---|---|
| **Echo Snowball** | The same throw comes again 0.6 s later. The echo counts half, and only if it hits you | "Catch and throw back at once" | Hold on to the first: the second melts into it | A pale double |
| **Time Snowball** | Stops in the air for 0.7 s just after it has crossed the line, then flies on at double speed | Rhythm | The beat is always the same length, and it ticks twice | Hangs still, snow frozen around it |
| **Crystal Snowball** | Clear ice that bounces off both banks and breaks at the third. Whoever it strikes loses the full value, also from behind, also the one who threw it | "Past me is over" | Its path is drawn faintly on the snow | Clear ice, dye bands inside |

Nothing may cover the ball, and every special is a snowball in name and behaviour.

## Rivals, tournament, ending

Your grandmother Oda taught you this game. The first picture shows the snowbank behind her house with a row of child-sized holes in it: you, every winter. She gives you the first lesson, and she is also the reigning champion.

| | Style | What you learn | Dye | Special you win |
|---|---|---|---|---|
| Lesson: **Oda** | Patient | Catch, swing, let go | Beet pink | |
| 1 **Bruno** | Winds up one or two turns, throws straight | Catching, placing a throw | Onion orange | |
| 2 **Sanna** | Leans into everything, so everything bends | Reading a bend | Spruce green | Time |
| 3 **Pim** | Small, slides and slips | Low balls, sliding catch | Lichen violet | Echo |
| 4 **Magnus** | Stands deep, throws high, lets heavy balls do the work | Lobs, smashes, the stripes | Soot black | Crystal |
| Final: **Oda** | Uses everything and waits for your favourite throw | | Beet pink | |

**Opening.** Eight holes in the bank behind the house, one for every winter, the last one with you still in it. "Every winter since you could walk, she has thrown you into this bank." Oda waves, and the lesson begins: run, catch, slide to a far one, aim and let go, swing, the five throws, a dodge, the perfect catch and a full rally, each with a real ball in the air. If nobody presses at the first catch, the world stands still until you do.

**Ending.** The cup is yours, but the game ends where it began. Oda asks for one last ball, as big as you can make it, opens her arms and leaves the first hole anyone has ever seen in her own bank. She climbs out laughing and gives you the old mitts. Until that moment nobody can knock her over behind her house: whatever would hit her, she catches. Afterwards her hole stays there, next to yours.

**After that:** a rally with Oda without points. You two against the count, a little faster every time you get past ten.

There are no strength upgrades. Reach, throws and weight are the same for everybody. The rivals run as fast as you, give or take a few per cent. They slide for what is too far to run to, and so should you.

**How rivals think:** they press the same buttons as you, see the ball with a delay, and make mistakes the way people do: hardly any with a light ball, more with a heavy one, a fast one, one they only just reach, or one they did not expect. Style is a set of preferences: throw, depth, number of turns, how often they go for the point, how often they slip.

**They remember where you throw** (`src/ai/memory.ts`), from nothing but the balls you have already thrown. They try six simple guesses: left, middle, right, the same again, the other side, or wherever they are not. A guess that keeps being right makes them see the next ball sooner, and step to that side while they wait. Whoever always throws into the gap gets one on purpose: they stand beside the middle and are on their way before you let go. All of that can be seen, and it works the other way round too: a rival who is sure and wrong starts late. Bruno pays the least attention, Oda the most. With light balls they build the rally up with you; the heavier it gets, the more often they throw next to the ice, where you are not. Every special snowball is shown and tried in a short warm-up before the match that needs it. If you lose, the result says how many of your throws they knew, or names the mistake that cost you most points. After a defeat the game offers easier rivals, and if those win twice in a row, a slower game. It never does either without asking.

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

- **The first person who played it could not aim.** The finished game had passed every test, and still it felt as if nobody was steering. A throw left on the next pass of the ball, up to three quarters of a second after letting go, and running for a moment bent it, so the drawn path jumped about and the same hand never gave the same throw twice. Catching wanted a press within 0.2 s and locked your hands if you missed, and nothing showed where to stand. All of that is gone:
  - Letting go is the throw. What you saw in that moment is what flies, whatever you do next. The last test with a real mouse still found a hole in that: the marker was read when the next picture was made, so a hand that flew on right after letting go took the ball along. Now every press keeps where the marker was and how you leaned. A lean also outlasts its key by a tenth of a second, because fingers never let go in the same moment.
  - Straight is the rule. Only leaning on purpose, with Q or E, bends a ball.
  - The mouse moves one thing in one direction. Depth, once aimed as well, now belongs to the kind of throw.
  - An open mitt stays open. Timing no longer decides whether you catch, only how well.
  - Lane, circle, ring and stripes say where the ball goes, where to stand, when it is there and where not to be.
  - Heavy balls push about half as far, everything flies a little slower, and the rivals got slower legs and human mistakes.
- **Then one throw won everything.** Now that the same person could aim, they beat the first three rivals 15:2, 15:0 and 15:2, by throwing next to the ice every single time, and said that this was no fun. They were right. Rivals with slow legs who fumble whatever they had to run for lose exactly those balls, and they counted what kind of throw you like, never where it goes. The computer players used for measuring had not shown it, because none of them played like that. So the first step was one that does: always next to a barrier, on the side where the rival is not. It won 100, 100 and 97 %, much like the person. Since then:
  - The rivals got their legs back, slide for far balls, hardly drop light ones, remember where you throw and leave gaps on purpose.
  - They go for the point themselves. A rally now has four or five catches in the middle instead of two or three, and every second one ends with a ball worth seven or more.
  - Because you now have to reach the far ones too, the lesson teaches the slide, and the dashed circle comes when it is almost too late to run.
  - Sixteen ways to play that never change were tried against all five rivals. None of them does better than mixing against everybody, and most are far worse. Each of the first three has something they like least, and the game tells you what: spinning every ball three times wins 70 % against Bruno, where mixing wins 59 to 65, and only 16 % against Oda.
- **The court became narrower and the ball grows more gently** than first written down (11 m, 14 m/s, 6 %). When two computer players played each other for the first time, half of all points came from throws into a corner that nobody could have reached: the court's fault, not the players'. Now it is 9.5 m, 12 m/s and 4.2 %.
- **The hole in the bank** first had straight arms and looked like a cross. It is a star now.
- **Our own ball instead of a physics engine:** bending, skimming and swinging follow the rules of the sport. The path between two steps is always checked, so nothing fast flies through anyone. A test does that at 40 m/s.
- **The whoosh came too early in the slower game.** It tells you when to let go, but it was started as if time ran at full speed: 0.13 s early at 70 %, and only there, where people need it most. Now a test measures it at every speed.
- **A ball swung beside the ice went through the ice.** Whoever swings one there now steps aside, as you would.
- **The replay of the last ball is no film.** The same presses give the same match, so the rules simply play that exchange again, on the snow as it was before, for two cameras that are not allowed to help you while you play.
- **The points covered the best moment.** “+5” stood in the middle of the picture, exactly where somebody was flying into the snowbank. It is splashed on the free side of that bank now, like the dye, and beside you when the camera turns round to show you in your own.
- **Lanterns are numbers in a list, not lights of the scene.** That way day, dawn and night share one set of shaders. Together with some smaller changes this shortened the first start in Firefox from 14.6 to 8.5 seconds.

**Balance, measured** with test players that stand for people, 1,000 matches for every number, always carrying the special snowball you would have by then. The quick one sees everything 0.28 s late, keeps the button down and hardly drops anything; the results 15:2, 15:0 and 15:2 fit somebody like that. The slower one sees 0.36 s late and seldom slides. The beginner is as slow, lets one ball in six slip, only throws straight and aims at the rival as often as past them:

| Rival | Quick, mixes the throws | Quick, always next to the ice | Slower, mixes | Slower, easy rivals | Beginner, easy rivals |
|---|---|---|---|---|---|
| Bruno | 65 % | 44 % | 26 % | 83 % | 60 % |
| Sanna | 58 % | 34 % | 23 % | 75 % | 43 % |
| Pim | 52 % | 20 % | 21 % | 70 % | 42 % |
| Magnus | 54 % | 16 % | 18 % | 65 % | 36 % |
| Oda, one set | 40 % | 10 % | 12 % | 60 % | 35 % |

Before, the quick one who always throws next to the ice won between 93 and 100 % against everybody. In between there is no cliff: with nine, seven, five and none out of ten throws next to the ice, that person wins about 50, 55, 57 and 60 % against Bruno and 16, 24, 33 and 41 % against Oda (`node tools/people.ts` prints it). A match lasts 75 to 90 s of play, a set against Oda 55 s. Because rivals who are behind pull themselves together, about two in five matches end within five points; without that it is one in four.

Nobody has to stop at a rival: easier ones are one click away after a defeat and in the settings, and there is a slower game. A match won against hard rivals always counts for more than an easy one. Whoever has won the cup can also run the game at 115 %.

## What the research changed

| Game | What it does well | What we take from it |
|---|---|---|
| Rematch | You aim every pass yourself, and holding the ball exposes you | No automatic aim. Holding the ball slows you down and shows your plan |
| Rocket League | A grappling hook was tested and cut because players repeated the same move; boost stayed because it grows with skill | No move that always works. One physical rule that keeps giving new results |
| Knockout City | Throwing and catching rest on position and timing; sound helps you time a catch; fake throws break your timing | Catching is the centre. Sound leads the timing. Holding on for an extra turn is the fake |
| Windjammers | Waiting weakens a throw, and an uncaught lob scores | Every throw trades time against strength. Getting past someone scores too |
| Sifu | Hand-made key poses, readable first; a well-timed parry opens a counter; a broken guard leaves you open | The body shows what is coming. A perfect catch opens the best throw |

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

**B. Movement.** 1 Run, slide, jump; no rolls or wall-running. 2 Full speed in 0.12 s, presses count at the moment they happen, and a throw is what you saw when you let go. 3 Through slides, jumps and the push of heavy balls. 4 It leaves tracks and trenches, for show only, so the court stays fair. 5 That is the main rule. 6 Steps match speed, planted feet stay put. 7 Three moves, five results. 8 It always faces the rival, pulls back as the ball grows.

**C. Handling.** Kept: timed catch, catch and counter, curve, air catch, wall bounces, growing ball, charge through movement. Dropped: sculpting while running, knocking balls out with a second ball, steering in flight, tricks for show.

**D. Rules.** 1 1v1. 2 First to 15. 3 Points. 4 Timing and reach; each adds value. 5 The loser serves, with a heavier ball if they dare. 6 One ball, always moving. 7 Weight, less time to read, and the push back. 8 One ball, two people, two colours. 9 Every catch raises the stakes. 10 One heavy ball can decide everything, in silence.

**E. Powers.** 1 Earned in play, won from rivals. 2 Little: rhythm, not strength. 3 All can be caught. 4 Yes, and stolen. 5 Echoes merge, crystals use the walls. 6 A double, clear ice, a frozen stop. 7 One per three perfect catches.

**F. Progression.** 1 Yes, techniques only. 2 It changes what the rival must watch. 3 Yes, three. 4 Your special and your dye. 5 Yes, five matches. 6 Same reach, throws and weight for all. 7 Styles, clean wins, match pictures. 8 One new idea per match.

**G. Art.** 1 Two colours on white. 2 Low sun, blue shade, marks that stay. 3 Plain wool, big mitts, hand-made poses. 4 Light and surroundings. 5 Weight, a short freeze, the hole. 6 Circling ball, deep thump, cowbells. 7 Models and light from Blender, few effects, done well.
