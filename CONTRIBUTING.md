# Development

The runtime editor intentionally uses Python's standard library only. Keep
Tk access on the main thread and serial I/O in its worker. Changes to the wire
format require matching desktop and firmware updates and a protocol-version
review. Configuration actions must never be sent to the board.

Run `python scripts/check_project.py` and `python scripts/gui_smoke.py` before
submitting a change. Linux headless systems can use
`xvfb-run -a python scripts/gui_smoke.py`. Firmware must additionally compile
with PlatformIO and be tested on the exact board variant; native C++ math tests
are not a firmware compile. Windows changes require Windows testing.

Add regression tests for validation, cancellation, and reconnection fixes.
Preserve notices for external components. Do not commit private profiles, build
caches, credentials, generated executables, or pretend firmware binaries.
Follow docs/BRANDING.md for assets, and update docs/VALIDATION.md with actual
results rather than assuming GitHub jobs or physical tests have run.
