import http.client
import threading

import pytest

from src import config, server


class FakeClient:
    def __init__(self):
        self.published = []

    def publish(self, topic, payload=None, **options):
        self.published.append(payload)


@pytest.fixture
def running_server():
    http_server = server.create_server(FakeClient(), port=0)
    threading.Thread(target=http_server.serve_forever, daemon=True).start()
    yield http_server
    http_server.shutdown()
    http_server.server_close()


def post(http_server, path, body):
    connection = http.client.HTTPConnection(*http_server.server_address, timeout=5)
    connection.request("POST", path, body, {"Content-Type": "application/json"})
    status = connection.getresponse().status
    connection.close()
    return status


@pytest.mark.parametrize("light_state", [config.GREEN_LIGHT, config.RED_LIGHT])
def test_parses_valid_light_state(light_state):
    body = f'{{"state": "{light_state}"}}'.encode()

    assert server.parse_light_state(body) == light_state


@pytest.mark.parametrize(
    "body", [b'{"state": "PurpleLight"}', b'{"color": "GreenLight"}', b"[]", b"not json", b""]
)
def test_rejects_invalid_body(body):
    assert server.parse_light_state(body) is None


def test_publishes_valid_request(running_server):
    status = post(running_server, config.LIGHT_STATE_PATH, b'{"state": "GreenLight"}')

    assert status == 204
    assert running_server.mqtt_client.published == [config.GREEN_LIGHT]


def test_invalid_request_is_not_published(running_server):
    status = post(running_server, config.LIGHT_STATE_PATH, b'{"state": "PurpleLight"}')

    assert status == 400
    assert running_server.mqtt_client.published == []


def test_wrong_path_is_not_found(running_server):
    status = post(running_server, "/wrong", b'{"state": "GreenLight"}')

    assert status == 404
    assert running_server.mqtt_client.published == []
