# Build and deploy the installer

## This source archive is not a compiled website

`web/firmware/build-info.json` is `ready: true` after a successful local build,
and the merged images sit beside it. The page checks the manifest, image size,
ESP32 headers, and SHA-256 before it enables installation. Editing the ready
flag cannot create firmware.

A static webpage cannot compile the PlatformIO C++ project. Use a local build
or the provided GitHub workflow, then deploy the generated website archive.

## Local build

Install Python 3.11+ (3.12 is used in CI), with venv/pip support. On Windows,
double-click `BUILD-FIRMWARE.cmd`, or run:

```bash
python scripts/prepare_installer.py --serve
```

The builder creates `.build/tools`, installs pinned build tools, compiles the
three display configurations, merges actual firmware files, downloads and
integrity-checks ESP Web Tools 10.5.2, includes its local scripts/notices, and
packages Studio source plus the website. It stops at the first error. First-time
downloads require an internet connection and access to the tool/package hosts.
The full local build is not verified in the delivery environment.

After success, the result is **`dist/Al-Riyane-Deck-Web-Server.zip`**. With
`--serve`, the finished local website opens automatically; the device is not
flashed automatically. Build output is logged in `.build/prepare-installer.log`.

For custom-domain repository links:

```bash
python scripts/prepare_installer.py --repository OWNER/REPOSITORY --serve
```

For low-level building in an already prepared environment:

```bash
python -m pip install platformio==6.1.18 esptool==4.8.1
python scripts/build_firmware.py
python scripts/vendor_flasher.py
python scripts/package_web.py --repository OWNER/REPOSITORY
```

The packager requires all three variants and matching source fingerprints.
`--skip-compile` on the firmware script only accepts previously stamped outputs
whose source fingerprints still match; it is not an option for generating a
binary without compiling it.

## Your HTTPS server

Extract the generated ZIP and upload **all contents** to your chosen directory.
No server-side Python or Node process is needed. Preserve relative paths. Serve
`.js` as JavaScript, `.json` as JSON and `.bin` as binary data. Do not redirect
firmware requests to an HTML single-page-app fallback.

Use HTTPS for public hosting. Web Serial has secure-context requirements [W1];
opening a local HTML file directly is not equivalent to running the local server.
For local use run `HOST-FLASH-PAGE.cmd` or:

```bash
python scripts/serve_web.py --open
```

The server binds only to `127.0.0.1`. Stop it with Ctrl+C after using the page.
It is a development server, not a production hosting service.

## GitHub Actions and Pages

Place the source folder's contents at the repository root, including `.github`.
`Build & test` runs on main/master pushes, pull requests, release tags, and manual
dispatch. The successful firmware job uploads the **`web-server`** artifact,
containing `Al-Riyane-Deck-Web-Server.zip`. The Windows job separately uploads
**`windows-app`**. Download and extract the artifact wrapper, then the product ZIP.

To deploy to Pages, choose **Settings → Pages → Source → GitHub Actions**.
`Deploy flash website` is triggered after a successful trusted main/master build.
It checks the source run, downloads its already-built website artifact, checks
firmware hashes, and deploys that archive. It does not build or deploy arbitrary
pull-request artifacts. You can also dispatch it manually with the numeric ID
of a successful main/master `Build & test` run. GitHub account permissions and
Pages availability still apply; the workflow has not been executed here. [W2]

A successful `v*` tag build is configured to create a GitHub release with the
website and Windows ZIPs. No repository or release is created by this source
archive alone.

## Generated file layout

```text
web/
  index.html, styles.css, app.js, state.js, site-config.js
  assets/
  downloads/Al-Riyane-Deck-Studio-Source.zip
  firmware/
    build-info.json
    manifest-cyd-ili9341.json
    manifest-cyd-ili9341-inverted.json
    manifest-cyd-st7789.json
    al-riyane-deck-cyd-ili9341.bin
    al-riyane-deck-cyd-ili9341-inverted.bin
    al-riyane-deck-cyd-st7789.bin
    SHA256SUMS.txt
  vendor/esp-web-tools/
    install-button.js
    ...distribution chunks and retained notices...
    vendor-info.json
```

Each firmware manifest points to a merged image at offset zero. No separate
LittleFS/SPIFFS image is used. The generated `site-config.js` selects locally
hosted ESP Web Tools, so installation does not depend on a third-party script
CDN at runtime. The source folder does not contain those downloaded scripts.
The package-download and complete browser-module paths remain untested here.

## Installer checks

Before enabling installation, the page checks build metadata, selected variant,
manifest/version, image length, bootloader/application markers, SHA-256,
Web Serial support, a secure origin, and board/replacement consent. Selecting
a different panel clears consent. Duplicate browser-warning slots are removed.

SHA-256 catches mismatches/corruption, not a compromised publisher that replaces
both image and metadata. It is not code signing. ESP Web Tools identifies the
ESP chip family, not your particular display/touch controller. Verify the panel.

The Studio download on the website is **runnable Python source**, clearly labeled
as such. It is not an `.exe`. Build the executable on Windows or obtain it from
a successful trusted CI release/artifact.

## Troubleshooting

**Firmware files are not included:** build first and deploy the generated ZIP.
**Checksum mismatch:** deploy the complete matching build, not selected files.
**Unsupported/insecure browser:** use a desktop Web Serial browser on HTTPS or
the local server. **No port / port busy:** use a data cable, check the bridge
driver, close serial monitors and Studio, and review browser port permissions.
After flashing, release the browser serial connection before opening Studio.
