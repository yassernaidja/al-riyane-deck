# Hardware target

The main configuration targets the classic **ESP32-2432S028R CYD**: 4 MB flash,
ILI9341 display and XPT2046 resistive touch. The screen is used in 320 × 240
landscape orientation. The short label ESP32-2432S028 does not establish the
panel controller or touch type of every seller's revision. Verify those details
before flashing. References H1/H2/H4 are in [SOURCES.md](SOURCES.md).

**No firmware configuration has been compiled or tested on a physical board in
this delivery environment.** These are source configurations, not a hardware
compatibility certification.

## Select the correct build

| Build | Intended use |
| --- | --- |
| `cyd-ili9341` | Original ILI9341 configuration with usual CYD wiring. |
| `cyd-ili9341-inverted` | Same controller/wiring, with display inversion enabled. |
| `cyd-st7789` | Separate ST7789/BGR configuration following the CYD2USB reference; inversion off. |

Inverted colors and a different display controller are different issues. The
inverted ILI9341 build does not become an ST7789 driver. Check the supplier's
panel specification; do not identify it solely by the USB socket count.
None of these builds targets capacitive touch, ESP32-S3, 3.5/4.3-inch displays,
RGB parallel displays, or different touch wiring.

## Pin mapping

| Function | GPIO / setting |
| --- | --- |
| LCD MOSI / MISO / clock | 13 / 12 / 14 |
| LCD CS / DC / reset | 15 / 2 / tied to reset (`-1`) |
| Backlight | 21, PWM channel 0 |
| LCD peripheral | HSPI; 40 MHz write clock |
| Touch MOSI / MISO / clock | 32 / 39 / 25 |
| Touch CS / interrupt | 33 / 36 |
| Touch peripheral | Separate VSPI instance |
| BOOT input | GPIO 0 |
| RGB LED | 4 / 16 / 17; initialized off (active-low) |
| Host link | USB bridge → UART0, 115200 baud, 8N1 |

The board's USB-to-UART bridge supplies the computer serial port. This project
uses that bridge, not native USB keyboard HID; Studio performs the computer
actions and must remain running. See Espressif reference H3.

## Touch calibration

On first start, press each of the four displayed target centers and lift between
samples. Three samples determine an affine transform; the fourth checks it.
Invalid calibration is rejected. A successful calibration is saved to NVS when
storage succeeds. Use Studio's **Calibrate touch**, or hold BOOT for about
1.8 seconds **while firmware is running**, to recalibrate. Calibration disarms
actions. Holding BOOT during reset instead enters the serial bootloader.

## Flashing

Use a data-capable USB cable and close programs that hold the serial port. If
no port appears, inspect the actual USB bridge and install its manufacturer's
driver where needed. USB power alone does not establish a working data cable.

The generated merged images contain the bootloader at `0x1000`, partition table
at `0x8000`, Arduino `boot_app0` at `0xE000`, and application at `0x10000`. The
**merged file** is flashed at `0x0`, using DIO / 40 MHz / 4 MB. The build script
calls esptool to merge actual compiler outputs. Never flash only the application
at offset zero or substitute an unrelated binary. See web-tools reference W1.

Installation replaces existing firmware and may erase settings/calibration.
Export desktop profiles before updating. After flashing, release the browser's
serial connection, calibrate, open Studio, connect, review, sync, and arm.

## First-board validation

Check all six hit regions, tap/hold distinction, labels/icons/colors, brightness,
calibration persistence, reset behavior, serial reconnect, and disarmed behavior.
Then test simple hotkeys in a disposable text document on Windows. Record the
board revision and image hash before describing a release as hardware-tested.
