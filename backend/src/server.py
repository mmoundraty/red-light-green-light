"""Receive light states from Roblox Studio over HTTP and publish them to MQTT."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Optional

from src import config, mqtt_publisher


def parse_light_state(body: bytes) -> Optional[str]:
    """Return the light state in a JSON request body, or None if it is invalid."""
    try:
        data = json.loads(body)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    light_state = data.get("state")
    if (light_state == config.GREEN_LIGHT):
        return config.GREEN_LIGHT
    elif (light_state == config.RED_LIGHT):
        return config.RED_LIGHT
    else:
        return None

class LightStateHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        """Publish a valid light state using self.server.mqtt_client."""
        length = int(self.headers["Content-Length"])
        read_output = self.rfile.read(length)
        if (self.path != config.LIGHT_STATE_PATH):
            self.send_response(404)
            self.end_headers()
            return
        result = parse_light_state(read_output)
        if (result is None):
            self.send_response(400)
            self.end_headers()
            return 
        else:
            mqtt_publisher.publish_light_state(self.server.mqtt_client, result)
            self.send_response(204)
            self.end_headers()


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
