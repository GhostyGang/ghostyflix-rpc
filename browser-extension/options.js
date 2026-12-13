const input = document.querySelector('#server');
const status = document.querySelector('#status');
const appStatus = document.querySelector('#app-status');

async function refreshAppStatus() {
  try {
    const response = await fetch('http://127.0.0.1:47861/v1/health', { cache: 'no-store' });
    const health = await response.json();
    const connected = response.ok && health?.ok === true && health?.protocol === 2;
    appStatus.dataset.connected = String(connected);
    appStatus.lastElementChild.textContent = connected
      ? 'GhostyFlix RPC is open on this PC.'
      : 'Open GhostyFlix RPC and connect it to Jellyfin.';
  } catch (_) {
    appStatus.dataset.connected = 'false';
    appStatus.lastElementChild.textContent = 'Open GhostyFlix RPC to enable the local connection.';
  }
}

chrome.storage.local.get('jellyfinUrl').then(({ jellyfinUrl }) => { input.value = jellyfinUrl || ''; });

document.querySelector('#save').addEventListener('click', async () => {
  status.textContent = '';
  let url;
  try {
    url = new URL(input.value.trim());
    if (!['http:', 'https:'].includes(url.protocol)) throw new Error();
  } catch (_) {
    status.textContent = 'Enter a valid http:// or https:// Jellyfin Web address.';
    return;
  }
  const origin = url.origin;
  const granted = await chrome.permissions.request({ origins: [`${origin}/*`] });
  if (!granted) {
    status.textContent = 'Site permission was not granted. You can change this in the extension settings.';
    return;
  }
  await chrome.storage.local.set({ jellyfinUrl: input.value.trim(), jellyfinOrigin: origin });
  const result = await chrome.runtime.sendMessage({ type: 'configure-origin', origin });
  status.textContent = result?.ok ? 'Connected. Open or refresh Jellyfin Web to start sharing its page.' : `Could not configure page tracking: ${result?.error || 'unknown error'}`;
});

refreshAppStatus();
setInterval(refreshAppStatus, 10000);
