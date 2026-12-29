#include "Config.h"
#include "LedController.h"

void setup() {
  setupLeds();
  Serial.begin(BAUD_RATE);
}

void loop() {
  if (Serial.available() > 0) {
    char command = Serial.read();
    if (command == GREEN_LIGHT_COMMAND) {
      showGreenLight();
    }
    else if (command == RED_LIGHT_COMMAND) {
      showRedLight();
    }
  }
}
