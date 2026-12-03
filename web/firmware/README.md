# Firmware output directory

This directory contains the merged images for the three display builds, their
manifests, `SHA256SUMS.txt`, and `build-info.json`. The installer checks those
files before it enables Connect and install. They were compiled on Windows.
Flash the matching variant and confirm the wide 320 × 240 layout on your board.

- `cyd-ili9341`
- `cyd-ili9341-inverted`
- `cyd-st7789`

Image filenames are `al-riyane-deck-<variant>.bin`. Manifests are
`manifest-<variant>.json`. Re-run `BUILD-FIRMWARE.cmd` after changing firmware
source. The packager rejects missing or stale outputs.

Deploy `dist/Al-Riyane-Deck-Web-Server.zip`, which also bundles the browser flashing
scripts. Read `docs/HARDWARE.md` and `docs/WEB-DEPLOYMENT.md` before using a board.
