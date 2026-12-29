# Red Light Green Light

A Roblox-based Red Light Green Light game integrated with physical LED hardware through HTTP, MQTT, Python, and Arduino.

Inspired by Squid Game, the project combines a colorful Roblox environment, custom R6 animations, and real-time hardware feedback to explore communication between game software and embedded systems.

## Overview

Players must reach the finish line while following the current traffic light. Moving during a red light results in elimination.

The physical LEDs reflect the state of the round, connecting the virtual gameplay experience to real-world hardware.

| Round State | Hardware Behavior |
|---|---|
| Waiting | All LEDs off |
| GreenLight | Green LED on |
| RedLight | Red LED on |
| Finished | Green and red LEDs turn off immediately; any active victory flash completes |

| Player Event | Hardware Behavior |
|---|---|
| Player wins | Both white LEDs briefly flash while the current traffic light remains active; another win restarts the flash |
| Player eliminated | No change |

The red LED is physically a yellow one due to current hardware availability.

## Project Objectives

- Learn modular software architecture in Roblox.
- Develop server-authoritative gameplay systems.
- Create custom R6 character animations.
- Understand HTTP and MQTT communication protocols.
- Integrate software with embedded hardware.
- Implement serial communication between Python and Arduino.
- Practice clean code, testing, debugging, and version control.

## Tech Stack

| Technology | Purpose |
|---|---|
| Roblox Studio | Game development and environment design |
| Luau | Gameplay programming |
| Rojo | Source code synchronization |
| Aftman | Toolchain management |
| Python | Backend and hardware communication |
| HttpService | Roblox-to-backend communication |
| MQTT | Publish-subscribe messaging |
| Eclipse Mosquitto | MQTT broker |
| Arduino Uno R3 | Microcontroller |
| C++ | Embedded firmware |
| PySerial | USB serial communication |
| Git | Version control |

## System Architecture

```mermaid
flowchart TD
    A[Roblox Client] <-->|RemoteEvents| B[Roblox Server]
    B -->|HttpService| C[Python HTTP Server]
    C --> D[MQTT Publisher]
    D -->|Publish| E[Mosquitto Broker]
    E -->|Subscribe| F[Python Serial Bridge]
    F -->|USB Serial| G[Arduino Uno R3]
    G --> H[Physical LEDs]
```

The Roblox server is responsible for gameplay decisions and authoritative game state.

The Python backend translates round state updates and victory events into MQTT messages. A serial bridge subscribes to these messages and forwards commands to the Arduino through USB serial communication.

The Arduino independently controls the physical LEDs. It times the victory flash with `millis()` instead of `delay()`, so it can keep receiving commands while the white LEDs flash.

Commands travel one way, from the Python serial bridge to the Arduino.

Hardware failures should not prevent the Roblox game from functioning.

### Round and Player States

Round state applies to everyone in the game. Player state applies to one player, so one player's result never changes the traffic light.

| Module | States |
|---|---|
| RoundState | Waiting, GreenLight, RedLight, Finished |
| PlayerState | Waiting, Playing, Won, Eliminated |

Victory is a temporary hardware event, not a round state. `RoundService` manages both the round state and individual player states.

A round finishes when no players are still `Playing` or when the time limit runs out.

### Hardware Integration Limitation

Hardware integration is designed for local testing in Roblox Studio, where `HttpService` can reach the Python backend on the same computer through `localhost`.

A published experience runs on Roblox servers, which cannot reach that address. Controlling the LEDs from a published experience would require a publicly reachable backend.

## Project Structure

```text
red-light-green-light/
├── roblox/
│   ├── src/
│   │   ├── server/
│   │   │   ├── Main.server.luau
│   │   │   └── services/
│   │   │       ├── RoundService.luau
│   │   │       ├── MovementDetector.luau
│   │   │       └── HardwareService.luau
│   │   ├── client/
│   │   │   ├── Main.client.luau
│   │   │   └── controllers/
│   │   │       ├── AnimationController.luau
│   │   │       └── UIController.luau
│   │   └── shared/
│   │       ├── GameConfig.luau
│   │       ├── RoundState.luau
│   │       └── PlayerState.luau
│   ├── assets/
│   │   ├── models/
│   │   ├── textures/
│   │   ├── animations/
│   │   └── audio/
│   ├── aftman.toml
│   └── default.project.json
├── backend/
│   ├── src/
│   │   ├── server.py
│   │   ├── mqtt_publisher.py
│   │   ├── serial_bridge.py
│   │   └── config.py
│   ├── tests/
│   │   ├── test_server.py
│   │   ├── test_mqtt_publisher.py
│   │   └── test_serial_bridge.py
│   ├── requirements.txt
│   └── .env.example
├── arduino/
│   └── red_light_green_light/
│       ├── red_light_green_light.ino
│       ├── LedController.h
│       ├── LedController.cpp
│       └── Config.h
├── mqtt/
│   └── mosquitto.conf
├── hardware/
│   ├── wiring-diagram.png  (coming soon)
│   └── components.md
├── docs/
│   ├── architecture.md
│   ├── communication-protocol.md
│   ├── learning-roadmap.md
│   ├── proof-of-concept.md
│   └── testing.md
├── .gitignore
├── LICENSE
└── README.md
```

## Software Architecture

The Roblox implementation follows a lightweight, framework-free service-controller architecture.

