from types import SimpleNamespace

import pytest

from src import config, serial_bridge


class FakePort:
    def __init__(self):
        self.written = b""

    def write(self, data):
        self.written += data
        return len(data)

    def flush(self):
        pass


class FakeClient:
    def __init__(self):
        self.topics = []

    def subscribe(self, topic, **options):
        self.topics.append(topic)


# Part 3


@pytest.mark.parametrize(
    "light_state, command", [(config.GREEN_LIGHT, b"G"), (config.RED_LIGHT, b"R")]
)
def test_sends_one_command_per_light_state(light_state, command):
    port = FakePort()

    serial_bridge.send_light_state(port, light_state)

    assert port.written == command


def test_unknown_light_state_has_no_command():
    with pytest.raises(ValueError):
        serial_bridge.command_for("PurpleLight")


# Part 4


def test_subscribes_when_connected():
    client = FakeClient()

    serial_bridge.on_connect(client, None, None, None, None)

    assert client.topics == [config.MQTT_TOPIC]


def test_forwards_received_light_state():
    port = FakePort()

    serial_bridge.on_message(None, port, SimpleNamespace(payload=b"RedLight"))

    assert port.written == b"R"


def test_ignores_unknown_message():
    port = FakePort()

    serial_bridge.on_message(None, port, SimpleNamespace(payload=b"PurpleLight"))

    assert port.written == b""
