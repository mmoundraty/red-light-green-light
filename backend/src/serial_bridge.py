"""Forward light states from the MQTT broker to the Arduino over USB serial."""

import sys

import paho.mqtt.client as mqtt
import serial

from src import config


def open_port() -> serial.Serial:
    """Open the configured serial port and wait for the Arduino to be ready."""
    raise NotImplementedError("Part 3: open_port")


def command_for(light_state: str) -> bytes:
    """Return the serial command for light_state. Raise ValueError if it is unknown."""
    raise NotImplementedError("Part 3: command_for")


def send_light_state(port: serial.Serial, light_state: str) -> None:
    """Send the command for light_state to the Arduino."""
    raise NotImplementedError("Part 3: send_light_state")


def on_connect(client, userdata, flags, reason_code, properties) -> None:
    """Subscribe to the light state topic. Runs each time the client connects."""
    raise NotImplementedError("Part 4: on_connect")


def on_message(client, userdata, message) -> None:
    """Forward a received light state. userdata is the open serial port."""
    raise NotImplementedError("Part 4: on_message")


def run_bridge(port: serial.Serial) -> None:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, userdata=port)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(config.MQTT_HOST, config.MQTT_PORT)
    client.loop_forever()


def main() -> None:
    with open_port() as port:
        if len(sys.argv) > 1:
            send_light_state(port, sys.argv[1])
        else:
            run_bridge(port)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Serial bridge stopped")
