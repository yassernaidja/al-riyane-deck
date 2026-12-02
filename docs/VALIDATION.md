# Validation report

Date: **2 December 2026**.

A later build on this Windows machine compiled all three display variants,
merged the images, and packaged them into `web/firmware/`. The browser installer
verified those images and enabled **Connect and install**. That is not a test
on a physical CYD. The notes below describe the original source-kit checks.

This report distinguishes code that was exercised from code that still needs a
real build, Windows host, physical board, or real browser/USB session. A green
logic test is not evidence of successful hardware integration.

## Executed successfully in the delivery environment

| Check | Actual result |
| --- | --- |
| Python source compilation | `compileall` completed for desktop and scripts; tests were imported by unittest. |
| Python unit/integration checks | **69 tests discovered: 68 passed, 1 skipped**. The skipped test checks Windows-specific INPUT structure layout and requires Windows. |
| JavaScript helper checks and syntax | **23 tests passed**, run with Node's built-in test runner; `node --check` also accepted all three production JavaScript files. |
| Portable firmware logic | Native g++ compilation with C++11, `-Wall -Wextra -Werror`; hit testing, affine calibration, degenerate-point rejection, and color assertions passed. This compiled `deck_math.h`, not the complete ESP32 application. |
| Native desktop UI | The actual Tk editor launched under Xvfb. Selection, label/color editing, atomic save, dry-run, cancellation of a pending re-arm, and rejection of stale worker events passed. |
| Serial integration | A POSIX pseudo-terminal exercised actual local serial read/write. A fake peer exercised threaded product handshake, config acknowledgment, close, and incompatible-device rejection. No CYD was attached. |
| Website rendering | Actual HTML, CSS, and JavaScript rendered in headless Chromium at widths of 1440, 390 and 320 pixels. No horizontal overflow or page exceptions; image assets loaded; demo tile interaction, firmware-missing guard, and consent reset passed. |
| Unbuilt-site packaging guard | `package_web.py` correctly refused to package a flash-ready website while metadata reported no built firmware. |
| Examples | Both included profile JSON examples passed the real configuration validator. |

The Python suite includes profile shape/limits, shortcut parsing, URL restrictions,
Unicode text, macro ordering, oversized/deep JSON handling, atomic persistence,
protocol line limits, malformed frames, replay rejection, cancellation, bounded
queues, serial worker lifecycle, and merged-image inspection helpers.

The browser test supplied source-kit build metadata **in memory**. Browser
navigation to localhost was blocked by the execution environment's browser
policy, so it was not a real HTTP/CDN installation test. The screenshots show
the actual application and rendered website, not a physical working board.

## Build limitation and output status

An actual invocation of `python scripts/build_firmware.py` failed before
compilation because PlatformIO was not installed. Dependency/toolchain download
attempts could not complete in the execution environment. The output directory
contains **no `.bin`**, its metadata remains `ready: false`, and a real call to
`package_web.py` refused to emit a flash-ready server ZIP. No Windows executable
was produced. These facts have not been hidden by changing the installer state.

The package/archive extraction tests use temporary fixtures; those are not
firmware or a redistributed browser flashing library. Release-packaging tests
check source fingerprints, stale outputs, metadata and archive safety.

`BUILD-FIRMWARE.cmd` and `prepare_installer.py` provide a build route for another
computer with internet access. They do not mean the complete build succeeded
here. The complete toolchain and npm distribution still need an actual run.

## Not executed or verified

- **Complete ESP32 firmware compilation/linking:** the toolchain and dependencies
  could not be downloaded in this environment. There is no compiled `.bin` in
  the delivery. Library/API integration and board behavior still need checking.
- **Physical CYD operation:** display colors, touch calibration, timing, flash
  persistence, reset behavior, actual USB serial exchange, and power behavior.
- **Windows keystroke injection, media control, Unicode input, COM serial, and
  global emergency stop:** implemented through Win32 APIs but not run on a real
  Windows computer here. The Windows CI job is configured, not executed.
- **Windows executable packaging:** no Windows build host or portable `.exe` was
  available. The included workflow and build script must create it.
- **Actual browser flashing:** ESP Web Tools download/local module loading, real server hosting,
  browser port permissions, esptool transport, and a complete flash/reboot cycle.
- **Dependency download/vendor pipeline:** the real npm archive was not fetched; archive integrity/safe extraction were tested with temporary fixtures only.
- **GitHub account operations:** no repository was created or modified, no workflow
  was run in your account, and no Pages site or release was published.
- Firmware signing, Windows code signing, automated accessibility certification,
  performance/soak testing, and a complete dependency license/security audit.

## Re-run local checks

```bash
python scripts/check_project.py
# Headless Linux:
xvfb-run -a python scripts/gui_smoke.py
# Desktop Windows/macOS or a Linux desktop:
python scripts/gui_smoke.py
```

Optional rendering/assets checks require the development dependencies:

```bash
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python scripts/browser_render_smoke.py
```

`browser_render_smoke.py` intentionally uses in-memory metadata. It does not
substitute for testing your deployed HTTPS page with a connected board.

## Before calling a release hardware-tested

Compile all three firmware configurations and the Windows package. Test each claimed hardware configuration on a matching physical board. Verify the exact
ESP32-2432S028R display controller, flash a generated merged image, calibrate all
four targets, confirm each of the six hit regions, and test tap versus hold.
Verify colors, labels, custom icons, brightness, and NVS persistence after reset.

On Windows, verify Connect, Save & sync, disarmed behavior, and actions in a safe
target such as a disposable text editor document. Confirm Stop and Ctrl+Alt+F12
cancel a delayed multi-step macro. Test unplug/replug, lost heartbeat, board
reset, profile switch, editing while armed, rejected imports, and stale frames.

Serve the complete built website over HTTPS and test a real installation in a
supported desktop browser. Confirm missing/tampered images disable the UI.
Verify portable execution on a clean Windows machine and preserve dependency
notices/source obligations. Record board revision, OS, browser, firmware hash,
and pass/fail results before claiming that release is verified.

## Recorded output

`test-results.txt` records the successful offline suite, native GUI smoke output,
in-memory browser checks, and expected refusal to package an unbuilt installer.
`build-attempt.txt` records the failed real build invocation. YAML syntax was
parsed locally for both workflows, but GitHub's workflow evaluator/runners were
not exercised. Screenshots deliberately retain the unbuilt-source warning.
