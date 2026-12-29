# Proof of Concept: Roblox to Arduino

In this assignment, you will make two physical LEDs follow a traffic light running in Roblox Studio.

When you press **Play**, Studio prints `GREEN LIGHT` and the green LED turns on. Five seconds later it prints `RED LIGHT` and the red LED turns on instead. The cycle then repeats. This guide always says "red LED", but the actual part is yellow because no red one was available.

**Read each part completely before you start coding it.** Finish and test each part before moving on. If something breaks in Part 6, you will already know that every piece works by itself.

## Learning Goals

- Run timed server code in Roblox with ModuleScripts.
- Wire LEDs safely and control them from an Arduino.
- Send commands from Python to an Arduino over USB serial.
- Publish and subscribe to messages with MQTT.
- Receive an HTTP request from Roblox in Python.
- Test each subsystem by itself before connecting them.

## How It Works

```mermaid
flowchart LR
    A[Roblox Studio] -->|HTTP| B[server.py]
    B -->|MQTT| C[Mosquitto]
    C -->|MQTT| D[serial_bridge.py]
    D -->|USB serial| E[Arduino Uno]
    E --> F[LEDs]
```

The same light state changes form as it travels:

| Step | Green | Red |
|---|---|---|
| Printed in Studio | `GREEN LIGHT` | `RED LIGHT` |
| HTTP request body | `{"state": "GreenLight"}` | `{"state": "RedLight"}` |
| MQTT message | `GreenLight` | `RedLight` |
| Serial command | `G` | `R` |
| LED that is on | Green | Red |

## Files

| File | Part | What to do |
|---|---|---|
| `roblox/src/shared/GameState.luau` | 1 | Rename to `RoundState.luau`, then edit |
| `roblox/src/server/services/RoundService.luau` | 1, 6 | Edit |
| `roblox/src/server/Main.server.luau` | 1, 5 | Edit |
| `arduino/red_light_green_light/LedController.cpp` | 2 | Edit |
| `arduino/red_light_green_light/red_light_green_light.ino` | 2, 3 | Edit |
| `backend/src/serial_bridge.py` | 3, 4 | Edit |
| `mqtt/mosquitto.conf` | 4 | Edit |
| `backend/src/mqtt_publisher.py` | 4 | Edit |
| `backend/src/server.py` | 5 | Edit |
| `roblox/src/server/services/HardwareService.luau` | 5 | Edit |
| `backend/src/config.py` | 3 | Change `SERIAL_PORT` only |
| `GameConfig.luau`, `Config.h`, `LedController.h`, `backend/tests/` | | Read, but do not change |

Do not change the function names or parameters in the starter code. The tests depend on them.

## Setup

### 1. Install the tools

All commands in this guide are for **Git Bash**. In VS Code, open one with the arrow next to **+** in the terminal panel.

You already have Roblox Studio, Aftman, Rojo, and Python. Install the other two:

```bash
winget install EclipseFoundation.Mosquitto
winget install ArduinoSA.IDE.stable
```

### 2. Stop the Mosquitto background service

The installer may add a Windows service that starts its own broker. It would use the same port as yours. Check for it:

```bash
sc.exe query mosquitto
```

If the `STATE` line says `RUNNING`, search for **Git Bash** in the Start menu, right-click it, choose **Run as administrator**, and run:

```bash
net.exe stop mosquitto
sc.exe config mosquitto start= demand
```

The second command stops the service from starting again when you restart your computer. Keep the space after `start=`.

If the state is `STOPPED`, or the service does not exist, there is nothing to stop.

### 3. Set up Python

