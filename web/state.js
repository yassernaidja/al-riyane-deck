// Validation helpers shared by the installer and Node tests.
export class FirmwareError extends Error {
  constructor(message, code = "INVALID_FIRMWARE") {
    super(message);
    this.name = "FirmwareError";
    this.code = code;
  }
}

export function repositoryFromLocation(explicit, hostname, pathname) {
  const valid = /^[A-Za-z0-9][A-Za-z0-9_-]*\/[A-Za-z0-9_-][A-Za-z0-9_.-]*$/;
  if (explicit) return valid.test(explicit) ? explicit : "";
  if (!hostname.endsWith(".github.io")) return "";
  const owner = hostname.slice(0, -10);
  const first = pathname.split("/").filter(Boolean)[0];
  const repo = !first || first === "index.html" ? `${owner}.github.io` : first;
  const candidate = `${owner}/${repo}`;
  return valid.test(candidate) ? candidate : "";
}

export function validateBuild(info, variant) {
  if (!info || info.ready !== true) {
    throw new FirmwareError("Firmware files are not included in this source folder.", "MISSING_FIRMWARE");
  }
  if (info.product !== "al-riyane-deck" || typeof info.version !== "string" || !/^\d+\.\d+\.\d+$/.test(info.version) || !Array.isArray(info.variants)) {
    throw new FirmwareError("The firmware metadata is not for Al-Riyane Deck.");
  }
  const item = info.variants.find(v => v.id === variant);
  if (!item || !/^[a-z0-9-]+\.json$/.test(item.manifest) || !/^[a-z0-9.-]+\.bin$/.test(item.image) || !/^[a-f0-9]{64}$/.test(item.sha256)) {
    throw new FirmwareError("No verified firmware file is listed for this controller.");
  }
  if (!Number.isInteger(item.bytes) || item.bytes <= 65536 || item.bytes > 4 * 1024 * 1024) {
    throw new FirmwareError("The firmware size in the metadata is invalid.");
  }
  return item;
}

export function manifestImage(manifest, item, version) {
  if (!manifest || manifest.name !== "Al-Riyane Deck" || manifest.version !== version || !Array.isArray(manifest.builds)) {
    throw new FirmwareError("The firmware manifest does not match this release.");
  }
  const build = manifest.builds.find(b => b.chipFamily === "ESP32");
  const part = build?.parts?.[0];
  if (!part || build.parts.length !== 1 || part.offset !== 0 || part.path !== item.image) {
    throw new FirmwareError("The manifest must point to the verified merged ESP32 image at offset 0.");
  }
  return part.path;
}

export function validImage(buffer) {
  const bytes = new Uint8Array(buffer);
  return bytes.length > 65536 && bytes.length <= 4 * 1024 * 1024 &&
    bytes[4096] === 0xe9 && bytes[65536] === 0xe9;
}

export function formatBytes(bytes) {
  return `${(bytes / 1024).toFixed(1)} KiB`;
}
