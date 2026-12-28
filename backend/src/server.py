"""Receive light states from Roblox Studio over HTTP and publish them to MQTT."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Optional

from src import config, mqtt_publisher


def parse_light_state(body: bytes) -> Optional[str]:
    """Return the light state in a JSON request body, or None if it is invalid."""
    raise NotImplementedError("Part 5: parse_light_state")


class LightStateHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        """Publish a valid light state using self.server.mqtt_client."""
        raise NotImplementedError("Part 5: do_POST")


def create_server(mqtt_client, port: int = config.HTTP_PORT) -> HTTPServer:
    server = HTTPServer((config.HTTP_HOST, port), LightStateHandler)
    server.mqtt_client = mqtt_client
    return server


def main() -> None:
    server = create_server(mqtt_publisher.create_client())
    print(f"Listening on http://localhost:{config.HTTP_PORT}")
    server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("HTTP server stopped")
