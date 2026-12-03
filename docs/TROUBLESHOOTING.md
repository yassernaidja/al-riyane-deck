# Troubleshooting

| Symptom | Check |
| --- | --- |
| The page says firmware is not built | Download the generated `web-server` artifact after a successful GitHub build. The source ZIP intentionally has no `.bin` files. |
| Windows app is missing | Run the Windows build job and extract the `windows-app` artifact, or run source mode with Python/Tk. No `.exe` was prebuilt in this delivery. |
| `can't open file desktop\main.py` | The launcher was opened from inside the zip. Extract the zip with Extract All, then run `START-STUDIO.cmd` from the extracted folder. The launcher also extracts a zip it can find in Downloads into `%USERPROFILE%\Al-Riyane-Deck`. |
| No COM port | Try a known data cable and another USB port. Check Device Manager. Use the correct USB bridge driver from its manufacturer or Windows Update. |
| Port busy/access denied | Disconnect Studio, browser serial sessions, Arduino/PlatformIO monitors and other tools. Only one program should own the port. |
| No firmware handshake | Check selected COM port and that the correct firmware was flashed. Reboot the board. Another ESP32 sketch is not a Al-Riyane Deck device. |
| Installer cannot connect | Confirm browser Web Serial permissions and secure origin. If auto-reset fails, use the board’s BOOT/RESET sequence to enter the ESP32 serial bootloader, then retry. |
| Blank/garbled display | Confirm ILI9341 and the exact board wiring. ST7789/S3/other panels require a different port, not a different checkbox. Check power. |
| Negative-looking colors | Try the ILI9341 inverted variant, after confirming it really is an ILI9341 panel. |
| Touch is offset or reversed | Use Calibrate touch, or hold BOOT while the firmware is running. Press all four target centers and lift between them. |
| Touch works, no computer action | Studio must be running, connected, synchronized, calibrated and armed. Check the selected profile and whether the relevant tap/hold sequence is empty. |
| OBS/Discord shortcut does nothing | Configure the same shortcut in that application. Global hotkey behavior is application-specific. The examples are not native integrations. |
| Keys go to the wrong window | Focus the intended app. Studio does not route by process name. Use the 3-second test to minimize Studio before execution. |
| Elevated app ignores keys | Windows blocks lower-integrity input injection into higher-integrity/secure surfaces. Prefer running both applications at ordinary privilege. Do not bypass security prompts. |
| Imported profile refuses to load | Review the validation message: six buttons, unique IDs, ASCII label limits, valid colors/icons, bounded delays, and valid profile destinations are required. |
| Custom icon becomes a white block | Use a transparent PNG, or dark artwork on a white background. Imported PNGs become monochrome masks; full-color images are not supported. |
| Long press does not run tap action | Expected. A hold fires its own sequence, not both sequences. Configure Hold or use a shorter tap. |
| Device shows old layout after edit | Click Save & sync and wait for acknowledgment. Editing disarms the deck until the new state is applied. |
| Page works on desktop but not phone | Flashing is targeted at desktop Chrome/Edge. The responsive mobile page is informational, not a promise of phone USB flashing. |
| Reflash lost calibration | Reflashing can erase NVS. Recalibrate and sync from Studio; host profiles remain in the user’s configuration folder. |

Before filing an issue, include the board text, controller if known, firmware variant/version, OS, visible activity error, and reproduction steps. Do not upload private text macros or application arguments containing secrets.
