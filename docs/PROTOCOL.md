# Al-Riyane Deck serial protocol v1

Transport: USB bridge/UART, **115200 baud, 8N1**. Messages are UTF-8 JSON objects followed by LF. Firmware labels are printable ASCII. Host messages are serialized with ASCII escaping. CR before LF is tolerated. Maximum line size is 8,192 bytes, excluding LF; an overlong line is discarded through its next newline.

No raw shell commands or action definitions cross the serial link. Button events reference host-side profiles and button indexes.

## Handshake

Host → device:

```json
{"type":"hello","protocol":1}
```

Device → host:

```json
{"type":"hello","product":"al-riyane-deck","protocol":1,"version":"1.1.0","variant":"cyd-ili9341","boot":"0123456789abcdef","width":320,"height":240,"calibrated":true,"profile":"creator"}
```

The host verifies `product` and `protocol`. `boot` is a per-boot random token used with the sequence number to reject stale/duplicate events; it is not a secret or authentication mechanism. Do not use this protocol as a remote/untrusted-network control API.

## Heartbeat and arming

Host sends once per second:

```json
{"type":"ping","armed":false}
```

Device replies:

```json
{"type":"pong","armed":false,"uptime":145}
```

Firmware stops emitting actions after about 3.5 seconds without a host heartbeat. The companion considers the connection lost after 6 seconds without valid responses. Calibration suppresses arming. Reconnects re-handshake and remain disarmed. The host additionally gates every input event on its own armed/online/synchronized state.

## Apply visual configuration

`buttons` must contain exactly six entries. Example, abbreviated only in this document:

```json
{
  "type":"config",
  "request":"12",
  "protocol":1,
  "profile":"creator",
  "name":"Creator studio",
  "brightness":85,
  "buttons":[
    {"label":"Mic toggle","icon":"mic","color":"#7244A3","bitmap":""},
    {"label":"Record","icon":"record","color":"#EB4167","bitmap":""},
    {"label":"Play / pause","icon":"play","color":"#916AB0","bitmap":""},
    {"label":"Browser","icon":"browser","color":"#55318D","bitmap":""},
    {"label":"Screenshot","icon":"camera","color":"#B85A90","bitmap":""},
    {"label":"Next profile","icon":"grid","color":"#3C255F","bitmap":""}
  ]
}
```

Device validates the whole configuration before replacing its current layout, then replies:

```json
{"type":"ack","request":"12","detail":"saved"}
```

`request` is at most 40 characters. Profile IDs use 1–32 letters/digits/underscore/hyphen. Names are 1–18 characters and labels are 1–12 characters, each in English or Arabic (the letters Tajawal can draw on the board). `lang` is optional and is `en` or `ar`; omitted means English. It changes the fixed on-screen words, not the key labels. `brightness` is an integer 15–100. Color is `#RRGGBB`. Icon names must exist in the compiled icon table.

`bitmap` is either empty or exactly 256 hexadecimal characters: 128 bytes, 32 rows × four bytes, MSB-first within each byte. A set bit draws a foreground pixel. A custom bitmap overrides the built-in icon but keeps a valid built-in name as fallback metadata.

The companion snapshots the corresponding **host actions** with each sync request. It does not execute actions from a newer unsynchronized draft. Configuration retries are bounded, and a newer save supersedes pending older requests. NVS writes are skipped when the serialized layout has not changed. Storage warnings indicate that a live layout may not survive reboot.

## Button events

```json
{"type":"press","id":0,"trigger":"tap","profile":"creator","seq":1,"boot":"0123456789abcdef"}
```

`id` is zero-based 0–5, left-to-right then top-to-bottom. `trigger` is `tap` or `hold`. Hold threshold is 700 ms; one gesture emits at most one trigger. Moving away from the original tile cancels the gesture. A short touch needs a minimum dwell and release debounce.

The host accepts an event only for the currently synchronized profile and boot token, with a strictly newer integer sequence number. Unsupported indexes/types and duplicate/stale events are ignored. Physical USB access is trusted; the protocol does not authenticate a device impersonating the product.

## Calibration and diagnostics

```json
{"type":"calibrate","request":"13"}
```

Progress notifications have `type: "calibration"` and `detail: "started"`, `"retry"`, or `"complete"`. `identify` requests another hello. Unsupported or malformed commands return `type: "error"`, an optional matching request ID, and an explanatory `detail`. Storage issues can produce `type: "warning"`.

Arming remains a host-side user action. Neither a downloaded profile nor a serial `press` event is permitted to execute arbitrary commands directly.
