"""Publish light states to the MQTT broker."""

import sys

import paho.mqtt.client as mqtt

from src import config


def create_client() -> mqtt.Client:
    """Return a client that is connected to the broker and running in the background."""
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(config.MQTT_HOST, config.MQTT_PORT)
    client.loop_start()
    return client


def publish_light_state(client: mqtt.Client, light_state: str) -> mqtt.MQTTMessageInfo:
    """Publish light_state to the configured topic and return the publish result."""
    return client.publish(config.MQTT_TOPIC, light_state)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m src.mqtt_publisher <light state>")

    light_state = sys.argv[1]
    client = create_client()
    publish_light_state(client, light_state).wait_for_publish(timeout=5)
    client.disconnect()
    client.loop_stop()
    print(f"Published {light_state}")


if __name__ == "__main__":
    main()
