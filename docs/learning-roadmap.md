# Learning Roadmap

This document explains the finished proof of concept: what every part does, why it exists, and the small details that are easy to miss.

You don't need to read it in one sitting. Sections 1 and 2 give you the whole picture. After that, use it as a reference.

**Contents**

1. [The big picture](#1-the-big-picture)
2. [One light change, step by step](#2-one-light-change-step-by-step)
3. [Project structure](#3-project-structure)
4. [Roblox and Luau](#4-roblox-and-luau)
5. [HTTP and the Python server](#5-http-and-the-python-server)
6. [MQTT](#6-mqtt)
7. [Serial communication](#7-serial-communication)
8. [Arduino and C++](#8-arduino-and-c)
9. [Electronics](#9-electronics)
10. [Python tools: `.venv`, packages and `-m`](#10-python-tools-venv-packages-and--m)
11. [Testing](#11-testing)
12. [Git](#12-git)
13. [Values that must match](#13-values-that-must-match)
14. [Running everything](#14-running-everything)
15. [Debugging](#15-debugging)
16. [Known gaps](#16-known-gaps)
17. [Check your understanding](#17-check-your-understanding)
18. [What to learn and build next](#18-what-to-learn-and-build-next)
19. [Glossary](#19-glossary)

---

## 1. The big picture

Roblox decides which light is on. The LEDs on your desk follow it.

```text
Roblox Studio ──HTTP──> server.py ──MQTT──> Mosquitto ──MQTT──> serial_bridge.py ──USB──> Arduino ──> LEDs
   (Luau)               (Python)            (broker)               (Python)               (C++)
```

There are five programs here, and each one has a single job:

| Program | Its one job | What it doesn't know about |
|---|---|---|
| Roblox | Decide the light and announce it | MQTT, serial ports, LEDs |
| `server.py` | Turn an HTTP request into an MQTT message | The Arduino |
| Mosquitto | Pass messages to whoever subscribed | What the messages mean |
| `serial_bridge.py` | Turn an MQTT message into a one-letter command | Roblox |
| Arduino | Turn a letter into an LED | Everything except `G` and `R` |

### Why not connect Roblox straight to the Arduino?

Roblox can't open a USB port. The Uno can't connect to a network by itself. Something has to translate between them, and that's what the Python programs do.

One Python program could have done both jobs. Splitting it in two and using MQTT means you can test, restart or replace each half alone. It also let you learn MQTT, which is one of the project's goals.

### Messages only travel one way

Nothing comes back from the Arduino. When Studio gets a reply, it only means "the Python server accepted this", not "the LED turned on".

---

## 2. One light change, step by step

This is everything that happens when the light turns green.

1. **`RoundService.start()`** prints `GREEN LIGHT`.
2. It calls `task.spawn(HardwareService.sendLightState, RoundState.GreenLight)`. The value being passed is the text `"GreenLight"`.
3. **`HardwareService`** turns `{state = "GreenLight"}` into JSON and sends a `POST` request to `http://localhost:8080/light-state`.
4. **`do_POST`** in `server.py` reads the body of the request and checks the path.
5. **`parse_light_state`** reads the JSON and confirms the state is one it knows.
6. **`publish_light_state`** publishes `GreenLight` to the topic `red-light-green-light/light-state`.
7. The server replies `204`, and `sendLightState` returns `true`.
8. **Mosquitto** passes the message to every subscriber of that topic.
9. **`on_message`** in `serial_bridge.py` decodes the message from bytes to text.
10. **`command_for`** turns `"GreenLight"` into `b"G"`.
11. **`send_light_state`** writes that one byte to the serial port and prints `GreenLight -> G`.
12. **`loop()`** on the Arduino sees that a character arrived, reads it and calls `showGreenLight()`.
13. Pin 9 goes `LOW`, pin 8 goes `HIGH`, and the green LED turns on.

Meanwhile, the Roblox loop didn't wait for steps 3 to 13. It was already counting its five seconds.

The same light looks different at each stage:

| Stage | Green | Type of data |
|---|---|---|
| Output window | `GREEN LIGHT` | Text for people to read |
| `RoundState` | `"GreenLight"` | Luau string |
| HTTP body | `{"state":"GreenLight"}` | JSON |
| MQTT message | `GreenLight` | Bytes containing text |
| Serial | `G` | One byte |
| Pin 8 | `HIGH` | 5 volts |

---

## 3. Project structure

```text
red-light-green-light/
├── roblox/      The game (Luau)
├── backend/     The two Python programs and their tests
├── arduino/     The code on the board (C++)
├── mqtt/        Settings for the broker
├── hardware/    Notes about the physical parts
├── docs/        Documentation
├── .gitignore   Files Git should ignore
├── LICENSE      What others may do with your code
└── README.md    The project's front page on GitHub
```

Each folder is one **subsystem** with its own language and tools. They share no code. They only agree on messages.

### `roblox/`

| File | Status | Purpose |
|---|---|---|
| `aftman.toml` | In use | Lists the tools Aftman should install. Here, Rojo 7.8.1 |
| `default.project.json` | In use | Tells Rojo which folder goes where in Studio |
| `src/server/Main.server.luau` | In use | Starts the server code |
| `src/server/services/RoundService.luau` | In use | The light loop |
| `src/server/services/HardwareService.luau` | In use | Sends light states to Python |
| `src/server/services/MovementDetector.luau` | Empty module | For the real game |
| `src/shared/RoundState.luau` | In use | Names of the round states |
| `src/shared/GameConfig.luau` | In use | Light duration and server address |
| `src/client/Main.client.luau` | Empty | For the real game |
| `src/client/controllers/` | Empty modules | Animations and UI, for the real game |
| `assets/` | Empty | Models, textures, animations, audio |

### `backend/`

| File | Purpose |
|---|---|
| `src/config.py` | Every setting in one place: ports, topic, baud rate, state names |
| `src/server.py` | Receives HTTP, publishes MQTT |
| `src/mqtt_publisher.py` | Connects to the broker and publishes. Used by `server.py`, and can also be run alone |
| `src/serial_bridge.py` | Receives MQTT, writes to the Arduino |
| `tests/` | Automatic checks for the three programs |
| `requirements.txt` | The Python packages this project needs |
| `.env.example` | Empty and unused. A placeholder for future secret settings |
| `.venv/` | This project's private copy of Python. Not in Git |

### `arduino/red_light_green_light/`

| File | Purpose |
|---|---|
| `red_light_green_light.ino` | The main file, with `setup()` and `loop()` |
| `LedController.h` | The list of LED functions that exist |
| `LedController.cpp` | The code inside those functions |
| `Config.h` | Pin numbers, baud rate and command letters |

**Small detail:** the `.ino` file must have the same name as its folder. Arduino IDE requires it.

### Files you didn't write

| You may see | What it is |
|---|---|
| `.gitkeep` | An empty file that keeps an empty folder in Git. Git only tracks files, so an empty folder would disappear |
| `__pycache__/` | Python's saved, pre-processed version of your code. Safe to delete |
| `.pytest_cache/` | pytest's notes from the last run. Safe to delete |

---

## 4. Roblox and Luau

### How files become scripts

**Rojo** copies your files into Studio. The end of the filename decides what each one becomes:

| Filename ends with | Becomes | Runs |
|---|---|---|
| `.server.luau` | Script | By itself, on the server |
| `.client.luau` | LocalScript | By itself, on each player's device |
| `.luau` | ModuleScript | Only when another script requires it |

That's why `RoundService` needs `Main` to start it. A ModuleScript never runs on its own.

`default.project.json` decides where they go:

| Folder | Location in Studio |
|---|---|
| `src/server` | `ServerScriptService.Server` |
| `src/shared` | `ReplicatedStorage.Shared` |
| `src/client` | `StarterPlayer.StarterPlayerScripts.Client` |

The names `Server`, `Shared` and `Client` come from that file. This is why `ServerScriptService.services` failed: `services` is inside `Server`.

`$ignoreUnknownInstances` tells Rojo to leave alone anything in Studio that it didn't create.

### Server, client and shared

- **Server:** one copy, run by Roblox. Players can't see or change this code, so game rules belong here.
- **Client:** one copy on each player's device. Good for UI, animation and input. A cheater can change it, so never trust it.
- **Shared:** modules both sides can use. Put only harmless things here, because players can read them.

`HardwareService` is in `server` because only the server can send HTTP requests.

This is called **server-authoritative** design: the server makes every decision that matters.

### ModuleScripts and `require`

A module builds a table and returns it:

```lua
local RoundService = {}

function RoundService.start() ... end

return RoundService
```

`require(...)` runs the module and gives you that table. It only runs the **first** time. After that, every script on the same side gets the same table.

### Finding things

- `game:GetService("ReplicatedStorage")` gets one of Roblox's top-level services.
- `script` is the current script, and `script.Parent` is the folder it's in.
- Use `script.Parent` for a neighbor in the same folder. It keeps working if the whole folder moves.
- A `local` variable only exists in the file that creates it. `services` from `Main` doesn't exist in `RoundService`.

### `RoundState`: keys and values

```lua
GreenLight = "GreenLight",
```

- The **key** (left) is what you type in code: `RoundState.GreenLight`.
- The **value** (right) is what gets sent to Python.

A misspelled key gives you `nil` without an error on that line, so check spelling first when something is `nil`.

Using `RoundState.GreenLight` instead of typing `"GreenLight"` everywhere means the text is defined once. `Waiting` and `Finished` exist but aren't used yet.

### The loop

```lua
while true do
    print("GREEN LIGHT")
    task.spawn(HardwareService.sendLightState, RoundState.GreenLight)
    task.wait(GameConfig.LightDurationSeconds)
    -- the same for red
end
```

- **Every light needs its own wait.** Without the second one, red would be replaced instantly.
- **Code after the loop never runs**, because the loop never ends. This is also why nothing can go after `RoundService.start()` in `Main`.
- **A loop that never waits freezes Studio.**
- **`task.wait` counts seconds**, and pauses only this script.

### `task.spawn`

`sendLightState` waits for a reply, which can take a couple of seconds when the server is off. `task.spawn` runs it separately, so the loop keeps its rhythm.

```lua
task.spawn(HardwareService.sendLightState, RoundState.GreenLight)
```

There's no `()` after the function name, because you're handing the function over for `task.spawn` to call. The second value becomes its `lightState`.

### `pcall` and errors

`RequestAsync` raises an error if it can't connect. An error normally stops the script, so `pcall` ("protected call") catches it:

```lua
local ok, response = pcall(function()
    return HttpService:RequestAsync(request)
end)
```

| Situation | `ok` | `response` | `sendLightState` returns |
|---|---|---|---|
| Server replied `204` | `true` | The reply, `Success` is `true` | `true` |
| Server replied `400` | `true` | The reply, `Success` is `false` | `false` |
| Server is off | `false` | The error message | `false`, with a warning |

A `400` is a successful conversation with an unhappy answer, so `pcall` still says `true`.

### Limits to remember

- **Allow HTTP Requests** must be on in Experience Settings.
- Use `localhost` in `BackendUrl`, not `127.0.0.1`. The proof of concept guide lists the error Roblox gives for it.
- Each game server can send 500 ordinary HTTP requests per minute. You send 12.
- It only works in Studio. A published game runs on Roblox's computers, where `localhost` means *their* machine, not yours.

---

## 5. HTTP and the Python server

### What a request looks like

HTTP is a question and an answer. Roblox sends something like this:

```text
POST /light-state HTTP/1.1          <- method and path
Content-Type: application/json      <- headers
Content-Length: 22

{"state":"GreenLight"}              <- body
```

| Part | Meaning |
|---|---|
| Method | What kind of request. `POST` sends data, `GET` asks for data |
| Path | Which feature of the server you want |
| Headers | Facts about the request |
| Body | The data itself |

### `localhost:8080`

- **`localhost`** means "this computer". `127.0.0.1` is the same thing as a number.
- **The port** picks which program on that computer. Each listening program needs its own.

Your computer uses four here: `8080` for `server.py`, `1883` for Mosquitto, `34872` for Rojo, and `COM3`, which is a different kind of port for USB serial.

### Status codes

| Code | Meaning | When your server sends it |
|---|---|---|
| `204` | It worked, nothing to send back | Valid light state |
| `400` | Your request is wrong | Unknown state or broken JSON |
| `404` | No such path | Anything but `/light-state` |

In general, 200s mean success, 400s mean the sender made a mistake, and 500s mean the server did.

### `do_POST`, line by line

```python
length = int(self.headers["Content-Length"])
read_output = self.rfile.read(length)
```

- Headers are always text, so `int(...)` is needed.
- You must say how many bytes to read. Otherwise `read` would wait forever for more.
- **The body is read before the path is checked.** If the server replies and closes while data is still unread, Windows may cut the connection before the reply arrives. In a test of 400 wrong-path requests, the old order failed 100 times and this order never did.

Python calls `do_POST` for you whenever a `POST` arrives. The name matters: a `GET` would look for `do_GET`.

Every reply needs both `send_response(...)` and `end_headers()`. Without the second one, the reply is never sent.

**What `self` is:** `self` is this one request. `self.server` is the server handling it. `create_server` stored the MQTT client there, which is why you reach it with `self.server.mqtt_client`.

### `parse_light_state`: never trust input

It rejects three kinds of bad data, in order:

1. Not JSON at all: `json.loads` raises a `ValueError`.
2. JSON, but not a dictionary, such as `[]`: the `isinstance` check catches it.
3. A dictionary with a missing or unknown state: `.get("state")` gives `None` or something unknown.

`data.get("state")` returns `None` when the key is missing. `data["state"]` would raise an error.

`Optional[str]` in the first line means "text, or `None`".

---

## 6. MQTT

### The idea

- A **publisher** sends a message to a **topic**.
- A **subscriber** asks for everything on a topic.
- The **broker** sits in the middle and delivers.

The publisher and subscriber never meet. Neither knows if the other is running.

A topic is just a name, like a channel. Yours is `red-light-green-light/light-state`. You don't create it first. It exists as soon as someone uses it.

### What the broker doesn't do

- **It doesn't check messages.** `ReLight` is delivered as happily as `RedLight`.
- **It doesn't save them for later**, with your settings. If the bridge is off when a message is published, that message is gone.
- **It doesn't tell you if nobody is listening.** `Published GreenLight` only means the broker got it.

### `mosquitto.conf`

```text
listener 1883 127.0.0.1
allow_anonymous true
```

- Line 1: listen on port 1883, only for programs on this computer. Other devices can't connect.
- Line 2: no password needed. This is only safe **because of** line 1.

### paho, the Python library

Two ways to keep a connection alive:

| Function | Behavior | Used in |
|---|---|---|
| `loop_start()` | Runs in the background, and your code continues | `mqtt_publisher.py`, because the server has other work |
| `loop_forever()` | Stays on that line | `serial_bridge.py`, because listening is its only work |

### Callbacks

```python
client.on_connect = on_connect
client.on_message = on_message
```

A **callback** is a function you write but don't call. You hand it over, and paho calls it when something happens. There's no `()` here for the same reason as in `task.spawn`.

- **`on_connect`** runs after each connection. Subscribing here means you're subscribed again automatically after a dropped connection.
- **`on_message`** runs for each message. `message.payload` is bytes.
- **`userdata`** is anything you want paho to hold for you. `run_bridge` gives it the serial port, and it comes back in every callback.

---

## 7. Serial communication

Serial sends data one bit at a time. The USB cable carries it.

### Baud rate

`9600` is the speed in bits per second. Each character takes about 10 bits, so that's about 960 characters per second. Both sides must use the same number, or the Arduino reads the bits at the wrong moments and gets garbage.

You could go faster, but you send one letter every five seconds, so nobody would notice.

### COM ports

Windows gives each serial device a name, such as `COM3`. `COM1` is built into your PC and isn't the Arduino. The name can change if you use a different USB socket, and then you need to update `SERIAL_PORT` in `config.py`.

**Only one program can use a port at a time.** The Serial Monitor, an upload and the bridge all compete for it.

### Why `open_port` sleeps for two seconds

Opening the port makes the Uno restart. While it restarts, it ignores commands. That's also why both LEDs go dark briefly when the bridge starts.

### Bytes and text

| | Looks like | Used for |
|---|---|---|
| Text (`str`) | `"G"` | Comparing and printing |
| Bytes | `b"G"` | Sending between programs |

- `"G".encode()` gives `b"G"`, and `b"G".decode()` gives `"G"`.
- `b"RedLight" == "RedLight"` is `False`. Forgetting to decode makes every message look unknown.

### `write` and `flush`

`write` puts bytes in a waiting area. `flush` waits until they've really been sent. Without it, a short program could end too early.

### `with open_port() as port:`

`with` closes the port automatically at the end, even after an error.

---

## 8. Arduino and C++

### How a sketch runs

- `setup()` runs once, when the board gets power or restarts.
- `loop()` runs again and again, forever.

A normal C++ program starts at `main()`. Arduino has a hidden one that calls these two for you.

Your sketch is saved on the board. It survives being unplugged, and you only upload again if the C++ code changes.

### Your `loop()`

```cpp
if (Serial.available() > 0) {
  char command = Serial.read();
  ...
}
```

It works like checking a mailbox. Nothing there? Check again right away. It reads one character each time around.

Unknown characters are ignored because no `if` matches them. That includes the invisible "new line" the Serial Monitor may add when you press `Enter`.

There's no `delay()`, because `delay()` stops the whole board and it couldn't react to anything. It counts **milliseconds**, unlike `task.wait`.

### Header files

| File | Contains | Compare it to |
|---|---|---|
| `LedController.h` | The function names | A menu |
| `LedController.cpp` | The code inside them | The kitchen |

The `.ino` file includes the `.h` file so the compiler knows those functions exist.

`#pragma once` stops a file from being included twice in the same place.

`Config.h` includes `<Arduino.h>`, which is where `pinMode`, `HIGH` and the rest come from. They aren't part of C++ itself. The `.ino` file gets it automatically, but `.cpp` files don't.

### The pin functions

| Function | Meaning |
|---|---|
| `pinMode(pin, OUTPUT)` | This pin sends power out |
| `digitalWrite(pin, HIGH)` | 5 V, LED on |
| `digitalWrite(pin, LOW)` | 0 V, LED off |

A pin stays as you set it until you change it. So each "show" function sets **both** pins, or the old light would stay on.

### C++ details

- Every statement ends with `;`. The error often points to the line *after* the missing one.
- `==` compares, `=` changes a variable. Mixing them up still compiles.
- `'G'` with single quotes is one character. `"G"` with double quotes is a piece of text. They're different types.
- `constexpr` means the value is fixed and known before the program runs.
- `uint8_t` is a whole number from 0 to 255 that takes one byte. `long` holds much bigger numbers.
- `void` means the function gives nothing back.

---

## 9. Electronics

### The circuit

```text
Pin 8 ── 220 Ω resistor ── long leg  GREEN LED  short leg ── GND
Pin 9 ── 220 Ω resistor ── long leg  RED LED    short leg ── GND
```

Your red LED is physically yellow, because no red one was available.

Current needs a complete loop: out of the pin, through the resistor and the LED, and back to **GND** (ground, 0 V). If any part is disconnected, nothing lights.

### Why the resistor?

An LED doesn't limit its own current. Without a resistor, it can take too much and damage itself or the Arduino.

```text
(5 V from the pin − 2 V used by the LED) ÷ 220 Ω ≈ 0.014 A = 14 mA
```

That's under the recommended 20 mA per pin. This is **Ohm's law**: current = voltage ÷ resistance.

A resistor works in either direction. It can also go on either side of the LED, because the same current flows through both.

### LED legs

| Leg | Name | Goes to |
|---|---|---|
| Long | Anode, + | The resistor and the pin |
| Short | Cathode, − | GND |

An LED is a diode, so current only flows one way. Backwards, it stays dark.

### The breadboard

- In the middle area, each numbered row has two connected groups: `a`–`e` and `f`–`j`.
- The gap in the middle separates those two groups.
- The long rails marked `+` and `−` connect along their length.
- Two legs of the same part must be in **different rows**, or the current skips the part.

Your rows, as they were in the photos you took during Part 2:

| | Green | Red |
|---|---|---|
| Arduino pin | 8 | 9 |
| Wire from the pin, and resistor | 26 | 13 |
| Resistor and long leg | 18 | 6 |
| Short leg and wire to the `−` rail | 17 | 5 |

One more wire connects the `−` rail to the Arduino's GND.

**Unplug the USB cable before changing any wiring.**

---

## 10. Python tools: `.venv`, packages and `-m`

### `.venv`

A **virtual environment** is a private copy of Python for one project. Your packages are installed there, not in your computer's main Python, so projects can't break each other.

```bash
source .venv/Scripts/activate
```

This tells *this terminal* to use that copy. Every new terminal needs it again. `No module named ...` nearly always means you forgot.

It isn't in Git because it's large and only works on your computer. Anyone else recreates it from `requirements.txt`.

### `requirements.txt`

| Line | Meaning |
|---|---|
| `paho-mqtt>=2.0,<3` | Any version 2. The callback parameters you use are specific to it |
| `pyserial>=3.5` | 3.5 or newer |
| `pytest>=8` | 8 or newer |

**Small detail:** you install `pyserial` but write `import serial`, and install `paho-mqtt` but write `import paho.mqtt.client`. The package name and the import name can differ.

`json`, `time`, `sys` and `http.server` come with Python, so they aren't listed.

### Why `python -m src.server`?

`-m` means "run this module". Python then looks for `src` in the folder you're in, which is why it has to be `backend`. Running `python src/server.py` instead would fail on `from src import config`.

The same goes for tests: use `python -m pytest`. Plain `pytest` can't find `src` in this project.

### Python patterns in your code

| Pattern | Meaning |
|---|---|
| `if __name__ == "__main__":` | Only run this when the file is started directly, not when it's imported. This is how `server.py` can import `mqtt_publisher` without publishing anything |
| `light_state: str` and `-> bytes` | Type hints. They document what goes in and out, but Python doesn't enforce them |
| `"""text"""` under a function | A docstring, describing what it does |
| `f"{light_state} -> ..."` | An f-string. Values go inside `{ }` |
| `sys.argv` | The words typed in the command. `sys.argv[1]` is the first one after the program |
| `try` / `except` | Like `pcall` in Luau |
| `except KeyboardInterrupt` | Catches `Ctrl+C` so the program ends with a tidy message |

---

## 11. Testing

`python -m pytest` runs 18 tests: 2 for the publisher, 6 for the bridge and 10 for the server. They need no broker, no Arduino and no Roblox.

### How that's possible: fakes

```python
class FakePort:
    def write(self, data): ...
    def flush(self): ...
```

Your code only needs something with `write` and `flush`. The test passes in a fake that remembers what was written, then checks it. This works because `send_light_state` is **given** its port and doesn't open one itself.

### Other ideas in the tests

- **`assert`**: this must be true, or the test fails.
- **`@pytest.mark.parametrize`**: run the same test with several inputs.
- **`@pytest.fixture`**: prepare something before a test and clean up after. Here, it starts and stops a real server.
- **`port=0`**: let the computer choose any free port, so tests don't clash with your real server.
- **`-k word`**: only run tests whose names match.

### What tests can't tell you

They only check what someone thought to check. During this project, all of these passed the tests or compiled without errors:

- `print(command.decode)` printed nonsense.
- `create_client` never connected to the broker.
- `showRedLight;` did nothing.

So you always need to run the real thing too.

A **flaky test** passes sometimes and fails other times. It usually means a real timing problem, like the body-reading order in `do_POST`.

---

## 12. Git

| Step | Command | Meaning |
|---|---|---|
| 1 | `git status` | What changed? |
| 2 | `git add <files>` | Choose what goes in the next commit |
| 3 | `git commit -m "..."` | Save a snapshot on your computer |
| 4 | `git push` | Copy your commits to GitHub |

- Forgetting step 2 is why a commit once said `Changes not staged for commit`.
- Paths are relative to the folder you're in. `git add backend` fails if you're already inside `backend`.
- `LF will be replaced by CRLF` is about invisible line-ending characters. Windows and Linux use different ones. You can ignore it.

**`.gitignore`** lists what Git should skip: things that can be recreated (`.venv`, `__pycache__`, build files), personal things (most of `.vscode`), and secrets (`.env`). Never commit passwords. They stay in the history even after you delete them.

---

## 13. Values that must match

These are written in more than one place, because the languages can't share a file. If you change one, change the others.

| Value | Places |
|---|---|
| `GreenLight`, `RedLight` | `RoundState.luau` and `config.py` |
| Port `8080` and path `/light-state` | `GameConfig.luau` and `config.py` |
| Port `1883` | `mosquitto.conf` and `config.py` |
| Baud rate `9600` | `Config.h` and `config.py` |
| `G` and `R` | `Config.h` and `command_for` in `serial_bridge.py` |
| Pins 8 and 9 | `Config.h` and your real wiring |
| `COM3` | `config.py` and whatever Windows assigned |

Spelling and capital letters count. Many "it runs but nothing happens" bugs come from a mismatch here.

---

## 14. Running everything

Plug in the Arduino, then start these in order:

| Terminal | Folder | Command |
|---|---|---|
| 1. Broker | `red-light-green-light` | `"/c/Program Files/mosquitto/mosquitto.exe" -c mqtt/mosquitto.conf -v` |
| 2. Bridge | `backend`, with `.venv` | `python -m src.serial_bridge` |
| 3. Server | `backend`, with `.venv` | `python -m src.server` |
| 4. Rojo | `roblox` | `rojo serve` |

Then connect Rojo in Studio and press **Play**. Stop each one with `Ctrl+C`.

**Why this order?** The bridge and the server both connect to the broker when they start. Without it, they stop with `ConnectionRefusedError`.

### When do changes take effect?

| You changed | What to do |
|---|---|
| Luau | Save, then stop and press **Play** again |
| Python | Save, then restart that program |
| `mosquitto.conf` | Restart the broker |
| Arduino code | Stop the bridge, upload, start the bridge |
| `default.project.json` | Restart `rojo serve` and reconnect |

### Testing one piece at a time

| To test | Do this |
|---|---|
| Arduino only | Serial Monitor at 9600 baud, type `G` or `R` |
| Bridge and Arduino | `python -m src.serial_bridge GreenLight` |
| MQTT, bridge and Arduino | `python -m src.mqtt_publisher GreenLight` |
| Everything except Roblox | The `curl` command below |

```bash
curl -i -X POST http://localhost:8080/light-state -H "Content-Type: application/json" -d '{"state": "RedLight"}'
```

---

## 15. Debugging

### Find where the message stops

Check in this order. The problem is just after the last place that looks right.

1. **Studio:** does it print the light, with no warning?
2. **Server terminal:** is there a line ending in `204`?
3. **Bridge terminal:** does it print `GreenLight -> G`?
4. **LED:** does it change?

### What happens when one piece is off

| What's off | Studio | LEDs |
|---|---|---|
| `server.py` | Warnings, but the lights keep printing | Don't change |
| Broker, stopped while the server runs | No warning. The server still replies `204` | Don't change |
| Bridge | No warning. The server still replies `204` | Don't change |
| Arduino unplugged | No warning. The bridge will probably stop with an error | Off |

`204` means "accepted", not "the LED changed".

### Common errors

| Message | Meaning |
|---|---|
| `No module named ...` | `.venv` isn't active |
| `ConnectionRefusedError` | The program you're connecting to isn't running |
| `could not open port` with `FileNotFoundError` | Wrong COM port, or the Arduino is unplugged |
| `could not open port` with `PermissionError` | Another program is using the port |
| `attempt to index nil with 'X'` | The thing *before* `.X` is `nil` |
| `X is not a valid member of Y` | Wrong path. Look at the Explorer tree in Studio |
| `missing 1 required positional argument` | You gave a function too few values |
| `takes 1 positional argument but 2 were given` | Too many values. `self` counts as one |
| `Requested module experienced an error while loading` | Ignore it and fix the error above it |

### How to read an error

- **Python:** read the last line first. Then look upward for the last line that mentions *your* file.
- **Studio:** `RoundService:5` means line 5 of `RoundService`. Fix the first error first, since later ones are often caused by it.
- **C++:** check the line above the one it names, too.

### Mistakes worth watching for

- **Missing `()`.** `showRedLight;`, `command.decode` and `self.end_headers` all name a function without running it. None of them gives an error.
- **Ignoring a result.** `data.get("state")` on its own line does nothing useful. Save it in a variable.
- **Copy and paste.** Red once sent `GreenLight`, because the line was copied and not changed.
- **Unsaved files.** Tests, Rojo and uploads only see what you've saved.

---

## 16. Known gaps

The proof of concept works, but it isn't perfect. None of these affect normal use. They make good small exercises.

1. **A message that isn't text can stop the bridge.** `.decode()` is outside the `try` in `on_message`, so bytes such as `b"\xff"` raise an error that isn't caught. *How could you move it, and what would you print?*
2. **A request without `Content-Length` gets no reply.** `int(None)` raises an error. The server survives, but the sender gets nothing back. *Which status code would fit?*
3. **`raise ValueError` has no message.** Adding one would make errors easier to understand.
4. **The LED can be wrong at startup.** If the bridge starts in the middle of a light, both LEDs stay off until the next change. *Look up MQTT "retained messages".*
5. **The LED stays on after the game stops**, because nothing tells it to turn off. The README plans for all LEDs to be off while waiting.

Parts of the README describe the **planned** game, not what exists today. There is no `PlayerState.luau` yet, no white LEDs, and no movement detection. It also still says the backend, broker and firmware aren't implemented, and its roadmap checkboxes need updating.

---

## 17. Check your understanding

Answer out loud before you open each one. If you can explain it simply, you know it.

<details>
<summary>1. Studio prints <code>true</code>, but the LED doesn't change. What could be wrong?</summary>

Roblox and `server.py` are fine. The problem is after that: the broker stopped, the bridge isn't running, or the wiring is loose. `true` only means the server replied `204`.
</details>

<details>
<summary>2. Why does the Roblox loop use <code>task.spawn</code>?</summary>

Sending waits for a reply. If the server is off, that could take a couple of seconds and make the lights late.
</details>

<details>
<summary>3. Why is <code>on_message</code> never called anywhere in your code?</summary>

It's a callback. You give it to paho, and paho calls it when a message arrives.
</details>

<details>
<summary>4. Why does <code>showGreenLight()</code> also change the red pin?</summary>

Pins remember their state. Without that line, the red LED would stay on.
</details>

<details>
<summary>5. You rename <code>"RedLight"</code> to <code>"Red"</code> in <code>RoundState.luau</code> only. What happens?</summary>

The server doesn't recognize `"Red"` and replies `400`. `sendLightState` returns `false`, and the LED stays green. There's no warning in Studio, because `pcall` succeeded.
</details>

<details>
<summary>6. Why do the tests pass without an Arduino?</summary>

They use `FakePort`, which has the same `write` and `flush` functions but only remembers what was written.
</details>

<details>
<summary>7. Why is it safe to allow anonymous MQTT clients here?</summary>

The broker only listens on `127.0.0.1`, so only programs on your own computer can connect.
</details>

<details>
<summary>8. What would you change to move the green LED to pin 7?</summary>

`GREEN_LED_PIN` in `Config.h`, and the real wire. Then upload again. Nothing in Python or Roblox changes.
</details>

---

## 18. What to learn and build next

Each step builds on the one before. The questions are there for you to think about first.

| Step | Build | New things to learn | Think about |
|---|---|---|---|
| 1 | Movement detection | Players, characters, positions, server loops | How can the server tell someone moved? How much movement is fair, when a player needs a moment to stop? |
| 2 | Player states | Tables with one entry per player, joining and leaving | What happens to a player's entry when they leave? |
| 3 | Finish line and winning | Touch events or position checks | Can someone win twice? |
| 4 | Full round | Using `Waiting` and `Finished` | When does a round end? |
| 5 | White LED victory flash | `millis()`, a new command letter, new pins | How do you flash without `delay()`, so commands still get through? |
| 6 | UI | RemoteEvents, client scripts | Which side decides the light, and which only shows it? |
| 7 | Arena, animation, sound | Building, R6 animation, audio | |

For step 5, follow the path in section 2 and list every file that needs to change. If you can do that, you understand this project.

Roblox adds and replaces features often, so check the [Creator Docs](https://create.roblox.com/docs) before you start each step.

---

## 19. Glossary

| Term | Meaning |
|---|---|
| **Backend** | Programs that run behind the scenes. Here, the Python ones |
| **Baud rate** | Serial speed in bits per second |
| **Broker** | The program that passes MQTT messages along |
| **Callback** | A function you hand over for something else to call |
| **Compile** | Turn source code into instructions the chip can run |
| **Firmware** | The program stored on a device like the Arduino |
| **GND** | Ground, 0 volts, where current returns |
| **Header** | In HTTP, a fact about a request. In C++, a `.h` file |
| **JSON** | A text format for data that most languages can read |
| **Localhost** | This computer |
| **Module** | A file whose code other files can use |
| **Payload** | The content of a message |
| **Port** | A number that picks a program (`8080`), or a serial device (`COM3`) |
| **Publish / subscribe** | Send to a topic / ask to receive from a topic |
| **Repository** | A project folder tracked by Git |
| **Serial** | Sending data one bit at a time |
| **Server-authoritative** | The server makes the decisions, and clients can't override them |
| **Sketch** | An Arduino program |
| **Topic** | The name MQTT messages are sent to |
| **Virtual environment** | A private copy of Python for one project |

For the step-by-step build instructions, see the [proof of concept guide](proof-of-concept.md).
