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
- **The perfect catch.** Whoever presses in the very moment the ball arrives is not pushed, throws faster and fills two of the three dots of the special snowball instead of one. Whoever simply holds the button catches it as well, only not perfectly.
- **Weight.** An ordinary catch pushes you back, further for a heavier ball. If your back is at the snowbank, you are buried and lose the rally. So you can lob someone deep and then hit them with something heavy.
- **The slip catch.** Slide out of the way at the last moment and catch the ball behind your back as it passes. Hardest catch, fastest first turn. This is the move people will remember.

**Beginner:** runs into the circle with the button down and lets go. That is a rally, within half a minute. **Expert:** chooses the body, the turn, the place and the bluff on every exchange, and catches perfectly.

**What you see on the snow, and only you:** a lane in your dye, the exact way your ball will take, ending in the marker. A lane in the rival's dye, the way theirs comes. A circle: stand anywhere in it with open mitts and the ball is yours; it lights up when you do. A ring that closes on the circle as the ball arrives. Three arcs round your feet, one for each turn. Stripes where a ball this heavy would push you into the bank. None of it guesses: a test puts somebody in every corner of the circle, for all five throws, and the ball has to stick at the moment the ring says.

## Rules

1. Nobody crosses the blue line. The side walls are ice, so balls bounce off them. The bank behind each player is soft snow and swallows the ball.
2. A new ball is worth 1. Every catch adds 1, up to 9. It also grows, speeds up and gets heavier.
3. Hit your rival: you score the ball's full value. Get it past them into the bank: half, rounded up. So a dodge is a way out, at a price.
4. Nothing you do after letting go changes your throw, and running never does.
5. Whoever lost the last rally serves, and may pack a heavier first ball (1 to 3). That is the comeback tool. Your athlete, the ball and the throws never change with the score. The rivals do react to it, as people do: behind they pull themselves together, in front they get careless (at eight points a tenth quicker or slower to see, a third fewer or more dropped balls). The harder the level, the less the score gets to them.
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
| Push back | 0.13 m per point of value, 2.5 times that from an Avalanche Snowball, none on a perfect catch |
| Elbow room | nobody swings a ball through the ice: beside the wall a heavy one takes you up to a metre towards the middle |

**Controls:** WASD run, mouse aim left and right, left button catch / swing / let go, Q and E lean, Shift slide, Space jump, right button or F special snowball, 1 to 4 or the wheel choose which one, Esc pause. The camera always faces the rival, and the marker only ever moves sideways along one line across their half, so there is neither a camera nor a depth to fight with.

## Special snowballs

**When:** every catch fills a dot, a perfect one two. With three dots the right button works at any time, there is no wrong moment. With a ball in your mitts, or while you pack one, it turns special at once. Without one, your next ball will. The display beside you says which of these it is, in one line.

**Which:** you carry every kind you own. Keys 1 to 4 or the wheel choose, also in the middle of a rally.

**What for:** each kind breaks one habit of the defender, and all can be caught. A special is good for one throw: whoever catches it holds an ordinary ball. None of them aims for you. Two of them even ask for a second aim, while the ball waits.

| | What it does | Habit it breaks | How to beat it | Look |
|---|---|---|---|---|
| **Avalanche Snowball** | Gains three points on its way (up to 9), gets 8 % faster with each, and shoves whoever catches it 2.5 times as far | "I just hold the button" | Step off the stripes before you catch it, or catch it perfectly | Rolls in its own snow and grows as you watch |
| **Time Snowball** | Stops in the air for 0.7 s just after the line. Meanwhile the thrower may point somewhere else; then it flies on 1.6 times as fast | Rhythm, and running too early | Run up and pluck it: it always hangs where mitts can reach it, however it was thrown | Hangs still, crumbs frozen around it that count down |
| **Echo Snowball** | The same throw comes again 1.1 seconds later, to wherever the thrower points by then. The full value if it hits, half if it gets past | "Catch and throw back at once" | Hold on to the first: the second melts into it and makes it heavier | A pale double |
| **Crystal Snowball** | Clear ice, at least 25 m/s, however light it is. Past the receiver it bounces off the bank, straight to where they stood in that moment | "Past me is over" | Catch it in front, or keep moving once it is behind you | Clear ice, dye bands inside |

Nothing may cover the ball, and every special is a snowball in name and behaviour. Each is shown and tried in the warm-up before the first match that needs it, both ways: how to answer it and how to use it.

## Rivals, tournament, ending

Your grandmother Oda taught you this game. The first picture shows the snowbank behind her house with a row of child-sized holes in it: you, every winter. She gives you the first lesson, and she is also the reigning champion.

