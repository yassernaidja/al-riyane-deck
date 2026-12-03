# Al-Riyane Deck Studio

## Installation and launch

The supported automation target is Windows 10/11 x64. The source program uses Python’s standard library and Tk. Install Python 3.11 or newer with Tcl/Tk. Extract the GitHub zip, then launch `START-STUDIO.cmd` from the extracted folder, or run `python desktop/main.py`. No third-party Python runtime package is needed.

The Windows GitHub job packages Python, Tk, and the application into a portable folder. Extract `Al-Riyane-Deck-Windows.zip` and keep `AlRiyaneDeck.exe` together with its `_internal` folder and assets. The build is not code-signed. Do not disable operating-system security protections to run an untrusted download; review/build the source yourself and verify the release you use.

The native editor can be previewed on a development Linux/macOS system with Tk, but the input/media/application actions are Windows-specific. `--demo` never opens a real serial port. `--config PATH` selects an explicit profile file for testing.

## Connect, synchronize, arm

Select the COM port and click **Connect via USB**. Studio checks for a matching product/protocol handshake, sends the display configuration, and waits for an acknowledgment. A missing acknowledgment is retried twice, then reported as a sync failure. Only the selected port is opened; the app does not probe every serial device.

Finish touch calibration before arming. **Save & sync to deck** saves the profile on the computer and sends only visual metadata to the board. **Arm** enables computer actions. Editing, importing, calibration, disconnects, and restarts disarm the deck. A reconnect synchronizes again but does not silently re-arm it.

The companion must stay open. Minimizing it is sufficient. Closing it releases the serial port and stops macros. This version does not install a background service, auto-start entry, or system-tray agent.

## Configure a key

Select one of the six preview tiles. Edit its label (maximum 12 English or Arabic characters), choose one of 24 line icons, and select an accent color. Drag one tile onto another to swap their complete definitions.

The **English** and **العربية** buttons switch Studio and, after Save & sync, the fixed words on the board. English is the default. Arabic turns the Studio layout right to left: the sidebar moves to the right and labels align to the right. The six keys stay in the same order as the physical board. Both languages use the bundled Tajawal font on Windows. If the screen is shorter or narrower than the editor, use the scroll bars. Key labels can be Arabic even while the menus stay in English.

The **PNG** button imports an image up to 2 MB and 2048 × 2048. Transparent artwork works best. Opaque dark artwork on a white background is also supported. The importer fits it into a 28 × 28 safe area within a 32 × 32 monochrome mask. It is not a full-color icon uploader. Selecting a built-in icon removes the custom mask.

Choose **Tap** or **Hold · 0.7s** and build its sequence using Add, Edit, move up/down, and remove. A long hold emits only a hold event; it does not also execute the tap sequence. An empty hold sequence does nothing.

## Available actions

| Action | Configuration and behavior |
| --- | --- |
| Hotkey | Example: `ctrl+shift+m`, `win+shift+s`, `alt+tab`, `f13`. Modifiers first; exactly one non-modifier key last. Supported named keys are listed below. |
| Text | Up to 2,000 Unicode characters per action, typed into the focused application. Newlines send Enter. The system clipboard is not replaced. |
| Media | `play_pause`, `next`, `previous`, `volume_up`, `volume_down`, or `mute`. |
| URL | A full HTTP(S) URL, opened by the default browser. Embedded credentials and other URL schemes are rejected. |
| App | Full local path to a Windows `.exe`, plus an optional JSON string array of arguments. Use **Browse .exe**, then **Save action**. No shell is automatically invoked. Scripts are not accepted as the executable path. |
| Delay | Integer milliseconds from 0 to 10,000. Combined delays in one sequence cannot exceed 30,000 ms. |
| Profile | Switch to another profile. It must be the last sequence action. The companion syncs the new visual layout before re-arming; a user stop cancels the pending re-arm. |

Named keys: `ctrl`, `alt`, `shift`, `win`, letters/digits, `f1`–`f24`, `enter`, `tab`, `space`, `esc`, `backspace`, `delete`, `insert`, `home`, `end`, `pageup`, `pagedown`, arrows, `printscreen`, `capslock`, `plus`, and `minus`. `control`, `windows`, `super`, `escape`, `return`, `pgup`, `pgdn`, `del`, and `prtsc` have normalized aliases.

Keyboard layout and target-application behavior still matter. Use **Text**, rather than arbitrary key names, for punctuation or Unicode text. Hotkeys do not select a target application for you. Matching application hotkeys must be configured in OBS/Discord/other software where appropriate. There is no automatic microphone detection or OBS WebSocket integration.

## Profiles and persistence

Create up to 24 profiles with six buttons each. Duplicate, rename, or delete them in the sidebar. Deleting a profile also removes actions that switch to it. A button can have up to 12 actions per trigger.

**Import** replaces the profile collection after validation and confirmation; it never runs the imported actions. **Export** saves the whole collection as JSON. Use the examples in `examples/` as a starting point.

On Windows the normal profile location is `%APPDATA%\AlRiyaneDeck\profiles.json`. Writes use a temporary file and atomic replacement. An invalid saved file is preserved, and the application warns before showing defaults. A startup failure is recorded in `%APPDATA%\AlRiyaneDeck\startup-error.log` when possible. There is no automatic cloud backup.

Only the active display profile is stored on the board. Host action definitions, typed text, application paths and URLs are not sent to the CYD. Profile files are plain text, not encrypted secret storage.

## Testing and emergency stop

**Dry run** validates the current sequence and lists the action types without executing them. It does not prove that a hotkey works in a target app. **Run in 3s** requires an armed, synchronized device; after confirmation Studio minimizes so you can focus the target window.

STOP, Escape while Studio has focus, and **Ctrl+Alt+F12 on Windows** cancel pending macros and interrupt delays/typing between input events. They cannot undo a URL already opened, an application already launched, or text already typed. The emergency watcher polls only the three stop-key states and does not log ordinary keyboard input.

Do not store passwords or sensitive secrets in text actions. Review every imported app path and argument. Avoid overlapping with physically held modifier keys; Studio refuses a new shortcut when a modifier is already held. Windows may block input into elevated applications or secure desktops [D1 in SOURCES.md].

## Migrating the earlier working-name release

The profile JSON schema remains 1, so exported profiles can be imported. The new
Windows storage directory is `%APPDATA%\AlRiyaneDeck`; the previous working-name
folder is not automatically moved. Export from the older editor, then import into
this release. Update firmware and Studio together because the product handshake
identifier changed. Recalibrate and sync after flashing. Do not rename an old
binary and assume it implements the new protocol/product identifier.
