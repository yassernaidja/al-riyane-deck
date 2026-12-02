# Changelog

## 1.1.0 — 2026-12-02

- The installer page is a flash bench: board specs, a six-key panel, and a
  three-step install. Compiled firmware is published in `web/firmware/`.
- `BUILD-FIRMWARE.cmd` shows toolchain progress instead of looking frozen,
  compiles through a space-free path on Windows, and downloads the Arduino-ESP32
  framework with curl when PlatformIO’s downloader stalls.
- XPT2046_Touchscreen 1.4 is vendored. The PlatformIO registry has no Windows
  package for that version.
- Hardware is still not tested. No Windows executable is stored in the repository.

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

No compiled firmware or Windows executable was produced in this environment.
The firmware source remains uncompiled; physical-board validation is pending.
The profile JSON schema remains version 1; use export/import when migrating.

## 1.0.0 — initial source kit

Initial six-key firmware source, native editor, action engine, protocol,
installer source, assets, tests and build workflows under the prior working name.
