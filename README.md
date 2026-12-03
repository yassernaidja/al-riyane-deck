# Al-Riyane Deck

Six touchscreen keys for a classic ESP32 CYD, configured from a native desktop editor.

![Al-Riyane Deck Studio](docs/desktop-preview.png)

**Version 1.1.0 · flashable firmware included**

Al-Riyane Deck is a six-key touch controller for the classic ESP32-2432S028
CYD. The board shows the keys. Studio, on Windows, runs the hotkeys, text,
media keys, links, and programs you assign.

## What is in this repository

`web/firmware/` contains the three merged ESP32 images, manifests, and SHA-256
checksums. Host the page with `HOST-FLASH-PAGE.cmd`, or publish it with GitHub
Pages, then use **Connect and install** in desktop Chrome or Edge. The images
were compiled on Windows. A Windows `.exe` is produced by `BUILD-ALL.cmd` or
the GitHub workflow and is not stored here.

Hold the board **wide, with the USB connector on the right**. The glass is
320 × 240 in that orientation. The display driver still reports a tall
240 × 320 panel, so the firmware turns that scan 180° and draws the full
wide page. That also clears whatever was previously on the screen.

Studio’s action window keeps **Save action** on screen for every action,
including **App**. English is the default language. **العربية** switches Studio
and, after Save & sync, the fixed words on the board. Both use Tajawal.
See [validation](docs/VALIDATION.md) for what has been compiled and what still
needs a full pass on your board.

## Build the firmware and install page

On Windows, install **Python 3.11 or newer with Tcl/Tk** (CI uses Python 3.12),
extract this folder, then double-click **`BUILD-FIRMWARE.cmd`**.

The script creates an isolated build environment, downloads the pinned compiler
and libraries, compiles the three display configurations, merges the bootloader
and application images, bundles the browser installer, and packages the site.
It opens a local installer **only after those steps succeed**. The first build
requires an internet connection. The build script does not flash a board by itself.

The equivalent command on a computer with Python is:

```bash
python scripts/prepare_installer.py --serve
```

After a successful run, the uploadable website is:

```text
dist/Al-Riyane-Deck-Web-Server.zip
```

Upload the **contents** of that archive to an HTTPS server. Do not substitute the
unbuilt `web/` directory from this source archive. The generated site contains
merged firmware, manifests, checksums, local ESP Web Tools scripts, and a runnable
Studio source download. No server-side Node or Python application is required.
See [web deployment](docs/WEB-DEPLOYMENT.md) for hosting and GitHub Pages.

A build error stops the script and is recorded in `.build/prepare-installer.log`.
Compilation success is not a substitute for testing your particular board.

## Run Studio

Extract the GitHub zip first (**Extract All**), then open the folder. Double-click
**`START-STUDIO.cmd`** from that folder. Opening the launcher from inside the
zip window copies only the launcher, and Windows then reports that
`desktop\main.py` is missing. If that happens, the launcher extracts the zip
into your `Al-Riyane-Deck` folder and starts Studio from there.

Or run:

```bash
python desktop/main.py
```

The source editor requires Python with Tk but no pip packages. The computer
action engine targets **Windows 10/11 x64**. Linux/macOS can preview the editor;
they do not receive a supported desktop action engine in this version.

For a portable Windows executable, run **`BUILD-ALL.cmd` on Windows**. This builds
the firmware and website, then packages Studio. Its separate desktop output is
`dist/Al-Riyane-Deck-Windows.zip`. No executable is bundled in this source release.

After flashing, close the browser's serial connection, open Studio, select the
COM port, connect, review the actions, **Save & sync**, then **Arm**. Studio must
remain open for computer actions. Stop or Ctrl+Alt+F12 cancels pending actions;
it cannot undo actions that already ran.

## Hardware target

