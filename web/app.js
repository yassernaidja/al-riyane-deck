import {FirmwareError, repositoryFromLocation, validateBuild, manifestImage, validImage, formatBytes} from './state.js';

const $ = id => document.getElementById(id);
const config = window.AL_RIYANE_SITE || {};
const flash = $('flash-button');
const installer = $('installer');
const variant = $('variant');
const consent = $('consent');
const status = $('build-state');
let verified = false;
let moduleReady = false;
let selection = 0;
let controller;
let modulePromise;

const variants = {
  'cyd-ili9341': 'For the original ESP32-2432S028 with ILI9341 and XPT2046 touch.',
  'cyd-ili9341-inverted': 'Same ILI9341 controller, with panel inversion enabled. Not an ST7789 build.',
  'cyd-st7789': 'For the CYD2USB ST7789 revision with XPT2046 touch. Confirm your controller.'
};

function notice(text, kind = '') {
  status.textContent = text;
  status.className = 'build-state' + (kind ? ` ${kind}` : '');
}

function updateButton() {
  flash.disabled = !(verified && moduleReady && consent.checked && window.isSecureContext && 'serial' in navigator);
}

// A selection changes only the preview. No keyboard or serial actions run here.
for (const key of document.querySelectorAll('[data-demo]')) {
  key.addEventListener('click', () => {
    for (const other of document.querySelectorAll('[data-demo]')) {
      const selected = other === key;
      other.classList.toggle('selected', selected);
      other.setAttribute('aria-pressed', String(selected));
    }
    $('preview-title').textContent = key.dataset.demo;
    $('preview-action').textContent = key.dataset.action;
  });
}

const repository = repositoryFromLocation(config.repository || '', location.hostname, location.pathname);
if (repository) {
  const base = `https://github.com/${repository}`;
  for (const [id, path] of [['source-link', ''], ['actions-link', '/actions/workflows/ci.yml'], ['windows-link', '/actions/workflows/ci.yml']]) {
    const link = $(id);
    link.href = base + path;
    link.hidden = false;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
  }
}

$('copy-command').addEventListener('click', async () => {
  const button = $('copy-command');
  try {
    if (!navigator.clipboard || !window.isSecureContext) throw new Error('Clipboard unavailable');
    await navigator.clipboard.writeText($('build-command').textContent);
    button.textContent = 'Copied';
  } catch {
    const range = document.createRange();
    range.selectNodeContents($('build-command'));
    window.getSelection().removeAllRanges();
    window.getSelection().addRange(range);
    button.textContent = 'Select & copy';
  }
  setTimeout(() => { button.textContent = 'Copy'; }, 2200);
});

async function loadFlasherModule() {
  if (moduleReady) return;
  if (!modulePromise) {
    const version = config.espWebToolsVersion || '10.5.2';
    if (!/^\d+\.\d+\.\d+$/.test(version)) throw new Error('An exact ESP Web Tools version is required.');
    // Built website packages use the locally vendored distribution. Source
    // previews may use the pinned official CDN, but never an arbitrary URL.
    const moduleURL = config.localFlasher === true
      ? './vendor/esp-web-tools/install-button.js'
      : `https://unpkg.com/esp-web-tools@${version}/dist/web/install-button.js?module`;
    modulePromise = import(moduleURL).then(() => customElements.whenDefined('esp-web-install-button'));
  }
  let timeout;
  try {
    await Promise.race([
      modulePromise,
      new Promise((_, reject) => { timeout = setTimeout(() => reject(new Error('USB installer scripts did not load. Check the website’s vendor folder or your network, then reload.')), 15000); })
    ]);
    moduleReady = true;
  } catch (error) {
    modulePromise = null;
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

async function fetchJSON(url, signal) {
  const response = await fetch(url, {cache: 'no-store', signal});
  if (!response.ok) throw new FirmwareError(`Could not load ${new URL(url, document.baseURI).pathname.split('/').pop()}. Upload the complete built website.`, 'MISSING_FILE');
  return response.json();
}

async function verifyVariant() {
  const revision = ++selection;
  controller?.abort();
  controller = new AbortController();
  const signal = controller.signal;
  const timeout = setTimeout(() => controller?.signal === signal && controller.abort(), 25000);
  verified = false;
  updateButton();
  $('build-help').hidden = true;
  $('firmware-details').hidden = true;
  installer.removeAttribute('manifest');
  $('variant-help').textContent = variants[variant.value];
  notice('Checking firmware files…', 'busy');
  try {
    if (location.protocol === 'file:') throw new FirmwareError('Open this installer through HTTPS or the included localhost server, not by double-clicking index.html.', 'INSECURE');
    const info = await fetchJSON('firmware/build-info.json', signal);
    const item = validateBuild(info, variant.value);
    if (revision !== selection) return;
    $('version-label').textContent = `v${info.version}`;
    for (const el of document.querySelectorAll('[data-version]')) el.textContent = info.version;
    notice('Verifying firmware…', 'busy');
    const manifestURL = new URL(`firmware/${item.manifest}`, document.baseURI);
    const manifest = await fetchJSON(manifestURL, signal);
    const imageName = manifestImage(manifest, item, info.version);
    const imageURL = new URL(imageName, manifestURL);
    const response = await fetch(imageURL, {cache: 'no-store', signal});
    if (!response.ok) throw new FirmwareError('The .bin file is missing. Upload the entire generated website, including firmware/.', 'MISSING_FILE');
    const binary = await response.arrayBuffer();
    if (binary.byteLength !== item.bytes || !validImage(binary)) throw new FirmwareError('The image size or ESP32 headers are invalid. Installation is blocked.');
    if (!window.isSecureContext || !crypto.subtle) throw new FirmwareError('USB flashing requires HTTPS or localhost. This page is not in a secure context.', 'INSECURE');
    const hash = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', binary)), v => v.toString(16).padStart(2, '0')).join('');
    if (hash !== item.sha256) throw new FirmwareError('The firmware checksum does not match. Installation is blocked. Re-upload the built website.');
    if (revision !== selection) return;
    $('binary-link').href = imageURL.href;
    $('fingerprint').textContent = `SHA-256 ${hash}`;
    $('image-size').textContent = `${formatBytes(binary.byteLength)} · merged image · flash offset 0x0`;
    $('firmware-details').hidden = false;
    if (!('serial' in navigator)) throw new FirmwareError('Firmware verified. This browser does not expose Web Serial. Use desktop Chrome or Edge.', 'UNSUPPORTED_BROWSER');
    await loadFlasherModule();
    if (revision !== selection) return;
    installer.manifest = manifestURL.href;
    installer.setAttribute('manifest', manifestURL.href);
    verified = true;
    notice('Firmware verified. Confirm your board, then connect.', 'ready');
    updateButton();
  } catch (error) {
    if (revision !== selection) return;
    verified = false;
    const aborted = error.name === 'AbortError';
    notice(aborted ? 'The firmware request timed out. Reload the page and check your server.' : error.message || 'The installer could not initialize.');
    $('build-help').hidden = !['MISSING_FIRMWARE', 'MISSING_FILE'].includes(error.code);
    updateButton();
  } finally {
    clearTimeout(timeout);
  }
}

consent.addEventListener('change', updateButton);
variant.addEventListener('change', () => {
  consent.checked = false;
  verifyVariant();
});
verifyVariant();