### Server

| Module | Responsibility |
|---|---|
| Main | Service initialization |
| RoundService | Round lifecycle, state transitions, and individual player states |
| MovementDetector | Illegal movement detection |
| HardwareService | Backend communication |

### Client

| Module | Responsibility |
|---|---|
| Main | Controller initialization |
| AnimationController | Custom character animations |
| UIController | Gameplay interface |

### Shared

| Module | Responsibility |
|---|---|
| GameConfig | Gameplay configuration |
| RoundState | Round state definitions |
| PlayerState | Player state definitions |

## Hardware Requirements

- Arduino Uno R3
- One green LED
- One yellow LED (used as the red LED)
- Two white LEDs
- Four current-limiting resistors
- Breadboard
- Jumper wires
- USB cable

The Arduino Uno R3 communicates with the Python backend through USB serial because it does not have native network connectivity.

## Getting Started

### Prerequisites

The terminal commands below are for Git Bash.

Install the following development tools:

- Roblox Studio
- Visual Studio Code
- Aftman
- Python 3
- Arduino IDE
- Eclipse Mosquitto
- Git

### Roblox Setup

From the repository root, navigate to the Roblox directory and install the project toolchain:

```bash
cd roblox
aftman install
```

Install the Rojo Studio plugin:

```bash
rojo plugin install
```

Start the Rojo synchronization server:

```bash
rojo serve
```

Open the Roblox place in Studio and connect through the Rojo plugin.

Enable HTTP requests under Experience Settings when testing backend communication.

### Python Setup

> **Planned:** The backend is not implemented yet. These instructions are for future use.

From the repository root, navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment:

```bash
source .venv/Scripts/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a local environment configuration:

```bash
cp .env.example .env
```

### MQTT Setup

> **Planned:** The broker is not configured yet. These instructions are for future use.

From the repository root, start the MQTT broker:

```bash
"/c/Program Files/mosquitto/mosquitto.exe" -c mqtt/mosquitto.conf
```

### Arduino Setup

> **Planned:** The firmware is not implemented yet. These instructions are for future use.

1. Assemble the circuit according to the hardware wiring diagram.
2. Connect the Arduino through USB.
3. Open `red_light_green_light.ino` in Arduino IDE.
4. Select the appropriate board and serial port.
5. Compile and upload the firmware.

## Engineering Principles

- Single responsibility
- Separation of concerns
- Server-authoritative gameplay
- Explicit module dependencies
- Descriptive naming
- Minimal, meaningful comments
- Centralized configuration
- Independent subsystem testing
- Hardware fault isolation
- Avoidance of premature abstraction

## Testing Strategy

Each subsystem should be tested independently before full integration.

| Subsystem | Verification |
|---|---|
| Roblox | Round states, player states, movement detection, and victory conditions |
| HTTP | Request validation and error handling |
| MQTT | Message publishing and subscription |
| Serial | Command transmission |
| Arduino | LED behavior and invalid command handling |
| Integration | Complete game-to-hardware communication |

Run backend tests once implemented:

```bash
cd backend
python -m pytest
```

## Development Roadmap

Milestones are marked complete only after they are implemented and verified.

### Phase 1 — Project Foundation

- [x] Initialize Git repository
- [x] Establish project structure
- [x] Configure Rojo and Aftman
- [x] Verify Roblox synchronization

### Phase 2 — Roblox Development

- [ ] Build the arena
- [ ] Configure lighting
- [ ] Create custom R6 running animation
- [ ] Implement animation controller
- [ ] Define round and player states
- [ ] Implement round management
- [ ] Implement movement detection
- [ ] Implement victory and elimination conditions
- [ ] Create gameplay UI
- [ ] Add sound effects

### Phase 3 — Backend Development

- [ ] Implement HTTP server
- [ ] Validate incoming round states and victory events
- [ ] Configure MQTT broker
- [ ] Implement MQTT publisher
- [ ] Implement serial bridge
- [ ] Write backend tests

### Phase 4 — Embedded Systems

- [ ] Assemble LED circuit
- [ ] Implement LED controller
- [ ] Implement serial command handling
- [ ] Implement victory LED flashing
- [ ] Test hardware independently

### Phase 5 — System Integration

- [ ] Connect Roblox to Python
- [ ] Verify MQTT communication
- [ ] Connect Python to Arduino
- [ ] Test complete communication pipeline
- [ ] Test hardware disconnection handling
- [ ] Document final implementation

## Documentation

- [Proof of Concept Assignment](docs/proof-of-concept.md)
- [System Architecture](docs/architecture.md)
- [Communication Protocol](docs/communication-protocol.md)
- [Learning Roadmap](docs/learning-roadmap.md)
- [Testing Strategy](docs/testing.md)
- [Hardware Components](hardware/components.md)

## Development Philosophy

This project is a hands-on learning experience focused on understanding how game development, networking, software architecture, and embedded systems work together.

Development prioritizes manual implementation, incremental testing, readable code, and understanding the underlying technologies rather than relying on autonomous code generation.

## Project Status

Under development. The current step is the [proof of concept](docs/proof-of-concept.md), which connects Roblox Studio to the physical LEDs.

## License

See [LICENSE](LICENSE) for licensing information.

This is an independent educational project inspired by Squid Game and is not affiliated with its creators or Netflix.