The main configuration is **ESP32-2432S028R**, a classic ESP32 with 4 MB flash,
a 320 × 240 display used wide (USB on the right), and XPT2046 resistive touch.
A board label without its suffix does not establish the actual panel or touch
controller. Check the supplier's specification before flashing.
[Hardware references](docs/SOURCES.md#hardware).

| Installer selection | Build environment | Intended panel |
| --- | --- | --- |
| Original CYD | `cyd-ili9341` | ILI9341, usual CYD wiring |
| ILI9341 — inverted colors | `cyd-ili9341-inverted` | Same controller and wiring, inversion enabled |
| CYD2USB | `cyd-st7789` | ST7789/BGR configuration from the CYD2USB reference |

An inverted-color build is **not** an ST7789 driver. None of these configurations
is intended for capacitive touch, ESP32-S3, or unrelated larger CYD displays.
The serial bridge carries events to Studio; this is not native USB keyboard
firmware. Read [HARDWARE.md](docs/HARDWARE.md) before first use.

## Included features

- Six landscape keys, individual colors and icons, tap and hold, brightness,
  four-target touch calibration, and persistent visual settings.
- Native editor with a live layout, drag-to-swap keys, up to 24 profiles,
  24 built-in icons, monochrome PNG import, and JSON import/export.
- Hotkeys, Unicode text, media controls, HTTP(S) URLs, Windows application
  launch, delays, profile switches, and sequences of up to 12 actions per trigger.
- An explicit arm/disarm state, cancelable action queue, dry run, bounded
  protocol messages, and configuration acknowledgment before actions are armed.

The sample microphone and recording keys are **example shortcuts**, not automatic
OBS or microphone integrations. Set matching shortcuts in the target application.
Custom device icons are monochrome, not full-color uploaded images.

## Design changes in 1.1.0

The name is **Al-Riyane Deck** throughout the app, device source, website, and
packages. The supplied upper-left mark is retained. Neutral charcoal replaces
purple backgrounds; purple and pink are used as accents. The install page uses
a straight six-key layout, a clear board selector, and functional instructions
instead of promotional slogans or decorative mockups.

The duplicate unsupported-browser messages are removed. Missing firmware is
still reported honestly; the redesigned page does not turn an unbuilt source
folder into flashable firmware.

[Installer preview](docs/web-preview.png) · [Mobile preview](docs/web-mobile.png)

## GitHub build and publishing

Upload this folder's **contents** to your repository root, including `.github`.
The `Build & test` workflow runs checks, builds all firmware variants, packages
the website, and builds the Windows app. It also supports manual dispatch.
After a successful run, download the `web-server` and `windows-app` artifacts;
GitHub wraps each product ZIP in an artifact download.

For Pages, set **Settings → Pages → Source → GitHub Actions**. After a successful
trusted `Build & test` run on `main` or `master`, `Deploy flash website` downloads
that run's compiled website artifact and deploys it. It does not publish the
unbuilt source tree. For manual deployment, provide the successful build run ID.
A `v*` tag is configured to attach generated ZIPs to a release.

Repository: [yassernaidja/al-riyane-deck](https://github.com/yassernaidja/al-riyane-deck).
After the first successful **Build & test** run on `main`, enable
**Settings → Pages → Source → GitHub Actions** so the flash site is published.

## Project layout

```text
desktop/                 Tk editor and Windows action/serial engine
firmware/                PlatformIO project, UI, touch and serial protocol
web/                     Installer source; firmware goes in web/firmware/
assets/                  Supplied logo extraction and original line icons
scripts/                 Build, packaging, validation and preview tools
tests/                   Python, JavaScript and portable C++ checks
.github/workflows/       CI, Windows packaging and compiled-artifact deployment
docs/                    Hardware, configuration, hosting and validation
```

## Check the source

```bash
python scripts/check_project.py
python scripts/gui_smoke.py
```

The first command requires Node.js for JavaScript checks and g++ for the portable
C++ helper check; unavailable optional checks are reported as skipped. GUI tests
need a display or Xvfb. Browser rendering and asset regeneration have optional
dependencies in `requirements-dev.txt`. Full results and limitations are recorded
in [docs/VALIDATION.md](docs/VALIDATION.md).

## Migration and licensing

Old exported profile JSON remains importable because the profile schema is still
version 1. This release uses a new Windows profile folder, `%APPDATA%\AlRiyaneDeck`,
and a matching new firmware/desktop product identifier. It does not silently
migrate a previous installation; export/import profiles, update firmware and
Studio together, then recalibrate and sync.

Original project code and line icons use the MIT license. The supplied mark is
not relicensed by that license. Downloaded libraries remain their authors' work;
preserve their applicable notices and source obligations when distributing
compiled releases. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
This independent project is not affiliated with Elgato.
