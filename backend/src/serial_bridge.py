"""Forward light states from the MQTT broker to the Arduino over USB serial."""

import sys
import time

import paho.mqtt.client as mqtt
import serial

from src import config


def open_port() -> serial.Serial:
    """Open the configured serial port and wait for the Arduino to be ready."""
    ser = serial.Serial(config.SERIAL_PORT, config.BAUD_RATE)
    time.sleep(2)
    return ser


def command_for(light_state: str) -> bytes:
    """Return the serial command for light_state. Raise ValueError if it is unknown."""
    if (light_state == config.GREEN_LIGHT):
        return b"G"
    elif (light_state == config.RED_LIGHT):
        return b"R"
    else:
        raise ValueError


def send_light_state(port: serial.Serial, light_state: str) -> None:
    """Send the command for light_state to the Arduino."""
    command = command_for(light_state) #This returns bytes
    port.write(command)
    port.flush()
    print(f"{light_state} -> {command.decode()}") #Turns byte into normal text


def on_connect(client, userdata, flags, reason_code, properties) -> None:
    """Subscribe to the light state topic. Runs each time the client connects."""
    client.subscribe(config.MQTT_TOPIC)


def on_message(client, userdata, message) -> None:
    """Forward a received light state. userdata is the open serial port."""
    light_state = message.payload.decode()
    try:
        send_light_state(userdata, light_state)
    except ValueError:
        print(f"Unknown light state: {light_state}")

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