| | Style | What you learn | Dye | Special you win |
|---|---|---|---|---|
| Lesson: **Oda** | Patient | Catch, swing, let go | Beet pink | Avalanche |
| 1 **Bruno** | Winds up one or two turns, throws straight | Catching, placing a throw | Onion orange | |
| 2 **Sanna** | Leans into everything, so everything bends | Reading a bend | Spruce green | Time |
| 3 **Pim** | Small, slides and slips | Low balls, sliding catch | Lichen violet | Echo |
| 4 **Magnus** | Stands deep, throws high, lets heavy balls do the work | Lobs, smashes, the stripes | Soot black | Crystal |
| Final: **Oda** | Uses everything, all four specials too, and waits for your favourite throw | | Beet pink | |

**Opening.** Eight holes in the bank behind the house, one for every winter, the last one with you still in it. "Every winter since you could walk, she has thrown you into this bank." Oda waves, and the lesson begins: run, catch, slide to a far one, aim and let go, swing, the five throws, a dodge, the perfect catch and a full rally, each with a real ball in the air. If nobody presses at the first catch, the world stands still until you do. "Play" always begins here until a match is won, and Enter leads past it from the first picture on.

**Ending.** The cup is yours, but the game ends where it began. Oda asks for one last ball, as big as you can make it, opens her arms and leaves the first hole anyone has ever seen in her own bank. She climbs out laughing and gives you the old mitts. Until that moment nobody can knock her over behind her house: whatever would hit her, she catches. Afterwards her hole stays there, next to yours.

**After that:** a rally with Oda without points. You two against the count, a little faster every time you get past ten.

There are no strength upgrades. Reach, throws and weight are the same for everybody. The rivals run as fast as you, give or take a few per cent. They slide for what is too far to run to, and so should you.

**How rivals think:** they press the same buttons as you, see the ball with a delay, and make mistakes the way people do: hardly any with a light ball, more with a heavy one, a fast one, one they only just reach, or one they did not expect. Style is a set of preferences: throw, depth, number of turns, how often they go for the point, how often they slip.

**They remember where you throw** (`src/ai/memory.ts`), from nothing but the balls you have already thrown. They try seven simple guesses: left, middle, right, the same again, the other side, wherever they are not, or straight at them. A guess that keeps being right makes them see the next ball sooner, and step to that side while they wait. Whoever always throws into the gap gets one on purpose: they stand beside the middle and are on their way before you let go. All of that can be seen, and it works the other way round too: a rival who is sure and wrong starts late. Bruno pays the least attention, Oda the most. With light balls they build the rally up with you; the heavier it gets, the more often they throw next to the ice, where you are not. If you lose, the result says how many of your throws they knew, or names the mistake that cost you most points.

**Five levels:** Easy, Normal, Hard, Very hard, Near impossible. You choose one on the page of the cup, and five dots under every rival show the highest one you have beaten them on. The rules, the court, the ball and your athlete are the same on all of them. A level changes eyes, hands and head only: how soon a rival sees where the ball goes, how exact their hands are, how often a ball slips away, how often they go for the point, how many throws they think of before they take the one that is hardest to get, and how well they use a special. On Very hard everybody also has the Avalanche Snowball, on Near impossible everybody has all four, nobody drops anything, and it is meant to be exactly what it is called. After a clear win the game offers the level above, after a defeat the one below, and after two defeats on Easy a slower game. It never changes anything without asking.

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
  - Sixteen ways to play that never change were tried against all five rivals. None of them did better than mixing against everybody, and most were far worse. One was left standing: spinning every ball three times won 70 % against Bruno, where mixing won 59 to 65. It was written down here as his weakness. That was a mistake, as the next round showed.
- **Then the ball with the most spin won everything, and the special snowballs nothing.** The same person beat the harder rivals as well, three turns on every ball, and said that nobody could tell when the special snowballs work and that they were no use anyway. Measured, all of it was true: with sharper test players three turns won 77 to 93 % against Bruno, a match saw less than one special, and it often did worse than a plain throw. Since then:
  - A ball that takes long to come round gives the other side time as well. Rivals who watch it circle calm down, read it sooner and drop less, and they get used to your number of turns, as people do. They also wind up themselves.
  - Every catch fills the charge, not only perfect ones, and the right button works whenever it is full. The special you get is stronger, lasts one throw instead of wandering back and forth, and you may choose which one while you play. There are four now, and the first is yours from the start.
  - Three levels were one too few and all of them too kind. Now there are five, and the names mean what they say.
