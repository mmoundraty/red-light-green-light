from src import config, mqtt_publisher


class FakeClient:
    def __init__(self):
        self.published = []

    def publish(self, topic, payload=None, **options):
        self.published.append((topic, payload))
        return "publish result"


def test_publishes_light_state_to_configured_topic():
    client = FakeClient()

    mqtt_publisher.publish_light_state(client, config.GREEN_LIGHT)

    assert client.published == [(config.MQTT_TOPIC, config.GREEN_LIGHT)]


def test_returns_publish_result():
    result = mqtt_publisher.publish_light_state(FakeClient(), config.RED_LIGHT)

    assert result == "publish result"
