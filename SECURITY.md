# Security and safe operation

Al-Riyane Deck is a local input automation tool, not a sandbox. It has no cloud
account, listening control server, remote management API, or telemetry. Website
installation fetches ESP Web Tools from an external CDN; opening URL actions
uses the configured browser and its normal network behavior.

Profiles can type text, issue keyboard shortcuts, open links, and launch local
Windows executables with arguments. A selected executable can itself run scripts
or alter files. `shell=False` prevents an extra shell layer; it does not make an
untrusted program or imported profile safe. Review every imported action before
arming. Do not store credentials in text macros or commit private exports.

The serial protocol assumes a trusted physical board and USB connection. Product
handshakes, boot IDs, profile checks, and sequence numbers filter incompatible or
stale events; they do not cryptographically authenticate a malicious USB device.

The flasher compares SHA-256 against metadata served from the same origin. This
catches corruption or deployment mismatch, not a compromised server. Firmware
is not signed, and secure boot/flash encryption are not enabled by this kit.

Start disarmed. Verify the focused application before running macros. STOP,
Escape in Studio, and Ctrl+Alt+F12 on Windows cancel pending work, but cannot undo
already sent input, launched programs, visited links, or completed actions.
Keep Studio at ordinary user privileges; elevated/secure targets may reject
input. No hardware safety, medical, or industrial control use is supported.

Before a public release, verify real firmware compilation, hardware behavior,
USB communication, Windows input, installer operation, dependency notices, and
any code-signing needs. Report issues without passwords or sensitive profile
contents. Use a private repository advisory for a reproducible security issue
when that feature is available; do not publish exploitable private details.