- **Near impossible was not.** A test player with quicker eyes than nearly anybody, who never drops a ball, was sent against it with forty tricks, each repeated all match long: five kinds of throw at four places, with one turn or three. Mixing got it nowhere, but one trick won up to 96 %: throwing high. A Time Snowball lobbed that way hung more than four metres up, where nobody could reach it and the rivals just ran underneath. It now hangs within reach however it is thrown, which is also what the circle on the snow promises. The same search found that they took a growing ball for as big as it had been when it left, and that they only ran sideways for a high one that came down behind them. On the lower levels it found that Pim could be beaten by throwing straight at him, so now they remember that as well. The last hole was the Echo Snowball: thrown to one corner, and its echo sent to the other at the last moment, it still won four matches out of five with nothing else. The rivals were diving, and in one dive out of six exactly the wrong way, because the steering that brakes a run also turned the dive round. Now they dive at the ball, the echo leaves 0.1 s later, and with nothing but echoes the same player wins less than one match in a hundred.
- **The court became narrower and the ball grows more gently** than first written down (11 m, 14 m/s, 6 %). When two computer players played each other for the first time, half of all points came from throws into a corner that nobody could have reached: the court's fault, not the players'. Now it is 9.5 m, 12 m/s and 4.2 %.
- **The hole in the bank** first had straight arms and looked like a cross. It is a star now.
- **Our own ball instead of a physics engine:** bending, skimming and swinging follow the rules of the sport. The path between two steps is always checked, so nothing fast flies through anyone. A test does that at 40 m/s.
- **The whoosh came too early in the slower game.** It tells you when to let go, but it was started as if time ran at full speed: 0.13 s early at 70 %, and only there, where people need it most. Now a test measures it at every speed.
- **A ball swung beside the ice went through the ice.** Whoever swings one there now steps aside, as you would.
- **The replay of the last ball is no film.** The same presses give the same match, so the rules simply play that exchange again, on the snow as it was before, for two cameras that are not allowed to help you while you play.
- **The points covered the best moment.** “+5” stood in the middle of the picture, exactly where somebody was flying into the snowbank. It is splashed on the free side of that bank now, like the dye, and beside you when the camera turns round to show you in your own.
- **Lanterns are numbers in a list, not lights of the scene.** That way day, dawn and night share one set of shaders. Together with some smaller changes this shortened the first start in Firefox from 14.6 to 8.5 seconds.

**Balance, measured** with test players that stand for people, 200 matches for every number, carrying the special snowballs you would have by then. The beginner sees everything 0.36 s late, seldom slides and lets one ball in sixteen slip. The good one sees 0.28 s late and hardly drops anything. The sharp one sees 0.22 s late, slides for every second far ball and seldom errs: the best that can be expected of a person. All three keep the button down early and mix their throws. The last one is as good as anybody could be: it sees 0.18 s late, never lets a ball slip, and three of its four catches are perfect. They win:

| Rival | Easy: beginner | Easy: good | Normal: good | Normal: sharp | Hard: sharp | Very hard: sharp | Near impossible: the last one |
|---|---|---|---|---|---|---|---|
| Bruno | 76 % | 93 % | 52 % | 90 % | 52 % | 18 % | 0 % |
| Sanna | 86 % | 98 % | 69 % | 90 % | 47 % | 4 % | 0 % |
| Pim | 57 % | 90 % | 53 % | 80 % | 43 % | 6 % | 0 % |
| Magnus | 67 % | 89 % | 42 % | 81 % | 38 % | 4 % | 0 % |
| Oda, one set | 51 % | 78 % | 40 % | 67 % | 28 % | 2 % | 0 % |

The sharp one won nothing at all on Near impossible either, and scored not even one point in most matches.

**Is there one trick that always works?** Two were found by a person, so both are measured every time. On Hard, spinning every ball three times wins 52, 36, 40, 30 and 20 % against the five of them, and doing that always next to the ice 31, 21, 21, 19 and 8 %: never more than mixing. Then forty single tricks, 30 matches each: the best one wins 53 % against Bruno, 47 % against Sanna and 43 % against Magnus, the average of all forty between 13 and 31 %. Only Pim has a real weak spot, straight at him, and the page of the cup says so. On Near impossible all forty were played by the last one as well: 0 %, but for two single matches.

**Is a special worth it?** The same sharp person on Hard with none at all, and then with one kind only: 44 % against Bruno without, 52 with Avalanche, 63 with Time, 51 with Echo, 58 with Crystal; against Oda 17 % without, then 27, 32, 26 and 20. A plain throw ends the rally about one time in ten, a special between one in five and two in five. You get four or five of them in a match.

A match lasts 60 to 80 s of play, a set against Oda 50 s. `node tools/people.ts` prints the numbers again. Nobody has to stop at a rival: the level can be changed before every match, and there is a slower game. Whoever has won the cup can also run it at 115 %.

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

**E. Powers.** 1 Earned in play, won from rivals. 2 A decision more: when, which one, and where to while it waits. 3 All can be caught. 4 Yes. 5 Echoes merge, avalanches bury, crystals use the bank. 6 A ball that grows, a frozen stop, a double, clear ice. 7 One for three catches, sooner with perfect ones.

**F. Progression.** 1 Yes, techniques only. 2 It changes what the rival must watch. 3 Yes, four. 4 Which special you use when, and your dye. 5 Yes, five matches. 6 Same reach, throws and weight for all. 7 Styles, clean wins, match pictures. 8 One new idea per match.

**G. Art.** 1 Two colours on white. 2 Low sun, blue shade, marks that stay. 3 Plain wool, big mitts, hand-made poses. 4 Light and surroundings. 5 Weight, a short freeze, the hole. 6 Circling ball, deep thump, cowbells. 7 Models and light from Blender, few effects, done well.
