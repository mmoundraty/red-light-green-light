# Assignment 2: The Game

In [Assignment 1](assignment-1.md), you made two LEDs follow a traffic light in Roblox. In this assignment, you will turn that traffic light into a playable single-player game.

The player waits for a countdown, then runs for the finish line. Moving during a red light means they lose. The LEDs react to the countdown, the result and the reset.

**Read each part completely before you start coding it.** Finish, test and commit each part before moving on.

## Learning Goals

- Detect player movement on the server.
- Track the state of a player and a round.
- Add new messages to a system that already works.
- Blink LEDs without stopping the rest of the Arduino program.
- Send information from the server to the player's screen.
- Turn a working prototype into a finished game.

## How a Round Works

```mermaid
flowchart LR
    A[Countdown] --> B[Green and red alternate]
    B --> C[Result]
    C --> D[Reset]
    D --> A
```

| Stage | Round state | Player state | LEDs |
|---|---|---|---|
| Countdown | `Waiting` | `Waiting` | Both off |
| Green light | `GreenLight` | `Playing` | Green on |
| Red light | `RedLight` | `Playing` | Red on |
| Result: win | | `Won` | Green blinks |
| Result: loss | | `Eliminated` | Red blinks |
| Reset | `Finished` | | Both blink together |

A round can end in three ways: the player reaches the finish line, moves during a red light, or runs out of time. Running out of time counts as being eliminated.

## Files

| File | Part | What to do |
|---|---|---|
| `roblox/src/shared/GameConfig.luau` | 1, 2, 3 | Add settings |
| `roblox/src/server/services/MovementDetector.luau` | 1 | Edit |
| `roblox/src/server/services/RoundService.luau` | 1 to 5 | Edit |
| `roblox/src/shared/PlayerState.luau` | 2 | Create |
| `backend/src/config.py`, `server.py`, `serial_bridge.py` | 4, 7 | Edit |
| `backend/tests/` | 4, 7 | Add tests |
| `arduino/red_light_green_light/` | 4 | Edit |
| `roblox/src/client/Main.client.luau` | 5, 6 | Edit |
| `roblox/src/client/controllers/UIController.luau` | 5 | Edit |
| `roblox/src/client/controllers/AnimationController.luau` | 6 | Edit |

## Before You Start

- **You only need hardware for Part 4.** Until then, leave the Arduino unplugged and the Python programs off. Studio will show `Could not send light state` warnings, which are harmless.
- **Save your place in Studio.** Rojo only copies your scripts. Anything you build in Studio, such as the finish line, exists only in the place file.
- **Don't add anything inside the `Server`, `Shared` or `Client` folders in Studio.** Rojo controls those and may delete it.

---

## Part 1: Movement Detection

**Goal:** print a message when the player moves during a red light. Nobody loses yet.

### `GameConfig.luau`

Add two settings. These are starting values, so change them if the game feels unfair.

| Setting | Value | Meaning |
|---|---|---|
| `GracePeriodSeconds` | `0.5` | Time to stop after the light turns red |
| `MovementToleranceStuds` | `0.5` | How far the player may drift |

### `MovementDetector.luau`

**`MovementDetector.getPosition(player: Player): Vector3?`**

- Return the position of the character's `HumanoidRootPart`.
- Return `nil` if the character or that part doesn't exist yet.

**`MovementDetector.hasMoved(startPosition: Vector3, currentPosition: Vector3): boolean`**

- Return `true` if the distance between them is greater than the tolerance.

### `RoundService.luau`

During each red light:

- Wait for the grace period, then save the player's position.
- Keep checking until the light ends. Print `MOVED!` the first time the player has moved, and only once per red light.
- The red light must still last `LightDurationSeconds` in total, including the grace period.

### Hints

- The server starts before the player has joined. What should your code do when there is no player yet?
- Subtracting two positions gives a `Vector3`. Its `Magnitude` is the distance.
- You can't check for movement during one long `task.wait(5)`. What about many short waits?
- `os.clock()` tells you the time in seconds. How can you use it to know when the light should end?
- Should jumping count as moving? Decide, then test it.

