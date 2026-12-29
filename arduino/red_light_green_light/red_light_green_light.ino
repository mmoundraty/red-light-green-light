#include "Config.h"
#include "LedController.h"

void setup() {
  setupLeds();
  // TODO Part 3: start serial communication.
}

void loop() {
  showGreenLight();
  delay(1000);
  showRedLight();
  delay(1000);
  // TODO Part 3: replace the Part 2 test with code that reads serial commands.
}