From the repository root:

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
```

You should now see `(.venv)` in your prompt. Run the `source` line again, from `backend`, in every new terminal you use for Python.

Check the setup:

```bash
python -m pytest
```

Expected result: `18 failed`. Every test fails because you have not written the code yet.

### 4. Allow HTTP requests in Studio

Open **File > Experience Settings > Security**, turn on **Allow HTTP Requests**, and save.

---

## Part 1: Roblox

**Goal:** print the light state every five seconds. No hardware is involved yet.

Start Rojo from the `roblox` folder with `rojo serve`, then connect from Studio.

### `RoundState.luau`

1. Rename `GameState.luau` to `RoundState.luau`.
2. Rename the table inside it to `RoundState`.
3. Add four states whose values match their names: `Waiting`, `GreenLight`, `RedLight`, and `Finished`.

This assignment only uses `GreenLight` and `RedLight`. The backend compares these strings exactly, so spelling and capital letters matter.

### `RoundService.start()`

- Start with the green light, then alternate between green and red forever.
- Print `GREEN LIGHT` or `RED LIGHT` each time the light changes.
- Wait `GameConfig.LightDurationSeconds` between changes. Do not write `5` in this file.

### `Main.server.luau`

- Replace the test `print` with code that loads `RoundService` and starts it.

### Hints

- `require` loads a ModuleScript. In Studio, your shared modules are in `ReplicatedStorage.Shared`, and `RoundService` is in `services`, next to `Main`.
- What happens to code written after a loop that never ends?
- What happens to Studio if a loop never waits?

### Test

Press **Play** and watch the **Output** window:

```text
GREEN LIGHT
RED LIGHT
GREEN LIGHT
```

Turn on timestamps in the Output window's options to check the five-second gap.

**Docs:** [ModuleScripts and tables](https://create.roblox.com/docs/luau/tables) · [task library](https://create.roblox.com/docs/reference/engine/libraries/task) · [Luau syntax](https://luau.org/syntax)

---

## Part 2: Arduino

**Goal:** wire both LEDs and make them alternate without a computer controlling them.

### Wiring

You need the Arduino Uno R3, a breadboard, one green LED, one yellow LED (your red LED), **two 220 Ω resistors** (330 Ω also works), and jumper wires.

**Unplug the USB cable before you wire anything.**

```text
Arduino pin 8 ───[ 220 Ω ]─── long leg  GREEN LED   short leg ─── GND
Arduino pin 9 ───[ 220 Ω ]─── long leg  RED LED     short leg ─── GND
```

1. Connect the Arduino's **GND** pin to the breadboard's `-` rail.
2. Place each LED with its two legs in **different rows**.
3. Connect each short leg to the `-` rail.
4. Connect each long leg to one end of its own resistor.
5. Connect the other end of the green LED's resistor to pin **8**, and the red LED's to pin **9**.

**Why the resistor?** An LED does not limit its own current. With about 2 V across the LED, a 220 Ω resistor leaves (5 V − 2 V) ÷ 220 Ω ≈ 14 mA, which is under the 20 mA recommended for an Uno pin. Without a resistor, you can damage the LED or the Arduino.

A 220 Ω resistor is usually striped red, red, brown (four bands) or red, red, black, black (five bands), followed by a tolerance band.

### `LedController.cpp`

| Function | Requirement |
|---|---|
| `void setupLeds()` | Set both LED pins as outputs |
| `void showGreenLight()` | Green on, red off |
| `void showRedLight()` | Red on, green off |

Use the pin names from `Config.h`, not the numbers.

### `red_light_green_light.ino`

- In `setup()`, prepare the LEDs.
- In `loop()`, temporarily alternate between the two lights every second. You will replace this in Part 3.

### Hints

- `setup()` runs once. `loop()` repeats forever.
- Each "show" function has to change **two** pins. Why?

### Test

1. Plug in the Arduino and open `red_light_green_light.ino` in Arduino IDE.
2. Choose **Arduino Uno** and its port. **Write down the port name**, such as `COM4`. You need it in Part 3.
3. Click **Upload**.

The LEDs should alternate every second, and never both be on.

**Docs:** [Blink example](https://docs.arduino.cc/built-in-examples/basics/Blink/) · [pinMode](https://docs.arduino.cc/language-reference/en/functions/digital-io/pinMode/) · [digitalWrite](https://docs.arduino.cc/language-reference/en/functions/digital-io/digitalwrite/) · [delay](https://docs.arduino.cc/language-reference/en/functions/time/delay/) · [Uno R3](https://docs.arduino.cc/hardware/uno-rev3/)

---

## Part 3: Serial Communication

**Goal:** control the LEDs from Python.

### 3A: Arduino side

In `red_light_green_light.ino`:

- In `setup()`, also start serial communication at `BAUD_RATE`.
- In `loop()`, remove the Part 2 test. When a character has arrived, read it and show the matching light.
- Use the command names from `Config.h`. Ignore any other character.

**Hint:** check whether anything has arrived before you read. What does `Serial.read()` return when nothing has?

**Test without Python:** upload the sketch, open **Tools > Serial Monitor**, and set it to **9600 baud**. Send `G`, then `R`. The LEDs should follow. **Close the Serial Monitor when you finish**, because only one program can use the port at a time.

### 3B: Python side

In `config.py`, change `SERIAL_PORT` to the port you wrote down. Then complete these functions in `serial_bridge.py`:

**`open_port() -> serial.Serial`**

- Open `config.SERIAL_PORT` at `config.BAUD_RATE`.
- Wait two seconds, then return the port. Opening the port restarts the Uno, and commands sent while it restarts are lost.

**`command_for(light_state) -> bytes`**

- Return `b"G"` for `config.GREEN_LIGHT` and `b"R"` for `config.RED_LIGHT`.
- Raise a `ValueError` for anything else.

**`send_light_state(port, light_state) -> None`**

- Write the command to the port, then flush it so it is sent before the program exits.
- Print the light state and its command, such as `GreenLight -> G`.

**Hint:** `b"G"` is bytes and `"G"` is text. Serial ports only send bytes.

### Test

From `backend`, first without the Arduino:

```bash
python -m pytest tests/test_serial_bridge.py -k command
```

Expected result: `3 passed, 3 deselected`. Then with it plugged in:

```bash
python -m src.serial_bridge GreenLight
python -m src.serial_bridge RedLight
```

```text
GreenLight -> G
RedLight -> R
```

The matching LED should turn on after about two seconds.

**Docs:** [Arduino Serial](https://docs.arduino.cc/language-reference/en/functions/communication/serial/) · [pySerial introduction](https://pyserial.readthedocs.io/en/latest/shortintro.html) · [pySerial API](https://pyserial.readthedocs.io/en/latest/pyserial_api.html)

---

## Part 4: MQTT

**Goal:** send light states through a broker instead of directly.

In MQTT, a **publisher** sends a message to a named **topic**. The **broker** passes it to every **subscriber** of that topic. The publisher and subscriber never talk to each other directly.

### 4A: Configure the broker

In `mosquitto.conf`, replace each TODO with one setting:

- Listen on port `1883` at address `127.0.0.1`, so other devices cannot connect.
- Allow anonymous clients. This is only acceptable because the broker is limited to your computer.

**Hint:** look up `listener` and `allow_anonymous` in the Mosquitto docs.

**Test.** You need three terminals. In the first, from the repository root, start the broker and leave it running:

```bash
"/c/Program Files/mosquitto/mosquitto.exe" -c mqtt/mosquitto.conf -v
```

The last line should end with `running`. In the second, subscribe:

```bash
"/c/Program Files/mosquitto/mosquitto_sub.exe" -h 127.0.0.1 -t "red-light-green-light/light-state" -v
```

In the third, publish:

```bash
"/c/Program Files/mosquitto/mosquitto_pub.exe" -h 127.0.0.1 -t "red-light-green-light/light-state" -m GreenLight
```

The second terminal should show:

```text
red-light-green-light/light-state GreenLight
```

### 4B: Publish from Python

In `mqtt_publisher.py`:

**`create_client() -> mqtt.Client`**

- Create a client that uses callback API `VERSION2`, and connect it to the host and port in `config.py`.
- Start its background network loop, then return it.

**`publish_light_state(client, light_state) -> mqtt.MQTTMessageInfo`**

- Publish `light_state` to `config.MQTT_TOPIC`, and return what `publish` gives you.

**Hint:** paho has `loop_start()` and `loop_forever()`. Which one lets the rest of your program keep running?

**Test** with the broker and `mosquitto_sub` still running:

```bash
python -m src.mqtt_publisher RedLight
```

It should print `Published RedLight`, and `mosquitto_sub` should show the message.

### 4C: Subscribe from Python

In `serial_bridge.py`:

**`on_connect(client, userdata, flags, reason_code, properties)`**

- Subscribe to `config.MQTT_TOPIC`.

**`on_message(client, userdata, message)`**

- Decode the message, then send it to the Arduino. `userdata` is the open serial port.
- If the light state is unknown, print a message and carry on. One bad message must not stop the bridge.

**Hint:** `message.payload` is bytes. You already wrote the function that sends a light state.

**Test:**

```bash
python -m pytest tests/test_mqtt_publisher.py tests/test_serial_bridge.py
```

Expected result: `8 passed`. Then start the bridge **without** a light state, so it keeps listening:

```bash
python -m src.serial_bridge
```

In another terminal, run `python -m src.mqtt_publisher GreenLight`, then again with `RedLight`. The bridge should print each command, and the LEDs should change.

**Docs:** [Mosquitto configuration](https://mosquitto.org/man/mosquitto-conf-5.html) · [mosquitto_sub](https://mosquitto.org/man/mosquitto_sub-1.html) · [paho-mqtt client](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html)

---

## Part 5: HTTP

**Goal:** let Roblox send a light state to Python.

### 5A: Python side

In `server.py`:

**`parse_light_state(body) -> Optional[str]`**

- `body` is JSON such as `{"state": "GreenLight"}`. Return the state if it is `config.GREEN_LIGHT` or `config.RED_LIGHT`.
- Return `None` for anything else, including text that is not JSON and JSON that is not a dictionary.

**`do_POST(self)`**

| Request | Response | Publish? |
|---|---|---|
| Path is not `config.LIGHT_STATE_PATH` | `404` | No |
| Light state is invalid | `400` | No |
| Light state is valid | `204` | Yes, using `self.server.mqtt_client` |

**Hints:**

- The `Content-Length` header tells you how many bytes to read from `self.rfile`. Headers are text, and `read` needs a number.
- Every response needs both `send_response(...)` and `end_headers()`.
- `204` means "it worked, and there is nothing to send back".

**Test:**

```bash
python -m pytest
```

Expected result: `18 passed`. Then, with the broker and serial bridge running, start the server in a new terminal:

```bash
python -m src.server
```

```text
Listening on http://localhost:8080
```

From another terminal, pretend to be Roblox:

```bash
curl -i -X POST http://localhost:8080/light-state -H "Content-Type: application/json" -d '{"state": "RedLight"}'
```

The result should include `204 No Content`, and the red LED should turn on.

### 5B: Roblox side

In `HardwareService.luau`:

**`HardwareService.sendLightState(lightState: string): boolean`**

- Send a `POST` request to `GameConfig.BackendUrl` with a JSON body, such as `{"state": "GreenLight"}`.
- Set the `Content-Type` header to `application/json`.
- Return `true` only if the request was sent **and** the server accepted it.
- If the request cannot be sent, `warn` with the error and return `false`. It must never stop the game.

**Hints:**

- `HttpService:RequestAsync()` throws an error when it cannot connect. `pcall` catches it.
- A `400` response is not an error, so `pcall` still succeeds. Check the response's `Success` field.
- `HttpService:JSONEncode()` turns a table into JSON.

**Test:** in `Main.server.luau`, temporarily call `sendLightState` with `RoundState.RedLight` and print the result. Put it before the line that starts `RoundService`. Press **Play** with the broker, bridge, and server running. Studio should print `true`, and the red LED should turn on.

Now stop the Python server and press **Play** again. You should see a warning and `false`, and the lights should still print. Then remove the temporary code.

> **Use `localhost`, not `127.0.0.1`, in Roblox.** Roblox blocks `127.0.0.1` with `Request to private/reserved IP addresses is not allowed`. The Python code can use either.

**Docs:** [HttpService](https://create.roblox.com/docs/reference/engine/classes/HttpService) · [HTTP requests guide](https://create.roblox.com/docs/cloud-services/http-service) · [pcall](https://create.roblox.com/docs/reference/engine/globals/LuaGlobals) · [Python http.server](https://docs.python.org/3/library/http.server.html) · [Python json](https://docs.python.org/3/library/json.html)

---

## Part 6: Integration

**Goal:** connect everything.

### `RoundService.start()`

- Each time the light changes, also send the new state with `HardwareService`.
- The lights must keep changing every five seconds, even if the backend is slow or turned off.

**Hint:** `sendLightState` waits for a reply. This usually takes a fraction of a second, but it can take about two seconds when the server is off. Which function in the `task` library runs something without making the loop wait?

### Run everything

Open one terminal for each row and start them in this order:

| Terminal | Folder | Command |
|---|---|---|
| 1. Broker | Repository root | `"/c/Program Files/mosquitto/mosquitto.exe" -c mqtt/mosquitto.conf -v` |
| 2. Serial bridge | `backend`, with `.venv` active | `python -m src.serial_bridge` |
| 3. HTTP server | `backend`, with `.venv` active | `python -m src.server` |
| 4. Rojo | `roblox` | `rojo serve` |

Connect Rojo in Studio and press **Play**.

| Where | Expected output |
|---|---|
| Studio | `GREEN LIGHT`, then `RED LIGHT` five seconds later |
| HTTP server | `"POST /light-state HTTP/1.1" 204 -` for each change |
| Serial bridge | `GreenLight -> G`, then `RedLight -> R` |
| LEDs | Green, then red |

Press `Ctrl+C` in each terminal to stop.

---

## Completion Checklist

- [ ] Studio prints `GREEN LIGHT` and `RED LIGHT` five seconds apart.
- [ ] Each LED turns on when its light state is printed, and the other turns off.
- [ ] The cycle runs for one minute with no missed or wrong lights.
- [ ] `python -m pytest` shows `18 passed`.
- [ ] With the HTTP server stopped, Studio keeps printing every five seconds.
- [ ] An unknown message from `mosquitto_pub` does not stop the serial bridge.
- [ ] All `TODO` comments and temporary test code are gone.

## Troubleshooting

Find where the message stops. Check Studio, then the HTTP server, then the bridge, then the LEDs. The problem is just after the last place that worked.

| Problem | Likely cause and fix |
|---|---|
| **Roblox** | |
| `HTTP requests are not enabled` | Turn on **Allow HTTP Requests** (Setup, step 4) |
| `Request to private/reserved IP addresses is not allowed` | Use `localhost` instead of `127.0.0.1` |
| `HttpError: ConnectFail` | `python -m src.server` is not running |
| Script changes do not appear in Studio | Check that `rojo serve` is running and connected |
| **Arduino** | |
| An LED never turns on | It may be backwards. Swap its legs, then check the pin and GND |
| Upload fails, or the port is busy | Close the Serial Monitor and stop the serial bridge |
| No port appears in Arduino IDE | Try another USB cable, since some only carry power. Some Uno copies need a CH340 driver |
| **Python** | |
| `No module named 'src'` | Run the command from the `backend` folder |
| `No module named 'paho'` or `'serial'` | Activate `.venv`, then install `requirements.txt` |
| `.venv/Scripts/activate: No such file or directory` | Run the command from the `backend` folder |
| `could not open port 'COM3': FileNotFoundError` | Set `SERIAL_PORT` in `config.py` to your Arduino's port |
| `could not open port ... PermissionError` | Another program is using the port. Close the Serial Monitor |
| `ConnectionRefusedError: [WinError 10061]` | Mosquitto is not running |
| `PermissionError: [WinError 10013]` when the server starts | Another program is using the HTTP port. Change it in **both** `config.py` and `GameConfig.luau` |
| Requests go to old code | An old server may still be running. Stop every `src.server` terminal and start one |
| **Mosquitto** | |
| `Only one usage of each socket address` | A broker is already running, often the Windows service (Setup, step 2) |
| `mosquitto: command not found` | Use the full path shown in Part 4 |

## Design Decisions

- **Port 8080.** Port 8000 was already used by another program on the development computer.
- **Python's built-in HTTP server.** One endpoint does not need a web framework.
- **Two Python programs.** The HTTP server and serial bridge only share MQTT, so each can be tested or restarted alone.
- **One-letter serial commands.** They are easy to type in the Serial Monitor and simple to read in C++.
- **No replies from the Arduino.** Commands travel one way.
- **No login.** The broker and HTTP server only accept connections from this computer. Do not expose them to the internet as they are.