### Test

1. Stand still for a whole red light. Nothing should print.
2. Walk during a red light. `MOVED!` should print once.
3. Run during green and let go just as it turns red. Nothing should print.
4. Check the timestamps. The lights should still change every five seconds.

**Docs:** [Players](https://create.roblox.com/docs/reference/engine/classes/Players) · [Player](https://create.roblox.com/docs/reference/engine/classes/Player) · [Vector3](https://create.roblox.com/docs/reference/engine/datatypes/Vector3) · [os library](https://create.roblox.com/docs/reference/engine/libraries/os)

---

## Part 2: Win and Lose

**Goal:** end the round with a result.

### `PlayerState.luau`

Create this file next to `RoundState.luau`, in the same style. Add `Waiting`, `Playing`, `Won` and `Eliminated`, with values that match their names.

### `GameConfig.luau`

Add `RoundDurationSeconds` with a value of `60`.

### The finish line

In Studio, add a Part to `Workspace` and name it `FinishLine`. Anchor it, turn off `CanCollide` so the player can walk through it, and place it a fair distance from the spawn.

### `RoundService.luau`

- Keep the player's state in one variable. It is `Playing` when the lights start.
- Moving during a red light changes it to `Eliminated`.
- Touching the finish line changes it to `Won`.
- Running out of time changes it to `Eliminated`.
- Once the player has won or lost, nothing can change the result.
- When there is a result, stop the lights and print it, such as `RESULT: Won`.

### Hints

- `Touched` gives you the body part that touched the finish line, not the player. `Players:GetPlayerFromCharacter()` helps.
- `Touched` can fire many times in one second. What stops the player from winning twice?
- What should happen if the player touches the finish line while a red light is on?
- `while true do` never ends. What condition should the loop use now?

### Test

Play four times and check the result each time:

| What you do | Expected result |
|---|---|
| Walk during a red light | `RESULT: Eliminated` |
| Reach the finish line fairly | `RESULT: Won` |
| Stand still until time runs out | `RESULT: Eliminated` |
| Keep walking around after you win | No second result |

Set `RoundDurationSeconds` to a small number to test the time limit faster, then change it back.

**Docs:** [BasePart.Touched](https://create.roblox.com/docs/reference/engine/classes/BasePart) · [Collisions](https://create.roblox.com/docs/workspace/collisions)

---

## Part 3: The Full Round

**Goal:** make rounds repeat by themselves.

### `GameConfig.luau`

| Setting | Value | Meaning |
|---|---|---|
| `CountdownSeconds` | `5` | Time before the lights start |
| `ResultSeconds` | `2` | Time to show the result |
| `ResetSeconds` | `3` | Time before the next countdown |

### `RoundService.luau`

Repeat these stages forever:

1. **Countdown:** the round and the player are `Waiting`. Print each second: `5`, `4`, `3`, `2`, `1`.
2. **Play:** what you built in Part 2.
3. **Result:** print the result and wait `ResultSeconds`.
4. **Reset:** the round is `Finished`. Move the player back to the start, then wait `ResetSeconds`.

Write one small function for each stage. `start()` should only need to call them in order.

### Hints

- `Player:LoadCharacterAsync()` gives the player a fresh character at the spawn. Older tutorials use `LoadCharacter()`, which is deprecated.
- What stops the player from walking to the finish line during the countdown?
- If you connect to `Touched` inside a function that runs every round, how many connections will there be after ten rounds?
- What could go wrong if you keep using a character you saved in a variable before the reset?

### Test

Play three rounds in a row without pressing **Stop**: one win, one loss and one timeout. Each round should start with a countdown, with the player back at the start.

**When this works, you have a complete game.**

**Docs:** [Player.LoadCharacterAsync](https://create.roblox.com/docs/reference/engine/classes/Player) · [Humanoid](https://create.roblox.com/docs/reference/engine/classes/Humanoid) · [Luau functions](https://create.roblox.com/docs/luau/functions)

---

## Part 4: LED Effects

**Goal:** make the LEDs react to every stage of the round. There is no new wiring.

### The new messages

They travel the same path as `GreenLight` and `RedLight`:

| Sent when | State | Serial command | LEDs |
|---|---|---|---|
| The countdown starts | `Waiting` | `O` | Both off |
| The player wins | `Won` | `W` | Green blinks |
| The player loses | `Eliminated` | `E` | Red blinks |
| The reset starts | `Finished` | `F` | Both blink together |

Before you write any code, list every file that has to change. Section 2 of the [learning roadmap](learning-roadmap.md) follows one message through the whole system.

**Work from the LEDs back to Roblox**, and test each piece before moving to the next.

### 4A: Arduino

Add the new command letters and a blink speed of 250 milliseconds to `Config.h`.

Add these functions to `LedController.h` and `LedController.cpp`:

| Function | Requirement |
|---|---|
| `void turnLightsOff()` | Both off |
| `void blinkGreenLight()` | Green starts blinking, red off |
| `void blinkRedLight()` | Red starts blinking, green off |
| `void blinkBothLights()` | Both start blinking together |
| `void updateLeds()` | Called on every `loop()`. Switches the blinking LEDs when it is time |

- A blink continues until the next command arrives.
- Every command must stop the previous blink, including `G` and `R`.
- Do not use `delay()`.

**Hints**

- `millis()` gives the time since the board started. Blinking means asking "has enough time passed since I last switched?"
- What do you need to remember between one `loop()` and the next?
- Store times as `unsigned long`. An `int` on the Uno overflows after about 32 seconds.

**Test** with the Serial Monitor. Send `W`, `E`, `F`, `O`, `G` and `R` in different orders. Each should take effect right away, even in the middle of a blink.

### 4B: Python

- Add the four new states to `config.py`.
- Make `command_for` return the right command for each one.
- Make `parse_light_state` accept them.

**Hint:** both functions are about to get a long `if` / `elif` chain. Could a dictionary or a list make them shorter?

**Tests:** add the new states to the two `parametrize` lists that already contain `config.GREEN_LIGHT` and `config.RED_LIGHT`, in `test_serial_bridge.py` and `test_server.py`. Run them **before** you change the code and watch the new ones fail.

```bash
python -m pytest
```

Expected result when you finish: `26 passed`.

Then run the broker and the bridge, and publish each state:

```bash
python -m src.mqtt_publisher Won
```

### 4C: Roblox

In `RoundService`, send each new state at the right moment, in the same way you send the lights.

### Test

Run everything, as in Part 6 of Assignment 1, and play one win and one loss. The LEDs should match the table in [How a Round Works](#how-a-round-works). Then stop the Python server and check that the game still runs normally.

**Docs:** [millis](https://docs.arduino.cc/language-reference/en/functions/time/millis/) · [Blink without delay](https://docs.arduino.cc/built-in-examples/digital/BlinkWithoutDelay/) · [pytest parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html)

---

## Part 5: UI

**Goal:** show the player what is happening.

### In Studio

- Add a `RemoteEvent` to `ReplicatedStorage` and name it `RoundUpdate`. Put it next to the `Shared` folder, not inside it.
- Add a `ScreenGui` to `StarterGui` with `TextLabel`s for the status and the time left. Turn off `ResetOnSpawn`.

### Requirements

- The server sends an update when something changes. The client only displays it.
- `Main.client.luau` starts `UIController`.
- `UIController` listens for updates and changes the labels.
- Show the countdown, the current light, the time left, and a win or lose message.

### Hints

- The server uses `FireClient` or `FireAllClients`. The client uses `OnClientEvent`.
- Scripts can't change the copy in `StarterGui` and have the player see it. Where does the player's own copy live?
- The player gets a new character every round. What would happen to your labels if `ResetOnSpawn` were on?
- Why shouldn't the client decide whether the player won?

### Test

Play a win and a loss without looking at the Output window. You should always know what to do and what happened.

**Docs:** [Remote events](https://create.roblox.com/docs/scripting/events/remote) · [On-screen UI](https://create.roblox.com/docs/ui/on-screen-containers) · [ScreenGui](https://create.roblox.com/docs/reference/engine/classes/ScreenGui)

---

## Part 6: Look and Sound

**Goal:** make it feel like a real game. Do these in any order.

- **Arena:** a start area, a field and a clear finish line, with walls so the player can't go around.
- **Lighting:** choose a mood. Could the arena itself change color with the light?
- **Running animation:** set the game's avatars to R6, make the animation in the Animation Editor, publish it, and use it from `AnimationController`.
- **Sound:** at least one for each light, a win and a loss.

### Hints

- Build with simple parts first. Check that the distance feels right before you decorate.
- Every character has an `Animate` script that plays the default animations. The docs show how to replace just the running one.
- Roblox has a newer audio system built on `AudioPlayer`. Many tutorials still use `Sound`. Read the audio docs before you choose.
- The character is replaced every round, so the animation has to be set up again each time.

### Test

Ask someone who has never seen the game to play it without any instructions. Watch where they get confused.

**Docs:** [Lighting](https://create.roblox.com/docs/environment/lighting) · [Animation Editor](https://create.roblox.com/docs/animation/editor) · [Using animations](https://create.roblox.com/docs/animation/using) · [Audio](https://create.roblox.com/docs/audio)

---

## Part 7: Finish Up

**Goal:** fix what's left and make the project easy to show.

- Fix gaps 1 and 2 in section 16 of the [learning roadmap](learning-roadmap.md), and write a test for each.
- Update the README: check off what you finished and remove the "Planned" notes that are no longer true.
- Update the learning roadmap with what you learned in this assignment.
- Record a video with the game and the LEDs visible together.

### Test

Read your README as if you had never seen the project. Could you run it using only what's written there?

---

## Completion Checklist

- [ ] Standing still during a red light is always safe.
- [ ] Moving during a red light always ends the round.
- [ ] Each round has exactly one result.
- [ ] Ten rounds can run in a row without an error.
- [ ] The LEDs match every stage of the round.
- [ ] The game runs normally with the Python server turned off.
- [ ] `python -m pytest` passes, including your new tests.
- [ ] The player always knows what is happening from the screen alone.
- [ ] All temporary test code is gone.

## Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| `attempt to index nil with 'Character'` | The player hasn't joined yet |
| `attempt to index nil with 'Position'` | The character hasn't loaded, or was just replaced |
| The player is eliminated while standing still | The grace period or tolerance is too small, or the character was still falling |
| The red light lasts too long | The grace period was added to the light instead of being part of it |
| The finish line does nothing | Check its name, and that `Touched` is connected |
| The result prints several times | `Touched` fired again, or you connected it once per round |
| A part or `RemoteEvent` you made disappeared | It was inside a folder that Rojo controls, or the place wasn't saved |
| An LED keeps blinking after a new command | That command doesn't stop the previous blink |
| LEDs react late | There is still a `delay()` in the sketch |
| The server replies `400` to a new state | It is missing from `config.py` or `parse_light_state` |
| The UI works once, then stops | It is still using labels from before the reset. Check `ResetOnSpawn` |

For hardware, MQTT and Python problems, see the table in [Assignment 1](assignment-1.md#troubleshooting).

## Design Decisions

- **Single player.** One player means one result per round and only one state to track.
- **The server decides everything.** The client only shows what the server tells it.
- **Roblox controls the timing.** The Arduino blinks until it gets the next command, so it never needs to know how long a stage lasts. This also guarantees that the result blink finishes before the reset blink starts.
- **No new round states.** The countdown is part of `Waiting` and the reset is part of `Finished`.
- **Hardware after gameplay.** The LED effects need wins, losses and a countdown to react to.
