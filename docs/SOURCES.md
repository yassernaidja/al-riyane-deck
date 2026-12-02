# Engineering references

Consulted 2 December 2026. These are external engineering references, not proof
that this particular build has run on hardware. The repository's own behavior,
limits, and actual tests are documented separately in VALIDATION.md.

## Hardware

**H1 — Classic CYD project and board identity**
https://github.com/witnessmenow/ESP32-Cheap-Yellow-Display

**H2 — CYD pin connections and reference display setup**
https://github.com/witnessmenow/ESP32-Cheap-Yellow-Display/blob/main/PINS.md
https://github.com/witnessmenow/ESP32-Cheap-Yellow-Display/blob/main/DisplayConfig/User_Setup.h

**H3 — Espressif USB/serial distinctions**
https://docs.espressif.com/projects/arduino-esp32/en/latest/troubleshooting.html
The ordinary ESP32 lacks the native USB device capability used for USB HID on
other ESP32 variants. This project deliberately uses the board's serial bridge.

**H4 — CYD2USB reference configuration (ST7789, BGR, inversion off)**
https://github.com/witnessmenow/ESP32-Cheap-Yellow-Display/blob/main/DisplayConfig/CYD2USB/User_Setup.h
This is a separate display driver, not an ILI9341 color-inversion fix.

## Firmware APIs and build versions

**F1 — PlatformIO Espressif32 6.10.0 release**
https://github.com/platformio/platform-espressif32/releases/tag/v6.10.0

**F2 — TFT_eSPI drawing and bitmap APIs**
https://github.com/Bodmer/TFT_eSPI/blob/master/TFT_eSPI.h

**F3 — XPT2046 touch API and alternate SPI bus support**
https://github.com/PaulStoffregen/XPT2046_Touchscreen/blob/master/XPT2046_Touchscreen.h
https://github.com/PaulStoffregen/XPT2046_Touchscreen/blob/master/library.properties

**F4 — Arduino ESP32 UART buffer configuration**
https://github.com/espressif/arduino-esp32/blob/2.0.17/cores/esp32/HardwareSerial.cpp

## Desktop

**D1 — SendInput behavior and integrity-level restrictions**
https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput

**D2 — Win32 serial handle creation**
https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew

**D3 — PyInstaller packaging and host-platform requirements**
https://pyinstaller.org/en/stable/operating-mode.html
https://pypi.org/project/pyinstaller/6.12.0/

## Website and publishing

**W1 — ESP Web Tools, manifests, browser installation**
https://esphome.github.io/esp-web-tools/
https://github.com/esphome/esp-web-tools/blob/main/package.json
https://www.npmjs.com/package/esp-web-tools?activeTab=readme
The published npm listing showed 10.5.2, which is the package pin used here.
The npm archive, its local module tree, and CDN distribution were not fetched or
executed in the delivery environment. Source kit and built site differ: the
build script downloads/verifies and vendors that distribution for local hosting.

**W2 — Custom GitHub Pages workflows**
https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages

Dependency license references are collected separately in
[THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

**W3 — Downloading workflow artifacts**
https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts
