# Third-party components and brand rights

The original Al-Riyane Deck code and original line icons are under the root MIT
license. This source kit vendors the XPT2046 touch library. The other firmware
libraries are downloaded at build time. Building it downloads dependencies;
those do not become original Al-Riyane Deck work and their terms still apply.

## Firmware dependencies

| Component | Pin | Upstream and applicable notices |
| --- | --- | --- |
| Espressif Arduino ESP32 core | Selected by PlatformIO espressif32 6.10.0 | https://github.com/espressif/arduino-esp32 ; LGPL-2.1 core, with separately licensed included components. See that exact package's LICENSE.md and SDK notices. |
| TFT_eSPI | 2.5.43 | https://github.com/Bodmer/TFT_eSPI ; license.txt contains FreeBSD/BSD terms and inherited Adafruit MIT/BSD notices. Retain the complete installed license file, not just a one-line label. |
| XPT2046_Touchscreen | 1.4, vendored in `firmware/lib/XPT2046_Touchscreen` | https://github.com/PaulStoffregen/XPT2046_Touchscreen ; MIT terms in the source headers. Vendored because the PlatformIO registry has no Windows package for this version. |
| ArduinoJson | 6.21.5 | https://github.com/bblanchon/ArduinoJson ; MIT, LICENSE.txt. |

PlatformIO and esptool are build tools. Their licenses and any toolchain
components retain their own terms. Dependency versions are pinned directly,
not fully locked transitively. Do not describe this application as independent
of these projects or remove their notices from redistributions.

## Browser installer

The website uses ESP Web Tools 10.5.2, an external dependency, not code authored
for this project: https://github.com/esphome/esp-web-tools — Apache-2.0.

This delivered source ZIP does not vendor that library. The build pipeline's
`vendor_flasher.py` downloads the official npm archive, verifies its published
SHA-512 integrity, and copies its web distribution plus available LICENSE/NOTICE
files. The generated website loads those local scripts instead of a third-party
CDN. Preserve all package/transitive notices in releases; the extraction script
is not a complete license audit. The remote package was not downloaded here.
The unbuilt source configuration retains a pinned CDN fallback for development.

## Windows packaging

The source editor uses Python's standard library and Tcl/Tk. A portable Windows
build bundles the interpreter and Tk runtime using PyInstaller. The build script
copies available Python/Tcl/Tk notices to `runtime-licenses/`; verify their
presence in the actual generated package before publishing it. Review the
installed PyInstaller package's license and bootloader exception as well.

- Python: https://docs.python.org/3/license.html
- Tcl/Tk: https://www.tcl-lang.org/software/tcltk/license.html
- PyInstaller: https://pyinstaller.org/en/stable/license.html

## Before distributing compiled releases

Publish the corresponding application source and pinned build recipe with each
release. Preserve the exact dependency licenses and notices from the downloaded
packages. Make the corresponding LGPL component sources and relinking materials
available as required by their terms; a link in this overview is not a substitute
for reviewing and satisfying those obligations. The supplied workflows produce
build artifacts, not a license-compliance certification or signed release.

## Tajawal

Studio and the generated device font use Tajawal by Boutros International.
The files in `assets/fonts/` are under the SIL Open Font License. Keep
`assets/fonts/OFL.txt` with any copy of the font. The board does not contain
the TTF; `scripts/generate_tajawal_font.py` rasterizes a 1-bit subset.

## Supplied logo and names

The transparent mark is extracted from the image supplied by the project owner.
Its presence does not establish ownership or grant a trademark license. Confirm
permission before public redistribution. The full photograph is not included.
The project is not affiliated with Elgato or the Stream Deck product. Those names
are used only to describe the general category of programmable macro controls.
