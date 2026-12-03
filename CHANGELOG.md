# Changelog

## 1.1.0 — 2026-12-03

- The deck draws a 320 × 240 page with the USB connector on the right. The
  driver reports 240 × 320, so firmware uses a 180° scan and then sets the
  real page size. Boot also clears all four rotations so a previous image
  cannot remain on the glass. Saved touch maps from the earlier orientation
  are discarded; hold BOOT to calibrate again.
- Studio’s Configure action window keeps **Save action** visible when the
  action type is App.
- Compiled firmware for all three display variants is in `web/firmware/`.
- Studio and the board can show English or Arabic. English is the default.
  Windows Studio uses the bundled Tajawal font. Key labels accept either script.
  Arabic uses a right-to-left Studio layout, and the window scrolls on a short screen.
- The Studio preview uses the board's 320 × 240 key positions, with the USB side on the right.
- Opening Studio from inside the GitHub zip extracts the full project and starts
  it from the extracted folder. Extract All remains the normal way to open the download.

## 1.1.0 — 2026-12-02

- The installer page is a flash bench: board specs, a six-key panel, and a
  three-step install. Compiled firmware is published in `web/firmware/`.
- `BUILD-FIRMWARE.cmd` shows toolchain progress instead of looking frozen,
  compiles through a space-free path on Windows, and downloads the Arduino-ESP32
  framework with curl when PlatformIO’s downloader stalls.
- XPT2046_Touchscreen 1.4 is vendored. The PlatformIO registry has no Windows
  package for that version.
- No Windows executable is stored in the repository.

## 1.1.0 — 2026-12-02 — source release

- Renamed the product to Al-Riyane Deck across the desktop app, firmware,
  website, protocol identifier, profile storage and package names.
- Revised the desktop and firmware palettes to neutral charcoal with the
  supplied purple/pink accents; retained the supplied upper-left logo.
- Replaced the promotional landing page with a compact install/configure page,
  a functional six-key preview, actual Studio screenshot and responsive layout.
- Removed duplicate unsupported-browser fallback text.
- Added a distinct CYD2USB ST7789 build configuration alongside ILI9341 and
  ILI9341 inversion configurations. Hardware is not tested.
- Added an isolated one-command builder and a complete website packager with
  source fingerprints, merged-image checks, manifests and SHA-256 validation.
- Added verified-package extraction for locally hosted ESP Web Tools 10.5.2,
  plus a runnable Studio source download. Remote downloads remain untested here.
- Changed Pages deployment to consume a successful trusted build artifact,
  not an unbuilt source folder.
- Expanded Python and JavaScript checks and added 320-pixel mobile checks.

That source drop did not yet contain compiled firmware. Later Windows builds
replaced the images in `web/firmware/`. The profile JSON schema remains version 1;
use export/import when migrating.

## 1.0.0 — initial source kit

Initial six-key firmware source, native editor, action engine, protocol,
installer source, assets, tests and build workflows under the prior working name.
